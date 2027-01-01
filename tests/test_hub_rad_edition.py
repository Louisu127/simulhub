# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — tests/test_hub_rad_edition.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.9 (2026-12-25 : « bille » lue dans jeux_essai/) ; 1.8 (2026-12-20 : liaisons rigides /RBODY /RBE2 /RBE3, ED20) ;
          1.7 (2026-12-19 : /BRIC20 hors arbre) ;
          1.6 (2026-12-19 : lot 7, groupes et surfaces d'une sélection,
          ED17–ED19) ;
          1.5 (2026-12-19 : lot 7, conditions ED14–ED16) ;
          1.4 (2026-12-19 : inventaire par type, ED13) ;
          1.3 (2026-12-19 : empreinte d'une bibliothèque, RS5) ;
          1.2 (2026-12-18, lot 6c : contacts, ED11–ED12, RS 0.2) ;
          1.1 (2026-12-18, lot 6b : matériau de la bibliothèque,
          ED8–ED10, et radcoeur/rad_ressources RS1–RS3) ; 1.0 (lot 6a)
================================================================================

Tests de radcoeur/rad_edition.py (ED1–ED7) : changer le matériau ou la
propriété d'une pièce dans un starter .rad, aperçu, enregistrement protégé,
original dans `_inp2rad/`. Le starter du jeu d'essai (bille, 2 pièces,
2 /MAT, 2 /PROP) est copié dans un dossier temporaire : le jeu d'essai
n'est jamais modifié.
================================================================================
"""

from __future__ import annotations

import importlib.util
import os
import shutil
from pathlib import Path

import pytest

from radcoeur import rad_edition as ed
from radcoeur import rad_fichier

__version__ = "1.9"

RACINE = Path(__file__).resolve().parents[1]
BILLE = RACINE / "jeux_essai" / "bille" / "bille_0000.rad"

PETIT = """#RADIOSS STARTER
/BEGIN
petit
      2025         0
                  Mg                  mm                   s
                  Mg                  mm                   s
/MAT/ELAST/2
acier
#              RHO_I
             7.8e-09
/MAT/LAW2/7
alu
             2.7e-09
/PART/1
mur
#     prop       mat    subset
         1         2         0
/PART/2
libre
1, 2, 0
/PART/3
sans donnees
/PROP/SOLID/1
plein
/PROP/SHELL/4
coque
#include autre.inc
/END
/PART/9
apres la fin
         1         2
"""


@pytest.fixture
def petit(tmp_path):
    chemin = tmp_path / "petit_0000.rad"
    chemin.write_bytes(PETIT.replace("\n", "\r\n").encode("latin-1"))
    return chemin


@pytest.fixture
def bille(tmp_path):
    chemin = tmp_path / "bille_0000.rad"
    shutil.copy2(BILLE, chemin)
    return chemin


# --- lecture (ED2) -------------------------------------------------------------

def test_releve_pieces_materiaux_proprietes(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    assert sorted(modele.materiaux) == [2, 7]
    assert modele.materiaux[7].genre == "LAW2" and modele.materiaux[7].titre == "alu"
    assert sorted(modele.proprietes) == [1, 4]
    assert modele.proprietes[4].libelle() == "4 · SHELL · coque"
    piece = modele.pieces[1]
    assert (piece.titre, piece.propriete, piece.materiau, piece.modifiable) == ("mur", 1, 2, True)
    # Après /END : ignoré, comme par le starter.
    assert 9 not in modele.pieces


def test_pieces_non_modifiables_avec_raison(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    assert not modele.pieces[2].modifiable and "virgules" in modele.pieces[2].raison
    assert not modele.pieces[3].modifiable and modele.pieces[3].raison
    with pytest.raises(ed.ErreurEdition, match="non modifiable"):
        modele.verifier(ed.Changement(2, "materiau", 7))


def test_bille_deux_pieces(bille):
    modele = ed.ModeleEditable.ouvrir(bille)
    assert {n: (p.propriete, p.materiau) for n, p in modele.pieces.items()} == {1: (1, 2), 2: (2, 1)}
    assert modele.materiaux[1].genre == "OGDEN"


# --- changements (ED1, ED3) ----------------------------------------------------------

def test_un_changement_un_champ(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    attente = modele.ajouter([], ed.Changement(1, "materiau", 7))
    assert modele.apercu(attente) == [(17, "         1         2         0",
                                       "         1         7         0")]
    attente = modele.ajouter(attente, ed.Changement(1, "propriete", 4))
    assert modele.apercu(attente)[0][2] == "         4         7         0"


def test_ajouter_remplace_puis_retire(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    attente = modele.ajouter([], ed.Changement(1, "materiau", 7))
    attente = modele.ajouter(attente, ed.Changement(1, "materiau", 7))
    assert len(attente) == 1
    # Revenir à la valeur du fichier retire le changement.
    assert modele.ajouter(attente, ed.Changement(1, "materiau", 2)) == []


def test_identifiant_absent_refuse(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    with pytest.raises(ed.ErreurEdition, match="/MAT"):
        modele.ajouter([], ed.Changement(1, "materiau", 99))
    with pytest.raises(ed.ErreurEdition, match="/PROP"):
        modele.ajouter([], ed.Changement(1, "propriete", 2))


def test_remplacer_champ_ligne_courte():
    """Cas limite : une ligne plus courte que le champ est complétée."""
    assert ed.remplacer_champ("         1", 1, 12) == "         1        12"
    with pytest.raises(ed.ErreurEdition):
        ed.remplacer_champ("", 0, 12345678901)


# --- enregistrement (ED4, ED5, ED6) ----------------------------------------------------

def test_enregistrer_garde_le_reste_octet_pour_octet(petit):
    avant = petit.read_bytes()
    modele = ed.ModeleEditable.ouvrir(petit)
    sauvegarde = modele.enregistrer([ed.Changement(1, "materiau", 7)])
    apres = petit.read_bytes()
    assert apres == avant.replace(b"         1         2         0\r\n",
                                  b"         1         7         0\r\n")
    assert sauvegarde == petit.parent / "_radedit" / "petit_0000.rad.sauvegarde"
    assert sauvegarde.read_bytes() == avant
    # L'original est l'état d'avant la première modification.
    assert ed.chemin_original(petit).read_bytes() == avant
    assert modele.pieces[1].materiau == 7
    assert ed.etat_copie(petit) == ed.MODIFIEE


def test_conflit_si_le_fichier_a_change(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    petit.write_bytes(petit.read_bytes() + b"# ajout\r\n")
    with pytest.raises(ed.ErreurConflit):
        modele.enregistrer([ed.Changement(1, "materiau", 7)])
    assert not ed.chemin_original(petit).exists()
    assert not (petit.parent / "_radedit").exists()


def test_rien_a_enregistrer(petit):
    with pytest.raises(ed.ErreurEdition):
        ed.ModeleEditable.ouvrir(petit).enregistrer([])


def test_original_existant_jamais_remplace(petit):
    original = ed.chemin_original(petit)
    original.parent.mkdir()
    original.write_bytes(b"CONVERSION\r\n")
    ed.ModeleEditable.ouvrir(petit).enregistrer([ed.Changement(1, "materiau", 7)])
    assert original.read_bytes() == b"CONVERSION\r\n"


def test_etats_et_reprendre_l_original(petit):
    assert ed.etat_copie(petit) == ed.SANS_ORIGINAL
    ed.garder_original(petit)
    assert ed.etat_copie(petit) == ed.IDENTIQUE
    ed.ModeleEditable.ouvrir(petit).enregistrer([ed.Changement(1, "materiau", 7)])
    original = ed.chemin_original(petit)
    # Une reconversion dépose un original plus récent (lancer_inp2rad, code 4).
    original.write_bytes(original.read_bytes() + b"# nouvelle conversion\r\n")
    futur = petit.stat().st_mtime + 60
    os.utime(original, (futur, futur))
    assert ed.etat_copie(petit) == ed.CONVERSION_PLUS_RECENTE
    modifiee = petit.read_bytes()
    sauvegarde = ed.reprendre_original(petit)
    assert petit.read_bytes() == original.read_bytes()
    assert sauvegarde.read_bytes() == modifiee
    assert ed.etat_copie(petit) == ed.IDENTIQUE


def test_reprendre_sans_original_refuse(petit):
    with pytest.raises(ed.ErreurEdition):
        ed.reprendre_original(petit)


def test_bille_enregistree_puis_relue_par_le_maillage(bille):
    """La géométrie relue après écriture donne le nouveau matériau."""
    from vue3d import hub_maillage
    ed.ModeleEditable.ouvrir(bille).enregistrer([ed.Changement(1, "materiau", 1)])
    maillage = hub_maillage.lire_modele(bille)
    assert maillage.pieces[1].materiau == 1
    assert rad_fichier.aller_retour_identique(bille)


# =============================================================================
# 0.2 (lot 6b) : matériau de la bibliothèque (ED8–ED10)
# =============================================================================
# Les .cfg d'OpenRADIOSS ne sont pas dans le dépôt (licence) : le catalogue
# et le matériau d'essai viennent des tests de RadEdit, chargés sous un nom
# propre (importlib) pour ne pas dépendre de sys.path.

DOSSIER_RADEDIT = RACINE / "outils" / "RadEdit"


def _module_d_essai(nom: str):
    spec = importlib.util.spec_from_file_location(f"_essai_{nom}", DOSSIER_RADEDIT / f"{nom}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def essais():
    """(module test_rad_materiaux, catalogue avec /BEGIN et les lois)."""
    materiaux = _module_d_essai("test_rad_materiaux")
    unites = _module_d_essai("test_rad_unites")
    catalogue = materiaux.catalogue()
    carte = unites.catalogue_begin().cartes["BEGIN"]
    catalogue.cartes["BEGIN"] = carte
    catalogue._par_alias["BEGIN"] = carte
    catalogue._par_famille[("CARDS", "BEGIN")] = carte
    return materiaux, catalogue


def _ajout(modele, attente, essais, **options):
    materiaux, catalogue = essais
    return ed.composer_materiau(modele, attente, materiaux.SCHEMA, catalogue,
                                materiaux.acier(), "johnson_cook", **options)


def test_composer_materiau_ids_libres_et_unites_du_begin(petit, essais):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = _ajout(modele, [], essais)
    assert ajout.id_materiau == 8                       # au-dessus de /MAT/LAW2/7
    assert ajout.genre and ajout.nom == "S355 essai"
    assert ajout.texte.startswith("/MAT/")
    # Mg mm s : la masse volumique 7850 kg/m3 s'écrit 7.85e-09 (ED9).
    assert "7.85e-09" in ajout.texte.lower() or "7.85E-09" in ajout.texte


def test_ajout_insere_avant_end_et_affecte(petit, essais):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = _ajout(modele, [], essais)
    attente = modele.ajouter([], ajout)
    attente = modele.ajouter(attente, ed.Changement(1, "materiau", ajout.id_materiau))
    texte = modele.texte_modifie(attente)
    lignes = texte.split("\n")
    debut = lignes.index(ajout.texte.split("\n")[0])
    assert lignes[debut + len(ajout.texte.rstrip("\n").split("\n"))] == "/END"     # ED8
    apercu = modele.apercu(attente)
    assert apercu[0][1] is not None and apercu[0][2].endswith("         8         0")
    ajoutees = [ligne for ligne in apercu if ligne[1] is None]
    assert ajoutees[0] == (debut + 1, None, lignes[debut])
    modele.enregistrer(attente)
    relu = ed.ModeleEditable.ouvrir(petit)
    assert relu.pieces[1].materiau == 8 and 8 in relu.materiaux
    assert rad_fichier.aller_retour_identique(petit)
    assert b"\r\n" in petit.read_bytes() and b"\n/" not in petit.read_bytes().replace(b"\r\n", b"")


def test_second_ajout_prend_les_ids_suivants(petit, essais):
    modele = ed.ModeleEditable.ouvrir(petit)
    premier = _ajout(modele, [], essais)
    attente = modele.ajouter([], premier)
    second = _ajout(modele, attente, essais)
    assert second.id_materiau == premier.id_materiau + 1        # ED10
    assert not set(second.ids_fonctions) & set(premier.ids_fonctions)
    with pytest.raises(ed.ErreurEdition, match="existe déjà"):
        modele.ajouter(attente, premier)                         # cas limite : doublon


def test_retirer_un_ajout_retire_l_affectation(petit, essais):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = _ajout(modele, [], essais)
    attente = modele.ajouter([], ajout)
    attente = modele.ajouter(attente, ed.Changement(1, "materiau", ajout.id_materiau))
    attente = modele.ajouter(attente, ed.Changement(1, "propriete", 4))
    assert modele.retirer(attente, ajout) == [ed.Changement(1, "propriete", 4)]


def test_affecter_un_materiau_absent_refuse(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    with pytest.raises(ed.ErreurEdition, match="Aucun matériau"):
        modele.ajouter([], ed.Changement(1, "materiau", 8))


def test_unites_illisibles_refusees(tmp_path, essais):
    """Cas limite (ED9) : sans /BEGIN, rien n'est supposé."""
    chemin = tmp_path / "inclus.rad"
    chemin.write_text("/MAT/ELAST/2\nacier\n/PART/1\nmur\n         1         2\n",
                      encoding="latin-1")
    modele = ed.ModeleEditable.ouvrir(chemin)
    with pytest.raises(ed.ErreurEdition, match="Unités du fichier illisibles"):
        _ajout(modele, [], essais)


def test_sans_end_ajout_en_fin_de_fichier(tmp_path, essais):
    chemin = tmp_path / "sans_end_0000.rad"
    chemin.write_text(PETIT.split("#include")[0], encoding="latin-1")
    modele = ed.ModeleEditable.ouvrir(chemin)
    ajout = _ajout(modele, [], essais)
    assert modele.texte_modifie([ajout]).endswith(ajout.texte.rstrip("\n"))
    modele.enregistrer([ajout])
    assert chemin.read_bytes().endswith(b"\n")            # saut final gardé (F1)


# --- radcoeur/rad_ressources (RS1–RS3) ------------------------------------------

def test_ressources_ini_absent_donne_un_motif(tmp_path):
    from radcoeur import rad_ressources
    ressources = rad_ressources.charger(tmp_path / "absent.ini")       # RS1
    assert not ressources.materiaux_disponibles
    assert "absent.ini" in ressources.motif_materiaux


def test_ressources_cfg_introuvables_donne_un_motif():
    """Le .ini livré pointe vers des .cfg absents de ce poste : motif, pas d'exception."""
    from radcoeur import rad_config, rad_ressources
    reglages = rad_config.charger()
    if reglages.cfg_radioss.is_dir():
        pytest.skip(".cfg d'OpenRADIOSS présents sur ce poste")
    ressources = rad_ressources.charger()
    assert ressources.reglages is not None and ressources.catalogue is None
    assert "Catalogue des cartes indisponible" in ressources.motif_materiaux


# =============================================================================
# 0.3 (lot 6c) : contacts (ED11–ED12)
# =============================================================================

@pytest.fixture(scope="module")
def essais_contacts():
    """(module test_rad_contacts, catalogue avec /BEGIN, table des unités)."""
    from radcoeur import rad_materiaux
    contacts = _module_d_essai("test_rad_contacts")
    unites = _module_d_essai("test_rad_unites")
    catalogue = contacts.catalogue()
    carte = unites.catalogue_begin().cartes["BEGIN"]
    catalogue.cartes["BEGIN"] = carte
    catalogue._par_alias["BEGIN"] = carte
    catalogue._par_famille[("CARDS", "BEGIN")] = carte
    return contacts, catalogue, rad_materiaux.charger_schema().unites


BASES = type("Bases", (), {"base_id_surf": 100, "base_id_grnod": 1000, "base_id_inter": 200})


def _contact(modele, attente, essais_contacts, pieces=None):
    module, catalogue, table = essais_contacts
    return ed.composer_contact(modele, attente, catalogue, table, BASES, module.balistique(),
                               pieces or {"projectile": [2], "cible": [1]})


def test_contact_compose_insere_avant_end(petit, essais_contacts):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = _contact(modele, [], essais_contacts)
    assert ajout.ids_de("SURF") == (101, 102) and ajout.ids_de("INTER") == (201, 202, 203)
    assert dict(ajout.pieces) == {"Projectile": (2,), "Cible": (1,)}
    attente = modele.ajouter([], ajout)
    lignes = modele.texte_modifie(attente).split("\n")
    assert "/SURF/PART/EXT/101" in lignes and "/INTER/TYPE19/203" in lignes
    assert lignes.index("/INTER/TYPE19/203") < lignes.index("/END")      # ED8
    modele.enregistrer(attente)
    groupes, interfaces = ed.contacts_de_piece(ed.ModeleEditable.ouvrir(petit).document.texte, 2)
    assert [(g.famille, g.identifiant, g.mot_cle) for g in groupes] == [("SURF", 101, "/SURF/PART/EXT")]
    assert [(i.identifiant, i.genre) for i in interfaces] == [(201, "TYPE19"), (202, "TYPE19")]


def test_second_contact_prend_les_ids_suivants(petit, essais_contacts):
    modele = ed.ModeleEditable.ouvrir(petit)
    premier = _contact(modele, [], essais_contacts)
    attente = modele.ajouter([], premier)
    second = _contact(modele, attente, essais_contacts)
    assert second.ids_de("SURF") == (103, 104) and second.ids_de("INTER") == (204, 205, 206)
    with pytest.raises(ed.ErreurEdition, match="déjà en attente"):
        modele.ajouter(attente, premier)                                 # cas limite


def test_contact_piece_absente_refusee(petit, essais_contacts):
    modele = ed.ModeleEditable.ouvrir(petit)
    with pytest.raises(ed.ErreurEdition, match="absente"):
        _contact(modele, [], essais_contacts, {"projectile": [42], "cible": [1]})


def test_contact_meme_piece_deux_roles_refusee(petit, essais_contacts):
    """K11 de rad_contacts, remonté tel quel."""
    modele = ed.ModeleEditable.ouvrir(petit)
    with pytest.raises(ed.ErreurRadEdit, match="K11"):
        _contact(modele, [], essais_contacts, {"projectile": [1], "cible": [1]})


def test_contacts_de_piece_lecture_simple():
    texte = "\n".join([
        "/SURF/PART/EXT/11", "peau", "         5         7",
        "/GRNOD/PART/12", "noeuds", "         7",
        "/SURF/SEG/13", "segments", "         7         1         2         3",
        "/INTER/TYPE7/21", "contact 7", "        12        11", "",
        "/INTER/TYPE19/22", "autre", "        99        98",
        "/END", "/SURF/PART/EXT/14", "apres", "         7"])
    groupes, interfaces = ed.contacts_de_piece(texte, 7)
    assert [g.identifiant for g in groupes] == [11, 12]            # /SURF/SEG non suivie
    assert [(i.identifiant, i.groupes) for i in interfaces] == [(21, (12, 11))]
    assert ed.contacts_de_piece(texte, 8) == ([], [])               # cas limite : aucune


def test_ressources_contacts_sans_section():
    from radcoeur.rad_ressources import Ressources, _relire_contacts
    reglages = type("R", (), {"contacts": None, "motif_contacts": "pas de [contacts]"})
    ressources = Ressources(reglages=reglages)
    _relire_contacts(ressources)
    assert not ressources.contacts_disponibles and "[contacts]" in ressources.motif_contacts


# --- radcoeur/rad_ressources RS5 (1.3) ---------------------------------------------

def test_empreinte_change_avec_le_contenu(tmp_path):
    from radcoeur.rad_ressources import empreinte_bibliotheque
    chemin = tmp_path / "rad_materiaux.json"
    chemin.write_text('{"materiaux": []}', encoding="utf-8")
    avant = empreinte_bibliotheque(chemin)
    assert len(avant) == 64 and avant == empreinte_bibliotheque(chemin)
    chemin.write_text('{"materiaux": [1]}', encoding="utf-8")
    assert empreinte_bibliotheque(chemin) != avant


def test_empreinte_fichier_absent_ou_none(tmp_path):
    """Cas limite : fichier absent ou chemin None donnent une chaîne vide (RS5)."""
    from radcoeur.rad_ressources import empreinte_bibliotheque
    assert empreinte_bibliotheque(tmp_path / "absent.json") == ""
    assert empreinte_bibliotheque(None) == ""


# --- ED13 (0.4) : inventaire par type --------------------------------------------

def test_inventaire_de_la_bille_par_rubrique(bille):
    modele = ed.ModeleEditable.ouvrir(bille)
    rubriques = ed.classer(modele.cartes)
    assert [c.identifiant for c in rubriques["surfaces"]] == [101, 102]
    assert [c.famille for c in rubriques["conditions_limites"]] == ["BCS"]
    assert [c.mot_cle for c in rubriques["conditions_initiales"]] == ["/INIVEL/TRA/2"]
    assert rubriques["autres"] == []
    assert not any(c.famille in ("NODE", "PART", "BRICK") for liste in rubriques.values()
                   for c in liste)                                  # maillage hors arbre
    carte = rubriques["materiaux"][0]
    assert modele.texte_carte(carte).startswith("/MAT/OGDEN/1\n")
    assert modele.pieces_avec("materiau", 1) == [2]


def test_inventaire_famille_inconnue_dans_autres_et_pas_de_doublon(petit):
    """Cas limite : une famille inconnue n'est jamais perdue ; l'inventaire est
    refait, pas doublé, après un enregistrement."""
    texte = petit.read_text(encoding="latin-1").replace("/END", "/ZORGLUB/7\nessai\n/END")
    petit.write_text(texte, encoding="latin-1")
    modele = ed.ModeleEditable.ouvrir(petit)
    autres = ed.classer(modele.cartes)["autres"]
    assert [c.libelle() for c in autres] == ["7 · essai (ZORGLUB)"]
    avant = len(modele.cartes)
    piece = next(n for n, p in modele.pieces.items() if p.modifiable)
    autre_mat = next(m for m in modele.materiaux if m != modele.pieces[piece].materiau)
    modele.enregistrer([ed.Changement(piece, "materiau", autre_mat)])
    assert len(modele.cartes) == avant


# --- ED14–ED16 (0.5) : blocage et vitesse initiale ---------------------------------

def test_blocage_sur_une_piece_cree_le_groupe(bille):
    modele = ed.ModeleEditable.ouvrir(bille)
    ajout = ed.composer_condition(modele, [], ed.BCS, "Mur bloqué", pieces=[1],
                                  ddl=(True, True, True, False, False, True))
    assert ajout.ids == (("GRNOD", (1002,)), ("BCS", (1002,)))      # plus grand pris + 1
    lignes = ajout.texte.split("\n")
    assert lignes[:2] == ["/GRNOD/PART/1002", "Mur bloqué"] and lignes[3] == f"{1:>10}"
    assert lignes[-1] == "   111 001         0      1002"
    attente = modele.ajouter([], ajout)
    modele.enregistrer(attente)
    relu = ed.ModeleEditable.ouvrir(bille)
    assert [c.identifiant for c in ed.classer(relu.cartes)["conditions_limites"]] == [1001, 1002]


def test_vitesse_sur_un_groupe_existant_valeurs_gardees_telles_quelles(bille):
    modele = ed.ModeleEditable.ouvrir(bille)
    premier = ed.composer_condition(modele, [], ed.INIVEL, pieces=[2], vitesse=("", "1e3", ""))
    attente = modele.ajouter([], premier)
    second = ed.composer_condition(modele, attente, ed.INIVEL, groupe=2,
                                   vitesse=("-30000", "", "0,5"))
    assert premier.ids_de("INIVEL") == (3,) and second.ids_de("INIVEL") == (4,)   # ED10
    ligne = second.texte.split("\n")[3]
    assert ligne == f"{'-30000':>20}{'':>20}{'0.5':>20}{2:>10}{0:>10}"
    assert second.cible == "groupe 2" and ed.unites_du_begin(modele.document.texte) == ("Mg", "mm", "s")


@pytest.mark.parametrize("options, motif", [
    ({"genre": "BCS", "pieces": [1], "ddl": (False,) * 6}, "au moins un degré"),
    ({"genre": "INIVEL", "pieces": [1], "vitesse": ("0", "", "0.0")}, "non nulle"),
    ({"genre": "INIVEL", "pieces": [1], "vitesse": ("vite", "", "")}, "pas un nombre"),
    ({"genre": "BCS", "pieces": [1], "groupe": 2, "ddl": (True,) * 6}, "OU un groupe"),
    ({"genre": "BCS", "groupe": 999, "ddl": (True,) * 6}, "Aucun /GRNOD n°999"),
    ({"genre": "BCS", "pieces": [77], "ddl": (True,) * 6}, "absente"),
    ({"genre": "INIVEL", "pieces": [1], "vitesse": ("1" * 21, "", "")}, "20 colonnes"),
])
def test_condition_refusee_avec_motif(bille, options, motif):
    """Cas limites : rien à imposer, valeur illisible, cible absente ou ambiguë."""
    modele = ed.ModeleEditable.ouvrir(bille)
    genre = options.pop("genre")
    with pytest.raises(ed.ErreurEdition, match=motif):
        ed.composer_condition(modele, [], genre, **options)


# --- ED17–ED19 (0.6) : groupe, surface et condition d'une sélection ------------------

def test_groupe_de_noeuds_trie_sans_doublon_et_enregistre(bille):
    modele = ed.ModeleEditable.ouvrir(bille)
    noeuds = list(range(30, 7, -1)) + [12, 12]                 # désordre et doublons
    ajout = ed.composer_groupe_noeuds(modele, [], noeuds, "Appui")
    lignes = ajout.texte.split("\n")
    assert lignes[:2] == ["/GRNOD/NODE/1002", "Appui"] and ajout.nombre == 23
    assert lignes[3] == "".join(f"{n:>10}" for n in range(8, 18)) and len(lignes) == 6
    attente = modele.ajouter([], ajout)
    surface = ed.composer_surface(modele, attente, [(1, 2, 3, 4), (4, 3, 2, 1), (5, 6, 7)])
    assert surface.ids == (("SURF", (103,)),) and surface.nombre == 2     # doublon retiré
    assert surface.texte.split("\n")[-1] == " " * 10 + "".join(f"{n:>10}" for n in (5, 6, 7))
    attente = modele.ajouter(attente, surface)
    modele.enregistrer(attente)
    relu = ed.classer(ed.ModeleEditable.ouvrir(bille).cartes)
    assert "/SURF/SEG/103" in [c.mot_cle for c in relu["surfaces"]]


def test_blocage_sur_des_noeuds_cree_le_grnod_node(bille):
    modele = ed.ModeleEditable.ouvrir(bille)
    ajout = ed.composer_condition(modele, [], ed.BCS, noeuds=[7, 3], ddl=(True,) * 3 + (False,) * 3)
    assert ajout.texte.split("\n")[:4] == ["/GRNOD/NODE/1002", "Blocage", "#  node_IDs",
                                            f"{3:>10}{7:>10}"]
    assert ajout.cible.startswith("2 nœud")


@pytest.mark.parametrize("appel, motif", [
    (lambda m: ed.composer_groupe_noeuds(m, [], []), "aucun nœud"),
    (lambda m: ed.composer_groupe_noeuds(m, [], [0, 5]), "hors format"),
    (lambda m: ed.composer_groupe_noeuds(m, [], ["x"]), "illisible"),
    (lambda m: ed.composer_surface(m, [], []), "aucune face"),
    (lambda m: ed.composer_surface(m, [], [(1, 2, 2)]), "distincts"),
    (lambda m: ed.composer_surface(m, [], [(1, 2)]), "distincts"),
    (lambda m: ed.composer_condition(m, [], ed.BCS, pieces=[1], noeuds=[3], ddl=(True,) * 6),
     "OU des nœuds"),
])
def test_selection_refusee_avec_motif(bille, appel, motif):
    """Cas limites : sélection vide, numéro hors format, face dégénérée, cibles mêlées."""
    modele = ed.ModeleEditable.ouvrir(bille)
    with pytest.raises(ed.ErreurEdition, match=motif):
        appel(modele)


def test_bric20_range_avec_le_maillage(petit):
    """0.6.1 : les hexas à 20 nœuds écrits par inp2rad ne tombent pas dans « autres »."""
    texte = petit.read_text(encoding="latin-1").replace(
        "/END", "/BRIC20/1\n" + "".join(f"{n:>10}" for n in range(1, 10)) + "\n/END")
    petit.write_text(texte, encoding="latin-1")
    rubriques = ed.classer(ed.ModeleEditable.ouvrir(petit).cartes)
    assert not any(c.famille == "BRIC20" for liste in rubriques.values() for c in liste)


# --- ED20 (0.7) : liaisons rigides -------------------------------------------------------

def test_liaisons_rigides_composees_et_enregistrees(bille):
    """ED20 : /RBODY (comme inp2rad), /RBE2 et /RBE3 entre un nœud et un /GRNOD
    existant ; identifiants suivants pris en compte dans l'attente."""
    modele = ed.ModeleEditable.ouvrir(bille)
    rbody = ed.composer_liaison(modele, [], ed.RBODY, "Bloc", 18333, 2)
    attente = modele.ajouter([], rbody)
    lignes = rbody.texte.split("\n")
    assert lignes[0] == "/RBODY/13919" and lignes[1] == "Bloc"                   # 13918 déjà pris
    assert lignes[3] == f"{18333:>10}{0:>10}{0:>10}{0:>10}{0:>20}{2:>10}{0:>10}{3:>10}{0:>10}"
    rbe2 = ed.composer_liaison(modele, attente, ed.RBE2, "", 18333, 3, ddl=(True, True, True, False, False, False))
    attente = modele.ajouter(attente, rbe2)
    assert rbe2.texte.split("\n")[1] == "RBE2"
    assert rbe2.texte.split("\n")[3] == f"{18333:>10}   111 000{0:>10}{3:>10}{0:>10}"
    rbe3 = ed.composer_liaison(modele, attente, ed.RBE3, "Moyenne", 18333, 4)
    attente = modele.ajouter(attente, rbe3)
    lignes = rbe3.texte.split("\n")
    assert lignes[3] == f"{18333:>10}   111 111{1:>10}{0:>10}{0:>10}"
    assert lignes[5] == f"{'1.0':>20}   111 000{0:>10}{4:>10}"
    modele.enregistrer(attente)
    relu = ed.ModeleEditable.ouvrir(bille)
    liaisons = ed.classer(relu.cartes)["liaisons"]
    assert {c.mot_cle.split("/")[1] for c in liaisons} >= {"RBODY", "RBE2", "RBE3"}


@pytest.mark.parametrize("options, motif", [
    ({"genre": "RBE4", "noeud": 1, "groupe": 2}, "inconnue"),
    ({"genre": "RBE2", "noeud": "x", "groupe": 2}, "illisible"),
    ({"genre": "RBE2", "noeud": 12345678901, "groupe": 2}, "hors limites"),
    ({"genre": "RBODY", "noeud": 1, "groupe": 999}, "Aucun /GRNOD n°999"),
    ({"genre": "RBE2", "noeud": 1, "groupe": 2, "ddl": (False,) * 6}, "au moins un degré"),
    ({"genre": "RBE3", "noeud": 1, "groupe": 2, "ddl_independants": (False,) * 6}, "chaque côté"),
])
def test_liaison_refusee_avec_motif(bille, options, motif):
    """Cas limites ED20."""
    modele = ed.ModeleEditable.ouvrir(bille)
    genre = options.pop("genre")
    with pytest.raises(ed.ErreurEdition, match=motif):
        ed.composer_liaison(modele, [], genre, "", **options)


# --- Lot 1 explosifs : détonations /DFS (DETPOINT et DETPLAN) -----------------------
# Formats validés sur Starter + Engine OpenCourant 2026 (voir collaboration/EXPLOSIFS.md).

def test_detonation_point_libre_colonnes_et_ids(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = ed.composer_detonation(modele, [], ed.DETPOINT, materiau=11,
                                   x=0, y=0, z=0.5, temps=0)
    assert ajout.genre == "DETPOINT"
    assert ajout.ids == (("DFS", (1,)),)
    lignes = ajout.texte.split("\n")
    assert lignes[0] == "/DFS/DETPOINT/1"
    assert lignes[1].startswith("#")                 # pas de ligne de titre (format DFS)
    assert lignes[2] == f"{0:>20}{0:>20}{'0.5':>20}{'0':>20}{11:>10}"
    assert "point" in ajout.cible


def test_detonation_noeud_unique_format_court(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = ed.composer_detonation(modele, [], ed.DETPOINT, materiau=1, noeud=7)
    assert ajout.ids == (("DFS", (1,)),)
    lignes = ajout.texte.split("\n")
    assert lignes[0] == "/DFS/DETPOINT/NODE/1"
    # 60 colonnes blanches puis TDET(20) mat(10) node(10)
    assert lignes[2] == f"{'':>60}{'0':>20}{1:>10}{7:>10}"
    assert ajout.cible == "nœud 7"


def test_detonation_sur_groupe_existant(bille):
    """bille contient déjà des /GRNOD (1001) ; /DFS/DETPOINT/SET le cite."""
    modele = ed.ModeleEditable.ouvrir(bille)
    ajout = ed.composer_detonation(modele, [], ed.DETPOINT, materiau=1, groupe=1001)
    assert ajout.ids == (("DFS", (1,)),)
    lignes = ajout.texte.split("\n")
    assert lignes[0] == "/DFS/DETPOINT/SET/1"
    assert lignes[2] == f"{'':>60}{'0':>20}{1:>10}{1001:>10}"
    assert "groupe de nœuds 1001" in ajout.cible


def test_detonation_selection_cree_grnod_puis_set(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = ed.composer_detonation(modele, [], ed.DETPOINT, materiau=2,
                                   noeuds=[12, 3, 12, 8], titre="Charge")
    # GRNOD 1 créé, DFS 1 (les deux familles démarrent à 1 sur PETIT)
    assert ajout.ids == (("DFS", (1,)), ("GRNOD", (1,)))
    lignes = ajout.texte.split("\n")
    assert lignes[:3] == ["/GRNOD/NODE/1", "Charge - noeuds", "#  node_IDs"]
    assert lignes[3] == "".join(f"{n:>10}" for n in (3, 8, 12))   # triés, dédupliqués
    assert "/DFS/DETPOINT/SET/1" in lignes
    assert lignes[-1] == f"{'':>60}{'0':>20}{2:>10}{1:>10}"


def test_detonation_selection_un_noeud_passe_par_node(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = ed.composer_detonation(modele, [], ed.DETPOINT, materiau=1, noeuds=[5])
    assert ajout.ids == (("DFS", (1,)),)                          # pas de GRNOD
    assert ajout.texte.split("\n")[0] == "/DFS/DETPOINT/NODE/1"


def test_detonation_plan_deux_cartes(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = ed.composer_detonation(modele, [], ed.DETPLAN, materiau=11,
                                   x=0.0, y=0.0, z=0.0, nx=0, ny=0, nz=1)
    assert ajout.ids == (("DFS", (1,)),)
    lignes = ajout.texte.split("\n")
    assert lignes[0] == "/DFS/DETPLAN/1"
    assert lignes[2] == f"{'0.0':>20}{'0.0':>20}{'0.0':>20}{'0':>20}{11:>10}"
    assert lignes[3].startswith("#")
    assert lignes[4] == f"{0:>20}{0:>20}{1:>20}"


def test_ids_dfs_se_suivent_dans_l_attente(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    a1 = ed.composer_detonation(modele, [], ed.DETPOINT, materiau=1, x=0, y=0, z=0)
    attente = modele.ajouter([], a1)
    a2 = ed.composer_detonation(modele, attente, ed.DETPLAN, materiau=1,
                                x=0, y=0, z=0, nx=1, ny=0, nz=0)
    assert a1.ids_de("DFS") == (1,) and a2.ids_de("DFS") == (2,)
    assert a2.texte.split("\n")[0] == "/DFS/DETPLAN/2"


def test_detonations_enregistrees_et_classees(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    attente = []
    attente = modele.ajouter(attente, ed.composer_detonation(
        modele, attente, ed.DETPOINT, materiau=1, x=1, y=2, z=3))
    attente = modele.ajouter(attente, ed.composer_detonation(
        modele, attente, ed.DETPLAN, materiau=1, x=0, y=0, z=0, nx=0, ny=0, nz=1))
    modele.enregistrer(attente)
    relu = ed.ModeleEditable.ouvrir(petit)
    dfs = [c for c in ed.classer(relu.cartes)["conditions_limites"] if c.famille == "DFS"]
    mots = [c.mot_cle for c in dfs]
    assert any(m.startswith("/DFS/DETPOINT/1") for m in mots)
    assert any(m.startswith("/DFS/DETPLAN/2") for m in mots)


@pytest.mark.parametrize("genre,options,motif", [
    (ed.DETPOINT, {"materiau": 1}, "fournir des coordonnées"),
    (ed.DETPOINT, {"materiau": 1, "x": 0, "y": 0, "z": 0, "noeud": 3}, "UNE seule cible"),
    (ed.DETPOINT, {"materiau": 1, "x": 1, "y": 2}, "ZDET"),
    (ed.DETPOINT, {"materiau": 1, "noeud": 0}, "hors format"),
    (ed.DETPOINT, {"materiau": "x", "x": 0, "y": 0, "z": 0}, "numéro entier"),
    (ed.DETPOINT, {"materiau": 1, "groupe": 5}, "Aucun /GRNOD n°5"),
    (ed.DETPLAN, {"materiau": 1, "x": 0, "y": 0, "z": 0, "nx": 0, "ny": 0, "nz": 0}, "normale"),
    (ed.DETPLAN, {"materiau": 1, "x": 0, "y": 0, "nx": 0, "ny": 0, "nz": 1}, "ZP"),
    ("DETCORD", {"materiau": 1, "x": 0, "y": 0, "z": 0}, "inconnu"),
])
def test_detonation_refusee_avec_motif(petit, genre, options, motif):
    modele = ed.ModeleEditable.ouvrir(petit)
    with pytest.raises(ed.ErreurEdition, match=motif):
        ed.composer_detonation(modele, [], genre, **options)
