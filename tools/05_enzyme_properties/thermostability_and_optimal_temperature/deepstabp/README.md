# DeepSTABp

![DeepSTABp Banner](assets/banner.jpg)

**DeepSTABp** predicts protein melting temperature ($T_m$, °C) directly from amino-acid sequence conditioned on organism growth temperature and experimental measurement context (cell lysate vs. whole cell).

DeepSTABp encodes each protein sequence with the pretrained `Rostlab/prot_t5_xl_uniref50` transformer, averages per-residue embeddings into a 1,024-dimensional sequence representation, concatenates learned embeddings of organism growth temperature and assay context (`Lysate` or `Cell`), and passes the combined vector through a SELU + LayerNorm multi-layer perceptron trained on Meltome Atlas data.

In enzyme discovery and protein engineering, DeepSTABp enables rapid thermostability screening across mesophilic and thermophilic hosts while accounting for the systematic shift between whole-cell and lysate $T_m$ measurements.

**In ZymeKit:** This toolkit executes local DeepSTABp inference (`ProtT5-XL-UniRef50` + official `epoch=1-step=2316.ckpt` MLP weights) on a single protein sequence and returns the predicted melting temperature in degrees Celsius.

## Installation & Model Weights

```bash
./install.sh
./install.sh --check
```

Required environment variables:
- `DEEPSTABP_DATA`: directory containing the DeepSTABp checkpoint (`epoch=1-step=2316.ckpt` from `CSBiology/deepStabP`).
- `DEEPSTABP_PROTT5_DATA` (optional; falls back to `PROTT5_DATA` or sibling `../Rostlab--prot_t5_xl_uniref50`): directory containing local HuggingFace weights for `Rostlab/prot_t5_xl_uniref50`.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify deepstabp
python zymekit.py run deepstabp --example
python zymekit.py run deepstabp --file tools/enzyme_properties/thermostability_and_optimal_temperature/deepstabp/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/enzyme_properties/thermostability_and_optimal_temperature/deepstabp
python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string` | Yes | — | Single amino-acid sequence (1 to 4,096 residues). |
| `growth_temp` | `number` | No | `37.0` | Organism optimal growth temperature (°C). |
| `mt_mode` | `"Lysate"` \| `"Cell"` | No | `"Lysate"` | Measurement condition (`Lysate` or `Cell`). |
| `device` | `"cpu"` \| `"auto"` \| `"cuda"` | No | `"auto"` | Compute device for inference. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` | Model architecture identifier. |
| `inference_executed` | `boolean` | Always `true` on successful inference. |
| `device` | `string` | Resolved compute device (`"cpu"` or `"cuda"`). |
| `sequence_length` | `integer` | Length of cleaned input sequence. |
| `growth_temp_c` | `number` | Organism growth temperature used (°C). |
| `mt_mode` | `string` | Measurement condition used (`"Lysate"` or `"Cell"`). |
| `predicted_tm_c` | `number` | Predicted melting temperature (°C). |
| `unit` | `string` | Temperature unit (`"degC"`). |

## Limitations & Troubleshooting

- Requires ~6 GB VRAM on GPU (or ~8 GB RAM on CPU) for `ProtT5-XL-UniRef50`.
- Ambiguous residues `O`, `U`, `J`, `Z`, `B` are mapped to `X` prior to ProtT5 tokenization, matching the upstream DeepSTABp preprocessing.
- If `DEEPSTABP_DATA` or local ProtT5 weights are missing, the API fails cleanly without network downloads.

## Sources & Citation

**Source**:
- https://github.com/CSBiology/deepStabP
- https://doi.org/10.3390/ijms24087444

**License**: MIT

**Citation**:
```bibtex
@article{jung2023deepstabp,
  title = {{DeepSTABp}: A Deep Learning Approach for the Prediction of Thermal Protein Stability},
  author = {Jung, F. and Frey, K. and Zimmer, D. and M{\"u}hlhaus, T.},
  journal = {International Journal of Molecular Sciences},
  volume = {24},
  number = {8},
  pages = {7444},
  year = {2023},
  doi = {10.3390/ijms24087444}
}
```
