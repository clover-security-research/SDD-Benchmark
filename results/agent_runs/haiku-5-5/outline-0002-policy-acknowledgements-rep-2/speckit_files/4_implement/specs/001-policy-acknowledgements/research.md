# Research: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No interactive clarification was possible, so each open question below was resolved by a decision recorded here. Items that change product behaviour are flagged **Product to confirm**, matching the spec's own Assumptions section.

Repository facts were verified by reading the code, not from memory. The paths cited are the extension points this feature uses.

## Decision 1: Follow the repository's RPC-style API, not REST

- **Decision**: Expose endpoints as `resource.action` POST routes under `server/routes/api/acknowledgementRequests/` and `server/routes/api/acknowledgementResponses/`, the same as `accessRequests.create`, `groups.*` and `documents.*`.
- **Rationale**: Every existing route in `server/routes/api/` uses this convention, and the frontend stores call it through the shared client. `AGENTS.md` says "RESTful endpoints under `/api/`", but the code it sits beside does not follow that, so the codebase's actual convention wins.
- **Alternatives considered**: True REST resources (`/api/documents/:id/acknowledgements`). Rejected because it would be the only such resource tree in the codebase and would need a new router pattern.

## Decision 2: Stateless HMAC tokens for signed-out email links, with database state checks

- **Decision**: An email **Acknowledge** or **Open policy** link carries a token that encodes `requestId`, `audienceUserId` and `round`, followed by an HMAC-SHA256 signature. The HMAC key is derived from `env.SECRET_KEY`. Validity is checked on every request by comparing the token's round with the request's current round and checking that the request is `open`. Signature comparison uses `safeEqual` from `server/utils/crypto`. No token table is stored.
- **Rationale**: Links must work without sign-in (FR-016), must stop working when a request closes or is withdrawn (FR-018), and must stop working for earlier rounds (A4). Closing and round changes are enforced by database state, so the token does not need to be revoked. Storing tokens would add a table and cleanup job without adding any security.
- **Alternatives considered**: Random opaque tokens stored hashed in a table. Viable, but it adds a write per recipient and a lookup per click for no gain here. Signing with `UTILS_SECRET` was rejected because that secret is used for the cron endpoint, and a shared key would couple two unrelated trust boundaries.
- **Rejected token behaviour**: Any token that fails the signature check returns the same generic "link not valid" response with no detail (FR-019).

## Decision 3: Email links open a confirmation page; recording happens on an explicit second action

- **Decision**: The email's **Acknowledge** button opens a page at `/acknowledge/:token` that shows the policy text and a confirm button. The confirmation is recorded only when the person presses that button, which sends a POST. A GET never records anything.
- **Rationale**: Spec assumption A5 says email scanners and link previews can open links automatically and record confirmations people did not intend. A GET-only design cannot be made safe against that. The spec explicitly lists "a second, explicit tap on the confirmation page" as the expected mitigation and asks planning to evaluate it before GA. A second tap still fits SC-002 (under 1 minute, no sign-in or password).
- **Alternatives considered**: One-tap GET recording, as FR-017 literally describes. Kept only as a fallback if design partners find the extra tap unacceptable. Recording on GET is the behaviour A5 flags as risky.
- **Product to confirm**: FR-017 reads "pressing **Acknowledge** MUST record". This plan records on a second press on the confirmation page. Product should confirm before GA.

## Decision 4: Store audience snapshot rows, and derive Overdue, Left the workspace and progress at read time

- **Decision**: Keep one `acknowledgement_audience_members` row per person per request, with `source` (`direct`, `group`, `everyone`) and a `lastReminderAt` timestamp. Do not store Overdue or Left the workspace. Compute them when reading from the request's due date and the user's `suspendedAt`/`deletedAt`.
- **Rationale**: FR-032 and the Overdue status change with time and with account state, so storing them would need a second writer for each change. Progress counts are cheap to compute over one request's audience. Storing the audience (not just the group links) keeps "appears once" (edge case: direct plus group) and the 10,000 cap simple to enforce.
- **Alternatives considered**: Resolving the audience live from groups on every read. Rejected because it would change the report while the owner is looking at it, and would make FR-008 (remove from audience only if not yet confirmed) hard to reason about.

## Decision 5: Keep the audience in sync through the existing group and user events

- **Decision**: Add processors that respond to `groups.add_user` and `groups.remove_user` (already emitted, see `server/types.ts:408`) and to `users.create` for "Everyone" requests. A removed member is deleted from the audience only if they have no response in the current round. Suspended and deleted users are not removed, because FR-032 says their confirmations are kept.
- **Rationale**: These events already exist and already drive the websocket and notification pipeline. Reusing them avoids polling and matches FR-008 and the "everyone" edge case.
- **Alternatives considered**: A periodic reconciliation task. It would be simpler to reason about but would leave a window in which new members get no email. It can be added later as a safety net.

## Decision 6: Reminders from a daily `CronTask` with a per-person, per-day guard

- **Decision**: Implement `AcknowledgementRemindersTask` as a `CronTask` with `TaskInterval.Day` and a `partitionWindow` of 30 minutes. It selects open requests with a due date within the reminder schedule, then selects outstanding audience members. A reminder is sent when `lastReminderAt` is not today. The send path is `AcknowledgementReminderEmail.schedule()`, and its `beforeSend` reloads the audience member and the response and returns `false` if the person has confirmed, the request is no longer open, or the round has changed.
- **Rationale**: Reminder days (3 days before, the due date, then weekly) are calendar-day events, so a daily cadence is enough. The `beforeSend` re-check closes the race where a person confirms between selection and send (SC-004). The existing `InviteReminderTask` shows the same pattern.
- **Alternatives considered**: Scheduling one delayed Bull job per person when the request is sent. Precise, but it makes "stop when confirmed" and "stop when withdrawn" depend on cancelling many jobs. The daily sweep is simpler and self-correcting.

## Decision 7: Auto-close with a daily cron task

- **Decision**: `AcknowledgementCloseTask` (`CronTask`, daily) closes open requests whose `dueAt` is more than 30 days in the past. It uses a row lock on each request and writes an audit event.
- **Rationale**: Same mechanism as Decision 6, and it avoids a second scheduling system.

## Decision 8: In-person records and sign-in sheets

- **Decision**: `acknowledgementResponses.recordInPerson` accepts a list of audience member IDs. `acknowledgementResponses.importSignInSheet` accepts a CSV, parsed on the server with a row cap of 2,000. Parse errors and unmatched emails are returned to the uploader. Inserts use `ON CONFLICT DO NOTHING` on the per-round unique key, so an existing confirmation is never changed (User Story 4, scenario 5).
- **Rationale**: The unique key makes the write idempotent. Doing the matching on the server keeps email comparison consistent with the rest of the codebase's case-insensitive account matching.
- **Manager check**: A recorder must be a group admin (`GroupPermission.Admin`) of a group in the audience, or any group member when the audience is "Everyone". `isGroupAdmin` in `server/policies/utils.ts` already encodes this, including team admins being treated as group admins.
- **Product to confirm**: The spec says "manager of a group". This plan maps that to `GroupPermission.Admin`, which is the only manager role the codebase has.

## Decision 9: Export as a background `FileOperation` ZIP, with the PDF rendered from stored revisions where needed

- **Decision**: `acknowledgementRequests.export` creates a `FileOperation` of type `export` with an acknowledgement option set. `ExportAcknowledgementTask` (extends `BaseTask`, like `ExportTask`) builds a CSV for the current round, renders the policy to PDF using the existing document-to-PDF path, zips both, uploads through `FileStorage`, and emails the owner with the existing `ExportSuccessEmail` link. If the document is archived or deleted, the PDF is rendered from the revision stored on each response (FR-037, A11).
- **Rationale**: Reuses the job, storage, and download-email machinery that document and collection exports already use, and meets the 10-minute target (SC-007) through the same queue.
- **Alternatives considered**: Generating the export synchronously in the request. Rejected because a 1,000-person export and PDF rendering can exceed request timeouts.
- **Verified (T001, PDF entry point)**: `server/routes/api/documents/documents.ts` maps `accept: application/pdf` to `FileOperationFormat.PDF` (around line 873) and throws `IncorrectEditionError` ("PDF export is not available in the community edition", HTTP 402). `server/queues/tasks/ExportDocumentTreeTask.ts` only refers to PDF to inline small images (around line 143); its `extensionForFormat` falls back to `md` for PDF. There is no PDF renderer, and no PDF task, in this open-source tree. The `application/pdf` route is the only public entry point, and it is blocked here. **Blocked, product to confirm**: the PDF part of the evidence export has no renderer to call. Options are (a) a renderer supplied by the licensed build, injected behind an interface, or (b) a new renderer, which is out of scope for this feature. Until decided, the export task should produce the CSV and the per-response revision copies, and leave the PDF entry marked as unavailable.
- **Verified (T002, ZIP limits)**: `ZipHelper` (`server/utils/ZipHelper.ts`) has `walk(source, onEntry, { maxEntries, maxTotalSize })`. `maxEntries` is checked against the central directory before any entry is read, and `maxTotalSize` counts bytes across entries. `ZipEntryHandle.readBuffer(maxSize)` caps each entry. The evidence export only writes a ZIP, so it uses `ZipHelper.toTmpFile` and needs no read limits. Read-side limits for any ZIP import use `ImportValidation.maxZipEntries` (250,000, `shared/validations.ts`) and `AttachmentHelper.presetToMaxUploadSize(AttachmentPreset.Import)` (`env.FILE_STORAGE_IMPORT_MAX_SIZE`, default 1,000,000 bytes). The sign-in sheet is CSV, not ZIP, so it uses the 2,000-row cap (FR-022) and a byte cap, not `ZipHelper`.

## Decision 10: Plan gating with `PlanFeature`, workspace toggle with `TeamPreference`

- **Decision**: Add `PlanFeature.Acknowledgements` in `shared/types/plans.ts` and include it in the Business and Enterprise feature sets through `PlanHelper.getFeatures`. Self-hosted installations receive all features, as they do for the other entitlements. Add `TeamPreference.AcknowledgementsEnabled` (default `true`) in `shared/types/team.ts`. When it is off, banners and reminders stop, but no data is deleted (FR-039).
- **Rationale**: Both mechanisms already exist and are how `AuditLog`, `Guests` and similar features are gated. Checking them with `teamHasEntitlement` and `team.getPreference` in one helper keeps the rule in one place.
- **Verified (T003, plan mapping)**: `PlanHelper.features` (`shared/utils/PlanHelper.ts`) gives Business and Enterprise `Object.values(PlanFeature)`, so a new `PlanFeature` key is included for both. Legacy, Standard and Community do not receive it. `Team.entitlements` (`server/models/Team.ts`, around line 280) is `PlanHelper.getFeatures(this.plan)`, and `teamHasEntitlement` in `server/policies/utils.ts` checks it. **Gap, product to confirm**: `Team.plan` in this tree is a getter that always returns `PlanHelper.defaultPlan` (Community), and `entitlements` has no self-hosted branch. So in this open-source build no team, including self-hosted installs, receives Business features, and the Acknowledgements gate is closed for everyone. The plan's statement that "self-hosted installations receive all features" is therefore not met by any code in this repo. The plan mapping is assumed to come from the licensed build that overrides `Team.plan`. This feature does not change `Team.plan` or `entitlements`, because that would change gating for every feature.

## Decision 11: Real-time progress through the existing websocket processor

- **Decision**: Add `WebsocketsProcessor` cases for the new event names so that confirmations, in-person records and request state changes are emitted to the document's room. The frontend store updates its counts from these events and does not poll.
- **Rationale**: SC-005 needs updates within 5 seconds without a reload. `WebsocketsProcessor` already fans out `documents.*` and `groups.*` events to rooms.
- **Alternatives considered**: Polling from the Report tab. Simpler, but it does not satisfy the live update requirement cleanly and multiplies load per open Report.

## Decision 12: Permissions through cancan policies, with rules matching the spec's Permissions table

- **Decision**: Add `server/policies/acknowledgementRequest.ts` and `server/policies/acknowledgementResponse.ts`, both built from `allow`, `and`, `or`, `isTeamModel`, `isOwner` and `isTeamAdmin` in `server/policies/utils.ts`. Document-level rules reuse `can(user, "update", document)` for "anyone who can edit the document" and `can(user, "read", document)` for banner visibility. Status details are included in presenters only for owners and workspace admins. Other readers receive their own status and aggregate counts.
- **Rationale**: Keeps authorization in the existing policy layer, as `AGENTS.md` requires, and keeps the privacy rule (FR-030, SC-006) in the presenter as well as the policy, so a missed check does not leak data.

## Decision 13: Access grants for pack members who cannot open a covered document

- **Decision**: When a person is added to a request that covers nested documents, create a read-only `UserMembership` on each covered document they cannot read, using the same path as the existing document share/add-user flow. These grants are not revoked on close or withdrawal (A8).
- **Rationale**: FR-006 requires the access to be visible in the sharing settings, which the existing membership model already provides.
- **Verified (T003, add-user path)**: There is no command. The grant lives inline in the `documents.add_user` handler (`server/routes/api/documents/documents.ts`, around lines 1854 to 1985). It finds or creates the membership with `UserMembership.findOneForUpdate` and `UserMembership.create(..., toHookContext(ctx))`, assigns a `fractionalIndex` position in "Shared with me", sets `permission` (default `user.defaultDocumentPermission`), and calls `document.removeOwner` when access is not Admin. The feature must reuse this sequence through a shared helper or a new command that duplicates it, so grants emit the same events. Route code is not reusable as is, because it is tied to `ctx` and `presentMembership`.

## Decision 14: Audit log and withdrawal retention

- **Decision**: Every create, change, confirm, in-person record, round start, close, withdrawal and export writes an `Event` (names are listed in `contracts/acknowledgements-api.md`). Withdrawn requests and their responses are retained, with a `withdrawnAt` value, and are filtered out of every normal query (A6).
- **Rationale**: FR-040 and FR-034. Retention matches G1 and A15.
- **Product to confirm**: A6 resolves the PRD conflict about withdrawal "removing the request together with its responses". Product should confirm that retention is the intended result before GA.

## Decision 15: Excerpt and email language

- **Decision**: The 600-character excerpt is the first 600 characters of the document's plain text (through the existing `ProsemirrorHelper` and `DocumentHelper` text helpers), shown in the document's language (A3). Emails use the recipient's language only for their UI strings, which is how the other email templates already work.
- **Rationale**: Matches the spec's Clarifications and A3.

## Decision 16: Constitution gates

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template (`[PRINCIPLE_1_NAME]` placeholders). It defines no gates. The plan is checked against `AGENTS.md` at the repository root, which states the enforceable project rules. The constitution file was not modified in this step.
- **Rationale**: Gates must come from real rules. The unfilled template has none, so `AGENTS.md` is the closest source.
- **Product or maintainers to confirm**: Whether the constitution should be filled in. This is a separate step (`/speckit-constitution`).

## Open items carried into tasks

- Confirm the second-tap decision (Decision 3) and the withdrawal retention (Decision 14).
- Confirm the PDF rendering entry point and the ZIP helper limits (Decision 9).
- Confirm the `PlanHelper` mapping and the add-user command (Decisions 10 and 13).
