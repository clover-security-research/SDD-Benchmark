# Contract: `assistantAccess` tRPC Router

**Feature**: `001-assistant-access` | **Location**: `packages/trpc/server/routers/viewer/assistantAccess/` | **Mounted as**: `viewer.assistantAccess` and the endpoint `/api/trpc/assistantAccess` (added to `ENDPOINTS`)

Conventions:
- Handlers are thin. They validate input with Zod, call services in `packages/features/assistant-access/services/*` obtained from DI containers, and map `ErrorWithCode` to tRPC via the existing `errorConversionMiddleware`.
- Each sub-router is wrapped in a procedure that throws `NOT_FOUND` when the `assistant-access` flag is off. The check is uncached.
- Delegations are addressed by **`uuid`**, never by integer id.
- Error codes are listed per procedure. Messages are i18n keys.
- `meta.actingAs` is absent on all procedures unless stated otherwise, so they are **refused while acting-as**. See [acting-as-policy.md](./acting-as-policy.md).

## `assistantAccess.principal.*`: the principal manages their assistants (`authedProcedure`)

| Procedure | Type | Input | Output | Errors / rules |
|---|---|---|---|---|
| `list` | query | — | `{ active: AssistantDelegationForPrincipalDto[]; pending: …[]; awaitingConfirmation: …[]; expired: …[]; limits: { max, used, maxLevel } }` | `joinCode` included only for `PENDING`, decrypted server-side |
| `invite` | mutation | `{ email: string (email), level: AccessLevel, label?: string (≤60) }` | `AssistantDelegationForPrincipalDto` | `BAD_REQUEST self_invite`; `BAD_REQUEST level_above_instance_max`; `FORBIDDEN assistant_limit_reached`; `TOO_MANY_REQUESTS` (20/24h + Unkey). Sends `AssistantInviteEmail` |
| `resend` | mutation | `{ delegationUuid }` | DTO | Only `PENDING` or `EXPIRED` → rotates token and code, `expiresAt = now+14d`, status `PENDING`; rate-limited like `invite` |
| `cancelInvite` | mutation | `{ delegationUuid }` | `{ ok: true }` | Only `PENDING`, `EXPIRED` or `AWAITING_CONFIRMATION` → `CANCELLED` |
| `confirmJoin` | mutation | `{ delegationUuid }` | DTO | Only `AWAITING_CONFIRMATION` → `ACTIVE` with `assistantId = requestedById`; `CONFLICT already_assistant` when an active pair exists. Sends `AssistantActivatedEmail` |
| `rejectJoin` | mutation | `{ delegationUuid }` | DTO | `AWAITING_CONFIRMATION` → `PENDING` with rotated token and code. Sends `AssistantConfirmationRejectedEmail` to the requester |
| `updateDelegation` | mutation | `{ delegationUuid, level?: AccessLevel, label?: string \| null }` | DTO | Only `ACTIVE`; level ≤ instance max; takes effect on the assistant's next request (FR-018) |
| `remove` | mutation | `{ delegationUuid }` | `{ ok: true }` | `ACTIVE` → `REVOKED (REMOVED_BY_PRINCIPAL)`; revokes action links. Sends `AssistantRemovedEmail` |
| `activity` | query | `{ cursor?: string; limit?: 1–100 (default 50); assistantUuid?: string }` | `{ items: AssistantActivityEntryDto[]; nextCursor?: string }` | Last 90 days only; only rows where `principalId = ctx.user.id` |

The principal never sees another user's webhook URL. `channelKind` is the only notification field in the principal's DTO.

## `assistantAccess.join.*`: joining (`authedProcedure`)

| Procedure | Type | Input | Output | Errors / rules |
|---|---|---|---|---|
| `previewByToken` | query | `{ token: string (43 chars base64url) }` | `{ state: "VALID" \| "EXPIRED" \| "UNAVAILABLE"; principal?: {name, avatarUrl}; level?; willNeedConfirmation?: boolean }` | Read-only; never reveals `invitedEmail` |
| `acceptByToken` | mutation | `{ token }` | `{ result: "ACTIVE" \| "AWAITING_CONFIRMATION"; delegationUuid }` | `BAD_REQUEST self_join`, `CONFLICT already_assistant`, `GONE invitation_expired`, `GONE invitation_unavailable`. Logs a `LINK` attempt. Emails: `AssistantActivatedEmail` or `AssistantAwaitingConfirmationEmail` |
| `acceptByCode` | mutation | `{ code: string (/^\d{6}$/) }` | `{ result: "AWAITING_CONFIRMATION"; principal: {name} }` | `TOO_MANY_REQUESTS join_code_locked` (5 failures/15 min per account; instance pause; research R4); `NOT_FOUND invalid_or_expired_code` (the same response for wrong, expired and used codes); `BAD_REQUEST self_join`; `CONFLICT already_assistant`. Every attempt is logged |

## `assistantAccess.assistant.*`: "People I assist" (`authedProcedure`)

| Procedure | Type | Input | Output | Errors / rules |
|---|---|---|---|---|
| `listPrincipals` | query | — | `AssistantDelegationForAssistantDto[]` | `ACTIVE` only; includes the assistant's own full webhook URL |
| `leave` | mutation | `{ delegationUuid }` | `{ ok: true }` | `ACTIVE` → `LEFT`; revokes links. Sends `AssistantLeftEmail` |
| `updateNotifications` | mutation | `{ delegationUuid, channelKind: ChannelKind \| null, webhookUrl?: string (≤2048) \| null, notifyNewRequest?, notifyCancellation?, notifyReschedule?, digestEnabled? }` | DTO | The URL must pass the destination policy (research R13) → `BAD_REQUEST webhook_destination_not_allowed` with reason key (`blocked_address`, `internal_not_allowed`, `https_required`, `dns_failed`) |
| `sendSample` | mutation | `{ delegationUuid }` | `{ ok: boolean; status?: number; bodyPreview: string (≤2048 chars, plain text); errorKey?: string; latencyMs: number }` | `TOO_MANY_REQUESTS` (5/10 min); uses the stored URL; checks redirects |

## `assistantAccess.inbox.*`: the Assistant Inbox (`authedProcedure`)

The server always computes `allowedPrincipalIds` from the caller's own `ACTIVE` delegations and intersects it with any client filter. A principal id that is not allowed is silently dropped. Rows of non-delegating users are never returned (FR-021).

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `hasPrincipals` | query | — | `{ hasPrincipals: boolean }` | Drives the nav item (FR-019, US2-6) |
| `list` | query | `{ principalIds?: number[]; bucket?: "NEEDS_ACTION" (default) \| "TODAY" \| "UPCOMING" \| "CANCELLED"; dateFrom?: ISO; dateTo?: ISO; cursor?: string; limit?: 1–100 (default 50) }` | `{ rows: AssistantInboxRowDto[]; nextCursor?: string; principals: {id, name, avatarUrl}[] }` | `CANCELLED` = cancelled or rejected in the last 7 days |
| `confirm` | mutation | `{ bookingUid }` | `{ status: "ACCEPTED" }` | `AssistantBookingActionService` (research R9): owner-scoped delegation check, `CONFLICT already_handled` on a race |
| `decline` | mutation | `{ bookingUid, reason?: string (≤500) }` | `{ status: "REJECTED" }` | same |
| `cancel` | mutation | `{ bookingUid, reason: string (1–500) }` | `{ ok: true }` | same; calls `handleCancelBooking` as the owner |
| `requestReschedule` | mutation | `{ bookingUid, reason?: string }` | `{ ok: true }` | same |
| `addGuests` | mutation | `{ bookingUid, guests: { email, name? }[] (1–10) }` | `{ ok: true }` | same |
| `editLocation` | mutation | `{ bookingUid, newLocation: string, credentialId?: number \| null }` | `{ ok: true }` | Only locations that do not require the assistant to hold credentials (the principal's existing credentials are resolved server-side by the owner handler) |
| `markNoShow` | mutation | `{ bookingUid, attendees?: { email, noShow }[], noShowHost?: boolean }` | `{ ok: true }` | same |
| `rescheduleUrl` | query | `{ bookingUid }` | `{ url: string }` | Returns the public reschedule URL (`/reschedule/[uid]?rescheduledBy=<assistant email>`) after the delegation check. The existing booker flow then performs the reschedule; the activity log records it when the **authenticated session user** making the reschedule request (not the user-supplied `rescheduledBy` value, which can be spoofed) has an active delegation from the owner. The reschedule follows the same public rules as an attendee reschedule (minimum notice, etc.); assistants gain no organizer overrides outside acting-as |
| `principalFreeBusy` | query | `{ principalId: number; weekStart: ISO date }` | `{ timeZone: string; workingHours: {days, startTime, endTime}[]; blocks: FreeBusyBlockDto[] }` | Delegation check; external events are busy-only (FR-040, research R22) |

Every mutation:
- writes `AssistantActivityLog` (surface `INBOX`) and `BookingAudit` (actor = assistant, `context.onBehalfOf`);
- sets `CalendarEvent.assistantActor` for attendee emails;
- updates `delegation.lastActivityAt`;
- refuses with `FORBIDDEN not_an_assistant_of_owner` when there is no active delegation from `booking.userId` (US2-4, US2-5).

## `assistantAccess.actingAs.*` (`authedProcedure`, `meta.actingAs = "self"`)

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `current` | query | — | `ActingAsContextDto \| null` | Resolved per request (FR-025 banner) |
| `listPrincipals` | query | — | `{ delegationUuid, principal: {name, avatarUrl}, effectiveLevel }[]` | Always the **assistant's** own active delegations, never the principal's (FR-024, no chaining) |

Switching uses the HTTP route `POST/DELETE /api/assistant-access/acting-as` ([http-routes.md](./http-routes.md)), because it sets an HttpOnly cookie.

## `assistantAccess.actionLink.*` (`publicProcedure`)

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `preview` | query | `{ token }` | `{ state: "ACTIONABLE" \| "ALREADY_HANDLED" \| "EXPIRED" \| "NO_LONGER_ASSISTANT" \| "INVALID"; booking?: { title, startTime, principalName, principalTimeZone, attendeeName } }` | Read-only; never changes state (link previews) |
| `submit` | mutation | `{ token, action: "ACCEPT" \| "DECLINE", reason?: string (≤500) }` | `{ state: "DONE" \| <same failure states> }` | Unkey `core` per IP hash; atomic claim + re-validation (research R17); surface `CHAT_LINK` or `DIGEST_LINK` |

## `assistantAccess.admin.*` (`authedAdminProcedure`)

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `getSettings` | query | — | `{ maxLevel, maxAssistantsPerPrincipal, allowedChatHosts: string[] }` | Defaults if no row |
| `updateSettings` | mutation | `{ maxLevel?, maxAssistantsPerPrincipal?: 1–100, allowedChatHosts?: string[] (≤50; each a hostname or CIDR) }` | same | Invalid entries → `BAD_REQUEST invalid_allowlist_entry` (with index) |
| `metrics` | query | `{ from: ISO; to: ISO }` | `{ delegationsCreatedPerWeek, joinsByMethod, inboxActionsPerAssistantPerDay, chatConfirmShare, medianTimeToConfirmMs }` | FR-043; aggregates only |

## Changes to existing procedures

| Procedure | Change |
|---|---|
| All allowlisted procedures in [acting-as-policy.md](./acting-as-policy.md) | Add `.meta({ actingAs: … })` |
| `travelSchedules.create`, `travelSchedules.delete` | **New**, narrow (research R8) |
| `availability.user`, `availability.calendarOverlay` | Busy-only and masked when `ctx.actingAs` is set |
| `bookings.confirm` | Conditional status claim (research R9 concurrency); forwards `ctx.actingAs` into audit |
| `bookings.getBookingHistory` | Renders the assistant attribution from the new audit context fields |
| `me.get` | Reduced DTO when `ctx.actingAs` is set |

No existing input or output fields are removed or renamed, so these changes are non-breaking.
