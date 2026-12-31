# Pfam

![Pfam Banner](assets/banner.jpg)

**Pfam** is a curated database of protein domain families represented by multiple sequence alignments and profile hidden Markov models (HMMs), hosted as a core member resource within InterPro.

Each manually curated Pfam-A family is defined by a seed alignment and profile HMM paired with canonical accession identifiers (such as `PF00001`), family descriptions, entry types, and higher-level clan groupings that capture distant evolutionary relationships.

In enzyme discovery and engineering, Pfam metadata is used to resolve domain accessions to canonical family names, normalize domain-architecture tables across enzyme families, and validate clan-level relationships among catalytic and auxiliary modules.

**In ZymeKit:** This wrapper performs an offline lookup of Pfam-A 39.0 family metadata by `accession` from a local `pfam_a.dat` snapshot, returning the release version and matching metadata record without running HMM searches or making network requests.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-pfam}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `PFAM_DATA` to the directory containing `pfam_a.dat`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run pfam --example
python zymekit.py run pfam --file tools/functional_annotation/protein_family_classification/pfam/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/protein_family_classification/pfam
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `accession` | `string` | Yes | `—` |  |

| Output Field | Type | Description |
|---|---|---|
| `release` | `string` | Database release |
| `record` | `object | null` | Matching metadata or null |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources & Citation

**Source**:
- https://www.ebi.ac.uk/interpro/entry/pfam/
- https://doi.org/10.1093/nar/gkaa913

**Citation**:
```bibtex
@article{mistry2021pfam,
  author = {Mistry, Jaina and Chuguransky, Sara and Williams, Lowri and Qureshi, Matloob and Salazar, Gustavo A. and Sonnhammer, Erik L. L. and Tosatto, Silvio C. E. and Paladin, Lisanna and Raj, Shriya and Richardson, Lorna J. and Finn, Robert D. and Bateman, Alex},
  title = {{Pfam}: The protein families database in 2021},
  journal = {Nucleic Acids Research},
  year = {2021},
  volume = {49},
  number = {D1},
  pages = {D412--D419},
  doi = {10.1093/nar/gkaa913}
}
```
