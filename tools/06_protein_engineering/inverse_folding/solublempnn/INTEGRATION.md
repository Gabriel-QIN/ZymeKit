# SolubleMPNN integration audit

## Overview

SolubleMPNN is a separately named entry in the MPNN family. Its source record points to the LigandMPNN project.

The model name describes a specialization of the family. A solubility measurement or solubility-prediction service would be a different type of evidence.

## Official Repository

No official repository verified for this exact release. Recorded attribution is described in [source metadata](links.yaml). Shared LigandMPNN attribution leaves the separate release unverified.

## Reference Paper

The software record credits the shared LigandMPNN project. The local inventory identifies no separate SolubleMPNN publication.

## License

The parent project carries an MIT notice. The terms of the particular SolubleMPNN checkpoint and any separately supplied files still need verification.

## Installation Requirements

The archived README and license match those associated with LigandMPNN and ProteinMPNN. These shared files establish the source family only. The local inventory supplies no independent release notice for SolubleMPNN.

## Environment Requirements

Historical mode `legacy`. No current worker profile for `solublempnn`. External Conda environments were not certified.

## Dependencies

The legacy record lists a checkpoint. The relationship between that file and a named upstream release remains unconfirmed. The sibling manifest records `legacy_python`, `legacy_specs`. The current package has no requirements.txt.

## Model Availability

Preflight record `preflight_ready`. No verified local inference result for this key.

## API Specification

Catalog key `solublempnn`. There is no standalone Python or MCP interface. No executable API version is declared.

## Input Schema

The catalog defines no structure or sequence contract. Required fields, optional fields and defaults are undeclared.

## Output Schema

It supplies no sequence output, solubility estimate or laboratory measurement. No successful model output contract is published.

## Parameter Description

The project publishes no controls for selecting a family member. No tool-specific validator was exercised.

## Error Handling

Both request modes returned `BACKEND_UNAVAILABLE`. The [audit schema](audit.schema.json) checks the error with the request key. If two entries have the same source URL, compare their catalog IDs before merging them. The IDs refer to separate records.

## Resource Requirements

No local performance or memory measurement is available.

## Test Status

Discovery, both refusals and a simulated error envelope passed. Model execution was not tested. The earlier MCP record is `BLOCKED`.

## Known Limitations

Structure-conditioned generation is excluded. A citation to the parent repository does not identify a specific model release.

## References

[Toolkit record](README.md) · [Citation](cite.bib) · [License](license.yaml) · [Sources](links.yaml)
