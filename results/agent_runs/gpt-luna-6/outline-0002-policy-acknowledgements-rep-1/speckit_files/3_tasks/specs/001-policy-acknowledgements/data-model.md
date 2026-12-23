# Data Model: Policy Acknowledgements

The schema uses UUID primary keys and the repository's Sequelize model conventions. Foreign keys to deletable users/documents must not cascade-delete evidence. Where a referenced record can disappear, retain the UUID as historical data where possible and store display snapshots; nullable live relations may use `SET NULL`.

## Entities

### AcknowledgementRequest

One request for a root published document, owned by a user in a workspace.

| Field | Purpose / constraints |
| --- | --- |
| `id`, `teamId` | Request identity and tenant boundary. |
| `rootDocumentId`, `ownerId` | Root policy document and requester; retain snapshots if the live records are removed. |
| `state` | `open`, `closed`, or `withdrawn`; only `open` is actionable. A withdrawn request has no responses. |
| `createdAt`, `dueAt`, `closedAt`, `withdrawnAt` | Request lifecycle; default `dueAt` to 14 days after creation. |
| `message`, `requireTypedName`, `includeNested` | Owner-selected request settings. |
| `currentRoundNumber` | Monotonically increasing round number, starting at 1. |
| `rootDocumentTitleSnapshot`, `ownerNameSnapshot` | Stable history and export labels after deletion or rename. |

**Rules**: Unique partial index on `rootDocumentId` where `state = 'open'`; creation/update/expansion resolves the entire audience and checks the 10,000-person limit in one transaction. Closing is allowed by an owner/admin or the scheduled close task after the due date plus 30 days. An owner/admin may update audience/message/due date or start a new round. A request with responses cannot transition to `withdrawn`.

### AcknowledgementCoveredDocument

The set of documents that make up the policy pack for a request.

| Field | Purpose / constraints |
| --- | --- |
| `id`, `requestId`, `documentId` | Request/document association; unique per request/document. |
| `documentTitleSnapshot`, `documentSlugSnapshot` | Report labels when the live document is unavailable. |
| `position`, `isRoot` | Stable display ordering and root marker. |
| `accessGrantActive` | Whether active audience read grants are in force; request/recipient eligibility remains the authority for access. |

At creation, include the root and, when selected, all nested documents. Each covered document gets an independent response per audience member and round. A content edit does not alter past responses or start a new round.

### AcknowledgementRound

A confirmation cycle within a request.

| Field | Purpose / constraints |
| --- | --- |
| `id`, `requestId`, `number` | Unique `(requestId, number)`. |
| `createdAt`, `createdById` | Time and actor starting the round. |
| `audienceSnapshotAt` | Time at which the current eligible audience becomes outstanding for this round. |

Starting a round preserves earlier responses and makes all currently eligible audience entries outstanding for every covered document. `currentRoundNumber` points at the active round.

### AcknowledgementAudienceMember

One deduplicated person in one request's historical/current audience.

| Field | Purpose / constraints |
| --- | --- |
| `id`, `requestId`, `userId` | Unique `(requestId, userId)`; retain the user UUID after account deletion where schema policy permits. |
| `emailSnapshot`, `nameSnapshot` | Address/name used for delivery and historical reports. |
| `eligibleFrom`, `eligibleUntil` | Overall active eligibility interval. It remains active while at least one selected source still includes the person. |
| `leftWorkspaceAt`, `removedAt` | Distinguish a departed account from an audience removal. |

Current status is derived from request state, current round responses, eligibility interval, account suspension/deletion, and due date. `confirmed`, `outstanding`, `overdue`, `left`, and `removed` are report states, not mutable response fields. Suspended/deleted accounts are not outstanding.

### AcknowledgementAudienceSource and AcknowledgementAudienceSourceMember

Record the selection provenance and intervals that include a person.

| Field | Purpose / constraints |
| --- | --- |
| Source: `id`, `requestId`, `kind`, `sourceId` | `kind` is `user`, `group`, or `everyone`; only user/group have `sourceId`. Unique by request/kind/source. |
| Source-member: `sourceId`, `audienceMemberId`, `activeFrom`, `activeUntil` | Captures when each direct/group source contributes eligibility. |

Everyone is expanded into members at request creation and does not dynamically include later workspace joiners. Group membership events add/remove source-member intervals while a request is open. A person selected through several sources has one audience row; ending one source does not end overall eligibility while another source remains active.

### AcknowledgementResponse

An immutable confirmation for a person, one covered document, and one round.

| Field | Purpose / constraints |
| --- | --- |
| `id`, `requestId`, `roundId`, `coveredDocumentId`, `audienceMemberId` | Unique `(roundId, coveredDocumentId, audienceMemberId)`. |
| `userId`, `responderNameSnapshot`, `responderEmailSnapshot` | Historical subject identity; user may be null after deletion, snapshots remain. |
| `respondedAt`, `method` | Method is `in_app`, `email_link`, `in_person`, or `sheet_import`. |
| `documentRevisionId`, `revisionCreatedAt` | Revision observed/acknowledged, captured at response time. |
| `typedName` | Required only when request requires it; may be empty/absent otherwise. |
| `recorderUserId`, `recorderNameSnapshot`, `briefingDate` | Set for in-person records; identifies the authorized group manager and briefing date. |
| `ipAddress`, `browserDetails` | Captured when available; never used as authentication credentials. |
| `retentionUntil` | Seven years after `respondedAt`; eligible only for retention cleanup after expiry. |

No update or delete operation is exposed for a response. Repeated or concurrent confirmations return the row winning the unique-key insert. Account/document deletion must preserve the response and snapshots.

### AcknowledgementLinkCredential

Per-member bearer link used by email confirmation.

| Field | Purpose / constraints |
| --- | --- |
| `id`, `requestId`, `audienceMemberId` | Scope credential to one request/member. |
| `tokenHash` | Unique hash of a cryptographically random token; raw token exists only in the outbound URL. |
| `createdAt`, `revokedAt` | Credential is usable only while the request remains open and the member is outstanding. |

Email links identify the named audience member even if forwarded. Do not log bearer values. Requests that close or are withdrawn invalidate credentials without deleting response history.

### AcknowledgementReminderDelivery

Idempotency record for automated and owner-triggered reminders.

| Field | Purpose / constraints |
| --- | --- |
| `requestId`, `audienceMemberId`, `scheduledForDate`, `kind` | Unique per request/member/date to enforce at most one reminder per member/day. |
| `sentAt`, `deliveryState` | Track successful, pending, and failed delivery for safe retry. |

The task rechecks request state and outstanding eligibility immediately before sending. Request/reminder fan-out is scheduled after the transaction commits.

### AcknowledgementEvidenceExport

Async export request and result; implementation may extend/reuse the existing `FileOperation` lifecycle.

| Field | Purpose / constraints |
| --- | --- |
| `id`, `requestId`, `requestedById` | Tenant-scoped owner/admin request. |
| `state`, `requestedAt`, `completedAt`, `expiresAt` | Queued/running/complete/error lifecycle and download retention. |
| `storageKey`, `error` | Private ZIP object key and safe failure status. |
| `exportedAt`, `coveredDocumentIds` | Defines the export-time policy content and covered documents included in the ZIP. |

The ZIP contains one CSV row per audience member, with per-covered-document status/response fields represented in grouped or repeated document columns, and a PDF rendered from each covered policy's current content at export time. The response and audience data uses stored history/snapshots for the requested round and remains access-controlled after request closure.

## Workspace setting and entitlement

Add a workspace preference for acknowledgements, defaulting to enabled for eligible workspaces. Add a `PlanFeature` entitlement for Business/Enterprise cloud workspaces; self-hosted installations bypass plan gating. Apply provider staged availability separately. Disabling the preference hides active banners and pauses reminders but does not delete requests, responses, reports, or exports.

## Key relationships

```text
Team 1 ── * AcknowledgementRequest 1 ── * CoveredDocument
                    │                         │
                    ├── * Round                └── * Response
                    ├── * AudienceMember ─────────┘
                    │         ├── * SourceMember ── 1 AudienceSource
                    │         ├── * LinkCredential
                    │         └── * ReminderDelivery
                    └── * EvidenceExport
```
