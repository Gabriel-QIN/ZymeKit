# VenusREM

![VenusREM Banner](assets/banner.jpg)

**VenusREM** is a retrieval-enhanced zero-shot protein mutation effect predictor that fuses structure-conditioned protein language model logits (`ProSST-2048`) with homologous sequence alignment distributions.

Given a 3D PDB structure, VenusREM quantizes the local structural microenvironment of each residue into discrete structural tokens using the ProSST GVP AutoGraphEncoder (`AE.pt` + `2048.joblib`), evaluates sequence-structure log-likelihoods with `AI4Protein/ProSST-2048`, and linearly fuses them with log-softmax column frequencies retrieved from aligned homologous sequences:

$$\text{logits}_{\text{VenusREM}} = (1 - \alpha)\,\text{logits}_{\text{ProSST-2048}} + \alpha\,\text{logits}_{\text{MSA}}$$

In enzyme engineering, VenusREM ranks single and multi-point substitutions prior to wet-lab screening, combining 3D active-site geometry with evolutionary conservation.

**In ZymeKit:** Executes local structure quantization, `ProSST-2048` masked-LM inference, and optional MSA retrieval logits fusion (`api.py` and `schema.json`).

## Installation & Model Weights

Install Python dependencies into a dedicated Conda environment:

```bash
chmod +x install.sh
./install.sh
./install.sh --check
```

Download `AI4Protein/ProSST-2048` and the `2048.joblib` / `AE.pt` quantizer assets into a local directory and set `VENUSREM_DATA`:

```bash
export VENUSREM_DATA=/path/to/VenusREM
```

Expected layout under `VENUSREM_DATA`:
- `ProSST-2048/` (`config.json`, `model.safetensors`, `configuration_prosst.py`, `modeling_prosst.py`, tokenizer files)
- `quantizer/` (`AE.pt`, `2048.joblib`)

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify venusrem
python zymekit.py run venusrem --example
python zymekit.py run venusrem --file tools/protein_engineering/mutation_effects/venusrem/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["predictions"])
```

```bash
cd tools/protein_engineering/mutation_effects/venusrem
VENUSREM_DATA=/path/to/VenusREM python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | string | Yes | — | Path to input PDB structure file. |
| `mutations` | array[string] | Yes | — | 1-indexed single or multi-point mutations (e.g. `["P19S", "P19S:E24D"]`). |
| `chain` | string | No | `"A"` | Chain identifier in the PDB structure. |
| `msa_path` | string | No | `null` | Optional path to aligned homologous sequences (FASTA/A2M/A3M). |
| `homologous_sequences` | array[string] | No | `null` | Optional inline aligned homologous sequences. |
| `alpha` | number | No | `0.7` | Retrieval logits fusion weight in `[0.0, 1.0]`. |
| `model_path` | string | No | `null` | Optional explicit path to local ProSST-2048 directory. |
| `device` | string | No | `"auto"` | Compute device (`"auto"`, `"cuda"`, or `"cpu"`). |

| Output Field | Type | Description |
|---|---|---|
| `tool` | string | Toolkit identifier (`"venusrem"`). |
| `model` | string | Resolved model label (`"VenusREM (ProSST-2048)"`). |
| `structure_vocab_size` | integer | Structure quantizer codebook size (`2048`). |
| `retrieval_used` | boolean | Whether homologous alignment logits fusion was applied. |
| `predictions` | array[object] | Per-mutation `{mutation, venusrem_score, prosst_plm_score, num_substitutions}`. |

## Limitations & Troubleshooting

- Requires local `ProSST-2048` weights and matching `2048.joblib` + `AE.pt` quantizer files; missing assets fail cleanly without network fallback.
- GPU acceleration is recommended for long enzyme structures; CPU is supported for short structures.
- Aligned homologous sequences in `msa_path` must match the target PDB chain length after stripping lowercase insertion columns.

## Sources & Citation

**Source**:
- https://github.com/ai4protein/VenusREM
- https://huggingface.co/AI4Protein/ProSST-2048
- https://doi.org/10.1093/bioinformatics/btaf211

**License**: MIT

**Citation**:
```bibtex
@article{tan2025venusrem,
  title = {From high-throughput evaluation to wet-lab studies: advancing mutation effect prediction with a retrieval-enhanced model},
  author = {Tan, Yang and Wang, Ruilin and Wu, Banghao and Hong, Liang and Zhou, Bingxin},
  journal = {Bioinformatics},
  year = {2025},
  volume = {41},
  number = {Supplement_1},
  pages = {i401--i409},
  doi = {10.1093/bioinformatics/btaf211}
}
```
