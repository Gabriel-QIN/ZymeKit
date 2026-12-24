"""In-memory mmCIF coordinate conversion with an explicit chain map."""

import hashlib
import io
import json
import math
import string
import sys


def run(cif: str) -> dict:
    """Convert atom records to fixed-width PDB, retaining unique chain labels."""
    from Bio.PDB import PDBIO, MMCIFParser
    from Bio.PDB.PDBExceptions import PDBException

    if not isinstance(cif, str) or not cif.isascii() or not 1 <= len(cif) <= 1_000_000:
        raise ValueError("Provide 1 to 1000000 ASCII characters of mmCIF")
    try:
        parser = MMCIFParser(QUIET=True)
        structure = parser.get_structure("input", io.StringIO(cif, newline=None))
        # Biopython can skip sites with a missing residue number during parsing.
        input_sites = len(parser._mmcif_dict["_atom_site.id"])
    except (KeyError, IndexError, PDBException, TypeError, ValueError) as exc:
        raise ValueError("Invalid mmCIF atom records") from exc
    models = list(structure)
    labels = dict.fromkeys(chain.id for chain in structure.get_chains())
    alphabet = string.ascii_uppercase + string.digits + string.ascii_lowercase
    if not labels or len(labels) > len(alphabet):
        raise ValueError("Expected 1 to 62 distinct chain IDs")
    mapping = {
        label: label for label in labels if len(label) == 1 and label in alphabet
    }
    for label in labels:
        if label not in mapping:
            available = [item for item in alphabet if item not in mapping.values()]
            mapping[label] = label[:1] if label[:1] in available else available[0]
    count = 0
    for model in models:
        if not 0 <= model.serial_num <= 9999:
            raise ValueError("Model number outside the PDB range")
        chains = list(model)
        for chain in chains:
            model.detach_child(chain.id)
        for chain in chains:
            chain.id = mapping[chain.id]
            model.add(chain)
            for residue in chain.get_unpacked_list():
                if (
                    not -999 <= residue.id[1] <= 9999
                    or len(residue.resname) > 3
                    or len(residue.id[2]) > 1
                ):
                    raise ValueError("Residue outside the PDB field widths")
                for atom in residue.get_unpacked_list():
                    if any(
                        not math.isfinite(v) or len(f"{v:8.3f}") > 8 for v in atom.coord
                    ):
                        raise ValueError("Coordinates do not fit PDB")
                    if (
                        len(atom.name) > 4
                        or len(atom.altloc) > 1
                        or any(
                            not math.isfinite(v) or len(f"{v:6.2f}") > 6
                            for v in (atom.bfactor, atom.occupancy)
                        )
                    ):
                        raise ValueError("Atom data do not fit PDB")
                    count += 1
    if count != input_sites:
        raise ValueError("Some mmCIF atom sites were lost during parsing")
    writer = PDBIO()
    writer.set_structure(structure)
    buf = io.StringIO()
    try:
        writer.save(buf)
    except PDBException as exc:
        raise ValueError("Coordinates cannot be written to PDB") from exc
    pdb = buf.getvalue()
    if (
        not count
        or sum(line.startswith(("ATOM  ", "HETATM")) for line in pdb.splitlines())
        != count
    ):
        raise ValueError("Incomplete PDB output")
    return dict(
        pdb=pdb,
        chain_map=mapping,
        models=len(models),
        atoms=count,
        input_sha256=hashlib.sha256(cif.encode()).hexdigest(),
        output_sha256=hashlib.sha256(pdb.encode()).hexdigest(),
    )


def call(cif: str) -> dict:
    try:
        return dict(tool="cif2pdb", ok=True, result=run(cif))
    except (ValueError, ImportError, TypeError) as exc:
        return dict(tool="cif2pdb", ok=False, error=str(exc))


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = dict(ok=False, tool="cif2pdb", error=str(exc))
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
