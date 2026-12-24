# ESM-1v

Standalone Python API (`api.py`).

Zero-shot protein language model (`esm1v_t33_650M_UR90S_1`) for scoring single-site mutation effects via log-likelihood ratios ([facebookresearch/esm](https://github.com/facebookresearch/esm)).

## What It Does

ESM-1v (`esm1v_t33_650M_UR90S_1`) is a 650M-parameter protein language model developed specifically for zero-shot prediction of mutation effects on protein function without requiring task-specific experimental training data. Because it learns evolutionary constraints directly from UniRef90, it correlates strongly with deep mutational scanning (DMS) phenotypes across diverse enzymes and binding proteins.

In ZymeKit, the standalone API accepts a wild-type amino-acid `sequence` and a list of single-site `mutations` (for example, `["M1A", "Q2K"]`). It returns per-mutation log-likelihood ratio (LLR) scores comparing the mutant residue probability against the wild-type residue probability at each queried site.

**Scientific use cases:**
- Zero-shot ranking of deep mutational scanning (DMS) libraries and single-variant panels.
- Filtering evolutionarily deleterious substitutions prior to gene synthesis and assay screening.
- Prioritizing conserved functional positions versus mutation-tolerant loops in an enzyme.

## How It Works

ESM-1v is a 33-layer Transformer trained with a masked language modeling objective on UniRef90 sequences. For a single-site substitution $x_i \to y_i$ at position $i$, the masked-marginal log-likelihood ratio is computed as:

$$\mathrm{LLR}(x_i \to y_i) = \log p_\theta(y_i \mid x_{\setminus i}) - \log p_\theta(x_i \mid x_{\setminus i}).$$

Positive scores indicate substitutions favored by the learned evolutionary context, whereas negative scores indicate likely deleterious mutations.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` (`torch`, `fair-esm`).
- **Environment variable**: Set `ESM1V_DATA` or `TORCH_HOME` to point to the cached `esm1v_t33_650M_UR90S_1.pt` checkpoint.

## Quickstart
### Python (`zymekit`)
```python
import zymekit

result = zymekit.run("esm1v", **request)
```

### CLI (`zymekit.py`)
```bash
python3 zymekit.py run esm1v @examples/request.json
```

### Standalone `api.py`
```bash
python3 tools/protein_engineering/mutation_effects/esm1v/test_api.py
```

### Interactive Notebook
See [example.ipynb](example.ipynb) for a step-by-step walkthrough.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string` | Yes | — | Wild-type protein sequence using the 20 standard amino acids (max 1,022 residues after whitespace removal). |
| `mutations` | `array` | Yes | — | List of single-site substitutions in standard format (e.g., 'L8A', 'I44A'). |
| `scoring_mode` | `string` | No | `wt_marginal` | Zero-shot scoring strategy: 'wt_marginal' (single forward pass) or 'masked_marginal' (one masked pass per position). |
| `device` | `string` | No | `cpu` | Compute device for ESM-1v inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` |  |
| `inference_executed` | `boolean` |  |
| `device` | `string` |  |
| `scoring_mode` | `string` |  |
| `sequence_length` | `integer` |  |
| `predictions` | `array` |  |
| `score_semantics` | `string` |  |

## Limitations & Troubleshooting
- Single-site mutations only in this wrapper (no epistatic multi-mutant joint scoring).
- Sequence-only model: does not account for explicit ligands, pH, or temperature.
- GPU recommended for fast scoring of long sequences or large mutation lists.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/facebookresearch/esm
catalog_id: esm1v
web_id: esm1v
source_record: native
attribution: The recorded project is the ESM repository maintained under the Facebook Research organization.
  The local citation identifies the software family.
```

### License

```yaml
data: unverified
redistribution: The ESM codebase has an MIT notice in the local reference materials. Confirm the notice
  for the exact release and verify the terms of each checkpoint independently.
reference: https://github.com/facebookresearch/esm
software: MIT for original ESM code
weights: unverified
evidence: The codebase license does not establish the identity of the checkpoint recorded by another package.
documentation_images: No third-party artwork included. Image rights have not been verified.
packaging: Catalog documentation only. No source distribution, program, data or model weights are bundled.
```

### Citation

```bibtex
@misc{esm1v,
  title = {ESM-1v},
  howpublished = {\url{https://github.com/facebookresearch/esm}}
}
```
