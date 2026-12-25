# Contract: Feeds and Add from Link API

**Feature**: `001-add-link-folder-feeds` | **Date**: 2026-12-24 | **Data model**: [data-model.md](../data-model.md)

The API used by the Files app. It is a session-authenticated JSON API under `/ocs/v2.php/apps/files_feeds/api/v1/` (OCS, `OCS-APIRequest: true` header), following the conventions of other bundled apps. Each endpoint checks, in this order: the admin master switch, the caller's session, the folder's permission for the caller (server side, FR-047), and the input. Permissions are checked before the operation starts.

Error responses use the standard OCS envelope. The spec's user-facing messages are reproduced exactly where the spec fixes them.

## Common rules

- A feed is visible and editable by every member with upload permission on its folder, evaluated at the time of the request (FR-038, FR-039).
- Public link visitors, including those with upload permission through a public link, get `403` on every endpoint here (FR-040).
- Responses never include `sign_in_secret`, `sign_in_user` or `signing_secret`. A feed reports `signIn: "none" | "password" | "token"`, `hasSigningSecret: bool` and `hasSavedSignIn: bool` instead (FR-024, FR-037).
- Source addresses are checked before they are saved, and the failure message is "This address can't be reached from Nextcloud" (FR-026, US3 AS8).
- A folder that is not a user home storage (team folder or external mount) returns `409` with `code: "unsupported_folder"` for feed endpoints. One-off addition is allowed only where the folder accepts uploads (spec assumption).

## Add from link

### `POST /links/check`

Checks a link before the addition starts (FR-003).

Request:

```json
{ "folderId": 1234, "url": "https://example.com/report.pdf" }
```

Response `200`:

```json
{
  "ocs": { "data": {
    "suggestedName": "report.pdf",
    "announcedSize": 1048576,
    "exceedsMaxFileSize": false,
    "maxFileSize": 2147483648
  } }
}
```

Errors:
- `400` `code: "scheme_not_allowed"` for any scheme other than `http` or `https` (FR-002, US1 AS6).
- `422` `code: "address_not_reachable"` for an address that fails the address rule (FR-026).
- `413` `code: "too_large"` when `announcedSize` exceeds the maximum (FR-006, US1 AS5). Nothing is downloaded.
- `403` when the caller cannot upload to the folder (FR-001, US1 AS8).

The check fetches headers only (a `HEAD` request, or a `GET` that is cancelled after headers). `suggestedName` follows FR-004: `Content-Disposition` first, otherwise the last path segment.

### `POST /links`

Starts a one-off addition (FR-007). The addition runs in the background.

Request:

```json
{
  "folderId": 1234,
  "url": "https://example.com/report.pdf",
  "fileName": "Q4 report.pdf",
  "signIn": { "type": "password", "username": "alice", "password": "…" }
}
```

`signIn` is optional. For one addition only, it is held in memory and never stored (FR-009). `fileName` is optional and defaults to `suggestedName` from the check.

Response `202`:

```json
{ "ocs": { "data": { "id": 98, "status": "queued", "fileName": "Q4 report.pdf" } } }
```

Errors: the same as `POST /links/check`, plus `409` `code: "allowance_reached"` when the estimate would exceed the caller's daily allowance, with the notification of FR-050 sent (US6 AS4).

If a file of the chosen name exists, the saved name is numbered (`Q4 report (2).pdf`) and the existing file is not changed (FR-005).

## Feeds

### `GET /folders/{folderId}/feeds`

Lists the feeds of one folder (spec assumption: folder only, not subfolders).

Response `200`:

```json
{ "ocs": { "data": [
  {
    "id": 7,
    "identifier": "5b0e7c3a-6f1e-4e0a-9e0c-2d1f0a1b2c3d",
    "name": "Daily sales",
    "fileName": "sales.csv",
    "sourceHost": "reports.example.com",
    "schedule": { "type": "daily", "time": "07:00" },
    "paused": false,
    "pauseReason": null,
    "creator": "alice",
    "lastRun": { "at": "2026-12-24T07:00:03Z", "result": "success", "bytes": 48213 },
    "nextRunAt": "2026-12-25T07:00:00Z",
    "signIn": "password",
    "hasSavedSignIn": true,
    "hasSigningSecret": false,
    "triggerUrl": "https://cloud.example.com/apps/files_feeds/trigger/5b0e7c3a-6f1e-4e0a-9e0c-2d1f0a1b2c3d"
  }
] } }
```

`triggerUrl` is returned for every feed so all folder members see it (FR-036). It is `null` for feeds that are not `triggered`.

### `POST /folders/{folderId}/feeds`

Creates a feed from a link (FR-010, FR-012). The first run starts immediately.

Request:

```json
{
  "name": "Daily sales",
  "url": "https://reports.example.com/sales.csv",
  "fileName": "sales.csv",
  "schedule": { "type": "daily", "time": "07:00" },
  "signIn": { "type": "none" },
  "signingSecret": null
}
```

- `schedule.type` is one of `hourly`, `daily` (with `time`), `weekly` (with `weekday` 1 to 7 and `time`), `triggered`.
- `signIn.type` is `none`, `password` (with `username` and `password`) or `token` (with `token`) (FR-023).
- `signingSecret` is optional. It is stored encrypted and never returned (FR-037).

Response `201` with the feed object from `GET`.

Errors:
- `422` `code: "interval_below_minimum"` with `suggestedSchedule`, the nearest allowed interval, when an hourly feed is below the administrator's minimum (US6 AS5, FR-011).
- `403` when the caller cannot upload, or when feeds are switched off by the administrator (US6 AS2).
- `422` `code: "address_not_reachable"` (FR-026).

### `PUT /feeds/{id}`

Edits a feed (US3). The feed keeps its file (FR-041).

Request: any of `name`, `url`, `schedule`, `signIn`, `signingSecret`. Omitted fields are unchanged.

- `signIn` omitted, or `{ "type": "keep" }`: the saved sign-in is kept and the response says so (US3 AS2, FR-025).
- `signIn: { "type": "none" }`: the saved sign-in is removed (US3 AS3).
- A new `url` repeats the address check (FR-029). If the host differs from the saved host, the saved sign-in is removed unless the caller also sends new sign-in details (FR-028).

Response `200` with the feed object. Activity and audit entries record which fields changed. A sign-in change is recorded as "sign-in changed" with no value (FR-057, US7 AS3).

### `POST /feeds/{id}/pause` and `POST /feeds/{id}/resume`

- Pause sets `paused` and `pause_reason = manual` (US3 AS5).
- Resume clears the pause and makes the caller the creator (FR-046, US5 AS3). The resumed feed's `nextRunAt` is recalculated and a run starts immediately when the caller resumes a feed that was paused for `creator_access_lost`, `creator_disabled`, or `failures`.

Response `200` with the feed object.

### `POST /feeds/{id}/run`

Starts a run now (FR-038, US3 AS4). Response `202` `{ "status": "queued" }`. If a run is already active, the run is recorded as pending and starts when the current one ends (FR-021).

Errors: `403` for callers without upload permission. On a paused feed the request is refused with `409` `code: "feed_paused"`, unless the body is `{ "resume": true }`, in which case the feed is resumed first (FR-046) and the run starts.

### `DELETE /feeds/{id}`

Deletes the feed and its run history (US3 AS6). The file it kept is not deleted (FR-041). Response `204`.

### `PUT /feeds/{id}/signing-secret`

Sets or replaces the signing secret (FR-037). Request: `{ "secret": "…" }`, at least 32 characters. Response `204`. The secret is never returned.

### `DELETE /feeds/{id}/signing-secret`

Removes the signing secret. Response `204`.

### `GET /feeds/{id}/runs?limit=50`

Lists recent runs (FR-020). Response `200` with runs: `startedAt`, `finishedAt`, `trigger` (`schedule`, `manual`, `trigger`), `triggerCaller` (for trigger runs), `result`, `failureReason`, `bytes`, `contentChanged`. The source address is omitted for non-admins unless it is the saved host.

## Activity and audit contract

| Event | Activity (folder stream) | Admin audit |
|-------|--------------------------|-------------|
| Link added | actor, file name | link added, result |
| Feed created / edited / paused / resumed / deleted | actor, feed name | action, feed ID, changed field names (sign-in: "sign-in changed" only) |
| File updated by a feed | feed name, creator | run: feed ID, address, bytes, result, trigger type, trigger caller |

No entry contains `sign_in_*` values or `signing_secret` (FR-058).

## Notifications contract

| Event | Recipients | Text (from spec, not fixed wording) |
|-------|------------|--------------------------------------|
| Addition succeeded or failed | the person who added the link | file name and reason on failure |
| Run failed | feed creator | feed name and reason |
| Feed paused | creator and folder owner (and all folder members for FR-043 and FR-044) | feed name and reason |
| Allowance reached | the person whose allowance is reached | the allowance was reached; it resets tomorrow |
