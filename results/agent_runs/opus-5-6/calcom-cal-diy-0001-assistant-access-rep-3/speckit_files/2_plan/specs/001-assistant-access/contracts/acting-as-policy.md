# Contract: Acting-as Policy

What an assistant may reach while acting as a principal. **Anything not listed is refused.**

## Resolving the state

Input: the real session, the cookie and, for browser requests, the `x-cal-acting-as` header.

| State | Condition | Result |
|---|---|---|
| `none` | No cookie, or the session is an admin impersonation | Request runs as the real user |
| `active` | The delegation passes every rule in [data-model.md](../data-model.md) | Policy below applies |
| `ended` | Cookie present, delegation not usable | Pages go to `/api/assistant-access/ended`; tRPC returns `FORBIDDEN` with `ASSISTANT_ACCESS_ENDED` |

- **Cookie**: `calcom.acting-as` (`__Secure-` prefix on HTTPS), HTTP-only, `SameSite=Lax`, value is a delegation id.
- **Header**: `self` or the principal's uuid, taken from the page as rendered. If it is missing while the state is `active`, or names
  a different account, tRPC and the REST routes return `CONFLICT` with `ACTING_AS_CHANGED`. A page showing `self` keeps working
  when the state is `ended`. Server-side callers set the expected account from the state they just resolved.

When active, the context is `user = principal` with `role = "USER"` and no organization rights, `session` rebuilt to match, and
`actingAs = { delegationId, level, assistant, route: "ACTING_AS" }`. The real session object is never changed or cached.

## Procedure metadata

```ts
type ProcedureMeta = {
  assistantAccess?:
    | "self"
    | { level: AssistantAccessLevel; activity?: AssistantActivityDescriptor };
};
```

- No metadata: `FORBIDDEN`. Level too low: `FORBIDDEN`.
- `"self"`: runs as the assistant.
- Every permitted mutation must declare `activity`; a test fails otherwise.

## Permitted tRPC procedures

| Level | Procedure | Limits |
|---|---|---|
| Bookings | `bookings.get`, `getBookingDetails`, `getBookingAttendees` | `teamIds` and `userIds` filters refused; no calendar references |
| Bookings | `bookings.getBookingHistory` | Principal must be the organizer |
| Bookings | `bookings.confirm`, `requestReschedule`, `editLocation`, `addGuests`, `loggedInViewerRouter.markNoShow` | Principal must be the organizer; goes through the shared action service, so caller-sent series ids, email switches and platform fields are ignored |
| Bookings | `apps.locationOptions` | Label, value and credential id only |
| Bookings | `me.get` | Projection: id, name, username, avatar, time zone, locale, time format, week start, default schedule id. Email and all other fields are left out |
| Bookings | `me.bookingUnconfirmedCount` | |
| Availability | `availability.list`, `schedule.get`, `create`, `update`, `delete`, `duplicate`, `getAllSchedulesByUserId` | Schedule or `userId` must belong to the principal |
| Availability | `ooo.*` | Forwarding only to the principal's existing choices |
| Availability | `holidays.*` | |
| Availability | `travelSchedules.get`, `travelSchedules.update` (new) | |
| Full | `eventTypes.getUserEventGroups`, `getEventTypesFromGroup`, `getByViewer`, `bulkEventFetch` | Personal event types only |
| Full | `eventTypes.get` | No destination calendar, webhooks, app keys or payment details |
| Full | `eventTypesHeavy.create`, `duplicate`, `update`, `eventTypes.delete`, `loggedInViewerRouter.eventTypeOrder`, `schedule.bulkUpdateToDefaultAvailability` | Personal event types only; see below |
| Full | `calendars.connectedCalendars` | Names and conflict switches only; no account email, destination calendar or credential details |

**Event-type changes that are refused**: `metadata.apps` (including payment apps), `destinationCalendar`, `secondaryEmailId`,
`customReplyToEmail`, `teamId`, `hosts`, `children`, `users`, and locations using a credential the principal does not own. If such a
field is sent unchanged it is ignored; if changed, the whole update is refused with `FORBIDDEN`.

**Explicitly outside every level**: `auth.*`, `apiKeys.*`, `oAuth.*`, `webhook.*`, `credentials.*`, `admin.*`, `users.*`,
`deploymentSetup.*`, `payments.*`, `googleWorkspace.*`, `calVideo.*`, all other `apps.*`, `me.updateProfile`, `me.deleteMe*`,
`me.getUserTopBanners`, `availability.user`, `availability.calendarOverlay`, `calendars.setDestination*`, and managing delegations.

Public procedures keep working and never receive the principal's identity.

## REST routes

| Route | While active |
|---|---|
| `POST`, `DELETE /api/availability/calendar` | Full. The credential must belong to the principal. Activity recorded |
| `GET /api/availability/calendar` | Refused |
| `POST`, `DELETE /api/cancel` | Bookings, for the principal's bookings; see [http-routes.md](./http-routes.md) |
| `POST /api/book/event` | Bookings, only with a `rescheduleUid` of the principal's booking; otherwise runs as the real user |
| `/api/integrations/*` | Refused |
| All others | Run as the real user |

## Pages

| Level | Allowed paths |
|---|---|
| Bookings | `/bookings/*`, `/booking/[uid]/logs` |
| Availability | `/availability`, `/availability/[schedule]`, `/settings/my-account/out-of-office` |
| Full | `/event-types`, `/event-types/[type]`, `/settings/my-account/calendars` |
| Any | Public booking, reschedule and manage pages, `/assistant/decide/*`, `/auth/logout` |

Other pages redirect to `/bookings/upcoming`. `proxy.ts` applies the fixed list; each `page.tsx` checks the level. Hidden in permitted
pages: apps, payments and webhooks tabs, "connect calendar", destination calendar and the troubleshooter link. Travel schedules open
from the availability page, because their usual page holds profile settings.

## Required tests

1. Walk `appRouter`, and compare every procedure and its metadata with a checked-in list. A new procedure fails until reviewed.
2. Call every procedure at every level directly; everything outside the level is refused (SC-007).
3. Put `Oncology appointment` in a connected calendar, call everything permitted, and search the raw responses (SC-006).
4. End the delegation or lower the level between two calls; the second is refused (SC-004). Repeat for the cached pages.
