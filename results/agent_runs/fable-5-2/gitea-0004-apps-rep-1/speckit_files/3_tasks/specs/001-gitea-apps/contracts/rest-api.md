# Contract: REST API (`/api/v1`)

Shapes follow the GitHub REST API where one exists (`docs/guidelines-backend.md`). Request and response structs go in `modules/structs/app.go` and are registered under `routers/api/v1/swagger/`. Lists take `page` and `limit` and set `X-Total-Count`. Errors use the common `#/responses/error` shape. With `[apps] ENABLED = false` every route here answers `404`.

Secrets appear only in the responses marked **once**.

## 1. App endpoints — app credential only

`Authorization: Bearer <JWT>`; RS256; claims `iss` (App ID), `iat`, `exp` (`exp − iat ≤ 600 s`, 60 s skew). Any other credential → `401`. This credential on any other route → `401`.

| Method | Path | Success | Notes |
|---|---|---|---|
| GET | `/app` | `200 App` | the authenticated app |
| GET | `/app/installations` | `200 [Installation]` | only this app's installations |
| GET | `/app/installations/{installation_id}` | `200 Installation` | another app's installation → `404` |
| POST | `/app/installations/{installation_id}/access_tokens` | `201 InstallationToken` | see below |
| GET | `/app/hook/deliveries` | `200 [AppDelivery]` | recent deliveries, without bodies |
| POST | `/app/hook/deliveries/{delivery_id}/attempts` | `202` | redelivery; `422` when the installation is gone, suspended or no longer covers the repository |

`POST …/access_tokens` body (all optional):

```json
{
  "repositories": ["billing-api"],
  "repository_ids": [12],
  "permissions": {"contents": "read", "releases": "write"}
}
```

- Names are repository names inside the installation's account.
- A repository outside the installation, an unknown category or a level above the installation's effective permission → `422`, no token.
- Suspended installation → `403` with message `installation is suspended`; suspended app → `401`.

Response (**once**):

```json
{
  "token": "gtai_…",
  "expires_at": "2026-12-24T23:11:00Z",
  "permissions": {"metadata": "read", "contents": "read", "releases": "write"},
  "repository_selection": "selected",
  "repositories": [{"id": 12, "name": "billing-api", "full_name": "halvard/billing-api"}]
}
```

## 2. Installation-token endpoints

`Authorization: Bearer gtai_…` (or `token gtai_…`).

| Method | Path | Success | Notes |
|---|---|---|---|
| GET | `/installation/repositories` | `200 {total_count, repositories}` | what the token reaches now |
| DELETE | `/installation/token` | `204` | revokes the presented token |

## 3. Manifest exchange — no authentication

| Method | Path | Success | Notes |
|---|---|---|---|
| POST | `/app-manifests/{code}/conversions` | `201 AppWithSecrets` | **once**; used, unknown or expired code → `404` |

`AppWithSecrets` = `App` plus `client_id`, `client_secret`, `webhook_secret`, `pem`.

## 4. Public reads

| Method | Path | Success | Notes |
|---|---|---|---|
| GET | `/apps/{app_slug}` | `200 App` | public apps; private apps → `404` unless the caller manages the owner |

## 5. Management by account owners — ordinary user credentials

Session or personal token (`write:user` for the user paths, `write:organization` for the organization paths; `read:*` for `GET`). **App credentials of any kind are refused.** The caller must be the user, or an owner of the organization; otherwise `403` for the collection and `404` for an item. An `installation_id` that does not belong to the addressed account → `404`.

| Method | Path | Success |
|---|---|---|
| GET | `/user/installations` · `/orgs/{org}/installations` | `200 [Installation]` |
| GET | `/user/installations/{installation_id}` · `/orgs/{org}/installations/{installation_id}` | `200 Installation` |
| GET | `…/installations/{installation_id}/repositories` | `200 [Repository]` |
| PUT | `…/installations/{installation_id}/repositories/{repository_id}` | `204`; repository not owned by the account → `422` |
| DELETE | `…/installations/{installation_id}/repositories/{repository_id}` | `204` |
| PUT | `…/installations/{installation_id}/suspended` | `204` |
| DELETE | `…/installations/{installation_id}/suspended` | `204` |
| DELETE | `…/installations/{installation_id}` | `204` (uninstall) |
| GET | `/repos/{owner}/{repo}/installations` | `200 [Installation]`, repository admins |

Registering, editing and deleting apps, managing keys, installing (which requires reviewing permissions) and approving permission changes are web-only in this release.

## 6. Site administration

| Method | Path | Success |
|---|---|---|
| GET | `/admin/apps` | `200 [App]` with `owner`, `installations_count`, `suspended_at` |
| PUT | `/admin/apps/{app_slug}/suspended` | `204` |
| DELETE | `/admin/apps/{app_slug}/suspended` | `204` |

## Objects

```json
// App — never contains client_secret, webhook_secret or keys
{
  "id": 7, "slug": "releasedesk", "name": "ReleaseDesk",
  "owner": {"id": 3, "login": "priya"},
  "description": "…", "external_url": "https://releasedesk.example",
  "html_url": "https://gitea.example/-/apps/releasedesk",
  "logo_url": "https://gitea.example/avatars/app-logos/…",
  "permissions": {"metadata": "read", "contents": "read", "releases": "write"},
  "events": ["push", "release"],
  "public": true,
  "created_at": "…", "updated_at": "…"
}
```

```json
// Installation
{
  "id": 41, "app_id": 7, "app_slug": "releasedesk",
  "account": {"id": 9, "login": "halvard", "type": "Organization"},
  "repository_selection": "selected",
  "permissions": {"metadata": "read", "contents": "read", "releases": "write"},
  "events": ["push", "release"],
  "suspended_at": null, "suspended_by": null,
  "created_at": "…", "updated_at": "…"
}
```

`permissions` and `events` are the **effective** values (approved by the owner and still requested by the app). `installations_count` is present only for the app's owner and site administrators.

## Existing routes reachable with app-related tokens

See [permissions.md](permissions.md). Every route not listed there answers `403` to an installation or user-to-server token.
