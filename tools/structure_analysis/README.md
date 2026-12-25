# Structure Analysis

3D structure prediction, structural search, pockets, interfaces, and metal-binding sites. Contains **22 tools** across **7 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Binding Interfaces](binding_interfaces/README.md) | 1 | Geometric deep-learning prediction of protein interaction interfaces. |
| [Binding Pockets & Tunnels](binding_pockets_and_tunnels/README.md) | 3 | Ligand-binding pocket detection and active-site access tunnel geometry. |
| [Metal-Binding Sites](metal_binding_sites/README.md) | 1 | Probe-based 3D identification of catalytic and structural metal-ion binding sites. |
| [Protein Structure Analysis](protein_structure_analysis/README.md) | 3 | Secondary structure assignment and solvent-accessible surface area computation. |
| [Structure Prediction](structure_prediction/README.md) | 7 | Single-sequence and biomolecular complex 3D structure prediction. |
| [Structure Quality Assessment](structure_quality_assessment/README.md) | 1 | Stereochemical validation, Ramachandran analysis, and all-atom clash checking. |
| [Structure Search & Alignment](structure_search_and_alignment/README.md) | 6 | Fast 3D structure search, pairwise alignment, and multiple structural alignment. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [PeSTo](binding_interfaces/pesto/README.md) | `pesto` | Local inference | Binding Interfaces | PeSTo predicts protein, nucleic acid, ion, ligand, and lipid binding interfaces directly from 3D PDB coordinates using an SE(3)-equivariant Transformer. |
| [P2Rank](binding_pockets_and_tunnels/p2rank/README.md) | `p2rank` | Local inference | Binding Pockets & Tunnels | P2Rank predicts ranked ligand-binding pockets on PDB or mmCIF protein surfaces using a random-forest classifier and validates existing prediction CSV reports. |
| [fpocket](binding_pockets_and_tunnels/fpocket/README.md) | `fpocket` | Local inference | Binding Pockets & Tunnels | fpocket detects and ranks geometric binding pockets on a PDB model via Voronoi alpha-spheres, reporting druggability, volume, SASA, and lining residues. |
| [CAVER](binding_pockets_and_tunnels/caver/README.md) | `caver` | Local inference | Binding Pockets & Tunnels | CAVER computes and ranks internal protein access tunnels from a PDB frame via 3D Voronoi pathfinding with configurable origin and probe geometry. |
| [PRIME](metal_binding_sites/prime/README.md) | `prime` | Local inference | Metal-Binding Sites | PRIME predicts 3D protein metal-binding site coordinates across 14 metal ions from PDB or mmCIF structures using probe-based ResNet-152 classifiers. |
| [DSSP](protein_structure_analysis/dssp/README.md) | `dssp` | Local inference | Protein Structure Analysis | DSSP assigns 8-state residue secondary structure from inline PDB coordinates via mkdssp, returning the native report, residue records, and state counts. |
| [FreeSASA](protein_structure_analysis/freesasa/README.md) | `freesasa` | Local inference | Protein Structure Analysis | FreeSASA computes solvent-accessible surface area and atom counts from PDB or mmCIF structures using Lee-Richards or Shrake-Rupley algorithms. |
| [STRIDE](protein_structure_analysis/stride/README.md) | `stride` | Local inference | Protein Structure Analysis | STRIDE assigns protein secondary structure from inline PDB coordinates using hydrogen-bond energy and backbone torsion propensities, returning ASG records. |
| [AlphaFold 2](structure_prediction/alphafold2/README.md) | `alphafold2` | Local inference | Structure Prediction | AlphaFold 2 predicts 3D monomeric and multimeric protein structures locally via ColabFold and reduces saved 50-bin pLDDT logits into confidence statistics. |
| [AlphaFold 3](structure_prediction/alphafold3/README.md) | `alphafold3` | Local inference | Structure Prediction | AlphaFold 3 predicts all-atom 3D structures of protein, nucleic acid, ligand, and ion complexes and summarizes per-atom pLDDT confidence by band and chain. |
| [Boltz-2](structure_prediction/boltz2/README.md) | `boltz2` | Local inference | Structure Prediction | Boltz-2 performs open-source all-atom co-folding of proteins, nucleic acids, and ligands and aggregates saved 64-bin PDE logits into distance-error metrics. |
| [ESMFold](structure_prediction/esmfold/README.md) | `esmfold` | Local inference | Structure Prediction | ESMFold predicts single-chain protein 3D structures from sequence without MSAs and summarizes per-residue or per-atom B-factor pLDDT scores from PDB files. |
| [ESMFold2](structure_prediction/esmfold2/README.md) | `esmfold2` | Local inference | Structure Prediction | ESMFold2 reduces saved 50-bin atom-level pLDDT logits into masked atom and token confidence means, with local sequence folding available in Python. |
| [RoseTTAFold3](structure_prediction/rosettafold3/README.md) | `rosettafold3` | Local inference | Structure Prediction | RoseTTAFold3 is an all-atom biomolecular structure predictor, wrapped here to verify local RF3 assets and run the fixed 5VHT dimer benchmark on CPU or CUDA. |
| [OpenDDE](structure_prediction/opendde/README.md) | `opendde` | Local inference | Structure Prediction | OpenDDE predicts Apache-2.0 licensed all-atom biomolecular structures from sequence using Pairformer diffusion and inspects local checkpoint manifests. |
| [MolProbity](structure_quality_assessment/molprobity/README.md) | `molprobity` | Local inference | Structure Quality Assessment | MolProbity validates protein backbone and peptide stereochemistry on inline PDB structures via ramalyze, cbetadev, and omegalyze geometry summaries. |
| [Foldseek](structure_search_and_alignment/foldseek/README.md) | `foldseek` | Local inference | Structure Search & Alignment | Foldseek performs ultra-fast 3Di protein structure searches via the Foldseek Web API, fetches RCSB/AFDB hit structures, and runs local pairwise alignments. |
| [DALI](structure_search_and_alignment/dali/README.md) | `dali` | Local inference | Structure Search & Alignment | DALI compares pairs of single-chain PDB protein structures via DaliLite v5 distance-matrix alignment to report Z-score, RMSD, aligned length, and identity. |
| [TM-align](structure_search_and_alignment/tm_align/README.md) | `tm_align` | Local inference | Structure Search & Alignment | TM-align performs sequence-independent pairwise protein structure alignment on PDB or mmCIF inputs to report length-normalized TM-scores and RMSD. |
| [US-align](structure_search_and_alignment/usalign/README.md) | `usalign` | Local inference | Structure Search & Alignment | US-align aligns selected protein or nucleic acid chains from two PDB or mmCIF structures to report length-normalized TM-scores, RMSD, and sequence identity. |
| [TM-Vec](structure_search_and_alignment/tmvec/README.md) | `tmvec` | Local inference | Structure Search & Alignment | TM-Vec predicts pairwise structural similarity directly from two amino acid sequences using ProtT5-based embeddings and reports cosine similarity and distance. |
| [FoldMason](structure_search_and_alignment/foldmason/README.md) | `foldmason` | Local inference | Structure Search & Alignment | FoldMason aligns two inline PDB or mmCIF protein structures via 3Di structural alphabet progressive alignment and returns the aligned amino acid FASTA. |
