"""Smoke and domain tests for the standalone NetNGlyc toolkit."""

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["mode"] == "structure"
    assert output["sequence_length"] == 403
    assert output["total_sequons"] >= 1
    nes = output["sites"][0]
    assert nes["position"] == 348 and nes["sequon"] == "NES"
    assert nes["rsa_asn"] is not None
    assert nes["min_dist_to_active_site_a"] is not None


def test_netnglyc() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "netnglyc"
    check(resp["result"])

    # Sequence-only check: N-X-T > N-X-S > N-X-S-P (proline penalty) > N-X-C
    seq_out = run(
        sequence="AAAAAAAAAANATAAAAAAANASAAAAAAANASPPAAAAANACAAAAAA",
        include_nxc=True,
    )
    by_seq = {s["sequon"]: s for s in seq_out["sites"]}
    assert by_seq["NAT"]["potential"] > by_seq["NAS"]["potential"]
    assert by_seq["NAS"]["proline_plus3"] is True and by_seq["NAS"]["predicted_glycosylated"] is False
    assert by_seq["NAC"]["sequon_type"] == "N-X-C"

    # High pocket-risk flagging when active_site_radius covers N348 (~15-18 A)
    high_out = run(
        pdb_path="examples/1AMY.pdb",
        chain="A",
        active_site_residues=[179, 204, 289],
        active_site_radius=20.0,
    )
    if high_out["sites"][0]["surface_exposed"] and high_out["sites"][0]["predicted_glycosylated"]:
        assert high_out["high_risk_count"] >= 1
        assert high_out["sites"][0]["eukaryotic_expression_risk"] == "HIGH"
        assert high_out["sites"][0]["suggested_knockout_mutations"]

    for bad in (
        {},
        {"pdb_path": "examples/missing.pdb"},
        {"pdb_path": "examples/1AMY.pdb", "pdb": "ATOM"},
        {"sequence": "NA"},
        {"sequence": "ACDEFGHIK", "score_threshold": 1.5},
        {"pdb_path": "examples/1AMY.pdb", "active_site_residues": [99999]},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "netnglyc" and "result" not in err


if __name__ == "__main__":
    test_netnglyc()
    print("netnglyc tests passed")
