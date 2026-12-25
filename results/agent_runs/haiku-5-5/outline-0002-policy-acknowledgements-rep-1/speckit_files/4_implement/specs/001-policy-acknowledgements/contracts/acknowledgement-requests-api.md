# Contract: Acknowledgement Requests API

**Feature**: `001-policy-acknowledgements` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Outline's API is an RPC-style Koa API under `/api/`, with `resource.action` names and `POST` bodies (see `server/routes/api/shares/shares.ts`). This contract lists the new endpoints. Each request body is validated with a `zod` schema in `server/routes/api/acknowledgementRequests/schema.ts`, and each response is built by a presenter in `server/presenters/`. Errors use the existing `server/errors.ts` classes and the standard API error envelope.

Conventions used below:

- **Auth**: `auth()` requires a signed-in user. `auth({ optional: true })` allows anonymous callers and is used only for the link endpoints.
- **Policy**: the named ability in `server/policies/acknowledgementRequest.ts` must pass, otherwise `AuthorizationError` (403).
- **Gating**: every authenticated endpoint except report-free reads of the caller's own status returns `IncorrectEditionError` (or the plan error) when the team lacks `PlanFeature.PolicyAcknowledgements` on cloud (R3). Team preference off hides banners and link confirmation but not report or export (R4).

## Authenticated endpoints

### `acknowledgementRequests.create`

Starts a request on a published document.

- **Auth**: signed in. **Policy**: `createAcknowledgementRequest` on the document (edit access; published, non-archived, non-template, non-draft).
- **Request**: `documentId` (UUID or slug, resolved to the canonical `id`), `audience` (`{ userIds?: UUID[], groupIds?: UUID[], everyone?: boolean }`, at least one entry), `dueAt` (optional, default 14 days from now, end of day), `message` (optional, max 2,000 characters), `requireTypedName` (boolean, default false), `coversNestedDocuments` (boolean, default false).
- **Response**: `data`: the presented request with `id`, `documentId`, `state`, `currentRound`, `dueAt`, `audienceCount`, `progress` (`{ confirmed, total }`).
- **Errors**: 400 when no audience is given; 400 `audience exceeds 10,000` (FR-041); 409 when the document, or a covered nested document, already has an open request, naming the conflicting document (FR-004, FR-022); 403 otherwise.
- **Side effects**: creates round 1, audience rows, access grants (`UserMembership` read, as `documents.add_user` does), first-email fan-out task, audit events.

### `acknowledgementRequests.info`

Returns the request for a document, with the caller's own status and the overall progress. Report details are withheld for non-owners.

- **Request**: `documentId`.
- **Policy**: `readAcknowledgementRequest` on the document (read access).
- **Response**: `data`: request summary, `progress`, `currentUser` (`{ status, confirmedAt, method, pending: boolean, nextDocumentId? }`). When the caller has report access, `report: true` and `previousRounds` count are included.

### `acknowledgementRequests.audienceCount`

Live count for the dialog, counting people once across selections.

- **Request**: `audience` (same shape as create).
- **Policy**: `createAcknowledgementRequest` on the document.
- **Response**: `data`: `{ count, overCap: boolean }`.

### `acknowledgementRequests.update`

Changes the audience and due date of an open request (FR-007). Removing a group keeps confirmed members.

- **Request**: `id`, optional `audience` (additions and removals), optional `dueAt`.
- **Policy**: `updateAcknowledgementRequest` (owner, edit access, or admin).
- **Errors**: 409 when the request is not open; 400 when audience exceeds the cap.
- **Side effects**: new members receive one first email (acceptance 10.1); removed members without confirmations are marked `removedAt`.

### `acknowledgementRequests.askAgain`

Starts a new round (FR-018).

- **Request**: `id`.
- **Policy**: `askAcknowledgementRequestAgain`.
- **Errors**: 409 when the request is not open.
- **Side effects**: creates the next round; every audience member becomes outstanding; one first email per member.

### `acknowledgementRequests.nudge`

Sends one extra reminder to outstanding members (FR-029).

- **Request**: `id`.
- **Policy**: `updateAcknowledgementRequest`.
- **Rate limit**: `rateLimiter` with a per-request-per-hour strategy backed by `Redis.ephemeralClient`.
- **Response**: `data`: `{ sent, skippedAlreadyReminded }`.

### `acknowledgementRequests.close`

Closes an open request (FR-021). Keeps reports and exports.

- **Request**: `id`. **Policy**: `closeAcknowledgementRequest`.
- **Errors**: 409 when the request is not open.

### `acknowledgementRequests.withdraw`

Withdraws an open request with no confirmations (FR-020).

- **Request**: `id`. **Policy**: `withdrawAcknowledgementRequest`.
- **Errors**: 409 `has confirmations, close the request instead` when any confirmation exists in any round.

### `acknowledgementRequests.confirm`

In-app confirmation by the signed-in audience member (FR-009, FR-011, FR-012).

- **Request**: `id`, `documentId` (covered document, canonical UUID after slug resolution), `typedName` (required when the request requires it).
- **Policy**: `confirmAcknowledgement` (caller is an audience member of the current round, can read the document, request is open, and the team preference is on).
- **Response**: `data`: the confirmation (`confirmedAt`, `method: "app"`, `documentRevisionId`), plus `alreadyConfirmed: boolean`. A repeat returns the existing confirmation with `alreadyConfirmed: true` and records nothing (FR-011).
- **Errors**: 400 `typed name required` (FR-012); 409 when the request is closed or withdrawn; 403 when not in the audience.

### `acknowledgementRequests.record`

In-person confirmations by a group manager (FR-015, FR-017).

- **Request**: `id`, `userIds` (UUID[], max 2,000), `briefingDate` (optional, default today).
- **Policy**: `recordAcknowledgementInPerson` (caller manages a group in the audience, or any group when the audience is everyone).
- **Response**: `data`: `{ recorded, alreadyConfirmed, skipped: [{ userId, reason }] }`.

### `acknowledgementRequests.importSignInSheet`

Accepts a CSV sign-in sheet (FR-016).

- **Request**: `id`, `file` (multipart CSV, columns `email` required and `date` optional, max 2,000 data rows, aggregate byte limit).
- **Policy**: `recordAcknowledgementInPerson`.
- **Response**: `data`: `{ recorded, alreadyConfirmed, skipped: [{ line, email, reason }] }`. Reasons: `no workspace member`, `not in audience`, `duplicate email`, `invalid date`. Unknown and non-audience rows are reported and skipped, not failed.
- **Errors**: 413 or 400 `sign-in sheet exceeds 2,000 rows` (FR-016, acceptance 6.4).

### `acknowledgementRequests.report`

Paginated report rows for the current round, with earlier rounds on demand (FR-023, FR-024).

- **Request**: `id`, `round` (optional, default current), `status` (optional filter), `groupId` (optional), `method` (optional), pagination (`limit`, `offset`, max 100).
- **Policy**: `readAcknowledgementReport` (request owner, document edit access, or workspace admin).
- **Response**: `data`: rows `{ userId, name, email, status, confirmedAt, method, recordedBy, typedName, ip, userAgent, documentRevisionId, afterDueAt }` plus `pagination` and `progress`. Non-report callers receive 403.

### `acknowledgementRequests.exportEvidence`

Starts an evidence export (FR-027).

- **Request**: `id`.
- **Policy**: `exportAcknowledgementEvidence` (owner, document edit access, or workspace admin; a regular viewer is refused).
- **Response**: `data`: the `FileOperation` (`state: creating`). The download link arrives by email when ready.
- **Errors**: 422 with a clear message when no PDF renderer is configured (research R9).

## Unauthenticated link endpoints

These serve the email links. They never reveal whether a request, document, or audience exists to a caller without a valid token (FR-013).

### `acknowledgementRequests.linkInfo`

- **Auth**: anonymous (`auth({ optional: true })`). **Rate limit**: `rateLimiter` per IP.
- **Request**: `token` (opaque string).
- **Response** (valid token): `data`: `{ firstName, status: "new" | "existing" | "closed", dueAt, message, document: { title, text } }`. `text` is the full policy read-only (FR-014). When the request is closed or withdrawn, `status: "closed"` and the text is limited to what the person could read in the app (acceptance 3.6).
- **Response** (invalid, not issued, or expired): HTTP 404 with the generic body `{ error: "link not valid" }`. Identical for every unknown token.

### `acknowledgementRequests.linkConfirm`

- **Auth**: anonymous. **Rate limit**: `rateLimiter` per IP and per token.
- **Request**: `token`.
- **Behaviour**: resolves the token to one audience member, confirms the document the email is about with `method: "email"`, and records `ip` and `userAgent`. Idempotent per round (FR-011). Refused with `status: "closed"` once the request is closed or withdrawn (acceptance 3.6). The audience member is the link's recipient regardless of who is signed in (edge case).
- **Response**: `data`: `{ status: "recorded" | "existing" | "closed", confirmedAt, document: { title, text }, remainingDocuments: { id, title }[] }`. `remainingDocuments` lists covered documents still to confirm for packs (R15).
- **Errors**: 404 generic `link not valid` for an invalid token.

## Shared behaviour

- All `id` inputs accept the request UUID. Document inputs accept a slug or UUID and are resolved with `documentLoader` before any policy check or write, then the loaded model's `id` is used for every later query and write (AGENTS.md).
- Mutating endpoints run in a transaction via the `transaction` middleware. Emails and socket events are scheduled `afterCommit`.
- Presenters never expose `linkTokenHash`, the raw token, or other members' data to callers without report access.

## Websocket events

| Event | Channel | Payload |
|-------|---------|---------|
| `acknowledgement_requests.progress` | `document-<documentId>` | `{ requestId, documentId, round, confirmed, total, state }` only. No names, emails, statuses, or network data (FR-038). |

Clients that have the report open refetch `acknowledgementRequests.report` after a progress event, debounced.

## Audit events (Event model names)

`acknowledgement_requests.create`, `.update`, `.ask_again`, `.nudge`, `.close`, `.withdraw`, `.export`, `acknowledgements.create` (with `method` in `data`), `acknowledgements.record_in_person`. These are excluded from the 365-day `CleanupOldEventsTask` cleanup so the seven-year audit requirement holds (research R1, FR-034).
