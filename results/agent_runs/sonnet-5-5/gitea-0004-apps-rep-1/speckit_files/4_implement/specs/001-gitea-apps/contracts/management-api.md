# Contract: Management API (user authenticated)

Documented in swagger (`make generate-swagger`). Uses normal tokens or sessions. Scopes follow the existing `write:user`, `write:organization` and `write:admin` model.

| Method | Path | Who |
|--------|------|-----|
| GET, POST | `/user/apps` | own apps: list, create (needs `ALLOW_USER_APPS`) |
| GET, PATCH, DELETE | `/user/apps/{slug}` | app owner |
| GET, POST | `/orgs/{org}/apps` | org owners: list, create |
| GET, PATCH, DELETE | `/orgs/{org}/apps/{slug}` | org owners |
| GET, POST | `/user/apps/{slug}/keys`, `/orgs/{org}/apps/{slug}/keys` | list; create returns the PEM once |
| DELETE | `…/keys/{id}` | app owner, effective at once |
| GET | `…/apps/{slug}/deliveries`, POST `…/deliveries/{id}/redeliver` | app owner |
| GET | `/orgs/{org}/installations`, `/user/installations` | account owners |
| POST | `/orgs/{org}/installations` `{app, repository_selection, repositories[]}` | org owners |
| PATCH | `…/installations/{id}` selection and approval of pending changes | account owners |
| POST, DELETE | `…/installations/{id}/suspended` | suspend, unsuspend |
| DELETE | `…/installations/{id}` | uninstall |
| GET | `/repos/{owner}/{repo}/installations` | repo admins |
| POST | `/repos/{owner}/{repo}/installations/requests` `{app}` | repo admins, notifies owners |
| PUT, DELETE | `/admin/apps/{slug}/suspended` | site admins, body `{reason}` |
| GET | `/admin/apps` | site admins, includes install counts |

Errors: 403 not owner or apps disabled for users, 404 hidden or unknown, 409 duplicate name or slug, 422 validation (limit reached, third key, bad URL).

Private apps can only be installed on the owner's account, otherwise 403. The `POST …/installations` body names the app by slug, and a user may install on their own account.
