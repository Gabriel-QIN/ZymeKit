# STRIDE

Assign secondary structure to protein coordinates using hydrogen-bond energy and backbone torsion-angle propensities.

## What It Does

**STRIDE** (Structural Identification) is an established secondary-structure assignment tool that combines hydrogen-bond energetics with backbone $(\phi, \psi)$ torsion-angle propensities. While broadly concordant with DSSP, its explicit inclusion of dihedral-angle preferences often gives cleaner boundary assignments in low-resolution crystal structures or slightly distorted predicted models, making it a valuable cross-check for secondary-structure annotation.

**Supported operations in ZymeKit:**
- Accepts a PDB coordinate string and returns the native STRIDE assignment report together with residue-level secondary-structure counts.

**Scientific use cases:**
- Cross-checking DSSP secondary-structure assignments on experimental or predicted enzyme models.
- Annotating torsion-aware helix and $\beta$-strand boundaries in lower-resolution structures.
- Summarizing secondary-structure content for structural quality control or comparative profiling.

## How It Works

STRIDE calculates backbone hydrogen-bond energies $E_{\text{HB}}$ using an empirically parameterized function of donor–acceptor distance and bond angles ($E_r, E_\theta, E_\phi$), calibrated against known protein structures. Rather than relying on hydrogen bonds alone, it combines these energies with statistically derived $(\phi, \psi)$ Ramachandran torsion-angle probabilities to resolve helix and strand ends consistently across varying coordinate quality.

$$E_{\text{HB}} = E_r \cdot E_\theta \cdot E_\phi$$

## Installation & Model Weights
Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Relative prefixes resolve from the calling directory. The prefix must contain Python and `stride`. Existing prefixes are tested offline and left unchanged.

A source build requires Git, GCC and Make. The installer pins the protein secondary structure program at 867a5eb.

On Linux x86-64, run `./install.sh --check` to test the active environment. For a dedicated Conda prefix, configure HTTPS_PROXY and run the commands below. The installer runs the real regression example. Fresh resolution depends on package availability.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-stride}"
python test_api.py
```

Python standard library and stride on PATH. No separate data directory is required.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zymekit import call
result = call("stride", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zymekit.py call stride --input tools/structure_analysis/protein_structure_analysis/stride/examples/request.json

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

Input must be ASCII PDB text. When the HEADER record is missing or short, the wrapper pads it through column 66 so STRIDE can write one line per residue. The native value 360.00 marks an undefined terminal angle. The number of assignments must agree with the sequence in the report. This check covers residues recognized by STRIDE.

For an incomplete residue table, check the PDB atom columns and confirm that the executable is the protein version of STRIDE.

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://webclu.bio.wzw.tum.de/stride/
```

### License

```yaml
software: Academic use
commercial_use: Prior written permission required
reference: https://github.com/MDAnalysis/stride/blob/867a5eb0f2479cb16615512a53ee472c54649505/LICENSE
```

### Citation

```bibtex
@misc{stride,
  title = {STRIDE},
  howpublished = {\url{https://webclu.bio.wzw.tum.de/stride/}}
}
```
