# -*- coding: utf-8 -*-
"""SimulHub — hub_gui_arbres.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-22, M9)

ROLE : ce que les quatre arbres de l'onglet CAO (Géométrie, Maillage, Modèle,
Calcul) font de la même façon : repli gardé, touches, couleurs d'état. Aucune
logique métier (G1).

INVARIANTS
----------
AB1 Un arbre refait garde les branches repliées par l'utilisateur et la
    position de l'ascenseur. Une branche nouvelle est dépliée.
AB2 Chaque ligne porte sa clé (genre, rang) dans la colonne 0, rôle ROLE.
AB3 F2 renomme et Suppr supprime, seulement si l'arbre a le focus.
AB4 Les couleurs viennent du thème courant, jamais d'une valeur écrite ici.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QKeySequence, QShortcut

from bureau import hub_theme

__version__ = "1.0"

ROLE = Qt.UserRole


def lignes(arbre):
    """Toutes les lignes d'un arbre."""
    pile = [arbre.topLevelItem(i) for i in range(arbre.topLevelItemCount())]
    while pile:
        item = pile.pop()
        yield item
        pile += [item.child(i) for i in range(item.childCount())]


def etat_arbre(arbre) -> tuple[set, int]:
    """Lignes repliées et position de l'ascenseur, avant de refaire un arbre."""
    replies = {tuple(i.data(0, ROLE)) for i in lignes(arbre) if i.childCount() and not i.isExpanded()}
    return replies, arbre.verticalScrollBar().value()


def restaurer_arbre(arbre, etat) -> None:
    """AB1 : déplie tout, sauf ce que l'utilisateur avait replié."""
    replies, position = etat
    for item in list(lignes(arbre)):
        item.setExpanded(tuple(item.data(0, ROLE)) not in replies)
    arbre.verticalScrollBar().setValue(position)


def desactiver_ligne(item) -> None:
    """Aspect d'une ligne désactivée : barrée et grisée."""
    police = item.font(0)
    police.setStrikeOut(True)
    item.setFont(0, police)
    for colonne in (0, 1):
        item.setForeground(colonne, QColor(hub_theme.courant().texte_desactive))


def couleur_etat(perime: bool) -> str:
    """Couleur d'un maillage périmé ou à jour, dans le thème courant."""
    jetons = hub_theme.courant()
    return jetons.alerte_texte if perime else jetons.statut("fait", "texte")


def touches_arbre(arbre, renommer, supprimer) -> None:
    """AB3 : F2 et Suppr sur la ligne choisie d'un arbre."""
    for touche, geste in ((Qt.Key_F2, renommer), (QKeySequence.Delete, supprimer)):
        QShortcut(QKeySequence(touche), arbre, activated=geste, context=Qt.WidgetShortcut)
