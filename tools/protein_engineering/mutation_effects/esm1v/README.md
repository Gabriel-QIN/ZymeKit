# ESM-1v

[Mutation Effects](../README.md) · `esm1v` · [Implementation audit](../../../../TOOL_AUDIT.md)

Standalone Python API (`api.py`).

Zero-shot protein language model (`esm1v_t33_650M_UR90S_1`) for scoring single-site mutation effects via log-likelihood ratios ([facebookresearch/esm](https://github.com/facebookresearch/esm)).

## What It Does
- **Inputs**: A wild-type amino-acid `sequence` and a list of single-site `mutations` (e.g., `["M1A", "Q2K"]`).
- **Outputs**: Per-mutation log-likelihood ratio (LLR) scores comparing mutant vs. wild-type amino-acid probabilities.
- **Use cases**: (1) Zero-shot ranking of deep mutational scanning (DMS) libraries; (2) Filtering deleterious mutations prior to lab synthesis; (3) Prioritizing conserved vs. tolerant positions in an enzyme.

## How It Works
ESM-1v is a 650M-parameter Transformer trained with masked language modeling on UniRef90. For a substitution $x_i \to y_i$ at position $i$, the masked-marginal score is:

$$\mathrm{LLR}(x_i \to y_i) = \log p_\theta(y_i \mid x_{\setminus i}) - \log p_\theta(x_i \mid x_{\setminus i}).$$

Positive values indicate mutations favored by evolutionary context; negative values indicate likely deleterious substitutions.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` (`torch`, `fair-esm`).
- **Environment variable**: Set `ESM1V_DATA` or `TORCH_HOME` to point to the cached `esm1v_t33_650M_UR90S_1.pt` checkpoint.

## Quickstart
### Python (`zyme_tools`)
```python
import zyme_tools

result = zyme_tools.run("esm1v", **request)
```

### CLI (`zyme_tools.py`)
```bash
python3 zyme_tools.py run esm1v @examples/request.json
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
software: MIT for upstream ESM code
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
