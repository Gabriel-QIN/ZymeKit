# Function & EC Prediction

Deep-learning Enzyme Commission (EC) number and Gene Ontology (GO) annotation.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [CLEAN](clean/README.md) | `clean` | Local inference | CPU · GPU | CLEAN predicts EC numbers from single protein sequences using ESM-1b contrastive embeddings and maximum-separation clustering, or audits distance CSVs. |
| [ProteInfer](proteinfer/README.md) | `proteinfer` | Report reader | CPU | ProteInfer inspects existing ProteInfer TSV exports to tally predicted annotations by namespace and description coverage without running inference. |
| [GraphEC](graphec/README.md) | `graphec` | Local inference | CPU · GPU | GraphEC predicts EC numbers across 5,106 classes and per-residue active-site scores from single-chain PDB structures using geometric GNN ensembles. |
| [HitEC](hit_ec/README.md) | `hit_ec` | Local inference | CPU · GPU | HitEC predicts ranked level-4 EC numbers from single protein sequences up to 1,023 residues using a hierarchical Transformer, or validates trace exports. |
| [DeepFRI](deepfri/README.md) | `deepfri` | Local inference | CPU · GPU | DeepFRI predicts GO terms (CC, BP, MF) and EC numbers from protein sequences or C-alpha PDB structures using DeepCNN and GraphConv models. |
| [DPFunc](dpfunc/README.md) | `dpfunc` | Local inference | CPU · GPU | DPFunc predicts Gene Ontology terms (CC, BP, MF) from single-chain PDB structures and optional InterPro domains using ESM-2 and a 3-fold GNN ensemble. |
| [EnzGFM](enzgfm/README.md) | `enzgfm` | Report reader | CPU | EnzGFM audits chronological consistency of archived trainer_state.json logs under the schema, with optional standalone Python embedding in api.py. |
