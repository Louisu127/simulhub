# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_web_js.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-16 : sorti de hub_web 1.6 pour servir aussi à hub_web_courbes)
================================================================================

ROLE DU MODULE
--------------
Petites fonctions qui écrivent des EXPRESSIONS JavaScript pour les attributs
trame (un tuple (« expression »,) est évalué par la page dans le navigateur).
Elles servent à traduire un libellé calculé dans le navigateur (Z11 de
hub_web) : le texte est traduit côté Python par tr(), puis glissé dans
l'expression comme chaîne JS.

PLACE DANS L'ARCHITECTURE
-------------------------
Feuille du paquet serveur/appli : n'importe que la bibliothèque standard.
Utilisé par hub_web et hub_web_courbes. Sans trame, donc testable seul.

INVARIANTS
----------
JS1 Une chaîne produite ne contient JAMAIS de guillemet double : trame écrit
    l'expression dans un attribut HTML délimité par des guillemets doubles
    (:items="…") ; un « " » y couperait l'attribut et casserait toute la page
    (erreur JS, page blanche). Le « " » devient \\x22, la chaîne est entre
    apostrophes.
JS2 Un champ {nom} d'un gabarit est remplacé par l'expression JS fournie,
    entre parenthèses ; le reste du gabarit n'est jamais interprété en JS.
================================================================================
"""

from __future__ import annotations

import string

__version__ = "1.0"


def js(gabarit: str, **expressions: str) -> str:
    """Expression JavaScript tirée d'un texte traduit à champs {nom} (JS2).

    Chaque champ est remplacé par une expression JS (évaluée par la page), le
    reste devient des chaînes JS sûres :
        js(tr("Outil pour « {phase} »"), phase="ph.libelle")
        -> 'Outil pour « ' + (ph.libelle) + ' »'
    Un champ absent des expressions lève KeyError (erreur de programmation).
    """
    morceaux = []
    for litteral, nom, _spec, _conv in string.Formatter().parse(gabarit):
        if litteral:
            morceaux.append(js_chaine(litteral))
        if nom is not None:
            morceaux.append(f"({expressions[nom]})")
    return " + ".join(morceaux) or "''"


def js_chaine(texte: str) -> str:
    """Chaîne JavaScript entre apostrophes, sans aucun guillemet double (JS1)."""
    return "'" + (texte.replace("\\", "\\\\").replace("'", "\\'")
                  .replace('"', "\\x22").replace("\n", "\\n")
                  .replace("\t", "\\t")) + "'"


def js_choix(choix: list[tuple[str, str]]) -> str:
    """Liste JS [{title, value}] pour un VSelect ; titres déjà traduits."""
    return "[" + ", ".join(f"{{title: {js_chaine(titre)}, value: {js_chaine(valeur)}}}"
                           for titre, valeur in choix) + "]"
