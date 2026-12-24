# Gemmi

Parse, inspect, and convert PDB/mmCIF macromolecular structures with Gemmi. Upstream: [Gemmi](https://github.com/project-gemmi/gemmi).

## What It Does
- Accepts a PDB or mmCIF structure block.
- Returns model, chain, residue, and atom counts and structure metadata.
- Use cases: crystallographic/AlphaFold mmCIF validation, fast structure parsing, and format inspection.

## How It Works
Reads PDB/mmCIF coordinates into Gemmi's C++-backed structure model, handling unit-cell fractionalization, chains, residues, ligands, and format metadata efficiently.

$$\mathbf{r}_{\text{frac}} = \mathbf{M}^{-1}\mathbf{r}_{\text{cart}}$$

## Installation & Model Weights
Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Relative prefixes resolve from the calling directory. Its `bin/python` takes precedence over `PYTHON_BIN`. Existing prefixes are tested offline and left unchanged.

On Linux x86-64, run `./install.sh --check` to test the active environment. For a dedicated Conda prefix, configure HTTPS_PROXY and run the commands below. The installer runs the real regression example. Fresh resolution depends on package availability.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-gemmi}"
python test_api.py
```

The only Python dependency is `gemmi==0.7.5`, pinned in [requirements.txt](requirements.txt). This reader needs no weights, database or network connection.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zyme_tools import call
result = call("gemmi", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zyme_tools.py call gemmi --input tools/structure_analysis/protein_structure_analysis/gemmi/examples/request.json

# 3. Standalone api.py (from this tool directory)
python api.py < examples/request.json

# 4. Interactive notebook
jupyter notebook example.ipynb
```

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| — | — | — | — | See `schema.json` |

| Output Field | Type | Description |
|---|---|---|
| `result` | object | Tool-specific result payload; see `schema.json` |

## Limitations & Troubleshooting
The reference example runs on CPU. Larger inputs may require more memory.

One entry per call. Counts describe deposited sites without assembly expansion. The HETATM filter uses residue flags and can also remove modified residues.

If Gemmi reports an empty selection, inspect the model index and retry with `include_hetero=True`. Check that every atom record contains three valid Cartesian coordinates. Use `./install.sh --check` to repeat the bundled regression.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://gemmi.readthedocs.io/
```

### License

```yaml
data: unverified
installed_distributions:
  gemmi:
    license: MPL-2.0
    version: 0.7.5
redistribution: Review upstream terms before distributing.
reference: https://gemmi.readthedocs.io/
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
```

### Citation

```bibtex
@misc{gemmi,
  title = {Gemmi},
  howpublished = {\url{https://gemmi.readthedocs.io/}}
}
```
