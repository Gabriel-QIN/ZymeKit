# Ranking & Selection

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

Check each method's score direction and treatment of ties. The examples keep weights aligned with the columns they describe.

| Typical input | Information covered |
|---|---|
| Numeric criteria, weights, query vectors or rank lists | Scores, ordering or sets of indices |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [Pareto Ranking](pareto_ranking/README.md) | `pareto_ranking` | Group numeric rows by non-dominated front. Directions default to maximize (1), use -1 to minimize. | [Sources](pareto_ranking/links.yaml) · [License](pareto_ranking/license.yaml) |
| [TOPSIS](topsis/README.md) | `topsis` | Score closeness to the ideal point after min-max column normalization. Supply nonconstant columns. Directions default to maximize (1), use -1 to minimize. Weights are normalized to sum to one. | [Sources](topsis/links.yaml) · [License](topsis/license.yaml) |
| [Weighted Sum](weighted_sum/README.md) | `weighted_sum` | Sum weighted values after min-max column normalization. Supply nonconstant columns. Directions default to maximize (1), use -1 to minimize. Weights are normalized to sum to one. | [Sources](weighted_sum/links.yaml) · [License](weighted_sum/license.yaml) |
| [Reciprocal Rank Fusion](reciprocal_rank_fusion/README.md) | `reciprocal_rank_fusion` | Fuse two or more lists of unique nonnegative item indices, best first. Equal scores favor smaller indices. | [Sources](reciprocal_rank_fusion/links.yaml) · [License](reciprocal_rank_fusion/license.yaml) |
| [Maximal Marginal Relevance](maximal_marginal_relevance/README.md) | `maximal_marginal_relevance` | Diversify a cosine-similarity search. Use nonzero rows and a matching nonzero query. Larger balance favors relevance. | [Sources](maximal_marginal_relevance/links.yaml) · [License](maximal_marginal_relevance/license.yaml) |
| [NSGA-II](nsga_ii/README.md) | `nsga_ii` | Minimize a ZDT benchmark or linear objectives over [0,1]. Each coefficient row defines one objective. Return approximate nondominated solutions. | [Sources](nsga_ii/links.yaml) · [License](nsga_ii/license.yaml) |
