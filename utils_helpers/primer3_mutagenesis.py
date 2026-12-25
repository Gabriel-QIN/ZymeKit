"""Standalone site-directed mutagenesis primer designer.

Supports QuikChange-style overlapping complementary primers (``mode="overlap"``)
and Q5/inverse-PCR non-overlapping back-to-back primers (``mode="inverse"``),
host codon selection, SantaLucia (1998) nearest-neighbor thermodynamics (with
optional ``primer3-py`` backend), GC clamp checks, and secondary-structure
(hairpin / self-dimer) warnings.
"""

from __future__ import annotations

import json
import math
import re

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

_COMPLEMENT = str.maketrans("ACGT", "TGCA")

# SantaLucia (1998) PNAS 95:1460-1465 unified nearest-neighbor parameters:
# dH in kcal/mol, dS in cal/(mol*K)
_NN_DH: dict[str, float] = {
    "AA": -7.9, "TT": -7.9,
    "AT": -7.2,
    "TA": -7.2,
    "CA": -8.5, "TG": -8.5,
    "GT": -8.4, "AC": -8.4,
    "CT": -7.8, "AG": -7.8,
    "GA": -8.2, "TC": -8.2,
    "CG": -10.6,
    "GC": -9.8,
    "GG": -8.0, "CC": -8.0,
}

_NN_DS: dict[str, float] = {
    "AA": -22.2, "TT": -22.2,
    "AT": -20.4,
    "TA": -21.3,
    "CA": -22.7, "TG": -22.7,
    "GT": -22.4, "AC": -22.4,
    "CT": -21.0, "AG": -21.0,
    "GA": -22.2, "TC": -22.2,
    "CG": -27.2,
    "GC": -24.4,
    "GG": -19.9, "CC": -19.9,
}

_R_GAS = 1.9872  # cal/(mol*K)

_MODE_ALIASES: dict[str, str] = {
    "overlap": "overlap",
    "quikchange": "overlap",
    "inverse": "inverse",
    "q5": "inverse",
    "back_to_back": "inverse",
    "non_overlapping": "inverse",
}

_AA_MUT_RE = re.compile(r"^([ACDEFGHIKLMNPQRSTVWY*])(\d+)([ACDEFGHIKLMNPQRSTVWY*])$")
_CODON_MUT_RE = re.compile(r"^([ACDEFGHIKLMNPQRSTVWY*])?(\d+):([ACGT]{3})$")


def _revcomp(dna: str) -> str:
    return dna.translate(_COMPLEMENT)[::-1]


def _translate(dna: str) -> str:
    return "".join(_CODON_TO_AA[dna[i : i + 3]] for i in range(0, len(dna), 3))


def _gc_percent(dna: str) -> float:
    if not dna:
        return 0.0
    return 100.0 * (dna.count("G") + dna.count("C")) / len(dna)


def _santalucia_tm(
    dna: str,
    na_mm: float = 50.0,
    primer_nm: float = 250.0,
    mg_mm: float = 0.0,
) -> float:
    """Compute DNA duplex Tm (deg C) using SantaLucia (1998) + salt correction."""
    if not dna:
        return 0.0
    if len(dna) == 1:
        return 2.0 if dna in "AT" else 4.0

    dh = 0.0
    ds = 0.0
    for i in range(len(dna) - 1):
        dinuc = dna[i : i + 2]
        dh += _NN_DH[dinuc]
        ds += _NN_DS[dinuc]

    # Terminal initiation corrections (SantaLucia 1998 Table 2)
    for end_base in (dna[0], dna[-1]):
        if end_base in ("G", "C"):
            dh += 0.1
            ds += -2.8
        else:
            dh += 2.3
            ds += 4.1

    is_self_comp = dna == _revcomp(dna)
    if is_self_comp:
        ds += -1.4

    # Effective monovalent cation concentration (von Ahsen 2001 Mg2+ adjustment)
    na_eff_mm = na_mm + (120.0 * math.sqrt(mg_mm) if mg_mm > 0.0 else 0.0)
    na_molar = max(na_eff_mm / 1000.0, 1e-6)
    ds_salt = ds + 0.368 * (len(dna) - 1) * math.log(na_molar)

    ct_molar = max(primer_nm * 1e-9, 1e-12)
    symmetry_divisor = 1.0 if is_self_comp else 4.0
    tm_kelvin = (dh * 1000.0) / (ds_salt + _R_GAS * math.log(ct_molar / symmetry_divisor))
    return tm_kelvin - 273.15


def _detect_tm_backend() -> str:
    try:
        import primer3  # noqa: F401

        return "primer3"
    except ImportError:
        return "santalucia_1998"


def _calc_tm(
    dna: str,
    na_mm: float = 50.0,
    primer_nm: float = 250.0,
    mg_mm: float = 0.0,
    backend: str = "santalucia_1998",
) -> float:
    if not dna:
        return 0.0
    if backend == "primer3":
        import primer3

        return float(
            primer3.calc_tm(
                dna,
                mv_conc=na_mm,
                dv_conc=mg_mm,
                dna_conc=primer_nm,
            )
        )
    return _santalucia_tm(dna, na_mm=na_mm, primer_nm=primer_nm, mg_mm=mg_mm)


def _self_complementarity(dna: str) -> tuple[int, int]:
    """Return (max_contiguous_match, max_3p_anchor_match) against revcomp(dna)."""
    rc = _revcomp(dna)
    n = len(dna)
    max_run = 0
    max_3p = 0
    for shift in range(-(n - 1), n):
        run = 0
        end_3p_run = 0
        for i in range(n):
            j = i - shift
            if 0 <= j < n and dna[i] == rc[j]:
                run += 1
                if run > max_run:
                    max_run = run
                if i >= n - 5:
                    end_3p_run += 1
                    if end_3p_run > max_3p:
                        max_3p = end_3p_run
            else:
                run = 0
                if i >= n - 5:
                    end_3p_run = 0
    return max_run, max_3p


def _hairpin_stem(dna: str, min_loop: int = 3) -> int:
    """Return longest antiparallel complementary hairpin stem length with loop >= min_loop."""
    n = len(dna)
    rc = _revcomp(dna)
    best = 0
    # Antiparallel hairpin: dna[i..i+k-1] pairs with revcomp(dna[j_start..j_start+k-1]),
    # which equals rc[m..m+k-1] where j_start = n - m - k >= i + k + min_loop.
    for i in range(n):
        for m in range(n):
            max_k = (n - m - i - min_loop) // 2
            if max_k <= best:
                continue
            k = 0
            while k < max_k and dna[i + k] == rc[m + k]:
                k += 1
            if k > best:
                best = k
    return best


def _analyze_primer(
    seq: str,
    anneal_seq: str,
    na_mm: float,
    primer_nm: float,
    mg_mm: float,
    backend: str,
) -> dict:
    tm = _calc_tm(seq, na_mm=na_mm, primer_nm=primer_nm, mg_mm=mg_mm, backend=backend)
    annealing_tm = _calc_tm(
        anneal_seq, na_mm=na_mm, primer_nm=primer_nm, mg_mm=mg_mm, backend=backend
    )
    gc = _gc_percent(seq)
    gc_clamp_3p = bool(seq) and seq[-1] in ("G", "C")
    tail5 = seq[-5:]
    gc_count_3p_5nt = tail5.count("G") + tail5.count("C")

    self_comp_score, end_3p_comp = _self_complementarity(seq)
    hairpin_stem_len = _hairpin_stem(seq)

    if hairpin_stem_len >= 6:
        hairpin_risk = "high"
    elif hairpin_stem_len >= 4:
        hairpin_risk = "moderate"
    else:
        hairpin_risk = "low"

    if self_comp_score >= 6 or end_3p_comp >= 4:
        self_dimer_risk = "high"
    elif self_comp_score >= 4 or end_3p_comp >= 3:
        self_dimer_risk = "moderate"
    else:
        self_dimer_risk = "low"

    warnings: list[str] = []
    if not gc_clamp_3p:
        warnings.append("Missing 3' G/C clamp; primer terminates in A/T.")
    if gc_count_3p_5nt >= 4:
        warnings.append("High 3' GC content (>=4 of last 5 nt) may increase mispriming.")
    if gc < 40.0 or gc > 60.0:
        warnings.append(f"GC content ({gc:.1f}%) is outside the typical 40-60% range.")
    if hairpin_risk != "low":
        warnings.append(
            f"Potential hairpin structure detected (stem length {hairpin_stem_len} bp, {hairpin_risk} risk)."
        )
    if self_dimer_risk != "low":
        warnings.append(
            f"Self-complementarity detected (max {self_comp_score} bp, 3' {end_3p_comp} bp, {self_dimer_risk} risk)."
        )

    return {
        "sequence": seq,
        "annealing_sequence": anneal_seq,
        "length": len(seq),
        "annealing_length": len(anneal_seq),
        "tm": round(tm, 2),
        "annealing_tm": round(annealing_tm, 2),
        "gc_percent": round(gc, 2),
        "gc_clamp_3p": gc_clamp_3p,
        "gc_count_3p_5nt": gc_count_3p_5nt,
        "self_complementarity_score": self_comp_score,
        "self_complementarity_3p": end_3p_comp,
        "hairpin_stem_length": hairpin_stem_len,
        "hairpin_risk": hairpin_risk,
        "self_dimer_risk": self_dimer_risk,
        "warnings": warnings,
    }


def _select_flank_length(
    flank_full: str,
    take_from_left_end: bool,
    min_flank: int,
    max_flank: int,
    target_tm: float,
    na_mm: float,
    primer_nm: float,
    mg_mm: float,
    backend: str,
) -> tuple[int, str, bool]:
    """Select flank length in [min_flank, max_flank] closest to target_tm.

    When ``take_from_left_end`` is True, the primer's 3' end corresponds to the
    left-most base of ``flank_full`` (after reverse complementation, i.e., for a
    reverse primer whose 3' end extends upstream of the mutation). Otherwise the
    primer's 3' end is the right-most base of the slice extending downstream.
    """
    avail = len(flank_full)
    if avail == 0:
        return 0, "", True
    lo = min(min_flank, avail)
    hi = min(max_flank, avail)
    truncated = avail < min_flank

    best_score: tuple[float, int, int] | None = None
    best_len = lo
    best_anneal = ""

    for length in range(lo, hi + 1):
        if take_from_left_end:
            sub = flank_full[avail - length : avail]
            anneal = _revcomp(sub)
        else:
            sub = flank_full[:length]
            anneal = sub

        tm = _calc_tm(
            anneal, na_mm=na_mm, primer_nm=primer_nm, mg_mm=mg_mm, backend=backend
        )
        diff = abs(tm - target_tm)
        # Prefer 3' GC clamp when Tm difference is within 1.5 deg C
        has_clamp = 0 if anneal[-1] in ("G", "C") else 1
        bucket_diff = round(diff / 1.5) if diff <= 1.5 else diff
        score = (
            0.0 if diff <= 1.5 else diff,
            has_clamp,
            abs(tm - target_tm),
        )
        if best_score is None or score < best_score:
            best_score = score
            best_len = length
            best_anneal = anneal
            _ = bucket_diff

    return best_len, best_anneal, truncated


def _parse_mutations(
    mutations: list[str] | str,
    cds: str,
    host_table: dict[str, dict[str, float]],
) -> list[dict]:
    if isinstance(mutations, str):
        raw_items = [tok.strip() for tok in re.split(r"[\s,;]+", mutations.strip()) if tok.strip()]
    elif isinstance(mutations, list):
        raw_items = []
        for item in mutations:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("Each mutation entry must be a non-empty string.")
            raw_items.append(item.strip())
    else:
        raise ValueError("mutations must be a string or a list of mutation strings.")

    if not raw_items:
        raise ValueError("mutations must not be empty.")

    num_codons = len(cds) // 3
    parsed: list[dict] = []
    seen_positions: set[int] = set()

    for raw in raw_items:
        token = raw.upper()
        m_aa = _AA_MUT_RE.match(token)
        m_codon = _CODON_MUT_RE.match(token)
        if m_aa:
            wt_aa, pos_s, mut_aa = m_aa.group(1), m_aa.group(2), m_aa.group(3)
            pos = int(pos_s)
            if pos < 1 or pos > num_codons:
                raise ValueError(
                    f"Mutation {raw!r} position {pos} is out of range 1..{num_codons}."
                )
            codon_start = (pos - 1) * 3
            wt_codon = cds[codon_start : codon_start + 3]
            actual_aa = _CODON_TO_AA[wt_codon]
            if actual_aa != wt_aa:
                raise ValueError(
                    f"Mutation {raw!r} expects WT amino acid {wt_aa} at position {pos}, "
                    f"but CDS codon {wt_codon} encodes {actual_aa}."
                )
            freqs = host_table[mut_aa]
            mut_codon = sorted(freqs.keys(), key=lambda c: (-freqs[c], c))[0]
            label = f"{wt_aa}{pos}{mut_aa}"
        elif m_codon:
            opt_wt, pos_s, mut_codon = m_codon.group(1), m_codon.group(2), m_codon.group(3)
            pos = int(pos_s)
            if pos < 1 or pos > num_codons:
                raise ValueError(
                    f"Mutation {raw!r} position {pos} is out of range 1..{num_codons}."
                )
            codon_start = (pos - 1) * 3
            wt_codon = cds[codon_start : codon_start + 3]
            actual_aa = _CODON_TO_AA[wt_codon]
            if opt_wt is not None and opt_wt != actual_aa:
                raise ValueError(
                    f"Mutation {raw!r} expects WT amino acid {opt_wt} at position {pos}, "
                    f"but CDS codon {wt_codon} encodes {actual_aa}."
                )
            mut_aa = _CODON_TO_AA[mut_codon]
            label = f"{actual_aa}{pos}{mut_aa}:{mut_codon}"
        else:
            raise ValueError(
                f"Unrecognized mutation format {raw!r}. Expected e.g. 'S160A' or 'S160:GCG'."
            )

        if pos in seen_positions:
            raise ValueError(f"Duplicate mutation specified for codon position {pos}.")
        seen_positions.add(pos)

        parsed.append(
            {
                "mutation": label,
                "position": pos,
                "wt_aa": actual_aa,
                "mut_aa": mut_aa,
                "wt_codon": wt_codon,
                "mut_codon": mut_codon,
                "codon_start": codon_start,
                "codon_end": codon_start + 3,
            }
        )

    return parsed


def run(
    sequence: str,
    mutations: list[str] | str,
    mode: str = "overlap",
    target_tm: float = 60.0,
    min_flank: int = 12,
    max_flank: int = 24,
    host: str = "e_coli",
    na_mm: float = 50.0,
    primer_nm: float = 250.0,
    mg_mm: float = 0.0,
) -> dict:
    """Design site-directed mutagenesis primers for a DNA coding sequence."""
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a string.")
    cds = "".join(sequence.split()).upper().replace("U", "T")
    if not cds:
        raise ValueError("sequence must not be empty.")
    invalid_bases = sorted(set(cds) - {"A", "C", "G", "T"})
    if invalid_bases:
        raise ValueError(f"sequence contains non-DNA characters: {''.join(invalid_bases)}.")
    if len(cds) < 9 or len(cds) % 3 != 0:
        raise ValueError("sequence length must be at least 9 bp and divisible by 3 (coding sequence).")

    if not isinstance(mode, str) or mode.strip().lower() not in _MODE_ALIASES:
        raise ValueError("mode must be 'overlap' (or 'quikchange') or 'inverse' (or 'q5').")
    canonical_mode = _MODE_ALIASES[mode.strip().lower()]

    if not isinstance(host, str) or host not in _HOST_TABLES:
        raise ValueError(f"host must be one of: {', '.join(sorted(_HOST_TABLES))}.")

    if type(min_flank) is not int or min_flank < 6:
        raise ValueError("min_flank must be an integer >= 6.")
    if type(max_flank) is not int or max_flank < min_flank:
        raise ValueError("max_flank must be an integer >= min_flank.")

    for name, val, allow_zero in (
        ("target_tm", target_tm, False),
        ("na_mm", na_mm, False),
        ("primer_nm", primer_nm, False),
        ("mg_mm", mg_mm, True),
    ):
        if type(val) not in (int, float) or not math.isfinite(float(val)):
            raise ValueError(f"{name} must be a finite number.")
        if (val < 0.0) if allow_zero else (val <= 0.0):
            op = ">= 0" if allow_zero else "> 0"
            raise ValueError(f"{name} must be {op}.")

    target_tm_f = float(target_tm)
    na_mm_f = float(na_mm)
    primer_nm_f = float(primer_nm)
    mg_mm_f = float(mg_mm)

    host_table = _HOST_TABLES[host]
    parsed_mutations = _parse_mutations(mutations, cds, host_table)
    tm_backend = _detect_tm_backend()

    mutated_chars = list(cds)
    for item in parsed_mutations:
        s, e = item["codon_start"], item["codon_end"]
        mutated_chars[s:e] = list(item["mut_codon"])
    mutated_sequence = "".join(mutated_chars)

    wt_protein = _translate(cds)
    mutated_protein = _translate(mutated_sequence)

    global_warnings: list[str] = []
    sorted_positions = sorted(m["position"] for m in parsed_mutations)
    for p1, p2 in zip(sorted_positions, sorted_positions[1:]):
        if (p2 - p1) * 3 <= max_flank:
            global_warnings.append(
                f"Mutations at positions {p1} and {p2} are within {max_flank} bp; "
                "consider sequential mutagenesis or a combined oligo."
            )

    designed: list[dict] = []
    for item in parsed_mutations:
        c_start = item["codon_start"]
        c_end = item["codon_end"]
        mut_codon = item["mut_codon"]

        left_pool = cds[max(0, c_start - max_flank) : c_start]
        right_pool = cds[c_end : min(len(cds), c_end + max_flank)]

        left_len, rev_anneal, left_trunc = _select_flank_length(
            left_pool,
            take_from_left_end=True,
            min_flank=min_flank,
            max_flank=max_flank,
            target_tm=target_tm_f,
            na_mm=na_mm_f,
            primer_nm=primer_nm_f,
            mg_mm=mg_mm_f,
            backend=tm_backend,
        )
        right_len, fwd_anneal, right_trunc = _select_flank_length(
            right_pool,
            take_from_left_end=False,
            min_flank=min_flank,
            max_flank=max_flank,
            target_tm=target_tm_f,
            na_mm=na_mm_f,
            primer_nm=primer_nm_f,
            mg_mm=mg_mm_f,
            backend=tm_backend,
        )

        left_flank = cds[c_start - left_len : c_start]
        right_flank = cds[c_end : c_end + right_len]

        if canonical_mode == "overlap":
            fwd_seq = left_flank + mut_codon + right_flank
            rev_seq = _revcomp(fwd_seq)
        else:
            fwd_seq = mut_codon + right_flank
            rev_seq = _revcomp(left_flank)

        fwd_info = _analyze_primer(
            fwd_seq, fwd_anneal, na_mm_f, primer_nm_f, mg_mm_f, tm_backend
        )
        rev_info = _analyze_primer(
            rev_seq, rev_anneal, na_mm_f, primer_nm_f, mg_mm_f, tm_backend
        )

        site_warnings: list[str] = []
        if left_trunc:
            site_warnings.append(
                f"5' flanking template ({len(left_pool)} bp) is shorter than min_flank ({min_flank} bp)."
            )
        if right_trunc:
            site_warnings.append(
                f"3' flanking template ({len(right_pool)} bp) is shorter than min_flank ({min_flank} bp)."
            )
        tm_diff = abs(fwd_info["annealing_tm"] - rev_info["annealing_tm"])
        if tm_diff > 5.0:
            site_warnings.append(
                f"Annealing Tm difference between forward and reverse primers is {tm_diff:.1f} C (> 5 C)."
            )
        if item["wt_codon"] == mut_codon:
            site_warnings.append(
                f"Mutant codon {mut_codon} is identical to wild-type codon at position {item['position']}."
            )

        designed.append(
            {
                "mutation": item["mutation"],
                "position": item["position"],
                "wt_aa": item["wt_aa"],
                "mut_aa": item["mut_aa"],
                "wt_codon": item["wt_codon"],
                "mut_codon": mut_codon,
                "codon_start": c_start,
                "codon_end": c_end,
                "left_flank_length": left_len,
                "right_flank_length": right_len,
                "forward": fwd_info,
                "reverse": rev_info,
                "tm_difference": round(tm_diff, 2),
                "warnings": site_warnings,
            }
        )

    return {
        "operation": "primer3_mutagenesis",
        "mode": canonical_mode,
        "host": host,
        "tm_backend": tm_backend,
        "parameters": {
            "target_tm": target_tm_f,
            "min_flank": min_flank,
            "max_flank": max_flank,
            "na_mm": na_mm_f,
            "primer_nm": primer_nm_f,
            "mg_mm": mg_mm_f,
        },
        "wildtype_length": len(cds),
        "mutated_sequence": mutated_sequence,
        "wildtype_protein": wt_protein,
        "mutated_protein": mutated_protein,
        "mutations": designed,
        "warnings": global_warnings,
        "mutation_verified": True,
    }


def call(
    sequence: str,
    mutations: list[str] | str,
    mode: str = "overlap",
    target_tm: float = 60.0,
    min_flank: int = 12,
    max_flank: int = 24,
    host: str = "e_coli",
    na_mm: float = 50.0,
    primer_nm: float = 250.0,
    mg_mm: float = 0.0,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "primer3_mutagenesis",
            "result": run(
                sequence=sequence,
                mutations=mutations,
                mode=mode,
                target_tm=target_tm,
                min_flank=min_flank,
                max_flank=max_flank,
                host=host,
                na_mm=na_mm,
                primer_nm=primer_nm,
                mg_mm=mg_mm,
            ),
        }
    except (ValueError, TypeError, RuntimeError) as exc:
        return {"ok": False, "tool": "primer3_mutagenesis", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "primer3_mutagenesis", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
