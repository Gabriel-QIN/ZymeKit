# SCOPe

Read SCOPe domain assignments by PDB ID. Upstream repository: <https://scop.berkeley.edu/>.

## What It Does

Read SCOPe domain assignments by PDB ID.

**Scientific use cases:**

Use this operation for protein family classification when you need release, domains.

- **Inputs:** `pdb_id`.

- **Outputs:** `release`, `domains`.

## How It Works

The local snapshot supplies dir.cla.scope.2.08-stable.txt. Matches depend on the release and coverage of these files.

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

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("scope", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run scope --input examples/request.json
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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://scop.berkeley.edu/
```

### License

```yaml
data: unverified
redistribution: Review upstream terms before distributing.
reference: https://scop.berkeley.edu/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{scope,
  title = {SCOPe},
  howpublished = {\url{https://scop.berkeley.edu/}}
}
```
