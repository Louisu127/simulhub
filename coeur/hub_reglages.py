# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_reglages.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.12 (2026-12-16 : messages traduisibles (tr), chantier de traduction) ; 1.11 (2026-12-16 : préférence « langue ») ; 1.10 (2026-12-14 : rangé dans coeur/, imports « from coeur import … ») ; avant : 1.9
================================================================================

ROLE DU MODULE
--------------
Écrit les réglages de SimulHub lui-même. Deux choses distinctes :

1. Les PREFERENCES : des choix d'usage que l'on modifie souvent et que
   l'interface doit pouvoir enregistrer seule (conversion automatique après le
   moteur, phases repliées). Stockées en JSON dans `hub_preferences.json`, à
   côté du .ini.

2. L'EDITION CIBLEE de `hub_config.ini` : changer le chemin d'un outil ou le
   nombre de threads sans ouvrir le fichier à la main.

POURQUOI DEUX MECANISMES ET NON UN SEUL
---------------------------------------
Le .ini est un fichier de configuration écrit et commenté à la main : plus de
trois cents lignes qui expliquent chaque règle, l'ordre des étapes, les pièges.
Le relire avec configparser puis le réécrire DETRUIRAIT tous ces commentaires,
ainsi que l'ordre des sections. C'est inacceptable : ces commentaires sont la
documentation de référence du pipeline.

L'édition se fait donc dans le TEXTE, ligne par ligne : on retrouve la ligne
« cle = valeur » dans la bonne section et on ne remplace qu'elle. Tout le reste
du fichier est rendu octet pour octet.

Les préférences, elles, sont écrites entièrement par la machine et n'ont aucun
commentaire à préserver : le JSON convient, et il est plus simple à faire
évoluer.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_config.ini
          |
    hub_core.py       lecture, modèle — n'écrit rien
          |
          +-- hub_actions.py    dossiers et fichiers d'étude, sans écrasement
          +-- hub_etat.py       avancement déclaré, sous <etude>/_simulhub/
          +-- hub_reglages.py   CE MODULE : réglages de SimulHub lui-même
          +-- hub_outils.py     lancement de processus
          +-- hub_gui.py        interface

Trois modules écrivent désormais, chacun sur son propre terrain, et aucun ne
touche à un fichier de simulation.

INVARIANTS METIER
-----------------
  R1  Ce module n'écrit QUE deux fichiers : hub_preferences.json et
      hub_config.ini, tous deux dans le dossier de SimulHub. Jamais un fichier
      d'étude, jamais un résultat de calcul.
  R2  L'édition du .ini est CHIRURGICALE. Seule la ligne visée change ; les
      commentaires, l'ordre des sections, la casse et les espaces du reste du
      fichier sont rendus à l'identique.
  R3  Toute écriture est atomique : fichier temporaire puis os.replace. Un .ini
      à moitié écrit rendrait SimulHub impossible à démarrer.
  R4  Avant d'enregistrer un .ini modifié, on vérifie qu'il se recharge. Si la
      nouvelle valeur casse la configuration, l'ancien fichier reste en place
      et l'erreur est signalée.
  R5  Une clé absente est INSEREE dans sa section, jamais ailleurs. Une section
      absente est une erreur : créer une section depuis l'interface demanderait
      de savoir où la placer et quoi y écrire en commentaire, ce qui n'est pas
      du ressort d'une boîte de dialogue.
  R6  Un fichier de préférences illisible n'est jamais écrasé sans le dire :
      on repart des valeurs par défaut et on signale le problème, comme
      hub_etat le fait pour l'état des études.
  R7  Ce module ne connaît ni Qt, ni aucun processus externe.
  R8  (VERSION 1.5) La lecture rend le TEXTE DU FICHIER, jamais une valeur
      interprétée. Une boîte de réglages qui affiche « E:\\PortableApps\\... »
      là où le fichier dit « {outils}\\... » réécrit la valeur résolue dès
      qu'on valide, et fige la lettre du disque du jour (voir I17 dans
      hub_core). Lire et écrire passent donc par le même texte.
  R9  (VERSION 1.7) L'enregistrement des préférences RELIT le fichier et n'y
      remplace que les clés modifiées par CET objet Preferences (definir).
      Plusieurs fenêtres tiennent maintenant chacune leur copie des
      préférences (la fenêtre principale, l'assistant de courbes, parfois
      dans un autre processus). Réécrire toute la copie en mémoire ferait
      gagner le dernier qui enregistre, avec des valeurs périmées : la
      fenêtre principale, qui enregistre à chaque repli de phase, effacerait
      en silence le réglage fait dans l'assistant.

CHANGEMENT DE LA VERSION 1.9
----------------------------
Préférence « branche_principale » : identifiant de la branche dessinée sur la
ligne principale de la carte du pipeline. Chaîne vide = celle que le .ini
marque « principale = oui ». Une valeur périmée (branche retirée du .ini) est
ignorée en silence par hub_core.branche_principale, comme « outil_par_phase »
(I15, I18) : ce module ne la vérifie donc pas.

CHANGEMENT DE LA VERSION 1.8
----------------------------
Préférence « theme » de l'interface : « systeme » (suit Windows, par défaut),
« clair » ou « sombre ». Une valeur inconnue, écrite à la main dans le fichier,
retombe sur « systeme » à la lecture et est refusée à l'écriture, comme la
méthode de dérivée. La liste des valeurs est recopiée de hub_theme, qui
importe Qt : ce module doit rester sans Qt. Un test vérifie que les deux
listes concordent.

CHANGEMENT DE LA VERSION 1.7
----------------------------
Préférence « courbes_methode_derivee » de l'assistant de courbes, et fusion à
l'enregistrement (R9).

CHANGEMENT DE LA VERSION 1.6
----------------------------
Deux préférences pour le mode réduit de l'interface (G19 à G21 dans hub_gui) :
« lignes_max_sortie », plafond du journal de sortie d'un travail, et
« moniteur_au_dessus », qui garde la fenêtre de suivi devant les autres
applications. Au passage, la clé « panneaux_masques » était déclarée DEUX FOIS
dans DEFAUTS — sans conséquence, les deux valeurs étant identiques, mais l'un
des deux commentaires décrivait des identifiants de panneaux inexacts.
================================================================================
"""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from coeur import hub_langue
from coeur.hub_core import ErreurSimulHub

from coeur.hub_langue import tr

__version__ = "1.12"

NOM_PREFERENCES = "hub_preferences.json"

# Plafond du nombre de conversions simultanées. Il n'existe pas de machine où
# lancer cent convertisseurs à la fois soit une bonne idée : au-delà, on sature
# le disque et l'ordonnanceur.
MAXIMUM_PARALLELE = 32

# Bornes du plafond de lignes de sortie. Le fichier de préférences peut avoir
# été modifié à la main : une valeur aberrante est ramenée dans la plage plutôt
# que refusée (même principe que MAXIMUM_PARALLELE).
MINIMUM_LIGNES_SORTIE = 200
MAXIMUM_LIGNES_SORTIE = 500000

# Méthodes de dérivée connues de l'assistant de courbes (hub_courbes). La liste
# est recopiée ici, et non importée, pour que ce module n'importe pas
# hub_courbes (qui demande numpy). test_hub_courbes vérifie que les deux
# listes restent identiques.
METHODES_DERIVEE = ("milieux", "centrees")

# Valeurs admises pour la préférence « theme » (VERSION 1.8). Copie de
# hub_theme.CHOIX_THEMES, vérifiée par un test (voir l'en-tête).
CHOIX_THEMES = ("systeme", "clair", "sombre")

FORMAT_PREFERENCES = 1

# Valeurs par défaut. Une préférence absente du fichier prend celle-ci, ce qui
# permet d'en ajouter sans invalider les fichiers déjà écrits.
DEFAUTS = {
    # Enchaîner les conversions déclarées par la phase dès que le calcul se
    # termine bien. Si faux, l'interface le propose au lieu de le faire.
    "conversion_automatique": False,
    # SANS EFFET depuis hub_gui 6.0 (SimulHub 7.0) : gardée pour relire les
    # anciens fichiers de préférences sans erreur.
    # Identifiants des phases repliées dans la vue processus.
    "phases_repliees": [],
    # SANS EFFET depuis hub_gui 6.0 (SimulHub 7.0) : gardée pour relire les
    # anciens fichiers de préférences sans erreur.
    # Identifiants des panneaux masqués par le menu « Fenêtre » :
    # « projet », « pipeline », « calcul », « journal ». Mémorisés pour
    # retrouver sa mise en page d'une session à l'autre.
    "panneaux_masques": [],
    # SANS EFFET depuis hub_gui 6.0 (SimulHub 7.0) : gardée pour relire les
    # anciens fichiers de préférences sans erreur.
    # Replier d'office les phases sans aucun fichier, pour dégager la vue.
    "replier_phases_vides": False,
    # SANS EFFET depuis hub_gui 6.0 (SimulHub 7.0) : gardée pour relire les
    # anciens fichiers de préférences sans erreur.
    # Ouvrir le journal du scan au démarrage quand il contient des anomalies.
    "journal_si_anomalies": True,
    # Confirmer avant de quitter, même sans calcul en cours.
    "confirmer_fermeture": False,
    # Nombre de conversions menées en parallèle, pour les phases qui le
    # déclarent. 1 = comme avant, l'une après l'autre. La bonne valeur dépend
    # de la machine et du disque : au-delà du nombre de cœurs physiques, ou si
    # l'outil est limité par les entrées-sorties, on ralentit au lieu
    # d'accélérer. A mesurer plutôt qu'à supposer.
    "conversions_paralleles": 1,
    # Nombre d'ETUDES pouvant travailler en même temps. Deux calculs sur deux
    # études différentes peuvent tourner de front ; jamais deux traitements sur
    # la MEME étude, qui se marcheraient sur les fichiers.
    # Ce plafond est ici, et non en dur dans le code, pour qu'il se change sans
    # toucher au programme. Attention : le nombre total de processus est le
    # produit de ce nombre par « conversions_paralleles », et le disque reste
    # le facteur limitant.
    "etudes_simultanees": 2,
    # Outil retenu pour une phase qui en propose plusieurs (clé `outils` du
    # .ini) : {identifiant_de_phase: identifiant_d_outil}. Une phase absente
    # prend l'outil déclaré par « outil » dans le .ini.
    # C'est le SEUL réglage dont une valeur périmée est ignorée en silence :
    # hub_core.outil_choisi retombe sur le défaut si l'outil a disparu du
    # .ini. Refuser de démarrer pour un réglage de confort serait
    # disproportionné (voir I15).
    "outil_par_phase": {},
    # Nombre maximal de lignes conservées dans la zone de sortie d'un travail.
    # Un moteur qui tourne plusieurs heures écrit des dizaines de milliers de
    # lignes, et rien ne les libérait tant que son onglet restait ouvert.
    # 0 = illimité, comportement d'avant la version 5.3 de l'interface : à
    # réserver aux outils dont la sortie n'est écrite nulle part ailleurs, car
    # au-delà du plafond les lignes les plus ANCIENNES disparaissent.
    "lignes_max_sortie": 5000,
    # Garder la fenêtre de suivi du mode réduit au-dessus des autres
    # applications. C'est son seul intérêt quand on travaille dans PrePoMax ou
    # ParaView pendant un calcul ; à désactiver si elle gêne.
    "moniteur_au_dessus": True,
    # Assistant de courbes : méthode de dérivée proposée par DEFAUT quand on
    # crée une courbe. « milieux » : différence entre deux points successifs,
    # placée au milieu de l'intervalle (force moyenne exacte quand on dérive
    # une impulsion). « centrees » : différences centrées, un peu lissées.
    # La méthode est ensuite enregistrée DANS chaque courbe du modèle : changer
    # cette préférence ne modifie jamais un tracé existant.
    "courbes_methode_derivee": "milieux",
    # Apparence de l'interface (VERSION 1.8) : « systeme » suit le thème de
    # Windows, y compris s'il change pendant que SimulHub tourne ; « clair » et
    # « sombre » l'imposent. S'applique tout de suite, sans redémarrer. Les
    # images de courbes EXPORTEES restent toujours sur fond blanc (H3 de
    # hub_theme), quel que soit ce choix.
    "theme": "systeme",
    # Branche dessinée sur la ligne principale de la carte du pipeline
    # (VERSION 1.9). Vide = celle que le .ini marque « principale = oui ».
    # Une branche disparue du .ini retombe sur ce défaut sans message (I18).
    "branche_principale": "",
    # Langue de l'interface (VERSION 1.11, chantier de traduction) : code
    # gettext (« fr », « en », « pt_BR »). « fr » = textes d'origine. Une
    # langue sans catalogue retombe sur le français, avec un message
    # (hub_langue, LG2 et LG5). S'applique au REDEMARRAGE.
    "langue": "fr",
}


class ErreurReglages(ErreurSimulHub):
    """Réglage impossible à lire ou à enregistrer."""


# =============================================================================
# Écriture atomique, commune aux deux fichiers (R3)
# =============================================================================

def _ecrire_atomique(chemin: Path, contenu: str) -> None:
    """Écrit un fichier texte sans jamais le laisser à moitié écrit.

    On passe par un fichier temporaire dans le MEME dossier — os.replace n'est
    atomique qu'à l'intérieur d'un même système de fichiers — puis on remplace.
    """
    chemin = Path(chemin)
    try:
        chemin.parent.mkdir(parents=True, exist_ok=True)
        descripteur, provisoire = tempfile.mkstemp(
            dir=str(chemin.parent), prefix=chemin.name + ".", suffix=".tmp"
        )
        try:
            with os.fdopen(descripteur, "w", encoding="utf-8", newline="") as fichier:
                fichier.write(contenu)
            os.replace(provisoire, chemin)
        except BaseException:
            try:
                os.unlink(provisoire)
            except OSError:
                pass
            raise
    except OSError as erreur:
        raise ErreurReglages(tr("Écriture impossible de {chemin} ({erreur})").format(chemin=chemin, erreur=erreur)) from erreur


# =============================================================================
# Préférences
# =============================================================================

class Preferences:
    """Réglages d'usage, enregistrés en JSON à côté du .ini.

    Contrairement au .ini, ce fichier est écrit par la machine : on peut le
    réécrire entièrement sans rien perdre.
    """

    def __init__(self, chemin: Path, valeurs: dict, message: str = "") -> None:
        self.chemin = chemin
        self._valeurs = valeurs
        # Rempli quand le fichier existait mais n'était pas exploitable (R6).
        self.message = message
        # Clés changées par definir() depuis la lecture ou le dernier
        # enregistrement : les SEULES que enregistrer() impose au fichier (R9).
        self._modifiees: set[str] = set()

    # --- lecture -------------------------------------------------------------

    def get(self, cle: str):
        """Valeur d'une préférence, ou sa valeur par défaut si absente.

        Les bornes sont appliquées ICI et non à l'écriture : le fichier peut
        avoir été modifié à la main, et une valeur aberrante ne doit pas
        empêcher SimulHub de fonctionner.
        """
        if cle not in DEFAUTS:
            raise ErreurReglages(tr("Préférence inconnue : « {cle} ».").format(cle=cle))
        valeur = self._valeurs.get(cle, DEFAUTS[cle])
        if cle in ("conversions_paralleles", "etudes_simultanees"):
            return max(1, min(int(valeur), MAXIMUM_PARALLELE))
        if cle == "lignes_max_sortie":
            # 0 garde son sens (illimité). Toute autre valeur est ramenée dans
            # une plage utile : sous quelques centaines de lignes on ne voit
            # plus le contexte d'une erreur, au-delà du plafond on retombe sur
            # le problème que la préférence est censée éviter.
            nombre = int(valeur)
            if nombre <= 0:
                return 0
            return max(MINIMUM_LIGNES_SORTIE, min(nombre, MAXIMUM_LIGNES_SORTIE))
        if cle == "courbes_methode_derivee" and valeur not in METHODES_DERIVEE:
            # Fichier édité à la main : une méthode inconnue retombe sur le
            # défaut plutôt que de faire échouer l'assistant.
            return DEFAUTS[cle]
        if cle == "theme" and valeur not in CHOIX_THEMES:
            # Même règle : un thème inconnu ne doit pas empêcher d'ouvrir
            # SimulHub. On suit alors Windows.
            return DEFAUTS[cle]
        if cle == "langue" and not (isinstance(valeur, str)
                                    and hub_langue.code_valide(valeur)):
            # Code mal formé (fichier édité à la main) : textes d'origine.
            return DEFAUTS[cle]
        return valeur

    def definir(self, cle: str, valeur) -> None:
        """Change une préférence EN MEMOIRE. Appeler enregistrer() ensuite."""
        if cle not in DEFAUTS:
            raise ErreurReglages(tr("Préférence inconnue : « {cle} ».").format(cle=cle))
        attendu = type(DEFAUTS[cle])
        # bool est une sous-classe de int : sans ce contrôle, True passerait
        # pour un nombre de conversions parallèles valide.
        if attendu is int and isinstance(valeur, bool):
            raise ErreurReglages(tr("Préférence « {cle} » : nombre attendu.").format(cle=cle))
        if not isinstance(valeur, attendu):
            raise ErreurReglages(
                tr("Préférence « {cle} » : {attendu} attendu, "
                   "{recu} reçu.").format(cle=cle, attendu=attendu.__name__, recu=type(valeur).__name__)
            )
        if cle == "courbes_methode_derivee" and valeur not in METHODES_DERIVEE:
            raise ErreurReglages(
                tr("Préférence « {cle} » : une valeur parmi {liste}.").format(cle=cle, liste=', '.join(METHODES_DERIVEE))
            )
        if cle == "theme" and valeur not in CHOIX_THEMES:
            raise ErreurReglages(
                tr("Préférence « {cle} » : une valeur parmi {liste}.").format(cle=cle, liste=', '.join(CHOIX_THEMES))
            )
        if cle == "langue" and not hub_langue.code_valide(valeur):
            raise ErreurReglages(
                tr("Préférence « {cle} » : code de langue attendu (« fr », « en », « pt_BR »).").format(cle=cle)
            )
        self._valeurs[cle] = valeur
        self._modifiees.add(cle)

    def enregistrer(self) -> Path:
        """Écrit le fichier de préférences (R3), en fusionnant avec le disque (R9).

        Le fichier est relu juste avant l'écriture : ce qu'une autre fenêtre y a
        enregistré entre-temps est conservé, et seules les clés modifiées ici
        sont imposées. Un fichier absent ou illisible est réécrit à partir de
        la copie en mémoire, comme avant la version 1.7.
        """
        sur_disque = {}
        if self.chemin.is_file():
            try:
                lu = json.loads(self.chemin.read_text(encoding="utf-8"))
                if isinstance(lu, dict):
                    sur_disque = {c: v for c, v in lu.items() if c != "format"}
            except (OSError, ValueError):
                sur_disque = {}
        donnees = {"format": FORMAT_PREFERENCES}
        # Base : la copie en mémoire, pour qu'un fichier incomplet soit complété.
        donnees.update(self._valeurs)
        # Puis ce qui est sur le disque, qui l'emporte sur les valeurs NON
        # modifiées ici : ce sont peut-être les réglages d'une autre fenêtre.
        for cle, valeur in sur_disque.items():
            if cle not in self._modifiees:
                donnees[cle] = valeur
        _ecrire_atomique(
            self.chemin, json.dumps(donnees, ensure_ascii=False, indent=2)
        )
        # La copie en mémoire suit le fichier écrit : ses autres valeurs ne
        # sont plus périmées. Une valeur de type inattendu garde le défaut.
        for cle, valeur in donnees.items():
            if cle == "format":
                continue
            if cle in DEFAUTS and not isinstance(valeur, type(DEFAUTS[cle])):
                continue
            self._valeurs[cle] = valeur
        self._modifiees.clear()
        return self.chemin


def chemin_preferences(chemin_ini: Path) -> Path:
    """Emplacement du fichier de préférences : à côté du .ini."""
    return Path(chemin_ini).parent / NOM_PREFERENCES


def lire_preferences(chemin_ini: Path) -> Preferences:
    """Lit les préférences. Ne lève jamais : un fichier absent est le cas normal.

    Un fichier illisible ou de format futur n'est pas écrasé en silence : on
    repart des valeurs par défaut et `message` explique le problème (R6).
    """
    chemin = chemin_preferences(chemin_ini)
    if not chemin.is_file():
        return Preferences(chemin, dict(DEFAUTS))
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError) as erreur:
        return Preferences(
            chemin, dict(DEFAUTS),
            message=tr("Préférences illisibles ({erreur}) : valeurs par défaut utilisées.").format(erreur=erreur),
        )
    if not isinstance(donnees, dict):
        return Preferences(chemin, dict(DEFAUTS),
                           message=tr("Préférences inattendues : valeurs par défaut utilisées."))

    format_lu = donnees.get("format", FORMAT_PREFERENCES)
    message = ""
    if isinstance(format_lu, int) and format_lu > FORMAT_PREFERENCES:
        message = (
            tr("Préférences au format {format_lu}, alors que cette version connaît "
               "le format {FORMAT_PREFERENCES}. Les valeurs inconnues seront "
               "conservées.").format(format_lu=format_lu, FORMAT_PREFERENCES=FORMAT_PREFERENCES)
        )
    # On ne garde que les clés connues, mais on n'efface rien du fichier : les
    # clés inconnues sont recopiées à l'enregistrement puisqu'on repart de
    # `donnees`.
    valeurs = {c: v for c, v in donnees.items() if c != "format"}
    for cle, defaut in DEFAUTS.items():
        if cle not in valeurs or not isinstance(valeurs[cle], type(defaut)):
            valeurs[cle] = defaut
    return Preferences(chemin, valeurs, message=message)


# =============================================================================
# Édition ciblée de hub_config.ini (R2)
# =============================================================================

_SECTION = re.compile(r"^\s*\[(?P<nom>[^\]]+)\]\s*$")


def _decouper_sections(lignes: list[str]) -> dict[str, tuple[int, int]]:
    """Retourne nom_de_section -> (première ligne de contenu, ligne de fin).

    La ligne de fin est exclusive : c'est l'index du prochain en-tête de
    section, ou la fin du fichier.
    """
    bornes: dict[str, tuple[int, int]] = {}
    courante: str | None = None
    debut = 0
    for index, ligne in enumerate(lignes):
        correspondance = _SECTION.match(ligne)
        if correspondance is None:
            continue
        if courante is not None:
            bornes[courante] = (debut, index)
        courante = correspondance.group("nom").strip()
        debut = index + 1
    if courante is not None:
        bornes[courante] = (debut, len(lignes))
    return bornes


def _ligne_de_cle(lignes: list[str], debut: int, fin: int, cle: str) -> int | None:
    """Index de la ligne « cle = ... » dans une section, ou None.

    Ignore les lignes commentées : réactiver un réglage mis en commentaire
    demanderait de deviner l'intention de celui qui l'a désactivé.
    """
    motif = re.compile(rf"^\s*{re.escape(cle)}\s*=", re.IGNORECASE)
    for index in range(debut, fin):
        nue = lignes[index].lstrip()
        if nue.startswith((";", "#")):
            continue
        if motif.match(lignes[index]):
            return index
    return None


def lire_valeurs_ini(chemin_ini: Path) -> dict[str, list[tuple[str, str]]]:
    """Lit le .ini comme du TEXTE et rend les valeurs non interprétées (R8).

    Cette fonction n'utilise PAS configparser, et c'est le point important :
    configparser rendrait des valeurs déjà nettoyées, et surtout le cœur, lui,
    rend des valeurs SUBSTITUEES. Une interface qui afficherait ces dernières
    puis les réécrirait remplacerait « {disque}\\Documents » par la lettre du
    jour, sans que personne ne s'en aperçoive avant de rebrancher le disque
    ailleurs.

    Args:
        chemin_ini : le fichier à lire.

    Returns:
        nom_de_section -> liste ordonnée de (clé, valeur brute), dans l'ordre
        du fichier. Les lignes commentées sont ignorées, comme à l'écriture.
        Une clé répétée dans une section apparaît une seule fois, avec sa
        PREMIERE occurrence : c'est aussi celle que `definir_valeurs_ini`
        modifierait.

    Raises:
        ErreurReglages : fichier illisible.
    """
    chemin_ini = Path(chemin_ini)
    try:
        texte = chemin_ini.read_text(encoding="utf-8")
    except OSError as erreur:
        raise ErreurReglages(tr("Lecture impossible de {chemin_ini} ({erreur})").format(chemin_ini=chemin_ini, erreur=erreur)) from erreur

    lignes = texte.splitlines(keepends=True)
    valeurs: dict[str, list[tuple[str, str]]] = {}
    for section, (debut, fin) in _decouper_sections(lignes).items():
        paires: list[tuple[str, str]] = []
        vues: set[str] = set()
        for index in range(debut, fin):
            nue = lignes[index].strip()
            if not nue or nue.startswith((";", "#")) or "=" not in nue:
                continue
            cle, _, valeur = nue.partition("=")
            cle = cle.strip()
            if not cle or cle.lower() in vues:
                continue
            vues.add(cle.lower())
            paires.append((cle, valeur.strip()))
        valeurs[section] = paires
    return valeurs


def definir_valeur_ini(chemin_ini: Path, section: str, cle: str, valeur: str) -> None:
    """Change une valeur du .ini sans toucher au reste du fichier (R2, R3, R4).

    Args:
        chemin_ini : le fichier à modifier.
        section    : nom exact, sans les crochets (« general », « outil:prepomax »).
        cle        : nom du réglage.
        valeur     : nouvelle valeur, en texte.

    Raises:
        ErreurReglages : section absente (R5), fichier illisible, ou
            configuration devenue invalide après modification (R4).

    LIMITE : une clé présente mais commentée n'est pas réactivée ; elle sera
    dupliquée par une insertion. C'est volontaire — deviner si un réglage a été
    désactivé exprès n'est pas du ressort d'une boîte de dialogue.
    """
    chemin_ini = Path(chemin_ini)
    try:
        texte = chemin_ini.read_text(encoding="utf-8")
    except OSError as erreur:
        raise ErreurReglages(tr("Lecture impossible de {chemin_ini} ({erreur})").format(chemin_ini=chemin_ini, erreur=erreur)) from erreur

    lignes = texte.splitlines(keepends=True)
    bornes = _decouper_sections(lignes)
    if section not in bornes:
        raise ErreurReglages(
            tr("Section [{section}] absente de {fichier}. "
               "Ajoutez-la à la main : une section nouvelle demande aussi des "
               "commentaires qui expliquent à quoi elle sert.").format(section=section, fichier=chemin_ini.name)
        )

    debut, fin = bornes[section]
    fin_de_ligne = "\n"
    index = _ligne_de_cle(lignes, debut, fin, cle)
    nouvelle = f"{cle} = {valeur}{fin_de_ligne}"

    if index is not None:
        lignes[index] = nouvelle
    else:
        # R5 : insertion après la dernière ligne utile de la section, pour ne
        # pas séparer un commentaire du réglage qu'il décrit.
        insertion = debut
        for position in range(debut, fin):
            if lignes[position].strip() and not lignes[position].lstrip().startswith((";", "#")):
                insertion = position + 1
        lignes.insert(insertion, nouvelle)

    _verifier_puis_ecrire(chemin_ini, "".join(lignes))


def definir_valeurs_ini(chemin_ini: Path, modifications: list[tuple[str, str, str]]) -> None:
    """Applique plusieurs modifications en une seule écriture.

    Une boîte de dialogue de réglages change souvent plusieurs valeurs d'un
    coup. Les écrire une par une multiplierait les vérifications de rechargement
    et laisserait, en cas d'erreur, un fichier à moitié modifié.

    Args:
        modifications : liste de (section, clé, valeur).
    """
    chemin_ini = Path(chemin_ini)
    try:
        texte = chemin_ini.read_text(encoding="utf-8")
    except OSError as erreur:
        raise ErreurReglages(tr("Lecture impossible de {chemin_ini} ({erreur})").format(chemin_ini=chemin_ini, erreur=erreur)) from erreur

    lignes = texte.splitlines(keepends=True)
    for section, cle, valeur in modifications:
        bornes = _decouper_sections(lignes)  # recalculé : une insertion décale
        if section not in bornes:
            raise ErreurReglages(tr("Section [{section}] absente de {fichier}.").format(section=section, fichier=chemin_ini.name))
        debut, fin = bornes[section]
        index = _ligne_de_cle(lignes, debut, fin, cle)
        nouvelle = f"{cle} = {valeur}\n"
        if index is not None:
            lignes[index] = nouvelle
        else:
            insertion = debut
            for position in range(debut, fin):
                nue = lignes[position].lstrip()
                if lignes[position].strip() and not nue.startswith((";", "#")):
                    insertion = position + 1
            lignes.insert(insertion, nouvelle)

    _verifier_puis_ecrire(chemin_ini, "".join(lignes))


def _verifier_puis_ecrire(chemin_ini: Path, contenu: str) -> None:
    """Refuse d'enregistrer un .ini que SimulHub ne saurait plus relire (R4).

    On écrit d'abord dans un fichier d'essai, dans un dossier temporaire à part,
    accompagné d'une copie de rien d'autre : charger_configuration ne lit que ce
    fichier. Si le chargement échoue, l'original n'a pas bougé.
    """
    from coeur.hub_core import charger_configuration  # import local : évite un cycle

    with tempfile.TemporaryDirectory() as dossier:
        essai = Path(dossier) / chemin_ini.name
        essai.write_text(contenu, encoding="utf-8")
        try:
            charger_configuration(essai)
        except ErreurSimulHub as erreur:
            raise ErreurReglages(
                tr("La modification rendrait la configuration invalide :\n\n{erreur}\n\n"
                   "Le fichier n'a pas été modifié.").format(erreur=erreur)
            ) from erreur

    _ecrire_atomique(chemin_ini, contenu)


def sauvegarder_ini(chemin_ini: Path) -> Path:
    """Copie le .ini en .ini.sauvegarde avant une série de modifications.

    Filet de sécurité : R4 empêche d'enregistrer une configuration invalide,
    mais pas de remplacer une valeur juste par une autre valeur juste et
    fausse — un mauvais chemin d'outil, par exemple.
    """
    chemin_ini = Path(chemin_ini)
    copie = chemin_ini.with_suffix(chemin_ini.suffix + ".sauvegarde")
    try:
        shutil.copy2(chemin_ini, copie)
    except OSError as erreur:
        raise ErreurReglages(tr("Sauvegarde impossible ({erreur})").format(erreur=erreur)) from erreur
    return copie
