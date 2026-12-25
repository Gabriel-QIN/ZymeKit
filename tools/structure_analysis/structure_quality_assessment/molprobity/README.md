# MolProbity

![MolProbity Banner](assets/banner.jpg)

**MolProbity** is a stereochemical validation suite in structural biology for evaluating the physical quality of both experimental crystal or cryo-EM structures and predicted protein models. By checking backbone dihedral geometry, $\mathrm{C}\beta$ deviations, peptide-bond planarity, side-chain rotamers, and atomic contacts against high-resolution empirical references, it pinpoints local modeling errors and unphysical conformations prior to docking, simulation, or deposition.

MolProbity evaluates each residue's backbone $(\phi, \psi)$ torsion angles against smoothed empirical Ramachandran probability contours derived from high-resolution, low-B-factor crystal structures (`ramalyze`), alongside $\mathrm{C}\beta$ deviation (`cbetadev`), cis/twisted peptide-bond geometry (`omegalyze`), rotamer outliers (`RO`), and steric clashscore (`CS`). In full validation workflows, these terms combine into the composite MolProbity score $S_{\text{MP}}$, where lower values indicate higher stereochemical quality:

$$S_{\text{MP}} = 0.426 \ln(1 + \text{CS}) + 0.33 \ln(1 + \max(0, \text{RO}-1)) + 0.25 \ln(1 + \max(0, 100 - \text{RF} - 2)) + 0.5$$

In enzyme discovery and engineering, MolProbity is routinely used for stereochemical quality control of experimental enzyme structures, validating predicted or engineered models before active-site docking or molecular dynamics simulations, and locating backbone geometry outliers for targeted refinement or loop remodeling.

**In ZymeKit:** This wrapper executes geometry-only MolProbity validation (`scope="geometry_only"`, without computing an overall MolProbity score or clashscore) by running `molprobity.ramalyze`, `molprobity.cbetadev`, and `molprobity.omegalyze` on an inline PDB structure and returning per-check, per-model geometry summary counts (`summaries`).

## Installation & Model Weights
Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Relative prefixes resolve from the calling directory. The prefix must contain Python and `molprobity.ramalyze`, `molprobity.cbetadev`, `molprobity.omegalyze`. Existing prefixes are tested offline and left unchanged.

On Linux x86-64, run `./install.sh --check` to test the active environment. For a dedicated Conda prefix, configure HTTPS_PROXY and run the commands below. The installer runs the real regression example. Fresh resolution depends on package availability.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-molprobity}"
python test_api.py
```

The Conda environment uses cctbx-base 2024.8 with Python 3.10.

Python standard library and molprobity.ramalyze, molprobity.cbetadev, molprobity.omegalyze on PATH. No separate data directory is required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run molprobity --example
python zymekit.py run molprobity --file tools/structure_analysis/structure_quality_assessment/molprobity/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_quality_assessment/molprobity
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

Only Ramachandran, C-beta deviation and peptide omega checks run. The composite MolProbity score is unavailable.

Missing model summaries or incomplete counts fail the request. Verify that each installed command supports JSON output and that the model has complete protein coordinates. A reported count of zero is valid.

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources & Citation

**Source**:
- https://github.com/cctbx/cctbx_project

**Citation**:
```bibtex
@misc{molprobity,
  title = {MolProbity},
  howpublished = {\url{https://github.com/cctbx/cctbx_project}}
}
```
