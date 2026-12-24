# ProteinMPNN integration audit

## Overview

ProteinMPNN is a structure-based protein sequence model described by Dauparas and colleagues.

The catalog distinguishes the original ProteinMPNN work from related models and wrapper names in the same software family.

## Official Repository

No official repository verified for this exact release. Recorded attribution is described in [source metadata](links.yaml). A shared wrapper README does not identify a standalone ProteinMPNN release.

## Reference Paper

Dauparas et al. (2022). *Robust deep learning–based protein sequence design using ProteinMPNN*. Science 378, 49–56.

## License

The reference inventory identifies MIT for the released code and model files. Preserve the applicable copyright and permission notices and check separately sourced assets.

## Installation Requirements

The legacy registry points to a wrapper. Its archived README and license match the files recorded for LigandMPNN and SolubleMPNN. This shared documentation does not establish a separate installation of ProteinMPNN.

## Environment Requirements

Historical mode `legacy`. No current worker profile for `proteinmpnn`. External Conda environments were not certified.

## Dependencies

One checkpoint appears in the legacy inventory. The record does not establish the completeness or compatibility of that distribution. The sibling manifest records `legacy_python`, `legacy_specs`. The current package has no requirements.txt.

## Model Availability

Preflight record `preflight_ready`. No verified local inference result for this key.

## API Specification

Catalog key `proteinmpnn`. This directory exposes no sequence-generation API or MCP operation. No executable API version is declared.

## Input Schema

There is no public structural input schema. Required fields, optional fields and defaults are undeclared.

## Output Schema

No generated sequence or compatibility score is returned. No successful model output contract is published.

## Parameter Description

No generation options are exposed. No tool-specific validator was exercised.

## Error Handling

Both request modes returned `BACKEND_UNAVAILABLE`. The [audit schema](audit.schema.json) checks the error with the request key. Distinguish the original project from later wrappers when auditing citations. A shared implementation family does not imply identical results.

## Resource Requirements

No standalone CPU, GPU or memory measurements are available.

## Test Status

Discovery, both refusals and a simulated error envelope passed. Model execution was not tested. The earlier MCP record is `BLOCKED`.

## Known Limitations

Structure-conditioned sequence generation is excluded from this integration. A historical registration does not demonstrate feature parity.

## References

[Toolkit record](README.md) · [Citation](cite.bib) · [License](license.yaml) · [Sources](links.yaml)
