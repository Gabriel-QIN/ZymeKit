"""Standalone EZSpecificity structure-sequence predictor and logit report auditor."""

from __future__ import annotations

import json
import math
import os
import sys
from contextlib import redirect_stdout
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()

_CKPT_REL = "saved_model/model/run_0/models/best-checkpoint.ckpt"
_SRC_REL = "verification/compat-src"
_BUNDLED_CFG_REL = "verification/prepared.yml"
_LEGACY_PREFIX = "/data2026/zhqin/ZymeForge/model_hub/ESP/"


def bundle() -> Path:
    """Resolve and verify the EZSPECIFICITY_DATA asset directory."""
    root = os.environ.get("EZSPECIFICITY_DATA")
    if not root:
        raise RuntimeError("Set EZSPECIFICITY_DATA to the EZSpecificity (ESP) asset directory.")
    base = Path(root).resolve()
    ckpt = base / _CKPT_REL
    if not ckpt.is_file() or ckpt.stat().st_size == 0:
        raise FileNotFoundError(f"Missing EZSpecificity checkpoint: {_CKPT_REL}")
    ss_py = base / _SRC_REL / "Models/ss.py"
    if not ss_py.is_file():
        raise FileNotFoundError(f"Missing EZSpecificity source: {_SRC_REL}/Models/ss.py")
    return base


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("Expected device to be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


def _rewrite_legacy_paths(obj, root: Path):
    if isinstance(obj, str) and obj.startswith(_LEGACY_PREFIX):
        return str(root / obj.removeprefix(_LEGACY_PREFIX))
    if isinstance(obj, dict):
        return {k: _rewrite_legacy_paths(v, root) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_rewrite_legacy_paths(v, root) for v in obj]
    return obj


@lru_cache(maxsize=2)
def _load_source_modules(src_dir: str):
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    from Datasets.brenda import Singledataset
    from Models.ss import SS

    return Singledataset, SS


def _predict(prepared_config: str | None, batch_size: int, device: str) -> dict:
    if type(batch_size) is not int or not 1 <= batch_size <= 16:
        raise ValueError("batch_size must be an integer between 1 and 16.")
    if prepared_config is not None and not isinstance(prepared_config, str):
        raise ValueError("prepared_config must be a path string, 'bundled', or null.")
    resolved = _select_device(device)

    import torch
    import yaml
    from easydict import EasyDict

    with _LOCK:
        root = bundle()
        src_dir = str((root / _SRC_REL).resolve())
        Singledataset, SS = _load_source_modules(src_dir)

        use_bundled = prepared_config is None or prepared_config == "bundled"
        if use_bundled:
            cfg_path = root / _BUNDLED_CFG_REL
            if not cfg_path.is_file():
                raise FileNotFoundError(f"Missing bundled prepared config: {_BUNDLED_CFG_REL}")
            raw_cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
            raw_cfg = _rewrite_legacy_paths(raw_cfg, root)
        else:
            cfg_path = Path(prepared_config).expanduser().resolve()
            if not cfg_path.is_file():
                raise FileNotFoundError(f"Missing prepared_config file: {cfg_path}")
            raw_cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        if not isinstance(raw_cfg, dict):
            raise ValueError("prepared_config YAML must contain a mapping object.")

        config = EasyDict(raw_cfg)
        torch.manual_seed(int(config.get("seed", 3407)))
        config.num_cpus = 0
        config.data.batch_size = batch_size
        if config.data.representer != "structure_sequence":
            raise ValueError("This EZSpecificity checkpoint requires structure_sequence features.")

        with redirect_stdout(sys.stderr):
            data = Singledataset(config)
            loader = data.test_dataloader()
            if len(data.test_prediction_df) != len(data.test_df) or not len(data.test_df):
                raise ValueError(
                    "Missing or invalid prepared features; refusing partial predictions."
                )
            model = SS(config)
            ckpt = torch.load(root / _CKPT_REL, map_location="cpu", weights_only=False)
            model.load_state_dict(ckpt["state_dict"], strict=True)
            model = model.to(resolved).eval()
            scores: list[float] = []
            with torch.inference_mode():
                for batch in loader:
                    logits, _ = model(batch.to(resolved))
                    if not torch.isfinite(logits).all():
                        raise ValueError("Non-finite EZSpecificity prediction.")
                    scores.extend(logits.float().cpu().reshape(-1).tolist())

        if len(scores) != len(data.test_prediction_df):
            raise ValueError("Prediction count differs from input pair count.")
        records = data.test_prediction_df.drop(
            columns=["dataset_id", "tag"], errors="ignore"
        ).copy()
        records["score"] = scores
        predictions = json.loads(records.to_json(orient="records"))

    return {
        "operation": "predict",
        "model": "EZSpecificity",
        "score_type": "logit",
        "inference_executed": True,
        "device": resolved,
        "prepared_config": "bundled" if use_bundled else str(cfg_path),
        "predictions": predictions,
    }


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    """Prevent the JSON decoder from silently replacing a repeated field."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the EZSpecificity export.")
    return fields


def _inspect_report(report: str | None, distinguish_docks: bool) -> dict:
    """Check pair multiplicity independently of model checkpoint or class labels."""
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(distinguish_docks) is not bool
    ):
        raise ValueError("Expected an inline EZSpecificity JSON report and boolean option.")
    export = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    if (
        not isinstance(export, dict)
        or export.get("score_type") != "logit"
        or export.get("model") != "EZSpecificity"
    ):
        raise ValueError("Expected EZSpecificity logit records.")
    rows = export.get("predictions")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Empty export.")
    entries = set()
    pairs = set()
    by_pair: dict[tuple[int, int], set[int]] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid row type.")
        indices = tuple(row.get(k) for k in ("Enzyme Index", "Substrate Index", "Dock Index"))
        if any(type(v) is not int for v in indices):
            raise ValueError("Three integer indices are required.")
        s = row.get("score")
        if type(s) not in (int, float) or not math.isfinite(s):
            raise ValueError("Missing or non-finite logit.")
        pair = (indices[0], indices[1])
        pairs.add(pair)
        by_pair.setdefault(pair, set()).add(indices[2])
        entries.add(indices if distinguish_docks else pair)
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "rows": len(rows),
        "distinct_pairs": len(pairs),
        "multi_dock_pairs": sum(len(v) > 1 for v in by_pair.values()),
        "repeated_records": len(rows) - len(entries),
    }


def run(
    prepared_config: str | None = None,
    batch_size: int = 1,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    distinguish_docks: bool = True,
) -> dict:
    """Predict enzyme-substrate logits with EZSpecificity or inspect an exported report."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict(prepared_config, batch_size, device)
    if operation == "inspect_report":
        if prepared_config is not None:
            raise ValueError("Do not pass prepared_config when operation='inspect_report'.")
        return _inspect_report(report, distinguish_docks)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    prepared_config: str | None = None,
    batch_size: int = 1,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    distinguish_docks: bool = True,
) -> dict:
    """Return the structured result for EZSpecificity prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "ezspecificity",
            "result": run(
                prepared_config=prepared_config,
                batch_size=batch_size,
                device=device,
                operation=operation,
                report=report,
                distinguish_docks=distinguish_docks,
            ),
        }
    except (
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        FileNotFoundError,
        OverflowError,
        RecursionError,
        IndexError,
        AttributeError,
    ) as exc:
        return {"ok": False, "tool": "ezspecificity", "error": str(exc)}


if __name__ == "__main__":
    import json as _json

    try:
        payload = _json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "ezspecificity", "error": str(exc)}
    print(_json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
