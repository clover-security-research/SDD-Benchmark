# Contract: tRPC procedures

Routers live in `packages/trpc/server/routers/viewer/assistantAccess/` (`_router.tsx`, one `*.handler.ts` + `*.schema.ts` per procedure). Handlers delegate to services resolved from DI containers; errors use `ErrorWithCode`. Every procedure first asserts the `assistant-access` flag is on (otherwise `NOT_FOUND`). "Own session" means the procedure is **refused while acting as a principal** (policy `NEVER`).

## `viewer.assistantAccess.delegations` (principal side, own session only)

| Procedure | Input | Output | Rules |
|---|---|---|---|
| `invite` (mutation) | `{ email, accessLevel, label? }` | `{ id, joinCode, expiresAt }` | Level ≤ instance max; assistant limit; not own email. Sends invitation email. |
| `resend` (mutation) | `{ id }` | `{ joinCode, expiresAt }` | PENDING only. Rotates link and code. |
| `cancel` (mutation) | `{ id }` | `{ ok }` | PENDING only. |
| `list` (query) | — | `{ active[], pending[] }` — active: `{id, assistant:{name,email,avatar}, accessLevel, effectiveLevel, label, acceptedAt, lastActivityAt}`; pending: `{id, invitedEmail, accessLevel, label, joinCode, expiresAt}` | Never returns link tokens or chat URLs. |
| `updateLevel` (mutation) | `{ id, accessLevel }` | `{ ok }` | ≤ instance max. |
| `updateLabel` (mutation) | `{ id, label }` | `{ ok }` | |
| `remove` (mutation) | `{ id }` | `{ ok }` | Sets REVOKED, emails assistant. |
| `activity` (query) | `{ cursor?, limit≤50 }` | `{ items[{bookingUid, bookingTitle, action, assistantName, at}], nextCursor }` | Last 90 days. |

## `viewer.assistantAccess.membership` (assistant side, own session only)

| Procedure | Input | Output | Rules |
|---|---|---|---|
| `acceptByToken` (mutation) | `{ token }` | `{ delegationId, principalName, alreadyJoined }` | Rate-limited; generic error on any failure. |
| `acceptByCode` (mutation) | `{ code: /^\d{6}$/ }` | same | Rate-limited; generic error; lockout message only when throttled. |
| `listPrincipals` (query) | — | `[{delegationId, principal:{id,name,avatar}, effectiveLevel, label}]` | Drives "People I assist" and the Act-as menu. |
| `leave` (mutation) | `{ delegationId }` | `{ ok }` | Sets LEFT, emails principal. |
| `getNotificationPrefs` (query) | `{ delegationId }` | `{ chatKind, chatUrlHint, digestEnabled, notifyNewRequest, notifyCancellation, notifyReschedule }` | Never returns the URL. |
| `updateNotificationPrefs` (mutation) | `{ delegationId, chatKind?, chatUrl?, clearChatUrl?, digestEnabled, notify* }` | `{ ok }` | Only the assistant of that delegation. `chatUrl` validated (http/https, ≤ 2048, destination rules checked at save for clearly refused addresses). |
| `sendSample` (mutation) | `{ delegationId }` | `{ status: number \| null, body: string, error?: string }` | Inline send; body ≤ 2 KB; URL never echoed. |

## `viewer.assistantAccess.actingAs` (assistant, own session)

| Procedure | Input | Output |
|---|---|---|
| `switch` (mutation) | `{ delegationId }` | `{ ok }` — server verifies effective delegation, then client calls NextAuth `update({ actingAs: { principalId } })`. |
| `switchBack` (mutation) | — | `{ ok }` |

`current` is not a procedure: the session exposes `user.actingAs = { principal:{id,name,avatar}, level }` for the banner.

## `viewer.assistantAccess.inbox` (assistant, own session)

| Procedure | Input | Output |
|---|---|---|
| `list` | `{ principalIds?[], status: "needsAction"\|"upcoming"\|"today"\|"cancelled"\|"all", from?, to?, cursor?, limit≤50 }` | `{ rows[{bookingUid, principal, eventType, start, end, attendees, status, needsConfirmation}], nextCursor }`. Rows are limited to bookings of effective principals. Default filter: all principals, `needsAction`. |
| `confirm` | `{ bookingUid }` | `{ ok }` |
| `decline` | `{ bookingUid, reason? }` | `{ ok }` |
| `reschedule` | `{ bookingUid, start, timeZone }` | `{ ok }` |
| `requestReschedule` | `{ bookingUid, reason? }` | `{ ok }` |
| `cancel` | `{ bookingUid, reason? }` | `{ ok }` |
| `addGuests` | `{ bookingUid, guests[] }` | `{ ok }` |
| `changeLocation` | `{ bookingUid, location }` | `{ ok }` |
| `markNoShow` | `{ bookingUid, attendees[] }` | `{ ok }` |
| `principalBusyTimes` | `{ principalId, weekStart, timeZone }` | `{ busy: [{start, end}] }` — intervals only. |

All action procedures: resolve the booking's owner; if there is no effective delegation at ≥ `BOOKINGS`, respond `NOT_FOUND` (identical to a missing booking). Losing a concurrent race yields `CONFLICT` "already handled" with the current status.

## `viewer.assistantAccess.admin` (instance admin, own session)

| Procedure | Input | Output |
|---|---|---|
| `getSettings` | — | `{ maxAccessLevel, maxAssistantsPerPrincipal, allowInternalChatDestinations }` |
| `updateSettings` | same fields | `{ ok }` |

The flag itself is toggled via the existing Admin → Features flow.

## Acting-as policy table (enforced in middleware, default deny)

| Minimum level | Procedure groups |
|---|---|
| `BOOKINGS` | `viewer.bookings.*` (get, confirm, requestReschedule, addGuests, editLocation, find, history…), `loggedInViewer.markNoShow`, `viewer.me.get` (read-only, redacted), `viewer.slots.*` needed for reschedule |
| `AVAILABILITY` | `viewer.availability.*` (schedule, date override, troubleshooter), `viewer.holidays.*`, `viewer.travelSchedules.*`, `viewer.ooo.*` |
| `FULL` | `viewer.eventTypes.*` (create, update, hide, reorder via `eventTypeOrder`), selected-calendar conflict choices (`viewer.calendars.setDestination/selected` *selection only*) |
| `NEVER` | `viewer.assistantAccess.delegations/membership/actingAs/admin`, `viewer.auth.*` (password, 2FA, email), `viewer.apiKeys.*`, `viewer.webhook.*`, `viewer.credentials.*`, `viewer.apps.*`, calendar connect/disconnect, billing/payments, `viewer.admin.*`, account delete/lock, any impersonation |

A unit test enumerates the root router and fails on any procedure absent from this table.
