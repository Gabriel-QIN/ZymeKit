"""Real coordinate, provenance and offline cache checks, with optional RCSB refresh."""

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import gemmi

from api import EXAMPLES, call, run
from example import request


def check(output: dict) -> None:
    assert output["accession"] == "1UBI" and output["file_format"] in ("pdb", "mmcif")
    assert output["models"] == 1 and output["first_model"] == 1
    assert output["method"] == "X-RAY DIFFRACTION" and "UBIQUITIN" in output["title"]
    assert output["atoms"] == 683 and output["available_chains"] == ["A"]
    assert output["chains"] == [{"chain": "A", "residues": 157, "atoms": 683}]
    assert output["coordinates"] is None
    assert len(output["sha256"]) == 64 and output["bytes"] > 0


def _read_coordinates(content: str, fmt: str):
    if fmt == "pdb":
        return gemmi.read_pdb_string(content)
    return gemmi.make_structure_from_block(gemmi.cif.read_string(content).sole_block())


def test_real() -> None:
    assert request == json.loads((EXAMPLES / "request.json").read_text())
    previous = os.environ.get("FETCH_PDB_CACHE_DIR")
    try:
        with TemporaryDirectory() as temp:
            cache = Path(temp)
            os.environ["FETCH_PDB_CACHE_DIR"] = temp
            assert run(**request) == json.loads(
                (EXAMPLES / "response.json").read_text()
            )
            provenance = json.loads((EXAMPLES / "provenance.json").read_text())
            for fmt, ext in (("mmcif", "cif"), ("pdb", "pdb")):
                name = f"1UBI.{ext}"
                query = {**request, "file_format": fmt}
                result = run(**query)
                check(result)
                assert result["origin"] == "bundled"
                assert call(query)["result"] == result
                assert run(**{**query, "source": "cache_first"}) == result
                raw = gzip.decompress((EXAMPLES / f"1ubi.{ext}.gz").read_bytes())
                assert hashlib.sha256(raw).hexdigest() == result["sha256"]
                assert result["bytes"] == len(raw)
                assert provenance[name]["url"] == result["url"]

                original = run("1ubi", fmt, include_coordinates=True)["coordinates"]
                assert (
                    original["scope"] == "source"
                    and original["text"].encode("ascii") == raw
                )
                assert original["sha256"] == result["sha256"]
                exported = run(**{**query, "include_coordinates": True})["coordinates"]
                assert exported["scope"] == "first_model_chain"
                body = exported["text"].encode("ascii")
                assert len(body) == exported["bytes"]
                assert hashlib.sha256(body).hexdigest() == exported["sha256"]
                first = _read_coordinates(exported["text"], fmt)[0]
                assert [part.name for part in first] == ["A"]
                assert first.count_atom_sites() == 683
                old = _read_coordinates(original["text"], fmt)[0]
                for before, after in zip(old.all(), first.all(), strict=True):
                    assert before.atom.name == after.atom.name
                    assert before.residue.seqid == after.residue.seqid
                    assert before.atom.pos.dist(after.atom.pos) < 0.0001

                # Stage the authentic RCSB bytes under their digest, then damage the copy.
                manifest = cache / f"{name}.json"
                manifest.write_text(json.dumps(provenance[name]))
                data = cache / f"{result['sha256']}.{name}"
                data.write_bytes(raw)
                assert run(**query) == {**result, "origin": "cache"}
                other = "1UBI.pdb" if ext == "cif" else "1UBI.cif"
                manifest.write_text(json.dumps(provenance[other]))
                assert "provenance" in call(**query)["error"]
                manifest.write_text(json.dumps(provenance[name]))
                data.write_bytes(raw[:-1])
                failure = call(**query)
                assert not failure["ok"] and "SHA-256" in failure["error"]
                data.unlink()
                data.symlink_to(EXAMPLES / f"1ubi.{ext}.gz")
                assert not call(**query)["ok"]
                manifest.unlink()
                data.unlink()

            absent_chain = call("1UBI", chain="Z", file_format="pdb")
            assert not absent_chain["ok"] and "chain" in absent_chain["error"]
            assert not call("1UBI", source="unknown")["ok"]
            assert not call("1UBI", url="custom")["ok"]
            assert not call("../../1UBI", source="refresh")["ok"]
            missing = call("1UBQ")
            assert not missing["ok"] and "offline" in missing["error"]
            proxies = {
                name: os.environ.pop(name)
                for name in ("HTTPS_PROXY", "https_proxy")
                if name in os.environ
            }
            try:
                assert "HTTPS_PROXY" in call("1UBI", source="refresh")["error"]
            finally:
                os.environ.update(proxies)
    finally:
        if previous is None:
            os.environ.pop("FETCH_PDB_CACHE_DIR", None)
        else:
            os.environ["FETCH_PDB_CACHE_DIR"] = previous


def verify_network() -> None:
    """Opt-in live verification for the two public 1UBI files."""
    for fmt in ("mmcif", "pdb"):
        result = run("1UBI", fmt, source="refresh")
        check(result)
        assert result["origin"] == "rcsb"
        assert run("1UBI", fmt, source="offline") == {**result, "origin": "cache"}
        print(
            fmt,
            result["url"],
            result["retrieved_at"],
            result["bytes"],
            result["sha256"],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true")
    args = parser.parse_args()
    test_real()
    if args.online:
        verify_network()
