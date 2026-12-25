<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Interface contracts

Paths below are proposed app interfaces. Interactive JSON routes use the OCS v2 base `/ocs/v2.php/apps/offboarding/api/v1`, normal session or app authentication, OCS response envelopes and standard CSRF handling. Errors use 400 for invalid input, 403 for a forbidden action, 404 for an undisclosed resource and 409 for stale revisions, frozen plans or ineligible successors.

| Method and relative route | Authority and effect |
|---|---|
| GET /successors?leaver= | Authorised manager. Enabled local accounts except leaver; put eligible caller first, labelled Me. |
| POST /plans | Manager supplies leaverId, successorId, lastWorkingDay and optional local cutoff and message. Return 201 for create or 200 for update of the open plan, with ID, revision, state, resolved cutoff and zone. |
| GET /plans and /plans/{id} | Scope results to creator, leaver, successor and authorised managers. Include source badge, current step and personal totals. |
| PATCH /plans/{id}, POST /plans/{id}/cancel | Authorised manager supplies expected revision. Replace successor and revoke former generation atomically. Reject once cutoff begins. |
| PUT /plans/{id}/folders/{nodeId} | Leaver sets supplied personal flag and/or note until cutoff. Resolve ownership, storage and ancestry server-side. Notes visible to authorised readers only on eligible work. |
| GET /plans/{id}/export | Leaver only before cutoff. Stream ZIP over canonical selection roots, preserving relative paths and checking plan validity while streaming. |
| GET /plans/{id}/report.pdf, POST /plans/{id}/retry | Plan viewers may download the redacted report when available. Only instance or Offboarding admins can retry. |
| POST /reshare-requests/{id}/accept | Authenticated original sharer only. Recheck recipient, source and sharing restrictions, grant once or return prior result. |
| /connectors and /connectors/{id} | Instance or Offboarding admins list, create, update, pause, resume, rotate, test and delete. Show secret only on creation/rotation. GET /connectors/{id}/deliveries shows newest 500 masked deliveries with callback result. |

**UI and Files.** Accounts provides schedule/edit/cancel and a From HR badge with connector name. My offboarding shows the schedule, summary, note/mark controls and personal ZIP. At the successor's Files root expose “Handover from <leaver name>” by normal DAV PROPFIND/GET. Support safe sharing with the source item's policy and work-folder notes in the sidebar. Deny PUT, MOVE, DELETE, restore, version rollback and recursive re-sharing by colleagues. Check listing, direct node lookup, thumbnails, search, histories, public and embedded consumers against the same policy. After transfer expose “Handover from <leaver> (YYYY-MM-DD)” with a persistent numeric suffix on collision.

**Settings and operators.** Instance admins delegate Offboarding through Settings and configure lead initiation (on), local cutoff (18:00) and absence template (“<name> has left <organisation>. Please contact <successor>.”). Limit connector management, delivery logs and retry to instance/Offboarding admins. Register occ offboarding:plans:list, offboarding:connectors:list and offboarding:retry <plan-id> for trusted CLI operators. Return nonzero for missing plans and invalid transitions. List state, source and step without secrets or personal paths.

## HR HTTP contract

Use plain JSON at `/index.php/apps/offboarding/hr/v1/connectors/{connectorId}`. The event address accepts POST /events. Normalize a preset/mapped payload to eventId, type (created, updated, cancelled), employeeEmail, optional successorEmail, lastWorkingDay, cutoff, message and callbackUrl. Require successorEmail and lastWorkingDay on creation. Update/cancel must identify the open plan for that employee and connector. A connector cannot take over another connector's plan.

- Headers X-Offboarding-Timestamp (Unix seconds) and X-Offboarding-Signature (lowercase hex) authenticate POST as HMAC-SHA256(secret, timestamp + "." + raw body bytes). Compare in constant time and require clock skew ≤300 seconds. Select the secret by route connector. Reject malformed signatures, never downgrade a signed request to a sample. Unsigned Setup returns a mapping preview only. Reject invalid Live requests with 401. Paused ingestion returns 409, deleted returns 404.
- Return 202 with deliveryId and planId for a matched event or deliveryId and outcome unmatched for missing/ambiguous accounts. Identical processed replay returns 200 with original IDs. Conflicting reuse of an event ID returns 409. Invalid mappings or unapproved callback overrides return 400 before plan mutation. An absent override selects the approved default.
- GET /deliveries/{deliveryId} uses the same headers, signing timestamp + ".GET." + the exact canonical route path including connector and delivery IDs. No query parameters. Authenticate prior to lookup in Setup, Live and Paused and deny deleted credentials. Return 404 for a delivery outside the authenticated connector. Response includes eventId, deliveryId, nullable planId, status, step, message, lastAttemptAt, httpStatus and diagnostic.
- POST JSON callback snapshots contain eventId, planId, status, step and message. Accept only approved exact HTTPS destinations, independently validate resolved IPs and pin the connection, require explicit approval for internal endpoints and refuse redirects. Treat only 2xx as success. Retry after 1, 5, 15 and 60 minutes then hourly until 24 hours. Strip credentials, headers, markup and control characters from diagnostics, truncate safely to 2048 bytes. Suppress secret-bearing raw payload fields from logs.

**App integrations.** Publish typed Nextcloud events for created, updated, cancelled, cutoff started and completed, carrying plan ID, leaver UID and successor UID. Consumers receive a stable revision/effect identity for deduplication. The mailbox adapter takes an administrator-configured mailbox identity for the leaver, start instant, replacement, reply text and deterministic plan key; it must upsert and verify an open-ended reply on the receiving mail system. Surface unavailable/failed provisioning at step 7. Keep device acknowledgement and later receipt of external mail asynchronous.
