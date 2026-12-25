# Molecular Modeling

Conformational dynamics, molecular docking, MD simulation, and interaction profiling. Contains **10 tools** across **5 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Conformational Dynamics](conformational_dynamics/README.md) | 3 | Normal mode analysis and generative equilibrium conformational sampling. |
| [Molecular Docking](molecular_docking/README.md) | 2 | Classical empirical and CNN-scored protein–ligand docking. |
| [Molecular Dynamics](molecular_dynamics/README.md) | 2 | GPU-accelerated molecular dynamics simulation engines. |
| [Molecular Dynamics Analysis](molecular_dynamics_analysis/README.md) | 1 | Trajectory parsing, conformational geometry, and MD analysis. |
| [Molecular Interactions](molecular_interactions/README.md) | 2 | Non-covalent protein–ligand interaction profiling and interaction fingerprints. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [ProDy](conformational_dynamics/prody/README.md) | `prody` | Report reader | Conformational Dynamics | ProDy analyzes protein structural dynamics via elastic network models and parses PDB models with chain and atom-subset filters. |
| [BioEmu](conformational_dynamics/bioemu/README.md) | `bioemu` | Report reader | Conformational Dynamics | BioEmu emulates protein equilibrium conformational ensembles from sequence, wrapped here as a plain protein FASTA validator and rewrapper. |
| [BioEmu2](conformational_dynamics/bioemu2/README.md) | `bioemu2` | Report reader | Conformational Dynamics | BioEmu2 is a biomolecular dynamics foundation model, wrapped here as a CPU reader and validator for paired mmCIF and XTC trajectories. |
| [AutoDock Vina](molecular_docking/autodock_vina/README.md) | `autodock_vina` | Local inference | Molecular Docking | AutoDock Vina predicts small-molecule binding poses and free energies in protein active sites and splits multi-model PDBQT files. |
| [GNINA](molecular_docking/gnina/README.md) | `gnina` | Local inference | Molecular Docking | GNINA performs deep-learning molecular docking, minimization, and 3D CNN pose scoring alongside empirical Vina affinity estimation. |
| [OpenMM](molecular_dynamics/openmm/README.md) | `openmm` | Report reader | Molecular Dynamics | OpenMM is a GPU-accelerated molecular simulation toolkit, wrapped here to inspect PDB and mmCIF topologies and coordinate bounds. |
| [GROMACS](molecular_dynamics/gromacs/README.md) | `gromacs` | Report reader | Molecular Dynamics | GROMACS is a high-performance molecular dynamics suite, wrapped here to audit PDB and GRO frame and box counts via gmx check. |
| [MDAnalysis](molecular_dynamics_analysis/mdanalysis/README.md) | `mdanalysis` | Report reader | Molecular Dynamics Analysis | MDAnalysis reads and analyzes molecular dynamics trajectories, wrapped here to validate PDB frames and compute sliced coordinate bounds. |
| [PLIP](molecular_interactions/plip/README.md) | `plip` | Report reader | Molecular Interactions | PLIP detects and classifies non-covalent protein-ligand interactions in 3D PDB complexes and reports binding-site and contact counts. |
| [ProLIF](molecular_interactions/prolif/README.md) | `prolif` | Local inference | Molecular Interactions | ProLIF encodes non-covalent protein-ligand interactions into geometric fingerprints and counts residue-pair contacts across 3D structures. |
