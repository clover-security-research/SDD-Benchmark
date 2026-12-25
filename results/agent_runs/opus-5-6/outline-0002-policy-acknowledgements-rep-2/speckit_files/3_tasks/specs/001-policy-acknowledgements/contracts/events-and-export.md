# Contract: Events, webhooks and evidence file

## Audit events

Added to `EventHelper.AUDIT_EVENTS` only, never to `ACTIVITY_EVENTS`.

| Event | `modelId` | `userId` | `data` |
|---|---|---|---|
| `acknowledgementRequests.create` | request | | `title`, `total`, `roundNumber` |
| `acknowledgementRequests.update` | request | | names of changed fields, people added and removed as counts |
| `acknowledgementRequests.ask_again` | request | | `roundNumber`, `total` |
| `acknowledgementRequests.nudge` | request | | `sent`, `skipped` |
| `acknowledgementRequests.close` | request | | `automatic` |
| `acknowledgementRequests.withdraw` | request | | |
| `acknowledgementRequests.export` | request | | `roundNumber`, `fileOperationId` |
| `acknowledgements.create` | acknowledgement | who confirmed | `method`, `requestId` |
| `acknowledgements.create_in_person` | acknowledgement | who was recorded | `requestId`, `briefedOn` |

All carry `documentId`, `collectionId`, `teamId`, `actorId` and `ip`. For an email confirmation the actor is the person themselves. Automatic closing uses the request's creator as the actor with `automatic: true`, because the events API hides rows without an actor. No event contains a link, token, typed name or browser.

A repeated confirmation writes no event.

## Live updates

| Event | Room | Payload |
|---|---|---|
| `acknowledgementRequests.progress` | Channels of every covered document | `{ id, confirmed, total }` |
| `acknowledgementRequests.changed` | Channels of every covered document | `{ id }`; clients refetch at their own level |
| `acknowledgements.pending_changed` | `user-<id>` | `{ requestId }` |

`progress` comes from a task that runs at most once every 2 s per request. It is an unsaved event without `actorId` or `userId`.

## Webhooks

- `acknowledgementRequests.create`, `.update`, `.ask_again`, `.close`, `.withdraw`: the reader-level request, without `me`.
- `acknowledgements.create` and `.create_in_person`: `{ id, model: null, requestId, documentId, progress }` with no person. `actorId` in the envelope is set to null.
- `nudge`, `export`, `progress`, `changed` and `pending_changed` are not delivered.
- Documents in personal collections are never delivered, as today.

## Evidence ZIP

```text
<policy title>-round-<n>-evidence.zip
├── acknowledgements.csv
└── policies/
    ├── 01-<document title>-v1.html
    ├── 01-<document title>-v2.html
    └── 02-<document title>-v1.html
```

**CSV header block**: rows of `label,value` for policy title, request state (with who withdrew it and when), round, round start, due date and export time (UTC), then one row per covered document with its last-updated date. A blank row follows, then the column headings:

`Name, Email, Status, Acknowledged at, Method, Recorded by, Briefing date, Typed name, Document, Policy version`

- One row per person and covered document, ordered by name and then document position. Status is per document.
- `Policy version` is the file name of the copy in `policies/`. If the exporter cannot open the live document, the file is left out and the value is the version label followed by "(text not included)".
- Times are ISO 8601 in UTC. Method labels: In Outline, Email, In person, API, Assistant.
- `Email` is empty when the workspace hides email addresses from the exporter.
- No IP addresses or browsers.
- Values are trimmed and passed through `CSVHelper.sanitizeValue`. The file is UTF-8 with a byte order mark so that Excel reads names correctly.

**Policy copies** are self-contained HTML with images inlined, and show the title, version label, content hash and when the version was first captured. A version includes only the text that was displayed; comments are never included.

If nobody confirmed a document in the round, its latest captured version is included.
