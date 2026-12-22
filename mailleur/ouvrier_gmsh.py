# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — ouvrier_gmsh.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.13 (2026-12-22 : révolution complète reprise par la coupe, OG20) ; 1.12 (2026-12-22, M8 phase 2 : hexas collés à des tétras, OG19) ; 1.11 (M8, pyramides linéaires natives) ; 1.10 (tailles et balayages locaux) ; 1.9 (maillage par pièce) ; 1.8 (M8, prismes quadratiques) ; 1.7 (OG18, révolutions collées) ; 1.6 (révolution explicite de secours, OG17) ; 1.5 (signature OCC, contrôle des volumes importés) ; 1.4 (2026-12-19 : lignes de balayage, OG16, arbre de construction) ; 1.3 (2026-12-19 : assemblages et révolution complète, OG13–OG15, lots M5 et M6b) ; 1.2 (2026-12-19 : hexas par balayage, OG11–OG12, lot M6a) ; 1.1 (2026-12-19 : commande « mailler », OG8–OG10, lot M3) ; 1.0 (2026-12-19 : chantier mailleur, lot M1, OG1–OG7 ; noms génériques d'exportateur écartés)
================================================================================

ROLE DU MODULE
--------------
Programme « ouvrier » lancé dans un PROCESSUS SÉPARÉ par mailleur/hub_lanceur.
C'est le SEUL module de SimulHub qui importe gmsh. Il lit un fichier CAO
(STEP, IGES, BREP), le triangule grossièrement pour l'affichage (chaque
triangle garde le numéro de sa face CAO), et écrit le résultat au format de
mailleur/hub_geometrie (.npz).

    python -m mailleur.ouvrier_gmsh geometrie <fichier CAO> <sortie .npz> [--finesse N]
    python -m mailleur.ouvrier_gmsh mailler <fichier CAO> <sortie .npz> <réglages .json>

(1.1) « mailler » fait un maillage VOLUMIQUE tétraédrique et écrit le format
de mailleur/hub_maillage_cao (.npz). Les réglages (.json écrit par
hub_lanceur) : par_piece associe à chaque numéro de volume ses valeurs
taille, taille_min, ordre, finesse (anciens fichiers : à la racine). Les
volumes libres sont indépendants, les collages gardent leurs interfaces.
raffinements =
[{"faces": [numéros CAO], "taille": t}], (1.2) hexas = [numéros des faces
sources], couches = nombre de couches (0 : d'après la taille) ; (1.4)
balayages = lignes [{"nom", "genre", "faces", "couches", "taille",
"complet", "axe"}] (MC18), qui remplacent hexas et couches.

(hub_lanceur ne passe pas par « -m » : il met la racine de SimulHub en tête
de sys.path dans la commande, seul moyen qui marche dans le Python
embeddable, voir LM2.)

PROTOCOLE (OG2)
---------------
Une ligne par message sur la sortie standard, en UTF-8 :
    AVANCEMENT <texte>      étape en cours (affichée par l'interface)
    AVERTISSEMENT <texte>   remarque de Gmsh, gardée dans la géométrie
    ERREUR <code> <texte>   échec ; le processus sort avec un code non nul
    OK <chemin>             succès ; le fichier est écrit
Codes de sortie : 0 succès, 2 lecture ou triangulation impossible, 3 gmsh
absent, 4 arguments faux.

INVARIANTS
----------
OG1 Seul module qui importe gmsh, et seulement dans `principal` : importer ce
    module (tests, outils) ne demande pas gmsh.
OG2 Protocole ci-dessus, une ligne par message ; jamais de saisie attendue.
OG3 N'écrit QUE le fichier de sortie demandé (par hub_geometrie.ecrire,
    fichier temporaire renommé). Ne touche jamais au fichier CAO.
OG4 La triangulation est faite pour l'AFFICHAGE : finesse réglée par la
    courbure (`--finesse` éléments par tour, 16 par défaut) et par la taille
    de la pièce ; ce n'est pas un maillage de calcul.
OG5 Une face que Gmsh ne sait pas trianguler n'arrête pas tout : l'erreur
    est rapportée en avertissement et la face reste dans la géométrie, sans
    triangle (GT3 de hub_geometrie).
OG8 (1.1) « mailler » relit la CAO avec les MÊMES options que « geometrie »
    (OCCImportLabels) et sans fusion des volumes : les numéros de faces sont
    ceux de la géométrie affichée (MC2 de hub_maillage_cao).
OG9 (1.1) Raffinement local : la taille demandée est posée sur les sommets
    CAO des faces de la sélection (setSize) et s'étend dans le volume
    (MeshSizeExtendFromBoundary). C'est simple et robuste, mais grossier :
    la face entière n'est pas forcée à cette taille si elle est grande.
OG10 (1.1) Une CAO sans volume (surfaces seules) est refusée en clair : le
    maillage de coques n'est pas encore prévu.
OG11 (1.2) Hexas (MC12 de hub_maillage_cao) : chaque face source est
    recombinée en quadrangles (setRecombine, algorithme « Blossom complet »,
    le seul qui n'a laissé aucun triangle aux essais), puis les volumes qui
    la touchent sont confiés à setExtrudedAutomatic (Gmsh 5.0) : ceux qui
    sont des balayages de la source sont maillés en couches d'hexaèdres
    (prismes là où la source garde des triangles) ; les autres restent en
    tétraèdres et un AVERTISSEMENT le dit. La géométrie n'est jamais
    modifiée (OG8 tient).
OG12 (1.2) Types acceptés : tétraèdre 4/10, hexaèdre 8/20 (ordre 2 en
    « serendipity », Mesh.SecondOrderIncomplete), prisme 6/15 et pyramide 5
    en export natif. Les pyramides quadratiques et autres types restent
    refusés en clair (« MAILLAGE »).
OG13 (1.3) ASSEMBLAGE, à la lecture (« geometrie ») d'une CAO à plusieurs
    pièces : faces en vis-à-vis (distance exacte, contrôlée par les
    triangles d'affichage, GT9) et chevauchements (intersection sur des
    copies effacées ensuite : la géométrie lue ne change pas, OG3).
OG14 (1.3) RÉVOLUTION COMPLÈTE (lot M6b) : un volume maillé par balayage
    dont la source et la cible se déduisent l'une de l'autre par une
    rotation d'angle 360°/k est recopié k fois autour de l'axe (donné, ou
    intersection des plans source et cible) par
    hub_maillage_cao.completer_revolution. La CAO reste le quart.
OG15 (1.3) PIÈCES COLLÉES (lot M5) : les pièces des liaisons « collée »
    sont découpées l'une par l'autre (occ.fragment) pour partager leurs
    nœuds. Le fragment renumérote les faces : une seconde copie de la CAO,
    lue telle quelle (modèle « reference »), sert à ramener chaque face
    nouvelle aux faces d'origine qui la portent (point de la face nouvelle
    à moins de la tolérance de la face d'origine). Le maillage rendu ne
    parle QUE des numéros d'origine (OG8 tient) : une face commune aux deux
    pièces compte pour les deux faces d'origine.
OG16 (1.4) LIGNES DE BALAYAGE (MC18 de hub_maillage_cao) : chaque ligne
    active (clé « balayages ») est confiée à setExtrudedAutomatic SÉPARÉMENT,
    avec ses couches et sa taille (essai : deux cubes, 3 et 7 couches dans
    le même maillage). Un volume touché par deux lignes est refusé
    (« MAILLAGE »). La révolution complète (OG14) se fait par ligne, avec
    son axe. Le rapport par ligne (volumes balayés, restés en tétraèdres,
    complétés) part dans MaillageCAO.rapport. Les anciens réglages (clés
    hexas, couches…) sont lus comme une seule ligne.
OG19 (1.12) TRANSITION HEXAS / TÉTRAS entre pièces collées. L'interface est
    en quadrangles ; Gmsh (Delaunay 3D) pose sur chacun une pyramide, DANS la
    pièce en tétraèdres, et les nœuds restent communs. Les tétraèdres
    laissés au contact des pyramides sont souvent écrasés (minSICN 0,015 aux
    essais) : une passe d'optimisation forcée suit, elle ne change ni les
    hexaèdres ni la surface. Deux refus, avant de mailler :
    - ordre 2 : la pyramide à 13 nœuds n'existe pas dans RADIOSS (OG12) ;
    - révolution complète (OG14) : elle recopie la pièce balayée seule, la
      pièce en tétraèdres resterait un secteur décollé des copies.
    Une face collée découpée par une voisine plus petite n'est plus un
    balayage pour Gmsh : la pièce reste en tétraèdres, l'avertissement le dit.
OG20 (1.13) REPRISE D'UNE RÉVOLUTION COMPLÈTE. Pour certains secteurs (vu sur
    une section carrée 10 × 10), setExtrudedAutomatic place les nœuds
    intérieurs de la coupe d'arrivée à quelques centièmes de mm de l'image
    de la coupe de départ : les copies ne se raccordent plus et la pièce
    restait un secteur. Ces pièces sont alors remaillées UNE fois en
    refaisant le secteur depuis sa coupe (OG17), dont les deux coupes se
    correspondent exactement. La tolérance de raccord n'est pas relâchée, et
    un secteur qui se raccordait déjà garde son maillage. Prix : un second
    maillage de ces pièces. Ne concerne pas les pièces collées (OG18).
OG6 Numéros (tags) de Gmsh gardés tels quels (GT2) ; aucun renumérotage.
OG7 Les noms venus du STEP (Geometry.OCCImportLabels) sont gardés : nom de
    pièce = dernier élément du nom du volume (« Shapes/Ensemble/Bride » ->
    « Bride »), sinon « Solide <n> ». Un nom qui n'est que la signature
    de l'exportateur (« Open CASCADE STEP translator 8.0 1.1 », écrit par
    Gmsh ou FreeCAD) ne dit rien de la pièce : il est écarté (NOMS_GENERIQUES).
================================================================================
"""

from __future__ import annotations

import sys
from pathlib import Path

__version__ = "1.13"

# Identifiants Gmsh (pas le nombre de nœuds) -> taille de connectivité.
# 7 est la pyramide linéaire ; 14/19 (pyramides d'ordre 2) restent refusés.
TYPES_SOLIDES_GMSH = {4: 4, 11: 10, 5: 8, 6: 6, 7: 5, 17: 20, 18: 15}

FINESSE_PAR_DEFAUT = 16          # OG4 : éléments par tour de courbure
CODE_OK, CODE_ECHEC, CODE_SANS_GMSH, CODE_ARGUMENTS = 0, 2, 3, 4


def _dire(genre: str, texte: str = "") -> None:
    """Une ligne du protocole (OG2), vidée tout de suite."""
    print(f"{genre} {texte}".rstrip().replace("\r", " "), flush=True)


def _mesure_occ(gmsh, dim, numero):
    import math
    occ = gmsh.model.occ
    valeurs = [occ.getMass(dim, numero), *occ.getCenterOfMass(dim, numero),
               *gmsh.model.getBoundingBox(dim, numero)]
    if dim >= 2:
        valeurs.extend(occ.getMatrixOfInertia(dim, numero))
    if not all(math.isfinite(v) for v in valeurs):
        raise ValueError("mesure OCC non finie")
    return [gmsh.model.getType(dim, numero), [round(float(v), 9) for v in valeurs]]


def _empreinte_occ(contenu):
    import hashlib
    import json
    return hashlib.sha256(json.dumps(contenu, separators=(",", ":")).encode()).hexdigest()


def signature_occ(gmsh, tag: int, faces) -> str:
    """Empreinte des caractéristiques OCC, sans tags ni maillage d'affichage.
    Conserve exactement le calcul des signatures des volumes du format 2.
    """
    try:
        return _empreinte_occ([_mesure_occ(gmsh, 3, tag), sorted(_mesure_occ(gmsh, 2, f) for f in faces)])
    except Exception:  # noqa: BLE001 — repli conservateur sur la triangulation
        return ""


def signature_face_occ(gmsh, tag: int) -> str:
    """GT11. Type, mesures de surface et de contour, sans les tags OCC."""
    try:
        bords = gmsh.model.getBoundary([(2, tag)], combined=False, oriented=False)
        return _empreinte_occ([_mesure_occ(gmsh, 2, tag),
                              sorted(_mesure_occ(gmsh, 1, abs(t)) for d, t in bords if d == 1)])
    except Exception:  # noqa: BLE001 — même repli que pour les volumes
        return ""


def lire_cao(gmsh, entree: Path, finesse: int):
    """Lit la CAO dans une session gmsh déjà initialisée et rend une
    hub_geometrie.Geometrie (OG4–OG7)."""
    import numpy as np

    from mailleur.hub_geometrie import FaceCAO, Geometrie, PieceCAO

    _dire("AVANCEMENT", "lecture")
    gmsh.option.setNumber("Geometry.OCCImportLabels", 1)                 # OG7
    gmsh.model.add("simulhub")
    gmsh.model.occ.importShapes(str(entree))
    gmsh.model.occ.synchronize()
    mini = np.array(gmsh.model.getBoundingBox(-1, -1)[:3])
    maxi = np.array(gmsh.model.getBoundingBox(-1, -1)[3:])
    diagonale = float(np.linalg.norm(maxi - mini)) or 1.0
    # OG4 : triangulation d'affichage.
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", int(finesse))
    gmsh.option.setNumber("Mesh.MeshSizeMax", diagonale / 25.0)
    gmsh.option.setNumber("Mesh.MeshSizeMin", diagonale / 5000.0)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 1)
    _dire("AVANCEMENT", "triangulation")
    try:
        gmsh.model.mesh.generate(2)
    except Exception as erreur:  # noqa: BLE001 — OG5 : on garde ce qui est fait
        _dire("AVERTISSEMENT", f"triangulation incomplète : {erreur}")
    _dire("AVANCEMENT", "rassemblement")
    etiquettes, coordonnees, _ = gmsh.model.mesh.getNodes()
    etiquettes = np.asarray(etiquettes, dtype=np.int64)
    points = np.asarray(coordonnees, dtype=float).reshape(-1, 3)
    rang = np.full(int(etiquettes.max()) + 1 if len(etiquettes) else 1, -1, dtype=np.int64)
    rang[etiquettes] = np.arange(len(etiquettes))

    triangles, faces_triangles = [], []
    faces: dict[int, FaceCAO] = {}
    for _dim, tag in gmsh.model.getEntities(2):
        bords = gmsh.model.getBoundary([(2, tag)], combined=False, oriented=False)
        faces[tag] = FaceCAO(tag, gmsh.model.getType(2, tag),
                             aretes=tuple(sorted({abs(t) for d, t in bords if d == 1})),
                             nom=gmsh.model.getEntityName(2, tag), signature_occ=signature_face_occ(gmsh, tag))
        types, _elements, noeuds = gmsh.model.mesh.getElements(2, tag)
        for genre, liste in zip(types, noeuds):
            nom, _d, _o, nombre, _l, coins = gmsh.model.mesh.getElementProperties(genre)
            if coins not in (3, 4):
                continue
            tableau = rang[np.asarray(liste, dtype=np.int64)].reshape(-1, nombre)[:, :coins]
            if coins == 4:                                       # quadrangle -> 2 triangles
                tableau = np.vstack([tableau[:, [0, 1, 2]], tableau[:, [0, 2, 3]]])
            triangles.append(tableau)
            faces_triangles.append(np.full(len(tableau), tag, dtype=np.int64))

    segments, aretes_segments = [], []
    for _dim, tag in gmsh.model.getEntities(1):
        types, _elements, noeuds = gmsh.model.mesh.getElements(1, tag)
        for genre, liste in zip(types, noeuds):
            nombre = gmsh.model.mesh.getElementProperties(genre)[3]
            tableau = rang[np.asarray(liste, dtype=np.int64)].reshape(-1, nombre)[:, :2]
            segments.append(tableau)
            aretes_segments.append(np.full(len(tableau), tag, dtype=np.int64))

    sommets, sommets_tags = [], []
    for _dim, tag in gmsh.model.getEntities(0):
        sommets.append(gmsh.model.getValue(0, tag, []))
        sommets_tags.append(tag)

    # Incidence topologique : deux sommets à la même position ne sont pas
    # nécessairement le même point CAO (assemblage non collé).
    par_arete = {}
    for tag, face in faces.items():
        for arete in face.aretes:
            par_arete.setdefault(arete, set()).add(tag)
    sommets_faces = {}
    for tag in sommets_tags:
        aretes, _ = gmsh.model.getAdjacencies(0, tag)
        sommets_faces[int(tag)] = tuple(sorted({f for a in aretes for f in par_arete.get(int(a), ())}))

    pieces: dict[int, PieceCAO] = {}
    for _dim, tag in gmsh.model.getEntities(3):
        bords = gmsh.model.getBoundary([(3, tag)], combined=False, oriented=False)
        liste = tuple(abs(t) for d, t in bords if d == 2)
        pieces[tag] = PieceCAO(tag, nom_lisible(gmsh.model.getEntityName(3, tag)) or f"Solide {tag}", liste,
                                 signature_occ(gmsh, tag, liste))
        for face in liste:
            if face in faces:
                faces[face].pieces = faces[face].pieces + (tag,)
    libres = tuple(t for t, f in faces.items() if not f.pieces)
    if libres:                                                     # GT4 : surfaces hors volume
        pieces[0] = PieceCAO(0, "Surfaces hors volume", libres)

    def coller(morceaux, forme, genre):
        return np.concatenate(morceaux).astype(genre) if morceaux else np.zeros(forme, dtype=genre)

    geometrie = Geometrie(
        source=str(entree), unite="mm",
        points=points,
        triangles=coller(triangles, (0, 3), np.int64),
        faces_triangles=coller(faces_triangles, (0,), np.int64),
        segments=coller(segments, (0, 2), np.int64),
        aretes_segments=coller(aretes_segments, (0,), np.int64),
        sommets=np.asarray(sommets, dtype=float).reshape(-1, 3),
        sommets_tags=np.asarray(sommets_tags, dtype=np.int64),
        faces=faces, pieces=pieces, sommets_faces=sommets_faces,
        version_gmsh=gmsh.__version__,
    )
    if len([p for p in pieces if p]) > 1:                          # OG13 : assemblage
        _dire("AVANCEMENT", "assemblage")
        geometrie.vis_a_vis = _vis_a_vis(gmsh, faces, points, geometrie, diagonale)
        geometrie.chevauchements = _chevauchements(gmsh, [p for p in pieces if p], diagonale)
        for a, b, volume in geometrie.chevauchements:
            geometrie.avertissements.append(
                f"pièces {pieces[a].nom} et {pieces[b].nom} : elles se chevauchent ({volume:.4g} mm³ en commun)")
    manquantes = geometrie.faces_sans_triangle()
    if manquantes:                                                 # OG5
        geometrie.avertissements.append(
            f"{len(manquantes)} face(s) sans triangulation : {', '.join(map(str, manquantes[:20]))}")
    return geometrie


# Remarques de Gmsh attendues, qui ne disent rien à l'utilisateur : le contrôle
# des chevauchements (OG13) en produit une par paire de pièces qui se touchent.
BRUITS_GMSH = ("Warning: Intersection is empty",)

# OG13 : réglages de la recherche des faces en vis-à-vis.
MARGE_VIS_A_VIS = 0.02          # boîtes des deux faces à moins de 2 % de la diagonale
ECHANTILLONS_VIS_A_VIS = 40     # points de chaque face posés sur l'autre


def _vis_a_vis(gmsh, faces, points, geometrie, diagonale) -> list:
    """[(face A, face B, jeu)] des faces de pièces différentes qui se font
    face (OG13, GT9). Distance EXACTE (getClosestPoint) ; comme Gmsh
    projette sur la surface NON découpée (un plan infini), le projeté doit
    aussi tomber DANS la face découpée (isInside en coordonnées
    paramétriques), sinon le point ne compte pas (distance infinie)."""
    import numpy as np
    seules = [t for t, f in faces.items() if len(f.pieces) == 1]
    boites = {t: np.array(gmsh.model.getBoundingBox(2, t)) for t in seules}
    marge = MARGE_VIS_A_VIS * diagonale
    echantillons = {}
    for t in seules:
        rangs = np.unique(geometrie.triangles[geometrie.faces_triangles == t])
        pas = max(1, len(rangs) // ECHANTILLONS_VIS_A_VIS)
        echantillons[t] = points[rangs[::pas]]         # nœuds d'affichage : SUR la surface exacte

    def jeu_de(a, b) -> float:
        valeurs = []
        for p in echantillons[a]:
            proche, parametres = gmsh.model.getClosestPoint(2, b, list(p))
            dedans = gmsh.model.isInside(2, b, list(parametres), parametric=True) > 0
            valeurs.append(float(np.linalg.norm(np.asarray(proche) - p)) if dedans else np.inf)
        return float(np.median(valeurs)) if valeurs else np.inf

    rendu = []
    for i, a in enumerate(seules):
        for b in seules[i + 1:]:
            if faces[a].pieces == faces[b].pieces:
                continue
            ba, bb = boites[a], boites[b]
            if np.any(ba[:3] > bb[3:] + marge) or np.any(bb[:3] > ba[3:] + marge):
                continue
            jeu = min(jeu_de(a, b), jeu_de(b, a))
            if jeu <= marge:
                rendu.append((a, b, jeu))
    return rendu


def _chevauchements(gmsh, volumes, diagonale) -> list:
    """[(pièce, pièce, volume commun)] des pièces qui s'interpénètrent
    (OG13, GT9). Intersection OpenCASCADE sur des COPIES gardées à part
    (removeObject/removeTool à False), effacée ensuite : la géométrie lue
    ne change pas. Seulement pour les boîtes qui se recoupent."""
    import numpy as np
    boites = {v: np.array(gmsh.model.getBoundingBox(3, v)) for v in volumes}
    seuil = (1e-6 * diagonale) ** 3 * 1e3
    rendu = []
    for i, a in enumerate(volumes):
        for b in volumes[i + 1:]:
            ba, bb = boites[a], boites[b]
            if np.any(ba[:3] >= bb[3:]) or np.any(bb[:3] >= ba[3:]):
                continue
            try:
                commun, _carte = gmsh.model.occ.intersect([(3, a)], [(3, b)], removeObject=False, removeTool=False)
                volume = sum(gmsh.model.occ.getMass(d, t) for d, t in commun if d == 3)
                if commun:
                    gmsh.model.occ.remove(commun, recursive=True)
            except Exception as erreur:  # noqa: BLE001 — un contrôle, jamais un arrêt
                _dire("AVERTISSEMENT", f"chevauchement de {a} et {b} non vérifié : {erreur}")
                continue
            if volume > seuil:
                rendu.append((a, b, float(volume)))
    gmsh.model.occ.synchronize()
    return rendu


def _point_dans_face(gmsh, face: int):
    """Un point SUR la face découpée `face` du modèle courant (OG15) : le
    premier point d'une grille de ses paramètres qui tombe dedans."""
    import numpy as np
    bas, haut = gmsh.model.getParametrizationBounds(2, face)
    for fu in (0.5, 0.3, 0.7, 0.1, 0.9, 0.2, 0.8, 0.4, 0.6):
        for fv in (0.5, 0.3, 0.7, 0.1, 0.9, 0.2, 0.8, 0.4, 0.6):
            parametres = [bas[0] + fu * (haut[0] - bas[0]), bas[1] + fv * (haut[1] - bas[1])]
            if gmsh.model.isInside(2, face, parametres, parametric=True) > 0:
                return np.asarray(gmsh.model.getValue(2, face, parametres))
    return None


def _faces_d_origine(gmsh, tolerance: float, volumes_origine: dict[int, list[int]]) -> dict[int, list[int]]:
    """Face du modèle découpé -> faces du modèle « reference » qui la portent
    (OG15). Une face d'origine n'est retenue que si elle borde une pièce
    d'origine de la face nouvelle : deux faces qui coïncident sans être
    collées (contact) restent distinctes. Le modèle courant doit être
    « simulhub »."""
    import numpy as np
    points = {f: _point_dans_face(gmsh, f) for _d, f in gmsh.model.getEntities(2)}
    permises = {f: {o for v in gmsh.model.getAdjacencies(2, f)[0] for o in volumes_origine.get(int(v), [int(v)])}
                for f in points}
    gmsh.model.setCurrent("reference")
    boites = {f: np.array(gmsh.model.getBoundingBox(2, f)) for _d, f in gmsh.model.getEntities(2)}
    pieces = {f: {int(v) for v in gmsh.model.getAdjacencies(2, f)[0]} for f in boites}
    carte: dict[int, list[int]] = {}
    for nouvelle, point in points.items():
        parents = []
        if point is not None:
            for ancienne, boite in boites.items():
                if permises[nouvelle] and not (pieces[ancienne] & permises[nouvelle]):
                    continue
                if np.any(point < boite[:3] - tolerance) or np.any(point > boite[3:] + tolerance):
                    continue
                proche, parametres = gmsh.model.getClosestPoint(2, ancienne, list(point))
                if (np.linalg.norm(np.asarray(proche) - point) <= tolerance
                        and gmsh.model.isInside(2, ancienne, list(parametres), parametric=True) > 0):
                    parents.append(ancienne)
        carte[nouvelle] = parents
    gmsh.model.setCurrent("simulhub")
    return carte


def verifier_volumes_importes(gmsh, attendus: dict) -> None:
    """Refuse le maillage si cet import ne projette plus les mêmes volumes."""
    actuels = {}
    for _, tag in gmsh.model.getEntities(3):
        faces = [abs(t) for d, t in gmsh.model.getBoundary([(3, tag)],
                 combined=False, oriented=False) if d == 2]
        actuels[str(tag)] = signature_occ(gmsh, tag, faces)
    if actuels.keys() != attendus.keys() or any(
            signature and actuels[tag] != signature for tag, signature in attendus.items()):
        raise RuntimeError("Les volumes importés ne correspondent plus à la géométrie affichée : relisez la CAO")


def verifier_faces_importees(gmsh, attendues: dict) -> None:
    """GT11. Même projection avant toute modification OCC de maillage."""
    actuelles = {str(t): signature_face_occ(gmsh, t) for _, t in gmsh.model.getEntities(2)}
    if actuelles.keys() != attendues.keys() or any(
            signature and actuelles[tag] != signature for tag, signature in attendues.items()):
        raise RuntimeError("Les faces importées ne correspondent plus à la géométrie affichée : relisez la CAO")


def _secteur(gmsh, volume, source, ligne, taille):
    """Identifier les deux coupes d'un secteur et sa rotation."""
    import numpy as np

    modele = gmsh.model
    occ = modele.occ
    faces = [f for _, f in modele.getBoundary([(3, volume)], oriented=False)]
    if modele.getType(2, source) != "Plane":
        return None

    def centre(f):
        return np.array(occ.getCenterOfMass(2, f))

    def meme_mesure(dim, a, b):
        return np.isclose(occ.getMass(dim, a), occ.getMass(dim, b), rtol=1e-6, atol=1e-12)

    p = centre(source)
    normale = modele.getNormal(source, [0., 0.])
    sommets = modele.getBoundary([(2, source)], oriented=False, recursive=True)
    points = np.array([modele.getValue(0, t, []) for _, t in sommets])
    if not len(points):
        return None
    tol = max(1e-8, np.linalg.norm(np.ptp(points, axis=0)) * 1e-6)
    candidats = []
    for cible in faces:
        if cible == source or modele.getType(2, cible) != "Plane" or not meme_mesure(2, source, cible):
            continue
        q = centre(cible)
        if ligne.get("axe") is not None:
            origine, fin = np.asarray(ligne["axe"], dtype=float)
            axe = fin - origine
        else:
            autre = modele.getNormal(cible, [0., 0.])
            axe = np.cross(normale, autre)
            if np.linalg.norm(axe) < 1e-9:
                continue
            origine = np.linalg.solve([normale, autre, axe], [normale @ p, autre @ q, axe @ p])
        if np.linalg.norm(axe) < 1e-12:
            continue
        axe = axe / np.linalg.norm(axe)
        a = p - origine - axe * ((p - origine) @ axe)
        b = q - origine - axe * ((q - origine) @ axe)
        rayon = np.linalg.norm(a)
        if rayon < tol or abs(rayon - np.linalg.norm(b)) > tol:
            continue
        angle = np.arctan2(axe @ np.cross(a, b), a @ b)
        # Théorème de Pappus : écarter les faux couples de faces planes.
        attendu = occ.getMass(2, source) * rayon * abs(angle)
        if abs(angle) < 1e-6 or not np.isclose(attendu, occ.getMass(3, volume), rtol=1e-6, atol=1e-12):
            continue
        rmax = np.linalg.norm(np.cross(points - origine, axe), axis=1).max()
        couches = ligne["couches"] or max(2, int(np.ceil(rmax * abs(angle) / taille)))
        candidats.append((origine, axe, angle, couches, cible))
    if len(candidats) != 1:
        return None

    return candidats[0]


def _correspondance_secteur(gmsh, volume, nouveau):
    """Vérifier le volume et retrouver chaque face avant remplacement."""
    import numpy as np

    modele = gmsh.model
    occ = modele.occ
    faces = [f for _, f in modele.getBoundary([(3, volume)], oriented=False)]
    boite = np.array(modele.getBoundingBox(3, volume))
    longueur = np.linalg.norm(boite[3:] - boite[:3])
    tol = max(1e-8, longueur * 1e-6)

    def centre(f):
        return np.array(occ.getCenterOfMass(2, f))

    def meme_mesure(dim, a, b):
        return np.isclose(occ.getMass(dim, a), occ.getMass(dim, b), rtol=1e-6, atol=1e-12)

    if not meme_mesure(3, nouveau, volume):
        return None
    parents = {}
    for tag in np.concatenate(occ.getSurfaceLoops(nouveau)[1]).tolist():
        possibles = [f for f in faces if np.linalg.norm(centre(f) - centre(tag)) <= tol
                     and meme_mesure(2, f, tag)
                     and np.allclose(occ.getMatrixOfInertia(2, f), occ.getMatrixOfInertia(2, tag),
                                     rtol=1e-5, atol=tol * occ.getMass(2, f) * longueur)]
        if len(possibles) != 1:
            return None
        parents[tag] = possibles[0]
    if len(parents) != len(faces) or set(parents.values()) != set(faces):
        return None
    return parents


def _pieces_de_transition(gmsh, balayes, lignes_completes, volumes_origine, ordre) -> set:
    """OG19. Volumes en tétraèdres qui touchent un volume balayé par une face
    commune. Refuse les deux cas sans maillage conforme possible.

    `lignes_completes` : volumes balayés dont la ligne demande 360°.
    """
    def piece(volume):
        return volumes_origine.get(volume, [volume])[0]

    transition = set()
    for volume in sorted(balayes):
        for _d, face in gmsh.model.getBoundary([(3, volume)], combined=False, oriented=False):
            for voisin in map(int, gmsh.model.getAdjacencies(2, abs(face))[0]):
                if voisin in balayes:
                    continue
                debut = (f"MAILLAGE pièce {piece(volume)} en hexas collée à la pièce {piece(voisin)} "
                         f"en tétraèdres : ")
                if ordre == 2:
                    raise RuntimeError(
                        debut + "au second ordre, l'interface demanderait des pyramides à 13 nœuds, que RADIOSS "
                        "n'a pas. Passez ces pièces en linéaire, maillez les deux en hexas, ou remplacez la "
                        "liaison collée par un contact collé")
                if volume in lignes_completes:
                    raise RuntimeError(
                        debut + "la révolution complète ne recopierait que la pièce en hexas. Décochez le tour "
                        "complet, ou balayez aussi l'autre pièce")
                transition.add(voisin)
    return transition


def _revolution_collee(gmsh, volumes, lignes, faces_origine, tailles):
    """OG18. Balayer les profils fragmentés en un seul appel OCC. Conserver
    les solides importés jusqu'à vérification de toutes les faces communes."""
    import numpy as np

    modele = gmsh.model
    occ = modele.occ
    demandes = {}
    for ligne in lignes:
        if not ligne["actif"]:
            continue
        for f in ligne["faces"]:
            for tag, parents in faces_origine.items():
                if f["face"] not in parents:
                    continue
                for v in modele.getAdjacencies(2, tag)[0]:
                    if v not in volumes:
                        continue
                    if v in demandes or ligne["genre"] != "revolution" or not ligne["complet"]:
                        return None
                    demandes[int(v)] = (tag, ligne)
    if set(demandes) != set(volumes):
        return None

    profils, cibles, imposees = [], [], set()
    couches = 0
    for v in volumes:
        source, ligne = demandes[v]
        params = _secteur(gmsh, v, source, ligne, ligne["taille"] or tailles[v])
        if params is None:
            return None
        p, d, a, n, cible = params
        if not profils:
            origine, axe, angle = p, d, a
            copies = round(2 * np.pi / abs(angle))
            if copies < 2 or abs(copies * abs(angle) - 2 * np.pi) > 1e-6:
                return None
        # Les lignes peuvent désigner des coupes opposées.
        if np.allclose(d * a, -axe * angle, atol=1e-8):
            source, cible = cible, source
        elif not np.allclose(d * a, axe * angle, atol=1e-8):
            return None
        if np.linalg.norm(np.cross(p - origine, axe)) > 1e-6:
            return None
        profils.append((2, source))
        cibles.append(cible)
        couches = max(couches, n)
        if ligne["couches"]:
            imposees.add(n)
    if len(imposees) > 1:
        raise RuntimeError("MAILLAGE révolutions collées : choisir le même nombre de couches ou le mode auto")

    copies_profils = occ.copy(profils)
    nouveaux = []
    garder = False
    try:
        sortie = occ.revolve(copies_profils, *origine, *axe, angle,
                             numElements=[next(iter(imposees), couches)], recombine=True)
        nouveaux = [t for dim, t in sortie if dim == 3]
        if len(nouveaux) != len(volumes):
            return None
        parents = {}
        for ancien, nouveau in zip(volumes, nouveaux):
            carte = _correspondance_secteur(gmsh, ancien, nouveau)
            if carte is None:
                return None
            for tag, face in carte.items():
                if parents.setdefault(tag, face) != face:
                    return None
        # Une face partagée doit encore être une seule entité OCC.
        if len(set(parents.values())) != len(parents):
            return None
        sources = [faces_origine[f][0] for _, f in profils]
        destinations = [faces_origine[f][0] for f in cibles]
        garder = True
        return (dict(zip(volumes, nouveaux)), parents, copies_profils,
                (sources, destinations, origine, axe, angle, copies))
    finally:
        occ.remove([(3, v) for v in (volumes if garder else nouveaux)], recursive=True)
        occ.synchronize()


def _revolution_explicite(gmsh, volume, source, ligne, taille):
    """OG17. Refaire le secteur depuis sa coupe si le balayage automatique
    échoue (par exemple plusieurs tronçons sur l'axe). Garder le STEP tant
    que la correspondance des faces n'est pas bijective."""
    modele = gmsh.model
    occ = modele.occ
    faces = modele.getBoundary([(3, volume)], oriented=False)
    if any(len(modele.getAdjacencies(2, f)[0]) != 1 for _, f in faces):
        return None
    params = _secteur(gmsh, volume, source, ligne, taille)
    if params is None:
        return None
    origine, axe, angle, couches, _ = params
    copie = occ.copy([(2, source)])
    nouveau = None
    garder = False
    try:
        sortie = occ.revolve(copie, *origine, *axe, angle, numElements=[couches], recombine=True)
        occ.synchronize()
        nouveau = next(t for d, t in sortie if d == 3)
        parents = _correspondance_secteur(gmsh, volume, nouveau)
        if parents is None:
            return None
        garder = True
        return nouveau, parents, copie[0][1]
    finally:
        if garder:
            occ.remove([(3, volume)], recursive=True)
        else:
            occ.remove([(3, nouveau)] if nouveau is not None else copie, recursive=True)
        occ.synchronize()


def mailler_cao(gmsh, entree: Path, reglages: dict):
    if "par_piece" in reglages:
        from mailleur.hub_maillage_pieces import mailler
        return mailler(gmsh, entree, reglages, _mailler_groupe)
    return _mailler_groupe(gmsh, entree, reglages)


def _volumes_non_raccordes(maillage, revolutions, volumes_de_face) -> set[int]:
    """OG20. Volumes balayés d'une révolution complète dont les deux coupes
    maillées ne se correspondent pas. Une extrusion n'en est pas une (MC15)."""
    from mailleur import hub_maillage_cao as mc

    return {volume for nom, ligne in revolutions
            for source in (int(f["face"]) for f in ligne["faces"])
            for volume in volumes_de_face.get(source, [])
            if volume in maillage.rapport.get(nom, {}).get("balayes", [])
            and mc.trouver_revolution(maillage, volume, source, ligne.get("axe")) is None
            and not mc.est_extrusion(maillage, volume, source)}


def _mailler_groupe(gmsh, entree: Path, reglages: dict, a_reprendre: frozenset = frozenset()):
    """Maillage volumique de la CAO (OG8–OG15) ; rend une
    hub_maillage_cao.MaillageCAO qui ne parle que des numéros de faces et de
    volumes d'ORIGINE (ceux de la géométrie affichée).

    `a_reprendre` : volumes à refaire depuis leur coupe (OG20), rempli
    seulement par l'appel que cette fonction se fait à elle-même."""
    import numpy as np

    from mailleur import hub_maillage_cao as mc
    from mailleur.hub_maillage_pieces import balayages_automatiques, taille_volume, tailles_heterogenes, tailles_locales

    _dire("AVANCEMENT", "lecture")
    gmsh.option.setNumber("Geometry.OCCImportLabels", 1)                 # OG8
    collees = [(int(l["a"]), int(l["b"])) for l in reglages.get("liaisons", []) if l.get("genre") == "collee"]
    a_coller = []
    if collees:                                                          # OG15 : copie telle quelle
        gmsh.model.add("reference")
        gmsh.model.occ.importShapes(str(entree))
        gmsh.model.occ.synchronize()
    gmsh.model.add("simulhub")
    gmsh.model.occ.importShapes(str(entree))
    gmsh.model.occ.synchronize()
    if "identites_volumes" in reglages:
        verifier_volumes_importes(gmsh, reglages["identites_volumes"])
    if "identites_faces" in reglages:
        verifier_faces_importees(gmsh, reglages["identites_faces"])
    volumes = [t for _d, t in gmsh.model.getEntities(3)]
    locaux = reglages.get("par_piece", {})
    autres = [(3, v) for v in volumes if locaux and v not in locaux]
    if autres:
        gmsh.model.occ.remove(autres, recursive=True)
        gmsh.model.occ.synchronize()
        volumes = sorted(locaux)
    if not volumes:
        raise RuntimeError("SANS_VOLUME aucun volume dans ce fichier : le maillage de coques n'est pas encore prévu")
    mini = np.array(gmsh.model.getBoundingBox(-1, -1)[:3])
    maxi = np.array(gmsh.model.getBoundingBox(-1, -1)[3:])
    tolerance = 1e-5 * (float(np.linalg.norm(maxi - mini)) or 1.0)
    # Cartes « nouveau numéro -> numéros d'origine » ; l'identité sans collage.
    volumes_origine = {v: [v] for v in volumes}
    faces_origine = {f: [f] for _d, f in gmsh.model.getEntities(2)}
    volumes_de_face = {f: [int(v) for v in gmsh.model.getAdjacencies(2, f)[0]] for f in faces_origine}
    if collees:                                                          # OG15
        _dire("AVANCEMENT", "collage")
        a_coller = sorted({v for a, b in collees for f in (a, b) for v in volumes_de_face.get(f, [])})
        if len(a_coller) >= 2:
            _sortie, cartes = gmsh.model.occ.fragment([(3, a_coller[0])], [(3, v) for v in a_coller[1:]])
            gmsh.model.occ.synchronize()
            volumes_origine = {v: [v] for v in volumes if v not in a_coller}
            for origine, enfants in zip(a_coller, cartes):
                for d, t in enfants:
                    if d == 3:
                        volumes_origine.setdefault(t, []).append(origine)
            volumes = [t for _d, t in gmsh.model.getEntities(3)]
            faces_origine = _faces_d_origine(gmsh, tolerance, volumes_origine)
            for volume, origines in volumes_origine.items():
                if len(origines) > 1:
                    _dire("AVERTISSEMENT", f"pièces {', '.join(map(str, origines))} : elles se chevauchent, "
                                           f"leur partie commune est comptée dans la pièce {origines[0]}")
    lignes = mc.balayages_lus(reglages)
    groupe = None
    communs = set()
    if len(a_coller) >= 2 and all(volumes_origine.get(v) == [v] for v in a_coller):
        tailles = {v: taille_volume(reglages, volumes_origine[v]) for v in a_coller}
        resultat = _revolution_collee(gmsh, a_coller, lignes, faces_origine, tailles)
        if resultat:
            remplaces, parents, profils, groupe = resultat
            for ancien, nouveau in remplaces.items():
                volumes[volumes.index(ancien)] = nouveau
                volumes_origine[nouveau] = volumes_origine.pop(ancien)
                communs.add(nouveau)
            for tag, face in parents.items():
                faces_origine[tag] = faces_origine.pop(face)
            segments = {}
            for v, (_, profil) in zip(a_coller, profils):
                # Un nombre pair de segments favorise les quadrangles jusque
                # sur les petites arêtes. Laisser la priorité aux tailles locales.
                if not reglages.get("raffinements"):
                    for arete in gmsh.model.getAdjacencies(2, profil)[1]:
                        longueur = gmsh.model.occ.getMass(1, int(arete))
                        paires = max(1, int(np.ceil(longueur / (2 * tailles[v]))))
                        segments[int(arete)] = max(segments.get(int(arete), 0), paires)
                gmsh.model.mesh.setAlgorithm(2, profil, 8)
                gmsh.model.mesh.setRecombine(2, profil)
            for arete, paires in segments.items():
                gmsh.model.mesh.setTransfiniteCurve(arete, 1 + 2 * paires)
    enfants: dict[int, list[int]] = {}                                   # face d'origine -> faces maillées
    for nouvelle, parents in faces_origine.items():
        for parent in parents:
            enfants.setdefault(parent, []).append(nouvelle)
    ordre = int(reglages.get("ordre", 1))
    gmsh.option.setNumber("Mesh.MeshSizeMax", float(reglages["taille"]))
    gmsh.option.setNumber("Mesh.MeshSizeMin", float(reglages["taille_min"]))
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", int(reglages.get("finesse", 12)))
    # Dans un groupe collé hétérogène, ne pas interpoler la plus petite
    # taille des frontières dans toutes les pièces. Les contraintes locales
    # et la transition conforme sont portées par le callback.
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0 if tailles_heterogenes(reglages) else 1)
    gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0 if locaux else 1)
    gmsh.option.setNumber("Mesh.MeshSizeFactor", 1)
    gmsh.option.setNumber("Mesh.Optimize", 1)

    def appliquer_raffinements():
        for raffinement in reglages.get("raffinements", []):                 # OG9
            faces = [(2, n) for f in raffinement["faces"] for n in enfants.get(int(f), [])]
            if faces:
                points = gmsh.model.getBoundary(faces, combined=False, oriented=False, recursive=True)
                gmsh.model.mesh.setSize([(0, abs(t)) for d, t in points if d == 0], float(raffinement["taille"]))

    if not locaux:
        appliquer_raffinements()
    # OG16 : une ligne de balayage = un appel à setExtrudedAutomatic, avec ses
    # couches et sa taille ; les anciens réglages (hexas, couches…) en font une.
    rapport: dict[str, dict] = {}
    balayes: set[int] = set()
    completes: set[int] = set()                          # balayés sur 360° (OG14, OG19)
    explicites = communs.copy()
    pris: dict[int, str] = {}                            # volume -> ligne qui le balaie
    if lignes:
        _dire("AVANCEMENT", "balayage")
        gmsh.option.setNumber("Mesh.RecombinationAlgorithm", 2)
    for numero, ligne in enumerate(lignes, start=1):
        nom = ligne["nom"] or str(numero)
        if not ligne.get("actif", True):
            continue
        origines = [int(f["face"]) for f in ligne["faces"]]          # OG11, numéros d'origine
        hexas = [n for f in origines for n in enfants.get(f, [])]
        visees: dict[int, set[int]] = {}                 # face source -> volumes qu'elle touche
        for face in hexas:
            hauts, _bas = gmsh.model.getAdjacencies(2, face)
            visees[face] = {int(v) for v in hauts}
        tous = set().union(*visees.values()) if visees else set()
        for volume in sorted(tous):
            if volume in pris:
                raise RuntimeError(f"MAILLAGE volume {volumes_origine.get(volume, [volume])[0]} : balayé par "
                                   f"« {pris[volume]} » et par « {nom} » ; une seule ligne par pièce")
            pris[volume] = nom
        reprises = tous & a_reprendre                                    # OG20 : OG17 d'abord
        auto = tous - communs - reprises
        ceux_ci = balayages_automatiques(gmsh, reglages, auto, visees, volumes_origine, ligne)
        ceux_ci |= tous & communs
        if ligne["genre"] == "revolution" and not collees:
            for volume in sorted(tous - ceux_ci):
                sources = [f for f, touches in visees.items() if volume in touches]
                if len(sources) != 1:
                    continue
                resultat = _revolution_explicite(gmsh, volume, sources[0], ligne,
                                                  float(ligne["taille"] or taille_volume(reglages, volumes_origine[volume])))
                if resultat is None:
                    continue
                nouveau, parents, profil = resultat
                volumes[volumes.index(volume)] = nouveau
                volumes_origine[nouveau] = volumes_origine.pop(volume)
                for tag, origine in parents.items():
                    faces_origine[tag] = faces_origine.pop(origine)
                    enfants[origine] = [tag]
                pris[nouveau] = nom
                tous.remove(volume)
                tous.add(nouveau)
                ceux_ci.add(nouveau)
                explicites.add(nouveau)
                # Front de Delaunay pour quadrangles sur la coupe seule.
                gmsh.model.mesh.setAlgorithm(2, profil, 8)
                gmsh.model.mesh.setRecombine(2, profil)
        # OG20 : secteur impossible à refaire (OG17 l'a refusé), balayage habituel.
        ceux_ci |= balayages_automatiques(gmsh, reglages, reprises & tous - ceux_ci, visees, volumes_origine, ligne)
        balayes |= ceux_ci
        if ligne["genre"] == "revolution" and ligne.get("complet"):
            completes |= ceux_ci
        # Recombinée APRÈS le tri : une source dont AUCUN volume n'est balayé
        # resterait en quadrangles et donnerait des pyramides inutiles. Une
        # source collée à une pièce en tétraèdres est recombinée (OG19), sinon
        # la pièce balayée sortirait en prismes.
        for face, touches in visees.items():          # (pas « volumes » : déjà la liste de tous)
            if touches & ceux_ci and not touches & communs:
                gmsh.model.mesh.setRecombine(2, face)
        rapport[nom] = {"balayes": sorted({o for v in ceux_ci for o in volumes_origine.get(v, [v])}),
                        "tetras": sorted({o for v in tous - ceux_ci for o in volumes_origine.get(v, [v])}),
                        "completes": []}
        for volume in sorted(tous - ceux_ci):
            decoupee = any(len(enfants[o]) > 1 for _d, f in gmsh.model.getBoundary([(3, volume)], oriented=False)
                           for o in faces_origine.get(abs(f), []))               # OG19
            _dire("AVERTISSEMENT", f"{nom} : volume {volumes_origine.get(volume, [volume])[0]} pas un balayage "
                                   f"depuis la face choisie, reste en tétraèdres"
                                   + (" (une pièce collée découpe une de ses faces ; un contact collé, sans nœuds "
                                      "communs, permet de garder les hexas)" if decoupee else ""))
    transition = _pieces_de_transition(gmsh, balayes, completes, volumes_origine, ordre)      # OG19
    if explicites and not locaux:
        appliquer_raffinements()  # Les profils reconstruits ont de nouveaux sommets.
    _dire("AVANCEMENT", "maillage")
    if transition:                                                       # OG19 : voir `progressifs`
        gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 1)
    rappel = tailles_locales(gmsh, reglages, volumes_origine, faces_origine, progressifs=transition)
    try:
        gmsh.model.mesh.generate(3)
    finally:
        if rappel:
            gmsh.model.mesh.removeSizeCallback()
    if transition:                                                       # OG19
        _dire("AVANCEMENT", "transition")
        gmsh.model.mesh.optimize("", force=True)
    if ordre == 2:
        _dire("AVANCEMENT", "ordre2")
        gmsh.option.setNumber("Mesh.SecondOrderIncomplete", 1)      # OG12 : hexa 20, pas 27
        gmsh.model.mesh.setOrder(2)
    _dire("AVANCEMENT", "rassemblement")
    etiquettes, coordonnees, _ = gmsh.model.mesh.getNodes()
    etiquettes = np.asarray(etiquettes, dtype=np.int64)
    rang = np.full(int(etiquettes.max()) + 1 if len(etiquettes) else 1, -1, dtype=np.int64)
    rang[etiquettes] = np.arange(len(etiquettes))
    ids, elements, pieces, nombres = [], [], [], []
    for volume in volumes:
        types, numeros, noeuds = gmsh.model.mesh.getElements(3, volume)
        for genre, liste_ids, liste in zip(types, numeros, noeuds):
            nom_type, _dim, _o, n = gmsh.model.mesh.getElementProperties(genre)[:4]
            if TYPES_SOLIDES_GMSH.get(int(genre)) != n:
                raise RuntimeError(f"MAILLAGE éléments non pris en charge ({nom_type}, {len(liste_ids)}) "
                                   f"dans le volume {volume}")
            if volume in explicites:
                connectivite = np.asarray(liste).reshape(-1, n)
                if np.any(np.diff(np.sort(connectivite, axis=1), axis=1) == 0):
                    raise RuntimeError(f"MAILLAGE pièce {volumes_origine[volume][0]} : élément dégénéré "
                                       "sur l'axe de révolution, modifiez la taille du maillage du profil")
            ids.append(np.asarray(liste_ids, dtype=np.int64))
            elements.append(rang[np.asarray(liste, dtype=np.int64)].reshape(-1, n))
            pieces.append(np.full(len(liste_ids), volumes_origine.get(volume, [volume])[0], dtype=np.int64))
            nombres.append(np.full(len(liste_ids), n, dtype=np.int64))
    if not ids:
        raise RuntimeError("MAILLAGE aucun élément produit")
    ids = np.concatenate(ids)
    largeur = max(b.shape[1] for b in elements)                          # MC13 : complété par -1
    elements = [np.pad(b, ((0, 0), (0, largeur - b.shape[1])), constant_values=-1) for b in elements]
    _dire("AVANCEMENT", "qualite")
    qualites = np.asarray(gmsh.model.mesh.getElementQualities(ids.tolist(), "minSICN"), dtype=float)
    # Faces : rangées sous leurs numéros d'ORIGINE (OG15) ; une face commune à
    # deux pièces collées compte pour ses deux faces d'origine.
    noeuds_par_face: dict[int, list] = {}
    peau, peau_faces = [], []
    for _d, face in gmsh.model.getEntities(2):
        parents = faces_origine.get(face, [face])
        if not parents:
            _dire("AVERTISSEMENT", f"face maillée {face} : aucune face d'origine retrouvée")
            continue
        noeuds_face = gmsh.model.mesh.getNodes(2, face, includeBoundary=True)[0]
        bloc_noeuds = rang[np.asarray(noeuds_face, dtype=np.int64)]
        types, _n, noeuds = gmsh.model.mesh.getElements(2, face)
        facettes_face = []
        for genre, liste in zip(types, noeuds):
            n = gmsh.model.mesh.getElementProperties(genre)[3]
            bloc = rang[np.asarray(liste, dtype=np.int64)].reshape(-1, n)
            sommets = 4 if gmsh.model.mesh.getElementProperties(genre)[0].startswith("Quad") else 3
            facettes = np.full((len(bloc), 4), -1, dtype=np.int64)          # MC14 : triangle -> -1 en 4e
            facettes[:, :sommets] = bloc[:, :sommets]
            facettes_face.append(facettes)
        for parent in parents:
            noeuds_par_face.setdefault(parent, []).append(bloc_noeuds)
            for facettes in facettes_face:
                peau.append(facettes)
                peau_faces.append(np.full(len(facettes), parent, dtype=np.int64))
    faces_tags = sorted(noeuds_par_face)
    debuts, faces_noeuds = [0], []
    for face in faces_tags:
        bloc = np.unique(np.concatenate(noeuds_par_face[face]))
        faces_noeuds.append(bloc)
        debuts.append(debuts[-1] + len(bloc))

    def coller(morceaux, forme):
        return np.concatenate(morceaux).astype(np.int64) if morceaux else np.zeros(forme, dtype=np.int64)
    maillage = mc.MaillageCAO(
        ordre=ordre, noeuds_ids=etiquettes,
        noeuds=np.asarray(coordonnees, dtype=float).reshape(-1, 3),
        elements_ids=ids, elements=np.vstack(elements), elements_pieces=np.concatenate(pieces),
        elements_types=np.concatenate(nombres),
        qualites=qualites, faces_tags=np.asarray(faces_tags, dtype=np.int64),
        faces_debuts=np.asarray(debuts, dtype=np.int64), faces_noeuds=coller(faces_noeuds, (0,)),
        peau=coller(peau, (0, 4)), peau_faces=coller(peau_faces, (0,)),
        reglages=dict(reglages), version_gmsh=gmsh.__version__)
    maillage.rapport = rapport
    revolutions = [(l["nom"] or str(i), l) for i, l in enumerate(lignes, start=1)
                   if l.get("actif", True) and l["genre"] == "revolution" and l.get("complet")]
    if revolutions and not collees and not a_reprendre:                  # OG20, une seule reprise
        non_raccordes = _volumes_non_raccordes(maillage, revolutions, volumes_de_face)
        if non_raccordes:
            gmsh.model.remove()
            return _mailler_groupe(gmsh, entree, reglages, frozenset(non_raccordes))
    if revolutions:                                                      # OG14, par ligne (OG16)
        _dire("AVANCEMENT", "revolution")
    if groupe:
        maillage = mc.completer_revolution(maillage, a_coller, *groupe)
    for nom, ligne in revolutions:
        balayes_origine = set(rapport.get(nom, {}).get("balayes", []))
        for source in (int(f["face"]) for f in ligne["faces"]):
            for volume in volumes_de_face.get(source, []):
                if volume not in balayes_origine:
                    continue
                if groupe and volume in a_coller:
                    maillage.rapport[nom]["completes"].append(int(volume))
                    continue
                trouve = mc.trouver_revolution(maillage, volume, source, ligne.get("axe"))
                if trouve is None:
                    if mc.est_extrusion(maillage, volume, source):     # une extrusion : rien à dire
                        continue
                    _dire("AVERTISSEMENT", f"{nom} : volume {volume} pas une révolution d'un angle qui divise "
                                           f"le tour depuis la face {source}, laissé tel quel")
                    continue
                cible, centre, direction, angle, copies = trouve
                maillage = mc.completer_revolution(maillage, volume, source, cible, centre, direction,
                                                   angle, copies)
                maillage.rapport[nom]["completes"].append(int(volume))
    return maillage


# Débuts de noms qui ne sont que la signature d'un exportateur STEP (OG7).
NOMS_GENERIQUES = ("open cascade step translator",)


def nom_lisible(nom: str) -> str:
    """Dernier élément d'un chemin de noms STEP (« Shapes/Ensemble/Bride »
    -> « Bride ») ; chaîne vide si le nom est vide ou n'est que la signature
    de l'exportateur (OG7)."""
    dernier = nom.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1].strip() if nom else ""
    return "" if dernier.lower().startswith(NOMS_GENERIQUES) else dernier


def principal(arguments: list[str]) -> int:
    """Point d'entrée (voir PROTOCOLE). Rend le code de sortie."""
    # Le lanceur décode le protocole en UTF-8, y compris sur Windows.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    commande = arguments[0] if arguments else ""
    if commande not in ("geometrie", "mailler") or len(arguments) < (4 if commande == "mailler" else 3):
        _dire("ERREUR", "ARGUMENTS usage : geometrie <fichier CAO> <sortie .npz> [--finesse N] "
                        "| mailler <fichier CAO> <sortie .npz> <réglages .json>")
        return CODE_ARGUMENTS
    entree, sortie = Path(arguments[1]), Path(arguments[2])
    finesse, reglages = FINESSE_PAR_DEFAUT, {}
    if commande == "geometrie" and "--finesse" in arguments:
        try:
            finesse = max(4, int(arguments[arguments.index("--finesse") + 1]))
        except (IndexError, ValueError):
            _dire("ERREUR", "ARGUMENTS --finesse attend un entier")
            return CODE_ARGUMENTS
    if commande == "mailler":
        import json
        try:
            reglages = json.loads(Path(arguments[3]).read_text(encoding="utf-8"))
            if "par_piece" not in reglages:
                float(reglages["taille"]), float(reglages["taille_min"])
        except (OSError, ValueError, KeyError, TypeError) as erreur:
            _dire("ERREUR", f"ARGUMENTS réglages illisibles : {erreur}")
            return CODE_ARGUMENTS
    if not entree.is_file():
        _dire("ERREUR", f"LECTURE fichier introuvable : {entree}")
        return CODE_ECHEC
    try:
        import gmsh                                                # OG1
    except Exception as erreur:  # noqa: BLE001 — ImportError, ou bibliothèque partagée absente (OSError)
        _dire("ERREUR", f"GMSH_ABSENT {erreur}")
        return CODE_SANS_GMSH

    gmsh.initialize(["simulhub"], readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.logger.start()
        try:
            if commande == "geometrie":
                resultat = lire_cao(gmsh, entree, finesse)
            else:
                resultat = mailler_cao(gmsh, entree, reglages)
        except Exception as erreur:  # noqa: BLE001 — tout échec de Gmsh devient un message
            texte = str(erreur)
            _dire("ERREUR", texte if texte.startswith(("SANS_VOLUME", "MAILLAGE")) else
                  f"{'LECTURE' if commande == 'geometrie' else 'MAILLAGE'} {texte}")
            return CODE_ECHEC
        for ligne in gmsh.logger.get():
            if ligne.startswith(("Warning", "Error")) and not ligne.startswith(BRUITS_GMSH):
                resultat.avertissements.append(ligne)
                _dire("AVERTISSEMENT", ligne)
        if commande == "geometrie":
            from mailleur.hub_geometrie import ecrire
            if not resultat.faces:
                _dire("ERREUR", "LECTURE aucune face dans ce fichier")
                return CODE_ECHEC
        else:
            from mailleur.hub_maillage_cao import ecrire
        ecrire(resultat, sortie)                                    # OG3
    finally:
        gmsh.finalize()
    _dire("OK", str(sortie))
    return CODE_OK


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
