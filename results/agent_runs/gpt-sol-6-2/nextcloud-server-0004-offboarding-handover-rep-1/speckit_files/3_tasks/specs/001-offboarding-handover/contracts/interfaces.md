<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Interface contracts

## Nextcloud UI and session APIs

Use versioned authenticated OCS routes under `/ocs/v2.php/apps/offboarding/api/v1` and normal session and CSRF protections on browser mutations.

| Interface | Operation and access |
| --- | --- |
| Accounts and plans | `GET /plans` gives a paginated actor-filtered list. `POST /plans` creates or updates the editable plan for `leaverUid` using `successorUid`, `lastWorkingDay`, optional `cutoffTime` and optional message on creation. `GET /plans/{id}` returns the authorized summary. `PATCH /plans/{id}` revises successor or schedule with expected revision. `POST /plans/{id}/cancel` uses the same revision check. Offer “Me” first when eligible. |
| Plan representation | ID, participants, local day and effective cutoff, source, original creator, status, revision, stage and aggregate summary. Return 403 for an unauthorized operation, 404 for a hidden resource, 409 for incompatible state or stale revision, 422 for invalid schedule or assignment. No private paths or note bodies in the plan summary. |
| My offboarding and Files | `GET /me` exposes the leaver's summary. Owner-only `PUT /plans/{id}/personal/{fileId}` sets or clears a mark and `PUT /plans/{id}/notes/{fileId}` replaces or removes a note. Short plain text is rendered escaped. A plan-scoped download streams a ZIP for the leaver before claim. |
| Preview and sharing | Files root mount under the current successor's own standard DAV namespace. Read eligible live items and read-only trash/version projections. Deny content edits, deletion, write-through copy/move into the preview and history restore. Apply current central sharing rules to share creation and all recipient paths. Load an eligible folder's note in the authenticated Files sidebar. |
| Retry, reports and incoming share actions | `POST /plans/{id}/retry` is limited to instance and Offboarding admins. Reports available to original creator and successor through plan report and PDF endpoints, with administrators able to inspect operational results under plan policy. A notified original sharer uses a session-bound action with a stable share intent and current sharing permission check. |
| Settings | Connector list/create/edit, isolated sample test, pause/resume, secret rotation, delete, and paginated diagnostic log. Restrict connector and log actions to instance and Offboarding admins. Return secret once from create/rotation, exclude it from all other representations. |

Authorization evaluates current scope before operations. Instance admins may manage all leavers. Offboarding admins cover non-admin leavers. Delegated user admins cover non-admin leavers in scope. Team leads cover leavers they may already disable when the setting is enabled. Participants and authorized creators/managers see only the allowed plan projection. Report details observe the personal aggregate rule even for administrators.

## HR endpoints

Use JSON at `/index.php/apps/offboarding/api/v1/hr/{connectorId}/events` for POST and append `/{eventId}` for GET. Connector and event IDs use 1–128 ASCII letters, digits, underscores or hyphens. Require HTTPS. Send `X-Offboarding-Timestamp` as decimal UTC epoch seconds and `X-Offboarding-Signature` as lowercase hex HMAC-SHA256 using the issued secret string as key. The signing input is uppercase method, literal configured request path, timestamp and exact request body, joined with LF bytes. GET signs an empty body. Reject query strings and timestamps outside ±300 seconds. Verify the signature before mapping fields or performing plan operations.

After configured mapping, fields are `eventId`, `action` (`create`, `update`, `cancel`), `employeeEmail`, optional `callbackDestinationId`, and for create/update `successorEmail` and `lastWorkingDay` (ISO local date). Apply defaults through the ordinary plan service. Replays with matching event ID and payload digest return the original acknowledgement. The same ID with different payload returns 409. A successful acknowledgement uses HTTP 200 and fields `eventId`, `outcome` (`applied`, `unmatched`, `unapplied`), nullable `planId`, and optional safe reason code. Use 400 for malformed submissions, 401 for failed verification and reject paused/deleted connectors. Match a unique effective primary email across all accounts before validating roles. Connector updates and cancellations require an open editable plan owned by that connector. Create may update its existing editable plan. Manual-plan and other-connector collisions are unapplied.

GET returns only that connector's event result, plus its latest available status payload, nullable last attempt time and nullable HTTP status. Return 404 for unknown or foreign events. Protect Setup sample mapping and log views through the administrative session API.

## Callbacks

POST JSON with `eventId`, `planId`, `status`, `step`, `message` and a stable `deliveryId` and monotonic `sequence`. Take the latest accepted applied event and active approved destination when committing the status. Use the current approved default when the event supplies none. Revalidate destination enrollment and connector state at send. Follow a redirect only when its exact destination is independently enrolled, use a small fixed hop limit, and verify the actual peer against the approved resolution with TLS validation. Use the same delivery ID for retries. Treat 2xx as acknowledged. After failure wait 1, 5, 15 and 60 minutes, then one hour after each failure, with no attempts beyond 24 hours from enqueue. While paused, suppress pending delivery and retain only unexpired work for resume. A removed destination suppresses attempts. Logs may show the last 500 events and up to 2 KB of sanitized diagnostics per attempt. Polling omits response bodies.

## Operations and events

Provide Symfony commands `occ offboarding:plan:list`, `occ offboarding:plan:retry <plan-id>` and `occ offboarding:connector:list`. Use trusted local OCC operator context. Print identifiers, state and safe operational summaries, with a nonzero status for rejected retry. Never include secrets or personal folder names.

Publish typed OCP events after committed creation, update, cancellation, cutoff start and completion. Include plan ID, leaver UID, successor UID and the committed revision, with a stable event identity for consumer deduplication. Audit actor or connector, cutoff stages and retry outcomes, and connector lifecycle changes. Use leaver Activity for creation and changes and successor Activity for assignment and completion.
