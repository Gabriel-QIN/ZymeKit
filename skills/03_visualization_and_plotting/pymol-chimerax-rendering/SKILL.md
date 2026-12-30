---
name: pymol-chimerax-rendering
description: Reproducible publication-grade 3D biomolecular rendering via PyMOL (.pml) and UCSF ChimeraX (.cxc) scripts — catalytic triad highlighting, H-bond distance dashes in Å, translucent binding pockets, ligand interactions, pLDDT/B-factor coloring, and ray-traced CNS figure output.
---

# Reproducible PyMOL & ChimeraX 3D Structure Rendering

Use this skill to generate deterministic, version-controlled **PyMOL (`.pml`)** and **UCSF ChimeraX (`.cxc`)** rendering scripts for manuscript figures (Nature / Science / Cell visual grammar) instead of unrepeatable manual GUI clicking.

> Note: Pair this skill with `protein-structure-plotting` when you also need 2D pLDDT + Cα contact-map panels.

## 1. Publication Visual Standards

- **Canvas**: Pure white opaque background (`bg_color white` / `set bgColor white`), `300 DPI` equivalent (`2000x1500` or `1600x1200`), ambient occlusion + soft specular lighting, **zero dark neon backgrounds**.
- **Color Palette (Colorblind-Safe CNS Editorial)**:
  - Backbone cartoon: muted silver-slate (`#CBD5E1`)
  - Catalytic triad / active-site sticks: crimson (`#C62828`) with CPK heteroatoms (`util.cnc`)
  - Engineered mutations: emerald (`#1B7837`) sticks + subtle Cα sphere (`sphere_scale 0.45`)
  - Bound substrate / cofactor: warm amber-gold (`#D97706`) sticks
  - H-bond / catalytic distance dashes: burnt orange (`#EA580C`), `dash_width 3.0`, `dash_gap 0.30`
  - Pocket cavity surface: ice-teal translucent (`#E2F1EC`, `transparency 0.82`)
- **Label Discipline**: Default to **label-free** renders when exporting base images for multi-panel Illustrator/Inkscape assembly, or add minimal high-contrast non-overlapping labels (`label_font_id 7`, `label_outline_color white`).

## 2. Reproducible PyMOL Script Template (`render_pocket.pml`)

```pml
# Run headless: pymol -cq render_pocket.pml
reinitialize
load structure.pdb, enzyme

# 1. Clean publication viewport & ray-tracing engine
bg_color white
set ray_opaque_background, on
set antialias, 2
set orthoscopic, on
set depth_cue, 0
set ray_trace_mode, 1
set ray_trace_gain, 0.08
set ray_shadows, 0
set ambient, 0.35
set direct, 0.65
set spec_reflect, 0.25
set cartoon_fancy_helices, 1
set cartoon_smooth_loops, 1
set cartoon_oval_width, 0.22
set stick_radius, 0.18

# 2. Hide waters & show clean cartoon backbone
remove resn HOH
hide everything
show cartoon, polymer.protein
color 0xCBD5E1, polymer.protein

# 3. Highlight catalytic triad & bound ligand
select cat_triad, chain A and resi 160+206+237
show sticks, cat_triad and not name C+O+N
color 0xC62828, cat_triad
util.cnc cat_triad

select ligand, organic
show sticks, ligand
color 0xD97706, ligand
util.cnc ligand

# 4. Highlight mutation sites
select mut_sites, chain A and resi 121+186+233
show sticks, mut_sites and not name C+O+N
color 0x1B7837, mut_sites
util.cnc mut_sites

# 5. Translucent active-site pocket surface (within 6 A of ligand/triad)
create pocket_surf, polymer.protein within 6.0 of (cat_triad or ligand)
show surface, pocket_surf
set transparency, 0.82, pocket_surf
color 0xE2F1EC, pocket_surf

# 6. Catalytic H-bond dashes (exact atom pairs)
distance cat_hb1, (chain A and resi 160 and name OG), (chain A and resi 237 and name NE2)
distance cat_hb2, (chain A and resi 237 and name ND1), (chain A and resi 206 and name OD2)
color 0xEA580C, cat_hb*
set dash_width, 3.0
set dash_gap, 0.30
set dash_round_ends, 1
hide labels, cat_hb*  # remove this line if Å numbers are needed directly on image

# 7. Camera framing & ray-traced PNG export
orient cat_triad or ligand
zoom cat_triad or ligand, 8
ray 2000, 1500
png fig_active_site.png, dpi=300
```

## 3. Reproducible UCSF ChimeraX Script Template (`render_pocket.cxc`)

```cxc
# Run headless: chimerax --nogui --exit render_pocket.cxc
open structure.pdb
set bgColor white
graphics silhouettes true width 1.2
lighting soft
lighting shadows false

# Backbone cartoon
hide atoms
cartoon style protein modeh tube rad 1.1
color protein #CBD5E1

# Catalytic triad & ligand
show /A:160,206,237 & ~@N,C,O
color /A:160,206,237 #C62828
color /A:160,206,237 & ~@C byhetero

show ligand
color ligand #D97706
color ligand & ~@C byhetero

# Translucent binding pocket surface
surface protein
transparency 84 surfaces
color #E2F1EC surfaces

# Catalytic distances (Å)
distance /A:160@OG /A:237@NE2 color #EA580C dashes 6 radius 0.06
distance /A:237@ND1 /A:206@OD2 color #EA580C dashes 6 radius 0.06

# Frame & export 300 DPI supersampled PNG
view /A:160,206,237 | ligand pad 0.25
save fig_chimerax_pocket.png width 2000 height 1500 supersample 3 transparentBackground false
```

## 4. Multi-Structure Alignment & pLDDT Coloring

- **Structural Superposition (WT vs Variant)**:
  - PyMOL: `align variant and name CA, wt and name CA` -> record exact `RMSD` and aligned atom count in figure caption.
  - ChimeraX: `matchmaker #2 to #1`
- **AlphaFold / ESMFold pLDDT Coloring (Standard 4-Band Scale)**:
  - `>90` Very high (`#0053D6`), `70–90` Confident (`#65CBF3`), `50–70` Low (`#FFDB13`), `<50` Very low (`#FF7D45`).
  - PyMOL: `spectrum b, 0xFF7D45 0xFFDB13 0x65CBF3 0x0053D6, minimum=50, maximum=95`
  - ChimeraX: `color bfactor palette alphafold`

## 5. Delivery Checklist

1. Always save the `.pml` / `.cxc` script alongside the rendered `.png` so the camera matrix (`get_view` in PyMOL / `view matrix` in ChimeraX) is 100% reproducible.
2. Inspect the rendered PNG visually to confirm no clipped ribbons, occluded ligands, or overlapping text labels.
