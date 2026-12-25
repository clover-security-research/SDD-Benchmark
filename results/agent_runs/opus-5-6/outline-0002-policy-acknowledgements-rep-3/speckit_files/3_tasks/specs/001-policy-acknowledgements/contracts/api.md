# Contract: API and MCP

RPC methods under `/api/`, all `POST` with JSON, validated with Zod strict schemas. Lists use the standard `offset` and `limit`. Table and status names are in [data-model.md](../data-model.md).

## Access rules

| Ability | Who | Used for |
|---|---|---|
| `createAcknowledgementRequest` (Document) | Not a viewer or guest, and can `update` the document, or is an admin who can `read` it. Feature available. Document published and active. | Create, preview |
| `read` (request) | Can `read` the document, is a recipient of the current round, or may `readReport` | Basic details, counts, own status |
| `readReport` (request) | Admin, or can `update` or `unarchive` the document and is not a viewer or guest | Recipients, export |
| `update` (request) | Same as `readReport`, except that an admin must be able to `read` the document unless they are closing or withdrawing | Manage |
| `acknowledge` (request) | Recipient of the current round who can `read` the covered document. Open, not paused. | Confirm |
| `recordInPerson` (request) | Can `read` the document and manages a group that is selected, or any group if sent to Everyone. Admins manage every group. Open, not paused. | In-person |

Admins never get access to requests on another person's personal collection. All rights are checked on every call, against current memberships.

A caller who may not `read` a request gets `403`, as elsewhere in the API.

## `acknowledgementRequests.*`

| Method | Body | Ability | Result |
|---|---|---|---|
| `preview` | `documentId`, `userIds?`, `groupIds?`, `everyone?`, `includeNested?` | create | Audience check, see below |
| `create` | as `preview`, plus `dueDate?`, `message?`, `requireName?` | create | Request |
| `list` | one of `documentId`, `assigned: true`, `all: true`; `state?` | read. `all` needs an admin | Requests |
| `info` | `id` | read | Request |
| `update` | `id`, any of `userIds`, `groupIds`, `everyone`, `dueDate`, `message` | update | Request |
| `recipients` | `id`, `round?`, `status?`, `groupId?`, `method?`, `query?` | readReport | Recipients with records |
| `startRound` | `id`, `dueDate?` | update | Request |
| `nudge` | `id` | update | `{ reminded, skipped }` |
| `close` | `id` | update | Request |
| `withdraw` | `id` | update | Request |
| `createExport` | `id`, `round?` | readReport | File operation |

- `documentId` accepts a slug. The loaded document's `id` is stored.
- `dueDate` is `YYYY-MM-DD` and defaults to 14 days ahead. It is changed for the current round only.
- Changing `userIds`, `groupIds` or `everyone` sets `audienceSetById` to the caller.
- `list` with `documentId` returns withdrawn requests only to people who may read the report.
- `preview` and `create` are limited to 100 calls per hour, `nudge` and `createExport` to 10.

**`preview` result**

```json
{
  "total": 260,
  "withoutAccess": { "total": 4, "users": [{ "id": "…", "name": "Ana Ruiz" }] },
  "willGrantAccess": true,
  "grantsNestedAccess": true,
  "documents": [{ "id": "…", "title": "Handbook" }],
  "notCovered": [{ "id": "…", "title": "Payroll" }]
}
```

`users` holds at most 100 people. `notCovered` lists nested documents the caller can open but not edit. Documents the caller cannot open are not mentioned or counted.

**Request**

```json
{
  "id": "…", "documentId": "…", "documentTitle": "Information Security Policy",
  "createdBy": { "id": "…", "name": "…" },
  "state": "open", "isPaused": false, "round": 1, "dueDate": "2027-01-21",
  "message": "…", "requireName": false,
  "documents": [{ "id": "…", "title": "…" }],
  "progress": { "confirmed": 212, "total": 260 },
  "own": {
    "status": "outstanding",
    "records": [{ "documentId": "…", "acknowledgedAt": "…", "method": "app", "recordedByName": null }],
    "nextDocumentId": "…"
  }
}
```

- `own` is `null` for people who are not recipients.
- `documents` holds only titles the caller may open. A recipient sees how many there are in total.
- With `readReport`, the response adds `audience` (`userIds`, `groupIds`, `everyone`), `omittedCount` and `rounds`.
- Standard `policies` are included for the abilities above.

**Recipient** (only with `readReport`)

```json
{
  "id": "…", "userId": "…", "name": "Ana Ruiz", "email": "…", "status": "confirmed",
  "responseTime": 86400,
  "records": [{
    "documentId": "…", "acknowledgedAt": "…", "method": "in_person", "typedName": null,
    "recordedByName": "Sam Lee", "briefingDate": "2027-01-12",
    "device": { "ip": "…", "userAgent": "…", "isRecorder": true }
  }]
}
```

## `acknowledgements.*`

| Method | Body | Ability | Result |
|---|---|---|---|
| `version` | `requestId`, `documentId` | acknowledge | `{ hash, round, title, data, text }`. `text` is Markdown |
| `create` | `requestId`, `documentId`, `round`, `versionHash`, `typedName?` | acknowledge | Own record and request |
| `candidates` | `requestId`, `groupId?`, `query?` | recordInPerson | People as `{ id, name }` |
| `recordBriefing` | `requestId`, `userIds` (up to 500), `date?` | recordInPerson | `{ processed }` |
| `importBriefing` | multipart: `requestId`, `file` | recordInPerson | `{ processed, skipped: [{ row, reason }] }` |

**`acknowledgements.create`**
- It always records for the caller. There is no user parameter, and an unknown field is an error.
- The method is `app` for a signed-in session and `api` for API keys, OAuth and MCP. It cannot be chosen.
- If a record exists, it is returned unchanged with `200`.

**In-person**
- `candidates` lists only people the caller may record for, never the caller. It does not say who has confirmed.
- `processed` includes people who had already confirmed.
- CSV files are at most 1 MB and 2,000 rows. The header is `email` and optionally `date` (`YYYY-MM-DD`). A larger sheet, or one without an `email` column, is refused as a whole.
- Row numbers count the header as row 1. Reasons are `invalid_email`, `invalid_date`, `duplicate`, `self` and `not_found`, checked in that order.
- `not_found` covers unknown people, people outside the caller's groups and people not in the audience.

## Errors

| Status and id | When |
|---|---|
| `400 validation_error` | Broken rule from the data model, with the reason in the message |
| `403 authorization_error` | No right to the action |
| `409 acknowledgement_request_exists` | The document already has an open request |
| `409 acknowledgement_not_open` | The request closed, was withdrawn or is paused |
| `409 acknowledgement_round_changed` | The page belongs to an earlier round |
| `409 acknowledgement_version_mismatch` | The text on screen is not known to the server |

After either of the last two, the client calls `version`, shows that text and lets the person confirm it.

## MCP tools (`server/mcp/tools/acknowledgements.ts`)

| Tool | Scope checked | Same rules as |
|---|---|---|
| `list_acknowledgement_requests` | `acknowledgementRequests.list` | `list` |
| `get_acknowledgement_request` | `acknowledgementRequests.info` | `info`, plus `recipients` if the user may read the report, and the text and `versionHash` of documents still to confirm |
| `acknowledge_document` | `acknowledgements.create` | `create`. Recorded as `api` |

The description of `acknowledge_document` tells the assistant to show the text and get the user's explicit agreement first.
