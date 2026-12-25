"""Standalone GEMME (Global Epistatic Model for Predicting Mutational Effects) wrapper."""

from __future__ import annotations

import inspect
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL_ID = "gemme"
TOOL_DIR = Path(__file__).resolve().parent
_AA_SET = set("ACDEFGHIKLMNPQRSTVWY")
_AA_THREE = {
    "C": "CYS", "D": "ASP", "S": "SER", "Q": "GLN", "K": "LYS",
    "I": "ILE", "P": "PRO", "T": "THR", "F": "PHE", "N": "ASN",
    "G": "GLY", "H": "HIS", "L": "LEU", "R": "ARG", "W": "TRP",
    "A": "ALA", "V": "VAL", "E": "GLU", "Y": "TYR", "M": "MET",
}
_SINGLE_MUT_RE = re.compile(r"^([A-Z])([1-9][0-9]*)([A-Z])$")


def _resolve_gemme_assets() -> tuple[Path, Path]:
    """Resolve GEMME and JET2 directories from GEMME_DATA."""
    root = os.environ.get("GEMME_DATA")
    if not root:
        raise RuntimeError(
            "Set GEMME_DATA to the directory containing GEMME/ and JET2/."
        )
    base = Path(root).expanduser().resolve()
    candidates = [
        (base / "GEMME", base / "JET2"),
        (base / "opt" / "GEMME", base / "opt" / "JET2"),
        (base, base.parent / "JET2"),
    ]
    for gemme_dir, jet_dir in candidates:
        if (gemme_dir / "computePred.R").is_file() and (jet_dir / "jet" / "JET.class").is_file():
            return gemme_dir, jet_dir
        if (gemme_dir / "computePred.R").is_file() and (jet_dir / "jet").is_dir():
            return gemme_dir, jet_dir
    raise FileNotFoundError(
        f"Could not find GEMME/computePred.R and JET2/jet under GEMME_DATA={base}."
    )


def _resolve_binaries() -> tuple[str, str, str]:
    """Locate java, Rscript, and muscle binaries from active Python env or PATH."""
    py_bin = Path(sys.executable).resolve().parent
    search_path = f"{py_bin}{os.pathsep}{os.environ.get('PATH', '')}"
    java = shutil.which("java", path=search_path)
    rscript = shutil.which("Rscript", path=search_path)
    muscle = shutil.which("muscle", path=search_path)
    if not java:
        raise FileNotFoundError("java executable not found in environment or PATH.")
    if not rscript:
        raise FileNotFoundError("Rscript executable not found in environment or PATH.")
    if not muscle:
        raise FileNotFoundError("muscle executable not found in environment or PATH.")
    return java, rscript, muscle


def _resolve_msa_text(msa_path: str | None, msa_fasta: str | None) -> str:
    if msa_fasta is not None:
        if not isinstance(msa_fasta, str) or not msa_fasta.strip():
            raise ValueError("msa_fasta must be a non-empty FASTA alignment string.")
        if "\x00" in msa_fasta or len(msa_fasta) > 20_000_000:
            raise ValueError("Invalid msa_fasta payload.")
        return msa_fasta
    if msa_path is not None:
        if not isinstance(msa_path, str) or not msa_path.strip():
            raise ValueError("msa_path must be a non-empty file path.")
        cand = Path(msa_path).expanduser()
        if not cand.is_file() and not cand.is_absolute():
            rel = TOOL_DIR / cand
            if rel.is_file():
                cand = rel
        if not cand.is_file():
            raise FileNotFoundError(f"MSA FASTA file not found: {msa_path}")
        return cand.resolve().read_text(encoding="utf-8")
    raise ValueError("Provide either msa_path or msa_fasta.")


def _parse_msa(raw_fasta: str) -> tuple[str, str, list[tuple[str, str]]]:
    records: list[tuple[str, str]] = []
    header: str | None = None
    seq_parts: list[str] = []
    for line in raw_fasta.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(">"):
            if header is not None:
                records.append((header, "".join(seq_parts)))
            header = line[1:].strip() or f"seq_{len(records) + 1}"
            seq_parts = []
        else:
            if header is None:
                raise ValueError("MSA FASTA must start with a '>' header line.")
            seq_parts.append(line)
    if header is not None:
        records.append((header, "".join(seq_parts)))

    if len(records) < 2:
        raise ValueError("MSA must contain at least 2 aligned sequences (query + homologs).")

    query_header, query_raw = records[0]
    query_seq = query_raw.upper()
    if "-" in query_seq or "." in query_seq:
        raise ValueError("First sequence in the MSA (query) must be ungapped.")
    invalid_q = sorted(set(query_seq) - _AA_SET)
    if invalid_q:
        raise ValueError(f"Query sequence contains unsupported residues: {''.join(invalid_q)}.")

    aln_len = len(query_seq)
    for idx, (_, seq) in enumerate(records[1:], start=2):
        if len(seq) != aln_len:
            raise ValueError(
                f"Sequence {idx} length ({len(seq)}) does not match query length ({aln_len})."
            )

    prot_id = re.split(r"[^A-Za-z0-9]", query_header)[0] or "QUERY"
    return prot_id, query_seq, records


def _validate_mutations(
    mutations: list[str] | None, query_seq: str
) -> tuple[list[str], bool]:
    if mutations is None:
        return [], False
    if not isinstance(mutations, list) or not mutations:
        raise ValueError("mutations must be a non-empty list or null.")
    if len(mutations) > 500:
        raise ValueError("mutations list exceeds the limit of 500 entries.")

    normalized: list[str] = []
    has_combo = False
    for raw in mutations:
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError("Each mutation must be a non-empty string like 'S45G'.")
        parts = [p.strip().upper() for p in raw.split(",")]
        if len(parts) > 1:
            has_combo = True
        prev_pos = 0
        for part in parts:
            m = _SINGLE_MUT_RE.fullmatch(part)
            if not m:
                raise ValueError(f"Invalid mutation token {part!r} in {raw!r}.")
            wt, pos_str, mut = m.groups()
            pos = int(pos_str)
            if wt not in _AA_SET or mut not in _AA_SET:
                raise ValueError(f"Unsupported amino acid in mutation {raw!r}.")
            if pos > len(query_seq):
                raise ValueError(
                    f"Mutation {raw!r} position {pos} exceeds query length {len(query_seq)}."
                )
            if query_seq[pos - 1] != wt:
                raise ValueError(
                    f"Wild-type mismatch for {raw!r}: query has {query_seq[pos - 1]} at {pos}."
                )
            if wt == mut:
                raise ValueError(f"Mutation {raw!r} has identical wild-type and mutant residues.")
            if pos <= prev_pos:
                raise ValueError(
                    f"Combinatorial mutation {raw!r} positions must be strictly increasing."
                )
            prev_pos = pos
        normalized.append(",".join(parts))
    return normalized, has_combo


def _parse_r_matrix(path: Path) -> dict[str, list[float | None]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) < 2:
        raise RuntimeError(f"Unexpected empty R matrix file: {path.name}")
    matrix: dict[str, list[float | None]] = {}
    for line in lines[1:]:
        tokens = line.split()
        if not tokens:
            continue
        aa = tokens[0].strip('"').upper()
        vals: list[float | None] = []
        for tok in tokens[1:]:
            if tok == "NA":
                vals.append(None)
            else:
                val = float(tok)
                if not math.isfinite(val):
                    raise RuntimeError(f"Non-finite value in {path.name} for {aa}.")
                vals.append(val)
        matrix[aa] = vals
    return matrix


def _parse_r_vector(path: Path) -> dict[str, float]:
    lines = path.read_text(encoding="utf-8").splitlines()
    out: dict[str, float] = {}
    for line in lines[1:]:
        tokens = line.split()
        if len(tokens) < 2:
            continue
        key = tokens[0].strip('"').upper()
        val = float(tokens[1])
        if not math.isfinite(val):
            raise RuntimeError(f"Non-finite score for {key} in {path.name}.")
        out[key] = val
    return out


def _parse_conservation(
    cons_path: Path, pssm_path: Path, blosum62p_path: Path, query_seq: str
) -> list[dict]:
    lines = cons_path.read_text(encoding="utf-8").splitlines()
    rows: dict[str, list[str]] = {}
    for line in lines[1:]:
        tokens = line.split()
        if not tokens:
            continue
        metric = tokens[0].strip('"')
        rows[metric] = [tok.strip('"') for tok in tokens[1:]]

    def _to_float_list(vals: list[str]) -> list[float] | None:
        try:
            return [float(x) for x in vals]
        except ValueError:
            return None

    trace_vals = _to_float_list(rows["trace"])
    gap_vals = _to_float_list(rows["gap"])
    kl_vals = _to_float_list(rows["KL"])
    se_vals = _to_float_list(rows["SE"])

    # In selected-mutations mode, GEMME's computePred.R overwrites `res` with readMut()
    # after writing *_pssm.txt; recover exact SE/KL from *_pssm.txt + blosum62p.txt.
    if (kl_vals is None or se_vals is None) and pssm_path.is_file() and blosum62p_path.is_file():
        bgp_mat = _parse_r_matrix(blosum62p_path)
        aa_sorted = sorted(bgp_mat.keys())
        bg = [sum(float(v) for v in bgp_mat[a] if v is not None) for a in aa_sorted]
        pssm_mat = _parse_r_matrix(pssm_path)
        n_pos = len(query_seq)
        se_vals = []
        kl_vals = []
        for i in range(n_pos):
            freqs = [bg[j] * (2.0 ** (float(pssm_mat[a][i]) / 2.0)) for j, a in enumerate(aa_sorted)]
            se = -sum(f * math.log2(f) for f in freqs if f > 0.0)
            kl = sum(f * math.log2(f / bg[j]) for j, f in enumerate(freqs) if f > 0.0 and bg[j] > 0.0)
            se_vals.append(se)
            kl_vals.append(kl)

    if trace_vals is None or gap_vals is None or kl_vals is None or se_vals is None:
        raise RuntimeError(f"Failed to parse conservation metrics from {cons_path.name}.")

    n = len(query_seq)
    return [
        {
            "position": i + 1,
            "wild_type": query_seq[i],
            "jet_trace": float(trace_vals[i]),
            "kl_divergence": float(kl_vals[i]),
            "shannon_entropy": float(se_vals[i]),
            "gap_fraction": float(gap_vals[i]),
        }
        for i in range(n)
    ]


def run(
    msa_path: str | None = None,
    msa_fasta: str | None = None,
    mutations: list[str] | None = None,
    n_iter: int = 1,
    max_seqs: int = 20000,
) -> dict:
    """Predict mutational effects with GEMME (JET2 evolutionary trace + global epistasis).

    Args:
        msa_path: Path to aligned FASTA file (first sequence = ungapped query).
        msa_fasta: Inline FASTA alignment string (alternative to ``msa_path``).
        mutations: Optional list of single-site (``"S45G"``) or multi-site (``"S45G,I70V"``)
            substitutions. Omit (``None``) to return the full single-site mutational landscape.
        n_iter: Number of JET evolutionary trace iterations (1-10).
        max_seqs: Maximum sequences passed to JET conservation calculation (10-50000).

    Returns:
        Dictionary containing GEMME ``evol_combi``, ``evol_epi``, and ``evol_ind`` scores
        alongside per-position JET/entropy conservation metrics.
    """
    if type(n_iter) is not int or not 1 <= n_iter <= 10:
        raise ValueError("n_iter must be an integer between 1 and 10.")
    if type(max_seqs) is not int or not 10 <= max_seqs <= 50000:
        raise ValueError("max_seqs must be an integer between 10 and 50000.")

    raw_msa = _resolve_msa_text(msa_path, msa_fasta)
    prot_id, query_seq, records = _parse_msa(raw_msa)
    norm_muts, has_combo = _validate_mutations(mutations, query_seq)

    gemme_dir, jet_dir = _resolve_gemme_assets()
    java_bin, rscript_bin, muscle_bin = _resolve_binaries()

    with tempfile.TemporaryDirectory(prefix="gemme_") as tmpdir:
        tmp = Path(tmpdir)
        ali_file = tmp / "input_ali.fasta"
        # Clean headers slightly as GEMME's R script parses FASTA records
        ali_lines: list[str] = []
        for idx, (hdr, seq) in enumerate(records):
            clean_hdr = prot_id if idx == 0 else hdr.replace(" ", "_")
            ali_lines.append(f">{clean_hdr}")
            ali_lines.append(seq.upper())
        ali_file.write_text("\n".join(ali_lines) + "\n", encoding="utf-8")

        (tmp / f"{prot_id}.fasta").write_text(f">{prot_id}\n{query_seq}\n", encoding="utf-8")
        pdb_lines = [
            f"ATOM{i:7d}  CA  {_AA_THREE[aa]} A{(i if i <= 9999 else 1):4d}      43.524  70.381  46.465  1.00   0.0\n"
            for i, aa in enumerate(query_seq, start=1)
        ]
        (tmp / f"{prot_id}.pdb").write_text("".join(pdb_lines), encoding="utf-8")

        # Configure JET2 default.conf for local binaries and matrices
        conf_text = (gemme_dir / "default.conf").read_text(encoding="utf-8")
        conf_text = conf_text.replace("results\t\t5000", f"results\t\t{max_seqs}")
        conf_text = conf_text.replace("/usr/bin/muscle", muscle_bin)
        conf_text = conf_text.replace("/opt/JET2/matrix", str(jet_dir / "matrix"))
        (tmp / "default.conf").write_text(conf_text, encoding="utf-8")

        # JET input fasta capped to max_seqs + 1
        jet_records = records[: max_seqs + 1]
        jet_fasta_lines = [
            f">{(prot_id if idx == 0 else hdr.replace(' ', '_'))}\n{seq.upper()}\n"
            for idx, (hdr, seq) in enumerate(jet_records)
        ]
        (tmp / f"{prot_id}_A.fasta").write_text("".join(jet_fasta_lines), encoding="utf-8")

        env = os.environ.copy()
        env["GEMME_PATH"] = str(gemme_dir)
        env["JET_PATH"] = str(jet_dir)
        env["OPENBLAS_NUM_THREADS"] = "1"
        env["OMP_NUM_THREADS"] = "1"

        jet_cp = f"{jet_dir}{os.pathsep}{jet_dir / 'jet' / 'extLibs' / 'vecmath.jar'}"
        jet_cmd = [
            java_bin,
            "-Xmx4096m",
            "-cp",
            jet_cp,
            "jet.JET",
            "-c",
            "default.conf",
            "-i",
            f"{prot_id}.pdb",
            "-o",
            str(tmp),
            "-p",
            "J",
            "-r",
            "input",
            "-f",
            f"{prot_id}_A.fasta",
            "-d",
            "chain",
            "-n",
            str(n_iter),
        ]
        proc_jet = subprocess.run(
            jet_cmd, cwd=str(tmp), env=env, capture_output=True, text=True, check=False
        )
        jet_res_src = tmp / prot_id / f"{prot_id}_jet.res"
        if proc_jet.returncode != 0 or not jet_res_src.is_file():
            tail = (proc_jet.stderr or proc_jet.stdout or "").strip()[-1200:]
            raise RuntimeError(f"JET2 conservation step failed (exit {proc_jet.returncode}): {tail}")
        jet_res_src.rename(tmp / f"{prot_id}_jet.res")

        use_selected = has_combo
        if use_selected:
            mut_file = tmp / "mutations.txt"
            mut_file.write_text("\n".join(norm_muts) + "\n", encoding="utf-8")
            r_cmd = [
                rscript_bin,
                "--save",
                str(gemme_dir / "computePred.R"),
                prot_id,
                str(ali_file),
                "FALSE",
                str(mut_file),
            ]
        else:
            r_cmd = [
                rscript_bin,
                "--save",
                str(gemme_dir / "computePred.R"),
                prot_id,
                str(ali_file),
                "TRUE",
                "none",
            ]

        proc_r = subprocess.run(
            r_cmd, cwd=str(tmp), env=env, capture_output=True, text=True, check=False
        )
        combi_path = tmp / f"{prot_id}_normPred_evolCombi.txt"
        epi_path = tmp / f"{prot_id}_normPred_evolEpi.txt"
        ind_path = tmp / f"{prot_id}_normPred_evolInd.txt"
        cons_path = tmp / f"{prot_id}_conservation.txt"
        if proc_r.returncode != 0 or not combi_path.is_file():
            tail = (proc_r.stderr or proc_r.stdout or "").strip()[-1200:]
            raise RuntimeError(f"GEMME computePred.R failed (exit {proc_r.returncode}): {tail}")

        conservation = _parse_conservation(
            cons_path,
            tmp / f"{prot_id}_pssm.txt",
            gemme_dir / "blosum62p.txt",
            query_seq,
        )
        predictions: list[dict] = []

        if use_selected:
            combi_vec = _parse_r_vector(combi_path)
            epi_vec = _parse_r_vector(epi_path)
            ind_vec = _parse_r_vector(ind_path)
            for mut in norm_muts:
                predictions.append(
                    {
                        "mutation": mut,
                        "is_combinatorial": "," in mut,
                        "evol_combi": combi_vec[mut],
                        "evol_epi": epi_vec[mut],
                        "evol_ind": ind_vec[mut],
                    }
                )
            mode = "selected_mutations"
        else:
            combi_mat = _parse_r_matrix(combi_path)
            epi_mat = _parse_r_matrix(epi_path)
            ind_mat = _parse_r_matrix(ind_path)
            if norm_muts:
                for mut in norm_muts:
                    wt, pos_str, alt = _SINGLE_MUT_RE.fullmatch(mut).groups()
                    idx = int(pos_str) - 1
                    predictions.append(
                        {
                            "mutation": mut,
                            "is_combinatorial": False,
                            "evol_combi": float(combi_mat[alt][idx]),
                            "evol_epi": float(epi_mat[alt][idx]),
                            "evol_ind": float(ind_mat[alt][idx]),
                        }
                    )
                mode = "selected_mutations"
            else:
                aa_order = sorted(_AA_SET)
                for idx, wt in enumerate(query_seq):
                    for alt in aa_order:
                        if alt == wt:
                            continue
                        predictions.append(
                            {
                                "mutation": f"{wt}{idx + 1}{alt}",
                                "is_combinatorial": False,
                                "evol_combi": float(combi_mat[alt][idx]),
                                "evol_epi": float(epi_mat[alt][idx]),
                                "evol_ind": float(ind_mat[alt][idx]),
                            }
                        )
                mode = "full_landscape"

    return {
        "model": "GEMME (JET2 + Global Epistasis)",
        "mode": mode,
        "query_id": prot_id,
        "sequence_length": len(query_seq),
        "msa_depth": len(records),
        "n_iter": n_iter,
        "predictions": predictions,
        "conservation": conservation,
        "score_semantics": (
            "Normalized GEMME mutational effect scores (evol_combi combines global epistatic "
            "distance evol_epi and site-frequency independent evol_ind); values near 0 indicate "
            "neutral/tolerated substitutions and more negative values indicate deleterious effects."
        ),
    }


def call(
    msa_path: str | None = None,
    msa_fasta: str | None = None,
    mutations: list[str] | None = None,
    n_iter: int = 1,
    max_seqs: int = 20000,
) -> dict:
    """Envelope wrapper around :func:`run` for MCP/CLI JSON dispatch."""
    try:
        result = run(
            msa_path=msa_path,
            msa_fasta=msa_fasta,
            mutations=mutations,
            n_iter=n_iter,
            max_seqs=max_seqs,
        )
        return {"ok": True, "tool": TOOL_ID, "result": result}
    except Exception as exc:
        return {
            "ok": False,
            "tool": TOOL_ID,
            "error": {
                "type": type(exc).__name__,
                "message": str(exc),
            },
        }


assert tuple(inspect.signature(call).parameters.values()) == tuple(
    inspect.signature(run).parameters.values()
)


if __name__ == "__main__":
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("Input JSON must be an object.")
        response = call(**payload)
    except Exception as exc:
        response = {
            "ok": False,
            "tool": TOOL_ID,
            "error": {
                "type": type(exc).__name__,
                "message": str(exc),
            },
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
