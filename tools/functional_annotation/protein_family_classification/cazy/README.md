# CAZy

CAZy family cross-references in the local dbCAN subset. Original repository: <https://www.cazy.org/>.

## What It Does

The Carbohydrate-Active enZymes (CAZy) database classifies structurally and mechanistically related enzymes that build, modify, or break down complex carbohydrates, including glycoside hydrolases (GH), glycosyltransferases (GT), and polysaccharide lyases (PL). Family assignments are a standard foundation for biomass conversion, glycobiology, and metagenomic enzyme discovery.

This toolkit retrieves local CAZy family-to-substrate cross-references from the bundled dbCAN `fam-substrate-mapping.tsv` snapshot without network access.

**Scientific use cases:**

Look up reported substrate annotations associated with a CAZy family identifier when triaging carbohydrate-active enzyme hits, interpreting dbCAN outputs, or assembling family reference tables.

- **Inputs:** `family`.

- **Outputs:** `source`, `family`, `records`.

## How It Works

The adapter filters the local `fam-substrate-mapping.tsv` table by the requested CAZy family code and returns all matching cross-reference rows. Because results reflect a curated local dbCAN subset rather than the live CAZy website, coverage depends on the snapshot version.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-cazy}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `CAZY_DATA` to the directory containing `fam-substrate-mapping.tsv`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("cazy", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run cazy --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/protein_family_classification/cazy
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `family` | `string` | Yes | `—` |  |

| Output Field | Type | Description |
|---|---|---|
| `source` | `string` | Snapshot provenance |
| `family` | `string` | Family |
| `records` | `array` | Records |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.cazy.org/
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://www.cazy.org/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{cazy,
  title = {CAZy},
  howpublished = {\url{https://www.cazy.org/}}
}
```
