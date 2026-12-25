# Contract: Acknowledgements API (authenticated)

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

This contract covers the authenticated RPC endpoints. They follow the existing `resource.action` convention, with POST bodies and the usual `{ data, policies }` response envelope. Every route uses `auth()`, `validate(schema)`, `transaction()` where it writes, and `rateLimiter` on the sensitive actions. The signed-out link endpoints are in [acknowledgement-links.md](./acknowledgement-links.md).

Request and response schemas are defined with Zod in `server/routes/api/acknowledgementRequests/schema.ts` and `server/routes/api/acknowledgementResponses/schema.ts`. Presenters are in `server/presenters/acknowledgementRequest.ts` and `server/presenters/acknowledgementResponse.ts`.

## Authorization summary

| Endpoint | Allowed for | Policy basis |
|---|---|---|
| `acknowledgementRequests.info` | Anyone who can read the document | `read` on document |
| `acknowledgementRequests.report` | Document owners, workspace admins | `read` on request with admin or owner check |
| `acknowledgementRequests.create`, `update`, `askAgain`, `close`, `withdraw`, `export`, `nudge` | Anyone who can edit the document, workspace admins | `update` on document |
| `acknowledgementResponses.create` | Audience member for themselves | Audience membership check in the command |
| `acknowledgementResponses.recordInPerson`, `importSignInSheet` | Group admins of a group in the audience (all groups for "Everyone"), workspace admins | `update` on audience member, `isGroupAdmin` |

A refused request returns the standard authorization error and writes nothing (FR-038).

## acknowledgementRequests.create

Starts a request on a published document.

**Request**

```json
{
  "documentId": "uuid",
  "audience": {
    "userIds": ["uuid"],
    "groupIds": ["uuid"],
    "everyone": false
  },
  "dueAt": "2027-01-07T17:00:00Z",
  "message": "optional text",
  "requireTypedName": false,
  "coverNested": false
}
```

**Rules**

- `documentId` must be a published, non-archived, non-template, non-draft document. Slug input is resolved and the response uses the canonical `id` (see `AGENTS.md`).
- At least one of `userIds`, `groupIds` or `everyone: true` must be set. `everyone` cannot be combined with the others.
- `dueAt` must be in the future. It defaults to 14 days from now when omitted.
- The resolved audience must not exceed 10,000 (FR-009). The response is `400` with a message stating the limit.
- Returns `409` when the document already has an open request (FR-005).

**Response** `200`: `data` is the presented request with `audienceCount`, `round: 1`, and `status: "open"`. `policies` is `presentPolicies` for the request.

**Side effects**: writes audience rows, grants read access on nested documents the audience cannot open (FR-006), writes an `acknowledgement_requests.create` event, and schedules the first email to each outstanding member through `AcknowledgementRequestEmail`.

## acknowledgementRequests.info

**Request**: `{ "documentId": "uuid" }`

**Response** `200`: `data` contains the open request (or `null`), the document's pack progress for the caller, and the caller's own status. It never includes names, statuses of other people, methods or device details (FR-030, SC-006). `policies` is `presentPolicies`.

## acknowledgementRequests.report

**Request**: `{ "requestId": "uuid", "round": 1, "status": "confirmed|outstanding|overdue|left", "groupId": "uuid", "method": "app|email|in_person", "limit": 25, "offset": 0 }`

**Response** `200`: paginated rows, one per audience member for the given round. Each row includes `status`, `acknowledgedAt`, `method`, `recordedBy`, `typedName`, `ip`, `userAgent`. Earlier rounds are returned on request with `round`, and the response includes the list of available rounds so the UI can show them under "Earlier rounds" (FR-028).

**Authorization**: owners and workspace admins only. Any other caller receives `403`.

## acknowledgementRequests.pending

Lists the caller's open requests in the workspace that they still have to confirm in the current round, for the "To confirm" list on Home (User Story 1, FR-011). Added after the first contract draft.

**Request**: `{}`

**Response** `200`: `data` is an array of presented requests, each with `documentTitle` and `documentPath`. Closed and withdrawn requests are excluded, and so are requests the caller has already confirmed in the current round. `policies` is `presentPolicies` for the listed requests.

**Authorization**: any signed-in member of the workspace. The list is empty when the workspace has no acknowledgements.

## acknowledgementRequests.update

Changes the audience, due date, message or nested coverage of an open request (FR-007).

**Request**: `{ "requestId": "uuid", "audience": { ... }, "dueAt": "...", "message": "..." }`

**Rules**: changing `coverNested` on an open request is refused, because it would change what people have to confirm. The owner must close the request and start a new one. Changes to the audience follow the rules in FR-008 for removals.

**Side effects**: writes the `acknowledgement_requests.update` event with the changed fields. Sends the first email to newly added members only.

## acknowledgementRequests.askAgain

Starts a new round (FR-025).

**Request**: `{ "requestId": "uuid" }`

**Rules**: the request must be open. Earlier-round responses are kept. Every audience member becomes outstanding in the new round.

**Side effects**: increments `round`, writes `acknowledgement_requests.ask_again`, and sends the first email to every audience member. Old-round links stop recording (FR-018, A4).

## acknowledgementRequests.close

**Request**: `{ "requestId": "uuid" }`

**Rules**: the request must be open. Closing stops banners, reminders and new confirmations, and keeps the report and export available (FR-033).

**Side effects**: sets `status: "closed"` and `closedAt`, writes `acknowledgement_requests.close`.

## acknowledgementRequests.withdraw

**Request**: `{ "requestId": "uuid", "reason": "optional text" }`

**Rules**: the request must be open. Withdrawn requests disappear from banners, the "To confirm" list and the Report, stop sending reminders, and stop accepting confirmations (FR-034). Responses are retained and hidden from normal views (A6).

**Side effects**: sets `status: "withdrawn"` and `withdrawnAt`, writes `acknowledgement_requests.withdraw`.

## acknowledgementRequests.nudge

Sends one extra reminder to every outstanding member (FR-027).

**Request**: `{ "requestId": "uuid" }`

**Rules**: at most one nudge per person per day, through the same `lastReminderAt` guard used by the scheduled reminders (SC-004). Confirmed people never receive one.

**Response** `200`: `{ "sent": 3 }`.

## acknowledgementRequests.export

Starts a background evidence export (FR-035).

**Request**: `{ "requestId": "uuid", "round": 1 }`

**Response** `200`: `data` is the presented `FileOperation` (state `creating`). The owner receives an email with a download link when the job finishes.

**Side effects**: creates a `FileOperation` of type `export` and queues `ExportAcknowledgementTask`. Writes `acknowledgement_requests.export`.

## acknowledgementResponses.create

In-app confirmation by an audience member (FR-010, User Story 1).

**Request**: `{ "requestId": "uuid", "typedName": "optional, required when the request requires it" }`

**Rules**

- The caller must be in the audience for the current round, and the request must be open.
- The typed name is required when the request requires it. It is trimmed and stored.
- Inserts one response per covered document in one transaction. Repeats return the existing response unchanged (FR-012, User Story 1, scenario 4).
- The method is `app`. The IP address and user agent come from the request context.

**Response** `200`: `data` is the caller's own response set for the round, with `status` (`confirmed` or `outstanding`) and per-document progress.

**Side effects**: writes `acknowledgement_responses.create`, and emits a websocket update to the document room (SC-005).

## acknowledgementResponses.recordInPerson

Records in-person briefings for selected audience members (FR-020, FR-023).

**Request**

```json
{
  "requestId": "uuid",
  "userIds": ["uuid"],
  "briefingDate": "2027-01-02"
}
```

**Rules**

- The caller must be a group admin of a group in the audience (`isGroupAdmin`), or any group member when the audience is "Everyone" (FR-021).
- `briefingDate` defaults to today when omitted.
- Existing confirmations in the round are kept unchanged (User Story 4, scenario 5).
- Refused with `403` when the caller manages no group in the audience, with nothing recorded (User Story 4, scenario 3).

**Response** `200`: `{ "recorded": 2, "skipped": 0 }`.

## acknowledgementResponses.importSignInSheet

Uploads a sign-in sheet as CSV (FR-020, FR-022).

**Request**: multipart form with `requestId`, `file` (CSV), and optional `briefingDate` fallback. The CSV must have an `email` column and may have a `date` column.

**Rules**

- Refused before parsing when the file has more than 2,000 data rows. The message states the limit (User Story 4, scenario 4).
- Rows whose email matches an audience member are recorded with `method: in_person`, `recordedById: caller`, and the row's date or today (FR-023).
- Rows that do not match are returned in the response and not recorded (FR-022).
- Matching is case-insensitive, within the workspace, and uses exact equality (AGENTS.md account-linking rule).
- The file is read through a size-limited reader. Oversized uploads stop reading before buffering the whole file (AGENTS.md untrusted-input rule).

**Response** `200`: `{ "recorded": 1, "unmatched": [{ "line": 3, "email": "unknown@example.com" }] }`.

## Events written to the audit log

Every write above writes one `Event` (`server/models/Event.ts`). Names:

| Event name | Written by |
|---|---|
| `acknowledgement_requests.create` | `create` |
| `acknowledgement_requests.update` | `update` |
| `acknowledgement_requests.ask_again` | `askAgain` |
| `acknowledgement_requests.close` | `close` and auto-close |
| `acknowledgement_requests.withdraw` | `withdraw` |
| `acknowledgement_requests.export` | `export` |
| `acknowledgement_responses.create` | `create` (app and email) |
| `acknowledgement_responses.record_in_person` | `recordInPerson` and `importSignInSheet` |

Event names must also be added to the `Event` name union in `server/types.ts`. Websocket cases for these events go in `server/queues/processors/WebsocketsProcessor.ts`.

## Errors

| Status | When |
|---|---|
| `400` | Validation failure, audience over the limit, sign-in sheet over 2,000 rows, due date in the past. |
| `403` | Caller lacks the role in the permissions table. |
| `404` | Document or request not found, or not visible to the caller. Returned without revealing whether the request exists for documents the caller cannot read. |
| `409` | A document already has an open request, or a withdrawn or closed request is changed. |

Error messages are user-friendly and never include email addresses of other people, device details, or internal IDs.
