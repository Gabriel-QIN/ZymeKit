# RoseTTAFold3 (RF3)

Verifies RoseTTAFold3 (RF3) assets or predicts the fixed 5VHT dimer benchmark in single or batch mode on CPU or CUDA.

![RoseTTAFold3 Banner](assets/banner.jpg)

## What It Does

**RoseTTAFold3** (RF3, from RosettaCommons Foundry) is an open-source all-atom biomolecular structure prediction model built on AtomWorks tokenization and diffusion-based coordinate generation. It is designed to model proteins, complexes, and non-protein entities within a unified framework, and in this toolkit it provides reproducible asset verification and reference benchmarking on the 5VHT homodimer with and without MSAs across CPU and CUDA environments.

**Supported operations in ZymeKit:**
- `mode='verify'`: checks integrity of local RF3 checkpoint and benchmark input assets.
- `mode='single'` / `mode='batch'`: runs the fixed 5VHT dimer benchmark (`with_msa` or `without_msa`) on `cpu`, `cuda`, or `auto`, returning `ptm`, `iptm`, `overall_plddt`, `ranking_score`, `ca_counts`, and `meets_reference`.

**Scientific use cases:**
1. Verifying integrity of local RF3 checkpoint and benchmark input assets before large runs.
2. Reproducing the 5VHT homodimer reference benchmark with and without MSAs.
3. Validating CPU versus CUDA numerical consistency in Foundry/AtomWorks deployments.

- **Inputs**: `mode` (`verify`, `single`, or `batch`), optional `case` (`with_msa` or `without_msa` when `mode='single'`), and `device` (`cpu`, `cuda`, `auto`).
- **Outputs**: Verified asset list (`verify`), or per-case `ptm`, `iptm`, `overall_plddt`, `ranking_score`, `ca_counts`, and `meets_reference` (`single`/`batch`).

## How It Works

RoseTTAFold3 (RF3) within RosettaCommons Foundry represents biomolecular complexes via AtomWorks tokenization and generates all-atom 3D coordinates through a conditioned diffusion architecture. Each benchmark evaluation tracks chain-level and interface confidence metrics—pTM, ipTM, and overall pLDDT—along with the standard composite ranking score weighting interface accuracy heavily for multimeric assemblies:

$$
S_{\mathrm{rank}} = 0.8 \cdot \mathrm{ipTM} + 0.2 \cdot \mathrm{pTM}
$$

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `rc-foundry` package metadata).
- **Model weights**: `rf3_foundry_01_24_latest_remapped.ckpt` (BSD-3-Clause) alongside `5vht_from_json.json` and `5vht_A.a3m`.
- **Key env vars**: `PYTHON_BIN`.

## Quickstart

### Python (`zymekit`)

```python
from zymekit import run_tool

result = run_tool("rosettafold3", {"mode": "verify", "device": "cpu"})
print(result)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run rosettafold3 --args '{"mode": "verify", "device": "cpu"}'
```

### Standalone `api.py`

```python
from api import run

result = run(**{"mode": "verify", "device": "cpu"})
print(result)
```

See [`example.ipynb`](example.ipynb) for an executable walkthrough including PyMOL structure visualization.

## Parameters & Outputs

### Inputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `device` | `string (cpu, cuda, auto)` | No | `cpu` |  |
| `mode` | `string (verify, single, batch)` | No | `verify` |  |
| `case` | `any (None, with_msa, without_msa)` | No | `null` |  |

### Outputs

| Output Field | Type | Description |
|---|---|---|
| `reference` | `const (5VHT)` |  |
| `device` | `any` |  |
| `inference_executed` | `boolean` |  |
| `verified_files` | `array` |  |
| `passed` | `boolean` |  |
| `items` | `array` |  |

## Limitations & Troubleshooting

- Scoped to asset verification and the fixed 5VHT dimer benchmark (`ca_counts: {A: 99, B: 99}`).
- Requires `rc-foundry` installed in the active Python environment.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/RosettaCommons/foundry
- https://github.com/RosettaCommons/foundry/tree/9bb95da2defaf4c690d18b5e710d59fb17ae1f1b/models/rf3
- https://github.com/RosettaCommons/foundry/blob/9bb95da2defaf4c690d18b5e710d59fb17ae1f1b/LICENSE.md
- https://doi.org/10.1101/2025.08.14.670328
upstream_images:
  rf3: https://github.com/RosettaCommons/foundry/blob/9bb95da2defaf4c690d18b5e710d59fb17ae1f1b/docs/_static/prot_dna.png
```

### License

```yaml
software: BSD-3-Clause
reference: https://github.com/RosettaCommons/foundry/blob/9bb95da2defaf4c690d18b5e710d59fb17ae1f1b/LICENSE.md
weights: BSD-3-Clause for weights referenced for download in the original README.
weights_reference: https://github.com/RosettaCommons/foundry/blob/9bb95da2defaf4c690d18b5e710d59fb17ae1f1b/LICENSE.md
data: Check any third-party data and software under their own terms.
redistribution: Retain copyright, license terms and disclaimer. Use of the institution or contributor names for endorsement requires prior written permission.
artwork: Verify the rights for the selected illustration before reuse.
```

### Citation

```bibtex
@misc{rosettafold3,
  title = {{RoseTTAFold3}},
  howpublished = {\url{https://github.com/RosettaCommons/foundry/tree/9bb95da2defaf4c690d18b5e710d59fb17ae1f1b/models/rf3}},
  note = {Source revision 9bb95da2defaf4c690d18b5e710d59fb17ae1f1b}
}

@misc{rosettafold3_paper,
  author = {Corley, Nathaniel and others},
  title = {{Accelerating Biomolecular Modeling with AtomWorks and RF3}},
  year = {2025},
  doi = {10.1101/2025.08.14.670328},
  url = {https://doi.org/10.1101/2025.08.14.670328}
}
```
