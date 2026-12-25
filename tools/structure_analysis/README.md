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

| Tool | Key | Subcategory | Description |
|---|---|---|---|
| [PeSTo](binding_interfaces/pesto/README.md) | `pesto` | Binding Interfaces | PeSTo (Protein Structure Transformer) is a parameter-free, geometry-first deep-learning method for predicting protein binding interfaces directly from 3D atomic... |
| [P2Rank](binding_pockets_and_tunnels/p2rank/README.md) | `p2rank` | Binding Pockets & Tunnels | Predict ligand-binding pockets on protein surfaces using a random-forest classifier over local chemical/geometric features. |
| [fpocket](binding_pockets_and_tunnels/fpocket/README.md) | `fpocket` | Binding Pockets & Tunnels | fpocket is a fast, geometry-based cavity-detection package for identifying and summarizing potential ligand-binding pockets across protein 3D structures. |
| [CAVER](binding_pockets_and_tunnels/caver/README.md) | `caver` | Binding Pockets & Tunnels | CAVER is a widely used geometric analysis tool for detecting and characterizing internal tunnels and channels that connect buried enzyme active sites to the bulk solvent. |
| [PRIME](metal_binding_sites/prime/README.md) | `prime` | Metal-Binding Sites | PRIME is a probe-based deep-learning predictor for identifying protein metal-binding sites across 14 biologically and catalytically important metal ions (CA, CD,... |
| [DSSP](protein_structure_analysis/dssp/README.md) | `dssp` | Protein Structure Analysis | Assign residue-level secondary structure from backbone geometry and hydrogen-bonding patterns using mkdssp. |
| [FreeSASA](protein_structure_analysis/freesasa/README.md) | `freesasa` | Protein Structure Analysis | FreeSASA is a fast, open-source C library and CLI for calculating the solvent-accessible surface area (SASA) of proteins and other biomolecules from 3D atomic coordinates. |
| [STRIDE](protein_structure_analysis/stride/README.md) | `stride` | Protein Structure Analysis | Assign secondary structure to protein coordinates using hydrogen-bond energy and backbone torsion-angle propensities. |
| [AlphaFold 2](structure_prediction/alphafold2/README.md) | `alphafold2` | Structure Prediction | Predicts monomeric and multimeric protein 3D structures locally via ColabFold (colabfoldbatch) or reduces saved predicted-LDDT (pLDDT) logits. |
| [AlphaFold 3](structure_prediction/alphafold3/README.md) | `alphafold3` | Structure Prediction | Predicts all-atom biomolecular complex structures (proteins, nucleic acids, ligands, ions) with AlphaFold 3 or summarizes per-atom pLDDT confidence categories. |
| [Boltz-2](structure_prediction/boltz2/README.md) | `boltz2` | Structure Prediction | Runs open-source Boltz-2 biomolecular structure prediction (proteins, nucleic acids, ligands) or aggregates saved Predicted Distance Error (PDE) logits. |
| [ESMFold](structure_prediction/esmfold/README.md) | `esmfold` | Structure Prediction | ESMFold v1 is an ultra-fast, single-sequence protein structure predictor that generates 3D atomic coordinates directly from a primary amino-acid sequence without... |
| [ESMFold2](structure_prediction/esmfold2/README.md) | `esmfold2` | Structure Prediction | Reduces saved ESMFold2 50-bin atom-level pLDDT confidence logits to atom- and token-level means using the ESM SDK. |
| [RoseTTAFold3](structure_prediction/rosettafold3/README.md) | `rosettafold3` | Structure Prediction | RoseTTAFold3 (RF3, from RosettaCommons Foundry) is an open-source all-atom biomolecular structure prediction model built on AtomWorks tokenization and diffusion-based coordinate generation. |
| [OpenDDE](structure_prediction/opendde/README.md) | `opendde` | Structure Prediction | Predicts all-atom biomolecular structures with OpenDDE v1.2.0 (Apache-2.0, openddev1) or inspects the local model manifest. |
| [MolProbity](structure_quality_assessment/molprobity/README.md) | `molprobity` | Structure Quality Assessment | Validate protein stereochemistry including Ramachandran geometry, rotamers, and steric clashes. |
| [Foldseek](structure_search_and_alignment/foldseek/README.md) | `foldseek` | Structure Search & Alignment | Perform ultra-fast protein structure search and pairwise alignment using the 3Di structural alphabet. |
| [DALI](structure_search_and_alignment/dali/README.md) | `dali` | Structure Search & Alignment | Compare protein 3D structures via distance-matrix alignment using DaliLite v5. |
| [TM-align](structure_search_and_alignment/tm_align/README.md) | `tm_align` | Structure Search & Alignment | Align two protein structures and compute the length-independent TM-score and RMSD. |
| [US-align](structure_search_and_alignment/usalign/README.md) | `usalign` | Structure Search & Alignment | Perform universal structure alignment of proteins, complexes, and nucleic acids with TM-score scoring. |
| [TM-Vec](structure_search_and_alignment/tmvec/README.md) | `tmvec` | Structure Search & Alignment | Predict pairwise TM-scores directly from protein sequences using protein language model embeddings. |
| [FoldMason](structure_search_and_alignment/foldmason/README.md) | `foldmason` | Structure Search & Alignment | Compute multiple protein structure alignments (MSTA) using 3Di structural alphabets and progressive alignment. |
