# SimulHub — Étude exemple « Etude 1 » (projet « Exemple SimulHub »)

**Version de ce fichier : 3.0 (2026-12-25 : étude retirée, document d'archive ; 2.0 : 2026-12-17 : nouvelle étude exemple, bille en caoutchouc, qui remplace « Impact SIR-X » ; 1.2 : racine déclarée, source des courbes corrigée ; 1.1 : animation convertie non distribuée ; 1.0 : création)**

> **Étude retirée du dépôt et de l'installeur le 2026-12-25** (choix de Louis) :
> les études livrées sont celles de [démonstration](../demonstrations.md). Les
> deux decks utilisés par les tests sont dans `jeux_essai/bille/` ; le reste
> est dans l'historique git. Le texte ci-dessous est celui de l'époque.

Étude complète et non confidentielle fournie par Louis le 2026-12-17. Elle
remplace l'étude « Impact SIR-X » (2026-12-16), plus lourde : celle-ci est un
modèle léger dont Louis a suivi la production de bout en bout dans SimulHub,
de la géométrie à l'exploitation. Elle sert à deux choses :

1. **Démonstration** : un utilisateur qui clone le dépôt a une vraie étude
   OpenRADIOSS à parcourir dans SimulHub (pipeline, statuts, courbes ; la vue
   3D demande de régénérer l'animation, voir plus bas).
2. **Jeu d'essai** : les tests vérifient que chaque fichier réel tombe dans la
   bonne étape avec le `.ini` livré, et que le modèle de courbes se trace.

## Le calcul

Impact d'une bille sur un mur. Deck généré par inp2rad depuis PrePoMax 3.0,
unités Mg / mm / s. Matériaux : bille en polyuréthane 60 Shore A
(`/MAT/OGDEN`), mur en acier S235 (`/MAT/ELAST`). Tétraèdres à 10 nœuds,
10 571 nœuds. Vitesse initiale `/INIVEL/TRA`, mur tenu par un `/RBODY`
(nœud principal 18333), contact `/INTER/TYPE25`. Temps final 0,5 ms,
4 448 cycles, 92 s sur 12 threads. OpenRadioss Windows 64 bits, double
précision, deck au millésime 2025.

## Où sont les fichiers

Le dépôt suit le modèle positionnel (I3) : `exemples/` est une **racine**,
`Exemple SimulHub` un **projet**, `Etude 1` une **étude**.

```
exemples/Exemple SimulHub/Etude 1/
    geometrie/        bille_caoutchouc.step, Nouveau.FCStd (FreeCAD)
    modele/           bille.pmx, bille.inp,
                      bille_0000.rad (starter), bille_0001.rad (moteur),
                      bille_0000.out, bille_0001.out (listings),
                      billeT01 + billeT01_TITLES (courbes brutes),
                      billeT01.csv (courbes converties)
    resultats/        courbes.courbes.json
                      (vtkhdf/bille.vtkhdf : à régénérer, voir plus bas)
    _simulhub/        etat.json (statuts des phases)
```

Non repris du zip de Louis, comme pour l'exemple précédent : les fichiers
d'animation bruts (`billeA001` à `billeA100`, 3,6 Mo chacun), les fichiers
de reprise `.rst` (28 et 29 Mo), et la sauvegarde RadEdit
(`modele/_radedit/`, déjà exclue par le `.gitignore`). Un recalcul les
redonne.

### L'animation convertie n'est pas distribuée

`resultats/vtkhdf/bille.vtkhdf` pèse 355 Mo : GitHub refuse tout fichier de
plus de 100 Mo. Choix de Louis (2026-12-16) : pas de pièce jointe de release.

Pour l'obtenir : recalculer l'étude (starter puis moteur sur les decks
fournis), puis lancer la phase « Conversion des animations ». Le `.gitignore`
empêche de commiter le résultat par erreur.

### Montrer l'étude dans SimulHub

Depuis `hub_config.ini` 4.7 (choix de Louis, 2026-12-16), `exemples/` est
déclaré comme racine, section `[racines]` :

```
r2 = {simulhub}\exemples
```

L'étude apparaît donc d'office sur chaque poste. Supprimer cette ligne pour ne
plus la voir.

Attention : SimulHub écrit les statuts et commentaires dans
`_simulhub/etat.json`. Changer un statut de l'exemple modifie donc un fichier
suivi par Git (sans risque, mais la copie de travail apparaît modifiée).

**Postes déjà installés** : le setup.exe ne pose `exemples\` que s'il
n'existe pas (`onlyifdoesntexist`), et la mise à jour intégrée n'y touche
jamais (IS1). Un poste installé avant le 2026-12-17 garde donc « Impact
SIR-X » et ne reçoit « Etude 1 » qu'à une installation neuve, ou en copiant
le dossier à la main.

## Jeux d'essai figés

`jeux_essai/listings/` et `jeux_essai/rad/` restent des copies tirées de
l'**ancienne** étude « Impact SIR-X » (listings starter et moteur complets,
deck moteur complet, deck starter réduit). Ils sont figés et ne suivent pas
l'exemple : ils restent valables même si l'exemple a changé. Voir leurs
`LISEZMOI.md`. Même chose pour `jeux_essai/courbes/SIR-XT01_Recale1.csv`,
utilisé par `test_hub_courbes.py`.

`.gitattributes` interdit à Git de convertir les fins de ligne sous
`exemples/` et `jeux_essai/` : les fichiers restent en CRLF, comme produits.
`tests/test_hub_etude_exemple.py` vérifie le classement de chaque fichier de
l'exemple avec le `.ini` livré, et l'intégrité des jeux d'essai.

## Modifications faites avant publication

Le dépôt est public. Retouches dans les deux listings `.out`, sans effet sur
le calcul, de même longueur pour garder les colonnes :

- le nom du poste de calcul (ligne `HOSTNAME`) est remplacé par
  `POSTE-CALCUL-01` ;
- dans le listing starter, le chemin du deck (`MAIN DECK`) contenait le
  nom de la session Windows : remplacé par `C:\Users\poste\Desktop\POSTE\...`.

Tout le reste est l'original, octet pour octet. **Non retouché** : le fichier
PrePoMax `bille.pmx` (compressé) contient lui aussi des chemins
`C:\Users\<session>\...`. Le modifier sans pouvoir le rouvrir dans PrePoMax
risquait de le rendre illisible.

## Modèle de courbes

`resultats/courbes.courbes.json` trace la dérivée (CFC 4000) de la réaction
`REACX` du mur (nœud principal du RBODY, colonne 48) lue dans
`../modele/billeT01.csv`. Il se trace tel quel (vérifié par X4).

Le titre de colonne se termine par des octets parasites de th_to_csv
(`ðèT` ici). Défaut connu depuis la version 1.2 de ce fichier : un modèle de
courbes réutilisé sur un autre calcul ne retrouve plus ses colonnes par leur
nom. Une tolérance dans `resoudre_colonne` (T4 de `hub_courbes.py`) reste à
décider.
