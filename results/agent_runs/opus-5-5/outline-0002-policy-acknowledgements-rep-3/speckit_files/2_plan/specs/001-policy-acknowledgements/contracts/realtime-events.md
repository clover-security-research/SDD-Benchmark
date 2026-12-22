# Contract: Websocket events and audit events

## Websocket (`server/queues/processors/WebsocketsProcessor.ts`)

| Event emitted | Rooms | Payload | Trigger |
|---|---|---|---|
| `acknowledgementRequests.progress` | `getDocumentEventChannels(event, rootDocument)` | `{ id, documentId, state, round, audienceCount, confirmedCount, overdueCount }`. Aggregates only. | `acknowledgements.create`, `acknowledgements.record_in_person`, `acknowledgement_requests.reask` and `.update` |
| `acknowledgementRequests.update` | Same document channels | The same aggregate payload plus `dueAt`, `message`, `state`, `requireTypedName` and `coveredDocumentIds` | `.create`, `.update`, `.close`, `.withdraw` |
| `acknowledgements.create` | `user-<subjectUserId>` only | The person's own Acknowledgement (no IP or user agent) and `progress` | Every recorded confirmation for that person |

**Privacy invariant (FR-028, SC-005)**:

- No websocket payload contains another person's id, name, status, typed name, method, IP address or user agent.
- Owners and admins viewing the Report panel refetch `acknowledgementRequests.report`, debounced by 1 s, when they receive `acknowledgementRequests.progress` for the open request.
- This is covered by `WebsocketsProcessor.test.ts`. The test asserts the payload keys and that `user-<id>` is the only room for personal payloads.

**Latency**: the events are emitted from the processor queue after commit, which is the same path as other entities. The target is under 5 s (SC-006).

## Audit events (`events` table, visible to admins in the audit log)

| name | modelId | data |
|---|---|---|
| `acknowledgement_requests.create` | requestId | `{ documentId, audienceCount, dueAt, requireTypedName, includeChildDocuments }` |
| `acknowledgement_requests.update` | requestId | `changes` covering the audience, `dueAt`, `message` and coverage |
| `acknowledgement_requests.reask` | requestId | `{ round }` |
| `acknowledgement_requests.close` | requestId | `{ reason }` |
| `acknowledgement_requests.withdraw` | requestId | `{ revokedAccessCount }` |
| `acknowledgement_requests.nudge` | requestId | `{ queued }` |
| `acknowledgement_requests.export` | requestId | `{ fileOperationId }` |
| `acknowledgement_requests.access_granted` / `.access_revoked` | requestId | `{ userId, documentId, membershipId }` |
| `acknowledgements.create` | acknowledgementId | `{ requestId, documentId, round, method }`. `userId` is the subject, and the actor is the request user or the addressed person for email. |
| `acknowledgements.record_in_person` | requestId | `{ count, userIds, briefingDate, sheetSha256? }` |

Events created by cron or processors use `actorId = request.createdById`, with `data.automatic = true`.
