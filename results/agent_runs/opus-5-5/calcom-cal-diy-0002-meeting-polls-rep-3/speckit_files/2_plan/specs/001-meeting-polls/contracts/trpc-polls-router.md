# Contract: tRPC `viewer.polls` router

**Location**: `packages/trpc/server/routers/viewer/polls/_router.tsx` (one `<name>.handler.ts` and `<name>.schema.ts` pair per procedure, as in other routers), mounted as `polls` in `viewer/_router.tsx`. HTTP endpoint: `apps/web/pages/api/trpc/polls/[trpc].ts`, and `"polls"` is added to `ENDPOINTS` in `packages/trpc/react/shared.ts`.

Handlers are thin. They parse input, call a service from a DI container (`packages/features/polls/di/*.container.ts`) and return DTOs from `packages/lib/dto/PollDto.ts`. Services throw `ErrorWithCode`, and `errorConversionMiddleware` maps it to `TRPCError`.

## Procedure bases

| Base | Built from | Guarantees |
|------|------------|------------|
| `pollsProcedure` | `publicProcedure` + `pollsFeatureEnabledMiddleware` | `NOT_FOUND` when the `meeting-polls` flag is off (FR-001) |
| `pollsAuthedProcedure` | `authedProcedure` + feature middleware | Signed-in user |
| `pollViewerProcedure` | `pollsProcedure` + `pollViewerMiddleware` | Input must contain `pollUid`. Adds `ctx.poll` (internal) and `ctx.viewer = { role: "OWNER" \| "CO_ORGANIZER" \| "PARTICIPANT" \| "VISITOR", participantId?, userId? }` resolved per research R6. An unknown `pollUid` gives `NOT_FOUND` |
| `pollOrganizerProcedure` | `pollViewerProcedure` + organizer check | `FORBIDDEN` unless the role is `OWNER` or `CO_ORGANIZER` (FR-032) |
| `pollOwnerProcedure` | `pollViewerProcedure` + owner check | `FORBIDDEN` unless the role is `OWNER` |

Token transport: the `cal-poll-<pollUid>` HttpOnly cookie, or the `x-cal-poll-token` header (embed fallback). The token is **never** accepted as a regular input field, except in `redeemToken`.

Common error codes (`ErrorCode` additions in `packages/lib/errorCodes.ts`): `PollNotFound`, `PollClosedForAnswers` ("This poll is closed for answers."), `PollAlreadyFinalized`, `PollInvitedOnly` ("This poll is for invited people. Use the link from your invitation, or ask the organizer."), `PollTimeFull` ("This time is full"), `PollClaimLimitReached`, `PollOpenLimitReached`, `PollParticipantLimitReached`, `PollTimeHasClaims`, `PollRateLimited`, `PollCalendarCheckDisabled`, `PollInvalidTimes`.

## Owner procedures (account required)

| Procedure | Type | Input (zod) | Output | Notes |
|-----------|------|-------------|--------|-------|
| `list` | query | `{ status?: "OPEN"\|"FINALIZED"\|"CLOSED", cursor?: number, limit?: 1..50 }` | `{ items: PollListItemDto[], nextCursor }` | Polls owned by the session user; Bookings → Polls |
| `create` | mutation | `PollUpsertInput` (below) + `{ sourceEventTypeId?: number }` | `{ uid, url }` | FR-003, FR-005, FR-006. The source event type must belong to the user. Enforces `maxOpenPollsPerUser` |
| `eventTypePrefill` | query | `{ eventTypeId: number }` | `{ length, locations, bookingFields, hasPrice: boolean, hidden: boolean }` | For **Create poll from this event type** (US9-1/2) |
| `delete` | mutation (`pollOwnerProcedure`) | `{ pollUid }` | `{ ok: true }` | FR-008, US8-8. Cancels the deadline tasks |

`PollUpsertInput`:
```ts
{
  title: string(1..255), description?: string(..5000), length: int(5..720),
  locations?: EventTypeLocations, type: "GROUP"|"SIGNUP",
  visibility: "EVERYONE"|"HIDDEN"|"ANONYMOUS", access: "OPEN"|"INVITED",
  deadline?: Date | null, autoFinalize?: boolean,          // autoFinalize only for GROUP with deadline
  peoplePerTime?: int(1..50), timesPerParticipant?: int(1..10),
  showOnBookingPage?: boolean,
  times: { id?: number; start: Date }[]  (1..10, unique starts, no past starts for new entries)
}
```

## Viewer procedures (anyone with the link)

| Procedure | Type | Input | Output | Rules |
|-----------|------|-------|--------|-------|
| `get` | query | `{ pollUid }` | `PollParticipantViewDto` for non-organizers, `PollOrganizerViewDto` for organizers (discriminated by `viewerRole`) | Projection per [poll-view-dto.md](./poll-view-dto.md). No conflicts or activity for non-organizers |
| `redeemToken` | mutation | `{ pollUid, token: string(20..100), embed?: boolean }` | `{ ok: true }` or `NOT_FOUND` | Sets the remembered-browser cookie (R6). The response never echoes the token. Constant-time hash lookup |
| `saveRow` | mutation | `RowSaveInput` | `{ status: "SAVED", participantId }` or `{ status: "LINK_SENT" }` | The single row-save rule set (FR-014–FR-018). See the algorithm below |
| `requestLink` | mutation | `{ pollUid, email }` | `{ status: "LINK_SENT_IF_EXISTS" }` (always the same) | Rate limit of 3/h per email per poll. Generic response (edge case) |
| `addComment` | mutation | `{ pollUid, text: string(1..2000) }` | `{ id }` | Recognised viewer required. Open poll only |
| `claim` | mutation | `{ pollUid, timeId, responses?: Record<string, unknown> }` | `{ bookingUid, start, end }` | SIGNUP only, recognised viewer required. Research R5. Refusals: `PollTimeFull`, `PollClaimLimitReached`, `PollClosedForAnswers`, `PollInvitedOnly` |
| `unclaim` | mutation | `{ pollUid, claimId }` | `{ ok: true }` | Own claim, or any claim for organizers (FR-040) |
| `checkCalendar` | mutation | `{ pollUid, url: string(1..2048) }` | `CalendarCheckResult` | See [calendar-check.md](./calendar-check.md). Never stores the URL |
| `checkConnectedCalendars` | mutation (`pollsAuthedProcedure` + `pollUid`) | `{ pollUid }` | `{ results: { timeId, busy: boolean }[] }` | Uses the viewer's own calendars (FR-030) |

`RowSaveInput`:
```ts
{
  pollUid: string,
  participantId?: number,                   // omitted = "my row" / new row
  name: string(1..100), email: string(..254) (email),
  answers?: { timeId: number; value: "YES"|"IF_NEED_BE"|"NO" }[],  // GROUP
  responses?: Record<string, unknown>,       // copied booking questions, validated with the poll's bookingFields
  comment?: string(..2000) | null,
  role?: "PARTICIPANT"|"CO_ORGANIZER"        // organizers only
}
```

`saveRow` algorithm (`PollParticipationService.saveRow`, one rule set for participant edits and the organizer grid, FR-018):
1. Rate limit `save:<pollId>:<ipHmac>`. Normalise the email (`trim().toLowerCase()`).
2. If the poll is not answerable (status not OPEN, or the deadline has passed), refuse with `PollClosedForAnswers` for everyone, organizers included. Rows are frozen after close, deadline and finalize. Organizers can still remove rows and comments, and change roles.
3. **Organizer path** (`viewer.role ∈ {OWNER, CO_ORGANIZER}` and `participantId` given, or creating a row for someone else): may set name, email, answers, comment and role on any row. A role change to `CO_ORGANIZER` sends the co-organizer email (FR-031) and logs activity.
4. **Recognised participant path** (`viewer.participantId` set): `participantId` must be omitted or equal their own id, otherwise `FORBIDDEN`. Any `role` field gives `FORBIDDEN` (US4-5). Email changes are ignored (identity is the token). Name, answers, comment and responses are updated.
5. **Visitor path** (no identity):
   - `access = INVITED` and no invited row with this email → `PollInvitedOnly` (the same message whether or not other rows exist).
   - A row with this email exists (invited or not) → **no write**. Rate-limited personal-link email to that address, return `LINK_SENT` (US2-2/US2-4). The client keeps the unsaved answers in `sessionStorage` so it can pre-fill them after the link is opened (US2-3).
   - Otherwise insert the row with a new token (unique constraint; a race on `(pollId,email)` falls back to the `LINK_SENT` branch), set the cookie, email the personal link (FR-014), and return `SAVED`.
   - A signed-in user with a verified email that matches a row is already resolved as that participant by the middleware (path 4).
6. Increment `Poll.version`, write `PollActivity`, and log (FR-047; no tokens, no emails at info level).

## Organizer procedures (owner or co-organizer)

| Procedure | Type | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `update` | mutation | `{ pollUid } & PollUpsertInput` | `{ ok: true }` | FR-008. Time-removal rules from data-model. Re-schedules deadline tasks |
| `invite` | mutation | `{ pollUid, list: string(..50000), message?: string(..1000) }` | `{ created: number, invalid: string[], duplicates: string[] }` | FR-009, research R20 |
| `setRole` | mutation | `{ pollUid, participantId, role }` | `{ ok: true }` | FR-031/032. Removal takes effect immediately because the role is read per request |
| `resetLink` | mutation | `{ pollUid, participantId }` | `{ ok: true }` | Rotates the token and emails the new link (edge case) |
| `removeRow` | mutation | `{ pollUid, participantId }` | `{ ok: true }` | Active claims must be unclaimed first (`PollTimeHasClaims`) |
| `deleteComment` | mutation | `{ pollUid, commentId }` | `{ ok: true }` | FR-049 |
| `finalize` | mutation | `{ pollUid, target: { timeId: number } \| { start: Date }, attendeeParticipantIds: number[], extraAttendees: { name: string(1..100); email: string }[] (..50) }` | `{ bookingUid }` | FR-033–FR-036. At least one attendee. `PollAlreadyFinalized` on a lost race |
| `close` | mutation | `{ pollUid }` | `{ ok: true }` | US8-5 |
| `duplicate` | mutation | `{ pollUid }` | `{ uid }` | Owned by the poll owner; settings and future times only (US8-6). Counts against the owner's open-poll limit |
| `export` | query | `{ pollUid }` | `{ filename: string, csv: string }` | Research R19 |

## Admin procedures

Added to `packages/trpc/server/routers/viewer/admin/_router.ts` (`authedAdminProcedure`):

| Procedure | Input | Output |
|-----------|-------|--------|
| `pollSettings.get` | none | `PollInstanceSettingsDto` |
| `pollSettings.update` | `{ maxOpenPollsPerUser: int(1..10000), maxParticipantsPerPoll: int(1..5000), calendarCheckEnabled: boolean, calendarCheckAllowlist: string[] (..100, each a hostname, *.suffix or CIDR) }` | `PollInstanceSettingsDto` |

## Server-side (non-tRPC) contracts

- `PollRepository.findLatestOpenLinkedByEventTypeIds(ids: number[]): Promise<Map<number, string>>` is used by `@server/lib/[user]/getServerSideProps` (FR-041).
- Tasker task types `pollDeadline` and `pollDeadlineReminder` (payload `{ pollUid: string }`, zod-validated) are registered in `packages/features/tasker/tasker.ts` and `tasks/index.ts`.
