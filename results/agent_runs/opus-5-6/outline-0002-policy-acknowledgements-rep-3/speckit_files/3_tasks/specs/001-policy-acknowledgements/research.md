# Research: Policy Acknowledgements

Decisions for [plan.md](./plan.md). Each is based on the code in this repository on 2026-12-24.

## R1. Keeping evidence after deletion

**Decision**: Store evidence in its own tables. `documentId` is a plain UUID column without a foreign key. Names, emails, titles and the full text are copied into the rows. Users are referenced normally.

**Rationale**:
- `documentPermanentDeleter` hard-deletes documents, and the database cascades to revisions, comments and file operations.
- `Revision.clearData` empties a revision when it is deleted, so a link to a revision is not evidence.
- `User.removeIdentifyingInfo` clears the name and email when a user is deleted, but the row stays (soft delete). `userId` therefore stays valid.
- `CleanupOldEventsTask` deletes audit events after 365 days.

**Alternatives considered**: Linking to `revisions` and blocking their deletion (changes deletion for everyone, and revisions lag behind edits by about 5 minutes). Using the audit log (kept one year).

## R2. Recording the text a person was shown

**Decision**:
- `shared/utils/contentFingerprint.ts` makes a canonical form of title and content, and hashes it with SHA-256. It parses with the shared schema, removes comment marks and trailing empty paragraphs, drops empty attributes and sorts keys.
- On confirm, the client sends the hash of what is on screen. The server compares it with the current `documents` row, then with versions it issued for this document during this round.
- On a match, the server stores its own copy in `acknowledgement_versions`, once per distinct text, and links the record to it.
- Without a match it returns `409 acknowledgement_version_mismatch`. The client then opens a dialog with a fixed copy from `acknowledgements.version`, and the person confirms that.
- The email page, API and MCP always start from a server copy.

**Rationale**: Collaborative edits reach `documents.content` after a short delay, and revisions later still. Neither "latest revision" nor "current content" is always what was on screen. Accepting text from the client would let a person record a policy that never existed.

**Details**:
- `crypto.subtle` is missing on insecure origins, which some self-hosted installs use. The client then sends no hash and gets the fixed copy.
- Issued versions that nobody confirmed are deleted after 7 days. An older page simply shows the current text again.
- For in-person records, the version is the current text when the briefing was today. Otherwise it is the newest text dated at or before the end of the briefing date (UTC), from revisions, stored versions and the copy saved when the round started. `Revision.findAt` already does the revision part.

**Alternatives considered**: Sending document content from the client (forgeable). Using `revisionCount` (does not change with unsaved edits). Creating a revision on each confirm (clutters history, and revisions can be deleted).

## R3. Audience and access

**Decision**: `audienceReconciler(requestId)` compares the selection with the current state and applies the difference. It is safe to repeat. It runs after create and update, on user, group and sharing events, and hourly. An advisory lock per request allows one run at a time.

It does these steps:
1. Resolve the selection to people who are not suspended or deleted. Everyone includes guests, viewers and invited people.
2. Add missing recipients with `INSERT … SELECT`, up to 10,000. Record how many were left out.
3. Update the reasons for inclusion. Remove people with no reason left, unless they have any confirmation in this round.
4. For people who cannot open a covered document, give *view* access if `audienceSetBy` can currently `manageUsers` on it.
5. Schedule first emails for people who can open everything and were not yet emailed in this round.

Creating a request writes steps 1 and 2 in the request's transaction, so limits and "nobody selected" are reported at once. Steps 4 and 5 run in a task, in batches of 100.

**Access check**: `Document.accessibleWhere` answers "which documents can this user read". The feature needs the reverse for up to 10,000 people, so `AcknowledgementQueryHelper` adds the set-based form. Calling `canUserAccessDocument` per person would be 10,000 queries or more. A parity test guards the two against drift.

**Giving access**: A normal `UserMembership` is created, so it appears in the sharing panel. An `acknowledgement_grants` row links it to the request.
- Outline copies a membership to nested documents, so nested documents become readable too. A membership without that would be undone by the next move or publish. The dialog states this before sending.
- `UserMembership.insertEvent` gets an optional `source`. `DocumentAddUserNotificationsTask` skips memberships whose source is an acknowledgement, so there is no "shared with you" email.
- A second request that relies on the same membership adds its own grant row. Removal deletes the grant, and deletes the membership only if no grant is left and the permission is still *view*.
- `documents.add_user` on an existing membership deletes its grants, because somebody has now shared it deliberately. Closing a request also deletes the grants on its memberships, including those of other requests, because closing makes that access permanent.

**Partial packs**: FR-008 keeps people who "confirmed in" the round. This plan counts any confirmation in the round, since removing the person would hide a real record from the report.

**Alternatives considered**: Event handlers that change the audience directly (a lost event would leave it wrong for good). Storing *Needs access* on the recipient (goes stale). Extending the document `read` policy (hidden from the sharing panel, and affects every list query).

## R4. Concurrency

**Decision**:
- A partial unique index allows one open request per document.
- A unique index on round, document and user, with `ON CONFLICT DO NOTHING`, allows one confirmation. The existing record is then returned.
- Confirming locks the request row `FOR SHARE`. Closing, withdrawing and starting a round lock it `FOR NO KEY UPDATE`. A confirmation is therefore wholly before or after the change, and people do not block each other.
- Removing a recipient first locks the row, then checks for confirmations in a separate statement. In one statement, PostgreSQL would not see a confirmation committed while it waited.

**Alternatives considered**: An advisory lock per confirmation (serializes 10,000 people). `FOR KEY SHARE` (does not block closing).

## R5. Confirming from email

**Decision**: `GET /acknowledge` and `POST /acknowledge`, rendered on the server with no JavaScript. The link has the request id, user id and an HMAC. The key is a random secret per request, stored with `@Encrypted`. This follows `ShareSubscription`, which signs its links in the same way.

**Rationale**:
- One token per person and request works across rounds, needs no extra storage, and dies with the request.
- `redirectOnClient` and `follow=true`, used for unsubscribe links, only slow scanners down. A form POST needs a real press.
- The React app would load analytics, error reporting and the full bundle, which may receive the URL. A plain page is also faster on phones.
- `ProsemirrorHelper.toStaticHTML` can run concurrently. `toHTML` mounts an editor under a process-wide lock, which would queue thousands of people opening the email at once. The HTML is cached per version, and attachment URLs are signed for each response.

**Rate limits**: `rateLimiter()` registers a limiter per path, so the token must be in the query string, not the path. It also counts per address, and a hospital may share one. Only *invalid* attempts are counted: 20 per address in 10 minutes.

**Alternatives considered**: A route in the React app. A JWT per email (breaks across rounds, or needs revocation). Storing one token per person (10,000 more secrets for no gain).

## R6. Emails and reminders

**Decision**: `acknowledgement_deliveries` has one row per intended email. The row is inserted first, and only a successful insert queues an email.
- Unique on round, person, kind and date. A second partial index allows one reminder or nudge per request, person and day.
- The Bull job id is the delivery id. The hourly job requeues rows that were never queued.
- `beforeSend` reloads the delivery, request, person and access, and stops if anything no longer applies.
- `BaseEmail` gets an optional `afterSend` hook, which sets `sentAt`. A retry after sending is then skipped.
- Emails do not use the `Notification` model, because it applies personal settings and stops when the notification was viewed. A separate in-app notification respects settings.

**Reminder dates**: 3 days before the due date, on it, then every 7 days. The hourly job looks only at the latest date reached. It sends if that date is after the person's first email and after their last reminder. This single rule covers short due dates, changed due dates, late joiners and turning the feature back on.

**Remaining gap**: If a worker stops between the mail server accepting an email and `sentAt` being saved, that email is sent twice. SMTP cannot prevent this.

## R7. Privacy

**Decision**:
- **API**: separate presenters. `presentAcknowledgementRequest` returns basic details, counts and the reader's own status. The audience selection is added only for people who may read the report. Recipients have their own endpoint.
- **Websockets**: one event with ids, state and counts, sent to the document's channels. It has no person in it. An open report refetches, and the server checks rights again.
- **Audit log**: names are added to `AUDIT_EVENTS`, not `ACTIVITY_EVENTS`, so `events.list` hides them from readers.
- **Webhooks**: `DeliverWebhookTask` handles every event name explicitly. Acknowledgement events are skipped.
- **Owner rule**: a person can read the report if they are an admin, or can `update` (or `unarchive`) the document and are not a viewer or guest. It is checked on every call.

**Alternatives considered**: Sending records to an owner channel (no such channel exists, and rights change while connected).

## R8. Evidence export

**Decision**: `ExportAcknowledgementsTask` extends `ExportTask` and uses a new `FileOperationFormat.Acknowledgements`. `file_operations` gets a nullable `acknowledgementRequestId`. `documentId` stays empty, because it cascades on permanent deletion.

- `ExportTask` notifies only people subscribed to export emails. FR-047 requires the email, so this step becomes overridable and sends its own template.
- The existing file policy lets any admin read any export. An evidence export can hold the live document, which that admin may not be allowed to open. The policy therefore limits these files to the person who made them, while they may still read the report. If the live version is inside, they must also still be able to open the document.
- `CSVHelper` already removes control characters and escapes formulas. It misses a leading tab or line break before a formula, so that case is added.
- PDF export does not exist in this edition. `FileOperationFormat.PDF` is only an enum value. Copies are self-contained HTML with images inlined. The renderer is one method, so a PDF path can replace it.

## R9. Images in confirmed policies

**Decision**: `acknowledgement_versions` stores the ids of attachments in the text. `documentPermanentDeleter` and `attachments.delete` keep an attachment that a confirmed version uses. Workspace deletion still removes everything.

**Rationale**: A policy may put its content in a diagram. The text alone would then not show what was confirmed. Attachments cannot be overwritten (`preventKeyChange`), so keeping the file is enough. `attachments.documentId` has no foreign key, so the row outlives the document.

**Alternatives considered**: Copying every file per version (storage grows with each edit). Text only (weaker evidence).

## R10. Availability

**Decision**:
- **Plan**: `PlanFeature.Acknowledgements`. Business and Enterprise include every feature already. It is added to Community, which is the self-hosted plan here. Standard and Legacy do not get it.
- **Setting**: `TeamPreference.Acknowledgements`, default on, in the Security settings.
- **Rollout**: `TeamFlag.Acknowledgements`, checked only when cloud hosted. Team flags exist and are not visible to users.

`AcknowledgementHelper.isAvailable(team)` combines the three for new activity. Reading, exporting, closing and withdrawing do not use it, so records stay reachable (FR-049).

## R11. In-person recording and CSV

**Decision**:
- The file is posted straight to `acknowledgements.importBriefing` with the `multipart` middleware. `cleanupMultipartFiles` deletes it after every request. It is never stored, so nobody can process another person's upload.
- It is processed during the request. 2,000 rows need only a few set-based queries.
- `@fast-csv/parse` is already used. Parsing stops at row 2,001 and nothing is recorded.
- Email format, date and duplicates are checked before any person is looked up. Otherwise a wrong date would show which emails exist.
- Unknown people and people outside the manager's groups share the reason `not_found`. The number processed includes people who had already confirmed, so it does not reveal them.

**Alternatives considered**: The attachment upload flow (needs ownership checks, expiry and cleanup).

## R12. Pack size

**Decision**: At most 250 covered documents per request, as a constant in `shared/validations.ts`.

**Rationale**: The spec sets no limit. The worst case of 10,000 people and 250 documents is 2.5 million records, which the indexes handle. Without a limit, access checks and the export have no upper bound. The example in the spec has 13.

## R13. Audit events and scopes

**Decision**:
- Each action in FR-050 writes one event through the `WithCtx` model methods. In-person recording writes one event per batch.
- An email confirmation has no session, so the event names the link's person as the actor, with `method: "email"`.
- `AuthenticationHelper.methodToScope` treats `export` as read-only, which also skips CSRF checks. The export here is audited and sends email, so it is named `acknowledgementRequests.createExport` and needs write scope.
