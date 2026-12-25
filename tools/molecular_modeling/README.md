# Molecular Modeling

Molecular docking, ligand parameterization, electrostatics, quantum chemistry, conformational dynamics, and MD analysis. Contains **16 tools** across **7 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Conformational Dynamics](conformational_dynamics/README.md) | 3 | Normal mode analysis and generative equilibrium conformational sampling. |
| [Ligand Parameterization & Electrostatics](ligand_parameterization_and_electrostatics/README.md) | 3 | Small-molecule force-field parameterization (AMBER/OpenFF) and Poisson-Boltzmann surface electrostatics. |
| [Molecular Docking](molecular_docking/README.md) | 4 | Classical empirical, GPU-accelerated, induced-fit, and CNN-scored protein-ligand docking. |
| [Molecular Dynamics](molecular_dynamics/README.md) | 2 | GPU-accelerated molecular dynamics simulation engines. |
| [Molecular Dynamics Analysis](molecular_dynamics_analysis/README.md) | 1 | Trajectory parsing, conformational geometry, and MD analysis. |
| [Molecular Interactions](molecular_interactions/README.md) | 2 | Non-covalent protein-ligand interaction profiling and interaction fingerprints. |
| [Quantum Chemistry](quantum_chemistry/README.md) | 1 | Semi-empirical GFN2-xTB quantum mechanical geometry optimization, energies, and vibrational Hessians. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [ProDy](conformational_dynamics/prody/README.md) | `prody` | Report reader | Conformational Dynamics | Count atoms, chains and residues from one PDB model using ProDy chain and atom filters. |
| [BioEmu](conformational_dynamics/bioemu/README.md) | `bioemu` | Report reader | Conformational Dynamics | Read and rewrap plain protein FASTA records, reporting IDs and lengths. File handling only. No BioEmu model inference. |
| [BioEmu2](conformational_dynamics/bioemu2/README.md) | `bioemu2` | Report reader | Conformational Dynamics | Inspect an existing BioEmu2 topology.cif and samples.xtc pair. Check every frame and report coordinate bounds for the selected stride. No model execution. |
| [AmberTools](ligand_parameterization_and_electrostatics/ambertools/README.md) | `ambertools` | Local inference | Ligand Parameterization & Electrostatics | Parameterize a small-molecule ligand with AmberTools (antechamber AM1-BCC or Gasteiger partial charges, GAFF2/GAFF atom typing, parmchk2 missing force-field parameters, and optional tleap AMBER prmtop/inpcrd topology assembly). |
| [OpenFF Toolkit](ligand_parameterization_and_electrostatics/openff/README.md) | `openff` | Local inference | Ligand Parameterization & Electrostatics | Parameterize small-molecule ligands and cofactors with OpenFF Sage SMIRNOFF force fields, assign AM1-BCC or Gasteiger partial charges, build an OpenFF Interchange and OpenMM System, and optionally export OpenMM XML, AMBER, and GROMACS files. |
| [PDB2PQR + APBS](ligand_parameterization_and_electrostatics/pdb2pqr_apbs/README.md) | `pdb2pqr_apbs` | Local inference | Ligand Parameterization & Electrostatics | Assign pH-dependent hydrogens, partial charges, and atomic radii using PDB2PQR (with PROPKA3 titration) and solve the Poisson-Boltzmann equation using APBS to obtain electrostatic potential summaries and OpenDX grids. |
| [AutoDock Vina](molecular_docking/autodock_vina/README.md) | `autodock_vina` | Local inference | Molecular Docking | Perform AutoDock Vina 1.2.3 molecular docking, score_only, or local_only minimization on inline PDBQT receptor and ligand files, or split a multi-model PDBQT with operation='split_pdbqt'. |
| [GNINA](molecular_docking/gnina/README.md) | `gnina` | Local inference | Molecular Docking | Run GNINA 1.3.3 CNN scoring, local minimization, or docking on inline receptor and ligand PDBQT files, or inspect built-in atom_types/terms tables with operation='query_table'. |
| [Uni-Dock](molecular_docking/unidock/README.md) | `unidock` | Local inference | Molecular Docking | Run Uni-Dock GPU/CPU protein-ligand docking or single-pose scoring with automated PDB-to-PDBQT receptor preparation (Open Babel) and SMILES/SDF-to-PDBQT ligand preparation (RDKit + Meeko). |
| [DynamicBind](molecular_docking/dynamicbind/README.md) | `dynamicbind` | Local inference | Molecular Docking | Induced-fit flexible protein-ligand docking and binding affinity prediction using DynamicBind. |
| [OpenMM](molecular_dynamics/openmm/README.md) | `openmm` | Report reader | Molecular Dynamics | Read PDB or mmCIF topology and one model’s coordinate bounds in OpenMM. No simulation. |
| [GROMACS](molecular_dynamics/gromacs/README.md) | `gromacs` | Report reader | Molecular Dynamics | Read GROMACS frame counts for an existing PDB or GRO file with gmx check. |
| [MDAnalysis](molecular_dynamics_analysis/mdanalysis/README.md) | `mdanalysis` | Report reader | Molecular Dynamics Analysis | Check all models of an existing PDB trajectory with MDAnalysis. Return coordinate bounds for a frame slice. |
| [PLIP](molecular_interactions/plip/README.md) | `plip` | Report reader | Molecular Interactions | Count sites and interactions in a PLIP XML report for one existing PDB model. |
| [ProLIF](molecular_interactions/prolif/README.md) | `prolif` | Local inference | Molecular Interactions | Count ProLIF contacts between two supplied MOL2 or SDF molecules sharing one coordinate frame. |
| [xTB](quantum_chemistry/xtb/README.md) | `xtb` | Local inference | Quantum Chemistry | Run semi-empirical GFN2-xTB, GFN1-xTB, or GFN-FF geometry optimization, single-point energy, or Hessian frequency calculations with optional ALPB implicit solvation. |
