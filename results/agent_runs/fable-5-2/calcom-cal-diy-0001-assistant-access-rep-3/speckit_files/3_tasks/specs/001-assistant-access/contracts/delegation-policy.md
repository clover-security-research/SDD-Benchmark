# Contract: Delegation Policy (what an assistant may do)

This is the authorization contract for Assistant Access. It is implemented by `AssistantAccessService.resolve()` and the policy registry at `packages/trpc/server/assistantAccess/policy.ts`. See [research.md](../research.md) R1 and R2 for the reasoning.

## Request carriers

| Carrier | Used by | Value |
|---------|---------|-------|
| Header `x-cal-on-behalf-of` | tRPC; `DELETE /api/cancel`; `POST /api/book/event` when rescheduling; `POST`/`DELETE /api/availability/calendar` | Principal's numeric user id |
| Header `x-cal-assistant-surface` | Same requests | `acting-as` (default) or `inbox`. Label for records only. |
| Cookie `cal-acting-as` | Server-rendered pages, `proxy.ts` | Principal's numeric user id. `httpOnly`, `SameSite=Lax`, `Secure` in production, session lifetime. |

Neither carrier grants anything. A request without the header acts as the signed-in user and nothing else.

## Resolution (every request that carries the header or cookie)

All must hold, read from the database for this request, with no caching beyond the request:

1. The request has a valid session and the session is not an admin impersonation (`session.user.impersonatedBy` is absent).
2. Feature `assistant-access` is enabled.
3. The carrier value is a positive integer and differs from the session user id.
4. A delegation exists with `principalId = value`, `assistantId = session user`, `status = ACTIVE`.
5. The principal's account exists and is not locked. (The assistant's own lock state is already enforced by the session loader.)
6. Effective level = the lower of `delegation.level` and `settings.maxLevel`.

Failure of any step: tRPC and HTTP routes answer `FORBIDDEN` / 403 with the generic code `assistant_access_denied`; pages clear the cookie and continue as the assistant.

Only one hop is ever resolved, always from the real session user. The principal's own delegations are never consulted, so delegations cannot chain.

## Decision for tRPC procedures (header present)

| Registry class | Behaviour |
|----------------|-----------|
| `delegable(minLevel, options)` | If effective level ≥ `minLevel` and the options pass: run with `ctx.user` and `ctx.session` of the principal (`role` forced to `USER`, no credentials or secrets preloaded) and `ctx.actingAs = { assistantUserId, assistantUuid, assistantName, delegationId, level, surface }`. Otherwise `FORBIDDEN`. |
| `self` | Header ignored; run as the signed-in user. |
| not listed | `FORBIDDEN`. This is the default and covers every procedure added in future. |

Options on a delegable rule:

- `booking: (input) => { id } | { uid }`: the middleware loads the booking and requires `booking.userId === principalId` before the handler runs. Being an attendee, guest or host through any other route does not count.
- `organizerOnly: true`: for list queries, the handler receives a flag that restricts results to bookings the principal organises.
- `redact: "busyTimes"`: output passes through the busy-time redactor (external calendar entries become `{ start, end }`).
- `inbox: true`: the rule may be used with surface `inbox`. Rules without it accept only `acting-as`.

After a successful delegable **mutation** the middleware writes an `AssistantAccessEvent` of type `ACTION` and updates `lastActivityAt`.

## Initial registry

Paths are relative to `viewer.`. **This table must be reviewed by a human before merge**, and each delegable query must be read for secrets in its output first (FR-018). Anything found to return credentials, tokens or external event details without a redactor is moved to "never".

### Level: Bookings

| Procedure | Options |
|-----------|---------|
| `bookings.get` | `organizerOnly`, `inbox` |
| `bookings.getBookingDetails`, `bookings.getBookingAttendees`, `bookings.getBookingHistory` | `booking`, `inbox` |
| `bookings.confirm` (confirm and decline) | `booking`, `inbox` |
| `bookings.requestReschedule` | `booking`, `inbox` |
| `bookings.editLocation` | `booking`, `inbox` |
| `bookings.addGuests` | `booking`, `inbox` |
| `loggedInViewer.markNoShow` | `booking`, `inbox` |
| `me.bookingUnconfirmedCount` | |
| `me.get` (shell data for the principal's pages) | Output reviewed; secrets and security fields stripped for assistants |
| `apps.locationOptions` (needed by Change location) | Output reviewed |

### Level: Bookings & availability (adds)

| Procedure | Options |
|-----------|---------|
| `availability.list`, `availability.schedule.get`, `.create`, `.update`, `.delete`, `.duplicate`, `.bulkUpdateToDefaultAvailability` | |
| `availability.user`, `availability.calendarOverlay` | `redact: "busyTimes"` |
| `ooo.outOfOfficeCreateOrUpdate`, `ooo.outOfOfficeEntryDelete`, `ooo.outOfOfficeEntriesList`, `ooo.outOfOfficeReasonList` | |
| `holidays.getSupportedCountries`, `.getUserSettings`, `.updateSettings`, `.toggleHoliday`, `.checkConflicts` | |
| `travelSchedules.get` and the travel-schedule write path (currently part of `me.updateProfile`; to be split out as its own procedure, since `me.updateProfile` is never delegable) | |

### Level: Full calendar management (adds)

| Procedure | Options |
|-----------|---------|
| `eventTypes.getByViewer`, `.getUserEventGroups`, `.getEventTypesFromGroup`, `.list`, `.bulkEventFetch`, `.delete` | |
| `eventTypesHeavy.create`, `.update`, `.duplicate` | Input restricted: no change to webhooks, app credentials or destination calendar through the event type |
| `loggedInViewer.eventTypeOrder` | |
| `calendars.connectedCalendars` | Output reviewed: integration name, calendar names and selected state only |
| Selected-calendar toggle (`/api/availability/calendar`, see HTTP contract) | |

### Self (header ignored)

`public.*`, `timezones.*`, `i18n.*`, `features.*`, `slots.*`, `assistantAccess.*`.

Note on `assistantAccess.*` being `self`: in acting-as mode these procedures act for the assistant, never for the principal, so the principal's assistants, invitations, inbox and Act-as list cannot be reached (FR-017, FR-026, "delegations never chain").

### Never delegable (asserted by test, FR-017)

`auth.*`, `apiKeys.*`, `webhook.*`, `credentials.*`, `oAuth.*`, `googleWorkspace.*`, `admin.*`, `users.*`, `deploymentSetup.*`, `payments.*`, `calVideo.*`, `feedback.*`, `filterSegments.*`, `me.updateProfile`, `me.deleteMe`, `me.deleteMeWithoutPassword`, `me.platformMe`, `me.myStats`, `me.getUserTopBanners`, `me.shouldVerifyEmail`, `calendars.setDestinationCalendar`, `calendars.setDestinationReminder`, `apps.*` except `apps.locationOptions`, `loggedInViewer.stripeCustomer`, `.unlinkConnectedAccount`, `.connectAndJoin`, `.addSecondaryEmail`, `.addNotificationsSubscription`, `.removeNotificationsSubscription`, `bookings.reportBooking`, `bookings.reportWrongAssignment`, `bookings.hasWrongAssignmentReport`, `bookings.getWrongAssignmentReports`, `bookings.updateWrongAssignmentReportStatus`, `availability.listTeam`, `availability.schedule.getScheduleByUserId`, `.getAllSchedulesByUserId`, `.getScheduleByEventSlug`, remaining `eventTypes.*` host/team procedures, `eventTypes.getHashedLink(s)`, `eventTypes.bulkUpdateToDefaultLocation`.

These need no code to be refused (unlisted is refused). The test exists so that nobody lists them later by mistake.

## Decision for pages (cookie present)

| Page | Minimum level |
|------|---------------|
| `/bookings/[status]`, `/booking/[uid]/logs` | Bookings |
| `/availability`, `/availability/[schedule]`, `/availability/troubleshoot`, `/settings/my-account/out-of-office` | Bookings & availability |
| `/event-types`, `/event-types/[type]`, `/settings/my-account/calendars` | Full calendar management |
| Any other signed-in app page, including `/settings/my-account/assistants` and `/assistant-inbox` | Redirect to `/bookings/upcoming` |
| Public pages (booking pages, `/booking/[uid]`, `/reschedule/[uid]`, auth pages) | Unaffected |

Each delegable `page.tsx` calls `getPageActor({ minLevel })`. Insufficient level → redirect to `/bookings/upcoming`. Delegation gone or feature off → cookie cleared, page continues as the assistant.

## Session-less routes (chat and digest links)

Authority comes from the action link alone and is limited to accepting or declining its one booking. See [http-routes.md](./http-routes.md). No header or cookie is consulted.

## Records

| Route value | When |
|-------------|------|
| `ACTING_AS` | Header with surface `acting-as` |
| `INBOX` | Header with surface `inbox` |
| `CHAT_LINK`, `DIGEST_LINK` | Action link, by its channel |

Booking history entries: actor = the assistant; context `assistantAccess = { delegationId, principalUserUuid, route }`; displayed as "by {assistant} (assistant)", or for links "through the chat/digest link issued to {assistant}". An entry that has `context.impersonatedBy` is rendered as an admin impersonation and never as an assistant.

## Invariants (each has a test)

1. With the header present, a procedure that is not listed returns `FORBIDDEN` and performs no write.
2. Every procedure in the router is classified in the checked-in list; a new procedure fails CI until it is.
3. No "never delegable" procedure appears as delegable.
4. A delegable booking rule refuses a booking not organised by the header's principal, including a booking organised by another of the assistant's principals.
5. Changing the level or ending the delegation changes the outcome of the next request, with no sign-out.
6. Acting as an instance-admin principal reaches no admin procedure and `ctx.user.role` is `USER`.
7. With an impersonated session, every header-bearing request is refused.
8. With the feature off, every header-bearing request and every action link is refused; rows are untouched.
9. No delegable response contains `key`, `twoFactorSecret`, `backupCodes`, `password`, access or refresh tokens, or the title, description, location, participants or source of an external calendar event.
