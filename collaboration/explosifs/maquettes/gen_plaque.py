# -*- coding: utf-8 -*-
"""
Lot 0 - maquette plaque soufflee : couplage /INTER/TYPE18.
Domaine Euler multi-materiaux (TNT + air) et plaque acier lagrangienne
en briques, couplee par penalty via TYPE18.

Unites : cm, g, us (pression en Mbar).
"""
import math
import sys
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = Path(__file__).resolve().parent / "decks" / "plaque"
OUT.mkdir(parents=True, exist_ok=True)

# ---- domaine Euler ------------------------------------------------------
X0, X1 = -2.5, 2.5
Y0, Y1 = -2.5, 2.5
Z0, Z1 = 0.0, 4.0
NX, NY, NZ = 20, 20, 16
DX = (X1 - X0) / NX
DY = (Y1 - Y0) / NY
DZ = (Z1 - Z0) / NZ

# charge TNT (pave central bas)
CX, CY = 0.625, 0.625
ZT = 1.0

# ---- plaque lagrangienne ------------------------------------------------
PX0, PX1 = -2.0, 2.0
PY0, PY1 = -2.0, 2.0
PZ0, PZ1 = 1.5, 1.7
NPX, NPY = 16, 16

# IDs
MAT_TNT, MAT_AIR, MAT_ACIER = 2, 3, 4
MM_TNT, MM_AIR = 11, 12
PROP_EUL, PROP_LAG = 1, 2
PART_TNT, PART_AIR, PART_PLAQUE = 1, 2, 10
GRBRIC, SURF, INTER, GRNOD_BCS = 10, 10, 1, 1

def f20(x): return f"{x:20.10g}"
def i10(n): return f"{n:10d}"

L = []
def w(s=""): L.append(s)

w("#RADIOSS STARTER")
w("/BEGIN")
w("LOT0 PLAQUE SOUFFLEE TYPE18")
w("      2025         0")
w(f"{'g':>20s}{'cm':>20s}{'us':>20s}")
w(f"{'g':>20s}{'cm':>20s}{'us':>20s}")
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== MATERIAUX =========================================
# TNT LAW5
w("/MAT/LAW5/2")
w("TNT LAW5 JWL")
w("#              RHO_I")
w(f20(1.63))
w("#                  A                   B                  R1                  R2               OMEGA")
w(f20(3.712) + f20(0.0323) + f20(4.15) + f20(0.95) + f20(0.3))
w("#                  D                P_CJ                  E0                Eadd   I_BFRAC      Qopt")
w(f20(0.693) + f20(0.21) + f20(0.07) + f20(0.0) + i10(0) + i10(0))
w("#                 P0                 PSH          Bunreacted")
w(f20(1e-6) + f20(0.0) + f20(0.036))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# Air LAW6 + EOS
w("/MAT/LAW6/3")
w("AIR HYD_VISC")
w("#              RHO_I")
w(f20(0.0012))
w("#                 Nu                Pmin")
w(f20(0.0) + f20(-1e30))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
w("/EOS/IDEAL-GAS/3")
w("AIR EOS IDEAL GAS")
w("#              Gamma                  P0                 PSH                  T0")
w(f20(1.4) + f20(1e-6) + f20(0.0) + f20(0.0))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# Acier elastique (LAW1) unites cm-g-us : E=2.1 Mbar
w("/MAT/ELAST/4")
w("ACIER ELASTIQUE")
w("#              RHO_I")
w(f20(7.8))
w("#                  E                  nu")
w(f20(2.1) + f20(0.3))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# LAW51 TNT / AIR (2 phases, ordre identique)
def law51(mid, titre, alpha_tnt, alpha_air):
    w(f"/MAT/LAW51/{mid}")
    w(titre)
    w("")
    w("#    Iform")
    w(i10(12))
    w("#                                     NU              Nu_Vol")
    w(f20(0.0) + f20(0.0))
    w("#    MatID           ALPHA_MAT")
    w(i10(MAT_TNT) + f20(alpha_tnt))
    w(i10(MAT_AIR) + f20(alpha_air))
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

law51(MM_TNT, "LAW51 PHASE TNT", 1.0, 0.0)
law51(MM_AIR, "LAW51 PHASE AIR", 0.0, 1.0)

# ===================== PROPRIETES =========================================
# Euler
w("/PROP/SOLID/1")
w("PROP EULER IALE=2")
w("#   Isolid    Ismstr      Iale     Icpre  Itetra10     Inpts   Itetra4    Iframe                  Dn")
w(i10(0) + i10(0) + i10(2) + i10(0) + i10(0) + i10(0) + i10(0) + i10(0) + f20(0.0))
w("#                q_a                 q_b                   h            LAMBDA_V                MU_V")
w(f20(1.1) + f20(0.05) + f20(0.0) + f20(0.0) + f20(0.0))
w("#             dt_min            Vdef_min            Vdef_max             ASP_max             COL_min")
w(f20(0.0) + f20(0.01) + f20(100.0) + f20(100.0) + f20(0.01))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# Plaque lagrangienne (format 9 champs, Iale=0)
w("/PROP/SOLID/2")
w("PROP LAGRANGIENNE PLAQUE")
w("#   Isolid    Ismstr      Iale     Icpre  Itetra10     Inpts   Itetra4    Iframe                  Dn")
w(i10(14) + i10(0) + i10(0) + i10(0) + i10(0) + i10(0) + i10(0) + i10(0) + f20(0.0))
w("#                q_a                 q_b                   h            LAMBDA_V                MU_V")
w(f20(1.1) + f20(0.05) + f20(0.0) + f20(0.0) + f20(0.0))
w("#             dt_min            Vdef_min            Vdef_max             ASP_max             COL_min")
w(f20(0.0) + f20(0.01) + f20(100.0) + f20(100.0) + f20(0.01))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== PARTIES ===========================================
for pid, titre, mid, prop in (
    (PART_TNT, "CHARGE TNT", MM_TNT, PROP_EUL),
    (PART_AIR, "AIR", MM_AIR, PROP_EUL),
    (PART_PLAQUE, "PLAQUE ACIER", MAT_ACIER, PROP_LAG),
):
    w(f"/PART/{pid}")
    w(titre)
    w("#     prop       mat    subset")
    w(i10(prop) + i10(mid) + i10(0))
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== NOEUDS EULER =======================================
def eid(i, j, k):
    return 1 + i + (NX + 1) * j + (NX + 1) * (NY + 1) * k

w("/NODE")
for k in range(NZ + 1):
    z = Z0 + k * DZ
    for j in range(NY + 1):
        y = Y0 + j * DY
        for i in range(NX + 1):
            x = X0 + i * DX
            w(i10(eid(i, j, k)) + f20(x) + f20(y) + f20(z))

# ===================== NOEUDS PLAQUE ======================================
NE = (NX + 1) * (NY + 1) * (NZ + 1)
POFF = NE  # ids plaque = POFF + pid

def pid(i, j, k):
    return POFF + 1 + i + (NPX + 1) * j + (NPX + 1) * (NPY + 1) * k

for k in range(2):
    z = PZ0 if k == 0 else PZ1
    for j in range(NPY + 1):
        y = PY0 + j * (PY1 - PY0) / NPY
        for i in range(NPX + 1):
            x = PX0 + i * (PX1 - PX0) / NPX
            w(i10(pid(i, j, k)) + f20(x) + f20(y) + f20(z))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== BRIQUES EULER ======================================
briques = {PART_TNT: [], PART_AIR: []}
for k in range(NZ):
    for j in range(NY):
        for i in range(NX):
            cx = X0 + (i + 0.5) * DX
            cy = Y0 + (j + 0.5) * DY
            cz = Z0 + (k + 0.5) * DZ
            is_tnt = abs(cx) <= CX and abs(cy) <= CY and cz <= ZT
            nodes = [eid(i, j, k), eid(i + 1, j, k), eid(i + 1, j + 1, k), eid(i, j + 1, k),
                     eid(i, j, k + 1), eid(i + 1, j, k + 1), eid(i + 1, j + 1, k + 1), eid(i, j + 1, k + 1)]
            briques[PART_TNT if is_tnt else PART_AIR].append(nodes)

bid = 0
for part in (PART_TNT, PART_AIR):
    w(f"/BRICK/{part}")
    for nodes in briques[part]:
        bid += 1
        w(i10(bid) + "".join(i10(n) for n in nodes))
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== BRIQUES PLAQUE =====================================
w(f"/BRICK/{PART_PLAQUE}")
for j in range(NPY):
    for i in range(NPX):
        bid += 1
        nodes = [pid(i, j, 0), pid(i + 1, j, 0), pid(i + 1, j + 1, 0), pid(i, j + 1, 0),
                 pid(i, j, 1), pid(i + 1, j, 1), pid(i + 1, j + 1, 1), pid(i, j + 1, 1)]
        w(i10(bid) + "".join(i10(n) for n in nodes))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== SURFACE PLAQUE (faces exposees) ====================
segments = []
for j in range(NPY):
    for i in range(NPX):
        b00, b10 = pid(i, j, 0), pid(i + 1, j, 0)
        b11, b01 = pid(i + 1, j + 1, 0), pid(i, j + 1, 0)
        t00, t10 = pid(i, j, 1), pid(i + 1, j, 1)
        t11, t01 = pid(i + 1, j + 1, 1), pid(i, j + 1, 1)
        segments.append((b00, b10, b11, b01))   # face inf
        segments.append((t00, t01, t11, t10))   # face sup
        if i == 0:
            segments.append((b00, b01, t01, t00))
        if i == NPX - 1:
            segments.append((b10, t10, t11, b11))
        if j == 0:
            segments.append((b00, t00, t10, b10))
        if j == NPY - 1:
            segments.append((b01, b11, t11, t01))

w(f"/SURF/SEG/{SURF}")
w("SURFACE FERMEE PLAQUE")
w("#  seg_ID  node_ID1  node_ID2  node_ID3  node_ID4")
for s, seg in enumerate(segments, 1):
    w(i10(s) + "".join(i10(n) for n in seg))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== GRBRIC EULER =======================================
w(f"/GRBRIC/PART/{GRBRIC}")
w("GROUPE BRIQUES EULER TNT+AIR")
w(i10(PART_TNT) + i10(PART_AIR))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== BCS ENCASTREMENT PLAQUE ===========================
gnodes = []
for k in range(2):
    for j in range(NPY + 1):
        for i in range(NPX + 1):
            if i == 0 or i == NPX or j == 0 or j == NPY:
                gnodes.append(pid(i, j, k))
gnodes = sorted(set(gnodes))
w(f"/GRNOD/NODE/{GRNOD_BCS}")
w("NOEUDS BORDS ENCASTRES PLAQUE")
w("#  node_IDs")
for d in range(0, len(gnodes), 10):
    w("".join(i10(n) for n in gnodes[d:d + 10]))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
w("/BCS/1")
w("ENCASTREMENT BORDS PLAQUE")
w("#  Tra rot   skew_ID  grnod_ID")
w(f"   {'111'} {'000'}{0:10d}{GRNOD_BCS:10d}")
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== INTER TYPE18 =======================================
w(f"/INTER/TYPE18/{INTER}")
w("COUPLAGE PENALTY ALE PLAQUE")
w("#            surf_ID grbric_ID                Igap                          Idel                Istf")
# format fixe aligne sur le CFG 2026 : blank10, surf10, grbric10, blank10,
# Igap10, blank20, Idel10, blank10, Istf10
w(" " * 10 + f"{SURF:10d}{GRBRIC:10d}" + " " * 10 + f"{0:10d}" + " " * 20
  + f"{0:10d}" + " " * 10 + f"{2:10d}")
w("#             Stfval                Vref                 Gap              Tstart               Tstop")
w(f20(1.0) + f20(0.3) + f20(0.1) + f20(0.0) + f20(0.0))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== DETONATION =========================================
w("/DFS/DETPOINT/1")
w("#               XDET                YDET                ZDET                TDET mat_IDDET")
w(f20(0.0) + f20(0.0) + f20(0.5) + f20(0.0) + i10(MM_TNT))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
w("/END")

(OUT / "lot0_plq_0000.rad").write_text("\n".join(L) + "\n", encoding="latin-1", newline="\n")

engine = """#RADIOSS ENGINE
/RUN/lot0_plq/1
20.0
/DT/BRICK/CST
0.5 0.0
/PRINT/10/1
/TFILE/4
0.5
/ANIM/DT
0.0 0.5
/ANIM/ELEM/VFRAC
/ANIM/ELEM/BFRAC
/ANIM/ELEM/P
/ANIM/ELEM/DENS
/ANIM/ELEM/VONM
/ANIM/VECT/DISP
/ANIM/VECT/VEL
"""
(OUT / "lot0_plq_0001.rad").write_text(engine, encoding="latin-1", newline="\n")

print("Noeuds Euler:", NE, " Noeuds plaque:", (NPX + 1) * (NPY + 1) * 2)
print("Briques Euler:", sum(len(v) for v in briques.values()),
      {k: len(v) for k, v in briques.items()}, " Plaque:", NPX * NPY)
print("Segments surface:", len(segments), " Noeuds BCS:", len(gnodes))
print("Lignes:", len(L), "->", OUT)
