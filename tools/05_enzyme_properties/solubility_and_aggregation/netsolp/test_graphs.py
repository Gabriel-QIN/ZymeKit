"""Run the optional native ONNX metadata checks on local files."""

from api import check_graphs


def test_graphs():
    output = check_graphs()
    assert output["inference_executed"] is False
    assert set(output["graphs"]) == {"Solubility", "Usability"}
    for info in output["graphs"].values():
        assert info["inputs"] == 3 and info["outputs"] == 1
        assert info["producer"] == "onnx.quantize" and len(info["sha256"]) == 64


if __name__ == "__main__":
    test_graphs()
