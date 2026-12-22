# -*- coding: utf-8 -*-
"""SimulHub — identités CAO — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-20)

IC1 Les propriétés suivent les mêmes UUID que les affectations de matériau.

Les UUID sont les références du .shm v2. Les tags sont des projections
temporaires pour les widgets et l'export. Un tag négatif est une référence
orpheline, jamais un volume Gmsh. Les orphelins restent dans le registre
jusqu'à réaffectation explicite ; ils ne participent plus au rapprochement.

Une signature est un indice géométrique, non une preuve d'identité CAO.
Aucun rapprochement par nom seul, ordre d'import ou proximité.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from collections import defaultdict
from copy import deepcopy


__version__ = "1.3"


def signature_piece(geometrie, tag: int) -> str:
    """Signature indépendante des tags, de préférence issue d'OpenCASCADE.

    Le repli sur la triangulation est strict : un changement de triangulation
    peut empêcher une reconnaissance, mais une boîte seule ne suffit pas.
    """
    import numpy as np

    piece = geometrie.pieces[int(tag)]
    nom = str(piece.nom or "").strip()
    if nom == f"Solide {tag}":
        nom = ""  # libellé de secours de l'ouvrier, dépendant du tag
    if piece.signature_occ:
        donnees = ["occ1", nom, piece.signature_occ]
    else:
        faces = []
        for f in piece.faces:
            if f not in geometrie.faces:
                return ""
            rangs = geometrie.triangles_de_faces([f])
            if not len(rangs):
                return ""
            xyz = np.asarray(geometrie.points[geometrie.triangles[rangs]], dtype=float)
            if not np.isfinite(xyz).all():
                return ""
            triangles = sorted(tuple(sorted(tuple(round(float(v), 9) for v in p)
                                             for p in tri)) for tri in xyz)
            faces.append((geometrie.faces[f].genre, triangles))
        if not faces:
            return ""
        donnees = ["tri1", nom, sorted(faces)]
    brut = json.dumps(donnees, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(brut).hexdigest()


def nouvelles_identites(geometrie) -> list[dict]:
    """Construit le registre des pièces courantes (y compris les surfaces libres)."""
    return [
        {"id": str(uuid.uuid4()), "tag": int(tag),
         "nom": str(piece.nom or ""), "signature": signature_piece(geometrie, tag)}
        for tag, piece in sorted(geometrie.pieces.items())
    ]


def reconcilier(anciennes: list[dict] | None, geometrie, tags_fiables=False) -> dict:
    """Garde uniquement les signatures uniques, ou le tag sur import identique.

    tags_fiables exige même contenu CAO, même version Gmsh et même table
    complète de signatures non vides. Les orphelins ne sont pas candidats.
    """
    anciennes = [p for p in (anciennes or []) if p["tag"] >= 0]
    actuelles = nouvelles_identites(geometrie)
    par_signature_ancienne = defaultdict(list)
    par_signature_actuelle = defaultdict(list)
    for ligne in anciennes:
        if ligne["signature"]:
            par_signature_ancienne[ligne["signature"]].append(ligne)
    for ligne in actuelles:
        if ligne["signature"]:
            par_signature_actuelle[ligne["signature"]].append(ligne)
    avant = {p["tag"]: p["signature"] for p in anciennes}
    apres = {p["tag"]: p["signature"] for p in actuelles}
    tags_fiables = tags_fiables and avant == apres and all(avant.values())
    conservees, ambiguës, utilisees = [], [], set()

    def garder(courant, precedent):
        courant["id"] = precedent["id"]
        utilisees.add(precedent["id"])
        conservees.append({"id": courant["id"], "ancien_tag": precedent["tag"],
                           "nouveau_tag": courant["tag"], "nom": courant["nom"]})

    if tags_fiables:
        index = {p["tag"]: p for p in anciennes}
        for courant in actuelles:
            garder(courant, index[courant["tag"]])
    else:
        for signature, candidates in par_signature_actuelle.items():
            precedentes = par_signature_ancienne.get(signature, [])
            if len(candidates) == 1 and len(precedentes) == 1:
                garder(candidates[0], precedentes[0])
            elif precedentes:
                ambiguës.append({"signature": signature,
                                 "anciens": [p["tag"] for p in precedentes],
                                 "nouveaux": [c["tag"] for c in candidates]})
    return {"identites": actuelles, "conservees": conservees,
            "nouvelles": [c["tag"] for c in actuelles if c["id"] not in utilisees],
            "perdues": [p["tag"] for p in anciennes if p["id"] not in utilisees],
            "ambigues": ambiguës}


def valider_registre(registre: list[dict]) -> None:
    """Un UUID et un tag de projection uniques par ligne, sinon ValueError."""
    ids, tags = set(), set()
    for p in registre:
        identifiant, tag = p["id"], p["tag"]
        if (not isinstance(identifiant, str) or str(uuid.UUID(identifiant)) != identifiant
                or type(tag) is not int or identifiant in ids or tag in tags
                or not isinstance(p["nom"], str) or not isinstance(p["signature"], str)):
            raise ValueError("registre des identités CAO invalide")
        ids.add(identifiant)
        tags.add(tag)


def transformer_definitions(definitions: dict, convertir) -> dict:
    """Transforme toutes les références directes sans modifier les autres champs."""
    copie = deepcopy(definitions)
    for famille in ("materiaux", "conditions", "proprietes"):
        for ligne in copie.get(famille, []):
            if "pieces" in ligne:
                ligne["pieces"] = [convertir(p) for p in ligne["pieces"]]
    for ligne in copie.get("contacts", []):
        if "roles" in ligne:
            ligne["roles"] = {r: [convertir(p) for p in pieces]
                              for r, pieces in ligne["roles"].items()}
    return copie


def orpheline(registre: list[dict], ancienne: dict) -> dict:
    """Réserve un tag négatif unique sans réutiliser l'identité d'une autre pièce."""
    ligne = dict(ancienne)
    ligne["tag"] = min([0] + [p["tag"] for p in registre]) - 1
    registre.append(ligne)
    return ligne


# IC2 : identités des faces et sommets. Les signatures sont indépendantes
# des tags. Pour les références créées sur un import vérifié, les UUID des
# pièces parentes sont conservés en plus de la signature géométrique.

def signature_face(geometrie, tag: int) -> str:
    import numpy as np
    face = geometrie.faces.get(int(tag))
    if face is None:
        return ""
    if face.signature_occ:
        return "occ:" + face.signature_occ
    rangs = geometrie.triangles_de_faces([tag])
    if not len(rangs):
        return ""
    xyz = np.asarray(geometrie.points[geometrie.triangles[rangs]], dtype=float)
    if not np.isfinite(xyz).all():
        return ""
    triangles = sorted(tuple(sorted(tuple(round(float(v), 9) for v in p) for p in tri)) for tri in xyz)
    return "tri:" + hashlib.sha256(json.dumps([face.genre, triangles], separators=(",", ":")).encode()).hexdigest()


def parents_faces(geometrie, tags, identites) -> tuple[str, ...]:
    """UUID des pièces adjacentes, jamais les tags (IC2)."""
    par_tag = {p["tag"]: p["id"] for p in (identites or []) if p["tag"] >= 0}
    tags_pieces = {p for t in tags if t in geometrie.faces for p in (geometrie.faces[t].pieces or (0,))}
    if tags_pieces - par_tag.keys():
        return ()
    return tuple(sorted(par_tag[p] for p in tags_pieces))


def signature_sommet(geometrie, tag: int, signatures=None) -> str:
    """Position absolue et incidence des faces si la topologie est connue.
    En absence de topologie, une position seule n'est jamais suffisante
    pour départager plusieurs sommets coïncidents.
    """
    import numpy as np
    indices = np.flatnonzero(geometrie.sommets_tags == int(tag))
    if len(indices) != 1:
        return ""
    xyz = geometrie.sommets[indices[0]]
    if not np.isfinite(xyz).all():
        return ""
    faces = geometrie.sommets_faces.get(int(tag), ())
    sigs = sorted((signatures[f] if signatures is not None else signature_face(geometrie, f)) for f in faces)
    if not all(sigs):
        return ""
    return "pt:" + hashlib.sha256(json.dumps([[round(float(v), 9) for v in xyz], sigs],
                                            separators=(",", ":")).encode()).hexdigest()
