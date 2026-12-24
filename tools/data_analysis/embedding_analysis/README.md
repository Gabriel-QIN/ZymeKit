# Embedding Analysis

Part of **[Data Analysis](../README.md)**.

High-dimensional embeddings from protein language models and reaction encoders are difficult to inspect directly. **Embedding analysis** projects, clusters, and indexes vectors (PCA, UMAP, t-SNE, k-means, HDBSCAN, FAISS) for exploration and similarity search.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [faiss](faiss/README.md) | `faiss` | Return exact nearest neighbors with zero-based indices and squared Euclidean distances. Omitting queries uses each in... |
| [hdbscan](hdbscan/README.md) | `hdbscan` | Identify dense clusters with variable density. Label -1 indicates noise. |
| [hierarchical_clustering](hierarchical_clustering/README.md) | `hierarchical_clustering` | Cut a Euclidean hierarchy at a requested number of clusters. CUDA accelerates distances and SciPy builds the tree on ... |
| [kmeans](kmeans/README.md) | `kmeans` | Group rows by distance to the nearest of a fixed number of fitted centroids. |
| [pca](pca/README.md) | `pca` | Project observations onto orthogonal axes ordered by sample variance. |
| [tsne](tsne/README.md) | `tsne` | Visualize local similarity between observations in one to three dimensions. |
| [umap](umap/README.md) | `umap` | Build a low-dimensional representation based on local neighborhoods. |
