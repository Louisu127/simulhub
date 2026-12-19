# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — ouvrier_gmsh.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-19 : hexas par balayage, OG11–OG12, lot M6a) ; 1.1 (2026-12-19 : commande « mailler », OG8–OG10, lot M3) ; 1.0 (2026-12-19 : chantier mailleur, lot M1, OG1–OG7 ; noms génériques d'exportateur écartés)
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
hub_lanceur) : taille, taille_min, ordre, finesse, raffinements =
[{"faces": [numéros CAO], "taille": t}], (1.2) hexas = [numéros des faces
sources], couches = nombre de couches (0 : d'après la taille).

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
    « serendipity », Mesh.SecondOrderIncomplete), prisme 6. Une pyramide,
    un prisme à 15 nœuds ou un autre type est refusé en clair
    (« MAILLAGE ») : l'inp2rad livré ne les lit pas.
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

__version__ = "1.2"

FINESSE_PAR_DEFAUT = 16          # OG4 : éléments par tour de courbure
CODE_OK, CODE_ECHEC, CODE_SANS_GMSH, CODE_ARGUMENTS = 0, 2, 3, 4


def _dire(genre: str, texte: str = "") -> None:
    """Une ligne du protocole (OG2), vidée tout de suite."""
    print(f"{genre} {texte}".rstrip().replace("\r", " "), flush=True)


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
                             nom=gmsh.model.getEntityName(2, tag))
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

    pieces: dict[int, PieceCAO] = {}
    for _dim, tag in gmsh.model.getEntities(3):
        bords = gmsh.model.getBoundary([(3, tag)], combined=False, oriented=False)
        liste = tuple(abs(t) for d, t in bords if d == 2)
        pieces[tag] = PieceCAO(tag, nom_lisible(gmsh.model.getEntityName(3, tag)) or f"Solide {tag}", liste)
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
        faces=faces, pieces=pieces,
        version_gmsh=gmsh.__version__,
    )
    manquantes = geometrie.faces_sans_triangle()
    if manquantes:                                                 # OG5
        geometrie.avertissements.append(
            f"{len(manquantes)} face(s) sans triangulation : {', '.join(map(str, manquantes[:20]))}")
    return geometrie


def mailler_cao(gmsh, entree: Path, reglages: dict):
    """Maillage tétraédrique de la CAO (OG8–OG10) ; rend une
    hub_maillage_cao.MaillageCAO."""
    import numpy as np

    from mailleur.hub_maillage_cao import MaillageCAO

    _dire("AVANCEMENT", "lecture")
    gmsh.option.setNumber("Geometry.OCCImportLabels", 1)                 # OG8
    gmsh.model.add("simulhub")
    gmsh.model.occ.importShapes(str(entree))
    gmsh.model.occ.synchronize()
    volumes = [t for _d, t in gmsh.model.getEntities(3)]
    if not volumes:
        raise RuntimeError("SANS_VOLUME aucun volume dans ce fichier : le maillage de coques n'est pas encore prévu")
    ordre = int(reglages.get("ordre", 1))
    gmsh.option.setNumber("Mesh.MeshSizeMax", float(reglages["taille"]))
    gmsh.option.setNumber("Mesh.MeshSizeMin", float(reglages["taille_min"]))
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", int(reglages.get("finesse", 12)))
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 1)
    gmsh.option.setNumber("Mesh.Optimize", 1)
    for raffinement in reglages.get("raffinements", []):                 # OG9
        faces = [(2, int(f)) for f in raffinement["faces"]]
        if faces:
            points = gmsh.model.getBoundary(faces, combined=False, oriented=False, recursive=True)
            gmsh.model.mesh.setSize([(0, abs(t)) for d, t in points if d == 0], float(raffinement["taille"]))
    hexas = [int(f) for f in reglages.get("hexas", [])]                  # OG11
    balayes: set[int] = set()
    if hexas:
        _dire("AVANCEMENT", "balayage")
        gmsh.option.setNumber("Mesh.RecombinationAlgorithm", 2)
        visees: dict[int, set[int]] = {}                 # face source -> volumes qu'elle touche
        for face in hexas:
            hauts, _bas = gmsh.model.getAdjacencies(2, face)
            visees[face] = {int(v) for v in hauts}
        couches = int(reglages.get("couches", 0))
        tous = set().union(*visees.values())
        balayes = set(gmsh.model.mesh.setExtrudedAutomatic(
            [(3, v) for v in sorted(tous)] + [(2, f) for f in hexas],
            numElements=[couches] if couches > 0 else [], recombine=True,
            size=float(reglages["taille"]) if couches <= 0 else 0.))
        # Recombinée APRÈS le tri : une source dont le volume n'est pas un
        # balayage resterait en quadrangles et donnerait des pyramides (OG12).
        for face, touches in visees.items():          # (pas « volumes » : déjà la liste de tous)
            if touches and touches <= balayes:
                gmsh.model.mesh.setRecombine(2, face)
        for volume in sorted(tous - balayes):
            _dire("AVERTISSEMENT", f"volume {volume} : pas un balayage depuis la face choisie, reste en tétraèdres")
    _dire("AVANCEMENT", "maillage")
    gmsh.model.mesh.generate(3)
    if ordre == 2:
        _dire("AVANCEMENT", "ordre2")
        gmsh.option.setNumber("Mesh.SecondOrderIncomplete", 1)      # OG12 : hexa 20, pas 27
        gmsh.model.mesh.setOrder(2)
    _dire("AVANCEMENT", "rassemblement")
    etiquettes, coordonnees, _ = gmsh.model.mesh.getNodes()
    etiquettes = np.asarray(etiquettes, dtype=np.int64)
    rang = np.full(int(etiquettes.max()) + 1 if len(etiquettes) else 1, -1, dtype=np.int64)
    rang[etiquettes] = np.arange(len(etiquettes))
    # OG12 : type Gmsh -> nombre de nœuds accepté (4 tétra, 11 tétra 10, 5 hexa 8, 6 prisme 6).
    acceptes = {4: 4, 11: 10, 5: 8, 6: 6, 17: 20}
    ids, elements, pieces, nombres = [], [], [], []
    for volume in volumes:
        types, numeros, noeuds = gmsh.model.mesh.getElements(3, volume)
        for genre, liste_ids, liste in zip(types, numeros, noeuds):
            nom_type, _dim, _o, n = gmsh.model.mesh.getElementProperties(genre)[:4]
            if acceptes.get(int(genre)) != n:
                raise RuntimeError(f"MAILLAGE éléments non pris en charge ({nom_type}, {len(liste_ids)}) "
                                   f"dans le volume {volume}")
            ids.append(np.asarray(liste_ids, dtype=np.int64))
            elements.append(rang[np.asarray(liste, dtype=np.int64)].reshape(-1, n))
            pieces.append(np.full(len(liste_ids), volume, dtype=np.int64))
            nombres.append(np.full(len(liste_ids), n, dtype=np.int64))
    if not ids:
        raise RuntimeError("MAILLAGE aucun élément produit")
    ids = np.concatenate(ids)
    largeur = max(b.shape[1] for b in elements)                          # MC13 : complété par -1
    elements = [np.pad(b, ((0, 0), (0, largeur - b.shape[1])), constant_values=-1) for b in elements]
    _dire("AVANCEMENT", "qualite")
    qualites = np.asarray(gmsh.model.mesh.getElementQualities(ids.tolist(), "minSICN"), dtype=float)
    faces_tags, debuts, faces_noeuds, peau, peau_faces = [], [0], [], [], []
    for _d, face in gmsh.model.getEntities(2):
        noeuds_face = gmsh.model.mesh.getNodes(2, face, includeBoundary=True)[0]
        bloc = np.unique(rang[np.asarray(noeuds_face, dtype=np.int64)])
        faces_tags.append(face)
        faces_noeuds.append(bloc)
        debuts.append(debuts[-1] + len(bloc))
        types, _n, noeuds = gmsh.model.mesh.getElements(2, face)
        for genre, liste in zip(types, noeuds):
            n = gmsh.model.mesh.getElementProperties(genre)[3]
            bloc = rang[np.asarray(liste, dtype=np.int64)].reshape(-1, n)
            sommets = 4 if gmsh.model.mesh.getElementProperties(genre)[0].startswith("Quad") else 3
            facettes = np.full((len(bloc), 4), -1, dtype=np.int64)          # MC14 : triangle -> -1 en 4e
            facettes[:, :sommets] = bloc[:, :sommets]
            peau.append(facettes)
            peau_faces.append(np.full(len(bloc), face, dtype=np.int64))

    def coller(morceaux, forme):
        return np.concatenate(morceaux).astype(np.int64) if morceaux else np.zeros(forme, dtype=np.int64)
    return MaillageCAO(
        ordre=ordre, noeuds_ids=etiquettes,
        noeuds=np.asarray(coordonnees, dtype=float).reshape(-1, 3),
        elements_ids=ids, elements=np.vstack(elements), elements_pieces=np.concatenate(pieces),
        elements_types=np.concatenate(nombres),
        qualites=qualites, faces_tags=np.asarray(faces_tags, dtype=np.int64),
        faces_debuts=np.asarray(debuts, dtype=np.int64), faces_noeuds=coller(faces_noeuds, (0,)),
        peau=coller(peau, (0, 4)), peau_faces=coller(peau_faces, (0,)),
        reglages=dict(reglages), version_gmsh=gmsh.__version__)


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
            if ligne.startswith(("Warning", "Error")):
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
