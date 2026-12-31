# SCOPe

![SCOPe Banner](assets/banner.jpg)

**SCOPe** (Structural Classification of Proteins—extended) is a curated and semi-automated database describing the structural and evolutionary relationships among experimentally determined protein domains.

Extending the classic SCOP hierarchy—Class, Fold, Superfamily, and Family—SCOPe combines automated structural classification methods with manual curation to maintain consistent domain assignments across expanding Protein Data Bank releases.

In enzyme discovery and engineering, SCOPe domain assignments support fold-level comparison of catalytic cores, superfamily grouping of structurally related enzymes, and benchmarking of structure-based annotation pipelines.

**In ZymeKit:** This wrapper performs an offline lookup of local SCOPe 2.08 domain assignments by `pdb_id`, returning the release version and matching domain records without network requests.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-scope}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `SCOPE_DATA` to the directory containing `dir.cla.scope.2.08-stable.txt`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run scope --example
python zymekit.py run scope --file tools/functional_annotation/protein_family_classification/scope/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/protein_family_classification/scope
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
- https://scop.berkeley.edu/

**Citation**:
```bibtex
@misc{scope,
  title = {{SCOPe}},
  howpublished = {\url{https://scop.berkeley.edu/}}
}
```
