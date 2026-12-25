# Contract: Feeds OCS API (FR-043)

Base: `/ocs/v2.php/apps/files/api/v1/feeds` — authenticated users, standard OCS envelope, `OCS-APIRequest: true`. Controller: `OCA\Files\Controller\FeedApiController`. Routes in `apps/files/appinfo/routes.php`; documented in `apps/files/openapi.json`.

Permission rules (checked first, in `FeedPermissionService`, then re-checked in the runner):
- Add a link: Upload permission on the folder; eligible folder only.
- Create/update/pause/resume/delete/run/regenerate: Upload **and** Update permission.
- List/get: Upload permission (a folder member). Everything else → **404** (never 403) so existence is not revealed.
- Public-share sessions, team folders and external storage: 404.
- Feature switches off: 403 with message.

## Feed object (response)
```json
{
  "id": 12, "name": "Nightly report", "url": "https://build.example.com/report.pdf",
  "host": "build.example.com", "addressClass": "public", "fileName": "report.pdf",
  "folderId": 345, "fileId": 678,
  "auth": { "type": "basic", "saved": true },
  "hasSigningSecret": false,
  "schedule": { "type": "daily", "hour": 2, "minute": 0, "weekday": null },
  "paused": false, "pauseReason": null, "status": "idle",
  "progress": { "bytes": null, "expected": null },
  "lastRun": { "at": 1766534400, "result": "updated", "size": 1048576, "error": null },
  "nextRun": 1766620800,
  "creator": { "id": "jakob", "displayName": "Jakob" },
  "triggerUrl": null
}
```
Secrets (`auth_secret`, `signing_secret`, token ciphertext) are never returned. `triggerUrl` is present only for `schedule.type = trigger`.

## Endpoints

| Method & path | Purpose | Success | Errors |
|---|---|---|---|
| `GET /?folderId={id}` | List feeds of a folder | 200 `[Feed]` | 404 |
| `GET /{id}` | One feed (progress polling) | 200 Feed | 404 |
| `POST /validate` `{url}` | Check address now; returns `{ok, host, addressClass, suggestedName, size?}` | 200 | 400 `{reason}` (scheme, "This address can't be reached from Nextcloud", size above maximum) |
| `POST /link` `{folderId,url,fileName?,auth?}` | Add from link (one-off) | 202 Feed(status queued) | 400, 403, 404 |
| `POST /` `{folderId,url,fileName,name?,auth?,signingSecret?,schedule}` | Create feed, first run starts immediately | 201 Feed | 400, 403, 404 |
| `PUT /{id}` partial fields; `auth: {type:"keep"|"none"|"basic"|"bearer", ...}`; `signingSecret: null|""|string` omitted = keep | Update | 200 Feed | 400, 404 |
| `DELETE /{id}` | Delete | 200 | 404 |
| `POST /{id}/run` | Run now (queues job) | 202 `{run:"queued"}` | 404, 409 if running |
| `POST /{id}/pause` · `POST /{id}/resume` | Pause / resume (resume sets creator to caller) | 200 Feed | 404 |
| `POST /{id}/trigger-token` | Regenerate trigger token | 200 Feed (new `triggerUrl`) | 404 |

`auth` input shape: `{ "type": "basic", "username": "...", "password": "..." }` or `{ "type": "bearer", "token": "..." }`. On update, omitted/`keep` preserves saved details unless the URL origin changed (then they are cleared).

Validation errors: `400` with `{ "error": "<code>", "message": "<user-safe text>" }`; codes: `invalid_scheme`, `invalid_url`, `address_not_allowed`, `invalid_name`, `size_exceeded`, `interval_too_short`, `feeds_disabled`, `invalid_schedule`.
