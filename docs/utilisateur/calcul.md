# Lancer et suivre un calcul

Version 0.1, 2026-12-25, pour SimulHub 8.0.

Un calcul se fait en deux temps. Le **Starter** lit le modèle et le contrôle. Le **Moteur** (Engine) calcule. Les phases de
conversion rendent ensuite les résultats lisibles.

## 1. Le Starter

1. Dans la page **Études**, choisissez l'étude, puis la phase **Starter**.
2. Cliquez sur **Lancer Starter OpenRADIOSS**.
3. Lisez le listing `_0000.out`, qui s'ouvre à la fin dans Notepad++.

Le bouton **Diagnostic solveur** résume les erreurs et les avertissements.

- **Une erreur** arrête tout. Corrigez le modèle, régénérez les `.rad` et relancez le Starter.
- **Un avertissement** n'arrête rien. Lisez au moins une fois ceux qui parlent de pénétration, de matériau ou de contact.

Profitez-en pour comparer la **masse totale** du listing à celle de votre CAO. Un écart d'un facteur 1000 ou plus trahit souvent une erreur
d'unités.

## 2. Le Moteur

1. Choisissez la phase **Moteur**, puis **Lancer Moteur OpenRADIOSS**.
2. Suivez la sortie dans la page **Calculs**. Chaque étude a son onglet.

Dans la sortie du Moteur, surveillez :

| Colonne | Bon signe | Mauvais signe |
| --- | --- | --- |
| Temps (`TIME`) | Il avance régulièrement | Il n'avance presque plus |
| Pas de temps (`TIME-STEP`) | Il reste stable | Il s'effondre : un élément s'écrase |
| Erreur d'énergie (`ERROR`) | Quelques pour cent, le plus souvent négative | Elle devient nettement positive ou grandit sans cesse |
| Masse ajoutée (`MAS.ERR`) | Nulle ou faible | Elle dépasse quelques pour cent |

Ces repères sont des usages courants, pas des limites absolues. Avec un *mass scaling*, jugez aussi où la masse est ajoutée.

## 3. Pendant le calcul

- Vous pouvez travailler sur une autre étude. Deux études peuvent calculer en même temps par défaut, mais elles se partagent les
  cœurs du PC. La même étude ne lance jamais deux traitements à la fois.
- **Réduire** (`Ctrl+M`) remplace SimulHub par une petite fenêtre de suivi.
- Ne régénérez pas les `.rad` du calcul en cours.
- **Ne fermez pas SimulHub** : quitter interrompt les calculs. Un message vous prévient.

**Arrêter** coupe le programme immédiatement. Les fichiers déjà écrits restent sur le disque, mais le dernier peut être incomplet.
SimulHub ne sait pas reprendre un calcul arrêté : il faut le relancer depuis le début.

## 4. Les conversions

À la fin du Moteur, SimulHub propose de convertir les résultats. Acceptez.

| Phase | Lit | Produit |
| --- | --- | --- |
| **Conversion des animations** | Les fichiers `A001`, `A002`… | Un `.vtkhdf` dans `resultats/vtkhdf` |
| **Conversion des courbes** | Le fichier `T01` | Un `.csv` dans `resultats/csv` |

Pour ne plus voir la question, cochez **Convertir les résultats automatiquement à la fin d'un calcul** dans **Réglages →
Préférences**.

## 5. Relancer

Si des résultats existent déjà, SimulHub liste les fichiers qui seront remplacés et demande votre accord. Pour garder les
deux jeux de résultats, donnez un autre **Nom du calcul** dans **Durée et sorties**, puis générez de nouveau.

« Fin normale » signifie que le programme est allé au bout. Cela ne dit pas que le résultat est juste : voir
[les contrôles](resultats.md#1-contrôler-avant-dinterpréter).

## Suite

[Exploiter les résultats](resultats.md)
