# Contribuer à B3Desk

Bienvenue sur B3Desk, et merci de prendre le temps de vous intéresser à la contribution sur ce projet !

Vous trouverez ici les quelques indications qui permettront à B3Desk de grandir et de se développer que nous avons jugées intéressantes. N'hésitez pas à faire des suggestions !

## Lancer B3Desk localement

### Docker

Pour lancer l'application et coller au plus proche des conditions de production, un certain nombre de conteneurs doivent être lancés pour pouvoir s'assurer que l'ensemble reste fonctionnel. Les différents services sont dans les fichiers `docker-compose.yml` et `docker-compose.override.yml` qui vient surcharger le premier :
- web : le cœur de l'application, la surcouche à BigBlueButton qui permet de gérer les visioconférences
- keycloak : le service d'authentification avec un utilisateur `bbb-visio-user` instancié
- canaille : le service d'authentification des administrateurs (persistance des données dans `data`)
- nextcloud : un des moyens disponibles pour partager des fichiers en visioconférence (persistance de l'installation dans `nextcloud/html`)
- postgres : la base de données qui va persister les données des services Nextcloud, keycloak et web (persistance des données dans `postgres/data`)
- worker : le worker celery permettant de gérer l'upload de fichiers de façon asynchrone
- broker : le broker redis qui maintient une liste de tâches dans laquelle vient se servir le worker
- tokenmock : un mock qui vient reproduire les conditions de prod de distribution d'un token pour la communication entre B3Desk et l'instance Nextcloud de l'utilisateur

Vous trouverez plus d'informations concernant la persistance des données pour certains de ces conteneurs dans {doc}`la documentation <dockerPersistence>`.

1. Configurer l'application web en créant le fichier `web.env` à partir du fichier `web.env.example`. Ce nouveau fichier est précisé dans `docker-compose.override.yml` qui vient surcharger le fichier `docker-compose.yml` lorsqu'aucun fichier n'est précisé dans la commande `docker compose`.
Pour que les liens vers le service BBB fonctionne, il est nécessaire de configurer les variables d'environnement BIGBLUEBUTTON_ENDPOINT et BIGBLUEBUTTON_SECRET.
**Si une seule variable d'environnement manque, toute ou partie de l'application dysfonctionne.** Si vous n'avez pas d'instance BBB à disposition, vous pouvez lancer votre propre instance localement en suivant le chapitre `bigbluebutton <bigbluebutton>`.

2. Installer les dépendances front-end (DSFR, Remix Icon, Dropzone, CaptchEtat) déclarées dans `package.json`. Elles sont copiées dans `web/b3desk/static/vendor`, qui n'est pas versionné. Relancer ces commandes à chaque modification de `package.json` :

```bash
docker compose -f docker-compose.node.yml run --rm node
docker compose -f docker-compose.node.yml run --rm node run init
```

En production, cette étape est faite par la CI, lors de la construction de l'image.

3. Démarrer l'application web, la base de données postgresql et le serveur d'authentification oidc keycloak préconfiguré avec docker-compose et attendre que les 3 soient prêts à accepter des connections (l'application web ne démarre pas correctement tant que les deux autres ne sont pas prêts et redémarre automatiquement jusqu'à ce qu'elle réussisse)

```bash
docker compose up  # ou docker-compose up
# docker compose down pour tout couper
```

4. Tester l'accès [http://b3desk.localhost:5000] puis se connecter.
Le compte d'accès est `bbb-visio-user`, mot de passe `Pa55w0rd`.
Des comptes supplémentaires `bbb-visio-user1` à `bbb-visio-user5` sont disponibles (mot de passe = username).
Si nécessaire, tester l'accès au keycloak [http://keycloak.localhost:8080] via l'interface d'administration. Le compte d'accès admin est `admin` (mot de passe unique dans les fichiers d'environnement).

#### Simuler l'envoi et la réception de mails avec mailpit

Le service `mailpit` du `docker-compose.override.yml` capture les mails envoyés
par l'application. Dans `web.env`, renseigner :
```
SMTP_FROM=secretariat@incubateur.net
SMTP_HOST=mailpit
SMTP_PORT=1025
```
Les mails captés sont consultables sur http://mailpit.localhost:8025/.

Le service `canaille` est déjà configuré pour envoyer ses mails à mailpit, par exemple le lien d'initialisation du mot de passe d'un compte admin créé sans `--password`.

#### Se connecter en administrateur avec Canaille

Les administrateurs se connectent via le service `canaille`, distinct de keycloak.
Il faut y créer un compte, le groupe d'administration et le client OIDC de B3Desk.
Les valeurs de `--client-id` et `--client-secret` doivent correspondre à `OIDC_ADMIN_CLIENT_ID` et `OIDC_ADMIN_CLIENT_SECRET` dans `web.env` :

```bash
docker compose up -d canaille

docker compose exec canaille canaille create user \
    --user-name admin \
    --password admin \
    --emails admin@mydomain.example \
    --given-name George \
    --family-name Abitbol \
    --formatted-name "George Abitbol"

docker compose exec canaille canaille create group \
    --display-name admin \
    --members admin

docker compose exec canaille canaille create client \
    --client-id b3desk \
    --client-secret b3desk \
    --client-name "b3desk" \
    --client-uri http://b3desk.localhost:5000 \
    --contacts admin@mydomain.example \
    --redirect-uris http://b3desk.localhost:5000/oidc_callback \
    --post-logout-redirect-uris http://b3desk.localhost:5000/logout \
    --grant-types authorization_code \
    --response-types code \
    --scope openid --scope profile --scope email --scope groups \
    --token-endpoint-auth-method client_secret_post
```

Les données de Canaille sont stockées dans `data/`, qui ne doit pas être commité.

Dans `web.env`, activer le backoffice ; les autres variables `OIDC_ADMIN_*` de `web.env.example` correspondent déjà au client créé ci-dessus :
```
OIDC_ADMIN_ENABLED=on
```

Se connecter ensuite sur http://b3desk.localhost:5000/admin/login avec le compte `admin`, mot de passe `admin`.
Ces identifiants ne sont destinés qu'au développement local.

### Environnement de développement

#### Installation locale
Installer localement le projet vous permettra de lancer ruff, ou bien les tests, sans avoir à utiliser de conteneur (Il est dans, tous les cas, **nécessaire** de faire tourner les conteneurs pour s'assurer que le tout reste fonctionnel).
L'installation locale peut être réalisé avec le justfile situé à la racine du projet :
```bash
just install-dev
```
Utilisez ce justfile comme référence pour vos commandes shell.

#### uv
L'environnement de développement est géré avec [uv](https://docs.astral.sh/uv/).

Installez l'environnement avec :
```bash
uv sync [--with GROUPE]
```

Si vous souhaitez ajouter des dépendances, utilisez également uv :
```bash
uv add [--group GROUPE] PAQUET
```

## Soumettre des modifications

### Prérequis

#### Validité du code

Le nouveau code doit être testé. Pour lancer les tests, vous pouvez le faire dans un conteneur avec :
```bash
docker compose run --rm tests [pytest params]
```
ou bien dans l'environnement uv avec pytest (dont certains settings sont dans le fichier `pyproject.toml`) :
```bash
uv run pytest
```

Pour tester le code sur les différentes versions de python en cours, et prévenir des incompatibilités avec des versions futures, utilisez :
```bash
tox
```

#### Conventions de code

Le code python doit suivre les conventions de la PEP 8. Dans les dépendance de développement du projet, on retrouve `ruff`.

Le code peut donc être formatté avec [ruff](https://astral.sh/ruff) :

```bash
ruff check .
ruff format .
```

Vous pouvez également déléger cette tâche avec `prek`.

Le paquet `prek` est dans les dépendances de développement. Avec votre environnement activé, il vous suffit d'installer le hook git avec :
```
prek install
```

Ainsi, lorsque vous ferez un commit, ruff sera automatiquement lancé et formatera le code si ça n'a pas été fait (il vous faudra ajouter ce nouveau changement avec git).

#### Journal des modifications

Chaque modification qui change quelque chose pour les personnes qui utilisent
B3Desk ou pour celles qui administrent une instance est accompagnée d'un
*fragment* de journal des modifications, déposé dans le dossier `changelog.d` :

```bash
just changelog
# ou directement : uv run scriv create --edit
```

Le fichier créé contient toutes les rubriques disponibles en commentaire :
gardez celles qui s'appliquent, supprimez les autres. Les trois premières,
« Actions requises », « Migrations » et « Configuration », sont celles que les
personnes qui administrent une instance liront avant de mettre à jour. La
première ne contient que ce qu'elles doivent faire de leurs mains ; les
migrations, elles, s'appliquent toutes seules au démarrage, et la rubrique sert
à savoir quoi sauvegarder avant et ce qui ne sera pas réversible.

Chaque puce de la rubrique « Migrations » s'ouvre sur l'identifiant de révision,
lié au fichier de migration sur GitHub, de manière que la personne qui prépare
une mise à jour puisse lire ce qui sera exécuté sur sa base :

```markdown
- [`791755877bb1`](https://github.com/numerique-gouv/b3desk/blob/main/web/migrations/versions/791755877bb1_adds_user_admin_flag.py)
  ajoute la colonne `admin` à la table des utilisateurs.
```

La rubrique se referme sur la révision que la base atteint une fois la mise à
jour passée. Ne l'écrivez pas dans le fragment : scriv rassemble les migrations
de plusieurs pull requests sous une seule rubrique, et cette révision n'est
connue qu'au moment de la publication, où `just changelog-collect` l'ajoute.

Le fragment est rédigé du point de vue de l'usage, pas du code. Il est relu en
même temps que le reste de la pull request, et [scriv](https://scriv.readthedocs.io)
le déplacera dans le
[CHANGELOG](https://github.com/numerique-gouv/b3desk/blob/main/CHANGELOG.md) au moment de la publication
d'une version, d'où il alimentera les notes de la release GitHub.

Les tickets et les personnes se référencent avec les rôles de
[sphinx-issues](https://github.com/sloria/sphinx-issues) — `` {pr}`366` ``,
`` {issue}`226` `` et `` {user}`azmeuk` `` — et non avec des liens écrits à la
main. Ces rôles ne sont interprétés que par la documentation : le workflow de
publication les remplace par des liens avant de les envoyer dans les notes de
release, et le `CHANGELOG.md` consulté directement sur GitHub les affiche tels
quels.

Une modification sans effet visible — une refactorisation, un changement
d'outillage, une correction de test — n'a pas besoin de fragment. Posez alors
le label « skip changelog » sur la pull request pour que l'intégration continue
cesse d'en réclamer un.

#### Intégration continue GitHub

GitHub Actions est utilisé afin de s'assurer que le code reste propre et fonctionnel et que les conteneurs peuvent communiquer entre eux pour s'assurer que l'embarquement de nouveaux développeur·euses sur de nouvelles machines est possible.

Cette intégration continue fait tourner des conteneurs Docker.

La CI GitHub est utilisée pour :
- lancer les tests dans un environnement local (sans conteneur docker) : pour permettre aux développeurs d'être indépendant de docker sur leurs machines
- lancer les tests dans un conteneur : pour valider que l'app est iso dans un conteneur ou en local
- lancer tous les conteneurs et faire un healthcheck sur chacun : pour valider que la configuration locale est fonctionnelle, et notamment qu'un token bien généré permet à B3Desk de communiquer avec une instance Nextcloud
- valider que la couverture de test est au moins égale à la couverture précédente : pour inciter à ajouter des tests
- valider que le code a bien été formaté : un `ruff check .` est lancé
- valider qu'un fragment de journal des modifications a été ajouté, sauf si la pull request porte le label « skip changelog »

#### Vérification de la couverture
Vous pouvez anticiper anticiper la validation de couverture effectuée par la CI de GitHub avec :
```bash
uv run pytest --cov --cov-report=xml && diff-cover coverage.xml --compare-branch=main --html-report diff-coverage.html && xdg-open diff-coverage.html
```

### Pull requests

Les commit ne sont pas réalisés directement sur le dépot principal du projet. Pour contribuer, il est nécessaire de faire un [fork](https://help.github.com/articles/fork-a-repo/) et de proposer des pull request.

#### Workflow

Le projet est organisé de la façon suivante :

- Les modification sont faites sur une `branche` de votre **fork**.
- Lorsque le développement est prêt, une *pull request* vers la branche `main` du projet d'*origine* est réalisée
- Une fois ce {doc}`développement validé <../maintainers/codeReview>`, les mainteneurs du projet vont *merger* ces modifications sur `main`
- Lorsque suffisamment de modifications sont faites dans `main`, les mainteneurs peuvent décider de créer une nouvelle version du projet
- La branche `main` est *mergée* dans la branche `production`, référente pour les déploiements du projet B3Desk

#### Commits

Pour plus de cohérence dans le projet, les messages de commits, en anglais, doivent suivre les recommendations suivantes :

- décrire ce que **fait** le commit avec un verbe à l'impératif, du point de vue métier et non technique : "Display last meeting date to authentified user"
- ne pas hésiter à ajouter une *description* qui précise la justification métier, le pourquoi : "Meeting planner needs to remember when was last launched a meeting to update its title and the associated files"
- référencer les tickets si possible

### Cas particuliers

#### Migration des données

Flask-migrate est utilisé pour modifier le schéma de la base de données.
Pour générer un nouveau script de migration à partir des modèles :

```
just migration "nom de la migration"
```

La recette applique les migrations existantes à une base SQLite temporaire, puis écrit le nouveau script dans `web/migrations/versions`.
Relisez ce script avant de le commiter : l'autogenerate d'Alembic ne détecte pas tout, par exemple les renommages de colonnes.

Pour appliquer les migrations à la base de développement :

```
docker compose exec web flask db upgrade
```

cf. https://flask-migrate.readthedocs.io/

En production, les migrations sont réalisées automatiquement par `run_webserver.sh`.

#### Traductions

Vous trouverez toutes les informations sur la traduction dans cette {doc}`documentation <translation>`.

## Mise en forme des pages

Le service utilise le style du [Système de Design de l'État (dsfr)](https://gouvfr.atlassian.net/wiki/spaces/DB/overview?homepageId=145359476)

## Liens utiles

- [docs.bigbluebutton.org/dev/api.html](https://docs.bigbluebutton.org/dev/api.html)
- [mconf.github.io/api-mate](https://mconf.github.io/api-mate/)
