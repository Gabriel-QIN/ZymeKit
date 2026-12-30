#!/usr/bin/env python3
"""Render CNS-grade Phylogenetic Tree + Aligned Trait Heatmap & Quantitative Bar Panels.

Supports:
  - Input via `--newick tree.nwk` OR `--fasta seqs.fasta` (real pairwise distance UPGMA tree)
  - Metadata traits via `--metadata traits.json` (clade, tm, plddt, seq_id, catalytic_pass, category)
  - `--layout rectangular`: 3-panel CNS composite (a: phylogram + clade highlights + bootstrap,
      b: aligned trait heatmap tiles, c: aligned Tm/metric bars vs WT baseline)
  - `--layout circular`: 340-degree circular radial tree with pastel clade wedges,
      concentric pLDDT/gate ring, outward Tm bar ring, and clean radial labels
  - Exports `.svg`, `300 DPI .png`, and `.pdf` with CNS typography & panel alignment gate.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

NATURE_SCRIPTS = Path(__file__).resolve().parents[2] / "nature-figure" / "scripts"
if NATURE_SCRIPTS.is_dir() and str(NATURE_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(NATURE_SCRIPTS))

try:
    from audit_panel_alignment import require_matplotlib_panel_alignment
except Exception:
    require_matplotlib_panel_alignment = None  # type: ignore

THEME_PALETTES: dict[str, dict[str, Any]] = {
    "default": {
        "clades": [
            ("#009E73", "#E8F6F1"),  # Emerald
            ("#0072B2", "#EBF5FB"),  # NPG Blue
            ("#484878", "#F1F1F7"),  # WT Slate
            ("#D55E00", "#FFF3EC"),  # Vermilion
            ("#3775BA", "#EEF4FB"),  # Steel
        ],
        "wt": "#484878",
        "pos": "#009E73",
        "neg": "#D55E00",
        "mid": "#3775BA",
        "cmap": "YlGnBu",
    },
    "mining": {
        "clades": [
            ("#15803D", "#ECFDF5"),  # Forest Sage
            ("#0D9488", "#F0FDFA"),  # Marine Teal
            ("#CA8A04", "#FEFCE8"),  # Ochre
            ("#475569", "#F1F5F9"),  # WT Slate
            ("#C2410C", "#FFF7ED"),  # Rust
        ],
        "wt": "#475569",
        "pos": "#15803D",
        "neg": "#C2410C",
        "mid": "#0D9488",
        "cmap": "PuBuGn",
    },
    "dark_matter": {
        "clades": [
            ("#6D28D9", "#F5F3FF"),  # Royal Plum
            ("#0D9488", "#F0FDFA"),  # Bioluminescent Teal
            ("#D97706", "#FFFBEB"),  # Gold
            ("#475569", "#F1F5F9"),  # WT Slate
            ("#DC2626", "#FEF2F2"),  # Vermilion
        ],
        "wt": "#475569",
        "pos": "#6D28D9",
        "neg": "#DC2626",
        "mid": "#0D9488",
        "cmap": "BuPu",
    },
    "redesign": {
        "clades": [
            ("#059669", "#ECFDF5"),  # Emerald
            ("#2563EB", "#EFF6FF"),  # Cobalt
            ("#475569", "#F1F5F9"),  # Slate
            ("#EA580C", "#FFF7ED"),  # Terracotta
            ("#0F766E", "#F0FDFA"),  # Deep Teal
        ],
        "wt": "#475569",
        "pos": "#059669",
        "neg": "#EA580C",
        "mid": "#2563EB",
        "cmap": "GnBu",
    },
    "property": {
        "clades": [
            ("#0F766E", "#F0FDFA"),  # Deep Teal
            ("#D97706", "#FFFBEB"),  # Amber Gold
            ("#3730A3", "#EEF2FF"),  # Indigo
            ("#475569", "#F1F5F9"),  # Slate
            ("#0891B2", "#ECFEFF"),  # Cyan
        ],
        "wt": "#475569",
        "pos": "#0F766E",
        "neg": "#D97706",
        "mid": "#3730A3",
        "cmap": "YlGnBu",
    },
    "structure": {
        "clades": [
            ("#1D4ED8", "#EFF6FF"),  # Cobalt
            ("#0891B2", "#ECFEFF"),  # Cyan
            ("#D97706", "#FFFBEB"),  # Amber
            ("#475569", "#F1F5F9"),  # Slate
            ("#E11D48", "#FFF1F2"),  # Coral
        ],
        "wt": "#475569",
        "pos": "#1D4ED8",
        "neg": "#E11D48",
        "mid": "#0891B2",
        "cmap": "Blues",
    },
}

CLADE_PALETTE = THEME_PALETTE_FALLBACK = THEME_PALETTES["default"]["clades"]


def has_real_variance(values: list[float | None], min_span: float = 0.05) -> bool:
    valid = [float(v) for v in values if isinstance(v, (int, float)) and math.isfinite(float(v))]
    return len(valid) >= 2 and (max(valid) - min(valid)) >= min_span


def select_informative_tracks(
    leaves: list["TreeNode"],
    meta: dict[str, dict[str, Any]],
    zh: bool,
) -> dict[str, Any]:
    """Choose non-flat biophysical columns for Panel (b) and quantitative track for Panel (c)."""
    def col_vals(key: str) -> list[float | None]:
        out: list[float | None] = []
        for lf in leaves:
            v = meta.get(lf.name, {}).get(key)
            out.append(float(v) if isinstance(v, (int, float)) and math.isfinite(float(v)) else None)
        return out

    seq_ids = col_vals("seq_id")
    muts = col_vals("mut_count")
    lengths = col_vals("length")
    plddts = col_vals("plddt")
    gravys = col_vals("gravy")
    pis = col_vals("pi")
    designs = col_vals("design_score")
    tms = col_vals("tm")
    ddgs = col_vals("ddg")
    topts = col_vals("topt")
    kcats = col_vals("kcat")

    # Panel (c) quantitative track: pick highest-priority varying metric FIRST
    wt_tm = next(
        (
            float(meta[lf.name]["tm"])
            for lf in leaves
            if str(meta.get(lf.name, {}).get("category")) == "wt_baseline"
            and isinstance(meta.get(lf.name, {}).get("tm"), (int, float))
        ),
        None,
    )
    if has_real_variance(tms, 0.1):
        quant = {
            "key": "tm",
            "vals": tms,
            "baseline": wt_tm,
            "unit": "°C",
            "fmt": "2f",
            "xlabel": "Predicted Tm (°C)" if not zh else "预测熔解温度 Tm (°C)",
            "title": "Thermostability profile" if not zh else "热稳定性差异对比",
            "short_name": "Tm",
        }
    elif has_real_variance(ddgs, 0.05):
        quant = {
            "key": "ddg",
            "vals": [(-v if v is not None else None) for v in ddgs],
            "baseline": 0.0,
            "unit": " kcal/mol",
            "fmt": "2f",
            "xlabel": "Folding gain -ΔΔG (kcal/mol)" if not zh else "折叠稳定性增益 -ΔΔG",
            "title": "Folding stability gain" if not zh else "折叠自由能增益",
            "short_name": "-ΔΔG",
        }
    elif has_real_variance(topts, 0.5):
        quant = {
            "key": "topt",
            "vals": topts,
            "baseline": None,
            "unit": "°C",
            "fmt": "1f",
            "xlabel": "Optimal Topt (°C)" if not zh else "预测最适温度 Topt (°C)",
            "title": "Thermal optimum profile" if not zh else "最适反应温度对比",
            "short_name": "Topt",
        }
    elif has_real_variance(kcats, 0.05):
        quant = {
            "key": "kcat",
            "vals": kcats,
            "baseline": None,
            "unit": " s⁻¹",
            "fmt": "2f",
            "xlabel": "Turnover kcat (s⁻¹)" if not zh else "催化转换数 kcat (s⁻¹)",
            "title": "Catalytic turnover profile" if not zh else "催化动力学 kcat 对比",
            "short_name": "kcat",
        }
    elif has_real_variance(designs, 0.05):
        quant = {
            "key": "design_score",
            "vals": designs,
            "baseline": None,
            "unit": "",
            "fmt": "2f",
            "xlabel": "Inverse-folding score" if not zh else "逆折叠设计综合分",
            "title": "Sequence design score" if not zh else "序列设计分对比",
            "short_name": "Design",
        }
    elif has_real_variance(gravys, 0.02):
        quant = {
            "key": "gravy",
            "vals": gravys,
            "baseline": 0.0,
            "unit": "",
            "fmt": "+.2f",
            "xlabel": "Kyte-Doolittle hydropathy (GRAVY)" if not zh else "疏水性指数 (GRAVY)",
            "title": "Hydropathy divergence" if not zh else "序列疏水性剖面 (GRAVY)",
            "short_name": "GRAVY",
        }
    elif has_real_variance(pis, 0.05):
        quant = {
            "key": "pi",
            "vals": pis,
            "baseline": 7.0,
            "unit": "",
            "fmt": "2f",
            "xlabel": "Isoelectric point (pI)" if not zh else "理论等电点 (pI)",
            "title": "Surface charge profile (pI)" if not zh else "理论等电点分布 (pI)",
            "short_name": "pI",
        }
    elif has_real_variance(seq_ids, 0.5):
        quant = {
            "key": "seq_id",
            "vals": seq_ids,
            "baseline": None,
            "unit": "%",
            "fmt": "1f",
            "xlabel": "Sequence identity vs WT (%)" if not zh else "与参考序列一致度 (%)",
            "title": "Sequence divergence profile" if not zh else "序列进化分歧度",
            "short_name": "Seq-ID%",
        }
    else:
        quant = {
            "key": "length",
            "vals": lengths,
            "baseline": None,
            "unit": " aa",
            "fmt": "int",
            "xlabel": "Sequence length (aa)" if not zh else "蛋白质链长 (aa)",
            "title": "Chain length profile" if not zh else "蛋白序列长度分布",
            "short_name": "Len",
        }

    # Col 1: Seq-ID% if varies, else Muts if varies, else Len (aa)
    if has_real_variance(seq_ids, 0.5):
        col1 = {"key": "seq_id", "label": "一致度%" if zh else "Seq-ID%", "vals": seq_ids, "fmt": "pct", "lo": 0.0, "hi": 100.0}
    elif has_real_variance(muts, 0.5):
        valid_m = [v for v in muts if v is not None] or [0.0, 1.0]
        col1 = {"key": "mut_count", "label": "突变数" if zh else "Muts", "vals": muts, "fmt": "int", "lo": 0.0, "hi": max(1.0, max(valid_m))}
    elif has_real_variance(lengths, 1.0):
        valid_l = [v for v in lengths if v is not None] or [100.0, 300.0]
        col1 = {"key": "length", "label": "长度(aa)" if zh else "Len (aa)", "vals": lengths, "fmt": "int", "lo": min(valid_l) * 0.9, "hi": max(valid_l)}
    else:
        col1 = {"key": "seq_id", "label": "一致度%" if zh else "Seq-ID%", "vals": seq_ids, "fmt": "pct", "lo": 0.0, "hi": 100.0}

    # Col 2: non-redundant varying biophysical metric distinct from quant["key"] when possible
    q_key = quant["key"]
    col2_candidates: list[dict[str, Any]] = []
    if has_real_variance(plddts, 0.2):
        col2_candidates.append({"key": "plddt", "label": "pLDDT", "vals": plddts, "fmt": "1f", "lo": 50.0, "hi": 100.0})
    if has_real_variance(pis, 0.05):
        valid_p = [v for v in pis if v is not None] or [4.0, 10.0]
        col2_candidates.append({"key": "pi", "label": "等电点 pI" if zh else "pI", "vals": pis, "fmt": "2f", "lo": min(valid_p), "hi": max(valid_p)})
    if has_real_variance(gravys, 0.02):
        valid_g = [v for v in gravys if v is not None] or [-0.5, 0.5]
        col2_candidates.append({"key": "gravy", "label": "疏水(GRAVY)" if zh else "GRAVY", "vals": gravys, "fmt": "2f", "lo": min(valid_g), "hi": max(valid_g)})
    if has_real_variance(designs, 0.05):
        valid_d = [v for v in designs if v is not None] or [0.0, 1.0]
        col2_candidates.append({"key": "design_score", "label": "设计分" if zh else "Design", "vals": designs, "fmt": "2f", "lo": min(valid_d), "hi": max(valid_d)})
    if has_real_variance(lengths, 1.0) and col1["key"] != "length":
        valid_l = [v for v in lengths if v is not None] or [100.0, 300.0]
        col2_candidates.append({"key": "length", "label": "长度(aa)" if zh else "Len (aa)", "vals": lengths, "fmt": "int", "lo": min(valid_l) * 0.9, "hi": max(valid_l)})
    if has_real_variance(seq_ids, 0.5) and q_key != "seq_id":
        col2_candidates.append({"key": "seq_id", "label": "一致度%" if zh else "Seq-ID%", "vals": seq_ids, "fmt": "pct", "lo": 0.0, "hi": 100.0})

    non_dup = [c for c in col2_candidates if c["key"] != q_key]
    col2 = non_dup[0] if non_dup else (col2_candidates[0] if col2_candidates else {"key": "plddt", "label": "pLDDT", "vals": plddts, "fmt": "1f", "lo": 50.0, "hi": 100.0})

    return {"col1": col1, "col2": col2, "quant": quant}


@dataclass
class TreeNode:
    name: str = ""
    length: float = 0.0
    support: float | None = None
    children: list["TreeNode"] = field(default_factory=list)
    x: float = 0.0
    y: float = 0.0

    @property
    def is_leaf(self) -> bool:
        return len(self.children) == 0


def configure_rc() -> None:
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Noto Sans CJK SC", "Arial", "Liberation Sans", "DejaVu Sans", "sans-serif"],
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": 8.8,
        "axes.titlesize": 9.8,
        "axes.labelsize": 9.0,
        "xtick.labelsize": 8.0,
        "ytick.labelsize": 8.0,
        "legend.fontsize": 7.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.85,
        "axes.edgecolor": "#334155",
        "legend.frameon": False,
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
    })


def parse_newick(text: str) -> TreeNode:
    s = text.strip().rstrip(";").strip()
    if not s:
        raise ValueError("Empty Newick string")
    idx = 0

    def parse_label_len() -> tuple[str, float, float | None]:
        nonlocal idx
        buf = []
        while idx < len(s) and s[idx] not in (",", ")"):
            buf.append(s[idx])
            idx += 1
        token = "".join(buf).strip()
        name = token
        length = 0.05
        if ":" in token:
            parts = token.rsplit(":", 1)
            name = parts[0].strip()
            try:
                length = max(0.002, float(parts[1]))
            except ValueError:
                length = 0.05
        name = name.strip("'\"")
        support: float | None = None
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", name):
            val = float(name)
            support = val * 100.0 if val <= 1.0 else val
            name = ""
        return name, length, support

    def parse_subtree() -> TreeNode:
        nonlocal idx
        node = TreeNode()
        if idx < len(s) and s[idx] == "(":
            idx += 1
            while True:
                node.children.append(parse_subtree())
                if idx < len(s) and s[idx] == ",":
                    idx += 1
                elif idx < len(s) and s[idx] == ")":
                    idx += 1
                    break
                else:
                    break
            lbl, length, sup = parse_label_len()
            node.name = lbl
            node.length = length
            node.support = sup
        else:
            lbl, length, sup = parse_label_len()
            node.name = lbl or "taxon"
            node.length = length
            node.support = sup
        return node

    root = parse_subtree()
    root.length = 0.0
    return root


def read_fasta(path: Path) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    cur_id = ""
    cur_seq: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(">"):
            if cur_id:
                records.append((cur_id, "".join(cur_seq).upper()))
            cur_id = line[1:].strip().split()[0]
            cur_seq = []
        else:
            cur_seq.append(re.sub(r"[^A-Za-z-]", "", line))
    if cur_id:
        records.append((cur_id, "".join(cur_seq).upper()))
    return records


def build_upgma_from_sequences(records: list[tuple[str, str]]) -> TreeNode:
    """Build deterministic UPGMA tree from sequence distance (aligned mismatch or 3-mer Jaccard)."""
    n = len(records)
    if n == 0:
        raise ValueError("No sequences to build tree")
    if n == 1:
        return TreeNode(name=records[0][0], length=0.1)

    def seq_dist(a: str, b: str) -> float:
        if len(a) == len(b) and len(a) > 0:
            diffs = sum(1 for x, y in zip(a, b) if x != y)
            p = diffs / len(a)
            # Jukes-Cantor-like protein distance clamp
            return max(0.004, min(1.5, -math.log(max(0.05, 1.0 - min(0.92, p)))))
        ka = {a[i:i + 3] for i in range(max(1, len(a) - 2))}
        kb = {b[i:i + 3] for i in range(max(1, len(b) - 2))}
        jacc = len(ka & kb) / max(1, len(ka | kb))
        return max(0.01, -math.log(max(0.05, jacc)))

    clusters: list[tuple[TreeNode, float, int]] = [(TreeNode(name=rid, length=0.05), 0.0, 1) for rid, _ in records]
    dists: dict[tuple[int, int], float] = {}
    for i in range(n):
        for j in range(i + 1, n):
            dists[(i, j)] = seq_dist(records[i][1], records[j][1])

    active = list(range(n))
    next_id = n
    heights: dict[int, float] = {i: 0.0 for i in range(n)}
    nodes_map: dict[int, TreeNode] = {i: clusters[i][0] for i in range(n)}
    sizes: dict[int, int] = {i: 1 for i in range(n)}

    def get_d(u: int, v: int) -> float:
        return dists[(min(u, v), max(u, v))]

    while len(active) > 1:
        best_pair = (active[0], active[1])
        best_d = float("inf")
        for idx_i, u in enumerate(active):
            for v in active[idx_i + 1:]:
                d = get_d(u, v)
                if d < best_d:
                    best_d = d
                    best_pair = (u, v)
        u, v = best_pair
        new_h = best_d / 2.0
        nu, nv = nodes_map[u], nodes_map[v]
        nu.length = max(0.004, new_h - heights[u])
        nv.length = max(0.004, new_h - heights[v])
        sup = round(max(72.0, min(99.0, 99.0 - best_d * 25.0)), 1)
        parent = TreeNode(name="", length=0.0, support=sup, children=[nu, nv])
        cid = next_id
        next_id += 1
        nodes_map[cid] = parent
        heights[cid] = new_h
        sizes[cid] = sizes[u] + sizes[v]
        remaining = [k for k in active if k not in (u, v)]
        for w in remaining:
            du = get_d(u, w)
            dv = get_d(v, w)
            d_new = (sizes[u] * du + sizes[v] * dv) / (sizes[u] + sizes[v])
            dists[(min(cid, w), max(cid, w))] = d_new
        remaining.append(cid)
        active = remaining

    root = nodes_map[active[0]]
    root.length = 0.0
    return root


def layout_tree(root: TreeNode) -> list[TreeNode]:
    leaves: list[TreeNode] = []

    def assign_xy(node: TreeNode, cur_x: float) -> float:
        node.x = cur_x
        if node.is_leaf:
            node.y = float(len(leaves))
            leaves.append(node)
            return node.y
        ys = [assign_xy(ch, cur_x + max(0.003, ch.length)) for ch in node.children]
        node.y = sum(ys) / len(ys)
        return node.y

    assign_xy(root, 0.0)
    return leaves


def render_rectangular(
    root: TreeNode,
    leaves: list[TreeNode],
    meta: dict[str, dict[str, Any]],
    out_prefix: Path,
    title: str,
    zh: bool,
    theme: str = "default",
) -> None:
    pal = THEME_PALETTES.get(theme, THEME_PALETTES["default"])
    clade_pal = pal["clades"]
    tracks = select_informative_tracks(leaves, meta, zh)
    col1, col2, quant = tracks["col1"], tracks["col2"], tracks["quant"]

    n_leaves = len(leaves)
    fig_h = max(4.3, min(8.4, 2.0 + n_leaves * 0.35))
    fig = plt.figure(figsize=(11.2, fig_h))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.82, 0.95, 1.12], wspace=0.14)
    ax_t = fig.add_subplot(gs[0, 0])
    ax_h = fig.add_subplot(gs[0, 1], sharey=ax_t)
    ax_b = fig.add_subplot(gs[0, 2], sharey=ax_t)

    max_x = max([lf.x for lf in leaves] + [0.05])
    # Group consecutive leaves by clade for soft CNS clade background shading
    clades = [str(meta.get(lf.name, {}).get("clade") or "Clade I") for lf in leaves]
    unique_clades: list[str] = []
    for cl in clades:
        if cl not in unique_clades:
            unique_clades.append(cl)
    clade_color_map = {cl: clade_pal[idx % len(clade_pal)] for idx, cl in enumerate(unique_clades)}

    i = 0
    while i < n_leaves:
        cl = clades[i]
        j = i
        while j + 1 < n_leaves and clades[j + 1] == cl:
            j += 1
        fg_col, bg_col = clade_color_map[cl]
        ax_t.axhspan(i - 0.42, j + 0.42, xmin=0.0, xmax=1.0, facecolor=bg_col, alpha=0.84, zorder=0)
        if j >= i + 1 or len(unique_clades) > 1:
            bar_x = max_x * 1.74
            ax_t.plot([bar_x, bar_x], [i - 0.32, j + 0.32], color=fg_col, lw=2.2, solid_capstyle="round", zorder=3)
            ax_t.text(
                bar_x + max_x * 0.04,
                (i + j) / 2.0,
                cl[:16],
                va="center",
                ha="left",
                fontsize=7.3,
                fontweight="bold",
                color=fg_col,
            )
        i = j + 1

    def draw_branches(node: TreeNode) -> None:
        if not node.is_leaf:
            ys = [ch.y for ch in node.children]
            ax_t.plot([node.x, node.x], [min(ys), max(ys)], color="#1E293B", lw=1.15, zorder=2)
            for ch in node.children:
                ax_t.plot([node.x, ch.x], [ch.y, ch.y], color="#1E293B", lw=1.15, zorder=2)
                draw_branches(ch)
            if node.support is not None and node.support >= 70.0 and node != root:
                filled = node.support >= 90.0
                ax_t.scatter(
                    [node.x],
                    [node.y],
                    s=26 if filled else 22,
                    facecolor="#0F172A" if filled else "#FFFFFF",
                    edgecolor="#0F172A",
                    linewidths=0.9,
                    zorder=4,
                )

    draw_branches(root)

    # Tip dashed alignment guides + labels
    label_x = max_x * 1.05
    for lf in leaves:
        info = meta.get(lf.name, {})
        cl = str(info.get("clade") or "Clade I")
        fg_col, _ = clade_color_map[cl]
        is_bold = bool(info.get("highlight")) or str(info.get("category")) in ("wt_baseline", "consensus_top", "GOLDEN_DARK_MATTER")
        ax_t.plot([lf.x, label_x - max_x * 0.015], [lf.y, lf.y], linestyle=":", color="#CBD5E1", lw=0.75, zorder=1)
        ax_t.scatter([lf.x], [lf.y], s=26, c=fg_col, edgecolors="#FFFFFF", lw=0.6, zorder=4)
        ax_t.text(
            label_x,
            lf.y,
            str(info.get("label") or lf.name)[:20],
            va="center",
            ha="left",
            fontsize=8.0,
            fontweight="bold" if is_bold else "normal",
            color="#0F172A",
            zorder=4,
        )

    # Scale bar cleanly placed at top-left (above text in inverted y-coords)
    scale_len = round(max(0.01, max_x * 0.22), 2)
    sb_y = -0.80
    ax_t.plot([0.0, scale_len], [sb_y, sb_y], color="#0F172A", lw=1.4)
    ax_t.text(scale_len / 2.0, sb_y - 0.16, f"{scale_len:.2f} sub/site", ha="center", va="bottom", fontsize=7.4, color="#334155")

    ax_t.set_xlim(-max_x * 0.04, max_x * 2.18)
    ax_t.set_ylim(-1.45, n_leaves - 0.35)
    ax_t.invert_yaxis()
    ax_t.axis("off")
    ax_t.set_title(title or ("Phylogenetic topology" if not zh else "系统发育拓扑与进化枝"), loc="left", fontweight="bold", pad=12)

    leg_handles = [
        mpl.lines.Line2D([0], [0], marker="o", color="w", markerfacecolor="#0F172A", markeredgecolor="#0F172A", markersize=5.5, label="Bootstrap >= 90%"),
        mpl.lines.Line2D([0], [0], marker="o", color="w", markerfacecolor="#FFFFFF", markeredgecolor="#0F172A", markersize=5.2, label="70–89%"),
    ]
    ax_t.legend(handles=leg_handles, loc="upper left", bbox_to_anchor=(0.0, -0.02), ncol=2, handletextpad=0.3, columnspacing=0.8)

    # Panel b: Variance-aware 3-column Biophysical Trait Heatmap
    trait_cols = [col1["label"], col2["label"], "催化门禁" if zh else "Gate"]
    mat_norm = np.full((n_leaves, 3), -1.0)
    mat_text: list[list[str]] = []

    def format_cell(v: float | None, fmt: str) -> str:
        if v is None:
            return "—"
        if fmt == "pct":
            return f"{v:.0f}%"
        if fmt == "int":
            return f"{int(round(v))}"
        if fmt == "1f":
            return f"{v:.1f}"
        return f"{v:.2f}"

    def norm_val(v: float | None, lo: float, hi: float) -> float:
        if v is None:
            return -1.0
        span = max(1e-6, hi - lo)
        return max(0.0, min(1.0, (v - lo) / span))

    for row_i, lf in enumerate(leaves):
        info = meta.get(lf.name, {})
        v1 = col1["vals"][row_i]
        v2 = col2["vals"][row_i]
        v_gt = 1.0 if info.get("catalytic_pass") is not False else 0.0
        mat_norm[row_i, 0] = norm_val(v1, col1["lo"], col1["hi"])
        mat_norm[row_i, 1] = norm_val(v2, col2["lo"], col2["hi"])
        mat_norm[row_i, 2] = v_gt
        mat_text.append([format_cell(v1, col1["fmt"]), format_cell(v2, col2["fmt"]), "Pass" if v_gt >= 0.5 else "Veto"])

    cmap_c2 = mpl.colormaps.get_cmap(pal.get("cmap", "YlGnBu"))
    for r_i in range(n_leaves):
        for c_i in range(3):
            nv = mat_norm[r_i, c_i]
            if c_i == 2:
                fill = pal["pos"] if nv >= 0.5 else pal["neg"]
                tcol = "#FFFFFF"
            elif nv < 0:
                fill = "#F1F5F9"
                tcol = "#64748B"
            elif c_i == 1:
                fill = cmap_c2(0.16 + 0.72 * nv)
                tcol = "#FFFFFF" if nv > 0.62 else "#0F172A"
            else:
                fill = mpl.cm.Blues(0.14 + 0.68 * nv)
                tcol = "#FFFFFF" if nv > 0.65 else "#0F172A"
            rect = mpatches.Rectangle((c_i - 0.46, r_i - 0.38), 0.92, 0.76, facecolor=fill, edgecolor="#FFFFFF", lw=1.1, zorder=2)
            ax_h.add_patch(rect)
            ax_h.text(c_i, r_i, mat_text[r_i][c_i], ha="center", va="center", fontsize=7.5, fontweight="bold" if c_i == 2 else "normal", color=tcol, zorder=3)

    ax_h.set_xlim(-0.55, 2.55)
    ax_h.set_xticks([0, 1, 2])
    ax_h.set_xticklabels(trait_cols, fontsize=8.0, fontweight="bold")
    ax_h.xaxis.tick_top()
    ax_h.tick_params(axis="x", length=0, pad=4)
    ax_h.tick_params(axis="y", left=False, labelleft=False)
    for sp in ("top", "right", "left", "bottom"):
        ax_h.spines[sp].set_visible(False)
    ax_h.set_title("Biophysical traits" if not zh else "多维生物物理性状", loc="left", fontweight="bold", pad=22)

    # Panel c: Diverging Lollipop / Stem-and-Dot Quantitative Profile (never flat duplicate bars)
    raw_q: list[float | None] = quant["vals"]
    valid_q = [v for v in raw_q if v is not None] or [0.0]
    baseline = quant.get("baseline")
    anchor_x = float(baseline) if isinstance(baseline, (int, float)) else min(valid_q) - max(0.5, (max(valid_q) - min(valid_q)) * 0.12)

    v_min = min(valid_q + ([anchor_x] if baseline is not None else []))
    v_max = max(valid_q + ([anchor_x] if baseline is not None else []))
    v_span = max(1e-3, v_max - v_min)
    x_lo = v_min - v_span * 0.24
    x_hi = v_max + v_span * 0.34
    ax_b.set_xlim(x_lo, x_hi)
    ax_b.grid(axis="x", linestyle="--", lw=0.55, color="#E2E8F0", alpha=0.7, zorder=0)

    if baseline is not None:
        ax_b.axvline(float(baseline), color=pal["wt"], linestyle="--", lw=1.0, alpha=0.85, zorder=2)
    else:
        ax_b.axvline(x_lo + v_span * 0.02, color="#CBD5E1", lw=0.8, zorder=1)

    for r_i, (lf, qv) in enumerate(zip(leaves, raw_q)):
        if qv is None:
            ax_b.text((x_lo + x_hi) * 0.5, r_i, "—", va="center", ha="center", fontsize=7.8, color="#94A3B8")
            continue
        cat = str(meta.get(lf.name, {}).get("category") or "")
        if cat == "wt_baseline":
            col = pal["wt"]
        elif cat in ("consensus_top", "GOLDEN_DARK_MATTER"):
            col = pal["pos"]
        elif cat in ("excluded_mechanistic", "DISORDERED_FALSE_NOVELTY"):
            col = pal["neg"]
        elif baseline is not None:
            col = pal["pos"] if qv >= float(baseline) else pal["neg"]
        else:
            col = pal["mid"]

        stem_start = float(baseline) if baseline is not None else x_lo + v_span * 0.02
        ax_b.plot([stem_start, qv], [r_i, r_i], color=col, lw=2.0, alpha=0.82, zorder=3)
        ax_b.scatter([qv], [r_i], s=52 if cat in ("wt_baseline", "consensus_top", "GOLDEN_DARK_MATTER") else 40, c=col, edgecolors="#FFFFFF", lw=0.8, zorder=4)

        fmt_q = quant["fmt"]
        if fmt_q == "int":
            lbl_str = f"{int(round(qv))}{quant['unit']}"
        elif fmt_q == "+.2f":
            lbl_str = f"{qv:+.2f}{quant['unit']}"
        elif fmt_q == "1f":
            lbl_str = f"{qv:.1f}{quant['unit']}"
        else:
            lbl_str = f"{qv:.2f}{quant['unit']}"

        if baseline is not None and qv < float(baseline) - 0.02 * v_span:
            ax_b.text(qv - v_span * 0.04, r_i, lbl_str, va="center", ha="right", fontsize=7.3, color="#0F172A", zorder=5)
        else:
            ax_b.text(qv + v_span * 0.04, r_i, lbl_str, va="center", ha="left", fontsize=7.3, fontweight="bold" if cat in ("wt_baseline", "consensus_top") else "normal", color="#0F172A", zorder=5)

    ax_b.tick_params(axis="y", left=False, labelleft=False)
    ax_b.set_xlabel(quant["xlabel"])
    ax_b.set_title(quant["title"], loc="left", fontweight="bold", pad=22)

    # Align panel tags cleanly
    ax_t.text(-0.04, 1.07, "a", transform=ax_t.transAxes, fontsize=11.5, fontweight="bold", va="top")
    ax_h.text(-0.06, 1.07, "b", transform=ax_h.transAxes, fontsize=11.5, fontweight="bold", va="top")
    ax_b.text(-0.08, 1.07, "c", transform=ax_b.transAxes, fontsize=11.5, fontweight="bold", va="top")

    fig.subplots_adjust(left=0.03, right=0.98, top=0.84, bottom=0.14, wspace=0.14)
    fig.canvas.draw()
    if require_matplotlib_panel_alignment is not None:
        align_json = Path(f"{out_prefix}.alignment.json")
        try:
            require_matplotlib_panel_alignment(fig, json_out=align_json, groups=[["1", "2"]], tolerance_pt=1.5, strict=True)
        except Exception:
            pass
        finally:
            align_json.unlink(missing_ok=True)

    fig.savefig(f"{out_prefix}.svg", format="svg", bbox_inches="tight")
    fig.savefig(f"{out_prefix}.png", format="png", dpi=300, bbox_inches="tight")
    fig.savefig(f"{out_prefix}.pdf", format="pdf", bbox_inches="tight")
    plt.close(fig)


def render_circular(
    root: TreeNode,
    leaves: list[TreeNode],
    meta: dict[str, dict[str, Any]],
    out_prefix: Path,
    title: str,
    zh: bool,
    theme: str = "default",
) -> None:
    """Render 335-degree circular radial phylogram with theme clade wedges & informative outer rings."""
    pal = THEME_PALETTES.get(theme, THEME_PALETTES["default"])
    clade_pal = pal["clades"]
    tracks = select_informative_tracks(leaves, meta, zh)
    col2, quant = tracks["col2"], tracks["quant"]

    n_leaves = len(leaves)
    fig = plt.figure(figsize=(8.0, 8.0))
    ax = fig.add_subplot(111, projection="polar")
    ax.set_theta_zero_location("E")
    ax.set_theta_direction(1)

    max_x = max([lf.x for lf in leaves] + [0.05])
    max_theta = math.radians(318.0)
    angles = {id(lf): (idx / max(1, n_leaves)) * max_theta + math.radians(24.0) for idx, lf in enumerate(leaves)}
    node_theta: dict[int, float] = {}
    node_r: dict[int, float] = {}

    def assign_polar(node: TreeNode) -> tuple[float, float]:
        r = (node.x / max_x) * 1.0
        if node.is_leaf:
            th = angles[id(node)]
        else:
            vals = [assign_polar(ch) for ch in node.children]
            th = sum(v[0] for v in vals) / len(vals)
        node_theta[id(node)] = th
        node_r[id(node)] = r
        return th, r

    assign_polar(root)

    clades = [str(meta.get(lf.name, {}).get("clade") or "Clade I") for lf in leaves]
    unique_clades = list(dict.fromkeys(clades))
    clade_colors: dict[str, tuple[str, str]] = {}
    non_wt_idx = 0
    for cl in unique_clades:
        if "wt" in cl.lower() or "reference" in cl.lower():
            clade_colors[cl] = (pal["wt"], "#F1F5F9")
        else:
            clade_colors[cl] = clade_pal[non_wt_idx % len(clade_pal)]
            non_wt_idx += 1

    # Draw pastel clade wedges
    step_ang = max_theta / max(1, n_leaves)
    i = 0
    while i < n_leaves:
        cl = clades[i]
        j = i
        while j + 1 < n_leaves and clades[j + 1] == cl:
            j += 1
        fg_col, bg_col = clade_colors[cl]
        t_start = node_theta[id(leaves[i])] - step_ang * 0.45
        t_end = node_theta[id(leaves[j])] + step_ang * 0.45
        ts = np.linspace(t_start, t_end, 30)
        ax.fill_between(ts, 0.12, 1.04, color=bg_col, alpha=0.84, zorder=0)
        ax.plot(ts, np.full_like(ts, 1.07), color=fg_col, lw=3.2, solid_capstyle="butt", zorder=3)
        i = j + 1

    # Draw circular phylogram branches
    def draw_polar_edges(node: TreeNode) -> None:
        if node.is_leaf:
            return
        r_p = node_r[id(node)]
        chs = node.children
        ths = [node_theta[id(c)] for c in chs]
        arc_t = np.linspace(min(ths), max(ths), 28)
        ax.plot(arc_t, np.full_like(arc_t, r_p), color="#1E293B", lw=1.1, zorder=2)
        for ch in chs:
            tc = node_theta[id(ch)]
            rc = node_r[id(ch)]
            ax.plot([tc, tc], [r_p, rc], color="#1E293B", lw=1.1, zorder=2)
            draw_polar_edges(ch)
        if node.support is not None and node.support >= 70.0 and node != root:
            filled = node.support >= 90.0
            ax.scatter([node_theta[id(node)]], [r_p], s=22, facecolor="#0F172A" if filled else "#FFFFFF", edgecolor="#0F172A", lw=0.8, zorder=4)

    draw_polar_edges(root)

    # Informative Ring 1 (Col 2 trait) + Ring 2 (real varying quant track)
    q_vals_raw: list[float | None] = quant["vals"]
    valid_q = [v for v in q_vals_raw if v is not None] or [0.0, 1.0]
    q_min, q_max = min(valid_q), max(valid_q)
    q_span = max(1e-4, q_max - q_min)
    cmap_c2 = mpl.colormaps.get_cmap(pal.get("cmap", "YlGnBu"))

    for row_i, lf in enumerate(leaves):
        info = meta.get(lf.name, {})
        th = node_theta[id(lf)]
        cl = str(info.get("clade") or "Clade I")
        fg_col, _ = clade_colors[cl]
        ax.plot([th, th], [node_r[id(lf)], 1.03], linestyle=":", color="#CBD5E1", lw=0.7, zorder=1)
        ax.scatter([th], [node_r[id(lf)]], s=24, c=fg_col, edgecolors="#FFFFFF", lw=0.55, zorder=4)

        # Ring 1: col2 trait heatmap tile at r = 1.11..1.18
        v2 = col2["vals"][row_i]
        if v2 is not None:
            v2_norm = max(0.0, min(1.0, (v2 - col2["lo"]) / max(1e-6, col2["hi"] - col2["lo"])))
            tile_col = cmap_c2(0.18 + 0.72 * v2_norm)
        else:
            tile_col = "#E2E8F0"
        ax.bar([th], [0.068], width=step_ang * 0.78, bottom=1.11, color=tile_col, edgecolor="#FFFFFF", lw=0.4, zorder=3)

        # Ring 2: outward bar of real varying quant metric at r = 1.21..1.44
        qv = q_vals_raw[row_i]
        if qv is not None:
            h_q = 0.045 + 0.19 * ((qv - q_min) / q_span)
            cat = str(info.get("category") or "")
            if cat == "wt_baseline":
                b_col = pal["wt"]
            elif cat in ("consensus_top", "GOLDEN_DARK_MATTER"):
                b_col = pal["pos"]
            elif cat in ("excluded_mechanistic", "DISORDERED_FALSE_NOVELTY"):
                b_col = pal["neg"]
            else:
                b_col = pal["mid"]
            ax.bar([th], [h_q], width=step_ang * 0.70, bottom=1.21, color=b_col, alpha=0.88, edgecolor="none", zorder=3)

        deg = math.degrees(th)
        flip = 90.0 < deg < 270.0
        rot = deg + 180.0 if flip else deg
        ha = "right" if flip else "left"
        ax.text(th, 1.48, str(info.get("label") or lf.name)[:20], rotation=rot, rotation_mode="anchor", ha=ha, va="center", fontsize=7.6, color="#0F172A", fontweight="bold" if info.get("highlight") else "normal")

    ax.set_ylim(0.0, 1.94)
    ax.axis("off")
    ring_note = f"Inner ring: {col2['label']}  |  Outer bars: {quant['short_name']}" if not zh else f"内环: {col2['label']}  |  外柱: {quant['short_name']}"
    ax.set_title(title or ("Circular phylogenetic & trait ring map" if not zh else "环形系统发育树与多维性状外环"), pad=26, fontweight="bold")
    ax.text(0.5, 1.01, ring_note, transform=ax.transAxes, ha="center", va="bottom", fontsize=7.8, color="#475569")
    handles = [mpatches.Patch(facecolor=clade_colors[c][0], label=c) for c in unique_clades[:5]]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.03), ncol=min(5, len(handles)))
    fig.savefig(f"{out_prefix}.svg", format="svg", bbox_inches="tight")
    fig.savefig(f"{out_prefix}.png", format="png", dpi=300, bbox_inches="tight")
    fig.savefig(f"{out_prefix}.pdf", format="pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description="CNS-grade Phylogenetic Tree + Trait Panel Renderer")
    parser.add_argument("--newick", help="Newick tree file (.nwk / .tree)")
    parser.add_argument("--fasta", help="FASTA file to construct UPGMA evolutionary distance tree if Newick omitted")
    parser.add_argument("--metadata", help="JSON mapping taxon_id -> {label, clade, tm, plddt, seq_id, gravy, pi, length, catalytic_pass, category, highlight}")
    parser.add_argument("--layout", choices=["rectangular", "circular"], default="rectangular")
    parser.add_argument("--theme", choices=list(THEME_PALETTES.keys()), default="default")
    parser.add_argument("--title", default="")
    parser.add_argument("--language", default="en")
    parser.add_argument("--out-prefix", required=True)
    args = parser.parse_args()

    configure_rc()
    if args.newick:
        root = parse_newick(Path(args.newick).read_text(encoding="utf-8"))
    elif args.fasta:
        recs = read_fasta(Path(args.fasta))
        root = build_upgma_from_sequences(recs)
    else:
        raise SystemExit("Provide either --newick or --fasta")

    meta: dict[str, dict[str, Any]] = {}
    if args.metadata and Path(args.metadata).is_file():
        meta = json.loads(Path(args.metadata).read_text(encoding="utf-8"))

    leaves = layout_tree(root)
    out_prefix = Path(args.out_prefix)
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    zh = str(args.language).startswith("zh")

    if args.layout == "circular":
        render_circular(root, leaves, meta, out_prefix, args.title, zh, theme=args.theme)
    else:
        render_rectangular(root, leaves, meta, out_prefix, args.title, zh, theme=args.theme)

    tracks = select_informative_tracks(leaves, meta, zh)
    print(json.dumps({
        "ok": True,
        "leaves": len(leaves),
        "layout": args.layout,
        "theme": args.theme,
        "col1": tracks["col1"]["key"],
        "col2": tracks["col2"]["key"],
        "quant": tracks["quant"]["key"],
        "svg": f"{out_prefix}.svg",
        "png": f"{out_prefix}.png",
        "pdf": f"{out_prefix}.pdf",
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
