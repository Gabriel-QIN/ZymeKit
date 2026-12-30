---
name: phylogenetics-evolution-plotting
description: >-
  CNS-grade phylogenetic tree and evolutionary plotting skill for Python
  (matplotlib + Newick/UPGMA) and R (ggtree, ape, ggtreeExtra, ggplot2).
  Supports rectangular phylograms paired with aligned trait heatmaps and Tm bars,
  340-degree circular radial trees with concentric metadata rings, bootstrap
  support markers, clade highlighting, SSN networks, and dN/dS / ASR plots.
---

# CNS Phylogenetics & Evolutionary Plotting (Python & R)

## Publication Standards for Evolutionary Figures

1. **Multi-Evidence Tree Coupling (CNS Main-Figure Standard)**:
   - Never output a bare unlabeled Newick dendrogram. Pair the phylogenetic topology with **orthogonal biological tracks**:
     - **Track 1 (Topology)**: Branch lengths with explicit substitutions/site scale bar, bootstrap support indicators (filled circle `>= 90%`, open circle `70–89%`), and pastel clade highlight boxes (`#E8F6F1`, `#EFF6FF`, `#FFF7ED`).
     - **Track 2 (Discrete / Sequence Audit Heatmap)**: Aligned categorical tiles for family novelty tier, catalytic motif gate (`Pass` vs `Fail`), or `Seq-ID (%)` / `Core pLDDT`.
     - **Track 3 (Quantitative Phenotype Bar Track)**: Aligned `Tm (°C)` or `kcat` horizontal bars anchored against the wild-type dashed reference line.
2. **Layouts**:
   - **Rectangular Multi-Track Phylogram** (`--layout rectangular`): Best for 6–60 enzyme candidates in a CNS main figure where readers compare exact mutation/Tm phenotypes alongside clade structure.
   - **Circular Radial Tree with Concentric Rings** (`--layout circular`): Best for 15–120+ metagenomic homologs or dark-matter family expansions (`340°` arc leaving a clean `20°` radial axis gap for node depth/scale ticks).
3. **Typography & Palette**:
   - Italicize species/strain names where taxonomic; keep accession/variant IDs in clean sans-serif; bold wild-type anchor and top consensus hits.

## Ready-to-Run Scripts

- **Python (`scripts/plot_phylo_tree.py`)**: Dependency-light (`matplotlib` + `numpy`) executable script supporting:
  - `--newick <tree.nwk>` OR `--fasta <seqs.fasta>` (computes real pairwise evolutionary distance UPGMA tree when FastTree Newick is absent),
  - `--metadata <traits.json>` (`clade`, `tm`, `plddt`, `seq_id`, `catalytic_pass`, `highlight`),
  - `--layout rectangular` (3-panel CNS phylogram + trait heatmap + Tm bars) OR `--layout circular` (340° radial tree + pastel clade wedges + concentric trait rings),
  - Exports editable `.svg`, `300 DPI .png`, `.pdf` and runs `audit_panel_alignment.py` automatically!
- **R (`scripts/plot_phylo_ggtree.R`)**: Complete `ggtree` (`%<+%`, `geom_hilight`, `geom_tiplab`, `geom_fruit`) script with an automatic `ggplot2 + patchwork` phylogram fallback when `ggtree` is not installed.
