# Structure Analysis

3D structure prediction, structural search, domain segmentation, pockets, interfaces, and metal-binding sites. Contains **24 tools** across **8 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Binding Interfaces](binding_interfaces/README.md) | 1 | Geometric deep-learning prediction of protein interaction interfaces. |
| [Binding Pockets & Tunnels](binding_pockets_and_tunnels/README.md) | 3 | Ligand-binding pocket detection and active-site access tunnel geometry. |
| [Domain Segmentation](domain_segmentation/README.md) | 2 | Deep-learning 3D structural domain segmentation into catalytic cores, linkers, and accessory domains. |
| [Metal-Binding Sites](metal_binding_sites/README.md) | 1 | Probe-based 3D identification of catalytic and structural metal-ion binding sites. |
| [Protein Structure Analysis](protein_structure_analysis/README.md) | 3 | Secondary structure assignment and solvent-accessible surface area computation. |
| [Structure Prediction](structure_prediction/README.md) | 7 | Single-sequence and biomolecular complex 3D structure prediction. |
| [Structure Quality Assessment](structure_quality_assessment/README.md) | 1 | Stereochemical validation, Ramachandran analysis, and all-atom clash checking. |
| [Structure Search & Alignment](structure_search_and_alignment/README.md) | 6 | Fast 3D structure search, pairwise alignment, and multiple structural alignment. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [PeSTo](binding_interfaces/pesto/README.md) | `pesto` | Local inference | Binding Interfaces | Predict protein, DNA/RNA, ion, ligand, and lipid binding interfaces from an inline PDB structure using PeSTo-i_v4_1, or compute evaluation metrics with operation='evaluate_report'. |
| [P2Rank](binding_pockets_and_tunnels/p2rank/README.md) | `p2rank` | Local inference | Binding Pockets & Tunnels | Predict ligand-binding pockets from an inline PDB or mmCIF structure using P2Rank 2.5.1, or validate an existing predictions CSV with operation='inspect_report'. |
| [fpocket](binding_pockets_and_tunnels/fpocket/README.md) | `fpocket` | Local inference | Binding Pockets & Tunnels | Detect and rank binding pockets with druggability scores, volumes, SASA, centers, and lining residues on one PDB model using fpocket. |
| [CAVER](binding_pockets_and_tunnels/caver/README.md) | `caver` | Local inference | Binding Pockets & Tunnels | Compute and rank protein tunnel profiles for one PDB frame using CAVER 3.0.3 with configurable starting point and probe geometry. |
| [Merizo](domain_segmentation/merizo/README.md) | `merizo` | Local inference | Domain Segmentation | Segment 3D protein structures into structural domains using Merizo (Invariant Point Attention) and return domain boundaries, residue ranges, per-domain lengths, and pIoU confidence. |
| [Chainsaw](domain_segmentation/chainsaw/README.md) | `chainsaw` | Local inference | Domain Segmentation | Predict protein structural domain boundaries and confidence scores from PDB or mmCIF structures using Chainsaw (fully convolutional neural network over distance and secondary-structure matrices). |
| [PRIME](metal_binding_sites/prime/README.md) | `prime` | Local inference | Metal-Binding Sites | Predict protein metal-binding sites for 14 metal ions using PRIME (probe-based deep learning representations). |
| [DSSP](protein_structure_analysis/dssp/README.md) | `dssp` | Local inference | Protein Structure Analysis | Assign secondary structure from inline PDB coordinates with mkdssp. The residue table excludes headers and chain breaks. |
| [FreeSASA](protein_structure_analysis/freesasa/README.md) | `freesasa` | Local inference | Protein Structure Analysis | Calculate solvent-accessible area and atom counts from PDB or mmCIF text with FreeSASA. The default calculation uses the first model and excludes HETATM records and hydrogens. |
| [STRIDE](protein_structure_analysis/stride/README.md) | `stride` | Local inference | Protein Structure Analysis | Assign secondary structure with STRIDE and return the report and residue records. |
| [AlphaFold 2](structure_prediction/alphafold2/README.md) | `alphafold2` | Local inference | Structure Prediction | Predict protein structures locally with ColabFold / AlphaFold 2 (colabfold_batch), or summarize saved predicted-LDDT logits. |
| [AlphaFold 3](structure_prediction/alphafold3/README.md) | `alphafold3` | Local inference | Structure Prediction | Predict biomolecular structures with AlphaFold 3 (operation='predict') or group existing atom confidence values by official category and chain (operation='confidence'). |
| [Boltz-2](structure_prediction/boltz2/README.md) | `boltz2` | Local inference | Structure Prediction | Run Boltz-2 biomolecular structure prediction or aggregate saved PDE logits. |
| [ESMFold](structure_prediction/esmfold/README.md) | `esmfold` | Local inference | Structure Prediction | Predict single-chain protein 3D structure from an amino-acid sequence using ESMFold v1 (Meta AI / Hugging Face), or summarize B-factor pLDDT values from an existing PDB file with operation='summarize_confidence'. |
| [ESMFold2](structure_prediction/esmfold2/README.md) | `esmfold2` | Local inference | Structure Prediction | Reduce saved ESMFold2 confidence logits by atom and token with the installed SDK. |
| [RoseTTAFold3](structure_prediction/rosettafold3/README.md) | `rosettafold3` | Local inference | Structure Prediction | Verify RF3 assets by default or predict the fixed 5VHT dimer in single or batch mode on CPU or CUDA. |
| [OpenDDE](structure_prediction/opendde/README.md) | `opendde` | Local inference | Structure Prediction | Predict all-atom biomolecular structures with OpenDDE v1.2.0 (Apache-2.0, opendde_v1). |
| [MolProbity](structure_quality_assessment/molprobity/README.md) | `molprobity` | Local inference | Structure Quality Assessment | MolProbity geometry only, no overall score. |
| [Foldseek](structure_search_and_alignment/foldseek/README.md) | `foldseek` | Local inference | Structure Search & Alignment | Search protein structures via Foldseek Web API (default), download hit PDB/mmCIF files in parallel from RCSB/AlphaFold DB, or run local pairwise Foldseek easy-search. |
| [DALI](structure_search_and_alignment/dali/README.md) | `dali` | Local inference | Structure Search & Alignment | Compare a single chain from each of two PDB inputs. |
| [TM-align](structure_search_and_alignment/tm_align/README.md) | `tm_align` | Local inference | Structure Search & Alignment | Compare the first protein segment of two PDB or mmCIF records with TM-align. Return ordered length-normalized TM-scores, aligned length and RMSD. |
| [US-align](structure_search_and_alignment/usalign/README.md) | `usalign` | Local inference | Structure Search & Alignment | Compare one selected chain from each of two supplied PDB or mmCIF records with US-align. Return TM-scores, model lengths, fitted RMSD and identity. |
| [TM-Vec](structure_search_and_alignment/tmvec/README.md) | `tmvec` | Local inference | Structure Search & Alignment | Compute TM-Vec cosine similarity and distance between two existing records. No database search. |
| [FoldMason](structure_search_and_alignment/foldmason/README.md) | `foldmason` | Local inference | Structure Search & Alignment | Align two inline PDB or mmCIF structures and return amino acid FASTA. |
