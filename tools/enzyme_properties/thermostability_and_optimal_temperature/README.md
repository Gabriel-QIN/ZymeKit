# Thermostability & Optimal Temperature

Prediction of melting temperature (Tm), optimum temperature (Topt), and thermostability.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [TemStaPro](temstapro/README.md) | `temstapro` | Local inference | CPU · GPU | TemStaPro predicts protein thermostability probabilities across nine thresholds (40–80 °C) using ProtT5-XL embeddings and 45 ensemble MLP classifiers. |
| [Seq2Topt](seq2topt/README.md) | `seq2topt` | Local inference | CPU · GPU | Seq2Topt predicts enzyme optimum catalytic temperature (Topt) or melting temperature (Tm) in °C from sequence using ESM-2 8M and a multi-attention residual CNN. |
| [Seq2Tm](seq2tm/README.md) | `seq2tm` | Local inference | CPU · GPU | Seq2Tm predicts protein melting temperature (Tm, °C) from a single sequence using ESM-2 8M embeddings and MultiAttModel, and audits archived Tm CSV reports. |
