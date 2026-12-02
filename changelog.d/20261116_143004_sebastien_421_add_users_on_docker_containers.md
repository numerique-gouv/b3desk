### Actions requises

- Gunicorn, la migration de la base de données et l'application écrivent leurs logs sur la sortie des conteneurs, et non plus dans des fichiers de `web/logs`. On les consulte avec `docker compose logs`, ou on les collecte avec un driver de logs Docker. Si `LOG_CONFIG` écrit des fichiers dans `/var/log`, le dossier `web/logs` de l'hôte doit appartenir à l'UID 10001 : `chown -R 10001:10001 web/logs`.

### Supprimé

- Le dossier `web/instance` n'est plus monté dans les conteneurs. L'application ne s'en servait plus, il peut être supprimé.
- En préproduction, les dossiers `/tmp/b3desk` et `/tmp/download` de l'hôte ne sont plus montés. Les fichiers envoyés et téléchargés restent dans le conteneur, comme en production.

### Corrigé

- À l'arrêt du conteneur `web`, gunicorn reçoit le signal d'arrêt et termine les requêtes en cours. Avant, il était tué sans préavis.

### Sécurité

- Les conteneurs `web` et `worker` tournent sous un utilisateur `b3desk`, d'UID et de GID 10001, et non plus sous `root` ({pr}`465`, {issue}`421` et {user}`SbirLobo`).
