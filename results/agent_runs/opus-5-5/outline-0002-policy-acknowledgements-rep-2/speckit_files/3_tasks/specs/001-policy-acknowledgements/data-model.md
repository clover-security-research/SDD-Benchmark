# Data Model: Policy Acknowledgements

**Feature**: `001-policy-acknowledgements` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are PostgreSQL tables managed by Sequelize models in `server/models/`, with migrations under
`server/migrations/` created through `yarn sequelize migration:create`. Ids are UUID v4 (`IdModel`). Every
table has `teamId` (FK `teams.id`, `ON DELETE CASCADE`, used only by workspace permanent deletion),
`createdAt` and `updatedAt`. **None** of these models is `paranoid`.

```text
Team 1─* AcknowledgementRequest *─1 Document (SET NULL)
AcknowledgementRequest 1─* AcknowledgementRound
AcknowledgementRequest 1─* AcknowledgementAudienceMember *─1 User (SET NULL)
AcknowledgementAudienceMember 1─* AcknowledgementAccessGrant *─1 UserMembership (SET NULL)
AcknowledgementRequest 1─* AcknowledgementResponse *─1 AcknowledgementDocumentVersion
AcknowledgementRequest 1─* AcknowledgementDelivery
AcknowledgementRequest 1─* FileOperation (format = acknowledgement-evidence, via options)
```

---

## 1. AcknowledgementRequest — `acknowledgement_requests`

A request on one document (the root of the covered set) to confirm it.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | uuid | no | PK |
| teamId | uuid | no | FK teams |
| documentId | uuid | yes | FK documents `ON DELETE SET NULL`. Null only after the document is permanently deleted |
| documentTitle | varchar(255) | no | Title at creation, refreshed on each new round. Keeps the request readable after deletion |
| createdById | uuid | yes | FK users `ON DELETE SET NULL`. The requester |
| createdByName | varchar(255) | no | Snapshot shown in banners and emails if the account is later deleted (edge case) |
| audienceEveryone | boolean | no | default false |
| audienceGroupIds | uuid[] | no | default `{}`. Replace the whole value, never mutate it in place (`AGENTS.md`) |
| audienceUserIds | uuid[] | no | default `{}` |
| message | text | yes | Plain text, ≤ 1,000 chars, trimmed. Empty string becomes null |
| requireTypedName | boolean | no | default false |
| includeNestedDocuments | boolean | no | default false. Only allowed if the document has published nested documents at creation |
| dueAt | timestamptz | no | Default now + 14 days. `today ≤ dueAt ≤ now + 1 year` on create and update |
| currentRound | integer | no | default 1 |
| state | varchar | no | `open`, `closed` or `withdrawn` (`IsIn`) |
| closedAt | timestamptz | yes | Set on close, including auto-close |
| closedById | uuid | yes | FK users SET NULL. Null when auto-closed |
| closedReason | varchar | yes | `manual`, `expired` or `document_archived`/`document_deleted` |
| withdrawnAt | timestamptz | yes | |
| withdrawnById | uuid | yes | FK users SET NULL |

**Indexes**
- `UNIQUE (documentId) WHERE state = 'open'` enforces at most one open request per document (FR-002, R4).
- `(teamId, state)` for the cron tasks.
- `(documentId, createdAt DESC)` for the document's request history.
- GIN on `audienceGroupIds` to find open requests affected by a group membership change (R5).
- `(state, dueAt)` for reminders and auto-close.

**Validation** (model validators plus the zod schema): message length ≤ 1,000. `dueAt` in range. At least one audience source. The document must be published (`publishedAt` not null), not a template, not archived and not deleted at creation and at new round.

**State transitions**

```text
          create
            │
            ▼
         ┌──────┐  close (owner) / auto-close (dueAt+30d) / document archived|deleted
         │ open │──────────────────────────────────────────────▶ closed   (terminal)
         └──────┘
            │  withdraw (owner)
            └────────────────────────────────────────────────▶ withdrawn (terminal)
```

- `open → closed`: banners, To confirm entries, reminders and links stop. Report and export remain available. Access grants are **kept** (FR-012).
- `open → withdrawn`: the same stops apply, plus the request is hidden from audience members and request-only grants are revoked (R14). Responses are kept (FR-044/046).
- No transition leaves a terminal state. Reopening is not supported, so owners start a new request instead.
- Only `open` requests accept update, new round, nudge, confirm or record actions. Report and export are allowed in every state.

**Derived values (not stored)**
- `isOverdue = state = 'open' AND now > dueAt`.
- `progress = { confirmed, total }`. `total` counts members with `removedAt IS NULL` whose user is active. `confirmed` counts those with a response for **every** document in the current round's `documentIds` (FR-039).

---

## 2. AcknowledgementRound — `acknowledgement_rounds`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | uuid | no | PK |
| teamId | uuid | no | |
| requestId | uuid | no | FK acknowledgement_requests `ON DELETE CASCADE` |
| number | integer | no | Starts at 1 and increments by 1 |
| documentIds | uuid[] | no | Ordered covered set: root first, then nested documents in structure order (R6). Immutable |
| startedAt | timestamptz | no | |
| startedById | uuid | yes | FK users SET NULL |

**Indexes**: `UNIQUE (requestId, number)`.
**Rules**: Rows are immutable (`@BeforeUpdate` throws). A new round is created only by `acknowledgementRequests.newRound` while the request is `open`, and in the same transaction it increments `request.currentRound`.

---

## 3. AcknowledgementAudienceMember — `acknowledgement_audience_members`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | uuid | no | PK. Appears in the email link payload |
| teamId | uuid | no | |
| requestId | uuid | no | FK CASCADE |
| userId | uuid | yes | FK users SET NULL |
| userName | varchar(255) | no | Snapshot when added, refreshed when re-added |
| userEmail | varchar(255) | yes | Snapshot when added |
| sources | jsonb | no | Array of `"user"`, `"everyone"` and `"group:<uuid>"`. Replace the whole value on change |
| addedAt | timestamptz | no | |
| addedById | uuid | yes | Actor who caused the addition. Null for group-sync joins handled by the processor |
| removedAt | timestamptz | yes | Null while the person is in the audience |
| removedReason | varchar | yes | `removed_by_owner`, `left_group`, `group_deleted` |
| noAccess | boolean | no | default false. True when added by a late group join without a grant (FR-011) |
| linkGeneration | integer | no | default 1. Incremented on re-add, which invalidates older links (R8) |

**Indexes**: `UNIQUE (requestId, userId)`; `(userId, removedAt)` for the To confirm list; `(requestId, removedAt)`.

**Rules**
- Never created for suspended, deleted or invite-pending users (FR-003).
- People who have confirmed every covered document in the current round are not removed when their last source goes away (FR-007, US5-4). They keep `removedAt = null` and drop out of `sources`.
- An owner can still remove a confirmed person explicitly. `removedAt` is then set, and their responses stay in the Report (US5-3).
- Status shown in the Report is derived:

| Derived status | Condition |
|---|---|
| Left the workspace | the user is suspended or deleted (`userId` null or `user.deletedAt`/`suspendedAt` set). Excluded from `total` and outstanding |
| Confirmed | has a response for every document of the current round |
| No access | `noAccess = true` and cannot currently read a covered document |
| Overdue | not confirmed and `now > dueAt` |
| Outstanding | otherwise |

Removed members (`removedAt` not null) are shown in the Report only if they have responses, labelled with their removal.

---

## 4. AcknowledgementAccessGrant — `acknowledgement_access_grants`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | uuid | no | PK |
| teamId | uuid | no | |
| requestId | uuid | no | FK CASCADE |
| audienceMemberId | uuid | no | FK CASCADE |
| userId | uuid | yes | FK users SET NULL |
| documentId | uuid | yes | FK documents SET NULL |
| userMembershipId | uuid | yes | FK user_permissions `ON DELETE SET NULL`. Null means the membership is gone |
| grantedById | uuid | yes | The requester, or the creator for late joins |
| grantedPermission | varchar | no | `read` |
| grantedAt | timestamptz | no | Compared with `UserMembership.updatedAt` to detect later changes |
| revokedAt | timestamptz | yes | Set when this feature removed the membership |
| keptReason | varchar | yes | `changed_by_sharing` or `request_closed`, set when removal was skipped |

**Indexes**: `(requestId, audienceMemberId)`; `(userMembershipId)`.
**Revocation rule** (FR-012, R14): delete the linked `UserMembership` only if it exists, has `permission = grantedPermission`, `updatedAt ≤ grantedAt` and the same `createdById`. Otherwise set `keptReason = 'changed_by_sharing'`.

---

## 5. AcknowledgementDocumentVersion — `acknowledgement_document_versions`

An immutable, content-addressed snapshot of a covered document exactly as shown to a confirming person (R7).

| Column | Type | Null | Notes |
|---|---|---|---|
| id | uuid | no | PK |
| teamId | uuid | no | |
| documentId | uuid | yes | FK documents SET NULL |
| fingerprint | char(64) | no | SHA-256 hex of the canonical `{title, content}` |
| title | varchar(255) | no | |
| content | jsonb | no | ProseMirror JSON |
| text | text | no | Plain text (`DocumentHelper.toPlainText`), used for search and audit |
| revisionId | uuid | yes | The matching `revisions.id` when one exists (informational) |
| capturedAt | timestamptz | no | First time this version was confirmed |

**Indexes**: `UNIQUE (documentId, fingerprint)`.
**Rules**: Insert with `ON CONFLICT DO NOTHING`, then select. `@BeforeUpdate` and `@BeforeDestroy` throw.

---

## 6. AcknowledgementResponse — `acknowledgement_responses`

An immutable record that one person confirmed one covered document in one round.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | uuid | no | PK |
| teamId | uuid | no | |
| requestId | uuid | no | FK CASCADE (the request is never deleted, except with the team) |
| round | integer | no | Round number |
| documentId | uuid | yes | FK documents SET NULL |
| versionId | uuid | no | FK acknowledgement_document_versions `ON DELETE RESTRICT` |
| userId | uuid | yes | FK users SET NULL |
| userName | varchar(255) | no | Snapshot at response time (FR-045) |
| userEmail | varchar(255) | yes | Snapshot |
| method | varchar | no | `in_app`, `email` or `in_person` |
| recordedById | uuid | yes | FK users SET NULL. Set only for `in_person` |
| recordedByName | varchar(255) | yes | Snapshot |
| recordedByEmail | varchar(255) | yes | Snapshot |
| typedName | varchar(255) | yes | Required non-empty after trim when `request.requireTypedName` (FR-018). Null for in-person |
| briefedOn | date | yes | Only for `in_person`. Must be ≤ today and ≥ the request's `createdAt` date (FR-033) |
| ipAddress | varchar(64) | yes | `ctx.request.ip` |
| userAgent | varchar(512) | yes | Truncated |
| acknowledgedAt | timestamptz | no | Server time of recording |

**Indexes**: `UNIQUE (requestId, round, userId, documentId)` (FR-017, R11); `(requestId, round)`; `(userId, createdAt)`.

**Rules**
- Immutable: `@BeforeUpdate`, `@BeforeDestroy`, `@BeforeBulkUpdate` and `@BeforeBulkDestroy` throw. There is no API to change or delete responses (FR-044).
- `documentId` must be in the round's `documentIds`, and `userId` must be an audience member that is not removed at insert time.
- `method = in_person` requires `recordedById` and `briefedOn`, and `recordedById ≠ userId` (FR-032).
- `method ∈ {in_app, email}` requires `recordedById` to be null.

---

## 7. AcknowledgementDelivery — `acknowledgement_deliveries`

Ledger of emails sent to audience members, used to enforce the reminder guarantees (R13).

| Column | Type | Null | Notes |
|---|---|---|---|
| id | uuid | no | PK |
| teamId | uuid | no | |
| requestId | uuid | no | FK CASCADE |
| round | integer | no | |
| userId | uuid | no | FK users CASCADE |
| kind | varchar | no | `request`, `reminder` or `nudge` |
| slot | varchar | no | `request-g<linkGeneration>`, `due-3`, `due`, `overdue-<n>`, or `nudge-<yyyy-mm-dd>` |
| sentOn | date | no | UTC calendar day |

**Indexes**
- `UNIQUE (requestId, round, userId, slot)`: each slot at most once per person and round.
- `UNIQUE (requestId, userId, sentOn) WHERE kind IN ('reminder','nudge')`: at most one reminder per request per day (FR-027, SC-006).

**Rules**: Insert with `ON CONFLICT DO NOTHING` before scheduling the email. When no row is inserted, the email is not sent. The first-email slot includes the member's `linkGeneration` (`request-g<n>`). A member who is removed and re-added in the same round therefore gets a fresh first email carrying the new link, while retries of the same send stay deduplicated.

---

## 8. FileOperation (existing) — evidence export

- New enum value `FileOperationFormat.AcknowledgementEvidence = "acknowledgement-evidence"` in `shared/types/fileOperations.ts`. The `format` column is a STRING, so no DB enum migration is needed.
- `type = export`, `documentId = request.documentId`, `userId = requester`, `options = { acknowledgementRequestId }`. The `FileOperationOptions` type is extended.
- Lifecycle (`creating → uploading → complete | error → expired`) comes from the existing model and tasks.

---

## 9. Existing models touched

| Model / type | Change |
|---|---|
| `shared/types/team.ts` `TeamPreference` | Add `PolicyAcknowledgements` (boolean, default true) and its `TeamPreferences` entry and default |
| `shared/types/plans.ts` `PlanFeature` | Add `PolicyAcknowledgements` |
| `shared/types/notifications.ts` | Add `NotificationEventType.RequestAcknowledgement = "acknowledgement_requests.create"`, default `true` |
| `shared/types/fileOperations.ts` | Add `FileOperationFormat.AcknowledgementEvidence` |
| `server/types.ts` | Add `AcknowledgementRequestEvent` and `AcknowledgementEvent` to the `Event` union |
| `server/env.ts`, `shared/env.ts` | Add `POLICY_ACKNOWLEDGEMENTS_ENABLED` |
| `Notification` | Add optional `acknowledgementRequestId` column (FK SET NULL), so the in-app notification links to the request |
| `DocumentAddUserNotificationsTask` | Skip when `event.data.acknowledgementRequestId` is set |
| `teamPermanentDeleter` | Delete acknowledgement tables for the team (raw `DELETE … WHERE "teamId" = ?` in dependency order) |

---

## 10. Validation summary (request inputs)

| Field | Rule | Source |
|---|---|---|
| audience | ≥ 1 source; resolved size 1–10,000; only active users of the same team; groups of the same team | FR-003, FR-004 |
| dueAt | ISO date-time; ≥ start of today (UTC); ≤ now + 365 days | FR-005, edge case |
| message | ≤ 1,000 chars; plain text, never rendered as Markdown or HTML | FR-005, edge case |
| typedName | trimmed; 1–255 chars when required; ignored otherwise | FR-018 |
| versions (confirm) | one `{documentId, fingerprint}` per covered document in the current round; all must match | FR-015, FR-022 |
| briefedOn | `YYYY-MM-DD`; ≤ today (UTC); ≥ request `createdAt` date | FR-033 |
| userIds (in person) | 1–500 per call | FR-031 |
| CSV import | `email` column required, optional `date`; ≤ 2,000 data rows; attachment owned by the actor in the same team | FR-034 |
