"""Foldseek structure search, parallel PDB/mmCIF fetch, and local pairwise comparison."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

FOLDSEEK_API_BASE = "https://search.foldseek.com/api"
DEFAULT_WEB_DATABASES = ("afdb50", "pdb100")
VALID_WEB_MODES = ("3diaa", "tmalign")
_UNIPROT_RE = re.compile(
    r"(?:[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2})"
)
_RETRYABLE_STATUSES = (429, 500, 502, 503, 504)


def _has_ca_atoms(text: str) -> bool:
    return any(
        line.startswith("ATOM  ") and line[12:16].strip() == "CA"
        for line in text.splitlines()
    )


def _file_has_structure_atoms(path: Path) -> bool:
    try:
        content = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    if path.suffix.lower() == ".cif":
        return "_atom_site." in content
    return _has_ca_atoms(content)


def _validate_pdb_text(text: str, name: str, max_chars: int = 500_000) -> None:
    if (
        not isinstance(text, str)
        or not text
        or len(text) > max_chars
        or not text.isascii()
        or "\x00" in text
        or not _has_ca_atoms(text)
    ):
        raise ValueError(
            f"{name} requires inline ASCII PDB text (<= {max_chars} chars) with CA ATOM records"
        )


def _make_session(retries: int = 3, proxy: str | None = None) -> Any:
    try:
        import requests
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
    except ImportError as exc:
        raise RuntimeError(
            "The 'requests' package is required for Foldseek web search and structure downloads."
        ) from exc

    session = requests.Session()
    if proxy:
        session.proxies.update({"http": proxy, "https": proxy})
    retry = Retry(
        total=retries,
        backoff_factor=0.5,
        status_forcelist=_RETRYABLE_STATUSES,
        allowed_methods=("GET",),
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://", HTTPAdapter(max_retries=retry))
    return session


def _extract_target_id(target: str) -> str:
    """Best-effort extraction of a PDB/AFDB identifier from a Foldseek hit target."""
    head = (target or "").split()[0]
    af_match = re.search(r"AF-([A-Z0-9]+)-F[0-9]+-model_v[0-9]+", head)
    if af_match:
        return af_match.group(1)
    pdb_match = re.match(r"([0-9][A-Za-z0-9]{3})(?:[-_][A-Za-z0-9.-]+)?_([A-Za-z0-9]+)", head)
    if pdb_match:
        return f"{pdb_match.group(1).lower()}{pdb_match.group(2)}"
    return head


def _parse_identifier(identifier: str) -> tuple[str, str, str, str]:
    """Parse a PDB ID (+ optional author chain) or UniProt/AFDB accession."""
    cleaned = str(identifier).strip()
    if cleaned.lower().endswith((".pdb", ".cif")):
        cleaned = cleaned[:-4]
    if not cleaned or not re.fullmatch(r"[A-Za-z0-9_-]+", cleaned):
        raise ValueError(f"Invalid structure identifier: {identifier!r}")
    af_match = re.fullmatch(r"AF[-_]([A-Z0-9]+)(?:-F[0-9]+-model_v[0-9]+)?", cleaned)
    if af_match:
        return cleaned, af_match.group(1), "A", "AFDB"
    if _UNIPROT_RE.fullmatch(cleaned):
        return cleaned, cleaned, "A", "AFDB"
    rcsb_match = re.fullmatch(r"([0-9][A-Za-z0-9]{3})([A-Za-z0-9]*)", cleaned)
    if rcsb_match:
        return cleaned, rcsb_match.group(1).lower(), rcsb_match.group(2) or "A", "RCSB"
    raise ValueError(
        f"Expected a PDB ID (with optional chain) or a UniProt/AFDB accession, got {identifier!r}"
    )


def _download_file(
    session: Any,
    url: str,
    destination: Path,
    timeout: float = 60.0,
) -> None:
    with session.get(url, stream=True, timeout=(min(10.0, timeout), timeout)) as resp:
        resp.raise_for_status()
        with open(destination, "wb") as handle:
            for chunk in resp.iter_content(chunk_size=65536):
                if chunk:
                    handle.write(chunk)


def _extract_chain_with_biotite(source: Path, destination: Path, chain_id: str) -> None:
    import biotite.structure.io as strucio

    structure = strucio.load_structure(str(source), model=1)
    selected = structure[structure.chain_id == chain_id]
    if len(selected) == 0:
        available = ", ".join(sorted(set(structure.chain_id)))
        raise ValueError(f"Chain {chain_id!r} is absent (available: {available})")
    if len(chain_id) > 1:
        selected.chain_id[:] = "A"
    strucio.save_structure(str(destination), selected)
    if not _file_has_structure_atoms(destination):
        raise ValueError(f"Chain {chain_id!r} contains no protein CA atoms")


def _fetch_one(
    identifier: str,
    output_dir: Path,
    fmt: str = "auto",
    extract_chain: bool = False,
    timeout: float = 60.0,
    retries: int = 3,
    proxy: str | None = None,
) -> str:
    clean_id, accession, chain_id, source_db = _parse_identifier(identifier)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Reuse valid cached output if present.
    for ext in (".pdb", ".cif"):
        existing = output_dir / f"{clean_id}{ext}"
        if existing.is_file() and _file_has_structure_atoms(existing):
            if fmt == "auto" or fmt == ext.lstrip("."):
                return str(existing)

    if source_db == "AFDB":
        if fmt == "cif":
            urls = [
                ("cif", f"https://alphafold.ebi.ac.uk/files/AF-{accession}-F1-model_v{v}.cif")
                for v in (6, 4, 3)
            ]
        else:
            urls = [
                ("pdb", f"https://alphafold.ebi.ac.uk/files/AF-{accession}-F1-model_v{v}.pdb")
                for v in (6, 4, 3)
            ]
    else:
        if fmt == "cif":
            formats: tuple[str, ...] = ("cif",)
        elif fmt == "pdb":
            formats = ("pdb",)
        else:
            formats = ("cif",) if (extract_chain and len(chain_id) > 1) else ("pdb", "cif")
        urls = [
            (suffix, f"https://files.rcsb.org/download/{accession}.{suffix}")
            for suffix in formats
        ]

    errors: list[str] = []
    with _make_session(retries=retries, proxy=proxy) as session:
        with tempfile.TemporaryDirectory(
            prefix=f".fetch_{clean_id}_", dir=output_dir
        ) as tmp_dir:
            for suffix, url in urls:
                tmp_src = Path(tmp_dir) / f"source.{suffix}"
                tmp_out = Path(tmp_dir) / "chain.pdb"
                try:
                    _download_file(session, url, tmp_src, timeout=timeout)
                    if extract_chain and source_db == "RCSB":
                        _extract_chain_with_biotite(tmp_src, tmp_out, chain_id)
                        out_file = output_dir / f"{clean_id}.pdb"
                        os.replace(tmp_out, out_file)
                    else:
                        if not _file_has_structure_atoms(tmp_src):
                            raise ValueError(f"Downloaded {suffix} file contains no atom records")
                        out_file = output_dir / f"{clean_id}.{suffix}"
                        os.replace(tmp_src, out_file)
                    return str(out_file)
                except Exception as exc:
                    errors.append(f"{suffix} ({url}): {exc}")
    raise RuntimeError(f"Could not fetch {clean_id}: {'; '.join(errors)}")


def _run_local_search(
    first: str,
    second: str,
    evalue: float = 0.01,
    threads: int = 1,
    timeout: int = 60,
) -> dict[str, Any]:
    """Compare two inline PDB structures with the local Foldseek binary."""
    if (
        not 1e-100 <= evalue <= 1000
        or type(threads) is not int
        or not 1 <= threads <= 8
        or type(timeout) is not int
        or not 1 <= timeout <= 300
    ):
        raise ValueError("Invalid E-value, thread count, or timeout")
    binary = shutil.which("foldseek")
    if not binary:
        raise FileNotFoundError(
            "Local foldseek binary not found on PATH. Install Foldseek or use operation='web_search'."
        )
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, text in [("first.pdb", first), ("second.pdb", second)]:
            _validate_pdb_text(text, name, max_chars=120_000)
            (root / name).write_text(text, encoding="ascii")
        cmd = [
            binary,
            "easy-search",
            "first.pdb",
            "second.pdb",
            "hits.tsv",
            "work",
            "--threads",
            str(threads),
            "--exhaustive-search",
            "1",
            "--alignment-type",
            "2",
            "-e",
            str(evalue),
            "--format-output",
            "query,target,alnlen,qtmscore,ttmscore,rmsd,evalue",
            "-v",
            "1",
        ]
        proc = subprocess.run(
            cmd, cwd=tmp, timeout=timeout, capture_output=True, text=True, check=False
        )
        if proc.returncode:
            raise RuntimeError(
                proc.stderr[-1000:] or proc.stdout[-1000:] or "Foldseek failed"
            )
        hits = []
        for line in (root / "hits.tsv").read_text(encoding="utf-8").splitlines():
            query, target, length, qtm, ttm, rmsd, expect = line.split("\t")
            if (
                not query
                or not target
                or int(length) < 1
                or not all(0 <= float(v) <= 1 for v in (qtm, ttm))
                or not all(0 <= float(v) < math.inf for v in (rmsd, expect))
            ):
                raise RuntimeError("Invalid Foldseek alignment")
            hits.append(
                {
                    "query": query,
                    "target": target,
                    "aligned_length": int(length),
                    "query_tm": float(qtm),
                    "target_tm": float(ttm),
                    "rmsd_angstrom": float(rmsd),
                    "evalue": float(expect),
                }
            )
        return {"operation": "local_search", "hits": hits}


def _normalize_web_hits(
    payload: dict[str, Any],
    max_hits: int,
    include_coords: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    hits: list[dict[str, Any]] = []
    db_counts: dict[str, int] = {}
    for db_block in payload.get("results") or []:
        db_name = db_block.get("db", "unknown")
        alignments = db_block.get("alignments") or []
        per_db = 0
        for query_group in alignments:
            if not isinstance(query_group, list):
                continue
            for raw in query_group:
                if not isinstance(raw, dict):
                    continue
                target = str(raw.get("target", ""))
                evalue = raw.get("eval")
                score = raw.get("score")
                entry: dict[str, Any] = {
                    "database": db_name,
                    "query": raw.get("query"),
                    "target": target,
                    "target_id": _extract_target_id(target),
                    "seq_id": raw.get("seqId"),
                    "aligned_length": raw.get("alnLength"),
                    "mismatches": raw.get("missmatches"),
                    "gaps_opened": raw.get("gapsopened"),
                    "q_start": raw.get("qStartPos"),
                    "q_end": raw.get("qEndPos"),
                    "t_start": raw.get("dbStartPos"),
                    "t_end": raw.get("dbEndPos"),
                    "q_len": raw.get("qLen"),
                    "t_len": raw.get("dbLen"),
                    "prob": raw.get("prob"),
                    "evalue": evalue,
                    "score": score,
                    "q_aln": raw.get("qAln"),
                    "t_aln": raw.get("dbAln"),
                }
                if include_coords and "tCa" in raw:
                    entry["t_ca"] = raw["tCa"]
                hits.append(entry)
                per_db += 1
        db_counts[db_name] = per_db

    hits.sort(
        key=lambda h: (
            float(h["evalue"]) if h.get("evalue") is not None else math.inf,
            -(float(h["score"]) if h.get("score") is not None else -math.inf),
        )
    )
    if max_hits > 0:
        hits = hits[:max_hits]
    return hits, db_counts


def _run_web_search(
    query_pdb: str | None = None,
    query_path: str | None = None,
    databases: list[str] | tuple[str, ...] | None = None,
    mode: str = "3diaa",
    max_hits: int = 50,
    poll_interval: float = 2.0,
    timeout: int = 180,
    include_coords: bool = False,
    api_base: str = FOLDSEEK_API_BASE,
    proxy: str | None = None,
) -> dict[str, Any]:
    """Submit a query PDB to the Foldseek Web API, poll until COMPLETE, and return ranked hits."""
    if mode not in VALID_WEB_MODES:
        raise ValueError(f"mode must be one of {VALID_WEB_MODES}, got {mode!r}")
    if type(max_hits) is not int or not 1 <= max_hits <= 1000:
        raise ValueError("max_hits must be an integer between 1 and 1000")
    if poll_interval <= 0 or poll_interval > 60:
        raise ValueError("poll_interval must be in (0, 60]")
    if type(timeout) is not int or not 5 <= timeout <= 900:
        raise ValueError("timeout must be an integer between 5 and 900")

    dbs = list(databases) if databases else list(DEFAULT_WEB_DATABASES)
    if not dbs or not all(isinstance(d, str) and d.strip() for d in dbs):
        raise ValueError("databases must be a non-empty list of database names")

    if query_pdb is not None:
        _validate_pdb_text(query_pdb, "query_pdb")
        filename = "query.pdb"
        pdb_bytes = query_pdb.encode("ascii")
    elif query_path is not None:
        path = Path(query_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"query_path not found: {path}")
        text = path.read_text(encoding="utf-8", errors="strict")
        _validate_pdb_text(text, str(path))
        filename = path.name
        pdb_bytes = text.encode("ascii")
    else:
        raise ValueError("web_search requires either query_pdb or query_path")

    base = api_base.rstrip("/")
    submit_url = f"{base}/ticket"
    form_data = [("mode", mode)] + [("database[]", d.strip()) for d in dbs]

    deadline = time.monotonic() + timeout
    with _make_session(retries=3, proxy=proxy) as session:
        submit_resp = session.post(
            submit_url,
            files={"q": (filename, pdb_bytes, "text/plain")},
            data=form_data,
            timeout=(min(10.0, timeout), min(60.0, timeout)),
        )
        submit_resp.raise_for_status()
        submit_json = submit_resp.json()
        ticket_id = submit_json.get("id")
        if not ticket_id:
            raise RuntimeError(f"Foldseek ticket response missing 'id': {submit_json}")

        status = submit_json.get("status", "UNKNOWN")
        while status not in ("COMPLETE", "ERROR"):
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"Foldseek web ticket {ticket_id} timed out after {timeout}s (last status: {status})"
                )
            time.sleep(min(poll_interval, max(0.1, deadline - time.monotonic())))
            status_resp = session.get(
                f"{base}/ticket/{ticket_id}",
                timeout=(min(10.0, timeout), min(30.0, timeout)),
            )
            status_resp.raise_for_status()
            status = status_resp.json().get("status", "UNKNOWN")

        if status == "ERROR":
            raise RuntimeError(f"Foldseek web search failed for ticket {ticket_id}")

        result_resp = session.get(
            f"{base}/result/{ticket_id}/0",
            timeout=(min(10.0, timeout), min(60.0, timeout)),
        )
        result_resp.raise_for_status()
        payload = result_resp.json()

    hits, db_counts = _normalize_web_hits(
        payload, max_hits=max_hits, include_coords=include_coords
    )
    return {
        "operation": "web_search",
        "ticket_id": ticket_id,
        "status": status,
        "mode": mode,
        "databases": dbs,
        "total_hits_by_database": db_counts,
        "returned_hits": len(hits),
        "download_url": f"{base}/result/download/{ticket_id}",
        "hits": hits,
    }


def _run_fetch_pdbs(
    identifiers: list[str],
    output_dir: str,
    fmt: str = "auto",
    max_workers: int = 8,
    timeout: int = 60,
    retries: int = 3,
    extract_chain: bool = False,
    proxy: str | None = None,
) -> dict[str, Any]:
    """Download PDB/mmCIF files in parallel from RCSB PDB and AlphaFold DB."""
    if not isinstance(identifiers, list) or not identifiers:
        raise ValueError("identifiers must be a non-empty list of PDB/AFDB IDs")
    if fmt not in ("auto", "pdb", "cif"):
        raise ValueError("fmt must be one of 'auto', 'pdb', 'cif'")
    if type(max_workers) is not int or not 1 <= max_workers <= 32:
        raise ValueError("max_workers must be an integer between 1 and 32")
    if timeout <= 0:
        raise ValueError("timeout must be positive")
    if type(retries) is not int or retries < 0:
        raise ValueError("retries must be a non-negative integer")

    unique_ids = list(dict.fromkeys(str(i).strip() for i in identifiers if str(i).strip()))
    if not unique_ids:
        raise ValueError("identifiers contains no valid entries")

    out_path = Path(output_dir).expanduser().resolve()
    out_path.mkdir(parents=True, exist_ok=True)

    available: dict[str, str] = {}
    failures: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=min(max_workers, len(unique_ids))) as executor:
        futures = {
            executor.submit(
                _fetch_one,
                ident,
                out_path,
                fmt,
                extract_chain,
                float(timeout),
                retries,
                proxy,
            ): ident
            for ident in unique_ids
        }
        for fut in as_completed(futures):
            ident = futures[fut]
            try:
                available[ident] = fut.result()
            except Exception as exc:
                failures[ident] = str(exc)

    return {
        "operation": "fetch_pdbs",
        "output_dir": str(out_path),
        "requested": len(unique_ids),
        "available": len(available),
        "failed": len(failures),
        "files": dict(sorted(available.items())),
        "failures": dict(sorted(failures.items())),
    }


def run(
    operation: str | None = None,
    # web_search args
    query_pdb: str | None = None,
    query_path: str | None = None,
    databases: list[str] | tuple[str, ...] | None = None,
    mode: str = "3diaa",
    max_hits: int = 50,
    poll_interval: float = 2.0,
    include_coords: bool = False,
    api_base: str = FOLDSEEK_API_BASE,
    proxy: str | None = None,
    # fetch_pdbs args
    identifiers: list[str] | None = None,
    output_dir: str | None = None,
    fmt: str = "auto",
    max_workers: int = 8,
    retries: int = 3,
    extract_chain: bool = False,
    # local_search args
    first: str | None = None,
    second: str | None = None,
    evalue: float = 0.01,
    threads: int = 1,
    # shared
    timeout: int | None = None,
) -> dict[str, Any]:
    """Dispatch Foldseek web search, parallel structure fetch, or local pairwise search."""
    op = operation
    if op is None:
        if identifiers is not None:
            op = "fetch_pdbs"
        elif first is not None and second is not None:
            op = "local_search"
        else:
            op = "web_search"

    if op == "web_search":
        return _run_web_search(
            query_pdb=query_pdb if query_pdb is not None else first,
            query_path=query_path,
            databases=databases,
            mode=mode,
            max_hits=max_hits,
            poll_interval=poll_interval,
            timeout=180 if timeout is None else timeout,
            include_coords=include_coords,
            api_base=api_base,
            proxy=proxy,
        )
    if op == "fetch_pdbs":
        if not identifiers:
            raise ValueError("fetch_pdbs requires 'identifiers'")
        if not output_dir:
            raise ValueError("fetch_pdbs requires 'output_dir'")
        return _run_fetch_pdbs(
            identifiers=identifiers,
            output_dir=output_dir,
            fmt=fmt,
            max_workers=max_workers,
            timeout=60 if timeout is None else timeout,
            retries=retries,
            extract_chain=extract_chain,
            proxy=proxy,
        )
    if op == "local_search":
        if first is None or second is None:
            raise ValueError("local_search requires both 'first' and 'second' PDB text")
        return _run_local_search(
            first=first,
            second=second,
            evalue=evalue,
            threads=threads,
            timeout=60 if timeout is None else timeout,
        )
    raise ValueError(
        f"Unsupported operation {op!r}; expected 'web_search', 'fetch_pdbs', or 'local_search'"
    )


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": "foldseek", "result": run(**kwargs)}
    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError,
        TimeoutError,
        subprocess.SubprocessError,
        urllib.error.URLError,
    ) as exc:
        return {"ok": False, "tool": "foldseek", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "foldseek", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
