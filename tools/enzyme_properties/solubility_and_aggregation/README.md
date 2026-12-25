# Solubility & Aggregation

Prediction of recombinant protein solubility, surface hot spots, and 3D aggregation propensity.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [NetSolP](netsolp/README.md) | `netsolp` | Local inference | CPU · GPU | Predict E. coli protein solubility and usability probabilities using the official quantized NetSolP-D ONNX models (ESM-1b distilled), or verify exported five-model CSV averages with operation='inspect_report'. |
| [PLM_Sol](plm_sol/README.md) | `plm_sol` | Local inference | CPU · GPU | Predict binary E. coli protein solubility using PLM-Sol (ProtT5-XL-UniRef50 per-residue embeddings plus official biLSTM/TextCNN classifier, min 9 residues), or inspect exported PLM_Sol JSON reports with operation='inspect_report'. |
| [ProtSolM](protsolm/README.md) | `protsolm` | Local inference | CPU · GPU | Predict binary protein solubility using ProtSolM (ESM-2 650M embeddings, ProtSSN k20_h512 EGNN, and DSSP/mdtraj structural features; optional automatic ESMFold v1 folding when pdb_path is omitted), or inspect exported logits with operation='inspect_report'. |
| [Aggrescan3D](aggrescan3d/README.md) | `aggrescan3d` | Local inference | CPU | Compute structure-based protein aggregation propensity scores (A3D) in static mode using the Python 3 port of Aggrescan3D (aggrescan3d_py3) and bundled FreeSASA. |
| [CamSol](camsol/README.md) | `camsol` | Local inference | CPU | Compute intrinsic and structure-corrected CamSol protein solubility profiles, identify solvent-exposed poorly soluble surface patches via FreeSASA and 10 A spatial neighborhood weighting, and suggest rational solubility-enhancing mutations. |
