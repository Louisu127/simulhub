# -*- coding: utf-8 -*-
"""SimulHub — export natif — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.18 (2026-12-25, avertissement formulation à un point et plasticité, ER6) ; 1.17 (2026-12-25, articulations sur un nœud secondaire, ER5) ; 1.16 (2026-12-24, M5 : LPRONY avec LAW70, ER4 corrigé) ; 1.15 (2026-12-22, M5 : /BEGIN à la version du catalogue, ER3) ; 1.14 (M8, pyramide linéaire) ; 1.13 (2026-12-22, M6 : articulations, points entraînés, jeux) ; 1.12 (2026-12-22, M6 : remarques sur les options de contact) ; 1.11 (M7, historiques et sections) ; 1.10 (2026-12-22, M6 : contacts sur des sélections, contrôles des liaisons) ; 1.9 (M5, contrôle préalable des matériaux) ; 1.8 (M8, prismes quadratiques) ; 1.7 (2026-12-21, mouvements imposés) ; 1.6 (2026-12-21, repères cartésiens fixes) ; 1.4 (2026-12-21 : contrôle préalable du maillage et des affectations) ; 1.3 (2026-12-20, force distribuée). ER1 Les propriétés sont résolues par pièce avant publication.
Groupes de solides et de nœuds. Maillage Gmsh en mémoire -> Starter et Engine.
Les deux documents sont construits hors des cibles. Publication avec contrôle
des versions et restauration en cas d'erreur d'écriture. L'original de base
reste disponible pour la page Modèle, suivant la convention de radcoeur.
M4 (1.8, 2026-12-21) Les rotations sont contrôlées indépendamment des
translations et nécessitent un point de référence /RBODY actif.
ER3 (1.15, M5) /BEGIN porte la version du catalogue des cartes : matériaux et
contacts sont composés à ce format, et le Starter choisit le sien d'après
/BEGIN. Sans catalogue (géométrie seule), VERSION_CARTES : les cartes écrites
à la main ici ont la même forme en 2025 et en 2026.
ER4 (1.15, M5) /VISC/LPRONY n'agit que si la formulation vaut 10 ou 12 : une
propriété qui en donne une autre est signalée, sans bloquer la génération.
(1.16) LAW70 ne l'accepte dans aucun cas connu : le Starter y remplace Ismstr 10
par sa valeur par défaut (messages 1092 et 3018, essai de Louis du 2026-12-24).
La remarque conseille donc /VISC/PRONY, et non plus Ismstr 10.
ER5 (1.17) Un point maître cité par une articulation reçoit un nœud de plus, au
même endroit, ajouté au groupe de son /RBODY (AR6 de hub_articulations). Son
numéro suit ceux des points de référence, il n'est dans aucune sélection.
ER6 (1.18) Métal plastique sur des hexaèdres, prismes ou pyramides à un point
d'intégration : remarque, jamais un refus. Avec Isolid 24, le tube de Louis
(2026-12-25) se tassait au lieu de plisser ; avec Isolid 17, il plisse. La même
remarque est montrée au bilan avant export et dans le compte rendu.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
import shutil
import tempfile
from pathlib import Path

import numpy as np

from coeur.hub_langue import tr
from mailleur import hub_articulations as ha, hub_definitions_cao as dc, hub_maillage_cao as mc
from mailleur.hub_calcul import MOUVEMENTS, ROTATIONS, nombre, reel, racine
from mailleur import hub_jeux as hj, hub_liaisons as hl
from mailleur import hub_reperes as rp
from mailleur.hub_force_distribuee import DISTRIBUEE, aires_nodales, contour
from mailleur import hub_proprietes as hp
from radcoeur import rad_edition as ed

__version__ = "1.18"

# ER3 : version de /BEGIN quand aucun catalogue n'est chargé.
VERSION_CARTES = 2025

# Rangs Gmsh -> ordre du Starter (composés avec la permutation du convertisseur).
SOLIDES = {
    4: ("TETRA4", [0, 2, 1, 3]),
    # M8 : /BRICK dégénéré symétriquement, les quatre coins supérieurs
    # coïncident au sommet. Le .npz conserve bien cinq nœuds distincts.
    5: ("BRICK", [0, 1, 2, 3, 4, 4, 4, 4]),
    6: ("BRICK", [0, 1, 2, 2, 3, 4, 5, 5]),
    8: ("BRICK", list(range(8))),
    10: ("TETRA10", [0, 2, 1, 3, 6, 5, 4, 7, 8, 9]),
    # PR 45, IR5. Deux arêtes écrasées, leur milieu vaut zéro dans le Starter.
    15: ("BRIC20", [0, 1, 2, 2, 3, 4, 5, 5, 6, 9, None, 7, 8, 10, 11, 11, 12, 14, None, 13]),
    20: ("BRIC20", [0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 13, 9, 10, 12, 14, 15, 16, 18, 19, 17]),
}


def entiers(ids):
    return "".join(f"{int(i):10d}" for i in ids)


def controler(m, pieces=None):
    """ER2. Refuse les tableaux incohérents avant tout accès par indice."""
    for ids in (m.noeuds_ids, m.elements_ids):
        if (ids.ndim != 1 or not ids.size or ids.dtype.kind not in "iu"
                or ids.min() <= 0 or ids.max() > 9999999999 or len(np.unique(ids)) != len(ids)):
            raise ValueError(tr("Numéros de nœuds ou éléments absents, invalides ou dupliqués."))
    n, e = len(m.noeuds_ids), len(m.elements_ids)
    if (m.noeuds.shape != (n, 3) or m.noeuds.dtype.kind not in "fiu" or not np.isfinite(m.noeuds).all()
            or m.elements.ndim != 2 or m.elements.shape[0] != e or m.elements.dtype.kind not in "iu"
            or m.elements_types.shape != (e,) or m.elements_types.dtype.kind not in "iu"
            or m.elements_pieces.shape != (e,) or m.elements_pieces.dtype.kind not in "iu"
            or m.elements_pieces.min() <= 0):
        raise ValueError(tr("Maillage incohérent."))
    if m.qualites.shape not in ((0,), (e,)) or m.qualites.dtype.kind not in "fiu" or (
            not np.isfinite(m.qualites).all() or (m.qualites <= 0).any()):
        raise ValueError(tr("Qualité minSICN invalide ou non positive. Vérifiez le maillage."))
    if pieces is not None:
        absentes = set(m.elements_pieces.tolist()) - set(pieces)
        if absentes:
            raise ValueError("\n".join(tr("Pièce {piece} : absente de la géométrie.").format(piece=tag)
                                       for tag in sorted(absentes)))
    for k in np.unique(m.elements_types):
        if k not in SOLIDES or k > m.elements.shape[1]:
            raise ValueError(tr("Type de solide non pris en charge ({k} nœuds).").format(k=k))
        t = m.elements[m.elements_types == k, :k]
        if (t.min() < 0 or t.max() >= n or (np.diff(np.sort(t), axis=1) == 0).any()):
            raise ValueError(tr("Connectivité d’élément invalide."))
    # La peau et les listes de nœuds par face sont indépendantes : vérifier
    # les deux. Les nœuds intérieurs et les faces vides sont autorisés.
    tags, debuts, noeuds, peau, faces = (m.faces_tags, m.faces_debuts, m.faces_noeuds, m.peau, m.peau_faces)
    if (any(v.ndim != 1 for v in (tags, debuts, noeuds, faces))
            or any(v.dtype.kind not in "iu" for v in (tags, debuts, noeuds, peau, faces))
            or len(np.unique(tags)) != len(tags) or (tags <= 0).any()
            or debuts.shape != (len(tags)+1,) or debuts[0] != 0 or debuts[-1] != len(noeuds)
            or (debuts[1:] < debuts[:-1]).any() or (noeuds < 0).any() or (noeuds >= n).any()
            or peau.shape != (len(faces), 4) or (peau[:, :3] < 0).any()
            or (peau[:, 3] < -1).any() or (peau >= n).any()
            or (np.diff(np.sort(peau, axis=1), axis=1) == 0).any()
            or not np.isin(faces, tags).all()):
        raise ValueError(tr("Maillage de surface incohérent."))


def problemes_affectations(definitions, types, ressources, provisoire=False, *, verifier_materiaux=True,
                          selections=()):
    """ER2. Contrôles communs au bilan CAO et à la génération, sans écrire de carte.

    Les identifiants sont les tags des volumes CAO, avant numérotation RAD.
    Les matériaux sont composés à blanc pour le bilan. La génération
    vérifie réellement les cartes et leurs identifiants, sans seconde composition.
    Les contacts suivent la même règle (LI1, LI2 de hub_liaisons) ; `selections` :
    sélections nommées du modèle, pour contrôler celles données aux rôles.
    """
    from radcoeur import rad_contacts as rk, rad_unites
    from radcoeur.rad_cartes import ErreurRadEdit
    motifs = [tr("Volume {tag} : séparez les BRIC20 des autres solides.").format(tag=tag)
              for tag, genres in sorted(types.items()) if hp.BRIC20.intersection(genres) and set(genres) - hp.BRIC20]
    sans = set(types) - {p for mat in definitions.materiaux if mat["actif"] for p in mat["pieces"]}
    if sans and not provisoire:
        motifs.append(tr("Volumes sans matériau actif : {tags}.").format(tags=sorted(sans)))
    for ligne in definitions.materiaux + definitions.proprietes + definitions.conditions + definitions.contacts:
        if not ligne["actif"]:
            continue
        volumes = set(ligne.get("pieces", ())) | {p for v in ligne.get("roles", {}).values() for p in v}
        for p in sorted(volumes - set(types)):
            motifs.append(tr("{ligne} : pièce {piece} absente du starter (pas maillée ?).").format(
                ligne=ligne["nom"], piece=p))
    actifs_m = [m for m in definitions.materiaux if m["actif"]]
    actifs_c = [c for c in definitions.contacts if c["actif"]]
    if (actifs_m or actifs_c) and getattr(ressources, "catalogue", None) is None:
        motifs.append(getattr(ressources, "motif_catalogue", "") or getattr(ressources, "motif_materiaux", "")
                      or tr("Catalogue des cartes indisponible. Vérifiez cfg_radioss dans rad_config.ini."))
    materiaux = {x.nom: x for x in (getattr(ressources, "materiaux", None) or ())}
    catalogue = getattr(ressources, "catalogue", None)
    schema = getattr(ressources, "schema", None)
    for m in actifs_m:
        bib = materiaux.get(m["materiau"])
        if bib is None:
            if m["materiau"]:
                motifs.append(tr("{ligne} : « {materiau} » n'est pas dans la bibliothèque.").format(
                    ligne=m["nom"], materiau=m["materiau"]))
            continue
        if not verifier_materiaux or catalogue is None:
            continue
        if schema is None:
            motifs.append(f"{m['nom']} : {getattr(ressources, 'motif_materiaux', '') or tr('Schéma de matériaux indisponible.')}")
            continue
        try:
            dc.controler_materiau(schema, catalogue, bib, m, rad_unites.systeme("Mg", "mm", "s"))
        except (ErreurRadEdit, dc.ErreurDefinitions) as erreur:
            motifs.append(f"{m['nom']} : {erreur}")
    biblio = getattr(ressources, "contacts", None)
    recettes = {x.nom: x for x in (biblio.contacts if biblio else ())}
    recensement = rk.Recensement(pieces_bric20={tag for tag, genres in types.items() if hp.BRIC20.intersection(genres)})
    for c in actifs_c:
        recette = recettes.get(c["recette"])
        if recette is None:
            if c["recette"]:
                motifs.append(tr("{ligne} : recette « {recette} » absente de la bibliothèque.").format(
                    ligne=c["nom"], recette=c["recette"]))
            continue
        motifs.extend(f"{c['nom']} : {motif}" for motif in rk.controler_surfaces_maillage(recette, c["roles"], recensement))
        cibles = [f"{c['nom']} : {motif}" for motif in hl.controler_cibles(c, recette, selections)]
        motifs.extend(cibles)
        if cibles or not verifier_materiaux or catalogue is None or schema is None:
            continue                      # sans schéma, le motif des contacts est dit par les ressources
        try:
            hl.controler_contact(c, recette, catalogue, schema.unites, rad_unites.systeme("Mg", "mm", "s"))
        except (ErreurRadEdit, dc.ErreurDefinitions) as erreur:
            motifs.append(f"{c['nom']} : {erreur}")
    return motifs


def base_starter(nom, m, pieces, selections, definitions, liaisons=(), pieces_de_face=None, aires=None,
                 version=VERSION_CARTES):
    """Modèle de base. FD2 : renseigne les aires des seules sélections demandées."""
    controler(m, pieces)
    return _base_starter(nom, m, pieces, selections, definitions, liaisons, pieces_de_face, aires, version)


def _base_starter(nom, m, pieces, selections, definitions, liaisons, pieces_de_face, aires, version):
    empreinte = m.empreinte() if any(s.de_maillage() for s in selections) else ""
    for s in selections:
        s.verifier_maillage(empreinte)
        if s.a_reparer():
            raise ValueError(tr("Sélection « {nom} » à refaire après perte de faces ou de points.").format(nom=s.nom))
    noms = {cle: {} for cle in ("pieces", "selections", "references", "rigides")}
    prises = set()
    donnees = {s.nom.lower(): s.cibles() for s in selections}
    references, rigides = dc.pour_inp(definitions, donnees, m)
    unites = f"{'Mg':>20}{'mm':>20}{'s':>20}"
    lignes = ["#RADIOSS STARTER", "/BEGIN", racine(nom), entiers([version, 0]), unites, unites,
              "/MAT/ELAST/1", mc.MATERIAU_PROVISOIRE, reel(7.85e-9) + reel(0), reel(210000) + reel(.3)]
    pids = {}
    types_par_piece = hp.types_par_piece(m)
    erreurs = hp.problemes(definitions.proprietes, set(pieces), types_par_piece)
    if erreurs:
        raise hp.ErreurPropriete("\n".join(erreurs))
    affectations = {tag: p for p in definitions.proprietes if p["actif"] for tag in p["pieces"]}
    for pid, (tag, types) in enumerate(sorted(types_par_piece.items()), 1):
        if hp.BRIC20.intersection(types) and types - hp.BRIC20:
            raise ValueError(tr("Volume {tag} : séparez les BRIC20 des autres solides.").format(tag=tag))
        titre = mc.nom_abaqus(pieces[tag][:85], prises)
        noms["pieces"][tag] = titre
        pids[tag] = pid
        lignes.extend([f"/PART/{pid}", titre, entiers([pid, 1, 0])])
        affectation = affectations.get(tag)
        nom_prop = mc.ascii_seul(affectation["nom"]).strip()[:100] if affectation else titre
        if not nom_prop or nom_prop.startswith(("/", "#")):
            nom_prop = titre
        lignes.extend(hp.lignes_solide(pid, nom_prop, types, affectation["reglages"] if affectation else None))
    lignes.append("/NODE")
    for i, xyz in zip(m.noeuds_ids, m.noeuds):
        lignes.append(f"{i:10}" + "".join(map(reel, xyz)))
    premier = int(m.noeuds_ids.max()) + 1
    articules = ha.maitres_articules(definitions.articulations, definitions.rigides)      # ER5
    if premier + len(references) + len(articules) > 10**10:
        raise ValueError(tr("Identifiant trop grand pour dix colonnes."))
    for i, (_, xyz) in enumerate(references, premier):
        lignes.append(f"{i:10}" + "".join(map(reel, xyz)))
    noms["articules"] = {}
    for n, xyz in references:
        if n.lower() in articules:
            noms["articules"][n.lower()] = i = premier + len(references) + len(noms["articules"])
            lignes.append(f"{i:10}" + "".join(map(reel, xyz)))
    for tag, pid in pids.items():
        dans = m.elements_pieces == tag
        for k in np.unique(m.elements_types[dans]):
            mot, ordre = SOLIDES[k]
            lignes.append(f"/{mot}/{pid}")
            for i in np.flatnonzero(dans & (m.elements_types == k)):
                numero = f"{m.elements_ids[i]:10}"
                if k == 15:
                    noeuds = [0 if j is None else m.noeuds_ids[m.elements[i, j]] for j in ordre]
                else:
                    noeuds = m.noeuds_ids[m.elements[i, ordre]]
                if k == 10:
                    lignes.extend([numero, entiers(noeuds)])
                elif k in hp.BRIC20:
                    lignes.extend([numero + entiers(noeuds[:8]), entiers(noeuds[8:16]), entiers(noeuds[16:])])
                else:
                    lignes.append(numero + entiers(noeuds))

    groupes, rangs, surfaces, noeuds_cibles, ids_surfaces = {}, {}, [], {}, {}
    def groupe(n, numeros):
        titre = mc.nom_abaqus(n[:85], prises)
        gid = len(groupes) + 1
        groupes[titre] = gid
        lignes.extend([f"/GRNOD/NODE/{gid}", titre])
        lignes.extend(entiers(numeros[i:i+10]) for i in range(0, len(numeros), 10))
        return titre

    for s in selections:
        indices, vides, perdus = m.noeuds_de_selection(*donnees[s.nom.lower()])
        if vides or perdus or len(donnees[s.nom.lower()][1]) != len(s.points) or set(s.volumes()) - pids.keys():
            raise ValueError(tr("Sélection incomplète dans le maillage « {nom} ».").format(nom=s.nom))
        if not len(indices):
            continue
        rangs[s.nom.lower()] = indices
        noeuds_cibles[s.nom] = m.noeuds_ids[indices]
        titre = groupe(s.nom, noeuds_cibles[s.nom])
        noms["selections"][s.nom] = titre
        if s.elements:
            lignes.extend([f"/GRBRIC/BRIC/{groupes[titre]}", titre])
            lignes.extend(entiers(s.elements[i:i+10]) for i in range(0, len(s.elements), 10))
        if s.faces:
            surfaces.append((titre, s.numeros()))
            if not s.points and not s.pieces and not s.de_maillage():
                ids_surfaces[s.nom] = len(surfaces)
    for i, (n, _) in enumerate(references, premier):
        noeuds_cibles[n] = [i]
        noms["references"][n] = {"noeud": i, "nset": groupe(n, [i])}
    for n, cites in rigides:
        if not cites or any(s.lower() not in rangs for s in cites):
            raise ValueError(tr("Sélection incomplète dans le maillage « {nom} ».").format(nom=n))
        indices = np.unique(np.concatenate([rangs[s.lower()] for s in cites]))
        numeros = m.noeuds_ids[indices]
        points = next((r.get("points", ()) for r in definitions.rigides if r["actif"] and r["nom"] == n), ())
        if points:                                                               # DC17
            par_nom = {nom.lower(): i for i, (nom, _) in enumerate(references, premier)}
            numeros = np.concatenate([numeros, [par_nom[p.lower()] for p in points]])
        secondaires = [noms["articules"][p] for p, corps in articules.items() if corps == n and p in noms["articules"]]
        noms["rigides"][n] = groupe(n, np.concatenate([numeros, secondaires]).astype(np.int64))
    for i, (genre, a, b) in enumerate(liaisons, 1):
        if genre == "collee":
            if not len(np.intersect1d(m.noeuds_de_faces([a])[0], m.noeuds_de_faces([b])[0])):
                raise ValueError(tr("Liaison {i} sans nœud commun.").format(i=i))
        else:
            for cote, face in (("A", a), ("B", b)):
                surfaces.append((mc.nom_abaqus(f"CONTACT_{i}_{cote}", prises), [face]))
    if surfaces:
        index = {int(n): i for i, n in enumerate(m.elements_ids)}
        ponderees = {sid: n for n, sid in ids_surfaces.items() if aires is not None and n in aires}
        for sid, (titre, faces) in enumerate(surfaces, 1):
            cotes, perdus = mc.faces_d_elements(m, faces, mc._pieces_de(faces, pieces_de_face))
            if perdus or not cotes:
                raise ValueError(tr("Surface sans élément associé « {nom} ».").format(nom=titre))
            lignes.extend([f"/SURF/SEG/{sid}", titre])
            segments = set()
            contours = {}
            for numero, cote in cotes:
                i = index[numero]
                coins = mc.FACES_ABAQUS[m.elements_types[i]][cote]
                cle = tuple(sorted(m.elements[i, list(coins)]))
                if cle in segments:
                    # Une face partagée des deux côtés ne définit pas un sens de pression unique.
                    ids_surfaces = {n: v for n, v in ids_surfaces.items() if v != sid}
                segments.add(cle)
                if sid in ponderees:
                    ordre_face = contour(m.elements_types[i], coins)
                    contours.setdefault(len(ordre_face), []).append(m.elements[i, list(ordre_face)])
                # Inverser le sens Abaqus pour obtenir la normale extérieure.
                ordre = [coins[0], *reversed(coins[1:])]
                lignes.append(" " * 10 + entiers(m.noeuds_ids[m.elements[i, ordre]]))
            if sid in ponderees and ponderees[sid] in ids_surfaces:
                cible = ponderees[sid]
                aires[cible] = aires_nodales(m, contours, noeuds_cibles[cible], cible)
    cibles = {n: groupes[t] for n, t in noms["selections"].items()}
    cibles.update({n: groupes[r["nset"]] for n, r in noms["references"].items()})
    return "\n".join([*lignes, "/END", ""]), noms, cibles, ids_surfaces, noeuds_cibles


def sorties(projet):
    return tuple(projet.with_name(projet.stem + suffixe) for suffixe in ("_0000.rad", "_0001.rad"))


def empreintes(projet):
    return {f: dc._empreinte(f) if f.exists() else None for f in sorties(projet)}


def publier(dossier, fichiers, attendus):
    """Prépare les sauvegardes avant de remplacer les fichiers sur le même volume."""
    anciennes, ecrits, sauvegardes = {}, [], []
    for i, cible in enumerate(fichiers):
        cible.parent.mkdir(parents=True, exist_ok=True)
        if cible.exists():
            ancienne = dossier / f"avant-{i}"
            shutil.copy2(cible, ancienne)
            anciennes[cible] = ancienne
    for cible, attendu in attendus.items():
        if (dc._empreinte(cible) if cible.exists() else None) != attendu:
            raise ValueError(tr("Fichier modifié pendant la génération « {nom} ».").format(nom=cible.name))
        if attendu and attendu != dc._empreinte(fichiers[cible]):
            racine_copie = cible.parent / "_radedit"
            racine_copie.mkdir(exist_ok=True)
            sauvegarde = Path(tempfile.mkdtemp(prefix="avant_", dir=racine_copie)) / cible.name
            shutil.copy2(anciennes[cible], sauvegarde)
            sauvegardes.append(sauvegarde)
    try:
        for cible, source in fichiers.items():
            os.replace(source, cible)
            ecrits.append(cible)
    except OSError:
        for cible in reversed(ecrits):
            if cible in anciennes:
                os.replace(anciennes[cible], cible)
            else:
                cible.unlink(missing_ok=True)
        raise
    return sauvegardes


def elements_historiques(m, selections):
    """Sélections admissibles pour TH/BRIC et sections, résolues sur le maillage courant."""
    from mailleur.hub_historiques import selection_elements
    return {s.nom: selection_elements(m, s) for s in selections if not s.a_reparer()}


def problemes_ams(calcul, definitions, types):
    """Les formulations tétraédriques à pression nodale/DT1 sont incompatibles avec AMS."""
    if calcul.reglages_engine.get("mode_dt") != "ams":
        return []
    affectations = {tag: p["reglages"] for p in definitions.proprietes if p["actif"] for tag in p["pieces"]}
    erreurs = []
    for tag, familles in types.items():
        r = hp.propriete("", reglages=affectations.get(tag))["reglages"]
        if (4 in familles and r["Itetra4"] == 3) or (10 in familles and r["Itetra10"] == 2):
            erreurs.append(tr("Pièce {tag} : formulation tétraédrique incompatible avec AMS. Choisissez la formulation standard dans les propriétés.").format(tag=tag))
    return erreurs


def remarques_viscosite(definitions, types, ressources):
    """ER4. Pièces où /VISC/LPRONY serait lue par le Starter puis ignorée par l'Engine.

    Ismstr automatique est résolu par le Starter (sgrtails.F) : 2 sur un BRIC20,
    10 avec les autres lois qui acceptent LPRONY. LAW70 : 11, et le Starter refuse
    10 ; 12 n'a pas été essayé, la remarque est donc donnée dans tous les cas.
    """
    schema = getattr(ressources, "schema", None)
    bibliotheque = {x.nom: x for x in (getattr(ressources, "materiaux", None) or ())}
    reglages = {tag: p["reglages"] for p in definitions.proprietes if p["actif"] for tag in p["pieces"]}
    messages = []
    for ligne in definitions.materiaux:
        visc = schema.modeles.get(ligne["viscosite"]) if schema and ligne["actif"] else None
        if visc is None or visc.alias != "VISC_LPRONY":
            continue
        bib = bibliotheque.get(ligne["materiau"])
        loi = ligne["loi"] or (dc.loi_par_defaut(schema, bib) if bib else "")
        for tag in sorted(set(ligne["pieces"]) & set(types)):
            if loi == "law70":
                messages.append(tr("{ligne} : la viscosité LPRONY n'est pas utilisable avec LAW70, elle sera sans effet "
                                   "sur la pièce {piece}. Choisissez la viscosité PRONY.").format(
                                       ligne=ligne["nom"], piece=tag))
                continue
            ismstr = hp.propriete("", reglages=reglages.get(tag))["reglages"]["Ismstr"]
            if ismstr == -1:
                ismstr = 2 if hp.BRIC20.intersection(types[tag]) else 10
            if ismstr not in (10, 12):
                messages.append(tr("{ligne} : la viscosité LPRONY sera sans effet sur la pièce {piece}. Choisissez "
                                   "« Déformation totale de Lagrange » (Ismstr 10) dans sa propriété.").format(
                                       ligne=ligne["nom"], piece=tag))
    return messages


# Formulations à un point d'intégration : la plasticité y est évaluée au centre seul (ER6).
ISOLID_UN_POINT = frozenset((1, 2, 24))
SOLIDES_LINEAIRES = frozenset((5, 6, 8))                 # Isolid ne concerne ni les tétraèdres ni les BRIC20


def remarques_formulation(definitions, types, ressources):
    """ER6. Pièces en métal plastique dont les éléments n'ont qu'un point d'intégration.

    Une remarque par ligne de matériau. Le modèle peut être correct (traction simple) :
    SimulHub ne sait pas si la pièce fléchit, il ne fait donc que prévenir.
    """
    schema = getattr(ressources, "schema", None)
    bibliotheque = {x.nom: x for x in (getattr(ressources, "materiaux", None) or ())}
    reglages = {tag: p["reglages"] for p in definitions.proprietes if p["actif"] for tag in p["pieces"]}
    messages = []
    for ligne in definitions.materiaux if schema else ():
        if not ligne["actif"]:
            continue
        bib = bibliotheque.get(ligne["materiau"])
        loi = schema.modeles.get(ligne["loi"] or (dc.loi_par_defaut(schema, bib) if bib else ""))
        if loi is None or "elasto_plastique" not in loi.types or loi.alias == "ELAST":
            continue                                     # le type couvre aussi l'acier purement élastique
        pieces = [tag for tag in sorted(set(ligne["pieces"]) & set(types))
                  if SOLIDES_LINEAIRES.intersection(types[tag])
                  and (hp.propriete("", reglages=reglages.get(tag))["reglages"]["Isolid"] or 24) in ISOLID_UN_POINT]
        if pieces:
            messages.append(tr("{ligne} : matériau plastique sur des éléments à un point d'intégration (pièces {pieces}). "
                               "Si la pièce fléchit ou se plisse, le résultat peut être faux. Choisissez « H8C · 8 points » "
                               "(Isolid 17) dans sa propriété. Le calcul sera plus long.").format(
                                   ligne=ligne["nom"], pieces=", ".join(map(str, pieces))))
    return messages


def generer(projet, m, pieces, selections, definitions, ressources, calcul, attendus,
            liaisons=(), pieces_de_face=None, verifier_source=None, autoriser=()):
    """Génère les deux .rad depuis le même instantané. Aucun .inp nécessaire."""
    projet = calcul.projet(Path(projet).resolve())
    starter, moteur = sorties(projet)
    if set(attendus) != {starter, moteur}:
        raise ValueError(tr("Chemins de sortie incohérents."))
    for f in attendus:
        if f not in autoriser and dc.etat_starter(f) == dc.RETOUCHE:
            raise ValueError(tr("Remplacement non confirmé pour {nom}.").format(nom=f.name))
    controler(m, pieces)
    types = hp.types_par_piece(m)
    noms_selections = [s.nom for s in selections]
    actifs = [r["nom"] for r in definitions.references if r["actif"]]
    erreurs = definitions.problemes(set(pieces), noms_selections)
    elements = elements_historiques(m, selections)
    contacts_actifs = [c["nom"] for c in definitions.contacts if c["actif"]]
    contacts = {n for n in contacts_actifs if contacts_actifs.count(n) == 1}
    erreurs += calcul.problemes(projet.stem, noms_selections + actifs, pivots=definitions.pivots(),
                                 elements=elements, contacts=contacts)
    erreurs += problemes_affectations(definitions, types, ressources, calcul.provisoire, verifier_materiaux=False,
                                      selections=selections)
    biblio = getattr(ressources, "contacts", None)
    refus, remarques = hl.interactions(definitions, m, selections, biblio.contacts if biblio else (), pieces_de_face,
                                         calcul.charges)
    remarques += hl.remarques_options(definitions, biblio.contacts if biblio else (),
                                      getattr(ressources, "catalogue", None))
    remarques += remarques_viscosite(definitions, types, ressources)
    remarques += remarques_formulation(definitions, types, ressources)
    erreurs += refus
    erreurs += problemes_ams(calcul, definitions, types)
    sans = set(types) - {p for mat in definitions.materiaux if mat["actif"] for p in mat["pieces"]}
    if erreurs:
        raise ValueError("\n".join(erreurs))
    if verifier_source:
        verifier_source()
    engine = calcul.engine(projet.stem)
    aires = {c["selection"]: None for c in calcul.charges
             if c.get("actif", True) and c["genre"] == DISTRIBUEE and c.get("repartition") == "aire"}
    base, noms, cibles, surfaces, noeuds = _base_starter(
        projet.stem, m, pieces, selections, definitions, liaisons, pieces_de_face, aires,
        getattr(getattr(ressources, "catalogue", None), "annee", None) or VERSION_CARTES)
    erreurs = calcul.problemes(projet.stem, cibles, surfaces, definitions.pivots(),
                                 elements=elements, contacts=contacts)
    if erreurs:
        raise ValueError("\n".join(erreurs))
    # Les mouvements de deux groupes différents peuvent partager des nœuds.
    imposes = {False: [], True: []}  # Translations et rotations indépendantes.
    for condition in definitions.conditions:
        if condition["actif"] and condition["genre"] == dc.BCS:
            if condition["selection"]:
                n = next((n for nom, n in noeuds.items() if nom.lower() == condition["selection"].lower()), None)
                if n is None:
                    raise ValueError(tr("Sélection incomplète dans le maillage « {nom} ».").format(nom=condition["selection"]))
            else:
                n = m.noeuds_ids[m.noeuds_de_selection(pieces=condition["pieces"])[0]]
            axes = rp.base(condition.get("repere"))
            ids = set(n)
            for i, bloque in enumerate(condition["ddl"]):
                if bloque:
                    imposes[i >= 3].append((axes[i % 3], ids))
    # Comparer la vitesse résultante aux blocages, même dans deux repères différents.
    for condition in definitions.conditions:
        if condition["actif"] and condition["genre"] == dc.INIROT:
            omega = np.array([nombre(v or 0) for v in condition["vitesse"]])
            omega = (omega / np.max(np.abs(omega))) @ rp.base(condition.get("repere"))
            cible = noeuds[condition["selection"]]
            if any(abs(np.dot(omega, axe)) > 1e-9 and not ids.isdisjoint(cible)
                   for axe, ids in imposes[True]):
                raise ValueError(tr("Mouvement incompatible avec un autre blocage « {nom} ».").format(
                    nom=condition["nom"]))
    for charge in calcul.charges:
        if charge.get("actif", True) and charge["genre"] in MOUVEMENTS:
            contraintes = imposes[charge["genre"] in ROTATIONS]
            axe = rp.direction(charge)
            cible = set(noeuds[charge["selection"]])
            if any(abs(np.dot(axe, autre)) > 1e-9 and not ids.isdisjoint(cible) for autre, ids in contraintes):
                raise ValueError(tr("Mouvement incompatible avec un autre blocage « {nom} ».").format(nom=charge["nom"]))
            contraintes.append((axe, cible))
    remarques += [x.phrase() for x in hj.mesurer(definitions, m, selections, biblio.contacts if biblio else ())
                  if x.anormale]                                                 # JX4 : rien n'est bloqué
    projet.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=projet.parent, prefix=".simulhub-") as tmp:
        dossier = Path(tmp)
        original = dossier / "base.rad"
        original.write_bytes(base.encode("latin-1"))
        modele = ed.ModeleEditable.ouvrir(original)
        reperes = rp.Reperes(calcul.cartes)
        interfaces = {}
        attente, rapport = dc.composer(modele, definitions, noms, ressources, reperes,
                                       interfaces_sorties=interfaces)
        texte = calcul.completer(modele.texte_modifie(attente), cibles, surfaces, noeuds, aires, reperes,
                                 elements=elements, contacts=interfaces, maillage=m)
        rapport.extend("⚠ " + r for r in remarques)
        if sans:
            rapport.append(tr("⚠ Matériau provisoire sur les volumes {tags}.").format(tags=sorted(sans)))
        fichiers = {ed.chemin_original(starter): original}
        for cible, contenu in ((starter, texte), (moteur, engine)):
            source = dossier / cible.name
            source.write_bytes(contenu.encode("latin-1"))
            marque = dossier / (cible.name + ".simulhub")
            marque.write_text(dc._empreinte(source), encoding="ascii")
            fichiers[dc.fichier_empreinte(cible)] = marque
            fichiers[cible] = source
        if verifier_source:
            verifier_source()
        copies = publier(dossier, fichiers, attendus)
    return Resultat(starter, moteur, rapport, copies)


@dataclass
class Resultat:
    copie: Path
    moteur: Path
    lignes: list
    sauvegardes: list
