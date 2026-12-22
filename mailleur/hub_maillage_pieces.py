"""SimulHub — maillage indépendant des volumes, version 1.2 (2026-12-22, M8 phase 2 : taille progressive près des pyramides ; 1.1 : tailles locales et raffinements).

Gmsh applique setOrder au modèle entier. On isole donc les pièces libres
et on ne garde ensemble que les volumes reliés par une interface conforme.
"""
from __future__ import annotations

import numpy as np

from mailleur import hub_maillage_cao as mc


def _groupes(volumes, voisins, liaisons):
    graphe = {v: set() for v in sorted(volumes)}
    for l in liaisons:
        if l["genre"] == "collee":
            groupe = voisins[int(l["a"])] | voisins[int(l["b"])]
            for v in groupe:
                graphe[v].update(groupe)
    while graphe:
        reste, groupe = {next(iter(graphe))}, set()
        while reste:
            v = reste.pop()
            groupe.add(v)
            reste.update(graphe.pop(v) - groupe)
        yield groupe


def mailler(gmsh, entree, reglages, mailler_groupe):
    """Séparer avant fragmentation. Un contact ne fusionne jamais les nœuds."""
    modele = gmsh.model
    params = {int(t): v for t, v in reglages["par_piece"].items()}
    modele.add("inventaire")
    modele.occ.importShapes(str(entree))
    modele.occ.synchronize()
    volumes = {v for _, v in modele.getEntities(3)}
    voisins = {f: set(map(int, modele.getAdjacencies(2, f)[0])) for _, f in modele.getEntities(2)}
    modele.remove()
    if not volumes:
        raise RuntimeError("SANS_VOLUME aucun volume dans ce fichier")
    if set(params) != volumes:
        raise RuntimeError("MAILLAGE pièces différentes des réglages enregistrés, relisez la CAO")
    liaisons = reglages.get("liaisons", [])
    resultats = []
    for groupe in _groupes(volumes, voisins, liaisons):
        locaux = {v: params[v] for v in sorted(groupe)}
        if len({r["ordre"] for r in locaux.values()}) != 1:
            raise RuntimeError(f"MAILLAGE pièces collées {sorted(groupe)} : choisissez le même ordre "
                               "sur ces pièces pour partager les nœuds de l’interface")
        faces = {f for f, parents in voisins.items() if parents & groupe}
        # Ces bornes laissent passer toutes les tailles locales. Les limites
        # propres à chaque entité sont appliquées juste avant generate().
        options = dict(reglages, par_piece=locaux, ordre=locaux[min(groupe)]["ordre"],
                       taille=max(r["taille"] for r in locaux.values()),
                       taille_min=min(r["taille_min"] for r in locaux.values()),
                       finesse=max(r["finesse"] for r in locaux.values()),
                       liaisons=[l for l in liaisons if l["a"] in faces and l["b"] in faces])
        options["raffinements"] = [dict(r, faces=[f for f in r["faces"] if f in faces])
                                   for r in reglages.get("raffinements", []) if faces.intersection(r["faces"])]
        if options["raffinements"]:
            options["taille_min"] = min(options["taille_min"], *(float(r["taille"]) for r in options["raffinements"]))
        options["balayages"] = []
        for i, ligne in enumerate(mc.balayages_lus(reglages), 1):
            sources = [f for f in ligne["faces"] if f["face"] in faces]
            if sources:
                options["balayages"].append(dict(ligne, nom=ligne["nom"] or str(i), faces=sources))
        try:
            resultats.append(mailler_groupe(gmsh, entree, options))
        finally:
            for nom in ("simulhub", "reference"):
                if nom in modele.list():
                    modele.setCurrent(nom)
                    modele.remove()
    return _assembler(resultats, reglages)


def tailles_heterogenes(reglages):
    """Le groupe conforme ne doit pas propager la finesse d'un volume à tous."""
    params = reglages.get("par_piece", {})
    return len({(v["taille"], v["taille_min"], v["finesse"]) for v in params.values()}) > 1


def taille_volume(reglages, origines):
    """Une taille par volume OCC ; un fragment commun garde la plus fine."""
    params = reglages.get("par_piece")
    if params:
        return min(params[t]["taille"] for t in origines)
    return reglages["taille"]  # appels historiques sans fiches par pièce


def balayages_automatiques(gmsh, reglages, volumes, visees, origines, ligne):
    """Regrouper les volumes par taille demandée, pas par taille minimale globale.

    Une ligne imposant des couches ou une taille explicite conserve son sens.
    Les volumes qui ont les mêmes tailles restent traités ensemble.
    """
    groupes = {}
    couches = int(ligne.get("couches", 0))
    for volume in sorted(volumes):
        taille = 0. if couches > 0 else float(ligne.get("taille") or taille_volume(reglages, origines[volume]))
        groupes.setdefault(taille, []).append(volume)
    resultat = set()
    for taille, tags in groupes.items():
        ensemble = set(tags)
        resultat.update(gmsh.model.mesh.setExtrudedAutomatic(
            [(3, v) for v in tags] + [(2, f) for f, touches in visees.items() if touches & ensemble],
            numElements=[couches] if couches > 0 else [], recombine=True, size=taille))
    return resultat


def _fermeture(modele, entites):
    """Entités et leur bord, sans annulation des interfaces communes."""
    entites = set(entites)
    while entites:
        yield from entites
        entites = {(d, abs(t)) for d, t in modele.getBoundary(
            sorted(entites), combined=False, oriented=False)} if any(d for d, _ in entites) else set()


def tailles_locales(gmsh, reglages, origines, faces_origine=None, progressifs=()):
    """Contraintes propres aux entités, y compris les raffinements explicites.

    La taille la plus fine ne prévaut que sur une entité partagée. Le facteur
    de courbure ne doit pas agrandir un raffinement prescrit sur une face.
    Les volumes de groupes hétérogènes utilisent leur taille propre, sans
    propager uniformément la taille des surfaces adjacentes. Exception :
    les volumes `progressifs` (pyramides, OG19 de l'ouvrier) suivent la taille
    de leurs surfaces, sinon de gros tétraèdres touchent de petites pyramides.
    """
    params = reglages.get("par_piece", {})
    if not params:
        return False
    limites = {}
    for volume, tags in origines.items():
        for entite in _fermeture(gmsh.model, [(3, volume)]):
            limites.setdefault(entite, set()).update(tags)
    finesse = reglages["finesse"]
    bornes = {cle: [(params[t]["taille_min"], params[t]["taille"], finesse / params[t]["finesse"])
                    for t in tags] for cle, tags in limites.items()}
    raffinements = {}
    for r in reglages.get("raffinements", []):
        faces = set(r["faces"])
        cibles = [(2, f) for f, anciens in (faces_origine or {}).items() if faces.intersection(anciens)]
        for cle in _fermeture(gmsh.model, cibles):
            raffinements[cle] = min(raffinements.get(cle, float("inf")), float(r["taille"]))
    heterogene = tailles_heterogenes(reglages)

    def dimension(dim, tag, x, y, z, lc):
        cle = (dim, tag)
        valeurs = bornes.get(cle)
        if not valeurs:
            return lc
        if dim == 3 and heterogene:
            # La transition des éléments conformes reste assurée par Gmsh.
            maxi = min(maxi for _, maxi, _ in valeurs)
            return min(maxi, lc) if tag in progressifs else maxi
        taille = min(max(mini, min(maxi, lc * ratio)) for mini, maxi, ratio in valeurs)
        # Une consigne locale explicite peut descendre sous la taille mini
        # usuelle ; elle ne s'applique qu'à cette face et ses sous-entités.
        return min(taille, raffinements.get(cle, float("inf")))

    gmsh.model.mesh.setSizeCallback(dimension)
    return True


def _assembler(blocs, reglages):
    """Les connectivités emploient des rangs locaux. Ne jamais décaler le -1
    de remplissage, ni dédupliquer des points de contact par coordonnées."""
    if len(blocs) == 1:
        blocs[0].reglages = dict(reglages)
        return blocs[0]
    largeur = max(b.elements.shape[1] for b in blocs)
    elements, peau, faces, rapport = [], [], {}, {}
    depart = 0
    for b in blocs:
        decalage = np.where(b.elements >= 0, b.elements + depart, -1)
        elements.append(np.pad(decalage, ((0, 0), (0, largeur - decalage.shape[1])), constant_values=-1))
        peau.append(np.where(b.peau >= 0, b.peau + depart, -1))
        for i, tag in enumerate(b.faces_tags):
            faces.setdefault(tag, []).append(b.faces_noeuds[b.faces_debuts[i]:b.faces_debuts[i+1]] + depart)
        for nom, ligne in b.rapport.items():
            total = rapport.setdefault(nom, {})
            for cle, valeurs in ligne.items():
                total[cle] = sorted(set(total.get(cle, [])) | set(valeurs))
        depart += len(b.noeuds)
    tags = sorted(faces)
    noeuds_faces = [np.concatenate(faces[t]) for t in tags]
    ordres = {b.ordre for b in blocs}

    def joindre(attribut):
        return np.concatenate([getattr(b, attribut) for b in blocs])

    return mc.MaillageCAO(
        ordre=ordres.pop() if len(ordres) == 1 else 0,  # 0 = ordres mixtes
        noeuds_ids=np.arange(1, depart + 1), noeuds=joindre("noeuds"),
        elements_ids=np.arange(1, 1 + sum(len(b.elements) for b in blocs)),
        elements=np.vstack(elements), elements_types=joindre("elements_types"),
        elements_pieces=joindre("elements_pieces"), qualites=joindre("qualites"),
        faces_tags=np.asarray(tags), faces_debuts=np.cumsum([0] + list(map(len, noeuds_faces))),
        faces_noeuds=np.concatenate(noeuds_faces), peau=np.vstack(peau), peau_faces=joindre("peau_faces"),
        reglages=dict(reglages), version_gmsh=blocs[0].version_gmsh, rapport=rapport,
        avertissements=[a for b in blocs for a in b.avertissements])
