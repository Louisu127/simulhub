# -*- coding: utf-8 -*-
"""SimulHub — test_hub_dependances.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-20)

ID1–ID3 Vérifier les sondes du lanceur à partir de modules factices et,
sous Windows, les parcours du fichier de commandes avec pip simulé.
Aucun téléchargement, aucune modification du Python de la machine.
"""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile
import unittest

__version__ = "1.0"
RACINE = Path(__file__).resolve().parents[1]
SCRIPT = (RACINE / "Installer_dependances.bat").read_text(encoding="ascii")
SONDES = re.findall(r'^"%PYTHON%" %1 -c "([^"]+)"$', SCRIPT, re.MULTILINE)


class SondesQt(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.racine = Path(dossier.name)
        self.qt = self.racine / "PySide6"
        self.qt.mkdir()
        (self.qt / "__init__.py").write_text("__version__ = 'essai'")
        (self.qt / "QtCore.py").write_text("def qVersion(): return 'essai'")
        for module in ("QtWidgets", "QtGui", "QtSvg"):
            (self.qt / (module + ".py")).touch()
        (self.racine / "pyside6_scintilla.py").write_text("class ScintillaEdit: pass")

    def sonder(self, rang=0):
        # Certains Python embarqués ajoutent site-packages même avec -S.
        # Limiter la recherche aux modules factices, y compris si Qt est installé.
        code = "import sys; sys.path[:] = [sys.argv[1]]; " + SONDES[rang]
        return subprocess.run([sys.executable, "-E", "-S", "-c", code, str(self.racine)], cwd=self.racine,
                              capture_output=True, text=True, timeout=15)

    def test_imports_complets(self):
        self.assertEqual(len(SONDES), 2)
        for rang in range(2):
            resultat = self.sonder(rang)
            self.assertEqual(resultat.returncode, 0, resultat.stderr)
            self.assertIn("OK", resultat.stdout)

    def test_espace_de_noms_incomplet(self):
        (self.qt / "__init__.py").unlink()
        resultat = self.sonder()
        self.assertNotEqual(resultat.returncode, 0)
        self.assertIn("__version__", resultat.stderr)
        self.assertIn("None", resultat.stdout)

    def test_dll_absente_malgre_la_version(self):
        (self.qt / "QtCore.py").write_text("raise ImportError('DLL load failed')")
        resultat = self.sonder()
        self.assertNotEqual(resultat.returncode, 0)
        self.assertIn("DLL load failed", resultat.stderr)
        self.assertIn("__init__.py", resultat.stdout)

    def test_svg_et_scintilla(self):
        (self.qt / "QtSvg.py").unlink()
        self.assertIn("QtSvg", self.sonder().stderr)
        (self.racine / "pyside6_scintilla.py").unlink()
        self.assertIn("pyside6_scintilla", self.sonder(1).stderr)

    def test_dossier_local_masquant_qt(self):
        paquets = self.racine / "paquets"
        paquets.mkdir()
        self.qt.rename(paquets / "PySide6")
        (self.racine / "PySide6.py").write_text("raise ImportError('masque local')")
        self.assertIn("masque local", self.sonder().stderr)
        code = ("import sys, os; assert sys.flags.isolated; "
                "assert os.getcwd() not in sys.path and '' not in sys.path; "
                "sys.path.insert(0, sys.argv[1]); " + SONDES[0])
        isole = subprocess.run([sys.executable, "-I", "-S", "-c", code, str(paquets)], cwd=self.racine,
                               capture_output=True, text=True, timeout=15)
        self.assertEqual(isole.returncode, 0, isole.stderr)

    def test_reparation_ciblee(self):
        commande, = [l for l in SCRIPT.splitlines() if "--force-reinstall" in l]
        self.assertIn(' -I -m pip install ', commande)
        self.assertIn("--no-cache-dir", commande)
        self.assertTrue(commande.endswith('-c "%DOSSIER%requirements-bureau.txt" PySide6 pyside6-scintilla'))
        self.assertLess(SCRIPT.index("call :verifier_qt -I"), SCRIPT.index("choice /C ON"))
        self.assertLess(SCRIPT.index("choice /C ON"), SCRIPT.index(commande))
        self.assertIn("call :verifier_qt", SCRIPT.split(commande)[1])


@unittest.skipUnless(os.name == "nt", "Exécution du .bat réservée à Windows")
class InstallationWindows(unittest.TestCase):
    def test_parcours(self):
        for cas, code, reparations in (("normal", 0, 0), ("masque", 1, 0), ("refus", 1, 0),
                                       ("repare", 0, 1), ("echec", 1, 1), ("autre", 1, 0)):
            with self.subTest(cas=cas), tempfile.TemporaryDirectory(prefix="SimulHub test ") as dossier:
                racine = Path(dossier)
                (racine / "_trouver_python.bat").write_text("@exit /b 0\n")
                # Remplacer toutes les invocations, y compris le choix utilisateur.
                simulation = '"%INTERPRETEUR_TEST%" -I -S sonde.py'
                contenu = SCRIPT.replace('"%PYTHON%"', simulation)
                contenu = re.sub(r"^choice .*", simulation + " choix", contenu, flags=re.MULTILINE)
                (racine / "essai.bat").write_text(contenu.replace("\npause\n", "\n"), encoding="ascii")
                (racine / "sonde.py").write_text("""
import os, sys
from pathlib import Path
cas = os.environ['CAS_TEST']
args = sys.argv[1:]
marque = Path('reparation')
if 'choix' in args:
    sys.exit(2 if cas == 'refus' else 1)
if '--force-reinstall' in args:
    with marque.open('a') as f:
        f.write('x')
    sys.exit(int(cas == 'echec'))
if 'QtCore' in args[-1] and cas not in ('normal', 'autre') and not marque.exists():
    sys.exit(int(cas != 'masque' or '-I' not in args))
if 'import numpy' in args[-1] and cas == 'autre':
    sys.exit(1)
""", encoding="ascii")
                env = dict(os.environ, CAS_TEST=cas, INTERPRETEUR_TEST=sys.executable)
                resultat = subprocess.run(["cmd.exe", "/d", "/c", "essai.bat"], cwd=racine, env=env,
                                          capture_output=True, timeout=60, stdin=subprocess.DEVNULL)
                self.assertEqual(resultat.returncode, code, resultat.stdout + resultat.stderr)
                marque = racine / "reparation"
                self.assertEqual(marque.stat().st_size if marque.exists() else 0, reparations)
