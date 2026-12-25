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

| Tool | Key | Subcategory | Description |
|---|---|---|---|
| [ProDy](conformational_dynamics/prody/README.md) | `prody` | Conformational Dynamics | Count atoms, chains and residues from one PDB model using ProDy chain and atom filters. |
| [BioEmu](conformational_dynamics/bioemu/README.md) | `bioemu` | Conformational Dynamics | BioEmu is a generative equilibrium ensemble model that samples thousands of statistically independent protein conformations from a single amino-acid sequence,... |
| [BioEmu2](conformational_dynamics/bioemu2/README.md) | `bioemu2` | Conformational Dynamics | BioEmu2 extends score-based generative equilibrium ensemble modeling with improved sampling efficiency and conditioning, enabling faster exploration of alternative... |
| [AutoDock Vina](molecular_docking/autodock_vina/README.md) | `autodock_vina` | Molecular Docking | AutoDock Vina is one of the most widely used open-source molecular docking engines for predicting small-molecule binding poses and estimating binding free energies... |
| [GNINA](molecular_docking/gnina/README.md) | `gnina` | Molecular Docking | GNINA is a deep-learning molecular docking framework that extends AutoDock Vina with 3D convolutional neural network (CNN) scoring functions to improve pose... |
| [OpenMM](molecular_dynamics/openmm/README.md) | `openmm` | Molecular Dynamics | Read PDB or mmCIF topology and one model’s coordinate bounds in OpenMM. |
| [GROMACS](molecular_dynamics/gromacs/README.md) | `gromacs` | Molecular Dynamics | Read GROMACS frame counts for an existing PDB or GRO file with gmx check. |
| [MDAnalysis](molecular_dynamics_analysis/mdanalysis/README.md) | `mdanalysis` | Molecular Dynamics Analysis | Check all models of an existing PDB trajectory with MDAnalysis. |
| [PLIP](molecular_interactions/plip/README.md) | `plip` | Molecular Interactions | Count sites and interactions in a PLIP XML report for one existing PDB model. |
| [ProLIF](molecular_interactions/prolif/README.md) | `prolif` | Molecular Interactions | Count ProLIF contacts between two supplied MOL2 or SDF molecules sharing one coordinate frame. |
