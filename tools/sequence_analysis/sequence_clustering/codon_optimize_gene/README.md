# Gene codon optimization

## Overview

`codon_optimize_gene` is a standalone, deterministic Python standard-library tool for reverse-translating and codon-optimizing protein sequences for expression in *E. coli* (`e_coli`), *S. cerevisiae* (`yeast`), or human (`human`) hosts.

## Background

Synonymous codon choice strongly influences translation efficiency, GC content, and downstream cloning compatibility. This toolkit uses embedded relative synonymous codon-usage tables derived from published host reference summaries and performs deterministic synonymous swaps to break requested restriction sites while verifying exact translation fidelity.

## Applications

- Preparing coding sequences for heterologous enzyme expression in *E. coli*, yeast, or human cells.
- Avoiding common cloning restriction sites (`EcoRI`, `BamHI`, `HindIII`, `XhoI`, `NdeI`, `BsaI`, `BsmBI`, `NotI`) or custom DNA motifs.
- Auditing GC content and relative Codon Adaptation Index (CAI) before gene synthesis.

## Installation

No external packages are required. Verify the toolkit using Python 3:

```bash
chmod +x install.sh
./install.sh --check
```

## Model weights and dependencies

No model weights or network downloads are required. The toolkit uses only the Python standard library.

## Python API

Import `run` or `call` from `api.py`. `call` wraps `run` and returns `{"ok": true, "tool": "codon_optimize_gene", "result": ...}` on success or `{"ok": false, "tool": "codon_optimize_gene", "error": ...}` on failure.

## Input parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `protein_sequence` | `string` | required | Amino-acid sequence (20 standard residues plus optional `*`). |
| `host` | `string` | `"e_coli"` | Target host: `"e_coli"`, `"yeast"`, or `"human"`. |
| `avoid_sites` | `array \| null` | `null` | Restriction enzyme names or raw DNA motifs (ACGT, length >= 4). |
| `seed` | `integer` | `0` | Deterministic seed for restriction-site breaking swaps. |
| `include_stop` | `boolean` | `true` | Append a host-preferred stop codon if absent. |

## Output parameters

Returns `operation`, `host`, `seed`, `protein_length`, `dna_length`, `dna_sequence`, `gc_content`, `cai`, `avoided_sites`, `remaining_sites`, and `translation_verified`.

## Usage examples

```python
from api import run

result = run(
    protein_sequence="MKTAYIAKQRQISFV",
    host="e_coli",
    avoid_sites=["EcoRI", "BamHI"],
    seed=42,
)
assert result["translation_verified"] is True
assert result["remaining_sites"] == []
```

## Advanced options

Pass custom raw DNA motifs (for example, `["GAATTC", "GGTCTC"]`) in `avoid_sites` or change `seed` to explore alternative synonymous swap orders when breaking overlapping sites.

## Hardware requirements

CPU only; runs in milliseconds with negligible memory usage.

## Limitations

The embedded tables are compact reference summaries and do not model mRNA secondary structure, ribosome pause sites, cryptic splice sites, or host-specific promoter/terminator elements.

## Troubleshooting

Ensure `protein_sequence` contains only the 20 standard amino-acid letters (plus optional terminal `*`). If a requested motif cannot be eliminated without altering the protein sequence, it is reported in `remaining_sites`.

## License

The Kazusa resource is a database citation. See [license.yaml](license.yaml).

## References

- [Kazusa codon usage database](https://www.kazusa.or.jp/codon/)

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: codon_optimize_gene
legacy_category: data_preparation
legacy_version: local-codon-frequency-1
catalog_version: local-codon-frequency-1
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: registry
legacy_handler: zymeforge.harness.gene_design:codon_optimize_gene
entrypoint_sha256: null
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: unconfirmed
  weight_files: 0
references:
- https://www.kazusa.or.jp/codon/
reference_scope: Catalog references only. Online availability and release identity were not checked.
```

### License

```yaml
legacy_operation: codon_optimize_gene
adapter: unverified
evidence: The Kazusa resource is a database citation. Terms for the legacy handler and any historical table snapshot
  remain unverified.
weights: No weight file recorded for this registration.
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_codon_optimize_gene,
  title = {{ZymeForge} legacy registration for {Gene codon optimization}},
  howpublished = {Legacy operation inventory},
  note = {Registration label local-codon-frequency-1. Preflight record dated 2026-12-17.}
}
```
