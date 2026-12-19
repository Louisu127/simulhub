"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Commande de mesure, à lancer en console. Elle répond à une seule question :
sur un ensemble de fichiers `.rad`, quelle proportion des mots-clés et des
lignes de données RadEdit sait-il décrire ?

Ce n'est pas une partie de l'éditeur. C'est l'instrument qui dit si l'éditeur
rend le service attendu, et qui détecte une régression après une modification
de rad_cartes.py ou rad_deck.py.

USAGE
-----
    python rad_rapport.py                     (utilise corpus_essai du .ini)
    python rad_rapport.py <dossier ou fichier>
    python rad_rapport.py <dossier> --detail   (liste les mots-clés inconnus)

CORPUS DE RÉFÉRENCE
-------------------
Les 166 decks de `qa-tests/miniqa` du dépôt OpenRADIOSS conviennent bien : ils
couvrent des domaines variés (airbags, ALE, crash, EOS, fluides) et sont
indépendants des habitudes d'un utilisateur particulier. Mesurer sur ses propres
fichiers donnerait un chiffre flatteur et peu représentatif.

Ces decks sont sous licence CC BY-NC 4.0 : usage non commercial.

INVARIANTS
----------
  P1  Ce module ne fait que LIRE et compter. Il n'écrit aucun fichier.
  P2  Le rapport CONTRÔLE AUSSI l'invariant F1 sur chaque fichier : lu puis
      réécrit en mémoire, le contenu doit être identique octet pour octet. Aucun
      test unitaire ne peut couvrir la variété des fichiers réels ; ce contrôle
      sur corpus le complète. Un seul échec doit faire suspendre l'usage de
      l'enregistrement jusqu'à correction.
  P3  Les fichiers `_0000.rad` (starter) et `_0001.rad` (moteur) sont comptés
      SÉPARÉMENT. Les `.cfg` d'OpenRADIOSS ne décrivent que le starter
      (invariant C8) ; mélanger les deux donnerait un chiffre global sans
      signification, qui masquerait une régression sur l'un ou l'autre.

================================================================================
"""

from __future__ import annotations

# Chantier R : rend le paquet commun radcoeur/ trouvable (avant tout import
# de radcoeur). Voir rad_racine.py, Q1 et Q2.
import rad_racine  # noqa: F401,E402

import sys
from pathlib import Path

from radcoeur.rad_cartes import ErreurRadEdit, charger_catalogue
from radcoeur.rad_config import charger as charger_reglages
from radcoeur.rad_deck import Couverture, analyser_texte
from radcoeur.rad_fichier import aller_retour_identique, lire

__version__ = "0.4"  # 0.4 (2026-12-18, lot 6b) : rad_config importé de radcoeur ; 0.3 (2026-12-18) : imports vers radcoeur, chantier R

# Suffixes distinguant les deux familles de fichiers (P2).
SUFFIXE_STARTER = "_0000.rad"
SUFFIXE_MOTEUR = "_0001.rad"


def rassembler(cible: Path) -> list[Path]:
    """Liste les fichiers `.rad` d'un dossier (récursivement) ou le fichier seul."""
    if cible.is_file():
        return [cible]
    if cible.is_dir():
        return sorted(cible.rglob("*.rad"))
    return []


def classer(fichiers: list[Path]) -> dict[str, list[Path]]:
    """Répartit les fichiers entre starter, moteur et indéterminés (P2)."""
    groupes: dict[str, list[Path]] = {"starter": [], "moteur": [], "autres": []}
    for fichier in fichiers:
        nom = fichier.name.lower()
        if nom.endswith(SUFFIXE_STARTER):
            groupes["starter"].append(fichier)
        elif nom.endswith(SUFFIXE_MOTEUR):
            groupes["moteur"].append(fichier)
        else:
            groupes["autres"].append(fichier)
    return groupes


def mesurer(fichiers: list[Path], catalogue) -> Couverture:
    """Analyse chaque fichier et cumule les statistiques."""
    couverture = Couverture()
    for fichier in fichiers:
        try:
            document = lire(fichier)
        except ErreurRadEdit as erreur:
            print(f"  (illisible, ignoré : {fichier.name} — {erreur})")
            continue
        # P2 : contrôle de l'aller-retour sur chaque fichier du corpus.
        if not aller_retour_identique(fichier):
            print(f"  !! ALLER-RETOUR NON EXACT : {fichier}")
            couverture.aller_retour_casse.append(fichier.name)
        couverture.ajouter(analyser_texte(document.texte, catalogue))
    return couverture


def principal(arguments: list[str]) -> int:
    """Point d'entrée de la commande. Retourne un code de sortie."""
    detail = "--detail" in arguments
    positionnels = [a for a in arguments if not a.startswith("--")]

    try:
        reglages = charger_reglages()
        catalogue = charger_catalogue(
            reglages.cfg_radioss,
            reglages.version_radioss,
            reglages.chaine_versions,
            cartes_moteur=reglages.cartes_moteur,
        )
    except ErreurRadEdit as erreur:
        print(f"ERREUR : {erreur}")
        return 1

    if positionnels:
        cible = Path(positionnels[0])
    elif reglages.corpus_essai:
        cible = reglages.corpus_essai
    else:
        print(
            "Aucun corpus indiqué. Passer un dossier en argument, ou renseigner "
            "`corpus_essai` dans rad_config.ini."
        )
        return 1

    fichiers = rassembler(cible)
    if not fichiers:
        print(f"Aucun fichier .rad trouvé dans : {cible}")
        return 1

    print(f"Catalogue  : {reglages.version_radioss}")
    print(f"Descriptions lues dans : {reglages.cfg_radioss}")
    print(f"Mots-clés connus : {catalogue.alias_connus}")
    decrites = sum(1 for c in catalogue.cartes.values() if c.decrite)
    print(f"Cartes décrites  : {decrites} / {len(catalogue.cartes)}")
    print(f"Corpus     : {cible}  ({len(fichiers)} fichiers)")
    print()

    for etiquette, groupe in classer(fichiers).items():
        if not groupe:
            continue
        print(f"--- {etiquette.upper()} ---")
        couverture = mesurer(groupe, catalogue)
        print(couverture.resume())
        if detail and couverture.inconnus:
            print("  mots-clés non reconnus :")
            for cle, nombre in sorted(
                couverture.inconnus.items(), key=lambda p: -p[1]
            )[:25]:
                print(f"    {nombre:6}  {cle}")
        print()

    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
