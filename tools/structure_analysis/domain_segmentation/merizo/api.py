"""Local Merizo 3D protein domain segmentation wrapper."""

from __future__ import annotations

import json
import os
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


def _merizo_root() -> Path:
    env_root = os.environ.get("MERIZO_DATA")
    if env_root:
        root = Path(env_root).expanduser().resolve()
    else:
        local = TOOL_DIR / "data"
        if local.is_dir():
            root = local.resolve()
        else:
            raise FileNotFoundError(
                "Set MERIZO_DATA to the local Merizo directory containing predict.py and weights/."
            )
    if not (root / "predict.py").is_file() or not (root / "weights").is_dir():
        raise FileNotFoundError(
            f"Incomplete Merizo directory at {root}: expected predict.py and weights/."
        )
    return root


def _resolve_pdb_path(pdb_path: str) -> Path:
    cand = Path(pdb_path).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"PDB file not found: {pdb_path}")


def _validate_pdb_text_and_chain(pdb_text: str, chain: str) -> None:
    if not pdb_text.strip() or "\x00" in pdb_text:
        raise ValueError("Provide valid non-empty PDB text without NUL bytes.")
    has_atom = False
    chains_seen: set[str] = set()
    for line in pdb_text.splitlines():
        if line.startswith("ATOM  ") or line.startswith("HETATM"):
            has_atom = True
            if len(line) >= 22:
                ch = line[20:22].strip()
                if ch:
                    chains_seen.add(ch)
        elif line.startswith("ENDMDL"):
            break
    if not has_atom:
        raise ValueError("PDB input contains no ATOM coordinate records.")
    if chain not in chains_seen:
        available = ", ".join(sorted(chains_seen)) or "none"
        raise ValueError(
            f"Chain '{chain}' was not found in the first PDB model (available chains: {available})."
        )


@lru_cache(maxsize=2)
def _load_network(root_str: str, device: str):
    import torch

    root = Path(root_str)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    from model.network import Merizo
    from predict import read_split_weight_files

    weights_dir = root / "weights"
    if not any(weights_dir.glob("*.pt")):
        raise FileNotFoundError(f"No .pt weight files found in {weights_dir}.")
    network = Merizo().to(device)
    state = read_split_weight_files(str(weights_dir))
    network.load_state_dict(state, strict=True)
    network.eval()
    return network


def _summarize_domains(domain_ids, ri, conf_res, return_indices: bool) -> tuple[list[dict[str, Any]], str | None, list[dict[str, Any]] | None]:
    from itertools import groupby
    from operator import itemgetter
    from natsort import natsorted

    dom_ids_list = domain_ids.long().cpu().tolist()
    ri_list = ri[0].long().cpu().tolist()
    conf_list = conf_res.detach().cpu().tolist()

    raw_domains: list[dict[str, Any]] = []
    seen_ids: list[int] = []
    for d in dom_ids_list:
        if d != 0 and d not in seen_ids:
            seen_ids.append(d)

    for d in seen_ids:
        positions = [idx for idx, val in enumerate(dom_ids_list) if val == d]
        res_nums = [ri_list[idx] for idx in positions]
        confs = [conf_list[idx] for idx in positions]
        segments: list[str] = []
        for _, grp in groupby(enumerate(res_nums), lambda ix: ix[0] - ix[1]):
            consecs = list(map(itemgetter(1), grp))
            if len(consecs) > 1:
                segments.append(f"{consecs[0]}-{consecs[-1]}")
            else:
                segments.append(str(consecs[0]))
        dom_range = "_".join(segments)
        raw_domains.append(
            {
                "raw_id": d,
                "range": dom_range,
                "segments": segments,
                "length": len(positions),
                "piou": round(sum(confs) / len(confs), 5),
            }
        )

    ordered = natsorted(raw_domains, key=lambda item: item["range"])
    id_remap = {item["raw_id"]: idx + 1 for idx, item in enumerate(ordered)}
    domains = [
        {
            "domain_id": idx + 1,
            "range": item["range"],
            "segments": item["segments"],
            "length": item["length"],
            "piou": item["piou"],
        }
        for idx, item in enumerate(ordered)
    ]
    chopping = ",".join(d["range"] for d in domains) if domains else None

    residue_indices = None
    if return_indices:
        residue_indices = [
            {
                "residue_number": int(res_num),
                "domain_id": int(id_remap.get(dom_val, 0)),
                "confidence": round(float(conf_val), 5),
            }
            for res_num, dom_val, conf_val in zip(ri_list, dom_ids_list, conf_list)
        ]

    return domains, chopping, residue_indices


def run(
    pdb_path: str | None = None,
    pdb_text: str | None = None,
    chain: str = "A",
    length_cutoff: int = 200,
    iterate: bool = False,
    max_iterations: int = 3,
    return_indices: bool = False,
    device: str = "cpu",
) -> dict[str, Any]:
    """Run Merizo 3D domain segmentation on a PDB file or inline PDB text."""
    if (pdb_path is None) == (pdb_text is None):
        raise ValueError("Provide exactly one of pdb_path or pdb_text.")
    if not isinstance(chain, str) or not 1 <= len(chain.strip()) <= 4:
        raise ValueError("chain must be a 1 to 4 character chain identifier.")
    chain = chain.strip()
    if type(length_cutoff) is not int or not 50 <= length_cutoff <= 2000:
        raise ValueError("length_cutoff must be an integer between 50 and 2000.")
    if type(iterate) is not bool:
        raise ValueError("iterate must be a boolean.")
    if type(max_iterations) is not int or not 1 <= max_iterations <= 10:
        raise ValueError("max_iterations must be an integer between 1 and 10.")
    if type(return_indices) is not bool:
        raise ValueError("return_indices must be a boolean.")

    resolved_device = _resolve_device(device)
    root = _merizo_root()

    if pdb_path is not None:
        if not isinstance(pdb_path, str) or "\x00" in pdb_path:
            raise ValueError("pdb_path must be a valid file path string.")
        src = _resolve_pdb_path(pdb_path)
        content = src.read_text(encoding="utf-8", errors="replace")
        _validate_pdb_text_and_chain(content, chain)
        tmp_dir_ctx = None
        target_pdb = src
    else:
        if not isinstance(pdb_text, str) or len(pdb_text) > 10_000_000:
            raise ValueError("pdb_text must be a string up to 10,000,000 characters.")
        _validate_pdb_text_and_chain(pdb_text, chain)
        tmp_dir_ctx = tempfile.TemporaryDirectory(prefix="merizo_")
        target_pdb = Path(tmp_dir_ctx.name) / "input.pdb"
        target_pdb.write_text(pdb_text, encoding="utf-8")

    import torch

    try:
        with _LOCK:
            network = _load_network(str(root), resolved_device)
            import predict as merizo_predict

            prev_dom_ave = merizo_predict.DOM_AVE
            merizo_predict.DOM_AVE = length_cutoff
            try:
                with torch.inference_mode():
                    features = merizo_predict.segment(
                        pdb_path=str(target_pdb),
                        network=network,
                        device=torch.device(resolved_device),
                        length_conditional_iterate=False,
                        iterate=iterate,
                        max_iterations=max_iterations,
                        shuffle_indices=False,
                        pdb_chain=chain,
                    )
            finally:
                merizo_predict.DOM_AVE = prev_dom_ave
    finally:
        if tmp_dir_ctx is not None:
            tmp_dir_ctx.cleanup()

    domains, chopping, residue_indices = _summarize_domains(
        features["domain_ids"],
        features["ri"],
        features["conf_res"],
        return_indices=return_indices,
    )
    nres = int(features["nres"])
    nres_domain = int(features["domain_ids"].count_nonzero().item())
    nres_ndr = nres - nres_domain

    return {
        "operation": "segment",
        "model": "Merizo",
        "inference_executed": True,
        "device": resolved_device,
        "chain": chain,
        "nres": nres,
        "nres_domain": nres_domain,
        "nres_ndr": nres_ndr,
        "ndom": len(domains),
        "chopping": chopping,
        "piou": round(float(features["conf_global"].item()), 5),
        "domain_lengths": [d["length"] for d in domains],
        "domains": domains,
        "residue_indices": residue_indices,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": "merizo", "result": run(**kwargs)}
    except (ValueError, FileNotFoundError, RuntimeError, TypeError, OSError) as exc:
        return {"ok": False, "tool": "merizo", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON request object.")
            response = call(**payload)
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "merizo", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
