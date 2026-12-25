# Mutation Effects

Zero-shot fitness scoring and mutation-induced stability change (ΔΔG) prediction.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [FoldX](foldx/README.md) | `foldx` | License required | CPU | FoldX is an empirical force-field suite that predicts protein stability, mutation ddG, and complex binding energetics from 3D structures. |
| [ESM-1v](esm1v/README.md) | `esm1v` | Local inference | CPU · GPU | ESM-1v is a 650M-parameter protein language model that scores single-site mutation effects zero-shot using evolutionary log-likelihood ratios. |
| [ThermoMPNN](thermompnn/README.md) | `thermompnn` | Local inference | CPU · GPU | ThermoMPNN is a transfer-learned graph neural network that predicts single-mutation thermodynamic stability changes (ddG) from 3D protein structures. |
| [SaProtDG](saprotdg/README.md) | `saprotdg` | Local inference | CPU · GPU | SaProtDG is a structure-aware protein language model fine-tuned on mega-scale folding data to predict absolute stability (dG) and mutation ddG. |
