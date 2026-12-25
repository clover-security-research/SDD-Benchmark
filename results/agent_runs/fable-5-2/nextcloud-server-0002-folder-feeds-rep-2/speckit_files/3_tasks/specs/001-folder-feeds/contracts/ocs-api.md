# Contract: OCS API for signed-in users and admins

**Base**: `/ocs/v2.php/apps/files_feeds/api/v1` — OCS envelope, JSON. Requires a signed-in session or app password and the `OCS-APIRequest: true` header. None of these routes is a public page.

The generated `apps/files_feeds/openapi.json` is the authoritative machine-readable form once implemented; this document fixes behaviour.

## Rules that apply to every member endpoint

1. **Switches first.** *Allow add from link* off → `404` for everything below. *Allow feeds* off → `404` for every feed endpoint.
2. **Membership before anything else.** The caller must be a folder member of `{folderId}` right now (owner, or holds the create permission through a share). If not — no access, read-only, folder missing, folder in trash — the answer is `404` with an empty `data`, identical in all these cases.
3. **Feed belongs to folder.** `{feedId}` must exist and belong to `{folderId}`; otherwise the same `404`.
4. **Secrets are write-only.** No response contains sign-in details or a signing secret; see the `Feed` object.
5. **One message for unreachable addresses.** Any address refused by the address rules yields `400` with `reason: "unreachable"`; the client shows "This address can't be reached from Nextcloud". No further detail is returned.
6. Mutating endpoints are rate-limited per user (`429`).

## Objects

### `Feed`

```jsonc
{
  "id": 42,
  "folderId": 1234,
  "fileId": 5678,                 // null before the first successful run
  "fileName": "report.pdf",
  "displayName": "Nightly report",
  "url": "https://reports.example.org/export/latest.pdf",
  "sourceHost": "reports.example.org",
  "schedule": { "type": "daily", "time": "06:30", "weekday": null, "timezone": "Europe/Berlin" },
                                  // type: hourly | daily | weekly | trigger
  "authType": "basic",            // none | basic | token
  "hasCredentials": true,
  "hasSigningSecret": false,
  "triggerUrl": null,             // full URL for type "trigger", else null
  "creator": { "id": "jakob", "displayName": "Jakob" },
  "lastEditor": { "id": "mira", "displayName": "Mira" },
  "paused": false,
  "pauseReason": null,            // manual | failures | creator_access | unsupported_location
  "lastRun": { "time": 1798182000, "outcome": "updated", "reason": null, "size": 482133 },
                                  // null if never run; outcome: updated | unchanged | failed | skipped_budget
  "nextRun": 1798268400,          // null for trigger feeds and while paused
  "running": false
}
```

### `FeedInput` (create and update)

```jsonc
{
  "displayName": "Nightly report",
  "url": "https://reports.example.org/export/latest.pdf",
  "fileName": "report.pdf",
  "schedule": { "type": "daily", "time": "06:30", "weekday": null, "timezone": "Europe/Berlin" },
  "authType": "basic",            // omitted on update = keep what is saved
  "credentials": { "user": "svc", "password": "…" },   // or { "token": "…" }; omitted = keep
  "signingSecret": "…"            // omitted = keep; "" = remove
}
```

### `LinkDownload`

```jsonc
{
  "id": 9001,
  "folderId": 1234,
  "fileName": "dataset.zip",
  "status": "running",            // queued | running | finished
  "bytesReceived": 10485760,
  "bytesTotal": 52428800,         // null if the source did not announce a size
  "outcome": null,                // created | failed | skipped_budget (when finished)
  "reason": null,                 // reason code, see data-model.md
  "fileId": null                  // set when outcome is "created"
}
```

## Address check

### `POST /check`

Immediate feedback for the dialog. Rate limit: 10 per minute per user (`429`).

Request: `{ "folderId": 1234, "url": "https://example.org/files/data.zip" }`

- `200` `{ "suggestedName": "data.zip", "size": 52428800 | null, "feedsSupported": true, "canUpdateFiles": true }`
  - The server applies the address rules, then sends one `HEAD` request **without sign-in details** (redirects handled under the same rules). The name comes from the announced file name, else the last path segment, reduced to a plain allowed name. If the `HEAD` request fails for any reason other than the address rules, the name from the address is returned with `size: null`.
- `400` `reason: "unreachable"` — address rules (also: not `http`/`https`).
- `400` `reason: "credentials_in_url"` — address embeds a user name or password.
- `404` — rules 1 and 2.

## One-off links

### `POST /folders/{folderId}/links`

Request: `{ "url": "…", "fileName": "data.zip" | null, "authType": "none|basic|token", "credentials": { … } | null }`

- `202` `LinkDownload` — queued. The file is stored later under a non-conflicting name (`name (2).ext`).
- `400` `reason`: `unreachable`, `credentials_in_url`, `invalid_name`, `too_large` (announced size above the limit; `data.limit` holds the limit in bytes), `budget`.
- `404` — rules 1 and 2.

### `GET /folders/{folderId}/links`

- `200` `LinkDownload[]` — the caller's own downloads into this folder that are queued, running or finished within the last 10 minutes. Other people's downloads are never listed.

## Feeds

### `GET /folders/{folderId}/feeds`

- `200` `{ "feedsSupported": true, "canUpdateFiles": true, "feeds": Feed[] }` — all feeds of the folder, whoever created them. `feedsSupported: false` for Team folders, external storage, folders from another server and end-to-end encrypted folders.

### `POST /folders/{folderId}/feeds`

Request: `FeedInput`.

- `201` `Feed` — created; the first run is queued immediately. If a file named `fileName` already exists in the folder, the feed's file gets a non-conflicting name at its first run.
- `400` `reason`: `unreachable`, `credentials_in_url`, `invalid_name`, `invalid_schedule` (including an interval below the admin minimum), `invalid_credentials`.
- `403` `reason: "unsupported_location"` — folder does not support feeds (only ever returned to folder members).
- `404` — rules 1 and 2.

### `GET /folders/{folderId}/feeds/{feedId}`

- `200` `Feed` · `404`.

### `PUT /folders/{folderId}/feeds/{feedId}`

Request: `FeedInput`.

- `200` `Feed`. The caller becomes `lastEditor`. A run in progress finishes with the previous settings.
- Credentials rule: if the new `url` is on the same site (scheme, host, port) as the saved one and `authType`/`credentials` are omitted, the saved sign-in details are kept. If the site differs, the request must contain `authType` with matching `credentials`, or `authType: "none"`; otherwise `400` `reason: "credentials_required"` and nothing is changed.
- Changing `fileName` renames the feed's file inside the folder; `409` `reason: "name_conflict"` if another file has that name (that file is not touched).
- Changing the schedule type to `trigger` creates a trigger URL; changing away removes it.
- Other errors as for create. `404` — rules 1–3.

### `DELETE /folders/{folderId}/feeds/{feedId}`

- `200` — the feed and its queued runs are removed; the file stays. `404`.

### `POST /folders/{folderId}/feeds/{feedId}/run`

*Run now.*

- `202` `Feed` — a run is queued; its transfer counts against the caller's daily budget.
- `409` `reason: "paused"` — paused feeds do not run. `409` `reason: "already_queued"`.
- `404` — rules 1–3.

### `POST /folders/{folderId}/feeds/{feedId}/pause`

- `200` `Feed` with `pauseReason: "manual"`. `404`.

### `POST /folders/{folderId}/feeds/{feedId}/resume`

- `200` `Feed`. If the feed was paused with `creator_access`, the caller is now `creator`. Otherwise the creator is unchanged.
- `403` `reason: "unsupported_location"`. `404`.

### `POST /folders/{folderId}/feeds/{feedId}/trigger-token`

*Regenerate trigger URL.*

- `200` `Feed` with the new `triggerUrl`; the previous URL stops working with this response.
- `400` `reason: "not_a_trigger_feed"`. `404`.

## Admin settings

Admin only (framework default) and password confirmation on write.

### `GET /settings`

- `200`

```jsonc
{
  "allowAddFromLink": true,
  "allowFeeds": true,
  "internalHosts": ["build.nordwind.internal", "*.halvorsen-site.internal"],
  "maxFileSize": 2147483648,      // bytes; 1 MiB – 50 GiB
  "dailyBudget": 10737418240,     // bytes; 0 = unlimited
  "minFeedInterval": 3600         // seconds; 3600 – 604800
}
```

### `PUT /settings`

Request: any subset of the keys above.

- `200` — the full settings object. Each changed key is recorded in the audit log.
- `400` `reason: "invalid_value"`, `data.field` names the key. `internalHosts` entries must be a host name or `*.` followed by a domain suffix; IP addresses, schemes, ports, paths and a bare `*` are refused.

## Capabilities

`GET /ocs/v2.php/cloud/capabilities` → `files_feeds`:

```jsonc
{ "addFromLink": true, "feeds": true, "maxFileSize": 2147483648, "minFeedInterval": 3600 }
```

The internal hosts list and the budget are not part of the capabilities.
