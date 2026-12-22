# -*- coding: utf-8 -*-
"""SimulHub — test_hub_m8_transitions.py, version 1.0 (2026-12-22, M8 phase 2)

Pièces collées, l'une en hexas, l'autre en tétraèdres (OG19), avec le VRAI
Gmsh : conformité, qualité, refus, puis usage des pyramides par les surfaces,
charges, contacts, liaisons, historiques et par les deux .rad.
Ignoré sans gmsh. Aucun solveur n'est lancé ici.
"""
from collections import Counter

import numpy as np
import pytest

from mailleur import hub_calcul as ca, hub_definitions_cao as dc, hub_export_rad as ex
from mailleur import hub_fichier_modele as fm, hub_jeux as hj, hub_lanceur as hl, hub_maillage_cao as mc
from mailleur import hub_proprietes as hp
from vue3d.hub_maillage import lire_rad


def _step(chemin, dessiner):
    try:
        import gmsh
    except (ImportError, OSError) as erreur:
        pytest.skip(f"gmsh indisponible : {erreur}")
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        dessiner(gmsh.model.occ)
        gmsh.model.occ.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    return chemin


@pytest.fixture(scope="module")
def pile(tmp_path_factory):
    """Trois blocs empilés sur z (0-5-15-20), même section 20 × 20."""
    def dessiner(o):
        o.addBox(0, 0, 0, 20, 20, 5)
        o.addBox(0, 0, 5, 20, 20, 10)
        o.addBox(0, 0, 15, 20, 20, 5)
    chemin = _step(tmp_path_factory.mktemp("cao") / "pile.step", dessiner)
    return chemin, hl.lire_geometrie(chemin, utiliser_cache=False)


def _face(g, piece, axe, valeur):
    """Face plane de `piece` dont tous les points ont la coordonnée donnée."""
    for f in g.pieces[piece].faces:
        points = g.points[g.triangles[g.faces_triangles == f]].reshape(-1, 3)[:, axe]
        if np.allclose(points, valeur, atol=1e-6):
            return f
    raise AssertionError("face introuvable")


def _mailler(pile, tailles=(3., 3., 3.), ordre=1, hexas=((1, 0.),), collages=2):
    """Colle les blocs (les `collages` premières interfaces) ; `hexas` : (pièce, cote z de sa face de départ)."""
    chemin, g = pile
    paires = [(_face(g, 1, 2, 5), _face(g, 2, 2, 5)), (_face(g, 2, 2, 15), _face(g, 3, 2, 15))][:collages]
    return hl.mailler(chemin, {
        "par_piece": {str(i): dict(taille=t, taille_min=t / 20, ordre=ordre, finesse=12)
                      for i, t in enumerate(tailles, 1)},
        "liaisons": [dict(genre="collee", a=a, b=b) for a, b in paires],
        "balayages": [mc.balayage("extrusion", [_face(g, p, 2, z)], f"E{p}") for p, z in hexas]})


@pytest.fixture(scope="module")
def mixte(pile):
    """Hexas en bas et en haut, tétraèdres au milieu : deux interfaces."""
    return _mailler(pile, hexas=((1, 0.), (3, 20.)))


def _volume(m):
    """Volume total, chaque face d'élément tournée vers l'extérieur."""
    total = 0.
    for e, k in zip(m.elements, m.elements_types):
        centre = m.noeuds[e[:k]].mean(axis=0)
        for coins in mc.FACES_ABAQUS[int(k)].values():
            p = m.noeuds[e[list(coins)]] - centre
            for i in range(1, len(p) - 1):
                total += abs(np.dot(p[0], np.cross(p[i], p[i + 1]))) / 6
    return total


def test_transition_conforme(pile, mixte):
    """OG19 : aucune fente (une face vue une fois est sur la peau extérieure),
    volume exact, pyramides dans la pièce en tétraèdres, une par quadrangle."""
    m, (_, g) = mixte, pile
    assert hp.types_par_piece(m) == {1: {8}, 2: {4, 5}, 3: {8}}
    vues = Counter(tuple(sorted(e[list(c)].tolist())) for e, k in zip(m.elements, m.elements_types)
                   for c in mc.FACES_ABAQUS[int(k)].values())
    assert set(vues.values()) == {1, 2}
    bords = {0: (0, 20), 1: (0, 20), 2: (0, 20)}
    for coins in (c for c, n in vues.items() if n == 1):
        p = m.noeuds[list(coins)]
        assert any(np.allclose(p[:, a], v, atol=1e-6) for a, vs in bords.items() for v in vs)
    assert _volume(m) == pytest.approx(20 * 20 * 20, rel=1e-6)
    bas, haut = _face(g, 1, 2, 5), _face(g, 3, 2, 15)
    quadrangles = sum(int((m.peau_faces == f).sum()) for f in (bas, haut))
    assert int((m.elements_types == 5).sum()) == quadrangles > 0
    for a, b in ((bas, _face(g, 2, 2, 5)), (haut, _face(g, 2, 2, 15))):
        np.testing.assert_array_equal(np.sort(m.noeuds_de_faces([a])[0]), np.sort(m.noeuds_de_faces([b])[0]))


@pytest.mark.parametrize("tailles", [(3., 3., 3.), (4., 1.5, 4.), (1.5, 4., 1.5)])
def test_qualite_de_la_transition(pile, tailles):
    """OG19 : sans l'optimisation et la taille progressive, minSICN tombait à 0,015."""
    m = _mailler(pile, tailles, hexas=((1, 0.), (3, 20.)))
    assert 5 in m.elements_types
    assert m.qualites.min() > mc.SEUIL_QUALITE


def test_refus_second_ordre(pile):
    """La pyramide à 13 nœuds n'existe pas dans RADIOSS ; tout en hexas reste permis."""
    with pytest.raises(hl.ErreurMailleur, match="13 nœuds"):
        _mailler(pile, ordre=2)
    # Une face collée appartient aux deux pièces : la ligne balaie 1 et 2.
    # La pièce 3, libre, garde ses tétraèdres quadratiques.
    m = _mailler(pile, ordre=2, hexas=((2, 5.),), collages=1)
    assert hp.types_par_piece(m) == {1: {20}, 2: {20}, 3: {10}}


def test_source_collee_donne_des_hexas(pile):
    """Départ sur la face collée elle-même : des hexas, pas des prismes."""
    m = _mailler(pile, hexas=((1, 0.), (2, 15.)))
    assert hp.types_par_piece(m) == {1: {8}, 2: {4, 5}, 3: {8}}
    assert any("volume 2 pas un balayage" in a for a in m.avertissements)
    assert m.qualites.min() > mc.SEUIL_QUALITE


def test_refus_revolution_complete_collee_a_des_tetras(tmp_path):
    """Un quart de tube complété sur 360° laisserait sa voisine en secteur."""
    def dessiner(o):
        for z in (0, 10):
            profil = o.addRectangle(20, 0, 0, 10, 10)
            o.rotate([(2, profil)], 0, 0, 0, 1, 0, 0, np.pi / 2)
            o.translate([(2, profil)], 0, 0, z)
            o.revolve([(2, profil)], 0, 0, 0, 0, 0, 1, np.pi / 2)
            o.remove([(2, profil)], recursive=True)
    chemin = _step(tmp_path / "quart.step", dessiner)
    g = hl.lire_geometrie(chemin, utiliser_cache=False)
    assert len(g.pieces) == 2
    reglages = {"taille": 4., "taille_min": .4,
                "liaisons": [dict(genre="collee", a=_face(g, 1, 2, 10), b=_face(g, 2, 2, 10))]}
    ligne = dict(genre="revolution", faces=[_face(g, 1, 1, 0)], nom="R")
    with pytest.raises(hl.ErreurMailleur, match="révolution complète"):
        hl.mailler(chemin, dict(reglages, balayages=[mc.balayage(**ligne, complet=True)]))
    m = hl.mailler(chemin, dict(reglages, balayages=[mc.balayage(**ligne)]))
    assert 5 in m.elements_types and m.qualites.min() > mc.SEUIL_QUALITE


def test_face_decoupee_par_une_piece_plus_petite(tmp_path):
    """Limite dite clairement : la grande pièce reste en tétraèdres. Le petit
    bloc, lui, passe en hexas avec des pyramides sous sa base."""
    def dessiner(o):
        o.addBox(0, 0, 0, 20, 20, 5)
        o.addBox(5, 5, 5, 8, 8, 10)
    chemin = _step(tmp_path / "bossage.step", dessiner)
    g = hl.lire_geometrie(chemin, utiliser_cache=False)
    reglages = {"taille": 3., "taille_min": .3,
                "liaisons": [dict(genre="collee", a=_face(g, 1, 2, 5), b=_face(g, 2, 2, 5))]}
    grande = hl.mailler(chemin, dict(reglages, balayages=[mc.balayage("extrusion", [_face(g, 1, 2, 0)])]))
    assert set(grande.elements_types) == {4}
    assert any("découpe une de ses faces" in a for a in grande.avertissements)
    petite = hl.mailler(chemin, dict(reglages, balayages=[mc.balayage("extrusion", [_face(g, 2, 2, 15)])]))
    assert hp.types_par_piece(petite) == {1: {4, 5}, 2: {8}}
    assert petite.qualites.min() > mc.SEUIL_QUALITE


def test_surfaces_de_l_interface_et_du_contact(pile, mixte):
    """La face collée se lit des deux côtés (base des pyramides ou hexas) ;
    la peau d'une pièce à pyramides, base d'un contact, est fermée et sortante."""
    m, (_, g) = mixte, pile
    types = dict(zip(m.elements_ids.tolist(), m.elements_types.tolist()))
    for face, piece, attendu in ((_face(g, 1, 2, 5), 1, 8), (_face(g, 2, 2, 5), 2, 5)):
        cotes, perdus = mc.faces_d_elements(m, [face], [piece])
        assert not perdus and {types[e] for e, _ in cotes} == {attendu}
    peau = hj.peau(m, pieces=[2])
    somme, volume = np.zeros(3), 0.
    for f in peau:
        p = m.noeuds[f[f >= 0]]
        for i in range(1, len(p) - 1):
            normale = np.cross(p[i] - p[0], p[i + 1] - p[0]) / 2
            somme += normale
            volume += np.dot(p[0], normale) / 3
    np.testing.assert_allclose(somme, 0, atol=1e-8)
    assert volume == pytest.approx(20 * 20 * 10, rel=1e-9)


def test_paire_rad_complete(pile, mixte, tmp_path):
    """Pression, force répartie, corps rigide et historique /TH/BRIC sur des
    pyramides ; chaque pyramide relue avec ses cinq nœuds."""
    m, (_, g) = mixte, pile
    milieu = _face(g, 2, 2, 5)
    selections = [fm.SelectionNommee("Interface", [fm.FaceRetenue(milieu)]),
                  fm.SelectionNommee("Cote", [fm.FaceRetenue(_face(g, 2, 0, 0))]),
                  fm.SelectionNommee("Dessus", [fm.FaceRetenue(_face(g, 2, 2, 15))]),
                  fm.SelectionNommee("Milieu", pieces=[fm.PieceRetenue(2)])]
    calcul = ca.Calcul(provisoire=True)
    calcul.charges = [dict(nom="Pression", genre="PLOAD", axe="Z", selection="Interface", courbe="0 0\n0,001 1"),
                      dict(nom="Force", genre="FORCE_DISTRIBUEE", axe="Z", selection="Cote",
                           courbe="0 0\n0,001 10", repartition="aire")]
    calcul.suivis = [dict(famille="BRIC", selection="Milieu", genre="STRESS")]
    projet = tmp_path / "cas.shm"
    definitions = dc.Definitions()
    definitions.proprietes = [hp.propriete("Milieu HA8", [2], {"Isolid": 14})]
    definitions.references = [dc.reference("Pilote", xyz=("10", "10", "30"))]
    definitions.rigides = [dc.rigide("Bride", reference_="Pilote", selections=["Dessus"])]
    r = ex.generer(projet, m, {1: "Bas", 2: "Milieu", 3: "Haut"}, selections, definitions, None, calcul,
                   ex.empreintes(projet), pieces_de_face={t: f.pieces for t, f in g.faces.items()})
    texte = r.copie.read_text(encoding="latin-1")
    assert "/PLOAD/" in texte and "/CLOAD/" in texte and "/TH/BRIC/" in texte and "/RBODY/" in texte
    relu = lire_rad(r.copie)
    par_genre = Counter()
    for bloc in relu.blocs:
        par_genre[bloc.genre] += len(bloc.numeros)
    noms = {4: "tetra4", 5: "pyramide5", 8: "hexa8"}
    assert par_genre == {noms[int(k)]: int((m.elements_types == k).sum()) for k in (4, 5, 8)}
    pyramides = {n: v for b in relu.blocs if b.genre == "pyramide5" for n, v in zip(b.numeros, b.noeuds)}
    for i in np.flatnonzero(m.elements_types == 5):
        assert pyramides[int(m.elements_ids[i])] == tuple(m.noeuds_ids[m.elements[i, :5]].tolist())
