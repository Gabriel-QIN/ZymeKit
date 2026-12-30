"""Public unit tests for ZymeKit MCP 2.0 server features (no GPU or network required)."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("mcp")

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server  # noqa: E402


def test_workspace_info_exposes_mcp2_features() -> None:
    info = server.workspace_info()
    assert info["backend"] == "local"
    assert info["catalog"] > 0
    assert info["features"]["async_jobs"] is True
    assert info["features"]["compact_mode"] is True
    assert info["features"]["recommend_tools"] is True
    assert "streamable-http" in info["features"]["transports"]


def test_recommend_tools_matches_intents() -> None:
    res = server.recommend_tools("design thermostable PETase mutants with lower ddG", has_gpu=True, limit=6)
    keys = [r["tool_key"] for r in res["recommendations"]]
    assert keys, "Expected non-empty tool recommendations"
    assert any(k in keys for k in ("rasp", "seq2tm", "temstapro", "thermompnn", "evmutation"))


def test_resources_and_prompts_registered() -> None:
    prompts = asyncio.run(server.service.list_prompts())
    prompt_names = {p.name for p in prompts}
    assert {
        "discover_thermostable_enzyme",
        "active_site_audit",
        "rational_mutation_scan",
        "wetlab_dbtl_round2",
        "holo_enzyme_md",
        "expression_ready_gene",
    }.issubset(prompt_names)

    resources = asyncio.run(server.service.list_resources())
    uris = {str(r.uri) for r in resources}
    assert {"zymekit://catalog", "zymekit://databases", "zymekit://workflows"}.issubset(uris)

    wf_json = json.loads(server.resource_workflows())
    assert "discover_thermostable_enzyme" in wf_json


def test_compact_value_trims_large_payloads() -> None:
    big = {"items": list(range(50)), "note": "x" * 2000}
    comp = server._compact_value(big, max_list=5, max_str=100)
    assert len(comp["items"]) == 6
    assert "more items" in comp["items"][-1]
    assert "truncated" in comp["note"]


def test_job_status_unknown_and_list_jobs() -> None:
    assert server.job_status("nonexistent")["code"] == "NOT_FOUND"
    assert isinstance(server.list_jobs(), list)


def test_instant_tools_zero_config() -> None:
    import runtime
    from tools import api

    expected = {
        "pubchem_lookup",
        "chebi_lookup",
        "chembl_lookup",
        "codon_optimize_gene",
        "md_complex_setup",
    }
    assert expected.issubset(runtime.INSTANT_TOOLS)
    for key in ("codon_optimize_gene", "md_complex_setup"):
        assert runtime.unavailable_reason(key, profile={}) is None
        resp = api.call(key, api.example(key))
        assert resp["ok"] is True, resp


def test_run_tool_compact_call_tool_result() -> None:
    res = asyncio.run(server.run_tool("codon_optimize_gene", use_example=True, compact=True))
    is_error = getattr(res, "is_error", getattr(res, "isError", None))
    structured = getattr(res, "structured_content", getattr(res, "structuredContent", None))
    assert is_error is False
    assert isinstance(structured, dict) and structured["ok"] is True


def test_submit_job_validation_and_lifecycle() -> None:
    bad = asyncio.run(server.submit_job("definitely_unknown_tool", use_example=True))
    assert bad["ok"] is False
    assert bad["code"] == "UNKNOWN_TOOL_KEY"

    async def _run_lifecycle() -> None:
        sub = await server.submit_job("codon_optimize_gene", use_example=True)
        assert sub["ok"] is True and sub["status"] == "running"
        job_id = sub["job_id"]
        await server._JOB_TASKS[job_id]
        st = server.job_status(job_id)
        assert st["ok"] is True and st["status"] == "succeeded"
        out = server.job_result(job_id)
        is_error = getattr(out, "is_error", getattr(out, "isError", None))
        assert is_error is False

    asyncio.run(_run_lifecycle())


def test_zero_config_api_call_without_local_profiles(monkeypatch: pytest.MonkeyPatch) -> None:
    from tools import api

    monkeypatch.setattr(api, "_profiles", {})
    resp = api.call("codon_optimize_gene", api.example("codon_optimize_gene"))
    assert resp["ok"] is True, resp


def test_doctor_reports_version_and_mcp_status() -> None:
    import zymekit

    doc = zymekit._run_doctor()
    assert doc["version"] == zymekit.__version__
    assert isinstance(doc["mcp_installed"], bool)
