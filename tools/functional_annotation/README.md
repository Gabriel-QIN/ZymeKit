# Functional Annotation

EC/GO prediction, catalytic sites, protein families, and reaction informatics. Contains **35 tools** across **6 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Catalytic Mechanism Databases](catalytic_mechanism/README.md) | 4 | Curated biochemical reaction, kinetics, and mechanism databases. |
| [Catalytic Site Annotation](catalytic_site_annotation/README.md) | 5 | Active-site residue prediction, catalytic motif matching, and mechanistic analysis. |
| [Cofactor Prediction & Annotation](cofactor_prediction_and_annotation/README.md) | 1 | Prediction and annotation of enzyme cofactor-binding domains. |
| [Function & EC Prediction](function_and_ec_prediction/README.md) | 7 | Deep-learning Enzyme Commission (EC) number and Gene Ontology (GO) annotation. |
| [Protein Family Classification](protein_family_classification/README.md) | 9 | Curated domain, fold, and enzyme family databases and scanners. |
| [Reaction Informatics](reaction_informatics/README.md) | 9 | Reaction fingerprints, atom mapping, enzyme–reaction retrieval, and cheminformatics. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [Rhea](catalytic_mechanism/rhea/README.md) | `rhea` | Database lookup | Catalytic Mechanism Databases | Rhea looks up an exact numeric Rhea reaction identifier in a local TSV snapshot and returns the stored record without inferring missing EC values. |
| [BRENDA](catalytic_mechanism/brenda/README.md) | `brenda` | Database lookup | Catalytic Mechanism Databases | BRENDA counts distinct stored reaction IDs for a four-level EC number from a local EnzymeMap v2 archive derived from BRENDA 2023. |
| [SABIO-RK](catalytic_mechanism/sabio_rk/README.md) | `sabio_rk` | Database lookup | Catalytic Mechanism Databases | SABIO-RK looks up EC name and classification metadata, including provisional level-4 codes, from a local snapshot without kinetic measurements. |
| [KEGG Reaction](catalytic_mechanism/kegg_reaction/README.md) | `kegg_reaction` | Database lookup | Catalytic Mechanism Databases | KEGG Reaction looks up a reaction title and optional full description by R-number accession from a local KEGG reaction list. |
| [EnzyMM](catalytic_site_annotation/enzymm/README.md) | `enzymm` | Local inference | Catalytic Site Annotation | EnzyMM scans a single PDB structure against M-CSA 3D catalytic site templates using PyJess geometric subgraph matching to return ranked motif hits. |
| [M-CSA](catalytic_site_annotation/mcsa/README.md) | `mcsa` | Database lookup | Catalytic Site Annotation | M-CSA maps an M-CSA identifier to its associated EC number offline using the local EnzyMM M-CSA/EC cross-reference table. |
| [EasIFA](catalytic_site_annotation/easifa/README.md) | `easifa` | Report reader | Catalytic Site Annotation | EasIFA reconciles counts and array lengths in archived EasIFA batch_results.json reports under the schema, with optional standalone inference in api.py. |
| [MechFind](catalytic_site_annotation/mechfind/README.md) | `mechfind` | Report reader | Catalytic Site Annotation | MechFind inspects saved notebook display outputs under the schema without running the solver, with optional standalone mechanism prediction in api.py. |
| [Squidly](catalytic_site_annotation/squidly/README.md) | `squidly` | Report reader | Catalytic Site Annotation | Squidly checks group coverage and F1 arithmetic in archived benchmark CSVs under the schema, with optional standalone residue prediction in api.py. |
| [DISCODE](cofactor_prediction_and_annotation/discode/README.md) | `discode` | Local inference | Cofactor Prediction & Annotation | DISCODE predicts independent binary NAD and NADP cofactor binding calls from a single protein sequence using ESM-2 35M and a Transformer head. |
| [CLEAN](function_and_ec_prediction/clean/README.md) | `clean` | Local inference | Function & EC Prediction | CLEAN predicts EC numbers from single protein sequences using ESM-1b contrastive embeddings and maximum-separation clustering, or audits distance CSVs. |
| [ProteInfer](function_and_ec_prediction/proteinfer/README.md) | `proteinfer` | Report reader | Function & EC Prediction | ProteInfer inspects existing ProteInfer TSV exports to tally predicted annotations by namespace and description coverage without running inference. |
| [GraphEC](function_and_ec_prediction/graphec/README.md) | `graphec` | Local inference | Function & EC Prediction | GraphEC predicts EC numbers across 5,106 classes and per-residue active-site scores from single-chain PDB structures using geometric GNN ensembles. |
| [HitEC](function_and_ec_prediction/hit_ec/README.md) | `hit_ec` | Local inference | Function & EC Prediction | HitEC predicts ranked level-4 EC numbers from single protein sequences up to 1,023 residues using a hierarchical Transformer, or validates trace exports. |
| [DeepFRI](function_and_ec_prediction/deepfri/README.md) | `deepfri` | Local inference | Function & EC Prediction | DeepFRI predicts GO terms (CC, BP, MF) and EC numbers from protein sequences or C-alpha PDB structures using DeepCNN and GraphConv models. |
| [DPFunc](function_and_ec_prediction/dpfunc/README.md) | `dpfunc` | Local inference | Function & EC Prediction | DPFunc predicts Gene Ontology terms (CC, BP, MF) from single-chain PDB structures and optional InterPro domains using ESM-2 and a 3-fold GNN ensemble. |
| [EnzGFM](function_and_ec_prediction/enzgfm/README.md) | `enzgfm` | Report reader | Function & EC Prediction | EnzGFM audits chronological consistency of archived trainer_state.json logs under the schema, with optional standalone Python embedding in api.py. |
| [InterProScan](protein_family_classification/interproscan/README.md) | `interproscan` | Report reader | Protein Family Classification | InterProScan summarizes match locations by member database in InterProScan TSV exports, with optional standalone Nextflow scanning in Python. |
| [Pfam](protein_family_classification/pfam/README.md) | `pfam` | Database lookup | Protein Family Classification | Pfam retrieves Pfam-A 39.0 protein family metadata by accession from a local snapshot without running HMM searches or network requests. |
| [dbCAN](protein_family_classification/dbcan/README.md) | `dbcan` | Local inference | Protein Family Classification | dbCAN annotates carbohydrate-active enzymes from protein FASTA sequences into CAZy families and summarizes consensus counts from overview tables. |
| [MEROPS](protein_family_classification/merops/README.md) | `merops` | Database lookup | Protein Family Classification | MEROPS looks up peptidase family and subfamily reference records by family code from a local MEROPS snapshot. |
| [ESTHER](protein_family_classification/esther/README.md) | `esther` | Database lookup | Protein Family Classification | ESTHER lists alpha/beta-hydrolase superfamily family names matching a given prefix from a local ESTHER catalog snapshot. |
| [CAZy](protein_family_classification/cazy/README.md) | `cazy` | Database lookup | Protein Family Classification | CAZy retrieves carbohydrate-active enzyme family cross-references and substrate mappings from a local dbCAN subset table. |
| [PANTHER](protein_family_classification/panther/README.md) | `panther` | Database lookup | Protein Family Classification | PANTHER reads PANTHER 17.0 PAINT phylogenetic annotation records for three bundled local protein families. |
| [CATH](protein_family_classification/cath/README.md) | `cath` | Database lookup | Protein Family Classification | CATH looks up local CATH 4.3.0 hierarchical structural domain classifications by PDB identifier. |
| [SCOPe](protein_family_classification/scope/README.md) | `scope` | Database lookup | Protein Family Classification | SCOPe retrieves local SCOPe 2.08 structural domain classifications for a given PDB identifier. |
| [SelenzymeRF](reaction_informatics/selenzymerf/README.md) | `selenzymerf` | Local inference | Reaction Informatics | SelenzymeRF ranks candidate enzymes for a query reaction SMILES using atom-mapped fragment similarity, or looks up MetaNetX reaction cross-references. |
| [ClipZyme](reaction_informatics/clipzyme/README.md) | `clipzyme` | Local inference | Reaction Informatics | ClipZyme encodes atom-mapped reaction SMILES into 1,280-dimensional contrastive embeddings to rank candidate enzymes from a local screening index. |
| [Reaction2EC](reaction_informatics/reaction2ec/README.md) | `reaction2ec` | Database lookup | Reaction Informatics | Reaction2EC maps reaction SMILES or Rhea identifiers to EC numbers offline using local Rhea reaction tables and component-trigram similarity. |
| [EnzymeCAGE](reaction_informatics/enzymecage/README.md) | `enzymecage` | Local inference | Reaction Informatics | EnzymeCAGE scores enzyme-reaction compatibility over precomputed GVP pocket, ESM-C, and DRFP feature bundles using a pretrained geometric model. |
| [Reaction2Enzyme](reaction_informatics/reaction2enzyme/README.md) | `reaction2enzyme` | Database lookup | Reaction Informatics | Reaction2Enzyme retrieves UniProt enzyme accessions from reaction SMILES or Rhea IDs offline using local Rhea tables and component-trigram matching. |
| [RXNMapper](reaction_informatics/rxnmapper/README.md) | `rxnmapper` | Local inference | Reaction Informatics | RXNMapper performs unsupervised atom-to-atom mapping on a reaction SMILES using an ALBERT Transformer and returns the mapped reaction and confidence. |
| [DRFP](reaction_informatics/drfp/README.md) | `drfp` | Local inference | Reaction Informatics | DRFP computes an alignment-free binary differential reaction fingerprint from a single reaction SMILES with configurable width and radius options. |
| [RXNFP](reaction_informatics/rxnfp/README.md) | `rxnfp` | Local inference | Reaction Informatics | RXNFP encodes a reaction SMILES into a 256-dimensional BERT fingerprint or returns ranked softmax reaction class scores over 50 classes. |
| [RDKit](reaction_informatics/rdkit/README.md) | `rdkit` | Local inference | Reaction Informatics | RDKit parses a single inline SMILES or SDF record to compute its molecular formula, average molecular mass, and optional exact monoisotopic mass. |
