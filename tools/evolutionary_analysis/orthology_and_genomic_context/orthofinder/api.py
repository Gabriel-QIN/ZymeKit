"""Run real OrthoFinder orthogroup inference or inspect an existing GeneCount table."""

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from io import StringIO
from pathlib import Path


def _identifier(cell: str) -> bool:
    return (
        bool(cell) and cell == cell.strip() and not any(c in cell for c in "\r\n\t\0")
    )


def _find_orthofinder() -> str:
    env_bin = os.getenv("ORTHOFINDER_BIN")
    if env_bin:
        if Path(env_bin).is_file():
            return env_bin
        raise FileNotFoundError(f"ORTHOFINDER_BIN does not exist: {env_bin}")
    found = shutil.which("orthofinder")
    if found:
        return found
    py_dir = Path(sys.executable).resolve().parent
    candidate = py_dir / "orthofinder"
    if candidate.is_file():
        return str(candidate)
    raise FileNotFoundError("orthofinder executable not found on PATH or ORTHOFINDER_BIN.")


def _summarize_genecount(report: str, min_species: int, include_occupancy: bool) -> dict:
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000:
        raise ValueError("Provide 1 to 1000000 characters of GeneCount TSV.")
    if type(include_occupancy) is not bool:
        raise ValueError("include_occupancy must be a boolean.")
    rows = csv.reader(
        StringIO(report.removeprefix("\ufeff"), newline=""), delimiter="\t", strict=True
    )
    try:
        header = next(rows, [])
        if (
            len(header) < 3
            or header[0] != "Orthogroup"
            or header[-1] != "Total"
            or len(set(header)) != len(header)
            or not all(map(_identifier, header))
        ):
            raise ValueError(
                "Expected the Orthogroups.GeneCount.tsv header with distinct species."
            )
        species = header[1:-1]
        if type(min_species) is not int or not 1 <= min_species <= len(species):
            raise ValueError("min_species exceeds the species count or is below 1.")
        seen = set()
        counts = dict.fromkeys(species, 0)
        occupancy = [0] * (len(species) + 1) if include_occupancy else None
        retained = single_copy = 0
        for row in rows:
            if not row:
                continue
            if len(row) != len(header) or not _identifier(row[0]) or row[0] in seen:
                raise ValueError(
                    f"Invalid or duplicate orthogroup on line {rows.line_num}."
                )
            seen.add(row[0])
            if not all(value.isascii() and value.isdecimal() for value in row[1:]):
                raise ValueError(
                    f"Expected unsigned decimal counts on line {rows.line_num}."
                )
            try:
                values = [int(value) for value in row[1:-1]]
                total = int(row[-1])
            except ValueError as exc:
                raise ValueError(f"Count too long on line {rows.line_num}.") from exc
            if sum(values) != total:
                raise ValueError(
                    f"Species counts disagree with Total on line {rows.line_num}."
                )
            occupied = sum(n > 0 for n in values)
            if occupancy is not None:
                occupancy[occupied] += 1
            if occupied < min_species:
                continue
            retained += 1
            single_copy += all(n == 1 for n in values)
            for name, count in zip(species, values, strict=True):
                counts[name] += count
    except csv.Error as exc:
        raise ValueError(f"Malformed TSV near line {rows.line_num}.") from exc

    result = {
        "orthogroups": len(seen),
        "retained": retained,
        "single_copy": single_copy,
        "genes_by_species": counts,
    }
    if occupancy is not None:
        result["occupancy"] = occupancy
    return result


def _parse_orthogroups_tsv(text: str) -> list[dict]:
    rows = csv.reader(StringIO(text.removeprefix("\ufeff"), newline=""), delimiter="\t")
    header = next(rows, [])
    if len(header) < 3 or header[0] != "Orthogroup":
        return []
    species = header[1:]
    groups = []
    for row in rows:
        if not row or len(row) != len(header):
            continue
        members = {
            sp: [g.strip() for g in cell.split(",") if g.strip()]
            for sp, cell in zip(species, row[1:], strict=True)
        }
        groups.append({"orthogroup": row[0], "members": members})
    return groups


def _infer_orthogroups(
    proteomes: dict[str, str],
    min_species: int,
    include_occupancy: bool,
    threads: int,
) -> dict:
    if not isinstance(proteomes, dict) or not 2 <= len(proteomes) <= 20:
        raise ValueError("Provide a proteomes dict with 2 to 20 species.")
    if type(threads) is not int or not 1 <= threads <= 64:
        raise ValueError("threads must be an integer between 1 and 64.")
    for name, fasta in proteomes.items():
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", name):
            raise ValueError(f"Invalid species name: {name!r}")
        if not isinstance(fasta, str) or not fasta.strip().startswith(">"):
            raise ValueError(f"Species {name} must contain FASTA records starting with '>'.")

    exe = _find_orthofinder()
    bin_dir = str(Path(exe).resolve().parent)
    env = os.environ.copy()
    env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"

    with tempfile.TemporaryDirectory(prefix="orthofinder_") as tmpdir:
        in_dir = Path(tmpdir) / "proteomes"
        in_dir.mkdir()
        for name, fasta in proteomes.items():
            (in_dir / f"{name}.faa").write_text(fasta.strip() + "\n", encoding="utf-8")

        cmd = [
            exe,
            "-f",
            str(in_dir),
            "-S",
            "diamond",
            "-og",
            "-t",
            str(threads),
            "-a",
            str(threads),
        ]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=env,
            timeout=300,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"OrthoFinder failed (exit {proc.returncode}): {(proc.stderr or proc.stdout).strip()[-500:]}"
            )

        out_root = in_dir / "OrthoFinder"
        genecount_files = sorted(out_root.rglob("Orthogroups.GeneCount.tsv"))
        orthogroup_files = sorted(out_root.rglob("Orthogroups.tsv"))
        if not genecount_files or not orthogroup_files:
            raise RuntimeError("OrthoFinder did not produce Orthogroups.GeneCount.tsv.")

        genecount_text = genecount_files[-1].read_text(encoding="utf-8")
        orthogroups_text = orthogroup_files[-1].read_text(encoding="utf-8")

    summary = _summarize_genecount(genecount_text, min_species, include_occupancy)
    groups = _parse_orthogroups_tsv(orthogroups_text)
    result = {
        "operation": "infer_orthogroups",
        "inference_executed": True,
        "device": "cpu",
        "species": sorted(proteomes.keys()),
        "orthogroup_list": groups,
        **summary,
    }
    return result


def run(
    proteomes: dict[str, str] | None = None,
    report: str = "",
    operation: str = "infer_orthogroups",
    min_species: int = 1,
    include_occupancy: bool = False,
    threads: int = 2,
) -> dict:
    """Infer orthogroups from species FASTA proteomes or inspect a GeneCount TSV."""
    if operation == "inspect_report":
        summary = _summarize_genecount(report, min_species, include_occupancy)
        return {
            "operation": "inspect_report",
            "inference_executed": False,
            **summary,
        }
    if operation != "infer_orthogroups":
        raise ValueError("operation must be 'infer_orthogroups' or 'inspect_report'.")
    if proteomes is None:
        raise ValueError("Provide proteomes for infer_orthogroups.")
    return _infer_orthogroups(proteomes, min_species, include_occupancy, threads)


def call(
    proteomes: dict[str, str] | None = None,
    report: str = "",
    operation: str = "infer_orthogroups",
    min_species: int = 1,
    include_occupancy: bool = False,
    threads: int = 2,
) -> dict:
    try:
        result = run(proteomes, report, operation, min_species, include_occupancy, threads)
        return {"ok": True, "tool": "orthofinder", "result": result}
    except (ValueError, TypeError, FileNotFoundError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "tool": "orthofinder", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError("Expected a JSON object.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "orthofinder", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
