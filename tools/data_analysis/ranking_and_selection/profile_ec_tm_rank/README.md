# Profile EC and Tm ranking

## What It Does

**PENDING** · This directory preserves a migration record for `profile_ec_tm_rank`, a historical ranking registration that combined enzyme classification (EC) annotations with melting-temperature ($T_m$) records. No executable ranking API is currently published here.

## How It Works

Although the registered category refers to candidate filtering while the script name and source location refer to ranking, both labels point to this single archived registration (`clean-top1-4-to-3-tm25-35-1`). Maintaining this record prevents double-counting when auditing legacy selection pipelines.

## Applications

Resolve an apparent discrepancy between archived ranking and filter labels without double-counting a registration.

## Installation

The previous runtime remains unconfirmed. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

The inventory counted no model weights for this script. It provides no independent provenance for any associated classification or temperature data.

## Python API

The old script has no documented standalone replacement here. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

The description refers to stored annotations. Their compatibility across records has no independent test.

## Output parameters

The catalog refers to a list of decisions and associated records. Their order and fields have no supported public schema.

## Usage examples

No checked ranking example or prioritized collection accompanies this record.

## Advanced options

Ranking and selection settings are outside this review. The legacy version string is preserved solely for identification.

## Hardware requirements

The catalog lists CPU. The standalone operation has no verified device support or memory measurements.

## Limitations

The profile script has an unconfirmed runtime. Classification and temperature ranking remain outside this migration.

## Troubleshooting

When reconciling duplicate entries, compare the operation key and recorded digest. A category label alone can obscure their shared identity.

## License

The source field identifies a ZymeForge development branch. There is no verified license record for the ranking script or inherited annotations. See the [license record](license.yaml).

## References

The inventory identifies a prior entry script and records its digest. No standalone environment was verified.

The original catalog cites [ZymeForge catalog reference](https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/candidate_ranking/profile_ec_tm_rank). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: profile_ec_tm_rank
legacy_category: candidate_filter
legacy_version: clean-top1-4-to-3-tm25-35-1
catalog_version: clean-top1-4-to-3-tm25-35-1
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: script
legacy_handler: zymeforge.harness.profile_selection:profile_ec_tm_rank
entrypoint_sha256: f7d700ea14aaebe83baf3d5160ebab492a8ac510947ec0f42c7f304871b92f6d
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: unconfirmed
  weight_files: 0
references:
- https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/candidate_ranking/profile_ec_tm_rank
reference_scope: Catalog references only. Online availability and release identity were not checked.
```

### License

```yaml
legacy_operation: profile_ec_tm_rank
adapter: unverified
evidence: The source field identifies a ZymeForge development branch. There is no verified license record for the
  ranking script or inherited annotations.
weights: No weight file recorded for this registration.
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_profile_ec_tm_rank,
  title = {{ZymeForge} legacy registration for {Profile EC and Tm ranking}},
  howpublished = {Legacy operation inventory},
  note = {Registration label clean-top1-4-to-3-tm25-35-1. Preflight record dated 2026-12-17.}
}
```
