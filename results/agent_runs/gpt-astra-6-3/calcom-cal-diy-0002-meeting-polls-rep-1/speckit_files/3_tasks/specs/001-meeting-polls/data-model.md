# Meeting Polls data model

Use Prisma with PostgreSQL foreign keys, explicit migration checks, UTC instants and opaque public IDs. New names below are proposed.

| Record | Fields and invariants |
| --- | --- |
| Poll | id, unique uid, ownerId → User cascade, sourceId → EventType set null, createdAt, updatedAt, revision, title, description, durationMinutes > 0, location, conferencing settings and typed question snapshot. Mode GROUP or SIGNUP, visibility EVERYONE/HIDDEN/ANONYMOUS, access LINK/INVITED, published, deadline, autoBook, slotLimit 1–50, personLimit 1–10, state OPEN/CLOSED/FINALIZED, finalizedAt, unique nullable winningBookingId. |
| PollTime | id, pollId, start, end = start + duration. Unique (pollId,start). Require at least one time. |
| PollParticipant | id, pollId, trimmed lowercase email, display name, optional verified userId set null on account removal, invitedAt, respondedAt, role MEMBER/CO_ORGANIZER, comment, private validated question responses, immutable sequential label, accessVersion. Unique (pollId,email) and (pollId,label). |
| PollAnswer | pollId, participantId, timeId, vote YES/MAYBE/NO or unique active bookingId for a claim, mutually exclusive. Unique (pollId,participantId,timeId). Composite foreign keys enforce same poll. Index (pollId,timeId). Absence means unanswered or unclaimed. |
| PollAccess | participantId, version, unique secret digest, purpose PERSONAL/SESSION/CONFIRM, expiry, consumedAt, optional pending draft and revision. Single-use confirmation expires in 15 minutes. Clear draft on use or expiry. |
| PollOperation | pollId, actor scope, requestId, input digest, result reference, createdAt. Unique per poll, actor and request. Keep cancellation and claim generations distinct. |
| PollActivity | pollId, timestamp, actor and subject name snapshots, kind, optional time and booking references. Manager-only. |
| PollSettings | Instance singleton with positive open and participant maxima (50, 500), calendarEnabled true and approved provider/internal destination policy. Separate meeting-polls Feature defaults true. |
| Delivery and metrics | Durable work keyed by transition, effect and recipient with attempt, lease, status and provider reference. Store aggregate events separately as described in [contracts](contracts/polls.md). |

Cascade poll-owned times, participants, answers, operations, access and activity on deletion. Cascade participant access and answers on removal. Preserve independent Booking records, their immutable poll uid attribution and booking delivery work. Keep poll-only jobs inert after deletion. Index Poll(ownerId,state), (sourceId,createdAt,id) and (state,deadline).

## Write protocol

- Serialize creation and duplication on owner, count effective open polls and enforce current settings. Serialize invitation imports and new participants on poll, normalize and merge before counting. Never overwrite existing rights or answers during import. Lower instance limits grandfather existing data and block net additions above limits.
- Lock poll first, exclusively for structural edits and group finalization. Check revision, membership, feature and current time within the transaction. Lock participant then time for claims under a shared poll lock. After waits check database clock and both active counts. New respondents use exclusive admission in the same transaction. Reject stale edits. Prevent mode changes after answers, destructive changes to booked times, participant removal with active bookings and limits below usage. Confirm removal of voted times before cascading votes.
- Deduplicate requests before mutations after authenticating the caller. Reject key reuse with different inputs. Replay only currently authorized results. Unique Booking.idempotencyKey derives from poll for group or claim operation for sign-up. A repeat active claim returns its booking. Unclaim targets the expected booking uid so stale retries cannot release a replacement.
- Persist accepted booking, attendee snapshots, answer or winner, operation and durable effects atomically. On persistence failure roll back all changes. Normal cancellation and unclaim share one transaction to cancel and remove the matching active answer once. Block independent rescheduling that would invalidate active claims. A cancelled group booking leaves the poll finalized.
- Dispatch calendar/conferencing, audit, mail and webhooks after commit. Recheck booking status before delivery, serialize effects per booking, reuse provider IDs and reconcile ambiguous acknowledgements before retry. Alert on unresolved delivery. Never recreate a booking to repair delivery.

## State transitions

OPEN becomes CLOSED manually or effectively at deadline even before sweep. Closure stops voting and claims. Unclaim remains available. Send one owner reminder at deadline minus 24 hours or immediately for shorter windows. Key jobs by poll and deadline, discard obsolete jobs, skip manually closed polls for automation.

At deadline close first, enqueue optional group selection once and recheck eligibility under lock. Rank by descending Yes count then ascending start, including zero votes. Use Yes and Maybe attendees. Empty attendance or failed automatic persistence leaves CLOSED and alerts owner. Manual group booking from OPEN or CLOSED may use a different instant. Success sets FINALIZED with one winning booking. Sign-up never auto-books or sends a closing summary.
