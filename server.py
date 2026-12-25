"""Local stdio service using the same verified workers as the Python and CLI entry point."""

import json
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent

from tools import api, databases

service = FastMCP("zymekit")
scheduler = api.Scheduler()


@service.tool()
def workspace_info() -> dict[str, Any]:
    """Show local capabilities without exposing environment variables."""
    inventory = api.list_tools(deployed_only=False)
    dbs = databases.list_databases()
    return {
        "backend": "local",
        "deployed": sum(row["deployed"] for row in inventory),
        "catalog": len(inventory),
        "databases_available": sum(row["available_locally"] for row in dbs),
        "databases_catalog": len(dbs),
        "parallelism": 4,
        "device_policy": {
            "default": "cpu",
            "cuda": "physical GPU 0 only",
            "gpu_parallelism": 1,
        },
    }


@service.tool()
def list_databases(
    category: str | None = None,
    search_engine: str | None = None,
    available_only: bool = False,
) -> list[dict[str, Any]]:
    """List ZymeScientist & ZymeKit enzyme mining and reference databases with local availability."""
    return databases.list_databases(
        category=category,
        search_engine=search_engine,
        available_only=available_only,
    )


@service.tool()
def search_databases(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search mining and reference databases by name, biome, search engine, or description."""
    return databases.search_databases(query=query, limit=limit)


@service.tool()
def get_database_info(db_key: str) -> dict[str, Any]:
    """Read full description, source, download instructions, and local paths for one database."""
    return databases.get_database_info(db_key)


@service.tool()
def list_tools(deployed_only: bool = True, category: str | None = None) -> list[dict]:
    """List registered operations and optional catalog-only entries."""
    return api.list_tools(deployed_only, category)


@service.tool()
def search_tools(query: str, deployed_only: bool = True, limit: int = 10) -> list[dict]:
    """Search for an exact key, alias, name or description."""
    return api.search(query, deployed_only, limit)


@service.tool()
def get_tool_schema(tool_key: str) -> dict[str, Any]:
    """Read the verified operation schema without importing its scientific libraries."""
    spec = api.schema(tool_key)
    return {
        "description": spec["description"],
        "input_schema": spec["inputs"],
        "output_schema": spec["outputs"],
        "has_example": True,
    }


@service.tool()
def get_tool_info(tool_key: str) -> dict[str, Any]:
    """Read local verification and source information."""
    return api.metadata(tool_key)


@service.tool()
def get_tool_example(tool_key: str) -> dict[str, Any]:
    """Return an executable example for an installed operation."""
    return api.example(tool_key)


@service.tool()
async def run_tool(
    tool_key: str,
    inputs: dict | None = None,
    use_example: bool = False,
    device: str | None = None,
    batch_size: int | str | None = None,
) -> CallToolResult:
    """Run one local operation with explicit inputs or its bundled example."""
    response = await scheduler.invoke(
        tool_key, inputs, use_example, device=device, batch_size=batch_size
    )
    return CallToolResult(
        isError=not response["ok"],
        structuredContent=response,
        content=[TextContent(type="text", text=json.dumps(response, allow_nan=False))],
    )


if __name__ == "__main__":
    service.run(transport="stdio")
