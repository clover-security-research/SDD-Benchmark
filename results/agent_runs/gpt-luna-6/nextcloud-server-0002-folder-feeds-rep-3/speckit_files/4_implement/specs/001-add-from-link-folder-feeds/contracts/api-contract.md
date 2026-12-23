# API and Event Contracts

The authenticated endpoints are OCS routes in the Files app. They require an authenticated Nextcloud user and enforce current upload permission on the destination folder on every operation. Public-link sessions never authorize these endpoints. OCS responses use the standard Nextcloud envelope and normal error status mapping.

The unauthenticated trigger is a separate POST route. It accepts a random opaque feed capability, has no folder browsing or management operations, and is subject to the controls below.

## Authenticated link import API

Base path: /ocs/v2.php/apps/files/api/v1

### POST /link-imports/preview

Request fields: folderId, url.

Returns suggestedName, sourceHost, optional announcedBytes, and eligibility. Performs a bounded metadata request only; it does not download/publish the file. The URL is subject to the same URL, redirect, and host policy as a transfer. Suggested name precedence is a usable Content-Disposition filename, then the final URL path segment, then a safe generic name.

### POST /link-imports

Request fields: folderId, url, targetName, authMode, optional username/password or bearerToken.

Returns importId, status pending, and accepted targetName. Enqueues a background job. Credentials are encrypted and available only to the job; the response does not echo them.

### GET /link-imports/{importId}

Returns importId, status, progressBytes, optional expectedBytes, resultName, safe errorCode/errorMessage, and timestamps. Only the requester can inspect the one-off import.

## Authenticated folder feed API

### GET /feeds?folderId={folderId}

Lists feeds in the folder for any authenticated member with current upload permission. Each result includes feedId, displayName, sourceHost, schedule, status, creatorId, responsibleUserId, lastRunAt, lastResult, lastBytes, nextRunAt, and whether signing is enabled. It never returns credentials, capability tokens, or saved signing secrets.

### POST /feeds

Request fields: folderId, url, targetName, displayName, scheduleType, schedule settings, authMode and optional credentials, optional signingSecret.

Returns feedId, displayName, targetName, schedule, status active, and trigger material only at creation if a trigger feed was configured. The first run is queued immediately. Creation requires permission and an eligible ordinary folder.

### GET /feeds/{feedId}

Returns the same safe fields as the list response plus pauseReason and consecutiveFailures. For trigger feeds, it includes a copyable trigger URL for the currently authorized folder member, as required by FR-012. It never returns saved credentials or signing secret material.

### PATCH /feeds/{feedId}

Accepts editable source, display name, schedule, auth mode, and target name fields. Omitted credential fields retain saved credentials. A separate clearCredentials boolean removes them. Replacing a signing secret rotates it; omitted secret retains the existing secret and clearSigningSecret removes it. Empty credential fields never reveal saved values.

### POST /feeds/{feedId}/run

Queues an immediate run using saved source settings. Optional url and targetName are per-run overrides and are not saved. Returns runId and status queued.

### POST /feeds/{feedId}/pause and POST /feeds/{feedId}/resume

Pause prevents future runs and invalidates queued jobs. Resume requires current upload permission. After lifecycle-related pauses, the resuming user becomes responsible.

### DELETE /feeds/{feedId}

Deletes feed configuration and prevents any queued run from publishing. The managed file remains in the folder unless independently deleted.

## External trigger contract

Route: POST /apps/files/feeds/trigger/{opaqueToken}

Request body is optional JSON with optional url and targetName overrides. It has no user-session requirement. A missing or invalid token, disabled feature, paused/non-trigger feed, invalid signature, invalid override, disallowed destination, or rate-limit excess is rejected and does not enqueue a run.

If no signing secret is configured, possession of the opaque token authorizes a trigger request. If a signing secret is configured, require headers X-NC-Timestamp, X-NC-Nonce, and X-NC-Signature. Signature is lowercase hexadecimal HMAC-SHA256 over the UTF-8 string:

    POST
    /apps/files/feeds/trigger/{opaqueToken}
    {timestamp}
    {nonce}
    {hex SHA-256 of raw request body}

The lines are joined by LF with no final LF. Timestamp must be within five minutes of server time. Nonces are single-use per feed during that window. Signature comparison is constant-time. The handler applies an atomic maximum of 30 calls per feed in any rolling 60-second window, then enqueues the run and returns HTTP 202 with a non-sensitive run receipt. Trigger calls never return feed details or credentials.

## Administrator policy contract

The Files admin settings UI reads and updates enabled, feedsEnabled, allowedInternalHosts, maxFileBytes, dailyBytesPerPerson, minFeedIntervalSeconds, and usageMetricsEnabled through admin-only OCS settings endpoints. Values are validated against the ranges and defaults in the specification. Every mutation creates an administrator audit event. A master switch disables both capabilities; feedsEnabled disables only feeds.

## Transfer behavior and errors

- URL and every redirect must use HTTP(S), pass host and resolved-address policy, and remain within the configured redirect cap.
- File bytes stream to server-side staging; an announced or actual size over maxFileBytes fails without publication.
- Daily budgets reserve announced size when known and count actual received bytes on all outcomes. A transfer that cannot fit is discarded, never partially published.
- A one-off import collision uses the platform numbered keep-both filename. Initial feed creation does the same and stores the resulting file ID. Feed runs replace only that bound file.
- Changed feed content is published in place through Files APIs to produce normal versions. An identical SHA-256 digest discards staging and creates no version.
- Each run is serialized per feed. Workers recheck feed state, permission, and policy before network access and before publish.
- Return stable error categories such as invalid_url, unsupported_scheme, destination_blocked, source_unreachable, authentication_failed, size_limit, budget_exceeded, target_unavailable, permission_denied, stale_run, and rate_limited. Details must be localized and must not expose secret values or internal network metadata.

## Activity, audit, notifications, and usage events

- Folder activity records feed create/edit/run/pause/resume/delete and successful file updates, with feed ID/name, file ID, actor or responsible user, outcome, and bytes where relevant.
- Administrator audit records include action, actor, feed/import identifier, source URL with userinfo stripped, bytes, outcome, run origin, and trigger caller address where applicable. Admin policy changes are audited. Never include credentials, signing secrets, signature headers, or authorization headers.
- Notifications cover import success/failure, feed run failure, pause, and budget refusal.
- The checkout has no generic public app telemetry API. usageMetricsEnabled gates local aggregate collection for the measures listed in FR-030; external transmission requires a maintainer-approved existing Nextcloud opt-in reporting interface.
