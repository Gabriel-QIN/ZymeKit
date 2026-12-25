"""Automated FireProt-ASR-style ancestral sequence reconstruction using MAFFT and IQ-TREE."""

from __future__ import annotations

import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

_AA_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYBZX]+$")
_ALIGNED_AA_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYBZX-]+$")
_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,80}$")
_MODELS = ("LG", "JTT", "WAG", "Q.pfam", "MFP")


def _find_binary(env_var: str, candidates: tuple[str, ...], label: str) -> str:
    override = os.environ.get(env_var)
    if override:
        p = Path(override)
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
        raise FileNotFoundError(f"{env_var} points to missing or non-executable {label}: {override}")
    for name in candidates:
        found = shutil.which(name)
        if found:
            return found
    raise FileNotFoundError(
        f"{label} executable not found. Add {candidates[0]} to PATH or set {env_var}."
    )


def _parse_fasta(text: str, aligned: bool = False) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    cur_id: str | None = None
    chunks: list[str] = []
    pattern = _ALIGNED_AA_RE if aligned else _AA_RE
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(">"):
            if cur_id is not None:
                seq = "".join(chunks)
                if not seq or not pattern.fullmatch(seq):
                    raise ValueError(f"Invalid sequence characters for '{cur_id}'.")
                records.append((cur_id, seq))
            header = line[1:].strip().split()[0] if line[1:].strip() else ""
            if not header or not _ID_RE.fullmatch(header):
                raise ValueError(
                    f"FASTA identifier '{header}' must match [A-Za-z0-9_.-]{{1,80}}."
                )
            cur_id = header
            chunks = []
        else:
            if cur_id is None:
                raise ValueError("Expected FASTA '>' header before sequence lines.")
            chunks.append(re.sub(r"\s+", "", line).upper())
    if cur_id is not None:
        seq = "".join(chunks)
        if not seq or not pattern.fullmatch(seq):
            raise ValueError(f"Invalid sequence characters for '{cur_id}'.")
        records.append((cur_id, seq))
    ids = [rec_id for rec_id, _ in records]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate FASTA sequence identifiers are not allowed.")
    return records


def _kmer_set(seq: str, k: int = 4) -> set[str]:
    if len(seq) < k:
        return {seq}
    return {seq[i : i + k] for i in range(len(seq) - k + 1)}


def _global_identity(seq1: str, seq2: str) -> float:
    if seq1 == seq2:
        return 1.0
    n, m = len(seq1), len(seq2)
    if n == 0 or m == 0:
        return 0.0
    prev = [-j for j in range(m + 1)]
    prev_matches = [0] * (m + 1)
    for i in range(1, n + 1):
        c1 = seq1[i - 1]
        curr = [-i] + [0] * m
        curr_matches = [0] * (m + 1)
        for j in range(1, m + 1):
            diag = prev[j - 1] + (1 if c1 == seq2[j - 1] else -1)
            up = prev[j] - 1
            left = curr[j - 1] - 1
            if diag >= up and diag >= left:
                curr[j] = diag
                curr_matches[j] = prev_matches[j - 1] + (1 if c1 == seq2[j - 1] else 0)
            elif up >= left:
                curr[j] = up
                curr_matches[j] = prev_matches[j]
            else:
                curr[j] = left
                curr_matches[j] = curr_matches[j - 1]
        prev = curr
        prev_matches = curr_matches
    return prev_matches[m] / max(n, m)


def _dereplicate_homologs(
    records: list[tuple[str, str]],
    protected_ids: set[str],
    query_len: int | None,
    min_length_ratio: float,
    max_length_ratio: float,
    identity_threshold: float,
) -> list[tuple[str, str]]:
    """Filter extreme-length fragments and greedily cluster redundant homologs."""
    length_filtered: list[tuple[str, str]] = []
    for seq_id, seq in records:
        if seq_id in protected_ids or query_len is None:
            length_filtered.append((seq_id, seq))
        else:
            ratio = len(seq) / query_len
            if min_length_ratio <= ratio <= max_length_ratio:
                length_filtered.append((seq_id, seq))

    # Protected sequences always come first so they act as cluster anchors.
    ordered = [r for r in length_filtered if r[0] in protected_ids] + sorted(
        [r for r in length_filtered if r[0] not in protected_ids],
        key=lambda item: (-len(item[1]), item[0]),
    )
    if identity_threshold >= 1.0:
        seen_seqs: set[str] = set()
        deduped: list[tuple[str, str]] = []
        for seq_id, seq in ordered:
            if seq_id in protected_ids or seq not in seen_seqs:
                deduped.append((seq_id, seq))
                seen_seqs.add(seq)
        return deduped

    kept: list[tuple[str, str, set[str]]] = []
    for seq_id, seq in ordered:
        km = _kmer_set(seq, 4)
        if seq_id in protected_ids:
            kept.append((seq_id, seq, km))
            continue
        redundant = False
        for _, rep_seq, rep_km in kept:
            jacc = len(km & rep_km) / max(1, len(km | rep_km))
            if jacc < max(0.0, identity_threshold - 0.35):
                continue
            if _global_identity(seq, rep_seq) >= identity_threshold:
                redundant = True
                break
        if not redundant:
            kept.append((seq_id, seq, km))
    return [(seq_id, seq) for seq_id, seq, _ in kept]


def _parse_labeled_newick(newick: str) -> tuple[dict[str, list[str]], dict[str, str | None], list[str]]:
    """Parse IQ-TREE labeled Newick into child map, parent map, and tip descendants."""
    s = newick.strip()
    if not s.startswith("(") or not s.endswith(";"):
        raise RuntimeError("Invalid Newick tree from IQ-TREE.")
    s = s[:-1]
    pos = 0
    children: dict[str, list[str]] = {}
    parent: dict[str, str | None] = {}
    anon_counter = 0

    def parse_node() -> str:
        nonlocal pos, anon_counter
        child_ids: list[str] = []
        if pos < len(s) and s[pos] == "(":
            pos += 1
            child_ids.append(parse_node())
            while pos < len(s) and s[pos] == ",":
                pos += 1
                child_ids.append(parse_node())
            if pos >= len(s) or s[pos] != ")":
                raise RuntimeError("Malformed Newick group in IQ-TREE output.")
            pos += 1
        # Optional label
        m_lbl = re.match(r"[A-Za-z0-9_.-]+", s[pos:])
        if m_lbl:
            name = m_lbl.group(0)
            pos += m_lbl.end()
        else:
            anon_counter += 1
            name = f"Internal_{anon_counter}"
        # Optional branch length
        m_len = re.match(r":[0-9eE.+-]+", s[pos:])
        if m_len:
            pos += m_len.end()
        if child_ids:
            children[name] = child_ids
            for ch in child_ids:
                parent[ch] = name
        return name

    root = parse_node()
    parent[root] = None

    def get_tips(node: str) -> list[str]:
        if node not in children:
            return [node]
        tips: list[str] = []
        for ch in children[node]:
            tips.extend(get_tips(ch))
        return tips

    clade_tips = {node: get_tips(node) for node in children}
    return clade_tips, parent, list(children.keys())


def _parse_iqtree_state(state_path: Path) -> dict[str, dict[int, tuple[str, float]]]:
    """Parse IQ-TREE .state file -> {node_id: {site_1based: (best_aa, best_prob)}}."""
    nodes: dict[str, dict[int, tuple[str, float]]] = {}
    with state_path.open(encoding="utf-8") as handle:
        lines = [ln for ln in handle if ln.strip() and not ln.startswith("#")]
    if not lines:
        raise RuntimeError("IQ-TREE .state file is empty.")
    reader = csv.DictReader(lines, delimiter="\t")
    prob_cols = [c for c in (reader.fieldnames or []) if c.startswith("p_")]
    for row in reader:
        node = row["Node"].strip()
        site = int(row["Site"])
        state = row["State"].strip()
        p_key = f"p_{state}"
        if p_key in row and row[p_key] is not None:
            prob = float(row[p_key])
        else:
            prob = max(float(row[c]) for c in prob_cols)
        if not math.isfinite(prob):
            prob = 0.0
        nodes.setdefault(node, {})[site] = (state, prob)
    return nodes


def run(
    query_sequence: str | None = None,
    query_id: str = "Query",
    homologs_fasta: str | None = None,
    aligned_fasta: str | None = None,
    outgroup: str | None = None,
    identity_threshold: float = 0.90,
    min_length_ratio: float = 0.5,
    max_length_ratio: float = 1.5,
    model: str = "LG",
    gamma_categories: int | None = 4,
    gap_threshold: float = 0.5,
    posterior_threshold: float = 0.8,
    threads: int = 1,
    seed: int = 1,
    timeout: int = 180,
) -> dict:
    """Run automated FireProt-ASR phylogenetic ancestral sequence reconstruction."""
    if aligned_fasta is None and homologs_fasta is None:
        raise ValueError("Provide homologs_fasta (with optional query_sequence) or aligned_fasta.")
    if not isinstance(query_id, str) or not _ID_RE.fullmatch(query_id.strip()):
        raise ValueError("query_id must match [A-Za-z0-9_.-]{1,80}.")
    query_id = query_id.strip()
    if outgroup is not None and (not isinstance(outgroup, str) or not _ID_RE.fullmatch(outgroup.strip())):
        raise ValueError("outgroup must match [A-Za-z0-9_.-]{1,80}.")
    if outgroup is not None:
        outgroup = outgroup.strip()
    if isinstance(identity_threshold, bool) or not isinstance(identity_threshold, (int, float)) or not 0.5 <= float(identity_threshold) <= 1.0:
        raise ValueError("identity_threshold must be between 0.5 and 1.0.")
    if isinstance(min_length_ratio, bool) or not isinstance(min_length_ratio, (int, float)) or not 0.1 <= float(min_length_ratio) <= 1.0:
        raise ValueError("min_length_ratio must be between 0.1 and 1.0.")
    if isinstance(max_length_ratio, bool) or not isinstance(max_length_ratio, (int, float)) or not 1.0 <= float(max_length_ratio) <= 3.0:
        raise ValueError("max_length_ratio must be between 1.0 and 3.0.")
    if model not in _MODELS:
        raise ValueError(f"model must be one of {_MODELS}.")
    if gamma_categories is not None and (type(gamma_categories) is not int or not 2 <= gamma_categories <= 16):
        raise ValueError("gamma_categories must be None or an integer from 2 to 16.")
    if isinstance(gap_threshold, bool) or not isinstance(gap_threshold, (int, float)) or not 0.0 <= float(gap_threshold) <= 1.0:
        raise ValueError("gap_threshold must be between 0.0 and 1.0.")
    if isinstance(posterior_threshold, bool) or not isinstance(posterior_threshold, (int, float)) or not 0.0 <= float(posterior_threshold) <= 1.0:
        raise ValueError("posterior_threshold must be between 0.0 and 1.0.")
    if type(threads) is not int or not 1 <= threads <= 32:
        raise ValueError("threads must be an integer from 1 to 32.")
    if type(seed) is not int or not 1 <= seed <= 2147483647:
        raise ValueError("seed must be an integer from 1 to 2147483647.")
    if type(timeout) is not int or not 5 <= timeout <= 900:
        raise ValueError("timeout must be an integer from 5 to 900.")

    clean_query: str | None = None
    if query_sequence is not None:
        if not isinstance(query_sequence, str):
            raise ValueError("query_sequence must be an amino-acid string.")
        lines = [ln.strip() for ln in query_sequence.splitlines() if ln.strip() and not ln.lstrip().startswith(">")]
        clean_query = re.sub(r"\s+", "", "".join(lines)).upper()
        if not 10 <= len(clean_query) <= 5000 or not _AA_RE.fullmatch(clean_query):
            raise ValueError("query_sequence must contain 10 to 5000 amino-acid characters.")

    iqtree_bin = _find_binary("FIREPROT_ASR_IQTREE", ("iqtree2", "iqtree", "iqtree3"), "IQ-TREE")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if aligned_fasta is not None:
            if not isinstance(aligned_fasta, str) or not aligned_fasta.strip():
                raise ValueError("aligned_fasta must be a non-empty FASTA string.")
            aligned_records = _parse_fasta(aligned_fasta, aligned=True)
            lengths = {len(seq) for _, seq in aligned_records}
            if len(lengths) != 1 or 0 in lengths:
                raise ValueError("All sequences in aligned_fasta must have equal non-zero length.")
            input_count = len(aligned_records)
            retained_records = aligned_records
            if clean_query is None and any(sid == query_id for sid, _ in aligned_records):
                clean_query = dict(aligned_records)[query_id].replace("-", "")
            aligned_text = "".join(f">{sid}\n{seq}\n" for sid, seq in aligned_records)
            (root / "aln.fa").write_text(aligned_text, encoding="utf-8")
        else:
            assert homologs_fasta is not None
            if not isinstance(homologs_fasta, str) or not homologs_fasta.strip():
                raise ValueError("homologs_fasta must be a non-empty FASTA string.")
            homolog_records = _parse_fasta(homologs_fasta, aligned=False)
            combined: list[tuple[str, str]] = []
            existing_ids = {sid for sid, _ in homolog_records}
            if clean_query is not None and query_id not in existing_ids:
                combined.append((query_id, clean_query))
            combined.extend(homolog_records)
            input_count = len(combined)
            protected = {query_id} | ({outgroup} if outgroup else set())
            retained_records = _dereplicate_homologs(
                combined,
                protected_ids=protected,
                query_len=len(clean_query) if clean_query else None,
                min_length_ratio=float(min_length_ratio),
                max_length_ratio=float(max_length_ratio),
                identity_threshold=float(identity_threshold),
            )
            if len(retained_records) < 4:
                raise ValueError(
                    f"Only {len(retained_records)} sequences remained after filtering; at least 4 are required for IQ-TREE ASR."
                )
            mafft_bin = _find_binary("FIREPROT_ASR_MAFFT", ("mafft",), "MAFFT")
            unaligned_path = root / "unaligned.fa"
            unaligned_path.write_text(
                "".join(f">{sid}\n{seq}\n" for sid, seq in retained_records),
                encoding="utf-8",
            )
            m_proc = subprocess.run(
                [mafft_bin, "--auto", "--thread", str(threads), "--quiet", str(unaligned_path)],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            if m_proc.returncode != 0 or not m_proc.stdout.strip():
                detail = (m_proc.stderr or m_proc.stdout).strip()
                raise RuntimeError(f"MAFFT failed (exit {m_proc.returncode}): {detail[-400:]}")
            aligned_text = m_proc.stdout
            (root / "aln.fa").write_text(aligned_text, encoding="utf-8")
            aligned_records = _parse_fasta(aligned_text, aligned=True)

        tip_map = dict(aligned_records)
        if outgroup is not None and outgroup not in tip_map:
            raise ValueError(f"outgroup '{outgroup}' was not found in the retained sequences.")
        if len(tip_map) < 4:
            raise ValueError("At least 4 sequences are required for IQ-TREE ancestral reconstruction.")

        model_str = model
        if model != "MFP" and gamma_categories is not None:
            model_str += f"+G{gamma_categories}"

        iq_cmd = [
            iqtree_bin,
            "-s",
            "aln.fa",
            "-st",
            "AA",
            "-m",
            model_str,
            "--ancestral",
            "-nt",
            str(threads),
            "-seed",
            str(seed),
            "-quiet",
        ]
        if outgroup is not None:
            iq_cmd.extend(["-o", outgroup])

        iq_proc = subprocess.run(
            iq_cmd,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if iq_proc.returncode != 0:
            detail = (iq_proc.stderr or iq_proc.stdout).strip()
            raise RuntimeError(f"IQ-TREE failed (exit {iq_proc.returncode}): {detail[-500:]}")

        tree_path = root / "aln.fa.treefile"
        state_path = root / "aln.fa.state"
        if not tree_path.is_file() or not state_path.is_file():
            raise RuntimeError("IQ-TREE did not emit both .treefile and .state files.")

        tree_newick = tree_path.read_text(encoding="utf-8").strip()
        clade_tips, parent_map, internal_order = _parse_labeled_newick(tree_newick)
        state_map = _parse_iqtree_state(state_path)

        # Determine evolutionary lineage from query_id up to the root
        query_lineage: list[str] = []
        if query_id in tip_map:
            cur = parent_map.get(query_id)
            while cur is not None:
                query_lineage.append(cur)
                cur = parent_map.get(cur)
        lineage_set = set(query_lineage)
        lineage_depth = {node: idx for idx, node in enumerate(query_lineage)}

        aln_len = len(next(iter(tip_map.values())))
        query_aligned = tip_map.get(query_id)

        # Parse best-fit model from .iqtree report if MFP was requested
        model_used = model_str
        iqtree_report = root / "aln.fa.iqtree"
        if iqtree_report.is_file():
            for ln in iqtree_report.read_text(encoding="utf-8", errors="ignore").splitlines():
                if ln.startswith("Model of substitution:"):
                    model_used = ln.split(":", 1)[1].strip()
                    break

        ancestors_raw: list[dict] = []
        for node_id in internal_order:
            if node_id not in state_map:
                continue
            tips = [t for t in clade_tips.get(node_id, []) if t in tip_map]
            if not tips:
                continue
            site_probs = state_map[node_id]
            chars: list[str] = []
            kept_posteriors: list[float] = []
            high_conf = 0
            low_conf_positions: list[int] = []

            for site_idx in range(1, aln_len + 1):
                col_idx = site_idx - 1
                non_gap_frac = sum(1 for t in tips if tip_map[t][col_idx] != "-") / len(tips)
                aa, prob = site_probs.get(site_idx, ("X", 0.0))
                if non_gap_frac < float(gap_threshold):
                    chars.append("-")
                else:
                    chars.append(aa)
                    kept_posteriors.append(prob)
                    if prob >= float(posterior_threshold):
                        high_conf += 1
                    else:
                        low_conf_positions.append(site_idx)

            gapped_seq = "".join(chars)
            ungapped_seq = gapped_seq.replace("-", "")
            mean_post = round(sum(kept_posteriors) / len(kept_posteriors), 4) if kept_posteriors else 0.0
            min_post = round(min(kept_posteriors), 4) if kept_posteriors else 0.0
            hc_frac = round(high_conf / len(kept_posteriors), 4) if kept_posteriors else 0.0

            ident_to_query: float | None = None
            subs_vs_query: int | None = None
            if query_aligned is not None:
                comparable = [
                    (g, q)
                    for g, q in zip(gapped_seq, query_aligned, strict=True)
                    if g != "-" or q != "-"
                ]
                matches = sum(1 for g, q in comparable if g == q and g != "-")
                subs = sum(1 for g, q in comparable if g != q and g != "-" and q != "-")
                ident_to_query = round(matches / max(1, len(comparable)), 4)
                subs_vs_query = subs

            on_lineage = node_id in lineage_set
            # Composite thermal-stability / confidence ranking score (FireProt-ASR style):
            # prioritizes high posterior confidence, clade support, and query-lineage relevance.
            lineage_bonus = 0.15 if on_lineage else 0.0
            depth_penalty = 0.01 * lineage_depth.get(node_id, len(internal_order))
            rank_score = round(0.65 * mean_post + 0.35 * hc_frac + lineage_bonus - depth_penalty, 4)

            ancestors_raw.append(
                {
                    "node_id": node_id,
                    "on_query_lineage": on_lineage,
                    "clade_size": len(tips),
                    "ungapped_length": len(ungapped_seq),
                    "gap_count": gapped_seq.count("-"),
                    "mean_posterior": mean_post,
                    "min_posterior": min_post,
                    "high_confidence_sites": high_conf,
                    "high_confidence_fraction": hc_frac,
                    "identity_to_query": ident_to_query,
                    "substitutions_vs_query": subs_vs_query,
                    "stability_rank_score": rank_score,
                    "sequence": ungapped_seq,
                    "aligned_sequence": gapped_seq,
                    "low_confidence_positions": low_conf_positions[:30],
                }
            )

    ancestors_sorted = sorted(
        ancestors_raw,
        key=lambda item: (-item["stability_rank_score"], -item["mean_posterior"], item["node_id"]),
    )
    for idx, item in enumerate(ancestors_sorted, start=1):
        item["stability_rank"] = idx

    ancestral_fasta = "".join(f">{item['node_id']}\n{item['sequence']}\n" for item in ancestors_sorted)
    top = ancestors_sorted[0] if ancestors_sorted else None

    return {
        "pipeline": "FireProt-ASR (MAFFT + IQ-TREE --ancestral)",
        "inference_executed": True,
        "model_used": model_used,
        "input_sequence_count": input_count,
        "retained_sequence_count": len(aligned_records),
        "alignment_length": aln_len,
        "aligned_fasta": aligned_text,
        "tree_newick": tree_newick,
        "ancestral_fasta": ancestral_fasta,
        "query_lineage_nodes": query_lineage,
        "top_candidate": {
            "node_id": top["node_id"],
            "stability_rank_score": top["stability_rank_score"],
            "mean_posterior": top["mean_posterior"],
            "high_confidence_fraction": top["high_confidence_fraction"],
            "ungapped_length": top["ungapped_length"],
            "substitutions_vs_query": top["substitutions_vs_query"],
        } if top else None,
        "ancestors": ancestors_sorted,
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "fireprot_asr", "result": run(*args, **kwargs)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "fireprot_asr", "error": "FireProt-ASR subprocess timed out."}
    except (ValueError, TypeError, OSError, RuntimeError) as exc:
        return {"ok": False, "tool": "fireprot_asr", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "fireprot_asr", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
