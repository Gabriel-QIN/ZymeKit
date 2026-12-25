"""Run EasIFA 2.0 active-site inference (when deps exist) or inspect archived batch_results.json."""

import importlib
import json
import os
import sys

DEFAULT_ASSETS_DIR = os.environ.get("EASIFA_ASSETS_DIR") or os.environ.get("EASIFA_DATA")
DEFAULT_ENV_ARCHIVE = (
    os.path.join(DEFAULT_ASSETS_DIR, "easifa2_core_env.tar.gz")
    if DEFAULT_ASSETS_DIR
    else None
)
EASIFA_CORE_PARENT = os.environ.get("EASIFA_CORE_PATH")
if (
    EASIFA_CORE_PARENT
    and os.path.isdir(os.path.join(EASIFA_CORE_PARENT, "easifa_core"))
    and EASIFA_CORE_PARENT not in sys.path
):
    sys.path.insert(0, EASIFA_CORE_PARENT)
REQUIRED_MODULES = ("torch", "rdkit", "Bio", "dgl", "dgllife", "esm", "torchdrug", "easifa_core")


def _invalid_number(_: str) -> None:
    raise ValueError("The batch report must use JSON numbers.")


def _object(pairs: list[tuple[str, object]]) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate JSON field in the batch report.")
    return fields


def _id(value: object, seen: set[str]) -> None:
    if not isinstance(value, str) or not value.strip() or value in seen:
        raise ValueError("Each successful or failed record needs a distinct nonempty string id.")
    seen.add(value)


def inspect_report(report: str, require_arrays: bool = False) -> dict:
    """Validate an archived report and count rows, lengths and present arrays."""
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000:
        raise ValueError("Supply 1 to 1000000 characters of batch JSON.")
    if type(require_arrays) is not bool:
        raise ValueError("require_arrays must be a boolean.")
    try:
        batch = json.loads(
            report.removeprefix("\ufeff"), object_pairs_hook=_object, parse_constant=_invalid_number
        )
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Expected a JSON batch report.") from exc
    if not isinstance(batch, dict):
        raise ValueError("Expected an EasIFA batch object.")
    good, failed = batch.get("batch_results"), batch.get("failed_ids")
    if not isinstance(good, list) or not isinstance(failed, list):
        raise ValueError("Both batch_results and failed_ids must be lists.")
    total = len(good) + len(failed)
    for field, count in (("total", total), ("successful", len(good)), ("failed", len(failed))):
        if type(batch.get(field)) is not int or batch[field] != count:
            raise ValueError(f"{field} does not agree with the report lists.")
    ids: set[str] = set()
    for identifier in failed:
        _id(identifier, ids)

    residues, complete = 0, 0
    for index, record in enumerate(good):
        if not isinstance(record, dict):
            raise ValueError(f"Invalid batch_results entry at index {index}.")
        _id(record.get("id"), ids)
        length = record.get("sequence_length")
        if type(length) is not int or not 1 <= length <= 2**63 - 1:
            raise ValueError(f"Expected a positive 64-bit sequence_length at index {index}.")
        residues += length
        if "predictions" not in record and not require_arrays:
            continue
        arrays = record.get("predictions")
        if not isinstance(arrays, dict):
            raise ValueError(f"Missing or invalid predictions object at index {index}.")
        for name in ("labels", "probabilities"):
            data = arrays.get(name)
            if not isinstance(data, list) or len(data) != length:
                raise ValueError(f"{name} must match sequence_length at index {index}.")
        complete += 1
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "total": total,
        "successful": len(good),
        "failed": len(failed),
        "reported_residues": residues,
        "records_with_arrays": complete,
        "records_without_arrays": len(good) - complete,
    }


def _check_inference_deps() -> list[str]:
    missing: list[str] = []
    for name in REQUIRED_MODULES:
        try:
            importlib.import_module(name)
        except Exception:
            missing.append(name)
    return missing


def _build_model_paths(base_dir: str) -> dict[str, str]:
    from pathlib import Path

    root = Path(base_dir)
    return {
        "all_features": str(
            root
            / "active-site-categorie-prediction"
            / "train_in_uniprot_ecreact_cluster_split_merge_dataset_all_limit_100_at_2025-04-05-19-32-45"
            / "global_step_210000"
        ),
        "wo_structures": str(
            root
            / "active-site-categorie-prediction-sequence"
            / "train_in_uniprot_ecreact_cluster_split_merge_dataset_all_limit_100_at_2025-04-08-11-09-30"
            / "global_step_170000"
        ),
        "wo_reactions": str(
            root
            / "active-site-categorie-prediction-norxn"
            / "train_in_uniprot_ecreact_cluster_split_merge_dataset_all_limit_100_at_2025-04-09-10-28-44"
            / "global_step_100000"
        ),
        "wo_rxn_structures": str(
            root
            / "active-site-categorie-prediction-norxn-sequence"
            / "train_in_uniprot_ecreact_cluster_split_merge_dataset_all_limit_100_at_2025-04-10-16-15-23"
            / "global_step_100000"
        ),
        "rxn_model_path": str(
            root
            / "reaction_attn_net"
            / "model-ReactionMGMTurnNet_train_in_uspto_at_2023-04-05-23-46-25"
        ),
    }


def predict(
    sequence: str | None = None,
    reaction_smiles: str | None = None,
    structure_path: str | None = None,
    assets_dir: str | None = None,
) -> dict:
    """Run EasIFA 2.0 active-site prediction if runtime dependencies are installed."""
    resolved_assets = (
        assets_dir
        or os.environ.get("EASIFA_ASSETS_DIR")
        or os.environ.get("EASIFA_DATA")
        or DEFAULT_ASSETS_DIR
    )
    missing = _check_inference_deps()
    if missing:
        archive = os.path.join(resolved_assets, "easifa2_core_env.tar.gz") if resolved_assets else ""
        hint = (
            f" Bundled environment archive exists at {archive} and has not been unpacked."
            if archive and os.path.isfile(archive)
            else ""
        )
        raise RuntimeError(
            f"EasIFA2 real inference is blocked in the current Python environment "
            f"({sys.executable}): missing or broken modules {missing}.{hint}"
        )
    if not isinstance(sequence, str) or not sequence.strip():
        raise ValueError("sequence is required for operation='predict'.")
    if not resolved_assets:
        raise RuntimeError(
            "EasIFA2 assets directory is not configured. Set assets_dir, EASIFA_ASSETS_DIR, or EASIFA_DATA."
        )

    import contextlib
    from pathlib import Path

    model_paths = _build_model_paths(resolved_assets)

    has_structure = bool(structure_path and str(structure_path).strip())
    has_rxn = bool(reaction_smiles and str(reaction_smiles).strip())
    if has_structure and has_rxn:
        model_key = "all_features"
    elif has_rxn:
        model_key = "wo_structures"
    elif has_structure:
        model_key = "wo_reactions"
    else:
        model_key = "wo_rxn_structures"

    ckpt_dir = Path(model_paths[model_key])
    if not ckpt_dir.is_dir():
        raise RuntimeError(f"EasIFA2 checkpoint directory not found: {ckpt_dir}")
    if has_rxn and not Path(model_paths["rxn_model_path"]).is_dir():
        raise RuntimeError(f"EasIFA2 reaction model directory not found: {model_paths['rxn_model_path']}")

    from easifa_core import EasIFAInferenceAPI, EasIFAInferenceConfig

    config = EasIFAInferenceConfig(
        model_to_use=[model_key],
        use_gpu=False,
        model_state_paths=model_paths,
        gpu_allocations={model_key: "cpu"},
        pred_tolist=True,
    )
    seq = "".join(sequence.split()).upper()
    with contextlib.redirect_stdout(sys.stderr):
        api = EasIFAInferenceAPI(config)
        result = api.inference(
            rxn_smiles=reaction_smiles if has_rxn else None,
            enzyme_structure_path=structure_path if has_structure else None,
            enzyme_aa_sequence=seq,
        )
    return {
        "operation": "predict",
        "inference_executed": True,
        "model": model_key,
        "device": "cpu",
        "sequence_length": len(seq),
        "checkpoint": str(ckpt_dir),
        "prediction": result,
    }


def run(
    report: str | None = None,
    require_arrays: bool = False,
    *,
    operation: str | None = None,
    sequence: str | None = None,
    reaction_smiles: str | None = None,
    structure_path: str | None = None,
    assets_dir: str | None = None,
) -> dict:
    """Dispatch to EasIFA2 inference or legacy batch_results.json inspection."""
    if operation is None:
        if sequence is not None or structure_path is not None:
            operation = "predict"
        elif report is not None:
            operation = "inspect"
        else:
            operation = "predict"

    if operation in ("inspect", "inspect_report"):
        if report is None:
            raise ValueError("report is required for operation='inspect'.")
        return inspect_report(report, require_arrays=require_arrays)
    if operation == "predict":
        return predict(
            sequence=sequence,
            reaction_smiles=reaction_smiles,
            structure_path=structure_path,
            assets_dir=assets_dir,
        )
    raise ValueError(f"Unsupported operation: {operation!r}. Use 'predict' or 'inspect'.")


def call(
    report: str | None = None,
    require_arrays: bool = False,
    *,
    operation: str | None = None,
    sequence: str | None = None,
    reaction_smiles: str | None = None,
    structure_path: str | None = None,
    assets_dir: str | None = None,
) -> dict:
    """Return a structured tool result or error."""
    try:
        result = run(
            report,
            require_arrays=require_arrays,
            operation=operation,
            sequence=sequence,
            reaction_smiles=reaction_smiles,
            structure_path=structure_path,
            assets_dir=assets_dir,
        )
        return {"ok": True, "tool": "easifa", "result": result}
    except (ValueError, RuntimeError) as exc:
        return {"ok": False, "tool": "easifa", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError, RecursionError):
        response = {"ok": False, "tool": "easifa", "error": "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
