# Function & EC Prediction

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

All six default operations inspect supplied files. DeepFRI and DPFunc also expose [fixed reference predictions](../../../MODEL_EXECUTION_AUDIT.md) over MCP. Those predictions accept only the bundled records.

| Typical input | Information covered |
|---|---|
| Existing reports, traces or manifests | Format checks and annotation coverage |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [CLEAN](clean/README.md) | `clean` | Measure coverage of a headerless CLEAN export without assigning EC labels. File inspection only. No model inference. | [Sources](clean/links.yaml) · [License](clean/license.yaml) |
| [ProteInfer](proteinfer/README.md) | `proteinfer` | Tally annotation types in an existing ProteInfer export. File inspection only. No model inference. | [Sources](proteinfer/links.yaml) · [License](proteinfer/license.yaml) |
| [GraphEC](graphec/README.md) | `graphec` | Count complete blocks and check whether displayed scores are descending. File inspection only. No model inference. | [Sources](graphec/links.yaml) · [License](graphec/license.yaml) |
| [HIT-EC](hit_ec/README.md) | `hit_ec` | Inspect the level rows of one existing trace, excluding the candidate section. File inspection only. No model inference. | [Sources](hit_ec/links.yaml) · [License](hit_ec/license.yaml) |
| [DeepFRI](deepfri/README.md) | `deepfri` | Inspect a DeepFRI report or run a bundled DeepFRI checkpoint on its fixed public reference. | [Sources](deepfri/links.yaml) · [License](deepfri/license.yaml) |
| [DPFunc](dpfunc/README.md) | `dpfunc` | Inspect a DPFunc manifest or run a bundled DPFunc ensemble on its fixed public reference. | [Sources](dpfunc/links.yaml) · [License](dpfunc/license.yaml) |
