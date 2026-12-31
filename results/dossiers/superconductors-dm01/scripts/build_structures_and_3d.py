#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_structures_and_3d.py — Parse les 5 fichiers .cif experimentaux (COD) des 4 familles
de cuprates DM01 (LSCO, YBCO, BSCCO, HBCCO Hg-1201 et Hg-1223), applique les operations
de symetrie cristallographique pour generer la maille conventionnelle complete, exporte
les coordonnees cartesiennes .xyz, calcule les liaisons physiques et distances Cu-O / Cu-Cu,
produit le manifeste JSON + CSV des liaisons, et rend les images 3D PNG directement depuis
les coordonnees.
"""
import csv
import hashlib
import json
import math
import re
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
SDIR = ROOT / "structures_cif_xyz"
FDIR = ROOT / "figures_3d"
FDIR.mkdir(exist_ok=True)

STRUCT_META = [
    ("lsco_La2CuO4_COD1528703", "LSCO (La2CuO4)", "COD 1528703", "Longo & Raccah, J. Solid State Chem. 6, 526 (1973)", 1, 45.20, 62.05),
    ("ybco_YBa2Cu3O7_COD1001452", "YBCO (YBa2Cu3O7)", "COD 1001452", "Capponi et al., Europhys. Lett. 3, 1301 (1987)", 2, 93.90, 93.75),
    ("bscco_Bi2Sr2CaCu2O8_COD1000285", "BSCCO-2212 (Bi2Sr2CaCu2O8)", "COD 1000285", "Zandbergen et al., Mod. Phys. Lett. B 2, 977 (1988)", 2, 107.25, 105.00),
    ("hbcco_HgBa2CuO4_COD1008821", "HBCCO-1201 (HgBa2CuO4+d)", "COD 1008821", "Bertinotti et al., Physica C 268, 257 (1996)", 1, 97.00, 130.00),
    ("hbcco_HgBa2Ca2Cu3O8_COD1008863", "HBCCO-1223 (HgBa2Ca2Cu3O8+d)", "COD 1008863", "Armstrong et al., Phys. Rev. B 52, 15551 (1995)", 3, 132.90, 130.00),
]

ATOM_STYLE = {
    "Cu": ("#D95F02", 145, "Cu (plan CuO2)"),
    "O":  ("#E41A1C", 75,  "O"),
    "La": ("#377EB8", 160, "La"),
    "Y":  ("#4DAF4A", 155, "Y"),
    "Ba": ("#1B9E77", 175, "Ba"),
    "Sr": ("#66A61E", 165, "Sr"),
    "Ca": ("#984EA3", 150, "Ca"),
    "Bi": ("#7570B3", 175, "Bi"),
    "Hg": ("#636363", 170, "Hg"),
}

def strip_unc(val):
    return float(re.sub(r"\(.*?\)", "", val.strip()))

def clean_elem(sym, label):
    s = re.sub(r"[^A-Za-z]", "", sym or label)
    m = re.match(r"([A-Z][a-z]?)", s)
    return m.group(1) if m else s

def parse_cif(path):
    lines = path.read_text(errors="replace").splitlines()
    params = {}
    symops = []
    sites = []

    i = 0
    n = len(lines)
    while i < n:
        L = lines[i].strip()
        if not L or L.startswith("#"):
            i += 1
            continue
        if L.startswith("_cell_length_a"):
            params["a"] = strip_unc(L.split()[1])
        elif L.startswith("_cell_length_b"):
            params["b"] = strip_unc(L.split()[1])
        elif L.startswith("_cell_length_c"):
            params["c"] = strip_unc(L.split()[1])
        elif L.startswith("_cell_angle_alpha"):
            params["alpha"] = strip_unc(L.split()[1])
        elif L.startswith("_cell_angle_beta"):
            params["beta"] = strip_unc(L.split()[1])
        elif L.startswith("_cell_angle_gamma"):
            params["gamma"] = strip_unc(L.split()[1])
        elif L.startswith("_symmetry_space_group_name_H-M") or L.startswith("_space_group_name_H-M_alt"):
            m = re.search(r"'([^']+)'|\x22([^\x22]+)\x22|\s+(\S+)$", L)
            if m:
                params["sg"] = (m.group(1) or m.group(2) or m.group(3)).strip()
        elif L.startswith("_chemical_formula_sum"):
            m = re.search(r"'([^']+)'|\x22([^\x22]+)\x22", L)
            if m:
                params["formula"] = (m.group(1) or m.group(2)).strip()
        elif L == "loop_":
            i += 1
            headers = []
            while i < n and lines[i].strip().startswith("_"):
                headers.append(lines[i].strip().split()[0])
                i += 1
            rows = []
            while i < n:
                rl = lines[i].strip()
                if not rl or rl.startswith("#"):
                    i += 1
                    continue
                if rl == "loop_" or rl.startswith("_") or rl.startswith("data_"):
                    break
                # tokenize respecting single quotes
                toks = re.findall(r"'[^']*'|\x22[^\x22]*\x22|\S+", rl)
                toks = [t.strip("'") .strip('\x22') for t in toks]
                if toks:
                    rows.append(toks)
                i += 1
            if "_symmetry_equiv_pos_as_xyz" in headers or "_space_group_symop_operation_xyz" in headers:
                col = headers.index("_symmetry_equiv_pos_as_xyz") if "_symmetry_equiv_pos_as_xyz" in headers else headers.index("_space_group_symop_operation_xyz")
                for r in rows:
                    if len(r) > col:
                        symops.append(r[col])
            elif "_atom_site_fract_x" in headers:
                ix = headers.index("_atom_site_fract_x")
                iy = headers.index("_atom_site_fract_y")
                iz = headers.index("_atom_site_fract_z")
                il = headers.index("_atom_site_label") if "_atom_site_label" in headers else 0
                it = headers.index("_atom_site_type_symbol") if "_atom_site_type_symbol" in headers else il
                io = headers.index("_atom_site_occupancy") if "_atom_site_occupancy" in headers else None
                for r in rows:
                    if len(r) > max(ix, iy, iz):
                        occ = strip_unc(r[io]) if (io is not None and len(r) > io and r[io] not in (".", "?")) else 1.0
                        sites.append({
                            "label": r[il],
                            "elem": clean_elem(r[it], r[il]),
                            "x": strip_unc(r[ix]),
                            "y": strip_unc(r[iy]),
                            "z": strip_unc(r[iz]),
                            "occ": occ,
                        })
            continue
        i += 1
    if not symops:
        symops = ["x,y,z"]
    return params, symops, sites

def eval_symop(op, x, y, z):
    parts = [p.strip().lower() for p in op.split(",")]
    env = {"x": x, "y": y, "z": z}
    out = []
    for expr in parts:
        # safe eval for linear crystallographic ops like -x+1/2, y-1/4
        val = eval(expr, {"__builtins__": {}}, env)
        val = val % 1.0
        if abs(val - 1.0) < 1e-6 or abs(val) < 1e-6:
            val = 0.0
        out.append(val)
    return out

def expand_cell(params, symops, sites):
    a, b, c = params["a"], params["b"], params["c"]
    atoms = []
    for s in sites:
        for op in symops:
            fx, fy, fz = eval_symop(op, s["x"], s["y"], s["z"])
            # check duplicate using periodic minimum image distance
            dup = False
            for at in atoms:
                dx = abs(fx - at["fx"]); dx = min(dx, 1.0 - dx) * a
                dy = abs(fy - at["fy"]); dy = min(dy, 1.0 - dy) * b
                dz = abs(fz - at["fz"]); dz = min(dz, 1.0 - dz) * c
                if math.sqrt(dx*dx + dy*dy + dz*dz) < 0.12:
                    dup = True
                    break
            if not dup:
                atoms.append({
                    "elem": s["elem"], "label": s["label"], "occ": s["occ"],
                    "fx": fx, "fy": fy, "fz": fz,
                    "x": fx * a, "y": fy * b, "z": fz * c,
                })
    return atoms

def compute_bonds(atoms, a, b, c):
    bonds = []
    n = len(atoms)
    for i in range(n):
        for j in range(i + 1, n):
            ei, ej = atoms[i]["elem"], atoms[j]["elem"]
            # minimum image vector in periodic cell
            dfx = atoms[j]["fx"] - atoms[i]["fx"]; dfx -= round(dfx)
            dfy = atoms[j]["fy"] - atoms[i]["fy"]; dfy -= round(dfy)
            dfz = atoms[j]["fz"] - atoms[i]["fz"]; dfz -= round(dfz)
            dx, dy, dz = dfx * a, dfy * b, dfz * c
            d = math.sqrt(dx*dx + dy*dy + dz*dz)
            pair = "-".join(sorted([ei, ej]))
            # Physical bond cutoffs: Cu-O <= 2.95 A (planar ~1.9 A, apical ~2.3-2.8 A); cation-O <= 3.0 A; Cu-Cu planar <= 4.1 A
            keep = False
            btype = ""
            if pair == "Cu-O" and 1.5 <= d <= 2.95:
                keep = True
                btype = "Cu-O_planar" if d <= 2.10 else "Cu-O_apical"
            elif pair == "Cu-Cu" and 3.0 <= d <= 4.15:
                keep = True
                btype = "Cu-Cu_inplane" if abs(dz) < 0.5 else "Cu-Cu_interlayer"
            elif "O" in (ei, ej) and pair != "O-O" and 1.7 <= d <= 3.00:
                keep = True
                btype = pair
            if keep:
                bonds.append({
                    "i": i, "j": j,
                    "atom_i": f"{ei}{i+1}({atoms[i]['label']})",
                    "atom_j": f"{ej}{j+1}({atoms[j]['label']})",
                    "pair": pair, "type": btype, "dist_A": round(d, 4),
                    "pbc_dx": round(dx, 4), "pbc_dy": round(dy, 4), "pbc_dz": round(dz, 4),
                })
    return bonds

def draw_unit_cell(ax, a, b, c):
    pts = np.array([[0,0,0],[a,0,0],[a,b,0],[0,b,0],[0,0,c],[a,0,c],[a,b,c],[0,b,c]])
    edges = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
    for u, v in edges:
        ax.plot([pts[u,0], pts[v,0]], [pts[u,1], pts[v,1]], [pts[u,2], pts[v,2]],
                color="#444444", lw=0.8, ls="--", alpha=0.65)

def render_3d(stem, title, cod_id, params, atoms, bonds, out_png):
    a, b, c = params["a"], params["b"], params["c"]
    fig = plt.figure(figsize=(6.4, 7.6), dpi=200)
    ax = fig.add_subplot(111, projection="3d")
    draw_unit_cell(ax, a, b, c)

    # Also include boundary periodic images (fx==0 -> fx==1 etc.) for cleaner visual crystal cell
    vis_atoms = list(atoms)
    for at in atoms:
        for dx in ([0, 1] if at["fx"] < 1e-3 else [0]):
            for dy in ([0, 1] if at["fy"] < 1e-3 else [0]):
                for dz in ([0, 1] if at["fz"] < 1e-3 else [0]):
                    if dx == 0 and dy == 0 and dz == 0:
                        continue
                    vis_atoms.append({
                        **at, "x": (at["fx"] + dx) * a, "y": (at["fy"] + dy) * b, "z": (at["fz"] + dz) * c
                    })

    # Draw Cu-O bonds inside [0, a] x [0, b] x [0, c]
    nv = len(vis_atoms)
    for i in range(nv):
        if vis_atoms[i]["elem"] != "Cu":
            continue
        xi, yi, zi = vis_atoms[i]["x"], vis_atoms[i]["y"], vis_atoms[i]["z"]
        for j in range(nv):
            if vis_atoms[j]["elem"] != "O":
                continue
            xj, yj, zj = vis_atoms[j]["x"], vis_atoms[j]["y"], vis_atoms[j]["z"]
            d = math.sqrt((xj-xi)**2 + (yj-yi)**2 + (zj-zi)**2)
            if 1.5 <= d <= 2.10:
                ax.plot([xi, xj], [yi, yj], [zi, zj], color="#B2182B", lw=2.2, alpha=0.92)
            elif 2.10 < d <= 2.85:
                ax.plot([xi, xj], [yi, yj], [zi, zj], color="#888888", lw=1.0, ls=":", alpha=0.7)

    # Scatter atoms by element
    elems_present = sorted(set(at["elem"] for at in vis_atoms))
    for el in elems_present:
        col, sz, lab = ATOM_STYLE.get(el, ("#333333", 100, el))
        xs = [at["x"] for at in vis_atoms if at["elem"] == el]
        ys = [at["y"] for at in vis_atoms if at["elem"] == el]
        zs = [at["z"] for at in vis_atoms if at["elem"] == el]
        ax.scatter(xs, ys, zs, c=col, s=sz, edgecolors="#111111", linewidths=0.5, label=lab, depthshade=True, alpha=0.95)

    ax.set_xlabel(f"a = {a:.3f} A", fontsize=9, labelpad=6)
    ax.set_ylabel(f"b = {b:.3f} A", fontsize=9, labelpad=6)
    ax.set_zlabel(f"c = {c:.3f} A", fontsize=9, labelpad=6)
    ax.set_box_aspect((a, b, c))
    ax.view_init(elev=16, azim=28)
    ax.tick_params(labelsize=7)
    ax.set_title(f"{title}\n{cod_id} | SG: {params.get('sg','?')} | Z_atoms={len(atoms)}", fontsize=11, fontweight="bold", pad=10)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 1.0), fontsize=8, framealpha=0.9, markerscale=0.7)
    fig.tight_layout()
    fig.savefig(out_png, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)

def main():
    manifest = []
    for stem, title, cod_id, ref, n_planes, obs_tcmax, pred_tcmax in STRUCT_META:
        cif_path = SDIR / f"{stem}.cif"
        params, symops, sites = parse_cif(cif_path)
        atoms = expand_cell(params, symops, sites)
        bonds = compute_bonds(atoms, params["a"], params["b"], params["c"])

        # Write XYZ
        xyz_path = SDIR / f"{stem}.xyz"
        xyz_lines = [
            str(len(atoms)),
            f"{title} | {cod_id} | SG={params.get('sg','?')} | a={params['a']} b={params['b']} c={params['c']} A | {ref}"
        ]
        for at in atoms:
            xyz_lines.append(f"{at['elem']:<3s} {at['x']:12.6f} {at['y']:12.6f} {at['z']:12.6f}  # {at['label']} occ={at['occ']:.3f}")
        xyz_path.write_text("\n".join(xyz_lines) + "\n")

        # Write bond CSV
        bond_csv = SDIR / f"{stem}_bonds.csv"
        with bond_csv.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["i", "j", "atom_i", "atom_j", "pair", "type", "dist_A", "pbc_dx", "pbc_dy", "pbc_dz"])
            w.writeheader()
            w.writerows(bonds)

        # Render 3D PNG
        png_path = FDIR / f"{stem}_3d.png"
        render_3d(stem, title, cod_id, params, atoms, bonds, png_path)

        # Summarize bond stats
        bstats = {}
        for b in bonds:
            t = b["type"]
            bstats.setdefault(t, []).append(b["dist_A"])
        bsum = {t: {"count": len(ds), "min_A": round(min(ds), 4), "mean_A": round(float(np.mean(ds)), 4), "max_A": round(max(ds), 4)} for t, ds in sorted(bstats.items())}

        manifest.append({
            "structure": stem,
            "family_label": title,
            "cod_id": cod_id,
            "reference": ref,
            "space_group": params.get("sg", ""),
            "formula_cif": params.get("formula", ""),
            "n_CuO2_planes": n_planes,
            "cell_A": [params["a"], params["b"], params["c"]],
            "angles_deg": [params.get("alpha", 90.0), params.get("beta", 90.0), params.get("gamma", 90.0)],
            "n_atoms_conventional_cell": len(atoms),
            "n_bonds_listed": len(bonds),
            "bond_summary": bsum,
            "dm01_obs_Tc_max_K": obs_tcmax,
            "dm01_pred_Tc_max_K": pred_tcmax,
            "files": {
                "cif": f"structures_cif_xyz/{stem}.cif",
                "cif_sha256": hashlib.sha256(cif_path.read_bytes()).hexdigest(),
                "xyz": f"structures_cif_xyz/{stem}.xyz",
                "xyz_sha256": hashlib.sha256(xyz_path.read_bytes()).hexdigest(),
                "bonds_csv": f"structures_cif_xyz/{stem}_bonds.csv",
                "bonds_csv_sha256": hashlib.sha256(bond_csv.read_bytes()).hexdigest(),
                "render_3d_png": f"figures_3d/{stem}_3d.png",
                "render_3d_png_sha256": hashlib.sha256(png_path.read_bytes()).hexdigest(),
            }
        })

    # Combined 4-family overview panel PNG
    fig, axes = plt.subplots(1, 4, figsize=(16, 5.2), dpi=180)
    panel_stems = [
        ("lsco_La2CuO4_COD1528703", "LSCO (La2CuO4)\n1 plan CuO2 | Tc_max=45.2 K"),
        ("ybco_YBa2Cu3O7_COD1001452", "YBCO (YBa2Cu3O7)\n2 plans CuO2 | Tc_max=93.9 K"),
        ("bscco_Bi2Sr2CaCu2O8_COD1000285", "BSCCO-2212\n2 plans CuO2 | Tc_max=107.3 K"),
        ("hbcco_HgBa2Ca2Cu3O8_COD1008863", "HBCCO-1223\n3 plans CuO2 | Tc_max=132.9 K"),
    ]
    for ax, (st, cap) in zip(axes, panel_stems):
        img = plt.imread(FDIR / f"{st}_3d.png")
        ax.imshow(img)
        ax.axis("off")
    fig.suptitle("DM01 — Structures cristallines 3D experimentales (COD) des 4 familles de cuprates", fontsize=13, fontweight="bold", y=0.98)
    fig.tight_layout()
    panel_png = FDIR / "dm01_4_families_3d_panel.png"
    fig.savefig(panel_png, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    man_path = ROOT / "structures_cif_xyz" / "dm01_structures_bonds_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    for m in manifest:
        print(f"{m['structure']:35s} atoms={m['n_atoms_conventional_cell']:3d} bonds={m['n_bonds_listed']:3d} Cu-O_planar={m['bond_summary'].get('Cu-O_planar',{})}")

if __name__ == "__main__":
    main()
