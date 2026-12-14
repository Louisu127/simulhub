"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Préparer l'interpréteur Python « embeddable » officiel (python.org, archive
`python-3.x.y-embed-amd64.zip`) placé dans `RadEdit\\python\\`, pour que
RadEdit puisse s'y installer et y tourner. Appelé par
`Installer_dependances.bat`, en deux commandes SÉPARÉES :

    python rad_installation.py pth      corrige le fichier python3XX._pth
    python rad_installation.py pip      installe pip s'il manque

Deux processus distincts parce que le fichier `._pth` n'est lu qu'au
démarrage de Python : la correction faite par la première commande ne vaut
que pour les suivantes.

POURQUOI CE MODULE EXISTE (0.20)
--------------------------------
Jusqu'à la 0.19, RadEdit tournait dans un WinPython (`RadEdit\\WPy64-xxxxx\\`),
qui est un Python complet. Le Python embeddable est volontairement réduit, et
deux de ses réglages par défaut empêchent RadEdit de fonctionner :

  1. Le fichier `python3XX._pth`, à côté de python.exe, met Python en MODE
     ISOLÉ : le dossier du script lancé n'est PLUS ajouté aux chemins
     d'import. `pythonw.exe rad_gui.py` ne trouve alors ni rad_cartes, ni
     rad_deck, ni aucun autre module de RadEdit. Vérifié le 2026-10-27 en
     reproduisant ce fichier : « ModuleNotFoundError », quel que soit le
     dossier courant. Correction : ajouter une ligne `..` — les chemins du
     `._pth` sont relatifs à son propre dossier, donc `..` désigne le dossier
     de RadEdit.
  2. La ligne `import site` y est commentée : pas de site-packages, donc ni
     pip ni aucun paquet installé (PySide6…) ne serait visible. Correction :
     la décommenter.

  Et pip n'est pas livré : il s'installe avec get-pip.py (bootstrap.pypa.io).

PLACE DANS L'ARCHITECTURE
-------------------------
Hors de l'application : aucun autre module de RadEdit ne l'importe, et il
n'importe que la bibliothèque standard. Il doit pouvoir tourner AVANT que
site-packages existe, et avant que le `._pth` soit corrigé (il est alors
lancé par son chemin complet, ce qui suffit pour lui-même).

INVARIANTS
----------
  B1  LA CORRECTION DU ._pth EST IDEMPOTENTE ET N'ENLÈVE RIEN : elle ajoute
      `..` s'il manque et décommente `import site` s'il est commenté. Les
      autres lignes (zip de la bibliothèque standard, `.`) restent telles
      quelles, dans le même ordre. Relancer l'installeur ne change plus rien.
  B2  LE FICHIER D'ORIGINE EST GARDÉ une fois, en `python3XX._pth.original`,
      et jamais écrasé ensuite : c'est la référence pour revenir en arrière.
  B3  PAS DE ._pth, RIEN À FAIRE : ce n'est pas un Python embeddable
      (WinPython, installation classique). Le module le dit et sort sans
      erreur. PLUSIEURS ._pth : refus, on ne choisit pas au hasard.
  B4  get-pip.py LOCAL D'ABORD. S'il est posé dans le dossier de RadEdit, il
      est utilisé tel quel, sans réseau (poste sans accès Internet, ou proxy
      d'entreprise). Sinon il est téléchargé ; en cas d'échec, le message dit
      où le télécharger et où le poser.
  B5  Codes de retour : 0 réussi (ou rien à faire), 1 échec. Le .bat s'arrête
      au premier échec.

Le préfixe B (« bootstrap ») est propre à ce module. « I » était pris par
hub_core dans SimulHub.
================================================================================
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

__version__ = "0.1"

URL_GET_PIP = "https://bootstrap.pypa.io/get-pip.py"
LIGNE_PARENT = ".."
LIGNE_SITE = "import site"


class ErreurInstallation(Exception):
    """Préparation impossible ; le message est destiné à l'utilisateur."""


# =============================================================================
# Fichier ._pth (B1 à B3)
# =============================================================================

def trouver_pth(dossier_python: Path) -> Path | None:
    """Le fichier python3XX._pth du dossier de l'interpréteur, ou None (B3).

    Lève ErreurInstallation s'il y en a plusieurs.
    """
    candidats = sorted(Path(dossier_python).glob("python*._pth"))
    if len(candidats) > 1:
        raise ErreurInstallation(
            f"Plusieurs fichiers ._pth dans {dossier_python} : "
            + ", ".join(c.name for c in candidats)
            + ". Un seul est attendu (celui de l'archive embeddable)."
        )
    return candidats[0] if candidats else None


def corriger_pth(texte: str) -> tuple[str, list[str]]:
    """Texte corrigé du ._pth et liste des changements faits (B1).

    - `#import site` ou `# import site` devient `import site` ;
    - `..` est ajouté s'il manque, juste avant `import site` (ou à la fin).
    Une ligne vide ou un commentaire quelconque est conservé tel quel.
    """
    lignes = texte.splitlines()
    changements: list[str] = []

    rang_site = None
    for rang, ligne in enumerate(lignes):
        nue = ligne.strip()
        if nue == LIGNE_SITE:
            rang_site = rang
            break
        if nue.startswith("#") and nue.lstrip("#").strip() == LIGNE_SITE:
            lignes[rang] = LIGNE_SITE
            rang_site = rang
            changements.append("« import site » activé (site-packages, donc pip et PySide6)")
            break
    if rang_site is None:
        lignes.append(LIGNE_SITE)
        rang_site = len(lignes) - 1
        changements.append("« import site » ajouté (site-packages, donc pip et PySide6)")

    if not any(l.strip() == LIGNE_PARENT for l in lignes):
        lignes.insert(rang_site, LIGNE_PARENT)
        changements.append("« .. » ajouté (les modules de RadEdit deviennent importables)")

    return "\n".join(lignes) + "\n", changements


def preparer_pth(dossier_python: Path) -> list[str]:
    """Corrige le ._pth sur le disque (B1, B2). Retourne les messages à afficher."""
    chemin = trouver_pth(dossier_python)
    if chemin is None:
        return [f"Aucun fichier ._pth dans {dossier_python} : ce n'est pas un Python "
                "embeddable, rien à corriger."]
    texte = chemin.read_text(encoding="utf-8")
    nouveau, changements = corriger_pth(texte)
    if not changements:
        return [f"{chemin.name} déjà prêt, inchangé."]
    original = chemin.with_name(chemin.name + ".original")
    if not original.exists():                                   # B2 : une seule fois
        original.write_text(texte, encoding="utf-8")
    # Écriture atomique : fichier temporaire dans le même dossier, puis remplacement.
    descripteur, temporaire = tempfile.mkstemp(dir=chemin.parent, suffix=".tmp")
    try:
        with os.fdopen(descripteur, "w", encoding="utf-8", newline="\r\n") as flux:
            flux.write(nouveau)
        os.replace(temporaire, chemin)
    except OSError as erreur:
        Path(temporaire).unlink(missing_ok=True)
        raise ErreurInstallation(f"Écriture de {chemin} impossible : {erreur}") from erreur
    return [f"{chemin.name} corrigé :"] + [f"  - {c}" for c in changements] + [
        f"  (original conservé dans {original.name})"]


# =============================================================================
# pip (B4)
# =============================================================================

def pip_present() -> bool:
    """Vrai si pip est importable dans CE processus."""
    import importlib.util
    return importlib.util.find_spec("pip") is not None


def obtenir_get_pip(dossier_local: Path, destination: Path) -> tuple[Path, str]:
    """(chemin de get-pip.py, provenance). Local d'abord, sinon téléchargé (B4)."""
    local = Path(dossier_local) / "get-pip.py"
    if local.is_file():
        return local, f"fichier local {local}"
    try:
        with urllib.request.urlopen(URL_GET_PIP, timeout=60) as reponse:
            contenu = reponse.read()
    except OSError as erreur:
        raise ErreurInstallation(
            f"Téléchargement de get-pip.py impossible ({erreur}).\n"
            f"Le télécharger à la main depuis {URL_GET_PIP}\n"
            f"et le poser dans {dossier_local}, puis relancer l'installeur."
        ) from erreur
    destination.write_bytes(contenu)
    return destination, URL_GET_PIP


def installer_pip(dossier_radedit: Path) -> list[str]:
    """Installe pip dans l'interpréteur courant s'il manque."""
    if pip_present():
        return ["pip déjà présent."]
    dossier_python = Path(sys.executable).parent
    chemin, provenance = obtenir_get_pip(dossier_radedit, dossier_python / "get-pip.py")
    messages = [f"Installation de pip ({provenance})…"]
    retour = subprocess.call([sys.executable, str(chemin), "--no-warn-script-location"])
    if chemin.parent == dossier_python:
        chemin.unlink(missing_ok=True)               # le téléchargé ne sert qu'une fois
    if retour != 0:
        raise ErreurInstallation(f"get-pip.py a échoué (code {retour}).")
    return messages + ["pip installé."]


# =============================================================================
# Point d'entrée (B5)
# =============================================================================

def main(argv: list[str] | None = None) -> int:
    """`pth` ou `pip`. Retourne 0 si réussi, 1 sinon (B5)."""
    argv = sys.argv[1:] if argv is None else argv
    dossier_radedit = Path(__file__).resolve().parent
    dossier_python = Path(sys.executable).parent
    try:
        if argv == ["pth"]:
            messages = preparer_pth(dossier_python)
        elif argv == ["pip"]:
            messages = installer_pip(dossier_radedit)
        else:
            print("Usage : python rad_installation.py pth|pip")
            return 1
    except ErreurInstallation as erreur:
        print(f"ERREUR : {erreur}")
        return 1
    for message in messages:
        print(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
