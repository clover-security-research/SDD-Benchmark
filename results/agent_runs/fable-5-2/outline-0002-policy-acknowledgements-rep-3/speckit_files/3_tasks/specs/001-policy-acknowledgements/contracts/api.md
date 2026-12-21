# Contract: REST API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

RPC-style `POST /api/<namespace>.<method>` with a JSON body, as everywhere else in the API. Responses are `{ data, policies?, pagination? }`; errors use the existing error classes and shapes. Request bodies are validated with zod schemas in `schema.ts` next to each router. Every route loads models scoped to the actor's `teamId`.

## Common rules

- **Feature gate**: every route below fails with the existing validation error when `AcknowledgementHelper.isEnabled(team)` is false. Nothing is written or sent.
- **Authentication column**: `any` = session, API key or OAuth token subject to its scopes; `app` = interactive session only (`auth({ type: AuthenticationType.APP })`). API keys, OAuth applications and MCP are refused on `app` routes regardless of scope.
- **Scope**: `read` routes are reachable with a read scope; all others need write scope.
- **Owner** = `readReport` ability: workspace admin, or a person who can edit the request's document (see research R9).
- **Slug input**: routes that accept a document accept its UUID or URL slug; the loaded model's `id` is used for every later query, write and response.
- Identifiers of requests, members, acknowledgements and versions are UUIDs. The email link token never appears in any request or response of this API.

## Shapes

### `AcknowledgementRequest` (summary: safe for everyone who can read the document)

```json
{
  "id": "uuid",
  "documentId": "uuid | null",
  "documentTitle": "string",
  "documentIds": ["uuid"],
  "createdById": "uuid | null",
  "createdBy": { "id": "uuid", "name": "string", "avatarUrl": "string | null" },
  "message": "string | null",
  "dueDate": "YYYY-MM-DD",
  "requireTypedName": false,
  "includeChildren": false,
  "round": 1,
  "roundStartedAt": "ISO 8601",
  "state": "open | closed | withdrawn",
  "closedAt": "ISO 8601 | null",
  "closeReason": "manual | expired | document | null",
  "counts": { "total": 260, "confirmed": 212 },
  "viewer": {
    "isMember": true,
    "status": "confirmed | outstanding | overdue | null",
    "documents": [
      { "documentId": "uuid", "title": "string", "acknowledgedAt": "ISO 8601 | null", "method": "app | email | in_person | null", "recordedByName": "string | null", "typedName": "string | null" }
    ],
    "nextDocumentId": "uuid | null"
  },
  "createdAt": "ISO 8601",
  "updatedAt": "ISO 8601"
}
```

Only for owners, the summary additionally contains `audience`: `{ "everyone": false, "groupIds": ["uuid"], "userIds": ["uuid"] }`. `withdrawnAt` is present only for owners. The `viewer` block describes the caller only.

### `AcknowledgementMember` (report row: owners only)

```json
{
  "id": "uuid",
  "userId": "uuid",
  "user": { "id": "uuid", "name": "string", "email": "string", "avatarUrl": "string | null" },
  "status": "confirmed | outstanding | overdue | left",
  "via": { "user": true, "groupIds": ["uuid"], "everyone": false },
  "inAudience": true,
  "accessMissing": false,
  "addedAt": "ISO 8601",
  "acknowledgements": [
    {
      "id": "uuid",
      "documentId": "uuid",
      "documentTitle": "string",
      "round": 1,
      "acknowledgedAt": "ISO 8601",
      "method": "app | email | in_person",
      "typedName": "string | null",
      "recordedById": "uuid | null",
      "recordedByName": "string | null",
      "briefingDate": "YYYY-MM-DD | null",
      "versionId": "uuid",
      "device": { "ip": "string | null", "userAgent": "string | null", "ofRecorder": false }
    }
  ]
}
```

`device` is present only when the caller is a workspace admin. For rows of people who are no longer in the workspace or audience, `user` is built from the snapshot on the acknowledgement.

### `EligiblePerson` (in-person picker: group managers)

```json
{ "userId": "uuid", "name": "string", "confirmed": false }
```

Nothing else: no dates, methods, typed names, email or device details.

## Requests

| Method | Auth | Scope | Who | Purpose |
|--------|------|-------|-----|---------|
| `acknowledgementRequests.preview` | any | read | can edit and read the document | Resolve a draft audience and covered set; no write |
| `acknowledgementRequests.create` | any | write | can edit and read the document | Start a request |
| `acknowledgementRequests.info` | any | read | can read a covered document, or audience member, or owner | One request |
| `acknowledgementRequests.list` | any | read | see filters | List requests |
| `acknowledgementRequests.update` | any | write | owner, request open | Change audience, due date, message |
| `acknowledgementRequests.ask_again` | any | write | owner, request open | Start a new round |
| `acknowledgementRequests.close` | any | write | owner, request open | Close |
| `acknowledgementRequests.withdraw` | any | write | owner, request open | Withdraw |
| `acknowledgementRequests.nudge` | any | write | owner, request open | Remind everyone outstanding |
| `acknowledgementRequests.export` | any | write | owner, any state | Queue an evidence export |
| `acknowledgementRequests.members` | any | read | owner | Report rows |
| `acknowledgementRequests.eligible` | app | — | manager of a group in the audience who can read the document | In-person picker |

### `acknowledgementRequests.preview`

Body: `{ documentId, includeChildren?, audience: { everyone?, groupIds?, userIds? }, requestId? }` (`requestId` when previewing a change to an existing request).

Response `data`:

```json
{
  "audienceCount": 260,
  "documents": [
    { "documentId": "uuid", "title": "string", "newAccessCount": 12, "newGuestAccessCount": 2, "canShare": true }
  ],
  "unreachable": { "count": 0, "guestCount": 0, "users": [{ "id": "uuid", "name": "string" }] },
  "joinersWillBeAdded": true
}
```

`unreachable` lists people who cannot open a covered document that the requester may not share (at most 50 names, with the full count). `joinersWillBeAdded` is true when a group or Everyone is selected.

Errors: validation error when a selected person or group is not in the workspace, or the audience is empty or above 10,000.

### `acknowledgementRequests.create`

Body: `{ documentId, audience, dueDate?, message?, requireTypedName?, includeChildren? }`. `dueDate` defaults to 14 days from today.

Effects, in one transaction: request, covered documents, audience members, view-access grants; then, after commit, request emails and notifications, audit event `acknowledgementRequests.create`.

Response: `{ data: AcknowledgementRequest, policies }`.

Errors:

| Condition | Error |
|-----------|-------|
| Document is a draft, template, archived or deleted; caller cannot edit it | authorization error |
| A covered document already has an open request | validation error with `existingRequestId` |
| `unreachable.count > 0` | validation error carrying the `unreachable` object |
| Due date in the past, message over 1,000 characters, audience empty or over 10,000, foreign user or group | validation error |

### `acknowledgementRequests.info`

Body: `{ id }` or `{ documentId }` (returns the open request covering that document, or `data: null`).

Response: `{ data: AcknowledgementRequest, policies }`. Withdrawn requests are returned to owners only; everyone else gets not found.

### `acknowledgementRequests.list`

Body: `{ documentId?, state?, pending?, limit?, offset? }`.

- `pending: true`: open requests in which the caller is a current member and not yet confirmed (the To confirm list). Available to every user.
- `documentId`: requests of that document. Non-owners receive open requests only; owners also receive closed and withdrawn ones.
- Neither: every request in the workspace, workspace admins only.

Response: `{ data: AcknowledgementRequest[], policies, pagination }`.

### `acknowledgementRequests.update`

Body: `{ id, audience?, dueDate?, message? }`. Audience changes apply the same access rules as `create`; people removed without an acknowledgement lose their link and request-granted access; people added receive the first email. Audit event `acknowledgementRequests.update`.

Errors: as `create`, plus validation error when the request is not open.

### `acknowledgementRequests.ask_again`, `.close`, `.withdraw`

Body: `{ id }`. Each is refused with a validation error unless the request is open.

- `ask_again`: round + 1, covered set recomputed, everyone outstanding, first email sent again. Response: the request.
- `close`: state `closed`, reason `manual`, links revoked. Response: the request.
- `withdraw`: removes the request when no acknowledgement exists in any round (`{ success: true }`), otherwise state `withdrawn` (the request, visible to owners). Request-granted access is removed in both cases.

### `acknowledgementRequests.nudge`

Body: `{ id }`. Response: `{ data: { sent: 37, skipped: 5 } }`. People who already received a reminder for this request today are skipped. Rate limited.

### `acknowledgementRequests.export`

Body: `{ id }`. Response: `{ data: { fileOperation } }` in the existing `FileOperation` shape with `format: "acknowledgement-evidence"`. The archive is produced in the background; download is `fileOperations.redirect` (requester while still an owner, or a workspace admin). Rate limited. Audit event `acknowledgementRequests.export`.

### `acknowledgementRequests.members`

Body: `{ id, round?, status?, groupId?, method?, query?, limit?, offset? }`. `round` defaults to the current round; earlier rounds return the acknowledgements given in that round. Independent filters are intersected.

Response: `{ data: AcknowledgementMember[], pagination }`.

### `acknowledgementRequests.eligible`

Body: `{ id, limit?, offset? }`. Response: `{ data: EligiblePerson[], pagination }`: current audience members who belong to a group the caller manages, excluding the caller.

## Acknowledgements

| Method | Auth | Who | Purpose |
|--------|------|-----|---------|
| `acknowledgements.create` | app | current audience member, for themselves | Confirm one covered document |
| `acknowledgements.record` | app | manager of a group in the audience | Record in-person acknowledgements |
| `acknowledgements.import` | app | manager of a group in the audience | Record from a CSV sign-in sheet |

### `acknowledgements.create`

Body: `{ requestId, documentId, round, typedName? }`. There is no `userId` parameter: the acknowledgement is always for the caller.

Response: `{ data: { request: AcknowledgementRequest, created: true | false } }`. A repeated confirmation returns `created: false` and the unchanged original inside `request.viewer`.

Errors:

| Condition | Error |
|-----------|-------|
| Session is not interactive | authentication error |
| Caller is not a current member, or account not active | authorization error |
| Request not open, or `round` is not the current round | validation error (client reloads) |
| Document not an active covered document of the request | validation error |
| Typed name required and missing, or longer than 255 characters | validation error |

Rate limited.

### `acknowledgements.record`

Body: `{ requestId, documentIds?, entries: [{ userId, briefingDate? }] }` (at most 2,000 entries; `documentIds` defaults to all active covered documents for a single-document request and must be given for a pack; `briefingDate` defaults to today).

Response:

```json
{
  "data": {
    "recorded": 2,
    "results": [
      { "userId": "uuid", "result": "recorded | already_confirmed | not_in_audience | not_in_group | self | invalid_date" }
    ]
  }
}
```

Each recorded person receives a notification naming the recorder and the policy. Audit event `acknowledgements.record`.

### `acknowledgements.import`

Body: `{ requestId, documentIds?, attachmentId }`. The attachment must have been uploaded by the caller with the `acknowledgementSheet` preset.

Response: as `record`, with `results` keyed by row: `{ "row": 3, "email": "string", "result": "recorded | unknown_email | not_in_audience | not_in_group | already_confirmed | invalid_date | duplicate | self" }`.

Errors (nothing recorded): more than 2,000 rows, not a readable CSV, no `email` column, attachment not found or not the caller's.

## Changes to existing routes

| Route | Change |
|-------|--------|
| `teams.update` | accepts `preferences.policyAcknowledgements` (boolean) |
| `attachments.create` | accepts preset `acknowledgementSheet` (CSV content types, 1 MB, private, short expiry) |
| `fileOperations.info`, `.list`, `.redirect` | evidence exports follow the policy in research R14 |
| `documents.add_user` | updating a membership that carries `acknowledgementRequestId` clears it |
| `documents.info`, `documents.list` | policies include `createAcknowledgementRequest` |
| `events.list` with `auditLog: true` | returns the new audit events |
