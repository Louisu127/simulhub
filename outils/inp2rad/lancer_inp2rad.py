# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — lancer_inp2rad.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1
================================================================================

ROLE DU MODULE
--------------
Enveloppe autour de `inp2rad.py`, le convertisseur .inp vers .rad publié par
Altair avec OpenRadioss. Elle rend ce convertisseur utilisable sans surveillance
depuis SimulHub, et protege les .rad deja presents.

    python lancer_inp2rad.py chemin\\vers\\modele.inp

Le convertisseur ecrit ses sorties A COTE du .inp :
    modele.inp  ->  modele_0000.rad  (starter)
                    modele_0001.rad  (moteur)

PLACE DANS L'ARCHITECTURE
-------------------------
Ce fichier ne fait PAS partie du coeur de SimulHub. Il vit dans
`SimulHub\\outils\\inp2rad\\`, a cote du `inp2rad.py` d'Altair, comme n'importe
quel autre outil externe. SimulHub l'appelle via une section [outil:inp2rad]
du .ini, exactement comme il appelle PrePoMax ou ParaView.

    SimulHub\\outils\\inp2rad\\
        inp2rad.py           fichier d'Altair, NON MODIFIE
        lancer_inp2rad.py    ce fichier

Le fichier d'Altair n'est jamais modifie : le mettre a jour revient a le
remplacer. Tout le contournement est ici.

TROIS PROBLEMES QUE CETTE ENVELOPPE RESOUT
------------------------------------------
1. PAUSES INTERACTIVES. Appele avec un argument, inp2rad.py positionne
   `or_gui = False`, ce qui ACTIVE les pauses `input("Press Enter...")`. La
   derniere se declenche a la fin de CHAQUE conversion reussie. Lance sans
   console, le processus se fige ou echoue. Deux autres pauses (type d'element
   non supporte, modele en parts/instances) ne sont gardees par rien et
   bloquent quel que soit le mode.
   Solution : on neutralise `input` dans ce processus avant d'importer le
   convertisseur. Aucune ligne de leur code n'est touchee.

2. MESSAGES D'ERREUR TRONQUES. Leur gestion d'erreur affiche la trace complete
   uniquement quand `or_gui` est faux, c'est-a-dire dans le mode qui bloque.
   Comme `input` est desormais inoffensif, on peut prendre le mode bavard sans
   risque : on obtient les traces completes ET aucun blocage.

3. ECRASEMENT SILENCIEUX DES .rad. La conversion ecrase _0000.rad et _0001.rad
   sans rien demander, y compris les modifications faites a la main. Or
   l'edition des .rad est une phase a part entiere du pipeline, souvent
   repetee : une reconversion par reflexe detruit le travail d'edition.
   Solution : par defaut, on REFUSE de convertir si les sorties existent deja.
   Il faut `--ecraser` pour passer outre. C'est la meme regle que l'invariant
   A2 de hub_actions : aucun ecrasement silencieux.

4. TKINTER ABSENT (VERSION 1.1, constate par Louis le 2026-12-17). inp2rad.py
   importe tkinter des sa premiere ligne, mais ne s'en sert que lance seul,
   sans argument (choix du fichier dans une fenetre). Le Python embeddable
   officiel que pose l'installeur de SimulHub n'a PAS tkinter : l'import
   echouait (« No module named 'tkinter' », code 3) avant toute conversion.
   Solution : si tkinter manque, on enregistre dans sys.modules des modules
   de remplacement vides. L'import passe ; un usage reel (impossible par
   cette enveloppe, qui n'execute pas leur bloc __main__) leverait une
   erreur claire au lieu d'un plantage obscur.

CODES DE RETOUR
---------------
    0   conversion reussie
    1   echec de la conversion (le convertisseur a signale une erreur)
    2   refus : les .rad existent deja et --ecraser n'a pas ete donne
    3   probleme d'appel : fichier introuvable, inp2rad.py absent

Ces codes permettront a SimulHub de distinguer « ca a rate » de « je n'ai rien
fait expres », ce qu'un simple booleen ne dirait pas.

LIMITES CONNUES
---------------
- Le convertisseur est declare « beta » par Altair. Il ne couvre pas tous les
  mots-cles .inp ; les avertissements qu'il affiche doivent etre lus.
- On force `or_gui = False` pour obtenir les traces completes. Si une version
  future d'inp2rad rendait ce drapeau bloquant autrement que par `input`, il
  faudrait revenir a True.
- Les pauses neutralisees correspondent a de vrais avertissements. Ils restent
  affiches sur la sortie standard, mais plus rien ne force a les lire. Il faut
  donc conserver la sortie de la conversion, pas seulement son code de retour.
================================================================================
"""

from __future__ import annotations

import argparse
import builtins
import importlib.util
import sys
import types
from pathlib import Path

__version__ = "1.1"

# Nom du fichier d'Altair, attendu dans le meme dossier que cette enveloppe.
NOM_CONVERTISSEUR = "inp2rad.py"

# Suffixes produits par la conversion, tels qu'ils sont construits par
# inp2rad.py : nom du .inp sans extension, plus ces suffixes, dans le meme
# dossier que le .inp.
SUFFIXES_SORTIE = ("_0000.rad", "_0001.rad")


def sorties_attendues(chemin_inp: Path) -> list[Path]:
    """Chemins des .rad que la conversion produira pour ce .inp.

    Reproduit la regle de nommage d'inp2rad.py. Si cette regle changeait dans
    une version future du convertisseur, c'est ici qu'il faudrait la corriger.
    """
    base = chemin_inp.with_suffix("")
    return [base.with_name(base.name + suffixe) for suffixe in SUFFIXES_SORTIE]


def _neutraliser_les_pauses() -> None:
    """Rend `input()` inoffensif pour tout le processus.

    Le convertisseur appelle `input()` a plusieurs endroits, dont deux qui ne
    sont gardes par aucune condition. Sans console, ces appels levent EOFError
    ou bloquent indefiniment. On les remplace par une fonction qui rend
    immediatement la main.

    C'est volontairement fait ICI plutot qu'en modifiant inp2rad.py : leur
    fichier reste identique a celui d'Altair, donc remplacable tel quel.
    """
    builtins.input = lambda *args, **kwargs: ""


# Modules de tkinter qu'inp2rad.py importe en tete de fichier :
# « import tkinter as tk » et « from tkinter import filedialog, messagebox ».
MODULES_TKINTER = ("tkinter", "tkinter.filedialog", "tkinter.messagebox")


class _TkinterAbsent(types.ModuleType):
    """Remplacant d'un module de tkinter, quand ce Python n'a pas tkinter.

    L'import du module reussit. Toute utilisation (tk.Tk(), filedialog...)
    leve une ImportError qui dit pourquoi, au lieu d'une AttributeError
    incomprehensible.
    """

    def __getattr__(self, nom: str):
        # Appele seulement pour un attribut absent : les sous-modules
        # (filedialog, messagebox) sont poses a la main et ne passent pas ici.
        if nom.startswith("__"):
            raise AttributeError(nom)
        raise ImportError(
            f"tkinter n'est pas installe dans ce Python ({self.__name__}.{nom}). "
            f"Il ne sert qu'a la fenetre de choix d'inp2rad.py lance seul."
        )


def _suppleer_tkinter() -> bool:
    """Pose des modules tkinter de remplacement si ce Python n'en a pas.

    Le Python embeddable officiel est livre sans tkinter. inp2rad.py
    l'importe en tete de fichier sans s'en servir dans notre mode (voir
    en-tete, point 4). Un vrai tkinter present n'est jamais remplace.

    Returns:
        True si des remplacants ont ete poses, False si tkinter est la.
    """
    try:
        import tkinter  # noqa: F401 - on teste seulement sa presence
        return False
    except ImportError:
        pass
    racine = _TkinterAbsent("tkinter")
    for nom in MODULES_TKINTER[1:]:
        sous_module = _TkinterAbsent(nom)
        sys.modules[nom] = sous_module
        # « from tkinter import filedialog » lit l'attribut de la racine.
        setattr(racine, nom.rsplit(".", 1)[1], sous_module)
    sys.modules["tkinter"] = racine
    return True


def _charger_convertisseur(dossier: Path):
    """Importe inp2rad.py depuis le dossier de cette enveloppe.

    On passe par importlib avec un chemin explicite plutot que par un
    `import inp2rad` : le module doit etre celui qui est a cote de nous, pas
    un homonyme qui trainerait dans le PYTHONPATH.

    Raises:
        FileNotFoundError : le fichier d'Altair n'est pas la.
        ImportError       : il est present mais ne s'importe pas.
    """
    chemin = dossier / NOM_CONVERTISSEUR
    if not chemin.is_file():
        raise FileNotFoundError(
            f"{NOM_CONVERTISSEUR} est introuvable dans {dossier}. "
            f"Placez le fichier d'Altair a cote de cette enveloppe."
        )
    specification = importlib.util.spec_from_file_location("inp2rad_altair", chemin)
    if specification is None or specification.loader is None:
        raise ImportError(f"Import impossible de {chemin}")
    module = importlib.util.module_from_spec(specification)
    # Enregistre avant execution : le module peut se referencer lui-meme.
    sys.modules["inp2rad_altair"] = module
    specification.loader.exec_module(module)
    return module


def convertir(chemin_inp: Path, version_rad: int, ecraser: bool,
              chronometre: bool) -> int:
    """Convertit un .inp en .rad. Retourne le code de sortie du programme.

    Args:
        chemin_inp  : fichier .inp a convertir.
        version_rad : 2023 (compatibilite HyperMesh) ou 2025 (OpenRadioss).
        ecraser     : autorise l'ecrasement de .rad existants.
        chronometre : demande au convertisseur d'afficher ses temps.

    Returns:
        0, 1, 2 ou 3 — voir l'en-tete du module.
    """
    if not chemin_inp.is_file():
        print(f"### ERREUR ### Fichier introuvable : {chemin_inp}")
        return 3
    if chemin_inp.suffix.lower() != ".inp":
        # Avertissement seulement : le convertisseur ne verifie pas l'extension,
        # et un fichier bien forme sous un autre nom resterait convertible.
        print(f"### ATTENTION ### L'extension n'est pas .inp : {chemin_inp.name}")

    # --- protection contre l'ecrasement (option A) --------------------------
    deja_presentes = [s for s in sorties_attendues(chemin_inp) if s.exists()]
    if deja_presentes and not ecraser:
        print("### REFUS ### La conversion ecraserait des fichiers existants :")
        for sortie in deja_presentes:
            print(f"    {sortie}")
        print("Ces fichiers contiennent peut-etre des modifications faites a la main.")
        print("Deplacez-les, ou relancez avec --ecraser pour les remplacer.")
        return 2
    if deja_presentes:
        print("### ATTENTION ### Fichiers remplaces :")
        for sortie in deja_presentes:
            print(f"    {sortie}")

    # --- preparation du convertisseur ---------------------------------------
    _neutraliser_les_pauses()
    if _suppleer_tkinter():
        print("(tkinter absent de ce Python : remplace, il ne sert pas ici.)")
    try:
        convertisseur = _charger_convertisseur(Path(__file__).resolve().parent)
    except (FileNotFoundError, ImportError) as erreur:
        print(f"### ERREUR ### {erreur}")
        return 3

    # Reglages passes par variables globales : c'est ainsi que le convertisseur
    # est ecrit, il n'expose pas de parametres.
    convertisseur.radversion = version_rad
    convertisseur.run_timer = chronometre
    # False = messages d'erreur complets. Sans danger maintenant que les pauses
    # qu'il activait sont neutralisees (voir en-tete, point 2).
    convertisseur.or_gui = False

    print(f"Conversion de {chemin_inp.name} en format Radioss {version_rad}...")
    try:
        reussi = convertisseur.start(str(chemin_inp))
    except Exception as erreur:  # noqa: BLE001 - on rapporte tout, sans filtrer
        # Le convertisseur attrape deja la plupart de ses erreurs, mais pas
        # celles qui surviennent hors de son propre try (ex. sys.exit).
        print(f"### ERREUR ### La conversion s'est interrompue : {erreur}")
        import traceback
        traceback.print_exc()
        return 1

    if not reussi:
        print("### ERREUR ### La conversion a echoue.")
        return 1

    produites = [s for s in sorties_attendues(chemin_inp) if s.exists()]
    if not produites:
        # Cas anormal : le convertisseur dit avoir reussi mais rien n'est ecrit.
        print("### ERREUR ### Conversion annoncee reussie, mais aucun .rad produit.")
        return 1

    print("Conversion terminee. Fichiers produits :")
    for sortie in produites:
        print(f"    {sortie}")
    return 0


def principal(arguments: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(
        description="Convertit un .inp en .rad (OpenRadioss), sans interaction."
    )
    analyseur.add_argument("fichier", help="fichier .inp a convertir")
    analyseur.add_argument(
        "--radv", type=int, choices=[2023, 2025], default=2025,
        help="format Radioss produit (2025 par defaut, pour OpenRadioss)",
    )
    analyseur.add_argument(
        "--ecraser", action="store_true",
        help="autorise le remplacement de _0000.rad et _0001.rad existants",
    )
    analyseur.add_argument(
        "--timer", action="store_true",
        help="affiche les temps de traitement du convertisseur",
    )
    parametres = analyseur.parse_args(arguments)
    return convertir(
        chemin_inp=Path(parametres.fichier).expanduser().resolve(),
        version_rad=parametres.radv,
        ecraser=parametres.ecraser,
        chronometre=parametres.timer,
    )


if __name__ == "__main__":
    sys.exit(principal())
