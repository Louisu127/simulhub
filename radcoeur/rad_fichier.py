"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Lire et écrire un fichier `.rad` sans jamais le déformer. C'est le seul module
de RadEdit autorisé à écrire sur le disque.

Il existe parce que la lecture « naïve » d'un fichier texte en Python casse
silencieusement trois choses dans un fichier RADIOSS, et qu'aucune ne se voit
avant que le starter ne refuse le deck.

POURQUOI LATIN-1 ET NON UTF-8
-----------------------------
RADIOSS lit ses fichiers en COLONNES, et compte les colonnes en OCTETS.

En UTF-8, le caractère « é » occupe deux octets mais un seul caractère Python.
Un titre accentué décalerait donc toutes les positions calculées par RadEdit par
rapport à ce que voit le starter : la règle de colonnes deviendrait fausse
précisément sur les lignes où l'utilisateur en a le plus besoin.

En latin-1, un octet vaut exactement un caractère, quelle que soit sa valeur.
Deux conséquences, toutes deux nécessaires :
  - les colonnes comptées par RadEdit sont celles que compte le starter ;
  - le décodage ne peut jamais échouer et le ré-encodage rend les octets
    d'origine à l'identique, y compris pour un fichier qui n'est pas de l'UTF-8
    valide (un deck écrit par un outil ancien, par exemple).

Le prix : un fichier réellement encodé en UTF-8 avec des accents affichera de la
mojibake dans les titres. C'est un défaut visible et sans conséquence, alors
qu'un décalage de colonnes est invisible et casse un calcul.

FINS DE LIGNE
-------------
Un deck écrit sous Windows par HyperCrash ou inp2rad utilise CRLF. `read_text`
puis `write_text` le convertirait en LF sans rien dire. Le calcul tournerait
quand même, mais le fichier aurait changé partout, ce qui rend toute comparaison
avec une version antérieure illisible. On mémorise donc la fin de ligne du
fichier d'origine et on la restitue.

PLACE DANS L'ARCHITECTURE
-------------------------
Depuis le chantier R (2026-12-18), ce module vit dans le paquet commun
`radcoeur/`, à la racine de SimulHub. Il est importé par RadEdit
(outils/RadEdit, statut Legacy) et par SimulHub. Les imports entre modules du
paquet sont relatifs (`from .rad_cartes import ...`). Règles du paquet :
radcoeur/__init__.py (RC1–RC4).

    rad_config.py       lit rad_config.ini
    rad_cartes.py       description du langage, lue dans les .cfg
    rad_deck.py         analyse un texte, ne touche à aucun fichier
    rad_fichier.py  <-- CE MODULE : seul à lire et écrire des .rad
    rad_insertion.py    fabrique le texte d'une carte
    rad_gui.py          interface

INVARIANTS
----------
  F1  ALLER-RETOUR EXACT. Un fichier lu puis réécrit sans modification du texte
      doit être identique OCTET POUR OCTET. C'est la traduction concrète de
      l'invariant D1 sur le disque, et c'est ce que garantissent les tests.
  F2  Encodage latin-1 dans les deux sens, pour la raison exposée ci-dessus.
      Ce choix ne doit pas être modifié sans revoir tout le calcul des colonnes.
  F3  ÉCRITURE ATOMIQUE. Le contenu est écrit dans un fichier temporaire du même
      dossier, puis substitué à l'original. Une coupure de courant ou une erreur
      en cours d'écriture laisse l'ancien fichier intact, jamais un fichier à
      moitié écrit. Un `.rad` à moitié écrit est indétectable à l'œil et fait
      échouer le starter avec un message sans rapport.
  F4  SAUVEGARDE AVANT REMPLACEMENT. L'état antérieur est conservé, toujours en
      UNE SEULE génération écrasée à chaque enregistrement : RadEdit n'est pas
      un gestionnaire de versions.

      Quatre emplacements possibles, choisis par `mode_sauvegarde` du .ini —
      voir les constantes MODE_*. Le défaut place la sauvegarde dans un
      sous-dossier `_radedit`, dont le préfixe « _ » est ignoré par SimulHub à
      tous les niveaux : le filet existe sans encombrer le dossier d'étude.
  F5  Ce module ne connaît ni le langage RADIOSS, ni Qt. Il ne manipule que du
      texte et des octets.
  F6  CONTRÔLE DE FIDÉLITÉ AVANT ÉCRITURE. Les octets produits sont relus en
      mémoire et comparés au texte fourni ; s'ils diffèrent, l'enregistrement
      est REFUSÉ. Ajouté après qu'un bug de fins de ligne a corrompu un deck
      réel sans que rien ne le montre à l'écran. Mieux vaut perdre une
      modification qu'écrire un fichier déformé que le starter rejettera sans
      qu'on puisse voir pourquoi.

================================================================================
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .rad_cartes import ErreurRadEdit

__version__ = "0.4"  # 0.4 (2026-12-18) : déplacé dans radcoeur/ (chantier R)

# F2 : voir l'explication en tête de module. Ne pas changer sans revoir le
# calcul des colonnes dans rad_deck et rad_gui.
ENCODAGE = "latin-1"

SUFFIXE_SAUVEGARDE = ".sauvegarde"

# Sous-dossier des sauvegardes. Le préfixe « _ » n'est pas décoratif : SimulHub
# ignore à tous les niveaux les dossiers qui commencent par lui. Les sauvegardes
# n'apparaissent donc dans aucune de ses vues.
DOSSIER_SAUVEGARDES = "_radedit"

# Modes de sauvegarde (F4). Le premier terme dit OÙ, le second COMBIEN DE TEMPS.
MODE_A_COTE = "a_cote"                       # à côté du deck, conservée
MODE_DOSSIER_CACHE = "dossier_cache"         # dans _radedit\, conservée
MODE_EFFACEE = "effacee_a_la_fermeture"      # dans _radedit\, effacée en sortant
MODE_AUCUNE = "aucune"                       # pas de sauvegarde du tout

MODES_SAUVEGARDE = (MODE_A_COTE, MODE_DOSSIER_CACHE, MODE_EFFACEE, MODE_AUCUNE)


def chemin_de_sauvegarde(cible: Path, mode: str) -> Path | None:
    """Où écrire la sauvegarde de ce fichier, ou None si le mode n'en veut pas.

    Ne crée aucun dossier : c'est `ecrire` qui le fait, au moment où il en a
    besoin. Séparé pour être testable et pour que l'interface puisse dire à
    l'utilisateur où sa sauvegarde se trouve.
    """
    if mode == MODE_AUCUNE:
        return None
    nom = cible.name + SUFFIXE_SAUVEGARDE
    if mode == MODE_A_COTE:
        return cible.parent / nom
    return cible.parent / DOSSIER_SAUVEGARDES / nom


class ErreurFichier(ErreurRadEdit):
    """Lecture ou écriture impossible, ou fichier suspect."""


@dataclass
class Document:
    """Le contenu d'un `.rad` et ce qu'il faut savoir pour le réécrire tel quel.

    `texte` utilise uniquement des `\\n` : c'est ce que l'éditeur manipule, et ce
    que rad_deck analyse. La fin de ligne réelle est restituée à l'écriture.

    `fin_de_ligne` vaut "\\r\\n" ou "\\n". En cas de mélange dans le fichier
    d'origine — cela arrive quand un deck a été édité par plusieurs outils — on
    retient la forme majoritaire et on uniformise. C'est la seule entorse
    assumée à F1, et `melange` permet à l'interface de le signaler.

    `saut_final` mémorise si le fichier se terminait par une fin de ligne. Un
    `.rad` sans saut final est valide ; en ajouter un modifierait le fichier.
    """

    chemin: Path
    texte: str
    fin_de_ligne: str = "\n"
    saut_final: bool = True
    melange: bool = False

    @property
    def nombre_de_lignes(self) -> int:
        """Nombre de lignes, au sens d'un éditeur."""
        return self.texte.count("\n") + (1 if self.texte else 0)


def _detecter_fin_de_ligne(brut: str) -> tuple[str, bool]:
    """Retourne (fin de ligne majoritaire, mélange détecté).

    Compte les CRLF, puis les LF isolés. Un CR seul (ancien Mac) est traité
    comme un LF : le cas est assez improbable sur un `.rad` pour ne pas
    justifier un troisième mode, mais il est signalé comme mélange.
    """
    crlf = brut.count("\r\n")
    lf_seuls = brut.count("\n") - crlf
    cr_seuls = brut.count("\r") - crlf

    melange = (crlf > 0 and (lf_seuls > 0 or cr_seuls > 0)) or (cr_seuls > 0)
    if crlf >= lf_seuls + cr_seuls and crlf > 0:
        return "\r\n", melange
    return "\n", melange


def lire(chemin: Path) -> Document:
    """Charge un `.rad` en mémoire sans rien en perdre.

    Lève ErreurFichier avec un message présentable si le fichier ne peut pas
    être lu.
    """
    chemin = Path(chemin)
    try:
        octets = chemin.read_bytes()
    except OSError as erreur:
        raise ErreurFichier(f"Lecture impossible : {erreur}") from erreur

    brut = octets.decode(ENCODAGE)          # F2 : ne peut pas échouer
    fin_de_ligne, melange = _detecter_fin_de_ligne(brut)

    # Normalisation vers "\n" pour le tampon d'édition. L'ordre compte : traiter
    # CRLF avant CR isolé, sinon on fabriquerait des lignes vides.
    texte = brut.replace("\r\n", "\n").replace("\r", "\n")

    saut_final = texte.endswith("\n")
    if saut_final:
        # On retire le saut final pour que `texte.split("\n")` ne produise pas
        # une dernière ligne vide fantôme. Il est remis à l'écriture.
        texte = texte[:-1]

    return Document(
        chemin=chemin,
        texte=texte,
        fin_de_ligne=fin_de_ligne,
        saut_final=saut_final,
        melange=melange,
    )


def normaliser(texte: str) -> str:
    """Ramène toutes les fins de ligne à « \n ».

    L'ORDRE COMPTE : traiter « \r\n » avant « \r » seul, sinon on fabriquerait
    une ligne vide à chaque fin de ligne Windows.
    """
    return texte.replace("\r\n", "\n").replace("\r", "\n")


def rendre_octets(document: Document, texte: str | None = None) -> bytes:
    """Reconstitue les octets à écrire, sans toucher au disque.

    Séparé de `ecrire()` pour être testable directement : c'est ici que
    l'invariant F1 se joue.

    `texte` permet de fournir un contenu modifié (celui du tampon d'édition)
    tout en conservant les caractéristiques du fichier d'origine.

    LA NORMALISATION PRÉALABLE N'EST PAS DÉCORATIVE. Elle a été ajoutée après un
    bug qui a corrompu un deck réel : Scintilla est en mode CRLF sous Windows,
    alors que le tampon est en « \n ». Chaque touche Entrée y insérait donc un
    « \r\n », que le remplacement ci-dessous transformait en « \r\r\n ».
    L'éditeur ne le montrait pas — il traite le « \r » seul comme une fin de
    ligne — mais le starter refusait le fichier.

    La cause est corrigée dans rad_gui (setEOLMode). Cette normalisation est le
    filet : un « \r » entré par un copier-coller depuis une autre application ne
    doit pas non plus pouvoir produire de fin de ligne double.
    """
    contenu = normaliser(document.texte if texte is None else texte)
    contenu = contenu.replace("\n", document.fin_de_ligne)
    if document.saut_final:
        contenu += document.fin_de_ligne
    return contenu.encode(ENCODAGE, errors="replace")


def controler_fidelite(document: Document, texte: str) -> str:
    """Vérifie que les octets produits redonneront bien le texte du tampon.

    Retourne une chaîne vide si tout va bien, sinon une description du problème,
    utilisable telle quelle dans une boîte de dialogue.

    Ce contrôle existe à cause du bug des fins de ligne doublées : il aurait
    refusé l'enregistrement au lieu de corrompre un deck. Il est peu coûteux —
    un aller-retour en mémoire sur quelques mégaoctets — et il couvre toute la
    famille des déformations silencieuses, pas seulement celle déjà rencontrée.
    """
    octets = rendre_octets(document, texte)
    relu = octets.decode(ENCODAGE)
    fin_de_ligne, _ = _detecter_fin_de_ligne(relu)
    attendu = normaliser(texte)
    obtenu = normaliser(relu)
    if document.saut_final and obtenu.endswith("\n"):
        obtenu = obtenu[:-1]

    if obtenu != attendu:
        # On situe le premier écart pour que le message serve à quelque chose.
        rang = next(
            (i for i, (a, b) in enumerate(zip(attendu.split("\n"),
                                              obtenu.split("\n"))) if a != b),
            min(len(attendu.split("\n")), len(obtenu.split("\n"))),
        )
        return (
            "Le fichier tel qu'il serait écrit ne correspond pas au texte "
            f"affiché, à partir de la ligne {rang + 1}.\n\n"
            "L'enregistrement est refusé : mieux vaut perdre une modification "
            "qu'écrire un deck déformé, que le starter rejetterait sans que la "
            "cause soit visible à l'écran.\n\n"
            f"Fin de ligne du fichier : "
            f"{'Windows' if fin_de_ligne == chr(13) + chr(10) else 'Unix'}."
        )
    return ""


def ecrire(document: Document, texte: str | None = None,
           mode: str = MODE_DOSSIER_CACHE) -> Path | None:
    """Enregistre le document. Retourne le chemin de la sauvegarde, ou None.

    Déroulement (F3, F4) :
      1. écriture dans un fichier temporaire du MÊME dossier — indispensable,
         car `os.replace` n'est atomique qu'à l'intérieur d'un volume ;
      2. copie de l'original vers sa sauvegarde, à l'emplacement voulu par
         `mode` (F4) ;
      3. substitution atomique du temporaire à l'original.

    Si quoi que ce soit échoue avant l'étape 3, le fichier d'origine est intact
    et le temporaire est effacé.
    """
    cible = Path(document.chemin)

    # F6 : rien n'est écrit si le résultat ne correspond pas à ce qui est
    # affiché. Voir `controler_fidelite`.
    probleme = controler_fidelite(document, document.texte if texte is None else texte)
    if probleme:
        raise ErreurFichier(probleme)

    octets = rendre_octets(document, texte)

    dossier = cible.parent
    temporaire: Path | None = None
    try:
        descripteur, nom = tempfile.mkstemp(
            dir=str(dossier), prefix=cible.name + ".", suffix=".temporaire"
        )
        temporaire = Path(nom)
        with os.fdopen(descripteur, "wb") as flux:
            flux.write(octets)
            flux.flush()
            # Force l'écriture physique avant la substitution : sans cela, un
            # arrêt brutal peut laisser un fichier substitué mais vide.
            os.fsync(flux.fileno())

        sauvegarde = chemin_de_sauvegarde(cible, mode)
        if sauvegarde is not None and cible.exists():
            # F4 : une seule génération, écrasée à chaque fois.
            sauvegarde.parent.mkdir(parents=True, exist_ok=True)
            sauvegarde.write_bytes(cible.read_bytes())
        else:
            sauvegarde = None

        os.replace(temporaire, cible)
        temporaire = None
        return sauvegarde
    except OSError as erreur:
        raise ErreurFichier(f"Enregistrement impossible : {erreur}") from erreur
    finally:
        if temporaire is not None and temporaire.exists():
            # Ne jamais laisser de fichier temporaire dans un dossier d'étude :
            # il serait classé par SimulHub comme un fichier inconnu.
            try:
                temporaire.unlink()
            except OSError:
                pass


def aller_retour_identique(chemin: Path) -> bool:
    """Vérifie sur un fichier réel que lire puis réécrire ne change rien (F1).

    Ne modifie aucun fichier : la comparaison se fait en mémoire. Utilisée par
    le rapport de couverture pour contrôler l'invariant sur un corpus entier,
    ce qu'aucun test unitaire ne peut faire.
    """
    try:
        origine = Path(chemin).read_bytes()
    except OSError:
        return False
    return rendre_octets(lire(chemin)) == origine


def effacer_sauvegarde(chemin: Path) -> bool:
    """Supprime une sauvegarde. Retourne True si un fichier a été effacé.

    Utilisée par le mode `effacee_a_la_fermeture`. L'interface ne doit effacer
    QUE les sauvegardes qu'elle a créées pendant la session : une sauvegarde
    laissée par une session précédente peut être exactement celle qu'on
    cherchera à récupérer.

    Une erreur d'effacement est ignorée volontairement — le fichier appartient à
    l'utilisateur, et échouer à le supprimer ne justifie pas de refuser la
    fermeture de l'application.
    """
    try:
        chemin = Path(chemin)
        if chemin.is_file():
            chemin.unlink()
            # Retire aussi le dossier _radedit s'il ne contient plus rien.
            dossier = chemin.parent
            if dossier.name == DOSSIER_SAUVEGARDES and not any(dossier.iterdir()):
                dossier.rmdir()
            return True
    except OSError:
        pass
    return False
