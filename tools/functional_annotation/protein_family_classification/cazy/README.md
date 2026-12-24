# CAZy

![cazy Banner](assets/banner.jpg)

**CAZy** (Carbohydrate-Active enZYmes Database) is an expert-curated resource that classifies enzymes involved in the synthesis, modification, and breakdown of complex carbohydrates and glycoconjugates. Based on amino acid sequence similarity and structural folds, it groups catalytic modules into Glycoside Hydrolases (GH), GlycosylTransferases (GT), Polysaccharide Lyases (PL), Carbohydrate Esterases (CE), Auxiliary Activities (AA), and associated Carbohydrate-Binding Modules (CBMs).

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

## Sources & Citation

**Source**:
- https://www.cazy.org/

**Citation**:
```bibtex
@misc{cazy,
  title = {CAZy},
  howpublished = {\url{https://www.cazy.org/}}
}
```
