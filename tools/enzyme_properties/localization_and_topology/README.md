# Localization & Topology

Signal peptide detection and transmembrane topology prediction.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [SignalP](signalp/README.md) | `signalp` | License required | CPU | SignalP 6.0 predicts all five N-terminal signal peptide types and cleavage sites; this wrapper returns a BACKEND_UNAVAILABLE status with DTU web links. |
| [DeepTMHMM](deeptmhmm/README.md) | `deeptmhmm` | Local inference | CPU · GPU | DeepTMHMM predicts per-residue alpha-helical and beta-barrel membrane topology and signal peptides from FASTA using ESM-1b and a five-fold CRF ensemble. |
| [DeepSig](deepsig/README.md) | `deepsig` | Local inference | CPU · GPU | DeepSig predicts N-terminal signal peptides, transmembrane regions, and cleavage sites on CPU using organism-specific 20-CNN and 20-CRF ensembles. |
