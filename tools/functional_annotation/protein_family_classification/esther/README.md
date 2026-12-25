# ESTHER

![ESTHER Banner](assets/banner.jpg)

**ESTHER** (ESTerases and alpha/beta-Hydrolase Enzymes and Relatives) is a specialized database dedicated to the classification, structural annotation, and evolutionary analysis of the alpha/beta-hydrolase fold superfamily.

ESTHER organizes esterases, lipases, peptidases, haloperoxidases, epoxide hydrolases, and related non-catalytic proteins into homology-based families and structural blocks linking sequence alignments, 3D structures, and catalytic triad annotations.

In enzyme discovery and engineering, ESTHER supports systematic family classification of alpha/beta-hydrolases, aiding the selection of biocatalysts for ester hydrolysis, transesterification, and stereoselective synthesis.

**In ZymeKit:** This wrapper queries a local ESTHER catalog snapshot by name `prefix` and returns matching family names alongside the catalog source identifier without network requests.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-esther}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `ESTHER_DATA` to the directory containing `esther.json`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run esther --example
python zymekit.py run esther --file tools/functional_annotation/protein_family_classification/esther/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/protein_family_classification/esther
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `prefix` | `string` | Yes | `—` |  |

| Output Field | Type | Description |
|---|---|---|
| `source` | `string` | Snapshot provenance |
| `families` | `array` | Families |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources & Citation

**Source**:
- https://bioweb.supagro.inra.fr/ESTHER/

**Citation**:
```bibtex
@misc{esther,
  title = {{ESTHER}},
  howpublished = {\url{https://bioweb.supagro.inra.fr/ESTHER/}}
}
```
