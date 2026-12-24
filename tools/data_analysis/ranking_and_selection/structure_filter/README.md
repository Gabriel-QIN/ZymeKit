# Structure evidence filter

## What It Does

**PENDING** · This directory preserves a migration record for `structure_filter`, a legacy dispatcher entry that recorded candidate filtering decisions tied to structural evidence. No executable structure-filtering API is currently published here.

## How It Works

The archived record carries the version label `evidence-threshold-2` under a generic filtering category, without specifying individual structural evidence fields in the catalog. It is kept distinct from named structure-quality assessment methods so historical decision logs remain traceable.

## Applications

Identify the difference between archived filter decisions and a structure-quality assessment from a named method.

## Installation

The previous inventory found a Python interpreter. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

The inventory records a Python dispatcher and no weight files. The original evidence providers and their releases remain unidentified.

## Python API

The previous dispatcher has no standalone replacement here. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

The old catalog identifies host records only. A field-level structure-evidence contract has yet to be verified.

## Output parameters

The earlier description lists decisions as an object and refers to accompanying records. It does not establish how missing evidence was recorded.

## Usage examples

No verified evidence record with a corresponding historical decision accompanies this documentation.

## Advanced options

There are no active structure-selection controls.

## Hardware requirements

The catalog lists CPU. The standalone operation has no verified device support or memory measurements.

## Limitations

The general structure filter has no verified evidence schema or independent decision test. This migration excludes structure-based selection.

## Troubleshooting

A missing decision object is distinct from a failed structural assessment. Retain the original report type when reviewing an incomplete archive.

## License

The catalog names a ZymeForge development location. The dispatcher and supporting evidence have no verified license in the supplied records. See the [license record](license.yaml).

## References

The inventory identifies a Python dispatcher. Its digest covers the dispatcher file only.

The original catalog cites [ZymeForge catalog reference](https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/structure_scoring/structure_filter). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: structure_filter
legacy_category: candidate_filter
legacy_version: evidence-threshold-2
catalog_version: evidence-threshold-2
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: dispatcher
legacy_handler: zymeforge.harness.filters:structure_filter
entrypoint_sha256: 1d51571f316e93815e5d7d8484f49e5e33cd7e0e387b2c79e287edf117e57651
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: python
  weight_files: 0
references:
- https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/structure_scoring/structure_filter
reference_scope: Catalog references only. Online availability and release identity were not checked.
```

### License

```yaml
legacy_operation: structure_filter
adapter: unverified
evidence: The catalog names a ZymeForge development location. The dispatcher and supporting evidence have no verified
  license in the supplied records.
weights: No weight file recorded for this registration.
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_structure_filter,
  title = {{ZymeForge} legacy registration for {Structure evidence filter}},
  howpublished = {Legacy operation inventory},
  note = {Registration label evidence-threshold-2. Preflight record dated 2026-12-17.}
}
```
