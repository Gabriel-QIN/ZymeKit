# ESMFold2

![ESMFold2 Banner](assets/banner.jpg)

**ESMFold2** is a next-generation language-model-based all-atom protein structure prediction model distributed through the ESM SDK that emits fine-grained 50-bin predicted-LDDT (pLDDT) confidence distributions at the individual atom level. By providing atom-resolved structural coordinates and confidence logits, it enables detailed quality triage across predicted protein models and structural ensembles.

Built on evolutionary-scale protein language representations and diffusion-based folding, ESMFold2 outputs a 50-bin discrete pLDDT logit vector for every predicted atom alongside an `atom_to_token` index map linking each atom to its parent residue or token. Softmax expectation converts each atom's logits into a continuous confidence score $c_a \in [0, 1]$, and masked scatter-mean pooling aggregates only valid unmasked atoms ($m_a = 1$) into per-token confidence scores $c_t$:

$$
c_t = \frac{\sum_{a: \pi(a)=t} m_a c_a}{\sum_{a: \pi(a)=t} m_a}
$$

In enzyme discovery and engineering, ESMFold2 supports rapid single-sequence structural modeling and fine-grained atom-to-residue confidence aggregation, allowing researchers to exclude unresolved or padded atoms cleanly and compare active-site confidence across predicted enzyme ensembles.

**In ZymeKit:** The schema-validated wrapper reduces saved ESMFold2 50-bin `plddt_logits` with `atom_to_token` mappings and an optional boolean `atom_mask` on CPU or CUDA via the installed ESM SDK into `atoms`, `tokens`, `atom_mean`, `token_mean`, and `masked_atoms`. In Python, `api.py` also exposes `operation="fold"` for local sequence folding when ESMFold2 and ESM-C weights are installed.

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `torch` and `esm` SDK).
- **Model weights**: No local weight files required for confidence logit reduction.
- **Key env vars**: `TOOL_PREFIX`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run esmfold2 --example
python zymekit.py run esmfold2 --file tools/structure_analysis/structure_prediction/esmfold2/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_prediction/esmfold2
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

### Inputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `plddt_logits` | `array` | Yes | — |  |
| `atom_to_token` | `array` | Yes | — |  |
| `atom_mask` | `array / null` | No | `null` |  |
| `device` | `string (cpu, cuda, auto)` | No | `cpu` | PyTorch device for atom and token confidence. Auto prefers visible CUDA. Explicit cuda requires an available GPU. |

### Outputs

| Output Field | Type | Description |
|---|---|---|
| `atoms` | `integer` |  |
| `tokens` | `integer` |  |
| `atom_mean` | `number` |  |
| `token_mean` | `number` |  |
| `masked_atoms` | `integer` |  |
| `device` | `string` | Device that computed the atom and token confidence. |

## Limitations & Troubleshooting

- Currently wraps confidence logit reduction (`plddt_logits` + `atom_to_token`); requires `torch` and the ESM SDK.
- `atom_mean` and `token_mean` are returned on the fractional `[0, 1]` scale.

## Sources & Citation

**Source**:
- https://github.com/Biohub/esm
- https://doi.org/10.64898/2026.06.03.729735

**License**: MIT

**Citation**:
```bibtex
@misc{esmfold2_paper,
  author = {Candido, Salvatore and others},
  title = {{Language Modeling Materializes a World Model of Protein Biology}},
  year = {2026},
  doi = {10.64898/2026.06.03.729735},
  url = {https://doi.org/10.64898/2026.06.03.729735}
}
```
