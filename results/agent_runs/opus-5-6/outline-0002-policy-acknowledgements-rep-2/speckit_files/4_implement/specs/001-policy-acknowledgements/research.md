# Phase 0 Research: Policy Acknowledgements

Every unknown in the plan's Technical Context is resolved here. Findings come from reading this checkout (commit `a172a1775`). Nobody was available to answer questions, so choices that product may want to revisit are marked **Confirm**.

## R1. Which version did the person see?

**Decision**: Keep evidence in a new table, `acknowledgement_versions`, with one row per round, document and content hash. Do not point at `revisions`. A confirmation must match a row in its own round.

- *In the app*: the client sends the title and ProseMirror JSON it is displaying. The server canonicalizes it, hashes it, and looks for the same hash in the current persisted document or in the round's versions. The submitted content is only used for matching and is never stored.
- *Email, API and MCP*: the server issues a `versionId` when it hands out the text. The caller sends that id back.
- *Capture points*: round start, each `revisions.create` for a covered document, each time text is issued to email, API or MCP, and each confirmation or in-person recording.
- No match returns `409 policy_version_changed`. The collaboration service persists after a 3 s debounce, 10 s at most (`server/services/collaboration.ts:47`), so a connected client retries for up to 12 s before it asks the person to review the current text.

**Canonical form**: remove `comment` marks, rebuild fragments with `Fragment.fromArray` so text split by a removed mark is joined, serialize with sorted keys, then SHA-256 over title and content.

**Rationale**:
- Revisions are debounced and lag behind the live text, `Revision.clearData` blanks them, and they cascade away with the document.
- Scoping a version to a round makes "was current at some point in the current round" (FR-018) a simple existence check.
- Hashing on the server avoids client/server drift and `crypto.subtle`, which is missing on plain-HTTP self-hosted installs. The API body limit is 5 MB, and collaborative state is capped at 1.5 MB.

**Alternatives considered**:
- `revisionId` on the confirmation: cannot name unsaved text and does not survive deletion.
- `document.revisionCount` from the client: text arrives over Yjs and the count over another socket, so they can disagree and produce false evidence.
- Storing whatever the client sends: the evidence could be forged.

**Known limit**: a stale app page showing text that was persisted between two capture points is asked to review the current text. This fails safe.

## R2. Keeping evidence for seven years

**Decision**:
- Evidence tables store `documentId` as a plain UUID without a foreign key, plus a title snapshot. People are stored with a nullable user reference plus name and email snapshots.
- Only `teamId` cascades. `teamPermanentDeleter` deletes requests explicitly, before attachments.
- Images are retained by reference in `acknowledgement_version_attachments`. `Attachment` deletion is blocked while a reference exists.
- `CleanupAcknowledgementsTask` (daily) purges requests seven years after `closedAt` or `withdrawnAt`, and then any retained attachments that nothing else uses.

**Rationale**: Documents are purged after 30 days and foreign keys cascade to revisions and file operations. `User.removeIdentifyingInfo` erases name and email. `attachments.documentId` has no foreign key, so rows survive, but `documentPermanentDeleter` schedules `DeleteAttachmentTask`. The `Attachment` `BeforeDestroy` hook deletes the stored file *before* the row, so the retention check must run at the start of that hook; a foreign key alone would lose the file.

**Alternatives considered**: copying every image per version (storage cost, and a second copy to protect); blocking permanent deletion (contradicts the spec); keeping evidence in `events` (removed after a year).

## R3. Who can open a document, for 10,000 people

**Decision**: Add `server/models/helpers/DocumentAccessHelper.ts`, which returns the readable user ids for a document from a candidate query, using set-based SQL. A parity test compares it with `can(user, "read", document)` over roles, private, public and personal collections, and direct, group and inherited memberships.

**Rationale**: `canUserAccessDocument` runs several queries per person. The dialog count, report, sync and SC-009 all need the bulk form. `Needs access` is computed live from this helper rather than stored, because access changes through many paths.

**Alternatives considered**: `Document.membershipUserIds` (ignores collection access); a stored flag (goes stale).

Single-person paths (confirm, email page, email `beforeSend`) keep using the policy itself.

## R4. Granting access without widening it

**Decision**: A grant is a normal `UserMembership` with `Read` permission and a new column `isAcknowledgementGrant`. A row in `acknowledgement_grants` ties it to a request. Such memberships never cascade to nested documents.

These existing paths must respect the flag, or FR-011 is violated:

| Path | Change |
|---|---|
| `UserMembership.createSourcedMemberships` | skip flagged rows |
| `UserMembership.copy`, called by `Document.publish` for new children and by `ImportsProcessor` | exclude flagged rows |
| `UserMembership.findRootMembershipsForDocument` | exclude when used to inherit |
| `DocumentMovedProcessor` (own memberships are cascaded again) | exclude flagged rows |
| `documents.add_user` and `Document.grantOwnerAccess` on an existing row | clear the flag, then cascade as a normal share |
| `documents.remove_user` | mark the grant revoked, so sync does not add it back |

**Authority**: `can(authority, "manageUsers", document)`, the same check as `documents.add_user`, per document, evaluated when the grant is written. The authority is `audienceSetById`.

**Removal**: delete the membership only if the flag is still set and no other request holds a grant on it. Destroy rows one by one with context, as AGENTS.md requires for deletions that drive collaboration access.

**Alternatives considered**: a separate access table consulted by policies (touches every read path and is not visible in the sharing panel); granting through a hidden group (cascades, and appears in group lists).

## R5. The email link

**Decision**: `GET /acknowledge?token=…` renders a plain server page. `POST /acknowledge` records. The token is `<memberId>.<HMAC-SHA256>` over a purpose string, the member id and the round id, keyed by `SECRET_KEY`. Member rows are per round, so a new round invalidates old links.

- **Server-rendered, no JavaScript**: the SPA shell injects workspace analytics scripts, which would see the token in the URL. A native form also works on old phones. The page is React rendered to static markup, with strings translated through i18next like emails.
- **Query parameter, not path**: `RateLimiter` registers one limiter per path, so a token in the path would defeat it and grow the map without bound. `server/logging/sanitize.ts` already filters parameters named `token`.
- **Derived, not stored**: reminders must repeat the link while earlier emails keep working. A stored hash could not be re-sent, and a stored plain token would leak with the database.
- **GET never writes evidence**. It may add an `acknowledgement_versions` row, which is not a confirmation. The existing `redirectOnClient(…, "POST")` pattern is not used because it submits itself.
- **The token never enters email props**. `BaseEmail.send` and the worker both log props, and Redis stores them. The template derives the link in `beforeSend`. The development mailer prints the body, so its text is passed through URL filtering first.
- **Headers**: `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer` (already global) and the global CSP.
- **Rate limits**: per token, plus per IP for *invalid* tokens only. A plain per-IP limit would lock out a hospital or store behind one address.
- **CSRF**: the token is the only authority and no session is used, so there is no ambient credential to abuse.
- **Routing**: registered before the `shares` router, whose catch-all would otherwise answer on custom share domains.

**Public sharing off (FR-027)**: if the workspace or the collection of any outstanding covered document disallows sharing, the page shows no names and no text, only a link to open the document in the app. Confirming there uses the normal banner. The token is not carried through sign-in.

**Alternatives considered**: a stored random token; JWT (long URL, no benefit); reusing `/s/:shareId` (would create a public share).

## R6. Concurrency

**Decision**:
- One open request per document: partial unique index on `documentId` where `closedAt` and `withdrawnAt` are null. A violation becomes a readable validation error. A request that is past `closesAt` but not yet swept is closed in the same transaction as the new start.
- One confirmation: unique `(roundId, userId, documentId)` with `INSERT … ON CONFLICT DO NOTHING`, then read the existing row.
- Confirming takes `LOCK.SHARE` on the request row. Management actions take `LOCK.NO_KEY_UPDATE`. Confirmations run in parallel, but none can commit into a round that has just ended.
- Open, paused and closing states are derived from timestamps and the document at read time, so a late cron run never accepts a confirmation it should refuse.

**Alternatives considered**: Redis `MutexLock` (AGENTS.md prefers database locks for database work); a stored `paused` state (must be synchronized from many document events).

## R7. Audience and rounds

**Decision**: Store the *selection* (`acknowledgement_audiences`) separately from the *people* (`acknowledgement_members`). Members are per round. One idempotent function resolves the selection and applies the difference.

- Events `groups.add_user`, `groups.remove_user`, `users.create`, `users.invite`, `users.activate`, `users.promote` and `users.demote` sync one person. `groups.delete` syncs whole requests.
- An hourly sweep syncs every open request, which repairs lost events.
- Suspended and deleted people are left in place and shown as "Left the workspace". `UserDeletedProcessor` removes their group rows, so the sync must not treat that as leaving a group.
- Leaving the audience deletes the current row if the person never confirmed in any round. Otherwise the row gets `removedAt`: they are not asked or counted, and their confirmations stay in the report.

**Rationale**: Per-round members are needed to export an earlier round correctly (FR-046) and give each round its own link.

**Alternatives considered**: resolving the audience live from groups (history would be lost); a single member row for all rounds (cannot say who was asked in round 1).

## R8. Reminders and email delivery

**Decision**: An hourly `AcknowledgementSweepTask` closes expired requests, syncs audiences, and schedules missing first emails and due reminders. `acknowledgement_deliveries` records each send before it is queued.

- Unique `(roundId, userId)` for first emails. Unique `(requestId, userId, scheduledOn)` for reminders and nudges, where `scheduledOn` is the date in the request's time zone. One index therefore covers "one per day, nudges included" and "never the same one twice".
- A reminder is only eligible on its own date (due − 3, due, due + 7n). A missed date is skipped, which covers short due dates, pauses and the feature being off.
- Sends before 09:00 in the request's time zone are delayed to 09:00. No hour is *required*, because some installations only run the daily cron.
- The template's `beforeSend` reloads everything and returns `false` if the person confirmed, left, was suspended or lost access, or if the round, request or feature is no longer active (SC-007).
- Emails are sent directly rather than through `Notification`. FR-039 makes them independent of preferences, and `BaseEmail` suppresses emails whose notification was viewed. In-app notifications are separate and respect preferences.

**Chat notifications**: `NotificationChannelType.Chat` exists but nothing in this repository delivers it. The new notification types use the same settings, so any such delivery respects them. No Slack work is planned.

**Alternatives considered**: one delayed Bull job per reminder (hard to change with the due date, lost if Redis is flushed); a `lastRemindedAt` column (racy).

## R9. Privacy in every channel

| Channel | Finding | Decision |
|---|---|---|
| Events API | Non-admins only get `EventHelper.ACTIVITY_EVENTS` | Add names to `AUDIT_EVENTS` only |
| Websockets | Document channels reach every reader | Emit only `{requestId, confirmed, total}`, on a throttled task (2 s buckets) from an event with no actor or user. Personal state goes to `user-<id>` |
| Webhooks | `WebhookProcessor` matches `*`; only admins manage them | Deliver request lifecycle with basic details. For confirmations, send totals and no person |
| API and MCP | Presenters are shared | One presenter with explicit levels: reader, manager, admin |
| Group managers | Cannot see who confirmed | Recording returns one accepted number and does not mention who had already confirmed |
| Exports | `fileOperation` policy lets any admin read any export, and a row without document or collection counts as a *workspace* export | Add an explicit evidence branch (R10) |

Granted access is visible to people who can see the sharing panel. That is required by FR-011 and shows access, not status.

A reader can still watch the progress number change while a colleague is confirming. This is inherent in showing progress to readers.

## R10. Evidence export

**Decision**: `ExportEvidenceTask` extends `ExportTask`, with a new `FileOperationFormat.Evidence` and a nullable `file_operations.acknowledgementRequestId`.

- `documentId` stays null on the file operation, because that foreign key cascades on permanent deletion. Personal-collection and webhook checks that rely on `documentId` read it from the request.
- **Download policy**: the requester while they may still read the report, or an admin who can open every live document whose text is included. Text of deleted documents is open to admins (FR-048).
- The completion email is always sent, unlike other exports, because FR-046 requires it.
- Copies are self-contained HTML with images inlined. This repository has the `PDF` enum value but no PDF renderer, so it is an "edition without PDF export". Rendering sits behind one function that a PDF-capable edition can replace.
- CSV uses `CSVHelper`. Its formula check only looks at the first character, so values are trimmed first; a leading tab or line break would otherwise hide a formula.
- Rows and versions are read in batches and streamed through `ZipHelper.toTmpFile`.

**Confirm**: an admin who cannot open a live document gets the report without its text, as the spec says. After deletion, the spec lets admins export the confirmed text, including for documents that were in a personal collection.

## R11. Plan, rollout and setting

**Decision**:
- `PlanFeature.Acknowledgements`. Business and Enterprise include every feature automatically. Add it to `Plan.Community`, which is the plan self-hosted teams have here.
- `TeamPreference.Acknowledgements`, default `true`, edited in Settings → Security (admin only).
- `ACKNOWLEDGEMENTS_ROLLOUT` (0–100, default 100) compares a stable hash of the team id, and `ACKNOWLEDGEMENTS_TEAM_IDS` always enables listed design partners. No feature-flag system exists in the repository.
- `isAcknowledgementsEnabled(team)` combines all three. When false, reads by entitled people still work and every write except export is refused.

**Confirm**: `Plan.Community` is also the default plan in this codebase. If the hosted product uses it for free workspaces, the hosted override must exclude this feature. `Plan.Standard` and `Plan.Legacy` do not get it.

## R12. In-person sheet

**Decision**: Parse the CSV inside the upload request with the existing `multipart` middleware and `@fast-csv/parse`. Limits are 1 MB and 2,000 rows, enforced while reading.

**Rationale**: The file only exists as a request temp file, which `cleanupMultipartFiles` removes. FR-033 is met without creating an attachment, which any workspace member could open.

**Group managers**: use `GroupUser.permission = Admin` (labelled *Manager*) directly. The existing `isGroupAdmin` helper also passes workspace admins, whom the spec excludes.

## R13. API naming

**Decision**: Two namespaces, `acknowledgementRequests.*` and `acknowledgements.*`.

`AuthenticationHelper.methodToScope` treats the method name `export` as read scope, and `verifyCSRFToken` skips read-scope methods. The evidence export is therefore named `export_evidence`, so that it needs write scope and a CSRF token. Reads use `list` and `info`.

## R14. Screens

**Decision**:
- Banner in the document scene next to `Notices`. It is never rendered in the `Shared` scene.
- "Report tab" is a document sub-route, `/doc/:slug/acknowledgements`. The right sidebar is too narrow for eleven columns.
- "To confirm" is a sidebar link with a count and a scene at `/to-confirm`.
- Workspace list at Settings → Acknowledgements, which reuses the report for archived and deleted documents.

## R15. Performance

- **Start with 10,000 people (SC-009)**: the request, round, versions and members are written in one transaction with `INSERT … SELECT`. Access grants and first emails run in background batches, each batch rechecking authority. A person is emailed only once they can open the document.
- **First emails within 1 hour**: 10,000 per hour is about 3 per second. The excerpt is plain text cut to 600 characters, computed once per version.
- **Email page**: rendered policy HTML is cached in `Redis.ephemeralClient` by version id. Attachment URLs are signed per request.
- **Progress (SC-008)**: one aggregate query per broadcast over indexed columns.

## R16. Measuring success (FR-058)

**Decision**: All five measures can be computed from the new tables (`acknowledgement_requests`, `acknowledgement_rounds`, `acknowledgements`, `acknowledgement_deliveries`) and `file_operations`. `Metrics.increment` counters are added for starts, confirmations by method, reminders and exports, without user or document ids.
