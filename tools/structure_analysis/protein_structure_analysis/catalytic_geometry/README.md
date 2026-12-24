# Catalytic geometry

## Overview

**PENDING** · Migration record for `catalytic_geometry`. The old registration describes a geometric annotation of mapped catalytic atoms in stored structures.

## Background

The catalog distinguishes C-alpha displacement from heavy-atom displacement. It records missing atoms as unevaluated. The recorded version label is `global-ca-catalytic-2`.

## Applications

Interpret the scope of historical geometry annotations without treating a missing value as zero displacement.

## Installation

The previous runtime remains unconfirmed. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

No checkpoint is listed. UniProt and M-CSA appear as provenance references. Neither a source release nor the mapping data is included.

## Python API

The former handler belonged to the host registry. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

The description refers to coordinates and a numbered reference. A portable coordinate and numbering contract has yet to be verified.

## Output parameters

The catalog names two RMSD annotations. Their units, field names and missing-value representation have no verified standalone schema.

## Usage examples

No reference structure pair or independently checked RMSD example is available here.

## Advanced options

The old record distinguishes global from local fitting. This directory exposes no fitting options.

## Hardware requirements

The catalog lists CPU. The standalone operation has no verified device support or memory measurements.

## Limitations

The host registration describes geometry annotations. Atom correspondence, missing-atom handling and independent execution remain unverified.

## Troubleshooting

If an old report lacks one of the RMSD values, preserve its evaluation status and the original numbering metadata.

## License

UniProt and M-CSA are data references. The records contain no license grant for the geometry handler or a specific dataset release. See the [license record](license.yaml).

## References

The inventory records a host registration without a standalone entry script digest.

The original catalog cites [UniProt](https://www.uniprot.org/) · [M-CSA](https://www.ebi.ac.uk/thornton-srv/m-csa/). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: catalytic_geometry
legacy_category: structure_validation
legacy_version: global-ca-catalytic-2
catalog_version: global-ca-catalytic-2
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: registry
legacy_handler: zymeforge.harness.catalytic_geometry:annotate_catalytic_geometry
entrypoint_sha256: null
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: unconfirmed
  weight_files: 0
references:
- https://www.uniprot.org/
- https://www.ebi.ac.uk/thornton-srv/m-csa/
reference_scope: Catalog references only. Online availability and release identity were not checked.
```

### License

```yaml
legacy_operation: catalytic_geometry
adapter: unverified
evidence: UniProt and M-CSA are data references. The records contain no license grant for the geometry handler or
  a specific dataset release.
weights: No weight file recorded for this registration.
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_catalytic_geometry,
  title = {{ZymeForge} legacy registration for {Catalytic geometry}},
  howpublished = {Legacy operation inventory},
  note = {Registration label global-ca-catalytic-2. Preflight record dated 2026-12-17.}
}
```
