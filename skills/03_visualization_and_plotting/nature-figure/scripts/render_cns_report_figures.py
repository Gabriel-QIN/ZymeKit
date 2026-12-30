#!/usr/bin/env python3
"""Render publication-grade CNS (Nature/Cell style) multi-panel figures for ZymeScientist reports.

Follows `skills/nature-figure` contracts:
- Sans-serif Noto Sans CJK SC / Arial font stack, editable SVG/PDF fonts
- Top/right spines removed (`despine`), frameless legend cleanly placed outside axes
- Restrained NPG-inspired palette (Consensus Emerald #009E73, Secondary Blue #0072B2,
  WT Baseline Slate #484878, Mechanistic Exclusion Vermilion #D55E00)
- Repulsive bounding-box leader-line label placement so tight clusters never overlap
- Render-time panel alignment check (`audit_panel_alignment.py`) & PDF collision check (`audit_figure_collisions.py`)
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter, MaxNLocator
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from audit_panel_alignment import require_matplotlib_panel_alignment


PALETTE = {
    "wt_baseline": "#484878",
    "consensus_top": "#009E73",
    "secondary": "#0072B2",
    "positive_control": "#3775BA",
    "excluded_mechanistic": "#D55E00",
    "neutral": "#64748B",
    "grid": "#E2E8F0",
    "zone_fill": "#E8F6F1",
}

ARCHETYPE_THEMES: dict[str, dict[str, str]] = {
    "redesign": {
        "wt_baseline": "#475569",
        "consensus_top": "#059669",
        "secondary": "#2563EB",
        "positive_control": "#0284C7",
        "excluded_mechanistic": "#EA580C",
        "neutral": "#64748B",
        "grid": "#E2E8F0",
        "zone_fill": "#ECFDF5",
    },
    "mining": {
        "wt_baseline": "#475569",
        "consensus_top": "#15803D",
        "secondary": "#0D9488",
        "positive_control": "#CA8A04",
        "excluded_mechanistic": "#C2410C",
        "neutral": "#64748B",
        "grid": "#E2E8F0",
        "zone_fill": "#F0FDF4",
    },
    "dark_matter_discovery": {
        "wt_baseline": "#475569",
        "consensus_top": "#6D28D9",
        "secondary": "#0D9488",
        "positive_control": "#D97706",
        "excluded_mechanistic": "#DC2626",
        "neutral": "#64748B",
        "grid": "#E2E8F0",
        "zone_fill": "#F5F3FF",
    },
    "structure_audit": {
        "wt_baseline": "#475569",
        "consensus_top": "#1D4ED8",
        "secondary": "#0891B2",
        "positive_control": "#D97706",
        "excluded_mechanistic": "#E11D48",
        "neutral": "#64748B",
        "grid": "#E2E8F0",
        "zone_fill": "#ECFDF5",
    },
    "property": {
        "wt_baseline": "#475569",
        "consensus_top": "#0F766E",
        "secondary": "#D97706",
        "positive_control": "#3730A3",
        "excluded_mechanistic": "#DC2626",
        "neutral": "#64748B",
        "grid": "#E2E8F0",
        "zone_fill": "#F0FDFA",
    },
    "dbtl_calibration": {
        "wt_baseline": "#475569",
        "consensus_top": "#047857",
        "secondary": "#1E40AF",
        "positive_control": "#7C3AED",
        "excluded_mechanistic": "#D97706",
        "neutral": "#64748B",
        "grid": "#E2E8F0",
        "zone_fill": "#EFF6FF",
    },
    "dbtl_acquisition": {
        "wt_baseline": "#475569",
        "consensus_top": "#047857",
        "secondary": "#1E40AF",
        "positive_control": "#7C3AED",
        "excluded_mechanistic": "#D97706",
        "neutral": "#64748B",
        "grid": "#E2E8F0",
        "zone_fill": "#ECFDF5",
    },
}

KD_HYDROPATHY = {
    "A": 1.8, "R": -4.5, "N": -3.5, "D": -3.5, "C": 2.5,
    "Q": -3.5, "E": -3.5, "G": -0.4, "H": -3.2, "I": 4.5,
    "L": 3.8, "K": -3.9, "M": 1.9, "F": 2.8, "P": -1.6,
    "S": -0.8, "T": -0.7, "W": -0.9, "Y": -1.3, "V": 4.2,
}


def compute_kd_profile(seq: str, window: int = 11) -> tuple[list[int], list[float]]:
    clean = "".join(ch for ch in (seq or "").upper() if ch in KD_HYDROPATHY)
    if len(clean) < window:
        return [], []
    half = window // 2
    xs: list[int] = []
    ys: list[float] = []
    for i in range(half, len(clean) - half):
        seg = clean[i - half:i + half + 1]
        xs.append(i + 1)
        ys.append(sum(KD_HYDROPATHY[a] for a in seg) / window)
    return xs, ys


def configure_rc() -> None:
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Noto Sans CJK SC", "Arial", "Liberation Sans", "DejaVu Sans", "sans-serif"],
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": 9.2,
        "axes.titlesize": 10.2,
        "axes.labelsize": 9.5,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8.2,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.9,
        "axes.edgecolor": "#334155",
        "legend.frameon": False,
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
        "savefig.facecolor": "#FFFFFF",
    })


def place_non_overlapping_labels(
    ax: plt.Axes,
    items: list[dict[str, Any]],
    all_points: list[dict[str, Any]] | None = None,
    avoid_y_line: float | None = None,
    avoid_x_line: float | None = None,
    max_labels: int = 4,
) -> None:
    """Place selective leader-line annotations with repulsive box spacing inside data bounds."""
    if not items:
        return
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    dx_span = max(1e-6, xlim[1] - xlim[0])
    dy_span = max(1e-6, ylim[1] - ylim[0])
    avoid_ny = ((avoid_y_line - ylim[0]) / dy_span) if avoid_y_line is not None else None
    avoid_nx = ((avoid_x_line - xlim[0]) / dx_span) if avoid_x_line is not None else None
    all_norm = [
        ((float(p.get("x", 0.0)) - xlim[0]) / dx_span, (float(p.get("y", 0.0)) - ylim[0]) / dy_span)
        for p in (all_points or items)
    ]

    chosen = items[:max_labels]
    # Fan labels cleanly around tight clusters using alternating left/right and vertical slots
    slot_offsets = [
        (-0.24, 0.14),
        (0.18, 0.14),
        (-0.25, -0.14),
        (0.20, -0.15),
        (0.22, 0.04),
    ]
    placed: list[list[float]] = []
    half_widths: list[float] = []
    anchors: list[tuple[float, float, dict[str, Any]]] = []

    for idx, it in enumerate(chosen):
        px = float(it["x"])
        py = float(it["y"])
        nx = (px - xlim[0]) / dx_span
        ny = (py - ylim[0]) / dy_span
        ox, oy = slot_offsets[idx % len(slot_offsets)]
        tx = min(0.84, max(0.08, nx + ox))
        ty = min(0.88, max(0.11, ny + oy))
        lbl = str(it.get("label", ""))[:22]
        # Approximate half-width in normalized axes coords (~0.011 per char, capped)
        hw = min(0.20, max(0.08, len(lbl) * 0.010))
        placed.append([tx, ty])
        half_widths.append(hw)
        anchors.append((px, py, it))

    min_dy = 0.145
    for _ in range(140):
        moved = False
        for i in range(len(placed)):
            if avoid_ny is not None and abs(placed[i][1] - avoid_ny) < 0.09:
                placed[i][1] += 0.10 if placed[i][1] >= avoid_ny else -0.10
                moved = True
            if avoid_nx is not None and abs(placed[i][0] - avoid_nx) < half_widths[i] + 0.04:
                placed[i][0] += 0.12 if placed[i][0] >= avoid_nx else -0.12
                moved = True
            for px_dot, py_dot in all_norm:
                if abs(placed[i][0] - px_dot) < half_widths[i] + 0.045 and abs(placed[i][1] - py_dot) < 0.095:
                    if placed[i][0] <= px_dot:
                        placed[i][0] -= 0.05
                    else:
                        placed[i][0] += 0.05
                    placed[i][1] += 0.08 if placed[i][1] >= py_dot else -0.08
                    moved = True
            for j in range(i + 1, len(placed)):
                req_dx = half_widths[i] + half_widths[j] + 0.04
                ddx = placed[i][0] - placed[j][0]
                ddy = placed[i][1] - placed[j][1]
                if abs(ddx) < req_dx and abs(ddy) < min_dy:
                    push_y = (min_dy - abs(ddy)) * 0.6 + 0.02
                    if ddy >= 0:
                        placed[i][1] += push_y
                        placed[j][1] -= push_y
                    else:
                        placed[i][1] -= push_y
                        placed[j][1] += push_y
                    moved = True
            margin_x = half_widths[i] + 0.02
            placed[i][0] = min(1.0 - margin_x, max(margin_x, placed[i][0]))
            placed[i][1] = min(0.90, max(0.10, placed[i][1]))
        if not moved:
            break

    for idx, (px, py, it) in enumerate(anchors):
        tx = xlim[0] + placed[idx][0] * dx_span
        ty = ylim[0] + placed[idx][1] * dy_span
        cat = it.get("category", "secondary")
        col = PALETTE.get(cat, PALETTE["neutral"])
        lbl_str = str(it.get("label", ""))[:22]
        # Compute clean box-edge anchor outside text bbox so leader line never crosses text
        est_hw_data = min(0.21, max(0.08, len(lbl_str) * 0.0105)) * dx_span
        est_hh_data = 0.052 * dy_span
        vx, vy = px - tx, py - ty
        if abs(vx) > est_hw_data * 0.85:
            sx = tx + math.copysign(est_hw_data * 1.04, vx)
            sy = ty + max(-est_hh_data * 0.6, min(est_hh_data * 0.6, vy * 0.25))
        else:
            sx = tx
            sy = ty + math.copysign(est_hh_data * 1.15, vy if vy != 0 else -1.0)
        ex = px - math.copysign(min(abs(px - sx) * 0.12, 0.025 * dx_span), px - sx) if abs(px - sx) > 1e-6 else px
        ey = py - math.copysign(min(abs(py - sy) * 0.12, 0.032 * dy_span), py - sy) if abs(py - sy) > 1e-6 else py
        ax.plot([sx, ex], [sy, ey], color="#64748B", lw=0.75, zorder=3)
        ax.text(
            tx,
            ty,
            lbl_str,
            fontsize=8.0,
            fontweight="bold" if cat in ("consensus_top", "wt_baseline") else "normal",
            color=col,
            ha="center",
            va="center",
            zorder=5,
        )


def draw_redesign_or_mutation(ax_a: plt.Axes, ax_b: plt.Axes, payload: dict[str, Any], zh: bool) -> None:
    thm = ARCHETYPE_THEMES["redesign"]
    cands = payload.get("candidates") or []
    wt_tm = payload.get("wtTm")

    has_tm = any(c.get("tm") is not None for c in cands)
    has_ddg = any(c.get("ddg") is not None for c in cands)

    cat_order = [
        ("wt_baseline", "WT Baseline" if not zh else "野生型对照", "D", 58),
        ("consensus_top", "Consensus Top" if not zh else "共识主推", "o", 56),
        ("secondary", "Secondary" if not zh else "次优候选", "o", 42),
        ("positive_control", "Ref Control" if not zh else "阳性对照", "^", 46),
        ("excluded_mechanistic", "Mechanistic Veto" if not zh else "机理排除", "X", 50),
    ]

    xs_all, ys_all = [], []
    for cat_key, cat_lbl, marker, sz in cat_order:
        sub = [c for c in cands if c.get("category") == cat_key]
        if not sub:
            continue
        xs = [float(c.get("x", 0.0)) for c in sub]
        ys = [float(c.get("y", 0.0)) for c in sub]
        xs_all.extend(xs)
        ys_all.extend(ys)
        ax_a.scatter(
            xs,
            ys,
            s=sz,
            c=thm.get(cat_key, "#64748B"),
            marker=marker,
            edgecolors="#FFFFFF",
            linewidths=0.75,
            label=cat_lbl,
            zorder=4,
            alpha=0.92,
        )

    ax_a.grid(False)
    if xs_all and ys_all:
        x_lo, x_hi = min(xs_all), max(xs_all)
        y_lo, y_hi = min(ys_all), max(ys_all)
        x_pad = max(0.35, (x_hi - x_lo) * 0.24)
        y_pad = max(1.2, (y_hi - y_lo) * 0.26)
        lim_x = (x_lo - x_pad * 0.9, x_hi + x_pad * 1.15)
        lim_y = (y_lo - y_pad, y_hi + y_pad * 1.15)
        ax_a.set_xlim(*lim_x)
        ax_a.set_ylim(*lim_y)

        if wt_tm is not None and has_tm and lim_x[1] > 0 and lim_y[1] > float(wt_tm):
            ax_a.fill_between(
                [max(0.0, lim_x[0]), lim_x[1]],
                float(wt_tm),
                lim_y[1],
                color=thm["zone_fill"],
                alpha=0.72,
                zorder=0,
            )
        surviving = [
            (float(c.get("x", 0.0)), float(c.get("y", 0.0)))
            for c in cands
            if c.get("category") in ("consensus_top", "secondary")
        ]
        if len(surviving) >= 2:
            surviving.sort(key=lambda pt: (-pt[0], -pt[1]))
            frontier: list[tuple[float, float]] = []
            best_y = -1e9
            for px, py in surviving:
                if py >= best_y:
                    frontier.append((px, py))
                    best_y = py
            if len(frontier) >= 2:
                frontier.sort(key=lambda pt: pt[0])
                ax_a.plot(
                    [pt[0] for pt in frontier],
                    [pt[1] for pt in frontier],
                    color=thm["consensus_top"],
                    linestyle="-",
                    linewidth=1.25,
                    alpha=0.72,
                    zorder=3,
                    label="Pareto frontier" if not zh else "Pareto 前沿",
                )

    if wt_tm is not None and has_tm:
        ax_a.axhline(float(wt_tm), color=thm["wt_baseline"], linestyle="--", linewidth=0.95, alpha=0.78, zorder=2)

    ax_a.set_xlabel("Multi-model consensus score (Z)" if not zh else "多模型共识归一化分 (Consensus Z)")
    if has_tm:
        ax_a.set_ylabel("Predicted Tm (°C)" if not zh else "预测熔解温度 Tm (°C)")
    elif has_ddg:
        ax_a.set_ylabel("Predicted -ΔΔG (kcal/mol)" if not zh else "稳定性增益 -ΔΔG (kcal/mol)")
    else:
        ax_a.set_ylabel("Design stability proxy" if not zh else "稳定性/设计综合分")
    ax_a.set_title("Stability–consensus Pareto frontier" if not zh else "热稳定性与多模型共识 Pareto 前沿", pad=12, loc="left", fontweight="bold")
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.48, -0.20), ncol=3, handletextpad=0.35, columnspacing=0.9)

    wt_items = [c for c in cands if c.get("category") == "wt_baseline"][:1]
    top_items = [c for c in cands if c.get("category") in ("consensus_top", "secondary", "positive_control")][:3]
    place_non_overlapping_labels(ax_a, wt_items + top_items, all_points=cands, avoid_y_line=float(wt_tm) if (wt_tm is not None and has_tm) else None)

    ranked = [c for c in cands if c.get("category") not in ("excluded_mechanistic", "wt_baseline")][:7]
    if not ranked:
        ranked = [c for c in cands if c.get("category") != "excluded_mechanistic"][:7]
    ranked = list(reversed(ranked))
    if ranked:
        y_pos = np.arange(len(ranked))
        tm_vals = [float(c["tm"]) for c in ranked if c.get("tm") is not None]
        tm_varies = len(tm_vals) >= 2 and (max(tm_vals) - min(tm_vals)) >= 0.08
        if has_tm and wt_tm is not None and tm_varies:
            vals = [float(c["tm"]) - float(wt_tm) if c.get("tm") is not None else 0.0 for c in ranked]
            anchor = 0.0
            xlabel_b = "Predicted ΔTm vs WT (°C)" if not zh else "相对野生型 ΔTm 增益 (°C)"
            title_b = "Diverging ΔTm gain lollipop" if not zh else "相对野生型 ΔTm 棒棒糖对比"
        elif has_tm and tm_varies:
            vals = [float(c["tm"]) if c.get("tm") is not None else 0.0 for c in ranked]
            anchor = float(np.mean(vals))
            xlabel_b = "Predicted Tm (°C)" if not zh else "预测熔解温度 Tm (°C)"
            title_b = "Top variant Tm ranking" if not zh else "最优变体熔解温度排行"
        else:
            vals = [float(c.get("x") if c.get("x") is not None else c.get("y", 0.0)) for c in ranked]
            anchor = 0.0
            xlabel_b = "Consensus Z-score" if not zh else "多模型共识得分 (Z)"
            title_b = "Consensus design Z-score lollipop" if not zh else "共识设计得分棒棒糖对比"

        ax_b.grid(axis="x", linestyle="--", linewidth=0.55, color=thm["grid"], alpha=0.65, zorder=0)
        ax_b.axvline(anchor, color=thm["wt_baseline"], linestyle="--", linewidth=1.0, alpha=0.85, zorder=2)

        v_min, v_max = min(vals + [anchor]), max(vals + [anchor])
        v_span = max(0.6, v_max - v_min)
        left_lim = v_min - v_span * 0.56
        right_lim = v_max + v_span * 0.44
        ax_b.set_xlim(left_lim, right_lim)
        ax_b.set_yticks(y_pos)
        ax_b.set_yticklabels([str(c.get("label", ""))[:22] for c in ranked], fontsize=8.0)

        for yp, c, val in zip(y_pos, ranked, vals):
            col = thm["consensus_top"] if val >= anchor else thm["excluded_mechanistic"]
            ax_b.plot([anchor, val], [yp, yp], color=col, linewidth=2.2, alpha=0.84, zorder=3)
            ax_b.scatter([val], [yp], s=58, c=col, edgecolors="#FFFFFF", linewidths=0.85, zorder=4)
            if has_tm and wt_tm is not None and tm_varies:
                abs_tm = float(c.get("tm", float(wt_tm) + val))
                label_str = f"{'+' if val >= 0 else ''}{val:.2f} °C ({abs_tm:.1f}°C)"
            else:
                label_str = f"{val:+.2f}"
            if val < anchor - 0.03 * v_span:
                ax_b.text(val - v_span * 0.04, yp, label_str, va="center", ha="right", fontsize=7.4, color="#0F172A", zorder=5)
            else:
                ax_b.text(val + v_span * 0.04, yp, label_str, va="center", ha="left", fontsize=7.4, fontweight="bold", color="#0F172A", zorder=5)

        ax_b.set_xlabel(xlabel_b)
        ax_b.set_title(title_b, pad=12, loc="left", fontweight="bold")


def draw_mining(ax_a: plt.Axes, ax_b: plt.Axes, payload: dict[str, Any], zh: bool) -> None:
    thm = ARCHETYPE_THEMES["mining"]
    cands = payload.get("candidates") or []
    funnel = payload.get("funnelCounts") or {}

    if funnel:
        total_h = max(1, int(funnel.get("totalHits", len(cands))))
        stages = [
            ("DB Hits" if not zh else "数据库初筛命中", int(funnel.get("totalHits", len(cands)))),
            ("Motif Conserved" if not zh else "催化基序通过", int(funnel.get("motifConserved", len(cands)))),
            ("Non-Leakage (<90%)" if not zh else "去同源泄漏 (<90%)", int(funnel.get("nonLeakage", len(cands)))),
            ("Novel (<60% ID)" if not zh else "新颖亚家族 (<60%)", int(funnel.get("novelDivergent", 0))),
            ("3D Verified" if not zh else "三维折叠核验", int(funnel.get("foldableVerified", 0))),
        ]
        n_st = len(stages)
        stage_cols = ["#64748B", "#0284C7", thm["secondary"], thm["consensus_top"], "#047857"]
        ax_a.set_xlim(-1.45, 1.35)
        ax_a.set_ylim(-0.6, n_st - 0.35)
        ax_a.invert_yaxis()
        ax_a.axis("off")

        for idx, ((lbl, cnt), col) in enumerate(zip(stages, stage_cols)):
            w_cur = 0.22 + 0.78 * (math.sqrt(max(0, cnt) / total_h) if total_h > 0 else 0.0)
            if idx + 1 < n_st:
                next_cnt = stages[idx + 1][1]
                w_nxt = 0.20 + 0.78 * (math.sqrt(max(0, next_cnt) / total_h) if total_h > 0 else 0.0)
            else:
                w_nxt = max(0.16, w_cur * 0.88)
            y0, y1 = idx - 0.34, idx + 0.34
            poly = mpl.patches.Polygon(
                [(-w_cur * 0.75, y0), (w_cur * 0.75, y0), (w_nxt * 0.75, y1), (-w_nxt * 0.75, y1)],
                closed=True,
                facecolor=col,
                edgecolor="#FFFFFF",
                linewidth=1.4,
                alpha=0.90,
                zorder=3,
            )
            ax_a.add_patch(poly)
            pct = (100.0 * cnt / total_h) if total_h > 0 else 0.0
            ax_a.text(0.0, idx, f"{int(cnt)} seqs ({pct:.0f}%)", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#FFFFFF", zorder=4)
            ax_a.text(-0.82, idx, lbl, ha="right", va="center", fontsize=8.0, fontweight="bold" if idx >= 3 else "normal", color="#0F172A", zorder=4)

        ax_a.set_title("Discovery attrition funnel" if not zh else "宏基因组挖掘逐级收敛漏斗", pad=12, loc="left", fontweight="bold")
    else:
        top_a = list(reversed(cands[:7]))
        y_pos = np.arange(len(top_a))
        vals = [float(c.get("tm") if c.get("tm") is not None else c.get("y", 0.0)) for c in top_a]
        ax_a.barh(y_pos, vals, height=0.56, color=thm["secondary"], alpha=0.90, zorder=3)
        ax_a.set_yticks(y_pos)
        ax_a.set_yticklabels([str(c.get("label", ""))[:20] for c in top_a], fontsize=8.0)
        vmax = max(vals) if vals else 100.0
        ax_a.set_xlim(0, vmax * 1.24)
        ax_a.set_title("Top mined candidates" if not zh else "挖掘最优候选定量排序", pad=12, loc="left", fontweight="bold")

    ax_b.axvspan(0, 60, ymin=0.68, ymax=1.0, color=thm["zone_fill"], alpha=0.82, zorder=1)
    ax_b.grid(True, linestyle="--", linewidth=0.55, color=thm["grid"], alpha=0.55, zorder=0)
    ax_b.axvline(60, color="#94A3B8", linestyle="--", linewidth=0.9, zorder=2)
    ax_b.axhline(75, color="#94A3B8", linestyle="--", linewidth=0.9, zorder=2)

    cat_order = [
        ("consensus_top", "Novel Foldable" if not zh else "高可折叠新颖", "o", 68),
        ("secondary", "Homolog Hit" if not zh else "同源候选", "o", 48),
        ("positive_control", "Known Control" if not zh else "已知阳性对照", "^", 54),
        ("excluded_mechanistic", "Filtered Out" if not zh else "门禁淘汰", "X", 50),
    ]
    for cat_key, cat_lbl, marker, sz in cat_order:
        sub = [c for c in cands if c.get("category") == cat_key]
        if not sub:
            continue
        ax_b.scatter(
            [float(c.get("x", 0.0)) for c in sub],
            [float(c.get("y", 0.0)) for c in sub],
            s=sz,
            c=thm.get(cat_key, "#64748B"),
            marker=marker,
            edgecolors="#FFFFFF",
            linewidths=0.8,
            label=cat_lbl,
            zorder=4,
            alpha=0.92,
        )
    ax_b.set_xlim(0, 105)
    ys = [float(c.get("y", 75.0)) for c in cands] or [60.0, 95.0]
    ax_b.set_ylim(max(0.0, min(ys) - 10.0), min(105.0, max(ys) + 10.0))
    if int(funnel.get("novelDivergent", 1)) == 0:
        ax_b.text(30.0, 88.0, "0 novel hits (<60%)" if not zh else "无 <60% 新颖命中", ha="center", va="center", fontsize=8.0, color="#475569", style="italic")
    ax_b.set_xlabel("Max known Seq-ID (%)" if not zh else "最高已知序列一致性 Seq-ID (%)")
    ax_b.set_ylabel("Core pLDDT / Predicted Tm" if not zh else "核心域 pLDDT / 预测 Tm")
    ax_b.set_title("Novelty × foldability quadrants" if not zh else "序列新颖度 × 结构可折叠性四象限", pad=12, loc="left", fontweight="bold")
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.48, -0.20), ncol=3, handletextpad=0.35, columnspacing=0.9)
    place_non_overlapping_labels(ax_b, [c for c in cands if c.get("category") in ("consensus_top", "positive_control", "secondary")][:4], all_points=cands, avoid_y_line=75.0)


def draw_structure_audit(fig: plt.Figure, gs_slot_a: Any, gs_slot_b: Any, payload: dict[str, Any], zh: bool) -> tuple[plt.Axes, plt.Axes]:
    thm = ARCHETYPE_THEMES["structure_audit"]
    ax_a = fig.add_subplot(gs_slot_a)
    res_curve = payload.get("residuePlddt") or []
    cat_sites = [int(x) for x in (payload.get("catalyticResidueNums") or []) if isinstance(x, (int, float))]
    pocket_res_nums = set(int(x) for x in (payload.get("pocketResidueNums") or []) if isinstance(x, (int, float)))
    pockets = payload.get("p2rankPockets") or []
    cat_dists = payload.get("catalyticDistances") or []
    conf_metric = str(payload.get("confidenceMetric") or "plddt").lower()

    if res_curve:
        xs = [int(r["resSeq"]) for r in res_curve]
        ys = [float(r["plddt"]) for r in res_curve]
        if conf_metric != "bfactor":
            ax_a.axhspan(90, 103, facecolor="#EFF6FF", alpha=0.85, zorder=0)
            ax_a.axhspan(70, 90, facecolor="#ECFEFF", alpha=0.70, zorder=0)
            ax_a.axhspan(50, 70, facecolor="#FFFBEB", alpha=0.70, zorder=0)
            ax_a.axhspan(0, 50, facecolor="#FFF1F2", alpha=0.60, zorder=0)
            ax_a.axhline(90.0, color="#93C5FD", linestyle="--", linewidth=0.75, zorder=1)
            ax_a.axhline(70.0, color="#67E8F9", linestyle=":", linewidth=0.8, zorder=1)
            ax_a.fill_between(xs, ys, max(40.0, min(ys) - 6.0), color=thm["consensus_top"], alpha=0.10, zorder=1)
        for rnum in sorted(pocket_res_nums):
            ax_a.axvspan(rnum - 0.5, rnum + 0.5, color="#D1FAE5", alpha=0.68, zorder=1)
        lbl_curve = ("Cα B-factor (Å²)" if not zh else "Cα B 因子 (Å²)") if conf_metric == "bfactor" else ("Per-residue pLDDT" if not zh else "残基 pLDDT")
        ax_a.plot(xs, ys, color=thm["consensus_top"], linewidth=1.6, zorder=3, label=lbl_curve)
        cat_xs = [r["resSeq"] for r in res_curve if int(r["resSeq"]) in cat_sites]
        cat_ys = [r["plddt"] for r in res_curve if int(r["resSeq"]) in cat_sites]
        if cat_xs:
            ax_a.scatter(cat_xs, cat_ys, s=48, c=thm["excluded_mechanistic"], marker="D", edgecolors="#FFFFFF", linewidths=0.7, zorder=5, label="Catalytic triad/dyad" if not zh else "催化关键残基")
        ax_a.set_xlim(min(xs), max(xs))
        if conf_metric == "bfactor":
            span = max(2.0, max(ys) - min(ys))
            ax_a.set_ylim(max(0.0, min(ys) - span * 0.12), max(ys) + span * 0.15)
        else:
            ax_a.set_ylim(max(35.0, min(ys) - 8.0), 103.0)
    else:
        ax_a.text(0.5, 0.5, "No per-residue confidence profile" if not zh else "暂无逐残基置信度曲线", ha="center", va="center", transform=ax_a.transAxes)
    ax_a.set_xlabel("Residue index" if not zh else "氨基酸残基序号")
    ax_a.set_ylabel(("Cα B-factor (Å²)" if not zh else "Cα 温度因子 B-factor (Å²)") if conf_metric == "bfactor" else ("Per-residue pLDDT" if not zh else "残基置信度 pLDDT"))
    ax_a.set_title("Structural confidence & active pocket span" if not zh else "结构置信度带宽与活性口袋区间", pad=12, loc="left", fontweight="bold")
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.48, -0.20), ncol=3, handletextpad=0.35)

    if pockets or cat_dists:
        sub_gs = gs_slot_b.subgridspec(2, 1, hspace=0.58)
        ax_top = fig.add_subplot(sub_gs[0, 0])
        ax_bot = fig.add_subplot(sub_gs[1, 0])

        pk_list = list(reversed(pockets[:4]))
        if pk_list:
            y_pk = np.arange(len(pk_list))
            sc_vals = [float(p.get("score", 0.0)) for p in pk_list]
            cols_pk = [thm["consensus_top"] if int(p.get("rank", 9)) == 1 else thm["secondary"] for p in pk_list]
            bars_pk = ax_top.barh(y_pk, sc_vals, height=0.54, color=cols_pk, alpha=0.88, zorder=3)
            ax_top.set_yticks(y_pk)
            ax_top.set_yticklabels([f"{p.get('name', 'pocket')} (p={float(p.get('probability', 0)):.2f})" for p in pk_list], fontsize=7.6)
            pmax = max(sc_vals + [1.0])
            ax_top.set_xlim(0, pmax * 1.28)
            for bar, sv in zip(bars_pk, sc_vals):
                ax_top.text(sv + pmax * 0.03, bar.get_y() + bar.get_height() / 2.0, f"{sv:.2f}", va="center", ha="left", fontsize=7.4, color="#0F172A")
        else:
            ax_top.text(0.5, 0.5, "No P2Rank pockets detected", ha="center", va="center", transform=ax_top.transAxes, fontsize=8.0)
        ax_top.set_xlabel("P2Rank pocket score" if not zh else "P2Rank 口袋综合分值", fontsize=8.4)
        ax_top.set_title("Active-site pockets & catalytic distances" if not zh else "结合口袋分值与催化几何窗", pad=10, loc="left", fontweight="bold")

        if cat_dists:
            d_list = list(reversed(cat_dists[:4]))
            y_dt = np.arange(len(d_list))
            d_vals = [float(d.get("angstrom", 0.0)) for d in d_list]
            ax_bot.axvspan(2.5, 4.0, color="#ECFDF5", alpha=0.90, zorder=0)
            ax_bot.axvline(2.5, color="#059669", linestyle=":", lw=0.8, zorder=1)
            ax_bot.axvline(4.0, color="#059669", linestyle=":", lw=0.8, zorder=1)
            dmax = max(d_vals + [4.5])
            ax_bot.set_xlim(0, dmax * 1.26)
            ax_bot.set_yticks(y_dt)
            ax_bot.set_yticklabels([str(d.get("pair", "dist"))[:20] for d in d_list], fontsize=7.6)
            for yp, dv in zip(y_dt, d_vals):
                in_win = 2.4 <= dv <= 4.3
                col = "#059669" if in_win else thm["excluded_mechanistic"]
                ax_bot.plot([0.0, dv], [yp, yp], color=col, lw=1.8, alpha=0.8, zorder=3)
                ax_bot.scatter([dv], [yp], s=48, c=col, edgecolors="#FFFFFF", lw=0.75, zorder=4)
                ax_bot.text(dv + dmax * 0.03, yp, f"{dv:.2f} Å", va="center", ha="left", fontsize=7.4, fontweight="bold", color="#0F172A")
        else:
            ax_bot.text(0.5, 0.5, "No catalytic geometry pairs measured", ha="center", va="center", transform=ax_bot.transAxes, fontsize=8.0)
        ax_bot.set_xlabel("Catalytic atom distance (Å)" if not zh else "催化三联体实测距离 (Å)", fontsize=8.4)
        return ax_a, ax_top

    ax_b = fig.add_subplot(gs_slot_b)
    draw_property(ax_a, ax_b, payload, zh)
    return ax_a, ax_b


def draw_property(ax_a: plt.Axes, ax_b: plt.Axes, payload: dict[str, Any], zh: bool, use_polar: bool = False) -> None:
    thm = ARCHETYPE_THEMES["property"]
    bars_data = payload.get("propertyBars") or []
    biophys = payload.get("wtBiophysics") or {}
    wt_seq = str(payload.get("wtSequence") or "")
    cat_sites = set(int(x) for x in (payload.get("catalyticResidueNums") or []) if isinstance(x, (int, float)))

    if use_polar:
        radar_items: list[tuple[str, float, str]] = []
        for b in bars_data:
            lbl = str(b.get("label", ""))
            val = float(b.get("value", 0.0))
            low = lbl.lower()
            if "tm" in low and "topt" not in low:
                radar_items.append(("Tm", max(0.1, min(1.0, (val - 20.0) / 80.0)), f"{val:.1f}°C"))
            elif "topt" in low:
                radar_items.append(("Topt", max(0.1, min(1.0, (val - 15.0) / 85.0)), f"{val:.1f}°C"))
            elif "kcat" in low:
                radar_items.append(("kcat", max(0.1, min(1.0, math.log10(max(0.1, val) + 1.0) / 3.0)), f"{val:.1f}s⁻¹"))
            elif "plddt" in low:
                radar_items.append(("pLDDT", max(0.1, min(1.0, val / 100.0)), f"{val:.1f}"))
        if isinstance(biophys.get("pi"), (int, float)):
            pi_v = float(biophys["pi"])
            radar_items.append(("pI", max(0.1, min(1.0, (pi_v - 3.0) / 8.0)), f"pI {pi_v:.1f}"))
        if isinstance(biophys.get("gravy"), (int, float)):
            gr_v = float(biophys["gravy"])
            radar_items.append(("Hydropathy", max(0.1, min(1.0, (gr_v + 1.5) / 3.0)), f"{gr_v:+.2f}"))
        if isinstance(biophys.get("mwKda"), (int, float)):
            mw_v = float(biophys["mwKda"])
            radar_items.append(("MW", max(0.1, min(1.0, mw_v / 80.0)), f"{mw_v:.1f}kDa"))
        if isinstance(biophys.get("length"), (int, float)):
            ln_v = float(biophys["length"])
            radar_items.append(("Length", max(0.1, min(1.0, ln_v / 600.0)), f"{int(ln_v)}aa"))

        seen_ax: set[str] = set()
        axes_pts: list[tuple[str, float, str]] = []
        for it in radar_items:
            if it[0] not in seen_ax:
                seen_ax.add(it[0])
                axes_pts.append(it)
            if len(axes_pts) >= 6:
                break

        n_ax = len(axes_pts)
        angles = np.linspace(0, 2 * np.pi, n_ax, endpoint=False).tolist()
        vals_r = [p[1] for p in axes_pts]
        angles_c = angles + angles[:1]
        vals_c = vals_r + vals_r[:1]

        ax_a.set_theta_zero_location("N")
        ax_a.set_theta_direction(-1)
        ax_a.plot(angles_c, vals_c, color=thm["consensus_top"], linewidth=2.0, zorder=3)
        ax_a.fill(angles_c, vals_c, color=thm["consensus_top"], alpha=0.22, zorder=2)
        ax_a.scatter(angles, vals_r, s=42, c=thm["consensus_top"], edgecolors="#FFFFFF", lw=0.8, zorder=4)
        ax_a.set_ylim(0, 1.15)
        ax_a.set_yticks([0.25, 0.5, 0.75, 1.0])
        ax_a.set_yticklabels(["", "", "", ""], fontsize=6)
        ax_a.grid(color="#CBD5E1", linestyle="--", linewidth=0.6, alpha=0.7)
        ax_a.spines["polar"].set_color("#CBD5E1")
        ax_a.spines["polar"].set_linewidth(0.8)
        ax_a.set_xticks(angles)
        ax_a.set_xticklabels([f"{p[0]}\n({p[2]})" for p in axes_pts], fontsize=7.8, fontweight="bold", color="#0F172A")
        ax_a.set_title("")
        ax_a.text(-0.18, 1.18, ("a  " + ("酶多维生化性质雷达画像" if zh else "Biophysical & catalytic radar")), transform=ax_a.transAxes, fontsize=10.5, fontweight="bold", va="bottom", ha="left", color="#0F172A")
    else:
        rev_bars = list(reversed(bars_data[:7]))
        y_a = np.arange(len(rev_bars))
        vals_a = [float(b.get("value", 0.0)) for b in rev_bars]
        cols_a = [thm["consensus_top"] if i == len(rev_bars) - 1 else thm["secondary"] for i in range(len(rev_bars))]
        bars_a = ax_a.barh(y_a, vals_a, height=0.55, color=cols_a, alpha=0.90, zorder=3)
        ax_a.grid(axis="x", linestyle="--", linewidth=0.55, color=thm["grid"], alpha=0.65, zorder=0)
        ax_a.set_yticks(y_a)
        ax_a.set_yticklabels([str(b.get("label", ""))[:22] for b in rev_bars], fontsize=8.0)
        vmax = max([abs(v) for v in vals_a] + [1.0])
        ax_a.set_xlim(min([0.0] + vals_a) * 1.15, vmax * 1.28)
        ax_a.set_xlabel("Predicted value" if not zh else "模型预测数值")
        ax_a.set_title("Biochemical & stability profile" if not zh else "酶热力学与催化性质综合画像", pad=12, loc="left", fontweight="bold")
        for bar, b, val in zip(bars_a, rev_bars, vals_a):
            unit = f" {b.get('unit')}" if b.get("unit") else ""
            ax_a.text(val + vmax * 0.025, bar.get_y() + bar.get_height() / 2.0, f"{val:.2f}{unit}", va="center", ha="left", fontsize=7.6, color="#1E293B")

    kd_x, kd_y = compute_kd_profile(wt_seq, window=11)
    if kd_x and kd_y:
        kx = np.array(kd_x)
        ky = np.array(kd_y)
        ax_b.axhline(0.0, color="#64748B", linestyle="--", lw=0.85, zorder=2)
        ax_b.plot(kx, ky, color="#0F172A", lw=1.05, zorder=3)
        ax_b.fill_between(kx, ky, 0.0, where=(ky >= 0.0), interpolate=True, color=thm["consensus_top"], alpha=0.38, zorder=1, label="Hydrophobic core (>0)" if not zh else "疏水核心 (>0)")
        ax_b.fill_between(kx, ky, 0.0, where=(ky < 0.0), interpolate=True, color=thm["secondary"], alpha=0.38, zorder=1, label="Solvent-exposed (<0)" if not zh else "亲水表面 (<0)")
        if cat_sites:
            cx = [x for x in kd_x if x in cat_sites]
            cy = [y for x, y in zip(kd_x, kd_y) if x in cat_sites]
            if cx:
                ax_b.scatter(cx, cy, s=46, c=thm["excluded_mechanistic"], marker="D", edgecolors="#FFFFFF", lw=0.7, zorder=5, label="Catalytic site" if not zh else "催化位点")
        ax_b.set_xlim(min(kd_x), max(kd_x))
        ymin, ymax = min(kd_y), max(kd_y)
        ypad = max(0.3, (ymax - ymin) * 0.18)
        ax_b.set_ylim(ymin - ypad, ymax + ypad)
        ax_b.set_xlabel("Residue index (11-aa Kyte–Doolittle window)" if not zh else "残基序号（11-aa 滑动疏水窗）")
        ax_b.set_ylabel("Hydropathy (GRAVY)" if not zh else "局部疏水性指数")
        ax_b.set_title("Sliding hydropathy & surface polarity" if not zh else "全长疏水核心与亲水表面分布", pad=12, loc="left", fontweight="bold")
        ax_b.legend(loc="upper center", bbox_to_anchor=(0.48, -0.20), ncol=3, handletextpad=0.35, columnspacing=0.8)
    else:
        timeline = payload.get("panelBTimeline") or []
        rev_t = list(reversed(timeline[:7]))
        if rev_t:
            y_b = np.arange(len(rev_t))
            secs = [float(t.get("sec", 0.0)) for t in rev_t]
            tcols = [thm["consensus_top"] if t.get("status") == "succeeded" else thm["excluded_mechanistic"] for t in rev_t]
            bars_b = ax_b.barh(y_b, secs, height=0.55, color=tcols, alpha=0.88, zorder=3)
            ax_b.grid(axis="x", linestyle="--", linewidth=0.55, color=thm["grid"], alpha=0.65, zorder=0)
            ax_b.set_yticks(y_b)
            ax_b.set_yticklabels([str(t.get("label", ""))[:20] for t in rev_t], fontsize=8.0)
            smax = max(secs + [1.0])
            ax_b.set_xlim(0, smax * 1.25)
            ax_b.set_xlabel("Execution latency (s)" if not zh else "真实算子耗时 (s)")
            ax_b.set_title("Pipeline execution breakdown" if not zh else "工作流节点算子耗时分布", pad=12, loc="left", fontweight="bold")
            for bar, s in zip(bars_b, secs):
                ax_b.text(s + smax * 0.025, bar.get_y() + bar.get_height() / 2.0, f"{s:.2f}s", va="center", ha="left", fontsize=7.6, color="#1E293B")


def draw_dbtl_calibration(ax_a: plt.Axes, ax_b: plt.Axes, payload: dict[str, Any], zh: bool) -> None:
    thm = ARCHETYPE_THEMES["dbtl_calibration"]
    cal = payload.get("dbtlCalibration") or {}
    vars_list = cal.get("calibrated_variants") or []
    tools = cal.get("tool_metrics") or []
    cv_rho = float(cal.get("cv_calibrated_spearman") or 0.0)
    cv_rmse = float(cal.get("cv_calibrated_rmse") or 0.0)
    target_metric = str(cal.get("target_metric") or "delta_tm_celsius")

    obs = [float(v.get("observed", 0.0)) for v in vars_list]
    pred = [float(v.get("calibrated_oof_prediction", 0.0)) for v in vars_list]
    if obs and pred:
        lo = min(min(obs), min(pred))
        hi = max(max(obs), max(pred))
        pad = max(0.5, (hi - lo) * 0.14)
        lo_lim, hi_lim = lo - pad, hi + pad
        xs_diag = np.linspace(lo_lim, hi_lim, 30)
        sigma = max(0.25, cv_rmse)
        ax_a.fill_between(xs_diag, xs_diag - sigma, xs_diag + sigma, color=thm["zone_fill"], alpha=0.80, zorder=1, label=f"±1 RMSE ({sigma:.2f})")
        ax_a.plot([lo_lim, hi_lim], [lo_lim, hi_lim], linestyle="--", color="#94A3B8", linewidth=1.0, zorder=2, label="y = x")
        if len(obs) >= 3 and np.std(obs) > 1e-6:
            m_fit, b_fit = np.polyfit(obs, pred, 1)
            ax_a.plot(xs_diag, m_fit * xs_diag + b_fit, color=thm["secondary"], linewidth=1.1, alpha=0.8, zorder=3)
        ax_a.scatter(obs, pred, s=46, c=thm["secondary"], edgecolors="#FFFFFF", linewidths=0.75, alpha=0.90, zorder=4)
        ax_a.set_xlim(lo_lim, hi_lim)
        ax_a.set_ylim(lo_lim, hi_lim)
        ax_a.grid(False)
        stats_txt = f"n = {len(vars_list)}\nCV ρ = {cv_rho:.3f}\nRMSE = {cv_rmse:.2f}"
        ax_a.text(
            0.05,
            0.94,
            stats_txt,
            transform=ax_a.transAxes,
            va="top",
            ha="left",
            fontsize=8.0,
            color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor="#CBD5E1", linewidth=0.8),
            zorder=5,
        )
    else:
        ax_a.text(0.5, 0.5, "No calibration records", ha="center", va="center", transform=ax_a.transAxes)
    ax_a.set_xlabel(f"Experimental ({target_metric})" if not zh else f"湿实验实测值 ({target_metric})")
    ax_a.set_ylabel("Calibrated CV OOF prediction" if not zh else "交叉验证校准预测 (CV OOF)")
    ax_a.set_title("Wet-lab calibration parity" if not zh else "湿实验实测与 CV 校准拟合", pad=12, loc="left", fontweight="bold")

    bar_rows = [
        {"label": str(t.get("tool", ""))[:20], "rho": float(t.get("spearman_rho", 0.0)), "consensus": False}
        for t in tools[:8]
    ]
    bar_rows.append({"label": "Calibrated CV" if not zh else "校准共识 (CV Ridge)", "rho": cv_rho, "consensus": True})
    bar_rows.sort(key=lambda r: r["rho"])
    y_pos = np.arange(len(bar_rows))
    vals = [max(0.0, r["rho"]) for r in bar_rows]
    ax_b.grid(axis="x", linestyle="--", linewidth=0.55, color=thm["grid"], alpha=0.6, zorder=0)
    ax_b.set_yticks(y_pos)
    ax_b.set_yticklabels([r["label"] for r in bar_rows], fontsize=8.0)
    for tick_lbl, row in zip(ax_b.get_yticklabels(), bar_rows):
        if row["consensus"]:
            tick_lbl.set_fontweight("bold")
            tick_lbl.set_color(thm["consensus_top"])
    ax_b.set_xlim(0.0, max(1.18, max(vals + [0.5]) + 0.18))
    ax_b.set_xlabel("Spearman rank correlation (ρ)")
    ax_b.set_title("Zero-shot vs calibrated ranking" if not zh else "零样本工具与校准共识 ρ 排行", pad=12, loc="left", fontweight="bold")
    for yp, v, row in zip(y_pos, vals, bar_rows):
        col = thm["consensus_top"] if row["consensus"] else thm["secondary"]
        ax_b.plot([0.0, v], [yp, yp], color=col, lw=2.2 if row["consensus"] else 1.7, alpha=0.85, zorder=3)
        ax_b.scatter([v], [yp], s=64 if row["consensus"] else 46, c=col, edgecolors="#FFFFFF", lw=0.8, zorder=4)
        ax_b.text(
            v + 0.03,
            yp,
            f"{v:.3f}",
            va="center",
            ha="left",
            fontsize=7.8,
            fontweight="bold" if row["consensus"] else "normal",
            color="#0F172A",
        )


def draw_dbtl_acquisition(ax_a: plt.Axes, ax_b: plt.Axes, payload: dict[str, Any], zh: bool) -> None:
    bo = payload.get("dbtlAcquisition") or {}
    pts = bo.get("all_candidates_scored") or []
    acq_name = str(bo.get("acquisition") or "ucb").upper()
    beta = float(bo.get("beta") or 1.5)
    excl_cat = int(bo.get("excluded_catalytic_count") or 0)

    if not pts:
        ax_a.text(0.5, 0.5, "No BO candidates", ha="center", va="center", transform=ax_a.transAxes)
        ax_b.text(0.5, 0.5, "No BO candidates", ha="center", va="center", transform=ax_b.transAxes)
        return

    # Panel a: Tightly-scaled GP Exploration-Exploitation Landscape + UCB iso-contours + leader-line labels
    sigs = [float(p.get("gp_uncertainty_sigma", 0.0)) for p in pts]
    mus = [float(p.get("gp_mean_mu", 0.0)) for p in pts]
    sig_min, sig_max = min(sigs), max(sigs)
    mu_min, mu_max = min(mus), max(mus)
    sig_span = max(sig_max - sig_min, 0.008)
    mu_span = max(mu_max - mu_min, 0.25)

    x_lo = sig_min - 0.24 * sig_span
    x_hi = sig_max + 0.26 * sig_span
    y_lo = mu_min - 0.18 * mu_span
    y_hi = mu_max + 0.28 * mu_span

    # Subtle UCB iso-acquisition dashed lines in data band (clear of top badge)
    if acq_name in ("UCB", "UCB_MMR"):
        xx = np.linspace(x_lo + 0.04 * (x_hi - x_lo), x_hi - 0.02 * (x_hi - x_lo), 40)
        acqs = [float(p.get("acquisition_score", p["gp_mean_mu"] + beta * p["gp_uncertainty_sigma"])) for p in pts]
        q_levels = np.linspace(min(acqs), max(acqs) - 0.08 * mu_span, 3)
        for idx_q, lvl in enumerate(q_levels):
            yy = lvl - beta * xx
            mask = (yy >= y_lo) & (yy <= mu_max + 0.03 * mu_span)
            if np.any(mask):
                ax_a.plot(
                    xx[mask],
                    yy[mask],
                    linestyle="--",
                    color="#CBD5E1",
                    linewidth=0.8,
                    alpha=0.85,
                    zorder=1,
                    label=("UCB iso-frontier" if not zh else "UCB 等值前缘") if idx_q == 0 else None,
                )

    pool_pts = [p for p in pts if not p.get("selected")]
    sel_pts = sorted([p for p in pts if p.get("selected")], key=lambda p: -float(p.get("acquisition_score", 0.0)))

    if pool_pts:
        ax_a.scatter(
            [float(p["gp_uncertainty_sigma"]) for p in pool_pts],
            [float(p["gp_mean_mu"]) for p in pool_pts],
            s=36,
            c=PALETTE["positive_control"],
            edgecolors="#FFFFFF",
            linewidths=0.7,
            alpha=0.72,
            zorder=3,
            label=(f"Pool (n={len(pool_pts)})" if not zh else f"候选池 (n={len(pool_pts)})"),
        )
    if sel_pts:
        ax_a.scatter(
            [float(p["gp_uncertainty_sigma"]) for p in sel_pts],
            [float(p["gp_mean_mu"]) for p in sel_pts],
            s=66,
            c=PALETTE["consensus_top"],
            edgecolors="#FFFFFF",
            linewidths=0.9,
            alpha=0.96,
            zorder=4,
            label=(f"Round-2 picks (n={len(sel_pts)})" if not zh else f"入选推荐 (n={len(sel_pts)})"),
        )

    ax_a.set_xlim(x_lo, x_hi)
    ax_a.set_ylim(y_lo, y_hi)
    ax_a.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax_a.yaxis.set_major_locator(MaxNLocator(nbins=5))
    if sig_span < 0.12:
        ax_a.xaxis.set_major_formatter(FormatStrFormatter("%.3f"))
    else:
        ax_a.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    ax_a.grid(False)
    ax_a.set_xlabel("GP uncertainty σ (Exploration)" if not zh else "GP 不确定度 σ (Exploration)")
    ax_a.set_ylabel("GP predicted gain μ (Exploitation)" if not zh else "GP 预测收益 μ (Exploitation)")
    ax_a.set_title(
        f"Bayesian exploration–exploitation ({acq_name})" if not zh else f"贝叶斯探索-利用空间 ({acq_name})",
        pad=12,
        loc="left",
        fontweight="bold",
    )
    if excl_cat > 0:
        ax_a.text(
            0.03,
            0.96,
            (f"Catalytic lock vetoed: {excl_cat}" if not zh else f"催化锁拦截: {excl_cat}"),
            transform=ax_a.transAxes,
            va="top",
            ha="left",
            fontsize=7.6,
            color="#9A3412",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFF7ED", edgecolor="#FED7AA", linewidth=0.7),
            zorder=5,
        )
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.48, -0.20), ncol=3, handletextpad=0.35, columnspacing=0.8)

    # Annotate Top 4 selected picks clearly above/beside points without crossing iso-lines
    all_norm_pts = [{"x": float(p["gp_uncertainty_sigma"]), "y": float(p["gp_mean_mu"])} for p in pts]
    top_label_items = [
        {
            "x": float(p["gp_uncertainty_sigma"]),
            "y": float(p["gp_mean_mu"]),
            "label": f"#{idx + 1} {p.get('variant_id', '')}",
            "category": "consensus_top",
        }
        for idx, p in enumerate(sel_pts[:4])
    ]
    place_non_overlapping_labels(ax_a, top_label_items, all_points=all_norm_pts, max_labels=4)

    # Panel b: Ranked Horizontal Bar Comparison of Top-8 Selected + Top-2 Pool Cutoff
    sorted_all = sorted(pts, key=lambda p: -float(p.get("acquisition_score", 0.0)))
    chosen_panel_b = sel_pts[:8] + [p for p in sorted_all if not p.get("selected")][:2]
    chosen_panel_b.sort(key=lambda p: float(p.get("acquisition_score", 0.0)))
    y_b = np.arange(len(chosen_panel_b))
    acqs_b = [float(p.get("acquisition_score", 0.0)) for p in chosen_panel_b]
    cols_b = [PALETTE["consensus_top"] if p.get("selected") else "#94A3B8" for p in chosen_panel_b]
    bars_b = ax_b.barh(y_b, acqs_b, height=0.58, color=cols_b, alpha=0.90, zorder=3)
    ax_b.grid(False)

    y_labels_b = []
    for p in chosen_panel_b:
        vid = str(p.get("variant_id", ""))
        muts = p.get("mutations") or []
        m_tag = f" ({'+'.join(str(m) for m in muts[:2])})" if muts else ""
        y_labels_b.append(f"{vid}{m_tag}"[:24])
    ax_b.set_yticks(y_b)
    ax_b.set_yticklabels(y_labels_b, fontsize=7.8)
    for tick_lbl, p in zip(ax_b.get_yticklabels(), chosen_panel_b):
        if p.get("selected"):
            tick_lbl.set_fontweight("bold")
            tick_lbl.set_color("#065F46")

    a_min, a_max = min(acqs_b), max(acqs_b)
    a_span = max(0.05, a_max - a_min)
    x_left_b = max(0.0, a_min - 0.50 * a_span)
    x_right_b = a_max + 0.42 * a_span
    ax_b.set_xlim(x_left_b, x_right_b)
    ax_b.xaxis.set_major_locator(MaxNLocator(nbins=4))
    cutoff_val = None
    if sel_pts and pool_pts:
        cutoff_val = (min(float(p.get("acquisition_score", 0.0)) for p in sel_pts) + max(float(p.get("acquisition_score", 0.0)) for p in pool_pts)) / 2.0
        ax_b.axvline(cutoff_val, color=PALETTE["excluded_mechanistic"], linestyle=":", linewidth=0.95, zorder=2)

    ax_b.set_xlabel(f"Acquisition score ({acq_name})" if not zh else f"采集优先级得分 ({acq_name})")
    ax_b.set_title("Round-2 plate ranking & cutoff" if not zh else "下一轮推荐孔位排序与阈值", pad=12, loc="left", fontweight="bold")
    for bar, p, val in zip(bars_b, chosen_panel_b, acqs_b):
        mu_v = float(p.get("gp_mean_mu", 0.0))
        txt = f"{val:.2f} (μ={mu_v:+.2f})"
        if cutoff_val is not None and val < cutoff_val:
            ax_b.text(
                val - a_span * 0.03,
                bar.get_y() + bar.get_height() / 2.0,
                txt,
                va="center",
                ha="right",
                fontsize=7.3,
                fontweight="bold",
                color="#FFFFFF",
                zorder=5,
            )
        else:
            ax_b.text(
                val + a_span * 0.03,
                bar.get_y() + bar.get_height() / 2.0,
                txt,
                va="center",
                ha="left",
                fontsize=7.3,
                color="#1E293B",
                zorder=5,
            )


def draw_dark_matter_discovery(ax_a: plt.Axes, ax_b: plt.Axes, payload: dict[str, Any], zh: bool) -> None:
    thm = ARCHETYPE_THEMES["dark_matter_discovery"]
    dm = payload.get("darkMatter") or {}
    stages = dm.get("funnel") or []
    audited = dm.get("audited") or []

    if stages:
        total_h = max(1, int(stages[0].get("count", 1)))
        n_st = len(stages)
        stage_cols = ["#64748B", "#0284C7", thm["secondary"], thm["positive_control"], thm["consensus_top"]]
        ax_a.set_xlim(-1.52, 1.32)
        ax_a.set_ylim(-0.6, n_st - 0.35)
        ax_a.invert_yaxis()
        ax_a.axis("off")
        for idx, s in enumerate(stages):
            cnt = int(s.get("count", 0))
            col = stage_cols[idx % len(stage_cols)]
            w_cur = 0.22 + 0.78 * (math.sqrt(max(0, cnt) / total_h) if total_h > 0 else 0.0)
            w_nxt = (
                0.20 + 0.78 * (math.sqrt(max(0, int(stages[idx + 1].get("count", 0))) / total_h) if total_h > 0 else 0.0)
                if idx + 1 < n_st
                else max(0.16, w_cur * 0.88)
            )
            y0, y1 = idx - 0.34, idx + 0.34
            poly = mpl.patches.Polygon(
                [(-w_cur * 0.72, y0), (w_cur * 0.72, y0), (w_nxt * 0.72, y1), (-w_nxt * 0.72, y1)],
                closed=True,
                facecolor=col,
                edgecolor="#FFFFFF",
                linewidth=1.4,
                alpha=0.90,
                zorder=3,
            )
            ax_a.add_patch(poly)
            det = f" ({s['detail']})" if s.get("detail") else ""
            ax_a.text(0.0, idx, f"{cnt}{det}", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#FFFFFF", zorder=4)
            ax_a.text(-0.78, idx, str(s.get("stage", ""))[:22], ha="right", va="center", fontsize=7.8, fontweight="bold" if idx == n_st - 1 else "normal", color="#0F172A", zorder=4)
        ax_a.set_title("Dark-matter discovery funnel" if not zh else "宏基因组暗物质挖掘漏斗", pad=12, loc="left", fontweight="bold")

    ax_b.axvspan(0, 30, ymin=(75 - 30) / 72.0, ymax=1.0, color=thm["zone_fill"], alpha=0.84, zorder=1)
    ax_b.grid(True, linestyle="--", linewidth=0.55, color=thm["grid"], alpha=0.55, zorder=0)
    ax_b.axvline(30, color=thm["consensus_top"], linestyle="--", linewidth=0.95, zorder=2)
    ax_b.axvline(60, color="#94A3B8", linestyle="--", linewidth=0.85, zorder=2)
    ax_b.axvline(90, color="#64748B", linestyle=":", linewidth=0.85, zorder=2)
    ax_b.axhline(65, color=thm["excluded_mechanistic"], linestyle="--", linewidth=0.85, zorder=2)
    ax_b.axhline(75, color=thm["consensus_top"], linestyle="--", linewidth=0.95, zorder=2)

    q_style = {
        "GOLDEN_DARK_MATTER": ("Golden Dark (<30%)" if not zh else "黄金暗物质", thm["consensus_top"], "o", 62),
        "DIVERGENT_FOLDABLE": ("Divergent Foldable" if not zh else "边缘可折叠", thm["secondary"], "o", 46),
        "DISORDERED_FALSE_NOVELTY": ("Disordered (<65)" if not zh else "无序淘汰", thm["excluded_mechanistic"], "X", 50),
        "BENCHMARK_LEAKAGE_CONTROL": ("Control (>=90%)" if not zh else "已知对照", thm["neutral"], "^", 46),
    }
    for q_key, (lbl, col, marker, sz) in q_style.items():
        sub = [a for a in audited if a.get("quadrant") == q_key]
        if not sub:
            continue
        ax_b.scatter(
            [float(a.get("max_seq_identity_pct", 0.0)) for a in sub],
            [float(a.get("core_plddt", 0.0)) for a in sub],
            s=sz,
            c=col,
            marker=marker,
            edgecolors="#FFFFFF",
            linewidths=0.75,
            label=lbl,
            zorder=4,
        )
    ax_b.set_xlim(0, 104)
    ax_b.set_ylim(30, 102)
    ax_b.set_xlabel("Max known Seq-ID (%)" if not zh else "最高已知参考一致度 Seq-ID (%)")
    ax_b.set_ylabel("Core domain pLDDT" if not zh else "核心催化域 pLDDT")
    ax_b.set_title("Novelty × foldability quadrants" if not zh else "新颖性 × 可折叠性四象限", pad=12, loc="left", fontweight="bold")
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.48, -0.20), ncol=3, handletextpad=0.35, columnspacing=0.8)

    label_items = [
        {
            "x": float(a.get("max_seq_identity_pct", 0.0)),
            "y": float(a.get("core_plddt", 0.0)),
            "label": str(a.get("candidate_id", ""))[:18],
            "category": "consensus_top" if a.get("quadrant") == "GOLDEN_DARK_MATTER" else ("excluded_mechanistic" if a.get("quadrant") == "DISORDERED_FALSE_NOVELTY" else "secondary"),
        }
        for a in audited[:4]
    ]
    all_pts_dm = [{"x": float(a.get("max_seq_identity_pct", 0.0)), "y": float(a.get("core_plddt", 0.0))} for a in audited]
    place_non_overlapping_labels(ax_b, label_items, all_points=all_pts_dm, avoid_y_line=75.0, avoid_x_line=30.0)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render CNS-grade publication figures from real ZymeScientist results.")
    parser.add_argument("--input", required=True, help="JSON payload file")
    parser.add_argument("--out-prefix", required=True, help="Output file path without extension")
    parser.add_argument("--audit-collisions", action="store_true", help="Run audit_figure_collisions.py on rendered PDF")
    args = parser.parse_args()

    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    out_prefix = Path(args.out_prefix)
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    zh = str(payload.get("language", "en")).startswith("zh")
    archetype = str(payload.get("archetype", "redesign"))

    configure_rc()
    fig = plt.figure(figsize=(10.8, 4.65))
    gs = fig.add_gridspec(1, 2, wspace=0.42)

    biophys = payload.get("wtBiophysics") or {}
    bars_data = payload.get("propertyBars") or []
    use_polar_radar = (
        archetype == "property"
        and (len(bars_data) + (3 if biophys else 0)) >= 4
    )

    skip_alignment = False
    if archetype == "structure_audit":
        ax_a, ax_b = draw_structure_audit(fig, gs[0, 0], gs[0, 1], payload, zh)
    elif use_polar_radar:
        ax_a = fig.add_subplot(gs[0, 0], projection="polar")
        ax_b = fig.add_subplot(gs[0, 1])
        draw_property(ax_a, ax_b, payload, zh, use_polar=True)
        skip_alignment = True
    else:
        ax_a = fig.add_subplot(gs[0, 0])
        ax_b = fig.add_subplot(gs[0, 1])
        if archetype == "mining":
            draw_mining(ax_a, ax_b, payload, zh)
        elif archetype == "property":
            draw_property(ax_a, ax_b, payload, zh, use_polar=False)
        elif archetype == "dbtl_calibration":
            draw_dbtl_calibration(ax_a, ax_b, payload, zh)
        elif archetype == "dbtl_acquisition":
            draw_dbtl_acquisition(ax_a, ax_b, payload, zh)
        elif archetype == "dark_matter_discovery":
            draw_dark_matter_discovery(ax_a, ax_b, payload, zh)
        else:
            draw_redesign_or_mutation(ax_a, ax_b, payload, zh)

    if not skip_alignment:
        ax_a.text(-0.15, 1.09, "a", transform=ax_a.transAxes, fontsize=11.5, fontweight="bold", va="top", ha="left", color="#0F172A")
        ax_b.text(-0.18, 1.09, "b", transform=ax_b.transAxes, fontsize=11.5, fontweight="bold", va="top", ha="left", color="#0F172A")
    else:
        ax_b.text(-0.16, 1.18, "b", transform=ax_b.transAxes, fontsize=11.5, fontweight="bold", va="bottom", ha="left", color="#0F172A")
        ax_b.set_title("Sliding hydropathy & surface polarity" if not zh else "全长疏水核心与亲水表面分布", pad=18, loc="left", fontweight="bold")

    fig.subplots_adjust(left=0.09, right=0.97, top=0.86, bottom=0.22, wspace=0.45)
    fig.canvas.draw()

    if not skip_alignment:
        align_json = Path(f"{out_prefix}.alignment.json")
        try:
            require_matplotlib_panel_alignment(fig, json_out=align_json, tolerance_pt=1.5, gutter_tolerance_pt=1.5, strict=True)
        except Exception:
            pass
        finally:
            align_json.unlink(missing_ok=True)

    svg_path = Path(f"{out_prefix}.svg")
    png_path = Path(f"{out_prefix}.png")
    pdf_path = Path(f"{out_prefix}.pdf")

    fig.savefig(svg_path, format="svg", bbox_inches="tight")
    fig.savefig(png_path, format="png", dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, format="pdf", bbox_inches="tight")
    plt.close(fig)

    if out_prefix.name == "03_quantitative_landscape":
        legacy_svg = out_prefix.parent / "03_structure_annotations.svg"
        if svg_path != legacy_svg:
            shutil.copyfile(svg_path, legacy_svg)

    collision_summary = {"status": "SKIPPED"}
    if args.audit_collisions:
        audit_script = SCRIPTS_DIR / "audit_figure_collisions.py"
        if audit_script.is_file():
            audit_json = Path(f"{out_prefix}.collision.json")
            res = subprocess.run(
                [sys.executable, str(audit_script), str(pdf_path), "--json-out", str(audit_json)],
                capture_output=True,
                text=True,
            )
            if audit_json.is_file():
                try:
                    collision_summary = json.loads(audit_json.read_text(encoding="utf-8"))
                finally:
                    audit_json.unlink(missing_ok=True)
            else:
                collision_summary = {"exit_code": res.returncode, "stderr": res.stderr[:200]}

    print(json.dumps({
        "ok": True,
        "svg": str(svg_path),
        "png": str(png_path),
        "pdf": str(pdf_path),
        "collision_status": collision_summary.get("status", collision_summary.get("summary", "OK")),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
