# Binding Pockets & Tunnels

Ligand-binding pocket detection and active-site access tunnel geometry.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [P2Rank](p2rank/README.md) | `p2rank` | Local inference | CPU | Predict ligand-binding pockets from an inline PDB or mmCIF structure using P2Rank 2.5.1, or validate an existing predictions CSV with operation='inspect_report'. |
| [fpocket](fpocket/README.md) | `fpocket` | Local inference | CPU | Detect and rank binding pockets with druggability scores, volumes, SASA, centers, and lining residues on one PDB model using fpocket. |
| [CAVER](caver/README.md) | `caver` | Local inference | CPU | Compute and rank protein tunnel profiles for one PDB frame using CAVER 3.0.3 with configurable starting point and probe geometry. |
