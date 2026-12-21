# Phase 0 Research: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-21

Nobody was available to answer questions during planning. Every open point was decided here from the spec and from how the repository already works. Each entry records the decision, why, and what else was considered. Findings about existing code name the file they come from so they can be re-checked.

No `NEEDS CLARIFICATION` items remain.

---

## R1. Where the feature lives

**Decision**: Build it in core (`server/`, `app/`, `shared/`), not as a plugin.

**Rationale**: It needs new Sequelize models and migrations, changes to `UserMembership`, document policies, `WebsocketsProcessor`, the sidebar, the document scene and the sharing panel. Plugins in `plugins/` add integrations at the edges; they do not own core tables or alter membership propagation.

**Alternatives considered**: A `plugins/acknowledgements` package. Rejected because roughly half of the work is edits to core files that a plugin cannot reach.

---

## R2. Availability and the off switch (FR-048, FR-049)

**Findings**: `Team.plan` returns `PlanHelper.defaultPlan` (`Plan.Community`) in this repository, and `PlanHelper.features` gives Business and Enterprise every `PlanFeature`. Workspace toggles are `TeamPreference` values with defaults in `shared/constants.ts` (`TeamPreferenceDefaults`). There is no Settings → Features page today; workspace switches sit in `app/scenes/Settings/Security.tsx`, `Details.tsx` and `AI.tsx`. `server/middlewares/feature.ts` checks a single preference.

**Decision**: Three conditions, combined in one server helper `AcknowledgementHelper.isEnabled(team)`:

1. Installation switch: `env.POLICY_ACKNOWLEDGEMENTS_ENABLED`, a boolean in `server/env.ts`, default `true`. The service operator sets it to `false` to hold the feature back for a staged rollout.
2. Plan: new `PlanFeature.PolicyAcknowledgements`, added to `Plan.Community` (the plan every self-hosted installation runs on). Business and Enterprise receive it through `Object.values(PlanFeature)`. Standard and Legacy do not.
3. Workspace switch: new `TeamPreference.PolicyAcknowledgements`, default `true`, edited on a new admin-only **Features** settings page (`app/scenes/Settings/Features.tsx`, registered in `app/hooks/useSettingsConfig.ts`).

A second helper, `isAvailable(team)` (conditions 1 and 2), decides whether the settings row and menu entries are offered at all. Both values are exposed to the client through the team presenter / `presentEnv` so the UI can hide entry points; the server check is the one that counts.

Every mutating route, every email send and both email-link endpoints call `isEnabled`. Report, list, info and export for owners and admins do not, so existing records stay viewable and exportable when the feature is off or unavailable.

**Alternatives considered**: Reusing the generic `feature(preference)` middleware alone. Rejected because it knows nothing about the plan or the installation switch and cannot run on the unauthenticated email endpoints (it reads `ctx.auth.user`).

---

## R3. Who may do what

**Findings** (`server/policies/document.ts`, `server/policies/utils.ts`):

- `update` on a document is the product's "can edit".
- `manageUsers` is the ability that `documents.add_user` requires, so it is the product's "may share this document with other people". A user with only a `read_write` document membership can `update` but not `manageUsers`.
- `isGroupAdmin()` returns true for every workspace admin, not only for people who manage the group.
- `update` is false for archived and deleted documents.

**Decisions**:

| Ability | On | Rule |
|---|---|---|
| `createAcknowledgementRequest` | `Document` | Feature enabled; document published, active (not archived or deleted) and not a template; actor can `update` it, or is a workspace admin who can `read` it. |
| `manage` | `AcknowledgementRequest` | Request is open; feature enabled; same actor rule as above evaluated against the document as it is now. |
| `readReport`, `export` | `AcknowledgementRequest` | Workspace admin of the same team; or actor can `update` the document; or, when the document is archived or deleted, actor can `unarchive` or `restore` it (the nearest equivalent of "could edit"). Not gated by the feature switch. If the document was permanently deleted, admins only. |
| `read` | `AcknowledgementRequest` | `readReport`, or the actor can `read` at least one currently covered document while the request is open and the feature is enabled. Closed and withdrawn requests are readable only with `readReport`. Being in the audience does not by itself grant `read`: a person marked `needs_access` learns nothing about the request. |
| `acknowledge` | `AcknowledgementRequest` | Feature enabled; request open; actor is an active (not suspended, not deleted) user with a current audience row whose access state is `ready`. |
| `recordInPerson` | `AcknowledgementRequest` | Feature enabled; request open; actor has a `GroupUser` row with `permission = admin` in at least one audience group, or in any group of the team when the audience includes Everyone. |

`recordInPerson` reads `GroupUser.permission` directly and must not call `isGroupAdmin()`, otherwise every workspace admin would qualify, which the spec forbids (User Story 4, scenario 4). "Permitted to share" in FR-009 and FR-010 means `can(actor, "manageUsers", document)`.

**Alternatives considered**: Storing an owner list on the request. Rejected: the spec defines owners as whoever can edit the document now, and a stored list would go stale when access changes.

---

## R4. Access given by a request must not spread to other documents (FR-009 to FR-012)

**Findings** (`server/models/UserMembership.ts`, `server/models/Document.ts`, `server/queues/processors/DocumentMovedProcessor.ts`, `server/queues/tasks/DocumentAddUserNotificationsTask.ts`, `server/routes/api/documents/documents.ts`):

- Creating a `UserMembership` on a document runs the `createSourcedMemberships` hook, which creates a membership on every published nested document.
- `UserMembership.copy()` copies all of a parent's memberships to a newly created or published child.
- `DocumentMovedProcessor` recalculates memberships from the new parent's root memberships and from the moved document's own memberships.
- `documents.add_user` finds an existing membership for the same user and document and updates its permission.
- Creating a membership emits `documents.add_user`, which sends a "shared with you" notification and email.

A plain membership would therefore give the audience every nested document, including ones that are not covered, were excluded, or are added later. That contradicts FR-011 and the "nested documents added later" edge case.

**Decision**: Add a nullable `acknowledgementRequestId` column to `user_permissions`. A row with this column set is a *request grant*: always `permission = read`, always `sourceId = null`, one row per covered document that the person could not already read. The following code is changed to leave request grants out of propagation:

- `UserMembership.createSourcedMemberships` and `updateSourcedMemberships`: return early for request grants.
- `UserMembership.copy()` and `findRootMembershipsForDocument()`: exclude request grants.
- `DocumentMovedProcessor`: exclude request grants from the "own memberships" it re-propagates.
- `DocumentAddUserNotificationsTask`: skip request grants (the request email replaces the "shared with you" email).
- `documents.add_user`: when an owner shares the document with someone who holds a request grant, clear `acknowledgementRequestId` (the row becomes an ordinary membership, propagation runs, and withdrawal will no longer remove it).
- `presentMembership`: expose `acknowledgementRequestId` so the sharing panel (`app/components/Sharing/Document/DocumentMemberListItem.tsx`) can label the row "Added by acknowledgement request".

Grant rules:

- A grant is created only when the person cannot already `read` the document and the *grantor* can `manageUsers` on that document at that moment. The grantor is the user stored in `audienceUpdatedById` (whoever started the request or last changed its audience). The check is repeated for people who join through a group later, at the time they join.
- If the check fails, no grant is made and the audience row is stored with `accessState = needs_access`. Such a person is not emailed, sees no banner, and cannot confirm. They are listed in the preview and in the report.
- Grants are deleted (with request context, so `documents.remove_user` events fire and collaboration access is re-evaluated) when the request is withdrawn, when a person is removed from the audience before confirming, and when a nested document stops being covered. They are kept when a request closes normally.
- Groups in the audience never get a `GroupMembership`; access is always per person so that the grantor check applies to each one.

**Alternatives considered**:

- *Ordinary memberships.* Rejected, see findings.
- *A separate access table consulted by the `read` policy.* Rejected: the grant would not appear in the sharing panel (FR-011), and every scope that preloads memberships for authorization would need a second join.
- *Sharing with the group.* Rejected: later joiners would get access without the grantor check and nested documents would be shared.

---

## R5. Audience model and keeping groups up to date (FR-004, FR-006)

**Decision**: Two tables. `acknowledgement_audience_entries` is the definition the owner chose (a user, a group, or Everyone). `acknowledgement_audience_members` is the resolved list of people. A single idempotent routine, `AcknowledgementAudienceSyncTask`, brings the member table in line with the definition. It runs after create, after an audience update, at the start of a new round, and from `AcknowledgementsProcessor` on `groups.add_user`, `groups.remove_user` and `groups.delete`.

Rules applied by the sync:

- Eligible people are active users of the same team (not suspended, not deleted, invitation accepted). Everyone means members, viewers and guests.
- A person newly in the definition gets a member row, the access check from R4, and the request email.
- A person no longer in the definition keeps their row if they have an acknowledgement in the current round. Otherwise the row is deleted (or marked `removedAt` if they hold acknowledgements from earlier rounds) and their request grants are removed.
- At a new round, people with no remaining source are dropped the same way before the round begins.
- Each member row stores its primary source (`user`, `group`, `everyone`) for display.

Everyone is resolved when the request starts, when its audience is changed, and when a new round starts. People who join the workspace in between are not added automatically.

**Rationale for the last point**: FR-006 asks for live upkeep of group audiences only. Adding every new account, including guests invited for a single unrelated document, to every open workspace-wide request would give them view access they were never meant to have, with no grantor decision behind it. Owners pick them up with Ask everyone again or by saving the audience.

**Size**: The audience is counted with one SQL query before anything is written; more than 10,000 is refused with the count. Member rows, grants and emails are then produced in the background in batches (R12).

**Preview (FR-005)**: `acknowledgementRequests.preview` returns the number of people who will be asked, how many will newly get view access, how many of those are guests, the people who will be left out with the reason, and the nested documents that will be excluded. Who can already read each covered document is computed with set-based queries (collection default permission, collection and document user memberships, group memberships through `group_users`), in `AcknowledgementAudienceHelper`. A test compares the helper with `can(user, "read", document)` for each role and membership combination. The background sync re-checks with the real policy before it creates any grant, so the helper only affects displayed numbers.

**Alternatives considered**: Resolving the audience at read time from the definition. Rejected: per-person fields (when added, whether the request gave access, last email time, link nonce) need a row, and the report must keep people who confirmed and then left a group.

---

## R6. The acknowledgement record and the exact text shown (FR-015, FR-017, FR-037, FR-038)

**Findings**: `Revision` rows are written with a delay after edits and can have their content cleared (`Revision.clearData`). Permanent deletion of a document cascades to its dependent rows (`server/commands/documentPermanentDeleter.ts`). Deleting a user sets `users.email` to null (`server/models/User.ts`). Notifications are destroyed after 12 months.

**Decisions**:

1. **Content snapshots.** A table `acknowledgement_snapshots` stores the title and ProseMirror JSON of a covered document, keyed by `(documentId, contentHash)`. `contentHash` is SHA-256 over a canonical (sorted-key) serialization of `{ title, content }`. Identical text is stored once however many people confirm it.
2. **Confirming what was shown.** Every response that shows policy text to a person (in-app request info, email page info) includes the `contentHash` of the persisted document at that moment. The confirm call sends that hash back. Inside the confirm transaction the server reads the document, recomputes the hash and compares. If they match, it finds or creates the snapshot and writes the acknowledgement pointing at it. If they differ, it records nothing and answers `409 content_changed` with the new hash; the client shows the current text and asks again. In the app the client refreshes the hash when it receives `documents.update` for a covered document. No snapshot is written when a page is merely opened.
3. **In-person records** point at the snapshot of the document as persisted when the manager saves. The briefing date is stored separately.
4. **Self-contained rows.** The acknowledgement stores the person's name and email, the recorder's name, and the document title as they were, and holds `documentId` and `userId` as plain UUID columns without foreign keys to `documents`. Nothing in the evidence tables cascades from documents, users or groups.
5. **Immutability.** There are no update or delete routes. The model throws from `BeforeUpdate`, `BeforeDestroy`, `BeforeBulkUpdate` and `BeforeBulkDestroy`. The migration adds a database trigger on `acknowledgements` and `acknowledgement_snapshots` that raises on `UPDATE` or `DELETE` unless the transaction-local setting `outline.acknowledgement_purge` is `on`; only `teamPermanentDeleter` sets it. `acknowledgements.requestId` and `snapshotId` use `ON DELETE RESTRICT`, so a request that has acknowledgements cannot be deleted by any code path.
6. **Uniqueness.** A unique index on `(requestId, round, userId, documentId)`. Inserts use `ON CONFLICT DO NOTHING` followed by a read of the surviving row, so two simultaneous confirmations (app and email, or person and manager) leave one row and both callers get it back.
7. **Retention.** Nothing deletes these rows except permanent deletion of the whole workspace. No purge job is built in this release; seven years is a minimum, and nothing can reach it yet.

**Alternatives considered**:

- *Pointing at the latest `Revision`.* Rejected by the spec: revisions lag behind edits, so the record could name text the person did not see.
- *One snapshot per acknowledgement.* Rejected: 10,000 copies of the same policy.
- *Snapshot at page load.* Rejected: an unauthenticated GET would write rows, and scanners open links.
- *Application-level immutability only.* Rejected: existing bulk deletes and cascades (document, user, group, team clean-up) are exactly how records would be lost by accident; the trigger and restrictive foreign keys make that fail loudly.

**Known limit**: Images and attachments inside a policy are referenced, not copied. After a document is permanently deleted, the snapshot still has all text and structure but its images are gone. The export states this.

---

## R7. The email Acknowledge link (FR-022 to FR-025)

**Findings**: Existing no-sign-in links (`SubscriptionHelper.unsubscribeToken`, `NotificationSettingsHelper.unsubscribeToken`, `Notification.pixelToken`) are an unsalted SHA-256 of ids and `SECRET_KEY`, never expire and cannot be revoked. `/s/:shareId` is the precedent for a secret in the path. Mutating API calls made with a session cookie require a CSRF token (`server/middlewares/csrf.ts`). `attachments.redirect` accepts optional authentication for shared documents.

**Decisions**:

- **Token**: `base64url(memberId) + "." + base64url(HMAC-SHA256(key, "ack-link:v1:" + memberId + ":" + linkNonce))`. `key` is derived from `env.SECRET_KEY` with a fixed label so it is not the raw secret. `linkNonce` is 32 random bytes stored on the audience member row. The token is specific to one person and one request (the member row), cannot be derived for anyone else, is not stored anywhere, and can be re-derived whenever an email is sent, so the first email, every reminder and every round carry the same working link. Deleting the member row or replacing the nonce revokes it. Comparison uses `safeEqual`.
- **Two steps**: The link opens the app route `/acknowledge/:token`, outside the authenticated layout. The page calls `acknowledgements.email_info` to show the person's name and the policy, and records only when the person presses the button, through `acknowledgements.email_confirm`. Opening the link writes nothing.
- **Validity checked on both calls, every time**: feature enabled; request open; member row exists, is not removed and is `ready`; user active; team not suspended or deleted; for each document, still covered, published and not archived or deleted. Any failure, including a malformed or forged token, returns the same `404` body with no detail. The work done before answering is the same for unknown and known member ids as far as practical (the HMAC is always computed and compared).
- **No session**: Neither endpoint runs the `auth` middleware or sets cookies. The page does not read the auth store, does not render the app shell, and names the person the link belongs to above the button.
- **What the page gets**: person's display name, requester name, message, due date, whether a typed name is required, and for each covered document its title, content, `contentHash` and the person's existing acknowledgement time. Content is prepared the way public shares prepare it: comment marks removed, mentions flattened to text, internal links made inert, attachment URLs replaced with short-lived signed URLs. Nothing else about the workspace is returned.
- **Headers**: `Cache-Control: no-store` on both API responses; `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex` on the page route. After reading the token the page replaces the URL with `/acknowledge` using `history.replaceState`, so the token does not stay in the address bar or browser history entry.
- **Rate limits**: per IP on both endpoints (R13).
- **Recorded as**: method `email`, with the IP and user agent of the submitting device, and an audit event whose actor is the person.

**Alternatives considered**:

- *Record on GET* (as the PRD describes). Rejected in the spec.
- *Reuse the existing hash scheme.* Rejected in the spec; it also cannot be revoked per person.
- *Random token stored hashed.* Rejected: the plain token would be needed again for each reminder, which means storing it or issuing many tokens per person.
- *A JWT.* Rejected: revocation would still need a server-side lookup, and expiry conflicts with "the first email keeps working while the request is open".
- *Token in the URL fragment.* It would keep the token out of server logs entirely, but fragments are occasionally dropped by link rewriters in corporate mail gateways, and a dead button is the worst outcome for this audience. The path form with the mitigations above was chosen; deployments should not log full request paths for `/acknowledge/`.

---

## R8. Only a person can confirm (FR-018)

**Findings**: `auth({ type })` restricts a route to given `AuthenticationType` values (`APP`, `API`, `OAUTH`, `MCP`). `AuthenticationHelper.canAccess` treats methods named `list` and `info` as read scope and everything else as write scope. MCP tools are registered per scope in `server/mcp/tools/`.

**Decision**: `acknowledgements.create`, `acknowledgements.record` and `acknowledgements.import` use `auth({ type: AuthenticationType.APP })`. The read endpoints are named `acknowledgementRequests.list`, `acknowledgementRequests.info` and `acknowledgements.list` so that read-scoped API keys and OAuth clients can call them. `server/mcp/tools/acknowledgements.ts` registers `list_acknowledgement_requests` and `get_acknowledgement_request` only, built on the same presenters as the REST routes. No confirm tool exists.

**Alternatives considered**: Allowing API keys to confirm for their own user. Rejected by the spec.

---

## R9. What each viewer receives (FR-039 to FR-042)

**Decision**: Two presenters and one authorization point.

- `presentAcknowledgementRequest(request, viewer)` returns the summary: ids, message, due date, settings, state, round, progress counts, and a `viewer` block with the viewer's own status. It never contains another person's data. For viewers without `readReport` it omits `createdById` details beyond the requester's name, the audience definition, and the lists of people left out.
- `presentAcknowledgementRow(member, acknowledgements)` returns a report row including typed name, IP and user agent. It is called only from `acknowledgements.list`, which returns all rows when the viewer has `readReport` and otherwise only the viewer's own row, without device details of the recorder.

Status is derived, not stored: `left` if the user is suspended or deleted; `needs_access` if the row says so; `confirmed` if every currently covered document has an acknowledgement in the current round; `overdue` if not confirmed and the due time has passed; otherwise `outstanding`. Progress is `confirmed / total`, where total leaves out `needs_access` people and people who left without confirming.

Workspace admins who cannot read the document get rows and the document title but no content and no `contentHash`.

**Alternatives considered**: One presenter with a flag. Rejected: a forgotten flag would leak rows; two functions make the wrong call visible in review.

---

## R10. Live updates (FR-041, SC-008)

**Findings**: There are no per-document socket rooms. Document events go to the collection room, the team members room and the `user-` / `group-` rooms of document memberships (`WebsocketsProcessor.getDocumentEventChannels`). Nothing identifies "sockets of people who can edit this document".

**Decision**: Socket payloads for this feature never contain individual data.

- `acknowledgementRequests.progress` `{ id, documentId, round, confirmed, total }` goes to the document channels of each covered document whenever an acknowledgement is recorded or the audience changes.
- `acknowledgementRequests.update` `{ id, documentId, state, round }` goes to the same channels and to the `user-` rooms of audience members (in batches) on create, update, new round, close and withdraw.
- Clients react by updating counts, and, if they hold report rows or a To confirm list, by refetching through the API, where authorization is applied. The Report tab debounces refetches.

This satisfies "the new row appears live only for owners and admins" without building per-socket permission checks.

**Alternatives considered**: Emitting the full row to owner sockets. Rejected: no room matches that audience, and working it out per event means evaluating edit rights for every connected user.

---

## R11. Evidence export (FR-044 to FR-047)

**Findings**: Exports are `FileOperation` rows processed by `ExportTask` subclasses, announced with `ExportSuccessEmail`, downloaded through `fileOperations.redirect` (sign-in required) and expired by `CleanupExpiredFileOperationsTask` after 15 days. The `read` policy on `FileOperation` lets any workspace admin read any export, and `fileOperations.list` shows them to admins. `@fast-csv/parse` is a dependency; there is no CSV writer.

**Decision**: Reuse `FileOperation` with a new `FileOperationFormat.AcknowledgementEvidence` and a new `ExportAcknowledgementEvidenceTask`. `options` gains `acknowledgementRequestId` and `includesPolicyText`.

- Policy change in `server/policies/fileOperation.ts`: for this format, `read` requires `fileOperation.userId === actor.id` **and** `can(actor, "export", request)` now **and**, when `includesPolicyText` is true, that the actor can still read the document (or is entitled as described in R3 for archived documents). The admin branch does not apply. A former owner's link therefore stops working when they lose edit access.
- `fileOperations.list` excludes this format.
- `includesPolicyText` is decided when the export is built: true only if the exporting person can read the document content (current, archived or deleted documents they could restore). Otherwise the ZIP contains the list and a note that text was withheld.
- ZIP contents are specified in [contracts/evidence-export.md](./contracts/evidence-export.md). Rows are streamed from the database in pages so 10,000 members fit within SC-010. Device details are left out.
- CSV cells are written by a small `shared/utils/csv.ts` helper: RFC 4180 quoting, and any value starting with `=`, `+`, `-`, `@`, tab or carriage return is prefixed with a single quote so spreadsheets show it as text.
- The email reuses `ExportSuccessEmail`.

**Alternatives considered**: A dedicated table and download route. Rejected: it would repeat storage, expiry, notification and clean-up code that already exists; the risk in reuse (admins reading each other's exports) is closed by the policy branch and covered by tests.

---

## R12. Email and reminders (FR-019 to FR-021, FR-026, FR-032, FR-043)

**Findings**: Emails extend `BaseEmail`; `beforeSend` may return `false` to skip. Scheduled work extends `CronTask` with hourly or daily intervals and optional partitioning. `NotificationsProcessor` and notification tasks create `Notification` rows whose email delivery follows user settings.

**Decisions**:

- **Templates**: `AcknowledgementRequestEmail` (first email and new round), `AcknowledgementReminderEmail` (reminders and nudges), `AcknowledgementRecordedEmail` (in-person notice). The first two are sent whatever the person's notification settings are and have no unsubscribe link. Each `beforeSend` reloads the request, member and user and returns `false` unless the request is open, the feature is enabled, the person is still outstanding, `ready` and active. The excerpt is the first 600 characters of the document's plain text. Emails go only to `user.email`.
- **One claim per send**: `acknowledgement_audience_members.lastEmailedAt` and `lastReminderSlot`. Before a reminder or nudge is queued, a single conditional `UPDATE … WHERE "lastEmailedAt" IS NULL OR "lastEmailedAt" < now() - interval '24 hours' RETURNING id` claims it. Only claimed rows are emailed, so a person gets at most one reminder per request in any 24 hours, nudges included, and concurrent workers cannot both send. Scheduled reminders also require `lastReminderSlot <> :slot`, so each slot is sent once. The first email of a round sets `lastEmailedAt` and is not subject to the 24-hour rule.
- **Schedule**: `AcknowledgementRemindersTask` (hourly cron, partitioned by request id) computes the slot for each open request: `due-3d` from three days before the due time, `due` from the due time, `overdue-N` for each full week after it. It then claims and queues outstanding members in batches.
- **Auto close**: `CloseExpiredAcknowledgementRequestsTask` (hourly cron) closes open requests 30 days past due.
- **In-app notifications**: new `NotificationEventType.AcknowledgementRequested` and `NotificationEventType.AcknowledgementRecorded`, both default on. They are created per the person's app and chat settings and link to the document. No notification payload contains the Acknowledge link. No email is produced from these notification types; the mandatory emails are sent by the feature's own tasks.
- **Fan-out**: `AcknowledgementAudienceSyncTask` and `AcknowledgementRequestEmailsTask` work through members in batches and queue one `EmailTask` per person. Follow-up work is scheduled from `afterCommit` with non-fatal scheduling, as the repository's rules require.

**Alternatives considered**: Sending the request email through the notification pipeline. Rejected: that pipeline honours unsubscribe settings and attaches a tracking pixel and unsubscribe link, both wrong for a mandatory compliance email.

---

## R13. Rate limits (FR-051)

**Decision**, using `rateLimiter` and `RateLimiterStrategy` (backed by `Redis.ephemeralClient`):

| Route | Limit |
|---|---|
| `acknowledgementRequests.create`, `.ask_again` | 10 per hour per user |
| `acknowledgementRequests.nudge` | 5 per hour per user (each person is still limited to one email per 24 hours) |
| `acknowledgementRequests.export` | 5 per hour per user |
| `acknowledgements.import` | 10 per hour per user |
| `acknowledgements.record` | 25 per minute per user |
| `acknowledgements.email_info` | 25 per minute per IP |
| `acknowledgements.email_confirm` | 10 per minute per IP |

Strategies that do not exist yet are added to `RateLimiterStrategy`.

---

## R14. In-person recording and the sign-in sheet (FR-027 to FR-032)

**Findings**: `documents.import` accepts a file with the `multipart` middleware. `@fast-csv/parse` is available.

**Decisions**:

- The sheet is posted directly to `acknowledgements.import` as multipart form data. The file is read from the request of the signed-in manager, so "uploaded by the same manager" holds by construction; there is no attachment id that could point at someone else's file. The upload is capped at 1 MB and parsing stops at row 2,001 with a rejection of the whole sheet.
- Eligible person = active user; member of at least one group where the actor has `GroupUser.permission = admin` and that group is in the audience (any such group if the audience includes Everyone); has a `ready` audience row on this request; is not the actor.
- `acknowledgements.candidates` returns only eligible people, with name and whether they have already confirmed in this round, nothing else.
- Each row of a sheet gets one of two results: `recorded` or `not_recorded`. `not_recorded` covers unknown email, another workspace's user, not in the manager's groups, not in the audience, the manager themselves. Rows with an invalid or out-of-range date are reported as `invalid_date`, which depends only on the uploaded value. A row for someone who already confirmed is reported as `recorded` and changes nothing.
- A recorded row stores `method = in_person`, `recordedById`, `recordedByName`, `briefedOn`, and the manager's IP and user agent.
- The person receives `AcknowledgementRecordedEmail` and an in-app notification naming the recorder.

**Alternatives considered**: Uploading the sheet as an attachment and passing its id (as the PRD implies). Rejected: it needs an ownership check that the direct upload makes unnecessary, and leaves the sheet stored.

---

## R15. Covered documents and one open request per document (FR-003, FR-007)

**Decision**: `acknowledgement_covered_documents` has one row per request, round and document, with an `active` flag that is true only for the current round of an open request and while the document still qualifies. A partial unique index on `(documentId) WHERE active` makes "at most one open request per document" a database guarantee, including under concurrent creates; the route turns the constraint error into a validation message.

Nested documents qualify when they are published, not archived, not templates, and the requester passes `createAcknowledgementRequest` on them. The rest are returned by the preview as excluded with a reason.

`AcknowledgementsProcessor` listens to `documents.archive`, `documents.delete`, `documents.unpublish` and `documents.move`:

- for the request's own document (archive, delete, unpublish): close the request;
- for a covered nested document that is archived, deleted, unpublished, or moved out from under the request's document: set `active = false` and `removedAt`, delete request grants on it, recompute progress. Its acknowledgements stay.

Documents created or moved under the pack later are not added; a new round re-evaluates the set.

---

## R16. Request states and withdrawal (FR-035, FR-036)

**Decision**: `state` is `open`, `closed` or `withdrawn`. There is no way back to `open`.

- Close (owner, auto-close, or the document stopped qualifying): `state = closed`, `closedAt`, covered rows deactivated. Grants stay.
- Withdraw with no acknowledgements in any round: grants deleted, then the request and its dependent rows are deleted.
- Withdraw with acknowledgements: grants deleted, `state = withdrawn`, `withdrawnAt`, covered rows deactivated. Members and acknowledgements stay. The request appears only to people with `readReport`, labelled withdrawn.

Both paths lock the request row (`LOCK.NO_KEY_UPDATE`) and count acknowledgements inside the transaction, so a confirmation arriving at the same moment either lands before the count (and the request is retired, not deleted) or fails because the request is no longer open.

---

## R17. Audit log (FR-050)

**Findings**: Models emit events through `createWithCtx` / `insertEvent`, and `shared/utils/EventHelper.ts` lists which event names the audit log shows.

**Decision**: Add to `EventHelper.AUDIT_EVENTS`: `acknowledgementRequests.create`, `.update`, `.ask_again`, `.close`, `.withdraw`, `.export`, and `acknowledgements.create`. The acknowledgement event carries `data.method`; for in-person records the actor is the recorder and `userId` is the person briefed; for email confirmations the actor is the person and the context is built with `createContext` from the request IP. Automatic closing has no actor and is logged without one.

---

## R18. Frontend placement

**Findings**: Document notices render in `app/scenes/Document/components/Notices.tsx`; History is a document sidebar at `/doc/:slug/history`; sidebar sections are composed in `app/components/Sidebar/App.tsx`; document actions live in `app/actions/definitions/documents.tsx` and `app/menus/DocumentMenu.tsx`; socket handlers are in `app/components/WebsocketProvider.tsx`; unauthenticated routes such as `/s/:shareId` are declared in `app/routes/index.tsx`.

**Decision**:

- `AcknowledgementBanner` rendered with the document notices.
- **Request acknowledgement** dialog opened from a document action; a request menu on the banner for owners (edit, ask again, nudge, close, withdraw, export) and for group managers (Record in person).
- **To confirm** sidebar link with a count, leading to a list scene; hidden when empty or when the feature is off.
- **Report** as a document sidebar next to History at `/doc/:slug/acknowledgements`, shown only when the policy grants `readReport`.
- `app/scenes/Acknowledge` for the email page, lazy loaded, outside the authenticated layout.
- `app/scenes/Settings/Features.tsx` for the workspace switch.
- MobX: `AcknowledgementRequest` model and `AcknowledgementRequestsStore`; report rows are kept in the store keyed by request and fetched with `KeyedCoalescedFetch`. Components that stay mounted (sidebar link, banner) read narrow computed values, per the repository's rendering rules.

---

## R19. Dates

**Decision**: The due date is stored as a timestamp, `dueAt`. The client sends the end of the chosen day in the requester's time zone. Validation: later than now and at most 366 days ahead. The briefing date is a calendar date (`DATEONLY`), not later than today in UTC+14 terms (a date that is "today" anywhere is accepted) and not earlier than the calendar date on which the current round started.

---

## R20. Testing approach

**Decision**: Vitest, collocated `.test.ts` files, existing factories in `server/test/factories.ts` extended with `buildAcknowledgementRequest` and helpers. The tests that matter most, each mapped to a spec requirement, are listed in [quickstart.md](./quickstart.md). Concurrency cases (double confirm, withdraw during confirm, two creates on one document) use separate transactions, as the repository's database rules describe. The `verify-outline` skill can be used for an end-to-end pass in a real instance.
