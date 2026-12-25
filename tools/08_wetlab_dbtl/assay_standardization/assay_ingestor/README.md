# Assay Ingestor

![Assay Ingestor Banner](assets/banner.jpg)

**Assay Ingestor** standardizes heterogeneous wet-lab enzyme characterization sheets (`.csv`, `.tsv`, `.xlsx`, or structured JSON records) into reproducible Design-Build-Test-Learn (DBTL) datasets. It harmonizes common benchtop column aliases across soluble expression, specific activity, melting and aggregation temperatures ($T_m$, $T_{\text{agg}}$), assay buffer conditions (`pH` and temperature), plate identifiers, and control roles (`blank`, `WT`, `positive_control`, and `variant`), while binding each variant to its verified sequence identity via SHA-256 digests.

For every assay plate $p$, Assay Ingestor computes mean `blank` background baselines and wild-type (`WT`) reference baselines (falling back to a global wild-type baseline when a plate omits `WT` controls), subtracts plate-matched background with zero-clamping, normalizes activity and soluble expression fold-changes against wild type, and computes thermal shifts ($\Delta T_m$):

$$a^{\text{net}}_{i} = \max\!\left(0,\, a_i - \bar{a}_{\text{blank},p}\right), \qquad \mathrm{FC}_{i} = \frac{a^{\text{net}}_{i}}{\bar{a}^{\text{net}}_{\text{WT},p}}, \qquad \Delta T_{m,i} = T_{m,i} - \bar{T}_{m,\text{WT},p}$$

Replicated variants are audited via the sample coefficient of variation ($\mathrm{CV} = s / |\bar{x}|$) across net specific activity and $T_m$, flagging groups that exceed `cv_threshold`. In parallel, sequence lineage checks verify supplied sequences against optional `lineage_manifest` SHA-256 digests or reconstruct expected sequences by applying parsed point mutations (`[WT][Pos][Mut]`) onto `wt_sequence`, surfacing explicit diagnostics (`wt_mismatch`, `out_of_range`, `invalid_syntax`, `sequence_divergence`, or `sha256_mismatch`).

In iterative enzyme engineering campaigns—such as glycoside hydrolase (GH) xylanase thermostability and reducing-sugar activity screens or PET hydrolase (PETase / FAST-PETase benchmark) depolymerization panels—Assay Ingestor eliminates inter-plate baseline drift, isolates noisy replicate wells before model fitting, and outputs lineage-verified tables ready for `zero_shot_calibrator` and `active_learning_bo`.

**In ZymeKit:** The standalone wrapper runs locally in pure Python (using `openpyxl` when installed or an embedded OOXML ZIP/XML fallback for `.xlsx` files) with no external binaries or model weights. Invoking the CLI with `--ndjson` streams structured lifecycle events (`VALIDATING`, `READY_TO_EXECUTE`, `EXECUTING`, `EVALUATING`, `SUCCEEDED_FULL`, and `FAILED` on CLI error); when `output_dir` or `--out` is specified, it writes `normalized_assay.json`, `normalized_assay.csv`, `results.json`, and `events.ndjson` (plus `response.json` under `--ndjson`). Missing files, conflicting input sources, non-canonical amino acids, or non-finite values fail honestly with structured `INVALID_INPUT` or `EXECUTION_FAILED` envelopes.

## Installation & Model Weights

- **Check environment:** `bash install.sh --check`
- **Install Python dependencies:** `bash install.sh` (installs `numpy>=1.24` and `pandas>=2.0` from `requirements.txt`; core `.csv`, `.tsv`, `.json`, and fallback `.xlsx` parsing rely only on the Python standard library, with optional `openpyxl` for native Excel reading).
- **Model weights:** None required; no environment variables are needed.

## Quickstart

Run via the unified ZymeKit CLI:

```bash
python zymekit.py verify assay_ingestor
python zymekit.py run assay_ingestor --example
python zymekit.py run assay_ingestor --file tools/08_wetlab_dbtl/assay_standardization/assay_ingestor/examples/request.json
```

Run standalone from this toolkit directory (with optional artifact directory and NDJSON streaming):

```bash
cd tools/08_wetlab_dbtl/assay_standardization/assay_ingestor
python api.py --file examples/request.json
python api.py --file examples/request.json --out ./out --ndjson
```

Programmatic Python execution:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["non_blank_variants"], result["lineage_verified_count"])
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `assay_path` | `string \| null` | Conditional | `null` | Path to a `.csv`, `.tsv`, `.xlsx`, or `.json` wet-lab assay table (provide exactly one of `assay_path`, `csv_text`, or `records`). |
| `csv_text` | `string \| null` | Conditional | `null` | Inline CSV assay table text (mutually exclusive with `assay_path` and `records`). |
| `records` | `array<object> \| null` | Conditional | `null` | Inline list of raw assay row objects (mutually exclusive with `assay_path` and `csv_text`). |
| `wt_sequence` | `string \| null` | No | `null` | Reference wild-type amino acid sequence ($\ge 10$ canonical residues) used to verify mutation codes and SHA-256 lineage. |
| `lineage_manifest` | `object \| null` | No | `null` | Optional mapping from `lineage_id` to expected SHA-256 hex digest. |
| `column_map` | `object \| null` | No | `null` | Optional mapping from canonical field names to custom table column headers. |
| `enzyme_system` | `string` | No | `'general'` | Enzyme family benchmark context: `'xylanase_gh'`, `'petase_hydrolase'`, or `'general'`. |
| `cv_threshold` | `number` | No | `0.15` | Replicate coefficient of variation threshold (`0.01` to `1.0`) triggering `high_cv_warning`. |
| `output_dir` | `string \| null` | No | `null` | Optional directory to write `normalized_assay.json`, `normalized_assay.csv`, `results.json`, and `events.ndjson`. |

| Output Field | Type | Description |
|---|---|---|
| `tool` | `string` | Fixed tool identifier (`'assay_ingestor'`). |
| `enzyme_system` | `string` | Enzyme family benchmark context used for the run. |
| `wt_sequence_sha256` | `string \| null` | SHA-256 hex digest of `wt_sequence` when supplied, otherwise `null`. |
| `total_rows` | `integer` | Total parsed rows including blank and wild-type controls. |
| `non_blank_variants` | `integer` | Count of normalized rows whose `control_role` is not `'blank'`. |
| `plates` | `object` | Per-plate baselines (`blank_activity`, `blank_soluble_expression`, `wt_net_activity`, `wt_tm_celsius`, `wt_net_soluble_expression`). |
| `lineage_verified_count` | `integer` | Number of non-blank records passing sequence/mutation lineage checks with no issues. |
| `lineage_mismatch_count` | `integer` | Count of records flagged with sequence, mutation, or SHA-256 lineage mismatches. |
| `lineage_mismatches` | `array<string>` | List of `variant_id` values with lineage issues. |
| `high_cv_warning_count` | `integer` | Number of replicated variant groups exceeding `cv_threshold`. |
| `high_cv_warnings` | `array<object>` | Warning summaries (`variant_id`, `cv`, `replicates`) for high-variance groups. |
| `normalized_records` | `array<object>` | Standardized per-row records including lineage status, `delta_tm_celsius`, `net_specific_activity`, `activity_fold_change`, `soluble_fold_change`, assay conditions, and replicate CV flags. |
| `lifecycle_events` | `array<object>` | Ordered stage telemetry records (`event`, `tool`, `stage`, `detail`, `ts`). |

## Limitations & Troubleshooting

- **Single input source:** Supply exactly one of `assay_path`, `csv_text`, or `records`; providing zero or multiple sources returns `INVALID_INPUT`.
- **Workbook sheets:** `.xlsx` ingestion reads the active (or first) worksheet only; export multi-sheet workbooks to individual sheets or CSV if needed.
- **Qualitative expression grades:** Non-numeric `soluble_expression` entries (such as gel band grades) are preserved in `soluble_expression_grade` while numeric fold-change normalization is skipped for those rows.

## Sources & Citation

**Source**:
- https://github.com/Gabriel-QIN/ZymeKit

**License**: Apache-2.0
