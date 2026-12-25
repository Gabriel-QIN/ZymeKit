# Protein Structure Analysis

Secondary structure assignment and solvent-accessible surface area computation.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [DSSP](dssp/README.md) | `dssp` | Local inference | CPU | DSSP assigns 8-state residue secondary structure from inline PDB coordinates via mkdssp, returning the native report, residue records, and state counts. |
| [FreeSASA](freesasa/README.md) | `freesasa` | Local inference | CPU | FreeSASA computes solvent-accessible surface area and atom counts from PDB or mmCIF structures using Lee-Richards or Shrake-Rupley algorithms. |
| [STRIDE](stride/README.md) | `stride` | Local inference | CPU | STRIDE assigns protein secondary structure from inline PDB coordinates using hydrogen-bond energy and backbone torsion propensities, returning ASG records. |
