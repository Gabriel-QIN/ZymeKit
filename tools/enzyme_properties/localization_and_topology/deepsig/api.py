"""Predict signal peptides and cleavage sites with DeepSig v1.2.5 (CPU), or audit archived feature exports."""

from __future__ import annotations

import contextlib
import io
import json
import math
import os
import re
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_VALID_ORGANISMS = ("euk", "gramn", "gramp")
_VALID_AA = set("ACDEFGHIKLMNPQRSTVWYBXZJUO")


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    """Prevent the JSON decoder from silently replacing a repeated field."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the DeepSig export.")
    return fields


def _resolve_upstream() -> Path:
    root = os.environ.get("DEEPSIG_DATA")
    if not root:
        raise RuntimeError("DEEPSIG_DATA is not configured for DeepSig inference.")
    base = Path(root).expanduser().resolve()
    if (base / "upstream" / "deepsig").is_dir():
        upstream = base / "upstream"
    elif (base / "deepsig").is_dir():
        upstream = base
    else:
        raise FileNotFoundError(
            f"DeepSig upstream package directory not found under DEEPSIG_DATA: {base}"
        )
    if not (upstream / "models" / "cnn").is_dir() and not (upstream / "models" / "dnn").is_dir():
        raise FileNotFoundError(f"DeepSig model weights directory not found under: {upstream / 'models'}")
    if not (upstream / "models" / "crf").is_dir():
        raise FileNotFoundError(f"DeepSig CRF models directory not found under: {upstream / 'models' / 'crf'}")
    biocrf = upstream / "tools" / "biocrf-static"
    if not biocrf.is_file():
        raise FileNotFoundError(f"Missing DeepSig biocrf-static binary: {biocrf}")
    return upstream


@lru_cache(maxsize=2)
def _load_deepsig(upstream: Path, threads: int):
    # Ensure CPU-only TensorFlow execution inside this process.
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ["DEEPSIG_ROOT"] = str(upstream)
    upstream_str = str(upstream)
    if upstream_str not in sys.path:
        sys.path.insert(0, upstream_str)
    import deepsig
    from deepsig import deepsigconfig, helpers, workenv

    deepsigconfig.DEEPSIG_ROOT = str(upstream)
    helpers.setUpTFCPU(threads)
    return deepsig, helpers, workenv


def _predict_sequence(
    sequence: str | None,
    organism: str,
    threads: int,
    device: str,
) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if len(cleaned) < 10:
        raise ValueError("Sequence must be at least 10 amino acids long.")
    if len(cleaned) > 20000:
        raise ValueError("Sequence exceeds the 20,000 residue limit.")
    invalid = sorted(set(cleaned) - _VALID_AA)
    if invalid:
        raise ValueError(f"Unsupported amino-acid symbols: {''.join(invalid)}.")
    if organism not in _VALID_ORGANISMS:
        raise ValueError("Expected organism to be 'euk', 'gramn', or 'gramp'.")
    if type(threads) is not int or not 1 <= threads <= 32:
        raise ValueError("threads must be an integer between 1 and 32.")
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("Expected device to be 'cpu', 'auto', or 'cuda'.")
    if device == "cuda":
        raise RuntimeError(
            "DeepSig is a CPU-only TensorFlow/CRF deployment; CUDA is not available."
        )

    upstream = _resolve_upstream()
    with _LOCK:
        deepsig, helpers, workenv = _load_deepsig(upstream, threads)
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".fasta", delete=False, encoding="ascii"
        ) as fh:
            fh.write(f">query\n{cleaned}\n")
            fasta_path = fh.name
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                x, ids, sequences = helpers.readdata(fasta_path, 96)
                y, ytm, ync, classes, ytm_norm, ync_norm = helpers.detectsp(x, organism)
                we = workenv.TemporaryEnv()
                try:
                    cleavage = helpers.predictsp(x, classes, organism, we, cpu=threads)
                finally:
                    we.destroy()
        finally:
            try:
                os.unlink(fasta_path)
            except OSError:
                pass

    names = {2: "SignalPeptide", 1: "Transmembrane", 0: "Other"}
    cls_idx = int(classes[0])
    class_name = names[cls_idx]
    reliability = float([ync_norm[0], ytm_norm[0], y[0]][cls_idx])
    native = helpers.get_json_output(ids[0], sequences[0], class_name, reliability, cleavage[0])
    probs = {
        "SignalPeptide": float(y[0]),
        "Transmembrane": float(ytm[0]),
        "Other": float(ync[0]),
    }
    if not all(math.isfinite(v) for v in probs.values()):
        raise RuntimeError("DeepSig produced non-finite probability scores.")
    return {
        "operation": "predict",
        "model": f"DeepSig v{deepsig.__version__} ({organism})",
        "inference_executed": True,
        "device": "cpu",
        "organism": organism,
        "sequence_length": len(cleaned),
        "prediction_class": class_name,
        "probabilities": probs,
        "cleavage_after": int(cleavage[0]) if cls_idx == 2 else None,
        "features": native.get("features", []),
        "score_semantics": (
            "Ensemble mean scores from the 20 organism-specific DeepSig CNNs with "
            "native decision threshold; cleavage coordinates from 20 biocrf-static CRFs."
        ),
    }


def _inspect_report(report: str | None, require_partition: bool) -> dict:
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(require_partition) is not bool
    ):
        raise ValueError("Expected a DeepSig feature array and boolean partition policy.")
    records = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    if not isinstance(records, list) or not records:
        raise ValueError("Expected a nonempty list.")
    intervals = covered = total = overlaps = incomplete = multiply_covered = 0
    for row in records:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("sequence"), dict)
            or not isinstance(row.get("features"), list)
        ):
            raise ValueError("Missing DeepSig metadata or feature list.")
        length = row["sequence"].get("length")
        if type(length) is not int or not 0 < length <= 10**9:
            raise ValueError("Invalid sequence length.")
        changes = {}
        for feature in row["features"]:
            if not isinstance(feature, dict):
                raise ValueError("Malformed feature.")
            start, end = feature.get("begin"), feature.get("end")
            if type(start) is not int or type(end) is not int or not 1 <= start <= end <= length:
                raise ValueError("Invalid closed interval.")
            changes[start] = changes.get(start, 0) + 1
            changes[end + 1] = changes.get(end + 1, 0) - 1
        intervals += len(row["features"])
        previous = 1
        depth = union = repeated = 0
        for position, change in sorted(changes.items()):
            if depth > 0:
                union += position - previous
            if depth > 1:
                repeated += position - previous
            depth += change
            previous = position
        total += length
        covered += union
        incomplete += union < length
        overlaps += repeated > 0
        multiply_covered += repeated
    if require_partition and (incomplete or overlaps):
        raise ValueError("The feature intervals do not partition every record.")
    return dict(
        operation="inspect_report",
        inference_executed=False,
        records=len(records),
        intervals=intervals,
        coverage=covered / total,
        uncovered_positions=total - covered,
        overlapping_positions=multiply_covered,
        records_with_gaps=incomplete,
        records_with_overlaps=overlaps,
    )


def run(
    sequence: str | None = None,
    organism: str = "euk",
    threads: int = 2,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_partition: bool = False,
) -> dict:
    """Predict signal peptides with DeepSig (CPU) or inspect an archived feature export."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict_sequence(sequence, organism, threads, device)
    if operation == "inspect_report":
        if sequence is not None:
            raise ValueError("Do not pass sequence when operation='inspect_report'.")
        return _inspect_report(report, require_partition)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    organism: str = "euk",
    threads: int = 2,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_partition: bool = False,
) -> dict:
    """Return the structured result for this DeepSig operation."""
    try:
        return {
            "ok": True,
            "tool": "deepsig",
            "result": run(
                sequence=sequence,
                organism=organism,
                threads=threads,
                device=device,
                operation=operation,
                report=report,
                require_partition=require_partition,
            ),
        }
    except (
        ValueError,
        TypeError,
        RuntimeError,
        FileNotFoundError,
        KeyError,
        OverflowError,
        RecursionError,
        IndexError,
        AttributeError,
    ) as exc:
        return {
            "ok": False,
            "tool": "deepsig",
            "error": str(exc) or "Malformed deepsig input or option.",
        }


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "deepsig", "error": str(exc) or "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
