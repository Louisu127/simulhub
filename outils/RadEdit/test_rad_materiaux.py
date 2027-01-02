"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_materiaux.py
================================================================================

Le catalogue est construit à la main avec les gabarits RÉELS relevés dans les
`.cfg` radioss2026 d'OpenRADIOSS (noms internes, formats, commentaires). Deux
pièges réels y sont reproduits volontairement :
  - LAW2 contient AUSSI les lignes de Zerilli-Armstrong, de mêmes champs pour
    la ligne a/b/n et presque identiques pour la ligne de vitesse et la ligne
    thermique : c'est ce qui a fait choisir la mauvaise ligne à la première
    version de `choisir_gabarit` ;
  - la ligne de masse volumique existe en deux formes (avec et sans RHO_O).

0.6 : LAW70, LAW62, /VISC/PRONY et /VISC/LPRONY sont recopiés des .cfg fournis
par Louis le 2026-11-16 (matl70_foam_tab.cfg FORMAT radioss2019,
matl62_visc_hyp.cfg radioss2022, mat_VISC_PRONY.cfg radioss2021,
mat_VISC_LPRONY.cfg radioss2023), relus par rad_cartes puis transcrits ici.
0.9 : LAW97 (JWLB), explosif réactif, recopié de MAT/LAW_97.cfg (FORMAT
radioss2018, seul fichier présent en 2025 comme en 2026).
Les .cfg eux-mêmes ne sont PAS copiés dans les tests (C7 de rad_cartes).

Le schéma utilisé est le schéma LIVRÉ (rad_materiaux_lois.toml) : ce qui est
testé est donc ce que l'utilisateur utilisera. Des schémas minimaux, écrits
dans le test, servent aux cas d'erreur de validation (M5).

Un dernier test compose toutes les lois avec le VRAI catalogue de la machine,
s'il est installé (chemin lu dans rad_config.ini) ; sinon il est ignoré.
================================================================================
"""

from __future__ import annotations

# Version de ce fichier de tests.
__version__ = "0.10"  # 0.10 (2027-01-01) : LAW97 (JWLB), explosif ; 0.9 (2026-12-18, lot 6b) : rad_config importé de radcoeur ; 0.8 (2026-12-18) : imports vers radcoeur, chantier R

import copy
import json
import tomllib
from pathlib import Path

import pytest

from radcoeur import rad_materiaux as rm
from radcoeur.rad_cartes import (
    Carte,
    Catalogue,
    Gabarit,
    ListeCellules,
    analyser_format,
    nommer_champs,
)
from radcoeur.rad_materiaux import Courbe, CourbeIndexee, ErreurMateriaux, Materiau, Valeur
from radcoeur.rad_unites import systeme

ICI = Path(__file__).resolve().parent
SCHEMA_BRUT = tomllib.loads(rm.chemin_schema_par_defaut().read_text(encoding="utf-8"))
SCHEMA = rm.valider_schema(SCHEMA_BRUT)
MG_MM_S = systeme("Mg", "mm", "s", origine="test")


# =============================================================================
# Catalogue fabriqué à partir des gabarits réels
# =============================================================================

def _g(fmt: str, noms: list[str], commentaire: str = "") -> Gabarit:
    return Gabarit(format=fmt, commentaire=commentaire,
                   champs=nommer_champs(analyser_format(fmt), noms, commentaire))


RHO2 = _g("%20lg%20lg", ["MAT_RHO", "Refer_Rho"], "#              RHO_I               RHO_O")
RHO1 = _g("%20lg", ["MAT_RHO"], "#              RHO_I")
TITRE = _g("%-100s", ["TITLE"])

LAW2 = (
    TITRE, TITRE, RHO2, RHO1,
    _g("%20lg%20lg%10d%10d%20lg", ["MAT_E", "MAT_NU", "MAT_Iflag", "MAT_VP", "MAT_PMIN"],
       "#                  E                  Nu     Iflag    flagVP                Pmin"),
    _g("%20lg%20lg%20lg%20lg%20lg", ["MAT_SIG2_yc", "MAT_UTS", "MAT_EUTS", "MAT_EPS", "MAT_SIG"],
       "#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0"),
    _g("%20lg%20lg%20lg%20lg%20lg", ["MAT_SIGY", "MAT_BETA", "MAT_HARD", "MAT_EPS", "MAT_SIG"],
       "#                  a                   b                   n           EPS_p_max            SIG_max0"),
    _g("%20lg%20lg%10d%10d%20lg%20lg", ["MAT_SRC", "MAT_SRP", "STRFLAG", "Fsmooth", "Fcut", "MAT_CHARD"],
       "#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard"),
    _g("%20lg%20lg%20lg%20lg%20lg", ["MAT_M", "MAT_TMELT", "MAT_SPHEAT", "MAT_TREF", "MAT_TMAX"],
       "#                  m              T_melt              rhoC_p                 T_r               T_max"),
    # Lignes de Zerilli-Armstrong, présentes dans la même carte.
    _g("%20lg%20lg%10s%10d", ["MAT_E", "MAT_NU", "_BLANK_", "MAT_VP"]),
    _g("%20lg%20lg%20lg%20lg%20lg", ["MAT_SIGY", "MAT_BETA", "MAT_HARD", "MAT_EPS", "MAT_SIG"],
       "#                 C0                  C5                   n             EPS_max             sig_max"),
    _g("%20lg%20lg%10d%10d%20lg", ["MAT_SRC", "MAT_SRP", "STRFLAG", "Fsmooth", "Fcut"],
       "#                 C1               EPS_0       ICC   Fsmooth                Fcut"),
    _g("%20lg%20lg%20lg%20lg", ["MAT_M", "MAT_TMELT", "MAT_SPHEAT", "MAT_TMAX"],
       "#                 C3                  C4              rhoC_p                 T_r"),
)

LAW44 = (
    TITRE, RHO2, RHO1,
    _g("%20lg%20lg%10d", ["MAT_E", "MAT_NU", "MAT_Iflag"], "#                  E                  nu     Iflag"),
    _g("%20lg%20lg%20lg%20lg%20lg", ["MAT_SIGY", "MAT_B", "MAT_N", "MAT_HARD", "MAT_SIG"],
       "#                  A                   B                   n              C_HARD              sigmax"),
    _g("%20lg%20lg%10d%10d%20lg%10s%10d", ["MAT_SRC", "MAT_SRE", "STRFLAG", "Fsmooth", "Fcut", "_BLANK_", "Vflag"],
       "#                  C                   P       ICC   ISMOOTH               F_CUT                  VP"),
    _g("%20lg%20lg%20lg", ["MAT_EPS", "MAT_ETA1", "MAT_ETA2"],
       "#            EPS_MAX               EPST1               EPST2"),
)

LAW1 = (TITRE, RHO2, RHO1, _g("%20lg%20lg", ["MAT_E", "MAT_NU"], "#                  E                  nu"))

BIQUAD_2026 = (
    _g("%20lg%20lg%20lg%20lg%20lg", ["c1_BIQUAD", "c2_BIQUAD", "c3_BIQUAD", "c4_BIQUAD", "c5_BIQUAD"],
       "#                 C1                  C2                  C3                  C4                  C5"),
    _g("%20lg%10d%10d%20lg%10d%10d%20lg",
       ["P_thickfail", "M_Flag", "S_Flag", "Inst_start", "Ireg", "fct_IDel", "EI_ref"],
       "#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START      IREG  FCT_IDEL              EI_REF"),
    _g("%20lg%20lg%20lg%20lg", ["r1", "r2", "r4", "r5"]),
    _g("%10s%10d%20lg%20lg%10d", ["_BLANK_", "ICOUP", "DCRIT", "EXP", "FAILIP"]),
)

# Format radioss2018 à 2024 : dix colonnes vides avant FCT_IDEL, pas d'IREG,
# pas de ligne ICOUP (2018) — sert à vérifier M4 et les lignes facultatives.
BIQUAD_2018 = (
    BIQUAD_2026[0],
    _g("%20lg%10d%10d%20lg          %10d%20lg",
       ["P_thickfail", "M_Flag", "S_Flag", "Inst_start", "fct_IDel", "EI_ref"]),
    BIQUAD_2026[2],
)

FUNCT = (TITRE, _g("%20lg", ["CELL_PAIR(points)"], "#                  X                   Y"))

# LAW36 et ses trois listes de cellules (gabarits relevés en radioss2026).
LAW36 = (
    TITRE, RHO2, RHO1,
    _g("%20lg%20lg%20lg%20lg%20lg", ["MAT_E", "MAT_NU", "MAT_EPS", "MAT_EPST1", "MAT_EPST2"],
       "#                  E                  Nu           Eps_p_max               Eps_t               Eps_m"),
    _g("%10d%10d%20lg%20lg%20lg          %10d",
       ["NFUNC", "Fsmooth", "MAT_HARD", "Fcut", "MAT_Epsilon_F", "Vflag"],
       "#  N_funct  F_smooth              C_hard               F_cut               Eps_f                  VP"),
    _g("%10d%20lg%10d%20lg%20lg", ["Xr_fun", "MAT_FScale", "Yr_fun", "MAT_EFIB", "MAT_C"],
       "#  fct_IDp              Fscale   Fct_IDE                EInf                  CE"),
)


def _liste(nom: str, format_cellule: str, largeur_ligne: int, commentaire: str = "",
           compteur: str = "NFUNC") -> ListeCellules:
    champ = nommer_champs(analyser_format(format_cellule), [nom], "")[0]
    return ListeCellules(nom=nom, compteur=compteur, champ=champ,
                         largeur_ligne=largeur_ligne, commentaire=commentaire)


LISTES_LAW36 = (
    _liste("FUN_LOAD", "%10d", 50, "# func_ID1  func_ID2  func_ID3  func_ID4  func_ID5"),
    _liste("SCALE_LOAD", "%20lg", 100),
    _liste("STRAINRATE_LOAD", "%20lg", 100),
)

# LAW42 en radioss2026 : dix mu et dix alpha, sur deux lignes chacun.
OGDEN_2026 = (
    TITRE, RHO2, RHO1,
    _g("%20lg%20lg%10d%10d%20lg%10d%10d",
       ["MAT_NU", "MAT_SIGCUT", "Jstrain", "FUN_BULK", "MAT_FScale", "ORDER", "IFORM"]),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["MAT_MUE1", "MAT_MUE2", "MAT_MUE3", "MAT_MUE4", "MAT_MUE5"]),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["MAT_MUE6", "MAT_MUE7", "MAT_MUE8", "MAT_MUE9", "MAT_MUE10"]),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["MAT_ALPHA11", "MAT_ALPHA22", "MAT_ALPHA33", "MAT_ALPHA44", "MAT_ALPHA55"]),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["MAT_ALPHA6", "MAT_ALPHA7", "MAT_ALPHA8", "MAT_ALPHA9", "MAT_ALPHA10"]),
)

# LAW42 avant radioss2026 : cinq mu, cinq alpha, pas de champ I_form.
OGDEN_2020 = (
    TITRE, RHO2, RHO1,
    _g("%20lg%20lg%10d%10d%20lg%10d",
       ["MAT_NU", "MAT_SIGCUT", "Jstrain", "FUN_BULK", "MAT_FScale", "ORDER"]),
    OGDEN_2026[5 - 1], OGDEN_2026[6],
)

LAW92 = (
    TITRE, RHO1,
    _g("%20lg%20lg%20lg", ["MAT_MUE1", "MAT_D", "MAT_Lamda"]),
    _g("%10d%10d%20lg%20lg", ["Itype", "MAT_FCT_IDI", "MAT_NU", "MAT_FScale"]),
)

LAW69 = (
    TITRE, RHO2, RHO1,
    _g("%10d%10d%20lg%20lg%10d%10d",
       ["MAT_Iflag", "FUN_A1", "MAT_NU", "MAT_FScale", "NIP", "Gflag"],
       "#   LAW_ID    FCT_ID                  NU              FSCALE    N_PAIR    ICHECK"),
    _g("%10d", ["FUN_B1"], "#  FCT_ID1"),
)


FOAM_PLAS = (
    TITRE, RHO2, RHO1,
    _g("%20lg%10d%10d%20lg", ["MAT_E", "Itype", "FUN_A1", "IFscale"],
       "#                  E        Ka  func_IDf          Fscalecurv"),
    _g("%20lg%20lg%20lg", ["MAT_P0", "MAT_PHI", "MAT_GAMA0"]),
    _g("%20lg%20lg%20lg%20lg", ["MAT_A0", "MAT_A1", "MAT_A2", "MAT_SIGT_CUTOFF"]),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["MAT_E1", "MAT_E2", "MAT_ETAN", "MAT_ETA1", "MAT_ETA2"]),
)

FOAM_VISC = (
    TITRE, RHO2, RHO1,
    _g("%20lg%20lg%20lg%20lg%20lg", ["MAT_E", "MAT_NU", "MAT_E1", "MAT_E2", "MAT_N"]),
    _g("%20lg%20lg%20lg          %10d%20lg",
       ["MAT_CO1", "MAT_CO2", "MAT_CO3", "Itype", "MAT_PC"]),
    _g("%10d          %20lg%30s%10d%20lg",
       ["FUN_A1", "IFscale", "_BLANK_", "Fsmooth", "Fcut"]),
    _g("%20lg%20lg%20lg%20lg", ["MAT_ETAN", "MAT_NUt", "MAT_ETA2", "MAT_ETA1"]),
    _g("%20lg%20lg%20lg", ["MAT_P0", "MAT_PHI", "MAT_GAMA0"]),
)

LAW88 = (
    TITRE, RHO1,
    _g("%20lg%20lg%20lg%10s%10d",
       ["LAW88_Nu", "LAW88_K", "LAW88_Fcut", "_BLANK_", "LAW88_NL"]),
    _g("%10d%10s%20lg%20lg%20lg%10d%10d",
       ["LAW88_fct_IDunL", "_BLANK_", "LAW88_FscaleunL", "LAW88_Hys", "LAW88_Shape",
        "LAW88_Tension", "LAW88_RTYPE"]),
    _g("%10d%10s%20lg%20lg%20lg",
       ["LAW88_arr1", "_BLANK_", "LAW88_arr2", "LAW88_arr3", "LAW88_LAMFIT"],
       "#FCT_ID_LI                    F_SCALE_LI             EPSI_LI             LAM_FIT"),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["LAW88_SGL", "LAW88_SW", "LAW88_ST", "LAW88_G", "LAW88_SIGF"]),
    _g("%20lg%20lg%20lg%20lg%10s%10d",
       ["LAW88_KFAIL", "LAW88_GAM1", "LAW88_GAM2", "LAW88_EH", "_BLANK_",
        "LAW88_FAILIP"]),
)

# --- 0.6 : gabarits relevés dans les .cfg fournis le 2026-11-16 --------------

RHO2_L70 = _g("%20lg%20lg", ["MAT_RHO", "Refer_Rho"], "#              RHO_I          Ref. dens.")

LAW70 = (
    TITRE, TITRE, RHO2_L70, RHO1,
    _g("%20lg%20lg%20lg%20lg%10d", ["MAT_E0", "MAT_NU", "E_Max", "MAT_EPS", "Itens"],
       "#                 EO                  NU               E_max             EPS_max     Itens"),
    _g("%20lg%10d%10d%10d%10d%20lg%20lg",
       ["MAT_asrate", "ISRATE", "NRATEP", "NRATEN", "MAT_Iflag", "MAT_SHAPE", "MAT_HYST"],
       "#              F_cut   Ismooth     Nload   Nunload     Iflag               Shape                 Hys"),
    _g("%10d%20lg%20lg", ["FUN_LOAD", "STRAINRATE_LOAD", "SCALE_LOAD"],
       "#funcID_id          Eps_._load          Fscale_load"),
    _g("%10d%20lg%20lg", ["FUN_UNLOAD", "STRAINRATE_UNLOAD", "SCALE_UNLOAD"],
       "#funcID_id        Eps_._unload       Fscale_unload"),
    _g("%10d%20lg", ["FUN_A1", "FScale11"], "#fctIDTens          FscaleTens"),
)

LAW62 = (
    TITRE, TITRE, RHO2_L70, RHO1,
    _g("%20lg%10d%10d%20lg%10d%10d", ["MAT_NU", "ORDER", "Order2", "MU", "Vflag", "Rflag"],
       "#                 Nu         N         M              mu_max Flag_Visc Flag_Rigi"),
)

LISTES_LAW62 = (
    _liste("Mu_arr", "%20lg", 100, "#               mu_i", "ORDER"),
    _liste("Alpha_arr", "%20lg", 100, "#            alpha_i", "ORDER"),
    _liste("Gamma_arr", "%20lg", 100, "#            gamma_i", "Order2"),
    _liste("Tau_arr", "%20lg", 100, "#            tetha_i", "Order2"),
    _liste("Nu_arr", "%20lg", 100, "#               nu_i", "ORDER"),
)

# LAW97 (JWLB), explosif réactif : gabarits recopiés de MAT/LAW_97.cfg
# (FORMAT radioss2018, présent en 2025 et 2026). Le .cfg a deux titres et deux
# formes de densité (RHO_I seule ou RHO_I RHO_O), comme LAW2/LAW42 ; les deux
# autres lignes de titre (en-tête /MAT/JWLB) ne servent pas ici.
LAW97 = (
    TITRE, TITRE, RHO2, RHO1,
    _g("%20lg%20lg                                                  %10d",
       ["MAT_P0", "MAT_PSH", "MAT_IBFRAC"],
       "#                 p0                 psH                                                      Ibfrac"),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["MLAW97_D", "MLAW97_PCJ", "MLAW97_E0", "Omega", "MLAW97_C"],
       "#                  D                 PCJ                  E0               Omega                   C"),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["MLAW97_A1", "MLAW97_A2", "MLAW97_A3", "MLAW97_A4", "MLAW97_A5"],
       "#                 A1                  A2                  A3                  A4                  A5"),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["MLAW97_R1", "MLAW97_R2", "MLAW97_R3", "MLAW97_R4", "MLAW97_R5"],
       "#                 R1                  R2                  R3                  R4                  R5"),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["MLAW97_AL1", "MLAW97_AL2", "MLAW97_AL3", "MLAW97_AL4", "MLAW97_AL5"],
       "#                AL1                 AL2                 AL3                 AL4                 AL5"),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["MLAW97_BL1", "MLAW97_BL2", "MLAW97_BL3", "MLAW97_BL4", "MLAW97_BL5"],
       "#                BL1                 BL2                 BL3                 BL4                 BL5"),
    _g("%20lg%20lg%20lg%20lg%20lg",
       ["MLAW97_RL1", "MLAW97_RL2", "MLAW97_RL3", "MLAW97_RL4", "MLAW97_RL5"],
       "#                RL1                 RL2                 RL3                 RL4                 RL5"),
)

VISC_PRONY = (
    _g("%10d          %20lg%10d%10d", ["Model_Order", "MAT_K", "MAT_Itab", "MAT_Ishape"],
       "#        M                           K_v      Itab    Ishape"),
    _g("%10d%20lg%20lg", ["Fct_G", "XGscale", "YGscale"],
       "#  Ifunc_G             XGscale             YGscale"),
    _g("%10d%20lg%20lg", ["Fct_K", "XKscale", "YKscale"],
       "#  Ifunc_K             XKscale             YKscale"),
    _g("%20lg%20lg%20lg%20lg", ["Fport1", "Fporp1", "Ki", "Beta_ki"],
       "#                G_i              Beta_i                  Ki             Beta_ki"),
)

VISC_LPRONY = (
    _g("%10d%10d%10d", ["Model_Order", "FORM", "FLAG_VISC"], "#        M      form flag_visc"),
    _g("%20lg%20lg", ["GAMAI", "TAUI"], "#            gamma_i               tau_i"),
)


def catalogue(biquad=BIQUAD_2026, ogden=OGDEN_2026, famille_visc="MAT") -> Catalogue:
    """Catalogue minimal : les cartes utilisées par le schéma livré.

    `famille_visc` : famille où ranger VISC_PRONY et VISC_LPRONY. C'est MAT dans
    data_hierarchy.cfg (vérifié le 2026-12-22) ; un test la change pour éprouver
    le repli par alias de `_carte`.
    """
    cat = Catalogue(version="radioss2026", racine=None)
    for famille, alias, gabarits, listes in (
        ("MAT", ("PLAS_JOHNS", "LAW2"), LAW2, ()),
        ("MAT", ("COWPER", "LAW44"), LAW44, ()),
        ("MAT", ("ELAST", "LAW1"), LAW1, ()),
        ("MAT", ("PLAS_TAB", "LAW36"), LAW36, LISTES_LAW36),
        ("MAT", ("OGDEN", "LAW42"), ogden, ()),
        ("MAT", ("LAW92",), LAW92, ()),
        ("MAT", ("LAW69",), LAW69, ()),
        ("MAT", ("FOAM_PLAS", "LAW33"), FOAM_PLAS, ()),
        ("MAT", ("FOAM_VISC", "LAW35"), FOAM_VISC, ()),
        ("MAT", ("LAW88",), LAW88, ()),
        ("MAT", ("FOAM_TAB", "LAW70"), LAW70, ()),
        ("MAT", ("VISC_HYP", "LAW62"), LAW62, LISTES_LAW62),
        ("MAT", ("JWLB", "LAW97", "MLAW97"), LAW97, ()),
        (famille_visc, ("VISC_PRONY",), VISC_PRONY, ()),
        (famille_visc, ("VISC_LPRONY",), VISC_LPRONY, ()),
        ("FAIL", ("BIQUAD",), biquad, ()),
        ("CURVE", ("FUNCT",), FUNCT, ()),
    ):
        carte = Carte(cle=f"{famille}_{alias[0]}", alias=alias, famille=famille,
                      gabarits=gabarits, listes=listes)
        cat.cartes[carte.cle] = carte
        for a in alias:
            cat._par_alias.setdefault(a, carte)
            cat._par_famille[(famille, a)] = carte
    return cat


def acier(**en_plus) -> Materiau:
    """Matériau d'essai complet pour Johnson-Cook et BIQUAD. Valeurs fictives."""
    valeurs = {
        "masse_volumique": Valeur(7850, "kg/m3"),
        "module_young": Valeur(210, "GPa"),
        "coefficient_poisson": Valeur(0.3, "-"),
        "jc_a": Valeur(355, "MPa"), "jc_b": Valeur(600, "MPa"), "jc_n": Valeur(0.3, "-"),
        "jc_c": Valeur(0.01, "-"), "jc_vitesse_reference": Valeur(1, "1/s"),
        "cs_a": Valeur(355, "MPa"), "cs_b": Valeur(600, "MPa"), "cs_n": Valeur(0.3, "-"),
        "cs_c": Valeur(40, "1/s"), "cs_p": Valeur(5, "-"),
        "bq_c1": Valeur(0.8, "-"), "bq_c2": Valeur(0.5, "-"), "bq_c3": Valeur(0.6, "-"),
        "bq_c4": Valeur(0.3, "-"), "bq_c5": Valeur(0.5, "-"),
        "bq_taille_ref": Valeur(0.5, "mm"),
    }
    valeurs.update(en_plus)
    return Materiau(
        nom="S355 essai", valeurs=valeurs,
        courbes={"bq_echelle": Courbe([(0.5, 1.2), (1.0, 1.0), (4.0, 0.7)], "-", "-")},
    )


def lignes_de(texte: str) -> list[str]:
    """Lignes de données seulement (sans commentaires)."""
    return [l for l in texte.split("\n") if not l.startswith("#")]


# =============================================================================
# Schéma
# =============================================================================

def test_schema_livre_valide():
    """Le schéma livré se charge sans erreur et décrit les modèles attendus."""
    assert set(SCHEMA.modeles) >= {"elastique", "johnson_cook", "johnson_cook_traction",
                                   "cowper_symonds", "biquad"}
    assert [m.nom for m in SCHEMA.modeles_du_genre("rupture")] == ["biquad"]
    assert SCHEMA.modeles["biquad"].courbes() == ["bq_echelle"]


def test_chaque_parametre_a_un_libelle_et_une_description():
    """Demande explicite : un nom clair et une description pour chaque champ."""
    for p in SCHEMA.parametres.values():
        assert p.libelle and p.libelle != p.nom, p.nom
        assert p.description, p.nom


def schema_modifie(chemin: list[str], valeur):
    """Copie du schéma livré avec une valeur remplacée, pour les cas d'erreur."""
    brut = copy.deepcopy(SCHEMA_BRUT)
    cible = brut
    for cle in chemin[:-1]:
        cible = cible[cle]
    cible[chemin[-1]] = valeur
    return brut


@pytest.mark.parametrize("chemin, valeur, motif", [
    (["general", "version"], "0.0", "version"),
    (["parametres", "module_young", "unite"], "hPa", "unite"),
    (["parametres", "bq_m_flag", "type"], "booleen", "type"),
    (["unites", "GPa", "facteur"], 0, "facteur"),
    (["modeles", "biquad", "lois_compatibles"], ["inexistante"], "loi compatible"),
    (["modeles", "elastique", "genre"], "autre", "genre"),
    (["modeles", "elastique", "entete"], "/MAT/ELAST/", "id"),
    (["modeles", "elastique", "obligatoires"], ["jc_a"], "écrit"),
])
def test_schema_incoherent_refuse(chemin, valeur, motif):
    """M5 : une référence cassée est refusée au chargement, en la nommant."""
    with pytest.raises(ErreurMateriaux, match=motif):
        rm.valider_schema(schema_modifie(chemin, valeur))


def test_source_inconnue_refusee():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["elastique"]["lignes"][2]["valeurs"]["MAT_E"] = "module_yong"
    with pytest.raises(ErreurMateriaux, match="module_yong"):
        rm.valider_schema(brut)


def test_parametre_sans_groupe_refuse():
    """Un paramètre hors de tout groupe serait invisible dans l'éditeur."""
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["parametres"]["orphelin"] = {"libelle": "x", "unite": "-"}
    with pytest.raises(ErreurMateriaux, match="orphelin"):
        rm.valider_schema(brut)


def test_parametre_dans_deux_groupes_refuse():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["groupes"][1]["parametres"].append("module_young")
    with pytest.raises(ErreurMateriaux, match="deux groupes"):
        rm.valider_schema(brut)


def test_ligne_repetee_sur_faisceau_inconnu_refusee():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["elastique"]["lignes"][0]["repetee"] = "inexistant"
    with pytest.raises(ErreurMateriaux, match="inexistant"):
        rm.valider_schema(brut)


def test_source_par_courbe_hors_ligne_repetee_refusee():
    """« @courbe » sans `repetee` n'a pas de courbe à désigner."""
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["elastique"]["lignes"][2]["valeurs"]["MAT_E"] = "@courbe"
    with pytest.raises(ErreurMateriaux, match="ligne répétée"):
        rm.valider_schema(brut)


def test_charger_schema_toml_mal_forme(tmp_path):
    chemin = tmp_path / "s.toml"
    chemin.write_text("[general\nversion=", encoding="utf-8")
    with pytest.raises(ErreurMateriaux, match="mal formé"):
        rm.charger_schema(chemin)


# =============================================================================
# Valeurs et unités (M3)
# =============================================================================

def test_valeur_enregistree_dans_une_autre_unite_reconvertie():
    """Une valeur saisie en MPa alors que le schéma attend des GPa."""
    assert rm.valeur_convertie(SCHEMA, "module_young", Valeur(210000, "MPa")) == pytest.approx(210)


def test_unite_de_mauvaise_dimension_refusee():
    with pytest.raises(ErreurMateriaux, match="dimension|pression"):
        rm.valeur_convertie(SCHEMA, "module_young", Valeur(210, "mm"))


def test_valeur_admise():
    assert rm.controler_valeur(SCHEMA, "bq_m_flag", 2) == ""
    assert "admises" in rm.controler_valeur(SCHEMA, "bq_m_flag", 99)
    assert "entier" in rm.controler_valeur(SCHEMA, "bq_m_flag", 1.5)


def test_disponibilite_des_lois():
    """Une loi n'est proposée que si ses paramètres obligatoires sont remplis."""
    m = acier()
    assert rm.manquants(SCHEMA, m, SCHEMA.modeles["johnson_cook"]) == []
    manque = rm.manquants(SCHEMA, m, SCHEMA.modeles["johnson_cook_traction"])
    assert "Résistance à la traction" in manque


def test_option_disponible():
    m = acier()
    option = SCHEMA.modeles["biquad"].options[0]
    assert rm.option_disponible(m, option)
    del m.courbes["bq_echelle"]
    assert not rm.option_disponible(m, option)


# =============================================================================
# Bibliothèque : lecture et écriture
# =============================================================================

def test_aller_retour(tmp_path):
    chemin = tmp_path / "b.json"
    rm.enregistrer_bibliotheque([acier()], chemin)
    lus, avert = rm.charger_bibliotheque(SCHEMA, chemin)
    assert avert == ""
    assert lus[0].valeurs["module_young"].valeur == 210
    assert lus[0].courbes["bq_echelle"].points[1] == (1.0, 1.0)


def test_fichier_absent(tmp_path):
    assert rm.charger_bibliotheque(SCHEMA, tmp_path / "rien.json") == ([], "")


def test_fichier_illisible_pas_efface(tmp_path):
    """M6 : liste vide, message, et fichier laissé tel quel."""
    chemin = tmp_path / "b.json"
    chemin.write_text("{ abîmé", encoding="utf-8")
    lus, avert = rm.charger_bibliotheque(SCHEMA, chemin)
    assert lus == [] and "illisible" in avert
    assert chemin.read_text(encoding="utf-8") == "{ abîmé"


def test_parametre_inconnu_conserve(tmp_path):
    """M6 : une valeur d'un paramètre retiré du schéma survit à un enregistrement."""
    chemin = tmp_path / "b.json"
    chemin.write_text(json.dumps({"format": 1, "materiaux": [
        {"nom": "X", "valeurs": {"ancien": {"valeur": 1.5, "unite": "zz"}}}]}),
        encoding="utf-8")
    lus, _ = rm.charger_bibliotheque(SCHEMA, chemin)
    rm.enregistrer_bibliotheque(lus, chemin)
    assert "ancien" in json.loads(chemin.read_text(encoding="utf-8"))["materiaux"][0]["valeurs"]


def test_unite_changee_dans_le_schema_reconvertie_au_chargement(tmp_path):
    """M3 : E enregistré en MPa, schéma en GPa -> 210 GPa en mémoire."""
    chemin = tmp_path / "b.json"
    chemin.write_text(json.dumps({"format": 1, "materiaux": [
        {"nom": "X", "valeurs": {"module_young": {"valeur": 210000, "unite": "MPa"}}}]}),
        encoding="utf-8")
    lus, avert = rm.charger_bibliotheque(SCHEMA, chemin)
    assert avert == ""
    assert lus[0].valeurs["module_young"].unite == "GPa"
    assert lus[0].valeurs["module_young"].valeur == pytest.approx(210)


def test_unite_incompatible_signalee(tmp_path):
    chemin = tmp_path / "b.json"
    chemin.write_text(json.dumps({"format": 1, "materiaux": [
        {"nom": "X", "valeurs": {"module_young": {"valeur": 3, "unite": "mm"}}}]}),
        encoding="utf-8")
    lus, avert = rm.charger_bibliotheque(SCHEMA, chemin)
    assert "module_young" not in lus[0].valeurs
    assert "module_young" in avert


def test_ajouter_renommer_retirer():
    a, b = Materiau("A"), Materiau("B")
    liste = rm.ajouter([a], b)
    assert [m.nom for m in liste] == ["A", "B"]
    renomme = Materiau("C")
    liste = rm.ajouter(liste, renomme, ancien_nom="A")
    assert [m.nom for m in liste] == ["B", "C"]
    assert [m.nom for m in rm.retirer(liste, "B")] == ["C"]


def test_nom_non_latin1_refuse():
    assert "latin-1" in rm.controler_nom("Acier σ")
    assert rm.controler_nom("Acier é") == ""
    assert rm.controler_nom("  ") != ""


def test_bibliotheque_du_dossier_coherente_avec_le_schema():
    """La bibliothèque présente à côté des modules reste lisible par le schéma.

    CE TEST NE DOIT RIEN SUPPOSER DU CONTENU. Le fichier appartient à
    l'utilisateur : il y ajoute ses matériaux, de n'importe quel type, et
    parfois à moitié renseignés. Un test qui exigerait un type précis, une loi
    complète ou une liste de noms échouerait le jour d'une saisie parfaitement
    normale — c'est ce qui est arrivé en 0.4, où ce test exigeait que tout
    matériau satisfasse la loi élastique (donc qu'il ait un module d'Young) et
    où un second test exigeait que tous soient élasto-plastiques.

    Ce qui est vérifié ici est ce qui casserait vraiment RadEdit : un fichier
    illisible, un nom qu'un titre de carte ne peut pas porter, un type ou une
    unité que le schéma ne connaît plus. Un fichier ABSENT est admis : la
    bibliothèque est facultative.
    """
    chemin = ICI / rm.NOM_BIBLIOTHEQUE
    if not chemin.is_file():
        pytest.skip("aucune bibliothèque dans ce dossier")
    lus, avert = rm.charger_bibliotheque(SCHEMA, chemin)
    assert avert == ""

    # Le type est contrôlé sur le fichier BRUT : le chargement ramène un type
    # inconnu à « sans type » (voir charger_bibliotheque), si bien qu'une faute
    # de frappe dans le fichier ne se verrait jamais après lecture.
    brut = json.loads(chemin.read_text(encoding="utf-8"))
    for entree in brut.get("materiaux", []):
        type_ecrit = entree.get("type", "")
        assert type_ecrit == "" or type_ecrit in SCHEMA.types, (
            f"{entree.get('nom')} : type « {type_ecrit} » inconnu du schéma"
        )

    for materiau in lus:
        assert rm.controler_nom(materiau.nom) == "", materiau.nom
        # Les unités des courbes ne sont pas contrôlées au chargement (seules
        # celles des paramètres le sont) : on le fait ici, car une unité
        # inconnue ne se verrait qu'au moment d'insérer.
        for nom, courbe in materiau.courbes.items():
            if nom in SCHEMA.courbes:
                _controler_unites(materiau, nom, courbe.unite_x, courbe.unite_y,
                                  SCHEMA.courbes[nom])
        for nom, faisceau in materiau.faisceaux.items():
            if nom not in SCHEMA.faisceaux:
                continue
            spec = SCHEMA.faisceaux[nom]
            for indexee in faisceau:
                _controler_unites(materiau, nom, indexee.unite_x, indexee.unite_y, spec)
                assert indexee.indice.unite in SCHEMA.unites, materiau.nom
        # 0.6 : même contrôle pour les colonnes des séries.
        for nom, termes in materiau.series.items():
            if nom not in SCHEMA.series:
                continue
            for terme in termes:
                for colonne, valeur in terme.items():
                    attendue = SCHEMA.series[nom].colonne(colonne).unite
                    assert valeur.unite in SCHEMA.unites, f"{materiau.nom} / {nom}"
                    assert (SCHEMA.unites[valeur.unite].dimension
                            == SCHEMA.unites[attendue].dimension), f"{materiau.nom} / {nom}"


def _controler_unites(materiau, nom, unite_x, unite_y, spec) -> None:
    """Les deux axes d'une courbe ont-ils des unités que le schéma connaît,
    et de la bonne dimension ?"""
    for unite, attendue in ((unite_x, spec.unite_x), (unite_y, spec.unite_y)):
        assert unite in SCHEMA.unites, f"{materiau.nom} / {nom} : « {unite} »"
        assert SCHEMA.unites[unite].dimension == SCHEMA.unites[attendue].dimension, (
            f"{materiau.nom} / {nom} : « {unite} » au lieu de {attendue}"
        )


# =============================================================================
# Choix du gabarit
# =============================================================================

def test_choix_ligne_johnson_cook_et_non_zerilli():
    """Régression : la ligne de vitesse retenue est celle de J-C (avec Chard)."""
    carte = catalogue().par_famille_et_alias("MAT", "PLAS_JOHNS")
    g = rm.choisir_gabarit(carte, ("MAT_SRC", "MAT_SRP"))
    assert "Chard" in g.commentaire


def test_choix_masse_volumique_forme_complete():
    carte = catalogue().par_famille_et_alias("MAT", "PLAS_JOHNS")
    assert rm.choisir_gabarit(carte, ("MAT_RHO",)).format == "%20lg%20lg"


def test_mises_en_page_incompatibles_refusees():
    """Thermique J-C / Zerilli : T_r et T_max ne sont pas aux mêmes colonnes."""
    carte = catalogue().par_famille_et_alias("MAT", "PLAS_JOHNS")
    with pytest.raises(ErreurMateriaux, match="incompatibles"):
        rm.choisir_gabarit(carte, ("MAT_M", "MAT_TMELT"))


def test_aucun_gabarit():
    carte = catalogue().par_famille_et_alias("MAT", "ELAST")
    assert rm.choisir_gabarit(carte, ("INEXISTANT",)) is None


# =============================================================================
# Composition
# =============================================================================

def test_johnson_cook_valeurs_converties_aux_bonnes_colonnes():
    ins = rm.composer_insertion(SCHEMA, catalogue(), acier(), "johnson_cook", MG_MM_S, 12)
    lignes = lignes_de(ins.texte)
    assert lignes[0] == "/MAT/PLAS_JOHNS/12"
    assert lignes[1].startswith("S355 essai")
    assert lignes[2][:20] == "            7.85e-09"         # masse volumique
    assert lignes[3][:20].strip() == "210000."                # E en MPa
    assert lignes[3][20:40].strip() == "0.3"
    assert lignes[3][40:50].strip() == ""                     # Iflag blanc = 0
    assert lignes[4][:20].strip() == "355."
    assert lignes[5][20:40].strip() == "1."                   # 1 /s en s
    assert len(lignes) == 7                                   # ligne thermique écrite


def test_changement_d_unites_de_temps():
    """1 /s de vitesse de référence en ms donne 0,001 /ms."""
    ins = rm.composer_insertion(SCHEMA, catalogue(), acier(), "johnson_cook",
                                systeme("kg", "mm", "ms"), 1)
    assert lignes_de(ins.texte)[5][20:40].strip() == "0.001"


def test_traction_ecrit_iflag_1():
    m = acier(jct_limite_elastique=Valeur(355, "MPa"), jct_resistance=Valeur(510, "MPa"),
              jct_allongement_rm=Valeur(0.15, "-"))
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "johnson_cook_traction", MG_MM_S, 3)
    lignes = lignes_de(ins.texte)
    assert lignes[3][40:50].strip() == "1"
    assert lignes[4][20:40].strip() == "510."


def test_cowper_c_en_vitesse_de_deformation():
    ins = rm.composer_insertion(SCHEMA, catalogue(), acier(), "cowper_symonds",
                                systeme("kg", "mm", "ms"), 4)
    lignes = lignes_de(ins.texte)
    assert lignes[0] == "/MAT/COWPER/4"
    assert lignes[5][:20].strip() == "0.04"                   # 40 /s = 0,04 /ms


def test_biquad_sans_mise_a_l_echelle():
    ins = rm.composer_insertion(SCHEMA, catalogue(), acier(), "johnson_cook", MG_MM_S, 12,
                                nom_rupture="biquad")
    assert "/FAIL/BIQUAD/12" in ins.texte
    assert "/FUNCT" not in ins.texte
    ligne2 = lignes_de(ins.texte.split("/FAIL/BIQUAD/12")[1])[2]
    assert ligne2.strip() == ""          # EI_REF et FCT_IDEL blancs, option inactive
    assert ins.ids_courbes == {}


def test_biquad_avec_mise_a_l_echelle():
    ins = rm.composer_insertion(SCHEMA, catalogue(), acier(bq_ireg=Valeur(2, "-")),
                                "johnson_cook", MG_MM_S, 12, nom_rupture="biquad",
                                options_actives=frozenset({"biquad.echelle"}),
                                id_premiere_courbe=500)
    assert ins.ids_courbes == {"bq_echelle": 500}
    fail = lignes_de(ins.texte.split("/FAIL/BIQUAD/12")[1])
    assert fail[2][60:70].strip() == "2"          # IREG
    assert fail[2][70:80].strip() == "500"        # FCT_IDEL -> la /FUNCT générée
    assert fail[2][80:100].strip() == "0.5"       # 0,5 mm dans un deck en mm
    funct = lignes_de(ins.texte.split("/FUNCT/500")[1])
    assert funct[1].rstrip() == "S355 essai - bq_echelle"
    assert funct[2] == "                 0.5                 1.2"
    assert len(funct) == 5


def test_ligne_facultative_omise_si_absente_et_vide():
    """Format 2018 : pas de ligne ICOUP ; rien à y écrire -> omise."""
    ins = rm.composer_insertion(SCHEMA, catalogue(BIQUAD_2018), acier(), "johnson_cook",
                                MG_MM_S, 1, nom_rupture="biquad",
                                options_actives=frozenset({"biquad.echelle"}))
    bloc_fail = ins.texte.split("/FAIL/BIQUAD/1\n")[1].split("/FUNCT")[0]
    fail = [l for l in lignes_de(bloc_fail) if l]
    assert fail[1][70:80].strip() == "1"          # colonnes réservées respectées
    assert len(fail) == 2                         # pas de ligne ICOUP


def test_champ_absent_de_la_version_refuse():
    """M4 : IREG renseigné mais inexistant avant 2026 -> refus nommé."""
    with pytest.raises(ErreurMateriaux, match="Ireg"):
        rm.composer_insertion(SCHEMA, catalogue(BIQUAD_2018), acier(bq_ireg=Valeur(1, "-")),
                              "johnson_cook", MG_MM_S, 1, nom_rupture="biquad",
                              options_actives=frozenset({"biquad.echelle"}))


def test_ligne_facultative_absente_mais_remplie_refusee():
    with pytest.raises(ErreurMateriaux, match="ICOUP"):
        rm.composer_insertion(SCHEMA, catalogue(BIQUAD_2018), acier(bq_icoup=Valeur(1, "-")),
                              "johnson_cook", MG_MM_S, 1, nom_rupture="biquad")


def test_biquad_incompatible_avec_elastique():
    with pytest.raises(ErreurMateriaux, match="ne s'applique pas"):
        rm.composer_insertion(SCHEMA, catalogue(), acier(), "elastique", MG_MM_S, 1,
                              nom_rupture="biquad")


def test_parametre_obligatoire_manquant():
    m = acier()
    del m.valeurs["jc_b"]
    with pytest.raises(ErreurMateriaux, match="Module d'écrouissage b"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "johnson_cook", MG_MM_S, 1)


def test_option_demandee_sans_courbe_refusee():
    m = acier()
    del m.courbes["bq_echelle"]
    with pytest.raises(ErreurMateriaux, match="option"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "johnson_cook", MG_MM_S, 1,
                              nom_rupture="biquad",
                              options_actives=frozenset({"biquad.echelle"}))


def test_courbe_non_croissante_refusee():
    m = acier()
    m.courbes["bq_echelle"] = Courbe([(1, 1), (0.5, 1.2)], "-", "-")
    with pytest.raises(ErreurMateriaux, match="croissantes"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "johnson_cook", MG_MM_S, 1,
                              nom_rupture="biquad",
                              options_actives=frozenset({"biquad.echelle"}))


def test_valeur_non_admise_refusee_a_la_composition():
    """M_FLAG = 99 exige une ligne R1..R5 que la bibliothèque n'écrit pas."""
    with pytest.raises(ErreurMateriaux, match="admises"):
        rm.composer_insertion(SCHEMA, catalogue(), acier(bq_m_flag=Valeur(99, "-")),
                              "johnson_cook", MG_MM_S, 1, nom_rupture="biquad")


def test_identifiant_nul_refuse():
    with pytest.raises(ErreurMateriaux, match="identifiant"):
        rm.composer_insertion(SCHEMA, catalogue(), acier(), "elastique", MG_MM_S, 0)


# =============================================================================
# Identifiants
# =============================================================================

TEXTE = "/MAT/LAW2/3\nx\n/MAT/ELAST/7\ny\n/FUNCT/12\nz\n/TABLE/1/40\n/PART/99\n"


def test_ids_utilises():
    assert rm.ids_utilises(TEXTE, ("MAT",), avec_type=True) == {3, 7}
    assert rm.ids_utilises(TEXTE, SCHEMA.fonction.mots_cles_ids, avec_type=False) == {12, 1}


def test_premier_id_libre():
    assert rm.premier_id_libre({3, 7}) == 8
    assert rm.premier_id_libre(set()) == 1
    assert rm.premier_id_libre(set(), a_partir_de=500) == 500


def test_conflits_detectes():
    ins = rm.Insertion(texte="", id_materiau=7, ids_courbes={"bq_echelle": 12})
    message = rm.conflits_d_identifiants(SCHEMA, TEXTE, ins)
    assert "7" in message and "12" in message
    libre = rm.Insertion(texte="", id_materiau=8, ids_courbes={"bq_echelle": 13})
    assert rm.conflits_d_identifiants(SCHEMA, TEXTE, libre) == ""


# =============================================================================
# Contrôle sur le catalogue réel de la machine (ignoré s'il est absent)
# =============================================================================

def test_toutes_les_lois_sur_le_catalogue_reel():
    """Compose chaque loi, avec et sans BIQUAD ou viscosité, sur les vrais .cfg.

    Ce test ne tourne que sur une machine où rad_config.ini désigne une
    installation OpenRADIOSS existante. Il détecte ce que les gabarits écrits
    à la main ne peuvent pas détecter : un champ renommé dans une nouvelle
    version, une ligne devenue ambiguë, une famille de carte mal devinée
    (celle des /VISC, voir `_carte`).
    """
    from radcoeur.rad_cartes import charger_catalogue
    from radcoeur.rad_config import charger as charger_reglages
    try:
        reglages = charger_reglages()
    except Exception:                                  # noqa: BLE001
        pytest.skip("rad_config.ini non chargeable ici")
    if not reglages.cfg_radioss.is_dir():
        pytest.skip("installation OpenRADIOSS absente")
    cat = charger_catalogue(reglages.cfg_radioss, reglages.version_radioss,
                            reglages.chaine_versions)
    # Un matériau qui renseigne TOUTES les lois à la fois : il n'a aucun sens
    # physique, mais il force chaque ligne et chaque liste à être écrite.
    m = acier()
    m.valeurs.update(jct_limite_elastique=Valeur(355, "MPa"),
                     jct_resistance=Valeur(510, "MPa"),
                     jct_allongement_rm=Valeur(0.15, "-"),
                     mr_c10=Valeur(0.8, "MPa"), mr_c01=Valeur(0.2, "MPa"),
                     og_mu1=Valeur(1.6, "MPa"), og_alpha1=Valeur(2, "-"),
                     ab_mu=Valeur(0.9, "MPa"), ab_d=Valeur(0.002, "1/MPa"),
                     ab_lambda_m=Valeur(4, "-"),
                     l69_forme=Valeur(2, "-"), l69_ordre=Valeur(2, "-"))
    m.courbes.update(l69_essai=Courbe([(0.0, 0.0), (0.5, 1.2)], "-", "MPa"))
    m.faisceaux.update(l36_courbes=acier_tabule().faisceaux["l36_courbes"],
                       l88_charge=mousse().faisceaux["l88_charge"])
    m.valeurs.update(mousse().valeurs)
    del m.valeurs["masse_volumique"]                   # celle de l'acier suffit
    m.valeurs["masse_volumique"] = Valeur(7850, "kg/m3")
    nez = nez_sirx()
    m.valeurs.update({k: v for k, v in nez.valeurs.items() if k.startswith("l70_")})
    m.faisceaux.update(nez.faisceaux)
    m.series.update(nez.series)
    m.series.update(mousse_law62().series)
    m.valeurs.update({k: v for k, v in explosif_octol().valeurs.items()
                      if k != "masse_volumique"})
    m.series.update(avec_prony(Materiau("x")).series,
                    vl_termes=[{"gamma": Valeur(0.5, "-"), "tau": Valeur(1e-4, "s")}])
    # Lot 2b : le conteneur LAW51 répète les lignes MatID/ALPHA de sa série.
    m.series["law51_phases"] = [
        {"mat_id": Valeur(float(mat), "-"), "alpha": Valeur(alpha, "-")}
        for mat, alpha in ((1, 1.0), (2, 0.0), (3, 0.0))]
    for loi in SCHEMA.modeles_du_genre("loi"):
        rm.composer_insertion(SCHEMA, cat, m, loi.nom, MG_MM_S, 1)
        if loi.nom in SCHEMA.modeles["biquad"].lois_compatibles:
            rm.composer_insertion(SCHEMA, cat, m, loi.nom, MG_MM_S, 1,
                                  nom_rupture="biquad",
                                  options_actives=frozenset({"biquad.echelle"}))
        for visc in SCHEMA.modeles_du_genre("viscosite"):
            if loi.nom in visc.lois_compatibles:
                rm.composer_insertion(SCHEMA, cat, m, loi.nom, MG_MM_S, 1,
                                      nom_viscosite=visc.nom)


# =============================================================================
# 0.2 — faisceaux, listes de cellules, facteurs de source, collage
# =============================================================================

def acier_tabule(**en_plus) -> Materiau:
    """Matériau d'essai pour LAW36 : trois courbes à trois vitesses. Valeurs fictives."""
    valeurs = {
        "masse_volumique": Valeur(7850, "kg/m3"),
        "module_young": Valeur(210, "GPa"),
        "coefficient_poisson": Valeur(0.3, "-"),
        "bq_c3": Valeur(0.6, "-"),
    }
    valeurs.update(en_plus)
    return Materiau(nom="S355 tabule", valeurs=valeurs, faisceaux={"l36_courbes": [
        CourbeIndexee(Valeur(0, "1/s"), [(0.0, 355.0), (0.1, 450.0)], "-", "MPa"),
        CourbeIndexee(Valeur(100, "1/s"), [(0.0, 400.0), (0.1, 500.0)], "-", "MPa"),
        CourbeIndexee(Valeur(1000, "1/s"), [(0.0, 430.0), (0.1, 540.0)], "-", "MPa"),
    ]})


def caoutchouc(**en_plus) -> Materiau:
    """Élastomère d'essai, coefficients Mooney-Rivlin fictifs."""
    valeurs = {
        "masse_volumique": Valeur(1100, "kg/m3"),
        "coefficient_poisson": Valeur(0.495, "-"),
        "mr_c10": Valeur(0.8, "MPa"),
        "mr_c01": Valeur(0.2, "MPa"),
    }
    valeurs.update(en_plus)
    return Materiau(nom="Caoutchouc essai", valeurs=valeurs)


# --- schéma ------------------------------------------------------------------

def test_schema_livre_connait_law36_et_les_elastomeres():
    noms = {m.nom for m in SCHEMA.modeles_du_genre("loi")}
    assert {"law36", "mooney_rivlin", "neo_hooke", "ogden", "arruda_boyce", "law69"} <= noms
    assert "law36" in SCHEMA.modeles["biquad"].lois_compatibles
    assert SCHEMA.modeles["law36"].faisceaux() == ["l36_courbes"]


def test_chaque_faisceau_a_un_libelle_et_une_description():
    for f in SCHEMA.faisceaux.values():
        assert f.libelle and f.libelle != f.nom
        assert f.description and f.libelle_indice


def test_liste_de_faisceau_inconnu_refusee():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["law36"]["listes"][0]["faisceau"] = "inexistant"
    with pytest.raises(ErreurMateriaux, match="inexistant"):
        rm.valider_schema(brut)


def test_contenu_de_liste_inconnu_refuse():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["law36"]["listes"][0]["contenu"] = "autre_chose"
    with pytest.raises(ErreurMateriaux, match="contenu"):
        rm.valider_schema(brut)


def test_compteur_de_faisceau_inconnu_refuse():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["law36"]["lignes"][3]["valeurs"]["NFUNC"] = "@nombre:inexistant"
    with pytest.raises(ErreurMateriaux, match="inexistant"):
        rm.valider_schema(brut)


def test_facteur_de_source_sur_parametre_inconnu_refuse():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["mooney_rivlin"]["lignes"][3]["valeurs"]["MAT_MUE1"] = "2*mr_c1O"
    with pytest.raises(ErreurMateriaux, match="mr_c1O"):
        rm.valider_schema(brut)


@pytest.mark.parametrize("source, attendu", [
    ("module_young", (1.0, "module_young")),
    ("2*mr_c10", (2.0, "mr_c10")),
    ("-2*mr_c01", (-2.0, "mr_c01")),
    ("0.5*x", (0.5, "x")),
])
def test_decomposer_source(source, attendu):
    assert rm.decomposer_source(source) == attendu


# --- bibliothèque : faisceaux ------------------------------------------------

def test_aller_retour_avec_faisceau(tmp_path):
    chemin = tmp_path / "b.json"
    rm.enregistrer_bibliotheque([acier_tabule()], chemin)
    assert json.loads(chemin.read_text(encoding="utf-8"))["format"] == rm.FORMAT_BIBLIOTHEQUE
    lus, avert = rm.charger_bibliotheque(SCHEMA, chemin)
    assert avert == ""
    courbes = lus[0].faisceaux["l36_courbes"]
    assert [c.indice.valeur for c in courbes] == [0, 100, 1000]
    assert courbes[1].points == [(0.0, 400.0), (0.1, 500.0)]


def test_fichier_format_1_toujours_lisible(tmp_path):
    """M6 : une bibliothèque écrite par la 0.1 n'a pas de faisceaux, sans erreur."""
    chemin = tmp_path / "b.json"
    chemin.write_text(json.dumps({"format": 1, "materiaux": [
        {"nom": "X", "valeurs": {"module_young": {"valeur": 210, "unite": "GPa"}}}]}),
        encoding="utf-8")
    lus, avert = rm.charger_bibliotheque(SCHEMA, chemin)
    assert avert == "" and lus[0].faisceaux == {}


def test_faisceau_rend_la_loi_disponible():
    m = acier_tabule()
    assert rm.manquants(SCHEMA, m, SCHEMA.modeles["law36"]) == []
    m.faisceaux["l36_courbes"] = []
    assert "Courbes d'écrouissage par vitesse de déformation" in " ".join(
        rm.manquants(SCHEMA, m, SCHEMA.modeles["law36"])
    )


# --- composition : LAW36 -----------------------------------------------------

def test_law36_listes_et_compteur():
    ins = rm.composer_insertion(SCHEMA, catalogue(), acier_tabule(), "law36", MG_MM_S, 7,
                                id_premiere_courbe=900)
    lignes = lignes_de(ins.texte)
    assert lignes[0] == "/MAT/PLAS_TAB/7"
    assert lignes[4][:10].strip() == "3"                       # NFUNC calculé
    assert lignes[6] == "       900       901       902"       # FUN_LOAD
    assert lignes[7].strip() == ""                             # SCALE_LOAD laissée vide
    assert lignes[8][:60] == "                  0.                100.               1000."
    assert ins.ids_courbes == {"l36_courbes[1]": 900, "l36_courbes[2]": 901,
                               "l36_courbes[3]": 902}
    assert ins.texte.count("/FUNCT/") == 3


def test_law36_indices_convertis_dans_les_unites_du_deck():
    """Dans un deck g-mm-ms, 1000 /s vaut 1 /ms et l'unité de contrainte est le MPa."""
    ins = rm.composer_insertion(SCHEMA, catalogue(), acier_tabule(), "law36",
                                systeme("g", "mm", "ms"), 7, id_premiere_courbe=1)
    lignes = lignes_de(ins.texte)
    assert lignes[8][:60] == "                  0.                 0.1                  1."
    assert "                  0.                355." in ins.texte


def test_law36_plus_de_cinq_courbes_sur_plusieurs_lignes():
    """Cas limite : une liste de six valeurs occupe deux lignes de cinq et une."""
    m = acier_tabule()
    m.faisceaux["l36_courbes"] = [
        CourbeIndexee(Valeur(rang * 10, "1/s"), [(0.0, 300.0 + rang), (0.1, 400.0)], "-", "MPa")
        for rang in range(6)
    ]
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "law36", MG_MM_S, 7,
                                id_premiere_courbe=10)
    lignes = lignes_de(ins.texte)
    assert lignes[6] == "        10        11        12        13        14"
    assert lignes[7] == "        15"
    assert lignes[4][:10].strip() == "6"


def test_law36_avec_biquad():
    ins = rm.composer_insertion(SCHEMA, catalogue(), acier_tabule(), "law36", MG_MM_S, 7,
                                nom_rupture="biquad", id_premiere_courbe=900)
    assert "/FAIL/BIQUAD/7" in ins.texte
    assert ins.texte.index("/FAIL/BIQUAD/7") < ins.texte.index("/FUNCT/900")


def test_vitesses_non_croissantes_refusees():
    """M7 : le starter refuserait, mais sans dire quelle insertion l'a causé."""
    m = acier_tabule()
    m.faisceaux["l36_courbes"][2].indice = Valeur(50, "1/s")
    with pytest.raises(ErreurMateriaux, match="croissantes"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law36", MG_MM_S, 7)


def test_deux_vitesses_egales_refusees():
    """Cas limite : deux courbes à la même vitesse, que le starter refuse aussi."""
    m = acier_tabule()
    m.faisceaux["l36_courbes"][1].indice = Valeur(0, "1/s")
    with pytest.raises(ErreurMateriaux, match="croissantes"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law36", MG_MM_S, 7)


def test_indice_de_mauvaise_dimension_refuse():
    """M3 : une vitesse de déformation enregistrée en hertz n'est pas réinterprétée."""
    m = acier_tabule()
    m.faisceaux["l36_courbes"][1].indice = Valeur(100, "Hz")
    with pytest.raises(ErreurMateriaux, match="Hz|frequence"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law36", MG_MM_S, 7)


def test_courbe_de_faisceau_a_un_seul_point_refusee():
    m = acier_tabule()
    m.faisceaux["l36_courbes"][1].points = [(0.0, 400.0)]
    with pytest.raises(ErreurMateriaux, match="deux points"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law36", MG_MM_S, 7)


def test_trop_de_courbes_refuse():
    m = acier_tabule()
    m.faisceaux["l36_courbes"] = [
        CourbeIndexee(Valeur(rang, "1/s"), [(0.0, 300.0), (0.1, 400.0)], "-", "MPa")
        for rang in range(101)
    ]
    with pytest.raises(ErreurMateriaux, match="101 courbes"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law36", MG_MM_S, 7)


def test_liste_absente_de_la_version_refusee():
    """M4, appliqué aux listes : une carte sans liste décrite est un refus nommé."""
    cat = catalogue()
    carte = cat.par_famille_et_alias("MAT", "PLAS_TAB")
    carte.listes = carte.listes[1:]                    # FUN_LOAD retirée
    with pytest.raises(ErreurMateriaux, match="FUN_LOAD"):
        rm.composer_insertion(SCHEMA, cat, acier_tabule(), "law36", MG_MM_S, 7)


# --- composition : élastomères ----------------------------------------------

def test_mooney_rivlin_ecrit_en_ogden():
    """C10 = 0,8 et C01 = 0,2 donnent mu = 1,6 / -0,4 et alpha = 2 / -2."""
    ins = rm.composer_insertion(SCHEMA, catalogue(), caoutchouc(), "mooney_rivlin",
                                MG_MM_S, 3)
    lignes = lignes_de(ins.texte)
    assert lignes[0] == "/MAT/OGDEN/3"
    assert lignes[3][:20].strip() == "0.495"
    assert lignes[4][:20].strip() == "1.6"
    assert lignes[4][20:40].strip() == "-0.4"
    assert lignes[5].strip() == ""                     # mu_6 à mu_10, vides
    assert lignes[6][:40] == "                  2.                 -2."
    assert lignes[7].strip() == ""                     # alpha_6 à alpha_10
    assert len(lignes) == 8


def test_mooney_rivlin_converti_en_kg_mm_ms():
    """Dans un deck kg-mm-ms, l'unité de contrainte est le GPa : 1,6 MPa = 0,0016."""
    ins = rm.composer_insertion(SCHEMA, catalogue(), caoutchouc(), "mooney_rivlin",
                                systeme("kg", "mm", "ms"), 3)
    assert lignes_de(ins.texte)[4][:20].strip() == "0.0016"


def test_neo_hooke_n_ecrit_qu_un_terme():
    ins = rm.composer_insertion(SCHEMA, catalogue(), caoutchouc(), "neo_hooke", MG_MM_S, 3)
    lignes = lignes_de(ins.texte)
    assert lignes[4][:20].strip() == "1.6"
    assert lignes[4][20:40].strip() == ""              # C01 ignoré
    assert lignes[6][20:40].strip() == ""


def test_lignes_mu6_omises_avant_radioss2026():
    """Les lignes mu_6 et alpha_6 n'existent pas : elles disparaissent, et les
    alpha restent à la bonne ligne."""
    ins = rm.composer_insertion(SCHEMA, catalogue(ogden=OGDEN_2020), caoutchouc(),
                                "mooney_rivlin", MG_MM_S, 3)
    lignes = lignes_de(ins.texte)
    assert len(lignes) == 6
    assert lignes[4][:20].strip() == "1.6"
    assert lignes[5][:40] == "                  2.                 -2."


def test_iform_absent_avant_radioss2026_refuse():
    """M4 : I_form renseigné mais inexistant dans cette version."""
    with pytest.raises(ErreurMateriaux, match="IFORM"):
        rm.composer_insertion(SCHEMA, catalogue(ogden=OGDEN_2020),
                              caoutchouc(hy_iform=Valeur(2, "-")), "mooney_rivlin",
                              MG_MM_S, 3)


def test_ogden_direct():
    m = caoutchouc(og_mu1=Valeur(1.6, "MPa"), og_alpha1=Valeur(2, "-"),
                   og_mu2=Valeur(-0.4, "MPa"), og_alpha2=Valeur(-2, "-"))
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "ogden", MG_MM_S, 3)
    lignes = lignes_de(ins.texte)
    assert lignes[4][:40] == "                 1.6                -0.4"
    assert lignes[6][:40] == "                  2.                 -2."


def test_arruda_boyce_compressibilite_inverse_d_une_pression():
    """D = 0,002 /MPa vaut 0,002 dans un deck où l'unité de pression est le MPa."""
    m = caoutchouc(ab_mu=Valeur(0.9, "MPa"), ab_d=Valeur(0.002, "1/MPa"),
                   ab_lambda_m=Valeur(4, "-"))
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "arruda_boyce", MG_MM_S, 3)
    lignes = lignes_de(ins.texte)
    assert lignes[0] == "/MAT/LAW92/3"
    assert lignes[3][:60] == "                 0.9               0.002                  4."
    # En kg-mm-ms, l'unité de contrainte est le GPa : D, son inverse, vaut mille
    # fois PLUS. C'est le genre d'erreur de signe d'exposant qu'une conversion
    # faite à la main laisse passer.
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "arruda_boyce",
                                systeme("kg", "mm", "ms"), 3)
    assert lignes_de(ins.texte)[3][20:40].strip() == "2."


def test_law69_ecrit_la_courbe_d_essai():
    m = caoutchouc(l69_forme=Valeur(2, "-"), l69_ordre=Valeur(2, "-"))
    m.courbes["l69_essai"] = Courbe([(0.0, 0.0), (0.5, 1.2), (1.0, 2.0)], "-", "MPa")
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "law69", MG_MM_S, 3,
                                id_premiere_courbe=50)
    lignes = lignes_de(ins.texte)
    assert lignes[3][:10].strip() == "2"               # LAW_ID : Mooney-Rivlin
    assert lignes[3][10:20].strip() == ""              # fonction de compressibilité vide
    assert lignes[4][:10].strip() == "50"              # la courbe d'essai
    assert "/FUNCT/50" in ins.texte


def test_conflit_d_identifiant_de_faisceau_detecte():
    ins = rm.composer_insertion(SCHEMA, catalogue(), acier_tabule(), "law36", MG_MM_S, 9,
                                id_premiere_courbe=11)
    assert "12" in rm.conflits_d_identifiants(SCHEMA, TEXTE, ins)


# --- collage depuis un tableur -----------------------------------------------

def test_collage_deux_colonnes_avec_virgule_decimale():
    points = rm.lire_tableau_colle("0\t355\n0,1\t450\n0,5\t520\n", (2,))
    assert points == [(0.0, 355.0), (0.1, 450.0), (0.5, 520.0)]


def test_collage_ignore_une_ligne_d_en_tete():
    points = rm.lire_tableau_colle("eps\tsigma\n0\t355\n0,1\t450", (2,))
    assert len(points) == 2


def test_collage_trois_colonnes_groupees_par_indice():
    lignes = rm.lire_tableau_colle("0\t0\t355\n0\t0,1\t450\n100\t0\t400\n100\t0,1\t500", (3,))
    courbes = rm.grouper_par_indice(lignes)
    assert [indice for indice, _ in courbes] == [0.0, 100.0]
    assert courbes[1][1] == [(0.0, 400.0), (0.1, 500.0)]


def test_collage_conserve_l_ordre_des_points_dans_une_courbe():
    """M7 : un point mal placé doit être visible, pas corrigé en silence."""
    courbes = rm.grouper_par_indice(rm.lire_tableau_colle("0\t0,5\t500\n0\t0,1\t450", (3,)))
    assert courbes[0][1] == [(0.5, 500.0), (0.1, 450.0)]
    assert "croissantes" in rm.controler_points(courbes[0][1], "essai")


def test_collage_ligne_non_numerique_refusee():
    with pytest.raises(ErreurMateriaux, match="Ligne 3"):
        rm.lire_tableau_colle("0\t355\n0,1\t450\ntotal\t-\n", (2,))


def test_collage_nombre_de_colonnes_incoherent_refuse():
    with pytest.raises(ErreurMateriaux, match="Ligne 2"):
        rm.lire_tableau_colle("0\t355\n0,1\t450\t2\n", (2, 3))


def test_collage_vide_refuse():
    with pytest.raises(ErreurMateriaux, match="aucun nombre"):
        rm.lire_tableau_colle("   \n\n", (2,))


def test_controler_points():
    assert rm.controler_points([(0.0, 1.0), (1.0, 2.0)], "x") == ""
    assert "deux points" in rm.controler_points([(0.0, 1.0)], "x")
    assert "point 2" in rm.controler_points([(1.0, 1.0), (1.0, 2.0)], "x")


# =============================================================================
# 0.3 — types de matériau (M8)
# =============================================================================

def test_types_declares_dans_le_schema():
    # 0.10 (lot 2a) : type « fluide » (LAW6 + EOS gaz) ; lot 2b :
    # « multimateriau » pour le conteneur LAW51 Iform 12.
    assert set(SCHEMA.types) == {"elasto_plastique", "elastomere", "mousse", "explosif",
                                 "fluide", "multimateriau"}
    for type_materiau in SCHEMA.types.values():
        assert type_materiau.libelle and type_materiau.description


def test_chaque_loi_porte_un_type():
    for loi in SCHEMA.modeles_du_genre("loi"):
        assert loi.types, loi.nom
        assert all(t in SCHEMA.types for t in loi.types), loi.nom
        assert loi.type in SCHEMA.types, loi.nom        # compatibilité 0.4


def test_lois_filtrees_par_type():
    elastomere = {m.nom for m in SCHEMA.modeles_du_genre("loi", "elastomere")}
    metal = {m.nom for m in SCHEMA.modeles_du_genre("loi", "elasto_plastique")}
    assert elastomere == {"mooney_rivlin", "neo_hooke", "ogden", "arruda_boyce", "law69",
                          "law62"}
    mousses = {m.nom for m in SCHEMA.modeles_du_genre("loi", "mousse")}
    explosifs = {m.nom for m in SCHEMA.modeles_du_genre("loi", "explosif")}
    # Lot 2a : LAW5 JWL rejoint LAW97 chez les explosifs.
    assert explosifs == {"law97", "law5_jwl"}
    # Lot 2a : LAW6 est la première loi du type fluide ; LAW4 reste métal.
    fluides = {m.nom for m in SCHEMA.modeles_du_genre("loi", "fluide")}
    assert fluides == {"law6_hyd_visc"}
    # Lot 2b : LAW51 est le conteneur multi-matériaux ALE.
    multi = {m.nom for m in SCHEMA.modeles_du_genre("loi", "multimateriau")}
    assert multi == {"law51"}
    assert "law4_hyd_jcook" in metal
    assert "law36" in metal and not (elastomere & metal) and not (mousses & metal)
    # 0.6 : LAW62 appartient aux deux types ; c'est le seul partage.
    assert elastomere & mousses == {"law62"}
    assert not (explosifs & (elastomere | metal | mousses | fluides | multi))
    # Sans type (ancienne bibliothèque), aucun filtrage.
    assert len(SCHEMA.modeles_du_genre("loi", "")) == len(
        elastomere | metal | mousses | explosifs | fluides | multi)


def test_groupes_filtres_par_type():
    noms = {g.nom for g in SCHEMA.groupes_du_type("elastomere")}
    assert "elastomere" in noms and "general" in noms      # général : commun
    assert "johnson_cook" not in noms and "law36" not in noms


def test_loi_sans_type_refusee():
    brut = copy.deepcopy(SCHEMA_BRUT)
    del brut["modeles"]["law36"]["type"]
    with pytest.raises(ErreurMateriaux, match="type"):
        rm.valider_schema(brut)


def test_type_de_groupe_inconnu_refuse():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["groupes"][1]["types"] = ["inexistant"]
    with pytest.raises(ErreurMateriaux, match="inexistant"):
        rm.valider_schema(brut)


def test_schema_sans_types_refuse():
    brut = copy.deepcopy(SCHEMA_BRUT)
    del brut["types"]
    with pytest.raises(ErreurMateriaux, match="type"):
        rm.valider_schema(brut)


def test_type_enregistre_et_relu(tmp_path):
    chemin = tmp_path / "b.json"
    m = caoutchouc()
    m.type = "elastomere"
    rm.enregistrer_bibliotheque([m], chemin)
    lus, _ = rm.charger_bibliotheque(SCHEMA, chemin)
    assert lus[0].type == "elastomere"


def test_type_inconnu_ramene_a_vide(tmp_path):
    """Un type retiré du schéma ne laisse pas un matériau avec un type fantôme."""
    chemin = tmp_path / "b.json"
    chemin.write_text(json.dumps({"format": 3, "materiaux": [
        {"nom": "X", "type": "type_retire_du_schema", "valeurs": {}}]}),
        encoding="utf-8")
    lus, _ = rm.charger_bibliotheque(SCHEMA, chemin)
    assert lus[0].type == ""


def test_loi_d_un_autre_type_refusee():
    m = caoutchouc()
    m.type = "elastomere"
    with pytest.raises(ErreurMateriaux, match="ne s'applique pas à ce type"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "elastique", MG_MM_S, 1)


def test_materiau_sans_type_accepte_toutes_les_lois():
    """M8 : une bibliothèque antérieure à la 0.3 reste utilisable telle quelle."""
    m = caoutchouc()
    assert m.type == ""
    rm.composer_insertion(SCHEMA, catalogue(), m, "mooney_rivlin", MG_MM_S, 1)


# =============================================================================
# 0.4 — mousses (LAW33, LAW35, LAW88) et lignes répétées
# =============================================================================

def mousse(**en_plus) -> Materiau:
    """Mousse d'essai. Valeurs fictives, ordres de grandeur d'une mousse souple."""
    valeurs = {
        "masse_volumique": Valeur(60, "kg/m3"),
        "l33_module_young": Valeur(2.0, "MPa"),
        "l33_a": Valeur(0.05, "MPa"), "l33_b": Valeur(0.02, "MPa"),
        "l33_c": Valeur(2, "-"),
        "l33_e1": Valeur(0.001, "MPa.s"), "l33_e2": Valeur(1.5, "MPa"),
        "l33_module_tangent": Valeur(0.5, "MPa"),
        "l33_eta_compression": Valeur(0.002, "MPa.s"),
        "l33_eta_cisaillement": Valeur(0.001, "MPa.s"),
        "l35_module_young": Valeur(2.0, "MPa"), "l35_nu": Valeur(0.05, "-"),
        "l35_pression_min": Valeur(-0.05, "MPa"),
        "l88_nu": Valeur(0.05, "-"), "l88_hysteresis": Valeur(0.5, "-"),
    }
    valeurs.update(en_plus)
    return Materiau(nom="Mousse essai", type="mousse", valeurs=valeurs, faisceaux={
        "l88_charge": [
            CourbeIndexee(Valeur(0, "1/s"), [(-0.9, -0.6), (0.0, 0.0)], "-", "MPa"),
            CourbeIndexee(Valeur(100, "1/s"), [(-0.9, -0.8), (0.0, 0.0)], "-", "MPa"),
        ]
    })


def test_type_mousse_et_ses_lois():
    noms = {m.nom for m in SCHEMA.modeles_du_genre("loi", "mousse")}
    assert noms == {"mousse_law33", "mousse_law33_visqueuse", "mousse_law35",
                    "mousse_law88", "law70", "law62"}
    groupes = {g.nom for g in SCHEMA.groupes_du_type("mousse")}
    assert "mousse_law33" in groupes and "elastomere" not in groupes


def test_viscosite_convertie():
    """Une viscosité (Pa.s) a la dimension masse/(longueur.temps)."""
    m = mousse()
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "mousse_law33_visqueuse",
                                MG_MM_S, 7)
    # En Mg-mm-s, 0,001 MPa.s vaut 0,001 dans l'unité du deck (MPa.s).
    assert lignes_de(ins.texte)[6][:20].strip() == "0.001"
    # En g-mm-ms, l'unité de contrainte est le MPa et le temps la ms :
    # 0,001 MPa.s = 1 MPa.ms.
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "mousse_law33_visqueuse",
                                systeme("g", "mm", "ms"), 7)
    assert lignes_de(ins.texte)[6][:20].strip() == "1."


def test_law33_sans_viscosite_n_ecrit_pas_la_ligne_visqueuse():
    """La ligne E1..eta n'est lue par le starter que si Ka = 1."""
    ins = rm.composer_insertion(SCHEMA, catalogue(), mousse(), "mousse_law33",
                                MG_MM_S, 7)
    lignes = lignes_de(ins.texte)
    assert lignes[0] == "/MAT/FOAM_PLAS/7"
    assert lignes[3][20:30].strip() == ""          # Ka laissé blanc
    assert len(lignes) == 6


def test_law33_visqueuse_ecrit_ka_et_la_ligne():
    ins = rm.composer_insertion(SCHEMA, catalogue(), mousse(), "mousse_law33_visqueuse",
                                MG_MM_S, 7)
    lignes = lignes_de(ins.texte)
    assert lignes[3][20:30].strip() == "1"
    assert len(lignes) == 7


def test_law35_ligne_de_pression_vide_si_coefficients_absents():
    ins = rm.composer_insertion(SCHEMA, catalogue(), mousse(), "mousse_law35",
                                MG_MM_S, 7)
    lignes = lignes_de(ins.texte)
    assert lignes[0] == "/MAT/FOAM_VISC/7"
    assert lignes[3][:20].strip() == "2."                 # E
    assert lignes[4][:60].strip() == ""                   # C1, C2, C3 vides
    assert lignes[4][80:100].strip() == "-0.05"           # Pmin
    assert len(lignes) == 8


def test_law88_une_ligne_par_courbe_de_charge():
    """0.4 : lignes répétées (CARD_LIST du .cfg), et non liste de cellules."""
    ins = rm.composer_insertion(SCHEMA, catalogue(), mousse(), "mousse_law88",
                                MG_MM_S, 7, id_premiere_courbe=900)
    lignes = lignes_de(ins.texte)
    assert lignes[0] == "/MAT/LAW88/7"
    assert lignes[3][70:80].strip() == "2"                # NL calculé
    assert lignes[5][:10].strip() == "900"                # 1re courbe de charge
    assert lignes[5][40:60].strip() == "0."               # sa vitesse
    assert lignes[6][:10].strip() == "901"
    assert lignes[6][40:60].strip() == "100."
    assert lignes[5][20:40].strip() == ""                 # facteur laissé vide
    assert ins.texte.count("/FUNCT/") == 2


def test_law88_commentaire_des_lignes_repetees_ecrit_une_fois():
    ins = rm.composer_insertion(SCHEMA, catalogue(), mousse(), "mousse_law88",
                                MG_MM_S, 7, id_premiere_courbe=900)
    assert ins.texte.count("#FCT_ID_LI") == 1


def test_law88_avec_courbe_de_decharge():
    m = mousse()
    m.courbes["l88_decharge"] = Courbe([(-0.9, -0.4), (0.0, 0.0)], "-", "MPa")
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "mousse_law88", MG_MM_S, 7,
                                id_premiere_courbe=900)
    lignes = lignes_de(ins.texte)
    # Les faisceaux sont numérotés avant les courbes isolées : la décharge est
    # donc la troisième fonction.
    assert lignes[4][:10].strip() == "902"
    assert ins.ids_courbes["l88_decharge"] == 902


def test_law88_une_seule_courbe_de_charge():
    """Cas limite : NL = 1, une seule ligne répétée."""
    m = mousse()
    m.faisceaux["l88_charge"] = m.faisceaux["l88_charge"][:1]
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "mousse_law88", MG_MM_S, 7,
                                id_premiere_courbe=900)
    lignes = lignes_de(ins.texte)
    assert lignes[3][70:80].strip() == "1"
    carte = lignes[:lignes.index("/FUNCT/900")]
    assert len(carte) == 8                          # une ligne répétée de moins


def test_mousse_refuse_une_loi_d_elastomere():
    with pytest.raises(ErreurMateriaux, match="ne s'applique pas à ce type"):
        rm.composer_insertion(SCHEMA, catalogue(), mousse(), "mooney_rivlin",
                              MG_MM_S, 7)


def test_law88_sans_courbes_refuse():
    m = mousse()
    m.faisceaux["l88_charge"] = []
    with pytest.raises(ErreurMateriaux, match="Courbes de charge"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "mousse_law88", MG_MM_S, 7)


# =============================================================================
# 0.5 du module (schéma 0.6) — LAW70, LAW62, séries, viscosités
# =============================================================================

KG_MM_MS = systeme("kg", "mm", "ms", origine="test")


def _courbe_mousse(vitesse: float) -> CourbeIndexee:
    """Courbe de charge fictive (plateau puis densification), points croissants."""
    return CourbeIndexee(Valeur(vitesse, "1/s"),
                         [(0.0, 0.0), (0.05, 0.2), (0.6, 0.4), (0.9, 5.0)], "-", "MPa")


def nez_sirx() -> Materiau:
    """Cas de test § 6.1 de la demande : mousse EVA du nez SIR-X (classeur Excel).

    Les valeurs scalaires sont celles du classeur ; les points des courbes sont
    fictifs (le test porte sur la carte, pas sur la forme des courbes).
    """
    return Materiau(
        nom="Mousse EVA nez SIR-X 269 kg/m3", type="mousse",
        valeurs={
            "masse_volumique": Valeur(269.479, "kg/m3"),
            "l70_e0": Valeur(4.09421, "MPa"), "l70_nu": Valeur(0, "-"),
            "l70_emax": Valeur(331.669, "MPa"), "l70_eps_max": Valeur(0.9, "-"),
            "l70_frequence_coupure": Valeur(10000, "Hz"), "l70_lissage": Valeur(1, "-"),
            "l70_iflag": Valeur(0, "-"), "l70_forme": Valeur(1, "-"),
            "l70_hysteresis": Valeur(1, "-"),
        },
        faisceaux={
            "l70_charge": [_courbe_mousse(v) for v in (0.04, 1, 100, 1000, 5000)],
            "l70_decharge": [_courbe_mousse(0.04)],
        },
    )


def avec_prony(m: Materiau) -> Materiau:
    """§ 6.3 : deux termes de Prony (valeurs de test, sans sens physique)."""
    m.series["vp_termes"] = [
        {"g": Valeur(2.0, "MPa"), "tau": Valeur(1e-5, "s")},
        {"g": Valeur(0.5, "MPa"), "tau": Valeur(1e-3, "s")},
    ]
    return m


def mousse_law62() -> Materiau:
    """§ 5.2 et 6.2 : exemple de la documentation, plus deux termes de Maxwell."""
    return Materiau(
        nom="Mousse LAW62 essai", type="mousse",
        valeurs={"masse_volumique": Valeur(1000, "kg/m3"),
                 "coefficient_poisson": Valeur(0.495, "-")},
        series={
            "l62_ogden": [
                {"mu": Valeur(2, "MPa"), "alpha": Valeur(2, "-"), "nu": Valeur(0.495, "-")},
                {"mu": Valeur(1, "MPa"), "alpha": Valeur(-2, "-"), "nu": Valeur(0.4, "-")},
            ],
            "l62_prony": [
                {"gamma": Valeur(0.2, "-"), "tau": Valeur(0.007, "s")},
                {"gamma": Valeur(0.3, "-"), "tau": Valeur(0.07, "s")},
            ],
        },
    )


def explosif_octol() -> Materiau:
    """OCTOL 72/25 (LAW97) d'essai, valeurs réalistes du guide Radioss.

    Volontairement incomplet : A4, A5, R4, R5, BL2..BL5 et RL5 restent vides,
    ce qui éprouve à la fois les champs facultatifs et les cellules blanches.
    """
    return Materiau(
        nom="OCTOL 72/25 essai", type="explosif",
        valeurs={
            "masse_volumique": Valeur(1821, "kg/m3"),
            "l97_rho_ref": Valeur(1821, "kg/m3"),
            "l97_p0": Valeur(0.1, "MPa"),
            "l97_psh": Valeur(-0.2, "MPa"),
            "l97_ibfrac": Valeur(2, "-"),
            "l97_d": Valeur(8538.1, "m/s"),
            "l97_pcj": Valeur(33.755, "GPa"),
            "l97_e0": Valeur(9.6034, "GPa"),
            "l97_omega": Valeur(0.30731, "-"),
            "l97_c": Valeur(1.04772, "GPa"),
            "l97_a1": Valeur(90.917, "GPa"),
            "l97_a2": Valeur(0.89469, "GPa"),
            "l97_a3": Valeur(0.081495, "GPa"),
            "l97_r1": Valeur(15.941, "-"),
            "l97_r2": Valeur(5.4178, "-"),
            "l97_r3": Valeur(2.1956, "-"),
            "l97_al1": Valeur(65.093, "-"),
            "l97_al2": Valeur(-179.81, "-"),
            "l97_al3": Valeur(156.04, "-"),
            "l97_al4": Valeur(0.78487, "-"),
            "l97_bl1": Valeur(0, "-"),
            "l97_rl1": Valeur(3.6906, "-"),
            "l97_rl2": Valeur(4.52693, "-"),
            "l97_rl3": Valeur(5.8014, "-"),
            "l97_rl4": Valeur(0.95864, "-"),
        },
    )


def bloc(texte: str, entete: str) -> list[str]:
    """Lignes de données de la carte qui commence par `entete`, jusqu'à la suivante."""
    suite = texte.split(entete + "\n", 1)[1]
    lignes = []
    for ligne in suite.split("\n"):
        if ligne.startswith("/"):
            break
        if not ligne.startswith("#"):
            lignes.append(ligne)
    return lignes


# --- schéma ------------------------------------------------------------------

def test_schema_06_connait_les_nouvelles_lois_et_viscosites():
    assert {"law70", "law62"} <= set(SCHEMA.modeles)
    assert SCHEMA.modeles["law62"].types == ("mousse", "elastomere")
    assert SCHEMA.modeles["law70"].types == ("mousse",)
    assert [m.nom for m in SCHEMA.modeles_du_genre("viscosite")] == [
        "visc_prony", "visc_lprony_long_terme", "visc_lprony_instantane"]
    assert SCHEMA.fonction.premier_id == 7001


def test_viscosite_jamais_proposee_pour_law42_ni_law62():
    """M10 : LAW42 et LAW62 ont leur propre Prony ; une /VISC le doublerait."""
    interdites = {"mooney_rivlin", "neo_hooke", "ogden", "law62"}
    for visc in SCHEMA.modeles_du_genre("viscosite"):
        assert not interdites & set(visc.lois_compatibles), visc.nom
        assert {"law70", "mousse_law88", "law69", "arruda_boyce"} == set(visc.lois_compatibles)


def test_chaque_serie_a_un_libelle_une_description_et_des_colonnes():
    for s in SCHEMA.series.values():
        assert s.libelle and s.description and s.colonnes, s.nom
        assert s.nombre_obligatoires >= 1, s.nom


def test_serie_colonne_obligatoire_apres_facultative_refusee():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["series"]["vp_termes"]["colonnes"].append({"nom": "x", "libelle": "x", "unite": "-"})
    with pytest.raises(ErreurMateriaux, match="obligatoires en premier"):
        rm.valider_schema(brut)


def test_serie_unite_inconnue_refusee():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["series"]["l62_ogden"]["colonnes"][0]["unite"] = "hPa"
    with pytest.raises(ErreurMateriaux, match="hPa"):
        rm.valider_schema(brut)


def test_source_colonne_inconnue_refusee():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["visc_prony"]["lignes"][1]["valeurs"]["Fporp1"] = "@inverse:beta"
    with pytest.raises(ErreurMateriaux, match="beta"):
        rm.valider_schema(brut)


def test_source_colonne_hors_ligne_repetee_sur_serie_refusee():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["visc_prony"]["lignes"][0]["valeurs"]["MAT_K"] = "@colonne:g"
    with pytest.raises(ErreurMateriaux, match="série"):
        rm.valider_schema(brut)


def test_liste_de_serie_sans_colonne_valide_refusee():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["law62"]["listes"][0]["colonne"] = "inexistante"
    with pytest.raises(ErreurMateriaux, match="inexistante"):
        rm.valider_schema(brut)


def test_liste_avec_faisceau_et_serie_refusee():
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["law62"]["listes"][0]["faisceau"] = "l36_courbes"
    with pytest.raises(ErreurMateriaux, match="OU"):
        rm.valider_schema(brut)


def test_ancienne_cle_type_toujours_acceptee():
    """Un schéma 0.5 (clé `type` chaîne) reste valide ; `types` en dérive."""
    brut = copy.deepcopy(SCHEMA_BRUT)
    del brut["modeles"]["law62"]["types"]
    brut["modeles"]["law62"]["type"] = "elastomere"
    assert rm.valider_schema(brut).modeles["law62"].types == ("elastomere",)


def test_premier_id_invalide_refuse():
    with pytest.raises(ErreurMateriaux, match="premier_id"):
        rm.valider_schema(schema_modifie(["fonction", "premier_id"], 0))


# --- bibliothèque : séries ---------------------------------------------------

def test_aller_retour_avec_series_format_4(tmp_path):
    chemin = tmp_path / "b.json"
    rm.enregistrer_bibliotheque([avec_prony(mousse_law62())], chemin)
    brut = json.loads(chemin.read_text(encoding="utf-8"))
    assert brut["format"] == 4
    lus, avert = rm.charger_bibliotheque(SCHEMA, chemin)
    assert avert == ""
    assert lus[0].series["l62_ogden"][1]["alpha"].valeur == -2
    assert lus[0].series["vp_termes"][0]["tau"].unite == "s"
    assert "k" not in lus[0].series["vp_termes"][0]         # colonne vide absente


def test_bibliotheque_format_3_sans_series_lisible(tmp_path):
    """Non-régression : une mousse créée avant l'évolution s'ouvre sans erreur."""
    chemin = tmp_path / "b.json"
    chemin.write_text(json.dumps({"format": 3, "materiaux": [
        {"nom": "Ancienne mousse", "type": "mousse",
         "valeurs": {"masse_volumique": {"valeur": 60, "unite": "kg/m3"}}}]}),
        encoding="utf-8")
    lus, avert = rm.charger_bibliotheque(SCHEMA, chemin)
    assert avert == "" and lus[0].series == {}
    assert "Module initial" in rm.manquants(SCHEMA, lus[0], SCHEMA.modeles["law70"])


def test_controler_serie():
    spec = SCHEMA.series["vp_termes"]
    assert rm.controler_serie(spec, [{"g": Valeur(1, "MPa"), "tau": Valeur(1, "s")}]) == ""
    assert "obligatoire" in rm.controler_serie(spec, [{"g": Valeur(1, "MPa")}])
    trop = [{"g": Valeur(1, "MPa"), "tau": Valeur(1, "s")}] * 101
    assert "101 termes" in rm.controler_serie(spec, trop)


# --- LAW70 : cas § 6.1 -------------------------------------------------------

def test_law70_nez_sirx_mg_mm_s():
    ins = rm.composer_insertion(SCHEMA, catalogue(), nez_sirx(), "law70", MG_MM_S, 7,
                                id_premiere_courbe=7001)
    lignes = bloc(ins.texte, "/MAT/LAW70/7")
    assert lignes[0].rstrip() == "Mousse EVA nez SIR-X 269 kg/m3"
    assert lignes[1][:20].strip() == "2.69479e-10"
    assert lignes[2][:20].strip() == "4.09421"                # E0
    assert lignes[2][20:40].strip() == "0."                   # NU
    assert lignes[2][40:60].strip() == "331.669"              # E_max
    assert lignes[2][60:80].strip() == "0.9"                  # EPS_max
    assert lignes[2][80:90].strip() == ""                     # Itens blanc = 0
    assert lignes[3][:20].strip() == "10000."                 # F_cut
    assert [lignes[3][a:b].strip() for a, b in ((20, 30), (30, 40), (40, 50), (50, 60))] \
        == ["1", "5", "1", "0"]                                # Ismooth, Nload, Nunload, Iflag
    assert lignes[3][60:80].strip() == "1." and lignes[3][80:100].strip() == "1."
    assert [l[:10].strip() for l in lignes[4:10]] == ["7001", "7002", "7003", "7004",
                                                      "7005", "7006"]
    assert [l[10:30].strip() for l in lignes[4:9]] == ["0.04", "1.", "100.", "1000.",
                                                       "5000."]
    assert all(l[30:50].strip() == "" for l in lignes[4:10])  # Fscale vides
    assert len(lignes) == 10
    assert ins.texte.count("/FUNCT/") == 6


def test_law70_conversion_kg_mm_ms():
    """§ 6.1 : E en GPa, vitesses et F_cut en 1/ms, Fscale vide (pas de double
    conversion : les ordonnées des /FUNCT sont converties à part)."""
    ins = rm.composer_insertion(SCHEMA, catalogue(), nez_sirx(), "law70", KG_MM_MS, 7,
                                id_premiere_courbe=7001)
    lignes = bloc(ins.texte, "/MAT/LAW70/7")
    assert lignes[1][:20].strip() == "2.69479e-07"
    assert lignes[2][:20].strip() == "0.00409421"
    assert lignes[2][40:60].strip() == "0.331669"
    assert lignes[3][:20].strip() == "10."
    assert [l[10:30].strip() for l in lignes[4:9]] == ["4e-05", "0.001", "0.1", "1.", "5."]
    assert all(l[30:50].strip() == "" for l in lignes[4:10])
    # Ordonnée de la /FUNCT : 5 MPa = 0,005 GPa.
    assert "0.005" in bloc(ins.texte, "/FUNCT/7001")[-1]


def test_law70_sans_decharge():
    """Cas limite : Nunload vide (= 0) et aucune ligne de décharge écrite."""
    m = nez_sirx()
    del m.faisceaux["l70_decharge"]
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "law70", MG_MM_S, 7,
                                id_premiere_courbe=7001)
    lignes = bloc(ins.texte, "/MAT/LAW70/7")
    assert lignes[3][40:50].strip() == ""
    assert len(lignes) == 9
    assert "Eps_._unload" not in ins.texte


def test_law70_sans_module_initial_non_proposee():
    m = nez_sirx()
    del m.valeurs["l70_e0"]
    assert rm.manquants(SCHEMA, m, SCHEMA.modeles["law70"]) == ["Module initial"]


def test_law70_iflag_non_admis_refuse():
    m = nez_sirx()
    m.valeurs["l70_iflag"] = Valeur(5, "-")
    with pytest.raises(ErreurMateriaux, match="admises"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law70", MG_MM_S, 7)


def test_law70_vitesses_de_decharge_contrôlees():
    """M7 s'applique au second faisceau aussi."""
    m = nez_sirx()
    m.faisceaux["l70_decharge"] = [_courbe_mousse(1), _courbe_mousse(1)]
    with pytest.raises(ErreurMateriaux, match="croissantes"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law70", MG_MM_S, 7)


def test_law70_refusee_pour_un_elastomere():
    m = nez_sirx()
    m.type = "elastomere"
    with pytest.raises(ErreurMateriaux, match="ne s'applique pas à ce type"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law70", MG_MM_S, 7)


# --- LAW62 : cas § 6.2 -------------------------------------------------------

def test_law62_exemple_de_la_documentation_sans_maxwell():
    """§ 5.2 : M = 0, les lignes gamma/tau n'existent pas, nu_i est écrite."""
    m = mousse_law62()
    del m.series["l62_prony"]
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "law62", MG_MM_S, 8)
    lignes = bloc(ins.texte, "/MAT/LAW62/8")
    assert lignes[1][:20].strip() == "1e-09"
    assert lignes[2][:20].strip() == "0.495"
    assert lignes[2][20:30].strip() == "2" and lignes[2][30:40].strip() == ""
    assert lignes[3] == "                  2.                  1."
    assert lignes[4] == "                  2.                 -2."
    assert lignes[5] == "               0.495                 0.4"
    assert len(lignes) == 6
    assert "gamma_i" not in ins.texte


def test_law62_avec_maxwell_ordre_des_listes_du_cfg():
    """§ 6.2 : listes dans l'ordre mu, alpha, gamma, tau, nu ; tau et mu_max convertis."""
    m = mousse_law62()
    m.valeurs["l62_mu_max"] = Valeur(10, "MPa.s")
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "law62", KG_MM_MS, 8)
    lignes = bloc(ins.texte, "/MAT/LAW62/8")
    assert lignes[2][30:40].strip() == "2"                    # M
    assert lignes[2][40:60].strip() == "10."                  # 10 MPa.s = 10 GPa.ms
    assert lignes[3] == "               0.002               0.001"   # mu en GPa
    assert lignes[5] == "                 0.2                 0.3"   # gamma
    assert lignes[6] == "                  7.                 70."   # tau en ms
    assert lignes[7] == "               0.495                 0.4"   # nu en dernier
    commentaires = [l for l in ins.texte.split("\n") if l.startswith("#")]
    assert [c.strip("# ") for c in commentaires[-5:]] == [
        "mu_i", "alpha_i", "gamma_i", "tetha_i", "nu_i"]


def test_law62_nu_i_vide_laisse_les_cellules_blanches():
    """M9 : une colonne facultative vide n'est pas remplacée par un zéro."""
    m = mousse_law62()
    for terme in m.series["l62_ogden"]:
        del terme["nu"]
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "law62", MG_MM_S, 8)
    assert bloc(ins.texte, "/MAT/LAW62/8")[-1].strip() == ""


def test_law62_six_termes_sur_deux_lignes():
    """Cas limite : six termes = une ligne de cinq valeurs puis une d'une."""
    m = mousse_law62()
    m.series["l62_ogden"] = [{"mu": Valeur(r + 1, "MPa"), "alpha": Valeur(2, "-")}
                             for r in range(6)]
    del m.series["l62_prony"]
    lignes = bloc(rm.composer_insertion(SCHEMA, catalogue(), m, "law62", MG_MM_S, 8).texte,
                  "/MAT/LAW62/8")
    assert lignes[3].split() == ["1.", "2.", "3.", "4.", "5."]
    assert lignes[4].split() == ["6."]


def test_law62_proposee_aux_elastomeres_aussi():
    m = mousse_law62()
    m.type = "elastomere"
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "law62", MG_MM_S, 8)
    assert ins.texte.startswith("/MAT/LAW62/8")


def test_law62_terme_incomplet_refuse():
    m = mousse_law62()
    del m.series["l62_ogden"][1]["alpha"]
    with pytest.raises(ErreurMateriaux, match="alpha_i"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law62", MG_MM_S, 8)


def test_law62_sans_termes_non_proposee():
    m = mousse_law62()
    del m.series["l62_ogden"]
    assert rm.manquants(SCHEMA, m, SCHEMA.modeles["law62"]) == [
        SCHEMA.series["l62_ogden"].libelle]


# --- LAW97 : explosif réactif (JWLB), schéma 0.9 ------------------------------

def test_schema_09_connait_law97():
    assert SCHEMA.modeles["law97"].types == ("explosif",)
    assert SCHEMA.modeles["law97"].obligatoires == ("masse_volumique",)
    # Lot 2a : le groupe LAW5 (JWL) suit le groupe LAW97 chez les explosifs.
    assert [g.nom for g in SCHEMA.groupes_du_type("explosif")] == ["general", "law97", "law5"]
    assert SCHEMA.modeles["law97"].alias == "LAW97"
    assert SCHEMA.modeles["law97"].entete == "/MAT/LAW97/{id}"


def test_law97_sans_viscosite_ni_rupture():
    """Pas de /VISC ni de /FAIL compatibles : le schéma n'en déclare aucune."""
    assert "law97" not in SCHEMA.modeles["biquad"].lois_compatibles
    for visc in SCHEMA.modeles_du_genre("viscosite"):
        assert "law97" not in visc.lois_compatibles
    with pytest.raises(ErreurMateriaux, match="ne s'applique pas"):
        rm.composer_insertion(SCHEMA, catalogue(), explosif_octol(), "law97",
                              MG_MM_S, 7, nom_rupture="biquad")
    with pytest.raises(ErreurMateriaux, match="ne s'applique pas"):
        rm.composer_insertion(SCHEMA, catalogue(), explosif_octol(), "law97",
                              MG_MM_S, 7, nom_viscosite="visc_prony")


def test_law97_minimal_densite_seule():
    """Seule la masse volumique est exigée ; les autres champs restent blancs."""
    m = Materiau(nom="Minimum", type="explosif",
                 valeurs={"masse_volumique": Valeur(1821, "kg/m3")})
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "law97", MG_MM_S, 7)
    lignes = bloc(ins.texte, "/MAT/LAW97/7")
    assert lignes[0].rstrip() == "Minimum"
    assert lignes[1][:20].strip() == "1.821e-09"
    assert lignes[1][20:40].strip() == ""          # RHO_O non demandé
    assert len(lignes) == 9
    assert all(not l.strip() for l in lignes[2:])
    assert "SUBOBJECT" not in ins.texte and "/HEAT" not in ins.texte


def test_law97_octol_complet_mg_mm_s():
    ins = rm.composer_insertion(SCHEMA, catalogue(), explosif_octol(), "law97",
                                MG_MM_S, 7)
    lignes = bloc(ins.texte, "/MAT/LAW97/7")
    assert lignes[0].rstrip() == "OCTOL 72/25 essai"
    assert lignes[1][:20].strip() == "1.821e-09"
    assert lignes[1][20:40].strip() == "1.821e-09"          # RHO_O
    assert lignes[2][:20].strip() == "0.1"
    assert lignes[2][20:40].strip() == "-0.2"
    assert lignes[2][90:100].strip() == "2"                 # IBFRAC
    assert lignes[3][:20].strip() == "8538100."             # D en mm/s
    assert lignes[3][20:40].strip() == "33755."             # PCJ en MPa
    assert lignes[3][40:60].strip() == "9603.4"             # E0 en MPa
    assert lignes[3][60:80].strip() == "0.30731"            # Omega
    assert lignes[3][80:100].strip() == "1047.72"           # C en MPa
    assert lignes[4][:60].split() == ["90917.", "894.69", "81.495"]
    assert lignes[4][60:].strip() == ""                     # A4, A5 vides
    assert lignes[5].split() == ["15.941", "5.4178", "2.1956"]
    assert lignes[6].split() == ["65.093", "-179.81", "156.04", "0.78487"]
    assert lignes[7].split() == ["0."]                      # zéro explicite écrit
    assert lignes[8].split() == ["3.6906", "4.52693", "5.8014", "0.95864"]
    assert len(lignes) == 9


def test_law97_conversion_kg_mm_ms():
    """kg-mm-ms : pression en GPa, vitesse en mm/ms (= m/s), RHO_O converti aussi."""
    ins = rm.composer_insertion(SCHEMA, catalogue(), explosif_octol(), "law97",
                                KG_MM_MS, 7)
    lignes = bloc(ins.texte, "/MAT/LAW97/7")
    assert lignes[1][:20].strip() == "1.821e-06"            # kg/mm3
    assert float(lignes[1][20:40]) == pytest.approx(1.821e-06)
    assert lignes[2][:20].strip() == "0.0001"               # 0,1 MPa en GPa
    assert float(lignes[3][:20]) == pytest.approx(8538.1)   # D en mm/ms (= m/s)
    assert float(lignes[3][20:40]) == pytest.approx(33.755)  # PCJ en GPa
    assert float(lignes[3][40:60]) == pytest.approx(9.6034)  # E0 en GPa
    assert lignes[3][60:80].strip() == "0.30731"
    assert float(lignes[4][:20]) == pytest.approx(90.917)   # A1 en GPa
    assert lignes[5][:20].strip() == "15.941"               # sans dimension


@pytest.mark.parametrize("valeur", [0, 1, 2])
def test_law97_ibfrac_admis(valeur):
    m = explosif_octol()
    m.valeurs["l97_ibfrac"] = Valeur(valeur, "-")
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "law97", MG_MM_S, 7)
    assert bloc(ins.texte, "/MAT/LAW97/7")[2][90:100].strip() == str(valeur)


def test_law97_ibfrac_non_admis_refuse():
    m = explosif_octol()
    m.valeurs["l97_ibfrac"] = Valeur(3, "-")
    with pytest.raises(ErreurMateriaux, match="admises"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law97", MG_MM_S, 7)


@pytest.mark.parametrize("rho", [0, -1])
def test_law97_densite_nulle_ou_negative_refusee(rho):
    """CHECK MAT_RHO > 0.0 : zéro et valeur négative sont refusés."""
    m = explosif_octol()
    m.valeurs["masse_volumique"] = Valeur(rho, "kg/m3")
    with pytest.raises(ErreurMateriaux, match="masse volumique"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law97", MG_MM_S, 7)


def test_law97_densite_obligatoire():
    m = explosif_octol()
    del m.valeurs["masse_volumique"]
    assert rm.manquants(SCHEMA, m, SCHEMA.modeles["law97"]) == [
        SCHEMA.parametres["masse_volumique"].libelle]
    with pytest.raises(ErreurMateriaux, match="obligatoires"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law97", MG_MM_S, 7)


def test_law97_refusee_pour_un_autre_type():
    m = explosif_octol()
    m.type = "mousse"
    with pytest.raises(ErreurMateriaux, match="ne s'applique pas à ce type"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law97", MG_MM_S, 7)
    with pytest.raises(ErreurMateriaux, match="ne s'applique pas à ce type"):
        rm.composer_insertion(SCHEMA, catalogue(), explosif_octol(), "elastique",
                              MG_MM_S, 7)


# --- viscosités : cas § 6.3 --------------------------------------------------

def test_visc_prony_sur_law70_juste_apres_le_mat():
    ins = rm.composer_insertion(SCHEMA, catalogue(), avec_prony(nez_sirx()), "law70",
                                MG_MM_S, 7, nom_viscosite="visc_prony",
                                id_premiere_courbe=7001)
    texte = ins.texte
    assert texte.index("/MAT/LAW70/7") < texte.index("/VISC/PRONY/7") < texte.index("/FUNCT/")
    lignes = bloc(texte, "/VISC/PRONY/7")
    assert lignes[0][:10].strip() == "2"                      # M
    assert lignes[0][10:20] == " " * 10                       # colonnes réservées
    assert lignes[0][20:40].strip() == ""                     # K_v blanc
    assert lignes[0][40:50].strip() == ""                     # Itab blanc = 0
    assert lignes[1][:20].strip() == "2."
    assert lignes[1][20:40].strip() == "100000."              # beta = 1/1e-5 s
    assert lignes[2][20:40].strip() == "1000."
    assert lignes[1][40:80].strip() == ""                     # K_i, beta_ki vides
    assert len(lignes) == 3


def test_visc_prony_conversion_kg_mm_ms():
    """§ 6.3 : G en GPa, beta en 1/ms (100 et 1)."""
    ins = rm.composer_insertion(SCHEMA, catalogue(), avec_prony(nez_sirx()), "law70",
                                KG_MM_MS, 7, nom_viscosite="visc_prony")
    lignes = bloc(ins.texte, "/VISC/PRONY/7")
    assert lignes[1][:40].split() == ["0.002", "100."]
    assert lignes[2][:40].split() == ["0.0005", "1."]


def test_visc_prony_tau_nul_refuse():
    m = avec_prony(nez_sirx())
    m.series["vp_termes"][0]["tau"] = Valeur(0, "s")
    with pytest.raises(ErreurMateriaux, match="inverse"):
        rm.composer_insertion(SCHEMA, catalogue(), m, "law70", MG_MM_S, 7,
                              nom_viscosite="visc_prony")


def test_visc_prony_avec_terme_volumique():
    m = avec_prony(nez_sirx())
    m.series["vp_termes"][0].update(k=Valeur(1.0, "MPa"), tau_k=Valeur(1e-4, "s"))
    lignes = bloc(rm.composer_insertion(SCHEMA, catalogue(), m, "law70", MG_MM_S, 7,
                                        nom_viscosite="visc_prony").texte, "/VISC/PRONY/7")
    assert lignes[1][40:80].split() == ["1.", "10000."]


def test_visc_lprony_sur_law92():
    """§ 6.3 : M = 1, Form = 2, flag_visc = 1, gamma = 0,5, tau = 1e-4 s = 0,1 ms."""
    m = caoutchouc(ab_mu=Valeur(0.9, "MPa"), ab_lambda_m=Valeur(4, "-"),
                   vl_flag_visc=Valeur(1, "-"))
    m.series["vl_termes"] = [{"gamma": Valeur(0.5, "-"), "tau": Valeur(1e-4, "s")}]
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "arruda_boyce", KG_MM_MS, 4,
                                nom_viscosite="visc_lprony_instantane")
    lignes = bloc(ins.texte, "/VISC/LPRONY/4")
    assert lignes[0] == "         1         2         1"
    assert lignes[1].split() == ["0.5", "0.1"]


def test_visc_lprony_long_terme_ecrit_form_1():
    m = caoutchouc(ab_mu=Valeur(0.9, "MPa"), ab_lambda_m=Valeur(4, "-"))
    m.series["vl_termes"] = [{"gamma": Valeur(0.5, "-"), "tau": Valeur(1e-4, "s")}]
    ins = rm.composer_insertion(SCHEMA, catalogue(), m, "arruda_boyce", MG_MM_S, 4,
                                nom_viscosite="visc_lprony_long_terme")
    assert bloc(ins.texte, "/VISC/LPRONY/4")[0][10:20].strip() == "1"


@pytest.mark.parametrize("loi", ["ogden", "mooney_rivlin", "law62"])
def test_visc_refusee_pour_les_lois_a_prony_propre(loi):
    """§ 6.3 « Refus » : pas de /VISC pour LAW42 ni LAW62 (M10)."""
    m = avec_prony(mousse_law62())
    m.type = ""
    m.valeurs.update(mr_c10=Valeur(0.8, "MPa"), og_mu1=Valeur(1.6, "MPa"),
                     og_alpha1=Valeur(2, "-"))
    with pytest.raises(ErreurMateriaux, match="ne s'applique pas"):
        rm.composer_insertion(SCHEMA, catalogue(), m, loi, MG_MM_S, 1,
                              nom_viscosite="visc_prony")


def test_visc_sans_termes_refusee():
    with pytest.raises(ErreurMateriaux, match="non renseignés"):
        rm.composer_insertion(SCHEMA, catalogue(), nez_sirx(), "law70", MG_MM_S, 7,
                              nom_viscosite="visc_prony")


def test_visc_famille_inconnue_trouvee_par_alias():
    """Repli de `_carte` : carte rangée dans une autre famille que celle du schéma."""
    ins = rm.composer_insertion(SCHEMA, catalogue(famille_visc="VISC"), avec_prony(nez_sirx()),
                                "law70", MG_MM_S, 7, nom_viscosite="visc_prony")
    assert "/VISC/PRONY/7" in ins.texte


def test_visc_et_rupture_ensemble_dans_l_ordre():
    """/MAT, /VISC, /FAIL : vérifié sur une loi qui accepte les deux, fabriquée ici."""
    brut = copy.deepcopy(SCHEMA_BRUT)
    brut["modeles"]["visc_prony"]["lois_compatibles"].append("law36")
    schema = rm.valider_schema(brut)
    m = avec_prony(acier_tabule())
    ins = rm.composer_insertion(schema, catalogue(), m, "law36", MG_MM_S, 3,
                                nom_rupture="biquad", nom_viscosite="visc_prony")
    t = ins.texte
    assert t.index("/MAT/PLAS_TAB/3") < t.index("/VISC/PRONY/3") < t.index("/FAIL/BIQUAD/3")


# =============================================================================
# Échange avec d'autres fichiers : export, lecture, fusion (M1, M11) — 0.7
# =============================================================================
#
# Aucun de ces tests ne lit ni n'écrit le `rad_materiaux.json` du dossier :
# chaque fichier est créé dans tmp_path. Le refus d'écrire sur la bibliothèque
# PAR DÉFAUT est vérifié sans y toucher : l'exception part avant toute écriture.

def _ecrire(chemin: Path, contenu) -> Path:
    """Écrit un fichier d'échange brut (dict ou texte) pour un test."""
    texte = contenu if isinstance(contenu, str) else json.dumps(contenu, ensure_ascii=False)
    chemin.write_text(texte, encoding="utf-8")
    return chemin


def test_export_puis_lecture_aller_retour(tmp_path):
    """Un export relu donne les mêmes matériaux : valeurs, faisceaux et séries."""
    materiaux = [avec_prony(nez_sirx()), mousse_law62()]
    chemin = tmp_path / "echange.json"
    rm.exporter(materiaux, chemin, chemin_bibliotheque=tmp_path / "rad_materiaux.json")
    echange = rm.lire_echange(SCHEMA, chemin)
    assert echange.materiaux == materiaux
    assert echange.illisibles == 0 and echange.avertissement == ""
    assert json.loads(chemin.read_text(encoding="utf-8"))["format"] == rm.FORMAT_BIBLIOTHEQUE


def test_export_a_le_format_de_la_bibliotheque(tmp_path):
    """Un export se lit aussi comme une bibliothèque : il n'y a qu'un format."""
    chemin = tmp_path / "echange.json"
    rm.exporter([mousse_law62()], chemin)
    relus, avertissement = rm.charger_bibliotheque(SCHEMA, chemin)
    assert relus == [mousse_law62()] and avertissement == ""


def test_export_refuse_sur_la_bibliotheque_en_service(tmp_path):
    """M1 : un export mal dirigé ne remplace pas la bibliothèque par un extrait."""
    bibliotheque = tmp_path / "rad_materiaux.json"
    rm.enregistrer_bibliotheque([acier(), mousse_law62()], bibliotheque)
    avant = bibliotheque.read_bytes()
    with pytest.raises(ErreurMateriaux, match="bibliothèque de matériaux"):
        rm.exporter([acier()], bibliotheque, chemin_bibliotheque=bibliotheque)
    assert bibliotheque.read_bytes() == avant


def test_export_refuse_sur_la_bibliotheque_par_defaut_meme_casse_differente():
    """Cas limite : chemin par défaut écrit avec une autre casse (Windows)."""
    defaut = rm.chemin_bibliotheque_par_defaut()
    autre_casse = defaut.with_name(defaut.name.upper())
    assert rm.est_la_bibliotheque(autre_casse)
    with pytest.raises(ErreurMateriaux, match="Export refusé"):
        rm.exporter([acier()], autre_casse)


def test_export_vide_refuse(tmp_path):
    with pytest.raises(ErreurMateriaux, match="rien à exporter"):
        rm.exporter([], tmp_path / "vide.json")
    assert not (tmp_path / "vide.json").exists()


def test_lecture_ne_modifie_pas_la_source(tmp_path):
    """M11 : le fichier importé est seulement lu, même s'il est au format 1."""
    chemin = _ecrire(tmp_path / "ancien.json", {"format": 1, "materiaux": [
        {"nom": "Ancien", "valeurs": {"module_young": {"valeur": 210, "unite": "GPa"}}}]})
    avant = chemin.read_bytes()
    echange = rm.lire_echange(SCHEMA, chemin)
    assert [m.nom for m in echange.materiaux] == ["Ancien"]
    assert chemin.read_bytes() == avant


@pytest.mark.parametrize("contenu, motif", [
    ("{pas du json", "JSON valide"),
    ('{"contacts": []}', "liste « materiaux »"),
    ("[1, 2]", "liste « materiaux »"),
    ('{"materiaux": {"a": 1}}', "n'est pas une liste"),
])
def test_lecture_fichier_d_une_autre_forme_refusee(tmp_path, contenu, motif):
    """Un fichier de recettes de contact, par exemple, est refusé en le disant."""
    chemin = _ecrire(tmp_path / "autre.json", contenu)
    with pytest.raises(ErreurMateriaux, match=motif):
        rm.lire_echange(SCHEMA, chemin)


def test_lecture_fichier_absent(tmp_path):
    with pytest.raises(ErreurMateriaux, match="impossible"):
        rm.lire_echange(SCHEMA, tmp_path / "absent.json")


def test_lecture_unites_converties_ou_retirees(tmp_path):
    """M3 : valeur convertie si l'unité est connue, RETIRÉE et signalée si elle
    est inconnue ou d'une autre dimension — jamais réinterprétée."""
    chemin = _ecrire(tmp_path / "unites.json", {"format": 4, "materiaux": [{
        "nom": "Mixte",
        "valeurs": {
            "module_young": {"valeur": 210000, "unite": "MPa"},   # convertie
            "jct_limite_elastique": {"valeur": 350, "unite": "psi?"},  # inconnue
            "masse_volumique": {"valeur": 7.8, "unite": "MPa"},    # dimension fausse
        },
    }]})
    echange = rm.lire_echange(SCHEMA, chemin)
    m = echange.materiaux[0]
    unite_e = SCHEMA.parametres["module_young"].unite
    assert m.valeurs["module_young"].unite == unite_e
    assert rm.valeur_dans_unite(SCHEMA, m.valeurs["module_young"], "MPa") == pytest.approx(210000)
    assert "jct_limite_elastique" not in m.valeurs and "masse_volumique" not in m.valeurs
    assert len(echange.retraits) == 2
    assert "psi?" in echange.avertissement and "M3" in echange.avertissement


def test_lecture_cellule_de_serie_d_unite_fausse_retiree(tmp_path):
    """M3 étendu aux séries (0.6) : la cellule fautive part, le terme reste à
    sa place (M9 : rien n'est réordonné)."""
    chemin = _ecrire(tmp_path / "serie.json", {"format": 4, "materiaux": [{
        "nom": "Prony faux", "series": {"vp_termes": [
            {"g": {"valeur": 2.0, "unite": "MPa"}, "tau": {"valeur": 1e-5, "unite": "s"}},
            {"g": {"valeur": 0.5, "unite": "m"}, "tau": {"valeur": 1e-3, "unite": "s"}},
        ]}}]})
    echange = rm.lire_echange(SCHEMA, chemin)
    termes = echange.materiaux[0].series["vp_termes"]
    assert len(termes) == 2
    assert "g" in termes[0] and "g" not in termes[1] and "tau" in termes[1]
    assert len(echange.retraits) == 1 and "terme 2" in echange.retraits[0]


def test_lecture_elements_inconnus_conserves(tmp_path):
    """M6 : paramètre et série inconnus du schéma local gardés tels quels, et
    réexportés à l'identique."""
    chemin = _ecrire(tmp_path / "futur.json", {"format": 9, "materiaux": [{
        "nom": "Futur",
        "valeurs": {"parametre_futur": {"valeur": 3.5, "unite": "unite_futur"}},
        "series": {"serie_future": [{"a": {"valeur": 1.0, "unite": "zz"}}]},
    }]})
    echange = rm.lire_echange(SCHEMA, chemin)
    m = echange.materiaux[0]
    assert m.valeurs["parametre_futur"] == Valeur(3.5, "unite_futur")
    assert m.series["serie_future"] == [{"a": Valeur(1.0, "zz")}]
    assert echange.retraits == []
    assert "format 9" in echange.avertissement
    rm.exporter([m], tmp_path / "re.json")
    assert rm.lire_echange(SCHEMA, tmp_path / "re.json").materiaux == [m]


def test_lecture_entree_abimee_comptee(tmp_path):
    chemin = _ecrire(tmp_path / "abime.json", {"materiaux": [
        {"nom": "Bon"}, {"sans_nom": True}, "pas un objet",
        {"nom": "Nombre illisible", "valeurs": {"module_young": {"valeur": "x", "unite": "MPa"}}},
    ]})
    echange = rm.lire_echange(SCHEMA, chemin)
    assert [m.nom for m in echange.materiaux] == ["Bon"]
    assert echange.illisibles == 3 and "3 matériau(x) illisible(s)" in echange.avertissement


def test_nom_importe():
    assert rm.nom_importe("Acier", {"Acier"}) == "Acier (importé)"
    assert rm.nom_importe("Acier", {"Acier", "Acier (importé)"}) == "Acier (importé 2)"


def test_plan_par_defaut_ne_remplace_jamais():
    """M11 : nom libre -> ajouter ; nom pris ou doublon -> renommer."""
    existants = [acier()]
    arrivees = [acier(), mousse_law62(), mousse_law62()]
    plan = rm.planifier_import(existants, arrivees)
    assert [(l.etat, l.action) for l in plan] == [
        (rm.ETAT_NOM_PRIS, rm.IMPORT_RENOMMER),
        (rm.ETAT_NOUVEAU, rm.IMPORT_AJOUTER),
        (rm.ETAT_DOUBLON, rm.IMPORT_RENOMMER),
    ]
    assert all(l.action != rm.IMPORT_REMPLACER for l in plan)
    assert rm.IMPORT_REMPLACER in rm.actions_possibles(rm.ETAT_NOM_PRIS)
    assert rm.IMPORT_REMPLACER not in rm.actions_possibles(rm.ETAT_DOUBLON)
    assert rm.IMPORT_REMPLACER not in rm.actions_possibles(rm.ETAT_NOUVEAU)


def test_appliquer_import_par_defaut(tmp_path):
    """Plan par défaut : rien d'écrasé, deux renommages distincts, liste
    d'origine intacte, copies indépendantes."""
    existants = [acier()]
    arrivees = [acier(), acier()]
    arrivees[0].description = "venu du fichier"
    resultat = rm.appliquer_import(existants, rm.planifier_import(existants, arrivees))
    noms = [m.nom for m in resultat.materiaux]
    assert noms == sorted(noms, key=str.lower)
    assert set(noms) == {acier().nom, f"{acier().nom} (importé)", f"{acier().nom} (importé 2)"}
    origine = next(m for m in resultat.materiaux if m.nom == acier().nom)
    assert origine.description == acier().description          # pas écrasé
    assert existants == [acier()]                                # liste intacte
    assert resultat.renommes[0] == (acier().nom, f"{acier().nom} (importé)")
    arrivees[0].valeurs.clear()                                  # copie indépendante
    assert any(m.valeurs for m in resultat.materiaux if m.nom.endswith("(importé)"))


def test_appliquer_import_remplacement_explicite():
    existants = [acier(), mousse_law62()]
    nouveau = acier()
    nouveau.description = "nouvelle version"
    plan = rm.planifier_import(existants, [nouveau])
    plan[0].action = rm.IMPORT_REMPLACER
    resultat = rm.appliquer_import(existants, plan)
    assert len(resultat.materiaux) == 2 and resultat.remplaces == [acier().nom]
    assert next(m for m in resultat.materiaux if m.nom == acier().nom).description == \
        "nouvelle version"


@pytest.mark.parametrize("etat_arrivee, action", [
    ("libre", rm.IMPORT_REMPLACER),       # rien à remplacer
    ("pris", rm.IMPORT_AJOUTER),          # ajout sous un nom pris
    ("libre", "fusionner"),               # action inconnue
])
def test_appliquer_import_appelant_fautif_refuse(etat_arrivee, action):
    """Cas limites : ce que l'éditeur ne propose pas est refusé, pas deviné."""
    arrivee = acier() if etat_arrivee == "pris" else mousse_law62()
    plan = [rm.LigneImport(materiau=arrivee, etat="", action=action)]
    with pytest.raises(ErreurMateriaux):
        rm.appliquer_import([acier()], plan)


def test_double_remplacement_du_meme_nom_refuse():
    """Deux lignes du fichier qui remplaceraient le même existant : la seconde
    effacerait la première sans le dire."""
    plan = rm.planifier_import([acier()], [acier(), acier()])
    for ligne in plan:
        ligne.action = rm.IMPORT_REMPLACER
    with pytest.raises(ErreurMateriaux, match="déjà été remplacé"):
        rm.appliquer_import([acier()], plan)


def test_import_tout_ignore():
    plan = rm.planifier_import([], [acier()])
    plan[0].action = rm.IMPORT_IGNORER
    resultat = rm.appliquer_import([], plan)
    assert resultat.materiaux == [] and resultat.ignores == 1


def test_exemples_du_document_de_format_importables(tmp_path):
    """Chaque bloc JSON complet de rad_materiaux_format.md se lit sans réserve :
    le document ne peut pas dériver du code sans qu'un test le dise."""
    import re
    document = ICI / "rad_materiaux_format.md"
    if not document.is_file():
        pytest.skip("rad_materiaux_format.md absent du dossier")
    blocs = re.findall(r"```json\n(.*?)```", document.read_text(encoding="utf-8"), re.S)
    # Un exemple « complet » est un fichier entier, sans points de suspension :
    # les schémas d'explication (« { ... } ») sont exclus.
    complets = [b for b in blocs if '"materiaux"' in b and "..." not in b]
    assert complets, "aucun exemple complet dans le document"
    for rang, texte in enumerate(complets):
        chemin = _ecrire(tmp_path / f"exemple_{rang}.json", texte)
        echange = rm.lire_echange(SCHEMA, chemin)
        assert echange.materiaux and echange.avertissement == ""
        attendu = mousse_law62()
        attendu.description = echange.materiaux[0].description
        assert echange.materiaux[0] == attendu
