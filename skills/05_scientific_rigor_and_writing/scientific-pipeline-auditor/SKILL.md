---
name: scientific-pipeline-auditor
description: Mandatory scientific code and data rigor audit for enzyme screening, bioinformatics pipelines, and ML evaluation scripts — checks sequence deduplication and data leakage, silent try-except swallowing, mock/placeholder data contamination, statistical test validity, and reproducibility.
---

# Scientific Pipeline & Data Rigor Auditor

Run this audit after writing or modifying any data-processing, enzyme-mining, candidate-ranking, or ML evaluation script, **before reporting results or submitting figures**.

## 1. Five Mandatory Audit Gates

### Gate 1: Sequence Deduplication & Data-Leakage Prevention
- Verify explicit deduplication before train/validation/test splitting using **MMseqs2** (`mmseqs easy-cluster` / `easy-linclust`) or **CD-HIT**, documenting exact `--min-seq-id` (typically `0.30` for remote-homolog generalization, `0.40–0.50` for family splits) and `-c` coverage (`0.80`, `--cov-mode 0`).
- Confirm splits happen at the **cluster level**, never randomly at the sequence level.
- Confirm scalers, PCA/UMAP, imputers, and threshold tuners are **fit strictly on the training fold** and only transformed onto validation/test sets.
- Check for **temporal / target leakage**: verify no target labels, assay replicates of the same mutant, or identical WT controls appear across train and test.

### Gate 2: Zero Silent Exception Swallowing
Flag and eliminate:
- Bare `except:` or `except Exception: pass`
- Silent fallbacks that catch errors and return `0`, `0.0`, `NaN`, `[]`, `{}` or a default score without logging or raising
- Swallowed subprocess exit codes (`subprocess.run(..., check=False)` without inspecting `returncode`)

Every failure in a scientific pipeline must either **fail loudly** or be **explicitly recorded** with `status="failed"` and the exact error message in a separate column/manifest (never mixed into numeric aggregates).

### Gate 3: Zero Mock, Placeholder, or Synthetic Data Contamination
Flag and eliminate:
- Hardcoded dummy predictions, lookup-table fallbacks, or `np.random` / `random.uniform` placeholder scores masquerading as model outputs
- Silent fallback from a missing local model/database to a heuristic approximation without explicit failure
- Truncated test inputs (`[:10]`, `head -n`) left behind in production scoring scripts

Verify every reported number traces directly to an executed backend output file and real model weights.

### Gate 4: Statistical Test Validity & Distribution Matching
- **Normality & variance check**: Run Shapiro-Wilk (or visually inspect Q-Q / histogram) before using parametric tests.
- **Test selection**:
  - Paired continuous, normal → paired t-test; non-normal → **Wilcoxon signed-rank**
  - Two independent groups, normal → Welch's t-test; non-normal / skewed → **Mann-Whitney U**
  - Monotonic ranking correlation (especially enzyme screening / DMS) → **Spearman $\rho$** (report alongside Pearson $r$ only when linearity holds)
- **Uncertainty & multiple testing**:
  - Report exact sample size $n$, effect size (e.g., $\Delta T_m$, fold-change, Cliff's $\delta$, Cohen's $d$), and **95% bootstrap confidence intervals**
  - Apply **Benjamini-Hochberg (FDR)** correction whenever performing $>1$ hypothesis test
- Never claim "statistically significant" from $p$-values alone without reporting effect size and biological relevance.

### Gate 5: Reproducibility & Provenance
- Fixed random seeds across Python `random`, `numpy`, `torch` (`torch.manual_seed`, `cuda.manual_seed_all`), and scikit-learn
- Input file paths, database versions, software/model versions, and command-line flags logged to a JSON manifest
- Strict separation between raw inputs, intermediate caches, and final reported tables/figures

## 2. Quick Automated Scan Command

```bash
# Flag high-risk silent-error and placeholder patterns in Python pipelines
grep -rnE "except\s*:|except\s+Exception.*:\s*(pass|return\s+(None|0|0\.0|\[\]|\{\}))|mock|dummy|placeholder|TODO|FIXME|np\.random\.(rand|normal)" path/to/pipeline/
```

## 3. Audit Report Format

Return findings grouped by severity with exact `file:line` evidence and concrete fixes:

| Severity | Meaning | Required Action |
| --- | --- | --- |
| **CRITICAL** | Data leakage, fabricated/placeholder scores, silent exception altering results | Block reporting until fixed and re-run |
| **MAJOR** | Wrong statistical test, missing FDR correction, unverified deduplication | Fix before manuscript/figure export |
| **MINOR** | Missing RNG seed log, undocumented parameter default | Fix during cleanup |

```markdown
### Audit Summary: [PASS / FAIL]
- **Scope**: `<files/scripts>`
- **Critical Findings**: `<count>`
- **Major Findings**: `<count>`
- **Minor Findings**: `<count>`

#### Findings
1. **[CRITICAL]** `script.py:142` — Silent `except Exception: return 0.0` masks failed folding jobs as zero score.
   - **Fix**: Re-raise or record `{"status": "failed", "error": str(exc)}` and exclude from mean/Spearman calculations.
```
