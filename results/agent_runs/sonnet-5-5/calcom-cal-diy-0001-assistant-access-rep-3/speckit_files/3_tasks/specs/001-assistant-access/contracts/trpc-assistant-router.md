# Contract: tRPC `viewer.assistant.*` and admin settings

All procedures use `authedProcedure` (admin ones use `authedAdminProcedure`). All of them first call `assertFeatureEnabled()`, and a disabled feature returns `FORBIDDEN` / "Assistant Access is not enabled". Errors are `ErrorWithCode` in services and are converted by `errorConversionMiddleware`. Inputs are Zod schemas, and outputs are DTOs (never Prisma rows).

Levels: `BOOKINGS | BOOKINGS_AVAILABILITY | FULL`.

## Access context

| Context | Allowed procedures |
|---|---|
| Signed in, **not** acting-as | All of the below, except where the table says "principal only" or "assistant only" |
| **Acting-as** (any level) | **None** of `viewer.assistant.*` except `actingAs.current` and `actingAs.stop` (FR-022, FR-023) |

## Principal side

| Procedure | Kind | Input | Output | Rules |
|---|---|---|---|---|
| `invitations.create` | mutation | `{ email, level, label? }` | `PendingInvitationDto` (`id`, `invitedEmail`, `level`, `label`, `joinCode`, `expiresAt`) | Level ≤ instance max. Count of PENDING+ACTIVE < max. ≤ 20 invites per 24 h. Sends the invite email. |
| `invitations.resend` | mutation | `{ id }` | `PendingInvitationDto` | Must be the principal's own `PENDING` row. Rotates token and code, resets `expiresAt`, and sends the email. |
| `invitations.cancel` | mutation | `{ id }` | `{ ok: true }` | Own `PENDING` row. Becomes `CANCELLED`. |
| `delegations.listForPrincipal` | query | none | `{ active: ActiveAssistantDto[], pending: PendingInvitationDto[] }` | `ActiveAssistantDto`: assistant name and email, effective and granted level, label, `since`, `lastActivityAt`, `chat: { enabled, kind }` (**no URL**). |
| `delegations.update` | mutation | `{ id, level?, label? }` | `ActiveAssistantDto` | Own row. Level ≤ instance max. Takes effect on the assistant's next request. |
| `delegations.remove` | mutation | `{ id }` | `{ ok: true }` | Own `ACTIVE` row. `REVOKED`, secrets nulled, outbox cancelled, "removed" email to the assistant. |
| `activity.list` | query | `{ cursor?, limit≤50 }` | `{ items: AssistantActivityDto[], nextCursor }` | Own bookings only, last 90 days, entries with `context.viaAssistant` (FR-041). |

## Assistant side

| Procedure | Kind | Input | Output | Rules |
|---|---|---|---|---|
| `invitations.acceptByToken` | mutation | `{ token }` | `{ delegationId, principalName }` | The signed-in user. Atomic accept (research D9). Throttled and logged. Not self. Principal gets the "now your assistant" email. |
| `invitations.acceptByCode` | mutation | `{ code: /^\d{6}$/ }` | same | Plus the per-user and instance throttle. A locked user is refused even with a correct code. |
| `delegations.listForAssistant` | query | none | `{ principals: PrincipalDto[] }` | `PrincipalDto`: `delegationId`, principal name, avatar, effective level, label, own notification prefs summary. |
| `delegations.leave` | mutation | `{ id }` | `{ ok: true }` | Own `ACTIVE` row as the assistant. `LEFT`, with an email to the principal. |
| `notificationPrefs.get` | query | `{ delegationId }` | `{ kind, maskedUrl, events, digestEnabled }` | The assistant's own row only. |
| `notificationPrefs.save` | mutation | `{ delegationId, kind, webhookUrl?, events, digestEnabled }` | same as `get` | The URL is validated and encrypted. Omitting `webhookUrl` keeps the stored one. |
| `notificationPrefs.sendSample` | mutation | `{ delegationId }` | `{ statusCode, body (≤ 1 KB, escaped text), delivered: boolean }` | Immediate, with no retry. Uses `safeChatFetch`. Shows the server's status and body even when the status is 2xx and the body reports an error (FR-033). Rate limited to 5 per minute per user. |

## Inbox (assistant, own session, not acting-as)

All inbox procedures resolve `principalIds` server-side from the assistant's active delegations. The client's `principalIds` filter is intersected with that set. Each action calls `requireDelegationForBooking` (research D6) and fails with `FORBIDDEN` / `NOT_FOUND` otherwise. Past, deleted or already handled bookings return a clear error and the UI refreshes the row.

| Procedure | Input | Output |
|---|---|---|
| `inbox.list` | `{ principalIds?[], status: "needs_action" \| "upcoming" \| "today" \| "cancelled_recent" \| "all", from?, to?, cursor?, limit≤50 }` (default `needs_action`, all principals) | `{ rows: InboxRowDto[], nextCursor }` — each row has `principal { id, name, avatarUrl }`, booking summary, status and `allowedActions[]` |
| `inbox.calendarWeek` | `{ principalId, weekStart }` | `{ timeZone, busy: { start, end }[] }` — **strict schema, no other fields** (FR-019/042) |
| `inbox.confirm` | `{ bookingUid }` | `{ ok }` |
| `inbox.decline` | `{ bookingUid, reason? }` | `{ ok }` |
| `inbox.cancel` | `{ bookingUid, reason? }` | `{ ok }` |
| `inbox.requestReschedule` | `{ bookingUid, reason? }` | `{ ok }` |
| `inbox.reschedule` | `{ bookingUid, newStart }` | `{ ok }` |
| `inbox.addGuests` | `{ bookingUid, guests[] }` | `{ ok }` |
| `inbox.editLocation` | `{ bookingUid, location }` | `{ ok }` |
| `inbox.markNoShow` | `{ bookingUid, attendees?[], host? }` | `{ ok }` |

Each action is attributed to the assistant (`context.viaAssistant`, `onBehalfOf`), and attendee emails carry the on-behalf line (FR-039/040).

## Acting-as

| Procedure | Input | Output | Rules |
|---|---|---|---|
| `actingAs.start` | `{ delegationId }` | `{ principal, level }` and sets the cookie | The caller is the assistant of an `ACTIVE` delegation and **not** already acting-as. The client then does a full reload (US4.7). |
| `actingAs.stop` | none | `{ ok }` and clears the cookie | Allowed while acting-as. |
| `actingAs.current` | none | `{ actingAs: null \| {...} }` | Used by the banner. |

## Admin (instance admin only)

| Procedure | Input | Output |
|---|---|---|
| `viewer.admin.assistantAccessSettings.get` | none | `{ maxLevel, maxAssistantsPerPrincipal, allowedChatDestinations[] }` |
| `viewer.admin.assistantAccessSettings.update` | same shape | same. Validates the level, 1 ≤ max ≤ 100, and entries as hostnames, `*.suffix` or CIDR (loopback, link-local and metadata ranges are rejected as unallowable) |

The feature flag itself is toggled through the existing `viewer.admin.toggleFeatureFlag`.

## Access policy while acting-as (enforced in `isAuthed`)

Resolution: longest-prefix match of the procedure path in `TRPC_POLICY`. No match means **deny**. The effective level must be ≥ the entry's level.

| Policy entry (prefix) | Level |
|---|---|
| `viewer.bookings.` , `viewer.me.get`, shell read procedures (`viewer.me.*` read-only, `viewer.features.map`, `viewer.i18n.*`, `viewer.slots.*` read) | `BOOKINGS` |
| `viewer.availability.`, `viewer.holidays.`, `viewer.travelSchedules.`, `viewer.ooo.` | `BOOKINGS_AVAILABILITY` |
| `viewer.eventTypes.`, `viewer.calendars.` (conflict-check selection), event-type-related reads (`viewer.apps` reads needed by the event type editor) | `FULL` |
| `viewer.assistant.` (except `actingAs.current/stop`), `viewer.auth.*` (password, 2FA, sessions), `viewer.apiKeys.`, `viewer.credentials.`, `viewer.oAuth.`, `viewer.users.` mutations, `viewer.me.` delete/lock/update email/password, `viewer.admin.`, `viewer.deploymentSetup.` | `never` |

The exact per-procedure table is produced during implementation, and `policyCoverage.test.ts` fails the build when any procedure in `appRouter` has no entry. Mixed-use prefixes (for example `viewer.me.*`) are listed per procedure.

## Page policy while acting-as

Applied in `page.tsx` through `checkActingAsPagePolicy(pathname, actingAs)`. A denied page redirects to `/bookings/upcoming`.

| Pages | Level |
|---|---|
| `/bookings/*` | `BOOKINGS` |
| `/availability/*` | `BOOKINGS_AVAILABILITY` |
| `/event-types/*`, `/settings/my-account/calendars` | `FULL` |
| everything else, including `/settings/my-account/assistants`, `/settings/security/*`, `/settings/developer/*`, `/settings/admin/*`, `/assistant/*` | `never` (hidden, redirect) |

Navigation is filtered from the same registry, so menu and enforcement cannot drift.
