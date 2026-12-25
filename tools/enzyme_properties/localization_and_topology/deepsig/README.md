# DeepSig

![DeepSig Banner](assets/banner.jpg)

**DeepSig** (v1.2.5) is a fast, CPU-only deep-learning predictor for detecting N-terminal signal peptides, distinguishing them from N-terminal transmembrane helices, and locating signal-peptidase cleavage sites from a single protein sequence. Separate models trained for eukaryotic (`euk`), Gram-negative (`gramn`), and Gram-positive (`gramp`) organisms provide organism-tailored secretion annotation.

DeepSig inspects the first 96 N-terminal residues $\mathbf{x}_{1:96}$ using an ensemble of 20 deep convolutional neural networks (CNNs) trained to recognize the tripartite n-, h-, and c-region structure of signal peptides and output a signal-peptide probability $P(\text{SP} \mid \mathbf{x}_{1:96}) = \sigma(z)$. When a signal peptide is detected, an ensemble of 20 conditional random fields (`biocrf-static`) decodes the most probable per-residue state sequence to pinpoint the cleavage site:

$$
\mathbf{y}^* = \arg\max_{\mathbf{y}} \log P(\mathbf{y} \mid \mathbf{x}_{1:96})
$$

In enzyme discovery and engineering, DeepSig is used to screen candidate enzymes for native N-terminal signal peptides, separate secreted biocatalysts from membrane-anchored proteins, and estimate cleavage positions for mature-chain expression constructs without requiring GPU resources.

**In ZymeKit:** This wrapper runs the CPU-only DeepSig v1.2.5 20-CNN and 20-CRF ensemble (`operation="predict"`) for `euk`, `gramn`, or `gramp` organisms on a single protein sequence. It also supports offline auditing of interval coverage in archived DeepSig JSON feature exports (`operation="inspect_report"`).

## Installation & Model Weights

Use the TensorFlow 2.15 CPU runtime (`prediction-restored`) and export `DEEPSIG_DATA`:

```bash
./install.sh --check
```

Set `DEEPSIG_DATA` to the DeepSig deployment directory containing `upstream/deepsig`, `upstream/models/{cnn,dnn,crf}`, and `upstream/tools/biocrf-static`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run deepsig --example
python zymekit.py run deepsig --file tools/enzyme_properties/localization_and_topology/deepsig/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/localization_and_topology/deepsig
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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
- Uses only the first 96 N-terminal residues for classification, matching original DeepSig.
- Does not distinguish Sec/Tat/lipoprotein subtypes.

- If `DEEPSIG_DATA is not configured` is raised, export `DEEPSIG_DATA=/path/to/model_weights`.
- Explicit `device="cuda"` fails as expected because DeepSig is CPU-only.

## Sources & Citation

**Source**:
- https://github.com/BolognaBiocomp/deepsig
- https://doi.org/10.1093/bioinformatics/btx818

**License**: GNU GPL version 3

**Citation**:
```bibtex
@article{savojardo2018deepsig,
  author = {Savojardo, Castrense and Martelli, Pier Luigi and Fariselli, Piero and Casadio, Rita},
  title = {{DeepSig}: deep learning improves signal peptide detection in proteins},
  journal = {Bioinformatics},
  volume = {34},
  number = {10},
  pages = {1690--1696},
  year = {2018},
  doi = {10.1093/bioinformatics/btx818},
  url = {https://doi.org/10.1093/bioinformatics/btx818}
}
```
