<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Offboarding interface contracts

Proposed v1 routes below use the OCS v2 prefix `/ocs/v2.php/apps/offboarding/api/v1` and standard OCS responses except binary downloads. Browser sessions use the usual CSRF protection. Connector endpoints use JSON bodies and signature authentication. Use opaque IDs and stable machine-readable error codes with localized human messages.

## Plan and Files surfaces

| Relative method and route | Caller, input and outcome |
| --- | --- |
| GET /successors?leaver={uid}&search={term} | Authorized manager only. Return paginated enabled accounts instance-wide, excluding leaver, with eligible caller first labelled “Me”. |
| POST /plans | Authorized manager supplies leaver, successor, ISO local lastWorkingDay, optional cutoffTime and message. Return 201 for creation or 200 with the existing open plan after update. Return plan ID, revision, state and resolved cutoff. |
| GET /plans/{id} | Only leaver, current successor, original creator, leaver's managing team leads and instance/Offboarding admins. Return schedule, source, successor, changes, allowed actions, execution summary and aggregate personal statistics. |
| PATCH /plans/{id}, POST /plans/{id}/cancel | Manager supplies expected revision. Return revised plan. Stale revision, cancellation after execution claim or attempted edit of a terminal plan yields 409. |
| PUT /plans/{id}/folders/{fileId} | Leaver in handover only. Update explicit personal flag and/or plain-text note on an owned folder. Leaver sees their selections and notes through My offboarding. |
| GET /plans/{id}/personal.zip | Stream authenticated leaver-only ZIP before cutoff. Revocation applies to further reads. |
| POST /plans/{id}/grants | Current successor supplies visible node ID, colleague UID and scoped read permissions. Return grant ID. Recipient sees granted subtree through Files/DAV. Revalidate original scope and current privacy at resolution. |
| POST /requests/{id}/decision | Original incoming sharer submits approve or decline. Return durable decision and resulting grant when approved. Repeated identical decisions return the recorded outcome. |
| POST /plans/{id}/retry, GET /plans/{id}/report.pdf | Only instance/Offboarding administrators retry a failed execution. Return 202 with current cursor. Report download requires creator, successor or instance/Offboarding admin and returns application/pdf. |

Create/update/cancel require instance or Offboarding administration, delegated user administration of a non-admin target within scope, or enabled team-lead initiation with authority to disable that target. Scope the list to visible plans. Validate authorization before disclosing membership or writing. Denied calls return 403 or a non-disclosing 404 for an inaccessible object. Invalid fields return 400. My offboarding and Accounts consume these contracts. The Files sidebar fetches a folder note only after checking the current viewer, successor and visible node identity. Deny preview PUT, MOVE, DELETE, PROPPATCH, restore and write through all protocol aliases.

## HR ingress and polling

Use POST /connectors/{connectorId}/events and GET /connectors/{connectorId}/events/{eventId}. Send OCS-APIRequest: true. Sign the UTF-8 string formed by joining uppercase method, canonical route (the absolute request path, without host), decimal Unix timestamp and exact body bytes with a single LF between fields. GET signs an empty body. Reject query parameters on these routes. Use HMAC-SHA256 with the displayed secret as UTF-8 key, lowercase hex in X-Offboarding-Signature and timestamp in X-Offboarding-Timestamp. Verify against the active connector credential, constant-time, within ±300 seconds. Return 401 for bad credentials or timestamps before returning delivery information.

After declarative preset mapping, a creation has this shape:

```json
{
  "eventId": "hr-109",
  "departureId": "employment-end-42",
  "type": "leaver.created",
  "employeeEmail": "ben@example.test",
  "successorEmail": "ana@example.test",
  "lastWorkingDay": "2027-02-12",
  "cutoffTime": "18:00",
  "callbackUrl": "https://hr.example.test/offboarding/status"
}
```

A stable external departure reference binds distinct events for one departure (map the HR record ID, or use the original creation event ID on updates/cancellations). Bind receipts to their actual plan. Updates carry changed fields and identify the employee. Cancellations require employee and departure reference only. Resolve unique effective primary addresses for required parties before mutation. Missing or ambiguous matches return 202 with event ID, delivery reference and unmatched outcome. Unknown cancellation records an unapplied outcome and closes the departure reference. Terminal bindings reject later changes. A matched new event returns 202 with plan ID and delivery reference. A processed identical event returns 200 with the original outcome. Reusing an event ID with different content returns 409.

Unsigned Setup samples return mapping diagnostics only. An admin can approve one exact pilot submission for a designated test UID. A valid accepted signed submission promotes Setup to Live. Paused submissions return 409 without processing. Signed polls remain scoped to that connector and return eventId, planId (nullable), status, step, message and lastAttempt (nullable timestamp, HTTP status and first 2048 response bytes after secret redaction). Never expose credentials, personal paths or notes.

## Connector administration and callback

Instance and Offboarding admins use /admin/connectors to list/create named presets, map payload fields and approve default and alternative destinations. Detail actions support mapping samples, pilot approval, pause/resume, rotation, deletion and latest 500 deliveries, most recent first. Show state, event URL, sanitized payload, processing result and callback history. Return generated secret only in successful creation/rotation responses. Audit connector actions, revoking old credentials on rotation. Show “From HR (<connector name>)” for connector-originated plans.

POST JSON {eventId, planId, status, step, message} for each committed status transition to the originating event's approved destination or connector default. Associate later lifecycle transitions with the most recent accepted event for that departure and retain transition sequence for audit. Validate destination on each hop, constrain resolved addresses to approved targets, omit inbound credentials, restrict redirects to approved destinations preserving POST semantics and cap hops. Explicit admin approval may include an on-premises endpoint. A 2xx ends delivery. Persist non-2xx and transport failures (null HTTP status on transport failure). After initial failure schedule successive delays of 1, 5, 15 and 60 minutes, then hourly. Stop at 24 hours from the initial attempt. Polling remains available after exhaustion.

## Operators and observers

* `occ offboarding:list` shows plan IDs, parties, due time, status and failed step. `occ offboarding:retry <planId>` accepts a failed plan from the trusted instance operator and uses the same retry service. `occ offboarding:connector:list` shows connector IDs, names, states and event addresses. Commands return zero on success and nonzero with a diagnostic on error.
* Delegable Offboarding settings expose team-lead initiation (on), default cutoff (18:00 instance time) and reply template (“<name> has left <organisation>. Please contact <successor>.”).
* Typed created, updated, cancelled, cutoff-started and cutoff-completed events carry planId, leaverUid and successorUid plus transition identity for deduplication. Emit after the corresponding state is durable. Public events carry no folder data.
