# -*- coding: utf-8 -*-
"""Conversion + analyse simplifiee mini charge creuse (liner cuivre, cible)."""
import subprocess, sys, io, re, csv
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import os
D = Path(__file__).resolve().parent / "decks" / "charge_creuse"
EXE = Path(os.environ.get("OPENRADIOSS_HOME", r"<OpenRADIOSS>")) / "exec" / "anim_to_vtk_win64.exe"

for a in sorted(D.glob("lot0_chgA[0-9]*")):
    out = D / (a.name + ".vtk")
    if out.exists() and out.stat().st_size > 1000:
        continue
    r = subprocess.run([str(EXE), a.name], cwd=str(D), capture_output=True)
    if r.stdout.startswith(b"# vtk"):
        out.write_bytes(r.stdout)

def parse(path):
    lines = path.read_text("latin-1", errors="replace").splitlines()
    m = re.search(r"TIME\s+1\s+1\s+double\s*\n\s*([-\d.eE+]+)", "\n".join(lines[:12]))
    t = float(m.group(1)) if m else None
    i = next(k for k, l in enumerate(lines) if l.startswith("POINTS"))
    npts = int(lines[i].split()[1]); vals=[]; k=i+1
    while len(vals) < 3*npts:
        vals.extend(float(x) for x in lines[k].split()); k+=1
    pts=[tuple(vals[3*j:3*j+3]) for j in range(npts)]
    i = next(k for k,l in enumerate(lines) if l.startswith("CELLS"))
    ncell=int(lines[i].split()[1]); cells=[]; k=i+1
    while len(cells)<ncell:
        v=[int(x) for x in lines[k].split()]
        if v and v[0]==8: cells.append(v[1:9])
        k+=1
    ch={}; k=0
    while k < len(lines):
        if lines[k].startswith("SCALARS"):
            nom=lines[k].split()[1]; k+=1
            if lines[k].startswith("LOOKUP_TABLE"): k+=1
            cv=[]
            while len(cv)<ncell and k<len(lines):
                cv.extend(float(x) for x in lines[k].split()); k+=1
            ch[nom]=cv[:ncell]
        else: k+=1
    return t, pts, cells, ch

rows=[]
for f in sorted(D.glob("lot0_chgA[0-9][0-9][0-9].vtk")):
    t, pts, cells, ch = parse(f)
    n=len(cells)
    vf1=ch.get("3DELEM_Volumetric_Fraction_1",[0]*n)  # cuivre
    vf4=ch.get("3DELEM_Volumetric_Fraction_4",[0]*n)  # acier
    burn=ch.get("3DELEM_Burn_Fraction",[0]*n)
    p=ch.get("3DELEM_Pressure",[0]*n)
    # geometrie des cellules
    cu_r=[]; cu_z=[]; cu_ztop=-1e9; ac_pmax=0.0; front_z=0.0
    for idx,c in enumerate(cells):
        x=sum(pts[q][0] for q in c)/8; y=sum(pts[q][1] for q in c)/8; z=sum(pts[q][2] for q in c)/8
        r=(x*x+y*y)**0.5
        if vf1[idx] > 0.1:
            cu_r.append(r); cu_z.append(z)
            cu_ztop=max(cu_ztop, z)
        if vf4[idx] > 0.3:
            ac_pmax=max(ac_pmax, abs(p[idx]))
        if burn[idx] > 0.5 and z < 2.3:
            front_z=max(front_z, z)
    rmean = sum(cu_r)/len(cu_r) if cu_r else float("nan")
    zmean = sum(cu_z)/len(cu_z) if cu_z else float("nan")
    rows.append((f.name,t,len(cu_r),rmean,zmean,cu_ztop,front_z,ac_pmax,max(p)))

print(f"{'frame':15s}{'t':>6s}{'nCu':>5s}{'rCu':>7s}{'zCu':>7s}{'zJet':>7s}{'zDet':>7s}{'pAcier':>8s}{'Pmax':>8s}")
for r in rows[::4]+[rows[-1]]:
    print(f"{r[0]:15s}{r[1]:6.2f}{r[2]:5d}{r[3]:7.3f}{r[4]:7.3f}{r[5]:7.3f}{r[6]:7.2f}{r[7]:8.4f}{r[8]:8.4f}")
with (D/"analyse_charge.csv").open("w",newline="",encoding="utf-8") as fh:
    w=csv.writer(fh); w.writerow(["frame","t","ncu","rmean","zmean","zjet","zdet","pacier","pmax"]); w.writerows(rows)
