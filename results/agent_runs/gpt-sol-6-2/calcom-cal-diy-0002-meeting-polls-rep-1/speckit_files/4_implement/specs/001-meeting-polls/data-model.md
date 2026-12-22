# Meeting Polls Data Model

| Entity | Fields and relationships |
|---|---|
| Poll | Opaque ID, owner ID, nullable source event type FK with set-null deletion, copied title/description/duration/location/questions and booking configuration references, kind, visibility, access mode, opensAt, optional deadline, auto-finalize flag, publication flag, capacity and participant limits, state, revision and optional unique finalized booking ID |
| ProposedTime | ID, poll FK, UTC start/end, unique interval within poll. Calendar availability and conflicts are calculated on organizer reads. |
| Participant | ID, poll FK, trimmed and lowercased email, display name, optional verified account binding, invitation state, role, comment, immutable anonymous number and access version. Unique normalized email and anonymous number per poll. |
| PersonalAccess | Poll and participant FK, hashed opaque token, purpose, expiry, optional consumed/revoked time and access version. Browser grants are separate revocable credentials with a maximum lifetime of 180 days. |
| Response | Unique participant/time pair, answer enum YES, IF_NEED_BE or NO. Absence represents unanswered. |
| Claim | Poll, participant and time references, unique booking ID, active/canceled state and timestamps. Enforce one active claim per participant/time with a partial unique index. Keep canceled attempts for history. |
| PollActivity | Poll, actor kind and display-name snapshot, action, affected entities and timestamp. Restrict access to organizers. |
| Booking source | Optional poll identifier on booking and lifecycle events, with retention when a poll is removed. Reuse booking, attendee and booking history records. |
| Deadline and delivery work | Existing durable task records keyed by poll, deadline revision and action, and by booking ID and delivery action. Payloads carry identifiers. |

Validate same-poll references for votes, claims and personal grants. Use UTC instants, a valid positive duration, distinct intervals, 3–10 proposed times and deadline strictly after opening. Group-only settings and sheet limits are validated on writes. Participant and owner quotas count invited rows and scheduled open polls respectively.

## State transitions

- Open polls are scheduled before opening, accepting on `opensAt <= now < deadline`, and non-accepting at the deadline even when workers lag. A deadline-free poll accepts after opening until closed or finalized. Organizers can manually finalize eligible group polls after voting ends. Auto-finalization applies only to deadline jobs for group polls.
- Manual close prevents new responses and claims. Closing preserves claims and bookings. Finalization stores one booking and terminal finalized status together. An empty auto-finalization closes the poll and queues an owner notice.
- Owner deletion removes discovery and access and preserves booking and cancellation linkage. Retain a minimal tombstone and active claim linkage until ordinary cancellation can reconcile them. Duplication copies configuration and times into a new open poll with opening reset to now, deadline cleared and publication off.
- Claim cancellation releases capacity only after the booking cancellation commits. Failure retains the active claim. A successful retry while the claim is active returns the existing booking. Historical canceled claims do not count.
- Under a shared transaction serialization policy, recheck access, time window and limits before mutations. Refuse removing times or rows with active claims and refuse lowering limits below current occupancy. Preserve stable anonymous labels on unrelated edits. Reassigning email invalidates prior tokens and browser grants and requires verification of the replacement address.
