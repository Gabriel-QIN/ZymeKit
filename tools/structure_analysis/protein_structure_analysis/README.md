# Protein Structure Analysis

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

Gemmi, Bio.PDB, Biotite and FreeSASA read native PDBx/mmCIF. Check each toolkit for model selection, chain numbering and treatment of alternate sites.

| Typical input | Information covered |
|---|---|
| PDB or compatible PDBx/mmCIF coordinates | Model and atom counts, secondary structure or surface area |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [DSSP](dssp/README.md) | `dssp` | Assign secondary structure from inline PDB coordinates with mkdssp. The residue table excludes headers and chain breaks. | [Sources](dssp/links.yaml) · [License](dssp/license.yaml) |
| [FreeSASA](freesasa/README.md) | `freesasa` | Calculate solvent-accessible area and atom counts from PDB or mmCIF text with FreeSASA. The default calculation uses the first model and excludes HETATM records and hydrogens. | [Sources](freesasa/links.yaml) · [License](freesasa/license.yaml) |
| [Biopython Bio.PDB](bio_pdb/README.md) | `bio_pdb` | Read chain identifiers and atom counts in a selected PDB or PDBx/mmCIF model using Bio.PDB. The default uses author chain IDs. | [Sources](bio_pdb/links.yaml) · [License](bio_pdb/license.yaml) |
| [Gemmi](gemmi/README.md) | `gemmi` | Count models, chains and atom sites in inline PDB or PDBx/mmCIF coordinates with Gemmi. All alternate locations contribute to the site count. | [Sources](gemmi/links.yaml) · [License](gemmi/license.yaml) |
| [STRIDE](stride/README.md) | `stride` | Assign secondary structure with STRIDE and return the report and residue records. | [Sources](stride/links.yaml) · [License](stride/license.yaml) |
| [Biotite](biotite/README.md) | `biotite` | Count atom sites and list the elements in a selected PDB or PDBx/mmCIF model with Biotite. Alternate locations follow the requested policy. | [Sources](biotite/links.yaml) · [License](biotite/license.yaml) |
