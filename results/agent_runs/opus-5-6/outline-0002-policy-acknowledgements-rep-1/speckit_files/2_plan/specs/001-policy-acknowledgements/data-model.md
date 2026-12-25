# Data Model: Policy Acknowledgements

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new tables have a UUID `id`, `createdAt` and `updatedAt`. "No FK" columns are deliberate, see [R2](./research.md#r2-evidence-that-survives-deletion-fr-055-to-fr-057-d9). `teamId` always cascades from `teams`.

```text
AcknowledgementRequest ─┬─< AudienceSource
                        ├─< AccessGrant
                        └─< Round ─┬─< RoundDocument ─┐
                                   └─< Recipient ─────┴─< Response >── Version ──< VersionAttachment >── Attachment
```

## acknowledgement_requests

| Column | Type | Notes |
|---|---|---|
| teamId | uuid FK | |
| documentId | uuid, no FK | Document the request was started on |
| documentTitle | string | Kept current until the document is permanently deleted |
| createdById, createdByName | uuid no FK, string | Starting owner |
| message | string(1000), null | Plain text |
| requireTypedName | boolean | Fixed after creation |
| includeChildDocuments | boolean | Policy pack |
| state | `open` \| `closed` \| `withdrawn` | |
| currentRound | integer | Starts at 1 |
| closesAt | timestamptz | Due date + 30 days |
| closedAt, closedById | null | `closedById` null means automatic |
| withdrawnAt, withdrawnById, withdrawnByName | null | |
| audienceDirtyAt | timestamptz, null | Set when a reconcile is needed |

**Indexes**: unique `(documentId) WHERE state = 'open'` (FR-002); `(teamId, state, createdAt)`; `(closesAt) WHERE state = 'open'`.

**State transitions**

```text
open ──close / 30 days after due──▶ closed ──withdraw──▶ withdrawn
  │                                                         ▲
  └───────────────────────withdraw──────────────────────────┘
open ──ask everyone again──▶ open (currentRound + 1)
```

Closed and withdrawn never return to open. A request past `closesAt` is treated as closed before the hourly job stores it.

## acknowledgement_rounds

| Column | Type | Notes |
|---|---|---|
| requestId | uuid FK cascade | |
| number | integer | Unique with `requestId` |
| dueAt | timestamptz | End of the chosen day |
| timezone | string | Requester's, `UTC` if unknown |
| startedAt, startedById | | |

Two owners asking again send the round they saw. The request row is locked, and a mismatch returns a conflict (FR-038).

## acknowledgement_round_documents

Covered documents, fixed when the round starts (FR-016).

| Column | Type | Notes |
|---|---|---|
| roundId | uuid FK cascade | |
| documentId | uuid, no FK | Unique with `roundId`; also indexed alone for banners |
| title | string | At the start of the round |
| index | integer | Reading order, 0 is the main document |

*Available* means the document is published, not archived and not deleted. Only available documents count toward completion.

## acknowledgement_audience_sources

| Column | Type | Notes |
|---|---|---|
| requestId | uuid FK cascade | |
| type | `user` \| `group` \| `everyone` | |
| subjectId | uuid, null, no FK | User or group; null for everyone |
| addedById | uuid, no FK | Their sharing rights apply (FR-011, FR-013) |

**Unique**: `(requestId, type, subjectId)` with `NULLS NOT DISTINCT` semantics, implemented as a second partial unique index on `(requestId) WHERE type = 'everyone'`.

## acknowledgement_recipients

One person in one round.

| Column | Type | Notes |
|---|---|---|
| requestId, roundId | uuid FK cascade | |
| userId | uuid, no FK | Unique with `roundId` |
| name, email | string, email null | As when asked (FR-056) |
| sourceIds | uuid[] | How they were included; replaced, not mutated |
| linkNonce | string(32) | Input to the email link HMAC |
| needsAccess | boolean | |
| askedAt | timestamptz, null | Null until first asked |
| completedAt | timestamptz, null | Cache, see R12 |
| lastEmailedAt | timestamptz, null | 24 hour limit |
| lastReminderSlotAt | timestamptz, null | Reminder schedule |
| removedAt | timestamptz, null | Left the audience |

**Indexes**: `(roundId, completedAt)`; `(userId) WHERE "completedAt" IS NULL AND "removedAt" IS NULL` for **To confirm**; `(roundId, name, id)` for the report.

**Report status**, first match wins (FR-046):

1. *Left the workspace*: user suspended or deleted. Any responses are still listed (US4 scenario 3)
2. *Confirmed*: `completedAt` is set
3. *Needs access*
4. *Overdue*: `dueAt` has passed
5. *Outstanding*

A person removed from the audience without completing is marked as removed instead, and is listed only if they have a response.

**Progress** (FR-049): `confirmed / (confirmed + outstanding or overdue)`. People who completed count as confirmed even if they have since left. People who need access, left without confirming, or were removed without completing are excluded.

**Leaving the audience**: a person no longer matched by any source is removed, unless they have a response in any round (FR-010). Removal by an owner always applies, and any responses are kept and still listed (FR-006). Owner removal affects people whose `sourceIds` are all among the removed sources.

## acknowledgement_versions

Immutable text, shared by all responses to it.

| Column | Type | Notes |
|---|---|---|
| teamId | uuid FK | |
| documentId | uuid, no FK | |
| contentHash | string(64) | Unique with `documentId` |
| title, icon | string | |
| content | jsonb | Normalised ProseMirror JSON |
| headingPrefix | string, null | Display preference |
| documentUpdatedAt | timestamptz | When the text was last changed |
| lastPresentedAt | timestamptz | The only column that may change |

The first 8 characters of `contentHash` are the version label shown in the report, CSV and file names; use more if two versions in one export share them.

A daily job deletes versions with no responses that were last presented over 30 days ago.

### acknowledgement_version_attachments

`(versionId FK cascade, attachmentId FK ON DELETE RESTRICT)`, unique together. Written with the first response to the version.

## acknowledgement_responses

Permanent. The model refuses updates and deletion (FR-022).

| Column | Type | Notes |
|---|---|---|
| teamId | uuid FK | |
| requestId, roundDocumentId, recipientId, versionId | uuid FK `ON DELETE RESTRICT` | **Unique `(roundDocumentId, recipientId)`** (FR-021) |
| userId | uuid, no FK | |
| method | `app` \| `email` \| `in_person` | |
| authType | string, null | Session, API, OAuth or MCP; null for email |
| acknowledgedAt | timestamptz | |
| typedName | string(255), null | Required when set on the request, except in person |
| ip, userAgent | string, null | The recorder's for in-person |
| recordedById, recordedByName | null | In person only |
| briefingDate | dateonly, null | In person only |

Check constraint: `recordedById` and `briefingDate` are set if and only if `method = 'in_person'`. `typedName`, `ip` and `userAgent` use `@SkipChangeset`.

## acknowledgement_access_grants

| Column | Type | Notes |
|---|---|---|
| requestId | uuid FK cascade | |
| userId, documentId | uuid, no FK | Unique with `requestId` |
| membershipId | uuid, no FK | The `user_permissions` row created |
| grantedById | uuid, no FK | |
| endedAt | timestamptz, null | |
| endReason | `audience` \| `withdrawn` \| `removed_by_hand`, null | `removed_by_hand` blocks any new grant |

## Changes to existing tables

| Table | Change |
|---|---|
| user_permissions | `includeChildDocuments boolean NOT NULL DEFAULT true` |
| file_operations | `acknowledgementRequestId uuid NULL`, FK cascade, index created concurrently |

## Shared types

- `PlanFeature.PolicyAcknowledgements`, `TeamPreference.PolicyAcknowledgements`
- `NotificationEventType.RequestAcknowledgement = "acknowledgementRequests.create"`, on by default, no email channel
- `AcknowledgementRequestState`, `AcknowledgementStatus`, `AcknowledgementMethod`, `AcknowledgementAudienceType`

## Validation

| Rule | Where |
|---|---|
| Message up to 1,000 characters; typed name 1 to 255 after trimming | `shared/validations.ts`, route schema |
| Due date after today in the requester's time zone | Route schema and command |
| Audience of 1 to 10,000 distinct people | Command, before any write |
| Published, not a template, not archived, no open request | Policy, plus the unique index |
| Briefing date from the round's start day to today | Command, per row |
| CSV up to 2,000 rows and 1 MB, `email` column present | Attendance import |
