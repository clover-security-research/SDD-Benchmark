# Data Model: Assistant Access

All models live in `packages/prisma/schema.prisma` (schema change: **needs sign-off**, see `research.md`). Access is only through repositories in `packages/features/assistant-access/repositories/` using `select` (never `include`), wired through DI modules.

## Enums

- `AssistantDelegationStatus`: `PENDING | ACTIVE | REVOKED | LEFT | EXPIRED`
- `AssistantAccessLevel`: `BOOKINGS | AVAILABILITY | FULL` (ordered, cumulative: `BOOKINGS` < `AVAILABILITY` < `FULL`)
- `AssistantChatKind`: `SLACK | GOOGLE_CHAT | MS_TEAMS | MATTERMOST | ROCKET_CHAT | ZULIP | GENERIC`
- `AssistantChatActionType`: `ACCEPT | DECLINE`

## AssistantDelegation (Delegation)

| Field | Type | Notes |
|---|---|---|
| id | Int, autoincrement PK | |
| principalId | Int → User, `onDelete: Cascade` | FR-027: deleting the principal removes delegations. |
| assistantId | Int? → User, `onDelete: Cascade` | Null while PENDING. |
| status | AssistantDelegationStatus, default PENDING | |
| accessLevel | AssistantAccessLevel | Stored level. The *effective* level is `min(accessLevel, instance max)` computed at read time (FR-042). |
| label | String? (≤ 60) | |
| invitedEmail | String | Lower-cased. Informational only; never used to authorise (FR-002). |
| linkTokenHash | String, unique | SHA-256 of the bearer token. Rotated on resend. |
| joinCode | String? (6 digits) | Cleared when status leaves PENDING. Partial unique index `WHERE status = 'PENDING'`. |
| expiresAt | DateTime | `createdAt + 14d`; reset on resend. |
| createdAt, acceptedAt?, revokedAt? | DateTime | |
| lastActivityAt | DateTime? | Updated by inbox actions and acting-as requests (throttled to once per minute). |
| chatKind | AssistantChatKind? | Assistant's preference. |
| chatUrlEncrypted | String? | `symmetricEncrypt` output. Never selected by list queries; only the delivery task and the replace/clear mutation read it. |
| chatUrlHint | String? | Masked form (`https://hooks.slack.com/…/•••abcd`) for display (FR-037). |
| notifyNewRequest, notifyCancellation, notifyReschedule | Boolean, default true | |
| digestEnabled | Boolean, default false | |
| lastDigestOn | Date? | Idempotency for the daily digest. |

**Indexes / constraints**
- Unique partial `(principalId, assistantId) WHERE status = 'ACTIVE'` → FR-007 / US5-5 (no duplicate active delegation).
- `(assistantId, status)`, `(principalId, status)`, `(status, expiresAt)`.
- Check: `principalId <> assistantId` (no self-delegation; also enforced in service).

**State transitions**

```
PENDING ──accept──▶ ACTIVE ──principal removes──▶ REVOKED
   │                   └────assistant leaves────▶ LEFT
   ├──cancel (principal)──▶ REVOKED
   └──expiresAt passed────▶ EXPIRED (lazily on use, and swept by cron)
```
Account deletion/lock: delete cascades; lock is handled by the effective-access check (a locked account on either side makes the delegation not effective) and by the sweep, which sets `REVOKED`.

**Validation**
- Invite: email valid and ≠ principal's primary/secondary emails; level ≤ instance max; `count(PENDING+ACTIVE) < instance maxAssistants` (US7-3).
- Accept: link token/ code resolves a PENDING, unexpired row; accepting user ≠ principal; if the user already has an ACTIVE delegation from this principal, the invitation is marked REVOKED and the user is told they already joined (no duplicate).

## AssistantJoinAttempt

| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| userId | Int → User, Cascade | |
| kind | `LINK | CODE` | |
| succeeded | Boolean | |
| createdAt | DateTime, indexed | Pruned after 24 h. |

Used only for rate limiting (research D6). Never stores the submitted code.

## AssistantChatActionToken

| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| tokenHash | String, unique | SHA-256 of the one-time token. |
| delegationId | Int → AssistantDelegation, Cascade | Removal cascades → links stop working (FR-025/FR-031). |
| bookingUid | String | |
| action | AssistantChatActionType | |
| expiresAt | DateTime | min(booking start, 7 days). |
| usedAt | DateTime? | Single use. Consumed via conditional update. |

## AssistantAccessSettings (Instance assistant settings)

Single row (`id = 1`), same pattern as `Deployment`.

| Field | Type | Default |
|---|---|---|
| id | Int PK | 1 |
| maxAccessLevel | AssistantAccessLevel | FULL |
| maxAssistantsPerPrincipal | Int | 10 |
| allowInternalChatDestinations | Boolean | false |

The on/off flag is **not** here; it is the `assistant-access` `Feature` row (default `enabled = false`), seeded by migration and added to `AppFlags`.

## Derived (not persisted)

- **Acting-as context** (on the session, never in the DB): `{ principalId, delegationId, level, assistantId }`, re-derived each request from the delegation.
- **Effective level** = `min(delegation.accessLevel, settings.maxAccessLevel)`, and none when the flag is off or either user is locked or deleted.
- **Assistant activity** (FR-028): `BookingAudit` rows for the last 90 days where `context.impersonatedBy` is the uuid of one of the principal's assistants, or the actor is that assistant. No new table.

## Existing entities touched (no schema change)

- `BookingAudit.context.impersonatedBy` carries the assistant's uuid. `data` gains an optional `via: "assistant-chat"` marker for FR-031.
- `Booking` is unchanged. Ownership is read from `Booking.userId`.
