# Python Matplotlib & Seaborn CNS Plotting Recipes

## 1. Global Publication Setup (`rcParams`)

```python
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

PALETTE = {
    "consensus": "#009E73",
    "pool": "#3775BA",
    "secondary": "#0072B2",
    "wt": "#484878",
    "veto": "#D55E00",
    "neutral": "#64748B",
    "grid": "#E2E8F0",
}

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Noto Sans CJK SC", "Arial", "Liberation Sans", "DejaVu Sans"],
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
})
```

## 2. Pareto / Volcano / Bayesian Exploration-Exploitation Scatter + Iso-Contours

```python
from matplotlib.ticker import FormatStrFormatter, MaxNLocator

def plot_zoomed_acquisition_scatter(ax, sigma, mu, selected_mask, beta=1.5):
    s_min, s_max = float(np.min(sigma)), float(np.max(sigma))
    m_min, m_max = float(np.min(mu)), float(np.max(mu))
    s_span = max(s_max - s_min, 0.008)
    m_span = max(m_max - m_min, 0.25)
    x_lo, x_hi = s_min - 0.24 * s_span, s_max + 0.26 * s_span
    y_lo, y_hi = m_min - 0.18 * m_span, m_max + 0.28 * m_span

    xx = np.linspace(x_lo, x_hi, 40)
    acq = mu + beta * sigma
    for idx, lvl in enumerate(np.linspace(np.min(acq), np.max(acq), 4)):
        ax.plot(xx, lvl - beta * xx, "--", color="#CBD5E1", lw=0.8, zorder=1,
                label="UCB iso-frontier" if idx == 0 else None)

    ax.scatter(sigma[~selected_mask], mu[~selected_mask], s=36, c="#3775BA",
               edgecolors="#FFFFFF", lw=0.7, alpha=0.72, zorder=3, label="Pool")
    ax.scatter(sigma[selected_mask], mu[selected_mask], s=66, c="#009E73",
               edgecolors="#FFFFFF", lw=0.9, alpha=0.95, zorder=4, label="Selected")
    ax.set_xlim(x_lo, x_hi)
    ax.set_ylim(y_lo, y_hi)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.xaxis.set_major_formatter(FormatStrFormatter("%.3f" if s_span < 0.12 else "%.2f"))
    ax.grid(True, linestyle="--", lw=0.55, color="#E2E8F0", alpha=0.6, zorder=0)
```

## 3. Parity Calibration Scatter (`y = x`) with Corner Metrics Box

```python
def plot_calibration_parity(ax, y_obs, y_pred, rho, rmse):
    lo = min(float(np.min(y_obs)), float(np.min(y_pred)))
    hi = max(float(np.max(y_obs)), float(np.max(y_pred)))
    pad = max(0.5, (hi - lo) * 0.14)
    ax.plot([lo - pad, hi + pad], [lo - pad, hi + pad], "--", color="#94A3B8", lw=1.0, zorder=2)
    ax.scatter(y_obs, y_pred, s=44, c="#0072B2", edgecolors="#FFFFFF", lw=0.75, alpha=0.88, zorder=4)
    ax.set_xlim(lo - pad, hi + pad)
    ax.set_ylim(lo - pad, hi + pad)
    ax.text(0.05, 0.94, f"n = {len(y_obs)}\nCV rho = {rho:.3f}\nRMSE = {rmse:.2f}",
            transform=ax.transAxes, va="top", ha="left", fontsize=8.2,
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor="#CBD5E1"))
```

## 4. Raincloud / Violin + Box + Jittered Replicate Plot

```python
def plot_distribution_comparison(ax, groups, labels, colors):
    parts = ax.violinplot(groups, showmeans=False, showmedians=False, showextrema=False, widths=0.62)
    for body, col in zip(parts["bodies"], colors):
        body.set_facecolor(col)
        body.set_alpha(0.28)
        body.set_edgecolor(col)
        body.set_linewidth(1.0)
    bp = ax.boxplot(groups, widths=0.20, patch_artist=True, showfliers=False,
                    medianprops=dict(color="#0F172A", lw=1.4),
                    boxprops=dict(facecolor="#FFFFFF", edgecolor="#334155", lw=0.9),
                    whiskerprops=dict(color="#334155", lw=0.9),
                    capprops=dict(color="#334155", lw=0.9))
    rng = np.random.default_rng(42)
    for i, (vals, col) in enumerate(zip(groups, colors), start=1):
        jitter = rng.normal(0.0, 0.045, size=len(vals))
        ax.scatter(np.full(len(vals), i) + jitter, vals, s=22, c=col, edgecolors="#FFFFFF", lw=0.5, alpha=0.85, zorder=4)
    ax.set_xticks(range(1, len(labels) + 1))
    ax.set_xticklabels(labels)
```

## 5. Clustered Matrix / Heatmap + `subplot_mosaic` Multi-Panel Assembly

```python
fig, axd = plt.subplot_mosaic(
    [["a", "b"], ["c", "c"]],
    figsize=(10.6, 7.2),
    gridspec_kw={"height_ratios": [1.0, 0.95], "wspace": 0.34, "hspace": 0.38},
)
for tag, ax in axd.items():
    ax.text(-0.14, 1.08, tag, transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")
```
