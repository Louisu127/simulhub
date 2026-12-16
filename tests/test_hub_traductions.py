# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — tests/test_hub_traductions.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-16 : invariants renommés TD1–TD4, T étant pris par hub_courbes) ; 1.0 (2026-12-16)
================================================================================

Rôle : empêcher que la documentation anglaise prenne du retard sans que
personne ne le voie.

Principe (chantier de traduction, étape 1 « docs ») :
  - le français est la langue SOURCE ; chaque traduction anglaise est un
    fichier « <nom>.en.md » placé à côté du fichier français « <nom>.md » ;
  - chaque fichier .en.md déclare, dans ses 15 premières lignes, la version du
    fichier français dont il est tiré :
        « Translated from <fichier>.md version <X.Y> » ;
  - ce test relit la version du fichier français (« Version de ce fichier : »,
    « Version de ce guide : », « Version  : » ou « version: "X.Y" » d'un
    en-tête YAML) et échoue si elle diffère.

Quand ce test échoue : mettre à jour la traduction anglaise, puis la version
indiquée dans son en-tête. Si le changement du français n'a aucune portée pour
un lecteur anglophone (faute de frappe), il suffit de mettre à jour la ligne
de version : c'est un choix conscient, pas un oubli.

Invariants :
  TD1  Aucun fichier n'est écrit : lecture seule de la documentation.
  TD2  Un .en.md sans déclaration « Translated from … version … » est une
      erreur (on ne sait pas de quoi il est tiré).
  TD3  Le fichier source déclaré doit exister dans le MÊME dossier.
  TD4  La recherche des .en.md ne descend pas dans .git, __pycache__ ni dans les
      interpréteurs Python embarqués (python/, WPy64-*).
================================================================================
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

__version__ = "1.1"

RACINE = Path(__file__).resolve().parents[1]

# Nombre de lignes lues en tête de fichier pour trouver les versions.
LIGNES_EN_TETE = 15

# TD4 : dossiers jamais parcourus.
DOSSIERS_IGNORES = {".git", "__pycache__", "python", "node_modules"}

_RE_TRADUIT = re.compile(r"Translated from\s+(\S+)\s+version\s+(\d+(?:\.\d+)*)", re.I)
# Formes d'en-tête rencontrées dans les .md français du dépôt (voir docstring).
_RE_VERSION_FR = re.compile(
    r"(?:Version de ce (?:fichier|guide)|^\s*Version|^version)\s*:\s*\"?(\d+(?:\.\d+)*)",
    re.I | re.M)


def _en_tete(chemin: Path) -> str:
    """Les LIGNES_EN_TETE premières lignes du fichier, en un seul texte."""
    with chemin.open(encoding="utf-8") as f:
        return "".join(ligne for _, ligne in zip(range(LIGNES_EN_TETE), f))


def lire_declaration(texte: str) -> tuple[str, str]:
    """(nom du fichier source, version) déclarés par une traduction.

    Lève ValueError si la déclaration manque (TD2).
    """
    m = _RE_TRADUIT.search(texte)
    if not m:
        raise ValueError("déclaration « Translated from <fichier> version <X.Y> » absente")
    return m.group(1), m.group(2)


def lire_version_fr(texte: str) -> str:
    """Version déclarée dans l'en-tête d'un .md français. ValueError si absente."""
    m = _RE_VERSION_FR.search(texte)
    if not m:
        raise ValueError("version introuvable dans l'en-tête")
    return m.group(1)


def _traductions() -> list[Path]:
    """Tous les *.en.md du dépôt, hors dossiers ignorés (TD4)."""
    trouves = []
    for chemin in RACINE.rglob("*.en.md"):
        parties = set(chemin.relative_to(RACINE).parts[:-1])
        if parties & DOSSIERS_IGNORES or any(p.startswith("WPy64") for p in parties):
            continue
        trouves.append(chemin)
    return sorted(trouves)


# --- Tests des deux lecteurs d'en-tête (cas limites compris) -----------------

def test_declaration_lue_dans_un_commentaire_html():
    texte = "<!-- File version: 1.0 (2026-12-16). Translated from README.md version 1.4. -->"
    assert lire_declaration(texte) == ("README.md", "1.4")


def test_declaration_absente_est_une_erreur():
    with pytest.raises(ValueError):
        lire_declaration("<!-- File version: 1.0 -->\n# Title\n")


@pytest.mark.parametrize("texte, attendu", [
    ("<!-- Version de ce fichier : 1.4 (2026-12-16), pour … -->", "1.4"),
    ("**Version de ce guide : 2.2 (2026-12-14), pour SimulHub 7.4.**", "2.2"),
    ("<!--\nDocument : x.md\nVersion  : 1.0 (2026-11-16)\n-->", "1.0"),
    ('---\ndocument: x.md\nversion: "1.0"\n---', "1.0"),
    ("<!-- Version de ce fichier : 0.22 (2026-11-16) -->", "0.22"),
])
def test_version_fr_lue_sous_toutes_les_formes_du_depot(texte, attendu):
    assert lire_version_fr(texte) == attendu


def test_version_fr_non_confondue_avec_un_numero_dans_le_texte():
    # « pour SimulHub 7.4 » ne doit pas être pris pour la version du fichier.
    texte = "Ce guide vaut pour SimulHub 7.4.\n# Titre\n"
    with pytest.raises(ValueError):
        lire_version_fr(texte)


# --- Contrôle réel du dépôt ---------------------------------------------------

def test_il_existe_au_moins_une_traduction():
    # Garde-fou : si la recherche ne trouvait plus rien (dossier déplacé,
    # motif cassé), le test paramétré ci-dessous passerait sans rien vérifier.
    assert _traductions(), "aucun fichier *.en.md trouvé"


@pytest.mark.parametrize("traduction", _traductions(),
                         ids=lambda p: str(p.relative_to(RACINE)))
def test_traduction_a_jour_du_fichier_francais(traduction):
    nom_source, version_traduite = lire_declaration(_en_tete(traduction))   # TD2
    source = traduction.parent / nom_source
    assert source.is_file(), f"{traduction.name} cite {nom_source}, introuvable à côté (TD3)"
    version_fr = lire_version_fr(_en_tete(source))
    assert version_traduite == version_fr, (
        f"{traduction.relative_to(RACINE)} traduit {nom_source} {version_traduite}, "
        f"mais le français est en {version_fr} : mettre la traduction à jour")
