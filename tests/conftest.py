# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — conftest.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-22 : boîtes modales interdites pendant un test) ; 1.1 (2026-12-16 : fixture liens_symboliques) ; 1.0
================================================================================

ROLE DU FICHIER
---------------
Réglages communs à toute la session pytest. pytest le charge tout seul, avant
les fichiers de tests du même dossier.

POURQUOI IL EXISTE (2026-11-20, livraison 6.10)
-----------------------------------------------
La suite complète se terminait par « N passed » puis par un PLANTAGE de
Python à la fermeture (« pure virtual method called », erreur de bus),
constaté avec PySide6 6.12 en plateforme offscreen, déjà sur la base 6.9
d'origine. Le code de retour n'était donc pas 0 alors que tous les tests
passaient.

Cause : sans boucle d'événements, `deleteLater` n'agit jamais pendant les
tests. Des centaines de fenêtres (assistants de courbes, fenêtres
principales, moniteurs) restaient en vie jusqu'à la sortie de Python, qui les
détruisait dans un ordre quelconque, parfois APRES la QApplication.

Remède : en fin de session, fermer et détruire explicitement toutes les
fenêtres encore présentes, pendant que la QApplication existe encore.
Rien ici ne change le comportement d'un test.

FIXTURE liens_symboliques (VERSION 1.1, 2026-12-16)
---------------------------------------------------
Sous Windows, créer un lien symbolique demande un privilège (mode
développeur ou administrateur) : sans lui, os.symlink lève WinError 1314.
Les tests qui en créent (vérification des liens qui sortent d'une racine,
installation de PrePoMax côté serveur, qui ne tourne que sous Linux) sont
alors SAUTÉS avec la raison, au lieu d'échouer. Ils restent exécutés sous
Linux et sur un Windows qui a le privilège.

GARDE CONTRE LES BOÎTES MODALES (VERSION 1.2, 2026-12-22)
---------------------------------------------------------
Constaté par Louis sous Windows : Lancer_tests.bat restait bloqué des heures
sur un test, et Ctrl+C fermait la fenêtre sans rien afficher. Cause la plus
probable : une boîte modale (QMessageBox, QDialog.exec, QFileDialog...)
ouverte par le code testé. En plateforme offscreen elle est invisible et
attend un clic qui ne vient jamais. Un chemin d'erreur propre à Windows suffit
à en ouvrir une alors que le même test passe sous Linux.
Remède : pour chaque test, ces fonctions sont remplacées par une version qui
lève tout de suite une erreur (et le test échoue en citant le titre et le
texte de la boîte). Un test qui remplace lui-même une de ces fonctions
(monkeypatch, mock) n'est pas gêné : son remplacement passe après celui-ci.
Aucun test de la suite n'ouvre volontairement une vraie boîte modale.

FENÊTRES DÉTRUITES APRÈS CHAQUE TEST (VERSION 1.2) — CAUSE DU BLOCAGE
--------------------------------------------------------------------
Reproduit sous Linux en lançant TOUTE la suite dans un seul processus (comme
Lancer_tests.bat) : les fenêtres créées par les tests n'étaient détruites
qu'en fin de session. Arrivé à test_hub_gui.py, il en restait 1 442
(38 000 widgets) ; chaque application du thème (setStyleSheet sur toute
l'application) les repassait toutes : 7 tests en 222 s sous Linux, des
heures sous Windows, et la suite grossit à chaque lot.
Remède : à la fin de chaque test, les fenêtres de premier niveau apparues
pendant ce test sont fermées et détruites. Aucune fixture partagée (module,
classe, session) ne crée de fenêtre : elles ne créent que la QApplication.

DURÉE MAXIMALE D'UN PROCESSUS SUIVI (VERSION 1.2)
-------------------------------------------------
Autre cause possible du blocage : un processus lancé par
hub_outils.lancer_et_suivre (l'ouvrier Gmsh surtout) qui ne finit jamais,
lancer_et_suivre n'ayant pas de délai. Pendant les tests, chaque appel est
arrêté après DUREE_MAX_PROCESSUS secondes et le test échoue en citant la
commande. Sous Linux, le plus long dure 2 s.
pytest.ini 1.2 ajoute faulthandler_timeout : pour tout autre blocage, la pile
du test en cours est affichée au bout de 10 minutes.
================================================================================
"""

from __future__ import annotations

import os
import tempfile
import threading
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _liens_symboliques_possibles() -> str:
    """Essaie de créer un lien symbolique ; rend "" si c'est possible,
    sinon le message d'erreur du système."""
    with tempfile.TemporaryDirectory() as dossier:
        cible = Path(dossier) / "cible"
        cible.write_text("x", encoding="utf-8")
        try:
            os.symlink(cible, Path(dossier) / "lien")
        except (OSError, NotImplementedError) as erreur:
            return str(erreur)
    return ""


@pytest.fixture(scope="session")
def liens_symboliques():
    """Saute le test si ce poste ne peut pas créer de lien symbolique."""
    erreur = _liens_symboliques_possibles()
    if erreur:
        pytest.skip(f"liens symboliques impossibles sur ce poste ({erreur})")


# Fonctions qui ouvrent une boîte modale et attendent l'utilisateur.
_STATIQUES_MODALES = {
    "QMessageBox": ("critical", "warning", "information", "question", "about"),
    "QFileDialog": ("getOpenFileName", "getOpenFileNames", "getSaveFileName",
                    "getExistingDirectory", "getOpenFileUrl", "getSaveFileUrl"),
    "QInputDialog": ("getText", "getInt", "getDouble", "getItem", "getMultiLineText"),
    "QColorDialog": ("getColor",),
    "QFontDialog": ("getFont",),
}


class BoiteModaleOuverte(AssertionError):
    """Le code testé a ouvert une boîte modale non remplacée par le test."""


def _texte_des_arguments(arguments) -> str:
    """Titre et texte de la boîte, tirés des arguments (chaînes seulement)."""
    return " | ".join(str(a) for a in arguments if isinstance(a, str))[:300]


@pytest.fixture(autouse=True)
def _boites_modales_interdites(monkeypatch):
    """Fait échouer, au lieu de bloquer, un test qui ouvre une boîte modale."""
    try:
        from PySide6 import QtWidgets
    except ImportError:  # suite lancée sans PySide6
        yield
        return
    ouvertes: list[str] = []

    def refuser(description: str):
        def remplacant(*arguments, **_options):
            message = f"{description} : {_texte_des_arguments(arguments)}"
            ouvertes.append(message)
            raise BoiteModaleOuverte(f"boîte modale ouverte pendant le test ({message})")
        return remplacant

    def exec_refuse(boite, *_arguments):
        titre = boite.windowTitle() if hasattr(boite, "windowTitle") else ""
        texte = boite.text() if hasattr(boite, "text") else ""
        message = f"{type(boite).__name__}.exec : {titre} | {texte}"[:300]
        ouvertes.append(message)
        raise BoiteModaleOuverte(f"boîte modale ouverte pendant le test ({message})")

    for nom_classe in ("QDialog", "QMessageBox", "QFileDialog", "QInputDialog"):
        monkeypatch.setattr(getattr(QtWidgets, nom_classe), "exec", exec_refuse)
    for nom_classe, fonctions in _STATIQUES_MODALES.items():
        classe = getattr(QtWidgets, nom_classe)
        for nom in fonctions:
            monkeypatch.setattr(classe, nom, staticmethod(refuser(f"{nom_classe}.{nom}")))
    # Rendue au test qui demande la fixture par son nom : il peut vider la
    # liste après avoir vérifié l'erreur (tests de la garde elle-même).
    yield ouvertes
    # Une boîte ouverte depuis un slot Qt : l'exception y est avalée par Qt,
    # le test pourrait passer quand même. On le fait échouer ici.
    if ouvertes:
        pytest.fail("boîte modale ouverte pendant le test : " + " ; ".join(ouvertes),
                    pytrace=False)


@pytest.fixture(autouse=True)
def _fenetres_detruites_apres_le_test():
    """Détruit les fenêtres de premier niveau créées par le test (voir l'en-tête)."""
    try:
        from PySide6.QtCore import QCoreApplication, QEvent
        from PySide6.QtWidgets import QApplication
    except ImportError:
        yield
        return
    application = QApplication.instance()
    avant = {id(f) for f in application.topLevelWidgets()} if application else set()
    yield
    application = QApplication.instance()
    if application is None:
        return
    for fenetre in application.topLevelWidgets():
        if id(fenetre) not in avant:
            fenetre.hide()
            fenetre.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


# Secondes laissées à un processus suivi pendant les tests (voir l'en-tête).
DUREE_MAX_PROCESSUS = 300


@pytest.fixture(autouse=True)
def _processus_limites(monkeypatch):
    """Arrête tout processus de lancer_et_suivre qui dépasse DUREE_MAX_PROCESSUS."""
    try:
        from coeur import hub_outils
    except ImportError:
        yield
        return
    original = hub_outils.lancer_et_suivre
    trop_longs: list[str] = []

    def limite(arguments, *positionnels, execution=None, **options):
        execution = execution if execution is not None else hub_outils.Execution()

        def arreter():
            trop_longs.append(" ".join(str(a) for a in arguments)[-300:])
            execution.arreter()
        minuteur = threading.Timer(DUREE_MAX_PROCESSUS, arreter)
        minuteur.daemon = True
        minuteur.start()
        try:
            return original(arguments, *positionnels, execution=execution, **options)
        finally:
            minuteur.cancel()

    monkeypatch.setattr(hub_outils, "lancer_et_suivre", limite)
    try:
        from mailleur import hub_lanceur   # l'a importée par son nom
        monkeypatch.setattr(hub_lanceur, "lancer_et_suivre", limite)
    except ImportError:
        pass
    yield trop_longs   # vidée par le test de la garde elle-même
    if trop_longs:
        pytest.fail(f"processus arrêté après {DUREE_MAX_PROCESSUS} s : " + " ; ".join(trop_longs),
                    pytrace=False)


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001 — signature imposée
    """Détruit les fenêtres restantes avant l'arrêt de Python (voir l'en-tête)."""
    try:
        from PySide6.QtCore import QCoreApplication, QEvent
        from PySide6.QtWidgets import QApplication
    except ImportError:  # suite lancée sans PySide6 : rien à nettoyer
        return
    application = QApplication.instance()
    if application is None:
        return
    for fenetre in application.topLevelWidgets():
        fenetre.hide()
        fenetre.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    QCoreApplication.processEvents()
