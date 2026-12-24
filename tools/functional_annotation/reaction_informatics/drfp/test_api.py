"""Compare each exposed option against the installed DRFP implementation."""

from api import call, run
from example import request


def check(output):
    from drfp import DrfpEncoder

    bits = output["fingerprint"]
    assert len(bits) == 2048 and set(bits) == {0, 1}
    assert bits == DrfpEncoder.encode([request["reaction"]])[0].astype(int).tolist()


def test_real():
    from drfp import DrfpEncoder

    check(run(**request))
    simple = request["reaction"]
    cyclic = "c1ccccc1>>C1CCCCC1"
    for reaction, baseline, changes in (
        (simple, {}, {"bits": 512}),
        (simple, {}, {"radius": 1}),
        (cyclic, {}, {"min_radius": 1}),
        (cyclic, {"radius": 1}, {"rings": False}),
        (simple, {}, {"root_central_atom": False}),
        (simple, {}, {"include_hydrogens": True}),
    ):
        options = {**baseline, **changes}
        vector = run(reaction, **options)["fingerprint"]
        assert vector != run(reaction, **baseline)["fingerprint"]
        width = options.pop("bits", 2048)
        official = DrfpEncoder.encode([reaction], n_folded_length=width, **options)[0]
        assert vector == official.astype(int).tolist()
    assert not any(run("O>>O", bits=64)["fingerprint"])
    assert len(run("C>>O", bits=8192, radius=0)["fingerprint"]) == 8192
    for bad in ("", ">>C", "C>C>C", "C>>>O", "C..O>>C", "C>>C\x00", "C>>C tag", "C>>("):
        assert not call(bad)["ok"]
    for options in (
        {"bits": 63}, {"bits": True}, {"radius": 9}, {"radius": 0, "min_radius": 1},
        {"min_radius": 2}, {"rings": 1}, {"root_central_atom": None}, {"unknown": True},
    ):
        assert not call(simple, **options)["ok"]


if __name__ == "__main__":
    test_real()
