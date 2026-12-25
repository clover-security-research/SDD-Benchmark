# Contract: API

RPC over `POST /api/<method>` with the usual envelope (`data`, `pagination`, `policies`). The app, API keys, OAuth and MCP all use the same policies. Field definitions are in [data-model.md](../data-model.md).

## Presented objects

### AcknowledgementRequest

| Level | Fields |
|---|---|
| **Reader** | `id`, `documentId`, `documentTitle`, `state`, `message`, `requireTypedName`, `includeChildDocuments`, `createdBy` (user), `round` (`id`, `number`, `dueOn`, `dueAt`, `startedAt`), `documents` (`documentId`, `title`, `position` — only those the reader can open), `progress` (`confirmed`, `total`), `me` |
| **Manager** (adds) | `audience` (selection), `rounds`, `closesAt`, `closedAt`, `closedBy`, `withdrawnAt`, `withdrawnBy`, `needsAccessCount`, `audienceLimitReached`, `lastSetBy` |

`me` is null for people outside the audience. Otherwise: `status`, `confirmedDocumentIds`, `confirmedAt`, `method`, `nextDocumentId`.

`createdBy` is what the banner uses to say who asked.

### Acknowledgement (report row, managers only)

`userId`, `name`, `email` (null if the workspace hides emails from the actor), `status`, `groupIds`, `removedAt`, and `documents[]` with `documentId`, `acknowledgedAt`, `method`, `recordedBy`, `briefedOn`, `typedName`, `versionId`, `versionLabel`, `ipAddress`, `userAgent`, `isRecorderDevice`.

## `acknowledgementRequests.*`

| Method | Input | Result and rules |
|---|---|---|
| `list` | `documentId?`, `state?`, `includeWithdrawn?`, pagination | With `documentId`: requests covering it that the actor can read. Without it: admin only, whole workspace. `includeWithdrawn` needs `readReport` |
| `list_pending` | pagination | The actor's To confirm list, earliest due first |
| `info` | `id` | One request at the actor's level |
| `preview` | `documentId`, `audience`, `includeChildDocuments` | `total`, `guestCount`, `willGainAccess`, `guestsGainingAccess`, `cannotInclude[]` (first 100 people and a count), `coveredDocuments`, `leftOutDocuments`, `emailRequiresSignIn`. Writes nothing |
| `create` | `documentId`, `audience`, `dueOn`, `timeZone`, `message?`, `requireTypedName?`, `includeChildDocuments?` | Starts round 1 |
| `update` | `id`, `audience?`, `dueOn?`, `timeZone?`, `message?` | `timeZone` is required with `dueOn`. Changing the audience sets `audienceSetById` |
| `ask_again` | `id`, `dueOn`, `timeZone` | Starts the next round |
| `nudge` | `id` | `{ sent, skipped }` |
| `close` | `id` | |
| `withdraw` | `id` | |
| `export_evidence` | `id`, `roundId?` | Returns the file operation. Defaults to the current round |

`audience` is `{ everyone: true }` or `{ userIds: uuid[], groupIds: uuid[] }`.

`documentId` accepts a slug. The canonical UUID is stored and returned.

## `acknowledgements.*`

| Method | Input | Result and rules |
|---|---|---|
| `list` | `requestId`, `roundId?`, `status?`, `groupId?`, `method?`, `query?`, pagination | Report rows. Needs `readReport` |
| `issue_version` | `requestId`, `documentId` | `{ versionId, title, text }` (Markdown). For API clients that need the text they will confirm. Needs `confirm` |
| `create` | `requestId`, `roundId`, `documentId`, `typedName?`, and exactly one of `versionId` or `displayed: { title, content }` | The actor's confirmation. Repeating it returns the original |
| `list_recordable` | `requestId`, `query?`, pagination | People the actor may record: `id`, `name`, `avatarUrl`. No status |
| `create_in_person` | `requestId`, `roundId`, `entries: [{ userId, briefedOn? }]` (max 100) | `{ accepted, skipped: [{ userId, reason }] }` |
| `import_in_person` | multipart: `requestId`, `roundId`, `file` | `{ accepted, skipped: [{ row, email, reason }] }` |

There is no update or delete method.

`method` is decided by the server from the authentication type: `APP` → `app`, `API` and `OAUTH` → `api`, `MCP` → `mcp`.

`accepted` includes people who had already confirmed, and the response does not say so (FR-029).

Skip reasons for in-person entries: `not_recordable` (unknown, outside the audience or outside the actor's groups — always this one reason), `self`, `duplicate`, `invalid_date`, `invalid_email`.

## Errors

| Status | `error` | When |
|---|---|---|
| 400 | `validation_error` | Bad input, missing typed name, empty or oversized audience, document cannot be asked about, request already open |
| 403 | `authorization_error` | Policy failed, or the feature is off |
| 404 | `not_found` | No such request, or it is withdrawn and the actor lacks `readReport` |
| 409 | `policy_version_changed` | The displayed text is not known in this round, or the round has ended. Nothing is recorded |
| 429 | `rate_limit_exceeded` | |

## Scopes and limits

`list` and `info` need read scope; `create` needs create scope; everything else needs write scope (default mapping). `list_pending`, `list_recordable` and `preview` are added to the read mapping. `export_evidence` must not be renamed to `export`, which would skip CSRF checks.

| Method | Limit |
|---|---|
| `create`, `ask_again`, `nudge`, `export_evidence`, `import_in_person` | 10 per minute |
| `preview`, `create_in_person` | 100 per minute |

## MCP tools

| Tool | Requires | Same as |
|---|---|---|
| `list_acknowledgement_requests` | `acknowledgementRequests.list` | `list`, or `list_pending` with `pending: true` |
| `get_acknowledgement_request` | `acknowledgementRequests.info` | `info`, plus `issue_version` for one outstanding document when it can be confirmed |
| `confirm_acknowledgement` | `acknowledgements.create` | `create` with `versionId` only. The description tells the assistant to act only when the user has read the text and explicitly asked |

The report is not offered through MCP.
