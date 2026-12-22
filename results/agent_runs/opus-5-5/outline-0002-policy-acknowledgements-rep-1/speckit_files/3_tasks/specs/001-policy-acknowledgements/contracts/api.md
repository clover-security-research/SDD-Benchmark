# Contract: RPC API

**Feature**: `001-policy-acknowledgements` | See [data-model.md](../data-model.md) for field definitions.

All endpoints are `POST /api/<method>` with a JSON body. They are validated by zod schemas in `server/routes/api/<resource>/schema.ts` through the `validate()` middleware, and responses are shaped by presenters in `server/presenters/`. Errors use the existing error classes (`ValidationError` 400, `AuthenticationError` 401, `AuthorizationError` 403, `NotFoundError` 404, `InvalidRequestError` 400). A new error, `DocumentChangedError`, returns 409. Successful responses use the standard envelope `{ ok: true, status, data, policies?, pagination? }`.

Unless stated otherwise, an endpoint requires `auth()`. Every endpoint except `report`, `export` and `list` with `includeWithdrawn` also requires `AcknowledgementHelper.isEnabled(team)`. Otherwise it returns 403 `"Policy acknowledgements are not enabled"`.

## Shapes

### `AcknowledgementRequest` (public shape, any document reader)

```json
{
  "id": "uuid",
  "documentId": "uuid",
  "state": "open | closed | withdrawn",
  "round": 1,
  "message": "string | null",
  "requireTypedName": false,
  "includeNested": false,
  "dueAt": "ISO-8601",
  "createdAt": "ISO-8601",
  "closedAt": "ISO-8601 | null",
  "closedReason": "manual | expired | document_archived | document_deleted | document_moved | null",
  "createdBy": { "id": "uuid", "name": "string", "avatarUrl": "string|null" },
  "documents": [{ "id": "uuid", "title": "string", "position": 0 }],
  "audienceCount": 260,
  "confirmedCount": 212,
  "myStatus": null
}
```

`myStatus` is `null` when the viewer isn't an active audience member. Otherwise it is:

```json
{
  "status": "confirmed | outstanding | overdue",
  "confirmedAt": "ISO-8601 | null",
  "documents": [{ "documentId": "uuid", "confirmedAt": "ISO-8601|null" }],
  "nextDocumentId": "uuid | null"
}
```

The public shape **never** contains other people's names, statuses, typed names, IPs or user agents (FR-034).

### `AcknowledgementReportRow` (owners and admins only)

```json
{
  "audienceMemberId": "uuid",
  "user": { "id": "uuid", "name": "nameSnapshot or current", "email": "string|null", "avatarUrl": "string|null" },
  "status": "confirmed | outstanding | overdue | left",
  "removed": false,
  "groupIds": ["uuid"],
  "accessBlockedDocumentIds": ["uuid"],
  "acknowledgements": [{
    "id": "uuid",
    "documentId": "uuid",
    "round": 1,
    "method": "app | email | in_person",
    "createdAt": "ISO-8601",
    "recordedBy": { "id": "uuid", "name": "string" } ,
    "typedName": "string|null",
    "briefingDate": "YYYY-MM-DD|null",
    "version": { "id": "uuid", "documentUpdatedAt": "ISO-8601" },
    "confirmedEarlierVersion": false,
    "ipAddress": "string|null",
    "userAgent": "string|null"
  }]
}
```

`recordedBy` is `null` unless the method is `in_person`.

---

## acknowledgementRequests.*

### `acknowledgementRequests.preview`
- **Body**: `{ documentId, userIds?: uuid[], groupIds?: uuid[], everyone?: boolean, includeNested?: boolean }`
- **Auth**: `can(actor, "update", document)` or admin.
- **Rate limit**: `OneHundredPerMinute`.
- **Response**: `{ audienceCount, grantCount: { guests, others }, blockedCount, overLimit: boolean, documents: [{id,title}] }` (FR-004). Counts only, no names.

### `acknowledgementRequests.create`
- **Body**: `{ documentId, userIds?, groupIds?, everyone?, dueAt? (default now+14d), message? (≤2000), requireTypedName? (false), includeNested? (false) }`
- **Auth**: `createAcknowledgementRequest` on the document. That ability requires `update` or admin, a published, active, non-template document and `isEnabled` (FR-001).
- **Errors**:
  - 400: no audience; audience over 10,000 (`"Audience exceeds 10,000 people"`); `dueAt` in the past or more than a year ahead; an open request already exists (`data.openRequestId`).
  - 403: draft, template, archived or read-only document.
- **Effects**:
  - In one transaction: create the request, covered documents, targets and members, make grants (R10) and write the audit event.
  - After commit: queue first emails and in-app notifications, and emit websocket events.
- **Response**: `AcknowledgementRequest`, plus `data.blocked: [{ userId, name, documentIds }]` for people who couldn't be granted access (visible to the creator).

### `acknowledgementRequests.info`
- **Body**: `{ id }` or `{ documentId }`. With `documentId`, returns the open request, or the latest closed one for owners.
- **Auth**: `read` on the request (readers of the document; withdrawn requests are admin only).
- **Response**: `AcknowledgementRequest` with `policies` (`update`, `reask`, `close`, `withdraw`, `nudge`, `viewReport`, `export`, `recordInPerson`, `confirm`).

### `acknowledgementRequests.list`
- **Body**: `{ filter: "toConfirm" }` | `{ documentId, includeWithdrawn?: boolean }`, plus pagination (`offset`, `limit` ≤ 100).
- **Auth**:
  - `toConfirm`: the actor's active, outstanding memberships in open requests on enabled teams (US1 To confirm list).
  - `documentId`: `read` on the document. Owners and admins see closed history (FR-002). `includeWithdrawn` requires admin.
- **Response**: `AcknowledgementRequest[]` (public shape only).

### `acknowledgementRequests.update`
- **Body**: `{ id, addUserIds?, removeUserIds?, addGroupIds?, removeGroupIds?, everyone?, dueAt?, message?, requireTypedName?, documentIds? (pack covered-set update) }`
- **Auth**: `manage` (the request is open).
- **Effects**:
  - Re-sync the audience (R9): new members get first emails and grants.
  - Removed members are soft-removed and their unconfirmed grants revoked.
  - A new `dueAt` changes reminder slots and Overdue status.
  - Turning `requireTypedName` on affects only future confirmations.
- **Errors**: 400 for invalid `dueAt` or an audience out of bounds; 403 when the request is closed or withdrawn (US5-AS7).
- **Response**: `AcknowledgementRequest`.

### `acknowledgementRequests.reask`
- **Body**: `{ id }`
- **Auth**: `manage`.
- **Effects**: `round += 1` and `roundStartedAt = now`. All active members become outstanding and get first emails again. Earlier links stop working.
- **Response**: `AcknowledgementRequest`.

### `acknowledgementRequests.close`
- **Body**: `{ id }`
- **Auth**: `manage`.
- **Effects**: `state = closed` with `closedReason = manual`.
- **Response**: `AcknowledgementRequest`.

### `acknowledgementRequests.withdraw`
- **Body**: `{ id }`
- **Auth**: `manage`.
- **Effects**: Revoke request-made grants and write the audit event. With zero acknowledgements, the request is hard-deleted. Otherwise `state = withdrawn` (FR-008).
- **Response**: `{ success: true, deleted: boolean }`.

### `acknowledgementRequests.nudge`
- **Body**: `{ id }`
- **Auth**: `manage`.
- **Rate limit**: `TenPerHour`.
- **Effects**: Queue one nudge per outstanding member. Ledger slot `nudge-<localDate>` and the daily cap apply (FR-037).
- **Response**: `{ queued: number, skipped: number }`.

### `acknowledgementRequests.report`
- **Body**: `{ id, round?: number (default current), status?: "confirmed"|"outstanding"|"overdue"|"left", groupId?: uuid, method?: "app"|"email"|"in_person", query?: string }`, plus pagination (`limit` ≤ 250).
- **Auth**: `viewReport` (`update` on the document or admin; withdrawn requests are admin only). Works when the feature is disabled if the team is entitled and the actor is an admin (FR-041).
- **Response**: `{ rows: AcknowledgementReportRow[], rounds: [{ round, startedAt, confirmedCount, audienceCount }], totals: { confirmed, outstanding, overdue, left } }` (FR-036). Filters combine with `Op.and`.

### `acknowledgementRequests.export`
- **Body**: `{ id }`
- **Auth**: `export` (same as `viewReport`).
- **Rate limit**: `TenPerHour`.
- **Effects**: Creates a `FileOperation` (`type: export`, `format: acknowledgement-evidence`, `documentId`, `options.acknowledgementRequestId`) and writes the `acknowledgementRequests.export` event. The ZIP layout is defined in [evidence-export.md](./evidence-export.md).
- **Response**: `{ fileOperation: FileOperation }`.

### `acknowledgementRequests.recordInPerson`
- **Body**: `{ id, userIds: uuid[] (1..500), briefingDate?: "YYYY-MM-DD" (default today in the recorder's timezone) }`
- **Auth**: `recordInPerson` (the actor manages a group in the targets, or any group for Everyone).
- **Response**: `{ results: [{ userId, result: "recorded"|"already_confirmed"|"not_in_audience"|"not_in_your_group"|"invalid_date" }] }`. Rows that aren't eligible record nothing (US4-AS2).

### `acknowledgementRequests.importSignInSheet`
- **Body**: `{ id, attachmentId }`. The attachment is uploaded through the existing `attachments.create` with preset `AttachmentPreset.Import` and a `text/csv` content type.
- **Auth**: `recordInPerson`, and `read` on the attachment. The attachment's `teamId` and `userId` must match the actor.
- **Errors**: 400 for a missing `email` header, malformed CSV, or more than 2,000 data rows. The limit is enforced while streaming, and nothing is recorded (US4-AS4).
- **Response**: `{ results: [{ row: number, email: string, result: "recorded"|"already_confirmed"|"unknown_email"|"not_in_audience"|"not_in_your_group"|"invalid_date" }], summary: { [result]: count } }`

---

## acknowledgements.*

### `acknowledgements.create` (confirm in the app)
- **Body**: `{ requestId, documentId, documentUpdatedAt: ISO-8601, typedName?: string }`
- **Auth**: `auth({ type: AuthenticationType.APP })`. API keys and OAuth/MCP tokens get 403 (FR-017). The actor needs `confirm` on the request (an active audience member, open request, feature enabled) and `read` on the document.
- **Errors**:
  - 400 `"Typed name is required"` when required and blank (FR-016).
  - 409 `DocumentChanged` `{ data: { documentUpdatedAt } }` when the version shown isn't current (R4).
  - 403 when the actor isn't a member or the request is closed.
- **Idempotency**: If an acknowledgement already exists for `(member, document, round)`, the endpoint returns it unchanged (FR-015).
- **Response**: `{ acknowledgement: { id, documentId, round, method: "app", createdAt, versionId }, request: AcknowledgementRequest }`

### `acknowledgements.emailInfo` (unauthenticated)
- **Body**: `{ token }`
- **Auth**: none (no `auth()` middleware). The token is validated as in [email-confirm.md](./email-confirm.md).
- **Rate limit**: `TwentyFivePerMinute`.
- **Response (valid)**:

  ```json
  {
    "member": { "name": "Ana Ruiz" },
    "team": { "name": "...", "avatarUrl": "..." },
    "request": { "message": "...", "dueAt": "...", "requireTypedName": true },
    "documents": [{ "id": "uuid", "title": "...", "icon": null, "color": null, "data": { "ProseMirror": "JSON" }, "updatedAt": "ISO" }],
    "confirmation": null
  }
  ```

  `confirmation` is `{ confirmedAt, method }` when the person already confirmed in the round. Opening the link never records anything.
- **Response (invalid)**: 403 `{ error: "acknowledgement_link_invalid", data: { reason: "invalid" | "closed" | "withdrawn" | "superseded" | "removed" | "inactive_user" | "disabled" } }`, with no document content (US2-AS4).

### `acknowledgements.emailConfirm` (unauthenticated)
- **Body**: `{ token, versions: { [documentId]: ISO-8601 }, typedName?: string }`
- **Auth**: none. The token is revalidated.
- **Rate limit**: `TenPerMinute`.
- **Effects**: Records `method: "email"` acknowledgements for **all outstanding covered documents** in one transaction (US7-AS4), with the IP and user agent of the confirming browser. Typed-name and version checks follow `acknowledgements.create`.
- **Response**: `{ confirmation: { confirmedAt, method: "email" }, member: { name } }`. Idempotent.

---

## Changes to existing endpoints

- `documents.info` and `documents.list`: no change. The client fetches requests separately, so document payloads don't grow.
- `documents.memberships` / `userMemberships.*` presenters: add `acknowledgementRequestId`.
- `events.list` (`auditLog: true`): new event names appear (FR-040).
- `teams.update`: accepts `preferences.policyAcknowledgements: boolean` (admin only, existing rule).
- `fileOperations.info|redirect`: authorized to the export creator and admins by the existing policy.

## Scopes (`shared/helpers/AuthenticationHelper.ts`)

- **Read scope**: `acknowledgementRequests.info`, `acknowledgementRequests.list`, `acknowledgementRequests.report`, `acknowledgementRequests.preview`.
- **Write scope**: `acknowledgementRequests.create|update|reask|close|withdraw|nudge|export|recordInPerson|importSignInSheet`.
- `acknowledgements.create` is APP-only whatever the scope.
