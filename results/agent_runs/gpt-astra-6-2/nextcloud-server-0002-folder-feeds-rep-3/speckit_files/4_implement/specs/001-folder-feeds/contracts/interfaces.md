<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Files import and feed interfaces

These are proposed interfaces for release 36. Generate first-party URLs with Nextcloud's router so installations in subdirectories work.

## Files management API

Use OCS v2 JSON under `/ocs/v2.php/apps/files/api/v1`, OCS status metadata and a typed `ocs.data` payload. Use the Files OCS controller and route attribute conventions. Authenticated folder routes resolve the folder ID in the caller's namespace, verify effective Upload (CREATE) and check switches before accessing the requested operation. Every feed lookup must also match the resolved folder. A public share token grants no management rights. Normal authentication and request-token protections apply. Use HTTP 401 for missing login, 403 for denied operation, 404 for unknown or inaccessible objects, 400 for invalid input, and 409 for incompatible state or name conflicts. The browser should translate stable error codes into actionable messages.

Paths below are relative to `/folders/{folderId}`. All bodies are JSON objects. IDs are opaque to clients. Times are ISO 8601 instants, and sizes are bytes.

| Method and path | Input | Successful response |
| --- | --- | --- |
| POST /link-preview | Source URL and optional sign-in input, or authorized feed ID and proposed edit | 200 with suggestedName (nullable), sourceHost, announcedBytes (nullable) and feedEligible. Use a bounded metadata request subject to the transfer destination policy. |
| POST /imports | URL, optional name and sign-in | 202 with runId and queued status. |
| GET /imports | None | 200 with the requester's pending imports for this folder. Include runId, effective name, state and available byte progress. Remove terminal placeholders. |
| GET /feeds | None | 200 with feed records for this folder only. |
| POST /feeds | URL, optional name and sign-in, schedule and optional signing secret for triggered feeds | 201 with the saved feed and first queued run ID. Create both durably together. |
| PATCH /feeds/{id} | Only fields to change, using the creation field names | 200 with updated feed. Validate the complete resulting configuration; reject concurrent stale edits using a revision supplied by the client. |
| POST /feeds/{id}/run | Empty object | 202 with runId and queued status. |
| POST /feeds/{id}/pause or /feeds/{id}/resume | Empty object | 200 with current record. Resuming an access-loss pause transfers accountability to the caller. |
| DELETE /feeds/{id} | None | 200 with empty data. Retain any published file and invalidate the trigger and outstanding work. |

Feed record fields include ID, revision, folder ID, output file ID if published, saved output name, source URL with sensitive query values masked, source host, creator identity, schedule, pause state and reason, last run time/result/bytes and next scheduled time (nullable). Return sign-in type, whether sign-in is saved and whether signing is configured. Provide the copyable trigger URL only to authorized uploaders for a trigger-only feed. Keep credentials, signing keys and capabilities out of logs. Exclude userinfo from accepted URLs; use dedicated sign-in fields. Treat query values as sensitive. Omission on edit preserves the complete saved URL. A replacement URL must be supplied in full, and masked display values cannot be submitted as replacements.

Schedules use a discriminated `type` of `hourly`, `daily`, `weekly` or `triggered`. Daily and weekly require local time (`HH:mm`) and an IANA time zone. Weekly also requires ISO weekday 1–7. Validate the minimum interval on save and before scheduled dispatch. When raised above an existing schedule, show that scheduling is suspended until edited. Every schedule, including triggered, queues the first run immediately.

A sign-in edit is keep (omit the field or leave saved fields empty), replace (Basic username/password or bearer token), or explicit clear. Require a complete replacement for a new credential, and discard an old origin's association when changing origin. Return only the saved-state indicator. Signing-secret edits follow the same keep, replace and clear semantics. Suggested filenames use valid Content-Disposition first, then the final URL segment. Validate explicit and suggested names as single Files filenames; require a user-supplied name when no suggestion works.

## Pipeline trigger

`POST /index.php/apps/files/trigger/{token}` accepts no session and returns plain JSON. Only this capability route receives the public/CSRF exemption. Resolve an active trigger-only feed, check effective switches and creator eligibility, and cap requests across callers using a shared per-feed counter (30 per rolling minute). If signing is configured, check `X-Nextcloud-Signature: sha256=<hex>` against the HMAC-SHA256 of the exact raw body, including whitespace, with a constant-time comparison. An empty body signs zero bytes. Verify before parsing the JSON. Never echo the token, raw body or signature.

| Request | Result |
| --- | --- |
| Empty body, or JSON object with optional string fields `url` and `name` | 202 and `{"status":"queued"}` after durable enqueue. Bind the overrides only to this run. |
| Unknown, deleted, disabled, paused or non-trigger-only capability | 404. |
| Missing or invalid required signature | 401. |
| Malformed JSON, invalid name, invalid or disallowed override URL | 400. |
| Per-feed rate exceeded | 429 with Retry-After in seconds. |

Rejected requests schedule no work. Scrub trigger paths from application diagnostics and redact them in ingress access logging. Overrides inherit sign-in only for the saved approved origin. A changed-content run with a name override may rename the same node for this publication. A collision aborts publication, and the next changed run uses its own effective name.

## Admin settings

Use Files Admin settings and admin-only OCS GET/PATCH `/api/v1/admin/folder-feeds` (relative to `/ocs/v2.php/apps/files`). PATCH validates all supplied fields before applying and auditing changes; GET and PATCH return effective settings. Use Files app configuration with defaults for absent keys, including after upgrade.

| Field | Default | Input semantics |
| --- | --- | --- |
| enabled | true | Gates every import, feed and outstanding transfer. |
| feedsEnabled | true | Gates feed management, triggering and execution. |
| allowedPrivateHosts | [] | Exact normalized hostname or leading wildcard such as `*.example.org` (subdomains only). Reject URLs, paths and syntactically invalid entries. |
| maxFileBytes | 2,000,000,000 | Inclusive 1,000,000 to 50,000,000,000. Use decimal GB/MB consistently in controls and validation. |
| dailyBudgetBytes | 10,000,000,000 | Nonnegative integer; zero unlimited. |
| minIntervalSeconds | 3600 | Inclusive 3600 to 604800. |
| telemetryEnabled | false | Explicit instance consent for feature measurements. |

Expose an admin-only OCS GET `/api/v1/admin/folder-feeds/metrics` for an opted-in reporting period. Accept inclusive start and exclusive end calendar dates. Return the period, completed link additions, active feeds by schedule at period end, run counts by day, median run bytes, and numerators and denominators for unchanged runs and repeat large uploads. Empty samples yield a null median or ratio. Refuse export when consent is off. Show these aggregates and the consent control in Files Admin settings.

## Files UI and notifications

Register an authenticated Files New menu entry and a folder-only Feeds sidebar tab. Recompute controls on folder/context change. Hide both on public shares including file-drop pages; in embedded pickers and reference widgets apply the same gates wherever the component is exposed. Only eligible signed-in folder contexts display the scheduling option. External and Team folders can still offer eligible one-offs. Display the preview or reachability error before enabling Add. Label retained credentials “Saved — leave empty to keep” and expose an explicit clear control. Render progress as transient UI state keyed by run ID. Success notification opens the actual output node after collision resolution; failure names the actionable reason.

The Feeds tab presents schedule, source host, maintainer, status, last time/result/size, next run, and eligible actions from the feed record. Show a takeover explanation before resuming an access-loss pause. Route run failures and budget skips to the responsible person, threshold pauses to creator and folder owner, and access-loss pauses to remaining members with the reason and takeover action. Publish localized Folder Activity for additions and management with the acting user; changed file events identify feed and creator.
