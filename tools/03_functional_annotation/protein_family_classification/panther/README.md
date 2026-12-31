# PANTHER

![PANTHER Banner](assets/banner.jpg)

**PANTHER** (Protein ANalysis THrough Evolutionary Relationships) is a protein classification system that combines phylogenetic gene trees with curated functional annotations for high-throughput genome and protein analysis.

PANTHER organizes homologous proteins into evolutionary families and subfamilies and propagates Gene Ontology (GO) terms across phylogenetic tree nodes through the Phylogenetic Annotation and INference Tool (PAINT) curation framework.

In enzyme discovery and engineering, PANTHER family trees and PAINT ancestral annotations help trace functional divergence across paralogs and transfer curated GO annotations to uncharacterized homologs.

**In ZymeKit:** This wrapper performs an offline lookup of PANTHER 17.0 PAINT tree-node annotations restricted to three bundled local families (`PTHR11589`, `PTHR11707`, and `PTHR23076`), returning the release version, root node, and node records.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-panther}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `PANTHER_DATA` to the directory containing `PTHR11589.json`, `PTHR11707.json`, `PTHR23076.json`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run panther --example
python zymekit.py run panther --file tools/functional_annotation/protein_family_classification/panther/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/protein_family_classification/panther
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `family` | `string` | Yes | `—` |  |

| Output Field | Type | Description |
|---|---|---|
| `release` | `string` | Database release |
| `family` | `string` | Family |
| `nodes` | `integer` | Nodes |
| `root` | `array` | Root |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources & Citation

**Source**:
- https://www.pantherdb.org/

**Citation**:
```bibtex
@misc{panther,
  title = {{PANTHER}},
  howpublished = {\url{https://www.pantherdb.org/}}
}
```
