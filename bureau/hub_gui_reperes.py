# -*- coding: utf-8 -*-
"""SimulHub — RL3. Éditeur partagé des repères locaux fixes.
RL4. `BrancheReperes` : branche « Repères locaux » de l'arbre Géométrie et
trièdres de la vue. Un repère n'existe que par les lignes qui l'utilisent : la
branche se déduit du modèle (`hub_reperes.recenser`) et n'écrit rien dans le
.shm. Les cases ne règlent que l'affichage, pour la session.
VERSION : 1.3 (2026-12-24, points O, X, Y, RL6) ; 1.2 (2026-12-24, RL4) ; 1.1 (2026-12-22, copie depuis une articulation) ; 1.0 (2026-12-21)
"""
from copy import deepcopy
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                               QGridLayout, QLabel, QLineEdit, QPushButton, QTreeWidgetItem, QVBoxLayout)
from bureau import hub_theme
from bureau.hub_gui_arbres import ROLE, desactiver_ligne
from coeur.hub_langue import tr
from mailleur import hub_reperes as rp

__version__ = "1.3"

REPERE, BRANCHE_REPERES = "repere", "reperes"     # genres des lignes de l'arbre Géométrie


class DialogueRepere(QDialog):
    def __init__(self, parent, onglet, valeur):
        super().__init__(parent)
        self.setWindowTitle(tr("Repère cartésien fixe"))
        cadre = QVBoxLayout(self)
        self.local = QCheckBox(tr("Utiliser un repère local"))
        self.local.setChecked(valeur is not None)
        cadre.addWidget(self.local)
        self.sources = QComboBox()
        self.sources.addItem(tr("Saisie libre (mm)"), None)
        modele = getattr(onglet, "modele", None)
        if modele:
            for s in modele.selections:
                if len(s.points) == 3 and not s.a_reparer() and all(p.point is not None for p in s.points):
                    self.sources.addItem(s.nom, rp.depuis_points([list(p.point) for p in s.points]))
            for c in [*modele.definitions.get("conditions", []), *modele.definitions.get("articulations", []),
                      *modele.calcul.charges]:
                if c.get("repere") is not None:
                    self.sources.addItem(tr("Copier depuis « {nom} »").format(nom=c["nom"]), c["repere"])
        cadre.addWidget(self.sources)
        aide = QLabel(tr("Trois sommets dans l’ordre O, X, Y ou coordonnées globales en mm. "
                         "X′ suit OX et Z′ est normal au plan OXY. Les coordonnées restent fixes après modification de la CAO."))
        aide.setWordWrap(True)
        cadre.addWidget(aide)
        grille = QGridLayout()
        cadre.addLayout(grille)
        self.champs = []
        for j, axe in enumerate("XYZ", 1):
            grille.addWidget(QLabel(axe), 0, j)
        for i, nom in enumerate((tr("Origine O"), tr("Point X"), tr("Point Y")), 1):
            grille.addWidget(QLabel(nom), i, 0)
            champs = [QLineEdit() for _ in range(3)]
            self.champs.append(champs)
            for j, champ in enumerate(champs, 1):
                grille.addWidget(champ, i, j)
                champ.textChanged.connect(self.actualiser)
                champ.textEdited.connect(lambda: self.sources.setCurrentIndex(0))
        self.apercu = QLabel()
        self.apercu.setWordWrap(True)
        cadre.addWidget(self.apercu)
        self.boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        cadre.addWidget(self.boutons)
        self.boutons.accepted.connect(self.accept)
        self.boutons.rejected.connect(self.reject)
        self.local.toggled.connect(self.actualiser)
        self.sources.currentIndexChanged.connect(lambda: self.remplir(self.sources.currentData()))
        self.remplir(valeur if valeur is not None else rp.depuis_points([[0, 0, 0], [1, 0, 0], [0, 1, 0]]))

    def remplir(self, points):
        if points is None:
            return
        try:
            xyz = rp.points_oxy(points)
        except ValueError:
            xyz = [[""] * 3] * 3
        for champs, point in zip(self.champs, xyz):
            for champ, v in zip(champs, point):
                champ.setText(str(v))
        self.actualiser()

    def valeur(self):
        if self.local.isChecked():
            return rp.depuis_points(
                rp.coordonnees([[c.text() for c in ligne] for ligne in self.champs]).tolist())
        return None

    def actualiser(self):
        actif = self.local.isChecked()
        self.sources.setEnabled(actif)
        for ligne in self.champs:
            for champ in ligne:
                champ.setEnabled(actif)
        try:
            axes = rp.base(self.valeur())
            texte = "\n".join(a + "′ = " + "   ".join(f"{v:.6g}" for v in axe)
                              for a, axe in zip("XYZ", axes))
            valide = True
        except ValueError as exc:
            texte, valide = str(exc), False
        self.apercu.setText(texte if actif else tr("Repère global"))
        self.boutons.button(QDialogButtonBox.Ok).setEnabled(valide)


class BoutonRepere(QPushButton):
    modifie = Signal()

    def __init__(self, onglet, valeur=None):
        super().__init__()
        self.onglet = onglet
        self.poser(valeur)
        self.clicked.connect(self.editer)

    def poser(self, valeur):
        self.valeur = deepcopy(valeur)
        self.setText(tr("Repère global…") if valeur is None else tr("Repère local fixe…"))

    def appliquer(self, ligne):
        if self.valeur is None or ligne["genre"] == "PLOAD":
            ligne.pop("repere", None)
        else:
            ligne["repere"] = deepcopy(self.valeur)

    def editer(self):
        dialogue = DialogueRepere(self, self.onglet, self.valeur)
        if dialogue.exec():
            self.poser(dialogue.valeur())
            self.modifie.emit()


class BrancheReperes:
    """RL4. Repères locaux dans l'arbre Géométrie et dans la vue 3D."""

    def __init__(self, onglet):
        self.o = onglet
        self.ligne = None               # branche, recréée avec l'arbre
        self.reperes = []
        self.caches = set()             # clés décochées
        self._montres = None            # dernier dessin demandé

    def creer(self):
        """Nouvelle branche, après que l'arbre a été vidé."""
        self.ligne = QTreeWidgetItem([tr("Repères locaux"), "0"])
        self.ligne.setData(0, ROLE, (BRANCHE_REPERES, None))
        self.ligne.setToolTip(0, tr("Repères des conditions, chargements et articulations. "
                                    "Un repère se crée dans la fiche de la ligne qui l’utilise."))
        self.o.arbre.addTopLevelItem(self.ligne)
        self.reperes, self._montres = [], None
        self.actualiser()

    def actualiser(self):
        """Relit le modèle ; l'arbre n'est refait que si les repères ont changé."""
        if self.ligne is None:
            return
        reperes = rp.recenser(self.o.modele)
        if reperes != self.reperes:
            self.reperes = reperes
            self._remplir()
        self.dessiner()

    def _remplir(self):
        choisis = self.choisis()
        bloque = self.o.arbre.blockSignals(True)
        self.ligne.takeChildren()
        for r in self.reperes:
            noms = list(dict.fromkeys(u[2] for u in r["usages"]))
            item = QTreeWidgetItem([", ".join(noms), ""])
            item.setData(0, ROLE, (REPERE, r["cle"]))
            if r["erreur"]:
                item.setText(1, tr("À corriger"))
                item.setForeground(1, QColor(hub_theme.courant().alerte_texte))
                info = r["erreur"]
            else:
                item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                item.setCheckState(0, Qt.Unchecked if r["cle"] in self.caches else Qt.Checked)
                info = "\n".join(nom + " = " + "   ".join(f"{v:.6g}" for v in valeurs) for nom, valeurs in zip(
                    ("O (mm)", "X′", "Y′", "Z′"), (rp.coordonnees(r["repere"])[0], *rp.base(r["repere"]))))
            if not any(u[3] for u in r["usages"]):
                desactiver_ligne(item)
            for colonne in (0, 1):
                item.setToolTip(colonne, ", ".join(noms) + "\n" + info)
            self.ligne.addChild(item)
            item.setSelected(r["cle"] in choisis)
        self.ligne.setText(1, str(len(self.reperes)))
        self._cocher_branche()
        self.ligne.setExpanded(True)
        self.o.arbre.blockSignals(bloque)

    def _cocher_branche(self):
        cles = [r["cle"] for r in self.reperes if not r["erreur"]]
        if not cles:                                     # rien à montrer : pas de case
            self.ligne.setData(0, Qt.CheckStateRole, None)
            return
        caches = sum(c in self.caches for c in cles)
        self.ligne.setFlags(self.ligne.flags() | Qt.ItemIsUserCheckable)
        self.ligne.setCheckState(0, Qt.Checked if not caches else
                                 Qt.Unchecked if caches == len(cles) else Qt.PartiallyChecked)

    def cocher(self, item):
        """Case d'un repère, ou de la branche pour tous."""
        genre, cle = item.data(0, ROLE)
        montre = item.checkState(0) != Qt.Unchecked
        for c in [r["cle"] for r in self.reperes] if genre == BRANCHE_REPERES else [cle]:
            (self.caches.discard if montre else self.caches.add)(c)
        bloque = self.o.arbre.blockSignals(True)
        for i, r in enumerate(self.reperes):
            if not r["erreur"]:
                self.ligne.child(i).setCheckState(0, Qt.Unchecked if r["cle"] in self.caches else Qt.Checked)
        self._cocher_branche()
        self.o.arbre.blockSignals(bloque)
        self.dessiner()

    def choisis(self):
        """Clés des repères choisis dans l'arbre."""
        return [i.data(0, ROLE)[1] for i in self.o.arbre.selectedItems() if i.data(0, ROLE)[0] == REPERE]

    def dessiner(self):
        """Trièdres cochés ; rien n'est refait si le dessin est le même."""
        choisis = self.choisis()
        montres = [(r["cle"], ", ".join(dict.fromkeys(u[2] for u in r["usages"])), r["cle"] in choisis)
                   for r in self.reperes if not r["erreur"] and r["cle"] not in self.caches]
        if montres == self._montres:
            return
        self._montres = montres
        par_cle = {r["cle"]: r["repere"] for r in self.reperes}
        self.o.vue.montrer_triedres([(rp.coordonnees(par_cle[c])[0], rp.base(par_cle[c]), nom, choisi)
                                     for c, nom, choisi in montres])
        self.o.zone.rendre()

    def _repere(self, cle):
        return next(r for r in self.reperes if r["cle"] == cle)

    def aller(self, cle, usage=0):
        """Ouvre la fiche de la ligne qui utilise ce repère."""
        from bureau.hub_gui_definitions import ARTICULATION, CONDITION
        famille, rang = self._repere(cle)["usages"][usage][:2]
        genre = {"conditions": CONDITION, "articulations": ARTICULATION}.get(famille, famille)
        return self.o.aller((genre, rang))

    def cadrer(self, cle):
        """Cadre l'origine du repère, sans tourner la caméra."""
        self.o.vue.cadrer([rp.coordonnees(self._repere(cle)["repere"])[0]])
        self.o.zone.rendre()

    def actions(self, menu, cle):
        """Clic droit : une entrée par ligne qui utilise le repère."""
        r = self._repere(cle)
        for i, usage in enumerate(r["usages"]):
            menu.addAction(tr("Ouvrir « {nom} »").format(nom=usage[2]), lambda i=i: self.aller(cle, i))
        menu.addAction(tr("Cadrer le repère"), lambda: self.cadrer(cle)).setEnabled(not r["erreur"])
