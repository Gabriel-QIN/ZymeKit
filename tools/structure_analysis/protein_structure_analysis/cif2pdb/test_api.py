import hashlib
import io

from api import call, run
from Bio.PDB import MMCIFParser, PDBParser
from example import examples, request


def check(output):
    assert output["chain_map"] == {"A": "A"}
    assert output["atoms"] == 683 and output["models"] == 1
    assert hashlib.sha256(request["cif"].encode()).hexdigest() == output["input_sha256"]
    assert hashlib.sha256(output["pdb"].encode()).hexdigest() == output["output_sha256"]
    original = MMCIFParser(QUIET=True).get_structure(
        "1UBI", io.StringIO(request["cif"])
    )
    parsed = PDBParser(QUIET=True).get_structure("1UBI", io.StringIO(output["pdb"]))
    for source, converted in zip(original.get_atoms(), parsed.get_atoms(), strict=True):
        assert source.full_id == converted.full_id
        assert all(abs(a - b) <= 0.0005 for a, b in zip(source.coord, converted.coord))


def test_real():
    check(run(**request))
    # A missing author residue number used to silently drop one site from 1UBI.
    missing_id = request["cif"].replace("14.7 ? 1 A 1 N MET", "14.7 ? . A 1 N MET", 1)
    assert not call(missing_id)["ok"]

    # Preserve an existing one-character ID when shortening the other chain.
    waters = (examples / "two_waters.cif").read_text(encoding="ascii")
    result = run(waters)
    assert result["chain_map"] == {"AA": "B", "A": "A"}
    parsed = PDBParser(QUIET=True).get_structure("water", io.StringIO(result["pdb"]))
    assert [c.id for c in parsed.get_chains()] == ["B", "A"]
    assert [float(a.coord[0]) for a in parsed.get_atoms()] == [0.0, 2.0]
    assert run(waters.replace(" AA ", " C "))["chain_map"] == {"A": "A", "C": "C"}
    assert not call("data_empty\n")["ok"]
    assert not call(waters.replace("2.000", "12000.000"))["ok"]


if __name__ == "__main__":
    test_real()
