# -*- coding: utf-8 -*-
"""SimulHub — hub_gui_edition_cao.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.9 (2026-12-22, M9 : cible exacte, visibilité, cadrage, symboles des pièces montrées) ; 1.8 (2026-12-22, M6 : axes des articulations) ; 1.7 (2026-12-22, M6 : choix du type de contact, rôles nommés) ; 1.6 (2026-12-22, M6 : contacts et liaisons depuis la vue) ; 1.5 (2026-12-21, rotations RBODY) ; 1.4 (2026-12-21, mouvements imposés) ; 1.3 (2026-12-21, repères cartésiens fixes) ; 1.2 (2026-12-20, force distribuée).
EC1 Les filtres de vue ne modifient pas le modèle.
EC2 Le menu de la vue délègue les affectations à la branche Modèle.
EC3 (1.9) `cible` est la seule règle qui dit sur quoi porte une nouvelle ligne :
    le choix affiché s'il est nommé, la sélection courante si rien n'est choisi.
EC4 (1.9) Masquer retire du choix ce qui n'est plus montré, garde le reste, et
    redessine les symboles des seules pièces montrées. Les cibles enregistrées
    ne changent jamais.
"""
from __future__ import annotations

import numpy as np
from mailleur import hub_reperes as rp
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QCheckBox, QComboBox, QInputDialog, QLabel, QMenu, QPushButton, QSlider

from bureau.hub_gui_regroupement import groupe
from coeur.hub_langue import tr
from mailleur import hub_definitions_cao as dc, hub_maillage_cao as mc
from mailleur.hub_calcul import GRANDEURS, ROTATIONS, nombre, pic_courbe
from mailleur.hub_force_distribuee import DISTRIBUEE
from vue3d.hub_edition_cao import AXES, ROLES


__version__ = "1.9"


class EditionCAO:
    def __init__(self, onglet, barre):
        self.o = onglet
        self.appui = None
        self.ids = QPushButton(tr("Par numéro…"))
        self.ids.clicked.connect(self.par_numero)
        self.ids.setEnabled(False)
        barre.addWidget(self.ids)
        self.axe = QComboBox()
        self.axe.addItem(tr("Sans coupe"), "")
        for axe in "XYZ":
            self.axe.addItem(tr("Coupe {axe}").format(axe=axe), axe.lower())
        barre.addWidget(self.axe)
        self.position = QSlider(Qt.Horizontal)
        self.position.setRange(0, 1000)
        self.position.setValue(500)
        self.position.setTracking(False)
        self.position.setMaximumWidth(180)
        barre.addWidget(self.position)
        self.inverser = QCheckBox(tr("Inverser"))
        barre.addWidget(self.inverser)
        self.position.setEnabled(False)
        self.inverser.setEnabled(False)
        for signal in (self.axe.currentIndexChanged, self.position.valueChanged, self.inverser.toggled):
            signal.connect(self.couper)
        self.boutons = {}
        for titre, action, aide in (
                (tr("Masquer"), "masquer", tr("Cacher les pièces du choix.")),
                (tr("Isoler"), "isoler", tr("Montrer seulement les pièces du choix.")),
                (tr("Tout afficher"), "tout", tr("Montrer de nouveau toutes les pièces."))):
            bouton = self.boutons[action] = QPushButton(titre)
            bouton.setToolTip(aide)
            bouton.clicked.connect(lambda coche=False, a=action: self.visibilite(a))
            barre.addWidget(bouton)
        self.legende = QLabel()
        self.legende.setWordWrap(True)
        self.legende.setTextFormat(Qt.PlainText)
        self.legende.setProperty("role", "note")

    def maj_commandes(self):
        """Une commande sans effet possible est grisée."""
        o = self.o
        pret = o.geometrie is not None
        choix = pret and not o.choix_vide()
        for action in ("masquer", "isoler"):
            self.boutons[action].setEnabled(choix)
        self.boutons["tout"].setEnabled(pret and not o.vue.tout_visible())
        self.axe.setEnabled(pret)
        for bouton in (o.bouton_recadrer, o.bouton_vues, o.bouton_png):
            bouton.setEnabled(pret)
        o.bouton_cadrer.setEnabled(choix)

    def points_du_choix(self):
        """Coordonnées des entités choisies et montrées, pour le cadrage."""
        o, g, m = self.o, self.o.geometrie, self.o.maillage
        pieces = [p for p in o.pieces_choisies if o.vue.pieces_cao[p].visible]
        faces = [f for f in o.faces_choisies if o.vue.face_visible(f)] + [f for p in pieces for f in g.pieces[p].faces]
        rendu = [g.points[g.triangles[g.triangles_de_faces(faces)].ravel()],
                 o.vue.coordonnees_sommets([p for p in o.points_choisis if o.vue.sommet_visible(p)])]
        if m is not None:
            rendu.append(m.noeuds[np.isin(m.noeuds_ids, o.noeuds_choisis)])
            for k in np.unique(m.elements_types) if o.elements_choisis else ():
                rangs = np.isin(m.elements_ids, o.elements_choisis) & (m.elements_types == k)
                rendu.append(m.noeuds[m.elements[rangs, :k].ravel()])
        return np.concatenate([np.asarray(x, dtype=float).reshape(-1, 3) for x in rendu])

    def couper(self, *_):
        o = self.o
        axe = self.axe.currentData()
        self.position.setEnabled(bool(axe))
        self.inverser.setEnabled(bool(axe))
        if o.geometrie is None:
            return
        o.vue.axe_coupe = axe
        o.vue.position_coupe = self.position.value() / 1000
        o.vue.inverser_coupe = self.inverser.isChecked()
        if axe:
            mini, maxi = o.geometrie.boite()
            i = "xyz".index(axe)
            valeur = mini[i] + (maxi[i] - mini[i]) * o.vue.position_coupe
            self.position.setToolTip(f"{axe.upper()} = {valeur:.6g} mm")
        o.vue.mettre_a_jour()
        o.zone.rendre()

    @groupe
    def mode(self):
        o = self.o
        volume = o.mode_choix in ("noeuds", "elements")
        self.ids.setEnabled(volume and o.maillage is not None)
        if volume and o.maillage is not None and not o.case_maillage.isChecked():
            o.case_maillage.setChecked(True)
        o.vue.mode_maillage(volume)
        o.vue.montrer_survol(None)
        if volume and o.maillage is None:
            self.legende.setText(tr("Générez le maillage pour choisir ses entités."))
        elif volume:
            self.legende.setText(tr("Ctrl pour ajouter ou retirer. La coupe conserve les éléments dont le centre est visible."))
        else:
            self.legende.clear()

    def par_numero(self):
        o = self.o
        if o.maillage is None:
            return
        texte, ok = QInputDialog.getText(o, o.choix_mode.currentText(), tr("Numéros séparés par des espaces ou des virgules"))
        if not ok:
            return
        try:
            ids = sorted(set(map(int, texte.replace(",", " ").split())))
            o.choisir_entites(o.mode_choix, ids)
        except ValueError:
            o._avertir(tr("Vérifiez les numéros dans le maillage courant."))

    def pieces(self):
        o = self.o
        tags = set(o.pieces_choisies)
        for f in o.faces_choisies:
            tags.update(o.geometrie.faces[f].pieces)
        m = o.maillage
        if m is not None and (o.noeuds_choisis or o.elements_choisis):
            masque = np.isin(m.elements_ids, o.elements_choisis)
            if o.noeuds_choisis:
                indices = np.flatnonzero(np.isin(m.noeuds_ids, o.noeuds_choisis))
                masque |= np.isin(m.elements, indices).any(axis=1)
            tags.update(m.elements_pieces[masque].tolist())
        return tags

    @groupe
    def visibilite(self, action, pieces=None):
        """« masquer », « isoler » les pièces du choix, ou « tout » afficher."""
        o = self.o
        if not o.geometrie:
            return
        tags = set(self.pieces() if pieces is None else pieces)
        if action != "tout" and not tags:
            self.legende.setText(tr("Choisissez une pièce, une face ou une entité de maillage."))
            return
        o.arbre.blockSignals(True)
        for tag, ligne in o._lignes_pieces.items():
            visible = (action == "tout" or (tag in tags if action == "isoler" else
                                           tag not in tags and ligne.checkState(0) == Qt.Checked))
            ligne.setCheckState(0, Qt.Checked if visible else Qt.Unchecked)
            o.vue.montrer_piece(tag, visible)
        o.arbre.blockSignals(False)
        self.apres_visibilite()

    @groupe
    def apres_visibilite(self):
        """EC4, après un changement de pièces montrées."""
        o, vue = self.o, self.o.vue
        vue.montrer_survol(None)
        vue.mettre_a_jour()
        pieces = [p for p in o.pieces_choisies if vue.pieces_cao[p].visible]
        faces = [f for f in o.faces_choisies if vue.face_visible(f)]
        points = [p for p in o.points_choisis if vue.sommet_visible(p)]
        noeuds, elements = o.noeuds_choisis, o.elements_choisis
        if (noeuds or elements) and not vue.tout_visible():
            m = o.maillage
            if elements:                                  # les seuls éléments choisis : le maillage peut être gros
                choisis = np.isin(m.elements_ids, elements)
                montres = np.isin(m.elements_pieces[choisis], self.pieces_montrees())
                elements = sorted(m.elements_ids[choisis][montres].tolist())
            if noeuds:
                noeuds = sorted(m.noeuds_ids[self.noeuds_montres() & np.isin(m.noeuds_ids, noeuds)].tolist())
        actuel = (o.pieces_choisies, o.faces_choisies, o.points_choisis, o.noeuds_choisis, o.elements_choisis)
        if actuel != (pieces, faces, points, noeuds, elements):
            o.pieces_choisies, o.points_choisis = pieces, points
            o.noeuds_choisis, o.elements_choisis = noeuds, elements
            o._appliquer_choix(faces)
        self.redessiner()
        self.maj_commandes()
        o.zone.rendre()

    def pieces_montrees(self) -> list[int]:
        return [t for t, p in self.o.vue.pieces_cao.items() if p.visible]

    def noeuds_montres(self):
        """Masque des nœuds portés par au moins une pièce montrée."""
        m = self.o.maillage
        rangs = m.elements[np.isin(m.elements_pieces, self.pieces_montrees())]
        masque = np.zeros(len(m.noeuds_ids), dtype=bool)
        masque[rangs[rangs >= 0]] = True
        return masque

    def redessiner(self):
        """Symboles et rôles de la ligne affichée, sans toucher au choix."""
        o = self.o
        arbre = o.onglets_arbres.currentWidget()
        self.o.vue.effacer_symboles()
        if arbre is o.branche_modele.arbre:
            o.branche_modele.dessiner_symboles()
        elif arbre is o.atelier_calcul.arbre:
            o.atelier_calcul.dessiner_symboles()
        o.vue._actualiser_surfaces()

    def actions_visibilite(self, menu):
        """Masquer, isoler, afficher, cadrer : communes aux arbres et à la vue."""
        o = self.o
        choix = not o.choix_vide()
        menu.addAction(tr("Cadrer le choix"), o.cadrer_choix).setEnabled(choix)
        menu.addAction(tr("Masquer"), lambda: self.visibilite("masquer")).setEnabled(choix)
        menu.addAction(tr("Isoler"), lambda: self.visibilite("isoler")).setEnabled(choix)
        menu.addAction(tr("Tout afficher"), lambda: self.visibilite("tout")).setEnabled(not o.vue.tout_visible())

    def actions_sur_choix(self, menu):
        """Conditions et chargements posés sur le choix affiché."""
        pret = self.o.modele is not None and not self.o.choix_vide()
        for titre, genre in ((tr("Blocage"), dc.BCS), (tr("Vitesse initiale"), dc.INIVEL),
                             (tr("Force distribuée…"), DISTRIBUEE),
                             (tr("Ajouter un chargement"), "charges"), (tr("Ajouter un historique"), "suivis")):
            menu.addAction(titre, lambda coche=False, g=genre: self.sur_choix(g)).setEnabled(pret)

    def appuyer(self, inter, _):
        self.appui = tuple(inter.GetEventPosition())

    def relacher(self, inter, _):
        debut, self.appui = self.appui, None
        x, y = inter.GetEventPosition()
        if debut and self.o.geometrie and max(abs(x-debut[0]), abs(y-debut[1])) <= self.o.SEUIL_CLIC_PX:
            pos = QCursor.pos()
            QTimer.singleShot(0, lambda: self.menu(x, y, pos))

    def selection(self):
        """Réutiliser le choix exact, sans appliquer une ancienne sélection courante par erreur."""
        o = self.o
        selections = list(o.modele.selections)
        if o.selection_courante is not None:
            selections.insert(0, o.selection_courante)
        for s in selections:
            if (not s.a_revoir and (not s.de_maillage() or s.empreinte_maillage == o.empreinte_maillage)
                    and set(s.numeros()) == set(o.faces_choisies) and set(s.sommets()) == set(o.points_choisis)
                    and set(s.volumes()) == set(o.pieces_choisies) and set(s.noeuds) == set(o.noeuds_choisis)
                    and set(s.elements) == set(o.elements_choisis)):
                return s
        return None

    def cible(self):
        """EC3 : sélection nommée visée par une nouvelle ligne, ou None."""
        return self.o.selection_courante if self.o.choix_vide() else self.selection()

    def sur_choix(self, genre):
        """Nouvelle ligne sur le choix ; demande un nom s'il n'en a pas encore."""
        o = self.o
        cible = self.selection() or o.nommer_choix()
        if cible is None:
            return
        o.selection_courante = cible
        if genre in (dc.BCS, dc.INIVEL):
            o.branche_modele.ajouter_condition(genre)
        elif genre == DISTRIBUEE:
            o.atelier_calcul.ajouter("charges", DISTRIBUEE)
        else:
            o.atelier_calcul.ajouter(genre)

    def modifier_calcul(self, famille, i):
        a = self.o.atelier_calcul
        a.cle = (famille, i)
        self.o.onglets_arbres.setCurrentWidget(a.arbre)
        a.remplir()
        a.editer(False)

    def menu(self, x, y, pos):
        from bureau import hub_gui_definitions as gd
        o = self.o
        if o.modele is None or not o.isEnabled():
            return
        mode = o.mode_choix
        if mode in ("noeuds", "elements"):
            if o.maillage_perime():
                self.legende.setText(tr("Maillage à générer ou à actualiser."))
                return
            touche = o.vue.entite_sous(x, y, mode == "noeuds")
            if touche and touche[0] not in (o.noeuds_choisis if mode == "noeuds" else o.elements_choisis):
                o.choisir_entites(mode, [touche[0]])
        elif mode == "points":
            sommet = o.vue.sommet_sous(x, y)
            if sommet is not None and sommet not in o.points_choisis:
                o.choisir_points([sommet])
        else:
            touche = o.vue.face_sous(x, y)
            if touche and touche["face"] not in o.faces_choisies and touche["piece"] not in o.pieces_choisies:
                o.cliquer(x, y)
        menu = QMenu(o)
        b = o.branche_modele
        if not o.choix_vide():
            menu.addAction(tr("Nommer le choix…"), lambda: o.nommer_choix())
            if o.selection_courante:
                menu.addAction(tr("Remplacer « {nom} »").format(nom=o.selection_courante.nom), o.remplacer_par_choix)
            self.actions_sur_choix(menu)
            tags = self.pieces()
            noms = {s.nom for s in o.modele.selections if
                    set(s.numeros()) & set(o.faces_choisies) or set(s.sommets()) & set(o.points_choisis)
                    or set(s.volumes()) & tags or set(s.noeuds) & set(o.noeuds_choisis)
                    or set(s.elements) & set(o.elements_choisis)}
            modifier = menu.addMenu(tr("Modifier"))
            for famille, lignes in ((gd.MATERIAU, b.definitions.materiaux), (gd.CONDITION, b.definitions.conditions),
                                    (gd.PROPRIETE, b.definitions.proprietes), (gd.CONTACT, b.definitions.contacts),
                                    (gd.RIGIDE, b.definitions.rigides)):  # une articulation cite des points, pas une sélection
                for i, ligne in enumerate(lignes):
                    pieces = set(ligne.get("pieces", []))
                    for role in ligne.get("roles", {}).values():
                        pieces.update(role)
                    cites = {ligne.get("selection"), *ligne.get("selections", ()), *ligne.get("cibles", {}).values()}
                    if pieces & tags or cites & noms:
                        modifier.addAction(ligne["nom"], lambda coche=False, cle=(famille, i): b.choisir(cle))
            for famille in ("charges", "suivis"):
                for i, ligne in enumerate(getattr(o.modele.calcul, famille)):
                    if ligne["selection"] in noms:
                        titre = ligne.get("nom") or f"/TH/NODE · {ligne['selection']} · {ligne['genre']}"
                        modifier.addAction(titre, lambda coche=False, f=famille, j=i: self.modifier_calcul(f, j))
            modifier.setEnabled(bool(modifier.actions()))
            if b.courante[0] == gd.CONTACT and b.ligne(b.courante):
                # Rôles du contact affiché : le choix devient sa cible (GD12).
                roles = menu.addMenu(tr("Affecter à « {nom} »").format(nom=b.ligne(b.courante)["nom"]))
                libelles = {r.nom: r.libelle for x in b._recettes()
                            if x.nom == b.ligne(b.courante)["recette"] for r in x.roles}
                for role in b.cibles_roles:
                    roles.addAction(libelles.get(role, role), lambda coche=False, r=role: b.affecter_role_choix(r))
                roles.setEnabled(bool(roles.actions()))
            if tags:
                menu.addAction(tr("Matériau sur des pièces"), lambda: b.ajouter_materiau())
                menu.addAction(tr("Propriété solide"), lambda: b.ajouter_propriete())
                menu.addAction(tr("Contact…"), lambda: b.nouveau_contact())
            menu.addAction(tr("Vider le choix"), o.vider_choix)
            menu.addSeparator()
        self.actions_visibilite(menu)
        menu.exec(pos)
        menu.deleteLater()

    def roles(self, roles):
        self.o.vue.montrer_roles(list(roles.values()))
        noms = (tr("cyan"), tr("orange"), tr("vert"), tr("violet"))
        self.legende.setText("   ·   ".join(f"{nom} ({noms[i % len(ROLES)]})" for i, nom in enumerate(roles)))
        self.o.zone.rendre()

    def articulation(self, ligne):
        """AG3. Degrés libres dessinés au point A ; un trait relie A et B pour un ressort."""
        from mailleur import hub_articulations as ha
        vue = self.o.vue
        try:
            points = [np.asarray(p) for c in ("a", "b") if ligne[c]
                      for p in self.positions({"selection": ligne[c]}, None)[:1]]
            if not points or ligne["genre"] not in ha.GENRES:
                return
            libelle = tr(ha.LIBELLES[ligne["genre"]])  # LG8-ok : marquer()
            if ligne["genre"] == ha.RESSORT:
                if len(points) == 2 and np.linalg.norm(points[1] - points[0]):
                    sens = (points[1] - points[0]) / np.linalg.norm(points[1] - points[0])
                    vue.ajouter_symboles(points, [sens, -sens], ROLES[1])
                self.legende.setText(f"{ligne['nom']} · {libelle}")
                return
            axes = ha.axes_locaux(ligne)
            libres = ha.degres(ligne["genre"])
            for degre in libres:
                i = "xyz".index(degre[1])
                vue.ajouter_symboles(points[:1], [axes[i]], AXES[i], rotation=degre[0] == "R")
            self.legende.setText(f"{ligne['nom']} · {libelle} · " + tr("degrés libres : {libres}").format(
                libres=", ".join(libres) or tr("aucun")) + " · " + tr("X rouge, Y vert, Z bleu"))
        except ValueError as exc:
            self.legende.setText(str(exc))
        finally:
            self.o.zone.rendre()

    def positions(self, ligne, s):
        o, m = self.o, self.o.maillage
        ref = o.branche_modele.definitions.reference_nommee(ligne.get("selection", ""))
        if ref and ref["mode"] == dc.COORDONNEES:
            return np.array([[nombre(x or 0) for x in ref["xyz"]]])
        if ref:
            s = o.modele.selection(ref["selection"])
        if s:
            s.verifier_maillage(o.empreinte_maillage)
        if m is not None and not o.maillage_perime():
            cibles = s.cibles() if s else ([], [], ligne.get("pieces", []))
            rangs, vides, perdus = m.noeuds_de_selection(*cibles)
            if vides or perdus:
                return []
            if not ref and not o.vue.tout_visible():                          # EC4 ; un point de référence reste montré
                rangs = np.asarray(rangs)[self.noeuds_montres()[rangs]]
            xyz = m.noeuds[rangs]
        else:
            faces = list(o.faces_choisies)
            if s:
                faces += [f for tag in s.volumes() if tag in o.geometrie.pieces for f in o.geometrie.pieces[tag].faces]
            xyz = [o.geometrie.point_de_face(f) for f in faces if ref or o.vue.face_visible(f)]
            xyz = [p for p in xyz if p is not None]
            if s:
                xyz += [p.point for p in s.points if p.point is not None and (ref or o.vue.sommet_visible(p.sommet))]
            xyz = np.asarray(xyz)
        if ref and len(xyz):
            return [(xyz.min(axis=0) + xyz.max(axis=0)) / 2]
        return xyz

    def pression(self, s, valeur):
        o, m = self.o, self.o.maillage
        if not s or not s.faces or s.de_maillage() or s.points or s.pieces or m is None or o.maillage_perime():
            self.legende.setText(tr("La normale de pression requiert une sélection de faces maillées."))
            return
        faces = [f for f in s.numeros() if o.vue.face_visible(f)]                # EC4
        cotes, perdus = mc.faces_d_elements(m, faces, set(
            p for f in faces for p in o.geometrie.faces[f].pieces))
        if perdus or not cotes:
            return
        centres, normales = [], []
        extrait = echantillon(cotes)
        rangs = np.flatnonzero(np.isin(m.elements_ids, [numero for numero, _ in extrait]))
        index = {m.elements_ids[i]: i for i in rangs}
        for numero, cote in extrait:
            i = index[numero]
            coins = mc.FACES_ABAQUS[m.elements_types[i]][cote]
            pts = m.noeuds[m.elements[i, [coins[0], *reversed(coins[1:])]]]
            n = np.cross(pts[2]-pts[0], pts[-1]-pts[1])
            norme = np.linalg.norm(n)
            if norme:
                centres.append(pts.mean(axis=0))
                normales.append(np.sign(valeur) * n / norme)
        o.vue.ajouter_symboles(centres, normales, ROLES[1])

    def physique(self, ligne, s):
        """Symboles de la définition courante. Longueur symbolique, signe au pic absolu."""
        if not ligne.get("actif", True) or (s and s.a_revoir):
            return
        vue = self.o.vue
        genre = ligne["genre"]
        try:
            axes = rp.base(ligne.get("repere"))
            if "courbe" in ligne:
                t, pic = pic_courbe(ligne, self.o.modele.calcul.fin)
                if genre == DISTRIBUEE:
                    self.legende.setText(tr("{nom} · pic total {v} N suivant {axe} à {t} s · longueur symbolique").format(
                        nom=ligne["nom"], v=f"{pic:g}", axe=ligne["axe"], t=f"{t:g}"))
                else:
                    self.legende.setText(tr("{nom} · pic {v} à {t} s · longueur symbolique").format(
                        nom=ligne["nom"], v=f"{pic:g}", t=f"{t:g}"))
                if not pic:
                    return
                if genre == "PLOAD":
                    self.pression(s, pic)
                    return
                vecteur = axes["XYZ".index(ligne["axe"])] * np.sign(pic)
            elif genre in (dc.INIVEL, dc.INIROT):
                vecteur = np.array([nombre(x or 0) for x in ligne["vitesse"]]) @ axes
                norme = np.linalg.norm(vecteur)
                if not norme:
                    return
                vecteur /= norme
                libelle = tr("Vitesse angulaire initiale") if genre == dc.INIROT else tr("Vitesse initiale")
                self.legende.setText(ligne["nom"] + " · " + libelle)
            else:
                ddl = [axe for axe, bloque in zip(("Tx", "Ty", "Tz", "Wx", "Wy", "Wz"), ligne["ddl"]) if bloque]
                self.legende.setText(ligne["nom"] + " · " + ", ".join(ddl) + " · " + tr("X rouge, Y vert, Z bleu"))
            if genre in ROTATIONS:
                self.legende.setText(tr(GRANDEURS[genre]) + " · " + self.legende.text())  # LG8-ok
            if ligne.get("repere") is not None:
                self.legende.setText(self.legende.text() + " · " + tr("Repère cartésien fixe"))
            points = echantillon(self.positions(ligne, s))
            if genre in ROTATIONS or genre == dc.INIROT:
                vue.ajouter_symboles(points, [vecteur]*len(points), ROLES[3], rotation=True)
            elif genre == dc.BCS:
                for i, bloque in enumerate(ligne["ddl"][:3]):
                    if bloque:
                        vue.ajouter_symboles(points, [axes[i]]*len(points), AXES[i], True)
            else:
                vue.ajouter_symboles(points, [vecteur]*len(points), ROLES[1])
        except ValueError as exc:
            self.legende.setText(str(exc))
        finally:
            self.o.zone.rendre()


def echantillon(liste):
    """Limiter le nombre de symboles dans la vue, sans toucher à la cible écrite."""
    return liste[::max(1, (len(liste)+47)//48)]
