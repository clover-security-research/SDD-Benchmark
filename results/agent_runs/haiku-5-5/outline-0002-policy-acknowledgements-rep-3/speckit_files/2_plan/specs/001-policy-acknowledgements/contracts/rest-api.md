# Contract: REST API (RPC endpoints)

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

Outline's API is RPC style: `POST /api/<resource>.<action>` with a JSON body, implemented in `server/routes/api/<resource>/`. This feature adds the `acknowledgements` resource. All authenticated endpoints use `auth()`, `validate(schema)`, `transaction()`, and `authorize(...)` before any read or write. Errors use the existing `ValidationError`, `AuthorizationError`, and `NotFoundError` classes from `server/errors.ts`, with the standard JSON error envelope.

Every endpoint returns 404 when `ACKNOWLEDGEMENTS_ENABLED` is false or the workspace preference is off, and 403 when the plan lacks `PlanFeature.Acknowledgements`.

## Authenticated endpoints

All under `/api/acknowledgements.*`, authenticated by the signed-in user.

### acknowledgements.create

Start a request on a document.

- **Policy**: `start` on the document (edit access, published, not archived, not a template or draft) (FR-001).
- **Body**
  - `documentId` (UUID or slug; loaded model's `id` used afterwards, per AGENTS.md)
  - `audience`: `{ userIds?: UUID[], groupIds?: UUID[], everyone?: boolean }`, at least one source; de-duplicated
  - `dueAt` (ISO 8601, default 14 days from now, must be in the future)
  - `message` (optional, max 1,000 characters)
  - `requireTypedName` (boolean, default false)
  - `coversNestedDocuments` (boolean, default false)
- **Response** `200`: the request presented for the caller (see presenter rules), with `audienceCount`.
- **Errors**
  - `400` validation: due date in past, empty audience, audience over 10,000 (message states the limit), document not eligible (draft, template, archived)
  - `409` a request is already open for the document (edge case)
  - `403` not allowed to edit the document or plan lacks entitlement
- **Side effects**: creates round 1, snapshot of covered documents, audience rows, read access grants (FR-007), audit event `acknowledgements.create`, after-commit first email and in-app notification.

### acknowledgements.audience.count

Live audience count for the start dialog (FR-004).

- **Body**: same `audience` shape as `create`.
- **Response** `200`: `{ count: number, overLimit: boolean }`. Distinct count across sources.
- **Policy**: `start` on the document, passed as `documentId`.

### acknowledgements.update

Change audience, due date, or message of an open request (FR-006).

- **Policy**: `manage` on the request (owner or workspace admin).
- **Body**: `id` (request id), and any of `audience`, `dueAt`, `message`.
- **Errors**: `409` request closed or withdrawn; `400` as in `create`.
- **Side effects**: audit event `acknowledgements.update` with the changed fields; added members get access and the first email (FR-021); removed members who have not confirmed stop receiving reminders.

### acknowledgements.list

Requests relevant to the caller.

- **Body**: `documentId?`, `status?` (`open`, `closed`), `toConfirm?` (boolean), `limit`, `offset`
- **Response** `200`: presented requests (see presenter rules), with pagination.
- **Rule**: `toConfirm: true` returns only open requests where the caller is an outstanding audience member (FR-009).

### acknowledgements.info

Request detail for a document or id.

- **Policy**: `read` on the document (readers see their own status and overall progress).
- **Body**: `id` or `documentId`.
- **Response** `200`: presented request. Privileged viewers (owner or workspace admin) also receive `rounds` and the report summary. Other readers receive `{ ownStatus, progress: { confirmed, total } }` only (FR-030).

### acknowledgements.report

Report rows for owners and admins (FR-027, FR-028).

- **Policy**: `report` on the request (owner or workspace admin). Others receive `403`.
- **Body**: `id`, `round?` (default current), `status?` (`confirmed`, `outstanding`, `overdue`, `left`), `groupId?`, `method?` (`app`, `email`, `person`), `limit`, `offset`
- **Response** `200`: `{ progress: { confirmed, total }, rows: [...], earlierRounds: [...] }`. Each row: person name, email, status, response time, method, recorded-by, typed name, IP address, user agent, revision confirmed, document id and title (one row per person per covered document for packs, FR-034/035).
- **Live**: the same data is kept in sync through the realtime events in `events-and-email.md`.

### acknowledgements.confirm

Confirm in the app on the caller's own behalf (US1).

- **Policy**: `confirm` on the request for the caller as audience member.
- **Body**: `id` (request id), `documentId` (the covered document being confirmed), `typedName?`
- **Response** `200`: the confirmation for the current round, with `alreadyConfirmed: boolean`. A repeat returns the existing row and `alreadyConfirmed: true` (FR-011).
- **Errors**: `400` typed name required and missing or blank (refusal leaves state unchanged, FR-045); `409` request closed or withdrawn; `403` caller not in audience.
- **Pack behavior**: the response includes `packProgress: { confirmed, total }`.

### acknowledgements.recordInPerson

Record in-person confirmations (US6).

- **Policy**: `recordInPerson` on the request: caller has `GroupPermission.Admin` in a group that is in the audience, or any workspace group for an everyone-audience (FR-016, decision D1).
- **Body**: `id`, `userIds: UUID[]`, `briefingDate?` (default today, FR-018). Max 2,000 rows.
- **Response** `200`: `{ recorded: number, alreadyConfirmed: number }`.
- **Errors**: `403` caller is not a group admin of a group in the audience (US6 scenario 5); `400` user not in audience.

### acknowledgements.recordInPersonSheet

Record from a sign-in sheet CSV (FR-017).

- **Policy**: as `recordInPerson`.
- **Body**: `id`, `csv` (text, max 1 MB, max 2,000 data rows, required `email` column, optional `date` column in `YYYY-MM-DD`).
- **Response** `200`: `{ recorded: number, alreadyConfirmed: number, unmatched: [{ line, email }], duplicates: number }`.
- **Errors**: `400` more than 2,000 data rows (message explains the limit), missing `email` column, invalid date. Refusal leaves the request, audience, and confirmations unchanged (FR-045).
- **Rules**: rows whose email does not match a workspace user are reported and skipped (FR-017); duplicate emails are recorded once (edge case).

### acknowledgements.nudge

Extra reminder to every outstanding member (FR-024).

- **Policy**: `manage`.
- **Body**: `id`.
- **Response** `200`: `{ sent: number }`.
- **Rule**: still at most one reminder per person per day (FR-023); nudge counts as that day's reminder for the person.

### acknowledgements.newRound

"Ask everyone again" (FR-020).

- **Policy**: `manage`.
- **Body**: `id`.
- **Response** `200`: the request with the new `currentRound`.
- **Side effects**: new round row, all audience members outstanding, first email sent again, audit event `acknowledgements.new_round`. Earlier responses kept and listed under `earlierRounds`.

### acknowledgements.close

Close an open request (FR-025).

- **Policy**: `manage`.
- **Body**: `id`.
- **Response** `200`: the closed request. Banners and reminders stop; report and export remain.

### acknowledgements.withdraw

Withdraw an open request started by mistake (FR-026, US7 scenario 6).

- **Policy**: `manage`.
- **Body**: `id`, `confirmation: true` (explicit acknowledgement that responses are retained but hidden).
- **Response** `200`: `{ id, status: "withdrawn" }`.
- **Side effects**: hidden from banners, "To confirm" lists, and report. Audit event `acknowledgements.withdraw` records the audience and existing response count. Responses are kept (FR-031).

### acknowledgements.export

Start the background evidence export (FR-032, US3 scenario 5).

- **Policy**: `export` on the request (owner or workspace admin). Allowed for closed requests too.
- **Body**: `id`, `round?` (default current).
- **Response** `200`: `{ fileOperation: { id, state: "creating" } }`.
- **Side effects**: creates a `FileOperation`, enqueues `AcknowledgementEvidenceExportTask`, audit event `acknowledgements.export`. The owner receives the existing export notification with a download link when ready.

## Unauthenticated email link endpoints

Used from the reminder email. No sign-in. Both are rate limited with `rateLimiter`. The token is the only credential. Responses never include other people's data.

### acknowledgements.emailLink.info

- **Body**: `token`.
- **Response** `200` when the request is open and the person is in the audience:
  - `{ state: "outstanding" | "confirmed", firstName, requestMessage, dueAt, policy: { title, html }, packProgress: { confirmed, total }, documents: [...] }`.
- **Response** `200` with `state: "closed"`, `"withdrawn"`, `"removed"`, or `"disabled"` (feature off) when the link is inert. The page shows no-response-needed text and the policy (US2 scenario 5; edge cases). No confirmation is recorded.
- **Response** `404` for an unknown or malformed token. The response does not reveal whether the token ever existed.

### acknowledgements.emailLink.confirm

- **Body**: `token`, `documentId?` (defaults to the request's root document), `typedName?`.
- **Response** `200`: `{ state, firstName, policy, alreadyConfirmed }`.
- **Rules**: method `email`; IP and user agent recorded from the request; same confirmation rules as `acknowledgements.confirm` (FR-012); no sign-in; repeat returns existing (US2 scenario 3); typed name refusal leaves state unchanged (FR-045).
- **Errors**: as `info` for inert states. `400` typed name required and blank.

## Shared rules for all endpoints

- Every write runs in a transaction (`transaction()` middleware or explicit transaction).
- Every rejected action leaves the request, audience, and existing confirmations unchanged (FR-045). Tests assert this.
- Slugs are resolved to the document `id`; persisted foreign keys and response ids use the canonical UUID (AGENTS.md API rule).
- Presenter output for non-privileged viewers never includes other people's names, emails, statuses, or counts beyond the overall progress (FR-030).
- Responses use `presentAcknowledgementRequest` and `presentAcknowledgementConfirmation`.
