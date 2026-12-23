# Data Model: Policy Acknowledgements

This model is implemented in PostgreSQL using Sequelize models and migrations. The request aggregate owns a captured document scope, rounds, live audience projection, and immutable acknowledgement evidence.

## AcknowledgementRequest

One owner-managed policy cycle for a root document.

| Field | Type | Rules |
|---|---|---|
| id | UUID | Primary key |
| teamId | UUID | Required workspace scope |
| rootDocumentId | UUID | Required; retain scalar ID if source document is later deleted |
| createdById | UUID nullable | Request owner; preserve a display snapshot when account is removed |
| status | enum | `open`, `closed`, `withdrawn`; withdrawn requests are deleted by the explicit withdrawal command |
| dueAt | timestamp | Required; defaults to creation + 14 calendar days |
| message | text nullable | Owner text shown in notices and email |
| requireTypedName | boolean | Required option |
| currentRoundNumber | integer | Starts at 1 and increases atomically |
| closedAt | timestamp nullable | Set on explicit or automatic closure |
| createdAt / updatedAt | timestamps | Standard model timestamps |

**Relationships**: belongs to Team; has captured covered documents, source selections, resolved recipients, rounds, and responses. Only one open request may cover a given document. Store active coverage in the covered-document relation and enforce a unique partial index on active `documentId`; deactivate coverage in the same transaction that closes a request.

## AcknowledgementRequestDocument

Request-time snapshot of one covered document, including the root and selected nested documents.

| Field | Type | Rules |
|---|---|---|
| requestId | UUID | Required request relation |
| documentId | UUID | Required stable identifier; do not cascade-delete evidence relationship |
| titleSnapshot | string | Captured title for report/export if the source is deleted |
| active | boolean | True while request open; supports one-open-request-per-document constraint |
| order | integer | Stable presentation order within the pack |

Primary/unique key: `(requestId, documentId)`. Snapshot scope does not expand when new descendants are later added.

## AcknowledgementRound

An immutable attestation cycle within a request.

| Field | Type | Rules |
|---|---|---|
| id | UUID | Primary key |
| requestId | UUID | Required request relation |
| number | integer | Starts at 1; unique with requestId |
| startedById | UUID nullable | Owner/admin actor; display snapshot retained if removed |
| startedAt | timestamp | Required |

A new round leaves earlier round records intact and resets current eligibility/status without editing older responses.

## AcknowledgementRoundRecipient

Frozen membership of a recipient in a specific round. This is required because later group changes must not rewrite the audience or outstanding statuses of earlier rounds.

| Field | Type | Rules |
|---|---|---|
| id | UUID | Primary key |
| roundId | UUID | Required round relation |
| recipientId | UUID | Required request-level recipient relation |
| eligible | boolean | Current-round eligibility; can become false when a person leaves all matching sources before responding |
| addedAt | timestamp | Required |
| removedAt | timestamp nullable | Set when current eligibility ends |

Unique key: `(roundId, recipientId)`. On a group join or audience edit, add newly eligible people to the current round and send the initial request. On a group leave, mark the current round recipient ineligible only if no active source still includes them; retain the row and any response. Starting another round creates fresh round-recipient rows from the current resolved audience. Earlier round recipient rows are never rewritten by later source changes.

## AcknowledgementAudienceSource

One selected audience selector. Supports combination and preserves how a recipient entered the request.

| Field | Type | Rules |
|---|---|---|
| id | UUID | Primary key |
| requestId | UUID | Required request relation |
| sourceType | enum | `user`, `group`, `everyone` |
| userId | UUID nullable | Set only for `user` |
| groupId | UUID nullable | Set only for `group` |

Validate that selector fields match `sourceType`; deduplicate equal sources. `everyone` resolves active members, viewers, and guests, excluding suspended/deleted accounts.

## AcknowledgementRecipient

Deduplicated person-level projection for the request. Add indexes on `(requestId, userId)` and current eligibility fields for report/reminder scans.

| Field | Type | Rules |
|---|---|---|
| id | UUID | Primary key |
| requestId | UUID | Required request relation |
| userIdentity | UUID/string | Required stable identity value used for uniqueness even after account deletion |
| userId | UUID nullable | Live account when available; clear or null this association if the account is removed |
| nameSnapshot / emailSnapshot | string | Preserve identity for retained evidence and report rows |
| firstAddedAt | timestamp | Required |
| removedAt | timestamp nullable | Set when no selected source includes a recipient; a prior confirmer remains reportable |
| emailTokenDigest | string nullable | Digest of recipient capability; never store raw token |
| lastReminderAt | timestamp nullable | Supports at-most-one-per-day check |

Unique key: `(requestId, userIdentity)`. Preserve a recipient after source removal if they have a response in any round; ineligible former members without responses do not count as outstanding. Maintain current eligibility on `AcknowledgementRoundRecipient`, not the request-level identity row.

## AcknowledgementRecipientSource

Projection linking a resolved recipient to each active audience source that includes them. This supports overlap deduplication, membership-change reconciliation, and group report filtering.

| Field | Type | Rules |
|---|---|---|
| recipientId | UUID | Required recipient relation |
| sourceId | UUID | Required `AcknowledgementAudienceSource` relation |
| active | boolean | Whether this source currently includes the recipient |
| groupNameSnapshot | string nullable | Group label for durable report filtering/display if the source is later removed |

Unique key: `(recipientId, sourceId)`. A person remains eligible while at least one linked source is active. Everyone source resolution includes active members, viewers, and guests.

## Acknowledgement

Immutable proof that one recipient confirmed one covered document in one round.

| Field | Type | Rules |
|---|---|---|
| id | UUID | Primary key |
| requestId / roundId / recipientId / roundRecipientId | UUID | Required relations; roundRecipientId scopes the evidence to that round's frozen audience |
| documentId | UUID | Covered document stable identifier |
| userId | UUID nullable | Live user when available; preserve user/name/email snapshots |
| userNameSnapshot / userEmailSnapshot | string | Identity as recorded |
| revisionId | UUID/string | Durable scalar identifier for the revision confirmed; deliberately not cascading FK |
| revisionCreatedAt | timestamp nullable | Revision time captured for evidence |
| confirmedAt | timestamp | Required server timestamp |
| method | enum | `in_app`, `email`, `in_person` |
| typedName | string nullable | Required when request requires it for self-confirmation; null for other flows unless supplied |
| recorderId | UUID nullable | Required for in-person method; recorder identity snapshot also retained |
| recorderNameSnapshot | string nullable | Report attribution for in-person entry |
| briefingDate | date nullable | Required for in-person method |
| ipAddress / userAgent | string nullable | Captured when available; visible only to owner/admin |

Unique key: `(roundRecipientId, documentId)` to prevent duplicate writes under retries/concurrent confirmations. Validate method-dependent fields in commands and at the API boundary. Retain ordinary evidence for seven years; withdrawal transaction explicitly removes all dependent rows.

## Evidence export

Use existing `FileOperation` as the export job and download record, extended with an acknowledgement export format and request ID in typed options. Use its state machine (`creating`, `uploading`, `complete`, `error`, `expired`), private storage key, redirect authorization, and existing expiry. A worker uses `pdfmake` 0.3 to render covered documents from an Outline-content-to-document-definition adapter, and writes one CSV row per current audience recipient. The PDF represents covered documents as of export time. The request and report remain queryable after closure, so a fresh export can be generated later.

## Workspace setting and entitlement

Add an acknowledgement-enabled team preference, editable only by workspace administrators. Enforce hosted Business/Enterprise eligibility at server policy/command entry points and allow self-hosted editions. Disabled workspaces preserve request, audience, and acknowledgement rows while suppressing banners and reminder delivery. Re-enable behavior resumes only still-open requests and recalculates due/overdue state.

## State transitions

- Request: `open -> closed` by owner/admin or after due date + 30 days; `open -> withdrawn` only through explicit deletion/withdrawal. Closed is terminal.
- Round: append a higher-numbered round while the request is open; previous rounds are immutable.
- Recipient eligibility: a request-level recipient is included through one or more active source links. Each round snapshots recipients into round-recipient rows; current-round eligibility is active when any source still resolves and the workspace user is active. Preserve historical round membership and responses for reporting.
- Response: absent -> one immutable response per recipient/document/round. Repeat confirmation returns the existing response. Closed/withdrawn requests reject new responses.
- Export: `creating -> uploading -> complete`, or `error`; file operation later expires under existing storage policy.
