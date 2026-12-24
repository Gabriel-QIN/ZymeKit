"""Report CPU worker sharing without disclosing private paths or loading models."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime import paths, read_profiles, unavailable_reason


def check_packages(launcher: str) -> str:
    """Report environment-wide dependency health without publishing pip output."""
    try:
        command = [launcher, "-I", "-B", "-m", "pip", "check"]
        result = subprocess.run(
            command, cwd=Path(__file__).resolve().parents[1],
            env={**os.environ, "CUDA_VISIBLE_DEVICES": "", "PIP_NO_INDEX": "1",
                 "PIP_DISABLE_PIP_VERSION_CHECK": "1"},
            text=True, capture_output=True, timeout=90,
        )
    except (OSError, subprocess.SubprocessError):
        return "ERROR"
    if result.returncode == 0:
        return "PASS"
    if "No module named pip" in result.stderr:
        return "PIP_UNAVAILABLE"
    if result.returncode == 1 and any(
        marker in result.stdout for marker in (" has requirement ", " requires ", " is not supported ")
    ):
        return "CONFLICT"
    return "ERROR"


def inspect_workers(*, packages: bool = False) -> dict:
    profiles = read_profiles()
    groups = defaultdict(list)
    missing_api = []
    unavailable = {}
    for key, folder in sorted(paths.items()):
        if not (folder / "api.py").is_file():
            missing_api.append(key)
            continue
        profile = profiles.get(key)
        reason = unavailable_reason(key, profile=profile)
        if reason:
            unavailable[key] = reason
            continue
        # Resolving symlinks would collapse distinct venv launchers into their base Python.
        groups[profile["python"]].append(key)

    workers = []
    for launcher, keys in groups.items():
        try:
            proc = subprocess.run(
                [launcher, "-I", "-B", "-S", "-c",
                 "import sys; print('.'.join(map(str,sys.version_info[:3])))"],
                env={**os.environ, "CUDA_VISIBLE_DEVICES": ""},
                text=True, capture_output=True, check=True, timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            unavailable.update(dict.fromkeys(keys, "CPU interpreter probe failed"))
            continue
        group = {"python": proc.stdout.strip(), "keys": keys}
        if packages:
            group["pip_check"] = check_packages(launcher)
        workers.append(group)
    return {
        "registrations": len(paths),
        "shared_keys": sum(len(w["keys"]) for w in workers if len(w["keys"]) > 1),
        "single_key_launchers": sum(len(w["keys"]) == 1 for w in workers),
        "launcher_count": len(workers),
        "unavailable_workers": unavailable,
        "missing_api": missing_api,
        "workers": workers,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", action="store_true",
                        help="Also run offline pip check once per CPU launcher.")
    args = parser.parse_args()
    report = inspect_workers(packages=args.packages)
    print(json.dumps(report, indent=2))
    if report["unavailable_workers"]:
        sys.exit(1)
    if args.packages and any(w["pip_check"] != "PASS" for w in report["workers"]):
        sys.exit(2)
