"""The review archive has 3,552 matching rows but only 1,800 reaction IDs."""

import gzip
from pathlib import Path
from tempfile import TemporaryDirectory

from api import _count, call, run
from example import request


def check(output):
    assert output == {"reaction_count": 1800, "source": "EnzymeMap v2 / BRENDA 2023"}


def test_real():
    check(run(**request))
    check(call(request)["result"])
    assert not call(**dict(request, unknown=True))["ok"]
    assert run("99.99.99.99")["reaction_count"] == 0
    for bad in ("1.1.1", "1.1.1.1\n", "", None):
        assert not call(bad)["ok"]
    with TemporaryDirectory() as tmp:
        archive = Path(tmp) / "table.gz"
        for body in ("", "ec_num,ec_num\n", "ec_num,rxn_idx\n1.1.1.1,\n", "ec_num,rxn_idx\n1.1.1.1\n"):
            archive.write_bytes(gzip.compress(body.encode()))
            try:
                _count(archive, request["ec"])
            except ValueError:
                pass
            else:
                raise AssertionError("A malformed EnzymeMap CSV was accepted.")


if __name__ == "__main__":
    test_real()
