# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_etat.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.4 (2026-12-25 : décompte sur les branches utilisées, E10 réécrit)
================================================================================

ROLE DU MODULE
--------------
Tests du module d'avancement déclaré. Chaque test travaille dans un dossier
temporaire fourni par pytest : rien n'est écrit ailleurs.

CE QUE CES TESTS PROTEGENT EN PRIORITE
--------------------------------------
1. E1 : hub_etat n'écrit QUE dans <etude>/_simulhub/. Un fichier de simulation
   posé à côté doit être intact après une écriture d'état.
2. E3 : un fichier d'état abîmé ou écrit par une version future n'est jamais
   écrasé. C'est le seul endroit où des déclarations de l'utilisateur
   pourraient être perdues.
3. E5 : une phase inconnue présente dans le fichier survit à une réécriture.
   Sans cela, ouvrir une étude avec une configuration réduite effacerait des
   déclarations valides, silencieusement.
4. (VERSION 1.2) E7 à E9 : l'historique des commentaires est en ajout seul,
   ne touche jamais au statut ni à sa date, et une phase seulement commentée
   ne produit pas de fausse alerte.
================================================================================
"""

from __future__ import annotations

import json

import pytest

from coeur.hub_core import ContenuPhase, charger_configuration
from coeur.hub_etat import (
    FORMAT_ETAT,
    STATUT_A_FAIRE,
    STATUT_A_REFAIRE,
    STATUT_FAIT,
    ErreurEtat,
    chemin_etat,
    ecrire_etat,
    incoherences,
    lire_etat,
    marquer_aval_a_refaire,
    phases_aval_faites,
    prochaine_phase,
    branches_utilisees,
    resume,
)
from coeur.hub_etat import STATUT_EN_COURS

__version__ = "1.3"

# Configuration minimale : un tronc et deux branches qui ne se rejoignent pas,
# c'est-à-dire la structure réelle du pipeline en miniature.
INI = """
[general]
profondeur_etude = 3
prefixe_ignore = _

[etat]
dossier = _simulhub
fichier = etat.json

[racines]
r1 = {racine}

[branche:tronc]
libelle = Modélisation
tronc = oui
ordre = 0

[branche:calculix]
libelle = CalculiX
tronc = non
ordre = 10

[branche:radioss]
libelle = OpenRADIOSS
tronc = non
ordre = 20

[phase:p_modele]
libelle = Modèle
branche = tronc
ordre = 10

[phase:p_ccx]
libelle = Calcul CalculiX
branche = calculix
ordre = 10

[phase:p_conversion]
libelle = Conversion
branche = radioss
ordre = 10

[phase:p_calcul]
libelle = Calcul RADIOSS
branche = radioss
ordre = 20

[etape:modele]
libelle = Modèle
motif = (?P<base>.+)\\\\.pmx
ordre = 10
depart = non
sortie_de = p_modele
entree_de = p_ccx
outil_defaut = systeme

[etape:starter]
libelle = Starter
motif = (?P<base>.+)_0000\\\\.rad
ordre = 30
depart = non
sortie_de = p_conversion
outil_defaut = systeme
"""


@pytest.fixture
def contexte(tmp_path):
    """Prépare une étude vide et la configuration. Retourne (etude, config)."""
    racine = tmp_path / "simu"
    etude = racine / "boitier" / "chute_1m"
    etude.mkdir(parents=True)
    chemin_ini = tmp_path / "config.ini"
    chemin_ini.write_text(INI.format(racine=racine), encoding="utf-8")
    return etude, charger_configuration(chemin_ini)


def _poser_fichier_etat(etude, config, donnees) -> None:
    """Écrit un fichier d'état à la main, comme le ferait une autre version."""
    chemin = chemin_etat(etude, config)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(donnees), encoding="utf-8")


# =============================================================================
# Lecture et écriture
# =============================================================================

def test_etude_sans_etat_est_lisible(contexte):
    """Cas de loin le plus fréquent : rien n'a encore été déclaré."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    assert etat.existe is False
    assert etat.lisible is True
    assert etat.statut("p_modele") == STATUT_A_FAIRE


def test_ecriture_puis_relecture(contexte):
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_FAIT, note="maillage validé")
    ecrire_etat(etat)

    relu = lire_etat(etude, config)
    assert relu.existe is True
    assert relu.statut("p_modele") == STATUT_FAIT
    assert relu.note("p_modele") == "maillage validé"
    assert relu.date("p_modele")  # horodatée automatiquement


def test_ecriture_uniquement_dans_le_dossier_d_etat(contexte):
    """E1 : un fichier de simulation posé à côté doit être intact."""
    etude, config = contexte
    fichier_simulation = etude / "chute_1m.pmx"
    fichier_simulation.write_text("MODELE", encoding="utf-8")

    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_FAIT)
    ecrit = ecrire_etat(etat)

    assert ecrit == chemin_etat(etude, config)
    assert ecrit.parent.name == "_simulhub"
    assert fichier_simulation.read_text(encoding="utf-8") == "MODELE"


def test_aucun_fichier_temporaire_ne_subsiste(contexte):
    """E2 : l'écriture atomique ne doit pas laisser de .tmp derrière elle."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_FAIT)
    ecrire_etat(etat)

    restants = [f.name for f in (etude / "_simulhub").iterdir()]
    assert restants == ["etat.json"]


def test_statut_inconnu_refuse(contexte):
    """On refuse d'enregistrer une valeur que l'interface ne saurait pas afficher."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    with pytest.raises(ErreurEtat):
        etat.definir("p_modele", "presque_fini")


# =============================================================================
# Robustesse — les tests les plus importants du module
# =============================================================================

def test_fichier_abime_n_est_jamais_ecrase(contexte):
    """E3 : c'est le seul endroit où des déclarations pourraient être perdues."""
    etude, config = contexte
    chemin = chemin_etat(etude, config)
    chemin.parent.mkdir(parents=True)
    chemin.write_text("{ceci n'est pas du JSON", encoding="utf-8")

    etat = lire_etat(etude, config)
    assert etat.lisible is False
    assert etat.message

    with pytest.raises(ErreurEtat):
        ecrire_etat(etat)
    # Le contenu d'origine est intact : on peut encore le récupérer à la main.
    assert chemin.read_text(encoding="utf-8").startswith("{ceci")


def test_format_futur_lu_mais_non_ecrase(contexte):
    """E3, cas limite : SimulHub ancien ouvrant un état écrit par un plus récent."""
    etude, config = contexte
    chemin = chemin_etat(etude, config)
    chemin.parent.mkdir(parents=True)
    chemin.write_text(
        json.dumps({"format": FORMAT_ETAT + 1, "phases": {"p_modele": {"statut": "fait"}}}),
        encoding="utf-8",
    )

    etat = lire_etat(etude, config)
    assert etat.lisible is False
    # Lecture toujours possible : mieux vaut afficher que perdre l'information.
    assert etat.statut("p_modele") == STATUT_FAIT
    with pytest.raises(ErreurEtat):
        ecrire_etat(etat)


def test_phase_inconnue_conservee(contexte):
    """E5 : une configuration réduite ne doit pas effacer des déclarations.

    Le cas réel : on retire temporairement une phase du .ini, on ouvre l'étude,
    on coche autre chose. Sans cet invariant, la déclaration retirée
    disparaîtrait sans message.
    """
    etude, config = contexte
    chemin = chemin_etat(etude, config)
    chemin.parent.mkdir(parents=True)
    chemin.write_text(
        json.dumps({
            "format": FORMAT_ETAT,
            "phases": {"phase_disparue": {"statut": "fait", "note": "à garder"}},
        }),
        encoding="utf-8",
    )

    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_FAIT)
    ecrire_etat(etat)

    relu = json.loads(chemin.read_text(encoding="utf-8"))
    assert relu["phases"]["phase_disparue"]["note"] == "à garder"


# =============================================================================
# Confrontation avec le disque, et propagation en aval
# =============================================================================

def test_incoherence_declaree_faite_sans_fichier(contexte):
    """E4 : le désaccord est signalé, jamais corrigé en silence."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_conversion", STATUT_FAIT)

    messages = incoherences(etat, {}, config)
    assert any("Conversion" in m for m in messages)


def test_phase_sans_fichier_possible_jamais_signalee(contexte):
    """La branche CalculiX ne laisse aucune trace : elle ne peut être contredite.

    Sans cette exception, toute étude déclarée calculée sous CalculiX
    produirait une fausse alerte à chaque affichage.
    """
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_ccx", STATUT_FAIT)

    messages = incoherences(etat, {}, config)
    assert not any("CalculiX" in m for m in messages)


def test_marquer_aval_a_refaire_reste_dans_la_branche(contexte):
    """Les branches ne se rejoignent jamais : CalculiX n'est pas touché."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_ccx", STATUT_FAIT)
    etat.definir("p_calcul", STATUT_FAIT)

    modifiees = marquer_aval_a_refaire(etat, "p_conversion", config)
    assert modifiees == ["p_calcul"]
    assert etat.statut("p_calcul") == STATUT_A_REFAIRE
    assert etat.statut("p_ccx") == STATUT_FAIT


def test_marquer_aval_depuis_le_tronc_touche_toutes_les_branches(contexte):
    """Cas symétrique : refaire le modèle invalide les deux branches."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_ccx", STATUT_FAIT)
    etat.definir("p_calcul", STATUT_FAIT)

    modifiees = set(marquer_aval_a_refaire(etat, "p_modele", config))
    assert modifiees == {"p_ccx", "p_calcul"}


def test_phase_jamais_declaree_ne_produit_pas_d_alerte(contexte):
    """Sans cette règle, chaque phase de chaque étude neuve serait signalée.

    Le bruit permanent ferait ignorer les vraies alertes : on ne compare que ce
    que l'utilisateur a effectivement déclaré.
    """
    etude, config = contexte
    etat = lire_etat(etude, config)  # rien de déclaré

    contenu = {"p_conversion": ContenuPhase(sorties=[object()])}
    assert incoherences(etat, contenu, config) == []


def test_phase_declaree_a_faire_avec_fichiers_est_signalee(contexte):
    """Symétrique du test précédent : une déclaration explicite, elle, compte."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_conversion", STATUT_A_FAIRE)

    contenu = {"p_conversion": ContenuPhase(sorties=[object()])}
    assert any("Conversion" in m for m in incoherences(etat, contenu, config))


# =============================================================================
# Commentaires (VERSION 1.2) — E7, E8, E9
# =============================================================================

def test_commentaires_dans_l_ordre_et_relus(contexte):
    """Cas nominal : deux commentaires, relus dans l'ordre d'écriture."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_conversion", STATUT_A_REFAIRE)
    etat.ajouter_commentaire("p_conversion", "Passer DT à 1e-7.")
    etat.ajouter_commentaire("p_conversion", "Contact 2 trop raide.")
    ecrire_etat(etat)

    relus = lire_etat(etude, config).commentaires("p_conversion")
    assert [c.texte for c in relus] == ["Passer DT à 1e-7.", "Contact 2 trop raide."]
    assert all(c.statut == STATUT_A_REFAIRE for c in relus)
    assert all(c.date for c in relus)


def test_commentaire_ne_change_ni_statut_ni_date(contexte):
    """E8 : une note ajoutée après coup ne doit pas déplacer la date du statut."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_FAIT)
    # Date figée à une valeur reconnaissable : sans cela, deux appels dans la
    # même seconde rendraient le test aveugle.
    etat.donnees["phases"]["p_modele"]["date"] = "2020-01-01T00:00:00"

    etat.ajouter_commentaire("p_modele", "Maillage raffiné au contact.")
    assert etat.statut("p_modele") == STATUT_FAIT
    assert etat.date("p_modele") == "2020-01-01T00:00:00"


def test_commentaire_vide_refuse(contexte):
    """Cas limite : une entrée faite de blancs n'apprend rien et est refusée."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    with pytest.raises(ErreurEtat):
        etat.ajouter_commentaire("p_modele", "   \n  ")
    with pytest.raises(ErreurEtat):
        etat.ajouter_commentaire_etude("")
    assert etat.commentaires("p_modele") == []


def test_fins_de_ligne_normalisees(contexte):
    """Une saisie Windows « \\r\\n » est stockée en « \\n »."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.ajouter_commentaire("p_modele", "ligne 1\r\nligne 2\r\n")
    assert etat.commentaires("p_modele")[0].texte == "ligne 1\nligne 2"


def test_phase_seulement_commentee_ne_produit_pas_d_alerte(contexte):
    """E9 : commenter une phase jamais déclarée ne la rend pas « à faire ».

    Sans cela, la note « penser à vérifier le starter » produirait l'alerte
    « déclarée à faire, mais des fichiers existent » dès qu'un starter existe.
    """
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.ajouter_commentaire("p_conversion", "Penser à vérifier le starter.")

    contenu = {"p_conversion": ContenuPhase(sorties=[object()])}
    assert incoherences(etat, contenu, config) == []
    assert etat.phases_avec_statut() == []
    # Statut vide dans l'entrée : rien n'avait été déclaré.
    assert etat.commentaires("p_conversion")[0].statut == ""


def test_ancienne_note_presentee_en_tete(contexte):
    """Compatibilité : la note des versions 1.0/1.1 devient la première entrée."""
    etude, config = contexte
    _poser_fichier_etat(etude, config, {
        "format": FORMAT_ETAT,
        "phases": {"p_modele": {"statut": "fait", "date": "x", "note": "ancienne"}},
    })
    etat = lire_etat(etude, config)
    etat.ajouter_commentaire("p_modele", "nouvelle")

    historique = etat.commentaires("p_modele")
    assert [c.texte for c in historique] == ["ancienne", "nouvelle"]
    assert historique[0].anterieur is True
    assert historique[1].anterieur is False


def test_entree_abimee_ignoree_mais_conservee(contexte):
    """E7 : une entrée mal formée n'est pas affichée, mais survit à l'écriture."""
    etude, config = contexte
    _poser_fichier_etat(etude, config, {
        "format": FORMAT_ETAT,
        "phases": {"p_modele": {"commentaires": [
            "pas un objet",
            {"date": "x", "texte": ""},
            {"date": "2026-01-01T00:00:00", "texte": "valide"},
        ]}},
    })
    etat = lire_etat(etude, config)
    assert [c.texte for c in etat.commentaires("p_modele")] == ["valide"]

    etat.ajouter_commentaire("p_modele", "ajout")
    ecrire_etat(etat)
    brut = json.loads(chemin_etat(etude, config).read_text(encoding="utf-8"))
    liste = brut["phases"]["p_modele"]["commentaires"]
    assert liste[0] == "pas un objet"
    assert len(liste) == 4


def test_liste_de_commentaires_mal_formee_jamais_remplacee(contexte):
    """E7, cas limite : « commentaires » qui n'est pas une liste → ajout refusé."""
    etude, config = contexte
    _poser_fichier_etat(etude, config, {
        "format": FORMAT_ETAT,
        "commentaires_etude": "texte libre écrit à la main",
        "phases": {"p_modele": {"commentaires": {"oups": 1}}},
    })
    etat = lire_etat(etude, config)
    with pytest.raises(ErreurEtat):
        etat.ajouter_commentaire("p_modele", "essai")
    with pytest.raises(ErreurEtat):
        etat.ajouter_commentaire_etude("essai")
    assert etat.donnees["phases"]["p_modele"]["commentaires"] == {"oups": 1}
    assert etat.donnees["commentaires_etude"] == "texte libre écrit à la main"


def test_commentaires_etude(contexte):
    """Les notes de l'étude sont séparées de celles des phases."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.ajouter_commentaire_etude("Frottement 0,2 partout.")
    ecrire_etat(etat)

    relu = lire_etat(etude, config)
    assert [c.texte for c in relu.commentaires_etude()] == ["Frottement 0,2 partout."]
    assert relu.phases_declarees() == []


def test_commentaire_refuse_sur_fichier_abime(contexte):
    """E3 s'applique aussi aux commentaires : rien n'est écrit sur un fichier abîmé."""
    etude, config = contexte
    chemin = chemin_etat(etude, config)
    chemin.parent.mkdir(parents=True)
    chemin.write_text("{abîmé", encoding="utf-8")

    etat = lire_etat(etude, config)
    etat.ajouter_commentaire_etude("en mémoire seulement")
    with pytest.raises(ErreurEtat):
        ecrire_etat(etat)
    assert chemin.read_text(encoding="utf-8") == "{abîmé"


def test_marquer_aval_range_le_commentaire_sur_la_phase_de_depart(contexte):
    """Choix de conception : la raison est écrite une fois, là où l'on part."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_ccx", STATUT_FAIT)
    etat.definir("p_calcul", STATUT_FAIT)

    modifiees = marquer_aval_a_refaire(
        etat, "p_modele", config, commentaire="Épaisseur de plaque corrigée."
    )
    depart = etat.commentaires("p_modele")
    assert len(depart) == 1
    assert set(depart[0].aval) == set(modifiees) == {"p_ccx", "p_calcul"}
    assert etat.commentaires("p_ccx") == []
    assert etat.commentaires("p_calcul") == []


def test_marquer_aval_sans_effet_n_ecrit_pas_de_commentaire(contexte):
    """Cas limite : rien en aval n'était fait → pas d'entrée « aval » vide."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    modifiees = marquer_aval_a_refaire(etat, "p_modele", config, commentaire="raison")
    assert modifiees == []
    assert etat.commentaires("p_modele") == []


def test_phases_aval_faites_ne_modifie_rien(contexte):
    """La prévisualisation de ⟳ est une lecture pure."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_calcul", STATUT_FAIT)
    assert phases_aval_faites(etat, "p_conversion", config) == ["p_calcul"]
    assert etat.statut("p_calcul") == STATUT_FAIT


def test_une_version_1_1_conserve_les_commentaires(contexte):
    """Compatibilité descendante, simulée : ce qu'une v1.1 fait d'un bloc de phase.

    La v1.1 ne réécrit que statut, date et note dans le bloc existant. On
    rejoue ce comportement à la main et on vérifie que les commentaires
    survivent : c'est ce qui permet de ne pas changer FORMAT_ETAT.
    """
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.ajouter_commentaire("p_modele", "écrit par la v1.2")
    ecrire_etat(etat)

    brut = json.loads(chemin_etat(etude, config).read_text(encoding="utf-8"))
    bloc = brut["phases"]["p_modele"]
    bloc["statut"], bloc["date"] = "fait", "2026-01-01T00:00:00"  # geste v1.1
    bloc.setdefault("note", "")
    _poser_fichier_etat(etude, config, brut)

    relu = lire_etat(etude, config)
    assert relu.statut("p_modele") == STATUT_FAIT
    assert [c.texte for c in relu.commentaires("p_modele")] == ["écrit par la v1.2"]


# =============================================================================
# VERSION 1.3 — résumé (E10) et prochaine étape (E11)
# =============================================================================

def test_resume_d_une_etude_neuve(contexte):
    etude, config = contexte
    r = resume(lire_etat(etude, config), config)
    assert (r.faites, r.total, r.a_refaire, r.en_cours) == (0, 2, 0, 0)          # tronc et branche principale
    assert r.fraction == 0.0


def test_resume_compte_les_declarations(contexte):
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_FAIT)
    etat.definir("p_conversion", STATUT_A_REFAIRE)
    etat.definir("p_calcul", STATUT_EN_COURS)
    r = resume(etat, config)
    assert (r.faites, r.a_refaire, r.en_cours) == (1, 1, 1)
    assert r.fraction == pytest.approx(1 / 3)       # CalculiX n'est pas utilisée
    assert r.statuts == (STATUT_FAIT, STATUT_A_REFAIRE, STATUT_EN_COURS)
    assert r.etat == STATUT_A_REFAIRE


def test_resume_etude_terminee_sur_une_seule_branche(contexte):
    """E10 : l'autre branche n'empêche plus une étude d'être terminée."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    for phase in ("p_modele", "p_conversion", "p_calcul"):
        etat.definir(phase, STATUT_FAIT)
    r = resume(etat, config)
    assert (r.faites, r.total, r.etat) == (3, 3, STATUT_FAIT)
    # E11 : terminée, elle ne suggère pas l'autre branche.
    assert prochaine_phase(etat, {"p_ccx": ContenuPhase(entrees=[object()])}, config,
                           preference_branche="radioss") is None


def test_resume_premiere_phase_seule_ne_designe_pas_la_branche(contexte):
    """E10 : la première phase d'une branche ne compte que faute de mieux. Une
    phase à refaire dans une branche non comptée reste signalée."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_conversion", STATUT_A_REFAIRE)
    assert branches_utilisees(etat, config) == ["radioss"]
    etat.definir("p_ccx", STATUT_FAIT)                  # branche d'une seule phase
    assert branches_utilisees(etat, config) == ["calculix"]
    r = resume(etat, config)
    assert (r.faites, r.total, r.a_refaire) == (1, 2, 1)
    etat.definir("p_calcul", STATUT_FAIT)
    assert branches_utilisees(etat, config) == ["calculix", "radioss"]


def test_branche_preferee_pour_une_etude_neuve(contexte):
    etude, config = contexte
    assert branches_utilisees(lire_etat(etude, config), config, "radioss") == ["radioss"]


def test_prochaine_a_refaire_d_abord(contexte):
    """E11, règle 1 : une phase à refaire passe avant tout le reste."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_FAIT)
    etat.definir("p_calcul", STATUT_A_REFAIRE)
    contenu = {"p_ccx": ContenuPhase(entrees=[object()])}
    assert prochaine_phase(etat, contenu, config) == "p_calcul"


def test_prochaine_a_faire_avec_amont_fait_et_entrees(contexte):
    """E11, règle 2 : CalculiX a son modèle fait et un fichier d'entrée."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_FAIT)
    contenu = {"p_ccx": ContenuPhase(entrees=[object()])}
    assert prochaine_phase(etat, contenu, config) == "p_ccx"


def test_pas_de_suggestion_sans_entree(contexte):
    """Cas limite : amont fait mais aucun fichier d'entrée nulle part."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_FAIT)
    assert prochaine_phase(etat, {}, config) is None


def test_pas_de_suggestion_si_l_amont_n_est_pas_fait(contexte):
    """Le calcul RADIOSS a des entrées, mais sa conversion n'est pas faite."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_FAIT)
    contenu = {"p_calcul": ContenuPhase(entrees=[object()])}
    assert prochaine_phase(etat, contenu, config) is None


def test_pas_de_suggestion_pendant_un_traitement(contexte):
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_calcul", STATUT_A_REFAIRE)
    assert prochaine_phase(etat, {}, config, occupee=True) is None


def test_pas_de_suggestion_sur_un_etat_illisible(contexte):
    """E3 : écriture bloquée, donc rien à proposer."""
    etude, config = contexte
    _poser_fichier_etat(etude, config, {"format": 999, "phases": {}})
    etat = lire_etat(etude, config)
    assert not etat.lisible
    assert prochaine_phase(etat, {"p_ccx": ContenuPhase(entrees=[object()])}, config) is None


def test_une_phase_en_cours_n_est_jamais_suggeree(contexte):
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_EN_COURS)
    assert prochaine_phase(etat, {"p_modele": ContenuPhase(entrees=[object()])}, config) is None


def test_branche_principale_examinee_avant_les_autres(contexte):
    """E11 : avec OpenRADIOSS principale, sa conversion passe avant CalculiX,
    pourtant déclaré avant dans le .ini."""
    etude, config = contexte
    etat = lire_etat(etude, config)
    etat.definir("p_modele", STATUT_FAIT)
    contenu = {"p_ccx": ContenuPhase(entrees=[object()]),
               "p_conversion": ContenuPhase(entrees=[object()])}
    assert prochaine_phase(etat, contenu, config) == "p_ccx"   # sans préférence
    assert prochaine_phase(etat, contenu, config, preference_branche="radioss") == "p_conversion"
