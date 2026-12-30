"""Standalone deterministic gene codon optimizer using host codon-usage tables."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any

TOOL_ROOT = Path(__file__).resolve().parent

# Standard genetic code (amino acid -> synonymous codons)
_GENETIC_CODE: dict[str, list[str]] = {
    "A": ["GCT", "GCC", "GCA", "GCG"],
    "R": ["CGT", "CGC", "CGA", "CGG", "AGA", "AGG"],
    "N": ["AAT", "AAC"],
    "D": ["GAT", "GAC"],
    "C": ["TGT", "TGC"],
    "Q": ["CAA", "CAG"],
    "E": ["GAA", "GAG"],
    "G": ["GGT", "GGC", "GGA", "GGG"],
    "H": ["CAT", "CAC"],
    "I": ["ATT", "ATC", "ATA"],
    "L": ["TTA", "TTG", "CTT", "CTC", "CTA", "CTG"],
    "K": ["AAA", "AAG"],
    "M": ["ATG"],
    "F": ["TTT", "TTC"],
    "P": ["CCT", "CCC", "CCA", "CCG"],
    "S": ["TCT", "TCC", "TCA", "TCG", "AGT", "AGC"],
    "T": ["ACT", "ACC", "ACA", "ACG"],
    "W": ["TGG"],
    "Y": ["TAT", "TAC"],
    "V": ["GTT", "GTC", "GTA", "GTG"],
    "*": ["TAA", "TAG", "TGA"],
}

_CODON_TO_AA: dict[str, str] = {
    codon: aa for aa, codons in _GENETIC_CODE.items() for codon in codons
}

# Relative synonymous codon usage weights (normalized per amino acid) derived from
# published host reference usage summaries (E. coli K12, S. cerevisiae, H. sapiens).
_HOST_TABLES: dict[str, dict[str, dict[str, float]]] = {
    "e_coli": {
        "A": {"GCG": 0.36, "GCC": 0.27, "GCA": 0.21, "GCT": 0.16},
        "R": {"CGT": 0.38, "CGC": 0.40, "CGG": 0.10, "CGA": 0.06, "AGA": 0.04, "AGG": 0.02},
        "N": {"AAC": 0.55, "AAT": 0.45},
        "D": {"GAT": 0.63, "GAC": 0.37},
        "C": {"TGC": 0.56, "TGT": 0.44},
        "Q": {"CAG": 0.65, "CAA": 0.35},
        "E": {"GAA": 0.69, "GAG": 0.31},
        "G": {"GGC": 0.40, "GGT": 0.34, "GGG": 0.15, "GGA": 0.11},
        "H": {"CAT": 0.57, "CAC": 0.43},
        "I": {"ATT": 0.51, "ATC": 0.42, "ATA": 0.07},
        "L": {"CTG": 0.50, "TTA": 0.13, "TTG": 0.13, "CTT": 0.10, "CTC": 0.10, "CTA": 0.04},
        "K": {"AAA": 0.76, "AAG": 0.24},
        "M": {"ATG": 1.00},
        "F": {"TTT": 0.57, "TTC": 0.43},
        "P": {"CCG": 0.52, "CCA": 0.19, "CCT": 0.16, "CCC": 0.13},
        "S": {"AGC": 0.28, "TCT": 0.15, "TCC": 0.15, "TCG": 0.15, "AGT": 0.15, "TCA": 0.12},
        "T": {"ACC": 0.44, "ACG": 0.27, "ACT": 0.16, "ACA": 0.13},
        "W": {"TGG": 1.00},
        "Y": {"TAT": 0.57, "TAC": 0.43},
        "V": {"GTG": 0.37, "GTT": 0.26, "GTC": 0.22, "GTA": 0.15},
        "*": {"TAA": 0.64, "TGA": 0.29, "TAG": 0.07},
    },
    "yeast": {
        "A": {"GCT": 0.38, "GCC": 0.22, "GCA": 0.29, "GCG": 0.11},
        "R": {"AGA": 0.48, "AGG": 0.21, "CGT": 0.15, "CGA": 0.07, "CGC": 0.06, "CGG": 0.03},
        "N": {"AAT": 0.59, "AAC": 0.41},
        "D": {"GAT": 0.65, "GAC": 0.35},
        "C": {"TGT": 0.63, "TGC": 0.37},
        "Q": {"CAA": 0.69, "CAG": 0.31},
        "E": {"GAA": 0.70, "GAG": 0.30},
        "G": {"GGT": 0.47, "GGA": 0.22, "GGC": 0.19, "GGG": 0.12},
        "H": {"CAT": 0.64, "CAC": 0.36},
        "I": {"ATT": 0.46, "ATC": 0.26, "ATA": 0.28},
        "L": {"TTG": 0.29, "TTA": 0.28, "CTT": 0.13, "CTA": 0.14, "CTG": 0.11, "CTC": 0.05},
        "K": {"AAA": 0.58, "AAG": 0.42},
        "M": {"ATG": 1.00},
        "F": {"TTT": 0.59, "TTC": 0.41},
        "P": {"CCA": 0.42, "CCT": 0.31, "CCC": 0.15, "CCG": 0.12},
        "S": {"TCT": 0.26, "TCC": 0.16, "TCA": 0.21, "AGT": 0.16, "AGC": 0.11, "TCG": 0.10},
        "T": {"ACT": 0.35, "ACA": 0.30, "ACC": 0.22, "ACG": 0.13},
        "W": {"TGG": 1.00},
        "Y": {"TAT": 0.56, "TAC": 0.44},
        "V": {"GTT": 0.39, "GTC": 0.21, "GTA": 0.21, "GTG": 0.19},
        "*": {"TAA": 0.48, "TGA": 0.29, "TAG": 0.23},
    },
    "human": {
        "A": {"GCC": 0.40, "GCT": 0.27, "GCA": 0.23, "GCG": 0.10},
        "R": {"AGG": 0.21, "AGA": 0.21, "CGG": 0.20, "CGC": 0.18, "CGA": 0.11, "CGT": 0.09},
        "N": {"AAC": 0.53, "AAT": 0.47},
        "D": {"GAC": 0.54, "GAT": 0.46},
        "C": {"TGC": 0.55, "TGT": 0.45},
        "Q": {"CAG": 0.74, "CAA": 0.26},
        "E": {"GAG": 0.58, "GAA": 0.42},
        "G": {"GGC": 0.34, "GGA": 0.25, "GGG": 0.25, "GGT": 0.16},
        "H": {"CAC": 0.58, "CAT": 0.42},
        "I": {"ATC": 0.47, "ATT": 0.36, "ATA": 0.17},
        "L": {"CTG": 0.40, "CTC": 0.20, "TTG": 0.13, "CTT": 0.13, "TTA": 0.08, "CTA": 0.06},
        "K": {"AAG": 0.57, "AAA": 0.43},
        "M": {"ATG": 1.00},
        "F": {"TTC": 0.54, "TTT": 0.46},
        "P": {"CCC": 0.32, "CCT": 0.29, "CCA": 0.28, "CCG": 0.11},
        "S": {"AGC": 0.24, "TCC": 0.22, "TCT": 0.19, "AGT": 0.15, "TCA": 0.15, "TCG": 0.05},
        "T": {"ACC": 0.36, "ACA": 0.28, "ACT": 0.25, "ACG": 0.11},
        "W": {"TGG": 1.00},
        "Y": {"TAC": 0.56, "TAT": 0.44},
        "V": {"GTG": 0.46, "GTC": 0.24, "GTT": 0.18, "GTA": 0.12},
        "*": {"TGA": 0.47, "TAA": 0.30, "TAG": 0.23},
    },
}

_COMMON_SITES: dict[str, str] = {
    "EcoRI": "GAATTC",
    "BamHI": "GGATCC",
    "HindIII": "AAGCTT",
    "XhoI": "CTCGAG",
    "NdeI": "CATATG",
    "BsaI": "GGTCTC",
    "BsmBI": "CGTCTC",
    "NotI": "GCGGCCGC",
}


def _translate(dna: str) -> str:
    return "".join(_CODON_TO_AA[dna[i : i + 3]] for i in range(0, len(dna), 3))


def _gc_content(dna: str) -> float:
    if not dna:
        return 0.0
    return (dna.count("G") + dna.count("C")) / len(dna)


def _cai(codons: list[str], table: dict[str, dict[str, float]]) -> float:
    logs = []
    for codon in codons:
        aa = _CODON_TO_AA[codon]
        freqs = table[aa]
        max_f = max(freqs.values())
        w = max(freqs[codon] / max_f, 1e-6)
        logs.append(math.log(w))
    return float(math.exp(sum(logs) / len(logs))) if logs else 0.0


def _resolve_sites(avoid_sites: list[str] | None) -> list[str]:
    if avoid_sites is None:
        return []
    if not isinstance(avoid_sites, list):
        raise ValueError("avoid_sites must be a list of enzyme names or DNA motifs.")
    motifs: list[str] = []
    for item in avoid_sites:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("Each entry in avoid_sites must be a non-empty string.")
        token = item.strip()
        if token in _COMMON_SITES:
            motifs.append(_COMMON_SITES[token])
        else:
            upper = token.upper()
            if not set(upper) <= {"A", "C", "G", "T"} or len(upper) < 4:
                raise ValueError(
                    f"Unknown enzyme name or invalid DNA motif in avoid_sites: {item!r}."
                )
            motifs.append(upper)
    return sorted(set(motifs))


def _find_sites(dna: str, motifs: list[str]) -> list[str]:
    return [motif for motif in motifs if motif in dna]


def run(
    protein_sequence: str | None = None,
    host: str = "e_coli",
    avoid_sites: list[str] | None = None,
    seed: int = 42,
    include_stop: bool = True,
    **_: Any,
) -> dict[str, Any]:
    """Deterministically codon-optimize a protein sequence for heterologous host expression."""
    if not isinstance(protein_sequence, str):
        raise ValueError("Parameter 'protein_sequence' is required and must be a string.")
    seq = "".join(protein_sequence.split()).upper()
    if not seq:
        raise ValueError("protein_sequence must not be empty.")
    invalid = sorted(set(seq) - set(_GENETIC_CODE.keys()))
    if invalid:
        raise ValueError(f"Unsupported amino-acid symbols: {''.join(invalid)}.")
    if not isinstance(host, str) or host not in _HOST_TABLES:
        raise ValueError(f"host must be one of: {', '.join(sorted(_HOST_TABLES))}.")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer.")
    if not isinstance(include_stop, bool):
        raise ValueError("include_stop must be a boolean.")

    motifs = _resolve_sites(avoid_sites)
    table = _HOST_TABLES[host]
    rng = random.Random(seed)

    target = seq + ("*" if include_stop and not seq.endswith("*") else "")
    codons: list[str] = []
    for aa in target:
        freqs = table[aa]
        options = sorted(freqs.keys(), key=lambda c: (-freqs[c], c))
        codons.append(options[0])

    # Avoid requested restriction motifs via deterministic synonymous swaps
    if motifs:
        for _ in range(32):
            dna = "".join(codons)
            hits = _find_sites(dna, motifs)
            if not hits:
                break
            swapped = False
            for motif in hits:
                start = dna.find(motif)
                if start < 0:
                    continue
                c_start = start // 3
                c_end = (start + len(motif) - 1) // 3
                indices = list(range(c_start, c_end + 1))
                rng.shuffle(indices)
                for idx in indices:
                    aa = target[idx]
                    alts = [c for c in _GENETIC_CODE[aa] if c != codons[idx]]
                    if not alts:
                        continue
                    alts.sort(key=lambda c: (-table[aa][c], c))
                    codons[idx] = alts[0]
                    swapped = True
                    break
                if swapped:
                    break
            if not swapped:
                break

    dna_sequence = "".join(codons)
    translated = _translate(dna_sequence)
    if translated != target:
        raise RuntimeError("Internal translation verification failed.")

    remaining = _find_sites(dna_sequence, motifs)
    coding_codons = codons[:-1] if target.endswith("*") else codons
    return {
        "operation": "codon_optimize_gene",
        "host": host,
        "seed": seed,
        "protein_length": len(seq),
        "dna_length": len(dna_sequence),
        "dna_sequence": dna_sequence,
        "gc_content": round(_gc_content(dna_sequence), 6),
        "cai": round(_cai(coding_codons, table), 6),
        "avoided_sites": motifs,
        "remaining_sites": remaining,
        "translation_verified": True,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": "codon_optimize_gene", "result": run(**kwargs)}
    except (ValueError, TypeError, RuntimeError) as exc:
        return {"ok": False, "tool": "codon_optimize_gene", "error": str(exc)}


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="Expression codon optimizer")
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--file", type=str)
    parser.add_argument("--json", type=str)
    args = parser.parse_args()
    if args.example:
        req = json.loads((TOOL_ROOT / "examples" / "request.json").read_text(encoding="utf-8"))
        print(json.dumps(run(**req), indent=2, allow_nan=False))
    elif args.file:
        print(json.dumps(run(**json.loads(Path(args.file).read_text(encoding="utf-8"))), indent=2, allow_nan=False))
    elif args.json:
        print(json.dumps(run(**json.loads(args.json)), indent=2, allow_nan=False))
    elif not sys.stdin.isatty():
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        print(json.dumps(call(**payload), allow_nan=False))
    else:
        parser.error("Pass --example, --file, --json, or pipe JSON on stdin")
