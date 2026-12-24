"""Regression scores from the Biotite 2.0.0 global alignment routine."""

from api import call, run
from example import request


def check(output):
    assert output == {"score": 37, "rows": ["ACDEFGHIK", "ACDE-GHIK"]}


def test_real():
    from biotite.sequence import ProteinSequence
    from biotite.sequence.align import SubstitutionMatrix, align_optimal

    output = run(**request)
    check(output)
    reference = align_optimal(
        ProteinSequence(request["first"]),
        ProteinSequence(request["second"]),
        SubstitutionMatrix.std_protein_matrix(),
        gap_penalty=(-10, -1),
    )[0]
    assert output["score"] == reference.score
    assert output["rows"] == reference.get_gapped_sequences()
    for matrix, score in (("BLOSUM45", 47), ("BLOSUM80", 64), ("PAM250", 33)):
        assert run(**request, matrix=matrix)["score"] == score
    # Two terminal single-residue gaps each contribute the opening penalty.
    assert run("ACDE", "CD")["score"] == -5
    assert run("ACDE", "CD", terminal_penalty=False)["score"] == 15
    assert run(**request, gap_open=-5)["score"] == 42
    assert run("ACDEFGHIK", "ACGHIK", gap_extend=-2)["score"] == 22
    assert call(request)["result"] == output
    for options in (
        {"gap_open": -1.0},
        {"terminal_penalty": 1},
        {"first": "AC\n"},
        {"matrix": "NUC"},
        {"unknown": 1},
    ):
        assert not call({**request, **options})["ok"]


if __name__ == "__main__":
    test_real()
