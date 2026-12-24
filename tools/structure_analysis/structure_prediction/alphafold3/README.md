# AlphaFold 3

Predicts all-atom biomolecular complex structures (proteins, nucleic acids, ligands, ions) with AlphaFold 3 or summarizes per-atom pLDDT confidence categories.

![AlphaFold 3 Banner](assets/banner.jpg)

## What It Does

**AlphaFold 3** is a unified all-atom deep-learning framework that jointly predicts 3D structures of biomolecular complexes containing proteins, DNA, RNA, small-molecule ligands, post-translational modifications, and metal ions. By moving beyond protein-only frames to direct all-atom coordinate generation, it substantially improves accuracy on protein–ligand and protein–nucleic acid interfaces, making it well suited for modeling enzyme–substrate, cofactor, and multimer assemblies.

**Supported operations in ZymeKit:**
- `operation='predict'`: runs AlphaFold 3 from a single sequence, AF3 dialect `sequences` list, or `input_json_path`, returning the predicted mmCIF structure and `summary_confidences`.
- `operation='confidence'`: summarizes per-atom `atom_plddts` (with optional `atom_chain_ids`) into official AF3 confidence bands (`high`, `medium`, `low`, `disordered`) and per-chain means.

**Scientific use cases:**
1. Joint modeling of enzyme–substrate, protein–DNA/RNA, and protein–ion complexes.
2. Offline ranking and domain-level confidence auditing of predicted mmCIF complexes.
3. Comparing per-chain stability across multimeric assemblies using official AF3 pLDDT bands (≥90, 70–90, 50–70, <50).

- **Inputs**: A single sequence, AF3 dialect `sequences` list, or `input_json_path` for `operation='predict'`; or `atom_plddts` with optional `atom_chain_ids` for `operation='confidence'`.
- **Outputs**: Predicted mmCIF structure (`cif_path`), `summary_confidences`, or official AF3 confidence category counts (`high`, `medium`, `low`, `disordered`) and per-chain means.

## How It Works

AlphaFold 3 replaces AlphaFold 2's MSA-heavy Evoformer with a streamlined **Pairformer** stack that focuses computation on pairwise chemical and structural relationships across all molecular entities. Those representations condition an all-atom **diffusion module** that iteratively denoises atomic coordinates directly from isotropic Gaussian noise, naturally handling arbitrary ligands, ions, and covalent modifications without hand-crafted torsion parameterizations. Confidence is reported as per-atom pLDDT, summarized via its mean and partitioned into the four official AF3 bands:

$$
\overline{\mathrm{pLDDT}} = \frac{1}{N_{\mathrm{atoms}}} \sum_{a=1}^{N_{\mathrm{atoms}}} \mathrm{pLDDT}_a
$$

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `alphafold3` package metadata and `run_alphafold.py`).
- **Model weights**: `af3.bin` (non-commercial Google AlphaFold 3 Model Parameters Terms of Use).
- **Key env vars**: `TOOL_PREFIX`, `AF3_MODEL_DIR`, `AF3_DB_DIR`.

## Quickstart

### Python (`zymekit`)

```python
from zymekit import run_tool

result = run_tool("alphafold3", {"operation": "confidence", "by_chain": true, "device": "cpu"})
print(result)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run alphafold3 --args '{"operation": "confidence", "by_chain": true, "device": "cpu"}'
```

### Standalone `api.py`

```python
from api import run

result = run(**{"operation": "confidence", "by_chain": true, "device": "cpu"})
print(result)
```

See [`example.ipynb`](example.ipynb) for an executable walkthrough including PyMOL structure visualization.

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

## Sources, License, and Citation

### Sources

```yaml
references:
  - https://github.com/google-deepmind/alphafold3
  - https://github.com/google-deepmind/alphafold3/tree/2ffe43f574436e6473bf3ab1c0c61c040edc59fd
  - https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/docs/installation.md#obtaining-genetic-databases
  - https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/README.md#mirrored-and-reference-databases
  - https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/LICENSE
  - https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/WEIGHTS_TERMS_OF_USE.md
  - https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/WEIGHTS_PROHIBITED_USE_POLICY.md
  - https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/OUTPUT_TERMS_OF_USE.md
  - https://doi.org/10.1038/s41586-024-07487-w
upstream_images:
  header: https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/docs/header.jpg
```

### License

```yaml
software: CC-BY-NC-SA-4.0
reference: https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/LICENSE
software_reference: '3.0.0'
commit: 2ffe43f574436e6473bf3ab1c0c61c040edc59fd
weights: Separate Google AlphaFold 3 Model Parameters Terms of Use for qualifying non-commercial uses.
weights_reference: https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/WEIGHTS_TERMS_OF_USE.md
prohibited_use: https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/WEIGHTS_PROHIBITED_USE_POLICY.md
outputs: https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/OUTPUT_TERMS_OF_USE.md
data: Individual database terms apply to each release and any modified collection.
data_reference: https://github.com/google-deepmind/alphafold3/blob/2ffe43f574436e6473bf3ab1c0c61c040edc59fd/README.md#mirrored-and-reference-databases
redistribution: Preserve attribution, noncommercial and share-alike terms for the source. No public distribution of Google model parameters. Internal sharing is subject to the model terms. Review output restrictions separately.
artwork: No separate image grant was identified in this release. Review rights before republishing artwork or logos.
```

### Citation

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

@software{alphafold3,
  title = {{AlphaFold} 3},
  author = {{Google DeepMind}},
  version = {3.0.0},
  year = {2024},
  url = {https://github.com/google-deepmind/alphafold3/tree/2ffe43f574436e6473bf3ab1c0c61c040edc59fd}
}
```
