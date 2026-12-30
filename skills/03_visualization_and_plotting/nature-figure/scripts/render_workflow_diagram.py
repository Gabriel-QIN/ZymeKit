#!/usr/bin/env python3
"""Render a CNS publication-grade Methods Workflow DAG architecture diagram.

Reads a JSON description of workflow nodes (with dependsOn, toolKey, role, status,
elapsedSec, paramsSummary) and renders a clean wave-layered horizontal DAG flowchart:
  - White background (#FFFFFF), editable SVG/PDF fonts
  - Color-coded left accent strips (Succeeded #009E73, Substituted #D97706,
    Blocked/Failed #D55E00, Pending #484878)
  - Non-overlapping curved/orthogonal edges connecting parent right-center -> child left-center
  - Outputs `.svg`, `300 DPI .png`, and `.pdf`
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches


STATUS_STYLE = {
    "succeeded": ("#009E73", "#ECFDF5", "Succeeded"),
    "skipped": ("#D97706", "#FFFBEB", "Substituted / Skipped"),
    "blocked_backend_unavailable": ("#D55E00", "#FFF7ED", "Blocked / Offline"),
    "failed": ("#C62828", "#FEF2F2", "Failed"),
    "pending": ("#484878", "#F8FAFC", "Pending"),
}


def configure_rc() -> None:
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Noto Sans CJK SC", "Arial", "Liberation Sans", "DejaVu Sans", "sans-serif"],
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": 8.8,
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
    })


def compute_waves(nodes: list[dict[str, Any]]) -> dict[str, int]:
    id_set = {str(n["id"]) for n in nodes}
    deps_map = {
        str(n["id"]): [str(d) for d in (n.get("dependsOn") or []) if str(d) in id_set]
        for n in nodes
    }
    waves: dict[str, int] = {}

    def get_wave(nid: str, visiting: set[str]) -> int:
        if nid in waves:
            return waves[nid]
        if nid in visiting:
            return 0
        visiting.add(nid)
        ds = deps_map.get(nid, [])
        w = 0 if not ds else 1 + max(get_wave(d, visiting) for d in ds)
        visiting.remove(nid)
        waves[nid] = w
        return w

    for n in nodes:
        get_wave(str(n["id"]), set())
    return waves


def render_diagram(payload: dict[str, Any], out_prefix: Path) -> None:
    configure_rc()
    nodes = payload.get("nodes") or []
    zh = str(payload.get("language") or "en").startswith("zh")
    title = str(payload.get("title") or ("Computational Workflow Architecture" if not zh else "计算工作流拓扑与算子调度图"))

    if not nodes:
        fig, ax = plt.subplots(figsize=(8.0, 2.8))
        ax.text(0.5, 0.5, "No workflow nodes", ha="center", va="center")
        ax.axis("off")
        out_prefix.parent.mkdir(parents=True, exist_ok=True)
        for ext in ("svg", "png", "pdf"):
            fig.savefig(f"{out_prefix}.{ext}", dpi=300 if ext == "png" else None)
        plt.close(fig)
        return

    wave_map = compute_waves(nodes)
    by_wave: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for n in nodes:
        by_wave[wave_map[str(n["id"])]].append(n)

    n_waves = max(by_wave.keys()) + 1
    max_rows = max(len(v) for v in by_wave.values())

    box_w = 2.88
    gap_x = 0.78
    box_h = 1.08
    gap_y = 0.42

    fig_w = max(8.5, n_waves * box_w + max(0, n_waves - 1) * gap_x + 1.1)
    fig_h = max(3.4, max_rows * box_h + max(0, max_rows - 1) * gap_y + 1.65)

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.axis("off")

    total_w = n_waves * box_w + max(0, n_waves - 1) * gap_x
    total_h = max_rows * box_h + max(0, max_rows - 1) * gap_y

    # Assign center coords (x, y) for each node
    coords: dict[str, tuple[float, float]] = {}
    for w_idx in range(n_waves):
        col_nodes = by_wave[w_idx]
        col_h = len(col_nodes) * box_h + max(0, len(col_nodes) - 1) * gap_y
        y_top = (total_h + col_h) / 2.0 - box_h / 2.0
        cx = w_idx * (box_w + gap_x) + box_w / 2.0
        # Wave column header
        ax.text(
            cx,
            total_h + 0.34,
            f"Wave {w_idx + 1}",
            ha="center",
            va="bottom",
            fontsize=8.2,
            fontweight="bold",
            color="#64748B",
        )
        for r_idx, n in enumerate(col_nodes):
            cy = y_top - r_idx * (box_h + gap_y)
            coords[str(n["id"])] = (cx, cy)

    # Draw dependency edges behind boxes
    for n in nodes:
        cid = str(n["id"])
        tx, ty = coords[cid]
        for pid in n.get("dependsOn") or []:
            pid_s = str(pid)
            if pid_s not in coords:
                continue
            sx, sy = coords[pid_s]
            x_start = sx + box_w / 2.0 + 0.03
            x_end = tx - box_w / 2.0 - 0.04
            rad = 0.0 if abs(sy - ty) < 0.05 else (0.14 if ty < sy else -0.14)
            arrow = mpatches.FancyArrowPatch(
                (x_start, sy),
                (x_end, ty),
                connectionstyle=f"arc3,rad={rad}",
                arrowstyle="-|>,head_length=5,head_width=3.2",
                color="#94A3B8",
                linewidth=1.15,
                zorder=1,
            )
            ax.add_patch(arrow)

    # Draw node boxes + clean non-overlapping text
    seen_statuses: list[str] = []
    for n in nodes:
        nid = str(n["id"])
        cx, cy = coords[nid]
        x0 = cx - box_w / 2.0
        y0 = cy - box_h / 2.0

        status = str(n.get("status") or "pending")
        if status not in STATUS_STYLE:
            status = "pending"
        if status not in seen_statuses:
            seen_statuses.append(status)
        accent, fill_bg, _ = STATUS_STYLE[status]

        card = mpatches.FancyBboxPatch(
            (x0, y0),
            box_w,
            box_h,
            boxstyle="round,pad=0.04,rounding_size=0.10",
            facecolor=fill_bg,
            edgecolor="#CBD5E1",
            linewidth=0.95,
            zorder=2,
        )
        ax.add_patch(card)

        strip = mpatches.FancyBboxPatch(
            (x0 - 0.01, y0 + 0.06),
            0.09,
            box_h - 0.12,
            boxstyle="round,pad=0.0,rounding_size=0.04",
            facecolor=accent,
            edgecolor="none",
            zorder=3,
        )
        ax.add_patch(strip)

        step_title = str(n.get("title") or n.get("toolKey") or nid)
        if len(step_title) > 28:
            step_title = step_title[:26] + "…"
        tool_key = str(n.get("toolKey") or "")
        sub_from = n.get("substitutedFrom")
        engine_line = f"{tool_key} (sub {sub_from})" if sub_from else tool_key
        if len(engine_line) > 30:
            engine_line = engine_line[:28] + "…"

        elapsed = n.get("elapsedSec")
        params_sum = str(n.get("paramsSummary") or "").strip()
        meta_parts: list[str] = []
        if isinstance(elapsed, (int, float)):
            meta_parts.append(f"{elapsed:.1f}s")
        if params_sum:
            meta_parts.append(params_sum[:18])
        meta_line = " · ".join(meta_parts) if meta_parts else status

        ax.text(x0 + 0.17, cy + 0.27, step_title, ha="left", va="center", fontsize=8.3, fontweight="bold", color="#0F172A", zorder=4)
        ax.text(x0 + 0.17, cy + 0.00, engine_line, ha="left", va="center", fontsize=7.6, fontfamily="monospace", color=accent, fontweight="bold", zorder=4)
        ax.text(x0 + 0.17, cy - 0.27, meta_line, ha="left", va="center", fontsize=7.3, color="#475569", zorder=4)

    ax.set_xlim(-0.35, total_w + 0.35)
    ax.set_ylim(-0.72, total_h + 0.85)
    ax.text(-0.20, total_h + 0.65, title, ha="left", va="bottom", fontsize=10.5, fontweight="bold", color="#0F172A")

    # Legend strip at bottom
    handles = []
    for st in seen_statuses:
        acc, _, lbl_en = STATUS_STYLE[st]
        lbl_zh = {
            "succeeded": "已完成 (Succeeded)",
            "skipped": "替代 / 跳过",
            "blocked_backend_unavailable": "离线阻塞 (Blocked)",
            "failed": "失败",
            "pending": "待运行",
        }.get(st, lbl_en)
        handles.append(mpatches.Patch(facecolor=acc, label=lbl_zh if zh else lbl_en))
    if handles:
        ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, -0.02), ncol=min(4, len(handles)), frameon=False, fontsize=8.0)

    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.94, bottom=0.08)
    fig.savefig(f"{out_prefix}.svg", format="svg", bbox_inches="tight")
    fig.savefig(f"{out_prefix}.png", format="png", dpi=300, bbox_inches="tight")
    fig.savefig(f"{out_prefix}.pdf", format="pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render CNS Methods Workflow DAG Diagram")
    parser.add_argument("--input", required=True)
    parser.add_argument("--out-prefix", required=True)
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    render_diagram(payload, Path(args.out_prefix))
    print(json.dumps({"ok": True, "svg": f"{args.out_prefix}.svg", "png": f"{args.out_prefix}.png", "pdf": f"{args.out_prefix}.pdf"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
