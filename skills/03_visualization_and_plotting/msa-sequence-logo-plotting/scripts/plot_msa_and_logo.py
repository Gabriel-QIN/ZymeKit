#!/usr/bin/env python3
"""
CNS-grade 3-tier Sequence Logo (Shannon bits) + Conservation Bar + MSA Tile Matrix.
Supports aligned FASTA or multi-sequence FASTA of equal length.
"""

import argparse
import math
import os
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
import numpy as np

# Biochemical palette (CNS-softened Clustal/Taylor chemistry)
AA_COLORS: dict[str, str] = {
    "D": "#C62828", "E": "#D32F2F",  # Acidic
    "K": "#1D4ED8", "R": "#2563EB", "H": "#0284C7",  # Basic / Catalytic His
    "S": "#1B7837", "T": "#2E7D32", "N": "#0D9488", "Q": "#0F766E", "C": "#B45309",  # Polar / Nuc
    "G": "#D97706", "P": "#CA8A04",  # Special backbone
    "A": "#475569", "V": "#334155", "I": "#334155", "L": "#1E293B", "M": "#475569",  # Aliphatic
    "F": "#6D28D9", "Y": "#7C3AED", "W": "#5B21B6",  # Aromatic
    "-": "#94A3B8", "X": "#94A3B8",
}

AA_FILL_PASTEL: dict[str, str] = {
    "D": "#FADBD8", "E": "#FADBD8",
    "K": "#DBEAFE", "R": "#DBEAFE", "H": "#E0F2FE",
    "S": "#D1FAE5", "T": "#D1FAE5", "N": "#CCFBF1", "Q": "#CCFBF1", "C": "#FEF3C7",
    "G": "#FFEDD5", "P": "#FEF9C3",
    "A": "#F1F5F9", "V": "#E2E8F0", "I": "#E2E8F0", "L": "#E2E8F0", "M": "#E2E8F0",
    "F": "#EDE9FE", "Y": "#EDE9FE", "W": "#EDE9FE",
    "-": "#F8FAFC", "X": "#F8FAFC",
}


def read_fasta(path: str) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    cur_name = ""
    cur_seq: list[str] = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if not s:
                continue
            if s.startswith(">"):
                if cur_name:
                    records.append((cur_name, "".join(cur_seq).upper()))
                cur_name = s[1:].split()[0]
                cur_seq = []
            else:
                cur_seq.append(s)
    if cur_name:
        records.append((cur_name, "".join(cur_seq).upper()))
    if not records:
        raise ValueError(f"Empty FASTA: {path}")
    min_len = min(len(seq) for _, seq in records)
    return [(name, seq[:min_len]) for name, seq in records]


def compute_shannon_columns(seqs: list[str], start0: int, end0: int) -> tuple[list[list[tuple[str, float]]], list[float]]:
    n_seqs = len(seqs)
    e_n = (19.0) / (2.0 * math.log(2.0) * max(n_seqs, 2))
    cols_bits: list[list[tuple[str, float]]] = []
    cons_pct: list[float] = []
    for col in range(start0, end0):
        residues = [s[col] for s in seqs if col < len(s) and s[col] not in ("-", "X", "*")]
        if not residues:
            cols_bits.append([])
            cons_pct.append(0.0)
            continue
        counts = Counter(residues)
        total = len(residues)
        h = 0.0
        for cnt in counts.values():
            p = cnt / total
            h -= p * math.log2(p)
        r_info = max(0.0, math.log2(20.0) - h - e_n)
        # Scale by non-gap fraction
        gap_frac = total / max(n_seqs, 1)
        total_bits = r_info * gap_frac
        heights = [(aa, (cnt / total) * total_bits) for aa, cnt in sorted(counts.items(), key=lambda kv: kv[1])]
        cols_bits.append(heights)
        top_cnt = max(counts.values())
        cons_pct.append(100.0 * (top_cnt / n_seqs))
    return cols_bits, cons_pct


def draw_letter_stack(ax: plt.Axes, x_center: float, heights: list[tuple[str, float]], fp: FontProperties) -> None:
    y = 0.0
    width_target = 0.80
    for aa, h in heights:
        if h <= 0.02:
            continue
        tp = TextPath((0, 0), aa, size=1.0, prop=fp)
        bbox = tp.get_extents()
        bw = max(bbox.width, 1e-4)
        bh = max(bbox.height, 1e-4)
        trans = (
            Affine2D()
            .translate(-bbox.xmin, -bbox.ymin)
            .scale(width_target / bw, h / bh)
            .translate(x_center - width_target / 2.0, y)
        )
        patch = patches.PathPatch(
            trans.transform_path(tp),
            facecolor=AA_COLORS.get(aa, "#334155"),
            edgecolor="none",
        )
        ax.add_patch(patch)
        y += h


def find_informative_window(seqs: list[str], span: int) -> tuple[int, int]:
    L = len(seqs[0])
    if L <= span:
        return 1, L
    # Find center around conserved catalytic Ser/His/Glu or highest mutation variance
    diffs = [len({s[i] for s in seqs}) for i in range(L)]
    best_start = 0
    best_score = -1.0
    for st in range(0, L - span + 1):
        window = diffs[st : st + span]
        score = sum(1.8 if d > 1 else 0.0 for d in window)
        if score > best_score:
            best_score = score
            best_start = st
    return best_start + 1, best_start + span


def main() -> None:
    parser = argparse.ArgumentParser(description="CNS 3-tier Sequence Logo + Conservation + MSA Plot")
    parser.add_argument("--fasta", required=True)
    parser.add_argument("--out-stem", required=True)
    parser.add_argument("--start", type=int, default=0, help="1-based start column")
    parser.add_argument("--end", type=int, default=0, help="1-based end column")
    parser.add_argument("--highlight", default="", help="Comma-separated 1-based focus columns")
    parser.add_argument("--title", default="Multiple Sequence Alignment and Shannon Sequence Logo")
    args = parser.parse_args()

    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Liberation Sans", "Arial"],
            "font.size": 8.2,
            "axes.titlesize": 9.8,
            "axes.titleweight": "bold",
            "axes.labelsize": 8.4,
            "xtick.labelsize": 7.4,
            "ytick.labelsize": 7.4,
            "axes.linewidth": 0.72,
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
            "savefig.facecolor": "#FFFFFF",
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )

    records = read_fasta(args.fasta)
    names = [r[0][:24] for r in records]
    seqs = [r[1] for r in records]
    seq_len = len(seqs[0])

    if args.start > 0 and args.end >= args.start:
        start1 = max(1, args.start)
        end1 = min(seq_len, args.end)
    else:
        start1, end1 = find_informative_window(seqs, span=42)

    if end1 - start1 > 55:
        end1 = start1 + 55

    hl_cols = {int(x.strip()) for x in args.highlight.split(",") if x.strip().isdigit()}
    cols_bits, cons_pct = compute_shannon_columns(seqs, start1 - 1, end1)
    n_cols = end1 - start1 + 1
    n_rows = len(records)

    fig_h = max(4.8, 2.8 + n_rows * 0.27)
    fig, (ax_logo, ax_cons, ax_msa) = plt.subplots(
        3,
        1,
        figsize=(12.2, fig_h),
        dpi=300,
        sharex=True,
        gridspec_kw={"height_ratios": [1.35, 0.72, max(1.6, n_rows * 0.25)], "hspace": 0.14},
    )

    fp = FontProperties(family="DejaVu Sans", weight="bold")
    positions = list(range(start1, end1 + 1))

    # Tier 1: Sequence Logo
    ax_logo.text(-0.06, 1.12, "a", transform=ax_logo.transAxes, fontsize=11.5, fontweight="bold", va="top")
    for idx, pos in enumerate(positions):
        draw_letter_stack(ax_logo, pos, cols_bits[idx], fp)
        if pos in hl_cols:
            ax_logo.axvspan(pos - 0.48, pos + 0.48, color="#FEF2F2", zorder=0)
    ax_logo.set_ylim(0, 4.45)
    ax_logo.set_ylabel("Info (bits)")
    ax_logo.spines["top"].set_visible(False)
    ax_logo.spines["right"].set_visible(False)
    ax_logo.set_title(f"{args.title} (pos {start1}-{end1})", loc="left", pad=8)

    # Tier 2: Conservation %
    ax_cons.text(-0.06, 1.14, "b", transform=ax_cons.transAxes, fontsize=11.5, fontweight="bold", va="top")
    bar_colors = [
        "#C62828" if pos in hl_cols else ("#1B7837" if c >= 95.0 else ("#2B5C8F" if c >= 70.0 else "#94A3B8"))
        for pos, c in zip(positions, cons_pct)
    ]
    ax_cons.bar(positions, cons_pct, width=0.76, color=bar_colors, edgecolor="none")
    ax_cons.axhline(90, color="#64748B", lw=0.75, ls="--", alpha=0.6)
    ax_cons.set_ylim(0, 108)
    ax_cons.set_ylabel("Cons. (%)")
    ax_cons.spines["top"].set_visible(False)
    ax_cons.spines["right"].set_visible(False)

    # Tier 3: MSA tile grid
    ax_msa.text(-0.06, 1.06, "c", transform=ax_msa.transAxes, fontsize=11.5, fontweight="bold", va="top")
    wt_seq = seqs[0]
    for r_idx, seq in enumerate(seqs):
        y = n_rows - 1 - r_idx
        for pos in positions:
            aa = seq[pos - 1]
            is_mut = r_idx > 0 and aa != wt_seq[pos - 1]
            bg = "#DCFCE7" if is_mut else AA_FILL_PASTEL.get(aa, "#F8FAFC")
            edge = "#15803D" if is_mut else ("#DC2626" if pos in hl_cols else "#E2E8F0")
            lw = 1.05 if (is_mut or pos in hl_cols) else 0.35
            rect = patches.Rectangle((pos - 0.46, y - 0.44), 0.92, 0.88, facecolor=bg, edgecolor=edge, linewidth=lw)
            ax_msa.add_patch(rect)
            ax_msa.text(
                pos,
                y,
                aa,
                ha="center",
                va="center",
                fontsize=7.3,
                fontfamily="monospace",
                fontweight="bold" if (is_mut or pos in hl_cols or r_idx == 0) else "normal",
                color="#14532D" if is_mut else ("#991B1B" if pos in hl_cols else "#1E293B"),
            )

    ax_msa.set_ylim(-0.6, n_rows - 0.4)
    ax_msa.set_xlim(start1 - 0.65, end1 + 0.65)
    ax_msa.set_yticks([n_rows - 1 - i for i in range(n_rows)])
    ax_msa.set_yticklabels(names, fontsize=7.6)
    tick_step = max(1, n_cols // 10)
    ticks = list(range(start1, end1 + 1, tick_step))
    ax_msa.set_xticks(ticks)
    ax_msa.set_xticklabels([str(t) for t in ticks])
    ax_msa.set_xlabel("Alignment Column (1-based residue index)")
    ax_msa.spines["top"].set_visible(False)
    ax_msa.spines["right"].set_visible(False)

    fig.subplots_adjust(left=0.17, right=0.98, top=0.91, bottom=0.10)
    out_dir = os.path.dirname(os.path.abspath(args.out_stem))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    for ext in ("svg", "png", "pdf"):
        out_path = f"{args.out_stem}.{ext}"
        save_kw = {"dpi": 300} if ext == "png" else {}
        fig.savefig(out_path, **save_kw)
    plt.close(fig)
    print(f"OK MSA + Sequence Logo saved -> {args.out_stem}.{{svg,png,pdf}}")


if __name__ == "__main__":
    main()
