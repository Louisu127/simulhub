# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_reglages.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.7 (2026-12-24 : période du scan automatique, G38 de hub_gui) ;
          1.6 (2026-12-17 : la confirmation de remplacement nomme les fichiers gardés) ;
          1.5 (2026-12-17 : onglet « Mises à jour », G32) ; 1.4 (2026-12-17 : onglet « Outils externes », installation depuis un zip, G31) ; 1.3 (2026-12-17 : réglages dans hub_config_local.ini, G30 ; import d'un ancien .ini ; version affichée) ; 1.2 (2026-12-16 : interface traduisible ; choix de la langue, appliqué au redémarrage) ; 1.1 (2026-12-14 : rangé dans bureau/, imports « from coeur import … ») ; avant : 1.0
================================================================================

ROLE DU MODULE
--------------
Boîte « Réglages » de SimulHub : préférences d'usage (enregistrées par
hub_reglages dans hub_preferences.json) et édition ciblée de hub_config.ini
(racines, commandes des outils, environnements).

Sortie de hub_gui.py en SimulHub 7.0 (hub_gui 6.0), sans changement de
comportement, comme prévu depuis la 6.2 (hub_gui dépassait 3400 lignes).
Ajouts de la 7.0 : choix de la branche principale de la carte (I18) ; les cases
« replier les phases vides » et « ouvrir le journal en cas d'anomalie »
disparaissent avec la disposition qui leur donnait un sens.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_gui.py            fenêtre principale, ouvre cette boîte
          |
    hub_gui_reglages.py   CE MODULE
          |
          +-- hub_reglages   seul autorisé à écrire préférences et .ini
          +-- hub_theme      thème appliqué à l'enregistrement

La boîte reçoit la fenêtre principale en parent et n'en utilise que trois
attributs : `config`, `preferences` et `_erreur`. Elle n'importe pas hub_gui
(import circulaire).

INVARIANTS (ceux de hub_gui qui la concernent, rappelés ici)
------------------------------------------------------------
  G12 L'interface n'écrit jamais le .ini elle-même : tout passe par
      hub_reglages, qui vérifie que le fichier modifié se recharge (R4).
  G18 La boîte affiche le TEXTE DU .INI, jamais la valeur résolue par le cœur
      (sans quoi l'enregistrement figerait la lettre du disque du jour).
  G25 Aucune couleur ici (H1 de hub_theme).
  G29 Textes affichés par tr() (coeur/hub_langue). La langue choisie ici est
      une préférence, appliquée au REDÉMARRAGE (hub_gui l'installe avant de
      construire la fenêtre).
  G30 (1.3) La boîte affiche les valeurs EFFECTIVES (livré + local, I22) et
      n'envoie à hub_reglages que les champs MODIFIÉS depuis l'ouverture.
      Envoyer tous les champs recopierait dans le fichier local des valeurs
      livrées que l'utilisateur n'a pas touchées : une correction du livré
      dans une mise à jour ne lui parviendrait plus. Un champ vidé est
      envoyé vide : il rend la valeur livrée (ou retire la racine).
  G31 (1.4) Onglet « Outils externes » : l'installation d'un programme depuis
      son zip passe ENTIÈREMENT par hub_installation (IN1–IN6). L'interface
      vérifie l'archive d'abord (analyser_zip, sans écrire), demande
      confirmation quand un dossier existant va être remplacé SANS COPIE
      (choix de Louis, 2026-12-17), puis extrait dans un fil à part avec une
      barre d'avancement et un bouton Annuler. La boîte Réglages ne se ferme
      pas pendant l'extraction.
  G32 (1.5) Onglet « Mises à jour » : recherche, téléchargement et
      préparation par coeur/hub_maj (MJ1–MJ6), dans un fil à part. Le
      remplacement des fichiers n'est JAMAIS fait par l'interface : elle
      confie à la fenêtre principale les arguments de maj_simulhub.py, qui
      est lancé une fois SimulHub fermé (refusé tant qu'un traitement tourne).
      Le canal choisi est un réglage personnel (fichier local).
================================================================================
"""

from __future__ import annotations

import os

from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QProgressDialog,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from pathlib import Path

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QFont

from bureau import hub_theme
from coeur import hub_langue
from coeur.hub_core import ErreurSimulHub
from coeur.hub_reglages import (
    MAXIMUM_LIGNES_SORTIE,
    MAXIMUM_SCAN_AUTO,
    MAXIMUM_PARALLELE,
    ErreurReglages,
    chemin_local_de,
    enregistrer_reglages,
    lire_valeurs_effectives,
    migrer_reglages,
    sauvegarder_reglages,
)
from coeur.hub_installation import (
    ErreurInstallation,
    analyser_zip,
    installer_depuis_zip,
    outils_installables,
)
from coeur import hub_maj
from coeur.hub_outils import interpreteur_fenetre
from coeur.hub_version import lire_version

from coeur.hub_langue import tr

__version__ = "1.7"

# Catalogues de traduction (convention gettext, voir coeur/hub_langue) :
# <racine de SimulHub>/langues/<code>/LC_MESSAGES/simulhub.po. Partie du
# logiciel, pas réglable dans le .ini. hub_gui les lit au démarrage.
DOSSIER_LANGUES = Path(__file__).resolve().parents[1] / "langues"
DOMAINE_LANGUES = "simulhub"


class TacheInstallation(QThread):
    """Extraction d'un zip d'outil dans un fil à part (G31).

    Le fil n'écrit rien lui-même : il appelle hub_installation (IN1–IN6) et
    rend le résultat par signaux, seuls messagers sûrs entre fils Qt.
    """

    avancement = Signal(int, int)      # octets écrits, octets au total
    termine = Signal(list, str)        # remarques, message d'erreur ou ""

    def __init__(self, chemin_zip, installable, config, parent=None) -> None:
        super().__init__(parent)
        self.chemin_zip = chemin_zip
        self.installable = installable
        self.config = config
        self.arret_demande = False

    def run(self) -> None:  # noqa: D401 — nom imposé par Qt
        try:
            remarques = installer_depuis_zip(
                self.chemin_zip, self.installable, self.config,
                sur_avancement=lambda fait, total: self.avancement.emit(fait, total),
                doit_arreter=lambda: self.arret_demande)
        except ErreurInstallation as erreur:
            self.termine.emit([], str(erreur))
            return
        self.termine.emit(remarques, "")


class TacheFond(QThread):
    """Exécute une fonction du cœur dans un fil à part (G32).

    La fonction reçoit (sur_avancement, doit_arreter) ; son résultat ou son
    message d'erreur revient par le signal `termine`.
    """

    avancement = Signal(int, int)
    termine = Signal(object, str)      # résultat, message d'erreur ou ""

    def __init__(self, fonction, parent=None) -> None:
        super().__init__(parent)
        self.fonction = fonction
        self.arret_demande = False

    def run(self) -> None:  # noqa: D401 — nom imposé par Qt
        try:
            resultat = self.fonction(lambda f, t: self.avancement.emit(f, t),
                                     lambda: self.arret_demande)
        except ErreurSimulHub as erreur:
            self.termine.emit(None, str(erreur))
            return
        self.termine.emit(resultat, "")


class FenetreReglages(QDialog):
    """Boîte de réglages : préférences d'usage et édition du hub_config.ini.

    L'édition du .ini est CHIRURGICALE et déléguée à hub_reglages (G12) : seule
    la ligne visée change, les commentaires du fichier sont préservés, et la
    configuration est rechargée à blanc avant d'être enregistrée. Une valeur
    fautive est refusée ici plutôt que de rendre SimulHub impossible à démarrer.

    Ce qui n'est PAS modifiable ici, volontairement : les étapes de classement,
    les phases et les branches. Ce sont des règles de pipeline dont l'ordre est
    significatif et qui demandent des commentaires pour rester compréhensibles.
    Elles se modifient dans le fichier, où la documentation est à côté.
    """

    def __init__(self, parent) -> None:
        """Args:
            parent : la fenêtre principale (FenetreSimulHub de hub_gui).
        """
        super().__init__(parent)
        self.fenetre = parent
        self.config = parent.config
        self.setWindowTitle(tr("Réglages de SimulHub"))
        self.resize(760, 560)

        self.champs: dict[tuple[str, str], QLineEdit] = {}
        # G30 : texte de chaque champ à l'ouverture, pour n'envoyer que les
        # champs modifiés.
        self.textes_initiaux: dict[tuple[str, str], str] = {}
        self.cases: dict[str, QCheckBox] = {}

        # G18 : le texte du fichier, lu une fois, sert de source d'affichage à
        # tous les onglets. Sans lui, on afficherait ce que le cœur a résolu et
        # on le réécrirait à l'enregistrement.
        # Un .ini illisible ici n'est pas bloquant : la boîte retombe sur les
        # valeurs du cœur, et l'enregistrement, lui, échouera avec un message.
        try:
            brut = lire_valeurs_effectives(self.config.chemin_ini)   # G30
        except ErreurReglages:
            brut = {}
        self.brut: dict[str, list[tuple[str, str]]] = brut
        # Index de consultation. Les clés sont comparées en minuscules, comme
        # le fait l'écriture ligne à ligne dans hub_reglages.
        self.index_brut: dict[tuple[str, str], str] = {
            (section, cle.lower()): valeur
            for section, paires in brut.items()
            for cle, valeur in paires
        }

        onglets = QTabWidget()
        onglets.addTab(self._onglet_general(), tr("Général"))
        onglets.addTab(self._onglet_racines(), tr("Racines"))
        onglets.addTab(self._onglet_outils(), tr("Outils"))
        onglets.addTab(self._onglet_environnements(), tr("Environnements"))
        onglets.addTab(self._onglet_outils_externes(), tr("Outils externes"))
        onglets.addTab(self._onglet_mises_a_jour(), tr("Mises à jour"))
        onglets.addTab(self._onglet_preferences(), tr("Préférences"))

        boutons = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel
        )
        boutons.button(QDialogButtonBox.Save).setText(tr("Enregistrer"))
        boutons.button(QDialogButtonBox.Cancel).setText(tr("Annuler"))
        boutons.accepted.connect(self.enregistrer)
        boutons.rejected.connect(self.reject)

        colonne = QVBoxLayout(self)
        colonne.addWidget(onglets)
        # Le fichier réellement écrit : le local s'il est déclaré (I22, R10).
        try:
            local = chemin_local_de(self.config.chemin_ini)
        except ErreurReglages:
            local = None
        self.chemin_local = local
        colonne.addWidget(QLabel(
            tr("SimulHub {version}. Fichier modifié : {chemin_ini}\n"
               "Une sauvegarde .sauvegarde est créée avant chaque enregistrement.").format(
                version=lire_version(),
                chemin_ini=local if local is not None else self.config.chemin_ini)
        ))
        bas = QHBoxLayout()
        if local is not None:
            # R12 : reprise unique des réglages d'un ancien hub_config.ini,
            # celui d'avant la séparation livré / local.
            importer = QPushButton(tr("Importer les réglages d'un ancien fichier…"))
            importer.setToolTip(tr(
                "Reprend les racines, chemins d'outils et environnements d'un ancien\n"
                "hub_config.ini (ou de sa copie .sauvegarde). Les règles du pipeline\n"
                "ne sont jamais reprises : les différences sont seulement listées."))
            importer.clicked.connect(self.importer_ancien)
            bas.addWidget(importer)
        bas.addStretch(1)
        bas.addWidget(boutons)
        colonne.addLayout(bas)

    # --- construction des onglets -------------------------------------------

    def _page(self) -> tuple[QWidget, QFormLayout]:
        """Une page défilante : le nombre d'outils n'est pas connu d'avance."""
        interieur = QWidget()
        formulaire = QFormLayout(interieur)
        zone = QScrollArea()
        zone.setWidgetResizable(True)
        zone.setWidget(interieur)
        return zone, formulaire

    def _champ(self, formulaire: QFormLayout, section: str, cle: str,
               libelle: str, valeur: str, aide: str = "") -> None:
        """Ajoute une ligne éditable reliée à (section, clé) du .ini.

        G18 : la valeur affichée est celle ÉCRITE DANS LE FICHIER quand la clé
        s'y trouve. L'argument `valeur` n'est qu'un repli, utilisé pour une clé
        absente du fichier (réglage laissé à sa valeur par défaut, ou nouvelle
        ligne à créer) ; il vient du cœur et peut être une valeur résolue.
        """
        brut = self.index_brut.get((section, cle.lower()))
        edition = QLineEdit(brut if brut is not None else str(valeur))
        if aide:
            edition.setToolTip(aide)
        self.champs[(section, cle)] = edition
        self.textes_initiaux[(section, cle)] = edition.text().strip()
        formulaire.addRow(libelle, edition)

    def _onglet_general(self) -> QWidget:
        page, formulaire = self._page()
        general = self.config
        self._champ(formulaire, "general", "profondeur_etude",
                    tr("Profondeur explorée sous une étude"),
                    general.profondeur_etude,
                    tr("Nombre de niveaux de sous-dossiers absorbés dans une étude."))
        self._champ(formulaire, "general", "dossiers_ignores",
                    tr("Dossiers ignorés"),
                    ", ".join(sorted(general.dossiers_ignores)),
                    tr("Noms exacts, séparés par des virgules."))
        self._champ(formulaire, "general", "prefixe_ignore",
                    tr("Préfixe des dossiers ignorés"), general.prefixe_ignore,
                    tr("Attention : le dossier d'état doit commencer par ce préfixe."))
        self._champ(formulaire, "general", "dossier_outils",
                    tr("Dossier des outils"), "outils",
                    tr("Relatif au dossier de SimulHub. Résolu en : ")
                    + str(general.dossier_outils))
        self._champ(formulaire, "interface", "seuil_repli",
                    tr("Replier une liste au-delà de"), general.seuil_repli,
                    tr("Nombre de fichiers."))
        self._champ(formulaire, "nouvelle_etude", "sous_dossiers",
                    tr("Squelette d'une nouvelle étude"),
                    ", ".join(general.sous_dossiers_etude))
        return page

    def _onglet_racines(self) -> QWidget:
        page, formulaire = self._page()
        formulaire.addRow(QLabel(
            tr("Dossiers parcourus au démarrage. Un dossier de niveau 1 y est un\n"
               "projet, un dossier de niveau 2 une étude.\n"
               "\n"
               "SimulHub est portable : la lettre du disque change d'une machine à\n"
               "l'autre. Écrivez donc {disque}\\Documents\\Simulations plutôt que\n"
               "E:\\Documents\\Simulations. Variables disponibles :\n"
               "   {disque}    lecteur où se trouve SimulHub, ex. « E: »\n"
               "   {simulhub}  dossier de SimulHub\n"
               "   {outils}    dossier des applications portables\n"
               "Un chemin relatif est résolu depuis le dossier de SimulHub.\n"
               "L'antislash après {disque} est obligatoire : « E:Documents » sans\n"
               "antislash désigne le dossier courant du lecteur, pas sa racine.")
        ))
        # Les clés (r1, r2...) sont celles du FICHIER, dans son ordre, et non
        # une renumérotation de config.racines : si le fichier contient r1 et
        # r3, réécrire sous les noms r1 et r2 laisserait r3 en place et
        # dupliquerait une racine.
        cles = [cle for cle, _ in self.brut.get("racines", [])]
        for numero, cle in enumerate(cles, start=1):
            self._champ(formulaire, "racines", cle, tr("Racine {numero} ({cle})").format(numero=numero, cle=cle), "")
        # Une ligne vide de plus, pour pouvoir en ajouter une sans éditer le
        # fichier à la main. Les valeurs vides sont ignorées à l'enregistrement.
        libre = 1
        while f"r{libre}" in cles:
            libre += 1
        self._champ(formulaire, "racines", f"r{libre}",
                    tr("Nouvelle racine (r{libre})").format(libre=libre), "")
        return page

    def _onglet_outils(self) -> QWidget:
        page, formulaire = self._page()
        formulaire.addRow(QLabel(
            tr("Commandes de lancement. Variables disponibles : {fichier},\n"
               "{dossier}, {nom}, {base}, {etude}, {outils}, {python}.\n"
               "Toujours écrire {outils}\\... plutôt qu'un chemin absolu : la\n"
               "lettre du disque change d'une machine à l'autre.")
        ))
        for outil in self.config.outils.values():
            self._champ(formulaire, f"outil:{outil.identifiant}", "commande",
                        outil.libelle, outil.commande,
                        tr("Identifiant : {identifiant}").format(identifiant=outil.identifiant))
        return page

    def _onglet_environnements(self) -> QWidget:
        page, formulaire = self._page()
        formulaire.addRow(QLabel(
            tr("Variables posées pour les processus lancés, sans toucher aux\n"
               "variables du poste. La clé PATH est ajoutée en tête, jamais\n"
               "remplacée ; ses dossiers sont séparés par des points-virgules.\n"
               "\n"
               "Les valeurs sont affichées TELLES QU'ECRITES dans le fichier.\n"
               "Utilisez {outils}, {simulhub} ou {disque} plutôt qu'un chemin\n"
               "absolu : la lettre du disque change d'une machine à l'autre.\n"
               "Une variable peut aussi réutiliser une variable déclarée plus\n"
               "haut dans la même section, par ex. {OPENRADIOSS_PATH}.")
        ))
        for environnement in self.config.environnements.values():
            titre = QLabel(f"— {environnement.identifiant} —")
            police = QFont()
            police.setBold(True)
            titre.setFont(police)
            formulaire.addRow(titre)
            section = f"environnement:{environnement.identifiant}"
            for cle, valeur in environnement.variables.items():
                self._champ(formulaire, section, cle, cle, valeur)
            if environnement.chemins:
                self._champ(formulaire, section, "PATH", "PATH",
                            ";".join(environnement.chemins),
                            tr("Dossiers séparés par des points-virgules."))
        if not self.config.environnements:
            formulaire.addRow(QLabel(tr("Aucun environnement déclaré.")))
        return page

    def _onglet_outils_externes(self) -> QWidget:
        """Programmes externes installables depuis leur zip (G31)."""
        page, formulaire = self._page()
        aide = QLabel(tr(
            "Choisissez l'archive .zip téléchargée d'un programme : SimulHub\n"
            "l'extrait au bon endroit dans le dossier des outils, d'après les\n"
            "commandes déclarées dans la configuration.\n"
            "\n"
            "Si le programme est déjà installé, son dossier est REMPLACÉ, sans\n"
            "copie : tout son contenu est effacé, y compris les réglages que le\n"
            "programme y aurait enregistrés. Fermez le programme avant.\n"
            "Les programmes livrés en installeur (.exe) ne sont pas pris en charge."))
        formulaire.addRow(aide)
        self.etats_outils: dict[str, tuple] = {}
        self.tache_installation: TacheInstallation | None = None
        try:
            installables = outils_installables(self.config)
        except ErreurInstallation:
            installables = []
        for installable in installables:
            etat = QLabel()
            etat.setWordWrap(True)
            etat.setToolTip(tr("Utilisé par : {outils}\nDossier : {chemin}\nExécutables attendus : {exe}").format(
                outils=", ".join(installable.libelles), chemin=installable.chemin,
                exe=", ".join(installable.executables)))
            bouton = QPushButton(tr("Installer depuis un zip…"))
            bouton.clicked.connect(lambda _=False, i=installable: self.installer_outil(i))
            ligne = QHBoxLayout()
            ligne.setContentsMargins(0, 0, 0, 0)
            ligne.addWidget(etat, 1)
            ligne.addWidget(bouton)
            conteneur = QWidget()
            conteneur.setLayout(ligne)
            formulaire.addRow(installable.dossier, conteneur)
            self.etats_outils[installable.dossier] = (installable, etat, bouton)
            self._afficher_etat_outil(installable.dossier)
        if not installables:
            formulaire.addRow(QLabel(tr("Aucun programme externe déclaré.")))
        return page

    def _afficher_etat_outil(self, dossier: str) -> None:
        """Installé, absent ou incomplet, d'après le disque."""
        installable, etat, _ = self.etats_outils[dossier]
        if installable.installe:
            etat.setText(tr("Installé"))
        elif not installable.chemin.exists():
            etat.setText(tr("Absent"))
        else:
            etat.setText(tr("Incomplet : il manque {liste}").format(
                liste=", ".join(installable.manquants)))

    def installer_outil(self, installable) -> None:
        """Choix du zip, vérification, confirmation, puis extraction (G31)."""
        if self.tache_installation is not None:
            return                      # une installation à la fois
        chemin, _ = QFileDialog.getOpenFileName(
            self, tr("Archive de {dossier}").format(dossier=installable.dossier),
            str(Path.home()), tr("Archives zip (*.zip)"))
        if not chemin:
            return
        try:
            plan = analyser_zip(Path(chemin), installable, self.config)
        except ErreurInstallation as erreur:
            self.fenetre._erreur(tr("Archive refusée"), str(erreur))
            return
        if plan.remplace:
            # IN2 de hub_installation : seuls les fichiers déclarés dans le
            # .ini (conserver) survivent ; le dire, ou dire que rien ne survit.
            if plan.conserves:
                garde = tr("tout son contenu sera effacé, sauf ces fichiers de réglages :\n"
                           "{liste}").format(liste="\n".join(f"  {c}" for c in plan.conserves))
            else:
                garde = tr("tout son contenu sera effacé, y compris les réglages que le\n"
                           "programme y a enregistrés.")
            reponse = QMessageBox.question(
                self, tr("Remplacer {dossier}").format(dossier=installable.dossier),
                tr("Le dossier {chemin} existe déjà. Il sera REMPLACÉ :\n"
                   "{garde}\n\n"
                   "{n} fichiers, {mo} Mo à extraire. Continuer ?").format(
                    chemin=installable.chemin, garde=garde, n=plan.fichiers,
                    mo=round(plan.octets / 1e6, 1)))
            if reponse != QMessageBox.Yes:
                return

        progression = QProgressDialog(
            tr("Extraction de {dossier}…").format(dossier=installable.dossier),
            tr("Annuler"), 0, 1000, self)
        progression.setWindowTitle(tr("Installation"))
        progression.setMinimumDuration(0)
        tache = TacheInstallation(Path(chemin), installable, self.config, self)
        self.tache_installation = tache
        self.progression = progression

        def avancer(fait: int, total: int) -> None:
            progression.setValue(int(1000 * fait / total) if total else 1000)

        def annuler() -> None:
            tache.arret_demande = True

        def fin(remarques: list, erreur: str) -> None:
            progression.reset()
            tache.wait()
            self.tache_installation = None
            self._afficher_etat_outil(installable.dossier)
            if erreur:
                self.fenetre._erreur(tr("Installation impossible"), erreur)
            else:
                QMessageBox.information(
                    self, tr("Installation"),
                    "\n\n".join([tr("{dossier} est installé.").format(dossier=installable.dossier)]
                                + remarques))

        tache.avancement.connect(avancer)
        tache.termine.connect(fin)
        progression.canceled.connect(annuler)
        tache.start()

    def reject(self) -> None:  # noqa: N802 — nom imposé par Qt
        """Pas de fermeture pendant une extraction ou un téléchargement."""
        if self.tache_installation is not None or self.tache_maj is not None:
            return
        super().reject()

    # --- mises à jour (G32) --------------------------------------------------

    def _onglet_mises_a_jour(self) -> QWidget:
        page, formulaire = self._page()
        self.racine_simulhub = Path(self.config.chemin_ini).parent
        self.tache_maj: TacheFond | None = None
        self.disponible = None
        installee = hub_maj.lire_installee(self.racine_simulhub)
        texte = installee.version
        if installee.commit:
            texte += tr(" (branche main, {commit})").format(commit=installee.commit[:7])
        formulaire.addRow(tr("Version installée"), QLabel(texte))

        self.choix_canal = QComboBox()
        self.choix_canal.addItem(tr("Stable : dernière version publiée"), "stable")
        self.choix_canal.addItem(tr("Développement : branche main, chaque PR fusionnée"), "developpement")
        self.choix_canal.setCurrentIndex(max(0, self.choix_canal.findData(self.config.maj_canal)))
        self.choix_canal.currentIndexChanged.connect(self._canal_change)
        formulaire.addRow(tr("Canal suivi"), self.choix_canal)

        self.case_maj_demarrage = QCheckBox(tr("Chercher une nouvelle version au démarrage"))
        self.case_maj_demarrage.setChecked(bool(self.fenetre.preferences.get("maj_verifier_au_demarrage")))
        formulaire.addRow(self.case_maj_demarrage)

        boutons = QHBoxLayout()
        rechercher = QPushButton(tr("Rechercher une mise à jour"))
        rechercher.clicked.connect(self.rechercher_maj)
        self.bouton_installer_maj = QPushButton(tr("Télécharger et installer"))
        self.bouton_installer_maj.setEnabled(False)
        self.bouton_installer_maj.clicked.connect(self.installer_maj)
        boutons.addWidget(rechercher)
        boutons.addWidget(self.bouton_installer_maj)
        boutons.addStretch(1)
        conteneur = QWidget()
        conteneur.setLayout(boutons)
        formulaire.addRow(conteneur)

        self.etat_maj = QLabel(tr("Pas encore recherché."))
        self.etat_maj.setWordWrap(True)
        formulaire.addRow(self.etat_maj)
        self.notes_maj = QPlainTextEdit()
        self.notes_maj.setReadOnly(True)
        self.notes_maj.setMaximumHeight(160)
        self.notes_maj.hide()
        formulaire.addRow(self.notes_maj)

        sauvegardes = hub_maj.sauvegardes(self.racine_simulhub)
        if sauvegardes:
            precedente = hub_maj.installee_de_sauvegarde(sauvegardes[0])
            retour = QPushButton(tr("Revenir à la version précédente ({version})").format(
                version=precedente.version or "?"))
            retour.clicked.connect(lambda: self.retour_maj(sauvegardes[0]))
            formulaire.addRow(retour)

        note = QLabel(tr(
            "SimulHub se ferme, remplace ses fichiers puis redémarre. Les études,\n"
            "les réglages personnels, les préférences et les outils externes ne\n"
            "sont jamais touchés. La version remplacée est gardée dans _maj\\."))
        note.setProperty("role", "secondaire")
        formulaire.addRow(note)
        return page

    def _canal_change(self) -> None:
        """Un autre canal rend caduque la dernière recherche."""
        self.disponible = None
        self.bouton_installer_maj.setEnabled(False)
        self.etat_maj.setText(tr("Pas encore recherché."))
        self.notes_maj.hide()

    def _lancer_maj(self, fonction, fin, titre: str | None = None) -> None:
        """Lance une fonction de hub_maj dans un fil, avec ou sans barre."""
        tache = TacheFond(fonction, self)
        self.tache_maj = tache
        progression = None
        if titre is not None:
            progression = QProgressDialog(titre, tr("Annuler"), 0, 1000, self)
            progression.setWindowTitle(tr("Mise à jour"))
            progression.setMinimumDuration(0)
            progression.canceled.connect(lambda: setattr(tache, "arret_demande", True))

            def avancer(fait: int, total: int) -> None:
                if total:
                    progression.setMaximum(1000)
                    progression.setValue(int(1000 * fait / total))
                else:
                    progression.setMaximum(0)       # taille inconnue : barre animée
            tache.avancement.connect(avancer)

        def termine(resultat, erreur: str) -> None:
            if progression is not None:
                progression.reset()
            tache.wait()
            self.tache_maj = None
            fin(resultat, erreur)
        tache.termine.connect(termine)
        tache.start()

    def rechercher_maj(self) -> None:
        if self.tache_maj is not None:
            return
        canal = self.choix_canal.currentData()
        self.etat_maj.setText(tr("Recherche en cours…"))
        depot = self.config.maj_depot
        racine = self.racine_simulhub

        def fin(disponible, erreur: str) -> None:
            if erreur:
                self.etat_maj.setText(erreur)
                return
            self.disponible = disponible
            if disponible.plus_recente:
                self.etat_maj.setText(tr("Nouvelle version disponible : {version}").format(version=disponible.version))
            else:
                self.etat_maj.setText(tr("SimulHub est à jour ({version}).").format(version=disponible.version))
            self.bouton_installer_maj.setEnabled(disponible.plus_recente)
            if disponible.notes.strip():
                self.notes_maj.setPlainText(disponible.notes)
                self.notes_maj.show()

        self._lancer_maj(lambda _a, _s: hub_maj.interroger(
            depot, canal, hub_maj.lire_installee(racine)), fin)

    def installer_maj(self) -> None:
        """Télécharge et prépare, puis confie l'application à la fermeture."""
        if self.tache_maj is not None or self.disponible is None:
            return
        if self.fenetre.travaux_actifs():
            self.fenetre._erreur(tr("Mise à jour"), tr(
                "Des traitements sont en cours : attendez leur fin avant de mettre "
                "SimulHub à jour (il doit redémarrer)."))
            return
        disponible = self.disponible
        racine = self.racine_simulhub

        def telecharger_et_preparer(sur_avancement, doit_arreter):
            zip_ = hub_maj.telecharger(
                disponible.url_zip, hub_maj.dossier_maj(racine) / "telechargement.zip",
                sur_avancement, doit_arreter)
            return hub_maj.preparer(zip_, racine)

        def fin(prepare, erreur: str) -> None:
            if erreur:
                self.fenetre._erreur(tr("Mise à jour impossible"), erreur)
                return
            reponse = QMessageBox.question(
                self, tr("Installer {version}").format(version=disponible.version),
                tr("SimulHub va se fermer, installer {version}, puis redémarrer.\n"
                   "Les réglages non enregistrés de cette boîte seront perdus.\n\n"
                   "Continuer ?").format(version=disponible.version))
            if reponse != QMessageBox.Yes:
                return
            arguments = [interpreteur_fenetre(), str(prepare / "maj_simulhub.py"),
                         "--cible", str(racine), "--source", str(prepare),
                         "--pid", str(os.getpid()), "--canal", disponible.canal,
                         "--commit", disponible.commit, "--date", disponible.date]
            self.done(QDialog.Rejected)
            self.fenetre.quitter_pour_maj(arguments, racine)

        self._lancer_maj(telecharger_et_preparer, fin,
                         tr("Téléchargement de {version}…").format(version=disponible.version))

    def retour_maj(self, sauvegarde: Path) -> None:
        """Réapplique la sauvegarde la plus récente (MJ3), par le même chemin."""
        if self.fenetre.travaux_actifs():
            self.fenetre._erreur(tr("Mise à jour"), tr(
                "Des traitements sont en cours : attendez leur fin."))
            return
        precedente = hub_maj.installee_de_sauvegarde(sauvegarde)
        reponse = QMessageBox.question(
            self, tr("Revenir en arrière"),
            tr("SimulHub va se fermer, remettre la version {version}, puis "
               "redémarrer. Continuer ?").format(version=precedente.version or "?"))
        if reponse != QMessageBox.Yes:
            return
        racine = self.racine_simulhub
        arguments = [interpreteur_fenetre(), str(racine / "maj_simulhub.py"),
                     "--cible", str(racine), "--source", str(sauvegarde),
                     "--pid", str(os.getpid()), "--retour"]
        self.done(QDialog.Rejected)
        self.fenetre.quitter_pour_maj(arguments, racine)

    def _onglet_preferences(self) -> QWidget:
        page, formulaire = self._page()
        libelles = {
            "conversion_automatique":
                tr("Convertir les résultats automatiquement à la fin d'un calcul\n"
                   "(sinon, la conversion est proposée)"),
            "confirmer_fermeture":
                tr("Demander confirmation avant de quitter"),
            "moniteur_au_dessus":
                tr("Garder la fenêtre de suivi (mode réduit) au-dessus des\n"
                   "autres applications"),
        }
        for cle, libelle in libelles.items():
            case = QCheckBox(libelle)
            case.setChecked(bool(self.fenetre.preferences.get(cle)))
            self.cases[cle] = case
            formulaire.addRow(case)

        # VERSION 5.6 : apparence. Appliquée dès l'enregistrement, sans
        # redémarrer (H5 de hub_theme).
        self.choix_theme = QComboBox()
        for choix in hub_theme.CHOIX_THEMES:
            self.choix_theme.addItem(tr(hub_theme.LIBELLES_THEMES[choix]), choix)  # LG8-ok
            nom_icone = {"systeme": "theme_systeme", "clair": "theme_clair",
                               "sombre": "theme_sombre"}[choix]
            self.choix_theme.setItemIcon(self.choix_theme.count() - 1,
                                         hub_theme.icone(nom_icone))
        index = self.choix_theme.findData(self.fenetre.preferences.get("theme"))
        self.choix_theme.setCurrentIndex(max(0, index))
        self.choix_theme.setToolTip(
            tr("« Comme Windows » suit le thème clair ou sombre du système, même\n"
               "s'il change pendant que SimulHub est ouvert.\n"
               "Les images de courbes exportées restent toujours sur fond blanc.")
        )
        formulaire.addRow(tr("Thème de l'interface"), self.choix_theme)

        # VERSION 1.2 : langue de l'interface (chantier de traduction). Les
        # noms de langue restent dans leur propre langue (NOMS_LANGUES) : on
        # reconnaît « English » même dans une interface qu'on ne lit pas.
        # Appliquée au REDÉMARRAGE : les textes sont posés à la construction
        # des fenêtres, et les retraduire à chaud demanderait de reconstruire
        # toute l'interface.
        self.choix_langue = QComboBox()
        for code in hub_langue.langues_disponibles(DOSSIER_LANGUES, DOMAINE_LANGUES):
            self.choix_langue.addItem(hub_langue.NOMS_LANGUES.get(code, code), code)
        self.langue_avant = self.fenetre.preferences.get("langue") or hub_langue.LANGUE_SOURCE
        index = self.choix_langue.findData(self.langue_avant)
        self.choix_langue.setCurrentIndex(max(0, index))
        self.choix_langue.setToolTip(
            tr("Langue des menus, boutons et messages de SimulHub.\n"
               "S'applique au prochain démarrage.\n"
               "Les noms de dossiers, de phases et le contenu des études ne\n"
               "sont pas traduits.")
        )
        formulaire.addRow(tr("Langue de l'interface"), self.choix_langue)

        # VERSION 1.0 de ce module (SimulHub 7.0) : branche dessinée sur la
        # ligne principale de la carte du pipeline (I18). Le premier choix,
        # vide, suit le .ini.
        self.choix_branche = QComboBox()
        principale_ini = self.config.branche_principale("")
        self.choix_branche.addItem(
            tr("Comme le .ini ({libelle})").format(libelle=principale_ini.libelle) if principale_ini else tr("Comme le .ini"), "")
        for branche in self.config.branches:
            if not branche.tronc:
                self.choix_branche.addItem(branche.libelle, branche.identifiant)
        index = self.choix_branche.findData(self.fenetre.preferences.get("branche_principale"))
        self.choix_branche.setCurrentIndex(max(0, index))
        self.choix_branche.setToolTip(
            tr("Branche dessinée à la suite du tronc sur la carte du pipeline.\n"
               "Les autres branches sont dessinées au-dessus. N'a aucun effet sur\n"
               "le classement des fichiers ni sur l'aval d'une phase.")
        )
        formulaire.addRow(tr("Branche principale de la carte"), self.choix_branche)

        self.parallele = QSpinBox()
        self.parallele.setRange(1, MAXIMUM_PARALLELE)
        self.parallele.setValue(int(self.fenetre.preferences.get("conversions_paralleles")))
        self.parallele.setToolTip(
            tr("1 = les conversions s'enchaînent l'une après l'autre.\n"
               "Au-delà du nombre de cœurs physiques, ou si l'outil est limité par\n"
               "le disque, on ralentit au lieu d'accélérer : à mesurer.\n"
               "N'a d'effet que sur les phases déclarées « parallelisable » dans le .ini.")
        )
        formulaire.addRow(tr("Conversions menées en parallèle"), self.parallele)

        self.etudes_simultanees = QSpinBox()
        self.etudes_simultanees.setRange(1, MAXIMUM_PARALLELE)
        self.etudes_simultanees.setValue(
            int(self.fenetre.preferences.get("etudes_simultanees"))
        )
        self.etudes_simultanees.setToolTip(
            tr("Nombre d'études pouvant travailler en même temps.\n"
               "Jamais deux traitements sur la MEME étude, quel que soit ce nombre.\n"
               "Le nombre total de processus est ce nombre multiplié par le précédent,\n"
               "et le disque reste le facteur limitant.")
        )
        formulaire.addRow(tr("Études travaillant en parallèle"), self.etudes_simultanees)

        # G21. Le pas de 500 évite de régler cette valeur à l'unité près, ce
        # qui n'aurait aucun sens : c'est un ordre de grandeur.
        self.lignes_max = QSpinBox()
        self.lignes_max.setRange(0, MAXIMUM_LIGNES_SORTIE)
        self.lignes_max.setSingleStep(500)
        self.lignes_max.setSpecialValueText(tr("illimité"))
        self.lignes_max.setValue(int(self.fenetre.preferences.get("lignes_max_sortie")))
        self.lignes_max.setToolTip(
            tr("Nombre de lignes gardées dans la sortie d'un travail.\n"
               "Au-delà, les lignes les plus ANCIENNES sont supprimées.\n"
               "0 = illimité : la mémoire monte tant que l'onglet reste ouvert,\n"
               "ce qui pèse sur un calcul de plusieurs heures.\n"
               "Le listing complet du moteur reste sur le disque (_0001.out).")
        )
        formulaire.addRow(tr("Lignes gardées dans la sortie"), self.lignes_max)

        # G38 de hub_gui.
        self.scan_auto = QSpinBox()
        self.scan_auto.setRange(0, MAXIMUM_SCAN_AUTO)
        self.scan_auto.setSingleStep(5)
        self.scan_auto.setSuffix(" s")
        self.scan_auto.setSpecialValueText(tr("désactivé"))
        self.scan_auto.setValue(int(self.fenetre.preferences.get("scan_auto_secondes")))
        self.scan_auto.setToolTip(
            tr("Temps entre deux lectures du disque en arrière-plan (5 s au minimum).\n"
               "Il s'allonge de lui-même si le disque est lent.\n"
               "0 = désactivé : le disque est encore relu en revenant sur la page\n"
               "Études, et avec F5.")
        )
        formulaire.addRow(tr("Relire les études toutes les"), self.scan_auto)

        # --- choix d'outil, pour les phases qui en proposent plusieurs -------
        # Construit à partir du .ini seul (G1) : aucun nom de phase ni d'outil
        # n'est écrit ici. Une phase qui n'offre qu'un outil n'apparaît pas —
        # une liste déroulante à une seule entrée n'apprend rien.
        self.choix_outils: dict[str, QComboBox] = {}
        preference = self.fenetre.preferences.get("outil_par_phase") or {}
        for phase in self.config.phases:
            possibles = self.config.outils_de_phase(phase)
            if len(possibles) < 2:
                continue
            liste = QComboBox()
            for outil in possibles:
                liste.addItem(outil.libelle, outil.identifiant)
            retenu = self.config.outil_choisi(
                phase, preference.get(phase.identifiant, "")
            )
            if retenu is not None:
                index = liste.findData(retenu.identifiant)
                if index >= 0:
                    liste.setCurrentIndex(index)
            liste.setToolTip(
                tr("Les outils proposés produisent des formats différents et se\n"
                   "rangent dans des sous-dossiers différents. Changer d'outil ne\n"
                   "supprime rien : les résultats déjà convertis restent en place.")
            )
            self.choix_outils[phase.identifiant] = liste
            formulaire.addRow(tr("Outil — {libelle}").format(libelle=phase.libelle), liste)
        return page

    # --- enregistrement ------------------------------------------------------

    def enregistrer(self) -> None:
        """Applique les préférences puis les modifications du .ini (G12).

        Les préférences d'abord : elles ne peuvent pas empêcher le démarrage.
        Le .ini ensuite, en une seule écriture vérifiée — si elle échoue, rien
        n'est modifié et la boîte reste ouverte pour corriger.
        """
        if self.tache_installation is not None or self.tache_maj is not None:
            return                      # G31, G32 : extraction ou téléchargement en cours
        try:
            for cle, case in self.cases.items():
                self.fenetre.preferences.definir(cle, case.isChecked())
            self.fenetre.preferences.definir(
                "conversions_paralleles", int(self.parallele.value())
            )
            self.fenetre.preferences.definir(
                "etudes_simultanees", int(self.etudes_simultanees.value())
            )
            # Ne s'applique qu'aux travaux OUVERTS ENSUITE : changer le
            # plafond d'un QPlainTextEdit déjà rempli ne rendrait pas les
            # lignes supprimées, et le tronquer en cours de calcul brouillerait
            # une sortie qu'on est peut-être en train de lire.
            self.fenetre.preferences.definir(
                "lignes_max_sortie", int(self.lignes_max.value())
            )
            self.fenetre.preferences.definir(
                "scan_auto_secondes", int(self.scan_auto.value()))
            self.fenetre.preferences.definir(
                "maj_verifier_au_demarrage", self.case_maj_demarrage.isChecked())
            self.fenetre.preferences.definir("theme", self.choix_theme.currentData())
            self.fenetre.preferences.definir("langue", self.choix_langue.currentData())
            self.fenetre.preferences.definir("branche_principale",
                                             self.choix_branche.currentData() or "")
            # Le dictionnaire est REECRIT en entier plutôt que mis à jour :
            # une phase qui n'offre plus qu'un outil doit voir sa préférence
            # disparaître, sinon elle ressusciterait le jour où un second
            # outil est déclaré à nouveau.
            self.fenetre.preferences.definir(
                "outil_par_phase",
                {identifiant: liste.currentData()
                 for identifiant, liste in self.choix_outils.items()
                 if liste.currentData()},
            )
            self.fenetre.preferences.enregistrer()
        except ErreurSimulHub as erreur:
            self.fenetre._erreur(tr("Préférences non enregistrées"), str(erreur))
            return

        # G30 : seuls les champs modifiés. Un champ vidé est envoyé vide (rend
        # la valeur livrée, ou retire la racine) ; hub_reglages l'ignore quand
        # le .ini livré ne déclare pas de fichier local (ancien fonctionnement).
        modifications = [
            (section, cle, edition.text().strip())
            for (section, cle), edition in self.champs.items()
            if edition.text().strip() != self.textes_initiaux.get((section, cle), "")
        ]
        # G32 : le canal de mise à jour, réglage personnel.
        if self.choix_canal.currentData() != self.config.maj_canal:
            modifications.append(("mise_a_jour", "canal", self.choix_canal.currentData()))
        try:
            if modifications:
                sauvegarder_reglages(self.config.chemin_ini)
                enregistrer_reglages(self.config.chemin_ini, modifications)
        except ErreurReglages as erreur:
            self.fenetre._erreur(tr("Configuration non enregistrée"), str(erreur))
            return

        # Le thème s'applique APRES l'écriture réussie des préférences : un
        # thème affiché mais non enregistré reviendrait au prochain démarrage,
        # ce qui ferait croire à un réglage perdu.
        hub_theme.appliquer(QApplication.instance(), self.choix_theme.currentData())
        self.accept()
        # La langue, elle, attend le redémarrage : le dire, sinon le choix
        # paraîtrait sans effet.
        if self.choix_langue.currentData() != self.langue_avant:
            QMessageBox.information(
                self.fenetre, tr("Langue de l'interface"),
                tr("La nouvelle langue s'appliquera au prochain démarrage de SimulHub."))

    def importer_ancien(self) -> None:
        """Reprend les réglages personnels d'un ancien hub_config.ini (R12).

        Après la reprise, la boîte se ferme comme après un enregistrement :
        la fenêtre principale recharge alors la configuration. Les champs
        affichés ici seraient sinon périmés, et un « Enregistrer » ensuite
        écraserait la reprise avec les anciennes valeurs affichées.
        """
        chemin, _ = QFileDialog.getOpenFileName(
            self, tr("Ancien fichier de configuration"),
            str(self.config.chemin_ini.parent),
            tr("Configuration SimulHub (*.ini *.sauvegarde);;Tous les fichiers (*)"))
        if not chemin:
            return
        try:
            rapport = migrer_reglages(Path(chemin), self.config.chemin_ini)
        except ErreurReglages as erreur:
            self.fenetre._erreur(tr("Import impossible"), str(erreur))
            return
        lignes = [tr("Réglages repris : {n}").format(n=len(rapport.reprises))]
        lignes += [f"  [{section}] {cle} = {valeur}" for section, cle, valeur in rapport.reprises]
        if rapport.ecartees:
            lignes.append("")
            lignes.append(tr("Différences NON reprises (règles du pipeline, à vérifier "
                             "à la main si vous les aviez modifiées) : {n}").format(n=len(rapport.ecartees)))
            lignes += [f"  [{section}] {cle}" for section, cle, _, _ in rapport.ecartees]
        boite = QMessageBox(self)
        boite.setWindowTitle(tr("Import des réglages"))
        boite.setText(tr("Import terminé.") if rapport.reprises
                      else tr("Aucun réglage personnel à reprendre."))
        boite.setDetailedText("\n".join(lignes))
        boite.exec()
        if rapport.reprises:
            self.accept()
