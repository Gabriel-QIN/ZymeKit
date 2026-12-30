---
name: rebuttal-response-writer
description: CNS-level (Nature, Science, Cell) peer-review rebuttal and point-by-point response writer — decomposes reviewer comments, triages wet-lab vs computational vs literature-only fixes, and drafts concise, evidence-first, non-sycophantic responses.
---

# CNS Peer-Review Rebuttal & Point-by-Point Response Writer

Use this skill when responding to *Nature*, *Science*, *Cell*, or top-tier computational biology peer-review comments. It produces rigorous, dignified, evidence-first responses free of AI-sounding flattery and defensive hedging.

## 1. Decompose & Triage Every Reviewer Comment

First split each reviewer letter into atomic numbered points (`R1.1`, `R1.2`, ..., `R2.1`, ...), even when a single paragraph raises multiple distinct criticisms.

Classify every atomic point into one of four actionable tiers:

| Tier | Classification | Strategy |
| --- | --- | --- |
| **A** | **Must do new wet-lab experiment** | Critical mechanistic/validation gap that reviewers explicitly require (e.g., missing kinetic assay, negative control, catalytic mutant knockout). Propose minimal decisive experiment + exact controls + timeline. |
| **B** | **Resolvable computationally / statistically** | Ablation, extra baseline benchmark, cluster-based deduplication check, bootstrap CI, FDR correction, additional structure/MD validation, or robustness analysis on existing data. Execute and report exact deltas. |
| **C** | **Resolvable via literature + text/figure clarification** | Misunderstanding caused by unclear presentation, missing citation, ambiguous axis/metric definition, or already-published mechanistic context. Clarify directly and cite verified primary references. |
| **D** | **Out-of-scope / bounded limitation** | Politely acknowledge the interesting future direction, explain why it falls outside the current study's core claim, and explicitly narrow/qualify the manuscript text to match the evidence. |

## 2. CNS Tone & Style Rules

- **Direct and dignified**: Lead with the answer (`We agree and performed...`, `We thank the reviewer for raising this point. We have...`, or `We respectfully clarify...`).
- **Evidence first, adjectives last**: Replace vague claims (*"significantly improved"*, *"very robust"*) with exact numbers (*"improved Spearman ρ from 0.41 to 0.62, +0.21, 95% CI [0.14, 0.28], n = 128"*).
- **Zero AI sycophancy or filler**: **Ban** phrases such as:
  - *"We deeply appreciate this extraordinarily insightful and transformative suggestion"*
  - *"Thank you so much for your kind and constructive feedback"*
  - *"As astutely pointed out by the reviewer"*
  - *"We couldn't agree more"*
- **Never promise unperformed work in the past tense.** Mark pending wet-lab experiments explicitly as `[PENDING WET-LAB: ...]`.
- **Keep each response self-contained**: A reviewer should understand your answer without hunting through the entire manuscript.

## 3. Standard Point-by-Point Response Template

```markdown
### Reviewer #1

**R1.1 [Tier B — Computational Ablation]**
> *Reviewer comment (verbatim):* "..."

**Response:**
We agree that verifying generalization across low-sequence-identity homologs is essential. We re-evaluated the pipeline using an MMseqs2 cluster-based split at 30% sequence identity and 80% coverage (n = X clusters). Under this stricter split, [Metric] changed from A to B (95% bootstrap CI [L, U]; Extended Data Fig. X), confirming that [exact bounded conclusion].

**Manuscript Changes:**
- **Results (p. X, lines Y–Z):** Added the 30% sequence-identity split analysis and exact performance metrics.
- **Methods (p. X, lines Y–Z):** Documented the exact `mmseqs easy-cluster` command and parameters.
- **Extended Data Fig. X / Supplementary Table Y:** Added the cluster-split comparison plot and raw values.
```

## 4. Revision Tracking Checklist

1. Every atomic comment (`R1.1`, `R1.2`, ...) has a matching response and exact page/line/figure citation.
2. Summary Cover Letter opens with a crisp 3–5 bullet overview of major revisions (new experiments, new benchmarks, key text clarifications).
3. All new numbers in the rebuttal match the revised manuscript, figures, and source-data spreadsheets **digit-for-digit**.
