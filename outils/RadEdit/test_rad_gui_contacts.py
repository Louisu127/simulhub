"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_gui_contacts.py
================================================================================

L'éditeur de recettes est piloté par appels, sans souris, en mode « offscreen »
(même principe que test_rad_gui.py). Le catalogue et la recette balistique
viennent de test_rad_contacts.py : gabarits réels radioss2026 de /INTER/TYPE19
et des surfaces.

CE QUI EST COUVERT
------------------
  - l'activation de la commande selon la configuration (G15) ;
  - l'aller-retour affichage -> relecture, qui ne doit RIEN changer à une
    recette (E3) : c'est la garantie qu'ouvrir puis enregistrer ne dégrade pas
    la bibliothèque ;
  - la conservation d'une ligne disparue du catalogue (E3, K2) ;
  - le refus de retirer ce qui est utilisé (E2) ;
  - l'aperçu fictif et son origine d'unités (E5) ;
  - l'enregistrement, et son refus en lecture seule (K4) ;
  - 0.2 : l'import (dans la copie de travail seulement, E6 ; jamais de
    remplacement par défaut, E7) et l'export (jamais sur la bibliothèque, K1),
    boîtes de fichiers et boîtes de choix neutralisées ;
  - 0.3 : l'assistant d'insertion (E8 à E12, G16) — recettes grisées,
    pièces par rôle, refus K8/K11, conflits d'identifiants (E10), unités du
    /BEGIN ou par défaut (E11), valeurs sans effet sur la recette (E9), pose
    du bloc au curseur en une seule annulation.

CE QUI NE L'EST PAS
-------------------
Les clics, la saisie au clavier dans les tableaux et le rendu visuel. Il faut
lancer RadEdit pour les vérifier.
================================================================================
"""

from __future__ import annotations

__version__ = "0.7"  # 0.7 (2026-12-19) : éditeur partagé, textes vus en anglais (conftest 0.2) ; 0.6 (2026-12-18, lot 6b) : rad_config importé de radcoeur ; 0.5 (2026-12-18) : imports vers radcoeur, chantier R

import copy
import json
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PySide6", reason="interface non installée")
pytest.importorskip("pyside6_scintilla", reason="composant Scintilla non installé")

from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox   # noqa: E402

from radcoeur import rad_contacts as rk                                               # noqa: E402
import rad_gui                                                          # noqa: E402
from radcoeur.rad_config import Reglages, ReglagesContacts                       # noqa: E402
from PySide6.QtCore import Qt                                           # noqa: E402
from PySide6.QtWidgets import QDialog, QFileDialog                      # noqa: E402
from rad_gui_contacts import (                                          # noqa: E402
    BoiteContacts, BoiteExport, BoiteImport, BoiteInsertionContact, ONGLET_APERCU,
)
from test_rad_contacts import _g, balistique, catalogue as catalogue_contacts  # noqa: E402


@pytest.fixture(autouse=True)
def sans_dialogue(monkeypatch):
    """Boîtes modales neutralisées ; `warning` est enregistré pour vérification."""
    avertissements: list[str] = []
    monkeypatch.setattr(QMessageBox, "information", staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(QMessageBox, "critical", staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda _p, _t, texte, *a, **k: avertissements.append(texte)))
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard))
    return avertissements


@pytest.fixture(autouse=True)
def aucune_exception_dans_les_signaux(monkeypatch):
    """Échoue si une exception est levée dans un signal Qt (voir test_rad_gui)."""
    import sys
    recues: list[str] = []
    monkeypatch.setattr(sys, "excepthook",
                        lambda genre, valeur, trace: recues.append(f"{genre.__name__}: {valeur}"))
    yield
    assert not recues, "Exception(s) dans un signal Qt : " + " | ".join(recues)


@pytest.fixture(scope="session")
def application():
    return QApplication.instance() or QApplication([])


def _reglages(tmp_path, contacts=True) -> Reglages:
    """Réglages sans .ini ni OpenRADIOSS ; bibliothèques dans le dossier temporaire."""
    return Reglages(
        chemin_ini=tmp_path / "rad_config.ini",
        version_radioss="radioss2026",
        chaine_versions=["radioss41", "radioss2026"],
        cfg_radioss=tmp_path,
        python=tmp_path / "python.exe",
        python_console=tmp_path / "python.exe",
        corpus_essai=None,
        police="Courier New",
        taille_police=10,
        analyse_en_fond=False,
        bibliotheque_materiaux=tmp_path / "rad_materiaux.json",
        unites_par_defaut=("Mg", "mm", "s"),
        contacts=ReglagesContacts(
            base_id_surf=100, base_id_grnod=1000, base_id_inter=200,
            mots_cles_groupes=("/SURF/PART/EXT", "/SURF/PART/ALL", "/GRNOD/PART"),
            bibliotheque=tmp_path / "rad_contacts.json",
        ) if contacts else None,
        motif_contacts="" if contacts else "section [contacts] absente",
    )


def _fenetre(application, tmp_path, contacts=None, **options):
    """Fenêtre avec, si demandé, une bibliothèque de contacts déjà écrite."""
    reglages = _reglages(tmp_path, **options)
    if contacts is not None:
        rk.enregistrer(rk.Bibliotheque(contacts=contacts), reglages.contacts.bibliotheque)
    return rad_gui.Fenetre(reglages, catalogue_contacts())


@pytest.fixture
def fenetre(application, tmp_path):
    fen = _fenetre(application, tmp_path, contacts=[balistique()])
    yield fen
    fen.close()


# =============================================================================
# Activation de la commande (G15)
# =============================================================================

def test_commande_active_avec_la_section(fenetre):
    assert fenetre.action_contacts.isEnabled()
    assert [c.nom for c in fenetre.bibliotheque_contacts.contacts] == ["Balistique"]


def test_commande_desactivee_sans_section(application, tmp_path):
    """N5/G15 : pas de section [contacts], RadEdit démarre, commande grisée."""
    fen = rad_gui.Fenetre(_reglages(tmp_path, contacts=False), catalogue_contacts())
    try:
        assert not fen.action_contacts.isEnabled()
        assert "[contacts]" in fen.action_contacts.toolTip()
    finally:
        fen.close()


# =============================================================================
# Aller-retour affichage -> relecture (E3)
# =============================================================================

def test_ouvrir_puis_relire_ne_change_rien(fenetre):
    """Afficher une recette puis relire le formulaire la laisse identique."""
    boite = BoiteContacts(fenetre)
    assert boite.courant is not None
    # Parcourir toutes les interfaces : chacune est relue en la quittant.
    for rang in range(boite.liste_interfaces.count()):
        boite.liste_interfaces.setCurrentRow(rang)
    assert boite.relire() == ""
    assert boite.courant == balistique()


def test_lignes_retenues_cochees_et_autres_non(fenetre):
    boite = BoiteContacts(fenetre)
    cochees = [e.boite.isChecked() for e in boite.lignes_editees]
    # Catalogue d'essai : titre, surfaces, gap, stfac, blancs, C1..C5.
    assert cochees == [True, True, False, True, False, False]


def test_changer_une_source_par_le_combo(fenetre):
    boite = BoiteContacts(fenetre)
    ligne_stfac = boite.lignes_editees[3]
    combo = ligne_stfac.combos[0]                          # Stfac
    combo.setCurrentIndex(combo.findData("@parametre:gap_mini"))
    assert boite.relire() == ""
    ligne = boite.courant.interfaces[0].lignes[2]
    assert ligne.champs[0] == "TYPE7_SCALE" and ligne.sources[0] == "@parametre:gap_mini"
    assert boite.modifie


def test_valeur_fixe_vide_bloque_la_relecture(fenetre):
    boite = BoiteContacts(fenetre)
    ligne_surfaces = boite.lignes_editees[1]
    ligne_surfaces.fixes[7].setText("")                    # Idel, valeur fixe « 2 »
    assert "empty fixed value" in boite.relire()


def test_decocher_une_ligne_la_retire(fenetre):
    boite = BoiteContacts(fenetre)
    boite.lignes_editees[3].boite.setChecked(False)
    assert boite.relire() == ""
    assert all(l.champs[0] != "TYPE7_SCALE" for l in boite.courant.interfaces[0].lignes)


def test_ligne_disparue_du_catalogue_conservee(application, tmp_path):
    """E3/K2 : une ligne inconnue du catalogue courant n'est pas perdue."""
    contact = balistique()
    orpheline = rk.LigneContact(format="%10d", champs=("ANCIEN",), sources=["=1"])
    contact.interfaces[0].lignes.append(orpheline)
    fen = _fenetre(application, tmp_path, contacts=[contact])
    try:
        boite = BoiteContacts(fen)
        assert "no longer exist" in boite.avertissement_interface.text()
        assert boite.relire() == ""
        assert orpheline in boite.courant.interfaces[0].lignes
    finally:
        fen.close()


# =============================================================================
# Ajout et retrait (E1, E2)
# =============================================================================

def test_retirer_un_parametre_utilise_est_refuse(fenetre, sans_dialogue):
    boite = BoiteContacts(fenetre)
    boite.tableau_parametres.setCurrentCell(0, 0)          # frottement, utilisé
    boite.retirer_parametre()
    assert [p.nom for p in boite.courant.parametres][0] == "frottement"
    assert any("is used here" in texte for texte in sans_dialogue)


def test_retirer_un_role_utilise_par_un_groupe_est_refuse(fenetre):
    boite = BoiteContacts(fenetre)
    boite.tableau_roles.setCurrentCell(0, 0)
    boite.retirer_role()
    assert len(boite.courant.roles) == 2


def test_ajouter_un_parametre_donne_un_nom_interne(fenetre, monkeypatch):
    monkeypatch.setattr(QInputDialog, "getText",
                        staticmethod(lambda *a, **k: ("Gap maximal", True)))
    boite = BoiteContacts(fenetre)
    boite.ajouter_parametre()
    assert boite.courant.parametres[-1].nom == "gap_maximal"
    assert boite.tableau_parametres.rowCount() == 4


def test_ajouter_un_groupe_existant_refuse(fenetre, monkeypatch):
    """K6 : le couple (projectile, /SURF/PART/EXT) existe déjà."""
    reponses = iter([("Projectile", True), ("/SURF/PART/EXT", True)])
    monkeypatch.setattr(QInputDialog, "getItem", staticmethod(lambda *a, **k: next(reponses)))
    boite = BoiteContacts(fenetre)
    boite.ajouter_groupe()
    assert len(boite.courant.groupes) == 2


def test_ajouter_un_groupe(fenetre, monkeypatch):
    reponses = iter([("Cible", True), ("/GRNOD/PART", True)])
    monkeypatch.setattr(QInputDialog, "getItem", staticmethod(lambda *a, **k: next(reponses)))
    boite = BoiteContacts(fenetre)
    boite.ajouter_groupe()
    assert boite.courant.groupes[-1].nom == "cible:/GRNOD/PART"


def test_ajouter_une_interface(fenetre, monkeypatch):
    monkeypatch.setattr(QInputDialog, "getItem", staticmethod(lambda *a, **k: ("TYPE19", True)))
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("Essai", True)))
    boite = BoiteContacts(fenetre)
    boite.ajouter_interface()
    nouvelle = boite.courant.interfaces[-1]
    assert nouvelle.mot_cle == "/INTER/TYPE19" and nouvelle.lignes[0].sources == ["@titre"]
    assert boite.interface_courante is nouvelle


def test_nouvelle_recette(fenetre):
    boite = BoiteContacts(fenetre)
    boite.nouvelle()
    assert boite.courant.nom == "New contact" and len(boite.courant.roles) == 2
    assert boite.nom.text() == "New contact" and boite.modifie


def test_nouvelle_recette_depuis_le_catalogue(fenetre, monkeypatch):
    boite = BoiteContacts(fenetre)
    boite.nouvelle_du_catalogue("TYPE19")
    assert boite.courant.interfaces[0].mot_cle == "/INTER/TYPE19" and boite.modifie
    assert [g.mot_cle for g in boite.courant.groupes] == ["/SURF/PART/EXT"] * 2
    refus = []
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *a, **k: refus.append(a)))
    n = len(boite.bibliotheque.contacts)
    boite.nouvelle_du_catalogue("TYPE99")
    assert refus and len(boite.bibliotheque.contacts) == n


# =============================================================================
# Aperçu (E5)
# =============================================================================

def test_apercu_compose_la_recette(fenetre):
    boite = BoiteContacts(fenetre)
    boite.onglets.setCurrentIndex(ONGLET_APERCU)
    texte = boite.apercu.toPlainText()
    assert "/SURF/PART/EXT/101" in texte and "/INTER/TYPE19/203" in texte
    assert "MOCK PREVIEW" in boite.origine_apercu.text()
    assert "rad_config.ini" in boite.origine_apercu.text()
    assert boite.problemes.text() == ""


def test_apercu_liste_les_problemes(application, tmp_path):
    contact = balistique()
    contact.interfaces = []
    fen = _fenetre(application, tmp_path, contacts=[contact])
    try:
        boite = BoiteContacts(fen)
        boite.onglets.setCurrentIndex(ONGLET_APERCU)
        assert "aucune interface" in boite.problemes.text()
        assert boite.apercu.toPlainText() == ""
    finally:
        fen.close()


# =============================================================================
# Enregistrement (E4, K4)
# =============================================================================

def test_enregistrer_ecrit_le_fichier(fenetre):
    boite = BoiteContacts(fenetre)
    boite.categorie.setText("impact")
    assert boite.enregistrer()
    relu, _ = rk.charger(fenetre.chemin_contacts)
    attendu = balistique()
    attendu.categorie = "impact"
    assert relu.contacts == [attendu]
    assert not boite.modifie and fenetre.bibliotheque_contacts.contacts == [attendu]


def test_recette_incomplete_enregistree_et_signalee(fenetre):
    """E4 : on peut enregistrer une recette en cours, la boîte le dit."""
    boite = BoiteContacts(fenetre)
    boite.nouvelle()
    assert boite.enregistrer()
    assert "New contact" in boite.etat.text()


def test_noms_en_double_bloquent(fenetre, sans_dialogue):
    boite = BoiteContacts(fenetre)
    boite.dupliquer()
    boite.nom.setText("Balistique")
    assert not boite.enregistrer()
    assert any("Duplicates" in texte for texte in sans_dialogue)


def test_bibliotheque_illisible_non_enregistrable(application, tmp_path):
    """K4 : le fichier abîmé n'est jamais écrasé depuis l'éditeur."""
    reglages = _reglages(tmp_path)
    reglages.contacts.bibliotheque.write_text("{ abîmé", encoding="utf-8")
    fen = rad_gui.Fenetre(reglages, catalogue_contacts())
    try:
        boite = BoiteContacts(fen)
        assert not boite.bouton_enregistrer.isEnabled()
        assert "lecture seule" in boite.etat.text()
    finally:
        fen.close()
    assert reglages.contacts.bibliotheque.read_text(encoding="utf-8") == "{ abîmé"


# =============================================================================
# Échange : export (E7, K1) — 0.2
# =============================================================================

def _plaque():
    """Recette balistique sous un autre nom."""
    contact = balistique()
    contact.nom = "Plaque"
    return contact


def _ecrire_echange(chemin, contacts):
    rk.exporter(contacts, chemin)
    return chemin


def test_exporter_la_selection(fenetre, tmp_path):
    boite = BoiteContacts(fenetre)
    cible = tmp_path / "echange.json"
    assert boite.exporter(chemin=cible, noms=["Balistique"])
    assert rk.lire_echange(cible).contacts == [balistique()]
    assert "1 recipe(s) exported" in boite.etat.text()


def test_exporter_inclut_la_saisie_non_enregistree(fenetre, tmp_path):
    """E7 : l'export porte sur la copie de travail, et le dit."""
    boite = BoiteContacts(fenetre)
    boite.categorie.setText("impact")
    assert boite.exporter(chemin=tmp_path / "e.json", noms=["Balistique"])
    assert rk.lire_echange(tmp_path / "e.json").contacts[0].categorie == "impact"
    assert "unsaved changes" in boite.etat.text()
    # Le fichier de la bibliothèque, lui, n'a pas bougé.
    relu, _ = rk.charger(fenetre.chemin_contacts)
    assert relu.contacts == [balistique()]


def test_exporter_sur_la_bibliotheque_refuse(fenetre, sans_dialogue):
    boite = BoiteContacts(fenetre)
    avant = fenetre.chemin_contacts.read_bytes()
    assert not boite.exporter(chemin=fenetre.chemin_contacts, noms=["Balistique"])
    assert any("K1" in texte for texte in sans_dialogue)
    assert fenetre.chemin_contacts.read_bytes() == avant


def test_exporter_par_les_boites(fenetre, tmp_path, monkeypatch):
    """Parcours complet : boîte de choix acceptée, puis boîte de fichier sans suffixe."""
    monkeypatch.setattr(BoiteExport, "exec", lambda self: QDialog.DialogCode.Accepted)
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a, **k: (str(tmp_path / "sortie"), "")))
    boite = BoiteContacts(fenetre)
    assert boite.exporter()
    assert rk.lire_echange(tmp_path / "sortie.json").contacts == [balistique()]


def test_exporter_annule(fenetre, tmp_path, monkeypatch):
    monkeypatch.setattr(BoiteExport, "exec", lambda self: QDialog.DialogCode.Accepted)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: ("", "")))
    assert not BoiteContacts(fenetre).exporter()
    assert list(tmp_path.glob("*.json")) == [fenetre.chemin_contacts]


def test_boite_export_coche_la_recette_courante(application, tmp_path):
    fen = _fenetre(application, tmp_path, contacts=[balistique(), _plaque()])
    try:
        boite = BoiteContacts(fen)
        boite.liste.setCurrentRow(1)                     # « Plaque »
        choix = BoiteExport(boite, boite.bibliotheque.contacts, boite.courant)
        assert [c.nom for c in choix.selection()] == ["Plaque"]
        choix.tout(Qt.CheckState.Checked)
        assert len(choix.selection()) == 2
        choix.tout(Qt.CheckState.Unchecked)
        assert choix.selection() == []
    finally:
        fen.close()


# =============================================================================
# Échange : import (E6, E7, K10) — 0.2
# =============================================================================

def test_importer_ajoute_a_la_copie_sans_ecrire(fenetre, tmp_path):
    """E6 : l'import modifie l'éditeur, pas le fichier, jusqu'à l'enregistrement."""
    source = _ecrire_echange(tmp_path / "e.json", [_plaque()])
    avant_source = source.read_bytes()
    avant_biblio = fenetre.chemin_contacts.read_bytes()
    boite = BoiteContacts(fenetre)
    assert boite.importer(chemin=source, actions=[rk.IMPORT_AJOUTER])
    assert [c.nom for c in boite.bibliotheque.contacts] == ["Balistique", "Plaque"]
    assert boite.modifie and boite.courant.nom == "Plaque"
    assert "To be saved" in boite.etat.text()
    assert fenetre.chemin_contacts.read_bytes() == avant_biblio
    assert source.read_bytes() == avant_source                   # K10
    assert boite.enregistrer()
    relu, _ = rk.charger(fenetre.chemin_contacts)
    assert [c.nom for c in relu.contacts] == ["Balistique", "Plaque"]


def test_importer_un_nom_pris_renomme_par_defaut(fenetre, tmp_path, monkeypatch):
    """E7 : la boîte, acceptée sans rien toucher, renomme ; elle ne remplace pas."""
    monkeypatch.setattr(BoiteImport, "exec", lambda self: QDialog.DialogCode.Accepted)
    arrivee = balistique()
    arrivee.categorie = "autre poste"
    source = _ecrire_echange(tmp_path / "e.json", [arrivee])
    monkeypatch.setattr(QFileDialog, "getOpenFileName",
                        staticmethod(lambda *a, **k: (str(source), "")))
    boite = BoiteContacts(fenetre)
    assert boite.importer()
    noms = sorted(c.nom for c in boite.bibliotheque.contacts)
    assert noms == ["Balistique", "Balistique (importé)"]
    originale = next(c for c in boite.bibliotheque.contacts if c.nom == "Balistique")
    assert originale.categorie == "balistique"
    assert "Balistique → Balistique (importé)" in boite.etat.text()


def test_importer_en_remplacant(fenetre, tmp_path):
    arrivee = balistique()
    arrivee.categorie = "autre poste"
    source = _ecrire_echange(tmp_path / "e.json", [arrivee])
    boite = BoiteContacts(fenetre)
    assert boite.importer(chemin=source, actions=[rk.IMPORT_REMPLACER])
    assert [(c.nom, c.categorie) for c in boite.bibliotheque.contacts] == [
        ("Balistique", "autre poste")]
    assert "replaced: Balistique" in boite.etat.text()


def test_boite_import_n_offre_le_remplacement_que_pour_un_nom_pris(fenetre, tmp_path):
    boite = BoiteContacts(fenetre)
    lignes = rk.planifier_import(boite.bibliotheque.contacts,
                                 [_plaque(), balistique(), balistique()])
    choix = BoiteImport(boite, tmp_path / "e.json", lignes)
    offertes = [[c.itemData(i) for i in range(c.count())] for c in choix.combos]
    assert rk.IMPORT_REMPLACER not in offertes[0]                 # nouvelle
    assert rk.IMPORT_REMPLACER in offertes[1]                     # nom pris
    assert rk.IMPORT_REMPLACER not in offertes[2]                 # doublon du fichier
    assert [c.currentData() for c in choix.combos] == [
        rk.IMPORT_AJOUTER, rk.IMPORT_RENOMMER, rk.IMPORT_RENOMMER]
    choix.combos[1].setCurrentIndex(choix.combos[1].findData(rk.IMPORT_REMPLACER))
    choix.appliquer_choix()
    assert lignes[1].action == rk.IMPORT_REMPLACER


def test_boite_import_compte_les_problemes(fenetre, tmp_path):
    incomplete = _plaque()
    incomplete.interfaces = []
    boite = BoiteContacts(fenetre)
    lignes = rk.planifier_import(boite.bibliotheque.contacts, [incomplete, balistique()])
    choix = BoiteImport(boite, tmp_path / "e.json", lignes)
    assert choix.tableau.item(0, 2).text() != "none"
    assert "interface" in choix.tableau.item(0, 2).toolTip()
    assert choix.tableau.item(1, 2).text() == "none"  # catalogue anglais (conftest 0.2)


def test_importer_annule_ne_change_rien(fenetre, tmp_path, monkeypatch):
    monkeypatch.setattr(BoiteImport, "exec", lambda self: QDialog.DialogCode.Rejected)
    source = _ecrire_echange(tmp_path / "e.json", [_plaque()])
    boite = BoiteContacts(fenetre)
    assert not boite.importer(chemin=source)
    assert [c.nom for c in boite.bibliotheque.contacts] == ["Balistique"]
    assert not boite.modifie


def test_importer_tout_ignore(fenetre, tmp_path):
    source = _ecrire_echange(tmp_path / "e.json", [_plaque()])
    boite = BoiteContacts(fenetre)
    assert not boite.importer(chemin=source, actions=[rk.IMPORT_IGNORER])
    assert not boite.modifie and "No recipe imported" in boite.etat.text()


def test_importer_la_bibliotheque_elle_meme_refuse(fenetre):
    boite = BoiteContacts(fenetre)
    assert not boite.importer(chemin=fenetre.chemin_contacts, actions=[rk.IMPORT_RENOMMER])
    assert [c.nom for c in boite.bibliotheque.contacts] == ["Balistique"]


def test_importer_un_fichier_invalide(fenetre, tmp_path, sans_dialogue):
    source = tmp_path / "e.json"
    source.write_text("{ pas du json", encoding="utf-8")
    boite = BoiteContacts(fenetre)
    assert not boite.importer(chemin=source, actions=[])
    assert any("JSON" in texte for texte in sans_dialogue)
    assert not boite.modifie


def test_importer_garde_la_saisie_en_cours(fenetre, tmp_path):
    """La fiche est relue avant l'import : une saisie non enregistrée survit."""
    source = _ecrire_echange(tmp_path / "e.json", [_plaque()])
    boite = BoiteContacts(fenetre)
    boite.categorie.setText("impact")
    assert boite.importer(chemin=source, actions=[rk.IMPORT_AJOUTER])
    balist = next(c for c in boite.bibliotheque.contacts if c.nom == "Balistique")
    assert balist.categorie == "impact"


def test_import_desactive_en_lecture_seule(application, tmp_path):
    """E6 : un import dans une bibliothèque illisible ne pourrait pas être enregistré."""
    reglages = _reglages(tmp_path)
    reglages.contacts.bibliotheque.write_text("{ abîmé", encoding="utf-8")
    fen = rad_gui.Fenetre(reglages, catalogue_contacts())
    try:
        boite = BoiteContacts(fen)
        assert not boite.bouton_importer.isEnabled()
        source = _ecrire_echange(tmp_path / "e.json", [_plaque()])
        assert not boite.importer(chemin=source, actions=[rk.IMPORT_AJOUTER])
        assert boite.bibliotheque.contacts == []
    finally:
        fen.close()


# =============================================================================
# Assistant d'insertion (E8 à E12, G16) — 0.3
# =============================================================================

from radcoeur.rad_cartes import Carte, analyser_format, nommer_champs   # noqa: E402

# Deck d'essai : trois pièces, des identifiants déjà pris dans chaque famille
# (surface 101, groupe de nœuds 1001, interface 201), et une ligne curseur.
DECK_INSERTION = (
    "/BEGIN\n"
    "essai\n"
    "      2025         0\n"
    "                  Mg                  mm                   s\n"
    "                  Mg                  mm                   s\n"
    "/PART/1\n"
    "Projectile\n"
    "         1         2         0\n"
    "/PART/2\n"
    "Plaque\n"
    "         2         1         0\n"
    "/PART/7\n"
    "Support\n"
    "         2         1         0\n"
    "/SURF/PART/EXT/101\n"
    "deja la\n"
    "         7\n"
    "/GRNOD/PART/1001\n"
    "deja la\n"
    "         7\n"
    "/INTER/TYPE7/201\n"
    "deja la\n"
    "/END\n"
)


def _avec_begin(cat):
    """Ajoute au catalogue une carte /BEGIN décrivant les unités (lignes 3 et 4)."""
    def g(fmt, noms):
        from radcoeur.rad_cartes import Gabarit
        return Gabarit(format=fmt, champs=nommer_champs(analyser_format(fmt), noms, ""),
                       commentaire="")
    begin = Carte(cle="BEGIN", alias=("BEGIN",), famille="", complete=True, gabarits=(
        g("%-100s", ["TITLE"]),
        g("%10d%10d", ["Invers", "Irun"]),
        g("%20s%20s%20s", ["mass_inputunit_code", "length_inputunit_code",
                           "time_inputunit_code"]),
        g("%20s%20s%20s", ["mass_workunit_code", "length_workunit_code",
                           "time_workunit_code"]),
    ))
    cat.cartes["BEGIN"] = begin
    cat._par_alias["BEGIN"] = begin
    return cat


def _fenetre_deck(application, tmp_path, texte=DECK_INSERTION, contacts=None,
                  avec_begin=True, **options):
    """Fenêtre avec la bibliothèque donnée et un deck ouvert."""
    reglages = _reglages(tmp_path, **options)
    rk.enregistrer(rk.Bibliotheque(contacts=contacts if contacts is not None
                                   else [balistique()]),
                   reglages.contacts.bibliotheque)
    cat = catalogue_contacts()
    if avec_begin:
        _avec_begin(cat)
    fen = rad_gui.Fenetre(reglages, cat)
    chemin = tmp_path / "essai_0000.rad"
    chemin.write_text(texte, encoding="latin-1")
    fen.ouvrir(chemin)
    return fen


@pytest.fixture
def fenetre_deck(application, tmp_path):
    fen = _fenetre_deck(application, tmp_path)
    yield fen
    fen.close()


def _boite(fen):
    return BoiteInsertionContact(fen, fen.editeur.texte())


def _remplir(boite, projectile=(1,), cible=(2,)):
    boite.cocher("projectile", list(projectile))
    boite.cocher("cible", list(cible))


def test_commande_active_et_raccourci(fenetre_deck):
    assert fenetre_deck.action_inserer_contact.isEnabled()
    assert fenetre_deck.action_inserer_contact.shortcut().toString() == "Ctrl+Shift+K"


def test_commande_desactivee_sans_section(application, tmp_path):
    """G16 : mêmes cas de désactivation que l'éditeur (G15)."""
    fen = rad_gui.Fenetre(_reglages(tmp_path, contacts=False), catalogue_contacts())
    try:
        assert not fen.action_inserer_contact.isEnabled()
    finally:
        fen.close()


def test_pieces_et_identifiants_du_deck(fenetre_deck):
    """E12 et K5 : pièces recensées, identifiants libres au-dessus des bases."""
    boite = _boite(fenetre_deck)
    assert boite.listes_pieces["projectile"].count() == 3
    assert "Plaque" in boite.listes_pieces["cible"].item(1).text()
    ids = {cle: s.value() for cle, s in boite.saisies_ids.items()}
    assert ids[("groupe", "projectile:/SURF/PART/EXT")] == 102      # 101 est pris
    assert ids[("groupe", "cible:/SURF/PART/ALL")] == 103
    assert [ids[("interface", i.nom)] for i in balistique().interfaces] == [202, 203, 204]


def test_unites_lues_dans_le_begin(fenetre_deck):
    boite = _boite(fenetre_deck)
    assert boite.origine_unites.text().startswith("Read from /BEGIN")
    assert [s.text() for s in boite.saisies_unites] == ["Mg", "mm", "s"]


def test_unites_par_defaut_en_rouge(application, tmp_path):
    """E11 : sans /BEGIN lisible, défaut de rad_config.ini, signalé à vérifier."""
    fen = _fenetre_deck(application, tmp_path, avec_begin=False)
    try:
        boite = _boite(fen)
        assert "TO BE CHECKED" in boite.origine_unites.text()
        assert [s.text() for s in boite.saisies_unites] == ["Mg", "mm", "s"]
    finally:
        fen.close()


def test_sans_unites_insertion_impossible(application, tmp_path):
    fen = _fenetre_deck(application, tmp_path, avec_begin=False)
    try:
        fen.reglages.unites_par_defaut = ()
        boite = _boite(fen)
        _remplir(boite)
        assert any("Deck units" in m for m in boite.motifs_de_refus())
        assert not boite.bouton_inserer.isEnabled()
    finally:
        fen.close()


def test_aucune_piece_motifs_tous_ensemble(fenetre_deck):
    """E8 : les deux rôles vides sont signalés en une fois, Insérer grisé."""
    boite = _boite(fenetre_deck)
    motifs = boite.motifs_de_refus()
    assert len(motifs) == 2 and all("K8" in m for m in motifs)
    assert not boite.bouton_inserer.isEnabled() and boite.apercu.toPlainText() == ""


def test_apercu_compose_avec_les_pieces_choisies(fenetre_deck):
    boite = _boite(fenetre_deck)
    _remplir(boite, projectile=(1,), cible=(2, 7))
    assert boite.bouton_inserer.isEnabled()
    texte = boite.apercu.toPlainText()
    assert "/SURF/PART/EXT/102" in texte and "/INTER/TYPE19/204" in texte
    bloc_cible = texte.split("/SURF/PART/ALL/103")[1].splitlines()
    assert bloc_cible[2] == "         2         7"


def test_piece_dans_deux_roles_refusee(fenetre_deck):
    """K11 : décision 1 du 2026-10-27."""
    boite = _boite(fenetre_deck)
    _remplir(boite, projectile=(1, 2), cible=(2,))
    assert any("K11" in m and "2" in m for m in boite.motifs_de_refus())
    assert not boite.bouton_inserer.isEnabled()


def test_identifiant_en_conflit_refuse(fenetre_deck):
    """E10 : identifiant modifié vers un ID déjà pris dans le deck."""
    boite = _boite(fenetre_deck)
    _remplir(boite)
    boite.definir_identifiant("interface", "Projectile / cible", 201)
    assert any("déjà pris" in m for m in boite.motifs_de_refus())
    boite.definir_identifiant("interface", "Projectile / cible", 500)
    assert boite.motifs_de_refus() == []
    assert "/INTER/TYPE19/500" in boite.apercu.toPlainText()


def test_identifiants_en_double_entre_cartes_inserees(fenetre_deck):
    boite = _boite(fenetre_deck)
    _remplir(boite)
    boite.definir_identifiant("interface", "Auto-contact cible", 202)
    assert any("déjà attribué" in m for m in boite.motifs_de_refus())


def test_valeur_saisie_convertie_et_recette_intacte(fenetre_deck):
    """E9 : la valeur saisie sert à l'insertion, la recette ne change pas."""
    boite = _boite(fenetre_deck)
    _remplir(boite)
    boite.definir_valeur("frottement", "0,3")             # virgule acceptée
    assert "0.3" in boite.apercu.toPlainText()
    assert fenetre_deck.bibliotheque_contacts.contacts == [balistique()]
    relu, _ = rk.charger(fenetre_deck.chemin_contacts)
    assert relu.contacts[0].parametres[0].defaut == 0.15


def test_valeur_illisible_refusee(fenetre_deck):
    boite = _boite(fenetre_deck)
    _remplir(boite)
    boite.definir_valeur("gap_mini", "abc")
    assert "is not a number" in boite.motifs_de_refus()[0]


def test_valeur_videe_laissee_blanche_et_signalee(fenetre_deck):
    boite = _boite(fenetre_deck)
    _remplir(boite)
    boite.definir_valeur("frottement", "")
    assert boite.bouton_inserer.isEnabled()
    assert "Frottement" in boite.motifs.text()
    assert "0.15" not in boite.apercu.toPlainText()


def test_recette_incomplete_grisee(application, tmp_path):
    """Une recette à problèmes est listée mais non choisissable."""
    incomplete = copy.deepcopy(balistique())
    incomplete.nom = "Brouillon"
    incomplete.interfaces = []
    fen = _fenetre_deck(application, tmp_path, contacts=[incomplete, balistique()])
    try:
        boite = _boite(fen)
        # Bibliothèque triée par nom : Balistique (0), Brouillon (1).
        modele = boite.choix_recette.model()
        assert modele.item(0).isEnabled() and not modele.item(1).isEnabled()
        assert boite.recette().nom == "Balistique"
        assert "interface" in boite.choix_recette.itemData(1, Qt.ItemDataRole.ToolTipRole)
    finally:
        fen.close()


def test_seulement_des_recettes_incompletes(application, tmp_path):
    incomplete = copy.deepcopy(balistique())
    incomplete.interfaces = []
    fen = _fenetre_deck(application, tmp_path, contacts=[incomplete])
    try:
        boite = _boite(fen)
        assert boite.recette() is None
        assert "No usable recipe" in boite.motifs_de_refus()[0]
        assert not boite.bouton_inserer.isEnabled()
    finally:
        fen.close()


def test_filtre_garde_les_pieces_cochees(fenetre_deck):
    boite = _boite(fenetre_deck)
    liste = boite.listes_pieces["cible"]
    boite.cocher("cible", [7])
    boite._filtrer(liste, "plaque")
    caches = [liste.item(r).isHidden() for r in range(liste.count())]
    assert caches == [True, False, False]                 # 7 cochée : visible


def test_insertion_au_curseur_une_seule_annulation(fenetre_deck, monkeypatch):
    """G16 + G10 : bloc posé à la ligne du curseur, Ctrl+Z le retire entier."""
    def executer(boite):
        _remplir(boite)
        boite.accept()
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(BoiteInsertionContact, "exec", executer)
    editeur = fenetre_deck.editeur
    avant = editeur.texte()
    ligne_end = avant.split("\n").index("/END")
    editeur.gotoPos(editeur.positionFromLine(ligne_end))          # colonne 0
    fenetre_deck.inserer_contact()
    apres = editeur.texte()
    lignes = apres.split("\n")
    assert lignes[ligne_end] == "/SURF/PART/EXT/102"
    # Le tampon ne garde pas le saut de ligne final (rad_fichier le restitue).
    assert lignes[-1] == "/END" and apres.count("/INTER/TYPE19/") == 3
    editeur.undo()
    assert editeur.texte() == avant


def test_insertion_annulee_ne_change_rien(fenetre_deck, monkeypatch):
    monkeypatch.setattr(BoiteInsertionContact, "exec",
                        lambda self: QDialog.DialogCode.Rejected)
    avant = fenetre_deck.editeur.texte()
    fenetre_deck.inserer_contact()
    assert fenetre_deck.editeur.texte() == avant


def test_insertion_sans_fichier_ouvert(fenetre, sans_dialogue, monkeypatch):
    appels = []
    monkeypatch.setattr(BoiteInsertionContact, "exec", lambda self: appels.append(1))
    fenetre.inserer_contact()
    assert appels == []


def test_insertion_bibliotheque_vide(application, tmp_path, monkeypatch):
    appels = []
    monkeypatch.setattr(BoiteInsertionContact, "exec", lambda self: appels.append(1))
    fen = _fenetre_deck(application, tmp_path, contacts=[])
    try:
        fen.inserer_contact()
        assert appels == []
    finally:
        fen.close()


def test_accept_refuse_tant_qu_il_manque_quelque_chose(fenetre_deck, sans_dialogue):
    boite = _boite(fenetre_deck)
    boite.accept()
    assert boite.texte is None and any("K8" in t for t in sans_dialogue)

