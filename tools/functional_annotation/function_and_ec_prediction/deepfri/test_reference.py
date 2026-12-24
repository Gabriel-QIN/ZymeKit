"""Compare fixed PyTorch regressions with DeepFRI's official TensorFlow Predictor."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from api import export_reference, predict_reference

LABELS = {
    "cc": ("cellular_component", 555),
    "bp": ("biological_process", 3442),
    "mf": ("molecular_function", 942),
    "ec": ("enzyme_commission", 1376),
}


def compare_reference(
    data_dir: Path, device: str = "cpu", variant: str = "sequence", ontology: str = "cc"
) -> dict:
    """Compare all labels before filtering and the terms after filtering."""
    import tensorflow as tf
    from Bio import SeqIO
    from deepfrier.Predictor import Predictor

    fixtures = Path(__file__).resolve().parent / "examples"
    graph = variant == "structure"
    label_name, count = LABELS[ontology]
    options = {"device": device, "variant": variant, "ontology": ontology}
    if graph:
        checkpoint = (
            f"DeepFRI-MERGED_GraphConv_gcd_512-512-512_fcd_1024_ca_10.0_{ontology}"
        )
        sample_id, value = "1UBI-A", str(fixtures / "1ubi_a.pdb")
    else:
        record = SeqIO.read(fixtures / "1s3p_a.fasta", "fasta")
        checkpoint = f"DeepCNN-MERGED_{label_name}"
        sample_id, value = record.id, str(record.seq)
    with tf.device("/CPU:0"):
        reference = Predictor(str(data_dir / checkpoint), gcn=graph)
        reference.predict(value, chain=sample_id)
    expected = {
        str(label): (str(name), float(score))
        for label, name, score in zip(
            reference.goterms, reference.gonames, reference.Y_hat[0], strict=True
        )
    }

    full = predict_reference(data_dir, min_score=0, **options)
    assert full["framework"] == "pytorch"
    assert full["score_dtype"] == ("float64" if graph else "float32")
    if device != "auto":
        assert full["device"] == ("cuda:0" if device == "cuda" else device)
    assert full["operation"] == f"predict_reference_{ontology}"
    assert full["ontology"] == ontology and full["model"] == checkpoint
    assert full["inference_executed"] is True and full["reference"] == sample_id
    assert len(expected) == full["labels_evaluated"] == len(full["terms"]) == count
    assert {item["id"] for item in full["terms"]} == set(expected)
    differences = []
    for item in full["terms"]:
        name, expected_score = expected[item["id"]]
        assert item["name"] == name
        differences.append(abs(item["score"] - expected_score))
    assert max(differences) <= 1e-6, max(differences)
    with TemporaryDirectory() as tmp:
        converted = export_reference(
            data_dir, Path(tmp) / "reference.pt", variant, ontology
        )
        reloaded = predict_reference(converted, min_score=0, **options)
        assert reloaded == full
        try:
            export_reference(data_dir, converted, variant, ontology)
        except FileExistsError:
            pass
        else:
            raise AssertionError("An existing checkpoint was overwritten")

        other = "mf" if ontology == "cc" else "cc"
        try:
            predict_reference(converted, variant=variant, ontology=other)
        except ValueError as exc:
            assert "label order" in str(exc)
        else:
            raise AssertionError("Accepted a checkpoint for another label set")

    reported = predict_reference(data_dir, **options)
    selected = sorted(reference.prot2goterms[sample_id], key=lambda x: -x[2])
    assert [item["id"] for item in reported["terms"]] == [x[0] for x in selected]
    assert predict_reference(data_dir, min_score=1, **options)["terms"] == []
    tf.keras.backend.clear_session()
    return {
        "reference": sample_id,
        "model": full["model"],
        "ontology": ontology,
        "framework": full["framework"],
        "device": full["device"],
        "weights_sha256": full["weights_sha256"],
        "input_sha256": full["input_sha256"],
        "scores_compared": len(differences),
        "torch_state_sha256": full["torch_state_sha256"],
        "pt_reload": "identical",
        "max_absolute_error": max(differences),
        "atol": 1e-6,
        "default_terms": len(selected),
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimization to enable assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--ontology", choices=(*LABELS, "all"), default="cc")
    args = parser.parse_args()
    for ontology in LABELS if args.ontology == "all" else (args.ontology,):
        for variant in ("sequence", "structure"):
            print(
                json.dumps(
                    compare_reference(args.data_dir, args.device, variant, ontology),
                    allow_nan=False,
                ),
                flush=True,
            )
