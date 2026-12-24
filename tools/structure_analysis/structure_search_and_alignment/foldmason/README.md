# FoldMason

Compute multiple protein structure alignments (MSTA) using 3Di structural alphabets and progressive alignment.

## What It Does

**FoldMason** is a scalable multiple protein structure alignment (MSTA) method built on the 3Di structural alphabet, enabling accurate alignment of dozens to thousands of protein structures at speeds far beyond traditional geometric aligners. By aligning conserved 3D structural states rather than primary amino-acid letters alone, it reveals subtle active-site motifs, structural insertions, and evolutionary relationships across highly divergent enzyme superfamilies.

**Supported operations in ZymeKit:**
- Accepts multiple PDB or mmCIF structures and returns a multiple structure alignment together with summary alignment statistics.

**Scientific use cases:**
- Aligning diverse enzyme superfamilies where sequence-based multiple alignment fails.
- Discovering structurally conserved catalytic triads, active-site motifs, and binding-pocket loops.
- Generating structure-guided alignments for downstream phylogenetic tree reconstruction.

## How It Works

FoldMason converts each residue's local tertiary interaction geometry (its spatial neighbor configuration relative to backbone coordinates) into a discrete 20-state 3Di structural alphabet. Transforming 3D folds into linear 3Di strings allows it to run fast progressive multiple alignment using log-odds 3Di substitution scores $S_{\text{3Di}}$ combined with amino-acid information. The resulting alignment captures structural equivalence across divergent folds without expensive all-against-all rigid-body superposition at every step.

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
from zymekit import call
result = call("foldmason", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zymekit.py call foldmason --input tools/structure_analysis/structure_search_and_alignment/foldmason/examples/request.json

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
redistribution: Review original terms before distributing.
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
