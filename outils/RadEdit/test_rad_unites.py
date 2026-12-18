"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_unites.py
================================================================================

Ce qui est protégé en priorité :
  - la règle des codes d'unités, qui doit être celle du starter (U2) : un code
    mal interprété fausse toutes les valeurs insérées sans aucun message ;
  - le refus de supposer des unités (U3) ;
  - la lecture de /BEGIN sur les formes relevées dans les 81 decks _0000.rad
    de qa-tests/miniqa d'OpenRADIOSS : codes alignés à droite, facteurs
    numériques (« 1 », « 1.D0 » décalé), commentaires intercalés, /BEGIN sans
    ligne d'unités. Les lignes ci-dessous reproduisent ces formes ; ce ne sont
    pas des copies des decks (licence CC BY-NC).

Le catalogue est construit à la main avec le gabarit réel de CARDS/begin.cfg
(radioss2021 et suivantes) : aucun test ne dépend d'une installation.
================================================================================
"""

from __future__ import annotations

# Version de ce fichier de tests : celle du module qu'il protège.
__version__ = "0.2"  # 0.2 (2026-12-18) : imports vers radcoeur, chantier R

import pytest

from radcoeur.rad_cartes import Carte, Catalogue, Gabarit, analyser_format, nommer_champs
from radcoeur.rad_unites import (
    ErreurUnites,
    convertir,
    facteur_code,
    formater_nombre,
    lire_begin,
    systeme,
)


def catalogue_begin() -> Catalogue:
    """Catalogue ne contenant que /BEGIN, avec ses quatre gabarits réels."""
    def g(fmt, noms):
        return Gabarit(format=fmt, champs=nommer_champs(analyser_format(fmt), noms))

    carte = Carte(
        cle="BEGIN", alias=("BEGIN",), famille="CARDS",
        gabarits=(
            g("%-100s", ["RUNNAME"]),
            g("%10d", ["INVERS"]),
            g("%20s%20s%20s", ["mass_inputunit_code", "length_inputunit_code",
                               "time_inputunit_code"]),
            g("%20s%20s%20s", ["mass_workunit_code", "length_workunit_code",
                               "time_workunit_code"]),
        ),
    )
    catalogue = Catalogue(version="radioss2026", racine=None)
    catalogue.cartes["BEGIN"] = carte
    catalogue._par_alias["BEGIN"] = carte
    catalogue._par_famille[("CARDS", "BEGIN")] = carte
    return catalogue


# =============================================================================
# Codes d'unités — règle de unit_code.F
# =============================================================================

@pytest.mark.parametrize("code, grandeur, attendu", [
    ("kg", "masse", 1.0),
    ("g", "masse", 1e-3),
    ("Mg", "masse", 1e3),          # la « tonne » des decks en mm
    ("mm", "longueur", 1e-3),
    ("m", "longueur", 1.0),
    ("ms", "temps", 1e-3),
    ("s", "temps", 1.0),
    ("mus", "temps", 1e-6),
    ("us", "temps", 1e-6),
    ("µs", "temps", 1e-6),         # convertie en « mus » comme dans le starter
    ("dam", "longueur", 10.0),     # préfixe de deux lettres
])
def test_codes_du_starter(code, grandeur, attendu):
    assert facteur_code(code, grandeur) == pytest.approx(attendu)


@pytest.mark.parametrize("code, attendu", [("1", 1.0), ("1.D0", 1.0), ("1.0", 1.0),
                                           ("1000.", 1000.0), ("1E-3", 1e-3)])
def test_facteurs_numeriques(code, attendu):
    """Un nombre est un facteur direct vers le SI (masse en kg)."""
    assert facteur_code(code, "masse") == pytest.approx(attendu)


@pytest.mark.parametrize("code, grandeur", [
    ("t", "masse"),        # la tonne n'est pas acceptée par le starter
    ("kg", "longueur"),    # base qui ne correspond pas à la grandeur
    ("xm", "longueur"),    # préfixe inconnu
    ("mmm", "longueur"),   # « mm » n'est pas un préfixe
    ("kgs", "masse"),      # plus de trois caractères utiles / base fausse
    ("", "temps"),         # U3 : jamais d'unité par défaut
    ("0", "temps"),        # facteur nul
])
def test_codes_refuses(code, grandeur):
    with pytest.raises(ErreurUnites):
        facteur_code(code, grandeur)


# =============================================================================
# Conversion
# =============================================================================

def test_pression_en_mg_mm_s():
    """210 GPa dans un deck Mg-mm-s : 210000 (MPa)."""
    s = systeme("Mg", "mm", "s")
    assert convertir(210, 1e9, (1, -1, -2), s) == pytest.approx(210000.0)


def test_pression_en_g_mm_ms_vaut_aussi_des_mpa():
    """Système g-mm-ms, courant dans les decks d'essai : l'unité de pression
    est le MPa, comme en Mg-mm-s."""
    s = systeme("g", "mm", "ms")
    assert convertir(210, 1e9, (1, -1, -2), s) == pytest.approx(210000.0)


def test_masse_volumique():
    s = systeme("Mg", "mm", "s")
    assert convertir(7850, 1.0, (1, -3, 0), s) == pytest.approx(7.85e-9)
    s = systeme("g", "mm", "ms")
    assert convertir(7850, 1.0, (1, -3, 0), s) == pytest.approx(7.85e-3)


def test_vitesse_de_deformation_en_millisecondes():
    """Piège classique : C de Cowper-Symonds = 40 /s vaut 0,04 /ms."""
    s = systeme("kg", "mm", "ms")
    assert convertir(40, 1.0, (0, 0, -1), s) == pytest.approx(0.04)


def test_sans_dimension_inchange():
    s = systeme("g", "mm", "ms")
    assert convertir(0.3, 1.0, (0, 0, 0), s) == 0.3


# =============================================================================
# Formatage
# =============================================================================

def test_formatage_efface_le_bruit_de_conversion():
    """7850 kg/m3 en Mg/mm3 donne 7.850000000000001e-09 en flottant."""
    s = systeme("Mg", "mm", "s")
    brut = convertir(7850, 1.0, (1, -3, 0), s)
    assert formater_nombre(brut, "reel", 20, "RHO") == "7.85e-09"


def test_reel_entier_porte_un_point():
    assert formater_nombre(210000.0, "reel", 20, "E") == "210000."


def test_entier():
    assert formater_nombre(2.0, "entier", 10, "Iflag") == "2"


def test_entier_non_entier_refuse():
    with pytest.raises(ErreurUnites, match="entier"):
        formater_nombre(2.5, "entier", 10, "Iflag")


def test_pas_de_troncature():
    """U5 : une valeur trop longue pour son champ est refusée, pas coupée."""
    with pytest.raises(ErreurUnites, match="largeur"):
        formater_nombre(1.23456789012e-300, "reel", 10, "X")


def test_valeur_non_finie_refusee():
    with pytest.raises(ErreurUnites):
        formater_nombre(float("inf"), "reel", 20, "X")


# =============================================================================
# Lecture de /BEGIN
# =============================================================================

def deck(*lignes_begin: str) -> str:
    return "#RADIOSS STARTER\n/BEGIN\n" + "\n".join(lignes_begin) + "\n/NODE\n  1\n/END\n"


def test_begin_codes_alignes_a_droite():
    texte = deck(
        "essai",
        "      2026         0",
        "                  Mg                  mm                   s",
        "                  Mg                  mm                   s",
    )
    s = lire_begin(texte, catalogue_begin())
    assert (s.masse, s.longueur, s.temps) == ("Mg", "mm", "s")
    assert s.origine == "/BEGIN, ligne 5"


def test_begin_avec_commentaires_intercales():
    """Les lignes « # » ne comptent pas, comme pour le starter."""
    texte = deck(
        "#-  titre",
        "essai",
        "#     Invers      Irun",
        "      2019         0",
        "#                  Input_mass_unit           Input_length_unit",
        "                   g                  mm                  ms",
        "                   g                  mm                  ms",
    )
    s = lire_begin(texte, catalogue_begin())
    assert s.libelle == "g  mm  ms"


def test_begin_facteurs_numeriques_decales():
    """Forme réelle : « 1.D0 » décalé de quatre colonnes, lu par colonnes."""
    texte = deck(
        "essai",
        "       100         0",
        "    1.D0                1.D0                1.D0",
        "    1.D0                1.D0                1.D0",
    )
    s = lire_begin(texte, catalogue_begin())
    assert s.facteur((1, -1, -2)) == pytest.approx(1.0)


def test_begin_crlf():
    """Un deck Windows : les \\r de fin de ligne ne doivent pas gêner."""
    texte = deck("essai", "      2026         0",
                 "                  kg                  mm                  ms",
                 "                  kg                  mm                  ms"
                 ).replace("\n", "\r\n")
    assert lire_begin(texte, catalogue_begin()).temps == "ms"


def test_begin_sans_ligne_d_unites_refuse():
    """Forme réelle : deux decks du corpus n'ont que titre et version."""
    texte = deck("essai", "      2019         0")
    with pytest.raises(ErreurUnites, match="ne déclare pas"):
        lire_begin(texte, catalogue_begin())


def test_fichier_sans_begin_refuse():
    """Cas d'un fichier inclus : pas de /BEGIN, pas de supposition (U3)."""
    with pytest.raises(ErreurUnites, match="Aucune carte /BEGIN"):
        lire_begin("/MAT/LAW1/1\nacier\n", catalogue_begin())


def test_begin_champ_vide_refuse():
    texte = deck("essai", "      2026         0",
                 "                  Mg                                       s",
                 "                  Mg                  mm                   s")
    with pytest.raises(ErreurUnites, match="ligne 5"):
        lire_begin(texte, catalogue_begin())


def test_begin_non_decrit_par_le_catalogue_refuse():
    """Cas limite : catalogue sans /BEGIN -> refus, pas de colonnes supposées."""
    vide = Catalogue(version="radioss2026", racine=None)
    with pytest.raises(ErreurUnites, match="catalogue"):
        lire_begin(deck("x", "1", "kg mm s"), vide)
