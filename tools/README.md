# Tool Catalog

The [catalog](catalog.csv) organizes **126 enzyme discovery and engineering tools** into **7 scientific modules**. Shared file/sequence I/O helpers live in [`utils.py`](../utils.py) (`utils_helpers/`), tabular analytics live in [`data_utils/`](../data_utils/), and plotting/structure viewers live in [`visualization/`](../visualization/).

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

Open any module and subcategory below to compare methods and inspect each tool's standalone `README.md`, `install.sh`, `api.py`, `schema.json`, and `example.ipynb`.

```bash
python zymekit.py list --all
python zymekit.py info <tool_key>
python zymekit.py run <tool_key> --example --device auto --batch-size auto
```
