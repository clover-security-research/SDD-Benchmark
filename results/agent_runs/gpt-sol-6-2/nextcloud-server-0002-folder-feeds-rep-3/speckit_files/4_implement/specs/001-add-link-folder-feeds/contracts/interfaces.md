<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->


# Files Interfaces

Proposed authenticated OCS routes use the existing Files versioned routing and response conventions beneath `/ocs/v2.php/apps/files/api/v1`. Apply the standard authentication and CSRF protections. IDs are opaque to callers. Every folder operation resolves the caller's current Upload rights in that folder. Import status is restricted to the requester.

| Method and path | Request and response |
| --- | --- |
| POST `/folders/{folderId}/link-probe` | Source URL and optional sign-in input. Returns suggested filename or a safe validation error. Probe uses the guarded transport and bounded metadata retrieval |
| POST `/folders/{folderId}/link-imports` | URL, optional explicit filename and sign-in input. Returns 202 with import ID and queued status |
| GET `/folders/{folderId}/link-imports/{id}` | Returns progress, terminal status and safe error or resulting file ID |
| GET, POST `/folders/{folderId}/feeds` | List eligible folder feeds or create one and queue its first run. Create accepts display name, URL, filename, credential selection, schedule and signing configuration |
| PATCH, DELETE `/folders/{folderId}/feeds/{id}` | Edit fields with revision checking or delete only the definition. Credential input explicitly selects keep, replace or clear |
| POST `/folders/{folderId}/feeds/{id}/{action}` | Explicit pause, resume, run-now or rotate-trigger operation. Run-now returns 202 and run ID. Rotation returns a replacement trigger URL |

Feed responses expose ID, display name, source host, schedule, creator, pause state, last run time/result/size, next run, saved filename and revision. Expose only safe credential metadata and the copyable trigger URL to eligible members. Editors can enter a replacement source URL. Signing secrets are supplied by the editor and never returned. Use localized, bounded error messages and stable reason codes for rejected destinations, conflicts, quotas and budget limits. Refresh the Files listing after successful import and reconcile progress across reloads.

## External trigger

`POST /index.php/apps/files/feed-trigger/{token}` is a sessionless, POST-only route. Treat the URL as sensitive and exclude it from app-level logs and audit payloads. Deployments should redact this route's token segment in access logs. Empty body uses saved defaults. Optional JSON object accepts only `sourceUrl` and `filename`. Reject invalid types, unknown keys and malformed input with 400 and oversized bodies with 413.

On signed feeds require `X-Nextcloud-Feed-Signature: sha256=<hex>`, the HMAC-SHA256 of the exact raw body using the configured secret, compared in constant time. A URL override requires a signing-enabled feed and valid signature. Enforce credential-origin and destination policies at execution. Return 401 for missing or invalid required signatures, 404 for unavailable feeds or revoked tokens, 429 at the shared 30-calls-per-minute per-feed limit and 202 with an opaque run ID once durably queued. Apply the rate limit across callers using a shared rolling window. Never wait for the fetch to acknowledge.

## UI and administration

- New → Add from link appears for eligible authenticated folders. Provide filename suggestion, override, progress placeholder and success or failure notification. Clear the placeholder after outcome and refresh the file list on success.
- The folder Feeds tab exposes schedule, run history summary, credential editing, lifecycle actions and trigger URL copy. For access-paused feeds, the resume action states that it changes the responsible account.
- Public share contexts receive neither feature. Eligible authenticated Team folder and external storage views receive only one-off imports. Embedded views use the same eligibility checks and expose actions only where they provide the corresponding folder surfaces.
- Files administration exposes the master switch and feed switch (both on), internal host rules (empty), maximum file size (2 GB, 1 MB–50 GB), daily budget (10 GB, zero unlimited) and minimum recurring interval (one hour, one hour–one week). Persist validated values in Files app configuration. Use binary byte units and display explicit MiB/GiB labels.
