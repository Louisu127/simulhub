"""SimulHub — maillage indépendant des volumes, version 1.0.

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


def tailles_locales(gmsh, reglages, origines):
    """Aux interfaces, la plus petite taille demandée prévaut."""
    params = reglages.get("par_piece", {})
    if len(params) < 2 or all(v == next(iter(params.values())) for v in params.values()):
        return False
    limites = {}
    for volume, tags in origines.items():
        entites = {(3, volume)}
        for dimension in (3, 2, 1, 0):
            for entite in entites:
                limites.setdefault(entite, set()).update(tags)
            if dimension and entites:
                entites = set(gmsh.model.getBoundary(list(entites), combined=False, oriented=False))
    finesse = reglages["finesse"]
    bornes = {cle: [(params[t]["taille_min"], params[t]["taille"], finesse / params[t]["finesse"])
                    for t in tags] for cle, tags in limites.items()}

    def dimension(dim, tag, x, y, z, lc):
        valeurs = bornes.get((dim, tag))
        if not valeurs:
            return lc
        return min(max(mini, min(maxi, lc * ratio)) for mini, maxi, ratio in valeurs)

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
