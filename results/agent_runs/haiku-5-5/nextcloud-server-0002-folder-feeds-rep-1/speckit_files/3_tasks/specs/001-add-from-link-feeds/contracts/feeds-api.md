# Contract: Feeds and Links API (session-authenticated)

**Base path**: `/ocs/v2.php/apps/files_feeds/api/v1` (OCS, so that the frontend uses `@nextcloud/axios` with the `OCS-APIRequest` header, as other bundled apps do). Every endpoint requires a logged-in user, CSRF token and the Files folder context. Public-share visitors have no session and receive `401`.

**Common rules**
- Each request names a folder by file id (`folderId`). The server resolves it through the caller's user folder and checks the caller's Upload permission (`Permission.CREATE`) before doing anything else (AGENTS.md, FR-026). Without it: `403`.
- `GET` for the feed list needs read access to the folder only. Edit, pause, resume, run and delete need Upload permission, as every folder member has (FR-023).
- Credentials are write-only: no response contains `auth_secret`, `signing_secret` or any value derived from them. Responses use `hasCredentials` and `authType`.
- Error bodies: `{"error": {"code": "<code>", "message": "<text>"}}`. Messages that the user reads are translated.
- Times are ISO 8601 in UTC.

## Object: Feed

```json
{
  "id": 12,
  "name": "Weekly sales CSV",
  "sourceUrl": "https://reports.example.com/sales.csv",
  "sourceHost": "reports.example.com",
  "networkClass": "public",
  "fileName": "sales.csv",
  "folderId": 4711,
  "fileId": 9001,
  "schedule": { "type": "weekly", "time": "06:30", "weekday": 1 },
  "paused": false,
  "pauseReason": null,
  "authType": "basic",
  "hasCredentials": true,
  "signingSecretSet": false,
  "triggerAddress": null,
  "creator": { "uid": "alice", "displayName": "Alice" },
  "lastRun": { "at": "2026-12-21T06:30:12Z", "result": "updated", "bytes": 48213 },
  "nextRunAt": "2026-12-28T06:30:00Z",
  "consecutiveFailures": 0
}
```

- `triggerAddress` is set for `schedule.type = "trigger"` and returned to all folder members (FR-025). Its value is a URL built from the token; the token itself is not shown in any other field.
- `sourceHost` is the host only (spec US3 scenario 1).

## Endpoints

### 1. Check a link (live check while typing)

`POST /links/check`

Request: `{ "folderId": 4711, "url": "https://…" }`

| Status | Body | When |
|---|---|---|
| 200 | `{ "ok": true, "networkClass": "public", "suggestedName": "sales.csv" }` | Address passes the rules (FR-004, FR-034) |
| 200 | `{ "ok": false, "reason": "scheme_not_allowed" }` | Scheme other than http or https (FR-002); no request is made |
| 200 | `{ "ok": false, "reason": "address_refused", "message": "This address can't be reached from Nextcloud" }` | Private host not on the list, or any other refusal (FR-037) |
| 200 | `{ "ok": false, "reason": "invalid_url" }` | Not a URL, or userinfo present |
| 403 | | No Upload permission on the folder (FR-026) |
| 503 | | Feature switched off by the administrator (FR-052) |

`suggestedName` comes from a `HEAD`/`GET` headers probe with the Content-Disposition name, or from the last path segment (FR-003). The probe is subject to the same rules and the 30-second connect timeout.

### 2. Add a file from a link (one-off)

`POST /links`

Request: `{ "folderId": 4711, "url": "https://…", "fileName": "report.pdf" }`

| Status | Body | When |
|---|---|---|
| 202 | `{ "runId": 77, "status": "queued" }` | Accepted; download runs in the background (FR-008) |
| 400 | `{"error": {"code": "address_refused" \| "scheme_not_allowed" \| "invalid_name", …}}` | Refused before anything is downloaded (spec US1 scenario 4) |
| 403 | | No Upload permission (FR-026) |
| 503 | | `link_enabled` is off (FR-052) |

The user is notified when the run succeeds or fails (FR-062). A name clash is resolved at write time (FR-005, `name (2).pdf`), not refused.

### 3. List feeds of a folder

`GET /folders/{folderId}/feeds`

`200`: `{ "feeds": [Feed, …] }` ordered by name. Visible to every folder member with read access (spec US3 scenario 1).

### 4. Create a feed

`POST /feeds`

Request:
```json
{
  "folderId": 4711,
  "name": "Weekly sales CSV",
  "sourceUrl": "https://reports.example.com/sales.csv",
  "fileName": "sales.csv",
  "schedule": { "type": "weekly", "time": "06:30", "weekday": 1 },
  "auth": { "type": "basic", "username": "bot", "password": "…" },
  "signingSecret": "…"
}
```

- `schedule.type`: `hourly`, `daily`, `weekly`, `trigger` (FR-010). `time` for daily and weekly, in the instance time zone. `weekday` 1 to 7 for weekly.
- `auth.type`: `none`, `basic`, `bearer` (FR-020). For `bearer`: `{ "type": "bearer", "token": "…" }`.
- `signingSecret` is optional. Only for trigger feeds (spec: signing applies to triggers).

| Status | Body | When |
|---|---|---|
| 201 | `{ "feed": Feed }` | Saved. The first run starts immediately (FR-011). For a trigger feed, `triggerAddress` is returned |
| 400 | error | Invalid schedule, invalid time, missing credentials for `basic`/`bearer`, address refused (FR-034) |
| 403 | | No Upload permission (FR-026), or the folder is a group folder or external mount with `"Keep this up to date"` (FR-064) |
| 409 | `{"error": {"code": "min_interval", …}}` | Schedule more frequent than the minimum interval (FR-057) |
| 503 | | `feeds_enabled` is off (FR-053) |

### 5. Edit a feed

`PATCH /feeds/{feedId}`

Any of: `name`, `sourceUrl`, `schedule`, `auth`, `signingSecret`. `fileName` is not accepted here (it is fixed at creation; see 4 and FR-015).

- `auth` omitted: saved credentials kept (FR-022). `auth: {"type": "none"}`: credentials removed. `auth` with `type` basic or bearer and no secret: `400`, since a new secret is required.
- Changing `sourceUrl` re-runs the address check. A private host not on the list is refused before save (spec Edge Cases).
- Response: `200 { "feed": Feed }`. The response never echoes credentials.
- Audit: `"sign-in changed"` without the value (FR-061).

| Status | When |
|---|---|
| 200 | Saved |
| 400 | Address refused, invalid schedule |
| 403 | No Upload permission |
| 404 | Feed not found in a folder the caller can see |

### 6. Pause and resume

- `POST /feeds/{feedId}/pause` → `200 { "feed": Feed }`, `pauseReason` = "paused by {name}".
- `POST /feeds/{feedId}/resume` → `200 { "feed": Feed }`. `creator` becomes the caller (FR-048). `consecutiveFailures` reset.

Refused with `409` when the feed is already in that state. Resume by a member who has no Upload permission: `403` (US5 scenario 4).

### 7. Run now

`POST /feeds/{feedId}/runs`

- `202 { "runId": 81, "status": "queued" }` when a run is queued (FR-033).
- `202 { "status": "pending" }` when the feed is already queued or running. No second download starts (FR-018, D4).
- `409` when the feed is paused (resume first).
- `403` without Upload permission.

### 8. List runs of a feed

`GET /feeds/{feedId}/runs?limit=50`

`200 { "runs": [ { "id", "startedAt", "finishedAt", "startedBy", "result", "reason", "bytes" } ] }`. Retained 30 days (D12).

### 9. Delete a feed

`DELETE /feeds/{feedId}` → `204`. The tracked file is kept in the folder; deleting the file in the folder deletes the feed (FR-016). `403` without Upload permission. Audit and activity events per FR-060/FR-061.

### 10. Admin settings

Served by the admin settings section (`IDelegatedSettings`). Routes:

- `GET /admin/settings` → `200 { "linkEnabled": true, "feedsEnabled": true, "internalHosts": "intranet.example.com\n.lan", "maxFileSize": 2147483648, "dailyBudget": 10737418240, "minInterval": 3600 }`
- `PUT /admin/settings` with the same keys. Requires admin (`#[AuthorizedAdminSetting]`).

| Status | When |
|---|---|
| 200 | Saved. Each changed key recorded in the admin audit log with old and new values (FR-058) |
| 400 | A value outside its range, e.g. `maxFileSize` above 50 GB or `minInterval` below 1 hour. Body lists the allowed range (spec US6 scenario 6) |
| 403 | Caller is not an administrator |

Raising `minInterval` moves scheduled feeds that run more often to the new minimum (FR-059). Trigger-only feeds are not affected.

## Activity and notification events (not HTTP, listed for consumers)

Activity (folder object): `link_added`, `feed_created`, `feed_edited`, `feed_paused`, `feed_resumed`, `feed_deleted`, `file_updated_by_feed`. Notifications: `link_added_ok`, `link_added_failed`, `feed_run_failed`, `feed_paused`, `budget_reached`, `creator_lost_access` (FR-060, FR-062).
