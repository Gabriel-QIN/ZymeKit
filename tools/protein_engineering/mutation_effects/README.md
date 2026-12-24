# Mutation Effects

Part of **[Protein Engineering](../README.md)**. Inverse folding sequence design, mutation ddG/effect scoring, and de novo protein/binder generation.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [esm1v](esm1v/README.md) | `esm1v` | Score single-site protein mutations using ESM-1v (esm1v_t33_650M_UR90S_1) zero-shot log-likelihood ratios. |
| [foldx](foldx/README.md) | `foldx` | Input schema for standalone FoldX empirical force-field operations (BuildModel, RepairPDB, Stability, AnalyseComplex). |
| [saprotdg](saprotdg/README.md) | `saprotdg` | Predict single-site mutation ΔΔG (ΔG_mutant - ΔG_wild_type) using SaProt-ddG with sequence-only masked structure toke... |
| [thermompnn](thermompnn/README.md) | `thermompnn` | Single-mutation thermodynamic stability change (ddG, kcal/mol) prediction using ThermoMPNN (thermoMPNN_default.pt). |
