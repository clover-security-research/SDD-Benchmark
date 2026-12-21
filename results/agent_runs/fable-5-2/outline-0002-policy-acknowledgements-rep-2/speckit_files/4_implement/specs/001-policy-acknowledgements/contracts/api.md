# Contract: RPC API `acknowledgementRequests.*`

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) | **Research**: [../research.md](../research.md)

Routes live in `server/routes/api/acknowledgementRequests/` (`acknowledgementRequests.ts`, `schema.ts`, `index.ts`, collocated test) and follow the existing conventions: `POST /api/<name>`, JSON body, `auth()` middleware, `validate()` with a zod schema, `transaction()` for writes, presenters for output, and the standard `{ data, policies, pagination }` envelope and error format.

## Common rules

- **Feature gate**: every route first checks the plan entitlement and the installation switch. Routes marked *W* also require the workspace setting to be on. Routes not marked *W* stay available to owners and admins when the workspace setting is off (FR-052).
- **Canonical ids**: `documentId` accepts a UUID or URL slug. After loading, the document's `id` is used for every query, write and response.
- **Privacy**: the default presenter returns only what the *viewer* may see. Rows about other people are returned only by the routes marked *Report*.
- **Errors**: `400` validation, `401` unauthenticated, `403` not authorized (also used when the feature is off), `404` not found or not visible, `409` conflict with a machine-readable `code`.
- **Rate limits**: listed per route, using the existing `rateLimiter` strategies.
- **Authentication types**: all routes accept app sessions, API keys and OAuth tokens, subject to scopes. The method recorded for a confirmation is derived from the authentication type, never from input.

## Shapes

### `AcknowledgementRequest` (default presenter, safe for any reader)

```jsonc
{
  "id": "uuid",
  "documentId": "uuid",
  "documentTitle": "Code of Conduct",
  "includeChildDocuments": false,
  "state": "open",                       // open | closed | withdrawn
  "currentRound": 1,
  "roundStartedAt": "2027-01-04T09:00:00.000Z",
  "dueAt": "2027-01-18T23:59:59.999Z",
  "message": "Please read before the 18th.",
  "requireTypedName": true,
  "createdBy": { "id": "uuid", "name": "Ana Ruiz" },
  "createdAt": "…",
  "closedAt": null,
  "closeReason": null,
  "sending": false,                      // first audience sync still running
  "progress": { "confirmed": 212, "outstanding": 48, "overdue": 0, "left": 3, "total": 260 },
  "documents": [                         // covered set of the current round
    { "documentId": "uuid", "title": "Code of Conduct", "url": "/doc/…", "position": 0 }
  ],
  "viewer": {
    "inAudience": true,
    "status": "outstanding",             // confirmed | outstanding | overdue, null when not in the audience
    "documentsConfirmed": 0,
    "documentsRequired": 1,
    "nextDocumentId": "uuid",            // next unconfirmed covered document, null when done
    "responses": [ /* the viewer's own AcknowledgementResponse objects, current round */ ],
    "presentedVersions": [               // only for an outstanding audience member who can read the document
      { "documentId": "uuid", "versionId": "uuid" }
    ]
  }
}
```

`policies` for the request carries the abilities: `read`, `readReport`, `update`, `nudge`, `askAgain`, `close`, `withdraw`, `export`, `confirm`, `recordInPerson`.

Owners and admins additionally receive `audience`: `{ userIds, groupIds, everyone, accessMode }`. Other readers do not receive the audience definition.

### `AcknowledgementResponse`

```jsonc
{
  "id": "uuid",
  "requestId": "uuid",
  "roundNumber": 1,
  "documentId": "uuid",
  "userId": "uuid",
  "userName": "Ana Ruiz",
  "method": "app",                       // app | email | in_person | integration
  "typedName": "Ana Ruiz",
  "versionId": "uuid",
  "versionDate": "2027-01-03T16:20:00.000Z",
  "recordedBy": null,                    // { id, name } for in_person
  "briefedOn": null,                     // date for in_person
  "device": { "ip": "203.0.113.7", "userAgent": "…", "of": "self" },   // self | recorder
  "createdAt": "2027-01-05T08:12:44.000Z"
}
```

A person always receives their own responses in full. Anyone else's responses appear only in *Report* routes.

### `AcknowledgementReportRow` (*Report* routes only)

```jsonc
{
  "memberId": "uuid",
  "user": { "id": "uuid", "name": "Ana Ruiz", "email": "ana@example.com", "avatarUrl": "…" },
  "status": "confirmed",                 // confirmed | outstanding | overdue | left
  "hasAccess": true,                     // false: cannot currently open the document
  "sources": [ { "type": "group", "groupId": "uuid" } ],
  "removedAt": null,
  "confirmedAt": "…",
  "responses": [ /* AcknowledgementResponse, one per covered document in the round */ ]
}
```

---

## Reading

### `acknowledgementRequests.info`

Returns one request.

| | |
|---|---|
| Body | `{ id }` or `{ documentId }`. With `documentId`, returns the open request covering that document, or the most recent closed one, or `data: null`. |
| Authorization | `read`. Withdrawn requests: `readReport` (workspace admins). |
| Returns | `AcknowledgementRequest` |
| Side effect | For an outstanding audience member, finds or creates the version snapshot for each covered document they can read and returns it in `viewer.presentedVersions`. No response is recorded. |
| Rate limit | `OneHundredPerMinute` |

### `acknowledgementRequests.list`

| | |
|---|---|
| Body | `{ documentId?, state?, toConfirm?, offset?, limit? }` |
| `toConfirm: true` | The caller's own outstanding requests in open, enabled requests, ordered by `dueAt`. This is the To confirm list. *W* |
| `documentId` | The document's request history (open and closed), newest first. Requires `read` on the document. |
| `state: "withdrawn"` | Workspace admins only. |
| neither | Workspace admins: all requests in the workspace. Others: `403`. |
| Returns | `AcknowledgementRequest[]` with pagination |

### `acknowledgementRequests.version`

Returns the text of an acknowledged version.

| | |
|---|---|
| Body | `{ id }` (version id) |
| Authorization | `read` on the version's document, or the caller has a response that references the version. A workspace admin without document access is refused (FR-044). |
| Returns | `{ id, documentId, title, text, documentUpdatedAt, createdAt }` |

### `acknowledgementRequests.audience_preview` *W*

Live counts for the dialog (FR-004, FR-009, story 7 scenario 1). Returns counts, never people.

| | |
|---|---|
| Body | `{ documentId, includeChildDocuments?, userIds?, groupIds?, everyone?, requestId? }` |
| Authorization | `update` on the document |
| Returns | see below |
| Rate limit | `TwentyFivePerMinute` |

```jsonc
{
  "audienceCount": 260,
  "limit": 10000,
  "withinLimit": true,
  "documents": [
    { "documentId": "uuid", "title": "Code of Conduct", "canShare": true, "withoutAccessCount": 14 }
  ],
  "accessToGrantCount": 14,              // people who would be given view access to at least one covered document
  "withoutAccessCount": 0,               // people who cannot open a covered document the caller may not share
  "excludedDocuments": [
    { "documentId": "uuid", "title": "Draft annex", "reason": "draft" }
    // reason: no_edit_access | draft | archived | covered_by_another_request
  ]
}
```

Excluded documents are listed only when the caller can read them.

### `acknowledgementRequests.responses` — *Report*

| | |
|---|---|
| Body | `{ id, roundNumber?, status?, groupId?, method?, query?, userIds?, offset?, limit? }` |
| Authorization | `readReport` |
| Returns | `AcknowledgementReportRow[]`, pagination, and `rounds: [{ number, startedAt, progress }]` |
| Notes | Filters are combined with `Op.and`. `userIds` lets the Report refetch specific rows after a progress event. Default round is the current one. Earlier rounds are served by the same route. |
| Rate limit | `OneHundredPerMinute` |

### `acknowledgementRequests.recordable` — *Report*, limited *W*

| | |
|---|---|
| Body | `{ id }` |
| Authorization | `recordInPerson` |
| Returns | `{ user: { id, name, email }, status, groupIds }[]`: current members of groups the caller manages who are in the audience, excluding the caller. Nobody else (FR-034). |

---

## Writing

All writes run in a transaction, write an audit event, and schedule emails and websocket messages after commit.

### `acknowledgementRequests.create` *W*

| | |
|---|---|
| Body | `{ documentId, userIds?, groupIds?, everyone?, dueAt?, message?, requireTypedName?, includeChildDocuments?, accessMode? }` |
| Defaults | `dueAt` 14 days ahead, `accessMode: "grant"` |
| Authorization | `update` on the document. `read` on each named user and group. `manageUsers` on each covered document that needs a grant. |
| Returns | `AcknowledgementRequest` with `sending: true` |
| Rate limit | `TenPerMinute` |

| Failure | Status, `code` |
|---|---|
| Draft, template, archived or deleted document | `400`, `document_not_eligible` |
| Document already covered by an open request | `409`, `already_requested` |
| Empty resolved audience | `400`, `audience_empty` |
| More than 10,000 resolved members | `400`, `audience_too_large` |
| Due date in the past | `400`, `due_date_in_past` |
| `accessMode: "grant"` but the caller cannot share a covered document that some audience members cannot open | `403`, `cannot_grant_access`, with per-document counts as in the preview |
| Pack above 200 documents | `400`, `pack_too_large` |

### `acknowledgementRequests.update` *W*

| | |
|---|---|
| Body | `{ id, userIds?, groupIds?, everyone?, dueAt?, message?, accessMode? }`. Omitted fields are unchanged. Audience fields replace the definition. |
| Authorization | `update` on the request. Same sharing rules as create for added people. |
| Effects | Added people: member row, grant, first email. Removed people: deleted with their grant when they have no response, otherwise kept with `removedAt`. |
| Failures | As create, plus `409 request_not_open`. |

`requireTypedName` and `includeChildDocuments` cannot be changed after creation. Changing them would make earlier responses in the same round inconsistent.

### `acknowledgementRequests.confirm` *W*

| | |
|---|---|
| Body | `{ id, documentId, versionId, typedName? }` |
| Authorization | `confirm`: the caller is in the audience, active, can read the covered document, the request is open. |
| Returns | `{ response: AcknowledgementResponse, created: boolean, request: AcknowledgementRequest }` |
| Idempotency | A repeated or simultaneous call returns the existing response with `created: false` and changes nothing (FR-017). |
| Rate limit | `TwentyFivePerMinute` |

| Failure | Status, `code` |
|---|---|
| Not in the audience, removed, cannot read, suspended | `403` |
| Request closed or withdrawn | `409`, `request_not_open` |
| Typed name required and missing or blank | `400`, `typed_name_required` |
| `documentId` is not a required document of the current round | `400`, `document_not_covered` |
| `versionId` does not match the document's current text | `409`, `version_changed`, body includes the new `versionId` |

Nothing is recorded on any failure.

### `acknowledgementRequests.record_in_person` *W*

| | |
|---|---|
| Body | `{ id, entries: [{ userId, date? }] }` or `{ id, attachmentId }`. Exactly one of the two. |
| Authorization | `recordInPerson`, then each person is checked against the caller's recordable set. |
| Returns | see below |
| Rate limit | `TenPerMinute` |

```jsonc
{
  "recorded": [ { "userId": "uuid", "row": 2 } ],
  "skipped":  [ { "row": 3, "userId": null, "reason": "not_recordable" } ]
  // reason: not_recordable | self | invalid_date | invalid_email | duplicate_row | already_confirmed
}
```

- `row` is the 1-based row number of the sheet, counting the header as row 1. For `entries` it is the index in the array plus one.
- `not_recordable` is the single reason for an unknown address, a person outside the caller's groups and a person not in the audience. The response does not distinguish them (FR-035).
- Rejected as a whole, with nothing recorded: more than 2,000 data rows (`400 sheet_too_large`), no `email` column (`400 sheet_missing_email_column`), an attachment not uploaded by the caller or of the wrong preset (`403`), more than 2,000 `entries`.
- `date`: `YYYY-MM-DD`, not in the future, not before the day the current round started. Default today.

### `acknowledgementRequests.nudge` *W*

| | |
|---|---|
| Body | `{ id }` |
| Authorization | `nudge` |
| Returns | `{ scheduled: number, skipped: number }`. `skipped` counts people already emailed about this request today. |
| Rate limit | `FivePerMinute` |

### `acknowledgementRequests.ask_again` *W*

| | |
|---|---|
| Body | `{ id, expectedRound }` |
| Authorization | `askAgain` |
| Returns | `AcknowledgementRequest`. If `currentRound` is already `expectedRound + 1`, returns it unchanged. Any other mismatch: `409 round_mismatch`. |

### `acknowledgementRequests.close`

| | |
|---|---|
| Body | `{ id }` |
| Authorization | `close` (owners, workspace admins) |
| Returns | `AcknowledgementRequest`. Closing a closed request is a no-op. |

### `acknowledgementRequests.withdraw`

| | |
|---|---|
| Body | `{ id }` |
| Authorization | `withdraw` (owners, workspace admins) |
| Returns | `{ success: true, deleted: boolean }`. `deleted` is true when the request had no responses and was removed, false when it was kept as withdrawn (FR-049). |

### `acknowledgementRequests.export`

| | |
|---|---|
| Body | `{ id }` |
| Authorization | `export`: can update and read the document. Available for open and closed requests, and when the workspace setting is off. |
| Returns | `{ fileOperation }` (existing `presentFileOperation`) |
| Rate limit | `FivePerMinute` |

Download uses the existing `fileOperations.redirect`, with the tightened policy in [export.md](./export.md).

## Changes to existing routes

| Route | Change |
|---|---|
| `fileOperations.info`, `fileOperations.redirect`, `fileOperations.list`, `fileOperations.delete` | Evidence exports are readable and downloadable only by their creator while they still pass `export`. They are omitted from other users' lists. Admins may delete them without being able to download them. |
| `documents.add_user`, `userMemberships.update` and other membership writes | Clear `acknowledgementRequestId` when a request-created membership is changed. |
| `documents.remove_user` | Unchanged. Removing a request-created membership works like any other (FR-011). |
| `attachments.create` | Accepts `preset: "acknowledgementSheet"`. |
| `teams.update` | Accepts `preferences.acknowledgements`. |
| `events.list` | New audit event names are listed when `auditLog: true`. |
| `documents.info` and other document routes | Not changed. No acknowledgement data is added to document payloads. |
