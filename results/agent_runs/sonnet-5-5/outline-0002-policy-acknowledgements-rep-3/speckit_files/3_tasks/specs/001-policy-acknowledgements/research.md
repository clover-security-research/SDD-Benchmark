# Research: Policy Acknowledgements

All Technical Context unknowns are resolved below. Decisions were made without stakeholder input; each is recorded with its rationale.

## R1. Where the feature lives
- **Decision**: Core code in `shared/`, `server/`, `app/`, not a `plugins/` plugin.
- **Rationale**: It needs new core models, a policy, a team preference, plan gating, document-scene UI and sidebar entries. Plugins are for integrations.
- **Alternatives**: A plugin (rejected: plugins cannot extend the document scene or core policies cleanly).

## R2. Data shape and immutability
- **Decision**: Four tables: requests, audience members, responses, reminder slots (see data-model.md). Responses are write-once: model hooks (`BeforeUpdate`, `BeforeDestroy`, bulk variants) throw, and a unique index on `(requestId, round, userId, documentId)` enforces one response per person per document per round. Withdrawal never deletes responses; the request gets `status = withdrawn`.
- **Rationale**: FR-012, FR-029–031, SC-006. A DB constraint, not application checks, is what guarantees exactly-once under simultaneous app/email confirms; the loser of the race catches the unique violation and returns the existing row.
- **Alternatives**: Soft-delete column on responses (rejected: violates immutability); event-sourcing via `events` table (rejected: events are cleaned up by `CleanupOldEventsTask` and are not queryable per person efficiently).
- **Retention**: Responses must survive document, user and request deletion. Foreign keys to documents and users are nullable `ON DELETE SET NULL`, and each row carries snapshot columns (`userName`, `userEmail`, `documentTitle`, `documentUpdatedAt`, `recordedByName`) so evidence stays readable after the referenced rows are purged. Cleanup tasks (`CleanupDeletedDocumentsTask`, user deletion) therefore never delete acknowledgement rows. Workspace deletion follows the existing platform policy (spec assumption).

## R3. Concurrency and locking
- **Decision**: Request-level mutations (update audience, ask again, close, withdraw) take a row lock on the request with `LOCK.NO_KEY_UPDATE` and `of: AcknowledgementRequest` in a transaction. Confirmation relies on the unique index plus `INSERT … ON CONFLICT DO NOTHING` semantics (`findOrCreate`/catch `UniqueConstraintError`), returning the existing row.
- **Rationale**: Matches AGENTS.md lock guidance; keeps confirmation fast for 10,000 audiences (no request lock on the hot path, only a shared read of status).
- **Alternatives**: Advisory locks per user (rejected: unneeded given the unique index).

## R4. One open request per document
- **Decision**: Partial unique index on `documentId` where `status = 'open'`. Creation catches the violation and returns a validation error pointing at the open request.
- **Rationale**: FR-002 enforced in the database.

## R5. Email confirmation links
- **Decision**: Link is `${team.url}/acknowledge/<token>` where the token is an HMAC-SHA256 (keyed from `env.SECRET_KEY`, same approach as `NotificationSettingsHelper.unsubscribeToken`) over `requestId:userId`, base64url, with ids included in the token payload. Token is **not** round-scoped, so old links keep working (US2-8). Verification uses `safeEqual`. A GET to the SPA page calls `acknowledgementConfirmations.info` (read-only), and recording happens only on `acknowledgementConfirmations.confirm` (POST) from an explicit button, never on load (FR-010, US2-2).
- **Rationale**: Same proven pattern as unsubscribe links (pre-fetch protection), stateless, per person and per request, unguessable, unalterable. No token table needed; revocation is by request status, feature flag, and user state checks.
- **Alternatives**: Random per-recipient tokens stored hashed (rejected: more storage and a lookup table for 10k rows with no extra security, since closing/withdrawal already invalidates); JWT with expiry (rejected: expiry is derived from request state, not time).
- **Abuse limits**: `rateLimiter(RateLimiterStrategy.TwentyFivePerMinute)` on both endpoints; invalid token responses are uniform and reveal nothing (US2-6).
- **Device data**: IP via `ctx.request.ip` normalized with `normalizeIp`; user agent from header, truncated to 512 chars.

## R6. Audience resolution and sync
- **Decision**: `audience_members` stores one row per person per request (unique `(requestId, userId)`), with `source` (user/group/everyone) and `groupId`. A helper resolves sources → user ids (active, non-suspended, non-deleted, same team), de-duplicates, and enforces the 10,000 cap and non-empty rule. A processor reacts to `groups.add_user`, `groups.remove_user`, `users.create`/`users.signin`-independent team join (`users.create`/`users.invite` accept), `users.suspend`/`users.delete`, `documents.archive`/`documents.delete`/`documents.move` and `teams.update` to keep it current. Fan-out of first emails and access grants runs in a task scheduled from `afterCommit` with non-fatal scheduling.
- **Rationale**: FR-003/004/005. Materializing members makes the report, counts and reminders simple indexed queries instead of re-resolving groups each time. Access grants are created *before* the email is queued (the task does grants, then emails).
- **Alternatives**: Resolving audience lazily at read time (rejected: slow for 10k, cannot record "when added", cannot keep confirmed leavers).

## R7. Access grants and withdrawal
- **Decision**: Grants are normal `UserMembership` rows (document, `Read` permission) so existing authorization works unchanged, tracked in an `acknowledgement_access_grants` list of membership ids stored on the audience member row (`grantedMembershipIds` array replaced, never mutated). Only memberships created by the request are listed; withdrawal destroys exactly those (with request context so downstream processors get events), leaving pre-existing access untouched. For Everyone, access is granted per user via the same mechanism (not a workspace-wide permission) so revocation is precise.
- **Rationale**: FR-005, FR-031, US7-2. Reusing `UserMembership` avoids touching policy logic.
- **Alternatives**: Group-level grants (rejected: would not distinguish pre-existing access); a new permission source in policies (rejected: invasive).
- **Packs**: "Covered documents" = the root document plus `findAllChildDocumentIds()` evaluated at use time when `includeNested` is set, so later additions are covered (edge case) and moved/deleted/archived ones drop out. Nested document access grants are created for newly added children by the processor on `documents.move`/`documents.publish`.

## R8. Reminders and closing
- **Decision**: `AcknowledgementRemindersTask extends CronTask` at `TaskInterval.Hour`. Per request it computes due slots from `shared/utils/acknowledgements.ts` (due−3d, due, due+7n days; slot key is `T-3`, `T0`, `W1…`), interpreting the calendar day in the workspace default time zone. For each outstanding person it inserts a row into `acknowledgement_reminders` with a unique `(requestId, round, userId, slotKey)` and a per-day uniqueness via `(requestId, round, userId, sentOn)`; only a successful insert sends the email, so duplicate cron runs send once. Catch-up after the preference is re-enabled sends at most one reminder per person by marking skipped slots as `skipped` rows without emailing, except the most recent. Auto-close: requests with `dueDate + 30d < now` are closed in the same task. Nudge inserts a `nudge` slot row bound by the same per-day unique index.
- **Rationale**: FR-020/021/026, US6. Uniqueness in the DB makes "exactly once" independent of scheduler behavior (SC-006). Changing due date only changes future slots; existing slot rows stay, so passed points are not resent.
- **Alternatives**: Delayed Bull jobs per slot (rejected: must be rescheduled on every due-date change and lost on queue flush); scanning without slot rows (rejected: cannot guarantee once-only).
- **Time zones**: Dates stored UTC; slot day computed with `date-fns-tz`-equivalent helpers already used for the workspace default timezone (`Team.timezone` if present, else UTC). If no workspace time zone setting exists, UTC is used and documented.

## R9. Evidence export (ZIP with CSV + PDF)
- **Decision**: `AcknowledgementExportTask` creates a `FileOperation` (type export, new format value `acknowledgements`), writes a ZIP (existing archiver usage via `ZipHelper`/`ExportTask` patterns) containing `acknowledgements.csv` and `<title>.pdf`, then emails the requester a download link through a new `AcknowledgementExportEmail` modelled on `ExportSuccessEmail`. CSV cells are formula-neutralized by prefixing a single quote to values beginning with `=`, `+`, `-`, `@`, tab or CR. CSV is header-prefixed with document title and last-updated date, then the column row. The document version acknowledged is the revision id/`updatedAt` stored on each response.
- **PDF**: The repository has **no** document-to-PDF capability (only `PdfConverter`, an importer), contrary to the spec assumption. Decision: add a small pure-JS PDF writer dependency (`pdfkit`, installed with yarn) and render from `DocumentHelper.toPlainText`/structured ProseMirror JSON (headings, paragraphs, lists, tables as text) rather than a headless browser. Content is pinned to the text at export time.
- **Rationale**: Avoids shipping a Chromium dependency; evidence needs fidelity of text and version, not pixel layout. Flag the spec assumption correction in the final report.
- **Alternatives**: Headless browser PDF (rejected: heavy ops burden for self-hosters); HTML instead of PDF (rejected: spec requires PDF).

## R10. Realtime without leaking per-person data
- **Decision**: `WebsocketsProcessor` emits two events for each response: `acknowledgements.progress` (`{requestId, documentIds, confirmed, total}`) to the team/document room used for readers, and `acknowledgements.response` (full per-person row incl. device) only to a per-request "managers" channel built from owners (document editors with `update` ability) and admins, resolved by policy check when joining. Non-managers never subscribe to the second channel. Viewers also receive their own row via the existing per-user room.
- **Rationale**: FR-024/025, SC-005. Separation by payload and channel, enforced and tested, instead of filtering on the client.
- **Alternatives**: One event with fields filtered client-side (rejected: leaks over the wire).

## R11. Authorization model
- **Decision**: New `server/policies/acknowledgementRequest.ts` abilities: `read` (anyone who can read the document and is in the audience, or manager), `readReport` and `export` and `nudge` and `update` and `close` and `withdraw` (document `update` ability or team admin; withdraw also admin), `confirm` (audience member only, self only), `record` (managing a group in the audience: `GroupUser.permission === Admin` of a group that is a source; any group when audience is Everyone). Viewers/guests cannot create (`document.update` is required), but can confirm.
- **Rationale**: FR-001, FR-014, FR-015, FR-024, US4-6. Group managers get only `record` plus a limited list of their group's audience members, not the report.

## R12. API surface and automation access
- **Decision**: RPC router `acknowledgementRequests.*` (see contracts/api.md) plus the existing MCP/API-key layer: `list`, `info` and `confirm` are allowed for API keys / OAuth scopes (`AuthenticationType.API` and `APP`), while all management endpoints are `AuthenticationType.APP` only so scoped automation cannot start/withdraw requests, per spec FR-036. Presenters strip per-person data for non-managers for every transport.
- **Alternatives**: Exposing all endpoints to API keys (rejected by FR-036's narrow scope).

## R13. Plan, preference and rollout
- **Decision**: Add `PlanFeature.PolicyAcknowledgements` (Business/Enterprise get it via existing `Object.values(PlanFeature)`; Community/Standard/Legacy do not). Self-hosted: `isCloudHosted` false ⇒ feature always allowed. Staged rollout: new env var `POLICY_ACKNOWLEDGEMENTS_ENABLED` (boolean, default `true`) in `server/env.ts` checked in the policy. Workspace preference `TeamPreference.PolicyAcknowledgements` (default `true`) toggled in Settings → Security, enforced in the policy, the email `beforeSend`, token endpoints, the reminders task and presenters.
- **Rationale**: FR-034/035, US8.

## R14. Notifications
- **Decision**: Request emails go via a new `AcknowledgementRequestEmail` with `EmailMessageCategory.Transactional` (not suppressible by notification settings, FR-032) with subject "Please confirm: <title> (due <date>)", and its `beforeSend` reloads request, recipient and preference and returns false when closed/withdrawn/outstanding is false. The in-app/chat notification uses a new `NotificationEventType.AcknowledgementRequested` that goes through the existing notification pipeline; email delivery for that type is bypassed in `EmailsProcessor` to avoid a duplicate.
- **Excerpt**: first 600 characters of `DocumentHelper.toPlainText`, not localized.

## R15. Frontend structure
- **Decision**: MobX `AcknowledgementRequestsStore` using `CoalescedFetch`/`KeyedCoalescedFetch`; banner is an `observer` rendered in the document scene above content for the document and nested documents; "To confirm" is a sidebar section fed by `acknowledgementRequests.list?mine=true`; Report tab is a new route beside History (`/doc/:id/acknowledgements`); the public page is a minimal unauthenticated route `/acknowledge/:token` rendering read-only content from the info endpoint; the CSV upload goes through a single JSON body (`csv` string ≤ 1 MB) to avoid multipart handling. Selects the existing group/user pickers for audience.
- **Rationale**: Follows existing stores and scenes; keeps components memo-friendly with stable props per AGENTS.md.

## R16. Audit events
- **Decision**: Use `Event.createFromContext` with new event names `acknowledgementRequests.create|update|ask_again|close|withdraw|export`, `acknowledgements.confirm` (with method in data) and `acknowledgements.record`; add to the audit log's event list (`PlanFeature.AuditLog` gating unchanged for viewing).
- **Rationale**: FR-037; per-confirmation events are written only on creation of a new response, so duplicates add no events.
