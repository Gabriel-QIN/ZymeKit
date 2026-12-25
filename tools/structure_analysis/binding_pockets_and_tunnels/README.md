# Binding Pockets & Tunnels

Ligand-binding pocket detection and active-site access tunnel geometry.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [P2Rank](p2rank/README.md) | `p2rank` | Local inference | CPU | P2Rank predicts ranked ligand-binding pockets on PDB or mmCIF protein surfaces using a random-forest classifier and validates existing prediction CSV reports. |
| [fpocket](fpocket/README.md) | `fpocket` | Local inference | CPU | fpocket detects and ranks geometric binding pockets on a PDB model via Voronoi alpha-spheres, reporting druggability, volume, SASA, and lining residues. |
| [CAVER](caver/README.md) | `caver` | Local inference | CPU | CAVER computes and ranks internal protein access tunnels from a PDB frame via 3D Voronoi pathfinding with configurable origin and probe geometry. |
