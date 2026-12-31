# Ligand Parameterization & Electrostatics

Small-molecule force-field parameterization (AMBER/OpenFF) and Poisson-Boltzmann surface electrostatics.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [AmberTools](ambertools/README.md) | `ambertools` | Local inference | CPU | Parameterize a small-molecule ligand with AmberTools (antechamber AM1-BCC or Gasteiger partial charges, GAFF2/GAFF atom typing, parmchk2 missing force-field parameters, and optional tleap AMBER prmtop/inpcrd topology assembly). |
| [OpenFF Toolkit](openff/README.md) | `openff` | Local inference | CPU | Parameterize small-molecule ligands and cofactors with OpenFF Sage SMIRNOFF force fields, assign AM1-BCC or Gasteiger partial charges, build an OpenFF Interchange and OpenMM System, and optionally export OpenMM XML, AMBER, and GROMACS files. |
| [PDB2PQR + APBS](pdb2pqr_apbs/README.md) | `pdb2pqr_apbs` | Local inference | CPU | Assign pH-dependent hydrogens, partial charges, and atomic radii using PDB2PQR (with PROPKA3 titration) and solve the Poisson-Boltzmann equation using APBS to obtain electrostatic potential summaries and OpenDX grids. |
