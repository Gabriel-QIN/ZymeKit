# Tool Catalog

The [catalog](catalog.csv) organizes **147 enzyme discovery and engineering tools** into **7 scientific modules** (145/147 verified on the reference deployment; see [`docs/capabilities.csv`](../docs/capabilities.csv) and [`docs/PRODUCT.md`](../docs/PRODUCT.md)).

Capabilities: **Local inference**: 113 · **Report reader**: 17 · **Database lookup**: 15 · **License required**: 1 · **Catalog entry**: 1.

Shared file/sequence I/O and wet-lab cloning/primer/library helpers live in [`utils.py`](../utils.py) (`utils_helpers/`), tabular analytics live in [`data_utils/`](../data_utils/), and plotting/structure viewers live in [`visualization/`](../visualization/).

| Module | Tools | Focus |
|---|---:|---|
| [Sequence Analysis](sequence_analysis/README.md) | 15 | Search, alignment, clustering, metagenomic gene prediction, and protein language models |
| [Evolutionary Analysis](evolutionary_analysis/README.md) | 11 | Conservation, phylogenetics, ancestral reconstruction, orthology, and sequence similarity networks |
| [Functional Annotation](functional_annotation/README.md) | 37 | EC/GO prediction, catalytic sites, protein and BGC families, and reaction informatics |
| [Structure Analysis](structure_analysis/README.md) | 24 | 3D structure prediction, structural search, domain segmentation, pockets, interfaces, and metal-binding sites |
| [Enzyme Properties](enzyme_properties/README.md) | 25 | Kinetics, substrate specificity, optimal pH and electrostatics, thermostability, solubility, PTM risk, and localization |
| [Protein Engineering](protein_engineering/README.md) | 19 | Inverse folding, mutation stability effects, disulfide engineering, and de novo protein design |
| [Molecular Modeling](molecular_modeling/README.md) | 16 | Molecular docking, ligand parameterization, electrostatics, quantum chemistry, conformational dynamics, and MD analysis |

## Using a Tool

```bash
python zymekit.py list --all
python zymekit.py verify <tool_key>
python zymekit.py info <tool_key>
python zymekit.py run <tool_key> --example --device auto --batch-size auto
```
