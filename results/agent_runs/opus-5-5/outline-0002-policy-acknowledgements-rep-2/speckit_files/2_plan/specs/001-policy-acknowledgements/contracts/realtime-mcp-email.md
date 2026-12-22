# Contract: Live updates, MCP tools, emails, notifications and audit events

**Feature**: `001-policy-acknowledgements` | Decisions in [../research.md](../research.md) R13, R15, R16, R20.

## WebSocket events (socket.io, `WebsocketsProcessor`)

| Event | Rooms | Payload | Trigger |
|---|---|---|---|
| `acknowledgementRequests.update` | `getDocumentEventChannels(event, document)` for the root document and each covered document | `{ id, documentId, documentIds, state, currentRound, dueAt, progress: { confirmed, total } }`. **No per-person data** | create, update, new_round, close, withdraw, confirm, record_in_person, audience change |
| `acknowledgements.myStatus` | `user-<userId>` of the affected person only | `{ requestId, myStatus }` | that person's confirmation (any method), or being added to or removed from the audience |
| `acknowledgementRequests.delete` | the same as `.update` | `{ id }` | withdraw (clients drop the request from audience views; owners refetch) |

Clients:
- `AcknowledgementRequestsStore` merges the aggregate payload, so progress updates live (FR-039, SC-007 ≤ 5 s).
- The Report component listens for `acknowledgementRequests.update` with its id and refetches `acknowledgementRequests.report` (debounced 1 s). Per-person data therefore only reaches owners and admins through the authorised endpoint (R15).

## MCP tools (`server/mcp/tools/acknowledgements.ts`)

| Tool | Scope check | Input | Output |
|---|---|---|---|
| `list_acknowledgement_requests` | `acknowledgementRequests.list` | `{ outstanding?: boolean (default true), documentId?: string, offset?, limit? ≤ 100 }` | Array of `AcknowledgementRequestPresented` (same presenter and visibility as REST) plus each request's document URL |
| `get_acknowledgement_request` | `acknowledgementRequests.info` | `{ id?: string, documentId?: string }` | One `AcknowledgementRequestPresented`. Per-person data is not included, even for owners. Owners are told to open the Report in Outline |

Annotations: `readOnlyHint: true`, `destructiveHint: false`. There is **no** confirm tool (FR-016, FR-050).

## Emails (`server/emails/templates/`)

| Template | To | Subject | Content | Unsubscribe |
|---|---|---|---|---|
| `AcknowledgementRequestEmail` | each audience member (start, added, new round) | `Please confirm: <title> (due <date>)` | requester name, message (plain text), due date, first 600 plain-text characters of the root document, **Open policy** (`<team.url><document.path>`) and **Acknowledge** (personal link). Packs also list the covered titles | none, transactional (FR-028) |
| `AcknowledgementReminderEmail` | outstanding members (slot or nudge) | `Reminder: please confirm <title> (due <date>)` / `Overdue: please confirm <title>` | the same blocks plus "You have not confirmed yet" | none |
| `AcknowledgementOwnerNoticeEmail` | requester (fallback: the owners who last updated the request) | `Some people can't open <title>` | count and names of members flagged No access after a group join (FR-011) | standard notification settings |

`beforeSend` reloads the member and request and returns `false` when the email no longer applies: the member was removed, the user is suspended or deleted, the request is not open, the round changed, the person has already confirmed (reminders only) or the feature is unavailable. Dates are formatted in the recipient's time zone.

## In-app notifications

- `NotificationEventType.RequestAcknowledgement = "acknowledgement_requests.create"`, default on. It has its own toggle in notification settings, which controls app and chat delivery only (FR-029). Emails are sent separately and always.
- The notification links to the document. Its body reads "<requester> asked you to read and confirm <title> by <date>".
- When a request is closed, withdrawn, or the person confirms, existing notifications for it are archived (`archivedAt`) through the existing revoke processor pattern.

## Audit events (`server/types.ts`)

| name | modelId | data |
|---|---|---|
| `acknowledgement_requests.create` | requestId | `{ documentId, audienceSize, dueAt, includeNestedDocuments, requireTypedName, grantedAccessCount }` |
| `acknowledgement_requests.update` | requestId | `{ changes: string[], added: number, removed: number }` |
| `acknowledgement_requests.new_round` | requestId | `{ round }` |
| `acknowledgement_requests.close` | requestId | `{ reason: "manual" \| "expired" \| "document_archived" \| "document_deleted" }` |
| `acknowledgement_requests.withdraw` | requestId | `{ revokedGrants: number }` |
| `acknowledgement_requests.nudge` | requestId | `{ sent: number }` |
| `acknowledgement_requests.export` | requestId | `{ fileOperationId }` |
| `acknowledgements.confirm` | requestId | `{ method: "in_app" \| "email", round, documentIds }` (actor = respondent) |
| `acknowledgements.record_in_person` | requestId | `{ count, round, source: "picker" \| "csv" }` (actor = recorder) |

All events carry `teamId`, `actorId`, `documentId` and `ip`, are visible in the admin audit log (FR-047) and never include typed names.
