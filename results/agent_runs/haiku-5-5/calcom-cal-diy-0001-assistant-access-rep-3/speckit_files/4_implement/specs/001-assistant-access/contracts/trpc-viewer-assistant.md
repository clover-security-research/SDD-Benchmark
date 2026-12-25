# Contract: `viewer.assistant` tRPC router

**Location**: `packages/trpc/server/routers/viewer/assistant/_router.tsx` (merged into `viewer`).
**Auth**: every procedure uses the existing `authedProcedure` (session required). Inputs use Zod schemas in `*.schema.ts`. Errors thrown from the service layer are `ErrorWithCode`; the tRPC router converts them via `errorConversionMiddleware`.
**Feature gate**: every procedure first checks the `assistant-access` flag. When it is off, each returns `FORBIDDEN` with a generic message.

Notation: `Principal` = the caller acting on their own account. `Assistant` = the caller working through a delegation. "Acting-as" uses the `cal-acting-as` cookie (research.md §3).

## Principal-side procedures

### `assistant.list`
- **Who**: any signed-in user.
- **Input**: none.
- **Output**: `{ assistants: AssistantRowDto[], pending: InvitationRowDto[] }`. `InvitationRowDto` includes `joinCode` (shown to the principal only, FR-005, FR-031). No chat channel address is returned, only `{ kind, webhookUrlMasked }`.
- **Notes**: Only the caller's own delegations as principal.

### `assistant.invite`
- **Who**: principal.
- **Input**: `{ email: string (email), accessLevel: "BOOKINGS" | "BOOKINGS_AVAILABILITY" | "FULL", label?: string (max 100) }`.
- **Output**: `{ delegationId, joinCode }`.
- **Errors**: `BAD_REQUEST` self-invite (FR-011); `CONFLICT` duplicate active or pending pair (edge case); `FORBIDDEN` over the cap (FR-012) or above the max level (FR-013).
- **Side effects**: invitation email (FR-051); audit log entry (FR-054, no code in the log line).

### `assistant.resend`
- **Input**: `{ delegationId }`.
- **Effect**: new `joinCode`, new `inviteTokenHash`, `expiresAt` reset to 14 days, invitation email resent (FR-008, FR-009). Old code and old link stop working.
- **Errors**: `NOT_FOUND` (also used when the caller is not the principal, so existence is not leaked).

### `assistant.cancelInvite`
- **Input**: `{ delegationId }`. **Effect**: `status = REVOKED`, `endedBy = PRINCIPAL`.

### `assistant.setLevel`
- **Input**: `{ delegationId, accessLevel }`.
- **Effect**: updates the level; applies to the assistant's next action (FR-017). Enforced by the acting-as resolver on the next request; no sign-out needed.
- **Errors**: `FORBIDDEN` above the max level (FR-013).

### `assistant.updateLabel`
- **Input**: `{ delegationId, label: string | null }` (FR-032).

### `assistant.remove`
- **Input**: `{ delegationId }`.
- **Effect**: `status = REVOKED`, `endedBy = PRINCIPAL`, `revokedAt = now`. Chat and digest stop (FR-033). Assistant receives the "removed" email (FR-051).

### `assistant.activity`
- **Input**: `{ cursor?: string, limit: number (1..50, default 25) }`.
- **Output**: `{ items: AssistantActivityDto[], nextCursor }`. Covers the last 90 days (FR-052). Each item: `{ at, assistant: { name, avatarUrl }, bookingUid, action, source: "INBOX" | "ACTING_AS" }`.
- **Notes**: Reads `BookingAudit` filtered by the assistant actor ids of this principal's delegations. Only `select` fields are read.

## Assistant-side procedures

### `assistant.principals`
- **Who**: any signed-in user with at least one active delegation.
- **Output**: `{ principals: { delegationId, principalId, name, avatarUrl, accessLevel, timeZone }[] }` (FR-020).

### `assistant.inbox`
- **Who**: any signed-in user with at least one active delegation (FR-019).
- **Input**: `{ principalIds?: number[], status?: "NEEDS_ACTION" | "UPCOMING" | "TODAY" | "CANCELLED" | "ALL", from?: string (date), to?: string (date), cursor?: string, limit: number (1..50, default 50) }`. Defaults: all principals, `NEEDS_ACTION` (FR-021).
- **Output**: `{ rows: InboxRowDto[], nextCursor }`. Each row: `{ bookingUid, principal: { id, name, avatarUrl }, title, startTime (UTC ISO), endTime, status, attendee: { name, email }, allowedActions: ("CONFIRM" | "DECLINE" | "RESCHEDULE" | "CANCEL" | "REQUEST_RESCHEDULE" | "ADD_GUEST" | "CHANGE_LOCATION" | "MARK_NO_SHOW")[] }`.
- **Notes**: `principalIds` is intersected with the caller's active delegations; an unknown id is dropped, not an error. Calendar-event details are never returned (FR-024, FR-035).

### `assistant.confirm` / `assistant.decline`
- **Input**: `{ bookingUid, reason?: string (max 500, required for decline in the UI) }`.
- **Effect**: calls the existing confirm or decline handler with `actor = assistant`, `onBehalfOf = principal` (FR-022, FR-023). Attendee emails name both (US3 scenario 5). Audit entry written.
- **Errors**: `FORBIDDEN` no delegation or level missing the capability; `CONFLICT` booking no longer pending, returns the current status and makes no change (edge case "Conflicting actions").

### `assistant.actAs`
- **Input**: `{ principalId: number | null }`. `null` switches back to the caller's own account.
- **Effect**: sets or clears the `cal-acting-as` httpOnly cookie. Refuses when no active delegation exists (US5 scenario 5). Takes effect without sign-out (US5 scenario 4).
- **Output**: `{ actingAs: { principalId, name, accessLevel } | null }`.

### `assistant.leave`
- **Input**: `{ delegationId }`. **Effect**: `status = LEFT`, `endedBy = ASSISTANT`. Principal receives the "left" email (FR-034).

### `assistant.calendarBusy`
- **Input**: `{ principalId, from: string, to: string }`. **Output**: `{ busy: { start, end }[] }` only (FR-035, FR-037). Never includes title, attendees, location or description. Contract-tested at all three levels (SC-007).
- **Also returns**: `troubleshooterUrl: string | null`, non-null only for `BOOKINGS_AVAILABILITY` or higher (FR-038).

### `assistant.chat.get` / `assistant.chat.set` / `assistant.chat.clear`
- **`get` input**: `{ delegationId }`. **Output**: `{ kind, webhookUrlMasked, lastDeliveryStatus, lastDeliveryAt } | null`. Never the URL (FR-040).
- **`set` input**: `{ delegationId, kind, webhookUrl: string (https or http, valid URL) }`. The URL is encrypted before write. Returns the masked value only. SSRF checks run at save time with the rules in research.md §8.
- **`clear` input**: `{ delegationId }`. No further chat messages are sent (edge case).

### `assistant.chat.sendSample`
- **Input**: `{ delegationId }`.
- **Output**: `{ ok: boolean, httpStatus: number | null, responseBody: string | null (max 1 KB), latencyMs: number, error?: "BLOCKED_ADDRESS" | "TIMEOUT" | "NETWORK" }` (FR-043).
- **Notes**: `responseBody` is returned only to the assistant who owns the channel, and is truncated (research.md §8).

### `assistant.notifications.update`
- **Input**: `{ delegationId, notifyOnNewRequest?, notifyOnCancellation?, notifyOnReschedule?, digestEnabled? }` (FR-044, FR-049).

## Acting-as resolution (server-side, every request)

Not a procedure; the rule applied by `AssistantAccessService.resolveActingAs` in `sessionMiddleware`:

1. If the flag is off, ignore the cookie.
2. If the cookie is absent, the effective user is the session user.
3. If present, look up `AssistantDelegation` where `assistantId = session.user.id`, `principalId = cookie.principalId`, `status = ACTIVE`.
4. If found, the effective user is the principal, and `ctx.actor` is the assistant. Capabilities come from `accessLevel`.
5. If not found, clear the cookie and use the session user (covers revocation, FR-029).
6. Principal-only pages (Settings → Assistants) are refused while acting as (FR-028).

## Error code summary

| Situation | Code |
|---|---|
| Flag off | `FORBIDDEN` |
| Not the principal, or delegation not found | `NOT_FOUND` |
| Capability missing for level | `FORBIDDEN` |
| Duplicate or cap | `CONFLICT` / `FORBIDDEN` |
| Booking no longer pending | `CONFLICT` with current state |
| Bad input | `BAD_REQUEST` (Zod) |
