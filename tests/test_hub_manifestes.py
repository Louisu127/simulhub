# -*- coding: utf-8 -*-
"""Manifestes pip : installation compatible et mises à jour sans réseau."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from coeur import hub_maj
import maj_simulhub

RACINE = Path(__file__).resolve().parents[1]


def lignes(chemin):
    return [l.strip() for l in chemin.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]


class Manifestes(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dossier = Path(d.name)

    def version(self, nom, moderne=False, paquet="numpy"):
        p = self.dossier / nom
        p.mkdir()
        (p / "VERSION").write_text("7.5\n", encoding="utf-8")
        (p / "hub_config.ini").write_text("[general]\n", encoding="utf-8")
        if moderne:
            (p / "requirements.txt").write_text(paquet+"\n", encoding="utf-8")
            (p / "requirements-bureau.txt").write_text("-r requirements.txt\n", encoding="utf-8")
        else:
            (p / "requirements-bureau.txt").write_text(paquet+"\n", encoding="utf-8")
        return p

    def appliquer(self, source, cible):
        return hub_maj.appliquer(source, cible, ["_maj"], hub_maj.Installee())

    def test_manifestes_utilises(self):
        self.assertEqual(lignes(RACINE / "requirements-bureau.txt"), ["-r requirements.txt"])
        deps = lignes(RACINE / "requirements.txt")
        self.assertIn("PySide6>=6.12,<6.13", deps)
        self.assertIn("pyside6-scintilla==5.6.9.0", deps)
        self.assertIn("gmsh>=5.0,<6", deps)
        self.assertEqual(len(deps), len(set(deps)))
        script = (RACINE / "Installer_dependances.bat").read_text(encoding="ascii")
        self.assertIn('-r "%DOSSIER%requirements.txt"', script)
        self.assertIn('-c "%DOSSIER%requirements.txt"', script)
        self.assertIn('requirements.txt', (RACINE / "installeur/SimulHub.iss").read_text(encoding="utf-8-sig"))
        for dossier in ("simulhub", "radedit"):
            chemin = RACINE / "serveur/docker" / dossier
            self.assertTrue((chemin / "requirements.txt").is_file())
            docker = (chemin / "Dockerfile").read_text(encoding="utf-8")
            self.assertIn(f"COPY serveur/docker/{dossier}/requirements.txt /tmp/requirements.txt", docker)
            self.assertIn("-r /tmp/requirements.txt", docker)
        self.assertEqual(lignes(RACINE / "serveur/docker/radedit/requirements.txt"),
                         ["trame>=4.0", "trame-vuetify>=3.3", "trame-code>=1.3"])

    def test_ancien_manifeste_inchange_et_change(self):
        cible = self.version("ancien")
        self.assertFalse(self.appliquer(self.version("idem"), cible).dependances_changees)
        self.assertTrue(self.appliquer(self.version("maj", paquet="numpy>=2"), cible).dependances_changees)

    def test_migration_et_modifications_futures(self):
        cible = self.version("ancien")
        v1 = self.version("v1", True)
        self.assertTrue(self.appliquer(v1, cible).dependances_changees)
        self.assertEqual(hub_maj.fichier_dependances(cible).name, "requirements.txt")
        self.assertFalse(self.appliquer(self.version("idem", True), cible).dependances_changees)
        self.assertTrue(self.appliquer(self.version("v2", True, "numpy>=2"), cible).dependances_changees)

    def test_migration_et_retour_arriere(self):
        cible = self.version("ancien")
        self.appliquer(self.version("v1", True), cible)
        sauvegarde = hub_maj.sauvegardes(cible)[0]
        self.assertEqual(hub_maj.fichier_dependances(sauvegarde).name, "requirements-bureau.txt")
        self.assertTrue(self.appliquer(sauvegarde, cible).dependances_changees)
        self.assertFalse((cible / "requirements.txt").exists())
        self.assertEqual(lignes(cible / "requirements-bureau.txt"), ["numpy"])

    def test_processus_pip_choisit_version_installee_et_version_restaurée(self):
        cible = self.version("ancien")
        source = self.version("v1", True)
        with patch.object(maj_simulhub, "motifs", return_value=["_maj"]), \
             patch.object(maj_simulhub.subprocess, "run",
                          return_value=SimpleNamespace(stdout="", stderr="", returncode=0)) as run:
            args = ["--cible", str(cible), "--source", str(source), "--sans-relance"]
            self.assertEqual(maj_simulhub.principal(args), 0)
            self.assertEqual(run.call_args.args[0][-2:], ["-r", str(cible / "requirements.txt")])
            sauvegarde = hub_maj.sauvegardes(cible)[0]
            args = ["--cible", str(cible), "--source", str(sauvegarde), "--retour", "--sans-relance"]
            self.assertEqual(maj_simulhub.principal(args), 0)
            self.assertEqual(run.call_args.args[0][-2:], ["-r", str(cible / "requirements-bureau.txt")])


if __name__ == "__main__":
    unittest.main()
