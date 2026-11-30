### Actions requises

- La construction de l'image `web` télécharge désormais l'image `node` depuis Docker Hub, DSFR, Remix Icon et Dropzone depuis le registre npm, et CaptchEtat depuis `static.piste.gouv.fr` : l'hôte qui construit l'image doit pouvoir y accéder ({pr}`469`, {issue}`435` et {user}`SbirLobo`).

### Ajouté

- Les dépendances Python, JavaScript, les images Docker, les GitHub Actions et les hooks pre-commit peuvent être mis à jour automatiquement par Renovate : les correctifs de sécurité (après 2 jours) et les versions correctives (après 7 jours) sont fusionnés automatiquement si l'intégration continue passe, les autres mises à jour font l'objet d'une pull request ({pr}`469`, {issue}`435` et {user}`SbirLobo`).
