"""ZymeKit MCP 2.0 server (stdio, Streamable HTTP, and SSE) with async jobs, prompts, resources, and smart routing."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
import uuid
from typing import Any

try:
    from mcp.server.fastmcp import FastMCP as _MCPServer
except ModuleNotFoundError:
    from mcp.server.mcpserver import MCPServer as _MCPServer
from mcp.types import CallToolResult, TextContent

from tools import api, databases

service = _MCPServer("zymekit")
scheduler = api.Scheduler()

# In-memory ring buffer for background jobs (max 50 entries)
_JOBS: dict[str, dict[str, Any]] = {}
_JOB_TASKS: dict[str, asyncio.Task[dict[str, Any]]] = {}
_MAX_JOBS = 50

# Curated workflow blueprints exposed via MCP Resources & Prompts
WORKFLOWS: dict[str, dict[str, Any]] = {
    "discover_thermostable_enzyme": {
        "title": "Discover Thermostable Enzyme",
        "description": "Cluster metagenomic ORFs, fold top hits, check catalytic geometry, and rank by Tm and kinetics.",
        "steps": ["pyrodigal_orf", "linclust_ultrafast", "mmseqs", "esmfold", "seq2tm", "temstapro", "catpred"],
    },
    "active_site_audit": {
        "title": "Active-Site Geometry & Electrostatics Audit",
        "description": "Inspect binding pockets, tunnels, catalytic residue pKa shifts, and protein-ligand/nucleic interfaces.",
        "steps": ["p2rank", "propka3", "contactseek", "graphbind"],
    },
    "rational_mutation_scan": {
        "title": "Rational Mutation & Epistasis Scan",
        "description": "Combine rapid structure-based ΔΔG scanning with evolutionary coupling and zero-shot PLM consensus.",
        "steps": ["rasp", "thermompnn", "evmutation", "esm1v", "gemme"],
    },
    "wetlab_dbtl_round2": {
        "title": "Wet-Lab DBTL Round-2 Active Learning",
        "description": "Normalize assay plates, calibrate zero-shot predictors, and nominate diverse next-round variants.",
        "steps": ["assay_ingestor", "zero_shot_calibrator", "active_learning_bo", "evolvepro"],
    },
    "holo_enzyme_md": {
        "title": "Holo-Enzyme Complex MD Pipeline",
        "description": "Resolve substrate chemistry, prepare ligand parameterization, and generate OpenMM/GROMACS MD scripts.",
        "steps": ["pubchem_lookup", "chebi_lookup", "md_complex_setup", "openmm"],
    },
    "expression_ready_gene": {
        "title": "Expression-Ready Gene Design",
        "description": "Optimize codons for the target host, avoid cloning conflicts, and prepare construct sequences.",
        "steps": ["codon_optimize_gene", "dnachisel", "ostir"],
    },
}

_INTENT_KEYWORDS: dict[str, tuple[list[str], list[str]]] = {
    "thermostab": (["thermo", "tm", "melting", "heat", "stable", "stability", "topt"], ["seq2tm", "temstapro", "deepstabp", "seq2topt", "rasp", "thermompnn"]),
    "kinetics": (["kcat", "km", "ki", "turnover", "kinetic", "activity", "catalytic rate"], ["kcatnet", "catpred", "catapro", "unikp", "turnup"]),
    "folding": (["fold", "structure", "3d", "pdb", "cif", "alphafold", "complex"], ["esmfold", "chai1", "boltz2", "localcolabfold", "alphafold3"]),
    "mutation": (["mutant", "mutation", "ddg", "variant", "epistasis", "saturation", "engineer"], ["rasp", "evmutation", "thermompnn", "venusrem", "mutcomputex", "multievolve"]),
    "design": (["design", "de novo", "scaffold", "binder", "ligand design", "backbone"], ["rfdiffusion_aa", "rfdiffusion", "ligandmpnn", "proteinmpnn", "zymctrl", "placer"]),
    "docking": (["dock", "binding", "pose", "ligand", "covalent", "interface", "pocket", "tunnel"], ["contactseek", "covalent_docking", "colabdock", "unidock", "gnina", "caverdock", "p2rank"]),
    "md": (["md", "dynamics", "openmm", "gromacs", "simulation", "solvation", "mmpbsa", "qm", "quantum"], ["md_complex_setup", "openmm", "gmx_mmpbsa", "mace_off"]),
    "expression": (["codon", "express", "clone", "cloning", "plasmid", "rbs", "host", "e. coli", "yeast"], ["codon_optimize_gene", "dnachisel", "ostir", "netsolp", "plm_sol"]),
    "mining": (["mine", "mining", "metagenom", "orf", "cluster", "homolog", "dark matter", "search"], ["pyrodigal_orf", "linclust_ultrafast", "mmseqs", "hmmer", "foldseek", "folddisco", "metaeuk"]),
    "wetlab": (["assay", "plate", "wet", "dbtl", "active learning", "calibrat", "round"], ["assay_ingestor", "zero_shot_calibrator", "active_learning_bo", "evolvepro"]),
    "molecule": (["pubchem", "chebi", "chembl", "smiles", "inchikey", "substrate", "compound", "cofactor"], ["pubchem_lookup", "chebi_lookup", "chembl_lookup", "retrobiocat"]),
}


def _compact_value(value: Any, *, max_list: int = 10, max_str: int = 600, depth: int = 0) -> Any:
    """Trim oversized arrays/strings for LLM-context-friendly summaries."""
    if depth > 4:
        return "..."
    if isinstance(value, str):
        if len(value) > max_str:
            return value[:max_str] + f"... [truncated {len(value) - max_str} chars]"
        return value
    if isinstance(value, list):
        trimmed = [_compact_value(v, max_list=max_list, max_str=max_str, depth=depth + 1) for v in value[:max_list]]
        if len(value) > max_list:
            trimmed.append(f"... [{len(value) - max_list} more items]")
        return trimmed
    if isinstance(value, dict):
        return {k: _compact_value(v, max_list=max_list, max_str=max_str, depth=depth + 1) for k, v in list(value.items())[:40]}
    return value


def _prune_jobs() -> None:
    if len(_JOBS) <= _MAX_JOBS:
        return
    done_ids = [jid for jid, meta in _JOBS.items() if meta["status"] != "running"]
    done_ids.sort(key=lambda jid: _JOBS[jid]["started_at"])
    while len(_JOBS) > _MAX_JOBS and done_ids:
        old = done_ids.pop(0)
        _JOBS.pop(old, None)
        _JOB_TASKS.pop(old, None)


def _format_tool_result(response: dict[str, Any], compact: bool = False) -> CallToolResult:
    payload = _compact_value(response) if compact else response
    return CallToolResult(
        isError=not response.get("ok", False),
        structuredContent=payload,
        content=[TextContent(type="text", text=json.dumps(payload, allow_nan=False))],
    )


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
        "features": {
            "async_jobs": True,
            "compact_mode": True,
            "recommend_tools": True,
            "prompts": len(WORKFLOWS),
            "resources": 3,
            "transports": ["stdio", "streamable-http", "sse"],
        },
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
def recommend_tools(goal: str, has_gpu: bool = True, limit: int = 6) -> dict[str, Any]:
    """Recommend the best ZymeKit tools for a natural-language enzyme research goal."""
    q = (goal or "").strip().lower()
    if not q:
        return {"goal": goal, "recommendations": [], "workflows": list(WORKFLOWS.keys())}

    inventory = {row["tool_key"]: row for row in api.list_tools(deployed_only=False)}
    scores: dict[str, float] = {}
    reasons: dict[str, str] = {}

    for _tag, (keywords, candidates) in _INTENT_KEYWORDS.items():
        if any(kw in q for kw in keywords):
            for rank, key in enumerate(candidates):
                if key in inventory:
                    bonus = max(1.0, 5.0 - rank * 0.6)
                    scores[key] = scores.get(key, 0.0) + bonus
                    reasons.setdefault(key, f"Matched workflow intent '{_tag}'")

    # Merge direct keyword search hits
    for hit in api.search(q, deployed_only=False, limit=10):
        key = hit["tool_key"]
        scores[key] = scores.get(key, 0.0) + 2.0
        reasons.setdefault(key, "Matched catalog metadata")

    # Prefer deployed tools and respect CPU-only hint lightly
    ranked = []
    for key, score in scores.items():
        row = inventory[key]
        adj = score + (1.5 if row.get("deployed") else 0.0)
        if not has_gpu and key in {"alphafold3", "boltz2", "chai1", "rfdiffusion_aa", "colabdock", "dynamicbind"}:
            adj -= 2.5
        ranked.append((adj, key, row))
    ranked.sort(key=lambda item: (-item[0], item[1]))

    recs = [
        {
            "tool_key": key,
            "label": row.get("label", key),
            "module": row.get("module", ""),
            "deployed": bool(row.get("deployed")),
            "score": round(adj, 2),
            "reason": reasons.get(key, "Relevant tool"),
        }
        for adj, key, row in ranked[: max(1, min(limit, 20))]
    ]
    return {"goal": goal, "has_gpu": has_gpu, "recommendations": recs}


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
    compact: bool = False,
) -> CallToolResult:
    """Run one local operation with explicit inputs or its bundled example. Set compact=True for concise summaries."""
    response = await scheduler.invoke(
        tool_key, inputs, use_example, device=device, batch_size=batch_size
    )
    return _format_tool_result(response, compact=compact)


@service.tool()
async def submit_job(
    tool_key: str,
    inputs: dict | None = None,
    use_example: bool = False,
    device: str | None = None,
    batch_size: int | str | None = None,
) -> dict[str, Any]:
    """Submit a long-running local tool (e.g. AF3, Boltz-2, RFdiffusionAA, MD) as a non-blocking background job."""
    try:
        api.schema(tool_key)
    except api.ToolError as exc:
        return exc.response()
    if type(use_example) is not bool or use_example == (inputs is not None):
        return {
            "ok": False,
            "code": "INVALID_INPUT",
            "error": "Choose either inputs or use_example.",
            "field": "inputs",
        }
    job_id = uuid.uuid4().hex[:12]
    started = time.time()
    _JOBS[job_id] = {
        "job_id": job_id,
        "tool_key": tool_key,
        "status": "running",
        "started_at": started,
        "finished_at": None,
        "ok": None,
        "error_code": None,
        "result": None,
    }

    async def _runner() -> dict[str, Any]:
        try:
            resp = await scheduler.invoke(
                tool_key, inputs, use_example, device=device, batch_size=batch_size
            )
            _JOBS[job_id]["status"] = "succeeded" if resp.get("ok") else "failed"
            _JOBS[job_id]["ok"] = bool(resp.get("ok"))
            _JOBS[job_id]["error_code"] = resp.get("code")
            _JOBS[job_id]["result"] = resp
            _JOBS[job_id]["finished_at"] = time.time()
            return resp
        except asyncio.CancelledError:
            _JOBS[job_id]["status"] = "cancelled"
            _JOBS[job_id]["ok"] = False
            _JOBS[job_id]["error_code"] = "CANCELLED"
            _JOBS[job_id]["finished_at"] = time.time()
            raise
        except Exception as exc:
            resp = {"ok": False, "code": "EXECUTION_FAILED", "error": str(exc)}
            _JOBS[job_id]["status"] = "failed"
            _JOBS[job_id]["ok"] = False
            _JOBS[job_id]["error_code"] = "EXECUTION_FAILED"
            _JOBS[job_id]["result"] = resp
            _JOBS[job_id]["finished_at"] = time.time()
            return resp

    _JOB_TASKS[job_id] = asyncio.create_task(_runner())
    _prune_jobs()
    return {"ok": True, "job_id": job_id, "tool_key": tool_key, "status": "running", "started_at": started}


@service.tool()
def job_status(job_id: str) -> dict[str, Any]:
    """Check status and elapsed runtime of a background job created by submit_job."""
    meta = _JOBS.get(job_id)
    if meta is None:
        return {"ok": False, "code": "NOT_FOUND", "error": f"Unknown job_id: {job_id}"}
    end = meta["finished_at"] or time.time()
    return {
        "ok": True,
        "job_id": job_id,
        "tool_key": meta["tool_key"],
        "status": meta["status"],
        "elapsed_seconds": round(max(0.0, end - meta["started_at"]), 2),
        "job_ok": meta["ok"],
        "error_code": meta["error_code"],
    }


@service.tool()
def job_result(job_id: str, compact: bool = True) -> CallToolResult:
    """Retrieve the result of a completed background job. Defaults to compact=True to save context tokens."""
    meta = _JOBS.get(job_id)
    if meta is None:
        return _format_tool_result({"ok": False, "code": "NOT_FOUND", "error": f"Unknown job_id: {job_id}"})
    if meta["status"] == "running":
        return _format_tool_result({"ok": False, "code": "JOB_RUNNING", "job_id": job_id, "status": "running"})
    resp = meta["result"] or {"ok": False, "code": meta["error_code"] or "NO_RESULT"}
    return _format_tool_result(resp, compact=compact)


@service.tool()
def cancel_job(job_id: str) -> dict[str, Any]:
    """Cancel a running background job."""
    task = _JOB_TASKS.get(job_id)
    if task is None:
        return {"ok": False, "code": "NOT_FOUND", "error": f"Unknown job_id: {job_id}"}
    if task.done():
        return {"ok": True, "job_id": job_id, "status": _JOBS[job_id]["status"], "cancelled": False}
    task.cancel()
    return {"ok": True, "job_id": job_id, "status": "cancelling", "cancelled": True}


@service.tool()
def list_jobs(limit: int = 20) -> list[dict[str, Any]]:
    """List recent background jobs submitted via submit_job."""
    items = sorted(_JOBS.values(), key=lambda m: m["started_at"], reverse=True)[: max(1, min(limit, _MAX_JOBS))]
    now = time.time()
    return [
        {
            "job_id": m["job_id"],
            "tool_key": m["tool_key"],
            "status": m["status"],
            "elapsed_seconds": round(max(0.0, (m["finished_at"] or now) - m["started_at"]), 2),
            "ok": m["ok"],
        }
        for m in items
    ]


# --- MCP Resources ---
@service.resource("zymekit://catalog")
def resource_catalog() -> str:
    """Compact JSON summary of the ZymeKit tool catalog."""
    rows = api.list_tools(deployed_only=False)
    summary = [
        {"tool_key": r["tool_key"], "module": r.get("module"), "category": r.get("category"), "deployed": r.get("deployed")}
        for r in rows
    ]
    return json.dumps(summary, ensure_ascii=False)


@service.resource("zymekit://databases")
def resource_databases() -> str:
    """Compact JSON summary of enzyme mining and reference databases."""
    return json.dumps(databases.list_databases(), ensure_ascii=False)


@service.resource("zymekit://workflows")
def resource_workflows() -> str:
    """Built-in multi-step enzyme engineering workflow blueprints."""
    return json.dumps(WORKFLOWS, ensure_ascii=False, indent=2)


# --- MCP Prompts ---
@service.prompt()
def discover_thermostable_enzyme(target_reaction: str, min_tm_c: str = "70") -> str:
    """Workflow prompt: mine, cluster, fold, and rank thermostable enzyme candidates."""
    return (
        f"Use ZymeKit MCP tools to discover thermostable enzymes for: {target_reaction} (target Tm >= {min_tm_c} C).\n"
        "1. Call recommend_tools to confirm available deployed tools.\n"
        "2. Run sequence clustering/search (pyrodigal_orf -> linclust_ultrafast -> mmseqs/hmmer).\n"
        "3. Predict structures (esmfold) and score thermostability (seq2tm, temstapro, deepstabp) plus kinetics (catpred/kcatnet).\n"
        "4. Summarize the top candidates in a compact comparison table with sequence identity, pLDDT, predicted Tm, and rationale."
    )


@service.prompt()
def active_site_audit(pdb_path: str, catalytic_residues: str = "Glu-Glu or Ser-His-Asp") -> str:
    """Workflow prompt: audit pockets, catalytic geometry, pKa shifts, and binding interfaces."""
    return (
        f"Audit the enzyme active site of {pdb_path} (expected catalytic motif: {catalytic_residues}) using ZymeKit MCP.\n"
        "1. Inspect binding pockets (p2rank) and tunnels (caverdock) if needed.\n"
        "2. Compute residue pKa shifts (propka3) at assay pH.\n"
        "3. For protein-nucleic or ligand complexes, run contactseek / graphbind.\n"
        "4. Return catalytic distance checks, protonation warnings, and prioritized engineering hypotheses."
    )


@service.prompt()
def rational_mutation_scan(pdb_path: str, sequence: str = "", chain_id: str = "A") -> str:
    """Workflow prompt: consensus mutation ΔΔG and epistasis screening."""
    return (
        f"Perform a rational saturation/mutation stability scan on {pdb_path} (chain {chain_id}).\n"
        "1. Run rasp for rapid structure-based ΔΔG scanning across the target chain.\n"
        "2. Cross-check top stabilizing candidates with evmutation (epistasis) and thermompnn/esm1v.\n"
        f"3. Sequence context (if provided): {sequence[:120]}\n"
        "4. Present the top 10 consensus stabilizing mutations excluding catalytic core residues."
    )


@service.prompt()
def wetlab_dbtl_round2(assay_csv_path: str, target_property: str = "activity") -> str:
    """Workflow prompt: standardize wet-lab plate data, calibrate predictors, and propose Round-2 variants."""
    return (
        f"Run a closed-loop DBTL Round-2 cycle on {assay_csv_path} optimizing {target_property}.\n"
        "1. Standardize and normalize plate data with assay_ingestor.\n"
        "2. Calibrate zero-shot predictors and detect epistasis via zero_shot_calibrator.\n"
        "3. Nominate a diverse next-round variant panel with active_learning_bo / evolvepro.\n"
        "4. Report model correlation metrics (Spearman rho) and the recommended plate list."
    )


@service.prompt()
def holo_enzyme_md(pdb_path: str, substrate_name: str, ph: str = "7.4") -> str:
    """Workflow prompt: resolve substrate chemistry and generate OpenMM/GROMACS holo-enzyme MD setup."""
    return (
        f"Prepare a holo-enzyme molecular dynamics workflow for {pdb_path} with substrate '{substrate_name}' at pH {ph}.\n"
        "1. Resolve the substrate SMILES, InChIKey, formula, and 3D SDF via pubchem_lookup / chebi_lookup.\n"
        "2. Generate OpenMM and GROMACS scripts using md_complex_setup (mode='protein_ligand').\n"
        "3. Provide clear commands to run minimization, equilibration, and production."
    )


@service.prompt()
def expression_ready_gene(protein_sequence: str, host: str = "e_coli") -> str:
    """Workflow prompt: codon-optimize a protein sequence and avoid common cloning sites."""
    return (
        f"Design an expression-ready DNA construct for host '{host}' using ZymeKit MCP.\n"
        f"Protein sequence: {protein_sequence}\n"
        "1. Run codon_optimize_gene avoiding BsaI, BsmBI, NdeI, and XhoI.\n"
        "2. Verify translation_verified is True, inspect GC content and CAI, and output the ready-to-order DNA sequence."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="zymekit-mcp", description="ZymeKit MCP 2.0 server.")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http", "sse"],
        default="stdio",
        help="MCP transport protocol (default: stdio).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host for HTTP/SSE transports.")
    parser.add_argument("--port", type=int, default=8765, help="Bind port for HTTP/SSE transports.")
    args = parser.parse_args(argv)

    if args.transport == "stdio":
        service.run(transport="stdio")
    elif hasattr(service, "settings") and hasattr(service.settings, "host") and hasattr(service.settings, "port"):
        service.settings.host = args.host
        service.settings.port = args.port
        service.run(transport=args.transport)
    else:
        service.run(transport=args.transport, host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
