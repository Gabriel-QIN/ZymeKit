# Function & EC Prediction

Deep-learning Enzyme Commission (EC) number and Gene Ontology (GO) annotation.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [CLEAN](clean/README.md) | `clean` | Local inference | CPU · GPU | Predict EC numbers from a single protein sequence using CLEAN split100 (ESM-1b + LayerNormNet contrastive embeddings, max 1,022 residues), or validate an exported distance CSV with operation='inspect_report'. |
| [ProteInfer](proteinfer/README.md) | `proteinfer` | Report reader | CPU | Tally annotation types in an existing ProteInfer export. File inspection only. No model inference. |
| [GraphEC](graphec/README.md) | `graphec` | Local inference | CPU · GPU | Predict EC numbers and catalytic active-site residue scores from a protein chain PDB structure using the pretrained GraphEC 5-fold GNN ensembles (ProtT5-XL + DSSP + 10 A geometric residue graph), or validate a top-five GraphEC text export. |
| [HitEC](hit_ec/README.md) | `hit_ec` | Local inference | CPU · GPU | Predict level-4 EC numbers from a single protein sequence using HIT-EC v2.0.0 (hierarchical Transformer, max 1,023 residues), or inspect an exported trace with operation='inspect_report'. |
| [DeepFRI](deepfri/README.md) | `deepfri` | Local inference | CPU · GPU | Predict GO terms (CC, BP, MF) or EC numbers from a protein sequence (DeepCNN) or C-alpha structure (GraphConv) using DeepFRI pretrained models, run the fixed public reference benchmark, or inspect an exported CSV report. |
| [DPFunc](dpfunc/README.md) | `dpfunc` | Local inference | CPU · GPU | Predict Gene Ontology (GO) terms (CC, BP, MF) from a protein chain PDB structure and optional InterPro domain accessions using the pretrained DPFunc 3-fold ensemble (ESM-2 t33 + GCN + domain-guided attention), run the fixed 1UBI-A reference benchmark, or validate a DPFunc manifest. |
| [EnzGFM](enzgfm/README.md) | `enzgfm` | Report reader | CPU | Inspect chronological consistency of a saved EnzGFM trainer_state.json log. Returns event counts and step bounds only. No training or inference. |
