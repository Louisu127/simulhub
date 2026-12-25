# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_gui.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.18 (2026-12-25 : listing non ouvert en fin de phase, G40) ; 1.17 (2026-12-25 : page Études en trois colonnes, G39) ; 1.16 (2026-12-25 : courbes converties rangées dans resultats/csv) ; 1.15 (2026-12-24 : scan automatique des études, G38) ; 1.14 (2026-12-21 : pipeline natif .shm -> .rad) ; 1.13 (2026-12-19 : la CAO de l'étude proposée sur la page Modèle, .ini 4.18) ; 1.12 (2026-12-17 : passerelle Vue 3D → Courbes, G36) ;
          1.11 (2026-12-17 : refonte RF1 — rail rangé, barre d'étude, onglets rangés par étude, G35) ;
          1.10 (2026-12-17 : page Modèle séparée de la Vue 3D, G34) ;
          1.9 (2026-12-17 : onglet Mises à jour, G32, G33) ; 1.8 (2026-12-17 : onglet Outils externes, G31) ; 1.7 (2026-12-17 : Réglages écrit dans le fichier local, G30 ; version au titre) ; 1.6 (2026-12-17 : démarrage par principal() testé) ; 1.5 (2026-12-16 : r2 du .ini écrit avec « / », suite lancée sous Linux) ;
          1.4 (2026-12-16 : langue de l'interface, G29) ; 1.3 (2026-12-16 : page Vue 3D, G28 ; G16 à cinq pages) ; 1.2
================================================================================

POURQUOI CE FICHIER
-------------------
Jusqu'à la version 5.5 de hub_gui.py (3466 lignes), la fenêtre principale
n'avait AUCUN test : les 520 tests du projet couvraient les cœurs, l'assistant
de courbes et le moniteur. Or la refonte graphique (livraisons 6.10 puis 7.0)
réécrit précisément cette fenêtre.

Ces tests ont donc été écrits AVANT de toucher à l'interface, sur la version
5.5, pour décrire ce qu'elle fait (tests « de caractérisation »). Ils doivent
continuer de passer après chaque étape de la refonte, sauf là où un
comportement change volontairement — et alors le test est modifié dans la même
livraison, avec la raison écrite à côté.

CE QUE CES TESTS PROTEGENT EN PRIORITE
--------------------------------------
1. La fenêtre s'ouvre sur un vrai hub_config.ini (celui qui est livré) et un
   vrai dossier d'études : c'est le chemin d'usage réel.
2. G4 : la sélection survit à un rescan.
3. Les écritures d'état passent par hub_etat et arrivent sur le disque ; G22 :
   annuler la boîte « À refaire » n'écrit rien.
4. G16 : le masquage d'un panneau est mémorisé dans les préférences.
5. G19 : le mode réduit MASQUE la fenêtre, il ne la ferme pas.
6. (6.10) Thème : icônes et descriptions au survol, encadrés stylés par
   rôle, choix du thème appliqué tout de suite depuis les réglages.
7. (VERSION 1.1, SimulHub 7.0) Nouvelle disposition : rail et pages (G16
   réécrit), liste des études avec avancement et prochaine étape (E10, E11),
   carte du pipeline et détail de la phase choisie (V1 à V6), branche
   principale choisie dans les préférences (I18).

8. (VERSION 1.2, SimulHub 7.1) Page Courbes : un sous-onglet par tracé, un
   modèle jamais ouvert deux fois, raccourcis limités à l'onglet affiché,
   outil interne ouvert dans la page (G24 réécrit, W5, I19).

CE QUI A CHANGÉ VOLONTAIREMENT EN 1.1
-------------------------------------
Les tests de la 1.0 qui visaient les « lignes de phase », la barre d'outils et
le masquage des panneaux par le menu Fenêtre ont été réécrits : ces éléments
n'existent plus. Ce qu'ils protégeaient est toujours vérifié — une phase par
phase du .ini (sur la carte), rangement des fichiers (dans le détail), statut
écrit sur le disque, G22 (annuler n'écrit rien), mode réduit (G19).

Conditions d'exécution : plateforme Qt « offscreen », une seule QApplication
pour la session, et AUCUNE boîte modale réelle (fixture `sans_dialogue`) —
une QMessageBox ouverte sans écran bloque pytest indéfiniment.
================================================================================
"""

from __future__ import annotations

import os
import sys
import time
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from PySide6.QtCore import QCoreApplication, QEvent  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QWidget  # noqa: E402

from bureau import hub_gui  # noqa: E402
from bureau import hub_theme  # noqa: E402
from coeur.hub_core import charger_configuration  # noqa: E402
from coeur.hub_etat import STATUT_A_REFAIRE, STATUT_FAIT, lire_etat  # noqa: E402
from coeur.hub_reglages import lire_preferences  # noqa: E402

__version__ = "1.17"

ICI = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def application():
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def sans_dialogue(monkeypatch):
    """Remplace les boîtes modales par un enregistreur. Réponse par défaut :
    « Non » aux questions, ce qui est le choix prudent partout dans hub_gui."""
    vues = []

    def enregistrer(nom, reponse):
        def boite(*args, **kwargs):
            vues.append((nom, args[1] if len(args) > 1 else ""))
            return reponse
        return boite

    monkeypatch.setattr(QMessageBox, "warning", enregistrer("warning", QMessageBox.Ok))
    monkeypatch.setattr(QMessageBox, "information", enregistrer("information", QMessageBox.Ok))
    monkeypatch.setattr(QMessageBox, "critical", enregistrer("critical", QMessageBox.Ok))
    monkeypatch.setattr(QMessageBox, "question", enregistrer("question", QMessageBox.No))
    return vues


@pytest.fixture
def installation(tmp_path):
    """Une copie de SimulHub réduite au .ini livré, et un dossier d'études.

    Le .ini est celui du projet, seule sa racine est redirigée vers le dossier
    temporaire : on teste ainsi le pipeline réellement livré.
    """
    simulhub = tmp_path / "SimulHub"
    simulhub.mkdir()
    etudes = tmp_path / "etudes"
    texte = (ICI / "hub_config.ini").read_text(encoding="utf-8")
    ligne = "r1 = {disque}\\Documents\\Simulations"
    assert ligne in texte, "la racine du .ini livré a changé : adapter ce test"
    texte = texte.replace(ligne, f"r1 = {etudes.as_posix()}")
    # r2 (étude exemple, .ini 4.7) : même dossier, écrit avec « / » pour que
    # le .ini de bureau se charge aussi sous Linux (I20 refuse l'antislash).
    ligne = "r2 = {simulhub}\\exemples"
    assert ligne in texte, "la racine r2 du .ini livré a changé : adapter ce test"
    texte = texte.replace(ligne, "r2 = {simulhub}/exemples")
    (simulhub / "hub_config.ini").write_text(texte, encoding="utf-8")

    etude = etudes / "SIR-X" / "SIR-XT01"
    for chemin in ("geometrie/nez.step", "modele/SIR-XT01.pmx",
                   "calcul/SIR-XT01_0000.rad", "calcul/SIR-XT01_0001.rad",
                   "calcul/SIR-XT01A001", "calcul/SIR-XT01A002",
                   "calcul/SIR-XT01T01"):
        fichier = etude / chemin
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_bytes(b"essai")
    (etudes / "SIR-X" / "SIR-XT02_mousse").mkdir(parents=True)
    (etudes / "P205" / "impact_v1").mkdir(parents=True)
    return simulhub / "hub_config.ini", etude


@pytest.fixture
def fenetre(application, installation):
    ini, _ = installation
    config = charger_configuration(ini)
    hub_theme.appliquer(application, "clair")
    f = hub_gui.FenetreSimulHub(config)
    yield f
    # Ni close() ni closeEvent : il appelle QApplication.quit(), qui arrêterait
    # la boucle d'événements partagée par toute la session de tests.
    if f.moniteur is not None:
        f.moniteur.close()
    f.hide()
    f.deleteLater()
    # Destruction effective (sans boucle d'événements, deleteLater n'agit
    # pas) : voir la même remarque dans test_hub_gui_courbes.
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def _noms_de(liste, visibles=False):
    """Textes d'une colonne (Projets ou Études), dans l'ordre affiché."""
    return [liste.item(i).text() for i in range(liste.count())
            if not (visibles and liste.item(i).isHidden())]


def _choisir_projet(fenetre, nom):
    liste = fenetre.listes.liste_projets
    liste.setCurrentRow(_noms_de(liste).index(nom))


def _ligne_etude(fenetre, nom):
    """Ligne d'une étude du projet affiché."""
    liste = fenetre.listes.liste_etudes
    return liste.item(_noms_de(liste).index(nom))


def _ouvrir_etude(fenetre, nom="SIR-XT01"):
    projet = next(p for p in fenetre.projets if nom in [e.nom for e in p.etudes])
    _choisir_projet(fenetre, projet.nom)
    fenetre.listes.liste_etudes.setCurrentItem(_ligne_etude(fenetre, nom))
    assert fenetre.etude_courante is not None and fenetre.etude_courante.nom == nom


# =============================================================================
# Ouverture, liste, sélection
# =============================================================================

def test_colonnes_des_projets_et_etudes(fenetre):
    """G39 : les études n'apparaissent qu'une fois leur projet choisi."""
    listes = fenetre.listes
    assert set(_noms_de(listes.liste_projets)) == {"SIR-X", "P205"}
    assert _noms_de(listes.liste_etudes) == [] and not listes.vide_etudes.isHidden()
    _choisir_projet(fenetre, "SIR-X")
    assert set(_noms_de(listes.liste_etudes)) == {"SIR-XT01", "SIR-XT02_mousse"}
    assert listes.titre_etudes.text() == "SIR-X" and listes.vide_etudes.isHidden()
    assert fenetre.etude_courante is None


def test_selection_conservee_apres_rescan(fenetre):
    """G4."""
    _ouvrir_etude(fenetre)
    fenetre.rafraichir()
    assert fenetre.etude_courante is not None
    assert fenetre.etude_courante.nom == "SIR-XT01"


def test_filtre_des_projets_cherche_aussi_les_etudes(fenetre):
    """LE4 : un nom d'étude retrouve son projet ; la sélection ne bouge pas."""
    listes = fenetre.listes
    _ouvrir_etude(fenetre)
    listes.filtre_projets.setText("mousse")
    assert _noms_de(listes.liste_projets, visibles=True) == ["SIR-X"]
    assert _noms_de(listes.liste_etudes, visibles=True) == ["SIR-XT02_mousse"]
    assert listes.compteur.text() == "1 sur 2"
    assert fenetre.etude_courante.nom == "SIR-XT01"
    listes.filtre_projets.setText("sir-x")          # nom du projet : toutes ses études
    assert len(_noms_de(listes.liste_etudes, visibles=True)) == 2
    listes.filtre_projets.setText("introuvable")
    assert _noms_de(listes.liste_projets, visibles=True) == []
    assert not listes.vide_projets.isHidden()
    listes.filtre_projets.setText("")
    assert len(_noms_de(listes.liste_projets, visibles=True)) == 2


def test_filtre_des_etudes_oublie_en_changeant_de_projet(fenetre):
    listes = fenetre.listes
    _choisir_projet(fenetre, "SIR-X")
    listes.filtre_etudes.setText("mousse")
    assert _noms_de(listes.liste_etudes, visibles=True) == ["SIR-XT02_mousse"]
    _choisir_projet(fenetre, "P205")
    assert listes.filtre_etudes.text() == ""
    assert _noms_de(listes.liste_etudes, visibles=True) == ["impact_v1"]


def test_clic_sur_le_projet_quitte_l_etude(fenetre):
    """Le projet reste surligné quand on ouvre une étude : cliquer dessus doit
    quand même y revenir, bien que la ligne courante ne change pas."""
    _ouvrir_etude(fenetre)
    listes = fenetre.listes
    listes.liste_projets.itemClicked.emit(listes.liste_projets.currentItem())
    assert fenetre.etude_courante is None
    assert fenetre.chemin_selectionne.name == "SIR-X"


def test_etude_disparue_ramene_au_projet(fenetre, installation):
    _ouvrir_etude(fenetre, "SIR-XT02_mousse")
    (installation[1].parent / "SIR-XT02_mousse").rmdir()
    fenetre.rafraichir()
    assert fenetre.etude_courante is None
    assert fenetre.listes.titre_etudes.text() == "SIR-X"


def test_tri_des_etudes_retenu(fenetre, installation):
    """Ordre par nom, puis par état (à refaire d'abord), écrit sur le disque."""
    from coeur.hub_etat import ecrire_etat
    ini, etude = installation
    etat = lire_etat(etude.parent / "SIR-XT02_mousse", fenetre.config)
    etat.definir("starter", STATUT_A_REFAIRE)
    ecrire_etat(etat)
    _ouvrir_etude(fenetre)
    listes = fenetre.listes
    listes.choix_tri.setCurrentIndex(listes.choix_tri.findData("nom"))
    assert _noms_de(listes.liste_etudes) == ["SIR-XT01", "SIR-XT02_mousse"]
    listes.choix_tri.setCurrentIndex(listes.choix_tri.findData("etat"))
    assert _noms_de(listes.liste_etudes) == ["SIR-XT02_mousse", "SIR-XT01"]
    assert fenetre.etude_courante.nom == "SIR-XT01"            # sélection gardée
    assert lire_preferences(ini).get("tri_etudes") == "etat"


def test_liste_peinte(fenetre, installation):
    """Le dessin des lignes s'exécute sans erreur, étude vide comprise."""
    _ouvrir_etude(fenetre)
    fenetre.resize(1360, 860)
    assert not fenetre.listes.panneau_projets.grab().isNull()
    assert not fenetre.listes.panneau_etudes.grab().isNull()


def test_anciennete():
    from datetime import datetime
    from bureau.hub_gui_liste_etudes import format_anciennete
    t = lambda *a: datetime(*a).timestamp()  # noqa: E731
    ici = t(2026, 12, 25, 9, 0)
    assert format_anciennete(0, ici) == ""                       # aucun fichier
    assert format_anciennete(t(2026, 12, 25, 1, 0), ici) == "auj."
    assert format_anciennete(t(2026, 12, 26, 1, 0), ici) == "auj."   # horloge en avance
    assert format_anciennete(t(2026, 12, 24, 23, 0), ici) == "hier"
    assert format_anciennete(t(2026, 12, 20), ici) == "5 j"
    assert format_anciennete(t(2026, 11, 25), ici) == "4 sem."
    assert format_anciennete(t(2026, 7, 25), ici) == "5 mois"
    assert format_anciennete(t(2024, 1, 1), ici) == "2 ans"


def test_liste_montre_avancement_et_prochaine(fenetre, installation):
    """E10, E11 : la ligne d'une étude porte le décompte et la suggestion."""
    from bureau.hub_gui_liste_etudes import ROLE_LIGNE2, ROLE_RESUME
    _, etude = installation
    etat = lire_etat(etude, fenetre.config)
    for phase in ("depart", "modele_simulhub", "rad"):
        etat.definir(phase, STATUT_FAIT)
    from coeur.hub_etat import ecrire_etat
    ecrire_etat(etat)
    fenetre.rafraichir()
    _choisir_projet(fenetre, "SIR-X")
    element = _ligne_etude(fenetre, "SIR-XT01")
    assert element.data(ROLE_RESUME).faites == 3
    assert element.data(ROLE_RESUME).total == 8         # OpenRADIOSS seul (E10)
    assert element.data(ROLE_LIGNE2).startswith("Prochaine : ")


# =============================================================================
# Carte et détail de la phase
# =============================================================================

def test_un_bloc_par_phase_du_ini(fenetre):
    _ouvrir_etude(fenetre)
    attendues = {phase.identifiant for phase in fenetre.config.phases}
    assert set(fenetre.vue.carte.disposition().blocs) == attendues


def test_openradioss_sur_la_ligne_principale(fenetre):
    """I18 : le .ini livré marque OpenRADIOSS « principale »."""
    _ouvrir_etude(fenetre)
    description = fenetre.vue.carte.description()
    assert description.principale.identifiant == "radioss"
    assert [r.identifiant for r in description.autres] == ["calculix"]


def test_branche_principale_choisie_dans_les_preferences(fenetre):
    fenetre.preferences.definir("branche_principale", "calculix")
    _ouvrir_etude(fenetre)
    assert fenetre.vue.carte.description().principale.identifiant == "calculix"


def _choisir(fenetre, identifiant):
    fenetre.vue.carte.choisir(identifiant)
    assert fenetre.vue.detail is not None
    assert fenetre.vue.detail.identifiant_phase == identifiant
    return fenetre.vue.detail


def test_fichiers_ranges_dans_les_phases(fenetre):
    """Le moteur lit son .rad ; les animations sont les ENTREES de leur
    conversion (G7, V4). Elles ne figurent pas dans les sorties du moteur : le
    .ini livré les y masque (`masquer_en_sortie = oui`)."""
    _ouvrir_etude(fenetre)
    moteur = _choisir(fenetre, "moteur")
    assert [f.nom for f in moteur.zone_entrees.fichiers] == ["SIR-XT01_0001.rad"]
    assert not any(f.nom.startswith("SIR-XT01A") for f in moteur.zone_sorties.fichiers)
    conversion = _choisir(fenetre, "conversion_animations")
    assert len(conversion.zone_entrees.fichiers) == 2


def test_deux_zones_meme_vides(fenetre):
    """G7 : « ce qu'elle produit » existe même quand la phase n'a rien produit."""
    _ouvrir_etude(fenetre)
    detail = _choisir(fenetre, "conversion_animations")
    assert detail.zone_sorties.fichiers == []
    assert not detail.zone_sorties.bouton.isEnabled()


def test_phase_retenue_par_etude(fenetre):
    """V6 : revenir sur une étude retrouve la phase qu'on regardait."""
    _ouvrir_etude(fenetre)
    _choisir(fenetre, "starter")
    _ouvrir_etude(fenetre, "SIR-XT02_mousse")
    _ouvrir_etude(fenetre)
    assert fenetre.vue.carte.choisie() == "starter"


def test_prochaine_etape_choisie_par_defaut(fenetre, installation):
    """E11 : à l'ouverture, la phase suggérée est celle du détail, annoncée
    comme « prochaine étape »."""
    from PySide6.QtWidgets import QLabel
    _, etude = installation
    # Le .shm enregistré est l’entrée de la génération native.
    (etude / "modele" / "SIR-XT01.shm").write_bytes(b"essai")
    etat = lire_etat(etude, fenetre.config)
    for phase in ("depart", "modele_simulhub"):
        etat.definir(phase, STATUT_FAIT)
    from coeur.hub_etat import ecrire_etat
    ecrire_etat(etat)
    fenetre.rafraichir()
    _ouvrir_etude(fenetre)
    assert fenetre.vue.carte.choisie() == "rad"   # OpenRADIOSS principale (E11)
    textes = [w.text() for w in fenetre.vue.detail.findChildren(QLabel)]
    assert "PROCHAINE ÉTAPE" in textes


# =============================================================================
# Écritures d'état
# =============================================================================

def test_statut_enregistre_sur_le_disque(fenetre, installation, application):
    _, etude = installation
    _ouvrir_etude(fenetre)
    detail = _choisir(fenetre, "starter")
    detail.puce.actions_statut[STATUT_FAIT].trigger()
    assert lire_etat(etude, fenetre.config).statut("starter") == STATUT_FAIT
    application.processEvents()   # réaffichage différé (enregistrer_statut)
    assert fenetre.vue.carte.description().noeuds()[
        [n.identifiant for n in fenetre.vue.carte.description().noeuds()].index("starter")
    ].statut == STATUT_FAIT


def test_a_refaire_annule_n_ecrit_rien(fenetre, installation, monkeypatch):
    """G22 : « Annuler » dans la boîte de commentaire annule aussi le statut."""
    _, etude = installation
    monkeypatch.setattr(hub_gui.DialogueNotes, "exec", lambda self: QDialog.Rejected)
    _ouvrir_etude(fenetre)
    detail = _choisir(fenetre, "moteur")
    avant = lire_etat(etude, fenetre.config).statut("moteur")
    detail.puce.actions_statut[STATUT_A_REFAIRE].trigger()
    assert lire_etat(etude, fenetre.config).statut("moteur") == avant
    assert detail.puce.statut() == avant


def test_choix_d_outil_memorise(fenetre):
    """Le menu « changer d'outil » écrit la même préférence que les réglages."""
    phase = next(p for p in fenetre.config.phases
                 if len(fenetre.config.outils_de_phase(p)) > 1)
    autre = fenetre.config.outils_de_phase(phase)[1].identifiant
    _ouvrir_etude(fenetre)
    fenetre.choisir_outil(phase.identifiant, autre)
    choix = lire_preferences(fenetre.config.chemin_ini).get("outil_par_phase")
    assert choix[phase.identifiant] == autre


# =============================================================================
# Rail, pages, mode réduit
# =============================================================================

def test_pages_du_rail(fenetre):
    """G16 (réécrit en 6.0) : chaque page a son bouton coché ; Vue 3D en 6.3."""
    for page in (fenetre.PAGE_CALCULS, fenetre.PAGE_COURBES, fenetre.PAGE_JOURNAL,
                 fenetre.PAGE_VUE3D, fenetre.PAGE_MODELE, fenetre.PAGE_ETUDES):
        fenetre.montrer_page(page)
        assert fenetre.pages.currentIndex() == page
        assert fenetre.boutons_pages[page].isChecked()


def test_raccourcis_de_la_fenetre(fenetre):
    raccourcis = {a.shortcut().toString() for a in fenetre.actions()}
    assert {"F5", "Ctrl+M", "Ctrl+K", "Ctrl+1", "Ctrl+2", "Ctrl+3", "Ctrl+4",
            "Ctrl+5", "Ctrl+6"} <= raccourcis


def test_page_vue3d_vide_sans_vtk_au_demarrage(fenetre):
    """G28 : la page existe dès le démarrage, vide, et la vue 3D n'a rien chargé."""
    assert fenetre.pages.widget(fenetre.PAGE_VUE3D) is fenetre.page_vue3d
    assert fenetre.page_vue3d.nombre() == 0
    assert fenetre.boutons_pages[fenetre.PAGE_VUE3D].text() == "Vue 3D"


def test_page_modele_separee_vide_au_demarrage(fenetre):
    """G34 : page Modèle à part, vide, placée sous Études dans le rail."""
    assert fenetre.pages.widget(fenetre.PAGE_MODELE) is fenetre.page_modele
    assert fenetre.page_modele.nombre() == 0
    assert fenetre.boutons_pages[fenetre.PAGE_MODELE].text() == "Modèle"
    rail = fenetre.boutons_pages[fenetre.PAGE_ETUDES].parentWidget().layout()
    ordre = [rail.indexOf(fenetre.boutons_pages[p]) for p in
             (fenetre.PAGE_ETUDES, fenetre.PAGE_MODELE, fenetre.PAGE_CALCULS)]
    assert ordre == sorted(ordre)


def test_outil_vue3d_aiguille_modele_et_resultat(fenetre, monkeypatch):
    """G34 : un .rad ou un .inp va dans la page Modèle, un .vtkhdf dans la Vue 3D."""
    ouverts = []
    monkeypatch.setattr(fenetre.page_modele, "ouvrir", lambda c: ouverts.append(("modele", c.name)) or 1)
    monkeypatch.setattr(fenetre.page_vue3d, "ouvrir", lambda c: ouverts.append(("vue3d", c.name)) or 1)
    fenetre.ouvrir_vue3d(Path("x_0000.rad"))
    assert fenetre.pages.currentIndex() == fenetre.PAGE_MODELE
    fenetre.ouvrir_vue3d(Path("x.INP"))
    fenetre.ouvrir_vue3d(Path("x.vtkhdf"))
    assert fenetre.pages.currentIndex() == fenetre.PAGE_VUE3D
    assert ouverts == [("modele", "x_0000.rad"), ("modele", "x.INP"), ("vue3d", "x.vtkhdf")]


# =============================================================================
# Refonte RF1 : rail rangé, barre d'étude, onglets par étude (G16 6.9, G35)
# =============================================================================

def test_rail_range_par_usage_journal_en_bas(fenetre):
    """G16 (6.9) : Études, PRÉ Modèle, CALCUL Calculs, POST Vue 3D et Courbes ;
    Journal sous l'espace libre, avec Réduire et Réglages."""
    rail = fenetre.rail.layout()
    position = {p: rail.indexOf(fenetre.boutons_pages[p]) for p in fenetre.boutons_pages}
    groupes = [rail.indexOf(e) for e in fenetre.groupes_rail]
    assert [e.text() for e in fenetre.groupes_rail] == ["PRÉ", "CALCUL", "POST"]
    assert (position[fenetre.PAGE_ETUDES] < groupes[0] < position[fenetre.PAGE_MODELE]
            < groupes[1] < position[fenetre.PAGE_CALCULS] < groupes[2]
            < position[fenetre.PAGE_VUE3D] < position[fenetre.PAGE_COURBES]
            < position[fenetre.PAGE_JOURNAL])
    # Entre Courbes et Journal : l'espace libre du rail.
    espace = [i for i in range(rail.count()) if rail.itemAt(i).spacerItem() is not None
              and rail.itemAt(i).spacerItem().expandingDirections()]
    assert espace and position[fenetre.PAGE_COURBES] < espace[-1] < position[fenetre.PAGE_JOURNAL]
    # Le raccourci du Journal ne change pas.
    fenetre.montrer_page(fenetre.PAGE_JOURNAL)
    assert fenetre.boutons_pages[fenetre.PAGE_JOURNAL].isChecked()


def test_barre_etude_masquee_sur_etudes_et_journal(fenetre):
    """G35 a : la barre est sur les pages de travail seulement."""
    _ouvrir_etude(fenetre)
    for page in (fenetre.PAGE_ETUDES, fenetre.PAGE_JOURNAL):
        fenetre.montrer_page(page)
        assert fenetre.barre_etude.isHidden()
    for page in (fenetre.PAGE_MODELE, fenetre.PAGE_CALCULS, fenetre.PAGE_COURBES,
                 fenetre.PAGE_VUE3D):
        fenetre.montrer_page(page)
        assert not fenetre.barre_etude.isHidden()


def test_barre_etude_propose_les_fichiers_de_la_page(fenetre):
    """G35 a, I24 : le starter et la CAO (.ini 4.18) sur la page Modèle, rien
    sur la Vue 3D (pas de .vtkhdf), et le menu propose les études du projet."""
    _ouvrir_etude(fenetre)
    fenetre.montrer_page(fenetre.PAGE_MODELE)
    barre = fenetre.barre_etude
    assert barre.bouton_etude.text() == "SIR-X › SIR-XT01"
    assert barre.textes_fichiers() == ["SIR-XT01_0000.rad", "nez.step"]
    assert barre.suivi.text()
    assert [a.text() for a in barre.menu_etudes.actions()] == ["SIR-XT01", "SIR-XT02_mousse"]
    fenetre.montrer_page(fenetre.PAGE_VUE3D)
    assert barre.textes_fichiers() == []


def test_barre_etude_sans_etude(fenetre):
    """Cas limite : un projet sélectionné, aucune étude."""
    _choisir_projet(fenetre, "P205")
    fenetre.montrer_page(fenetre.PAGE_MODELE)
    assert fenetre.barre_etude.bouton_etude.text() == "Aucune étude sélectionnée"
    assert fenetre.barre_etude.textes_fichiers() == []
    assert [a.text() for a in fenetre.barre_etude.menu_etudes.actions()] == ["impact_v1"]


def test_barre_etude_change_d_etude_et_ouvre_un_fichier(fenetre, monkeypatch):
    """G35 a : le menu sélectionne l'étude ; un bouton ouvre dans la page."""
    ouverts = []
    monkeypatch.setattr(fenetre.page_modele, "ouvrir", lambda c: ouverts.append(c.name))
    _ouvrir_etude(fenetre)
    fenetre.montrer_page(fenetre.PAGE_MODELE)
    fenetre.barre_etude.boutons_fichiers[0].click()
    assert ouverts == ["SIR-XT01_0000.rad"]
    fenetre.barre_etude.menu_etudes.actions()[1].trigger()
    assert fenetre.etude_courante.nom == "SIR-XT02_mousse"
    assert fenetre.pages.currentIndex() == fenetre.PAGE_MODELE


class _OngletFactice(QWidget):
    """Onglet sans VTK : seulement ce que PageVue3D lui demande."""

    def __init__(self, chemin):
        super().__init__()
        self.chemin = Path(chemin)

    def titre_court(self):
        return self.chemin.name

    def fermer(self):
        pass


def test_onglets_fermes_et_rouverts_par_etude(fenetre, installation, monkeypatch, tmp_path):
    """G35 b : changer d'étude ferme ses onglets, revenir les rouvre ; un
    fichier hors étude reste ouvert ; F5 ne ferme rien."""
    _, etude = installation
    a = etude / "calcul" / "SIR-XT01.vtkhdf"
    a.write_bytes(b"essai")
    b = etude.parent / "SIR-XT02_mousse" / "mousse.vtkhdf"
    b.write_bytes(b"essai")
    hors = tmp_path / "ailleurs.vtkhdf"
    hors.write_bytes(b"essai")
    fenetre.rafraichir()
    page = fenetre.page_vue3d
    monkeypatch.setattr(page, "_creer_onglet", _OngletFactice)

    _ouvrir_etude(fenetre)
    page.ouvrir(a)
    page.ouvrir(hors)
    page.onglets.setCurrentIndex(0)
    fenetre.rafraichir()
    assert [c.name for c in page.chemins_ouverts()] == ["SIR-XT01.vtkhdf", "ailleurs.vtkhdf"]

    _ouvrir_etude(fenetre, "SIR-XT02_mousse")
    assert [c.name for c in page.chemins_ouverts()] == ["ailleurs.vtkhdf"]
    page.ouvrir(b)

    _ouvrir_etude(fenetre)
    assert [c.name for c in page.chemins_ouverts()] == ["ailleurs.vtkhdf", "SIR-XT01.vtkhdf"]
    assert page.chemin_courant().name == "SIR-XT01.vtkhdf"

    _ouvrir_etude(fenetre, "SIR-XT02_mousse")
    assert sorted(c.name for c in page.chemins_ouverts()) == ["ailleurs.vtkhdf", "mousse.vtkhdf"]


def test_onglet_d_un_fichier_efface_oublie(fenetre, installation, monkeypatch, sans_dialogue):
    """CX5 et U22 : au retour, un fichier effacé n'est pas rouvert, sans message."""
    _, etude = installation
    a = etude / "calcul" / "SIR-XT01.vtkhdf"
    a.write_bytes(b"essai")
    fenetre.rafraichir()
    monkeypatch.setattr(fenetre.page_vue3d, "_creer_onglet", _OngletFactice)
    _ouvrir_etude(fenetre)
    fenetre.page_vue3d.ouvrir(a)
    _ouvrir_etude(fenetre, "SIR-XT02_mousse")
    a.unlink()
    _ouvrir_etude(fenetre)
    assert fenetre.page_vue3d.nombre() == 0
    assert sans_dialogue == []


def test_mode_reduit_masque_sans_fermer(fenetre):
    """G19."""
    fenetre.show()
    fenetre.reduire()
    assert fenetre.moniteur is not None and fenetre.moniteur.isVisible()
    assert not fenetre.isVisible()
    fenetre.restaurer()
    assert fenetre.moniteur is None and fenetre.isVisible()


# =============================================================================
# Thème, icônes, descriptions (G25, G26)
# =============================================================================

def test_rail_icones_et_descriptions(fenetre):
    from PySide6.QtWidgets import QToolButton
    boutons = [b for b in fenetre.rail.findChildren(QToolButton)
               if b.property("role") == "rail_bouton"]
    assert {b.text().split(" ·")[0] for b in boutons} == {
        "Études", "Modèle", "Calculs", "Courbes", "Journal", "Vue 3D", "Réduire", "Réglages"}
    for bouton in boutons:
        assert bouton.property(hub_theme.PROPRIETE_ICONE)
        assert bouton.toolTip() and bouton.toolTip() != bouton.text()


def test_boutons_a_icone_decrits(fenetre):
    """G26 : tout bouton à icône de la vue d'étude a une description, et son
    texte éventuel n'est qu'un compteur."""
    from PySide6.QtWidgets import QToolButton
    _ouvrir_etude(fenetre)
    boutons = [b for b in fenetre.vue.findChildren(QToolButton)
               if b.property("role") == "icone"]
    assert len(boutons) >= 7
    for bouton in boutons:
        assert bouton.toolTip(), bouton.accessibleName()
        assert bouton.text() == "" or bouton.text().isdigit()


def test_listing_non_ouvert_sans_boite_apres_succes(fenetre, installation, sans_dialogue):
    """G40 : Starter réussi, Notepad++ absent. Le calcul n'a pas échoué, donc
    pas de boîte d'erreur ; l'ouverture à la main, elle, garde la sienne (G3)."""
    _, etude = installation
    listing = etude / "calcul" / "SIR-XT01_0000.out"
    listing.write_bytes(b"essai")
    fenetre.rafraichir()
    _ouvrir_etude(fenetre)
    phase = next(p for p in fenetre.config.phases if p.identifiant == "starter")
    travail = hub_gui.TravailEnCours(etude, etude.name, phase.libelle, phase)

    fenetre._lot_termine(travail)

    assert ("warning", "Ouverture impossible") not in sans_dialogue
    texte = travail.panneau.zone.toPlainText()
    assert "Phase réussie" in texte and "SIR-XT01_0000.out" in texte

    sorties = fenetre._etude_par_chemin(etude).contenu_par_phase(fenetre.config)["starter"].sorties
    fenetre.ouvrir(next(f for f in sorties if f.nom == listing.name), None)
    assert any(titre == "Ouverture impossible" for _, titre in sans_dialogue)


def test_bouton_lancer_garde_son_libelle(fenetre):
    """G26 : le lancement est écrit en toutes lettres, avec sa portée."""
    _ouvrir_etude(fenetre)
    detail = _choisir(fenetre, "starter")
    assert detail.bouton_lancer is not None
    assert detail.bouton_lancer.text().startswith("Lancer")
    assert detail.bouton_lancer.property("role") == "primaire"
    assert "SIR-XT01_0000.rad" in detail.bouton_lancer.toolTip()


def test_puce_suit_le_statut(fenetre):
    _ouvrir_etude(fenetre)
    detail = _choisir(fenetre, "starter")
    detail.puce.actions_statut[STATUT_FAIT].trigger()
    assert detail.puce.property("role") == "puce"
    assert detail.puce.property("statut") == STATUT_FAIT
    assert detail.puce.text().startswith("Fait")


def test_encadres_par_niveau(fenetre):
    """Les signalements sont des encadrés à niveau, sans couleur en dur."""
    from PySide6.QtWidgets import QLabel
    _ouvrir_etude(fenetre, "SIR-XT02_mousse")
    encadres = [w for w in fenetre.vue.findChildren(QLabel)
                if w.property("role") == "encadre" and w.isVisibleTo(fenetre.vue)]
    assert encadres
    assert all(e.property("niveau") in ("info", "alerte", "erreur") for e in encadres)
    assert any(e.property("niveau") == "alerte" and "départ" in e.text() for e in encadres)


def test_theme_choisi_dans_les_reglages(fenetre, application):
    """Le thème est enregistré puis appliqué tout de suite (H5)."""
    from PySide6.QtWidgets import QToolButton
    from bureau.hub_gui_reglages import FenetreReglages
    boite = FenetreReglages(fenetre)
    boite.choix_theme.setCurrentIndex(boite.choix_theme.findData("sombre"))
    bouton = next(b for b in fenetre.findChildren(QToolButton)
                  if b.property("role") == "icone")
    avant = bouton.icon().pixmap(18, 18).toImage()
    try:
        boite.enregistrer()
        assert lire_preferences(fenetre.config.chemin_ini).get("theme") == "sombre"
        assert hub_theme.courant() is hub_theme.SOMBRE
        assert bouton.icon().pixmap(18, 18).toImage() != avant
    finally:
        hub_theme.appliquer(application, "clair")


def test_langue_choisie_dans_les_reglages(fenetre, sans_dialogue):
    """G29 : la langue est une préférence, appliquée au REDÉMARRAGE ; la
    boîte le dit, et l'interface en service ne change pas."""
    from bureau.hub_gui_reglages import FenetreReglages
    from coeur import hub_langue
    boite = FenetreReglages(fenetre)
    codes = [boite.choix_langue.itemData(i) for i in range(boite.choix_langue.count())]
    assert codes[0] == "fr" and "en" in codes
    assert boite.choix_langue.itemText(codes.index("en")) == "English"
    boite.choix_langue.setCurrentIndex(codes.index("en"))
    boite.enregistrer()
    assert lire_preferences(fenetre.config.chemin_ini).get("langue") == "en"
    assert ("information", "Langue de l'interface") in sans_dialogue
    assert hub_langue.langue_courante() == "fr"


def test_fenetre_en_anglais(application, installation):
    """Catalogue anglais installé avant la construction (comme principal) :
    rail, boutons et liste parlent anglais ; les noms d'études, non (LG4)."""
    from bureau.hub_gui_reglages import DOMAINE_LANGUES, DOSSIER_LANGUES
    from coeur import hub_langue
    ini, _ = installation
    hub_langue.installer(hub_langue.charger(DOSSIER_LANGUES, DOMAINE_LANGUES, "en"))
    try:
        f = hub_gui.FenetreSimulHub(charger_configuration(ini))
        textes = {b.text().split(" · ")[0] for b in f.boutons_pages.values()}
        assert {"Studies", "Runs", "Curves", "Log", "3D view"} <= textes
        assert f.bouton_etude.text() == "Study"
        _choisir_projet(f, "SIR-X")
        assert _ligne_etude(f, "SIR-XT01") is not None
        assert f.listes.compteur.text() == "2 studies"
        f.hide()
        f.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    finally:
        hub_langue.installer(hub_langue.Catalogue())


def test_reglages_ecrits_dans_le_fichier_local(fenetre):
    """G30, R10 : seuls les champs modifiés partent, et dans le fichier local ;
    le .ini livré n'est pas touché (une mise à jour pourra le remplacer)."""
    from bureau.hub_gui_reglages import FenetreReglages
    ini = fenetre.config.chemin_ini
    livre_avant = ini.read_text(encoding="utf-8")
    boite = FenetreReglages(fenetre)
    boite.champs[("interface", "seuil_repli")].setText("12")
    boite.enregistrer()
    assert ini.read_text(encoding="utf-8") == livre_avant
    local = ini.parent / "hub_config_local.ini"
    texte = local.read_text(encoding="utf-8")
    assert "seuil_repli = 12" in texte
    # Les champs non modifiés (commandes d'outils, racines) n'y sont pas.
    assert "commande" not in texte and "r1 =" not in texte
    assert charger_configuration(ini).seuil_repli == 12


def test_installation_d_un_outil_depuis_un_zip(fenetre, sans_dialogue, monkeypatch, tmp_path):
    """G31 : zip choisi, vérifié, extrait dans un fil, état mis à jour ; un
    dossier existant n'est remplacé qu'après confirmation (IN2)."""
    import time
    import zipfile
    from PySide6.QtWidgets import QFileDialog
    from bureau.hub_gui_reglages import FenetreReglages
    archive = tmp_path / "ParaView-6.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("ParaView-6.0-Windows/bin/paraview.exe", b"x")
    monkeypatch.setattr(QFileDialog, "getOpenFileName",
                        lambda *a, **k: (str(archive), ""))
    boite = FenetreReglages(fenetre)
    installable, etat, _ = boite.etats_outils["ParaView"]
    assert etat.text() == "Absent"

    def installer():
        boite.installer_outil(installable)
        limite = time.time() + 10
        while boite.tache_installation is not None and time.time() < limite:
            QApplication.processEvents()
            time.sleep(0.01)

    installer()
    assert etat.text() == "Installé"
    assert (installable.chemin / "bin" / "paraview.exe").is_file()
    # Déjà installé : la question est posée, « Non » (sans_dialogue) arrête tout.
    (installable.chemin / "a_garder.txt").write_text("x")
    installer()
    assert ("question", "Remplacer ParaView") in sans_dialogue
    assert (installable.chemin / "a_garder.txt").exists()


def test_onglet_mises_a_jour(fenetre, sans_dialogue, monkeypatch, tmp_path):
    """G32 : recherche puis installation ; l'interface ne remplace aucun
    fichier, elle confie les arguments de maj_simulhub.py à la fenêtre (G33)."""
    import time
    from coeur import hub_maj
    from bureau.hub_gui_reglages import FenetreReglages
    dispo = hub_maj.Disponible(canal="stable", version="v99.0", commit="", date="",
                               notes="Nouveautés", url_zip="https://exemple/zip",
                               plus_recente=True)
    monkeypatch.setattr(hub_maj, "interroger", lambda *a, **k: dispo)
    prepare = tmp_path / "nouvelle"
    monkeypatch.setattr(hub_maj, "telecharger", lambda *a, **k: tmp_path / "t.zip")
    monkeypatch.setattr(hub_maj, "preparer", lambda *a, **k: prepare)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.Yes)
    demandes = []
    monkeypatch.setattr(fenetre, "quitter_pour_maj", lambda arguments, dossier: demandes.append(arguments))
    boite = FenetreReglages(fenetre)

    def attendre():
        limite = time.time() + 10
        while boite.tache_maj is not None and time.time() < limite:
            QApplication.processEvents()
            time.sleep(0.01)

    boite.rechercher_maj()
    attendre()
    assert "v99.0" in boite.etat_maj.text()
    assert boite.bouton_installer_maj.isEnabled()
    boite.installer_maj()
    attendre()
    assert len(demandes) == 1
    arguments = demandes[0]
    assert arguments[1] == str(prepare / "maj_simulhub.py")
    assert arguments[arguments.index("--source") + 1] == str(prepare)


def test_canal_de_mise_a_jour_dans_le_fichier_local(fenetre):
    from bureau.hub_gui_reglages import FenetreReglages
    boite = FenetreReglages(fenetre)
    boite.choix_canal.setCurrentIndex(boite.choix_canal.findData("developpement"))
    boite.enregistrer()
    local = fenetre.config.chemin_ini.parent / "hub_config_local.ini"
    assert "canal = developpement" in local.read_text(encoding="utf-8")
    assert charger_configuration(fenetre.config.chemin_ini).maj_canal == "developpement"


def test_version_dans_le_titre(fenetre):
    from coeur.hub_version import lire_version
    assert fenetre.windowTitle() == f"SimulHub {lire_version()}"


def test_branche_principale_dans_les_reglages(fenetre):
    from bureau.hub_gui_reglages import FenetreReglages
    boite = FenetreReglages(fenetre)
    boite.choix_branche.setCurrentIndex(boite.choix_branche.findData("calculix"))
    boite.enregistrer()
    assert lire_preferences(fenetre.config.chemin_ini).get("branche_principale") == "calculix"


def test_traitement_visible_dans_le_bandeau_et_le_rail(fenetre, application):
    """Un traitement en cours apparaît dans le bandeau de la page Études et
    dans le compteur du rail, sans changer de page (G16 réécrit) ; il libère
    l'étude à la fin (G8)."""
    import time
    import threading
    _ouvrir_etude(fenetre)
    etude = fenetre.etude_courante
    feu = threading.Event()

    def operation(sur_avancement):
        feu.wait(5)
        sur_avancement(1, 1)
        return None

    fenetre._demarrer_operation(etude, "Essai", operation, lambda travail, resultat: None,
                                annulable=False)
    try:
        application.processEvents()
        assert fenetre.pages.currentIndex() == fenetre.PAGE_ETUDES
        assert fenetre.boutons_pages[fenetre.PAGE_CALCULS].text() == "Calculs · 1"
        assert not fenetre.bandeau.isHidden()
        assert fenetre.travail_de(etude.chemin) is not None
        # G8 : l'étude occupée ne peut pas lancer un second traitement.
        assert not fenetre._disponible()
    finally:
        feu.set()
    limite = time.monotonic() + 10
    while fenetre.travail_de(etude.chemin) is not None and time.monotonic() < limite:
        application.processEvents()
        time.sleep(0.01)
    assert fenetre.travail_de(etude.chemin) is None
    assert fenetre.boutons_pages[fenetre.PAGE_CALCULS].text() == "Calculs"
    assert fenetre.bandeau.isHidden()


def test_accueil_sans_selection(fenetre):
    """Sans sélection : message d'accueil, et « Étude » inactif (pas de projet)."""
    assert fenetre.etude_courante is None
    assert not fenetre.bouton_etude.isEnabled()
    _choisir_projet(fenetre, "SIR-X")
    assert fenetre.bouton_etude.isEnabled()



# =============================================================================
# VERSION 1.2 — page Courbes (G24 réécrit, W5, I19)
# =============================================================================

@pytest.fixture
def avec_courbes():
    pytest.importorskip("numpy")
    pytest.importorskip("matplotlib")


def test_page_courbes_vide_au_depart(fenetre):
    """Rien n'est importé ni ouvert tant qu'on ne demande pas de tracé."""
    fenetre.montrer_page(fenetre.PAGE_COURBES)
    assert fenetre.onglets_courbes.count() == 0
    assert not fenetre.aucun_trace.isHidden()
    assert fenetre.onglets_courbes.isHidden()


def test_nouveau_trace_dans_un_sous_onglet(fenetre, avec_courbes):
    assistant = fenetre.ouvrir_assistant_courbes()
    assert fenetre.pages.currentIndex() == fenetre.PAGE_COURBES
    assert fenetre.onglets_courbes.count() == 1
    assert fenetre.onglets_courbes.widget(0) is assistant
    assert assistant.integre and not assistant.isWindow()
    assert fenetre.onglets_courbes.tabText(0) == "Nouveau tracé"
    assert fenetre.aucun_trace.isHidden()


def test_courbes_de_la_vue3d_ouvertes_dans_la_page_courbes(fenetre, avec_courbes, tmp_path):
    """G36 : le CSV enregistré depuis la Vue 3D s'ouvre dans un nouveau tracé."""
    csv = tmp_path / "sonde.csv"
    csv.write_text("Temps;a\n0;1\n1;2\n", encoding="utf-8")
    fenetre.montrer_page(fenetre.PAGE_VUE3D)
    fenetre.page_vue3d.vers_courbes.emit(csv)
    assert fenetre.pages.currentIndex() == fenetre.PAGE_COURBES
    assistant = fenetre.onglets_courbes.currentWidget()
    assert [Path(s.chemin).name for s in assistant.modele.sources] == ["sonde.csv"]
    assistant.attendre_lectures()


def test_raccourcis_limites_a_l_onglet(fenetre, avec_courbes):
    """W5 : Ctrl+S de deux tracés ne se disputent pas la même touche."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction
    assistant = fenetre.ouvrir_assistant_courbes()
    avec_touche = [a for a in assistant.findChildren(QAction) if not a.shortcut().isEmpty()]
    assert avec_touche
    assert all(a.shortcutContext() == Qt.WidgetWithChildrenShortcut for a in avec_touche)


def test_meme_modele_jamais_deux_fois(fenetre, avec_courbes, tmp_path):
    premier = fenetre.ouvrir_assistant_courbes()
    chemin = tmp_path / "essai.courbes.json"
    assert premier._ecrire_modele(chemin, False)   # chemin interne de « Enregistrer »
    deuxieme = fenetre.ouvrir_assistant_courbes(modele=chemin)
    assert deuxieme is premier
    assert fenetre.onglets_courbes.count() == 1
    assert fenetre.onglets_courbes.tabText(0) == "essai"


def test_fermer_un_sous_onglet(fenetre, avec_courbes):
    fenetre.ouvrir_assistant_courbes()
    fenetre._fermer_onglet_courbes(0)
    assert fenetre.onglets_courbes.count() == 0
    assert fenetre.assistants_courbes == []
    assert not fenetre.aucun_trace.isHidden()


def test_double_clic_sur_un_modele_ouvre_la_page(fenetre, avec_courbes, installation):
    """I19 : l'outil par défaut des modèles est interne, aucun processus lancé."""
    _, etude = installation
    source = fenetre.ouvrir_assistant_courbes()
    chemin = etude / "exploitation" / "SIR-XT01.courbes.json"
    chemin.parent.mkdir(exist_ok=True)
    assert source._ecrire_modele(chemin, False)
    fenetre._fermer_onglet_courbes(0)
    fenetre.rafraichir()
    _ouvrir_etude(fenetre)
    detail = _choisir(fenetre, "exploitation_rad")
    modele = detail.zone_sorties.fichiers[0]
    assert modele.nom.endswith(".courbes.json")
    fenetre.montrer_page(fenetre.PAGE_ETUDES)
    fenetre.ouvrir(modele, None)
    assert fenetre.pages.currentIndex() == fenetre.PAGE_COURBES
    assert fenetre.onglets_courbes.count() == 1
    assert fenetre.assistants_courbes[0].chemin_modele.name == "SIR-XT01.courbes.json"


# --- VERSION 1.6 : démarrage réel --------------------------------------------

def test_principal_demarre(application, monkeypatch, sans_dialogue):
    """principal(), ce que lance Lancer_SimulHub.bat, va jusqu'à la boucle Qt.

    Le 2026-12-17, un import oublié (hub_langue) faisait échouer principal()
    avant toute fenêtre : sous pythonw, SimulHub « ne démarrait pas », sans
    message, alors que tous les tests de fenêtre passaient (ils construisent
    FenetreSimulHub sans passer par principal()). Ici on passe par principal()
    avec le vrai .ini livré ; seules la création de la QApplication (une seule
    par processus) et la boucle d'événements sont remplacées.
    """
    from coeur import hub_core
    monkeypatch.setattr(hub_core, "_ANTISLASH_REFUSE", False)   # .ini de bureau (I20)
    # QApplication(sys.argv) rend l'application déjà créée ; tout le reste
    # (méthodes statiques comme setOverrideCursor) va à la vraie classe.
    class _Meta(type(QApplication)):
        def __call__(cls, *_):
            return application

        def __getattr__(cls, nom):
            return getattr(QApplication, nom)

    monkeypatch.setattr(hub_gui, "QApplication", _Meta("QApplicationUnique", (), {}))
    monkeypatch.setattr(application, "exec", lambda: 0, raising=False)
    ouvertes = []
    monkeypatch.setattr(hub_gui.FenetreSimulHub, "show", lambda self: ouvertes.append(self))
    # G33 : pas de requête à GitHub pendant les tests.
    monkeypatch.setattr(hub_gui.FenetreSimulHub, "verifier_maj_en_fond", lambda self: None)
    assert hub_gui.principal() == 0
    assert len(ouvertes) == 1 and sans_dialogue == []          # aucune erreur affichée
    for fenetre in ouvertes:
        fenetre.deleteLater()



# =============================================================================
# Scan automatique des études (G38)
# =============================================================================

def _attendre_scan(fenetre, delai=10.0):
    """Fait tourner la boucle d'événements jusqu'à la fin des scans de fond."""
    import time
    limite = time.monotonic() + delai
    while fenetre.tache_scan is not None:
        assert time.monotonic() < limite, "le scan de fond ne se termine pas"
        QCoreApplication.processEvents()
        time.sleep(0.005)
    QCoreApplication.processEvents()      # défilement remis au tour suivant


def _noms(fenetre):
    return {f.nom for f in fenetre.etude_courante.fichiers}


def test_revenir_sur_etudes_montre_les_nouveaux_rad(fenetre, installation):
    """La demande de Louis : plus besoin de F5 après la création des .rad."""
    _, etude = installation
    _ouvrir_etude(fenetre)
    fenetre.montrer_page(fenetre.PAGE_MODELE)
    (etude / "calcul" / "neuf_0000.rad").write_bytes(b"x")
    fenetre.montrer_page(fenetre.PAGE_ETUDES)
    _attendre_scan(fenetre)
    assert "neuf_0000.rad" in _noms(fenetre)
    assert fenetre.etude_courante.nom == "SIR-XT01"                     # G4


def test_scan_periodique_montre_les_nouveaux_rad(fenetre, installation):
    _, etude = installation
    _ouvrir_etude(fenetre)
    assert fenetre.minuteur_scan.isActive()
    (etude / "calcul" / "neuf_0000.rad").write_bytes(b"x")
    fenetre.minuteur_scan.timeout.emit()
    _attendre_scan(fenetre)
    assert "neuf_0000.rad" in _noms(fenetre)
    assert fenetre.minuteur_scan.isActive()                 # le suivant est armé


def test_scan_periodique_ne_reconstruit_rien_si_un_fichier_grossit(fenetre, installation):
    """Pendant un calcul, la vue ne doit pas se refaire sous la souris. La
    taille se met à jour en revenant sur la page."""
    _, etude = installation
    _ouvrir_etude(fenetre)
    detail = fenetre.vue.detail
    (etude / "calcul" / "SIR-XT01_0001.rad").write_bytes(b"x" * 5000)
    fenetre.demander_scan()
    _attendre_scan(fenetre)
    assert fenetre.vue.detail is detail
    fenetre.demander_scan(acces=True)
    _attendre_scan(fenetre)
    assert fenetre.vue.detail is not detail
    assert fenetre.etude_courante.taille > 5000


def test_scan_automatique_desactive(fenetre):
    """0 : plus de minuterie, mais l'accès à la page scanne toujours."""
    fenetre.preferences.definir("scan_auto_secondes", 0)
    fenetre.rafraichir()
    assert not fenetre.minuteur_scan.isActive()
    fenetre.montrer_page(fenetre.PAGE_MODELE)
    fenetre.montrer_page(fenetre.PAGE_ETUDES)
    assert fenetre.tache_scan is not None
    _attendre_scan(fenetre)
    assert not fenetre.minuteur_scan.isActive()


def test_scan_perime_jete(fenetre, installation):
    """G38 d : un rafraichir() pendant le scan de fond l'emporte sur lui."""
    _, etude = installation
    _ouvrir_etude(fenetre)
    fenetre.demander_scan()
    fenetre.tache_scan.wait()             # a lu le disque AVANT le fichier
    (etude / "calcul" / "neuf_0000.rad").write_bytes(b"x")
    fenetre.rafraichir()
    _attendre_scan(fenetre)
    assert "neuf_0000.rad" in _noms(fenetre)


def test_retour_sur_la_page_pendant_un_scan(fenetre, installation):
    """Le scan en cours est passé avant l'écriture : un second est fait."""
    _, etude = installation
    _ouvrir_etude(fenetre)
    fenetre.montrer_page(fenetre.PAGE_MODELE)
    fenetre.demander_scan()
    fenetre.tache_scan.wait()
    (etude / "calcul" / "neuf_0000.rad").write_bytes(b"x")
    fenetre.montrer_page(fenetre.PAGE_ETUDES)
    _attendre_scan(fenetre)
    assert "neuf_0000.rad" in _noms(fenetre)


def test_scan_attend_la_fermeture_d_une_boite(fenetre, installation, monkeypatch):
    """G38 c : rien ne bouge derrière une boîte ouverte, puis le scan revient."""
    _, etude = installation
    _ouvrir_etude(fenetre)
    monkeypatch.setattr(hub_gui, "DELAI_REPRISE_SCAN", 0)
    boite = QDialog(fenetre)
    boite.setModal(True)
    boite.show()
    (etude / "calcul" / "neuf_0000.rad").write_bytes(b"x")
    fenetre.demander_scan()
    fenetre.tache_scan.wait()
    while fenetre.tache_scan is not None:
        QCoreApplication.sendPostedEvents(fenetre, 0)
    assert "neuf_0000.rad" not in _noms(fenetre)
    boite.close()
    QCoreApplication.processEvents()                        # relance différée
    _attendre_scan(fenetre)
    assert "neuf_0000.rad" in _noms(fenetre)


def test_scan_garde_les_listes_depliees(fenetre, installation):
    """G38 e : une liste repliée ou dépliée à la main le reste, sélection
    comprise."""
    _, etude = installation
    _ouvrir_etude(fenetre)
    for n in range(3, 40):                # au-delà du seuil de repli (G6)
        (etude / "calcul" / f"SIR-XT01A{n:03d}").write_bytes(b"x")
    fenetre.rafraichir()
    zone = _choisir(fenetre, "conversion_animations").zone_entrees
    assert not zone.bouton.isChecked()
    zone.bouton.setChecked(True)
    zone.liste.item(4).setSelected(True)
    (etude / "calcul" / "SIR-XT01A040").write_bytes(b"x")
    fenetre.demander_scan()
    _attendre_scan(fenetre)
    neuve = fenetre.vue.detail.zone_entrees
    assert neuve is not zone and len(neuve.fichiers) == 40
    assert neuve.bouton.isChecked()
    assert [neuve.fichiers[i.row()].nom for i in neuve.liste.selectedIndexes()] == ["SIR-XT01A005"]


def test_erreur_du_scan_de_fond_sans_boite(fenetre, monkeypatch, sans_dialogue):
    def echec(_config):
        raise OSError("disque absent")
    monkeypatch.setattr(hub_gui, "scanner", echec)
    fenetre.demander_scan()
    _attendre_scan(fenetre)
    assert sans_dialogue == []
    assert "disque absent" in fenetre.statusBar().currentMessage()
    assert {p.nom for p in fenetre.projets} == {"SIR-X", "P205"}   # rien d'effacé


def test_courbes_converties_rangees_dans_resultats(fenetre, installation, tmp_path):
    """Défaut signalé par Louis : le .csv restait à côté du T01. Pipeline livré, seul l'outil est faux."""
    _, etude = installation
    faux = tmp_path / "faux_th.py"            # comme th_to_csv : ignore le dossier courant
    faux.write_text("import sys; open(sys.argv[1] + '.csv', 'w').write('t')", encoding="utf-8")
    outil = fenetre.config.outils["th_to_csv"]
    fenetre.config.outils["th_to_csv"] = replace(
        outil, commande=f'"{Path(sys.executable).as_posix()}" "{faux.as_posix()}" "{{fichier}}"', environnement="")
    _ouvrir_etude(fenetre)
    phase = fenetre.config.phase("conversion_courbes")
    fenetre.lancer_phase(phase, fenetre.etude_courante.contenu_par_phase(fenetre.config)[phase.identifiant])
    limite = time.monotonic() + 20
    while fenetre.travaux_actifs() and time.monotonic() < limite:
        QApplication.processEvents()
        time.sleep(.01)
    assert not fenetre.travaux_actifs()
    assert (etude / "resultats" / "csv" / "SIR-XT01T01.csv").is_file()
    assert not list((etude / "calcul").glob("*.csv"))
