---
name: msa-sequence-logo-plotting
description: Publication-grade Multiple Sequence Alignment (MSA), Shannon-entropy sequence logo (bits), and per-column conservation tracks in Python (Matplotlib) and R (ggmsa/ggseqlogo/ggplot2). Highlights conserved catalytic triads, nucleophilic elbow motifs, and divergent positions.
---

# MSA & Sequence Logo Plotting

Use this skill to visualize sequence conservation, catalytic motif preservation across enzyme homologs or engineered MPNN variants, and Shannon information content (`bits`, `0..4.32`).

## 1. Python Composite (`scripts/plot_msa_and_logo.py`)

Generates a CNS-aligned 3-tier vector figure (`.svg`, `300 DPI .png`, `.pdf`):
- **Tier 1 (Sequence Logo)**: True per-column Shannon information content scaled to `log2(20) - H(col) - e_n` bits, colored by amino acid chemistry (acidic red, basic blue, polar/nucleophilic green, hydrophobic slate/gold, Pro/Gly amber).
- **Tier 2 (Conservation Track)**: Per-column normalized conservation percentage (`0–100%`) with threshold guide at `90%`.
- **Tier 3 (Color-Coded MSA Tile Matrix)**: ClustalX/Taylor-inspired soft residue matrix with bold catalytic/focus column markers and mutation diff highlights relative to row 1 (wild-type).

Supports automatic active-window selection (`--window-center <pos> --window-half 22`) or explicit ranges (`--start 120 --end 185`). If sequences are unaligned, aligns against sequence 1 or preserves equal-length FASTA alignment directly.

### CLI Usage

```bash
python3 skills/msa-sequence-logo-plotting/scripts/plot_msa_and_logo.py \
  --fasta variants.fasta \
  --out-stem figures/fig_msa_logo \
  --start 145 --end 190 \
  --highlight 160,177 \
  --title "IsPETase Variants: Catalytic Elbow Conservation"
```

## 2. R (`ggmsa` / `ggplot2` + `patchwork`) (`scripts/plot_msa_ggmsa.R`)

Runs via `/usr/bin/Rscript`. Uses `ggmsa` + `ggseqlogo` when installed, and seamlessly executes a clean `ggplot2` + `patchwork` sequence-logo bar + chemistry MSA tile fallback using native R packages (`ggplot2`, `patchwork`).

### CLI Usage

```bash
Rscript skills/msa-sequence-logo-plotting/scripts/plot_msa_ggmsa.R \
  --fasta variants.fasta \
  --out figures/fig_r_msa.png \
  --start 145 --end 190
```
