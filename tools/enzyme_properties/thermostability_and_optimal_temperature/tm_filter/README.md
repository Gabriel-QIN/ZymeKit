# Melting temperature filter

## Overview

**PENDING** · This directory is a documentation-only migration record for `tm_filter`, a legacy candidate-filtering dispatcher that applied Celsius threshold decisions to predicted melting temperatures ($T_m$). No standalone Python or MCP implementation is currently provided here; this record preserves provenance and version metadata (`predicted-celsius-threshold-1`) so historical decision outputs can be distinguished from experimental $T_m$ measurements.

## Background

The historical version label identifies Celsius predictions. In this record the abbreviation Tm refers to melting temperature. The recorded version label is `predicted-celsius-threshold-1`.

## Applications

Distinguish a historical melting-temperature decision record from an experimental measurement or a structural similarity value.

## Installation

The previous inventory found a Python interpreter. The legacy preflight on 2026-12-17 reported `preflight_ready`. No independent installer or installation test is available for this key.

## Model weights and dependencies

The dispatcher has no recorded weight file. The inventory cannot establish which model or software version produced an archived temperature estimate.

## Python API

The previous dispatcher has no standalone replacement here. This directory contains documentation only. No Python or MCP call is available.

## Input parameters

The catalog mentions stored records. No standalone representation of the source estimate or its uncertainty is supported.

## Output parameters

The earlier description refers to decisions and associated records. The format has no independently verified treatment of missing temperature evidence.

## Usage examples

No evaluated temperature comparison or checked decision example is distributed here.

## Advanced options

This migration supplies no temperature-based selection controls.

## Hardware requirements

The catalog lists CPU. The standalone operation has no verified device support or memory measurements.

## Limitations

The melting-temperature dispatcher lacks an independent decision test. Filtering by predicted properties remains outside this migration.

## Troubleshooting

Retain units and prediction provenance when interpreting an old report. A missing temperature cannot be treated as zero degrees.

## License

The catalog gives a ZymeForge source location. The dispatcher, model-specific output and archived reports have no verified redistribution terms here. See the [license record](license.yaml).

## References

The inventory identifies a Python dispatcher. Its digest covers the dispatcher file only.

The original catalog cites [ZymeForge catalog reference](https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/Tm/tm_filter). These links were recorded offline.

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources & Citation

**Source**:
- https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/Tm/tm_filter

**Citation**:
```bibtex
@misc{zymeforge_tm_filter,
  title = {{ZymeForge} legacy registration for {Melting temperature filter}},
  howpublished = {Legacy operation inventory},
  note = {Registration label predicted-celsius-threshold-1. Preflight record dated 2026-12-17.}
}
```
