#!/usr/bin/env python3
"""
Biotite + Matplotlib 2-panel CNS structure diagnostic figure:
  Panel a: Per-residue confidence (pLDDT 0-100 or B-factor A^2)
  Panel b: C-alpha distance contact map (Angstrom) with catalytic crosshairs
"""

import argparse
import os
import warnings

import biotite.structure as struc
import biotite.structure.io.pdb as pdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.axes_grid1 import make_axes_locatable


def configure_cns_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Liberation Sans", "Arial"],
            "font.size": 8.5,
            "axes.titlesize": 10.0,
            "axes.titleweight": "bold",
            "axes.labelsize": 8.8,
            "xtick.labelsize": 7.8,
            "ytick.labelsize": 7.8,
            "axes.linewidth": 0.75,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
            "savefig.facecolor": "#FFFFFF",
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def parse_res_list(raw: str) -> list[int]:
    out: list[int] = []
    for part in (raw or "").replace(";", ",").split(","):
        digits = "".join(ch for ch in part.strip() if ch.isdigit())
        if digits:
            out.append(int(digits))
    return sorted(set(out))


def load_ca_trace(pdb_path: str, chain_id: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pdb_file = pdb.PDBFile.read(pdb_path)
        arr = pdb_file.get_structure(model=1, extra_fields=["b_factor"])

    arr = arr[struc.filter_amino_acids(arr)]
    chains = sorted(set(arr.chain_id.tolist()))
    use_chain = chain_id if chain_id in chains else (chains[0] if chains else "A")
    ca = arr[(arr.chain_id == use_chain) & (arr.atom_name == "CA")]
    if len(ca) == 0:
        raise ValueError(f"No CA atoms found in {pdb_path} (chain {use_chain})")
    return ca.res_id.astype(int), ca.coord.astype(float), ca.b_factor.astype(float)


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot Biotite C-alpha contact map and pLDDT/B-factor")
    parser.add_argument("--pdb", required=True)
    parser.add_argument("--out-stem", required=True)
    parser.add_argument("--chain", default="A")
    parser.add_argument("--catalytic", default="")
    parser.add_argument("--mutations", default="")
    parser.add_argument("--metric", choices=["auto", "plddt", "bfactor"], default="auto")
    parser.add_argument("--title", default="Structure Confidence and C-alpha Contact Map")
    args = parser.parse_args()

    configure_cns_style()
    res_ids, coords, bvals = load_ca_trace(args.pdb, args.chain)
    cat_res = parse_res_list(args.catalytic)
    mut_res = [r for r in parse_res_list(args.mutations) if r not in cat_res]

    # Detect pLDDT vs crystal B-factor
    metric = args.metric
    if metric == "auto":
        mx = float(np.max(bvals))
        med = float(np.median(bvals))
        if mx <= 1.05:
            bvals = bvals * 100.0
            metric = "plddt"
        elif med >= 58.0 and mx <= 100.5:
            metric = "plddt"
        else:
            metric = "bfactor"
    elif metric == "plddt" and float(np.max(bvals)) <= 1.05:
        bvals = bvals * 100.0

    # Pairwise C-alpha Euclidean distances (Angstrom)
    diff = coords[:, None, :] - coords[None, :, :]
    dist_mat = np.sqrt(np.sum(diff * diff, axis=-1))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.6), dpi=300, gridspec_kw={"width_ratios": [1.15, 1.0], "wspace": 0.28})

    # Panel a: Per-residue confidence / B-factor
    ax1.text(-0.10, 1.07, "a", transform=ax1.transAxes, fontsize=12, fontweight="bold", va="top")
    if metric == "plddt":
        ax1.axhspan(90, 102, color="#EAF4EE", zorder=0)
        ax1.axhspan(70, 90, color="#F3F7FB", zorder=0)
        ax1.axhline(90, color="#1B7837", lw=0.8, ls="--", alpha=0.6)
        ax1.axhline(70, color="#2B5C8F", lw=0.8, ls=":", alpha=0.6)
        ax1.plot(res_ids, bvals, color="#1F4E79", lw=1.35, label=f"Mean pLDDT = {np.mean(bvals):.1f}")
        ax1.set_ylim(max(30, float(np.min(bvals)) - 6), 103)
        ax1.set_ylabel("Per-residue pLDDT")
        ax1.set_title("Local Backbone Confidence (pLDDT)", loc="left", pad=8)
    else:
        ax1.plot(res_ids, bvals, color="#1F4E79", lw=1.35, label=f"Median B = {np.median(bvals):.1f} A^2")
        ax1.set_ylim(0, float(np.max(bvals)) * 1.32)
        ax1.set_ylabel("Crystallographic B-factor (A^2)")
        ax1.set_title("Backbone Mobility (B-factor)", loc="left", pad=8)

    res_to_val = {int(r): float(v) for r, v in zip(res_ids, bvals)}
    cat_pts = [(r, res_to_val[r]) for r in cat_res if r in res_to_val]
    if cat_pts:
        ax1.scatter([p[0] for p in cat_pts], [p[1] for p in cat_pts], s=44, color="#C62828", zorder=5, label="Catalytic site")
        y_lo_1, y_hi_1 = ax1.get_ylim()
        y_span_1 = max(1e-6, y_hi_1 - y_lo_1)
        for idx, (r, v) in enumerate(cat_pts):
            if metric == "plddt":
                lbl_y = 58.0 - 9.0 * (idx % 2)
                ax1.plot([r, r], [lbl_y + 2.8, v - 1.5], color="#C62828", lw=0.75, zorder=3)
            else:
                # B-factor curves have low rigid active sites -> place labels high in open space above curve
                lbl_y = y_lo_1 + y_span_1 * (0.70 + 0.11 * (idx % 3))
                ax1.plot([r, r], [v + y_span_1 * 0.025, lbl_y - y_span_1 * 0.035], color="#C62828", lw=0.75, zorder=3)
            ax1.text(
                r,
                lbl_y,
                f"Cat {r}",
                ha="center",
                va="center",
                fontsize=7.3,
                fontweight="bold",
                color="#991B1B",
                zorder=5,
            )
    mut_pts = [(r, res_to_val[r]) for r in mut_res if r in res_to_val]
    if mut_pts:
        ax1.scatter([p[0] for p in mut_pts], [p[1] for p in mut_pts], s=38, color="#1B7837", marker="^", zorder=5, label="Mutated site")

    ax1.set_xlabel(f"Residue Index (Chain {args.chain})")
    ax1.set_xlim(int(res_ids[0]) - 2, int(res_ids[-1]) + 2)
    ax1.legend(
        loc="lower right" if metric == "plddt" else "upper left",
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#CBD5E1",
        fontsize=7.5,
    )

    # Panel b: Contact map
    ax2.text(-0.14, 1.07, "b", transform=ax2.transAxes, fontsize=12, fontweight="bold", va="top")
    clipped = np.clip(dist_mat, 0.0, 24.0)
    im = ax2.imshow(
        clipped,
        origin="lower",
        cmap="YlGnBu_r",
        extent=[float(res_ids[0]), float(res_ids[-1]), float(res_ids[0]), float(res_ids[-1])],
        vmin=3.5,
        vmax=24.0,
        interpolation="nearest",
    )
    ax2.spines["top"].set_visible(True)
    ax2.spines["right"].set_visible(True)
    for r in cat_res:
        if res_ids[0] <= r <= res_ids[-1]:
            ax2.axhline(r, color="#C62828", lw=0.65, ls="--", alpha=0.55)
            ax2.axvline(r, color="#C62828", lw=0.65, ls="--", alpha=0.55)

    divider = make_axes_locatable(ax2)
    cax = divider.append_axes("right", size="4.5%", pad=0.10)
    cbar = fig.colorbar(im, cax=cax)
    cbar.set_label("C-alpha Distance (A)", fontsize=8.0)
    cbar.ax.tick_params(labelsize=7.3)

    ax2.set_title("C-alpha Contact Map (<= 24 A)", loc="left", pad=8)
    ax2.set_xlabel(f"Residue Index (Chain {args.chain})")
    ax2.set_ylabel(f"Residue Index (Chain {args.chain})")

    fig.suptitle(args.title, x=0.04, y=0.99, ha="left", fontsize=11.0, fontweight="bold")
    fig.subplots_adjust(left=0.07, right=0.93, top=0.84, bottom=0.14)

    out_dir = os.path.dirname(os.path.abspath(args.out_stem))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    for ext in ("svg", "png", "pdf"):
        out_path = f"{args.out_stem}.{ext}"
        save_kw = {"dpi": 300} if ext == "png" else {}
        fig.savefig(out_path, **save_kw)
    plt.close(fig)
    print(f"OK Structure metrics saved -> {args.out_stem}.{{svg,png,pdf}}")


if __name__ == "__main__":
    main()
