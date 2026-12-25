# US-align

![US-align Banner](assets/banner.jpg)

**US-align** is a unified universal structure alignment tool that extends the TM-align framework to compare protein monomers, multimeric complexes, RNA and DNA structures, and heterogeneous protein–nucleic acid assemblies. By evaluating both individual subunit folds and quaternary geometry under a consistent TM-score metric, it provides standardized benchmarks across diverse macromolecular classes.

US-align generalizes TM-align's secondary-structure and fragment initialization and heuristic iterative superposition to operate across single chains, multi-chain complexes, and nucleic acids. For multimeric targets, it jointly optimizes chain-pairing assignments and residue-level superposition to maximize a single unified TM-score objective:

$$\text{TM-score} = \max \left[ \frac{1}{L_{\text{target}}} \sum_{i=1}^{L_{\text{ali}}} \frac{1}{1 + (d_i / d_0(L_{\text{target}}))^2} \right]$$

In enzyme discovery and engineering, US-align is used to benchmark predicted homo- and hetero-oligomeric enzyme assemblies against reference crystal complexes, align nucleic-acid-binding enzymes and ribonucleoprotein complexes, and report consistent TM-score, RMSD, and identity metrics across structural classes.

**In ZymeKit:** This wrapper runs local `USalign` to compare one selected chain from each of two inline PDB or mmCIF records (`first` and `second`, with optional `chain1`, `chain2`, `model1`, `model2`, `molecule` mode `auto`/`prot`/`RNA`, and `fast`) and returns `report`, `tm_scores`, `chain_lengths`, `aligned_length`, `rmsd_angstrom`, `identity_fraction`, and `warnings`.

## Installation & Model Weights
For an existing Linux x86-64 installation, set `PATH` so that `USalign` resolves to the desired executable. Run `./install.sh --check` to display its version and verify model and chain selection. For a dedicated environment, set `HTTPS_PROXY` or use `CONDA_OFFLINE=true` for a cached installation.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-usalign}"
python test_api.py
```

Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Relative prefixes resolve from the calling directory. The prefix must contain Python and `USalign`. Existing prefixes are tested offline and left unchanged.

The Conda recipe requests `usalign=20241201` and Python 3.13. The 20241201 package reports executable version 20241108. The local comparison also used the 20260328 build. The API requires the Python standard library and the native executable with support for `-chain1`, `-chain2`, `-model1` and `-model2`. No weights or index are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run usalign --example
python zymekit.py run usalign --file tools/structure_analysis/structure_search_and_alignment/usalign/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_search_and_alignment/usalign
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
One CPU process and writable temporary storage are needed. The worker deletes its two temporary inputs after execution.

Only monomeric comparisons are supported. The bundled examples validate protein records. Numerical tolerances and supported chain identifiers can depend on the installed build.

A nonexistent chain or model can produce an empty native result even with exit code zero. The API rejects any report missing a chain length, either normalized score or the alignment summary. Check the original identifiers and the binary version, then retry.

## Sources & Citation

**Source**:
- https://zhanggroup.org/US-align/
- https://github.com/pylelab/USalign
- https://doi.org/10.1038/s41592-022-01585-1

**License**: US-align license (Bioconda 20241201)

**Citation**:
```bibtex
@article{zhang2022usalign,
  author = {Zhang, Chengxin and Shine, Morgan and Pyle, Anna Marie and Zhang, Yang},
  title = {{US-align}: universal structure alignments of proteins, nucleic acids, and macromolecular complexes},
  journal = {Nature Methods},
  year = {2022},
  volume = {19},
  pages = {1109--1115},
  doi = {10.1038/s41592-022-01585-1}
}
```
