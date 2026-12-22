<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Files interfaces

## Authenticated management

Use OCS v2 JSON responses and normal Nextcloud session or API authentication and request protections. Routes below are relative to `/ocs/v2.php/apps/files/api/v1`. Resolve and authorize the destination before inspecting data or queueing work. Missing and inaccessible feed IDs return the same response. The public-share UI exposes neither action, and embedded consumers receive controls only where the authenticated folder context supports them.

| Operation | Route | Input and result |
|---|---|---|
| Check link | POST `/folders/{folderId}/link-check` | Source URL and optional auth. Returns suggested filename, normalized host and nullable size, or safe validation error. |
| Import file | POST `/folders/{folderId}/link-imports` | Source URL, filename and optional auth. Returns 202 and attempt ID. |
| Read import status | GET `/link-imports/{attemptId}` | Requester only, with current folder access. Returns state and safe result, plus final name and file ID on success. The dialog uses the ID to update its pending placeholder. |
| List or create feeds | GET or POST `/folders/{folderId}/feeds` | Create accepts display name, source, filename, auth, schedule and optional signing key for triggered feeds. Returns created feed and queued initial attempt. List returns member-visible summaries. |
| Edit or delete feed | PATCH or DELETE `/feeds/{feedId}` | Edit accepts changed configuration and revision. Revision mismatch or destination conflict returns 409. Delete invalidates work and removes the feed record, leaving the current file. |
| Run, pause or resume | POST `/feeds/{feedId}/{action}` | `run` returns 202 and attempt ID. `pause` and `resume` return updated summary. Resume can transfer responsibility after an eligibility pause. |
| Copy trigger URL | GET `/feeds/{feedId}/trigger-url` | Returns capability URL only for triggered feeds and eligible members. Use no-store response headers. |
| Files admin policy | GET or PUT `/link-transfer-policy` | Admin only. Typed settings with full validation before update. Return normalized policy. |

Member summaries include display name, configured filename, source host, auth/signing configured flags, schedule, creator, pause reason, last run time/result/size, next run and revision. Credentials and signing keys are write-only. Blank auth fields retain saved values on same-origin edits, explicit replacements replace them, and mode `none` clears them. Accept an explicit signing-key clear action. The frontend shows a sanitized error category for invalid sources, denied addresses, size/budget/quota limits, source failures and conflicts. It never echoes secrets. Hourly, daily, weekly and triggered schedules are supported. Reject recurring schedules below the configured minimum.

Admin settings default to master/feed enabled, an empty internal-host list, 2 GiB per file and 10 GiB per member per day. Accept 1 MiB through 50 GiB per file, nonnegative daily bytes with zero unlimited, and minimum recurrence from one hour to one week.

## External trigger

`POST /index.php/apps/files/feed-trigger/{token}` accepts an empty body or an optional JSON object with string keys `source` and/or `filename`. Bound the raw body to 16 KiB and reject extra fields. Use saved source and configured filename for omitted values. Overrides apply to this attempt. Saved source credentials may accompany an override only if the origin matches. Validate overrides before enqueue and again at execution under current policy. Use HTTPS for the Nextcloud endpoint.

For signing, send `X-Nextcloud-Feed-Signature: sha256=<64 lowercase hex characters>` using HMAC-SHA256 of the exact raw body, including zero bytes for an empty body. Require no session cookie or CSRF token. Include a no-store header and safe response body:

- 202 with queued status and attempt ID after durable acceptance.
- 404 for unknown token, unavailable, paused or ineligible feed.
- 401 for required signature missing or invalid.
- 400 for invalid JSON, fields, filename or inadmissible source.
- 413 for oversized body and 429 with `Retry-After` for exceeding 30 requests per rolling minute per feed.

Do not return redirect responses to the caller or include the token in structured logs, core request context, reverse-proxy or web access logs.

## Integration contracts

Publish sanitized folder activity and, when enabled, admin audit events for policy and feed changes and transfer outcomes. Include changed field names and applicable actor, feed ID, source host, byte count, outcome, initiator and trigger client IP from trusted request metadata. Exclude URL user info, path/query/fragment and all credential material. Notify requester on import completion or failure, charged user on allowance failure, creator on failed feed run, creator and owner on five-failure pause, and eligible members on creator-ineligibility pause.

Opt-in usage aggregates expose links added, feeds by schedule type, runs per day, median run size with documented bucket resolution, unchanged fraction and fraction of large uploads repeating a folder/name within 48 hours. Expose counts supporting the denominators and comparable before/after measurement windows.
