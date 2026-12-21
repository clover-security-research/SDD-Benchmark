# Contract: API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) | **Research**: [../research.md](../research.md)

All endpoints follow the repository's RPC style: `POST /api/<namespace>.<method>` with a JSON body (multipart where stated), validated by a zod schema in the route folder's `schema.ts`, answered as `{ data, policies?, pagination? }`. Errors use the classes in `server/errors.ts`.

Routes live in `server/routes/api/acknowledgementRequests/` and `server/routes/api/acknowledgements/`.

## Conventions used below

- **Auth** `any`: `auth()` — session, API key, OAuth or MCP, subject to scope. `app`: `auth({ type: AuthenticationType.APP })` — a signed-in person in the app only. `none`: no auth middleware; any session cookie is ignored.
- **Enabled**: the route refuses with `400 validation_error` ("Policy acknowledgements are not enabled") unless `AcknowledgementHelper.isEnabled(team)` (installation switch, plan and workspace preference).
- Document parameters accept a UUID or URL slug; after loading, the document's `id` is used for every query and write.
- A request or document the caller may not see answers `403`/`404` exactly as other resources do. The two email-link endpoints answer one uniform `404` for every failure.

## Shapes

### AcknowledgementRequest (summary)

Returned to everyone allowed to `read` the request. Contains no data about other individuals.

```jsonc
{
  "id": "uuid",
  "documentId": "uuid",
  "documentTitle": "Code of Conduct",
  "createdByName": "Priya Shah",
  "message": "Please read before 1 Feb.",     // null if none
  "dueAt": "2027-01-04T23:59:59.000Z",
  "requireTypedName": false,
  "includeChildren": true,
  "state": "open",                              // open | closed | withdrawn
  "round": 1,
  "createdAt": "…",
  "closedAt": null,
  "withdrawnAt": null,
  "coveredDocumentCount": 13,
  "progress": { "confirmed": 212, "total": 260 },
  "viewer": {
    "inAudience": true,
    "status": "outstanding",                    // confirmed | outstanding | overdue | null when not in audience
    "confirmedCount": 3,                        // covered documents confirmed this round
    "nextDocumentId": "uuid",                   // next unconfirmed covered document, or null
    "documents": [                              // only covered documents the viewer can read
      {
        "documentId": "uuid",
        "title": "…",
        "contentHash": "sha256-hex",            // omitted when the viewer cannot read the content
        "acknowledgedAt": null,
        "method": null
      }
    ],
    "canRecordInPerson": false
  }
}
```

Added only when the caller has `readReport`:

```jsonc
{
  "audience": {
    "everyone": false,
    "userIds": ["uuid"],
    "groupIds": ["uuid"]
  },
  "audienceSyncedAt": "…",                      // null while the audience is still being prepared
  "counts": { "confirmed": 212, "outstanding": 40, "overdue": 8, "left": 3, "needsAccess": 2 },
  "rounds": [{ "number": 1, "startedAt": "…" }],
  "closeReason": null
}
```

`policies` for the request carry the abilities `read`, `readReport`, `manage`, `acknowledge`, `recordInPerson`, `export`.

### AcknowledgementRow (report row)

Returned only by `acknowledgements.list`.

```jsonc
{
  "userId": "uuid",
  "name": "Sam Ortiz",
  "email": "sam@example.com",
  "status": "confirmed",                        // confirmed | outstanding | overdue | left | needs_access
  "source": "group",                            // user | group | everyone
  "addedAt": "…",
  "accessGranted": true,
  "acknowledgedAt": "…",                        // when every covered document was confirmed; else null
  "documents": [
    {
      "documentId": "uuid",
      "title": "…",
      "acknowledgedAt": "…",
      "method": "in_person",                    // app | email | in_person
      "typedName": null,
      "recordedByName": "Lee Park",
      "briefedOn": "2027-01-02",
      "snapshotId": "uuid",
      "ip": "203.0.113.9",                      // owners and admins only
      "userAgent": "…"                          // owners and admins only
    }
  ]
}
```

---

## acknowledgementRequests

### `acknowledgementRequests.preview`

Auth `any` · Enabled

Body: `{ documentId, includeChildren?, everyone?, userIds?, groupIds?, id? }` (`id` when previewing an edit of an existing request).

Requires `createAcknowledgementRequest` on the document (or `manage` on the request).

Returns:

```jsonc
{
  "data": {
    "audienceCount": 260,
    "newAccessCount": 14,
    "newAccessGuestCount": 2,
    "leftOut": [{ "userId": "uuid", "name": "…", "reason": "cannot_share" }],   // first 100, plus leftOutCount
    "leftOutCount": 0,
    "coveredDocuments": [{ "documentId": "uuid", "title": "…" }],
    "excludedDocuments": [{ "documentId": "uuid", "title": "…", "reason": "draft" }]   // draft | archived | template | no_permission | covered_by_other_request
  }
}
```

`400` when the audience exceeds 10,000 (message includes the count). Names of users are returned only for users the caller may `read`.

### `acknowledgementRequests.create`

Auth `any` · Enabled · rate limited

Body: `{ documentId, dueAt?, message?, requireTypedName?, includeChildren?, everyone?, userIds?, groupIds? }`. `dueAt` defaults to 14 days ahead.

Requires `createAcknowledgementRequest` on the document.

Refuses with `400` when: the document is a draft, template, archived or deleted; the audience is empty or larger than 10,000; a user or group is not an active member of the same workspace; `dueAt` is not in the future or is more than a year away; `message` exceeds 1,000 characters; the document (or a nested document that would be covered) is already covered by an open request.

Effect: creates the request, round 1, audience entries and covered documents in one transaction; schedules the audience sync (member rows, access grants, emails, notifications) after commit. Audit event `acknowledgementRequests.create`.

Returns the summary with owner fields.

### `acknowledgementRequests.info`

Auth `any`

Body: `{ id }` or `{ documentId }`. With `documentId`, returns the open request covering that document if there is one, otherwise `data: null`.

Requires `read` on the request.

### `acknowledgementRequests.list`

Auth `any` · paginated

Body: `{ filter?: "to_confirm" | "managed", documentId?, state? }`

- `to_confirm` (default): open requests where the caller is in the audience, `ready`, and has not confirmed every covered document. Empty when the feature is not enabled.
- `managed`: requests the caller has `readReport` on. Workspace admins get every request in the workspace. Includes closed and withdrawn requests.
- `documentId`: the history of requests on one document, filtered to those the caller may `read`.

### `acknowledgementRequests.update`

Auth `any` · Enabled

Body: `{ id, dueAt?, message?, everyone?, userIds?, groupIds? }`

Requires `manage`. Changing the audience sets `audienceUpdatedById` to the caller and schedules the audience sync. The same validation as create applies. Audit event `acknowledgementRequests.update`.

### `acknowledgementRequests.ask_again`

Auth `any` · Enabled · rate limited

Body: `{ id }`. Requires `manage`.

Effect, in one transaction under a lock on the request: increments `round`, inserts the round row, replaces the active covered-document set with the documents that qualify now, clears `lastReminderSlot`; then schedules the audience sync, which drops people with no remaining source and emails everyone. Audit event `acknowledgementRequests.ask_again`.

### `acknowledgementRequests.close`

Auth `any` · Enabled

Body: `{ id }`. Requires `manage`. Sets `state = closed`. Audit event `acknowledgementRequests.close`.

### `acknowledgementRequests.withdraw`

Auth `any` · Enabled

Body: `{ id }`. Requires `manage`.

Effect under a lock on the request: deletes every request grant; if no acknowledgement exists on the request it is deleted and the response is `{ success: true, deleted: true }`; otherwise `state = withdrawn` and the response is `{ success: true, deleted: false }`. Audit event `acknowledgementRequests.withdraw`.

### `acknowledgementRequests.nudge`

Auth `any` · Enabled · rate limited

Body: `{ id }`. Requires `manage`.

Queues a reminder for each outstanding, `ready`, active member whose `lastEmailedAt` is null or more than 24 hours old. Returns `{ data: { queued: 37, skipped: 3 } }`.

### `acknowledgementRequests.export`

Auth `any` · rate limited

Body: `{ id }`. Requires `export` on the request (not gated by the feature switch; works for open, closed and withdrawn requests).

Creates a `FileOperation` (format `acknowledgement-evidence`) owned by the caller and returns `{ data: { fileOperation } }`. The caller is emailed when it is ready. Audit event `acknowledgementRequests.export`. See [evidence-export.md](./evidence-export.md).

---

## acknowledgements

### `acknowledgements.list`

Auth `any` · paginated

Body: `{ requestId, round?, status?, groupId?, method?, query? }`. `round` defaults to the current round.

- With `readReport`: every row of the round, filtered as asked. For an earlier round, rows are the acknowledgements given in that round.
- Without it: `read` on the request is required and exactly one row is returned — the caller's own — or none if they are not in the audience. Filters other than `round` are ignored.

`groupId` must be a group the caller may `read`.

### `acknowledgements.create`

Auth `app` · Enabled

Body: `{ requestId, documentId, contentHash, typedName? }`

Requires `acknowledge` on the request. Records for the caller only; there is no user parameter.

| Outcome | Response |
|---|---|
| Recorded | `200 { data: { acknowledgement, request } }`, method `app` |
| Already confirmed this round | `200` with the existing acknowledgement, nothing changed |
| Typed name required and missing, blank or longer than 255 | `400` |
| `contentHash` does not match the document now | `409` with `{ error: "content_changed", data: { contentHash } }`, nothing recorded |
| Not in audience, `needs_access`, suspended, request not open, document not covered | `403` |

Audit event `acknowledgements.create` with `data.method = "app"`. Emits `acknowledgementRequests.progress`.

### `acknowledgements.candidates`

Auth `app` · Enabled

Body: `{ requestId }`. Requires `recordInPerson`.

Returns `[{ userId, name, groupIds, confirmed }]` for people the caller may record: `ready` audience members of groups the caller manages, excluding the caller. `groupIds` lists only groups the caller manages. No dates, methods or device details.

### `acknowledgements.record`

Auth `app` · Enabled · rate limited

Body: `{ requestId, userIds: string[] (1–200), briefedOn? }`. `briefedOn` defaults to today.

Requires `recordInPerson`. Each listed person is checked for eligibility; ineligible ids are skipped. For each eligible person an `in_person` acknowledgement is recorded for every active covered document they have not confirmed in this round.

Returns `{ data: { recorded: ["uuid"], notRecorded: ["uuid"] } }`. `400` if `briefedOn` is in the future or before the round began. One audit event `acknowledgements.create` per person with the caller as actor and `data.method = "in_person"`. Each recorded person is notified.

### `acknowledgements.import`

Auth `app` · Enabled · rate limited · `multipart/form-data`

Fields: `requestId`, `file` (CSV, at most 1 MB).

Requires `recordInPerson`. The CSV must have a header row with an `email` column and may have a `date` column (`YYYY-MM-DD`). Column names are matched case-insensitively; other columns are ignored.

`400`, nothing recorded, when: there is no `email` column; there are more than 2,000 data rows; the file is not parseable as CSV.

Returns one result per row, in order:

```jsonc
{
  "data": {
    "recordedCount": 41,
    "results": [
      { "row": 2, "email": "sam@example.com", "result": "recorded" },
      { "row": 3, "email": "x@other.org",     "result": "not_recorded" },
      { "row": 4, "email": "kim@example.com", "result": "invalid_date" }
    ]
  }
}
```

`not_recorded` is the single answer for every ineligible row, whatever the cause. `email` echoes the uploaded value. Email matching is exact and case-insensitive within the workspace.

### `acknowledgements.email_info`

Auth `none` · rate limited per IP · `Cache-Control: no-store`

Body: `{ token }`

Success:

```jsonc
{
  "data": {
    "person": { "name": "Sam Ortiz" },
    "request": {
      "createdByName": "Priya Shah",
      "message": "…",
      "dueAt": "…",
      "requireTypedName": true,
      "teamName": "Acme"
    },
    "documents": [
      {
        "documentId": "uuid",
        "title": "…",
        "content": { "type": "doc", "content": [] },   // prepared for anonymous display
        "contentHash": "sha256-hex",
        "acknowledgedAt": null
      }
    ]
  }
}
```

Any failure — malformed or forged token, request closed or withdrawn, person removed, `needs_access`, suspended or deleted, workspace suspended, feature not enabled, no covered document still qualifies — returns `404 { "ok": false, "error": "not_found" }` with the same body. See [email-link.md](./email-link.md).

### `acknowledgements.email_confirm`

Auth `none` · rate limited per IP · `Cache-Control: no-store`

Body: `{ token, documentId, contentHash, typedName? }`

Runs every check of `email_info` again, then behaves as `acknowledgements.create` for the person the token belongs to, with method `email`:

| Outcome | Response |
|---|---|
| Recorded, or already confirmed this round | `200 { data: { documentId, acknowledgedAt, remaining } }` (`remaining` = covered documents still to confirm) |
| Typed name required and missing or invalid | `400` |
| Content changed since it was shown | `409 content_changed` with the document's new `content` and `contentHash` |
| Anything else | the uniform `404` |

Audit event `acknowledgements.create` with the person as actor and `data.method = "email"`.

---

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `documents.add_user` | If the target holds a request grant on the document, clear `acknowledgementRequestId` and apply the requested permission as an ordinary membership. |
| `documents.memberships`, `userMemberships.list` | Membership objects include `acknowledgementRequestId` (null for ordinary memberships). |
| `fileOperations.info`, `fileOperations.redirect` | Evidence exports follow the stricter `read` rule in [evidence-export.md](./evidence-export.md). |
| `fileOperations.list` | Leaves out evidence exports. |
| `teams.update` | Accepts `preferences.policyAcknowledgements` (admins only, as for other preferences). |
| `events.list` (`auditLog: true`) | Returns the new event names. |

## Assistant tools (`server/mcp/tools/acknowledgements.ts`)

| Tool | Backed by | Scope |
|---|---|---|
| `list_acknowledgement_requests` | `acknowledgementRequests.list` | read |
| `get_acknowledgement_request` | `acknowledgementRequests.info`, plus the caller's own row | read |

Both use the same presenters and authorization as the REST routes. There is no tool that records, confirms, nudges or changes a request.
