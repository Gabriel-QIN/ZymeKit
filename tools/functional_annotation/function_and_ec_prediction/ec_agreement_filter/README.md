# Archived HIT-EC label agreement

## Overview

Count agreements, disagreements and unresolved pairs at four EC levels in two aligned columns of historical labels. The result contains only totals.

## Background

The legacy registration `ec_agreement_filter` identifies HIT-EC through version `hit-ec-top1-reference-2`. Its metadata defines no paired export format. This standalone summary uses an independent TSV convention. It does not reproduce historical decisions.

## Applications

Audit whether two archived columns retain the same EC prefixes after a report migration. Keep archive provenance and record alignment separately.

## Installation

From this directory run `./install.sh --check` with Python 3.10 or newer. Tested on Linux with Python 3.13.12. The installer prefers `$TOOL_PREFIX/bin/python`, then `PYTHON_BIN` or `python3`. Relative prefixes resolve from the calling directory. To create a fresh Conda prefix with the configured HTTPS_PROXY, use the following commands.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-ec-agreement"
./install.sh
"$TOOL_PREFIX/bin/python" test_api.py
```

## Model weights and dependencies

Only the Python standard library is used. The [Conda requirements](requirements.txt) select Python 3.13. There are no model files, databases or runtime downloads.

## Python API

`run(tsv: str) -> dict` raises `ValueError` for invalid table contents. `call(tsv: str) -> dict` returns `tool`, `ok` and either `result` or `error`. The CLI reads a JSON request from stdin and returns the same envelope with exit status 0 for success and 1 for failure.

## Input parameters

| Argument | Type | Required | Meaning |
|---|---|---|---|
| `tsv` | str | yes | Up to 65,536 characters including the header and at least two pairs. |

Use unquoted tab-separated columns `hit_ec_a` and `hit_ec_b` in that order, with LF or CRLF endings. Each label has four dot-separated positive decimal components without leading zeros. The first component ranges from 1 to 7. Use trailing dashes for unknown components as in `2.7.-.-`, or a single `-` for an absent label.

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| `operation` | string | Always `summarize_archived_ec_agreement`. |
| `inference_executed` | boolean | Always false. |
| `pair_count` | integer | All data rows, including duplicates. |
| `levels` | array | Four count objects in ascending `level` order from 1 to 4. |

At each level, `unresolved` counts pairs where either label lacks a component through that level. For all remaining pairs, `agree` counts equal prefixes and `disagree` counts unequal prefixes. The three counts sum to `pair_count` at each level.

## Usage examples

The six illustrative pairs in [pairs.tsv](examples/pairs.tsv) include a partial label and a missing label. [example.py](example.py) decodes the complete UTF-8 file into the [JSON request](examples/request.json) without changing row order. Run `python example.py` or `python api.py < examples/request.json`.

```python
from api import run
from example import request

summary = run(**request)
assert summary["input_count"] == 3
assert summary["retained_count"] == 2
assert summary["rejected_count"] == 1
```

## Advanced options

There are no options. Row order leaves the totals unchanged when both columns move together.

## Hardware requirements

CPU only. Memory scales with table size. Peak memory was not measured.

## Limitations

The API accepts pre-aligned labels only. It cannot establish their producer, validate EC assignments against a database or interpret raw HIT-EC traces. It performs no inference, ranking or filtering.

## Troubleshooting

A label such as `1.-.1.-` raises a format error because an unknown component interrupts the prefix. Check the archive and supply only its confirmed prefix with trailing dashes. See the [schema](schema.json) and [tests](test_api.py).

## License

The example is synthetic. The original script and third-party annotations have unverified terms. See the [license record](license.yaml).

## References

[EC nomenclature](https://iubmb.qmul.ac.uk/enzyme/) · [HIT-EC project](https://github.com/datax-lab/HIT-EC) · [Legacy registration](https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_filter/ec_agreement_filter) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: ec_agreement_filter
legacy_category: candidate_filter
legacy_version: hit-ec-top1-reference-2
catalog_version: hit-ec-top1-reference-2
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: script
legacy_handler: zymeforge.harness.reference_selection:ec_agreement_filter
entrypoint_sha256: f7b57f57232897fbadd55d6552c62efaa14b4aaf2e9edbf809c4e859e40c1a89
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: unconfirmed
  weight_files: 0
references:
- https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_filter/ec_agreement_filter
reference_scope: Catalog references only. Online availability and release identity were not checked.
```

### License

```yaml
legacy_operation: ec_agreement_filter
adapter: unverified
evidence: The original field points to the earlier ZymeForge script. Terms for that script and transferred HIT-EC
  annotations are unverified.
weights: No weight file recorded for this registration.
data: Synthetic label pairs only. External archive terms remain unverified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Independent summary code, illustrative pairs, tests, documentation and provenance records.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_ec_agreement_filter,
  title = {{ZymeForge} legacy registration for {EC agreement filter}},
  howpublished = {Legacy operation inventory},
  note = {Registration label hit-ec-top1-reference-2. Preflight record dated 2026-12-17.}
}
```
