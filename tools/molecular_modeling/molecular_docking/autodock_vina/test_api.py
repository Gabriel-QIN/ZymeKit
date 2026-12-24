import math
from pathlib import Path

from api import call, run
from example import request


def check(output):
    assert output["operation"] == "dock"
    assert output["pose_count"] >= 1
    assert math.isfinite(output["best_affinity_kcal_mol"])
    assert output["output_pdbqt"] and "MODEL" in output["output_pdbqt"]


def test_real():
    check(run(**request))
    scored = run(
        operation="score_only",
        receptor_pdbqt=request["receptor_pdbqt"],
        ligand_pdbqt=request["ligand_pdbqt"],
        center=request["center"],
        size=request["size"],
    )
    assert scored["operation"] == "score_only"
    assert math.isfinite(scored["best_affinity_kcal_mol"])
    multi = (Path(__file__).resolve().parent / "examples" / "ethanol.pdbqt").read_text(encoding="ascii")
    split = run(operation="split_pdbqt", pdbqt=multi, include_text=False)
    assert split["operation"] == "split_pdbqt" and split["model_count"] >= 1
    assert not call(operation="unknown")["ok"]
    assert not call(operation="dock")["ok"]


if __name__ == "__main__":
    test_real()
