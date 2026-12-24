# Sequence identity filter

## Overview

**PENDING** · Migration record for `identity_filter`. The former dispatcher described sequence identity evidence and decisions associated with it.

## Background

The historical catalog names a Biotite alignment calculation and distinguishes identity from coverage. The decision handler belonged to the previous host. The recorded version label is `1.0.0`.

## Applications

Recognize why an archived identity field and a coverage field can describe different aspects of a comparison.

## Installation

The previous inventory found a Python interpreter. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

No weight file is recorded. The manifest does not verify the Biotite release used for an individual report.

## Python API

The previous dispatcher has no standalone replacement here. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

The historical description refers to stored sequences and a reference. It leaves the portable input representation unresolved.

## Output parameters

The earlier record mentions identity, coverage and sequence hashes. No public decision or provenance schema is verified here.

## Usage examples

An alignment example cannot verify the decisions of the previous dispatcher. This record contains no tested selection example.

## Advanced options

No identity-based selection controls are exposed.

## Hardware requirements

The catalog lists CPU. The standalone operation has no verified device support or memory measurements.

## Limitations

The historical catalog describes identity and coverage. Neither the old filter decisions nor the alignment metadata have an independent test here.

## Troubleshooting

When an old export contains a percentage without a denominator or field label, preserve that ambiguity. Coverage and identity have distinct meanings.

## License

The catalog points to a ZymeForge adapter. The mention of Biotite supplies no independent license for the filtering code or archived data. See the [license record](license.yaml).

## References

The inventory identifies a Python dispatcher. Its digest covers the dispatcher file only.

The original catalog cites [ZymeForge catalog reference](https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_filter/identity_filter). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: identity_filter
legacy_category: sequence_identity_filter
legacy_version: 1.0.0
catalog_version: 1.0.0
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: dispatcher
legacy_handler: zymeforge.harness.tools:identity_filter
entrypoint_sha256: a0eed98ebb1f005dca2eee432f4d65acc928a2154fae1f97f28e26308569cc06
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: python
  weight_files: 0
references:
- https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_filter/identity_filter
reference_scope: Catalog references only. Online availability and release identity were not checked.
```

### License

```yaml
legacy_operation: identity_filter
adapter: unverified
evidence: The catalog points to a ZymeForge adapter. The mention of Biotite supplies no independent license for
  the filtering code or archived data.
weights: No weight file recorded for this registration.
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_identity_filter,
  title = {{ZymeForge} legacy registration for {Sequence identity filter}},
  howpublished = {Legacy operation inventory},
  note = {Registration label 1.0.0. Preflight record dated 2026-12-17.}
}
```
