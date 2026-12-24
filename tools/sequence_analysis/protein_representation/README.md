# Protein Representation

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

A checkpoint and a retrieval index serve different purposes. Check the toolkit page for the exact comparison and the required assets.

| Typical input | Information covered |
|---|---|
| Sequences or model-specific token strings | Numerical representations or global comparisons |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [ESM-2](esm2/README.md) | `esm2` | Compute a whole-record ESM-2 embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. | [Sources](esm2/links.yaml) · [License](esm2/license.yaml) |
| [ProtT5](prott5/README.md) | `prott5` | Compute a whole-record ProtT5-XL-UniRef50 embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. | [Sources](prott5/links.yaml) · [License](prott5/license.yaml) |
| [SaProt](saprot/README.md) | `saprot` | Compute a whole-record SaProt embedding or pair similarity. The differences task compares existing equal-length records without a model. Requires paired amino acid and 3Di letters. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with -- marking one gap. | [Sources](saprot/links.yaml) · [License](saprot/license.yaml) |
| [ProTrek](protrek/README.md) | `protrek` | Compute a whole-record ProTrek embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. | [Sources](protrek/links.yaml) · [License](protrek/license.yaml) |
| [ESM-3](esm3/README.md) | `esm3` | Tokenize a supplied sequence with the ESM3 SDK or compare observed differences in two supplied records. Model inference is unavailable in this MCP release. Use alignment_summary on two aligned rows with - marking one gap. | [Sources](esm3/links.yaml) · [License](esm3/license.yaml) |
