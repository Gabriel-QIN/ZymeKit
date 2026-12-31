# Molecular Docking

Classical empirical, GPU-accelerated, induced-fit, and CNN-scored protein-ligand docking.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [AutoDock Vina](autodock_vina/README.md) | `autodock_vina` | Local inference | CPU | Perform AutoDock Vina 1.2.3 molecular docking, score_only, or local_only minimization on inline PDBQT receptor and ligand files, or split a multi-model PDBQT with operation='split_pdbqt'. |
| [GNINA](gnina/README.md) | `gnina` | Local inference | CPU · GPU | Run GNINA 1.3.3 CNN scoring, local minimization, or docking on inline receptor and ligand PDBQT files, or inspect built-in atom_types/terms tables with operation='query_table'. |
| [Uni-Dock](unidock/README.md) | `unidock` | Local inference | CPU · GPU | Run Uni-Dock GPU/CPU protein-ligand docking or single-pose scoring with automated PDB-to-PDBQT receptor preparation (Open Babel) and SMILES/SDF-to-PDBQT ligand preparation (RDKit + Meeko). |
| [DynamicBind](dynamicbind/README.md) | `dynamicbind` | Local inference | CPU · GPU | Induced-fit flexible protein-ligand docking and binding affinity prediction using DynamicBind. |
