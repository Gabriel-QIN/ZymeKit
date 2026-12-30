#!/usr/bin/env Rscript
# CNS-grade Phylogenetic Tree + Trait Track Script in R
# Uses ggtree + ggtreeExtra + ape when installed, and falls back cleanly to
# pure ggplot2 + patchwork rectangular phylogram when Bioconductor ggtree is absent.

suppressPackageStartupMessages({
  library(ggplot2)
  library(patchwork)
})

args <- commandArgs(trailingOnly = TRUE)
out_prefix <- if (length(args) >= 1) args[1] else "phylo_r_cns"
dir.create(dirname(out_prefix), recursive = TRUE, showWarnings = FALSE)

has_ggtree <- requireNamespace("ggtree", quietly = TRUE) && requireNamespace("ape", quietly = TRUE)

if (has_ggtree) {
  suppressPackageStartupMessages({
    library(ggtree)
    library(ape)
  })
  nwk <- "((WT_IsPETase:0.04,(ProteinMPNN_3:0.03,ProteinMPNN_1:0.05)96:0.06)99:0.08,(SolubleMPNN_3:0.05,(LCC_ICCG:0.07,Dark_Hydrolase_01:0.14)88:0.06)92:0.05);"
  tr <- read.tree(text = nwk)
  meta <- data.frame(
    label = c("WT_IsPETase", "ProteinMPNN_3", "ProteinMPNN_1", "SolubleMPNN_3", "LCC_ICCG", "Dark_Hydrolase_01"),
    Clade = c("WT Anchor", "ProteinMPNN", "ProteinMPNN", "SolubleMPNN", "Cutinase Ref", "Dark Matter"),
    Tm = c(58.72, 61.93, 59.64, 58.86, 72.10, 66.40)
  )
  p_tree <- ggtree(tr, size = 0.7) %<+% meta +
    geom_tiplab(aes(color = Clade), size = 3.1, fontface = "bold", align = TRUE, linesize = 0.3) +
    geom_tippoint(aes(color = Clade), size = 2.4) +
    theme_tree2() +
    scale_color_manual(values = c("#484878", "#009E73", "#0072B2", "#3775BA", "#D55E00")) +
    xlim(0, 0.38) +
    ggtitle("a  Phylogenetic topology")

  p_bar <- ggplot(meta, aes(x = factor(label, levels = rev(meta$label)), y = Tm, fill = Clade)) +
    geom_col(width = 0.58) +
    coord_flip() +
    theme_classic(base_size = 9.5) +
    scale_fill_manual(values = c("#484878", "#009E73", "#0072B2", "#3775BA", "#D55E00"), guide = "none") +
    labs(x = NULL, y = "Predicted Tm (deg C)", title = "b  Thermostability")

  fig <- (p_tree + p_bar) + plot_layout(widths = c(1.3, 1.0))
} else {
  # Pure ggplot2 + patchwork deterministic phylogram fallback
  tips <- data.frame(
    y = 6:1,
    x = c(0.12, 0.14, 0.16, 0.15, 0.21, 0.28),
    label = c("WT_IsPETase", "ProteinMPNN_3", "ProteinMPNN_1", "SolubleMPNN_3", "LCC_ICCG", "Dark_Hydrolase_01"),
    clade = c("WT Anchor", "ProteinMPNN", "ProteinMPNN", "SolubleMPNN", "Cutinase Ref", "Dark Matter"),
    tm = c(58.72, 61.93, 59.64, 58.86, 72.10, 66.40)
  )
  edges <- data.frame(
    x =    c(0.00, 0.00, 0.00, 0.04, 0.04, 0.04, 0.08, 0.08, 0.08, 0.05, 0.05, 0.05, 0.11, 0.11, 0.11),
    xend = c(0.00, 0.04, 0.05, 0.04, 0.12, 0.08, 0.08, 0.14, 0.16, 0.05, 0.15, 0.11, 0.11, 0.21, 0.28),
    y =    c(2.25, 5.25, 2.25, 4.50, 6.00, 4.50, 4.00, 5.00, 4.00, 1.50, 3.00, 1.50, 1.00, 2.00, 1.00),
    yend = c(5.25, 5.25, 2.25, 6.00, 6.00, 4.50, 5.00, 5.00, 4.00, 3.00, 3.00, 1.50, 2.00, 2.00, 1.00)
  )
  cols <- c("WT Anchor"="#484878","ProteinMPNN"="#009E73","SolubleMPNN"="#3775BA","Cutinase Ref"="#0072B2","Dark Matter"="#D55E00")

  p_tree <- ggplot() +
    geom_segment(data = edges, aes(x = x, xend = xend, y = y, yend = yend), color = "#1E293B", linewidth = 0.6) +
    geom_segment(data = tips, aes(x = x, xend = 0.30, y = y, yend = y), linetype = "dotted", color = "#CBD5E1", linewidth = 0.45) +
    geom_point(data = tips, aes(x = x, y = y, color = clade), size = 2.6) +
    geom_text(data = tips, aes(x = 0.31, y = y, label = label), hjust = 0, size = 3.0, fontface = "bold") +
    scale_color_manual(values = cols, name = NULL) +
    xlim(-0.02, 0.56) + ylim(0.4, 6.6) +
    labs(title = "Phylogenetic topology", x = "Evolutionary distance (sub/site)", y = NULL) +
    theme_classic(base_size = 9.5) +
    theme(axis.line.y = element_blank(), axis.ticks.y = element_blank(), axis.text.y = element_blank(), legend.position = "bottom")

  tips$label_f <- factor(tips$label, levels = rev(tips$label))
  p_bar <- ggplot(tips, aes(x = label_f, y = tm, fill = clade)) +
    geom_col(width = 0.56, alpha = 0.90) +
    geom_hline(yintercept = 58.72, linetype = "dashed", color = "#484878", linewidth = 0.5) +
    geom_text(aes(label = sprintf("%.1f C", tm)), hjust = -0.15, size = 2.7) +
    coord_flip(ylim = c(45, max(tips$tm) + 6)) +
    scale_fill_manual(values = cols, guide = "none") +
    labs(title = "Thermostability (Tm)", x = NULL, y = "Predicted Tm (deg C)") +
    theme_classic(base_size = 9.5)

  fig <- (p_tree + p_bar) + plot_layout(widths = c(1.35, 1.0)) + plot_annotation(tag_levels = "a") &
    theme(plot.tag = element_text(size = 11.5, face = "bold"))
}

ggsave(paste0(out_prefix, ".pdf"), fig, width = 10.6, height = 4.4, bg = "#FFFFFF")
ggsave(paste0(out_prefix, ".png"), fig, width = 10.6, height = 4.4, dpi = 300, bg = "#FFFFFF")
ggsave(paste0(out_prefix, ".svg"), fig, device = grDevices::svg, width = 10.6, height = 4.4, bg = "#FFFFFF")
cat("WROTE_PHYLO_R:", paste0(out_prefix, ".{svg,pdf,png}\n"))
