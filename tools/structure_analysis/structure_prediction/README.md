# Structure Prediction

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

Six examples analyze supplied confidence data. Protenix v2 measures the RMS deviation of paired coordinates in a shared frame. RF3 predicts the fixed 5VHT dimer with or without the supplied alignment in explicit single or batch mode.

| Typical input | Information covered |
|---|---|
| Saved confidence data, paired points or fixed 5VHT inputs | Confidence summaries, point RMSD or 5VHT coordinates |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [AlphaFold 2](alphafold2/README.md) | `alphafold2` | Summarize saved AlphaFold 2 predicted-LDDT logits with the installed confidence module. | [Sources](alphafold2/links.yaml) · [License](alphafold2/license.yaml) |
| [AlphaFold 3](alphafold3/README.md) | `alphafold3` | Group existing AlphaFold 3 atom confidence values by official category and chain. | [Sources](alphafold3/links.yaml) · [License](alphafold3/license.yaml) |
| [Chai-1](chai/README.md) | `chai` | Aggregate saved Chai-1 atom logits with the native masked chain confidence calculation. | [Sources](chai/links.yaml) · [License](chai/license.yaml) |
| [Boltz-2](boltz2/README.md) | `boltz2` | Compute aggregate predicted distance error from saved Boltz-2 pair logits. | [Sources](boltz2/links.yaml) · [License](boltz2/license.yaml) |
| [ESMFold v1](esmfold/README.md) | `esmfold` | Read existing ESMFold v1 PDB confidence columns and compare atom and residue weighted means. | [Sources](esmfold/links.yaml) · [License](esmfold/license.yaml) |
| [ESMFold v2](esmfold2/README.md) | `esmfold2` | Reduce saved ESMFold2 confidence logits by atom and token with the installed SDK. | [Sources](esmfold2/links.yaml) · [License](esmfold2/license.yaml) |
| [RoseTTAFold3](rosettafold3/README.md) | `rosettafold3` | Verify RF3 assets by default or predict the fixed 5VHT dimer in single or batch mode on CPU or CUDA. | [Sources](rosettafold3/links.yaml) · [License](rosettafold3/license.yaml) |
| [Protenix v2](protenix_v2/README.md) | `protenix_v2` | Compute Protenix point RMSD on two already aligned arrays on CPU. No fitting or inference. | [Sources](protenix_v2/links.yaml) · [License](protenix_v2/license.yaml) |
| [OpenDDE](opendde/README.md) | `opendde` | No standalone API | [Sources](opendde/links.yaml) · [License](opendde/license.yaml) |
