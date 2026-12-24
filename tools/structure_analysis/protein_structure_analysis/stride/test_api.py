from api import call, parse_assignments, run
from example import request


def check(output):
    rows = output["assignments"]
    assert rows == [
        line[3:].lstrip()
        for line in output["report"].splitlines()
        if line.startswith("ASG")
    ]
    assert [int(row.split()[3]) for row in rows] == list(range(1, 77))
    assert rows[0].split()[:5] == ["MET", "A", "1", "1", "C"]
    assert rows[-1].split()[:5] == ["GLY", "A", "76", "76", "C"]


def test_real():
    result = run(**request)
    check(result)
    report = result["report"]
    for broken in (
        report.rsplit("ASG", 1)[0],
        report.replace("ASG  MET", "ASG\nMET", 1),
        report.replace("360.00", "NaN", 1),
    ):
        try:
            parse_assignments(broken)
        except (RuntimeError, ValueError):
            continue
        raise AssertionError("Accepted an incomplete STRIDE table")
    # Headerless records previously lost every line break in the native output.
    atoms = [line for line in request["pdb"].splitlines() if line.startswith("ATOM  ")]
    check(run(pdb="\n".join(atoms) + "\nTER\nEND\n"))
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
