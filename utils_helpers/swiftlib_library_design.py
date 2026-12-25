"""Standalone SwiftLib-style degenerate codon library designer.

Computes minimum-degeneracy IUPAC degenerate codons (or minimal disjoint
multi-primer codon mixtures when a single IUPAC codon introduces stop or
excessive off-target codons) over all 3,375 IUPAC triplets
[A,C,G,T,R,Y,S,W,K,M,B,D,H,V,N]^3 using exact branch-and-bound / set-cover,
reporting per-site degeneracy, covered/off-target/stop amino acids, total
combinatorial library size, and 95% screening coverage estimate (N95 = 3 * L).
"""

from __future__ import annotations

import json
import math
import re
from itertools import product

_AA_ORDER = "ACDEFGHIKLMNPQRSTVWY"
_AA_INDEX: dict[str, int] = {aa: idx for idx, aa in enumerate(_AA_ORDER)}
_STOP_BIT = 1 << 20

_CODON_TO_AA: dict[str, str] = {
    "GCT": "A", "GCC": "A", "GCA": "A", "GCG": "A",
    "CGT": "R", "CGC": "R", "CGA": "R", "CGG": "R", "AGA": "R", "AGG": "R",
    "AAT": "N", "AAC": "N",
    "GAT": "D", "GAC": "D",
    "TGT": "C", "TGC": "C",
    "CAA": "Q", "CAG": "Q",
    "GAA": "E", "GAG": "E",
    "GGT": "G", "GGC": "G", "GGA": "G", "GGG": "G",
    "CAT": "H", "CAC": "H",
    "ATT": "I", "ATC": "I", "ATA": "I",
    "TTA": "L", "TTG": "L", "CTT": "L", "CTC": "L", "CTA": "L", "CTG": "L",
    "AAA": "K", "AAG": "K",
    "ATG": "M",
    "TTT": "F", "TTC": "F",
    "CCT": "P", "CCC": "P", "CCA": "P", "CCG": "P",
    "TCT": "S", "TCC": "S", "TCA": "S", "TCG": "S", "AGT": "S", "AGC": "S",
    "ACT": "T", "ACC": "T", "ACA": "T", "ACG": "T",
    "TGG": "W",
    "TAT": "Y", "TAC": "Y",
    "GTT": "V", "GTC": "V", "GTA": "V", "GTG": "V",
    "TAA": "*", "TAG": "*", "TGA": "*",
}

_DNA_CODONS = sorted(_CODON_TO_AA.keys())
_DNA_CODON_BIT: dict[str, int] = {c: (1 << idx) for idx, c in enumerate(_DNA_CODONS)}

_IUPAC_BASES: dict[str, tuple[str, ...]] = {
    "A": ("A",),
    "C": ("C",),
    "G": ("G",),
    "T": ("T",),
    "R": ("A", "G"),
    "Y": ("C", "T"),
    "S": ("G", "C"),
    "W": ("A", "T"),
    "K": ("G", "T"),
    "M": ("A", "C"),
    "B": ("C", "G", "T"),
    "D": ("A", "G", "T"),
    "H": ("A", "C", "T"),
    "V": ("A", "C", "G"),
    "N": ("A", "C", "G", "T"),
}

_PRESETS: dict[str, list[str]] = {
    "NNK": list(_AA_ORDER),
    "NNS": list(_AA_ORDER),
    "ALL": list(_AA_ORDER),
    "20AA": list(_AA_ORDER),
    "NDT": ["F", "L", "I", "V", "Y", "H", "N", "D", "C", "R", "S", "G"],
    "DBK": ["A", "C", "G", "I", "L", "M", "R", "S", "T", "V", "W", "F"],
    "VNK": ["A", "D", "E", "G", "H", "I", "K", "L", "M", "N", "P", "Q", "R", "S", "T", "V"],
    "HYDROPHOBIC": ["A", "V", "I", "L", "M", "F", "W", "P"],
    "AROMATIC": ["F", "W", "Y"],
    "POLAR": ["S", "T", "N", "Q", "C", "Y"],
    "CHARGED": ["D", "E", "K", "R", "H"],
}

# Lazy cache of all 3,375 IUPAC degenerate codons:
# tuples of (codon_str, degeneracy, aa_mask, dna_mask, stop_count, dna_codons_tuple)
_CODON_TABLE: list[tuple[str, int, int, int, int, tuple[str, ...]]] | None = None


def _get_codon_table() -> list[tuple[str, int, int, int, int, tuple[str, ...]]]:
    global _CODON_TABLE
    if _CODON_TABLE is not None:
        return _CODON_TABLE

    symbols = list(_IUPAC_BASES.keys())
    table: list[tuple[str, int, int, int, int, tuple[str, ...]]] = []
    for b1, b2, b3 in product(symbols, repeat=3):
        code = b1 + b2 + b3
        dna_list = tuple(
            x + y + z
            for x in _IUPAC_BASES[b1]
            for y in _IUPAC_BASES[b2]
            for z in _IUPAC_BASES[b3]
        )
        aa_mask = 0
        dna_mask = 0
        stop_count = 0
        for dc in dna_list:
            dna_mask |= _DNA_CODON_BIT[dc]
            aa = _CODON_TO_AA[dc]
            if aa == "*":
                aa_mask |= _STOP_BIT
                stop_count += 1
            else:
                aa_mask |= 1 << _AA_INDEX[aa]
        table.append((code, len(dna_list), aa_mask, dna_mask, stop_count, dna_list))

    # Deterministic order: lower degeneracy, fewer stops, alphabetical
    table.sort(key=lambda row: (row[1], row[4], row[0]))
    _CODON_TABLE = table
    return table


def _mask_to_aas(mask: int) -> list[str]:
    aas = [aa for idx, aa in enumerate(_AA_ORDER) if (mask & (1 << idx))]
    if mask & _STOP_BIT:
        aas.append("*")
    return aas


def _parse_aa_spec(spec: list[str] | str) -> list[str]:
    if isinstance(spec, str):
        token = spec.strip().upper()
        if not token:
            raise ValueError("Amino-acid specification must not be empty.")
        if token in _PRESETS:
            return list(_PRESETS[token])
        # Support comma/whitespace separated or compact AA string like "AGSV"
        parts = [p for p in re.split(r"[\s,;]+", token) if p]
        if len(parts) == 1 and len(parts[0]) > 1 and set(parts[0]) <= set(_AA_ORDER):
            raw_aas = list(parts[0])
        else:
            raw_aas = parts
    elif isinstance(spec, (list, tuple, set)):
        raw_aas = []
        for item in spec:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("Amino-acid entries must be non-empty strings.")
            raw_aas.append(item.strip().upper())
    else:
        raise ValueError("Allowed amino acids must be a list of 1-letter codes or a preset string.")

    seen: set[str] = set()
    cleaned: list[str] = []
    for aa in raw_aas:
        if aa not in _AA_INDEX:
            raise ValueError(f"Unsupported amino-acid symbol {aa!r}.")
        if aa not in seen:
            seen.add(aa)
            cleaned.append(aa)
    if not cleaned:
        raise ValueError("At least one target amino acid must be specified.")
    return cleaned


def _normalize_positions(
    positions: dict[str, list[str] | str] | list[dict],
) -> list[tuple[str, list[str], int | None]]:
    items: list[tuple[str, list[str], int | None]] = []
    seen_pos: set[str] = set()

    if isinstance(positions, dict):
        if not positions:
            raise ValueError("positions must not be empty.")
        for raw_pos, spec in positions.items():
            pos = str(raw_pos).strip()
            if not pos:
                raise ValueError("Position keys must not be empty.")
            if pos in seen_pos:
                raise ValueError(f"Duplicate position {pos!r}.")
            seen_pos.add(pos)
            items.append((pos, _parse_aa_spec(spec), None))
    elif isinstance(positions, list):
        if not positions:
            raise ValueError("positions must not be empty.")
        for idx, entry in enumerate(positions):
            if not isinstance(entry, dict):
                raise ValueError(f"Entry {idx} in positions must be a dict.")
            raw_pos = entry.get("position", entry.get("pos"))
            if raw_pos is None or not str(raw_pos).strip():
                raise ValueError(f"Entry {idx} must include a non-empty 'position'.")
            pos = str(raw_pos).strip()
            if pos in seen_pos:
                raise ValueError(f"Duplicate position {pos!r}.")
            seen_pos.add(pos)

            spec = (
                entry.get("amino_acids")
                or entry.get("aa")
                or entry.get("aas")
                or entry.get("allowed")
                or entry.get("preset")
            )
            if spec is None:
                raise ValueError(f"Entry for position {pos!r} must specify 'amino_acids'.")
            local_max = entry.get("max_codons")
            if local_max is not None and (type(local_max) is not int or local_max < 1):
                raise ValueError(f"max_codons for position {pos!r} must be a positive integer.")
            items.append((pos, _parse_aa_spec(spec), local_max))
    else:
        raise ValueError("positions must be a dict or a list of position dicts.")

    return items


def _solve_site(
    target_aas: list[str],
    max_codons: int | None,
    allow_stop: bool,
    include_disjoint_sets: bool,
) -> tuple[list[tuple], tuple | None]:
    """Find optimal codon mixture (and best single codon) for one residue site."""
    table = _get_codon_table()
    target_mask = 0
    for aa in target_aas:
        target_mask |= 1 << _AA_INDEX[aa]

    # Filter candidates covering at least one target AA and respecting stop constraint
    candidates: list[tuple[str, int, int, int, int, tuple[str, ...]]] = []
    for row in table:
        _, _, aa_mask, _, stop_count, _ = row
        if not allow_stop and stop_count > 0:
            continue
        if (aa_mask & target_mask) == 0:
            continue
        candidates.append(row)

    # Best single IUPAC codon covering all targets
    single_solutions = [
        row for row in candidates if (row[2] & target_mask) == target_mask
    ]
    best_single: tuple | None = None
    if single_solutions:
        best_single = min(
            single_solutions,
            key=lambda r: (
                r[1],  # degeneracy
                (r[2] & ~target_mask & ~_STOP_BIT).bit_count(),  # off-target AAs
                r[4],  # stop codons
                r[0],  # codon string
            ),
        )

    if max_codons == 1:
        if best_single is None:
            raise ValueError(
                f"No {'allowed' if allow_stop else 'stop-free'} single IUPAC codon covers "
                f"{target_aas}. Increase max_codons_per_site or set allow_stop=True."
            )
        return [best_single], best_single

    # Deduplicate candidates sharing identical (target_covered, full_aa_mask)
    # when disjointness is not violated (for exact zero-overlap we keep distinct
    # codons with minimal degeneracy per (aa_mask, dna_mask) — already unique).
    # Order candidates by efficiency: (off_targets, stops, deg / new_targets, deg, code).
    def _solve_exact(require_disjoint: bool, zero_off_target_only: bool) -> list[tuple] | None:
        pool = [
            row
            for row in candidates
            if not zero_off_target_only or ((row[2] & ~target_mask & ~_STOP_BIT) == 0)
        ]
        if not pool:
            return None

        # Deduplicate codons with identical (aa_mask) when exact disjointness isn't
        # distinguishing synonymous redundancy; even with disjointness, keep at most
        # minimal-degeneracy codons per (aa_mask, dna_mask).
        if not require_disjoint:
            by_mask: dict[int, tuple] = {}
            for row in pool:
                m = row[2]
                prev = by_mask.get(m)
                if prev is None or (row[1], row[0]) < (prev[1], prev[0]):
                    by_mask[m] = row
            pool = list(by_mask.values())
        else:
            # For same aa_mask, drop codons whose degeneracy exceeds the minimum
            # degeneracy for that exact aa_mask (Wait: keep minimal-deg per aa_mask
            # unless |T| <= 8 where multiple synonymous variants might aid disjointness).
            if len(target_aas) > 8:
                by_mask_d: dict[int, tuple] = {}
                for row in pool:
                    m = row[2]
                    prev = by_mask_d.get(m)
                    if prev is None or (row[1], row[0]) < (prev[1], prev[0]):
                        by_mask_d[m] = row
                pool = list(by_mask_d.values())

        # Index codons by which target AA bit they cover
        aa_bits = [1 << _AA_INDEX[aa] for aa in target_aas]
        by_bit: dict[int, list[tuple]] = {b: [] for b in aa_bits}
        max_single_cov = 0
        for row in pool:
            t_cov = row[2] & target_mask
            cov_cnt = t_cov.bit_count()
            if cov_cnt > max_single_cov:
                max_single_cov = cov_cnt
            for b in aa_bits:
                if t_cov & b:
                    by_bit[b].append(row)

        for b in aa_bits:
            if not by_bit[b]:
                return None
            by_bit[b].sort(
                key=lambda r: (
                    (r[2] & ~target_mask & ~_STOP_BIT).bit_count(),
                    -(r[2] & target_mask).bit_count() / max(r[1], 1),
                    -(r[2] & target_mask).bit_count(),
                    r[1],
                    r[0],
                )
            )

        best_cost: tuple[int, int, int, int] | None = None
        best_picks: list[tuple] | None = None

        if best_single is not None and (
            not zero_off_target_only or ((best_single[2] & ~target_mask & ~_STOP_BIT) == 0)
        ):
            off = (best_single[2] & ~target_mask & ~_STOP_BIT).bit_count()
            best_cost = (best_single[1], off, best_single[4], 1)
            best_picks = [best_single]
            if best_cost[0] == len(target_aas) and best_cost[1] == 0 and best_cost[2] == 0:
                return best_picks

        k_limit = max_codons if max_codons is not None else len(target_aas)

        # Iterative deepening on primer count k = 1 .. k_limit
        for k_cap in range(1, k_limit + 1):
            if best_cost is not None and k_cap >= best_cost[3] and best_cost[0] == len(target_aas) and best_cost[1] == 0 and best_cost[2] == 0:
                break

            def _search(
                covered_t: int,
                union_aa: int,
                used_dna: int,
                deg_sum: int,
                stop_sum: int,
                picks: list[tuple],
            ) -> None:
                nonlocal best_cost, best_picks

                if covered_t == target_mask:
                    off = (union_aa & ~target_mask & ~_STOP_BIT).bit_count()
                    cost = (deg_sum, off, stop_sum, len(picks))
                    if best_cost is None or cost < best_cost:
                        best_cost = cost
                        best_picks = list(picks)
                    return

                slots_left = k_cap - len(picks)
                if slots_left <= 0:
                    return

                remaining_t = target_mask & ~covered_t
                rem_count = remaining_t.bit_count()
                if rem_count > slots_left * max_single_cov:
                    return

                min_extra_deg = rem_count if require_disjoint else 1
                if best_cost is not None:
                    lb_deg = deg_sum + min_extra_deg
                    if lb_deg > best_cost[0]:
                        return
                    if lb_deg == best_cost[0]:
                        cur_off = (union_aa & ~target_mask & ~_STOP_BIT).bit_count()
                        if (cur_off, stop_sum, k_cap) >= (best_cost[1], best_cost[2], best_cost[3]):
                            return

                # MRV heuristic: branch on uncovered target AA with fewest valid candidates
                chosen_cands: list[tuple] = []
                min_len = 10**9
                for b in aa_bits:
                    if not (remaining_t & b):
                        continue
                    valid = []
                    for r in by_bit[b]:
                        if require_disjoint and (r[3] & used_dna) != 0:
                            continue
                        new_deg = deg_sum + r[1]
                        if best_cost is not None and new_deg > best_cost[0]:
                            continue
                        # If only 1 slot remains, the candidate must finish the whole target
                        if slots_left == 1 and ((covered_t | (r[2] & target_mask)) != target_mask):
                            continue
                        valid.append(r)
                    if not valid:
                        return
                    if len(valid) < min_len:
                        min_len = len(valid)
                        chosen_cands = valid
                        if min_len == 1:
                            break

                for r in chosen_cands:
                    new_deg = deg_sum + r[1]
                    new_union = union_aa | r[2]
                    new_off = (new_union & ~target_mask & ~_STOP_BIT).bit_count()
                    new_stop = stop_sum + r[4]
                    if best_cost is not None:
                        if new_deg > best_cost[0]:
                            continue
                        if new_deg == best_cost[0] and (new_off, new_stop) > (best_cost[1], best_cost[2]):
                            continue
                    picks.append(r)
                    _search(
                        covered_t | (r[2] & target_mask),
                        new_union,
                        used_dna | r[3],
                        new_deg,
                        new_stop,
                        picks,
                    )
                    picks.pop()

            _search(0, 0, 0, 0, 0, [])
            if best_cost is not None and best_cost[0] == len(target_aas) and best_cost[1] == 0 and best_cost[2] == 0:
                break

        return best_picks

    # First search exact zero-off-target cover (always globally optimal on deg when deg == |T|)
    sol = _solve_exact(require_disjoint=include_disjoint_sets, zero_off_target_only=True)
    if sol is None:
        # Allow off-target AAs if needed (e.g. tight max_codons_per_site)
        sol = _solve_exact(require_disjoint=include_disjoint_sets, zero_off_target_only=False)
    elif max_codons is not None and len(target_aas) <= 12:
        # With tight max_codons, check whether allowing off-targets yields lower degeneracy
        alt = _solve_exact(require_disjoint=include_disjoint_sets, zero_off_target_only=False)
        if alt is not None:
            def _score(picks: list[tuple]) -> tuple[int, int, int, int]:
                u = 0
                for p in picks:
                    u |= p[2]
                return (
                    sum(p[1] for p in picks),
                    (u & ~target_mask & ~_STOP_BIT).bit_count(),
                    sum(p[4] for p in picks),
                    len(picks),
                )
            if _score(alt) < _score(sol):
                sol = alt

    if sol is None and include_disjoint_sets:
        sol = _solve_exact(require_disjoint=False, zero_off_target_only=False)

    if sol is None:
        raise ValueError(
            f"Unable to find a valid degenerate codon mixture for {target_aas} "
            f"with max_codons_per_site={max_codons}, allow_stop={allow_stop}."
        )

    sol_sorted = sorted(sol, key=lambda r: (-r[1], r[0]))
    return sol_sorted, best_single


def _format_codon_entry(row: tuple, target_set: set[str]) -> dict:
    code, deg, aa_mask, _, stop_cnt, dna_list = row
    aas = _mask_to_aas(aa_mask)
    off_targets = [aa for aa in aas if aa != "*" and aa not in target_set]
    return {
        "codon": code,
        "degeneracy": deg,
        "amino_acids": [aa for aa in aas if aa != "*"],
        "includes_stop": "*" in aas,
        "stop_codons": stop_cnt,
        "off_target_amino_acids": off_targets,
        "dna_codons": list(dna_list),
    }


def run(
    positions: dict[str, list[str] | str] | list[dict],
    max_codons_per_site: int | None = None,
    allow_stop: bool = False,
    include_disjoint_sets: bool = True,
) -> dict:
    """Design minimal-degeneracy IUPAC degenerate codons or multi-primer mixtures."""
    if max_codons_per_site is not None and (
        type(max_codons_per_site) is not int or max_codons_per_site < 1
    ):
        raise ValueError("max_codons_per_site must be a positive integer or None.")
    if type(allow_stop) is not bool:
        raise ValueError("allow_stop must be a boolean.")
    if type(include_disjoint_sets) is not bool:
        raise ValueError("include_disjoint_sets must be a boolean.")

    normalized = _normalize_positions(positions)

    site_results: list[dict] = []
    total_library_size = 1
    total_aa_combinations = 1
    total_primers_needed = 0
    total_stop_codons = 0

    for pos, target_aas, local_max in normalized:
        effective_max = local_max if local_max is not None else max_codons_per_site
        chosen_rows, best_single_row = _solve_site(
            target_aas,
            max_codons=effective_max,
            allow_stop=allow_stop,
            include_disjoint_sets=include_disjoint_sets,
        )

        target_set = set(target_aas)
        codon_entries = [_format_codon_entry(r, target_set) for r in chosen_rows]

        union_mask = 0
        dna_union_mask = 0
        site_deg = 0
        site_stops = 0
        for r in chosen_rows:
            site_deg += r[1]
            union_mask |= r[2]
            dna_union_mask |= r[3]
            site_stops += r[4]

        is_disjoint = dna_union_mask.bit_count() == site_deg
        all_aas = _mask_to_aas(union_mask)
        covered_aas = [aa for aa in all_aas if aa != "*"]
        off_target_aas = [aa for aa in covered_aas if aa not in target_set]

        total_library_size *= site_deg
        total_aa_combinations *= len(covered_aas)
        total_primers_needed += len(codon_entries)
        total_stop_codons += site_stops

        site_results.append(
            {
                "position": pos,
                "target_amino_acids": target_aas,
                "iupac_codons": [c["codon"] for c in codon_entries],
                "codons": codon_entries,
                "num_primers": len(codon_entries),
                "degeneracy": site_deg,
                "unique_dna_codons": dna_union_mask.bit_count(),
                "is_disjoint": is_disjoint,
                "covered_amino_acids": covered_aas,
                "off_target_amino_acids": off_target_aas,
                "stop_codons_included": site_stops,
                "best_single_codon": (
                    _format_codon_entry(best_single_row, target_set)
                    if best_single_row is not None
                    else None
                ),
            }
        )

    screening_95_coverage = 3 * total_library_size
    screening_95_exact = int(math.ceil(-total_library_size * math.log(0.05)))

    return {
        "operation": "swiftlib_library_design",
        "allow_stop": allow_stop,
        "include_disjoint_sets": include_disjoint_sets,
        "max_codons_per_site": max_codons_per_site,
        "num_sites": len(site_results),
        "sites": site_results,
        "total_primers_needed": total_primers_needed,
        "total_library_size": total_library_size,
        "total_amino_acid_combinations": total_aa_combinations,
        "screening_95_coverage": screening_95_coverage,
        "screening_95_exact": screening_95_exact,
        "total_stop_codons_across_sites": total_stop_codons,
    }


def call(
    positions: dict[str, list[str] | str] | list[dict],
    max_codons_per_site: int | None = None,
    allow_stop: bool = False,
    include_disjoint_sets: bool = True,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "swiftlib_library_design",
            "result": run(
                positions=positions,
                max_codons_per_site=max_codons_per_site,
                allow_stop=allow_stop,
                include_disjoint_sets=include_disjoint_sets,
            ),
        }
    except (ValueError, TypeError) as exc:
        return {"ok": False, "tool": "swiftlib_library_design", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "swiftlib_library_design", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
