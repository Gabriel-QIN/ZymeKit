# ThermoMPNN integration audit

## Overview

ThermoMPNN is a model associated with protein stability changes.

A predicted stability change has a reference state and a sign convention. A temperature of peak activity is a separate measurement.

## Official Repository

No official repository verified for this exact release. The catalog citation leaves the implementation and score convention unverified.

## Reference Paper

The catalog citation needs a verified upstream release before it can identify a specific implementation.

## License

The software release and weight license remain unverified. Neither code nor model files are distributed here.

## Installation Requirements

Only a catalog record is present. No independent installation has been accepted.

## Environment Requirements

Historical mode `catalog`. No current worker profile for `thermompnn`. External Conda environments were not certified.

## Dependencies

The inventory identifies no verified model release, checkpoint or runtime for this entry. The sibling manifest records `status`. The current package has no requirements.txt.

## Model Availability

Preflight record `not_registered`. No verified local inference result for this key.

## API Specification

Catalog key `thermompnn`. No standalone Python or MCP interface is available. No executable API version is declared.

## Input Schema

This directory publishes no protein or variant input fields. Required fields, optional fields and defaults are undeclared.

## Output Schema

It defines no stability estimate, uncertainty field or numerical tolerance. No successful model output contract is published.

## Parameter Description

There are no public prediction settings. No tool-specific validator was exercised.

## Error Handling

Both request modes returned `BACKEND_UNAVAILABLE`. The [audit schema](audit.schema.json) checks the error with the request key. When an imported record lacks a sign convention, preserve the reported value and flag the convention as unspecified.

## Resource Requirements

No resource measurements have been recorded.

## Test Status

Discovery, both refusals and a simulated error envelope passed. Model execution was not tested. The earlier MCP record is `BLOCKED`.

## Known Limitations

Variant optimization is excluded. The catalog does not establish a relationship between a reported score and an experimental outcome.

## References

[Toolkit record](README.md) · [Citation](cite.bib) · [License](license.yaml) · [Sources](links.yaml)
