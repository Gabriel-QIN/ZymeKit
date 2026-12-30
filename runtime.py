"""Local worker selection. No model imports during discovery."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from scripts.audit import ROOT, REMOVED_LEGACY, directory, inventory, operation_digest, package_digest
from scripts.audit import catalog as website
from scripts.resources import relative_file, resource_dir

paths = {r["id"]: directory(r) for r in website}
catalog = website.copy()
for k, m in inventory.items():
    if k not in paths:
        paths[k] = ROOT / "legacy" / k
        catalog.append({"id": k, "title": m["title"], "category": m["category"]})
profiles = ROOT / "local.json"

# Pure-Python stdlib and public REST tools that work out of the box without
# Conda environments, model weights, or a local.json entry.
INSTANT_TOOLS = frozenset(
    {
        "pubchem_lookup",
        "chebi_lookup",
        "chembl_lookup",
        "codon_optimize_gene",
        "md_complex_setup",
    }
)


def read_profiles() -> dict:
    """Read the private worker map without loading any scientific packages."""
    if not profiles.exists():
        return {}
    try:
        data = json.loads(profiles.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("Cannot read the local.json worker profiles.") from exc
    if not isinstance(data, dict):
        raise ValueError("Expected local.json to map tool keys to worker profiles.")
    return data


def valid_profile(profile: object, key: str | None = None) -> bool:
    """Validate one worker at a time so a damaged entry cannot disable its peers."""
    if not isinstance(profile, dict):
        return False
    for field in ("python", "cuda_python", "assets", "bin", "cuda_toolkit"):
        if field in profile and (
            not isinstance(profile[field], str) or not profile[field] or "\0" in profile[field]
        ):
            return False
    variants = profile.get("asset_variants", {})
    if not (
        isinstance(variants, dict)
        and all(
            re.fullmatch(r"[A-Z0-9_]+", name)
            and isinstance(path, str) and "\0" not in path and Path(path).is_absolute()
            for name, path in variants.items()
        )
    ):
        return False
    env_map = profile.get("env", {})
    if not isinstance(env_map, dict):
        return False
    prefix = f"{key.upper()}_" if key else ""
    return all(
        isinstance(name, str)
        and bool(re.fullmatch(r"[A-Z][A-Z0-9_]*", name))
        and (not prefix or name.startswith(prefix))
        and isinstance(val, str)
        and bool(val)
        and "\0" not in val
        and Path(val).is_absolute()
        for name, val in env_map.items()
    )


def __getattr__(name: str):
    # Older administration scripts import this mapping directly.
    if name == "workers":
        return read_profiles()
    raise AttributeError(name)


class DeviceUnavailable(RuntimeError):
    """A request for an explicit accelerator cannot be honored."""


def gpu_zero_uuid() -> str:
    """Resolve physical GPU 0 without probing other devices or widening a mask."""
    mask = os.environ.get("CUDA_VISIBLE_DEVICES")
    if mask is not None and not mask.startswith("GPU-"):
        raise DeviceUnavailable(
            "CUDA is disabled or the parent mask does not specify GPU 0 by UUID."
        )
    try:
        uuid = subprocess.run(
            ["nvidia-smi", "-i", "0", "--query-gpu=uuid", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise DeviceUnavailable(
            "Cannot identify physical GPU 0 with nvidia-smi."
        ) from exc
    if not re.fullmatch(
        r"GPU-[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", uuid
    ):
        raise DeviceUnavailable("Expected the UUID of one physical GPU.")
    if mask is not None and uuid not in mask.split(","):
        raise DeviceUnavailable("Physical GPU 0 is outside the parent CUDA mask.")
    return uuid


def data_profile(folder: Path, profile: dict, spec: dict) -> dict:
    """Prefer the matching local mirror. A stale link cannot select another installation."""
    mirror = resource_dir(folder)
    if not (mirror / "dependencies").is_dir():
        return profile
    active = profile.copy()
    for field in ("python", "cuda_python"):
        link = mirror / "dependencies" / field
        if field in profile and link.is_symlink():
            # Preserve the original launcher location, including venv and SDK wrappers.
            target = os.path.abspath(link.parent / link.readlink())
            if target != os.path.abspath(profile[field]):
                raise ValueError(f"Resource mirror has a different {field} launcher.")
            active[field] = target

    def matches(source: str, subdir: Path, names: list[str]) -> bool:
        if not names:
            return False
        for name in names:
            name = relative_file(name)
            if not (subdir / name).samefile(Path(source) / name):
                raise ValueError("Resource mirror and configured files differ.")
        return True

    if "assets" in profile and (mirror / "assets").is_dir():
        names = list(spec.get("assets", []))
        names.extend(
            n
            for n in spec.get("optional_assets", [])
            if (Path(profile["assets"]) / n).is_file()
        )
        for name in spec.get("asset_subdirectories", []):
            directory = Path(profile["assets"]) / relative_file(name)
            names.extend(
                str(Path(name) / p.name) for p in directory.iterdir() if p.is_file()
            )
        if matches(profile["assets"], mirror / "assets", names):
            active["assets"] = str(mirror / "assets")
    if "asset_variants" in profile:
        variants = profile["asset_variants"].copy()
        for code, source in profile["asset_variants"].items():
            if not re.fullmatch(r"[A-Z0-9_]+", code) or not Path(source).is_absolute():
                raise ValueError("Invalid local model variant profile.")
            subdir = mirror / "variants" / code
            files = spec.get("variant_assets", {}).get(code, [])
            if subdir.is_dir() and files:
                # Use the approved original if the optional mirror is incomplete.
                try:
                    if matches(source, subdir, files):
                        variants[code] = str(subdir)
                except (OSError, ValueError):
                    continue
        active["asset_variants"] = variants
    return active


def worker(
    key: str,
    device: str = "cpu",
    *,
    folder: Path | None = None,
    profile: dict | None = None,
) -> tuple[str, dict[str, str]]:
    folder = paths[key] if folder is None else folder
    profile = read_profiles().get(key, {}) if profile is None else profile
    if not profile and key in INSTANT_TOOLS:
        profile = {"python": sys.executable}
    if not valid_profile(profile, key):
        raise ValueError("Invalid worker profile.")
    if profile and (folder / "schema.json").is_file():
        profile = data_profile(
            folder, profile, json.loads((folder / "schema.json").read_text())
        )
    python = profile.get("python", sys.executable)
    visible = ""
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("Choose cpu, cuda or auto.")
    if device != "cpu":
        try:
            visible = gpu_zero_uuid()
            candidate = profile.get("cuda_python", python)
            if not Path(candidate).is_file() or not os.access(candidate, os.X_OK):
                raise DeviceUnavailable("The CUDA worker interpreter is unavailable.")
            python = candidate
        except DeviceUnavailable:
            if device == "cuda":
                raise
            visible = ""
    env = os.environ.copy()
    for name in ("PYTHONPATH", "PYTHONHOME", "TOOL_PREFIX", "PYTHONOPTIMIZE"):
        env.pop(name, None)
    for name in tuple(env):
        if name == key.upper() + "_DATA" or (
            name.startswith(key.upper() + "_") and name.endswith("_DATA")
        ):
            env.pop(name, None)
    env.update(
        PYTHONNOUSERSITE="1",
        PYTHON_BIN=python,
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        NUMBA_NUM_THREADS="1",
        HF_HUB_OFFLINE="1",
        CUDA_VISIBLE_DEVICES=visible,
        XLA_PYTHON_CLIENT_PREALLOCATE="false",
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONOPTIMIZE="",
    )
    if not visible:
        env["JAX_PLATFORMS"] = "cpu"
    else:
        env.pop("JAX_PLATFORMS", None)
    if "bin" in profile:
        env["PATH"] = profile["bin"] + os.pathsep + env.get("PATH", os.defpath)
    # Some JAX wheels require their matching ptxas and cuDNN. Keep the override
    # local to the selected CUDA process, including when CPU uses the same Python.
    if visible and "cuda_toolkit" in profile:
        toolkit = Path(profile["cuda_toolkit"])
        if not (toolkit / "bin" / "ptxas").is_file():
            raise DeviceUnavailable("The configured CUDA toolkit lacks ptxas.")
        env.pop("LD_LIBRARY_PATH", None)
        env["PATH"] = str(toolkit / "bin") + os.pathsep + env["PATH"]
        env["XLA_FLAGS"] = f"--xla_gpu_cuda_data_dir={toolkit}"
    if "assets" in profile:
        env[key.upper() + "_DATA"] = profile["assets"]
    for variant, folder in profile.get("asset_variants", {}).items():
        if not re.fullmatch(r"[A-Z0-9_]+", variant) or not Path(folder).is_absolute():
            raise ValueError("Invalid local model variant profile.")
        env[f"{key.upper()}_{variant}_DATA"] = folder
    for env_name, env_val in profile.get("env", {}).items():
        env[env_name] = env_val
    return python, env


def unavailable_reason(
    key: str, *, folder: Path | None = None, profile: dict | None = None
) -> str | None:
    """Report a portable reason for a missing worker without leaking host paths."""
    folder = paths[key] if folder is None else folder
    for name in ("api.py", "schema.json", "examples/request.json", "README.md"):
        if not (folder / name).is_file():
            return f"Missing {name}"
    profile = read_profiles().get(key) if profile is None else profile
    if not profile and key in INSTANT_TOOLS:
        profile = {"python": sys.executable}
    if not profile:
        return "No local worker profile"
    if not valid_profile(profile, key):
        return "Invalid worker profile"
    python = Path(profile.get("python", ""))
    if (
        not python.is_absolute()
        or not python.is_file()
        or not os.access(python, os.X_OK)
    ):
        return "Python worker is unavailable"
    for name in ("bin", "assets"):
        if name in profile:
            base = Path(profile[name])
            if not base.is_absolute() or not base.is_dir():
                return f"Configured {name} directory is unavailable"
    for env_val in profile.get("env", {}).values():
        if not Path(env_val).exists():
            return "Configured env path is unavailable"
    spec = json.loads((folder / "schema.json").read_text())
    try:
        profile = data_profile(folder, profile, spec)
    except (ValueError, OSError):
        return "Resource mirror is missing files or differs from the profile"
    search = os.pathsep.join(
        part
        for part in (profile.get("bin"), os.environ.get("PATH", os.defpath))
        if part
    )
    for binary in spec.get("binaries", []):
        selected = shutil.which(binary, path=search)
        if not selected:
            return f"Missing executable {binary}"
        link = resource_dir(folder) / "bin" / binary
        if link.is_symlink() and (not link.exists() or not link.samefile(selected)):
            return f"Resource mirror selects a different {binary} executable"
    data = Path(profile.get("assets", folder / "data"))
    for name in spec.get("assets", []):
        asset = data / name
        if (
            not asset.is_file()
            or not os.access(asset, os.R_OK)
            or not asset.stat().st_size
        ):
            return f"Missing or empty resource {name}"
    return None


def configured(key: str) -> bool:
    return unavailable_reason(key) is None


def verified(key: str, record: dict) -> bool:
    """Expose only workers whose default operation passed a current copy-out check."""
    try:
        return (
            record.get("real") == "PASS"
            and record.get("standalone_sha256") == operation_digest(paths[key])
            and record.get("package_sha256") == package_digest(paths[key])
            and configured(key)
        )
    except (OSError, ValueError):
        return False


async def execute(key: str, folder: Path, inputs: dict, python: str, env: dict) -> dict:
    """Run one verified package outside the project and clean up its process group."""
    import asyncio
    import signal
    import tempfile

    payload = json.dumps(inputs, allow_nan=False).encode()
    if not env.get("ENZYME_OUTPUT_DIR"):
        if "site-packages" not in ROOT.parts and os.access(ROOT, os.W_OK):
            out_dir = ROOT / "outputs" / key
        else:
            base = Path.cwd() if os.access(Path.cwd(), os.W_OK) else Path(tempfile.gettempdir())
            out_dir = base / "zymekit_outputs" / key
        env["ENZYME_OUTPUT_DIR"] = str(out_dir)
    with tempfile.TemporaryDirectory(prefix="enzyme-tools-") as tmp:
        proc = await asyncio.create_subprocess_exec(
            python,
            "-B",
            str(folder / "api.py"),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=tmp,
            env=env,
            start_new_session=True,
        )
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(payload), 650)
        except BaseException:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            await proc.wait()
            raise
    if proc.returncode or not stdout:
        raise RuntimeError("Worker did not complete.")
    data = json.loads(stdout)
    if (
        not isinstance(data, dict)
        or data.get("ok") is not True
        or data.get("tool") != key
        or not isinstance(data.get("result"), dict)
    ):
        raise RuntimeError("Invalid worker response.")
    json.dumps(data, allow_nan=False)
    return data
