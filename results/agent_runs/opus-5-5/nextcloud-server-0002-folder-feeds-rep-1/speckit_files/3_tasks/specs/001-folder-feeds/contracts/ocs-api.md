# Contract: OCS API for links and feeds

**Feature**: `001-folder-feeds` | Implements FR-001–FR-005, FR-013–FR-023, FR-027, FR-041

- Base: `/ocs/v2.php/apps/files/api/v1` (requests need the header `OCS-APIRequest: true`; responses use the OCS envelope `{"ocs":{"meta":…,"data":…}}`; only `data` is shown below).
- Controllers: `OCA\Files\Controller\LinkApiController`, `OCA\Files\Controller\FeedApiController` (extend `OCSController`, routes declared with `#[ApiRoute]`, `#[NoAdminRequired]`, OpenAPI annotations, types in `ResponseDefinitions.php` → `apps/files/openapi.json` regenerated).
- Authentication: logged-in user (session, app password). There is **no** `#[PublicPage]`: public share visitors get `401` from the framework.
- Feature switches: when *Allow add from link* is off, every endpoint below returns `403 {"message":"feature_disabled"}`. When only *Allow feeds* is off, the feed endpoints return the same, and `POST /links` with `keep_up_to_date` set is refused.
- Permission errors: `404` when the folder or feed is not visible to the user at all (no information leak); `403` when it is visible but the user lacks the needed rights (read-only, Team folder/external for feeds, federated share).
- Rate limit: `#[UserRateLimit(limit: 30, period: 60)]` on mutating endpoints, `limit: 120` on `links/check`.

## Shared types

```jsonc
// FilesFeed (ResponseDefinitions: FilesFeed)
{
  "id": 42,
  "folder_id": 1234,
  "display_name": "Nightly report",
  "url": "https://jenkins.nordwind.internal/job/nightly/lastSuccessfulBuild/artifact/report.pdf",
  "source_host": "jenkins.nordwind.internal",
  "network_class": "internal",            // "public" | "internal"
  "file_name": "report.pdf",
  "file_id": 5678,                        // null until first successful write
  "schedule": {
    "type": "triggered",                  // "hourly" | "daily" | "weekly" | "triggered"
    "time": null,                         // "HH:MM" for daily/weekly
    "weekday": null                       // 1..7 for weekly
  },
  "auth_type": "basic",                   // "none" | "basic" | "bearer"
  "has_credentials": true,
  "has_signing_secret": false,
  "trigger_url": "https://cloud.example.com/index.php/apps/files/feeds/42/trigger/Ab3…",  // only for triggered feeds
  "paused": false,
  "paused_reason": null,                  // "user" | "failures" | "creator_lost_access" | "creator_deleted" | "folder_missing"
  "failure_count": 0,
  "last_run": { "at": 1765540000, "result": "updated", "size": 1048576 },  // null if never run
  "next_run_at": null,
  "running": false,
  "creator": { "id": "jakob", "display_name": "Jakob" },
  "created_at": 1765500000,
  "updated_at": 1765530000
}
```

Fields that are **never** returned: username, password, token, signing secret, trigger token hash.

```jsonc
// FilesFeedAuthInput: write-only
{ "type": "none" }
{ "type": "basic", "username": "svc", "password": "…" }
{ "type": "bearer", "token": "…" }
```

```jsonc
// FilesFeedScheduleInput
{ "type": "hourly" } | { "type": "daily", "time": "07:00" } | { "type": "weekly", "weekday": 1, "time": "07:00" } | { "type": "triggered" }
```

---

## POST `/links/check`: check an address and suggest a name

Request:
```json
{ "folder_id": 1234, "url": "https://example.org/report.pdf", "auth": { "type": "none" } }
```
`auth` is optional; it is only used when the HEAD request requires it.

200:
```jsonc
{
  "url_ok": true,
  "reason": null,                  // "scheme" | "credentials_in_url" | "unreachable_address" | "invalid_url" | "dns"
  "message": null,                 // localised, e.g. "This address can't be reached from Nextcloud"
  "network_class": "public",
  "suggested_name": "report.pdf",
  "announced_size": 5242880,       // null if unknown
  "too_large": false,
  "feeds_allowed": true,           // feeds on, user has feed rights, folder not Team/external
  "allowed_schedules": ["hourly","daily","weekly","triggered"]
}
```
The check is the full address policy (R2), including DNS. The HEAD request follows the same redirect and credential rules as a run. A HEAD failure does not make `url_ok` false (many servers reject HEAD); the name then falls back to the URL path.

Errors: 400 missing fields; 403/404 folder rules (needs CREATE permission).

## POST `/links`: add a file from a link (optionally create a feed)

Request:
```jsonc
{
  "folder_id": 1234,
  "url": "https://example.org/report.pdf",
  "file_name": "report.pdf",             // optional; else suggested name
  "auth": { "type": "none" },            // optional
  "keep_up_to_date": false,
  // when keep_up_to_date = true:
  "display_name": "Report",
  "schedule": { "type": "daily", "time": "07:00" },
  "signing_secret": null                 // optional, triggered feeds only
}
```

- `keep_up_to_date = false` → 202 `{ "link": { "id": 77, "status": "queued", "file_name": "report.pdf" } }`
- `keep_up_to_date = true` → 201 `{ "feed": FilesFeed }`, and the first run is queued immediately (FR-018).

Errors: 400 `{ "message": …, "field": "url"|"file_name"|"schedule"|"auth"|"display_name"|"signing_secret" }` (validation, address refused, schedule below minimum interval, too large announced size); 403 (no CREATE permission, or feed rights missing, Team folder/external storage, feeds off); 404 folder.

## GET `/links/{id}`: progress of a one-off link

Only for the user who added it. 200:
```json
{ "id": 77, "status": "running", "file_name": "report.pdf", "bytes": 1048576, "total": 5242880, "result": null, "file_id": null }
```
`status`: `queued` | `running` | `done` | `failed`. `result` uses the run result codes in [data-model.md](../data-model.md). 404 for other users or after cleanup.

## GET `/folders/{folderId}/feeds`: list a folder's feeds

200 `{ "feeds": FilesFeed[] }` (only `kind = feed`, FR-021). Needs feed rights (403 for read-only members, FR-002).

## GET `/feeds/{id}`

200 `{ "feed": FilesFeed }`.

## PUT `/feeds/{id}`: edit

Partial update; any of `display_name`, `url`, `file_name`, `schedule`, `auth`, `signing_secret` (`""` removes it). Credential retention follows the table in [data-model.md](../data-model.md#credential-retention-on-edit-fr-023-us3-as2as3).

200:
```json
{ "feed": FilesFeed, "credentials_cleared": false }
```
400 validation; 403 rights / feeds off.

## DELETE `/feeds/{id}`

200 `{}`. The feed's file is kept (FR-026).

## POST `/feeds/{id}/run`: Run now

202 `{ "run": "queued" }`. 409 `{ "message": "paused" }` if the feed is paused.

## POST `/feeds/{id}/pause`, POST `/feeds/{id}/resume`

200 `{ "feed": FilesFeed }`. Resume of a feed paused with `creator_lost_access`/`creator_deleted` makes the caller the creator (FR-037). Resume resets `failure_count` and recomputes `next_run_at`. Resume of a `triggered` feed is allowed even without a schedule.

## POST `/feeds/{id}/trigger-token`: regenerate trigger token

Triggered feeds only. 200 `{ "feed": FilesFeed }` with the new `trigger_url`; the old URL answers 404 from then on (FR-027).

---

## Permission matrix (server-enforced)

| Actor | check / add link | list / view / edit / run / pause / resume / delete / regen token | create feed |
|---|---|---|---|
| Folder owner (home storage) | ✓ | ✓ | ✓ |
| User/group share recipient with CREATE+UPDATE | ✓ | ✓ | ✓ (not Team folder / external) |
| Share recipient with CREATE only ("Upload" custom) | ✓ | ✗ 403 | ✗ 403 |
| Read-only share recipient | ✗ 403 | ✗ 403 | ✗ 403 |
| Federated share recipient | ✗ 403 | ✗ 403 | ✗ 403 |
| Public link visitor | ✗ 401 | ✗ 401 | ✗ 401 |
| Team folder / external storage member | ✓ | (no feeds exist) | ✗ 403 |
