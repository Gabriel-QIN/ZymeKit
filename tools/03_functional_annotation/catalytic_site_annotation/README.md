# Catalytic Site Annotation

Active-site residue prediction, catalytic motif matching, and mechanistic analysis.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [EnzyMM](enzymm/README.md) | `enzymm` | Local inference | CPU | Search a single PDB structure against M-CSA catalytic site templates with EnzyMM 0.5.0 (Singularity) and return ranked motif residue assignments and summary counts. |
| [M-CSA](mcsa/README.md) | `mcsa` | Database lookup | CPU | M-CSA ID to EC number via the EnzyMM cross-reference only. |
| [EasIFA](easifa/README.md) | `easifa` | Report reader | CPU | Reconcile counts, identifiers and optional array lengths in an archived EasIFA batch report. Only aggregate counts are returned. No model execution. |
| [MechFind](mechfind/README.md) | `mechfind` | Report reader | CPU | Count the dimensions and repetitions in a saved MechFind notebook display. No code or solver is run and no identifiers are returned. |
| [Squidly](squidly/README.md) | `squidly` | Report reader | CPU | Check group coverage and F1 arithmetic in an existing Squidly families_results CSV. Returns only aggregate file-quality counts. No inference. |
