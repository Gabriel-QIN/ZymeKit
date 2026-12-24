"""Native PLIP XML checks for the public ubiquitin example."""

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["version"] == "3.0.1" and output["model"] == "1"
    assert output["binding_sites"] == output["interaction_count"] == 0


def test_real() -> None:
    check(run(**request))
    rows = [line for line in request["pdb"].splitlines() if line.startswith("ATOM  ")]
    fragment = "\n".join(rows[:40])
    pair = (
        f"MODEL        1\n{fragment}\nENDMDL\nMODEL        2\n{fragment}\nENDMDL\nEND\n"
    )
    second = run(pair, model=2, max_threads=2)
    assert second["model"] == "2"
    assert second["binding_sites"] == second["interaction_count"] == 0
    for changes in (
        {"model": 2},
        {"model": False},
        {"unknown": True},
        {"timeout": 0},
        {"max_threads": True},
        {"pdb": "ATOM  BAD"},
        {"pdb": pair.replace("ENDMDL", "", 1)},
        {"pdb": rows[0][:30] + "     nan" + rows[0][38:]},
    ):
        assert not call(**(request | changes))["ok"]


if __name__ == "__main__":
    test_real()
