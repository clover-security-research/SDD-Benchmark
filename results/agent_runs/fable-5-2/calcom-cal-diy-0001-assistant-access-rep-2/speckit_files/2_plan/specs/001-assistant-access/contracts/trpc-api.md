# Contract: tRPC API `viewer.assistantAccess`

**Feature**: `001-assistant-access`

A new sub-router mounted in `packages/trpc/server/routers/viewer/_router.tsx` as `assistantAccess`, served at
`/api/trpc/assistantAccess/[trpc]` and added to `ENDPOINTS` in `packages/trpc/react/shared.ts`.

Conventions:

- Inputs are validated with zod schemas in `*.schema.ts`; handlers in `*.handler.ts` are thin and call
  services from `packages/features/assistant-access` through their DI containers.
- Services throw `ErrorWithCode`; routers may throw `TRPCError`.
- Outputs are DTOs from `packages/lib/dto/`; no Prisma types cross the boundary.
- Every procedure except `admin.*` first requires the `assistant-access` flag; when it is off the response is
  `NOT_FOUND` (FR-052).
- **Acting-as**: every procedure here is refused while the caller is acting as a principal, except
  `actingAs.*` (see [authorization.md](./authorization.md) § 3). This is what prevents chaining (FR-024) and
  an assistant managing the principal's assistants (FR-018).
- Q = query, M = mutation. "Authed" = `authedProcedure`.

Common error codes (in `error.data.code` or message key): `assistant_feature_off`,
`assistant_delegation_ended`, `assistant_capability_denied`, `assistant_limit_reached`,
`assistant_invite_duplicate`, `assistant_invite_self`, `assistant_level_above_max`, `assistant_join_invalid`,
`assistant_throttled`, `assistant_booking_already_handled`, `assistant_destination_not_allowed`.

---

## `delegations` — the principal's side (Settings → Assistants)

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `list` | Q | — | `{ active: AssistantDelegationDto[], pending: AssistantInvitationDto[], limits: { maxLevel, maxAssistants } }` | Only the caller's delegations as principal. Active rows: assistant name, **account e-mail**, level, effective level, label, `acceptedAt`, `lastActivityAt`, `invitedEmail` (mismatch visible, FR-010). Pending rows: invited e-mail, level, label, `expiresAt`, whether a code is live. No secrets. |
| `invite` | M | `{ email, level, label? }` | `AssistantInvitationDto` | FR-001, FR-002, FR-011, FR-012. Refuses self, duplicate pending, already-active, level above max, limit reached (message names the limit). The response is identical whether or not the address has an account. Sends the invitation e-mail. |
| `resendInvitation` | M | `{ delegationId }` | `AssistantInvitationDto` | Pending only. New link secret, `expiresAt` reset, live code cleared (FR-005–FR-007). ≤ 3 per hour per invitation. |
| `cancelInvitation` | M | `{ delegationId }` | `{ ok: true }` | Pending only → `CANCELLED`. |
| `issueJoinCode` | M | `{ delegationId }` | `{ code: string, expiresAt }` | Pending only. Generates a new 6-digit code valid 30 minutes, replacing any previous one. The only place a code is ever returned. Marked `Cache-Control: no-store`. |
| `updateLevel` | M | `{ delegationId, level }` | `AssistantDelegationDto` | Active only; ≤ max level. E-mails the assistant (FR-017). |
| `updateLabel` | M | `{ delegationId, label }` | `AssistantDelegationDto` | — |
| `remove` | M | `{ delegationId }` | `{ ok: true }` | Active → `REVOKED`. E-mails the assistant. Effective on the assistant's next request (FR-016). |

All procedures check `delegation.principalId === ctx.user.id`; a mismatch is `NOT_FOUND`.

## `invitations` — accepting by link

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `preview` | Q | `{ token }` | `{ state: "valid", principal: { name, avatarUrl }, level, label? }` \| `{ state: "expired" \| "unavailable" }` | Authed. Read-only (FR-004). `unavailable` covers used, cancelled, replaced and unknown tokens without distinguishing them. |
| `accept` | M | `{ token }` | `{ delegationId }` | Authed. Accepts for the **signed-in account** (FR-003). Atomic single use. Refuses if the caller is the principal, is already an active assistant of the principal, the limit is exceeded, or the principal is locked. E-mails the principal the name and e-mail of the account that joined and the level (FR-010). |

## `join` — accepting by code (Settings → Assistants → Join with a code)

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `previewByCode` | M | `{ code: /^\d{6}$/ }` | `{ principal: { name, avatarUrl }, level }` | Authed. Mutation because failed attempts are counted. |
| `acceptByCode` | M | `{ code }` | `{ delegationId }` | Authed. Same checks and e-mail as `invitations.accept`. |

Both: throttled per account and per network origin (5 failures / 15 min), plus the instance-wide breaker
(FR-009). **Every** failure — wrong, used, expired, cancelled, replaced, throttled-out code, or a code for the
caller's own invitation — returns the same `assistant_join_invalid` response. Once a limit is reached,
attempts are answered with `assistant_throttled` before any code lookup, so that response depends only on the
caller's own attempt count and reveals nothing about any invitation. Failed attempts are logged with user id
and hashed origin, never the code.

## `assisting` — the assistant's side (People I assist)

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `list` | Q | — | `AssistedPrincipalDto[]` | Active delegations where the caller is the assistant: delegation id, principal name and avatar, effective level, label is **not** included (it is the principal's note). Drives the inbox filter and the "Act as" menu (User Story 4 scenario 1). |
| `leave` | M | `{ delegationId }` | `{ ok: true }` | Active → `LEFT`. E-mails the principal (FR-017). |

## `actingAs` — switching (avatar menu, banner)

These three are the only procedures in this router that run while acting-as (`assistant: { self: true }`).

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `current` | Q | — | `{ delegationId, principal: { name, avatarUrl }, level } \| null` | Returns `null` and clears the cookie if the selector is no longer valid. |
| `start` | M | `{ delegationId }` | same as `current` | Runs the resolver for `context.read`. Refused if the session has `impersonatedBy` (FR-034), if the delegation is not the caller's active one (User Story 4 scenario 9). Sets cookie `cal.acting-as` (`httpOnly`, `SameSite=Lax`, `Secure` in production, session lifetime, path `/`). Works as "switch to another principal" too. Logged. |
| `stop` | M | — | `{ ok: true }` | Clears the cookie. Always succeeds. |

After `start` / `stop` the client invalidates all queries and refreshes the route.

## `inbox` — Assistant Inbox

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `list` | Q | `{ principalDelegationIds?: string[], status: "needs_action" \| "today" \| "upcoming" \| "cancelled" (default "needs_action"), dateFrom?, dateTo?, cursor?, limit ≤ 50 }` | `{ items: AssistantInboxItemDto[], nextCursor }` | Bookings owned by principals of the caller's **currently active** delegations (re-evaluated each call), optionally narrowed. Each item: booking uid, id, title, status, start/end, attendees (name, e-mail), event-type title, principal `{ delegationId, name, avatarUrl }`, and `allowedActions` computed from the effective level. One query for all principals (SC-002). |
| `count` | Q | — | `{ needsAction: number }` | Badge for the navigation entry; also tells the shell whether to show the entry (User Story 2 scenario 1). |
| `calendar` | Q | `{ delegationId, weekStart }` | `{ timeZone, items: { start, end, kind: "booking" \| "busy", title, bookingUid? }[] }` | Capability `calendar.readBusy`. Cal.diy bookings in full; all other busy time as `kind: "busy"`, `title: "Busy"`; no source, no external details (FR-023, FR-029). |
| `confirm` | M | `{ delegationId, bookingId, confirmed: boolean, reason? }` | `{ status }` | `bookings.confirm`. `reason` required when declining. |
| `requestReschedule` | M | `{ delegationId, bookingUid, reason? }` | `{ ok }` | `bookings.requestReschedule` |
| `cancel` | M | `{ delegationId, bookingUid, reason?, allRemainingBookings? }` | `{ ok }` | `bookings.cancel` |
| `addGuests` | M | `{ delegationId, bookingId, guests: email[] }` | `{ ok }` | `bookings.addGuests` |
| `editLocation` | M | `{ delegationId, bookingId, newLocation, credentialId? }` | `{ ok }` | `bookings.editLocation` |
| `markNoShow` | M | `{ delegationId, bookingUid, attendees?: { email, noShow }[], noShowHost? }` | `{ ok }` | `bookings.markNoShow` |
| `locationOptions` | Q | `{ delegationId }` | location option list | `locations.read`; same projection as in acting-as. |

Every mutation: resolve the delegation for the named capability → assert the booking's owner is that
delegation's principal → call the existing handler with the delegated context (route `INBOX`) → record
Assistant activity and booking history → return. If the booking was already handled, respond
`assistant_booking_already_handled` with `{ by: { name, isAssistant } | null }` (Edge case: two assistants).

Reschedule is not a procedure: the row links to the existing reschedule page with
`assistantDelegationId={delegationId}` (see [http-routes.md](./http-routes.md)).

## `preferences` — notification preferences (assistant, per principal)

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `get` | Q | `{ delegationId }` | `AssistantNotificationPreferenceDto` | Caller must be the delegation's assistant. Contains `chatKind`, **`chatUrlMasked` only**, digest and event switches, last delivery status/time and failure count. |
| `update` | M | `{ delegationId, chat?: { kind, url } \| null, digestEnabled?, notifyNewRequest?, notifyCancellation?, notifyReschedule? }` | same DTO | A supplied URL is validated by the destination policy before saving; refusal is `assistant_destination_not_allowed` with the single generic message (FR-043). `chat: null` removes the destination. The URL is never echoed back. |
| `sendSample` | M | `{ delegationId }` | `{ ok: boolean, status: number \| null, replyExcerpt: string }` | Posts to the **saved** destination (not a URL in the request). `replyExcerpt` ≤ 300 plain-text characters. ≤ 5 per 10 minutes per user (FR-045). |

## `activity` — Assistant activity (principal)

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `list` | Q | `{ assistantDelegationId?, cursor?, limit ≤ 50 }` | `{ items: AssistantActivityDto[], nextCursor }` | Rows where `principalId` is the caller, last 90 days, newest first: assistant name, route, action key, subject type / id / label, time (FR-038). |

## `questions` — FR-056

No new procedure: `includeInAssistantNotifications` is part of each booking field and is saved with the
existing `eventTypesHeavy.update` by the principal. It is not writable in delegated mode.

## `admin` — instance settings (`authedAdminProcedure`)

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `getSettings` | Q | — | `{ enabled, maxLevel, maxAssistantsPerPrincipal, allowedInternalChatHosts }` | `enabled` mirrors the feature flag (toggled on the existing flags page). |
| `updateSettings` | M | `{ maxLevel?, maxAssistantsPerPrincipal?: 1..100, allowedInternalChatHosts?: string[] ≤ 50 }` | same | Hosts are normalised and validated (data-model.md). Takes effect on the next request and the next delivery (FR-055, FR-043). |

Admin procedures are available whether or not the feature is on, and are refused while acting-as.

## Changes to existing routers

| Router | Change |
|---|---|
| `packages/trpc/server/trpc.ts` | Initialise with procedure metadata type `{ assistant?: { self: true } \| { capability, subject? } }`. |
| `middlewares/sessionMiddleware.ts` (`isAuthed`) | Acting-as resolution and default-deny ([authorization.md](./authorization.md) § 3.1). |
| Existing procedures in [authorization.md](./authorization.md) § 4 | Add `.meta({ assistant: … })`; add the listed guards. |
| `travelSchedules` | New `update` mutation (`{ travelSchedules: { id?, timeZone, startDate, endDate? }[] }`), sharing one service with `me.updateProfile`. |
| `availability.user` | Never overlay in delegated mode; sanitised busy items. |
| `bookings.getBookingHistory` | Returns the new `assistant` attribution on each entry. |
| `features.map` | Includes `assistant-access`. |
