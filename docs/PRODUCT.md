# ZymeKit Product Overview

## 1. Positioning

**ZymeKit** is a universal computational infrastructure for enzyme discovery and engineering. It unifies **126 specialized computational biology, cheminformatics, and deep-learning tools** across **7 scientific modules** behind one typed Python API, one CLI, runnable Jupyter notebooks, and a local Model Context Protocol (MCP) server—while keeping every tool isolated in its own runtime environment.

## 2. Target Users & Core Use Cases

- **Enzyme discovery & metagenomic mining teams** screening uncharacterized sequences for homology, EC/GO function, reaction compatibility, catalytic residues, and optimal operating conditions (`pHopt`, `Topt`, `Tm`).
- **Protein & metabolic engineers** designing stabilized, soluble, active-site-constrained enzyme variants using 3D structure prediction, pocket/tunnel/metal-site analysis, inverse folding, and `ddG` mutation scoring.
- **AI scientific agents & workflow developers** needing deterministic JSON schemas, honest structured failure codes (`BACKEND_UNAVAILABLE`), GPU-0 concurrency isolation, and zero-import-overhead tool discovery over MCP stdio.

## 3. Core Capabilities (7 Modules / 126 Tools)

| Module | Tools | Verified (Reference) | Scientific Coverage |
| --- | ---: | ---: | --- |
| **Sequence Analysis** | 12 | 12 | Sequence search, multiple sequence alignment, redundancy clustering, and protein language model embeddings |
| **Evolutionary Analysis** | 9 | 9 | Phylogenetic tree inference, site conservation, sequence similarity networks, orthology, and genome neighborhoods |
| **Functional Annotation** | 35 | 35 | Protein family classification, EC/GO prediction, reaction informatics, catalytic sites, mechanisms, and cofactors |
| **Structure Analysis** | 22 | 17 | 3D structure prediction, structural search and alignment, geometry quality, pockets/tunnels, interfaces, and metal sites |
| **Enzyme Properties** | 23 | 21 | Enzyme kinetics (kcat/Km/Ki), substrate specificity, optimal pH, thermostability/Tm/Topt, solubility, and localization |
| **Protein Engineering** | 15 | 9 | Mutation fitness and ddG stability effects, 3D inverse folding, and de novo protein and binder design |
| **Molecular Modeling** | 10 | 10 | Protein–ligand docking, non-covalent interaction profiling, conformational ensembles, and MD trajectory inspection |

## 4. Access Modes

1. **Python API (`zymekit`)** — typed in-process wrapper over verified workers:
   ```python
   from zymekit import example, run

   result = run("blastp", **example("blastp"))
   ```
2. **Unified CLI (`python zymekit.py` / `zymekit`)** — discover, inspect, verify, and execute any tool with `--example`, `--file`, `--json`, `--device auto`, and `--batch-size auto`:
   ```bash
   python zymekit.py list --all
   python zymekit.py verify blastp
   python zymekit.py run blastp --example
   ```
3. **Jupyter Notebooks (`example.ipynb`)** — step-by-step interactive notebooks inside each toolkit directory with environment checks, parameter inspection, and real outputs.
4. **MCP Server (`server.py`)** — local stdio Model Context Protocol server exposing `workspace_info`, `list_tools`, `search_tools`, `get_tool_schema`, `get_tool_info`, `get_tool_example`, and `run_tool` to Claude, Cursor, Antigravity, and other MCP clients.

## 5. Architecture

- **Isolated per-tool environments**: Each toolkit owns its own `install.sh`, `requirements.txt`, `api.py`, and `schema.json`, and executes in an isolated subprocess using its configured Python interpreter. Conflicting PyTorch, JAX, CUDA, BioPython, and native binary versions never collide.
- **Private host mapping (`local.json`)**: Host-specific interpreter paths, weight directories (`assets`, exported automatically as `<KEY>_DATA`), `bin` paths, and tool-prefixed `env` paths live strictly in a gitignored `local.json` file—never hardcoded in public source code.
- **Fingerprint verification gate (`verification.json`)**: Before exposing a tool to `list`, `run`, or MCP, ZymeKit checks SHA-256 fingerprints of its executable package files (`api.py`, `schema.json`, `examples/request.json`, `test_api.py`, `install.sh`, `example.py`, `requirements.txt`, and non-image example inputs). Documentation (`README.md`) and preview images (`.png`, `.jpg`, `.jpeg`, `.svg`, `.gif`, `.webp`) are excluded from the fingerprint so editing docs or banners never locks verified tools. Changing code, schemas, tests, or example inputs simply requires running `python zymekit.py verify <tool_key>`.
- **Shared supporting layers**: Routine sequence/structure I/O lives in `utils.py` (`utils_helpers/`), dimensionality reduction/clustering/multi-objective ranking live in `data_utils/`, and PyMOL/Mol*/Logomaker/MSA viewers live in `visualization/`.

## 6. Capability Matrix Summary

Every tool in ZymeKit is explicitly categorized by what the wrapper executes locally (full CSV: [`docs/capabilities.csv`](capabilities.csv); visual browser: [Tool Catalog](../tools/README.md)):

| Capability | Tools | Execution Scope |
| --- | ---: | --- |
| **Local inference** | 90 | Executes local ML models, bioinformatics binaries, or computational physics/cheminformatics engines. |
| **Report reader** | 17 | Parses, validates, or summarizes archived outputs, logs, trajectories, or alignment/structure files without running model inference. |
| **Database lookup** | 14 | Queries curated offline enzyme, family, domain, or biochemical reaction snapshots. |
| **License required** | 2 | Requires a separate academic or commercial license (`FoldX`, `SignalP`) installed locally by the user. |
| **Standalone only** | 2 | Available as a standalone toolkit (`BindCraft2`, `Proton-PottsMPNN`); excluded from the default integrated workflow. |
| **Catalog entry** | 1 | Tracks catalog metadata and local environment readiness (`RFD4-Proteina`); no executable inference API yet. |

**Reference deployment verification (113 / 126 tools verified on 2026-12-25):**
- **105 tools** passed real tests previously and were re-stamped under the updated fingerprint policy based on verified evidence that their `api.py`, `schema.json`, `test_api.py`, `install.sh`, `example.py`, `requirements.txt`, and non-image example inputs were unchanged (only `README.md` or preview images changed).
- **8 modified tools** (`easifa`, `mechfind`, `squidly`, `enzgfm`, `interproscan`, `esmfold2`, `protsolm`, `ezspecificity`) passed targeted local re-verification (`ezspecificity` overlapped the 105, bringing the total verified count to **113 / 126**).
- **6 targeted tools** honestly remained unverified due to missing local environment dependencies, fixtures, or wrapper harness gaps (`alphafold2`, `alphafold3`, `boltz2`, `foldseek`, `boltzgen`, `prime`), alongside licensed (`foldx`, `signalp`), standalone-only (`bindcraft2`, `proton_pottsmpnn`), catalog-only (`rfd4_proteina`), or unconfigured (`aggrescan3d`, `thermompnn`, `esm_if1`) entries.

## 7. Installation & Onboarding (5 Steps)

1. **Clone ZymeKit:** `git clone https://github.com/Gabriel-QIN/ZymeKit.git && cd ZymeKit`
2. **Create base environment & editable install:** `conda env create -f environment.yml && conda activate zymekit-api && pip install -e .` (editable mode only, because toolkits resolve relative to the checkout).
3. **Install desired toolkits:** Run `bash install.sh && bash install.sh --check` inside `tools/<module>/<category>/<tool_key>/`.
4. **Configure `local.json`:** Map each installed tool key to its isolated `python`, `assets`, `bin`, and optional tool-prefixed `env` paths.
5. **Verify & run:** Run `python zymekit.py verify <tool_key>` to unlock the tool, then call it via CLI, Python, Notebook, or MCP.

## 8. User Experience Walkthrough

A typical end-to-end enzyme engineering session follows **Discover -> Choose -> Install -> Verify -> Run -> Interpret**:

1. **Discover & choose** candidates using `python zymekit.py search <keyword>` or the task guide ([Tool Catalog](../tools/README.md)).
2. **Fold a candidate sequence** with single-sequence **ESMFold** (`python zymekit.py run esmfold --example --device auto`).
3. **Map pockets and interaction surfaces** on the predicted PDB using **P2Rank** and **PeSTo** (`python zymekit.py run p2rank --example`, `python zymekit.py run pesto --example`).
4. **Score catalytic kinetics and operating conditions** with **CatPred** (`kcat`/`Km`/`Ki` with aleatoric and epistemic uncertainty), **EpHod** (`pHopt`), and **Seq2Topt** / **Seq2Tm** (`Topt` / `Tm`).
5. **Design improved variants** with **ProteinMPNN** or **LigandMPNN** conditioned on the folded active site, and rank candidates using multi-objective selectors in `data_utils/`.

## 9. Complete Method Catalog (126 Tools)

### Sequence Analysis (12 tools)

- [BLASTp](../tools/sequence_analysis/sequence_search/blastp/README.md) — BLASTp performs local pairwise protein sequence alignment to report HSP identity, length, E-value, and bit score. *(Local inference)*
- [MMseqs2](../tools/sequence_analysis/sequence_search/mmseqs/README.md) — MMseqs2 searches a query protein against an inline target collection using fast k-mer prefiltering and local alignment. *(Local inference)*
- [HMMER](../tools/sequence_analysis/sequence_search/hmmsearch/README.md) — HMMER builds a temporary profile HMM from an aligned protein set and scores target sequences for remote homology. *(Local inference)*
- [MAFFT](../tools/sequence_analysis/sequence_alignment/mafft/README.md) — MAFFT computes fast, accurate multiple sequence alignments of protein sequences using FFT-based homology detection and iterative refinement. *(Local inference)*
- [MUSCLE](../tools/sequence_analysis/sequence_alignment/muscle/README.md) — MUSCLE 5 aligns protein sequences using its standard or Super5 algorithm with optional guide-tree permutation and parameter perturbation. *(Local inference)*
- [Clustal Omega](../tools/sequence_analysis/sequence_alignment/clustalo/README.md) — Clustal Omega produces scalable protein multiple sequence alignments using mBed guide trees and HMM profile-profile alignment. *(Local inference)*
- [CD-HIT](../tools/sequence_analysis/sequence_clustering/cdhit/README.md) — CD-HIT clusters equal-length protein sequences by sequence identity using a greedy short-word filter and returns index groups. *(Local inference)*
- [ESM-2](../tools/sequence_analysis/protein_representation/esm2/README.md) — ESM-2 computes pooled protein language model embeddings and pairwise cosine or Euclidean similarity from amino acid sequences. *(Local inference)*
- [ProtT5](../tools/sequence_analysis/protein_representation/prott5/README.md) — ProtT5 computes 1,024-dimensional mean-pooled T5 encoder embeddings and pairwise sequence similarity with rare-residue normalization. *(Local inference)*
- [SaProt](../tools/sequence_analysis/protein_representation/saprot/README.md) — SaProt encodes paired amino acid and Foldseek 3Di structural tokens into structure-aware protein embeddings and pairwise similarity. *(Local inference)*
- [ProTrek](../tools/sequence_analysis/protein_representation/protrek/README.md) — ProTrek computes 1,024-dimensional contrastive sequence embeddings and temperature-scaled pairwise similarity using its sequence encoder. *(Local inference)*
- [ESM3](../tools/sequence_analysis/protein_representation/esm3/README.md) — ESM3 provides local sequence-track tokenization and comparison via MCP, with pooled Open Small embeddings available in Python when weights are installed. *(Local inference)*

### Evolutionary Analysis (9 tools)

- [IQ-TREE](../tools/evolutionary_analysis/phylogenetic_inference/iqtree/README.md) — Infers maximum-likelihood protein phylogenetic trees with IQ-TREE using fixed LG, JTT, or WAG models with optional empirical frequencies and gamma rates. *(Local inference)*
- [FastTree](../tools/evolutionary_analysis/phylogenetic_inference/fasttree/README.md) — Infers approximately-maximum-likelihood protein phylogenetic trees with FastTree using JTT, WAG, or LG models, CAT rates, and SH-like local support. *(Local inference)*
- [ConSurf](../tools/evolutionary_analysis/evolutionary_conservation/consurf/README.md) — Parses aligned protein sequences with ConSurf's MSA parser to count rows, columns, invariant columns, and gapped columns without rate estimation. *(Report reader)*
- [Rate4Site](../tools/evolutionary_analysis/evolutionary_conservation/rate4site/README.md) — Estimates site-specific evolutionary rates and credibility intervals across aligned proteins using Rate4Site in Empirical Bayesian mode. *(Local inference)*
- [EFI-EST](../tools/evolutionary_analysis/sequence_similarity_networks/efi_est/README.md) — Computes sequence similarity network density (convergence ratio) from node and edge counts using EFI-EST's pyEFI statistics module. *(Report reader)*
- [MCL](../tools/evolutionary_analysis/sequence_similarity_networks/mcl/README.md) — Partitions weighted symmetric adjacency matrices into vertex clusters using the Markov Cluster Algorithm with configurable inflation and expansion. *(Local inference)*
- [OrthoFinder](../tools/evolutionary_analysis/orthology_and_genomic_context/orthofinder/README.md) — Infers cross-species orthogroups from protein FASTA proteomes with OrthoFinder or validates and summarizes an existing Orthogroups.GeneCount.tsv report. *(Local inference)*
- [eggNOG-mapper](../tools/evolutionary_analysis/orthology_and_genomic_context/eggnog_mapper/README.md) — Parses existing eggNOG-mapper 2.1 annotation tables to count populated and missing entries across Description, GOs, EC, Preferred_name, and PFAMs. *(Report reader)*
- [EFI-GNT](../tools/evolutionary_analysis/orthology_and_genomic_context/efi_gnt/README.md) — Reads supplied Genome Neighborhood Diagram records with the EFI-GNT Perl GND reader to count neighbor observations per item without database lookup. *(Report reader)*

### Functional Annotation (35 tools)

- [InterProScan](../tools/functional_annotation/protein_family_classification/interproscan/README.md) — InterProScan summarizes match locations by member database in InterProScan TSV exports, with optional standalone Nextflow scanning in Python. *(Report reader)*
- [Pfam](../tools/functional_annotation/protein_family_classification/pfam/README.md) — Pfam retrieves Pfam-A 39.0 protein family metadata by accession from a local snapshot without running HMM searches or network requests. *(Database lookup)*
- [dbCAN](../tools/functional_annotation/protein_family_classification/dbcan/README.md) — dbCAN annotates carbohydrate-active enzymes from protein FASTA sequences into CAZy families and summarizes consensus counts from overview tables. *(Local inference)*
- [MEROPS](../tools/functional_annotation/protein_family_classification/merops/README.md) — MEROPS looks up peptidase family and subfamily reference records by family code from a local MEROPS snapshot. *(Database lookup)*
- [ESTHER](../tools/functional_annotation/protein_family_classification/esther/README.md) — ESTHER lists alpha/beta-hydrolase superfamily family names matching a given prefix from a local ESTHER catalog snapshot. *(Database lookup)*
- [CAZy](../tools/functional_annotation/protein_family_classification/cazy/README.md) — CAZy retrieves carbohydrate-active enzyme family cross-references and substrate mappings from a local dbCAN subset table. *(Database lookup)*
- [PANTHER](../tools/functional_annotation/protein_family_classification/panther/README.md) — PANTHER reads PANTHER 17.0 PAINT phylogenetic annotation records for three bundled local protein families. *(Database lookup)*
- [CATH](../tools/functional_annotation/protein_family_classification/cath/README.md) — CATH looks up local CATH 4.3.0 hierarchical structural domain classifications by PDB identifier. *(Database lookup)*
- [SCOPe](../tools/functional_annotation/protein_family_classification/scope/README.md) — SCOPe retrieves local SCOPe 2.08 structural domain classifications for a given PDB identifier. *(Database lookup)*
- [CLEAN](../tools/functional_annotation/function_and_ec_prediction/clean/README.md) — CLEAN predicts EC numbers from single protein sequences using ESM-1b contrastive embeddings and maximum-separation clustering, or audits distance CSVs. *(Local inference)*
- [ProteInfer](../tools/functional_annotation/function_and_ec_prediction/proteinfer/README.md) — ProteInfer inspects existing ProteInfer TSV exports to tally predicted annotations by namespace and description coverage without running inference. *(Report reader)*
- [GraphEC](../tools/functional_annotation/function_and_ec_prediction/graphec/README.md) — GraphEC predicts EC numbers across 5,106 classes and per-residue active-site scores from single-chain PDB structures using geometric GNN ensembles. *(Local inference)*
- [HitEC](../tools/functional_annotation/function_and_ec_prediction/hit_ec/README.md) — HitEC predicts ranked level-4 EC numbers from single protein sequences up to 1,023 residues using a hierarchical Transformer, or validates trace exports. *(Local inference)*
- [DeepFRI](../tools/functional_annotation/function_and_ec_prediction/deepfri/README.md) — DeepFRI predicts GO terms (CC, BP, MF) and EC numbers from protein sequences or C-alpha PDB structures using DeepCNN and GraphConv models. *(Local inference)*
- [DPFunc](../tools/functional_annotation/function_and_ec_prediction/dpfunc/README.md) — DPFunc predicts Gene Ontology terms (CC, BP, MF) from single-chain PDB structures and optional InterPro domains using ESM-2 and a 3-fold GNN ensemble. *(Local inference)*
- [SelenzymeRF](../tools/functional_annotation/reaction_informatics/selenzymerf/README.md) — SelenzymeRF ranks candidate enzymes for a query reaction SMILES using atom-mapped fragment similarity, or looks up MetaNetX reaction cross-references. *(Local inference)*
- [ClipZyme](../tools/functional_annotation/reaction_informatics/clipzyme/README.md) — ClipZyme encodes atom-mapped reaction SMILES into 1,280-dimensional contrastive embeddings to rank candidate enzymes from a local screening index. *(Local inference)*
- [Reaction2EC](../tools/functional_annotation/reaction_informatics/reaction2ec/README.md) — Reaction2EC maps reaction SMILES or Rhea identifiers to EC numbers offline using local Rhea reaction tables and component-trigram similarity. *(Database lookup)*
- [EnzymeCAGE](../tools/functional_annotation/reaction_informatics/enzymecage/README.md) — EnzymeCAGE scores enzyme-reaction compatibility over precomputed GVP pocket, ESM-C, and DRFP feature bundles using a pretrained geometric model. *(Local inference)*
- [Reaction2Enzyme](../tools/functional_annotation/reaction_informatics/reaction2enzyme/README.md) — Reaction2Enzyme retrieves UniProt enzyme accessions from reaction SMILES or Rhea IDs offline using local Rhea tables and component-trigram matching. *(Database lookup)*
- [RXNMapper](../tools/functional_annotation/reaction_informatics/rxnmapper/README.md) — RXNMapper performs unsupervised atom-to-atom mapping on a reaction SMILES using an ALBERT Transformer and returns the mapped reaction and confidence. *(Local inference)*
- [DRFP](../tools/functional_annotation/reaction_informatics/drfp/README.md) — DRFP computes an alignment-free binary differential reaction fingerprint from a single reaction SMILES with configurable width and radius options. *(Local inference)*
- [RXNFP](../tools/functional_annotation/reaction_informatics/rxnfp/README.md) — RXNFP encodes a reaction SMILES into a 256-dimensional BERT fingerprint or returns ranked softmax reaction class scores over 50 classes. *(Local inference)*
- [RDKit](../tools/functional_annotation/reaction_informatics/rdkit/README.md) — RDKit parses a single inline SMILES or SDF record to compute its molecular formula, average molecular mass, and optional exact monoisotopic mass. *(Local inference)*
- [EnzyMM](../tools/functional_annotation/catalytic_site_annotation/enzymm/README.md) — EnzyMM scans a single PDB structure against M-CSA 3D catalytic site templates using PyJess geometric subgraph matching to return ranked motif hits. *(Local inference)*
- [M-CSA](../tools/functional_annotation/catalytic_site_annotation/mcsa/README.md) — M-CSA maps an M-CSA identifier to its associated EC number offline using the local EnzyMM M-CSA/EC cross-reference table. *(Database lookup)*
- [Rhea](../tools/functional_annotation/catalytic_mechanism/rhea/README.md) — Rhea looks up an exact numeric Rhea reaction identifier in a local TSV snapshot and returns the stored record without inferring missing EC values. *(Database lookup)*
- [BRENDA](../tools/functional_annotation/catalytic_mechanism/brenda/README.md) — BRENDA counts distinct stored reaction IDs for a four-level EC number from a local EnzymeMap v2 archive derived from BRENDA 2023. *(Database lookup)*
- [SABIO-RK](../tools/functional_annotation/catalytic_mechanism/sabio_rk/README.md) — SABIO-RK looks up EC name and classification metadata, including provisional level-4 codes, from a local snapshot without kinetic measurements. *(Database lookup)*
- [KEGG Reaction](../tools/functional_annotation/catalytic_mechanism/kegg_reaction/README.md) — KEGG Reaction looks up a reaction title and optional full description by R-number accession from a local KEGG reaction list. *(Database lookup)*
- [DISCODE](../tools/functional_annotation/cofactor_prediction_and_annotation/discode/README.md) — DISCODE predicts independent binary NAD and NADP cofactor binding calls from a single protein sequence using ESM-2 35M and a Transformer head. *(Local inference)*
- [EasIFA](../tools/functional_annotation/catalytic_site_annotation/easifa/README.md) — EasIFA reconciles counts and array lengths in archived EasIFA batch_results.json reports under the schema, with optional standalone inference in api.py. *(Report reader)*
- [MechFind](../tools/functional_annotation/catalytic_site_annotation/mechfind/README.md) — MechFind inspects saved notebook display outputs under the schema without running the solver, with optional standalone mechanism prediction in api.py. *(Report reader)*
- [Squidly](../tools/functional_annotation/catalytic_site_annotation/squidly/README.md) — Squidly checks group coverage and F1 arithmetic in archived benchmark CSVs under the schema, with optional standalone residue prediction in api.py. *(Report reader)*
- [EnzGFM](../tools/functional_annotation/function_and_ec_prediction/enzgfm/README.md) — EnzGFM audits chronological consistency of archived trainer_state.json logs under the schema, with optional standalone Python embedding in api.py. *(Report reader)*

### Structure Analysis (22 tools)

- [AlphaFold 2](../tools/structure_analysis/structure_prediction/alphafold2/README.md) — AlphaFold 2 predicts 3D monomeric and multimeric protein structures locally via ColabFold and reduces saved 50-bin pLDDT logits into confidence statistics. *(Local inference)*
- [AlphaFold 3](../tools/structure_analysis/structure_prediction/alphafold3/README.md) — AlphaFold 3 predicts all-atom 3D structures of protein, nucleic acid, ligand, and ion complexes and summarizes per-atom pLDDT confidence by band and chain. *(Local inference)*
- [Boltz-2](../tools/structure_analysis/structure_prediction/boltz2/README.md) — Boltz-2 performs open-source all-atom co-folding of proteins, nucleic acids, and ligands and aggregates saved 64-bin PDE logits into distance-error metrics. *(Local inference)*
- [ESMFold](../tools/structure_analysis/structure_prediction/esmfold/README.md) — ESMFold predicts single-chain protein 3D structures from sequence without MSAs and summarizes per-residue or per-atom B-factor pLDDT scores from PDB files. *(Local inference)*
- [ESMFold2](../tools/structure_analysis/structure_prediction/esmfold2/README.md) — ESMFold2 reduces saved 50-bin atom-level pLDDT logits into masked atom and token confidence means, with local sequence folding available in Python. *(Local inference)*
- [RoseTTAFold3](../tools/structure_analysis/structure_prediction/rosettafold3/README.md) — RoseTTAFold3 is an all-atom biomolecular structure predictor, wrapped here to verify local RF3 assets and run the fixed 5VHT dimer benchmark on CPU or CUDA. *(Local inference)*
- [OpenDDE](../tools/structure_analysis/structure_prediction/opendde/README.md) — OpenDDE predicts Apache-2.0 licensed all-atom biomolecular structures from sequence using Pairformer diffusion and inspects local checkpoint manifests. *(Local inference)*
- [Foldseek](../tools/structure_analysis/structure_search_and_alignment/foldseek/README.md) — Foldseek performs ultra-fast 3Di protein structure searches via the Foldseek Web API, fetches RCSB/AFDB hit structures, and runs local pairwise alignments. *(Local inference)*
- [DALI](../tools/structure_analysis/structure_search_and_alignment/dali/README.md) — DALI compares pairs of single-chain PDB protein structures via DaliLite v5 distance-matrix alignment to report Z-score, RMSD, aligned length, and identity. *(Local inference)*
- [TM-align](../tools/structure_analysis/structure_search_and_alignment/tm_align/README.md) — TM-align performs sequence-independent pairwise protein structure alignment on PDB or mmCIF inputs to report length-normalized TM-scores and RMSD. *(Local inference)*
- [US-align](../tools/structure_analysis/structure_search_and_alignment/usalign/README.md) — US-align aligns selected protein or nucleic acid chains from two PDB or mmCIF structures to report length-normalized TM-scores, RMSD, and sequence identity. *(Local inference)*
- [TM-Vec](../tools/structure_analysis/structure_search_and_alignment/tmvec/README.md) — TM-Vec predicts pairwise structural similarity directly from two amino acid sequences using ProtT5-based embeddings and reports cosine similarity and distance. *(Local inference)*
- [FoldMason](../tools/structure_analysis/structure_search_and_alignment/foldmason/README.md) — FoldMason aligns two inline PDB or mmCIF protein structures via 3Di structural alphabet progressive alignment and returns the aligned amino acid FASTA. *(Local inference)*
- [MolProbity](../tools/structure_analysis/structure_quality_assessment/molprobity/README.md) — MolProbity validates protein backbone and peptide stereochemistry on inline PDB structures via ramalyze, cbetadev, and omegalyze geometry summaries. *(Local inference)*
- [DSSP](../tools/structure_analysis/protein_structure_analysis/dssp/README.md) — DSSP assigns 8-state residue secondary structure from inline PDB coordinates via mkdssp, returning the native report, residue records, and state counts. *(Local inference)*
- [FreeSASA](../tools/structure_analysis/protein_structure_analysis/freesasa/README.md) — FreeSASA computes solvent-accessible surface area and atom counts from PDB or mmCIF structures using Lee-Richards or Shrake-Rupley algorithms. *(Local inference)*
- [STRIDE](../tools/structure_analysis/protein_structure_analysis/stride/README.md) — STRIDE assigns protein secondary structure from inline PDB coordinates using hydrogen-bond energy and backbone torsion propensities, returning ASG records. *(Local inference)*
- [P2Rank](../tools/structure_analysis/binding_pockets_and_tunnels/p2rank/README.md) — P2Rank predicts ranked ligand-binding pockets on PDB or mmCIF protein surfaces using a random-forest classifier and validates existing prediction CSV reports. *(Local inference)*
- [fpocket](../tools/structure_analysis/binding_pockets_and_tunnels/fpocket/README.md) — fpocket detects and ranks geometric binding pockets on a PDB model via Voronoi alpha-spheres, reporting druggability, volume, SASA, and lining residues. *(Local inference)*
- [CAVER](../tools/structure_analysis/binding_pockets_and_tunnels/caver/README.md) — CAVER computes and ranks internal protein access tunnels from a PDB frame via 3D Voronoi pathfinding with configurable origin and probe geometry. *(Local inference)*
- [PeSTo](../tools/structure_analysis/binding_interfaces/pesto/README.md) — PeSTo predicts protein, nucleic acid, ion, ligand, and lipid binding interfaces directly from 3D PDB coordinates using an SE(3)-equivariant Transformer. *(Local inference)*
- [PRIME](../tools/structure_analysis/metal_binding_sites/prime/README.md) — PRIME predicts 3D protein metal-binding site coordinates across 14 metal ions from PDB or mmCIF structures using probe-based ResNet-152 classifiers. *(Local inference)*

### Enzyme Properties (23 tools)

- [CatPred](../tools/enzyme_properties/enzyme_kinetics/catpred/README.md) — CatPred predicts enzyme kcat, Km, and Ki kinetic parameters with calibrated ten-member ensemble uncertainty from protein sequence and substrate SMILES. *(Local inference)*
- [UniKP](../tools/enzyme_properties/enzyme_kinetics/unikp/README.md) — UniKP predicts enzyme kcat, Km, and kcat/Km kinetic constants from protein sequence and substrate SMILES using ProtT5, SMILES Transformer, and ExtraTrees. *(Local inference)*
- [CataPro](../tools/enzyme_properties/enzyme_kinetics/catapro/README.md) — CataPro predicts enzyme kcat, Km, and kcat/Km using a 10-fold ensemble over ProtT5-XL, MolT5-base, and RDKit MACCS fingerprints from sequence and SMILES. *(Local inference)*
- [TurNuP](../tools/enzyme_properties/enzyme_kinetics/turnup/README.md) — TurNuP predicts enzyme turnover numbers (kcat) from sequence and full substrate-to-product reaction SMILES using ESM-1b, reaction fingerprints, and XGBoost. *(Local inference)*
- [ESP](../tools/enzyme_properties/substrate_specificity/esp/README.md) — ESP predicts enzyme-substrate compatibility probabilities from protein sequence and substrate structure using a molecular GNN, fine-tuned ESM-1b, and XGBoost. *(Local inference)*
- [ProSmith](../tools/enzyme_properties/substrate_specificity/prosmith/README.md) — ProSmith predicts enzyme-substrate compatibility probabilities via token-level cross-attention over ESM-1b protein and ChemBERTa-77M-MTR SMILES embeddings. *(Local inference)*
- [EZSpecificity](../tools/enzyme_properties/substrate_specificity/ezspecificity/README.md) — EZSpecificity predicts enzyme-substrate specificity logits using a 3-layer equivariant GNN and cross-attention over docked pocket, ESM, and GROVER features. *(Local inference)*
- [FusionESP](../tools/enzyme_properties/substrate_specificity/fusionesp/README.md) — FusionESP predicts enzyme-substrate cosine similarity and binary compatibility using ESM-2 650M, MoLFormer-XL, and a contrastive projection head. *(Local inference)*
- [EpHod](../tools/enzyme_properties/optimal_ph/ephod/README.md) — EpHod predicts enzyme optimal catalytic pH from a protein sequence using ESM-1v embeddings with a Residual Light Attention and SVR ensemble. *(Local inference)*
- [OpHPred](../tools/enzyme_properties/optimal_ph/ophpred/README.md) — OpHPred predicts continuous enzyme optimal pH from sequence using ESM-2 650M embeddings scored by XGBoost, KNN, and k-mer regressors. *(Local inference)*
- [OpHReda](../tools/enzyme_properties/optimal_ph/ophreda/README.md) — OpHReda predicts continuous enzyme optimal pH from sequence by pairing ESM-2 150M embeddings with top-3 cosine neighbor retrieval and Transformer calibration. *(Local inference)*
- [GraphEC-pH](../tools/enzyme_properties/optimal_ph/graph_ec_ph/README.md) — GraphEC-pH classifies enzyme optimum pH into acidic, neutral, or alkaline regimes using a five-fold geometric graph ensemble over ESMFold, ProtT5, and DSSP. *(Local inference)*
- [TemStaPro](../tools/enzyme_properties/thermostability_and_optimal_temperature/temstapro/README.md) — TemStaPro predicts protein thermostability probabilities across nine thresholds (40–80 °C) using ProtT5-XL embeddings and 45 ensemble MLP classifiers. *(Local inference)*
- [Seq2Topt](../tools/enzyme_properties/thermostability_and_optimal_temperature/seq2topt/README.md) — Seq2Topt predicts enzyme optimum catalytic temperature (Topt) or melting temperature (Tm) in °C from sequence using ESM-2 8M and a multi-attention residual CNN. *(Local inference)*
- [NetSolP](../tools/enzyme_properties/solubility_and_aggregation/netsolp/README.md) — NetSolP predicts E. coli protein solubility and structural usability probabilities from sequence using quantized distilled ESM-1b ONNX models. *(Local inference)*
- [PLM_Sol](../tools/enzyme_properties/solubility_and_aggregation/plm_sol/README.md) — PLM_Sol predicts binary E. coli protein solubility from a protein sequence using frozen ProtT5-XL-UniRef50 embeddings and a BiLSTM-TextCNN classifier. *(Local inference)*
- [ProtSolM](../tools/enzyme_properties/solubility_and_aggregation/protsolm/README.md) — ProtSolM predicts binary protein solubility from sequence and 3D structure by fusing ESM-2 650M, ProtSSN EGNN features, and 42 biophysical descriptors. *(Local inference)*
- [Aggrescan3D](../tools/enzyme_properties/solubility_and_aggregation/aggrescan3d/README.md) — Aggrescan3D computes structure-based residue aggregation propensity scores (A3D) from 3D PDB coordinates using FreeSASA solvent exposure and spatial smoothing. *(Local inference)*
- [SignalP](../tools/enzyme_properties/localization_and_topology/signalp/README.md) — SignalP 6.0 predicts all five N-terminal signal peptide types and cleavage sites; this wrapper returns a BACKEND_UNAVAILABLE status with DTU web links. *(License required)*
- [DeepTMHMM](../tools/enzyme_properties/localization_and_topology/deeptmhmm/README.md) — DeepTMHMM predicts per-residue alpha-helical and beta-barrel membrane topology and signal peptides from FASTA using ESM-1b and a five-fold CRF ensemble. *(Local inference)*
- [DeepSig](../tools/enzyme_properties/localization_and_topology/deepsig/README.md) — DeepSig predicts N-terminal signal peptides, transmembrane regions, and cleavage sites on CPU using organism-specific 20-CNN and 20-CRF ensembles. *(Local inference)*
- [ProsperousPlus](../tools/enzyme_properties/protease_cleavage_prediction/prosperousplus/README.md) — ProsperousPlus predicts protease-specific cleavage sites from a protein sequence using 110 pretrained MEROPS AutoML models over 8-mer P4–P4' windows. *(Local inference)*
- [Seq2Tm](../tools/enzyme_properties/thermostability_and_optimal_temperature/seq2tm/README.md) — Seq2Tm predicts protein melting temperature (Tm, °C) from a single sequence using ESM-2 8M embeddings and MultiAttModel, and audits archived Tm CSV reports. *(Local inference)*

### Protein Engineering (15 tools)

- [FoldX](../tools/protein_engineering/mutation_effects/foldx/README.md) — FoldX is an empirical force-field suite that predicts protein stability, mutation ddG, and complex binding energetics from 3D structures. *(License required)*
- [ESM-1v](../tools/protein_engineering/mutation_effects/esm1v/README.md) — ESM-1v is a 650M-parameter protein language model that scores single-site mutation effects zero-shot using evolutionary log-likelihood ratios. *(Local inference)*
- [ThermoMPNN](../tools/protein_engineering/mutation_effects/thermompnn/README.md) — ThermoMPNN is a transfer-learned graph neural network that predicts single-mutation thermodynamic stability changes (ddG) from 3D protein structures. *(Local inference)*
- [SaProtDG](../tools/protein_engineering/mutation_effects/saprotdg/README.md) — SaProtDG is a structure-aware protein language model fine-tuned on mega-scale folding data to predict absolute stability (dG) and mutation ddG. *(Local inference)*
- [ProteinMPNN](../tools/protein_engineering/inverse_folding/proteinmpnn/README.md) — ProteinMPNN is an autoregressive graph neural network that designs foldable amino-acid sequences for monomeric and multi-chain protein backbones. *(Local inference)*
- [LigandMPNN](../tools/protein_engineering/inverse_folding/ligandmpnn/README.md) — LigandMPNN is an atomic-context-aware inverse-folding network that designs protein sequences conditioned on bound ligands, cofactors, and metal ions. *(Local inference)*
- [SolubleMPNN](../tools/protein_engineering/inverse_folding/solublempnn/README.md) — SolubleMPNN is a solubility-biased inverse-folding model trained on soluble PDB structures to design sequences with higher aqueous expression. *(Local inference)*
- [Proton-PottsMPNN](../tools/protein_engineering/inverse_folding/proton_pottsmpnn/README.md) — Proton-PottsMPNN is a protonation-aware PottsMPNN model that designs pH-switchable protein binders and labels titratable residue microstates. *(Standalone only)*
- [ESM-IF1](../tools/protein_engineering/inverse_folding/esm_if1/README.md) — ESM-IF1 is a structure-conditioned inverse-folding model that scores and samples amino-acid sequences compatible with a target 3D protein backbone. *(Local inference)*
- [PiFold](../tools/protein_engineering/inverse_folding/pifold/README.md) — PiFold is a one-shot graph neural network that predicts backbone-conditioned amino-acid sequences in parallel in a single forward pass. *(Local inference)*
- [unZipro](../tools/protein_engineering/inverse_folding/unzipro/README.md) — unZipro is a structure-conditioned inverse-folding model that predicts residue amino-acid probabilities and recovery to guide protein evolution. *(Local inference)*
- [RFdiffusion](../tools/protein_engineering/protein_design/rfdiffusion/README.md) — RFdiffusion is an SE(3) denoising diffusion model that generates de novo protein backbones for scaffolds, oligomers, and motif-conditioned designs. *(Local inference)*
- [RFD4-Proteina](../tools/protein_engineering/protein_design/rfd4_proteina/README.md) — RFD4-Proteina is a catalog-only protein backbone design entry with a read-only MCP catalog health helper and no executable inference API yet. *(Catalog entry)*
- [BindCraft2](../tools/protein_engineering/protein_design/bindcraft2/README.md) — BindCraft2 is an automated binder design pipeline combining AlphaFold 2 hallucination, ProteinMPNN redesign, and refolding filters for ranked complexes. *(Standalone only)*
- [BoltzGen](../tools/protein_engineering/protein_design/boltzgen/README.md) — BoltzGen is an all-atom diffusion pipeline that designs protein, peptide, nanobody, antibody CDR, and small-molecule binders from YAML specifications. *(Local inference)*

### Molecular Modeling (10 tools)

- [AutoDock Vina](../tools/molecular_modeling/molecular_docking/autodock_vina/README.md) — AutoDock Vina predicts small-molecule binding poses and free energies in protein active sites and splits multi-model PDBQT files. *(Local inference)*
- [GNINA](../tools/molecular_modeling/molecular_docking/gnina/README.md) — GNINA performs deep-learning molecular docking, minimization, and 3D CNN pose scoring alongside empirical Vina affinity estimation. *(Local inference)*
- [PLIP](../tools/molecular_modeling/molecular_interactions/plip/README.md) — PLIP detects and classifies non-covalent protein-ligand interactions in 3D PDB complexes and reports binding-site and contact counts. *(Report reader)*
- [ProLIF](../tools/molecular_modeling/molecular_interactions/prolif/README.md) — ProLIF encodes non-covalent protein-ligand interactions into geometric fingerprints and counts residue-pair contacts across 3D structures. *(Local inference)*
- [ProDy](../tools/molecular_modeling/conformational_dynamics/prody/README.md) — ProDy analyzes protein structural dynamics via elastic network models and parses PDB models with chain and atom-subset filters. *(Report reader)*
- [BioEmu](../tools/molecular_modeling/conformational_dynamics/bioemu/README.md) — BioEmu emulates protein equilibrium conformational ensembles from sequence, wrapped here as a plain protein FASTA validator and rewrapper. *(Report reader)*
- [BioEmu2](../tools/molecular_modeling/conformational_dynamics/bioemu2/README.md) — BioEmu2 is a biomolecular dynamics foundation model, wrapped here as a CPU reader and validator for paired mmCIF and XTC trajectories. *(Report reader)*
- [OpenMM](../tools/molecular_modeling/molecular_dynamics/openmm/README.md) — OpenMM is a GPU-accelerated molecular simulation toolkit, wrapped here to inspect PDB and mmCIF topologies and coordinate bounds. *(Report reader)*
- [GROMACS](../tools/molecular_modeling/molecular_dynamics/gromacs/README.md) — GROMACS is a high-performance molecular dynamics suite, wrapped here to audit PDB and GRO frame and box counts via gmx check. *(Report reader)*
- [MDAnalysis](../tools/molecular_modeling/molecular_dynamics_analysis/mdanalysis/README.md) — MDAnalysis reads and analyzes molecular dynamics trajectories, wrapped here to validate PDB frames and compute sliced coordinate bounds. *(Report reader)*

## 10. Known Limitations

- **Report-reader & database-lookup scope:** 17 toolkits parse, validate, or summarize archived reports/trajectories/files without running model inference, and 14 query offline curated snapshots. Each tool page and README states its exact local execution scope under **In ZymeKit:**.
- **Licensed software:** `FoldX` and `SignalP` require separate academic or commercial licenses obtained directly from their respective providers.
- **GPU requirements:** Heavy structure-prediction and generative design models require CUDA GPUs; ZymeKit serializes GPU execution on physical GPU 0 to prevent VRAM contention.
- **Verification scope:** Local `verify` validates each toolkit's standalone `test_api.py` in a copy-out directory; scientific benchmarking and wet-lab validation remain the user's responsibility. See [DEVELOPMENT.md](DEVELOPMENT.md) for common fixes.

## 11. Roadmap

- Activate full local inference workflows for remaining report-reader toolkits and complete local fixtures for `prime`, `alphafold2`, `alphafold3`, `boltz2`, `foldseek`, and `boltzgen`.
- Publish tagged GitHub Releases with pinned schema manifests and optional PyPI packaging for the core CLI/client layer.
- Expand MCP `run_tool` support for explicit per-call `device` and `batch_size` overrides.

## 12. Licensing & Citation

ZymeKit wrapper code, CLI, MCP server, utilities, and documentation are open source under the **Apache-2.0 License**. Each wrapped scientific model, binary, and curated database retains its own license and citation terms, documented under **Sources & Citation** in its toolkit `README.md` and Docs page.
