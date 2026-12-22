# Contract: Acting-as Access Policy

**Feature**: `001-assistant-access` | **Requirements**: FR-026, FR-027, FR-028, FR-029, FR-031, FR-040 | **Design**: [research.md R5–R8, R22](../research.md)

This contract is the **authoritative, server-enforced allowlist** for acting-as mode. It is deny-by-default: anything not listed here is refused while acting-as. That covers every tRPC procedure without `meta.actingAs`, every page that does not call `getActingAsAwareSession` and every non-tRPC route that does not opt in. "Refused" means:

- **tRPC**: the call fails with `TRPCError FORBIDDEN`, message key `assistant_access_not_allowed_in_acting_as`. A `assistant-access.acting-as.refused` log line records the procedure and the reason; no input is logged.
- **Pages**: the page redirects to `/bookings/upcoming`. Pages that do not opt in also never receive the principal's identity (research R6 §2).
- **Other routes**: these act as the **assistant**, never as the principal.

## Levels

| Level | Rank | Includes |
|---|---|---|
| `BOOKINGS` | 1 | View and act on the principal's bookings |
| `BOOKINGS_AVAILABILITY` | 2 | + schedules, date overrides, holidays, travel schedules, out-of-office |
| `FULL` | 3 | + event types (create, edit, hide, reorder, duplicate, delete), selected conflict-check calendars |

`effectiveLevel = min(delegation.level, AssistantAccessSettings.maxLevel)`. It is computed on **every** request.

## Preconditions checked on every acting-as request (FR-029)

All of these must hold, otherwise the cookie is cleared and the request is served as the assistant (pages, `self` procedures) or refused (principal-scoped procedures):

1. The `assistant-access` flag is enabled (uncached read).
2. The cookie decrypts, is version 1, and `cookie.assistantId === token.sub`.
3. A delegation exists with `id = cookie.delegationId`, `status = ACTIVE` and `assistantId = token.sub`.
4. Both principal and assistant exist and neither is `locked`.
5. The token has no `impersonatedBy`, so acting-as cannot be combined with admin impersonation (FR-031).
6. The procedure, page or route is allowed at `effectiveLevel` according to the tables below.

While acting-as, the principal-scoped `ctx.user.role` is forced to `"USER"`, so no admin capability is inherited (US3-7).

## tRPC procedure classification

`meta.actingAs` values:
- `{ minLevel }`: served **as the principal** when `effectiveLevel ≥ minLevel`.
- `"self"`: served **as the assistant**. This is for UI plumbing that holds no principal data.
- absent: **refused**.

### Served as the principal

| Router (mount) | Procedure | minLevel | Activity logged |
|---|---|---|---|
| `bookings` | `get`, `find`, `getBookingDetails`, `getBookingAttendees`, `getBookingHistory` | BOOKINGS | — |
| `bookings` | `confirm` | BOOKINGS | `BOOKING_CONFIRMED` / `BOOKING_DECLINED` (+ BookingAudit) |
| `bookings` | `requestReschedule` | BOOKINGS | `BOOKING_RESCHEDULE_REQUESTED` |
| `bookings` | `editLocation` | BOOKINGS | `BOOKING_LOCATION_CHANGED` |
| `bookings` | `addGuests` | BOOKINGS | `BOOKING_GUESTS_ADDED` |
| `loggedInViewer` | `markNoShow` | BOOKINGS | `BOOKING_NO_SHOW_UPDATED` |
| `me` | `bookingUnconfirmedCount` | BOOKINGS | — |
| `me` | `get` | BOOKINGS | — (response mapped to a reduced DTO in acting-as: no `identityProvider`, `twoFactorEnabled`, secondary emails, `metadata`, API or app data) |
| `slots` | `getSchedule`, `isAvailable`, `reserveSlot`, `removeSelectedSlotMark` | BOOKINGS | — (needed by the owner reschedule flow) |
| `availability` | `list`, `user` (busy-only, R22), `calendarOverlay` (titles masked, R22) | BOOKINGS_AVAILABILITY | — |
| `availability.schedule` | `get`, `getScheduleByUserId`, `getAllSchedulesByUserId`, `getScheduleByEventSlug` | BOOKINGS_AVAILABILITY | — |
| `availability.schedule` | `create`, `update`, `delete`, `duplicate`, `bulkUpdateToDefaultAvailability` | BOOKINGS_AVAILABILITY | `SCHEDULE_*` / `DATE_OVERRIDE_UPDATED` |
| `holidays` | `getSupportedCountries`, `getUserSettings`, `checkConflicts` | BOOKINGS_AVAILABILITY | — |
| `holidays` | `updateSettings`, `toggleHoliday` | BOOKINGS_AVAILABILITY | `HOLIDAY_SETTINGS_UPDATED` |
| `travelSchedules` | `get` | BOOKINGS_AVAILABILITY | — |
| `travelSchedules` | `create`, `delete` (**new**, R8) | BOOKINGS_AVAILABILITY | `TRAVEL_SCHEDULE_*` |
| `ooo` | `outOfOfficeEntriesList`, `outOfOfficeReasonList` | BOOKINGS_AVAILABILITY | — |
| `ooo` | `outOfOfficeCreateOrUpdate`, `outOfOfficeEntryDelete` | BOOKINGS_AVAILABILITY | `OOO_*` |
| `eventTypes` | `getByViewer`, `getUserEventGroups`, `getEventTypesFromGroup`, `list`, `getHashedLink`, `getHashedLinks`, `bulkEventFetch` | FULL | — |
| `eventTypes` | `delete`, `bulkUpdateToDefaultLocation` | FULL | `EVENT_TYPE_*` |
| `eventTypesHeavy` | `create`, `duplicate`, `update` | FULL | `EVENT_TYPE_*` |
| `loggedInViewer` | `eventTypeOrder` | FULL | `EVENT_TYPE_REORDERED` |
| `calendars` | `connectedCalendars` | FULL | — (read-only list; credential keys are never returned, as today) |

### Served as the assistant (`"self"`)

`i18n.get`, `timezones.*`, `features.map`, `features.list`, `me.getUserTopBanners`, `me.shouldVerifyEmail`, and `assistantAccess.actingAs.*` (`current`, `listPrincipals`). These read only the assistant's own data or public data, and the switcher must work while acting-as (FR-024). `listPrincipals` always uses the assistant's identity, so delegation never chains.

### Explicitly refused at every level (FR-028), and so never tagged

These are listed so reviewers can verify that the snapshot test keeps them untagged:
- **Account security**: `auth.*` (password change, 2FA, sessions, email verification), `me.updateProfile`, `me.deleteMe`, `me.deleteMeWithoutPassword`, `loggedInViewer.addSecondaryEmail`, `loggedInViewer.unlinkConnectedAccount`, `loggedInViewer.stripeCustomer`, `loggedInViewer.connectAndJoin`, `loggedInViewer.add/removeNotificationsSubscription`.
- **Credentials and integrations**: `apiKeys.*`, `oAuth.*`, `webhook.*`, `apps.*`, `appsRouter.*`, `credentials.*`, `calendars.setDestinationCalendar`, `calendars.setDestinationReminder`, `delegationCredential.*`, `googleWorkspace.*`, `payments.*`, `credits.*`, `calVideo.*`.
- **Admin and instance**: `admin.*`, `deploymentSetup.*`, `users.*`.
- **Assistant Access itself**: `assistantAccess.principal.*`, `assistantAccess.assistant.*`, `assistantAccess.inbox.*`, `assistantAccess.admin.*` (no chaining; Settings → Assistants is blocked).
- **Team and other**: `bookings.reportBooking`, `bookings.reportWrongAssignment`, `bookings.getWrongAssignmentReports`, `bookings.updateWrongAssignmentReportStatus`, `bookings.hasWrongAssignmentReport`, `eventTypes.listWithTeam`, `eventTypes.getHostsFor*`, `eventTypes.searchTeamMembers`, `eventTypes.massApplyHostLocation`, `eventTypes.exportHostsForWeights`, `eventTypes.getChildrenForAssignment`, `eventTypes.getActiveOnOptions`, `availability.listTeam`, `me.myStats`, `me.platformMe`, `filterSegments.*`, `feedback.*`, `featureOptIn.*`, `phoneNumber.*`.

**Public procedures** (`publicProcedure`, e.g. `public.*`, `slots` when unauthenticated) do not run `isAuthed`. They never receive the principal's identity and are unaffected.

## Page allowlist

| Path | minLevel | Opt-in in `page.tsx` |
|---|---|---|
| `/bookings/[status]` | BOOKINGS | `getActingAsAwareSession({ requiredLevel: "BOOKINGS" })` |
| `/booking/[uid]` (owner view) | BOOKINGS | same |
| `/reschedule/[uid]` (owner reschedule) | BOOKINGS | same (gSSP helper variant) |
| `/availability`, `/availability/[schedule]` | BOOKINGS_AVAILABILITY | same |
| `/availability/troubleshoot` | BOOKINGS_AVAILABILITY | same; busy-only (R22) |
| `/settings/my-account/out-of-office` | BOOKINGS_AVAILABILITY | same; the only settings page allowed, OOO section only |
| `/event-types`, `/event-types/[type]` | FULL | same |
| `/settings/my-account/calendars` | FULL | same; the view hides connect, disconnect and destination controls in acting-as, and the server refuses them anyway |

`apps/web/proxy.ts` redirects any other page path to `/bookings/upcoming` when the acting-as cookie is present. Prefix allowlist: `/bookings`, `/booking/`, `/reschedule/`, `/availability`, `/event-types`, `/settings/my-account/out-of-office`, `/settings/my-account/calendars`, `/auth/logout`, `/assistants/action/`. The level-specific redirect is done by the page helper.

## Non-tRPC routes

| Route | Acting-as behaviour |
|---|---|
| `POST/DELETE /api/assistant-access/acting-as` | Always uses the assistant's identity (switch, switch back) |
| `/api/availability/calendar` (selected calendars) | Opts in at **FULL** through `getActingAsAwareSession`; logs `SELECTED_CALENDARS_UPDATED` |
| `/api/cancel` | Opts in at **BOOKINGS** through `getActingAsAwareSession`, so the principal is treated as the host (as today when the principal cancels) and the audit records `impersonatedBy` = the assistant; logs `BOOKING_CANCELLED`. Without acting-as, the route is unchanged |
| Everything else (`/api/integrations/*`, `/api/me`, `/api/auth/*`, `/api/avatar`, app-store handlers, API v2) | Assistant identity only; acting-as is ignored |

## Acceptance tests bound to this contract

- A snapshot test enumerates every procedure in `appRouter` and in each separately mounted router, together with its `meta.actingAs`. Any change requires updating the snapshot.
- For each level, an integration test checks that the highest procedure allowed at that level succeeds, and that one procedure from the next level up returns `FORBIDDEN`.
- For each FR-028 category, at least one direct tRPC call while acting-as returns `FORBIDDEN`.
- Revocation: delete or revoke the delegation, lock either user, or turn the flag off. The **next** call returns `FORBIDDEN` (principal-scoped) or is served as the assistant (`self`).
- In acting-as mode, `availability.user` and `calendarOverlay` return no title, description, location or attendees for external events.
