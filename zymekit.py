"""Distinctive public Python and CLI entry point for ZymeKit.

Python usage:
    import zymekit

    tools = zymekit.list_tools()
    result = zymekit.run("blastp", **zymekit.example("blastp"))

CLI usage:
    python zymekit.py list [--all] [--module ...] [--category ...]
    python zymekit.py search <query>
    python zymekit.py info <tool_key>
    python zymekit.py schema <tool_key>
    python zymekit.py example <tool_key>
    python zymekit.py verify <tool_key> [<tool_key> ...] [--timeout 900]
    python zymekit.py run <tool_key> --example [--device cpu|cuda|auto] [--batch-size N|auto] [--output out.json]
    python zymekit.py run <tool_key> --file path/to/request.json
    python zymekit.py run <tool_key> --param top_k=10 --param threshold=0.5 --sequence MKT...

All ``tool_key`` lookups are strictly case-sensitive.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from importlib import metadata as _importlib_metadata
from pathlib import Path
from typing import Any

from tools.api import (
    Scheduler,
    ToolError,
    call,
    call_async,
    example,
    info,
    list_tools,
    metadata,
    refresh,
    run,
    schema,
    search,
)

def _read_pyproject_version() -> str:
    pyproject = Path(__file__).resolve().parent / "pyproject.toml"
    try:
        import tomllib

        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        version = data.get("project", {}).get("version")
        if isinstance(version, str) and version.strip():
            return version.strip()
    except (OSError, ValueError):
        pass
    return "0.0.0+unknown"


try:
    __version__ = _importlib_metadata.version("zymekit")
except _importlib_metadata.PackageNotFoundError:
    __version__ = _read_pyproject_version()

__all__ = [
    "__version__",
    "Scheduler",
    "ToolError",
    "call",
    "call_async",
    "example",
    "info",
    "list_tools",
    "metadata",
    "recommend_batch_size",
    "refresh",
    "run",
    "schema",
    "search",
]


def _gpu_free_memory_mib() -> int | None:
    """Query free VRAM on physical GPU 0 via nvidia-smi without importing CUDA."""
    try:
        out = subprocess.run(
            ["nvidia-smi", "-i", "0", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        ).stdout.strip()
        first = out.splitlines()[0].strip() if out else ""
        return int(first)
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


def recommend_batch_size(device: str = "auto") -> int:
    """Return an adaptive batch size based on free VRAM on physical GPU 0."""
    if device == "cpu":
        return 1
    free_mib = _gpu_free_memory_mib()
    if free_mib is None:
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


def _coerce_value(raw: str, prop_schema: dict[str, Any] | None) -> Any:
    """Coerce a CLI string value using the tool's JSON Schema property definition."""
    if prop_schema is None:
        try:
            return json.loads(raw)
        except ValueError:
            return raw
    declared = prop_schema.get("type")
    types = set(declared) if isinstance(declared, list) else ({declared} if isinstance(declared, str) else set())
    if raw.lower() == "null" and "null" in types:
        return None
    if "boolean" in types and raw.lower() in ("true", "false", "1", "0", "yes", "no"):
        return raw.lower() in ("true", "1", "yes")
    if "integer" in types:
        try:
            return int(raw)
        except ValueError:
            pass
    if "number" in types:
        try:
            return float(raw)
        except ValueError:
            pass
    if "array" in types or "object" in types:
        try:
            return json.loads(raw)
        except ValueError as exc:
            raise ToolError("INVALID_INPUT", f"Expected valid JSON for value {raw!r}.", "inputs") from exc
    return raw


def _parse_extra_flags(extras: list[str], props: dict[str, Any]) -> dict[str, Any]:
    """Parse arbitrary ``--param-name value`` / ``--param_name=value`` CLI overrides."""
    overrides: dict[str, Any] = {}
    i = 0
    while i < len(extras):
        token = extras[i]
        if not token.startswith("--"):
            raise ToolError("INVALID_INPUT", f"Unexpected positional argument: {token}", "inputs")
        body = token[2:]
        if "=" in body:
            name, raw_val = body.split("=", 1)
            i += 1
        else:
            name = body
            if i + 1 >= len(extras) or extras[i + 1].startswith("--"):
                raw_val = "true"
                i += 1
            else:
                raw_val = extras[i + 1]
                i += 2
        key = name if name in props else name.replace("-", "_")
        overrides[key] = _coerce_value(raw_val, props.get(key))
    return overrides


def _cli_main(argv: list[str]) -> tuple[Any, Path | None]:
    parser = argparse.ArgumentParser(
        prog="zymekit",
        description="Unified ZymeKit Python and CLI runner (case-sensitive tool_key).",
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    list_p = sub.add_parser("list", help="List available tools.")
    list_p.add_argument("--all", action="store_true", help="Include unavailable catalog entries.")
    list_p.add_argument("--module")
    list_p.add_argument("--category")
    list_p.add_argument("--json", action="store_true", help="Print raw JSON output.")

    search_p = sub.add_parser("search", help="Search tools by key, name or description.")
    search_p.add_argument("query")
    search_p.add_argument("--all", action="store_true")
    search_p.add_argument("--limit", type=int, default=10)
    search_p.add_argument("--json", action="store_true", help="Print raw JSON output.")

    for cmd_name in ("info", "schema", "example"):
        p = sub.add_parser(cmd_name, help=f"Inspect {cmd_name} for a tool_key.")
        p.add_argument("key")
        if cmd_name == "info":
            p.add_argument("--json", action="store_true", help="Print raw JSON output.")

    run_p = sub.add_parser("run", help="Run one tool with full CLI parameter support.")
    run_p.add_argument("key", help="Case-sensitive tool_key (e.g. hit_ec, catpred, esmfold).")
    src = run_p.add_mutually_exclusive_group()
    src.add_argument("--example", action="store_true", help="Start from the tool's bundled example request.")
    src.add_argument("--json", metavar="OBJECT", help="JSON object input.")
    src.add_argument("--file", "--input", dest="file", metavar="PATH", help="Read JSON object input from file or '-' for stdin.")
    run_p.add_argument("--output", metavar="PATH", help="Write the full JSON response to PATH.")
    run_p.add_argument("--device", choices=["cpu", "cuda", "auto"], help="Target compute device.")
    run_p.add_argument(
        "--batch-size",
        metavar="N|auto",
        help="Batch size or 'auto' (adaptive to free VRAM on GPU 0). Passed to tools whose schema accepts batch_size.",
    )
    run_p.add_argument(
        "--param",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Override any schema input field (repeatable).",
    )

    verify_p = sub.add_parser("verify", help="Verify one or more installed tools locally.")
    verify_p.add_argument("keys", nargs="+", help="One or more case-sensitive tool keys to verify.")
    verify_p.add_argument("--timeout", type=int, default=900, help="Per-tool verification timeout in seconds.")

    res_p = sub.add_parser("resources", help="Inspect or sync the local data mirror.")
    res_p.add_argument("mode", choices=["plan", "check", "sync"])
    res_p.add_argument("keys", nargs="*")

    doc_p = sub.add_parser("doctor", help="Diagnose local Python, GPU, Conda, config, tools, and databases.")
    doc_p.add_argument("--json", action="store_true", help="Print raw JSON output.")

    mcp_p = sub.add_parser("mcp", help="Launch the ZymeKit MCP 2.0 server.")
    mcp_p.add_argument("--transport", choices=["stdio", "streamable-http", "sse"], default="stdio")
    mcp_p.add_argument("--host", default="127.0.0.1")
    mcp_p.add_argument("--port", type=int, default=8765)

    args, extras = parser.parse_known_args(argv)
    if args.command == "doctor":
        if extras:
            parser.error(f"unrecognized arguments: {' '.join(extras)}")
        return _run_doctor(), (None if args.json else "__TABLE_INFO__")
    if args.command == "mcp":
        if extras:
            parser.error(f"unrecognized arguments: {' '.join(extras)}")
        try:
            import server as _mcp_server
        except ModuleNotFoundError as exc:
            raise ToolError(
                "DEPENDENCY_MISSING",
                "MCP server requires the optional 'mcp' extra: pip install 'zymekit[mcp]'",
                "mcp",
            ) from exc

        _mcp_server.main(["--transport", args.transport, "--host", args.host, "--port", str(args.port)])
        return None, "__SILENT__"
    if args.command == "verify":
        if extras:
            parser.error(f"unrecognized arguments: {' '.join(extras)}")
        from scripts.verify import verify

        return verify(args.keys, timeout=args.timeout), "__VERIFY__"
    if args.command == "resources":
        from scripts.resources import sync

        return sync(args.mode, args.keys), None
    if args.command == "list":
        if extras:
            parser.error(f"unrecognized arguments: {' '.join(extras)}")
        fmt = None if args.json else ("__TABLE_LIST__" if args.all else "__TABLE_LIST_VERIFIED__")
        return list_tools(not args.all, args.category, args.module), fmt
    if args.command == "search":
        if extras:
            parser.error(f"unrecognized arguments: {' '.join(extras)}")
        return search(args.query, not args.all, args.limit), (None if args.json else "__TABLE_LIST__")
    if args.command in ("info", "schema", "example"):
        if extras:
            parser.error(f"unrecognized arguments: {' '.join(extras)}")
        data = {"info": info, "schema": schema, "example": example}[args.command](args.key)
        fmt = "__TABLE_INFO__" if (args.command == "info" and not args.json) else None
        return data, fmt

    # run command
    spec = schema(args.key)
    props = spec.get("inputs", {}).get("properties", {})

    if args.example:
        request: dict[str, Any] = dict(example(args.key))
    elif args.json is not None:
        parsed = json.loads(args.json)
        if not isinstance(parsed, dict):
            raise ToolError("INVALID_INPUT", "Expected a JSON object for --json.", "inputs")
        request = parsed
    elif args.file is not None:
        raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8-sig")
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ToolError("INVALID_INPUT", "Expected a JSON object in --file.", "inputs")
        request = parsed
    else:
        request = {}

    for item in args.param:
        if "=" not in item:
            raise ToolError("INVALID_INPUT", f"Expected KEY=VALUE for --param, got {item!r}.", "inputs")
        k, v = item.split("=", 1)
        request[k] = _coerce_value(v, props.get(k))

    if extras:
        request.update(_parse_extra_flags(extras, props))

    if args.device is not None:
        request["device"] = args.device

    effective_batch: int | None = None
    if args.batch_size is not None:
        if args.batch_size == "auto":
            effective_batch = recommend_batch_size(request.get("device", "auto"))
        else:
            try:
                effective_batch = int(args.batch_size)
                if effective_batch < 1:
                    raise ValueError
            except ValueError as exc:
                raise ToolError("INVALID_INPUT", "--batch-size must be a positive integer or 'auto'.", "batch_size") from exc
        if "batch_size" in props:
            request["batch_size"] = effective_batch

    response = call(args.key, request)
    if effective_batch is not None and isinstance(response, dict):
        response.setdefault("cli_batch_size", effective_batch)
    out_path = Path(args.output) if args.output else None
    return response, out_path


def _run_doctor() -> dict[str, Any]:
    """Zero-import local health diagnostic for Python, GPU, Conda, tools, and databases."""
    import importlib.util
    import shutil
    from tools import databases as _dbs

    conda_bin = shutil.which("mamba") or shutil.which("conda")
    free_mib = _gpu_free_memory_mib()
    inventory = list_tools(deployed_only=False)
    deployed = sum(1 for row in inventory if row.get("deployed"))
    db_rows = _dbs.list_databases()
    db_avail = sum(1 for row in db_rows if row.get("available_locally"))
    local_cfg = Path(__file__).resolve().parent / "local.json"
    return {
        "version": __version__,
        "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "mcp_installed": importlib.util.find_spec("mcp") is not None,
        "conda_or_mamba": conda_bin or "not found",
        "gpu0_free_mib": free_mib,
        "recommended_batch_size": recommend_batch_size("auto"),
        "local_json_present": local_cfg.is_file(),
        "tools_deployed": f"{deployed} / {len(inventory)}",
        "databases_available": f"{db_avail} / {len(db_rows)}",
        "mcp_entrypoint": "zymekit-mcp (or: zymekit mcp --transport streamable-http --port 8765)",
    }


def _format_tool_table(rows: list[dict[str, Any]], *, verified_only: bool = False) -> str:
    if not rows:
        if verified_only:
            return (
                "No verified tools yet. Run 'python zymekit.py list --all' to see the catalog, "
                "install a toolkit, then 'python zymekit.py verify <tool_key>'."
            )
        return "No matching tools found."
    key_w = max(8, *(len(str(r.get("tool_key", ""))) for r in rows))
    mod_w = max(6, *(len(str(r.get("module", ""))) for r in rows))
    st_w = max(6, *(len(str(r.get("status", ""))) for r in rows))
    lines = [f"{'TOOL_KEY':<{key_w}}  {'MODULE':<{mod_w}}  {'DEPLOYED':<8}  {'STATUS':<{st_w}}  LABEL"]
    lines.append("-" * len(lines[0]))
    deployed = 0
    for r in rows:
        is_dep = bool(r.get("deployed"))
        if is_dep:
            deployed += 1
        dep_s = "yes" if is_dep else "no"
        label = str(r.get("label", ""))
        lines.append(
            f"{str(r.get('tool_key', '')):<{key_w}}  {str(r.get('module', '')):<{mod_w}}  {dep_s:<8}  {str(r.get('status', '')):<{st_w}}  {label}"
        )
    lines.append("")
    lines.append(f"Summary: {deployed} deployed / {len(rows)} total")
    return "\n".join(lines)


def _format_info(data: dict[str, Any]) -> str:
    lines = []
    for k, v in data.items():
        if isinstance(v, (dict, list)):
            lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
        else:
            lines.append(f"{k}: {v}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    try:
        refresh()
        result, out_path = _cli_main(sys.argv[1:] if argv is None else argv)
    except ToolError as exc:
        result, out_path = exc.response(), None
    except (OSError, RuntimeError, ValueError, ImportError, subprocess.SubprocessError) as exc:
        result, out_path = {"ok": False, "code": "CONFIGURATION_ERROR", "error": str(exc)}, None
    if out_path == "__SILENT__":
        return 0
    if out_path == "__VERIFY__" and isinstance(result, list):
        failed = False
        for item in result:
            status = "PASS" if item.get("ok") else f"FAIL: {item.get('reason', 'unknown error')}"
            print(f"{item.get('tool_key', '')}: {status}")
            if not item.get("ok"):
                failed = True
        return 1 if failed else 0
    if out_path in ("__TABLE_LIST__", "__TABLE_LIST_VERIFIED__") and isinstance(result, list):
        print(_format_tool_table(result, verified_only=(out_path == "__TABLE_LIST_VERIFIED__")))
        return 0
    if out_path == "__TABLE_INFO__" and isinstance(result, dict):
        print(_format_info(result))
        return 0
    text = json.dumps(result, ensure_ascii=False, allow_nan=False)
    if out_path is not None and isinstance(out_path, Path):
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
    print(text)
    return int(isinstance(result, dict) and result.get("ok") is False)


if __name__ == "__main__":
    sys.exit(main())
