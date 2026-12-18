"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Lire un fichier `.rad` et dire, pour chaque ligne, ce qu'elle est :
  - une ligne de commentaire (`#`) ;
  - un mot-clé de carte (`/MAT/LAW2/12`) ;
  - une ligne de données appartenant à la carte ouverte plus haut.

Pour les lignes de données, il tente d'y reconnaître un des gabarits de la carte
(voir rad_cartes.py) afin de savoir où commencent et finissent les colonnes et
comment s'appelle chacune. C'est ce qui alimente la règle de colonnes de
l'interface.

PLACE DANS L'ARCHITECTURE
-------------------------
Depuis le chantier R (2026-12-18), ce module vit dans le paquet commun
`radcoeur/`, à la racine de SimulHub. Il est importé par RadEdit
(outils/RadEdit, statut Legacy) et par SimulHub. Les imports entre modules du
paquet sont relatifs (`from .rad_cartes import ...`). Règles du paquet :
radcoeur/__init__.py (RC1–RC4).

    rad_cartes.py       description du langage, lue dans les .cfg d'OpenRADIOSS
    rad_deck.py     <-- CE MODULE : lit un .rad, l'associe au catalogue
    rad_gui.py          interface ; ne contient aucune logique de langage
    rad_config.ini      chemins, chaîne de versions, préférences

INVARIANTS
----------
  D1  Ce module NE MODIFIE JAMAIS le texte. Il ne réaligne pas, ne complète pas,
      ne nettoie pas. Un deck qui traverse RadEdit sans édition volontaire doit
      ressortir identique caractère pour caractère. C'est l'invariant central du
      projet : l'outil travaille sur des fichiers de simulation, et un
      réalignement automatique casserait un calcul sans le moindre message.
  D2  Aucune description approximative. Une ligne dont on n'a pas su reconnaître
      le gabarit est déclarée non reconnue ; l'interface le dit. Un repère de
      colonne faux serait pire que pas de repère du tout.
  D3  Le découpage en blocs est PUREMENT POSITIONNEL : une ligne commençant par
      `/` ouvre un bloc, tout ce qui suit lui appartient jusqu'au `/` suivant.
      Ce module ne connaît la signification d'aucune carte. Même choix que le
      modèle positionnel de SimulHub, et pour la même raison : une règle qui
      dépend du contenu échoue en silence sur un cas non prévu.
  D4  Les numéros de ligne (comptés à partir de 1, comme dans un éditeur) sont
      conservés d'un bout à l'autre. L'interface en a besoin pour relier une
      position du curseur à une analyse.
  D5  L'appariement d'une ligne est INDÉPENDANT des autres lignes du bloc. On ne
      cherche pas à suivre la séquence attendue des gabarits, parce que les
      descriptions `.cfg` sont pleines de branches conditionnelles qu'on
      n'interprète pas (invariant C5 de rad_cartes). Ligne par ligne, avec un
      score : c'est moins précis en théorie, beaucoup plus robuste en pratique.
  D6  Un mot-clé est réduit à ses segments non numériques avant recherche :
      `/MAT/LAW2/12` donne les candidats MAT_LAW2, LAW2, MAT. Le `12` est un
      identifiant, jamais un sous-type. Sans cette règle, un quart des cartes
      d'un deck réel reste non reconnu.

================================================================================
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .rad_cartes import Carte, Catalogue, Champ, Gabarit

__version__ = "0.2"  # 0.2 (2026-12-18) : déplacé dans radcoeur/ (chantier R)


# =============================================================================
# Modèle d'un deck
# =============================================================================

@dataclass(frozen=True)
class Appariement:
    """Résultat de la reconnaissance d'une ligne de données.

    `score` sert à départager plusieurs gabarits candidats ; il n'a pas de sens
    en dehors de cette comparaison et ne doit pas être montré à l'utilisateur.

    `ambigu` est vrai quand plusieurs gabarits obtiennent le même score : la
    ligne est alors positionnable, mais les noms de champs affichés sont ceux
    d'une variante possible parmi d'autres. L'interface doit le signaler.
    """

    gabarit: Gabarit
    score: int
    ambigu: bool = False

    def champ_a(self, colonne: int) -> Champ | None:
        """Le champ situé à cette colonne, ou None."""
        return self.gabarit.champ_a(colonne)


@dataclass
class Ligne:
    """Une ligne du fichier, avec ce qu'on a pu en dire.

    `texte` est la ligne brute, sans le saut de ligne, jamais retouchée (D1).
    """

    numero: int              # à partir de 1 (D4)
    texte: str
    genre: str               # "commentaire", "motcle", "donnees", "vide"
    bloc: int = -1           # indice du bloc auquel elle appartient, -1 si aucun
    appariement: Appariement | None = None


@dataclass
class Bloc:
    """Une carte du deck : sa ligne de mot-clé et ses lignes de données."""

    indice: int
    numero_ligne: int        # ligne du mot-clé (D4)
    mot_cle: str             # tel qu'écrit, ex. "/MAT/LAW2/12"
    segments: tuple[str, ...] = ()   # segments non numériques, en majuscules
    carte: Carte | None = None       # None si le mot-clé n'est pas au catalogue
    lignes_donnees: list[int] = field(default_factory=list)  # numéros de ligne
    # Dernière ligne du bloc, commentaires et lignes vides compris. Renseignée
    # par analyser_texte au moment où le bloc suivant s'ouvre.
    fin: int = -1

    @property
    def reconnu(self) -> bool:
        """Vrai si le mot-clé correspond à une carte du catalogue."""
        return self.carte is not None

    @property
    def famille(self) -> str:
        """Famille de la carte (MAT, PROP, INTER…), ou son premier segment.

        Sert au regroupement du plan. Quand la carte n'est pas au catalogue, on
        se rabat sur le premier segment du mot-clé écrit : c'est moins exact,
        mais un mot-clé inconnu doit quand même se ranger quelque part.
        """
        if self.carte is not None and self.carte.famille:
            return self.carte.famille
        return self.segments[0] if self.segments else "?"

    @property
    def nombre_de_lignes(self) -> int:
        """Nombre de lignes de données du bloc.

        Utilisé par l'interface pour décider quels blocs replier d'office : un
        /NODE de cinquante mille lignes rend le fichier illisible tant qu'il
        n'est pas replié.
        """
        return len(self.lignes_donnees)

    @property
    def derniere_ligne(self) -> int:
        """Numéro de la dernière ligne appartenant au bloc.

        Ce n'est pas forcément la dernière ligne de données : un bloc peut se
        terminer par des commentaires ou des lignes vides, qui lui appartiennent
        aussi (D3). L'interface en a besoin pour délimiter un repli.
        """
        return self.fin if self.fin >= self.numero_ligne else self.numero_ligne


@dataclass
class Deck:
    """Un fichier `.rad` analysé.

    `lignes` est indexé par numéro de ligne moins 1 : `lignes[0]` est la ligne 1.
    """

    lignes: list[Ligne] = field(default_factory=list)
    blocs: list[Bloc] = field(default_factory=list)

    def ligne(self, numero: int) -> Ligne | None:
        """La ligne de ce numéro (à partir de 1), ou None si hors du fichier."""
        if 1 <= numero <= len(self.lignes):
            return self.lignes[numero - 1]
        return None

    def bloc_de(self, numero: int) -> Bloc | None:
        """Le bloc auquel appartient cette ligne, ou None."""
        ligne = self.ligne(numero)
        if ligne is None or ligne.bloc < 0:
            return None
        return self.blocs[ligne.bloc]


# =============================================================================
# Lecture du mot-clé
# =============================================================================

_NUMERIQUE = re.compile(r"[-+]?\d+")


def segments_du_mot_cle(ligne: str) -> tuple[str, ...]:
    """Découpe une ligne de mot-clé en segments significatifs (D6).

    Les segments purement numériques sont écartés : ce sont des identifiants.
    Les espaces de fin, fréquents dans les decks écrits par HyperCrash, sont
    retirés de chaque segment mais pas de la ligne d'origine (D1).

    >>> segments_du_mot_cle("/MAT/LAW2/12")
    ('MAT', 'LAW2')
    >>> segments_du_mot_cle("/BCS/3  ")
    ('BCS',)
    """
    bruts = [s.strip() for s in ligne.strip().split("/")]
    return tuple(
        s.upper() for s in bruts if s and not _NUMERIQUE.fullmatch(s)
    )


def chercher_carte(catalogue: Catalogue, segments: tuple[str, ...]) -> Carte | None:
    """Retrouve la carte correspondant à des segments de mot-clé.

    La recherche se fait EN DEUX TEMPS, et l'ordre est essentiel.

    1. Dans la famille désignée par le premier segment. `TYPE1` est un alias à
       la fois de /PROP/TYPE1 et de /INTER/TYPE1 ; une recherche globale
       renverrait l'une pour l'autre selon l'ordre de lecture de l'index, sans
       aucun message d'erreur. C'est le même piège que l'ordre des règles de
       classement de SimulHub : une correspondance large qui masque la bonne.
    2. Seulement si la famille n'a rien donné, recherche globale. Elle sert aux
       mots-clés d'un seul segment (/NODE, /BEGIN) et aux familles dont le nom
       ne correspond pas au dossier des `.cfg`.

    Dans chaque temps, on va du plus spécifique au plus général.
    """
    if not segments:
        return None

    famille = segments[0]

    # Candidats, du plus spécifique au plus général.
    candidats: list[str] = []
    if len(segments) >= 2:
        candidats.append(f"{segments[0]}_{segments[1]}")
        # Mots-clés à trois segments : /INTER/LAGMUL/TYPE7
        if len(segments) >= 3:
            candidats.append(f"{segments[0]}_{segments[-1]}")
        # Le premier segment porte le sens principal (/GRNOD/NODE est un groupe
        # de nœuds, pas un nœud) : il est plus discriminant que le second.
        candidats.append(segments[0])
        candidats.append(segments[1])
        if len(segments) >= 3:
            candidats.append(segments[-1])
    else:
        candidats.append(segments[0])

    # Temps 1 : recherche dans la famille, si le premier segment en désigne une.
    if famille in catalogue.familles:
        for candidat in candidats:
            carte = catalogue.par_famille_et_alias(famille, candidat)
            if carte is not None:
                return carte
        # La famille existe mais ne contient pas ce mot-clé. On s'arrête là :
        # accepter une homonyme d'une autre famille donnerait une description
        # fausse sans le moindre message. /PROP/TYPE1 ne doit jamais être décrit
        # par /INTER/TYPE1.
        return None

    # Temps 2 : le premier segment n'est pas une famille (/GRNOD, /TH, /ALE).
    # Aucune confusion inter-familles n'est alors possible par ce chemin.
    for candidat in candidats:
        carte = catalogue.par_alias(candidat)
        if carte is not None:
            return carte
    return None


# =============================================================================
# Appariement d'une ligne de données
# =============================================================================

# Motifs de validation des colonnes. PRÉCOMPILÉS : `apparier` les évalue une
# fois par champ et par ligne, soit plusieurs centaines de milliers de fois sur
# un gros maillage. Passer par `re.fullmatch(motif, valeur)` referait une
# recherche dans le cache du module à chaque appel — mesuré à un tiers du temps
# d'analyse d'un deck de 145 000 lignes.
_MOTIF_ENTIER = re.compile(r"[-+]?\d+")
# Notation Fortran acceptée : 1.0E-3, 1.0e-3, 1.0D-3, et 1.0-3 sans marqueur.
_MOTIF_REEL = re.compile(r"[-+]?(\d+\.?\d*|\.\d+)([EeDd][-+]?\d+|[-+]\d+)?")


def _valeur_compatible(texte: str, type_champ: str) -> bool:
    """Vrai si ce contenu de colonne est acceptable pour ce type de champ.

    Une colonne vide est toujours acceptable : dans un deck RADIOSS, un champ
    non renseigné vaut sa valeur par défaut. On ne juge donc que les colonnes
    remplies.
    """
    valeur = texte.strip()
    if not valeur:
        return True
    if type_champ == "entier":
        return _MOTIF_ENTIER.fullmatch(valeur) is not None
    if type_champ == "reel":
        return _MOTIF_REEL.fullmatch(valeur) is not None
    return True   # texte : tout passe


def apparier(ligne: str, gabarits: tuple[Gabarit, ...]) -> Appariement | None:
    """Cherche parmi les gabarits celui qui décrit le mieux cette ligne (D5).

    Méthode : pour chaque gabarit, on découpe la ligne selon ses largeurs et on
    vérifie que chaque colonne remplie est du bon type. Un seul type incompatible
    élimine le gabarit — mieux vaut ne rien proposer qu'un mauvais découpage (D2).

    Le score favorise, dans l'ordre :
      - le nombre de colonnes effectivement remplies et bien typées, parce qu'un
        gabarit qui explique cinq valeurs est plus probable qu'un gabarit qui
        n'en explique qu'une ;
      - la proximité entre la longueur de la ligne et la largeur du gabarit, qui
        départage les gabarits de même début mais de longueur différente.

    Retourne None si aucun gabarit ne convient.
    """
    utile = ligne.rstrip()
    if not utile:
        return None

    meilleurs: list[tuple[int, Gabarit]] = []

    for gabarit in gabarits:
        # Une ligne plus longue que le gabarit contient des caractères que
        # celui-ci n'explique pas : ce n'est pas le bon.
        if len(utile) > gabarit.largeur_totale:
            continue

        poids = 0
        remplies = 0
        valide = True
        for champ in gabarit.champs:
            tranche = ligne[champ.debut:champ.fin]
            if not _valeur_compatible(tranche, champ.type):
                valide = False
                break
            if not tranche.strip():
                continue
            # Un champ déclaré aligné à gauche dans le .cfg (largeur négative)
            # commence à sa première colonne. Sans cette règle, le gabarit de
            # titre "%-100s" apparie n'importe quelle ligne de nombres alignés
            # à droite, et l'éditeur annonce « TITLE » sur une ligne de données.
            if champ.a_gauche and tranche.startswith(" "):
                valide = False
                break
            remplies += 1
            # Un champ texte accepte tout : il vaut donc beaucoup moins comme
            # preuve qu'un champ numérique correctement typé.
            poids += 10 if champ.type == "texte" else 100
        if not valide or remplies == 0:
            continue

        # Pénalité de longueur : plus le gabarit dépasse la ligne, moins il est
        # probable. Bornée à 99 pour rester sous le poids d'un champ numérique.
        ecart = gabarit.largeur_totale - len(utile)
        score = poids - min(ecart, 99)
        meilleurs.append((score, gabarit))

    if not meilleurs:
        return None

    meilleurs.sort(key=lambda p: p[0], reverse=True)
    tete = meilleurs[0]
    # Deux gabarits différents à égalité : la ligne est positionnable, mais les
    # noms de champs proposés ne sont qu'une hypothèse.
    ambigu = (
        len(meilleurs) > 1
        and meilleurs[1][0] == tete[0]
        and meilleurs[1][1].format != tete[1].format
    )
    return Appariement(gabarit=tete[1], score=tete[0], ambigu=ambigu)


# =============================================================================
# Analyse d'un deck complet
# =============================================================================

def analyser_texte(
    texte: str,
    catalogue: Catalogue,
    apparier_les_lignes: bool = True,
) -> Deck:
    """Analyse le contenu d'un `.rad` déjà chargé en mémoire.

    Prend le texte plutôt qu'un chemin pour deux raisons : l'interface travaille
    sur le tampon d'édition, qui peut différer du fichier ; et le module reste
    testable sans toucher au disque.

    `apparier_les_lignes=False` fait une analyse RAPIDE : découpage en blocs et
    reconnaissance des mots-clés seulement, sans chercher le gabarit de chaque
    ligne de données. Mesuré sur un maillage de 145 000 lignes, c'est environ
    vingt fois plus rapide. L'interface s'en sert sur les gros fichiers : le
    plan et le repli restent disponibles — c'est ce qui sert le plus sur un gros
    deck — et seule la règle de colonnes retombe au pas fixe.

    Le découpage est positionnel (D3), le texte n'est jamais modifié (D1).
    """
    deck = Deck()
    bloc_courant: Bloc | None = None

    for numero, texte_ligne in enumerate(texte.splitlines(), start=1):
        if not texte_ligne.strip():
            genre = "vide"
        elif texte_ligne.startswith("#"):
            genre = "commentaire"
        elif texte_ligne.startswith("/"):
            genre = "motcle"
        else:
            genre = "donnees"

        ligne = Ligne(numero=numero, texte=texte_ligne, genre=genre)

        if genre == "motcle":
            segments = segments_du_mot_cle(texte_ligne)
            # La fin du bloc précédent est la ligne juste avant celui-ci.
            if bloc_courant is not None:
                bloc_courant.fin = numero - 1
            bloc_courant = Bloc(
                indice=len(deck.blocs),
                numero_ligne=numero,
                mot_cle=texte_ligne.strip(),
                segments=segments,
                carte=chercher_carte(catalogue, segments),
            )
            deck.blocs.append(bloc_courant)
            ligne.bloc = bloc_courant.indice
        elif bloc_courant is not None:
            ligne.bloc = bloc_courant.indice
            if genre == "donnees":
                bloc_courant.lignes_donnees.append(numero)
                if apparier_les_lignes and bloc_courant.carte is not None:
                    ligne.appariement = apparier(
                        texte_ligne, bloc_courant.carte.gabarits
                    )

        deck.lignes.append(ligne)

    # Le dernier bloc n'a pas de successeur pour fermer sa plage.
    if bloc_courant is not None:
        bloc_courant.fin = len(deck.lignes)

    return deck


def regrouper_par_famille(deck: Deck) -> list[tuple[str, list[Bloc]]]:
    """Regroupe les blocs par famille, dans l'ordre de première apparition.

    Sert à construire un plan navigable : un deck réel contient facilement des
    centaines de cartes, et une liste plate est inutilisable. L'ordre de
    première apparition est conservé plutôt qu'un tri alphabétique, pour que le
    plan reflète la structure du fichier tel qu'il est écrit.

    Ce regroupement vit ici plutôt que dans l'interface parce qu'il est
    testable, alors que l'interface ne l'est pas (invariant G1 de rad_gui).
    """
    ordre: list[str] = []
    groupes: dict[str, list[Bloc]] = {}
    for bloc in deck.blocs:
        famille = bloc.famille
        if famille not in groupes:
            groupes[famille] = []
            ordre.append(famille)
        groupes[famille].append(bloc)
    return [(famille, groupes[famille]) for famille in ordre]


# =============================================================================
# Rapport de couverture
# =============================================================================

@dataclass
class Couverture:
    """Statistiques d'analyse d'un ou plusieurs decks.

    Sert à mesurer ce que RadEdit sait faire sur un corpus réel, et à détecter
    une régression après une modification de rad_cartes. Les decks de test
    livrés avec OpenRADIOSS (`qa-tests/miniqa`) constituent le corpus de
    référence : ils sont variés et indépendants des habitudes d'un utilisateur
    donné.
    """

    fichiers: int = 0
    mots_cles: int = 0
    mots_cles_reconnus: int = 0
    lignes_donnees: int = 0
    lignes_appariees: int = 0
    lignes_ambigues: int = 0
    inconnus: dict[str, int] = field(default_factory=dict)
    # Fichiers pour lesquels lire puis réécrire ne rend pas les octets d'origine.
    # Doit toujours rester vide : voir l'invariant F1 de rad_fichier.
    aller_retour_casse: list[str] = field(default_factory=list)

    def ajouter(self, deck: Deck) -> None:
        """Cumule les chiffres d'un deck analysé."""
        self.fichiers += 1
        for bloc in deck.blocs:
            self.mots_cles += 1
            if bloc.reconnu:
                self.mots_cles_reconnus += 1
            else:
                cle = "/".join(bloc.segments[:2]) or bloc.mot_cle
                self.inconnus[cle] = self.inconnus.get(cle, 0) + 1
        for ligne in deck.lignes:
            if ligne.genre != "donnees":
                continue
            self.lignes_donnees += 1
            if ligne.appariement is not None:
                self.lignes_appariees += 1
                if ligne.appariement.ambigu:
                    self.lignes_ambigues += 1

    def _part(self, numerateur: int, denominateur: int) -> float:
        return 100.0 * numerateur / denominateur if denominateur else 0.0

    def resume(self) -> str:
        """Rapport lisible, destiné à la console."""
        return (
            f"{self.fichiers} fichier(s)\n"
            f"  mots-clés     : {self.mots_cles_reconnus}/{self.mots_cles} "
            f"({self._part(self.mots_cles_reconnus, self.mots_cles):.1f} %)\n"
            f"  lignes données: {self.lignes_appariees}/{self.lignes_donnees} "
            f"({self._part(self.lignes_appariees, self.lignes_donnees):.1f} %)"
            f"  dont ambiguës : {self.lignes_ambigues}\n"
            + (
                f"  !! ALLER-RETOUR NON EXACT sur {len(self.aller_retour_casse)} "
                "fichier(s) : l'enregistrement ne doit pas être utilisé\n"
                if self.aller_retour_casse
                else "  aller-retour exact sur tous les fichiers"
            )
        )
