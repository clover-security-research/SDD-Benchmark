# Contract: Events, Live Updates, Export and AI Tools

## Events

Added to `EventHelper.AUDIT_EVENTS` only. `data` never holds names, typed names or device details.

| Event | `data` |
|---|---|
| `acknowledgementRequests.create` / `.update` | `audienceCount` / changed field names |
| `acknowledgementRequests.restart` | `round` |
| `acknowledgementRequests.nudge` | `sent`, `skipped` |
| `acknowledgementRequests.close` | `automatic` |
| `acknowledgementRequests.withdraw` | `responseCount` |
| `acknowledgementRequests.export` | `round` |
| `acknowledgements.create` | `method`, `round`; `userId` is the person confirming |

In-person records use `acknowledgements.create` with `method: "in_person"`, where `actorId` is the recorder. Email confirmations set `actorId` to the recipient with no `authType`. Webhooks ignore all of these events.

## Websocket messages

| Message | Room | Payload |
|---|---|---|
| `acknowledgementRequests.progress` | Channels of each covered document | `{ id, state, progress }` |
| `acknowledgementRequests.viewer` | `user-<id>` of that person | `{ id }`; the client refetches its own view |

Withdrawing sends `progress` with `state: "withdrawn"`, and clients drop the request. A client with an open report refetches visible rows, at most every 2 seconds.

## Export

`FileOperation` of type `export`, downloadable for 15 days through `fileOperations.redirect`, which checks the request's `export` ability at that moment.

```text
<title>-acknowledgements-round-<n>.zip
├── acknowledgements.csv
├── current/<title>.html            # omitted if permanently deleted
└── confirmed/<title>-<version>.html
```

HTML files are self-contained: styles and images are inlined. Each states its title, version and last-updated date.

`acknowledgements.csv` starts with these lines, then a blank line and the table:

```text
Policy,<title>
Last updated,<ISO 8601 with offset>
Round,<n>
Exported at,<ISO 8601 with offset> (<time zone>)
```

Columns: `Name`, `Email`, `Status`, `Acknowledged at`, `Method`, `Recorded by`, `Briefing date`, `Typed name`, `Document`, `Version`, `File`.

- One row per person, or per person and covered document for packs
- `Version` and `File` are empty for people who have not confirmed
- `Method`: `In Outline`, `In Outline (via API)`, `In Outline (via AI tool)`, `From email (no sign-in)`, `In person`
- Every value passes through `CSVHelper`. No IP address or browser column

## MCP tools

| Tool | Scope check | Behaviour |
|---|---|---|
| `list_acknowledgement_requests` | `acknowledgementRequests.list` | By document, or the caller's outstanding requests |
| `get_acknowledgement_request` | `acknowledgementRequests.info` | The caller's view, with each document's text and `versionId` |
| `confirm_acknowledgement` | `acknowledgements.create` | Needs `versionId`. The description tells the tool to confirm only when the person has explicitly said they read it |

Same commands and presenters as the API. Responses are stored with `authType: "mcp"`.
