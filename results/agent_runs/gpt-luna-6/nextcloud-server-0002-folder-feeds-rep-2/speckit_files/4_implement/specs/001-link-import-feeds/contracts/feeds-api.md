# Files Link Imports and Feeds API Contract

This contract describes the member/admin OCS API and the anonymous trigger endpoint for the implementation in `apps/files`. Authenticated APIs use the Nextcloud OCS v2 envelope. Route paths below are relative to the Files app's OCS base path. OCS responses include `ocs.meta` and `ocs.data`; endpoint payloads below describe `ocs.data`.

All request bodies use UTF-8 JSON. Unknown fields are rejected. Source URLs must be absolute `http` or `https` URLs without URL user-info. The API never returns a full source URL or source credential. It returns the normalized source host, credential-configured flag, and signing-secret-configured flag.

## Authentication and Authorization

- Member endpoints require an authenticated Nextcloud user session and the normal OCS request protections.
- For every folder-scoped action, the server resolves the folder node, rejects public-share sessions, and checks that the caller can create files in the folder before listing or mutating feeds. Permission checks are repeated in queued workers before fetching and before publishing.
- Feed management is folder-wide: every user who can create files can manage all feeds in that folder.
- Feed creation and link imports are unavailable for public-link visitors, including public shares that grant upload permission.
- Feed creation is unavailable in group folders and external-storage mounts.
- Admin settings endpoints require the Nextcloud administrator authorization enforced by the server controller.
- The external trigger endpoint requires no Nextcloud session. Its opaque token grants run-only capability for one trigger-only feed; it cannot list, edit, pause, or delete that feed.

## Common Shapes

### `FeedSummary`

```json
{
  "id": 31,
  "folderId": 840,
  "fileId": 913,
  "fileName": "build.tar",
  "sourceHost": "artifacts.example.net",
  "credentialsConfigured": true,
  "schedule": {
    "type": "weekly",
    "weekday": 1,
    "time": "04:30",
    "timezone": "Europe/Berlin"
  },
  "state": "active",
  "pausedReason": null,
  "lastRun": {
    "at": "2026-12-22T08:00:00Z",
    "outcome": "succeeded",
    "bytes": 488120,
    "contentChanged": true
  },
  "nextRunAt": "2026-12-28T03:30:00Z",
  "consecutiveFailures": 0,
  "createdBy": "alice",
  "responsibleUser": "alice",
  "triggerUrl": null,
  "triggerToken": null,
  "signingSecretConfigured": false
}
```

Before the first successful fetch, `fileId` is null; that run creates the file only after receiving a complete source body. If the chosen name conflicts at publish time, the server chooses a non-conflicting name and stores it with the new file. For a trigger-only feed, `schedule.type` is `trigger_only`, `nextRunAt` is null, and `triggerUrl` is the trigger endpoint while `triggerToken` is the bearer capability exposed to folder members who can add files. Send the token in the `Authorization` header, never as a URL parameter. The trigger token and signing secret are omitted from activity, audit records, notifications, and logs. A signing secret is accepted only as a write-only create/update value; it is never returned.

### `ImportStatus`

```json
{
  "id": 58,
  "state": "running",
  "targetName": "release.zip",
  "sourceHost": "downloads.example.net",
  "bytesReceived": 1048576,
  "resultFileId": null,
  "errorCode": null,
  "createdAt": "2026-12-22T08:00:00Z",
  "completedAt": null
}
```

Allowed states: `queued`, `running`, `succeeded`, `failed`, `skipped`, and `cancelled`. Error codes are stable user-safe identifiers and do not include source response bodies or URLs.

## Member OCS Endpoints

### Create one-time import

`POST /link-imports`

Request:

```json
{
  "folderId": 840,
  "sourceUrl": "https://downloads.example.net/release.zip?token=write-only",
  "fileName": "release.zip",
  "auth": {
    "type": "basic",
    "username": "build-reader",
    "password": "write-only"
  }
}
```

`auth` is optional and supports `none`, `basic` (`username`, `password`), or `token` (`token`). Full source URLs and auth values are encrypted in persistence and never echoed. `fileName` may be omitted to request a source-suggested name. Auth headers are sent only to the original origin (scheme, hostname, and port); an HTTPS-to-HTTP redirect is rejected when credentials are configured.

Accepted response: `202 Accepted` with `ImportStatus` in `queued` state. Reject before queuing if the feature is disabled, folder permission is absent, the context is a public share, the mount is ineligible, or source validation fails.

### Read import status

`GET /link-imports/{importId}`

Returns `200` and `ImportStatus`. Only the requesting user can read the one-time import status.

### List feeds in a folder

`GET /folders/{folderId}/feeds`

Returns `200` with `{ "feeds": [FeedSummary, ...] }`. Lists only feeds directly attached to the requested folder, not descendant folders. Trigger-only entries include their trigger endpoint and bearer token.

### Create a feed

`POST /folders/{folderId}/feeds`

Request:

```json
{
  "sourceUrl": "https://artifacts.example.net/build.tar?token=write-only",
  "fileName": "build.tar",
  "schedule": {
    "type": "daily",
    "time": "04:30",
    "timezone": "Europe/Berlin"
  },
  "auth": {
    "type": "token",
    "token": "write-only"
  },
  "signingSecret": null
}
```

Schedule forms:

- `{ "type": "hourly" }`
- `{ "type": "daily", "time": "HH:MM", "timezone": "IANA/Zone" }`
- `{ "type": "weekly", "weekday": 1, "time": "HH:MM", "timezone": "IANA/Zone" }` where weekday is ISO 1–7
- `{ "type": "trigger_only" }`

`signingSecret` is optional and write-only. If omitted on create, no signature is required. Create queues the initial run immediately and returns `201 Created` with the new `FeedSummary` and current run ID. Reject an interval more frequent than the administrator's minimum. Auth headers are sent only to the original origin; an HTTPS-to-HTTP redirect is rejected when credentials are configured.

### Read or edit a feed

`GET /feeds/{feedId}` returns `200` and `FeedSummary`.

`GET /feeds/{feedId}/runs` returns `200` with `{ "runs": [FeedRunSummary, ...] }` ordered newest first. Each run summary contains `id`, `runType` (`initial`, `scheduled`, `manual`, `triggered`), `state`, `requestedBy` (nullable), `startedAt`, `completedAt`, `bytesReceived`, `contentChanged` (nullable), and a safe `errorCode` (nullable). Never include a source URL override, credentials, signing secret, trigger token, or raw remote response details.

`PATCH /feeds/{feedId}` accepts any of the create fields. Omitted source URL/auth values preserve their current saved values. A supplied `sourceUrl` replaces the encrypted saved URL. Credentials are preserved when `auth` is omitted; `{ "type": "none" }` explicitly removes them. A supplied signing secret replaces it; `"signingSecret": null` clears it. Return `200` with the updated `FeedSummary`.

### Run, pause, resume, and delete a feed

- `POST /feeds/{feedId}/run` queues an immediate member-requested run and returns `202` with `{ "runId": 94, "state": "queued" }`.
- `POST /feeds/{feedId}/pause` pauses the feed and clears its next run; returns `200` with `FeedSummary`.
- `POST /feeds/{feedId}/resume` revalidates the current caller and folder, assigns responsibility to the caller when resuming a creator-lifecycle pause, queues an immediate run, and returns `202` with `{ "feed": FeedSummary, "runId": 95 }`.
- `DELETE /feeds/{feedId}` deletes the feed and its run history; returns `204 No Content`.

All actions require the folder permission described above. Paused feeds reject manual and trigger runs until resumed. A file deletion removes its associated feed.

## Administrator OCS Endpoints

### Read and update feature settings

- `GET /admin/link-imports/settings`
- `PUT /admin/link-imports/settings`

The request and response contain:

```json
{
  "linkImportsEnabled": false,
  "feedsEnabled": false,
  "approvedInternalHosts": ["build.internal.example", "*.ci.internal.example"],
  "maxFileSizeBytes": 1073741824,
  "dailyBudgetBytes": 0,
  "minimumFeedIntervalSeconds": 3600
}
```

`approvedInternalHosts` accepts normalized exact host/IP entries and leading `*.` subdomain patterns. It rejects schemes, ports, paths, malformed patterns, and empty host labels. The master switch gates imports and feeds; the feed switch only gates feed actions. `dailyBudgetBytes: 0` means unlimited. Settings changes are validated, audited, and enforced again by workers.

## Anonymous Trigger Endpoint

`POST /feeds/trigger`

This is a non-OCS route so an external system can call it without a Nextcloud user session. It is accepted only for an active trigger-only feed. The caller sends the opaque token in `Authorization: Bearer {opaqueToken}`; the token is not put in the URL, which avoids leaking it through ordinary request-target logs. The route does not return feed details.

Required header:

```http
Authorization: Bearer {opaqueToken}
```

Optional JSON body (maximum 64 KiB):

```json
{
  "sourceUrl": "https://artifacts.example.net/next-build.tar?token=write-only",
  "fileName": "next-build.tar"
}
```

Both values apply only to this run. The source URL, if supplied, is subjected to the same URL, approved-host, redirect, maximum-size, and daily-budget rules as a member-created feed. A trigger request cannot supply credentials.

If the feed has a signing secret, callers must send:

- `X-Feed-Timestamp`: Unix seconds, within ±300 seconds of server time.
- `X-Feed-Signature`: lowercase or uppercase hex HMAC-SHA-256 of `timestamp + "\n" + rawRequestBody`, keyed with the configured secret.

Signatures are compared in constant time. Empty bodies are signed as the empty byte string after the timestamp and newline. A request without a valid signature does not queue a run.

Successful acceptance returns `202 Accepted` with `{ "runId": 96, "state": "queued" }`. Invalid token, disabled/paused feed, malformed request, or invalid signature returns an error without starting a run. A request beyond the limit of 30 per rolling 60 seconds per feed returns `429 Too Many Requests` and `Retry-After`. The rate limit is applied before queue insertion and is enforced atomically across server workers.

## Error Semantics

Use OCS error envelopes for OCS routes and standard JSON error bodies for the trigger route. Return:

- `400` for malformed input or unsupported schedule/auth values.
- `401`/`403` for missing authentication or insufficient permission on member/admin APIs.
- `404` for a resource not visible to the caller; the trigger route also uses `404` for unknown or inactive bearer tokens.
- `409` when the feature is disabled, an operation conflicts with feed state, the mount is unsupported, or current settings disallow the action.
- A known-size or streaming size-limit failure discovered by a background job is returned as a terminal `failed` or `skipped` `ImportStatus`/run result with error code `file_too_large`; the already accepted asynchronous request is not changed to `413`.
- `429` for trigger rate limiting.
- `202` only after a durable job/run record has been created.

Background failures and size/budget skips are represented in status/history and delivered through the required notification path; they do not change the acceptance response for an already queued job.
