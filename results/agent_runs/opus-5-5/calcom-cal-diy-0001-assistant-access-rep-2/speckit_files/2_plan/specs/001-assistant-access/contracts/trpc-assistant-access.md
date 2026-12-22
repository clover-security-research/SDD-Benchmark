# Contract: tRPC `viewer.assistantAccess` and `viewer.admin.assistantAccess`

**Router files**: `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx`, which is mounted as `assistantAccess` in `packages/trpc/server/routers/viewer/_router.tsx`. Admin procedures go in `packages/trpc/server/routers/viewer/admin/_router.ts`.

**Router conventions** (copied from the existing routers):

- Each procedure lazy-imports its own `*.handler.ts`.
- Input schemas are zod and live in `*.schema.ts`.
- Handlers are thin. They call services from `@calcom/features/assistant-access` that are obtained through DI containers.
- Services throw `ErrorWithCode`, which `errorConversionMiddleware` maps to tRPC codes.

**Global preconditions** apply to every procedure below except the `admin.*` ones:

- The caller is authenticated (`authedProcedure`).
- The `assistant-access` flag is enabled. It is read uncached. If it is off, the procedure fails with `FORBIDDEN`, cause `ASSISTANT_ACCESS_DISABLED`.
- Classification in the acting-as policy is `assistant`, so these procedures always run as the signed-in user's **own** identity, even while acting as someone else. The one exception is `principal.*`, which is classified `never`: it is refused while acting as, per FR-024 "Settings → Assistants".

Shared zod types:

```ts
const Level = z.enum(["BOOKINGS", "BOOKINGS_AVAILABILITY", "FULL"]);
const ChatKind = z.enum(["SLACK","GOOGLE_CHAT","MS_TEAMS","MATTERMOST","ROCKET_CHAT","ZULIP","GENERIC"]);
const Label = z.string().trim().min(1).max(50).nullable();
const DelegationId = z.string().uuid();
```

## Principal side: `assistantAccess.principal.*` (policy: `never`)

| Procedure | Type | Input | Output | Errors / rules |
|-----------|------|-------|--------|----------------|
| `list` | query | – | `{ active: AssistantDelegationDto[]; awaitingApproval: AssistantDelegationDto[]; pending: AssistantDelegationDto[]; limits: { maxLevel: Level; maxAssistants: number; used: number }; levelCappedNotice: boolean }` | FR-015 |
| `invite` | mutation | `{ email: z.string().email(), level: Level, label: Label.optional() }` | `AssistantDelegationDto` | `BAD_REQUEST` `SELF_INVITE` / `ALREADY_ASSISTANT` / `ALREADY_INVITED` / `LEVEL_ABOVE_MAX`; `FORBIDDEN` `CAP_REACHED`. Sends `AssistantInvitationEmail`. Logs `INVITED`. |
| `resend` | mutation | `{ delegationId }` | `AssistantDelegationDto` | Delegation must be PENDING. Rotates the token and code, resets `expiresAt`, and re-sends the email (FR-012). |
| `cancel` | mutation | `{ delegationId }` | `{ ok: true }` | Delegation must be PENDING or AWAITING_APPROVAL. Sets CANCELLED and nulls the secrets. |
| `approve` | mutation | `{ delegationId }` | `AssistantDelegationDto` | Delegation must be AWAITING_APPROVAL and not expired. Sets ACTIVE and sends `AssistantActivatedEmail` (FR-008, FR-014). |
| `reject` | mutation | `{ delegationId }` | `AssistantDelegationDto` | Delegation must be AWAITING_APPROVAL. Returns it to PENDING with a rotated token and code, and re-sends the email (research D8). |
| `updateLevel` | mutation | `{ delegationId, level: Level }` | `AssistantDelegationDto` | `LEVEL_ABOVE_MAX`. Takes effect on the assistant's next request (FR-017). Logs `LEVEL_CHANGED`. |
| `updateLabel` | mutation | `{ delegationId, label: Label }` | `AssistantDelegationDto` | |
| `remove` | mutation | `{ delegationId }` | `{ ok: true }` | Delegation must be ACTIVE. Sets REVOKED (`REMOVED_BY_PRINCIPAL`) and sends `AssistantRemovedEmail` (FR-018). |
| `activity` | query | `{ cursor?: string, limit?: z.number().int().min(1).max(100).default(50), assistantId?: number }` | `{ items: AssistantActivityItemDto[]; nextCursor: string \| null }` | Last 90 days, own principal rows only (FR-041). |

Ownership rule for every `delegationId` input: `delegation.principalId === ctx.user.id`. Otherwise the call fails with `NOT_FOUND`, so the existence of other users' delegations is not revealed.

## Assistant side: `assistantAccess.assistant.*` (policy: `assistant`)

| Procedure | Type | Input | Output | Errors / rules |
|-----------|------|-------|--------|----------------|
| `principals` | query | – | `AssistantPrincipalDto[]` | ACTIVE delegations where `assistantId === ctx.actor.id` (the actor is the real signed-in user). The chat URL is decrypted only here, for its owner (FR-032). |
| `previewInvitation` | query | `{ token: z.string().min(20).max(100) }` | `{ status: "pending" \| "expired" \| "unavailable" \| "not_available"; principal?: { name, avatarUrl }; level?: Level; emailMatches?: boolean }` | Used by the invitation landing page. Reveals nothing beyond the principal name and avatar. |
| `joinByLink` | mutation | `{ token }` | `{ result: "active" \| "awaiting_approval"; delegationId }` | `BAD_REQUEST` `EXPIRED` / `UNAVAILABLE` / `OWN_INVITATION` / `ALREADY_SERVING`. Matching verified email → ACTIVE, otherwise AWAITING_APPROVAL (FR-007, FR-008). Logs the event. |
| `joinByCode` | mutation | `{ code: z.string().regex(/^\d{6}$/) }` | `{ result: "awaiting_approval"; principal: { name } }` | `TOO_MANY_REQUESTS` `JOIN_CODE_LOCKED` `{ retryAfterSeconds }`; `BAD_REQUEST` `INVALID_CODE` (same message for wrong, expired or used codes). Rate limits are in research D9. |
| `leave` | mutation | `{ delegationId }` | `{ ok: true }` | Sets LEFT and sends `AssistantLeftEmail` (FR-018). Clears the acting-as cookie if it points at this delegation. |
| `updatePreferences` | mutation | `{ delegationId, chatKind: ChatKind.nullable(), chatUrl: z.string().url().max(2048).nullable(), digestEnabled: z.boolean(), notifyOnRequest: z.boolean(), notifyOnCancel: z.boolean(), notifyOnReschedule: z.boolean(), includeAttendeeContact: z.boolean() }` | `AssistantPrincipalDto` | Validates the scheme, host and address on save, using the same rules as delivery (FR-033). On failure: `BAD_REQUEST` `CHAT_URL_REFUSED` `{ reason }`. The URL is stored encrypted, together with the hint. |
| `sendSample` | mutation | `{ delegationId }` | `{ ok: boolean; status: number \| null; latencyMs: number; bodySnippet: string \| null; error: string \| null }` | Uses the saved URL. Times out after 10 s. `bodySnippet` is at most 500 characters and only for text or JSON responses (FR-034). Rate-limited to 10 per minute per user. |

Ownership rule for every `delegationId` input: `delegation.assistantId === actor.id && status === ACTIVE`. Otherwise the call fails with `NOT_FOUND`.

## Acting-as: `assistantAccess.actingAs.*` (policy: `assistant`)

| Procedure | Type | Input | Output | Rules |
|-----------|------|-------|--------|-------|
| `current` | query | – | `{ actingAs: null \| { delegationId; principal: { id, name, avatarUrl }; level: Level } ; endedNotice: boolean }` | Drives the banner and the `useActingAs()` hook. |
| `start` | mutation | `{ delegationId }` | `{ redirectTo: "/bookings/upcoming" }` | The delegation must be ACTIVE and assigned to the **real** signed-in user, so chaining is impossible (FR-026). Refused if `session.user.impersonatedBy` is set. Sets the cookie and logs `ACTING_AS_STARTED`. Also used to switch between principals. |
| `stop` | mutation | – | `{ redirectTo: "/assistant-inbox" }` | Clears the cookie and logs `ACTING_AS_STOPPED`. |

## Inbox: `assistantAccess.inbox.*` (policy: `assistant`)

Every action procedure takes a booking reference, never a principal id. The service resolves the organizer from the booking and applies the FR-020 check: an ACTIVE delegation from the organizer to the actor, effective level ≥ BOOKINGS, both users unlocked, and the flag on. Failure returns `NOT_FOUND`, so the response does not reveal whether a booking with that reference exists. The procedure then calls the existing organizer handler as the principal, with `actingAs.mode` set to `input.mode ?? "inline"`.

```ts
const Mode = z.enum(["inline", "chat_link", "digest_link"]).default("inline");
```

| Procedure | Type | Input | Delegates to |
|-----------|------|-------|--------------|
| `list` | query | `{ principalIds?: number[]; status?: z.enum(["needs_action","upcoming","today","cancelled","all"]).default("needs_action"); dateFrom?: string; dateTo?: string; cursor?: number; limit?: number(≤100, default 50) }` | `AssistantInboxRepository.findForOrganizers(...)` |

`list` returns `{ items: AssistantInboxItemDto[]; nextCursor: number \| null; principals: {id,name,avatarUrl}[] }`. The `principalIds` filter is **intersected** with the actor's active principals, so unknown ids are ignored. Cancellations are limited to the last 14 days (FR-019).

The action procedures:

| Procedure | Type | Input | Delegates to |
|-----------|------|-------|--------------|
| `confirm` | mutation | `{ bookingId: number, mode }` | `confirmHandler` with `confirmed: true` |
| `decline` | mutation | `{ bookingId, reason: z.string().max(500).optional(), mode }` | `confirmHandler` with `confirmed: false, reason` |
| `requestReschedule` | mutation | `{ bookingUid, rescheduleReason?: string }` | `requestRescheduleHandler` |
| `cancel` | mutation | `{ bookingUid, cancellationReason?: string }` | `handleCancelBooking({ userId: principal.id, actor })` |
| `addGuests` | mutation | `{ bookingId, guests: z.array(z.string().email()).min(1).max(10) }` | `addGuestsHandler` |
| `editLocation` | mutation | `{ bookingId, newLocation: string, credentialId?: number }` | `editLocationHandler` (runs with the principal's credentials) |
| `markNoShow` | mutation | `{ bookingUid, attendees: {email, noShow}[] }` | `handleMarkAttendeesAndHostNoShow` |
| `decisionContext` | query | `{ bookingUid }` | Returns `{ booking: { uid, title, startTime, endTime, status, principalName, attendeeName }, canDecide: boolean }` for the `/assistant/decide/[uid]` page. |
| `principalWeek` | query | `{ principalId: number, weekStart: string /* ISO date */ }` | Returns `PrincipalWeekDto`. Requires an ACTIVE delegation at any level. Busy blocks only (FR-028, FR-029). |

Idempotency: if a booking is no longer in a state the action applies to (for example confirming one that is already accepted), the call returns `CONFLICT` `ALREADY_HANDLED` `{ currentStatus }`, and sends no email and makes no change. Every successful action:

- writes a booking audit entry with `context.assistant`;
- writes an `AssistantAccessEvent BOOKING_ACTION` row;
- updates `lastActivityAt`.

## Admin: `viewer.admin.assistantAccess.*` (`authedAdminProcedure`; policy: `never`)

| Procedure | Type | Input | Output |
|-----------|------|-------|--------|
| `get` | query | – | `{ maxLevel: Level; maxAssistantsPerPrincipal: number; internalChatHostAllowlist: string[] }` |
| `update` | mutation | `{ maxLevel: Level; maxAssistantsPerPrincipal: z.number().int().min(1).max(100); internalChatHostAllowlist: z.array(AllowlistEntry).max(50) }` | same as `get` |

`AllowlistEntry` is a hostname, a `*.suffix` wildcard, an IP address or a CIDR. Entries that cover link-local, metadata or unspecified addresses are refused (FR-004). The flag itself is toggled through the existing `viewer.admin.toggleFeatureFlag`.

## Error-cause catalogue

These are the `ErrorWithCode` messages and causes that the UI maps to translation keys:

`ASSISTANT_ACCESS_DISABLED`, `SELF_INVITE`, `ALREADY_ASSISTANT`, `ALREADY_INVITED`, `LEVEL_ABOVE_MAX`, `CAP_REACHED`, `EXPIRED`, `UNAVAILABLE`, `OWN_INVITATION`, `ALREADY_SERVING`, `INVALID_CODE`, `JOIN_CODE_LOCKED`, `CHAT_URL_REFUSED`, `ALREADY_HANDLED`, `ASSISTANT_ACCESS_REFUSED`, `ACTING_AS_ENDED`, `IMPERSONATION_CONFLICT`.
