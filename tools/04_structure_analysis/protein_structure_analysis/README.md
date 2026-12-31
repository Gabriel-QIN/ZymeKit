# Protein Structure Analysis

Secondary structure assignment and solvent-accessible surface area computation.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [DSSP](dssp/README.md) | `dssp` | Local inference | CPU | Assign secondary structure from inline PDB coordinates with mkdssp. The residue table excludes headers and chain breaks. |
| [FreeSASA](freesasa/README.md) | `freesasa` | Local inference | CPU | Calculate solvent-accessible area and atom counts from PDB or mmCIF text with FreeSASA. The default calculation uses the first model and excludes HETATM records and hydrogens. |
| [STRIDE](stride/README.md) | `stride` | Local inference | CPU | Assign secondary structure with STRIDE and return the report and residue records. |
