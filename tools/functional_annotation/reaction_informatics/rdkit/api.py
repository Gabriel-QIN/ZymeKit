"""Read one SMILES string or one inline SD record and compute RDKit descriptors."""

from __future__ import annotations

import io
import json
import sys
from contextlib import redirect_stdout
from functools import wraps


def _from_sdf(text: str):
    """Read a single complete record without interpreting its text as a path."""
    from rdkit import Chem

    if not isinstance(text, str) or not 1 <= len(text) <= 500_000 or "\x00" in text:
        raise ValueError("Supply 1 to 500000 characters of SD file text.")
    text = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.rstrip().split("\n")
    if lines[-1] != "$$$$" or sum(line.strip() == "$$$$" for line in lines) != 1:
        raise ValueError("Expected exactly one complete SDF record ending with $$$$.")
    with Chem.ForwardSDMolSupplier(
        io.BytesIO(("\n".join(lines) + "\n").encode("utf-8")),
        sanitize=True,
        removeHs=True,
        strictParsing=True,
    ) as records:
        records.SetProcessPropertyLists(False)
        molecule = next(records, None)
        if molecule is None or any(True for _ in records):
            raise ValueError("Invalid SDF molecule.")
    return molecule


def run(
    smiles: str | None = None,
    sdf: str | None = None,
    separate_isotopes: bool = False,
    include_exact_mass: bool = False,
) -> dict:
    """Return formula and average mass, optionally including exact mass in Da."""
    if (smiles is None) == (sdf is None):
        raise ValueError("Supply exactly one of smiles or sdf.")
    if type(separate_isotopes) is not bool or type(include_exact_mass) is not bool:
        raise ValueError("Descriptor options must be boolean.")
    from rdkit import Chem, rdBase
    from rdkit.Chem import Descriptors, rdMolDescriptors

    with rdBase.BlockLogs():
        if sdf is not None:
            mol = _from_sdf(sdf)
        else:
            if (
                not isinstance(smiles, str)
                or not 1 <= len(smiles) <= 512
                or not smiles.isascii()
                or not smiles.isprintable()
                or " " in smiles
            ):
                raise ValueError("Supply one ASCII SMILES without whitespace or a title.")
            params = Chem.SmilesParserParams()
            params.parseName = False
            params.allowCXSMILES = False
            mol = Chem.MolFromSmiles(smiles, params)
    if mol is None or not mol.GetNumAtoms():
        raise ValueError("No valid molecule was found.")
    if any(atom.GetAtomicNum() == 0 or atom.HasQuery() for atom in mol.GetAtoms()):
        raise ValueError("A molecular formula requires identified elements.")
    result = {
        "formula": rdMolDescriptors.CalcMolFormula(mol, separateIsotopes=separate_isotopes),
        "mass_da": Descriptors.MolWt(mol),
    }
    if include_exact_mass:
        result["exact_mass_da"] = rdMolDescriptors.CalcExactMolWt(mol)
    return result


@wraps(run)
def call(*args, **kwargs) -> dict:
    """Accept the run arguments or a single JSON-compatible request object."""
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "rdkit", "result": run(*args, **kwargs)}
    except (ValueError, TypeError) as exc:
        return {"ok": False, "tool": "rdkit", "error": str(exc)}
    except (ImportError, RuntimeError, OSError):
        return {"ok": False, "tool": "rdkit", "error": "Check RDKit and the molecule."}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise ValueError
            response = call(**payload)
        except (TypeError, ValueError):
            response = {"ok": False, "tool": "rdkit", "error": "Expected a JSON object."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
