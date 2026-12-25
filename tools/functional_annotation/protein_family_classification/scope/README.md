# SCOPe

![SCOPe Banner](assets/banner.jpg)

**SCOPe** (Structural Classification of Proteins — extended) is a curated and semi-automated database that provides a detailed description of the structural and evolutionary relationships among known protein domains. Extending the classic SCOP hierarchy—Class, Fold, Superfamily, and Family—SCOPe combines rigorous automated classification algorithms with manual curation to maintain high accuracy as structural databases expand.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("scope", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run scope --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/protein_family_classification/scope
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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
  title = {SCOPe},
  howpublished = {\url{https://scop.berkeley.edu/}}
}
```
