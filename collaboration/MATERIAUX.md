# Matériaux, viscosités et rupture (M5) : ce qui est vérifié

VERSION : 1.0 (2026-12-22)

Vérification faite par lecture des `.cfg` d'OpenRADIOSS et des lecteurs du Starter
(dépôt public OpenCourant, commit `b86362f`). **Aucun Starter ni Engine n'a été exécuté.**
Les `.cfg` ne sont pas copiés dans ce dépôt (licence).

## Couverture

| Élément | Cartes |
| --- | --- |
| Lois | LAW1, LAW2 (a b n, ou essai de traction), LAW33 (avec ou sans viscosité), LAW35, LAW36, LAW42 (Mooney-Rivlin, Néo-Hooke, Ogden), LAW44, LAW62, LAW69, LAW70, LAW88, LAW92 |
| Rupture | /FAIL/BIQUAD, sur LAW2, LAW36 et LAW44 |
| Viscosité ajoutée | /VISC/PRONY et /VISC/LPRONY (Form 1 ou 2), sur LAW69, LAW70, LAW88 et LAW92 |

Ces éléments donnent 32 combinaisons. Chacune est composée avec le minimum de champs puis avec
tous les champs, dans trois systèmes d'unités, aux formats 2025 et 2026. Un second lecteur,
indépendant du générateur, relit chaque carte d'après son bloc `FORMAT` et compare champ
par champ. Les unités du schéma ont la dimension déclarée dans les `.cfg`.

Pour relancer sur une installation, en PowerShell :

```
$env:SIMULHUB_CFG_RADIOSS = "<OpenRADIOSS>\hm_cfg_files\config\CFG"
python -m pytest tests/test_hub_materiaux_cfg.py
```

Propriétés : toutes ces lois acceptent /PROP/SOLID (TYPE14) d'après la table de compatibilité
du Starter.

## Défauts corrigés

1. /VISC/PRONY et /VISC/LPRONY étaient refusées avec un vrai catalogue : l'index les nomme
   VISC_PRONY et VISC_LPRONY.
2. Le Starter lit chaque carte au format de la version de /BEGIN. L'export natif annonçait 2025
   avec des cartes au format 2026. /BEGIN porte maintenant la version du catalogue. Un matériau
   ajouté à un .rad existant est écrit au format de ce fichier.
3. LAW33 visqueuse : les deux viscosités sont obligatoires, le Starter refuse zéro.
4. Vingt-quatre contrôles : ce que le Starter refuse, ou corrige en silence, est dit avant
   l'écriture (`[[modeles.x.controles]]`, M13 de `rad_materiaux`).
5. LPRONY n'agit que si Ismstr vaut 10 ou 12. Le choix automatique donne 11 avec LAW70 et 2 sur
   les BRIC20 : la génération le signale.
6. Descriptions fausses ou incomplètes corrigées, surtout LAW33, LAW35, LAW62, LAW70 et LAW88.

## Ce que les .cfg ne permettent pas de vérifier

- Que le Starter accepte réellement ces cartes, et ses messages.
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
