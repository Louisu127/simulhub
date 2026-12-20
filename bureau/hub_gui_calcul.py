# -*- coding: utf-8 -*-
"""SimulHub — atelier Calcul — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0. Arbre et fiches de l'onglet CAO. Le .shm garde les paramètres,
les chargements et les cartes. L'écriture n'utilise aucun widget.
"""
from __future__ import annotations

from copy import deepcopy
from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPlainTextEdit,
    QPushButton, QScrollArea, QSpinBox, QSplitter, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)
from coeur.hub_langue import tr
from mailleur.hub_calcul import CHARGES, SORTIES, HISTORIQUES, nombre, points_courbe, verifier_bloc
from mailleur.hub_export_rad import sorties
from radcoeur import rad_insertion as ri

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
        except (ValueError, ri.ErreurInsertion) as exc:
            QMessageBox.warning(dialogue, dialogue.windowTitle(), str(exc))
            return
        dialogue.accept()
    boutons.accepted.connect(accepter)
    disposition.addWidget(boutons)


class Charge(QDialog):
    def __init__(self, parent, cibles, ligne):
        super().__init__(parent)
        self.setWindowTitle(tr("Chargement temporel"))
        self.resize(490, 430)
        disposition = QVBoxLayout(self)
        form = QFormLayout()
        disposition.addLayout(form)
        nom = QLineEdit(ligne["nom"])
        form.addRow(tr("Nom"), nom)
        genre = QComboBox()
        for code, texte in CHARGES.items():
            genre.addItem(tr(texte), code)  # LG8-ok
        genre.setCurrentIndex(genre.findData(ligne["genre"]))
        form.addRow(tr("Grandeur"), genre)
        cible = QComboBox()
        cible.addItem(tr("(choisir)"), "")
        for n in cibles:
            cible.addItem(n, n)
        cible.setCurrentIndex(max(0, cible.findData(ligne["selection"])))
        form.addRow(tr("Cible"), cible)
        axe = QComboBox()
        axe.addItems(["X", "Y", "Z"])
        axe.setCurrentText(ligne["axe"])
        form.addRow(tr("Axe global"), axe)
        note = QLabel(tr("La force s’applique à chaque nœud du groupe."))
        note.setWordWrap(True)
        note.setProperty("role", "note")
        disposition.addWidget(note)
        def adapter():
            pression = genre.currentData() == "PLOAD"
            axe.setEnabled(not pression)
            note.setVisible(pression or genre.currentData() == "CLOAD")
            note.setText(tr("Pression positive selon la normale sortante. Sélection de faces seules.")
                         if pression else tr("La force s’applique à chaque nœud du groupe."))
        genre.currentIndexChanged.connect(adapter)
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
            return dict(ligne, nom=nom.text().strip(), genre=genre.currentData(),
                        selection=cible.currentData(), axe=axe.currentText(), courbe=table.toPlainText())
        valider_dialogue(self, disposition, resultat)


class Suivi(QDialog):
    """Sortie demandée sur chaque nœud d'une sélection ou sur un RP."""
    def __init__(self, parent, cibles, ligne):
        super().__init__(parent)
        self.setWindowTitle(tr("Historique nodal"))
        disposition = QVBoxLayout(self)
        form = QFormLayout()
        disposition.addLayout(form)
        cible, variable = QComboBox(), QComboBox()
        cible.addItem(tr("(choisir)"), "")
        for n in cibles:
            cible.addItem(n, n)
        cible.setCurrentIndex(max(0, cible.findData(ligne["selection"])))
        for code, texte in HISTORIQUES.items():
            variable.addItem(tr(texte), code)  # LG8-ok
        variable.setCurrentIndex(variable.findData(ligne["genre"]))
        form.addRow(tr("Cible"), cible)
        form.addRow(tr("Grandeur"), variable)
        disposition.addWidget(QLabel(tr("Une série par nœud, dans le repère global.")))
        def resultat():
            if not cible.currentData() or not variable.currentData():
                raise ValueError(tr("Historique sans cible ou grandeur valide."))
            return dict(ligne, selection=cible.currentData(), genre=variable.currentData())
        valider_dialogue(self, disposition, resultat)


class Carte(QDialog):
    """Les champs CFG alimentent le bloc modifiable. Seul le texte visible est inséré."""
    def __init__(self, parent, catalogue, ligne):
        super().__init__(parent)
        self.setWindowTitle(tr("Carte avancée"))
        self.resize(850, 580)
        disposition = QVBoxLayout(self)
        partage = QSplitter()
        disposition.addWidget(partage)
        gauche = QWidget()
        colonne = QVBoxLayout(gauche)
        filtre = QLineEdit()
        filtre.setPlaceholderText(tr("Rechercher un mot-clé ou un titre"))
        colonne.addWidget(filtre)
        liste = QListWidget()
        colonne.addWidget(liste)
        partage.addWidget(gauche)
        cartes = sorted(getattr(catalogue, "cartes", {}).values(), key=lambda c: (c.famille, c.cle))
        for i, c in enumerate(cartes):
            item = QListWidgetItem(f"{c.famille} · {', '.join(c.alias) or c.cle}\n{c.titre}")
            item.setData(ROLE, i)
            liste.addItem(item)
        if not cartes:
            filtre.setEnabled(False)
            liste.addItem(tr("Catalogue CFG indisponible"))
            liste.setEnabled(False)
        def filtrer(s):
            for i in range(liste.count()):
                item = liste.item(i)
                item.setHidden(s.casefold() not in item.text().casefold())
        filtre.textChanged.connect(filtrer)
        droite = QWidget()
        zone = QVBoxLayout(droite)
        partage.addWidget(droite)
        partage.setSizes([280, 540])
        destination = QComboBox()
        destination.addItems(["Starter", "Engine"])
        destination.setCurrentText(ligne["destination"])
        zone.addWidget(destination)
        mot = QLineEdit()
        mot.setPlaceholderText(tr("Mot-clé complet avec son identifiant éventuel"))
        zone.addWidget(mot)
        avis = QLabel()
        avis.setWordWrap(True)
        zone.addWidget(avis)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        zone.addWidget(defilement, 1)
        champs = []
        def proposer(item):
            c = cartes[item.data(ROLE)]
            lignes, alerte = ri.sequence_proposee(c)
            avis.setText(alerte or c.titre)
            alias = (c.alias or (c.cle,))[0].strip("/")
            if c.famille in {"PROP", "MAT", "INTER", "FAIL", "VISC"} and "/" not in alias:
                alias = c.famille + "/" + alias
            mot.setText("/" + alias)
            fiche = QWidget()
            forme = QFormLayout(fiche)
            champs.clear()
            for i, l in enumerate(lignes, 1):
                cocher = QCheckBox(tr("Ligne {i}").format(i=i))
                cocher.setChecked(True)
                forme.addRow(cocher)
                valeurs = []
                for titre, champ in zip(l.etiquettes, l.gabarit.champs):
                    valeur = QLineEdit()
                    valeur.setPlaceholderText(f"{champ.type} · {champ.largeur}")
                    forme.addRow(titre, valeur)
                    valeurs.append(valeur)
                champs.append((cocher, l.gabarit, valeurs))
            defilement.setWidget(fiche)
        liste.itemClicked.connect(proposer)
        inserer = QPushButton(tr("Composer le bloc depuis les champs"))
        zone.addWidget(inserer)
        zone.addWidget(QLabel(tr("Bloc à écrire · vérifier les identifiants et les unités")))
        texte = zone_texte(ligne["texte"])
        zone.addWidget(texte, 1)
        def composer():
            try:
                lignes = [ri.LigneProposee(g, tuple(v.text() for v in valeurs))
                          for case, g, valeurs in champs if case.isChecked()]
                bloc = ri.composer(mot.text().strip(), lignes)
                verifier_bloc(bloc, destination.currentText())
            except (ri.ErreurInsertion, ValueError) as exc:
                QMessageBox.warning(self, self.windowTitle(), str(exc))
                return
            texte.selectAll()
            texte.insertPlainText(bloc)
        inserer.clicked.connect(composer)
        def resultat():
            bloc = texte.toPlainText().rstrip("\n")
            verifier_bloc(bloc, destination.currentText())
            return dict(ligne, texte=bloc, destination=destination.currentText())
        valider_dialogue(self, disposition, resultat)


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
        self.generer = QPushButton(tr("Générer les deux .rad"))
        self.generer.setProperty("role", "principal")
        self.generer.clicked.connect(lambda: self.branche.ecrire_starter())
        d.addWidget(self.generer)
        self.rapport = onglet._texte(d, note=True)
        d.addStretch()

    def actions_ajouter(self, menu):
        for famille, titre in (("charges", tr("Ajouter un chargement")),
                               ("suivis", tr("Ajouter un historique")),
                               ("cartes", tr("Ajouter une carte"))):
            action = menu.addAction(titre, lambda coche=False, f=famille: self.ajouter(f))
            action.setEnabled(self.o.modele is not None)

    def ajouter(self, famille):
        self.cle = (famille, -1)
        self.o.onglets_arbres.setCurrentWidget(self.arbre)
        self.remplir()
        self.editer(True)

    def menu(self, position):
        item = self.arbre.itemAt(position)
        menu = QMenu(self.arbre)
        if item and item.data(0, ROLE)[1] >= 0:
            self.arbre.setCurrentItem(item)
            for bouton in self.actions:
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

    def remplir(self):
        self.arbre.blockSignals(True)
        self.arbre.clear()
        calc = self.o.modele.calcul
        items = {}
        def ajouter(parent, cle, texte, detail):
            item = QTreeWidgetItem(parent, [texte, detail])
            item.setData(0, ROLE, cle)
            item.setToolTip(0, texte)
            items[cle] = item
            return item
        ajouter(self.arbre, ("engine", -1), tr("Durée et sorties"), "Engine")
        for famille, nom in (("charges", tr("Chargements")), ("suivis", tr("Historiques nodaux")),
                             ("cartes", tr("Cartes avancées"))):
            lignes = getattr(calc, famille)
            parent = ajouter(self.arbre, (famille, -1), nom, str(len(lignes)))
            for i, ligne in enumerate(lignes):
                if famille == "charges":
                    titre, detail = ligne["nom"], ("P" if ligne["genre"] == "PLOAD" else ligne["axe"])
                elif famille == "suivis":
                    titre, detail = ligne["selection"] or "?", ligne["genre"]
                else:
                    titre, detail = ligne["texte"].partition("\n")[0], ligne["destination"]
                enfant = ajouter(parent, (famille, i), titre, detail)
                if not ligne.get("actif", True):
                    police = enfant.font(0)
                    police.setStrikeOut(True)
                    enfant.setFont(0, police)
            parent.setExpanded(True)
        ajouter(self.arbre, ("export", -1), tr("Vérifier et générer"), ".rad")
        if self.cle not in items:
            self.cle = ("engine", -1)
        self.arbre.setCurrentItem(items[self.cle])
        self.arbre.blockSignals(False)
        self.actualiser()
        if self.o.onglets_arbres.currentWidget() is self.arbre:
            self.afficher()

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
        if self.o.modele is None:
            return
        c = self.o.modele.calcul
        try:
            pas = nombre(c.fin) / c.intervalles
            self.temps.setText(tr("Intervalle ANIM · {pas} s").format(pas=f"{pas:.6g}") if c.sorties
                               else tr("Animations désactivées"))
        except (ValueError, ZeroDivisionError) as exc:
            self.temps.setText(str(exc))
        try:
            projet = c.projet(self.o.chemin_maillage)
            self.fichiers.setText("\n".join(f.name for f in sorties(projet)))
        except ValueError:
            self.fichiers.clear()
        erreurs = self.branche.problemes_export()
        if self.o.maillage is None or self.o.maillage_perime():
            erreurs.insert(0, tr("Maillage à générer ou à actualiser."))
        notes = self.branche.definitions.avertissements()
        if any(carte.get("actif", True) for carte in c.cartes):
            notes.append(tr("Cartes avancées · vérifier manuellement les références numériques."))
        if c.provisoire:
            notes.append(tr("Matériau provisoire autorisé pour les essais."))
        self.etat.setText("\n".join(["⚠ " + e for e in erreurs] + notes) or tr("Contrôles préliminaires réussis."))
        self.generer.setEnabled(self.branche.peut_ecrire() and not erreurs)
        self.rapport.setText(self.branche.dernier_rapport)

    def choisir(self, item, *_):
        if item is not None:
            self.cle = tuple(item.data(0, ROLE))
            self.afficher()

    def ouvrir(self, item, *_):
        self.choisir(item)
        if self.cle[0] in ("charges", "suivis", "cartes"):
            self.editer(self.cle[1] < 0)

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
        self.ajout.setText(tr("Ajouter un chargement") if charge else tr("Ajouter une carte"))
        if famille == "suivis":
            self.titre.setText(tr("Historiques nodaux").upper())
            self.ajout.setText(tr("Ajouter un historique"))
        for bouton in self.actions:
            bouton.setVisible(i >= 0)
        self.bloc.setVisible(i >= 0 and famille != "suivis")
        if i < 0:
            self.description.setText(tr("Une série par nœud, dans le repère global.") if famille == "suivis" else
                                     tr("Appliquer une courbe à une sélection nommée ou à un point de référence.")
                                     if charge else tr("Composer une carte CFG ou saisir un bloc Starter ou Engine."))
        else:
            ligne = getattr(self.o.modele.calcul, famille)[i]
            if charge or famille == "suivis":
                champs = [ligne.get("nom", "/TH/NODE"), ligne["genre"], ligne["selection"]]
                if charge and ligne["genre"] != "PLOAD":
                    champs.append(ligne["axe"])
                self.description.setText(" · ".join(champs))
                self.bloc.setPlainText(ligne.get("courbe", ""))
                s = self.o.modele.selection(ligne["selection"])
                faces = s.numeros() if s else []
                if s:
                    faces.extend(f for p in s.volumes() if p in self.o.geometrie.pieces
                                 for f in self.o.geometrie.pieces[p].faces)
                self.o.choisir_faces(faces)
                if s and s.points:
                    self.o.choisir_points(s.sommets(), ajouter=True)
            else:
                self.description.setText(ligne["destination"])
                self.bloc.setPlainText(ligne["texte"])
        self.o.fiches.setCurrentWidget(self.detail)

    def editer(self, nouveau):
        famille, i = self.cle
        c = self.o.modele.calcul
        lignes = getattr(c, famille)
        if famille == "charges":
            defaut = dict(nom=tr("Chargement {n}").format(n=len(lignes)+1), genre="CLOAD",
                          selection=self.o.selection_courante.nom if self.o.selection_courante else "",
                          axe="Z", courbe="0 0\n" + c.fin + " 0", actif=True)
            dialogue = Charge(self.o, self.cibles(), defaut if nouveau else lignes[i])
        elif famille == "suivis":
            defaut = dict(genre="REAC", actif=True,
                          selection=self.o.selection_courante.nom if self.o.selection_courante else "")
            dialogue = Suivi(self.o, self.cibles(), defaut if nouveau else lignes[i])
        else:
            defaut = dict(destination="Starter", texte="", actif=True)
            dialogue = Carte(self.o, getattr(self.branche.ressources(), "catalogue", None),
                             defaut if nouveau else lignes[i])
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
            if QMessageBox.question(self.o, tr("Supprimer"), tr("Supprimer cette ligne ?")) != QMessageBox.Yes:
                return
            del lignes[i]
            self.cle = famille, -1
        self.changement()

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
