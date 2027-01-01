# -*- coding: utf-8 -*-
"""Conversion VTK + mesure de la fleche de plaque pour la maquette TYPE18."""
import subprocess
import sys
import io
import re
import csv
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import os
D = Path(__file__).resolve().parent / "decks" / "plaque"
EXE = Path(os.environ.get("OPENRADIOSS_HOME", r"<OpenRADIOSS>")) / "exec" / "anim_to_vtk_win64.exe"

frames = sorted(D.glob("lot0_plqA[0-9]*"))
for a in frames:
    out = D / (a.name + ".vtk")
    if out.exists() and out.stat().st_size > 1000:
        continue
    r = subprocess.run([str(EXE), a.name], cwd=str(D), capture_output=True)
    if r.stdout.startswith(b"# vtk"):
        out.write_bytes(r.stdout)
print("vtk:", len(list(D.glob('*.vtk'))))


def parse(path):
    lines = path.read_text("latin-1", errors="replace").splitlines()
    m = re.search(r"TIME\s+1\s+1\s+double\s*\n\s*([-\d.eE+]+)", "\n".join(lines[:12]))
    t = float(m.group(1)) if m else None
    i = next(k for k, l in enumerate(lines) if l.startswith("POINTS"))
    npts = int(lines[i].split()[1])
    vals = []
    k = i + 1
    while len(vals) < 3 * npts:
        vals.extend(float(x) for x in lines[k].split()); k += 1
    pts = [tuple(vals[3*j:3*j+3]) for j in range(npts)]
    i = next(k for k, l in enumerate(lines) if l.startswith("CELLS"))
    ncell = int(lines[i].split()[1])
    cells = []
    k = i + 1
    while len(cells) < ncell:
        v = [int(x) for x in lines[k].split()]
        if v and v[0] == 8:
            cells.append(v[1:9])
        k += 1
    champs = {}
    k = 0
    while k < len(lines):
        if lines[k].startswith("SCALARS"):
            nom = lines[k].split()[1]
            k += 1
            if lines[k].startswith("LOOKUP_TABLE"):
                k += 1
            cv = []
            while len(cv) < ncell and k < len(lines):
                cv.extend(float(x) for x in lines[k].split()); k += 1
            champs[nom] = cv[:ncell]
        else:
            k += 1
    return t, pts, cells, champs


rows = []
for f in sorted(D.glob("lot0_plqA[0-9][0-9][0-9].vtk")):
    t, pts, cells, ch = parse(f)
    part = ch.get("PART_ID", [])
    p = ch.get("3DELEM_Pressure", [0] * len(cells))
    vf2 = ch.get("3DELEM_Volumetric_Fraction_2", [0] * len(cells))  # air? ordre LAW51: TNT=1, air=2
    # centres des cellules plaque (PART 10)
    zc, xyc, zp = [], [], []
    pmax_fluide = 0.0
    for idx, c in enumerate(cells):
        z = sum(pts[n][2] for n in c) / 8
        x = sum(pts[n][0] for n in c) / 8
        y = sum(pts[n][1] for n in c) / 8
        if idx < len(part) and part[idx] == 10:
            zc.append(z)
            xyc.append((x, y))
        else:
            pmax_fluide = max(pmax_fluide, abs(p[idx]))
    if zc:
        zmax = max(zc)
        zmin = min(zc)
        # fleche au centre : cellules plaque dont |x|,|y| < 0.5
        zcent = [z for z, (x, y) in zip(zc, xyc) if abs(x) < 0.5 and abs(y) < 0.5]
        fleche_centre = (sum(zcent) / len(zcent) - 1.6) if zcent else float("nan")
        fleche_max = zmax - 1.7
    else:
        zmax = zmin = fleche_centre = fleche_max = float("nan")
    rows.append((f.name, t, zmin, zmax, fleche_centre, fleche_max, pmax_fluide, len(zc)))

print(f"{'frame':16s} {'t':>6s} {'zmin':>6s} {'zmax':>6s} {'flechC':>8s} {'flechMax':>8s} {'Pmax':>8s} {'nplq':>5s}")
for r in rows[::4] + [rows[-1]]:
    print(f"{r[0]:16s} {r[1]:6.2f} {r[2]:6.3f} {r[3]:6.3f} {r[4]:8.3f} {r[5]:8.3f} {r[6]:8.4f} {r[7]:5d}")

with (D / "analyse_plaque.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["frame", "t", "zmin", "zmax", "fleche_centre", "fleche_max", "pmax", "nplq"])
    w.writerows(rows)
