"""Discover and run one verified local toolkit from Python or the command line.

python tools/api.py list
python tools/api.py run pca --example
python tools/api.py run pca --json '{"matrix":[[0,1],[1,2],[3,4]],"n_components":1}'

from tools import api
result = api.run("pca", matrix=[[0, 1], [1, 2], [3, 4]], n_components=1)
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
from contextlib import AsyncExitStack
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import runtime
from scripts.audit import ROOT, load, operation_digest, package_digest
from scripts.extensions import registered
from scripts.resources import resource_dir
from scripts.validate_request import invalid_field


class ToolError(RuntimeError):
    """An unsuccessful local call, with a machine-readable code and field."""

    def __init__(self, code: str, message: str, field: str | None = None):
        super().__init__(message)
        self.code = code
        self.field = field

    def response(self) -> dict:
        result = {
            "ok": False,
            "code": self.code,
            "error": str(self),
            "retryable": False,
        }
        if self.field:
            result["field"] = self.field
        return result


def refresh() -> None:
    """Reload evidence and local extensions without importing any scientific SDK."""
    global _rows, _folders, _profiles, _audit, _aliases
    entries = registered()
    rows = {r["id"]: r for r in runtime.catalog}
    folders = runtime.paths.copy()
    profiles = runtime.read_profiles()
    audit = load()
    aliases = {
        r["web_id"]: k for k, r in rows.items() if r.get("web_id") and r["web_id"] != k
    }
    for key, entry in entries.items():
        rows[key] = {name: entry[name] for name in ("title", "module", "category")}
        folders[key] = ROOT / entry["directory"]
        profiles[key] = entry["profile"]
        audit[key] = entry["audit"]
    # A failed reload must leave the existing registry usable.
    _rows, _folders, _profiles, _audit, _aliases = rows, folders, profiles, audit, aliases


if __name__ != "__main__":
    refresh()


def _key(tool_key: str) -> str:
    key = _aliases.get(tool_key, tool_key) if isinstance(tool_key, str) else None
    if key not in _rows:
        raise ToolError("UNKNOWN_TOOL_KEY", "Unknown tool key.", "tool_key")
    return key


def _reason(key: str) -> str | None:
    folder = _folders[key]
    record = _audit.get(key, {})
    if record.get("real") != "PASS":
        if key in runtime.INSTANT_TOOLS and not _profiles.get(key):
            return runtime.unavailable_reason(
                key, folder=folder, profile={"python": sys.executable}
            )
        reason = record.get("reason")
        if isinstance(reason, str) and reason.strip():
            return reason
        return "The standalone verification did not pass."
    try:
        # Check the tested files before interpreting any resource declarations.
        if record["standalone_sha256"] != operation_digest(folder):
            return f"The operation changed. Run 'python zymekit.py verify {key}' to re-verify."
        if record["package_sha256"] != package_digest(folder):
            return f"The package changed. Run 'python zymekit.py verify {key}' to re-verify."
        reason = runtime.unavailable_reason(
            key, folder=folder, profile=_profiles.get(key, {})
        )
        if reason:
            return reason
    except (ValueError, OSError, KeyError):
        return "Incomplete package or verification evidence."
    return None


def _spec(key: str) -> dict:
    if reason := _reason(key):
        raise ToolError("BACKEND_UNAVAILABLE", reason, "tool_key")
    return json.loads((_folders[key] / "schema.json").read_text())


def _summary(key: str) -> dict:
    row, record = _rows[key], _audit.get(key, {})
    reason = _reason(key)
    spec = {} if reason else json.loads((_folders[key] / "schema.json").read_text())
    result = {
        "tool_key": key,
        "label": row["title"],
        "category": row["category"],
        "module": row.get("module", "Legacy"),
        "deployed": not reason,
        "description": reason or spec["description"],
        "status": record.get("status")
        or ("INSTANT" if (not reason and key in runtime.INSTANT_TOOLS) else "PENDING"),
    }
    if reason:
        result["unavailable_reason"] = reason
    else:
        result["devices"] = (
            spec["inputs"]["properties"].get("device", {}).get("enum", ["cpu"])
        )
    if key in _aliases.values():
        result["alias"] = row["web_id"]
    return result


def list_tools(
    deployed_only: bool = True, category: str | None = None, module: str | None = None
) -> list[dict]:
    """List each canonical key once. Include unavailable entries on request."""

    def matches(name, wanted):
        return not wanted or name.casefold().replace(
            " ", "_"
        ) == wanted.casefold().replace(" ", "_")

    selected = (
        _summary(k)
        for k, row in _rows.items()
        if matches(row["category"], category)
        and matches(row.get("module", "Legacy"), module)
    )
    return [row for row in selected if row["deployed"] or not deployed_only]


def search(query: str, deployed_only: bool = True, limit: int = 10) -> list[dict]:
    """Find exact keys, aliases, labels, categories or words in operation descriptions."""
    return search_rows(list_tools(deployed_only), query, limit)


def search_rows(rows: list[dict], query: str, limit: int) -> list[dict]:
    """Search one inventory snapshot, preferring a matching canonical key."""
    needle = query.strip().casefold()
    fields = ("tool_key", "alias", "label", "category", "module", "description")
    hits = [
        item
        for item in rows
        if any(needle in item.get(f, "").casefold() for f in fields)
    ]
    hits.sort(
        key=lambda item: (
            needle != item["tool_key"].casefold(),
            needle not in (item.get("alias", "").casefold(), item["label"].casefold()),
        )
    )
    return hits[: max(0, limit)]


def info(tool_key: str) -> dict:
    """Show actual scope, deployment, verification and relative documentation paths."""
    key = _key(tool_key)
    folder = _folders[key]
    row = _summary(key)
    record = _audit.get(key, {})
    return dict(
        row,
        scope=record.get("reason", "Not yet verified locally."),
        readme=str((folder / "README.md").relative_to(ROOT)),
        data=str(resource_dir(folder).relative_to(ROOT)),
        installation=record.get("install", "Unverified")
        if row["deployed"]
        else "Unavailable",
        standalone=record.get("real", "Unverified")
        if row["deployed"]
        else "Unavailable",
    )


def schema(tool_key: str) -> dict:
    """Read the toolkit's native input, output and resource declarations."""
    return _spec(_key(tool_key))


def example(tool_key: str) -> dict:
    """Return a new copy of the toolkit's documented JSON request."""
    key = _key(tool_key)
    _spec(key)
    return json.loads((_folders[key] / "examples/request.json").read_text())


def metadata(tool_key: str) -> dict:
    """Return public source, license and audit information for the MCP info endpoint."""
    import re
    import yaml

    key = _key(tool_key)
    folder = _folders[key]
    readme = folder / "README.md"
    links = {}
    license_info = {}
    if readme.is_file():
        text = readme.read_text(encoding="utf-8")
        for heading, target in (("Sources", "links"), ("License", "license")):
            match = re.search(rf"### {heading}\s*\n+```yaml\n(.*?)\n```", text, re.S)
            if match:
                try:
                    parsed = yaml.safe_load(match.group(1))
                    if isinstance(parsed, dict):
                        if target == "links":
                            links = parsed
                        else:
                            license_info = parsed
                except yaml.YAMLError:
                    pass
    return {
        "current": info(key),
        "audit": _audit.get(key, {}).copy(),
        "links": links,
        "license": license_info,
    }


def _recommend_batch_size(device: str = "auto") -> int:
    if device == "cpu":
        return 1
    try:
        out = subprocess.run(
            ["nvidia-smi", "-i", "0", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        ).stdout.strip()
        free_mib = int(out.splitlines()[0].strip()) if out else 0
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return 1
    if free_mib >= 40_000:
        return 32
    if free_mib >= 20_000:
        return 16
    if free_mib >= 10_000:
        return 8
    if free_mib >= 4_000:
        return 4
    return 1


class Scheduler:
    """Limit concurrent workers within a single asynchronous application."""

    def __init__(self, slots: int = 4):
        if type(slots) is not int or slots < 1:
            raise ValueError("Use a positive number of worker slots.")
        self.cpu = asyncio.Semaphore(slots)
        self.gpu = asyncio.Lock()

    async def invoke(
        self,
        tool_key: str,
        inputs: dict | None = None,
        use_example: bool = False,
        device: str | None = None,
        batch_size: int | str | None = None,
    ) -> dict:
        """Schedule a single checked request. Never run another tool on its output."""
        try:
            key = _key(tool_key)
            spec = _spec(key)
            if type(use_example) is not bool or use_example == (inputs is not None):
                raise ToolError(
                    "INVALID_INPUT", "Choose either inputs or use_example.", "inputs"
                )
            if use_example:
                inputs = example(key)
            try:
                if not isinstance(inputs, dict) or any(
                    not isinstance(k, str) for k in inputs
                ):
                    raise TypeError()
                # Copy the exact JSON request before an asynchronous validation or queue wait.
                payload = json.loads(json.dumps(inputs, allow_nan=False))
            except (TypeError, ValueError, RecursionError) as exc:
                raise ToolError(
                    "INVALID_INPUT", "Expected a finite JSON object.", "inputs"
                ) from exc
            props = spec["inputs"].get("properties", {})
            if device is not None:
                if device not in ("cpu", "cuda", "auto"):
                    raise ToolError(
                        "INVALID_INPUT",
                        "device must be 'cpu', 'cuda', or 'auto'.",
                        "inputs.device",
                    )
                if "device" in props:
                    allowed = props["device"].get("enum") or []
                    if device == "auto" and allowed and "auto" not in allowed:
                        payload["device"] = "cpu" if "cpu" in allowed else allowed[0]
                    else:
                        payload["device"] = device
                elif device == "cuda":
                    raise ToolError(
                        "BACKEND_UNAVAILABLE",
                        "This tool only supports CPU execution.",
                        "inputs.device",
                    )
            if batch_size is not None:
                if batch_size == "auto":
                    resolved_batch = _recommend_batch_size(
                        payload.get("device", device or "auto")
                    )
                elif type(batch_size) is int and batch_size >= 1:
                    resolved_batch = batch_size
                else:
                    raise ToolError(
                        "INVALID_INPUT",
                        "batch_size must be a positive integer or 'auto'.",
                        "inputs.batch_size",
                    )
                if "batch_size" in props:
                    payload["batch_size"] = resolved_batch
            field = await asyncio.to_thread(invalid_field, spec["inputs"], payload)
            if field:
                raise ToolError(
                    "INVALID_INPUT", "Input does not match the tool schema.", field
                )
            resolved_device = payload.get("device", "cpu")
            python, env = await asyncio.to_thread(
                runtime.worker,
                key,
                resolved_device,
                folder=_folders[key],
                profile=_profiles.get(key, {}),
            )
            async with AsyncExitStack() as stack:
                if env["CUDA_VISIBLE_DEVICES"]:
                    await stack.enter_async_context(self.gpu)
                await stack.enter_async_context(self.cpu)
                response = await runtime.execute(
                    key, _folders[key], payload, python, env
                )
            if await asyncio.to_thread(
                invalid_field, spec["outputs"], response["result"]
            ):
                raise ToolError(
                    "INVALID_OUTPUT", "Worker output does not match the result schema."
                )
            if resolved_device == "cuda" and response["result"].get("device") != "cuda":
                raise ToolError(
                    "BACKEND_UNAVAILABLE",
                    "CUDA execution was not confirmed.",
                    "inputs.device",
                )
            return response
        except ToolError as exc:
            return exc.response()
        except runtime.DeviceUnavailable as exc:
            return ToolError(
                "BACKEND_UNAVAILABLE", str(exc), "inputs.device"
            ).response()
        except TimeoutError:
            return ToolError(
                "TIMEOUT", "The worker exceeded its time limit."
            ).response()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            return ToolError(
                "EXECUTION_FAILED",
                "Local execution failed. Check the inputs and dependencies.",
            ).response()


async def call_async(
    tool_key: str, inputs: dict | None = None, *, use_example: bool = False
) -> dict:
    """Return a structured success or failure from an existing event loop."""
    return await Scheduler().invoke(tool_key, inputs, use_example)


def call(
    tool_key: str, inputs: dict | None = None, *, use_example: bool = False
) -> dict:
    """Return the same structured envelope as the local MCP service."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(call_async(tool_key, inputs, use_example=use_example))
    raise RuntimeError("An event loop is running. Use await call_async(...) instead.")


def run(tool_key: str, /, **parameters) -> dict:
    """Run with the toolkit's keyword arguments and return its result or raise ToolError."""
    response = call(tool_key, parameters)
    if not response["ok"]:
        raise ToolError(response["code"], response["error"], response.get("field"))
    return response["result"]


def register(
    folder: str | Path,
    *,
    label: str | None = None,
    python: str | Path = sys.executable,
    assets: str | Path | None = None,
    bin_dir: str | Path | None = None,
    cuda_python: str | Path | None = None,
    replace: bool = False,
) -> dict:
    """Verify and enroll a trusted local package. Never exposed through MCP."""
    from scripts.extensions import register as enroll

    result = enroll(
        folder,
        label=label,
        python=python,
        assets=assets,
        bin_dir=bin_dir,
        cuda_python=cuda_python,
        replace=replace,
    )
    refresh()
    return result


def _pairs(items: list[tuple]) -> dict:
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate JSON keys.")
    return result


def _main() -> dict | list:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for action in ("list", "search"):
        cmd = commands.add_parser(action)
        cmd.add_argument(
            "--all", action="store_true", help="Include unavailable entries."
        )
        if action == "search":
            cmd.add_argument("query")
            cmd.add_argument("--limit", type=int, default=10)
        else:
            cmd.add_argument("--category")
            cmd.add_argument("--module")
    for action in ("info", "schema", "example", "run"):
        cmd = commands.add_parser(action)
        cmd.add_argument("key")
    source = cmd.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", action="store_true")
    source.add_argument("--json", metavar="OBJECT")
    source.add_argument(
        "--file", metavar="PATH", help="Read JSON from a file or - for stdin."
    )
    cmd.add_argument("--device", choices=["cpu", "cuda", "auto"])
    add = commands.add_parser("register", help="Verify a trusted local extension.")
    add.add_argument("folder")
    add.add_argument("--label")
    add.add_argument("--python", default=sys.executable)
    add.add_argument("--cuda-python")
    add.add_argument("--assets")
    add.add_argument("--bin-dir")
    add.add_argument("--replace", action="store_true")
    resources = commands.add_parser(
        "resources", help="Inspect or create the local data mirror."
    )
    resources.add_argument("mode", choices=["plan", "check", "sync"])
    resources.add_argument("keys", nargs="*")
    args = parser.parse_args()
    if args.command == "resources":
        from scripts.resources import sync

        return sync(args.mode, args.keys)
    if args.command == "register":
        return register(
            args.folder,
            label=args.label,
            python=args.python,
            assets=args.assets,
            bin_dir=args.bin_dir,
            cuda_python=args.cuda_python,
            replace=args.replace,
        )
    if args.command == "list":
        return list_tools(not args.all, args.category, args.module)
    if args.command == "search":
        return search(args.query, not args.all, args.limit)
    if args.command != "run":
        return {"info": info, "schema": schema, "example": example}[args.command](
            args.key
        )
    if args.example:
        request = example(args.key)
    else:
        try:
            raw = (
                args.json
                if args.json is not None
                else (
                    sys.stdin.read()
                    if args.file == "-"
                    else Path(args.file).read_text(encoding="utf-8-sig")
                )
            )
            request = json.loads(raw, object_pairs_hook=_pairs)
            if not isinstance(request, dict):
                raise TypeError()
        except (OSError, TypeError, ValueError, RecursionError) as exc:
            raise ToolError(
                "INVALID_INPUT",
                "Supply one readable JSON object with unique keys.",
                "inputs",
            ) from exc
    if args.device:
        if (
            not args.example
            and "device" in request
            and request["device"] != args.device
        ):
            raise ToolError(
                "INVALID_INPUT", "Conflicting device options.", "inputs.device"
            )
        request["device"] = args.device
    return call(args.key, request)


def main() -> int:
    try:
        refresh()
        result = _main()
    except ToolError as exc:
        result = exc.response()
    except (
        OSError,
        RuntimeError,
        ValueError,
        ImportError,
        subprocess.SubprocessError,
    ) as exc:
        result = {"ok": False, "code": "CONFIGURATION_ERROR", "error": str(exc)}
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return int(isinstance(result, dict) and result.get("ok") is False)


if __name__ == "__main__":
    sys.exit(main())
