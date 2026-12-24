# MolProbity

Validate protein stereochemistry including Ramachandran geometry, rotamers, and steric clashes.

## What It Does

**MolProbity** is the gold-standard stereochemical validation suite in structural biology for evaluating the physical quality of both experimental crystal/cryo-EM structures and predicted protein models. By checking backbone dihedral geometry, side-chain rotamers, and atomic contacts against high-resolution empirical references, it pinpoints local modeling errors and unphysical conformations prior to docking, simulation, or structural deposition.

**Supported operations in ZymeKit:**
- Accepts a PDB or mmCIF structure and returns Ramachandran favored, allowed, and outlier statistics together with residue-level geometry flags.

**Scientific use cases:**
- Performing routine stereochemical quality control on newly solved experimental structures.
- Validating predicted enzyme models before active-site docking or molecular dynamics simulations.
- Identifying backbone outliers for targeted refinement or loop remodeling.

## How It Works

MolProbity evaluates each residue's backbone $(\phi, \psi)$ torsion angles against smoothed, empirical Ramachandran probability contours derived from high-resolution, low-B-factor crystal structures (`ramalyze`), separating favored, allowed, and outlier conformations (with distinct contours for glycine, proline, and pre-proline residues). Together with rotamer outliers (`RO`) and steric clashscore (`CS`), these geometry metrics combine into the composite MolProbity score $S_{\text{MP}}$, where lower values indicate higher crystallographic-equivalent resolution and better stereochemical quality.

$$S_{\text{MP}} = 0.426 \ln(1 + \text{CS}) + 0.33 \ln(1 + \max(0, \text{RO}-1)) + 0.25 \ln(1 + \max(0, 100 - \text{RF} - 2)) + 0.5$$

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
```python
# 1. Unified Python API (from repo root)
from zymekit import call
result = call("molprobity", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zymekit.py call molprobity --input tools/structure_analysis/structure_quality_assessment/molprobity/examples/request.json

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

Only Ramachandran, C-beta deviation and peptide omega checks run. The composite MolProbity score is unavailable.

Missing model summaries or incomplete counts fail the request. Verify that each installed command supports JSON output and that the model has complete protein coordinates. A reported count of zero is valid.

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/cctbx/cctbx_project
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://github.com/cctbx/cctbx_project
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{molprobity,
  title = {MolProbity},
  howpublished = {\url{https://github.com/cctbx/cctbx_project}}
}
```
