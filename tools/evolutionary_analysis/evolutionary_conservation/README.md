# Evolutionary Conservation

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

The ConSurf example counts invariant and gapped columns. Rate4Site reports estimates indexed to the reference row.

| Typical input | Information covered |
|---|---|
| An existing multiple sequence alignment | Column counts or relative rate summaries |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [ConSurf](consurf/README.md) | `consurf` | Summarize alignment columns with the ConSurf MSA parser. Counts describe the input and do not estimate evolutionary rates. | [Sources](consurf/links.yaml) · [License](consurf/license.yaml) |
| [Rate4Site](rate4site/README.md) | `rate4site` | Summarize relative evolutionary rates from a supplied alignment. | [Sources](rate4site/links.yaml) · [License](rate4site/license.yaml) |
