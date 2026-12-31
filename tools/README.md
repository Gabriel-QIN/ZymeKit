# Tool Catalog

The [catalog](catalog.csv) organizes enzyme discovery, modeling, engineering, DBTL, and metagenomic mining tools into numbered scientific modules.

Shared file/sequence I/O and wet-lab cloning/primer/library helpers live in [`utils.py`](../utils.py) (`utils_helpers/`), tabular analytics live in [`data_utils/`](../data_utils/), and plotting/structure viewers live in [`visualization/`](../visualization/).

| Module | Directory | Focus |
|---|---|---|
| Sequence Analysis | [`01_sequence_analysis/`](01_sequence_analysis/README.md) | Search, alignment, clustering, metagenomic gene prediction, and protein language models |
| Evolutionary Analysis | [`02_evolutionary_analysis/`](02_evolutionary_analysis/README.md) | Conservation, phylogenetics, ancestral reconstruction, orthology, and sequence similarity networks |
| Functional Annotation | [`03_functional_annotation/`](03_functional_annotation/README.md) | EC/GO prediction, catalytic sites, protein and BGC families, and reaction informatics |
| Structure Analysis | [`04_structure_analysis/`](04_structure_analysis/README.md) | 3D structure prediction, structural search, domain segmentation, pockets, interfaces, and metal-binding sites |
| Enzyme Properties | [`05_enzyme_properties/`](05_enzyme_properties/README.md) | Kinetics, substrate specificity, optimal pH and electrostatics, thermostability, solubility, PTM risk, and localization |
| Protein Engineering | [`06_protein_engineering/`](06_protein_engineering/README.md) | Inverse folding, mutation stability effects, disulfide engineering, and de novo protein design |
| Molecular Modeling | [`07_molecular_modeling/`](07_molecular_modeling/README.md) | Molecular docking, ligand parameterization, electrostatics, quantum chemistry, conformational dynamics, and MD analysis |
| Wet-Lab DBTL | [`08_wetlab_dbtl/`](08_wetlab_dbtl/) | Assay standardization, zero-shot calibration, and Bayesian active learning |
| Metagenomic Dark Matter | [`09_metagenomic_dark_matter/`](09_metagenomic_dark_matter/) | ORF completeness, linear clustering, 3Di remote search, domain splitting, operon context, and novelty auditing |
| Expression & Cloning | [`10_expression_cloning/`](10_expression_cloning/) | Codon optimization and expression-ready DNA design |

## Using a Tool

```bash
zymekit list --all
zymekit verify <tool_key>
zymekit info <tool_key>
zymekit run <tool_key> --example --device auto --batch-size auto
```
