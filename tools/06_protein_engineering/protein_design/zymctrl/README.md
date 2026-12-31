# ZymCTRL

![ZymCTRL Banner](assets/banner.jpg)

**ZymCTRL** (Enzyme Control) is a conditional autoregressive protein language model for de novo generation of functional enzyme sequences conditioned on an Enzyme Commission (EC) number.

ZymCTRL uses a 36-layer, 738M-parameter GPT-2/CTRL decoder-only transformer trained on over 37 million UniProt enzyme sequences prepended with tokenized EC classes. During zero-shot generation, the model samples novel amino-acid sequences given an EC prompt and scores each candidate by autoregressive perplexity (lower values indicate higher model confidence).

In enzyme engineering and biocatalysis, ZymCTRL enables zero-shot generation of diverse, sequence-distant enzyme candidates for a target catalytic reaction class (for example, carbonic anhydrases `4.2.1.1` or PETases `3.1.1.101`).

**In ZymeKit:** This toolkit runs local zero-shot ZymCTRL sequence generation from `ZYMCTRL_DATA` (`AI4PD/ZymCTRL`) and returns generated amino-acid sequences ranked by ascending perplexity.

## Installation & Model Weights

```bash
./install.sh
./install.sh --check
```

Download the official weights from HuggingFace (`AI4PD/ZymCTRL`) into a local directory and set `ZYMCTRL_DATA`:

```bash
export ZYMCTRL_DATA=/path/to/ZymCTRL
```

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify zymctrl
python zymekit.py run zymctrl --example
python zymekit.py run zymctrl --file tools/protein_engineering/protein_design/zymctrl/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/protein_engineering/protein_design/zymctrl
python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `ec_number` | `string` | Yes | — | Target EC number prompt (e.g. `"4.2.1.1"` or `"3.1.1.101"`). |
| `num_sequences` | `integer` | No | `5` | Number of sequences to generate (1 to 50). |
| `max_length` | `integer` | No | `512` | Maximum total token length (32 to 1024). |
| `top_k` | `integer` | No | `9` | Top-k sampling cutoff. |
| `repetition_penalty` | `number` | No | `1.2` | Repetition penalty (1.0 to 2.0). |
| `temperature` | `number` | No | `1.0` | Sampling temperature (0.1 to 2.0). |
| `seed` | `integer \| null` | No | `42` | Optional random seed for reproducibility. |
| `device` | `"cpu"` \| `"auto"` \| `"cuda"` | No | `"auto"` | Compute device for generation. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` | Model identifier (`"ZymCTRL (AI4PD/ZymCTRL)"`). |
| `inference_executed` | `boolean` | Always `true` on successful execution. |
| `device` | `string` | Resolved compute device (`"cpu"` or `"cuda"`). |
| `ec_number` | `string` | Normalized EC number prompt. |
| `num_requested` | `integer` | Requested number of candidates. |
| `num_generated` | `integer` | Number of non-empty valid sequences returned. |
| `best_perplexity` | `number \| null` | Lowest perplexity among generated sequences. |
| `sequences` | `array<object>` | Ranked list of `{rank, sequence, length, perplexity, truncated}`. |

## Limitations & Troubleshooting

- Requires ~3.5 GB VRAM on GPU; CPU execution is supported but substantially slower.
- Sequences that reach `max_length` without generating `<end>` are flagged with `"truncated": true`.
- If `ZYMCTRL_DATA` is unset or missing weight files, the API fails cleanly without downloading from the network.

## Sources & Citation

**Source**:
- https://huggingface.co/AI4PD/ZymCTRL
- https://doi.org/10.1101/2024.05.03.592223

**License**: Apache-2.0

**Citation**:
```bibtex
@article{munsamy2024zymctrl,
  title = {{ZymCTRL}: a conditional language model for the controllable generation of artificial enzymes},
  author = {Munsamy, G. and Illanes-Vicioso, R. and Funcillo, S. and Lindner, S. and Ferruz, N.},
  journal = {bioRxiv},
  year = {2024},
  doi = {10.1101/2024.05.03.592223}
}
```
