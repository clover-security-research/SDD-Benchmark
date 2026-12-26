<!-- SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Files HTTP and UI contracts

Proposed AppFramework JSON routes under `/index.php/apps/files/api/v1/link`. Generate links with the instance URL generator. Require logged-in sessions, normal CSRF checks for mutations and current folder Upload access, except for admin-only policy and the isolated public trigger. Resolve nested resources within their folder. Treat IDs as strings. Return a stable error code and localized safe message. Use 400 for invalid input, 401 for missing authentication, 403 for denied or disabled operations, 404 for unavailable resources and 409 for stale revisions, paused runs or name conflicts.

| Method and relative route | Input | Successful response |
|---|---|---|
| POST /folders/{id}/preview | url, optional authorized feedId and auth action | 200 suggestedName, nullable size, canFeed and allowed schedules |
| POST /folders/{id}/imports | url, optional filename and auth | 202 importId, runId |
| GET /folders/{id}/imports/{importId} | Requester only | 200 state, bytes, nullable total. Remove placeholder and refresh listing on completion or expiry (404). |
| GET /folders/{id}/feeds | Direct children only | 200 array of feed summaries |
| POST /folders/{id}/feeds | Source, optional filename, displayName, schedule, auth and signing | 201 summary and initial runId |
| GET /folders/{id}/feeds/{feedId} | Member | 200 summary, editable source without sensitive parameters and revision |
| PATCH /folders/{id}/feeds/{feedId} | revision and changed fields only | 200 revised summary |
| POST /folders/{id}/feeds/{feedId}/{action} | pause, resume, run-now or rotate-trigger, revision | 200 summary or 202 runId for run-now |
| DELETE /folders/{id}/feeds/{feedId} | revision | 204 |
| GET or PUT /policy | Admin reads or replaces full policy | 200 validated policy |

Summaries contain id, displayName, configured and current filenames, host, creator, schedule, timezone, pause/suspension reason, last run time/result/bytes, nullable nextDue, auth type, signingConfigured and copyable triggerUrl only in triggered mode. Use ISO 8601 timestamps and byte counts. Never serialize secret payloads. Omit URL to retain it, allow path-only edit retaining protected query, require explicit complete replacement to change query. Reject URL userinfo. Use no-store for sensitive responses.

Auth actions are keep, remove or replace with basic (username and password) or bearer (token). Signing accepts keep, remove or replace with secret. Blank edit fields mean keep. Display “Saved — leave empty to keep”. Require replace or remove for saved auth on origin change. Preview may reuse auth only on the bound origin. Invalid destinations show “This address can't be reached from Nextcloud”. Validate decoded response filename, then URL basename, with Files filename rules. Explicit name takes precedence. Reject path separators, dot segments and invalid names. Prompt if no valid suggestion. Number from (2) before extension.

Schedule kind is hourly, daily with HH:mm, weekly with ISO weekday and HH:mm, or triggered. Policy fields are enabled and feedsEnabled (both true), internalHosts (empty, exact DNS names or *.suffix per line), maxBytes (1 MB–50 GB, default 2 GB), dailyBytes (nonnegative, default 10 GB, zero unlimited), minHours (integer 1–168, default 1). Display instance time and unit conversion.

## Public trigger

Only POST /trigger/{token} is public and CSRF exempt. Generate 32 random bytes encoded as base64url. Redact this route in request logging including deployment proxy logs. No session authority. Apply the shared rolling limit before parsing. Accept zero bytes or a UTF-8 JSON object with optional string fields `url` and `filename`. Reject unknown, duplicate or invalid fields. Verify signing before decoding. Use `X-Feed-Signature: sha256=<lowercase hex HMAC-SHA256>` over exact raw bytes using the configured UTF-8 secret and constant-time comparison. Validate effective source and name before enqueue. Never modify defaults.

Return 202 with runId and state queued, 400 malformed or refused override, 401 invalid or missing required signature, 404 unavailable including disabled, paused, rotated or wrong mode, 429 with Retry-After on excess. No rejected call queues work.

## Event consumers

Folder Activity shows member-visible changes and outcomes with actor/cause, creator and file/feed identity. Filter at read time. Notify requester on import success or failure, creator on failure or budget skip, creator and owner at five failures, current members on eligibility pause with former creator and takeover instructions. Audit policy and feed changes by field and actor, recording only “sign-in changed” for credentials. Include run ID, parent ID, cause, manual UID or trigger client address, sanitized source, bytes and outcome. Strip secrets, query, fragments and sensitive path tokens before constructing events, logs or exceptions. Opted-in reports expose only link counts, feeds by schedule, daily runs, median bytes, unchanged fraction and repeat upload rate.
