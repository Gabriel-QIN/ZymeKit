# Functional Annotation

EC/GO prediction, catalytic sites, protein and BGC families, and reaction informatics. Contains **37 tools** across **6 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Catalytic Mechanism Databases](catalytic_mechanism/README.md) | 4 | Curated biochemical reaction, kinetics, and mechanism databases. |
| [Catalytic Site Annotation](catalytic_site_annotation/README.md) | 5 | Active-site residue prediction, catalytic motif matching, and mechanistic analysis. |
| [Cofactor Prediction & Annotation](cofactor_prediction_and_annotation/README.md) | 1 | Prediction and annotation of enzyme cofactor-binding domains. |
| [Function & EC Prediction](function_and_ec_prediction/README.md) | 7 | Deep-learning Enzyme Commission (EC) number and Gene Ontology (GO) annotation. |
| [Protein Family Classification](protein_family_classification/README.md) | 11 | Curated domain, CAZyme, plastic-active enzyme, peptidase, and biosynthetic cluster scanners and databases. |
| [Reaction Informatics](reaction_informatics/README.md) | 9 | Reaction fingerprints, atom mapping, enzyme-reaction retrieval, and cheminformatics. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [Rhea](catalytic_mechanism/rhea/README.md) | `rhea` | Database lookup | Catalytic Mechanism Databases | Look up one exact ID in a local Rhea TSV. A blank EC column is preserved. The reviewed snapshot has no populated EC entries. |
| [BRENDA](catalytic_mechanism/brenda/README.md) | `brenda` | Database lookup | Catalytic Mechanism Databases | Count distinct reaction IDs per EC in EnzymeMap v2 derived from BRENDA 2023. |
| [SABIO-RK](catalytic_mechanism/sabio_rk/README.md) | `sabio_rk` | Database lookup | Catalytic Mechanism Databases | Read the name and classification metadata for one SABIO-RK EC key, including provisional codes. No kinetic measurements are returned. |
| [KEGG Reaction](catalytic_mechanism/kegg_reaction/README.md) | `kegg_reaction` | Database lookup | Catalytic Mechanism Databases | Read a KEGG reaction title and optionally preserve the complete description from a local list. |
| [EnzyMM](catalytic_site_annotation/enzymm/README.md) | `enzymm` | Local inference | Catalytic Site Annotation | Search a single PDB structure against M-CSA catalytic site templates with EnzyMM 0.5.0 (Singularity) and return ranked motif residue assignments and summary counts. |
| [M-CSA](catalytic_site_annotation/mcsa/README.md) | `mcsa` | Database lookup | Catalytic Site Annotation | M-CSA ID to EC number via the EnzyMM cross-reference only. |
| [EasIFA](catalytic_site_annotation/easifa/README.md) | `easifa` | Report reader | Catalytic Site Annotation | Reconcile counts, identifiers and optional array lengths in an archived EasIFA batch report. Only aggregate counts are returned. No model execution. |
| [MechFind](catalytic_site_annotation/mechfind/README.md) | `mechfind` | Report reader | Catalytic Site Annotation | Count the dimensions and repetitions in a saved MechFind notebook display. No code or solver is run and no identifiers are returned. |
| [Squidly](catalytic_site_annotation/squidly/README.md) | `squidly` | Report reader | Catalytic Site Annotation | Check group coverage and F1 arithmetic in an existing Squidly families_results CSV. Returns only aggregate file-quality counts. No inference. |
| [DISCODE](cofactor_prediction_and_annotation/discode/README.md) | `discode` | Local inference | Cofactor Prediction & Annotation | Classify a supplied protein record with the local DISCODE cofactor classifier. Return only the two independent NAD and NADP decisions. |
| [CLEAN](function_and_ec_prediction/clean/README.md) | `clean` | Local inference | Function & EC Prediction | Predict EC numbers from a single protein sequence using CLEAN split100 (ESM-1b + LayerNormNet contrastive embeddings, max 1,022 residues), or validate an exported distance CSV with operation='inspect_report'. |
| [ProteInfer](function_and_ec_prediction/proteinfer/README.md) | `proteinfer` | Report reader | Function & EC Prediction | Tally annotation types in an existing ProteInfer export. File inspection only. No model inference. |
| [GraphEC](function_and_ec_prediction/graphec/README.md) | `graphec` | Local inference | Function & EC Prediction | Predict EC numbers and catalytic active-site residue scores from a protein chain PDB structure using the pretrained GraphEC 5-fold GNN ensembles (ProtT5-XL + DSSP + 10 A geometric residue graph), or validate a top-five GraphEC text export. |
| [HitEC](function_and_ec_prediction/hit_ec/README.md) | `hit_ec` | Local inference | Function & EC Prediction | Predict level-4 EC numbers from a single protein sequence using HIT-EC v2.0.0 (hierarchical Transformer, max 1,023 residues), or inspect an exported trace with operation='inspect_report'. |
| [DeepFRI](function_and_ec_prediction/deepfri/README.md) | `deepfri` | Local inference | Function & EC Prediction | Predict GO terms (CC, BP, MF) or EC numbers from a protein sequence (DeepCNN) or C-alpha structure (GraphConv) using DeepFRI pretrained models, run the fixed public reference benchmark, or inspect an exported CSV report. |
| [DPFunc](function_and_ec_prediction/dpfunc/README.md) | `dpfunc` | Local inference | Function & EC Prediction | Predict Gene Ontology (GO) terms (CC, BP, MF) from a protein chain PDB structure and optional InterPro domain accessions using the pretrained DPFunc 3-fold ensemble (ESM-2 t33 + GCN + domain-guided attention), run the fixed 1UBI-A reference benchmark, or validate a DPFunc manifest. |
| [EnzGFM](function_and_ec_prediction/enzgfm/README.md) | `enzgfm` | Report reader | Function & EC Prediction | Inspect chronological consistency of a saved EnzGFM trainer_state.json log. Returns event counts and step bounds only. No training or inference. |
| [InterProScan](protein_family_classification/interproscan/README.md) | `interproscan` | Report reader | Protein Family Classification | Count match locations by analysis in a protein TSV export. |
| [Pfam](protein_family_classification/pfam/README.md) | `pfam` | Database lookup | Protein Family Classification | Read Pfam-A 39.0 family metadata by accession. |
| [dbCAN](protein_family_classification/dbcan/README.md) | `dbcan` | Local inference | Protein Family Classification | Run real dbCAN CAZyme annotation on protein FASTA or summarize an existing overview.tsv report. |
| [MEROPS](protein_family_classification/merops/README.md) | `merops` | Database lookup | Protein Family Classification | MEROPS family and subfamily examples. |
| [ESTHER](protein_family_classification/esther/README.md) | `esther` | Database lookup | Protein Family Classification | ESTHER family names by prefix. |
| [CAZy](protein_family_classification/cazy/README.md) | `cazy` | Database lookup | Protein Family Classification | CAZy family cross-references in the local dbCAN subset. |
| [PANTHER](protein_family_classification/panther/README.md) | `panther` | Database lookup | Protein Family Classification | PAINT annotations for three local PANTHER families only. |
| [CATH](protein_family_classification/cath/README.md) | `cath` | Database lookup | Protein Family Classification | Read local CATH 4.3.0 domain classes. |
| [SCOPe](protein_family_classification/scope/README.md) | `scope` | Database lookup | Protein Family Classification | Read SCOPe domain assignments by PDB ID. |
| [PAZy](protein_family_classification/pazy/README.md) | `pazy` | Database lookup | Protein Family Classification | Offline PAZy (Plastics-Active Enzymes Database) lookup, metadata filter, and sequence similarity search. |
| [antiSMASH](protein_family_classification/antismash/README.md) | `antismash` | Local inference | Protein Family Classification | Detect and annotate biosynthetic gene clusters (BGCs) with antiSMASH 7.x or inspect existing antiSMASH JSON/GenBank reports. |
| [SelenzymeRF](reaction_informatics/selenzymerf/README.md) | `selenzymerf` | Local inference | Reaction Informatics | Retrieve and rank candidate enzymes for a query reaction SMILES using SelenzymeRF (RXNMapper atom mapping plus Morgan and reacting-fragment similarity), or look up one MetaNetX reaction with operation='lookup_reaction'. |
| [ClipZyme](reaction_informatics/clipzyme/README.md) | `clipzyme` | Local inference | Reaction Informatics | Encode an atom-mapped biochemical reaction with pretrained CLIPZyme and rank candidate enzymes from the screening index by cosine similarity. |
| [Reaction2EC](reaction_informatics/reaction2ec/README.md) | `reaction2ec` | Database lookup | Reaction Informatics | Search EC numbers by Rhea reaction SMILES (exact and similarity-ranked against rhea-reaction-smiles.tsv) or look up exact EC cross-references by Rhea identifier. |
| [EnzymeCAGE](reaction_informatics/enzymecage/README.md) | `enzymecage` | Local inference | Reaction Informatics | Score enzyme-reaction compatibility pairs using pretrained EnzymeCAGE (GVP geometric pocket + ESM-C 600M + DRFP features). |
| [Reaction2Enzyme](reaction_informatics/reaction2enzyme/README.md) | `reaction2enzyme` | Database lookup | Reaction Informatics | Search UniProt enzyme accessions by Rhea reaction SMILES (exact and similarity-ranked against rhea-reaction-smiles.tsv) or look up exact accessions by Rhea identifier. |
| [RXNMapper](reaction_informatics/rxnmapper/README.md) | `rxnmapper` | Local inference | Reaction Informatics | Map atoms in one supplied reaction SMILES with RXNMapper. Report the actual ALBERT device. |
| [DRFP](reaction_informatics/drfp/README.md) | `drfp` | Local inference | Reaction Informatics | Compute a binary DRFP reaction fingerprint with selectable width, radius, ring, rooting and hydrogen options. |
| [RXNFP](reaction_informatics/rxnfp/README.md) | `rxnfp` | Local inference | Reaction Informatics | Compute a 256-element RXNFP fingerprint by default or classify one reaction SMILES with task=classify. The classifier returns ranked numeric class IDs and softmax scores over 50 outputs. |
| [RDKit](reaction_informatics/rdkit/README.md) | `rdkit` | Local inference | Reaction Informatics | Calculate molecular formula and average mass with RDKit from one inline SMILES or SDF record. Exact mass and isotope-aware formulas are optional. |
