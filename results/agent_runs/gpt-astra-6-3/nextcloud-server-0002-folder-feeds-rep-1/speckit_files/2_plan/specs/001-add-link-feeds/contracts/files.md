<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Files interface contract

## Authenticated API

Use JSON OCS v2 under `/ocs/v2.php/apps/files/api/v1/link-imports` with normal session or app authentication and OCS request protections. Return data in ocs.data. Require current signed-in folder Upload for every folder operation, including reads. Reject public sessions. Scope IDs to folder and restrict import status to requester.

| Method and relative path | Input and success |
| --- | --- |
| POST /folders/{id}/preview | source, optional name and auth → 200 suggestedName, host, feedEligible, announcedBytes or null |
| POST /folders/{id}/imports | same → 202 importId, runId, queued |
| GET /folders/{id}/imports/{importId} | 200 state, bytes, optional total, fileId or safe reason |
| GET /folders/{id}/feeds | 200 name-sorted feed summaries |
| POST /folders/{id}/feeds | import input plus schedule and optional signing secret → 202 summary and initial runId |
| PATCH /folders/{id}/feeds/{feedId} | revision and changed fields → 200 summary |
| POST /folders/{id}/feeds/{feedId}/{action} | pause or resume → 200 summary, run → 202 queued and runId |
| DELETE /folders/{id}/feeds/{feedId} | 200 deleted flag |
| GET or PUT /settings | administrator only, read or validate and replace configuration → 200 effective settings |

Summary contains id, revision, name, targetId and current name, source host, creator, schedule, pause reason, last time/result/bytes, next due or null, auth type, signing enabled and triggered-only copy URL. Accept replacement source without returning sensitive URL components. Auth is anonymous, basic (username/password) or bearer (token). Omitted or blank secrets keep existing values, explicit remove clears them. Require replacement or anonymous selection for changed origin. Display “Saved — leave empty to keep”. Schedule is hourly, daily with HH:mm, weekly with ISO weekday and HH:mm, or triggered. Display instance zone.

Settings default master and feeds true on installation and upgrade, private hosts empty (one DNS hostname or *.suffix per line, descendants only), maximum 2 GB (1 MB–50 GB), minimum 3600 seconds (3600–604800), daily 10 GB (zero unlimited). Master gates both, feeds switch gates feeds only. Keep admin settings accessible while disabled.

Use 400 invalid input, 401 unauthenticated, 403 denied or disabled, 404 unavailable resource and 409 stale revision or name conflict. Refused addresses show “This address can't be reached from Nextcloud”. Never echo upstream errors.

## Build trigger

POST `/index.php/apps/files/feeds/trigger/{token}` as plain HTTP without account or session authority. Generate an opaque high-entropy capability and redact it in access logs. Accept zero bytes or a JSON object with only optional string fields `source` and `name`. Validate syntax, destination and basename before queueing. Overrides expire with this run. Never send saved authorization to another origin.

For signed feeds require `X-Nextcloud-Feed-Signature: sha256=<lowercase hex>` using HMAC-SHA256 keyed by UTF-8 secret over exact body bytes. Compare in constant time before parsing or enqueueing. Limit all callers collectively to 30 calls per rolling minute per feed. Return 202 `{"status":"queued"}`, 400 invalid, 401 failed signing, 404 uniformly unavailable including paused or wrong schedule, 429 excess. Return no feed details.

## Events

Folder Activity names actor and action for imports and feed changes, plus creator, feed, target and run result for deliveries. Filter by current visibility. Notify requester on import completion, responsible person on budget skips and recipients in [lifecycle](../data-model.md) on failures or takeover. Audit actor, changed field names, reason and time, using only “sign-in changed” for credentials. Include run and feed/import IDs, source origin only, bytes, result, origin and manual actor or trusted request client IP. Exclude secrets, raw bodies, paths, queries and tokens from diagnostics.
