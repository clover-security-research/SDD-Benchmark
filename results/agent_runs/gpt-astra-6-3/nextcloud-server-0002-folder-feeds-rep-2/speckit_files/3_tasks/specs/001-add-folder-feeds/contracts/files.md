<!--
SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Files interface contract

Proposed JSON routes relative to /index.php/apps/files. Require authenticated session, standard request-token protection for mutations and live folder Upload access on every member request. Match all IDs to the folder. Return 401 unauthenticated, 403 forbidden or disabled, 404 inaccessible object, 409 stale state or conflict, 422 invalid input with stable code and safe localized reason. Never expose raw exceptions.

## Member routes under /folders/{folderId}

| Method and suffix | Input and success |
| --- | --- |
| GET /feeds | 200 capabilities, allowed schedules and direct folder feed rows |
| POST /link-check | Source, 200 suggestedName or null, host and nullable length |
| POST /imports | Source and name, 202 import ID |
| GET /imports | 200 caller's pending IDs, names, bytes and optional totals |
| POST /feeds | Source, name, label, schedule and optional signingSecret, 201 feed with initial run ID |
| GET /feeds/{id}/runs | Cursor pagination, 200 times, filenames, bytes, outcomes and reasons |
| PATCH /feeds/{id} | Changed creation fields and generation, 200 refreshed row |
| POST /feeds/{id}/pause or /resume | 200 refreshed row, confirm takeover in UI when applicable |
| POST /feeds/{id}/runs | 202 run ID for active feed |
| DELETE /feeds/{id} | 204, keep file |

Source includes url and optional auth with method none, basic (username/password) or bearer (token). Blank saved fields keep same-origin credentials, none clears, origin changes require explicit none or fresh login. Never echo secrets. Show “Saved — leave empty to keep”. Blank signing secret retains, explicit clear disables. Validate HTTP(S) on change and submit. Prefer valid Content-Disposition attachment filename then decoded final path segment, otherwise prompt. Validate all names with Files rules, reject separators, traversal and empty names.

Schedule kind hourly, daily, weekly or triggered. Daily and weekly require local HH:mm, weekly also ISO weekday 1–7. Rows include ID, generation, label, saved and actual names, source host, creator, schedule, state/reason, last time/result/bytes, next time or null, auth method, signing configured and copyable URL only for triggered feeds. Use no-store responses.

## External POST /feed-trigger/{capability}

Only this route permits anonymous, sessionless, CSRF-exempt requests. Count all calls for a resolved feed in an atomic sliding 60-second window across clients. Return 429 after 30. Unknown, disabled, paused or wrong schedule returns 404. When signing is configured verify X-Feed-Signature as sha256= followed by lowercase hex HMAC-SHA256 over exact raw bytes with UTF-8 secret using constant-time comparison before parsing. Missing or incorrect signature returns 401.

Accept zero bytes or JSON object with optional string url and name independently. Reject duplicate, unknown or malformed fields (400), unsafe destinations or names (422) and known collisions (409). Recheck collisions at publication. Never accept folder or auth changes. Return 202 {"status":"queued"} only after durable enqueue. All rejections enqueue nothing.

## Admin GET and PUT /settings/link-imports

Admin only. GET returns effective settings. PUT validates complete object atomically and returns 200 normalized settings or 422. allowLinks and allowFeeds default true on install and upgrade. maxBytes defaults 2 GB (1 MB–50 GB), dailyBytes 10 GB (nonnegative, zero unlimited), minimumSeconds 3600 (3600–604800). Use decimal units. privateHosts defaults empty, one exact hostname or leading *. wildcard per line. Reject schemes, ports, paths and malformed patterns. Parent switch controls both features.
