# KEGG Reaction

![kegg_reaction Banner](assets/banner.jpg)

**KEGG REACTION** is a core database within the Kyoto Encyclopedia of Genes and Genomes (KEGG) that catalogs biochemical reactions occurring in metabolic and signaling pathways. Each reaction entry links substrates and products (KEGG COMPOUND) with corresponding enzymes (EC numbers), ortholog groups (KEGG ORTHOLOGY), and reaction class patterns (RCLASS) for pathway reconstruction and functional annotation.

## Installation & Model Weights

Supply the authorized snapshot described below. On Linux x86-64, run `./install.sh --check` with Python 3.10 or later. To create a dedicated Conda environment, set `HTTPS_PROXY` for the initial download and run the commands below.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-kegg_reaction}"
python test_api.py
```

`TOOL_PREFIX` selects the interpreter in both modes and takes precedence over `PYTHON_BIN`. With neither variable set, `--check` uses the active Python. Checks and reuse of existing prefixes run offline without installing packages.

### Model Weights & Assets

Python standard library. Set `KEGG_REACTION_DATA` to the directory containing `kegg-reaction-list.tsv`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("kegg_reaction", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run kegg_reaction --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/catalytic_mechanism/kegg_reaction
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `accession` | `string` | Yes | `—` | Uppercase R and five digits. |
| `include_description` | `boolean` | No | `False` | Preserve the complete text field including synonyms and equation. |

| Output Field | Type | Description |
|---|---|---|
| `record` | `object | null` | Matching metadata or null |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Use the bare uppercase ID in requests. Supply `R00001` for a stored `rn:R00001`. Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources & Citation

**Source**:
- https://www.genome.jp/kegg/reaction/

**Citation**:
```bibtex
@misc{kegg_reaction,
  title = {KEGG Reaction},
  howpublished = {\url{https://www.genome.jp/kegg/reaction/}}
}
```
