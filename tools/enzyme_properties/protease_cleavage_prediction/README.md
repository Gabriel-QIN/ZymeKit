# Protease Cleavage Prediction

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

Cleavage annotations refer to a bond between residues. Preserve the numbering convention stated by the source.

| Typical input | Information covered |
|---|---|
| An existing cleavage annotation report | Duplicate and conflicting records |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [ProsperousPlus](prosperousplus/README.md) | `prosperousplus` | Detect duplicate or conflicting annotations in an existing ProsperousPlus results.csv file. No model inference. | [Sources](prosperousplus/links.yaml) · [License](prosperousplus/license.yaml) |
