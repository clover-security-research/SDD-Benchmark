# Contract: Organizer tRPC API

Router: `viewer.polls`, in `packages/trpc/server/routers/viewer/polls/`.

Every procedure uses `authedProcedure`, checks the `meeting-polls` feature flag, and resolves the caller's role (owner or co-organizer) in the service. Errors are thrown as `ErrorWithCode` in services and converted by the error middleware. The router itself only throws `TRPCError` for input and auth problems. Inputs are Zod schemas, and outputs are the DTOs below.

Co-organizers authenticate through the personal-link cookie, not a session (US5). Their management actions therefore also exist as token-authenticated HTTP endpoints (see participant-http.md, "Management"). Both transports call the same service methods with a resolved `Actor`.

| Procedure | Who | Input (summary) | Output | Notes |
|---|---|---|---|---|
| `list` | owner | `{ status?, cursor?, limit }` | `PollListItemDto[]` | Own polls only |
| `get` | owner | `{ pollId }` | `OrganizerPollDto` | Includes emails, conflict details, activity |
| `create` | owner | `PollCreateInput` | `{ pollId, shareUrl }` | FR-001–FR-006; enforces open-poll limit |
| `createFromEventType` | owner | `{ eventTypeId, ...overrides }` | `{ pollId, shareUrl, paymentNotice: boolean }` | Copies duration, location, questions; FR-004, FR-005 |
| `update` | owner | `{ pollId, patch }` | `OrganizerPollDto` | Details and times; refuses removing a time that has a claim |
| `setStatus` | owner | `{ pollId, status: "OPEN"\|"CLOSED" }` | `OrganizerPollDto` | Not valid on FINALIZED |
| `delete` | owner only | `{ pollId }` | `{ ok }` | Booking and claim bookings stay |
| `duplicate` | owner | `{ pollId }` | `{ pollId }` | Copies settings, times, invite rows (no emails sent). Not answers, comments or roles |
| `invite` | owner | `{ pollId, entries: {name?, email}[], message? }` | `{ invited, invalid[], duplicate[] }` | Paste or CSV parsed client-side into entries; server validates again; FR-015 |
| `setRole` | owner | `{ pollId, participantId, role }` | `OrganizerPollDto` | Emails the new co-organizer |
| `updateParticipant` | owner | `{ pollId, participantId, patch }` | row | Any row; refuses an email already on the poll |
| `removeParticipant` | owner | `{ pollId, participantId }` | `{ cancelledBookings }` | Cancels claim bookings through the normal flow |
| `finalize` | owner | `{ pollId, timeId \| { start, end }, attendeeIds[], extraAttendees[] }` | `{ bookingId }` | Idempotent; FR-028, FR-029 |
| `export` | owner | `{ pollId }` | `{ csv }` | Name, email, role, answers, comment; formula-safe |
| `viewAsParticipant` | owner | `{ pollId, participantId? }` | `ParticipantPollDto` | Same projection code path as participants |
| `calendarConflicts` | owner | `{ pollId }` | `{ timeId, conflicts: ConflictDetail[] }[]` | Details for the owner; indicator only for co-organizers |

Admin procedures live in `viewer.admin.polls` (admin procedure):
`getSettings`, `updateSettings { maxOpenPollsPerUser, maxParticipantsPerPoll, calendarCheckEnabled, internalCalendarHostAllowlist[] }`, and the feature flag toggle through the existing flags admin.

## Shared types (Zod, in `packages/lib/dto`)

- `PollCreateInput`: `title (1–200)`, `description? (≤4000)`, `durationMinutes (5–1440)`, `location?`, `type`, `visibility`, `access`, `deadline?`, `opensAt?`, `autoFinalize? (GROUP only)`, `peoplePerTime? (1–50)`, `timesPerParticipant? (1–10)`, `times[] (GROUP 2–10, SIGNUP 1–100; each start < end)`, `showOnBookingPage?`.
- `OrganizerPollDto`: poll fields, `times[]` with tallies, `participants[]` with `email`, `role`, `invited`, `answers`, `comment`, `activity[]`, `limits`.
- `ParticipantPollDto`: see participant-http.md.

## Error codes

Mapped from `ErrorWithCode`: `NotFound`, `Forbidden`, `BadRequest`, `Conflict` (already finalizing or finalized, duplicate email), `TooManyRequests`. Messages mandated by the spec are used verbatim (for example "This poll is full").
