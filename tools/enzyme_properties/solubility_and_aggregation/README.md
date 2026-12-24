# Solubility & Aggregation

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

Whole-protein labels and position-specific profiles have different meanings. Keep the original scale and measurement context.

| Typical input | Information covered |
|---|---|
| Existing solubility reports | Consistency of probabilities, labels and thresholds |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [NetSolP](netsolp/README.md) | `netsolp` | Check NetSolP five-split CSV consistency for either endpoint. No model inference. | [Sources](netsolp/links.yaml) · [License](netsolp/license.yaml) |
| [PLM_Sol](plm_sol/README.md) | `plm_sol` | Check PLM_Sol probability thresholds, class indices and exported labels. No model inference. | [Sources](plm_sol/links.yaml) · [License](plm_sol/license.yaml) |
| [ProtSolM](protsolm/README.md) | `protsolm` | Check paired ProtSolM logits, class decisions and label consistency in a saved export. No model inference. | [Sources](protsolm/links.yaml) · [License](protsolm/license.yaml) |
| [SoluProt](soluprot/README.md) | `soluprot` | No standalone API | [Sources](soluprot/links.yaml) · [License](soluprot/license.yaml) |
| [Protein-Sol](protein_sol/README.md) | `protein_sol` | No standalone API | [Sources](protein_sol/links.yaml) · [License](protein_sol/license.yaml) |
| [AGGRESCAN](aggrescan/README.md) | `aggrescan` | No standalone API | [Sources](aggrescan/links.yaml) · [License](aggrescan/license.yaml) |
| [Aggrescan3D](aggrescan3d/README.md) | `aggrescan3d` | No standalone API | [Sources](aggrescan3d/links.yaml) · [License](aggrescan3d/license.yaml) |
