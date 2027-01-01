# Matériaux, viscosités et rupture (M5) : ce qui est vérifié

VERSION : 1.2 (2027-01-01 : LAW97 explosif) ; 1.1 (2026-12-24 : premier Starter réel)

Vérification faite par lecture des `.cfg` d'OpenRADIOSS et des lecteurs du Starter
(dépôt public OpenCourant, commit `b86362f`). **Starter exécuté par Louis le 24/12 (voir ci-dessous), Engine non exécuté.**
Les `.cfg` ne sont pas copiés dans ce dépôt (licence).

## Couverture

| Élément | Cartes |
| --- | --- |
| Lois | LAW1, LAW2 (a b n, ou essai de traction), LAW33 (avec ou sans viscosité), LAW35, LAW36, LAW42 (Mooney-Rivlin, Néo-Hooke, Ogden), LAW44, LAW62, LAW69, LAW70, LAW88, LAW92, LAW97 (JWLB, explosif réactif) |
| Rupture | /FAIL/BIQUAD, sur LAW2, LAW36 et LAW44 |
| Viscosité ajoutée | /VISC/PRONY et /VISC/LPRONY (Form 1 ou 2), sur LAW69, LAW70, LAW88 et LAW92 |

Ces éléments donnent 33 combinaisons. Chacune est composée avec le minimum de champs puis avec
tous les champs, dans trois systèmes d'unités, aux formats 2025 et 2026. Un second lecteur,
indépendant du générateur, relit chaque carte d'après son bloc `FORMAT` et compare champ
par champ. Les unités du schéma ont la dimension déclarée dans les `.cfg`.

### LAW97 (JWLB, explosif réactif, schéma 0.9)

Type de matériau `explosif` (« Explosif (matériau réactif) »). Seule la masse volumique
initiale est obligatoire (`CHECK MAT_RHO > 0.0` dans le `.cfg`) ; tous les autres champs
sont facultatifs. La carte `/MAT/LAW97` comporte neuf lignes de données : titre, densité
(`RHO_I`, avec `RHO_O` en second champ facultatif), puis `P0`/`PSH`/`IBFRAC`,
`D`/`PCJ`/`E0`/`Omega`/`C`, et les cinq familles `A1..A5`, `R1..R5`, `AL1..AL5`,
`BL1..BL5`, `RL1..RL5`. `IBFRAC` vaut 0, 1 ou 2. Un `RHO_O` vide laisse le Starter
prendre la masse volumique initiale (`CARD_PREREAD` puis `MAT_REFRHO_Option = 0`). Les
sous-objets (`/HEAT`, `/THERM_STRESS`, `/ALE_MAT`, `/EULER`, `/EOS`) ne sont pas écrits,
et aucune viscosité ni critère de rupture n'est proposé dans le schéma pour LAW97.

Vérifiée par composition sur les `.cfg` réels 2025 et 2026 (minimale et complète, trois
systèmes d'unités, relecture par le second lecteur). **Pas encore essayée dans le Starter** :
elle ne faisait pas partie des 32 combinaisons du 24/12.

Pour relancer sur une installation, en PowerShell :

```
$env:SIMULHUB_CFG_RADIOSS = "<OpenRADIOSS>\hm_cfg_files\config\CFG"
python -m pytest tests/test_hub_materiaux_cfg.py
```

Propriétés : les lois vérifiées en 2026 acceptent /PROP/SOLID (TYPE14) d'après la table de
compatibilité du Starter. La compatibilité de LAW97 avec /PROP/SOLID n'a pas été essayée.

## Essai dans un vrai Starter (Louis, Windows, 2026-12-24)

Fichier d'essai : un cube par combinaison, 32 en tout (hors LAW97, ajoutée après). **0 erreur, 9 avertissements.** Les valeurs
relues dans le listing sont celles du deck. LAW69 retrouve exactement la courbe d'essai ; en Form = 1,
sa rigidité est bien multipliée par 1 / (1 - somme des gamma_i).

| Avertissement | Cause | Suite |
| --- | --- | --- |
| 1092 et 3018 (LAW70 avec LPRONY, 2 + 2) | Le Starter refuse Ismstr 10 avec LAW70 et reprend sa valeur par défaut : LPRONY est sans effet | Le conseil « Ismstr 10 » était faux. L'export conseille désormais PRONY (ER4) |
| 865 (LAW70, 4) | E0 du fichier d'essai plus petit que la pente initiale de la courbe la plus rapide : porté de 5 à 8 MPa | Donnée d'essai ; description de E0 complétée |
| 1220 (LAW35, 1) | Effet de vitesse sans filtrage (Fsmooth, Fcut vides) | Donnée d'essai |

Sans avertissement mais à savoir : F_CUT de LAW88 laissé vide devient 0,162 dans le listing, alors que
l'aide d'Altair annonce un défaut très grand. L'effet de vitesse pourrait être effacé : saisir F_CUT.

## Défauts corrigés

1. /VISC/PRONY et /VISC/LPRONY étaient refusées avec un vrai catalogue : l'index les nomme
   VISC_PRONY et VISC_LPRONY.
2. Le Starter lit chaque carte au format de la version de /BEGIN. L'export natif annonçait 2025
   avec des cartes au format 2026. /BEGIN porte maintenant la version du catalogue. Un matériau
   ajouté à un .rad existant est écrit au format de ce fichier.
3. LAW33 visqueuse : les deux viscosités sont obligatoires, le Starter refuse zéro.
4. Vingt-quatre contrôles : ce que le Starter refuse, ou corrige en silence, est dit avant
   l'écriture (`[[modeles.x.controles]]`, M13 de `rad_materiaux`).
5. LPRONY n'agit que si Ismstr vaut 10 ou 12, et jamais avec LAW70. Le choix automatique donne 2 sur
   les BRIC20 : la génération le signale.
6. Descriptions fausses ou incomplètes corrigées, surtout LAW33, LAW35, LAW62, LAW70 et LAW88.

## Ce que les .cfg ne permettent pas de vérifier

- LPRONY avec LAW70 et Ismstr = 12 : non essayé, signalé comme sans effet.
- Le comportement physique et les valeurs saisies.
- La convention de signe des courbes de LAW70.
- L'ajustement de LAW69 sur une vraie courbe d'essai.
- L'unité de `mu_max` de LAW62 (« eddyviscosity » dans le .cfg) : laisser ce champ vide.
- Les lois qui acceptent Form = 1 de LPRONY.
- La version d'OpenRADIOSS installée chez Louis, si elle diffère de ce dépôt.

## Limites connues

- Un contact ajouté à un .rad en version 2025 garde le format de sa recette : la colonne ajoutée
  en 2026 à /INTER/TYPE7 y serait ignorée. L'export natif n'est pas concerné.
- Non pris en charge : courbe de traction de LAW70 (Itens = 1), PRONY par courbes (Itab = 1 ou 2).
