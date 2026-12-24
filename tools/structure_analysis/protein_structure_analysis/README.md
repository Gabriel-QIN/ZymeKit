# Protein Structure Analysis

Part of **[Structure Analysis](../README.md)**.

Once a 3D structure is obtained, analyzing secondary structure elements (α-helices, β-sheets) and solvent accessibility (SASA) characterizes protein folding, surface exposure, and stability. These descriptors inform rational mutation selection.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [dssp](dssp/README.md) | `dssp` | Assign secondary structure from inline PDB coordinates with mkdssp. The residue table excludes headers and chain breaks. |
| [freesasa](freesasa/README.md) | `freesasa` | Calculate solvent-accessible area and atom counts from PDB or mmCIF text with FreeSASA. The default calculation uses ... |
| [stride](stride/README.md) | `stride` | Assign secondary structure with STRIDE and return the report and residue records. |
