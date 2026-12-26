<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Interface contracts

## Authenticated app routes

Relative to /apps/offboarding. Use AppFramework JSON responses, session authentication, CSRF checks for mutations and server policy on every request. Return 403 for forbidden actions, 404 for hidden records, 409 for stale revision or state, 422 for invalid fields. Require revision on edits. Lists are scoped and paginated.

| Method and path | Input and result |
|---|---|
| GET /plans and /plans/{id} | Visible summaries and safe history, personal totals only for other viewers |
| GET /successors?leaver=…&search=… | Authorised chooser, eligible Me first, paged UID/display name |
| POST /plans | leaver, successor, day YYYY-MM-DD, optional time HH:mm and message. Return 201 new or 200 updated, id, revision, deadline, status and origin |
| PATCH /plans/{id} | successor, day or time and revision. Return current plan |
| POST /plans/{id}/cancel or /retry | revision, updated plan. Retry restricted to operations admins |
| PUT /plans/{id}/folders/{node} | leaver sends personal and/or note with revision. Return new revision and totals |
| GET /plans/{id}/folders/{node} | leaver state or eligible successor note only |
| GET /plans/{id}/archive or /report | leaver ZIP during preparation or creator/successor PDF, private no-store |
| POST /decisions/{id}/approve | original sharer only, idempotent receipt |
| GET or PUT /settings | instance admin only, lead creation, default time and reply template. Delegation via settings framework |
| GET or POST /connectors | operations admins list or create with name, product, mapping, default callback. Creation returns address and secret once |
| PATCH or DELETE /connectors/{id} | edit configuration or retire |
| POST /connectors/{id}/{action} | pause, resume, rotate (one-time secret) or test (explicit real pilot confirmation) |
| GET /connectors/{id}/deliveries | newest 500, payload, verification, outcome and callback summary |

Files mount uses standard DAV PROPFIND/GET and read-only history downloads. Deny writes, restores and deletes. Existing share API only permits policy-approved read-only colleague grants from eligible live nodes. Recheck all grants on use.

## HR transport

Public app routes POST /hr/{connector}/events and GET /hr/{connector}/events/{eventId}. No query parameters. Require X-Offboarding-Timestamp in Unix seconds within ±300 seconds. Optional only in Setup, X-Offboarding-Signature is lowercase hex HMAC-SHA256 with the displayed secret bytes over timestamp, uppercase method, exact encoded app-relative path beginning /hr/, and raw body joined with LF, empty final field for GET. Compare in constant time before mapping. Reject invalid or missing required authentication with 401, paused with 403, deleted or unknown with 404. Apply promotion to Live on valid authentication including polling.

Canonical JSON after product mapping

```json
{"eventId":"hr-42","type":"create","employee":"ben@example.org","successor":"ana@example.org","day":"2027-02-15","callback":"https://hr.example.org/status"}
```

Update uses the same shape. Cancel needs only eventId, type cancel and employee. Require unique exact primary email matches across all accounts after standard normalization. Reject malformed data with 422 and locked or absent update targets with 409. Return 200 with eventId, outcome processed and planId, duplicate with original nullable planId, or unmatched with null planId. Record received before processing. Scope polling by connector and event, return 404 across connectors.

Callback POST JSON contains eventId, planId, status, step (nullable ordinal), message (safe summary) and change sequence for deduplication. Poll returns those fields plus outcome and lastAttempt (null or attemptedAt, nullable httpStatus, responsePrefix and error code). Unmatched status is null. Use latest originating event override then connector default. Treat 2xx as success. Retry after 1, 5, 15, 60 minutes then hourly until 24 hours from first attempt. Validate resolved destination and each redirect against instance approvals, allow explicitly approved internal hosts, cap redirects at five and preserve POST without forwarding credentials.

## Operations

Trusted occ commands offboarding:plans and offboarding:connectors list IDs and state without secrets. offboarding:retry <planId> prints accepted step or exits nonzero for unknown or nonfailed plans. Audit CLI actor. Publish typed PlanCreated, PlanUpdated, PlanCancelled, CutoffStarted and PlanCompleted events after commit with planId, leaverUid, successorUid and history sequence.
