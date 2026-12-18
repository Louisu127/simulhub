"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_deck.py
================================================================================

Ces tests construisent un catalogue minuscule à la main, sans toucher au disque
ni à une installation d'OpenRADIOSS, puis vérifient l'analyse de decks écrits
directement dans le test.

Ce qu'ils protègent en priorité :
  - D1, le texte n'est jamais modifié : c'est l'invariant qui empêche RadEdit
    de casser un calcul en silence ;
  - la règle des segments numériques (D6), sans laquelle un quart des cartes
    d'un deck réel reste non reconnu ;
  - le refus des homonymes d'une autre famille : /PROP/TYPE1 ne doit jamais
    être décrit par /INTER/TYPE1 ;
  - le refus d'apparier une ligne de nombres au gabarit de titre.
================================================================================
"""

from __future__ import annotations

from radcoeur.rad_cartes import Carte, Catalogue, Gabarit, analyser_format, nommer_champs
from radcoeur.rad_deck import (
    analyser_texte,
    apparier,
    chercher_carte,
    segments_du_mot_cle,
    Couverture,
)


# =============================================================================
# Fabrication d'un catalogue de test
# =============================================================================

def gabarit(format_brut: str, noms: list[str], commentaire: str = "") -> Gabarit:
    """Construit un gabarit comme le ferait rad_cartes, sans lire de fichier."""
    champs = analyser_format(format_brut)
    assert champs is not None, f"gabarit de test invalide : {format_brut}"
    return Gabarit(
        format=format_brut,
        champs=nommer_champs(champs, noms, commentaire),
        commentaire=commentaire,
    )


def catalogue_de_test() -> Catalogue:
    """Un catalogue minimal reproduisant les pièges rencontrés en vrai.

    On y trouve deux cartes homonymes dans des familles différentes
    (/PROP/TYPE1 et /INTER/TYPE1), une carte à titre libre, et une carte sans
    famille pour le cas des mots-clés d'un seul segment.
    """
    catalogue = Catalogue(version="test", racine=None)  # type: ignore[arg-type]

    cartes = [
        Carte(
            cle="PROP_TYPE1",
            alias=("TYPE1",),
            famille="PROP",
            chemin_relatif="PROP/type1.cfg",
            gabarits=(
                gabarit("%-100s", ["TITLE"]),
                gabarit("%20lg%20lg", ["Hm", "Hf"], "#                 Hm                  Hf"),
            ),
        ),
        Carte(
            cle="INTER_TYPE1",
            alias=("TYPE1",),
            famille="INTER",
            chemin_relatif="INTER/inter_type1.cfg",
            gabarits=(gabarit("%10d%10d", ["A", "B"]),),
        ),
        Carte(
            cle="MAT_ELASTO",
            alias=("LAW2", "PLAS_JOHNS"),
            famille="MAT",
            chemin_relatif="MAT/matl2.cfg",
            gabarits=(
                gabarit("%-100s", ["TITLE"]),
                gabarit("%20lg%20lg", ["E", "NU"], "#                  E                  Nu"),
            ),
        ),
        Carte(
            cle="NODE",
            alias=("NODE",),
            famille="NODE",
            chemin_relatif="NODE/node.cfg",
            gabarits=(gabarit("%10d%20lg", ["nodeid", "X"]),),
        ),
    ]
    for carte in cartes:
        catalogue.cartes[carte.cle] = carte
        for nom in carte.alias:
            catalogue._par_alias.setdefault(nom, carte)
            catalogue._par_famille.setdefault((carte.famille, nom), carte)
    return catalogue


# =============================================================================
# Découpage du mot-clé (D6)
# =============================================================================

def test_segments_ecartent_l_identifiant_numerique():
    assert segments_du_mot_cle("/MAT/LAW2/12") == ("MAT", "LAW2")


def test_segments_mot_cle_simple():
    assert segments_du_mot_cle("/NODE") == ("NODE",)


def test_segments_tolerent_les_espaces_de_fin():
    """Les decks écrits par HyperCrash complètent les lignes avec des espaces."""
    assert segments_du_mot_cle("/BCS/3   ") == ("BCS",)


def test_segments_identifiant_negatif():
    """Cas limite : /PRINT/-100 ; le -100 est une valeur, pas un sous-type."""
    assert segments_du_mot_cle("/PRINT/-100") == ("PRINT",)


def test_segments_mot_cle_entierement_numerique():
    """Cas limite : une ligne « /1 » ne laisse aucun segment exploitable."""
    assert segments_du_mot_cle("/1") == ()


# =============================================================================
# Recherche d'une carte
# =============================================================================

def test_chercher_carte_respecte_la_famille():
    """Le piège central : TYPE1 existe dans deux familles."""
    catalogue = catalogue_de_test()
    assert chercher_carte(catalogue, ("PROP", "TYPE1")).cle == "PROP_TYPE1"
    assert chercher_carte(catalogue, ("INTER", "TYPE1")).cle == "INTER_TYPE1"


def test_chercher_carte_refuse_une_homonyme_d_une_autre_famille():
    """Une famille connue qui ne contient pas le mot-clé : on ne se rabat pas.

    Retourner ici la carte d'une autre famille donnerait une description fausse
    sans le moindre message d'erreur.
    """
    catalogue = catalogue_de_test()
    assert chercher_carte(catalogue, ("MAT", "TYPE1")) is None


def test_chercher_carte_premier_segment_hors_famille():
    """/GRNOD/NODE : GRNOD n'est pas une famille, la recherche devient globale."""
    catalogue = catalogue_de_test()
    assert chercher_carte(catalogue, ("GRNOD", "NODE")).cle == "NODE"


def test_chercher_carte_inconnue():
    assert chercher_carte(catalogue_de_test(), ("INEXISTANT",)) is None


def test_chercher_carte_sans_segment():
    """Cas limite : mot-clé vide."""
    assert chercher_carte(catalogue_de_test(), ()) is None


# =============================================================================
# Appariement d'une ligne
# =============================================================================

def test_apparier_choisit_le_gabarit_qui_explique_le_plus_de_colonnes():
    catalogue = catalogue_de_test()
    carte = catalogue.cartes["MAT_ELASTO"]
    ligne = "              210000                 .29"
    resultat = apparier(ligne, carte.gabarits)
    assert resultat.gabarit.format == "%20lg%20lg"
    assert resultat.gabarit.champs[0].etiquette == "E"


def test_apparier_refuse_le_gabarit_de_titre_sur_une_ligne_de_nombres():
    """Un champ aligné à gauche commence en première colonne de sa tranche.

    Sans cette règle, « %-100s » apparie n'importe quelle ligne et l'éditeur
    annonce TITLE sur une ligne de données.
    """
    catalogue = catalogue_de_test()
    carte = catalogue.cartes["MAT_ELASTO"]
    resultat = apparier("              210000                 .29", carte.gabarits)
    assert resultat.gabarit.format != "%-100s"


def test_apparier_accepte_un_titre_en_premiere_colonne():
    catalogue = catalogue_de_test()
    carte = catalogue.cartes["MAT_ELASTO"]
    resultat = apparier("acier doux", carte.gabarits)
    assert resultat.gabarit.format == "%-100s"


def test_apparier_refuse_un_type_incompatible():
    """Une valeur non numérique dans une colonne entière élimine le gabarit."""
    carte = catalogue_de_test().cartes["NODE"]
    assert apparier("     abcde                 1.0", carte.gabarits) is None


def test_apparier_refuse_une_ligne_plus_longue_que_le_gabarit():
    """Cas limite : des caractères que le gabarit n'explique pas."""
    carte = catalogue_de_test().cartes["NODE"]
    assert apparier("x" * 200, carte.gabarits) is None


def test_apparier_ligne_vide():
    """Cas limite : une ligne blanche n'est appariée à rien."""
    carte = catalogue_de_test().cartes["NODE"]
    assert apparier("   ", carte.gabarits) is None


def test_apparier_colonnes_vides_admises():
    """Un champ non renseigné vaut sa valeur par défaut : il reste valide."""
    carte = catalogue_de_test().cartes["MAT_ELASTO"]
    resultat = apparier("              210000", carte.gabarits)
    assert resultat is not None
    assert resultat.gabarit.format == "%20lg%20lg"


def test_apparier_notation_fortran():
    """Les decks contiennent 1E30, 1.0D-3 et parfois 1.0-3 sans exposant marqué."""
    carte = catalogue_de_test().cartes["MAT_ELASTO"]
    for valeur in ("1E30", "1.0D-3", "1.0-3", ".29"):
        ligne = valeur.rjust(20)
        assert apparier(ligne, carte.gabarits) is not None, valeur


def test_apparier_sans_gabarit():
    """Cas limite : une carte reconnue mais non décrite (carte moteur)."""
    assert apparier("      1", ()) is None


# =============================================================================
# Analyse d'un deck
# =============================================================================

DECK = """#---1----|----2----|
/BEGIN
essai
/MAT/PLAS_JOHNS/1
acier
              210000                 .29
/INCONNU/XYZ
       12
"""


def test_analyser_texte_classe_les_lignes():
    deck = analyser_texte(DECK, catalogue_de_test())
    assert [l.genre for l in deck.lignes[:5]] == [
        "commentaire", "motcle", "donnees", "motcle", "donnees",
    ]


def test_analyser_texte_conserve_le_texte_exact():
    """D1 : l'invariant central. Aucune ligne n'est retouchée."""
    deck = analyser_texte(DECK, catalogue_de_test())
    assert "\n".join(l.texte for l in deck.lignes) == DECK.rstrip("\n")


def test_analyser_texte_numerote_a_partir_de_un():
    """D4 : les numéros correspondent à ceux qu'affiche un éditeur."""
    deck = analyser_texte(DECK, catalogue_de_test())
    assert deck.lignes[0].numero == 1
    assert deck.ligne(2).texte == "/BEGIN"


def test_analyser_texte_rattache_les_donnees_au_bloc():
    """D3 : découpage positionnel, tout appartient au dernier mot-clé vu."""
    deck = analyser_texte(DECK, catalogue_de_test())
    bloc = deck.bloc_de(6)          # la ligne « 210000  .29 »
    assert bloc.mot_cle == "/MAT/PLAS_JOHNS/1"
    assert bloc.lignes_donnees == [5, 6]


def test_analyser_texte_carte_inconnue_pas_d_appariement():
    """D2 : sans carte, aucune description n'est proposée."""
    deck = analyser_texte(DECK, catalogue_de_test())
    bloc = deck.bloc_de(8)
    assert bloc.reconnu is False
    assert deck.ligne(8).appariement is None


def test_analyser_texte_donnees_avant_tout_mot_cle():
    """Cas limite : un fichier qui commence par des données orphelines."""
    deck = analyser_texte("      1.0\n/NODE\n", catalogue_de_test())
    assert deck.ligne(1).bloc == -1
    assert deck.bloc_de(1) is None


def test_analyser_texte_vide():
    """Cas limite : fichier vide."""
    deck = analyser_texte("", catalogue_de_test())
    assert deck.lignes == [] and deck.blocs == []


def test_analyser_texte_ligne_hors_fichier():
    deck = analyser_texte(DECK, catalogue_de_test())
    assert deck.ligne(9999) is None
    assert deck.ligne(0) is None


# =============================================================================
# Couverture
# =============================================================================

def test_couverture_compte_reconnus_et_inconnus():
    couverture = Couverture()
    couverture.ajouter(analyser_texte(DECK, catalogue_de_test()))
    assert couverture.fichiers == 1
    assert couverture.mots_cles == 3            # /BEGIN, /MAT/..., /INCONNU/XYZ
    assert couverture.mots_cles_reconnus == 1   # seul /MAT est dans ce catalogue
    assert "INCONNU/XYZ" in couverture.inconnus


def test_couverture_sans_donnees_ne_divise_pas_par_zero():
    """Cas limite : un rapport sur un deck vide doit rester affichable."""
    couverture = Couverture()
    couverture.ajouter(analyser_texte("", catalogue_de_test()))
    assert "0.0 %" in couverture.resume()


# =============================================================================
# Délimitation des blocs et regroupement (pour le repli et le plan)
# =============================================================================

DECK_FAMILLES = """/NODE
       1               0.               0.               0.
       2               1.               0.               0.
/MAT/PLAS_JOHNS/1
acier
/PROP/TYPE1/1
epaisseur
# commentaire de fin
/MAT/PLAS_JOHNS/2
inox
"""


def test_bloc_connait_sa_derniere_ligne():
    """Le repli de l'interface a besoin de la plage complète d'un bloc."""
    deck = analyser_texte(DECK_FAMILLES, catalogue_de_test())
    assert deck.blocs[0].numero_ligne == 1
    assert deck.blocs[0].derniere_ligne == 3      # /NODE + ses deux nœuds


def test_derniere_ligne_englobe_commentaires_et_lignes_vides():
    """D3 : tout ce qui suit un mot-clé lui appartient, commentaires compris.

    Sans cela, un repli laisserait des lignes orphelines visibles au milieu de
    rien.
    """
    deck = analyser_texte(DECK_FAMILLES, catalogue_de_test())
    prop = deck.blocs[2]                          # /PROP/TYPE1/1
    assert prop.derniere_ligne == 8               # inclut « # commentaire de fin »


def test_dernier_bloc_ferme_sur_la_fin_du_fichier():
    """Cas limite : le dernier bloc n'a pas de successeur pour le délimiter."""
    deck = analyser_texte(DECK_FAMILLES, catalogue_de_test())
    assert deck.blocs[-1].derniere_ligne == len(deck.lignes)


def test_nombre_de_lignes_du_bloc():
    """Sert à décider quels blocs replier d'office."""
    deck = analyser_texte(DECK_FAMILLES, catalogue_de_test())
    assert deck.blocs[0].nombre_de_lignes == 2    # deux nœuds


def test_regrouper_par_famille_conserve_l_ordre_d_apparition():
    """Un tri alphabétique ferait perdre la structure du fichier tel qu'écrit."""
    from radcoeur.rad_deck import regrouper_par_famille

    groupes = regrouper_par_famille(analyser_texte(DECK_FAMILLES, catalogue_de_test()))
    assert [famille for famille, _ in groupes] == ["NODE", "MAT", "PROP"]


def test_regrouper_rassemble_les_blocs_disjoints():
    """Les deux /MAT sont séparés par un /PROP mais tombent dans le même groupe."""
    from radcoeur.rad_deck import regrouper_par_famille

    groupes = dict(regrouper_par_famille(analyser_texte(DECK_FAMILLES, catalogue_de_test())))
    assert len(groupes["MAT"]) == 2


def test_famille_d_un_mot_cle_inconnu():
    """Cas limite : sans carte au catalogue, on se rabat sur le premier segment."""
    from radcoeur.rad_deck import regrouper_par_famille

    groupes = dict(regrouper_par_famille(
        analyser_texte("/INCONNU/XYZ\n       1\n", catalogue_de_test())
    ))
    assert "INCONNU" in groupes


def test_regrouper_deck_vide():
    """Cas limite."""
    from radcoeur.rad_deck import regrouper_par_famille

    assert regrouper_par_famille(analyser_texte("", catalogue_de_test())) == []


# =============================================================================
# Analyse rapide (gros fichiers)
# =============================================================================

def test_analyse_rapide_donne_les_memes_blocs():
    """Le plan et le repli doivent rester identiques en mode rapide.

    C'est tout l'intérêt du mode : sur un gros deck, ce sont le plan et le repli
    qui servent le plus, et ils ne coûtent presque rien.
    """
    catalogue = catalogue_de_test()
    complet = analyser_texte(DECK_FAMILLES, catalogue)
    rapide = analyser_texte(DECK_FAMILLES, catalogue, apparier_les_lignes=False)
    assert [b.mot_cle for b in rapide.blocs] == [b.mot_cle for b in complet.blocs]
    assert [b.derniere_ligne for b in rapide.blocs] == [
        b.derniere_ligne for b in complet.blocs
    ]
    assert [b.reconnu for b in rapide.blocs] == [b.reconnu for b in complet.blocs]


def test_analyse_rapide_n_apparie_aucune_ligne():
    """Sans appariement, l'interface doit retomber sur la règle à pas fixe."""
    deck = analyser_texte(DECK_FAMILLES, catalogue_de_test(), apparier_les_lignes=False)
    assert all(l.appariement is None for l in deck.lignes)


def test_analyse_rapide_classe_quand_meme_les_lignes():
    """Le genre de chaque ligne reste renseigné : la coloration en dépend."""
    deck = analyser_texte(DECK_FAMILLES, catalogue_de_test(), apparier_les_lignes=False)
    assert [l.genre for l in deck.lignes[:3]] == ["motcle", "donnees", "donnees"]
