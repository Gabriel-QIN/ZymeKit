"""Exercise both modes over stdio using the real local RF3 interpreter."""

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from api import CASES, HERE, call


async def main():
    assert not call("batch", "with_msa")["ok"]
    assert not call("single", "other")["ok"]
    server = StdioServerParameters(
        command=sys.executable,
        args=["-B", str(HERE / "reference_server.py")],
        env={k: os.environ[k] for k in (
            "RF3_PYTHON", "CUDA_VISIBLE_DEVICES", "ROSETTAFOLD3_DATA", "ENZYME_OUTPUT_DIR"
        ) if k in os.environ},
    )
    async with stdio_client(server) as streams, ClientSession(*streams) as client:
        await client.initialize()
        assert [t.name for t in (await client.list_tools()).tools] == ["run_tool"]
        for invalid in ({"mode": "batch", "case": "with_msa"}, {"inputs": "other.json"}):
            response = await client.call_tool("run_tool", {"tool_key": "rf3_5vht", "inputs": invalid})
            assert response.isError
        files = set()
        for mode in ("single", "batch"):
            response = await client.call_tool(
                "run_tool", {"tool_key": "rf3_5vht", "inputs": {"mode": mode}}
            )
            assert not response.isError, response.content
            payload = response.structuredContent
            assert payload["ok"] and json.loads(response.content[0].text) == payload
            result = payload["result"]
            assert result["device"] == "cuda" and result["inference_executed"]
            assert [item["case"] for item in result["items"]] == list(CASES[:1 if mode == "single" else 2])
            for item in result["items"]:
                model = Path(item["model"])
                assert model.stat().st_size > 0 and model not in files
                files.add(model)
                assert json.loads(Path(item["summary"]).read_text())["ptm"] == item["ptm"]
                assert item["ca_counts"] == {"A": 99, "B": 99}
            print(json.dumps(payload), flush=True)
            failed = {i["case"]: i["ptm"] for i in result["items"] if i["ptm"] <= 0.8}
            assert result["passed"] == (not failed), "Inconsistent benchmark result"
            assert not failed, f"{mode} pTM must exceed 0.8. Below threshold: {failed}"


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    asyncio.run(main())
