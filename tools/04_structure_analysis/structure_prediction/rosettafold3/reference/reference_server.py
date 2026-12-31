"""Local stdio adapter for the fixed 5VHT regression. No global registration."""

import asyncio
import json
import os
from pathlib import Path
from typing import Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent
from pydantic import BaseModel, ConfigDict

from api import Case, HERE

service = FastMCP("rf3-reference")


class Options(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["single", "batch"] = "single"
    case: Case | None = None


async def worker(options: Options) -> dict:
    python = os.environ.get("RF3_PYTHON", "")
    if not Path(python).is_absolute() or not os.access(python, os.X_OK):
        raise RuntimeError("Set RF3_PYTHON to the Foundry interpreter.")
    args = [options.mode]
    if options.case is not None:
        args.extend(["--case", options.case])
    proc = await asyncio.create_subprocess_exec(
        python, "-B", str(HERE / "api.py"), *args,
        stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
        env=dict(os.environ, WANDB_MODE="disabled", OMP_NUM_THREADS="4"),
    )
    try:
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=900)
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
    if not stdout:
        raise RuntimeError("RF3 worker returned no response. Check stderr.")
    output = json.loads(stdout)
    if proc.returncode and output["ok"]:
        raise RuntimeError("RF3 worker failed.")
    return output


@service.tool()
async def run_tool(tool_key: Literal["rf3_5vht"], inputs: Options) -> CallToolResult:
    """Run the official 5VHT benchmark on GPU 0. Batch includes both MSA settings."""
    try:
        if inputs.mode == "batch" and inputs.case is not None:
            raise ValueError("Omit case for batch.")
        response = await worker(inputs)
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        response = {"ok": False, "tool": tool_key, "error": str(error) or type(error).__name__}
    return CallToolResult(
        isError=not response["ok"], structuredContent=response,
        content=[TextContent(type="text", text=json.dumps(response, allow_nan=False))],
    )


if __name__ == "__main__":
    service.run(transport="stdio")
