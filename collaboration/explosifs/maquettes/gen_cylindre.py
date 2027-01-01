# -*- coding: utf-8 -*-
"""
Lot 0 - maquette cylindre d'expansion (RD-E:4602), quart de modele.
Grille eulerienne cartesienne reguliere ; regions TNT / cuivre / air
classees par le rayon du centre de chaque brique (escalier volontaire
pour cette maquette de validation des cartes LAW51 Iform 12).

Unites du deck : cm, g, us  =>  pression derivee en Mbar.
"""
import math
import sys
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = Path(__file__).resolve().parent / "decks" / "cylindre"
OUT.mkdir(parents=True, exist_ok=True)

# --- geometrie (cm) -------------------------------------------------------
R_TNT = 1.27          # rayon interieur cuivre (1.53 - 0.26)
R_CU = 1.53           # rayon exterieur cuivre
LX = 2.4              # domaine quart : x in [0, LX]
LY = 2.4              # y in [0, LY]
LZ = 4.0              # hauteur du troncon (raccourci pour la maquette)
NX = 12
NY = 12
NZ = 20

DX = LX / NX
DY = LY / NY
DZ = LZ / NZ

# IDs materiaux / parties
MAT_CU = 1            # /MAT/LAW4/1 + /EOS/POLYNOMIAL/1
MAT_TNT = 2           # /MAT/LAW5/2
MAT_AIR = 3           # /MAT/LAW6/3 + /EOS/IDEAL-GAS/3
MM_CU = 10            # /MAT/LAW51/10
MM_TNT = 11           # /MAT/LAW51/11
MM_AIR = 12           # /MAT/LAW51/12
PROP = 1
PART_CU, PART_TNT, PART_AIR = 1, 2, 3

def f20(x):
    return f"{x:20.10g}"

def i10(n):
    return f"{n:10d}"

lignes = []
def w(s=""):
    lignes.append(s)

w("#RADIOSS STARTER")
w("/BEGIN")
w("LOT0 CYLINDRE QUART LAW51 RD-E4602 MAQUETTE")
w("      2025         0")
w(f"{'g':>20s}{'cm':>20s}{'us':>20s}")
w(f"{'g':>20s}{'cm':>20s}{'us':>20s}")
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ============================ MATERIAUX ===================================
# --- Cuivre : LAW4 (HYD_JCOOK) + EOS polynomial ---------------------------
w("/MAT/LAW4/1")
w("CUIVRE OFHC LAW4 + EOS POLYNOMIAL")
w("#              RHO_I")
w(f20(8.96))
w("#                  E                  nu")
w(f20(0.4229) + f20(0.33))
w("#                  A                   B                   n              epsmax              sigmax")
w(f20(0.0009) + f20(0.00292) + f20(0.31) + f20(1e30) + f20(1e30))
w("#               Pmin")
w(f20(-1e30))
w("#                  C           EPS_DOT_0                   M               Tmelt                Tmax")
w(f20(0.025) + f20(1e-6) + f20(1.0) + f20(1e30) + f20(1e30))
w("#              RHOCP                                                          Tr")
w(f20(1e20) + " " * 40 + f20(300.0))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
w("/EOS/POLYNOMIAL/1")
w("CUIVRE EOS POLYNOMIAL (RD-E4602)")
w("#                 C0                  C1                  C2                  C3")
w(f20(1e-6) + f20(1.38) + f20(1.372) + f20(0.0))
w("#                 C4                  C5                  E0                P_sh")
w(f20(0.0) + f20(0.0) + f20(0.0) + f20(0.0))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# --- TNT : LAW5 JWL -------------------------------------------------------
w("/MAT/LAW5/2")
w("TNT LAW5 JWL (RD-E4602)")
w("#              RHO_I")
w(f20(1.63))
w("#                  A                   B                  R1                  R2               OMEGA")
w(f20(3.712) + f20(0.0323) + f20(4.15) + f20(0.95) + f20(0.3))
w("#                  D                P_CJ                  E0                Eadd   I_BFRAC      Qopt")
w(f20(0.693) + f20(0.21) + f20(0.07) + f20(0.0) + i10(0) + i10(0))
w("#                 P0                 PSH          Bunreacted")
w(f20(1e-6) + f20(0.0) + f20(0.036))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# --- Air : LAW6 HYD_VISC + EOS ideal gas ----------------------------------
w("/MAT/LAW6/3")
w("AIR LAW6 HYD_VISC + EOS IDEAL GAS")
w("#              RHO_I")
w(f20(0.0012))
w("#                 Nu                Pmin")
w(f20(0.0) + f20(-1e30))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
w("/EOS/IDEAL-GAS/3")
w("AIR EOS IDEAL GAS GAMMA 1.4 P0 1e-6 MBAR")
w("#              Gamma                  P0                 PSH                  T0")
w(f20(1.4) + f20(1e-6) + f20(0.0) + f20(0.0))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# --- LAW51 Iform 12 : un materiau multimat par region ---------------------
def law51(mid, titre, alpha):
    w(f"/MAT/LAW51/{mid}")
    w(titre)
    w("")  # carte blanche generale
    w("#    Iform")
    w(i10(12))
    w("#                                     NU              Nu_Vol")
    w(f20(0.0) + f20(0.0))
    w("#    MatID           ALPHA_MAT")
    for sub, a in ((MAT_CU, alpha[0]), (MAT_TNT, alpha[1]), (MAT_AIR, alpha[2])):
        w(i10(sub) + f20(a))
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

law51(MM_CU, "LAW51 REGION CUIVRE", (1.0, 0.0, 0.0))
law51(MM_TNT, "LAW51 REGION TNT", (0.0, 1.0, 0.0))
law51(MM_AIR, "LAW51 REGION AIR", (0.0, 0.0, 1.0))

# ============================ PROPRIETE ===================================
w("/PROP/SOLID/1")
w("PROP EULER IALE=2")
w("#   Isolid    Ismstr      Iale     Icpre  Itetra10     Inpts   Itetra4    Iframe                  Dn")
w(i10(0) + i10(0) + i10(2) + i10(0) + i10(0) + i10(0) + i10(0) + i10(0) + f20(0.0))
w("#                q_a                 q_b                   h            LAMBDA_V                MU_V")
w(f20(1.1) + f20(0.05) + f20(0.0) + f20(0.0) + f20(0.0))
w("#             dt_min            Vdef_min            Vdef_max             ASP_max             COL_min")
w(f20(0.0) + f20(0.01) + f20(100.0) + f20(100.0) + f20(0.01))
# NB : pas de carte Ndir/SPHPART (option Sol2SPH : elle active une partie SPH).
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ============================ PARTIES =====================================
for pid, titre, mid in ((PART_CU, "COURONNE CUIVRE", MM_CU),
                        (PART_TNT, "CHARGE TNT", MM_TNT),
                        (PART_AIR, "DOMAINE AIR", MM_AIR)):
    w(f"/PART/{pid}")
    w(titre)
    w("#     prop       mat    subset")
    w(i10(PROP) + i10(mid) + i10(0))
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ============================ NOEUDS ======================================
def nid(i, j, k):
    return 1 + i + (NX + 1) * j + (NX + 1) * (NY + 1) * k

w("/NODE")
for k in range(NZ + 1):
    z = k * DZ
    for j in range(NY + 1):
        y = j * DY
        for i in range(NX + 1):
            x = i * DX
            w(i10(nid(i, j, k)) + f20(x) + f20(y) + f20(z))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ============================ BRIQUES =====================================
# Format officiel : un bloc /BRICK/<part_ID> par partie ; chaque ligne
# porte un ID de brique unique (1ere colonne) puis les 8 noeuds.
compte = {PART_CU: 0, PART_TNT: 0, PART_AIR: 0}
briques = {PART_CU: [], PART_TNT: [], PART_AIR: []}
for k in range(NZ):
    for j in range(NY):
        for i in range(NX):
            cx = (i + 0.5) * DX
            cy = (j + 0.5) * DY
            r = math.hypot(cx, cy)
            if r < R_TNT:
                part = PART_TNT
            elif r < R_CU:
                part = PART_CU
            else:
                part = PART_AIR
            nodes = [
                nid(i, j, k), nid(i + 1, j, k), nid(i + 1, j + 1, k), nid(i, j + 1, k),
                nid(i, j, k + 1), nid(i + 1, j, k + 1), nid(i + 1, j + 1, k + 1), nid(i, j + 1, k + 1),
            ]
            briques[part].append(nodes)
            compte[part] += 1

brick_id = 0
for part in (PART_CU, PART_TNT, PART_AIR):
    w(f"/BRICK/{part}")
    for nodes in briques[part]:
        brick_id += 1
        w(i10(brick_id) + "".join(i10(n) for n in nodes))
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ==================== GROUPES DE NOEUDS / BCS =============================
gx = [nid(0, j, k) for k in range(NZ + 1) for j in range(NY + 1)]
gy = [nid(i, 0, k) for k in range(NZ + 1) for i in range(NX + 1)]

def grnod(gid, titre, ids):
    w(f"/GRNOD/NODE/{gid}")
    w(titre)
    w("#  node_IDs")
    for d in range(0, len(ids), 10):
        w("".join(i10(n) for n in ids[d:d + 10]))
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

grnod(1, "NOEUDS PLAN X=0", gx)
grnod(2, "NOEUDS PLAN Y=0", gy)

w("/BCS/1")
w("SYMETRIE PLAN X=0 (TX=0)")
w("#  Tra rot   skew_ID  grnod_ID")
w(f"   {'100'} {'000'}{0:10d}{1:10d}")
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
w("/BCS/2")
w("SYMETRIE PLAN Y=0 (TY=0)")
w("#  Tra rot   skew_ID  grnod_ID")
w(f"   {'010'} {'000'}{0:10d}{2:10d}")
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ============================ DETONATION ==================================
w("/DFS/DETPLAN/1")
w("#                 XP                  YP                  ZP                TDET mat_IDDET")
w(f20(0.0) + f20(0.0) + f20(0.0) + f20(0.0) + i10(MM_TNT))
w("#                 NX                  NY                  NZ")
w(f20(0.0) + f20(0.0) + f20(1.0))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
w("/END")

deck = "\n".join(lignes) + "\n"
(OUT / "lot0_cyl_0000.rad").write_text(deck, encoding="latin-1", newline="\n")

engine = """#RADIOSS ENGINE
/RUN/lot0_cyl/1
12.0
/DT/BRICK/CST
0.5 0.0
/PRINT/10/1
/TFILE/4
0.2
/ANIM/DT
0.0 0.25
/ANIM/ELEM/VFRAC
/ANIM/ELEM/BFRAC
/ANIM/ELEM/P
/ANIM/ELEM/DENS
/ANIM/ELEM/TDET
/ANIM/ELEM/EINT
/ANIM/VECT/VEL
"""
(OUT / "lot0_cyl_0001.rad").write_text(engine, encoding="latin-1", newline="\n")

print("Noeuds:", (NX + 1) * (NY + 1) * (NZ + 1))
print("Briques:", NX * NY * NZ, "repartition:", compte)
print("Lignes deck:", len(lignes))
print("Ecrit dans", OUT)
