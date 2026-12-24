# ZymeKit

![ZymeKit Banner](docs/assets/banner.jpg)

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)
![Tools](https://img.shields.io/badge/Tools-165-046e7a.svg)
![MCP Ready](https://img.shields.io/badge/MCP-stdio%20server-046e7a.svg)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-ZymeKit-181717.svg?logo=github)](https://github.com/Gabriel-QIN/ZymeKit)

> [!NOTE]
> **To add a tool, please fork [ZymeKit](https://github.com/Gabriel-QIN/ZymeKit) and open a pull request!** We welcome contributions of every size. See [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) for layout, testing, and PR conventions.

`enzyme-tools` is a modular open-source toolkit that gives enzyme discovery, functional annotation, structure prediction, property prediction, protein engineering, and molecular modeling tools a **single unified interface**. Every tool runs in its own isolated environment so conflicting dependencies coexist cleanly.

Use it in four ways:
- **Python API** (`zyme_tools`) — call tools directly from scripts and workflows.
- **Command Line** (`python zyme_tools.py run <tool_key> ...`) — adaptive `--device auto` and `--batch-size auto` support with dynamic schema flags.
- **Jupyter Notebooks** (`example.ipynb`) — every toolkit ships a runnable walkthrough with environment setup, real single/batch outputs, and publication-ready PyMOL structure figures.
- **MCP Server** (`server.py`) — expose the catalog to Claude, Cursor, Antigravity, or any Model Context Protocol client.

> [!NOTE]
> Looking for contributor conventions, acceptance logs, or migration notes? See [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md).

## Setup

### Step 1: Create the service environment

```bash
conda env create -f environment.yml
conda activate enzyme-tools-api
python zyme_tools.py list --all
```

### Step 2: Configure tool environments and weights

Each toolkit owns its own `install.sh` and `README.md` with exact environment and weight download instructions. Register local interpreters and asset directories in `local.json` (gitignored):

```json
{
  "pca": {
    "python": "/path/to/conda/envs/enzyme-pca/bin/python"
  },
  "esmfold2": {
    "python": "/path/to/conda/envs/esmfold2/bin/python"
  }
}
```

### Step 3: Run tools via Python, CLI, or MCP

**Python**

```python
from zyme_tools import run

result = run("pca", data=[[0, 1], [1, 2], [3, 4]], n_components=1)
print(result)
```

**CLI**

```bash
python zyme_tools.py list --all
python zyme_tools.py info esmfold2
python zyme_tools.py run esmfold2 --example --device auto --batch-size auto
```

**MCP (stdio)**

Add the following entry to your MCP client configuration:

```json
{
  "mcpServers": {
    "enzyme-tools": {
      "command": "/path/to/conda/envs/enzyme-tools-api/bin/python",
      "args": ["/path/to/enzyme-tools/server.py"]
    }
  }
}
```

## Available Tools

<pre>
<a href="tools/sequence_analysis/">sequence_analysis/</a>                        # Search, alignment, clustering, and protein language models
├── <a href="tools/sequence_analysis/protein_representation/">protein_representation/</a>
│   ├── <a href="tools/sequence_analysis/protein_representation/esm2/">esm2/</a>                             # ESM-2 embeddings, similarity, and mutation scoring
│   ├── <a href="tools/sequence_analysis/protein_representation/esm3/">esm3/</a>                             # ESM3 multimodal representation and generation
│   ├── <a href="tools/sequence_analysis/protein_representation/protrek/">protrek/</a>                          # Trimodal sequence–structure–text retrieval embeddings
│   ├── <a href="tools/sequence_analysis/protein_representation/prott5/">prott5/</a>                           # ProtT5-XL-UniRef50 protein embeddings
│   └── <a href="tools/sequence_analysis/protein_representation/saprot/">saprot/</a>                           # Structure-aware protein language model (3Di + AA)
├── <a href="tools/sequence_analysis/sequence_alignment/">sequence_alignment/</a>
│   ├── <a href="tools/sequence_analysis/sequence_alignment/biotite_pairwise/">biotite_pairwise/</a>                 # Pairwise sequence alignment with Biotite
│   ├── <a href="tools/sequence_analysis/sequence_alignment/clustalo/">clustalo/</a>                         # Clustal Omega multiple sequence alignment
│   ├── <a href="tools/sequence_analysis/sequence_alignment/mafft/">mafft/</a>                            # MAFFT multiple sequence alignment
│   └── <a href="tools/sequence_analysis/sequence_alignment/muscle/">muscle/</a>                           # MUSCLE multiple sequence alignment
├── <a href="tools/sequence_analysis/sequence_clustering/">sequence_clustering/</a>
│   └── <a href="tools/sequence_analysis/sequence_clustering/cdhit/">cdhit/</a>                            # CD-HIT sequence redundancy clustering
└── <a href="tools/sequence_analysis/sequence_search/">sequence_search/</a>
    ├── <a href="tools/sequence_analysis/sequence_search/blastp/">blastp/</a>                           # NCBI BLAST+ protein homology search
    ├── <a href="tools/sequence_analysis/sequence_search/hmmsearch/">hmmsearch/</a>                        # HMMER profile HMM sequence search
    └── <a href="tools/sequence_analysis/sequence_search/mmseqs/">mmseqs/</a>                           # Fast MMseqs2 homology search and clustering

<a href="tools/evolutionary_analysis/">evolutionary_analysis/</a>                    # Conservation, phylogenetics, orthology, and SSNs
├── <a href="tools/evolutionary_analysis/evolutionary_conservation/">evolutionary_conservation/</a>
│   ├── <a href="tools/evolutionary_analysis/evolutionary_conservation/consurf/">consurf/</a>                          # Evolutionary conservation mapping on structures
│   └── <a href="tools/evolutionary_analysis/evolutionary_conservation/rate4site/">rate4site/</a>                        # Site-specific evolutionary rate estimation
├── <a href="tools/evolutionary_analysis/orthology_and_genomic_context/">orthology_and_genomic_context/</a>
│   ├── <a href="tools/evolutionary_analysis/orthology_and_genomic_context/efi_gnt/">efi_gnt/</a>                          # Genome neighborhood analysis
│   ├── <a href="tools/evolutionary_analysis/orthology_and_genomic_context/eggnog_mapper/">eggnog_mapper/</a>                    # eggNOG-mapper orthology annotation
│   └── <a href="tools/evolutionary_analysis/orthology_and_genomic_context/orthofinder/">orthofinder/</a>                      # Phylogenetic orthology inference
├── <a href="tools/evolutionary_analysis/phylogenetic_inference/">phylogenetic_inference/</a>
│   ├── <a href="tools/evolutionary_analysis/phylogenetic_inference/fasttree/">fasttree/</a>                         # Fast approximate maximum-likelihood trees
│   └── <a href="tools/evolutionary_analysis/phylogenetic_inference/iqtree/">iqtree/</a>                           # Maximum-likelihood phylogenetic inference
└── <a href="tools/evolutionary_analysis/sequence_similarity_networks/">sequence_similarity_networks/</a>
    ├── <a href="tools/evolutionary_analysis/sequence_similarity_networks/efi_est/">efi_est/</a>                          # Sequence similarity network construction
    └── <a href="tools/evolutionary_analysis/sequence_similarity_networks/mcl/">mcl/</a>                              # Markov clustering of similarity graphs

<a href="tools/functional_annotation/">functional_annotation/</a>                    # EC prediction, catalytic sites, families, and reactions
├── <a href="tools/functional_annotation/catalytic_mechanism/">catalytic_mechanism/</a>
│   ├── <a href="tools/functional_annotation/catalytic_mechanism/brenda/">brenda/</a>                           # BRENDA enzyme kinetics and mechanism lookup
│   ├── <a href="tools/functional_annotation/catalytic_mechanism/kegg_reaction/">kegg_reaction/</a>                    # KEGG reaction lookup
│   ├── <a href="tools/functional_annotation/catalytic_mechanism/rhea/">rhea/</a>                             # Rhea curated biochemical reaction lookup
│   └── <a href="tools/functional_annotation/catalytic_mechanism/sabio_rk/">sabio_rk/</a>                         # SABIO-RK reaction kinetics lookup
├── <a href="tools/functional_annotation/catalytic_site_annotation/">catalytic_site_annotation/</a>
│   ├── <a href="tools/functional_annotation/catalytic_site_annotation/enzymm/">enzymm/</a>                           # Enzymatic motif matching
│   └── <a href="tools/functional_annotation/catalytic_site_annotation/mcsa/">mcsa/</a>                             # Mechanism and Catalytic Site Atlas lookup
├── <a href="tools/functional_annotation/cofactor_prediction_and_annotation/">cofactor_prediction_and_annotation/</a>
│   ├── <a href="tools/functional_annotation/cofactor_prediction_and_annotation/discode/">discode/</a>                          # Cofactor-binding annotation
│   └── <a href="tools/functional_annotation/cofactor_prediction_and_annotation/uniprot_function_search/">uniprot_function_search/</a>          # Local UniProt/Swiss-Prot functional search
├── <a href="tools/functional_annotation/function_and_ec_prediction/">function_and_ec_prediction/</a>
│   ├── <a href="tools/functional_annotation/function_and_ec_prediction/clean/">clean/</a>                            # Contrastive learning EC number prediction
│   ├── <a href="tools/functional_annotation/function_and_ec_prediction/deepfri/">deepfri/</a>                          # Structure-aware GO/EC prediction
│   ├── <a href="tools/functional_annotation/function_and_ec_prediction/dpfunc/">dpfunc/</a>                           # Domain-guided protein function prediction
│   ├── <a href="tools/functional_annotation/function_and_ec_prediction/graphec/">graphec/</a>                          # Graph neural network EC prediction
│   ├── <a href="tools/functional_annotation/function_and_ec_prediction/hit_ec/">hit_ec/</a>                           # Hierarchical EC annotation
│   └── <a href="tools/functional_annotation/function_and_ec_prediction/proteinfer/">proteinfer/</a>                       # Deep CNN sequence function inference
├── <a href="tools/functional_annotation/protein_family_classification/">protein_family_classification/</a>
│   ├── <a href="tools/functional_annotation/protein_family_classification/cath/">cath/</a>                             # CATH structural family lookup
│   ├── <a href="tools/functional_annotation/protein_family_classification/cazy/">cazy/</a>                             # CAZy carbohydrate-active enzyme families
│   ├── <a href="tools/functional_annotation/protein_family_classification/dbcan/">dbcan/</a>                            # dbCAN CAZyme annotation
│   ├── <a href="tools/functional_annotation/protein_family_classification/esther/">esther/</a>                           # ESTHER alpha/beta-hydrolase families
│   ├── <a href="tools/functional_annotation/protein_family_classification/interproscan/">interproscan/</a>                     # InterProScan domain and family scan
│   ├── <a href="tools/functional_annotation/protein_family_classification/merops/">merops/</a>                           # MEROPS peptidase families
│   ├── <a href="tools/functional_annotation/protein_family_classification/panther/">panther/</a>                          # PANTHER evolutionary family lookup
│   ├── <a href="tools/functional_annotation/protein_family_classification/pfam/">pfam/</a>                             # Pfam protein family HMM lookup
│   └── <a href="tools/functional_annotation/protein_family_classification/scope/">scope/</a>                            # SCOPe structural classification lookup
└── <a href="tools/functional_annotation/reaction_informatics/">reaction_informatics/</a>
    ├── <a href="tools/functional_annotation/reaction_informatics/clipzyme/">clipzyme/</a>                         # Reaction–enzyme representation screening
    ├── <a href="tools/functional_annotation/reaction_informatics/drfp/">drfp/</a>                             # Differential reaction fingerprints
    ├── <a href="tools/functional_annotation/reaction_informatics/enzymecage/">enzymecage/</a>                       # Enzyme–reaction retrieval scoring
    ├── <a href="tools/functional_annotation/reaction_informatics/rdkit/">rdkit/</a>                            # Cheminformatics descriptors and SMILES tools
    ├── <a href="tools/functional_annotation/reaction_informatics/reaction2ec/">reaction2ec/</a>                      # Map chemical reactions to EC numbers
    ├── <a href="tools/functional_annotation/reaction_informatics/reaction2enzyme/">reaction2enzyme/</a>                  # Map reactions to candidate enzymes
    ├── <a href="tools/functional_annotation/reaction_informatics/rxnfp/">rxnfp/</a>                            # Transformer reaction fingerprints
    ├── <a href="tools/functional_annotation/reaction_informatics/rxnmapper/">rxnmapper/</a>                        # Unsupervised atom mapping
    └── <a href="tools/functional_annotation/reaction_informatics/selenzymerf/">selenzymerf/</a>                      # Enzyme selection for metabolic reactions

<a href="tools/structure_analysis/">structure_analysis/</a>                       # 3D folding, alignment, pockets, interfaces, and QC
├── <a href="tools/structure_analysis/binding_interfaces/">binding_interfaces/</a>
│   └── <a href="tools/structure_analysis/binding_interfaces/pesto/">pesto/</a>                            # Protein interaction interface prediction
├── <a href="tools/structure_analysis/binding_pockets_and_tunnels/">binding_pockets_and_tunnels/</a>
│   ├── <a href="tools/structure_analysis/binding_pockets_and_tunnels/caver/">caver/</a>                            # Access tunnel detection and geometry
│   ├── <a href="tools/structure_analysis/binding_pockets_and_tunnels/fpocket/">fpocket/</a>                          # Voronoi cavity and pocket detection
│   └── <a href="tools/structure_analysis/binding_pockets_and_tunnels/p2rank/">p2rank/</a>                           # ML ligand-binding site prediction
├── <a href="tools/structure_analysis/metal_binding_sites/">metal_binding_sites/</a>
│   ├── <a href="tools/structure_analysis/metal_binding_sites/checkmymetal/">checkmymetal/</a>                     # Metal coordination geometry validation
│   └── <a href="tools/structure_analysis/metal_binding_sites/mib2/">mib2/</a>                             # Metal ion-binding site prediction
├── <a href="tools/structure_analysis/protein_structure_analysis/">protein_structure_analysis/</a>
│   ├── <a href="tools/structure_analysis/protein_structure_analysis/bio_pdb/">bio_pdb/</a>                          # Biopython PDB/mmCIF structure utilities
│   ├── <a href="tools/structure_analysis/protein_structure_analysis/biotite/">biotite/</a>                          # Biotite structural analysis
│   ├── <a href="tools/structure_analysis/protein_structure_analysis/dssp/">dssp/</a>                             # Secondary structure assignment
│   ├── <a href="tools/structure_analysis/protein_structure_analysis/freesasa/">freesasa/</a>                         # Solvent-accessible surface area
│   ├── <a href="tools/structure_analysis/protein_structure_analysis/gemmi/">gemmi/</a>                            # Fast mmCIF/PDB parsing and geometry
│   └── <a href="tools/structure_analysis/protein_structure_analysis/stride/">stride/</a>                           # Knowledge-based secondary structure assignment
├── <a href="tools/structure_analysis/structure_prediction/">structure_prediction/</a>
│   ├── <a href="tools/structure_analysis/structure_prediction/alphafold2/">alphafold2/</a>                       # ColabFold / AlphaFold 2 structure prediction
│   ├── <a href="tools/structure_analysis/structure_prediction/alphafold3/">alphafold3/</a>                       # AlphaFold 3 biomolecular complex prediction
│   ├── <a href="tools/structure_analysis/structure_prediction/boltz2/">boltz2/</a>                           # Boltz-2 structure and affinity prediction
│   ├── <a href="tools/structure_analysis/structure_prediction/esmfold/">esmfold/</a>                          # ESMFold v1 single-sequence folding
│   ├── <a href="tools/structure_analysis/structure_prediction/esmfold2/">esmfold2/</a>                         # ESMFold2 all-atom folding with ESMC-6B
│   ├── <a href="tools/structure_analysis/structure_prediction/opendde/">opendde/</a>                          # OpenDDE structure prediction
│   └── <a href="tools/structure_analysis/structure_prediction/rosettafold3/">rosettafold3/</a>                     # RoseTTAFold3 complex folding
├── <a href="tools/structure_analysis/structure_quality_assessment/">structure_quality_assessment/</a>
│   └── <a href="tools/structure_analysis/structure_quality_assessment/molprobity/">molprobity/</a>                       # Stereochemical and clash validation
└── <a href="tools/structure_analysis/structure_search_and_alignment/">structure_search_and_alignment/</a>
    ├── <a href="tools/structure_analysis/structure_search_and_alignment/dali/">dali/</a>                             # DALI structural alignment
    ├── <a href="tools/structure_analysis/structure_search_and_alignment/foldmason/">foldmason/</a>                        # Multiple structural alignment
    ├── <a href="tools/structure_analysis/structure_search_and_alignment/foldseek/">foldseek/</a>                         # Fast 3Di structural database search
    ├── <a href="tools/structure_analysis/structure_search_and_alignment/tm_align/">tm_align/</a>                         # TM-align pairwise structural comparison
    ├── <a href="tools/structure_analysis/structure_search_and_alignment/tmvec/">tmvec/</a>                            # Deep TM-score embedding search
    └── <a href="tools/structure_analysis/structure_search_and_alignment/usalign/">usalign/</a>                          # Universal monomer/complex structure alignment

<a href="tools/enzyme_properties/">enzyme_properties/</a>                        # Kinetics, pH, temperature, solubility, and localization
├── <a href="tools/enzyme_properties/enzyme_kinetics/">enzyme_kinetics/</a>
│   ├── <a href="tools/enzyme_properties/enzyme_kinetics/catapro/">catapro/</a>                          # kcat, Km, and catalytic efficiency prediction
│   ├── <a href="tools/enzyme_properties/enzyme_kinetics/catpred/">catpred/</a>                          # Enzyme kinetics with uncertainty estimation
│   ├── <a href="tools/enzyme_properties/enzyme_kinetics/turnup/">turnup/</a>                           # kcat prediction from sequence and reaction
│   └── <a href="tools/enzyme_properties/enzyme_kinetics/unikp/">unikp/</a>                            # Unified kcat, Km, and kcat/Km prediction
├── <a href="tools/enzyme_properties/localization_and_topology/">localization_and_topology/</a>
│   ├── <a href="tools/enzyme_properties/localization_and_topology/deepsig/">deepsig/</a>                          # Signal peptide and cleavage site prediction
│   ├── <a href="tools/enzyme_properties/localization_and_topology/deeptmhmm/">deeptmhmm/</a>                        # Transmembrane topology prediction
│   └── <a href="tools/enzyme_properties/localization_and_topology/signalp/">signalp/</a>                          # Signal peptide prediction (license required)
├── <a href="tools/enzyme_properties/optimal_ph/">optimal_ph/</a>
│   ├── <a href="tools/enzyme_properties/optimal_ph/ephod/">ephod/</a>                            # Enzyme optimal pH prediction
│   ├── <a href="tools/enzyme_properties/optimal_ph/graph_ec_ph/">graph_ec_ph/</a>                      # GraphEC-pH optimal pH prediction
│   ├── <a href="tools/enzyme_properties/optimal_ph/ophpred/">ophpred/</a>                          # OptimalPh regression ensemble
│   └── <a href="tools/enzyme_properties/optimal_ph/ophreda/">ophreda/</a>                          # Retrieval-augmented optimal pH prediction
├── <a href="tools/enzyme_properties/protease_cleavage_prediction/">protease_cleavage_prediction/</a>
│   └── <a href="tools/enzyme_properties/protease_cleavage_prediction/prosperousplus/">prosperousplus/</a>                   # Protease cleavage site prediction
├── <a href="tools/enzyme_properties/protein_disorder_prediction/">protein_disorder_prediction/</a>
├── <a href="tools/enzyme_properties/solubility_and_aggregation/">solubility_and_aggregation/</a>
│   ├── <a href="tools/enzyme_properties/solubility_and_aggregation/aggrescan3d/">aggrescan3d/</a>                      # Structure-based aggregation prediction
│   ├── <a href="tools/enzyme_properties/solubility_and_aggregation/netsolp/">netsolp/</a>                          # Solubility and usability prediction
│   ├── <a href="tools/enzyme_properties/solubility_and_aggregation/plm_sol/">plm_sol/</a>                          # PLM-based protein solubility prediction
│   ├── <a href="tools/enzyme_properties/solubility_and_aggregation/protsolm/">protsolm/</a>                         # Multimodal solubility prediction
├── <a href="tools/enzyme_properties/substrate_specificity/">substrate_specificity/</a>
│   ├── <a href="tools/enzyme_properties/substrate_specificity/esp/">esp/</a>                              # Enzyme–substrate pair prediction
│   ├── <a href="tools/enzyme_properties/substrate_specificity/ezspecificity/">ezspecificity/</a>                    # Structure-aware substrate specificity
│   ├── <a href="tools/enzyme_properties/substrate_specificity/fusionesp/">fusionesp/</a>                        # Multimodal enzyme–substrate prediction
│   └── <a href="tools/enzyme_properties/substrate_specificity/prosmith/">prosmith/</a>                         # Protein–small-molecule interaction scoring
└── <a href="tools/enzyme_properties/thermostability_and_optimal_temperature/">thermostability_and_optimal_temperature/</a>
    ├── <a href="tools/enzyme_properties/thermostability_and_optimal_temperature/seq2topt/">seq2topt/</a>                         # Optimal temperature prediction
    └── <a href="tools/enzyme_properties/thermostability_and_optimal_temperature/temstapro/">temstapro/</a>                        # Thermostability class prediction

<a href="tools/protein_engineering/">protein_engineering/</a>                      # Inverse folding, mutation effects, and design
├── <a href="tools/protein_engineering/inverse_folding/">inverse_folding/</a>
│   ├── <a href="tools/protein_engineering/inverse_folding/esm_if1/">esm_if1/</a>                          # ESM-IF1 inverse folding and scoring
│   ├── <a href="tools/protein_engineering/inverse_folding/ligandmpnn/">ligandmpnn/</a>                       # Atomic-context design around ligands/metals
│   ├── <a href="tools/protein_engineering/inverse_folding/pifold/">pifold/</a>                           # Fast graph-based inverse folding
│   ├── <a href="tools/protein_engineering/inverse_folding/proteinmpnn/">proteinmpnn/</a>                      # Backbone-conditioned sequence design
│   ├── <a href="tools/protein_engineering/inverse_folding/proton_pottsmpnn/">proton_pottsmpnn/</a>                 # Potts energy inverse folding
│   ├── <a href="tools/protein_engineering/inverse_folding/solublempnn/">solublempnn/</a>                      # Solubility-bias ProteinMPNN design
│   └── <a href="tools/protein_engineering/inverse_folding/unzipro/">unzipro/</a>                          # Enzyme sequence design
├── <a href="tools/protein_engineering/mutation_effects/">mutation_effects/</a>
│   ├── <a href="tools/protein_engineering/mutation_effects/esm1v/">esm1v/</a>                            # Zero-shot variant effect scoring
│   ├── <a href="tools/protein_engineering/mutation_effects/foldx/">foldx/</a>                            # Empirical ddG stability prediction
│   ├── <a href="tools/protein_engineering/mutation_effects/saprotdg/">saprotdg/</a>                         # Structure-aware ddG prediction
│   └── <a href="tools/protein_engineering/mutation_effects/thermompnn/">thermompnn/</a>                       # Neural ddG thermostability prediction
└── <a href="tools/protein_engineering/protein_design/">protein_design/</a>
    ├── <a href="tools/protein_engineering/protein_design/bindcraft2/">bindcraft2/</a>                       # De novo binder design pipeline
    ├── <a href="tools/protein_engineering/protein_design/boltzgen/">boltzgen/</a>                         # Generative biomolecular design
    ├── <a href="tools/protein_engineering/protein_design/rfd4_proteina/">rfd4_proteina/</a>                    # RFdiffusion / Proteina design metadata
    └── <a href="tools/protein_engineering/protein_design/rfdiffusion/">rfdiffusion/</a>                      # Diffusion-based backbone generation

<a href="tools/molecular_modeling/">molecular_modeling/</a>                       # Dynamics, docking, MD, and non-covalent interactions
├── <a href="tools/molecular_modeling/conformational_dynamics/">conformational_dynamics/</a>
│   ├── <a href="tools/molecular_modeling/conformational_dynamics/bioemu/">bioemu/</a>                           # Equilibrium conformational ensemble sampling
│   ├── <a href="tools/molecular_modeling/conformational_dynamics/bioemu2/">bioemu2/</a>                          # Next-gen conformational ensemble generation
│   ├── <a href="tools/molecular_modeling/conformational_dynamics/dynamut2/">dynamut2/</a>                         # Dynamics-based mutation stability effects
│   ├── <a href="tools/molecular_modeling/conformational_dynamics/idpfold2/">idpfold2/</a>                         # Flow-matching MoE conformational ensemble sampling
│   └── <a href="tools/molecular_modeling/conformational_dynamics/prody/">prody/</a>                            # Elastic network and normal mode analysis
├── <a href="tools/molecular_modeling/molecular_docking/">molecular_docking/</a>
│   ├── <a href="tools/molecular_modeling/molecular_docking/autodock_vina/">autodock_vina/</a>                    # Classical protein–ligand docking
│   └── <a href="tools/molecular_modeling/molecular_docking/gnina/">gnina/</a>                            # CNN-scored molecular docking
├── <a href="tools/molecular_modeling/molecular_dynamics/">molecular_dynamics/</a>
│   ├── <a href="tools/molecular_modeling/molecular_dynamics/gromacs/">gromacs/</a>                          # GROMACS molecular dynamics
│   └── <a href="tools/molecular_modeling/molecular_dynamics/openmm/">openmm/</a>                           # OpenMM GPU molecular dynamics
├── <a href="tools/molecular_modeling/molecular_dynamics_analysis/">molecular_dynamics_analysis/</a>
│   └── <a href="tools/molecular_modeling/molecular_dynamics_analysis/mdanalysis/">mdanalysis/</a>                       # Trajectory geometry and analysis
└── <a href="tools/molecular_modeling/molecular_interactions/">molecular_interactions/</a>
    ├── <a href="tools/molecular_modeling/molecular_interactions/plip/">plip/</a>                             # Protein–ligand interaction profiling
    └── <a href="tools/molecular_modeling/molecular_interactions/prolif/">prolif/</a>                           # Interaction fingerprints for complexes/MD

<a href="tools/data_analysis/">data_analysis/</a>                            # Embeddings, clustering, ranking, and visualization
├── <a href="tools/data_analysis/embedding_analysis/">embedding_analysis/</a>
│   ├── <a href="tools/data_analysis/embedding_analysis/faiss/">faiss/</a>                            # Vector similarity indexing and search
│   ├── <a href="tools/data_analysis/embedding_analysis/hdbscan/">hdbscan/</a>                          # Density-based clustering
│   ├── <a href="tools/data_analysis/embedding_analysis/hierarchical_clustering/">hierarchical_clustering/</a>          # Agglomerative clustering
│   ├── <a href="tools/data_analysis/embedding_analysis/kmeans/">kmeans/</a>                           # K-means clustering
│   ├── <a href="tools/data_analysis/embedding_analysis/pca/">pca/</a>                              # Principal component analysis
│   ├── <a href="tools/data_analysis/embedding_analysis/tsne/">tsne/</a>                             # t-SNE embedding visualization
│   └── <a href="tools/data_analysis/embedding_analysis/umap/">umap/</a>                             # UMAP manifold projection
├── <a href="tools/data_analysis/msa_viewer/">msa_viewer/</a>
│   ├── <a href="tools/data_analysis/msa_viewer/dash_bio_alignmentchart/">dash_bio_alignmentchart/</a>          # Interactive MSA widget config
│   └── <a href="tools/data_analysis/msa_viewer/pymsaviz/">pymsaviz/</a>                         # Publication MSA plotting
├── <a href="tools/data_analysis/ranking_and_selection/">ranking_and_selection/</a>
│   ├── <a href="tools/data_analysis/ranking_and_selection/maximal_marginal_relevance/">maximal_marginal_relevance/</a>       # Diversity-aware candidate reranking
│   ├── <a href="tools/data_analysis/ranking_and_selection/nsga_ii/">nsga_ii/</a>                          # Multi-objective evolutionary selection
│   ├── <a href="tools/data_analysis/ranking_and_selection/pareto_ranking/">pareto_ranking/</a>                   # Non-dominated Pareto frontier ranking
│   ├── <a href="tools/data_analysis/ranking_and_selection/reciprocal_rank_fusion/">reciprocal_rank_fusion/</a>           # Rank-list fusion across scorers
│   ├── <a href="tools/data_analysis/ranking_and_selection/topsis/">topsis/</a>                           # Distance-to-ideal multi-criteria ranking
│   └── <a href="tools/data_analysis/ranking_and_selection/weighted_sum/">weighted_sum/</a>                     # Weighted linear score aggregation
└── <a href="tools/data_analysis/scientific_visualization/">scientific_visualization/</a>
    ├── <a href="tools/data_analysis/scientific_visualization/logomaker/">logomaker/</a>                        # Sequence logo visualization
    ├── <a href="tools/data_analysis/scientific_visualization/molstar/">molstar/</a>                          # Interactive 3D web viewer config
    └── <a href="tools/data_analysis/scientific_visualization/pymol/">pymol/</a>                            # Scripted 3D rendering with PyMOL
</pre>

## Notebooks & Structure Visualization

Every toolkit includes an `example.ipynb` designed to be read and run top-to-bottom:

1. **Environment Setup** — check or install the isolated toolkit environment.
2. **Overview & Principle** — what the tool does, how it works, key equations, and upstream links/figures.
3. **Config Docs** — dynamically displays available parameters and defaults from `schema.json`.
4. **Single & Batch Examples** — real executed inputs and outputs saved directly in the notebook.
5. **Structure Visualization** — for protein-structure tools, renders publication-ready figures with [`scripts/pymol_render.py`](scripts/pymol_render.py) (white background, soft low-saturation palette, cartoon backbone + key residue/ligand sticks + polar contacts, **no surface**).

## Development and Contributing

Contributions are welcome! To add a new toolkit, fix a bug, or improve documentation:

1. Fork [Gabriel-QIN/ZymeKit](https://github.com/Gabriel-QIN/ZymeKit) and create a feature branch.
2. Follow the repository layout, isolated environment setup, and PR checklist in [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md).
3. Verify your changes with `./install.sh --check`, `python test_api.py`, and a runnable `example.ipynb` before opening a pull request.

## Citation & License

**ZymeKit** is released under the [Apache License 2.0](LICENSE). Each wrapped upstream model, binary, and database retains its original license and citation requirements, recorded at the bottom of its toolkit `README.md` under **Sources, License, and Citation**. Please cite the underlying tools you use in your research.
