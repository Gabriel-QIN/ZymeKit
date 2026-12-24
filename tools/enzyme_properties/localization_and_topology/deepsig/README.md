# DeepSig

## What It Does

DeepSig v1.2.5 predicts N-terminal signal peptides, transmembrane regions, and cleavage sites from a single protein sequence using the released CPU-only 20-CNN and 20-CRF ensemble for `euk`, `gramn`, or `gramp` source organisms. It also preserves `operation="inspect_report"` for auditing archived DeepSig JSON feature exports.

- Screening candidate enzymes for native N-terminal signal peptides.
- Estimating cleavage positions prior to mature-chain construct design.
- Auditing interval coverage in archived DeepSig JSON exports.

## How It Works

DeepSig (Savojardo et al., *Bioinformatics* 2018) combines deep convolutional neural networks on the first 96 N-terminal residues with conditional random fields (`biocrf-static`) for cleavage-site decoding.

A deep CNN encodes the first 96 N-terminal residues to produce a signal-peptide probability $P(\text{SP} \mid \mathbf{x}_{1:96}) = \sigma(z)$, and a CRF (`biocrf-static`) decodes the optimal cleavage-site state path:

$$
\mathbf{y}^* = \arg\max_{\mathbf{y}} \log P(\mathbf{y} \mid \mathbf{x}_{1:96})
$$

**Upstream repository:** [https://github.com/BolognaBiocomp/deepsig](https://github.com/BolognaBiocomp/deepsig)

## Installation & Model Weights

Use the TensorFlow 2.15 CPU runtime (`prediction-restored`) and export `DEEPSIG_DATA`:

```bash
./install.sh --check
```

Set `DEEPSIG_DATA` to the DeepSig deployment directory containing `upstream/deepsig`, `upstream/models/{cnn,dnn,crf}`, and `upstream/tools/biocrf-static`.

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/DeepSig`

## Quickstart

Run `deepsig` through the unified `zyme_tools` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zyme_tools
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/localization_and_topology/deepsig/examples/request.json").read_text()) if Path("tools/enzyme_properties/localization_and_topology/deepsig/examples/request.json").exists() else {}
result = zyme_tools.run("deepsig", **request)
```

```bash
# Unified CLI (from repository root)
python3 zyme_tools.py run deepsig --input tools/enzyme_properties/localization_and_topology/deepsig/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run DeepSig inference ('predict') or validate an existing feature export ('inspect_report'). |
| `sequence` | `string \| null` | No | `null` | Single protein amino-acid sequence (at least 10 residues). |
| `organism` | `euk` \| `gramn` \| `gramp` | No | `"euk"` | Source organism model set: eukaryotic (euk), Gram-negative (gramn), or Gram-positive (gramp). |
| `threads` | `integer` | No | `2` | CPU thread count for TensorFlow and biocrf-static. |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | DeepSig is CPU-only; explicit 'cuda' returns an error, 'auto' selects CPU. |
| `report` | `string \| null` | No | `null` | For operation='inspect_report': JSON array with sequence.length and features. |
| `require_partition` | `boolean` | No | `false` | For operation='inspect_report': require features to cover every offset exactly once. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

CPU-only deployment using TensorFlow 2.15 CPU, Keras 2.15, NumPy 1.26, Biopython, and the bundled `biocrf-static` binary.

- CPU-only; CUDA is intentionally unsupported.
- Uses only the first 96 N-terminal residues for classification, matching upstream DeepSig.
- Does not distinguish Sec/Tat/lipoprotein subtypes.

- If `DEEPSIG_DATA is not configured` is raised, export `DEEPSIG_DATA=/data2026/public/ZymeScientist/models/active/DeepSig`.
- Explicit `device="cuda"` fails as expected because DeepSig is CPU-only.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/BolognaBiocomp/deepsig
- https://github.com/BolognaBiocomp/deepsig/blob/727941b1b0caad580de47c17caabcf0354afcc84/LICENSE
- https://doi.org/10.1093/bioinformatics/btx818
```

### License

```yaml
data: unverified
redistribution: The repository includes the GNU GPL version 3. Follow its notice and
  corresponding-source obligations when distributing covered software. Verify the
  native component, trained models and data under their respective terms.
reference: https://github.com/BolognaBiocomp/deepsig/blob/727941b1b0caad580de47c17caabcf0354afcc84/LICENSE
software: GNU GPL version 3
weights: unverified
```

### Citation

```bibtex
@misc{deepsig,
  title = {DeepSig},
  howpublished = {\url{https://github.com/BolognaBiocomp/deepsig}}
}
```
