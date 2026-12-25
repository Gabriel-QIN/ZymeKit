# PLM_Sol

![PLM_Sol Banner](assets/banner.jpg)

**PLM_Sol** is a sequence-based deep-learning classifier that predicts binary *Escherichia coli* protein solubility (`soluble` vs. `insoluble`) from a single amino-acid sequence. By combining ProtT5-XL residue embeddings with recurrent and multi-scale convolutional layers, it captures both long-range sequence context and local aggregation-prone motifs.

PLM_Sol extracts frozen 1,024-dimensional per-residue embeddings $\mathbf{E} \in \mathbb{R}^{L \times 1024}$ using `Rostlab/prot_t5_xl_uniref50`, passes them through a bidirectional LSTM (256 units per direction) to model long-range dependencies, and applies three parallel 1D TextCNN branches (kernel sizes $k \in \{9, 6, 3\}$; 512 channels each) to detect local soluble or hydrophobic motifs. Global max-pooling forms a summary vector $\mathbf{h}$ that is mapped to a solubility probability via a linear layer and sigmoid activation:

$$
P(\text{soluble} \mid \mathbf{E}) = \sigma\!\left(\mathbf{w}^{\top} \mathbf{h} + b\right) = \frac{1}{1 + e^{-(\mathbf{w}^{\top} \mathbf{h} + b)}}
$$

In enzyme discovery and engineering, PLM_Sol is used to screen enzyme candidates and mutant panels for soluble expression in *E. coli* and to provide an independent ProtT5-based complement to ESM-based solubility predictors such as NetSolP.

**In ZymeKit:** This wrapper runs frozen `Rostlab/prot_t5_xl_uniref50` embedding extraction followed by the `biLSTM_TextCNN` classifier (`operation="predict"`) for protein sequences of at least 9 residues. It also supports offline auditing of exported PLM_Sol JSON reports for threshold consistency (`operation="inspect_report"`).

## Installation & Model Weights

Use a Python environment with PyTorch, `transformers`, and `sentencepiece`:

```bash
bash install.sh --check
```

To install the Python requirements into an existing environment prefix:

```bash
TOOL_PREFIX=/path/to/env bash install.sh
```

Set `PLM_SOL_DATA` to a directory containing `pretrained/model_param.t7`. ProtT5-XL-UniRef50 weights are resolved from `PROTT5_DATA` if set, otherwise `PLM_SOL_DATA/model/prot_t5_xl_uniref50`, otherwise `PLM_SOL_DATA/prot_t5_xl_uniref50`, otherwise sibling `Rostlab--prot_t5_xl_uniref50`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run plm_sol --example
python zymekit.py run plm_sol --file tools/enzyme_properties/solubility_and_aggregation/plm_sol/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/solubility_and_aggregation/plm_sol
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained PLM-Sol inference ('predict') or validate an exported report ('inspect_report'). |
| `sequence` | `string` | No | — | Protein amino-acid sequence (at least 9 residues; U/Z/O/B are mapped to X) for operation='predict'. |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for PLM-Sol inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': exported PLM_Sol JSON containing a predictions object. |
| `require_common_threshold` | `boolean` | No | `true` | For operation='inspect_report': require all records to share a single decision_threshold. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

ProtT5-XL-UniRef50 is ~11 GB on disk. GPU execution uses fp16 for the encoder and is recommended for longer sequences or repeated batches. CPU execution uses fp32 and requires ~16 GB free RAM.

- Minimum sequence length is 9 residues because the largest TextCNN kernel has width 9.
- Trained on *E. coli* solubility datasets; results reflect that expression host.
- Encoder embeddings are rounded through fp16 to match the official bio-embeddings preprocessing format; minor CPU/CUDA numerical differences can occur.

- `Set PLM_SOL_DATA`: export `PLM_SOL_DATA` to the directory containing `pretrained/model_param.t7`.
- `Missing local ProtT5-XL-UniRef50 weights`: set `PROTT5_DATA` or link `model/prot_t5_xl_uniref50`.
- `Requested CUDA device is unavailable`: pass `device="cpu"` or `device="auto"`.

## Sources & Citation

**Source**:
- https://github.com/Violet969/PLM_Sol
- https://doi.org/10.1093/bib/bbae404

**License**: MIT

**Citation**:
```bibtex
@article{zhang2024plm_sol,
  author = {Zhang, Xuechun and Hu, Xiaoxuan and Zhang, Tongtong and Yang, Ling and Liu, Chunhong and Xu, Ning and Wang, Haoyi and Sun, Wen},
  title = {{PLM\_Sol}: predicting protein solubility by benchmarking multiple protein language models with the updated {Escherichia coli} protein solubility dataset},
  journal = {Briefings in Bioinformatics},
  volume = {25},
  number = {5},
  pages = {bbae404},
  year = {2024},
  doi = {10.1093/bib/bbae404},
  url = {https://doi.org/10.1093/bib/bbae404}
}
```
