# Tool Catalog

The [catalog](catalog.csv) organizes **126 enzyme discovery and engineering tools** into **7 scientific modules** (113/126 verified on the reference deployment; see [`docs/capabilities.csv`](../docs/capabilities.csv) and [`docs/PRODUCT.md`](../docs/PRODUCT.md)).

Capabilities: **Local inference**: 90 · **Report reader**: 17 · **Database lookup**: 14 · **License required**: 2 · **Standalone only**: 2 · **Catalog entry**: 1.

Shared file/sequence I/O helpers live in [`utils.py`](../utils.py) (`utils_helpers/`), tabular analytics live in [`data_utils/`](../data_utils/), and plotting/structure viewers live in [`visualization/`](../visualization/).

| Module | Tools | Focus |
|---|---:|---|
| [Sequence Analysis](sequence_analysis/README.md) | 12 | Search, alignment, clustering, and protein language models |
| [Evolutionary Analysis](evolutionary_analysis/README.md) | 9 | Conservation, phylogenetics, orthology, and sequence similarity networks |
| [Functional Annotation](functional_annotation/README.md) | 35 | EC/GO prediction, catalytic sites, protein families, and reaction informatics |
| [Structure Analysis](structure_analysis/README.md) | 22 | 3D structure prediction, structural search, pockets, interfaces, and metal-binding sites |
| [Enzyme Properties](enzyme_properties/README.md) | 23 | Kinetics, substrate specificity, optimal pH, thermostability, solubility, and localization |
| [Protein Engineering](protein_engineering/README.md) | 15 | Inverse folding, mutation stability effects, and de novo protein design |
| [Molecular Modeling](molecular_modeling/README.md) | 10 | Conformational dynamics, molecular docking, MD simulation, and interaction profiling |

## Using a Tool

```bash
python zymekit.py list --all
python zymekit.py verify <tool_key>
python zymekit.py info <tool_key>
python zymekit.py run <tool_key> --example --device auto --batch-size auto
```
