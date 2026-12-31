"""Compare the 1UBI PyTorch result to all three CPU DGL folds of a label set."""

import argparse
import json
import sys
from pathlib import Path

from api import predict_reference


def _official(data_dir: Path, ontology: str) -> dict:
    """Use the official data preparation, graph network and merge on CPU."""
    import joblib
    import torch
    from DPFunc.model_utils import merge_result, test_performance_gnn_inter
    from DPFunc.models import combine_inter_model
    from DPFunc_demo_pipeline.scripts import build_data_demo as demo
    from esm.pretrained import load_model_and_alphabet_local
    from scipy.sparse import csr_matrix

    fixture = Path(__file__).resolve().parent / "examples"
    (row,) = demo.load_manifest(fixture / "manifest.tsv")
    sequence, coords = demo.extract_sequence_and_ca_coords(fixture / row.pdb_file, row.chain_id)
    # The API has already verified every input and checkpoint digest.
    with torch.serialization.safe_globals([argparse.Namespace]):
        model, alphabet = load_model_and_alphabet_local(data_dir / "plm/esm2_t33_650M_UR50D.pt")
    _, _, tokens = alphabet.get_batch_converter()([(row.protein_id, sequence)])
    with torch.no_grad():
        encoded = model.eval()(tokens, repr_layers=[31])["representations"][31]
    graph = demo.build_graph(coords, encoded[0, 1:-1].numpy(), 12.0)
    del model

    domains = demo.read_pkl(data_dir / "data/inter_idx.pkl")
    ids = [domains[term] for term in row.interpro_terms]
    matrix = csr_matrix(([1.0] * len(ids), ids, [0, len(ids)]), shape=(1, len(domains)))
    label_map = joblib.load(data_dir / f"mlb/{ontology}_go.mlb")
    names = dict(enumerate(label_map.classes_))
    # No ground truth annotations are supplied. The upstream loader still
    # requires the manifest's target matrix even with evaluation disabled.
    annotation = label_map.transform([row.go_terms]).astype("float32")
    loader = [(graph, [0], torch.from_numpy(annotation))]
    outputs = []
    for fold in range(3):
        checkpoint = (
            data_dir / "extracted/save_models" / f"DPFunc_model_{ontology}_{fold}of3model.pt"
        )
        weights = torch.load(checkpoint, mmap=True, map_location="cpu", weights_only=True)
        with torch.device("meta"):
            network = combine_inter_model(len(domains), 1280, 1280, 1280, len(names), 4)
        network.load_state_dict(weights["model_state_dict"], strict=True, assign=True)
        with torch.no_grad():
            frame = test_performance_gnn_inter(
                network,
                loader,
                [row.protein_id],
                matrix,
                annotation,
                names,
                {name: i for i, name in names.items()},
                ontology,
                torch.device("cpu"),
                save=False,
                evaluate=False,
            )
        outputs.append(frame)
    return merge_result(outputs).iloc[0]["predictions"]


def compare_reference(data_dir: Path, device: str, ontology: str = "cc") -> dict:
    count = {"cc": 2492, "mf": 6086, "bp": 19674}[ontology]
    actual = predict_reference(data_dir, device, ontology=ontology)
    assert "dgl" not in sys.modules and "tensorflow" not in sys.modules
    assert actual["inference_executed"] is True
    assert actual["operation"] == f"predict_reference_{ontology}"
    assert actual["ontology"] == ontology
    assert actual["reference"] == "1UBI-A" and actual["framework"] == "pytorch"
    assert len(set(actual["checkpoint_sha256"])) == 3
    if device != "auto":
        assert actual["device"] == ("cuda:0" if device == "cuda" else device)
    terms = actual["terms"]
    assert len(terms) == actual["labels_evaluated"] == count
    cutoff = predict_reference(data_dir, device, min_score=0.5, ontology=ontology)
    assert [r["id"] for r in cutoff["terms"]] == [r["id"] for r in terms if r["score"] >= 0.5]
    expected = _official(data_dir, ontology)
    assert len(expected) == count and list(expected) == [x["id"] for x in terms]
    error = max(abs(item["score"] - float(expected[item["id"]])) for item in terms)
    assert error <= 1e-5, error
    return {
        "reference": actual["reference"],
        "ontology": ontology,
        "framework": actual["framework"],
        "device": actual["device"],
        "structure_sha256": actual["structure_sha256"],
        "checkpoint_sha256": actual["checkpoint_sha256"],
        "scores_compared": len(terms),
        "max_absolute_error": error,
        "atol": 1e-5,
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimization to enable assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--ontology", choices=("cc", "mf", "bp"), default="cc")
    args = parser.parse_args()
    print(
        json.dumps(
            compare_reference(args.data_dir.resolve(), args.device, args.ontology), allow_nan=False
        )
    )
