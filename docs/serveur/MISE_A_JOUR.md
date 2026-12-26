# SimulHub serveur — mise à jour automatique

**Version de ce guide : 2.4 (2026-12-26) ; 2.4 : réglages du serveur après une mise à jour, version du solveur ; 2.3 : préversions ; 2.2 : étiquette avec ou sans « v », images publiques d'office ; 2.1 : dépôt et images publics, plus de jeton ; 1.1 : fichiers Docker dans `serveur/docker/` ; 2.0 : quatre images (proxy), mise en place déplacée dans INSTALLATION_SERVEUR.md.** Remplace la construction des images sur le serveur (`serveur/docker/construire_images.sh`, qui reste utilisable en secours).

## Le principe

```
dépôt GitHub public (code de SimulHub, licence MIT)
   │  étiquette « v7.4 » ou « 7.4 » (release GitHub) = une version publiée
   ▼
GitHub Actions : construit les 4 images, les range sur ghcr.io (publiques)
   │  seulement si les 4 sont construites :
   ▼
branche « deploiement » : docker-compose.yml qui désigne ces images
   │  Portainer regarde cette branche toutes les 5 minutes
   ▼
serveur : Portainer télécharge les nouvelles images et relance la stack
```

- Un envoi de code ordinaire (sur `main`) **ne change rien** au serveur. Seule une étiquette `v7.5` ou `7.5` (par exemple) publie une version.
- Une préversion (`v8.0-pre1`, avec un tiret) construit l'installeur Windows mais **ne touche pas** au serveur. L'étiquette doit reprendre le contenu du fichier `VERSION`.
- Si une image ne se construit pas, la branche `deploiement` ne bouge pas : le serveur garde la version d'avant.
- Les études, réglages et le préfixe Wine sont dans `/srv/simulhub` : ils ne bougent pas.
- **Une mise à jour relance les conteneurs : un calcul en cours est perdu** (marqué « interrompu »). Je ne publie donc une version que quand tu me le dis.

## Mise en place

Vérification des images et stack Portainer : voir [INSTALLATION_SERVEUR.md](INSTALLATION_SERVEUR.md), étapes 1 et 4.

### Vérifier après une publication

- `https://<serveur>:7070` s'ouvre.
- **Réglages** > Informations : la version de l'appli correspond.
- Dans Portainer, la stack affiche la référence `deploiement` et le dernier commit « Déploiement de la version … ».

## Au quotidien

- Quand une livraison est prête, je te le dis. **Tu réponds « publie »**, et je pose l'étiquette.
- Compte 15 à 30 minutes la première fois (construction de PrePoMax et d'OpenCourant), puis quelques minutes grâce au cache, plus 5 minutes au plus pour que Portainer s'en aperçoive.
- Pour suivre la construction : onglet **Actions** du dépôt sur GitHub.
- Pour mettre à jour tout de suite, sans attendre les 5 minutes : dans Portainer, stack `simulhub` > **Pull and redeploy**.
- Pour revenir à une version précédente : dans Portainer, l'onglet **Editor** de la stack ne sert pas (la stack suit git). Dis-moi la version voulue, et je republie son compose sur `deploiement`.

## Quand l'appli signale un `.ini` plus récent

Une mise à jour ne remplace jamais tes réglages, `/srv/simulhub/donnees/hub_config_serveur.ini`. Tant que ce fichier est ancien, l'appli affiche un message et **garde l'ancien pipeline**.

1. Note ce que tu as changé dans ce fichier, par exemple `OMP_NUM_THREADS`.
2. Renomme-le, par exemple en `hub_config_serveur.ancien.ini`.
3. Dans Portainer, redémarre le conteneur `simulhub-appli`, sans calcul en cours. Le nouveau fichier est créé.
4. Reporte tes réglages, puis redémarre encore une fois.

Avec le `.ini` 1.6, la phase « Export .inp » disparaît. Les statuts et commentaires qu'elle portait restent dans les études, mais ne sont plus affichés.

## Changer de version d'OpenCourant

Le solveur est figé dans `serveur/docker/simulhub/Dockerfile` (`OPENCOURANT_IMAGE`) : étiquette datée et empreinte. Pour en changer, il faut modifier les deux, publier une version de SimulHub, puis refaire un calcul de référence et comparer. Sans cette étape, le serveur garde le même solveur, y compris ses défauts.

## En cas de problème

| Symptôme | Où regarder |
|---|---|
| Rien ne change après une publication | Onglet **Actions** du dépôt : une construction en rouge laisse le serveur sur l'ancienne version (c'est voulu) |
| Portainer : « unauthorized » ou « denied » sur ghcr.io | Une image est restée privée (souvent une image NOUVELLE) : la rendre publique (INSTALLATION_SERVEUR.md, étape 1) |
| Portainer : échec de lecture du dépôt | Dépôt repassé en privé : voir INSTALLATION_SERVEUR.md, étape 2 |
| Une version ne démarre pas | Journaux du conteneur dans Portainer ; je republie la version d'avant |

## Limites et coûts

- Le stockage d'images sur ghcr.io est **gratuit pour l'instant** : GitHub l'annonce et promet un préavis d'un mois avant tout changement ([documentation GitHub](https://docs.github.com/en/billing/concepts/product-billing/github-packages)). Si cela change, on pourra revenir à la construction sur le serveur (`construire_images.sh`).
- Les minutes de GitHub Actions sont gratuites pour un dépôt public. Si le dépôt redevenait privé, elles seraient limitées chaque mois (une publication en consomme quelques dizaines au plus).
