# ProTrek text search

## Overview

**PENDING** · Migration record for `protrek_text`. The former operation described retrieval from a textual function description.

## Background

The catalog calls this a function search and assigns a separate identity to the text reference operation. Both registrations use the same wrapper version label. The recorded version label is `official-wrapper-1`.

## Applications

Distinguish old function-search results from reference sets and from independently computed embeddings.

## Installation

The previous inventory found a Python interpreter. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

The historical inventory counted a weight file. The manifest also cites a sequence index, but the collection release and text-to-record mapping are unresolved.

## Python API

The previous dispatcher has no standalone replacement here. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

A free-text description appears in the earlier catalog. Encoding and language support have no verified standalone contract.

## Output parameters

The catalog distinguishes a hit list from records derived from those hits. The relationship between the two has no standalone validation.

## Usage examples

No verified text query and matching retrieval output accompanies the record.

## Advanced options

The registration exposes no working controls for text retrieval. Its CPU label describes the historical catalog only.

## Hardware requirements

The catalog lists CPU. The standalone operation has no verified device support or memory measurements.

## Limitations

The former text-search dispatcher has no independently verified retrieval contract or correspondence between hits and derived records.

## Troubleshooting

If two exports share a wrapper label, identify the original operation key before treating their result collections as equivalent.

## License

The related ProTrek record cites MIT software and model terms. No license for the text-search adapter, annotations or search collection is documented here. See the [license record](license.yaml).

## References

The inventory identifies a Python dispatcher. Its digest covers the dispatcher file only.

The original catalog cites [ProTrek source](https://github.com/westlake-repl/ProTrek). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: protrek_text
legacy_category: function_search
legacy_version: official-wrapper-1
catalog_version: official-wrapper-1
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: dispatcher
legacy_handler: zymeforge.harness.tools:protrek_text_search
entrypoint_sha256: 937e5d260ff2520a40e74ddc729d115093df9124e2c212bb723a5dd1284672a0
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
legacy_operation: protrek_text
adapter: unverified
evidence: The related ProTrek record cites MIT software and model terms. No license for the text-search adapter,
  annotations or search collection is documented here.
weights: unverified
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
related_evidence: ../../tools/sequence_analysis/protein_representation/protrek/license.yaml
```

### Citation

```bibtex
@misc{zymeforge_protrek_text,
  title = {{ZymeForge} legacy registration for {ProTrek text search}},
  howpublished = {Legacy operation inventory},
  note = {Registration label official-wrapper-1. Preflight record dated 2026-12-17.}
}
```
