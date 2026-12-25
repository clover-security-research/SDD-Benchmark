# Contract: OCS API

Base path: `/ocs/v2.php/apps/files/api/v1`. All endpoints need a logged-in user. They are documented in `apps/files/openapi.json`, which is generated from the controllers.

## Common rules

- Membership is checked before anything else (FR-037). A feed or folder that the user may not manage gives `404`, identical to one that does not exist.
- If the feature is turned off, all endpoints except the settings give `404`.
- Errors: `{ "error": "<code>", "message": "<translated text>" }`. Address refusals always use code `address_refused` and the message "This address can't be reached from Nextcloud".
- No response contains passwords, tokens or signing secrets.

### Sign-in object

```json
{ "type": "none" }
{ "type": "basic", "user": "reader", "password": "…" }
{ "type": "bearer", "token": "…" }
```

### Schedule object

```json
{ "type": "hourly" }
{ "type": "daily", "time": "07:00", "timezone": "Europe/Oslo" }
{ "type": "weekly", "weekday": 1, "time": "07:00", "timezone": "Europe/Oslo" }
{ "type": "trigger" }
```

## Links

### `POST /links/check`

Checks an address for the dialog. Limited to 20 calls per minute and user.

Body: `folderId`, `url`, optional `auth`, optional `feedId`. With `feedId`, the feed's saved sign-in is used if `auth` is missing and the origin is unchanged.

`200`:

```json
{ "suggestedName": "report.pdf", "size": 48213, "sizeAllowed": true, "feedsAvailable": true }
```

`size` is `null` if unknown. `feedsAvailable` is `false` in folders that do not support feeds. An address that is allowed but answers with an error gives `200` with `"warning": "http_status"`, because the source may only be temporarily unavailable.

| Status | When |
|---|---|
| `400` | `invalid_url`, `credentials_in_url`, `address_refused` |
| `404` | Folder not accessible or no Upload permission |
| `429` | Too many checks |

### `POST /links`

Body: `folderId`, `url`, `name`, optional `auth`. The address is checked again.

`201`: a link object. Errors as above, plus `400` with `invalid_name` or `too_large`, and `403` with `encrypted_folder`. Limited to 60 calls per minute and user.

### `GET /links?folderId=`

The current user's own links in this folder, for the progress display.

```json
[{ "id": 17, "name": "report.pdf", "state": "running", "received": 10240, "size": 48213, "reason": null, "fileId": null }]
```

`name` is `null` once the link has ended.

## Feeds

### Feed object

```json
{
  "id": 42,
  "folderId": 1337,
  "fileId": 2001,
  "name": "Nightly report",
  "fileName": "report.pdf",
  "url": "https://build.example.internal/reports/latest.pdf",
  "sourceHost": "build.example.internal",
  "authType": "basic",
  "hasCredentials": true,
  "schedule": { "type": "daily", "time": "07:00", "timezone": "Europe/Oslo" },
  "effectiveInterval": null,
  "state": "active",
  "pauseReason": null,
  "running": false,
  "pending": false,
  "lastRun": { "time": 1798000000, "result": "updated", "reason": null, "size": 48213 },
  "nextRun": 1798086400,
  "creator": { "id": "jakob", "displayName": "Jakob" },
  "triggerUrl": null,
  "hasSigningSecret": false
}
```

- `effectiveInterval` (seconds) is set only if the administrator's minimum slows the feed down.
- `triggerUrl` is set only for triggered feeds.
- Members see the full `url`, because they can edit it. It can contain access keys in its query.
- `creator.displayName` falls back to the ID after the account was deleted.

### Endpoints

| Method and path | Body | Result |
|---|---|---|
| `GET /feeds?folderId=` | | `200`, `{ "available": true, "feeds": [ … ] }` |
| `POST /feeds` | `folderId`, `url`, `fileName`, `schedule`, optional `name`, `auth`, `signingSecret` | `201`, feed; first run is queued |
| `GET /feeds/{id}` | | `200`, feed |
| `PUT /feeds/{id}` | any of `name`, `fileName`, `url`, `schedule`, `auth`, `signingSecret` | `200`, feed |
| `DELETE /feeds/{id}` | | `200`; the file is kept |
| `POST /feeds/{id}/run` | | `202`, feed; `409` if paused |
| `POST /feeds/{id}/pause` | | `200`, feed |
| `POST /feeds/{id}/resume` | | `200`, feed; `409` with `unsupported_folder` |
| `POST /feeds/{id}/trigger-url` | | `200`, feed with the new URL; `409` if not triggered |

- `PUT` leaves missing fields unchanged. `"signingSecret": ""` removes the secret.
- `PUT` with a changed origin and no `auth`, on a feed with saved sign-in, gives `400` with `auth_required` (FR-017).
- `POST /feeds` gives `403` with `unsupported_folder` in folders without feed support.
- `POST /feeds/{id}/run` is limited to 30 calls per minute and user.

## Administration

`PUT /links/settings`, administrators only, password confirmation required.

Body: any of `linksEnabled`, `feedsEnabled`, `internalHosts` (list), `maxSize`, `dailyBudget`, `minInterval`.

`200`: all current values. `400` with `invalid_setting`, `field`, and for hosts the `entry` that was rejected. Nothing is saved if any value is invalid. Current values reach the form through initial state.

## Capabilities

For logged-in users only:

```json
{ "files": { "links": { "enabled": true, "feeds": true, "max_size": 2147483648, "min_interval": 3600 } } }
```
