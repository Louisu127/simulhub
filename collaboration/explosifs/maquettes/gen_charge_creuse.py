# -*- coding: utf-8 -*-
"""
Lot 0 - mini charge creuse quart de modele (estimation maillage/cout).
Domaine Euler LAW51 Iform 12 a 4 phases :
  1 cuivre (liner conique) LAW4 + EOS polynomial
  2 TNT LAW5
  3 air LAW6 + EOS ideal gas
  4 acier (cible) LAW4 + EOS polynomial
Geometrie en escalier classee par centre de brique.
Unites : cm, g, us (Mbar).
"""
import math
import sys
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = Path(__file__).resolve().parent / "decks" / "charge_creuse"
OUT.mkdir(parents=True, exist_ok=True)

# ---- domaine quart ------------------------------------------------------
LX = LY = 2.25
LZ = 4.5
H = 0.125
NX = NY = round(LX / H)   # 18
NZ = round(LZ / H)        # 36
DX = LX / NX; DY = LY / NY; DZ = LZ / NZ

# ---- geometrie charge creuse (cm) ---------------------------------------
R_CHG = 1.0
Z_FOND = 0.2
Z_SOMMET = 2.2
R_OUV = 0.85          # rayon de l'ouverture du cone au sommet
Z_POINTE = 1.3        # pointe du cone (profondeur 0.9)
E_LINER = 0.12        # epaisseur radiale du liner
Z_CIB0, Z_CIB1 = 3.3, 3.8
R_CIB = 1.6

# IDs
M_CU, M_TNT, M_AIR, M_AC = 1, 2, 3, 4
MM_CU, MM_TNT, MM_AIR, MM_AC = 10, 11, 12, 13
PROP = 1
P_CU, P_TNT, P_AIR, P_AC = 1, 2, 3, 4

def f20(x): return f"{x:20.10g}"
def i10(n): return f"{n:10d}"

L = []
def w(s=""): L.append(s)

w("#RADIOSS STARTER")
w("/BEGIN")
w("LOT0 MINI CHARGE CREUSE QUART 4 PHASES")
w("      2025         0")
w(f"{'g':>20s}{'cm':>20s}{'us':>20s}")
w(f"{'g':>20s}{'cm':>20s}{'us':>20s}")
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== CUIVRE ============================================
w("/MAT/LAW4/1")
w("CUIVRE LINER LAW4 + EOS POLY")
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
w("CUIVRE EOS POLY")
w("#                 C0                  C1                  C2                  C3")
w(f20(1e-6) + f20(1.38) + f20(1.372) + f20(0.0))
w("#                 C4                  C5                  E0                P_sh")
w(f20(0.0) + f20(0.0) + f20(0.0) + f20(0.0))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== TNT ===============================================
w("/MAT/LAW5/2")
w("TNT JWL")
w("#              RHO_I")
w(f20(1.63))
w("#                  A                   B                  R1                  R2               OMEGA")
w(f20(3.712) + f20(0.0323) + f20(4.15) + f20(0.95) + f20(0.3))
w("#                  D                P_CJ                  E0                Eadd   I_BFRAC      Qopt")
w(f20(0.693) + f20(0.21) + f20(0.07) + f20(0.0) + i10(0) + i10(0))
w("#                 P0                 PSH          Bunreacted")
w(f20(1e-6) + f20(0.0) + f20(0.036))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== AIR ===============================================
w("/MAT/LAW6/3")
w("AIR")
w("#              RHO_I")
w(f20(0.0012))
w("#                 Nu                Pmin")
w(f20(0.0) + f20(-1e30))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
w("/EOS/IDEAL-GAS/3")
w("AIR EOS")
w("#              Gamma                  P0                 PSH                  T0")
w(f20(1.4) + f20(1e-6) + f20(0.0) + f20(0.0))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== ACIER CIBLE =======================================
w("/MAT/LAW4/4")
w("ACIER CIBLE LAW4 + EOS LINEAIRE/POLY")
w("#              RHO_I")
w(f20(7.8))
w("#                  E                  nu")
w(f20(2.1) + f20(0.3))
w("#                  A                   B                   n              epsmax              sigmax")
w(f20(0.0035) + f20(0.006) + f20(0.35) + f20(1e30) + f20(1e30))
w("#               Pmin")
w(f20(-1e30))
w("#                  C           EPS_DOT_0                   M               Tmelt                Tmax")
w(f20(0.022) + f20(1e-6) + f20(1.0) + f20(1e30) + f20(1e30))
w("#              RHOCP                                                          Tr")
w(f20(1e20) + " " * 40 + f20(300.0))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
w("/EOS/POLYNOMIAL/4")
w("ACIER EOS POLY K~1.75 MBAR")
w("#                 C0                  C1                  C2                  C3")
w(f20(0.0) + f20(1.75) + f20(0.0) + f20(0.0))
w("#                 C4                  C5                  E0                P_sh")
w(f20(0.0) + f20(0.0) + f20(0.0) + f20(0.0))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== LAW51 x4 ==========================================
def law51(mid, titre, own):
    # ordre des phases : cuivre(1), TNT(2), air(3), acier(4)
    alpha = {M_CU: 0.0, M_TNT: 0.0, M_AIR: 0.0, M_AC: 0.0}
    alpha[own] = 1.0
    w(f"/MAT/LAW51/{mid}")
    w(titre)
    w("")
    w("#    Iform")
    w(i10(12))
    w("#                                     NU              Nu_Vol")
    w(f20(0.0) + f20(0.0))
    w("#    MatID           ALPHA_MAT")
    for sub in (M_CU, M_TNT, M_AIR, M_AC):
        w(i10(sub) + f20(alpha[sub]))
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

law51(MM_CU, "LAW51 LINER CUIVRE", M_CU)
law51(MM_TNT, "LAW51 EXPLOSIF TNT", M_TNT)
law51(MM_AIR, "LAW51 AIR", M_AIR)
law51(MM_AC, "LAW51 CIBLE ACIER", M_AC)

# ===================== PROP EULER ========================================
w("/PROP/SOLID/1")
w("PROP EULER IALE=2")
w("#   Isolid    Ismstr      Iale     Icpre  Itetra10     Inpts   Itetra4    Iframe                  Dn")
w(i10(0) + i10(0) + i10(2) + i10(0) + i10(0) + i10(0) + i10(0) + i10(0) + f20(0.0))
w("#                q_a                 q_b                   h            LAMBDA_V                MU_V")
w(f20(1.1) + f20(0.05) + f20(0.0) + f20(0.0) + f20(0.0))
w("#             dt_min            Vdef_min            Vdef_max             ASP_max             COL_min")
w(f20(0.0) + f20(0.01) + f20(100.0) + f20(100.0) + f20(0.01))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== PARTIES ===========================================
for pid, titre, mid in ((P_CU, "LINER CUIVRE", MM_CU), (P_TNT, "EXPLOSIF", MM_TNT),
                        (P_AIR, "AIR", MM_AIR), (P_AC, "CIBLE ACIER", MM_AC)):
    w(f"/PART/{pid}")
    w(titre)
    w("#     prop       mat    subset")
    w(i10(PROP) + i10(mid) + i10(0))
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== NOEUDS ============================================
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

# ===================== CLASSIFICATION + BRIQUES ==========================
def r_cav(z):
    if z < Z_POINTE or z > Z_SOMMET:
        return None
    return R_OUV * (z - Z_POINTE) / (Z_SOMMET - Z_POINTE)

def classifier(x, y, z):
    r = math.hypot(x, y)
    rc = r_cav(z)
    # 1) cible acier
    if Z_CIB0 <= z <= Z_CIB1 and r <= R_CIB:
        return P_AC
    # 2) liner conique
    if rc is not None and rc > 0.02 and rc <= r <= rc + E_LINER:
        return P_CU
    # 3) explosif (cylindre moins cone)
    if Z_FOND <= z <= Z_SOMMET and r <= R_CHG:
        if rc is None or r >= rc:
            # exclure l'epaisseur du liner (deja classee) et la cavite
            if not (rc is not None and r < rc + E_LINER):
                return P_TNT
    # 4) air
    return P_AIR

briques = {P_CU: [], P_TNT: [], P_AIR: [], P_AC: []}
for k in range(NZ):
    for j in range(NY):
        for i in range(NX):
            cx = (i + 0.5) * DX
            cy = (j + 0.5) * DY
            cz = (k + 0.5) * DZ
            part = classifier(cx, cy, cz)
            nodes = [nid(i, j, k), nid(i + 1, j, k), nid(i + 1, j + 1, k), nid(i, j + 1, k),
                     nid(i, j, k + 1), nid(i + 1, j, k + 1), nid(i + 1, j + 1, k + 1), nid(i, j + 1, k + 1)]
            briques[part].append(nodes)

bid = 0
for part in (P_CU, P_TNT, P_AIR, P_AC):
    w(f"/BRICK/{part}")
    for nodes in briques[part]:
        bid += 1
        w(i10(bid) + "".join(i10(n) for n in nodes))
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== BCS SYMETRIE ======================================
gx = [nid(0, j, k) for k in range(NZ + 1) for j in range(NY + 1)]
gy = [nid(i, 0, k) for k in range(NZ + 1) for i in range(NX + 1)]
for gid, titre, ids, code in ((1, "PLAN X=0", gx, "100"), (2, "PLAN Y=0", gy, "010")):
    w(f"/GRNOD/NODE/{gid}")
    w(titre)
    w("#  node_IDs")
    for d in range(0, len(ids), 10):
        w("".join(i10(n) for n in ids[d:d + 10]))
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
    w(f"/BCS/{gid}")
    w(titre)
    w("#  Tra rot   skew_ID  grnod_ID")
    w(f"   {code} {'000'}{0:10d}{gid:10d}")
    w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

# ===================== DETONATION FOND ===================================
w("/DFS/DETPOINT/1")
w("#               XDET                YDET                ZDET                TDET mat_IDDET")
w(f20(0.0) + f20(0.0) + f20(0.3) + f20(0.0) + i10(MM_TNT))
w("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
w("/END")

(OUT / "lot0_chg_0000.rad").write_text("\n".join(L) + "\n", encoding="latin-1", newline="\n")

engine = """#RADIOSS ENGINE
/RUN/lot0_chg/1
8.0
/DT/BRICK/CST
0.5 0.0
/PRINT/10/1
/TFILE/4
0.25
/ANIM/DT
0.0 0.25
/ANIM/ELEM/VFRAC
/ANIM/ELEM/BFRAC
/ANIM/ELEM/P
/ANIM/ELEM/DENS
/ANIM/ELEM/VONM
/ANIM/VECT/VEL
"""
(OUT / "lot0_chg_0001.rad").write_text(engine, encoding="latin-1", newline="\n")

print("Grille:", NX, NY, NZ, "=", NX*NY*NZ, "briques")
print("Repartition:", {k: len(v) for k, v in briques.items()})
print("Noeuds:", (NX+1)*(NY+1)*(NZ+1), "lignes:", len(L))
