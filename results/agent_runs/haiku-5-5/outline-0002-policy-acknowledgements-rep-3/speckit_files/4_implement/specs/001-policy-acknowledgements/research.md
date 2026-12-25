# Research: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Every technical unknown in the plan's Technical Context is resolved below. Findings cite existing code in this repository so the implementation reuses what is already there.

## 1. Background jobs for reminders and auto-close

- **Decision**: Use `CronTask` subclasses (`server/queues/tasks/base/CronTask.ts`) with `TaskInterval.Day` and a `partitionWindow`, registered automatically by `server/services/cron.ts`, which iterates over exported tasks.
- **Rationale**: `InviteReminderTask` already implements a daily reminder that locks rows inside a transaction. `CronTask.getStaggerDelay` spreads start times, and `scheduledAt` gives a stable time-of-day for decisions. No new scheduler is needed.
- **Alternatives considered**: Hourly cron (more load, no benefit because reminder points are day-granular); a per-request delayed Bull job (harder to correct when due dates change and produces one job per request).

## 2. Background export of evidence bundles

- **Decision**: Subclass `ExportTask` (`server/queues/tasks/ExportTask.ts`) to build the CSV and PDF bundle, and create a `FileOperation` on request, as `ExportDocumentTreeTask` already does for document exports.
- **Rationale**: `ExportTask.perform` already handles state transitions (`Creating`, `Uploading`, `Complete`, `Error`), `FileStorage.store` with private ACL, and the owner notification (`ExportSuccessEmail`, `ExportFailureEmail`). Reuse meets FR-032 and the "background file exports are reused" assumption in the spec.
- **Alternatives considered**: A synchronous HTTP download (fails SC-007 at 10,000 people); a new storage path (duplicates existing logic).

## 3. PDF rendering of covered documents

- **Decision**: Reuse the PDF rendering path that `ExportDocumentTreeTask` uses for `FileOperationFormat.PDF` (HTML-based rendering), one document per PDF file in the ZIP, using the document's latest revision at export start.
- **Rationale**: The spec says "the existing PDF rendering of documents is reused for the evidence export". `ExportDocumentTreeTask` contains the PDF branch, and `server/converters/PdfConverter.ts` is for import, not export, so it is not the right reuse point.
- **Alternatives considered**: A new headless-browser renderer (new dependency, new failure modes).
- **Open point**: The exact function to call must be confirmed when implementing. Recorded as a verification item in `quickstart.md`.

## 4. CSV writing and sign-in sheet parsing

- **Decision**: Add `shared/utils/csv.ts` with RFC 4180 escape and parse helpers. Parse the sign-in sheet from CSV text in the JSON body, capped at 1 MB and 2,000 data rows.
- **Rationale**: `package.json` has no CSV library. The format needed is simple (one `email` column, optional `date`, at most 2,000 rows), so a small tested helper avoids a new dependency. The parser is shared so the export writer and the upload reader stay consistent.
- **Alternatives considered**: `csv-parse` or similar (new dependency and supply-chain review for a small feature); multipart upload through the attachments path (requires storage for a transient input file).

## 5. Email link authentication without sign-in

- **Decision**: Per-audience-row random 256-bit token, stored as a SHA-256 hash in `acknowledgement_audience_members.emailTokenHash`. Validated by hash lookup on each request. Rate limited with `rateLimiter`.
- **Rationale**: The spec requires unforgeable links that remain valid while the request is open and the person is in the audience, and that become inert on removal or closure (FR-013). A stored hash makes revocation a data change, needs no key management, and keeps the secret out of the URL's derivation. Storing the hash (not the token) follows "never store sensitive data in plain text".
- **Alternatives considered**: HMAC of `(requestId, userId)` with `SECRET_KEY` (stateless, but cannot be revoked per person without changing the key, and ties link validity to a shared secret); signed JWT (expiry semantics conflict with "valid while open"); a short-lived code (fails the requirement that links keep working).

## 6. Idempotent confirmations under concurrency

- **Decision**: Unique index on `acknowledgement_confirmations (roundId, documentId, userId)`. The confirm command inserts inside a transaction. On a unique-violation error it reloads the existing row and returns it, so both callers see the same result.
- **Rationale**: SC-004 and FR-011 require exactly one row even when confirmations arrive simultaneously. A database constraint is the only guarantee that holds across API instances. The existing code uses `findOrCreateWithCtx` in several commands, which is not sufficient on its own under concurrency.
- **Alternatives considered**: An application-level lock (works only on one Redis; the unique index already covers correctness); `SELECT ... FOR UPDATE` on the audience row (serializes all confirmations for the person but does not prevent a race on insert across documents).

## 7. One open request per document

- **Decision**: Partial unique index on `acknowledgement_requests (documentId) WHERE status = 'open'`.
- **Rationale**: FR-002 requires at most one open request per document. A partial index enforces it under concurrency and keeps closed and withdrawn history.
- **Alternatives considered**: Application check only (racy).

## 8. Audience resolution and the 10,000 limit

- **Decision**: Resolve the audience in the creator command: direct users, members of selected groups, or all active workspace users for "everyone". Count distinct users before inserting. Reject above 10,000 with a validation error that states the limit.
- **Rationale**: FR-003 and the edge case in the spec. Distinct counting avoids double-counting a person who is in two groups.
- **Alternatives considered**: Store group references only and resolve at read time (complicates report counts and the audit trail of who was asked).

## 9. Group membership changes during an open request

- **Decision**: New processor `AcknowledgementAudienceProcessor` consumes `groups.add_user` and `groups.remove_user` events (already emitted by `GroupUser` and `GroupMembership`; see `server/queues/processors/CollaborationAuthorizationProcessor.ts` for the existing consumers of the same events). It calls `acknowledgementAudienceSyncer`.
- **Rationale**: Matches the existing event-driven pattern. Keeps the audience accurate without polling (US7 scenario 1 and 2).
- **Alternatives considered**: Recompute audience at each reminder run (late, and misses first-email sending timing).

## 10. Read access grants for audience members

- **Decision**: Use the existing document membership path (the same path as sharing a document with a user or group, which appears in the sharing panel). `acknowledgementAccessGranter` creates the membership for audience members who cannot read a covered document, including every nested document of a pack.
- **Rationale**: FR-007 and FR-008 require the access to be visible and manageable in the sharing panel "like any other share". Reusing the membership path is the only way to get that for free.
- **Alternatives considered**: A separate access table (invisible in the sharing panel; violates FR-008).

## 11. Access control for reports and statuses

- **Decision**: cancan policies in `server/policies/acknowledgementRequest.ts`. Presenter-level filtering so non-privileged viewers receive only their own status and the overall progress count.
- **Rationale**: FR-030 and SC-006 must hold in every view, including API responses. Enforcing in the presenter makes the rule hold for every route and for MCP.
- **Alternatives considered**: UI-only hiding (fails SC-006 for direct API calls).

## 12. Audit log

- **Decision**: Write an `Event` (the `events` table is the audit log, `server/models/Event.ts`) for each change listed in FR-038, with names `acknowledgements.*`, added to the `Event` union in `server/types.ts`.
- **Rationale**: Existing audit surface. Admins view the audit log in the app, so no new UI is needed for FR-038.
- **Alternatives considered**: A separate audit table (duplicates the existing one and its admin view).

## 13. Feature availability and plan gating

- **Decision**: `PlanFeature.Acknowledgements` in `shared/types/plans.ts`, granted to Business and Enterprise in `shared/utils/PlanHelper.ts`, checked with `teamHasEntitlement` (`server/policies/utils.ts`). Server-side switch `ACKNOWLEDGEMENTS_ENABLED` in `server/env.ts`. Workspace preference `TeamPreference.Acknowledgements`, default on.
- **Rationale**: The spec's assumptions (PRD §12) require plan gating, workspace control, and a server-side switch for staged rollout. These three mechanisms already exist in the repository and match the spec's three levels.
- **Alternatives considered**: One flag for all three (cannot satisfy staged cloud rollout and plan gating separately).
- **Verification item**: Confirm how self-hosted editions receive entitlements (D7 in plan.md).

## 14. Email delivery and send guard

- **Decision**: New `AcknowledgementRequestEmail` template under `server/emails/templates/` used by the first email, reminders, and new-round emails. Its `beforeSend` reloads the request and the person and returns false when the request is closed or withdrawn, the person is out of the audience, or the person has confirmed in the current round.
- **Rationale**: AGENTS.md requires a state check in `beforeSend` so other senders cannot bypass it. Email is always sent for audience members (FR-043), but not after they confirm or the request closes.
- **Alternatives considered**: Caller-only checks (miss other senders, as AGENTS.md notes).

## 15. In-app notifications and their settings

- **Decision**: New `NotificationEventType` value for acknowledgement requests. Created through the existing `Notification` path, which respects the user's in-app and chat settings (`server/models/helpers/NotificationSettingsHelper.ts`). Email is sent regardless (FR-043).
- **Rationale**: The spec distinguishes in-app (follows settings) from email (always sent).
- **Alternatives considered**: Bypassing notification settings for in-app (violates the assumption that in-app follows user settings).

## 16. Realtime updates

- **Decision**: Event names `acknowledgements.*` processed by `WebsocketsProcessor` and emitted to the document channel as `entities` updates. Frontend stores apply updates in place.
- **Rationale**: SC-003 requires updates within 5 seconds. Existing websocket path is the fastest route and already drives document presence and comments.
- **Alternatives considered**: Polling (misses the 5-second target at low cost but adds load for 260 viewers).

## 17. Frontend structure and data fetching

- **Decision**: MobX model and store in `app/models/` and `app/stores/`. Fetches use `CoalescedFetch` for the list and `KeyedCoalescedFetch` per request. Banner in `app/scenes/Document/components/Notices.tsx`. Report, public page, and home section are lazily loaded routes.
- **Rationale**: AGENTS.md mandates MobX stores in `app/stores/`, deduplication with `CoalescedFetch`, and lazy-loaded routes. The banner belongs on the document scene, where other document-level notices already render.
- **Alternatives considered**: Component-local state (no shared live updates).

## 18. MCP exposure

- **Decision**: `server/mcp/tools/acknowledgements.ts` with three tools calling the same commands and policies, gated by `TeamPreference.MCP`.
- **Rationale**: FR-042 requires the same rules as the app. MCP tools must reuse commands and REST validation (AGENTS.md MCP rule).
- **Alternatives considered**: Separate MCP-only logic (drift risk).

## 19. Retention and document lifecycle

- **Decision**: No cascading foreign keys from confirmations to documents or users. A title snapshot is stored on confirmations (D9). No cleanup task deletes confirmations. Archived or deleted documents stop banners and reminders through the audience processor and the reminder query.
- **Rationale**: FR-036 (seven-year retention, including after deletion) and the edge case in the spec.
- **Alternatives considered**: `ON DELETE CASCADE` (would destroy evidence).

## 20. Time zone for reminders

- **Decision**: Use the workspace time zone when the team model provides one. Otherwise use the server default (UTC).
- **Rationale**: Spec assumption ("Reminder timing"). Verification of the team time zone field is listed in `quickstart.md`.
- **Alternatives considered**: UTC always (wrong for local due dates).

## Resolved NEEDS CLARIFICATION

None remain in the Technical Context. Open items are verification steps and product confirmations, listed in `plan.md` under "Decisions Taken Without Review" (D1 to D10) and in `quickstart.md`.
