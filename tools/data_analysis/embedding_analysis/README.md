# Embedding Analysis

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

The CSV header defines the feature order. Preserve row order when joining the output to original observation IDs.

| Typical input | Information covered |
|---|---|
| A numeric matrix with observations in rows | Projected coordinates, cluster labels or neighbor distances |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [PCA](pca/README.md) | `pca` | Project observations onto orthogonal axes ordered by sample variance. | [Sources](pca/links.yaml) · [License](pca/license.yaml) |
| [UMAP](umap/README.md) | `umap` | Build a low-dimensional representation based on local neighborhoods. | [Sources](umap/links.yaml) · [License](umap/license.yaml) |
| [t-SNE](tsne/README.md) | `tsne` | Visualize local similarity between observations in one to three dimensions. | [Sources](tsne/links.yaml) · [License](tsne/license.yaml) |
| [HDBSCAN](hdbscan/README.md) | `hdbscan` | Identify dense clusters with variable density. Label -1 indicates noise. | [Sources](hdbscan/links.yaml) · [License](hdbscan/license.yaml) |
| [K-means](kmeans/README.md) | `kmeans` | Group rows by distance to the nearest of a fixed number of fitted centroids. | [Sources](kmeans/links.yaml) · [License](kmeans/license.yaml) |
| [Hierarchical Clustering](hierarchical_clustering/README.md) | `hierarchical_clustering` | Cut a Euclidean hierarchy at a requested number of clusters. CUDA accelerates distances and SciPy builds the tree on CPU. | [Sources](hierarchical_clustering/links.yaml) · [License](hierarchical_clustering/license.yaml) |
| [FAISS](faiss/README.md) | `faiss` | Return exact nearest neighbors with zero-based indices and squared Euclidean distances. Omitting queries uses each indexed row as a query. | [Sources](faiss/links.yaml) · [License](faiss/license.yaml) |
