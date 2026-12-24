# Catalytic Mechanism

Part of **[Functional Annotation](../README.md)**.

Curated biochemical databases record the exact substrates, products, cofactors, and kinetic measurements for characterized enzymes. **Catalytic mechanism lookup** grounds computational predictions in verified experimental reactions from BRENDA, Rhea, KEGG, and SABIO-RK.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [brenda](brenda/README.md) | `brenda` | Count distinct reaction IDs per EC in EnzymeMap v2 derived from BRENDA 2023. |
| [kegg_reaction](kegg_reaction/README.md) | `kegg_reaction` | Read a KEGG reaction title and optionally preserve the complete description from a local list. |
| [rhea](rhea/README.md) | `rhea` | Look up one exact ID in a local Rhea TSV. A blank EC column is preserved. The reviewed snapshot has no populated EC e... |
| [sabio_rk](sabio_rk/README.md) | `sabio_rk` | Read the name and classification metadata for one SABIO-RK EC key, including provisional codes. No kinetic measuremen... |
