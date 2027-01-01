# -*- coding: utf-8 -*-
"""Analyse des frames VTK du cylindre LAW51 : front de deton, expansion cuivre."""
import re
import sys
import io
import csv
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import os
D = Path(__file__).resolve().parent / "decks" / "cylindre"
EXE = Path(os.environ.get("OPENRADIOSS_HOME", r"<OpenRADIOSS>")) / "exec" / "anim_to_vtk_win64.exe"


def parse_vtk(path):
    txt = path.read_text("latin-1", errors="replace")
    lines = txt.splitlines()
    # temps
    t = None
    m = re.search(r"TIME\s+1\s+1\s+double\s*\n\s*([-\d.eE+]+)", txt)
    if m:
        t = float(m.group(1))
    # points
    i = next(k for k, l in enumerate(lines) if l.startswith("POINTS"))
    npts = int(lines[i].split()[1])
    pts = []
    k = i + 1
    while len(pts) < 3 * npts:
        pts.extend(float(x) for x in lines[k].split())
        k += 1
    points = [tuple(pts[3 * j:3 * j + 3]) for j in range(npts)]
    # cells
    i = next(k for k, l in enumerate(lines) if l.startswith("CELLS"))
    ncell = int(lines[i].split()[1])
    cells = []
    k = i + 1
    while len(cells) < ncell:
        vals = [int(x) for x in lines[k].split()]
        if vals and vals[0] == 8:
            cells.append(vals[1:9])
        k += 1
    # scalaires cellulaires
    champs = {}
    k = 0
    while k < len(lines):
        if lines[k].startswith("SCALARS"):
            nom = lines[k].split()[1]
            k += 1
            if lines[k].startswith("LOOKUP_TABLE"):
                k += 1
            vals = []
            while len(vals) < ncell and k < len(lines):
                vals.extend(float(x) for x in lines[k].split())
                k += 1
            champs[nom] = vals[:ncell]
        else:
            k += 1
    return t, points, cells, champs


def centres(points, cells):
    cx, cy, cz, vol = [], [], [], []
    for c in cells:
        xs = [points[n][0] for n in c]
        ys = [points[n][1] for n in c]
        zs = [points[n][2] for n in c]
        cx.append(sum(xs) / 8)
        cy.append(sum(ys) / 8)
        cz.append(sum(zs) / 8)
        # volume approx via dimensions de la brique (maillage cartesien)
        dx = max(xs) - min(xs)
        dy = max(ys) - min(ys)
        dz = max(zs) - min(zs)
        vol.append(dx * dy * dz)
    return cx, cy, cz, vol


rows = []
frames = sorted(D.glob("lot0_cylA[0-9][0-9][0-9].vtk"))
print("frames vtk:", len(frames))
for f in frames:
    t, points, cells, ch = parse_vtk(f)
    cx, cy, cz, vol = centres(points, cells)
    n = len(cells)
    vf1 = ch.get("3DELEM_Volumetric_Fraction_1", [0] * n)
    vf2 = ch.get("3DELEM_Volumetric_Fraction_2", [0] * n)
    vf3 = ch.get("3DELEM_Volumetric_Fraction_3", [0] * n)
    burn = ch.get("3DELEM_Burn_Fraction", [0] * n)
    p = ch.get("3DELEM_Pressure", [0] * n)
    rho = ch.get("3DELEM_Density", [0] * n)
    tdet = ch.get("3DELEM_Detonation_Time", [1e30] * n)
    part = ch.get("PART_ID", [0] * n)

    # masses de phases (rho * V * fraction)
    m1 = sum(rho[i] * vol[i] * vf1[i] for i in range(n))
    m2 = sum(rho[i] * vol[i] * vf2[i] for i in range(n))
    m3 = sum(rho[i] * vol[i] * vf3[i] for i in range(n))

    # front de detonation : z max des cellules TNT brulees
    zfront = 0.0
    zdet = 0.0
    for i in range(n):
        if vf2[i] > 0.3 and burn[i] > 0.5:
            zfront = max(zfront, cz[i] + 0.1)
        if vf2[i] > 0.3 and tdet[i] < 1e20:
            zdet = max(zdet, cz[i] + 0.1)

    # expansion cuivre dans la tranche z [1.5,2.5]
    r_num = r_den = 0.0
    rmax = 0.0
    ncu = 0
    for i in range(n):
        if 1.5 <= cz[i] <= 2.5 and vf1[i] > 0.05:
            r = (cx[i] ** 2 + cy[i] ** 2) ** 0.5
            r_num += r * vf1[i] * vol[i]
            r_den += vf1[i] * vol[i]
            rmax = max(rmax, r + 0.1)
            ncu += 1
    rmean = r_num / r_den if r_den > 0 else float("nan")

    pmax = max(p) if p else 0.0
    rows.append(dict(frame=f.name, t=t, zfront=zfront, zdet=zdet,
                     r_cu_mean=rmean, r_cu_max=rmax, ncu=ncu,
                     pmax=pmax, m1=m1, m2=m2, m3=m3))

# impression tableau
print(f"{'frame':16s} {'t':>6s} {'zfront':>7s} {'zdet':>6s} {'rCu_moy':>8s} {'rCu_max':>8s} {'ncu':>4s} {'Pmax':>9s} {'mCu':>7s} {'mTNT':>7s} {'mAir':>7s}")
for r in rows[::4] + [rows[-1]]:
    print(f"{r['frame']:16s} {r['t']:6.2f} {r['zfront']:7.2f} {r['zdet']:6.2f} "
          f"{r['r_cu_mean']:8.3f} {r['r_cu_max']:8.3f} {r['ncu']:4d} {r['pmax']:9.4f} "
          f"{r['m1']:7.2f} {r['m2']:7.2f} {r['m3']:7.3f}")

with (D / "analyse_cyl.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print("CSV:", D / "analyse_cyl.csv")

# verification t=0 : fractions dans les 3 parties
t0, pts0, cells0, ch0 = parse_vtk(frames[0])
part0 = ch0["PART_ID"]
vf10 = ch0["3DELEM_Volumetric_Fraction_1"]
vf20 = ch0["3DELEM_Volumetric_Fraction_2"]
vf30 = ch0["3DELEM_Volumetric_Fraction_3"]
for pid in (1, 2, 3):
    idx = [i for i, x in enumerate(part0) if x == pid]
    import statistics
    print(f"PART {pid}: {len(idx)} cellules; VF1 moy={statistics.mean(vf10[i] for i in idx):.3f} "
          f"VF2={statistics.mean(vf20[i] for i in idx):.3f} VF3={statistics.mean(vf30[i] for i in idx):.3f}")
