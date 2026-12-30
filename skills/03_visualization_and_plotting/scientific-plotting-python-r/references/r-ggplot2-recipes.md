# R `ggplot2`, `patchwork`, `ggrepel` & `ComplexHeatmap` CNS Recipes

## 1. Shared CNS Publication Theme

```r
library(ggplot2)
library(patchwork)
library(ggrepel)

theme_cns <- function(base_size = 9.5) {
  theme_classic(base_size = base_size) +
    theme(
      text = element_text(family = "sans", color = "#0F172A"),
      plot.title = element_text(size = base_size + 0.8, face = "bold", hjust = 0),
      plot.subtitle = element_text(size = base_size - 1.0, color = "#475569"),
      axis.title = element_text(size = base_size, color = "#1E293B"),
      axis.text = element_text(size = base_size - 1.0, color = "#334155"),
      axis.line = element_line(color = "#334155", linewidth = 0.45),
      panel.grid.major = element_line(color = "#E2E8F0", linewidth = 0.35, linetype = "dashed"),
      legend.position = "bottom",
      legend.background = element_blank(),
      legend.key = element_blank(),
      plot.background = element_rect(fill = "#FFFFFF", color = NA)
    )
}

NPG_COLS <- c(
  consensus_top = "#009E73",
  pool          = "#3775BA",
  secondary     = "#0072B2",
  wt_baseline   = "#484878",
  veto          = "#D55E00"
)
```

## 2. Pareto / Exploration-Exploitation Scatter + `ggrepel` Non-Overlapping Labels

```r
p_scatter <- ggplot(df, aes(x = sigma, y = mu, color = status, size = selected)) +
  geom_abline(intercept = acq_iso, slope = -beta, linetype = "dashed", color = "#CBD5E1", linewidth = 0.45) +
  geom_point(alpha = 0.90) +
  geom_text_repel(
    data = subset(df, top_pick == TRUE),
    aes(label = variant_id),
    size = 2.9, fontface = "bold", box.padding = 0.45, point.padding = 0.3,
    min.segment.length = 0, segment.color = "#64748B", max.overlaps = 15, show.legend = FALSE
  ) +
  scale_color_manual(values = NPG_COLS) +
  scale_size_manual(values = c(`FALSE` = 2.1, `TRUE` = 3.6), guide = "none") +
  theme_cns()
```

## 3. Ranked Horizontal Bar Chart + Multi-Panel Assembly via `patchwork`

```r
p_rank <- ggplot(top_df, aes(x = reorder(label, score), y = score, fill = status)) +
  geom_col(width = 0.62, alpha = 0.9) +
  coord_flip() +
  scale_fill_manual(values = NPG_COLS, guide = "none") +
  theme_cns()

combined <- (p_scatter + p_rank) +
  plot_layout(widths = c(1.05, 1.0)) +
  plot_annotation(tag_levels = "a") &
  theme(plot.tag = element_text(size = 11.5, face = "bold"))

# Vector SVG / PDF + 300 DPI PNG export
ggsave("figure.svg", combined, width = 10.6, height = 4.4, bg = "#FFFFFF")
ggsave("figure.pdf", combined, width = 10.6, height = 4.4, bg = "#FFFFFF", device = cairo_pdf)
ggsave("figure.png", combined, width = 10.6, height = 4.4, dpi = 300, bg = "#FFFFFF")
```

## 4. Clustered Matrix via `ComplexHeatmap`

```r
# library(ComplexHeatmap); library(circlize)
# col_fun <- colorRamp2(c(-2, 0, 2), c("#3775BA", "#FFFFFF", "#D55E00"))
# Heatmap(mat, name = "Z-score", col = col_fun, rect_gp = gpar(col = "#FFFFFF", lwd = 1),
#         column_names_gp = gpar(fontsize = 8), row_names_gp = gpar(fontsize = 8))
```
