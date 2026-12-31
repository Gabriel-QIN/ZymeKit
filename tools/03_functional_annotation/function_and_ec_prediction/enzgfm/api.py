"""Run EnzGFM 650M backbone embedding inference or inspect archived trainer_state.json files."""

import json
import math
import os
import sys
from pathlib import Path

DEFAULT_WEIGHTS_DIR = os.environ.get("ENZGFM_WEIGHTS_DIR")
DEFAULT_SOURCE_DIR = os.environ.get("ENZGFM_SOURCE_DIR")

_MODEL_CACHE: dict[tuple[str, str, str], tuple[object, object]] = {}


def _unique_keys(items: list[tuple[str, object]]) -> dict:
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("Duplicate field in trainer state.")
    return obj


def _finite(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("All trainer-state numbers must be finite.")
    return number


def _step(obj: dict, name: str) -> int:
    number = obj.get(name)
    if type(number) is not int or not 0 <= number <= 2**63 - 1:
        raise ValueError(f"{name} must be a nonnegative signed 64-bit integer.")
    return number


def inspect_report(report: str, require_final_event: bool = False) -> dict:
    """Measure timeline coverage, allowing separate events at the same step."""
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000:
        raise ValueError("Expected 1 to 1000000 characters of trainer-state JSON.")
    if type(require_final_event) is not bool:
        raise ValueError("require_final_event must be a boolean.")
    try:
        state = json.loads(
            report.removeprefix("\ufeff"),
            object_pairs_hook=_unique_keys,
            parse_constant=_finite,
            parse_float=_finite,
        )
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Expected trainer_state.json content.") from exc
    if not isinstance(state, dict) or not isinstance(state.get("log_history"), list):
        raise ValueError("A trainer-state object with a log_history list is required.")
    current = _step(state, "global_step")
    if "max_steps" in state and _step(state, "max_steps") < current:
        raise ValueError("global_step exceeds the declared max_steps.")

    events = state["log_history"]
    first = last = None
    distinct = 0
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            raise ValueError(f"Expected an object at log_history index {index}.")
        step = _step(event, "step")
        if step > current:
            raise ValueError(f"Event at index {index} exceeds global_step.")
        if last is not None and step < last:
            raise ValueError(f"Step decreases at log_history index {index}.")
        if first is None:
            first = step
        if step != last:
            distinct += 1
        last = step
    if require_final_event and last != current:
        raise ValueError("The last logged event must match global_step.")
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "global_step": current,
        "events": len(events),
        "distinct_steps": distinct,
        "additional_events": len(events) - distinct,
        "first_step": first,
        "last_step": last,
        "has_final_event": last == current,
    }


def _load_model(weights_dir: str, source_dir: str, device: str) -> tuple[object, object]:
    key = (weights_dir, source_dir, device)
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]

    try:
        import torch  # noqa: F401
        from transformers import AutoTokenizer
    except ImportError as exc:
        raise RuntimeError(
            "EnzGFM inference requires torch, transformers, and safetensors "
            f"(missing: {exc.name or exc})."
        ) from exc

    weights_path = Path(weights_dir)
    if not (weights_path / "config.json").is_file() or not (weights_path / "model.safetensors").is_file():
        raise RuntimeError(f"EnzGFM weights not found in {weights_dir}.")

    tokenizer_dir = Path(source_dir) / "EsmTokenizer"
    if not tokenizer_dir.is_dir():
        raise RuntimeError(f"EnzGFM tokenizer directory not found at {tokenizer_dir}.")

    if source_dir not in sys.path:
        sys.path.insert(0, source_dir)
    from models.configuration_EnzGFM import EnzGFMConfig
    from models.modeling_EnzGFM import EnzGFM_Model

    tokenizer = AutoTokenizer.from_pretrained(str(tokenizer_dir))
    config = EnzGFMConfig.from_pretrained(str(weights_path))
    config.use_mamba_kernels = False
    model = EnzGFM_Model.from_pretrained(str(weights_path), config=config, dtype=torch.float32)
    model.eval()
    model.to(device)
    _MODEL_CACHE[key] = (tokenizer, model)
    return tokenizer, model


def embed_sequence(
    sequence: str,
    weights_dir: str | None = None,
    source_dir: str | None = None,
    device: str = "cpu",
    pooling: str = "mean",
    return_embedding: bool = True,
) -> dict:
    """Compute a 2048-d EnzGFM 650M backbone embedding for a protein sequence."""
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a string.")
    seq = "".join(sequence.split()).upper()
    if not seq or not seq.isalpha():
        raise ValueError("sequence must contain only amino-acid letters.")
    if pooling not in ("mean", "mean_no_special"):
        raise ValueError("pooling must be 'mean' or 'mean_no_special'.")
    if type(return_embedding) is not bool:
        raise ValueError("return_embedding must be a boolean.")

    w_dir = weights_dir or os.environ.get("ENZGFM_WEIGHTS_DIR") or DEFAULT_WEIGHTS_DIR
    s_dir = source_dir or os.environ.get("ENZGFM_SOURCE_DIR") or DEFAULT_SOURCE_DIR
    if not w_dir:
        raise RuntimeError("EnzGFM weights directory is not configured. Set weights_dir or ENZGFM_WEIGHTS_DIR.")
    if not s_dir:
        raise RuntimeError("EnzGFM source directory is not configured. Set source_dir or ENZGFM_SOURCE_DIR.")
    tokenizer, model = _load_model(w_dir, s_dir, device)

    import torch

    inputs = tokenizer(seq, return_tensors="pt")
    inputs = {k: v.to(device) for k, v in inputs.items()}
    with torch.inference_mode():
        outputs = model(**inputs)
    hidden = outputs.last_hidden_state[0]  # (tokens, hidden_size)
    if pooling == "mean_no_special" and hidden.shape[0] > 2:
        vec = hidden[1:-1].mean(dim=0)
    else:
        vec = hidden.mean(dim=0)
    vec_cpu = vec.detach().to("cpu", dtype=torch.float32)
    norm = float(torch.linalg.vector_norm(vec_cpu).item())
    result = {
        "operation": "embed",
        "inference_executed": True,
        "scope": "backbone_embedding_only",
        "sequence_length": len(seq),
        "token_count": int(hidden.shape[0]),
        "embedding_dim": int(vec_cpu.shape[0]),
        "pooling": pooling,
        "device": device,
        "embedding_norm": norm,
        "embedding_preview": [float(x) for x in vec_cpu[:8].tolist()],
    }
    if return_embedding:
        result["embedding"] = [float(x) for x in vec_cpu.tolist()]
    return result


def run(
    report: str | None = None,
    require_final_event: bool = False,
    *,
    operation: str | None = None,
    sequence: str | None = None,
    weights_dir: str | None = None,
    source_dir: str | None = None,
    device: str = "cpu",
    pooling: str = "mean",
    return_embedding: bool = True,
) -> dict:
    """Dispatch to real EnzGFM embedding inference or legacy trainer_state inspection."""
    if operation is None:
        if sequence is not None:
            operation = "embed"
        elif report is not None:
            operation = "inspect"
        else:
            operation = "embed"

    if operation in ("inspect", "inspect_report"):
        if report is None:
            raise ValueError("report is required for operation='inspect'.")
        return inspect_report(report, require_final_event=require_final_event)
    if operation == "embed":
        if sequence is None:
            raise ValueError("sequence is required for operation='embed'.")
        return embed_sequence(
            sequence,
            weights_dir=weights_dir,
            source_dir=source_dir,
            device=device,
            pooling=pooling,
            return_embedding=return_embedding,
        )
    raise ValueError(f"Unsupported operation: {operation!r}. Use 'embed' or 'inspect'.")


def call(
    report: str | None = None,
    require_final_event: bool = False,
    *,
    operation: str | None = None,
    sequence: str | None = None,
    weights_dir: str | None = None,
    source_dir: str | None = None,
    device: str = "cpu",
    pooling: str = "mean",
    return_embedding: bool = True,
) -> dict:
    """Return a structured tool result or error."""
    try:
        result = run(
            report,
            require_final_event=require_final_event,
            operation=operation,
            sequence=sequence,
            weights_dir=weights_dir,
            source_dir=source_dir,
            device=device,
            pooling=pooling,
            return_embedding=return_embedding,
        )
        return {"ok": True, "tool": "enzgfm", "result": result}
    except (ValueError, RuntimeError) as exc:
        return {"ok": False, "tool": "enzgfm", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError, RecursionError):
        response = {"ok": False, "tool": "enzgfm", "error": "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
