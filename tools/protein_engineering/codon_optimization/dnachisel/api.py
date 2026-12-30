"""Standalone DNA Chisel codon optimization API for host-specific gene synthesis."""

from __future__ import annotations

import json
import math
import random
import re
import sys
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "dnachisel"
_AA_ALPHABET = set("ACDEFGHIKLMNPQRSTVWY")
_DNA_RE = re.compile(r"^[ACGT]+$")

_HOST_TABLE_ALIASES: dict[str, str] = {
    "e_coli": "e_coli_316407",
    "ecoli": "e_coli_316407",
    "escherichia_coli": "e_coli_316407",
    "e_coli_316407": "e_coli_316407",
    "s_cerevisiae": "s_cerevisiae_4932",
    "yeast": "s_cerevisiae_4932",
    "saccharomyces_cerevisiae": "s_cerevisiae_4932",
    "s_cerevisiae_4932": "s_cerevisiae_4932",
    "b_subtilis": "b_subtilis_1423",
    "bacillus_subtilis": "b_subtilis_1423",
    "b_subtilis_1423": "b_subtilis_1423",
    "h_sapiens": "h_sapiens_9606",
    "human": "h_sapiens_9606",
    "h_sapiens_9606": "h_sapiens_9606",
    "m_musculus": "m_musculus_10090",
    "m_musculus_10090": "m_musculus_10090",
    "c_elegans": "c_elegans_6239",
    "c_elegans_6239": "c_elegans_6239",
    "d_melanogaster": "d_melanogaster_7227",
    "d_melanogaster_7227": "d_melanogaster_7227",
    "g_gallus": "g_gallus_9031",
    "g_gallus_9031": "g_gallus_9031",
    "p_pastoris": "p_pastoris_4922",
    "pichia_pastoris": "p_pastoris_4922",
    "k_phaffii": "p_pastoris_4922",
    "p_pastoris_4922": "p_pastoris_4922",
}

# Standard Kazusa codon usage frequencies for Komagataella phaffii (Pichia pastoris, TaxID 4922)
_P_PASTORIS_CODON_TABLE: dict[str, dict[str, float]] = {
    "A": {"GCT": 0.45, "GCC": 0.26, "GCA": 0.23, "GCG": 0.06},
    "C": {"TGT": 0.64, "TGC": 0.36},
    "D": {"GAT": 0.58, "GAC": 0.42},
    "E": {"GAA": 0.56, "GAG": 0.44},
    "F": {"TTT": 0.54, "TTC": 0.46},
    "G": {"GGT": 0.44, "GGA": 0.33, "GGC": 0.14, "GGG": 0.09},
    "H": {"CAT": 0.57, "CAC": 0.43},
    "I": {"ATT": 0.50, "ATC": 0.31, "ATA": 0.19},
    "K": {"AAG": 0.53, "AAA": 0.47},
    "L": {"TTG": 0.33, "CTT": 0.16, "CTA": 0.11, "CTG": 0.16, "TTA": 0.16, "CTC": 0.08},
    "M": {"ATG": 1.00},
    "N": {"AAC": 0.51, "AAT": 0.49},
    "P": {"CCA": 0.42, "CCT": 0.35, "CCC": 0.15, "CCG": 0.08},
    "Q": {"CAA": 0.61, "CAG": 0.39},
    "R": {"AGA": 0.48, "AGG": 0.16, "CGT": 0.17, "CGA": 0.10, "CGC": 0.05, "CGG": 0.04},
    "S": {"TCT": 0.29, "TCC": 0.20, "TCA": 0.18, "AGT": 0.15, "AGC": 0.11, "TCG": 0.07},
    "T": {"ACT": 0.40, "ACC": 0.26, "ACA": 0.24, "ACG": 0.10},
    "V": {"GTT": 0.42, "GTC": 0.23, "GTA": 0.15, "GTG": 0.20},
    "W": {"TGG": 1.00},
    "Y": {"TAC": 0.53, "TAT": 0.47},
    "*": {"TAA": 0.51, "TGA": 0.29, "TAG": 0.20},
}


def _clean_protein_sequence(raw: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("protein_sequence must be a non-empty amino acid string.")
    lines = [line.strip() for line in raw.strip().splitlines() if not line.strip().startswith(">")]
    seq = "".join(lines).replace(" ", "").upper()
    if seq.endswith("*"):
        seq = seq[:-1]
    if not seq:
        raise ValueError("protein_sequence is empty after removing FASTA headers.")
    invalid = sorted(set(seq) - _AA_ALPHABET)
    if invalid:
        raise ValueError(f"Unsupported amino acid characters in protein_sequence: {invalid}")
    return seq


def _resolve_codon_table(host: str) -> tuple[str, dict[str, dict[str, float]]]:
    if not isinstance(host, str) or not host.strip():
        raise ValueError("host must be a non-empty string.")
    key = host.strip().lower().replace("-", "_").replace(" ", "_")
    canonical = _HOST_TABLE_ALIASES.get(key, key)
    if canonical == "p_pastoris_4922":
        return canonical, _P_PASTORIS_CODON_TABLE

    import python_codon_tables as pct

    if canonical not in pct.available_codon_tables_names:
        supported = sorted(set(_HOST_TABLE_ALIASES.values()) | set(pct.available_codon_tables_names))
        raise ValueError(f"Unsupported host '{host}'. Supported codon tables: {supported}")
    table = pct.get_codons_table(canonical)
    # Convert U -> T in keys for DNA consistency
    dna_table: dict[str, dict[str, float]] = {}
    for aa, codons in table.items():
        dna_table[aa] = {codon.replace("U", "T"): float(freq) for codon, freq in codons.items()}
    return canonical, dna_table


def _compute_cai(dna_seq: str, codon_table: dict[str, dict[str, float]], has_stop: bool) -> float:
    """Compute geometric mean relative adaptiveness (CAI) across coding codons."""
    coding_len = len(dna_seq) - 3 if has_stop else len(dna_seq)
    rel_weights: dict[str, float] = {}
    for aa, freqs in codon_table.items():
        if aa == "*" or not freqs:
            continue
        max_f = max(freqs.values())
        if max_f <= 0:
            continue
        for codon, f in freqs.items():
            rel_weights[codon] = max(f / max_f, 1e-6)

    log_sum = 0.0
    n_codons = 0
    for i in range(0, coding_len, 3):
        codon = dna_seq[i : i + 3]
        if codon in rel_weights:
            log_sum += math.log(rel_weights[codon])
            n_codons += 1
    return float(math.exp(log_sum / n_codons)) if n_codons > 0 else 0.0


def _max_homopolymer_run(dna_seq: str) -> int:
    if not dna_seq:
        return 0
    best = 1
    cur = 1
    for i in range(1, len(dna_seq)):
        if dna_seq[i] == dna_seq[i - 1]:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 1
    return best


def _reverse_complement(seq: str) -> str:
    return seq.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def _count_pattern_occurrences(dna_seq: str, pattern: str) -> int:
    """Count occurrences of a DNA motif or Bio.Restriction enzyme site on both strands."""
    from Bio import Restriction

    upper = pattern.strip()
    if upper and _DNA_RE.match(upper.upper()):
        motif = upper.upper()
    elif hasattr(Restriction, upper):
        enzyme = getattr(Restriction, upper)
        motif = str(enzyme.site).upper()
    else:
        raise ValueError(f"Unknown restriction enzyme or invalid DNA motif: '{pattern}'.")

    rc = _reverse_complement(motif)
    count = len(re.findall(f"(?={motif})", dna_seq))
    if rc != motif:
        count += len(re.findall(f"(?={rc})", dna_seq))
    return count


def run(
    protein_sequence: str,
    host: str = "e_coli",
    avoid_restriction_sites: list[str] | None = None,
    gc_min: float = 0.40,
    gc_max: float = 0.65,
    gc_window: int = 50,
    max_homopolymer: int = 6,
    add_stop_codon: bool = True,
    optimization_method: str = "use_best_codon",
    seed: int = 42,
) -> dict[str, Any]:
    """Optimize a coding DNA sequence for a target expression host using DNA Chisel.

    Args:
        protein_sequence: Target amino acid sequence (1-letter IUPAC codes; FASTA headers allowed).
        host: Host organism alias or codon table name (e.g. ``"e_coli"``, ``"p_pastoris"``, ``"s_cerevisiae"``).
        avoid_restriction_sites: List of restriction enzyme names (e.g. ``"BsaI"``) or DNA motifs to avoid.
        gc_min: Minimum allowed GC fraction in sliding window (0.0–1.0).
        gc_max: Maximum allowed GC fraction in sliding window (0.0–1.0).
        gc_window: Sliding window length in base pairs for GC content constraint.
        max_homopolymer: Maximum allowed identical-base run length (>= 3).
        add_stop_codon: Whether to append a host-preferred stop codon at the 3' end.
        optimization_method: DNA Chisel CodonOptimize method (``"use_best_codon"``, ``"match_codon_usage"``, ``"harmonize_rca"``).
        seed: Random seed for deterministic optimization.

    Returns:
        Dictionary containing the optimized DNA sequence, verified translation, GC%, CAI, and constraint diagnostics.
    """
    try:
        import dnachisel as dc
        from Bio.Seq import Seq
    except ImportError as exc:
        raise RuntimeError(
            "DNA Chisel backend is missing. Install dependencies with ./install.sh "
            "(requires dnachisel, python_codon_tables, and biopython)."
        ) from exc

    seq_aa = _clean_protein_sequence(protein_sequence)
    table_name, codon_table = _resolve_codon_table(host)

    if not (0.0 <= gc_min < gc_max <= 1.0):
        raise ValueError(f"Expected 0.0 <= gc_min < gc_max <= 1.0, got gc_min={gc_min}, gc_max={gc_max}.")
    if not isinstance(gc_window, int) or gc_window < 10:
        raise ValueError(f"gc_window must be an integer >= 10, got {gc_window}.")
    if not isinstance(max_homopolymer, int) or max_homopolymer < 3:
        raise ValueError(f"max_homopolymer must be an integer >= 3, got {max_homopolymer}.")
    if optimization_method not in ("use_best_codon", "match_codon_usage", "harmonize_rca"):
        raise ValueError(
            f"Unsupported optimization_method '{optimization_method}'. "
            "Expected 'use_best_codon', 'match_codon_usage', or 'harmonize_rca'."
        )

    if avoid_restriction_sites is None:
        avoid_restriction_sites = ["BsaI", "BsmBI", "EcoRI", "BamHI", "XhoI", "NdeI"]
    if not isinstance(avoid_restriction_sites, list):
        raise ValueError("avoid_restriction_sites must be a list of enzyme names or DNA motifs.")

    import numpy as np

    random.seed(seed)
    np.random.seed(seed)

    # Reverse-translate using top codon per amino acid as clean starting DNA
    best_codons = {
        aa: max(codons.items(), key=lambda kv: kv[1])[0]
        for aa, codons in codon_table.items()
        if codons
    }
    init_codons = [best_codons[aa] for aa in seq_aa]
    if add_stop_codon:
        init_codons.append(best_codons.get("*", "TAA"))
    initial_dna = "".join(init_codons)

    constraints: list[Any] = [
        dc.EnforceTranslation(location=(0, len(initial_dna))),
        dc.EnforceGCContent(mini=gc_min, maxi=gc_max, window=min(gc_window, len(initial_dna))),
    ]

    for base in ("A", "T", "C", "G"):
        constraints.append(dc.AvoidPattern(base * (max_homopolymer + 1)))

    for site in avoid_restriction_sites:
        if not isinstance(site, str) or not site.strip():
            raise ValueError(f"Invalid restriction site entry: {site!r}")
        token = site.strip()
        if _DNA_RE.match(token.upper()):
            constraints.append(dc.AvoidPattern(token.upper()))
        else:
            from Bio import Restriction

            if not hasattr(Restriction, token):
                raise ValueError(f"Unknown restriction enzyme or invalid DNA motif: '{token}'.")
            constraints.append(dc.AvoidPattern(dc.EnzymeSitePattern(token)))

    objectives = [
        dc.CodonOptimize(
            codon_usage_table=codon_table,
            location=(0, len(seq_aa) * 3),
            method=optimization_method,
        )
    ]

    problem = dc.DnaOptimizationProblem(
        sequence=initial_dna,
        constraints=constraints,
        objectives=objectives,
        logger=None,
    )
    problem.resolve_constraints()
    problem.optimize()

    optimized_dna = str(problem.sequence).upper()
    translated_full = str(Seq(optimized_dna).translate())
    if add_stop_codon:
        if not translated_full.endswith("*"):
            raise RuntimeError("Optimized DNA does not end with a stop codon as requested.")
        translated_protein = translated_full[:-1]
    else:
        translated_protein = translated_full

    matches = sum(a == b for a, b in zip(seq_aa, translated_protein))
    translation_identity = float(matches / len(seq_aa)) if len(translated_protein) == len(seq_aa) else 0.0
    if translated_protein != seq_aa:
        raise RuntimeError(
            f"Translation verification failed: expected length {len(seq_aa)}, got {len(translated_protein)}."
        )

    gc_content = float((optimized_dna.count("G") + optimized_dna.count("C")) / len(optimized_dna))
    cai_score = _compute_cai(optimized_dna, codon_table, has_stop=add_stop_codon)
    max_homo_found = _max_homopolymer_run(optimized_dna)
    remaining_sites = {
        site.strip(): _count_pattern_occurrences(optimized_dna, site) for site in avoid_restriction_sites
    }
    constraints_passed = bool(problem.all_constraints_pass())

    return {
        "tool": _TOOL_KEY,
        "host": host,
        "codon_table": table_name,
        "optimization_method": optimization_method,
        "protein_length": len(seq_aa),
        "dna_length": len(optimized_dna),
        "has_stop_codon": bool(add_stop_codon),
        "optimized_dna": optimized_dna,
        "translated_protein": translated_protein,
        "translation_identity": round(translation_identity, 6),
        "gc_content": round(gc_content, 4),
        "cai_score": round(cai_score, 4),
        "max_homopolymer_found": max_homo_found,
        "avoided_patterns_remaining": remaining_sites,
        "constraints_passed": constraints_passed,
        "constraints_summary": problem.constraints_text_summary(),
        "objectives_summary": problem.objectives_text_summary(),
    }


def call(**kwargs: Any) -> dict[str, Any]:
    """Envelope wrapper returning ``{"ok": True, "tool": "dnachisel", "result": ...}``."""
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_KEY, "error": f"{type(exc).__name__}: {exc}"}


def describe() -> dict[str, Any]:
    """Return the toolkit schema without loading runtime dependencies."""
    schema_path = TOOL_DIR / "schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    payload = json.load(sys.stdin)
    print(json.dumps(run(**payload), indent=2, allow_nan=False))
