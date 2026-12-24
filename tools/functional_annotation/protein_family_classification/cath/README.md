# CATH

Read local CATH 4.3.0 domain classes. Original repository: <https://www.cathdb.info/>.

## What It Does

CATH is a widely used hierarchical classification of protein domain structures organized by Class, Architecture, Topology, and Homologous superfamily. Structural domain assignments help researchers detect remote evolutionary relationships and characterize multi-domain enzymes even when sequence similarity has diverged.

This toolkit queries the local CATH 4.3.0 `cath-domain-list.txt` snapshot by PDB ID and returns the associated domain class records offline.

**Scientific use cases:**

Inspect the structural fold hierarchy and domain boundaries assigned to solved enzyme structures during fold-family grouping, active-site comparison, or benchmark stratification.

- **Inputs:** `pdb_id`.

- **Outputs:** `release`, `domains`.

## How It Works

The adapter reads the pinned CATH 4.3.0 `cath-domain-list.txt` file and extracts all domain entries matching the requested PDB identifier, returning them alongside the release label. Coverage is limited to structures included in CATH 4.3.0; newer PDB depositions are not present in this local snapshot.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("cath", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run cath --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/protein_family_classification/cath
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
- https://www.cathdb.info/
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://www.cathdb.info/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{cath,
  title = {CATH},
  howpublished = {\url{https://www.cathdb.info/}}
}
```
