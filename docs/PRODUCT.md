# ZymeKit Product Overview

## 1. Positioning

**ZymeKit** is a universal computational infrastructure for enzyme discovery and engineering. It unifies **156 specialized computational biology, cheminformatics, quantum chemistry, and deep-learning tools** across **9 scientific modules** behind one typed Python API, one CLI, runnable Jupyter notebooks, and a local Model Context Protocol (MCP) server—while keeping every tool isolated in its own runtime environment.

## 2. Target Users & Core Use Cases

- **Enzyme discovery & metagenomic mining teams** calling ORFs from metagenomic contigs (`Pyrodigal`), screening billion-scale databases (`DIAMOND`, `MMseqs2`), annotating plastic-active enzymes and biosynthetic gene clusters (`PAZy`, `antiSMASH`), and predicting EC/GO function, reaction compatibility, and optimal operating conditions (`pHopt`, `Topt`, `Tm`).
- **Protein & metabolic engineers** segmenting multi-domain enzymes (`Merizo`, `Chainsaw`), reconstructing thermostable ancestors (`GRASP`, `FireProt-ASR`), calculating catalytic residue $pK_a$ shifts (`PROPKA3`), scanning surface solubility and N-glycosylation risks (`CamSol`, `NetNGlyc`), engineering disulfide bonds (`Disulfide by Design 2`), scoring mutations (`ProSST`, `GEMME`, `ThermoMPNN`), scaffolding theozymes (`Riff-Diff`), and designing wet-lab mutagenesis/cloning/degenerate primers (`utils_helpers/`).
- **AI scientific agents & workflow developers** needing deterministic JSON schemas, honest structured failure codes (`BACKEND_UNAVAILABLE`), GPU-0 concurrency isolation, and zero-import-overhead tool discovery over MCP stdio.

## 3. Core Capabilities (9 Modules / 156 Tools)

| Module | Tools | Verified (Reference) | Scientific Coverage |
| --- | ---: | ---: | --- |
| **Sequence Analysis** | 15 | 15 | Sequence search, metagenomic ORF calling, MSA, clustering, and protein/3Di language model embeddings |
| **Evolutionary Analysis** | 11 | 11 | Phylogenetic inference, ancestral sequence reconstruction, conservation, SSNs, orthology, and genome neighborhoods |
| **Functional Annotation** | 37 | 37 | Protein and plastic-degrading families, biosynthetic gene clusters, EC/GO, reaction informatics, sites, mechanisms, and cofactors |
| **Structure Analysis** | 24 | 24 | 3D structure prediction, structural search and alignment, domain segmentation, geometry quality, pockets/tunnels, interfaces, and metal sites |
| **Enzyme Properties** | 25 | 25 | Enzyme kinetics (kcat/Km/Ki), specificity, optimal pH and residue pKa, thermostability, solubility, N-glycosylation risk, and localization |
| **Protein Engineering** | 19 | 18 | Mutation fitness, epistasis and ddG, engineered disulfides, 3D inverse folding, and de novo catalytic-motif/binder design |
| **Molecular Modeling** | 16 | 15 | Rigid and induced-fit docking, ligand force-field parameterization, Poisson-Boltzmann electrostatics, xTB quantum chemistry, dynamics, and MD analysis |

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

- **Isolated per-tool environments**: Each toolkit owns its own `install.sh`, `requirements.txt`, `api.py`, and `schema.json`, and executes in an isolated subprocess using its configured Python interpreter. Conflicting PyTorch, JAX, CUDA, AmberTools/OpenFF, BioPython, and native binary versions never collide.
- **Private host mapping (`local.json`)**: Host-specific interpreter paths, weight directories (`assets`, exported automatically as `<KEY>_DATA`), `bin` paths, and tool-prefixed `env` paths live strictly in a gitignored `local.json` file—never hardcoded in public source code.
- **Fingerprint verification gate (`verification.json`)**: Before exposing a tool to `list`, `run`, or MCP, ZymeKit checks SHA-256 fingerprints of its executable package files (`api.py`, `schema.json`, `examples/request.json`, `test_api.py`, `install.sh`, `example.py`, `requirements.txt`, and non-image example inputs). Documentation (`README.md`) and preview images (`.png`, `.jpg`, `.jpeg`, `.svg`, `.gif`, `.webp`) are excluded from the fingerprint so editing docs or banners never locks verified tools. Changing code, schemas, tests, or example inputs simply requires running `python zymekit.py verify <tool_key>`.
- **Shared supporting layers**: Routine sequence/structure I/O and wet-lab mutagenesis/cloning/degenerate-library design live in `utils.py` (`utils_helpers/` — including `primer3_mutagenesis`, `cloning_assembly_check`, and `swiftlib_library_design`), dimensionality reduction/clustering/multi-objective ranking live in `data_utils/`, and PyMOL/Mol*/Logomaker/MSA viewers live in `visualization/`.

## 6. Capability Matrix Summary

Every tool in ZymeKit is explicitly categorized by what the wrapper executes locally (full CSV: [`docs/capabilities.csv`](capabilities.csv); visual browser: [Tool Catalog](../tools/README.md)):

| Capability | Tools | Execution Scope |
| --- | ---: | --- |
| **Local inference** | 122 | Executes local ML models, bioinformatics binaries, or computational physics/cheminformatics/QM engines. |
| **Report reader** | 17 | Parses, validates, or summarizes archived outputs, logs, trajectories, or alignment/structure files without running model inference. |
| **Database lookup** | 15 | Queries curated offline enzyme, family, domain, or biochemical reaction snapshots. |
| **License required** | 1 | Requires a separate academic or commercial license (`FoldX`) installed locally by the user. |
| **Catalog entry** | 1 | Tracks catalog metadata and local environment readiness (`RFD4-Proteina`); no executable inference API yet. |

**Reference deployment verification (154 / 156 tools verified on 2026-12-25):**
- **154 tools** pass local `zymekit verify` on the reference deployment, including all 15 Sequence Analysis tools, all 11 Evolutionary Analysis tools, all 37 Functional Annotation tools, all 24 Structure Analysis tools, all 25 Enzyme Properties tools, 18/19 Protein Engineering tools, 15/16 Molecular Modeling tools, all 3 Wet-Lab DBTL tools, and all 6 Metagenomic Dark Matter tools.
- **2 tools** remain unverified locally pending external weights/runtime installation:
  - `boltzgen`: external BoltzGen runtime and weights not configured on the reference host (standalone schema and `dry_run` unit tests pass in copy-out verification).
  - `dynamicbind`: `luwei0917/DynamicBind` code, GPU PyTorch/PyG/e3nn environment, and local ESM-2 650M embedding pipeline pass copy-out tests; official `workdir.zip` weights on Zenodo returned an `HTTP 403 /unblock` anti-bot gate, so full diffusion checkpoint verification awaits manual download into `DYNAMICBIND_DATA/workdir/`.

## 7. Installation & Onboarding (5 Steps)

1. **Clone ZymeKit:** `git clone https://github.com/Gabriel-QIN/ZymeKit.git && cd ZymeKit`
2. **Create base environment & editable install:** `conda env create -f environment.yml && conda activate zymekit-api && pip install -e .` (editable mode only, because toolkits resolve relative to the checkout).
3. **Install desired toolkits:** Run `bash install.sh && bash install.sh --check` inside `tools/<module>/<category>/<tool_key>/`.
4. **Configure `local.json`:** Map each installed tool key to its isolated `python`, `assets`, `bin`, and optional tool-prefixed `env` paths.
5. **Verify & run:** Run `python zymekit.py verify <tool_key>` to unlock the tool, then call it via CLI, Python, Notebook, or MCP.

## 8. User Experience Walkthrough

A typical end-to-end enzyme engineering session follows **Discover -> Choose -> Install -> Verify -> Run -> Design & Clone**:

1. **Call ORFs & mine homologs** from metagenomic contigs with **Pyrodigal** and **DIAMOND** / **MMseqs2**, or search remote structural homologs with **ProstT5** + **Foldseek**.
2. **Segment domains & inspect active-site microenvironments** using **Merizo** / **Chainsaw**, **P2Rank**, **PeSTo**, **PROPKA3**, and **PDB2PQR + APBS**.
3. **Score kinetics, specificity, and expression risks** with **CatPred**, **EpHod**, **Seq2Topt**, **CamSol**, and **NetNGlyc**.
4. **Reconstruct ancestors & engineer mutations/disulfides** with **FireProt-ASR**, **GRASP**, **ProSST**, **GEMME**, **Disulfide by Design 2**, and **LigandMPNN**.
5. **Dock, parameterize, and refine reaction pathways** with **Uni-Dock**, **AmberTools** / **OpenFF Toolkit**, and **xTB**.
6. **Generate wet-lab constructs** directly with `utils.primer3_mutagenesis`, `utils.cloning_assembly_check`, and `utils.swiftlib_library_design`.

## 9. Complete Method Catalog (156 Tools)

### Sequence Analysis (15 tools)

- [BLASTp](../tools/sequence_analysis/sequence_search/blastp/README.md) — Pairwise BLASTp on two supplied strings, no external database. *(Local inference)*
- [MMseqs2](../tools/sequence_analysis/sequence_search/mmseqs/README.md) — Search an inline protein FASTA collection with one supplied protein query. *(Local inference)*
- [HMMER](../tools/sequence_analysis/sequence_search/hmmsearch/README.md) — Score supplied targets against a temporary profile built from an existing alignment. *(Local inference)*
- [MAFFT](../tools/sequence_analysis/sequence_alignment/mafft/README.md) — Align short protein sequences with MAFFT 7 and return gapped rows in input order. *(Local inference)*
- [MUSCLE](../tools/sequence_analysis/sequence_alignment/muscle/README.md) — Align short protein records with MUSCLE 5 and restore input order after a single replicate. *(Local inference)*
- [Clustal Omega](../tools/sequence_analysis/sequence_alignment/clustalo/README.md) — Compute an ordered protein alignment with Clustal Omega and optional iterative refinement. *(Local inference)*
- [CD-HIT](../tools/sequence_analysis/sequence_clustering/cdhit/README.md) — Cluster supplied rows with CD-HIT. Only equal-length records can share a cluster. *(Local inference)*
- [ESM-2](../tools/sequence_analysis/protein_representation/esm2/README.md) — Compute a whole-record ESM-2 embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. *(Local inference)*
- [ProtT5](../tools/sequence_analysis/protein_representation/prott5/README.md) — Compute a whole-record ProtT5-XL-UniRef50 embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. *(Local inference)*
- [SaProt](../tools/sequence_analysis/protein_representation/saprot/README.md) — Compute a whole-record SaProt embedding or pair similarity. The differences task compares existing equal-length records without a model. Requires paired amino acid and 3Di letters. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with -- marking one gap. *(Local inference)*
- [ProTrek](../tools/sequence_analysis/protein_representation/protrek/README.md) — Compute a whole-record ProTrek embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. *(Local inference)*
- [ESM3](../tools/sequence_analysis/protein_representation/esm3/README.md) — Tokenize a supplied sequence with the ESM3 SDK or compare observed differences in two supplied records. Model inference is unavailable in this MCP release. Use alignment_summary on two aligned rows with - marking one gap. *(Local inference)*
- [Pyrodigal](../tools/sequence_analysis/metagenomic_gene_prediction/pyrodigal/README.md) — Predict prokaryotic and metagenomic open reading frames (ORFs), completeness flags, GC content, and translated protein sequences using Pyrodigal. *(Local inference)*
- [DIAMOND](../tools/sequence_analysis/sequence_search/diamond/README.md) — Fast protein homology alignment using DIAMOND (makedb + blastp) on inline sequences or FASTA files. *(Local inference)*
- [ProstT5](../tools/sequence_analysis/protein_representation/prostt5/README.md) — Translate between protein amino acid sequences and Foldseek 3Di structural tokens (aa_to_3di, 3di_to_aa) or compute 1,024-dimensional ProstT5 embeddings and pairwise similarity (embed) offline. *(Local inference)*

### Evolutionary Analysis (11 tools)

- [IQ-TREE](../tools/evolutionary_analysis/phylogenetic_inference/iqtree/README.md) — Infer a protein tree with IQ-TREE. Return Newick and branch lengths for the supplied alignment. *(Local inference)*
- [FastTree](../tools/evolutionary_analysis/phylogenetic_inference/fasttree/README.md) — Infer a protein tree with FastTree. Return Newick, branch lengths and available local support. *(Local inference)*
- [ConSurf](../tools/evolutionary_analysis/evolutionary_conservation/consurf/README.md) — Summarize alignment columns with the ConSurf MSA parser. Counts describe the input and do not estimate evolutionary rates. *(Report reader)*
- [Rate4Site](../tools/evolutionary_analysis/evolutionary_conservation/rate4site/README.md) — Summarize relative evolutionary rates from a supplied alignment. *(Local inference)*
- [EFI-EST](../tools/evolutionary_analysis/sequence_similarity_networks/efi_est/README.md) — Compute network density from node and edge counts with EFI-EST. Assumes one existing simple undirected network. *(Report reader)*
- [MCL](../tools/evolutionary_analysis/sequence_similarity_networks/mcl/README.md) — Cluster a nonnegative symmetric adjacency matrix. Returns zero-based vertex groups. *(Local inference)*
- [OrthoFinder](../tools/evolutionary_analysis/orthology_and_genomic_context/orthofinder/README.md) — Run real OrthoFinder orthogroup inference on species FASTA proteomes or inspect an existing GeneCount table. *(Local inference)*
- [eggNOG-mapper](../tools/evolutionary_analysis/orthology_and_genomic_context/eggnog_mapper/README.md) — Measure field completeness in an existing eggNOG-mapper annotations file. *(Report reader)*
- [EFI-GNT](../tools/evolutionary_analysis/orthology_and_genomic_context/efi_gnt/README.md) — Count supplied neighbor observations using the EFI-GNT GND reader. Returns one count per input record without inferring new neighbors. *(Report reader)*
- [GRASP](../tools/evolutionary_analysis/ancestral_sequence_reconstruction/grasp/README.md) — Infer ancestral protein sequences and Partial Order Graph (POG) indel histories with GRASP. *(Local inference)*
- [FireProt-ASR](../tools/evolutionary_analysis/ancestral_sequence_reconstruction/fireprot_asr/README.md) — Automated FireProt-ASR ancestral sequence reconstruction pipeline orchestrating sequence dereplication, MAFFT alignment, IQ-TREE ML phylogeny with empirical Bayes ASR, clade gap handling, and ancestral candidate ranking. *(Local inference)*

### Functional Annotation (37 tools)

- [InterProScan](../tools/functional_annotation/protein_family_classification/interproscan/README.md) — Count match locations by analysis in a protein TSV export. *(Report reader)*
- [Pfam](../tools/functional_annotation/protein_family_classification/pfam/README.md) — Read Pfam-A 39.0 family metadata by accession. *(Database lookup)*
- [dbCAN](../tools/functional_annotation/protein_family_classification/dbcan/README.md) — Run real dbCAN CAZyme annotation on protein FASTA or summarize an existing overview.tsv report. *(Local inference)*
- [MEROPS](../tools/functional_annotation/protein_family_classification/merops/README.md) — MEROPS family and subfamily examples. *(Database lookup)*
- [ESTHER](../tools/functional_annotation/protein_family_classification/esther/README.md) — ESTHER family names by prefix. *(Database lookup)*
- [CAZy](../tools/functional_annotation/protein_family_classification/cazy/README.md) — CAZy family cross-references in the local dbCAN subset. *(Database lookup)*
- [PANTHER](../tools/functional_annotation/protein_family_classification/panther/README.md) — PAINT annotations for three local PANTHER families only. *(Database lookup)*
- [CATH](../tools/functional_annotation/protein_family_classification/cath/README.md) — Read local CATH 4.3.0 domain classes. *(Database lookup)*
- [SCOPe](../tools/functional_annotation/protein_family_classification/scope/README.md) — Read SCOPe domain assignments by PDB ID. *(Database lookup)*
- [CLEAN](../tools/functional_annotation/function_and_ec_prediction/clean/README.md) — Predict EC numbers from a single protein sequence using CLEAN split100 (ESM-1b + LayerNormNet contrastive embeddings, max 1,022 residues), or validate an exported distance CSV with operation='inspect_report'. *(Local inference)*
- [ProteInfer](../tools/functional_annotation/function_and_ec_prediction/proteinfer/README.md) — Tally annotation types in an existing ProteInfer export. File inspection only. No model inference. *(Report reader)*
- [GraphEC](../tools/functional_annotation/function_and_ec_prediction/graphec/README.md) — Predict EC numbers and catalytic active-site residue scores from a protein chain PDB structure using the pretrained GraphEC 5-fold GNN ensembles (ProtT5-XL + DSSP + 10 A geometric residue graph), or validate a top-five GraphEC text export. *(Local inference)*
- [HitEC](../tools/functional_annotation/function_and_ec_prediction/hit_ec/README.md) — Predict level-4 EC numbers from a single protein sequence using HIT-EC v2.0.0 (hierarchical Transformer, max 1,023 residues), or inspect an exported trace with operation='inspect_report'. *(Local inference)*
- [DeepFRI](../tools/functional_annotation/function_and_ec_prediction/deepfri/README.md) — Predict GO terms (CC, BP, MF) or EC numbers from a protein sequence (DeepCNN) or C-alpha structure (GraphConv) using DeepFRI pretrained models, run the fixed public reference benchmark, or inspect an exported CSV report. *(Local inference)*
- [DPFunc](../tools/functional_annotation/function_and_ec_prediction/dpfunc/README.md) — Predict Gene Ontology (GO) terms (CC, BP, MF) from a protein chain PDB structure and optional InterPro domain accessions using the pretrained DPFunc 3-fold ensemble (ESM-2 t33 + GCN + domain-guided attention), run the fixed 1UBI-A reference benchmark, or validate a DPFunc manifest. *(Local inference)*
- [SelenzymeRF](../tools/functional_annotation/reaction_informatics/selenzymerf/README.md) — Retrieve and rank candidate enzymes for a query reaction SMILES using SelenzymeRF (RXNMapper atom mapping plus Morgan and reacting-fragment similarity), or look up one MetaNetX reaction with operation='lookup_reaction'. *(Local inference)*
- [ClipZyme](../tools/functional_annotation/reaction_informatics/clipzyme/README.md) — Encode an atom-mapped biochemical reaction with pretrained CLIPZyme and rank candidate enzymes from the screening index by cosine similarity. *(Local inference)*
- [Reaction2EC](../tools/functional_annotation/reaction_informatics/reaction2ec/README.md) — Search EC numbers by Rhea reaction SMILES (exact and similarity-ranked against rhea-reaction-smiles.tsv) or look up exact EC cross-references by Rhea identifier. *(Database lookup)*
- [EnzymeCAGE](../tools/functional_annotation/reaction_informatics/enzymecage/README.md) — Score enzyme-reaction compatibility pairs using pretrained EnzymeCAGE (GVP geometric pocket + ESM-C 600M + DRFP features). *(Local inference)*
- [Reaction2Enzyme](../tools/functional_annotation/reaction_informatics/reaction2enzyme/README.md) — Search UniProt enzyme accessions by Rhea reaction SMILES (exact and similarity-ranked against rhea-reaction-smiles.tsv) or look up exact accessions by Rhea identifier. *(Database lookup)*
- [RXNMapper](../tools/functional_annotation/reaction_informatics/rxnmapper/README.md) — Map atoms in one supplied reaction SMILES with RXNMapper. Report the actual ALBERT device. *(Local inference)*
- [DRFP](../tools/functional_annotation/reaction_informatics/drfp/README.md) — Compute a binary DRFP reaction fingerprint with selectable width, radius, ring, rooting and hydrogen options. *(Local inference)*
- [RXNFP](../tools/functional_annotation/reaction_informatics/rxnfp/README.md) — Compute a 256-element RXNFP fingerprint by default or classify one reaction SMILES with task=classify. The classifier returns ranked numeric class IDs and softmax scores over 50 outputs. *(Local inference)*
- [RDKit](../tools/functional_annotation/reaction_informatics/rdkit/README.md) — Calculate molecular formula and average mass with RDKit from one inline SMILES or SDF record. Exact mass and isotope-aware formulas are optional. *(Local inference)*
- [EnzyMM](../tools/functional_annotation/catalytic_site_annotation/enzymm/README.md) — Search a single PDB structure against M-CSA catalytic site templates with EnzyMM 0.5.0 (Singularity) and return ranked motif residue assignments and summary counts. *(Local inference)*
- [M-CSA](../tools/functional_annotation/catalytic_site_annotation/mcsa/README.md) — M-CSA ID to EC number via the EnzyMM cross-reference only. *(Database lookup)*
- [Rhea](../tools/functional_annotation/catalytic_mechanism/rhea/README.md) — Look up one exact ID in a local Rhea TSV. A blank EC column is preserved. The reviewed snapshot has no populated EC entries. *(Database lookup)*
- [BRENDA](../tools/functional_annotation/catalytic_mechanism/brenda/README.md) — Count distinct reaction IDs per EC in EnzymeMap v2 derived from BRENDA 2023. *(Database lookup)*
- [SABIO-RK](../tools/functional_annotation/catalytic_mechanism/sabio_rk/README.md) — Read the name and classification metadata for one SABIO-RK EC key, including provisional codes. No kinetic measurements are returned. *(Database lookup)*
- [KEGG Reaction](../tools/functional_annotation/catalytic_mechanism/kegg_reaction/README.md) — Read a KEGG reaction title and optionally preserve the complete description from a local list. *(Database lookup)*
- [DISCODE](../tools/functional_annotation/cofactor_prediction_and_annotation/discode/README.md) — Classify a supplied protein record with the local DISCODE cofactor classifier. Return only the two independent NAD and NADP decisions. *(Local inference)*
- [EasIFA](../tools/functional_annotation/catalytic_site_annotation/easifa/README.md) — Reconcile counts, identifiers and optional array lengths in an archived EasIFA batch report. Only aggregate counts are returned. No model execution. *(Report reader)*
- [MechFind](../tools/functional_annotation/catalytic_site_annotation/mechfind/README.md) — Count the dimensions and repetitions in a saved MechFind notebook display. No code or solver is run and no identifiers are returned. *(Report reader)*
- [Squidly](../tools/functional_annotation/catalytic_site_annotation/squidly/README.md) — Check group coverage and F1 arithmetic in an existing Squidly families_results CSV. Returns only aggregate file-quality counts. No inference. *(Report reader)*
- [EnzGFM](../tools/functional_annotation/function_and_ec_prediction/enzgfm/README.md) — Inspect chronological consistency of a saved EnzGFM trainer_state.json log. Returns event counts and step bounds only. No training or inference. *(Report reader)*
- [PAZy](../tools/functional_annotation/protein_family_classification/pazy/README.md) — Offline PAZy (Plastics-Active Enzymes Database) lookup, metadata filter, and sequence similarity search. *(Database lookup)*
- [antiSMASH](../tools/functional_annotation/protein_family_classification/antismash/README.md) — Detect and annotate biosynthetic gene clusters (BGCs) with antiSMASH 7.x or inspect existing antiSMASH JSON/GenBank reports. *(Local inference)*

### Structure Analysis (24 tools)

- [AlphaFold 2](../tools/structure_analysis/structure_prediction/alphafold2/README.md) — Predict protein structures locally with ColabFold / AlphaFold 2 (colabfold_batch), or summarize saved predicted-LDDT logits. *(Local inference)*
- [AlphaFold 3](../tools/structure_analysis/structure_prediction/alphafold3/README.md) — Predict biomolecular structures with AlphaFold 3 (operation='predict') or group existing atom confidence values by official category and chain (operation='confidence'). *(Local inference)*
- [Boltz-2](../tools/structure_analysis/structure_prediction/boltz2/README.md) — Run Boltz-2 biomolecular structure prediction or aggregate saved PDE logits. *(Local inference)*
- [ESMFold](../tools/structure_analysis/structure_prediction/esmfold/README.md) — Predict single-chain protein 3D structure from an amino-acid sequence using ESMFold v1 (Meta AI / Hugging Face), or summarize B-factor pLDDT values from an existing PDB file with operation='summarize_confidence'. *(Local inference)*
- [ESMFold2](../tools/structure_analysis/structure_prediction/esmfold2/README.md) — Reduce saved ESMFold2 confidence logits by atom and token with the installed SDK. *(Local inference)*
- [RoseTTAFold3](../tools/structure_analysis/structure_prediction/rosettafold3/README.md) — Verify RF3 assets by default or predict the fixed 5VHT dimer in single or batch mode on CPU or CUDA. *(Local inference)*
- [OpenDDE](../tools/structure_analysis/structure_prediction/opendde/README.md) — Predict all-atom biomolecular structures with OpenDDE v1.2.0 (Apache-2.0, opendde_v1). *(Local inference)*
- [Foldseek](../tools/structure_analysis/structure_search_and_alignment/foldseek/README.md) — Search protein structures via Foldseek Web API (default), download hit PDB/mmCIF files in parallel from RCSB/AlphaFold DB, or run local pairwise Foldseek easy-search. *(Local inference)*
- [DALI](../tools/structure_analysis/structure_search_and_alignment/dali/README.md) — Compare a single chain from each of two PDB inputs. *(Local inference)*
- [TM-align](../tools/structure_analysis/structure_search_and_alignment/tm_align/README.md) — Compare the first protein segment of two PDB or mmCIF records with TM-align. Return ordered length-normalized TM-scores, aligned length and RMSD. *(Local inference)*
- [US-align](../tools/structure_analysis/structure_search_and_alignment/usalign/README.md) — Compare one selected chain from each of two supplied PDB or mmCIF records with US-align. Return TM-scores, model lengths, fitted RMSD and identity. *(Local inference)*
- [TM-Vec](../tools/structure_analysis/structure_search_and_alignment/tmvec/README.md) — Compute TM-Vec cosine similarity and distance between two existing records. No database search. *(Local inference)*
- [FoldMason](../tools/structure_analysis/structure_search_and_alignment/foldmason/README.md) — Align two inline PDB or mmCIF structures and return amino acid FASTA. *(Local inference)*
- [MolProbity](../tools/structure_analysis/structure_quality_assessment/molprobity/README.md) — MolProbity geometry only, no overall score. *(Local inference)*
- [DSSP](../tools/structure_analysis/protein_structure_analysis/dssp/README.md) — Assign secondary structure from inline PDB coordinates with mkdssp. The residue table excludes headers and chain breaks. *(Local inference)*
- [FreeSASA](../tools/structure_analysis/protein_structure_analysis/freesasa/README.md) — Calculate solvent-accessible area and atom counts from PDB or mmCIF text with FreeSASA. The default calculation uses the first model and excludes HETATM records and hydrogens. *(Local inference)*
- [STRIDE](../tools/structure_analysis/protein_structure_analysis/stride/README.md) — Assign secondary structure with STRIDE and return the report and residue records. *(Local inference)*
- [P2Rank](../tools/structure_analysis/binding_pockets_and_tunnels/p2rank/README.md) — Predict ligand-binding pockets from an inline PDB or mmCIF structure using P2Rank 2.5.1, or validate an existing predictions CSV with operation='inspect_report'. *(Local inference)*
- [fpocket](../tools/structure_analysis/binding_pockets_and_tunnels/fpocket/README.md) — Detect and rank binding pockets with druggability scores, volumes, SASA, centers, and lining residues on one PDB model using fpocket. *(Local inference)*
- [CAVER](../tools/structure_analysis/binding_pockets_and_tunnels/caver/README.md) — Compute and rank protein tunnel profiles for one PDB frame using CAVER 3.0.3 with configurable starting point and probe geometry. *(Local inference)*
- [PeSTo](../tools/structure_analysis/binding_interfaces/pesto/README.md) — Predict protein, DNA/RNA, ion, ligand, and lipid binding interfaces from an inline PDB structure using PeSTo-i_v4_1, or compute evaluation metrics with operation='evaluate_report'. *(Local inference)*
- [PRIME](../tools/structure_analysis/metal_binding_sites/prime/README.md) — Predict protein metal-binding sites for 14 metal ions using PRIME (probe-based deep learning representations). *(Local inference)*
- [Merizo](../tools/structure_analysis/domain_segmentation/merizo/README.md) — Segment 3D protein structures into structural domains using Merizo (Invariant Point Attention) and return domain boundaries, residue ranges, per-domain lengths, and pIoU confidence. *(Local inference)*
- [Chainsaw](../tools/structure_analysis/domain_segmentation/chainsaw/README.md) — Predict protein structural domain boundaries and confidence scores from PDB or mmCIF structures using Chainsaw (fully convolutional neural network over distance and secondary-structure matrices). *(Local inference)*

### Enzyme Properties (25 tools)

- [CatPred](../tools/enzyme_properties/enzyme_kinetics/catpred/README.md) — Predict enzyme kinetic parameters (kcat, Km, Ki) and MVE ensemble uncertainty from protein sequence and substrate SMILES using CatPred 1.0.1, or audit an exported kcat CSV with operation='inspect_report'. *(Local inference)*
- [UniKP](../tools/enzyme_properties/enzyme_kinetics/unikp/README.md) — Predict enzyme kinetic parameters (kcat, Km, kcat/Km) from protein sequence and substrate SMILES using UniKP (ProtT5-XL-UniRef50 + SMILES Transformer + ExtraTreesRegressor), or audit an exported JSON report with operation='inspect_report'. *(Local inference)*
- [CataPro](../tools/enzyme_properties/enzyme_kinetics/catapro/README.md) — Predict enzyme kinetic parameters (kcat, Km, kcat/Km) from protein sequence and substrate SMILES using CataPro (ProtT5-XL-UniRef50 + MolT5-base + MACCS keys, 10-fold ensemble), or audit an exported JSON report with operation='inspect_report'. *(Local inference)*
- [TurNuP](../tools/enzyme_properties/enzyme_kinetics/turnup/README.md) — Predict enzyme turnover number (kcat, s^-1) from protein sequence and complete substrate-to-product reaction SMILES using TurNuP (ESM-1b + difference reaction fingerprint + XGBoost), or audit modeled-length coverage in an exported JSON report with operation='inspect_report'. *(Local inference)*
- [ESP](../tools/enzyme_properties/substrate_specificity/esp/README.md) — Predict enzyme-substrate compatibility probability with Alexander Kroll ESP (molecular GNN + task-specific 33-layer ESM-1b + XGBoost), or audit an exported ESP JSON report with operation='inspect_report'. *(Local inference)*
- [ProSmith](../tools/enzyme_properties/substrate_specificity/prosmith/README.md) — Predict enzyme-substrate compatibility probability with ProSmith (ESM-1b + ChemBERTa-77M-MTR + multimodal Transformer ESP checkpoint), or audit an exported ProSmith JSON report with operation='inspect_report'. *(Local inference)*
- [EZSpecificity](../tools/enzyme_properties/substrate_specificity/ezspecificity/README.md) — Predict pairwise enzyme-substrate specificity logits with EZSpecificity (structure_sequence EGNN + cross-attention checkpoint) using author-prepared docked structure, ESM, and GROVER LMDB features, or audit an exported EZSpecificity logit report with operation='inspect_report'. *(Local inference)*
- [FusionESP](../tools/enzyme_properties/substrate_specificity/fusionesp/README.md) — Predict enzyme-substrate cosine similarity and binary interaction with FusionESP-1280 (ESM-2 650M + MoLFormer-XL-both-10pct + contrastive projection head), or audit an exported FusionESP JSON report with operation='inspect_report'. *(Local inference)*
- [EpHod](../tools/enzyme_properties/optimal_ph/ephod/README.md) — Predict enzyme optimal pH from a single protein sequence using EpHod (ESM-1v + RLATtr and SVR ensemble), or reconcile an exported CSV with operation='inspect_report'. *(Local inference)*
- [OpHPred](../tools/enzyme_properties/optimal_ph/ophpred/README.md) — Predict enzyme optimal pH from a single protein sequence using OphPred (OptimalPh: ESM-2 650M with XGBoost, KNN, and k-mer regressors), or reconcile an exported JSON report with operation='inspect_report'. *(Local inference)*
- [OpHReda](../tools/enzyme_properties/optimal_ph/ophreda/README.md) — Predict enzyme optimal pH from a single protein sequence using OpHReda (ESM-2 150M + retrieved embedding augmentation), or inspect an exported retrieval report with operation='inspect_report'. *(Local inference)*
- [GraphEC-pH](../tools/enzyme_properties/optimal_ph/graph_ec_ph/README.md) — Classify enzyme optimum pH into acidic (<5), neutral (5-9), or alkaline (>9) using the five-fold GraphEC-pH geometric graph ensemble, or inspect an exported JSON report with operation='inspect_report'. *(Local inference)*
- [TemStaPro](../tools/enzyme_properties/thermostability_and_optimal_temperature/temstapro/README.md) — Predict protein thermostability across nine temperature thresholds (40-80 °C) using TemStaPro (ProtT5-XL-UniRef50 embeddings plus 45 ensemble MLP classifiers), or inspect an exported JSON report with operation='inspect_report'. *(Local inference)*
- [Seq2Topt](../tools/enzyme_properties/thermostability_and_optimal_temperature/seq2topt/README.md) — Predict enzyme optimum temperature (Topt) or melting temperature (Tm) in degrees Celsius using Seq2Topt/Seq2Tm (ESM-2 8M embeddings plus multi-attention residual CNN, max 1,022 residues), or inspect paired benchmark CSVs with operation='inspect_report'. *(Local inference)*
- [NetSolP](../tools/enzyme_properties/solubility_and_aggregation/netsolp/README.md) — Predict E. coli protein solubility and usability probabilities using the official quantized NetSolP-D ONNX models (ESM-1b distilled), or verify exported five-model CSV averages with operation='inspect_report'. *(Local inference)*
- [PLM_Sol](../tools/enzyme_properties/solubility_and_aggregation/plm_sol/README.md) — Predict binary E. coli protein solubility using PLM-Sol (ProtT5-XL-UniRef50 per-residue embeddings plus official biLSTM/TextCNN classifier, min 9 residues), or inspect exported PLM_Sol JSON reports with operation='inspect_report'. *(Local inference)*
- [ProtSolM](../tools/enzyme_properties/solubility_and_aggregation/protsolm/README.md) — Predict binary protein solubility using ProtSolM (ESM-2 650M embeddings, ProtSSN k20_h512 EGNN, and DSSP/mdtraj structural features; optional automatic ESMFold v1 folding when pdb_path is omitted), or inspect exported logits with operation='inspect_report'. *(Local inference)*
- [Aggrescan3D](../tools/enzyme_properties/solubility_and_aggregation/aggrescan3d/README.md) — Compute structure-based protein aggregation propensity scores (A3D) in static mode using the Python 3 port of Aggrescan3D (aggrescan3d_py3) and bundled FreeSASA. *(Local inference)*
- [DeepTMHMM](../tools/enzyme_properties/localization_and_topology/deeptmhmm/README.md) — Predict residue topology for one protein FASTA with local DeepTMHMM 1.0 Academic. Non-commercial academic use only. *(Local inference)*
- [DeepSig](../tools/enzyme_properties/localization_and_topology/deepsig/README.md) — Predict signal peptides and cleavage sites from a single protein sequence using DeepSig v1.2.5 (CPU-only 20-CNN + 20-CRF ensemble), or audit interval coverage in an exported feature report. *(Local inference)*
- [ProsperousPlus](../tools/enzyme_properties/protease_cleavage_prediction/prosperousplus/README.md) — Predict protease cleavage sites from a single protein sequence using pretrained ProsperousPlus models (CPU-only PyCaret/scikit-learn/AODE), or detect duplicate/conflicting rows in an exported results.csv. *(Local inference)*
- [Seq2Tm](../tools/enzyme_properties/thermostability_and_optimal_temperature/seq2tm/README.md) — Predict enzyme melting temperature (Tm, in degrees Celsius) from a single protein sequence using standalone Seq2Tm (ESM-2 8M + MultiAttModel), or inspect an archived CSV report with operation='inspect_report'. *(Local inference)*
- [PROPKA3](../tools/enzyme_properties/electrostatics_and_pka/propka3/README.md) — Predict residue pKa values, 3D microenvironment shifts, burial percentages, and pH-dependent protonation states from a PDB structure using PROPKA3. *(Local inference)*
- [CamSol](../tools/enzyme_properties/solubility_and_aggregation/camsol/README.md) — Compute intrinsic and structure-corrected CamSol protein solubility profiles, identify solvent-exposed poorly soluble surface patches via FreeSASA and 10 A spatial neighborhood weighting, and suggest rational solubility-enhancing mutations. *(Local inference)*
- [NetNGlyc](../tools/enzyme_properties/post_translational_modification/netnglyc/README.md) — Scan enzyme sequences and optional 3D PDB/mmCIF structures for N-linked glycosylation sequons (N-X-S/T and optional N-X-C) using Gupta & Brunak consensus propensity scoring, FreeSASA solvent accessibility, and catalytic-pocket proximity risk assessment. *(Local inference)*

### Protein Engineering (19 tools)

- [FoldX](../tools/protein_engineering/mutation_effects/foldx/README.md) — Compute protein mutation ddG, repair structures, evaluate stability, and analyze complexes using the FoldX empirical force field. *(License required)*
- [ESM-1v](../tools/protein_engineering/mutation_effects/esm1v/README.md) — Score single-site protein mutations using ESM-1v (esm1v_t33_650M_UR90S_1) zero-shot log-likelihood ratios. *(Local inference)*
- [ThermoMPNN](../tools/protein_engineering/mutation_effects/thermompnn/README.md) — Single-mutation thermodynamic stability change (ddG, kcal/mol) prediction using ThermoMPNN (thermoMPNN_default.pt). *(Local inference)*
- [SaProtDG](../tools/protein_engineering/mutation_effects/saprotdg/README.md) — Predict single-site mutation ΔΔG (ΔG_mutant - ΔG_wild_type) using SaProt-ddG with sequence-only masked structure tokens ('#'). *(Local inference)*
- [ProteinMPNN](../tools/protein_engineering/inverse_folding/proteinmpnn/README.md) — Design amino-acid sequences conditioned on a protein backbone PDB structure using ProteinMPNN (v_48_020). *(Local inference)*
- [LigandMPNN](../tools/protein_engineering/inverse_folding/ligandmpnn/README.md) — Design amino-acid sequences conditioned on a protein backbone and ligand/HETATM atomic context using LigandMPNN (v_32_010_25). *(Local inference)*
- [SolubleMPNN](../tools/protein_engineering/inverse_folding/solublempnn/README.md) — Design soluble-biased amino-acid sequences conditioned on a protein backbone PDB structure using SolubleMPNN (v_48_020). *(Local inference)*
- [Proton-PottsMPNN](../tools/protein_engineering/inverse_folding/proton_pottsmpnn/README.md) — Protonation-state-aware PottsMPNN for pH-sensitive binder design and per-residue protonation labelling. *(Local inference)*
- [ESM-IF1](../tools/protein_engineering/inverse_folding/esm_if1/README.md) — Inverse-folding sequence log-likelihood scoring and backbone-conditioned sequence sampling using ESM-IF1 (esm_if1_gvp4_t16_142M_UR50). *(Local inference)*
- [PiFold](../tools/protein_engineering/inverse_folding/pifold/README.md) — Predict an amino-acid sequence conditioned on a protein backbone PDB structure using PiFold (one-shot graph neural network inverse folding). *(Local inference)*
- [unZipro](../tools/protein_engineering/inverse_folding/unzipro/README.md) — Predict amino-acid sequence probabilities and recovery from a protein PDB structure using unZipro. *(Local inference)*
- [RFdiffusion](../tools/protein_engineering/protein_design/rfdiffusion/README.md) — Generate de novo protein backbones using RFdiffusion (scripts/run_inference.py with Base_ckpt.pt) inside an isolated temporary directory. *(Local inference)*
- [RFD4-Proteina](../tools/protein_engineering/protein_design/rfd4_proteina/README.md) — All-atom biomolecular structure design (monomers, motif scaffolding, and ligand/protein binders) using RFD4-Proteina flow matching. *(Catalog entry)*
- [BindCraft2](../tools/protein_engineering/protein_design/bindcraft2/README.md) — De novo protein, peptide, and scaffolded binder design using BindCraft2 (AlphaFold2 gradient hallucination + ProteinMPNN redesign + AF2 refolding). *(Local inference)*
- [BoltzGen](../tools/protein_engineering/protein_design/boltzgen/README.md) — Standalone API contract for BoltzGen universal binder design (protein, peptide, nanobody, and small-molecule binders). *(Local inference)*
- [ProSST](../tools/protein_engineering/mutation_effects/prosst/README.md) — Structure-aware zero-shot mutation effect scoring using AI4Protein/ProSST-20 with 3D structure quantization. *(Local inference)*
- [GEMME](../tools/protein_engineering/mutation_effects/gemme/README.md) — Predict single-site and combinatorial protein mutational effects using GEMME (JET2 evolutionary trace and global epistasis). *(Local inference)*
- [Disulfide by Design 2](../tools/protein_engineering/disulfide_engineering/disulfide_by_design/README.md) — Scan a 3D protein structure (PDB or mmCIF) for candidate engineered disulfide bond residue pairs using Disulfide by Design 2 (DbD2) C-beta geometry, tetrahedral S-gamma rotamer placement, chi3 dihedral energy, and B-factor ranking. *(Local inference)*
- [Riff-Diff](../tools/protein_engineering/protein_design/riff_diff/README.md) — Prepare catalytic inverse-rotamer motif assemblies, Rosetta ligand params, and RFdiffusion scaffold contigs using Riff-Diff. *(Local inference)*

### Molecular Modeling (16 tools)

- [AutoDock Vina](../tools/molecular_modeling/molecular_docking/autodock_vina/README.md) — Perform AutoDock Vina 1.2.3 molecular docking, score_only, or local_only minimization on inline PDBQT receptor and ligand files, or split a multi-model PDBQT with operation='split_pdbqt'. *(Local inference)*
- [GNINA](../tools/molecular_modeling/molecular_docking/gnina/README.md) — Run GNINA 1.3.3 CNN scoring, local minimization, or docking on inline receptor and ligand PDBQT files, or inspect built-in atom_types/terms tables with operation='query_table'. *(Local inference)*
- [PLIP](../tools/molecular_modeling/molecular_interactions/plip/README.md) — Count sites and interactions in a PLIP XML report for one existing PDB model. *(Report reader)*
- [ProLIF](../tools/molecular_modeling/molecular_interactions/prolif/README.md) — Count ProLIF contacts between two supplied MOL2 or SDF molecules sharing one coordinate frame. *(Local inference)*
- [ProDy](../tools/molecular_modeling/conformational_dynamics/prody/README.md) — Count atoms, chains and residues from one PDB model using ProDy chain and atom filters. *(Report reader)*
- [BioEmu](../tools/molecular_modeling/conformational_dynamics/bioemu/README.md) — Read and rewrap plain protein FASTA records, reporting IDs and lengths. File handling only. No BioEmu model inference. *(Report reader)*
- [BioEmu2](../tools/molecular_modeling/conformational_dynamics/bioemu2/README.md) — Inspect an existing BioEmu2 topology.cif and samples.xtc pair. Check every frame and report coordinate bounds for the selected stride. No model execution. *(Report reader)*
- [OpenMM](../tools/molecular_modeling/molecular_dynamics/openmm/README.md) — Read PDB or mmCIF topology and one model’s coordinate bounds in OpenMM. No simulation. *(Report reader)*
- [GROMACS](../tools/molecular_modeling/molecular_dynamics/gromacs/README.md) — Read GROMACS frame counts for an existing PDB or GRO file with gmx check. *(Report reader)*
- [MDAnalysis](../tools/molecular_modeling/molecular_dynamics_analysis/mdanalysis/README.md) — Check all models of an existing PDB trajectory with MDAnalysis. Return coordinate bounds for a frame slice. *(Report reader)*
- [Uni-Dock](../tools/molecular_modeling/molecular_docking/unidock/README.md) — Run Uni-Dock GPU/CPU protein-ligand docking or single-pose scoring with automated PDB-to-PDBQT receptor preparation (Open Babel) and SMILES/SDF-to-PDBQT ligand preparation (RDKit + Meeko). *(Local inference)*
- [DynamicBind](../tools/molecular_modeling/molecular_docking/dynamicbind/README.md) — Induced-fit flexible protein-ligand docking and binding affinity prediction using DynamicBind. *(Local inference)*
- [AmberTools](../tools/molecular_modeling/ligand_parameterization_and_electrostatics/ambertools/README.md) — Parameterize a small-molecule ligand with AmberTools (antechamber AM1-BCC or Gasteiger partial charges, GAFF2/GAFF atom typing, parmchk2 missing force-field parameters, and optional tleap AMBER prmtop/inpcrd topology assembly). *(Local inference)*
- [OpenFF Toolkit](../tools/molecular_modeling/ligand_parameterization_and_electrostatics/openff/README.md) — Parameterize small-molecule ligands and cofactors with OpenFF Sage SMIRNOFF force fields, assign AM1-BCC or Gasteiger partial charges, build an OpenFF Interchange and OpenMM System, and optionally export OpenMM XML, AMBER, and GROMACS files. *(Local inference)*
- [PDB2PQR + APBS](../tools/molecular_modeling/ligand_parameterization_and_electrostatics/pdb2pqr_apbs/README.md) — Assign pH-dependent hydrogens, partial charges, and atomic radii using PDB2PQR (with PROPKA3 titration) and solve the Poisson-Boltzmann equation using APBS to obtain electrostatic potential summaries and OpenDX grids. *(Local inference)*
- [xTB](../tools/molecular_modeling/quantum_chemistry/xtb/README.md) — Run semi-empirical GFN2-xTB, GFN1-xTB, or GFN-FF geometry optimization, single-point energy, or Hessian frequency calculations with optional ALPB implicit solvation. *(Local inference)*

## 10. Known Limitations

- **Report-reader & database-lookup scope:** 17 toolkits parse, validate, or summarize archived reports/trajectories/files without running model inference, and 15 query offline curated snapshots. Each tool page and README states its exact local execution scope under **In ZymeKit:**.
- **Licensed software:** `FoldX` requires a separate academic or commercial license obtained directly from its provider.
- **GPU requirements:** Heavy structure-prediction, docking, and generative design models require CUDA GPUs; ZymeKit serializes GPU execution on physical GPU 0 to prevent VRAM contention.
- **Verification scope:** Local `verify` validates each toolkit's standalone `test_api.py` in a copy-out directory; scientific benchmarking and wet-lab validation remain the user's responsibility. See [DEVELOPMENT.md](DEVELOPMENT.md) for common fixes.

## 11. Roadmap

- Activate `boltzgen` (once external runtime/weights are installed) and complete `dynamicbind` checkpoint verification once Zenodo `workdir.zip` is downloaded manually.
- Publish tagged GitHub Releases with pinned schema manifests and optional PyPI packaging for the core CLI/client layer.

## 12. Licensing & Citation

ZymeKit wrapper code, CLI, MCP server, utilities, and documentation are open source under the **Apache-2.0 License**. Each wrapped scientific model, binary, and curated database retains its own license and citation terms, documented under **Sources & Citation** in its toolkit `README.md` and Docs page.
