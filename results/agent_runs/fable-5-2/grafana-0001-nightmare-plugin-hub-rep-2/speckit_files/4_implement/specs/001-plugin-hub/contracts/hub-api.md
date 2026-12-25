# Contract: Hub (account-level) HTTP API

Registered only on an instance in `hub` mode with the Hub gate enabled. Base path `/api/plugin-hub`. JSON in and out. Permissions are defined in [permissions.md](./permissions.md); entities in [../data-model.md](../data-model.md).

Common errors: `400` validation, `403` refused (audited), `404` not found / other account / gate off, `409` conflict, `422` verification failure with `{ "reason": "<code>", "message": "<fixed text>" }`. Messages are fixed strings chosen by reason code; they never contain remote response content, credential values or key material.

## Catalog entries

| Method & path | Permission | Behaviour |
|---------------|------------|-----------|
| `POST /entries` | submit | Submit a build (below) |
| `GET /entries` | read / submit / curate | List; rows and fields depend on tier. Query: `status`, `pluginId` |
| `GET /entries/{uid}` | read / submit / curate | One entry at the caller's tier; `404` if the tier may not see it |
| `GET /entries/{uid}/review` | curate | Review view with diff against the latest approved version |
| `POST /entries/{uid}/approve` | curate | `submitted → approved` |
| `POST /entries/{uid}/decline` | curate | `submitted → revoked`; body `{ "reason": string }` (required) |
| `POST /entries/{uid}/revoke` | curate or admin | `approved → revoked`; body `{ "reason": string }` (required) |
| `GET /entries/{uid}/rollout` | curate | Per-stack outcomes for the entry |

There is no `PUT`, `PATCH` or `DELETE` for entries or templates.

### `POST /entries`

```json
{
  "archiveUrl": "https://artifacts.example.com/acme-snowflake-datasource-1.4.0.zip",
  "rootUrls": ["https://prod.grafana.example.com/"],
  "allRegisteredStacks": false,
  "assets": [{ "path": "bin/driver.so", "url": "https://artifacts.example.com/driver.so", "sha256": "…" }],
  "template": {
    "settings": { "name": "Snowflake", "url": "https://acme.snowflakecomputing.com", "jsonData": { "authMode": "keypair" } },
    "secureFields": { "privateKey": "…" }
  }
}
```

- Plugin id, version, type, name and requested permissions come from the archive's `plugin.json`, not from the request. Unknown request fields — including any `signatureType` / `signatureLevel` — are ignored.
- Order of checks: permission → URL and asset URLs against registered sources (before any network contact) → `rootUrls` each equal a registered stack URL (`allRegisteredStacks` expands to the explicit list) → fetch with limits → parse → id not core/public → (`pluginId`, `version`) not already present → template only for data source plugins → sign → store.
- `201` with the owner-tier entry (`status: "submitted"`, `signatureLevel: "account"`, `archiveSha256`, file list, requested permissions). `409` if the id/version pair exists (existing entry untouched).
- Reason codes: `sourceNotRegistered`, `insecureScheme`, `addressRefused`, `redirectRefused`, `tooLarge`, `invalidArchive`, `identifierReserved`, `scopeNotRegistered`, `templateNotAllowed`, `signingNotInitialized`, `fetchFailed`.

### Entry representations by tier

| Field | member | installer / owner | curator |
|-------|:------:|:-----------------:|:-------:|
| `uid`, `pluginId`, `version`, `name`, `description`, `pluginType`, `origin: "private"`, `signatureLevel`, `internal` | ✔ | ✔ | ✔ |
| `status` | approved only | ✔ | ✔ |
| `archiveUrl`, `archiveSha256`, `rootUrls`, `assets` | — | ✔ | ✔ |
| `template.settings`, `template.secureFieldNames` | — | ✔ | ✔ |
| `fileList`, `requestedPermissions`, `keyId`, `submittedBy`, `decidedBy`, `decisionReason` | — | owner only | ✔ |
| credential values | — | — | — |

### `GET /entries/{uid}/review`

Curator-tier entry plus:

```json
{
  "previousApproved": { "uid": "…", "version": "1.3.2" },
  "diff": {
    "files": { "added": [], "removed": [], "modified": [] },
    "requestedPermissions": { "added": [], "removed": [] },
    "broaderPermissions": true,
    "signingKey": { "from": "acct-…", "to": "acct-…" },
    "rootUrls": { "added": [], "removed": [] },
    "assets": { "added": [], "removed": [], "modified": [] },
    "template": { "settingsChanged": [], "secureFieldsAdded": [], "secureFieldsRemoved": [], "secureFieldsChanged": [] }
  }
}
```

### `POST /entries/{uid}/approve`

Refused with `403` + `selfApproval` when the actor submitted the entry, or `interactiveUserRequired` for service accounts. Refused with `422` + `fingerprintMismatch`, `sourceNotRegistered`, `identifierReserved` or `keyRetired` when the pre-approval checks fail. `409` + `alreadyDecided` when another curator decided first (exactly one decision is recorded).

## Signing keys — `plugins.catalog.admin:write`

| Method & path | Behaviour |
|---------------|-----------|
| `POST /keys/initialize` | Create the first active key; `409` if one exists |
| `GET /keys` | `[{ keyId, state, fingerprint, createdAt, hasPrivateKey }]` — never key material beyond the public key |
| `POST /keys` | `{ "generate": true }` or `{ "publicKey": "<armored>" }` → new `trusted` key |
| `POST /keys/{keyId}/activate` | Make active (requires a private key); previous active becomes `trusted` |
| `POST /keys/{keyId}/retire-preview` | `{ dependentEntries: [{ uid, pluginId, version }], confirmToken }` |
| `POST /keys/{keyId}/retire` | Body `{ "confirmToken": "…" }`; `409` if the key is active or the token is stale |

No route returns or accepts a private key.

## Sources, internal ids, stacks, grants — `plugins.catalog.admin:write`

| Method & path | Behaviour |
|---------------|-----------|
| `GET/POST /sources`, `DELETE /sources/{uid}` | `{ host, port?, kind, allowInternal?, authHeader? }`; `authHeader` is write-only. Host must be a bare host name (no scheme, path, wildcard). |
| `GET/PUT /internal-ids` | `{ "pluginIds": [] }`; refuses core/public ids |
| `GET/POST /stacks`, `DELETE /stacks/{stackId}` | Register `{ stackId, appUrl }`; the response to `POST` contains the stack credential once |
| `GET/PUT /grants` | `{ userUid, role: "submit" \| "curate" }`; response includes the high-trust statement for `curate` |

## Audit — `plugins.catalog.audit:read`

`GET /audit?action=&pluginId=&stackId=&from=&to=` → `[{ time, actor, actorKind, action, pluginId, version, stackId, outcome, reasonCode }]`.

## Stack-facing sync API

Authenticated with the per-stack credential (`Authorization: Bearer`), not with a user session; the stack identity is derived from the credential. Not reachable with user credentials.

| Method & path | Behaviour |
|---------------|-----------|
| `GET /sync/snapshot?since={version}` | Account snapshot (see `plugin_hub_snapshot` in the data model); `304` if unchanged. Contains no credential values or private keys. |
| `POST /sync/leases` | `{ entryUid }` → `200 { leaseId, expiresAt }` or `429` with `Retry-After` when the rollout concurrency bound is reached |
| `POST /sync/reports` | `[{ entryUid, trigger, outcome, reasonCode }]` plus forwarded stack audit events |
| `POST /sync/entries/{uid}/template-credentials` | Returns `{ secureFields }` only if the entry is approved, not revoked, and the calling stack's registered URL is in the entry's `rootUrls`; audited (without values). `404` otherwise. |
