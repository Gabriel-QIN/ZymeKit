# LigandMPNN integration audit

## Overview

LigandMPNN is the atomic-context member of the MPNN family described by Dauparas and colleagues.

The same upstream project also documents other model names. Keeping the names distinct preserves the attribution of older records.

## Official Repository

No official repository verified for this exact release. Recorded attribution is described in [source metadata](links.yaml). The sibling entry file exists. No successful inference was checked here. The sibling manifest has an entry file. Its runtime was not tested.

## Reference Paper

Dauparas et al. (2025). *Atomic context-conditioned protein sequence design using LigandMPNN*. Nature Methods 22, 717–723.

## License

The inspected software notice credits Justas Dauparas (2024) and uses MIT. The accompanying README states that the released parameters also use MIT. Preserve notices and verify third-party rights separately.

## Installation Requirements

The legacy registration references the same archived README and license as ProteinMPNN and SolubleMPNN. Their catalog IDs remain distinct. No independent installation is verified here.

## Environment Requirements

Historical mode `legacy`. No current worker profile for `ligandmpnn`. External Conda environments were not certified.

## Dependencies

Two weight files appear in the earlier inventory. The association between the wrapper and the upstream release remains unverified. The sibling manifest records `legacy_python`, `legacy_specs`. The current package has no requirements.txt.

## Model Availability

Preflight record `preflight_ready`. No verified local inference result for this key.

## API Specification

Catalog key `ligandmpnn`. This package defines no callable Python or MCP operation. No executable API version is declared.

## Input Schema

It publishes no molecular or structure input schema. Required fields, optional fields and defaults are undeclared.

## Output Schema

No generated records or model scores are provided. No successful model output contract is published.

## Parameter Description

No model or configuration choices are exposed. No tool-specific validator was exercised.

## Error Handling

Both request modes returned `BACKEND_UNAVAILABLE`. The [audit schema](audit.schema.json) checks the error with the request key. When a source lists both the 2023 preprint and the 2025 article, identify which version the original report cited.

## Resource Requirements

The standalone hardware requirements have not been measured.

## Test Status

Discovery, both refusals and a simulated error envelope passed. Model execution was not tested. The earlier MCP record is `BLOCKED`.

## Known Limitations

Structure-conditioned sequence generation is excluded. Source availability alone cannot establish the behavior of the historical wrapper.

## References

[Toolkit record](README.md) · [Citation](cite.bib) · [License](license.yaml) · [Sources](links.yaml)
