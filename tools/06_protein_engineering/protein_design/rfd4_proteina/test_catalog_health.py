"""Exercise the local stdio catalog and the real unavailable-backend contract."""

import asyncio
import json
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from catalog_health import KEY, inspect_catalog

HERE = Path(__file__).resolve().parent


async def check() -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-B", str(HERE.parents[3] / "server.py")],
        env={"CUDA_VISIBLE_DEVICES": ""},
    )
    schema = json.loads((HERE / "audit.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        await client.initialize()
        public = {t.name: t for t in (await client.list_tools()).tools}
        for name in ("list_tools", "search_tools", "get_tool_info", "run_tool"):
            Draft202012Validator.check_schema(public[name].inputSchema)
        state = await inspect_catalog(client)
        assert state["deployed"] is False and state["status"] == "POLICY_RESTRICTED"
        history = yaml.safe_load((HERE / "links.yaml").read_text())["historical_record"]
        assert state["historical_record"] == history
        assert history["inference_independently_verified"] is False
        for deployed_only in (True, False):
            reply = await client.call_tool("search_tools", {"query": KEY, "deployed_only": deployed_only})
            assert not reply.isError
            ids = [row["tool_key"] for row in reply.structuredContent["result"]]
            assert ids.count(KEY) == int(not deployed_only)
        for mode in ({"inputs": {}}, {"use_example": True}):
            args = {"tool_key": KEY, **mode}
            Draft202012Validator(public["run_tool"].inputSchema).validate(args)
            reply = await client.call_tool("run_tool", args)
            Draft202012Validator(schema).validate({
                "tool_key": KEY, "isError": reply.isError,
                "structuredContent": reply.structuredContent,
            })
            assert json.loads(reply.content[0].text) == reply.structuredContent
        print("PASS catalog, metadata, filtered search and two structured rejections. No model run.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for these tests.")
    asyncio.run(check())
