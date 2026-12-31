# ESM-1v integration audit

## Overview

ESM-1v is the variant-effect model family in the ESM project.

The ESM project includes several model families. A citation to the project alone cannot establish which ESM-1v model produced a reported score.

## Official Repository

No official repository verified for this exact release. Recorded attribution is described in [source metadata](links.yaml). Family-level metadata does not identify a verified model variant.

## Reference Paper

The recorded project is the ESM repository maintained under the Facebook Research organization. The local citation identifies the software family.

## License

The ESM codebase has an MIT notice in the local reference materials. Confirm the notice for the exact release and verify the terms of each checkpoint independently.

## Installation Requirements

The inventory identifies an existing implementation, but this directory provides no separate ESM-1v installation.

## Environment Requirements

Historical mode `native`. No current worker profile for `esm1v`. External Conda environments were not certified.

## Dependencies

The review recorded a single checkpoint associated with another package. The complete ESM-1v model set and its release identity remain unverified. The sibling manifest records `interpreter`. The current package has no requirements.txt.

## Model Availability

Preflight record `not_registered`. No verified local inference result for this key.

## API Specification

Catalog key `esm1v`. The project publishes no ESM-1v prediction callable or MCP operation. No executable API version is declared.

## Input Schema

No public variant input schema is available. Required fields, optional fields and defaults are undeclared.

## Output Schema

The project returns no ESM-1v likelihoods or ensemble scores. No successful model output contract is published.

## Parameter Description

The catalog exposes no model selection or aggregation controls. No tool-specific validator was exercised.

## Error Handling

Both request modes returned `BACKEND_UNAVAILABLE`. The [audit schema](audit.schema.json) checks the error with the request key. If a deployment report counts all ESM models together, separate the ESM-1v entry from the other families before reporting coverage.

## Resource Requirements

No ESM-1v hardware profile has been tested here.

## Test Status

Discovery, both refusals and a simulated error envelope passed. Model execution was not tested. The earlier MCP record is `BLOCKED`.

## Known Limitations

The project excludes variant optimization. An isolated checkpoint record cannot support a claim of full ensemble availability.

## References

[Toolkit record](README.md) · [Citation](cite.bib) · [License](license.yaml) · [Sources](links.yaml)
