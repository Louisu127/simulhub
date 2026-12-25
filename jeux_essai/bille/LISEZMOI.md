# Jeu d'essai « bille » — version 1.0 (2026-12-25)

Tiré de l'ancienne étude exemple « Etude 1 », retirée du dépôt le 2026-12-25
(voir docs/historique/etude_exemple.md). Bille en caoutchouc sur un mur, deck
réel généré par inp2rad depuis PrePoMax 3.0, unités Mg / mm / s.

- `bille.inp` : maillage écrit par PrePoMax.
- `bille_0000.rad` : starter obtenu à partir de ce maillage.

Même géométrie dans les deux fichiers : 10 571 nœuds, tétraèdres à 10 nœuds.
Servent à test_hub_maillage.py, test_hub_modele.py et test_hub_rad_edition.py.
Fins de ligne CRLF d'origine (.gitattributes). Ne pas modifier.
