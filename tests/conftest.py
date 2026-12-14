# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — conftest.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0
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
================================================================================
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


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
