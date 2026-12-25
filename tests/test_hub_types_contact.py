# -*- coding: utf-8 -*-
"""
SimulHub — tests/test_hub_types_contact.py — version 1.1 (2026-12-25, contact de démonstration ; 1.0 : 2026-12-22, M6)

Types de contact (K15–K18 de rad_contacts, C12–C13 de rad_cartes, GD13, BK13–BK15).

Le mini-catalogue est écrit ici à la main, au format .cfg : colonnes réduites
à ce que les tests lisent. Il passe par le vrai lecteur, conditions comprises.
Pour contrôler aussi une installation réelle, donner son dossier config/CFG :
    SIMULHUB_CFG_RADIOSS=…/hm_cfg_files/config/CFG pytest tests/test_hub_types_contact.py
"""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]

from mailleur import hub_definitions_cao as dc, hub_liaisons as hl
from radcoeur import rad_cartes as rc, rad_contacts as rk, rad_materiaux
from radcoeur.rad_unites import systeme

__version__ = "1.1"
UNITES = rad_materiaux.charger_schema().unites
MG_MM_S = systeme("Mg", "mm", "s", origine="essai")

TITRE = 'CARD("%-100s", TITLE);\n'
FIN = '''COMMENT("#              Stfac                Fric              Gapmin              Tstart               Tstop");
CARD("%20lg%20lg%20lg%20lg%20lg", {fac}, FRIC, {gap}, TSTART, TSTOP);
COMMENT("#   Inacti     Ifric");
CARD("%10d%10d", INACTIV, Ifric);
if (Ifric > 0)
{{
    COMMENT("#                 C1");
    CARD("%20lg", C1);
}}
'''
CARTES = {
    "TYPE7": '''COMMENT("# grnd_IDs  surf_IDm      Istf      Idel     Icurv");
CARD("%10d%10d%10d%10d%10d", secondaryentityids, mainentityids, type7_Istf, Idel7, Icurv);
// ligne facultative au milieu de la carte : écrite vide, elle décalerait la suite
if (Icurv==1 || Icurv==2)
{
    COMMENT("# node_ID1  node_ID2");
    CARD("%10d%10d", N1, N2);
}
''' + FIN.format(fac="FACTEUR", gap="GAP"),
    "TYPE25": '''COMMENT("# surf_ID1  surf_ID2      Istf      Idel");
CARD("%10d%10d%10d%10d", secondaryentityids, mainentityids, Istf, TYPE24_Idel);
''' + FIN.format(fac="STFAC", gap="Tpressfit"),
    "TYPE2": '''COMMENT("# grnd_IDs  surf_IDm    Ignore  Spotflag             dsearch");
CARD("%10d%10d%10d%10d%20lg", secondaryentityids, mainentityids, SECONDARY_NODES_TO_DELETE, WFLAG, dsearch);
if (WFLAG==25 || WFLAG==27)
{
    COMMENT("#              Stfac");
    CARD("%20lg", STFAC);
}
else
    CARD("%10d", AUTRE);
''',
    "TYPE11": '''COMMENT("# line_IDs  line_IDm");
CARD("%10d%10d", secondaryentityids, mainentityids);
''',
    "TYPE18": '''COMMENT("# grnd_IDs  surf_IDm");
CARD("%10d%10d", secondaryentityids, mainentityids);
''',
    "LAGMUL_TYPE7": '''COMMENT("# grnd_IDs  surf_IDm");
CARD("%10d%10d", secondaryentityids, mainentityids);
CARD("%100s", _BLANK_);
CARD("%100s", _BLANK_);
COMMENT("#             Gapmin");
CARD("%20lg", GAP);
''',
}
CARTES["TYPE19"] = CARTES["TYPE7"].replace("grnd_IDs  surf_IDm", "surf_IDs  surf_IDm")
INACTI = '''GUI(COMMON) {
    RADIO(INACTIV, "Inacti") { ADD(0, "0: selon /DEFAULT"); ADD(5, "5: jeu ajuste (essai)"); ADD(-1,"-1: garde"); }
}
'''


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    racine = tmp_path_factory.mktemp("cfg")
    version = racine / "radioss2026"
    index = []
    for nom, corps in CARTES.items():
        fichier = version / "INTER" / f"{nom.lower()}.cfg"
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_text(INACTI + "FORMAT(radioss2026) {\n" + TITRE + corps + "}\n", encoding="utf-8")
        alias = f'"INTER_{nom}"' if nom in ("TYPE18", "LAGMUL_TYPE7") else f'"{nom}", "INTER_{nom}"'
        index.append((f"INTER_{nom}", f"INTER/{nom.lower()}.cfg", alias))
    liste = 'FREE_OBJECT_LIST("%10d", ids, negativeIds);\n'
    for nom in ("SURF_PART_EXT", "SURF_PART_ALL", "GRNOD_PART", "GRBRIC_PART"):
        fichier = version / "SETS" / f"{nom.lower()}.cfg"
        fichier.parent.mkdir(exist_ok=True)
        fichier.write_text("FORMAT(radioss2026) {\n" + TITRE + liste + "}\n", encoding="utf-8")
        index.append((nom, f"SETS/{nom.lower()}.cfg", f'"{nom}"'))
    (version / "data_hierarchy.cfg").write_text("".join(
        f'HIERARCHY {{\n KEYWORD = {cle};\n TITLE = "{cle}";\n FILE = "{f}";\n USER_NAMES = ({a});\n}}\n'
        for cle, f, a in index), encoding="utf-8")
    cat = rc.charger_catalogue(racine, "radioss2026", ["radioss2026"])
    assert rk.carte_de(cat, "/INTER/TYPE7") is not None and rk.carte_de(cat, "/SURF/PART/ALL").listes
    return cat


def composer(contact, cat, **valeurs):
    aff = rk.affectation_fictive(contact, 100, 1000, 200)
    aff.valeurs = valeurs
    return rk.composer(contact, cat, MG_MM_S, UNITES, aff)


def donnees(texte, interface):
    """Lignes de données d'une interface composée, sans titre ni commentaire."""
    bloc = texte.split(f"/INTER/{interface}\n")[1].split("\n/")[0]
    return [l for l in bloc.split("\n") if not l.startswith("#")][1:]


# --- conditions du catalogue (C12) --------------------------------------------

@pytest.mark.parametrize("condition, valeurs, attendu", [
    ("", {}, True),
    ("(Icurv==1 || Icurv==2)", {}, False),
    ("(Icurv==1 || Icurv==2)", {"Icurv": 2}, True),
    ("!(A==1) && (B > 0 && C != NONE)", {"B": 3, "C": 4}, True),
    ("!(A==1) && (B > 0 && C != NONE)", {"A": 1, "B": 3, "C": 4}, False),
    ("(IVIS2 == -1)", {"IVIS2": -1}, True),
    ("(A > 0) || (B >= 2) && (C < 1)", {"B": 2}, True),
    ('(type == "GENE")', {}, None),             # chaîne : on ne devine pas
    ("(A ==", {}, None),
])
def test_condition_remplie(condition, valeurs, attendu):
    assert rc.condition_remplie(condition, valeurs) is attendu


def test_conditions_lues_dans_le_format(catalogue):
    carte = rk.carte_de(catalogue, "/INTER/TYPE7")
    assert [g.condition for g in carte.gabarits] == ["", "", "(Icurv==1 || Icurv==2)", "", "", "(Ifric > 0)"]
    autre = rk.carte_de(catalogue, "/INTER/TYPE2").gabarits[-1]
    assert autre.condition == "!(WFLAG==25 || WFLAG==27)"        # else sans accolades


def test_branches_imbriquees_et_chaines():
    corps = '''if (A == 1) { COMMENT("# } if (B) {"); CARD("%10d", X); if (B > 0) { CARD("%10d%10d", Y, Z); }
               else if (C > 0) { CARD("%20lg", W); } else { CARD("%5d", V); } }'''
    gabarits = rc.extraire_gabarits(corps)[0]
    assert [g.condition for g in gabarits] == [
        "(A == 1)", "(A == 1) && (B > 0)", "(A == 1) && !(B > 0) && (C > 0)", "(A == 1) && !(B > 0) && !(C > 0)"]


# --- lignes facultatives (K15) --------------------------------------------------

def test_ligne_facultative_ecartee(catalogue):
    """Le défaut de la 0.5 : la ligne node_ID1 vide décalait Stfac, Fric et Gapmin."""
    contact, avertissement = rk.proposer_recette(catalogue, "/INTER/TYPE7", "Essai")
    assert not avertissement and len(contact.interfaces[0].lignes) == 6
    lignes = donnees(composer(contact, catalogue), "TYPE7/201")
    assert [len(l) for l in lignes] == [50, 100, 20]


def test_option_active_et_ligne_attendue(catalogue):
    contact, _ = rk.proposer_recette(catalogue, "/INTER/TYPE7", "Essai")
    lignes = contact.interfaces[0].lignes
    lignes[1].sources[4] = "=1"                                 # Icurv
    lignes[2].sources[:] = ["=8", "=9"]
    assert donnees(composer(contact, catalogue), "TYPE7/201")[1] == "         8         9"
    # Même option, ligne retirée de la recette : écrite blanche, jamais sautée.
    del lignes[2]
    assert donnees(composer(contact, catalogue), "TYPE7/201")[1] == " " * 20


def test_ligne_remplie_sans_son_option(catalogue):
    contact, _ = rk.proposer_recette(catalogue, "/INTER/TYPE7", "Essai")
    contact.interfaces[0].lignes[2].sources[0] = "=8"
    motifs = rk.problemes(contact, catalogue, UNITES)
    assert len(motifs) == 1 and "node_ID1" in motifs[0] and "Icurv==1" in motifs[0]
    with pytest.raises(rk.ErreurContacts, match="K15"):
        composer(contact, catalogue)


def test_option_donnee_par_un_parametre(catalogue):
    """La condition se juge avec la valeur de l'étude, pas à l'écriture de la recette."""
    contact, _ = rk.proposer_recette(catalogue, "/INTER/TYPE7", "Essai")
    contact.parametres = [rk.ParametreContact("loi", "Loi", type="entier"), rk.ParametreContact("c1", "C1")]
    lignes = contact.interfaces[0].lignes
    lignes[4].sources[1] = "@parametre:loi"
    lignes[5].sources[0] = "@parametre:c1"
    assert not rk.problemes(contact, catalogue, UNITES)
    assert donnees(composer(contact, catalogue, loi=1, c1=.25), "TYPE7/201")[-1].strip() == "0.25"
    with pytest.raises(rk.ErreurContacts, match="C1"):
        composer(contact, catalogue, c1=.25)


def test_lignes_reservees_repetees(catalogue):
    contact, _ = rk.proposer_recette(catalogue, "/INTER/LAGMUL/TYPE7", "Essai")
    assert [l.strip() for l in donnees(composer(contact, catalogue), "LAGMUL/TYPE7/201")][1:] == ["", "", ""]


# --- colonnes et cartes (K14, K16) -----------------------------------------------

def test_groupe_dans_une_colonne_d_une_autre_famille(catalogue):
    contact, _ = rk.proposer_recette(catalogue, "/INTER/TYPE7", "Essai")
    ligne = contact.interfaces[0].lignes[1]
    ligne.sources[0] = ligne.sources[1]                          # surface côté nœuds
    assert any("/GRNOD" in m and "K16" in m for m in rk.problemes(contact, catalogue, UNITES))


def test_interface_sans_surface_refusee(catalogue):
    contact, _ = rk.proposer_recette(catalogue, "/INTER/TYPE25", "Essai")
    contact.interfaces[0].lignes[1].sources = [""] * 4
    assert any("aucune surface" in m for m in rk.problemes(contact, catalogue, UNITES))


def test_cartes_listees_et_exclues(catalogue):
    assert {"TYPE18", "LAGMUL/TYPE7", "TYPE11"} <= set(rk.alias_d_interfaces(catalogue))
    for carte, mot in (("TYPE11", "lignes"), ("TYPE18", "fluide")):
        with pytest.raises(rk.ErreurContacts, match=mot):
            rk.proposer_recette(catalogue, "/INTER/" + carte, "Essai")


# --- types courants (K17) ---------------------------------------------------------

def test_types_courants_composables(catalogue):
    types = rk.types_courants()
    assert len({t.nom for t in types}) == len(types) >= 6
    for t in types:
        contact = rk.recette_du_type(catalogue, t)
        assert not rk.problemes(contact, catalogue, UNITES), t.nom
        assert composer(contact, catalogue).count("\n/INTER/") == len(t.cartes)
        # Règle 2 du fichier : une seule valeur livrée, l'érosion du type érosion.
        assert {p.nom for p in contact.parametres if p.defaut is not None} == (
            {"idel"} if "érosion" in t.nom else set())
        assert rk._contact_depuis_json(rk._contact_vers_json(contact)) == contact


def test_impact_trois_interfaces(catalogue):
    """Deux surfaces, partagées par le contact et les deux auto-contacts."""
    t = next(t for t in rk.types_courants() if t.nom.startswith("Impact"))
    texte = composer(rk.recette_du_type(catalogue, t), catalogue, frottement=.3, inacti=5)
    assert texte.count("/SURF/PART/EXT/") == 2
    cotes = [donnees(texte, f"TYPE25/{n}")[0][:20] for n in (201, 202, 203)]
    assert cotes == ["       101       102", "       101          ", "       102          "]
    frottements = [donnees(texte, f"TYPE25/{n}")[1][20:40].strip() for n in (201, 202, 203)]
    assert frottements == ["0.3", "", ""]                       # auto-contacts : paramètre à part


def test_type_absent_du_catalogue(tmp_path):
    vide = rc.Catalogue(version="radioss2017", racine=tmp_path)
    with pytest.raises(rk.ErreurContacts, match="absente du catalogue radioss2017"):
        rk.recette_du_type(vide, rk.types_courants()[0])
    with pytest.raises(rk.ErreurContacts, match="illisibles"):
        rk.types_courants(tmp_path / "absent.toml")


# --- choix documentés (K18, C13) ----------------------------------------------------

def test_choix_et_remarques(catalogue):
    t = rk.types_courants()[0]
    contact = rk.recette_du_type(catalogue, t)
    assert set(rk.choix_du_parametre(contact, catalogue, "inacti")) == {0, 5, -1}
    assert not rk.choix_du_parametre(contact, catalogue, "istf")
    assert not rk.remarques(contact, catalogue, {"inacti": 5})
    assert "Inacti = 6" in rk.remarques(contact, catalogue, {"inacti": 6})[0]
    ligne = dc.contact("Choc", contact.nom, {}, parametres={"inacti": {"valeur": "6", "unite": "-"}})
    d = dc.Definitions(contacts=[ligne])
    assert hl.remarques_options(d, [contact], catalogue)[0].startswith("Choc : ")
    ligne["actif"] = False
    assert not hl.remarques_options(d, [contact], catalogue)
    assert not hl.remarques_options(d, [contact], None)


def test_spotflag_donne_par_un_parametre(catalogue):
    contact = rk.recette_du_type(catalogue, next(t for t in rk.types_courants() if t.nom.startswith("Collage")))
    for valeur, attendu in ((None, False), (1, False), (27, True)):
        assert hl._cotes_type2(contact, contact.interfaces[0], {"formulation": valeur})[2] is attendu


# --- interface --------------------------------------------------------------------

pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QMessageBox  # noqa: E402

APP = QApplication.instance() or QApplication([])


def test_boite_type_de_contact(catalogue):
    from bureau.hub_gui_type_contact import BoiteTypeContact, Choix, choix_de_recette
    recettes = [rk.recette_du_type(catalogue, t) for t in rk.types_courants()]
    boite = BoiteTypeContact([choix_de_recette(r) for r in recettes] + [Choix("Cassé", motif="à compléter")])
    ok = boite.boutons.button(QDialogButtonBox.Ok)
    assert not ok.isEnabled()                                    # TC3 : rien de choisi d'avance
    assert boite.choisir("Impact avec auto-contact des deux corps") and ok.isEnabled()
    assert "TYPE25" in boite.detail.text() and "Projectile" in boite.detail.text()
    boite.filtrer("type2)")
    assert [c.nom for i, c in boite.items if not i.isHidden()] == ["Collage de deux maillages"]
    assert not ok.isEnabled()                                    # le choix masqué ne se valide pas
    boite.filtrer("")
    assert boite.choisir("Cassé") and not ok.isEnabled()         # TC2
    boite.accept()
    assert boite.choix is None
    boite.choisir("Collage de deux maillages")
    boite.accept()
    assert boite.choix.nom == "Collage de deux maillages"
    boite.deleteLater()


def test_champ_choix_se_lit_comme_un_texte():
    from bureau.hub_gui_proprietes import ChampChoix
    champ = ChampChoix({0: "0: defaut", 5: "5: jeu", -1: "-1: garde"})
    assert champ.text() == ""
    for texte in ("5", "-1", "6"):                               # 6 : hors liste, gardé
        champ.setText(texte)
        assert champ.text() == texte
    champ.clear()
    assert champ.text() == "" and champ.count() == 4


class Atelier(SimpleNamespace):
    def enregistrer_contacts(self, bibliotheque):
        rk.enregistrer(bibliotheque, self.chemin_contacts)
        return True


@pytest.fixture
def editeur(catalogue, tmp_path):
    from bureau.hub_bib_contacts import BoiteContacts
    bases = SimpleNamespace(base_id_surf=100, base_id_grnod=1000, base_id_inter=200, base_id_grbric=3000)
    atelier = Atelier(catalogue=catalogue, schema=SimpleNamespace(unites=UNITES),
                      reglages=SimpleNamespace(contacts=bases, unites_par_defaut=("Mg", "mm", "s"), police="Consolas",
                                               taille_police=10),
                      chemin_contacts=tmp_path / "rad_contacts.json", bibliotheque_contacts=rk.Bibliotheque())
    boite = BoiteContacts(None, atelier)
    yield boite, atelier
    boite.deleteLater()


def test_editeur_types_courants(editeur, monkeypatch):
    boite, atelier = editeur
    for _ in range(2):
        assert boite.nouvelle_type_courant("Auto-contact d'un corps")
    assert boite.nouvelle_type_courant("Collage de deux maillages")
    assert not boite.relire()
    noms = [c.nom for c in boite.bibliotheque.contacts]
    assert noms == ["Auto-contact d'un corps", "Auto-contact d'un corps (2)", "Collage de deux maillages"]
    boite.rafraichir_apercu()
    assert "/INTER/TYPE2/" in boite.apercu.toPlainText()
    assert boite.enregistrer()
    assert [c.nom for c in rk.charger(atelier.chemin_contacts)[0].contacts] == noms
    boite.recherche.setText("type25")
    assert [boite.liste.item(i).isHidden() for i in range(3)] == [False, False, True]


def test_editeur_protege_les_types_employes(editeur, monkeypatch):
    boite, atelier = editeur
    boite.nouvelle_type_courant("Collage de deux maillages")
    assert boite.enregistrer()
    atelier.contacts_cites = lambda: {"Collage de deux maillages": ["Contact 1"]}
    alertes, questions = [], []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: alertes.append(a[2]))
    monkeypatch.setattr(QMessageBox, "question",
                        lambda *a, **k: questions.append(a[2]) or QMessageBox.StandardButton.No)
    boite.supprimer()
    assert len(boite.bibliotheque.contacts) == 1 and "Contact 1" in alertes[0] and not questions
    boite.nom.setText("Colle")                                  # renommé : confirmé, ici refusé
    boite.supprimer()
    assert len(boite.bibliotheque.contacts) == 1 and len(alertes) == 2
    assert not boite.enregistrer() and "Collage" in questions[0]
    assert rk.charger(atelier.chemin_contacts)[0].contacts[0].nom == "Collage de deux maillages"
    atelier.contacts_cites = dict
    assert boite.enregistrer()


LIVREE = Path(__file__).resolve().parents[1] / "bibliotheques" / "contacts_courants.json"


def test_bibliotheque_livree():
    """Le fichier à importer contient les types du TOML, lisibles, sans défaut signalé."""
    echange = rk.lire_echange(LIVREE)
    assert not echange.avertissement
    types = {t.nom: t for t in rk.types_courants()}
    # Un contact de plus : celui des démonstrations, même type avec Istf = 4 d'office.
    demo = {c.nom: c for c in echange.contacts}["Contact entre deux corps (demonstration)"]
    base = next(c for c in echange.contacts if c.nom == "Contact entre deux corps")
    assert {p.nom: p.defaut for p in demo.parametres if p.defaut is not None} == {"istf": 4}
    assert all(p.defaut is None for p in base.parametres)
    assert (demo.roles, demo.groupes, demo.interfaces) == (base.roles, base.groupes, base.interfaces)
    courants = [c for c in echange.contacts if c is not demo]
    assert {c.nom for c in courants} == set(types) and len(courants) == len(types)
    for c in courants:
        brut = types[c.nom].brut
        assert [r.nom for r in c.roles] == [r["nom"] for r in brut["roles"]]
        assert [i.mot_cle for i in c.interfaces] == [i["carte"] for i in brut["interfaces"]]


# --- catalogue installé, s'il est donné ----------------------------------------------

def test_catalogue_reel():
    """Types courants et cartes à deux côtés, sur les .cfg d'une vraie installation."""
    dossier = os.environ.get("SIMULHUB_CFG_RADIOSS", "")
    if not dossier or not Path(dossier).is_dir():
        pytest.skip("SIMULHUB_CFG_RADIOSS non donné")
    from radcoeur.rad_config import charger
    reglages = charger()
    cat = rc.charger_catalogue(Path(dossier), reglages.version_radioss, reglages.chaine_versions)
    for t in rk.types_courants():
        contact = rk.recette_du_type(cat, t)
        assert not rk.problemes(contact, cat, UNITES), t.nom
        assert composer(contact, cat)
        assert contact == next(c for c in rk.lire_echange(LIVREE).contacts if c.nom == t.nom)
    exclues = rk.cartes_hors_modele()
    for alias in rk.alias_d_interfaces(cat):
        if "/INTER/" + alias in exclues:
            continue
        contact, avertissement = rk.proposer_recette(cat, "/INTER/" + alias, "Essai")
        assert not avertissement and not rk.problemes(contact, cat, UNITES), alias
        # Toutes les options vides : aucune ligne facultative.
        carte = rk.carte_de(cat, "/INTER/" + alias)
        attendues = sum(1 for g in carte.gabarits if not g.condition)
        texte = composer(contact, cat)
        assert len(donnees(texte, f"{alias}/201")) + 1 == attendues, alias
