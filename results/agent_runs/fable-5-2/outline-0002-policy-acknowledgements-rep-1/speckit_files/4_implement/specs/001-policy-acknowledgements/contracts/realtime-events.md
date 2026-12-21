# Contract: Live updates, notifications and audit events

**Feature**: [../spec.md](../spec.md) (FR-026, FR-032, FR-040, FR-041, FR-050) | **Research**: [../research.md](../research.md) R10, R12, R17

## Socket events

Emitted by `server/queues/processors/WebsocketsProcessor.ts`, handled in `app/components/WebsocketProvider.tsx`.

**Rule**: no socket payload for this feature contains a person's id, name, email, typed name, status, method or device details.

### `acknowledgementRequests.progress`

```jsonc
{ "id": "uuid", "documentId": "uuid", "round": 1, "confirmed": 213, "total": 260 }
```

- Sent after an acknowledgement is recorded, after the audience sync changes the totals, and after a covered document is removed.
- Rooms: the document event channels (collection room, team members room for public collections, `user-` and `group-` rooms of document memberships) of each active covered document.
- Client: updates the request's `progress` in the store. A client that currently shows report rows for this request refetches them through `acknowledgements.list` (debounced), where the server decides what it may see. A client whose user is in the audience refetches its own summary.

### `acknowledgementRequests.update`

```jsonc
{ "id": "uuid", "documentId": "uuid", "state": "open", "round": 2 }
```

- Sent on create, update, new round, close and withdraw. For a deleted request `state` is `"deleted"`.
- Rooms: the document event channels of each covered document, and the `user-{id}` rooms of audience members, in batches.
- Client: refetches `acknowledgementRequests.info` for that id if the document is loaded or the request is in the To confirm list; removes it from the store when the fetch answers not found or the state is `deleted`.

### Existing events reused

- `documents.add_user` / `documents.remove_user` fire when a request grant is created or removed, so the person's client gains or loses the document as it does for ordinary sharing, and collaboration authorization is re-evaluated.
- `fileOperations.update` reaches the exporting user's room when an evidence export completes.

## In-app and chat notifications

| `NotificationEventType` | Recipient | Created when | Links to |
|---|---|---|---|
| `AcknowledgementRequested` (`acknowledgementRequests.create`) | Each `ready` audience member | They are added in a round | The document |
| `AcknowledgementRecorded` (`acknowledgements.record`) | The person briefed | An in-person acknowledgement is recorded for them | The document; text names the recorder |

- Both follow the person's notification settings for the app and chat channels and default to on.
- Neither produces an email through the notification pipeline; the feature sends its own emails ([email-link.md](./email-link.md)).
- No notification payload, in any channel, contains the Acknowledge link.
- Notifications are not evidence. They are cleaned up on the normal schedule.

## Audit log events

Added to `EventHelper.AUDIT_EVENTS` in `shared/utils/EventHelper.ts`.

| Event | Actor | `modelId` | `data` |
|---|---|---|---|
| `acknowledgementRequests.create` | Requester | Request | `documentId`, `dueAt`, `includeChildren`, `requireTypedName`, audience summary (counts, group ids, everyone) |
| `acknowledgementRequests.update` | Owner | Request | Changed fields |
| `acknowledgementRequests.ask_again` | Owner | Request | `round` |
| `acknowledgementRequests.close` | Owner, or none for automatic closing | Request | `reason` |
| `acknowledgementRequests.withdraw` | Owner | Request | `deleted` (true when the request had no acknowledgements) |
| `acknowledgementRequests.export` | Exporter | Request | `fileOperationId` |
| `acknowledgements.create` | The person (`app`, `email`); the recorder (`in_person`) | Acknowledgement | `method`, `round`, `documentId`; `userId` is the person acknowledged for |

Events carry `documentId` and `teamId`, and the IP of the request that caused them.
