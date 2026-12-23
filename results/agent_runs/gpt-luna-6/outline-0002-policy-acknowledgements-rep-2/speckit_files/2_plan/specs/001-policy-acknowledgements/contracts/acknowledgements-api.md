# Acknowledgements API Contract

This contract follows Outline's named-operation API convention: authenticated operations are POST requests under `/api/`, with Zod schemas, authentication middleware, server-side authorization, and presenter-shaped `data` responses. Exact response property names may follow the final presenter types; the privacy boundaries and behavior below are normative.

## Shared types

- `RequestStatus`: `open | closed | withdrawn`
- `ResponseMethod`: `app | email | in_person`
- `AudienceSelection`: `{ userIds: string[], groupIds: string[], everyone: boolean }`
- `Progress`: per-document totals for `total`, `confirmed`, `outstanding`, `left`, plus a completion boolean.
- `AudienceRow`: member snapshot, active/left state, response time/method, recorder, typed name, policy version, and available IP/browser details. Sensitive individual fields are returned only to request owners and workspace administrators.
- All identifiers are canonical UUIDs in responses. Slug-accepting input must be resolved to the canonical document ID before writes.

## Operations

| Operation | Authentication and authorization | Request | Result |
|---|---|---|---|
| `acknowledgements.audience` | Signed in; requester can edit the primary published document or is a workspace administrator | `{ documentId, audience: AudienceSelection, includeNestedDocuments? }` | Deduplicated count, capped status, and resolved covered document count; no request is created. A count above 10,000 cannot be submitted. |
| `acknowledgements.create` | Signed in; same create permission as above | `{ documentId, audience, dueAt?, message?, requiresTypedName?, includeNestedDocuments? }` | Creates an open request, first round, covered documents, audience sources/members, and round recipients. `dueAt` defaults to 14 days after creation. |
| `acknowledgements.info` | Signed in; owner/admin sees report details; covered-document reader sees aggregate progress and own status only | `{ id }` | Request configuration, current round summary, permitted progress, and permitted report data. |
| `acknowledgements.list` | Signed in | `{ filter: "toConfirm" | "owned", cursor?, pageSize? }` | Paginated requests for the caller's outstanding covered documents, or requests the caller can manage. `toConfirm` includes only the caller's own status. |
| `acknowledgements.update` | Signed in; request owner or workspace administrator | `{ id, audience?, dueAt?, message? }` | Updates an open request and synchronizes current-round recipients; new group members receive an initial request notice. |
| `acknowledgements.respond` | Signed in; caller is an active current-round recipient | `{ id, coveredDocumentId, typedName? }` | Records or returns the caller's immutable current-round app response. Repeated calls return the original response. |
| `acknowledgements.recordInPerson` | Signed in; caller manages an included group, or a workspace group when audience source includes Everyone | `{ id, coveredDocumentId, userId, briefingDate? }` | Records or returns an immutable response for the eligible audience member; defaults briefing date to today. |
| `acknowledgements.importSignInSheet` | Same group-manager policy as in-person recording | `{ id, coveredDocumentId, rows: [{ line, email, briefingDate? }] }`, maximum 2,000 rows | Per-line result: recorded, already confirmed, malformed, unknown user, or not eligible. Duplicate email rows are handled once. Invalid rows do not create unintended responses. |
| `acknowledgements.report` | Signed in; request owner or workspace administrator | `{ id, roundId?, status?, groupId?, method?, cursor?, pageSize? }` | Paginated individual audience rows for the requested/current round, including earlier rounds when selected. |
| `acknowledgements.nudge` | Signed in; request owner or workspace administrator | `{ id }` | Queues a nudge for outstanding current-round recipients only. |
| `acknowledgements.reask` | Signed in; request owner or workspace administrator; request is open | `{ id }` | Creates a new current round for the full current audience; previous round history and responses remain unchanged. |
| `acknowledgements.close` | Signed in; request owner or workspace administrator | `{ id }` | Closes an open request, stops banners/reminders, and preserves reports and evidence. |
| `acknowledgements.withdraw` | Signed in; request owner or workspace administrator; no response exists | `{ id }` | Withdraws the request from active workflow. If any response exists, returns a validation error and leaves the request unchanged. |
| `acknowledgements.export` | Signed in; request owner or workspace administrator | `{ id, roundId? }` | Creates a pending export operation and queues background generation. Omitting `roundId` exports all rounds. |
| `acknowledgements.exportInfo` | Signed in; requester, request owner, or workspace administrator | `{ exportId }` | Returns export status and, when complete, a short-lived authorized download URL or download operation ID. |
| `acknowledgements.emailInfo` | No session; valid bearer token required | `{ token }` | Returns the primary policy, request details, and existing primary-document response if already confirmed. GET/page loads do not mutate state. |
| `acknowledgements.emailConfirm` | No session; valid bearer token required; request and round open | `{ token, typedName? }` | Records or returns the immutable primary-document response for the assigned audience member. Requires `typedName` when configured. Other covered documents are confirmed individually in Outline. |

Workspace feature enablement uses the existing team update/settings API with the new acknowledgement preference. The backend rejects creating or changing workflow state when the preference is disabled or the cloud plan lacks entitlement. Existing data and authorized report/export access remain available while disabled.

## Validation and error behavior

- Reject invalid, draft, template, archived, cross-team, or unauthorized primary documents without creating any rows.
- Reject an audience larger than 10,000 and an import larger than 2,000 rows before recording responses.
- Reject audience sources with users/groups from another workspace. Deduplicate overlapping sources before counting.
- Reject a request if any covered document is already covered by an open request; this check is transactional and serialized by locks on covered documents.
- Reject responses to closed/withdrawn requests, historical rounds, removed audience members, or documents outside the request.
- Return privacy-safe errors for invalid bearer links without revealing whether a user or request exists. Rate-limit public token lookup/confirmation, report, import, and export operations.
- Email token values must not appear in application logs or analytics. Confirmation-page responses should set a no-referrer policy. GET is always read-only; only explicit POST records a response.
- All create/update/response/re-ask/close/withdraw/export database writes use a transaction. Queue work that depends on committed data is scheduled after commit; queue scheduling failure is non-fatal to the committed operation.

## Asynchronous behavior

- Request creation and new group membership enqueue initial email and in-app notifications after commit.
- In-app notifications respect each recipient's notification settings. Initial request and reminder emails are sent to outstanding eligible recipients.
- A periodic task sends reminders three days before the due date, on the due date, and every seven days afterward while the current recipient remains outstanding and the request remains open. A unique delivery record prevents duplicates, and at most one reminder is sent per person per day.
- A periodic task closes open requests 30 days after their due date. Both tasks check the workspace feature setting at execution time.
- Export creation returns before file generation. Completion/failure is persisted and the requester is notified using the existing export notification/email flow.

## Privacy boundary

Audience members can read overall progress and their own response only. Owner and administrator report endpoints may return identities and response details. Group managers may submit permitted in-person records but do not gain general access to reports. Public email operations are limited to the audience member identified by the valid token and never establish the physical identity of the token holder.
