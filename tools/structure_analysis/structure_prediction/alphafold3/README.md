# AlphaFold 3

![AlphaFold 3 Banner](assets/banner.jpg)

**AlphaFold 3** is a unified all-atom deep-learning framework for jointly predicting three-dimensional structures of biomolecular complexes containing proteins, DNA, RNA, small-molecule ligands, post-translational modifications, and metal ions. By generating atomic coordinates directly across heterogeneous molecular entities, it substantially improves accuracy on protein–ligand, protein–nucleic acid, and protein–ion interfaces.

AlphaFold 3 replaces the MSA-heavy Evoformer with a streamlined Pairformer stack that focuses computation on single and pairwise chemical and structural relationships across all molecular entities (with optional MSA and template inputs). Those representations condition an all-atom diffusion module that iteratively denoises atomic coordinates directly from isotropic Gaussian noise without hand-crafted torsion parameterizations. Local confidence is reported as per-atom pLDDT and summarized across the four official AF3 confidence bands:

$$
\overline{\mathrm{pLDDT}} = \frac{1}{N_{\mathrm{atoms}}} \sum_{a=1}^{N_{\mathrm{atoms}}} \mathrm{pLDDT}_a
$$

In enzyme discovery and engineering, AlphaFold 3 is used to model enzyme–substrate, cofactor, nucleic-acid, and metal-ion complexes jointly, evaluate multimeric enzyme assemblies, and audit domain- and chain-level structural confidence prior to downstream mechanistic analysis or mutagenesis.

**In ZymeKit:** This wrapper runs local AlphaFold 3 (`run_alphafold.py`) with `operation="predict"` from a single protein `sequence`, an AlphaFold 3 dialect `sequences` list, or an `input_json_path` (`run_data_pipeline=False` by default for offline inference) to return `cif_path` and `summary_confidences`, or groups per-atom `atom_plddts` into official AF3 confidence bands (`high`, `medium`, `low`, `disordered`) and per-chain means with `operation="confidence"`.

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `alphafold3` package metadata and `run_alphafold.py`).
- **Model weights**: `af3.bin` (non-commercial Google AlphaFold 3 Model Parameters Terms of Use).
- **Key env vars**: `TOOL_PREFIX`, `AF3_MODEL_DIR`, `AF3_DB_DIR`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run alphafold3 --example
python zymekit.py run alphafold3 --file tools/structure_analysis/structure_prediction/alphafold3/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_prediction/alphafold3
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

### Inputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string (predict, confidence)` | No | `predict` | Operation to run: 'predict' for AlphaFold 3 structure prediction, or 'confidence' for atom pLDDT category counting. |
| `sequence` | `string` | No | — | Single protein chain amino acid sequence (for operation='predict'). |
| `sequences` | `array` | No | — | AlphaFold 3 dialect sequences list (for operation='predict'). |
| `input_json_path` | `string` | No | — | Path to an existing AlphaFold 3 input JSON file (for operation='predict'). |
| `name` | `string` | No | `af3_prediction` | Job name for prediction outputs. |
| `model_seeds` | `array` | No | — | Random seeds for AlphaFold 3 inference (default [1]). |
| `output_dir` | `string` | No | — | Optional directory to write AlphaFold 3 prediction files. |
| `run_data_pipeline` | `boolean` | No | `False` | Run MSA/template search pipeline (requires configured databases). Defaults to false for offline inference. |
| `model_dir` | `string` | No | — | Directory containing af3.bin model weights. |
| `db_dir` | `string` | No | — | Directory containing AlphaFold 3 genetic databases. |
| `runner_path` | `string` | No | — | Path to run_alphafold.py. |
| `flash_attention_implementation` | `string (triton, cudnn, xla)` | No | `xla` |  |
| `atom_plddts` | `array` | No | — |  |
| `atom_chain_ids` | `array` | No | — |  |
| `by_chain` | `boolean` | No | `True` |  |
| `device` | `string (cpu, cuda, auto)` | No | `auto` | Device for inference or confidence reductions. |

### Outputs

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` |  |
| `name` | `string` |  |
| `run_data_pipeline` | `boolean` |  |
| `model_dir` | `string` |  |
| `output_dir` | `string / null` |  |
| `cif_path` | `string / null` |  |
| `cif_length` | `integer` |  |
| `summary_confidences` | `object / null` |  |
| `atoms` | `integer / null` |  |
| `mean_plddt` | `number / null` |  |
| `categories` | `object` |  |
| `chains` | `array` |  |
| `device` | `string` |  |

## Limitations & Troubleshooting

- Model weights (`af3.bin`) require separate agreement to Google's non-commercial terms and are not redistributed.
- Full prediction with `run_data_pipeline=true` requires large local genetic databases.
- GPU with substantial VRAM is strongly recommended for diffusion inference.

## Sources & Citation

**Source**:
- https://github.com/google-deepmind/alphafold3
- https://doi.org/10.1038/s41586-024-07487-w

**License**: CC-BY-NC-SA-4.0

**Citation**:
```bibtex
@article{abramson2024accurate,
  author = {Abramson, Josh and Adler, Jonas and Dunger, Jack and others},
  title = {Accurate structure prediction of biomolecular interactions with {AlphaFold} 3},
  journal = {Nature},
  year = {2024},
  volume = {630},
  pages = {493--500},
  doi = {10.1038/s41586-024-07487-w}
}
```
