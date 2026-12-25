<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Files feed interfaces

## Authenticated OCS v1

Proposed routes use `/ocs/v2.php/apps/files/api/v1`, OCS envelopes and JSON data. Use normal Nextcloud authentication, CSRF protection for cookie-authenticated mutations, and a separate admin-only settings controller. Resolve folder eligibility before any preview, list, read or mutation. Scope nested IDs to the folder. Public share tokens grant no access to this API.

| Method and path below the prefix | Request | Success data |
| --- | --- | --- |
| POST /folders/{folder}/link-preview | url, optional auth, optional feedId for authorized same-origin saved auth | 200 host, suggestedName or null, announcedBytes or null, allowed schedules. Validate immediately with debounced UI calls; discard stale results. |
| POST /folders/{folder}/imports | url, optional safe name and auth | 202 runId, queued |
| GET /folders/{folder}/imports/{run} | Requester in eligible folder | 200 state, bytes, optional total, result, reason, published fileId/name |
| GET /folders/{folder}/feeds | Direct folder only | 200 array of feed summaries |
| POST /folders/{folder}/feeds | url, optional name/auth, schedule, optional signingSecret | 201 feed summary and queued initial runId |
| PATCH /folders/{folder}/feeds/{id} | revision, changed fields only | 200 updated summary |
| POST /folders/{folder}/feeds/{id}/{action} | pause, resume or run; takeover confirmation on lifecycle resume | 200 summary for pause/resume; 202 runId for run |
| DELETE /folders/{folder}/feeds/{id} | Current revision | 200 deleted ID; last file stays |
| GET or PATCH /admin/folder-feeds | PATCH includes only changed settings | 200 validated effective settings |

Summary fields include feed ID and revision, defaultName, sourceHost, masked editable source, hasSavedSignIn, auth mode, signingEnabled, schedule, timezone, nextRun or null, creator, status/reason, lastRun time/result/bytes and triggerUrl only for triggered feeds. Treat the capability as confidential. Send Cache-Control no-store. Keep sensitive URL components via omitted-field edits. No response echoes stored credentials or signing secrets.

Schedule kind is hourly, daily (local HH:MM), weekly (ISO weekday and HH:MM) or triggered. For auth accept none, basic (username/password) or bearer (token). Empty edit controls preserve saved values. An explicit credential replacement must be complete. A filename is one basename accepted by Files filename validation. Never treat it as a path. Use the folder's collision naming convention starting at (2) at initial publication. Later rename conflicts fail the run. An override changes only the current run's target name; restore the default on the next successful ordinary run.

Use 401 for unauthenticated management, 403 for denied operations, 404 for inaccessible objects where existence would leak, 400 for invalid input and 409 for stale revisions, incompatible state or ineligible recurring schedules. Background failures appear as run results with localized reason codes.

## Build trigger

`POST /index.php/apps/files/feeds/trigger/{capability}` uses a normal public controller and plain JSON. Accept empty body, an empty JSON object, or an object with optional string fields `url` and `name`. Validate overrides before admission, and repeat URL policy checks at fetch time. For signed feeds require `X-Nextcloud-Feed-Signature: sha256=<lowercase hex HMAC-SHA256>` over the exact body bytes with the configured secret, including the empty byte string. Use the platform HMAC function and constant-time comparison. Read raw body before JSON decoding. Do not log the capability or signature.

Return 202 with `{"status":"queued","runId":"…"}` only after durable admission. Unknown, paused, disabled, retired and non-triggered feeds return 404. Bad signature returns 401, invalid body or override 400, and the 31st accepted candidate in a rolling minute 429 with Retry-After. Rejections do not enqueue work. Use the server's trusted-proxy-aware client address for audit.

## UI and transport

The New dialog offers URL, name, optional site sign-in and, on eligible folders, Keep this up to date with schedule and signing controls. Confirm Add or Create feed; surface one-off progress and link the final notification by ID. The Feeds tab lists only this folder, permits member edits and Run now, explains pauses and offers explicit takeover. Use shared eligibility and action handlers for authenticated picker/reference folder contexts. Suppress all entry points on public pages including File Drop, and on read-only contexts. Admin settings appear under Admin settings → Files.

Accept absolute HTTP(S), validate host and port and reject URL userinfo. Match normalized exact hosts or wildcard suffixes on whole DNS-label boundaries. No implicit approval for the suffix apex. Apply instance outbound restrictions for public addresses, allow private destinations only by explicit scoped rule, and classify all resolved IPv4/IPv6 addresses. Pin the validated destination while retaining TLS hostname verification. Revalidate preview, every redirect (maximum five), override and actual connection. A HEAD refusal permits path-based naming with unknown size; perform full admission checks again on GET headers. Use 30 seconds for connection establishment and stream longer bodies. Apply the instance proxy policy to every hop. Do not forward credentials across origins.
