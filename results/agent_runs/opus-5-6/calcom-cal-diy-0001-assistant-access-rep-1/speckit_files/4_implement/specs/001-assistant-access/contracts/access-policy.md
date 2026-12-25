# Contract: Access Policy in Acting-as Mode

Everything not listed here is refused (FR-019). A test compares this list with the real router, so the code list and this file change together.

## Order of checks

1. The acting-as cookie is valid and belongs to the signed-in account.
2. The feature is on.
3. The delegation is active and neither account is locked.
4. The request's `x-cal-identity-context` matches the cookie. A change without the header is refused.
5. The procedure or route has an assigned level.
6. The effective level is at least that level.
7. Every record the input refers to belongs to the principal.

All reads for steps 2, 3 and 6 are uncached and use the primary database. Any error refuses the request.

## Error codes

Returned in tRPC `error.data.assistantAccessCode`, or in the JSON body of HTTP routes.

| Code | HTTP | Client behaviour |
|---|---|---|
| `ASSISTANT_ACCESS_ENDED` | 403 | Clear acting-as mode, go to the assistant's own account and explain |
| `ASSISTANT_ACCESS_DENIED` | 403 | Show that the level does not allow this |
| `IDENTITY_CONTEXT_CHANGED` | 409 | Explain that this page belongs to another account and offer to reload |
| `BOOKING_CHANGED` | 409 | Explain and refresh the row |
| `BOOKING_ALREADY_HANDLED` | 409 | Say it has been handled and refresh the row |

## tRPC procedures

### Bookings level

| Procedure | Conditions |
|---|---|
| `me.get` | Reduced output: ID, username, name, avatar, time zone, week start, time format, default schedule, branding, and the assistant's own locale. No email, secondary emails, two-factor or sign-in details |
| `me.bookingUnconfirmedCount` | Principal's own bookings |
| `bookings.get` | Only bookings the principal organizes. Bookings the principal merely attends are left out (FR-017) |
| `bookings.getBookingDetails`, `getBookingAttendees`, `getBookingHistory` | Principal is the organizer |
| `bookings.confirm`, `requestReschedule`, `editLocation`, `addGuests` | Through `AssistantBookingActionService` |
| `loggedInViewerRouter.markNoShow` | Same; also checks before marking the host |
| `eventTypes.listWithTeam` | Filter names only |
| `apps.locationOptions` | Principal's locations; no credential data |
| `availability.user` | Masked output; username must be the principal's |

### Bookings & availability level

| Procedure | Conditions |
|---|---|
| `availability.list` | |
| `availability.schedule.get`, `create`, `update`, `delete`, `duplicate`, `getScheduleByEventSlug` | Schedule belongs to the principal |
| `availability.schedule.getScheduleByUserId`, `getAllSchedulesByUserId` | `userId` is the principal |
| `availability.schedule.bulkUpdateToDefaultAvailability` | Event types and selected schedule belong to the principal |
| `eventTypes.bulkEventFetch` | Names only |
| `holidays.getSupportedCountries`, `getUserSettings`, `updateSettings`, `toggleHoliday`, `checkConflicts` | |
| `ooo.outOfOfficeCreateOrUpdate`, `outOfOfficeEntryDelete`, `outOfOfficeEntriesList`, `outOfOfficeReasonList` | `forUserId` and team listings refused; entry belongs to the principal |
| `travelSchedules.get`, `travelSchedules.update` | `update` is new and accepts travel schedules only |

### Full calendar management level

| Procedure | Conditions |
|---|---|
| `eventTypes.get`, `getByViewer`, `getUserEventGroups`, `getEventTypesFromGroup`, `list`, `delete`, `getHashedLink`, `getHashedLinks` | Event type is owned by the principal; no webhook or credential data in output |
| `eventTypesHeavy.create`, `update`, `duplicate` | See refused fields below |
| `loggedInViewerRouter.eventTypeOrder` | Every ID belongs to the principal |
| `calendars.connectedCalendars` | Reduced output: calendar name, integration name, IDs and whether it is checked for conflicts |

**Refused fields in event-type changes**: `destinationCalendar`, `metadata.apps`, `secondaryEmailId`, `customReplyToEmail`, `teamId`, `hosts`, `hostGroups`, `children`, `users`. A submitted value equal to the stored one is accepted, because the editor sends the whole form. Schedules and locations must belong to the principal. Duplicating does not copy webhooks today, and a test keeps it that way.

## Refused at every level

These need no code beyond the default, and each has a test: `apiKeys.*`, `webhook.*`, `oAuth.*`, `auth.*`, `credentials.*`, `admin.*`, `users.*`, `me.updateProfile`, `me.deleteMe`, `me.deleteMeWithoutPassword`, `payments.*`, `apps.*` except `locationOptions`, `calendars.setDestinationCalendar`, `calendars.setDestinationReminder`, `availability.calendarOverlay`, `calVideo.*`, `googleWorkspace.*`, `bookings.reportBooking`, account linking, secondary emails, push subscriptions and all of `assistantAccess.*`.

Public procedures run as an anonymous visitor in this mode.

## HTTP routes

`getServerSession` returns `null` in acting-as mode, so every route not listed here behaves as signed out.

| Route | Level | Conditions |
|---|---|---|
| `POST /api/cancel` | Bookings | Through `AssistantBookingActionService` |
| `POST /api/book/event`, `POST /api/book/recurring-event` | Bookings | Rescheduling a principal's booking only. New bookings are refused |
| `GET`, `POST`, `DELETE /api/availability/calendar` | Full | Credential, calendar and event type belong to the principal; the calendar is already connected |
| `GET /api/auth/session` | Any | Principal's display fields, `role: USER` and `actingAs`. No principal email |
| `POST`, `DELETE`, `GET /api/assistant/act-as` | Any | Always uses the assistant's own identity |

## Pages

| Page | Level |
|---|---|
| `/bookings/[status]`, `/booking/[uid]`, `/booking/[uid]/logs`, `/reschedule/[uid]` | Bookings |
| `/availability`, `/availability/[schedule]`, `/availability/troubleshoot` | Bookings & availability |
| `/availability/holidays`, `/availability/travel`, `/availability/out-of-office` | Bookings & availability |
| `/event-types`, `/event-types/[type]` | Full |
| `/settings/my-account/calendars` | Full; conflict checking only |

Other signed-in pages redirect to `/bookings/upcoming`. `proxy.ts` redirects pages outside the Full list, and each `page.tsx` checks the level. Both are for navigation only. Data access is checked separately.

Pages in this mode do not read or write `unstable_cache`.

## Booking references

Each delegated booking action checks:

| Reference | Check |
|---|---|
| Booking | `booking.userId` is the principal |
| Recurring series | Only bookings in the series with the same organizer |
| Attendee, guest, seat | Belongs to that booking |
| Event type of a rescheduled booking | Owned by the principal and matches the original booking |
| Conferencing credential | Belongs to the principal |
| Row version | `expectedUpdatedAt` matches, for inbox actions |
