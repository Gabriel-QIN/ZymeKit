"""Verify core shared I/O and sequence utilities in utils.py."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import utils


def test_fasta_roundtrip(tmp_path: Path) -> None:
    records = [("seq1", "MKTAYIAKQRQISFVKSHFSRQLEERLGLIEVQ"), ("seq2", "ACDEFGHIKLMNPQRSTVWY")]
    out = tmp_path / "sample.fasta"
    utils.write_fasta(records, out)
    loaded = utils.read_fasta(out)
    assert loaded == records


def test_pairwise_sequence_identity_exact() -> None:
    res = utils.pairwise_sequence_identity("ACDE", "ACDE")
    assert res["identity"] == 1.0


def _revcomp(dna: str) -> str:
    return dna.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def _translate(dna: str) -> str:
    table = {
        "GCT": "A", "GCC": "A", "GCA": "A", "GCG": "A",
        "CGT": "R", "CGC": "R", "CGA": "R", "CGG": "R", "AGA": "R", "AGG": "R",
        "AAT": "N", "AAC": "N", "GAT": "D", "GAC": "D", "TGT": "C", "TGC": "C",
        "CAA": "Q", "CAG": "Q", "GAA": "E", "GAG": "E",
        "GGT": "G", "GGC": "G", "GGA": "G", "GGG": "G", "CAT": "H", "CAC": "H",
        "ATT": "I", "ATC": "I", "ATA": "I",
        "TTA": "L", "TTG": "L", "CTT": "L", "CTC": "L", "CTA": "L", "CTG": "L",
        "AAA": "K", "AAG": "K", "ATG": "M", "TTT": "F", "TTC": "F",
        "CCT": "P", "CCC": "P", "CCA": "P", "CCG": "P",
        "TCT": "S", "TCC": "S", "TCA": "S", "TCG": "S", "AGT": "S", "AGC": "S",
        "ACT": "T", "ACC": "T", "ACA": "T", "ACG": "T", "TGG": "W",
        "TAT": "Y", "TAC": "Y", "GTT": "V", "GTC": "V", "GTA": "V", "GTG": "V",
        "TAA": "*", "TAG": "*", "TGA": "*",
    }
    return "".join(table[dna[i : i + 3]] for i in range(0, len(dna), 3))


def test_primer3_mutagenesis_overlap_and_inverse() -> None:
    # 30 codons (90 bp), codon 15 is TCT (Ser)
    cds = (
        "ATGAAAGCAATTTTCGTACTGAAAGGTTGG"
        "CGTACCCTG" + "TCT" + "GACCTGAAACAG"
        "GTTCGTACCGAAGCTGCTGGTTTCGGTCTG"
        "CTGAACGGTACCAAATAA"
    )
    assert len(cds) % 3 == 0
    wt_prot = _translate(cds)
    assert wt_prot[13] == "S"  # 1-based position 14

    res_overlap = utils.primer3_mutagenesis(
        sequence=cds,
        mutations=["S14A"],
        mode="overlap",
        target_tm=60.0,
        min_flank=12,
        max_flank=24,
        host="e_coli",
    )
    assert res_overlap["operation"] == "primer3_mutagenesis"
    assert res_overlap["mode"] == "overlap"
    assert res_overlap["mutation_verified"] is True
    assert res_overlap["mutated_protein"][13] == "A"
    assert res_overlap["mutated_protein"][:13] == wt_prot[:13]
    assert res_overlap["mutated_protein"][14:] == wt_prot[14:]

    mut = res_overlap["mutations"][0]
    assert mut["mut_codon"] == "GCG"  # top E. coli Ala codon
    fwd = mut["forward"]
    rev = mut["reverse"]
    assert rev["sequence"] == _revcomp(fwd["sequence"])
    assert fwd["sequence"] in res_overlap["mutated_sequence"]
    assert 40.0 <= fwd["annealing_tm"] <= 75.0
    assert fwd["tm"] > fwd["annealing_tm"]
    assert 0.0 <= fwd["gc_percent"] <= 100.0
    assert isinstance(fwd["gc_clamp_3p"], bool)
    assert fwd["hairpin_risk"] in ("low", "moderate", "high")

    # Inverse / back-to-back Q5 mode
    res_inv = utils.primer3_mutagenesis(
        sequence=cds,
        mutations="S14A",
        mode="inverse",
        target_tm=60.0,
        min_flank=12,
        max_flank=24,
    )
    mut_inv = res_inv["mutations"][0]
    c_start, c_end = mut_inv["codon_start"], mut_inv["codon_end"]
    assert mut_inv["forward"]["sequence"].startswith("GCG")
    assert res_inv["mutated_sequence"][c_start : c_start + len(mut_inv["forward"]["sequence"])] == mut_inv["forward"]["sequence"]
    assert _revcomp(res_inv["mutated_sequence"][c_start - len(mut_inv["reverse"]["sequence"]) : c_start]) == mut_inv["reverse"]["sequence"]
    assert c_end - c_start == 3


def test_primer3_mutagenesis_hairpin_warning_and_validation() -> None:
    # Include a strong palindromic hairpin near codon 15
    cds = (
        "ATGAAAGCAATTTTCGTACTGAAAGCTGCA"
        "GGATCCGGATCC" + "AGC" + "GGATCCGGATCC"
        "GTTCGTACCGAAGCTGCTGGTTTCGGTTAA"
    )
    res = utils.primer3_mutagenesis(cds, ["S15A"], mode="overlap", min_flank=12, max_flank=18)
    fwd = res["mutations"][0]["forward"]
    assert fwd["hairpin_stem_length"] >= 6
    assert fwd["hairpin_risk"] == "high"
    assert any("hairpin" in w.lower() for w in fwd["warnings"])

    try:
        utils.primer3_mutagenesis(cds, ["M15A"])
        raise AssertionError("Expected ValueError on WT AA mismatch.")
    except ValueError as exc:
        assert "expects WT amino acid" in str(exc)


def test_cloning_assembly_check_golden_gate_and_domestication() -> None:
    # Frame-aligned CDS containing BsaI (+) "GGTCTC", BsaI (-) "GAGACC", and EcoRI "GAATTC"
    # Codons: ATG | AAG | GGT | CTC | GAA | TTC | GAG | ACC | GGT | TAA
    # Note: GGT CTC = BsaI (+); GAA TTC = EcoRI; GAG ACC = BsaI (-)
    cds = "ATGAAGGGTCTCGAATTCGAGACCGGTTAA"
    orig_prot = _translate(cds)

    check_only = utils.cloning_assembly_check(
        dna_sequence=cds,
        method="golden_gate",
        enzyme="BsaI",
        vector_sites=["EcoRI"],
        left_overhang="AATG",
        right_overhang="GCTT",
        fix_internal_sites=False,
    )
    assert check_only["assembly_compatible"] is False
    assert len(check_only["conflicting_sites_found"]) == 3
    strands = {(h["enzyme"], h["strand"]) for h in check_only["conflicting_sites_found"]}
    assert ("BsaI", "+") in strands
    assert ("BsaI", "-") in strands
    assert ("EcoRI", "+/-") in strands

    dom = utils.cloning_assembly_check(
        dna_sequence=cds,
        method="golden_gate",
        enzyme="BsaI",
        vector_sites=["EcoRI"],
        left_overhang="AATG",
        right_overhang="GCTT",
        fix_internal_sites=True,
        host="e_coli",
    )
    assert dom["assembly_compatible"] is True
    assert dom["was_domesticated"] is True
    assert dom["remaining_conflicting_sites"] == []
    assert dom["translation_verified"] is True
    assert _translate(dom["domesticated_sequence"]) == orig_prot
    assert "GGTCTC" not in dom["domesticated_sequence"]
    assert "GAGACC" not in dom["domesticated_sequence"]
    assert "GAATTC" not in dom["domesticated_sequence"]

    fwd_primer = dom["primers"]["forward"]["sequence"]
    rev_primer = dom["primers"]["reverse"]["sequence"]
    assert "GGTCTCA" + "AATG" in fwd_primer
    assert "GGTCTCA" + _revcomp("GCTT") in rev_primer


def test_cloning_assembly_check_gibson() -> None:
    cds = "ATGAAAGCAATTTTCGTACTGAAAGGTTGGCGTACCCTGGAAGTTGGTACCAAATAA"
    left_vec = "AGGAGATATACCATGGCTAGCATG"  # 24 bp, balanced GC
    right_vec = "CTCGAGCACCACCACCACCACCAC"  # 24 bp
    res = utils.cloning_assembly_check(
        dna_sequence=cds,
        method="gibson",
        left_overhang=left_vec,
        right_overhang=right_vec,
    )
    assert res["method"] == "gibson"
    assert res["overhangs"]["left_overlap_length"] == 24
    assert res["overhangs"]["right_overlap_length"] == 24
    assert res["overhangs"]["left_overlap_tm"] >= 48.0
    assert res["overhangs"]["right_overlap_tm"] >= 48.0
    assert res["overhangs"]["meets_gibson_criteria"] is True
    assert res["primers"]["forward"]["sequence"].startswith(left_vec)
    assert res["primers"]["reverse"]["sequence"].startswith(_revcomp(right_vec))

    # Short / low-Tm overlap triggers Gibson criteria failure and warnings
    low_tm = utils.cloning_assembly_check(
        dna_sequence=cds,
        method="gibson",
        left_overhang="ATATATATATATATAT",  # 16 bp AT-only
        right_overhang=right_vec,
    )
    assert low_tm["overhangs"]["meets_gibson_criteria"] is False
    assert any("20 bp" in w for w in low_tm["warnings"])


def test_swiftlib_library_design_optimal_and_presets() -> None:
    res = utils.swiftlib_library_design(
        positions={"160": ["A", "G", "S", "V"], "214": ["F", "W", "Y"]},
        allow_stop=False,
        include_disjoint_sets=True,
    )
    assert res["operation"] == "swiftlib_library_design"
    assert res["total_stop_codons_across_sites"] == 0
    s160, s214 = res["sites"]
    assert s160["position"] == "160"
    assert s160["degeneracy"] == 4
    assert s160["off_target_amino_acids"] == []
    assert set(s160["covered_amino_acids"]) == {"A", "G", "S", "V"}
    assert s160["is_disjoint"] is True

    assert s214["position"] == "214"
    assert s214["degeneracy"] == 3
    assert s214["off_target_amino_acids"] == []
    assert set(s214["covered_amino_acids"]) == {"F", "W", "Y"}
    assert s214["is_disjoint"] is True

    assert res["total_library_size"] == 12
    assert res["screening_95_coverage"] == 36

    # Single-codon mode on AGSV falls back cleanly to a 1-codon IUPAC triplet
    single_agsv = utils.swiftlib_library_design(
        positions={"160": ["A", "G", "S", "V"]},
        max_codons_per_site=1,
        allow_stop=False,
    )
    assert single_agsv["sites"][0]["num_primers"] == 1
    assert set(["A", "G", "S", "V"]) <= set(single_agsv["sites"][0]["covered_amino_acids"])
    assert single_agsv["sites"][0]["stop_codons_included"] == 0

    # Presets: NDT (12 AAs, 1 codon NDC/NDT) and 20AA (all 20 AAs, deg 20, 0 stops)
    presets_res = utils.swiftlib_library_design(
        positions=[
            {"position": "10", "amino_acids": "NDT"},
            {"position": "20", "amino_acids": "20AA"},
        ],
        allow_stop=False,
    )
    assert presets_res["sites"][0]["num_primers"] == 1
    assert presets_res["sites"][0]["iupac_codons"][0] in {"NDC", "NDT"}
    assert presets_res["sites"][0]["degeneracy"] == 12
    assert presets_res["sites"][0]["off_target_amino_acids"] == []
    assert presets_res["sites"][1]["degeneracy"] == 20
    assert len(presets_res["sites"][1]["covered_amino_acids"]) == 20
    assert presets_res["total_stop_codons_across_sites"] == 0
    assert presets_res["total_library_size"] == 240
    assert presets_res["screening_95_coverage"] == 720
