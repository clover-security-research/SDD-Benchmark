# Contract: RPC API

All methods are `POST /api/<name>` with JSON bodies, Zod schemas and the usual `{ data, policies, pagination }` envelope. Document parameters accept a UUID or slug; responses always contain the UUID.

**Abilities** (`server/policies/acknowledgementRequest.ts`)

| Ability | Granted to |
|---|---|
| `read` | Anyone who can read a covered document (not when withdrawn), and anyone with `readReport` |
| `readReport`, `export` | Can `update`, `unarchive` or `restore` the document; or workspace admin, unless it is in another person's personal collection. Works when the feature is off |
| `update`, `nudge`, `restart`, `close` | Can `update` the document or admin as above; request open; feature on |
| `withdraw` | As above; request open or closed |
| `recordAttendance` | Manager of a group in the audience who can read the document; request open; feature on |

On `Document`: `requestAcknowledgement` (`update`, published, not archived, feature on) and `listAcknowledgementReports`. On `Team`: `useAcknowledgements`.

Losing the right between opening a dialog and submitting it returns 403, because every call loads and checks again.

## Requests

### `acknowledgementRequests.preview`
Counts an audience before sending. Requires `requestAcknowledgement`. 60 a minute.

In: `documentId`, `audience: [{ type, id? }]`, `includeChildDocuments`, optional `requestId` when editing.

Out: `total`, `willGainAccess`, `needsAccess`, `documents: [{ id, title }]`, `excludedDocuments: [{ id, title }]` (only those the caller can read), `excludedCount`.

### `acknowledgementRequests.create`
In: `documentId`, `audience`, `dueDate` (`YYYY-MM-DD`), `message?`, `requireTypedName`, `includeChildDocuments`. Returns the owner view as soon as the request is saved.

Errors: 400 for a draft, template, archived document, empty or oversized audience, or past date; 409 if the document already has an open request.

### `acknowledgementRequests.list`
In: exactly one of

- `documentId`: open requests covering the document. With `listAcknowledgementReports`, also closed ones; add `state: "withdrawn"` for withdrawn
- `assignedToMe: true`: the caller's **To confirm** list. Empty when the feature is off
- `workspace: true`: admins only. All requests, including for deleted documents, excluding other people's personal collections

### `acknowledgementRequests.info`
In: `id`. The shape depends on the caller:

| Field | Reader | Recipient | Owner |
|---|---|---|---|
| `id`, `documentId`, `state`, `progress { confirmed, total }` | ✓ | ✓ | ✓ |
| `dueAt`, `message`, `requireTypedName`, `round`, `documents` | | ✓ | ✓ |
| `viewer { status, responses }` | | ✓ | if in the audience |
| `audience`, `rounds`, `createdBy`, `closedAt`, `withdrawnAt`, `withdrawnBy`, `needsAccessCount`, `latestExport` | | | ✓ |

### Actions

| Method | In | Notes |
|---|---|---|
| `acknowledgementRequests.update` | `id`, `audience?`, `dueDate?`, `message?` | Emails only newly added people |
| `acknowledgementRequests.restart` | `id`, `round`, `dueDate` | Ask everyone again. 409 if `round` is not current |
| `acknowledgementRequests.nudge` | `id`, `userIds?` | Out: `{ sent, skipped }`. 10 an hour |
| `acknowledgementRequests.close` | `id` | |
| `acknowledgementRequests.withdraw` | `id` | |
| `acknowledgementRequests.export` | `id`, `round?` | Out: a file operation. Latest round by default. 10 an hour |

## Report

### `acknowledgementRecipients.list`
Requires `readReport`. In: `requestId`, `round?`, `status?`, `groupId?`, `method?`, `query?`, pagination (up to 100).

Each row: `id`, `userId`, `name`, `email` (only if the caller passes the workspace's email visibility rule), `status`, `removed`, `confirmedDocuments`, `totalDocuments`, and `responses[]` with `documentId`, `acknowledgedAt`, `method`, `authType`, `recordedBy`, `recordedAt`, `briefingDate`, `typedName`, `version`, `ip`, `userAgent`, `deviceOf: "recipient" | "recorder"`.

## Confirming

### `acknowledgementVersions.info`
In: `requestId`, `documentId`. The caller must be able to read the document and be in the audience. Snapshots the saved text. Out: `id`, `contentHash`, `title`, `data`.

### `acknowledgements.create`
In: `requestId`, `documentId`, `versionId`, `typedName?`. There is no user parameter: it always confirms for the caller.

- 200 with the existing response, unchanged, if already confirmed in this round
- 400 if a typed name is required and missing
- 403 if not in the audience, access is missing or the feature is off
- 409 `acknowledgement_closed`, or `acknowledgement_version_expired` when the version was not presented in this round

## In person

| Method | In | Out |
|---|---|---|
| `acknowledgementAttendance.list` | `requestId`, `query?`, pagination | `userId`, `name`, `confirmed` only |
| `acknowledgementAttendance.create` | `requestId`, `briefingDate?`, `userIds` (up to 2,000) | Result below |
| `acknowledgementAttendance.import` | multipart: `requestId`, `briefingDate?`, `file` | Result below |

Result: `{ recorded, alreadyConfirmed, skipped: [{ row, reason }] }`. For `create`, `row` is the position in `userIds`. Reasons: `not_in_scope` (unknown address, outside the audience or outside the manager's groups, never distinguished), `self`, `invalid_date`, `duplicate`, `invalid_row`.
