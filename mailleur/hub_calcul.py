# -*- coding: utf-8 -*-
"""SimulHub — calcul explicite — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.7 (2026-12-25, /IOFLAG pour les rotations) ; 1.6 (2026-12-22, AMS et historiques M7) ; 1.5 (2026-12-22, réglages Engine M7) ; 1.4 (2026-12-21, rotations RBODY) ; 1.3 (2026-12-21, mouvements imposés) ; 1.2 (2026-12-21, repères cartésiens fixes) ; 1.1 (2026-12-20, force distribuée). Données du .shm et écriture Engine sans Qt.
Les temps sont exprimés en secondes. Les charges utilisent les noms des
sélections, jamais les numéros de groupes d'un maillage antérieur.
(1.7) Sans /IOFLAG avec Idrot = 1, le Starter prévient qu'il ne calcule pas les
rotations nodales d'un modèle de solides (avertissement 774) : la courbe serait
vide. La carte est écrite dès qu'un historique de rotation est demandé, sauf si
l'étude contient déjà un bloc /IOFLAG.
"""
from __future__ import annotations

import math
from mailleur import hub_reperes as rp, hub_historiques as hist
import re
from copy import deepcopy
from dataclasses import dataclass, field, asdict

from coeur.hub_langue import tr, marquer
from mailleur.hub_force_distribuee import DISTRIBUEE, coefficients, verifier_repartition
from radcoeur import rad_edition as ed

__version__ = "1.7"

SORTIES = {
    "VECT/DISP": marquer("Déplacement"), "VECT/VEL": marquer("Vitesse"),
    "VECT/ACC": marquer("Accélération"), "VECT/FREAC": marquer("Réaction aux appuis"),
    "VECT/CONT": marquer("Force de contact"), "VECT/PCONT": marquer("Pression de contact"),
    "VECT/CONT2": marquer("Force de liaison collée"), "VECT/PCONT2": marquer("Pression de liaison collée"),
    "VECT/FINT": marquer("Forces internes"), "VECT/FEXT": marquer("Forces externes"),
    "VECT/MREAC": marquer("Moments de réaction"), "VECT/FOPT": marquer("Forces et moments des entités rigides"),
    "BRICK/TENS/STRESS": marquer("Tenseur des contraintes"),
    "ELEM/VONM": marquer("Contrainte de von Mises"), "ELEM/EPSP": marquer("Déformation plastique"),
    "ELEM/ENER": marquer("Énergie"), "ELEM/HOURG": marquer("Énergie de hourglass"),
    "ELEM/AMS": marquer("Éléments traités par AMS"), "ELEM/DENS": marquer("Masse volumique"), "MASS": marquer("Masse"),
    "ELEM/DT": marquer("Pas de temps élémentaire"), "NODA/DT": marquer("Pas de temps nodal"),
    "NODA/DMAS": marquer("Masse ajoutée"),
}
HISTORIQUES = {
    "XYZ": marquer("Coordonnées"), "DR": marquer("Rotations"),
    "VR": marquer("Vitesses angulaires"), "AR": marquer("Accélérations angulaires"),
    "TEMP": marquer("Température nodale"),
    "D": marquer("Déplacements"), "V": marquer("Vitesses"), "A": marquer("Accélérations"),
    "REAC": marquer("Réactions aux appuis"), "MOM": marquer("Moments de réaction"),
}
MODES_DT = {"solveur": marquer("Automatique (défaut solveur)"),
            "element": marquer("Pas élémentaire"), "nodal": marquer("Pas nodal sans ajout de masse"),
            "masse": marquer("Pas nodal avec mass scaling"),
            "ams": marquer("Advanced Mass Scaling (AMS)")}
REGLAGES_ENGINE = dict(mode_dt="solveur", facteur_dt="0.9", minimum_dt="",
                       debut_anim="0", fin_anim="", pas_anim="",
                       cycles_print=100, lignes_print=50, console=True,
                       limite_energie="", limite_masse="")

CHARGES = {"GRAV": marquer("Accélération volumique (mm/s²)"), "PLOAD": marquer("Pression (MPa)"),
           "CLOAD": marquer("Force par nœud (N)"), "IMPDISP": marquer("Déplacement imposé (mm)"),
           "IMPVEL": marquer("Vitesse imposée (mm/s)"),
           "IMPACC": marquer("Accélération imposée (mm/s²)")}
# Les variantes angulaires partagent les identifiants de leur famille native.
ROTATIONS = {"MOMENT": "CLOAD", "ANGLE": "IMPDISP", "VITROT": "IMPVEL", "ACCROT": "IMPACC"}
MOUVEMENTS = ("IMPDISP", "IMPVEL", "IMPACC", "ANGLE", "VITROT", "ACCROT")
# CHARGES contient uniquement les familles de cartes natives du Starter.
GRANDEURS = {**CHARGES, DISTRIBUEE: marquer("Force distribuée (N)"),
             "MOMENT": marquer("Moment (N·mm)"), "ANGLE": marquer("Rotation imposée (rad)"),
             "VITROT": marquer("Vitesse angulaire imposée (rad/s)"),
             "ACCROT": marquer("Accélération angulaire imposée (rad/s²)")}
RESERVES = {"BEGIN", "END", "RUN", "INCLUDE", "NODE", "PART", "BRICK", "TETRA4",
            "TETRA10", "BRIC20", "ENDSUB", "SUBMODEL"}


def nombre(valeur):
    """Nombre fini, virgule française et notation scientifique admises."""
    s = str(valeur).strip().replace(",", ".")
    if not re.fullmatch(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", s):
        raise ValueError(tr("Nombre invalide « {v} ».").format(v=valeur))
    x = float(s)
    if not math.isfinite(x):
        raise ValueError(tr("Nombre invalide « {v} ».").format(v=valeur))
    return x


def reel(x):
    """Champ réel Starter de vingt colonnes."""
    x = nombre(x)
    for n in range(16, 11, -1):
        texte = format(x, f".{n}g")
        if len(texte) <= 20:
            return texte.rjust(20)
    raise ValueError(str(x))


def racine(nom):
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}", nom):
        raise ValueError(tr("Nom du calcul invalide. Utilisez 1 à 80 caractères ASCII, sans espace ni chemin."))
    return nom


def points_courbe(texte):
    """Tableau temps/valeur que l'on peut coller depuis un tableur."""
    points = []
    for i, ligne in enumerate(texte.splitlines(), 1):
        if not ligne.strip():
            continue
        champs = ligne.replace(";", " ").split()
        if len(champs) != 2:
            raise ValueError(tr("Ligne {i} de la courbe, deux colonnes attendues.").format(i=i))
        t, y = map(nombre, champs)
        if t < 0 or (points and t <= points[-1][0]):
            raise ValueError(tr("Ligne {i}, temps négatif ou non croissant.").format(i=i))
        points.append((t, y))
    if len(points) < 2:
        raise ValueError(tr("Deux points au moins sont nécessaires."))
    return points


def periode(charge, fin=None):
    """Temps absolus du Starter. Conserver les valeurs historiques par défaut."""
    debut = nombre(charge.get("debut", "0"))
    arret = nombre(charge.get("arret", "1e31"))
    if debut < 0 or float(reel(debut)) >= float(reel(arret)):
        raise ValueError(tr("Le début doit être positif ou nul et précéder l’arrêt."))
    if fin is not None and debut >= nombre(fin):
        raise ValueError(tr("Le mouvement doit commencer avant la fin du calcul."))
    return debut, arret


def pic_courbe(charge, fin):
    """Pic sur la portion tabulée active, avec interpolation aux bornes."""
    points = points_courbe(charge["courbe"])
    if charge["genre"] not in MOUVEMENTS:
        return max(points, key=lambda p: abs(p[1]))
    debut, arret = periode(charge, fin)
    arret = min(arret, nombre(fin))
    candidats = []
    for (a, u), (b, v) in zip(points, points[1:]):
        if b < debut or a > arret:
            continue
        for t in (max(a, debut), min(b, arret)):
            poids = (t - a) / (b - a)
            candidats.append((t, (1 - poids) * u + poids * v))
    if not candidats:
        raise ValueError(tr("Aucun point de la courbe dans la période active."))
    return max(candidats, key=lambda p: abs(p[1]))


def verifier_bloc(texte, destination):
    """Un bloc manuel autonome. Le modèle garde la main sur le maillage et /RUN."""
    lignes = texte.rstrip("\n").splitlines()
    if not lignes or not re.fullmatch(r"/[A-Za-z][A-Za-z0-9_+./-]*", lignes[0]):
        raise ValueError(tr("La première ligne doit être un mot-clé /RAD."))
    mot = lignes[0].upper().split("/")[1]
    if (mot in RESERVES or any(l.lstrip().upper().startswith(("/", "#INCLUDE", "#ENDDATA")) for l in lignes[1:])
            or any(not l.isascii() or "\t" in l or "\x00" in l for l in lignes)):
        raise ValueError(tr("Carte réservée ou contenu invalide. Une carte ASCII à la fois."))
    if destination not in ("Starter", "Engine"):
        raise ValueError(destination)
    if destination == "Engine" and (mot in {"PRINT", "TFILE", "ANIM"} or lignes[0].upper() == "/TH/TITLE"):
        raise ValueError(tr("Cette sortie est déjà pilotée par la fiche Engine."))
    return lignes[0].upper()


@dataclass
class Calcul:
    fin: str = "0.001"
    intervalles: int = 100
    historique: str = "1e-6"
    sorties: list = field(default_factory=lambda: ["VECT/DISP", "VECT/VEL", "ELEM/VONM", "ELEM/EPSP"])
    charges: list = field(default_factory=list)
    cartes: list = field(default_factory=list)
    provisoire: bool = False
    bilan_pieces: bool = False
    suivis: list = field(default_factory=list)
    nom: str = ""
    reglages_engine: dict = field(default_factory=dict)

    def projet(self, chemin):
        """Le dossier est imposé par l’étude. Seul le préfixe est personnalisable."""
        return chemin.with_name(racine(self.nom or chemin.stem) + chemin.suffix)

    @classmethod
    def lire(cls, donnees):
        obj = cls(**deepcopy(donnees))
        if (type(obj.intervalles) is not int or type(obj.provisoire) is not bool or type(obj.bilan_pieces) is not bool
                or not isinstance(obj.sorties, list) or not all(isinstance(s, str) for s in obj.sorties)
                or not isinstance(obj.nom, str) or not isinstance(obj.fin, str) or not isinstance(obj.historique, str)):
            raise ValueError(tr("Paramètres Engine illisibles."))
        for lignes, cles in ((obj.suivis, ("selection", "genre")), (obj.charges, ("nom", "genre", "axe", "selection", "courbe")),
                             (obj.cartes, ("destination", "texte"))):
            if not isinstance(lignes, list) or any(
                    not isinstance(l, dict) or type(l.get("actif", True)) is not bool
                    or any(not isinstance(l.get(k), str) for k in cles) for l in lignes):
                raise ValueError(tr("Chargements ou cartes illisibles."))
        if any(not isinstance(c[k], str) for c in obj.charges for k in ("debut", "arret") if k in c):
            raise ValueError(tr("Chargements ou cartes illisibles."))
        for suivi in obj.suivis:
            if "famille" in suivi and (not isinstance(suivi["famille"], str) or suivi["famille"] not in hist.FAMILLES):
                raise ValueError(tr("Chargements ou cartes illisibles."))
            if suivi.get("famille") == "SECTIO" and (not isinstance(suivi.get("cote"), str)
                    or not isinstance(suivi.get("repere_section"), list)
                    or len(suivi["repere_section"]) != 3
                    or not all(isinstance(n, str) for n in suivi["repere_section"])):
                raise ValueError(tr("Chargements ou cartes illisibles."))
        obj.options_engine()
        return obj

    def en_dict(self):
        donnees = asdict(self)
        # Les études sans réglage supplémentaire restent lisibles par les anciens lecteurs.
        if not self.reglages_engine:
            donnees.pop("reglages_engine")
        return donnees

    def options_engine(self):
        """Schéma additif du calcul, indépendant du numéro de format .shm."""
        options = self.reglages_engine
        if (not isinstance(options, dict) or options.keys() - REGLAGES_ENGINE.keys()
                or any(type(v) is not type(REGLAGES_ENGINE[k]) for k, v in options.items())):
            raise ValueError(tr("Paramètres Engine illisibles."))
        return dict(REGLAGES_ENGINE, **options)

    def plan_engine(self):
        """Intervalles en secondes, réglages explicites et contrôles sans Qt."""
        o = self.options_engine()
        fin = nombre(self.fin)
        if fin <= 0 or type(self.intervalles) is not int or not 1 <= self.intervalles <= 1000000:
            raise ValueError(tr("Durée positive et 1 à 1 000 000 intervalles attendus."))
        if set(self.sorties) - SORTIES.keys():
            raise ValueError(tr("Sortie d’animation inconnue."))
        if o["mode_dt"] not in MODES_DT:
            raise ValueError(tr("Mode de pas de temps inconnu."))
        for k in ("cycles_print", "lignes_print"):
            if not 1 <= o[k] <= 1000000:
                raise ValueError(tr("Fréquence du journal : 1 à 1 000 000 attendus."))
        if o["mode_dt"] != "solveur":
            facteur = nombre(o["facteur_dt"])
            if not 0 < facteur <= 1:
                raise ValueError(tr("Le facteur de pas de temps doit être dans ]0, 1]."))
            if o["mode_dt"] in ("masse", "ams"):
                mini = nombre(o["minimum_dt"])
                if not 0 < mini <= fin:
                    raise ValueError(tr("Le pas cible du mass scaling doit être positif et inférieur ou égal à la durée."))
            else:
                mini = 0.0
        else:
            facteur, mini = None, None
        for cle in ("limite_energie", "limite_masse"):
            if o[cle].strip() and not 0 < nombre(o[cle]) < 1e30:
                raise ValueError(tr("Les seuils d’arrêt doivent être des rapports strictement positifs, pas des pourcentages."))
        debut, arret, pas = 0.0, fin, fin / self.intervalles
        if self.sorties:
            debut = nombre(o["debut_anim"])
            arret = nombre(o["fin_anim"]) if o["fin_anim"].strip() else fin
            pas = nombre(o["pas_anim"]) if o["pas_anim"].strip() else (arret - debut) / self.intervalles
            if not 0 <= debut < arret <= fin or not 0 < pas <= arret - debut:
                raise ValueError(tr("Fenêtre ANIM invalide : début, arrêt et intervalle doivent respecter la durée."))
        return o, fin, facteur, mini, debut, arret, pas

    def engine(self, nom):
        """Une phase explicite ; le mass scaling reste un choix volontaire."""
        o, fin, facteur, mini, debut, arret, pas = self.plan_engine()
        cycles = -o["cycles_print"] if o["console"] else o["cycles_print"]
        lignes = ["#RADIOSS ENGINE", f"/PRINT/{cycles}/{o['lignes_print']}",
                  f"/RUN/{racine(self.nom or nom)}/1", f"{fin:.16g}"]
        if facteur is not None:
            mot = {"element": "/DT", "nodal": "/DT/NODA", "masse": "/DT/NODA/CST/0", "ams": "/DT/AMS/0"}[o["mode_dt"]]
            lignes += [mot, reel(facteur) + reel(mini)]
        if self.sorties:
            # Conserver le format historique lorsque la fenêtre n'est pas personnalisée.
            intervalle = f"{debut:.16g} {pas:.16g}"
            if o["fin_anim"].strip():
                intervalle += f" {arret:.16g}"
            lignes += ["/ANIM/DT", intervalle]
            lignes += ["/ANIM/" + cle for cle in SORTIES if cle in self.sorties]
        if self.historique.strip():
            pas = nombre(self.historique)
            if not 0 < pas <= fin:
                raise ValueError(tr("L’intervalle TH doit être positif et inférieur ou égal à la durée."))
            lignes += ["/TFILE/4", f"{pas:.16g}", "/TH/TITLE"]
        stop = any(o[k].strip() for k in ("limite_energie", "limite_masse"))
        if stop:
            seuils = [nombre(o[k]) if o[k].strip() else 1e30 for k in ("limite_energie", "limite_masse")]
            lignes += ["/STOP", "".join(reel(v) for v in (*seuils, 1e30)) +
                       f"{int(bool(self.historique.strip())):10}{int(bool(self.sorties)):10}{0:10}"]
        for carte in self.cartes:
            if carte.get("actif", True) and carte["destination"] == "Engine":
                mot = verifier_bloc(carte["texte"], "Engine")
                if facteur is not None and (mot == "/DT" or mot.startswith("/DT/")):
                    raise ValueError(tr("Un ancien bloc /DT est actif : désactivez-le avant de régler le pas de temps."))
                if stop and mot == "/STOP":
                    raise ValueError(tr("Un ancien bloc /STOP est actif : désactivez-le avant de régler les seuils d’arrêt."))
                lignes.append(carte["texte"].rstrip("\n"))
        return "\n".join(lignes) + "\n"

    def problemes(self, nom, cibles, surfaces=None, pivots=(), *, elements=None, contacts=None):
        erreurs = []
        try:
            self.engine(nom)
        except ValueError as exc:
            erreurs.append(str(exc))
        vus = set()
        for c in self.charges:
            if not c.get("actif", True):
                continue
            try:
                if c["selection"] not in cibles or not c["selection"]:
                    raise ValueError(tr("Sélection ou point de référence manquant."))
                if c["genre"] not in GRANDEURS or c["axe"] not in ("X", "Y", "Z"):
                    raise ValueError(tr("Type ou direction incorrecte."))
                if not c["nom"].strip() or len(c["nom"]) > 100 or not c["nom"].isprintable() or c["nom"].startswith(("/", "#")):
                    raise ValueError(tr("Titre de chargement invalide."))
                c["nom"].encode("latin-1")
                if c["genre"] in ROTATIONS and c["selection"] not in pivots:
                    raise ValueError(tr("Choisissez le point de référence d’un corps rigide /RBODY actif."))
                points_courbe(c["courbe"])
                rp.base(c.get("repere"))
                if c["genre"] == "PLOAD" and c.get("repere") is not None:
                    raise ValueError(tr("Une pression suit la normale de la surface."))
                if c["genre"] == DISTRIBUEE:
                    verifier_repartition(c.get("repartition", "noeuds"), c["selection"], surfaces)
                if c["genre"] == "PLOAD" and surfaces is not None and c["selection"] not in surfaces:
                    raise ValueError(tr("La pression exige une sélection de faces seules avec un seul côté par segment."))
                if c["genre"] not in MOUVEMENTS and ("debut" in c or "arret" in c):
                    raise ValueError(tr("Période réservée aux mouvements imposés."))
                if c["genre"] in MOUVEMENTS:
                    periode(c, self.fin)
                    cle = (c["selection"], c["genre"] in ROTATIONS, tuple(rp.direction(c).round(10)))
                    if cle in vus:
                        raise ValueError(tr("Mouvement déjà imposé sur cet axe."))
                    vus.add(cle)
            except ValueError as exc:
                erreurs.append(f"{c['nom']} · {exc}")
        suivis = [s for s in self.suivis if s.get("actif", True)]
        if (suivis or self.bilan_pieces) and not self.historique.strip():
            erreurs.append(tr("Renseignez l’intervalle TH pour les historiques."))
        for s in suivis:
            try:
                if s.get("famille", "NODE") == "NODE":
                    if s["genre"] not in HISTORIQUES or s["selection"] not in cibles:
                        raise ValueError(tr("Historique sans cible ou grandeur valide."))
                else:
                    hist.verifier_suivi(s, cibles, elements, contacts)
            except ValueError as exc:
                erreurs.append(f"{s['selection']} · {exc}")
        for i, carte in enumerate(self.cartes, 1):
            if carte.get("actif", True):
                try:
                    verifier_bloc(carte["texte"], carte["destination"])
                except ValueError as exc:
                    erreurs.append(f"{i} · {exc}")
        return erreurs

    def completer(self, texte, groupes, surfaces, noeuds, aires=None, reperes=None, *,
                  elements=None, contacts=None, maillage=None):
        """Résout les /GRNOD après les ajouts matériau, contact et conditions."""
        corps, sep, fin = texte.rpartition("\n/END")
        if not sep or fin.strip():
            raise ValueError(tr("Fin de Starter invalide."))
        lignes = []
        # Ne pas recopier tous les nœuds et éléments à chaque recherche d’identifiant.
        entetes = "\n".join(re.findall(r"^/.*", texte, re.MULTILINE))
        pris = {f: ed.ids_utilises(entetes, f) for f in (*CHARGES, "FUNCT", "TH", "GRNOD", "GRBRIC", "SECT")}
        for carte in self.cartes:
            if not carte.get("actif", True) or carte["destination"] != "Starter":
                continue
            bloc = carte["texte"].rstrip("\n")
            mot = verifier_bloc(bloc, "Starter")
            famille = mot.split("/")[1]
            if famille not in pris:
                pris[famille] = ed.ids_utilises(entetes, famille)
            ids = ed.ids_utilises(bloc, famille)
            if ids & pris[famille]:
                raise ValueError(tr("Identifiant déjà utilisé dans {mot}.").format(mot=mot))
            pris[famille].update(ids)
            lignes.append(bloc)
        compteurs = {f: max(ids, default=0) for f, ids in pris.items()}

        def suivant(famille):
            compteurs[famille] += 1
            if compteurs[famille] > 9999999999:
                raise ValueError(tr("Identifiant trop grand pour dix colonnes."))
            return compteurs[famille]

        if reperes is None:
            reperes = rp.Reperes(self.cartes, entetes)
        repartitions = {}
        for c in self.charges:
            if not c.get("actif", True):
                continue
            genre, cible = c["genre"], c["selection"]
            g = groupes[cible]
            if g > 9999999999:
                raise ValueError(tr("Identifiant trop grand pour dix colonnes."))
            f = suivant("FUNCT")
            lignes += [f"/FUNCT/{f}", c["nom"]]
            lignes.extend(reel(t) + reel(y) for t, y in points_courbe(c["courbe"]))
            axe = c["axe"] * (2 if genre in ROTATIONS else 1)
            genre = ROTATIONS.get(genre, genre)
            direction = f"{f:10}{axe:>10}{reperes.identifiant(c):10}{0:10}"
            if genre == DISTRIBUEE:
                # FD1 : conserver la courbe totale et appliquer le poids dans Fscale_y.
                mode = c.get("repartition", "noeuds")
                verifier_repartition(mode, cible, surfaces)
                cle = cible, mode
                if cle not in repartitions:
                    if mode == "aire" and (not aires or not aires.get(cible)):
                        raise ValueError(tr("Aires de la sélection « {nom} » indisponibles.").format(nom=cible))
                    parts = coefficients(noeuds[cible], aires[cible] if mode == "aire" else None)
                    repartitions[cle] = []
                    for poids, ids in parts:
                        groupe = g
                        if len(parts) > 1:
                            groupe = suivant("GRNOD")
                            lignes += [f"/GRNOD/NODE/{groupe}", f"Force_{groupe}"]
                            lignes.extend("".join(f"{n:10}" for n in ids[i:i+10]) for i in range(0, len(ids), 10))
                        repartitions[cle].append((groupe, poids))
                for groupe, poids in repartitions[cle]:
                    lignes += [f"/CLOAD/{suivant('CLOAD')}", c["nom"],
                               direction + f"{groupe:10}{1:10}" + reel(1) + reel(poids)]
                continue
            lignes += [f"/{genre}/{suivant(genre)}", c["nom"]]
            entete = direction + f"{g:10}"
            if genre == "PLOAD":
                sid = surfaces[c["selection"]]
                lignes += [f"{sid:10}{f:10}{0:10}{'':10}{0:10}{1:10}" + reel(1) + reel(1)]
            elif genre == "GRAV":
                lignes += [entete + " " * 10 + reel(1) + reel(1)]
            elif genre == "CLOAD":
                lignes += [entete + f"{1:10}" + reel(1) + reel(1)]
            elif genre in MOUVEMENTS:
                debut, arret = periode(c, self.fin)
                lignes += [entete + f"{0:10}{0:10}", reel(1) + reel(1) + reel(debut) + reel(arret)]
            else:
                raise ValueError(tr("Type ou direction incorrecte."))
        if self.options_engine()["mode_dt"] == "ams":
            if re.search(r"^/AMS(?:/|$)", entetes, re.M | re.I) or any(
                    l.splitlines()[0].upper() == "/AMS" for l in lignes if l):
                raise ValueError(tr("Un ancien bloc /AMS est actif : désactivez-le avant d’activer AMS."))
            lignes += ["/AMS", f"{0:10}"]
        if self.bilan_pieces:
            compteurs["TH"] += 1
            lignes += [f"/TH/PART/{compteurs['TH']}", "Bilan par piece", "DEF", f"{0:10}"]
        for suivi in self.suivis:
            if not suivi.get("actif", True):
                continue
            if suivi.get("famille", "NODE") != "NODE":
                lignes.extend(hist.blocs(suivi, suivant, groupes, noeuds, elements or {}, contacts or {}, maillage))
                continue
            compteurs["TH"] += 1
            cle, cible = suivi["genre"], suivi["selection"]
            if cle in ("DR", "VR", "AR") and "IOFLAG" not in pris:
                pris["IOFLAG"] = set()
                lignes += ["/IOFLAG", "#     Ipri                         Ioutp Outyy_FMT   Irootyy     Idrot",
                           f"{0:10}{'':20}{0:10}{0:10}{0:10}{1:10}"]
            variables = {"REAC": ("REACX", "REACY", "REACZ"), "MOM": ("REACXX", "REACYY", "REACZZ"), "DR": ("DRX", "DRY", "DRZ")}
            lignes += [f"/TH/NODE/{compteurs['TH']}", f"{cle} - {cible}"[:100],
                       "".join(f"{v:<10}" for v in variables.get(cle, (cle,)))]
            # /TH/NODE attend un identifiant de nœud par ligne, pas un GRNOD.
            lignes.extend(f"{n:10}{0:10}" for n in sorted(set(noeuds[cible])))
        return "\n".join([corps, *reperes.lignes, *lignes, "/END", ""])
