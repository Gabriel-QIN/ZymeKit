# ProTrek

Compute a whole-record ProTrek embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. Original repository: <https://github.com/westlake-repl/ProTrek>.

## What It Does

ProTrek is a tri-modal protein language model that aligns protein sequence, 3D structure, and natural-language function encoders into a shared unit-normalized embedding space via contrastive learning. Its sequence branch enables fast representation-based homology comparison and cross-modal retrieval without running costly alignments or external servers.

This toolkit compares two protein sequences using the trained ProTrek sequence branch—returning cosine similarity and an optional temperature-scaled score—and also supports `embedding`, `tokenize`, `differences`, and `alignment_summary`.

**Scientific use cases:**

Evaluate pairwise similarity between protein records in ProTrek's contrastive sequence space, extract 1024-dimensional unit-normalized embeddings, or inspect tokenization and literal sequence differences locally.

- **Inputs:** `sequence_a`, `sequence_b`, `scale_by_temperature`, `task`, `device`, `checkpoint`.

## How It Works

The first token of the final encoder layer passes through the checkpoint's trained linear projection and L2 normalization to produce a 1024-dimensional unit vector. The dot product of two normalized embeddings yields the unscaled cosine similarity, which can optionally be scaled by the model's learned temperature.

### Mathematical formulation

ProTrek aligns protein sequence ($e_q$), protein structure ($e_s$), and natural-language function ($e_t$) encoders in a shared unit-normalized embedding space using a symmetric tri-modal InfoNCE contrastive loss. For a mini-batch of $B$ paired items $(u_i, v_i)$ from any two modalities with temperature $\tau$:

$$\mathcal{L}_{u \leftrightarrow v} = -\frac{1}{2B}\sum_{i=1}^{B} \left[ \log \frac{\exp\!\left(\langle e(u_i), e(v_i) \rangle / \tau\right)}{\sum_{j=1}^{B} \exp\!\left(\langle e(u_i), e(v_j) \rangle / \tau\right)} + \log \frac{\exp\!\left(\langle e(v_i), e(u_i) \rangle / \tau\right)}{\sum_{j=1}^{B} \exp\!\left(\langle e(v_i), e(u_j) \rangle / \tau\right)} \right].$$

Retrieval ranks candidates by cosine similarity $s(u, v) = \langle \hat{e}(u), \hat{e}(v) \rangle$ in the shared space.

- **Original repository**: [westlake-repl/ProTrek](https://github.com/westlake-repl/ProTrek)

ProTrek is a tri-modal contrastive protein language model aligning sequence, structure, and text representations. Similarity is scored with temperature-scaled cosine similarity:

$$s(\mathbf{u}, \mathbf{v}) = \frac{1}{\tau} \cdot \frac{\mathbf{u}\cdot \mathbf{v}}{\|\mathbf{u}\|\|\mathbf{v}\|}$$

## Installation & Model Weights

On Linux x86-64, point the tool at a trusted local copy of [westlake-repl/ProTrek_35M](https://huggingface.co/westlake-repl/ProTrek_35M). Use a separate directory for each checkpoint. Run from this toolkit directory.

```bash
export PROTREK_DATA="/path/to/ProTrek_35M"
PYTHON_BIN=python bash install.sh --check
python example.py
```

The check runs the tests in the selected environment. For a new installation, set `HTTPS_PROXY` for package downloads and run `bash install.sh`. It installs [requirements.txt](requirements.txt) in the Conda prefix `$TOOL_PREFIX` or `$HOME/.conda/envs/enzyme-protrek`. Activate that prefix before using Python. Weights are never downloaded by the adapter.

All checks use `$TOOL_PREFIX/bin/python` when `TOOL_PREFIX` is set. Relative prefixes start in the calling directory. A missing interpreter fails the check even if `PYTHON_BIN` is available. Running `bash install.sh` reuses the selected prefix without a proxy when its pinned packages match. For offline setup, set `CONDA_OFFLINE=true` and point `PIP_FIND_LINKS` at a local wheel directory for any missing packages.

### Model Weights & Assets

The default MCP profile uses `ProTrek_35M.pt` and `esm2_t12_35M_UR50D/`. Standalone Python also accepts `ProTrek_650M.pt` and `esm2_t33_650M_UR50D/` in a separate directory. Keep the original sequence tokenizer and configuration there. The adapter reads the learned temperature and first encoder branch.

The tested default weight file has SHA-256 `4a6e1e6d3be3da196e80e7dc5447c470badf903a5df3e53de27bbe04bc09c76b`. Check its digest with `sha256sum`. The default directory is `data/` next to [api.py](api.py) when `PROTREK_DATA` is unset. The process caches one checkpoint by resolved directory and execution device. Switching devices replaces the cached model. Restart after replacing files in place.

### Optional local index verification

For the [pinned SwissProt release](https://huggingface.co/datasets/westlake-repl/faiss_index/tree/897d3661620e991653bba48cc2dac12bc54fa5e1/SwissProt/ProTrek_650M_UniRef50), the Python-only diagnostic `inspect_index(track: str, directory: str | Path | None = None) -> dict` verifies the published SHA-256 digests of an index and its ID table before deserialization. It checks the number of nonempty ID rows, vector count, training flag and dimension. No database queries or encoder calls are made. IDs and filesystem paths are excluded from the result. This diagnostic accepts a trusted local directory in Python only. MCP takes no such path.

Use an existing environment with `faiss-cpu==1.15.1` or install this optional dependency with `python -m pip install faiss-cpu==1.15.1`. It is unnecessary for the four sequence API tasks. Set `PROTREK_INDEX_DATA` to the parent of the `sequence` and `structure` directories or provide that directory as the second Python argument. Each track needs `<track>.index` and `ids.tsv`.

```bash
export PROTREK_INDEX_DATA="/path/to/SwissProt/ProTrek_650M_UniRef50"
PYTHON_BIN=python bash install.sh --check-index sequence
PYTHON_BIN=python bash install.sh --check-index structure
```

Each invocation reads the full archive. The sequence track contains 569,792 vectors and the structure track contains 545,889. Both have 1,024 components. The result includes `track`, `revision`, `vectors`, `id_rows`, `dimensions`, `index_sha256`, `ids_sha256` and `faiss`. Both `search_executed` and `inference_executed` are false. Other revisions fail the digest check. Allow several GiB of host memory per index.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("protrek", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run protrek --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/protein_representation/protrek
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence_a` | `string` | Yes | `—` |  |
| `sequence_b` | `string | null` | No | `None` |  |
| `scale_by_temperature` | `boolean` | No | `True` |  |
| `task` | `string` | No | `'similarity'` | Use one record for tokenize or embedding. Use two records for similarity or differences. Use alignment_summary for two rows of equal width. A gap is -. |
| `device` | `string` | No | `'cpu'` | Choose the encoder device for embedding or similarity. Leave cpu for all other tasks. |
| `checkpoint` | `string` | No | `'default'` | Use the default local ProTrek directory or select a specific size. No network fallback. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** The CPU checks used Python 3.11.17, PyTorch 2.11.0 and Transformers 4.57.6. Peak memory depends on the checkpoint and input lengths. No GPU is required.

The bundled pair was also checked with ProTrek 35M on an NVIDIA A100 80 GB PCIe using PyTorch 2.11.0 with CUDA 12.8. The CPU and CUDA cosines agreed within an absolute tolerance of `1e-5`. To repeat the [device check](test_api.py), run `python -c "from test_api import test_pair_device; test_pair_device()"` in this directory. On a CPU-only host it checks automatic CPU selection and explicit CUDA rejection.

Only the sequence branch is evaluated. A scaled dot product is not a probability or a functional annotation. Pairwise tasks take two existing records. Differences are descriptive only. The tool does not generate variants, estimate their effects or search a database.

**Troubleshooting:**

Keep the original checkpoint filename and matching encoder configuration. A plain ESM-2 checkpoint lacks the trained projection. If loading fails, check the directory and the installed versions with `bash install.sh --check`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/westlake-repl/ProTrek
- https://huggingface.co/westlake-repl/ProTrek_35M
- https://huggingface.co/westlake-repl/ProTrek_650M
- https://huggingface.co/datasets/westlake-repl/faiss_index/tree/897d3661620e991653bba48cc2dac12bc54fa5e1/SwissProt/ProTrek_650M_UniRef50
```

### License

```yaml
software: MIT
weights: MIT (model card)
data: No database required for the sequence API. The optional index card declares MIT. Check SwissProt terms separately.
index_reference: https://huggingface.co/datasets/westlake-repl/faiss_index/tree/897d3661620e991653bba48cc2dac12bc54fa5e1/SwissProt/ProTrek_650M_UniRef50
reference: https://huggingface.co/westlake-repl/ProTrek_35M
redistribution: Check original notices before sharing any weights.
```

### Citation

```bibtex
@misc{protrek,
  title = {ProTrek},
  howpublished = {\url{https://github.com/westlake-repl/ProTrek}}
}
```
