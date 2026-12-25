# Contract: API endpoints

Follows Outline's RPC style: `POST /api/<resource>.<action>`, JSON bodies, Zod-validated, responses `{ data, policies?, pagination? }`. Authenticated routes use `auth()`. Mutations use `transaction()` and rate limiters. Errors use `server/errors.ts`.

## Authenticated (`/api/acknowledgements.*`)

| Endpoint | Who | Body | Result |
|---|---|---|---|
| `acknowledgements.create` | Document editor, admin | `documentId`, `audience{userIds,groupIds,everyone}`, `dueDate?`, `message?`, `requireTypedName?`, `includeNested?` | Request (owner view). 400 if draft, template, archived, already covered, in the past, or audience over 10,000. |
| `acknowledgements.audiencePreview` | Same | `documentId`, `audience` | `{ count }` (live count) |
| `acknowledgements.info` | Anyone who can read the document | `id` or `documentId` | Owner view for owners and admins. Member view otherwise: own status, progress counts, covered-document progress, next unconfirmed document. |
| `acknowledgements.list` | Authenticated | `status?` (`toConfirm`, `mine`, `all` for admins), pagination | Requests relevant to the caller. To confirm list uses `toConfirm`. |
| `acknowledgements.update` | Owner, admin | `id`, `audience?`, `dueDate?`, `message?` | Updated request. Moves later reminder slots. |
| `acknowledgements.confirm` | Audience member (self only) | `id`, `documentId`, `typedName?` | Response. A repeat returns the existing one (200, no duplicate). 400 on a missing typed name. 403 if not in audience. |
| `acknowledgements.recordInPerson` | Group Admin ("manager") of an applicable group | `id`, `entries[{userId or email, date?}]` | `{ recorded[], skipped[{email, reason}] }`. Rejects anyone outside the manager's groups. |
| `acknowledgements.recordInPersonCsv` | Same | `id`, `file` (CSV `email`, optional `date`, ≤ 2,000 rows) | Same result. Over-limit returns 400 and records nothing. |
| `acknowledgements.report` | Owner, admin | `id`, `round?`, `status?`, `groupId?`, `method?`, pagination | Rows: user, status, date, method, recordedBy, typedName, ipAddress, userAgent, per-document status. Includes earlier rounds. |
| `acknowledgements.nudge` | Owner, admin | `id` | `{ sent }`. Skips people already reminded today. |
| `acknowledgements.reask` | Owner, admin | `id` | New round. |
| `acknowledgements.close` | Owner, admin | `id` | Closed request. |
| `acknowledgements.withdraw` | Owner, admin | `id` | Withdrawn request. Request-only access revoked. Responses retained. |
| `acknowledgements.export` | Owner, admin | `id` | `{ fileOperation }`. The ZIP link arrives by email. |

**Privacy rule**: `info` and `list` never include other people's names, statuses, IP or browser for non-owners. `report` is only available under the `manage` policy.

## Unauthenticated email link

| Route | Behavior |
|---|---|
| `GET /acknowledge/:token` | Renders the app page. Never records anything. Server verifies the token and returns the intended recipient name, the policy text (read-only after confirm) and state. Invalid tokens render a generic page. |
| `POST /api/acknowledgements.linkInfo` | `token` → recipient display name, document title, due date, state (`outstanding`, `confirmed`, `closed`, `superseded` with the current link if any), typed-name requirement. Generic 404 shape for invalid. |
| `POST /api/acknowledgements.confirmByLink` | `token`, `typedName?` → records method `email` with IP and user agent. Requires an open request and a matching round. |

All three are rate-limited per IP and per token. Token = HMAC signed `{requestId, userId, round}`. A "This isn't me" action is client-side only and records nothing.

## Policy and error summary

401 no auth, 403 policy denied, 400 validation, 404 not found or invalid token. The feature-off state returns 403 for mutations and hides banners (empty lists).
