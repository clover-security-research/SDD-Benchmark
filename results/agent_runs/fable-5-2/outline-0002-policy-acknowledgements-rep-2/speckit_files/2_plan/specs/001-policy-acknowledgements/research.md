# Phase 0 Research: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-21

Nobody was available to answer questions during planning. Every open point was decided here, with the reasoning, so that a reviewer can overrule it. Decisions marked **Review** change or narrow something a reader of the spec might expect and deserve a second look.

Findings about the existing code were checked against this checkout (commit `a172a1775`). File references are project-relative.

## Summary of unknowns

| # | Unknown from Technical Context | Resolved in |
|---|---|---|
| 1 | Where the feature lives (core or plugin) | R1 |
| 2 | Which existing ability means "allowed to share the document" (spec D4) | R3 |
| 3 | How the personal Acknowledge link is built (spec D3 leaves it to planning) | R4, R5 |
| 4 | How "the exact version presented" is captured and retained | R6, R7 |
| 5 | How `policy.pdf` is produced when this edition has no PDF renderer | R17 |
| 6 | How evidence exports stay private to the person who started them | R16 |
| 7 | How live updates stay counts-only for non-owners | R12 |
| 8 | How plan, workspace and installation switches map to existing mechanisms | R18 |
| 9 | Scale: 10,000 audience members, 5 second progress, 10 minute export | R8, R10, R12, R16, R19 |

No `NEEDS CLARIFICATION` items remain.

---

## R1. Placement: core, not a plugin

**Decision**: Build in the core `server/`, `app/` and `shared/` trees, following the existing model, policy, presenter, route, processor, task, email, store and scene layout.

**Rationale**: The feature needs new authorization policies, a banner and tab inside the document scene, new websocket events in `server/queues/processors/WebsocketsProcessor.ts`, new MCP tools in `server/mcp/tools/`, and changes to `UserMembership` and `FileOperation` policies. The plugin hooks in `server/utils/PluginManager.ts` (API, Processor, Task, EmailTemplate and a few providers) do not cover policies, websocket fan-out, MCP tools or document UI.

**Alternatives considered**: A `plugins/acknowledgements` plugin. Rejected because more than half of the work would still have to be in core, and splitting authorization across two places makes the privacy rules (FR-041) harder to audit.

## R2. Naming

**Decision**: Use the spec's spelling "acknowledgement" throughout. Models: `AcknowledgementRequest`, `AcknowledgementRound`, `AcknowledgementDocument`, `AcknowledgementMember`, `AcknowledgementResponse`, `AcknowledgementVersion`. API namespace: `acknowledgementRequests.*`. Event namespace: `acknowledgementRequests`.

**Rationale**: UI strings are US English under the repository rules, and "acknowledgement" is the product name given in the PRD and spec. Identifiers follow the product name so that search finds everything. UI copy uses the labels given in the spec (**Request acknowledgement**, **I’ve read and understood**, **To confirm**, **Report**, **Record in person**, **Ask everyone again**, **Export evidence**).

## R3. "Allowed to share" is the existing `manageUsers` ability

**Decision**:

- Starting and managing a request requires `update` on the document (the spec's "policy owner").
- Giving audience members access requires `manageUsers` on that document, checked per covered document. This is the ability `documents.add_user` already checks (`server/routes/api/documents/documents.ts`).
- Access is given as a `UserMembership` row with `permission: DocumentPermission.Read`, `createdById` set to the requester, and a new nullable column `acknowledgementRequestId` that marks the row as created by a request.
- A person "can open" a document when the existing `read` policy passes for them. No parallel access rule is introduced.

**Rationale**: In `server/policies/document.ts`, `share` controls public share links and `manageUsers` controls adding people. FR-008 to FR-013 are about adding people. Reusing `UserMembership` means the grant appears in the existing sharing panel, is attributed to its creator, and can be removed there with no new UI (FR-011). The marker column lets withdrawal and audience removal delete only rows the request created (FR-012).

**Details**:

- If someone changes a request-created membership through the normal sharing routes (for example upgrades it to edit), the marker is cleared in the same write. From then on it is an ordinary share and the request no longer removes it.
- Grants are per person, not per group, even when the audience names a group. A group-level grant would give access to people who join the group after the request closes, and could not be removed for one person who leaves the audience.
- Grants are only written for people who cannot already read the document, so an "Everyone" audience in an open collection writes no rows.
- When the requester lacks `manageUsers` on a covered document, no rows are written for it. The create and update endpoints take `accessMode`: `grant` (default, fails with a clear error if any covered document cannot be shared and some audience members cannot read it), or `existingOnly` (the audience is limited to people who can already read every covered document). This is the owner's choice required by FR-009.

**Alternatives considered**: (a) Use `share`. Wrong ability, it governs public links. (b) A separate "acknowledgement viewer" access path in the document `read` policy. Rejected: it creates access that is invisible in the sharing panel, which is what FR-011 forbids. (c) `GroupMembership` grants. Rejected for the reasons above.

## R4. Personal link token

**Decision**:

- Each audience member row gets a random 32-byte `linkNonce`, generated with `crypto.randomBytes` when the row is created. It is never serialized by any presenter, never logged and never written to an event.
- The token in the email is `base64url(HMAC-SHA256(key, "ack-link:v1:" + linkNonce))`, where `key` is derived from `env.SECRET_KEY` with a fixed label (HKDF, SHA-256, info `acknowledgement-link`).
- The row also stores `linkTokenHash = sha256(token)` with a unique index. A request finds the row by hashing the presented token and looking it up. No identifier is taken from the URL.
- The URL is `<team url>/acknowledge/<token>`. Nothing else is in the URL: no request id, no user id, no round.
- The token is stable for the life of the audience member row, so links in older emails keep working across rounds (spec edge case) and reminders can be rebuilt without storing the token in the clear.

**Rationale**: The PRD's design (hash of a row id and the server secret, like `Notification.pixelToken`) is derivable by anyone who learns the row id, and the row id is visible to owners in the report. Here the input is a secret random value, so the token cannot be derived from any identifier shown elsewhere (FR-021). A database dump alone does not yield working links, because the HMAC key is not in the database. Lookup by hash means the server does the same work for a well-formed wrong token as for an unknown one, and there is nothing to compare character by character.

**Uniform response (FR-021, scenario 8)**: Missing, malformed, unknown and altered tokens all return the same page, status code and headers. See R5 for the two kinds of page.

**Alternatives considered**: (a) Store a random token with the `@Encrypted` decorator (`server/models/decorators/Encrypted.ts`). Workable, but needs decrypt on every email build and does not give a lookup key without a second hash column anyway. (b) A new token per email. Rejected: old emails must keep working across rounds. (c) A signed JWT containing ids. Rejected: it carries identifiers in the link and is long.

## R5. Acknowledge page: server-rendered, two-step, no session

**Decision**:

- `GET /acknowledge/:token` is a server-rendered HTML page (React `renderToString`, no application bundle, no API calls from the page). It never writes a response.
- `POST /acknowledge/:token` with a form body records the confirmation. The form carries the covered document id, the presented version id (R6) and the typed name when required.
- The route lives in a new `server/routes/acknowledge.ts`, mounted before the catch-all in `server/routes/app.ts`, on the team's own host.
- Response headers on both methods: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`, a strict `Content-Security-Policy` with no script sources and `form-action 'self'`, and `X-Frame-Options: DENY`. No cookie is read or set.
- Rate limiting (FR-025): the existing `rateLimiter` middleware per IP on both methods (`TwentyFivePerMinute` for GET, `TenPerMinute` for POST), plus a per-token counter in `Redis.ephemeralClient` (30 attempts per hour) for known tokens.

**Page states**:

| State | Shown | Policy text shown |
|---|---|---|
| Unknown, malformed or missing token | "This link is not active." | No |
| Known token but: request closed or withdrawn, feature off, addressee suspended, deleted, removed from the audience, or unable to read the document | The identical "This link is not active." page | No |
| Active, outstanding | Addressee's name, who asked, message, due date, full text, typed-name field when required, one confirm button. Packs: list of covered documents with status, one document's text at a time. | Yes |
| Active, already confirmed in the current round | "Thanks, Ana. Your acknowledgement was recorded." with the date and the text of the version confirmed | Yes |

The first two rows return byte-identical bodies, the same status (`200`) and the same headers, so the page does not reveal whether a link, request or person exists (FR-021, FR-023).

**Rationale**: Mail scanners and link previews issue GET requests and do not submit forms, so a GET that never writes satisfies FR-022 and SC-004. A server-rendered page with no scripts cannot be used to reach other documents, comments or people (FR-024), and works on any phone. Not loading the SPA also means no bootstrap data about the workspace is sent to an unauthenticated visitor.

**Rendering the text**: `DocumentHelper.toHTML` from the stored version snapshot (R6). Images that are attachments are rewritten to short-lived signed URLs (`signedUrls` option already supported by `toHTML`), limited to attachments referenced by that snapshot. Embeds and mentions render as plain links or text. Mention names inside the policy text are part of the text and are shown as written.

**CSRF**: `server/middlewares/csrf.ts` only protects cookie-authenticated requests. This route uses no cookie, and the unguessable token in the path is the credential, so a cross-site form post cannot be built without already knowing the token.

**Alternatives considered**: (a) Record on GET with a `follow=true` client redirect, as `notifications.unsubscribe` does. Rejected: scanners that execute redirects would record acknowledgements, and the spec requires a visible name and text before confirming. (b) An SPA route. Rejected for the reasons above.

## R6. Capturing the exact version presented

**Finding**: `revisions` rows are created on a debounce and are deleted when their document is permanently deleted (`server/commands/documentPermanentDeleter.ts` notes that the delete cascades into revisions). A response that only points at a revision would lose its text, and the latest revision is often not the text on screen.

**Decision**: A dedicated snapshot table, `acknowledgement_versions`.

- A snapshot holds the title, the ProseMirror JSON `content`, the Markdown `text`, a `contentHash` (SHA-256 over the title and a canonical JSON serialization of the content), the document id, and the id of the latest revision at that moment when one exists (informational only).
- Snapshots are found or created by `(documentId, contentHash)`, so identical text is stored once however many people confirm it.
- **Presenting issues the version.** Whenever the server presents a covered document for confirmation to an outstanding audience member, it returns a `versionId`: in `acknowledgementRequests.info` (app banner and API), in the MCP read tool, and in the Acknowledge page form.
- **Confirming names the version.** Every confirm call carries `versionId`. The server recomputes the document's current hash inside the transaction. If it matches the snapshot, the response is recorded against that snapshot. If the document has changed, the confirmation is refused with a specific error (`409`, code `version_changed`) and the caller is given the new version to present. The app refreshes the banner silently when it receives a `documents.update` event, so in practice the refusal is only seen in a race.
- In-person responses snapshot the document at the time of recording (spec assumption "In-person version").
- Snapshots that no response refers to are removed when their request closes. Snapshots referenced by a response are never removed by the product.

**Rationale**: This gives each response a precise, retained answer to "which text" (FR-016, FR-046, FR-048, SC-005) without trusting a hash computed in the browser and without storing a copy per response. Refusing a stale confirm is stricter than accepting it, and is the only option that keeps the record true: the reader either saw the newer text live and should confirm that, or did not and should read it.

**Review**: Refusing a confirmation when the text changed between display and button press adds a rare extra step. The alternative (record against whatever is current) would occasionally attribute to a person a text they did not have in front of them.

**Limitation**: A snapshot preserves the text and structure. Binary attachments referenced by the text (images, files) are not copied and can disappear when the document is permanently deleted. FR-048 speaks of the text. Recorded as a known limit in [plan.md](./plan.md).

**Alternatives considered**: (a) Reference a `Revision` and exempt referenced revisions from cascade. Rejected: revision timing does not match what is presented, and it would change cascade behaviour for a core table. (b) Copy the text into each response. Rejected: 10,000 copies of the same policy.

## R7. Immutability and seven-year retention

**Decision**:

- `acknowledgement_responses` has no `updatedAt` and no `deletedAt`. The model rejects updates and destroys in `BeforeUpdate`, `BeforeDestroy`, `BeforeBulkUpdate` and `BeforeBulkDestroy` hooks.
- A database trigger created in the migration raises on any `UPDATE` of `acknowledgement_responses` and `acknowledgement_versions`.
- Foreign keys from responses to their request, round, audience member and version are `ON DELETE RESTRICT`. The foreign keys to `documents` and `users` are deliberately absent on responses and versions (plain UUID columns with indexes), so permanently deleting a document or a user row can never cascade into evidence or be blocked by it.
- No route, command or MCP tool updates or deletes a response. There is no "undo".
- The response stores `userName` and `userEmail` as they were when it was recorded, and `recordedByName` for in-person responses. The audience member row stores the same pair as of when the person joined the audience, refreshed until they respond.
- Requests with at least one response are never hard-deleted. Withdrawal sets `state = withdrawn` (FR-049).
- Workspace deletion (`server/commands/teamPermanentDeleter.ts`) is the only path that removes responses. It deletes the six tables with raw statements in dependency order, bypassing the model guards. The trigger blocks `UPDATE` only, so it does not stand in the way. The spec's assumptions state that deleting the workspace removes its records.
- Nothing in this release deletes responses after seven years (spec assumption).

**Rationale**: Three layers (no API, model guard, database trigger) so that a future code change or a stray bulk statement cannot quietly alter evidence (FR-047, SC-006). The audit log cannot be the evidence store because `CleanupOldEventsTask` deletes events after 365 days.

**Alternatives considered**: Soft delete with `ParanoidModel`. Rejected: soft delete is still a mutation and invites a restore/delete API.

## R8. Uniqueness and concurrency

**Decision**:

- One response per person, round and covered document: unique index on `(requestId, roundNumber, userId, documentId)`. Confirm uses insert with `ON CONFLICT DO NOTHING`, then reads the existing row, so simultaneous attempts yield exactly one row and both callers get the same response back (FR-017).
- One open request per covered document: `acknowledgement_documents` has a boolean `active` and a partial unique index on `(documentId) WHERE active`. `active` is true while the request is open and the document is in the covered set. The database refuses a second open request on the same document, including through a pack (FR-002).
- Ask everyone again: the endpoint takes the caller's `expectedRound`. The request row is locked (`LOCK.NO_KEY_UPDATE`, `lock.of` the request model), and the round is advanced only if the current round equals `expectedRound`. A second press returns the already-started round (edge case "pressed twice").
- Audience membership: unique index on `(requestId, userId)`, so a person named directly and through two groups has one row (edge case). How they came to be included is kept in a `sources` JSONB array on the row.
- All multi-table writes run in one transaction. Email and websocket work is scheduled from `afterCommit` with non-fatal scheduling, per the repository rules.

## R9. Audience resolution and following sources

**Decision**:

- The audience definition is stored on the request as three fields: `audienceUserIds`, `audienceGroupIds`, `audienceEveryone`.
- Resolution produces the set of active (not suspended, not deleted) users in the workspace, including viewers and guests for Everyone (FR-003). Invited users who have never signed in are included, because the email is how they are reached.
- A preview endpoint (`acknowledgementRequests.audience_preview`) returns the two live counts for the dialog (FR-004): resolved audience size, and how many of them cannot currently read each covered document, together with whether the caller may share each document. It returns counts only, never the list of people.
- Limits are enforced in the command, not only in the dialog: more than 10,000 resolved members or zero members rejects the request (FR-005).
- Creation writes the request and its first round synchronously, then a task (`AcknowledgementAudienceSyncTask`) writes audience rows, grants and first emails in batches of 500. The dialog shows the request as "Sending" until the task finishes. The task is idempotent, keyed on the unique audience index.
- A processor (`AcknowledgementAudienceProcessor`) reacts to existing events and reconciles the audience of open requests:

| Event | Effect |
|---|---|
| `groups.add_user` | Add the person to open requests whose audience includes the group. First email, grant under R3. |
| `groups.remove_user`, `groups.delete` | Remove the source from the person's row. If no source remains and they have no response in any round, delete the row and the grant. If they have responded, keep the row. |
| `users.create`, `users.invite_accepted` | Add the person to open requests with `audienceEveryone`. |
| `users.suspend`, `users.delete` | No row change. The person shows as Left the workspace and receives nothing (R10). |
| `documents.archive`, `documents.delete` | Close the request if this is its own document. For a nested document of a pack, mark it inactive (stops being required, keeps responses). |
| `documents.move` | Nested document moved out of a pack: mark inactive. Moved in: picked up at the next round (FR-038, story 7 scenario 5). |

- Grants made on behalf of the requester at a later time (someone joins a group next week) are made only if the request's `createdBy` user still has `manageUsers` on the document at that time. Otherwise the person is added to the audience without a grant and shows as outstanding with no access, which the report flags. This keeps FR-013 true after the requester's own rights change.

**Rationale**: Reusing the event stream keeps group and user routes untouched. Re-checking the requester's rights at grant time prevents a request from acting as a standing delegation of sharing power.

## R10. Emails, reminders and the one-per-day limit

**Decision**:

- Two templates in `server/emails/templates/`: `AcknowledgementRequestEmail` (first email and reminders, with a `kind` prop) and `AcknowledgementRecordedEmail` (tells a person that someone recorded an acknowledgement for them, FR-037). A third, `AcknowledgementExportEmail`, carries the export link (R16).
- Request and reminder emails are sent regardless of notification settings (FR-030). They are transactional messages about a compliance obligation, so they carry no unsubscribe link, and the footer says why the person received it and that the Acknowledge link is personal and records an acknowledgement in their name (FR-026).
- Each template's `beforeSend` reloads the audience member, request, user and team and returns `false` unless: the installation switch, plan and workspace setting are on; the request is open; the person is active; the person is outstanding in the current round; and the person can read the document. This is where FR-023 and FR-030 are enforced, so a queued email cannot go out after the request closes or the person confirms.
- The excerpt (FR-020) is the first 600 characters of `DocumentHelper.toPlainText`, cut at a word boundary. It is built inside `beforeSend` after the read check, so a person who cannot open the document never receives its text. It is not translated (spec assumption).
- The one-per-day limit (FR-028) is a column on the audience member row, `lastEmailedOn` (a date), claimed with a conditional update (`WHERE lastEmailedOn IS DISTINCT FROM :today`) before the email is scheduled. Reminders, nudges and re-sent first emails all go through the same claim. "Day" is the UTC calendar day.
- Reminder slots are computed, not stored as jobs: `due - 3 days`, `due`, then `due + 7n days`. An hourly `CronTask` (`AcknowledgementReminderTask`) selects open requests with a slot that fell in the last 24 hours and has not been handled (`lastReminderSlot` on the request), and fans out to outstanding members in batches. A slot older than 24 hours is skipped, never sent late (edge case "slots that fall while the feature is off").
- Nudge (FR-029) schedules the reminder email for every outstanding member through the same daily claim.
- A new round clears `lastEmailedOn` for the audience, so that the first email of the new round is not blocked by a reminder sent earlier that day. **Review**: this is the one case where a person can get two acknowledgement emails for one request on the same day, and only if an owner asks everyone again on a day a reminder already went out. The spec requires both "the first email is sent again" (FR-038) and "one per day" (FR-028). The first email of a round is treated as the stronger requirement. To keep SC-010 literally true instead, change this to "send the next morning".
- Delivery failures are logged by the existing email pipeline and do not change the person's status (edge case).

## R11. In-app and chat notifications

**Decision**: Add two `NotificationEventType` values: `acknowledgementRequests.create` (a new request or a new round for you) and `acknowledgementRequests.record_in_person` (someone recorded an acknowledgement for you). They create `Notification` rows through the existing pipeline, default to enabled, and follow the person's settings for the app and chat channels (FR-031). The email channel for these two types is handled by R10 and is not controlled by the setting. The notification settings screen shows them with the email toggle disabled and a one-line explanation.

**Rationale**: Reuses the inbox, the Slack and Discord chat delivery, and `NotificationsRevokeProcessor` when access is lost.

## R12. Privacy where data is served, including live updates

**Decision**:

- Policy abilities on `AcknowledgementRequest` (`server/policies/acknowledgementRequest.ts`):

| Ability | Who |
|---|---|
| `read` | Anyone who can `read` a covered document of a request that is not withdrawn, plus those with `readReport`. |
| `readReport` | Anyone who can `update` the request's document (owners), or a workspace admin. For withdrawn requests, workspace admins only. |
| `update`, `nudge`, `askAgain`, `recordAny` | Owners, and only while the feature is on and the request is open. |
| `close`, `withdraw` | Owners or workspace admins. |
| `export` | Owners who can also `read` the document. Admins without document access cannot export (FR-044). |
| `confirm` | The audience member themselves, active, able to `read` the covered document, request open, feature on. |
| `recordInPerson` | A user with `GroupPermission.Admin` in at least one group that has current members in the audience, who can `read` the document. The per-person check is in the command (R13). |

- Two presenters. `presentAcknowledgementRequest(request, { viewer })` returns basic details, progress counts and the viewer's own status and responses, and nothing about anyone else. `presentAcknowledgementReportRow` returns a person's row and is only called from routes that have passed `readReport`, or `recordInPerson` filtered to the manager's own group members.
- There is no route that returns responses without one of those two checks. The document presenter, the events API and search are not extended with acknowledgement data.
- **Live updates** (FR-042): one websocket event, `acknowledgementRequests.progress`, with `{ id, documentId, roundNumber, counts }` and nothing else. It is sent to the document's existing channels (`getDocumentEventChannels`). A second event, `acknowledgementRequests.update`, goes only to `user-<id>` of the person whose own status changed, carrying their own status. Owners and admins with the Report open refetch the changed rows over the authorized API when a progress event arrives. No websocket message ever contains another person's response, so there is no per-socket filtering to get wrong.
- Progress broadcasts are debounced per request (1 second, through `Redis.ephemeralClient`) so a burst of confirmations produces a few messages and stays inside SC-009.

**Rationale**: FR-041 requires enforcement at the point of serving. Keeping row data off the socket entirely is simpler to verify than filtering a room, since socket rooms are joined per team, user, collection and group, not per "can edit this document".

**Admin without document access (FR-044)**: `readReport`, `close` and `withdraw` pass. The presenters used on that path include the document's title and id (already visible to admins in the audit log) and never its text, excerpt or version snapshots. Version text is served only by `acknowledgementRequests.version`, which requires `read` on the document or being the person whose response references that version.

## R13. In-person recording

**Decision**:

- "Manager role in a group" is `GroupUser.permission === GroupPermission.Admin` (`shared/types/permissions.ts`). Workspace admins are not treated as managers of every group for this purpose, although `isGroupAdmin` in `server/policies/utils.ts` does so for group settings. **Review**: an admin who wants to record for a group adds themselves as its manager, which is visible in the audit log.
- The recordable set for a manager is: current members of groups the manager manages, intersected with the audience, minus the manager, minus suspended and deleted users. This is the same whether the audience named those groups, named people, or is Everyone (FR-032, FR-033).
- `acknowledgementRequests.recordable` returns that set with each person's status and nothing else (FR-034).
- `acknowledgementRequests.record_in_person` takes either `entries: [{ userId, date? }]` or `attachmentId` for a sign-in sheet, never both. The result lists recorded people and skipped entries with a reason.
- The sheet is uploaded through the existing attachment flow with a new `AttachmentPreset.AcknowledgementSheet` (private ACL, CSV content types, 1 MB limit, expires after one day). The command requires `attachment.userId === actor.id` and `attachment.teamId === actor.teamId`, parses it as a stream with `@fast-csv/parse` (already a dependency), stops and rejects the whole upload once row 2,001 is read or when the `email` header is missing, and deletes the attachment afterwards (FR-035, scenario 6).
- Emails in the sheet are matched case-insensitively and exactly against the recordable set only. A row that matches nobody in that set gets the single reason `not_recordable`, whether the address is unknown, belongs to someone outside the manager's groups, or is not in the audience (edge case "unmatched rows"). Other reasons: `invalid_email`, `invalid_date`, `self`, `duplicate_row`.
- The briefing date defaults to today and must be on or after the day the current round started and not after today (FR-036, scenario 7), compared as calendar dates in UTC.
- An existing response in the current round is kept and reported as `already_confirmed` (scenario 9).
- The response stores `recordedById`, `recordedByName`, `briefedOn`, and the recorder's IP and user agent with `deviceOf: "recorder"`.
- Each recorded person gets the in-app notification (R11) and `AcknowledgementRecordedEmail` (FR-037). For packs, one in-person save records every active covered document for the person.

## R14. Request lifecycle

**Decision**: States `open`, `closed`, `withdrawn`. Transitions and their effects are in [data-model.md](./data-model.md#state-transitions). Highlights:

- Close: owner action, 30 days after the due date (daily `AcknowledgementAutoCloseTask`), or the document being archived or deleted. Sets `active = false` on covered documents, so a new request can be started.
- Withdraw with no responses in any round: the request, rounds, covered documents, audience rows and request-created memberships are deleted in one transaction.
- Withdraw with responses: state becomes `withdrawn`. Request-created memberships are removed. The request disappears from `acknowledgementRequests.list` for a document and from To confirm. Workspace admins retrieve it with `acknowledgementRequests.list` and `state: "withdrawn"`.
- Turning the feature off changes no state. Checks at the point of use (policies, `beforeSend`, the Acknowledge route, the reminder task) read the switches each time, so turning it back on resumes without replaying missed reminders (story 8 scenario 2).
- Due date validation: not in the past on create or update, compared as UTC calendar dates.

## R15. Policy packs

**Decision**:

- The covered set of a round is the request's document plus its published, non-archived descendants that the requester can `update` and that are not covered by another open request. `Document.findAllChildDocumentIds` supplies the descendants. Templates and drafts are excluded by the same rule as FR-001.
- The preview endpoint returns the number covered and a list of documents left out with a reason (`no_edit_access`, `draft`, `archived`, `covered_by_another_request`), limited to documents the requester can read (story 7 scenario 1).
- A pack is limited to 200 covered documents. **Review**: the spec gives no limit. Without one, a single confirm fan-out or export could cover thousands of documents.
- The set is fixed per round (spec assumption). `acknowledgement_documents` records `addedInRound` and `removedInRound`.
- A person is confirmed for a round when they have a response for every document that is active in that round. The audience row caches `confirmedRound` and `confirmedAt` so that progress counts, To confirm and reminders are single-table queries.

## R16. Evidence export

**Decision**:

- Reuse `FileOperation` with a new `FileOperationFormat.AcknowledgementEvidence` and a new task, `ExportAcknowledgementEvidenceTask`, started through the existing `FileOperationCreatedProcessor`. This gives the background run, storage in the private bucket, the expiring signed download, the 15-day expiry through `CleanupExpiredFileOperationsTask`, and error handling for free.
- The file operation stores `options.acknowledgementRequestId` and `documentId`.
- **Policy change in `server/policies/fileOperation.ts`**: for this format, `read` requires `fileOperation.userId === actor.id` and that the actor currently passes `export` on the request. The existing admin branch does not apply. `fileOperations.list` excludes this format unless the row belongs to the caller. This is required by FR-045 and story 4 scenario 4, because today a workspace admin can read every export.
- `fileOperations.redirect` re-evaluates the policy at download time, so a link held by someone who lost edit access stops working (edge case "owner loses edit access").
- The completion email is a dedicated `AcknowledgementExportEmail`, always sent to the person who started the export. The generic export flow only notifies people subscribed to `ExportCompleted`.

**Archive contents**:

```text
acknowledgements.csv
policy.pdf
versions/<versionId>.md
versions/<versionId>.html
documents/<n>-<slug>/policy.pdf            (packs only, one per covered document)
```

- `acknowledgements.csv` begins with two comment-style header rows (`Policy`, title and `Last updated`, date), then the column header and one row per audience member of the current round. Columns: `name`, `email`, `status`, `acknowledged_at`, `method`, `recorded_by`, `typed_name`, `version_id`, `version_date`. For packs there is one row per person and covered document, with `document_title` and `document_id` columns added and an `overall_status` column (story 4 scenario 5).
- Values that begin with `=`, `+`, `-` or `@` are prefixed with a single quote, because typed names are user input and the file is opened in spreadsheets.
- Device details are not in the CSV. The spec's column list for the export (FR-046) does not include them, and they remain available to owners in the Report.
- The task streams rows from the database in batches and streams into the ZIP with `yazl`, so a 10,000-person request does not hold all rows in memory (SC-011).

## R17. `policy.pdf` without an existing PDF renderer

**Finding**: This edition has no server-side PDF rendering. `documents.export` and `revisions.export` throw `IncorrectEditionError("PDF export is not available in the community edition")`, and no PDF generation library is in `package.json`. The spec lists PDF rendering as an existing dependency, which does not hold here, while FR-046 requires `policy.pdf` and FR-051 requires the feature in every self-hosted edition.

**Decision**: Add a small server-side renderer, `server/utils/PolicyPdfRenderer.ts`, built on `pdfkit` (pure JavaScript, no browser, added with `yarn add pdfkit`). It walks the ProseMirror document and typesets headings, paragraphs, lists, checklists, block quotes, code blocks, tables, notices, links and small raster images, with the title, workspace name, export time and page numbers. Nodes it cannot draw (embeds, diagrams, math, video) are rendered as a labelled placeholder with their source text or URL. It is used only by the evidence export. The user-facing `documents.export` PDF path is not changed.

**Rationale**: The auditor's need is a readable, self-contained copy of the policy text. A layout-faithful print needs headless Chromium, which is a large operational dependency for self-hosted installations and is out of proportion for one file in one export. The authoritative text of each acknowledged version is in `versions/` in two formats regardless of how the PDF looks.

**Review**: New dependency, and the PDF is text-faithful, not pixel-faithful. If a full renderer is available in another edition, the renderer sits behind a small interface (`render(document): Promise<Buffer>`) so it can be swapped.

**Alternatives considered**: (a) Headless Chromium through Puppeteer or Playwright. Rejected for weight and sandboxing concerns on self-hosted installations. (b) Ship `policy.html` and no PDF in this edition. Rejected: FR-046 names the file, and the GA criterion is that an auditor accepts the export without rework.

## R18. Plan, workspace and installation switches

**Finding**: `Team.plan` returns `PlanHelper.defaultPlan` (`Plan.Community`) in this checkout, which is the plan every self-hosted workspace is on. Entitlements come from `PlanHelper.features` (`shared/utils/PlanHelper.ts`).

**Decision**: Three independent switches, combined in one helper, `AcknowledgementHelper.isEnabled(team)`, which every policy, route, task, email and the Acknowledge page calls:

| Switch | Mechanism | Default |
|---|---|---|
| Plan | New `PlanFeature.Acknowledgements`. Included in Business and Enterprise (they take every feature), added to Community (the self-hosted plan), absent from Standard and Legacy. | Per plan |
| Workspace | New `TeamPreference.Acknowledgements`, boolean, in `TeamPreferenceDefaults`. Toggle in Settings → Security, admins only. | `true` |
| Installation | New environment variable `ACKNOWLEDGEMENTS_ENABLED` in `server/env.ts`, exposed to the client through the existing public env presenter. | `true` |

- With any switch off: banners and To confirm are hidden, create, update, confirm, record and nudge are refused, reminders are not sent, and Acknowledge links show the inactive page. With the workspace switch off, owners and admins can still open reports and export (FR-052). With the plan or installation switch off, everything is unavailable (story 8 scenario 3).

**Review**: "Switchable per installation for staged rollout" is implemented as an installation-wide environment variable. Per-workspace staged rollout on the hosted service would use the workspace preference, defaulted off by the hosting operator, and is outside this repository.

## R19. Audit log

**Decision**: New events, written in the same transaction as the change through the existing `Event` model, and added to `EventHelper.AUDIT_EVENTS` (`shared/utils/EventHelper.ts`): `acknowledgementRequests.create`, `.update`, `.confirm`, `.record_in_person`, `.ask_again`, `.close`, `.withdraw`, `.export`, `.nudge`.

- `modelId` is the request, `documentId` is the request's document, `userId` is the person the response is for (confirm and in-person), `actorId` is who acted.
- `data` holds only: `roundNumber`, `method`, `versionId`, changed field names for updates, audience counts, and for in-person the number recorded. It never holds policy text, the message, typed names, emails, link nonces or tokens (FR-053).
- Confirmations made from the email page have no signed-in actor. The event is written with `actorId` set to the addressee and `data.method = "email"`.
- Automatic close writes the event with no actor, like other system events.
- Audit events are removed after 365 days by the existing cleanup task. The seven-year record is the responses table (R7), not the audit log.

## R20. Assistant tools and programmatic access

**Decision**:

- Three MCP tools in `server/mcp/tools/acknowledgements.ts`, registered from `server/mcp/index.ts` and gated by OAuth scopes with `AuthenticationHelper.canAccess`: `list_acknowledgement_requests` (the caller's own To confirm list), `get_acknowledgement_request` (same payload as `acknowledgementRequests.info`, including the text to read and its `versionId`), `confirm_acknowledgement`.
- The tools call the same commands as the REST routes, through `buildAPIContext`, so authorization, typed-name validation, the version check and idempotency are identical (FR-054, and the repository rule that MCP tools preserve REST validation).
- The method stored on a response is derived on the server from `ctx.auth.type`, never taken from input: `AuthenticationType.APP` → `app`; `API`, `OAUTH`, `MCP` → `integration` (FR-019). The email page stores `email`. In-person stores `in_person`.
- `confirm_acknowledgement` is annotated as non-read-only and non-destructive, and its description states that it records an acknowledgement in the user's name.

## R21. Client

**Decision**:

- Models and stores: `app/models/AcknowledgementRequest.ts`, `app/stores/AcknowledgementRequestsStore.ts`, registered in `RootStore`. Report rows are held in an `observable.map` keyed by request and user. Fetch deduplication uses `KeyedCoalescedFetch`.
- Banner: `app/scenes/Document/components/AcknowledgementBanner.tsx`, rendered next to `Notices` in `Document.tsx`. It derives narrow values with `useComputed` so that a progress event re-renders only the count.
- Request dialog: `app/components/AcknowledgementRequestDialog/`, opened from a document menu action in `app/actions/definitions/`. Audience picker reuses the people and group suggestion components from `app/components/Sharing`.
- Report: a **Report** tab beside History in the document sidebar. New route `/doc/:slug/acknowledgements` with matcher and path helper in `app/utils/routeHelpers.ts`, registered in `app/routes/authenticated.tsx`, lazy loaded. The tab is shown when the server says the viewer has `readReport` or `recordInPerson`. Hiding the tab is presentation only. The data is withheld by the server (R12).
- To confirm: a sidebar link with a count in `app/components/Sidebar/components/`, shown when the count is above zero, and a scene `app/scenes/Acknowledgements.tsx` listing outstanding requests with due dates.
- Settings: a switch in `app/scenes/Settings/Security.tsx`.
- Websocket handlers for the two events in `app/components/WebsocketProvider.tsx`.
- All strings go through `t()` and are extracted automatically.

## R22. Device details

**Decision**: Store `ip` (normalized with the existing `normalizeIp`) and `userAgent` (raw header, truncated to 512 characters) on each response. They are shown to owners and admins in the Report (spec assumption) and to the person themselves in their own response. In-person responses carry the recorder's values with `deviceOf: "recorder"` (FR-036).

## R23. Typed name

**Decision**: Trimmed, 1 to 255 characters when the request requires it, stored exactly as typed after trimming, not compared with the account name. Enforced in the single confirm command used by the app, API, MCP and email routes (FR-018). In-person responses do not take a typed name.

## R24. Testing approach

**Decision**: Vitest, collocated `*.test.ts` files, existing factories in `server/test/factories.ts` extended with acknowledgement builders. Priority tests, mapped to the success criteria:

| Area | What is verified |
|---|---|
| Privacy (SC-007) | For every route, MCP tool and websocket event that returns request data: a reader who is not an owner receives no other person's name, status, response or device details. |
| Access (SC-008) | An editor without `manageUsers` cannot cause any membership to be created, for single documents and each document of a pack, at creation and on later audience sync. |
| Link safety (SC-004) | GET never writes. Unknown, altered and inactive tokens return identical responses. Token is not derivable from any serialized field. |
| Evidence (SC-005, SC-006) | Responses survive edit, close, withdraw, archive, permanent document deletion and user deletion, unchanged. Update and delete are refused at model and database level. |
| Concurrency | Simultaneous confirms yield one row. Double ask-again yields one round. Two requests on one document: second is refused by the index. |
| Email limits (SC-010) | One email per person per request per day across reminders and nudges. Nothing after confirm, close, suspend, feature off. |
| In person | A manager cannot record outside their groups, themselves, or non-audience members. CSV limits and row reporting. |
| Validation parity | App, API, MCP and email routes all refuse a missing typed name and a stale version. |

Server tests that use `vi.mock` start with `// @vitest-isolate true`.
