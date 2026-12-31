# FoldMason

![FoldMason Banner](assets/banner.jpg)

**FoldMason** is a scalable multiple protein structure alignment (MSTA) method built on the 3Di structural alphabet, enabling accurate alignment of dozens to thousands of protein structures at speeds far beyond traditional geometric aligners. By aligning conserved 3D structural states rather than primary amino acid letters alone, it reveals subtle active-site motifs, structural insertions, and evolutionary relationships across highly divergent protein families.

FoldMason converts each residue's local tertiary interaction geometry into a discrete 20-state 3Di structural alphabet, transforming 3D folds into linear 3Di strings suitable for fast progressive multiple alignment. Alignments are scored using log-odds 3Di substitution scores $S_{3\text{Di}}$ combined with amino acid substitution information, capturing structural equivalence across divergent folds without expensive all-against-all rigid-body superposition at every step:

$$S_{3\text{Di}}(a_i, b_j) = \log \frac{p(a_i, b_j)}{p(a_i) p(b_j)}$$

In enzyme discovery and engineering, FoldMason is used to align diverse enzyme superfamilies where sequence-based multiple alignment fails, locate structurally conserved catalytic triads and binding-pocket loops, and generate structure-guided alignments for downstream phylogenetic tree reconstruction.

**In ZymeKit:** This wrapper executes local `foldmason easy-msa` on two inline PDB or mmCIF structures (`first` and `second`, with configurable `threads` and `timeout`) and returns the aligned amino acid FASTA string (`alignment_fasta`).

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run foldmason --example
python zymekit.py run foldmason --file tools/structure_analysis/structure_search_and_alignment/foldmason/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_search_and_alignment/foldmason
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/steineggerlab/foldmason

**Citation**:
```bibtex
@misc{foldmason,
  title = {FoldMason},
  howpublished = {\url{https://github.com/steineggerlab/foldmason}}
}
```
