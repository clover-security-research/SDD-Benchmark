# Contract: OCS API for links, feeds and admin settings

**Base**: `/ocs/v2.php/apps/files/api/v1` — standard OCS envelope, `OCS-APIRequest: true`, JSON.

**Common rules for every endpoint in this file**

- A signed-in user is required. None of these endpoints is a public page; public-link visitors cannot call them.
- Authorisation is decided on the server from the caller's **current** access, before anything else is done:
  - endpoints taking `folderId`: the caller must be a *folder member* (owner, or Upload/create permission on that folder in their own view);
  - endpoints taking a feed `id`: the feed is loaded, then the caller must be a member of **that feed's** folder.
- `404` is returned alike for an unknown `folderId`/feed `id` and for one the caller is not a member of. Read-only recipients therefore receive no feed data.
- `403` with `reason: "disabled"` when *Add from link* (or, for feed endpoints, feeds) is switched off.
- Responses never contain sign-in details, the signing secret, or content returned by a source. Errors carry a machine-readable `reason` and a translated `message`.
- User endpoints are rate-limited per user (`#[UserRateLimit]`); values are set during implementation (suggested: 60 calls per minute for checks, 30 for creations).
- Controllers carry OpenAPI annotations; `apps/files/openapi.json` is regenerated. Response shapes are declared in `apps/files/lib/ResponseDefinitions.php`.

## Shared shapes

```text
Auth (request only)
  { "type": "none" }
  { "type": "basic", "username": string, "password": string }
  { "type": "token", "token": string }
  # omitted on feed update = keep what is saved

Schedule
  { "type": "hourly" }
  { "type": "daily",  "time": "HH:MM" }
  { "type": "weekly", "weekday": 1..7, "time": "HH:MM" }
  { "type": "trigger" }

Reason (failure category)
  "unreachable" | "auth_refused" | "not_found" | "too_large" | "budget_reached"
  | "timed_out" | "storage" | "name_conflict"

PendingLink
  { "id": int, "folderId": int, "fileName": string, "sourceHost": string,
    "status": "queued" | "running", "bytesReceived": int, "bytesExpected": int | null }

Feed
  { "id": int, "name": string, "folderId": int, "fileId": int | null, "fileName": string,
    "sourceUrl": string, "sourceHost": string,
    "authType": "none" | "basic" | "token",
    "hasSigningSecret": bool,
    "schedule": Schedule & { "timezone": string | null, "effectiveInterval": int | null },
    "triggerUrl": string | null,                # only for "trigger" feeds
    "paused": bool,
    "pauseReason": null | "manual" | "failures" | "creator_access_lost" | "unsupported_location",
    "running": bool,
    "lastRun": null | { "time": int, "result": "updated" | "unchanged" | "failed" | "skipped",
                         "reason": Reason | null, "size": int | null },
    "nextRun": int | null,
    "creator": { "id": string, "displayName": string } }
```

## Links

### `POST /links/check` — check an address while the dialog is open (FR-003)

Request: `{ "folderId": int, "url": string }`

- Applies the URL rules and the address policy, then sends one `HEAD` request **without** sign-in details (redirects handled as for downloads).
- `200`: `{ "suggestedName": string, "size": int | null, "needsSignIn": bool, "feedsAllowed": bool, "schedules": ["hourly"?, "daily"?, "weekly", "trigger"] }`
  - `feedsAllowed` is false when feeds are off or the folder is not a supported location; `schedules` lists what the minimum interval permits.
- `400` `reason`: `invalid_url`, `credentials_in_url`, `unreachable` (message: "This address can't be reached from Nextcloud"), `too_large`.
- A source that does not answer `HEAD` usefully is not an error: the name falls back to the address and `size` is `null`.

### `POST /links` — add a link (US1)

Request: `{ "folderId": int, "url": string, "fileName"?: string, "auth"?: Auth }`

- Re-validates everything `check` validated; validates `fileName` strictly when given; refuses when the announced size exceeds the limit or the remaining daily budget.
- `202`: `PendingLink`. The download runs in a background job; the outcome arrives as a notification.
- `400` as for `check`, plus `invalid_name`; `429` `budget_reached`.

### `GET /links?folderId={id}` — the caller's own pending links in a folder

- `200`: `PendingLink[]` (only links the caller added).

### `DELETE /links/{id}` — cancel a pending link

- Only the user who added it. `200` `{}`; `404` otherwise. A running download stops at its next progress step and leaves nothing behind.

## Feeds

### `GET /feeds?folderId={id}` — feeds of a folder (FR-022)

- `200`: `Feed[]`. Before answering, each returned feed's creator access is re-evaluated (a feed whose creator lost access is returned already paused).

### `POST /feeds` — create a feed (US2)

Request: `{ "folderId": int, "url": string, "name"?: string, "fileName"?: string, "auth"?: Auth, "schedule": Schedule, "signingSecret"?: string }`

- Folder must be a supported location (`400` `unsupported_location` otherwise); schedule must respect the minimum interval (`400` `schedule_not_allowed`).
- If `fileName` is taken by another node, the feed gets a "keep both" name.
- `201`: `Feed`; the first run is queued immediately.

### `GET /feeds/{id}` → `200` `Feed`

### `PUT /feeds/{id}` — edit (US3)

Request: any of `name`, `url`, `fileName`, `auth`, `schedule`, `signingSecret` (`string` to set, `null` to remove; omitted = unchanged).

- `url` with a different origin than the saved one while sign-in details are saved and `auth` is omitted ⇒ `400` `auth_required_for_new_host`; nothing is saved.
- `fileName` equal to another node's name ⇒ `409` `name_conflict`; nothing is renamed.
- `200`: `Feed`.

### `DELETE /feeds/{id}` → `200` `{}`. The feed's file stays in the folder.

### `POST /feeds/{id}/pause` → `200` `Feed` (`pauseReason: "manual"`)

### `POST /feeds/{id}/resume` → `200` `Feed`

- When the feed was paused with `creator_access_lost`, the caller becomes `creator`.
- `400` `unsupported_location` when the folder still cannot host feeds.

### `POST /feeds/{id}/run` — Run now

- `202` `Feed` with `running: true`, or `409` `already_running` when a run is in progress (nothing is queued). `400` `paused` for a paused feed.

### `POST /feeds/{id}/trigger-token` — regenerate the trigger URL (FR-030)

- Only for `trigger` feeds. `200`: `Feed` with the new `triggerUrl`; the old URL stops working at once.

## Admin settings

Administrators only (default for controllers without `#[NoAdminRequired]`).

### `GET /link-fetch/settings`

`200`: `{ "enabled": bool, "feedsEnabled": bool, "internalHosts": string[], "maxSize": int, "dailyBudget": int, "minInterval": int }`

### `PUT /link-fetch/settings` — `#[PasswordConfirmationRequired]`

Request: any subset of the fields above.

- Validation: ranges from [data-model.md](../data-model.md#admin-settings-app-config-app-id-files); each `internalHosts` entry is a host name, an IP literal, or `*.` followed by a suffix of at least two labels.
- `200`: the full settings object. `400` `invalid_setting` naming the field; nothing is saved when any field is invalid.
- Every changed field produces one audit entry with administrator, old value and new value.
