# Functional Annotation

EC number prediction, catalytic site and mechanism annotation, protein family classification, and reaction informatics.

## Categories

| Category | Tools | Description |
|---|---:|---|
| [Catalytic Mechanism](catalytic_mechanism/README.md) | 4 | Count distinct reaction IDs per EC in EnzymeMap v2 derived from BRENDA 2023 |
| [Catalytic Site Annotation](catalytic_site_annotation/README.md) | 5 | Reconcile counts, identifiers and optional array lengths in an archived EasIFA batch report |
| [Cofactor Prediction And Annotation](cofactor_prediction_and_annotation/README.md) | 2 | Classify a supplied protein record with the local DISCODE cofactor classifier |
| [Function And Ec Prediction](function_and_ec_prediction/README.md) | 9 | Predict EC numbers from a single protein sequence using CLEAN split100 (ESM-1b + LayerNormNet contrastive embeddings, max 1,022 residues), or validate an exported distance CSV with operation='inspect_report' |
| [Protein Family Classification](protein_family_classification/README.md) | 9 | Read local CATH 4 |
| [Reaction Informatics](reaction_informatics/README.md) | 12 | Encode an atom-mapped biochemical reaction with pretrained CLIPZyme and rank candidate enzymes from the screening index by cosine similarity |
