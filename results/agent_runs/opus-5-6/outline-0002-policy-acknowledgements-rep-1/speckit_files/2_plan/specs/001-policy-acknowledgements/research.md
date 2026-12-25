# Research: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Every decision below was made from the code in this repository. No NEEDS CLARIFICATION items remain. Items marked **(assumption)** were decided without a reviewer and are worth a look.

## R1. Recording the exact text shown (FR-020, D6)

**Findings**

- `Document.content` is a snapshot of the live Yjs text. The collaboration server saves it with a 3 s debounce and a 10 s maximum (`server/services/collaboration.ts`), so the text on screen can be ahead of the database.
- `Revision` rows are created about 5 minutes after the last edit (`DebounceProcessor`, `RevisionsProcessor`), and are cascade-deleted with the document.

**Decision**: Store confirmed text in a content-addressed table, `acknowledgement_versions`, keyed by document and SHA-256 of the normalised title and content.

- The server creates versions only from text it holds itself. A client can never submit text to be recorded.
- *Email page*: rendering the page snapshots the saved text and puts the `versionId` in the form.
- *In the app*: the client calls `acknowledgementVersions.info`, which snapshots the saved text and returns its ID and hash. The client hashes the text in its editor with the same shared function (`shared/utils/AcknowledgementHelper.ts`, using the existing `@noble/hashes` dependency because `crypto.subtle` is missing on plain-HTTP installs). Equal hashes mean the ID describes the screen.
- If hashes differ, the client asks again after the save delay. If they still differ after 15 s, it opens a dialog that renders the server's version, and confirms that. What is shown is always what is recorded.
- Confirming requires a `versionId`. The server accepts it if it belongs to the covered document and was presented since the current round started, so a stale screen records the older text it showed.
- Normalisation removes `comment` marks and cached mention unfurls, drops empty attributes and sorts keys.

**Alternatives rejected**: latest `Revision` (may not be the text shown, and is deleted with the document); forcing a revision on every confirmation (pollutes history and is still cascade-deleted); accepting content from the client (evidence could be forged); replaying Yjs snapshots (garbage collection removes the needed data).

## R2. Evidence that survives deletion (FR-055 to FR-057, D9)

**Findings**

- Permanent deletion cascades to revisions, notifications, memberships and document-linked file operations. `documentPermanentDeleter` also deletes unreferenced attachments and their files.
- Deleting a user soft-deletes the row and erases the name and email (`User.removeIdentifyingInfo`).
- `attachments.delete` lets an uploader delete their own file. `Attachment`'s `BeforeDestroy` hook deletes the stored file *before* the row, so a foreign key alone cannot protect it.

**Decision**

- `documentId`, `groupId` and `userId` on evidence tables are plain indexed UUIDs **without foreign keys**. Titles, names and emails are copied when a person is asked or acts. Only `teamId` cascades, so deleting a workspace deletes its records as the spec requires.
- Images are kept by **pinning** attachments, not copying. `acknowledgement_version_attachments` references `attachments` with `ON DELETE RESTRICT`, and rows are written in the transaction of the first response to a version. Pinning clears `expiresAt`.
- Deletion paths are changed to respect pins: `documentPermanentDeleter` sets `documentId` to null and skips deletion; `DeleteAttachmentTask` skips; `attachments.delete` returns a validation error; and a guard at the top of the `BeforeDestroy` hook throws before the file is removed.
- `teamPermanentDeleter` deletes acknowledgement data first, in batches, so that the guard does not block it.

**Alternatives rejected**: `ON DELETE SET NULL` (loses the link that groups versions and events, and breaks uniqueness); copying files (doubles storage and leaves a gap while copying); soft deletion only (permanent deletion must still work).

Images hosted on other sites cannot be retained. They remain links in the exported file. **(assumption)**

## R3. One response per person, document and round (FR-021, FR-022)

**Decision**: A unique index on `(roundDocumentId, recipientId)`, written with the existing `findOrCreateWithCtx`, which recovers from a unique violation in a savepoint and returns the first row. The request row is locked `FOR SHARE` while confirming. Close, withdraw and ask-again take `LOCK.NO_KEY_UPDATE` on it, so confirmations run in parallel but serialise against state changes.

`AcknowledgementResponse` throws in `BeforeUpdate` and `BeforeDestroy`, and no route updates or deletes responses.

**Alternatives rejected**: Redis locks (not durable); an exclusive request lock (would queue 10,000 people behind each other).

## R4. Rounds and audience

**Decision**: Per-round tables: `rounds`, `round_documents` and `recipients`. Evidence for round 1 needs round 1's audience, documents and due date, even after round 2 changes them.

Audience *intent* is stored as sources (user, group or everyone), each with the person who chose it. That person's sharing rights decide access grants (FR-011, FR-013).

One background job, `ReconcileAcknowledgementAudienceTask`, is the only code that expands sources into recipients. It is idempotent and set-based, works in batches of 500, and is serialised per request with `LockHelper`. It uses an advisory lock, not the request row, so that confirmations are never blocked.

- **Triggers**: creating or updating a request, asking again, and events for groups, users, memberships, collections and document state.
- **No lost updates**: `BaseTask.jobId` drops a job when one with the same ID is active. Events therefore set `audienceDirtyAt` before scheduling, and the job repeats until that value stops changing.
- **Safety net**: an hourly sweep over open requests. This covers paths that emit no event, such as the `GroupUser.destroy` in `UserDeletedProcessor`, and lost jobs.

Creating a request validates and counts the audience in SQL, commits the definition and returns. Expansion, grants and email follow in the background, which meets the 5 second target in SC-008.

**Everyone** includes invited people who have not signed in yet, because SSO-provisioned frontline staff are exactly the people who only use email. Suspended and deleted users are excluded. **(assumption)**

## R5. Giving access only to covered documents (FR-011 to FR-015)

**Findings**

- The right to share a document with a person is the `manageUsers` ability, as used by `documents.add_user`. `share` only governs public links. `documents.add_user` also requires `read` on the target user.
- A `UserMembership` with no `sourceId` spreads to children in three places: the `createSourcedMemberships` hook, `UserMembership.copy` when a child is published, and `DocumentMovedProcessor` when a subtree moves.

**Decision**: Add `includeChildDocuments boolean NOT NULL DEFAULT true` to `user_permissions`. Grants from a request set it to `false`, and all three places skip such rows. Ordinary `UserMembership` rows mean existing policies, queries, websocket rooms and the sharing panel need no change.

- `acknowledgement_access_grants` records which membership a request created. Removal deletes that membership only if it is still view-only, still marked `includeChildDocuments = false`, and no other active grant uses it.
- Changing the permission by hand in the sharing panel makes it an ordinary membership (`includeChildDocuments = true`, children recreated), so it is no longer removed with the request.
- If the membership is missing at the next reconcile, the grant is marked `removedByHand` and is never repeated.
- `DocumentAddUserNotificationsTask` skips these memberships, otherwise each person would also get a "shared with you" email per document.

**Alternatives rejected**: a separate grant table read by policies (every access query would need changing, with a high risk of leaks); using `sourceId` with `childDocumentIds` (a later move or publish recreates access for uncovered children).

**Who can open what, at scale**: a set-based query mirrors the `read` policy (non-private collection for non-guests, plus direct and group memberships on the document or collection). A test compares it with `can(user, "read", document)` for every role and access combination. The real policy is still used for each person immediately before sending and confirming.

For a pack, a person who cannot open one of the covered, available documents is **Needs access** for the whole request. **(assumption)**

## R6. Email links without sign-in (FR-024 to FR-030)

**Decision**: `GET /acknowledge?id=<recipientId>&token=<hmac>` with token `HMAC-SHA256(SECRET_KEY, "acknowledgement:" + recipientId + ":" + linkNonce)`, compared with `safeEqual`.

- Nothing in the product or database reveals the token: deriving it needs `SECRET_KEY`.
- The link identifies a recipient, and from there the request and person. The page looks up that person's row in the *current* round, so links keep working across rounds.
- The token is computed in the email's `beforeSend`, never placed in the job props, because `BaseEmail` logs its props and Bull stores them in Redis.

**Decision**: a server-rendered page with an HTML form, not the React app.

- Works with JavaScript off, loads fast on phones, and ignores any signed-in session, so a shared tablet always confirms for the named person.
- Avoids loading analytics scripts and the app shell. `Referrer-Policy: no-referrer` is already set for web routes. The page adds `noindex` and `Cache-Control: no-store`.
- `GET` and `HEAD` never write a response. `POST` records it and redirects back (303), so a refresh does not resubmit.
- The link itself is the credential and cookies are ignored, so there is no ambient authority for CSRF to abuse.

**Rate limiting**: the path is fixed because `rateLimiter` registers one limiter per path, and tokens in the path would create unlimited limiters. Limits are 300 requests a minute per IP address, for a hospital or store behind one address, and 30 a minute per recipient.

**Residual risk**: a security scanner that submits forms could still confirm. The receipt (FR-029) makes this visible. SC-003 needs testing against real scanners during beta.

**Alternatives rejected**: JWT with an expiry (links must last as long as the request); storing raw tokens; a page in the React app.

## R7. Email delivery (FR-039 to FR-044, SC-008)

**Findings**: notification emails are sent through `Notification` rows and respect preferences and "already viewed". `BaseEmail.beforeSend` can cancel a send.

**Decision**: Send acknowledgement emails directly, not through `EmailsProcessor`. In-app and chat notifications use a new `NotificationEventType` as usual, with an explicit "no email" case in `EmailsProcessor`.

- **Claim, then send**: one `UPDATE … WHERE outstanding AND ("lastEmailedAt" IS NULL OR "lastEmailedAt" < now() - interval '24 hours') RETURNING id` both enforces the 24 hour limit and prevents two workers emailing the same person. The first email of a new round skips the time condition.
- **Recheck**: `beforeSend` reloads everything in FR-042 and returns `false` if anything changed.
- **Priority**: `TaskPriority.Low`, so 10,000 policy emails do not delay sign-in emails.
- **Reminder times**: 09:00 in the round's time zone, 3 days before, on the due date and every 7 days after. The hourly task sends only for the *latest* passed slot that is after the person was asked and newer than their last reminder. This one rule skips slots that had passed at the start, prevents bursts after an outage, and lets a slot blocked by a recent nudge go out when 24 hours have passed.

## R8. Who sees what (FR-047, FR-048, FR-060)

**Decision**: Three separate presenters, chosen on the server: *reader* (counts only), *recipient* (adds own status and response) and *owner*. There is no presenter with an "include details" flag to forget.

| Route out of the product | Handling |
|---|---|
| RPC API, MCP | Presenter by role; report and responses need an owner ability |
| Websockets | Counts go to the document channels; the person's own status goes to their `user-` room. No names. Owners' clients refetch the report |
| Webhooks | `DeliverWebhookTask` has an exhaustive switch. The new events are ignored |
| Activity feed, document history | Events are added to `AUDIT_EVENTS` only, never `ACTIVITY_EVENTS` |
| Audit log | Personal columns use `@SkipChangeset`; `data` holds only method, round and counts |
| Search | Nothing is indexed |
| File operations | Read ability is delegated to the request's `export` ability |

**Owner rights**: `update` on the document, or workspace admin unless the document is in another person's personal collection. Because `update` requires an active document, viewing reports and exporting also accept `unarchive` or `restore`, so owners keep their evidence after archiving a policy.

## R9. Evidence export (FR-051 to FR-054, D11)

**Decision**: Extend `ExportTask` with `ExportAcknowledgementsTask`, reusing file storage, expiry (15 days), state updates and the success and failure emails.

- `file_operations` gets a nullable `acknowledgementRequestId`. `documentId` stays null, because it cascades and would apply the document's `download` rule instead.
- `options.personalOwnerId` is set as other exports do, so the existing admin filter works.
- The success email is always sent, since the person asked for this file and FR-051 requires it. Other exports keep respecting the preference.
- CSV uses the existing `CSVHelper`, which already neutralises formulas. Text files are HTML with images inlined.

**PDF**: no PDF renderer exists here; `documents.export` and `revisions.export` throw in the community edition. File rendering sits behind one overridable method that returns the extension and bytes, and this edition returns HTML.

## R10. Turning the feature on (FR-058, FR-059)

**Decision**: One helper, `canUseAcknowledgements(team)`, requires all three of:

1. `env.POLICY_ACKNOWLEDGEMENTS_ENABLED` (operator switch, default `true`)
2. `PlanFeature.PolicyAcknowledgements`. Business and Enterprise include every feature already. It is added to `Community`, which `Team.plan` returns for self-hosted installs. Standard and Legacy do not get it
3. `TeamPreference.PolicyAcknowledgements` (default `true`), changed through the existing admin-only `teams.update`

Viewing reports and exporting do not use this helper, so evidence stays available. Cloud must never resolve an unpaid workspace to `Community`, which should be confirmed in the hosted code. **(assumption)**

## R11. In-person records (FR-031 to FR-036)

**Decision**: A separate `acknowledgementAttendance.*` API, so managers never touch the owners' endpoints.

- Group rights reuse `GroupPermission.Admin` and the rule that workspace admins manage every group (`isGroupAdmin`).
- CSV uses `multipart` and `@fast-csv/parse`, is processed in the request, and the temporary file is removed by the existing cleanup middleware. Files over 1 MB are refused.
- Dates must be `YYYY-MM-DD`; ambiguous formats are reported as invalid rows.
- **Version on a past date**: the current text if the document has not changed since the end of that day, otherwise `Revision.findAt(documentId, endOfDay)`, otherwise the earliest revision. Days are in the recorder's time zone.

## R12. Closing and pausing

**Decision**: `isOpen` is calculated as `state = open` and `closesAt > now`, so a late cron run cannot accept late confirmations. The hourly task then stores the closed state and event. Pausing is not stored: a covered document counts as *available* only when published, not archived and not deleted.

`recipients.completedAt` is a cache of "every available covered document confirmed", so counts and filters are fast at 10,000 people. It is set in the confirming transaction and recalculated by the reconcile job when a document's availability changes. Responses remain the source of truth.

Withdrawn requests with no responses are also kept, which avoids a second deletion path. FR-008 allows this.

## R13. AI tools and API use (FR-061, D12)

**Decision**: Store `authType` on each response from `ctx.auth.type`. Reports and exports show "In Outline (via API)" for API and OAuth and "(via AI tool)" for MCP. Method names are chosen to match `AuthenticationHelper.methodToScope` (`list`, `info`, `create`), so read-only keys can read and cannot confirm.

The MCP confirm tool needs a `versionId` that only the "get" tool returns with the text, so a tool cannot confirm text it was not given.

## R14. Metrics (FR-063, SC-010)

**Decision**: `Metrics.increment` counters without user or document IDs for requests started, responses by method, reminders sent and exports. "Time to 90% confirmed" and per-request ratios are aggregate SQL over rounds and responses.
