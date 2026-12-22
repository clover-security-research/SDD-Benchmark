# Contract: HTTP API

**Feature**: `001-support-center` | Related: [data-model.md](../data-model.md), [configuration.md](./configuration.md)

General rules:
- All endpoints except the existing `/api/support-bundles*` routes return **404** when the `supportCenter` toggle is off. The existing routes keep today's behaviour.
- Authenticated endpoints use RBAC through `ac.Middleware` (actions in [configuration.md](./configuration.md)), **plus** a per-bundle check (R-03). A per-bundle authorisation failure returns exactly the same response as a missing bundle.
- Errors use Grafana's standard `{"message": "...", "messageId"?: "...", "error"?: "..."}` body.
- Times are Unix seconds in legacy-compatible fields (`createdAt`, `expiresAt`) and RFC3339 strings in new nested objects.

## Common schemas

```jsonc
// Bundle (list item / create response)
{
  "uid": "8d0c…",                // existing
  "state": "pending|complete|error|timeout", // existing
  "creator": "dana",             // existing
  "createdAt": 1765500000,       // existing
  "expiresAt": 1765759200,       // existing
  "orgId": 3,                    // NEW (0 = instance-wide)
  "scope": "org|instance",       // NEW
  "collectors": ["basic","server-log","plugins","connectivity"], // NEW
  "size": 482113,                // NEW (bytes, 0 while pending)
  "encrypted": false,            // NEW
  "errorReason": null,           // NEW
  "recipeRunUid": null,          // NEW
  "shares": [ShareLink]          // NEW (only for callers with share permission; otherwise omitted)
}

// ShareLink (never contains the token, except the one-time create response)
{ "uid": "…", "label": "Grafana Labs ticket 418223", "createdBy": "dana",
  "createdAt": "2026-12-12T10:00:00Z", "expiresAt": "2026-12-19T10:00:00Z",
  "revokedAt": null, "downloadCount": 2, "lastDownloadAt": "2026-12-12T11:02:00Z",
  "active": true }

// Collector (GET …/collectors)
{ "uid": "connectivity", "displayName": "Connectivity check", "description": "…",
  "scope": "org", "includedByDefault": false, "default": true }

// FileEntry
{ "path": "connectivity/summary.json", "size": 2312, "kind": "json|text|har|summary|binary" }

// FileContent
{ "path": "…", "kind": "har", "size": 120394, "truncated": false,
  "encoding": "utf8|base64", "content": "…" }
```

## 1. Org context: `/api/org/support` (current org from session)

| Method & path | RBAC (in current org) | Request | Success | Notes |
|---|---|---|---|---|
| `GET /api/org/support/collectors` | `support.bundles:create` | – | 200 `Collector[]` (org-scoped + always-included only) | FR-004 |
| `GET /api/org/support/bundles` | `support.bundles:read` | – | 200 `Bundle[]`, `org_id = current org`, newest first | FR-010 |
| `POST /api/org/support/bundles` | `support.bundles:create` | `{"collectors": string[], "endpoints"?: string[], "datasources"?: string[]}` | 201 `Bundle` (`scope:"org"`) | 400 if any collector is instance-scoped and not always-included (message names it), an endpoint is invalid (message names the entry and reason), there are more than `connectivity_max_endpoints` endpoints, or a data source UID is not in this org. 403/404 if `org_bundles_enabled=false`. |
| `GET /api/org/support/bundles/:uid` | `support.bundles:read` | – | 200 `Bundle` | 404 for other org or instance bundles |
| `GET /api/org/support/bundles/:uid/archive` | `support.bundles:read` | – | 200 `application/tar+gzip` (or `.age`) attachment | Audit `bundle_downloaded` |
| `DELETE /api/org/support/bundles/:uid` | `support.bundles:delete` | – | 200 `{"message":"successfully removed the support bundle"}` | 409 while pending |
| `GET /api/org/support/bundles/:uid/files` | `support.bundles:read` | – | 200 `{"files": FileEntry[]}` | 409 `bundle is encrypted` (FR-024) |
| `GET /api/org/support/bundles/:uid/files/content?path=<p>` | `support.bundles:read` | – | 200 `FileContent` | Headers: `Content-Type: application/json`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox; default-src 'none'`. 404 for an unknown path. |
| `GET /api/org/support/bundles/:uid/shares` | `support.bundles:share` | – | 200 `ShareLink[]` | |
| `POST /api/org/support/bundles/:uid/shares` | `support.bundles:share` | `{"label"?: string}` | 201 `ShareLink & {"token": "gsb_…", "url": "<root_url>/support/share#gsb_…"}` | Token returned **once**. 409 `bundle not complete`, 409 `maximum of 3 active share links reached`, 403 `share links are disabled`. Audit `bundle_shared`. |
| `DELETE /api/org/support/bundles/:uid/shares/:shareUid` | `support.bundles:share` | – | 200 | Audit `share_revoked` |
| `GET /api/org/support/datasources` | `support.bundles:create` | – | 200 `[{uid,name,type}]` for the current org | Picker source. Lists names only, without needing `datasources:read`. |

## 2. Instance context (server admin page)

Existing routes are unchanged in shape. The instance-eligibility check is added (`IsGrafanaAdmin || !server_admin_only`). Ineligible callers get 403 on list/create and "not found" on per-bundle routes.

| Method & path | RBAC | Notes |
|---|---|---|
| `GET /api/support-bundles/collectors` | `support.bundles:create` | **All** collectors, with the new `scope` field |
| `GET /api/support-bundles/` | `support.bundles:read` | **All** bundles (org + instance) with `scope`/`orgId` (FR-010, US2-5) |
| `POST /api/support-bundles/` | `support.bundles:create` | Legacy body `{"collectors":[…]}` still works (FR-009). Optional `endpoints`, `datasources` (UIDs resolved in the caller's current org for connectivity). Always creates `scope:"instance"`. |
| `GET /api/support-bundles/:uid` | `support.bundles:read` | **Existing download address** (archive stream). Works for instance bundles and, for eligible server admins, for any bundle. Org admins may also download **their own org's** bundles here (same per-bundle check). Unauthorised and missing bundles both redirect to `/support-bundles`, as today. |
| `DELETE /api/support-bundles/:uid` | `support.bundles:delete` | Per-bundle check added |
| `GET /api/support-bundles/:uid/files`, `…/files/content?path=` | `support.bundles:read` | Same contract as the org routes |
| `GET/POST /api/support-bundles/:uid/shares`, `DELETE …/shares/:shareUid` | `support.bundles:share` | Same contract as the org routes |

## 3. Public share API (no session; token in header)

All requests must send `X-Grafana-Support-Share-Token: gsb_<43 chars>`. The token is never accepted in the path or query. Responses carry `Referrer-Policy: no-referrer` and `Cache-Control: no-store`. Every invalid, expired, revoked, disabled or deleted case returns **404 `{"message":"link not found or no longer valid"}`** (FR-031). Rate limiting returns 429 (R-12).

| Method & path | Success | Notes |
|---|---|---|
| `GET /api/public/support/share` | 200 `{"bundle": {uid, createdAt, scope, encrypted, size, collectors}, "label": "…", "expiresAt": "…", "files": FileEntry[] \| null}` | `files` is null for encrypted bundles (edge case). No org name, user list or other instance data. |
| `GET /api/public/support/share/files/content?path=<p>` | 200 `FileContent` | 409 if encrypted. Same safety headers as the org route. |
| `GET /api/public/support/share/archive` | 200 archive stream | Increments `download_count`, sets `last_download_at`, audit `bundle_downloaded` with actor `share link` and the link label. Never changes `expiresAt`. |

## 4. Recipes and publishers

Org context base: `/api/org/support`. Instance context base: `/api/admin/support` (requires `IsGrafanaAdmin`, or instance eligibility, as for bundles).

| Method & path | RBAC | Request | Success / errors |
|---|---|---|---|
| `POST {base}/recipes/verify` | `support.bundles:create` | Raw recipe document (JSON, ≤ 64 KB) | 200 `VerifyResult` (below). 400 for malformed/oversized/unknown step types (checked before the signature). 422 `{"reason":"unknown_publisher\|bad_signature\|expired\|invalid"}` with a clear message. Nothing is applied. |
| `POST {base}/recipes/runs` | `support.bundles:create` | Raw recipe document | 201 `RecipeRun`. Verifies again server-side and refuses if any step is not allowed in this context (US6-8). 409 `{"message":"recipe already running","runUid":"…"}` (FR-039). Audit `recipe_applied`. |
| `GET {base}/recipes/runs` | `support.bundles:read` | – | 200 `RecipeRun[]` for this context, newest first |
| `GET {base}/recipes/runs/:uid` | `support.bundles:read` | – | 200 `RecipeRun` |
| `POST {base}/recipes/runs/:uid/stop` | `support.bundles:create` | – | 200 `RecipeRun` (`state:"stopped"`). Audit `recipe_stopped`. |
| `GET {base}/publishers` | `support.bundles.publishers:read` (org) / server admin (instance) | – | 200 `Publisher[]`: builtin + instance (+ org publishers in org context) |
| `POST /api/org/support/publishers` | `support.bundles.publishers:write` | `{"displayName": string, "publicKey": string /* base64 raw or SPKI */}` | 201 `Publisher`. 400 for an invalid key or an imitating name. 409 if the key ID already exists in this context. |
| `DELETE /api/org/support/publishers/:keyId` | `support.bundles.publishers:write` | – | 200. Builtin and instance publishers cannot be deleted (404). |

```jsonc
// VerifyResult
{ "verified": true,
  "publisher": { "keyId": "3f2a9c0d1e4b5a67", "displayName": "Grafana Labs Support", "kind": "builtin|instance|org", "orgAdded": false },
  "recipe": { "id": "…", "title": "…", "expires": "2026-12-20T00:00:00Z", "digest": "<sha256 hex>" },
  "steps": [ { "index": 0, "type": "logLevel", "description": "Raise logger \"tsdb.loki\" to debug for 4 hours (this org only)", "allowed": true, "reason": null } ],
  "applicable": true,                     // false if any step is not allowed here
  "alreadyRunning": null | { "runUid": "…" } }

// RecipeRun
{ "uid": "…", "orgId": 3, "scope": "org", "recipeId": "…", "title": "…",
  "publisher": { "keyId": "…", "displayName": "…", "kind": "org", "orgAdded": true },
  "appliedBy": "dana", "appliedAt": "…", "state": "active|completed|stopped",
  "propagationNote": "Changes reach all servers within 10 seconds",
  "steps": [ { "index": 0, "type": "logLevel", "description": "…", "state": "active|ended",
               "endsAt": "…", "endedReason": null | "expired|stopped|restart|org_deleted" },
             { "index": 3, "type": "bundle", "state": "scheduled|running|done|failed|skipped|cancelled",
               "runAt": "…", "bundleUid": null, "shareUrl": null, "shareError": null | "You do not have permission to share bundles; a share link could not be created" } ] }

// Publisher
{ "keyId": "…", "displayName": "Kestrel L2", "kind": "org", "orgAdded": true, "createdBy": "dana", "createdAt": "…" }
```

`RecipeRun.steps[].shareUrl` is returned **once**, to the applying user, on the first `GET …/runs/:uid` or `GET …/runs` after the bundle step has created the link. Until then, the token is held only as ciphertext in `support_recipe_run.pending_share_token` (encrypted with the Grafana secrets service), and it is cleared in the same transaction that returns it. After that, only `shareUid` is present and the link appears in the bundle's share list without its token. This keeps "shown once" (FR-025), satisfies US6-7 and works on any replica.

## 5. Frontend pages served by the backend (`httpServer.Index`)

| Path | Access |
|---|---|
| `/admin/support`, `/admin/support/*` | `support.bundles:read` or `:create` in the current org, toggle on, `org_bundles_enabled` |
| `/support-bundles`, `/support-bundles/*` | Existing (instance page) |
| `/support/share` | **No auth** (`reqNoAuth`), toggle on. The response sets `Referrer-Policy: no-referrer`. |
