# M-CSA

M-CSA ID to EC number via the EnzyMM cross-reference only. Original repository: <https://www.ebi.ac.uk/thornton-srv/m-csa/>.

## What It Does

The Mechanism and Catalytic Site Atlas (M-CSA) curates literature-backed enzyme catalytic mechanisms, active-site residues, and reaction steps anchored to representative protein structures. Cross-referencing M-CSA entry identifiers to Enzyme Commission (EC) numbers bridges detailed structural mechanism annotations with broader biochemical classification workflows.

This toolkit resolves an M-CSA identifier to its associated EC number(s) using the local `MCSA_EC_mapping.json` snapshot bundled from EnzyMM, operating fully offline.

**Scientific use cases:**

Map M-CSA catalytic motif hits back to standard EC classes during active-site annotation, benchmark auditing, or structural mechanism curation without querying external web services.

- **Inputs:** `mcsa_id`.

- **Outputs:** `source`, `ec`.

## How It Works

The adapter loads the local `MCSA_EC_mapping.json` dictionary and performs a direct lookup for the requested M-CSA identifier, returning the mapped EC entry verbatim. Coverage and formatting reflect the exact release of the bundled EnzyMM cross-reference file rather than the live M-CSA database.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("mcsa", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run mcsa --input examples/request.json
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
redistribution: Review original terms before distributing.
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
