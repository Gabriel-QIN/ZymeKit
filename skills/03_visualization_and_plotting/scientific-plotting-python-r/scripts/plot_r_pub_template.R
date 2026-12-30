#!/usr/bin/env Rscript
# Executable R CNS multi-panel template (ggplot2 + patchwork + ggrepel)
suppressPackageStartupMessages({
  library(ggplot2)
  library(patchwork)
  library(ggrepel)
})

args <- commandArgs(trailingOnly = TRUE)
out_prefix <- if (length(args) >= 1) args[1] else "cns_r_demo"
dir.create(dirname(out_prefix), recursive = TRUE, showWarnings = FALSE)

theme_cns <- function(base_size = 9.5) {
  theme_classic(base_size = base_size) +
    theme(
      text = element_text(color = "#0F172A"),
      plot.title = element_text(size = base_size + 0.8, face = "bold", hjust = 0),
      axis.title = element_text(size = base_size, color = "#1E293B"),
      axis.text = element_text(size = base_size - 1.0, color = "#334155"),
      axis.line = element_line(color = "#334155", linewidth = 0.45),
      panel.grid.major = element_blank(),
      legend.position = "bottom",
      legend.background = element_blank(),
      legend.key = element_blank(),
      plot.background = element_rect(fill = "#FFFFFF", color = NA)
    )
}

df <- data.frame(
  variant = c("WT", paste0("M", 1:11)),
  consensus_z = c(0.0, 2.75, 0.92, 0.45, 0.19, 0.14, -0.45, -0.95, 1.35, 1.72, -1.25, 0.65),
  tm_c = c(58.72, 61.93, 59.64, 59.05, 58.86, 58.80, 57.91, 57.10, 60.20, 55.80, 56.40, 59.40),
  category = c(
    "WT Baseline", "Consensus Top", "Consensus Top", "Secondary", "Consensus Top",
    "Secondary", "Secondary", "Secondary", "Consensus Top", "Mechanistic Veto",
    "Mechanistic Veto", "Secondary"
  )
)
df$is_label <- df$variant %in% c("WT", "M1", "M8", "M9")

cols <- c(
  "WT Baseline" = "#484878",
  "Consensus Top" = "#009E73",
  "Secondary" = "#0072B2",
  "Mechanistic Veto" = "#D55E00"
)

p_a <- ggplot(df, aes(x = consensus_z, y = tm_c, color = category)) +
  geom_hline(yintercept = 58.72, linetype = "dashed", color = "#484878", linewidth = 0.5) +
  geom_point(size = 2.9, alpha = 0.92) +
  geom_text(
    data = data.frame(
      consensus_z = c(-0.35, 2.38, 1.35, 1.72),
      tm_c = c(59.30, 61.35, 60.68, 56.38),
      variant = c("WT", "M1", "M8", "M9"),
      category = c("WT Baseline", "Consensus Top", "Consensus Top", "Mechanistic Veto")
    ),
    aes(label = variant),
    size = 3.0, fontface = "bold", show.legend = FALSE
  ) +
  scale_color_manual(values = cols, name = NULL) +
  labs(
    title = "Stability-consensus Pareto landscape",
    x = "Multi-model consensus score (Z)",
    y = "Predicted Tm (deg C)"
  ) +
  theme_cns()

top_df <- subset(df, category != "Mechanistic Veto")
top_df <- top_df[order(top_df$tm_c), ]
top_df$variant <- factor(top_df$variant, levels = top_df$variant)
top_df$inside <- top_df$tm_c <= 58.82

p_b <- ggplot(top_df, aes(x = variant, y = tm_c, fill = category)) +
  geom_col(width = 0.62, alpha = 0.9) +
  geom_hline(yintercept = 58.72, linetype = "dashed", color = "#484878", linewidth = 0.5) +
  geom_text(
    aes(label = sprintf("%.2f", tm_c), hjust = ifelse(inside, 1.15, -0.15), color = ifelse(inside, "in", "out")),
    size = 2.7, fontface = "bold"
  ) +
  scale_color_manual(values = c("in" = "#FFFFFF", "out" = "#1E293B"), guide = "none") +
  coord_flip(ylim = c(52, max(top_df$tm_c) + 1.8)) +
  scale_fill_manual(values = cols, guide = "none") +
  labs(
    title = "WT vs top candidate Tm ranking",
    x = NULL,
    y = "Predicted Tm (deg C)"
  ) +
  theme_cns()

combined <- (p_a + p_b) +
  plot_layout(widths = c(1.05, 1.0)) +
  plot_annotation(tag_levels = "a") &
  theme(plot.tag = element_text(size = 12, face = "bold"))

ggsave(paste0(out_prefix, ".pdf"), combined, width = 10.6, height = 4.4, bg = "#FFFFFF")
ggsave(paste0(out_prefix, ".png"), combined, width = 10.6, height = 4.4, dpi = 300, bg = "#FFFFFF")
ggsave(paste0(out_prefix, ".svg"), combined, device = grDevices::svg, width = 10.6, height = 4.4, bg = "#FFFFFF")
cat("WROTE:", paste0(out_prefix, ".{svg,pdf,png}\n"))
