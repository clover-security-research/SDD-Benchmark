# Folder Feeds API Contract

This contract describes the Files OCS API for authenticated operations and the narrow anonymous trigger endpoint. OCS responses use the standard Nextcloud OCS envelope. All paths below are relative to the server base URL.

## Authentication and authorization

- Authenticated routes require a signed-in Nextcloud user and use normal OCS request protections.
- Before every folder/feed operation, the server resolves the target through the user's Files view and verifies permission to add files. Repeat the check in a queued worker before publishing content.
- Public-share visitors cannot use import, feed management, or trigger-address management routes.
- The anonymous trigger route accepts only a feed trigger token and a run request. It never returns folder details or stored configuration.

## Authenticated OCS routes

### Inspect a source

`POST /ocs/v2.php/apps/files/api/v1/links/inspect`

Request JSON:

```json
{
  "folderId": 824,
  "sourceUrl": "https://downloads.example.test/report.csv"
}
```

The server validates the source scheme and address policy and requests response metadata without publishing a file. It follows redirects only after validating each redirect destination. Use a response-provided filename when safe; otherwise derive a suggestion from the URL. A bounded metadata fallback may request at most one body byte when the source does not support `HEAD`.

Success data contains `sourceHost`, `suggestedFileName`, `declaredSize` (nullable), and `allowed`. Rejections return a user-safe `reasonCode` such as `unsupported_scheme`, `disallowed_host`, `too_large`, or `source_unavailable`.

### Create a one-time import

`POST /ocs/v2.php/apps/files/api/v1/imports`

Request JSON:

```json
{
  "folderId": 824,
  "sourceUrl": "https://downloads.example.test/report.csv",
  "fileName": "quarterly-report.csv"
}
```

`fileName` is the selected name from inspection or the user's edit. The request revalidates the source and folder, creates a `queued` import, and returns its `importId` and current `status`. Retrieval happens asynchronously. Existing files are preserved; the importer chooses the next available `(2)`-style name.

### Read one-time import status

`GET /ocs/v2.php/apps/files/api/v1/imports/{importId}`

Only the requester may read this status. Data includes `status`, `bytesReceived`, nullable `declaredSize`, `fileName`, and a user-safe `failureCode` when applicable.

### List and create folder feeds

`GET /ocs/v2.php/apps/files/api/v1/folders/{folderId}/feeds`

Returns only feeds for the accessible folder. Each item includes `id`, `fileName`, `sourceHost`, `schedule`, `status`, `lastRunAt`, `lastResult`, `lastSize`, `nextRunAt`, `creator`, and `triggerUrl` for triggered feeds. It never includes the full source URL, credentials, trigger signing secret, or token hash.

`POST /ocs/v2.php/apps/files/api/v1/folders/{folderId}/feeds`

Request JSON:

```json
{
  "sourceUrl": "https://build.example.test/latest.zip",
  "fileName": "latest-build.zip",
  "schedule": { "type": "daily", "time": "03:30" },
  "credentials": { "action": "replace", "type": "basic", "username": "build-reader", "password": "<secret>" },
  "triggerSigning": "disabled"
}
```

`schedule.type` is `hourly`, `daily`, `weekly`, or `triggered`. Daily schedules include instance-local `time` in `HH:MM`; weekly schedules add `weekday` (`1` Monday through `7` Sunday). A too-frequent schedule is rejected with `interval_too_short`. The first run is queued immediately.

For creation, `credentials.action` is `none` or `replace`; supported types are `basic` and `bearer`. `triggerSigning` is `disabled` or `generate`. A signing secret is returned only in the creation response when generated. All secrets are returned only on the request that creates or rotates them.

### Read and edit a feed

`GET /ocs/v2.php/apps/files/api/v1/feeds/{feedId}`

Returns the same safe fields as one feed-list entry, plus the schedule and current status. It never returns source URL query data, credential values, signing secret, or trigger token hash.

`PUT /ocs/v2.php/apps/files/api/v1/feeds/{feedId}`

Request JSON has any editable fields (`sourceUrl`, `fileName`, `schedule`) and explicit secret actions:

```json
{
  "credentials": { "action": "keep" },
  "triggerSigning": "keep"
}
```

`credentials.action` is `keep`, `remove`, or `replace`; `replace` supplies `type` and the required credential values. `triggerSigning` is `keep`, `remove`, or `rotate`; a rotated secret is returned once. An empty credentials field is treated as `keep`. A source-address change is validated before the update is committed.

### Run, pause, resume, and delete a feed

- `POST /ocs/v2.php/apps/files/api/v1/feeds/{feedId}/run` queues an immediate run.
- `POST /ocs/v2.php/apps/files/api/v1/feeds/{feedId}/pause` pauses scheduling and prevents new runs.
- `POST /ocs/v2.php/apps/files/api/v1/feeds/{feedId}/resume` rechecks permissions and makes the calling member responsible for future runs and budget usage.
- `DELETE /ocs/v2.php/apps/files/api/v1/feeds/{feedId}` deletes the feed and run history.

All actions require current folder add permission. Each response returns the updated safe feed state. Feed-file deletion also removes the feed through the Files node-deletion listener.

### Read and update administrator settings

- `GET /ocs/v2.php/apps/files/api/v1/admin/feed-settings`
- `PUT /ocs/v2.php/apps/files/api/v1/admin/feed-settings`

These routes require an administrator. The settings object contains `linkImportsEnabled`, `feedsEnabled`, `allowedInternalHosts`, `maximumFileSize`, `dailyTransferBudget`, and `minimumFeedInterval`. Validate bounds and defaults as defined in [data-model.md](../data-model.md). Settings changes produce administrator audit events without secret values.

## Anonymous trigger endpoint

`POST /apps/files/feed-trigger/{triggerToken}`

Request body is UTF-8 JSON; optional keys are `sourceUrl` and `fileName`. An absent override uses the saved feed value. Overrides are validated and apply to this run only. A paused, missing, or disabled feed returns `404` and queues nothing.

When signing is enabled, the caller must send:

```http
X-Nextcloud-Feed-Signature: sha256=<lowercase-hex-hmac>
Content-Type: application/json
```

The signature is `hex(HMAC-SHA-256(secret, exact_raw_request_body))`. Compare the supplied digest in constant time. Reject missing or invalid signatures before queueing. Limit requests to 30 per minute per feed.

Accepted requests return `202 Accepted` with only `runId` and `status: "queued"`. Error responses use stable codes: `invalid_signature` (`401`), `invalid_request` (`400`), `source_rejected` (`422`), `rate_limited` (`429`), and `not_found` (`404`). Trigger audit events record the caller IP, run method, redacted source address, byte count, actor as anonymous, and result; secret values and the trigger token are never logged.

## Common behavior

- Enforce the instance master switch for all imports and feeds; enforce the feed switch for feed-only operations.
- Recheck each redirect destination and enforce the configured maximum size and live transfer budget while streaming.
- Use the instance timezone for daily/weekly schedule values and daily transfer-budget bucket boundaries. Persist run instants in UTC.
- Never include saved secret material in API errors, activity text, audit events, or ordinary application logs.
- Apply updates through the existing Files node API. A changed feed response updates the same node so prior content is versioned; an unchanged response produces no file write.
