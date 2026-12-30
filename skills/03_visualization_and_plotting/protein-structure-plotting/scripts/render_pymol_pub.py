#!/usr/bin/env python3
"""
Headless PyMOL publication renderer (`PATH=/usr/bin:/bin pymol -cq`).

Supports:
  - Single structure (`--pdb structure.pdb`)
  - Parallel multi-candidate comparison strip (`--pdbs p1.pdb,p2.pdb,p3.pdb --titles "A|B|C" --subtitles "s1|s2|s3"`)
  - Label-free clean 3D rendering by default (pass `--show-labels` only if explicitly needed)
"""

import argparse
import os
import shutil
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont
from pymol import cmd


def parse_res_list(raw: str) -> list[int]:
    out: list[int] = []
    for part in (raw or "").replace(";", ",").split(","):
        digits = "".join(ch for ch in part.strip() if ch.isdigit())
        if digits:
            out.append(int(digits))
    return sorted(set(out))


def split_meta_list(raw: str) -> list[str]:
    if not raw:
        return []
    sep = "|" if "|" in raw else ","
    return [p.strip() for p in raw.split(sep)]


def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for fp in candidates:
        if os.path.isfile(fp):
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def pick_key_atom(obj_name: str, chain: str, resi: int) -> str | None:
    candidates = [
        f"{obj_name} and chain {chain} and resi {resi} and name OG+OG1+SG+NE2+ND1+OD1+OD2+OE1+OE2+NZ",
        f"{obj_name} and chain {chain} and resi {resi} and name CA",
    ]
    for sel in candidates:
        if cmd.count_atoms(sel) > 0:
            model = cmd.get_model(sel)
            if model.atom:
                return f"{obj_name} and chain {chain} and resi {resi} and name {model.atom[0].name}"
    return None


def configure_studio_scene() -> None:
    cmd.bg_color("white")
    cmd.set("ray_opaque_background", 1)
    cmd.set("antialias", 2)
    cmd.set("ray_shadow", 0)
    cmd.set("ambient", 0.36)
    cmd.set("direct", 0.64)
    cmd.set("specular", 0.16)
    cmd.set("shininess", 16)
    cmd.set("depth_cue", 0)
    cmd.set("cartoon_fancy_helices", 1)
    cmd.set("cartoon_smooth_loops", 1)
    cmd.set("cartoon_sampling", 14)
    cmd.set("stick_radius", 0.22)
    cmd.set("sphere_scale", 0.56)
    cmd.set("dash_width", 2.6)
    cmd.set("dash_gap", 0.22)
    cmd.set("label_size", 14)
    cmd.set("label_font_id", 7)
    cmd.set("label_color", "grey15")
    cmd.set("label_outline_color", "white")
    cmd.set("label_bg_color", "white")
    cmd.set("label_bg_transparency", 0.15)
    cmd.set("label_position", [0.0, 0.0, 1.6])

    cmd.set_color("cns_backbone", [0.80, 0.85, 0.89])
    cmd.set_color("cns_crimson", [0.78, 0.16, 0.16])
    cmd.set_color("cns_emerald", [0.11, 0.47, 0.22])
    cmd.set_color("cns_pocket", [0.86, 0.94, 0.90])


def style_object(
    obj_name: str,
    pref_chain: str,
    cat_res: list[int],
    mut_res: list[int],
    show_labels: bool,
    idx: int = 0,
) -> tuple[str, str]:
    cmd.remove(f"{obj_name} and (solvent or inorganic)")
    chains = cmd.get_chains(obj_name)
    chain = pref_chain if pref_chain in chains else (chains[0] if chains else "A")
    sel_chain = f"target_{idx}"
    cmd.select(sel_chain, f"{obj_name} and chain {chain}")

    cmd.hide("everything", obj_name)
    cmd.show("cartoon", sel_chain)
    cmd.color("cns_backbone", sel_chain)
    cmd.set("cartoon_transparency", 0.10, sel_chain)

    aa1 = {
        "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C",
        "GLN": "Q", "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I",
        "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P",
        "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V",
    }

    if cat_res:
        cat_sel = f"{sel_chain} and resi {'+'.join(map(str, cat_res))}"
        if cmd.count_atoms(cat_sel) > 0:
            cmd.show("sticks", f"({cat_sel}) and not name C+O+N")
            cmd.color("cns_crimson", cat_sel)
            cmd.util.cnc(cat_sel)
            cmd.color("cns_crimson", f"({cat_sel}) and elem C")

            if show_labels:
                for r_num in cat_res:
                    at_sel = f"{sel_chain} and resi {r_num} and name CA"
                    m = cmd.get_model(at_sel)
                    if m.atom:
                        rname = aa1.get(m.atom[0].resn.upper(), m.atom[0].resn)
                        cmd.label(at_sel, f"'{rname}{r_num}'")

            pocket_obj = f"pocket_surf_{idx}"
            cmd.select(f"pocket_shell_{idx}", f"byres ({sel_chain} within 5.0 of ({cat_sel}))")
            cmd.create(pocket_obj, f"pocket_shell_{idx}")
            cmd.hide("everything", pocket_obj)
            cmd.show("surface", pocket_obj)
            cmd.color("cns_pocket", pocket_obj)
            cmd.set("transparency", 0.82, pocket_obj)

            key_atoms = [a for a in (pick_key_atom(obj_name, chain, r) for r in cat_res) if a]
            for i in range(len(key_atoms) - 1):
                dist_name = f"cat_dist_{idx}_{i + 1}"
                cmd.distance(dist_name, key_atoms[i], key_atoms[i + 1])
                cmd.color("orange", dist_name)
                cmd.hide("labels", dist_name)

    if mut_res:
        mut_sel = f"{sel_chain} and resi {'+'.join(map(str, mut_res))}"
        if cmd.count_atoms(mut_sel) > 0:
            cmd.show("spheres", f"({mut_sel}) and name CA")
            cmd.show("sticks", f"({mut_sel}) and not name C+O+N")
            cmd.color("cns_emerald", mut_sel)

    return chain, sel_chain


def orient_camera(sel_chain: str, cat_res: list[int]) -> None:
    if cat_res and cmd.count_atoms(f"{sel_chain} and resi {'+'.join(map(str, cat_res))}") > 0:
        cmd.orient(f"{sel_chain} and resi {'+'.join(map(str, cat_res))}")
        cmd.turn("x", 18)
        cmd.turn("y", -24)
        cmd.zoom(sel_chain, 1.0)
    else:
        cmd.orient(sel_chain)
        cmd.zoom(sel_chain, 1.2)


def compose_parallel_grid(
    tile_paths: list[str],
    titles: list[str],
    subtitles: list[str],
    out_path: str,
) -> None:
    imgs = [Image.open(p).convert("RGB") for p in tile_paths]
    n = len(imgs)
    tile_w, tile_h = imgs[0].size
    header_h = 128
    footer_h = 74
    pad_x = 28
    total_w = n * tile_w + (n + 1) * pad_x
    total_h = header_h + tile_h + footer_h

    canvas = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    font_panel = load_font(34, bold=True)
    font_title = load_font(30, bold=True)
    font_sub = load_font(23, bold=False)
    font_leg = load_font(23, bold=False)

    for i, img in enumerate(imgs):
        x0 = pad_x + i * (tile_w + pad_x)
        canvas.paste(img, (x0, header_h))

        # Subtle crisp card border around 3D structure viewport
        draw.rectangle([x0, header_h, x0 + tile_w - 1, header_h + tile_h - 1], outline=(226, 232, 240), width=2)

        panel_letter = chr(ord("a") + i)
        title = titles[i] if i < len(titles) else f"Candidate {i + 1}"
        sub = subtitles[i] if i < len(subtitles) else ""

        draw.text((x0 + 6, 26), panel_letter, fill=(15, 23, 42), font=font_panel)
        draw.text((x0 + 42, 28), title[:34], fill=(15, 23, 42), font=font_title)
        if sub:
            sub_col = (27, 120, 55) if ("+" in sub or "Top" in sub or "Consensus" in sub) else (71, 85, 105)
            draw.text((x0 + 42, 72), sub[:46], fill=sub_col, font=font_sub)

    # Bottom unified legend strip with measured text widths so items never overlap
    leg_y = header_h + tile_h + 22
    legend_items = [
        ((199, 41, 41), "Catalytic triad (sticks)"),
        ((28, 120, 56), "Engineered sites (spheres)"),
        ((217, 119, 6), "Catalytic geometry (dashed)"),
        ((167, 215, 192), "Active-site pocket (5 A surface)"),
    ]
    widths = [28 + int(draw.textlength(lbl, font=font_leg)) + 44 for _, lbl in legend_items]
    total_leg_w = sum(widths) - 44
    cur_x = max(pad_x, (total_w - total_leg_w) // 2)
    for (rgb, lbl), item_w in zip(legend_items, widths):
        draw.ellipse([cur_x, leg_y + 4, cur_x + 18, leg_y + 22], fill=rgb)
        draw.text((cur_x + 28, leg_y), lbl, fill=(51, 65, 85), font=font_leg)
        cur_x += item_w

    canvas.save(out_path, dpi=(300, 300))


def main() -> None:
    argv = sys.argv[1:]
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]

    parser = argparse.ArgumentParser(description="Render clean CNS-style 3D enzyme structure(s) via PyMOL")
    parser.add_argument("--pdb", help="Single PDB file path")
    parser.add_argument("--pdbs", help="Comma-separated PDB paths for parallel side-by-side comparison")
    parser.add_argument("--titles", default="", help="Pipe- or comma-separated panel titles for --pdbs")
    parser.add_argument("--subtitles", default="", help="Pipe- or comma-separated metric subtitles for --pdbs")
    parser.add_argument("--out", required=True)
    parser.add_argument("--chain", default="A")
    parser.add_argument("--catalytic", default="")
    parser.add_argument("--mutations", default="")
    parser.add_argument("--show-labels", action="store_true", help="Show residue labels (disabled by default for uncluttered figures)")
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=1200)
    args = parser.parse_args(argv)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    cat_res = parse_res_list(args.catalytic)
    mut_res = [r for r in parse_res_list(args.mutations) if r not in cat_res]

    if args.pdbs:
        pdb_list = [p.strip() for p in args.pdbs.split(",") if p.strip()]
        if not pdb_list:
            raise SystemExit("Empty --pdbs list")
        titles = split_meta_list(args.titles)
        subtitles = split_meta_list(args.subtitles)

        cmd.reinitialize()
        configure_studio_scene()

        ref_chain_sel = ""
        tile_w = 1080
        tile_h = 920
        tmp_dir = tempfile.mkdtemp(prefix="pymol_parallel_")
        tile_paths: list[str] = []
        try:
            # First pass: load and superpose all onto candidate 0 so viewing angles match 1:1
            sel_chains: list[str] = []
            for idx, pdb_path in enumerate(pdb_list):
                obj = f"enz_{idx}"
                cmd.load(pdb_path, obj)
                _, sc = style_object(obj, args.chain, cat_res, mut_res, args.show_labels, idx=idx)
                sel_chains.append(sc)
                if idx == 0:
                    ref_chain_sel = sc
                else:
                    try:
                        cmd.super(obj, "enz_0")
                    except Exception:
                        cmd.align(obj, "enz_0")

            orient_camera(ref_chain_sel, cat_res)
            view_tuple = cmd.get_view()

            # Second pass: render each panel individually at locked identical camera view
            for idx in range(len(pdb_list)):
                cmd.disable("all")
                cmd.enable(f"enz_{idx}")
                if cmd.count_atoms(f"pocket_surf_{idx}") > 0:
                    cmd.enable(f"pocket_surf_{idx}")
                for i in range(max(0, len(cat_res) - 1)):
                    dn = f"cat_dist_{idx}_{i + 1}"
                    try:
                        cmd.enable(dn)
                    except Exception:
                        pass
                cmd.set_view(view_tuple)
                tile_out = os.path.join(tmp_dir, f"tile_{idx}.png")
                cmd.ray(tile_w, tile_h)
                cmd.png(tile_out, width=tile_w, height=tile_h, dpi=300, ray=0)
                tile_paths.append(tile_out)

            compose_parallel_grid(tile_paths, titles, subtitles, args.out)
            print(f"OK PyMOL parallel ({len(pdb_list)} structures) -> {args.out}")
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)
        return

    if not args.pdb:
        raise SystemExit("Provide --pdb <file> or --pdbs <f1,f2,...>")

    cmd.reinitialize()
    configure_studio_scene()
    cmd.load(args.pdb, "enzyme")
    _, sel_chain = style_object("enzyme", args.chain, cat_res, mut_res, args.show_labels, idx=0)
    orient_camera(sel_chain, cat_res)
    cmd.ray(args.width, args.height)
    cmd.png(args.out, width=args.width, height=args.height, dpi=300, ray=0)
    print(f"OK PyMOL render -> {args.out}")


main()
