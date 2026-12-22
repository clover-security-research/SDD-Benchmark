# Contract: `viewer.assistantAccess` tRPC Router

**Location**: `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx`, mounted as `assistantAccess` in `packages/trpc/server/routers/viewer/_router.tsx`. Handlers live next to it as `*.handler.ts` / `*.schema.ts` (Zod), following the existing router layout. Handlers are thin: they call services from `packages/features/assistant-access/services/` obtained through DI containers.

**Common rules**

- Every procedure first checks the global `assistant-access` flag. When it is off, the procedure throws `NOT_FOUND` (FR-001).
- Services throw `ErrorWithCode`. `errorConversionMiddleware` maps it to tRPC codes. Messages are i18n keys (FR-057).
- Acting-as classification for each procedure is in [acting-as-policy.md](./acting-as-policy.md). Every procedure here is `deny` while acting as, except `actingAs.current` and `actingAs.listTargets` (`self`).
- Types below are written as TypeScript for readability. `Level` = `"BOOKINGS" | "BOOKINGS_AND_AVAILABILITY" | "FULL_CALENDAR"`. DTOs are defined in [data-model.md](../data-model.md#dtos-packageslibdto).
- Ids passed in from the client are **always** re-scoped on the server to the caller's own delegations. An id that does not belong to the caller produces `NOT_FOUND` (not `FORBIDDEN`), so callers can't probe for other users' delegations.

## Principal side: `principal.*`

| Procedure | Kind | Input | Output | Errors | FR |
|-----------|------|-------|--------|--------|----|
| `principal.list` | query | — | `{ delegations: AssistantDelegationForPrincipalDto[]; maxAssistants: number; maxLevel: Level; includeAttendeeDetailsInChat: boolean }` | — | FR-015 |
| `principal.invite` | mutation | `{ email: string (email, ≤254); level: Level; label?: string (≤64) }` | `AssistantDelegationForPrincipalDto` (pending, with `joinCode`, `expiresAt`) | `BAD_REQUEST assistant_invite_self`, `assistant_already_active`, `assistant_level_above_max`; `FORBIDDEN assistant_limit_reached` | FR-004–FR-007, US1 |
| `principal.resend` | mutation | `{ delegationId: number }` | same DTO, new code and expiry | `NOT_FOUND`; `BAD_REQUEST assistant_invitation_not_pending` | FR-006 |
| `principal.cancelInvitation` | mutation | `{ delegationId }` | `{ ok: true }` | `NOT_FOUND`; `BAD_REQUEST` if not pending/awaiting | FR-006 |
| `principal.approve` | mutation | `{ delegationId; requesterId: number }` | DTO (active) | `NOT_FOUND`; `CONFLICT assistant_request_changed` if `requesterId` no longer matches (guards against approving a different account than the one displayed); `BAD_REQUEST assistant_already_active` | FR-009, FR-010, D1 |
| `principal.reject` | mutation | `{ delegationId; requesterId }` | DTO (pending, new code) | as above | FR-010 |
| `principal.changeLevel` | mutation | `{ delegationId; level: Level }` | DTO | `NOT_FOUND`; `BAD_REQUEST assistant_level_above_max` | FR-016 |
| `principal.updateLabel` | mutation | `{ delegationId; label: string \| null }` | DTO | `NOT_FOUND` | FR-016 |
| `principal.remove` | mutation | `{ delegationId }` | `{ ok: true }` | `NOT_FOUND` | FR-016, FR-028, US4 |
| `principal.setChatPrivacy` | mutation | `{ includeAttendeeDetailsInChat: boolean }` | `{ includeAttendeeDetailsInChat }` | — | FR-046 |
| `principal.activity` | query | `{ cursor?: string; limit?: 1–50 (default 25) }` | `{ items: { id; bookingUid; bookingTitle; action; timestamp; assistant: { name; email }; mode: "inbox" \| "chat" \| "acting_as" }[]; nextCursor?: string }` | — | FR-054, US7 |

## Assistant side: `assistant.*`

| Procedure | Kind | Input | Output | Errors | FR |
|-----------|------|-------|--------|--------|----|
| `assistant.list` | query | — | `{ delegations: AssistantDelegationForAssistantDto[]; pendingRequests: { delegationId; principalName }[] }` ("Waiting for X to approve") | — | FR-017, US7 |
| `assistant.joinWithCode` | mutation | `{ code: string (regex ^\d{6}$) }` | `{ status: "awaiting_approval"; principalName: string }` | `BAD_REQUEST assistant_invitation_invalid` (generic, FR-012); `TOO_MANY_REQUESTS assistant_code_locked` with `retryAfterSeconds` | FR-009, FR-011, US2 |
| `assistant.leave` | mutation | `{ delegationId }` | `{ ok: true }` | `NOT_FOUND` | FR-017, US4 |
| `assistant.updatePreferences` | mutation | `{ delegationId; channel: { kind: ChannelKind; webhookUrl: string (url, ≤2048) } \| null; digestEnabled: boolean; notifyOn: { request: boolean; cancel: boolean; reschedule: boolean } }` | `AssistantDelegationForAssistantDto` | `NOT_FOUND`; `BAD_REQUEST assistant_destination_not_allowed` ("This destination is not allowed on this instance — ask your administrator") | FR-037, FR-040–FR-042, US6 |
| `assistant.sendSample` | mutation | `{ delegationId }` (uses the saved channel) | `{ ok: boolean; httpStatus?: number; bodyExcerpt?: string (≤2048 bytes, plain text); error?: "destination_not_allowed" \| "timeout" \| "redirect_limit" \| "connection_failed" }` | `NOT_FOUND`; `TOO_MANY_REQUESTS` (10 per 10 min per user) | FR-043, US6 |

Note on `joinWithCode`: the principal name is returned only **after** a valid code has bound the invitation to the caller. An invalid code reveals nothing (FR-012).

Invitation **link** acceptance is not a tRPC call. It is the invite page plus a server action, see [http-routes.md](./http-routes.md).

## Inbox: `inbox.*` (runs as the assistant; R5, R18)

| Procedure | Kind | Input | Output | Errors | FR |
|-----------|------|-------|--------|--------|----|
| `inbox.list` | query | `{ principalIds?: number[]; filter: "needs_action" \| "today" \| "upcoming" \| "cancelled_recent" \| "all" (default "needs_action"); dateFrom?: ISO; dateTo?: ISO; cursor?: string; limit?: 1–50 (25) }` | `{ items: AssistantInboxRowDto[]; nextCursor?: string; principals: { id; name; avatarUrl }[] }` | `NOT_FOUND` when the caller has no active delegation (FR-029) | FR-029, FR-030, US3 |
| `inbox.confirm` | mutation | `{ bookingId: number; recurringEventId?: string }` | confirm-handler result | `FORBIDDEN assistant_booking_not_delegated`; `CONFLICT assistant_booking_already_handled` with `{ by: string; at: ISO }` | FR-031–FR-033 |
| `inbox.decline` | mutation | `{ bookingId; reason?: string (≤500); recurringEventId? }` | same | same | same |
| `inbox.cancel` | mutation | `{ bookingId; reason: string (1–500) }` | `{ ok: true }` | same | same |
| `inbox.requestReschedule` | mutation | `{ bookingId; reason?: string }` | `{ ok: true }` | same | same |
| `inbox.addGuests` | mutation | `{ bookingId; guests: { email; name? }[] (1–10) }` | `{ ok: true }` | same | same |
| `inbox.editLocation` | mutation | `{ bookingId; newLocation: string; credentialId?: number \| null }` | `{ ok: true }` | same. `credentialId` must belong to the **principal** | same |
| `inbox.markNoShow` | mutation | `{ bookingUid: string; attendees?: { email; noShow }[]; noShowHost?: boolean }` | existing markNoShow result | same | same |
| `inbox.rescheduleUrl` | query | `{ bookingId }` | `{ url: string }`: `/reschedule/{uid}?rescheduledBy={assistantEmail}&allowRescheduleForCancelledBooking=false` | same | FR-032 |

Each mutation: (1) `AssistantBookingScopeService.assertCanAct({ assistantId: ctx.user.id, bookingId, action })`; (2) load the principal's session-shaped user with the same select as `getUserSession`; (3) call the **existing** handler (`confirmHandler`, `requestRescheduleHandler`, `addGuestsHandler`, `editLocationHandler`, cancel service, `handleMarkNoShow`) with `ctx.user = principal` and `assistantAction = { mode: "inbox", ... }`; (4) update `lastActivityAt`. Booking-history and "on behalf of" behaviour come from the `assistantAction` parameter (R7, R8).

## Calendar tab: `calendar.week`

| Procedure | Kind | Input | Output | Errors | FR |
|-----------|------|-------|--------|--------|----|
| `calendar.week` | query | `{ principalId: number; weekStart: ISO date }` | `AssistantBusyWeekDto` | `NOT_FOUND` if no active delegation to the caller | FR-035, US8, SC-011 |

Contract invariant (tested): the serialized output contains no key named `title`, `description`, `location`, `attendees` or `source` inside `busy[]`.

## Chat action: `chatAction.*`

| Procedure | Kind | Input | Output | Errors | FR |
|-----------|------|-------|--------|--------|----|
| `chatAction.perform` | mutation | `{ token: string; decision: "confirm" \| "decline"; reason?: string (≤500) }` | `{ ok: true }` | `NOT_FOUND assistant_link_invalid` (expired, used, delegation ended, unknown); `FORBIDDEN assistant_booking_not_delegated`; `CONFLICT assistant_booking_already_handled { by, at }` | FR-047–FR-050, US6 |

`decision` must equal the link's action (`ACCEPT` → `confirm`, `DECLINE` → `decline`). Otherwise the call fails with `BAD_REQUEST`. Each link does exactly one thing (FR-049). The token is never logged.

## Acting-as: `actingAs.*`

| Procedure | Kind | Input | Output | Policy |
|-----------|------|-------|--------|--------|
| `actingAs.current` | query | — | `ActingAsStateDto \| null` (with `endedReason?` when the cookie was just invalidated) | `self` |
| `actingAs.listTargets` | query | — | `{ delegationId; principal: { id; name; avatarUrl }; level }[]` (the session user's own `ACTIVE` delegations) | `self` |

Switching in, switching between principals and switching back are **HTTP** calls, because they set an httpOnly cookie ([http-routes.md](./http-routes.md)).

## Admin: `admin.*` (built on `authedAdminProcedure`)

| Procedure | Kind | Input | Output | Errors | FR |
|-----------|------|-------|--------|--------|----|
| `admin.getSettings` | query | — | `AssistantAccessInstanceSettingsDto` | `UNAUTHORIZED` | FR-003 |
| `admin.updateSettings` | mutation | `{ maxLevel: Level; maxAssistantsPerPrincipal: 1–100; allowedHostnames: string[] (≤100); allowedCidrs: string[] (≤100) }` | `{ settings; delegationsLowered: number }` | `BAD_REQUEST assistant_admin_cidr_invalid`, `assistant_admin_cidr_forbidden_range` (loopback, link-local, unspecified, public) | FR-003, FR-041, A11 |

`authedAdminProcedure` additionally refuses when `ctx.actingAs` is set (see policy §1).

## Changes to existing procedures

| Procedure | Change |
|-----------|--------|
| `viewer.travelSchedules.update` | **New**: `{ schedules: { id?: number; timeZone; startDate; endDate? }[] }`. Replaces the user's travel schedules. Same validation as the travel-schedule part of `me.updateProfile`, which keeps working for the user's own profile page |
| `viewer.me.get` | When `ctx.actingAs` is set, output passes through `redactMeForActingAs()` |
| `viewer.availability.user`, `viewer.availability.calendarOverlay` | When `ctx.actingAs` is set, busy entries are mapped by `toBusyOnly()` |
| `viewer.eventTypesHeavy.update` | When `ctx.actingAs` is set, refuses changes to app/credential and webhook-related fields |
| `viewer.bookings.confirm` / `requestReschedule` / `editLocation` / `addGuests`, `viewer.loggedInViewerRouter.markNoShow` | When `ctx.actingAs` is set, pass `assistantAction = { mode: "acting_as", ... }` to the handler (R7) |
| `viewer.bookings.getBookingHistory` | Allows the booking owner to read assistant-attributed entries for non-organization bookings (R7) |
