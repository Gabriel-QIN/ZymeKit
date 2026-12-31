# Thermostability & Optimal Temperature

Prediction of melting temperature (Tm), optimum temperature (Topt), and thermostability.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [TemStaPro](temstapro/README.md) | `temstapro` | Local inference | CPU · GPU | Predict protein thermostability across nine temperature thresholds (40-80 °C) using TemStaPro (ProtT5-XL-UniRef50 embeddings plus 45 ensemble MLP classifiers), or inspect an exported JSON report with operation='inspect_report'. |
| [Seq2Topt](seq2topt/README.md) | `seq2topt` | Local inference | CPU · GPU | Predict enzyme optimum temperature (Topt) or melting temperature (Tm) in degrees Celsius using Seq2Topt/Seq2Tm (ESM-2 8M embeddings plus multi-attention residual CNN, max 1,022 residues), or inspect paired benchmark CSVs with operation='inspect_report'. |
| [Seq2Tm](seq2tm/README.md) | `seq2tm` | Local inference | CPU · GPU | Predict enzyme melting temperature (Tm, in degrees Celsius) from a single protein sequence using standalone Seq2Tm (ESM-2 8M + MultiAttModel), or inspect an archived CSV report with operation='inspect_report'. |
