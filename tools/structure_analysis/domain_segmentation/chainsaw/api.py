"""Local Chainsaw 3D protein domain segmentation wrapper."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from functools import lru_cache
from pathlib import Path
from threading import RLock
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_LOCK = RLock()


def _resolve_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but no CUDA device is available.")
    return "cuda"


def _chainsaw_root() -> Path:
    env_root = os.environ.get("CHAINSAW_DATA")
    if env_root:
        root = Path(env_root).expanduser().resolve()
    else:
        local = TOOL_DIR / "data"
        if local.is_dir():
            root = local.resolve()
        else:
            raise FileNotFoundError(
                "Set CHAINSAW_DATA to the local Chainsaw directory containing get_predictions.py and saved_models/."
            )
    weights = root / "saved_models" / "model_v3" / "weights.pt"
    if not (root / "get_predictions.py").is_file() or not weights.is_file():
        raise FileNotFoundError(
            f"Incomplete Chainsaw directory at {root}: expected get_predictions.py and saved_models/model_v3/weights.pt."
        )
    return root


def _resolve_stride(root: Path) -> str:
    env_stride = os.environ.get("STRIDE_EXE")
    if env_stride and Path(env_stride).is_file():
        return str(Path(env_stride).resolve())
    local_stride = root / "stride" / "stride"
    if local_stride.is_file() and os.access(local_stride, os.X_OK):
        return str(local_stride.resolve())
    which_stride = shutil.which("stride")
    if which_stride:
        return which_stride
    raise FileNotFoundError(
        "STRIDE executable not found. Compile stride in CHAINSAW_DATA/stride or set STRIDE_EXE."
    )


def _resolve_structure_path(pdb_path: str) -> Path:
    cand = Path(pdb_path).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"Structure file not found: {pdb_path}")


def _detect_format(text: str, structure_format: str) -> str:
    if structure_format in ("pdb", "cif"):
        return structure_format
    if structure_format != "auto":
        raise ValueError("structure_format must be 'auto', 'pdb', or 'cif'.")
    stripped = text.lstrip()
    if stripped.startswith("data_") or "_atom_site." in text:
        return "cif"
    return "pdb"


@lru_cache(maxsize=2)
def _load_model(
    root_str: str,
    device: str,
    remove_disordered_domain_threshold: float,
    min_ss_components: int,
    min_domain_length: int,
    post_process_domains: bool,
):
    root = Path(root_str)
    stride_bin = _resolve_stride(root)
    os.environ.setdefault("STRIDE_EXE", stride_bin)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)

    from src import constants
    from src.factories import pairwise_predictor
    from src.utils import common as common_utils

    constants.STRIDE_EXE = stride_bin
    model_dir = root / "saved_models" / "model_v3"
    config = common_utils.load_json(str(model_dir / "config.json"))
    feature_config = common_utils.load_json(str(model_dir / "feature_config.json"))
    config["learner"]["remove_disordered_domain_threshold"] = remove_disordered_domain_threshold
    config["learner"]["post_process_domains"] = post_process_domains
    config["learner"]["min_ss_components"] = min_ss_components
    config["learner"]["min_domain_length"] = min_domain_length
    config["learner"]["dist_transform_type"] = config["data"].get("dist_transform", "min_replace_inverse")
    config["learner"]["distance_denominator"] = config["data"].get("distance_denominator", None)

    learner = pairwise_predictor(
        config["learner"],
        force_cpu=(device == "cpu"),
        output_dir=str(model_dir),
    )
    learner.feature_config = feature_config
    learner.load_checkpoints()
    learner.eval()
    return learner, stride_bin


def _parse_domains(chopping: str | None, model_residues: list[Any]) -> list[dict[str, Any]]:
    if not chopping:
        return []
    label_to_idx = {str(r.res_label): int(r.index) for r in model_residues}
    domains: list[dict[str, Any]] = []
    for dom_idx, dom_str in enumerate(chopping.split(","), 1):
        segments = [seg for seg in dom_str.split("_") if seg]
        res_indices: set[int] = set()
        for seg in segments:
            parts = seg.rsplit("-", 1)
            if len(parts) == 2 and parts[0] in label_to_idx and parts[1] in label_to_idx:
                start_i = label_to_idx[parts[0]]
                end_i = label_to_idx[parts[1]]
                for pos in range(min(start_i, end_i), max(start_i, end_i) + 1):
                    res_indices.add(pos)
            elif seg in label_to_idx:
                res_indices.add(label_to_idx[seg])
        domains.append(
            {
                "domain_id": dom_idx,
                "range": dom_str,
                "segments": segments,
                "length": len(res_indices),
            }
        )
    return domains


def run(
    pdb_path: str | None = None,
    pdb_text: str | None = None,
    structure_format: str = "auto",
    chain: str | None = None,
    min_domain_length: int = 30,
    min_ss_components: int = 2,
    remove_disordered_domain_threshold: float = 0.35,
    post_process_domains: bool = True,
    device: str = "cpu",
) -> dict[str, Any]:
    """Run Chainsaw 3D protein domain segmentation on a PDB/mmCIF file or inline text."""
    if (pdb_path is None) == (pdb_text is None):
        raise ValueError("Provide exactly one of pdb_path or pdb_text.")
    if chain is not None:
        if not isinstance(chain, str) or not 1 <= len(chain.strip()) <= 4:
            raise ValueError("chain must be null or a 1 to 4 character chain identifier.")
        chain = chain.strip()
    if type(min_domain_length) is not int or not 1 <= min_domain_length <= 1000:
        raise ValueError("min_domain_length must be an integer between 1 and 1000.")
    if type(min_ss_components) is not int or not 0 <= min_ss_components <= 20:
        raise ValueError("min_ss_components must be an integer between 0 and 20.")
    if (
        type(remove_disordered_domain_threshold) not in (int, float)
        or not 0.0 <= float(remove_disordered_domain_threshold) <= 1.0
    ):
        raise ValueError("remove_disordered_domain_threshold must be between 0.0 and 1.0.")
    if type(post_process_domains) is not bool:
        raise ValueError("post_process_domains must be a boolean.")

    resolved_device = _resolve_device(device)
    root = _chainsaw_root()

    tmp_dir_ctx = None
    if pdb_path is not None:
        if not isinstance(pdb_path, str) or "\x00" in pdb_path:
            raise ValueError("pdb_path must be a valid file path string.")
        target_path = _resolve_structure_path(pdb_path)
        if target_path.suffix.lower() not in (".pdb", ".cif"):
            raise ValueError("pdb_path must have a .pdb or .cif extension.")
    else:
        if not isinstance(pdb_text, str) or not pdb_text.strip() or "\x00" in pdb_text:
            raise ValueError("Provide non-empty structure text without NUL bytes.")
        if len(pdb_text) > 10_000_000:
            raise ValueError("pdb_text must be up to 10,000,000 characters.")
        fmt = _detect_format(pdb_text, structure_format)
        tmp_dir_ctx = tempfile.TemporaryDirectory(prefix="chainsaw_")
        target_path = Path(tmp_dir_ctx.name) / f"input.{fmt}"
        target_path.write_text(pdb_text, encoding="utf-8")

    import torch

    try:
        with _LOCK:
            learner, stride_bin = _load_model(
                str(root),
                resolved_device,
                float(remove_disordered_domain_threshold),
                int(min_ss_components),
                int(min_domain_length),
                bool(post_process_domains),
            )
            from src import featurisers
            from src.domain_assignment.util import convert_domain_dict_strings
            from src.errors import StructureError

            try:
                model_structure = featurisers.get_model_structure(str(target_path))
                all_chains = [c.id for c in model_structure.get_chains()]
                if not all_chains:
                    raise ValueError("Structure contains no chains.")
                selected_chain = chain if chain is not None else all_chains[0]
                if selected_chain not in model_structure:
                    raise ValueError(
                        f"Chain '{selected_chain}' not found (available chains: {', '.join(all_chains)})."
                    )
                model_residues = featurisers.get_model_structure_residues(
                    model_structure, chain=selected_chain
                )
                res_label_by_idx = {int(r.index): str(r.res_label) for r in model_residues}
                seq = "".join(r.aa for r in model_residues)
                seq_md5 = hashlib.md5(seq.encode("utf-8")).hexdigest()

                x = featurisers.inference_time_create_features(
                    str(target_path),
                    feature_config=learner.feature_config,
                    chain=selected_chain,
                    renumber_pdbs=True,
                    stride_path=stride_bin,
                    model_structure=model_structure,
                    model_residues=model_residues,
                )
                with torch.inference_mode():
                    _, domain_dict, confidence = learner.predict(x)
            except StructureError as exc:
                raise ValueError(str(exc)) from exc
    finally:
        if tmp_dir_ctx is not None:
            tmp_dir_ctx.cleanup()

    domain_dict_1idx = [{k: [r + 1 for r in v] for k, v in d.items()} for d in domain_dict]
    names_str, bounds_str = convert_domain_dict_strings(domain_dict_1idx[0])
    conf_score = round(float(confidence[0]), 5)

    if names_str == "":
        chopping: str | None = None
    else:
        names = names_str.split("|")
        bounds = bounds_str.split("|")
        by_dom: dict[str, list[tuple[int, int]]] = {}
        for dom_id, seg_str in zip(names, bounds):
            s_idx, e_idx = seg_str.split("-")
            by_dom.setdefault(dom_id, []).append((int(s_idx), int(e_idx)))
        ordered_doms = sorted(by_dom.values(), key=lambda segs: segs[0][0])
        dom_choppings = []
        for segs in ordered_doms:
            dom_choppings.append(
                "_".join(f"{res_label_by_idx[s]}-{res_label_by_idx[e]}" for s, e in segs)
            )
        chopping = ",".join(dom_choppings) if dom_choppings else None

    domains = _parse_domains(chopping, model_residues)
    residue_ranges = [d["range"] for d in domains]

    return {
        "operation": "segment",
        "model": "Chainsaw-v3",
        "inference_executed": True,
        "device": resolved_device,
        "chain": selected_chain,
        "sequence_md5": seq_md5,
        "nres": len(seq),
        "ndom": len(domains),
        "chopping": chopping,
        "confidence": conf_score,
        "residue_ranges": residue_ranges,
        "domains": domains,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": "chainsaw", "result": run(**kwargs)}
    except (ValueError, FileNotFoundError, RuntimeError, TypeError, OSError) as exc:
        return {"ok": False, "tool": "chainsaw", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON request object.")
            response = call(**payload)
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "chainsaw", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
