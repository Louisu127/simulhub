# SimulHub — Étude exemple « Impact SIR-X »

**Version de ce fichier : 1.2 (2026-12-16 : racine déclarée dans le .ini, source des courbes corrigée ; 1.1 : animation convertie non distribuée ; 1.0 : création)**

Étude complète et non confidentielle fournie par Louis le 2026-12-16. Elle sert
à deux choses :

1. **Démonstration** : un utilisateur qui clone le dépôt a une vraie étude
   OpenRADIOSS à parcourir dans SimulHub (pipeline, statuts, commentaire,
   courbes ; la vue 3D demande de régénérer l'animation, voir plus bas).
2. **Jeu d'essai réel** : vue 3D (.vtkhdf), futur lecteur .rad, analyseurs de
   listing. Le format des listings OpenRADIOSS change d'une version à l'autre ;
   un analyseur doit être testé sur des fichiers réels.

## Le calcul

Validation du modèle d'un projectile SIR-X (loi de comportement de la mousse
EVA du nez), à comparer à la norme OTAN AEP-103. Deck généré par inp2rad depuis
PrePoMax, unités Mg / mm / s. Matériaux : acier S185 et PA12 (`/MAT/ELAST`),
mousse EVA 269 kg/m³ (`/MAT/LAW70`, courbes de charge tabulées). Interfaces
`/INTER/TYPE2`, `TYPE19`, `TYPE25`. Temps final 4 ms, 315 450 cycles, 46 min
sur 12 threads. OpenRadioss Windows 64 bits, double précision, millésime 2026.

## Où sont les fichiers

Le dépôt suit le modèle positionnel (I3) : `exemples/` est une **racine**,
`SIR-X` un **projet**, `Impact SIR-X` une **étude**.

```
exemples/SIR-X/Impact SIR-X/
    geometrie/        Impact SIR-X.step, Impact SIR-X - PARTIEL.step
    modele/           SIR-X.pmx, SIR-X.inp,
                      SIR-X_0000.rad (starter), SIR-X_0001.rad (moteur),
                      SIR-X_0000.out, SIR-X_0001.out (listings),
                      SIR-XT01 + SIR-XT01_TITLES (courbes brutes)
    resultats/        SIR-XT01_Recale1.csv, courbes1.courbes.json
                      (SIR-X_Recale1.vtkhdf : à télécharger, voir plus bas)
    _simulhub/        etat.json (statuts des phases, commentaire de l'étude)
    Mousse_EVA_nez_SIRX_LAW70.xlsx, Mousse_EVA_nez_SIRX_LAW70_v2.xlsx
```

Pas de fichiers d'animation bruts (`A0xx`) : un recalcul les redonne. La
sauvegarde RadEdit (`modele/_radedit/`) n'est pas reprise.

### L'animation convertie (2,6 Go) n'est pas distribuée

`SIR-X_Recale1.vtkhdf` pèse 2 770 Mo. Il n'est ni dans le dépôt (GitHub
refuse tout fichier de plus de 100 Mo, Git LFS gratuit plafonne à 2 Go par
fichier), ni en pièce jointe de release : choix de Louis (2026-12-16), pour ne
pas avoir à gérer ce fichier en plus des versions du logiciel.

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

## Jeux d'essai figés tirés de l'étude

Copies **à ne pas modifier**, indépendantes de l'exemple (qui peut être
recalculé). Une nouvelle version d'OpenRADIOSS donne de nouveaux fichiers à
côté, jamais un remplacement.

| fichier | contenu |
|---|---|
| `jeux_essai/listings/SIR-X_0000.out` | listing starter complet : terminé avec 0 erreur et 5 avertissements (ID 1721, 1157, 1559) |
| `jeux_essai/listings/SIR-X_0001.out` | listing moteur complet : NORMAL TERMINATION, 315 450 cycles |
| `jeux_essai/rad/SIR-X_0001.rad` | deck moteur complet |
| `jeux_essai/rad/SIR-X_0000_extrait.rad` | deck starter : les 75 cartes, mais `/NODE`, `/BRICK`, `/GRNOD`, `/GRBRIC`, `/SURF/SEG` limités à 20 lignes de données (matériaux, fonctions, interfaces entiers). Références de maillage donc incomplètes : bon pour un lecteur de cartes, pas pour un calcul. |
| `jeux_essai/courbes/SIR-XT01_Recale1.csv` | déjà présent depuis le 2026-11-18, identique à celui de l'étude |

Pas d'extrait réduit du `.vtkhdf` : `jeux_essai/vue3d/Impact.vtkhdf` (1,8 Mo)
suffit aux tests, et les mesures de performance du lot 4 se font sur le
fichier complet, en local chez Louis.

`.gitattributes` interdit à Git de convertir les fins de ligne sous
`exemples/` et `jeux_essai/` : les fichiers restent en CRLF, comme produits.
`tests/test_hub_etude_exemple.py` vérifie le classement de chaque fichier de
l'exemple avec le `.ini` livré, et l'intégrité des jeux d'essai.

## Modifications faites avant publication

Le dépôt est public. Deux retouches, sans effet sur le calcul :

- dans les deux listings `.out`, le nom des postes de calcul (ligne
  `HOSTNAME`) est remplacé par `POSTE-CALCUL1` / `POSTE-CALCUL2`, de même
  longueur pour garder les colonnes ;
- dans les deux `.xlsx`, la métadonnée « Modifié par » est vidée.

Tout le reste est l'original, octet pour octet.

## Modèle de courbes

`resultats/courbes1.courbes.json` pointait à l'origine vers
`../modele/SIR-XT01_L62_nu02.csv`, absent de l'étude. Sur indication de Louis,
la source est désormais `SIR-XT01_Recale1.csv`, dans le même dossier `resultats/`
(chemin relatif au modèle, T7). Les colonnes visées existent à la même place
(réaction du mur `REACY`, colonne 48).

Deux noms de colonnes ont dû être corrigés à la main : th_to_csv termine les
titres par des octets parasites qui changent d'un calcul à l'autre
(`ø\u0002 8` dans le calcul d'origine, `1ªS` dans `Recale1`). Le modèle ne
retrouvait donc pas ces colonnes, alors que la position était la bonne.
`test_hub_etude_exemple.py` (X4) vérifie que les trois courbes se tracent.

**Limite à discuter** : ce défaut touchera tout modèle de courbes réutilisé
sur un autre calcul. Une correction dans le cœur (`resoudre_colonne`, T4 de
`hub_courbes.py`) pourrait ignorer ces octets parasites en fin de titre.
Non fait ici.
