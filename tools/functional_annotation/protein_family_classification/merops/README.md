# MEROPS

![MEROPS Banner](assets/banner.jpg)

**MEROPS** is an integrated, manually curated information resource for peptidases (also termed proteases, proteinases, and proteolytic enzymes), their substrates, and the proteins that inhibit them, hosted by EMBL-EBI.

MEROPS organizes proteolytic enzymes using a hierarchical, structure-based classification across three main levels: **protein-species** (orthologous sequences centered on a biochemically characterized holotype), **families** (statistically significant sequence similarity within the catalytic peptidase unit), and **clans** (evolutionarily related families sharing a common tertiary fold).

Spanning animals, plants, fungi, bacteria, archaea, and viruses, MEROPS catalogs catalytic types, active-site residues, substrates, cleavage sites, and inhibitors, with cross-references to major resources such as PANTHER.

MEROPS family and subfamily examples. Original repository: <https://www.ebi.ac.uk/merops/>.

## What It Does

MEROPS is a curated reference database for peptidases (proteases) and their protein inhibitors, organizing enzymes hierarchically into clans, families, and subfamilies based on catalytic mechanism and evolutionary relatedness. It is a standard resource for protease discovery, substrate profiling, and comparative genomics.

This toolkit looks up a MEROPS family identifier in the local `merops.json` snapshot and returns its archived family and subfamily example record offline.

**Scientific use cases:**

Confirm a protease family code and inspect representative subfamily metadata when annotating proteolytic enzymes, validating classification labels, or building curated family dictionaries.

- **Inputs:** `family`.

- **Outputs:** `source`, `record`.

## How It Works

The adapter performs a direct key lookup against the bundled `merops.json` snapshot and returns the matching family record verbatim. Matches depend strictly on the coverage and release version of the local file.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-merops}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `MEROPS_DATA` to the directory containing `merops.json`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("merops", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run merops --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/protein_family_classification/merops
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
| `record` | `object | null` | Matching metadata or null |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.ebi.ac.uk/merops/
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://www.ebi.ac.uk/merops/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{merops,
  title = {MEROPS},
  howpublished = {\url{https://www.ebi.ac.uk/merops/}}
}
```
