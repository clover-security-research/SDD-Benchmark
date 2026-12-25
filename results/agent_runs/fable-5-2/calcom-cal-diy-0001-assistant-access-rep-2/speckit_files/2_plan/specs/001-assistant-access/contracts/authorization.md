# Contract: Authorisation for delegated access

**Feature**: `001-assistant-access` | Requirements: FR-016, FR-018–FR-024, FR-033, FR-034, FR-055

This contract defines what an assistant can do for a principal, and how every server entry point decides it.
It is the reference for the allow-list test described at the end.

## 1. The decision

Every delegated request is decided by `DelegationAccessService.resolve()` from current database state:

```text
resolve({ sessionUserId, delegationId | principalId, capability, route })
  → { principal, assistant, delegationId, effectiveLevel, route }      // "delegated context"
  | refusal: feature_off | delegation_ended | capability_denied
```

Conditions, all required:

1. Feature flag `assistant-access` is enabled.
2. The session is a normal sign-in (no `impersonatedBy`).
3. The delegation exists, is `ACTIVE`, and `assistantId === sessionUserId`.
4. Principal and assistant both exist and are not locked. (A locked party ends the delegation.)
5. `capability ∈ CAPABILITIES[min(delegation.level, settings.maxLevel)]`.

No result is cached across requests. The delegated context is never derived from the JWT, the session object
or the acting-as cookie alone.

Refusals are indistinguishable from "not your resource" for callers with no relationship to the principal
(FR-020, User Story 2 scenario 6): `FORBIDDEN` / HTTP 403 with a stable `code` and no detail about the
principal.

| Code | Meaning | Client behaviour |
|---|---|---|
| `assistant_feature_off` | Flag is off | Leave delegated UI; show own account |
| `assistant_delegation_ended` | Revoked, left, locked, deleted, or not the caller's | Clear acting-as; remove principal from lists |
| `assistant_capability_denied` | Not in the effective level, or procedure not assigned to any level | In acting-as: redirect to `/bookings/upcoming` |

## 2. Capabilities and levels

A level is a fixed set of capabilities. Anything not listed is refused (FR-021).

| Capability | Bookings | Bookings & availability | Full |
|---|:-:|:-:|:-:|
| `context.read` (who am I acting as; principal's display name, username, time zone, time format, week start) | ✓ | ✓ | ✓ |
| `bookings.read` | ✓ | ✓ | ✓ |
| `bookings.confirm` (confirm and decline) | ✓ | ✓ | ✓ |
| `bookings.reschedule` | ✓ | ✓ | ✓ |
| `bookings.requestReschedule` | ✓ | ✓ | ✓ |
| `bookings.cancel` | ✓ | ✓ | ✓ |
| `bookings.addGuests` | ✓ | ✓ | ✓ |
| `bookings.editLocation` | ✓ | ✓ | ✓ |
| `bookings.markNoShow` | ✓ | ✓ | ✓ |
| `locations.read` (location options offered when changing a location) | ✓ | ✓ | ✓ |
| `calendar.readBusy` (week view; external time as "Busy" only) | ✓ | ✓ | ✓ |
| `availability.read` | | ✓ | ✓ |
| `availability.write` (schedules, date overrides) | | ✓ | ✓ |
| `ooo.read`, `ooo.write` | | ✓ | ✓ |
| `holidays.read`, `holidays.write` | | ✓ | ✓ |
| `travelSchedules.read`, `travelSchedules.write` | | ✓ | ✓ |
| `eventTypes.read` | | | ✓ |
| `eventTypes.write` (create, edit, hide, reorder) | | | ✓ |
| `calendars.read` (connected calendars: names and selection state) | | | ✓ |
| `calendars.selectedCalendars.write` (which calendars are checked for conflicts) | | | ✓ |

**Never available at any level** (FR-018, FR-022, FR-024): password, two-factor, sign-in methods, e-mail
address, profile, API keys, webhooks, OAuth clients, connecting / disconnecting / configuring apps and their
credentials, destination calendar, payment settings, account deletion, the principal's assistants and
invitations, the principal's own Assistant Inbox and "People I assist", every instance-administration
procedure, deleting or duplicating event types, reporting bookings.

## 3. Entry points

### 3.1 Acting-as mode (cookie selector)

Applies to every tRPC procedure built on `isAuthed` when the `cal.acting-as` cookie is present.

| Procedure metadata | Behaviour |
|---|---|
| none | Refused: `assistant_capability_denied`. |
| `assistant: { self: true }` | Runs as the signed-in assistant, as if not acting-as. |
| `assistant: { capability, subject? }` | `resolve()` with that capability. On success `ctx.user` = principal (role `USER`), `ctx.delegation` = delegated context with route `ACTING_AS`. Mutations are recorded to Assistant activity using `subject`. |

Public procedures are unaffected. If the cookie is present but `resolve()` refuses with
`assistant_delegation_ended` or `assistant_feature_off`, the response also clears the cookie.

### 3.2 Explicit delegation (inbox)

`viewer.assistantAccess.inbox.*` procedures take `delegationId` in their input and call `resolve()` with the
capability of the action and route `INBOX`. They are `self` procedures with respect to § 3.1, and are
**refused** while acting-as (the inbox belongs to the assistant's own account; FR-024).

### 3.3 Signed link (chat and digest)

`POST /api/assistant-access/booking-action` verifies the token signature, then calls `resolve()` for the
token's delegation with `bookings.confirm`, **without a session** (condition 3 uses the delegation's own
assistant), route `CHAT` or `DIGEST`. See [http-routes.md](./http-routes.md).

### 3.4 REST routes that understand delegation

| Route | Capability | Delegation selected by |
|---|---|---|
| `GET /api/availability/calendar` | `calendars.read` | acting-as cookie |
| `POST`, `DELETE /api/availability/calendar` | `calendars.selectedCalendars.write` | acting-as cookie |
| `POST`, `DELETE /api/cancel` | `bookings.cancel` | acting-as cookie, or `assistantDelegationId` in the body |
| `POST /api/book/event` with `rescheduleUid` | `bookings.reschedule` | acting-as cookie, or `assistantDelegationId` in the body |

Every other non-tRPC route continues to use the assistant's own session and therefore acts on the assistant's
own account.

## 4. Existing procedures assigned to capabilities

Procedures not in this table carry no metadata and are refused in acting-as mode. "Guard" is an additional
check applied only in delegated mode.

### Bookings level

| Procedure | Capability | Guard |
|---|---|---|
| `me.get` | `context.read` | Response is a fixed projection: id, username, name, avatar, time zone, time format, week start, default schedule id, plus `actingAs { delegationId, level, assistant { name } }`. No e-mail verification, identity-provider, two-factor, secondary-e-mail or metadata fields; role reported as `USER`. |
| `me.bookingUnconfirmedCount` | `bookings.read` | Owned bookings only. |
| `bookings.get` | `bookings.read` | Scope forced to bookings with `userId = principal`; `userIds` and `teamIds` filters refused. |
| `bookings.getBookingDetails`, `bookings.getBookingAttendees`, `bookings.getBookingHistory` | `bookings.read` | Booking must be owned by the principal. |
| `bookings.confirm` | `bookings.confirm` | Booking owned by the principal. First action wins: if the booking is no longer pending, respond "already handled" naming who handled it when known. |
| `bookings.requestReschedule` | `bookings.requestReschedule` | Booking owned by the principal. |
| `bookings.addGuests` | `bookings.addGuests` | Booking owned by the principal. |
| `bookings.editLocation` | `bookings.editLocation` | Booking owned by the principal. |
| `loggedInViewerRouter.markNoShow` | `bookings.markNoShow` | Booking owned by the principal — applied to **both** the attendee and host branches. |
| `apps.locationOptions`, `apps.getUsersDefaultConferencingApp` | `locations.read` | Response reduced to label, type and icon; credential ids are kept only where the existing location input requires them and are never accompanied by credential data. |

### Bookings & availability level adds

| Procedure | Capability | Guard |
|---|---|---|
| `availability.list`, `availability.schedule.get`, `…getScheduleByUserId`, `…getAllSchedulesByUserId` | `availability.read` | A `userId` input, if given, must equal the principal. |
| `availability.user` | `availability.read` | `username` must be the principal's. Overlay mode is never used. Each busy item is rebuilt: Cal.diy bookings keep their title; everything else becomes `{ start, end, title: "Busy" }` with no `source` (FR-023). |
| `availability.schedule.create`, `update`, `delete`, `duplicate` | `availability.write` | `create` with an `eventTypeId` additionally needs `eventTypes.write`. |
| `ooo.outOfOfficeEntriesList`, `ooo.outOfOfficeReasonList` | `ooo.read` | `fetchTeamMembersEntries` refused. |
| `ooo.outOfOfficeCreateOrUpdate`, `ooo.outOfOfficeEntryDelete` | `ooo.write` | `forUserId`, `userId` and `toTeamUserId` inputs refused. |
| `holidays.getSupportedCountries`, `getUserSettings`, `checkConflicts` | `holidays.read` | — |
| `holidays.updateSettings`, `toggleHoliday` | `holidays.write` | — |
| `travelSchedules.get` | `travelSchedules.read` | — |
| `travelSchedules.update` (**new** — extracted from `me.updateProfile`) | `travelSchedules.write` | — |

### Full calendar management adds

| Procedure | Capability | Guard |
|---|---|---|
| `eventTypes.getByViewer`, `getUserEventGroups`, `getEventTypesFromGroup`, `list`, `get`, `bulkEventFetch`, `availability.schedule.getScheduleByEventSlug` | `eventTypes.read` | Team / group filters refused; event type must be owned by the principal. |
| `eventTypesHeavy.create` | `eventTypes.write` | `teamId` and scheduling-type (team) inputs refused. |
| `eventTypesHeavy.update` | `eventTypes.write` | Input restricted to the field allow-list in § 5. `scheduleId`, `restrictionScheduleId` and `instantMeetingScheduleId` must reference a schedule owned by the principal. |
| `loggedInViewerRouter.eventTypeOrder` | `eventTypes.write` | Every id must be an event type owned by the principal. |
| `availability.schedule.bulkUpdateToDefaultAvailability` | `eventTypes.write` | `selectedDefaultScheduleId` must be owned by the principal. |
| `calendars.connectedCalendars`, `apps.integrations` | `calendars.read` | `apps.integrations` only with `variant: "calendar"`. Responses reduced to integration title and logo, calendar name, external id, read-only flag, selection state and the credential id needed by the toggle. No error details, no account tokens. |

### Explicitly not assigned (examples reviewers should expect to stay refused)

`me.updateProfile`, `me.deleteMe*`, `me.getUserTopBanners`, `auth.*`, `apiKeys.*`, `webhook.*`, `oAuth.*`,
`credentials.*`, `apps.*` other than the three above, `calendars.setDestinationCalendar`,
`calendars.setDestinationReminder`, `availability.calendarOverlay`, `availability.listTeam`,
`eventTypes.delete`, `eventTypesHeavy.duplicate`, `eventTypes.getHashedLink(s)`,
`eventTypes.bulkUpdateToDefaultLocation`, all host/assignment procedures, `bookings.reportBooking`,
`bookings.*WrongAssignment*`, `loggedInViewerRouter.unlinkConnectedAccount`, `…addSecondaryEmail`,
`…connectAndJoin`, `…stripeCustomer`, `…add/removeNotificationsSubscription`, `googleWorkspace.*`,
`calVideo.*`, `feedback.*`, `admin.*`, `users.*`, `deploymentSetup.*`, and all of `assistantAccess.*` except
`actingAs.*`.

## 5. Event-type fields writable by an assistant (Full level)

`eventTypesHeavy.update` in delegated mode accepts only these input keys; any other key present in the input
is refused with `assistant_capability_denied` (not silently dropped).

- **Basics**: `id`, `title`, `slug`, `description`, `length`, `hidden`, `position`, `locations`, `eventName`,
  `eventTypeColor`, `interfaceLanguage`
- **Availability and limits**: `scheduleId`, `schedule`, `restrictionScheduleId`, `timeZone`,
  `lockTimeZoneToggleOnBookingPage`, `lockedTimeZone`, `useBookerTimezone`, `minimumBookingNotice`,
  `beforeEventBuffer`, `afterEventBuffer`, `slotInterval`, `offsetStart`, `onlyShowFirstAvailableSlot`,
  `showOptimizedSlots`, `periodType`, `periodStartDate`, `periodEndDate`, `periodDays`,
  `periodCountCalendarDays`, `bookingLimits`, `durationLimits`, `maxActiveBookingsPerBooker`,
  `maxActiveBookingPerBookerOfferReschedule`
- **Booking behaviour**: `requiresConfirmation`, `requiresConfirmationWillBlockSlot`,
  `requiresConfirmationForFreeEmail`, `requiresBookerEmailVerification`, `bookingRequiresAuthentication`,
  `disableGuests`, `hideCalendarNotes`, `hideCalendarEventDetails`, `hideOrganizerEmail`, `recurringEvent`,
  `seatsPerTimeSlot`, `seatsShowAttendees`, `seatsShowAvailabilityCount`, `disableCancelling`,
  `disableRescheduling`, `requiresCancellationReason`, `minimumRescheduleNotice`,
  `allowReschedulingCancelledBookings`, `allowReschedulingPastBookings`, `successRedirectUrl`,
  `forwardParamsSuccessRedirect`, `useEventLevelSelectedCalendars`
- **Booking questions**: `bookingFields` — with `includeInAssistantNotifications` on each field forced to its
  currently stored value (new fields: `false`)
- **Metadata**: `metadata` limited to the keys `multipleDuration`, `bookerLayouts`,
  `requiresConfirmationThreshold`; all other stored metadata keys (notably `apps`) are preserved unchanged

Not writable: `userId`, `profileId`, `teamId`, `parentId`, `schedulingType`, `users`, `hosts`, `hostGroups`,
`children`, all round-robin and assignment fields, `price`, `currency`, `metadata.apps` and other metadata
keys, `destinationCalendar`, `useEventTypeDestinationCalendarEmail`, `secondaryEmailId`, `customReplyToEmail`,
`multiplePrivateLinks`, `calVideoSettings`, `customInputs`, instant-meeting fields, translation toggles,
`createdAt`, `updatedAt`.

A location referencing a conferencing credential must reference one of the principal's existing credentials.

## 6. Navigation rules while acting-as (FR-033)

These are presentation rules; §§ 1–5 are the enforcement.

| Effective level | Paths available |
|---|---|
| Bookings | `/bookings/*`, `/booking/[uid]`, `/booking/[uid]/logs`, `/reschedule/[uid]` |
| Bookings & availability | above + `/availability`, `/availability/[schedule]`, `/availability/troubleshoot`, `/settings/my-account/out-of-office` |
| Full | above + `/event-types`, `/event-types/[type]` (Apps and Webhooks tabs hidden), `/settings/my-account/calendars` |

Any other authenticated path redirects to `/bookings/upcoming`. `/settings/my-account/assistants` is never
available. The banner "Acting as {principal} · {level} · Switch back" is rendered on every page from
`me.get`'s `actingAs` descriptor.

## 7. Tests that hold this contract

- **Allow-list snapshot**: enumerate every procedure of the app router with its metadata; the list of
  procedures carrying `assistant` metadata, with their capabilities, must equal a checked-in list. Adding a
  procedure to delegated mode is therefore always an explicit, reviewed change (FR-021).
- **Default deny**: for each un-annotated authed procedure, a call with a valid acting-as selector is refused
  before the handler runs.
- **Level matrix**: for each capability × level, `resolve()` grants or refuses per § 2, including with
  `settings.maxLevel` below the delegation's level.
- **Immediacy**: after revoke / level change / lock / flag off, the next call by each route (§ 3.1–3.4) is
  refused with no intervening sign-in.
- **Isolation**: an assistant of principal A is refused on principal B's booking, schedule and event type by
  every route.
- **Privacy**: `availability.user` and the inbox calendar query never return an external title or source for
  any level.
- **No chaining / no escalation**: acting as an administrator principal exposes no admin procedure; acting-as
  cannot reach `assistantAccess.*`.
