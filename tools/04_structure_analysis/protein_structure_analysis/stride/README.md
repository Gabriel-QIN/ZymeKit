# STRIDE

![STRIDE Banner](assets/banner.jpg)

**STRIDE** is a protein secondary-structure assignment tool (Structural Identification) that combines backbone hydrogen-bond energetics with backbone $(\phi, \psi)$ torsion-angle propensities. While broadly concordant with DSSP, its explicit inclusion of dihedral-angle preferences often provides cleaner helix and strand boundary assignments in lower-resolution crystal structures or slightly distorted predicted models.

STRIDE calculates backbone hydrogen-bond energy $E_{\text{HB}}$ from an empirically parameterized product of donor–acceptor distance and angular terms ($E_r, E_\theta, E_\phi$) calibrated against known protein structures. Combining these hydrogen-bond energies with statistically derived Ramachandran torsion-angle probabilities resolves secondary-structure boundaries consistently across varying coordinate quality:

$$E_{\text{HB}} = E_r \cdot E_\theta \cdot E_\phi$$

In enzyme discovery and engineering, STRIDE is used to cross-check DSSP secondary-structure assignments on experimental or predicted enzyme models, annotate torsion-aware helix and $\beta$-strand boundaries in lower-resolution structures, and profile secondary-structure composition across homologous enzymes.

**In ZymeKit:** This wrapper runs the local `stride` executable on an inline PDB coordinate string (`pdb`, with configurable `timeout`) and returns the native STRIDE text `report` alongside the parsed residue-level `assignments` (`ASG` records).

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run stride --example
python zymekit.py run stride --file tools/structure_analysis/protein_structure_analysis/stride/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/protein_structure_analysis/stride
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

Input must be ASCII PDB text. When the HEADER record is missing or short, the wrapper pads it through column 66 so STRIDE can write one line per residue. The native value 360.00 marks an undefined terminal angle. The number of assignments must agree with the sequence in the report. This check covers residues recognized by STRIDE.

For an incomplete residue table, check the PDB atom columns and confirm that the executable is the protein version of STRIDE.

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources & Citation

**Source**:
- https://webclu.bio.wzw.tum.de/stride/

**License**: Academic use

**Citation**:
```bibtex
@misc{stride,
  title = {STRIDE},
  howpublished = {\url{https://webclu.bio.wzw.tum.de/stride/}}
}
```
