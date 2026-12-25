# M-CSA

![M-CSA Banner](assets/banner.jpg)

**M-CSA** (Mechanism and Catalytic Site Atlas) is a manually curated database detailing catalytic residues, cofactors, and step-by-step chemical reaction mechanisms of enzymes.

Integrating structural data from the Protein Data Bank with literature-verified mechanistic pathways, M-CSA links each curated mechanism entry (`M-CSA ID`) to catalytic residue roles, active-site 3D templates, and Enzyme Commission (EC) classifications.

In enzyme discovery and engineering, M-CSA serves as a gold-standard mechanistic reference for validating active-site annotations, benchmarking catalytic-residue predictors, and linking 3D motif matches to enzyme function.

**In ZymeKit:** This wrapper performs an offline lookup mapping one `mcsa_id` to its associated EC number(s) using only the local EnzyMM M-CSA/EC cross-reference table (`MCSA_EC_mapping.json`), without retrieving full mechanistic pathways or making network requests.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run mcsa --example
python zymekit.py run mcsa --file tools/functional_annotation/catalytic_site_annotation/mcsa/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/catalytic_site_annotation/mcsa
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://www.ebi.ac.uk/thornton-srv/m-csa/
- https://doi.org/10.1093/nar/gkx1012

**Citation**:
```bibtex
@article{ribeiro2018mcsa,
  title = {Mechanism and Catalytic Site Atlas ({M-CSA}): a database of enzyme reaction mechanisms and active sites},
  author = {Ribeiro, Ant{\'o}nio J. M. and others},
  journal = {Nucleic Acids Research},
  volume = {46},
  pages = {D618--D623},
  year = {2017},
  doi = {10.1093/nar/gkx1012}
}
```
