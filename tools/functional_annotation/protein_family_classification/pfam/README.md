# Pfam

![Pfam Banner](assets/banner.jpg)

Read Pfam-A 39.0 family metadata by accession. Original repository: <https://www.ebi.ac.uk/interpro/entry/pfam/>.

## What It Does

Pfam-A is the primary manually curated collection of protein domain families built from profile hidden Markov models (HMMs), widely used to delineate domain architectures and annotate uncharacterized sequences. Pfam metadata provides canonical family identifiers, descriptions, and clan relationships used throughout protein bioinformatics.

This toolkit retrieves Pfam-A 39.0 family metadata by accession from the local `pfam_a.dat` snapshot without executing HMM searches or making network requests.

**Scientific use cases:**

Resolve Pfam accession numbers (such as `PF00001`) to their canonical names and descriptive metadata when labeling domain hits, normalizing annotation tables, or validating family cross-references.

- **Inputs:** `accession`.

- **Outputs:** `release`, `record`.

## How It Works

The adapter searches the local Pfam-A 39.0 `pfam_a.dat` file for the requested accession and returns the corresponding metadata record alongside the release version. Availability and descriptive fields reflect the pinned Pfam-A 39.0 release.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("pfam", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run pfam --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/protein_family_classification/pfam
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.ebi.ac.uk/interpro/entry/pfam/
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://www.ebi.ac.uk/interpro/entry/pfam/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{pfam,
  title = {Pfam},
  howpublished = {\url{https://www.ebi.ac.uk/interpro/entry/pfam/}}
}
```
