# Contract: Acting-As Access Policy

**Implements**: FR-020 – FR-028, FR-036, D2, D7 | **Research**: R1 – R6, R17, R20

This is the authoritative classification of what an assistant may reach **while acting as** a principal. It is enforced in three independent layers:

| Layer | Where | Knows the level? | Default |
|-------|-------|------------------|---------|
| L1 Edge gate | `apps/web/proxy.ts` | No (cookie presence only) | `/api/*`: **deny** unless listed in §3. App pages: **redirect** if under a private-app prefix and not listed in §2 |
| L2 tRPC middleware | `actingAsMiddleware` piped into `isAuthed` | Yes, fresh from DB per request (R3) | **deny** any authenticated procedure missing from §1 |
| L3 Page / route guard | `getActingAsAwareSession({ requiredLevel })` called in `page.tsx` and in the three HTTP routes in §3 | Yes, fresh from DB | Runs as the assistant (no overlay) unless the guard is called |

Levels: `B` = Bookings, `BA` = Bookings & availability, `F` = Full calendar management. A procedure marked `B` is allowed at `B`, `BA` and `F`. `self` runs with the **assistant's** identity. `deny` (or absence) is refused with `TRPCError FORBIDDEN`, message key `assistant_acting_as_forbidden`.

`publicProcedure` routes (for example `viewer.slots.*`, `viewer.i18n.get`, `features.*`, `viewer.public.*`) do not pass through `isAuthed`. They run with no user privileges, so they are outside this policy.

## 1. tRPC procedures (L2)

A unit test (`procedurePolicy.test.ts`) enumerates `appRouter._def.procedures`. It fails if any procedure built on `authedProcedure` (or a derivative) lacks an entry, or if an entry names a path that doesn't exist.

### Bookings level (`B`)

| Path | Notes |
|------|-------|
| `viewer.bookings.get` | Principal's bookings list |
| `viewer.bookings.getBookingDetails` | |
| `viewer.bookings.getBookingAttendees` | |
| `viewer.bookings.getBookingHistory` | |
| `viewer.bookings.confirm` | Confirm and decline (`confirmed: false`) |
| `viewer.bookings.requestReschedule` | |
| `viewer.bookings.editLocation` | |
| `viewer.bookings.addGuests` | |
| `viewer.loggedInViewerRouter.markNoShow` | |
| `viewer.me.get` | Needed by the shell. When `ctx.actingAs` is set the handler returns the result through `redactMeForActingAs()`, which removes security, identity-provider, secondary-email, API and billing fields |
| `viewer.me.bookingUnconfirmedCount` | Nav badge |
| `viewer.me.shouldVerifyEmail` | Shell |
| `viewer.me.getUserTopBanners` | Shell |
| `viewer.apps.locationOptions` | Change-location dialog |

### Bookings & availability level (`BA`)

| Path | Notes |
|------|-------|
| `viewer.availability.list` | |
| `viewer.availability.user` | Troubleshooter. Busy results go through `toBusyOnly()` when acting as (R17) |
| `viewer.availability.calendarOverlay` | Same `toBusyOnly()` mapping |
| `viewer.availability.schedule.get` / `.create` / `.update` / `.delete` / `.duplicate` / `.getScheduleByUserId` / `.getAllSchedulesByUserId` / `.getScheduleByEventSlug` / `.bulkUpdateToDefaultAvailability` | `ByUserId` variants are already restricted to `ctx.user` or team admins. Teams are out of scope (A15) |
| `viewer.ooo.outOfOfficeCreateOrUpdate` / `.outOfOfficeEntryDelete` / `.outOfOfficeEntriesList` / `.outOfOfficeReasonList` | |
| `viewer.holidays.getSupportedCountries` / `.getUserSettings` / `.updateSettings` / `.toggleHoliday` / `.checkConflicts` | |
| `viewer.travelSchedules.get` | |
| `viewer.travelSchedules.update` | **New** narrow procedure (create/replace/delete the user's travel schedules). Today travel schedules are edited through `viewer.me.updateProfile`, which is `deny`. `TravelScheduleModal` switches to this procedure for everyone, so there is one code path |

### Full calendar management level (`F`)

| Path | Notes |
|------|-------|
| `viewer.eventTypes.getByViewer` / `.getUserEventGroups` / `.getEventTypesFromGroup` / `.list` / `.getHashedLink` / `.getHashedLinks` | |
| `viewer.eventTypesHeavy.create` / `.update` / `.duplicate` | `update` covers edit and hide. The `update` handler refuses, when acting as, any input that changes `metadata.apps` credentials or webhook fields (FR-024: no app/credential changes) |
| `viewer.loggedInViewerRouter.eventTypeOrder` | Reorder |
| `viewer.calendars.connectedCalendars` | Read; credential `key` is never selected (already the case) |
| `viewer.calendars.setDestinationCalendar` | "Where new events are written" |
| `viewer.calendars.setDestinationReminder` | |
| `viewer.apps.integrations` / `.appById` | Read-only, needed by the event-type editor's Apps tab |

### Self (runs as the assistant)

| Path | Notes |
|------|-------|
| `viewer.assistantAccess.actingAs.current` | Banner state |
| `viewer.assistantAccess.actingAs.listTargets` | Assistant's own `ACTIVE` delegations, for "switch to another principal" (FR-020). Never the principal's delegations (FR-026) |

### Always denied (non-exhaustive; anything absent is denied)

`viewer.assistantAccess.*` (all others, including inbox, invitations, preferences and admin), `viewer.me.updateProfile`, `viewer.me.deleteMe`, `viewer.me.deleteMeWithoutPassword`, `viewer.me.myStats`, `viewer.me.platformMe`, `viewer.loggedInViewerRouter.addSecondaryEmail`, `.unlinkConnectedAccount`, `.connectAndJoin`, `.stripeCustomer`, `.addNotificationsSubscription`, `.removeNotificationsSubscription`, `viewer.auth.*` (password, 2FA, sessions), `viewer.apiKeys.*`, `viewer.webhook.*`, `viewer.oAuth.*`, `viewer.credentials.*`, `viewer.apps.toggle` / `.saveKeys` / `.updateAppCredentials` / `.setDefaultConferencingApp` / `.updateUserDefaultConferencingApp` / `.checkForGCal` / `.checkGlobalKeys` / `.queryForDependencies` / `.appCredentialsByType` / `.getUsersDefaultConferencingApp` / `.listLocal`, `viewer.eventTypes.delete` (not on the spec's Full list) / `.bulkEventFetch` / `.bulkUpdateToDefaultLocation` / `.getActiveOnOptions` / all host and team procedures, `viewer.bookings.reportBooking` / `.reportWrongAssignment` / `.hasWrongAssignmentReport` / `.getWrongAssignmentReports` / `.updateWrongAssignmentReportStatus`, `viewer.availability.listTeam`, `viewer.admin.*`, `viewer.users.*`, `viewer.deploymentSetup.*`, `viewer.googleWorkspace.*`, `viewer.calVideo.*`, `viewer.feedback.*`.

**Admin powers**: in addition to the policy, `isAdminMiddleware` and `isOrgAdminMiddleware` refuse when `ctx.actingAs` is set, even if the principal is an instance admin (FR-024, edge case).

**Mutation logging** (FR-056): every allowed `mutation` while acting as writes `assistant_access.acting_as.mutation` with `{ assistantId, principalId, delegationId, path, ok }`. Input values are not logged.

## 2. App pages (L1 + L3)

Private-app prefixes governed by L1: `/settings`, `/apps`, `/event-types`, `/availability`, `/bookings`, `/booking`, `/assistant-inbox`, `/workflows`, `/insights`, `/teams`, `/more`, `/getting-started`, `/onboarding`, `/upgrade`, `/refer`, `/enterprise`. A request under one of these prefixes that does not match a row below is redirected to `/bookings/upcoming?acting_as_blocked=1`. Other pages (public booking pages, `/reschedule/*`, `/video/*`, `/auth/*`) are not redirected. They never receive the principal overlay (L3 is not called there), so they run as the assistant.

| Page (App Router path) | Level | `page.tsx` guard |
|------------------------|-------|------------------|
| `/bookings/[status]` | B | `requiredLevel: "BOOKINGS"` |
| `/booking/[uid]` | B | `"BOOKINGS"` |
| `/availability` | BA | `"BOOKINGS_AND_AVAILABILITY"` |
| `/availability/[schedule]` | BA | same. On the default schedule, which already displays travel schedules, a "Manage travel schedules" button opens the existing `TravelScheduleModal`, now backed by `viewer.travelSchedules.update` |
| `/availability/troubleshoot` | BA | same. Busy-only (R17) |
| `/settings/my-account/out-of-office` | BA | same |
| `/settings/my-account/general` | **deny** | Profile page. It also holds the travel-schedule editor (`TravelScheduleModal` in `apps/web/modules/settings/my-account/general-view.tsx`). While acting as, travel schedules are edited from the default schedule's page instead (`/availability/[schedule]` row above) |
| `/event-types` | F | `"FULL_CALENDAR"` |
| `/event-types/[type]` | F | same |
| `/settings/my-account/calendars` | F | same. Connect/disconnect controls are hidden and their APIs denied (§3) |

The guard's failure behaviour: insufficient level → `redirect("/bookings/upcoming?acting_as_blocked=1")`. Delegation ended → clear cookie, `redirect("/bookings/upcoming?acting_as_ended={reason}")` (the assistant's own bookings).

**Navigation** (FR-025): the shell reads `viewer.assistantAccess.actingAs.current` and filters nav items to the pages above for the effective level. The **banner** (FR-021) is rendered by the shell on every page whenever `actingAs.current` is non-null.

## 3. HTTP routes (L1 + L3)

While the cookie is present, `/api/*` requests are refused with `403 {"error":"assistant_acting_as_forbidden"}` unless listed:

| Route | Level | Server behaviour |
|-------|-------|------------------|
| `/api/trpc/*` | n/a | Per-procedure policy (§1) |
| `/api/auth/session`, `/api/auth/csrf`, `/api/auth/providers` | n/a | Unchanged. They return the **assistant's** session |
| `/api/auth/signout` | n/a | Signing out also clears the acting-as cookie |
| `/api/assistant-access/acting-as` | n/a | Switch in, switch to another principal, switch back (see [http-routes.md](./http-routes.md)) |
| `/api/cancel` | B | Calls `getActingAsAwareSession({ requiredLevel: "BOOKINGS" })` instead of `getServerSession`. Attribution `mode: "acting_as"` |
| `/api/book/event`, `/api/book/recurring-event` | B | Same. Used by the host reschedule flow. Attribution `mode: "acting_as"` when the booking is a reschedule of the principal's booking |
| `/api/availability/calendar` | F | Selected-calendar toggles ("which calendars are checked for conflicts") |
| `/api/avatar/*`, `/api/logo`, `/api/csrf`, `/api/me` | n/a | Read-only; `/api/me` returns the assistant |

Everything else under `/api/*` (integrations install/callback, app credentials, webhooks, API keys, data export, `/api/user/*`, `/api/username`, admin, sync, etc.) is refused while acting as.

## 4. Acting-as lifecycle checks (L2/L3 shared resolver)

`ActingAsResolverService.resolve()` returns `ended` with these reasons. The cookie is cleared and the UI shows a translated message (`assistant_acting_as_ended_{reason}`):

| Reason | Condition |
|--------|-----------|
| `invalid_cookie` | Bad signature, unknown delegation, or `assistantUserId` ≠ session user |
| `flag_off` | `assistant-access` globally disabled |
| `revoked` / `left` / `expired` / `ended` | Delegation status is no longer `ACTIVE` |
| `account_locked` | Either user `locked = true` |
| `account_deleted` | Principal missing, or `assistantId` is `NULL` |

A downgrade is **not** an end. The new effective level applies on the next request. Pages and procedures above it are refused or redirected (US4 scenario 5).

## 5. Chaining (FR-026)

- `actingAs.switch` evaluates the **session user's** (assistant's) delegations only. It is `self`, so `ctx.user` is never the principal there.
- `viewer.assistantAccess.*` procedures other than `actingAs.current` and `actingAs.listTargets` are denied while acting as, so the principal's own "People I assist" and inbox can't be reached.
- The avatar-menu "Act as" entry is replaced by "Switch to…" (the assistant's own principals) while acting as.
