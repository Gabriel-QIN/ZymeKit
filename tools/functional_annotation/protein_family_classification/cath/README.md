# CATH

![CATH Banner](assets/banner.jpg)

**CATH** is a hierarchical protein domain structure classification database that organizes experimentally determined and predicted 3D protein domains by fold architecture and evolutionary relationships.

CATH classifies structural domains across four primary levels—Class (C), Architecture (A), Topology (T), and Homologous Superfamily (H)—and further subdivides homologous superfamilies into Functional Families (FunFams) to capture shared functional specificity.

In enzyme discovery and engineering, CATH domain classifications help map catalytic folds across PDB structures, identify distant structural homologs with low sequence identity, and organize enzyme scaffolds by superfamily.

**In ZymeKit:** This wrapper performs an offline lookup of local CATH 4.3.0 domain class assignments by `pdb_id`, returning the release version and matching domain records without network requests.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-cath}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `CATH_DATA` to the directory containing `cath-domain-list.txt`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run cath --example
python zymekit.py run cath --file tools/functional_annotation/protein_family_classification/cath/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/protein_family_classification/cath
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_id` | `string` | Yes | `—` |  |

| Output Field | Type | Description |
|---|---|---|
| `release` | `string` | Database release |
| `domains` | `array` | Domain classifications |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources & Citation

**Source**:
- https://www.cathdb.info/

**Citation**:
```bibtex
@misc{cath,
  title = {{CATH}},
  howpublished = {\url{https://www.cathdb.info/}}
}
```
