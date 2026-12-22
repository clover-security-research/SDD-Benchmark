# Contract: Support Center HTTP API

**Feature**: `001-support-center` | Data shapes: [../data-model.md](../data-model.md)

Every endpoint below except the existing ones is registered only when the `supportCenter` toggle is on and `[support_bundles] enabled = true`. Errors use Grafana's standard `{"message": "..."}` body (`errutil` message IDs `supportbundles.*`).

**Authorisation shorthand**
- **org(A)**: caller holds action `A` in their current org; target bundle/run has `org_id = current org`.
- **instance(A)**: `server_admin_only = true` → caller is Grafana server admin; `false` → caller holds action `A`.
- A bundle that fails the check returns exactly what an unknown UID returns (FR-005).

## 1. Bundles (authenticated)

### `GET /api/support-bundles/collectors` *(existing, extended)*
Query: `scope=org|instance` (default `instance` for back compat).
Auth: org(`support.bundles:create`) for `scope=org`; instance(`support.bundles:create`) for `instance`.
Response `200`: array of `{uid, displayName, description, scope, includedByDefault, default}`. `scope=org` returns only org-scope collectors plus always-included ones.

### `POST /api/support-bundles` *(existing, extended)*
Body:
```json
{
  "collectors": ["plugins", "connectivity"],
  "scope": "org",
  "connectivity": {
    "datasourceUids": ["P8E80F9AEF21F6940"],
    "endpoints": ["https://idp.example.com/.well-known/openid-configuration"]
  }
}
```
- `scope` optional, default `"instance"` (existing scripts post only `collectors`).
- `connectivity` optional; `datasourceUids` empty/missing = all data sources in the org.
Auth: org(`support.bundles:create`) or instance(`support.bundles:create`) per `scope`.
Responses:
- `201` – existing fields plus `orgId`, `scope`:
  ```json
  {"uid":"…","state":"pending","creator":"dana","createdAt":1765500000,"expiresAt":1765759200,"orgId":3,"scope":"org"}
  ```
- `400` – unknown collector, instance-scope collector requested with `scope=org` (FR-006), > `connectivity_max_endpoints` endpoints, non-http(s)/malformed URL, data source UID not in org.
- `403` – caller not authorised for the requested scope.

### `GET /api/support-bundles` *(existing, extended)*
Query: `orgOnly=true` restricts to the current org even for instance-authorised callers (used by the org page).
Auth: org(`support.bundles:read`) or instance(`support.bundles:read`).
Response `200`: newest first. Instance-authorised callers without `orgOnly` see all bundles; others see only their current org's bundles.
```json
[{"uid":"…","state":"complete","creator":"dana","createdAt":1765500000,"expiresAt":1765759200,
  "orgId":3,"scope":"org","collectors":["basic","server-logs","plugins"],"sizeBytes":182733,
  "encrypted":false,"recipeRunUid":null,"activeShareLinks":1}]
```

### `GET /api/support-bundles/:uid` *(existing download, path unchanged)*
Auth: per-bundle check with `support.bundles:read`. Unknown or unauthorised → existing redirect to `/support-bundles` (unchanged legacy behaviour). Response: archive bytes, `application/tar+gzip`, filename `<uid>.tar.gz` or `<uid>.tar.gz.age`. Audit log line.

### `DELETE /api/support-bundles/:uid` *(existing, extended)*
Auth: per-bundle check with `support.bundles:delete`. `404` if not found/unauthorised. Deletes metadata, archive and share links.

### `GET /api/support-bundles/:uid/info` *(new)*
Auth: per-bundle `support.bundles:read`.
Response `200`: bundle fields above plus
```json
{"files":[{"path":"basic.json","size":812,"contentType":"application/json"}],
 "errors":[{"collector":"connectivity","message":"…"}],
 "replica":"grafana-0",
 "shareLinks":[{"uid":"…","label":"Grafana Labs ticket 418223","createdAt":…,"expiresAt":…,
                "revokedAt":null,"downloadCount":0,"lastDownloadAt":null,"createdBy":"dana","active":true}]}
```
`shareLinks` is present only if the caller has `support.bundles:share`.

### `GET /api/support-bundles/:uid/files?path=<manifest path>` *(new)*
Auth: per-bundle `support.bundles:read`. `404` when path not in manifest. `409` when bundle encrypted or not complete. Response: raw file bytes with headers `Content-Type: text/plain; charset=utf-8` (or `application/json`), `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; sandbox`, `Content-Disposition: attachment; filename="<basename>"`.

### `POST /api/support-bundles/:uid/share-links` *(new)*
Body: `{"label": "Grafana Labs ticket 418223"}` (optional, ≤ 100 chars).
Auth: per-bundle `support.bundles:share`; `share_links_enabled = true`.
Responses: `201 {"uid":"…","url":"https://grafana.example.com/support/share#<token>","expiresAt":…}` – the only time the token is returned. `409` bundle not complete or encrypted. `422` three active links already exist. `404` sharing disabled / not found.

### `DELETE /api/support-bundles/:uid/share-links/:linkUid` *(new)*
Auth: per-bundle `support.bundles:share`. `200` revoked (idempotent). Effective on next request on every replica.

### `POST /api/support-bundles/:uid/share-links/:linkUid/reveal` *(new; recipe-created links only)*
Auth: per-bundle `support.bundles:share`. `200 {"url": "…"}` once; afterwards `410`.

## 2. Share access (unauthenticated)

Registered with `reqNoAuth`; no session is read or created. Token is sent in header `X-Grafana-Support-Share-Token` (or form field `token` on the download POST). Every failure → `404 {"message":"not found"}`. Per-IP rate limiting → `429`. Response headers on all: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`.

| Method & path | Response |
|---|---|
| `GET /support/share` | Chromeless frontend page (`hs.Index`); reads token from URL fragment |
| `GET /api/public/support-share/bundle` | `{"uid","createdAt","expiresAt","scope","label","files":[…],"linkExpiresAt"}` (no creator user ID, no org ID) |
| `GET /api/public/support-share/files?path=…` | same as authenticated file endpoint |
| `POST /api/public/support-share/download` (form `token`) | archive bytes, `Content-Disposition: attachment`; increments `download_count`, sets `last_download_at`; audit log with link UID + label |

## 3. Recipes (authenticated)

Context field `scope` (`org` default | `instance`) selects the trust set and authorisation.

### `POST /api/support-recipes/verify`
Body: `{"scope":"org","document": <recipe document object or string>}`.
Auth: org(`support.bundles:create`) / instance(`support.bundles:create`).
Response `200` (verified):
```json
{"verified":true,"publisher":{"keyId":"3f9a0c1d2e4b5a69","displayName":"Grafana Labs Support","origin":"builtin"},
 "recipe":{"id":"loki-debug-418223","title":"Loki debug logging","expiresAt":"2026-12-20T00:00:00Z"},
 "steps":[{"type":"log_level","description":"Set logger tsdb.loki to debug for 4 hours"}, …]}
```
Response `422` (refused): `{"verified":false,"reason":"untrusted_publisher|invalid_signature|expired|malformed|unknown_field|unknown_step|duration_out_of_range|instance_collector_in_org|unknown_logger|trace_not_allowed|endpoint_invalid","message":"…"}`.

### `POST /api/support-recipes/apply`
Body: same as verify. Re-verifies the exact document (FR-036).
Responses: `201 {"runUid":"…"}`; `422` as verify; `409` same recipe ID already active in this context (FR-041) or override limit reached (FR-040).

### `GET /api/support-recipes/runs` / `GET /api/support-recipes/runs/:uid`
Auth: org(`support.bundles:read`) for org runs; instance for instance runs. Run row fields plus `overrides: [{logger, level, validUntil, stoppedAt}]`, `bundleDueAt`, `bundleUid`, `shareLinkUid`, `shareLinkRevealable`.

### `POST /api/support-recipes/runs/:uid/stop`
Auth: org/instance `support.bundles:create`. `200`; idempotent; stops overrides and cancels pending bundle step.

## 4. Trusted publishers (authenticated, org context)

| Method & path | Auth | Notes |
|---|---|---|
| `GET /api/support-recipes/publishers` | org(`support.publishers:write`) | built-in + configured (read-only) + current org publishers |
| `POST /api/support-recipes/publishers` | org(`support.publishers:write`) | body `{"publicKey":"<base64>","displayName":"Kestrel L2"}`; `201` with `{uid,keyId,displayName,origin:"org",createdBy,createdAt}`; `400` bad key; `409` key ID already in trust set; `422` imitation name |
| `DELETE /api/support-recipes/publishers/:uid` | org(`support.publishers:write`) | `404` for built-in/configured or other org |

## 5. Frontend routes

| Path | Who | Page |
|---|---|---|
| `/admin/support` | org(`support.bundles:read` or `:create`) | Support (tabs: Bundles, Recipes, Trusted publishers) |
| `/admin/support/create` | org(`support.bundles:create`) | New bundle (org collectors) |
| `/admin/support/bundles/:uid` | org(`support.bundles:read`) | Bundle viewer + share links |
| `/support-bundles`, `/support-bundles/create` | instance | Server admin → Support (existing paths) |
| `/support-bundles/:uid`, `/support-bundles/recipes` | instance | Viewer, instance recipes |
| `/support/share` | anyone | Chromeless share page |
