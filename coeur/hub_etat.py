# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_etat.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.7 (2026-12-25 : E10, décompte sur la ou les branches utilisées, état d'ensemble) ; 1.6 (2026-12-16 : messages traduisibles (tr), chantier de traduction ; incohérences avec les libellés traduits) ; 1.5 (2026-12-16 : libellés des statuts traduisibles, libelle_statut()) ; 1.4 (2026-12-14 : rangé dans coeur/, imports « from coeur import … ») ; avant : 1.3
================================================================================

ROLE DU MODULE
--------------
Conserve l'AVANCEMENT DECLARE de chaque étude : pour chaque phase du pipeline,
un statut choisi par l'utilisateur (à faire / en cours / fait / à refaire),
et, depuis la version 1.2, un HISTORIQUE DE COMMENTAIRES par phase et un pour
l'étude entière. L'information est stockée dans un fichier JSON, un par étude :

    <etude>\\_simulhub\\etat.json

POURQUOI CE MODULE EXISTE
-------------------------
Deux raisons, la seconde étant décisive :

1. Le disque dit ce qui EXISTE, jamais ce qui est TERMINE. Un _0001.rad présent
   ne dit pas si le calcul a tourné, ni si son résultat est bon.
2. La branche CalculiX ne laisse AUCUNE trace exploitable : les résultats CCX
   restent dans le fichier .pmx, qui existe déjà depuis le maillage et dont la
   date change à chaque enregistrement. Pour cette branche, l'état déclaré est
   la SEULE information disponible.

Les commentaires (VERSION 1.2) répondent à un besoin constaté en usage réel :
une phase marquée « à refaire » sans que l'on sache, des semaines plus tard,
CE qu'il fallait refaire. Le statut dit quoi, le commentaire dit pourquoi.

DEUX COUCHES, JAMAIS CONFONDUES
-------------------------------
    faits OBSERVES   hub_core.py     quels fichiers existent, à quelle date
    faits DECLARES   hub_etat.py     ce que l'utilisateur affirme avoir fait

L'interface affiche les deux et SIGNALE LEUR DESACCORD (« déclaré terminé,
aucun fichier de sortie ») au lieu de le masquer. C'est ce qui évite de
retomber sur le mode de défaillance qui avait fait supprimer les ancres : une
information fausse et silencieuse.

Conséquence à accepter : côté CalculiX, rien ne pourra jamais contredire une
case cochée à tort.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_core.py      modèle et lecture du disque — n'écrit JAMAIS
          |
          +-- hub_actions.py   crée des dossiers, copie des fichiers,
          |                    n'écrase JAMAIS rien (A2)
          |
          +-- hub_etat.py      CE MODULE : réécrit, mais UNIQUEMENT les
          |                    fichiers qu'il a lui-même créés
          |
          +-- hub_outils.py    lancement de processus
          |
          +-- hub_gui.py       interface PySide6
                 |
                 +-- hub_notes.py   boîte de saisie des commentaires (feuille)

Deux modules écrivent donc, avec des règles opposées et volontairement
différentes. hub_actions manipule le travail de l'utilisateur : il ne peut rien
écraser. hub_etat manipule ses propres métadonnées : il doit pouvoir les
réécrire, sinon il ne sert à rien.

INVARIANTS METIER
-----------------
  E1  Ce module n'écrit QUE dans <etude>/<dossier_etat>/, et uniquement le
      fichier d'état. Il ne modifie, ne déplace et ne supprime JAMAIS un
      fichier de simulation. Le dossier d'état commence par le préfixe
      d'exclusion du .ini, donc le scan ne le voit pas.
  E2  Toute écriture est atomique : fichier temporaire dans le même dossier,
      puis os.replace. Une coupure de courant ou un plantage ne peut pas
      laisser un état à moitié écrit.
  E3  Un fichier d'état illisible, corrompu, ou écrit par une version FUTURE du
      format n'est jamais écrasé ni supprimé. Il est signalé, et l'étude est
      traitée comme sans état. Perdre les déclarations de l'utilisateur en
      silence serait pire que ne rien afficher.
  E4  L'état est purement déclaratif. Il ne contredit jamais le disque et ne
      prétend pas le décrire : c'est à l'interface de confronter les deux.
  E5  Une phase inconnue trouvée dans un fichier d'état est CONSERVEE telle
      quelle à la réécriture. Sans cela, ouvrir une étude avec une
      configuration réduite effacerait des déclarations valides.
  E6  Ce module ne connaît ni Qt, ni aucun processus externe.
  E7  (VERSION 1.2) Les commentaires sont en AJOUT SEUL. Aucune fonction de ce
      module ne modifie ni ne supprime un commentaire existant : on corrige en
      ajoutant un nouveau commentaire. C'est ce qui fait de l'historique une
      trace fiable. Une entrée mal formée (écrite à la main, ou par une
      version future) est ignorée à l'affichage mais CONSERVEE dans le fichier.
      Si la liste elle-même n'est pas une liste, l'ajout est refusé plutôt que
      de la remplacer.
  E8  (VERSION 1.2) Ajouter un commentaire ne change NI le statut NI la date
      de la phase. La date d'une phase reste celle de son dernier changement
      de statut ; une note ajoutée après coup ne doit pas faire croire que
      l'avancement vient de bouger.
  E9  (VERSION 1.2) Une phase qui n'a QUE des commentaires, sans statut
      enregistré, n'est pas « déclarée » au sens de incoherences(). Sans cela,
      commenter une phase jamais renseignée la ferait passer pour « déclarée à
      faire » et produirait une fausse alerte dès qu'un fichier existe.
  E10 (VERSION 1.3, RÉÉCRIT EN 1.7) `resume` compte les statuts DECLARES du
      tronc et des branches UTILISÉES (branches_utilisees). Avant la 1.7, tout
      le pipeline comptait : une étude purement OpenRADIOSS, terminée, restait
      affichée incomplète à cause des phases CalculiX. Une branche est utilisée
      dès qu'une phase autre que sa PREMIÈRE est déclarée ; la première ne
      suffit pas, car un modèle PrePoMax sert aussi à écrire un .rad. À défaut,
      la branche dont la première phase est déclarée, sinon la principale (I18).
      Exception : « à refaire » et « en cours » sont comptés sur TOUT le
      pipeline, un signalement ne doit jamais disparaître. C'est un décompte de
      déclarations, pas un constat sur le disque (I13 du cœur) : une phase
      dont les fichiers existent mais qui n'est pas déclarée faite ne compte
      pas comme faite. L'interface affiche donc ce décompte à côté des
      fichiers, sans les mêler.
  E11 (VERSION 1.3) `prochaine_phase` est une SUGGESTION, jamais une
      écriture. Règle validée par Louis (2026-11-20), dans l'ordre du
      pipeline — tronc, puis BRANCHE PRINCIPALE (I18), puis les autres
      branches. (Écart à la lettre de la règle, qui disait « ordre du .ini » :
      avec cet ordre, la branche CalculiX, déclarée avant OpenRADIOSS et qui
      n'a pas d'outil, aurait été suggérée à chaque étude dès le modèle fait.)
        1. la première phase « à refaire » ;
        2. sinon la première phase « à faire » dont toutes les phases en
           amont sont « faites » et qui a au moins un fichier d'entrée ;
        3. sinon aucune.
      (1.7) Aucune non plus quand toutes les phases COMPTÉES par `resume`
      (E10) sont faites : l'étude est terminée. La règle 2 suggérait sinon la
      première phase d'une branche que l'étude n'utilise pas.
      Aucune suggestion pendant qu'un traitement occupe l'étude (paramètre
      `occupee`), ni quand le fichier d'état est illisible : on ne propose
      pas une action qu'on ne pourrait pas mener à bien.
      Une phase « en cours » n'est jamais suggérée : elle est déjà engagée.

FORMAT DU FICHIER
-----------------
    {
      "format": 1,
      "etude": "chute_1m",
      "commentaires_etude": [
        {"date": "2026-11-12T10:02:00", "texte": "Frottement 0,2 partout."}
      ],
      "phases": {
        "modele":  {"statut": "fait", "date": "2026-03-12T09:14:00", "note": ""},
        "starter": {"statut": "a_refaire", "date": "...", "note": "",
                    "commentaires": [
                      {"date": "...", "statut": "a_refaire",
                       "texte": "Passer DT à 1e-7, contact 2 trop raide."},
                      {"date": "...", "statut": "fait",
                       "texte": "Modèle d'acier revu.",
                       "aval": ["starter", "moteur"]}
                    ]}
      }
    }

  - « statut » d'un commentaire : statut de la phase AU MOMENT où il est
    écrit. C'est ce qui permet de relire « noté alors que la phase était à
    refaire ».
  - « aval » (facultatif) : phases passées à « à refaire » par le même geste
    (bouton ⟳ de l'interface). Le commentaire n'est écrit que sur la phase de
    départ ; cette liste garde la trace de sa portée.
  - « note » : champ unique des versions 1.0 et 1.1, jamais saisissable dans
    l'interface. Il est conservé tel quel, et s'il n'est pas vide il est
    présenté en tête de l'historique comme une note antérieure.

Le champ « format » existe pour E3 : une version future de SimulHub pourra
changer la structure sans qu'une version ancienne détruise le fichier. Les
commentaires sont des champs OPTIONNELS en plus : ils ne changent pas le
format (toujours 1). Une version 1.1 qui relit ce fichier ne réécrit, dans le
bloc d'une phase, que « statut », « date » et « note » ; elle conserve donc
les commentaires sans les connaître.
================================================================================
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from coeur.hub_core import Configuration, ErreurSimulHub
from coeur.hub_langue import marquer, tr

__version__ = "1.7"

# Version du format de fichier. A incrémenter uniquement si la STRUCTURE change
# de façon incompatible (pas pour l'ajout d'un champ optionnel).
FORMAT_ETAT = 1

# Statuts possibles d'une phase. Définis dans le code et non dans le .ini,
# contrairement au reste de la configuration : ils portent du comportement
# (« à refaire » est ce qu'on propage en aval, « fait » est ce qu'on confronte
# au disque), pas seulement un libellé. Les rendre configurables donnerait des
# statuts sans logique associée.
STATUT_A_FAIRE = "a_faire"
STATUT_EN_COURS = "en_cours"
STATUT_FAIT = "fait"
STATUT_A_REFAIRE = "a_refaire"

# Libellés FRANÇAIS (langue source). Pour l'affichage, passer par
# libelle_statut(), qui les traduit (hub_langue). Les clés, elles, sont les
# valeurs enregistrées dans etat.json : jamais traduites (LG4).
LIBELLES_STATUTS = {
    STATUT_A_FAIRE: marquer("À faire"),
    STATUT_EN_COURS: marquer("En cours"),
    STATUT_FAIT: marquer("Fait"),
    STATUT_A_REFAIRE: marquer("À refaire"),
}

STATUTS = tuple(LIBELLES_STATUTS)


def libelle_statut(statut: str) -> str:
    """Libellé affiché d'un statut, dans la langue en service. Un statut
    inconnu (fichier écrit par une version plus récente) s'affiche tel quel."""
    libelle = LIBELLES_STATUTS.get(statut)
    return tr(libelle) if libelle else statut   # LG8-ok : valeurs marquées par marquer()

# Clés JSON des commentaires. Regroupées ici : elles apparaissent dans la
# lecture ET dans l'écriture, et une faute de frappe d'un seul côté ferait
# écrire des commentaires que personne ne relirait.
CLE_COMMENTAIRES = "commentaires"
CLE_COMMENTAIRES_ETUDE = "commentaires_etude"


class ErreurEtat(ErreurSimulHub):
    """Lecture ou écriture d'un fichier d'état impossible."""


# =============================================================================
# Structures de données
# =============================================================================

@dataclass
class Commentaire:
    """Une entrée de l'historique, telle que l'interface doit l'afficher.

    C'est une COPIE en lecture : modifier un Commentaire ne change rien au
    fichier (E7). Les identifiants de statut et de phase sont laissés bruts ;
    leur traduction en libellés est faite par l'interface, qui a la
    configuration sous la main.

    Attributs :
        date      : horodatage ISO, ou chaîne vide pour une note antérieure.
        texte     : contenu, jamais vide.
        statut    : statut de la phase au moment de l'écriture ; vide pour un
                    commentaire d'étude ou une note antérieure.
        aval      : phases passées à « à refaire » par le même geste.
        anterieur : vrai pour l'ancien champ « note » des versions 1.0/1.1.
    """

    date: str
    texte: str
    statut: str = ""
    aval: list[str] = field(default_factory=list)
    anterieur: bool = False


def _maintenant() -> str:
    """Horodatage unique du module, à la seconde, comme pour les statuts."""
    return datetime.now().isoformat(timespec="seconds")


def _normaliser_texte(texte: str) -> str:
    """Nettoie un texte saisi : fins de ligne unifiées, blancs de bord retirés.

    Les fins de ligne sont ramenées à « \\n » : une boîte de saisie Windows
    peut produire « \\r\\n », et un JSON qui mélange les deux s'affiche avec des
    lignes vides parasites selon l'outil qui le relit.
    """
    return str(texte).replace("\r\n", "\n").replace("\r", "\n").strip()


def _lire_liste(brute) -> list[Commentaire]:
    """Convertit une liste JSON de commentaires, en sautant les entrées abîmées.

    Une entrée qui n'est pas un objet, ou dont le texte est vide, est ignorée
    ICI mais reste dans le fichier (E7) : on ne réécrit jamais la liste, on y
    ajoute.
    """
    if not isinstance(brute, list):
        return []
    resultat: list[Commentaire] = []
    for entree in brute:
        if not isinstance(entree, dict):
            continue
        texte = str(entree.get("texte", "")).strip()
        if not texte:
            continue
        aval = entree.get("aval", [])
        resultat.append(Commentaire(
            date=str(entree.get("date", "")),
            texte=texte,
            statut=str(entree.get("statut", "")),
            aval=[str(a) for a in aval] if isinstance(aval, list) else [],
        ))
    return resultat


def _ajouter_a(conteneur: dict, cle: str, entree: dict, ou: str) -> None:
    """Ajoute `entree` à la liste conteneur[cle], créée au besoin.

    Refuse si la clé existe mais n'est pas une liste (E7) : la remplacer
    effacerait ce qu'un humain ou une version future y a mis.
    """
    liste = conteneur.get(cle)
    if liste is None:
        liste = []
        conteneur[cle] = liste
    elif not isinstance(liste, list):
        raise ErreurEtat(
            tr("Les commentaires {ou} ne sont pas une liste dans le fichier "
               "d'état. Ils n'ont pas été modifiés ; corrigez le fichier à la "
               "main avant d'en ajouter.").format(ou=ou)
        )
    liste.append(entree)


@dataclass
class EtatEtude:
    """L'avancement déclaré d'une étude.

    `donnees` contient le contenu JSON COMPLET, y compris les clés que cette
    version ne connaît pas. On le conserve tel quel et on ne réécrit que ce
    qu'on modifie : c'est ce qui rend E5 possible sans code particulier.

    Attributs :
        dossier_etude : dossier de l'étude concernée.
        chemin        : chemin du fichier d'état (qu'il existe ou non).
        donnees       : contenu JSON.
        existe        : vrai si un fichier d'état était présent à la lecture.
        lisible       : faux si le fichier existe mais n'a pas pu être exploité
                        (JSON invalide, format futur). Dans ce cas l'écriture
                        est refusée (E3).
        message       : explication à afficher quand `lisible` est faux.
    """

    dossier_etude: Path
    chemin: Path
    donnees: dict = field(default_factory=dict)
    existe: bool = False
    lisible: bool = True
    message: str = ""

    # --- lecture -------------------------------------------------------------

    def _phases(self) -> dict:
        """Le sous-dictionnaire des phases, créé à la volée si besoin."""
        phases = self.donnees.get("phases")
        if not isinstance(phases, dict):
            phases = {}
            self.donnees["phases"] = phases
        return phases

    def _bloc(self, identifiant_phase: str) -> dict | None:
        """Bloc JSON d'une phase, ou None s'il est absent ou mal formé."""
        bloc = self._phases().get(identifiant_phase)
        return bloc if isinstance(bloc, dict) else None

    def statut(self, identifiant_phase: str) -> str:
        """Statut déclaré d'une phase.

        Returns:
            L'un des STATUTS. STATUT_A_FAIRE par défaut : une phase jamais
            déclarée est une phase à faire, ce qui est le cas d'une étude qu'on
            vient de créer.
        """
        bloc = self._bloc(identifiant_phase)
        if bloc is None:
            return STATUT_A_FAIRE
        valeur = bloc.get("statut")
        # Un statut inconnu (écrit par une version future, ou à la main) est
        # traité comme « à faire » pour l'affichage, mais reste dans le fichier
        # et n'est pas écrasé tant qu'on ne modifie pas cette phase (E5).
        return valeur if valeur in STATUTS else STATUT_A_FAIRE

    def note(self, identifiant_phase: str) -> str:
        """Ancien champ « note » (versions 1.0/1.1), chaîne vide si absent.

        Conservé pour la compatibilité. L'interface passe désormais par
        commentaires(), qui présente cette note en tête de l'historique.
        """
        bloc = self._bloc(identifiant_phase)
        if bloc is None:
            return ""
        return str(bloc.get("note", ""))

    def date(self, identifiant_phase: str) -> str:
        """Date de dernière modification du STATUT, au format ISO. Vide si absente.

        Un commentaire ajouté ne la change pas (E8).
        """
        bloc = self._bloc(identifiant_phase)
        if bloc is None:
            return ""
        return str(bloc.get("date", ""))

    def phases_declarees(self) -> list[str]:
        """Toutes les phases présentes dans le fichier, connues ou non (E5).

        Comprend les phases qui n'ont que des commentaires. Pour savoir si un
        statut a été choisi, utiliser phases_avec_statut() (E9).
        """
        return sorted(self._phases())

    def phases_avec_statut(self) -> list[str]:
        """Phases dont l'utilisateur a effectivement choisi un statut (E9).

        Une phase seulement commentée n'en fait pas partie : son statut affiché
        est le « à faire » par défaut, pas une déclaration.
        """
        return sorted(
            identifiant
            for identifiant, bloc in self._phases().items()
            if isinstance(bloc, dict) and "statut" in bloc
        )

    def commentaires(self, identifiant_phase: str) -> list[Commentaire]:
        """Historique d'une phase, du plus ancien au plus récent.

        L'ancienne note (si elle n'est pas vide) vient en tête, marquée
        `anterieur` : elle a forcément été écrite avant tout commentaire,
        puisque les versions qui la produisaient ne connaissaient pas ceux-ci.
        """
        bloc = self._bloc(identifiant_phase)
        if bloc is None:
            return []
        resultat: list[Commentaire] = []
        ancienne = str(bloc.get("note", "")).strip()
        if ancienne:
            resultat.append(Commentaire(date="", texte=ancienne, anterieur=True))
        resultat.extend(_lire_liste(bloc.get(CLE_COMMENTAIRES)))
        return resultat

    def commentaires_etude(self) -> list[Commentaire]:
        """Historique des commentaires portant sur l'étude entière."""
        return _lire_liste(self.donnees.get(CLE_COMMENTAIRES_ETUDE))

    # --- modification (en mémoire seulement) ---------------------------------

    def definir(self, identifiant_phase: str, statut: str, note: str | None = None) -> None:
        """Fixe le statut d'une phase, en mémoire. N'écrit rien sur le disque.

        Args:
            identifiant_phase : identifiant d'une phase du .ini.
            statut            : l'un des STATUTS.
            note              : ancien champ unique ; None le conserve. Gardé
                                pour la compatibilité, l'interface ne s'en sert
                                plus (voir ajouter_commentaire).

        Raises:
            ErreurEtat : statut inconnu. On refuse plutôt que d'enregistrer une
                valeur que l'interface ne saurait pas afficher.
        """
        if statut not in STATUTS:
            raise ErreurEtat(
                tr("Statut inconnu : « {statut} ». "
                   "Attendu : {liste}.").format(statut=statut, liste=', '.join(STATUTS))
            )
        phases = self._phases()
        bloc = phases.get(identifiant_phase)
        if not isinstance(bloc, dict):
            bloc = {}
            phases[identifiant_phase] = bloc
        bloc["statut"] = statut
        bloc["date"] = _maintenant()
        if note is not None:
            bloc["note"] = note
        bloc.setdefault("note", "")

    def ajouter_commentaire(self, identifiant_phase: str, texte: str,
                            aval: list[str] | None = None) -> Commentaire:
        """Ajoute un commentaire à l'historique d'une phase, en mémoire.

        Ne touche ni au statut ni à la date de la phase (E8). Le statut courant
        est recopié dans l'entrée, pour qu'on sache plus tard dans quel état
        était la phase quand le commentaire a été écrit.

        Une phase sans bloc reçoit un bloc ne contenant QUE ses commentaires,
        sans clé « statut » : elle reste non déclarée pour incoherences() (E9).

        Args:
            identifiant_phase : identifiant d'une phase du .ini.
            texte             : contenu saisi ; les blancs de bord sont retirés.
            aval              : phases passées à « à refaire » par le même
                                geste, ou None.

        Returns:
            Le commentaire ajouté, tel qu'il sera relu.

        Raises:
            ErreurEtat : texte vide (une entrée vide n'apprend rien et
                encombrerait l'historique), ou liste existante mal formée (E7).
        """
        propre = _normaliser_texte(texte)
        if not propre:
            raise ErreurEtat(tr("Commentaire vide : rien n'a été ajouté."))

        phases = self._phases()
        bloc = phases.get(identifiant_phase)
        if bloc is None:
            bloc = {}
            phases[identifiant_phase] = bloc
        elif not isinstance(bloc, dict):
            # Même logique que E7 : on ne remplace pas ce qu'on ne comprend pas.
            raise ErreurEtat(
                tr("La phase « {identifiant_phase} » est mal formée dans le "
                   "fichier d'état ; aucun commentaire n'a été ajouté.").format(identifiant_phase=identifiant_phase)
            )

        # Statut recopié depuis le bloc BRUT, et non via statut() : une phase
        # jamais déclarée doit laisser un statut vide dans l'entrée, pas un
        # « à faire » qui serait une déclaration que l'utilisateur n'a pas faite.
        statut_brut = bloc.get("statut", "")
        entree: dict = {
            "date": _maintenant(),
            "statut": statut_brut if statut_brut in STATUTS else "",
            "texte": propre,
        }
        if aval:
            entree["aval"] = list(aval)
        _ajouter_a(bloc, CLE_COMMENTAIRES, entree,
                   tr("de la phase « {identifiant_phase} »").format(identifiant_phase=identifiant_phase))
        return Commentaire(date=entree["date"], texte=propre,
                           statut=entree["statut"], aval=list(aval or []))

    def ajouter_commentaire_etude(self, texte: str) -> Commentaire:
        """Ajoute un commentaire sur l'étude entière, en mémoire.

        Raises:
            ErreurEtat : texte vide, ou liste existante mal formée (E7).
        """
        propre = _normaliser_texte(texte)
        if not propre:
            raise ErreurEtat(tr("Commentaire vide : rien n'a été ajouté."))
        entree = {"date": _maintenant(), "texte": propre}
        _ajouter_a(self.donnees, CLE_COMMENTAIRES_ETUDE, entree, tr("de l'étude"))
        return Commentaire(date=entree["date"], texte=propre)


# =============================================================================
# Lecture et écriture
# =============================================================================

def chemin_etat(dossier_etude: Path, config: Configuration) -> Path:
    """Chemin du fichier d'état d'une étude, qu'il existe ou non.

    Le dossier et le nom viennent de la section [etat] du .ini (I9 du cœur).
    """
    return Path(dossier_etude) / config.dossier_etat / config.fichier_etat


def lire_etat(dossier_etude: Path, config: Configuration) -> EtatEtude:
    """Lit l'état déclaré d'une étude.

    Ne lève jamais d'exception pour un fichier absent ou abîmé : une étude sans
    état est le cas normal, et un état illisible ne doit pas empêcher
    d'afficher l'étude. Le problème est signalé par `lisible` et `message`, et
    l'écriture sera refusée tant qu'il n'est pas résolu à la main (E3).

    Args:
        dossier_etude : dossier de l'étude.
        config        : configuration chargée.

    Returns:
        Un EtatEtude, toujours utilisable en lecture.
    """
    dossier_etude = Path(dossier_etude)
    chemin = chemin_etat(dossier_etude, config)
    etat = EtatEtude(dossier_etude=dossier_etude, chemin=chemin)

    if not chemin.is_file():
        # Cas de loin le plus fréquent : rien n'a encore été déclaré.
        etat.donnees = {"format": FORMAT_ETAT, "etude": dossier_etude.name, "phases": {}}
        return etat

    etat.existe = True
    try:
        texte = chemin.read_text(encoding="utf-8")
        donnees = json.loads(texte)
    except (OSError, ValueError) as erreur:
        etat.lisible = False
        etat.message = (
            tr("Fichier d'état illisible : {chemin} ({erreur}). "
               "Il n'a pas été modifié ; corrigez-le ou renommez-le à la main.").format(chemin=chemin, erreur=erreur)
        )
        etat.donnees = {"format": FORMAT_ETAT, "etude": dossier_etude.name, "phases": {}}
        return etat

    if not isinstance(donnees, dict):
        etat.lisible = False
        etat.message = tr("Fichier d'état inattendu (ce n'est pas un objet JSON) : {chemin}").format(chemin=chemin)
        etat.donnees = {"format": FORMAT_ETAT, "etude": dossier_etude.name, "phases": {}}
        return etat

    # E3 : un fichier écrit par une version future n'est pas écrasé. On le lit
    # quand même du mieux qu'on peut, mais on interdit l'écriture.
    format_lu = donnees.get("format", FORMAT_ETAT)
    if isinstance(format_lu, int) and format_lu > FORMAT_ETAT:
        etat.lisible = False
        etat.message = (
            tr("Fichier d'état au format {format_lu}, alors que cette version de "
               "SimulHub connaît le format {FORMAT_ETAT}. Il est affiché en "
               "lecture seule et ne sera pas modifié.").format(format_lu=format_lu, FORMAT_ETAT=FORMAT_ETAT)
        )

    etat.donnees = donnees
    return etat


def ecrire_etat(etat: EtatEtude) -> Path:
    """Enregistre l'état sur le disque, de façon atomique (E2).

    Le dossier d'état est créé au besoin. C'est la seule création de dossier de
    ce module, et elle reste sous l'étude (E1).

    Args:
        etat : l'état à enregistrer, tel que retourné par lire_etat().

    Returns:
        Le chemin du fichier écrit.

    Raises:
        ErreurEtat : état marqué non lisible (E3), ou écriture impossible.
    """
    if not etat.lisible:
        raise ErreurEtat(
            tr("Écriture refusée : {raison}").format(
                raison=etat.message or tr("état existant non exploitable"))
        )

    etat.donnees.setdefault("format", FORMAT_ETAT)
    etat.donnees.setdefault("etude", etat.dossier_etude.name)

    dossier = etat.chemin.parent
    try:
        dossier.mkdir(parents=True, exist_ok=True)
    except OSError as erreur:
        raise ErreurEtat(tr("Création impossible du dossier d'état {dossier} ({erreur})").format(dossier=dossier, erreur=erreur)) from erreur

    # E2 : on écrit à côté puis on remplace. os.replace est atomique sur les
    # systèmes de fichiers usuels (NTFS compris) et écrase la cible sans étape
    # intermédiaire où le fichier serait absent.
    temporaire = etat.chemin.with_suffix(etat.chemin.suffix + ".tmp")
    try:
        temporaire.write_text(
            json.dumps(etat.donnees, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(temporaire, etat.chemin)
    except OSError as erreur:
        # Le temporaire est retiré s'il subsiste : c'est un fichier créé par ce
        # module lui-même, donc E1 est respecté.
        try:
            temporaire.unlink(missing_ok=True)
        except OSError:
            pass
        raise ErreurEtat(tr("Écriture impossible de {chemin} ({erreur})").format(chemin=etat.chemin, erreur=erreur)) from erreur

    return etat.chemin


# =============================================================================
# Confrontation avec le disque
# =============================================================================

def incoherences(etat: EtatEtude, contenu_par_phase: dict,
                 config: Configuration) -> list[str]:
    """Compare ce qui est déclaré et ce qui est observé sur le disque (E4).

    Ne corrige rien et ne décide rien : produit des messages que l'interface
    affiche. C'est le seul endroit où les deux couches se rencontrent, et elles
    n'y sont que comparées.

    Une phase sans aucun fichier attendu (toute la branche CalculiX) ne peut
    évidemment pas être contredite : elle est ignorée ici.

    Args:
        etat               : état déclaré de l'étude.
        contenu_par_phase  : résultat de Etude.contenu_par_phase(config).
                             Seules les SORTIES sont comparées : une phase est
                             contredite par ce qu'elle devait produire, jamais
                             par ce qu'on lui a donné.
        config             : configuration chargée.

    Returns:
        Une liste de messages, vide si tout concorde.
    """
    # Phases pour lesquelles au moins une étape déclare produire des fichiers
    # VISIBLES. Une phase absente de cet ensemble est purement déclarative et
    # ne peut être contredite par rien — c'est le cas de toute la branche
    # CalculiX. Les sorties masquées (animations, courbes) sont exclues : elles
    # n'apparaissent pas dans le contenu, les compter donnerait de fausses
    # alertes.
    phases_avec_fichiers_possibles = {
        identifiant
        for etape in config.etapes
        if not etape.masquer_en_sortie
        for identifiant in etape.sorties
    }

    # Une phase jamais déclarée vaut « à faire » par défaut. La signaler parce
    # que des fichiers existent produirait une alerte sur CHAQUE phase de
    # CHAQUE étude non encore renseignée, c'est-à-dire du bruit permanent qui
    # ferait ignorer les vraies alertes. On ne compare donc que les phases dont
    # l'utilisateur a effectivement CHOISI un statut — une phase seulement
    # commentée n'en fait pas partie (E9).
    declarees = set(etat.phases_avec_statut())

    messages: list[str] = []
    for phase in config.phases:
        if phase.identifiant not in phases_avec_fichiers_possibles:
            continue
        if phase.identifiant not in declarees:
            continue
        contenu = contenu_par_phase.get(phase.identifiant)
        presents = contenu.sorties if contenu else []
        statut = etat.statut(phase.identifiant)
        if statut == STATUT_FAIT and not presents:
            messages.append(
                tr("« {libelle} » est déclarée faite, mais aucun fichier "
                   "correspondant n'a été trouvé.").format(libelle=phase.libelle)
            )
        elif statut == STATUT_A_FAIRE and presents:
            messages.append(
                tr("« {libelle} » est déclarée à faire, mais "
                   "{n} fichier(s) correspondant(s) existent déjà.").format(libelle=phase.libelle, n=len(presents))
            )
    return messages


@dataclass(frozen=True)
class Resume:
    """Décompte des statuts déclarés d'une étude (E10).

    Attributs :
        faites    : phases comptées déclarées « fait ».
        total     : nombre de phases comptées (tronc et branches utilisées).
        a_refaire : phases déclarées « à refaire », tout le pipeline.
        en_cours  : phases déclarées « en cours », tout le pipeline.
        statuts   : statut de chaque phase comptée, dans l'ordre du pipeline.
    """

    faites: int
    total: int
    a_refaire: int
    en_cours: int
    statuts: tuple[str, ...] = ()

    @property
    def etat(self) -> str:
        """État d'ensemble, sous la forme d'un statut : le plus pressant d'abord.

        « à refaire », puis « en cours », puis « fait » si TOUTES les phases
        comptées le sont ; sinon « à faire ».
        """
        if self.a_refaire:
            return STATUT_A_REFAIRE
        if self.en_cours:
            return STATUT_EN_COURS
        if self.total and self.faites == self.total:
            return STATUT_FAIT
        return STATUT_A_FAIRE

    @property
    def fraction(self) -> float:
        """Part des phases faites, entre 0 et 1 (0 pour un pipeline vide)."""
        return self.faites / self.total if self.total else 0.0


def branches_utilisees(etat: EtatEtude, config: Configuration,
                       preference_branche: str = "") -> list[str]:
    """Identifiants des branches, hors tronc, que l'étude utilise (E10).

    Args:
        etat               : état déclaré de l'étude.
        config             : la configuration, pour les branches et leurs phases.
        preference_branche : branche principale choisie par l'utilisateur.

    Returns:
        Au moins une branche, sauf si le pipeline n'a que son tronc.
    """
    engagees, commencees = [], []
    for branche in config.branches:
        if branche.tronc:
            continue
        declarees = [etat.statut(p.identifiant) != STATUT_A_FAIRE
                     for p in config.phases_de_branche(branche.identifiant)]
        if any(declarees[1:]) or declarees == [True]:
            engagees.append(branche.identifiant)
        elif any(declarees):
            commencees.append(branche.identifiant)
    if engagees or commencees:
        return engagees or commencees
    principale = config.branche_principale(preference_branche)
    return [principale.identifiant] if principale is not None else []


def resume(etat: EtatEtude, config: Configuration, preference_branche: str = "") -> Resume:
    """Décompte des statuts déclarés, pour la liste des études (E10)."""
    tous = [etat.statut(phase.identifiant) for phase in config.phases]
    tronc = config.branche_tronc()
    comptees = set(branches_utilisees(etat, config, preference_branche))
    if tronc is not None:
        comptees.add(tronc.identifiant)
    # Tronc d'abord : l'ordre du pipeline, quel que soit celui du .ini.
    phases = sorted((p for p in config.phases if p.branche in comptees),
                    key=lambda p: tronc is None or p.branche != tronc.identifiant)
    statuts = tuple(etat.statut(phase.identifiant) for phase in phases)
    return Resume(
        faites=statuts.count(STATUT_FAIT),
        total=len(statuts),
        a_refaire=tous.count(STATUT_A_REFAIRE),
        en_cours=tous.count(STATUT_EN_COURS),
        statuts=statuts,
    )


def ordre_de_suggestion(config: Configuration, preference_branche: str = "") -> list:
    """Phases dans l'ordre où prochaine_phase les examine (E11) : tronc,
    branche principale, puis les autres branches dans l'ordre du .ini."""
    tronc = config.branche_tronc()
    principale = config.branche_principale(preference_branche)
    rang = {}
    if tronc is not None:
        rang[tronc.identifiant] = 0
    if principale is not None:
        rang[principale.identifiant] = 1
    # sorted est stable : à rang égal, l'ordre du .ini est conservé.
    return sorted(config.phases, key=lambda phase: rang.get(phase.branche, 2))


def prochaine_phase(etat: EtatEtude, contenu_par_phase: dict,
                    config: Configuration, occupee: bool = False,
                    preference_branche: str = "") -> str | None:
    """Phase suggérée comme prochaine étape (E11).

    Args:
        etat              : état déclaré de l'étude.
        contenu_par_phase : {identifiant: ContenuPhase}, donné par
                            Etude.contenu_par_phase (faits observés).
        config            : la configuration, pour l'ordre et l'amont.
        occupee           : vrai si un traitement tourne sur l'étude.
        preference_branche: branche principale choisie par l'utilisateur
                            (préférence), ou vide pour celle du .ini.

    Returns:
        L'identifiant de la phase suggérée, ou None.
    """
    if occupee or not etat.lisible:
        return None
    ordre = ordre_de_suggestion(config, preference_branche)
    for phase in ordre:
        if etat.statut(phase.identifiant) == STATUT_A_REFAIRE:
            return phase.identifiant
    if resume(etat, config, preference_branche).etat == STATUT_FAIT:
        return None
    for phase in ordre:
        if etat.statut(phase.identifiant) != STATUT_A_FAIRE:
            continue
        contenu = contenu_par_phase.get(phase.identifiant)
        if contenu is None or not contenu.entrees:
            continue
        amont = config.phases_en_amont(phase.identifiant)
        if all(etat.statut(identifiant) == STATUT_FAIT for identifiant in amont):
            return phase.identifiant
    return None


def phases_aval_faites(etat: EtatEtude, identifiant_phase: str,
                       config: Configuration) -> list[str]:
    """Phases en aval actuellement « faites » : celles que ⟳ modifierait.

    Sert à montrer la portée AVANT d'écrire. Le calcul est le même que dans
    marquer_aval_a_refaire() ; il est exposé ici pour que l'interface n'ait
    pas à le refaire elle-même (G1).
    """
    return [
        identifiant
        for identifiant in config.phases_en_aval(identifiant_phase)
        if etat.statut(identifiant) == STATUT_FAIT
    ]


def marquer_aval_a_refaire(etat: EtatEtude, identifiant_phase: str,
                           config: Configuration,
                           commentaire: str = "") -> list[str]:
    """Passe à « à refaire » toutes les phases en aval qui étaient « faites ».

    Sert quand on revient sur une phase — typiquement après une édition des
    .rad, qui invalide le starter, le moteur et tout ce qui suit. Les branches
    ne se rejoignant jamais, l'aval d'une phase de branche reste dans sa branche
    (voir Configuration.phases_en_aval).

    Si `commentaire` n'est pas vide, il est ajouté à la phase DE DEPART
    seulement, avec la liste des phases effectivement modifiées dans « aval ».
    Le recopier sur chaque phase aval dupliquerait la même raison partout.

    N'écrit rien : l'appelant décide d'enregistrer ou non. C'est volontaire,
    pour que l'interface puisse d'abord montrer ce qui va changer.

    Returns:
        Les identifiants des phases effectivement modifiées.
    """
    modifiees: list[str] = []
    for identifiant_aval in phases_aval_faites(etat, identifiant_phase, config):
        etat.definir(identifiant_aval, STATUT_A_REFAIRE)
        modifiees.append(identifiant_aval)
    # Pas de commentaire si rien n'a changé : « aval » vide affirmerait une
    # propagation qui n'a pas eu lieu.
    if modifiees and _normaliser_texte(commentaire):
        etat.ajouter_commentaire(identifiant_phase, commentaire, aval=modifiees)
    return modifiees
