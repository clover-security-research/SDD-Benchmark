# Contract: RPC API

All endpoints are `POST /api/<name>` with a JSON body, except `importSheet`, which takes `multipart/form-data`. They follow Outline's conventions:

- Responses are `{ ok, status, data, policies?, pagination? }`.
- Errors are `{ ok: false, error, message, status }`.
- Bodies are validated with zod schemas in `schema.ts`.
- Routes use `auth()` unless marked **public**.
- `documentId` accepts an id or a urlId slug. The loaded document's `id` is used afterwards.

Every authenticated endpoint returns `403 AuthorizationError` when the feature is disabled (R15), except `info`, `list` and `report`, which stay readable for owners and admins so closed records remain available.

## acknowledgementRequests

### `acknowledgementRequests.audienceCount`

This endpoint powers the dialog's live count and access-issues list. It does not write anything.

- **Request**:

  ```json
  {
    "documentId": "…",
    "userIds": [],
    "groupIds": [],
    "everyone": false,
    "includeChildDocuments": false
  }
  ```

- **Response `data`**:

  ```json
  {
    "count": 260,
    "guestCount": 4,
    "accessGrants": 12,
    "accessIssues": [{ "userId": "…", "documentId": "…" }],
    "overLimit": false,
    "coveredDocumentIds": ["…"]
  }
  ```

- **Auth**: `createAcknowledgementRequest` on the document, or `manage` on the existing request.

### `acknowledgementRequests.create`

- **Request**:

  ```json
  {
    "documentId": "…",
    "userIds": ["…"],
    "groupIds": ["…"],
    "everyone": false,
    "dueAt": "2027-01-21T00:00:00Z",
    "message": "…",
    "requireTypedName": true,
    "includeChildDocuments": false
  }
  ```

  `dueAt` is optional and defaults to now plus 14 days. `message` is optional and limited to 1,000 characters.
- **Response**: `200` with `data` as an AcknowledgementRequest (owner view) and `policies`.
- **Errors**:

  | Status | Error | When |
  |---|---|---|
  | 400 | `ValidationError` | Due date out of range, message too long, or empty audience. |
  | 400 | `AcknowledgementAudienceTooLarge` | More than 10,000 people. |
  | 400 | `AcknowledgementAccessError` | `data.accessIssues[]` lists the problems (FR-009). |
  | 400 | `InvalidRequestError` | The document is a draft, template, archived or deleted. |
  | 409 | `AcknowledgementRequestExists` | `data.requestId` points to the open request (FR-002). |
  | 403 | | Not allowed. |

- **Side effects**: audience rows, access grants, `acknowledgement_requests.create` and `access_granted` events, and, after commit, the `AcknowledgementRequestNotificationsTask` (first emails and in-app notifications).

### `acknowledgementRequests.info`

- **Request**: `{ "id": "…" }` or `{ "documentId": "…" }`. The `documentId` form returns the open request, or `null`, for this document or any request covering it.
- **Response `data`**: [AcknowledgementRequest](#acknowledgementrequest-object), shaped by the viewer:

  | Viewer | Fields returned |
  |---|---|
  | Owner or admin | All request fields, aggregates and `versions`. |
  | Audience member | Request fields except audience lists, plus aggregates, `myStatus`, `myAcknowledgements`, `myProgress` and `versions`. |
  | Other reader | Aggregates only. |

### `acknowledgementRequests.list`

- **Request**:

  ```json
  {
    "filter": "pending",
    "documentId": "…",
    "offset": 0,
    "limit": 25
  }
  ```

  `filter` is one of `pending`, `mine` or `document`. `pending` is the To confirm list: open requests where the viewer is outstanding. `document` is the request history for one document, available to owners and admins only. Withdrawn requests are included only for admins with `includeWithdrawn: true`.
- **Response**: a paginated array of AcknowledgementRequest.

### `acknowledgementRequests.update`

- **Request**: `{ "id": "…" }` plus any of `userIds`, `groupIds`, `everyone`, `dueAt`, `message` and `includeChildDocuments` (which recomputes `coveredDocumentIds`).
- **Auth**: `manage`. The request must be open.
- **Effects**:
  - New audience members are checked for access (R2) and sent the first email.
  - Removed members get `removedAt`, and their confirmations are kept.
  - Changing the due date recomputes reminder slots, and slots already sent are not re-sent.
- **Errors**: the same as `create`.

### `acknowledgementRequests.reask`

- **Request**: `{ "id": "…" }`
- **Effects**: `round += 1`. Earlier-round tokens become invalid. First emails go to all active members. The `.reask` event is recorded.

### `acknowledgementRequests.close`

- **Request**: `{ "id": "…" }`
- **Effects**: `state = closed` with `closeReason = manual`.

### `acknowledgementRequests.withdraw`

- **Request**: `{ "id": "…" }`
- **Effects**: `state = withdrawn`. Request-granted memberships are revoked (R3). Confirmations are kept.

### `acknowledgementRequests.nudge`

- **Request**: `{ "id": "…" }`
- **Response**: `{ "data": { "queued": 47, "skipped": 3 } }`. People are skipped when the daily limit applies or they cannot open the policy.

### `acknowledgementRequests.report`

- **Request**:

  ```json
  {
    "id": "…",
    "round": 2,
    "status": ["overdue"],
    "groupId": "…",
    "method": ["email"],
    "documentId": "…",
    "scope": "all",
    "offset": 0,
    "limit": 100
  }
  ```

  `round` defaults to the current round. `scope` is `all` or `mine`; `mine` is for in-person recorders.
- **Auth**: `manage`, or `recordInPerson` with `scope: "mine"`. A withdrawn request needs an admin.
- **Response**: a paginated array of [ReportRow](#reportrow-object), plus `data.rounds: [{ round, startedAt, confirmedCount }]` for "Earlier rounds".

### `acknowledgementRequests.recordInPerson`

- **Request**:

  ```json
  {
    "id": "…",
    "userIds": ["…"],
    "briefingDate": "2027-01-10",
    "documentIds": ["…"]
  }
  ```

  `briefingDate` defaults to today. `documentIds` defaults to every covered document.
- **Response**: `{ "data": { "results": [{ "userId": "…", "outcome": "recorded" }] } }`. `outcome` is one of `recorded`, `already_confirmed`, `out_of_scope`, `not_in_audience`, `self` or `invalid_date`.

### `acknowledgementRequests.importSheet`

- **Request**: `multipart/form-data` with `id`, `file` (a CSV of at most 1 MB) and an optional `documentIds`. The CSV has the column `email` and an optional `date` column.
- **Response**: `{ "data": { "results": [{ "row": 2, "email": "…", "outcome": "unknown_email" }] } }`. `outcome` is one of `recorded`, `already_confirmed`, `unknown_email`, `out_of_scope`, `duplicate` or `invalid_date`.
- **Errors**: `400 ValidationError("Sheets can have at most 2,000 rows")` is raised while streaming, and nothing is recorded.

### `acknowledgementRequests.export`

- **Request**: `{ "id": "…", "includeWithdrawn": false }`. Only admins can export a withdrawn request.
- **Response**: `{ "data": { "fileOperation": FileOperation } }`. The ZIP link is emailed when it is ready (FR-031), and the download goes through `fileOperations.redirect` (requester or admin only).

## acknowledgements

### `acknowledgements.create`

Confirms in Outline, or via an integration when the API key, OAuth or MCP auth type is used.

- **Request**:

  ```json
  {
    "requestId": "…",
    "documentId": "…",
    "versionHash": "…",
    "typedName": "Ana Ruiz"
  }
  ```

  `typedName` is required when the request needs it.
- **Response**: `200 { data: Acknowledgement (own), alreadyConfirmed: boolean, progress: { confirmed, total } }`
- **Errors**:

  | Status | Error | When |
  |---|---|---|
  | 400 | `ValidationError` | The typed name is missing. |
  | 409 | `AcknowledgementVersionMismatch` | `data.currentVersionHash` is included. |
  | 403 | | The person is not in the audience or cannot open the document. |
  | 400 | | The request is not open. |

### `acknowledgements.preview` (**public**)

- **Request**: `{ "token": "…" }`
- **Rate limit**: `rateLimiter(RateLimiterStrategy.TenPerMinute)` plus an IP failure counter.
- **Response `data`**:

  ```json
  {
    "person": { "name": "Ana Ruiz", "maskedEmail": "a•••@example.com" },
    "request": { "message": "…", "dueAt": "…", "requireTypedName": true, "ownerName": "…" },
    "documents": [{ "id": "…", "title": "…", "content": "…", "versionHash": "…", "confirmedAt": null }],
    "alreadyConfirmed": false
  }
  ```

  For packs, `documents` lists every covered document.
- **Errors**: every invalid case returns the same `403 { error: "authorization_error", message: "This link is no longer valid" }` (FR-019).

### `acknowledgements.confirmFromEmail` (**public**)

- **Request**:

  ```json
  {
    "token": "…",
    "documentId": "…",
    "versionHash": "…",
    "typedName": "…"
  }
  ```

  `typedName` is only needed when the request requires it.
- **Response**: `{ "data": { "confirmedAt": "…", "alreadyConfirmed": false, "progress": { … } } }`
- **Behaviour**: the confirmation is recorded with `method = email` for the addressed person, with the IP address and user agent of this request.

## Objects

### AcknowledgementRequest object

```ts
interface AcknowledgementRequestPresentation {
  id: string;
  documentId: string;
  coveredDocumentIds: string[];
  includeChildDocuments: boolean;
  createdBy: { id: string; name: string };
  message: string | null;
  requireTypedName: boolean;
  dueAt: string;
  round: number;
  roundStartedAt: string;
  state: "open" | "closed" | "withdrawn";
  closedAt: string | null;
  closeReason: string | null;
  createdAt: string;
  // aggregates (everyone who can read)
  audienceCount: number;
  confirmedCount: number;
  overdueCount: number;
  // viewer-specific (audience members)
  myStatus?: AcknowledgementStatus;
  myProgress?: { confirmed: number; total: number; nextDocumentId: string | null };
  myAcknowledgements?: { documentId: string; createdAt: string; method: string }[];
  versions?: Record<string, string>; // documentId → contentHash
  // owner/admin only
  audience?: { userIds: string[]; groupIds: string[]; everyone: boolean };
}
```

### ReportRow object

This object is returned only to owners and admins, or to in-scope recorders.

```ts
interface AcknowledgementReportRow {
  user: { id: string; name: string; email: string | null; avatarUrl: string | null };
  status: AcknowledgementStatus;
  removedFromAudience: boolean;
  groups: { id: string; name: string }[];
  documents: {
    documentId: string;
    acknowledgedAt: string | null;
    method: AcknowledgementMethod | null;
    recordedBy: { id: string; name: string } | null;
    typedName: string | null;
    briefingDate: string | null;
    versionId: string | null;
    versionHash: string | null;
    ipAddress: string | null;
    userAgent: string | null;
  }[];
}
```

`email` follows the existing `TeamPreference.EmailDisplay` rules.
