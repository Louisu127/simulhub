# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_etude_exemple.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-17 : .ini lu sans réglages personnels, I22) ; 1.1 (2026-12-16 : source du modèle de courbes) ; 1.0 : création
================================================================================

ROLE DU MODULE
--------------
Vérifie que l'étude exemple livrée dans le dépôt reste utilisable telle
quelle, et que les jeux d'essai réels qui en sont tirés sont bien présents.
Rien ici ne teste une fonction nouvelle : ce sont des tests de DONNÉES, qui
cassent si quelqu'un déplace, renomme ou « nettoie » ces fichiers.

Deux ensembles distincts (voir docs/etude_exemple.md) :

1. `exemples/SIR-X/Impact SIR-X/` : l'étude de démonstration. Elle respecte le
   modèle positionnel (I3) : `exemples/` est une RACINE, `SIR-X` un PROJET,
   `Impact SIR-X` une ÉTUDE. Elle peut évoluer (Louis peut la recalculer).
   Le .vtkhdf (2,6 Go) n'est PAS distribué : on le régénère par recalcul.
   Son absence est donc l'état normal d'un clone.

2. `jeux_essai/listings/` et `jeux_essai/rad/` : copies FIGÉES tirées de cette
   étude, pour les futurs analyseurs de listing et lecteur de .rad. Le format
   des listings OpenRADIOSS change d'une version à l'autre : un analyseur doit
   être testé sur ces extraits réels. On ne les modifie jamais ; une nouvelle
   version d'OpenRADIOSS donne de NOUVEAUX fichiers à côté.

INVARIANTS PROTÉGÉS
-------------------
  X1. Avec le hub_config.ini livré, chaque fichier de l'étude exemple tombe
      dans l'étape attendue (même règle d'ordre que I5 : une règle large
      ajoutée plus tôt avalerait ces fichiers sans message).
  X2. L'étude exemple est vue comme UNE étude d'UN projet quand `exemples/`
      est déclaré comme racine ; le dossier d'état `_simulhub` (préfixe _)
      n'y ajoute aucun fichier.
  X4. (1.1) Le modèle de courbes de l'exemple trace TOUTES ses courbes :
      sources présentes et colonnes retrouvées (une fiche livrée ne doit pas
      s'ouvrir avec une source ou une colonne manquante).
  X3. Les jeux d'essai figés gardent leurs fins de ligne CRLF d'origine
      (sinon Git les aurait convertis : voir .gitattributes).

LANCEMENT
---------
    Lancer_tests.bat
ou, depuis le dossier du projet :
    python -m pytest tests/test_hub_etude_exemple.py -v
================================================================================
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from coeur import hub_core
from coeur.hub_core import ETAPE_NON_CLASSE, charger_configuration, scanner

__version__ = "1.2"

RACINE_DEPOT = Path(__file__).resolve().parents[1]
INI = RACINE_DEPOT / "hub_config.ini"
RACINE_EXEMPLES = RACINE_DEPOT / "exemples"
ETUDE = RACINE_EXEMPLES / "SIR-X" / "Impact SIR-X"
JEUX = RACINE_DEPOT / "jeux_essai"


@pytest.fixture(scope="module")
def config():
    """Le .ini livré, avec `exemples/` comme SEULE racine.

    On remplace les racines après chargement plutôt que d'écrire un .ini de
    test : c'est le classement LIVRÉ qu'on veut vérifier (X1), pas un double.
    I20 est neutralisé comme dans test_hub_config_livre.py (.ini Windows lu
    sous Linux).
    """
    if not INI.is_file() or not ETUDE.is_dir():
        pytest.skip("hub_config.ini ou étude exemple absents")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(hub_core, "_ANTISLASH_REFUSE", False)
        cfg = charger_configuration(INI, avec_local=False)
    cfg.racines = [RACINE_EXEMPLES]
    return cfg


@pytest.fixture(scope="module")
def etude(config):
    """L'étude « Impact SIR-X » telle que le scan la construit."""
    projets, _journal = scanner(config)
    assert [p.nom for p in projets] == ["SIR-X"]
    assert [e.nom for e in projets[0].etudes] == ["Impact SIR-X"]
    return projets[0].etudes[0]


# --- X2 : modèle positionnel ---------------------------------------------------

def test_l_exemple_est_un_projet_et_une_etude(etude):
    """`exemples/` racine, `SIR-X` projet, `Impact SIR-X` étude (I3)."""
    assert etude.nom_projet == "SIR-X"
    # Le dossier d'état (préfixe _) ne fournit aucun fichier à l'étude.
    assert not any(f.sous_chemin.startswith("_") for f in etude.fichiers)


def test_le_scan_ne_signale_aucune_anomalie(config):
    """Rien de posé à la racine `exemples/` : pas de « fichier hors projet ».

    Cas limite : un LISEZMOI posé dans `exemples/` produirait une ligne de
    journal à chaque scan. La documentation est donc dans docs/.
    """
    _projets, journal = scanner(config)
    assert journal == []


# --- X1 : classement de chaque fichier -----------------------------------------

@pytest.mark.parametrize("nom, etape", [
    ("SIR-X.pmx", "modele"),
    ("SIR-X.inp", "entree_inp"),
    ("SIR-X_0000.rad", "starter"),
    ("SIR-X_0001.rad", "moteur"),
    ("SIR-X_0000.out", "listing_starter"),
    ("SIR-X_0001.out", "listing_moteur"),
    ("SIR-XT01", "courbes"),
    ("SIR-XT01_Recale1.csv", "csv_courbes"),
    ("courbes1.courbes.json", "modele_courbes"),
    ("Impact SIR-X.step", "geometrie_cao"),
])
def test_chaque_fichier_tombe_dans_la_bonne_etape(etude, nom, etape):
    """Un fichier réel de l'exemple, une étape attendue (X1)."""
    par_nom = {f.nom: f for f in etude.fichiers}
    assert nom in par_nom, f"{nom} absent de l'étude exemple"
    assert par_nom[nom].etape == etape


def test_le_vtkhdf_absent_est_l_etat_normal(etude):
    """Cas limite : le clone n'a pas le .vtkhdf (non distribué), le scan passe quand même.

    S'il a été régénéré dans resultats/, il doit être reconnu comme
    animation convertie ; sinon, aucun .vtkhdf n'est attendu.
    """
    vtkhdf = [f for f in etude.fichiers if f.nom.endswith(".vtkhdf")]
    for fichier in vtkhdf:
        assert fichier.etape == "vtkhdf_animation"


def test_les_fichiers_non_classes_sont_ceux_qu_on_connait(etude):
    """Seuls les fichiers sans règle dans le .ini restent « non classés ».

    Si une règle est ajoutée un jour pour les .xlsx ou le fichier _TITLES,
    ce test le signalera : il faudra alors mettre à jour la liste ci-dessous.
    """
    non_classes = sorted(f.nom for f in etude.fichiers if f.etape == ETAPE_NON_CLASSE)
    assert set(non_classes) <= {
        "Mousse_EVA_nez_SIRX_LAW70.xlsx",
        "Mousse_EVA_nez_SIRX_LAW70_v2.xlsx",
        "SIR-XT01_TITLES",
        "Impact SIR-X - PARTIEL.step",
    }


# --- X3 : jeux d'essai figés ---------------------------------------------------

@pytest.mark.parametrize("relatif, marqueur", [
    ("listings/SIR-X_0000.out", b"OpenRadioss Starter"),
    ("listings/SIR-X_0001.out", b"OpenRadioss Engine"),
    ("rad/SIR-X_0000_extrait.rad", b"/BEGIN"),
    ("rad/SIR-X_0001.rad", b"/RUN/"),
])
def test_les_jeux_d_essai_reels_sont_intacts(relatif, marqueur):
    """Présents, reconnaissables, et toujours en CRLF (X3)."""
    chemin = JEUX / relatif
    assert chemin.is_file(), f"jeu d'essai manquant : {relatif}"
    contenu = chemin.read_bytes()
    assert marqueur in contenu
    # Fins de ligne Windows d'origine : aucune ligne terminée par un \n seul.
    assert b"\r\n" in contenu
    assert contenu.count(b"\n") == contenu.count(b"\r\n")



def test_les_sources_du_modele_de_courbes_existent():
    """X4 : chaque source de courbes1.courbes.json, résolue depuis le dossier du
    modèle (T7 de hub_courbes), est un fichier présent dans l'étude."""
    modele = ETUDE / "resultats" / "courbes1.courbes.json"
    sources = json.loads(modele.read_text(encoding="utf-8"))["sources"]
    assert sources, "aucune source dans le modèle de courbes"
    for source in sources:
        assert (modele.parent / source["chemin"]).is_file(), source["chemin"]


def test_le_modele_de_courbes_trace_toutes_ses_courbes():
    """X4 : calcul complet du modèle sur sa source, sans courbe « non tracée ».

    Cas limite réel : th_to_csv termine les titres des colonnes par des octets
    parasites qui changent d'un calcul à l'autre (« ø\\x028 », « 1ªS »). Un
    modèle enregistré sur un autre calcul ne retrouve donc plus ses colonnes
    par leur nom ; ce test l'aurait signalé.
    """
    from coeur import hub_courbes

    modele = hub_courbes.ouvrir_modele((ETUDE / "resultats" / "courbes1.courbes.json").resolve())
    modele = getattr(modele, "modele", modele)
    tables = {s.identifiant: hub_courbes.lire_source(s.chemin) for s in modele.sources}
    series, anomalies = hub_courbes.calculer(modele, tables)
    assert len(series) == len(modele.courbes)
    assert not [a for a in anomalies if "non tracée" in a]
