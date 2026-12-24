# Optimal pH

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

The readers check recorded values. No new pH optimum is estimated. The reported optimum depends on assay conditions.

| Typical input | Information covered |
|---|---|
| Existing pH model exports | Agreement, normalization and completeness checks |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [EpHod](ephod/README.md) | `ephod` | Reconcile branch estimates and the ensemble column in an existing EpHod CSV. No model inference. | [Sources](ephod/links.yaml) · [License](ephod/license.yaml) |
| [OptimalPh](ophpred/README.md) | `ophpred` | Check the primary regressor and measure within-record disagreement in OptimalPh exports. No model inference. | [Sources](ophpred/links.yaml) · [License](ophpred/license.yaml) |
| [OpHReda](ophreda/README.md) | `ophreda` | Inspect retrieval order, duplicate references and truncation in existing OpHReda exports. No model inference. | [Sources](ophreda/links.yaml) · [License](ophreda/license.yaml) |
| [GraphEC_pH](graph_ec_ph/README.md) | `graph_ec_ph` | Audit GraphEC-pH five-fold probabilities, normalization and three-class averages. No model inference. | [Sources](graph_ec_ph/links.yaml) · [License](graph_ec_ph/license.yaml) |
