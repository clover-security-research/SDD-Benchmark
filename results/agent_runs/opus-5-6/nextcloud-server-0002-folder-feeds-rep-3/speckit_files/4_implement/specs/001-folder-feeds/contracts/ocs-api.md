# Contract: OCS API

Base: `/ocs/v2.php/apps/files_feeds/api/v1`. All calls need a logged-in account. `openapi.json` is generated from the controllers with the repository's extractor.

## Rules for every endpoint

- The caller must be a member of the folder. For feed endpoints the folder comes from the stored feed.
- Not a member, unknown folder and unknown feed all answer `404` with the same body.
- `403` with `{"error":"disabled"}` when the feature is off, for members only.
- `422` with `{"error":"<code>","field":"<name>"}` for invalid input. Messages are translated in the frontend.
- Times are ISO 8601. Secrets are never returned.

## Folder

### `GET /folders/{folderId}`

```json
{ "canAddLinks": true, "feedsSupported": true, "maxFileSize": 2147483648, "minInterval": 3600 }
```

### `POST /folders/{folderId}/inspect`

Looks up a name and size. Body: `url`, optional `auth`. Limited to 30 calls per minute and person, 10 seconds per call. It downloads no content.

```json
{ "fileName": "report.pdf", "size": 48211, "nameTaken": true, "insecureAuth": false }
```

`422` codes: `invalid_url`, `credentials_in_url`, `address_not_allowed`, `too_large`. If the source does not answer, the call still succeeds with a name from the address and `size: null`.

## Links

| Call | Result |
|---|---|
| `POST /folders/{folderId}/links` with `url`, `fileName?`, `auth?` | `202` and a link |
| `GET /folders/{folderId}/links` | The caller's own waiting and running links |
| `GET /links/{id}` | One of the caller's links, also shortly after it finished |

```json
{ "id": 91, "folderId": 42, "fileName": "report.pdf", "state": "running",
  "expectedBytes": 48211, "receivedBytes": 16384, "result": null, "reason": null }
```

## Feeds

| Call | Result |
|---|---|
| `GET /folders/{folderId}/feeds` | List |
| `POST /folders/{folderId}/feeds` | `201`; first run queued. `409` `name_taken` |
| `GET /feeds/{id}` | One feed |
| `PUT /feeds/{id}` | Changes only the fields sent. `409` `name_taken` |
| `DELETE /feeds/{id}` | `200`; the file stays |
| `POST /feeds/{id}/pause` | Feed |
| `POST /feeds/{id}/resume` | Feed plus `"tookOver": true` if the caller became creator |
| `POST /feeds/{id}/run` | `202`. `409` `paused`; `429` when 10 runs wait |
| `POST /feeds/{id}/trigger-url` | New trigger URL; the old one stops at once |

Creating a feed in an unsupported folder answers `422` `feeds_not_supported`.

### Input

```json
{
  "name": "Nightly report",
  "url": "https://data.example.org/report.csv",
  "fileName": "report.csv",
  "schedule": { "type": "daily", "time": "07:00", "timezone": "Europe/Lisbon" },
  "auth": { "type": "basic", "user": "reader", "password": "…" },
  "signingSecret": "…"
}
```

- `schedule.type`: `hourly`, `daily`, `weekly` (with `weekday` 1–7) or `triggered`. Without `timezone`, the caller's is used.
- `auth`: `{"type":"none"}`, `basic`, or `{"type":"token","token":"…"}`. On `PUT`, leaving it out keeps the saved details. If the origin changed and `auth` is missing while details are saved, the answer is `422` `auth_required_for_new_origin`.
- `signingSecret`: triggered feeds only. An empty string removes it.

### Output

```json
{
  "id": 17, "folderId": 42, "fileId": 1201,
  "name": "Nightly report", "url": "https://data.example.org/report.csv",
  "sourceHost": "data.example.org", "fileName": "report.csv",
  "schedule": { "type": "daily", "time": "07:00", "weekday": null, "timezone": "Europe/Lisbon" },
  "nextRun": "2026-12-27T07:00:00+00:00",
  "creator": { "id": "jakob", "displayName": "Jakob" },
  "authType": "basic", "hasSigningSecret": false, "triggerUrl": null,
  "paused": null, "running": false,
  "lastRun": { "at": "2026-12-26T07:00:12+00:00", "result": "updated", "reason": null, "size": 48211 }
}
```

`paused` is `{"reason":"access_lost","since":"…","formerCreator":"Jakob"}` when paused.

## Admin settings

`GET` and `PUT /settings`: administrators only; `PUT` requires password confirmation. Fields are the keys in [data-model.md](../data-model.md#settings-app-config-files_feeds). Invalid values are refused with `422`; nothing is saved partly.
