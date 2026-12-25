# ESM-1v

![ESM-1v Banner](assets/banner.jpg)

**ESM-1v** is a 650M-parameter protein language model that predicts the functional effects of amino-acid mutations in a zero-shot manner directly from protein sequences without task-specific experimental training data.

ESM-1v is a 33-layer Transformer trained with a masked language modeling objective on UniRef90 sequences, learning evolutionary and biophysical constraints directly from natural sequence diversity. For a single-site substitution $x_i \to y_i$ at position $i$, it scores variant fitness via the masked-marginal log-likelihood ratio:

$$\mathrm{LLR}(x_i \to y_i) = \log p_\theta(y_i \mid x_{\setminus i}) - \log p_\theta(x_i \mid x_{\setminus i}).$$

Positive scores indicate substitutions favored by the learned evolutionary context, whereas negative scores indicate likely deleterious mutations.

In enzyme discovery and engineering, ESM-1v supports zero-shot ranking of deep mutational scanning libraries and single-variant panels, filtering out evolutionarily deleterious substitutions prior to gene synthesis and assay screening, and distinguishing conserved catalytic sites from mutation-tolerant regions.

**In ZymeKit:** The standalone wrapper runs local inference with the `esm1v_t33_650M_UR90S_1` checkpoint on a wild-type `sequence` (up to 1,022 residues) and a list of single-site `mutations`, supporting `wt_marginal` or `masked_marginal` `scoring_mode` and selectable compute `device`. It returns per-mutation log-likelihood ratio scores together with position, residue identity, and score semantics.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` (`torch`, `fair-esm`).
- **Environment variable**: Set `ESM1V_DATA` or `TORCH_HOME` to point to the cached `esm1v_t33_650M_UR90S_1.pt` checkpoint.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run esm1v --example
python zymekit.py run esm1v --file tools/protein_engineering/mutation_effects/esm1v/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/mutation_effects/esm1v
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/facebookresearch/esm

**License**: MIT

**Citation**:
```bibtex
@inproceedings{meier2021language,
  title = {Language models enable zero-shot prediction of the effects of mutations on protein function},
  author = {Meier, Joshua and Rao, Roshan and Verkuil, Robert and Liu, Jason and Sercu, Tom and Rives, Alexander},
  booktitle = {Advances in Neural Information Processing Systems},
  volume = {34},
  pages = {29287--29303},
  year = {2021}
}
```
