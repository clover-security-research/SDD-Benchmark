# Contract: tRPC `viewer.assistants.*` and `viewer.admin.assistantAccess.*`

All procedures: authenticated (`authedProcedure`), **refused while acting-as** (except none — the whole router is in the policy `NEVER` set), and refused with `NOT_FOUND`-equivalent behaviour when the `assistant-access` feature is off. Inputs are Zod schemas in `*.schema.ts`; handlers in `*.handler.ts`. Services throw `ErrorWithCode`; the existing error-conversion middleware maps to tRPC codes. Public API v1/v2 and API keys expose none of this (FR-038).

Error codes (added to `packages/lib/errorCodes.ts`): `AssistantAccessDisabled`, `AssistantLevelAboveMaximum`, `AssistantLimitReached`, `AssistantSelfDelegation`, `AssistantAlreadyActive`, `AssistantInvitationInvalid` (one generic code for unknown/expired/used/cancelled — FR-006), `AssistantRateLimited`, `AssistantForbidden`, `AssistantDestinationRejected`.

## Principal procedures

| Procedure | Type | Input | Output | Notes |
|---|---|---|---|---|
| `listAssistants` | query | — | `{ active: AssistantForPrincipalDto[], pending: PendingInvitationDto[], limits: { max, used }, maxLevel }` | Join codes only here |
| `invite` | mutation | `{ email, level, label? }` | `PendingInvitationDto` | Checks limit (active+pending), level ≤ max, dedupe, self-invite; sends email (FR-001/002/009) |
| `resendInvitation` | mutation | `{ delegationId }` | `PendingInvitationDto` | Rotates token + code, resets nothing else; old values stop working (US1-7) |
| `cancelInvitation` | mutation | `{ delegationId }` | `{ ok: true }` | |
| `updateAssistant` | mutation | `{ delegationId, level?, label? }` | `AssistantForPrincipalDto` | Level ≤ max; effective next request (FR-011) |
| `removeAssistant` | mutation | `{ delegationId }` | `{ ok: true }` | Ends access, deletes unused links, emails assistant (FR-026) |
| `getActivity` | query | `{ assistantDelegationId?, cursor?, limit≤50 }` | `{ items: ActivityItemDto[], nextCursor }` | Last 90 days only (FR-028) |

## Assistant procedures

| Procedure | Type | Input | Output | Notes |
|---|---|---|---|---|
| `getInvitation` | query | `{ token }` | `{ principalName, principalAvatarUrl, level }` or generic invalid error | Rate-limited; powers the join page |
| `acceptInvitation` | mutation | `{ token }` | `{ delegationId }` | Any signed-in address (FR-003); refusal messages for self/already-active (US1-8) |
| `joinWithCode` | mutation | `{ code: /^\d{6}$/ }` | `{ delegationId }` | Throttled per user+IP (D9) |
| `listPrincipals` | query | — | `PrincipalForAssistantDto[]` | "People I assist"; also drives Act-as menu and inbox visibility |
| `leave` | mutation | `{ delegationId }` | `{ ok: true }` | Notifies principal |
| `updateNotificationSettings` | mutation | `{ delegationId, notifyEvents, digestEnabled }` | `PrincipalForAssistantDto` | |
| `setChatDestination` | mutation | `{ delegationId, kind, url }` or `{ delegationId, clear: true }` | `{ kind, masked }` | Validates via `safeOutboundFetch.preflight`; refusal carries explanation (US4-8) |
| `sendSampleMessage` | mutation | `{ delegationId }` | `{ httpStatus, body, truncated }` or `{ error }` | Immediate; 5 per 10 min; body ≤16 KiB; only to caller (FR-031) |
| `listDeliveries` | query | `{ delegationId, limit≤20 }` | `ChatDeliveryDto[]` | SC-006 visibility |
| `setActingAs` | mutation | `{ delegationId \| null }` | `{ ok: true }` | Validates active delegation owned by caller and caller not already acting-as; client then calls NextAuth `session.update()` (D3) |

## Inbox procedures (assistant identity, per-booking authorization)

| Procedure | Input | Output |
|---|---|---|
| `inbox.list` | `{ principalIds?: number[], status: "needsAction"\|"upcoming"\|"today"\|"cancelled"\|"all", from?, to?, cursor?, limit≤50 }` | `{ rows: InboxBookingDto[], nextCursor }` — only principals with ACTIVE delegation; default all + `needsAction` |
| `inbox.calendar` | `{ delegationId, weekStart }` | `BusyBlockDto[]` — start/end only (FR-019) |
| `inbox.confirm` / `decline` (`reason?`) / `reschedule` / `requestReschedule` / `cancel` / `addGuests` / `editLocation` / `markNoShow` | `{ bookingUid, … existing handler inputs }` | Same shapes as the existing handlers |

Every inbox mutation: `AssistantBookingActionService` resolves `bookingUid → organizer → delegation(assistant, principal, ACTIVE)`; missing or mismatching → identical `FORBIDDEN` (no existence leak, US2-6). Level checked against capability (all inbox actions need `BOOKINGS`). Audit: actor = assistant user, `context.onBehalfOfUserUuid` = principal, `assistantDelegationId` set; attendee email says "<Action> by <assistant> on behalf of <principal>" (FR-018).

## Admin procedures (`viewer.admin.assistantAccess`, admin role only)

| Procedure | Input | Output |
|---|---|---|
| `getSettings` | — | `{ enabled, maxAccessLevel, maxAssistantsPerPrincipal, allowedInternalDestinations }` |
| `updateSettings` | `{ maxAccessLevel?, maxAssistantsPerPrincipal? (1–100), allowedInternalDestinations? }` | same; rejects loopback/link-local/metadata entries |

Enabling uses the existing `toggleFeatureFlag` for slug `assistant-access`.

## Session contract (not tRPC)

`session.actingAs?: { delegationId: string; level: AssistantAccessLevelDto; principal: { id; name }; assistant: { id; name } }` and `session.user.impersonatedBy?: { id; uuid; role?; kind?: "admin" | "assistant" }`. Existing admin-only UI branches on `kind !== "assistant"`.
