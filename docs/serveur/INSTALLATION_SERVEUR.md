# SimulHub serveur — installation

**Version de ce guide : 2.2 (2026-12-14), pour SimulHub 7.4.** La 2.2 constate que les images sont publiques dès leur publication (vérifié sur la 7.4) : l'étape 1 devient une simple vérification. La 2.0 passe à une seule stack Portainer, sans aucune étape en SSH. La 2.1 suit le passage du dépôt en public (licence MIT) : plus de jeton GitHub. Les images sont prises sur ghcr.io : `simulhub-serveur`, `simulhub-prepomax`, `simulhub-radedit` et `simulhub-proxy`.

Tout se fait dans Portainer et dans le navigateur. Les images sont construites par GitHub Actions (voir [MISE_A_JOUR.md](MISE_A_JOUR.md)). **Il faut donc qu'une version ait été publiée au moins une fois** (étiquette `v7.4` ou `7.4`, ou plus), et ses images lisibles sans compte (étape 1), avant de créer la stack.

## Ce que vous obtenez

| Adresse | Appli | Rôle |
|---|---|---|
| `https://<serveur>:7070` | SimulHub | études, envoi de fichiers, statuts, notes, calculs, courbes, vues 3D, téléchargements, réglages |
| `https://<serveur>:7071` | PrePoMax | PrePoMax sous Wine, affiché dans l'onglet |
| `https://<serveur>:7072` | RadEdit web | édition des `.rad`, ouvert depuis SimulHub |

Un seul mot de passe protège les trois ports. Le proxy Caddy est le seul conteneur qui publie des ports.

La stack compte cinq services. Au démarrage, `preparation` crée les dossiers manquants sous `/srv/simulhub` puis s'arrête (état « exited 0 », c'est normal). Ensuite démarrent `simulhub`, `prepomax`, `radedit` et `proxy`.

## 1. Vérifier que les images sont publiques (une fois, après la première publication)

Le dépôt est public : Portainer le lit sans jeton. Les images publiées par le workflow sont rattachées au dépôt et en prennent la visibilité : pour la 7.4, les quatre images étaient lisibles sans compte dès leur publication, sans rien régler.

Pour vérifier : page du dépôt > **Packages** (colonne de droite). Chacune des quatre images `simulhub-serveur`, `simulhub-prepomax`, `simulhub-radedit` et `simulhub-proxy` doit être marquée **Public**. Si l'une est privée : **Package settings** > **Danger Zone** > **Change visibility** > **Public**. Un paquet rendu public ne peut plus redevenir privé.

## 2. Si le dépôt redevenait privé

Il faudrait alors deux jetons GitHub (avatar > **Settings** > **Developer settings** > **Personal access tokens**) :
- un jeton fine-grained **Contents : Read-only** sur le dépôt, pour la stack (étape 4, « Authentication ») ;
- un jeton classic **read:packages**, déclaré dans Portainer : **Registries** > **Add registry** > **Custom registry**, URL `ghcr.io`.

## 3. Retirer les anciennes stacks

Si vous aviez installé le kit de test ou une version antérieure, supprimez les stacks correspondantes : **Stacks** > la stack > **Delete this stack**. Cela supprime les conteneurs, pas les données de `/srv/simulhub`, qui sont reprises telles quelles.

**PrePoMax déjà copié à la main** dans `/srv/simulhub/prepomax_appli` : il reste utilisé tant qu'aucune version n'est installée par l'assistant (étape 6).

**Préfixe Wine du kit de test** (facultatif, évite 15 à 20 minutes de préparation de Wine) : c'est la seule opération qui demande un accès SSH.

```bash
sudo cp -a /home/louis/kit_test/prepomax_config/.wine-prepomax /srv/simulhub/prepomax_config/
```

Ne copiez pas tout le dossier `prepomax_config` du kit : son `autostart` ne lance pas le veilleur de la boîte aux lettres.

## 4. Créer la stack

**Stacks** > **Add stack**, nom `simulhub`, puis **Repository** :

- Repository URL : `https://github.com/<votre-identifiant>/simulhub`
- Repository reference : `refs/heads/deploiement`
- Compose path : `docker-compose.yml`
- Authentication : **désactivée** (dépôt public).
- **GitOps updates** : activé. Mechanism : **Polling**, Fetch interval : `5m`.
- **Re-pull image** : activé.
- **Environment variables**, en mode avancé, collez puis adaptez :

  ```
  SIMULHUB_HOTE=192.168.1.20
  SIMULHUB_MOTDEPASSE=choisissez-un-mot-de-passe
  SIMULHUB_UTILISATEUR=louis
  DOSSIER=/srv/simulhub
  PUID=1000
  PGID=1000
  TZ=Europe/Paris
  ```

  - `SIMULHUB_HOTE` doit être **exactement** ce que vous tapez dans le navigateur : l'adresse IP du serveur, ou son nom. Le certificat est fait pour ce nom-là.
  - `SIMULHUB_MOTDEPASSE` est le mot de passe des trois ports. Il est lisible dans Portainer : c'est le choix fait pour n'avoir aucune étape en SSH. Le proxy n'en garde que le hachage. Pour le changer, modifiez la variable puis **Update the stack**. Une valeur qui commence par `$2a$` ou `$2b$` est prise pour un hachage bcrypt. Dans ce cas, chaque `$` doit être doublé en `$$`.
  - `PUID` et `PGID` sont ceux de `louis` (commande `id louis`, souvent 1000).

Cliquez sur **Deploy the stack**. La première fois, le téléchargement des images prend quelques minutes.

Si la stack ne démarre pas, ouvrez les journaux de `simulhub-preparation` (dossiers) et de `simulhub-proxy` (mot de passe manquant). Ces deux services expliquent ce qui manque.

## 5. Premier accès

1. Ouvrez `https://<serveur>:7070`. Le navigateur prévient que le certificat n'est pas reconnu : acceptez. Saisissez ensuite l'utilisateur et le mot de passe.
2. Faites de même **une fois** sur `https://<serveur>:7071` et `https://<serveur>:7072`. Sans cela, les liens ouverts depuis SimulHub resteraient bloqués par l'avertissement.

Pour ne plus voir l'avertissement, vous pouvez installer sur votre PC le certificat racine de Caddy, `/srv/simulhub/proxy/data/caddy/pki/authorities/local/root.crt`. Sous Windows, double-cliquez dessus, puis choisissez « Autorités de certification racines de confiance ».

## 6. Installer PrePoMax

1. Sur votre PC, téléchargez le **zip Windows** de PrePoMax depuis son site officiel. Ne le dézippez pas.
2. Dans SimulHub : **Réglages** > section **PrePoMax** > **Installer une version de PrePoMax…**
3. Choisissez le zip, puis **Envoyer et installer**. SimulHub vérifie le zip avant d'écrire quoi que ce soit : il ne doit contenir qu'un seul `PrePoMax.exe`, aucun chemin qui sort du dossier, et ne pas dépasser le plafond. Ensuite, il le dézippe dans `/srv/simulhub/prepomax_appli/versions/<nom>_<date>/` et met cette version en service.
4. Ouvrez `https://<serveur>:7071`. Au premier démarrage, une fenêtre de préparation de Wine s'affiche, sauf si vous avez repris le préfixe du kit.

Pour une nouvelle version de PrePoMax, refaites les étapes 2 et 3. Les deux dernières versions sont gardées, et le bouton **Utiliser** de la section PrePoMax revient à la précédente. Un PrePoMax déjà ouvert continue sur l'ancienne version, la nouvelle sert à sa prochaine ouverture.

## 7. Le tour de l'appli

- **Créer un projet puis une étude** : colonne de gauche.
- **Envoyer un STEP** : en haut de l'étude, « Envoyer ». Le fichier est rangé selon son extension (`rangement_envoi` dans `[serveur]` du `.ini`). Un fichier qui existe déjà n'est jamais remplacé.
- **Ouvrir dans PrePoMax** (sur un `.stp` ou un `.pmx`) : SimulHub dépose une demande, et le veilleur ouvre une **nouvelle** fenêtre PrePoMax sur le fichier. Un message confirme l'ouverture, avec un bouton « Ouvrir » qui mène à l'onglet 7071. Sans réponse dans les 15 s, SimulHub le dit et retire la demande.
- **Lancer** une phase (starter, moteur, conversions) : la sortie défile en direct. Le bouton « Arrêter » stoppe le calcul.
- **RadEdit** sur un `.rad` : ouvre RadEdit web dans un nouvel onglet. « Enregistrer » garde une copie de l'ancienne version dans `_radedit/`.
- **Courbes** sur un `.csv` ou un `.courbes.json`, ou bouton « Courbes » de la barre : c'est l'assistant de courbes du bureau, dans la page.
  - Sources de l'étude, fiche de chaque courbe (colonnes, opération, CFC, facteurs, spectre), plusieurs graphes et axes Y.
  - Tracez un rectangle sur le graphe pour zoomer, puis « Figer le zoom » pour le garder dans le modèle.
  - Le modèle et les exports (PNG, JPEG, CSV, export autonome) sont écrits à côté du tracé. Ils ne remplacent jamais un fichier, sauf la réécriture d'un modèle de courbes.
- **Vue 3D** sur un `.vtkhdf` : pas de temps, champ, coupe, éléments érodés masqués, pièces masquées.
- **Lecture du texte** sur un listing, **téléchargement** de tout fichier, **export zip** d'une étude entière.
- **Réglages** :
  - nombre d'études calculées en même temps ;
  - enchaînement automatique des conversions ;
  - outil de conversion des animations ;
  - installation de PrePoMax.

Le nombre de fils du moteur (`OMP_NUM_THREADS`) se règle dans `/srv/simulhub/donnees/hub_config_serveur.ini`, section `[environnement:opencourant]`. Ce fichier est créé au premier démarrage et n'est plus jamais remplacé. Après une mise à jour qui change le `.ini` livré, SimulHub affiche un bandeau qui le signale.

## 8. Mettre à jour

Voir [MISE_A_JOUR.md](MISE_A_JOUR.md). En bref : une version publiée sur GitHub arrive toute seule dans les 5 minutes. **Ne publiez pas pendant un calcul** : un calcul en cours est perdu et marqué « interrompu ».

## 9. En cas de problème

| Symptôme | Où regarder |
|---|---|
| La stack ne démarre pas | Journaux de `simulhub-preparation` (dossiers, `DOSSIER`) et de `simulhub-proxy` (`SIMULHUB_MOTDEPASSE` vide) |
| Page blanche ou erreur 502 sur 7070 | Journaux de `simulhub-appli` |
| « PrePoMax n'est pas installé » dans l'onglet 7071 | Réglages > Installer une version de PrePoMax |
| Le zip de PrePoMax est refusé | Le message dit pourquoi : pas de `PrePoMax.exe`, plusieurs, chemin suspect, trop gros (`taille_max_prepomax` du `.ini`) |
| « PrePoMax ne répond pas » | `/srv/simulhub/prepomax_config/veilleur.log`, et l'onglet 7071 (Wine en cours de préparation ?) |
| PrePoMax refuse un fichier | Le message vient du veilleur. Les extensions acceptées sont dans `[serveur] extensions_prepomax` du `.ini` |
| RadEdit refuse d'enregistrer | Le message dit pourquoi : fichier changé sur le disque (H3), ou caractère hors latin-1 (F6) |
| Avertissement de certificat à chaque fois | `SIMULHUB_HOTE` différent de l'adresse tapée |
| Erreur 401 en boucle | Utilisateur ou mot de passe différents de `SIMULHUB_UTILISATEUR` / `SIMULHUB_MOTDEPASSE` |

## Secours : construire les images sur le serveur

Si GitHub Actions n'est plus utilisable, `serveur/docker/construire_images.sh` construit les quatre images en SSH, depuis le zip décompressé. Il faut ensuite coller `serveur/docker/docker-compose.yml` dans une stack **Web editor**, avec les mêmes variables.

## Limites connues

- **Un seul utilisateur à la fois.** Deux onglets ouverts sur SimulHub (ou sur RadEdit) affichent la même chose et se suivent. RadEdit web n'édite qu'un deck à la fois.
- **Page Courbes** : un seul tracé ouvert à la fois, et pas de relecture automatique d'une source recalculée (bouton « Relire les sources »).
- **RadEdit web n'a que l'éditeur.** Il n'a pas encore l'insertion de cartes ni les bibliothèques de matériaux et de contacts.
- **Pas d'image de la vue 3D** : utilisez la capture d'écran du système.
- **Jamais vérifié** :
  - le démarrage de la stack ;
  - la condition `service_completed_successfully` sous votre version de Portainer.

  L'appli, l'assistant PrePoMax, le script du proxy, la configuration Caddy et le script de préparation ont été essayés hors Docker.
