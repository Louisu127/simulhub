# SimulHub serveur — installation

**Version de ce guide : 1.2 (2026-12-14 ; 1.2 : scripts dans `serveur/docker/`), pour SimulHub 7.3 (images simulhub-serveur 7.3, simulhub-prepomax 1.0, simulhub-radedit 0.1).**

Ce guide installe la pile complète sur le serveur, à côté du kit de test. Comptez une heure, dont une bonne partie d'attente (construction des images, puis préparation de Wine au premier démarrage de PrePoMax).

## Ce que vous obtenez

| Adresse | Appli | Rôle |
|---|---|---|
| `https://<serveur>:7070` | SimulHub | études, envoi de fichiers, statuts, notes, calculs, courbes, vues 3D, téléchargements |
| `https://<serveur>:7071` | PrePoMax | PrePoMax sous Wine, affiché dans l'onglet |
| `https://<serveur>:7072` | RadEdit web | édition des `.rad`, ouvert depuis SimulHub |

Un seul mot de passe protège les trois ports. Le proxy Caddy est le seul conteneur qui publie des ports.

## 1. Déposer les fichiers

Copiez `SimulHub_7.3_2026-12-14.zip` dans `/home/louis` avec WinSCP, puis en SSH :

```bash
cd /home/louis
unzip SimulHub_7.3_2026-12-14.zip -d simulhub_7.3
cd simulhub_7.3/SimulHub/serveur/docker
chmod +x *.sh outils/*.sh
```

## 2. Préparer les dossiers

```bash
sudo ./installer_dossiers.sh /srv/simulhub louis
```

Le script crée `etudes`, `echange`, `donnees`, `prepomax_config`, `proxy` sous `/srv/simulhub` et copie le `Caddyfile`. Il ne remplace aucun fichier existant : `prepomax_appli` (PrePoMax, déjà déposé pour le kit) reste en place.

**Pour éviter de refaire la préparation de Wine** (installation de .NET, 15 à 20 minutes), vous pouvez reprendre le préfixe du kit de test :

```bash
docker stop simulhub-prepomax-test
sudo cp -a /home/louis/kit_test/prepomax_config/.wine-prepomax /srv/simulhub/prepomax_config/
```

Ne copiez pas tout le dossier `prepomax_config` du kit : son `autostart` ne lance pas le veilleur de la boîte aux lettres.

## 3. Choisir le mot de passe

```bash
./outils/mot_de_passe.sh /srv/simulhub louis
```

Le script demande le mot de passe deux fois. Il écrit seulement son hachage dans `/srv/simulhub/proxy/motdepasse.caddy`. Le mot de passe n'apparaît ni dans la stack ni dans Portainer.

## 4. Construire les images

```bash
./construire_images.sh
```

Il faut un accès à internet. Le script télécharge l'image officielle OpenCourant, Wine et les bibliothèques Python. La première fois, comptez 15 à 30 minutes selon la connexion.

À la fin, relisez le journal de l'image `simulhub` : vous devez y trouver deux lignes `Lien anim_to_vtk -> ...` et `Lien th_to_csv -> ...`. Une ligne `AVERTISSEMENT : ... introuvable` signale un convertisseur absent de l'image OpenCourant (règle K2). Le reste fonctionne, mais la phase concernée affichera « exécutable introuvable ».

Pour figer une version d'OpenCourant au lieu de `latest` :

```bash
OPENCOURANT_IMAGE=ghcr.io/opencourant/opencourant:latest-20261011 ./construire_images.sh
```

## 5. Créer la stack dans Portainer

1. **Stacks > Add stack**, nom : `simulhub`.
2. **Web editor** : collez le contenu de `serveur/docker/docker-compose.yml`.
3. **Environment variables**, en mode avancé, collez puis adaptez :
   ```
   DOSSIER=/srv/simulhub
   SIMULHUB_HOTE=192.168.1.20
   PREPOMAX_DOSSIER=/srv/simulhub/prepomax_appli
   PUID=1000
   PGID=1000
   ```
   `SIMULHUB_HOTE` doit être **exactement** ce que vous tapez dans le navigateur : l'adresse IP du serveur, ou son nom. Le certificat est fait pour ce nom-là.
   `PUID` et `PGID` sont ceux de `louis` (commande `id louis`).
4. **Deploy the stack**.

## 6. Premier accès

1. Ouvrez `https://<serveur>:7070`. Le navigateur prévient que le certificat n'est pas reconnu : acceptez. Saisissez ensuite l'utilisateur et le mot de passe.
2. Faites de même **une fois** sur `https://<serveur>:7071` et `https://<serveur>:7072`. Sans cela, les liens ouverts depuis SimulHub resteraient bloqués par l'avertissement.
3. Au premier démarrage de PrePoMax, une fenêtre de préparation de Wine s'affiche dans l'onglet 7071, sauf si vous avez repris le préfixe du kit (étape 2).

Pour ne plus voir l'avertissement, vous pouvez installer sur votre PC le certificat racine de Caddy : `/srv/simulhub/proxy/data/caddy/pki/authorities/local/root.crt`. Sous Windows, double-cliquez dessus, puis choisissez « Autorités de certification racines de confiance ».

## 7. Le tour de l'appli

- **Créer un projet puis une étude** : colonne de gauche.
- **Envoyer un STEP** : en haut de l'étude, « Envoyer ». Le fichier est rangé selon son extension (`rangement_envoi` dans `[serveur]` du `.ini`). Un fichier qui existe déjà n'est jamais remplacé.
- **Ouvrir dans PrePoMax** (sur un `.stp` ou un `.pmx`) : SimulHub dépose une demande, et le veilleur ouvre une **nouvelle** fenêtre PrePoMax sur le fichier. Un message confirme l'ouverture, avec un bouton « Ouvrir » qui mène à l'onglet 7071. Sans réponse dans les 15 s, SimulHub le dit et retire la demande.
- **Lancer** une phase (starter, moteur, conversions) : la sortie défile en direct. Le bouton « Arrêter » stoppe le calcul.
- **RadEdit** sur un `.rad` : ouvre RadEdit web dans un nouvel onglet. « Enregistrer » garde une copie de l'ancienne version dans `_radedit/`.
- **Courbes** sur un `.csv` ou un `.courbes.json` (ou bouton « Courbes » de la barre) : l'assistant de courbes du bureau, dans la page. Sources de l'étude, fiche de chaque courbe (colonnes, opération, CFC, facteurs, spectre), plusieurs graphes et axes Y. Tracez un rectangle sur le graphe pour zoomer, puis « Figer le zoom » pour le garder dans le modèle. Le modèle et les exports (PNG, JPEG, CSV, export autonome) sont écrits à côté du tracé, sans jamais remplacer un fichier, sauf la réécriture d'un modèle de courbes.
- **Vue 3D** sur un `.vtkhdf` : choisissez le pas de temps, le champ et la coupe. Vous pouvez aussi masquer les éléments érodés et des pièces.
- **Lecture du texte** sur un listing, **téléchargement** de tout fichier, **export zip** d'une étude entière.
- **Réglages** : nombre d'études calculées en même temps, enchaînement automatique des conversions, outil de conversion des animations.

Le nombre de fils du moteur (`OMP_NUM_THREADS`) se règle dans `/srv/simulhub/donnees/hub_config_serveur.ini`, section `[environnement:opencourant]`. Ce fichier est créé au premier démarrage et n'est plus jamais remplacé. Après une mise à jour qui change le `.ini` livré, SimulHub affiche un bandeau qui le signale.

## 8. Mettre à jour

1. Déposez et décompressez la nouvelle version, puis relancez `construire_images.sh`.
2. Dans Portainer, ouvrez la stack, puis **Update the stack** : les conteneurs dont l'image a changé sont recréés. Les études, les réglages et le préfixe Wine sont dans `/srv/simulhub` et ne bougent pas.
3. **Ne lancez pas de mise à jour pendant un calcul.** Un calcul en cours est perdu, et SimulHub le marque ensuite « interrompu ».

## 9. En cas de problème

| Symptôme | Où regarder |
|---|---|
| Page blanche ou erreur 502 sur 7070 | `docker logs simulhub-appli` |
| « PrePoMax ne répond pas » | `/srv/simulhub/prepomax_config/veilleur.log`, et l'onglet 7071 (Wine en cours de préparation ?) |
| PrePoMax refuse un fichier | Le message vient du veilleur. La liste des extensions acceptées est dans `lancer_veilleur.sh` et dans `[serveur] extensions_prepomax` du `.ini` |
| RadEdit refuse d'enregistrer | Le message dit pourquoi : fichier changé sur le disque (H3), ou caractère hors latin-1 (F6) |
| Avertissement de certificat à chaque fois | `SIMULHUB_HOTE` différent de l'adresse tapée |
| Erreur 401 en boucle | Mot de passe : relancer `mot_de_passe.sh`, puis redémarrer `simulhub-proxy` |

## Limites connues

- **Un seul utilisateur à la fois.** Deux onglets ouverts sur SimulHub (ou sur RadEdit) affichent la même chose et se suivent. RadEdit web n'édite qu'un deck à la fois.
- **Page Courbes** : un seul tracé ouvert à la fois (le bureau en ouvre un par onglet), et pas de relecture automatique d'une source recalculée (bouton « Relire les sources »).
- **RadEdit web n'a que l'éditeur.** Il n'a pas encore l'insertion de cartes ni les bibliothèques de matériaux et de contacts. Pour celles-ci, il faut encore utiliser RadEdit de bureau.
- **Pas d'image de la vue 3D** : utilisez la capture d'écran du système.
- **Non vérifié faute de Docker ici** : la construction réelle des trois images. Le code de l'appli, le proxy, le mot de passe et le HTTPS ont été essayés hors Docker.
