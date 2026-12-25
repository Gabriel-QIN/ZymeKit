# RoseTTAFold3

![RoseTTAFold3 Banner](assets/banner.jpg)

**RoseTTAFold3** is an open-source all-atom biomolecular structure prediction model (RF3, from RosettaCommons Foundry) designed to predict three-dimensional structures of proteins, multimeric complexes, and non-protein biomolecules within a unified framework. Built on AtomWorks tokenization and diffusion-based coordinate generation, it provides a reproducible open architecture for biomolecular complex modeling.

RoseTTAFold3 represents biomolecular assemblies via AtomWorks tokenization and generates all-atom 3D coordinates through a conditioned diffusion model with optional multiple sequence alignment (MSA) inputs. Model evaluation tracks chain-level pTM, interface ipTM, overall pLDDT, and the standard composite ranking score that weights interface accuracy for multimeric assemblies:

$$
S_{\mathrm{rank}} = 0.8 \cdot \mathrm{ipTM} + 0.2 \cdot \mathrm{pTM}
$$

In enzyme discovery and engineering, RoseTTAFold3 targets all-atom modeling of oligomeric enzymes and protein–biomolecule complexes, while deterministic reference benchmarks verify checkpoint integrity and CPU versus CUDA numerical consistency across Foundry and AtomWorks deployments before production runs.

**In ZymeKit:** This wrapper verifies local RF3 checkpoint and benchmark fixture integrity by default (`mode="verify"`), or runs the fixed 5VHT homodimer reference benchmark (`with_msa`, `without_msa`, or both via `mode="single"` or `mode="batch"`) on `cpu`, `cuda`, or `auto` to report `ptm`, `iptm`, `overall_plddt`, `ranking_score`, `ca_counts`, and `meets_reference`.

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `rc-foundry` package metadata).
- **Model weights**: `rf3_foundry_01_24_latest_remapped.ckpt` (BSD-3-Clause) alongside `5vht_from_json.json` and `5vht_A.a3m`.
- **Key env vars**: `PYTHON_BIN`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run rosettafold3 --example
python zymekit.py run rosettafold3 --file tools/structure_analysis/structure_prediction/rosettafold3/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_prediction/rosettafold3
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/RosettaCommons/foundry
- https://doi.org/10.1101/2025.08.14.670328

**License**: BSD-3-Clause

**Citation**:
```bibtex
@misc{rosettafold3_paper,
  author = {Corley, Nathaniel and others},
  title = {{Accelerating Biomolecular Modeling with AtomWorks and RF3}},
  year = {2025},
  doi = {10.1101/2025.08.14.670328},
  url = {https://doi.org/10.1101/2025.08.14.670328}
}
```
