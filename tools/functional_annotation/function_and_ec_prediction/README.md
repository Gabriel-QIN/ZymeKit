# Function And Ec Prediction

Part of **[Functional Annotation](../README.md)**.

Assigning Enzyme Commission (EC) numbers and Gene Ontology (GO) terms reveals what chemical reaction an uncharacterized protein catalyzes. **Function and EC prediction** uses deep learning on sequences, domains, and structures to annotate orphan enzymes.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [clean](clean/README.md) | `clean` | Predict EC numbers from a single protein sequence using CLEAN split100 (ESM-1b + LayerNormNet contrastive embeddings,... |
| [clean_ec_filter](clean_ec_filter/README.md) | `clean_ec_filter` | Filter enzyme candidates by CLEAN EC prefix/exact match and distance cutoff, or evaluate paired archived CLEAN label ... |
| [deepfri](deepfri/README.md) | `deepfri` | Predict GO terms (CC, BP, MF) or EC numbers from a protein sequence (DeepCNN) or C-alpha structure (GraphConv) using ... |
| [dpfunc](dpfunc/README.md) | `dpfunc` | Predict Gene Ontology (GO) terms (CC, BP, MF) from a protein chain PDB structure and optional InterPro domain accessi... |
| [ec_agreement_filter](ec_agreement_filter/README.md) | `ec_agreement_filter` | Filter candidates by multi-predictor EC consensus at depth 1..4 and min_sources threshold, or summarize paired archiv... |
| [enzgfm](enzgfm/README.md) | `enzgfm` | Inspect chronological consistency of a saved EnzGFM trainer_state.json log. Returns event counts and step bounds only... |
| [graphec](graphec/README.md) | `graphec` | Predict EC numbers and catalytic active-site residue scores from a protein chain PDB structure using the pretrained G... |
| [hit_ec](hit_ec/README.md) | `hit_ec` | Predict level-4 EC numbers from a single protein sequence using HIT-EC v2.0.0 (hierarchical Transformer, max 1,023 re... |
| [proteinfer](proteinfer/README.md) | `proteinfer` | Tally annotation types in an existing ProteInfer export. File inspection only. No model inference. |
