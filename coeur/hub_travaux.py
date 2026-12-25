# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_travaux.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (2026-12-25 : sortie « voisin », rangée après succès) ; 1.2 (2026-12-16 : messages affichés traduisibles par tr() (coeur.hub_langue)) ; 1.1 (2026-12-14 : rangé dans coeur/, imports « from coeur import … ») ; avant : 1.0
================================================================================

ROLE DU MODULE
--------------
Gestionnaire des TRAVAUX : lancer une phase exécutable du pipeline (starter,
moteur, conversions...) sur une étude, en suivre l'avancement, l'arrêter,
enchaîner les phases suivantes, et rendre compte.

Jusqu'à la version 6.9, cette orchestration vivait dans hub_gui.py
(TravailEnCours, TacheOutil, _demarrer_lot, _lot_termine...), sous forme de
QThread et de signaux Qt. Une interface web ne pouvait donc pas la
réutiliser. Elle est extraite ici, SANS QT, pour servir aux deux interfaces
(décision D3 de la conception serveur, 2026-12-14). hub_gui.py n'a pas été
modifié : il pourra s'appuyer sur ce module plus tard, ce n'est pas obligatoire.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_core      modèle, pipeline, constituer_unites (I15, I16)
        |
    hub_outils    substitution des commandes, lancer_et_suivre, Execution
        |
    hub_travaux   CE MODULE : qui lance quoi, quand, combien à la fois
        |
    hub_web / hub_gui   affichent l'état et transmettent les gestes

Écritures faites par ce module, toutes déléguées ou cantonnées :
    - sous-dossiers de sortie : par hub_actions.assurer_sous_dossier (A1) ;
    - statut « fait » d'une phase réussie : par hub_etat (E1) ;
    - journal des travaux (Q5) : UN fichier, hors des dossiers d'études, dont
      le chemin est donné par l'appelant. C'est la seule écriture propre au
      module ; elle ne touche jamais une étude.

MODELE D'EXECUTION
------------------
Chaque lot est découpé en « paquets » (tourniquet, comme hub_gui), un fil
`threading.Thread` par paquet. Chaque fil exécute ses lancements l'un après
l'autre avec hub_outils.lancer_et_suivre. Le DERNIER fil qui se termine fait
le compte rendu du lot (statut, enchaînement). L'interface ne reçoit jamais
d'objet vivant : elle lit des instantanés (`instantane()`) et peut être
prévenue par une fonction de rappel `sur_changement`, sans argument.

Un calcul survit à la fermeture du NAVIGATEUR (le serveur web tourne en
permanence), mais pas à l'arrêt du PROCESSUS qui héberge ce gestionnaire.
Q5 garantit que ce cas se voit.

INVARIANTS
----------
  Q1  Aucun import de Qt ni d'un module d'interface. Le module se teste sans
      affichage, sans réseau.
  Q2  Un seul travail actif par étude, et au plus `etudes_simultanees`
      travaux actifs en tout. Une demande refusée lève ErreurTravaux avec un
      message lisible : jamais ignorée en silence. L'étude est réservée SOUS
      VERROU avant le démarrage du premier fil : deux demandes simultanées ne
      peuvent pas passer toutes les deux.
  Q3  Rien n'est enchaîné après un échec ou un arrêt. Un lot s'arrête au
      premier échec (les autres fils du même travail sont arrêtés), comme G10.
  Q4  Ce module ne décide ni du découpage des entrées ni des noms de sortie :
      il appelle constituer_unites (I15, I16) et ne fait que transmettre à
      hub_outils, qui substitue (O7).
  Q5  Chaque changement de statut d'un travail est écrit dans le journal
      (écriture atomique). Au démarrage, un travail trouvé « en cours » dans
      le journal est marqué INTERROMPU et reste visible dans les instantanés :
      un calcul coupé par un redémarrage ne passe jamais inaperçu. Un journal
      illisible n'est jamais écrasé : la journalisation est alors suspendue
      et `alerte` le dit.
  Q6  Les rappels vers l'interface ne doivent jamais arrêter un travail :
      une exception levée par `sur_changement` est attrapée et comptée
      (`erreurs_de_rappel`), jamais propagée au fil du calcul. Le rappel est
      appelé HORS verrou, pour qu'une interface lente ne bloque pas les autres
      fils.
  Q7  Aucun écrasement sans accord : si des sorties existent déjà, `lancer`
      refuse tant que `ecrasement_confirme` n'est pas vrai, et la liste des
      fichiers menacés est donnée par `menaces`. L'accord est transmis à
      l'outil par son `option_ecrasement` (G13).
================================================================================
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from coeur.hub_actions import assurer_sous_dossier, ranger_sortie
from coeur.hub_core import (
    SORTIE_ARGUMENT,
    SORTIE_FICHIER,
    SORTIE_FLUX,
    SORTIE_VOISIN,
    Configuration,
    ContenuPhase,
    ErreurSimulHub,
    Outil,
    Phase,
    Unite,
    constituer_unites,
    scanner,
    sortie_voisine,
    toutes_les_etudes,
)
from coeur.hub_etat import STATUT_FAIT, ecrire_etat, lire_etat
from coeur.hub_outils import (
    Execution,
    construire_environnement,
    decouper,
    lancer_et_suivre,
    resoudre,
    variables_pour_unite,
)

from coeur.hub_langue import tr

__version__ = "1.3"

# Statuts d'un travail. Chaînes et non énumération : ils sont écrits tels
# quels dans le journal JSON et lus par l'interface web.
EN_COURS = "en_cours"
TERMINE = "termine"
ECHEC = "echec"
ARRETE = "arrete"
INTERROMPU = "interrompu"   # trouvé « en cours » au démarrage (Q5)

# Codes internes, repris de hub_gui pour garder la même lecture.
CODE_LANCEMENT_IMPOSSIBLE = -1   # exception avant ou pendant le lancement
CODE_ARRETE = -2                  # arrêt demandé par l'utilisateur

FORMAT_JOURNAL = 1


class ErreurTravaux(ErreurSimulHub):
    """Demande de travail refusée (Q2, Q7) ou préparation impossible."""


# =============================================================================
# Préparation d'un lot — reprise fidèle de hub_gui 5.5
# =============================================================================

@dataclass
class Lancement:
    """Une exécution unitaire d'un outil, à l'intérieur d'un lot.

    Un lot de conversion en contient un par fichier d'entrée (ou un par série
    en mode groupe). Équivaut à `Travail` de hub_gui.
    """

    arguments: list[str]
    dossier_travail: Path
    libelle: str
    # Renseigné UNIQUEMENT pour une sortie « flux » : c'est la redirection de
    # la sortie standard. Pour « argument », le chemin est dans la commande ;
    # renseigner les deux ferait écrire le fichier deux fois.
    fichier_sortie: Path | None = None
    # (1.3) Sortie « voisin » : (fichier écrit par l'outil, place voulue).
    a_ranger: tuple[Path, Path] | None = None
    # Numéro dans le lot COMPLET, attribué avant le découpage en paquets.
    numero: int = 0
    total: int = 1


def outil_de(config: Configuration, phase: Phase,
             choix_outils: dict[str, str] | None = None) -> Outil | None:
    """Outil à lancer pour une phase, préférence de l'utilisateur comprise.

    La règle de repli (préférence périmée -> outil par défaut) est dans le
    cœur (I15) ; on ne fait que lui passer la préférence de cette phase.
    """
    choix = choix_outils or {}
    return config.outil_choisi(phase, choix.get(phase.identifiant, ""))


def dossier_sortie(config: Configuration, chemin_etude: Path,
                   outil: Outil) -> Path | None:
    """Sous-dossier de rangement de l'outil, créé au besoin, ou None.

    Création par hub_actions, seul module autorisé à créer dans une étude
    (A1). Nécessaire même quand SimulHub ne nomme pas le fichier :
    AnimToVTKHDF.bat refuse un dossier de destination absent.
    """
    if not outil.sous_dossier_sortie:
        return None
    return assurer_sous_dossier(chemin_etude, outil.sous_dossier_sortie, config)


def destination(config: Configuration, chemin_etude: Path, outil: Outil,
                unite: Unite) -> Path | None:
    """Chemin du fichier que SimulHub demande à l'outil, ou None.

    None quand l'outil nomme lui-même sa sortie (sortie = fichier). Le nom
    vient de l'UNITE : en mode groupe, c'est le nom de base de la série qui
    nomme le fichier unique, pas le premier pas de temps.
    """
    if outil.sortie not in (SORTIE_FLUX, SORTIE_ARGUMENT, SORTIE_VOISIN):
        return None
    dossier = dossier_sortie(config, chemin_etude, outil) or unite.dossier
    voisine = sortie_voisine(outil, unite.principal.chemin)
    if voisine is not None:                  # nom choisi par l'outil, gardé tel quel
        return dossier / voisine.name
    # Une unité d'un seul fichier garde le nom complet de son entrée : sinon
    # 300 animations converties une à une produiraient 300 fois le même nom.
    nom = unite.base if len(unite.fichiers) > 1 else unite.principal.chemin.stem
    return dossier / (nom + outil.extension_sortie)


def dossier_execution(config: Configuration, chemin_etude: Path, outil: Outil,
                      unite: Unite) -> Path:
    """Répertoire courant du processus.

    Déterminant : OpenRADIOSS écrit ses résultats là où il tourne. Un outil
    qui range ses sorties à part sans que SimulHub nomme le fichier
    (sortie = fichier + sous_dossier_sortie) est exécuté
    DANS le dossier cible. Sinon, dans le dossier des entrées.
    """
    if outil.sortie == SORTIE_FICHIER and outil.sous_dossier_sortie:
        cible = dossier_sortie(config, chemin_etude, outil)
        if cible is not None:
            return cible
    return unite.dossier


def fichiers_menaces(config: Configuration, chemin_etude: Path, outil: Outil,
                     contenu: ContenuPhase) -> list[str]:
    """Noms des fichiers existants que relancer la phase remplacerait (Q7).

    Deux sources : les sorties déjà repérées par le scan, et les fichiers que
    SimulHub demandera à l'outil d'écrire. Dédupliqués par chemin résolu, sans
    quoi le décompte annoncé serait doublé. Les unités sont constituées
    d'abord : en mode groupe, 300 animations ne menacent qu'un fichier.
    """
    menaces: dict[Path, str] = {}
    for fichier in contenu.sorties:
        if fichier.chemin.exists():
            menaces[fichier.chemin.resolve()] = fichier.nom_affiche
    for unite in constituer_unites(contenu.entrees, outil.entree):
        cible = destination(config, chemin_etude, outil, unite)
        if cible is not None and cible.exists():
            menaces.setdefault(cible.resolve(), cible.name)
    return sorted(menaces.values())


def preparer_lancements(config: Configuration, chemin_etude: Path, outil: Outil,
                        contenu: ContenuPhase,
                        supplement: list[str] | None = None) -> list[Lancement]:
    """Construit un Lancement par exécution, à partir du .ini seul (Q4).

    Une exécution par fichier, ou par série, selon le mode d'entrée de
    l'OUTIL (I15) ; le découpage vient du cœur, tri des pas de temps compris
    (I16). `supplement` porte l'option d'écrasement confirmée (Q7).
    """
    supplement = supplement or []
    lancements: list[Lancement] = []
    for unite in constituer_unites(contenu.entrees, outil.entree):
        cible = destination(config, chemin_etude, outil, unite)
        lancements.append(Lancement(
            arguments=decouper(resoudre(
                outil.commande,
                variables_pour_unite(unite, chemin_etude, config, cible),
            )) + supplement,
            dossier_travail=dossier_execution(config, chemin_etude, outil, unite),
            libelle=unite.libelle,
            fichier_sortie=cible if outil.sortie == SORTIE_FLUX else None,
            a_ranger=((sortie_voisine(outil, unite.principal.chemin), cible)
                      if outil.sortie == SORTIE_VOISIN else None),
        ))
    total = len(lancements)
    for numero, lancement in enumerate(lancements, start=1):
        lancement.numero = numero
        lancement.total = total
    return lancements


# =============================================================================
# État observable
# =============================================================================

@dataclass(frozen=True)
class EtatTravail:
    """Instantané d'un travail, pour l'interface. Données seules, figées.

    `identifiant` est le chemin de l'étude en texte : il n'y a jamais deux
    travaux actifs sur une même étude (Q2), et l'interface web n'échange que
    des chaînes.
    """

    identifiant: str
    nom_etude: str
    phase: str            # identifiant de la phase EN COURS ou dernière lancée
    libelle: str          # libellé de cette phase
    statut: str
    faits: int
    total: int
    fils: int
    debut: float          # horodatage (secondes depuis 1970)
    duree: float          # secondes, figée à la fin
    derniere_ligne: str
    lignes: tuple[str, ...]
    code: int
    message: str          # erreur de lancement, ou alerte de fin
    explication: str      # traduction du code de retour (codes_retour)
    propositions: tuple[str, ...]   # phases à enchaîner, en attente d'accord
    ouvrir_sortie: bool   # la phase demande d'ouvrir ses sorties à la fin


@dataclass
class _Travail:
    """État MUTABLE d'un travail. Toujours manipulé sous le verrou du
    gestionnaire ; jamais remis à l'interface (voir EtatTravail)."""

    chemin_etude: Path
    nom_etude: str
    phase: Phase | None
    libelle: str
    lignes: deque
    statut: str = EN_COURS
    debut: float = 0.0
    debut_monotone: float = 0.0
    fin_monotone: float = 0.0
    duree_figee: float = 0.0
    faits: int = 0
    total: int = 0
    code: int = 0
    message: str = ""
    explication: str = ""
    derniere_ligne: str = ""
    executions: list[Execution] = field(default_factory=list)
    fils_restants: int = 0
    arret_demande: bool = False
    file_enchainement: list[Phase] = field(default_factory=list)
    propositions: list[Phase] = field(default_factory=list)

    @property
    def actif(self) -> bool:
        return self.statut == EN_COURS


# =============================================================================
# Gestionnaire
# =============================================================================

class GestionnaireTravaux:
    """Lance, suit, arrête et enchaîne les travaux de toutes les études.

    Usage type (interface web) :
        g = GestionnaireTravaux(config, journal=Path("/donnees/travaux.json"),
                                sur_changement=prevenir_les_pages)
        menaces = g.menaces(etude.chemin, phase, contenu)
        # ... l'utilisateur confirme si menaces ...
        g.lancer(etude.chemin, etude.nom, phase, contenu,
                 ecrasement_confirme=bool(menaces))
        g.instantane()      # à chaque rafraîchissement
        g.arreter(etude.chemin)

    Les réglages (`etudes_simultanees`, `conversions_paralleles`,
    `lignes_max`, `enchainement_auto`, `choix_outils`) sont de simples
    attributs : l'interface les met à jour quand les préférences changent.
    Ils valent pour les travaux lancés ENSUITE.
    """

    def __init__(self, config: Configuration, *,
                 etudes_simultanees: int = 2,
                 conversions_paralleles: int = 1,
                 lignes_max: int = 5000,
                 enchainement_auto: bool = False,
                 choix_outils: dict[str, str] | None = None,
                 journal: Path | None = None,
                 contenu_de: Callable[[Path], dict[str, ContenuPhase]] | None = None,
                 sur_changement: Callable[[], None] | None = None) -> None:
        """
        Args:
            config            : configuration chargée.
            etudes_simultanees: plafond de travaux actifs (Q2), au moins 1.
            conversions_paralleles: fils par lot, pour un outil parallélisable.
            lignes_max        : lignes de sortie gardées par travail, 0 = sans
                                limite (même sens que la préférence G21).
            enchainement_auto : vrai = les phases de `enchainer` partent seules
                                après un succès ; faux = elles sont PROPOSÉES
                                (`propositions`) et `enchainer()` les lance.
            choix_outils      : préférence outil_par_phase.
            journal           : fichier du journal des travaux (Q5), HORS des
                                études. None = pas de journal (tests, bureau).
            contenu_de        : rend le contenu par phase d'une étude, après
                                rescan. Par défaut, scan complet du cœur.
            sur_changement    : rappel sans argument, appelé à chaque
                                changement (Q6).
        """
        self.config = config
        self.etudes_simultanees = max(1, int(etudes_simultanees))
        self.conversions_paralleles = max(1, int(conversions_paralleles))
        self.lignes_max = max(0, int(lignes_max))
        self.enchainement_auto = bool(enchainement_auto)
        self.choix_outils = dict(choix_outils or {})
        self.journal = Path(journal) if journal is not None else None
        self._contenu_de = contenu_de or self._contenu_par_scan
        self._sur_changement = sur_changement
        self._verrou = threading.RLock()
        self._travaux: dict[str, _Travail] = {}
        self._fils: list[threading.Thread] = []
        self.erreurs_de_rappel = 0
        self.alerte = ""
        self._journal_utilisable = self.journal is not None
        self._reprendre_journal()

    # --- consultation ---------------------------------------------------------

    @staticmethod
    def _cle(chemin_etude: Path) -> str:
        return str(Path(chemin_etude))

    def occupee(self, chemin_etude: Path) -> bool:
        """Vrai si un travail est actif sur cette étude (Q2)."""
        with self._verrou:
            travail = self._travaux.get(self._cle(chemin_etude))
            return travail is not None and travail.actif

    def actifs(self) -> list[str]:
        """Identifiants des travaux actifs."""
        with self._verrou:
            return [cle for cle, tr in self._travaux.items() if tr.actif]

    def instantane(self) -> list[EtatTravail]:
        """Copie figée de tous les travaux connus, actifs d'abord."""
        with self._verrou:
            etats = [self._figer(cle, tr) for cle, tr in self._travaux.items()]
        return sorted(etats, key=lambda e: (e.statut != EN_COURS, -e.debut))

    def etat(self, chemin_etude: Path) -> EtatTravail | None:
        """Instantané du travail d'une étude, ou None."""
        with self._verrou:
            cle = self._cle(chemin_etude)
            travail = self._travaux.get(cle)
            return self._figer(cle, travail) if travail is not None else None

    def _figer(self, cle: str, tr: _Travail) -> EtatTravail:
        if tr.actif:
            duree = time.monotonic() - tr.debut_monotone
        else:
            duree = tr.duree_figee
        return EtatTravail(
            identifiant=cle,
            nom_etude=tr.nom_etude,
            phase=tr.phase.identifiant if tr.phase is not None else "",
            libelle=tr.libelle,
            statut=tr.statut,
            faits=tr.faits,
            total=tr.total,
            fils=len(tr.executions),
            debut=tr.debut,
            duree=max(0.0, duree),
            derniere_ligne=tr.derniere_ligne,
            lignes=tuple(tr.lignes),
            code=tr.code,
            message=tr.message,
            explication=tr.explication,
            propositions=tuple(p.identifiant for p in tr.propositions),
            ouvrir_sortie=bool(getattr(tr.phase, "ouvrir_sortie", False)),
        )

    # --- préparation, sans rien lancer -----------------------------------------

    def menaces(self, chemin_etude: Path, phase: Phase,
                contenu: ContenuPhase) -> list[str]:
        """Fichiers existants que `lancer` remplacerait (Q7). Ne lance rien.

        Peut créer le sous-dossier de sortie de l'outil (via hub_actions) :
        c'est une création, jamais une modification (A1).
        """
        outil = self._outil_ou_erreur(phase)
        try:
            return fichiers_menaces(self.config, chemin_etude, outil, contenu)
        except (ErreurSimulHub, ValueError) as erreur:
            raise ErreurTravaux(tr("Préparation impossible : {erreur}").format(erreur=erreur)) from erreur

    def _outil_ou_erreur(self, phase: Phase) -> Outil:
        if not getattr(phase, "outil", ""):
            raise ErreurTravaux(tr("La phase « {libelle} » ne lance aucun outil.").format(libelle=phase.libelle))
        outil = outil_de(self.config, phase, self.choix_outils)
        if outil is None:
            raise ErreurTravaux(tr("L'outil « {outil} » n'est pas déclaré.").format(outil=phase.outil))
        return outil

    # --- lancement ------------------------------------------------------------

    def lancer(self, chemin_etude: Path, nom_etude: str, phase: Phase,
               contenu: ContenuPhase, *, ecrasement_confirme: bool = False) -> str:
        """Lance une phase sur tous ses fichiers d'entrée. Rend l'identifiant.

        Raises:
            ErreurTravaux : étude occupée, plafond atteint (Q2), aucun fichier
                            d'entrée, outil absent, sorties existantes sans
                            accord (Q7), préparation impossible.
        """
        chemin_etude = Path(chemin_etude)
        if not contenu.entrees:
            raise ErreurTravaux(
                tr("« {libelle} » : aucun fichier d'entrée dans cette étude.").format(libelle=phase.libelle)
            )
        outil = self._outil_ou_erreur(phase)
        try:
            existantes = fichiers_menaces(self.config, chemin_etude, outil, contenu)
        except (ErreurSimulHub, ValueError) as erreur:
            raise ErreurTravaux(tr("Préparation impossible : {erreur}").format(erreur=erreur)) from erreur
        if existantes and not ecrasement_confirme:
            apercu = ", ".join(existantes[:5])
            if len(existantes) > 5:
                apercu += f"… (+{len(existantes) - 5})"
            raise ErreurTravaux(
                tr("Relancer « {libelle} » remplacerait {n} "
                   "fichier(s) : {apercu}. Confirmez l'écrasement pour continuer.").format(libelle=phase.libelle, n=len(existantes), apercu=apercu)
            )
        supplement = (decouper(outil.option_ecrasement)
                      if existantes and outil.option_ecrasement else [])
        lancements, environnement = self._preparer(chemin_etude, outil,
                                                   contenu, supplement)

        cle = self._cle(chemin_etude)
        with self._verrou:
            self._verifier_place(cle)           # Q2, sous verrou
            travail = _Travail(
                chemin_etude=chemin_etude,
                nom_etude=nom_etude,
                phase=phase,
                libelle=phase.libelle,
                lignes=deque(maxlen=self.lignes_max or None),
                debut=time.time(),
                debut_monotone=time.monotonic(),
            )
            self._travaux[cle] = travail        # l'étude est réservée ICI
            self._demarrer_lot(travail, outil, lancements, environnement)
            self._ecrire_journal()
        self._notifier()
        return cle

    def _preparer(self, chemin_etude: Path, outil: Outil, contenu: ContenuPhase,
                  supplement: list[str]) -> tuple[list[Lancement], dict | None]:
        try:
            lancements = preparer_lancements(self.config, chemin_etude, outil,
                                             contenu, supplement)
            environnement = construire_environnement(
                self.config.environnement_de(outil)
            )
        except (ErreurSimulHub, ValueError) as erreur:
            raise ErreurTravaux(tr("Préparation impossible : {erreur}").format(erreur=erreur)) from erreur
        if not lancements:
            raise ErreurTravaux(tr("Aucune exécution à faire pour cette phase."))
        return lancements, environnement

    def _verifier_place(self, cle: str) -> None:
        """Q2. Appelé SOUS VERROU, juste avant de réserver l'étude."""
        existant = self._travaux.get(cle)
        if existant is not None and existant.actif:
            raise ErreurTravaux(
                tr("{nom_etude} : un traitement est déjà en cours sur "
                   "cette étude (« {libelle} »). Attendez sa fin ou "
                   "arrêtez-le : deux traitements simultanés sur la même étude "
                   "s'écraseraient mutuellement leurs fichiers.").format(nom_etude=existant.nom_etude, libelle=existant.libelle)
            )
        self._verifier_plafond()

    def _verifier_plafond(self) -> None:
        """Q2, second volet : le nombre de travaux actifs. SOUS VERROU."""
        actifs = [tr for tr in self._travaux.values() if tr.actif]
        if len(actifs) >= self.etudes_simultanees:
            noms = ", ".join(tr.nom_etude for tr in actifs)
            raise ErreurTravaux(
                tr("{n} étude(s) travaillent déjà ({noms}). La limite "
                   "est de {etudes_simultanees}, modifiable dans les "
                   "réglages : au-delà, le disque devient le facteur limitant.").format(n=len(actifs), noms=noms, etudes_simultanees=self.etudes_simultanees)
            )

    def _demarrer_lot(self, travail: _Travail, outil: Outil,
                      lancements: list[Lancement],
                      environnement: dict | None) -> None:
        """Découpe le lot en paquets et démarre un fil par paquet. SOUS VERROU.

        Tourniquet plutôt que tranches contiguës : si les derniers fichiers
        sont plus gros, une tranche contiguë ferait un fil bien plus long que
        les autres. Le nombre de fils est compté AVANT le démarrage du premier
        (et non déduit des fils vivants) : deux fils qui finissent ensemble ne
        traitent jamais deux fois la fin du lot.
        """
        total = len(lancements)
        nombre = (max(1, min(self.conversions_paralleles, total))
                  if outil.parallelisable else 1)
        paquets: list[list[Lancement]] = [[] for _ in range(nombre)]
        for index, lancement in enumerate(lancements):
            paquets[index % nombre].append(lancement)
        paquets = [p for p in paquets if p]

        travail.statut = EN_COURS
        travail.faits = 0
        travail.total = total
        travail.code = 0
        travail.message = ""
        travail.explication = ""
        travail.propositions = []
        travail.executions = [Execution() for _ in paquets]
        travail.fils_restants = len(paquets)
        if len(paquets) > 1:
            travail.lignes.append(tr("--- {libelle} : {total} exécution(s), "
                                     "{n} en parallèle ---").format(libelle=travail.libelle, total=total, n=len(paquets)))

        for paquet, execution in zip(paquets, travail.executions):
            fil = threading.Thread(
                target=self._executer_paquet,
                args=(travail, outil, paquet, environnement, execution),
                name=f"travail:{travail.nom_etude}",
                daemon=True,
            )
            self._fils.append(fil)
            fil.start()

    # --- dans les fils ----------------------------------------------------------

    def _executer_paquet(self, travail: _Travail, outil: Outil,
                         paquet: list[Lancement], environnement: dict | None,
                         execution: Execution) -> None:
        """Corps d'un fil : les lancements d'un paquet, l'un après l'autre.

        Aucune exception ne doit sortir d'ici : un fil qui meurt muet
        laisserait l'étude occupée pour toujours.
        """
        code, message = 0, ""
        try:
            for lancement in paquet:
                if execution.arret_demande or travail.arret_demande:
                    code = CODE_ARRETE
                    break
                if lancement.total > 1:
                    self._ligne(travail, f"[{lancement.numero}/{lancement.total}] "
                                         f"{lancement.libelle}")
                try:
                    code = lancer_et_suivre(
                        lancement.arguments,
                        dossier_travail=lancement.dossier_travail,
                        environnement=environnement,
                        sur_ligne=lambda ligne, tr=travail: self._ligne(tr, ligne),
                        execution=execution,
                        fichier_sortie=lancement.fichier_sortie,
                    )
                    if code == 0 and lancement.a_ranger and not execution.arret_demande:
                        ranger_sortie(*lancement.a_ranger, self.config)
                except ErreurSimulHub as erreur:
                    code, message = CODE_LANCEMENT_IMPOSSIBLE, str(erreur)
                    break
                if execution.arret_demande or travail.arret_demande:
                    code = CODE_ARRETE
                    break
                with self._verrou:
                    travail.faits += 1
                self._notifier()
                if code != 0:
                    break   # Q3 / G10 : premier échec, on s'arrête
        except Exception as erreur:  # noqa: BLE001 — un fil ne meurt jamais muet
            code, message = CODE_LANCEMENT_IMPOSSIBLE, tr("Erreur inattendue : {erreur}").format(erreur=erreur)
        self._fil_termine(travail, outil, code, message)

    def _ligne(self, travail: _Travail, ligne: str) -> None:
        with self._verrou:
            travail.lignes.append(ligne)
            travail.derniere_ligne = ligne
        self._notifier()

    def _fil_termine(self, travail: _Travail, outil: Outil, code: int,
                     message: str) -> None:
        """Fin d'UN fil. Le premier échec arrête les autres fils du même
        travail (Q3) ; seul le dernier fil fait le compte rendu."""
        with self._verrou:
            if code != 0 and travail.code == 0:
                travail.code = code
                travail.message = message
                for execution in travail.executions:
                    execution.arreter()
            travail.fils_restants -= 1
            dernier = travail.fils_restants == 0
        if dernier:
            self._lot_termine(travail, outil)

    def _lot_termine(self, travail: _Travail, outil: Outil) -> None:
        """Compte rendu, statut déclaré, enchaînement. Dans le dernier fil.

        Sur un SUCCÈS, l'étude reste réservée (statut EN_COURS) pendant toute
        la clôture : écriture du statut, rescan, démarrage éventuel de la phase
        suivante. Sinon, entre la fin du moteur et le départ des conversions,
        une autre demande pourrait prendre l'étude et deux traitements y
        tourneraient ensemble (Q2). Dans hub_gui ce trou n'existait pas, tout
        se passant dans le fil de l'interface ; ici, il faut le fermer.
        """
        with self._verrou:
            code, message = travail.code, travail.message
            if travail.arret_demande and code in (0, CODE_ARRETE):
                code = travail.code = CODE_ARRETE
            if code != 0:
                if code == CODE_ARRETE:
                    travail.statut = ARRETE
                    travail.lignes.append(tr("--- Arrêté à votre demande ---"))
                else:
                    travail.statut = ECHEC
                    if not message:
                        travail.explication = outil.message_du_code(code)
                        detail = (f" {travail.explication}."
                                  if travail.explication else "")
                        travail.lignes.append(
                            tr("--- Le processus s'est terminé avec le code "
                               "{code}.{detail} ---").format(code=code, detail=detail)
                        )
                travail.file_enchainement = []      # Q3
                travail.propositions = []
                self._figer_duree(travail)
                self._ecrire_journal()
            phase = travail.phase
        if code != 0 or phase is None:
            if phase is None:
                self._cloturer_si_inactif(travail)
            self._notifier()
            return
        self._notifier()

        # Succès : la phase est déclarée faite (action explicite de
        # l'utilisateur, comme dans hub_gui ; aucun commentaire ajouté, G22).
        try:
            etat = lire_etat(travail.chemin_etude, self.config)
            etat.definir(phase.identifiant, STATUT_FAIT)
            ecrire_etat(etat)
        except ErreurSimulHub as erreur:
            with self._verrou:
                travail.message = tr("Avancement non enregistré : {erreur}").format(erreur=erreur)

        try:
            self._apres_succes(travail, phase)
        except Exception as erreur:  # noqa: BLE001 — la clôture doit aboutir
            with self._verrou:
                travail.message = tr("Enchaînement impossible : {erreur}").format(erreur=erreur)
        self._cloturer_si_inactif(travail)
        self._notifier()

    def _figer_duree(self, travail: _Travail) -> None:
        """Arrête le chronomètre du travail. SOUS VERROU."""
        travail.fin_monotone = time.monotonic()
        travail.duree_figee = travail.fin_monotone - travail.debut_monotone

    def _cloturer_si_inactif(self, travail: _Travail) -> None:
        """Libère l'étude si aucune phase suivante n'a démarré.

        Appelé à la fin de la clôture d'un succès et après `enchainer` :
        si aucun fil ne tourne pour ce travail, il passe à TERMINE.
        """
        with self._verrou:
            if travail.statut == EN_COURS and travail.fils_restants == 0:
                travail.statut = TERMINE
                if travail.arret_demande:
                    travail.lignes.append(tr("--- Enchaînement annulé à votre demande ---"))
                self._figer_duree(travail)
                self._ecrire_journal()

    def _apres_succes(self, travail: _Travail, phase: Phase) -> None:
        """Enchaînement (G11) : file en cours, sinon phases de `enchainer`."""
        with self._verrou:
            if travail.arret_demande:
                return
            file = list(travail.file_enchainement)
        if not file:
            file = self._suivantes(travail.chemin_etude, phase)
            if not file:
                return
            if not self.enchainement_auto:
                with self._verrou:
                    travail.propositions = file
                return
        self._lancer_file(travail, file)

    def _suivantes(self, chemin_etude: Path, phase: Phase) -> list[Phase]:
        """Phases de `enchainer` qui ont un outil ET des entrées après rescan."""
        candidates = [self.config.phase(i) for i in getattr(phase, "enchainer", ())]
        candidates = [p for p in candidates if p is not None and p.outil]
        if not candidates:
            return []
        par_phase = self._contenu_de(chemin_etude)
        return [p for p in candidates
                if par_phase.get(p.identifiant) and par_phase[p.identifiant].entrees]

    def _lancer_file(self, travail: _Travail, file: list[Phase]) -> None:
        """Dépile et lance la prochaine phase, dans le MÊME travail.

        L'étude reste réservée d'un bout à l'autre de l'enchaînement : on ne
        repasse pas par le plafond (Q2), c'est la suite d'un même geste.
        """
        par_phase = self._contenu_de(travail.chemin_etude)
        while file:
            phase = file.pop(0)
            contenu = par_phase.get(phase.identifiant)
            if contenu is None or not contenu.entrees:
                continue
            try:
                outil = self._outil_ou_erreur(phase)
                lancements, environnement = self._preparer(
                    travail.chemin_etude, outil, contenu, []
                )
            except ErreurTravaux as erreur:
                with self._verrou:
                    travail.message = tr("Enchaînement impossible : {erreur}").format(erreur=erreur)
                    travail.lignes.append(f"--- {travail.message} ---")
                self._notifier()
                return
            with self._verrou:
                if travail.arret_demande:
                    return
                travail.phase = phase
                travail.libelle = phase.libelle
                travail.file_enchainement = file
                travail.debut_monotone = time.monotonic()
                travail.debut = time.time()
                travail.lignes.append(tr("--- Enchaînement : {libelle} ---").format(libelle=phase.libelle))
                self._demarrer_lot(travail, outil, lancements, environnement)
                self._ecrire_journal()
            self._notifier()
            return

    # --- gestes de l'utilisateur -----------------------------------------------

    def enchainer(self, chemin_etude: Path) -> None:
        """Accepte les propositions d'enchaînement d'un travail terminé.

        Repasse par le plafond (Q2) : entre la fin du travail et l'accord,
        d'autres études ont pu démarrer.
        """
        cle = self._cle(chemin_etude)
        with self._verrou:
            travail = self._travaux.get(cle)
            if travail is None or not travail.propositions:
                raise ErreurTravaux(tr("Aucun enchaînement en attente pour cette étude."))
            if travail.actif:
                raise ErreurTravaux(tr("Cette étude travaille déjà."))
            self._verifier_plafond()
            file = list(travail.propositions)
            travail.propositions = []
            travail.statut = EN_COURS          # réservée pendant la préparation
            travail.arret_demande = False
        try:
            self._lancer_file(travail, file)
        finally:
            # Rien n'a pu partir (entrées disparues, préparation impossible) :
            # l'étude est libérée au lieu de rester occupée pour toujours.
            self._cloturer_si_inactif(travail)
        self._notifier()

    def refuser_enchainement(self, chemin_etude: Path) -> None:
        """Oublie les propositions d'enchaînement d'une étude."""
        with self._verrou:
            travail = self._travaux.get(self._cle(chemin_etude))
            if travail is not None:
                travail.propositions = []
        self._notifier()

    def arreter(self, chemin_etude: Path) -> bool:
        """Demande l'arrêt du travail d'une étude. Rend vrai s'il était actif.

        Vide aussi la file d'enchaînement (Q3). Les fichiers incomplets ne
        sont pas supprimés : c'est à l'utilisateur d'en décider.
        """
        with self._verrou:
            travail = self._travaux.get(self._cle(chemin_etude))
            if travail is None or not travail.actif:
                return False
            travail.arret_demande = True
            travail.file_enchainement = []
            travail.propositions = []
            travail.lignes.append(tr("--- Arrêt demandé… ---"))
            executions = list(travail.executions)
        for execution in executions:
            execution.arreter()
        self._notifier()
        return True

    def oublier(self, chemin_etude: Path) -> None:
        """Retire un travail TERMINÉ de la liste (fermeture de l'onglet)."""
        with self._verrou:
            cle = self._cle(chemin_etude)
            travail = self._travaux.get(cle)
            if travail is not None and not travail.actif:
                del self._travaux[cle]
                self._ecrire_journal()
        self._notifier()

    def attendre(self, delai: float | None = None) -> bool:
        """Attend la fin de tous les travaux. Rend vrai si tout est fini.

        Sert aux tests et à un arrêt propre du serveur. Les fils d'un
        enchaînement sont créés en cours de route : on boucle jusqu'à ce qu'il
        n'y en ait plus de vivant.
        """
        limite = None if delai is None else time.monotonic() + delai
        while True:
            with self._verrou:
                vivants = [f for f in self._fils if f.is_alive()]
                self._fils = vivants
            if not vivants:
                return not self.actifs()
            reste = None if limite is None else limite - time.monotonic()
            if reste is not None and reste <= 0:
                return False
            vivants[0].join(timeout=0.05 if reste is None else min(0.05, reste))

    # --- rappels (Q6) ---------------------------------------------------------------

    def _notifier(self) -> None:
        """Prévient l'interface, HORS verrou, sans jamais propager d'erreur."""
        rappel = self._sur_changement
        if rappel is None:
            return
        try:
            rappel()
        except Exception:  # noqa: BLE001 — Q6 : l'interface ne tue pas un calcul
            with self._verrou:
                self.erreurs_de_rappel += 1

    # --- rescan par défaut ----------------------------------------------------------

    def _contenu_par_scan(self, chemin_etude: Path) -> dict[str, ContenuPhase]:
        """Contenu par phase d'une étude, après un scan complet du cœur.

        Simple et sûr ; si un jour le scan complet devient trop long sur une
        grande racine, l'interface peut fournir `contenu_de`.
        """
        projets, _journal = scanner(self.config)
        cible = Path(chemin_etude).resolve()
        for etude in toutes_les_etudes(projets):
            if Path(etude.chemin).resolve() == cible:
                return etude.contenu_par_phase(self.config)
        return {}

    # --- journal (Q5) ---------------------------------------------------------------

    def _reprendre_journal(self) -> None:
        """Relit le journal au démarrage ; « en cours » devient « interrompu »."""
        if self.journal is None or not self.journal.exists():
            return
        try:
            donnees = json.loads(self.journal.read_text(encoding="utf-8"))
            if donnees.get("format") != FORMAT_JOURNAL:
                raise ValueError(tr("format {valeur!r} inconnu").format(valeur=donnees.get('format')))
            entrees = list(donnees.get("travaux", []))
        except (OSError, ValueError, AttributeError) as erreur:
            # Un journal illisible n'est jamais écrasé (règle du projet).
            self._journal_utilisable = False
            self.alerte = (tr("Journal des travaux illisible ({journal}) : "
                              "{erreur}. Il n'est pas modifié ; la journalisation "
                              "est suspendue jusqu'à ce qu'il soit réparé ou retiré.").format(journal=self.journal, erreur=erreur))
            return

        interrompus = False
        for entree in entrees:
            try:
                chemin = Path(entree["etude"])
                statut = entree.get("statut", "")
            except (KeyError, TypeError):
                continue
            if statut == EN_COURS:
                statut = INTERROMPU
                interrompus = True
            phase = self.config.phase(entree.get("phase", "")) if entree.get("phase") else None
            travail = _Travail(
                chemin_etude=chemin,
                nom_etude=str(entree.get("nom_etude", chemin.name)),
                phase=phase,
                libelle=str(entree.get("libelle", "")),
                lignes=deque(maxlen=self.lignes_max or None),
                statut=statut,
                debut=float(entree.get("debut", 0.0)),
                code=int(entree.get("code", 0)),
                message=str(entree.get("message", "")),
            )
            if statut == INTERROMPU:
                travail.message = (tr("Interrompu : SimulHub a été arrêté pendant ce "
                                      "travail. Les fichiers produits peuvent être "
                                      "incomplets."))
                travail.lignes.append(f"--- {travail.message} ---")
            self._travaux[self._cle(chemin)] = travail
        if interrompus:
            with self._verrou:
                self._ecrire_journal()

    def _ecrire_journal(self) -> None:
        """Écriture atomique du journal (Q5). Appelé SOUS VERROU.

        Les lignes de sortie n'y sont pas : le journal dit ce qui a tourné et
        comment ça s'est terminé, les listings sont sur le disque de l'étude.
        """
        if self.journal is None or not self._journal_utilisable:
            return
        donnees = {
            "format": FORMAT_JOURNAL,
            "travaux": [
                {
                    "etude": str(tr.chemin_etude),
                    "nom_etude": tr.nom_etude,
                    "phase": tr.phase.identifiant if tr.phase is not None else "",
                    "libelle": tr.libelle,
                    "statut": tr.statut,
                    "debut": tr.debut,
                    "code": tr.code,
                    "message": tr.message,
                }
                for tr in self._travaux.values()
            ],
        }
        try:
            self.journal.parent.mkdir(parents=True, exist_ok=True)
            descripteur, temporaire = tempfile.mkstemp(
                prefix=".travaux_", suffix=".tmp", dir=self.journal.parent
            )
            with os.fdopen(descripteur, "w", encoding="utf-8") as flux:
                json.dump(donnees, flux, ensure_ascii=False, indent=2)
            os.replace(temporaire, self.journal)
        except OSError as erreur:
            self.alerte = tr("Journal des travaux non écrit : {erreur}").format(erreur=erreur)
