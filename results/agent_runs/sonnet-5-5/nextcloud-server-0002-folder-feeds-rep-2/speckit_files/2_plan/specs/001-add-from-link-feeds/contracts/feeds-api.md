# Contract: Feeds API (authenticated OCS)

Base: `/ocs/v2.php/apps/files/api/v1` — controller `OCA\Files\Controller\FeedController` (`OCSController`). Requires `OCS-APIRequest: true`, session or app password. Every endpoint first checks: feature enabled (else `404`), caller is a **folder member** (owner or Upload permission on the folder, evaluated now), folder is not a Team folder/external mount (`400`). Non-members get `403` with no feed data. Public share tokens are never accepted. Documented in `apps/files/openapi.json`.

## Feed representation

```json
{
  "id": 12, "folderId": 345, "name": "Nightly report",
  "url": "https://reports.example.org/nightly.pdf", "host": "reports.example.org",
  "networkClass": "public|internal", "fileName": "nightly.pdf",
  "credentialType": "none|basic|token", "hasCredentials": true,
  "schedule": {"type": "hourly|daily|weekly|trigger|once", "hour": 2, "minute": 0, "weekday": 1},
  "paused": false, "pauseReason": null,
  "lastRun": {"at": 1766563200, "status": "updated|unchanged|created|failed:<code>|skipped:<code>", "size": 123456},
  "nextRun": 1766566800,
  "creator": {"id": "jakob", "displayName": "Jakob"},
  "triggerUrl": "https://…/index.php/apps/files/feeds/trigger/<token>",
  "signed": true
}
```
`triggerUrl` only for `trigger` feeds and only to members. Never returned: credential secret, signing secret value, trigger token outside `triggerUrl`.

## Endpoints

| Method & path | Purpose | Success | Errors |
|---|---|---|---|
| `GET /feeds?folderId={id}` | list feeds of a folder | `200` array | `403`, `404`, `400` |
| `POST /feeds` | create feed or one-off link | `201` feed (first run queued) | `400` validation, `403`, `413` announced size > max, `422` address refused, `429` budget |
| `GET /feeds/{id}` | read (also progress/status of one-off) | `200` | `403`, `404` |
| `PUT /feeds/{id}` | edit | `200` | as create |
| `POST /feeds/{id}/pause` · `/resume` | pause/resume (resume sets caller as creator; caller needs Upload) | `200` | `403`, `404` |
| `POST /feeds/{id}/run` | Run now | `202 {"run":"queued"}` | `403`, `404`, `409` feed disabled |
| `DELETE /feeds/{id}` | delete | `200` | `403`, `404` |
| `POST /feeds/check` | validate address, suggest name, announce size | `200` result | `400`, `403` |
| `GET /feeds/usage` | caller's usage today and budget | `200 {"usedBytes","budgetBytes"}` | — |

### `POST /feeds` / `PUT /feeds/{id}` body

```json
{
  "folderId": 345, "url": "https://…", "name": "Nightly report", "fileName": "nightly.pdf",
  "schedule": {"type": "once|hourly|daily|weekly|trigger", "hour": 2, "minute": 0, "weekday": 1},
  "credentials": {"type": "none|basic|token", "username": "…", "password": "…", "token": "…"},
  "confirmCredentialsForHost": false,
  "signingSecret": "optional; empty string clears on PUT; omitted keeps"
}
```
Rules: omitting `credentials` on `PUT` keeps saved ones (if the host is unchanged); `type:"none"` removes them; host change without new credentials or `confirmCredentialsForHost:true` stores them as unusable (`422` only if `confirm…` is requested without existing credentials). `schedule` below admin minimum → `400` (`error: "interval_too_short"`). `once` feeds ignore `name`.

### `POST /feeds/check` response

```json
{"allowed": true, "networkClass": "public", "suggestedName": "report.pdf", "size": 123456, "maxSize": 2147483648, "tooLarge": false}
```
Refused: `422 {"error": "address_not_reachable", "message": "This address can't be reached from Nextcloud"}`. The check issues a `HEAD`/ranged `GET` through the same guard and may carry no saved credentials unless supplied in the body.

## Error body

Standard OCS envelope with `data: {"error": "<code>", "message": "<translated, no secrets>"}`. Codes: `feature_disabled`, `not_a_member`, `unsupported_mount`, `invalid_url`, `address_not_reachable`, `invalid_name`, `interval_too_short`, `too_large`, `budget_exceeded`, `credentials_host_mismatch`.

## Security properties (testable)
- Non-member or public-link requests disclose nothing (including trigger URLs).
- No response, log line, Activity or notification contains credential or signing secrets.
- Upload permission is re-checked per request.
