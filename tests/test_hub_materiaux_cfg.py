# -*- coding: utf-8 -*-
"""SimulHub — test_hub_materiaux_cfg.py — VERSION : 1.4 (2027-01-02 : lot 2a LAW4/LAW5/LAW6 + EOS compagnons) ; 1.3 (2027-01-01 : LAW97 explosif) ; 1.2 (2026-12-25 : plasticité et éléments à un point) ; 1.1 (2026-12-24 : LPRONY avec LAW70) ; 1.0 (2026-12-22, M5)

CONTEXTE POUR REPRISE DU CODE
Matériaux, viscosités et rupture relus comme le ferait le Starter.

TC1 Les .cfg d'OpenRADIOSS ne sont jamais copiés ici (licence). Le test sur le
    catalogue réel demande la variable SIMULHUB_CFG_RADIOSS (dossier
    hm_cfg_files/config/CFG d'une installation) ; sans elle il est ignoré.
TC2 `Lecteur` est un second lecteur des blocs FORMAT, écrit sans rad_cartes ni
    rad_insertion : il suit les conditions du .cfg avec les valeurs lues dans la
    carte. Une ligne en trop, manquante ou décalée se voit donc.
TC3 Les conversions attendues sont recalculées ici, depuis le SI.
"""
import copy
import itertools
import os
import re
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from mailleur import hub_export_rad as he
from mailleur import hub_proprietes as hp
from radcoeur import rad_cartes as rc
from radcoeur import rad_materiaux as rm
from radcoeur import rad_unites as ru

SCHEMA = rm.charger_schema()
BRUT = tomllib.loads(rm.chemin_schema_par_defaut().read_text(encoding="utf-8"))
SYSTEMES = [("Mg", "mm", "s"), ("kg", "m", "s"), ("g", "mm", "ms")]
SI = {"Mg": 1e3, "kg": 1.0, "g": 1e-3, "m": 1.0, "mm": 1e-3, "s": 1.0, "ms": 1e-3}
PARTICULIERES = {
    "coefficient_poisson": .3, "jc_n": .4, "l36_c_hard": .2, "l36_eps_t": .3, "l36_eps_m": .6,
    "og_mu1": 1.5, "og_alpha1": 2.5, "og_mu2": -.4, "og_alpha2": -3.5, "og_mu3": .2, "og_alpha3": 7.5,
    "jct_limite_elastique": 250, "jct_resistance": 410, "bq_m_flag": 0, "l88_traction": -1,
}
LOIS = [m.nom for m in SCHEMA.modeles.values() if m.genre == "loi"]


def materiau_complet():
    """Tous les champs du schéma remplis, chacun avec une valeur différente."""
    m = rm.Materiau(nom="Essai complet")
    for rang, p in enumerate(SCHEMA.parametres.values(), start=1):
        valeur = PARTICULIERES.get(p.nom)
        if valeur is None:
            valeur = p.valeurs_admises[-1] if p.valeurs_admises else 1 if p.type == "entier" else .5 + rang / 100
        m.valeurs[p.nom] = rm.Valeur(valeur, p.unite)
    for c in SCHEMA.courbes.values():
        m.courbes[c.nom] = rm.Courbe([(.0, 1.), (.5, 2.)], c.unite_x, c.unite_y)
    for f in SCHEMA.faisceaux.values():
        m.faisceaux[f.nom] = [rm.CourbeIndexee(points=[(.0, i + 1.), (.5, i + 2.)], unite_x=f.unite_x, unite_y=f.unite_y,
                                               indice=rm.Valeur(10. * i, f.unite_indice)) for i in range(6)]
    for s in SCHEMA.series.values():
        termes = []
        for n in range(6):
            terme = {}
            for k, c in enumerate(s.colonnes):
                # Les colonnes identifiants (ex. MatID LAW51) attendent un entier.
                valeur = float(n + 1 + k) if c.type == "entier" \
                    else .01 * (n + 1) + .001 * k + .001
                terme[c.nom] = rm.Valeur(valeur, c.unite)
            termes.append(terme)
        m.series[s.nom] = termes
    return m


def materiau_minimal(*noms):
    """Seulement les éléments obligatoires des modèles cités (+ EOS compagnon)."""
    complet, m = materiau_complet(), rm.Materiau(nom="Essai minimal")
    requis: set[str] = set()
    for n in noms:
        if not n:
            continue
        modele = SCHEMA.modeles[n]
        requis.update(modele.obligatoires)
        # lot 2a : l'EOS compagnon de même ID fait partie du bloc minimal valide.
        if modele.genre == "loi" and modele.eos and modele.eos in SCHEMA.modeles:
            requis.update(SCHEMA.modeles[modele.eos].obligatoires)
    for element in requis:
        for table in ("valeurs", "courbes", "faisceaux", "series"):
            if element in getattr(complet, table):
                getattr(m, table)[element] = getattr(complet, table)[element]
    return m


def combinaisons():
    """Chaque loi avec chacune de ses viscosités et ruptures admises."""
    for loi in LOIS:
        choix = {g: [""] + [m.nom for m in SCHEMA.modeles.values()
                            if m.genre == g and loi in m.lois_compatibles] for g in ("viscosite", "rupture")}
        yield from ((loi, v, r) for v, r in itertools.product(choix["viscosite"], choix["rupture"]))


# --- second lecteur (TC2) -----------------------------------------------------

class Lecteur:
    """Lit les lignes d'une carte en suivant son bloc FORMAT."""

    def __init__(self, racine, chaine, lignes):
        self.racine, self.chaine, self.lignes = racine, chaine, list(lignes)
        self.rang, self.valeurs, self.listes = 0, {}, {}

    def corps(self, relatif):
        for version in reversed(self.chaine):
            fichier = self.racine / version / relatif
            if fichier.is_file():
                break
        texte = re.sub(r"/\*.*?\*/", "", fichier.read_text("latin-1"), flags=re.S)
        # Un « // » entre guillemets n'existe pas dans ces blocs.
        texte = re.sub(r"//[^\n]*", "", texte)
        blocs = {m[1]: m.end() for m in re.finditer(r"FORMAT\s*\(\s*(\w+)\s*\)\s*\{", texte)}
        version = next(v for v in reversed(self.chaine) if v in blocs)
        return texte[blocs[version]:self.fin(texte, blocs[version], "{", "}")]

    @staticmethod
    def fin(texte, debut, ouvre, ferme):
        niveau, chaine = 1, False
        for i in range(debut, len(texte)):
            c = texte[i]
            if c == '"':
                chaine = not chaine
            elif not chaine and c in (ouvre, ferme):
                niveau += 1 if c == ouvre else -1
                if not niveau:
                    return i
        raise AssertionError("bloc non fermé")

    def ligne(self):
        # Lot 2b : les cartes BLANK du .cfg sont des lignes complètement vides
        # que le Starter saute. Les lignes d'espaces (carte de champs tous
        # blancs) restent des cartes et sont conservées.
        while self.rang < len(self.lignes) and self.lignes[self.rang] == "":
            self.rang += 1
        if self.rang >= len(self.lignes):
            return None
        ligne = self.lignes[self.rang]
        self.rang += 1
        return ligne

    def vrai(self, condition):
        def valeur(m):
            nom = m[0]
            if nom in ("TRUE", "FALSE"):
                return str(int(nom == "TRUE"))
            brut = self.valeurs.get(nom, "")
            return brut if brut.replace("-", "", 1).isdigit() else "0"
        expression = condition.replace("&&", " and ").replace("||", " or ")
        morceaux = re.split(r'("[^"]*"|\band\b|\bor\b)', expression)
        if '"' in condition:                      # seul cas : DUMMY != ""
            return bool(self.valeurs.get("DUMMY"))
        return bool(eval("".join(x if x in ("and", "or") else re.sub(r"[A-Za-z_]\w*", valeur, x)
                                 for x in morceaux)))

    @staticmethod
    def decouper(format_, ligne):
        position, rendus = 0, []
        for blancs, largeur in re.findall(r"( +)|%-?(\d+)(?:lg|d|s)", format_):
            pas = len(blancs) or int(largeur)
            if largeur:
                rendus.append(ligne[position:position + pas].strip())
            else:
                assert not ligne[position:position + pas].strip(), "valeur dans une zone réservée"
            position += pas
        assert not ligne[position:].strip(), f"texte au-delà de la carte : {ligne!r}"
        return rendus

    def carte(self, arguments, liste=False):
        format_, noms = re.match(r'\s*"([^"]*)"\s*,(.*)', arguments, re.S).groups()
        ligne = self.ligne()
        assert ligne is not None, f"ligne manquante : {noms}"
        for nom, valeur in zip([n.strip() for n in noms.split(",")], self.decouper(format_, ligne), strict=True):
            if nom == "_BLANK_":
                assert not valeur
            elif liste:
                self.listes.setdefault(nom, []).append(valeur)
            else:
                self.valeurs[nom] = valeur

    def lire(self, corps, liste=False):
        position, precedent = 0, True
        while m := re.compile(r"\s*;?\s*(else\s+if|if|else|[A-Z_]+)\s*(\(|\{)?").match(corps, position):
            mot, position = re.sub(r"\s+", " ", m[1]), m.end()
            arguments = ""
            if m[2] == "(":
                fin = self.fin(corps, position, "(", ")")
                arguments, position = corps[position:fin], fin + 1
            if mot in ("if", "else if", "else", "CARD_LIST", "FREE_CARD_LIST"):
                if m[2] != "{":
                    position = corps.index("{", position) + 1
                fin = self.fin(corps, position, "{", "}")
                bloc, position = corps[position:fin], fin + 1
                if mot == "CARD_LIST":
                    for _ in range(int(self.valeurs[arguments.strip()])):
                        self.lire(bloc, True)
                    continue
                if mot == "FREE_CARD_LIST":
                    # Lot 2b (LAW51 Iform 12) : des cartes répétées sans
                    # compteur (lignes MatID/ALPHA). Le bloc est relu autant
                    # de fois qu'il reste de lignes deck ; les branches
                    # conditionnelles suivantes du .cfg sont fausses.
                    while self.rang < len(self.lignes):
                        self.lire(bloc, True)
                    continue
                pris = (mot == "if" or not precedent) and (mot == "else" or self.vrai(arguments))
                precedent = pris if mot == "if" else precedent or pris
                if pris:
                    self.lire(bloc, liste)
            elif mot == "CARD":
                self.carte(arguments, liste)
            elif mot == "CARD_PREREAD":
                # Lot 2b : accepte les prélectures en %s (DUMMY de densité,
                # décalage d'espaces) comme en %d (MAT_Iflag de LAW51).
                modele = re.search(r'"( *)%(\d+)([sd])"', arguments)
                decalage, largeur = len(modele.group(1)), int(modele.group(2))
                nom = arguments.split(",")[-1].strip()
                i = self.rang
                while i < len(self.lignes) and self.lignes[i] == "":
                    i += 1
                brute = self.lignes[i][decalage:decalage + largeur] if i < len(self.lignes) else ""
                self.valeurs[nom] = brute.strip()
            elif mot == "ASSIGN":
                nom, valeur, *_ = [x.strip() for x in arguments.split(",")]
                self.valeurs[nom] = valeur
            elif mot == "CELL_LIST":
                compteur, format_, nom, *reste = [x.strip() for x in arguments.split(",")]
                largeur = int(re.search(r"\d+", format_)[0])
                par_ligne = (int(reste[0]) if reste else 100) // largeur
                lus = []
                for debut in range(0, int(self.valeurs[compteur]), par_ligne):
                    n = min(par_ligne, int(self.valeurs[compteur]) - debut)
                    lus += self.decouper(format_.strip('"') * n, self.ligne() or "")
                self.listes[nom] = lus
            elif mot == "SUBOBJECTS" and "MATL2_PLAS_JOHNS" in arguments:
                self.lire(self.corps("MAT/matl2_plas_johns.cfg"))
        assert not corps[position:].strip(" ;\n\t\r"), corps[position:position + 80]


def bloc(texte, entete):
    lignes = texte.split("\n")
    debut = lignes.index(entete) + 1
    fin = next((i for i in range(debut, len(lignes)) if lignes[i].startswith("/")), len(lignes))
    return [l for l in lignes[debut:fin] if not l.startswith("#")]


def facteur(unite, systeme):
    """TC3. Une unité de la bibliothèque, exprimée dans le système du fichier."""
    u = BRUT["unites"][unite]
    exposants = BRUT["dimensions"][u["dimension"]]
    resultat = u["facteur"]
    for code, exposant in zip(systeme, exposants):
        resultat /= SI[code] ** exposant
    return resultat


def attendu(source, materiau, systeme, ids, rang=None, repetee=""):
    """Texte ou nombre attendu pour une source du schéma, None si le champ doit être blanc."""
    if source == "@nom":
        return materiau.nom
    if source.startswith("="):
        return float(source[1:])
    if source.startswith("@nombre:"):
        # Un compteur nul est écrit blanc : le Starter lit 0.
        return len(materiau.faisceaux.get(source[8:], ()) or materiau.series.get(source[8:], ())) or None
    if source.startswith("@courbe:"):
        return ids.get(source[8:])
    if source == "@courbe":
        return ids[f"{repetee}[{rang + 1}]"]
    if source == "@indice":
        v = materiau.faisceaux[repetee][rang].indice
        return v.valeur * facteur(v.unite, systeme)
    if source.startswith(("@colonne:", "@inverse:")):
        genre, colonne = source.split(":")
        v = materiau.series[repetee][rang].get(colonne)
        if v is None:
            return None
        nombre = v.valeur * facteur(v.unite, systeme)
        return 1 / nombre if genre == "@inverse" else nombre
    multiple, _, nom = source.rpartition("*")
    v = materiau.valeurs.get(nom)
    return None if v is None else float(multiple or 1) * v.valeur * facteur(v.unite, systeme)


def comparer(lu, voulu, quoi):
    if voulu is None:
        assert lu == "", quoi
    elif isinstance(voulu, str):
        assert lu == voulu, quoi
    else:
        assert lu and float(lu) == pytest.approx(voulu, rel=1e-9), quoi


def verifier(racine, chaine, catalogue, texte, nom, materiau, systeme, ids):
    """Relit la carte du modèle `nom` et compare chaque champ. Rend le nombre comparé."""
    desc = BRUT["modeles"][nom]
    carte = catalogue.par_famille_et_alias(desc["famille"], desc["alias"]) or catalogue.cartes[desc["alias"]]
    lecteur = Lecteur(racine, chaine, bloc(texte, desc["entete"].format(id=5)))
    # Le Starter lit le mot-clé et le titre à part ; LAW2 en déduit sa variante.
    corps = re.sub(r"^.*?(?=CARD_PREREAD|CARD\(\"%20lg\",MAT_RHO|SUBOBJECTS\(SUBGRP_PLAS_JOHNS)", "",
                   lecteur.corps(carte.chemin_relatif), count=1, flags=re.S) if desc["genre"] == "loi" \
        else re.sub(r"HEADER\([^\n]*", "", lecteur.corps(carte.chemin_relatif))
    if desc["genre"] == "loi":
        assert lecteur.ligne().strip() == materiau.nom
        if desc["alias"] == "PLAS_JOHNS":
            corps = "SUBOBJECTS(SUBGRP,/SUBOBJECT/MATL2_PLAS_JOHNS);"
    lecteur.lire(corps)
    assert lecteur.rang == len(lecteur.lignes), f"{nom} : {len(lecteur.lignes) - lecteur.rang} ligne(s) en trop"
    compares, attendus = 0, set()
    for ligne in desc["lignes"]:
        repetee = ligne.get("repetee", "")
        for champ, source in ligne.get("valeurs", {}).items():
            attendus.add(champ)
            if champ == "TITLE":
                continue
            if repetee:
                nombre = len(materiau.faisceaux.get(repetee, ()) or materiau.series.get(repetee, ()))
                lus = lecteur.listes.get(champ, [])
                assert len(lus) == nombre, (nom, champ)
                for rang in range(nombre):
                    comparer(lus[rang], attendu(source, materiau, systeme, ids, rang, repetee), (nom, champ, rang))
            else:
                voulu = attendu(source, materiau, systeme, ids)
                comparer(lecteur.valeurs.get(champ, ""), voulu, (nom, champ))
            compares += 1
    for liste in desc.get("listes", ()):
        champ, serie = liste["champ"], liste.get("serie", "")
        attendus.add(champ)
        source = f"@colonne:{liste['colonne']}" if serie else {"identifiants": "@courbe", "indices": "@indice",
                                                               "vide": ""}[liste["contenu"]]
        repetee = serie or liste["faisceau"]
        nombre = len(materiau.faisceaux.get(repetee, ()) or materiau.series.get(repetee, ()))
        lus = lecteur.listes.get(champ, [])
        assert len(lus) == nombre, (nom, champ)
        for rang in range(nombre):
            comparer(lus[rang], attendu(source, materiau, systeme, ids, rang, repetee) if source else None,
                     (nom, champ, rang))
        compares += 1
    # Rien d'écrit dans un champ que le schéma ne remplit pas.
    # Lot 2a : Line_count est une variable interne du .cfg LAW6 (appel de
    # fonction _GET_NB_FREE_CARDS), pas un champ de la carte.
    techniques = {"DUMMY", "MAT_REFRHO_Option", "IO_FLAG", "Line_count"}
    assert not {c for c, v in lecteur.valeurs.items() if v and c not in attendus | techniques}, nom
    assert not {c for c, v in lecteur.listes.items() if any(v) and c not in attendus}, nom
    return compares


@pytest.fixture(scope="module")
def reel():
    dossier = os.environ.get("SIMULHUB_CFG_RADIOSS", "")
    if not dossier or not Path(dossier).is_dir():
        pytest.skip("SIMULHUB_CFG_RADIOSS non donné")
    from radcoeur.rad_config import charger
    chaine = charger().chaine_versions
    return Path(dossier), rc.charger_catalogue(Path(dossier), "radioss2026", chaine)


@pytest.mark.parametrize("annee", [2025, 2026])
@pytest.mark.parametrize("systeme", SYSTEMES, ids="-".join)
def test_toutes_les_combinaisons_relues(reel, annee, systeme):
    """Chaque loi × viscosité × rupture, vide et complète, relue champ par champ."""
    racine, dernier = reel
    catalogue = dernier.pour_version(annee)
    assert catalogue.version == f"radioss{annee}"
    unites, total = ru.systeme(*systeme), 0
    options = frozenset(f"{m.nom}.{o.nom}" for m in SCHEMA.modeles.values() for o in m.options)
    complet = materiau_complet()
    if annee == 2025:
        for absent in ("l88_type_vitesse", "bq_ireg"):
            del complet.valeurs[absent]
    for loi, visc, rupture in combinaisons():
        for m, actives in ((complet, options), (materiau_minimal(loi, visc, rupture), frozenset())):
            ins = rm.composer_insertion(SCHEMA, catalogue, m, loi, unites, 5, nom_viscosite=visc,
                                        nom_rupture=rupture, options_actives=actives, id_premiere_courbe=900)
            for nom in filter(None, (loi, visc, rupture)):
                total += verifier(racine, catalogue.chaine, catalogue, ins.texte, nom, m, systeme, ins.ids_courbes)
    assert total > 500


@pytest.mark.parametrize("loi, rupture, champ", [("mousse_law88", "", "l88_type_vitesse"), ("law36", "biquad", "bq_ireg")])
def test_champ_de_2026_refuse_en_2025(reel, loi, rupture, champ):
    m = materiau_minimal(loi, rupture)
    m.valeurs.update({n: materiau_complet().valeurs[n] for n in (champ, "bq_taille_ref")})
    m.courbes["bq_echelle"] = materiau_complet().courbes["bq_echelle"]
    options = dict(nom_rupture=rupture, options_actives=frozenset({"biquad.echelle"} if rupture else ()))
    args = (m, loi, ru.systeme("Mg", "mm", "s"), 5)
    assert rm.composer_insertion(SCHEMA, reel[1], *args, **options)
    with pytest.raises(rm.ErreurMateriaux, match="radioss2025"):
        rm.composer_insertion(SCHEMA, reel[1].pour_version(2025), *args, **options)


def test_dimensions_du_schema_dans_les_cfg(reel):
    """La dimension déclarée par le .cfg est celle de l'unité du schéma."""
    racine, catalogue = reel
    noms = {"pressure": "pression", "density": "masse_volumique", "l": "longueur", "f": "frequence",
            "strain_rate": "vitesse_deformation", "velocity": "vitesse", "t": "temps",
            "dynamicviscosity": "viscosite_dynamique", "DIMENSIONLESS": "sans_dimension"}
    controles = 0
    for nom, desc in BRUT["modeles"].items():
        carte = catalogue.par_famille_et_alias(desc["famille"], desc["alias"])
        fichiers = [carte.chemin_relatif] + ["MAT/matl2_plas_johns.cfg"] * (desc["alias"] == "PLAS_JOHNS")
        texte = "".join(rc.resoudre_fichier(racine, f, list(catalogue.chaine))[0].read_text("latin-1") for f in fichiers)
        for champ, source in ((c, s) for l in desc["lignes"] for c, s in l.get("valeurs", {}).items()):
            parametre = source.rpartition("*")[2]
            if parametre not in BRUT["parametres"]:
                continue
            lues = {d for corps in re.findall(rf"\b{champ}\b\s*(?:,[^)]*)?\)\s*\{{([^}}]*)\}}", texte)
                    for d in re.findall(r'DIMENSION\s*=\s*"([^"]*)"', corps)} & set(noms)
            unite = BRUT["unites"][BRUT["parametres"][parametre]["unite"]]
            # MAT_HARD sert à deux lignes de sens différents (exposant n, part d'écrouissage).
            if not lues or champ == "MAT_HARD":
                continue
            exposants = {tuple(BRUT["dimensions"][noms[d]]) for d in lues}
            assert tuple(BRUT["dimensions"][unite["dimension"]]) in exposants, (nom, champ, lues)
            controles += 1
    assert controles > 60


# --- sans catalogue réel ------------------------------------------------------

def refuse(loi, **valeurs):
    """Motifs de M13 pour un matériau minimal modifié."""
    m = materiau_minimal(loi)
    for nom, valeur in valeurs.items():
        m.valeurs.pop(nom, None)
        if valeur is not None:
            m.valeurs[nom] = rm.Valeur(valeur, SCHEMA.parametres[nom].unite)
    return rm.controler_modele(SCHEMA, m, SCHEMA.modeles[loi])


@pytest.mark.parametrize("loi", LOIS)
def test_valeurs_courantes_acceptees(loi):
    assert refuse(loi) == []


@pytest.mark.parametrize("loi, valeurs, extrait", [
    ("elastique", dict(module_young=0), "module d'Young"),
    ("johnson_cook", dict(jc_a=0), "limite d'élasticité"),
    ("johnson_cook", dict(jc_n=1.01), "exposant"),
    ("johnson_cook", dict(jc_c=.02), "vitesse de déformation de référence"),
    ("johnson_cook", dict(jc_c=.02, jc_vitesse_reference=0), "vitesse de déformation de référence"),
    ("johnson_cook_traction", dict(jct_resistance=100), "dépasse"),
    ("law36", dict(coefficient_poisson=.5), "Poisson"),
    ("law36", dict(l36_eps_t=.6, l36_eps_m=.6), "adoucissement"),
    ("law36", dict(l36_c_hard=1.1), "C_hard"),
    ("cowper_symonds", dict(coefficient_poisson=-.1), "Poisson"),
    ("mooney_rivlin", dict(mr_c10=.3, mr_c01=-.3), "C10 \\+ C01"),
    ("ogden", dict(og_mu1=-1, og_alpha1=2), "mu_i.alpha_i"),
    ("mousse_law33_visqueuse", dict(l33_eta_cisaillement=0), "cisaillement"),
    ("mousse_law88", dict(l88_nu=0), "0,495"),
    ("law97", dict(masse_volumique=0), "masse volumique"),
    ("law97", dict(masse_volumique=-1), "masse volumique"),
    ("law4_hyd_jcook", dict(masse_volumique=0), "masse volumique"),
    ("law5_jwl", dict(masse_volumique=0), "masse volumique"),
    ("law6_hyd_visc", dict(masse_volumique=-2), "masse volumique"),
])
def test_refus_du_starter_dits_avant(loi, valeurs, extrait):
    motifs = refuse(loi, **valeurs)
    assert len(motifs) == 1 and re.search(extrait, motifs[0])


def test_bornes_admises():
    """Cas limites : la borne elle-même, et un champ vide."""
    assert not refuse("johnson_cook", jc_n=1, jc_c=0)
    assert not refuse("law36", coefficient_poisson=0, l36_c_hard=1, l36_eps_t=.6)
    assert not refuse("ogden", og_mu1=-1, og_alpha1=-2)
    assert not refuse("johnson_cook_traction", jct_limite_elastique=300, jct_resistance=300)
    assert not refuse("mousse_law88")
    assert not refuse("law97", masse_volumique=1e-9)                # strictement positive suffit
    assert not refuse("elastique", module_young=float("-inf"))        # refus de controler_valeur


def test_controle_dans_l_unite_du_schema():
    m = materiau_minimal("johnson_cook_traction")
    m.valeurs.update(jct_limite_elastique=rm.Valeur(.35, "GPa"), jct_resistance=rm.Valeur(400, "MPa"))
    assert not rm.controler_modele(SCHEMA, m, SCHEMA.modeles["johnson_cook_traction"])


def test_termes_de_maxwell():
    m, loi = materiau_minimal("law62"), SCHEMA.modeles["law62"]
    def termes(*gammas):
        m.series["l62_prony"] = [dict(gamma=rm.Valeur(g, "-"), tau=rm.Valeur(1, "s")) for g in gammas]
        return rm.controler_modele(SCHEMA, m, loi)
    assert termes(.4, .5) == [] and termes() == []
    assert "somme" in termes(.5, .5)[0]
    assert "terme 2" in termes(.1, -.1)[0]


def test_law33_visqueuse_demande_ses_viscosites():
    m = materiau_minimal("mousse_law33_visqueuse")
    del m.valeurs["l33_eta_compression"]
    assert rm.manquants(SCHEMA, m, SCHEMA.modeles["mousse_law33_visqueuse"]) == ["Viscosité en compression"]


@pytest.mark.parametrize("controle, extrait", [
    (dict(element="jc_a", min=0), "motif"),
    (dict(motif="x", element="absent", min=0), "absent"),
    (dict(motif="x", element="jc_a"), "bornes"),
    (dict(motif="x", element="jc_a", min=0, exclues=["max"]), "exclues"),
    (dict(motif="x", element="jc_a", min=0, somme=["jc_b"]), "OU"),
    (dict(motif="x", element="l62_prony.zeta", min=0), "zeta"),
    (dict(motif="x", element="jc_a", minimum=0), "minimum"),
])
def test_controle_mal_ecrit_refuse(controle, extrait):
    brut = copy.deepcopy(BRUT)
    brut["modeles"]["johnson_cook"]["controles"] = [controle]
    with pytest.raises(rm.ErreurMateriaux, match=extrait):
        rm.valider_schema(brut)


# --- version de /BEGIN --------------------------------------------------------

@pytest.mark.parametrize("texte, annee", [
    ("/BEGIN\nEssai\n      2025         0\n", 2025), ("#\n/BEGIN\n# nom\nEssai\n# v\n       140         0\n", 140),
    ("/BEGIN\nEssai\n/NODE\n", None), ("/NODE\n", None), ("/BEGIN\nEssai\n          \n", None),
])
def test_version_begin(texte, annee):
    assert ru.version_begin(texte) == annee


def mini_cfg(racine):
    """Deux versions d'une même carte : un champ de plus en radioss2026."""
    for version, format_ in (("radioss2025", 'CARD("%20lg",A);'), ("radioss2026", 'CARD("%20lg%10d",A,B);')):
        (racine / version / "MAT").mkdir(parents=True)
        (racine / version / "data_hierarchy.cfg").write_text(
            'HIERARCHY { KEYWORD = X; TITLE = "x"; FILE = "MAT/x.cfg"; USER_NAMES = (X); }', "utf-8")
        (racine / version / "MAT" / "x.cfg").write_text(f"FORMAT({version}) {{\n{format_}\n}}\n", "utf-8")
    return rc.charger_catalogue(racine, "radioss2026", ["radioss2025", "radioss2026"])


def test_catalogue_a_la_version_du_fichier(tmp_path):
    cat = mini_cfg(tmp_path)
    champs = lambda c: [x.nom for x in c.par_alias("X").gabarits[0].champs]
    ancien = cat.pour_version(2025)
    assert champs(cat) == ["A", "B"] and champs(ancien) == ["A"] and cat.annee == 2026
    assert cat.pour_version(2025) is ancien
    assert cat.pour_version(2026) is cat and cat.pour_version(None) is cat and cat.pour_version(2612) is cat


# --- viscosité LPRONY et formulation --------------------------------------------

@pytest.mark.parametrize("loi, ismstr, noeuds, signalee", [
    ("law70", -1, 8, True), ("law70", 10, 8, True), ("law69", -1, 8, False), ("law69", 4, 8, True), ("law69", -1, 20, True),
])
def test_lprony_sans_effet_signalee(loi, ismstr, noeuds, signalee):
    ressources = SimpleNamespace(schema=SCHEMA, materiaux=[])
    ligne = dict(nom="Mousse", actif=True, materiau="M", loi=loi, viscosite="visc_lprony_instantane", pieces=[1, 9])
    d = SimpleNamespace(materiaux=[ligne], proprietes=[hp.propriete("P", [1], {"Ismstr": ismstr})])
    messages = he.remarques_viscosite(d, {1: {noeuds}, 2: {8}}, ressources)
    assert len(messages) == signalee
    # Essai de Louis (24/12) : le Starter refuse Ismstr 10 avec LAW70, ne pas le conseiller.
    assert all(("Ismstr 10" in m) != (loi == "law70") for m in messages)
    # Loi laissée automatique : celle de la bibliothèque.
    bib = materiau_minimal(loi)
    bib.nom, bib.type = "M", SCHEMA.modeles[loi].types[0]
    ressources.materiaux, ligne["loi"] = [bib], ""
    assert he.remarques_viscosite(d, {1: {noeuds}, 2: {8}}, ressources) == messages
    ligne["viscosite"] = "visc_prony"
    assert he.remarques_viscosite(d, {1: {noeuds}}, ressources) == []
    assert he.remarques_viscosite(d, {1: {noeuds}}, None) == []


# --- plasticité et éléments à un point (ER6) -------------------------------------

@pytest.mark.parametrize("loi, isolid, noeuds, signalee", [
    ("johnson_cook", 0, 8, True), ("law36", 24, 8, True), ("johnson_cook", 1, 6, True),
    ("johnson_cook", 17, 8, False), ("johnson_cook", 14, 8, False),       # intégration complète
    ("elastique", 0, 8, False), ("neo_hooke", 0, 8, False),               # pas de plasticité métallique
    ("johnson_cook", 0, 10, False), ("johnson_cook", 0, 20, False),       # tétraèdres, BRIC20
])
def test_plasticite_a_un_point_signalee(loi, isolid, noeuds, signalee):
    ressources = SimpleNamespace(schema=SCHEMA, materiaux=[])
    ligne = dict(nom="Tube", actif=True, materiau="M", loi=loi, viscosite="", pieces=[1, 9])
    d = SimpleNamespace(materiaux=[ligne], proprietes=[hp.propriete("P", [1], {"Isolid": isolid})])
    types = {1: {noeuds}, 2: {8}}
    messages = he.remarques_formulation(d, types, ressources)
    assert len(messages) == signalee
    assert all(m.startswith("Tube :") and "(pièces 1)" in m and "Isolid 17" in m for m in messages)   # 9 : pas maillée
    # Loi laissée automatique : celle de la bibliothèque.
    bib = materiau_minimal(loi)
    bib.nom, bib.type = "M", SCHEMA.modeles[loi].types[0]
    ressources.materiaux, ligne["loi"] = [bib], ""
    attendue = SCHEMA.modeles[he.dc.loi_par_defaut(SCHEMA, bib)].alias != "ELAST" and signalee
    assert bool(he.remarques_formulation(d, types, ressources)) == attendue
    # Une propriété désactivée ne compte pas ; une ligne désactivée non plus.
    d.proprietes[0]["actif"], ligne["loi"] = False, loi
    assert bool(he.remarques_formulation(d, types, ressources)) == (signalee or isolid in (14, 17))
    ligne["actif"] = False
    assert he.remarques_formulation(d, types, ressources) == []
    assert he.remarques_formulation(d, types, None) == []


# =============================================================================
# Lot 2a (2027-01-02) : LAW4/LAW5/LAW6 + cartes /EOS compagnons
# =============================================================================
# Les formats de cartes et les valeurs de référence sont ceux des maquettes
# lot 0 (collaboration/explosifs/maquettes), validées Starter/Engine, et de
# collaboration/EXPLOSIFS.md.

def _materiau(valeurs, nom="Essai"):
    """Materiau dont les valeurs sont exprimées dans les unités du schéma."""
    return rm.Materiau(nom=nom, valeurs={
        cle: rm.Valeur(valeur, SCHEMA.parametres[cle].unite)
        for cle, valeur in valeurs.items()})


def test_lot2a_structure_eos_et_types():
    """Les EOS sont des modèles compagnons reliés par `eos`, pas des lois."""
    assert SCHEMA.modeles["law4_hyd_jcook"].eos == "eos_polynomial"
    assert SCHEMA.modeles["law6_hyd_visc"].eos == "eos_ideal_gas"
    assert SCHEMA.modeles["law5_jwl"].eos == ""
    for nom in ("eos_polynomial", "eos_ideal_gas"):
        modele = SCHEMA.modeles[nom]
        assert modele.genre == "eos" and modele.alias == "EOS"
        assert "{id}" in modele.entete
    assert "fluide" in SCHEMA.types
    fluides = {m.nom for m in SCHEMA.modeles_du_genre("loi", "fluide")}
    assert "law6_hyd_visc" in fluides
    explosifs = {m.nom for m in SCHEMA.modeles_du_genre("loi", "explosif")}
    assert {"law5_jwl", "law97"} <= explosifs
    metaux = {m.nom for m in SCHEMA.modeles_du_genre("loi", "elasto_plastique")}
    assert "law4_hyd_jcook" in metaux
    # Aucun modèle EOS n'est proposé dans les listes de lois de l'UI.
    assert all(m.genre == "loi" for m in SCHEMA.modeles_du_genre("loi", "fluide"))


def test_lot2a_eos_reference_invalide_refusee():
    brut = copy.deepcopy(BRUT)
    brut["modeles"]["law5_jwl"]["eos"] = "law97"          # existe mais genre loi
    with pytest.raises(rm.ErreurMateriaux, match="genre « eos »"):
        rm.valider_schema(brut)
    brut = copy.deepcopy(BRUT)
    brut["modeles"]["law5_jwl"]["eos"] = "eos_inexistante"
    with pytest.raises(rm.ErreurMateriaux, match="absent"):
        rm.valider_schema(brut)
    brut = copy.deepcopy(BRUT)
    brut["modeles"]["eos_polynomial"]["eos"] = "eos_ideal_gas"   # eos sur un eos
    with pytest.raises(rm.ErreurMateriaux, match="autorisée que sur une loi"):
        rm.valider_schema(brut)


def verifier_eos(racine, chaine, catalogue, texte, nom, materiau, systeme, ids):
    """Relit une carte /EOS compagnon comme le ferait le Starter (option fixée)."""
    desc = BRUT["modeles"][nom]
    carte = (catalogue.par_famille_et_alias(desc["famille"], desc["alias"])
             or catalogue.cartes[desc["alias"]])
    lecteur = Lecteur(racine, chaine, bloc(texte, desc["entete"].format(id=5)))
    # Le .cfg branche ses cartes sur EOS_Options (3 = polynomial, 12 = gaz).
    lecteur.valeurs["EOS_Options"] = {"eos_polynomial": "3",
                                      "eos_ideal_gas": "12"}[nom]
    lecteur.lire(lecteur.corps(carte.chemin_relatif))
    assert lecteur.rang == len(lecteur.lignes), (
        f"{nom} : {len(lecteur.lignes) - lecteur.rang} ligne(s) en trop")
    attendus = set()
    for ligne in desc["lignes"]:
        for champ, source in ligne.get("valeurs", {}).items():
            attendus.add(champ)
            if champ == "TITLE":
                continue
            comparer(lecteur.valeurs.get(champ, ""),
                     attendu(source, materiau, systeme, ids), (nom, champ))
    techniques = {"EOS_Options", "IO_FLAG", "EOS_Keyword"}
    assert not {c for c, v in lecteur.valeurs.items()
                if v and c not in attendus | techniques}, nom


@pytest.mark.parametrize("annee", [2025, 2026])
@pytest.mark.parametrize("nom_eos,nom_loi", [
    ("eos_polynomial", "law4_hyd_jcook"),
    ("eos_ideal_gas", "law6_hyd_visc"),
])
def test_lot2a_eos_compagnons_relus(reel, annee, nom_eos, nom_loi):
    racine, dernier = reel
    catalogue = dernier.pour_version(annee)
    systeme = SYSTEMES[0]
    m = materiau_complet()
    ins = rm.composer_insertion(
        SCHEMA, catalogue, m, nom_loi, ru.systeme(*systeme), 5,
        options_actives=frozenset(), id_premiere_courbe=900)
    verifier_eos(racine, catalogue.chaine, catalogue, ins.texte, nom_eos,
                 m, systeme, ins.ids_courbes)


def test_lot2a_ordres_et_drapeaux(reel):
    """La carte EOS suit immédiatement le /MAT de même ID ; LAW5 n'en a pas."""
    _, catalogue = reel
    unites = ru.systeme("kg", "m", "s")
    m = materiau_complet()
    for loi, mat, eos in (("law4_hyd_jcook", "/MAT/LAW4/7", "/EOS/POLYNOMIAL/7"),
                          ("law6_hyd_visc", "/MAT/LAW6/7", "/EOS/IDEAL-GAS/7")):
        texte = rm.composer_insertion(
            SCHEMA, catalogue, m, loi, unites, 7,
            options_actives=frozenset()).texte
        assert mat in texte and eos in texte
        assert texte.index(mat) < texte.index(eos)
    t5 = rm.composer_insertion(SCHEMA, catalogue, m, "law5_jwl", unites, 8,
                               options_actives=frozenset()).texte
    assert "/MAT/LAW5/8" in t5 and "/EOS/" not in t5
    # Drapeaux de combustion LAW5 fixés à 0 dans les colonnes 80/90 de la
    # carte D PCJ E0 Eadd IBFrac Qopt.
    lignes = bloc(t5, "/MAT/LAW5/8")
    assert lignes[3][80:90].strip() == "0" and lignes[3][90:100].strip() == "0"


def _vals(ligne, n):
    return [float(ligne[i * 20:(i + 1) * 20]) for i in range(n)]


def test_lot2a_valeurs_maquettes_g_cm_us(reel):
    """Reproduction numérique des cartes validées du cylindre lot 0.

    Unités du deck : g, cm, us → pression en Mbar. Les valeurs bibliothèque
    sont saisies dans les unités du schéma (MPa, kg/m3, cm/us…).
    """
    _, catalogue = reel
    unites = ru.systeme("g", "cm", "us")
    approx = lambda x: pytest.approx(x, rel=2e-9, abs=1e-12)

    # --- Cuivre LAW4 + EOS polynomial (gen_cylindre.py) --------------------
    cu = _materiau({
        "masse_volumique": 8960.0, "module_young": 42.29, "coefficient_poisson": .33,
        "jc_a": 90.0, "jc_b": 292.0, "jc_n": .31,
        "jc_eps_max": 1e30, "jc_sig_max": 1e35, "hyd_pression_min": -1e35,
        "jc_c": .025, "jc_vitesse_reference": 1.0, "jc_m": 1.0,
        "temperature_fusion": 1e30, "temperature_max": 1e30,
        "capacite_thermique_volumique": 3.45, "temperature_reference": 300.0,
        "eos_poly_c0": .1, "eos_poly_c1": 138000.0, "eos_poly_c2": 137200.0,
        "eos_poly_c3": 0.0, "eos_poly_c4": 0.0, "eos_poly_c5": 0.0,
        "eos_poly_e0": 0.0, "eos_poly_psh": 0.0}, "CUIVRE")
    t = rm.composer_insertion(SCHEMA, catalogue, cu, "law4_hyd_jcook", unites, 1,
                              avec_commentaires=False).texte
    mat = bloc(t, "/MAT/LAW4/1")
    assert float(mat[1][:20]) == approx(8.96)
    assert mat[1][20:40].strip() == ""                  # Refer_Rho blanc
    assert _vals(mat[2], 2) == [approx(.4229), approx(.33)]
    assert _vals(mat[3], 5)[:3] == [approx(.0009), approx(.00292), approx(.31)]
    assert float(mat[4][:20]) == approx(-1e30)
    vitesse = _vals(mat[5], 5)
    assert vitesse[0] == approx(.025) and vitesse[1] == approx(1e-6)
    assert vitesse[2] == approx(1.0) and vitesse[3] == approx(1e30)
    assert float(mat[6][:20]) == approx(3.45e-5)            # RhoCp en Mbar/K
    assert float(mat[6][60:80]) == approx(300.0)
    eos = bloc(t, "/EOS/POLYNOMIAL/1")
    assert _vals(eos[1], 4) == [approx(1e-6), approx(1.38), approx(1.372), 0.0]
    assert _vals(eos[2], 4) == [0.0, 0.0, 0.0, 0.0]

    # --- TNT LAW5 JWL -------------------------------------------------------
    tnt = _materiau({
        "masse_volumique": 1630.0, "law5_a": 371200.0, "law5_b": 3230.0,
        "law5_r1": 4.15, "law5_r2": .95, "law5_omega": .3,
        "law5_d": .693, "law5_pcj": 21000.0, "law5_e0": 7000.0, "law5_eadd": 0.0,
        "law5_p0": .1, "law5_psh": 0.0, "law5_b_non_reagi": 3600.0}, "TNT")
    t = rm.composer_insertion(SCHEMA, catalogue, tnt, "law5_jwl", unites, 2,
                              avec_commentaires=False).texte
    j = bloc(t, "/MAT/LAW5/2")
    assert float(j[1][:20]) == approx(1.63)
    assert _vals(j[2], 5) == [approx(3.712), approx(.0323), approx(4.15), approx(.95), approx(.3)]
    d = _vals(j[3], 4)
    assert d == [approx(.693), approx(.21), approx(.07), 0.0]
    assert j[3][80:90].strip() == "0" and j[3][90:100].strip() == "0"
    assert _vals(j[4], 3) == [approx(1e-6), 0.0, approx(.036)]
    assert not j[5].strip()                             # Tstart/Tstop blancs

    # --- Air LAW6 + EOS ideal-gas ------------------------------------------
    air = _materiau({
        "masse_volumique": 1.2, "hyd_pression_min": -1e35,
        "eos_gaz_gamma": 1.4, "eos_gaz_p0": .1, "eos_gaz_psh": 0.0,
        "eos_gaz_t0": 0.0}, "AIR")
    t = rm.composer_insertion(SCHEMA, catalogue, air, "law6_hyd_visc", unites, 3,
                              avec_commentaires=False).texte
    a = bloc(t, "/MAT/LAW6/3")
    assert float(a[1][:20]) == approx(.0012)
    assert a[2][:20].strip() == ""                      # Nu blanc (0)
    assert float(a[2][20:40]) == approx(-1e30)
    g = bloc(t, "/EOS/IDEAL-GAS/3")
    assert _vals(g[1], 4) == [approx(1.4), approx(1e-6), 0.0, 0.0]


# =============================================================================
# Lot 2b (2027-01-02) : LAW51 MULTIMAT Iform 12 et ses phases
# =============================================================================

def _phases_law51(phases):
    """Série law51_phases depuis des couples (MatID, ALPHA)."""
    return {"law51_phases": [
        {"mat_id": rm.Valeur(float(mat), "-"), "alpha": rm.Valeur(float(a), "-")}
        for mat, a in phases]}


def test_lot2b_structure_law51():
    modele = SCHEMA.modeles["law51"]
    assert modele.genre == "loi" and modele.types == ("multimateriau",)
    assert modele.alias == "LAW51" and modele.entete == "/MAT/LAW51/{id}"
    assert modele.eos == ""                       # les EOS sont celles des sous-matériaux
    serie = SCHEMA.series["law51_phases"]
    assert [c.nom for c in serie.colonnes] == ["mat_id", "alpha"]
    assert serie.colonnes[0].type == "entier" and serie.colonnes[1].type == "reel"
    assert any(g.nom == "law51" and g.types == ("multimateriau",) for g in SCHEMA.groupes)
    multi = {m.nom for m in SCHEMA.modeles_du_genre("loi", "multimateriau")}
    assert multi == {"law51"}
    for type_m in ("explosif", "fluide", "elasto_plastique"):
        assert "law51" not in {m.nom for m in SCHEMA.modeles_du_genre("loi", type_m)}


def test_lot2b_law51_exige_ses_phases():
    m = rm.Materiau(nom="LAW51 vide", type="multimateriau")
    with pytest.raises(rm.ErreurMateriaux, match="Phases LAW51"):
        rm.composer_insertion(SCHEMA, None, m, "law51",
                              ru.systeme("g", "cm", "us"), 10)


def test_lot2b_ligne_blank_avec_champs_refusee():
    brut = copy.deepcopy(BRUT)
    # La 2e ligne du modèle est la carte blanche (TITLE, blank, Iform…).
    brut["modeles"]["law51"]["lignes"][1]["reperes"] = ["MAT_X"]
    with pytest.raises(rm.ErreurMateriaux, match="blank"):
        rm.valider_schema(brut)


def test_lot2b_law51_carte_et_relecture(reel):
    """Carte LAW51 3 phases des régions mono-phase des maquettes."""
    racine, dernier = reel
    catalogue = dernier.pour_version(2026)
    # Les phases sont sans dimension : Mg-mm-s suffit au lecteur de test
    # (son helper d'unités ne connaît que mm/ms, pas cm/us).
    systeme = SYSTEMES[0]
    m = rm.Materiau(nom="REGION CU", type="multimateriau",
                    series=_phases_law51([(1, 1.0), (2, 0.0), (3, 0.0)]))
    ins = rm.composer_insertion(SCHEMA, catalogue, m, "law51",
                                ru.systeme(*systeme), 5, avec_commentaires=False)
    lignes = bloc(ins.texte, "/MAT/LAW51/5")
    # TITRE, carte BLANK, Iform, NU/NuVol, 3 phases = 7 lignes.
    assert len(lignes) == 7
    assert lignes[0].strip() == "REGION CU"
    assert lignes[1] == ""                                  # carte générale vide
    assert lignes[2].strip() == "12"                        # Iform %10d
    assert lignes[3][:20] == " " * 20                       # 20 blancs réservés (100214)
    assert float(lignes[3][20:40]) == 0.0                   # MAT_NU
    assert float(lignes[3][40:60]) == 0.0                   # MAT_Lamda (Nu_Vol)
    attendues = [(1, 1.0), (2, 0.0), (3, 0.0)]
    for i, (mat, alpha) in enumerate(attendues, start=4):
        assert int(lignes[i][:10]) == mat
        assert float(lignes[i][10:30]) == pytest.approx(alpha)
    # Le second lecteur CFG indépendant relit toute la carte (FREE_CARD_LIST).
    verifier(racine, catalogue.chaine, catalogue, ins.texte, "law51",
             m, systeme, ins.ids_courbes)


def test_lot2b_law51_quatre_phases_charge_creuse(reel):
    """La mini charge creuse utilise 4 sous-matériaux (cuivre/TNT/air/acier)."""
    _, dernier = reel
    catalogue = dernier.pour_version(2025)
    m = rm.Materiau(nom="REGION AC", type="multimateriau",
                    series=_phases_law51([(1, 0.0), (2, 0.0), (3, 0.0), (4, 1.0)]))
    ins = rm.composer_insertion(SCHEMA, catalogue, m, "law51",
                                ru.systeme("g", "cm", "us"), 13,
                                avec_commentaires=False)
    lignes = bloc(ins.texte, "/MAT/LAW51/13")
    assert len(lignes) == 8                                 # + 4e phase
    assert int(lignes[7][:10]) == 4 and float(lignes[7][10:30]) == 1.0
