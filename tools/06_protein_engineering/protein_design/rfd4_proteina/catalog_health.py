"""Read the RFD4-Proteina catalog entry over MCP without invoking a worker."""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

KEY = "rfd4_proteina"


async def inspect_catalog(client: ClientSession) -> dict:
    """Read discovery and metadata from an initialized MCP session."""
    async def read(name: str, **arguments) -> dict:
        reply = await client.call_tool(name, arguments)
        if reply.isError or not isinstance(reply.structuredContent, dict):
            raise RuntimeError(f"Unable to read {name}.")
        return reply.structuredContent

    rows = (await read("list_tools", deployed_only=False))["result"]
    matches = [row for row in rows if row["tool_key"] == KEY]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one catalog entry, found {len(matches)}.")
    info = await read("get_tool_info", tool_key=KEY)
    current = info["current"]
    if any(current[field] != matches[0][field] for field in ("tool_key", "deployed", "status")):
        raise RuntimeError("Discovery and metadata disagree.")
    history = info["links"]["historical_record"]
    if not isinstance(history, dict) or history.get("interface") != "CLI":
        raise RuntimeError("The historical CLI record is missing or invalid.")
    return {
        "catalog_access": "ok",
        "tool_key": KEY,
        "deployed": current["deployed"],
        "status": current["status"],
        "historical_record": history,
    }


async def main() -> dict:
    server = Path(__file__).resolve().parents[4] / "server.py"
    params = StdioServerParameters(
        command=sys.executable, args=["-B", str(server)], env={"CUDA_VISIBLE_DEVICES": ""}
    )
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        await client.initialize()
        return await inspect_catalog(client)


if __name__ == "__main__":
    try:
        result = asyncio.run(main())
    except Exception:
        print(json.dumps({"catalog_access": "error", "tool_key": KEY,
                          "error": "Could not verify the local MCP catalog entry."}))
        sys.exit(1)
    print(json.dumps(result, allow_nan=False))
