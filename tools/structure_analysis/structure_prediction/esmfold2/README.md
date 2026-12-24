# ESMFold2

Reduces saved ESMFold2 50-bin atom-level pLDDT confidence logits to atom- and token-level means using the ESM SDK.

![ESMFold2 Banner](assets/banner.jpg)

## What It Does

**ESMFold2** is the next-generation all-atom structure prediction confidence and folding model distributed through the ESM SDK, emitting fine-grained 50-bin predicted-LDDT (pLDDT) logits at the individual atom level. Reducing those raw distributions cleanly to masked atom- and token-level confidence summaries helps researchers triage predicted models, exclude padded or unresolved atoms, and compare confidence consistency across structural ensembles.

**Supported operations in ZymeKit:**
- Reduces saved ESMFold2 50-bin `plddt_logits` (with `atom_to_token` mapping, optional boolean `atom_mask`, and `device`) into `atoms`, `tokens`, `atom_mean`, `token_mean`, and `masked_atoms`.

**Scientific use cases:**
1. Aggregating all-atom ESMFold2 confidence outputs to residue/token scores.
2. Excluding padding or unresolved atoms cleanly via `atom_mask`.
3. Comparing confidence consistency across ensembles of predicted protein models.

- **Inputs**: `plddt_logits` (shape $N_{\mathrm{atoms}} \times 50$), `atom_to_token` index mapping, optional boolean `atom_mask`, and `device`.
- **Outputs**: `atoms`, `tokens`, `atom_mean`, `token_mean`, `masked_atoms`, and resolved `device`.

## How It Works

ESMFold2 outputs a 50-bin discrete pLDDT logit distribution for every predicted atom alongside an `atom_to_token` scatter index map linking each atom back to its parent residue or token. Softmax expectation converts each atom's logits into a continuous confidence score $c_a \in [0, 1]$, and masked scatter-mean pooling aggregates only valid unmasked atoms ($m_a = 1$) into per-token scores $c_t$:

$$
c_t = \frac{\sum_{a: \pi(a)=t} m_a c_a}{\sum_{a: \pi(a)=t} m_a}
$$

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `torch` and `esm` SDK).
- **Model weights**: No local weight files required for confidence logit reduction.
- **Key env vars**: `TOOL_PREFIX`.

## Quickstart

### Python (`zymekit`)

```python
from zymekit import run_tool

result = run_tool("esmfold2", {"device": "cpu"})
print(result)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run esmfold2 --args '{"device": "cpu"}'
```

### Standalone `api.py`

```python
from api import run

result = run(**{"device": "cpu"})
print(result)
```

See [`example.ipynb`](example.ipynb) for an executable walkthrough including PyMOL structure visualization.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/Biohub/esm
- https://github.com/Biohub/esm/tree/0e49787c701f63416d39b0007a2ee4269e740620/esm/models/esmfold2
- https://github.com/Biohub/esm/blob/0e49787c701f63416d39b0007a2ee4269e740620/LICENSE.md
- https://github.com/Biohub/esm/blob/0e49787c701f63416d39b0007a2ee4269e740620/README.md#licenses
- https://github.com/Biohub/esm/blob/0e49787c701f63416d39b0007a2ee4269e740620/THIRD_PARTY_NOTICE.md
- https://doi.org/10.64898/2026.06.03.729735
upstream_images:
  folding: https://github.com/Biohub/esm/blob/0e49787c701f63416d39b0007a2ee4269e740620/_assets/esmfold2_folding.png
documentation_images:
- source: https://github.com/biohub/esm/blob/0e49787c701f63416d39b0007a2ee4269e740620/_assets/esmfold2_folding.png
  file: assets/esmfold2_folding.png
  sha256: be49d5ecb6d526a100548dc6fca42bbde9fe19cf5e0b39a6c462dda156902c49
```

### License

```yaml
software: MIT
reference: https://github.com/Biohub/esm/blob/0e49787c701f63416d39b0007a2ee4269e740620/LICENSE.md
weights: MIT as reported by the original README. Check the exact release metadata separately.
weights_reference: https://github.com/Biohub/esm/blob/0e49787c701f63416d39b0007a2ee4269e740620/README.md#licenses
data: Review any external collections independently.
dependencies_reference: https://github.com/Biohub/esm/blob/0e49787c701f63416d39b0007a2ee4269e740620/THIRD_PARTY_NOTICE.md
redistribution: Retain the MIT notices and all applicable third-party notices for the specific files distributed.
  SHA-256 of each file.
```

### Citation

```bibtex
@misc{esmfold2,
  title = {{ESMFold v2}},
  howpublished = {\url{https://github.com/Biohub/esm/tree/0e49787c701f63416d39b0007a2ee4269e740620/esm/models/esmfold2}},
  note = {Source revision 0e49787c701f63416d39b0007a2ee4269e740620}
}

@misc{esmfold2_paper,
  author = {Candido, Salvatore and others},
  title = {{Language Modeling Materializes a World Model of Protein Biology}},
  year = {2026},
  doi = {10.64898/2026.06.03.729735},
  url = {https://doi.org/10.64898/2026.06.03.729735}
}
```
