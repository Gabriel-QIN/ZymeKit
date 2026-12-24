# ProTrek sequence search

## Overview

**PENDING** · Migration record for `protrek_sequence_search`. The legacy registration describes sequence-based retrieval with ProTrek.

## Background

This key shares a handler name with the structure search registration. Their dispatcher hashes differ and their catalog descriptions refer to different query types. The recorded version label is `official-wrapper-1`.

## Applications

Distinguish old retrieval reports from the [ProTrek representation API](../../tools/sequence_analysis/protein_representation/protrek/README.md), which has its own validation scope.

## Installation

The previous inventory found a Python interpreter. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

The inventory counted one weight file. The legacy manifest references a sequence index. A separate [ProTrek diagnostic](../../tools/sequence_analysis/protein_representation/protrek/README.md#optional-local-index-verification) checked file digests, ID counts and vector dimensions for a pinned SwissProt release. The [local audit](../../LOCAL_API_AUDIT.md) records those checks. Whether the legacy dispatcher used that release remains unverified.

## Python API

The previous dispatcher has no standalone replacement here. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

The catalog identifies a sequence query. A portable request format has yet to be verified.

## Output parameters

The old output label refers to similarity hits. The inventory does not establish their identifier namespace or score meaning.

## Usage examples

The representation example belongs to a separate API. No reproducible retrieval example accompanies this registration.

## Advanced options

The historical wrapper label alone cannot determine a database version. No retrieval settings are exposed.

## Hardware requirements

The catalog lists GPU. The standalone operation has no verified device support or memory measurements.

## Limitations

The index diagnostic issued no queries and returned no hits. This legacy registration has no independently verified sequence retrieval operation.

## Troubleshooting

A successful embedding check provides no evidence about the contents of a retrieved collection. Retain the original collection identifier when interpreting an archive.

## License

The related ProTrek toolkit records MIT terms for software and model weights. Rights for the legacy dispatcher and the indexed sequence collection are unverified. See the [license record](license.yaml).

## References

The inventory identifies a Python dispatcher. Its digest covers the dispatcher file only.

The original catalog cites [ProTrek source](https://github.com/westlake-repl/ProTrek). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: protrek_sequence_search
legacy_category: sequence_search
legacy_version: official-wrapper-1
catalog_version: official-wrapper-1
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: dispatcher
legacy_handler: zymeforge.harness.tools:protrek_search
entrypoint_sha256: cd63ed3a42d5a0d6327c7ef185963713c34bc363190bf347a51f5049227d9f3a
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
legacy_operation: protrek_sequence_search
adapter: unverified
evidence: The related ProTrek toolkit records MIT terms for software and model weights. Rights for the legacy dispatcher
  and the indexed sequence collection are unverified.
weights: unverified
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
related_evidence: ../../tools/sequence_analysis/protein_representation/protrek/license.yaml
```

### Citation

```bibtex
@misc{zymeforge_protrek_sequence_search,
  title = {{ZymeForge} legacy registration for {ProTrek sequence search}},
  howpublished = {Legacy operation inventory},
  note = {Registration label official-wrapper-1. Preflight record dated 2026-12-17.}
}
```
