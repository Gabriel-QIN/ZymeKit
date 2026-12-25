# Dark Matter Novelty Auditor

![Dark Matter Novelty Auditor Banner](assets/banner.jpg)

**Dark Matter Novelty Auditor** reconciles sequence novelty against curated enzyme benchmarks, trimmed core-domain structural foldability (`core_pLDDT`), 3D fold similarity (`max_tm_score`), and active-site catalytic triad or dyad geometry to separate genuine foldable dark-matter enzymes from disordered decoys and benchmark leakage.

Each candidate is assigned to one of four sequence-novelty tiers (`novel_dark_family_candidate` below `novel_identity_cutoff`, `divergent_homolog` up to `known_identity_cutoff` or when `core_domain_complete=false`, `known_family_member` up to `leakage_identity_cutoff`, and quarantined `benchmark_leakage_control` at or above `leakage_identity_cutoff`). When PDB coordinates are provided, the auditor extracts `CA` B-factors (auto-scaling `[0, 1]` confidence to `[0, 100]`), trims 10% N- and C-terminal residues for `core_pLDDT`, and checks 3D catalytic atom distances—requiring `Ser(OG)–His(NE2/ND1) <= 5.5 Å` and `His–Asp(OD1/OD2) <= 5.5 Å` for `petase_hydrolase`/`general`, or `Glu(OE1/OE2)–Glu` within `3.2–11.8 Å` across $|\Delta i| \ge 15$ residues for `xylanase_gh`. Candidates with `core_pLDDT < disorder_plddt_cutoff` are automatically rejected into `DISORDERED_FALSE_NOVELTY`, while foldable, catalytically intact novel candidates pass into `GOLDEN_DARK_MATTER`:

$$\mathrm{GOLDEN\_DARK\_MATTER}(c) \iff \left(I_{\max} < \tau_{\text{novel}}\right) \land \left(\mathrm{pLDDT}_{\text{core}} \ge \tau_{\text{golden}}\right) \land G_{\text{cat}}(c) \land C_{\text{core}}(c)$$

In metagenomic dark-matter enzyme discovery, Dark Matter Novelty Auditor acts as the final pre-synthesis verification gate across GH xylanase and PETase campaigns. By enforcing 3D catalytic triad (`Ser-His-Asp`) and retaining/inverting glycoside hydrolase (`Glu-Glu`) geometry alongside foldability and leakage quarantine, it prevents both intrinsically disordered orphan fragments and near-identical positive controls (such as *Is*PETase homologs) from inflating apparent discovery rates.

**In ZymeKit:** The standalone wrapper runs purely offline using the Python standard library over candidate JSON records and optional PDB files or inline coordinates, emits NDJSON lifecycle events (`VALIDATING`, `READY_TO_EXECUTE`, `EXECUTING`, `EVALUATING`, `SUCCEEDED_FULL`, streamable via `--ndjson`), writes `dark_matter_candidates.csv`, `dark_matter_audit.json`, `results.json`, and `events.ndjson` when `output_dir` (`--out`) is provided, and fails cleanly with `INVALID_INPUT` for empty candidate lists, missing `candidate_id`, or PDB structures lacking `CA` atoms.

## Installation & Model Weights

- **Check environment**: `bash install.sh --check`
- **Dependencies**: Pure Python standard library (`math`, `csv`, `json`); no external binaries, third-party packages, or model weights are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify dark_matter_novelty_auditor
python zymekit.py run dark_matter_novelty_auditor --example
python zymekit.py run dark_matter_novelty_auditor --file tools/09_metagenomic_dark_matter/novelty_auditing/dark_matter_novelty_auditor/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["golden_dark_candidate_count"], result["tier_counts"], result["quadrant_counts"])
```

```bash
cd tools/09_metagenomic_dark_matter/novelty_auditing/dark_matter_novelty_auditor
python api.py --file examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `candidates` | `array<object>` | Yes | `—` | Non-empty list of candidate audit objects (`candidate_id` required; accepts `max_seq_identity_pct` or `identity_fraction`, `max_tm_score`, `core_domain_complete`, `mean_plddt`, `core_plddt`, `pdb_path`/`pdb_text`, `catalytic_gate_passed`, `catalytic_geometry_detail`, `motif_conserved`). |
| `enzyme_class` | `string` | No | `"petase_hydrolase"` | Catalytic geometry rule set for PDB auditing: `"petase_hydrolase"` (`Ser-His-Asp`), `"xylanase_gh"` (`Glu-Glu`), or `"general"`. |
| `novel_identity_cutoff` | `number` | No | `30.0` | Upper sequence-identity percentage (`0.0`–`100.0`) defining `novel_dark_family_candidate`. |
| `known_identity_cutoff` | `number` | No | `60.0` | Sequence-identity percentage (`0.0`–`100.0`) separating `divergent_homolog` from `known_family_member`. |
| `leakage_identity_cutoff` | `number` | No | `90.0` | Sequence-identity percentage (`0.0`–`100.0`) at or above which candidates are quarantined as `benchmark_leakage_control`. |
| `disorder_plddt_cutoff` | `number` | No | `65.0` | Minimum `core_pLDDT` threshold (`0.0`–`100.0`) below which candidates are rejected as `DISORDERED_FALSE_NOVELTY`. |
| `golden_plddt_cutoff` | `number` | No | `75.0` | Minimum `core_pLDDT` threshold (`0.0`–`100.0`) required for `GOLDEN_DARK_MATTER` or `DIVERGENT_FOLDABLE` acceptance. |
| `output_dir` | `string \| null` | No | `null` | Optional output directory for writing `dark_matter_candidates.csv`, `dark_matter_audit.json`, `results.json`, and `events.ndjson`. |

| Output Field | Type | Description |
|---|---|---|
| `tool` | `string` | Fixed tool identifier (`"dark_matter_novelty_auditor"`). |
| `enzyme_class` | `string` | Catalytic geometry rule set applied during auditing. |
| `total_candidates` | `integer` | Total candidate records audited. |
| `golden_dark_candidate_count` | `integer` | Count of candidates passing all gates into `GOLDEN_DARK_MATTER`. |
| `disordered_rejected_count` | `integer` | Count of candidates rejected into `DISORDERED_FALSE_NOVELTY`. |
| `leakage_control_count` | `integer` | Count of candidates quarantined as `benchmark_leakage_control`. |
| `tier_counts` | `object` | Counts per novelty tier (`novel_dark_family_candidate`, `divergent_homolog`, `known_family_member`, `benchmark_leakage_control`). |
| `quadrant_counts` | `object` | Counts per audit quadrant (`GOLDEN_DARK_MATTER`, `DIVERGENT_FOLDABLE`, `DISORDERED_FALSE_NOVELTY`, `BENCHMARK_LEAKAGE_CONTROL`, `UNCONFIRMED_OR_CATALYTIC_FAIL`). |
| `audited_candidates` | `array` | Per-candidate audit records (`candidate_id`, `max_seq_identity_pct`, `max_tm_score`, `mean_plddt`, `core_plddt`, `core_domain_complete`, `catalytic_gate_passed`, `catalytic_geometry_detail`, `novelty_tier`, `quadrant`, `golden_dark_candidate`, `accepted`, `decision_reason`). |
| `lifecycle_events` | `array` | Ordered NDJSON stage event objects emitted during execution. |

## Limitations & Troubleshooting

- **pLDDT Encoding:** PDB `B-factor` values on `CA` atoms are interpreted as per-residue pLDDT scores (with automatic `×100` scaling if `max <= 1.05`); crystallographic temperature factors from experimental structures should be passed via explicit `core_plddt` metrics instead of raw PDB B-factors.
- **Catalytic Geometry Scope:** Geometric screening evaluates canonical `Ser-His-Asp` triads and `Glu-Glu` dyads directly from side-chain atoms (falling back to `CA` when side-chain atoms are absent); non-canonical active sites can supply an explicit boolean `catalytic_gate_passed` flag.
- **Upstream Metrics:** Sequence identity (`max_seq_identity_pct`) and fold alignment (`max_tm_score`) are audited from upstream search outputs rather than recomputed against external databases.

## Sources & Citation

**Source**:
- https://github.com/Gabriel-QIN/ZymeKit

**License**: Apache-2.0
