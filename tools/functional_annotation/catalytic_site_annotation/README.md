# Catalytic Site Annotation

Active-site residue prediction, catalytic motif matching, and mechanistic analysis.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [EnzyMM](enzymm/README.md) | `enzymm` | Local inference | CPU | EnzyMM scans a single PDB structure against M-CSA 3D catalytic site templates using PyJess geometric subgraph matching to return ranked motif hits. |
| [M-CSA](mcsa/README.md) | `mcsa` | Database lookup | CPU | M-CSA maps an M-CSA identifier to its associated EC number offline using the local EnzyMM M-CSA/EC cross-reference table. |
| [EasIFA](easifa/README.md) | `easifa` | Report reader | CPU | EasIFA reconciles counts and array lengths in archived EasIFA batch_results.json reports under the schema, with optional standalone inference in api.py. |
| [MechFind](mechfind/README.md) | `mechfind` | Report reader | CPU | MechFind inspects saved notebook display outputs under the schema without running the solver, with optional standalone mechanism prediction in api.py. |
| [Squidly](squidly/README.md) | `squidly` | Report reader | CPU | Squidly checks group coverage and F1 arithmetic in archived benchmark CSVs under the schema, with optional standalone residue prediction in api.py. |
