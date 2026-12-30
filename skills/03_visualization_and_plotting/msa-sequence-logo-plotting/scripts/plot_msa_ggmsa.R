#!/usr/bin/env Rscript
# CNS-grade MSA & Conservation Plot in R (ggmsa/ggseqlogo if installed, clean ggplot2+patchwork fallback)

args <- commandArgs(trailingOnly = TRUE)
get_arg <- function(flag, default_val = NULL) {
  idx <- which(args == flag)
  if (length(idx) == 0 || idx[1] >= length(args)) return(default_val)
  args[idx[1] + 1]
}

fasta_path <- get_arg("--fasta")
out_path <- get_arg("--out", "fig_r_msa.png")
start_col <- as.integer(get_arg("--start", "0"))
end_col <- as.integer(get_arg("--end", "0"))

if (is.null(fasta_path) || !file.exists(fasta_path)) {
  stop("Provide --fasta <path/to/alignment.fasta>")
}

suppressPackageStartupMessages({
  library(ggplot2)
  library(patchwork)
})

lines <- readLines(fasta_path, warn = FALSE)
names <- character()
seqs <- character()
cur <- ""
for (ln in lines) {
  ln <- trimws(ln)
  if (!nzchar(ln)) next
  if (startsWith(ln, ">")) {
    if (nzchar(cur)) seqs <- c(seqs, toupper(cur))
    names <- c(names, strsplit(substring(ln, 2), "\\s+")[[1]][1])
    cur <- ""
  } else {
    cur <- paste0(cur, ln)
  }
}
if (nzchar(cur)) seqs <- c(seqs, toupper(cur))

L <- min(nchar(seqs))
if (start_col <= 0 || end_col < start_col) {
  # Auto-pick 36-col window with maximal variation
  vars <- sapply(seq_len(L), function(i) length(unique(substr(seqs, i, i))))
  span <- min(36L, L)
  best_s <- 1L
  best_v <- -1
  for (s in seq_len(max(1L, L - span + 1L))) {
    sc <- sum(vars[s:min(L, s + span - 1L)] > 1)
    if (sc > best_v) {
      best_v <- sc
      best_s <- s
    }
  }
  start_col <- best_s
  end_col <- min(L, best_s + span - 1L)
} else {
  start_col <- max(1L, start_col)
  end_col <- min(L, end_col)
}

cols <- seq(start_col, end_col)
rows <- seq_along(seqs)
wt_chars <- strsplit(substr(seqs[1], start_col, end_col), "")[[1]]

df_cells <- do.call(rbind, lapply(rows, function(r) {
  ch <- strsplit(substr(seqs[r], start_col, end_col), "")[[1]]
  data.frame(
    seq_id = factor(names[r], levels = rev(names)),
    pos = cols,
    aa = ch,
    is_mut = (r > 1) & (ch != wt_chars),
    stringsAsFactors = FALSE
  )
}))

aa_group <- function(aa) {
  ifelse(aa %in% c("D", "E"), "Acidic",
  ifelse(aa %in% c("K", "R", "H"), "Basic",
  ifelse(aa %in% c("S", "T", "N", "Q", "C"), "Polar/Nuc",
  ifelse(aa %in% c("G", "P"), "Special",
  ifelse(aa %in% c("F", "Y", "W"), "Aromatic", "Hydrophobic")))))
}
df_cells$group <- ifelse(df_cells$is_mut, "Engineered Mut", aa_group(df_cells$aa))

cons_df <- do.call(rbind, lapply(cols, function(p) {
  sub <- df_cells$aa[df_cells$pos == p]
  tbl <- sort(table(sub), decreasing = TRUE)
  top_pct <- 100 * as.numeric(tbl[1]) / length(sub)
  probs <- as.numeric(tbl) / length(sub)
  h <- -sum(probs * log2(probs))
  bits <- max(0, log2(20) - h)
  data.frame(pos = p, conservation = top_pct, bits = bits)
}))

p_top <- ggplot(cons_df, aes(x = pos, y = bits)) +
  geom_col(aes(fill = conservation), width = 0.76) +
  scale_fill_gradient(low = "#94A3B8", high = "#1B7837", name = "Cons %") +
  labs(title = sprintf("Sequence Conservation Profile (cols %d-%d)", start_col, end_col),
       x = NULL, y = "Info (bits)") +
  theme_classic(base_size = 10) +
  theme(plot.title = element_text(face = "bold", size = 11),
        legend.position = "right")

p_msa <- ggplot(df_cells, aes(x = pos, y = seq_id)) +
  geom_tile(aes(fill = group), color = "white", linewidth = 0.35) +
  geom_text(aes(label = aa, fontface = ifelse(is_mut, "bold", "plain")),
            size = 2.9, family = "mono", color = "#0F172A") +
  scale_fill_manual(values = c(
    "Engineered Mut" = "#BBF7D0",
    "Acidic" = "#FECACA",
    "Basic" = "#BFDBFE",
    "Polar/Nuc" = "#CCFBF1",
    "Special" = "#FDE68A",
    "Aromatic" = "#DDD6FE",
    "Hydrophobic" = "#E2E8F0"
  ), name = "Chemistry") +
  labs(x = "Alignment Position (1-based)", y = NULL) +
  theme_minimal(base_size = 10) +
  theme(panel.grid = element_blank(),
        axis.text.y = element_text(face = "bold", size = 8.5))

p_all <- p_top / p_msa + plot_layout(heights = c(1.0, max(1.4, length(seqs) * 0.25)))
dir.create(dirname(out_path), recursive = TRUE, showWarnings = FALSE)
ggsave(out_path, p_all, width = 11.5, height = max(4.8, 2.4 + length(seqs) * 0.26), dpi = 300, bg = "white")
cat(sprintf("OK R MSA figure -> %s\n", out_path))
