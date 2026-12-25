"""Standalone Golden Gate / Gibson cloning assembly checker and domesticator.

Scans both strands of an insert DNA sequence for internal restriction sites,
generates cloning PCR primers with Type IIS overhangs (BsaI, BsmBI, Esp3I,
BbsI, SapI) or Gibson Assembly homology tails (>= 20 bp with Tm evaluation),
and optionally applies synonymous reading-frame codon substitutions to eliminate
conflicting internal restriction sites while preserving translation.
"""

from __future__ import annotations

import json
import math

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

_NN_DH: dict[str, float] = {
    "AA": -7.9, "TT": -7.9, "AT": -7.2, "TA": -7.2,
    "CA": -8.5, "TG": -8.5, "GT": -8.4, "AC": -8.4,
    "CT": -7.8, "AG": -7.8, "GA": -8.2, "TC": -8.2,
    "CG": -10.6, "GC": -9.8, "GG": -8.0, "CC": -8.0,
}

_NN_DS: dict[str, float] = {
    "AA": -22.2, "TT": -22.2, "AT": -20.4, "TA": -21.3,
    "CA": -22.7, "TG": -22.7, "GT": -22.4, "AC": -22.4,
    "CT": -21.0, "AG": -21.0, "GA": -22.2, "TC": -22.2,
    "CG": -27.2, "GC": -24.4, "GG": -19.9, "CC": -19.9,
}

_TYPE_IIS_ENZYMES: dict[str, dict] = {
    "BsaI": {"motif": "GGTCTC", "spacer": "A", "overhang_len": 4, "cap": "GCGA"},
    "BsmBI": {"motif": "CGTCTC", "spacer": "A", "overhang_len": 4, "cap": "GCGA"},
    "Esp3I": {"motif": "CGTCTC", "spacer": "A", "overhang_len": 4, "cap": "GCGA"},
    "BbsI": {"motif": "GAAGAC", "spacer": "AT", "overhang_len": 4, "cap": "GCGA"},
    "SapI": {"motif": "GCTCTTC", "spacer": "A", "overhang_len": 3, "cap": "GCGA"},
}

_COMMON_ENZYMES: dict[str, str] = {
    "BsaI": "GGTCTC",
    "BsmBI": "CGTCTC",
    "Esp3I": "CGTCTC",
    "BbsI": "GAAGAC",
    "SapI": "GCTCTTC",
    "NdeI": "CATATG",
    "XhoI": "CTCGAG",
    "EcoRI": "GAATTC",
    "BamHI": "GGATCC",
    "NotI": "GCGGCCGC",
    "HindIII": "AAGCTT",
    "NcoI": "CCATGG",
    "SacI": "GAGCTC",
    "SalI": "GTCGAC",
    "KpnI": "GGTACC",
    "XbaI": "TCTAGA",
    "SpeI": "ACTAGT",
    "PstI": "CTGCAG",
    "SmaI": "CCCGGG",
    "BglII": "AGATCT",
}

_ENZYME_CANONICAL: dict[str, str] = {k.lower(): k for k in _COMMON_ENZYMES}
_TYPE_IIS_CANONICAL: dict[str, str] = {k.lower(): k for k in _TYPE_IIS_ENZYMES}

_METHOD_ALIASES: dict[str, str] = {
    "golden_gate": "golden_gate",
    "goldengate": "golden_gate",
    "type_iis": "golden_gate",
    "gibson": "gibson",
    "gibson_assembly": "gibson",
    "homology": "gibson",
}

# Neutral ~50% GC template used for default Gibson vector homology arms
_DEFAULT_LEFT_HOMOLOGY = "ACTGGCCGTCGTTTTACAACGTCGTGACTGGGAAAACCCT"
_DEFAULT_RIGHT_HOMOLOGY = "AGTCATAGCTGTTTCCTGTGTGAAATTGTTATCCGCTCAC"


def _revcomp(dna: str) -> str:
    return dna.translate(_COMPLEMENT)[::-1]


def _translate_frame(dna: str, frame_offset: int) -> str:
    usable_len = ((len(dna) - frame_offset) // 3) * 3
    end = frame_offset + usable_len
    return "".join(_CODON_TO_AA[dna[i : i + 3]] for i in range(frame_offset, end, 3))


def _santalucia_tm(dna: str, na_mm: float = 50.0, primer_nm: float = 250.0) -> float:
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
    for end_base in (dna[0], dna[-1]):
        if end_base in ("G", "C"):
            dh += 0.1
            ds += -2.8
        else:
            dh += 2.3
            ds += 4.1
    if dna == _revcomp(dna):
        ds += -1.4
    na_molar = max(na_mm / 1000.0, 1e-6)
    ds_salt = ds + 0.368 * (len(dna) - 1) * math.log(na_molar)
    ct_molar = max(primer_nm * 1e-9, 1e-12)
    div = 1.0 if dna == _revcomp(dna) else 4.0
    return (dh * 1000.0) / (ds_salt + 1.9872 * math.log(ct_molar / div)) - 273.15


def _calc_tm(dna: str, na_mm: float = 50.0, primer_nm: float = 250.0) -> float:
    try:
        import primer3

        return float(primer3.calc_tm(dna, mv_conc=na_mm, dna_conc=primer_nm))
    except ImportError:
        return _santalucia_tm(dna, na_mm=na_mm, primer_nm=primer_nm)


def _gc_percent(dna: str) -> float:
    return (100.0 * (dna.count("G") + dna.count("C")) / len(dna)) if dna else 0.0


def _resolve_enzyme_list(items: list[str] | None) -> list[tuple[str, str]]:
    if items is None:
        return []
    if not isinstance(items, list):
        raise ValueError("vector_sites must be a list of enzyme names or DNA motifs.")
    resolved: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for raw in items:
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError("Each entry in vector_sites must be a non-empty string.")
        token = raw.strip()
        canon = _ENZYME_CANONICAL.get(token.lower())
        if canon is not None:
            pair = (canon, _COMMON_ENZYMES[canon])
        else:
            motif = token.upper()
            if not set(motif) <= {"A", "C", "G", "T"} or len(motif) < 4:
                raise ValueError(
                    f"Unknown enzyme name or invalid DNA motif in vector_sites: {raw!r}."
                )
            pair = (motif, motif)
        if pair not in seen:
            seen.add(pair)
            resolved.append(pair)
    return resolved


def _scan_sites(dna: str, enzymes: list[tuple[str, str]]) -> list[dict]:
    hits: list[dict] = []
    for name, motif in enzymes:
        rc_motif = _revcomp(motif)
        palindromic = motif == rc_motif
        m_len = len(motif)

        idx = 0
        while True:
            pos = dna.find(motif, idx)
            if pos < 0:
                break
            hits.append(
                {
                    "enzyme": name,
                    "motif": motif,
                    "strand": "+/-" if palindromic else "+",
                    "start": pos,
                    "end": pos + m_len,
                    "position_1based": pos + 1,
                }
            )
            idx = pos + 1

        if not palindromic:
            idx = 0
            while True:
                pos = dna.find(rc_motif, idx)
                if pos < 0:
                    break
                hits.append(
                    {
                        "enzyme": name,
                        "motif": motif,
                        "matched_sequence": rc_motif,
                        "strand": "-",
                        "start": pos,
                        "end": pos + m_len,
                        "position_1based": pos + 1,
                    }
                )
                idx = pos + 1

    hits.sort(key=lambda h: (h["start"], h["enzyme"], h["strand"]))
    return hits


def _contains_any_motif(dna: str, motifs: list[str]) -> bool:
    for motif in motifs:
        if motif in dna or _revcomp(motif) in dna:
            return True
    return False


def _domesticate_sequence(
    dna: str,
    target_enzymes: list[tuple[str, str]],
    frame_offset: int,
    host_table: dict[str, dict[str, float]],
) -> tuple[str, list[dict], list[dict]]:
    """Eliminate target restriction sites via synonymous reading-frame swaps."""
    if not target_enzymes:
        return dna, [], []

    usable_len = ((len(dna) - frame_offset) // 3) * 3
    if usable_len < 3:
        remaining = _scan_sites(dna, target_enzymes)
        return dna, [], remaining

    prefix = dna[:frame_offset]
    suffix = dna[frame_offset + usable_len :]
    codons = [dna[i : i + 3] for i in range(frame_offset, frame_offset + usable_len, 3)]
    orig_protein = "".join(_CODON_TO_AA[c] for c in codons)

    target_motifs = sorted({m for _, m in target_enzymes})
    edits: list[dict] = []

    for _ in range(max(16, len(codons))):
        current_dna = prefix + "".join(codons) + suffix
        hits = _scan_sites(current_dna, target_enzymes)
        if not hits:
            break
        old_hit_keys = {(h["enzyme"], h["strand"], h["start"]) for h in hits}

        fixed_one = False
        for hit in hits:
            h_start, h_end = hit["start"], hit["end"]
            hit_key = (hit["enzyme"], hit["strand"], h_start)
            c_first = max(0, (h_start - frame_offset) // 3)
            c_last = min(len(codons) - 1, (h_end - 1 - frame_offset) // 3)
            if c_first > c_last:
                continue

            # Score single-codon synonymous substitutions that remove this hit
            # without creating any new target site overlapping the edited codon.
            best_single: tuple[int, float, int, str] | None = None
            for idx in range(c_first, c_last + 1):
                aa = _CODON_TO_AA[codons[idx]]
                alts = [c for c in _GENETIC_CODE[aa] if c != codons[idx]]
                codon_bp_start = frame_offset + idx * 3
                codon_bp_end = codon_bp_start + 3
                for alt in alts:
                    trial_codons = list(codons)
                    trial_codons[idx] = alt
                    trial_dna = prefix + "".join(trial_codons) + suffix
                    new_hits = _scan_sites(trial_dna, target_enzymes)
                    new_hit_keys = {(h["enzyme"], h["strand"], h["start"]) for h in new_hits}
                    if hit_key in new_hit_keys:
                        continue
                    # Reject swaps that introduce a new site touching the edited codon
                    created_local = any(
                        (h["enzyme"], h["strand"], h["start"]) not in old_hit_keys
                        and h["start"] < codon_bp_end
                        and h["end"] > codon_bp_start
                        for h in new_hits
                    )
                    if created_local or len(new_hits) >= len(hits):
                        continue
                    freq = host_table[aa][alt]
                    cand = (len(new_hits), -freq, idx, alt)
                    if best_single is None or cand < best_single:
                        best_single = cand

            if best_single is not None:
                _, _, idx, new_codon = best_single
                old_codon = codons[idx]
                codons[idx] = new_codon
                edits.append(
                    {
                        "site_enzyme": hit["enzyme"],
                        "site_strand": hit["strand"],
                        "site_start": h_start,
                        "codon_index": idx,
                        "position_bp": frame_offset + idx * 3,
                        "amino_acid": _CODON_TO_AA[old_codon],
                        "old_codon": old_codon,
                        "new_codon": new_codon,
                    }
                )
                fixed_one = True
                break

            # Fallback: try 2-codon synonymous pairs spanning the hit
            if c_last - c_first >= 1:
                best_pair: tuple[int, float, int, int, str, str] | None = None
                for i1 in range(c_first, c_last + 1):
                    aa1 = _CODON_TO_AA[codons[i1]]
                    for i2 in range(i1 + 1, c_last + 1):
                        aa2 = _CODON_TO_AA[codons[i2]]
                        for alt1 in _GENETIC_CODE[aa1]:
                            for alt2 in _GENETIC_CODE[aa2]:
                                if alt1 == codons[i1] and alt2 == codons[i2]:
                                    continue
                                trial_codons = list(codons)
                                trial_codons[i1] = alt1
                                trial_codons[i2] = alt2
                                trial_dna = prefix + "".join(trial_codons) + suffix
                                new_hits = _scan_sites(trial_dna, target_enzymes)
                                new_hit_keys = {
                                    (h["enzyme"], h["strand"], h["start"]) for h in new_hits
                                }
                                if hit_key in new_hit_keys or len(new_hits) >= len(hits):
                                    continue
                                freq_sum = host_table[aa1][alt1] + host_table[aa2][alt2]
                                cand = (len(new_hits), -freq_sum, i1, i2, alt1, alt2)
                                if best_pair is None or cand < best_pair:
                                    best_pair = cand
                if best_pair is not None:
                    _, _, i1, i2, a1, a2 = best_pair
                    for idx, alt in ((i1, a1), (i2, a2)):
                        if alt != codons[idx]:
                            edits.append(
                                {
                                    "site_enzyme": hit["enzyme"],
                                    "site_strand": hit["strand"],
                                    "site_start": h_start,
                                    "codon_index": idx,
                                    "position_bp": frame_offset + idx * 3,
                                    "amino_acid": _CODON_TO_AA[codons[idx]],
                                    "old_codon": codons[idx],
                                    "new_codon": alt,
                                }
                            )
                            codons[idx] = alt
                    fixed_one = True
                    break

        if not fixed_one:
            break

    final_dna = prefix + "".join(codons) + suffix
    if _translate_frame(final_dna, frame_offset) != orig_protein:
        raise RuntimeError("Internal translation verification failed during domestication.")
    remaining = _scan_sites(final_dna, target_enzymes)
    return final_dna, edits, remaining


def _pick_anneal_segment(dna: str, from_left: bool, target_tm: float) -> str:
    min_len = min(15, len(dna))
    max_len = min(32, len(dna))
    best_score: tuple[float, int, float] | None = None
    best_seq = ""

    for length in range(min_len, max_len + 1):
        anneal = dna[:length] if from_left else _revcomp(dna[len(dna) - length :])
        tm = _calc_tm(anneal)
        diff = abs(tm - target_tm)
        has_clamp = 0 if anneal[-1] in ("G", "C") else 1
        score = (0.0 if diff <= 1.5 else diff, has_clamp, diff)
        if best_score is None or score < best_score:
            best_score = score
            best_seq = anneal
    return best_seq


def run(
    dna_sequence: str,
    method: str = "golden_gate",
    enzyme: str = "BsaI",
    vector_sites: list[str] | None = None,
    left_overhang: str | None = None,
    right_overhang: str | None = None,
    fix_internal_sites: bool = False,
    host: str = "e_coli",
    frame_offset: int = 0,
    target_tm: float = 60.0,
    gibson_overlap_bp: int = 24,
) -> dict:
    """Check cloning compatibility, scan internal restriction sites, and design adapters."""
    if not isinstance(dna_sequence, str):
        raise ValueError("dna_sequence must be a string.")
    dna = "".join(dna_sequence.split()).upper().replace("U", "T")
    if len(dna) < 15:
        raise ValueError("dna_sequence must be at least 15 bp long.")
    invalid = sorted(set(dna) - {"A", "C", "G", "T"})
    if invalid:
        raise ValueError(f"dna_sequence contains non-DNA characters: {''.join(invalid)}.")

    if not isinstance(method, str) or method.strip().lower() not in _METHOD_ALIASES:
        raise ValueError("method must be 'golden_gate' or 'gibson'.")
    canonical_method = _METHOD_ALIASES[method.strip().lower()]

    if not isinstance(host, str) or host not in _HOST_TABLES:
        raise ValueError(f"host must be one of: {', '.join(sorted(_HOST_TABLES))}.")
    if type(fix_internal_sites) is not bool:
        raise ValueError("fix_internal_sites must be a boolean.")
    if type(frame_offset) is not int or frame_offset not in (0, 1, 2):
        raise ValueError("frame_offset must be 0, 1, or 2.")
    if type(target_tm) not in (int, float) or not math.isfinite(float(target_tm)) or target_tm <= 0:
        raise ValueError("target_tm must be a finite positive number.")
    if type(gibson_overlap_bp) is not int or gibson_overlap_bp < 20:
        raise ValueError("gibson_overlap_bp must be an integer >= 20.")

    canonical_enzyme: str | None = None
    if canonical_method == "golden_gate":
        if not isinstance(enzyme, str) or enzyme.strip().lower() not in _TYPE_IIS_CANONICAL:
            raise ValueError(
                f"Unsupported Golden Gate enzyme {enzyme!r}. "
                f"Supported: {', '.join(_TYPE_IIS_ENZYMES)}."
            )
        canonical_enzyme = _TYPE_IIS_CANONICAL[enzyme.strip().lower()]

    extra_enzymes = _resolve_enzyme_list(vector_sites)

    # Full scan includes common MCS + Type IIS enzymes plus any user motifs
    scan_map: dict[str, str] = dict(_COMMON_ENZYMES)
    for name, motif in extra_enzymes:
        scan_map.setdefault(name, motif)
    all_scan_enzymes = sorted(scan_map.items(), key=lambda x: x[0])

    # Conflicting enzymes are the ones that break the requested cloning strategy
    conflicting_enzymes: list[tuple[str, str]] = []
    if canonical_enzyme is not None:
        conflicting_enzymes.append((canonical_enzyme, _COMMON_ENZYMES[canonical_enzyme]))
    for item in extra_enzymes:
        if item not in conflicting_enzymes:
            conflicting_enzymes.append(item)

    initial_all_sites = _scan_sites(dna, all_scan_enzymes)
    initial_conflicting_sites = _scan_sites(dna, conflicting_enzymes)

    working_dna = dna
    domestication_edits: list[dict] = []
    remaining_conflicting_sites = initial_conflicting_sites

    original_protein = _translate_frame(dna, frame_offset)

    if fix_internal_sites and conflicting_enzymes:
        working_dna, domestication_edits, remaining_conflicting_sites = _domesticate_sequence(
            dna,
            conflicting_enzymes,
            frame_offset=frame_offset,
            host_table=_HOST_TABLES[host],
        )

    final_protein = _translate_frame(working_dna, frame_offset)
    translation_verified = original_protein == final_protein
    if not translation_verified:
        raise RuntimeError("Translation changed unexpectedly during domestication.")

    warnings: list[str] = []
    if remaining_conflicting_sites:
        names = sorted({hit["enzyme"] for hit in remaining_conflicting_sites})
        warnings.append(
            f"Conflicting internal restriction site(s) present ({', '.join(names)})."
        )

    fwd_anneal = _pick_anneal_segment(working_dna, from_left=True, target_tm=float(target_tm))
    rev_anneal = _pick_anneal_segment(working_dna, from_left=False, target_tm=float(target_tm))

    if canonical_method == "golden_gate":
        assert canonical_enzyme is not None
        spec = _TYPE_IIS_ENZYMES[canonical_enzyme]
        oh_len = spec["overhang_len"]
        default_left = "AATG" if oh_len == 4 else "ATG"
        default_right = "GCTT" if oh_len == 4 else "AGC"

        left_oh = default_left if left_overhang is None else "".join(left_overhang.split()).upper()
        right_oh = default_right if right_overhang is None else "".join(right_overhang.split()).upper()

        for label, oh in (("left_overhang", left_oh), ("right_overhang", right_oh)):
            if len(oh) != oh_len or not set(oh) <= {"A", "C", "G", "T"}:
                raise ValueError(
                    f"{label} must be a {oh_len}-bp DNA sequence for {canonical_enzyme}, got {oh!r}."
                )

        if left_oh == right_oh or left_oh == _revcomp(right_oh):
            warnings.append(
                f"left_overhang ({left_oh}) and right_overhang ({right_oh}) are identical or "
                "complementary, which risks vector self-ligation or inverted insert orientation."
            )
        if left_oh == _revcomp(left_oh):
            warnings.append(f"left_overhang ({left_oh}) is palindromic.")
        if right_oh == _revcomp(right_oh):
            warnings.append(f"right_overhang ({right_oh}) is palindromic.")

        cap = spec["cap"]
        motif = spec["motif"]
        spacer = spec["spacer"]
        fwd_tail = cap + motif + spacer + left_oh
        rev_tail = cap + motif + spacer + _revcomp(right_oh)

        fwd_primer = fwd_tail + fwd_anneal
        rev_primer = rev_tail + rev_anneal

        # Check if junction between overhang and insert creates a hidden site
        junction_left = left_oh + working_dna[: len(motif)]
        junction_right = working_dna[-len(motif) :] + right_oh
        if _contains_any_motif(junction_left, [motif]) or _contains_any_motif(
            junction_right, [motif]
        ):
            warnings.append(
                f"Junction with flanking overhang introduces an extra {canonical_enzyme} site."
            )

        overhang_details = {
            "left_overhang": left_oh,
            "right_overhang": right_oh,
            "overhang_length": oh_len,
            "forward_tail": fwd_tail,
            "reverse_tail": rev_tail,
        }
    else:
        left_arm = (
            _DEFAULT_LEFT_HOMOLOGY[:gibson_overlap_bp]
            if left_overhang is None
            else "".join(left_overhang.split()).upper()
        )
        right_arm = (
            _DEFAULT_RIGHT_HOMOLOGY[:gibson_overlap_bp]
            if right_overhang is None
            else "".join(right_overhang.split()).upper()
        )
        for label, arm in (("left_overhang", left_arm), ("right_overhang", right_arm)):
            if not arm or not set(arm) <= {"A", "C", "G", "T"}:
                raise ValueError(f"{label} must be a non-empty DNA sequence.")

        left_tm = _calc_tm(left_arm)
        right_tm = _calc_tm(right_arm)
        if len(left_arm) < 20 or len(right_arm) < 20:
            warnings.append(
                "Gibson homology overlap < 20 bp detected; >= 20 bp is recommended for efficient assembly."
            )
        if left_tm < 48.0 or right_tm < 48.0:
            warnings.append(
                f"Gibson homology overlap Tm is below 48 C (left={left_tm:.1f} C, right={right_tm:.1f} C)."
            )
        if left_overhang is None or right_overhang is None:
            warnings.append(
                "Using default placeholder vector homology arms; supply left_overhang/right_overhang from your linearized vector."
            )

        fwd_tail = left_arm
        rev_tail = _revcomp(right_arm)
        fwd_primer = fwd_tail + fwd_anneal
        rev_primer = rev_tail + rev_anneal

        overhang_details = {
            "left_homology": left_arm,
            "right_homology": right_arm,
            "left_overlap_length": len(left_arm),
            "right_overlap_length": len(right_arm),
            "left_overlap_tm": round(left_tm, 2),
            "right_overlap_tm": round(right_tm, 2),
            "meets_gibson_criteria": (
                len(left_arm) >= 20 and len(right_arm) >= 20 and left_tm >= 48.0 and right_tm >= 48.0
            ),
            "forward_tail": fwd_tail,
            "reverse_tail": rev_tail,
        }

    primers = {
        "forward": {
            "sequence": fwd_primer,
            "tail": fwd_tail,
            "annealing_sequence": fwd_anneal,
            "length": len(fwd_primer),
            "annealing_length": len(fwd_anneal),
            "annealing_tm": round(_calc_tm(fwd_anneal), 2),
            "full_tm": round(_calc_tm(fwd_primer), 2),
            "gc_percent": round(_gc_percent(fwd_primer), 2),
        },
        "reverse": {
            "sequence": rev_primer,
            "tail": rev_tail,
            "annealing_sequence": rev_anneal,
            "length": len(rev_primer),
            "annealing_length": len(rev_anneal),
            "annealing_tm": round(_calc_tm(rev_anneal), 2),
            "full_tm": round(_calc_tm(rev_primer), 2),
            "gc_percent": round(_gc_percent(rev_primer), 2),
        },
    }

    return {
        "operation": "cloning_assembly_check",
        "method": canonical_method,
        "enzyme": canonical_enzyme,
        "host": host,
        "frame_offset": frame_offset,
        "dna_length": len(working_dna),
        "input_sequence": dna,
        "domesticated_sequence": working_dna,
        "was_domesticated": len(domestication_edits) > 0,
        "domestication_edits": domestication_edits,
        "translation_verified": translation_verified,
        "protein_sequence": final_protein,
        "internal_sites_found": initial_all_sites,
        "conflicting_sites_found": initial_conflicting_sites,
        "remaining_conflicting_sites": remaining_conflicting_sites,
        "assembly_compatible": len(remaining_conflicting_sites) == 0,
        "overhangs": overhang_details,
        "primers": primers,
        "warnings": warnings,
    }


def call(
    dna_sequence: str,
    method: str = "golden_gate",
    enzyme: str = "BsaI",
    vector_sites: list[str] | None = None,
    left_overhang: str | None = None,
    right_overhang: str | None = None,
    fix_internal_sites: bool = False,
    host: str = "e_coli",
    frame_offset: int = 0,
    target_tm: float = 60.0,
    gibson_overlap_bp: int = 24,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "cloning_assembly_check",
            "result": run(
                dna_sequence=dna_sequence,
                method=method,
                enzyme=enzyme,
                vector_sites=vector_sites,
                left_overhang=left_overhang,
                right_overhang=right_overhang,
                fix_internal_sites=fix_internal_sites,
                host=host,
                frame_offset=frame_offset,
                target_tm=target_tm,
                gibson_overlap_bp=gibson_overlap_bp,
            ),
        }
    except (ValueError, TypeError, RuntimeError) as exc:
        return {"ok": False, "tool": "cloning_assembly_check", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "cloning_assembly_check", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
