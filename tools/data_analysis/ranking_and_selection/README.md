# Ranking And Selection

Part of **[Data Analysis](../README.md)**.

Enzyme discovery and engineering routinely optimize competing goals—activity, stability, solubility, and novelty—simultaneously. **Multi-objective ranking and selection** combines scores via Pareto frontiers, TOPSIS, NSGA-II, weighted sums, and diversity-aware reranking (MMR).

## Tools

| Tool | Key | Summary |
|---|---|---|
| [candidate_subset](candidate_subset/README.md) | `candidate_subset` | Select detached JSON records by exact ID, respecting the requested order. |
| [catalytic_site_filter](catalytic_site_filter/README.md) | `catalytic_site_filter` | — |
| [maximal_marginal_relevance](maximal_marginal_relevance/README.md) | `maximal_marginal_relevance` | Diversify a cosine-similarity search. Use nonzero rows and a matching nonzero query. Larger balance favors relevance. |
| [mutation_rank_fusion](mutation_rank_fusion/README.md) | `mutation_rank_fusion` | Combine multiple enzyme mutation ranking lists using weighted Reciprocal Rank Fusion (RRF), preserving mutation IDs, ... |
| [nsga_ii](nsga_ii/README.md) | `nsga_ii` | Minimize a ZDT benchmark or linear objectives over [0,1]. Each coefficient row defines one objective. Return approxim... |
| [pareto_ranking](pareto_ranking/README.md) | `pareto_ranking` | Group numeric rows by non-dominated front. Directions default to maximize (1), use -1 to minimize. |
| [profile_ec_tm_rank](profile_ec_tm_rank/README.md) | `profile_ec_tm_rank` | — |
| [reciprocal_rank_fusion](reciprocal_rank_fusion/README.md) | `reciprocal_rank_fusion` | Fuse two or more lists of unique nonnegative item indices, best first. Equal scores favor smaller indices. |
| [reference_property_filter](reference_property_filter/README.md) | `reference_property_filter` | — |
| [structure_filter](structure_filter/README.md) | `structure_filter` | — |
| [structure_seed_filter](structure_seed_filter/README.md) | `structure_seed_filter` | — |
| [topsis](topsis/README.md) | `topsis` | Score closeness to the ideal point after min-max column normalization. Supply nonconstant columns. Directions default... |
| [weighted_sum](weighted_sum/README.md) | `weighted_sum` | Sum weighted values after min-max column normalization. Supply nonconstant columns. Directions default to maximize (1... |
| [zymescore](zymescore/README.md) | `zymescore` | — |
