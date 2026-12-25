# Contract: Access Policy While Acting

Anything not listed is refused with `FORBIDDEN`. This table is the source for the contract test in
`packages/trpc/server/assistantAccessPolicy.test.ts`.

## Metadata

```ts
type AssistantAccessMeta = {
  assistantAccess?: {
    level: "BOOKINGS" | "BOOKINGS_AND_AVAILABILITY" | "FULL";
    /** Input field naming the booking; the middleware requires the principal to be its organizer. */
    booking?: "bookingId" | "bookingUid";
  };
};
```

Only leaf procedures set it, never a shared base procedure.

## Order of checks

1. No claim: existing behaviour, no added queries.
2. `x-cal-acting-context` matches the claim. Required on browser mutations; server-rendered calls are exempt.
3. Feature on; delegation active; assistant is the token subject; neither account locked. Otherwise
   `FORBIDDEN`, reason `ASSISTANT_ACCESS_ENDED`.
4. Procedure is annotated and the effective level is sufficient. Otherwise `FORBIDDEN`, reason
   `OUTSIDE_ACCESS_LEVEL`.
5. If `booking` is set, the principal organizes that booking. Otherwise `NOT_FOUND`.
6. `ctx.user` becomes the principal (role `USER`, no organization role); `ctx.actingAs` is set.
7. Mutations are recorded as `ACTING_CHANGE` with both identities.

## tRPC procedures

| Level | Procedures (under `viewer`) |
|---|---|
| Bookings | `me.get` (reduced), `me.bookingUnconfirmedCount`, `apps.locationOptions`; `bookings.get` (organizer only), `getBookingDetails`, `getBookingAttendees`, `getBookingHistory`, `confirm`, `requestReschedule`, `editLocation`, `addGuests`; `loggedInViewerRouter.markNoShow` |
| Bookings & availability | `availability.list`; `availability.schedule.get`, `create`, `update`, `delete`, `duplicate`, `getScheduleByUserId`, `getAllSchedulesByUserId` (principal's id only); all `holidays`; all `ooo` (`forUserId` empty or the principal); `travelSchedules.get`, `travelSchedules.update` (new) |
| Full | `eventTypes.get`, `getByViewer`, `getUserEventGroups`, `getEventTypesFromGroup`, `list`, `listWithTeam`, `bulkEventFetch`, `bulkUpdateToDefaultLocation`, `getHashedLink`, `getHashedLinks`; `eventTypesHeavy.create`, `duplicate`, `update`; `loggedInViewerRouter.eventTypeOrder`; `availability.schedule.bulkUpdateToDefaultAvailability`; `calendars.connectedCalendars` (read-only); `apps.integrations` (no credential data) |

Available at every level through `viewer.assistants`: `acting.current`, and `calendar.week` and
`calendar.eventTypes` for the current principal only.

### Deliberately refused

`eventTypes.delete`; `calendars.setDestinationCalendar` and `setDestinationReminder`; `availability.user` and
`calendarOverlay`; `bookings.reportBooking`; `me.updateProfile`, `deleteMe`; everything in `auth`, `apiKeys`,
`webhook`, `oAuth`, `credentials`, `calVideo`, `payments`, `admin`, `users`, `googleWorkspace`; the rest of `apps`;
and the rest of `assistants`.

### Field rules for `eventTypes` create, duplicate and update

Refused if different from the stored value: destination calendar, secondary email, hosts, users, children and team
assignment, `bookingFields[].showInNotifications`, and app settings naming a credential the principal does not own
or enabling an app they have not connected.

## REST routes and pages

`getServerSession` returns `null` while acting unless the caller passes `allowActingAs`. Those that do:

| Caller | Level | Rule |
|---|---|---|
| tRPC context, page shell and settings layout | n/a | Resolve through the middleware or banner |
| `POST /api/cancel` | Bookings | Principal organizes the booking |
| `POST /api/book/event`, `/recurring-event` | Bookings | Only with a `rescheduleUid` the principal organizes; other bookings are anonymous |
| `GET, POST, DELETE /api/availability/calendar` | Full | Credential and event type belong to the principal |
| `/booking/[uid]`, `/reschedule/[uid]` (server rendering) | Bookings | Shows the organizer's options only for a booking the principal organizes |
| `/assistant-invite/[token]`, `/assistant-access-ended`, language of the page | n/a | Read who is signed in; change nothing |

| Pages | Level |
|---|---|
| `/bookings/[status]`, `/booking/[uid]/logs` | Bookings |
| `/availability`, `/availability/[schedule]`, `/availability/troubleshoot`, `/settings/my-account/out-of-office` | Bookings & availability |
| `/event-types`, `/event-types/[type]`, `/settings/my-account/calendars` | Full |

`/assistant-access-ended`, sign-out and public pages stay reachable; public pages treat the visitor as signed out.
Other signed-in pages redirect to `/bookings/upcoming`. `proxy.ts` handles pages closed at every level, using only
the claim's presence; the pages above check the live level themselves. Redirects are a convenience, not the control.

## API v2

No change in capability: it identifies the assistant and ignores the claim. As a prerequisite it must find the user
by token `sub`, not `email`.
