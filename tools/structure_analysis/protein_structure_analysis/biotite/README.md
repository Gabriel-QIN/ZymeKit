# Biotite

Analyze protein structures as NumPy-backed AtomArray objects with Biotite. Upstream: [Biotite](https://github.com/biotite-dev/biotite).

## What It Does
- Accepts a PDB or mmCIF coordinate block.
- Returns atom, residue, and chain summaries and geometric descriptors.
- Use cases: high-throughput structural feature extraction, trajectory/model inspection, and Python-native preprocessing.

## How It Works
Parses PDB/mmCIF files into vectorized `AtomArray` objects supporting fast NumPy masking, bond detection, and geometric calculations such as radius of gyration $R_g$ and center of mass.

$$R_g = \sqrt{\frac{1}{N} \sum_{i=1}^{N} \|\mathbf{r}_i - \bar{\mathbf{r}}\|_2^2}$$

## Installation & Model Weights
Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Relative prefixes resolve from the calling directory. Its `bin/python` takes precedence over `PYTHON_BIN`. Existing prefixes are tested offline and left unchanged.

On Linux x86-64, run `./install.sh --check` to test the active environment. For a dedicated Conda prefix, configure HTTPS_PROXY and run the commands below. The installer runs the real regression example. Fresh resolution depends on package availability.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-biotite}"
python test_api.py
```

[requirements.txt](requirements.txt) pins Biotite 2.0.0. Pip resolves NumPy and the other dependencies of Biotite. No model weights or external database are required.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zyme_tools import call
result = call("biotite", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zyme_tools.py call biotite --input tools/structure_analysis/protein_structure_analysis/biotite/examples/request.json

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

The reader accepts one mmCIF data block and requires complete Cartesian coordinate columns. Missing values anywhere in these columns fail the file check. Counts with `altloc="all"` can exceed the number of distinct atoms.

For a missing coordinate error, inspect `_atom_site.Cartn_x`, `Cartn_y` and `Cartn_z` for unknown or inapplicable values. Verify the model index and repeat `./install.sh --check` in the selected environment.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.biotite-python.org/
```

### License

```yaml
data: unverified
installed_distributions:
  biotite:
    license: BSD-3-Clause
    version: 2.0.0
redistribution: Review upstream terms before distributing.
reference: https://www.biotite-python.org/
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
```

### Citation

```bibtex
@misc{biotite,
  title = {Biotite},
  howpublished = {\url{https://www.biotite-python.org/}}
}
```
