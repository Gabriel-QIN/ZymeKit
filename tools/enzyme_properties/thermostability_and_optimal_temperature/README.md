# Thermostability & Optimal Temperature

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

Melting temperature and the temperature of peak activity describe different phenomena. Keep the endpoint and unit with the value.

| Typical input | Information covered |
|---|---|
| Archived temperature annotations and reference measurements | Report consistency and benchmark errors |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [TemStaPro](temstapro/README.md) | `temstapro` | Check TemStaPro report consistency with optional native detect_clash verification. No model inference. | [Sources](temstapro/links.yaml) · [License](temstapro/license.yaml) |
| [Seq2Topt](seq2topt/README.md) | `seq2topt` | Compute benchmark errors on existing Seq2Topt or Seq2Tm estimates and measured temperatures. No model inference. | [Sources](seq2topt/links.yaml) · [License](seq2topt/license.yaml) |
