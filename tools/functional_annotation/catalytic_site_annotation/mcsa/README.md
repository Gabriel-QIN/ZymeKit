# M-CSA

M-CSA ID to EC number via the EnzyMM cross-reference only. Upstream repository: <https://www.ebi.ac.uk/thornton-srv/m-csa/>.

## What It Does

M-CSA ID to EC number via the EnzyMM cross-reference only.

**Scientific use cases:**

Use this operation for catalytic site annotation when you need source, ec.

- **Inputs:** `mcsa_id`.

- **Outputs:** `source`, `ec`.

## How It Works

The local snapshot supplies MCSA_EC_mapping.json. Matches depend on the release and coverage of these files.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-mcsa}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `MCSA_DATA` to the directory containing `MCSA_EC_mapping.json`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("mcsa", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run mcsa --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/catalytic_site_annotation/mcsa
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `mcsa_id` | `string` | Yes | `—` |  |

| Output Field | Type | Description |
|---|---|---|
| `source` | `string` | Snapshot provenance |
| `ec` | `string | null` | Ec |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.ebi.ac.uk/thornton-srv/m-csa/
```

### License

```yaml
data: unverified
redistribution: Review upstream terms before distributing.
reference: https://www.ebi.ac.uk/thornton-srv/m-csa/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{mcsa,
  title = {M-CSA},
  howpublished = {\url{https://www.ebi.ac.uk/thornton-srv/m-csa/}}
}
```
