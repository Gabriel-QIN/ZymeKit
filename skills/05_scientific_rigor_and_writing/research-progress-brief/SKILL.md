---
name: research-progress-brief
description: High-density weekly research progress brief and lab-meeting PPT outline distiller — turns raw compute logs, assay metrics, and debugging notes into a crisp "Core Conclusions -> Key Quantitative Metrics -> Blockers & Next-Week Plan" brief.
---

# Weekly Research Progress Brief & Lab-Meeting Distiller

Use this skill to condense a week of scattered compute runs, model benchmarks, wet-lab assays, and troubleshooting logs into an ultra-dense, decision-ready weekly brief or lab-meeting slide outline.

## 1. Fixed 3-Part Information Hierarchy

Always structure the weekly brief in this exact order — **never bury conclusions beneath chronological diary logs**:

1. **Core Conclusions (3–5 bullets max)**: One sharp claim per bullet, anchored by a real number (e.g., `Folddisco catalytic-triad screen cut candidate pool from 14,200 → 38 with 100% Ser-His-Asp geometry retention`).
2. **Key Quantitative Metrics & Evidence**: Compact Markdown table comparing new results directly against WT / baseline / previous week. Always preserve units, sample sizes (`n`), deltas (`Δ`), and exact status (`PASS` / `RUNNING` / `BLOCKED`).
3. **Blockers, Root Causes & Next-Week Plan**: Actionable items specifying concrete fix, resource/GPU/reagent needed, and decision required from PI/collaborator.

## 2. Standard Weekly Brief Template

```markdown
# Weekly Progress Brief — [Project / Date Range]

## 1. Core Conclusions
- **[Conclusion 1]**: <Single sentence claim + exact quantitative result.>
- **[Conclusion 2]**: <Single sentence claim + exact quantitative result.>
- **[Conclusion 3]**: <Key negative result or eliminated hypothesis — saves wasted effort.>

## 2. Key Metrics vs Baseline
| Track / Experiment | Metric | Baseline / WT | Current | Δ | n / Scope | Status |
| --- | --- | --- | --- | --- | --- | --- |
| `<e.g., PETase redesign>` | `Tm (°C)` | `58.7` | `61.9` | `+3.2` | `n = 3 replicates` | `PASS` |
| `<e.g., Logan mining>` | `Hits (<30% id)` | `—` | `42` | `—` | `2.1M contigs` | `RUNNING` |

## 3. Blockers & Next-Week Plan
- **Blocker / Root Cause**: `<Exact error, missing license, reagent delay, or GPU bottleneck>`
- **Next-Week Actions**:
  1. `<Action 1 — exact deliverable & verification metric>`
  2. `<Action 2 — exact deliverable & verification metric>`
- **Decision Needed**: `<Specific go/no-go question for PI/team>`
```

## 3. Lab-Meeting PPT Outline Mode (5–7 Slides Max)

When the user asks for a group-meeting deck outline:
- **Title rule**: Every slide title must be an **action/takeaway sentence**, never a vague topic label (write *"ProteinMPNN + Triad Lock raises predicted Tm by +3.2 °C"* instead of *"Results"*).
- **One figure / table per slide**, maximum 3 concise bullets (≤12 words each) below the visual.
- Default arc:
  1. Slide 1: Context & This Week's Single Core Question
  2. Slide 2: Pipeline / Experimental Design Changes (only what changed since last week)
  3. Slides 3–5: Key Quantitative Results (1 panel + 1 takeaway per slide)
  4. Slide 6: Failed Attempts / Negative Findings (concise diagnostic table)
  5. Slide 7: Next-Week Go/No-Go Plan & Questions for Feedback

## 4. Density & Honesty Rules

- **Delete diary filler** (*"I spent Tuesday reading papers and Wednesday trying to install..."*).
- **Report negative results and failures directly** — never omit unsuccessful runs or cherry-pick the single best replicate.
- **Mark unverified or running jobs explicitly** (`[RUNNING]`, `[PRELIMINARY]`, `[BLOCKED]`).
