# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_jeux_essai.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 3.0 (2026-12-25 : ancienne étude exemple retirée ; le fichier s'appelait test_hub_etude_exemple.py) ; 2.2 (2026-12-22) : dernière version avec l'étude « Etude 1 »
================================================================================

ROLE DU MODULE
--------------
Tests de DONNÉES : ils cassent si quelqu'un déplace, renomme ou « nettoie »
les jeux d'essai réels de `jeux_essai/`, ou si le .ini livré ne classe plus les
fichiers que produit une vraie chaîne PrePoMax → OpenRADIOSS.

Les études livrées sont celles de `exemples/Demonstrations` : elles sont
vérifiées par test_hub_demonstrations.py, pas ici.

Le format des listings OpenRADIOSS change d'une version à l'autre : on ne
modifie jamais un jeu d'essai, une nouvelle version donne de NOUVEAUX fichiers.

INVARIANTS PROTÉGÉS
-------------------
  X1. Avec le hub_config.ini livré, chaque nom de fichier réel tombe dans
      l'étape attendue (même règle d'ordre que I5 : une règle large ajoutée
      plus tôt avalerait ces fichiers sans message).
  X2. `exemples/` contient les démonstrations, et rien n'y est posé hors d'un
      projet. Un projet créé là par l'utilisateur ne gêne pas.
  X3. Les jeux d'essai figés gardent leurs fins de ligne CRLF d'origine
      (sinon Git les aurait convertis : voir .gitattributes).
  (X4, modèle de courbes de l'ancien exemple, a disparu avec lui.)

LANCEMENT
---------
    python -m pytest tests/test_hub_jeux_essai.py -v
================================================================================
"""

from __future__ import annotations

from pathlib import Path

import pytest

from coeur import hub_core
from coeur.hub_core import ETAPE_NON_CLASSE, charger_configuration, scanner

__version__ = "3.0"

RACINE_DEPOT = Path(__file__).resolve().parents[1]
INI = RACINE_DEPOT / "hub_config.ini"
EXEMPLES = RACINE_DEPOT / "exemples"
JEUX = RACINE_DEPOT / "jeux_essai"

# Noms réels de l'ancienne étude exemple (PrePoMax 3.0, OpenRADIOSS 2025) :
# (sous-dossier, nom, étape attendue).
FICHIERS_REELS = [
    ("geometrie", "bille_caoutchouc.step", "geometrie_cao"),
    ("modele", "bille.pmx", "modele"),
    ("modele", "bille.inp", "entree_inp"),
    ("modele", "bille_0000.rad", "starter"),
    ("modele", "bille_0001.rad", "moteur"),
    ("modele", "bille_0000.out", "listing_starter"),
    ("modele", "bille_0001.out", "listing_moteur"),
    ("modele", "billeT01", "courbes"),
    # .csv resté à côté du T01 : la règle ne dépend pas du sous-dossier.
    ("modele", "billeT01.csv", "csv_courbes"),
    ("resultats", "courbes.courbes.json", "modele_courbes"),
    ("resultats", "bille.vtkhdf", "vtkhdf_animation"),
    # Cas limites : aucune règle pour ces deux-là dans le .ini livré.
    ("geometrie", "Nouveau.FCStd", ETAPE_NON_CLASSE),
    ("modele", "billeT01_TITLES", ETAPE_NON_CLASSE),
]


@pytest.fixture(scope="module")
def config():
    """Le .ini livré (c'est SON classement qu'on vérifie, X1). I20 est
    neutralisé : .ini Windows lu sous Linux."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(hub_core, "_ANTISLASH_REFUSE", False)
        return charger_configuration(INI, avec_local=False)


def _projets(config, *racines):
    """Projets et journal d'un scan limité à ces racines."""
    copie = hub_core.Configuration.__new__(hub_core.Configuration)
    copie.__dict__.update(config.__dict__)
    copie.racines = list(racines)
    return scanner(copie)


# --- X1 : classement de fichiers réels -------------------------------------------

@pytest.fixture(scope="module")
def etapes(config, tmp_path_factory):
    """{nom: étape} d'une étude contenant ces noms (le contenu ne compte pas)."""
    racine = tmp_path_factory.mktemp("racine")
    for dossier, nom, _etape in FICHIERS_REELS:
        chemin = racine / "Projet" / "Etude" / dossier / nom
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_bytes(b"x")
    (projet,), journal = _projets(config, racine)
    assert journal == []
    return {f.nom: f.etape for f in projet.etudes[0].fichiers}


@pytest.mark.parametrize("nom, etape", [f[1:] for f in FICHIERS_REELS])
def test_chaque_fichier_tombe_dans_la_bonne_etape(etapes, nom, etape):
    """Un nom de fichier réel, une étape attendue (X1)."""
    assert etapes[nom] == etape


# --- X2 : études livrées ---------------------------------------------------------

def test_les_demonstrations_sont_les_etudes_livrees(config, tmp_path):
    """X2 : les démonstrations sont là, rien ne traîne hors projet, et un
    projet personnel à côté ne gêne pas (« test2 » chez Louis)."""
    (tmp_path / "test2" / "etude").mkdir(parents=True)
    projets, journal = _projets(config, EXEMPLES, tmp_path)
    assert journal == []
    # Pas de compte exact : exemples/ peut contenir des projets personnels.
    assert {"Demonstrations", "test2"} <= {p.nom for p in projets}


# --- X3 : jeux d'essai figés -----------------------------------------------------

@pytest.mark.parametrize("relatif, marqueur", [
    ("listings/SIR-X_0000.out", b"OpenRadioss Starter"),
    ("listings/SIR-X_0001.out", b"OpenRadioss Engine"),
    ("rad/SIR-X_0000_extrait.rad", b"/BEGIN"),
    ("rad/SIR-X_0001.rad", b"/RUN/"),
    ("bille/bille_0000.rad", b"/BEGIN"),
    ("bille/bille.inp", b"*Node"),
])
def test_les_jeux_d_essai_reels_sont_intacts(relatif, marqueur):
    """Présents, reconnaissables, et toujours en CRLF (X3)."""
    chemin = JEUX / relatif
    assert chemin.is_file(), f"jeu d'essai manquant : {relatif}"
    contenu = chemin.read_bytes()
    assert marqueur in contenu
    assert b"\r\n" in contenu
    assert contenu.count(b"\n") == contenu.count(b"\r\n")
