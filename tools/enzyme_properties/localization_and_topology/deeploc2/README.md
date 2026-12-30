# DeepLoc 2.1

**DeepLoc 2.1** predicts eukaryotic protein subcellular localization, membrane association type, and sorting signals directly from amino-acid sequence using pretrained protein language models.

DeepLoc 2.1 extracts per-residue representations from ESM-1b (`Fast`) or ProtT5 (`Accurate`) and applies attention pooling with multi-label classification heads across ten subcellular compartments, sorting signals, and membrane association classes.

In enzyme discovery and metabolic engineering, DeepLoc 2.1 helps verify compartmentalization (cytosol, mitochondrion, peroxisome, endoplasmic reticulum, extracellular secretion) and detect targeting signals before heterologous expression.

**In ZymeKit:** This wrapper invokes a locally installed, DTU-licensed `deeploc2` CLI on one protein sequence and returns predicted localizations, sorting signals, membrane types, and per-class probabilities. If the licensed backend is absent, the wrapper fails cleanly without fabricating output or making remote calls.

## Installation & Model Weights

DeepLoc 2.1 is **license-gated** by DTU Health Tech and is not publicly downloadable from PyPI or GitHub.

1. Academic users: request the software archive (`DeepLoc-2.1.0.tar.gz`) using an institutional email at https://services.healthtech.dtu.dk/services/DeepLoc-2.1/.
2. Commercial users: contact `health-software@dtu.dk` for a commercial license.
3. Install into a dedicated Conda environment:

```bash
conda create -y -n deeploc2 python=3.10 pip
conda activate deeploc2
pip install /path/to/DeepLoc-2.1.0.tar.gz
./install.sh --check
```

Optional environment variable:
- `DEEPLOC2_BIN`: absolute path to the `deeploc2` CLI executable if it is not on `PATH`.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify deeploc2
python zymekit.py run deeploc2 --example
python zymekit.py run deeploc2 --file tools/enzyme_properties/localization_and_topology/deeploc2/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/enzyme_properties/localization_and_topology/deeploc2
python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string` | Yes | — | Single amino-acid sequence (1 to 6,000 residues). |
| `model` | `"Fast"` \| `"Accurate"` | No | `"Fast"` | DeepLoc 2.1 model preset. |
| `device` | `"cpu"` \| `"cuda"` \| `"auto"` | No | `"auto"` | Compute device for inference. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` | Model name and preset executed. |
| `inference_executed` | `boolean` | Always `true` on successful execution. |
| `device` | `string` | Resolved execution device (`"cpu"` or `"cuda"`). |
| `sequence_length` | `integer` | Length of cleaned input sequence. |
| `localizations` | `array<string>` | Predicted subcellular localization labels. |
| `signals` | `array<string>` | Predicted sorting signals. |
| `membrane_types` | `array<string>` | Predicted membrane association classes. |
| `probabilities` | `object` | Per-class prediction probabilities. |

## Limitations & Troubleshooting

- **License requirement (BLOCKED without DTU license):** Local weights and package installation require an official DTU Health Tech academic or commercial release.
- Single-sequence input only; no hosted webserver fallback.

## Sources & Citation

**Source**:
- https://services.healthtech.dtu.dk/services/DeepLoc-2.1/
- https://doi.org/10.1093/nar/gkae408

**License**: DTU End-User Software License Agreement (academic registration or commercial license required)

**Citation**:
```bibtex
@article{odum2024deeploc,
  title = {{DeepLoc 2.1}: multi-label membrane protein type prediction using protein language models},
  author = {{\O}dum, M. T. and Teufel, F. and Thumuluri, V. and Almagro Armenteros, J. J. and Johansen, A. R. and Winther, O. and Nielsen, H.},
  journal = {Nucleic Acids Research},
  volume = {52},
  number = {W1},
  pages = {W215--W220},
  year = {2024},
  doi = {10.1093/nar/gkae408}
}
```
