# Mutation rank fusion

## What It Does

`mutation_rank_fusion` is a standalone Python standard-library tool that combines multiple ranked enzyme mutation candidate lists into a single consensus ranking using weighted Reciprocal Rank Fusion (RRF). It is designed for enzyme engineering workflows where predictions from diverse models must be aggregated cleanly without distorting incompatible raw score scales or imputing missing values.

In ZymeKit, the API accepts multiple per-method ranked mutation lists with optional weights and smoothing parameter `k`, returning a fused shortlist that explicitly retains each method's original rank, raw score, and `null` missingness.

## How It Works

For each mutation candidate, weighted Reciprocal Rank Fusion sums $\sum_m w_m / (k + r_m)$ across all ranking methods $m$ in which the candidate appears, where $r_m$ is its 1-based rank and $k$ dampens extreme top-rank variance. Absent entries remain explicitly marked as `null` rather than being imputed as zero, preserving full provenance for downstream review.

## Applications

- Combining inverse-folding, stability, and evolution-based mutation rankings into one consensus shortlist.
- Preserving per-method ranks, raw scores, and absent entries without imputing zeros.

## Installation

No external packages are required. Verify the toolkit using Python 3:

```bash
chmod +x install.sh
./install.sh --check
```

## Model weights and dependencies

No model weights or network downloads are required. The toolkit uses only the Python standard library.

## Python API

Import `run` or `call` from `api.py`. `call` wraps `run` and returns `{"ok": true, "tool": "mutation_rank_fusion", "result": ...}` on success or `{"ok": false, "tool": "mutation_rank_fusion", "error": ...}` on failure.

## Input parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `rankings` | `object` | required | Mapping from method name to a non-empty list of mutation IDs or objects with `mutation`, optional `rank`, and optional `score`. |
| `k` | `integer` | `60` | RRF smoothing constant. |
| `weights` | `object \| null` | `null` | Optional positive per-method weights (defaults to `1.0`). |
| `top_k` | `integer \| null` | `null` | Optional maximum number of fused candidates to return. |

## Output parameters

Returns `operation`, `k`, `methods`, `weights`, `total_candidates`, and `fused_ranking` (each entry containing `fused_rank`, `mutation`, `rrf_score`, `methods_present`, `ranks`, and `scores`).

## Usage examples

```python
from api import run

result = run(
    rankings={
        "proteinmpnn": [{"mutation": "A12V", "score": 1.4}, {"mutation": "G45S", "score": 1.1}],
        "unzipro": ["G45S", "A12V"],
    },
    k=60,
)
assert result["total_candidates"] == 2
assert result["fused_ranking"][0]["mutation"] in ("A12V", "G45S")
```

## Advanced options

Supply custom positive `weights` per method, adjust the smoothing constant `k`, or pass `top_k` to truncate the returned consensus table.

## Hardware requirements

CPU only; runs in milliseconds with negligible memory usage.

## Limitations

Fused RRF scores are consensus ranking indices, not calibrated experimental fitness or stability measurements.

## Troubleshooting

Each method list must contain unique non-empty mutation IDs, and all provided scores must be finite numbers (or `null`/omitted).

## License

References to ProteinMPNN and unZipro do not license archived scores. See [license.yaml](license.yaml).

## References

- [ProteinMPNN](https://github.com/dauparas/ProteinMPNN)
- [unZipro](https://github.com/Gabriel-QIN/unZipro)

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: mutation_rank_fusion
legacy_category: candidate_ranking
legacy_version: rank-fusion-1
catalog_version: rank-fusion-1
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: registry
legacy_handler: zymeforge.harness.mutation_scoring:mutation_rank_fusion
entrypoint_sha256: null
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: unconfirmed
  weight_files: 0
references:
- https://github.com/dauparas/ProteinMPNN
- https://github.com/Gabriel-QIN/unZipro
reference_scope: Catalog references only. Online availability and release identity were not checked.
```

### License

```yaml
legacy_operation: mutation_rank_fusion
adapter: unverified
evidence: References to ProteinMPNN and unZipro do not license the fusion handler or any archived scores. The registration
  supplies no independent grant.
weights: No weight file recorded for this registration.
data: No data supplied. Usage and redistribution terms not verified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Documentation and provenance records only.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_mutation_rank_fusion,
  title = {{ZymeForge} legacy registration for {Mutation rank fusion}},
  howpublished = {Legacy operation inventory},
  note = {Registration label rank-fusion-1. Preflight record dated 2026-12-17.}
}
```
