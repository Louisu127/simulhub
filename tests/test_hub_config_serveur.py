# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_config_serveur.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.4 (2026-12-21 : intégration du préprocesseur) ; 1.3 (2026-12-17) — 1.3 : .ini de bureau lu sans réglages personnels (I22) ; 1.1 : page Courbes ; 1.2 : chemins comparés
          comme sous Linux, la suite tournant aussi sous Windows
================================================================================

CE QUE CE FICHIER VERIFIE
-------------------------
Le hub_config_serveur.ini LIVRE (décision D7 : un second .ini, même format,
même cœur). Trois familles de contrôles :

1. Il se charge avec le cœur, sous Linux comme sous Windows : aucun antislash
   (I20), racine /etudes.
2. Le classement et le calcul sont communs. Le bureau prépare les .rad
   depuis le .shm. Le serveur sans page Modèle conserve PrePoMax et INP2RAD.
   Les différences de préparation sont énumérées et vérifiées des deux côtés.
3. Chaque outil est soit une action de l'appli web reconnue
   (hub_echange.action_de_commande, X6), soit une vraie commande.

Le .ini de bureau est lu avec I20 neutralisé, comme dans
test_hub_config_livre.py.
================================================================================
"""

from __future__ import annotations

from pathlib import Path

import pytest

from coeur import hub_core
from coeur.hub_core import charger_configuration, classer
from coeur import hub_echange

__version__ = "1.4"

ICI = Path(__file__).resolve().parents[1]
INI_SERVEUR = ICI / "hub_config_serveur.ini"
INI_BUREAU = ICI / "hub_config.ini"


@pytest.fixture(scope="module")
def serveur():
    if not INI_SERVEUR.is_file():
        pytest.skip("hub_config_serveur.ini absent")
    # Comportement Linux forcé, même quand la suite tourne sous Windows :
    # c'est sous Linux que ce fichier sera lu.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(hub_core, "_ANTISLASH_REFUSE", True)
        return charger_configuration(INI_SERVEUR)


@pytest.fixture(scope="module")
def bureau():
    if not INI_BUREAU.is_file():
        pytest.skip("hub_config.ini absent")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(hub_core, "_ANTISLASH_REFUSE", False)
        return charger_configuration(INI_BUREAU, avec_local=False)


def test_aucun_antislash_dans_le_fichier():
    """I20 : aucun antislash hors des motifs de classement (expressions
    régulières, où l'antislash est un échappement et non un séparateur)."""
    lignes = [n for n, l in enumerate(INI_SERVEUR.read_text(encoding="utf-8").splitlines(), 1)
              if "\\" in l and not l.lstrip().startswith((";", "motif"))]
    assert lignes == []


def _comme_sous_linux(chemin: Path) -> str:
    """Chemin tel que Linux le lira : « / » et sans lettre de lecteur.

    Sous Windows, « /etudes » n'a pas de lecteur, donc n'est pas absolu : le
    cœur le rattache au dossier du .ini (I17) et obtient « C:\\etudes ». Le
    .ini est pourtant juste ; c'est la lecture sous Windows qui diffère.
    """
    return chemin.as_posix()[len(chemin.drive):]


def test_racine_unique_etudes(serveur):
    assert [_comme_sous_linux(r) for r in serveur.racines] == ["/etudes"]
    assert _comme_sous_linux(serveur.dossier_outils) == "/opt/simulhub/outils"


def test_comparaison_comme_sous_linux_avec_un_chemin_windows():
    """Cas Windows reproduit sous tout système (échec du 2026-12-16)."""
    from pathlib import PureWindowsPath
    assert _comme_sous_linux(PureWindowsPath(r"C:\etudes")) == "/etudes"
    assert _comme_sous_linux(PureWindowsPath(r"C:\opt\simulhub\outils")) == "/opt/simulhub/outils"


def test_meme_classement_que_le_bureau(serveur, bureau):
    """I5 : mêmes motifs et ordre, liens propres à chaque préprocesseur."""
    def signature(config):
        return [(e.identifiant, e.motif, e.masquer_en_sortie, e.depart) for e in config.etapes]
    assert signature(serveur) == signature(bureau)

    def liens(config):
        return {e.identifiant: (e.entrees, e.sorties) for e in config.etapes}

    attendus = liens(bureau)
    # Le serveur ouvre le .shm en texte. Seul un .inp doit alimenter INP2RAD.
    attendus.update({
        "geometrie_cao": (("modele",), ("depart",)),
        "modele": (("calcul_ccx", "exploitation_ccx", "export_inp"), ("modele",)),
        "modele_simulhub": ((), ("modele",)),
        "entree_inp": (("rad",), ("export_inp",)),
    })
    assert liens(serveur) == attendus
    assert [e.identifiant for e in serveur.etapes if "rad" in e.entrees] == ["entree_inp"]


def test_memes_branches_et_phases_que_le_bureau(serveur, bureau):
    def phases(config):
        return [(p.identifiant, p.branche, p.ordre, p.iteratif, p.outil, p.outils,
                 p.enchainer) for p in config.phases]
    assert [b.identifiant for b in serveur.branches] == [b.identifiant for b in bureau.branches]
    preparation = {
        "modele": ("modele", "tronc", 20, False, "", (), ()),
        "modele_simulhub": ("export_inp", "radioss", 10, False, "", (), ()),
        "rad": ("rad", "radioss", 20, True, "inp2rad", ("inp2rad",), ()),
    }
    assert phases(serveur) == [preparation.get(p[0], p) for p in phases(bureau)]


def test_chaque_outil_est_une_action_connue_ou_une_commande(serveur):
    for outil in serveur.outils.values():
        action = hub_echange.action_de_commande(outil.commande)
        assert action.genre in hub_echange.GENRES_ACTION, outil.identifiant


def test_les_outils_interactifs_ne_lancent_aucun_processus(serveur):
    """PrePoMax, RadEdit, ParaView ne tournent pas dans le conteneur simulhub."""
    for ident in ("prepomax", "radedit", "paraview", "editeur", "tableur",
                  "assistant_courbes"):
        action = hub_echange.action_de_commande(serveur.outils[ident].commande)
        assert action.genre != hub_echange.ACTION_COMMANDE, ident


def test_les_phases_de_calcul_lancent_une_vraie_commande(serveur):
    for ident in ("inp2rad", "starter_radioss", "moteur_radioss", "anim_to_vtkhdf",
                  "anim_to_vtk", "th_to_csv"):
        action = hub_echange.action_de_commande(serveur.outils[ident].commande)
        assert action.genre == hub_echange.ACTION_COMMANDE, ident


def test_environnement_opencourant(serveur):
    env = serveur.environnement_de(serveur.outils["moteur_radioss"])
    assert env is not None
    assert env.variables["OMP_STACKSIZE"] == "400m"
    assert "OMP_NUM_THREADS" in env.variables


@pytest.mark.parametrize("nom, etape", [
    ("piece.stp", "geometrie"),
    ("modele.pmx", "modele"),
    ("chute_1m_0000.rad", "starter"),
    ("chute_1m_0001.rad", "moteur"),
])
def test_classement_des_noms_typiques(serveur, nom, etape):
    trouve, _, _ = classer(nom, serveur.etapes)
    assert trouve.startswith(etape) or trouve == etape, (nom, trouve)


def test_csv_et_modeles_ouvrent_la_page_courbes(serveur):
    """Lot 8 : .csv et .courbes.json vont dans la page Courbes de l'appli (Z4)."""
    for etape in ("csv_courbes", "modele_courbes"):
        outil = serveur.outils[serveur.etape(etape).outil_defaut]
        action = hub_echange.action_de_commande(outil.commande)
        assert (action.genre, action.cible) == (hub_echange.ACTION_LIEN,
                                                "/courbes?fichier={fichier}")
