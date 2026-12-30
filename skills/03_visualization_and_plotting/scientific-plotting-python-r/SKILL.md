---
name: scientific-plotting-python-r
description: >-
  Comprehensive publication-grade scientific plotting skill for both Python
  (matplotlib, seaborn, scipy) and R (ggplot2, patchwork, ggrepel,
  ComplexHeatmap). Enforces Nature/Science/Cell (CNS) visual grammar,
  tight data-driven axis scaling, collision-free label repulsion, multi-panel
  alignment, and vector-first PDF/SVG/300-DPI exports.
---

# CNS-Grade Scientific Plotting (Python & R)

## Core Visual Contract (Applies to Every Figure)

1. **One Figure = One Core Scientific Claim**: Every multi-panel figure answers a single Results-level question. Panels provide complementary evidence (e.g., landscape scatter -> ranked bar comparison -> orthogonal structural/kinetic check), never redundant restatements.
2. **Typography & Vector Export**:
   - Use sans-serif (`Arial`, `Helvetica`, `Noto Sans CJK SC`, `DejaVu Sans`) at `8.5–10.5 pt` for titles/axes and `>= 7.5 pt` for ticks and annotations (absolute floor `5 pt` in exported PDFs).
   - Set `svg.fonttype = "none"` and `pdf.fonttype = 42` in Python, and `svglite` / `cairo_pdf` in R so every text string remains editable.
   - Always export `.svg`, `.pdf`, and `300–600 DPI .png` on a pure `#FFFFFF` canvas.
3. **Anti-Crowding & Tight-Axis Scaling Rule**:
   - **Never plot dense point clouds on an oversized default range** (e.g., spanning `4.8–6.4` when all points lie in `5.63–5.66`). Compute `[vmin - 0.20*span, vmax + 0.25*span]`, use `MaxNLocator(nbins=5)`, and format tight ticks cleanly (`%.3f` when `span < 0.12`).
   - **Selective Leader-Line Annotation**: Never label every dot in a tight cluster. Annotate at most the Top 3–5 focal items with iterative bounding-box repulsion, muted gray leader lines (`#64748B`), and translucent white text halos; move remaining rows to a companion ranked bar panel or table.
4. **CNS Despined Aesthetics & Restrained Okabe-Ito / NPG Palette**:
   - Remove top and right spines (`axes.spines.top = False`, `axes.spines.right = False`; `theme_classic()` in R).
   - Use a single restrained palette across all figures:
     - Consensus / Primary Hit / Emerald: `#009E73`
     - Secondary / Pool / NPG Blue: `#0072B2` / `#3775BA`
     - Wild-Type Baseline / Slate Indigo: `#484878`
     - Mechanistic Exclusion / Warning / Vermilion: `#D55E00`
     - Neutral / Grid: `#64748B` / `#E2E8F0`
   - Bold lowercase panel tags (`a`, `b`, `c`, `d`) aligned at identical physical `y`.
5. **Mandatory Post-Render QA**:
   - Check multi-panel axes alignment (`<= 1.5 pt` tolerance via `skills/nature-figure/scripts/audit_panel_alignment.py`).
   - Audit PDF text floor (`skills/nature-figure/scripts/audit_pdf_text.py`) and geometric collisions (`skills/nature-figure/scripts/audit_figure_collisions.py`).

## Quick Reference Map

- Python Matplotlib/Seaborn recipes: `references/python-matplotlib-recipes.md`
- R ggplot2/patchwork/ComplexHeatmap recipes: `references/r-ggplot2-recipes.md`
- Executable R multi-panel template: `scripts/plot_r_pub_template.R`
- Domain specialists:
  - Phylogenetics & Evolution: `skills/phylogenetics-evolution-plotting/SKILL.md`
  - 3D Protein Structure & Pocket Metrics: `skills/protein-structure-plotting/SKILL.md`
  - MSA & Sequence Logos: `skills/msa-sequence-logo-plotting/SKILL.md`
