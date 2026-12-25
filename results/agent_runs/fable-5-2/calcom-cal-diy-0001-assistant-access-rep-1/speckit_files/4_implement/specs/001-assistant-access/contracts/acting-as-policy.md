# Contract: Acting-as Policy

**Feature**: `001-assistant-access` | Covers FR-005 to FR-008, FR-035 to FR-042, SC-005, SC-006

This is the contract for what a request in acting-as mode may do. It is implemented as one registry
(`packages/features/assistant-access/lib/policy/actingAsPolicy.ts`) consulted by the tRPC `isAuthed`
middleware, plus one resolver shared with three REST routes.

## 1. Resolving the acting context

Input: the session (always the assistant), the `cal.acting-as` cookie, and for tRPC the
`x-cal-acting-as` header.

`ActingContextService.resolve` returns an acting context only when **all** of these are true at the
time of the request:

1. The `assistant-access` flag is on (read without cache).
2. The session has no `impersonatedBy` claim.
3. The cookie value is the id of a delegation with `status = ACTIVE` and `assistantUserId` equal to the session user.
4. Principal and assistant both exist and are not locked.
5. The effective level, `min(delegation.level, settings.maxLevel)`, exists.

| Situation | Result |
|-----------|--------|
| No cookie | Normal request as the signed-in user. |
| Cookie present, all checks pass | Acting context `{ delegationId, principal, assistant, effectiveLevel }`. |
| Cookie present, any check fails | Error `ACTING_ENDED`. The cookie is cleared. The client leaves acting-as mode and shows why. The request is **not** retried as the assistant. |
| tRPC header differs from the cookie (including one empty, one set) | Error `ACTING_CONTEXT_MISMATCH`. Nothing runs. The client reloads. |

The result is never cached between requests.

## 2. Decision for a tRPC procedure

```text
not acting                         → run as the signed-in user (unchanged behaviour)
acting, path under assistantAccess → see §3
acting, admin or org-admin procedure → FORBIDDEN
acting, path not in registry       → FORBIDDEN            (default)
acting, level below entry's level  → FORBIDDEN
acting, input has a key outside the entry's allowed keys → FORBIDDEN
otherwise                          → run with subject = principal, actor = assistant
```

When a procedure runs in acting-as mode:

- `ctx.user` is the principal, loaded the same way a session user is, with `role` forced to `USER`.
- `ctx.session.user` describes the principal with the same forced role, so handlers that read the session instead of `ctx.user` cannot mix identities.
- `ctx.actor` is `{ assistant, principal, delegationId, route: "ACTING_AS" }` for attribution.
- If the entry has an output redactor, it is applied to the result.

Every `FORBIDDEN` from this table writes an `OPERATION_REFUSED` event with the procedure path
(FR-062) and returns a generic message that discloses nothing about the principal. The client
redirects to the principal's Bookings → Upcoming.

Public procedures do not pass through `isAuthed`. Where they read the session they see the
assistant, never the principal.

## 3. Procedures of this feature

Procedures under `viewer.assistantAccess` and `viewer.admin.assistantAccess` always run as the
signed-in user and are never given a principal as subject. This is what makes delegation
non-transitive (FR-008): while acting as B, B's inbox, B's assistants and B's principals are not
reachable, because no procedure of this feature ever runs as B.

In acting-as mode only these are available: `assistantAccess.context`, `assistantAccess.acting.start`
(to switch principal), `assistantAccess.acting.stop`. All others are `FORBIDDEN` until the assistant
switches back.

## 4. Initial allow-list

Capability order: `BOOKINGS` < `AVAILABILITY` < `FULL`. Paths are relative to `viewer.`. Anything
absent is denied. The list is finalised during implementation by walking each allowed page's network
calls; additions need the same review as any other change to the registry.

### BOOKINGS

| Path | Kind | Notes |
|------|------|-------|
| `me.get` | query | Needed by the shell. Output redactor keeps display fields (name, username, avatar, time zone, time format, week start, locale) and drops the rest. |
| `me.bookingUnconfirmedCount` | query | |
| `bookings.get` | query | |
| `bookings.getBookingDetails` | query | |
| `bookings.getBookingAttendees` | query | |
| `bookings.getBookingHistory` | query | |
| `bookings.confirm` | mutation | Confirm and decline. |
| `bookings.requestReschedule` | mutation | |
| `bookings.editLocation` | mutation | |
| `bookings.addGuests` | mutation | |
| `loggedInViewer.markNoShow` | mutation | |
| `apps.locationOptions` | query | For Change location. Output is checked to contain labels and location types only. |
| `filterSegments.list` | query | Read-only, so the bookings list renders. Mutations stay denied. |

### AVAILABILITY (adds)

| Path | Kind | Notes |
|------|------|-------|
| `availability.list` | query | |
| `availability.user` | query | Output redactor: external busy time becomes `Busy` (see §6). |
| `availability.schedule.get`, `.getScheduleByUserId`, `.getAllSchedulesByUserId` | query | Input user id must equal the principal. |
| `availability.schedule.create`, `.update`, `.delete`, `.duplicate` | mutation | Includes date overrides. |
| `ooo.outOfOfficeEntriesList`, `ooo.outOfOfficeReasonList` | query | |
| `ooo.outOfOfficeCreateOrUpdate`, `ooo.outOfOfficeEntryDelete` | mutation | Input keys limited so a redirect-to-user cannot be set. |
| `holidays.getSupportedCountries`, `.getUserSettings`, `.checkConflicts` | query | |
| `holidays.updateSettings`, `.toggleHoliday` | mutation | |
| `travelSchedules.get` | query | |
| `assistantAccess.acting.updateTravelSchedules` | mutation | New, narrow procedure. `me.updateProfile` is not used (research F12). |

### FULL (adds)

| Path | Kind | Notes |
|------|------|-------|
| `eventTypes.getByViewer`, `.getUserEventGroups`, `.getEventTypesFromGroup`, `.list`, `.get`, `.bulkEventFetch` | query | |
| `eventTypesHeavy.create`, `.duplicate` | mutation | |
| `eventTypesHeavy.update` | mutation | Input-key allow-list: title, slug, description, length and durations, locations, hidden, position, buffers, limits, notice and booking window, schedule, booking fields (including `showInNotifications`), confirmation settings, colours, recurring and seat settings. Not allowed: app and payment metadata, destination calendar, hosts, users, team and child settings, private links, webhooks. |
| `loggedInViewer.eventTypeOrder` | mutation | Reorder. |
| `calendars.connectedCalendars` | query | Output redactor: calendar names and selection state only. |

`/api/availability/calendar` (select or unselect a conflict-check calendar) is the REST counterpart
for the last row, see §5.

### Always denied (non-exhaustive, for test cases)

`me.updateProfile`, `me.deleteMe`, `me.deleteMeWithoutPassword`, everything under `auth`, `apiKeys`,
`webhook`, `oAuth`, `credentials`, `googleWorkspace`, `admin`, `users`, `deploymentSetup`,
`payments`; `apps.*` other than `locationOptions`; `calendars.setDestinationCalendar`,
`calendars.setDestinationReminder`; `eventTypes.delete`, `eventTypes.getHashedLink(s)`,
`eventTypes.bulkUpdateToDefaultLocation`; `loggedInViewer.unlinkConnectedAccount`,
`.addSecondaryEmail`, `.connectAndJoin`, `.stripeCustomer`; `availability.calendarOverlay`;
`calVideo.*`; `filterSegments` mutations; `feedback.*`.

## 5. REST routes

| Route | In acting-as mode |
|-------|-------------------|
| `POST/DELETE /api/cancel` | `BOOKINGS`. Subject is the principal, actor the assistant. |
| `POST /api/book/event` with a reschedule uid | `BOOKINGS`. The reschedule is attributed to the assistant. A request without a reschedule uid is refused (creating bookings is out of scope). |
| `POST/DELETE /api/availability/calendar` | `FULL`. Only calendars of credentials the principal has already connected. |
| Any other `/api/*` route | Uses the assistant's own identity, as when not acting. `apps/web/proxy.ts` answers 403 while the cookie is present, except for `/api/trpc`, `/api/auth` and the three routes above. |

These three routes call the same resolver as §1 and apply the same errors.

## 6. Pages

| Level | Page prefixes that render in acting-as mode |
|-------|----------------------------------------------|
| `BOOKINGS` | `/bookings`, `/booking/[uid]`, `/reschedule/[uid]` |
| `AVAILABILITY` | adds `/availability`, `/settings/my-account/out-of-office` |
| `FULL` | adds `/event-types`, `/settings/my-account/calendars` |

- Each allowed `page.tsx` asks a server helper for the acting context and required level, and passes the principal as the subject for its data loading. Per-user server caches are bypassed in acting-as mode.
- `apps/web/proxy.ts` redirects any other page path to `/bookings/upcoming` while the cookie is present. Because identity is never swapped, a page that the redirect misses shows the assistant's own data, not the principal's.
- Navigation lists only the sections for the effective level. The banner shows principal name, level and Switch back on every page.
- On `/settings/my-account/calendars` in acting-as mode, connect and remove controls are not rendered, and their operations are denied by §4 and §5 regardless.

## 7. Schedule privacy

Wherever a schedule is returned to an assistant, each busy interval is rebuilt as:

- a Cal.diy booking → `{ start, end, kind: "booking", title, bookingUid }`
- anything else → `{ start, end, kind: "busy" }`

No field from an external calendar event other than its time range is copied.

## 8. Required tests

- For every procedure in the app router: called in acting-as mode at each level, the outcome matches this contract (generated from the registry; unlisted paths must return `FORBIDDEN`).
- Registry entries must name existing procedures.
- Revocation, level reduction, instance maximum reduction, flag off, account lock: the very next call returns `ACTING_ENDED` or `FORBIDDEN`.
- Header and cookie mismatch in both directions.
- Acting-as cannot be resolved for an impersonated session.
- While acting as B, every `assistantAccess` procedure except the three in §3 is refused.
