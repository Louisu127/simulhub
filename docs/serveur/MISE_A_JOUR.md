# SimulHub serveur — mise à jour automatique

**Version de ce guide : 1.1 (2026-12-14) ; 1.1 : dépôt renommé `simulhub-serveur`, fichiers Docker dans `serveur/docker/`.** Remplace la construction des images sur le serveur (`serveur/docker/construire_images.sh`, qui reste utilisable en secours).

## Le principe

```
dépôt GitHub privé (code de SimulHub)
   │  étiquette « v7.3.1 » poussée = une version publiée
   ▼
GitHub Actions : construit les 3 images, les range sur ghcr.io (privées)
   │  seulement si les 3 sont construites :
   ▼
branche « deploiement » : docker-compose.yml qui désigne ces images
   │  Portainer regarde cette branche toutes les 5 minutes
   ▼
serveur : Portainer télécharge les nouvelles images et relance la stack
```

- Un envoi de code ordinaire (sur `main`) **ne change rien** au serveur. Seule une étiquette `v…` publie une version.
- Si une image ne se construit pas, la branche `deploiement` ne bouge pas : le serveur garde la version d'avant.
- Les études, réglages et le préfixe Wine sont dans `/srv/simulhub` : ils ne bougent pas.
- **Une mise à jour relance les conteneurs : un calcul en cours est perdu** (marqué « interrompu »). Je ne publie donc une version que quand tu me le dis.

## Mise en place (une fois, environ 20 minutes)

### 1. Deux jetons GitHub

Sur github.com : avatar > **Settings** > **Developer settings** > **Personal access tokens**.

1. **Jeton « lecture du dépôt »**, pour que Portainer lise la branche `deploiement` : *Fine-grained tokens* > *Generate new token*. Accès au seul dépôt `simulhub-serveur`, permission **Contents : Read-only**. Expiration : un an.
2. **Jeton « images »**, pour que le serveur télécharge les images privées : *Tokens (classic)* > *Generate new token (classic)*, case **read:packages** seulement (les jetons fine-grained ne valent pas pour ghcr.io).

Garde-les dans ton gestionnaire de mots de passe : GitHub ne les remontre plus.

### 2. Le registre d'images dans Portainer

**Registries** > **Add registry** > **Custom registry** :

- Name : `ghcr`
- Registry URL : `ghcr.io`
- Authentication : activée. Username : ton identifiant GitHub. Password : le **jeton « images »**.

### 3. Remplacer la stack

1. **Stacks** > `simulhub` > **Delete this stack**. Cela supprime les conteneurs, pas les données de `/srv/simulhub`.
2. **Stacks** > **Add stack**, nom `simulhub`, puis **Repository** :
   - Repository URL : `https://github.com/<ton-identifiant>/simulhub-serveur`
   - Repository reference : `refs/heads/deploiement`
   - Compose path : `docker-compose.yml`
   - Authentication : activée. Username : ton identifiant. Personal access token : le **jeton « lecture du dépôt »**.
   - **GitOps updates** : activé. Mechanism : **Polling**, Fetch interval : `5m`.
   - **Re-pull image** : activé.
   - **Environment variables** : les mêmes qu'avant (`DOSSIER`, `SIMULHUB_HOTE`, `PREPOMAX_DOSSIER`, `PUID`, `PGID`).
3. **Deploy the stack**. La première fois, le téléchargement des images prend quelques minutes.

### 4. Vérifier

- `https://<serveur>:7070` s'ouvre comme avant.
- **Réglages** > Informations : la version de l'appli correspond.
- Dans Portainer, la stack affiche la référence `deploiement` et le dernier commit « Déploiement de la version … ».

## Au quotidien

- Quand une livraison est prête, je te le dis. **Tu réponds « publie »**, et je pose l'étiquette.
- Compte 15 à 30 minutes la première fois (construction de PrePoMax et d'OpenCourant), puis quelques minutes grâce au cache, plus 5 minutes au plus pour que Portainer s'en aperçoive.
- Pour suivre la construction : onglet **Actions** du dépôt sur GitHub.
- Pour mettre à jour tout de suite, sans attendre les 5 minutes : dans Portainer, stack `simulhub` > **Pull and redeploy**.
- Pour revenir à une version précédente : dans Portainer, l'onglet **Editor** de la stack ne sert pas (la stack suit git). Dis-moi la version voulue, et je republie son compose sur `deploiement`.

## En cas de problème

| Symptôme | Où regarder |
|---|---|
| Rien ne change après une publication | Onglet **Actions** du dépôt : une construction en rouge laisse le serveur sur l'ancienne version (c'est voulu) |
| Portainer : « unauthorized » sur ghcr.io | Jeton « images » expiré ou sans `read:packages` : le refaire, puis modifier le registre `ghcr` |
| Portainer : échec de lecture du dépôt | Jeton « lecture du dépôt » expiré, ou sans accès au dépôt `simulhub-serveur` |
| Une version ne démarre pas | Journaux du conteneur dans Portainer ; je republie la version d'avant |

## Limites et coûts

- Le stockage d'images sur ghcr.io est **gratuit pour l'instant** : GitHub l'annonce et promet un préavis d'un mois avant tout changement ([documentation GitHub](https://docs.github.com/en/billing/concepts/product-billing/github-packages)). Si cela change, on pourra revenir à la construction sur le serveur (`construire_images.sh`).
- Les minutes de GitHub Actions d'un compte gratuit sont limitées chaque mois pour un dépôt privé. Une publication en consomme quelques dizaines au plus. À surveiller si les publications deviennent très fréquentes.
