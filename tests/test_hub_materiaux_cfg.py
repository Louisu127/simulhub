# -*- coding: utf-8 -*-
"""SimulHub — test_hub_materiaux_cfg.py — VERSION : 1.3 (2027-01-01 : LAW97 explosif) ; 1.2 (2026-12-25 : plasticité et éléments à un point) ; 1.1 (2026-12-24 : LPRONY avec LAW70) ; 1.0 (2026-12-22, M5)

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
        m.series[s.nom] = [{c.nom: rm.Valeur(.01 * (n + 1) + .001 * k + .001, c.unite)
                            for k, c in enumerate(s.colonnes)} for n in range(6)]
    return m


def materiau_minimal(*noms):
    """Seulement les éléments obligatoires des modèles cités."""
    complet, m = materiau_complet(), rm.Materiau(nom="Essai minimal")
    for element in {e for n in noms if n for e in SCHEMA.modeles[n].obligatoires}:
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
        self.rang += 1
        return self.lignes[self.rang - 1] if self.rang <= len(self.lignes) else None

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
            if mot in ("if", "else if", "else", "CARD_LIST"):
                if m[2] != "{":
                    position = corps.index("{", position) + 1
                fin = self.fin(corps, position, "{", "}")
                bloc, position = corps[position:fin], fin + 1
                if mot == "CARD_LIST":
                    for _ in range(int(self.valeurs[arguments.strip()])):
                        self.lire(bloc, True)
                    continue
                pris = (mot == "if" or not precedent) and (mot == "else" or self.vrai(arguments))
                precedent = pris if mot == "if" else precedent or pris
                if pris:
                    self.lire(bloc, liste)
            elif mot == "CARD":
                self.carte(arguments, liste)
            elif mot == "CARD_PREREAD":
                blancs, largeur = re.match(r'"( *)%(\d+)s"', arguments).groups()
                self.valeurs["DUMMY"] = self.lignes[self.rang][len(blancs):][:int(largeur)].strip()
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
    techniques = {"DUMMY", "MAT_REFRHO_Option", "IO_FLAG"}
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
