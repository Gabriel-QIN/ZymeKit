# Catalytic Mechanism Databases

Curated biochemical reaction, kinetics, and mechanism databases.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [Rhea](rhea/README.md) | `rhea` | Database lookup | CPU | Look up one exact ID in a local Rhea TSV. A blank EC column is preserved. The reviewed snapshot has no populated EC entries. |
| [BRENDA](brenda/README.md) | `brenda` | Database lookup | CPU | Count distinct reaction IDs per EC in EnzymeMap v2 derived from BRENDA 2023. |
| [SABIO-RK](sabio_rk/README.md) | `sabio_rk` | Database lookup | CPU | Read the name and classification metadata for one SABIO-RK EC key, including provisional codes. No kinetic measurements are returned. |
| [KEGG Reaction](kegg_reaction/README.md) | `kegg_reaction` | Database lookup | CPU | Read a KEGG reaction title and optionally preserve the complete description from a local list. |
