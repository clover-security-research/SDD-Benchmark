# Data Model: Policy Acknowledgements

**Feature**: `001-policy-acknowledgements` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are PostgreSQL tables created through Sequelize migrations in `server/migrations/`. Models are `sequelize-typescript` classes in `server/models/` that extend `IdModel` (UUID `id`, `createdAt`, `updatedAt`) unless noted. Column names are camelCase, matching existing tables. `teamId` is present on every table for tenancy scoping and for `teamPermanentDeleter`.

## Entity overview

```text
Team 1─* AcknowledgementRequest 1─* AcknowledgementRequestDocument *─1 Document (covered set)
                               1─* AcknowledgementRequestTarget   (user | group | everyone)
                               1─* AcknowledgementAudienceMember *─1 User
                                         1─* Acknowledgement *─1 AcknowledgedVersion
                                         1─* AcknowledgementDelivery
UserMembership *─0..1 AcknowledgementRequest   (view grants made by a request)
FileOperation (format = acknowledgement-evidence, options.acknowledgementRequestId)
```

---

## AcknowledgementRequest — `acknowledgement_requests`

A request on one document, optionally covering nested documents.

| Field | Type | Null | Notes |
|---|---|---|---|
| id | UUID | no | PK |
| teamId | UUID → teams | no | FK, `ON DELETE CASCADE` (workspace deletion only) |
| documentId | UUID | no | Starting document. Indexed, **no cascading FK** (survives permanent deletion, R3) |
| documentTitleSnapshot | STRING(255) | no | Title when created or last updated, for evidence after deletion |
| createdById | UUID → users | no | Requesting owner (users are soft-deleted) |
| message | TEXT | yes | ≤ 2,000 chars |
| requireTypedName | BOOLEAN | no | default `false` |
| includeNested | BOOLEAN | no | Policy pack flag |
| dueAt | DATE | no | Must be > now and ≤ now + 1 year on create/update |
| timezone | STRING | yes | Creator's timezone at creation; reminder fallback (R11) |
| round | INTEGER | no | default `1`; incremented by Ask everyone again |
| roundStartedAt | DATE | no | Start of the current round; lower bound for briefing dates |
| state | ENUM(`open`,`closed`,`withdrawn`) | no | default `open` |
| closedAt | DATE | yes | |
| closedById | UUID | yes | null when closed automatically |
| closedReason | ENUM(`manual`,`expired`,`document_archived`,`document_deleted`,`document_moved`) | yes | |
| withdrawnAt | DATE | yes | |
| withdrawnById | UUID | yes | |
| audienceCount | INTEGER | no | Cached count of active members (excludes Left), refreshed in the same transaction as changes |
| confirmedCount | INTEGER | no | Cached count of active members Confirmed in the current round |
| createdAt / updatedAt | DATE | no | |

**Indexes**: partial unique `(documentId) WHERE state = 'open'` (FR-002); `(teamId, state, dueAt)` for the reminder task; `(documentId, createdAt DESC)`.

**Validation**:
- The starting document must be published, active (not archived or deleted) and not a template (FR-001).
- `message` length ≤ 2,000.
- `dueAt` must be in the future and within one year.
- The resolved audience must have between 1 and 10,000 people (FR-005).

**State transitions**:

```text
          create
            │
            ▼
         ┌──────┐  reask (round+1)  ┌──────┐
         │ open │ ────────────────▶ │ open │
         └──────┘                   └──────┘
          │    │
 close /  │    │ withdraw
 expire / │    │
 doc      │    ▼
 lifecycle│  ┌───────────┐   (0 acknowledgements) ─▶ hard delete (after audit event)
          │  │ withdrawn │   (≥1 acknowledgement)  ─▶ retained, admin-only
          ▼  └───────────┘
      ┌────────┐
      │ closed │  (terminal; cannot reopen, FR-007 / US5-AS7)
      └────────┘
```

Only `open` requests accept update, reask, nudge, confirm, record in person and audience sync. `closed` and `withdrawn` are terminal.

**Model methods**: `isOpen`, `close(ctx, reason)`, `withdraw(ctx)`, `startNextRound(ctx)`, `findOpenForDocument(documentId)`, `refreshCounts(transaction)`.

---

## AcknowledgementRequestDocument — `acknowledgement_request_documents`

The covered set, fixed at start or round start and changed only by an owner update (FR-032).

| Field | Type | Null | Notes |
|---|---|---|---|
| id | UUID | no | PK |
| teamId | UUID | no | |
| requestId | UUID → acknowledgement_requests | no | `ON DELETE CASCADE` (only reachable for withdrawn requests with zero acknowledgements) |
| documentId | UUID | no | No cascading FK |
| titleSnapshot | STRING(255) | no | |
| position | INTEGER | no | Pack order (0 = starting document, then depth-first tree order) |
| removedAt | DATE | yes | Set when an owner removes it from the set. Rows are kept for evidence |

**Unique**: `(requestId, documentId)`.

---

## AcknowledgementRequestTarget — `acknowledgement_request_targets`

The audience definition.

| Field | Type | Null | Notes |
|---|---|---|---|
| id | UUID | no | PK |
| teamId | UUID | no | |
| requestId | UUID → acknowledgement_requests | no | `ON DELETE CASCADE` |
| type | ENUM(`user`,`group`,`everyone`) | no | |
| userId | UUID | yes | Required when `type = user` |
| groupId | UUID | yes | Required when `type = group` |

**Unique**: `(requestId, type, userId, groupId)` (NULLS NOT DISTINCT). **Index**: `(groupId)` for group-sync lookups.

**Validation**: Users and groups must belong to the same team. At most one `everyone` row per request.

---

## AcknowledgementAudienceMember — `acknowledgement_audience_members`

One row per person per request. It survives removal and user deletion.

| Field | Type | Null | Notes |
|---|---|---|---|
| id | UUID | no | PK; also bound into the email token |
| teamId | UUID | no | |
| requestId | UUID → acknowledgement_requests | no | `ON DELETE CASCADE` |
| userId | UUID | no | No cascading FK |
| nameSnapshot | STRING | no | Name when added (FR-039) |
| emailSnapshot | STRING | yes | Email when added |
| sources | JSONB | no | `{ direct: boolean, groupIds: string[], everyone: boolean }`. Always replaced, never mutated in place |
| addedAt | DATE | no | |
| addedInRound | INTEGER | no | |
| removedAt | DATE | yes | Soft removal (owner removed, or left the group with no acknowledgement) |
| accessBlockedDocumentIds | UUID[] | no | default `{}`. Covered documents the person can't open and couldn't be granted (US6-AS4). Replaced, not mutated |

**Unique**: `(requestId, userId)`. **Indexes**: `(userId, removedAt)` for the To confirm list; `(requestId, removedAt)`.

**Derived status** (computed in SQL for the report and in `AcknowledgementStatusHelper`, never stored):
- **Left the workspace**: the user is suspended or deleted. Excluded from `audienceCount` and outstanding counts. Keeps acknowledgements.
- **Confirmed**: a non-removed acknowledgement exists for every non-removed covered document in `request.round`.
- **Overdue**: not Confirmed and `now > dueAt`.
- **Outstanding**: otherwise.
- **Per-document status**: Confirmed or Outstanding/Overdue per covered document (packs, US3-AS8).
- **`confirmedEarlierVersion`**: true when the acknowledged version's `documentUpdatedAt` is older than the document's current `updatedAt` (FR-031).

A removed member keeps their rows and appears in the report under "Removed from audience" only when they have acknowledgements. Otherwise they're hidden.

---

## Acknowledgement — `acknowledgements` (immutable)

| Field | Type | Null | Notes |
|---|---|---|---|
| id | UUID | no | PK |
| teamId | UUID → teams | no | |
| requestId | UUID | no | FK **without** cascade (`ON DELETE NO ACTION`); retained withdrawn requests are never deleted |
| audienceMemberId | UUID | no | FK, no cascade |
| userId | UUID | no | The person acknowledging |
| documentId | UUID | no | The covered document. No FK |
| round | INTEGER | no | |
| method | ENUM(`app`,`email`,`in_person`) | no | |
| versionId | UUID → acknowledged_versions | no | The version shown (app/email) or current at recording (in person) |
| typedName | STRING(255) | yes | Required when `requireTypedName` and method ∈ {app, email}. Trimmed, non-empty |
| ipAddress | STRING(45) | yes | `ctx.request.ip`. In-person: the recorder's IP |
| userAgent | STRING(512) | yes | Truncated `User-Agent` |
| recordedById | UUID | yes | In person only |
| briefingDate | DATEONLY | yes | In person only. `roundStartedAt::date ≤ briefingDate ≤ today` (FR-028) |
| createdAt | DATE | no | Acknowledged-at timestamp. No `updatedAt` or `deletedAt` |

**Unique**: `(audienceMemberId, documentId, round)` (FR-015). **Indexes**: `(requestId, round)`, `(userId)`.

**Immutability**: model hooks throw on update and destroy. A DB trigger `prevent_evidence_mutation` rejects `UPDATE` and rejects `DELETE` unless `current_setting('outline.allow_evidence_delete', true) = 'on'` (R2).

**Retention**: kept for at least 7 years. Nothing schedules deletion, and only workspace deletion removes rows.

---

## AcknowledgedVersion — `acknowledged_versions` (immutable)

A content-addressed snapshot of a document version that at least one acknowledgement refers to, or that was current at export.

| Field | Type | Null | Notes |
|---|---|---|---|
| id | UUID | no | PK; the **version identifier** shown in reports and exports |
| teamId | UUID → teams | no | |
| documentId | UUID | no | No FK |
| title | STRING(255) | no | |
| content | JSONB | no | ProseMirror JSON as stored on `documents.content` |
| contentHash | STRING(64) | no | SHA-256 of canonical JSON of `{ title, content }` |
| documentUpdatedAt | DATE | no | The document's `updatedAt` for this version (the version timestamp) |
| revisionId | UUID | yes | Informational link to the nearest revision. No FK |
| createdAt | DATE | no | No `updatedAt` |

**Unique**: `(documentId, contentHash)`. Inserted with `ON CONFLICT DO NOTHING` and then selected. **Immutability**: same trigger as `acknowledgements`.

Attachments referenced by snapshot content are retained through the existing attachment-to-document link, and are also inlined into the export HTML at export time. Attachment retention beyond document deletion isn't guaranteed by this feature: text is the evidence.

---

## AcknowledgementDelivery — `acknowledgement_deliveries`

A ledger of acknowledgement emails, used for exactly-once delivery and the daily cap (R11).

| Field | Type | Null | Notes |
|---|---|---|---|
| id | UUID | no | PK |
| teamId | UUID | no | |
| requestId | UUID | no | `ON DELETE CASCADE` |
| audienceMemberId | UUID | no | `ON DELETE CASCADE` |
| round | INTEGER | no | |
| kind | ENUM(`first`,`reminder`,`nudge`) | no | |
| slot | STRING(32) | no | `first`, `due-3d`, `due`, `week-<n>`, `nudge-<yyyy-mm-dd>` |
| deliveredOn | DATEONLY | no | Recipient-local calendar date |
| suppressed | BOOLEAN | no | true when the daily cap consumed the slot without sending |
| createdAt | DATE | no | |

**Unique**: `(audienceMemberId, round, slot)`; partial unique `(audienceMemberId, deliveredOn) WHERE suppressed = false`.

---

## Changes to existing models

### UserMembership — `user_permissions`
- **New column**: `acknowledgementRequestId UUID NULL → acknowledgement_requests ON DELETE SET NULL`, indexed. It marks a view grant made by a request (FR-010, FR-012).
- **Presenter** (`presentMembership`): includes `acknowledgementRequestId`, so the sharing panel can label the grant.
- **Revocation**: deletes only rows `WHERE acknowledgementRequestId = :id AND userId = :userId`.

### Team preferences — `shared/types/team.ts`
- `TeamPreference.PolicyAcknowledgements` (boolean, default `true`), with the matching `TeamPreferences` entry and default in `TeamPreferenceDefaults`.

### PlanFeature — `shared/types/plans.ts`
- `PlanFeature.PolicyAcknowledgements`. Business and Enterprise include it automatically.

### FileOperationFormat — `shared/types/fileOperations.ts`
- `AcknowledgementEvidence = "acknowledgement-evidence"`. `FileOperationOptions` gains `acknowledgementRequestId?: string`.

### NotificationEventType — `shared/types/notifications.ts`
- `RequestAcknowledgement = "acknowledgements.requested"`. App and chat channels are on by default. The email channel is off and not user-selectable, because the dedicated email is always sent (FR-021).

### Event names — `server/types.ts`
- `AcknowledgementRequestEvent`: `acknowledgementRequests.create | update | reask | close | withdraw | export`. `data` includes the changed fields, `round` and `closedReason`.
- `AcknowledgementEvent`: `acknowledgements.create` (`data.method`, `round`, `documentId`) and `acknowledgements.record_in_person` (`data.count`).
- `documents.add_user` and `documents.remove_user` events from grants and revocations carry `data.acknowledgementRequestId`.

### Env — `server/env.ts`
- `POLICY_ACKNOWLEDGEMENTS_ENABLED` (boolean, default `true`).

---

## Workspace deletion

`server/commands/teamPermanentDeleter.ts` runs `SET LOCAL outline.allow_evidence_delete = 'on'` in its transaction. Before it destroys the team, it deletes from `acknowledgements`, `acknowledged_versions`, `acknowledgement_deliveries`, `acknowledgement_audience_members`, `acknowledgement_request_targets`, `acknowledgement_request_documents` and `acknowledgement_requests`, in FK-safe order and scoped by `teamId`.
