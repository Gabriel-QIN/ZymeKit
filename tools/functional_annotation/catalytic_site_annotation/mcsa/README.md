# M-CSA

![M-CSA Banner](assets/banner.jpg)

**M-CSA** (Mechanism and Catalytic Site Atlas) is a manually curated database detailing the catalytic residues, cofactors, and step-by-step chemical reaction mechanisms of enzymes. Integrating structural information from the Protein Data Bank (PDB) with literature-verified mechanistic pathways, M-CSA serves as a gold-standard reference for studying enzyme catalysis and annotating active sites.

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

## Sources & Citation

**Source**:
- https://www.ebi.ac.uk/thornton-srv/m-csa/

**Citation**:
```bibtex
@misc{mcsa,
  title = {M-CSA},
  howpublished = {\url{https://www.ebi.ac.uk/thornton-srv/m-csa/}}
}
```
