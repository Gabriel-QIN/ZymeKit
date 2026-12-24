# Substrate Specificity

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

Each example checks one existing export. None predicts specificity for a new enzyme and substrate pair.

| Typical input | Information covered |
|---|---|
| Archived scores, flags and identifiers | Coverage, duplicate and score consistency checks |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [ESP](esp/README.md) | `esp` | Check ESP truncation flags and calculate mean binary entropy from an existing export. No model inference. | [Sources](esp/links.yaml) · [License](esp/license.yaml) |
| [ProSmith](prosmith/README.md) | `prosmith` | Measure duplicate identifier conflicts and score dispersion in a single ProSmith export. No model inference. | [Sources](prosmith/links.yaml) · [License](prosmith/license.yaml) |
| [EZSpecificity](ezspecificity/README.md) | `ezspecificity` | Check index multiplicity and logit validity in archived EZSpecificity results. No model inference. | [Sources](ezspecificity/links.yaml) · [License](ezspecificity/license.yaml) |
| [FusionESP](fusionesp/README.md) | `fusionesp` | Check consistency of FusionESP-1280 report labels at the recorded threshold. No model inference. | [Sources](fusionesp/links.yaml) · [License](fusionesp/license.yaml) |
