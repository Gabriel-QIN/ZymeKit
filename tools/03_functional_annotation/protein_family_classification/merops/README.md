# MEROPS

![MEROPS Banner](assets/banner.jpg)

**MEROPS** is an integrated, manually curated information resource for peptidases (proteases, proteinases, and proteolytic enzymes), their substrates, and their protein inhibitors, hosted by EMBL-EBI.

MEROPS organizes proteolytic enzymes into a structure- and homology-based hierarchy spanning protein-species (orthologous sequences centered on a biochemically characterized holotype), families (defined by sequence similarity within the catalytic peptidase unit), and clans (evolutionarily related families sharing a common tertiary fold), alongside catalytic types and active-site metadata.

In enzyme discovery and engineering, MEROPS provides standardized peptidase family nomenclature for classifying proteolytic candidates, comparing catalytic mechanisms across protease classes, and cross-referencing protease families with sequence and structural databases.

**In ZymeKit:** This wrapper performs an offline lookup of MEROPS family and subfamily reference examples by `family` code against a local snapshot, returning the source label and matching record without network requests.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-merops}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `MEROPS_DATA` to the directory containing `merops.json`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run merops --example
python zymekit.py run merops --file tools/functional_annotation/protein_family_classification/merops/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/protein_family_classification/merops
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `family` | `string` | Yes | `—` |  |

| Output Field | Type | Description |
|---|---|---|
| `source` | `string` | Snapshot provenance |
| `record` | `object | null` | Matching metadata or null |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources & Citation

**Source**:
- https://www.ebi.ac.uk/merops/

**Citation**:
```bibtex
@misc{merops,
  title = {{MEROPS}},
  howpublished = {\url{https://www.ebi.ac.uk/merops/}}
}
```
