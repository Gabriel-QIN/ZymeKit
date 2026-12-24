# Enzyme Kinetics

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

The readers inspect archived values. No operation estimates new kinetic parameters. Keep the source units and assay conditions with the data.

| Typical input | Information covered |
|---|---|
| Archived reports with units, estimates or component scores | Unit, consistency and coverage checks |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [CatPred](catpred/README.md) | `catpred` | Check agreement between CatPred kcat output columns and uncertainty components. No model inference. | [Sources](catpred/links.yaml) · [License](catpred/license.yaml) |
| [UniKP](unikp/README.md) | `unikp` | Check archived UniKP task units and numerical scale consistency. No model inference. | [Sources](unikp/links.yaml) · [License](unikp/license.yaml) |
| [CataPro](catapro/README.md) | `catapro` | Recompute archived CataPro fold statistics and count inconsistent ensemble means. No model inference. | [Sources](catapro/links.yaml) · [License](catapro/license.yaml) |
| [TurNup](turnup/README.md) | `turnup` | Measure full versus modeled length coverage in a TurNup export. No model inference. | [Sources](turnup/links.yaml) · [License](turnup/license.yaml) |
| [DLKcat](dlkcat/README.md) | `dlkcat` | No standalone API | [Sources](dlkcat/links.yaml) · [License](dlkcat/license.yaml) |
