# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_theme.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-21 : intégration du préprocesseur) ; 1.1
================================================================================

CE QUE CES TESTS PROTEGENT EN PRIORITE
--------------------------------------
1. H1 : aucune couleur écrite en dur dans les modules d'interface. C'est la
   condition pour que le thème sombre soit complet : une seule couleur oubliée
   donne un texte gris foncé sur fond noir, illisible, qu'aucun autre test ne
   verrait.
2. H4 : le contraste minimal de 4,5:1 de chaque texte sur son fond, dans les
   deux thèmes. Une couleur modifiée « à l'œil » passe souvent sous ce seuil.
3. H3 : les exports d'images de courbes restent sur fond blanc en thème
   sombre.
4. Les copies de listes entre modules (statuts de hub_etat, choix de thème de
   hub_reglages) restent d'accord avec hub_theme, qui ne peut pas les
   importer sans cesser d'être une feuille.
5. Les RÔLES posés par les modules d'interface existent dans la feuille de
   style : un rôle mal orthographié ne produit aucune erreur, juste un widget
   sans style.

Une seule QApplication pour toute la session pytest (comme les autres tests
d'interface) ; chaque test qui change de thème revient au thème clair.
================================================================================
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import io  # noqa: E402
import re  # noqa: E402
import tokenize  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from PySide6.QtGui import QAction, QPalette  # noqa: E402
from PySide6.QtWidgets import QApplication, QPushButton  # noqa: E402

from coeur import hub_etat  # noqa: E402
from bureau import hub_icones  # noqa: E402
from coeur import hub_reglages  # noqa: E402
from bureau import hub_theme  # noqa: E402

ICI = Path(__file__).resolve().parents[1] / "bureau"

# Modules d'interface soumis à H1. hub_theme et hub_icones en sont exclus par
# construction : ce sont eux qui portent les couleurs et les dessins.
MODULES_INTERFACE = ("hub_gui.py", "hub_gui_courbes.py", "hub_moniteur.py", "hub_notes.py",
                     "hub_gui_etude.py", "hub_gui_reglages.py", "hub_carte.py")

COULEUR_HEX = re.compile(r"#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b")


@pytest.fixture(scope="session")
def application():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def remettre_clair(application):
    """Revient au thème clair après le test : les autres tests d'interface de
    la session ne doivent pas dépendre de l'ordre d'exécution."""
    yield application
    hub_theme.appliquer(application, "clair")


# =============================================================================
# Jetons
# =============================================================================

@pytest.mark.parametrize("jetons", [hub_theme.CLAIR, hub_theme.SOMBRE], ids=["clair", "sombre"])
def test_contraste_des_textes(jetons):
    """H4 : chaque texte déclaré atteint 4,5:1 sur son fond."""
    faibles = [
        f"{texte} sur {fond} : {hub_theme.contraste(getattr(jetons, texte), getattr(jetons, fond)):.2f}"
        for texte, fond in hub_theme.PAIRES_DE_CONTRASTE
        if hub_theme.contraste(getattr(jetons, texte), getattr(jetons, fond)) < 4.5
    ]
    assert not faibles, "Contraste insuffisant :\n" + "\n".join(faibles)


@pytest.mark.parametrize("jetons", [hub_theme.CLAIR, hub_theme.SOMBRE], ids=["clair", "sombre"])
def test_jetons_bien_formes(jetons):
    """Toutes les valeurs sont des couleurs #RRGGBB : la feuille de style et la
    formule de contraste n'acceptent rien d'autre."""
    for nom in hub_theme.champs_jetons():
        assert re.fullmatch(r"#[0-9A-Fa-f]{6}", getattr(jetons, nom)), nom


def test_contraste_valeurs_de_reference():
    """La formule rend les valeurs connues : 21 pour noir sur blanc, 1 pour
    deux couleurs identiques. Sans ce test, une erreur dans la formule rendrait
    le test de contraste complaisant."""
    assert hub_theme.contraste("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert hub_theme.contraste("#777777", "#777777") == pytest.approx(1.0)
    assert hub_theme.contraste("#767676", "#FFFFFF") == pytest.approx(4.54, abs=0.01)


def test_points_de_statut_differents_en_clarte():
    """H2 : les points « fait » et « à faire » ne se distinguent pas que par la
    teinte. Cas limite visé : une personne qui ne distingue pas le vert du gris
    coloré doit encore voir une différence de clarté."""
    for jetons in (hub_theme.CLAIR, hub_theme.SOMBRE):
        assert hub_theme.contraste(jetons.fait_point, jetons.a_faire_point) >= 1.4


def test_statuts_identiques_a_hub_etat():
    assert set(hub_theme.STATUTS) == set(hub_etat.LIBELLES_STATUTS)


def test_statut_inconnu_neutre():
    """Cas limite : un fichier d'état écrit par une version future."""
    assert hub_theme.CLAIR.statut("valide_par_le_chef", "fond") == hub_theme.CLAIR.a_faire_fond


def test_choix_identiques_a_hub_reglages():
    assert hub_reglages.CHOIX_THEMES == hub_theme.CHOIX_THEMES
    assert hub_reglages.DEFAUTS["theme"] in hub_theme.CHOIX_THEMES


# =============================================================================
# H1 : pas de couleur en dur dans les modules d'interface
# =============================================================================

def _couleurs_en_dur(chemin: Path) -> list[str]:
    """Chaînes contenant une couleur #RGB ou #RRGGBB, hors lignes « H1 : donnée ».

    On lit les JETONS Python et non le texte brut : un « # commentaire » ou un
    numéro d'invariant n'est pas une couleur, seules les chaînes comptent.
    """
    source = chemin.read_text(encoding="utf-8")
    lignes = source.splitlines()
    trouvees = []
    for jeton in tokenize.generate_tokens(io.StringIO(source).readline):
        if jeton.type != tokenize.STRING and getattr(tokenize, "FSTRING_MIDDLE", -1) != jeton.type:
            continue
        if not COULEUR_HEX.search(jeton.string):
            continue
        ligne = lignes[jeton.start[0] - 1]
        if "H1 : donnée" in ligne:
            continue
        trouvees.append(f"{chemin.name}:{jeton.start[0]}: {ligne.strip()}")
    return trouvees


@pytest.mark.parametrize("nom", MODULES_INTERFACE)
def test_aucune_couleur_en_dur(nom):
    """H1."""
    trouvees = _couleurs_en_dur(ICI / nom)
    assert not trouvees, "Couleurs en dur (passer par hub_theme) :\n" + "\n".join(trouvees)


def test_detection_des_couleurs_en_dur(tmp_path):
    """Le détecteur lui-même : il trouve une couleur dans une chaîne, ignore un
    commentaire et respecte l'exception des couleurs de données."""
    essai = tmp_path / "essai.py"
    essai.write_text(
        'a = "color: #777;"\n'
        '# un commentaire #abcdef\n'
        'b = "#1f77b4"  # H1 : donnée\n'
        'c = "G12 #3"\n',
        encoding="utf-8",
    )
    trouvees = _couleurs_en_dur(essai)
    assert len(trouvees) == 1 and ":1:" in trouvees[0]


def test_roles_utilises_definis_dans_la_feuille():
    """Chaque rôle posé par un module d'interface a une règle dans la QSS."""
    feuille = hub_theme.feuille_de_style(hub_theme.CLAIR)
    motif = re.compile(r"""setProperty\(\s*["']role["']\s*,\s*["']([a-z_]+)["']""")
    utilises = set()
    for nom in MODULES_INTERFACE:
        utilises |= set(motif.findall((ICI / nom).read_text(encoding="utf-8")))
    manquants = [role for role in utilises if f'[role="{role}"]' not in feuille]
    assert not manquants, f"Rôles sans règle de style : {manquants}"


def test_feuille_sans_accolade_orpheline():
    """Une accolade mal doublée dans une f-string casse TOUTE la feuille de
    style en silence : Qt ignore alors les règles suivantes."""
    for jetons in (hub_theme.CLAIR, hub_theme.SOMBRE):
        feuille = hub_theme.feuille_de_style(jetons)
        assert feuille.count("{") == feuille.count("}")
        assert "{j." not in feuille
        # Accolades doublées restées dans une chaîne qui n'est pas une f-string.
        assert "{{" not in feuille and "}}" not in feuille


# =============================================================================
# Application du thème
# =============================================================================

def test_appliquer_change_la_palette(remettre_clair):
    application = remettre_clair
    assert hub_theme.appliquer(application, "sombre") == "sombre"
    fond = application.palette().color(QPalette.ColorRole.Window).name().upper()
    assert fond == hub_theme.SOMBRE.fond.upper()
    assert hub_theme.courant() is hub_theme.SOMBRE


def test_choix_inconnu_suit_le_systeme(remettre_clair):
    """Cas limite : un choix inconnu ne lève rien et vaut « systeme »."""
    effectif = hub_theme.appliquer(remettre_clair, "violet")
    assert effectif in ("clair", "sombre")
    assert hub_theme.choix_courant() == "systeme"


def test_signal_de_changement(remettre_clair):
    recus = []
    def recevoir(effectif):
        recus.append(effectif)
    hub_theme.notificateur.theme_change.connect(recevoir)
    try:
        hub_theme.appliquer(remettre_clair, "sombre")
        hub_theme.appliquer(remettre_clair, "clair")
    finally:
        hub_theme.notificateur.theme_change.disconnect(recevoir)
    assert recus == ["sombre", "clair"]


def test_icones_repeintes_au_changement(remettre_clair):
    """H5 : une icône posée par poser_icone change d'image avec le thème."""
    bouton = QPushButton("Importer")
    action = QAction("Rafraîchir", bouton)
    bouton.addAction(action)
    hub_theme.appliquer(remettre_clair, "clair")
    hub_theme.poser_icone(bouton, "importer")
    hub_theme.poser_icone(action, "rafraichir")
    avant = bouton.icon().pixmap(18, 18).toImage()
    hub_theme.appliquer(remettre_clair, "sombre")
    apres = bouton.icon().pixmap(18, 18).toImage()
    assert avant != apres
    assert not action.icon().isNull()


def test_theme_avec_choix_import(remettre_clair):
    """H5 : les choix métier de la boîte ne sont pas des QAction."""
    class Import(QPushButton):
        def actions(self):
            return ["ajouter"]

    boite = Import()
    action = QAction("Importer", boite)
    boite.addAction(action)
    hub_theme.poser_icone(action, "importer")
    avant = action.icon().cacheKey()
    hub_theme.appliquer(remettre_clair, "sombre")
    assert action.icon().cacheKey() != avant


def test_toutes_les_icones_se_dessinent(application):
    for nom in hub_icones.ICONES:
        assert not hub_theme.icone(nom).isNull(), nom


def test_icone_inconnue_bruyante(application):
    """J1 / K : une icône manquante doit se voir, pas laisser un bouton vide."""
    with pytest.raises(KeyError):
        hub_theme.icone("licorne")


# =============================================================================
# matplotlib (H3)
# =============================================================================

def test_ecran_clair_sans_reglage_matplotlib():
    """En clair, l'écran garde exactement les réglages par défaut, comme l'export."""
    assert hub_theme.parametres_matplotlib(hub_theme.CLAIR) == {}


def test_ecran_sombre_fond_sombre():
    reglages = hub_theme.parametres_matplotlib(hub_theme.SOMBRE)
    assert reglages["axes.facecolor"] == hub_theme.SOMBRE.surface
    # Les couleurs des courbes ne sont jamais touchées.
    assert "axes.prop_cycle" not in reglages


def test_export_reste_blanc_en_theme_sombre(remettre_clair):
    """H3 : l'image exportée est sur fond blanc même avec le thème sombre actif."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("matplotlib")
    from coeur import hub_courbes
    from bureau import hub_gui_courbes

    hub_theme.appliquer(remettre_clair, "sombre")
    modele = hub_courbes.Modele()
    serie = hub_courbes.SerieCalculee(rang=0, libelle="essai",
                                      x=np.array([0.0, 1.0, 2.0]), y=np.array([0.0, 1.0, 0.5]))
    octets = hub_gui_courbes.rendre_image(modele, [serie], "png")
    from PySide6.QtGui import QImage
    image = QImage.fromData(octets)
    coin = image.pixelColor(2, 2)
    assert (coin.red(), coin.green(), coin.blue()) == (255, 255, 255)
