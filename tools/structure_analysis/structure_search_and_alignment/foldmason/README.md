# FoldMason

Compute multiple protein structure alignments (MSTA) using 3Di structural alphabets and progressive alignment. Upstream: [FoldMason](https://github.com/steineggerlab/foldmason).

## What It Does
- Accepts multiple PDB/mmCIF structures.
- Returns a multiple structure alignment and summary statistics.
- Use cases: superfamily alignment, conserved active-site motif discovery, and structure-based phylogenetics.

## How It Works
Encodes each residue's local tertiary interaction geometry into the 20-state 3Di alphabet and performs fast progressive multiple alignment across a set of structures.

$$S_{3\text{Di}}(a_i, b_j) = \log \frac{p(a_i, b_j)}{p(a_i) p(b_j)}$$

## Installation & Model Weights
Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Relative prefixes resolve from the calling directory. The prefix must contain Python and `foldmason`. Existing prefixes are tested offline and left unchanged.

On Linux x86-64, run `./install.sh --check` to test the active environment. New environments use `foldmason=4.dd3c235`. For an offline installation with all packages cached, run `CONDA_OFFLINE=true ./install.sh`. Online installation requires `HTTPS_PROXY` or `https_proxy`. The installer runs the bundled 1UBI regression.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-foldmason}"
python test_api.py
```

Python standard library and foldmason on PATH. No separate data directory is required.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zyme_tools import call
result = call("foldmason", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zyme_tools.py call foldmason --input tools/structure_analysis/structure_search_and_alignment/foldmason/examples/request.json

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

Each input should describe one protein chain. The output must contain two distinct record IDs and two nonempty sequences with the same aligned width.

If the number of FASTA records differs from two, check the chain and model counts in both files. For mmCIF, retain the data block and atom site table.

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/steineggerlab/foldmason
```

### License

```yaml
data: unverified
redistribution: Review upstream terms before distributing.
reference: https://github.com/steineggerlab/foldmason
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{foldmason,
  title = {FoldMason},
  howpublished = {\url{https://github.com/steineggerlab/foldmason}}
}
```
