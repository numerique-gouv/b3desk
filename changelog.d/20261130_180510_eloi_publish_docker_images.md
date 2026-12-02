### Actions requises

- Les images de B3Desk sont publiées sur `ghcr.io/numerique-gouv/b3desk`, et la production ne les construit plus. Renseigner le tag à déployer dans la variable `B3DESK_VERSION`, par exemple dans un fichier `.env` à la racine du dépôt, puis lancer `docker compose pull` avant `docker compose up`. Le serveur doit pouvoir accéder à `ghcr.io`, et Docker Compose doit être en version 2.24 ou plus ({user}`azmeuk`).

### Ajouté

- Chaque version, les branches `main` et `production`, et les PR ouvertes depuis le dépôt principal ont leur image. Une PR peut ainsi être testée en préproduction sans construire l'image sur le serveur ({user}`azmeuk`).
