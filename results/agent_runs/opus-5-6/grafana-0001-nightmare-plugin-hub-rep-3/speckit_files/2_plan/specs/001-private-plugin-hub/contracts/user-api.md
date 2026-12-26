# Contract: User API

Base path `/api/plugin-hub`. JSON, authenticated as any Grafana API request. Entity fields and rules are in [data-model.md](../data-model.md).

## Common rules

- If the feature is unavailable, every route returns `404`.
- Every route requires a signed-in member of an organization. Anonymous access gets `401`.
- Catalog permissions are evaluated in the global organization. See [configuration-and-permissions.md](./configuration-and-permissions.md).
- Routes marked **hub** exist only in `hub` and `standalone` mode. On a member they return `409 plugin-hub.not-hub` with the hub's address.
- An entry that does not exist, belongs to another account, or is not visible to the user returns the same `404`.
- Errors use Grafana's `errutil` body: `{message, messageId, statusCode, traceID}`. Clients rely on `messageId`.
- Bodies with unknown fields are refused, so an install request cannot carry a location.

## Catalog

| Method and path | Who | Purpose |
|---|---|---|
| `GET /availability` | Member | `{mode, hubUrl, permissions, publicCatalog}` for the UI |
| `GET /catalog` | Member | Unified list. Query: `q`, `origin`, `type`, `state`, `signature`, `page`, `perPage` (max 100) |
| `GET /entries/:uid` | By visibility | Entry details |
| `GET /entries/:uid/review` | Curate, **hub** | Review view |
| `POST /entries` | Submit, **hub** | Submit a private build |
| `POST /entries/public` | Curate, **hub** | Request review of a public version: `{pluginId, version, template?}` |
| `POST /entries/:uid/approve` | Curate, **hub** | `{fingerprints: [sha256], note?}` |
| `POST /entries/:uid/reject` | Curate, **hub** | `{reason}` |
| `POST /entries/:uid/revoke` | Curate, **hub** | `{reason, stopRunning}`. Returns affected stacks and stacks that received credentials |
| `PUT /entries/:uid/template/credentials` | Curate, **hub** | `{secureJsonData}`. Replaces all values; returns field names only |
| `DELETE /entries/:uid/template/credentials` | Curate, **hub** | Deletes stored values |

**Visibility**

| Viewer | Sees |
|---|---|
| Org member | Approved entries. `template: {present: true}` only |
| Can install | Also public plugins that are not approved, marked `not-approved`; template settings and credential field names |
| Author | Also their own entries in any state, with template settings |
| Curator | All entries |

On member stacks only approved entries and the public list are available, whatever the role.

`GET /catalog`:

```json
{
  "items": [{
    "uid": "fdk2…", "pluginId": "acme-orders-datasource", "name": "ACME Orders",
    "type": "datasource", "origin": "private", "signatureType": "private",
    "version": "1.4.0", "state": "approved", "publicClash": false,
    "installed": {"version": "1.3.2", "pinned": false, "updateAvailable": true}
  }],
  "totalCount": 1, "page": 1, "perPage": 50,
  "publicCatalog": {"status": "ok"}
}
```

`publicCatalog.status` is `ok`, `stale`, `unavailable` or `disabled`.

`POST /entries`:

```json
{
  "location": "https://artifacts.acme.example/plugins/acme-orders-datasource-1.4.0.zip",
  "template": {
    "url": "https://orders.acme.example", "access": "proxy",
    "basicAuth": true, "basicAuthUser": "grafana",
    "jsonData": {"timeout": 30},
    "secureJsonData": {"basicAuthPassword": "…"}
  }
}
```

Returns `201` with the entry. Runs synchronously, with a 5-minute limit. The request has no ID, version or signature fields.

`GET /entries/:uid/review` adds to the entry: `signing` (key, organization, `rootUrls`, enrolled stacks covered), `files` (path, SHA-256, source), `permissions` (service account permissions, roles, action sets, proxied routes), `hasBackend`, `dependencies`, `template` (`settings`, `secureFields`), `warnings`, and:

```json
{
  "previous": {"uid": "…", "version": "1.3.2"},
  "diff": {
    "files": {"added": [], "removed": [], "changed": []},
    "permissions": {"added": [], "removed": []},
    "template": {"added": [], "removed": [], "changed": [], "secureFieldsAdded": [], "secureFieldsRemoved": []}
  }
}
```

For a first submission `previous` is `null` and all permissions are in `added`. A changed credential value is not reported, only added or removed field names.

## This stack

All require `plugins:install`, evaluated as for the existing install route. Available in every mode.

| Method and path | Purpose |
|---|---|
| `GET /installations` | Hub-managed plugins on this stack, with a result for each server |
| `POST /installations` | Install |
| `POST /installations/:pluginId/update` | `{entryUid, acceptMajor?}` |
| `POST /installations/:pluginId/pin` | `{entryUid}`. Changes to that version if needed, including an earlier one, then pins |
| `DELETE /installations/:pluginId/pin` | Unpin |
| `POST /installations/:pluginId/template` | `{orgId, name?}`. Applies the template again as a **new** data source |
| `DELETE /installations/:pluginId` | Uninstall |
| `GET /provisioning`, `PUT /provisioning` | `{enabled, orgId?, acknowledged: true}`. When `orgId` is set, the caller must be able to create data sources there |

`POST /installations`:

```json
{"entryUid": "fdk2…", "adopt": false, "template": {"apply": true, "orgId": 1, "name": "Orders"}}
```

```json
{
  "pluginId": "acme-orders-datasource", "version": "1.4.0",
  "template": {"status": "skipped", "reason": "plugin-hub.template-forbidden"}
}
```

A template problem does not fail the install. `template.status` is `created` (with `datasourceUid`), `skipped`, `failed` or `none`.

## Account administration

All require `plugins.catalog:admin` and are **hub** routes.

| Method and path | Purpose |
|---|---|
| `GET /admin/keys`, `POST /admin/keys` | List; add `{name, publicKey}` |
| `GET /admin/keys/:keyId/impact` | Entries and stacks affected by removal |
| `POST /admin/keys/:keyId/retire`, `DELETE /admin/keys/:keyId` | Retire; remove (`?confirm=true`, otherwise `409` with the impact) |
| `GET`, `POST /admin/sources`; `PUT`, `DELETE /admin/sources/:host` | Artifact hosts. Credentials are write-only |
| `GET /admin/plugin-policies`, `PUT /admin/plugin-policies/:pluginId/internal` | Internal plugin IDs `{internal}` |
| `GET /admin/settings`, `PUT /admin/settings` | `{approvedOnly, rolloutConcurrency}` |
| `POST /admin/stacks` | `{name}`. Returns the stack token **once** |
| `POST /admin/stacks/:uid/token`, `DELETE /admin/stacks/:uid` | Replace the token; remove a stack |
| `GET /admin/audit` | Paged audit events |

Curators and account admins can also use:

| Method and path | Who | Purpose |
|---|---|---|
| `GET /stacks` | Curate or admin | Per-stack state (FR-047) |
| `GET /rollouts`, `GET /rollouts/:uid` | Curate or admin | Progress |
| `POST /rollouts/:uid/resume`, `POST /rollouts/:uid/cancel` | Curate | Control a rollout |
| `PUT /plugin-policies/:pluginId/auto-approve` | Curate | `{major}` or `{major: null}`. Public plugins only |

## Error identifiers

| `messageId` | Status | When |
|---|---|---|
| `plugin-hub.not-found` | 404 | See common rules |
| `plugin-hub.source-not-registered` | 400 | Host not registered. No request was made |
| `plugin-hub.fetch-failed` | 502 | Retrieval failed or its destination was refused. No further detail |
| `plugin-hub.limit-exceeded` | 413 | Size or file count |
| `plugin-hub.rate-limited` | 429 | Submission rate |
| `plugin-hub.signature-missing`, `.signature-invalid`, `.key-not-trusted`, `.content-modified`, `.root-url-missing`, `.archive-invalid`, `.asset-checksum-missing` | 422 | Verification |
| `plugin-hub.root-url-mismatch` | 422 | The signature does not cover this stack |
| `plugin-hub.fingerprint-mismatch` | 422 | The content is not what was approved |
| `plugin-hub.id-reserved` | 409 | ID belongs to a built-in, public or internal plugin |
| `plugin-hub.version-exists` | 409 | |
| `plugin-hub.state-conflict` | 409 | Another decision was made first. Includes the current state |
| `plugin-hub.self-approval` | 403 | |
| `plugin-hub.not-approved` | 409 | |
| `plugin-hub.major-not-accepted`, `.adoption-required`, `.dependency-missing`, `.incompatible` | 409 | |
| `plugin-hub.template-secret-exposed`, `.template-not-supported` | 400 | |
| `plugin-hub.hub-unreachable` | 503 | |

## Changes to existing APIs

| Route | Change |
|---|---|
| `POST /api/plugins/:id/install` | `409 plugin-hub.managed` for a Hub-managed plugin; `403 plugin-hub.approved-only` under that policy |
| `POST /api/plugins/:id/uninstall` | Hands a Hub-managed plugin to the Hub uninstaller, whether or not Hub is available |
| `GET /api/plugins`, `GET /api/plugins/:id/settings` | New optional field `managedByHub: true` |
