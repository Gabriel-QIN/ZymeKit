"""Compare two supplied records with a local ProtT5 encoder and TM-Vec projection."""

import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path


def _resolve_device(device: str) -> str:
    """Resolve once before looking up the device-specific cached model."""
    if device == "cpu":
        return "cpu"
    if device not in ("cuda", "auto"):
        raise ValueError("device must be cpu, cuda or auto.")
    import torch

    if torch.cuda.is_available():
        return "cuda"
    if device == "cuda":
        raise ValueError("CUDA was requested but no CUDA device is available.")
    return "cpu"


@lru_cache(maxsize=1)
def load_model(directory: str, device: str = "cpu"):
    root = Path(directory)
    t5 = root / "Rostlab--prot_t5_xl_uniref50"
    vec = root / "scikit-bio--tmvec"
    if not (vec / "model.safetensors").is_file() or not (t5 / "pytorch_model.bin").is_file():
        raise FileNotFoundError("Set TMVEC_DATA to the parent directory of the two checkpoints.")
    import torch
    from safetensors.torch import load_file
    from transformers import T5EncoderModel, T5Tokenizer

    config = json.loads((vec / "config.json").read_text())
    dims = tuple(
        config[k] for k in ("d_model", "nhead", "dim_feedforward", "num_layers", "out_dim")
    )
    if dims != (1024, 4, 2048, 2, 512) or config["activation"] != "relu":
        raise ValueError("Expected the published scikit-bio TM-Vec architecture.")
    layer = torch.nn.TransformerEncoderLayer(
        d_model=config["d_model"],
        nhead=config["nhead"],
        dim_feedforward=config["dim_feedforward"],
        activation=config["activation"],
        dropout=config["dropout"],
        batch_first=True,
    )
    head = torch.nn.ModuleDict(
        {
            "encoder": torch.nn.TransformerEncoder(
                layer, config["num_layers"], enable_nested_tensor=False
            ),
            "mlp": torch.nn.Linear(config["d_model"], config["out_dim"]),
        }
    )
    head.load_state_dict(load_file(str(vec / "model.safetensors"), device="cpu"), strict=True)
    tokenizer = T5Tokenizer.from_pretrained(
        t5, legacy=True, do_lower_case=False, local_files_only=True
    )
    encoder, info = T5EncoderModel.from_pretrained(
        t5,
        local_files_only=True,
        weights_only=True,
        use_safetensors=False,
        output_loading_info=True,
    )
    if (
        encoder.config.d_model != config["d_model"]
        or encoder.config.num_layers != 24
        or info["missing_keys"]
    ):
        raise ValueError("Incompatible ProtT5-XL encoder.")
    return tokenizer, encoder.eval().to(device), head.eval().to(device)


def run(sequence_a: str, sequence_b: str, batch_size: int = 2, device: str = "cpu") -> dict:
    """Compare the two projected global vectors without an index or a search stage."""
    pair = [sequence_a, sequence_b]
    if any(
        not isinstance(s, str) or not re.fullmatch("[ACDEFGHIKLMNPQRSTVWYXUZOB]{1,511}", s)
        for s in pair
    ):
        raise ValueError("Use 1 to 511 uppercase amino acid letters per sequence.")
    if type(batch_size) is not int or batch_size not in (1, 2):
        raise ValueError("Choose a batch_size of 1 or 2.")
    root = os.getenv("TMVEC_DATA") or str(Path(__file__).with_name("data"))
    device = _resolve_device(device)
    tokenizer, t5, head = load_model(str(Path(root).resolve()), device)
    import torch

    vectors = []
    with torch.inference_mode():
        for start in range(0, 2, batch_size):
            records = pair[start : start + batch_size]
            prepared = [" ".join(re.sub("[UZOB]", "X", seq)) for seq in records]
            tokenized = tokenizer(prepared, padding=True, return_tensors="pt")
            lengths = tokenized["attention_mask"].sum(1) - 1
            ids = tokenized["input_ids"]
            if (
                lengths.tolist() != list(map(len, records))
                or (ids == tokenizer.unk_token_id).any()
            ):
                raise ValueError("Unexpected ProtT5 vocabulary or token counts.")
            # The final attended token is EOS. Exclude it and the padding at both
            # the transformer and the reduction step.
            lengths = lengths.to(device)
            mask = torch.arange(ids.shape[1], device=device)[None, :] >= lengths[:, None]
            states = t5(**tokenized.to(device)).last_hidden_state
            encoded = head["encoder"](states, src_key_padding_mask=mask)
            means = encoded.masked_fill(mask.unsqueeze(-1), 0.0).sum(1) / lengths[:, None]
            vectors.extend(head["mlp"](means).double().unbind(0))
        a, b = vectors
        norms = a.norm() * b.norm()
        if norms <= 0 or not torch.isfinite(norms):
            raise RuntimeError("Invalid TM-Vec projection.")
        cosine = (a.dot(b) / norms).clamp(-1, 1).item()
    return {
        "lengths": list(map(len, pair)),
        "batch_size": batch_size,
        "device": a.device.type,
        "cosine": cosine,
        "cosine_distance": 1.0 - cosine,
    }


def call(sequence_a: str, sequence_b: str, batch_size: int = 2, device: str = "cpu") -> dict:
    try:
        return {
            "ok": True,
            "tool": "tmvec",
            "result": run(sequence_a, sequence_b, batch_size, device),
        }
    except (FileNotFoundError, ValueError) as exc:
        return {"ok": False, "tool": "tmvec", "error": str(exc)}
    except Exception:
        return {
            "ok": False,
            "tool": "tmvec",
            "error": "Check TM-Vec and ProtT5 files and versions.",
        }


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "tmvec", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
