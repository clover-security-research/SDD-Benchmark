# Contract: `viewer.polls` tRPC router

**Feature**: `001-meeting-polls` | **Data model**: [../data-model.md](../data-model.md)

- Router: `packages/trpc/server/routers/viewer/polls/_router.tsx`, registered as `polls` in `viewer/_router.tsx`.
- HTTP: `apps/web/pages/api/trpc/polls/[trpc].ts` → `createNextApiHandler(pollsRouter)` (**not** public-cached). Every response: `Cache-Control: private, no-store`. Key `polls` added to `ENDPOINTS` in `packages/trpc/react/shared.ts`.
- Handlers: `<name>.handler.ts` + `<name>.schema.ts` (Zod input `Z<Name>InputSchema`), lazily imported. Handlers are thin: resolve actor → call service from `packages/features/polls/di/*.container.ts` → return DTO.
- All procedures pass through `pollFeatureGuard` (flag `meeting-polls` off → `NOT_FOUND`).
- Errors: services throw `ErrorWithCode`; `errorConversionMiddleware` maps them. Poll-specific codes (added to `packages/lib/errorCodes.ts`) are returned in `error.data.code`/message for the client to translate.

## Procedure kinds and actor resolution

| Kind | Base | Actor |
|------|------|-------|
| `ownerProcedure` | `authedProcedure` | Signed-in user; ownership checked in service |
| `pollProcedure` | `publicProcedure` + `resolvePollActor` | Resolved per request from, in order: `token` input (embed fallback) → cookie `cal_poll_<uid>` → session user with verified email matching a row → session user who owns the poll. Result: `{ kind: "OWNER" \| "CO_ORGANIZER" \| "PARTICIPANT" \| "ANONYMOUS", participantId?, userId? }`. Role is read from DB on every request (FR-031). |
| `adminProcedure` | `authedAdminProcedure` | Instance admin |

Authorization matrix (service-enforced; the UI hides what's refused):

| Action | Owner | Co-organizer | Participant (own row) | Anonymous |
|--------|:-----:|:------------:|:---------------------:|:---------:|
| View poll | full | full (no conflict titles) | filtered | filtered |
| Save own answers / comment | — | ✓ | ✓ | creates row |
| Edit any row, add/remove rows | ✓ | ✓ | ✗ | ✗ |
| Change role | ✓ | ✓ | ✗ (incl. own) | ✗ |
| Edit poll / times / settings, invite, close, reopen, duplicate, export, finalize | ✓ | ✓ | ✗ | ✗ |
| Delete poll | ✓ | ✗ | ✗ | ✗ |
| Claim / unclaim (SIGNUP) | on behalf | on behalf | own | ✗ (must create row first) |
| Calendar check | ✓ | ✓ | ✓ | ✓ (rate-limited) |

**Duplicate by a co-organizer** (FR-006 allows it): co-organizers usually have no account, so the copy is always owned by the original poll owner and counts against the owner's open-poll limit. The copy is returned to the co-organizer, who is added to it as co-organizer (same name/email) so they can keep managing it.

## Owner procedures (`ownerProcedure`)

| Procedure | Type | Input | Output |
|-----------|------|-------|--------|
| `list` | query | `{ status?: PollStatus[]; cursor?: string; limit?: 1-100 }` | `{ items: PollSummaryDto[]; nextCursor?: string }` (owned polls only, US10-1) |
| `create` | mutation | `PollUpsertInput` (below) | `{ uid, url }` |
| `prefillFromEventType` | query | `{ eventTypeId: number }` | `{ title, description, lengthInMinutes, locations, bookingFields, hasPrice }` — `NOT_FOUND` if not owned (FR-002) |
| `editorAvailability` | query | `{ dateFrom: ISO, dateTo: ISO (≤ 14 days), timeZone }` | owner working-hours ranges for the week view (FR-003) |
| `delete` | mutation | `{ pollUid }` | `{ ok: true }` — bookings untouched (US10-4) |

`PollUpsertInput`:
```ts
{
  title: string;            // 1..200
  description?: string;     // ..5000
  lengthInMinutes: number;  // 5..720
  locations: EventTypeLocation[];
  sourceEventTypeId?: number;
  type: "GROUP" | "SIGNUP";
  visibility: "ALL" | "HIDDEN" | "ANONYMOUS";
  access: "LINK" | "INVITED";
  peoplePerTime?: number;        // 1..50, SIGNUP
  timesPerParticipant?: number;  // 1..10, SIGNUP
  deadline?: ISODateTime | null;
  autoFinalize?: boolean;        // GROUP && deadline
  showOnBookingPage?: boolean;   // default false
  times: { startTime: ISODateTime }[]; // 1..30, unique
}
```
Errors: `PollOpenLimitReached` (message names the limit), `PollInvalidTimes`, `PollEventTypeNotOwned`.

## Poll procedures (`pollProcedure`, input always includes `pollUid` and optional `token`)

| Procedure | Type | Input | Output / behaviour |
|-----------|------|-------|--------------------|
| `get` | query | `{ pollUid, token? }` | Viewer-specific DTO (`PollOrganizerViewDto` \| `PollParticipantViewDto` \| `PollAnonymousViewDto`) — see visibility rules in data-model. Lazily repairs stale FINALIZING/PENDING. Clears cookie if it references a removed row. |
| `identify` | mutation | `{ pollUid, token }` | Validates token → sets HttpOnly cookie (FR-013) → `{ identified: boolean }`. Invalid token → `{ identified: false }` (no detail). |
| `forget` | mutation | `{ pollUid }` | Clears cookie ("Not you?") |
| `saveAnswers` | mutation | `{ pollUid, token?, name, email?, answers: {timeId, value}[], comment? }` | Identified → updates own row (name/answers/comment; email change allowed only if unused, else `PollEmailTaken`). Unidentified + new email → creates row, sets cookie, emails personal link → `{ outcome: "CREATED" }`. Unidentified + existing email → stores pending, emails link (rate-limited) → `{ outcome: "LINK_SENT" }` (FR-015). INVITED + email not invited → `PollInviteOnly`. Limits: `PollParticipantLimitReached`. Closed/finalized/past deadline → `PollClosedForAnswers`. Role is **not** an input. |
| `dismissPending` | mutation | `{ pollUid, token? }` | Clears own `pendingAnswers` |
| `addComment` | mutation | `{ pollUid, token?, body }` | Identified participants or organizers; open polls only |
| `claim` | mutation | `{ pollUid, token?, timeId, participantPublicId? }` | SIGNUP. `participantPublicId` only for organizers acting on behalf. → `{ booking: { uid, startTime, endTime } }`. Errors: `PollTimeFull` ("This time just filled up", includes refreshed `totals`), `PollClaimLimitReached`, `PollTimeStarted`, `PollClosedForAnswers`. |
| `unclaim` | mutation | `{ pollUid, token?, timeId, participantPublicId? }` | Cancels booking via normal path; already-cancelled → success |
| `calendarCheck` | mutation | `{ pollUid, token?, calendarUrl: string (≤ 2048) }` | `CalendarCheckResultDto`. Disabled by admin → `NOT_FOUND`. Never persists or logs `calendarUrl` (see [calendar-check.md](./calendar-check.md)). |
| `connectedCalendarCheck` | mutation | `{ pollUid }` | Requires session; prefill from the caller's own connected calendars |

### Organizer-only (`pollProcedure` + `requireOrganizer`, owner or co-organizer)

| Procedure | Type | Input | Output / behaviour |
|-----------|------|-------|--------------------|
| `update` | mutation | `{ pollUid } & Partial<PollUpsertInput>` | OPEN polls only. Removing a time deletes its answers; SIGNUP time with claims → `PollTimeHasClaims`. Deadline change reschedules tasks. |
| `close` / `reopen` | mutation | `{ pollUid }` | Reopen: CLOSED only (not FINALIZED); open-poll limit applies |
| `duplicate` | mutation | `{ pollUid, copyInviteList: boolean }` | New OPEN poll, same settings/times, no answers/roles; invite list copied as rows with `invitedAt = null` and no emails sent (US10-2) → `{ uid }` |
| `invite` | mutation | `{ pollUid, lines: string (≤ 500 lines), message?: string (≤ 1000) }` | → `{ created: number; existing: {email, publicId}[]; invalid: {line, reason}[] }` (FR-008/009) |
| `resendInvite` | mutation | `{ pollUid, participantPublicId }` | Re-sends invitation with the same personal link |
| `upsertRow` | mutation | `{ pollUid, participantPublicId?, name, email, answers, comment? }` | Add (phoned-in) or edit any row; works when CLOSED, not FINALIZED |
| `removeRow` | mutation | `{ pollUid, participantPublicId }` | SIGNUP rows with confirmed claims: claims are unclaimed first (bookings cancelled) |
| `setRole` | mutation | `{ pollUid, participantPublicId, role: "PARTICIPANT" \| "CO_ORGANIZER" }` | Emails new co-organizer (FR-029) |
| `finalize` | mutation | `{ pollUid, time: { timeId } \| { startTime: ISODateTime }, attendees: { participantPublicId?: string; name: string; email: string }[] (1..100) }` | GROUP only → `PollFinalizeResultDto`. Concurrent loser → `PollAlreadyFinalized`. Booking failure → poll stays OPEN, error surfaced (FR-032–FR-035). |
| `finalizeCandidates` | query | `{ pollUid, timeId }` | Participants who answered YES/IF_NEED_BE for the time (pre-selected list) |
| `exportCsv` | query | `{ pollUid }` | `{ filename, rows: Record<string,string>[] }` — columns: name, email, role, one per time (localized label), comment; formula-injection sanitized |
| `activity` | query | `{ pollUid, cursor? }` | `PollActivity[]` (no emails/tokens in `data`) |

### Admin (`adminProcedure`)

| Procedure | Type | Input | Output |
|-----------|------|-------|--------|
| `admin.getSettings` | query | — | `PollInstanceSettings` |
| `admin.updateSettings` | mutation | `{ maxOpenPollsPerUser: 1..1000, maxParticipantsPerPoll: 1..5000, calendarCheckEnabled: boolean, calendarCheckAllowedHosts: hostname[] (≤ 50) }` | updated settings; hosts validated (no scheme, port, path, wildcard; lower-cased) |

## Error codes (added to `packages/lib/errorCodes.ts`)

`PollNotFound`, `PollClosedForAnswers`, `PollAlreadyFinalized`, `PollInviteOnly`, `PollEmailTaken`, `PollParticipantLimitReached`, `PollOpenLimitReached`, `PollTimeFull`, `PollClaimLimitReached`, `PollTimeStarted`, `PollTimeHasClaims`, `PollInvalidTimes`, `PollEventTypeNotOwned`, `PollForbidden`, `PollCalendarCheckDisabled`.

Each maps to an HTTP-ish class through `ErrorWithCode` (`NotFound`, `Forbidden`, `BadRequest`, `Conflict`) and to an i18n key `poll_error_<snake_code>` in `packages/i18n/locales/en/common.json`.

## Rate limits

See research R13. Identifiers are hashed (`PiiHasher`), never raw IPs or emails.
