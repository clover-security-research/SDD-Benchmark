# Contract: Sharer, job owner and administrator endpoints (authenticated)

**Feature**: `001-shared-build-links`

All endpoints require an authenticated, non-anonymous user. POSTs need a valid crumb (session) or API-token authentication (crumb-exempt as usual via `ApiCrumbExclusion`). When the feature is disabled, all endpoints return `404`. Permission failures return `403`. Validation failures return `400` with JSON `{ "errors": { "<field>": "<message>" } }`.

## Build level: `<job URL>/<n>/shareLinks/` (`ShareLinksRunAction`)

Visible/usable when `ShareLinks.isEnabled()` && sharing allowed for job (R11) && `ShareLinks.canShare(run)` (R5).

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET | `dialog` | canShare | Dialog fragment for the "⋯" menu / sidebar **Share** (FR-001, FR-003, FR-004) |
| POST | `create` | canShare + per-section (FR-005) | Create link |
| POST | `extend` | sharer of `ref` and still canShare | Extend expiry (FR-009) |
| POST | `revoke` | sharer, or `Item.CONFIGURE` on job, or `Jenkins.ADMINISTER` | Revoke (FR-043) |
| POST | `sendTest` | canShare | Post sample card to webhook (FR-036) |
| GET | `api/json` | canShare | List live links for this build (FR-040) |

### `POST create`

Request (`application/json`; the dialog sends the same object as form field `json`):

```json
{
  "label": "Acme CM – Dec firmware",
  "sections": ["console", "tests", "artifacts", "related", "rerun"],
  "lifetimeDays": 7,
  "expiresOn": null,
  "downloadLimit": 3,
  "editableParameters": ["DEVICE"],
  "delivery": {
    "emails": ["a@example.com"],
    "webhookUrl": "https://hooks.slack.com/services/…",
    "sendWhenFinished": false
  }
}
```

Validation:
- `label` is required, 1–200 chars.
- `sections` must be a subset of the known names. A section that is disabled controller-wide or not entitled (FR-005) is rejected.
- Exactly one of `lifetimeDays` ∈ {1, 7, 14, 30} or `expiresOn` (ISO date, end of day in controller time zone) must be given. The result must be ≤ max lifetime (kept-build max if `run.isKeepLog()`).
- `downloadLimit` ∈ {null, 1, 3, 5, 10}, and only allowed with `artifacts`.
- `editableParameters` only with `rerun`. Each name must be a current String/Choice parameter definition of the job.
- `delivery.emails`: at most 20, and only if an applicable `email` delivery method exists.
- `delivery.webhookUrl` must pass `WebhookTarget.parse` (R15).
- `sendWhenFinished` only if the build is running.
- Deliveries count against the 50/hour/user limit (FR-039). A request over the limit is `429`.

Response `201 Created`, `Location: <link URL>`:

```json
{ "ref": "sl-3f9a1c0be2d4", "url": "https://res.example.com/share/<id>/", "expiresAt": 1765843200000,
  "sections": ["console"], "downloadLimit": null,
  "deliveries": [ { "method": "chat", "status": "SENT" } ] }
```

### `POST extend`

`{ "ref": "sl-…", "lifetimeDays": 14 }` or `{ "ref": "sl-…", "expiresOn": "2027-01-10" }`. New expiry ≤ max counted from today. Revoked or expired links can't be extended (`409`). Response `200` with the updated link object (as in the list).

### `POST revoke`

`{ "ref": "sl-…" }` → `200`. Idempotent. A link that is already revoked returns `200` with the original revocation info.

### `POST sendTest`

`{ "webhookUrl": "https://…" }` → `200 { "status": 200, "body": "<≤2048 bytes, plain text>" }`. Invalid target → `400 { "errors": { "webhookUrl": "Only supported chat service webhook addresses are accepted." } }`. Network error → `200 { "status": null, "error": "Connection timed out" }`. Counts against the rate limit.

### `GET api/json` (list for this build)

```json
{ "links": [ {
  "ref": "sl-…", "label": "…", "sections": ["console"], "sharer": { "id": "alice", "fullName": "Alice", "active": true },
  "createdAt": 0, "expiresAt": 0, "downloadLimit": 3, "downloadsUsed": 1, "views": 12,
  "deliveries": [ { "method": "chat", "target": "https://hooks.slack.com/…/****", "status": "FAILED", "attempts": 4, "lastError": "HTTP 404" } ],
  "url": "https://…/share/<id>/",
  "canExtend": true, "canRevoke": true
} ] }
```

`url` and `canExtend` are present only when the caller is the link's sharer (FR-040). `canRevoke` is true for the sharer, job configurers and administrators.

## Job/folder level: `<item URL>/sharedLinks/` (`ShareLinksItemAction`)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET | `` (tab) | `Item.CONFIGURE` | List live links for builds of this job (for folders: all jobs under it) (FR-041) |
| GET | `api/json` | `Item.CONFIGURE` | Same as the build list, with `job` and `build` fields per link. No `url` unless sharer |
| POST | `revoke` | `Item.CONFIGURE` | `{ "ref": "…" }` |
| POST | `configure` | `Item.CONFIGURE` | `{ "disallowSharing": true }` (FR-044) |

## Controller level: `<root>/manage/shareLinks/` (`ShareLinksManagementLink`, category SECURITY)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET | `` | `Jenkins.ADMINISTER` | Settings form plus link list (FR-042, FR-045) |
| POST | `configSubmit` | `Jenkins.ADMINISTER` | Save `ShareLinksConfiguration` (R17). Lowering the max shortens links |
| GET | `api/json?job=&sharer=&expiresBefore=&includeInactive=&page=` | `Jenkins.ADMINISTER` | Filtered list, 50/page. Each link has `sharer.active` (FR-042, US4 AS5) |
| POST | `revokeBulk` | `Jenkins.ADMINISTER` | `{ "refs": ["sl-…", …] }` (max 500 per request) → `{ "revoked": n }` |

## Global security: Configure Global Security

`ShareLinksSecurityConfiguration`: checkbox "Users with Job/Read can share builds" (`jobReadImpliesShare`, default on) (FR-002).

## Build-page integration

- The sidebar/"⋯" menu item **Share** (`symbol-share`, `Group.IN_MENU`) opens `DialogEvent.of("shareLinks/dialog")`.
- The build summary gets a **Shared links** panel (FR-040).
- The job gets a **Shared links** tab (FR-041).
- `ShareLinkCause` is shown in the build's causes (FR-032).
