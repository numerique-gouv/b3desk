# Déploiement

## Branches et tags

Sur le [dépôt git](https://github.com/numerique-gouv/b3desk) les branches et tags suivants sont utilisés :

- `main` est la branche de développement.
  Elle sert à recevoir les PR de fonctionnalités et les corrections de bugs importantes.
  Elle est considérée non stable et ne doit pas être utilisée dans les envirorrements de production.
- `production` est la branche stable. Elle sert à recevoir les hotfixes.
  Elle est considérée stable et utilisable sur les environnements de production.
  Elle correspond toujours au dernier tag publié.
- Différents tags `vXX.YY.ZZ` marquent les jalons du projet.
  Chaque tag est considéré stable et peut être utilisé sur les environnements de production.


## Téléchargement du code source

### Primo-installation

Pour récupérer le code source la premier fois, utiliser `git clone` :

```bash
git clone https://github.com/numerique-gouv/b3desk.git
git switch production
```

La commande `git clone` n’est à utiliser qu’une seule fois lors d’une primo-installation.
Les mise à jour du code se feront avec d’autres commandes git.

### Version stable

On peut utiliser `git checkout` pour passer sur une branche ou tag stable :

```bash
# pour charger la dernière version stable
git switch production
git pull origin production

# pour charger un jalon spécifique
git fetch origin --tags
git checkout v1.0.0
```

### Version de développement

Afin de valider des PR provenant de github, on peut charger du code instable pour pouvoir le tester ensuite. Dans les commandes suivantes remplacer `<ID>` par le numéro de la PR :

```bash
# Récupération de la PR
git fetch origin pull/<ID>/head:pr<ID>

# Changement vers la branche de la PR
git switch pr<ID>
```

Puis, si de nouvelles modifications ont été ajoutées à la PR on peut mettre à jour le code avec :

```bash
git switch pr<ID>
git pull origin pr<ID>
```

## Configuration

### B3Desk

La configuration se fait dans un fichier nommé `web.env`.
Lors d’une primo-installation, créer le fichier de configuration à partir de `web.env.example` :

```bash
cp web.env.example web.env
```

Adapter les valeurs du fichiers de configuration à partir des indications du chapitre sur la {ref}`Configuration de B3Desk<maintainers/settings:B3Desk>`.

Lorsqu'un conteneur B3Desk est en fonctionnement, la commande `flask config-dump` affiche la configuration courante au format `web.env`.
Chaque variable y est précédée de sa description.
Les variables que vous avez renseignées sont actives, les autres sont en commentaire avec leur valeur par défaut.
Les valeurs déduites d'autres variables, comme `OIDC_ATTENDEE_CLIENT_SECRET` ou `SESSION_COOKIE_SECURE`, restent en commentaire.
Le fichier peut donc servir de `web.env`.

```bash
# Exporte la configuration dans web.env.dump, à la racine du dépôt
(umask 077 && docker exec web flask config-dump > web.env.dump.new) && mv web.env.dump.new web.env.dump
```

La redirection crée le fichier sur l'hôte, avec votre utilisateur.
`umask 077` le rend lisible par vous seul.
Le fichier n'est remplacé que si l'export réussit : un échec ne détruit pas l'export précédent.
Git ignore les fichiers `web.env.dump`.

```{warning}
Le fichier exporté contient tous les secrets de la configuration en clair.
```

### Serveur web

Paramétrer le chargement des pages d’erreurs statique sur le serveur web frontal à partir des indications du chapitre sur la {ref}`Configuration de Nginx<maintainers/settings:Nginx>`.

Faire attention à ne pas mettre en cache les pages dynamiques de B3Desk.

### Serveur d’identité des administrateurs

Le backoffice nécessite un serveur d’identité OpenID Connect dédié aux administrateurs, par exemple [Canaille](https://canaille.readthedocs.io).
Comme le serveur d’identité des utilisateurs et la base de données, il n’est pas fourni par les fichiers `docker-compose` de production : il est à déployer séparément.
Le service `canaille` de `docker-compose.override.yml` est réservé au développement et ne doit pas être utilisé en production.

La configuration du serveur d’identité et de B3Desk est décrite dans le chapitre sur la {ref}`Gestion des administrateurs<maintainers/settings:Gestion des administrateurs>`.

## Lancement des conteneurs

### Images

Les images de B3Desk sont publiées sur le [registre de conteneurs de GitHub](https://github.com/numerique-gouv/b3desk/pkgs/container/b3desk), avec les tags suivants :

| Tag | Contenu |
|---|---|
| `1.8.0` | La version 1.8.0. Ce tag ne change jamais. |
| `1.8` | La dernière version corrective de la 1.8. |
| `production` | La branche `production`. |
| `main` | La branche `main`. |
| `sha-<commit>` | Un commit de `main`. Seuls les 10 derniers sont conservés. |
| `pr-<ID>` | Une PR ouverte depuis une branche du dépôt principal, fusionnée dans sa branche cible. L'image est supprimée à la fermeture de la PR. |

La variable `B3DESK_VERSION` choisit le tag à déployer.
On peut la renseigner dans le fichier `.env` à la racine du dépôt, en ajoutant ou en modifiant cette ligne :

```ini
B3DESK_VERSION=1.8.0
```

Docker compose lit ce fichier automatiquement, et git l'ignore.

Les fichiers docker-compose viennent du dépôt git, l'application vient de l'image.
Choisir le tag qui correspond au code chargé avec git.

On peut vérifier qu'une image a bien été construite par la CI du dépôt :

```bash
gh attestation verify oci://ghcr.io/numerique-gouv/b3desk:1.8.0 --repo numerique-gouv/b3desk
```

### Production

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml pull
docker compose -f docker-compose.yml -f docker-compose.prod.yml up
```

`B3DESK_VERSION` est obligatoire.
Les images ne sont jamais construites sur le serveur : si l'image n'existe pas, le lancement échoue.

### Pré-production

```bash
docker compose -f docker-compose.yml -f docker-compose.preprod.yml pull
docker compose -f docker-compose.yml -f docker-compose.preprod.yml up
```

`B3DESK_VERSION` vaut `main` par défaut.
Pour tester une PR, lui donner la valeur `pr-<ID>`.

Une PR ouverte depuis un fork n'a pas d'image.
Charger son code avec git, comme décrit dans la section sur la version de développement, puis construire l'image sur le serveur :

```bash
B3DESK_VERSION=pr-<ID> docker compose -f docker-compose.yml -f docker-compose.preprod.yml up --build
```

L'image construite porte alors le tag `pr-<ID>` sur le serveur, et ne remplace pas l'image `main`.
La construction télécharge l'image `node` depuis Docker Hub, DSFR, Remix Icon et Dropzone depuis le registre npm, et CaptchEtat depuis `static.piste.gouv.fr` : le serveur doit pouvoir y accéder.

Le fichier `run_webserver.sh` est lancé par le `Dockerfile` et migre la base de données automatiquement. Ces docker-compose de production et preproduction peuvent donc être utilisés pour une primo-installation, ou sur une instance existante.
