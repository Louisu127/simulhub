"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_gui.py 0.18 (import / export)
================================================================================

Version de ce fichier : 0.2 (2026-12-16 : textes attendus en anglais) ; 0.1 (2026-11-16), livrée avec rad_gui.py 0.18 et
rad_materiaux.py 0.6.

Ce qui est testé : G19, l'échange de matériaux depuis l'éditeur de
bibliothèque (BoiteBibliotheque).
  - l'import va dans la copie de travail, rien n'est écrit avant
    « Enregistrer », le fichier importé n'est pas modifié ;
  - la boîte d'import, acceptée telle quelle, renomme et ne remplace jamais ;
    « Remplacer » n'est proposé que pour un nom déjà pris ;
  - importer la bibliothèque en service dans elle-même est refusé ;
  - l'export écrit les matériaux cochés, fiche en cours comprise, et refuse la
    bibliothèque comme cible.

Les règles elles-mêmes (plan, renommage, unités) sont testées sans Qt dans
test_rad_materiaux.py ; ici on vérifie seulement que l'interface les applique.

POURQUOI UN PARENT FACTICE
--------------------------
Même raison que test_rad_gui_series.py : BoiteBibliotheque ne lit de sa
fenêtre que le schéma, la liste des matériaux, le chemin de la bibliothèque et
une méthode d'enregistrement. Le parent factice écrit VRAIMENT dans un fichier
de tmp_path, pour vérifier ce qui est (ou n'est pas) écrit. Le
`rad_materiaux.json` du dossier n'est jamais lu ni écrit.
================================================================================
"""

from __future__ import annotations

__version__ = "0.3"  # 0.3 (2026-12-18) : imports vers radcoeur, chantier R

import copy
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="interface non installée")
pytest.importorskip("pyside6_scintilla", reason="composant Scintilla non installé")

from PySide6.QtCore import Qt                           # noqa: E402
from PySide6.QtWidgets import (                         # noqa: E402
    QApplication,
    QDialog,
    QFileDialog,
    QMessageBox,
    QWidget,
)

import rad_gui                                          # noqa: E402
from radcoeur import rad_materiaux as rm                              # noqa: E402
import test_rad_materiaux as essais                     # noqa: E402


# =============================================================================
# Contexte
# =============================================================================

@pytest.fixture(scope="session")
def application():
    """Une seule QApplication pour toute la session : Qt n'en admet pas deux."""
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def messages(monkeypatch):
    """Neutralise les boîtes modales et collecte leur texte."""
    vus: list[str] = []

    def noter(_parent, _titre, texte, *a, **k):
        vus.append(texte)

    for nom in ("warning", "information", "critical"):
        monkeypatch.setattr(QMessageBox, nom, staticmethod(noter))
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard))
    return vus


class ParentFactice(QWidget):
    """Ce que BoiteBibliotheque lit de la fenêtre, avec une vraie écriture."""

    def __init__(self, materiaux, chemin_bibliotheque: Path):
        super().__init__()
        self.schema = essais.SCHEMA
        self.materiaux = materiaux
        self.chemin_bibliotheque = chemin_bibliotheque
        self.document = None
        rm.enregistrer_bibliotheque(materiaux, chemin_bibliotheque)

    def enregistrer_materiaux(self, materiaux) -> bool:
        rm.enregistrer_bibliotheque(materiaux, self.chemin_bibliotheque)
        self.materiaux = copy.deepcopy(materiaux)
        return True


@pytest.fixture
def fenetre(application, tmp_path):
    fen = ParentFactice([essais.acier()], tmp_path / "rad_materiaux.json")
    yield fen
    fen.close()


@pytest.fixture
def boite(fenetre):
    b = rad_gui.BoiteBibliotheque(fenetre)
    yield b
    b.modifie = False           # pas de question à la fermeture
    b.close()


def _echange(chemin: Path, materiaux) -> Path:
    rm.exporter(materiaux, chemin)
    return chemin


def noms(boite) -> list[str]:
    return [m.nom for m in boite.materiaux]


# =============================================================================
# Import
# =============================================================================

def test_importer_ajoute_a_la_copie_sans_ecrire(boite, fenetre, tmp_path):
    """G19, M11 : la bibliothèque n'est écrite qu'à « Enregistrer », la source jamais."""
    source = _echange(tmp_path / "e.json", [essais.mousse_law62()])
    avant_source = source.read_bytes()
    avant_biblio = fenetre.chemin_bibliotheque.read_bytes()
    assert boite.importer(chemin=source, actions=[rm.IMPORT_AJOUTER])
    assert set(noms(boite)) == {essais.acier().nom, "Mousse LAW62 essai"}
    assert boite.modifie and boite.courant == "Mousse LAW62 essai"
    assert "To be saved" in boite.etat.text()
    assert fenetre.chemin_bibliotheque.read_bytes() == avant_biblio
    assert source.read_bytes() == avant_source
    assert boite.enregistrer()
    relus, _ = rm.charger_bibliotheque(essais.SCHEMA, fenetre.chemin_bibliotheque)
    assert {m.nom for m in relus} == set(noms(boite))


def test_boite_d_import_acceptee_telle_quelle_renomme(boite, tmp_path, monkeypatch):
    """Nom déjà pris : la boîte propose « (importé) » par défaut, jamais le remplacement."""
    source = _echange(tmp_path / "e.json", [essais.acier()])
    vues = {}

    def accepter(self):
        vues["actions"] = [self.choix[0].itemData(i) for i in range(self.choix[0].count())]
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(rad_gui.BoiteImportMateriaux, "exec", accepter)
    assert boite.importer(chemin=source)
    assert vues["actions"][0] == rm.IMPORT_RENOMMER
    assert rm.IMPORT_REMPLACER in vues["actions"]
    assert f"{essais.acier().nom} (importé)" in noms(boite)
    assert len(boite.materiaux) == 2


def test_remplacement_choisi_explicitement(boite, tmp_path):
    nouveau = essais.acier()
    nouveau.description = "version importée"
    source = _echange(tmp_path / "e.json", [nouveau])
    assert boite.importer(chemin=source, actions=[rm.IMPORT_REMPLACER])
    assert len(boite.materiaux) == 1
    assert boite.materiaux[0].description == "version importée"
    assert "1 replaced" in boite.etat.text()


def test_boite_d_import_n_offre_pas_le_remplacement_a_un_nouveau(boite):
    lignes = rm.planifier_import(boite.materiaux, [essais.mousse_law62()])
    choix = rad_gui.BoiteImportMateriaux(boite, lignes)
    try:
        actions = [choix.choix[0].itemData(i) for i in range(choix.choix[0].count())]
        assert actions == [rm.IMPORT_AJOUTER, rm.IMPORT_IGNORER]
        assert choix.actions() == [rm.IMPORT_AJOUTER]
    finally:
        choix.close()


def test_importer_la_bibliotheque_elle_meme_refuse(boite, fenetre, messages):
    """Cas limite : tout reviendrait en double sous « (importé) »."""
    assert not boite.importer(chemin=fenetre.chemin_bibliotheque)
    assert noms(boite) == [essais.acier().nom] and not boite.modifie
    assert any("in use" in m for m in messages)


def test_importer_fichier_illisible_ne_change_rien(boite, tmp_path, messages):
    source = tmp_path / "abime.json"
    source.write_text("{pas du json", encoding="utf-8")
    assert not boite.importer(chemin=source)
    assert noms(boite) == [essais.acier().nom] and not boite.modifie
    assert any("JSON valide" in m for m in messages)


def test_importer_annule_ne_change_rien(boite, tmp_path, monkeypatch):
    source = _echange(tmp_path / "e.json", [essais.mousse_law62()])
    monkeypatch.setattr(rad_gui.BoiteImportMateriaux, "exec",
                        lambda self: QDialog.DialogCode.Rejected)
    assert not boite.importer(chemin=source)
    assert noms(boite) == [essais.acier().nom] and not boite.modifie


def test_import_signale_les_valeurs_retirees(boite, tmp_path):
    """M3 : la ligne d'état dit qu'une valeur a été retirée, en couleur d'alerte."""
    source = tmp_path / "unites.json"
    source.write_text('{"format": 4, "materiaux": [{"nom": "Douteux", "valeurs": '
                      '{"module_young": {"valeur": 1, "unite": "furlong"}}}]}',
                      encoding="utf-8")
    assert boite.importer(chemin=source, actions=[rm.IMPORT_AJOUTER])
    assert "1 value(s) removed" in boite.etat.text()
    assert "color" in boite.etat.styleSheet()
    importe = next(m for m in boite.materiaux if m.nom == "Douteux")
    assert "module_young" not in importe.valeurs


# =============================================================================
# Export
# =============================================================================

def test_exporter_comprend_la_fiche_en_cours(boite, tmp_path):
    """La fiche affichée est relue avant l'export : on exporte ce qu'on voit."""
    boite.description.setText("modifiée, non enregistrée")
    cible = tmp_path / "sortie.json"
    assert boite.exporter(chemin=cible, noms=[essais.acier().nom])
    relu = rm.lire_echange(essais.SCHEMA, cible).materiaux
    assert [m.description for m in relu] == ["modifiée, non enregistrée"]
    assert "unsaved changes included" in boite.etat.text()


def test_exporter_par_les_boites(boite, tmp_path, monkeypatch):
    """Chemin complet : boîte de choix acceptée, nom sans extension complété."""
    monkeypatch.setattr(rad_gui.BoiteExportMateriaux, "exec",
                        lambda self: QDialog.DialogCode.Accepted)
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a, **k: (str(tmp_path / "sortie"), "")))
    assert boite.exporter()
    relu = rm.lire_echange(essais.SCHEMA, tmp_path / "sortie.json").materiaux
    assert [m.nom for m in relu] == [essais.acier().nom]


def test_exporter_sur_la_bibliotheque_refuse(boite, fenetre, messages):
    """M1 : la bibliothèque n'est pas remplacée par un extrait."""
    avant = fenetre.chemin_bibliotheque.read_bytes()
    assert not boite.exporter(chemin=fenetre.chemin_bibliotheque,
                              noms=[essais.acier().nom])
    assert fenetre.chemin_bibliotheque.read_bytes() == avant
    assert any("Export refusé" in m for m in messages)


def test_boite_export_coche_le_materiau_courant(boite):
    choix = rad_gui.BoiteExportMateriaux(boite, [essais.acier(), essais.mousse_law62()],
                                         essais.acier().nom)
    try:
        assert [m.nom for m in choix.selection()] == [essais.acier().nom]
        choix.tout(Qt.CheckState.Checked)
        assert len(choix.selection()) == 2
        choix.tout(Qt.CheckState.Unchecked)
        assert choix.selection() == []
    finally:
        choix.close()
