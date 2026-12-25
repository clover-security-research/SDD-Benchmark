<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Proposed Nextcloud 36 interfaces

## Authenticated surfaces

Use JSON OCS v2 under `/ocs/v2.php/apps/offboarding/api/v1`, standard OCS envelopes, session CSRF protection and generated OpenAPI definitions. Return 200 on success, 400 invalid input, 401 unauthenticated, 403 forbidden action, 404 invisible resource, 409 stale revision or locked state. Filter before pagination, counts and lookups.

| Method and relative route | Contract |
|---|---|
| GET /plans and /plans/{id} | Scoped summaries with plan ID, revision, state, leaver, successor, source, message, date, time, zone, progress, allowed actions and aggregate personal count/size |
| GET /successors?leaver=…&search=… | Authorized manager only. Page enabled instance accounts excluding leaver, eligible self first as Me |
| POST /plans | Accounts → Start offboarding. Require leaver, successor and workingDay (YYYY-MM-DD), optional cutoff (HH:mm) and message. Return created or updated summary |
| PATCH /plans/{id} and POST /plans/{id}/cancel | Require revision, patch supplied editable fields only. Return current summary |
| POST /plans/{id}/retry | Failed only, return resumed step |
| PUT or DELETE /plans/{id}/folders/{fileId}/personal or /note | Leaver only during handover. Require acknowledgement of permanent deletion and inability to recall downloads for marks. Note accepts plain text |
| GET /plans/{id}/archive and /report | Stream no-store ZIP for preparing leaver or PDF for creator and successor only. Validate safe relative archive names |
| POST /plans/{id}/grants | Successor selects visible work ID and local colleague. Return dependent read grant |
| POST /decisions/{id}/confirm | Original sharer only via Re-share with successor notification. Idempotent confirmation |
| GET or PUT /settings | Instance admin controls delegated section groups, team-lead creation (true), cutoff (18:00 instance time) and absence template |
| GET or POST /connectors, PATCH or DELETE /connectors/{id} | List or configure mapped connector per data model. Return submission URL and state. Reveal generated secret once on creation or rotation |
| POST /connectors/{id}/{action}, GET /connectors/{id}/deliveries | pause, resume, rotate or test. Test uses synthetic data and a marked diagnostic callback without plan mutation. Logs newest first, maximum 500 |

Instance and Offboarding admins manage all plans, retries and connectors including logs. Delegated user admins manage non-admin targets. Team leads need current disable authority and the creation switch for new starts. Also allow read-only summaries to creator, leaver, current successor and leaver group admins. Never infer file rights from summary visibility.

My offboarding shows summary, deletion totals, archive and reminder. Notify leaver in-app and by account email on creation, successor immediately on assignment without acceptance. Publish leaver creation/change and successor assignment/completion Activity. Send creator and successor report links in-app and by account email only. For HR use connector creator. Report includes history, actors, all step attempts, file counts/bytes, share totals by disposition, roles, admin exceptions and aggregate personal deletion.

Only successor sees “Handover from <leaver name>” at Files and DAV root. Expose read-only versions and Deleted files plus matching sidebar notes. Colleagues see granted work only. Check ownership, generation and ancestry for listings, search, thumbnails, direct IDs, history, DAV and downstream reads. Deny writes, deletes and restores. Apply identical restrictions in public and embedded renderers, without exposing preparation controls. Final folder is “Handover from <leaver> (<YYYY-MM-DD>)”. Default absence is “<name> has left <organisation>. Please contact <successor>.”

## HR JSON transport

Dedicated app routes under `/index.php/apps/offboarding/hr/v1/{connectorId}`. POST /events accepts this canonical object after field mapping.

```json
{"eventId":"hr-37","type":"leaver.created","employeeEmail":"ben@example.test","successorEmail":"ana@example.test","workingDay":"2027-02-10","cutoff":"17:30","message":"Please prepare notes","callback":"https://hr.example.test/status"}
```

Require eventId, type and employeeEmail. Creation requires successorEmail and workingDay. leaver.updated retains omitted fields. leaver.cancelled needs only required fields. Resolve each supplied primary email uniquely across the instance. Apply plan rules through connector authority. Pin updates to the owning connector's editable plan. Label source “From HR (<connector name>)”.

Require X-Offboarding-Timestamp in Unix seconds within ±300 seconds on POST and GET /events/{eventId}. Proposed X-Offboarding-Signature is lowercase hex HMAC-SHA256 with displayed secret over timestamp, uppercase method, exact request path and raw body separated by LF, empty body for GET. Compare in constant time. Setup accepts unsigned full-effect calls, reject invalid signatures. Atomically promote on first valid signed POST before processing. Live requires signatures including polling. Rotation preserves mode. Reject paused exchanges (403), deleted or foreign lookups (404), authentication errors (401), malformed mappings (400) and missing editable plans (409, logged).

Persist received before matching. Return 200 with eventId, outcome processed and planId, or duplicate with original association. Return 202 unmatched without planId and no mutation. Concurrent repeats resolve against the same event record. Keep minimized mapped payload, signature verdict, status and callback result. Strip secrets and unrecognized data.

For every HR plan transition POST JSON with eventId, planId, status, step and safe message to latest accepted event callback or connector default. Snapshot each transition including scheduled. GET returns current equivalent plus lastAttemptAt (UTC), responseStatus and first 2048 response bytes sanitized, null if absent. Unmatched polls return outcome only. No destination still allows polling. Keep personal names of folders, paths, notes and raw exceptions out of all delivery data.

Use administrator-approved HTTPS origins including on-premises hosts, validate each redirect before forwarding, cap at five hops and preserve POST. Bound timeouts and response reads. Treat 2xx as success. Retry after 1, 5, 15 and 60 minutes then hourly until 24 hours from first attempt. Pause suspends sends and resume rechecks expiry. Deletion cancels queued sends.

## Operators and subscribers

Trusted occ commands `offboarding:plans:list`, `offboarding:connectors:list` and `offboarding:retry <plan-id>` use the same services. Output safe IDs, states and failure codes, exit zero on success and nonzero on rejection. Audit the operator. Dispatch PlanCreated, PlanUpdated, PlanCancelled, CutoffStarted and PlanCompleted after commit with planId, leaverId and successorId. Audit actor, UTC time, plan transitions, attempts and connector lifecycle including Live promotion.

For opted-in instances report monthly creations, HR creations divided by creations, median days from creation to deadline, failures divided by attempts per step and distinct successor assignments opening preview divided by eligible assignments. Use null for empty denominators.
