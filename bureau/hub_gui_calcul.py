# -*- coding: utf-8 -*-
"""SimulHub — atelier Calcul — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.9 (2026-12-22, M9 : bilan cliquable, alertes dans l’arbre, suppression confirmée, cible du choix) ; 1.8 (M7, AMS et historiques) ; 1.7 (2026-12-22, réglages Engine M7) ; 1.6 (2026-12-21, rotations RBODY) ; 1.5 (2026-12-21, mouvements imposés) ; 1.4 (2026-12-21, repères cartésiens fixes) ; 1.2 (2026-12-20, force distribuée). Édition manuelle déléguée à RadEdit Legacy. Arbre et fiches de l'onglet CAO. Le .shm garde les paramètres,
les chargements et les cartes. L'écriture n'utilise aucun widget.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import sys
from PySide6.QtCore import Qt, QProcess
from PySide6.QtGui import QColor, QFontDatabase
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPlainTextEdit,
    QPushButton, QSpinBox, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)
from coeur.hub_langue import tr
from mailleur.hub_force_distribuee import DISTRIBUEE, verifier_repartition
from mailleur.hub_calcul import MOUVEMENTS, ROTATIONS, periode, GRANDEURS, SORTIES, HISTORIQUES, MODES_DT, REGLAGES_ENGINE, nombre, points_courbe
from mailleur.hub_export_rad import sorties
from mailleur import hub_historiques as hist
from bureau import hub_theme
from bureau.hub_gui_arbres import desactiver_ligne, etat_arbre, restaurer_arbre, touches_arbre
from bureau.hub_gui_bilan import ListeBilan, Motif
from bureau.hub_gui_regroupement import groupe
from bureau.hub_gui_reperes import BoutonRepere

__version__ = "1.9"

ROLE = Qt.UserRole


def zone_texte(texte=""):
    zone = QPlainTextEdit()
    zone.setPlainText(texte)
    zone.setLineWrapMode(QPlainTextEdit.NoWrap)
    zone.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
    return zone


def valider_dialogue(dialogue, disposition, valider):
    boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    boutons.rejected.connect(dialogue.reject)
    def accepter():
        try:
            dialogue.resultat = valider()
        except ValueError as exc:
            QMessageBox.warning(dialogue, dialogue.windowTitle(), str(exc))
            return
        dialogue.accept()
    boutons.accepted.connect(accepter)
    disposition.addWidget(boutons)


class ReglagesEngine(QDialog):
    """Fiche native des réglages avancés, sans saisie de cartes RAD."""
    def __init__(self, parent, calcul):
        super().__init__(parent)
        self.setWindowTitle(tr("Réglages Engine"))
        self.resize(490, 400)
        d = QVBoxLayout(self)
        f = QFormLayout()
        d.addLayout(f)
        o = calcul.options_engine()
        mode = self.mode = QComboBox()
        for code, libelle in MODES_DT.items():
            mode.addItem(tr(libelle), code)  # LG8-ok
        mode.setCurrentIndex(mode.findData(o["mode_dt"]))
        f.addRow(tr("Contrôle du pas de temps"), mode)
        champs = self.champs = {}
        for cle, titre in (("facteur_dt", tr("Facteur de pas de temps")),
                           ("minimum_dt", tr("Pas cible du mass scaling (s)")),
                           ("debut_anim", tr("Début des animations (s)")),
                           ("fin_anim", tr("Arrêt des animations (s)")),
                           ("pas_anim", tr("Intervalle ANIM imposé (s)")),
                           ("limite_energie", tr("Arrêt : erreur d’énergie (rapport)")),
                           ("limite_masse", tr("Arrêt : masse ajoutée (rapport)"))):
            champ = champs[cle] = QLineEdit(o[cle])
            f.addRow(titre, champ)
        champs["fin_anim"].setPlaceholderText(tr("Fin du calcul"))
        champs["pas_anim"].setPlaceholderText(tr("Déduit du nombre d’intervalles"))
        for cle in ("limite_energie", "limite_masse"):
            champs[cle].setPlaceholderText(tr("Vide pour désactiver"))
            champs[cle].setToolTip(tr("Rapport décimal : 0,05 correspond à 5 %."))
        note = QLabel(tr("Le mass scaling ajoute de la masse au modèle. Contrôlez la masse ajoutée et le bilan énergétique."))
        note.setWordWrap(True)
        d.addWidget(note)
        for cle, titre in (("cycles_print", tr("Journal : cycles entre lignes")),
                           ("lignes_print", tr("Journal : lignes entre en-têtes"))):
            widget = champs[cle] = QSpinBox()
            widget.setRange(1, 1000000)
            widget.setValue(o[cle])
            f.addRow(titre, widget)
        console = QCheckBox(tr("Afficher aussi le journal dans la console"))
        console.setChecked(o["console"])
        d.addWidget(console)
        def adapter():
            champs["facteur_dt"].setEnabled(mode.currentData() != "solveur")
            champs["minimum_dt"].setEnabled(mode.currentData() in ("masse", "ams"))
            note.setVisible(mode.currentData() in ("masse", "ams"))
            if mode.currentData() == "ams":
                note.setText(tr("AMS sur tout le modèle. Vérifiez la convergence et les incompatibilités du solveur."))
            else:
                note.setText(tr("Le mass scaling ajoute de la masse au modèle. Contrôlez la masse ajoutée et le bilan énergétique."))
        mode.currentIndexChanged.connect(adapter)
        adapter()
        def resultat():
            valeurs = dict(mode_dt=mode.currentData(), console=console.isChecked())
            valeurs.update({k: w.value() if isinstance(w, QSpinBox) else w.text().strip()
                            for k, w in champs.items()})
            if valeurs["mode_dt"] not in ("masse", "ams"):
                valeurs["minimum_dt"] = ""
            if valeurs["mode_dt"] == "solveur":
                valeurs["facteur_dt"] = REGLAGES_ENGINE["facteur_dt"]
            copie = deepcopy(calcul)
            copie.reglages_engine = {k: v for k, v in valeurs.items() if v != REGLAGES_ENGINE[k]}
            # Contrôle des réglages de la fiche et des anciens blocs /DT.
            copie.engine("calcul")
            return copie.reglages_engine
        valider_dialogue(self, d, resultat)


class Charge(QDialog):
    """FD1. La courbe de force distribuée conserve la résultante saisie."""

    def __init__(self, parent, cibles, ligne, surfaces=(), pivots=()):
        super().__init__(parent)
        self.setWindowTitle(tr("Chargement temporel"))
        self.resize(490, 430)
        disposition = QVBoxLayout(self)
        form = QFormLayout()
        disposition.addLayout(form)
        nom = QLineEdit(ligne["nom"])
        form.addRow(tr("Nom"), nom)
        genre = self.grandeur = QComboBox()
        for code, texte in GRANDEURS.items():
            genre.addItem(tr(texte), code)  # LG8-ok
        genre.setCurrentIndex(genre.findData(ligne["genre"]))
        form.addRow(tr("Grandeur"), genre)
        cible = self.cible = QComboBox()
        cible.addItem(tr("(choisir)"), "")
        for n in cibles:
            cible.addItem(n, n)
        cible.setCurrentIndex(max(0, cible.findData(ligne["selection"])))
        form.addRow(tr("Cible"), cible)
        axe = QComboBox()
        axe.addItems(["X", "Y", "Z"])
        axe.setCurrentText(ligne["axe"])
        self.repere = BoutonRepere(parent, ligne.get("repere"))
        form.addRow(tr("Direction"), axe)
        form.addRow("", self.repere)
        libelle = QLabel(tr("Répartition"))
        repartition = self.repartition = QComboBox()
        repartition.addItem(tr("À parts égales entre les nœuds"), "noeuds")
        repartition.addItem(tr("Selon l’aire des faces"), "aire")
        repartition.setCurrentIndex(repartition.findData(ligne.get("repartition", "noeuds")))
        form.addRow(libelle, repartition)
        self.debut = QLineEdit(ligne.get("debut", ""))
        self.arret = QLineEdit(ligne.get("arret", ""))
        self.debut.setPlaceholderText("0")
        self.arret.setPlaceholderText(tr("Sans limite"))
        form.addRow(tr("Début (s)"), self.debut)
        form.addRow(tr("Arrêt (s)"), self.arret)
        note = self.note = QLabel()
        note.setWordWrap(True)
        note.setProperty("role", "note")
        disposition.addWidget(note)

        def adapter():
            code = genre.currentData()
            for i in range(1, cible.count()):
                cible.model().item(i).setEnabled(code not in ROTATIONS or cible.itemData(i) in pivots)
            if code in ROTATIONS and cible.currentData() not in pivots:
                cible.setCurrentIndex(0)
            axe.setEnabled(code != "PLOAD")
            self.repere.setEnabled(code != "PLOAD")
            libelle.setVisible(code == DISTRIBUEE)
            repartition.setVisible(code == DISTRIBUEE)
            for champ in (self.debut, self.arret):
                form.setRowVisible(champ, code in MOUVEMENTS)
            note.setVisible(code in MOUVEMENTS or code in ("MOMENT", "PLOAD", "CLOAD", DISTRIBUEE))
            if code in MOUVEMENTS:
                note.setText(tr("Temps absolus du calcul. Le début ne décale pas la courbe. "
                                "Laissez les deux champs vides pour toute la durée."))
                if code == "IMPACC":
                    note.setText(tr("Accélération prescrite aux nœuds de la cible. ") + note.text())
            elif code == "MOMENT":
                note.setText(tr("Moment autour de l’axe choisi, selon la règle de la main droite."))
            elif code == "PLOAD":
                note.setText(tr("Pression positive selon la normale sortante. Sélection de faces seules."))
            elif code == DISTRIBUEE:
                if repartition.currentData() == "aire":
                    note.setText(tr("Force totale en N, pondérée par les aires du maillage initial. "
                                    "Sélection de faces seules. L’axe reste fixe."))
                else:
                    note.setText(tr("Force totale en N, divisée par le nombre de nœuds distincts à la génération."))
            else:
                note.setText(tr("La force s’applique à chaque nœud du groupe."))

            if code in ROTATIONS:
                note.setText(tr("Choisissez le point de référence d’un corps rigide /RBODY actif.") + " " + note.text())

        genre.currentIndexChanged.connect(adapter)
        repartition.currentIndexChanged.connect(adapter)
        adapter()
        disposition.addWidget(QLabel(tr("Temps (s) et valeur · deux colonnes à coller depuis le tableur")))
        table = zone_texte(ligne["courbe"])
        disposition.addWidget(table)
        etat = QLabel()
        disposition.addWidget(etat)
        def controler():
            try:
                points = points_courbe(table.toPlainText())
                etat.setText(tr("{n} points · de {debut} à {fin} s").format(
                    n=len(points), debut=points[0][0], fin=points[-1][0]))
            except ValueError as exc:
                etat.setText(str(exc))
        table.textChanged.connect(controler)
        controler()
        def resultat():
            points_courbe(table.toPlainText())
            if not cible.currentData() or not nom.text().strip() or not genre.currentData():
                raise ValueError(tr("Renseignez le nom, la grandeur et la cible."))
            if genre.currentData() in ROTATIONS and cible.currentData() not in pivots:
                raise ValueError(tr("Choisissez le point de référence d’un corps rigide /RBODY actif."))
            charge = dict(ligne, nom=nom.text().strip(), genre=genre.currentData(),
                          selection=cible.currentData(), axe=axe.currentText(), courbe=table.toPlainText())
            if charge["genre"] == DISTRIBUEE:
                mode = repartition.currentData()
                verifier_repartition(mode, charge["selection"], surfaces)
                charge["repartition"] = mode
            else:
                charge.pop("repartition", None)
            for cle, champ in (("debut", self.debut), ("arret", self.arret)):
                charge.pop(cle, None)
                if charge["genre"] in MOUVEMENTS and champ.text().strip():
                    charge[cle] = champ.text().strip()
            if charge["genre"] in MOUVEMENTS:
                modele = getattr(parent, "modele", None)
                periode(charge, modele.calcul.fin if modele is not None else None)
            self.repere.appliquer(charge)
            return charge
        valider_dialogue(self, disposition, resultat)


class Suivi(QDialog):
    """Sélection native des historiques et définition d'une section manuelle."""
    def __init__(self, parent, cibles, ligne, elements=(), contacts=()):
        super().__init__(parent)
        self.setWindowTitle(tr("Historique"))
        disposition = QVBoxLayout(self)
        form = QFormLayout()
        disposition.addLayout(form)
        famille = self.famille = QComboBox()
        for code, titre in hist.FAMILLES.items():
            famille.addItem(tr(titre), code)  # LG8-ok
        famille.setCurrentIndex(famille.findData(ligne.get("famille", "NODE")))
        form.addRow(tr("Famille"), famille)
        cible, variable = self.cible, self.variable = QComboBox(), QComboBox()
        form.addRow(tr("Cible"), cible)
        form.addRow(tr("Grandeur"), variable)
        auxiliaires = []
        for titre in (tr("Nœuds du côté mesuré"), tr("Point origine du repère"),
                      tr("Point de l’axe X"), tr("Point du plan XY")):
            combo = QComboBox()
            combo.addItem(tr("(choisir)"), "")
            for n in cibles:
                combo.addItem(n, n)
            form.addRow(titre, combo)
            auxiliaires.append(combo)
        for combo, n in zip(auxiliaires, [ligne.get("cote", ""), *ligne.get("repere_section", [""]*3)]):
            combo.setCurrentIndex(max(0, combo.findData(n)))
        note = QLabel()
        note.setWordWrap(True)
        disposition.addWidget(note)
        def adapter():
            fam = famille.currentData()
            cible.clear()
            cible.addItem(tr("(choisir)"), "")
            for n in (contacts if fam == "INTER" else elements if fam in ("BRIC", "SECTIO") else cibles):
                cible.addItem(n, n)
            cible.setCurrentIndex(max(0, cible.findData(ligne["selection"])))
            variable.clear()
            for code, titre in (HISTORIQUES if fam == "NODE" else hist.VARIABLES[fam]).items():
                variable.addItem(tr(titre), code)  # LG8-ok
            variable.setCurrentIndex(max(0, variable.findData(ligne["genre"])))
            for combo in auxiliaires:
                form.setRowVisible(combo, fam == "SECTIO")
            texte = {
                "NODE": tr("Une série par nœud, dans le repère global."),
                "BRIC": tr("Une série par élément solide de la sélection."),
                "INTER": tr("Une série par interface générée par le contact."),
                "SECTIO": tr("Choisissez les éléments coupés, les nœuds d’un seul côté et trois sélections unitaires ordonnées dans ce côté. Le repère suit les nœuds.")
            }
            note.setText(texte[fam])
        famille.currentIndexChanged.connect(adapter)
        adapter()
        def resultat():
            if not cible.currentData() or not variable.currentData():
                raise ValueError(tr("Historique sans cible ou grandeur valide."))
            suivi = dict(ligne, selection=cible.currentData(), genre=variable.currentData())
            suivi.pop("famille", None)
            suivi.pop("cote", None)
            suivi.pop("repere_section", None)
            if famille.currentData() != "NODE":
                suivi["famille"] = famille.currentData()
                if suivi["famille"] == "SECTIO":
                    suivi["cote"] = auxiliaires[0].currentData()
                    suivi["repere_section"] = [c.currentData() for c in auxiliaires[1:]]
                hist.verifier_suivi(suivi, cibles, elements, contacts)
            return suivi
        valider_dialogue(self, disposition, resultat)


def ouvrir_radedit(fichier):
    """Même point d’entrée et même interpréteur que l’outil radedit de SimulHub."""
    script = Path(__file__).resolve().parents[1] / "outils" / "RadEdit" / "rad_gui.py"
    if not script.is_file() or not fichier.is_file():
        raise OSError(tr("RadEdit Legacy ou fichier de calcul introuvable."))
    resultat = QProcess.startDetached(sys.executable, [str(script), str(fichier.resolve())], str(script.parent))
    if not (resultat[0] if isinstance(resultat, tuple) else resultat):
        raise OSError(tr("Impossible de démarrer RadEdit Legacy."))


class AtelierCalcul:
    """Arbre de navigation, propriétés à droite et vue centrale de la cible."""
    def __init__(self, onglet):
        self.o = onglet
        self.branche = onglet.branche_modele
        self.arbre = QTreeWidget()
        self.arbre.setHeaderLabels([tr("Calcul"), ""])
        self.arbre.setColumnWidth(0, 205)
        self.arbre.currentItemChanged.connect(self.choisir)
        self.arbre.itemDoubleClicked.connect(self.ouvrir)
        self.arbre.setContextMenuPolicy(Qt.CustomContextMenu)
        self.arbre.customContextMenuRequested.connect(self.menu)
        touches_arbre(self.arbre, lambda: self.editer(False) if self.cle[1] >= 0 else None,
                      lambda: self.action("supprimer") if self.cle[1] >= 0 else None)
        self.cle = ("engine", -1)
        self.pose = False
        self.fiche, d, _ = onglet._fiche(tr("CALCUL EXPLICITE"))
        onglet.fiches.addWidget(self.fiche)
        f = QFormLayout()
        d.addLayout(f)
        self.nom = QLineEdit()
        self.nom.setPlaceholderText(onglet.chemin_maillage.stem)
        f.addRow(tr("Nom du calcul"), self.nom)
        self.fin = QLineEdit()
        self.intervalles = QSpinBox()
        self.intervalles.setRange(1, 1000000)
        self.historique = QLineEdit()
        self.historique.setPlaceholderText(tr("Vide pour désactiver"))
        f.addRow(tr("Durée (s)"), self.fin)
        f.addRow(tr("Intervalles ANIM"), self.intervalles)
        f.addRow(tr("Intervalle TH (s)"), self.historique)
        self.bilan_pieces = QCheckBox(tr("Historique par pièce (/TH/PART)"))
        d.addWidget(self.bilan_pieces)
        self.temps = onglet._texte(d, note=True)
        self.avances = QPushButton(tr("Réglages Engine"))
        self.avances.clicked.connect(self.regler_engine)
        d.addWidget(self.avances)
        onglet._surtitre(d, tr("RÉSULTATS ANIM"))
        self.options = QListWidget()
        self.options.setMinimumHeight(190)
        for cle, libelle in SORTIES.items():
            item = QListWidgetItem(tr(libelle))  # LG8-ok
            item.setData(ROLE, cle)
            item.setToolTip("/ANIM/" + cle)
            item.setCheckState(Qt.Unchecked)
            self.options.addItem(item)
        d.addWidget(self.options)
        self.provisoire = QCheckBox(tr("Autoriser le matériau provisoire"))
        self.provisoire.setToolTip(tr("Essais uniquement · E = 210000 MPa, ν = 0,3, ρ = 7850 kg/m³"))
        d.addWidget(self.provisoire)
        self.prevoir = QPushButton(tr("Aperçu Engine"))
        self.prevoir.clicked.connect(self.apercu)
        d.addWidget(self.prevoir)
        d.addStretch()
        for signal in (self.nom.textChanged, self.fin.textChanged, self.historique.textChanged, self.intervalles.valueChanged,
                       self.options.itemChanged, self.provisoire.toggled, self.bilan_pieces.toggled):
            signal.connect(self.modifier)
        self.detail, d, self.titre = onglet._fiche("")
        onglet.fiches.addWidget(self.detail)
        self.description = onglet._texte(d)
        self.bloc = zone_texte()
        self.bloc.setReadOnly(True)
        d.addWidget(self.bloc)
        self.ajout = QPushButton()
        self.ajout.setProperty("role", "primaire")
        self.ajout.clicked.connect(lambda: self.editer(True))
        d.addWidget(self.ajout)
        self.actions = []
        for libelle, action in ((tr("Modifier"), lambda: self.editer(False)),
                                (tr("Dupliquer"), lambda: self.action("copie")),
                                (tr("Activer / désactiver"), lambda: self.action("actif")),
                                (tr("Supprimer"), lambda: self.action("supprimer"))):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(action)
            d.addWidget(bouton)
            self.actions.append(bouton)
        d.addStretch()
        self.bilan, d, _ = onglet._fiche(tr("CONTRÔLE AVANT EXPORT"))
        onglet.fiches.addWidget(self.bilan)
        self.fichiers = onglet._texte(d)
        self.etat = onglet._texte(d)
        self.liste = ListeBilan()                                   # BL1–BL3
        self.liste.demande.connect(onglet.aller)
        d.addWidget(self.liste)
        self.generer = QPushButton(tr("Générer les deux .rad"))
        self.generer.setProperty("role", "primaire")
        self.generer.clicked.connect(lambda: self.branche.ecrire_starter())
        d.addWidget(self.generer)
        self.rapport = onglet._texte(d, note=True)
        onglet._surtitre(d, "RADEDIT LEGACY")
        onglet._texte(d, note=True).setText(tr(
            "Ouvrir les fichiers sur disque. Les retouches manuelles restent dans le .rad et ne sont pas reprises dans le .shm."))
        self.legacy = []
        for i, nom in enumerate(("Starter", "Engine")):
            bouton = QPushButton(tr("Ouvrir {nom} dans RadEdit Legacy").format(nom=nom))
            bouton.clicked.connect(lambda coche=False, rang=i: self.ouvrir_fichier(rang))
            self.legacy.append(bouton)
            d.addWidget(bouton)
        d.addStretch()

    def regler_engine(self):
        c = self.o.modele.calcul
        dialogue = ReglagesEngine(self.o, c)
        if dialogue.exec():
            c.reglages_engine = dialogue.resultat
            self.o._marquer_modifie()
            self.o._maj_modele()

    def ouvrir_fichier(self, rang):
        try:
            projet = self.o.modele.calcul.projet(self.o.chemin_maillage)
            ouvrir_radedit(sorties(projet)[rang])
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self.o, "RadEdit Legacy", str(exc))

    def actions_ajouter(self, menu):
        for famille, titre in (("charges", tr("Ajouter un chargement")),
                               ("suivis", tr("Ajouter un historique"))):
            action = menu.addAction(titre, lambda coche=False, f=famille: self.ajouter(f))
            action.setEnabled(self.o.modele is not None)

    def ajouter(self, famille, grandeur="CLOAD"):
        self.cle = (famille, -1)
        self.o.onglets_arbres.setCurrentWidget(self.arbre)
        self.remplir()
        self.editer(True, grandeur)

    def menu(self, position):
        item = self.arbre.itemAt(position)
        menu = QMenu(self.arbre)
        if item and item.data(0, ROLE)[1] >= 0:
            self.arbre.setCurrentItem(item)
            for bouton in self.actions:
                if not bouton.isHidden():
                    menu.addAction(bouton.text(), bouton.click)
        else:
            self.actions_ajouter(menu)
        menu.exec(self.arbre.viewport().mapToGlobal(position))

    def cibles(self):
        return [s.nom for s in self.o.modele.selections] + [
            r["nom"] for r in self.branche.definitions.references if r["actif"]]

    def charger(self):
        self.arbre.setEnabled(self.o.modele is not None)
        if self.o.modele is None:
            return
        self.pose = True
        c = self.o.modele.calcul
        self.nom.setText(c.nom)
        self.fin.setText(c.fin)
        self.intervalles.setValue(c.intervalles)
        self.historique.setText(c.historique)
        self.provisoire.setChecked(c.provisoire)
        self.bilan_pieces.setChecked(c.bilan_pieces)
        for i in range(self.options.count()):
            item = self.options.item(i)
            item.setCheckState(Qt.Checked if item.data(ROLE) in c.sorties else Qt.Unchecked)
        self.pose = False
        self.remplir()

    @groupe
    def remplir(self):
        repli = etat_arbre(self.arbre)
        self.arbre.blockSignals(True)
        self.arbre.clear()
        calc = self.o.modele.calcul
        items = self._lignes = {}
        def ajouter(parent, cle, texte, detail):
            item = QTreeWidgetItem(parent, [texte, detail])
            item.setData(0, ROLE, cle)
            item.setData(1, ROLE, detail)                    # détail sans alerte, repris par `_marquer`
            item.setToolTip(0, texte)
            items[cle] = item
            return item
        ajouter(self.arbre, ("engine", -1), tr("Durée et sorties"), "Engine")
        for famille, nom in (("charges", tr("Chargements")), ("suivis", tr("Historiques")),
                             ("cartes", tr("Anciennes cartes du projet"))):
            lignes = getattr(calc, famille)
            if famille == "cartes" and not lignes:
                continue
            parent = ajouter(self.arbre, (famille, -1), nom, str(len(lignes)))
            for i, ligne in enumerate(lignes):
                if famille == "charges":
                    titre, detail = ligne["nom"], ("P" if ligne["genre"] == "PLOAD" else ligne["axe"])
                elif famille == "suivis":
                    titre, detail = ligne["selection"] or "?", ligne.get("famille", "NODE") + " · " + ligne["genre"]
                else:
                    titre, detail = ligne["texte"].partition("\n")[0], ligne["destination"]
                enfant = ajouter(parent, (famille, i), titre, detail)
                if not ligne.get("actif", True):
                    desactiver_ligne(enfant)
        ajouter(self.arbre, ("export", -1), tr("Vérifier et générer"), ".rad")
        if self.cle not in items:
            self.cle = ("engine", -1)
        self.arbre.setCurrentItem(items[self.cle])
        restaurer_arbre(self.arbre, repli)
        self.arbre.blockSignals(False)
        self.actualiser()
        if self.o.onglets_arbres.currentWidget() is self.arbre:
            self.afficher()

    @groupe
    def modifier(self, *_):
        if self.pose or self.o.modele is None:
            return
        c = self.o.modele.calcul
        c.nom = self.nom.text().strip()
        c.fin, c.historique = self.fin.text(), self.historique.text()
        c.intervalles, c.provisoire = self.intervalles.value(), self.provisoire.isChecked()
        c.bilan_pieces = self.bilan_pieces.isChecked()
        c.sorties = [self.options.item(i).data(ROLE) for i in range(self.options.count())
                     if self.options.item(i).checkState() == Qt.Checked]
        self.o._marquer_modifie()
        self.o._maj_modele()

    def actualiser(self):
        """Textes de la fiche Durée et sorties, puis bilan (GD15)."""
        if self.o.modele is None:
            return
        c = self.o.modele.calcul
        try:
            o, fin, facteur, mini, debut, arret, pas = c.plan_engine()
            textes = [tr(MODES_DT[o["mode_dt"]])]  # LG8-ok
            if facteur is not None:
                textes.append(tr("Facteur de pas : {v}").format(v=f"{facteur:.6g}"))
            if o["mode_dt"] == "masse":
                textes.append(tr("Pas cible : {v} s (masse ajoutée)").format(v=f"{mini:.6g}"))
            elif o["mode_dt"] == "ams":
                textes.append(tr("Pas cible AMS : {v} s").format(v=f"{mini:.6g}"))
            if c.sorties:
                textes.append(tr("Intervalle ANIM · {pas} s").format(pas=f"{pas:.6g}"))
                textes.append(tr("De {debut} à {fin} s").format(debut=f"{debut:.6g}", fin=f"{arret:.6g}"))
            else:
                textes.append(tr("Animations désactivées"))
            self.temps.setText(" · ".join(textes))
            self.intervalles.setEnabled(not o["pas_anim"].strip())
        except (ValueError, ZeroDivisionError) as exc:
            self.temps.setText(str(exc))
        for bouton in self.legacy:
            bouton.setEnabled(False)
        try:
            projet = c.projet(self.o.chemin_maillage)
            for bouton, fichier in zip(self.legacy, sorties(projet)):
                bouton.setEnabled(fichier.is_file() and self.branche.tache is None)
                bouton.setToolTip(str(fichier))
            self.fichiers.setText("\n".join(f.name for f in sorties(projet)))
        except ValueError:
            self.fichiers.clear()
        self.branche._maj_starter()

    def poser_bilan(self, refus, remarques):
        """Motifs du dernier bilan (GD15) : liste, bouton et lignes de l'arbre."""
        if self.o.modele is None:
            return
        c = self.o.modele.calcul
        notes = list(remarques)
        if any(carte.get("actif", True) for carte in c.cartes):
            notes.append(Motif(tr("Cartes avancées · vérifier manuellement les références numériques."),
                               False, (("cartes", -1),)))
        if c.reglages_engine.get("mode_dt") == "ams":
            notes.append(Motif(tr("AMS sur tout le modèle. Vérifiez la convergence et les incompatibilités du solveur."),
                               False, (("engine", -1),)))
        if c.reglages_engine.get("mode_dt") == "masse":
            notes.append(Motif(tr("Le mass scaling ajoute de la masse au modèle. Contrôlez la masse ajoutée et le bilan énergétique."),
                               False, (("engine", -1),)))
        if c.provisoire:
            notes.append(Motif(tr("Matériau provisoire autorisé pour les essais."), False, (("engine", -1),)))
        self.liste.poser(list(refus) + notes)
        self.liste.setVisible(bool(refus or notes))
        self.etat.setText(
            tr("Génération bloquée : {n} point(s) à corriger. Cliquez sur une ligne pour ouvrir sa fiche.").format(
                n=len(refus)) if refus else
            tr("Contrôles préliminaires réussis, {n} point(s) à vérifier.").format(n=len(notes)) if notes else
            tr("Contrôles préliminaires réussis."))
        self.generer.setEnabled(self.branche.peut_ecrire() and not refus)
        self.rapport.setText(self.branche.dernier_rapport)
        self._marquer(refus)

    def _marquer(self, refus):
        """Alerte sur les lignes en cause et sur leur famille."""
        rouge = QColor(hub_theme.courant().erreur_texte)
        fautives = {cle for m in refus for cle in m.cles}
        for cle, item in getattr(self, "_lignes", {}).items():
            famille, i = cle
            detail = item.data(1, ROLE)
            motifs = [m.texte for m in refus if cle in m.cles]
            n = sum(1 for f, rang in fautives if f == famille and rang >= 0) if i < 0 else 0
            if cle == ("export", -1):
                n = len(refus)
            texte = f"⚠ {n}" if n and i < 0 else ("⚠ " + detail if motifs else detail)
            item.setText(1, texte)
            item.setToolTip(1, "\n".join(motifs) or detail)
            if texte != detail:
                item.setForeground(1, rouge)
            elif i < 0 or getattr(self.o.modele.calcul, famille)[i].get("actif", True):
                item.setData(1, Qt.ForegroundRole, None)

    def aller(self, cle):
        """Ouvre la fiche `cle` (GG28). Faux si la ligne n'existe plus."""
        item = getattr(self, "_lignes", {}).get(tuple(cle))
        if item is None:
            return False
        self.cle = tuple(cle)
        if self.o.onglets_arbres.currentWidget() is self.arbre:
            self.arbre.setCurrentItem(item)
        else:
            self.o.onglets_arbres.setCurrentWidget(self.arbre)      # `charger` refait l'arbre sur self.cle
        return True

    @groupe
    def choisir(self, item, *_):
        if item is not None:
            self.cle = tuple(item.data(0, ROLE))
            self.afficher()
            self.branche.maj_bandeau()

    def ouvrir(self, item, *_):
        self.choisir(item)
        if self.cle[0] in ("charges", "suivis"):
            self.editer(self.cle[1] < 0)

    @groupe
    def afficher(self):
        if not self.o.modele:
            return
        famille, i = self.cle
        if famille in ("engine", "export"):
            self.actualiser()
            self.o.fiches.setCurrentWidget(self.fiche if famille == "engine" else self.bilan)
            return
        charge = famille == "charges"
        self.titre.setText(tr("CHARGEMENTS") if charge else tr("CARTES AVANCÉES"))
        self.ajout.setVisible(famille != "cartes")
        self.ajout.setText(tr("Ajouter un chargement"))
        if famille == "suivis":
            self.titre.setText(tr("Historiques").upper())
            self.ajout.setText(tr("Ajouter un historique"))
        for rang, bouton in enumerate(self.actions):
            bouton.setVisible(i >= 0 and (famille != "cartes" or rang >= 2))
        self.bloc.setVisible(i >= 0 and famille != "suivis")
        if i < 0:
            self.description.setText(tr("Historiques sur les nœuds, solides, contacts ou sections.") if famille == "suivis" else
                                     tr("Appliquer une courbe à une sélection nommée ou à un point de référence.")
                                     if charge else tr("Blocs conservés en lecture seule. Pour modifier le fichier généré, ouvrir RadEdit Legacy."))
        else:
            ligne = getattr(self.o.modele.calcul, famille)[i]
            if charge or famille == "suivis":
                champs = [ligne.get("nom", "/TH/" + ligne.get("famille", "NODE")), ligne["genre"], ligne["selection"]]
                if charge and ligne["genre"] == DISTRIBUEE:
                    champs[1] = tr("Force distribuée (N)")
                    champs.append(tr("Par aire") if ligne.get("repartition") == "aire" else tr("À parts égales"))
                if charge and ligne["genre"] != "PLOAD":
                    champs.append(ligne["axe"] + ("′" if ligne.get("repere") is not None else ""))
                if charge and ligne["genre"] == "MOMENT":
                    champs[1] = tr("Moment (N·mm)")
                if charge and ligne["genre"] in MOUVEMENTS:
                    champs[1] = tr(GRANDEURS[ligne["genre"]])  # LG8-ok
                    champs.append(tr("De {debut} à {fin} s").format(
                        debut=ligne.get("debut", "0"), fin=ligne.get("arret", self.o.modele.calcul.fin)))
                if famille == "suivis" and ligne.get("famille") == "SECTIO":
                    champs.extend([ligne["cote"], *ligne["repere_section"]])
                self.description.setText(" · ".join(champs))
                self.bloc.setPlainText(ligne.get("courbe", ""))
                s = self.o.modele.selection(ligne["selection"])
                if famille == "suivis" and ligne.get("famille") == "INTER":
                    self.o.choisir_faces([])
                elif s:
                    self.o.montrer_selection(s)
                else:
                    self.o.choisir_faces([])
                self.dessiner_symboles()
            else:
                self.description.setText(ligne["destination"])
                self.bloc.setPlainText(ligne["texte"])
        self.o.fiches.setCurrentWidget(self.detail)

    def dessiner_symboles(self):
        """Symboles de la ligne courante, sans toucher au choix (EC4)."""
        famille, i = self.cle
        if self.o.modele is None or i < 0 or famille not in ("charges", "suivis"):
            return
        ligne = getattr(self.o.modele.calcul, famille)[i]
        if famille == "charges":
            self.o.edition.physique(ligne, self.o.modele.selection(ligne["selection"]))
        elif ligne.get("famille") == "INTER":
            contact = next((c for c in self.branche.definitions.contacts
                            if c["nom"] == ligne["selection"] and c["actif"]), None)
            if contact:
                self.o.edition.roles(self.branche._faces_roles(contact))

    def editer(self, nouveau, grandeur="CLOAD"):
        famille, i = self.cle
        c = self.o.modele.calcul
        lignes = getattr(c, famille)
        cible = self.o.edition.cible()                              # EC3
        if famille == "charges":
            defaut = dict(nom=tr("Chargement {n}").format(n=len(lignes)+1), genre=grandeur,
                          selection=cible.nom if cible else "",
                          axe="Z", courbe="0 0\n" + c.fin + " 0", actif=True)
            surfaces = {s.nom for s in self.o.modele.selections
                        if s.faces and not s.points and not s.pieces and not s.de_maillage() and not s.a_reparer()}
            dialogue = Charge(self.o, self.cibles(), defaut if nouveau else lignes[i], surfaces,
                              self.branche.definitions.pivots())
        elif famille == "suivis":
            defaut = dict(genre="REAC", actif=True,
                          selection=cible.nom if cible else "")
            elements = [s.nom for s in self.o.modele.selections
                        if (s.elements or s.pieces) and not (s.faces or s.points or s.noeuds or s.a_reparer())]
            contacts = [c["nom"] for c in self.branche.definitions.contacts if c["actif"]]
            dialogue = Suivi(self.o, self.cibles(), defaut if nouveau else lignes[i], elements, contacts)
        else:
            return
        if dialogue.exec():
            if nouveau:
                self.cle = famille, len(lignes)
                lignes.append(dialogue.resultat)
            else:
                lignes[i] = dialogue.resultat
            self.changement()

    def action(self, action):
        famille, i = self.cle
        lignes = getattr(self.o.modele.calcul, famille)
        if action == "copie":
            copie = deepcopy(lignes[i])
            copie["actif"] = False
            if famille == "charges":
                copie["nom"] += tr(" (copie)")
            lignes.insert(i+1, copie)
            self.cle = famille, i+1
        elif action == "actif":
            lignes[i]["actif"] = not lignes[i].get("actif", True)
        else:
            ligne = lignes[i]
            nom = ligne.get("nom") or ligne.get("selection") or ligne.get("texte", "").partition("\n")[0]
            if not self.o.confirmer_suppression(nom):
                return
            del lignes[i]
            self.cle = famille, -1
        self.changement()

    @groupe
    def changement(self):
        self.o._marquer_modifie()
        self.remplir()
        self.o._maj_modele()

    def apercu(self):
        try:
            texte = self.o.modele.calcul.engine(self.o.chemin_maillage.stem)
        except ValueError as exc:
            QMessageBox.warning(self.o, "Engine", str(exc))
            return
        fenetre = QDialog(self.o)
        fenetre.setWindowTitle(sorties(self.o.modele.calcul.projet(self.o.chemin_maillage))[1].name)
        disposition = QVBoxLayout(fenetre)
        zone = zone_texte(texte)
        zone.setReadOnly(True)
        disposition.addWidget(zone)
        fenetre.resize(560, 440)
        fenetre.exec()
