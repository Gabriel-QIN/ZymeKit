"""Maximum-likelihood ancestral sequence reconstruction with GRASP (Partial Order Graph indel modeling)."""

from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(os.environ.get("GRASP_DATA", Path(__file__).resolve().parent / "data"))
_MODELS = ("JTT", "LG", "WAG", "Dayhoff", "QPFAM")
_INDEL_METHODS = ("BEP", "SICP", "SICML", "PSP", "PSML", "SCIP", "Gurobi")
_NODE_RE = re.compile(r"^\s*\d+\s*\[")
_EDGE_RE = re.compile(r"^\s*(?:-?\d+|start|end)\s*->\s*(?:-?\d+|start|end)\b")


def _find_jar() -> Path:
    for name in ("bnkit.jar", "grasp.jar"):
        cand = ASSETS / name
        if cand.is_file() and cand.stat().st_size > 0:
            return cand
    raise FileNotFoundError(
        "GRASP JAR not found. Set GRASP_DATA to the directory containing bnkit.jar (or grasp.jar)."
    )


def _resolve_text_or_file(value: str, label: str, max_chars: int = 2_000_000) -> str:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError(f"{label} must be a non-empty string or readable file path.")
    stripped = value.strip()
    if not stripped.startswith((">", "(")) and len(stripped) <= 512 and "\n" not in stripped and "\r" not in stripped:
        try:
            candidate = Path(stripped)
            if candidate.is_file():
                content = candidate.read_text(encoding="utf-8")
                if not content.strip() or len(content) > max_chars:
                    raise ValueError(f"{label} file is empty or exceeds size limit.")
                return content
        except OSError:
            pass
    if len(stripped) > max_chars:
        raise ValueError(f"{label} exceeds maximum allowed length.")
    return stripped


def _parse_fasta(text: str) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    cur_id: str | None = None
    chunks: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(">"):
            if cur_id is not None:
                records.append((cur_id, "".join(chunks)))
            header = line[1:].strip().split()[0] if line[1:].strip() else ""
            if not header:
                raise ValueError("Empty FASTA sequence identifier.")
            cur_id = header
            chunks = []
        else:
            if cur_id is None:
                raise ValueError("Expected FASTA '>' header before sequence lines.")
            chunks.append(re.sub(r"\s+", "", line).upper())
    if cur_id is not None:
        records.append((cur_id, "".join(chunks)))
    if len(records) < 3:
        raise ValueError("Provide at least 3 aligned sequences in alignment_fasta.")
    lengths = {len(seq) for _, seq in records}
    if len(lengths) != 1 or 0 in lengths:
        raise ValueError("All aligned sequences in alignment_fasta must have equal non-zero length.")
    return records


def _parse_tsv_posteriors(tsv_path: Path) -> list[float]:
    posteriors: list[float] = []
    with tsv_path.open(encoding="utf-8") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for row in reader:
            probs = []
            for key, val in row.items():
                if key == "Index" or val is None or not val.strip():
                    continue
                probs.append(float(val))
            if probs:
                posteriors.append(max(probs))
    return posteriors


def _parse_dot_stats(dot_path: Path) -> tuple[int, int]:
    nodes = 0
    edges = 0
    for line in dot_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if _NODE_RE.match(line):
            nodes += 1
        elif _EDGE_RE.match(line):
            edges += 1
    return nodes, edges


def run(
    alignment_fasta: str,
    tree_newick: str,
    model: str = "JTT",
    mode: str = "joint",
    marginal_node: str | None = None,
    indel_method: str = "BEP",
    nogap: bool = True,
    threads: int = 1,
    seed: int = 1,
    timeout: int = 180,
) -> dict:
    """Run GRASP maximum-likelihood ancestral sequence reconstruction with POG indel modeling."""
    aln_text = _resolve_text_or_file(alignment_fasta, "alignment_fasta")
    nwk_text = _resolve_text_or_file(tree_newick, "tree_newick").strip()
    if ";" not in nwk_text or "(" not in nwk_text:
        raise ValueError("tree_newick must be a valid Newick tree ending with ';'.")
    records = _parse_fasta(aln_text)
    if model not in _MODELS:
        raise ValueError(f"model must be one of {_MODELS}.")
    if mode not in ("joint", "marginal"):
        raise ValueError("mode must be 'joint' or 'marginal'.")
    if marginal_node is not None and (
        not isinstance(marginal_node, str)
        or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", marginal_node)
    ):
        raise ValueError("marginal_node must be an alphanumeric node ID (e.g., 'N0').")
    if indel_method not in _INDEL_METHODS:
        raise ValueError(f"indel_method must be one of {_INDEL_METHODS}.")
    if type(nogap) is not bool:
        raise ValueError("nogap must be a boolean.")
    if type(threads) is not int or not 1 <= threads <= 32:
        raise ValueError("threads must be an integer from 1 to 32.")
    if type(seed) is not int or not 1 <= seed <= 2147483647:
        raise ValueError("seed must be an integer from 1 to 2147483647.")
    if type(timeout) is not int or not 1 <= timeout <= 900:
        raise ValueError("timeout must be an integer from 1 to 900.")

    java = shutil.which("java")
    if not java:
        raise FileNotFoundError("java executable not found on PATH.")
    jar = _find_jar()

    aln_width = len(records[0][1])
    gap_columns = sum(
        1 for col in range(aln_width) if any(seq[col] == "-" for _, seq in records)
    )
    target_marginal = marginal_node or "N0"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        aln_path = root / "input.fa"
        nwk_path = root / "input.nwk"
        out_dir = root / "out"
        out_dir.mkdir()
        aln_path.write_text(
            "".join(f">{seq_id}\n{seq}\n" for seq_id, seq in records),
            encoding="utf-8",
        )
        nwk_path.write_text(nwk_text + ("\n" if not nwk_text.endswith("\n") else ""), encoding="utf-8")

        cmd = [
            java,
            "-jar",
            str(jar),
            "-a",
            str(aln_path),
            "-n",
            str(nwk_path),
            "-o",
            str(out_dir),
            "-pre",
            "grasp",
            "-s",
            model,
            "--indel-method",
            indel_method,
            "-t",
            str(threads),
            "--seed",
            str(seed),
        ]
        if nogap:
            cmd.append("--nogap")
        if mode == "joint":
            cmd.extend(["-j", "--save-as", "FASTA", "TREE", "ASR", "DOT"])
        else:
            # Save FASTA, TREE, DISTRIB, DOT in marginal mode (ASR JSON triggers an EnumNode.toJSON exception in bnkit 2.0.1).
            cmd.extend(["-m", target_marginal, "--save-as", "FASTA", "TREE", "DISTRIB", "DOT"])

        proc = subprocess.run(
            cmd,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()
            raise RuntimeError(f"GRASP exited with code {proc.returncode}: {detail[-600:]}")

        fa_files = sorted(out_dir.glob("grasp_*.fa"))
        if not fa_files:
            raise RuntimeError("GRASP produced no ancestral FASTA file.")
        ancestral_fasta_text = "".join(f.read_text(encoding="utf-8") for f in fa_files)

        parsed_ancestors: list[tuple[str, str]] = []
        cur_id: str | None = None
        chunks: list[str] = []
        for raw in ancestral_fasta_text.splitlines():
            ln = raw.strip()
            if not ln:
                continue
            if ln.startswith(">"):
                if cur_id is not None:
                    parsed_ancestors.append((cur_id, "".join(chunks)))
                cur_id = ln[1:].strip().split()[0]
                chunks = []
            else:
                chunks.append(ln)
        if cur_id is not None:
            parsed_ancestors.append((cur_id, "".join(chunks)))

        tree_file = out_dir / "grasp_ancestors.nwk"
        labeled_tree = tree_file.read_text(encoding="utf-8").strip() if tree_file.is_file() else nwk_text

        tsv_posteriors: dict[str, list[float]] = {}
        for tsv in out_dir.glob("grasp_*.tsv"):
            node_name = tsv.stem.removeprefix("grasp_")
            tsv_posteriors[node_name] = _parse_tsv_posteriors(tsv)

        grasp_version = None
        asr_json_path = out_dir / "ASR.json"
        if asr_json_path.is_file():
            try:
                asr_data = json.loads(asr_json_path.read_text(encoding="utf-8"))
                grasp_version = asr_data.get("GRASP_version")
            except ValueError:
                pass

        pog_stats: dict[str, dict[str, int]] = {}
        for dot_path in sorted(out_dir.glob("*.dot")):
            nodes, edges = _parse_dot_stats(dot_path)
            pog_stats[dot_path.stem] = {"nodes": nodes, "edges": edges}

        ancestors = []
        for node_id, seq in parsed_ancestors:
            posts = tsv_posteriors.get(node_id)
            mean_post = round(sum(posts) / len(posts), 4) if posts else None
            gap_count = seq.count("-")
            ungapped_len = len(seq) - gap_count
            pstats = pog_stats.get(node_id, {})
            ancestors.append(
                {
                    "node_id": node_id,
                    "sequence": seq,
                    "length": len(seq),
                    "ungapped_length": ungapped_len,
                    "gap_count": gap_count,
                    "mean_posterior": mean_post,
                    "pog_nodes": pstats.get("nodes"),
                    "pog_edges": pstats.get("edges"),
                }
            )

    total_pog_nodes = sum(v["nodes"] for v in pog_stats.values())
    total_pog_edges = sum(v["edges"] for v in pog_stats.values())
    branching_edges = max(0, total_pog_edges - total_pog_nodes)

    return {
        "tool": "GRASP",
        "grasp_version": grasp_version,
        "inference_executed": True,
        "mode": mode,
        "model": model,
        "indel_method": indel_method,
        "extant_count": len(records),
        "alignment_length": aln_width,
        "ancestral_count": len(ancestors),
        "labeled_tree_newick": labeled_tree,
        "ancestral_fasta": ancestral_fasta_text.strip() + "\n",
        "indel_statistics": {
            "indel_method": indel_method,
            "nogap": nogap,
            "gap_columns_in_input": gap_columns,
            "total_pog_nodes": total_pog_nodes,
            "total_pog_edges": total_pog_edges,
            "indel_branching_edges": branching_edges,
        },
        "ancestors": ancestors,
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "grasp", "result": run(*args, **kwargs)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "grasp", "error": "GRASP timed out."}
    except (ValueError, TypeError, OSError, RuntimeError) as exc:
        return {"ok": False, "tool": "grasp", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "grasp", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
