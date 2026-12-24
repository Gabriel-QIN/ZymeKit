# ProTrek structure search

## Overview

**PENDING** · This directory is a documentation-only migration record for `protrek_structure_search`, a legacy handler for similarity retrieval from a protein structure query against indexed sequence and structure collections. No standalone Python or MCP retrieval operation is currently provided here; this record preserves provenance and version metadata (`official-wrapper-1`) so historical structural-search records remain distinct from sequence-based ProTrek lookups and direct 3D alignments.

## Background

The legacy catalog classified this operation under structural similarity. It shares a handler name with ProTrek sequence search while carrying its own dispatcher digest. The recorded version label is `official-wrapper-1`.

## Applications

Identify archives of structural retrieval separately from sequence search and direct structure comparisons.

## Installation

The previous inventory found a Python interpreter. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

The inventory counted one weight file. The legacy manifest references sequence and structure indexes. A separate [ProTrek diagnostic](../../tools/sequence_analysis/protein_representation/protrek/README.md#optional-local-index-verification) checked file digests, ID counts and vector dimensions for a pinned SwissProt release. The [local audit](../../LOCAL_API_AUDIT.md) records those checks. Whether the legacy dispatcher used that release remains unverified.

## Python API

The previous dispatcher has no standalone replacement here. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

The catalog refers to a structure file. No file-format, model or chain-selection contract has been validated in this directory.

## Output parameters

The old hit-list description does not establish structural correspondence, score units or the meaning of an empty result.

## Usage examples

This record contains no paired structure query and independently verified retrieval result.

## Advanced options

No structural retrieval options are available. A reference to two indexes does not establish their relationship in any particular release.

## Hardware requirements

The catalog lists GPU. The standalone operation has no verified device support or memory measurements.

## Limitations

The index diagnostic issued no queries and returned no hits. This legacy registration has no independently verified structure retrieval operation.

## Troubleshooting

When identifying an old report, preserve the structural search ID. A [ProTrek representation](../../tools/sequence_analysis/protein_representation/protrek/README.md) result has a different scope.

## License

MIT terms appear in the related ProTrek software and model record. The source registration does not establish rights to the dispatcher, indexed structures or associated sequence collection. See the [license record](license.yaml).

## References

The inventory identifies a Python dispatcher. Its digest covers the dispatcher file only.

The original catalog cites [ProTrek source](https://github.com/westlake-repl/ProTrek). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: protrek_structure_search
legacy_category: structure_similarity
legacy_version: official-wrapper-1
catalog_version: official-wrapper-1
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: dispatcher
legacy_handler: zymeforge.harness.tools:protrek_search
entrypoint_sha256: 7866be208e85bbc090d5def6f7b4c1815979fd003e80d388f20a8712273bfd13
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
legacy_operation: protrek_structure_search
adapter: unverified
evidence: MIT terms appear in the related ProTrek software and model record. The source registration does not establish
  rights to the dispatcher, indexed structures or associated sequence collection.
weights: unverified
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
related_evidence: ../../tools/sequence_analysis/protein_representation/protrek/license.yaml
```

### Citation

```bibtex
@misc{zymeforge_protrek_structure_search,
  title = {{ZymeForge} legacy registration for {ProTrek structure search}},
  howpublished = {Legacy operation inventory},
  note = {Registration label official-wrapper-1. Preflight record dated 2026-12-17.}
}
```
