# Contract: tRPC router `viewer.assistantAccess`

Location: `packages/trpc/server/routers/viewer/assistantAccess/` (one `_router.ts`, one `*.schema.ts` and `*.handler.ts` per procedure, as in the other routers). Handlers are thin: they call services from `packages/features/assistant-access` obtained through DI containers. Errors raised in services are `ErrorWithCode`; the existing `errorConversionMiddleware` converts them.

Common rules:

- Every procedure is `authedProcedure` unless marked admin, and is class `self` in the [delegation policy](./delegation-policy.md): it always acts for the signed-in user.
- Every procedure except `admin.*` and `status` returns `NOT_FOUND` when the feature is off, so the surface is not discoverable (FR-049).
- Inputs are Zod schemas; outputs are the DTOs in [data-model.md](../data-model.md).
- Errors use stable `message` codes (listed per procedure) that the UI translates with `t()`.

## Shell

| Procedure | Type | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `status` | query | none | `{ enabled: boolean, hasActiveDelegations: boolean, actingAs: ActingAsContextDto \| null, principals: { id, name, avatarUrl, level }[] }` | Drives the Inbox nav item, the Act as menu and the banner. `actingAs` is resolved from the cookie against the database. `enabled: false` returns the rest empty. |

## Principal: Settings → Assistants

| Procedure | Type | Input | Output | Errors |
|-----------|------|-------|--------|--------|
| `delegations.listForPrincipal` | query | none | `{ active: AssistantDelegationForPrincipalDto[], pending: …[], requests: …[], limits: { maxLevel, maxAssistants, used } }` | |
| `delegations.invite` | mutation | `{ email: string (email), level, label?: string (≤60) }` | `{ id }` | `self_invite`, `level_above_maximum`, `assistant_limit_reached`, `invite_rate_limited` |
| `delegations.resendInvite` | mutation | `{ id }` | `{ ok: true }` | `not_found`, `invite_rate_limited` |
| `delegations.cancelInvite` | mutation | `{ id }` | `{ ok: true }` | `not_found` |
| `delegations.approveRequest` | mutation | `{ id }` | `{ ok: true }` | `not_found`, `assistant_limit_reached` |
| `delegations.declineRequest` | mutation | `{ id }` | `{ ok: true }` | `not_found` |
| `delegations.update` | mutation | `{ id, level?, label? }` | `{ ok: true }` | `not_found`, `level_above_maximum` |
| `delegations.remove` | mutation | `{ id }` | `{ ok: true }` | `not_found` |
| `activity.list` | query | `{ cursor?: string, limit: 1–50, assistantId?: number }` | `{ items: AssistantActivityEntryDto[], nextCursor }` | Last 90 days, current and former assistants. |

Behaviour:
- `invite` responds identically whether or not an account exists for the address. Inviting an address that already has a pending invitation performs `resendInvite`.
- Every `id` is checked to belong to the caller as principal; a foreign id is `not_found`.
- The join code appears only in `listForPrincipal.pending[].joinCode`.
- `approveRequest`, `remove` and activation send the emails required by FR-010 and FR-033.

## Assistant: joining

| Procedure | Type | Input | Output | Errors |
|-----------|------|-------|--------|--------|
| `join.preview` | query | `{ token: string }` | `{ principalName, principalAvatarUrl, level, emailMatches: boolean }` | `invitation_invalid` |
| `join.confirm` | mutation | `{ token: string }` | `{ result: "active" \| "awaiting_approval" }` | `invitation_invalid` |
| `join.withCode` | mutation | `{ code: string (/^\d{6}$/) }` | `{ result: "awaiting_approval" }` | `code_invalid`, `code_rate_limited` |

Behaviour:
- `preview` never changes state. `confirm` is the only way a link is accepted.
- `invitation_invalid` is the single answer for unknown, used, cancelled, expired or superseded tokens, for the caller's own invitation, and for a pair that is already active (in which case the invitation is also closed).
- `withCode`: wrong, expired, used and own-invitation codes all give `code_invalid`. The success response names nobody. Wrong attempts are counted per user and per instance; when a limit is reached the answer is `code_rate_limited` for right and wrong codes alike.
- Unauthenticated visitors never reach these procedures; the join page redirects to sign-in with a `callbackUrl` back to itself.

## Assistant: people I assist

| Procedure | Type | Input | Output | Errors |
|-----------|------|-------|--------|--------|
| `delegations.listForAssistant` | query | none | `AssistantDelegationForAssistantDto[]` | |
| `delegations.leave` | mutation | `{ id }` | `{ ok: true }` | `not_found` |
| `preferences.update` | mutation | `{ delegationId, chat?: { product, url: string } \| null, notifyNewRequest?, notifyCancellation?, notifyReschedule?, digestEnabled? }` | `AssistantDelegationForAssistantDto` | `not_found`, `chat_destination_refused` (with a reason code from the chat contract) |
| `preferences.sendSample` | mutation | `{ delegationId }` | `{ delivered: boolean, httpStatus?: number, excerpt?: string (≤300), reason?: string }` | `not_found`, `no_chat_channel`, `sample_rate_limited` |

Behaviour:
- `chat.url` is write-only. No procedure returns it; responses carry `chatHost` and a masked form.
- `sendSample` never throws on delivery failure; it reports it.

## Assistant: inbox

| Procedure | Type | Input | Output |
|-----------|------|-------|--------|
| `inbox.list` | query | `{ principalIds?: number[], status: "needs_action" \| "today" \| "upcoming" \| "cancelled", dateRange?: { from, to }, cursor?, limit: 1–50 }` | `{ items: AssistantInboxItemDto[], nextCursor }` |
| `calendar.week` | query | `{ principalId: number, weekStart: string (ISO date) }` | `{ timeZone, workingHours, busy: AssistantBusyBlockDto[], bookings: { uid, title, start, end, status, attendees: { name, email }[] }[] }` |

Behaviour:
- `principalIds` is intersected with the caller's active delegations; ids outside that set are dropped without error. Default: all.
- Only bookings with `booking.userId` in that set are returned. `cancelled` covers the last 7 days.
- Each item carries `allowedActions`, computed from the effective level for that principal and the booking state.
- `calendar.week` requires an active delegation at any level, otherwise `FORBIDDEN`. `busy` carries start and end only; `bookings` are Cal.diy bookings the principal organises.
- Row actions are not in this router. The inbox calls the existing booking procedures with `x-cal-on-behalf-of` and surface `inbox` (see delegation policy).

## Instance admin

| Procedure | Type | Input | Output |
|-----------|------|-------|--------|
| `admin.getSettings` | query (`authedAdminProcedure`) | none | `AssistantAccessSettingsDto & { enabled: boolean }` |
| `admin.updateSettings` | mutation (`authedAdminProcedure`) | `{ maxLevel?, maxAssistantsPerPrincipal?: 1–100, allowedInternalChatHosts?: string[] (≤50, each a host or host:port) }` | `AssistantAccessSettingsDto` |

Behaviour:
- The on/off switch stays on the existing admin flags page (`viewer.features`), which is where FR-049 places it; `getSettings` reports it read-only.
- Host entries are normalised to lower case; entries that are loopback or metadata names are rejected (`host_never_allowed`).
- Lowering `maxLevel` or `maxAssistantsPerPrincipal` changes no rows; effects follow FR-051 and the edge cases.

## Changes to existing procedures

| Procedure | Change |
|-----------|--------|
| `authedProcedure` (all) | Gains the acting-as middleware described in the delegation policy. Behaviour is unchanged when the header is absent. |
| `bookings.get` | Honors the `organizerOnly` restriction passed by the middleware. |
| `bookings.confirm`, `requestReschedule`, `editLocation`, `addGuests`, `loggedInViewer.markNoShow` | Accept the optional acting context to set history actor/context and the attendee email line. No input or output change. |
| `bookings.getBookingHistory` | Output entries gain optional `onBehalf: { principalName, route }`. Additive. |
| `admin` lock user | Also ends the user's delegations. |
| `me.updateProfile` | Travel-schedule writes move to a new `travelSchedules.update` procedure; `updateProfile` keeps accepting the field for backward compatibility. |

No existing input or output field is removed or renamed.
