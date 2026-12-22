# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_liaisons.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-22, M6 : cumuls entre collages, mouvements imposés, articulations, LI7–LI8) ; 1.1 (2026-12-22, M6 : options hors catalogue et érosion, LI5–LI6) ; 1.0 (2026-12-22, lot M6 : contacts et liaisons)
================================================================================

ROLE DU MODULE
--------------
Contrôles des CONTACTS (recettes de la bibliothèque) et des LIAISONS RIGIDES
posés sur la CAO, communs au bilan du bureau et à l'export natif :
  - la sélection donnée à un rôle convient-elle aux groupes de la recette ;
  - la recette se compose-t-elle réellement (composition à blanc) ;
  - deux liaisons se disputent-elles les mêmes nœuds du maillage.

PLACE DANS L'ARCHITECTURE
-------------------------
    mailleur/hub_definitions_cao.py  lignes « contact » et « rigide », composition
    mailleur/hub_liaisons.py         CE MODULE : contrôles, ni Qt, ni écriture
    mailleur/hub_export_rad.py       bilan des affectations et génération
    radcoeur/rad_contacts.py         recettes, groupes existants (K13)

INVARIANTS
----------
LI1 UN RÔLE = DES PIÈCES OU UNE SÉLECTION NOMMÉE. Avec une sélection, chaque
    groupe de la recette prend la carte que l'export écrit déjà pour elle :
    /SURF/SEG (faces de CAO seulement), /GRNOD/NODE (tout contenu),
    /GRBRIC/BRIC (éléments du maillage). Aucune carte n'est dupliquée.
    Une surface maillée des deux côtés n'a pas de normale : refusée.
LI2 LA COMPOSITION À BLANC NE PUBLIE RIEN. Ses identifiants sont fictifs ;
    l'export recompose avec les vrais et garde ses propres contrôles.
LI3 REFUS OU REMARQUE. Refusé : un nœud esclave de deux /RBODY ou /RBE2 sur un
    même degré de liberté. Remarque seulement : les cumuls que le solveur
    peut admettre selon ses options (blocage, /INTER/TYPE2). Les nœuds
    d'un /RBE3 sont indépendants : ils peuvent être partagés.
    Source : documentation Radioss de /RBODY, /RBE2, /RBE3 et /INTER/TYPE2.
LI4 COLLAGE DU MAILLAGE ≠ LIAISON DU STARTER. Une paire « collée » a des nœuds
    communs et n'écrit aucune carte. Un /INTER/TYPE2 relie deux maillages
    distincts : des nœuds communs aux deux côtés sont signalés.
LI5 (1.1) Une valeur d'indicateur absente des choix du .cfg est une REMARQUE :
    la liste du .cfg est parfois incomplète, le Starter reste juge.
LI6 (1.1) /SURF/PART/ALL contient les faces internes, pour suivre la matière
    mise à nu par l'érosion. Une sélection de faces ne donne que la peau :
    le remplacement est signalé.
LI7 (1.2) CUMULS ENTRE /INTER/TYPE2 : nœuds secondaires communs, chaîne
    (secondaires de l'un sur la surface principale de l'autre) et boucle
    sont des REMARQUES. Le solveur écarte les nœuds trop loin de la surface
    et certaines formulations sont en pénalité : seul le Starter tranche. Un
    mouvement imposé sur des nœuds secondaires ou esclaves est signalé de même.
LI8 (1.2) Un ressort entre deux points confondus est refusé (pas de
    direction) ; des points d'articulation décalés sont signalés.
================================================================================
"""
from __future__ import annotations

import numpy as np

from coeur.hub_langue import tr
from mailleur import hub_definitions_cao as dc
from mailleur import hub_maillage_cao as mc
from mailleur.hub_calcul import MOUVEMENTS, ROTATIONS

__version__ = "1.2"

TYPE2 = "/INTER/TYPE2"
# Spotflag de /INTER/TYPE2 en pénalité, ou qui y passe en cas de conflit.
SPOTFLAG_TOLERANTS = {"25", "27", "28"}
# Noms possibles de cette colonne dans les .cfg. S'il n'est pas reconnu, la
# remarque s'affiche en trop : jamais un refus ni un silence.
CHAMPS_SPOTFLAG = {"spotflag", "wflag"}
QUADRATIQUES = (10, 15, 20)


def familles(recette, role: str) -> list[str]:
    """Familles de groupes (SURF, GRNOD, GRBRIC) que la recette tire d'un rôle."""
    return list(dict.fromkeys(g.famille for g in getattr(recette, "groupes", ()) if g.role == role))


def motif_cible(recette, role: str, selection) -> str:
    """LI1. Pourquoi cette sélection ne convient pas au rôle, ou « »."""
    for famille in familles(recette, role):
        if famille == "SURF" and (not selection.faces or selection.points or selection.pieces
                                  or selection.de_maillage()):
            return tr("« {nom} » doit contenir uniquement des faces de CAO (le rôle attend une surface).").format(
                nom=selection.nom)
        if famille == "GRBRIC" and not selection.elements:
            return tr("« {nom} » doit contenir des éléments du maillage (le rôle attend un groupe de solides).").format(
                nom=selection.nom)
        if famille == "GRNOD" and selection.vide():
            return tr("« {nom} » est vide.").format(nom=selection.nom)
    return ""


def controler_cibles(contact: dict, recette, selections) -> list[str]:
    """LI1. Motifs de refus des sélections données aux rôles d'un contact."""
    par_nom = {s.nom.lower(): s for s in selections}
    motifs = []
    roles = {r.nom for r in recette.roles}
    for role, nom in contact.get("cibles", {}).items():
        if role not in roles:
            motifs.append(tr("rôle « {role} » absent de la recette ; rouvrez la fiche du contact.").format(role=role))
        elif nom.lower() in par_nom:                       # absente : dite par Definitions.problemes
            motif = motif_cible(recette, role, par_nom[nom.lower()])
            if motif:
                motifs.append(motif)
    return motifs


def controler_contact(contact: dict, recette, catalogue, table_unites, unites) -> None:
    """LI2. Compose la recette à blanc dans `unites` ; lève l'erreur du compositeur."""
    from radcoeur import rad_contacts as rk
    cibles = contact.get("cibles", {})
    existants = {g.nom: i for i, g in enumerate(recette.groupes, 1) if g.role in cibles}
    attribution = rk.attribuer_ids(recette, rk.Recensement(), 1000, 1000, 1000, 1000, existants)
    valeurs = dc.valeurs_locales(contact.get("parametres", {}), {p.nom: p for p in recette.parametres})
    rk.composer(recette, catalogue, unites, table_unites, rk.Affectation(
        pieces={r: v for r, v in contact["roles"].items() if r not in cibles},
        attribution=attribution, valeurs=valeurs, existants=existants))


def remarques_options(definitions, recettes, catalogue) -> list[str]:
    """LI5. Indicateurs hors des choix du .cfg, contact par contact (K18)."""
    from radcoeur import rad_contacts as rk
    if catalogue is None:
        return []
    par_nom, messages = {r.nom: r for r in recettes if isinstance(r, rk.Contact)}, []
    for c in definitions.contacts:
        recette = par_nom.get(c["recette"])
        if not c["actif"] or recette is None:
            continue
        messages += [f"{c['nom']} : {m}" for m in rk.remarques(recette, catalogue, _valeurs(c, recette))]
    return messages


def _valeurs(contact, recette) -> dict:
    """Valeur retenue de chaque paramètre : étude, sinon bibliothèque, sinon None."""
    disponibles = {p.nom: p for p in getattr(recette, "parametres", ())}
    try:
        locales = dc.valeurs_locales(contact.get("parametres", {}), disponibles)
    except dc.ErreurDefinitions:
        locales = {}                                # refus déjà dit par les affectations
    return {nom: locales.get(nom, p.defaut) for nom, p in disponibles.items()}


def _cotes_type2(recette, interface, valeurs):
    """(groupe secondaire, groupe principal, tolérant) d'un /INTER/TYPE2.

    Les deux premiers groupes cités sont, dans l'ordre de la carte, les nœuds
    secondaires puis la surface principale. `valeurs` : paramètres retenus,
    Spotflag pouvant en être un."""
    groupes, tolerant = [], False
    for ligne in interface.lignes:
        for champ, source in zip(ligne.champs, ligne.sources):
            if source.startswith("@groupe:"):
                groupes.append(recette.groupe(source[len("@groupe:"):]))
            elif champ.lower() in CHAMPS_SPOTFLAG and source.startswith("="):
                tolerant = source[1:].strip() in SPOTFLAG_TOLERANTS
            elif champ.lower() in CHAMPS_SPOTFLAG and source.startswith("@parametre:"):
                valeur = valeurs.get(source[len("@parametre:"):])
                tolerant = valeur is not None and f"{valeur:g}" in SPOTFLAG_TOLERANTS
    return (*(groupes + [None, None])[:2], tolerant)


def _cumuls_type2(collages) -> list[str]:
    """LI7. `collages` : (nom, nœuds secondaires, nœuds principaux), hors pénalité."""
    remarques = []
    for i, (a, secondaires_a, principaux_a) in enumerate(collages):
        for b, secondaires_b, principaux_b in collages[i + 1:]:
            communs = len(np.intersect1d(secondaires_a, secondaires_b))
            if communs:
                remarques.append(tr("{a} et {b} : {n} nœud(s) secondaire(s) communs à deux /INTER/TYPE2.").format(
                    a=a, b=b, n=communs))
            ab = len(np.intersect1d(secondaires_a, principaux_b))
            ba = len(np.intersect1d(secondaires_b, principaux_a))
            if ab and ba:
                remarques.append(tr("{a} et {b} : ces /INTER/TYPE2 dépendent l'un de l'autre (boucle). Inversez les "
                                    "rôles de l'un des deux.").format(a=a, b=b))
            elif ab or ba:
                premier, second = (a, b) if ab else (b, a)
                remarques.append(tr("{a} : des nœuds secondaires sont sur la surface principale de « {b} » (chaîne de "
                                    "/INTER/TYPE2). Vérifiez les messages du Starter.").format(a=premier, b=second))
    return remarques


def _articulations(definitions, m, de_selection) -> tuple[list[str], list[str]]:
    """LI8. (refus, remarques) sur la position des points des articulations actives."""
    from mailleur import hub_articulations as ha
    refus, remarques = [], []

    def position(nom):
        r = definitions.reference_nommee(nom)
        if r is None or not r["actif"]:
            return None
        if r["mode"] == dc.CENTRE:
            rangs = de_selection(r["selection"])
            return (m.noeuds[rangs].min(axis=0) + m.noeuds[rangs].max(axis=0)) / 2 if len(rangs) else None
        return np.array([dc._nombre(v) for v in r["xyz"]])

    tolerance = 1e-6 * float(np.linalg.norm(m.noeuds.max(axis=0) - m.noeuds.min(axis=0)))
    for l in (l for l in definitions.articulations if l["actif"]):
        try:
            a, b = position(l["a"]), position(l["b"])
            if a is not None and b is not None:
                non, note = ha.geometrie(l, a, b, tolerance)
                refus += non
                remarques += note
        except ValueError:
            continue                                    # déjà refusé par Definitions.problemes
    return refus, remarques


def interactions(definitions, m, selections, recettes=(), pieces_de_face=None,
                 charges=()) -> tuple[list[str], list[str]]:
    """LI3, LI4, LI7, LI8. (refus, remarques) lus dans le maillage `m`.

    `charges` : chargements du calcul, pour les mouvements imposés.

    Les sélections à réparer ou d'un autre maillage sont ignorées ici : les
    contrôles de l'export les refusent déjà par leur nom. `pieces_de_face` :
    pièces de chaque face CAO, comme pour l'écriture des /SURF/SEG."""
    refus, remarques = [], []
    par_nom = {s.nom.lower(): s for s in selections}
    empreinte = m.empreinte() if any(s.de_maillage() for s in selections) else ""
    cache: dict[str, np.ndarray] = {}

    def de_selection(nom):
        cle = nom.lower()
        if cle not in cache:
            s = par_nom.get(cle)
            rangs = np.zeros(0, dtype=np.int64)
            if s is not None and not s.a_reparer() and (not s.de_maillage() or s.empreinte_maillage == empreinte):
                rangs = m.noeuds_de_selection(*s.cibles())[0]
            cache[cle] = rangs
        return cache[cle]

    def de_role(contact, role):
        if role in contact.get("cibles", {}):
            return de_selection(contact["cibles"][role])
        return m.noeuds_de_selection(pieces=contact["roles"].get(role, ()))[0]

    # --- liaisons rigides entre elles --------------------------------------------
    esclaves = []
    for r in definitions.rigides:
        if r["actif"] and r["genre"] in (dc.RBODY, dc.RBE2) and r["selections"]:
            ddl = np.ones(6, bool) if r["genre"] == dc.RBODY else np.array(r["ddl"], bool)
            esclaves.append((r, np.unique(np.concatenate([de_selection(n) for n in r["selections"]])), ddl))
    for i, (a, noeuds_a, ddl_a) in enumerate(esclaves):
        for b, noeuds_b, ddl_b in esclaves[i + 1:]:
            communs = np.intersect1d(noeuds_a, noeuds_b)
            if len(communs) and (ddl_a & ddl_b).any():
                refus.append(tr("{a} : {n} nœud(s) déjà lié(s) par « {b} » sur les mêmes degrés de liberté "
                                "(nœud {exemple}). Séparez les sélections.").format(
                                    a=b["nom"], b=a["nom"], n=len(communs), exemple=int(m.noeuds_ids[communs[0]])))
    # --- blocages posés sur des nœuds esclaves ------------------------------------
    blocages = []
    for c in definitions.conditions:
        if c["actif"] and c["genre"] == dc.BCS:
            noeuds = de_selection(c["selection"]) if c["selection"] else m.noeuds_de_selection(pieces=c["pieces"])[0]
            ddl = np.array(c["ddl"], bool)
            if c.get("repere") is not None:                # axes quelconques : par famille
                ddl = np.repeat([ddl[:3].any(), ddl[3:].any()], 3)
            blocages.append((c, noeuds, ddl))
    for c, noeuds, ddl in blocages:
        for r, lies, ddl_r in esclaves:
            if (ddl & ddl_r).any() and len(np.intersect1d(noeuds, lies)):
                remarques.append(tr("{a} : bloque des nœuds liés par « {b} ». Bloquez plutôt le point de "
                                    "référence.").format(a=c["nom"], b=r["nom"]))
    # --- mouvements imposés sur des nœuds esclaves (LI7) ---------------------------
    imposes = [(c, de_selection(c["selection"])) for c in charges
               if c.get("actif", True) and c["genre"] in MOUVEMENTS]
    for c, noeuds in imposes:
        for r, lies, ddl_r in esclaves:
            tournant = c["genre"] in ROTATIONS
            if ddl_r[3:].any() if tournant else ddl_r[:3].any():
                if len(np.intersect1d(noeuds, lies)):
                    remarques.append(tr("{a} : impose un mouvement à des nœuds liés par « {b} ». Appliquez-le plutôt "
                                        "au point de référence.").format(a=c["nom"], b=r["nom"]))
    collages = []                                       # LI7 : /INTER/TYPE2 cinématiques
    # --- contacts ----------------------------------------------------------------
    par_recette = {r.nom: r for r in recettes}
    for c in definitions.contacts:
        recette = par_recette.get(c["recette"])
        if not c["actif"] or recette is None:
            continue
        for role, nom in c.get("cibles", {}).items():
            rangs = de_selection(nom)
            if any(g.role == role and g.mot_cle == "/SURF/PART/ALL" for g in getattr(recette, "groupes", ())):  # LI6
                remarques.append(tr("{a} : ce type suit aussi les faces internes mises à nu par l'érosion. Avec la "
                                    "sélection « {s} », seule la peau choisie est en contact. Affectez la pièce "
                                    "entière pour les garder.").format(a=c["nom"], s=nom))
            if "SURF" in familles(recette, role) and len(rangs):
                faces = par_nom[nom.lower()].numeros()
                cotes, _ = mc.faces_d_elements(m, faces, mc._pieces_de(faces, pieces_de_face))
                if len(cotes) > np.isin(m.peau_faces, faces).sum():        # pas de normale unique
                    refus.append(tr("{nom} : « {selection} » doit être une surface maillée d'un seul côté.").format(
                        nom=c["nom"], selection=nom))
                k = np.isin(m.elements, rangs[rangs >= 0]).sum(axis=1) >= 3
                if np.isin(m.elements_types[k], QUADRATIQUES).any():
                    remarques.append(tr("{a} : la surface « {s} » porte des éléments du second ordre ; ses segments "
                                        "sont écrits sur les nœuds de coin seulement.").format(a=c["nom"], s=nom))
        for interface in getattr(recette, "interfaces", ()):
            if interface.mot_cle != TYPE2:
                continue
            secondaire, principal, tolerant = _cotes_type2(recette, interface, _valeurs(c, recette))
            if secondaire is None:
                continue
            noeuds = de_role(c, secondaire.role)
            if principal is not None and len(np.intersect1d(noeuds, de_role(c, principal.role))):
                remarques.append(tr("{a} : les deux côtés du /INTER/TYPE2 ont des nœuds communs. Une paire déjà "
                                    "collée dans le maillage n'a pas besoin de cette liaison.").format(a=c["nom"]))
            if tolerant:
                continue
            collages.append((c["nom"], noeuds, de_role(c, principal.role) if principal is not None
                             else np.zeros(0, dtype=np.int64)))
            autres = [(r["nom"], n) for r, n, _ in esclaves] + [(b["nom"], n) for b, n, _ in blocages]
            autres += [(i["nom"], n) for i, n in imposes]
            for nom, pris in autres:
                if len(np.intersect1d(noeuds, pris)):
                    remarques.append(tr("{a} : des nœuds secondaires du /INTER/TYPE2 sont aussi tenus par « {b} ». "
                                        "Conditions cinématiques à vérifier (Spotflag 27 ou 28).").format(
                                            a=c["nom"], b=nom))
    remarques += _cumuls_type2(collages)
    refus_a, remarques_a = _articulations(definitions, m, de_selection)
    return refus + refus_a, remarques + remarques_a
