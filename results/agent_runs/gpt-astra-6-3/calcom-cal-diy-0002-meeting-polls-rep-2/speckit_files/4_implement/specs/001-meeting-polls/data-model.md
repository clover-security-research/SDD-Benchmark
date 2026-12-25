# Phase 1 data model

Use PostgreSQL via Prisma. New internal primary keys are generated IDs. Public identifiers are opaque random UIDs. Store UTC instants with millisecond precision and render offsets at the edge.

| Record | Fields and relationships | Constraints and access paths |
|---|---|---|
| Poll | uid, ownerId → User, sourceId → EventType nullable on delete, createdFromEvent, title, description, durationMinutes, location and versioned question snapshots, pricedSource, mode, visibility, access, deadline, autoBook, publishedAt, capacity, personalLimit, state, revision, createdAt, updatedAt, closedAt, finalizedAt, groupBookingId | Unique uid and groupBookingId. Index owner/state, state/deadline and source/publishedAt. Owner immutable. |
| PollTime | pollId, uid, start, end | Unique poll/interval and poll/uid. Positive duration matching poll. |
| Participant | pollId, uid, email, normalizedEmail, name, userId nullable, invitedAt, respondedAt, role, comment, privateResponses, ordinal, authVersion | Unique poll/normalizedEmail, poll/ordinal and poll/uid. Trim and lowercase email. Never recycle ordinals. |
| PollAccess | participantId, pollId, kind, digest, version, expiresAt, consumedAt, revokedAt | Unique digest. Single-use proof expires in 24 hours, browser session in 180 days. |
| Vote | pollId, participantId, timeId, choice | Unique participant/time. YES, MAYBE or NO. Absence means unanswered. |
| Claim | pollId, participantId, timeId, generation, state, bookingId | Unique active pair via partial SQL index, unique booking. Retain cancelled generations for retries. |
| PollOperation | pollId, key, kind, requestDigest, target, snapshot, status, leaseUntil, bookingUid, providerRef, safeFailure | Unique poll/key. One live group finalization per poll. Index status/lease. |
| PollActivity | pollId, at, actor type/id, affected participant, action, changed fields | Index poll/at. Manager only. Record creations, vote edits, comments, delegation and finalization in mutation transaction. |
| Delivery | operation or poll revision, recipient reference, kind, dueAt, status, attempts | Unique logical delivery key per recipient. Index status/dueAt. Generate personal proof at send time. |
| PollSettings | singleton, maxOpen, maxParticipants, comparisonEnabled | Positive integers default 50 and 500, comparison true. Separate meeting-polls Feature defaults on. |

Use composite foreign keys including pollId for participant/time references. Derive totals from votes and remaining places from capacity minus reserved, confirmed and cancelling claims. Store immutable pollUid origin on Booking independently of poll existence. Keep private answers keyed by participant in protected booking data, excluded from shared invitations and webhook payloads.

## Invariants and transitions

- Lock owner before counting effectively open polls on create or duplicate. Lock poll before counting all rows including invitations. Existing edits remain possible above lowered admin limits. Validate required copied fields before participation. Address reassignment clears account binding, increments authVersion and requires new proof. Reject collisions.
- Open on save with at least one distinct future time, supporting 3–10 and more. Group defaults to Everyone, unrestricted, unpublished, no deadline or automation. Only deadline groups may auto-book. Sheets default to 1 place and 1 claim per person, ranges 1–50 and 1–10. Freeze mode after participation. Reject removing occupied rows/times or lowering either limit below usage. Treat interval replacement as removal plus addition.
- Under lock check current database clock against deadline on every submission. OPEN → CLOSED on manual close or expiry. Only deadline closure triggers automatic selection. In the same transaction snapshot most Yes then earliest start, or record manual review if no Yes. Manual selection from OPEN or CLOSED and automatic selection contend for one operation. Freeze edits while pending. Success → FINALIZED with accepted booking. Definite failure restores prior state subject to expiry and exposes retry. Never auto-retry a failed selection as a new booking.
- Reserve sheet pair and both allowances atomically. RESERVED → CONFIRMED on booking success or FAILED on definite failure. CONFIRMED → CANCELLING → CANCELLED only after normal cancellation, reverting on definite failure. Allow release after closure. A new claim uses the next generation. Reconcile independent booking cancellations through the same transition.
- Authorize before replay. Match key and request digest or reject conflict. Commit reservation, call booking services outside locks, then commit outcome, history and delivery together. Resume expired leases by checking booking and provider identifiers first. Keep ambiguous results pending for reconciliation, compensating partial writes before releasing holds. Block destructive edits during unsettled operations.
- Duplicate into unsaved review under original owner with copied settings, questions and times. Clear deadline, automation, publication and all participation/history/booking links. Require review of past times. Owner deletion cascades poll children and revokes access, preserving bookings and independent booking delivery. Source deletion clears discovery only.
