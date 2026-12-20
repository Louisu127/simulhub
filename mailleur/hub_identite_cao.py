# -*- coding: utf-8 -*-
"""
Identité persistante des volumes CAO.

Les tags Gmsh sont des identifiants locaux à une lecture OpenCASCADE, pas des
identifiants métier. Ce module conserve un UUID SimulHub par volume et tente
de retrouver les volumes après relecture de la CAO.

La première version est volontairement conservatrice : une correspondance
automatique n'est acceptée que si la signature géométrique est identique et
unique. Une pièce modifiée ou ambiguë reçoit une nouvelle identité ; elle
n'est jamais associée arbitrairement à une ancienne pièce.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from collections import defaultdict


def signature_piece(geometrie, tag: int) -> str:
    """Empreinte géométrique stable pour une pièce, indépendante des tags de faces.

    Elle combine le nom, les types de faces, leur nombre et la boîte englobante
    des triangles d'affichage. C'est un critère de reconnaissance conservateur,
    pas une preuve d'identité topologique.
    """
    import numpy as np

    piece = geometrie.pieces[int(tag)]
    genres = sorted(
        geometrie.faces[f].genre
        for f in piece.faces
        if f in geometrie.faces
    )
    rangs = np.flatnonzero(np.isin(geometrie.faces_triangles,
                                   np.asarray(piece.faces, dtype=np.int64)))
    if len(rangs):
        indices = geometrie.triangles[rangs].reshape(-1)
        xyz = np.asarray(geometrie.points[indices], dtype=float)
        boite = np.concatenate((xyz.min(axis=0), xyz.max(axis=0)))
        boite = [round(float(v), 6) for v in boite]
    else:
        boite = None
    donnees = {
        "nom": str(piece.nom or "").strip(),
        "genres": genres,
        "nombre_faces": len(piece.faces),
        "boite": boite,
    }
    brut = json.dumps(donnees, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(brut).hexdigest()


def nouvelles_identites(geometrie) -> list[dict]:
    """Crée un registre d'identités pour une géométrie qui n'en possède pas."""
    return [
        {"id": str(uuid.uuid4()), "tag": int(tag),
         "nom": str(piece.nom or ""), "signature": signature_piece(geometrie, tag)}
        for tag, piece in sorted(geometrie.pieces.items()) if int(tag) != 0
    ]


def reconcilier(anciennes: list[dict] | None, geometrie) -> dict:
    """Réconcilie le registre et rend le nouveau registre + diagnostic.

    Les signatures présentes une seule fois de chaque côté conservent leur
    UUID. Les correspondances multiples ou absentes sont déclarées, jamais
    résolues par ordre de tag.
    """
    anciennes = list(anciennes or [])
    actuelles = nouvelles_identites(geometrie)
    par_signature_ancienne = defaultdict(list)
    par_signature_actuelle = defaultdict(list)
    for ligne in anciennes:
        if ligne.get("signature"):
            par_signature_ancienne[ligne["signature"]].append(ligne)
    for ligne in actuelles:
        par_signature_actuelle[ligne["signature"]].append(ligne)

    conservees, nouvelles, ambiguës, utilisees = [], [], [], set()
    for signature, candidates in par_signature_actuelle.items():
        precedentes = par_signature_ancienne.get(signature, [])
        if len(candidates) == 1 and len(precedentes) == 1:
            courant, precedent = candidates[0], precedentes[0]
            courant["id"] = precedent["id"]
            conservees.append({"id": courant["id"], "ancien_tag": precedent.get("tag"),
                               "nouveau_tag": courant["tag"], "nom": courant["nom"]})
            utilisees.add(precedent["id"])
        elif len(precedentes) > 1 or len(candidates) > 1:
            ambiguës.append({"signature": signature,
                             "anciens": [p.get("tag") for p in precedentes],
                             "nouveaux": [c["tag"] for c in candidates]})
        else:
            nouvelles.extend(c["tag"] for c in candidates)

    perdues = [p for p in anciennes if p.get("id") not in utilisees
               and not any(p in groupe for groupe in par_signature_ancienne.values())]
    # Les anciennes signatures non retrouvées sont des pièces disparues/modifiées.
    signatures_actuelles = set(par_signature_actuelle)
    perdues = [p for p in anciennes if p.get("signature") not in signatures_actuelles]
    return {"identites": actuelles, "conservees": conservees,
            "nouvelles": nouvelles, "perdues": [p.get("tag") for p in perdues],
            "ambigues": ambiguës}
