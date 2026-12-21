# Contract: Live updates, MCP tools, audit events and evidence archive

**Feature**: [../spec.md](../spec.md) | **REST shapes**: [api.md](./api.md)

## 1. WebSocket messages (FR-041, SC-008)

Emitted by `WebsocketsProcessor`. No message contains another person's status, name, date, method, typed name or device details.

| Message | Rooms | Payload |
|---------|-------|---------|
| `acknowledgementRequests.create` | rooms that receive document events for each covered document | `{ id, documentIds }` — clients that have one of the documents loaded fetch `acknowledgementRequests.info` |
| `acknowledgementRequests.update` | same document rooms | `{ id, documentIds, state, round, dueDate }` — sent on update, ask again, close and withdraw; clients refetch or drop the request |
| `acknowledgementRequests.progress` | same document rooms | `{ id, documentIds, round, counts: { total, confirmed } }` — sent after every recorded acknowledgement and audience change |
| `acknowledgements.create` | `user-<userId>` of the person the acknowledgement is for | `{ requestId, documentId, round }` — that person's client refetches its own `viewer` block |

Rules:

- Summary data is always fetched through `acknowledgementRequests.info`, so it passes the same policy and presenter as the REST API.
- Clients holding the `readReport` ability refetch the visible report page, debounced, when a `progress` message arrives. Report rows are never pushed.
- A withdrawn request is announced with `state: "withdrawn"` and no further data.

## 2. MCP tools (FR-051)

Registered in `server/mcp/tools/acknowledgements.ts`, only when the token's scopes allow `acknowledgementRequests.list` / `.info`, and only when the feature is enabled for the workspace.

| Tool | Input | Output |
|------|-------|--------|
| `list_acknowledgement_requests` | `{ documentId?, pending?, state?, offset?, limit? }` | the `AcknowledgementRequest` summaries that `acknowledgementRequests.list` returns for the acting user |
| `get_acknowledgement_request` | `{ id, includeMembers?, round?, status?, offset?, limit? }` | the summary; with `includeMembers`, the report rows, only when the acting user has `readReport` (device details only for workspace admins) |

Both are annotated read-only. There is no tool to confirm, record in person, or manage a request.

## 3. Audit events (FR-052)

Written to `events` with `actorId`, `teamId`, `documentId`, `ip` and `authType`, and returned by `events.list` with `auditLog: true`. They are not part of the document's activity history.

| Name | `modelId` | `data` |
|------|-----------|--------|
| `acknowledgementRequests.create` | request | `{ round: 1, audienceCount, documentCount, dueDate }` |
| `acknowledgementRequests.update` | request | `{ added, removed, dueDate? }` (counts, not names) |
| `acknowledgementRequests.ask_again` | request | `{ round }` |
| `acknowledgementRequests.close` | request | `{ reason: "manual" | "expired" | "document" }`; `actorId` is null when automatic |
| `acknowledgementRequests.withdraw` | request | `{ hadAcknowledgements: boolean }` |
| `acknowledgementRequests.export` | request | `{ fileOperationId, round }` |
| `acknowledgements.create` | acknowledgement | `{ requestId, round, method: "app" | "email" }`; for `email` the actor is the person the link belongs to and `authType` is null |
| `acknowledgements.record` | request | `{ round, count, method: "in_person" }`; the actor is the recorder |

Event data never contains link tokens, token hashes, typed names or email addresses.

## 4. Evidence archive (FR-044, FR-045)

A ZIP stored as a `FileOperation` with format `acknowledgement-evidence`.

```text
<policy title>-acknowledgements-round-<n>.zip
├── acknowledgements.csv
├── policy/
│   ├── current/<document title>.html      (and .md) one per covered document that still exists
│   └── versions/<versionId>.html          (and .md) one per distinct version acknowledged in the round
└── README.txt                             what the files are, export time, request state, round
```

`acknowledgements.csv` (UTF-8 with BOM, CRLF, every field quoted):

```text
"Policy","<title>"
"Last updated","<ISO 8601>"
""
"Name","Email","Status","Acknowledged at","Method","Recorded by","Typed name","Version acknowledged","Document"
```

- One row per audience member; for a pack, one row per audience member and covered document, with the `Document` column filled.
- `Status` is Confirmed, Outstanding, Overdue or Left the workspace. For closed and withdrawn requests it is the status at the time the request ended.
- People with an acknowledgement in the round who are no longer in the audience or workspace are included, with the name and email recorded at the time.
- `Version acknowledged` is the `versionId`, matching a file under `policy/versions/`.
- Values beginning with `=`, `+`, `-`, `@`, tab or carriage return are prefixed with an apostrophe so spreadsheet programs show them as text.
- IP address and browser are not included.
- `policy/current/` is omitted when the document no longer exists or the person exporting cannot read it; `policy/versions/` is always included for owners, and for admins when the document no longer exists or they can read it.
