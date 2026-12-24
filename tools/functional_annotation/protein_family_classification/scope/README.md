# SCOPe

Read SCOPe domain assignments by PDB ID. Original repository: <https://scop.berkeley.edu/>.

## What It Does

SCOPe (Structural Classification of Proteins — extended) organizes protein domains into a hierarchy of class, fold, superfamily, and family based on structural similarity and evolutionary origin. Consistent domain classifications help researchers group remote homologs and construct non-redundant structural benchmarks.

This toolkit queries the local SCOPe `dir.cla.scope.2.08-stable.txt` classification file by PDB ID and returns the matching domain assignments offline.

**Scientific use cases:**

Check the SCOPe fold, superfamily, and family assignments of solved protein structures when preparing structural datasets, comparing enzyme architectures, or verifying domain definitions against PDB entries.

- **Inputs:** `pdb_id`.

- **Outputs:** `release`, `domains`.

## How It Works

The adapter filters the pinned `dir.cla.scope.2.08-stable.txt` table for entries associated with the requested PDB identifier and returns all matching domain records with the release identifier. Structures released after SCOPe 2.08-stable are not included in this local snapshot.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://scop.berkeley.edu/
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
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
