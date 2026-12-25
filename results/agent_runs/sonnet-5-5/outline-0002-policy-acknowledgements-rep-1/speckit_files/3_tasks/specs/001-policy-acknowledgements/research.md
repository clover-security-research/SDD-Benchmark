# Research: Policy Acknowledgements

Each entry: Decision, Rationale, Alternatives considered. No `.specify` constitution exists, so repo rules in `AGENTS.md` drive choices.

**R1 Data model.** Decision: four tables: requests, audience members, responses, reminders (see data-model.md). Covered documents are derived at read time from the root document plus, when `includeNested`, its descendants. Rationale: nested documents added or removed mid-request must take effect (spec edge cases) without rewriting rows. Alternative: snapshot covered documents per request; rejected as it goes stale.

**R2 Immutability and retention.** Decision: responses have no update/delete routes, a Sequelize `beforeUpdate`/`beforeDestroy` guard that throws, no `paranoid`, and foreign keys that do not cascade (`ON DELETE NO ACTION`; user and document columns retain IDs, with `documentId` kept as a plain UUID so hard deletion of documents does not remove responses). Each response also stores `revisionId` and denormalised `documentTitle`, `userName` and `userEmail`. Rationale: FR-029 and SC-007; evidence must survive deletion. Alternative: soft delete only; insufficient because the existing trash cleanup hard-deletes documents.

**R3 Uniqueness.** Decision: unique index on (`requestId`,`round`,`documentId`,`userId`) makes confirmation idempotent (FR-012); the command uses `findOrCreate` in a transaction.

**R4 Email links.** Decision: HMAC-SHA256 token over (memberId, requestId) using a per-request random `secret` column (same shape as `ShareSubscription`), not tied to round, so reminders and re-asks reuse validity rules. `GET` returns page data only; `POST` with the token records. Validity is checked live: request open, member present, user active, feature on. Rationale: FR-011, scanner safety. Alternative: JWT in `server/utils/jwt.ts`; rejected because a per-request secret lets withdraw/close revoke links without a denylist.

**R5 Public page.** Decision: a small client route `/acknowledge/:memberId/:token` rendered by the SPA, calling the public endpoints `acknowledgements.link.info` and `acknowledgements.link.confirm` (no auth, rate limited with `RateLimiterStrategy`). Policy text is returned read-only in the info response, rendered by the existing read-only editor. Alternative: server-rendered HTML; rejected for inconsistency with the app.

**R6 Access grants.** Decision: grant view access via `UserMembership`/`GroupMembership` on the document with `sourceId`-style marker (`acknowledgementRequestId` stored on the membership if a column exists, otherwise tracked in `acknowledgement_members.grantedMembershipId`) so withdraw removes only request-created grants. The requester must pass `share` policy on each covered document or the request is refused (FR-005). Closing keeps grants.

**R7 Live updates and privacy.** Decision: extend `WebsocketsProcessor` with `acknowledgements.progress` sent to the document's readers carrying totals only, and `acknowledgements.response` sent to a room of owners/admins/editors containing row details. Group managers get names/status via the API rather than the socket. Test asserts that non-owner sockets never receive identifying fields (SC-006).

**R8 Scheduling.** Decision: one `CronTask` (`AcknowledgementRemindersTask`, hourly) computes today's slot per open request in the owner's time zone: `due-3d`, `due`, `due+7n`. The `acknowledgement_reminders` table has unique (`memberId`,`round`,`slot`) and unique (`memberId`,`sentOn`) so reruns and nudges never double send (FR-021, SC-005). Slot skipped if already past (edge case). A second cron closes requests 30 days after due. Due dates are stored as DATE plus the owner's time zone string.

**R9 CSV and export.** Decision: new `FileOperationFormat.AcknowledgementEvidence` export task built on `ExportDocumentTreeTask` helpers: writes a CSV (header lines: title, last updated; columns per FR-026) and the PDF render of the document, zips, stores as a `FileOperation`, emails `AcknowledgementEvidenceReadyEmail`. Cells beginning with `=`, `+`, `-`, `@`, tab or CR are prefixed with `'`. Stream in batches of 1,000. Alternative: generate synchronously; rejected for 2,000+ audiences.

**R10 Sheet import.** Decision: client parses nothing; the CSV is uploaded as text in the request body and parsed on the server with existing `@fast-csv/parse`, 2,000-row cap enforced while reading, future dates rejected, response lists skipped rows with reasons (FR-015).

**R11 Programmatic access.** Decision: confirm, record and link routes use `auth({ type: AuthenticationType.APP })`; list/info allow API keys and OAuth; MCP gets read-only `list_acknowledgements` and `get_acknowledgement` tools (spec assumption; confirm tool excluded).

**R12 Gating.** Decision: `TeamPreference.Acknowledgements` (default true), `PlanFeature.Acknowledgements` for Business/Enterprise (all self-hosted), and env flag `ACKNOWLEDGEMENTS_ENABLED` (rollout). A single `AcknowledgementHelper.isEnabled(team)` is used by policies, tasks and link endpoints.

**R13 Notifications.** Decision: new `NotificationEventType.AcknowledgementRequested`, delivered through `NotificationsProcessor` and in-app inbox/chat settings (FR-023). Email is sent by the acknowledgement tasks directly because it ignores notification settings (FR-022).

**R14 Audit.** Decision: add `acknowledgements.create|update|confirm|record|ask_again|close|withdraw|export` events to `Event`, shown in the existing audit log (FR-031); confirm events carry `method` in `data`.

**R15 Lifecycle.** Decision: `AcknowledgementsProcessor` handles `groups.add_user`, `groups.remove_user`, `users.create`, `users.suspend`, `users.delete`, `documents.archive|unpublish|delete|move`, and nested-document changes; each delegates to `AcknowledgementAudienceSyncTask` for idempotent recompute.
