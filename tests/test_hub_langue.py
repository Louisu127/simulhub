# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — tests/test_hub_langue.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.4 (2026-12-16 : interface du bureau ; aucun tr() exécuté à l'import) ;
          1.3 (2026-12-16 : plus de copie RadEdit) ;
          1.2 (2026-12-16 : expressions JS, listes et messages des courbes) ;
          1.1 (2026-12-16 : gabarits {{ }}, LG8-ok, image serveur, catalogue anglais complet) ; 1.0 (2026-12-16)
================================================================================

Tests du socle de traduction : coeur/hub_langue.py (LG1–LG8), la préférence
« langue » de hub_reglages et
l'outil outils/langues/maj_catalogues.py.

Chaque test écrit ses catalogues dans un dossier temporaire (tmp_path) :
aucun ne dépend du contenu réel des catalogues livrés, sauf
test_catalogues_livres_a_jour, qui vérifie justement qu'ils suivent le code.
================================================================================
"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest

from coeur import hub_langue
from coeur.hub_langue import charger, extraire, fusionner_po, lire_po

__version__ = "1.4"

RACINE = Path(__file__).resolve().parents[1]

PO_EN = r'''msgid ""
msgstr ""
"Language: en\n"
"Plural-Forms: nplurals=2; plural=(n != 1);\n"

#: bureau/hub_gui.py:10
msgid "Lancer"
msgstr "Run"

msgid "{n} fichiers classés"
msgstr "{n} files sorted"

msgid "{n} étude"
msgid_plural "{n} études"
msgstr[0] "{n} study"
msgstr[1] "{n} studies"

msgctxt "fichier"
msgid "Ouvrir"
msgstr "Open"

msgctxt "panneau"
msgid "Ouvrir"
msgstr "Show"

#, fuzzy
msgid "Arrêter"
msgstr "Halt"

msgid "Pas encore traduit"
msgstr ""

msgid "Ligne un\n"
"et ligne deux"
msgstr "Line one\n"
"and line two"

msgid "Fichier {nom} introuvable"
msgstr "File {name} not found"

#~ msgid "Ancienne phrase"
#~ msgstr "Old sentence"
'''


def _ecrire(dossier: Path, texte: str, langue: str = "en", domaine: str = "simulhub") -> Path:
    chemin = hub_langue.chemin_po(dossier, domaine, langue)
    chemin.parent.mkdir(parents=True)
    chemin.write_text(texte, encoding="utf-8")
    return chemin


@pytest.fixture
def catalogue_en(tmp_path):
    _ecrire(tmp_path, PO_EN)
    return charger(tmp_path, "simulhub", "en")


@pytest.fixture(autouse=True)
def _remettre_le_francais():
    """Un test qui installe une langue ne doit pas déteindre sur les autres."""
    yield
    hub_langue.installer(hub_langue.Catalogue())


# --- Lecture du .po -----------------------------------------------------------

def test_lire_po_entete_et_entrees():
    entete, entrees = lire_po(PO_EN)
    assert entete["Language"] == "en"
    assert entete["Plural-Forms"].startswith("nplurals=2")
    ids = [e.msgid for e in entrees]
    assert "Ancienne phrase" not in ids                   # LG7 : obsolète sautée
    assert "Ligne un\net ligne deux" in ids               # suite de chaîne
    assert entrees[0].references == ["bureau/hub_gui.py:10"]


def test_lire_po_relit_les_obsoletes_sur_demande():
    _entete, entrees = lire_po(PO_EN, obsoletes=True)
    assert "Ancienne phrase" in [e.msgid for e in entrees]


def test_lire_po_entree_sans_ligne_vide_entre_deux():
    _entete, entrees = lire_po('msgid "a"\nmsgstr "A"\nmsgid "b"\nmsgstr "B"\n')
    assert [(e.msgid, e.msgstr) for e in entrees] == [("a", ["A"]), ("b", ["B"])]


@pytest.mark.parametrize("texte", [
    'msgid "a"\nmsgstr A\n',                      # guillemets manquants
    'msgid "a"\nmsgtruc "A"\n',                   # mot-clé inconnu
    '"suite orpheline"\n',                        # suite sans mot-clé
])
def test_lire_po_refuse_un_fichier_mal_forme(texte):
    with pytest.raises(hub_langue.ErreurPo):
        lire_po(texte, "x.po")


# --- Chargement et traduction ---------------------------------------------------

def test_traductions_simples_pluriel_et_contexte(catalogue_en):
    t = catalogue_en
    assert t.langue == "en"
    assert t.tr("Lancer") == "Run"
    assert t.tr("{n} fichiers classés").format(n=3) == "3 files sorted"
    assert t.trn("{n} étude", "{n} études", 1).format(n=1) == "1 study"
    assert t.trn("{n} étude", "{n} études", 4).format(n=4) == "4 studies"
    assert t.trc("fichier", "Ouvrir") == "Open"
    assert t.trc("panneau", "Ouvrir") == "Show"
    assert t.tr("Ligne un\net ligne deux") == "Line one\nand line two"


def test_le_francais_revient_quand_rien_ne_convient(catalogue_en):
    t = catalogue_en
    assert t.tr("Pas encore traduit") == "Pas encore traduit"       # msgstr vide
    assert t.tr("Arrêter") == "Arrêter"                             # fuzzy (LG7)
    assert t.tr("Ancienne phrase") == "Ancienne phrase"             # obsolète
    assert t.tr("Jamais vu") == "Jamais vu"                         # LG2
    assert t.trn("{n} pièce", "{n} pièces", 2) == "{n} pièces"


def test_traduction_aux_champs_differents_ecartee(catalogue_en):
    # « {name} » au lieu de « {nom} » : le .format(nom=…) planterait (LG6).
    assert catalogue_en.tr("Fichier {nom} introuvable") == "Fichier {nom} introuvable"
    assert len(catalogue_en.messages) == 1 and "name" in catalogue_en.messages[0]


def test_traduction_aux_champs_differents_signalee(tmp_path):
    _ecrire(tmp_path, 'msgid "Fichier {nom} introuvable"\nmsgstr "File {name} not found"\n')
    t = charger(tmp_path, "simulhub", "en")
    assert t.tr("Fichier {nom} introuvable") == "Fichier {nom} introuvable"
    assert len(t.messages) == 1 and "name" in t.messages[0]


def test_traduction_qui_omet_un_champ_est_acceptee(tmp_path):
    # Omettre un champ ne plante pas .format() : c'est un choix de traducteur.
    _ecrire(tmp_path, 'msgid "{n} fichiers"\nmsgstr "Files"\n')
    assert charger(tmp_path, "simulhub", "en").tr("{n} fichiers") == "Files"


def test_langue_source_et_langue_vide_sans_message(tmp_path):
    for langue in ("fr", "", None):
        t = charger(tmp_path, "simulhub", langue)
        assert t.langue == "fr" and t.messages == []
        assert t.tr("Lancer") == "Lancer"


def test_catalogue_absent_donne_le_francais_et_un_message(tmp_path):
    t = charger(tmp_path, "simulhub", "de")
    assert t.tr("Lancer") == "Lancer"
    assert t.langue == "fr" and "introuvable" in t.messages[0]       # LG5


def test_catalogue_illisible_donne_le_francais_et_un_message(tmp_path):
    _ecrire(tmp_path, 'msgid "a"\nmsgstr pas de guillemets\n')
    t = charger(tmp_path, "simulhub", "en")
    assert t.tr("a") == "a" and "illisible" in t.messages[0]


def test_plural_forms_invalide_donne_le_francais_et_un_message(tmp_path):
    _ecrire(tmp_path, '''msgid ""
msgstr "Plural-Forms: nplurals=2; plural=(n !!! 1);\\n"

msgid "a"
msgstr "A"
''')
    t = charger(tmp_path, "simulhub", "en")
    assert t.tr("a") == "a" and t.messages


@pytest.mark.parametrize("code", ["../x", "en/../../y", "EN", "e", "en-US", "fr_fr"])
def test_code_de_langue_invalide_refuse(tmp_path, code):
    assert not hub_langue.code_valide(code)
    t = charger(tmp_path, "simulhub", code)
    assert t.tr("a") == "a" and "invalide" in t.messages[0]


@pytest.mark.parametrize("code", ["fr", "en", "pt_BR", "ast"])
def test_codes_de_langue_valides(code):
    assert hub_langue.code_valide(code)


def test_langues_disponibles(tmp_path):
    assert hub_langue.langues_disponibles(tmp_path / "absent", "simulhub") == ["fr"]
    _ecrire(tmp_path, PO_EN, "en")
    _ecrire(tmp_path, PO_EN, "de")
    (tmp_path / "es").mkdir()                     # dossier sans catalogue : ignoré
    assert hub_langue.langues_disponibles(tmp_path, "simulhub") == ["fr", "de", "en"]
    assert hub_langue.langues_disponibles(tmp_path, "radedit") == ["fr"]


def test_installer_change_tr_trn_trc(catalogue_en):
    assert hub_langue.tr("Lancer") == "Lancer"
    hub_langue.installer(catalogue_en)
    assert hub_langue.langue_courante() == "en"
    assert hub_langue.tr("Lancer") == "Run"
    assert hub_langue.trn("{n} étude", "{n} études", 2) == "{n} studies"
    assert hub_langue.trc("panneau", "Ouvrir") == "Show"
    assert hub_langue.marquer("Lancer") == "Lancer"


# --- Extraction et fusion -------------------------------------------------------

SOURCE = '''
TITRE = marquer("Études")
def f(n, nom, variable):
    a = tr("Lancer")
    b = trn("{n} étude", "{n} études", n)
    c = trc("panneau", "Ouvrir")
    d = tr(variable)
    e = self.tr("méthode Qt, pas la nôtre")
    g = tr("Lancer")
'''


def test_extraire_les_litteraux_et_signaler_le_reste():
    chaines, avert = extraire(SOURCE, "x.py")
    vus = [(c.contexte, c.msgid, c.msgid_pluriel) for c in chaines]
    assert (None, "Études", None) in vus
    assert (None, "{n} étude", "{n} études") in vus
    assert ("panneau", "Ouvrir", None) in vus
    assert all("méthode Qt" not in c.msgid for c in chaines)     # self.tr ignoré
    assert len(avert) == 1 and "x.py:7" in avert[0]               # tr(variable), LG8


def test_fusion_garde_les_traductions_ajoute_et_met_en_obsolete():
    chaines, _ = extraire(SOURCE, "x.py")
    texte = fusionner_po(PO_EN, chaines, "en")
    entete, entrees = lire_po(texte)
    par_cle = {e.cle: e for e in entrees}
    assert par_cle[(None, "Lancer")].msgstr == ["Run"]
    assert par_cle[(None, "Lancer")].references == ["x.py"]     # fichier seul, dédoublonné
    assert par_cle[(None, "{n} étude")].msgstr == ["{n} study", "{n} studies"]
    assert par_cle[(None, "Études")].msgstr == [""]                       # nouvelle
    assert (None, "Pas encore traduit") not in par_cle                    # disparue, vide
    # Disparues mais traduites : gardées en « #~ », relues à la fusion suivante.
    assert '#~ msgid "Ancienne phrase"' in texte
    assert '#~ msgctxt "fichier"' in texte
    assert entete["Language"] == "en"


def test_fusion_rend_sa_traduction_a_une_phrase_qui_revient():
    premiere = fusionner_po(PO_EN, [], "en")
    assert '#~ msgid "Lancer"' in premiere
    chaines, _ = extraire('tr("Lancer")', "y.py")
    seconde = fusionner_po(premiere, chaines, "en")
    assert charger_texte(seconde).tr("Lancer") == "Run"


def test_fusion_stable_et_relisible():
    chaines, _ = extraire(SOURCE, "x.py")
    une = fusionner_po(PO_EN, chaines, "en")
    assert fusionner_po(une, chaines, "en") == une
    assert fusionner_po("", [], "en").startswith('msgid ""')


def test_fusion_echappe_guillemets_et_antislash():
    chaines, _ = extraire(r'tr("Dossier \"C:\\x\"\tà voir")', "z.py")
    _e, entrees = lire_po(fusionner_po("", chaines, "en"))
    assert entrees[0].msgid == 'Dossier "C:\\x"\tà voir'


def charger_texte(texte: str) -> hub_langue.Catalogue:
    """Charge un .po donné en texte (aide des tests de fusion)."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        _ecrire(Path(d), texte)
        return charger(Path(d), "simulhub", "en")


# --- RadEdit, préférence, outil -------------------------------------------------

def test_radedit_n_a_plus_de_mecanisme_de_traduction():
    # 1.3 : l'interface de RadEdit (« Legacy ») est écrite en anglais (choix de
    # Louis, 2026-12-16). Plus de copie du module ni de catalogue à tenir à jour.
    radedit = RACINE / "outils" / "RadEdit"
    assert not (radedit / "rad_langue.py").exists()
    assert not (radedit / "langues").exists()
    assert "radedit" not in _outil().DOMAINES


def test_hub_langue_n_importe_que_la_bibliotheque_standard():
    arbre = ast.parse((RACINE / "coeur" / "hub_langue.py").read_text(encoding="utf-8"))
    modules = {n.module for n in ast.walk(arbre) if isinstance(n, ast.ImportFrom)}
    modules |= {a.name for n in ast.walk(arbre) if isinstance(n, ast.Import) for a in n.names}
    assert modules <= {"__future__", "ast", "gettext", "io", "re", "string", "struct",
                       "dataclasses", "pathlib", "typing"}                        # LG1


def test_preference_langue(tmp_path):
    from coeur import hub_reglages
    prefs = hub_reglages.Preferences(tmp_path / "p.json", {})
    assert prefs.get("langue") == "fr"
    prefs.definir("langue", "en")
    assert prefs.get("langue") == "en"
    with pytest.raises(hub_reglages.ErreurReglages):
        prefs.definir("langue", "../en")
    # Fichier édité à la main avec un code absurde : retour au français.
    assert hub_reglages.Preferences(tmp_path / "p.json", {"langue": "x/y"}).get("langue") == "fr"
    assert hub_reglages.Preferences(tmp_path / "p.json", {"langue": 3}).get("langue") == "fr"


def _outil():
    chemin = RACINE / "outils" / "langues" / "maj_catalogues.py"
    spec = importlib.util.spec_from_file_location("maj_catalogues", chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("domaine", ["simulhub"])
def test_catalogues_livres_a_jour(domaine):
    # Échoue quand le code a de nouveaux tr() sans que le .po ait été mis à
    # jour : lancer « python outils/langues/maj_catalogues.py <domaine> ».
    assert _outil().main([domaine, "--verifier"]) == 0


@pytest.mark.parametrize("domaine", ["simulhub"])
def test_catalogues_livres_se_chargent_sans_message(domaine):
    dossier = _outil().DOMAINES[domaine]["langues"]
    for langue in hub_langue.langues_disponibles(dossier, domaine):
        assert charger(dossier, domaine, langue).messages == []


# --- 1.1 : gabarits de page web, LG8-ok, image serveur ---------------------------

def test_expressions_moustache_a_recopier_a_l_identique(tmp_path):
    _ecrire(tmp_path, '''msgid "Pas {{ a + 1 }} / {{ b }}"
msgstr "Step {{ a + 1 }} / {{ b }}"

msgid "Échelle : {{ x }}"
msgstr "Scale: {{ y }}"
''')
    t = charger(tmp_path, "simulhub", "en")
    assert t.tr("Pas {{ a + 1 }} / {{ b }}") == "Step {{ a + 1 }} / {{ b }}"
    assert t.tr("Échelle : {{ x }}") == "Échelle : {{ x }}"          # LG6 : écartée
    assert len(t.messages) == 1 and "{{" in t.messages[0]


def test_lg8_ok_fait_taire_l_avertissement():
    _c, avert = extraire("def f(x):\n    return tr(x)   # LG8-ok : marqué ailleurs\n", "x.py")
    assert avert == []


def test_noms_de_langues_dans_leur_propre_langue():
    assert hub_langue.NOMS_LANGUES["en"] == "English"
    assert hub_langue.NOMS_LANGUES["fr"] == "Français"


def test_catalogues_copies_dans_l_image_serveur():
    docker = (RACINE / "serveur" / "docker" / "simulhub" / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY langues ./langues" in docker


def test_libelles_de_statut_traduits_mais_cles_intactes(tmp_path):
    from coeur import hub_etat
    _ecrire(tmp_path, 'msgid "À refaire"\nmsgstr "To redo"\n')
    hub_langue.installer(charger(tmp_path, "simulhub", "en"))
    assert hub_etat.libelle_statut("a_refaire") == "To redo"
    assert hub_etat.LIBELLES_STATUTS["a_refaire"] == "À refaire"          # LG4
    assert hub_etat.libelle_statut("statut_futur") == "statut_futur"


def test_catalogue_anglais_livre_couvre_tout():
    # Toute phrase du code a une traduction anglaise (pas de msgstr vide).
    _entete, entrees = lire_po((RACINE / "langues" / "en" / "LC_MESSAGES" / "simulhub.po")
                               .read_text(encoding="utf-8"))
    vides = [e.msgid for e in entrees if not e.traduite]
    assert not vides, f"{len(vides)} phrase(s) sans traduction anglaise : {vides[:5]}"


# --- 1.2 : appli web, lot 2 (page Courbes, assistant PrePoMax) ----------------

def test_expressions_js_sans_guillemet_double():
    # JS1 : un « " » couperait l'attribut HTML écrit par trame (page blanche).
    from serveur.appli.hub_web_js import js, js_chaine, js_choix
    assert js_chaine('Il a dit "oui"') == "'Il a dit \\x22oui\\x22'"
    assert js_chaine("l'axe\tX") == "'l\\'axe\\tX'"
    assert '"' not in js_choix([('« " »', '"'), ("tab", "\t")])
    # JS2 : un champ devient l'expression, le reste reste du texte.
    assert js("Outil pour « {phase} »", phase="ph.libelle") == \
        "'Outil pour « ' + (ph.libelle) + ' »'"
    assert js("") == "''"
    with pytest.raises(KeyError):
        js("{absent}")


def test_choix_des_courbes_traduits_mais_valeurs_intactes(tmp_path):
    from serveur.appli import hub_service_courbes as sc
    _ecrire(tmp_path, 'msgid "tirets"\nmsgstr "dashed"\n\n'
                      'msgid "points milieux"\nmsgstr "midpoints"\n')
    hub_langue.installer(charger(tmp_path, "simulhub", "en"))
    choix = sc.choix()
    assert {"value": "--", "title": "dashed"} in choix["styles"]
    assert {"value": "milieux", "title": "midpoints"} in choix["methodes"]
    # LG4 : les valeurs enregistrées dans les modèles ne changent pas.
    assert dict(sc.STYLES)["--"] == "tirets"
    # Un libellé sans traduction reste en français.
    assert {"value": ":", "title": "pointillés"} in choix["styles"]


def test_message_d_erreur_des_courbes_traduit(tmp_path):
    from serveur.appli import hub_service_courbes as sc
    _ecrire(tmp_path, 'msgid "« {texte} » n\'est pas un nombre ({quoi})."\n'
                      'msgstr "“{texte}” is not a number ({quoi})."\n')
    hub_langue.installer(charger(tmp_path, "simulhub", "en"))
    with pytest.raises(sc.ErreurCourbes, match="is not a number"):
        sc._nombre("abc", "dpi")


# --- 1.4 : interface du bureau -------------------------------------------------

def _tr_hors_fonction(source: str) -> list[int]:
    """Lignes des appels tr()/trn()/trc() exécutés à l'IMPORT du module :
    au niveau du module ou d'une classe, ou dans la valeur par défaut d'un
    argument. Ils tourneraient avant l'installation de la langue."""
    lignes = []

    def visiter(noeud, dans_une_fonction):
        if isinstance(noeud, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for d in getattr(noeud, "decorator_list", []):
                visiter(d, dans_une_fonction)
            for d in noeud.args.defaults + [x for x in noeud.args.kw_defaults if x]:
                visiter(d, dans_une_fonction)
            for e in (noeud.body if isinstance(noeud.body, list) else [noeud.body]):
                visiter(e, True)
            return
        if (not dans_une_fonction and isinstance(noeud, ast.Call)
                and isinstance(noeud.func, ast.Name) and noeud.func.id in ("tr", "trn", "trc")):
            lignes.append(noeud.lineno)
        for enfant in ast.iter_child_nodes(noeud):
            visiter(enfant, dans_une_fonction)

    visiter(ast.parse(source), False)
    return lignes


def test_aucun_tr_execute_a_l_import():
    # G29 de hub_gui : le bureau installe la langue dans principal(), APRÈS
    # l'import des modules. Une constante écrite tr("…") resterait donc en
    # français ; elle doit être marquée par marquer() et traduite à l'affichage.
    assert _tr_hors_fonction('A = tr("x")\ndef f(t=tr("y")):\n    return tr("z")\n') == [1, 2]
    fautes = {}
    for dossier in ("coeur", "bureau", "serveur/appli", "vue3d"):
        for fichier in sorted((RACINE / dossier).glob("*.py")):
            lignes = _tr_hors_fonction(fichier.read_text(encoding="utf-8"))
            if lignes:
                fautes[f"{dossier}/{fichier.name}"] = lignes
    assert not fautes, f"tr() exécuté à l'import : {fautes}"


def test_bureau_tailles_et_avancement_dans_la_langue():
    pytest.importorskip("PySide6")
    from bureau.hub_gui_etude import format_taille, libelle_resume
    from coeur.hub_etat import Resume
    assert format_taille(2_400_000_000) == "2,4 Go"                       # français
    hub_langue.installer(charger(RACINE / "langues", "simulhub", "en"))
    assert format_taille(2_400_000_000) == "2.4 GB"
    assert format_taille(512) == "512 B"
    un = Resume(faites=1, total=11, a_refaire=0, en_cours=0)
    deux = Resume(faites=6, total=11, a_refaire=2, en_cours=0)
    assert libelle_resume(un) == "1 phase done out of 11"
    assert libelle_resume(deux) == "6 phases done out of 11 · 2 to redo"
