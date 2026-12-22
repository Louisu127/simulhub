# M7 — Réglages Engine natifs

## Utilisation

Dans **Calcul → Durée et sorties → Réglages Engine** :

- le mode automatique conserve le comportement de la version précédente. Pas de carte /DT ajoutée ;
- le pas élémentaire (/DT) et le pas nodal (/DT/NODA) appliquent le facteur saisi, sans imposer de masse ;
- le mass scaling nodal (/DT/NODA/CST/0) demande un pas cible en secondes, strictement positif. Contrôler la masse ajoutée (sorties ANIM/NODA/DMAS, ANIM/MASS et bilan global TH) et l'énergie ; le générateur ne garantit pas la conformité physique ;
- les seuils d'arrêt facultatifs (/STOP) sont des rapports décimaux (0,05 = 5 %), pas des pourcentages. Le seuil non renseigné est laissé à la valeur non limitante 1e30 ; en cas d'arrêt sur erreur d'énergie, les sorties activées sont demandées ;
- la fréquence de journal (/PRINT) se règle en cycles, avec en-têtes et affichage console facultatif ;
- ANIM : fenêtre de temps facultative et intervalle direct facultatif. Sinon, intervalle calculé sur la fenêtre à partir du nombre d'intervalles ; la liste des variables désactive entièrement l'animation si rien n'est coché ;
- TH : intervalle existant (vide = désactivé), bilan par pièce et historiques nodaux, auxquels s'ajoutent coordonnées, rotations, vitesses et accélérations angulaires, et température. Les rotations supposent des degrés de liberté pertinents ; une température n'est utile que si le modèle la fournit.

Les cartes ANIM supplémentaires comprennent CONT2, PCONT2, FINT, FEXT, MREAC, FOPT, ELEM/DENS et MASS. La présence d'un champ dans la liste ne garantit pas que le modèle physique ou le convertisseur VTKHDF le produise.

Les réglages facultatifs sont enregistrés dans la clé additive `calcul.reglages_engine`. Le numéro de format .shm ne change pas ; les modèles précédents se lisent avec les anciennes valeurs. Une ancienne version de SimulHub peut refuser un fichier utilisant cette nouvelle clé : ne pas l'ouvrir avec une version antérieure. Le générateur conserve la paire existante lorsqu'un contrôle échoue. Les blocs historiques /DT et /STOP restent utilisables en mode natif non configuré pour ces cartes ; un doublon actif empêche la génération, et l'édition manuelle passe toujours par RadEdit Legacy.

## Sources de syntaxe

- [DT](https://2023.help.altair.com/2023/hwsolvers/rad/topics/solvers/rad/dt_engine_r.htm), [DT/NODA](https://help.altair.com/2023/hwsolvers/rad/topics/solvers/rad/dt_noda_keyword3_engine_r.htm), [STOP](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/stop_engine_r.htm)
- [ANIM/DT](https://help.altair.com/2023/hwsolvers/rad/topics/solvers/rad/anim_dt_engine_r.htm), [ANIM/VECT](https://2025.help.altair.com/2025/hwsolvers/rad/topics/solvers/rad/anim_vect_engine_r.htm), [ANIM/Eltyp/Restype](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/anim_eltyp_restype_engine_r.htm)
- [PRINT](https://www.help.altair.com/2021/hwsolvers/rad/topics/solvers/rad/print_engine_r.htm), [TFILE](https://2024.help.altair.com/2024/hwsolvers/rad/topics/solvers/rad/tfile_engine_r.htm), [TH/NODE](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/th_node_starter_r.htm)

## Suite et essais Windows

La phase conversion_courbes appelle déjà th_to_csv_win64.exe (ou th_to_csv côté serveur), et le générateur conserve /TFILE/4 et /TH/TITLE. Le fichier _TITLES doit rester accessible au convertisseur avec le Txx, en particulier pour interpréter les sorties de contact (voir [discussion OpenRadioss 2451](https://github.com/orgs/OpenRadioss/discussions/2451)). La localisation réelle du CSV reste à vérifier avec le binaire Windows : la configuration demande resultats/csv comme dossier courant, mais l'outil peut écrire à côté de son entrée. Ne pas modifier ce contrat sans essai réel.

Essai utilisateur : rouvrir une étude existante, choisir le pas nodal puis le mass scaling, définir la fenêtre ANIM, une sortie de masse et un historique, générer ; vérifier les cartes des deux fichiers, lancer un petit calcul, contrôler les sorties, Txx et _TITLES, conversion CSV et lecture dans Courbes. Ne pas conclure sur la validation physique à partir du seul succès de génération.

Non couverts nativement à ce stade : les phases Engine multiples/restart, AMS, pas de temps par groupe, cartes spécifiques aux interfaces et demandes TH sur sections/contacts/éléments. Coordonner leurs références Starter avec M6 avant de les introduire. RadEdit Legacy permet les compléments manuels.

## Décision de finalisation (Louis, 22 décembre 2026)

Périmètre restant : AMS, historiques d'éléments et contacts, sections de mesure et historiques associés. Le calcul multiphase, restart, contrôle du pas par groupe et autres optimisations sont reportés après intégration à main et fiabilisation physique. Ne pas élargir le lot.
