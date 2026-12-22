# -*- coding: utf-8 -*-
"""M7 : historiques de solides, interfaces et sections de mesure, sans Qt.

Les cibles persistantes sont les noms de sélections ou de contacts. Les
identifiants RAD ne sont résolus que sur le maillage et le Starter actuels.
Une section manuelle désigne des éléments coupés et leurs nœuds d'un côté,
avec trois sélections unitaires ordonnées définissant le repère mobile.
"""
from __future__ import annotations

import numpy as np
from coeur.hub_langue import tr, marquer

ELEMENTS = {
    "DEF": marquer("Bilan élémentaire"), "STRESS": marquer("Contraintes"),
    "STRAIN": marquer("Déformations"), "PLAS": marquer("Déformation plastique"),
    "IE": marquer("Énergie interne"), "DENS": marquer("Masse volumique"),
    "TEMP": marquer("Température"), "OFF": marquer("État de désactivation"),
}
CONTACTS = {"DEF": marquer("Forces normale et tangentielle"),
            "FN": marquer("Force normale"), "FT": marquer("Force tangentielle")}
SECTIONS = {"GLOBAL": marquer("Forces et moments globaux"),
            "LOCAL": marquer("Forces et moments locaux"),
            "CENTER": marquer("Centre de la section"),
            "WORK": marquer("Travail de la section"),
            "DEF": marquer("Bilan de la section")}
FAMILLES = {"NODE": marquer("Nœuds"), "BRIC": marquer("Éléments solides"),
            "INTER": marquer("Contacts"), "SECTIO": marquer("Sections de mesure")}
VARIABLES = {"BRIC": ELEMENTS, "INTER": CONTACTS, "SECTIO": SECTIONS}


def selection_elements(maillage, selection):
    """IDs solides courants, uniquement sélection explicite d'éléments ou pièces."""
    if selection.faces or selection.points or selection.noeuds:
        return []
    ids = set(map(int, selection.elements))
    if selection.pieces:
        ids.update(map(int, maillage.elements_ids[np.isin(maillage.elements_pieces, selection.volumes())]))
    return sorted(ids)


def verifier_suivi(s, cibles, elements=None, contacts=None):
    """Contrôles préliminaires (les contrôles géométriques suivent à l'export)."""
    fam = s.get("famille", "NODE")
    if fam not in VARIABLES or s["genre"] not in VARIABLES[fam]:
        raise ValueError(tr("Historique sans cible ou grandeur valide."))
    cible = s["selection"]
    if fam == "INTER":
        if contacts is not None and cible not in contacts:
            raise ValueError(tr("Contact absent ou désactivé pour l’historique."))
    else:
        if cible not in cibles or (elements is not None and
                (cible not in elements or isinstance(elements, dict) and not len(elements[cible]))):
            raise ValueError(tr("Choisissez une sélection d’éléments ou de pièces."))
    if fam == "SECTIO":
        cote, repere = s.get("cote"), s.get("repere_section")
        if (not isinstance(cote, str) or cote not in cibles or not isinstance(repere, list)
                or len(repere) != 3 or not all(isinstance(n, str) and n in cibles for n in repere)
                or len(set(repere)) != 3):
            raise ValueError(tr("Section : sélection du côté et trois points distincts requis."))


def section(maillage, ids_elements, noeuds_cote, points):
    """Vérifie une coupe discrète explicite et résout les trois points du repère."""
    cote = set(map(int, noeuds_cote))
    if not cote or any(len(p) != 1 for p in points):
        raise ValueError(tr("Section : chaque point du repère doit désigner un seul nœud."))
    n1, n2, n3 = (int(p[0]) for p in points)
    if len({n1, n2, n3}) != 3 or not {n1, n2, n3} <= cote:
        raise ValueError(tr("Section : les trois nœuds distincts doivent appartenir au côté choisi."))
    index = {int(n): i for i, n in enumerate(maillage.noeuds_ids)}
    a, b, c = (maillage.noeuds[index[n]] for n in (n1, n2, n3))
    u, v = b-a, c-a
    if np.linalg.norm(np.cross(u, v)) <= 1e-10 * np.linalg.norm(u) * np.linalg.norm(v):
        raise ValueError(tr("Section : les trois points sont alignés."))
    rangs = np.flatnonzero(np.isin(maillage.elements_ids, ids_elements))
    if len(rangs) != len(set(ids_elements)):
        raise ValueError(tr("Identifiant absent du maillage courant."))
    # Tous les éléments de la bande de coupe doivent avoir des nœuds de chaque côté.
    coupes = [set(map(int, maillage.noeuds_ids[maillage.elements[i][maillage.elements[i] >= 0]]))
              for i in rangs]
    if not coupes or any(not (e & cote and e - cote) for e in coupes):
        raise ValueError(tr("Section : choisissez uniquement les éléments traversés par la coupe."))
    if not cote <= set().union(*coupes):
        raise ValueError(tr("Section : des nœuds du côté choisi sont hors des éléments coupés."))
    return n1, n2, n3


def blocs(s, suivant, groupes, noeuds, elements, contacts, maillage):
    """Composition des cartes auxiliaires et TH de la demande, à IDs courants."""
    fam, cible, cle = s["famille"], s["selection"], s["genre"]
    verifier_suivi(s, noeuds, elements, contacts)
    def entiers(ids):
        return ["".join(f"{n:10}" for n in ids[i:i+10]) for i in range(0, len(ids), 10)]
    titre = (cle + " - " + cible)[:100]
    th = [f"/TH/{fam}/{suivant('TH')}", titre, f"{cle:<10}"]
    if fam == "BRIC":
        return th + [f"{n:10}" for n in elements[cible]]
    if fam == "INTER":
        ids = sorted(set(contacts[cible]))
        if not ids:
            raise ValueError(tr("Contact absent ou désactivé pour l’historique."))
        return th + entiers(ids)
    cote = s["cote"]
    pts = section(maillage, elements[cible], noeuds[cote], [noeuds[n] for n in s["repere_section"]])
    gid, sid = suivant("GRBRIC"), suivant("SECT")
    # /SECT : n1,n2,n3,grnd,Isave,frame (6*10), dt et alpha (2*20).
    # Iframe=0 : origine du repère local, pas de fichier SC01.
    return [f"/GRBRIC/BRIC/{gid}", titre, *entiers(elements[cible]),
            f"/SECT/{sid}", titre,
            "".join(f"{n:10}" for n in (*pts, groupes[cote], 0, 0)) + " "*40,
            " "*100,
            f"{gid:10}" + " "*60 + f"{0:10}" + " "*10 + f"{0:10}",
            *th, f"{sid:10}"]
