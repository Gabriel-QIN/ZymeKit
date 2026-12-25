# KEGG Reaction

![KEGG Reaction Banner](assets/banner.jpg)

**KEGG Reaction** is a core database within the Kyoto Encyclopedia of Genes and Genomes (KEGG) cataloging biochemical reactions that occur across metabolic and signaling pathways.

Each KEGG Reaction entry (identified by an uppercase `R` followed by five digits, such as `R00001`) connects KEGG Compound substrates and products with Enzyme Commission (EC) numbers, KEGG Orthology groups, and reaction class patterns (RCLASS).

In enzyme discovery and engineering, KEGG Reaction entries link pathway steps to standardized reaction names, synonyms, and equations for metabolic reconstruction and functional cross-referencing.

**In ZymeKit:** This wrapper performs an offline lookup of one KEGG reaction `accession` (such as `R00001`) in a local reaction list export, returning its title and optionally preserving the complete description field (`include_description`) including synonyms and equation.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run kegg_reaction --example
python zymekit.py run kegg_reaction --file tools/functional_annotation/catalytic_mechanism/kegg_reaction/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/catalytic_mechanism/kegg_reaction
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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
  title = {{KEGG Reaction}},
  howpublished = {\url{https://www.genome.jp/kegg/reaction/}}
}
```
