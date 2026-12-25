# Contract: REST API

All paths are below `/api/v1`. Request and response structs go into `modules/structs/app.go` and are registered for Swagger. Lists take `page` and `limit`, set `X-Total-Count`, and are ordered by `id`. Errors use the standard error body. When the feature is off, all endpoints return `404`.

Credentials per endpoint: [app-authentication.md](./app-authentication.md).

## Objects

**App**

```json
{
  "id": 12,
  "slug": "releasedesk",
  "name": "ReleaseDesk",
  "description": "Cuts releases",
  "external_url": "https://releasedesk.example",
  "html_url": "https://gitea.example/-/apps/releasedesk",
  "owner": { "id": 5, "login": "priya" },
  "bot": { "id": 40, "login": "releasedesk[bot]" },
  "public": true,
  "permissions": { "metadata": "read", "contents": "write", "releases": "write" },
  "events": ["push", "release"],
  "suspended_at": null,
  "created_at": "2027-01-10T09:00:00Z",
  "updated_at": "2027-01-10T09:00:00Z"
}
```

Seen by the app's owner, it also has `client_id`, `callback_urls` and `webhook` (`url`, `active`), and `keys` (`id`, `fingerprint`, `created_at`, `last_used_at`). Categories at *none* are omitted.

**Installation**

```json
{
  "id": 77,
  "app_id": 12,
  "app_slug": "releasedesk",
  "account": { "id": 9, "login": "halvard" },
  "repository_selection": "selected",
  "permissions": { "metadata": "read", "contents": "write" },
  "events": ["push"],
  "pending": { "permissions": { "packages": "write" }, "events": [] },
  "suspended_at": null,
  "created_at": "2027-01-11T09:00:00Z",
  "updated_at": "2027-01-11T09:00:00Z"
}
```

`repository_selection` is `all` or `selected`. `pending` is present only for the account's owners, and `null` if there is nothing to approve.

## Endpoints for the app (assertion)

| Method and path | Result |
|---|---|
| `GET /app` | `200` App |
| `GET /app/installations` | `200` list, including suspended ones |
| `GET /app/installations/{id}` | `200`; `404` if it belongs to another app |

### Issue an installation token

`POST /app/installations/{id}/access_tokens`

| Field | Type | Meaning |
|---|---|---|
| `repositories` | string[] | Names within the account |
| `repository_ids` | int[] | Alternative to names; both together are combined |
| `permissions` | object | Category to level |

All are optional. An omitted field means everything the installation allows. An **empty list** or empty object is refused with `422`, so that it cannot be mistaken for "all".

`201`:

```json
{
  "token": "gai_…",
  "expires_at": "2027-01-11T10:00:00Z",
  "permissions": { "metadata": "read", "contents": "read" },
  "repository_selection": "selected",
  "repositories": [{ "id": 31, "full_name": "halvard/billing-api" }]
}
```

`repositories` is present only if the request named some.

| Error | Case |
|---|---|
| `403` | Installation or app suspended |
| `404` | Installation missing or of another app |
| `422` | A repository not covered, or a permission unknown or above what is approved. The message does not say whether an uncovered repository exists |

## Endpoints for the installation token

| Method and path | Result |
|---|---|
| `GET /installation/repositories` | `200` `{"total_count": n, "repositories": [Repository]}` |
| `DELETE /installation/token` | `204`; the token is refused from the next request |

## Exchange a manifest code

`POST /app-manifests/{code}/conversions`, no body. `201` with App plus `client_id`, `client_secret`, `webhook_secret` and `pem`, sent with `Cache-Control: no-store`. An unknown, used or expired code gives `404`; these cases are not distinguished. See [manifest.md](./manifest.md).

## Manage apps

Under `/user/apps` for the signed-in user and `/orgs/{org}/apps` for organization owners. Personal tokens need the `write:user` or `write:organization` scope (`read:` for `GET`).

| Method and path | Result |
|---|---|
| `GET …/apps` | `200` list |
| `POST …/apps` | `201` App plus `client_secret` and, if generated, `webhook_secret`, once |
| `GET …/apps/{slug}` | `200` App |
| `PATCH …/apps/{slug}` | `200` App; all fields optional |
| `DELETE …/apps/{slug}` | `204` |
| `POST …/apps/{slug}/keys` | `201` key with `pem`, once; `422` if two exist |
| `DELETE …/apps/{slug}/keys/{id}` | `204` |

Body of `POST` and `PATCH`:

| Field | Rules |
|---|---|
| `name` | Required on create |
| `slug` | Create only; derived from the name if omitted; `409` if taken |
| `external_url` | Required on create |
| `description`, `public`, `callback_urls`, `permissions`, `events` | See [data-model.md](../data-model.md) |
| `webhook` | `url`, `active`, `secret` (write-only) |
| `logo_url` | Fetched under the [logo rules](./manifest.md#logo); a failure gives `422` and changes nothing |

The limit per owner and disallowed user apps give `403` with the reason.

## Manage organization installations

Organization owners only. Uninstalled and foreign IDs give `404`.

| Method and path | Result |
|---|---|
| `GET /orgs/{org}/installations` | `200` list |
| `GET /orgs/{org}/installations/{id}` | `200` Installation |
| `PUT /orgs/{org}/installations/{id}` | `204`; body below |
| `DELETE /orgs/{org}/installations/{id}` | `204`; uninstall |
| `GET /orgs/{org}/installations/{id}/repositories` | `200` list of covered repositories |
| `PUT`, `DELETE …/repositories/{repo_id}` | `204`; `422` for an *All* installation |
| `PUT`, `DELETE …/suspended` | `204`; suspend or unsuspend. `403` to unsuspend while the app is suspended instance-wide |

`PUT …/{id}` changes the selection or approves a pending change:

| Field | Meaning |
|---|---|
| `repository_selection` | `all` or `selected` |
| `repository_ids` | With `selected`: the complete new selection; may be empty |
| `approve` | The `permissions` and `events` being approved. Must equal what the app requests now, otherwise `409` |

**Decision**: there is no endpoint to *create* an installation, since FR-013 requires the installer to review permissions on the page and FR-057 lists none. Installations of user accounts are managed in the web interface only.
