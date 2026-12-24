"""Standalone unZipro structure-based sequence design and mutation probability scorer."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_MODEL_NAME = "unZipro (pretrained)"
_TOOL_NAME = "unzipro"


def _resolve_root() -> Path:
    root = os.environ.get("UNZIPRO_DATA")
    if not root:
        raise RuntimeError(
            "Set UNZIPRO_DATA to the unZipro directory containing source/Models/unZipro_params.pt "
            "and source/config/."
        )
    base = Path(root).resolve()
    src = base / "source" if (base / "source").is_dir() else base
    ckpt = src / "Models" / "unZipro_params.pt"
    cfg_dir = src / "config"
    if not ckpt.is_file():
        raise FileNotFoundError(f"Missing unZipro checkpoint: {ckpt}")
    if not cfg_dir.is_dir():
        raise FileNotFoundError(f"Missing unZipro config directory: {cfg_dir}")
    if not (src / "script" / "model").is_dir():
        raise FileNotFoundError(f"Missing unZipro script/model directory under: {src}")
    return src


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


@lru_cache(maxsize=4)
def _load_model(src_str: str, device: str):
    import torch

    src = Path(src_str)
    script_dir = str(src / "script")
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from model import unZipro
    from utils import Config

    cfg_files = sorted((src / "config").glob("*.json"))
    if not cfg_files:
        raise FileNotFoundError(f"No JSON config file found in {src / 'config'}")
    cfg_data = json.loads(cfg_files[0].read_text(encoding="utf-8"))
    model_config = Config(**cfg_data)
    model = unZipro(model_config).to(device)
    state_dict = torch.load(
        src / "Models" / "unZipro_params.pt", map_location=device, weights_only=False
    )
    try:
        model.load_state_dict(state_dict)
    except RuntimeError:
        cleaned = {k.replace("module.", ""): v for k, v in state_dict.items()}
        model.load_state_dict(cleaned)
    model.eval()
    return model, int(cfg_data.get("nneighbor", 20))


def run(
    pdb_path: str,
    temperature: float = 1.0,
    device: str = "cpu",
) -> dict:
    """Score residue-level amino-acid probabilities and recovery on a PDB structure using unZipro."""
    if not isinstance(pdb_path, str) or not pdb_path.strip():
        raise ValueError("Expected pdb_path to be a non-empty string.")
    candidate = Path(pdb_path)
    if not candidate.is_absolute():
        local = Path(__file__).resolve().parent / candidate
        candidate = local if local.is_file() else candidate.resolve()
    if not candidate.is_file():
        raise FileNotFoundError(f"PDB file not found: {candidate}")
    if (
        isinstance(temperature, bool)
        or not isinstance(temperature, (int, float))
        or not (0.05 <= float(temperature) <= 5.0)
    ):
        raise ValueError("Expected temperature to be a number between 0.05 and 5.0.")

    resolved_device = _select_device(device)
    src = _resolve_root()

    import torch

    with _LOCK:
        model, nneighbor = _load_model(str(src), resolved_device)
        script_dir = str(src / "script")
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        from utils import GraphDataset, get_loader, res_map

        with tempfile.TemporaryDirectory() as tmpdir:
            dataset = GraphDataset(
                datalist=[str(candidate)],
                nneighbor=nneighbor,
                noise=0,
                cache_dir=tmpdir,
            )
            loader = get_loader(dataset=dataset, batchsize=1)
            batch = next(iter(loader))

        dat1, dat2, dat3, target, mask, _name, _num = batch
        dat1 = dat1.squeeze(0).to(resolved_device)
        dat2 = dat2.squeeze(0).to(resolved_device)
        dat3 = dat3.squeeze(0).to(resolved_device)
        target = target.squeeze(0).to(resolved_device)
        mask = mask.squeeze(0).to(resolved_device)

        with torch.no_grad():
            outputs = model(dat1, dat2, dat3)

        valid_outputs = outputs[mask]
        valid_targets = target[mask]
        if valid_targets.numel() == 0:
            raise ValueError(f"No valid residues extracted from {candidate}.")

        loss = float(
            torch.nn.functional.cross_entropy(valid_outputs, valid_targets).item()
        )
        probs = torch.softmax(valid_outputs / float(temperature), dim=1)
        pred_idx = torch.argmax(valid_outputs, dim=1)
        recovery = float((pred_idx == valid_targets).float().mean().item())
        mean_conf = float(probs.gather(1, pred_idx.unsqueeze(1)).mean().item())

        native_seq = "".join(res_map[int(i)] for i in valid_targets.cpu().numpy())
        designed_seq = "".join(res_map[int(i)] for i in pred_idx.cpu().numpy())

        return {
            "model": _MODEL_NAME,
            "inference_executed": True,
            "device": resolved_device,
            "sequence_length": len(native_seq),
            "temperature": float(temperature),
            "loss": round(loss, 4),
            "native_sequence": native_seq,
            "designed_sequence": designed_seq,
            "seq_recovery": round(recovery, 4),
            "mean_confidence": round(mean_conf, 4),
        }


def call(
    pdb_path: str,
    temperature: float = 1.0,
    device: str = "cpu",
) -> dict:
    """Envelope wrapper for MCP/CLI invocation."""
    try:
        result = run(pdb_path=pdb_path, temperature=temperature, device=device)
        return {"ok": True, "tool": _TOOL_NAME, "result": result}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_NAME, "error": str(exc)}


if __name__ == "__main__":
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
    except Exception as exc:
        print(json.dumps({"ok": False, "tool": _TOOL_NAME, "error": f"Invalid JSON input: {exc}"}))
        sys.exit(1)
    if not isinstance(payload, dict):
        print(json.dumps({"ok": False, "tool": _TOOL_NAME, "error": "Expected a JSON object on stdin."}))
        sys.exit(1)
    try:
        response = call(**payload)
    except TypeError as exc:
        response = {"ok": False, "tool": _TOOL_NAME, "error": f"Invalid arguments: {exc}"}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response.get("ok") else 1)
