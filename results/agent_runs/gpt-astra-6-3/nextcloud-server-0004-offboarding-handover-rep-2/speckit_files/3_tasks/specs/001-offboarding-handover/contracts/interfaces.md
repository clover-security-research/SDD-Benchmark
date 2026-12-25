<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Proposed Nextcloud 36 interfaces

## Authenticated app

Use JSON under /apps/offboarding/api/v1 with session authentication, CSRF checks for mutations and server-side policy before lookup disclosure or effects. Return 400 for malformed input, 403 for denied actions, 404 for invisible resources, 409 for locked or stale plans with authorised current progress, 422 for invalid business fields. Use opaque string IDs and ISO 8601 timestamps.

| Method and resource | Input and result |
|---|---|
| GET /successors?leaver=uid&q=term | Paged enabled accounts excluding leaver, eligible caller first as Me |
| GET /plans and /plans/{id} | Scoped list or detail including identities, creator, source label, message for leaver, schedule with zone, state, revision, progress, retry status and aggregate personal totals |
| POST /plans | leaver, successor, lastDay (YYYY-MM-DD), optional cutoff (HH:mm) and message. Return 201 or 200 on repeat with current plan |
| PATCH /plans/{id} | revision and changed successor, lastDay or cutoff. Return updated plan |
| POST /plans/{id}/cancel or /retry | Revision for cancellation, return closed plan or 202 for accepted retry |
| PUT /plans/{id}/folders/{fileId} | Leaver only, optional personal boolean and note text. Return effective selection and totals |
| GET /plans/{id}/personal.zip | Leaver only, private no-store archive during preparation |
| GET /plans/{id}/report.pdf | Creator or responsible admin and successor only, private PDF |
| POST /consents/{id}/accept | Original sharer only, return existing or new grant |
| GET or PUT /settings | Instance admin reads or changes FR-01 settings |
| GET or POST /connectors | List or create with name, preset, mapping, approved destination references and optional default. Return event URL, state and secret once on creation |
| PATCH or DELETE /connectors/{id} | Change mapping, name or destination, or retire |
| POST /connectors/{id}/{action} | pause, resume, rotate or test. Rotation returns new secret once. Test maps a sample and exercises callback with synthetic data only |
| GET /connectors/{id}/deliveries | Last 500 with payload, outcome and callback summary |

Instance and offboarding admins manage all plans and exclusively control retries and connectors. Delegated account admins manage non-admin targets. Team leads need current disable scope and creation enabled for new plans. Creator, current successor and leaver additionally have detail visibility only, with explicit role-specific operations above. Never infer storage rights from plan visibility.

Accounts exposes Start offboarding and progress. Personal settings exposes My offboarding. Files exposes a destructive warning before marking, ZIP, notes sidebar and live root “Handover from <leaver name>”. DAV files, versions and trash allow scoped listing and reads only. Reject writes, restores and deletes. Allow successor sharing only through validated colleague grants. Hidden resources are absent from discovery and return 404. Administration → Offboarding → HR connectors offers generic JSON and mapped HR product presets, sample mapping, state badge and real-effect warning before enabling Setup.

## Connector HTTP

Use separate JSON routes under /apps/offboarding/hr/v1/connectors/{connectorId}. No browser authority. POST /events accepts mapped fields as in this canonical example.

```json
{"eventId":"pilot-1","type":"leaver.created","employeeEmail":"ben@example.test","lastDay":"2030-06-30","successorEmail":"ana@example.test","callbackUrl":"https://hr.example.test/status"}
```

Require full creation fields for leaver.updated too. leaver.cancelled needs only eventId, type and employeeEmail. callbackUrl always optional. GET /events/{eventId} uses an empty body. Require X-Offboarding-Timestamp in Unix seconds within ±300 seconds. X-Offboarding-Signature is lowercase hex HMAC-SHA256 using the displayed secret as UTF-8 key over timestamp, uppercase method, exact encoded request path and raw body joined by LF without extra terminator. No query parameters. Reject invalid signatures even in Setup. Permit missing signatures only in Setup. Lock connector and recheck key version, pause and mode before processing. First valid signed schema-valid POST switches to Live even if unmatched. Polling never promotes.

Return 202 with eventId, outcome and planId for processed events, 200 duplicate with original result reference, 422 unmatched with null planId, 409 for conflicting ID reuse or noneditable plan. Reject stale or invalid authentication with 401, paused with 403, deleted or foreign event with 404. Match primary email uniquely across all accounts before checking eligibility. Poll only within authenticated connector.

POST JSON callbacks carry eventId, planId, status, step (1–8 or null), message (safe text) and sequence. Poll returns the same latest fields plus outcome and latestCallback (null or attemptedAt, httpStatus nullable and responseText limited to 2048 bytes). Use event override then connector default. No destination means poll only. Treat 2xx as success. Retry after successive delays of 1, 5, 15, 60 minutes then hourly until 24 hours from enqueue. Recipients deduplicate by eventId and sequence.

## Operator and app integration

Expose occ offboarding:plans, occ offboarding:connectors and occ offboarding:retry <plan-id> to trusted server operators. Lists omit secrets and paths. Retry exits nonzero for absent or nonfailed plans. Dispatch typed PlanCreatedEvent, PlanUpdatedEvent, PlanCancelledEvent, CutoffStartedEvent and PlanCompletedEvent after commit with planId, leaverId, successorId and sequence for deduplication.
