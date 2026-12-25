# Contract: Support Bundles HTTP API

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) R-09, R-10, R-11

This is the external interface for the Organization Support page, the Server admin page, the anonymous share page and the recipe pages. It extends the existing `/api/support-bundles` resource. All paths are JSON unless noted. Every route is registered only when the `supportCenter` toggle is on, except the existing routes, which keep their behaviour when it is off (FR-038).

## Conventions

- **Auth**: Signed-in routes use the existing session or API key. The `shared/*` routes are anonymous and authorise only by the token in the path (FR-018, FR-037).
- **Org**: Signed-in routes act on the user's current organization. The instance scope is only reachable through the scope rule below.
- **Errors**: `{ "message": string }` with the HTTP status. Share errors use 404 with `"not found or expired"` for every refusal, so existence is not revealed.
- **Scope gate**: `scope = instance` needs `GrafanaAdmin` when `server_admin_only = true`, otherwise the action permission. `scope = organization` needs the action permission in the current org (research R-09).
- **Permissions** (existing and new): `support.bundles:read|create|delete` (existing), `support.bundles:share` (new), `support.publishers:manage` (new) (FR-035).

## 1. Bundles

### `GET /api/support-bundles`

- Permission: `support.bundles:read`.
- Query: `scope` optional (`organization` default for non-GrafanaAdmin callers, `instance` default for GrafanaAdmin callers on the server page). For non-GrafanaAdmin callers, `scope=instance` returns 403.
- Response `200`: array, newest first. Each item:

```json
{
  "uid": "b3c1...",
  "state": "complete",
  "creator": "dana",
  "createdAt": 1766500000,
  "expiresAt": 1766759200,
  "size": 482113,
  "scope": "organization",
  "organizationId": 4,
  "collectors": ["basic", "server-logs", "connectivity"],
  "encrypted": false,
  "replica": "grafana-2",
  "shareStatus": { "activeLinks": 1, "maxLinks": 3 }
}
```

- `tarBytes` is never returned (existing behaviour).
- Legacy bundles without `organizationId` appear with `"scope": "instance"` and `"organizationId": 0` (FR-040).

### `POST /api/support-bundles`

- Permission: `support.bundles:create`, plus the scope gate for the requested `scope`.
- Request (all fields optional except as noted):

```json
{
  "collectors": ["plugins", "connectivity"],
  "scope": "organization",
  "extraUrls": ["https://proxy.example.internal/health"],
  "dataSourceUids": ["prom-1", "loki-1"]
}
```

- Legacy request `{ "collectors": [...] }` keeps working (FR-005, SC-009).
- Validation: `extraUrls` at most `connectivity_max_endpoints` (default 10), each a valid `http` or `https` URL (spec US3 scenario 4). Invalid input returns `400` with the first problem named.
- Response `201`: the bundle object above with `state: "pending"`. The response includes `scope` and `organizationId` (FR-005).
- Always-included collectors (`basic`, `server-logs`) are added regardless of `collectors` (FR-004).

### `GET /api/support-bundles/:uid`

- Permission: `support.bundles:read` and the scope gate.
- Returns the archive (`application/tar+gzip`) when `state = complete`, as today. For encrypted bundles, the `.tar.gz.age` attachment name is used.
- Existing redirect behaviour for missing or incomplete bundles is unchanged.

### `DELETE /api/support-bundles/:uid`

- Permission: `support.bundles:delete` and the scope gate.
- Revokes all share links of the bundle, then removes it (FR-021). Refused with `409` while `pending` (existing behaviour).

### `GET /api/support-bundles/:uid/files`

- Permission: `support.bundles:read` and the scope gate.
- Lists file names and sizes inside the archive, for the viewer. Refused with `409` for encrypted bundles (FR-016).

### `GET /api/support-bundles/:uid/files/:name`

- Permission: as above.
- Returns one file, `Content-Type` set by kind: `text/plain; charset=utf-8` for JSON and logs, `application/json` for HAR and summary. The viewer renders as text only. Refused with `409` for encrypted bundles.

### `GET /api/support-bundles/collectors`

- Permission: `support.bundles:create`.
- Response `200`: each collector with `uid`, `displayName`, `description`, `scope`, `alwaysIncluded`, `includedByDefault`. Organization pages receive only `scope = organization` collectors (FR-003).

## 2. Shares

### `POST /api/support-bundles/:uid/shares`

- Permission: `support.bundles:share` and the scope gate.
- Request: `{ "label": "Ticket 1234" }` (label optional, at most 120 characters).
- Response `201`:

```json
{
  "id": 17,
  "label": "Ticket 1234",
  "createdAt": 1766500100,
  "expiresAt": 1767104900,
  "downloadCount": 0,
  "lastDownloadedAt": null,
  "url": "https://grafana.example.com/support/shared/<token>"
}
```

- `url` is returned **only in this response** (FR-017). It is never returned again.
- Refused with `409` when: bundle not `complete`; bundle encrypted (FR-016); `share_links_enabled = false`; three active links already exist (FR-019, US2 scenario 5). The 409 message names the limit.

### `GET /api/support-bundles/:uid/shares`

- Permission: `support.bundles:read` and the scope gate.
- Returns each link: `id`, `label`, `createdAt`, `expiresAt`, `revokedAt`, `downloadCount`, `lastDownloadedAt` (FR-020). No token, no URL.

### `DELETE /api/support-bundles/:uid/shares/:linkId`

- Permission: `support.bundles:share` and the scope gate.
- Sets `revokedAt` immediately (FR-021, SC-005). `204` on success, idempotent.

## 3. Anonymous share access

These routes are outside the signed-in group. They never call the RBAC middleware.

### `GET /api/support-bundles/shared/:token`

- Response `200`: `{ "label", "createdAt", "expiresAt", "bundle": { "uid", "createdAt", "size" }, "files": [{ "name", "size", "kind" }] }`. `kind` is `json`, `log`, `har`, `summary` or `other`.
- Refused with `404 "not found or expired"` for: unknown token, revoked, expired (7 days from creation, FR-022), bundle deleted, bundle not complete, bundle encrypted.

### `GET /api/support-bundles/shared/:token/files/:name`

- Same refusal rules. Returns one file as text. Increments nothing.

### `GET /api/support-bundles/shared/:token/download`

- Same refusal rules. Returns the archive. Increments `downloadCount`, sets `lastDownloadedAt`, and increments the share-download metric (R-12). Does **not** change `expiresAt` (FR-022).
- Headers: `Content-Type: application/tar+gzip`, `Content-Disposition: attachment; filename=<uid>.tar.gz`, `Cache-Control: no-store`.

## 4. Recipes

### `POST /api/support-bundles/recipes`

- Permission: `support.bundles:create` at org scope. For the instance page, the scope gate with `scope = instance` (FR-032).
- Request: `{ "scope": "organization" | "instance", "document": <recipe object> }` (the recipe as pasted or uploaded as JSON; see contracts/recipe-format.md).
- Verification and validation run before anything is applied (FR-025). Refusals: `400` for malformed, unknown logger or level, duration over 1,440 minutes, bad endpoint URL; `403` for unknown publisher or signature failure; `410` for expired. The message names the failing step and the logger when relevant (spec edge case).
- Response `201` for a new run, or `200` with the existing run when the same `recipe.id` was already applied in this org (FR-034). Body is the run status below.
- Verification result is shown before application: the frontend first calls `POST /api/support-bundles/recipes?dryRun=true`, which returns the plain-language steps and the label `Verified · <publisher display name>` without applying (US5 scenario 1).

### `GET /api/support-bundles/recipes`

- Permission: `support.bundles:read` and scope gate.
- Response: runs for the scope, newest first.

### Run status object

```json
{
  "id": 9,
  "recipeId": "support-2026-1234",
  "title": "Debug logging for the query path",
  "publisher": { "identifier": "3f9a1c0b7d2e4a10", "displayName": "Grafana Labs Support", "source": "builtin" },
  "state": "active",
  "appliedBy": "dana",
  "appliedAt": 1766500200,
  "expiresAt": 1766586600,
  "steps": [
    { "index": 0, "type": "log_level", "logger": "tsdb.prometheus", "level": "debug",
      "endsAt": 1766514600, "state": "applied", "error": null },
    { "index": 1, "type": "bundle", "afterMinutes": 30, "share": true,
      "dueAt": 1766502000, "state": "scheduled", "bundleUid": null, "shareUrlAvailable": false }
  ],
  "replicas": { "total": 3, "applied": 3, "failed": 0 }
}
```

- `replicas` is derived from the override rows and reported per run, so the card can show a failure on one replica (spec edge case).

### `POST /api/support-bundles/recipes/:runId/stop`

- Permission: same as apply.
- Restores every override of the run and cancels a scheduled bundle step (FR-033). Idempotent: a second call returns `200` with the same state (spec edge case).
- Response `200`: run status.

## 5. Publishers

### `GET /api/support-bundles/publishers`

- Permission: `support.publishers:manage` for org list. Also returns built-in and instance publishers marked `readOnly: true`.
- Response: `[{ "identifier", "displayName", "source": "builtin" | "instance" | "organization", "readOnly", "createdAt"? }]`. The identifier is always computed from the key (FR-027).

### `POST /api/support-bundles/publishers`

- Permission: `support.publishers:manage`.
- Request: `{ "displayName": "Acme L2", "publicKey": "<base64 of 32 bytes>" }`.
- Response `201`: the publisher. `400` for a key that is not 32 bytes, `409` when the identifier already exists in this org.
- Usable in this org only (US6 scenario 1).

### `DELETE /api/support-bundles/publishers/:identifier`

- Permission: `support.publishers:manage`. Only org publishers can be removed here; built-in and instance publishers return `403`.
- After removal, recipes signed by it are refused. Applied runs keep their recorded state (US6 scenario 4). `204` on success.

## 6. Status codes used

| Code | Meaning |
|---|---|
| 200 | Read, or existing run returned |
| 201 | Created |
| 204 | Deleted or revoked (idempotent) |
| 400 | Validation failure, message names the field |
| 403 | Permission or scope gate refused |
| 404 | Not found, or any share refusal (`not found or expired`) |
| 409 | State conflict (pending bundle, encrypted bundle, share limit, duplicate publisher) |
| 410 | Recipe expired |
| 500 | Unexpected error (existing behaviour; message generic, details logged) |

## 7. Metrics and logs produced by these routes

- Metric `grafana_support_bundle_creation_duration_seconds{scope}` on create completion (R-12).
- Metric `grafana_support_bundle_share_downloads_total` on each successful share download (R-12).
- One Info log line per create, download, share, delete, apply and stop, with `bundleId`, `orgId`, `userLogin`, and `shareLabel` for shares (FR-041). No token, no URL, no recipe secret in logs.
