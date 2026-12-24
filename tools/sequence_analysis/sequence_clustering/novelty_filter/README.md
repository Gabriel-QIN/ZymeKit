# Sequence novelty filter

## Overview

**PENDING** · Migration record for `novelty_filter`. This entry records a historical assessment of novelty relative to a named collection.

## Background

The prior label refers to MMseqs. The catalog places this registration under candidate filtering and records a separate dispatcher. The recorded version label is `mmseqs-threshold-novelty-1`.

## Applications

Distinguish a collection-specific novelty claim from a statement about every known sequence.

## Installation

The previous inventory found a Python interpreter. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

The previous inventory found a Python interpreter and counted no model weights. The method record names an external program. There is no verified reference collection release here.

## Python API

The previous dispatcher has no standalone replacement here. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

The catalog describes a reference collection in FASTA form. No standalone input contract is published.

## Output parameters

The earlier description lists decisions and associated records. No independently tested format distinguishes an unavailable comparison from a recorded result.

## Usage examples

No historical collection snapshot and matched decision example are provided.

## Advanced options

This migration includes no novelty-selection controls.

## Hardware requirements

The catalog lists CPU. The standalone operation has no verified device support or memory measurements.

## Limitations

The historical novelty dispatcher has no verified collection snapshot or independent decision test. Candidate filtering remains excluded.

## Troubleshooting

If the source collection is unidentified, mark the scope of the novelty claim unknown. A program name alone cannot establish coverage.

## License

The catalog references a ZymeForge development location. Program, adapter and reference-collection rights require separate review. See the [license record](license.yaml).

## References

The inventory identifies a Python dispatcher. Its digest covers the dispatcher file only.

The original catalog cites [ZymeForge catalog reference](https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_filter/novelty_filter). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: novelty_filter
legacy_category: candidate_filter
legacy_version: mmseqs-threshold-novelty-1
catalog_version: mmseqs-threshold-novelty-1
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: dispatcher
legacy_handler: zymeforge.harness.filters:novelty_filter
entrypoint_sha256: 7f40b3dc39f3a0e5175b05b98514febee2bda6f6cecbc4c0507d2afd6147d145
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: python
  weight_files: 0
references:
- https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_filter/novelty_filter
reference_scope: Catalog references only. Online availability and release identity were not checked.
```

### License

```yaml
legacy_operation: novelty_filter
adapter: unverified
evidence: The catalog references a ZymeForge development location. Program, adapter and reference-collection rights
  require separate review.
weights: No weight file recorded for this registration.
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_novelty_filter,
  title = {{ZymeForge} legacy registration for {Sequence novelty filter}},
  howpublished = {Legacy operation inventory},
  note = {Registration label mmseqs-threshold-novelty-1. Preflight record dated 2026-12-17.}
}
```
