# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_moniteur.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0
================================================================================

CE QUE CE FICHIER VERIFIE
-------------------------
Le moniteur réduit (hub_moniteur.py), c'est-à-dire la petite fenêtre de suivi
affichée pendant qu'un calcul tourne et que la fenêtre principale est masquée.

C'EST LE PREMIER FICHIER DE TESTS DU PROJET QUI CONSTRUIT DES WIDGETS
---------------------------------------------------------------------
Deux précautions, à reprendre si d'autres morceaux de l'interface deviennent
testables un jour :

1. QT_QPA_PLATFORM=offscreen est posé AVANT l'import de PySide6. Sans display,
   Qt refuse autrement de démarrer, et le poste de travail comme la machine
   d'intégration n'en ont pas forcément.
2. Une seule QApplication pour toute la session (fixture de portée « session »).
   Qt n'en accepte pas deux dans un même processus, et pytest exécute tous les
   fichiers de tests dans le même.

Si PySide6 n'est pas installé, le fichier entier est SAUTE plutôt qu'en échec :
le cœur, les actions et les réglages doivent rester testables sans interface.

CE QUI N'EST PAS TESTE ICI
--------------------------
Le branchement du moniteur sur la fenêtre principale (hub_gui : reduire,
restaurer, _etats_moniteur) demanderait de construire une FenetreSimulHub
complète, donc une configuration, un disque et un scan. C'est précisément ce
que l'invariant M1 permet d'éviter : le module testé ici ne connaît que des
EtatTravail.
================================================================================
"""

from __future__ import annotations

import os

# Avant tout import de PySide6 (voir en-tête).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6", reason="interface non installée")

from PySide6.QtWidgets import QApplication  # noqa: E402

from bureau.hub_moniteur import (  # noqa: E402
    EtatTravail,
    LigneMoniteur,
    MoniteurReduit,
    _raccourcir,
    duree_lisible,
)

__version__ = "1.0"


@pytest.fixture(scope="session")
def application():
    """QApplication unique pour toute la session de tests."""
    instance = QApplication.instance() or QApplication([])
    return instance


def etat(identifiant: str = "D:/simu/chute_1m", **remplacements) -> EtatTravail:
    """Construit un EtatTravail plausible, modifiable clé par clé."""
    valeurs = {
        "identifiant": identifiant,
        "nom_etude": "chute_1m",
        "etat": "Moteur — en cours…",
        "actif": True,
        "derniere_ligne": "CYCLE 1000",
        "debut": 100.0,
        "fin": 0.0,
    }
    valeurs.update(remplacements)
    return EtatTravail(**valeurs)


# =============================================================================
# Durées (M5)
# =============================================================================

def test_duree_lisible_secondes_minutes_heures():
    assert duree_lisible(0) == "0 s"
    assert duree_lisible(42) == "42 s"
    assert duree_lisible(60) == "1 min"
    assert duree_lisible(7 * 60 + 30) == "7 min"
    assert duree_lisible(3600) == "1 h 00"
    assert duree_lisible(3600 + 12 * 60) == "1 h 12"


def test_duree_negative_ramenee_a_zero():
    """Cas limite : une durée négative ne doit jamais s'afficher.

    Elle ne devrait pas se produire — les repères sont en temps monotone —
    mais un état construit à la main pourrait en donner une.
    """
    assert duree_lisible(-5) == "0 s"


def test_duree_figee_apres_la_fin():
    """Un travail terminé garde la durée qu'il a eue (M5)."""
    termine = etat(debut=100.0, fin=160.0)
    assert termine.duree(maintenant=10_000.0) == pytest.approx(60.0)


def test_duree_court_tant_que_le_travail_tourne():
    en_cours = etat(debut=100.0, fin=0.0)
    assert en_cours.duree(maintenant=145.0) == pytest.approx(45.0)


def test_duree_nulle_sans_repere_de_depart():
    """Cas limite : un travail sans repère de début affiche 0, pas le temps
    écoulé depuis le démarrage de la machine."""
    assert etat(debut=0.0).duree(maintenant=99_999.0) == 0.0


# =============================================================================
# Raccourcissement des lignes de sortie
# =============================================================================

def test_ligne_courte_inchangee():
    assert _raccourcir("  CYCLE 1000  ") == "CYCLE 1000"


def test_ligne_longue_coupee_par_la_gauche():
    """C'est la FIN de la ligne qui porte l'information sur un listing."""
    ligne = "A" * 200 + "FIN"
    court = _raccourcir(ligne, longueur=20)
    assert len(court) == 20
    assert court.endswith("FIN")
    assert court.startswith("…")


# =============================================================================
# Affichage (M2)
# =============================================================================

def test_une_ligne_par_travail(application):
    moniteur = MoniteurReduit(au_dessus=False)
    moniteur.mettre_a_jour([etat("a", nom_etude="chute_1m"),
                            etat("b", nom_etude="chute_2m")])
    assert set(moniteur._lignes) == {"a", "b"}
    moniteur.deleteLater()


def test_travail_disparu_retire_sa_ligne(application):
    moniteur = MoniteurReduit(au_dessus=False)
    moniteur.mettre_a_jour([etat("a"), etat("b")])
    moniteur.mettre_a_jour([etat("a")])
    assert set(moniteur._lignes) == {"a"}
    moniteur.deleteLater()


def test_la_ligne_est_reutilisee_et_non_recreee(application):
    """M2 : les widgets survivent aux rafraîchissements.

    C'est ce qui permet de pousser une mise à jour à chaque ligne de sortie
    reçue sans faire clignoter la fenêtre.
    """
    moniteur = MoniteurReduit(au_dessus=False)
    moniteur.mettre_a_jour([etat("a", etat="Moteur — 1 / 3")])
    widget = moniteur._lignes["a"]
    moniteur.mettre_a_jour([etat("a", etat="Moteur — 2 / 3")])
    assert moniteur._lignes["a"] is widget
    assert widget.etiquette_etat.text() == "Moteur — 2 / 3"
    moniteur.deleteLater()


def test_bouton_arreter_desactive_sur_un_travail_termine(application):
    moniteur = MoniteurReduit(au_dessus=False)
    moniteur.mettre_a_jour([etat("a", actif=False, etat="Moteur — terminé",
                                 fin=200.0)])
    assert not moniteur._lignes["a"].bouton_arreter.isEnabled()
    moniteur.deleteLater()


def test_message_quand_aucun_travail(application):
    """Cas limite : le mode réduit peut être demandé sans aucun calcul."""
    moniteur = MoniteurReduit(au_dessus=False)
    moniteur.mettre_a_jour([])
    assert moniteur._lignes == {}
    assert moniteur.etiquette_vide.isVisibleTo(moniteur)
    moniteur.deleteLater()


def test_ligne_de_sortie_vide_masquee(application):
    """Une étiquette vide occuperait quand même une hauteur de ligne."""
    moniteur = MoniteurReduit(au_dessus=False)
    moniteur.mettre_a_jour([etat("a", derniere_ligne="")])
    ligne = moniteur._lignes["a"]
    assert not ligne.etiquette_ligne.isVisibleTo(ligne)
    moniteur.deleteLater()


# =============================================================================
# Signaux (M4, M6)
# =============================================================================

def test_le_bouton_arreter_renvoie_l_identifiant(application):
    """M6 : l'identifiant est rendu tel quel, le moniteur ne l'interprète pas."""
    moniteur = MoniteurReduit(au_dessus=False)
    moniteur.mettre_a_jour([etat("D:/simu/boitier/chute_1m")])
    recus: list[str] = []
    moniteur.arret_demande.connect(recus.append)
    moniteur._lignes["D:/simu/boitier/chute_1m"].bouton_arreter.click()
    assert recus == ["D:/simu/boitier/chute_1m"]
    moniteur.deleteLater()


def test_fermer_le_moniteur_demande_la_restauration(application):
    """M4 : la croix du moniteur restaure SimulHub, elle ne quitte pas."""
    moniteur = MoniteurReduit(au_dessus=False)
    appels: list[int] = []
    moniteur.restauration_demandee.connect(lambda: appels.append(1))
    moniteur.close()
    assert appels == [1]


def test_bouton_revenir(application):
    moniteur = MoniteurReduit(au_dessus=False)
    appels: list[int] = []
    moniteur.restauration_demandee.connect(lambda: appels.append(1))
    moniteur.bouton_restaurer.click()
    assert appels == [1]
    moniteur.deleteLater()


def test_le_moniteur_n_a_pas_de_parent(application):
    """M3 : un parent, ou le drapeau Qt.Tool, ferait disparaître le moniteur
    en même temps que la fenêtre principale masquée."""
    moniteur = MoniteurReduit(au_dessus=False)
    assert moniteur.parent() is None
    moniteur.deleteLater()


def test_rafraichir_les_durees_ne_touche_pas_au_reste(application):
    """Le minuteur ne réécrit que la durée, une fois par seconde."""
    moniteur = MoniteurReduit(au_dessus=False)
    moniteur.mettre_a_jour([etat("a", etat="Moteur — 1 / 3", debut=0.0)])
    ligne = moniteur._lignes["a"]
    ligne.etiquette_etat.setText("SENTINELLE")
    moniteur._rafraichir_durees()
    assert ligne.etiquette_etat.text() == "SENTINELLE"
    moniteur.deleteLater()


def test_ligne_moniteur_seule(application):
    """LigneMoniteur est utilisable hors du moniteur : c'est ce qui permet de
    tester l'affichage d'un travail sans construire de fenêtre."""
    ligne = LigneMoniteur(etat("a", nom_etude="vibration"))
    assert ligne.etiquette_etude.text() == "vibration"
    ligne.deleteLater()
