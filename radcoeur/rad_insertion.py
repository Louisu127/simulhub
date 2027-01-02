"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Fabriquer le TEXTE d'une carte RADIOSS à partir de sa description (rad_cartes)
et des valeurs saisies par l'utilisateur. C'est le palier « insertion de cartes
paramétrées ».

Il produit une chaîne de caractères et rien d'autre : il n'écrit aucun fichier,
ne touche pas au tampon d'édition, et ne connaît pas Qt. L'interface décide où
poser le texte ; ce module décide seulement de sa forme.

CE QU'IL NE FAIT PAS, ET POURQUOI
---------------------------------
Il ne devine PAS quelles lignes composent une carte donnée. Les descriptions
`.cfg` sont pleines de branches conditionnelles que RadEdit n'interprète pas
(invariant C5 de rad_cartes) : pour la loi 2, dix-huit gabarits sont connus,
dont plusieurs sont des variantes exclusives. Reconstituer la séquence exacte
demanderait de reproduire la logique du lecteur d'OpenRADIOSS.

`sequence_proposee()` propose donc les gabarits dans l'ordre où ils apparaissent
dans le `.cfg`, en signalant quand des variantes existent. L'utilisateur, qui
connaît RADIOSS, retire ou garde. C'est moins ambitieux qu'une génération
automatique, et beaucoup plus sûr : une carte fabriquée avec une ligne de trop
échoue au starter avec un message clair, alors qu'une valeur mise dans la
mauvaise colonne produit un calcul faux qui tourne.

PAQUET
------
Depuis le chantier R (2026-12-18), ce module vit dans le paquet commun
`radcoeur/`, à la racine de SimulHub. Il est importé par RadEdit
(outils/RadEdit, statut Legacy) et par SimulHub. Les imports entre modules du
paquet sont relatifs (`from .rad_cartes import ...`). Règles du paquet :
radcoeur/__init__.py (RC1–RC4).

INVARIANTS
----------
  S1  AUCUNE TRONCATURE SILENCIEUSE. Une valeur trop longue pour son champ fait
      échouer la composition avec un message nommant le champ. Tronquer
      changerait la valeur physique sans que rien ne le signale : 1250000
      devenu 125000 dans un champ de six caractères, c'est un module d'Young
      divisé par dix et un calcul faux qui tourne jusqu'au bout.
  S2  LES VALEURS SONT DU TEXTE, jamais converties en nombre puis reformatées.
      Passer « 1E30 » par un float le rendrait « 1e+30 », et « .29 » deviendrait
      « 0.29 » : deux modifications non demandées. On vérifie la forme, on
      n'y touche pas. Prolongement direct de l'invariant D1.
  S3  Un champ laissé vide reste ENTIÈREMENT BLANC. RADIOSS applique alors sa
      valeur par défaut, qui n'est pas toujours zéro. Écrire un zéro à la place
      d'un blanc est une modification du modèle.
  S4  L'alignement suit le `.cfg` : à gauche pour un champ déclaré en largeur
      négative, à droite sinon. C'est ce que font les decks réels et ce sur quoi
      s'appuie l'appariement de rad_deck.
  S5  Ce module ne lit ni n'écrit aucun fichier, et n'importe pas Qt.
  S6  CHAQUE CHAMP EST ÉCRIT À SA COLONNE (`champ.debut`), pas à la suite du
      précédent. Les deux coïncident presque toujours, sauf quand le gabarit
      réserve des colonnes vides (voir C6 de rad_cartes) : concaténer les
      champs aurait alors écrit FCT_IDEL de /FAIL/BIQUAD dix colonnes trop tôt.
  S7  UNE CARTE S'INSÈRE À LA LIGNE DU CURSEUR, et sur ses propres lignes :
      jamais en coupant une ligne existante en deux, ce qui casserait les
      colonnes des deux morceaux. Voir `ligne_d_insertion`.
      (En 0.2, l'insertion se faisait à la fin du bloc courant, pour éviter de
      couper un /NODE en deux. Revenu en 0.3 sur demande : l'endroit où l'on
      insère est un choix de l'utilisateur, pas une règle du format. La
      contrepartie reste vraie — une carte posée au milieu d'un /NODE en fait
      deux blocs, et les nœuds qui suivent deviennent ses lignes de données.)

================================================================================
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .rad_cartes import Carte, Champ, ErreurRadEdit, Gabarit

__version__ = "0.4"  # 0.4 (2026-12-18) : déplacé dans radcoeur/ (chantier R)


class ErreurInsertion(ErreurRadEdit):
    """Valeur incompatible avec son champ, ou trop longue pour lui."""


# Formes acceptées pour un champ numérique. Volontairement larges : on valide la
# saisie, on ne normalise pas (S2). La notation Fortran sans marqueur d'exposant
# (« 1.0-3 ») est acceptée parce qu'elle apparaît dans des decks réels.
_ENTIER = re.compile(r"[-+]?\d+")
_REEL = re.compile(r"[-+]?(\d+\.?\d*|\.\d+)([EeDd][-+]?\d+|[-+]\d+)?")


@dataclass(frozen=True)
class LigneProposee:
    """Un gabarit retenu pour composer une carte, avec ses valeurs éventuelles.

    `valeurs` est indexé comme `gabarit.champs`. Une entrée vide laisse le champ
    en blanc (S3). Une liste plus courte que les champs est admise : les champs
    restants sont blancs.

    Lot 2b : une ligne explicitement blanche (mot-clé `BLANK ;` du .cfg,
    par exemple la carte générale vide de LAW51) porte `gabarit=None` et
    `texte=""` ; elle est écrite telle quelle.
    """

    gabarit: Gabarit | None = None
    valeurs: tuple[str, ...] = ()
    texte: str = ""

    @property
    def etiquettes(self) -> tuple[str, ...]:
        """Noms des champs, pour construire un formulaire de saisie."""
        if self.gabarit is None:
            return ()
        return tuple(c.etiquette or c.nom or "?" for c in self.gabarit.champs)


def sequence_proposee(carte: Carte) -> tuple[list[LigneProposee], str]:
    """Propose les lignes qui composent une carte, et un avertissement éventuel.

    Retourne (lignes, avertissement). L'avertissement est vide quand la
    description du `.cfg` est linéaire : la séquence est alors exacte. Sinon il
    explique en une phrase pourquoi elle demande une relecture.

    Les gabarits identiques en forme ET en commentaire sont dédoublonnés :
    l'expansion des sous-objets (C9) fait apparaître deux fois la ligne de titre
    de certaines lois matériau.
    """
    vus: set[tuple[str, str]] = set()
    lignes: list[LigneProposee] = []
    for gabarit in carte.gabarits:
        signature = (gabarit.format, gabarit.commentaire)
        if signature in vus:
            continue
        vus.add(signature)
        lignes.append(LigneProposee(gabarit=gabarit))

    if not lignes:
        return [], (
            "Cette carte est reconnue mais sa mise en page n'est pas décrite. "
            "Le mot-clé sera inséré seul."
        )
    if not carte.complete:
        return lignes, (
            "La description de cette carte comporte des variantes que RadEdit "
            "n'interprète pas : toutes les lignes possibles sont proposées. "
            "Retirer celles qui ne s'appliquent pas avant d'insérer."
        )
    return lignes, ""


def valider_valeur(valeur: str, champ: Champ) -> str:
    """Vérifie qu'une valeur peut occuper ce champ. Retourne la valeur nettoyée.

    « Nettoyée » signifie seulement débarrassée des espaces de bord : le contenu
    lui-même n'est jamais reformaté (S2).

    Lève ErreurInsertion en nommant le champ, pour que le message soit
    utilisable tel quel dans l'interface.
    """
    nue = valeur.strip()
    nom = champ.etiquette or champ.nom or f"colonne {champ.debut + 1}"

    if not nue:
        return ""                                   # S3 : champ laissé blanc

    if len(nue) > champ.largeur:
        # S1 : on refuse, on ne tronque pas.
        raise ErreurInsertion(
            f"Champ « {nom} » : « {nue} » fait {len(nue)} caractères pour une "
            f"largeur de {champ.largeur}. RadEdit ne tronque pas une valeur, "
            "car la valeur tronquée serait acceptée par le starter sans erreur."
        )

    if champ.type == "entier" and not _ENTIER.fullmatch(nue):
        raise ErreurInsertion(f"Champ « {nom} » attend un entier, reçu « {nue} ».")
    if champ.type == "reel" and not _REEL.fullmatch(nue):
        raise ErreurInsertion(f"Champ « {nom} » attend un nombre, reçu « {nue} ».")

    return nue


def formater_ligne(ligne: LigneProposee) -> str:
    """Compose une ligne de données aux bonnes colonnes.

    Chaque champ est posé à sa colonne de début (S6) : les colonnes réservées
    vides par le gabarit sont remplies d'espaces.

    Les espaces de fin ne sont pas retirés : ils appartiennent aux champs vides
    de la fin de ligne, et les decks réels les conservent. Les retirer serait
    sans conséquence pour le starter, mais rendrait le fichier différent de ce
    qu'écrivent HyperCrash et inp2rad, donc plus difficile à comparer.
    """
    if ligne.gabarit is None:
        # Ligne blanche explicite (BLANK du .cfg), sans champ ni colonne.
        return ligne.texte
    sortie = ""
    for indice, champ in enumerate(ligne.gabarit.champs):
        brute = ligne.valeurs[indice] if indice < len(ligne.valeurs) else ""
        valeur = valider_valeur(brute, champ)
        # S6 : combler l'écart éventuel jusqu'à la colonne du champ.
        sortie = sortie.ljust(champ.debut)
        if not valeur:
            sortie += " " * champ.largeur
        elif champ.a_gauche:
            sortie += valeur.ljust(champ.largeur)     # S4
        else:
            sortie += valeur.rjust(champ.largeur)
    return sortie


def ligne_d_insertion(lignes: list[str], ligne_courante: int, colonne: int = 1) -> int:
    """Indice de ligne AVANT lequel insérer une carte, selon S7.

    `lignes` est le texte découpé en lignes, `ligne_courante` l'indice (compté
    à partir de 0) de la ligne du curseur, `colonne` sa position dans cette
    ligne (0 = tout au début).

    La règle, choisie pour être prévisible et ne jamais couper une ligne :
      - curseur en colonne 0 : la carte est posée AVANT la ligne courante.
        C'est le seul moyen d'insérer avant la toute première ligne ;
      - curseur ailleurs dans la ligne : la carte est posée APRÈS elle. Le
        texte de la ligne n'est pas scindé à la position du curseur, ce qui
        décalerait les colonnes des deux morceaux.

    >>> ligne_d_insertion(["/NODE", "  1  0.", "  2  1."], 1, colonne=4)
    2
    >>> ligne_d_insertion(["/NODE", "  1  0."], 1, colonne=0)
    1
    """
    if not lignes:
        return 0
    ligne_courante = max(0, min(ligne_courante, len(lignes) - 1))
    if colonne <= 0:
        return ligne_courante
    return min(ligne_courante + 1, len(lignes))


def composer(
    mot_cle: str,
    lignes: list[LigneProposee],
    avec_commentaires: bool = True,
) -> str:
    """Compose le texte complet d'une carte, prêt à être inséré.

    `mot_cle` est écrit tel quel, avec son « / » de tête : c'est l'utilisateur
    qui choisit le sous-type et l'identifiant, RadEdit ne les invente pas.

    `avec_commentaires` reproduit les lignes COMMENT du `.cfg` au-dessus de
    chaque ligne de données. C'est ce que font les decks écrits par HyperCrash,
    et c'est ce qui rend un `.rad` relisible six mois plus tard. Les commentaires
    ne sont écrits qu'une fois quand deux lignes consécutives partagent le même,
    pour ne pas alourdir les cartes répétitives.

    Le texte retourné ne se termine PAS par un saut de ligne : c'est l'appelant
    qui décide de son insertion dans le tampon.
    """
    sorties = [mot_cle.rstrip()]
    dernier_commentaire = ""
    for ligne in lignes:
        commentaire = ligne.gabarit.commentaire if ligne.gabarit is not None else ""
        if avec_commentaires and commentaire and commentaire != dernier_commentaire:
            sorties.append(commentaire)
            dernier_commentaire = commentaire
        sorties.append(formater_ligne(ligne))
    return "\n".join(sorties)
