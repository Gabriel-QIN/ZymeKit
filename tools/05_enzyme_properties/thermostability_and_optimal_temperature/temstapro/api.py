"""Standalone TemStaPro thermostability predictor and report inspector."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import re
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()

THRESHOLDS = (40, 45, 50, 55, 60, 65, 70, 75, 80)
TEMPERATURE_RANGES = (
    "<40",
    "[40-45)",
    "[45-50)",
    "[50-55)",
    "[55-60)",
    "[60-65)",
    "[65-70)",
    "[70-75)",
    "[75-80)",
    "80<=",
)
_RESULTS_SHA256 = "cc138992fcb182e7599c17d38ee937678c46be2a0e18b79ea8559d87c48106ee"


def bundle() -> Path:
    """Resolve the TEMSTAPRO_DATA directory containing official classifier weights."""
    root = os.environ.get("TEMSTAPRO_DATA")
    if not root:
        raise RuntimeError(
            "Set TEMSTAPRO_DATA to the TemStaPro model directory containing weight/."
        )
    base = Path(root).resolve()
    if not (base / "weight").is_dir():
        raise FileNotFoundError(
            f"Missing TemStaPro weight directory under TEMSTAPRO_DATA: {base / 'weight'}"
        )
    return base


def _resolve_prott5_dir(model_root: Path) -> Path:
    """Resolve the local Rostlab/prot_t5_xl_uniref50 directory."""
    candidates: list[Path] = []
    env_override = os.environ.get("PROTT5_DATA")
    if env_override:
        candidates.append(Path(env_override).resolve())
    candidates.extend(
        [
            model_root / "prot_t5_xl_uniref50",
            model_root.parent / "Rostlab--prot_t5_xl_uniref50",
        ]
    )
    for candidate in candidates:
        if (
            candidate.is_dir()
            and (candidate / "config.json").is_file()
            and (candidate / "spiece.model").is_file()
            and (
                (candidate / "pytorch_model.bin").is_file()
                or (candidate / "model.safetensors").is_file()
            )
        ):
            return candidate
    raise FileNotFoundError(
        "Missing local ProtT5-XL-UniRef50 weights. Set PROTT5_DATA or place "
        "Rostlab--prot_t5_xl_uniref50 beside TEMSTAPRO_DATA."
    )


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


@lru_cache(maxsize=2)
def load_model(root: Path, prott5_dir: Path, device: str):
    """Load and cache ProtT5-XL encoder and the 45 official TemStaPro MLP classifiers."""
    import torch
    import torch.nn as nn
    from transformers import T5EncoderModel, T5Tokenizer

    class TemStaMLP(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.model = nn.ModuleList(
                [
                    nn.Linear(1024, 256),
                    nn.ReLU(),
                    nn.Linear(256, 128),
                    nn.ReLU(),
                    nn.Linear(128, 1),
                    nn.Sigmoid(),
                ]
            )

        def forward(self, values: torch.Tensor) -> torch.Tensor:
            for layer in self.model:
                values = layer(values)
            return values

    tokenizer = T5Tokenizer.from_pretrained(
        prott5_dir, do_lower_case=False, local_files_only=True
    )
    dtype = torch.float16 if device == "cuda" else torch.float32
    encoder = (
        T5EncoderModel.from_pretrained(
            prott5_dir,
            local_files_only=True,
            torch_dtype=dtype,
            low_cpu_mem_usage=True,
        )
        .to(device)
        .eval()
    )
    classifiers: dict[int, list[nn.Module]] = {}
    for threshold in THRESHOLDS:
        ensemble: list[nn.Module] = []
        for seed in range(1, 6):
            checkpoint = root / "weight" / f"mean_major_imbal-{threshold}_s{seed}.pt"
            if not checkpoint.is_file():
                raise FileNotFoundError(f"TemStaPro checkpoint missing: {checkpoint}")
            state = torch.load(checkpoint, map_location="cpu", weights_only=False)[
                "state_dict"
            ]
            normalized = {
                key.replace("model.model.", "model."): value
                for key, value in state.items()
            }
            classifier = TemStaMLP().to(device).eval()
            classifier.load_state_dict(normalized, strict=True)
            ensemble.append(classifier)
        classifiers[threshold] = ensemble
    return tokenizer, encoder, classifiers


def _normalize_sequence(sequence: str | None) -> str:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper().replace("-", "")
    if not cleaned:
        raise ValueError("Sequence is empty.")
    if not re.fullmatch(r"[A-Z]+", cleaned):
        raise ValueError("Sequence contains unsupported amino-acid symbols.")
    return cleaned.replace("U", "X").replace("Z", "X").replace("O", "X")


def _range_labels(scores: list[float]) -> tuple[str, str]:
    left = next(
        (TEMPERATURE_RANGES[index] for index, score in enumerate(scores) if score < 0.5),
        TEMPERATURE_RANGES[-1],
    )
    right = TEMPERATURE_RANGES[0]
    for reverse_index, score in enumerate(reversed(scores)):
        if score >= 0.5:
            right = TEMPERATURE_RANGES[len(scores) - reverse_index]
            break
    return left, right


def _predict(sequence: str | None, device: str) -> dict:
    cleaned = _normalize_sequence(sequence)
    resolved = _select_device(device)
    import torch

    with _LOCK:
        model_root = bundle()
        prott5_dir = _resolve_prott5_dir(model_root)
        tokenizer, encoder, classifiers = load_model(model_root, prott5_dir, resolved)
        tokens = tokenizer(
            [" ".join(cleaned)],
            add_special_tokens=True,
            padding=True,
            return_tensors="pt",
        )
        input_ids = tokens["input_ids"].to(resolved)
        attention_mask = tokens["attention_mask"].to(resolved)
        with torch.inference_mode():
            encoded = encoder(input_ids=input_ids, attention_mask=attention_mask)
            embedding = encoded.last_hidden_state[0, : len(cleaned)].mean(dim=0).float()
            embedding = embedding.unsqueeze(0)
            scores = []
            for threshold in THRESHOLDS:
                ens = torch.stack(
                    [clf(embedding).squeeze(-1) for clf in classifiers[threshold]]
                ).mean(dim=0)
                scores.append(float(ens[0].detach().cpu().item()))

    if not all(math.isfinite(s) and 0.0 <= s <= 1.0 for s in scores):
        raise RuntimeError("Non-finite or out-of-range TemStaPro score.")

    left, right = _range_labels(scores)
    clash = any(
        round(scores[idx - 1]) < round(scores[idx]) for idx in range(1, len(scores))
    )
    thermophilicity = "undetermined"
    if left == right:
        if left in {"<40", "[40-45)"}:
            thermophilicity = "mesophilic"
        elif left in {"[75-80)", "80<="}:
            thermophilicity = "hyperthermophilic"
        else:
            thermophilicity = "thermophilic"

    return {
        "operation": "predict",
        "model": "TemStaPro (ProtT5-XL-UniRef50 + 45 MLP classifiers)",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": len(cleaned),
        "threshold_predictions": [
            {
                "temperature_c": threshold,
                "score": score,
                "stable": bool(round(score)),
            }
            for threshold, score in zip(THRESHOLDS, scores, strict=True)
        ],
        "left_hand_range": left,
        "right_hand_range": right,
        "clash": clash,
        "thermophilicity": thermophilicity,
    }


@lru_cache(maxsize=1)
def _results(folder: str):
    base = Path(folder)
    candidates = [
        base / "results.py",
        base / "scripts" / "results.py",
        base.parent / "sources" / "OneScience-Group--TemStaPro-main" / "scripts" / "results.py",
        Path(__file__).with_name("upstream") / "results.py",
    ]
    module_path = next(
        (
            cand
            for cand in candidates
            if cand.is_file()
            and hashlib.sha256(cand.read_bytes()).hexdigest() == _RESULTS_SHA256
        ),
        None,
    )
    if module_path is None:
        raise FileNotFoundError(
            "TEMSTAPRO_DATA must point to the TemStaPro directory or reviewed results.py directory."
        )
    spec = importlib.util.spec_from_file_location("temstapro_results", module_path)
    if spec is None or spec.loader is None:
        raise ImportError("Missing TemStaPro result module.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the TemStaPro export.")
    return fields


def _inspect_report(
    report: str | None, require_complete: bool, verify_reference: bool
) -> dict:
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(require_complete) is not bool
        or type(verify_reference) is not bool
    ):
        raise ValueError("Supply JSON and a boolean completeness policy.")
    entries = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    if not isinstance(entries, list) or not entries:
        raise ValueError("Expected an array of TemStaPro records.")
    root = Path(os.getenv("TEMSTAPRO_DATA") or Path(__file__).with_name("upstream"))
    clashes = incorrect = partial = 0
    grid = list(range(40, 81, 5))
    for item in entries:
        if not isinstance(item, dict) or not isinstance(
            item.get("threshold_predictions"), list
        ):
            raise ValueError("Expected threshold predictions.")
        temps = []
        scores = []
        for entry in item["threshold_predictions"]:
            if (
                not isinstance(entry, dict)
                or type(entry.get("temperature_c")) is not int
                or type(entry.get("stable")) is not bool
            ):
                raise ValueError("Expected integer threshold and boolean flag.")
            score = entry.get("score")
            if type(score) not in (int, float) or not 0 <= score <= 1:
                raise ValueError("Score outside [0,1].")
            temps.append(entry["temperature_c"])
            scores.append(score)
            incorrect += bool(round(score)) != entry["stable"]
        if (
            not temps
            or temps != sorted(set(temps))
            or any(t not in grid for t in temps)
        ):
            raise ValueError(
                "Expected unique, increasing thresholds in the release grid."
            )
        if temps != grid:
            if require_complete:
                raise ValueError("Incomplete threshold grid.")
            partial += 1
        clash = any(
            round(a) < round(b) for a, b in zip(scores[:-1], scores[1:], strict=True)
        )
        if verify_reference:
            mark = _results(str(root.resolve())).detect_clash(scores)
            if mark != ("*" if clash else "-"):
                raise RuntimeError("Unexpected upstream clash code.")
        clashes += clash
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(entries),
        "reference_checked": verify_reference,
        "incomplete_grids": partial,
        "nonmonotone_records": clashes,
        "flag_disagreements": incorrect,
    }


def run(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_complete: bool = True,
    verify_reference: bool = False,
) -> dict:
    """Predict protein thermostability with TemStaPro or inspect an exported report."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict(sequence, device)
    if operation == "inspect_report":
        if sequence is not None:
            raise ValueError("Do not pass sequence when operation='inspect_report'.")
        return _inspect_report(report, require_complete, verify_reference)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_complete: bool = True,
    verify_reference: bool = False,
) -> dict:
    """Return the structured result for TemStaPro prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "temstapro",
            "result": run(
                sequence=sequence,
                device=device,
                operation=operation,
                report=report,
                require_complete=require_complete,
                verify_reference=verify_reference,
            ),
        }
    except (
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
        RecursionError,
        IndexError,
        AttributeError,
        OSError,
        ImportError,
        RuntimeError,
    ) as exc:
        return {"ok": False, "tool": "temstapro", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "temstapro", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
