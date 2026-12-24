"""Reusable publication-ready PyMOL renderer for enzyme-tools notebooks.

Style guidelines:
- Never add molecular surface (keeps rendering fast and clean).
- Pure white background, soft ambient lighting, restrained contrast, no harsh outlines.
- Low-saturation Morandi / academic palette:
  haze blue, muted coral/dusty rose, sage green, soft lavender, warm beige-gray.
- Cartoon backbone with optional sticks for ligands, metal ions, and key residues,
  plus dashed polar contacts.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Iterable, Sequence

PALETTE = {
    "haze_blue": [0.435, 0.659, 0.863],     # #6FA8DC
    "steel_blue": [0.357, 0.561, 0.725],    # #5B8FB9
    "coral": [0.851, 0.541, 0.424],         # #D98A6C
    "dusty_rose": [0.839, 0.604, 0.604],    # #D69A9A
    "sage_green": [0.486, 0.690, 0.561],    # #7CB08F
    "lavender": [0.722, 0.663, 0.788],      # #B8A9C9
    "warm_gray": [0.840, 0.820, 0.790],     # #D6D1C9
    "teal_soft": [0.460, 0.680, 0.690],     # #75ADB0
    "sand": [0.870, 0.790, 0.650],          # #DEC9A6
}

CHAIN_COLORS = (
    "haze_blue",
    "coral",
    "sage_green",
    "lavender",
    "teal_soft",
    "dusty_rose",
    "sand",
)


def _color_commands() -> list[str]:
    return [f"set_color mor_{name}, [{r:.3f}, {g:.3f}, {b:.3f}]" for name, (r, g, b) in PALETTE.items()]


def render_structure(
    structure_path: str | Path,
    output_png: str | Path,
    *,
    width: int = 1200,
    height: int = 900,
    dpi: int = 300,
    highlight_selection: str | None = None,
    highlight_color: str = "coral",
    show_ligands: bool = True,
    show_metals: bool = True,
    show_contacts: bool = True,
    background_chain_color: str = "warm_gray",
    ray: bool = True,
    pymol_bin: str | None = None,
) -> Path:
    """Render a PDB/mmCIF structure to a publication-ready PNG without surface."""
    src = Path(structure_path).expanduser().resolve()
    out = Path(output_png).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if not src.is_file():
        raise FileNotFoundError(f"Structure file not found: {src}")

    exe = pymol_bin or shutil.which("pymol") or "/usr/bin/pymol"
    if not Path(exe).is_file():
        raise RuntimeError(f"PyMOL executable not found: {exe}")

    lines: list[str] = [
        "reinitialize",
        *_color_commands(),
        f"load {src.as_posix()}, target",
        "bg_color white",
        "set ray_opaque_background, on",
        "set antialias, 2",
        "set orthoscopic, on",
        "set cartoon_fancy_helices, 1",
        "set cartoon_smooth_loops, 1",
        "set cartoon_oval_length, 1.1",
        "set cartoon_oval_width, 0.28",
        "set cartoon_loop_radius, 0.22",
        "set cartoon_transparency, 0.08",
        "set ray_trace_mode, 0",
        "set ambient, 0.45",
        "set direct, 0.55",
        "set specular, 0.12",
        "set shininess, 18",
        "set ray_shadows, 0",
        "set depth_cue, 0",
        "set dash_color, mor_steel_blue",
        "set dash_gap, 0.35",
        "set dash_radius, 0.06",
        "hide everything, all",
        "show cartoon, polymer",
        f"color mor_{background_chain_color}, polymer",
        "python",
        "from pymol import cmd",
        f"chain_colors = {list(CHAIN_COLORS)!r}",
        "chains = cmd.get_chains('polymer')",
        "for idx, ch in enumerate(chains):",
        "    cname = 'mor_' + chain_colors[idx % len(chain_colors)]",
        "    cmd.color(cname, f'polymer and chain {ch}')",
        "python end",
    ]

    if highlight_selection:
        lines.extend([
            f"select hl, ({highlight_selection})",
            "show sticks, hl",
            "set stick_radius, 0.16, hl",
            f"color mor_{highlight_color}, hl and elem C",
            "util.cnc hl",
        ])

    if show_ligands:
        lines.extend([
            "select lig, organic and not solvent",
            "show sticks, lig",
            "set stick_radius, 0.18, lig",
            "color mor_coral, lig and elem C",
            "util.cnc lig",
        ])

    if show_metals:
        lines.extend([
            "select metals, inorganic and not solvent",
            "show spheres, metals",
            "set sphere_scale, 0.35, metals",
            "color mor_sage_green, metals",
        ])

    if show_contacts:
        if show_ligands:
            lines.append("dist polar_lig, lig, polymer and not solvent, mode=2, cutoff=3.5")
            lines.append("hide labels, polar_lig")
        if highlight_selection:
            lines.append("dist polar_hl, hl, polymer and not hl, mode=2, cutoff=3.5")
            lines.append("hide labels, polar_hl")

    lines.extend([
        "orient target",
        "zoom target, 2.0",
        f"png {out.as_posix()}, width={int(width)}, height={int(height)}, dpi={int(dpi)}, ray={1 if ray else 0}",
        "quit",
    ])

    with tempfile.NamedTemporaryFile("w", suffix=".pml", delete=False, encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
        script_path = Path(fh.name)

    try:
        proc = subprocess.run(
            [exe, "-cq", str(script_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0 or not out.is_file():
            detail = (proc.stderr or proc.stdout or "").strip()[-800:]
            raise RuntimeError(f"PyMOL render failed (exit {proc.returncode}): {detail}")
    finally:
        script_path.unlink(missing_ok=True)

    return out


def render_overlay(
    reference_pdb: str | Path,
    predicted_pdb: str | Path,
    output_png: str | Path,
    *,
    width: int = 1200,
    height: int = 900,
    dpi: int = 300,
    reference_color: str = "warm_gray",
    predicted_color: str = "haze_blue",
    ray: bool = True,
    pymol_bin: str | None = None,
) -> Path:
    """Superimpose a predicted structure onto a reference structure without surface."""
    ref = Path(reference_pdb).expanduser().resolve()
    pred = Path(predicted_pdb).expanduser().resolve()
    out = Path(output_png).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if not ref.is_file() or not pred.is_file():
        raise FileNotFoundError(f"Structure file not found: {ref} / {pred}")

    exe = pymol_bin or shutil.which("pymol") or "/usr/bin/pymol"
    lines = [
        "reinitialize",
        *_color_commands(),
        f"load {ref.as_posix()}, reference",
        f"load {pred.as_posix()}, predicted",
        "bg_color white",
        "set ray_opaque_background, on",
        "set antialias, 2",
        "set orthoscopic, on",
        "set cartoon_fancy_helices, 1",
        "set cartoon_smooth_loops, 1",
        "set ambient, 0.45",
        "set direct, 0.55",
        "set specular, 0.12",
        "set ray_shadows, 0",
        "set depth_cue, 0",
        "hide everything, all",
        "show cartoon, polymer",
        f"color mor_{reference_color}, reference and polymer",
        f"color mor_{predicted_color}, predicted and polymer",
        "set cartoon_transparency, 0.35, reference",
        "align predicted, reference",
        "orient predicted or reference",
        "zoom predicted or reference, 2.0",
        f"png {out.as_posix()}, width={int(width)}, height={int(height)}, dpi={int(dpi)}, ray={1 if ray else 0}",
        "quit",
    ]

    with tempfile.NamedTemporaryFile("w", suffix=".pml", delete=False, encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
        script_path = Path(fh.name)

    try:
        proc = subprocess.run([exe, "-cq", str(script_path)], capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not out.is_file():
            detail = (proc.stderr or proc.stdout or "").strip()[-800:]
            raise RuntimeError(f"PyMOL overlay render failed (exit {proc.returncode}): {detail}")
    finally:
        script_path.unlink(missing_ok=True)

    return out


__all__ = ["PALETTE", "CHAIN_COLORS", "render_structure", "render_overlay"]
