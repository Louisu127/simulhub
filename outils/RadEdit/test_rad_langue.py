"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_langue.py
================================================================================

rad_langue.py est une COPIE du module de langue de SimulHub
(coeur/hub_langue.py), testé en détail par tests/test_hub_langue.py de
SimulHub, qui vérifie aussi que les deux copies sont identiques. Ces tests-ci
protègent ce qui compte pour RadEdit seul, autonome :
  - la copie se charge sans rien importer de SimulHub ;
  - le catalogue livré de RadEdit (langues/<code>/LC_MESSAGES/radedit.po) se
    charge sans message ;
  - sans catalogue, le français revient (LG2).
================================================================================
"""

from __future__ import annotations

# Version de ce fichier de tests : celle du module qu'il protège.
__version__ = "1.0"

from pathlib import Path

import rad_langue

ICI = Path(__file__).resolve().parent
LANGUES = ICI / "langues"


def test_catalogues_livres_se_chargent_sans_message():
    langues = rad_langue.langues_disponibles(LANGUES, "radedit")
    assert langues[0] == "fr"
    for langue in langues:
        assert rad_langue.charger(LANGUES, "radedit", langue).messages == []


def test_sans_catalogue_le_francais_revient(tmp_path):
    catalogue = rad_langue.charger(tmp_path, "radedit", "en")
    assert catalogue.tr("Insérer un matériau…") == "Insérer un matériau…"
    assert catalogue.messages        # absence signalée, pas avalée (LG5)


def test_traduction_simple(tmp_path):
    chemin = rad_langue.chemin_po(tmp_path, "radedit", "en")
    chemin.parent.mkdir(parents=True)
    chemin.write_text('msgid "Enregistrer"\nmsgstr "Save"\n', encoding="utf-8")
    rad_langue.installer(rad_langue.charger(tmp_path, "radedit", "en"))
    try:
        assert rad_langue.tr("Enregistrer") == "Save"
    finally:
        rad_langue.installer(rad_langue.Catalogue())
