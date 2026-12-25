"""Shared data I/O and structure/sequence utility helpers for ZymeKit.

Replaces standalone wrapper directories for routine parsing, conversion, and
retrieval (`bio_pdb`, `biotite`, `biotite_pairwise`, `cif2pdb`, `fetch_pdb`,
`gemmi`, `catalytic_geometry`) with one lightweight module. Optional scientific
libraries (`gemmi`, `Bio.PDB`, `biotite`) are imported lazily only when needed.
"""

from __future__ import annotations

import math
import urllib.request
from pathlib import Path
from typing import Any

_AA3_TO_1 = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C",
    "GLN": "Q", "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I",
    "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P",
    "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V",
    "SEC": "U", "PYL": "O", "MSE": "M",
}


# ---------------------------------------------------------------------------
# FASTA I/O
# ---------------------------------------------------------------------------

def read_fasta(source: str | Path) -> list[tuple[str, str]]:
    """Read FASTA entries from a file path or raw FASTA string."""
    p = Path(source)
    text = p.read_text(encoding="utf-8") if p.is_file() else str(source)
    records: list[tuple[str, str]] = []
    header: str | None = None
    chunks: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(">"):
            if header is not None:
                records.append((header, "".join(chunks)))
            header = line[1:].strip()
            chunks = []
        else:
            chunks.append(line)
    if header is not None:
        records.append((header, "".join(chunks)))
    return records


def write_fasta(records: list[tuple[str, str]], path: str | Path, width: int = 80) -> Path:
    """Write (header, sequence) pairs to a FASTA file."""
    dst = Path(path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for header, seq in records:
        lines.append(f">{header}")
        for i in range(0, len(seq), width):
            lines.append(seq[i : i + width])
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dst


# ---------------------------------------------------------------------------
# Remote retrieval (RCSB PDB / AlphaFold DB)
# ---------------------------------------------------------------------------

def fetch_pdb(pdb_id: str, out_dir: str | Path = ".", fmt: str = "pdb", timeout: int = 30) -> Path:
    """Download a PDB or mmCIF entry from RCSB PDB."""
    code = pdb_id.strip().upper()
    ext = fmt.lower().lstrip(".")
    if ext not in ("pdb", "cif"):
        raise ValueError("fmt must be 'pdb' or 'cif'.")
    url = f"https://files.rcsb.org/download/{code}.{ext}"
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    dst = out / f"{code}.{ext}"
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        dst.write_bytes(resp.read())
    return dst


def fetch_cif(pdb_id: str, out_dir: str | Path = ".", timeout: int = 30) -> Path:
    """Download an mmCIF entry from RCSB PDB."""
    return fetch_pdb(pdb_id, out_dir=out_dir, fmt="cif", timeout=timeout)


def fetch_alphafold_pdb(uniprot_id: str, out_dir: str | Path = ".", version: str = "v4", timeout: int = 30) -> Path:
    """Download an AlphaFold DB predicted PDB by UniProt accession."""
    acc = uniprot_id.strip().upper()
    url = f"https://alphafold.ebi.ac.uk/files/AF-{acc}-F1-model_{version}.pdb"
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    dst = out / f"{acc}.pdb"
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        dst.write_bytes(resp.read())
    return dst


# ---------------------------------------------------------------------------
# Structure parsing & format conversion (Gemmi / Biopython / Biotite)
# ---------------------------------------------------------------------------

def read_structure(path: str | Path, backend: str = "auto") -> Any:
    """Parse a PDB or mmCIF structure with gemmi, biopython, or biotite."""
    src = Path(path)
    if not src.is_file():
        raise FileNotFoundError(f"Structure file not found: {src}")
    choice = backend.lower()
    if choice in ("auto", "gemmi"):
        try:
            import gemmi

            return gemmi.read_structure(str(src))
        except ImportError:
            if choice == "gemmi":
                raise
    if choice in ("auto", "biopython", "bio_pdb"):
        try:
            from Bio.PDB import MMCIFParser, PDBParser

            parser = MMCIFParser(QUIET=True) if src.suffix.lower() in (".cif", ".mmcif") else PDBParser(QUIET=True)
            return parser.get_structure(src.stem, str(src))
        except ImportError:
            if choice in ("biopython", "bio_pdb"):
                raise
    if choice in ("auto", "biotite"):
        import biotite.structure.io as strucio

        return strucio.load_structure(str(src))
    raise ValueError(f"Unsupported backend: {backend}")


def cif_to_pdb(cif_path: str | Path, pdb_path: str | Path | None = None) -> Path:
    """Convert an mmCIF file to PDB format using Gemmi (fallback: Biopython)."""
    src = Path(cif_path)
    dst = Path(pdb_path) if pdb_path is not None else src.with_suffix(".pdb")
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        import gemmi

        structure = gemmi.read_structure(str(src))
        structure.write_pdb(str(dst))
        return dst
    except ImportError:
        from Bio.PDB import MMCIFParser, PDBIO

        structure = MMCIFParser(QUIET=True).get_structure(src.stem, str(src))
        io = PDBIO()
        io.set_structure(structure)
        io.save(str(dst))
        return dst


def pdb_to_cif(pdb_path: str | Path, cif_path: str | Path | None = None) -> Path:
    """Convert a PDB file to mmCIF format using Gemmi (fallback: Biopython)."""
    src = Path(pdb_path)
    dst = Path(cif_path) if cif_path is not None else src.with_suffix(".cif")
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        import gemmi

        structure = gemmi.read_structure(str(src))
        structure.make_mmcif_document().write_file(str(dst))
        return dst
    except ImportError:
        from Bio.PDB import MMCIFIO, PDBParser

        structure = PDBParser(QUIET=True).get_structure(src.stem, str(src))
        io = MMCIFIO()
        io.set_structure(structure)
        io.save(str(dst))
        return dst


def extract_sequence(path: str | Path, chain: str | None = None) -> dict[str, str]:
    """Extract polymer amino-acid sequences per chain from a PDB file."""
    src = Path(path)
    chains: dict[str, list[str]] = {}
    seen: set[tuple[str, str]] = set()
    for line in src.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith("ATOM  "):
            continue
        atom_name = line[12:16].strip()
        if atom_name != "CA":
            continue
        ch = line[21].strip() or "A"
        if chain is not None and ch != chain:
            continue
        resseq = line[22:27].strip()
        key = (ch, resseq)
        if key in seen:
            continue
        seen.add(key)
        resname = line[17:20].strip().upper()
        chains.setdefault(ch, []).append(_AA3_TO_1.get(resname, "X"))
    return {ch: "".join(seq) for ch, seq in chains.items()}


# ---------------------------------------------------------------------------
# Sequence similarity & basic geometry
# ---------------------------------------------------------------------------

def pairwise_sequence_identity(seq_a: str, seq_b: str) -> dict[str, Any]:
    """Compute pairwise global sequence identity using Biotite (fallback: simple match)."""
    a = seq_a.strip().upper()
    b = seq_b.strip().upper()
    try:
        import biotite.sequence as seq
        import biotite.sequence.align as align

        s1, s2 = seq.ProteinSequence(a), seq.ProteinSequence(b)
        matrix = align.SubstitutionMatrix.std_protein_matrix()
        alns = align.align_optimal(s1, s2, matrix, gap_penalty=(-10, -1), local=False)
        best = alns[0]
        ident = float(align.get_sequence_identity(best))
        return {"identity": ident, "score": float(best.score), "backend": "biotite"}
    except ImportError:
        n = min(len(a), len(b))
        matches = sum(1 for x, y in zip(a, b) if x == y)
        return {"identity": (matches / n if n else 0.0), "score": float(matches), "backend": "exact_prefix"}


def atom_distance(
    pdb_path: str | Path,
    chain_a: str,
    resseq_a: int,
    chain_b: str,
    resseq_b: int,
    atom_a: str = "CA",
    atom_b: str = "CA",
) -> float:
    """Compute Euclidean distance (Angstroms) between two atoms in a PDB file."""
    coords: dict[tuple[str, int, str], tuple[float, float, float]] = {}
    targets = {(chain_a, int(resseq_a), atom_a.strip()), (chain_b, int(resseq_b), atom_b.strip())}
    for line in Path(pdb_path).read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith(("ATOM  ", "HETATM")):
            continue
        ch = line[21].strip() or "A"
        try:
            resseq = int(line[22:26].strip())
        except ValueError:
            continue
        aname = line[12:16].strip()
        key = (ch, resseq, aname)
        if key in targets:
            coords[key] = (float(line[30:38]), float(line[38:46]), float(line[46:54]))
    k1 = (chain_a, int(resseq_a), atom_a.strip())
    k2 = (chain_b, int(resseq_b), atom_b.strip())
    if k1 not in coords or k2 not in coords:
        raise ValueError(f"Atom(s) not found in {pdb_path}: {k1}, {k2}")
    return math.dist(coords[k1], coords[k2])



# Sequence & MSA helper utilities migrated from tools/
from utils_helpers.dali_masked_msa import run as dali_masked_msa
from utils_helpers.sequence_deduplicate import run as sequence_deduplicate
from utils_helpers.fasta_summary import run as fasta_summary
from utils_helpers.fastatojson import run as fasta_to_json
from utils_helpers.codon_optimize_gene import run as codon_optimize_gene
from utils_helpers.sequence_eligibility import run as sequence_eligibility
from utils_helpers.clean_ec_filter import run as clean_ec_filter
from utils_helpers.ec_agreement_filter import run as ec_agreement_filter
from utils_helpers.mutation_rank_fusion import run as mutation_rank_fusion
from utils_helpers.reaction_catalog import run as reaction_catalog
from utils_helpers.reaction_exact import run as reaction_exact
from utils_helpers.reaction_similarity import run as reaction_similarity
from utils_helpers.uniprot_function_search import run as uniprot_function_search
from utils_helpers.primer3_mutagenesis import run as primer3_mutagenesis
from utils_helpers.cloning_assembly_check import run as cloning_assembly_check
from utils_helpers.swiftlib_library_design import run as swiftlib_library_design

__all__ = [
    "read_fasta",
    "write_fasta",
    "fetch_pdb",
    "fetch_cif",
    "fetch_alphafold_pdb",
    "read_structure",
    "cif_to_pdb",
    "pdb_to_cif",
    "extract_sequence",
    "pairwise_sequence_identity",
    "atom_distance",
    "dali_masked_msa",
    "sequence_deduplicate",
    "fasta_summary",
    "fasta_to_json",
    "codon_optimize_gene",
    "sequence_eligibility",
    "clean_ec_filter",
    "ec_agreement_filter",
    "mutation_rank_fusion",
    "reaction_catalog",
    "reaction_exact",
    "reaction_similarity",
    "uniprot_function_search",
    "primer3_mutagenesis",
    "cloning_assembly_check",
    "swiftlib_library_design",
]
