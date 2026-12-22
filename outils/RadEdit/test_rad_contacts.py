"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_contacts.py
================================================================================

Le catalogue est construit à la main avec les gabarits RÉELS relevés dans les
`.cfg` radioss2026 d'OpenRADIOSS :
  - /INTER/TYPE19 (INTER/inter_type19.cfg), réduit à six lignes, dont les DEUX
    lignes de même format « %20lg » × 5 (Stfac…Tstop et C1…C5). C'est le piège
    que K2 écarte : identifier une ligne par son seul format y mettrait le
    frottement dans C2 ;
  - /SURF/PART/EXT et /SURF/PART/ALL (SETS/surf_ext.cfg, surf_all.cfg) : une
    ligne de titre et une liste libre d'identifiants (C11 de rad_cartes) ;
  - /GRNOD/PART (SETS/node.cfg) réduit à son titre et sa liste.

La table des unités est celle du schéma des matériaux LIVRÉ : c'est celle que
l'utilisateur emploiera.

Un dernier test compose la recette balistique sur le VRAI catalogue de la
machine, s'il est installé (chemin lu dans rad_config.ini) ; sinon il est
ignoré.

0.2 : tests de l'échange avec d'autres fichiers (K1 réécrit, K10) — export,
lecture d'un fichier à importer, plan et fusion d'import.
0.3 : recensement en une passe (K9, comparé à une lecture ligne par ligne
servant de référence) et contrôle de l'affectation (K11).
================================================================================
"""

from __future__ import annotations

# Version de ce fichier de tests : celle du module qu'il protège.
__version__ = "0.5"  # 0.5 (2026-12-18, lot 6b) : rad_config importé de radcoeur ; 0.4 (2026-12-18) : imports vers radcoeur, chantier R

import copy
import json
import re

import pytest

from radcoeur import rad_contacts as rk
from radcoeur import rad_materiaux
from radcoeur.rad_cartes import (
    Carte,
    Catalogue,
    Gabarit,
    ListeCellules,
    analyser_format,
    nommer_champs,
)
from radcoeur.rad_unites import systeme


# =============================================================================
# Catalogue d'essai (gabarits réels radioss2026)
# =============================================================================

def _g(format_brut: str, noms: list[str], commentaire: str = "", condition: str = "") -> Gabarit:
    return Gabarit(format=format_brut, condition=condition,
                   champs=nommer_champs(analyser_format(format_brut), noms, commentaire),
                   commentaire=commentaire)


TITRE = _g("%-100s", ["TITLE"])
LIGNE_SURFACES = _g(
    "%10d%10d%10d%10d%10d%10d%10d%10d%10d",
    ["secondaryentityids", "mainentityids", "type7_Istf", "Ithe", "Igap",
     "Iedge_Type19", "Ibag", "Idel7", "Icurv"],
    "# surf_IDs  surf_IDm      Istf      Ithe      Igap     Iedge      Ibag      Idel     Icurv",
)
LIGNE_GAP = _g("%20lg%20lg%20lg", ["GAPSCALE", "GAPMAX", "EDGE_SCALE_GAP"],
               "#          Fscalegap             Gap_max      Edge_scale_gap")
LIGNE_STFAC = _g(
    "%20lg%20lg%20lg%20lg%20lg", ["TYPE7_SCALE", "FRIC", "GAP", "TSTART", "TSTOP"],
    "#              Stfac                Fric              Gapmin              Tstart               Tstop",
)
LIGNE_BLANCS = _g(
    "%7s%1d%1d%1d%10s%10s%10d%20lg%20lg%20lg",
    ["_BLANK_", "Deactivate_X_BC", "Deactivate_Y_BC", "Deactivate_Z_BC", "_BLANK_",
     "_BLANK_", "INACTIV", "STIFF_DC", "FRIC_DC", "SORT_FACT"],
    "#      IBC                        Inacti                VISs                VISf              Bumult",
)
LIGNE_C = _g("%20lg%20lg%20lg%20lg%20lg", ["C1", "C2", "C3", "C4", "C5"],
             "#                 C1                  C2                  C3                  C4                  C5",
             "(Ifric > 0)")
TYPE19 = (TITRE, LIGNE_SURFACES, LIGNE_GAP, LIGNE_STFAC, LIGNE_BLANCS, LIGNE_C)

LISTE_IDS = ListeCellules(
    nom="ids", compteur="",
    champ=nommer_champs(analyser_format("%10d"), ["ids"], "")[0],
    largeur_ligne=100,
)


def catalogue(type19=TYPE19, listes_surf=(LISTE_IDS,)) -> Catalogue:
    """Catalogue minimal : TYPE19, deux surfaces, un groupe de nœuds."""
    cat = Catalogue(version="radioss2026", racine=None)
    for cle, famille, alias, gabarits, listes in (
        ("INTER_TYPE19", "INTER", ("TYPE19", "INTER_TYPE19"), type19, ()),
        ("SURF_EXT", "SETS", ("EXT", "SURF_PART_EXT"), (TITRE,), listes_surf),
        ("SURF_ALL", "SETS", ("ALL", "SURF_PART_ALL"), (TITRE,), listes_surf),
        ("GRNOD", "SETS", ("GRNOD", "GRNOD_PART"), (TITRE,), (LISTE_IDS,)),
    ):
        carte = Carte(cle=cle, alias=alias, famille=famille, gabarits=gabarits,
                      listes=listes, complete=False)
        cat.cartes[cle] = carte
        for a in alias:
            cat._par_alias.setdefault(a, carte)
            cat._par_famille[(famille, a)] = carte
    return cat


@pytest.fixture(scope="module")
def unites() -> dict:
    """Table des unités du schéma des matériaux LIVRÉ."""
    return rad_materiaux.charger_schema().unites


MG_MM_S = systeme("Mg", "mm", "s", origine="essai")
KG_M_S = systeme("kg", "m", "s", origine="essai")

G_PROJ = "projectile:/SURF/PART/EXT"
G_CIBLE = "cible:/SURF/PART/ALL"


def _ligne(gabarit: Gabarit, **sources) -> rk.LigneContact:
    """Ligne de recette : sources données par nom de champ, le reste vide."""
    noms = tuple(c.nom for c in gabarit.champs)
    return rk.LigneContact(format=gabarit.format, champs=noms,
                           sources=[sources.get(n, "") for n in noms])


def _interface(nom: str, esclave: str, maitre: str = "") -> rk.InterfaceContact:
    return rk.InterfaceContact(nom=nom, mot_cle="/INTER/TYPE19", lignes=[
        _ligne(TITRE, TITLE="@titre"),
        _ligne(LIGNE_SURFACES, secondaryentityids=f"@groupe:{esclave}",
               mainentityids=f"@groupe:{maitre}" if maitre else "",
               type7_Istf="@parametre:istf", Idel7="=2"),
        _ligne(LIGNE_STFAC, FRIC="@parametre:frottement", GAP="@parametre:gap_mini"),
    ])


def balistique() -> rk.Contact:
    """Recette de l'utilisateur : trois TYPE19, deux surfaces. Valeurs fictives."""
    return rk.Contact(
        nom="Balistique",
        categorie="balistique",
        version_radioss="radioss2026",
        roles=[rk.Role("projectile", "Projectile"), rk.Role("cible", "Cible")],
        parametres=[
            rk.ParametreContact("frottement", "Frottement", "-", "reel", 0.15),
            rk.ParametreContact("gap_mini", "Gap minimal", "mm", "reel", 0.1),
            rk.ParametreContact("istf", "Istf", "-", "entier", 4),
        ],
        groupes=[rk.GroupeContact("projectile", "/SURF/PART/EXT"),
                 rk.GroupeContact("cible", "/SURF/PART/ALL")],
        interfaces=[
            _interface("Projectile / cible", G_PROJ, G_CIBLE),
            _interface("Auto-contact projectile", G_PROJ),
            _interface("Auto-contact cible", G_CIBLE),
        ],
    )


def affectation(contact=None, **valeurs) -> rk.Affectation:
    contact = contact or balistique()
    aff = rk.affectation_fictive(contact, 100, 1000, 200)
    aff.pieces = {"projectile": [1, 2], "cible": [3]}
    aff.valeurs = valeurs
    return aff


# =============================================================================
# Recette valide et composition
# =============================================================================

def test_recette_balistique_sans_probleme(unites):
    assert rk.problemes(balistique(), catalogue(), unites) == []


def test_composition_balistique(unites):
    """Deux surfaces puis trois interfaces, identifiants à partir des bases."""
    texte = rk.composer(balistique(), catalogue(), MG_MM_S, unites, affectation())
    lignes = texte.splitlines()
    mots_cles = [l for l in lignes if l.startswith("/")]
    assert mots_cles == ["/SURF/PART/EXT/101", "/SURF/PART/ALL/102",
                         "/INTER/TYPE19/201", "/INTER/TYPE19/202", "/INTER/TYPE19/203"]
    # Liste des pièces, à droite dans des colonnes de dix.
    assert lignes[2] == "         1         2"
    assert "Balistique - Projectile (SURF/PART/EXT)" in lignes[1]


def test_auto_contact_laisse_la_surface_maitre_vide(unites):
    """La recette dit « vide » : rien n'est écrit en colonnes 11 à 20 (S3)."""
    texte = rk.composer(balistique(), catalogue(), MG_MM_S, unites, affectation())
    bloc = texte.split("/INTER/TYPE19/202")[1]
    ligne_surfaces = [l for l in bloc.splitlines() if l and not l.startswith("#")][1]
    assert ligne_surfaces[0:10] == "       101"
    assert ligne_surfaces[10:20] == " " * 10
    assert ligne_surfaces[20:30] == "         4"          # Istf, paramètre entier
    assert ligne_surfaces[70:80] == "         2"          # Idel, valeur fixe


def test_frottement_dans_la_bonne_ligne_k2(unites):
    """K2 : la ligne Stfac…Tstop et la ligne C1…C5 ont le même format.

    Le frottement doit aller en colonnes 21 à 40 de la ligne précédée de
    l'en-tête « Stfac », et la ligne C1…C5 ne doit pas être écrite du tout.
    """
    texte = rk.composer(balistique(), catalogue(), MG_MM_S, unites, affectation())
    lignes = texte.split("/INTER/TYPE19/201")[1].splitlines()
    indice = next(i for i, l in enumerate(lignes) if "Stfac" in l)
    assert lignes[indice + 1][20:40].strip() == "0.15"
    assert not any("C1" in l for l in lignes)


def test_conversion_du_gap_vers_le_deck(unites):
    """0.1 mm devient 0.0001 dans un deck en mètres."""
    texte = rk.composer(balistique(), catalogue(), KG_M_S, unites, affectation())
    lignes = texte.split("/INTER/TYPE19/201")[1].splitlines()
    indice = next(i for i, l in enumerate(lignes) if "Stfac" in l)
    assert lignes[indice + 1][40:60].strip() == "0.0001"


def test_valeur_saisie_remplace_le_defaut(unites):
    texte = rk.composer(balistique(), catalogue(), MG_MM_S, unites,
                        affectation(frottement=0.3))
    assert "0.3" in texte and "0.15" not in texte


def test_parametre_sans_valeur_reste_blanc_et_est_signale(unites):
    """Pas de défaut, pas de saisie : champ blanc (S3), et `manquants` le dit."""
    contact = balistique()
    contact.parametres[0].defaut = None
    aff = affectation(contact)
    assert rk.manquants(contact, aff) == ["Frottement"]
    texte = rk.composer(contact, catalogue(), MG_MM_S, unites, aff)
    lignes = texte.split("/INTER/TYPE19/201")[1].splitlines()
    indice = next(i for i, l in enumerate(lignes) if "Stfac" in l)
    assert lignes[indice + 1][20:40] == " " * 20


def test_sans_commentaires(unites):
    contact = balistique()
    contact.avec_commentaires = False
    texte = rk.composer(contact, catalogue(), MG_MM_S, unites, affectation())
    assert not any(l.startswith("#") for l in texte.splitlines())


def test_plus_de_dix_pieces_passent_a_la_ligne(unites):
    """Cas limite : onze pièces, dix par ligne (C11), la onzième seule."""
    aff = affectation()
    # Pièces 11 à 21 : la pièce 3 est déjà côté cible (K11, 0.3).
    aff.pieces["projectile"] = list(range(11, 22))
    texte = rk.composer(balistique(), catalogue(), MG_MM_S, unites, aff)
    lignes = texte.splitlines()
    assert len(lignes[2]) == 100 and lignes[3] == "        21"


# =============================================================================
# Refus (K2, K3, K6, K7, K8)
# =============================================================================

def test_ligne_disparue_du_catalogue_refusee(unites):
    """K2 : un champ renommé dans une nouvelle version, et la recette est refusée."""
    renomme = _g("%20lg%20lg%20lg%20lg%20lg", ["STFAC", "FRIC", "GAP", "TSTART", "TSTOP"])
    cat = catalogue(type19=(TITRE, LIGNE_SURFACES, renomme, LIGNE_C))
    motifs = rk.problemes(balistique(), cat, unites)
    assert any("n'existe plus" in m for m in motifs)
    with pytest.raises(rk.ErreurContacts, match="inutilisable"):
        rk.composer(balistique(), cat, MG_MM_S, unites, affectation())


def test_valeur_fixe_refusee_dans_un_champ_reel(unites):
    """K3 : une valeur fixe serait écrite sans conversion d'unité."""
    contact = balistique()
    contact.interfaces[0].lignes[2].sources[2] = "=0"        # GAP, réel
    motifs = rk.controler_catalogue(contact, catalogue())
    assert any("K3" in m for m in motifs)


def test_valeur_fixe_non_entiere_refusee(unites):
    contact = balistique()
    contact.interfaces[0].lignes[1].sources[7] = "=deux"
    assert any("entier" in m for m in rk.controler_structure(contact, unites))


def test_parametre_reel_refuse_dans_un_champ_entier(unites):
    contact = balistique()
    contact.interfaces[0].lignes[1].sources[2] = "@parametre:frottement"
    assert any("réel" in m for m in rk.controler_catalogue(contact, catalogue()))


def test_parametre_entier_avec_unite_refuse(unites):
    """Un entier n'est jamais converti : il doit être sans dimension."""
    contact = balistique()
    contact.parametres[2].unite = "mm"
    assert any("sans dimension" in m for m in rk.controler_structure(contact, unites))


def test_colonnes_reservees_restent_vides(unites):
    contact = balistique()
    contact.interfaces[0].lignes.append(_ligne(LIGNE_BLANCS))
    contact.interfaces[0].lignes[-1].sources[0] = "=1"
    assert any("réservées" in m for m in rk.controler_catalogue(contact, catalogue()))


def test_references_inexistantes(unites):
    contact = balistique()
    contact.interfaces[0].lignes[1].sources[0] = "@groupe:inconnu:/SURF/PART/EXT"
    contact.interfaces[0].lignes[2].sources[1] = "@parametre:absent"
    motifs = rk.controler_structure(contact, unites)
    assert any("groupe" in m for m in motifs) and any("absent" in m for m in motifs)


def test_groupe_en_double_refuse_k6(unites):
    contact = balistique()
    contact.groupes.append(rk.GroupeContact("projectile", "/surf/part/ext"))
    assert any("K6" in m for m in rk.controler_structure(contact, unites))


def test_mot_cle_avec_identifiant_refuse_k7(unites):
    contact = balistique()
    contact.interfaces[0].mot_cle = "/INTER/TYPE19/201"
    assert any("K7" in m for m in rk.controler_structure(contact, unites))


def test_groupe_sans_liste_refuse(unites):
    """Une carte de groupe sans liste d'identifiants ne peut pas recevoir de pièce."""
    motifs = rk.problemes(balistique(), catalogue(listes_surf=()), unites)
    assert any("liste" in m for m in motifs)


def test_role_sans_piece_refuse_k8(unites):
    aff = affectation()
    aff.pieces["cible"] = []
    with pytest.raises(rk.ErreurContacts, match="Cible"):
        rk.composer(balistique(), catalogue(), MG_MM_S, unites, aff)


def test_nom_trop_long_pour_le_titre_refuse(unites):
    """S1 : le titre n'est jamais tronqué, la composition échoue en le disant."""
    contact = balistique()
    contact.nom = "B" * 95
    with pytest.raises(rk.ErreurContacts, match="TITLE"):
        rk.composer(contact, catalogue(), MG_MM_S, unites, affectation(contact))


def test_nom_hors_latin1_refuse(unites):
    contact = balistique()
    contact.nom = "Contact ≥ 2"
    assert any("latin-1" in m for m in rk.controler_structure(contact, unites))


def test_recette_sans_interface_refusee(unites):
    contact = balistique()
    contact.interfaces = []
    assert any("aucune interface" in m for m in rk.controler_structure(contact, unites))


# =============================================================================
# Cartes du catalogue
# =============================================================================

def test_carte_de_prefere_l_alias_complet():
    """/SURF/PART/EXT doit donner SURF_EXT, pas la première carte « SURF_PART »."""
    cat = catalogue()
    autre = Carte(cle="SURF", alias=("SURF", "SURF_PART"), famille="SETS", gabarits=(TITRE,))
    cat.cartes["SURF"] = autre
    cat._par_alias["SURF_PART"] = autre
    assert rk.carte_de(cat, "/SURF/PART/EXT").cle == "SURF_EXT"
    assert rk.carte_de(cat, "/SURF/PART").cle == "SURF"


def test_lignes_par_defaut_posent_le_titre():
    lignes, _ = rk.lignes_par_defaut(catalogue().par_alias("TYPE19"))
    assert lignes[0].sources == ["@titre"]
    assert all(s == "" for l in lignes[1:] for s in l.sources)
    assert len(lignes) == len(TYPE19)


def test_normaliser_mot_cle():
    assert rk.normaliser_mot_cle(" surf/part/ext/ ") == "/SURF/PART/EXT"
    assert rk.normaliser_mot_cle("") == ""


# =============================================================================
# Recensement et identifiants (K5, K9)
# =============================================================================

DECK = (
    "/BEGIN\n"
    "/PART/12\n"
    "# titre\n"
    "Noyau acier\n"
    "         1         1\n"
    "/PART/13\n"
    "/PART/14   \n"
    "Chemise\n"
    "/SURF/PART/EXT/101\n"
    "surface existante\n"
    "/SURF/SEG/102\n"
    "/INTER/TYPE7/201\n"
    "/GRNOD/NODE/1001\n"
)


def test_recenser_pieces():
    recensement = rk.recenser(DECK)
    assert [(p.id, p.titre, p.ligne) for p in recensement.pieces] == [
        (12, "Noyau acier", 2), (13, "", 6), (14, "Chemise", 7)]


def test_recenser_ids_toutes_variantes():
    """/SURF/PART/EXT et /SURF/SEG partagent la numérotation des surfaces."""
    ids = rk.recenser(DECK).ids
    assert ids == {"SURF": {101, 102}, "GRNOD": {1001}, "GRBRIC": set(), "INTER": {201}}


def test_recenser_texte_vide():
    recensement = rk.recenser("")
    assert recensement.pieces == [] and all(not v for v in recensement.ids.values())


def test_premier_libre_strictement_au_dessus_de_la_base():
    assert rk.premier_libre(set(), 100) == 101
    assert rk.premier_libre({101, 102, 104}, 100) == 103     # le trou est repris
    assert rk.premier_libre({5, 50}, 100) == 101             # sous la base : ignoré


def test_attribuer_saute_les_ids_du_deck():
    attribution = rk.attribuer_ids(balistique(), rk.recenser(DECK), 100, 1000, 200)
    assert attribution.groupes == {G_PROJ: 103, G_CIBLE: 104}
    assert list(attribution.interfaces.values()) == [202, 203, 204]


def test_conflits_detectes():
    recensement = rk.recenser(DECK)
    attribution = rk.attribuer_ids(balistique(), recensement, 100, 1000, 200)
    assert rk.conflits(balistique(), attribution, recensement) == []
    attribution.groupes[G_CIBLE] = 101                       # pris dans le deck
    attribution.interfaces["Auto-contact cible"] = 202       # doublon interne
    motifs = rk.conflits(balistique(), attribution, recensement)
    assert len(motifs) == 2
    assert any("déjà pris" in m for m in motifs) and any("déjà attribué" in m for m in motifs)


# =============================================================================
# Lecture et écriture (K1, K4)
# =============================================================================

def test_aller_retour_json(tmp_path):
    chemin = tmp_path / "rad_contacts.json"
    rk.enregistrer(rk.Bibliotheque(contacts=[balistique()]), chemin)
    bibliotheque, avertissement = rk.charger(chemin)
    assert avertissement == ""
    assert bibliotheque.contacts == [balistique()]


def test_fichier_absent_donne_une_bibliotheque_vide(tmp_path):
    bibliotheque, avertissement = rk.charger(tmp_path / "absent.json")
    assert bibliotheque.contacts == [] and not bibliotheque.lecture_seule
    assert avertissement == ""


def test_fichier_illisible_en_lecture_seule_et_jamais_ecrase(tmp_path):
    """K4 : un fichier réparable ne doit pas être remplacé par une liste vide."""
    chemin = tmp_path / "rad_contacts.json"
    chemin.write_text("{ pas du json", encoding="utf-8")
    bibliotheque, avertissement = rk.charger(chemin)
    assert bibliotheque.lecture_seule and "lecture seule" in avertissement
    with pytest.raises(rk.ErreurContacts, match="illisible"):
        rk.enregistrer(bibliotheque, chemin)
    assert chemin.read_text(encoding="utf-8") == "{ pas du json"


def test_contacts_qui_n_est_pas_une_liste_en_lecture_seule(tmp_path):
    """Cas limite (0.2) : « contacts » d'un autre type rend le fichier illisible."""
    chemin = tmp_path / "rad_contacts.json"
    chemin.write_text(json.dumps({"format": 1, "contacts": {"nom": "x"}}), encoding="utf-8")
    bibliotheque, avertissement = rk.charger(chemin)
    assert bibliotheque.lecture_seule and "liste" in avertissement


def test_recette_illisible_conservee_brute(tmp_path):
    """K4 : une entrée abîmée est réécrite telle quelle, les autres sont lues."""
    chemin = tmp_path / "rad_contacts.json"
    abimee = {"sans_nom": True, "note": "à réparer"}
    contenu = {"format": 1, "contacts": [abimee]}
    chemin.write_text(json.dumps(contenu), encoding="utf-8")
    bibliotheque, avertissement = rk.charger(chemin)
    assert "1 recette" in avertissement and bibliotheque.contacts == []
    bibliotheque.contacts.append(balistique())
    rk.enregistrer(bibliotheque, chemin)
    relu = json.loads(chemin.read_text(encoding="utf-8"))
    assert abimee in relu["contacts"] and len(relu["contacts"]) == 2


def test_enregistrement_atomique_sans_residu(tmp_path):
    chemin = tmp_path / "rad_contacts.json"
    rk.enregistrer(rk.Bibliotheque(contacts=[balistique()]), chemin)
    assert [p.name for p in tmp_path.iterdir()] == ["rad_contacts.json"]


def test_ajouter_remplace_et_renomme():
    contacts = [balistique()]
    copie = copy.deepcopy(balistique())
    copie.nom = "Balistique v2"
    contacts = rk.ajouter(contacts, copie, ancien_nom="Balistique")
    assert [c.nom for c in contacts] == ["Balistique v2"]
    assert rk.retirer(contacts, "Balistique v2") == []


# =============================================================================
# Échange : export (K1, 0.2)
# =============================================================================

def _autre(nom: str) -> rk.Contact:
    """Recette balistique sous un autre nom."""
    contact = balistique()
    contact.nom = nom
    return contact


def test_export_puis_lecture_aller_retour(tmp_path):
    """Ce qui est exporté se relit à l'identique, dans le format de la bibliothèque."""
    chemin = tmp_path / "echange.json"
    rk.exporter([balistique(), _autre("Plaque")], chemin,
                chemin_bibliotheque=tmp_path / "rad_contacts.json")
    contenu = json.loads(chemin.read_text(encoding="utf-8"))
    assert contenu["format"] == rk.FORMAT_BIBLIOTHEQUE
    echange = rk.lire_echange(chemin)
    assert echange.contacts == [balistique(), _autre("Plaque")]
    assert echange.illisibles == 0 and echange.avertissement == ""


def test_export_refuse_sur_la_bibliotheque(tmp_path):
    """K1 : exporter sur rad_contacts.json la remplacerait par un extrait."""
    bibliotheque = tmp_path / "rad_contacts.json"
    rk.enregistrer(rk.Bibliotheque(contacts=[balistique(), _autre("Plaque")]), bibliotheque)
    avant = bibliotheque.read_bytes()
    with pytest.raises(rk.ErreurContacts, match="bibliothèque"):
        rk.exporter([balistique()], bibliotheque, chemin_bibliotheque=bibliotheque)
    assert bibliotheque.read_bytes() == avant


def test_export_refuse_sur_la_bibliotheque_ecrite_autrement(tmp_path):
    """Cas limite : même fichier, chemin écrit avec « .. » et une autre casse."""
    bibliotheque = tmp_path / "Rad_Contacts.json"
    rk.enregistrer(rk.Bibliotheque(contacts=[balistique()]), bibliotheque)
    detour = tmp_path / "sous" / ".." / "rad_contacts.JSON"
    (tmp_path / "sous").mkdir()
    with pytest.raises(rk.ErreurContacts, match="bibliothèque"):
        rk.exporter([balistique()], detour, chemin_bibliotheque=bibliotheque)


def test_est_la_bibliotheque(tmp_path):
    """Le chemin par défaut est toujours protégé, même sans bibliothèque donnée."""
    assert rk.est_la_bibliotheque(rk.chemin_par_defaut())
    assert rk.est_la_bibliotheque(tmp_path / "x.json", tmp_path / "X.JSON")
    assert not rk.est_la_bibliotheque(tmp_path / "e.json", tmp_path / "rad_contacts.json")


def test_export_selection_vide_refusee(tmp_path):
    with pytest.raises(rk.ErreurContacts, match="Aucune recette"):
        rk.exporter([], tmp_path / "vide.json")
    assert not (tmp_path / "vide.json").exists()


def test_export_remplace_un_ancien_export_sans_residu(tmp_path):
    """Un fichier d'export existant est remplacé (la boîte a confirmé), atomiquement."""
    chemin = tmp_path / "echange.json"
    chemin.write_text("ancien", encoding="utf-8")
    rk.exporter([balistique()], chemin)
    assert rk.lire_echange(chemin).contacts == [balistique()]
    assert [p.name for p in tmp_path.iterdir()] == ["echange.json"]


def test_export_d_une_recette_en_defaut(tmp_path, unites):
    """K10 : une recette incomplète s'exporte, pour être corrigée ailleurs."""
    contact = balistique()
    contact.interfaces = []
    assert rk.problemes(contact, catalogue(), unites)
    rk.exporter([contact], tmp_path / "e.json")
    assert rk.lire_echange(tmp_path / "e.json").contacts == [contact]


# =============================================================================
# Échange : lecture d'un fichier à importer (K10, 0.2)
# =============================================================================

def test_la_bibliotheque_s_importe_comme_un_echange(tmp_path):
    """Même format : la bibliothèque d'un autre poste s'importe telle quelle."""
    chemin = tmp_path / "rad_contacts.json"
    rk.enregistrer(rk.Bibliotheque(contacts=[balistique()]), chemin)
    assert rk.lire_echange(chemin).contacts == [balistique()]


def test_lecture_ne_modifie_pas_la_source(tmp_path):
    """K10 : le fichier importé est seulement lu."""
    chemin = tmp_path / "e.json"
    chemin.write_text(json.dumps({"format": 1, "contacts": [{"x": 1}]}), encoding="utf-8")
    avant = chemin.read_bytes()
    rk.lire_echange(chemin)
    assert chemin.read_bytes() == avant


def test_lecture_compte_les_recettes_illisibles(tmp_path):
    chemin = tmp_path / "e.json"
    brut = {"format": 1, "contacts": [rk._contact_vers_json(balistique()),
                                      {"sans_nom": True}, "pas un objet"]}
    chemin.write_text(json.dumps(brut), encoding="utf-8")
    echange = rk.lire_echange(chemin)
    assert echange.contacts == [balistique()] and echange.illisibles == 2
    assert "2 recette(s) illisible(s)" in echange.avertissement


def test_lecture_format_plus_recent_avertit(tmp_path):
    chemin = tmp_path / "e.json"
    brut = {"format": 7, "contacts": [rk._contact_vers_json(balistique())]}
    chemin.write_text(json.dumps(brut), encoding="utf-8")
    echange = rk.lire_echange(chemin)
    assert echange.contacts == [balistique()] and "format 7" in echange.avertissement


@pytest.mark.parametrize("contenu, attendu", [
    ("{ pas du json", "JSON valide"),
    ("[1, 2]", "forme"),
    ('{"materiaux": []}', "forme"),
    ('{"contacts": 3}', "liste"),
])
def test_lecture_refuse_un_fichier_qui_n_est_pas_un_echange(tmp_path, contenu, attendu):
    chemin = tmp_path / "e.json"
    chemin.write_text(contenu, encoding="utf-8")
    with pytest.raises(rk.ErreurContacts, match=attendu):
        rk.lire_echange(chemin)


def test_lecture_fichier_absent(tmp_path):
    with pytest.raises(rk.ErreurContacts, match="impossible"):
        rk.lire_echange(tmp_path / "absent.json")


# =============================================================================
# Échange : plan et fusion d'import (K10, 0.2)
# =============================================================================

def test_nom_importe():
    assert rk.nom_importe("A", {"A"}) == "A (importé)"
    assert rk.nom_importe("A", {"A", "A (importé)"}) == "A (importé 2)"
    assert rk.nom_importe("A", {"A", "A (importé)", "A (importé 2)"}) == "A (importé 3)"


def test_plan_par_defaut_n_ecrase_rien():
    """K10 : nom libre -> ajouter ; nom pris ou doublon du fichier -> renommer."""
    lignes = rk.planifier_import(
        [balistique()],
        [_autre("Plaque"), balistique(), _autre("Plaque")],
    )
    assert [(l.etat, l.action) for l in lignes] == [
        (rk.ETAT_NOUVELLE, rk.IMPORT_AJOUTER),
        (rk.ETAT_NOM_PRIS, rk.IMPORT_RENOMMER),
        (rk.ETAT_DOUBLON, rk.IMPORT_RENOMMER),
    ]
    assert all(l.action != rk.IMPORT_REMPLACER for l in lignes)


def test_appliquer_le_plan_par_defaut():
    existants = [balistique()]
    lignes = rk.planifier_import(existants, [_autre("Plaque"), balistique(), _autre("Plaque")])
    resultat = rk.appliquer_import(existants, lignes)
    assert [c.nom for c in resultat.contacts] == [
        "Balistique", "Balistique (importé)", "Plaque", "Plaque (importé)"]
    assert resultat.renommees == [("Balistique", "Balistique (importé)"),
                                  ("Plaque", "Plaque (importé)")]
    assert resultat.ajoutees == ["Plaque", "Balistique (importé)", "Plaque (importé)"]


def test_deux_renommees_du_meme_nom_restent_distinctes():
    """Cas limite : « (importé) » déjà pris par la première, la seconde a « 2 »."""
    existants = [balistique()]
    lignes = rk.planifier_import(existants, [balistique(), balistique()])
    resultat = rk.appliquer_import(existants, lignes)
    # Ordre des renommages = ordre du fichier ; la liste finale, elle, est triée
    # (« (importé 2) » avant « (importé) » : l'espace se classe avant « ) »).
    assert resultat.renommees == [("Balistique", "Balistique (importé)"),
                                  ("Balistique", "Balistique (importé 2)")]
    assert sorted(c.nom for c in resultat.contacts) == sorted(
        ["Balistique", "Balistique (importé)", "Balistique (importé 2)"])


def test_remplacement_explicite():
    existants = [balistique(), _autre("Plaque")]
    arrivee = balistique()
    arrivee.categorie = "nouvelle version"
    lignes = rk.planifier_import(existants, [arrivee])
    lignes[0].action = rk.IMPORT_REMPLACER
    resultat = rk.appliquer_import(existants, lignes)
    assert [c.nom for c in resultat.contacts] == ["Balistique", "Plaque"]
    assert resultat.contacts[0].categorie == "nouvelle version"
    assert resultat.remplacees == ["Balistique"]


def test_ignorer():
    lignes = rk.planifier_import([], [_autre("Plaque")])
    lignes[0].action = rk.IMPORT_IGNORER
    resultat = rk.appliquer_import([], lignes)
    assert resultat.contacts == [] and resultat.ignorees == 1


def test_la_liste_existante_n_est_pas_modifiee():
    existants = [balistique()]
    lignes = rk.planifier_import(existants, [balistique()])
    lignes[0].action = rk.IMPORT_REMPLACER
    rk.appliquer_import(existants, lignes)
    assert existants == [balistique()]


def test_les_recettes_importees_sont_des_copies():
    """Modifier une recette importée ne touche pas le plan (ni le fichier lu)."""
    arrivee = _autre("Plaque")
    lignes = rk.planifier_import([], [arrivee])
    resultat = rk.appliquer_import([], lignes)
    resultat.contacts[0].roles.clear()
    assert len(arrivee.roles) == 2


def test_ajout_sous_un_nom_pris_refuse():
    """Appelant fautif : AJOUTER malgré un nom pris n'est jamais exécuté."""
    lignes = rk.planifier_import([balistique()], [balistique()])
    lignes[0].action = rk.IMPORT_AJOUTER
    with pytest.raises(rk.ErreurContacts, match="déjà pris"):
        rk.appliquer_import([balistique()], lignes)


def test_remplacer_une_recette_absente_refuse():
    lignes = rk.planifier_import([], [_autre("Plaque")])
    lignes[0].action = rk.IMPORT_REMPLACER
    with pytest.raises(rk.ErreurContacts, match="aucune recette"):
        rk.appliquer_import([], lignes)


def test_remplacer_deux_fois_la_meme_refuse():
    """Cas limite : deux recettes du fichier ne remplacent pas la même existante."""
    existants = [balistique()]
    lignes = rk.planifier_import(existants, [balistique(), balistique()])
    for ligne in lignes:
        ligne.action = rk.IMPORT_REMPLACER
    with pytest.raises(rk.ErreurContacts, match="déjà été remplacée"):
        rk.appliquer_import(existants, lignes)


def test_action_inconnue_refusee():
    lignes = rk.planifier_import([], [_autre("Plaque")])
    lignes[0].action = "fusionner"
    with pytest.raises(rk.ErreurContacts, match="inconnue"):
        rk.appliquer_import([], lignes)


def test_recette_en_defaut_importee(unites):
    """K10 : importée quand même ; elle se corrige dans l'éditeur."""
    contact = _autre("Incomplète")
    contact.interfaces = []
    resultat = rk.appliquer_import([], rk.planifier_import([], [contact]))
    assert [c.nom for c in resultat.contacts] == ["Incomplète"]
    assert rk.problemes(resultat.contacts[0], catalogue(), unites)


# =============================================================================
# Contrôle sur le catalogue réel de la machine (ignoré s'il est absent)
# =============================================================================

def test_recette_balistique_sur_le_catalogue_reel(unites):
    """Compose la recette sur les vrais .cfg installés.

    Détecte ce que les gabarits recopiés à la main ne peuvent pas détecter :
    un champ de TYPE19 renommé, une liste de surface qui ne serait plus décrite.
    """
    from radcoeur.rad_cartes import charger_catalogue
    from radcoeur.rad_config import charger as charger_reglages
    try:
        reglages = charger_reglages()
    except Exception:                                  # noqa: BLE001
        pytest.skip("rad_config.ini non chargeable ici")
    if not reglages.cfg_radioss.is_dir():
        pytest.skip("installation OpenRADIOSS absente")
    cat = charger_catalogue(reglages.cfg_radioss, reglages.version_radioss,
                            reglages.chaine_versions)
    assert rk.problemes(balistique(), cat, unites) == []
    texte = rk.composer(balistique(), cat, MG_MM_S, unites, affectation())
    assert texte.count("/INTER/TYPE19/") == 3


# =============================================================================
# Recensement en une passe (K9, 0.3)
# =============================================================================

def _recenser_reference(texte: str):
    """Référence lente et évidente : chaque ligne examinée une par une.

    Sert d'oracle : la version rapide doit rendre exactement la même chose.
    """
    ids = {f: set() for f in rk.FAMILLES_IDS}
    pieces = []
    lignes = texte.split("\n")
    for numero, ligne in enumerate(lignes, 1):
        for famille in rk.FAMILLES_IDS:
            m = re.match(rf"/{famille}(?:/[A-Za-z_][A-Za-z0-9_]*)*/(\d+)", ligne, re.I)
            if m:
                ids[famille].add(int(m.group(1)))
        m = re.fullmatch(r"/PART/(\d+)[ \t]*\r?", ligne, re.I)
        if m:
            titre = ""
            for suivante in lignes[numero:]:
                suivante = suivante.rstrip("\r")
                if suivante.startswith(("#", "$")):
                    continue
                titre = "" if suivante.startswith("/") else suivante.strip()
                break
            pieces.append((int(m.group(1)), titre, numero))
    return ids, pieces


DECK_VARIE = (
    "/PART/1\n"                      # première ligne du texte : pas de « \n » avant
    "Noyau\n"
    "  /PART/99\n"                   # indenté : pas un mot-clé
    "/part/7   \r\n"                # minuscules, espaces et CR tolérés
    "# commentaire\n"
    "$ autre commentaire\n"
    "Chemise   \n"
    "/SURF/SEG/5\n"
    "/surf/part/ext/6\n"
    "/INTER/TYPE19/300\n"
    "/GRNOD/NODE/8\n"
    "/PARTIE/4\n"                    # n'est pas /PART
    "/PART/12/13\n"                  # sous-segment : pas une pièce
    "/PART/14"                        # dernière ligne, sans saut final
)


@pytest.mark.parametrize("texte", [DECK, DECK_VARIE, "", "/PART/3", "\n\n/INTER/TYPE7/2\n"])
def test_recensement_identique_a_la_reference(texte):
    r = rk.recenser(texte)
    ids, pieces = _recenser_reference(texte)
    assert r.ids == ids
    assert [(p.id, p.titre, p.ligne) for p in r.pieces] == pieces


def test_recensement_deck_varie():
    """Cas limites lisibles : première ligne, casse, CR, dernière ligne."""
    r = rk.recenser(DECK_VARIE)
    assert [(p.id, p.titre, p.ligne) for p in r.pieces] == [
        (1, "Noyau", 1), (7, "Chemise", 4), (14, "", 14)]
    assert r.ids == {"SURF": {5, 6}, "GRNOD": {8}, "GRBRIC": set(), "INTER": {300}}


def test_recensement_rapide_sur_un_gros_texte():
    """K9 : 300 000 lignes de nœuds, pas une boucle Python par ligne.

    Seuil large (1 s) pour ne pas dépendre de la machine ; la version 0.2
    mettait environ quatre fois le temps de la recherche littérale.
    """
    import time
    noeuds = "".join(f"{i:>10}{0.5 * i:>20}{0.0:>20}{1.0:>20}\n" for i in range(300_000))
    texte = "/PART/1\nA\n/NODE\n" + noeuds + "/PART/2\nB\n"
    debut = time.perf_counter()
    r = rk.recenser(texte)
    assert time.perf_counter() - debut < 1.0
    assert [(p.id, p.ligne) for p in r.pieces] == [(1, 1), (2, 300_004)]


# =============================================================================
# Affectation des pièces (K8, K11, 0.3)
# =============================================================================

def test_affectation_correcte_sans_motif():
    assert rk.controler_affectation(balistique(), affectation()) == []


def test_piece_dans_deux_roles_refusee(unites):
    aff = affectation()
    aff.pieces["cible"] = [3, 2]
    motifs = rk.controler_affectation(balistique(), aff)
    assert len(motifs) == 1 and "pièce 2" in motifs[0] and "Projectile" in motifs[0]
    with pytest.raises(rk.ErreurContacts, match="K11"):
        rk.composer(balistique(), catalogue(), MG_MM_S, unites, aff)


def test_piece_deux_fois_dans_un_role_refusee():
    aff = affectation()
    aff.pieces["projectile"] = [1, 1]
    assert "deux fois au rôle « Projectile »" in rk.controler_affectation(balistique(), aff)[0]


def test_tous_les_motifs_en_une_fois():
    """L'assistant doit pouvoir tout dire d'un coup : rôle vide ET pièce partagée."""
    contact = balistique()
    contact.roles.append(rk.Role("arbitre", "Arbitre"))
    contact.groupes.append(rk.GroupeContact("arbitre", "/SURF/PART/EXT"))
    aff = affectation()
    aff.pieces["cible"] = [1]
    motifs = rk.controler_affectation(contact, aff)
    assert any("Arbitre" in m for m in motifs) and any("K11" in m for m in motifs)


def test_role_sans_groupe_peut_rester_vide():
    """Cas limite : un rôle que rien n'utilise n'exige pas de pièce."""
    contact = balistique()
    contact.roles.append(rk.Role("spectateur", "Spectateur"))
    assert rk.controler_affectation(contact, affectation()) == []


def test_parametre_entier_non_entier_refuse():
    aff = affectation(istf=2.5)
    assert "entier" in rk.controler_affectation(balistique(), aff)[0]
    assert rk.controler_affectation(balistique(), affectation(istf=3.0)) == []



# =============================================================================
# Groupes existants (K13) et recette proposée (K14) — M6
# =============================================================================

def test_groupe_existant_cite_sans_etre_recompose(unites):
    contact, cat = balistique(), catalogue()
    recensement = rk.recenser("/SURF/SEG/7\n")
    attribution = rk.attribuer_ids(contact, recensement, 100, 1000, 200, None, {G_CIBLE: 7})
    assert attribution.groupes[G_CIBLE] == 7 and attribution.groupes[G_PROJ] != 7
    assert rk.conflits(contact, attribution, recensement)
    assert not rk.conflits(contact, attribution, recensement, {G_CIBLE: 7})
    aff = rk.Affectation(pieces={"projectile": [1]}, attribution=attribution, existants={G_CIBLE: 7})
    texte = rk.composer(contact, cat, MG_MM_S, unites, aff)
    assert "/SURF/PART/ALL" not in texte and texte.count("/SURF/PART/EXT") == 1
    aff.pieces = {}
    with pytest.raises(rk.ErreurContacts):
        rk.composer(contact, cat, MG_MM_S, unites, aff)


def test_recette_proposee_depuis_les_colonnes(unites):
    cat = catalogue()
    contact, _ = rk.proposer_recette(cat, "/INTER/TYPE19", "Essai")
    assert [g.mot_cle for g in contact.groupes] == ["/SURF/PART/EXT"] * 2
    assert not rk.problemes(contact, cat, unites)
    aff = rk.affectation_fictive(contact, 100, 1000, 200)
    assert "/INTER/TYPE19/201" in rk.composer(contact, cat, MG_MM_S, unites, aff)


def test_recette_non_proposee_si_colonnes_illisibles():
    muette = _g("%10d%10d", ["un", "deux"], "#     a     b")
    with pytest.raises(rk.ErreurContacts, match="colonnes"):
        rk.proposer_recette(catalogue(type19=(TITRE, muette)), "/INTER/TYPE19", "Essai")
    with pytest.raises(rk.ErreurContacts, match="inconnu"):
        rk.proposer_recette(catalogue(), "/INTER/TYPE99", "Essai")
