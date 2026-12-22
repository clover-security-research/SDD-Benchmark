# Contract: Authenticated OCS API (Files app)

Base: `/ocs/v2.php/apps/files/api/v1` — routes declared with `#[ApiRoute]` on `OCSController`s in
`apps/files/lib/Controller/`, documented in `apps/files/openapi.json` (regenerated with `composer run openapi`).
All endpoints: `OCS-APIRequest: true`, logged-in session or app password, `#[NoAdminRequired]` unless stated,
`#[TokenScope(scope: TokenScopes::FILES_WRITE)]` for mutating calls. Not reachable from public share sessions
(no `#[PublicPage]`).

Common errors (OCS envelope `ocs.meta.statuscode` mirrors HTTP status):

| HTTP | When |
|---|---|
| 400 | Validation failed; `ocs.data.error` = machine code (e.g. `invalid_url`, `scheme_not_allowed`, `credentials_in_url`, `address_not_allowed`, `invalid_name`, `interval_too_short`, `invalid_schedule`) and `ocs.data.message` = translated text |
| 403 | Feature disabled, or folder not eligible (`target_not_supported`: group folder / external / federated) |
| 404 | Folder/feed not found **or** caller lacks create permission on the folder (no existence leak) |
| 429 | Rate limited (`#[UserRateLimit(limit: 30, period: 60)]` on create/check/run) |

Permission is checked server-side by `FeedAccessService` *before* any action (FR-015).

---

## Address check — `POST /links/check`  (FR-002, FR-003, FR-030)

Request: `{ "folderId": int, "url": string }`

200: `{ "allowed": true, "suggestedName": "NP-204-rev7.pdf", "network": "public"|"internal", "contentLength": int|null }`
200: `{ "allowed": false, "error": "address_not_allowed"|"scheme_not_allowed"|"credentials_in_url"|"invalid_url"|"unreachable", "message": "This address can't be reached from Nextcloud" }`

Performs a `HEAD` (fallback ranged `GET`) through the address policy. Never returns response bodies or headers
other than the derived name/size.

## Add from link — `POST /links`  (US1)

Request:
```json
{ "folderId": 123, "url": "https://…", "name": "NP-204-rev7.pdf",
  "auth": { "type": "none" | "basic" | "token", "user": "…", "password": "…", "token": "…" } }
```
202: `{ "id": 991, "status": "queued", "name": "NP-204-rev7.pdf" }` (final name decided at write time; collision → `name (2).ext`)

## Link status — `GET /links/{id}`

200: `{ "id": 991, "status": "queued"|"running"|"done"|"failed", "bytes": int, "totalBytes": int|null, "fileId": int|null, "name": string, "error": string|null }`
Only visible to the user who created the link. 404 otherwise.

---

## Feeds

### Feed object

```json
{
  "id": 42,
  "name": "Nightly report",
  "folderId": 123,
  "url": "https://ci.nordwind.example/job/x/lastBuild/artifact/report.pdf?token=***",
  "host": "ci.nordwind.example",
  "fileName": "report.pdf",
  "fileId": 456,
  "authType": "none" | "basic" | "token",
  "hasCredentials": true,
  "hasSigningSecret": false,
  "schedule": { "type": "hourly"|"daily"|"weekly"|"trigger", "time": "07:00"|null, "weekday": 1..7|null, "timezone": "Europe/Berlin" },
  "triggerUrl": "https://cloud.example/ocs/v2.php/apps/files/api/v1/feeds/trigger/<token>" | null,
  "paused": false,
  "pauseReason": null | "user" | "failures" | "access_lost" | "creator_deleted" | "creator_disabled",
  "runState": "idle"|"queued"|"running",
  "nextRunAt": 1765522800 | null,
  "lastRun": { "at": int, "status": "updated"|"created"|"unchanged"|"failed"|"skipped", "error": string|null, "httpStatus": int|null, "bytes": int } | null,
  "creator": { "uid": "jakob", "displayName": "Jakob" } | { "uid": null, "displayName": "Jakob (deleted)" },
  "createdAt": int, "updatedAt": int
}
```
The `url` field is returned **unredacted** to members (they need it to edit), except that it can never
contain userinfo. `credentials`, signing secret, token hash and content hash are never returned (FR-016, FR-056).

| Method & path | Body | Success | Notes |
|---|---|---|---|
| `GET /folders/{folderId}/feeds` | – | 200 `{ feeds: Feed[], limits: { minInterval, maxFileSize }, eligible: bool }` | Lists all feeds of the folder (FR-015, US2 Feeds tab). `eligible=false` hides *Keep this up to date* |
| `POST /folders/{folderId}/feeds` | `{ name, url, fileName, auth, schedule, signingSecret? }` | 201 `Feed` | First run queued immediately (FR-010); 400 `interval_too_short` (FR-011); 403 `target_not_supported` (FR-020) |
| `GET /feeds/{id}` | – | 200 `Feed` | |
| `PUT /feeds/{id}` | partial `{ name?, url?, fileName?, auth?, schedule?, signingSecret? }` | 200 `Feed` + `credentialsDiscarded: bool` | Credential retention per [data-model §1.2](../data-model.md#12-credential-retention-on-edit-fr-017). `auth` omitted or `{type:<same>, fields empty}` = keep. `signingSecret`: omitted = keep, `""` = remove, string = replace. `fileName` change renames the feed's file only; 409 `name_conflict` if another node has that name (FR-014) |
| `DELETE /feeds/{id}` | – | 200 `{}` | Feed removed; file kept |
| `POST /feeds/{id}/pause` | – | 200 `Feed` | `pauseReason=user` |
| `POST /feeds/{id}/resume` | – | 200 `Feed` | Caller becomes creator (FR-042); activity `feed_taken_over` if changed; 403 if caller's own access check fails |
| `POST /feeds/{id}/run` | – | 202 `Feed` | Queues or coalesces (FR-021); 409 `paused` when paused |
| `POST /feeds/{id}/trigger-token` | – | 200 `Feed` (new `triggerUrl`) | Regenerates token, old URL → 404 (FR-022) |

All feed endpoints resolve `{id}` → feed → folder in the **caller's** view and require create permission; a
caller without it gets 404 (US3-6).

---

## Admin settings — `GET|PUT /admin/feeds-settings`

`#[AuthorizedAdminSetting(settings: OCA\Files\Settings\AdminSettings::class)]`; `PUT` additionally
`#[PasswordConfirmationRequired]`.

```json
{ "linkEnabled": true, "feedsEnabled": true, "internalHosts": ["*.halvorsen-site.internal"],
  "maxFileSize": 2147483648, "dailyBudget": 10737418240, "minInterval": 3600 }
```
400 with `error` = `invalid_host_pattern` (+ `value`), `out_of_range` (+ `field`). Every changed key is
audit-logged (FR-050, US7-7).

---

## Capabilities / initial state

`OCA\Files\Capabilities` adds (only for logged-in users):
```json
"files": { "feeds": { "linkEnabled": true, "feedsEnabled": true, "minInterval": 3600, "maxFileSize": 2147483648 } }
```
The frontend reads the same values via initial state `files/feeds` in the Files main page.
