# Contract: Authenticated API (`/api/acknowledgementRequests.*`)

Conventions follow the existing RPC API: `POST /api/<resource>.<action>`, JSON body validated by Zod, standard `{ data, policies, pagination }` envelope, standard error codes. All endpoints require the feature to be enabled (plan, env switch, workspace preference) else `403`. `AuthenticationType` is `APP` for management endpoints; `list`, `info` and `confirm` also allow `API` (FR-036).

Visibility rule (FR-024): responses to non-managers contain only `{ requestId, documentId, dueDate, message, requireTypedName, round, status, progress: {confirmed,total}, mine: {status, acknowledgement?, documents: [...]}}`. Per-person rows, IP and user agent appear only when `policies.readReport` is true.

| Endpoint | Who | Body | Result |
|---|---|---|---|
| `acknowledgementRequests.preview` | document editors/admins | `documentId, audience{userIds,groupIds,everyone}, includeNested` | `{ count, needsAccessCount }`; 400 if 0 or >10,000 |
| `acknowledgementRequests.create` | editors/admins, published non-archived non-template doc | `documentId, audience, dueDate, message?, requireTypedName?, includeNested?` | request; 400 empty/over-cap/past due; 409-style validation error naming the open request |
| `acknowledgementRequests.update` | editors/admins | `id, audience?, dueDate?, message?, requireTypedName?` | request; refused when not open |
| `acknowledgementRequests.info` | readers of the document | `id` or `documentId` (current open, else latest) | request (visibility rule) |
| `acknowledgementRequests.list` | any member | `documentId?`, `mine?: boolean` (outstanding for me), `status?`, pagination | requests (visibility rule); `mine` powers "To confirm" |
| `acknowledgementRequests.report` | managers | `id`, `round?`, `status?`, `groupId?`, `method?`, pagination | rows: user, status, time, method, recordedBy, typedName, ip, userAgent, per-document detail; earlier rounds when `round` set |
| `acknowledgementRequests.confirm` | audience member (self) | `id`, `documentId?`, `typedName?` | `{ acknowledgement }`; idempotent: existing row on repeat |
| `acknowledgementRequests.record` | group managers | `id`, `groupId`, `userIds[]`, `briefingDate?` | `{ recorded[], alreadyConfirmed[], rejected[{userId,reason}] }` |
| `acknowledgementRequests.recordCsv` | group managers | `id`, `groupId`, `csv` (string ≤ 1 MB, ≤ 2,000 rows) | same as `record` plus rejected rows with email and reason; 400 over limit, nothing recorded |
| `acknowledgementRequests.askAgain` | editors/admins | `id` | request with `round + 1`; refused when not open |
| `acknowledgementRequests.nudge` | editors/admins | `id` | `{ sent, skipped }` honouring daily limit; refused when not open |
| `acknowledgementRequests.close` | editors/admins | `id` | request (`closed`) |
| `acknowledgementRequests.withdraw` | editors/admins | `id` | request (`withdrawn`); removes created access only |
| `acknowledgementRequests.export` | managers | `id` | `{ fileOperation }` accepted; email on completion |
| `acknowledgementRequests.retrieve` | team admins | `id` | withdrawn request with confirmations (FR-031) |

Rate limits: `create/update/askAgain/nudge/export/record*` `TwentyFivePerMinute`; others default.

Errors: `ValidationError` (past due, empty audience, cap, not published, already open), `AuthorizationError` (policy), `NotFoundError`.

Audit events: see data-model and research R16.
