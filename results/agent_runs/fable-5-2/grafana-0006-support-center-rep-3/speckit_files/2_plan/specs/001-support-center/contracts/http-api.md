# Contract: HTTP API

**Feature**: `001-support-center` | **Date**: 2026-12-26

All routes below exist only when `[support_bundles] enabled = true`. Routes and fields marked **new** exist only when the `grafana.supportCenter` toggle is on; with it off, the three existing routes behave exactly as they do today and everything new answers 404.

Terms:

- **Instance access**: the caller holds `support.bundles.instance:access`.
- **Bundle access** to a bundle: the bundle is org-scoped to the caller's current org, or the caller has instance access. Failing this check is indistinguishable from the bundle not existing.
- Errors use Grafana's standard body `{ "message": "...", "messageId": "..." }`.

## Authenticated API

### Bundles

| Method and path | Permission | Notes |
|-----------------|------------|-------|
| `GET /api/support-bundles` | `support.bundles:read` | existing; extended |
| `POST /api/support-bundles` | `support.bundles:create` | existing; extended |
| `GET /api/support-bundles/collectors` | `support.bundles:create` | existing; extended |
| `GET /api/support-bundles/:uid` | `support.bundles:read` + bundle access | existing; download |
| `DELETE /api/support-bundles/:uid` | `support.bundles:delete` + bundle access | existing |
| `GET /api/support-bundles/:uid/files` | `support.bundles:read` + bundle access | **new** |
| `GET /api/support-bundles/:uid/files/*path` | `support.bundles:read` + bundle access | **new** |
| `GET /api/support-bundles/:uid/shares` | `support.bundles:share` + bundle access | **new** |
| `POST /api/support-bundles/:uid/shares` | `support.bundles:share` + bundle access | **new** |
| `DELETE /api/support-bundles/:uid/shares/:shareUid` | `support.bundles:share` + bundle access | **new** |

#### `GET /api/support-bundles`

Query: `scope` (**new**, optional) = `org` | `instance` | `all`.

- Omitted: all bundles for callers with instance access (as today); the current org's bundles for everyone else.
- `org`: org-scoped bundles of the caller's current org.
- `instance` or `all` without instance access: 403.

Response `200`: array, newest first.

```json
[
  {
    "uid": "0c9a…",
    "state": "complete",
    "creator": "dana",
    "createdAt": 1798243200,
    "expiresAt": 1798502400,
    "orgId": 4,
    "scope": "org",
    "collectors": ["plugins", "connectivity"],
    "size": 184320,
    "encrypted": false,
    "builtBy": "grafana-2",
    "recipeRunUid": "",
    "activeShares": 1
  }
]
```

`uid`, `state`, `creator`, `createdAt`, `expiresAt` are the existing fields; the rest are **new**. `activeShares` is present only for callers holding `support.bundles:share`.

#### `POST /api/support-bundles`

Request (the existing body is still valid on its own):

```json
{
  "collectors": ["plugins", "connectivity"],
  "scope": "org",
  "connectivity": {
    "datasourceUids": ["P8E80F9AEF21F6940"],
    "endpoints": ["https://proxy.corp.example:3128/", "https://idp.example/.well-known/openid-configuration"]
  }
}
```

- `scope` (**new**, optional): omitted → `instance` for callers with instance access, `org` otherwise.
- `connectivity` (**new**, optional): `datasourceUids` empty or omitted → every data source of the bundle's org. Used only when the `connectivity` collector runs.

Response `201`: the bundle object above, with `state: "pending"`.

| Status | When |
|--------|------|
| 400 | unknown collector; a collector not allowed for the scope; more than `connectivity_max_endpoints` endpoints; an endpoint that is not `http`/`https`, is malformed or has a refused destination; a data source that is not in the bundle's org. The message names the offending entry (endpoint position and URL with user information masked). No bundle is created and no request is sent |
| 403 | `scope: "instance"` without instance access; `scope: "org"` when `org_bundles_enabled = false` |

#### `GET /api/support-bundles/collectors`

Query: `scope` (**new**, optional), same defaulting as create. Response `200`: array of collectors, each with the existing fields plus `scope` (**new**). With `scope=org`, only collectors whose scope is `org`.

#### `GET /api/support-bundles/:uid`

Unchanged for callers with bundle access: the archive, `Content-Type: application/tar+gzip`, `Content-Disposition: attachment; filename=<uid>.tar.gz` (or `.tar.gz.age`). Without bundle access, or for a bundle that is missing or not complete: the existing redirect to the bundle list, identical in both cases.

#### `DELETE /api/support-bundles/:uid`

`200` on success. `404` when the bundle does not exist or the caller lacks bundle access (**new**; today this is a 500 for a missing bundle). `409` while the bundle is `pending`. Deleting a bundle revokes all its links.

#### `GET /api/support-bundles/:uid/files`

```json
{
  "files": [
    { "path": "basic.json", "size": 912, "kind": "json" },
    { "path": "server.log", "size": 48211, "kind": "log" },
    { "path": "connectivity/summary.json", "size": 2210, "kind": "connectivity-summary" },
    { "path": "connectivity/P8E80F9AEF21F6940.har", "size": 30112, "kind": "har" },
    { "path": "db.md", "size": 20931, "kind": "text" }
  ]
}
```

`kind`: `json` | `log` | `har` | `connectivity-summary` | `text` | `binary`.

| Status | When |
|--------|------|
| 404 | no bundle access, or no such bundle |
| 409 | bundle is not `complete` (`messageId: support-bundles.not-ready`) or is encrypted (`support-bundles.encrypted`) |

#### `GET /api/support-bundles/:uid/files/*path`

`path` must equal a `path` from the list. Response `200`:

```text
Content-Type: text/plain; charset=utf-8
X-Content-Type-Options: nosniff
Content-Disposition: attachment; filename="<base name>"
Content-Security-Policy: sandbox; default-src 'none'
Cache-Control: no-store
X-Grafana-Truncated: true        (only when the file exceeds the 5 MB viewing limit)
```

`404` for a path that is not in the bundle; `415` for a `binary` file; otherwise as for the list.

### Share links

#### `POST /api/support-bundles/:uid/shares`

Request: `{ "label": "ticket 48213" }` (`label` optional, at most 64 characters, no control characters).

Response `201` — the only time the link is ever returned:

```json
{
  "uid": "sh_9f2c…",
  "label": "ticket 48213",
  "url": "https://grafana.example/support/shared/Zk3v…43 characters…",
  "createdAt": 1798243300,
  "expiresAt": 1798848100
}
```

| Status | When |
|--------|------|
| 403 | share links disabled (`messageId: support-bundles.sharing-disabled`) |
| 404 | no bundle access, or no such bundle |
| 409 | bundle not complete; bundle encrypted; three active links already (`support-bundles.share-limit`); bundle past its normal retention (`support-bundles.share-window-closed`) |

#### `GET /api/support-bundles/:uid/shares`

```json
[
  {
    "uid": "sh_9f2c…",
    "label": "ticket 48213",
    "createdBy": "dana",
    "createdAt": 1798243300,
    "expiresAt": 1798848100,
    "downloadCount": 2,
    "lastDownloadAt": 1798300000,
    "recipeRunUid": ""
  }
]
```

Active links only. Never contains the link or its fingerprint.

#### `DELETE /api/support-bundles/:uid/shares/:shareUid`

`200`; the link stops resolving immediately. `404` if the link does not belong to that bundle or the caller lacks bundle access.

### Trusted publishers (**new**)

| Method and path | Permission |
|-----------------|------------|
| `GET /api/support/publishers` | `support.publishers:read` |
| `POST /api/support/publishers` | `support.publishers:write` |
| `DELETE /api/support/publishers/:uid` | `support.publishers:write` |

All three act on the caller's current org.

`GET` response:

```json
[
  { "origin": "builtin", "displayName": "Grafana Labs Support", "publisherId": "3fa9c1d2e4b5a697", "editable": false },
  { "origin": "instance", "displayName": "Platform team", "publisherId": "77aa…", "editable": false },
  { "origin": "org", "uid": "pub_1a…", "displayName": "Kestrel L2", "publisherId": "b01c…", "addedBy": "dana", "createdAt": 1798243300, "editable": true }
]
```

`POST` request: `{ "displayName": "Kestrel L2", "publicKey": "<Base64 Ed25519 public key>" }` → `201` with the created entry.

| Status | When |
|--------|------|
| 400 | key is not a 32-byte Ed25519 public key; display name empty, too long or containing control characters |
| 409 | the key is already trusted in this org or by the instance (`support-recipes.publisher-exists`); the display name matches or imitates an instance publisher (`support-recipes.publisher-name-reserved`) |

`DELETE`: `200`; `404` for an entry that is not an org publisher of the current org.

### Recipes (**new**)

| Method and path | Permission |
|-----------------|------------|
| `POST /api/support/recipes/verify` | `support.bundles:create` |
| `POST /api/support/recipes/apply` | `support.bundles:create` |
| `GET /api/support/recipes/runs` | `support.bundles:read` |
| `GET /api/support/recipes/runs/:uid` | `support.bundles:read` |
| `POST /api/support/recipes/runs/:uid/stop` | `support.bundles:create` |
| `POST /api/support/recipes/runs/:uid/reveal-share` | `support.bundles:share` |

Every request carries or accepts `scope` = `org` (default) | `instance`; `instance` requires instance access. Runs are found only in the place they were applied; anywhere else they are 404.

#### `POST /api/support/recipes/verify` and `/apply`

Request (identical for both; `apply` verifies again from scratch):

```json
{ "scope": "org", "recipe": { "recipe": "<Base64>", "keyId": "3fa9c1d2e4b5a697", "signature": "<Base64>" } }
```

The body is limited to 128 KB.

`verify` response `200`:

```json
{
  "recipeId": "loki-debug-48213",
  "title": "Loki debug logs for ticket 48213",
  "expiresAt": "2027-01-05T00:00:00Z",
  "publisher": { "displayName": "Grafana Labs Support", "publisherId": "3fa9c1d2e4b5a697", "origin": "builtin" },
  "steps": [
    { "type": "log_level", "logger": "tsdb.loki", "level": "debug", "durationMinutes": 240 },
    { "type": "endpoint", "url": "https://loki-gateway.internal.example/ready" },
    { "type": "bundle", "afterMinutes": 240, "collectors": ["plugins", "connectivity"], "skippedCollectors": ["settings"], "share": true, "shareAvailable": true }
  ]
}
```

The frontend turns each step into a sentence; the server sends data, not prose. `skippedCollectors` are collectors the recipe names that are not allowed in this scope. `shareAvailable` is false when sharing is disabled, bundles are encrypted or the caller may not share.

`apply` response `201`: the run object below.

| Status | `messageId` | When |
|--------|-------------|------|
| 400 | `support-recipes.malformed` | not a valid envelope or recipe, too large, unknown field |
| 400 | `support-recipes.unsupported-step` | unknown step type or value, unknown collector, invalid endpoint |
| 400 | `support-recipes.expired` | `expiresAt` has passed |
| 403 | `support-recipes.unknown-publisher` | no publisher with that identifier is trusted here |
| 403 | `support-recipes.bad-signature` | signature does not verify against the publisher's key |
| 403 | `support-recipes.log-level-needs-instance-publisher` | `log_level` step in a recipe verified through an org publisher |
| 409 | `support-recipes.already-running` | `apply` only: the same recipe is running in the same place |

A refused recipe changes nothing on the server.

#### Run object

```json
{
  "uid": "run_5b…",
  "orgId": 4,
  "recipeId": "loki-debug-48213",
  "title": "Loki debug logs for ticket 48213",
  "publisher": { "displayName": "Grafana Labs Support", "publisherId": "3fa9c1d2e4b5a697", "origin": "builtin" },
  "appliedBy": "dana",
  "appliedAt": 1798243300,
  "state": "running",
  "steps": [
    { "type": "log_level", "logger": "tsdb.loki", "level": "debug", "state": "active", "endsAt": 1798257700 },
    { "type": "bundle", "state": "pending", "dueAt": 1798257700 }
  ],
  "bundleUid": "",
  "share": { "state": "none" },
  "note": ""
}
```

`share.state`: `none` | `pending` | `ready` (a link exists and has not been revealed) | `revealed` | `unavailable` (with the reason in `note`). `share` is present only for callers holding `support.bundles:share`.

`POST …/stop` → `200` with the run; all its log-level steps become `ended_early`. `POST …/reveal-share` → `200 { "url": "https://…/support/shared/…" }` once; `409` afterwards.

## Public API (no authentication) — **new**

Registered without authentication. Every response carries `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow` and `Cache-Control: no-store`. No cookies are read or set.

| Method and path | Result |
|-----------------|--------|
| `GET /support/shared/:token` | the application shell; identical for every token |
| `GET /api/support/shared/:token` | bundle summary and file list |
| `GET /api/support/shared/:token/files/*path` | one file, same headers and rules as the authenticated file route |
| `GET /api/support/shared/:token/download` | the archive; increments the download count |

`GET /api/support/shared/:token` response `200`:

```json
{
  "bundleCreatedAt": 1798243200,
  "linkExpiresAt": 1798848100,
  "size": 184320,
  "files": [ { "path": "basic.json", "size": 912, "kind": "json" } ]
}
```

No creator, org, label or instance information is returned.

**Unavailable links.** A token that is unknown, malformed, expired or revoked, whose bundle is deleted, incomplete or encrypted, or any token while share links or the toggle are off, gets exactly:

```text
404 Not Found
{ "message": "Shared bundle is not available", "messageId": "support-bundles.share-unavailable" }
```

**Rate limit.** After 10 unavailable answers within a minute from one client address, further requests from that address to these routes get `429` until the window passes, whatever token they carry.

**Logging.** The token never appears in the server log, traces or metrics labels; the path is logged as `/support/shared/<redacted>`.
