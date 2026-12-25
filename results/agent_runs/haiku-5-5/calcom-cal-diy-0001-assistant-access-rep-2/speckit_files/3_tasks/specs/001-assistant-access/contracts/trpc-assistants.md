# Contract: `viewer.assistants` tRPC router

**Location**: `packages/trpc/server/routers/viewer/assistants/_router.tsx`, with one `*.handler.ts` and one `*.schema.ts` per procedure, following `packages/trpc/server/routers/viewer/bookings/`. Registered in `packages/trpc/server/routers/viewer/_router.tsx` under the key `assistants`.

**Errors**: Routers throw `TRPCError`. Services and repositories throw `ErrorWithCode` (`quality-error-handling.md`). The errorConversion middleware maps the latter.

**Identity**: Every procedure resolves two identities: `actualUser` (the signed-in account) and `effectiveUser`. Procedures in the "Principal management" and "Assistant management" groups check `actualUser` only, so they are refused while acting as someone else (FR-020).

## Access level values

`BOOKINGS` < `BOOKINGS_AND_AVAILABILITY` < `FULL_CALENDAR_MANAGEMENT`. Every level includes the levels before it (FR-014).

---

## Principal management (the principal acts; `actualUser` is the principal)

| Procedure | Type | Input (Zod) | Output | Errors | Spec |
|-----------|------|-------------|--------|--------|------|
| `assistants.listAsPrincipal` | query | `{}` | `Array<{ delegationId, status: "PENDING" \| "ACTIVE", accessLevel, label, invitedEmail, assistant: { name, email, avatarUrl } \| null, joinCode: string \| null, expiresAt, acceptedAt, lastActivityAt }>` | none | FR-024, FR-054, Story 2 |
| `assistants.invite` | mutation | `{ email: string (email, lowercased), accessLevel: AccessLevel, label?: string (max 100) }` | `{ delegationId, status: "PENDING", expiresAt }` | `BAD_REQUEST` self-invite (FR-009); `CONFLICT` already active (FR-009); `FORBIDDEN` level above ceiling (FR-012); `PRECONDITION_FAILED` limit reached (FR-011); `NOT_FOUND` feature flag off (FR-013) | FR-001, FR-009, FR-011 to FR-013 |
| `assistants.resendInvite` | mutation | `{ delegationId }` | `{ expiresAt }` | `NOT_FOUND` for others' rows | FR-005, FR-008 |
| `assistants.cancelInvite` | mutation | `{ delegationId }` | `{ ok: true }` | `NOT_FOUND`; only `PENDING` | FR-039 |
| `assistants.changeLevel` | mutation | `{ delegationId, accessLevel }` | `{ accessLevel }` | `FORBIDDEN` above ceiling | FR-015 |
| `assistants.editLabel` | mutation | `{ delegationId, label: string \| null }` | `{ label }` | | FR-040 |
| `assistants.remove` | mutation | `{ delegationId }` | `{ ok: true }` | `NOT_FOUND`; only `ACTIVE` | FR-035, FR-037 |
| `assistants.activity` | query | `{ delegationId }` | `{ entries: Array<{ at, bookingUid, action, actor: { name, role: "principal" \| "assistant" }, byAssistant: boolean }> }` (last 90 days only) | `NOT_FOUND` | FR-054, Story 7 |

**Notes**

- `joinCode` is returned only to the principal who owns the row. It is null once accepted.
- `remove` returns the same shape whether or not the assistant was active elsewhere, so it does not reveal other delegations.

---

## Joining (any signed-in user)

| Procedure | Type | Input | Output | Errors | Spec |
|-----------|------|-------|--------|--------|------|
| `assistants.previewByToken` | query | `{ token: string }` | `{ valid: true, principal: { name, avatarUrl }, accessLevel } \| { valid: false }` | never reveals whether a token exists beyond `valid` (FR-007) | FR-002, FR-007 |
| `assistants.acceptByToken` | mutation | `{ token: string }` | `{ delegationId, accessLevel }` | `NOT_FOUND`-style generic `BAD_REQUEST` "This link is not valid"; `CONFLICT` already an assistant (Edge Cases) | FR-002, FR-010 |
| `assistants.joinByCode` | mutation | `{ code: string (regex ^\d{6}$) }` | `{ delegationId, accessLevel }` | Generic `BAD_REQUEST` "Code not valid" for unknown, expired, cancelled and accepted codes (FR-007, Edge Cases); `TOO_MANY_REQUESTS` after five failures in 15 minutes, blocked 15 minutes (FR-006) | FR-004 to FR-007 |

**Notes**

- `acceptByToken` and `joinByCode` send the principal the "now your assistant" email (FR-010).
- An invite accepted by a different address is allowed (Edge Cases). The principal's email shows the accepting account's name.

---

## Assistant management (`actualUser` is the assistant)

| Procedure | Type | Input | Output | Errors | Spec |
|-----------|------|-------|--------|--------|------|
| `assistants.listAsAssistant` | query | `{}` | `Array<{ delegationId, principal: { name, avatarUrl, timeZone }, accessLevel, label }>` for `ACTIVE` rows | | FR-023, FR-030, Story 4 |
| `assistants.leave` | mutation | `{ delegationId }` | `{ ok: true }` | `NOT_FOUND`; only `ACTIVE` | FR-036, FR-037 |
| `assistants.notificationSettings.get` | query | `{ delegationId }` | `{ channelKind, webhookHint, notifyNewRequest, notifyCancellation, notifyReschedule, digestEnabled }`. The full URL is never returned. | `NOT_FOUND`; only the assistant (FR-042) | FR-041, FR-042, FR-046, FR-050 |
| `assistants.notificationSettings.update` | mutation | `{ delegationId, channelKind?, webhookUrl?: ssrfSafeUrl-compatible string, notifyNewRequest, notifyCancellation, notifyReschedule, digestEnabled }`. A new `webhookUrl` replaces the stored one. | same as `get` | `BAD_REQUEST` for an invalid scheme (FR-044 policy in R10) | FR-041, FR-046, FR-050 |
| `assistants.notificationSettings.sendSample` | mutation | `{ delegationId }` | `{ httpStatus, responseSnippet, latencyMs, result }` (synchronous, FR-043) | `BAD_REQUEST` no channel set | FR-043 |
| `assistants.deliveries.list` | query | `{ delegationId, limit (max 50), cursor? }` | `Array<{ at, eventKind, attempt, result, httpStatus, latencyMs, errorMessage }>` | `NOT_FOUND` | FR-049, SC-006 |

**Notes**

- `webhookUrl` input is validated by the chat destination policy in R10, not by `ssrfSafeUrlSchema`.
- `sendSample` is the only synchronous outbound call. Its response is shown in the dialog (FR-043, Story 5 scenario 1).

---

## Acting as (any signed-in user)

| Procedure | Type | Input | Output | Errors | Spec |
|-----------|------|-------|--------|--------|------|
| `assistants.actAs` | mutation | `{ principalId: number }` or `{ delegationId }` | `{ actingAs: { principal: { name }, accessLevel } }` and updated session claim | `FORBIDDEN` no active delegation (FR-034, SC-004) | FR-030, FR-034, FR-033 |
| `assistants.stopActingAs` | mutation | `{}` | `{ actingAs: null }` | | FR-030 (Switch back) |

**Notes**

- Switching between principals (FR-033) is `actAs` with a different target. It takes effect on the next request, without signing out.
- Removal while acting (Edge Cases) returns the user to their own account on the next request, with a notice. The notice is carried by a one-time flash value in the session.

---

## Level map (server enforcement, R7)

`ASSISTANT_ACCESS_PROCEDURE_LEVELS` maps existing procedure paths to the minimum level required while acting. Examples:

| Procedure group | Minimum level | Spec |
|-----------------|---------------|------|
| `bookings.*` for confirm, decline, reschedule, cancel, requestReschedule, addGuests, editLocation, markNoShow | `BOOKINGS` | FR-017 |
| `availability.*`, `ooo.*`, `holidays.*`, `travelSchedules.*`, schedule edits | `BOOKINGS_AND_AVAILABILITY` | FR-018 |
| `eventTypes.*` create, update, hide, reorder; `calendars.*` conflict-calendar selection | `FULL_CALENDAR_MANAGEMENT` | FR-019 |
| `assistants.*` (any) | not allowed while acting | FR-020 |
| Any procedure not in the map | denied while acting (default deny) | FR-016, SC-004 |

A CI unit test fails if a procedure in the router tree is not in the map and acting-as is enabled for the router.

---

## Pages (server enforcement for direct URLs, FR-032)

| Route | Minimum level | Denied behaviour |
|-------|---------------|------------------|
| `/assistant/inbox` | any active delegation | redirect to `/` for users with no delegation |
| `/availability/*` | `BOOKINGS_AND_AVAILABILITY` (when acting) | redirect to `/bookings/upcoming` |
| `/event-types/*` | `FULL_CALENDAR_MANAGEMENT` (when acting) | redirect to `/bookings/upcoming` |
| `/settings/assistants` | not allowed while acting | redirect to `/bookings/upcoming` |

Each check lives in the page's `page.tsx`, never in `layout.tsx` (CLAUDE.md, "Put permission checks in `page.tsx`").
