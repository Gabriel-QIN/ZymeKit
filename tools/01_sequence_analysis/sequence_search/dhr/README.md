# DHR

![DHR Banner](assets/banner.jpg)

**DHR** is a bi-encoder protein language model for fast remote homology retrieval, including twilight-zone (<20% sequence identity) homologs that escape standard sequence alignment methods.

DHR fine-tunes two separate ESM-2 (12-layer, 480-dim) encoders:
- A **query encoder** (`dhr_qencoder.pt`) that maps query sequences to unnormalized 480-dimensional layer-12 CLS embeddings.
- A **target/candidate encoder** (`dhr_cencoder.pt`) that maps database sequences to the same inner-product space.

Similarity between a query embedding $q$ and target embedding $c$ is scored by exact inner product:

$$s(q, c) = q^\top c.$$

## Installation & Model Weights
- **Conda environment**: `multievolve` (`$MULTIEVOLVE_ENV`), providing `torch 2.6.0+cu124`, `fair-esm 2.0.0`, and `numpy 1.26.4`.
- **Model weights**: set `DHR_DATA` to the directory containing `dhr_qencoder.pt` (134 MB) and `dhr_cencoder.pt` (134 MB).
- **Environment variable**: Set `DHR_DATA` (or pass `model_dir`) to override the weights directory.

## Quickstart

```bash
cd tools/sequence_analysis/sequence_search/dhr
CUDA_VISIBLE_DEVICES=0 "$MULTIEVOLVE_ENV/bin/python" api.py < examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["results"])
```

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `queries` | `dict/list/str` | Yes (for `search`) | — | Query sequence(s) as dict, list, FASTA text, or FASTA path. |
| `targets` | `dict/list/str` | Yes (for `search`) | — | Target/candidate sequence(s) in the same formats. |
| `mode` | `string` | No | `search` | `"search"` for inner-product retrieval or `"embed"` for embeddings only. |
| `top_k` | `integer` | No | `10` | Maximum number of ranked hits returned per query. |
| `batch_size` | `integer` | No | `8` | Sequences per encoder forward pass. |
| `device` | `string` | No | `auto` | Execution device (`cpu`, `cuda`, or `auto`). |
| `model_dir` | `string` | No | — | Override directory holding `dhr_qencoder.pt` and `dhr_cencoder.pt`. |
| `include_embeddings` | `boolean` | No | `false` | Include raw 480-dim vectors in `search` output. |

## Limitations & Troubleshooting
- Maximum sequence length is 1022 residues (ESM-2 positional limit).
- Performs exact inner-product search over the supplied target sequences; a prebuilt genome-scale vector index is not bundled.
- Do not substitute cosine similarity when ranking hits; DHR is trained with unnormalized inner-product scores (cosine similarity is reported as auxiliary metadata only).

## Sources & Citation
- **Paper**: Hong et al., *Dense Homolog Retriever: Fast and Accurate Remote Homolog Detection* (2024).
- **License**: Apache-2.0 / MIT (verify upstream checkpoint terms).
