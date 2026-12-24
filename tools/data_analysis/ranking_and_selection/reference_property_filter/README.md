# Reference property filter

## What It Does

**PENDING** · This directory preserves a migration record for `reference_property_filter`, a legacy comparison script that evaluated recorded property predictions against a wild-type reference. No executable filtering or property-prediction API is currently published here.

## How It Works

The recorded version label (`strict-recorded-wt-predictions-2`) identifies a historical comparison step over stored wild-type predictions rather than a live property predictor. Keeping the record explicit distinguishes archived comparisons from experimentally measured enzyme properties.

## Applications

Interpret the origin of a historical comparison without treating predictions as measured properties.

## Installation

The previous runtime remains unconfirmed. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

The inventory lists no comparison-specific weight file. Matching method versions, units and report provenance remain unverified.

## Python API

The old script has no documented standalone replacement here. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

The old catalog refers to existing property evidence and a reference object. There is no portable input schema.

## Output parameters

The catalog names decisions and records. No supported output contract establishes how unavailable measurements or inconsistent units were represented.

## Usage examples

No archived report pair has independently verified comparison outcomes here.

## Advanced options

This migration supplies no property-based selection settings.

## Hardware requirements

The catalog lists CPU. The standalone operation has no verified device support or memory measurements.

## Limitations

The comparison script has no confirmed runtime or independently verified decision semantics. Property-based filtering is excluded.

## Troubleshooting

Preserve missing units and source labels as unknown in old reports. A missing comparison carries no measured value.

## License

The previous ZymeForge source reference provides no verified license for the script or for reuse of property reports. See the [license record](license.yaml).

## References

The inventory identifies a prior entry script and records its digest. No standalone environment was verified.

The original catalog cites [ZymeForge catalog reference](https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_filter/reference_property_filter). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: reference_property_filter
legacy_category: candidate_filter
legacy_version: strict-recorded-wt-predictions-2
catalog_version: strict-recorded-wt-predictions-2
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: script
legacy_handler: zymeforge.harness.property_comparison:reference_property_filter
entrypoint_sha256: 4299d5c16d036121111f1854b9550d8221335ee5145a1445d6863cd11641b1a8
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: unconfirmed
  weight_files: 0
references:
- https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_filter/reference_property_filter
reference_scope: Catalog references only. Online availability and release identity were not checked.
```

### License

```yaml
legacy_operation: reference_property_filter
adapter: unverified
evidence: The previous ZymeForge source reference provides no verified license for the script or for reuse of property
  reports.
weights: No weight file recorded for this registration.
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_reference_property_filter,
  title = {{ZymeForge} legacy registration for {Reference property filter}},
  howpublished = {Legacy operation inventory},
  note = {Registration label strict-recorded-wt-predictions-2. Preflight record dated 2026-12-17.}
}
```
