"""Read a public RCSB PDB record from a verified cache or an explicit HTTPS request."""

from __future__ import annotations

import base64
import gzip
import hashlib
import http.client
import json
import math
import os
import re
import ssl
import sys
import tempfile
from datetime import UTC, datetime
from functools import wraps
from pathlib import Path
from typing import Literal
from urllib.parse import unquote, urlsplit

HOST = "files.rcsb.org"
MAX_BYTES = 30_000_000
EXAMPLES = Path(__file__).resolve().parent / "examples"
Format = Literal["pdb", "mmcif"]
Source = Literal["offline", "cache_first", "refresh"]


def _download(name: str, timeout: int) -> tuple[bytes, dict]:
    """Send a validated accession to a fixed HTTPS origin through an HTTP CONNECT proxy."""
    setting = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if not setting:
        raise ValueError(
            "Set HTTPS_PROXY for network retrieval. No direct connection is used."
        )
    try:
        proxy = urlsplit(setting)
        if proxy.scheme != "http" or not proxy.hostname or proxy.path not in ("", "/"):
            raise ValueError
        headers = {}
        if proxy.username is not None:
            credentials = f"{unquote(proxy.username)}:{unquote(proxy.password or '')}"
            token = base64.b64encode(credentials.encode()).decode("ascii")
            headers["Proxy-Authorization"] = "Basic " + token
        conn = http.client.HTTPSConnection(
            proxy.hostname,
            proxy.port or 80,
            timeout=timeout,
            context=ssl.create_default_context(),
        )
    except (ValueError, OSError) as exc:
        raise ValueError("HTTPS_PROXY must specify an HTTP CONNECT proxy.") from exc
    try:
        conn.set_tunnel(HOST, 443, headers=headers)
        conn.request(
            "GET",
            f"/download/{name}",
            headers={
                "Accept-Encoding": "identity",
                "User-Agent": "enzyme-tools-fetch-pdb/1.0",
            },
        )
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(
                f"RCSB returned HTTP {response.status}. Redirects are disabled."
            )
        size = response.getheader("Content-Length")
        if size and (not size.isdecimal() or int(size) > MAX_BYTES):
            raise ValueError("Invalid or oversized RCSB response.")
        raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES or (size and int(size) != len(raw)):
            raise ValueError("Incomplete or oversized RCSB response.")
        return raw, {
            "url": f"https://{HOST}/download/{name}",
            "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "last_modified": response.getheader("Last-Modified"),
            "sha256": hashlib.sha256(raw).hexdigest(),
        }
    except (OSError, http.client.HTTPException) as exc:
        raise ValueError(
            "RCSB request failed. Check proxy connectivity, TLS and timeout."
        ) from exc
    finally:
        conn.close()


def _atomic_write(path: Path, content: bytes) -> None:
    """Publish a complete file in a single rename, even for concurrent requests."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temp = Path(output.name)
        try:
            output.write(content)
            output.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def _save_cache(directory: Path, name: str, raw: bytes, metadata: dict) -> None:
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    # A reader holding the old manifest still sees its immutable content.
    _atomic_write(directory / f"{metadata['sha256']}.{name}", raw)
    _atomic_write(directory / f"{name}.json", json.dumps(metadata).encode())


def _local_copy(directory: Path, name: str) -> tuple[bytes, dict, str] | None:
    manifest = directory / f"{name}.json"
    if manifest.is_symlink():
        raise ValueError("Cache manifests must be regular files.")
    if manifest.exists():
        if not manifest.is_file() or manifest.stat().st_size > 4096:
            raise ValueError("Invalid cache manifest.")
        info = json.loads(manifest.read_bytes())
        if (
            not isinstance(info, dict)
            or not isinstance(info.get("sha256"), str)
            or not re.fullmatch("[a-f0-9]{64}", info["sha256"])
            or info.get("url") != f"https://{HOST}/download/{name}"
            or not isinstance(info.get("retrieved_at"), str)
            or not isinstance(info.get("last_modified"), (str, type(None)))
        ):
            raise ValueError(
                "Invalid cached provenance. Inspect the manifest or request a refresh."
            )
        try:
            if datetime.fromisoformat(info["retrieved_at"]).tzinfo is None:
                raise ValueError
        except ValueError as exc:
            raise ValueError("Invalid cached retrieval timestamp.") from exc
        source = directory / f"{info['sha256']}.{name}"
        if source.is_symlink() or not source.is_file():
            raise ValueError("Missing or invalid cache file. Request a refresh.")
        with source.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        origin = "cache"
    elif name.startswith("1UBI."):
        info = json.loads((EXAMPLES / "provenance.json").read_text())[name]
        with gzip.open(EXAMPLES / (name.lower() + ".gz"), "rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        origin = "bundled"
    else:
        return None
    if hashlib.sha256(raw).hexdigest() != info["sha256"]:
        raise ValueError(
            "SHA-256 mismatch. Inspect the cached record or request a refresh."
        )
    return raw, info, origin


def _parse(raw: bytes, accession: str, file_format: Format):
    import gemmi

    if not 0 < len(raw) <= MAX_BYTES or not raw.isascii() or b"\0" in raw:
        raise ValueError(
            "Expected an uncompressed ASCII coordinate record up to 30 MB."
        )
    if file_format == "pdb":
        if not raw.startswith(b"HEADER") or not raw.rstrip().endswith(b"\nEND"):
            raise ValueError(
                "Incomplete RCSB PDB file. Expected HEADER and END records."
            )
        structure = gemmi.read_pdb_string(raw)
        expected = sum(
            line.startswith((b"ATOM  ", b"HETATM")) for line in raw.splitlines()
        )
    else:
        if not raw.rstrip().endswith(b"#"):
            raise ValueError("Missing RCSB mmCIF record terminator.")
        block = gemmi.cif.read_string(raw).sole_block()
        if block.name.upper() != accession:
            raise ValueError("The mmCIF block does not match the accession.")
        expected = len(block.find_values("_atom_site.id"))
        structure = gemmi.make_structure_from_block(block)
    if dict(structure.info).get("_entry.id", "").upper() != accession:
        raise ValueError(
            "Coordinate header does not match the requested PDB accession."
        )
    if (
        not len(structure)
        or not expected
        or any(not m.count_atom_sites() for m in structure)
    ):
        raise ValueError("The structure contains an empty model or no coordinates.")
    if sum(m.count_atom_sites() for m in structure) != expected:
        raise ValueError("Gemmi could not account for every source atom site.")
    for model in structure:
        for site in model.all():
            xyz = site.atom.pos
            if not all(map(math.isfinite, (xyz.x, xyz.y, xyz.z))):
                raise ValueError("Nonfinite atomic coordinates.")
    return structure


def _extract_chain(structure, accession: str, chain: str, file_format: Format) -> bytes:
    import gemmi

    part = gemmi.Structure()
    part.name = accession
    part.info["_entry.id"] = accession
    part.cell = structure.cell
    part.spacegroup_hm = structure.spacegroup_hm
    model = gemmi.Model(structure[0].num)
    for original in structure[0]:
        if original.name == chain:
            model.add_chain(original)
    part.add_model(model)
    if file_format == "pdb":
        text = part.make_pdb_string()
    else:
        text = part.make_mmcif_document().as_string()
    return text.encode("ascii")


def run(
    accession: str,
    file_format: Format = "mmcif",
    chain: str | None = None,
    source: Source = "offline",
    include_coordinates: bool = False,
    timeout_seconds: int = 30,
) -> dict:
    """Read one public structure and summarize its first model by author chain."""
    if not isinstance(accession, str) or not re.fullmatch(
        r"[0-9][A-Za-z0-9]{3}", accession
    ):
        raise ValueError("Expected a four-character PDB accession such as 1UBI.")
    if file_format not in ("pdb", "mmcif") or source not in (
        "offline",
        "cache_first",
        "refresh",
    ):
        raise ValueError("Unknown file format or retrieval mode.")
    if chain is not None and (
        not isinstance(chain, str) or not re.fullmatch("[A-Za-z0-9]{1,8}", chain)
    ):
        raise ValueError("Expected an exact author chain ID or null.")
    if type(include_coordinates) is not bool:
        raise TypeError("include_coordinates must be a boolean.")
    if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 120:
        raise ValueError("timeout_seconds must be an integer between 1 and 120.")

    accession = accession.upper()
    name = accession + (".cif" if file_format == "mmcif" else ".pdb")
    directory = Path(
        os.environ.get("FETCH_PDB_CACHE_DIR")
        or Path.home() / ".cache/enzyme-tools/fetch_pdb"
    )
    local = None if source == "refresh" else _local_copy(directory, name)
    if local is None:
        if source == "offline":
            raise ValueError(
                "No offline copy. Select cache_first or refresh explicitly to contact RCSB."
            )
        raw, meta = _download(name, timeout_seconds)
        origin = "rcsb"
    else:
        raw, meta, origin = local
    structure = _parse(raw, accession, file_format)
    if origin == "rcsb":
        _save_cache(directory, name, raw, meta)
    summary = {}
    for part in structure[0]:
        entry = summary.setdefault(
            part.name, {"chain": part.name, "residues": 0, "atoms": 0}
        )
        entry["residues"] += len(part)
        entry["atoms"] += part.count_atom_sites()
    if chain is not None and chain not in summary:
        raise ValueError("Requested author chain is absent from the first model.")
    selected = [summary[chain]] if chain is not None else list(summary.values())
    coordinates = None
    if include_coordinates:
        exported = (
            raw
            if chain is None
            else _extract_chain(structure, accession, chain, file_format)
        )
        coordinates = {
            "scope": "source" if chain is None else "first_model_chain",
            "text": exported.decode("ascii"),
            "bytes": len(exported),
            "sha256": hashlib.sha256(exported).hexdigest(),
        }
    info = dict(structure.info)
    return {
        "accession": accession,
        "file_format": file_format,
        "origin": origin,
        "url": f"https://{HOST}/download/{name}",
        "retrieved_at": meta["retrieved_at"],
        "last_modified": meta.get("last_modified"),
        "sha256": meta["sha256"],
        "bytes": len(raw),
        "title": info.get("_struct.title"),
        "method": info.get("_exptl.method"),
        "models": len(structure),
        "first_model": structure[0].num,
        "available_chains": list(summary),
        "chains": selected,
        "atoms": sum(c["atoms"] for c in selected),
        "coordinates": coordinates,
    }


@wraps(run)
def call(*args: object, **kwargs: object) -> dict:
    """Wrap an inline request in the portable tool response."""
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            result = run(**args[0])
        else:
            result = run(*args, **kwargs)
        return {"ok": True, "tool": "fetch_pdb", "result": result}
    except (TypeError, ValueError) as exc:
        error = str(exc)
    except (OSError, EOFError, KeyError, RuntimeError, IndexError):
        error = "Unable to read, verify or cache the structure record."
    except ImportError:
        error = "Gemmi is unavailable. Run the reader installation check."
    return {"ok": False, "tool": "fetch_pdb", "error": error}


if __name__ == "__main__":
    try:
        request = json.load(sys.stdin)
        if not isinstance(request, dict):
            raise TypeError("Expected a JSON object.")
        reply = call(request)
    except (TypeError, ValueError) as exc:
        reply = {"ok": False, "tool": "fetch_pdb", "error": str(exc)}
    print(json.dumps(reply, allow_nan=False))
    sys.exit(0 if reply["ok"] else 1)
