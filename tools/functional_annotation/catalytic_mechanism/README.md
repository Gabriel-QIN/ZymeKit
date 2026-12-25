# Catalytic Mechanism Databases

Curated biochemical reaction, kinetics, and mechanism databases.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [Rhea](rhea/README.md) | `rhea` | Database lookup | CPU | Rhea looks up an exact numeric Rhea reaction identifier in a local TSV snapshot and returns the stored record without inferring missing EC values. |
| [BRENDA](brenda/README.md) | `brenda` | Database lookup | CPU | BRENDA counts distinct stored reaction IDs for a four-level EC number from a local EnzymeMap v2 archive derived from BRENDA 2023. |
| [SABIO-RK](sabio_rk/README.md) | `sabio_rk` | Database lookup | CPU | SABIO-RK looks up EC name and classification metadata, including provisional level-4 codes, from a local snapshot without kinetic measurements. |
| [KEGG Reaction](kegg_reaction/README.md) | `kegg_reaction` | Database lookup | CPU | KEGG Reaction looks up a reaction title and optional full description by R-number accession from a local KEGG reaction list. |
