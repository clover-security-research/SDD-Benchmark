# Data Model: Policy Acknowledgements

The model is relational and team-scoped. Persistent evidence uses nullable foreign keys with deletion-safe snapshots; no request, audience, response, export, or audit record is cascade-deleted with a user, group, or document. Exact column names are implementation details, but the invariants below are required.

## Entities

### AcknowledgementRequest

Represents one policy workflow and its current configuration.

- `id`, `teamId`, `ownerUserId` (nullable reference), `ownerNameSnapshot`
- `primaryDocumentId` (nullable reference), `primaryDocumentTitleSnapshot`, `primaryDocumentUrlSnapshot`
- `status`: `open`, `closed`, or `withdrawn`
- `dueAt`, optional `message`, `requiresTypedName`, `includeNestedDocuments`
- `currentRoundId`, `createdAt`, `updatedAt`, `closedAt`, `withdrawnAt`
- `createdAt` is also the resolution time for the Everyone source.

**Rules**: Creation requires an active published non-template, non-archived primary document and an authorized editor or workspace administrator. Only one open workflow can cover a given document. Withdrawal is allowed only when no response exists. Closed and withdrawn workflows remain reportable to authorized owners and administrators. Updating the audience, due date, or message changes the open request but does not mutate existing responses.

### AcknowledgementAudienceSource

Records each configured audience source for a request.

- `id`, `requestId`
- `kind`: `user`, `group`, or `everyone`
- `userId` or `groupId` (nullable reference, depending on `kind`)
- `labelSnapshot`, `createdAt`, optional `removedAt`

**Rules**: Overlapping sources are allowed. Everyone resolves to active workspace users at request creation and does not include later workspace joiners. Group sources remain live while the request is open. Soft-deleted source records remain available for audit history.

### AcknowledgementCoveredDocument

Represents a document in the policy or policy pack.

- `id`, `requestId`, `documentId` (nullable reference), `isPrimary`
- `titleSnapshot`, `urlSnapshot`, optional `deletedAt`
- Unique key on `(requestId, documentId)` while the foreign key is present.

**Rules**: Store the primary document and, when requested, every eligible published, active, non-template descendant. Revalidate documents under transaction before creating the request. Lock all covered document rows in deterministic ID order and reject if any is already covered by another open request. Deletion or archival never removes response/report history.

### AcknowledgementAudienceMember

One deduplicated person in a request's audience.

- `id`, `requestId`, `userId` (nullable reference)
- `nameSnapshot`, `emailSnapshot`, `joinedAt`, optional `leftAt`, `leftReason`
- Relation to the sources that currently or historically include the person.

**Rules**: Unique active workspace user per request. Direct and overlapping group selections resolve to one member. New included-group members are added while open and notified; removed group membership removes an unconfirmed member from the current audience. A confirmed member remains represented for that round. Suspended, deleted, or departed people are shown as having left and excluded from outstanding counts; response snapshots remain.

### AcknowledgementAudienceMemberSource

Join record between a deduplicated audience member and one source.

- `audienceMemberId`, `sourceId`, `addedAt`, optional `removedAt`
- Unique key on `(audienceMemberId, sourceId)`.

**Rules**: A member stays active in the request if any current source still includes them. The row provides provenance for audience reporting and manager eligibility checks.

### AcknowledgementRound

Represents one request pass.

- `id`, `requestId`, `number`, `startedAt`, `startedByUserId` (nullable reference), `startedBySnapshot`
- Unique key on `(requestId, number)`.

**Rules**: New rounds increment `number` and preserve earlier round recipients and responses. Re-asking snapshots the full current audience into the new round. Ordinary document edits do not create rounds.

### AcknowledgementRoundRecipient

Snapshots one audience member's eligibility in a specific round.

- `id`, `roundId`, `audienceMemberId`, `addedAt`, optional `removedAt`, `removedReason`
- `emailTokenHash` (nullable), `emailTokenIssuedAt`, optional `emailTokenRevokedAt`
- Unique key on `(roundId, audienceMemberId)`.

**Rules**: The current round is extended for new included-group members. Historical round membership does not change. Store only the hash of a random bearer token; it is valid only while the request and round are open and the recipient is eligible. Token verification uses constant-time comparison.

### AcknowledgementResponse

Immutable response for one recipient and covered document.

- `id`, `roundId`, `roundRecipientId`, `audienceMemberId`, `coveredDocumentId`
- `userId` (nullable reference), `respondentNameSnapshot`, `respondentEmailSnapshot`
- `confirmedAt`, `method`: `app`, `email`, or `in_person`
- `typedName` (nullable), `recorderUserId` (nullable reference), `recorderNameSnapshot` (nullable), `briefingDate` (nullable)
- `policyRevisionId` (nullable reference), `policyVersionSnapshot`, `policyContentHash`
- `ipAddress` and `userAgent` (nullable, capture only when available)
- Unique key on `(roundId, roundRecipientId, coveredDocumentId)`.

**Rules**: Insert-only after validation; repeated confirmation returns the existing response and cannot overwrite it. A response must target the current open round and an eligible recipient/document. Typed name is required when configured. App/email confirmation is attributed to the round recipient; in-person confirmation additionally records the authorized manager and briefing date. Keep the identifying snapshots and version hash so evidence survives related record deletion.

### AcknowledgementReminderDelivery

Idempotency record for a sent initial request, reminder, or nudge.

- `id`, `requestId`, `roundId`, `roundRecipientId`, `kind`, `scheduledFor`, `sentAt`
- Unique key on `(roundRecipientId, kind, scheduledFor)`.

**Rules**: Queue retries cannot send the same scheduled delivery more than once. At send time, recheck open request, current round, outstanding response state, recipient membership/suspension, and workspace setting. Nudge deliveries use a distinct `kind` and include only outstanding recipients.

### AcknowledgementAuditEvent

Durable feature audit record for lifecycle actions.

- `id`, `teamId`, `requestId`, optional `roundId`, optional `actorUserId`
- `actorNameSnapshot`, `action`, `occurredAt`, safe structured `metadata`
- Optional request/covered-document snapshot fields for events that outlive those records.

**Rules**: Append events for create, update, app/email/in-person confirmation, re-ask, close, withdraw, and export. Do not copy typed names, IP addresses, bearer tokens, or response payloads into generic event metadata. Retain audit rows at least as long as the associated workflow evidence.

### AcknowledgementExport

Tracks an asynchronous evidence ZIP request.

- `id`, `requestId`, optional `roundId` (all rounds when omitted), `requestedByUserId` (nullable reference), `requesterNameSnapshot`
- `status`: `pending`, `processing`, `complete`, or `failed`
- `storageKey` (nullable), `createdAt`, `completedAt`, `expiresAt` (nullable), `failureCode` (nullable)

**Rules**: The ZIP contains a CSV row for each audience member in each selected round, including outstanding/left state and available response evidence, plus a PDF of the policy as it reads when the export task renders it. Each response row identifies its acknowledged policy version. Download is authorized server-side and the requester is notified when ready.

## Relationships

```text
AcknowledgementRequest 1 ── * AcknowledgementAudienceSource
AcknowledgementRequest 1 ── * AcknowledgementAudienceMember
AcknowledgementAudienceMember * ── * AcknowledgementAudienceSource
AcknowledgementRequest 1 ── * AcknowledgementCoveredDocument
AcknowledgementRequest 1 ── * AcknowledgementRound
AcknowledgementRound 1 ── * AcknowledgementRoundRecipient
AcknowledgementRoundRecipient 1 ── * AcknowledgementResponse (one per covered document)
AcknowledgementCoveredDocument 1 ── * AcknowledgementResponse
AcknowledgementRequest 1 ── * AcknowledgementAuditEvent
AcknowledgementRequest 1 ── * AcknowledgementExport
```

## State transitions

```text
Request: open ──close──> closed
Request: open ──withdraw (only when no responses exist)──> withdrawn
Round:   active ──re-ask──> historical; a new active round is created
Export:  pending ──worker claim──> processing ──success──> complete
Export:  pending/processing ──failure──> failed
```

Requests do not reopen after closure. A closed request cannot receive new responses. Disabling the workspace feature suppresses banners and delivery but does not change request, round, response, audit, or export records.

## Indexes and retention

- Index requests by `(teamId, status, dueAt)` for reminder and closure sweeps.
- Index audience sources by `(kind, groupId)` for dynamic group reconciliation; index members by `(requestId, userId)` and `(requestId, leftAt)` for lookup and reporting.
- Index current round recipients by `(roundId, removedAt)` and response uniqueness as specified above.
- Index responses by `(audienceMemberId, confirmedAt)` and `(coveredDocumentId, roundId)` for per-person and per-document progress.
- Index reminders by scheduled date and request state; retain the unique idempotency key.
- Index exports by `(requestedByUserId, createdAt)` and `(status, createdAt)`.
- Keep requests and responses for at least seven years after associated response creation. Store IP and browser details only when available, and expose them only to authorized owners and workspace administrators. Cleanup must never cascade-delete immutable response evidence or its required snapshots.
