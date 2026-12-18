"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_cartes.py
================================================================================

Chaque test construit sa propre arborescence de `.cfg` dans un dossier
temporaire. Aucun test ne dépend d'une installation d'OpenRADIOSS, de l'ordre
d'exécution, ni de la machine.

Les fragments de `.cfg` utilisés ici sont écrits à la main mais reproduisent
fidèlement la syntaxe réelle relevée dans le dépôt OpenRADIOSS. Si un jour le
format change, ce sont ces fragments qu'il faudra mettre à jour en premier.

Ce que ces tests protègent en priorité :
  - la chaîne de versions, qui ne doit jamais être triée (C2) ;
  - la remontée de version pour retrouver un fichier (C3) ;
  - le choix du bloc FORMAT (C4) ;
  - le refus des gabarits non positionnables (C6) ;
  - la résolution des SUBOBJECT, sans laquelle les lois matériau sont muettes ;
  - les listes libres d'identifiants (C11, 0.5), dont dépend la composition
    des surfaces de la bibliothèque de contacts.
================================================================================
"""

from __future__ import annotations

# Version de ce fichier de tests : celle du module qu'il protège.
__version__ = "0.6"  # 0.6 (2026-12-18) : imports vers radcoeur, chantier R

import pytest

from radcoeur.rad_cartes import (
    ErreurCartes,
    analyser_format,
    charger_catalogue,
    choisir_bloc_format,
    extraire_gabarits,
    nommer_champs,
    resoudre_fichier,
)

# Chaîne de versions réduite, dans un ordre volontairement NON alphabétique et
# NON numérique : c'est exactement le cas que l'invariant C2 protège.
CHAINE = ["radioss41", "radioss110", "radioss2024", "radioss2026"]


# =============================================================================
# Fabrication d'une arborescence de test
# =============================================================================

def ecrire(racine, chemin: str, contenu: str):
    """Crée un fichier et les dossiers manquants. Retourne son chemin."""
    cible = racine / chemin
    cible.parent.mkdir(parents=True, exist_ok=True)
    cible.write_text(contenu, encoding="utf-8")
    return cible


INDEX_MINIMAL = """
HIERARCHY {
    KEYWORD    = NODE;
    TITLE      = "NODE";
    FILE       = "NODE/node.cfg";
    USER_NAMES = (NODE);
}
HIERARCHY {
    KEYWORD    = MAT_ELASTO;
    TITLE      = "law 2 mats";
    FILE       = "MAT/matl2.cfg";
    USER_NAMES = (LAW2,PLAS_JOHNS);
}
"""

CFG_NODE = """
ATTRIBUTES(COMMON) { }
FORMAT(radioss41) {
    COMMENT("#   NODID                   X                   Y                   Z");
    CARD("%10d%20lg%20lg%20lg",nodeid,X,Y,Z);
}
"""


# =============================================================================
# Analyse d'un gabarit
# =============================================================================

def test_analyser_format_positions():
    """Les champs se suivent sans trou, aux bonnes largeurs."""
    champs = analyser_format("%20lg%10d%8s")
    assert [(c.debut, c.largeur, c.type) for c in champs] == [
        (0, 20, "reel"),
        (20, 10, "entier"),
        (30, 8, "texte"),
    ]


def test_analyser_format_largeur_negative_signifie_aligne_a_gauche():
    """Une largeur négative garde sa largeur absolue et marque l'alignement."""
    (champ,) = analyser_format("%-100s")
    assert champ.largeur == 100
    assert champ.a_gauche is True


def test_analyser_format_refuse_largeur_absente():
    """C6 : « %d » est un format libre, impossible à positionner en colonnes."""
    assert analyser_format("%d%10d") is None


def test_analyser_format_refuse_type_inconnu():
    """C6 : un type non répertorié fait rejeter le gabarit entier."""
    assert analyser_format("%10zz") is None


def test_analyser_format_refuse_texte_litteral_entre_champs():
    """Un séparateur littéral décalerait toutes les positions calculées."""
    assert analyser_format("%10d/%10d") is None


def test_analyser_format_compte_les_espaces_litteraux():
    """C6 (0.3) : des espaces entre deux champs sont des colonnes vides.

    Gabarit réel de /FAIL/BIQUAD en radioss2018 à 2025. Avant la correction,
    FCT_IDEL était placé en colonne 60 au lieu de 70, sans aucun message : la
    règle de colonnes et l'insertion de cartes étaient fausses sur 264
    gabarits du catalogue radioss2026.
    """
    champs = analyser_format("%20lg%10d%10d%20lg          %10d%20lg")
    assert [c.debut for c in champs] == [0, 20, 30, 40, 70, 80]
    assert champs[-1].fin == 100


def test_analyser_format_espaces_de_fin_sans_effet():
    """Cas limite : des espaces après le dernier champ ne créent rien."""
    champs = analyser_format("%10d%10d   ")
    assert [c.debut for c in champs] == [0, 10]


def test_analyser_format_refuse_litteral_apres_le_dernier_champ():
    """Un caractère non blanc en fin de gabarit le rend inutilisable (C6)."""
    assert analyser_format("%10d;") is None


def test_analyser_format_vide():
    """Cas limite : un gabarit sans aucun champ n'est pas exploitable."""
    assert analyser_format("") is None


# =============================================================================
# Étiquettes issues du COMMENT
# =============================================================================

def test_nommer_champs_lit_les_etiquettes_dans_le_commentaire():
    """Le COMMENT est aligné sur les mêmes colonnes que le CARD."""
    champs = analyser_format("%20lg%20lg")
    commentaire = "#                  E                  Nu"
    nommes = nommer_champs(champs, ["MAT_E", "MAT_NU"], commentaire)
    assert [c.etiquette for c in nommes] == ["E", "Nu"]
    assert [c.nom for c in nommes] == ["MAT_E", "MAT_NU"]


def test_nommer_champs_sans_commentaire():
    """Sans COMMENT, on garde les noms internes et des étiquettes vides."""
    champs = analyser_format("%10d")
    (nomme,) = nommer_champs(champs, ["nodeid"], "")
    assert nomme.nom == "nodeid"
    assert nomme.etiquette == ""


def test_nommer_champs_liste_de_noms_trop_courte():
    """Cas limite : un .cfg mal formé ne doit pas décaler la correspondance."""
    champs = analyser_format("%10d%10d%10d")
    nommes = nommer_champs(champs, ["a"], "")
    assert [c.nom for c in nommes] == ["a", "", ""]


# =============================================================================
# Choix du bloc FORMAT (C4)
# =============================================================================

def test_choisir_bloc_format_prend_le_plus_recent_utilisable():
    texte = """
    FORMAT(radioss41)   { CARD("%10d",a); }
    FORMAT(radioss110)  { CARD("%20lg",b); }
    FORMAT(radioss2026) { CARD("%8s",c); }
    """
    version, corps = choisir_bloc_format(texte, ["radioss41", "radioss110"])
    assert version == "radioss110"
    assert "%20lg" in corps


def test_choisir_bloc_format_ignore_les_versions_posterieures():
    """Cas limite : le fichier ne décrit qu'une version plus récente que la cible."""
    texte = 'FORMAT(radioss2026) { CARD("%10d",a); }'
    assert choisir_bloc_format(texte, ["radioss41", "radioss110"]) is None


def test_choisir_bloc_format_supporte_les_accolades_imbriquees():
    """L'extraction se fait par comptage, les conditions contiennent des blocs."""
    texte = """
    FORMAT(radioss41) {
        if (X == 1) { CARD("%10d",a); }
        else        { CARD("%20lg",b); }
    }
    """
    _, corps = choisir_bloc_format(texte, ["radioss41"])
    assert "%10d" in corps and "%20lg" in corps


# =============================================================================
# Extraction des gabarits (C5, C6)
# =============================================================================

def test_extraire_gabarits_associe_chaque_commentaire_a_son_card():
    corps = """
        COMMENT("#              RHO_I");
        CARD("%20lg",MAT_RHO);
        COMMENT("#                  E                  Nu");
        CARD("%20lg%20lg",MAT_E,MAT_NU);
    """
    gabarits, renvois, complete, motif = extraire_gabarits(corps)
    assert complete is True and motif == "" and renvois == ()
    assert [g.format for g in gabarits] == ["%20lg", "%20lg%20lg"]
    assert gabarits[1].champs[1].etiquette == "Nu"


def test_extraire_gabarits_collecte_toutes_les_branches():
    """C5 : les conditions ne sont pas interprétées, les deux CARD sont gardés."""
    corps = """
        if (OPT != 0) { CARD("%20lg%20lg",a,b); }
        else          { CARD("%20lg",a); }
    """
    gabarits, _, complete, motif = extraire_gabarits(corps)
    assert len(gabarits) == 2
    assert complete is False
    assert "conditionnelle" in motif


def test_extraire_gabarits_signale_un_card_rejete():
    """C6 : un CARD non positionnable est écarté et la carte marquée incomplète."""
    corps = 'CARD("%d",a); CARD("%10d",b);'
    gabarits, _, complete, motif = extraire_gabarits(corps)
    assert [g.format for g in gabarits] == ["%10d"]
    assert complete is False
    assert "format libre" in motif


def test_extraire_gabarits_repere_les_sous_objets():
    corps = "SUBOBJECTS(SUBGRP_PLAS_JOHNS,/SUBOBJECT/MATL2_PLAS_JOHNS);"
    _, renvois, _, _ = extraire_gabarits(corps)
    assert renvois == ("MATL2_PLAS_JOHNS",)


# =============================================================================
# Résolution par remontée de version (C3)
# =============================================================================

def test_resoudre_fichier_prend_la_version_la_plus_recente(tmp_path):
    ecrire(tmp_path, "radioss41/NODE/node.cfg", "ancien")
    ecrire(tmp_path, "radioss2024/NODE/node.cfg", "recent")
    chemin, version = resoudre_fichier(tmp_path, "NODE/node.cfg", CHAINE)
    assert version == "radioss2024"
    assert chemin.read_text() == "recent"


def test_resoudre_fichier_remonte_jusqu_a_la_plus_ancienne(tmp_path):
    """Cas réel : /NODE n'est défini que dans radioss41, jamais redéfini depuis."""
    ecrire(tmp_path, "radioss41/NODE/node.cfg", "ancien")
    chemin, version = resoudre_fichier(tmp_path, "NODE/node.cfg", CHAINE)
    assert version == "radioss41"


def test_resoudre_fichier_absent(tmp_path):
    """Cas limite : rien nulle part, on retourne None sans lever d'exception."""
    assert resoudre_fichier(tmp_path, "MAT/inexistant.cfg", CHAINE) is None


def test_resoudre_fichier_ignore_les_versions_hors_chaine(tmp_path):
    """C2 : une version absente de la chaîne déclarée n'est jamais consultée."""
    ecrire(tmp_path, "radioss2612/NODE/node.cfg", "hors chaine")
    assert resoudre_fichier(tmp_path, "NODE/node.cfg", CHAINE) is None


# =============================================================================
# Chargement du catalogue
# =============================================================================

def test_charger_catalogue_nominal(tmp_path):
    ecrire(tmp_path, "radioss2026/data_hierarchy.cfg", INDEX_MINIMAL)
    ecrire(tmp_path, "radioss41/NODE/node.cfg", CFG_NODE)
    ecrire(tmp_path, "radioss41/MAT/matl2.cfg",
           'FORMAT(radioss41) { COMMENT("#              RHO_I"); CARD("%20lg",RHO); }')

    catalogue = charger_catalogue(tmp_path, "radioss2026", CHAINE)

    node = catalogue.par_alias("NODE")
    assert node is not None
    assert node.version_fichier == "radioss41"
    assert node.gabarits[0].champs[0].etiquette == "NODID"
    # Les deux alias mènent à la même carte.
    assert catalogue.par_alias("LAW2") is catalogue.par_alias("PLAS_JOHNS")


def test_charger_catalogue_recherche_insensible_a_la_casse(tmp_path):
    ecrire(tmp_path, "radioss2026/data_hierarchy.cfg", INDEX_MINIMAL)
    ecrire(tmp_path, "radioss41/NODE/node.cfg", CFG_NODE)
    catalogue = charger_catalogue(tmp_path, "radioss2026", CHAINE)
    assert catalogue.par_alias(" node ") is catalogue.par_alias("NODE")


def test_charger_catalogue_famille_deduite_du_chemin(tmp_path):
    ecrire(tmp_path, "radioss2026/data_hierarchy.cfg", INDEX_MINIMAL)
    ecrire(tmp_path, "radioss41/MAT/matl2.cfg", 'FORMAT(radioss41) { CARD("%20lg",a); }')
    catalogue = charger_catalogue(tmp_path, "radioss2026", CHAINE)
    assert catalogue.par_famille_et_alias("MAT", "LAW2") is not None
    # La même carte n'est PAS accessible depuis une autre famille : c'est ce qui
    # empêche /PROP/TYPE1 d'être décrit par /INTER/TYPE1.
    assert catalogue.par_famille_et_alias("PROP", "LAW2") is None


def test_charger_catalogue_fichier_manquant_marque_la_carte(tmp_path):
    """Cas limite : l'index cite un fichier absent. Pas d'exception, une trace."""
    ecrire(tmp_path, "radioss2026/data_hierarchy.cfg", INDEX_MINIMAL)
    catalogue = charger_catalogue(tmp_path, "radioss2026", CHAINE)
    node = catalogue.par_alias("NODE")
    assert node.complete is False
    assert node.decrite is False
    assert "introuvable" in node.motif_incomplet


def test_charger_catalogue_version_inconnue(tmp_path):
    ecrire(tmp_path, "radioss2026/data_hierarchy.cfg", INDEX_MINIMAL)
    with pytest.raises(ErreurCartes, match="absente de la chaîne"):
        charger_catalogue(tmp_path, "radioss9999", CHAINE)


def test_charger_catalogue_racine_absente(tmp_path):
    with pytest.raises(ErreurCartes, match="introuvable"):
        charger_catalogue(tmp_path / "nulle_part", "radioss2026", CHAINE)


def test_charger_catalogue_index_absent(tmp_path):
    """Cas limite : le dossier de version existe mais sans data_hierarchy.cfg."""
    (tmp_path / "radioss2026").mkdir()
    with pytest.raises(ErreurCartes, match="Index introuvable"):
        charger_catalogue(tmp_path, "radioss2026", CHAINE)


# =============================================================================
# Sous-objets
# =============================================================================

INDEX_SOUS_OBJET = """
HIERARCHY {
    KEYWORD    = MAT_ELASTO;
    FILE       = "MAT/matl2.cfg";
    USER_NAMES = (LAW2);
}
HIERARCHY {
    KEYWORD    = MATL2_JOHNS;
    FILE       = "MAT/matl2_johns.cfg";
    USER_NAMES = (MATL2_PLAS_JOHNS);
}
"""


def test_sous_objet_recopie_les_gabarits_de_la_cible(tmp_path):
    """Sans cette résolution, /MAT/LAW2 n'aurait que sa ligne de titre."""
    ecrire(tmp_path, "radioss2026/data_hierarchy.cfg", INDEX_SOUS_OBJET)
    ecrire(tmp_path, "radioss41/MAT/matl2.cfg", """
        FORMAT(radioss41) {
            CARD("%-100s",TITLE);
            SUBOBJECTS(SUBGRP_PLAS_JOHNS,/SUBOBJECT/MATL2_PLAS_JOHNS);
        }
    """)
    ecrire(tmp_path, "radioss41/MAT/matl2_johns.cfg", """
        FORMAT(radioss41) {
            COMMENT("#                  E                  Nu");
            CARD("%20lg%20lg",MAT_E,MAT_NU);
        }
    """)
    catalogue = charger_catalogue(tmp_path, "radioss2026", CHAINE)
    formats = [g.format for g in catalogue.par_alias("LAW2").gabarits]
    assert "%-100s" in formats
    assert "%20lg%20lg" in formats


def test_sous_objet_cyclique_ne_boucle_pas(tmp_path):
    """Cas limite : deux cartes qui se renvoient l'une à l'autre."""
    ecrire(tmp_path, "radioss2026/data_hierarchy.cfg", INDEX_SOUS_OBJET)
    ecrire(tmp_path, "radioss41/MAT/matl2.cfg", """
        FORMAT(radioss41) { SUBOBJECTS(A,/SUBOBJECT/MATL2_PLAS_JOHNS); }
    """)
    ecrire(tmp_path, "radioss41/MAT/matl2_johns.cfg", """
        FORMAT(radioss41) { SUBOBJECTS(B,/SUBOBJECT/LAW2); }
    """)
    catalogue = charger_catalogue(tmp_path, "radioss2026", CHAINE)   # ne doit pas boucler
    assert catalogue.par_alias("LAW2") is not None


def test_sous_objet_vers_une_carte_inconnue_est_ignore(tmp_path):
    """Cas limite : renvoi vers un nom absent de l'index."""
    ecrire(tmp_path, "radioss2026/data_hierarchy.cfg", INDEX_SOUS_OBJET)
    ecrire(tmp_path, "radioss41/MAT/matl2.cfg", """
        FORMAT(radioss41) {
            CARD("%-100s",TITLE);
            SUBOBJECTS(A,/SUBOBJECT/JAMAIS_DEFINI);
        }
    """)
    ecrire(tmp_path, "radioss41/MAT/matl2_johns.cfg", 'FORMAT(radioss41) { CARD("%10d",x); }')
    catalogue = charger_catalogue(tmp_path, "radioss2026", CHAINE)
    assert [g.format for g in catalogue.par_alias("LAW2").gabarits] == ["%-100s"]


# =============================================================================
# Cartes du moteur (C8)
# =============================================================================

def test_cartes_moteur_declarees_a_la_main(tmp_path):
    """Les cartes du fichier moteur n'ont pas de .cfg : on les déclare."""
    ecrire(tmp_path, "radioss2026/data_hierarchy.cfg", INDEX_MINIMAL)
    ecrire(tmp_path, "radioss41/NODE/node.cfg", CFG_NODE)
    catalogue = charger_catalogue(
        tmp_path, "radioss2026", CHAINE, cartes_moteur={"RUN": ["RUN"], "END": ["END"]}
    )
    fin = catalogue.par_alias("END")
    assert fin is not None
    assert fin.decrite is False        # reconnue, mais sans mise en page
    assert fin.complete is False


def test_carte_moteur_ne_masque_pas_une_carte_du_catalogue(tmp_path):
    """Cas limite : un mot-clé déclaré à la main qui existe déjà dans l'index."""
    ecrire(tmp_path, "radioss2026/data_hierarchy.cfg", INDEX_MINIMAL)
    ecrire(tmp_path, "radioss41/NODE/node.cfg", CFG_NODE)
    catalogue = charger_catalogue(
        tmp_path, "radioss2026", CHAINE, cartes_moteur={"NODE": ["NODE"]}
    )
    assert catalogue.par_alias("NODE").decrite is True


# =============================================================================
# 0.4 — listes de cellules (C10)
# =============================================================================

from radcoeur.rad_cartes import extraire_listes                     # noqa: E402

# Bloc FORMAT réel de /MAT/PLAS_TAB (LAW36), réduit à ce qui nous intéresse.
FORMAT_LAW36 = '''
    COMMENT("#  N_funct  F_smooth              C_hard");
    CARD("%10d%10d%20lg",NFUNC,Fsmooth,MAT_HARD);
    if(NFUNC>0) {
        COMMENT("# func_ID1  func_ID2  func_ID3  func_ID4  func_ID5");
        CELL_LIST(NFUNC,"%10d",FUN_LOAD,50);
        COMMENT("#           Fscale_1            Fscale_2");
        CELL_LIST(NFUNC,"%20lg",SCALE_LOAD,100);
        COMMENT("#          Eps_dot_1           Eps_dot_2");
        CELL_LIST(NFUNC,"%20lg",STRAINRATE_LOAD,100);
    }
'''


def test_extraire_listes_de_law36():
    """Les trois listes de LAW36, avec leur compteur et leur commentaire."""
    listes = extraire_listes(FORMAT_LAW36)
    assert [l.nom for l in listes] == ["FUN_LOAD", "SCALE_LOAD", "STRAINRATE_LOAD"]
    assert all(l.compteur == "NFUNC" for l in listes)
    assert listes[0].champ.largeur == 10 and listes[0].champ.type == "entier"
    assert listes[1].champ.largeur == 20 and listes[1].champ.type == "reel"
    assert listes[0].commentaire.startswith("# func_ID1")


def test_nombre_de_cellules_par_ligne():
    """50 colonnes pour des cellules de 10, 100 pour des cellules de 20 : cinq."""
    listes = extraire_listes(FORMAT_LAW36)
    assert [l.par_ligne for l in listes] == [5, 5, 5]


def test_largeur_de_ligne_absente_vaut_cent_colonnes():
    listes = extraire_listes('CELL_LIST(N,"%20lg",X);')
    assert listes[0].largeur_ligne == 100 and listes[0].par_ligne == 5


def test_cellule_plus_large_que_la_ligne_donne_une_par_ligne():
    """Cas limite : une cellule qui dépasse la largeur annoncée."""
    listes = extraire_listes('CELL_LIST(N,"%100lg",X,20);')
    assert listes[0].par_ligne == 1


def test_free_cell_list_ignoree():
    """FREE_CELL_LIST n'a pas de largeur : non positionnable, donc écartée (C6)."""
    assert extraire_listes('FREE_CELL_LIST(N,"%d",X,50);') == ()


def test_liste_sans_commentaire():
    listes = extraire_listes('CARD("%10d",A);\nCELL_LIST(N,"%10d",X,50);')
    assert listes[0].commentaire == ""


def test_listes_portees_par_le_catalogue(tmp_path):
    """Chemin complet : un .cfg avec CELL_LIST donne une Carte avec ses listes."""
    ecrire(tmp_path, "radioss2026/MAT/matl_tab.cfg", """
ATTRIBUTES(COMMON) { NFUNC = VALUE(INT,"n"); }
FORMAT(radioss2026) {
    HEADER("/MAT/TABULEE/%d",_ID_);
    COMMENT("#   N_funct");
    CARD("%10d",NFUNC);
    COMMENT("# func_ID1  func_ID2");
    CELL_LIST(NFUNC,"%10d",FUN_LOAD,50);
}
""")
    ecrire(tmp_path, "radioss2026/data_hierarchy.cfg", """
HIERARCHY {
    KEYWORD    = MAT_TAB;
    TITLE      = "loi tabulee";
    FILE       = "MAT/matl_tab.cfg";
    USER_NAMES = (TABULEE);
}
""")
    catalogue = charger_catalogue(tmp_path, "radioss2026", CHAINE)
    carte = catalogue.par_famille_et_alias("MAT", "TABULEE")
    assert [l.nom for l in carte.listes] == ["FUN_LOAD"]
    assert carte.listes[0].compteur == "NFUNC" and carte.listes[0].par_ligne == 5


# =============================================================================
# 0.5 — listes libres d'identifiants (C11)
# =============================================================================

# Bloc FORMAT réel de /SURF/PART/EXT (SETS/surf_ext.cfg, radioss51), réduit :
# les branches ASSIGN ne décrivent aucune colonne.
FORMAT_SURF_EXT = '''
    HEADER("/SURF/%-s/EXT/%d",set_Type,_ID_);
    CARD("%-100s", TITLE);
    if(set_Type== "PART" )
    {
        ASSIGN(ids_type, /COMPONENT, IMPORT);
    }
    FREE_OBJECT_LIST("%10d",ids,negativeIds);
    ASSIGN(negativeIds_type, ids_type, IMPORT);
'''


def test_free_object_list_decrite():
    """C11 : la liste des pièces d'une surface, sans compteur, dix par ligne."""
    listes = extraire_listes(FORMAT_SURF_EXT)
    assert [l.nom for l in listes] == ["ids"]
    liste = listes[0]
    assert liste.compteur == ""
    assert liste.champ.type == "entier" and liste.champ.largeur == 10
    assert liste.largeur_ligne == 100 and liste.par_ligne == 10


def test_free_object_list_largeur_explicite():
    """Forme ancienne (radioss41) : huit colonnes, largeur de ligne 80."""
    listes = extraire_listes('FREE_OBJECT_LIST("%8d",ids,negativeIds,80);')
    assert listes[0].largeur_ligne == 80 and listes[0].par_ligne == 10


def test_free_object_list_sans_second_nom():
    """Cas relevé dans le dépôt : FREE_OBJECT_LIST("%10d",ids) seul."""
    listes = extraire_listes('FREE_OBJECT_LIST("%10d",ids);')
    assert [l.nom for l in listes] == ["ids"]


def test_free_object_list_citee_deux_fois_retenue_une_fois():
    """Cas limite : même liste dans deux branches d'un bloc conditionnel.

    /SURF/PART la cite dans plusieurs branches. Deux listes « ids » laisseraient
    l'appelant choisir au hasard celle qu'il remplit.
    """
    corps = (
        'if(A==1) { FREE_OBJECT_LIST("%10d",ids,negativeIds); }\n'
        'else { FREE_OBJECT_LIST("%10d",ids,negativeIds); }'
    )
    assert len(extraire_listes(corps)) == 1


def test_free_object_list_format_libre_ignoree():
    """Une liste libre sans largeur de cellule n'est pas positionnable (C6)."""
    assert extraire_listes('FREE_OBJECT_LIST("%d",ids);') == ()


def test_cell_list_inchangee_par_c11():
    """Les listes de LAW36 restent décrites exactement comme en 0.4."""
    listes = extraire_listes(FORMAT_LAW36 + FORMAT_SURF_EXT)
    assert [l.nom for l in listes] == ["FUN_LOAD", "SCALE_LOAD", "STRAINRATE_LOAD", "ids"]
    assert [l.compteur for l in listes] == ["NFUNC", "NFUNC", "NFUNC", ""]
