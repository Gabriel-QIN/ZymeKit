import json
import subprocess
import sys
import tempfile
from pathlib import Path

from api import call, run
from example import request


def test_merizo_3d_and_sequence_heuristic() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        res = run(**request, output_dir=tmp)
        assert res["tool"] == "merizo_domain_split"
        assert res["core_domain_length_aa"] > 40
        assert ">" in res["core_domain_fasta"]
        assert Path(tmp, "core_domain.fasta").is_file()
        assert res["core_domain_pdb"] and Path(tmp, "core_domain.pdb").is_file()

        # Chimeric xylanase-like sequence with signal peptide + GS linker + CBM tail
        sp = "MKKLLVLSLFLLAALALAQA"
        core = "ASTDYWQNWTDGGGIVNAVNGSGGNYSVNWSNTGNFVVGKGWTTGSPFRTINYNAGVWAPNGNGYLTLYGWTRSPLIEYYVVDSWGTYRPTGTYKGTVKSDGGTYDIYTTTRYNAPSIDGDRTTFTQYWSVRQSKRPTGSNATITFSNHVNAWKSHGMNLGSNWAYQVMATEGYQSSGSSNVTVW"
        linker_cbm = "GGGGSGGGGSGGGGS" + "TGSATVVYNNQWGTTVTVNLGNGNVKW"
        seq_res = call(sequence=sp + core + linker_cbm, sequence_id="smoke_chimera", mode="sequence_heuristic")
        assert seq_res["ok"] is True
        r2 = seq_res["result"]
        assert r2["signal_peptide_detected"] is True
        assert r2["core_domain_length_aa"] < len(sp + core + linker_cbm)


def test_cli() -> None:
    proc = subprocess.run(
        [sys.executable, "api.py", "--file", "examples/request.json"],
        cwd=Path(__file__).resolve().parent,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["ok"] is True


if __name__ == "__main__":
    test_merizo_3d_and_sequence_heuristic()
    test_cli()
    print("[PASS] merizo_domain_split standalone tests")
