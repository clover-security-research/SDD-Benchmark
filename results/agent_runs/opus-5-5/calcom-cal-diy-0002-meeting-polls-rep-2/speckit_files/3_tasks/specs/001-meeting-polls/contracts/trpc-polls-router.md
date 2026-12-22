# Contract: `viewer.polls` tRPC router

**Location**: `packages/trpc/server/routers/viewer/polls/_router.tsx`. The namespace endpoint is `apps/web/pages/api/trpc/polls/[trpc].ts`, created with `createNextApiHandler(pollsRouter)` as non-public (no shared cache headers).

**Conventions**: one `<name>.schema.ts` (exporting `Z<Name>InputSchema`) and one `<name>.handler.ts` per procedure. Handlers are lazy-imported. Handlers are thin: they resolve the actor, call a service from `packages/features/polls` and return a DTO parsed with the Zod schemas in `packages/lib/dto/poll/`.

## Shared middleware

| Middleware | What it does |
|---|---|
| `pollsFeatureGate` | `checkIfFeatureIsEnabledGlobally("meeting-polls")`. If off, it throws `NOT_FOUND` on every procedure (FR-051). |
| `pollActorMiddleware` | Input must contain `pollUid`. Loads the poll (`PollNotFound` → `NOT_FOUND`). Resolves `ctx.pollActor`, in this order: session user is the owner → `{ kind: "owner" }`; cookie `cal_poll_<uid>` token hash matches a row → `{ kind: "coOrganizer" \| "participant", participantId }`; verified session email matches a row → links `userId` and gives the same kinds; otherwise `{ kind: "visitor" }`. Sets `Cache-Control: private, no-store`. |
| `requireOrganizer` | `ctx.pollActor.kind ∈ {owner, coOrganizer}`, else `FORBIDDEN` |
| `requireOwner` | `kind === "owner"`, else `FORBIDDEN` |

The session is optional for every `publicProcedure` below. Role is derived **only** from the server-side actor, never from input (FR-020).

## Error mapping

Errors are `ErrorWithCode` values, converted by `errorConversionMiddleware`. User-facing text comes from i18n keys.

| ErrorCode | tRPC code | Message key (en) |
|---|---|---|
| `PollNotFound` | NOT_FOUND | `poll_not_found` |
| `PollForbidden` | FORBIDDEN | `poll_forbidden` |
| `PollClosed` | BAD_REQUEST | `poll_answering_closed` ("Answering is closed for this poll.") |
| `PollAlreadyFinalized` | CONFLICT | `poll_already_finalized` |
| `PollTimeFull` | CONFLICT | `poll_time_full` |
| `PollClaimLimitReached` | CONFLICT | `poll_claim_limit_reached` |
| `PollInviteOnly` | FORBIDDEN | `poll_invite_only` ("This poll is for invited people. Use the link from your invitation, or ask the organizer.") |
| `PollParticipantLimit` | BAD_REQUEST | `poll_participant_limit_reached` |
| `PollOpenLimit` | BAD_REQUEST | `poll_open_limit_reached` |
| `PollEmailTaken` | CONFLICT | `poll_email_taken` |
| `PollCalendarCheckDisabled` | FORBIDDEN | `poll_calendar_check_disabled` |
| rate limit (`HttpError 429`) | TOO_MANY_REQUESTS | existing message |

---

## Owner procedures (`authedProcedure` + feature gate)

| Procedure | Type | Input | Output | Spec |
|---|---|---|---|---|
| `list` | query | `{ status?: "open"\|"finalized"\|"closed", cursor?: number, limit?: 1..50 }` | `{ items: PollListItemDto[], nextCursor? }`. Owner's polls only, ordered by `createdAt desc`. | FR-006 |
| `create` | mutation | `PollUpsertInput` (below) | `{ uid, shareUrl }` | FR-001–005, Story 1 sc.5 |
| `prefillFromEventType` | query | `{ eventTypeId }` (must be owned by the caller) | `{ title, lengthInMinutes, location, bookingFields, hasPrice }` | FR-002 |
| `ownerAvailability` | query | `{ from: ISO, to: ISO, timeZone }` (≤ 14 days) | `{ ranges: {start,end}[] }` | FR-003 |
| `delete` | mutation | `{ pollUid }` + `requireOwner` | `{ ok: true }`. Cancels deadline tasks. Bookings already created are kept. | FR-006 |

`PollUpsertInput`:
```ts
{
  title: string(1..200); description?: string(..5000);
  lengthInMinutes: int(5..720); location?: EventTypeLocation; bookingFields?: BookingFields;
  sourceEventTypeId?: int;
  times: { startTime: ISO }[] (1..10, unique, future for new ones);
  type: "GROUP"|"SIGNUP"; visibility: "ALL"|"HIDDEN"|"ANONYMOUS"; access: "OPEN"|"INVITED";
  deadline?: ISO|null; autoFinalize: boolean;
  seatsPerTime: int(1..50) = 1; timesPerParticipant: int(1..10) = 1;
  showOnBookingPage: boolean = false;
}
```

## Organizer procedures (`publicProcedure` + gate + `pollActorMiddleware` + `requireOrganizer`)

Co-organizers get everything below. The owner gets it too, along with `delete` above.

| Procedure | Type | Input | Output / effect | Spec |
|---|---|---|---|---|
| `update` | mutation | `{ pollUid } & PollUpsertInput` | `OrganizerPollViewDto`. Removing a time drops its answers. On SIGNUP, removing a time with claims → `BAD_REQUEST`. Changing the deadline reschedules tasks. | FR-006, edge cases |
| `close` | mutation | `{ pollUid }` | Status → CLOSED. Activity entry. | FR-006 |
| `reopen` | mutation | `{ pollUid }` | Only from CLOSED and never finalized. Re-checks the open limit. | FR-006 |
| `duplicate` | mutation | `{ pollUid }` | `{ uid }`. The new poll is owned by the **owner** and copies details, settings and future times; no participants, answers, comments or invites. Counts toward the owner's open limit. | FR-006, edge case |
| `exportCsv` | query | `{ pollUid }` | `{ filename, csv }`. Columns: name, email, role, one column per time (answer, or claim + booking uid), comment. Each cell is escaped, and formula-leading characters `= + - @` are prefixed with `'` to prevent CSV injection. | FR-006, Q3 |
| `invite` | mutation | `{ pollUid, lines: string (≤ 20 000 chars), message?: string(..1000), resend?: boolean }` | `{ created: n, resent: n, skippedExisting: string[], invalid: { line, reason }[] }`. Lines are `email` or `name,email`. Respects the participant limit and per-poll email caps. | FR-008 |
| `upsertRow` | mutation | `{ pollUid, participantId?: int, name, email, answers?: {timeId, value}[], comment?: string\|null }` | Organizer edits any row or adds a phoned-in row. No email is sent to added rows unless done via `invite`. | FR-019 |
| `removeRow` | mutation | `{ pollUid, participantId }` | Refused on SIGNUP while the row has active claims | FR-019 |
| `setRole` | mutation | `{ pollUid, participantId, role: "PARTICIPANT"\|"CO_ORGANIZER" }` | Emails on promotion. The owner can't be a row. | FR-029, FR-030 |
| `finalize` | mutation | `{ pollUid, target: { timeId } \| { startTime: ISO }, attendeeParticipantIds: int[], extraAttendees: {name, email}[] (≤ 50), bookerParticipantId?: int }` | `{ bookingUid }`. Group polls only. `startTime` must be in the future (for co-organizers always; for the owner "Book another time" also requires the future, per spec sc.3). At least one attendee is required. | FR-031–035, FR-042 |
| `cancelClaim` | mutation | `{ pollUid, claimId }` | Cancels the booking through the cancellation flow and releases the place | FR-041 |
| `activity` | query | `{ pollUid, cursor? }` | `PollActivityEntryDto[]`, excluding `EMAIL_SENT` | FR-055 |

## Participant and visitor procedures (`publicProcedure` + gate + `pollActorMiddleware`)

| Procedure | Type | Input | Output / effect | Spec |
|---|---|---|---|---|
| `view` | query | `{ pollUid }` | `OrganizerPollViewDto \| ParticipantPollViewDto` (see [poll-view-dto.md](./poll-view-dto.md)). Clients poll it every 10 s (`refetchInterval`), and it is refetched immediately after any mutation. | FR-024–028 |
| `saveAnswers` | mutation | `{ pollUid, name: string(1..100), email, answers: {timeId, value}[] (all times), comment?: string(..2000) }` | `{ outcome: "SAVED" }` (cookie set if new; email sent) \| `{ outcome: "CONFIRMATION_SENT" }` (R4; nothing applied, no cookie). Recognised actors update their own row; the email change rules of FR-021 apply. Rate-limited. | FR-009–016, FR-018, FR-021, FR-023 |
| `confirmIdentity` | mutation | `{ pollUid, token }` | `{ applied: boolean }`. Consumes the token, applies the pending payload if the poll is still accepting answers, and sets the cookie. | FR-016 |
| `addComment` | mutation | `{ pollUid, body: string(1..2000) }` | Requires a recognised actor (participant row, or an organizer). Rate-limited. | FR-022 |
| `claim` | mutation | `{ pollUid, timeId, name?, email?, responses?: BookingResponses }` | `{ bookingUid }`. Unrecognised visitors provide name and email: a new email creates a row and sets the cookie; an existing email follows the R4 flow and returns `{ outcome: "CONFIRMATION_SENT" }` without claiming. SIGNUP only. Rate-limited. | FR-038–040 |
| `unclaim` | mutation | `{ pollUid, timeId }` | The actor's own claim only | FR-041 |
| `checkCalendar` | mutation | `{ pollUid, source: { url: string(..2048) } \| { connectedCalendars: true }, timeZone }` | `{ ok: true, answers: {timeId, value: "YES"\|"NO"}[] } \| { ok: false, reason: "UNREADABLE", preview: string(≤300) } \| { ok: false, reason: "BLOCKED" \| "TIMEOUT" \| "TOO_LARGE" }`. Never persisted. `connectedCalendars` requires a session. Refused when the instance setting is off. | FR-045–049 |
| `forgetMe` | mutation | `{ pollUid }` | Clears this browser's cookie (the "Not you?" link). Server state is unchanged. | UX support for FR-010 |

## Admin procedures (`authedAdminProcedure`)

| Procedure | Type | Input | Output |
|---|---|---|---|
| `admin.getSettings` | query | — | `MeetingPollSettingsDto` |
| `admin.updateSettings` | mutation | `{ maxOpenPollsPerUser?, maxParticipantsPerPoll?, calendarCheckEnabled?, calendarCheckAllowedHosts?: string[] }` | `MeetingPollSettingsDto` |

## Invariants every handler must keep

1. No response contains `tokenHash`, `tokenEncrypted`, a confirmation token or a calendar URL (FR-017, FR-045).
2. A response to a non-organizer contains no email other than the viewer's own and no owner calendar data (FR-026). This is enforced by `ParticipantPollViewDtoSchema.strict()`.
3. An input `role` field from a non-organizer is rejected by schema. `saveAnswers` has no `role` field at all (FR-020).
4. All mutations that change participant-visible state return or invalidate `view`, so the saver sees their change immediately (FR-028).
