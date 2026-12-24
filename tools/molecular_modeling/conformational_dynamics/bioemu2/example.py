"""Read four deposited 2K39 models stored as one mmCIF topology and one XTC."""

import base64
import json
from pathlib import Path

from api import run

examples = Path(__file__).resolve().parent / "examples"
request = {
    "topology_cif": (examples / "topology.cif").read_text(encoding="ascii"),
    "samples_xtc_base64": base64.b64encode(
        (examples / "samples.xtc").read_bytes()
    ).decode("ascii"),
    "stride": 2,
    "length_unit": "angstrom",
}

if __name__ == "__main__":
    result = run(**request)
    assert result["atoms"] == 76
    assert result["frames"] == 4 and result["selected_frames"] == 2
    print(json.dumps(result, indent=2, allow_nan=False))
