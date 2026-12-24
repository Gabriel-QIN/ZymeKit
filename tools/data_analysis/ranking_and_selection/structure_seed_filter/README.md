# Structure seed filter

## What It Does

**PENDING** · This directory preserves a migration record for `structure_seed_filter`, a prior script registration covering structure-based seed selection records. No executable filtering API is currently published here.

## How It Works

The archived catalog references structural comparison evidence and chain-confidence provenance under the version label `explicit-structure-seed-1`. It is recorded separately from `structure_filter` to preserve exact provenance for historical decision lists.

## Applications

Identify the original source of a historical decision list and distinguish it from a structure comparison report.

## Installation

The previous runtime remains unconfirmed. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

The old script has no recorded checkpoint. The catalog does not establish versions or license coverage of the evidence providers.

## Python API

The old script has no documented standalone replacement here. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

The earlier record refers to pre-existing structural annotations. Their independent data contract remains unverified.

## Output parameters

The catalog describes a decision list alongside associated records. A list description alone leaves ordering and missing-value semantics unresolved.

## Usage examples

No independently reproduced decision list or selected structures are provided.

## Advanced options

No seed selection settings are available.

## Hardware requirements

The catalog lists CPU. The standalone operation has no verified device support or memory measurements.

## Limitations

The structural selection script has an unconfirmed runtime. Its historical decision list has no independent validation and seed selection is excluded.

## Troubleshooting

When two structure-related records carry similar names, retain the script digest and original operation key to prevent merging their histories.

## License

A ZymeForge source reference appears in the catalog. Rights to the former script and third-party comparison reports remain undetermined. See the [license record](license.yaml).

## References

The inventory identifies a prior entry script and records its digest. No standalone environment was verified.

The original catalog cites [ZymeForge catalog reference](https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/structure_scoring/structure_seed_filter). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: structure_seed_filter
legacy_category: candidate_filter
legacy_version: explicit-structure-seed-1
catalog_version: explicit-structure-seed-1
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: script
legacy_handler: zymeforge.harness.profile_selection:structure_seed_filter
entrypoint_sha256: da93680455248b500d3e21324162413bc0a8cb81d528f9ab0741f748b71c7f4b
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: unconfirmed
  weight_files: 0
references:
- https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/structure_scoring/structure_seed_filter
reference_scope: Catalog references only. Online availability and release identity were not checked.
```

### License

```yaml
legacy_operation: structure_seed_filter
adapter: unverified
evidence: A ZymeForge source reference appears in the catalog. Rights to the former script and third-party comparison
  reports remain undetermined.
weights: No weight file recorded for this registration.
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_structure_seed_filter,
  title = {{ZymeForge} legacy registration for {Structure seed filter}},
  howpublished = {Legacy operation inventory},
  note = {Registration label explicit-structure-seed-1. Preflight record dated 2026-12-17.}
}
```
