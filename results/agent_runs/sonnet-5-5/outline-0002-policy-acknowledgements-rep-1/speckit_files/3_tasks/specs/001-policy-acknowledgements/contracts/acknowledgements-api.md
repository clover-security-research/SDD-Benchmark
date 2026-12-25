# Contract: Acknowledgements API

RPC style (`POST /api/acknowledgements.<method>`), JSON bodies validated by Zod in `server/routes/api/acknowledgements/schema.ts`. Responses use the usual `{ data, policies, pagination }` envelope. "APP" means `AuthenticationType.APP` only (API keys and OAuth refused).

| Endpoint | Auth | Purpose | Key inputs | Result |
|----------|------|---------|-----------|--------|
| `acknowledgements.create` | user, can edit doc | Start request (FR-001..005) | documentId, audience, dueDate, message, requireTypedName, includeNested | request. 400 for limit >10,000, past due, existing open request |
| `acknowledgements.info` | any, read doc | Request + totals + own status; extra fields per role | id or documentId | request, progress |
| `acknowledgements.list` | any | Requests for a document, or `status=toConfirm` for current user | documentId?, status? | requests |
| `acknowledgements.update` | owner/editor/admin | Audience, due date, message | id, fields | request |
| `acknowledgements.askAgain` | same | New round (FR-017) | id | request, 400 if not open |
| `acknowledgements.close` / `.withdraw` | same | End request | id | request |
| `acknowledgements.confirm` | APP, audience member | Confirm in app | id, documentId?, typedName? | response (idempotent) |
| `acknowledgements.recordInPerson` | APP, owner/admin/group manager | Record attendees | id, userIds[], briefingDate?, groupId | `{recorded, alreadyConfirmed, skipped:[{userId, reason}]}` |
| `acknowledgements.importSheet` | APP, same | CSV text, `email`, `date?`, ≤2,000 rows | id, groupId, csv | same shape plus skipped rows; 400 on >2,000 or future date, nothing recorded |
| `acknowledgements.report` | owner/admin; managers limited | Rows, filters status/group/method, rounds | id, filters, pagination | rows (device details only for owners/admins) |
| `acknowledgements.nudge` | owner/editor/admin | Email outstanding | id | `{sent, skipped}` |
| `acknowledgements.export` | owner/editor/admin | Start evidence export | id | fileOperation (202-style) |
| `acknowledgements.count` | owner | Live audience count before sending | audience, documentId | `{count}` |
| `acknowledgements.link.info` | public (token) | Page data for emailed link; no write | memberId, token | person first name, request, own status, policy text(s); 400 invalid |
| `acknowledgements.link.confirm` | public (token) | Explicit confirm (FR-011) | memberId, token, typedName? | response; rate limited |

Visibility rules (FR-028): non-owners get totals and own response; managers also get names/status for their groups; owners/admins get device details. Websocket events `acknowledgements.progress` (totals, all readers) and `acknowledgements.response` (details, owners/admins only).

MCP tools: `list_acknowledgements`, `get_acknowledgement` (read-only).

Error cases follow `server/errors.ts` (`ValidationError`, `AuthorizationError`, `NotFoundError`); invalid links return a generic "no longer valid" 400.
