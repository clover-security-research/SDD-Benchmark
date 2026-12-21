# Contract: Live updates, assistant tools, audit events and notifications

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R11, R12, R19, R20)

## Websocket events

Emitted from `server/queues/processors/WebsocketsProcessor.ts`, handled in `app/components/WebsocketProvider.tsx`.

### `acknowledgementRequests.progress`

Sent to the document's existing channels (the same channels that receive `documents.update` for that document) whenever counts or request state change: confirm, record in person, audience change, new round, close, withdraw.

```jsonc
{
  "id": "request uuid",
  "documentId": "uuid",
  "state": "open",
  "currentRound": 1,
  "dueAt": "…",
  "progress": { "confirmed": 213, "outstanding": 47, "overdue": 0, "left": 3, "total": 260 }
}
```

**Guarantee**: this payload contains no user id, name, email, status of an individual, response, typed name or device detail. It is the same for every recipient.

Debounced to at most one message per request per second. Target: visible within 5 seconds of a confirmation at 10,000 audience members (SC-009).

### `acknowledgementRequests.update`

Sent only to `user-<userId>`: the person whose own status changed (they confirmed on another device or from the email, were recorded in person, were added to or removed from an audience, or a new round started for them).

```jsonc
{ "id": "request uuid", "documentId": "uuid" }
```

The client refetches `acknowledgementRequests.info`, which returns the person's own status. The banner and the To confirm count update from that.

### `acknowledgementRequests.delete`

Sent to the document's channels when a request is withdrawn. Payload: `{ "id": "request uuid", "documentId": "uuid" }`.

### How owners get row details

Owners and admins with the Report open receive the same `progress` event as everyone else. Their client then calls `acknowledgementRequests.responses`, which checks `readReport`. No websocket message carries another person's response to anyone.

## MCP tools

File: `server/mcp/tools/acknowledgements.ts`. Registered only when the token's scopes allow the matching API route, and only when the feature is on for the workspace.

| Tool | Scope route | Read-only | Behaviour |
|---|---|---|---|
| `list_acknowledgement_requests` | `acknowledgementRequests.list` | Yes | The user's own outstanding requests, soonest due first. Input: `offset`, `limit`. |
| `get_acknowledgement_request` | `acknowledgementRequests.info` | Yes | Input: `id` or `documentId`. Returns the same data as the API for that user, plus, for an outstanding audience member, the Markdown text of each covered document they still have to confirm and its `versionId`. |
| `confirm_acknowledgement` | `acknowledgementRequests.confirm` | No | Input: `id`, `documentId`, `versionId`, `typedName?`. Records the user's acknowledgement. |

Rules:

- Each tool calls the same command and presenter as its API route. Authorization, visibility, typed-name validation, the version check and idempotency are identical (FR-054).
- A confirmation through a tool is stored with method `integration` (FR-019).
- No tool returns other people's statuses. There are no tools for creating, managing, reporting on or exporting requests in this release.
- The description of `confirm_acknowledgement` states that it records a compliance acknowledgement in the user's name and should be called only at the user's explicit instruction, after presenting the text.
- Failures return the same messages as the API, through the existing `error()` helper.

## Audit events

Written through the `Event` model in the same transaction as the change. Listed in `EventHelper.AUDIT_EVENTS`.

| Name | `actorId` | `userId` | `data` |
|---|---|---|---|
| `acknowledgementRequests.create` | requester | – | `audienceCount`, `includeChildDocuments`, `documentCount`, `requireTypedName`, `dueAt` |
| `acknowledgementRequests.update` | owner | – | `changed` (field names), `added`, `removed` (counts) |
| `acknowledgementRequests.confirm` | the person | the person | `roundNumber`, `method`, `versionId`, `coveredDocumentId` |
| `acknowledgementRequests.record_in_person` | recorder | the person | `roundNumber`, `method: "in_person"`, `versionId`, `briefedOn` |
| `acknowledgementRequests.ask_again` | owner | – | `roundNumber` |
| `acknowledgementRequests.nudge` | owner | – | `scheduled` |
| `acknowledgementRequests.close` | owner, admin or none | – | `reason` |
| `acknowledgementRequests.withdraw` | owner or admin | – | `deleted`, `responseCount` |
| `acknowledgementRequests.export` | exporter | – | `fileOperationId`, `roundNumber` |

Every event has `modelId` set to the request and `documentId` set to the request's document. No event contains policy text, the owner's message, typed names, email addresses, link nonces or link tokens (FR-053).

## In-app and chat notifications

| `NotificationEventType` | When | Channels |
|---|---|---|
| `acknowledgementRequests.create` | The person is added to an audience, or a new round starts | App and chat follow the person's settings. Email is mandatory and handled separately. |
| `acknowledgementRequests.record_in_person` | Someone recorded an acknowledgement for the person | App and chat follow settings. Email is always sent. |

Notifications link to the document. They are revoked by the existing revoke processor when the person loses access.
