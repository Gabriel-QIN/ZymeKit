# Mutation Effects

Zero-shot fitness scoring, evolutionary epistasis, and mutation stability change (ddG) prediction.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [FoldX](foldx/README.md) | `foldx` | License required | CPU | Compute protein mutation ddG, repair structures, evaluate stability, and analyze complexes using the FoldX empirical force field. |
| [ESM-1v](esm1v/README.md) | `esm1v` | Local inference | CPU · GPU | Score single-site protein mutations using ESM-1v (esm1v_t33_650M_UR90S_1) zero-shot log-likelihood ratios. |
| [ThermoMPNN](thermompnn/README.md) | `thermompnn` | Local inference | CPU · GPU | Single-mutation thermodynamic stability change (ddG, kcal/mol) prediction using ThermoMPNN (thermoMPNN_default.pt). |
| [SaProtDG](saprotdg/README.md) | `saprotdg` | Local inference | CPU · GPU | Predict single-site mutation ΔΔG (ΔG_mutant - ΔG_wild_type) using SaProt-ddG with sequence-only masked structure tokens ('#'). |
| [ProSST](prosst/README.md) | `prosst` | Local inference | CPU · GPU | Structure-aware zero-shot mutation effect scoring using AI4Protein/ProSST-20 with 3D structure quantization. |
| [GEMME](gemme/README.md) | `gemme` | Local inference | CPU | Predict single-site and combinatorial protein mutational effects using GEMME (JET2 evolutionary trace and global epistasis). |
