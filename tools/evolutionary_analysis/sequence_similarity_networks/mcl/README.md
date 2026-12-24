# MCL

Cluster a supplied undirected graph by its edge weights.

## What It Does

The Markov Cluster Algorithm (MCL) is a fast, scalable unsupervised graph-clustering method widely used to partition sequence similarity networks and homology graphs into cohesive protein families. By simulating random walks across a weighted graph, MCL naturally amplifies dense intra-family clusters while pruning sparse inter-cluster bridges.

This toolkit clusters a supplied undirected weighted adjacency matrix with MCL and returns cluster assignments mapped back to the original input row order.

Partition weighted similarity graphs into putative protein families, explore how inflation parameters affect cluster granularity, or verify that disconnected components remain separated.

## How It Works

MCL alternates expansion (squaring or powering the column-stochastic transition matrix to let random walks traverse longer paths) with inflation (elementwise exponentiation followed by column renormalization to sharpen cluster boundaries). The installed Python library extracts discrete clusters from the attractors of the converged matrix.

### Markov Cluster (MCL) iteration

Given a column-stochastic transition matrix $M$ derived from a weighted graph, MCL alternates **expansion** (matrix power $e$) and **inflation** (elementwise power $r > 1$ followed by column renormalization) until convergence:

$$M^{(t+1)} = \Gamma_r\!\left(\bigl(M^{(t)}\bigr)^e\right), \qquad \bigl(\Gamma_r(A)\bigr)_{ij} = \frac{A_{ij}^r}{\sum_{k} A_{kj}^r}$$

## Installation & Model Weights

On Linux x86-64, run `./install.sh --check` to test the active Python interpreter. A plain `./install.sh` reuses a compatible installation. For a dedicated prefix, configure `HTTPS_PROXY` and use an unused directory. The installer preserves existing environments and checks the selected package versions and numerical results.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-mcl"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

The [requirements](requirements.txt) specify NumPy 2.5.5 and markov-clustering 0.0.6.dev0. The Python 3.13 CPU test used SciPy 1.18.1 and scikit-learn 1.10.0. No model weights or external database are needed.

## Quickstart

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/evolutionary_analysis/sequence_similarity_networks/mcl/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("mcl", **req)
```

```bash
python zymekit.py run mcl --input tools/evolutionary_analysis/sequence_similarity_networks/mcl/examples/request.json
```

```bash
cd tools/evolutionary_analysis/sequence_similarity_networks/mcl
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

[adjacency.tsv](examples/adjacency.tsv) is a UTF-8 tab-separated table with
the node labels A, B, C and D on both axes in the same order. The first column
contains the row label. The remaining columns form a symmetric numeric matrix
with two unit-weight edges. The example submits only the numbers and retains
the header labels for interpreting the returned indices.

[View the Python input](example.py) · [View the JSON request](examples/request.json)

```python
from example import request, nodes
from api import run

result = run(**request)
groups = [[nodes[i] for i in cluster] for cluster in result["clusters"]]
assert groups == [["A", "B"], ["C", "D"]]
print(groups)
```

Run `python example.py` or `python api.py < examples/request.json`. The [regression test](test_api.py) checks the expected result.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `adjacency` | `array` | yes | `—` | Square, symmetric numeric matrix with matching row and column order. |
| `inflation` | `number` | no | `2.0` | run_mcl inflation exponent |
| `expansion` | `integer` | no | `2` | Matrix power per expansion step. |
| `loop_value` | `number` | no | `1.0` | Positive values replace the input diagonal. Zero keeps it unchanged. |
| `iterations` | `integer` | no | `100` | Iteration cap. MCL can stop early on convergence. |
| `pruning_threshold` | `number` | no | `0.001` | Prune small entries. Zero disables pruning. |
| `pruning_frequency` | `integer` | no | `1` | Iterations between pruning passes, up to iterations. Use 1 with pruning disabled. |
| `convergence_check_frequency` | `integer` | no | `1` | Iterations between convergence checks, up to iterations. |

| Output Field | Type | Description |
|---|---|---|
| `clusters` | `array` | Groups of zero-based input indices |
| `unassigned` | `array` | Input indices absent from every group. |

## Limitations & Troubleshooting

The SDK can return overlapping groups, especially with few iterations. Reaching the iteration cap does not establish convergence. The API rejects matrix normalization overflow and an empty set of attractors.

If a matrix is rejected, check row order, diagonal handling and weights in both directions. The [schema](schema.json) describes the numeric bounds. An optional plotting warning from the SDK does not affect clustering.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/GuyAllard/markov_clustering
```

### License

```yaml
data: unverified
installed_distributions:
  markov-clustering:
    license: MIT
    version: 0.0.6.dev0
  numpy:
    license: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
    version: 2.5.5
redistribution: Review original terms before distributing.
reference: https://github.com/GuyAllard/markov_clustering
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
```

### Citation

```bibtex
@misc{mcl,
  title = {MCL},
  howpublished = {\url{https://github.com/GuyAllard/markov_clustering}}
}
```
