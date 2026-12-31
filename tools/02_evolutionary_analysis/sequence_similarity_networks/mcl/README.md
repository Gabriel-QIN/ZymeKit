# MCL

![MCL Banner](assets/banner.jpg)

**MCL** is the Markov Cluster Algorithm, a fast, unsupervised graph clustering method designed to partition weighted or unweighted networks into natural communities without requiring a pre-specified cluster count. It is widely used in bioinformatics pipelines such as TribeMCL and OrthoMCL to group homologous proteins from sequence similarity graphs.

MCL simulates stochastic flow across a graph by converting an adjacency matrix with self-loops into a column-stochastic Markov transition matrix and iteratively alternating two matrix operators until convergence. Expansion raises the matrix to a power to model multi-step random walks, while inflation raises entries element-wise to an exponent and renormalizes columns to amplify dense intra-cluster transitions and prune sparse inter-cluster edges.

In enzyme discovery and engineering, MCL partitions sequence similarity networks and all-by-all homology graphs into coherent enzyme families and subfamilies, supporting orthogroup delineation, functional annotation transfer, and representative sequence selection.

**In ZymeKit:** This wrapper runs the Python `markov_clustering` implementation (`run_mcl` and `get_clusters`) on a supplied square, symmetric, nonnegative adjacency matrix of 2 to 256 vertices with configurable inflation, expansion, self-loop, iteration, and pruning parameters. It returns zero-based vertex index clusters together with any unassigned vertex indices.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run mcl --example
python zymekit.py run mcl --file tools/evolutionary_analysis/sequence_similarity_networks/mcl/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/evolutionary_analysis/sequence_similarity_networks/mcl
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://micans.org/mcl/
- https://github.com/GuyAllard/markov_clustering
- https://doi.org/10.1137/040608635

**Citation**:
```bibtex
@article{vandongen2008mcl,
  title = {Graph Clustering via a Discrete Uncoupling Process},
  author = {van Dongen, Stijn},
  journal = {SIAM Journal on Matrix Analysis and Applications},
  year = {2008},
  volume = {30},
  number = {1},
  pages = {121--141},
  doi = {10.1137/040608635}
}
```
