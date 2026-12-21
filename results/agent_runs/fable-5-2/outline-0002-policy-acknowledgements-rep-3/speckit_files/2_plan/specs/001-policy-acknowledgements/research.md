# Phase 0 Research: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-21

Nobody was available to answer questions. Every open point below was decided from the specification and from how the repository works today, and is recorded here so it can be revisited. Section R0 lists what was found in the codebase; R1 onwards are the decisions.

## R0. Findings in the existing codebase

| Area | What exists today | Where |
|------|-------------------|-------|
| Authorization | cancan-style `allow(User, action, Model, fn)` policies; `can(actor, "update", document)` is "can edit"; `manageUsers` on a document is the right to add people to it | `server/policies/document.ts`, `server/policies/utils.ts` |
| Group manager | `GroupUser.permission` is `GroupPermission.Member` or `GroupPermission.Admin` (shown as "Group admin" / "Managers" in the UI). `isGroupAdmin` also returns true for workspace admins | `server/models/GroupUser.ts`, `server/policies/utils.ts` |
| Document sharing | `UserMembership` rows; an `AfterCreate` hook copies a document membership to every published nested document (`recreateSourcedMemberships`, linked by `sourceId`) | `server/models/UserMembership.ts` |
| Versions | `Revision` rows are written by a debounced processor, so they trail the saved text, and their text is cleared when they are destroyed (`BeforeDestroy clearData`). Documents are hard-deleted by `documentPermanentDeleter` | `server/models/Revision.ts`, `server/commands/documentPermanentDeleter.ts` |
| Unauthenticated links | Notification pixel token is `sha256(notification.id + SECRET_KEY)` with the ID in the URL; unsubscribe tokens are similar | `server/models/Notification.ts`, `server/models/helpers/NotificationSettingsHelper.ts` |
| Plans | `PlanFeature` enum and `PlanHelper.features`; Business and Enterprise receive `Object.values(PlanFeature)`; `Team.plan` returns `PlanHelper.defaultPlan` (Community) in this repository; `teamHasEntitlement(team, feature)` | `shared/types/plans.ts`, `shared/utils/PlanHelper.ts`, `server/models/Team.ts` |
| Workspace settings | `TeamPreference` enum, `TeamPreferenceDefaults`, validated in `teams.update`; `feature(preference)` middleware; there is no "Features" settings page, toggles live in "Behavior" sections of `Details.tsx` and `Security.tsx` | `shared/types/team.ts`, `shared/constants.ts`, `server/middlewares/feature.ts`, `app/scenes/Settings/` |
| Session type | `AuthenticationType` is `app`, `api`, `oauth` or `mcp`; routes can demand `auth({ type: AuthenticationType.APP })`; API keys and OAuth tokens are scope-limited through `AuthenticationHelper.methodToScope` | `server/middlewares/authentication.ts`, `shared/helpers/AuthenticationHelper.ts` |
| Notifications and email | `Notification` rows trigger `EmailsProcessor`; recipients are filtered with `user.subscribedToEventType` before the row is created; email templates extend `BaseEmail` with an optional `beforeSend` | `server/queues/processors/EmailsProcessor.ts`, `server/emails/templates/` |
| Exports | `FileOperation` (15-day expiry, `CleanupExpiredFileOperationsTask`), `ExportTask` subclasses dispatched by `FileOperationCreatedProcessor`, download through `fileOperations.redirect`, policy re-checks access to the source | `server/models/FileOperation.ts`, `server/queues/tasks/ExportTask.ts`, `server/policies/fileOperation.ts` |
| Live updates | `WebsocketsProcessor` turns events into socket.io messages; rooms are `team-`, `user-`, `group-` and `collection-`; document events go to the collection room and to rooms of users and groups with a document membership | `server/queues/processors/WebsocketsProcessor.ts`, `server/services/websockets.ts` |
| Audit log | `Event` rows; `events.list` with `auditLog: true` requires the `audit` ability (admin and `PlanFeature.AuditLog`); `Event.data` is visible to API clients; `Event.ip` and `authType` are stored | `server/models/Event.ts`, `server/routes/api/events/` |
| Scheduled work | `CronTask` with hourly and daily intervals and partitions; `BaseTask` for queued jobs | `server/queues/tasks/base/` |
| MCP | Tools registered per OAuth scope in `server/mcp/tools/*.ts`, reusing policies and presenters | `server/mcp/` |
| Libraries already present | `@fast-csv/parse` (CSV reading), `yazl` (ZIP writing), `ZipHelper`, `express-useragent`, `rate-limiter-flexible` behind `RateLimiter` | `package.json`, `server/utils/` |
| Rate limiting | `rateLimiter(RateLimiterStrategy.X)` middleware, keyed by user ID or IP | `server/middlewares/rateLimiter.ts` |
| CSRF | `verifyCSRFToken()` is applied to the API router only | `server/routes/api/index.ts` |
| Team deletion | `teamPermanentDeleter` destroys each model explicitly, the largest in batches | `server/commands/teamPermanentDeleter.ts` |

## R1. Where the feature lives

- **Decision**: Build it in core (`server/`, `app/`, `shared/`), not as a plugin.
- **Rationale**: It adds abilities to document policies, columns to `user_memberships`, a document lifecycle processor, and UI inside the document scene. Plugins in `plugins/` are integrations with external services and cannot change those.
- **Alternatives considered**: A plugin under `plugins/` (rejected: no plugin hook exists for document policies, banners or sidebar sections).

## R2. Feature gating (FR-049, FR-050)

- **Decision**: One helper, `AcknowledgementHelper.isEnabled(team)`, returns true only when all three hold:
  1. deployment switch `env.ACKNOWLEDGEMENTS_ENABLED` (new boolean in `server/env.ts`, default `true`, exposed with `@Public` so the client hides the UI),
  2. the workspace is entitled: `teamHasEntitlement(team, PlanFeature.PolicyAcknowledgements)` **or** the installation is not cloud hosted (`!env.isCloudHosted`),
  3. the workspace setting `TeamPreference.PolicyAcknowledgements` is not `false` (default `true` in `TeamPreferenceDefaults`).
  The new `PlanFeature.PolicyAcknowledgements` is automatically part of Business and Enterprise because those plans use `Object.values(PlanFeature)`; it is not added to Community, Standard or Legacy.
- **Enforcement**: every policy ability for the feature starts with this helper, the email-link route calls it directly, the reminder and auto-close tasks skip disabled workspaces, and the email templates re-check it in `beforeSend`. Turning the setting off changes no data.
- **Settings UI**: there is no "Settings → Features" page in this repository. The toggle "Policy acknowledgements" is added to the "Behavior" section of `app/scenes/Settings/Details.tsx`, next to the other workspace feature switches.
- **Rationale**: Reuses the three existing mechanisms; one helper keeps "every route" checkable in one test matrix.
- **Alternatives considered**: `feature()` middleware only (rejected: it does not cover the unauthenticated route, tasks or emails).

## R3. Storage model

- **Decision**: Six new tables and two new columns on existing tables (details in [data-model.md](./data-model.md)):
  `acknowledgement_requests`, `acknowledgement_request_documents`, `acknowledgement_audience_members`, `acknowledgements`, `acknowledgement_versions`, `acknowledgement_deliveries`, plus `user_memberships.acknowledgementRequestId` and `file_operations.acknowledgementRequestId`.
- **Audience definition** is stored on the request (`audienceEveryone`, `audienceGroupIds`, `audienceUserIds`) and expanded into one `acknowledgement_audience_members` row per person, unique on `(requestId, userId)`, so a person reached by several routes is asked once. Array attributes are always replaced, never mutated in place.
- **Rounds** are a counter on the request (`round`, `roundStartedAt`); acknowledgements carry their round number. No separate rounds table: nothing else is attached to a round.
- **Rationale**: Materialised audience rows are needed for the per-person link, per-person reminders and a paginated report of up to 10,000 rows.
- **Alternatives considered**: Computing the audience from groups at read time (rejected: no stable place for the link secret or reminder history, and the report would change retroactively).

## R4. At most one open request per document (FR-002)

- **Decision**: `acknowledgement_request_documents` has a boolean `active` that is true while its request is open and the document is still covered, with a **partial unique index** on `("documentId") WHERE "active"`. Creating a request inserts the covered rows in the same transaction; a unique violation is translated to a validation error that names the existing request. Closing, withdrawing and un-covering set `active = false` in the same transaction as the state change.
- **Rationale**: Only a database constraint holds under simultaneous attempts, and it covers the pack rule (a document in an open pack cannot be in a second open request) with the same index.
- **Alternatives considered**: Check-then-insert under an advisory or Redis lock (rejected: weaker, and a second code path could forget the lock).

## R5. Immutable acknowledgements and seven-year retention (FR-016, FR-048, SC-004)

- **Decision**:
  1. `acknowledgements` and `acknowledgement_versions` have no `updatedAt` and no `deletedAt`. The models have no update or delete API, and `BeforeUpdate`, `BeforeDestroy`, `BeforeBulkUpdate` and `BeforeBulkDestroy` hooks throw.
  2. A database trigger on both tables rejects every `UPDATE`, and rejects `DELETE` unless the transaction has set `SET LOCAL outline.acknowledgement_purge = 'on'`. Only `teamPermanentDeleter` sets it (FR: deleting a workspace removes its data).
  3. Columns that point at things which can disappear (`userId`, `documentId`, `recordedById`) are plain UUID columns **without foreign keys**, because `ON DELETE SET NULL` would be an update of an immutable row. Each row carries its own snapshot: `userName`, `userEmail`, `documentTitle`, `recordedByName`.
  4. `acknowledgements.requestId` and `acknowledgements.versionId` are `ON DELETE RESTRICT`, so a request with acknowledgements cannot be hard-deleted by any product action. `acknowledgement_requests.documentId` and `acknowledgement_request_documents.documentId` are `ON DELETE SET NULL` with a title snapshot, so permanently deleting a document keeps the request.
  5. No cleanup task touches these tables. Automatic purging after seven years is out of scope (spec assumption), so "at least seven years" is met by never deleting.
- **Rationale**: FR-016 says no product action may alter a record. Enforcing that only in application code leaves every future bulk query as a risk; the trigger makes it a property of the data.
- **Alternatives considered**: Paranoid soft delete (rejected: still mutable); model hooks alone (rejected: bypassed by `hooks: false` and raw queries, both used in this codebase); foreign keys with `SET NULL` (rejected: mutates rows).

## R6. Which version was acknowledged (FR-013, FR-044, SC-007)

- **Decision**: A new table `acknowledgement_versions` holds the title, ProseMirror content and Markdown text of a covered document, keyed by `(documentId, contentHash)` where `contentHash` is SHA-256 over the canonical JSON of title and content. When an acknowledgement is recorded, the transaction reads the document's persisted `title` and `content`, upserts the version row (`ON CONFLICT DO NOTHING`), and stores its ID on the acknowledgement.
  - **Email page**: the page embeds the `contentHash` and round it rendered. The confirm POST is refused, and the page re-rendered with "This policy changed while you were reading. Please review it again.", when either no longer matches. The acknowledged version is therefore exactly the text shown.
  - **App**: the client sends the round it displayed; the version stored is the persisted content at the moment of recording. The editor shows live collaborative state, which the server persists within seconds, so this is the closest stable text.
- **Rationale**: `Revision` rows trail the saved text and lose their text when destroyed, and documents are hard-deleted; neither can carry seven-year evidence. Deduplicating by hash keeps storage proportional to distinct versions, not to audience size.
- **Alternatives considered**: Pointing at `revisions.id` (rejected, as above); forcing a revision on every acknowledgement (rejected: floods document history and is still deleted with the document).

## R7. The email Acknowledge link (FR-019 to FR-023, SC-006)

- **Decision**:
  - **Secret**: each audience member row has a random 32-byte `tokenNonce` that is never serialised. The link token is `base64url(HMAC-SHA256(key, "acknowledgement-link:" + member.id + ":" + tokenNonce))`, where `key` is derived from `env.SECRET_KEY`. The row also stores `tokenHash = sha256(token)` under a unique index. The token cannot be built from any identifier shown in the product, and not from a database copy without the server secret. Emails can be re-sent (reminders, new rounds) without storing the token itself.
  - **URL**: `GET /acknowledge/:token`, no IDs. Lookup is by `tokenHash`, then a constant-time comparison.
  - **Revocation**: removing a person from the audience, withdrawing, and closing set `tokenHash = NULL`. Closed and withdrawn states, a suspended or deleted person, a suspended workspace and a disabled feature are also checked on every request, so a stale hash can never be enough.
  - **Two steps**: `GET` only renders (names the person, shows the policy, offers the confirm form with the typed-name field when required). The acknowledgement is recorded by `POST /acknowledge/:token`, followed by a redirect back to the `GET`. Scanners and link previews that fetch links record nothing.
  - **Server-rendered page, not the web app**: a new router `server/routes/acknowledge.ts` renders a self-contained HTML page with `DocumentHelper.toHTML`, in the recipient's language. The single-page app is not used because it loads the workspace's analytics integrations and other third-party resources, which would receive the URL.
  - **Not leaking the link**: `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, `X-Robots-Tag: noindex`, a strict CSP with no third-party origins, no analytics. The token is redacted from request logs, traces and error reports, and is never written to `Event` rows.
  - **Scope of the link**: it authenticates nothing and sets no cookie. It can read the covered, still-active documents of that one request (a pack is stepped through with `?doc=<documentId>`, validated against the covered set) and confirm for that one person. Attachment images are served through short-lived signed URLs produced by the existing `signedUrls` option. Links to other documents lead to the app, which asks for sign-in.
  - **One neutral outcome**: unknown, altered, revoked, closed, withdrawn, suspended and feature-off all return the same status code (404) and the same page, with the same amount of work up to the lookup.
  - **Rate limiting**: `GET` and `POST` are limited per source IP with the existing `RateLimiter` (25 per minute for `GET`, 10 per minute for `POST`), in addition to the 256-bit token space.
  - **CSRF**: the route is outside `/api`, so `verifyCSRFToken` does not apply; the token in the path is the only authority and there is no ambient session to abuse.
- **Rationale**: Meets "impossible to guess or construct", "opening records nothing", "same neutral page" and "does not disclose the link to third parties" with existing building blocks.
- **Alternatives considered**: The notification-pixel construction `sha256(id + SECRET_KEY)` with the ID in the URL (rejected by the spec: derivable-by-design and not revocable per person); storing the raw token (rejected: a database copy would be enough to acknowledge for anyone); a JWT (rejected: long, not revocable without state, and state is needed anyway); rendering in the SPA (rejected: third-party disclosure).

## R8. Granting view access (FR-006, FR-007)

- **Decision**:
  - "Allowed to share" is the existing `manageUsers` ability on the document. Access is granted only for covered documents the requester can `manageUsers`.
  - A grant is an ordinary `UserMembership` with `DocumentPermission.Read`, `createdById` = requester, plus the new nullable column `acknowledgementRequestId`. It therefore appears in the sharing panel and can be removed there.
  - **No cascade**: today a document membership is copied to every published nested document. A request must never give access to a document that is not covered, so `UserMembership.recreateSourcedMemberships` returns early when `acknowledgementRequestId` is set. For a pack, each covered document gets its own grant. If someone later changes that membership in the sharing panel, `acknowledgementRequestId` is cleared and it becomes a normal, cascading share.
  - A grant is created only for people who cannot already read the document; existing memberships are never changed (never more than view, never a downgrade).
  - **Removal**: when a person is removed from the audience without any acknowledgement, and for everyone when the request is withdrawn, memberships still carrying that request's ID are loaded in the transaction and destroyed one by one with request context, so the usual events and socket messages fire. After a normal close they stay.
  - **Requester cannot share**: people who cannot read a covered document are reported back by `acknowledgementRequests.preview` and `create` (count, guests among them, first 50 names), and the request is refused until they are removed from the selection.
  - **Later joiners**: granted on the authority of the request's creator, re-checked at that moment. If the creator can no longer `manageUsers`, the person is added with `accessMissing = true`, receives no email, is flagged in the report, and the creator and the document's owners get a notification.
- **Bulk access check**: authorising up to 10,000 people one by one is too slow. `AcknowledgementHelper.findUsersWithoutAccess(document, userIds)` answers in set-based SQL (direct and group memberships on the document, memberships on the collection, the collection's default permission for non-guests). A test compares it with `can(user, "read", document)` across the permission matrix so the two cannot drift.
- **Rationale**: Reuses the sharing model and its UI; the one behavioural change (no cascade for request grants) is confined to one hook.
- **Alternatives considered**: A separate access mechanism checked in the `read` policy (rejected: invisible in the sharing panel, second source of truth); accepting the cascade and warning in the dialog (rejected: contradicts FR-006).

## R9. Who is an owner, and who may see what (FR-038 to FR-042)

- **Decision**: New policy file `server/policies/acknowledgementRequest.ts`.
  - `readReport` and the management abilities: workspace admin, or `can(actor, "update", document)`. When the document is archived or soft-deleted, `update` is always false, so the policy evaluates the same membership and collection rules without the `isActive` condition ("owners as they were at the time"). When the document has been permanently deleted, admins only.
  - `readDeviceDetails`: workspace admins only.
  - `read` (summary): anyone who can read an active covered document, or a current audience member.
  - Two presenters with disjoint shapes: `presentAcknowledgementRequest` (request, counts, the viewer's own status) and `presentAcknowledgementMember` (report row; device fields only when asked). Non-owners never pass through the second one. The in-person picker has its own minimal presenter (name, confirmed yes or no).
  - Admins who cannot read the document can manage the request and read the report, but `preview`, `create` and policy copies in exports additionally require `read`.
- **Rationale**: Withholding at the presenter and query level satisfies "at the source"; a contract test asserts the exact key set returned to a non-owner on every route (SC-005).

## R10. Live updates (FR-041, SC-008)

- **Decision**: Acknowledgement events are handled in `WebsocketsProcessor` and emit **counts only**: `acknowledgementRequests.update` (summary without counts for the viewer-specific parts) and `acknowledgementRequests.progress` (`id`, `documentIds`, `round`, `state`, `counts`) to the same channels as document events for the covered documents. The person concerned also gets `acknowledgements.create` with their own status on `user-<id>`. No per-person data is ever broadcast; clients that hold the `readReport` ability refetch the affected report page (debounced) when a progress message arrives.
- **Rationale**: Collection rooms contain people who must not see individual rows, and socket rooms cannot express "can edit this document".
- **Alternatives considered**: A per-request owner room (rejected: membership would have to track edit rights continuously, and losing edit access must take effect immediately).

## R11. Request and reminder email (FR-018, FR-024, FR-025, SC-009)

- **Decision**:
  - Request, reminder and nudge emails are sent by tasks directly (`AcknowledgementRequestEmail`, `AcknowledgementReminderEmail`), not through `EmailsProcessor`, because they must ignore notification preferences. A `Notification` row with the new event types is created only when `user.subscribedToEventType(...)` allows it, and `EmailsProcessor` does not send a second email for those types. The "recorded on your behalf" and "cannot open the policy" notices use the normal notification pipeline.
  - **At most once**: `acknowledgement_deliveries` has a unique index on `(memberId, round, slot)` (slots `request`, `before`, `due`, `week-1`, `week-2`, …) and a partial unique index on `(memberId, sentOn)` for reminder and nudge kinds. A task first inserts the delivery row and sends only when the insert succeeded, after commit, so retries, overlapping workers and Nudge on the same day cannot send twice.
  - **Schedule**: an hourly `CronTask` selects open requests in enabled workspaces whose due date makes a slot current today and enqueues one `AcknowledgementReminderTask` per request, which pages through outstanding members. A daily `CloseExpiredAcknowledgementRequestsTask` closes requests 30 days after the due date.
  - **Dates**: the due date is a calendar date (`DATEONLY`). "Today", "overdue" and the one-per-day cap use UTC days, because a workspace has no time zone. A request is overdue from the day after its due date.
  - **beforeSend**: each template reloads the member and request and returns `false` when the person has confirmed, was removed, is suspended, has no address or no access, or when the request is not open, the round has moved on, or the feature is off.
  - The excerpt is the first 600 characters of `DocumentHelper.toPlainText`, not translated.
- **Alternatives considered**: Redis keys for the daily cap (rejected: not durable and not transactional with the send decision).

## R12. Concurrency (edge cases "same moment" and "just as the request closes")

- **Decision**:
  - Recording an acknowledgement runs in one transaction that locks the request row `FOR SHARE`, re-reads state and round, verifies the member, then inserts. The unique index `(requestId, round, requestDocumentId, userId)` with `ON CONFLICT DO NOTHING` makes a duplicate a no-op that returns the existing row.
  - Update, Ask everyone again, close and withdraw lock the request row `FOR NO KEY UPDATE` (`lock.of` the request model), which waits for in-flight confirmations and makes later ones see the new state. A confirmation is recorded in the round it was shown or refused with a conflict; the client then reloads.
- **Rationale**: Follows the repository rule for row locks on non-key updates and gives the exact guarantee in the spec.

## R13. In-person recording and the sign-in sheet (FR-026 to FR-031)

- **Decision**:
  - The ability requires an explicit `GroupUser` row with `GroupPermission.Admin` for the actor. `isGroupAdmin` is not used because it also accepts workspace admins, which the spec excludes.
  - Eligible people are: current audience members who are members of a group the actor manages, excluding the actor. For Everyone requests the rule is identical. The picker endpoint returns name and confirmed flag only.
  - Both recording routes require an interactive session (`AuthenticationType.APP`).
  - **CSV**: uploaded through `attachments.create` with a new private preset `AttachmentPreset.AcknowledgementSheet` (CSV content types, 1 MB, short expiry). `acknowledgements.import` checks that the attachment belongs to the actor and workspace, streams it through `@fast-csv/parse` while enforcing the byte and 2,000-row limits during reading, validates the header, and processes rows in one transaction. A sheet that is too large, unreadable or without an `email` column is rejected as a whole; otherwise each row gets a result (`recorded`, `unknown_email`, `not_in_audience`, `not_in_group`, `already_confirmed`, `invalid_date`, `duplicate`, `self`). Emails are matched case-insensitively within the workspace.
  - For a pack, the briefing is recorded against the covered documents the manager selects (default: the document the banner was opened from).
  - Stored device details are the recorder's, and `recordedById` marks them as such in the report.
- **Alternatives considered**: A background task for the sheet (rejected: 2,000 rows complete well within a request, and immediate per-row feedback is required).

## R14. Evidence export (FR-044 to FR-046, SC-010)

- **Decision**: Reuse `FileOperation` with a new `FileOperationFormat.AcknowledgementEvidence` and a nullable `acknowledgementRequestId` column. `FileOperationCreatedProcessor` dispatches `ExportAcknowledgementEvidenceTask` (extends `ExportTask`), which writes with `yazl`:
  - `acknowledgements.csv`: two header lines (policy title, last updated), then one row per audience member with name, email, status, acknowledged at, method, recorded by, typed name, version ID. Rows are streamed with `findAllInBatches`. Packs have one row per person and covered document.
  - `policy/current/<title>.html` (and `.md`): the policy at export time, when the document exists and the requester can read it.
  - `policy/versions/<versionId>.html` (and `.md`): each distinct version acknowledged in the round.
  - Device details are not written.
  - **Spreadsheet safety**: a new `server/utils/csv.ts` writer quotes every field and prefixes values starting with `=`, `+`, `-`, `@`, tab or carriage return with an apostrophe.
  - **Download**: `fileOperations.redirect` as today. The `read` policy gains a branch for evidence exports: workspace admins, or the person who requested the export while they still hold `readReport` on the request (the existing policy already re-checks access to the source of an export). Expiry and cleanup are inherited.
  - The "ready" email uses the existing export notification, as for other workspace exports.
- **Alternatives considered**: A separate download endpoint and storage path (rejected: duplicates expiry, cleanup, policy and UI).

## R15. Automation access (FR-051)

- **Decision**:
  - REST: `acknowledgementRequests.list`, `.info`, `.members`, `.eligible` and `.preview` map to the read scope (three entries added to `AuthenticationHelper.methodToScope`); the rest need write scope. `acknowledgements.create`, `.record` and `.import` require `AuthenticationType.APP`, so API keys, OAuth applications and MCP are refused whatever their scope.
  - MCP: `server/mcp/tools/acknowledgements.ts` registers `list_acknowledgement_requests` and `get_acknowledgement_request`, built on the same policies and presenters. There is no confirm tool.
- **Rationale**: "Exactly that user's visibility" follows from sharing the presenter code path.

## R16. Audit log (FR-052)

- **Decision**: Models use the existing event helpers with namespaces `acknowledgementRequests` and `acknowledgements`: `acknowledgementRequests.create`, `.update`, `.ask_again`, `.close` (data: `reason` = `manual`, `expired` or `document`; `actorId` null when automatic), `.withdraw`, `.export`, `acknowledgements.create` (data: `method`, `round`), `acknowledgements.record` (data: recorder, count). The names are added to the audit event list only, not to the activity events shown in document history, because `Event.data` is visible to API clients. Event data never contains tokens, typed names or email addresses.

## R17. Frontend structure

- **Decision**:
  - Models and stores: `AcknowledgementRequest` with `AcknowledgementRequestsStore` (summary, counts, own status; fetch deduplication with `KeyedCoalescedFetch`), `AcknowledgementMember` with `AcknowledgementMembersStore` (report rows, loaded only by owners).
  - Document scene: `AcknowledgementBanner` rendered with the existing notices; a Report panel beside History at `/doc/:slug/acknowledgements`; dialogs opened through the dialogs store from new document actions (`Request acknowledgement`, `Record in person`, `Export evidence`, `Ask everyone again`, `Close request`, `Withdraw request`).
  - Sidebar: a "To confirm" section listing the user's outstanding requests, hidden when empty or when the feature is off.
  - Settings: the workspace toggle (R2) and an admin page `Settings → Acknowledgements` listing every request in the workspace, including closed and withdrawn ones and those whose document no longer exists.
  - Abilities come from the policies serialised with each request, so the UI never decides visibility on its own.
  - The repository's rules for observers apply: narrow computed values for per-row checks, stable props for list rows, `useLocationSelector` in the sidebar section.

## R18. Performance and scale

- **Decision**: Audience limit 10,000 enforced when resolving the selection and on every change. Audience rows are inserted with `bulkCreate` in batches inside the creating transaction; emails are fanned out by a task scheduled from `afterCommit` with non-fatal scheduling. Counts are computed by one aggregate query over indexed columns per request and are not cached. Report and To confirm lists are paginated. Export streams.
- **Indexes**: listed per table in [data-model.md](./data-model.md).

## Open points carried forward

None block planning. Two are worth confirming with the PRD author during `/speckit-clarify` or review:

1. UTC as the day boundary for due dates and the one-reminder-per-day cap (R11).
2. In-app confirmation records the persisted text at the moment of recording, without a hash check, unlike the email page (R6).
