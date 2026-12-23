# Acknowledgements API Contract

The server exposes authenticated operations using Outline's named RPC actions under `/api/`. Each action validates its body with a Zod schema and applies server-side policy checks. Field names below are conceptual API contract fields; implementation should follow the repository's existing ID, pagination, and presenter conventions.

## Authentication and access

| Caller | Allowed data/actions |
| --- | --- |
| Authenticated reader | Own response status and aggregate progress for a readable covered document. No other audience member's row or identity. |
| Outstanding audience member | Acknowledge for self in-app; view own To confirm entries. |
| Request owner or workspace admin | Create/manage requests, view/filter individual reports, nudge, close/withdraw, and request/download exports. |
| Group admin | Record in-person responses for outstanding members in a group they administer; import a sign-in sheet only for eligible members. |
| Public bearer-link holder | Read the confirmation summary/policy for the credential's named audience member and submit that member's confirmation while the request is open. |

Every authenticated action is workspace-scoped. A request ID, document ID, or user ID supplied by a caller does not replace authorization checks. Public endpoints return no audience list or report data.

## Authenticated actions

| Action | Request | Result |
| --- | --- | --- |
| `acknowledgements.audiencePreview` | Root `documentId`, selected `userIds`, `groupIds`, `includeEveryone`, and `includeNested` | Deduplicated audience count, covered document preview, and limit status; does not persist a request. |
| `acknowledgements.create` | Root `documentId`, audience source selection, optional `dueAt`, optional `message`, `requireTypedName`, `includeNested` | Created request and current-round aggregate summary. Enforces published/non-archived/editable document eligibility, entitlement/setting, one-open-request, and 10,000-person limit. |
| `acknowledgements.list` | Optional document/request filters and pagination | Requests caller may manage, or the caller's own To confirm entries according to access mode. |
| `acknowledgements.show` | `id` | Request settings and reader-safe status. Owner/admin response detail is available only through report authorization. |
| `acknowledgements.report` | `id`, optional `roundNumber`, optional status/group/method filters, pagination | Owner/admin report with per-person and per-document current and earlier-round statuses. |
| `acknowledgements.respond` | `requestId`, `roundNumber`, `coveredDocumentId`, optional `typedName` | Creates the caller's in-app response or returns the existing response. Captures revision, time, IP, and browser details where available. |
| `acknowledgements.recordInPerson` | `requestId`, `roundNumber`, `coveredDocumentId`, `userId`, `briefingDate`, optional `typedName` | Creates one response if caller manages a group that currently includes the audience member. |
| `acknowledgements.importInPerson` | `requestId`, `roundNumber`, `coveredDocumentId`, upload reference or parsed rows (email and optional briefing date) | Processes at most 2,000 rows and returns imported count plus skipped row numbers/reasons. More than 2,000 rows fails before any response write. |
| `acknowledgements.update` | `id` and optional audience sources, `dueAt`, `message` | Updated open request, audience summary, and notification scheduling result. |
| `acknowledgements.startRound` | `id` | Starts the next round for the currently eligible audience, preserving prior responses. |
| `acknowledgements.nudge` | `id` | Queues reminders for outstanding members only. |
| `acknowledgements.close` | `id` | Closes the request and stops access grants, banners, reminders, and link confirmation. |
| `acknowledgements.withdraw` | `id` | Removes a request with no responses from active views; fails if any response exists. |
| `acknowledgements.createExport` | `id` and optional round selection | Creates an async evidence export and returns its operation ID/state. |
| `acknowledgements.exportInfo` | Export `id` | Returns authorized export state and a download action when complete. |
| `acknowledgements.setEnabled` | `enabled` | Workspace admin toggles the preference; existing records remain available. |

## Public bearer-link actions

Public routes are served by a dedicated route outside authenticated RPC middleware. They accept an opaque, high-entropy token; the database stores only its hash.

| Action | Request | Result |
| --- | --- | --- |
| `GET /acknowledgements/confirm/:token` | Bearer token in path | Validates the token without recording a response, then renders request/message/due date and acknowledged policy content. Invalid or closed links show a clear explanation and do not mutate data. |
| `POST /acknowledgements/confirm/:token` | Optional `typedName` and explicit confirmation action | Records the token's audience member for the current round if outstanding and open, or returns the existing response. Typed name is validated when required. On success, shows confirmation and the acknowledged policy content. |

Tokens must be redacted from application logs and analytics. The page must not leak token values through referrers to third-party resources. Repeated POSTs are idempotent; the database uniqueness constraint is the final concurrency guard.

## Response shapes

- Reader-safe request summaries contain request ID, policy title, requester display name, due date, state, own per-document status, and aggregate per-document/overall counts.
- Owner/admin report rows contain a stable audience identity snapshot, current and earlier-round per-document status, response time/method, recorder, typed name, and available IP/browser details. The evidence CSV keeps one row per audience member and groups per-document response fields into that row.
- Import results contain `processed`, `skipped`, and row-level skip reasons without exposing non-audience user records.
- Export metadata contains state, request time, completion time, expiry, and a download action only for an authorized owner/admin when complete.

## Invariants and errors

- Invalid document eligibility, missing authorization, disabled/ineligible feature, closed request, invalid bearer token, required missing typed name, exceeded limits, and invalid state transitions return the repository's consistent API error response.
- Create/update audience changes and row imports are all-or-nothing for hard limits.
- A request has at most one open state per root document. A response is unique by round, covered document, and audience member.
- Due date reminders, in-person response recording, and report/export scope are checked server-side; client-supplied status or progress is ignored.
- Closing or disabling the workspace feature pauses acknowledgement action surfaces without deleting response history.
