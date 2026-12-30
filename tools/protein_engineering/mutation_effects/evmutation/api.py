"""Standalone EVmutation API backed by the debbiemarkslab/plmc C/OpenMP Potts model binary."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "evmutation"
_DEFAULT_PLMC_BIN = TOOL_DIR / "bin" / "plmc"


@dataclass
class PlmcParams:
    """Parsed binary parameter file produced by debbiemarkslab/plmc."""

    length: int
    alphabet_size: int
    num_seqs: int
    num_invalid_seqs: int
    num_iter: int
    theta: float
    lambda_h: float
    lambda_j: float
    lambda_group: float
    n_eff: float
    alphabet: str
    weights: np.ndarray
    target_seq: str
    offset_map: np.ndarray
    fi: np.ndarray  # (L, q)
    hi: np.ndarray  # (L, q)
    jij: np.ndarray  # (L, L, q, q)

    @property
    def aa_to_idx(self) -> dict[str, int]:
        return {ch: idx for idx, ch in enumerate(self.alphabet)}

    @property
    def pos_to_idx(self) -> dict[int, int]:
        return {int(pos): idx for idx, pos in enumerate(self.offset_map)}


def _resolve_plmc_binary(explicit_path: str | None = None) -> Path:
    if explicit_path:
        cand = Path(explicit_path)
        if cand.is_file() and os.access(cand, os.X_OK):
            return cand
        raise RuntimeError(f"Specified PLMC binary is not executable or does not exist: {cand}")

    candidates: list[Path] = []
    env_bin = os.environ.get("PLMC_BIN")
    if env_bin:
        candidates.append(Path(env_bin))
    candidates.append(_DEFAULT_PLMC_BIN)
    on_path = shutil.which("plmc")
    if on_path:
        candidates.append(Path(on_path))

    for cand in candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            return cand
    raise RuntimeError(
        "PLMC binary not found. Build debbiemarkslab/plmc with ./install.sh "
        f"(expected executable at {_DEFAULT_PLMC_BIN} or set PLMC_BIN)."
    )


def read_plmc_params(param_path: str | Path) -> PlmcParams:
    """Read a binary .params file emitted by debbiemarkslab/plmc."""
    path = Path(param_path)
    if not path.is_file():
        raise FileNotFoundError(f"PLMC params file not found: {path}")

    with path.open("rb") as fh:
        header_ints = fh.read(20)
        if len(header_ints) != 20:
            raise ValueError(f"Truncated PLMC params header in {path}")
        length, q, num_seqs, num_invalid, num_iter = struct.unpack("<5i", header_ints)

        header_floats = fh.read(20)
        if len(header_floats) != 20:
            raise ValueError(f"Truncated PLMC params hyperparameters in {path}")
        theta, lambda_h, lambda_j, lambda_group, n_eff = struct.unpack("<5f", header_floats)

        alphabet_bytes = fh.read(q)
        if len(alphabet_bytes) != q:
            raise ValueError(f"Truncated PLMC alphabet in {path}")
        alphabet = alphabet_bytes.decode("ascii")

        n_total_seqs = num_seqs + num_invalid
        weights = np.fromfile(fh, dtype=np.float32, count=n_total_seqs)
        if weights.size != n_total_seqs:
            raise ValueError(f"Truncated PLMC weights in {path}")

        target_bytes = fh.read(length)
        if len(target_bytes) != length:
            raise ValueError(f"Truncated PLMC target sequence in {path}")
        target_seq = target_bytes.decode("ascii")

        offset_map = np.fromfile(fh, dtype=np.int32, count=length)
        if offset_map.size != length:
            raise ValueError(f"Truncated PLMC offset map in {path}")

        fi = np.fromfile(fh, dtype=np.float32, count=length * q)
        if fi.size != length * q:
            raise ValueError(f"Truncated PLMC single-site marginals fi in {path}")
        fi = fi.reshape((length, q))

        hi = np.fromfile(fh, dtype=np.float32, count=length * q)
        if hi.size != length * q:
            raise ValueError(f"Truncated PLMC single-site fields hi in {path}")
        hi = hi.reshape((length, q))

        n_pairs = length * (length - 1) // 2
        block_size = n_pairs * q * q
        # Skip pairwise marginals fij (block 17)
        fij_bytes = block_size * 4
        fh.seek(fij_bytes, os.SEEK_CUR)

        eij_flat = np.fromfile(fh, dtype=np.float32, count=block_size)
        if eij_flat.size != block_size:
            raise ValueError(f"Truncated PLMC pairwise couplings eij in {path}")

    jij = np.zeros((length, length, q, q), dtype=np.float32)
    if n_pairs > 0:
        eij_blocks = eij_flat.reshape((n_pairs, q, q))
        idx = 0
        for i in range(length - 1):
            for j in range(i + 1, length):
                block = eij_blocks[idx]
                jij[i, j] = block
                jij[j, i] = block.T
                idx += 1

    return PlmcParams(
        length=length,
        alphabet_size=q,
        num_seqs=num_seqs,
        num_invalid_seqs=num_invalid,
        num_iter=num_iter,
        theta=float(theta),
        lambda_h=float(lambda_h),
        lambda_j=float(lambda_j),
        lambda_group=float(lambda_group),
        n_eff=float(n_eff),
        alphabet=alphabet,
        weights=weights,
        target_seq=target_seq,
        offset_map=offset_map,
        fi=fi,
        hi=hi,
        jij=jij,
    )


def _parse_fasta_records(msa_text: str) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    header = ""
    buf: list[str] = []
    for raw in msa_text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(">"):
            if header or buf:
                records.append((header, "".join(buf)))
            header = line[1:].strip()
            buf = []
        else:
            buf.append(line)
    if header or buf:
        records.append((header, "".join(buf)))
    return records


def _single_mutant_delta_e(
    params: PlmcParams,
    pos_idx: int,
    wt_idx: int,
    mut_idx: int,
    wt_indices: np.ndarray,
) -> float:
    """Compute exact Potts Hamiltonian change for a single substitution."""
    delta_h = float(params.hi[pos_idx, mut_idx] - params.hi[pos_idx, wt_idx])
    j_slice = params.jij[pos_idx]  # (L, q, q)
    # Sum J_{pos, k}(mut, wt_k) - J_{pos, k}(wt, wt_k) over all k != pos
    other_idx = np.arange(params.length)
    delta_j = float(
        np.sum(j_slice[other_idx, mut_idx, wt_indices] - j_slice[other_idx, wt_idx, wt_indices])
    )
    return delta_h + delta_j


def _independent_delta_e(
    params: PlmcParams,
    pos_idx: int,
    wt_idx: int,
    mut_idx: int,
    pseudocount: float = 1e-6,
) -> float:
    """Compute site-independent log-odds score from PLMC weighted marginals fi."""
    f_mut = max(float(params.fi[pos_idx, mut_idx]), pseudocount)
    f_wt = max(float(params.fi[pos_idx, wt_idx]), pseudocount)
    return math.log(f_mut / f_wt)


def _parse_mutation_spec(
    spec: str,
    params: PlmcParams,
) -> list[tuple[int, int, int, int, str, str]]:
    """Parse single or multi-mutation spec (e.g. 'A1G' or 'A1G:L10M')."""
    if not isinstance(spec, str) or not spec.strip():
        raise ValueError(f"Invalid empty mutation specification: {spec!r}")
    parts = [p.strip().upper() for p in re.split(r"[,:;+\s]+", spec.strip()) if p.strip()]
    if not parts:
        raise ValueError(f"No mutation tokens found in {spec!r}")

    aa_to_idx = params.aa_to_idx
    pos_to_idx = params.pos_to_idx
    parsed: list[tuple[int, int, int, int, str, str]] = []
    seen_pos: set[int] = set()

    for token in parts:
        match = re.match(r"^([A-Z-])(\d+)([A-Z-])$", token)
        if not match:
            raise ValueError(f"Invalid mutation token {token!r}; expected e.g. 'A42G' or 'A42G:L10M'.")
        wt_aa, pos_1, mut_aa = match.group(1), int(match.group(2)), match.group(3)
        if pos_1 not in pos_to_idx:
            raise ValueError(
                f"Residue position {pos_1} is not in the model offset map "
                f"({int(params.offset_map[0])}..{int(params.offset_map[-1])})."
            )
        pos_idx = pos_to_idx[pos_1]
        if pos_idx in seen_pos:
            raise ValueError(f"Duplicate residue position {pos_1} in mutation specification {spec!r}.")
        seen_pos.add(pos_idx)

        model_wt = params.target_seq[pos_idx].upper()
        if wt_aa != model_wt:
            raise ValueError(
                f"Wild-type mismatch at position {pos_1}: requested '{wt_aa}', model target has '{model_wt}'."
            )
        if wt_aa not in aa_to_idx:
            raise ValueError(f"Wild-type residue '{wt_aa}' not in PLMC alphabet '{params.alphabet}'.")
        if mut_aa not in aa_to_idx:
            raise ValueError(f"Mutant residue '{mut_aa}' not in PLMC alphabet '{params.alphabet}'.")

        parsed.append((pos_idx, pos_1, aa_to_idx[wt_aa], aa_to_idx[mut_aa], wt_aa, mut_aa))
    return parsed


def _score_mutation(
    spec: str,
    params: PlmcParams,
    wt_indices: np.ndarray,
) -> dict[str, Any]:
    parsed = _parse_mutation_spec(spec, params)
    single_terms: dict[str, float] = {}
    delta_e_sum_singles = 0.0
    delta_e_ind = 0.0

    for pos_idx, pos_1, wt_idx, mut_idx, wt_aa, mut_aa in parsed:
        de_i = _single_mutant_delta_e(params, pos_idx, wt_idx, mut_idx, wt_indices)
        single_terms[f"{wt_aa}{pos_1}{mut_aa}"] = round(de_i, 6)
        delta_e_sum_singles += de_i
        delta_e_ind += _independent_delta_e(params, pos_idx, wt_idx, mut_idx)

    epistasis = 0.0
    pairwise_epistasis: list[dict[str, Any]] = []
    for i in range(len(parsed)):
        p1, pos1, w1, m1, wa1, ma1 = parsed[i]
        for j in range(i + 1, len(parsed)):
            p2, pos2, w2, m2, wa2, ma2 = parsed[j]
            dd_e = float(
                params.jij[p1, p2, m1, m2]
                - params.jij[p1, p2, m1, w2]
                - params.jij[p1, p2, w1, m2]
                + params.jij[p1, p2, w1, w2]
            )
            epistasis += dd_e
            pairwise_epistasis.append(
                {
                    "pair": f"{wa1}{pos1}{ma1}:{wa2}{pos2}{ma2}",
                    "epistatic_coupling_delta_e": round(dd_e, 6),
                }
            )

    delta_e_total = delta_e_sum_singles + epistasis
    return {
        "mutation": spec.strip(),
        "n_mutations": len(parsed),
        "delta_e": round(delta_e_total, 6),
        "delta_e_additive_singles": round(delta_e_sum_singles, 6),
        "delta_e_epistasis": round(epistasis, 6),
        "delta_e_independent": round(delta_e_ind, 6),
        "single_contributions": single_terms,
        "pairwise_epistasis": pairwise_epistasis,
    }


def _top_coupled_pairs(params: PlmcParams, top_k: int = 10) -> list[dict[str, Any]]:
    """Compute APC-corrected Frobenius norm coupling scores between non-gap states."""
    length = params.length
    if length < 2 or top_k <= 0:
        return []
    # Exclude gap character if present in Frobenius norm (standard EVcouplings convention)
    non_gap = [idx for idx, ch in enumerate(params.alphabet) if ch != "-"]
    j_sub = params.jij[:, :, non_gap, :][:, :, :, non_gap]
    fn = np.sqrt(np.sum(j_sub * j_sub, axis=(2, 3)))
    np.fill_diagonal(fn, 0.0)

    row_mean = np.sum(fn, axis=1) / max(length - 1, 1)
    overall_mean = float(np.sum(fn) / max(length * (length - 1), 1))
    if overall_mean > 0.0:
        apc = fn - np.outer(row_mean, row_mean) / overall_mean
    else:
        apc = fn

    pairs: list[tuple[float, int, int]] = []
    for i in range(length - 1):
        for j in range(i + 1, length):
            pairs.append((float(apc[i, j]), i, j))
    pairs.sort(key=lambda x: -x[0])

    out: list[dict[str, Any]] = []
    for score, i, j in pairs[:top_k]:
        out.append(
            {
                "pos_i": int(params.offset_map[i]),
                "aa_i": params.target_seq[i],
                "pos_j": int(params.offset_map[j]),
                "aa_j": params.target_seq[j],
                "cn_score": round(score, 6),
            }
        )
    return out


def _fit_plmc(
    msa_file: Path,
    params_out: Path,
    couplings_out: Path | None,
    plmc_bin: Path,
    theta: float,
    lambda_h: float,
    lambda_e: float,
    lambda_group: float,
    max_iter: int,
    ncores: int,
    focus: str | None,
    gap_ignore: bool,
    alphabet: str | None,
) -> subprocess.CompletedProcess[str]:
    cmd = [
        str(plmc_bin),
        "-o",
        str(params_out),
        "-t",
        str(theta),
        "-lh",
        str(lambda_h),
        "-le",
        str(lambda_e),
        "-m",
        str(max_iter),
        "-n",
        str(ncores),
    ]
    if lambda_group > 0.0:
        cmd.extend(["-lg", str(lambda_group)])
    if couplings_out is not None:
        cmd.extend(["-c", str(couplings_out)])
    if focus:
        cmd.extend(["-f", focus])
    if gap_ignore:
        cmd.append("-g")
    if alphabet:
        cmd.extend(["-a", alphabet])
    cmd.append(str(msa_file))

    proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"plmc exited with code {proc.returncode}.\n"
            f"Command: {' '.join(cmd)}\n"
            f"Stderr: {proc.stderr.strip()}\n"
            f"Stdout: {proc.stdout.strip()}"
        )
    if not params_out.is_file():
        raise RuntimeError(f"plmc finished cleanly but did not write expected params file: {params_out}")
    return proc


def run(
    msa_text: str | None = None,
    msa_path: str | None = None,
    params_path: str | None = None,
    save_params_path: str | None = None,
    save_couplings_path: str | None = None,
    mutations: list[str] | None = None,
    focus: str | None = None,
    theta: float = 0.2,
    lambda_h: float = 0.01,
    lambda_e: float = 16.0,
    lambda_group: float = 0.0,
    max_iter: int = 100,
    ncores: int = 4,
    gap_ignore: bool = False,
    alphabet: str | None = None,
    top_couplings: int = 10,
    plmc_bin: str | None = None,
) -> dict[str, Any]:
    """Fit a PLMC Potts model on an MSA or load a pre-fitted .params file and score single/double mutations.

    Args:
        msa_text: Inline FASTA/A2M multiple sequence alignment text.
        msa_path: Path to an MSA FASTA/A2M file.
        params_path: Path to a pre-fitted PLMC binary ``.params`` file (skips fitting).
        save_params_path: Optional path to persist the fitted ``.params`` binary file.
        save_couplings_path: Optional path to persist the PLMC text couplings file.
        mutations: List of mutation strings (e.g. ``["A1G", "L10M", "A1G:L10M"]``).
        focus: Optional focus sequence header ID passed to ``plmc -f``.
        theta: Sequence reweighting divergence threshold (0 < theta < 1).
        lambda_h: L2 regularization strength for single-site fields h_i.
        lambda_e: L2 regularization strength for pairwise couplings J_ij.
        lambda_group: Optional group L1 regularization strength for couplings.
        max_iter: Maximum L-BFGS iterations for ``plmc``.
        ncores: Number of OpenMP threads for ``plmc``.
        gap_ignore: Pass ``-g`` to ``plmc`` to ignore gaps in likelihood.
        alphabet: Optional custom alphabet string for ``plmc -a``.
        top_couplings: Number of top APC-corrected coupled residue pairs to return.
        plmc_bin: Optional explicit path to the ``plmc`` executable.

    Returns:
        Structured dictionary with model metadata, exact Potts ΔE and epistatic coupling scores, and top couplings.
    """
    if not (0.0 < float(theta) < 1.0):
        raise ValueError(f"theta must satisfy 0 < theta < 1, got {theta}.")
    if max_iter < 1:
        raise ValueError(f"max_iter must be >= 1, got {max_iter}.")
    if ncores < 1:
        raise ValueError(f"ncores must be >= 1, got {ncores}.")

    source_mode = ""
    params: PlmcParams
    resolved_bin: str | None = None

    if params_path:
        source_mode = "pretrained_params"
        params = read_plmc_params(params_path)
    else:
        if not msa_text and not msa_path:
            raise ValueError("Provide either 'params_path', 'msa_path', or 'msa_text'.")
        binary = _resolve_plmc_binary(plmc_bin)
        resolved_bin = str(binary)
        source_mode = "plmc_fit"

        with tempfile.TemporaryDirectory(prefix="evmutation_plmc_") as tmp_dir:
            tmp = Path(tmp_dir)
            if msa_path:
                src_msa = Path(msa_path)
                if not src_msa.is_file():
                    raise FileNotFoundError(f"MSA file not found: {src_msa}")
                msa_file = src_msa
                records = _parse_fasta_records(src_msa.read_text(encoding="utf-8"))
                if len(records) < 2:
                    raise ValueError("MSA file must contain at least 2 aligned FASTA sequences.")
            else:
                records = _parse_fasta_records(msa_text or "")
                if len(records) < 2:
                    raise ValueError("msa_text must contain at least 2 aligned FASTA sequences.")
                msa_file = tmp / "input.fasta"
                msa_file.write_text(msa_text or "", encoding="utf-8")

            effective_focus = focus
            if not effective_focus and records[0][0]:
                effective_focus = records[0][0].split()[0]

            params_out = Path(save_params_path) if save_params_path else (tmp / "model.params")
            params_out.parent.mkdir(parents=True, exist_ok=True)
            couplings_out: Path | None = None
            if save_couplings_path:
                couplings_out = Path(save_couplings_path)
                couplings_out.parent.mkdir(parents=True, exist_ok=True)

            _fit_plmc(
                msa_file=msa_file,
                params_out=params_out,
                couplings_out=couplings_out,
                plmc_bin=binary,
                theta=float(theta),
                lambda_h=float(lambda_h),
                lambda_e=float(lambda_e),
                lambda_group=float(lambda_group),
                max_iter=int(max_iter),
                ncores=int(ncores),
                focus=effective_focus,
                gap_ignore=bool(gap_ignore),
                alphabet=alphabet,
            )
            params = read_plmc_params(params_out)

    aa_to_idx = params.aa_to_idx
    wt_indices = np.array([aa_to_idx[ch] for ch in params.target_seq], dtype=np.int32)

    scores: list[dict[str, Any]] = []
    if mutations:
        for spec in mutations:
            scores.append(_score_mutation(spec, params, wt_indices))
    else:
        # Score top beneficial single-site substitutions across up to the first 50 non-gap sites
        candidates: list[dict[str, Any]] = []
        for pos_idx in range(min(params.length, 50)):
            wt_aa = params.target_seq[pos_idx]
            if wt_aa == "-":
                continue
            pos_1 = int(params.offset_map[pos_idx])
            wt_i = aa_to_idx[wt_aa]
            best_mut_aa = None
            best_de = float("-inf")
            for mut_aa in params.alphabet:
                if mut_aa == "-" or mut_aa == wt_aa:
                    continue
                de = _single_mutant_delta_e(params, pos_idx, wt_i, aa_to_idx[mut_aa], wt_indices)
                if de > best_de:
                    best_de = de
                    best_mut_aa = mut_aa
            if best_mut_aa is not None:
                candidates.append(_score_mutation(f"{wt_aa}{pos_1}{best_mut_aa}", params, wt_indices))
        candidates.sort(key=lambda r: -r["delta_e"])
        scores = candidates[:20]

    return {
        "tool": _TOOL_KEY,
        "backend": "debbiemarkslab/plmc",
        "source_mode": source_mode,
        "plmc_binary": resolved_bin,
        "alphabet": params.alphabet,
        "target_sequence": params.target_seq,
        "sequence_length": params.length,
        "num_seqs": params.num_seqs,
        "num_invalid_seqs": params.num_invalid_seqs,
        "n_eff": round(params.n_eff, 4),
        "theta": round(params.theta, 4),
        "lambda_h": round(params.lambda_h, 6),
        "lambda_j": round(params.lambda_j, 6),
        "max_iter": params.num_iter,
        "mutation_scores": scores,
        "top_coupled_pairs": _top_coupled_pairs(params, top_k=int(top_couplings)),
    }


def call(**kwargs: Any) -> dict[str, Any]:
    """Envelope wrapper returning ``{"ok": True, "tool": "evmutation", "result": ...}``."""
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_KEY, "error": f"{type(exc).__name__}: {exc}"}


def describe() -> dict[str, Any]:
    """Return the toolkit schema without invoking plmc or loading parameters."""
    schema_path = TOOL_DIR / "schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    payload = json.load(sys.stdin)
    print(json.dumps(run(**payload), indent=2, allow_nan=False))
