---
name: protein-structure-plotting
description: Publication-grade 3D protein structure rendering with PyMOL (ray-traced catalytic pockets, triads, mutation sites, and Å distance annotations) and 2D sequence-to-structure diagnostics with Biotite + Matplotlib (per-residue pLDDT/B-factor track + Cα–Cα distance contact map with catalytic crosshairs).
---

# Protein Structure & Pocket Plotting

Use this skill for 3D enzyme structure figures, active-site catalytic triad illustrations, mutation-site mapping, and confidence/contact-map diagnostics.

## 1. PyMOL Ray-Traced Publication Render (`scripts/render_pymol_pub.py`)

Renders clean white-background enzyme views (`1600x1200` ray-traced PNG), **label-free by default** so residue text never obscures the active pocket (opt in with `--show-labels` only when sparse callouts are needed):
- Neutral slate-silver cartoon backbone (`cartoon_fancy_helices 1`, crisp specular lighting, zero noisy shadows)
- Crimson/ruby sticks (`#C62828`) for catalytic triad/dyad residues with dashed orange geometry lines
- Emerald spheres + sticks (`#1B7837`) for engineered or consensus mutation positions
- Translucent active-site pocket surface (`transparency 0.82`) around the catalytic shell
- **Parallel Multi-Candidate Mode (`--pdbs`)**: Aligns all candidate structures onto reference model 0 at locked camera orientation and composites clean `a, b, c` side-by-side panels with titles, metric subtitles, and a unified legend strip.

### CLI Usage

```bash
# Single structure (label-free clean view)
PATH=/usr/bin:/bin pymol -cq skills/protein-structure-plotting/scripts/render_pymol_pub.py -- \
  --pdb path/to/structure.pdb \
  --out fig_pymol_3d.png \
  --chain A \
  --catalytic 131,177,208 \
  --mutations 87,159,204

# Parallel multi-candidate 3D comparison strip
PATH=/usr/bin:/bin pymol -cq skills/protein-structure-plotting/scripts/render_pymol_pub.py -- \
  --pdbs wt.pdb,cand1.pdb,cand2.pdb \
  --titles "WT Reference (5XJH)|ProteinMPNN #3|SolubleMPNN #3" \
  --subtitles "Tm 58.72 C (Baseline)|Tm 61.93 C (+3.21 C)|Tm 58.86 C (+0.14 C)" \
  --out fig_pymol_parallel.png \
  --chain A \
  --catalytic 131,177,208 \
  --mutations 87,159,204
```

## 2. Biotite Confidence & Cα Contact Map (`scripts/plot_structure_metrics.py`)

Produces a 2-panel CNS-aligned composite (`.svg`, `300 DPI .png`, `.pdf`):
- **Panel a**: Per-residue confidence profile (`pLDDT` 0–100 for AlphaFold/ESMFold/Boltz/Chai, or crystallographic B-factor `Å²` for experimental PDBs), shaded threshold bands, and catalytic/mutation stem markers.
- **Panel b**: Symmetric Cα–Cα Euclidean distance contact map (Å, inverted `viridis_r` / `YlGnBu_r` clipped at `24 Å`) with dashed crosshairs marking catalytic and engineered residues.

### CLI Usage

```bash
python3 skills/protein-structure-plotting/scripts/plot_structure_metrics.py \
  --pdb path/to/structure.pdb \
  --out-stem figures/fig_structure_metrics \
  --chain A \
  --catalytic 131,177,208 \
  --mutations 119,159,204 \
  --metric auto
```

## Verification Checklist

- Confirm `svg.fonttype = "none"` and `pdf.fonttype = 42` for Illustrator/editorial editability.
- Verify catalytic residue numbers match the PDB chain's `res_id` numbering (watch for signal-peptide offsets between UniProt full-length and mature PDB crystal numbering).
- Run `audit_pdf_text.py` and `audit_figure_collisions.py` from `skills/nature-figure/scripts/` on the `.pdf` output.
