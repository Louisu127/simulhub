# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — outils/langues/maj_catalogues.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-16)
================================================================================

Outil de DÉVELOPPEMENT (jamais appelé par SimulHub ni RadEdit) : met à jour les
catalogues .po à partir du code.

    python outils/langues/maj_catalogues.py simulhub        (depuis la racine)
    python outils/langues/maj_catalogues.py radedit
    python outils/langues/maj_catalogues.py simulhub --verifier

Pour chaque langue qui a déjà un catalogue (et « en » s'il n'y en a aucun),
le .po est réécrit par hub_langue.fusionner_po() : phrases nouvelles vides,
traductions existantes gardées, phrases disparues en « #~ ». Le .po se traduit
ensuite avec Poedit ou un éditeur de texte.

--verifier n'écrit rien : il échoue (code 1) si un catalogue n'est pas à jour
ou si un appel tr() n'a pas de texte littéral. Les tests l'utilisent.

Invariants :
  OL1  N'écrit que des fichiers .po sous le dossier des langues du domaine.
  OL2  Ne touche jamais une étude, un .ini, ni un fichier de préférences.
  OL3  N'exécute pas le code analysé (analyse ast, voir hub_langue.extraire).
================================================================================
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

from coeur import hub_langue  # noqa: E402

__version__ = "1.0"

# Ce que chaque domaine traduit : dossiers lus, fichiers écartés, catalogues.
DOMAINES = {
    "simulhub": {
        "sources": ["coeur", "bureau", "serveur/appli", "vue3d"],
        "langues": RACINE / "langues",
    },
    "radedit": {
        "sources": ["outils/RadEdit"],
        "langues": RACINE / "outils" / "RadEdit" / "langues",
    },
}

# Le module de langue lui-même cite tr() dans ses exemples : pas de phrases à y prendre.
ECARTES = {"hub_langue.py", "rad_langue.py"}


def fichiers_sources(domaine: str) -> list[Path]:
    """Fichiers .py du domaine, hors tests, triés (sortie stable)."""
    fichiers = []
    for dossier in DOMAINES[domaine]["sources"]:
        for f in sorted((RACINE / dossier).glob("*.py")):
            if f.name.startswith("test_") or f.name in ECARTES:
                continue
            fichiers.append(f)
    return fichiers


def textes_attendus(domaine: str) -> tuple[dict[Path, str], list[str]]:
    """Texte .po attendu pour chaque catalogue, et les avertissements (LG8)."""
    chaines, avertissements = [], []
    for f in fichiers_sources(domaine):
        nom = f.relative_to(RACINE).as_posix()
        trouvees, avert = hub_langue.extraire(f.read_text(encoding="utf-8"), nom)
        chaines += trouvees
        avertissements += avert
    dossier = DOMAINES[domaine]["langues"]
    langues = [l for l in hub_langue.langues_disponibles(dossier, domaine)
               if l != hub_langue.LANGUE_SOURCE] or ["en"]
    attendus = {}
    for langue in langues:
        chemin = hub_langue.chemin_po(dossier, domaine, langue)
        ancien = chemin.read_text(encoding="utf-8") if chemin.is_file() else ""
        attendus[chemin] = hub_langue.fusionner_po(ancien, chaines, langue)
    return attendus, avertissements


def main(arguments: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(description=__doc__.split("\n")[5])
    parseur.add_argument("domaine", choices=sorted(DOMAINES))
    parseur.add_argument("--verifier", action="store_true",
                         help="n'écrit rien, échoue si un catalogue n'est pas à jour")
    args = parseur.parse_args(arguments)
    attendus, avertissements = textes_attendus(args.domaine)
    for a in avertissements:
        print("ATTENTION", a)
    retard = []
    for chemin, texte in attendus.items():
        actuel = chemin.read_text(encoding="utf-8") if chemin.is_file() else None
        if actuel == texte:
            continue
        if args.verifier:
            retard.append(chemin)
        else:
            chemin.parent.mkdir(parents=True, exist_ok=True)
            chemin.write_text(texte, encoding="utf-8", newline="\n")
            print("écrit", chemin.relative_to(RACINE))
    for chemin in retard:
        print("PAS À JOUR", chemin.relative_to(RACINE))
    return 1 if (retard or (args.verifier and avertissements)) else 0


if __name__ == "__main__":
    sys.exit(main())
