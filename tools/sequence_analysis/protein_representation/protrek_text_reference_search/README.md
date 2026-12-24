# ProTrek text reference search

## Overview

**PENDING** · Migration record for `protrek_text_reference_search`. The legacy service registered a separate operation for producing a reference set from a description.

## Background

The catalog assigns this key a reference-search role and records its own dispatcher digest. It differs from the text search entry that also describes individual hits. The recorded version label is `official-wrapper-1`.

## Applications

Identify an archived reference collection and distinguish its source from a general search report.

## Installation

The previous inventory found a Python interpreter. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

The historical inventory counted one weight file. A referenced sequence index has no independently verified snapshot or mapping to a reference collection.

## Python API

The previous dispatcher has no standalone replacement here. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

The old entry mentions function text. A public request contract for reference retrieval has yet to be established.

## Output parameters

The catalog describes a reference set. Membership provenance, ordering and handling of missing records remain unverified.

## Usage examples

No reference set with independently established membership is distributed here.

## Advanced options

The catalog supplies no tested standalone options. The meaning of a retained reference set remains tied to the earlier service.

## Hardware requirements

The catalog lists CPU. The standalone operation has no verified device support or memory measurements.

## Limitations

Reference-set retrieval remains a separate dispatcher record. Neither reference membership nor the source collection has an independent test.

## Troubleshooting

An archive containing only a set of identifiers cannot establish the query history. Preserve the original operation key and any collection metadata.

## License

The referenced ProTrek software and model have related MIT metadata. The catalog supplies no verified rights for the reference-set adapter, source collection or derived records. See the [license record](license.yaml).

## References

The inventory identifies a Python dispatcher. Its digest covers the dispatcher file only.

The original catalog cites [ProTrek source](https://github.com/westlake-repl/ProTrek). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: protrek_text_reference_search
legacy_category: reference_search
legacy_version: official-wrapper-1
catalog_version: official-wrapper-1
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: dispatcher
legacy_handler: zymeforge.harness.tools:protrek_text_reference_search
entrypoint_sha256: 4aa15b486508300c511b5c932d63cfa572a66a728cf4a66b1c79a38ea39d924f
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: python
  weight_files: 1
references:
- https://github.com/westlake-repl/ProTrek
reference_scope: Catalog references only. Online availability and release identity were not checked.
related_record: ../../tools/sequence_analysis/protein_representation/protrek/README.md
```

### License

```yaml
legacy_operation: protrek_text_reference_search
adapter: unverified
evidence: The referenced ProTrek software and model have related MIT metadata. The catalog supplies no verified
  rights for the reference-set adapter, source collection or derived records.
weights: unverified
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
related_evidence: ../../tools/sequence_analysis/protein_representation/protrek/license.yaml
```

### Citation

```bibtex
@misc{zymeforge_protrek_text_reference_search,
  title = {{ZymeForge} legacy registration for {ProTrek text reference search}},
  howpublished = {Legacy operation inventory},
  note = {Registration label official-wrapper-1. Preflight record dated 2026-12-17.}
}
```
