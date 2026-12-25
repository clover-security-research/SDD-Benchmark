# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan requires tests beside the code and one per file-access path, and SC-006 to SC-008 and SC-010 are defined as test results. In Phase 2 each task includes its own test file. In story phases, test tasks come first and should fail before the implementation.

**Organization**: Tasks are grouped by user story. Shared receiving, verification and file-access work is in Phase 2, because every story depends on it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files, and no dependency on an unfinished task in the same group
- **[Story]**: The user story the task belongs to
- "R5" and similar refer to sections of research.md. "Fields:" lists the `Entity.field` definitions in data-model.md that the task must follow

**Rules for every task** (from `AGENTS.md`): no `any`; JSDoc on exports; no edits to translation files; no new Markdown files; use the loaded model's `id` after slug input. Never log message bodies, secrets, address tokens or confirmation tokens, and pass only ids in task properties. Server tests that use `vi.mock` start with `// @vitest-isolate true`.

## Decisions made while generating tasks

| Decision | Reason |
|---|---|
| US1, US2 and US3 together are the MVP | US1 alone has no way to turn an address on, and unverified mail would be held with no way to release it |
| Both provider endpoints and all their protections are in Phase 2, not US6 | The spec requires them from the start. US6 keeps operator diagnostics, the guide and provider validation |
| Until US4 is done, mail with `+<page>` is filed as a new page. Until US5 is done, `reply+` addresses are treated as unknown | Each story can ship alone with a safe result |
| Four groups of paths are added to the plan's list of files at risk: `revisions.export`; `ExportJSONTask`; attachments reused by id as emoji, avatars or imports; pages created from a template | They read, sign or embed attachments by id in the current code, but the plan does not name them (T021, T022, T023) |
| Limits from R20 go in `shared/validations.ts`, and message states in a new `shared/types/inboundEmail.ts` | The server and the web client use the same values |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, settings and shared types

- [X] T001 Add `email-reply-parser` 3.x and `mailauth` to `package.json` with yarn, run `yarn install` to update `yarn.lock`, and confirm that `yarn build:server` works with both loaded by dynamic `import()`
- [X] T002 [P] Add the settings in the "Settings" table of `contracts/inbound-webhooks.md` to `server/env.ts`, with comma-separated lists parsed to arrays. All are optional, and incomplete values must not stop the server (R19)
- [X] T003 [P] Create `shared/types/inboundEmail.ts` with enums for message kind, message status, origin type and provider, and export it from `shared/types/index.ts`. Fields: data-model.md `InboundMessage.kind`, `InboundMessage.status`, `DocumentEmailOrigin.type`, `InboundDelivery.provider`, `InboundDelivery.status`
- [X] T004 [P] Add an `InboundEmailValidation` object with every limit in R20 to `shared/validations.ts`
- [X] T005 [P] Add `TeamPreference.EmailToOutline` to `shared/types/team.ts` (enum and `TeamPreferences`), its default to `shared/constants.ts`, and `TeamFlag.InboundEmail` to `server/models/Team.ts`. Fields: data-model.md `TeamPreference.EmailToOutline`, `TeamFlag.InboundEmail`
- [X] T006 [P] In `server/types.ts`, allow `data.source = "email"` on `documents.create`, `documents.publish`, `documents.update` and `comments.create`, and add the `email_addresses.create`, `.regenerate` and `.delete` event types (`contracts/api.md`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, page-level file access, receiving, sender verification and the processing pipeline

**⚠️ CRITICAL**: No story can start until this phase is complete. Group B must be finished before any file is created from email, because files created without the flag would stay open to the whole workspace.

### A. Database and models

- [X] T007 Create a migration in `server/migrations/` for `collection_email_addresses`, `inbound_deliveries`, `inbound_messages`, `document_email_origins` and `attachment_grants`, with every column, foreign key, unique constraint and partial index in data-model.md "New tables"
- [X] T008 Create a migration in `server/migrations/` that adds the columns for data-model.md `Attachment.restricted` and `Document.allowEmailAdditions`
- [X] T009 Create a separate migration in `server/migrations/` for the `lower("urlId")` index on `documents`, using `CREATE INDEX CONCURRENTLY` outside a transaction (data-model.md "Migrations")
- [X] T010 [P] Create `server/models/CollectionEmailAddress.ts` with a finder for the active address of a collection, and `localPart` excluded from change sets. Fields: data-model.md `CollectionEmailAddress.teamId`, `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.localPart`, `CollectionEmailAddress.createdById`, `CollectionEmailAddress.lastReceivedAt`, `CollectionEmailAddress.disabledAt`
- [X] T011 [P] Create `server/models/InboundDelivery.ts`. Fields: data-model.md `InboundDelivery.provider`, `InboundDelivery.receiptId`, `InboundDelivery.payloadHash`, `InboundDelivery.providerMessageId`, `InboundDelivery.envelope`, `InboundDelivery.rawKey`, `InboundDelivery.status`, `InboundDelivery.receivedAt`
- [X] T012 [P] Create `server/models/InboundMessage.ts`, shortening `subject` before save instead of failing. Fields: data-model.md `InboundMessage.deliveryId`, `InboundMessage.teamId`, `InboundMessage.kind`, `InboundMessage.emailAddressId`, `InboundMessage.collectionId`, `InboundMessage.commentId`, `InboundMessage.targetSuffix`, `InboundMessage.dedupeKey`, `InboundMessage.messageId`, `InboundMessage.fromEmail`, `InboundMessage.subject`, `InboundMessage.spf`, `InboundMessage.dkim`, `InboundMessage.dmarc`, `InboundMessage.verified`, `InboundMessage.userId`, `InboundMessage.status`, `InboundMessage.reason`, `InboundMessage.heldAt`, `InboundMessage.confirmationRequestedAt`, `InboundMessage.confirmedAt`, `InboundMessage.documentId`, `InboundMessage.createdCommentId`, `InboundMessage.processedAt`
- [X] T013 [P] Create `server/models/DocumentEmailOrigin.ts`. Fields: data-model.md `DocumentEmailOrigin.teamId`, `DocumentEmailOrigin.documentId`, `DocumentEmailOrigin.userId`, `DocumentEmailOrigin.inboundMessageId`, `DocumentEmailOrigin.type`, `DocumentEmailOrigin.subject`, `DocumentEmailOrigin.sentAt`, `DocumentEmailOrigin.receivedAt`, `DocumentEmailOrigin.rawKey`, `DocumentEmailOrigin.rawSize`
- [X] T014 [P] Create `server/models/AttachmentGrant.ts`, and add `restricted` to `server/models/Attachment.ts` with a check that rejects changes after creation. Fields: data-model.md `AttachmentGrant.attachmentId`, `AttachmentGrant.documentId`, `Attachment.restricted`
- [X] T015 [P] Add `allowEmailAdditions` to `server/models/Document.ts`. Fields: data-model.md `Document.allowEmailAdditions`
- [X] T016 Export the new models from `server/models/index.ts`, and add `buildCollectionEmailAddress`, `buildInboundMessage` (with its delivery), `buildDocumentEmailOrigin` and a restricted-attachment builder with grants to `server/test/factories.ts` (depends on T010 to T015)

### B. Files that follow their page's access (R12, FR-022, FR-023)

- [X] T017 Add `authorizeRead` and `filterForDocument` to `server/models/helpers/AttachmentHelper.ts`, with tests in `AttachmentHelper.test.ts`. Unrestricted files keep today's rules. A restricted file needs `read` on a granted page or template now; ownership and admin role do not count. With no page given, `filterForDocument` leaves out all restricted files. Storage modules import this helper, so load models and policies without creating an import cycle
- [X] T018 Require the page id in `ProsemirrorHelper.signAttachmentUrls` (`server/models/helpers/ProsemirrorHelper.tsx`) and `TextHelper.attachmentsToSignedUrls` (`server/models/helpers/TextHelper.ts`), and apply `filterForDocument` in both. Pass it through the options of `toJSON`, `toMarkdown`, `toHTML` and the diff in `server/models/helpers/DocumentHelper.tsx`; for a revision use its `documentId`. Extend the existing helper tests (depends on T017)
- [X] T019 Update every caller to pass the page id, or none for collections: `server/presenters/document.ts`, `server/presenters/collection.ts`, `server/presenters/unfurl.ts`, `server/routes/app.ts`, `server/emails/snippets.ts`, `server/emails/templates/BaseEmail.tsx` (`htmlForData` and the templates that call it), `DocumentPublishedOrUpdatedEmail.tsx` and `ShareDocumentUpdatedEmail.tsx` (depends on T018)
- [X] T020 Use `authorizeRead` in `attachments.redirect` (`server/routes/api/attachments/attachments.ts`), `files.get` (`plugins/storage/server/api/files.ts`) and MCP `fetch` (`server/mcp/tools/fetch.ts`). For restricted files send `Cache-Control: private, no-store` and use 60-second signed URLs. Add tests to `attachments.test.ts`, `files.test.ts` and `server/mcp/tools/fetch.test.ts` (depends on T017)
- [X] T021 Apply `filterForDocument` before embedding or archiving in `documents.export` (`server/routes/api/documents/documents.ts`), `revisions.export` (`server/routes/api/revisions/revisions.ts`), `server/queues/tasks/ExportDocumentTreeTask.ts` and `server/queues/tasks/ExportJSONTask.ts`, with a test for each using a restricted file from another page (depends on T017)
- [X] T022 Refuse restricted files wherever an attachment is reused by id: deny `read`, `update` and `delete` for them in `server/policies/attachment.ts` (which covers `emojis.create`, `emojis.update`, `collections.import` and `documents.import`), and ignore them in `Team.publicAvatarUrl` (`server/models/Team.ts`). Add tests to `server/routes/api/emojis/emojis.test.ts` and `server/models/Team.test.ts` (depends on T014)
- [X] T023 Copy the source page's own grants, limited to files in the copied content, in `server/commands/documentDuplicator.ts`, in `documents.templatize` (`server/routes/api/documents/documents.ts`), in `templates.duplicate` (`server/routes/api/templates/templates.ts`), and in `server/commands/documentCreator.ts` when creating from a template. Do not copy `allowEmailAdditions` or origins. Test that a pasted link to another page's restricted file is not granted to the copy (depends on T017)
- [X] T024 In `server/commands/documentPermanentDeleter.ts`, decide deletion of restricted files by remaining grants, not text search, and cover shared and last grants in `documentPermanentDeleter.test.ts` (depends on T014)
- [X] T025 [P] Honour an explicit `private` ACL in `S3Storage.store` (`server/storage/files/S3Storage.ts`) when `AWS_S3_ACL` is set (R13), with tests in `S3Storage.test.ts`

### C. Receiving from providers (R2, R3, R4)

- [X] T026 Create `server/utils/inboundEmail/InboundEmailHelper.ts` and its test: `isConfigured` (including SMTP), the list of missing settings, `isAvailable(team)` (R19), building, generating and parsing collection addresses (R6), and creating and verifying thread tokens (R8) and confirmation tokens (R17). Test maximum lengths, long and empty collection names, changed letter case and altered tokens
- [X] T027 Add `inboundEmailAvailable` to `server/presenters/team.ts` and `app/models/Team.ts` as defined in `contracts/api.md`, and update `server/presenters/team.test.ts` (depends on T026)
- [X] T028 [P] Create `server/utils/inboundEmail/SnsVerifier.ts` and its test with the steps in R2, in that order, including certificate caching, the fetch limit and building the confirm URL. Test forged, altered, old and future messages, unlisted topics (no request made), look-alike hosts, and commercial, GovCloud and China regions
- [X] T029 [P] Create `server/utils/inboundEmail/SesProvider.ts` and its test: read recipients, envelope sender and verdicts, and read content from SNS or listed S3 locations as in R4, stopping at the size limit. Test unlisted buckets and prefixes, and Outline's own bucket
- [X] T030 [P] Create `server/utils/inboundEmail/MailgunProvider.ts` and its test: signature and time window, payload hash, allowed hosts, API key only to Mailgun hosts, redirects refused, and reading `body-mime` within limits (R3). Test a `forward()` payload, a listed private host and a redirect to an unlisted host
- [X] T031 Create `server/routes/email/index.ts` and `index.test.ts` following "Processing order" and "Responses" in `contracts/inbound-webhooks.md`, including SNS subscription confirmation, and mount it at `/email` beside `/mcp` in `server/services/web.ts`. Test replay with the same and different content, resuming an unfinished claim, 404 when not configured, 503 when queueing fails, and that refused requests store and request nothing (depends on T028, T029, T030, T011)

### D. Processing pipeline (R5, R16, R18, R20)

- [X] T032 [P] Create `server/utils/inboundEmail/evaluateSender.ts` and its test with the full rules in R5. Test forged `X-Mailgun-*` and `Authentication-Results` headers, a pass for a different domain, mixed DKIM signatures on SES, an `l=` tag, several or missing `From` headers, and `mailauth` failing to load (not verified)
- [X] T033 [P] Create `server/utils/inboundEmail/isAutomaticMessage.ts` and its test with the rules in R18, including that `Precedence: list` and `Auto-Submitted: auto-forwarded` are allowed
- [X] T034 [P] Create `server/utils/inboundEmail/InboundEmailLimiter.ts` and its test: separate counters for verified and unverified mail, limits from R20, a once-per-hour limit notice, `Redis.ephemeralClient`, and messages allowed when Redis is unavailable
- [X] T035 [P] Add a timing method to `server/logging/Metrics.ts` for `inbound_email.duration`
- [X] T036 [P] Add an option for automatic-message headers (R18) to `server/emails/mailer.tsx` and an overridable getter to `server/emails/templates/BaseEmail.tsx`, with tests in `mailer.test.tsx`
- [X] T037 Create `server/emails/templates/InboundEmailFailedEmail.tsx` and its test as described in `contracts/ui-and-email.md`. It takes ids only, reloads the user and message in `beforeSend`, and removes line breaks from the subject (depends on T036)
- [X] T038 [P] Create `server/queues/tasks/DeleteStoredFileTask.ts`, which deletes one file by storage key and accepts only keys under `inbound-emails/`
- [X] T039 Create `server/queues/tasks/ReceiveInboundDeliveryTask.ts` and its test: read the raw message within limits, parse headers, run `evaluateSender`, and create one `InboundMessage` per recognised destination with the duplicate key in R16, then queue processing after commit. Update `lastReceivedAt`. Unknown addresses add only a metric. Test several and blind-copied recipients, a missing `Message-ID`, and a forged message that reuses a genuine `Message-ID` (depends on T026, T029, T030, T032, T012)
- [X] T040 Create `server/commands/inboundEmailProcessor.ts` and its test. Apply the checks in plan.md "Processing one message" in the given order, then call a handler for the message kind. The handler prepares files outside the transaction; the processor locks the message row, repeats the checks and commits the result with the final status. Mark unverified messages `held` only when the claimed sender could perform the action. Use a context with no authentication type and no recorded IP address. Follow the transitions in data-model.md "Message states" (Fields: data-model.md `InboundMessage.status`, `InboundMessage.reason`). Test each outcome, suspended and invited users, and access lost before processing (depends on T039, T033, T034)
- [X] T041 Create `server/queues/tasks/ProcessInboundMessageTask.ts` and its test: 4 attempts with exponential delay from 60 seconds, and `onFailed` that marks the message failed, removes files written by the attempt, and tells a verified sender. Emit the metrics and trace ids in plan.md "Observability" (depends on T040, T037, T035, T038)
- [X] T042 Create the hourly `server/queues/tasks/CleanupInboundMessagesTask.ts` and its test: re-queue messages and deliveries stuck for over 15 minutes, delete raw content that is no longer needed, and delete deliveries and messages after 30 days, as in data-model.md "Retention". Fields: data-model.md `InboundDelivery.rawKey`, `InboundDelivery.receivedAt` (depends on T041)

**Checkpoint**: Authenticated messages reach a decided outcome and nothing is filed yet. `yarn tsc` and the Phase 2 tests pass.

---

## Phase 3: User Story 1 - Forward an email into a collection (Priority: P1) 🎯 MVP

**Goal**: Verified mail from someone who can see the collection becomes a published page with its images, files, original message and a confirmation.

**Independent Test**: With an address created by the test factory, process a verified message with a table, an embedded image, a linked image and a PDF. Check the page, its author, its files, the original message and the confirmation. Repeat as a viewer, a non-member and a member without access.

### Tests for User Story 1

- [X] T043 [P] [US1] Write `server/converters/InboundEmailConverter.test.ts`: tables, lists and links; embedded and linked images; file order; plain-text fallback; empty body; skipped files leave a visible note; `javascript:` links and image sources, forms and scripts removed; internal API URLs removed; limits in R20
- [X] T044 [P] [US1] Write `server/commands/inboundEmailFiler.test.ts`: page author, title and position; "Fwd:" kept; empty and over-long subjects; a viewer can file but not edit; restricted files with grants; an origin with its own raw copy; events with `data.source = "email"`; the same message processed 10 times, also in parallel, gives one page
- [X] T045 [P] [US1] Write `server/routes/api/inboundMessages/inboundMessages.test.ts` for `inboundMessages.original`: exact bytes; the headers in R13; refused when signed out, without page access, through a public share, and after access is removed; still available when the feature is off or the log entry has expired

### Implementation for User Story 1

- [X] T046 [P] [US1] Add `createDocumentByEmail` to `server/policies/collection.ts` as in data-model.md "Permissions", with tests in `collection.test.ts`. Leave `createDocument` unchanged
- [X] T047 [P] [US1] Add an `imagesOnly` option and a `restricted` option to `server/commands/attachmentCreator.ts`, and accept `"email"` as an event source in `server/commands/documentCreator.ts`, extending both test files. Fields: data-model.md `Attachment.restricted`
- [X] T048 [US1] Create `server/converters/InboundEmailConverter.ts` following R10 and R11: fixed attachment ids, private restricted files, the standard private-address allowlist (never `allowPrivateIPAddress`), and the limits in R20 (depends on T047)
- [X] T049 [P] [US1] Create `server/emails/templates/InboundEmailFiledEmail.tsx` and its test for new pages, as described in `contracts/ui-and-email.md`. It is sent only to the account email, and cancels if the recipient can no longer read the page
- [X] T050 [US1] Create `server/commands/inboundEmailFiler.ts` and connect it as the collection handler in `server/commands/inboundEmailProcessor.ts`. In the processor's transaction, create and publish the page without setting `ownerIds`, set `documentId` on its files, write grants and the `page` origin, and queue the confirmation after commit. Remove prepared files if the repeated checks fail. Fields: data-model.md `DocumentEmailOrigin.type`, `DocumentEmailOrigin.rawKey`, `DocumentEmailOrigin.inboundMessageId` (depends on T046, T048, T049)
- [X] T051 [US1] Create `server/routes/api/inboundMessages/{index,schema,inboundMessages}.ts` with `inboundMessages.original` for `GET` and `POST`, register it in `server/routes/api/index.ts`, and add `original` as `Scope.Read` in `shared/helpers/AuthenticationHelper.ts` with a test (R13)
- [X] T052 [P] [US1] Schedule deletion of raw files in `server/commands/documentPermanentDeleter.ts` (origin keys, read before rows cascade) and `server/commands/teamPermanentDeleter.ts` (origin and delivery keys), extending both test files
- [X] T053 [US1] Add `emailOrigins` to `documents.info` through `server/presenters/document.ts` and `server/routes/api/documents/documents.ts`, for signed-in readers only and never for public shares, with tests in `documents.test.ts`
- [X] T054 [US1] Add `emailOrigins` to `app/models/Document.ts`, and show "Sent by <name> via email" with **View original message** (opens in a new tab) in `app/scenes/Document/components/DocumentMeta.tsx` for a `page` origin (depends on T051, T053)

**Checkpoint**: Mail to an existing address is filed end to end.

---

## Phase 4: User Story 2 - Turn on and control a collection's address (Priority: P1) 🎯 MVP

**Goal**: Managers can turn email on, copy, regenerate and turn off. Everyone who can see the collection can copy the address.

**Independent Test**: As a manager, turn on, copy, regenerate and turn off. As a viewer, guest, non-member and anonymous visitor, check what is visible and refused. Check that mail to an old address ends as Address turned off.

### Tests for User Story 2

- [X] T055 [P] [US2] Write `server/routes/api/emailAddresses/emailAddresses.test.ts` for every method and role in `contracts/api.md`: slug input, parallel `create` calls leave one active address, personal collections refused, `lastReceivedAt` only for managers, creator never returned, feature unavailable, and events that do not contain the address
- [X] T056 [P] [US2] Add tests to `server/commands/inboundEmailProcessor.test.ts` that a message received before the address was regenerated or turned off is not filed

### Implementation for User Story 2

- [X] T057 [US2] Add `readEmailAddress` and `manageEmailAddress` to `server/policies/collection.ts` as in data-model.md "Permissions", with tests in `collection.test.ts`
- [X] T058 [P] [US2] Add the three `email_addresses.*` events to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts` and to the ignored events in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts`
- [X] T059 [US2] Create `server/presenters/emailAddress.ts` and `server/routes/api/emailAddresses/{index,schema,emailAddresses}.ts`, and register them in `server/presenters/index.ts` and `server/routes/api/index.ts`. Check availability before authorizing, lock the collection row for `create` and `regenerate`, and keep model logic in `server/models/CollectionEmailAddress.ts`. Fields: data-model.md `CollectionEmailAddress.localPart`, `CollectionEmailAddress.disabledAt` (depends on T057, T058)
- [X] T060 [P] [US2] Create `app/models/EmailAddress.ts` and `app/stores/EmailAddressesStore.ts` with fetch (using `KeyedCoalescedFetch`), create, regenerate and delete, and register the store in `app/stores/RootStore.ts`
- [X] T061 [US2] Create `app/scenes/Collection/components/EmailToCollection.tsx` with the address, copy button, manager switch and its notice, and **Regenerate address** and **Turn off email** with confirmations, using the text in `contracts/ui-and-email.md`. Include the help text that mail forwarded automatically must come from the person's own address (depends on T060)
- [X] T062 [US2] Add **Email to collection** to `app/actions/definitions/collections.tsx` and `app/hooks/useCollectionMenuAction.tsx`, hidden when the feature is off or the person lacks the ability, and hidden for non-managers while email is off (depends on T061)
- [X] T063 [US2] Add the "Send email to this collection" footer to `app/scenes/Collection/components/Overview.tsx`, loaded only for signed-in people and never on shared pages (depends on T060)

**Checkpoint**: US1 and US2 work together without test factories.

---

## Phase 5: User Story 3 - Only the real sender can act by email (Priority: P1) 🎯 MVP

**Goal**: Unverified mail is held, and only the account's own mailbox can release it.

**Independent Test**: Send forged, verified, and genuine-but-failing messages. Check that nothing appears for the first and last until the account holder presses the button.

### Tests for User Story 3

- [X] T064 [P] [US3] Add tests to `server/routes/api/inboundMessages/inboundMessages.test.ts` for `pending`, `confirm` and `reject`: the same 404 for a wrong token, unknown id and expired message; single use, also in parallel; no session created; `pending` changes nothing; confirming after the address was turned off or access was lost files nothing
- [X] T065 [P] [US3] Write `server/queues/tasks/SendHeldMessageRequestsTask.test.ts`: at most 5 emails per account per hour, further messages grouped in the next one, at most 20 per email, two tasks running at once, and sent only to the account email
- [X] T066 [P] [US3] Add tests to `server/commands/inboundEmailProcessor.test.ts` that forged messages create no page, addition or comment (SC-006), that a forged copy does not block the genuine message, and that a confirmed message already filed is not filed twice

### Implementation for User Story 3

- [X] T067 [P] [US3] Create `server/emails/templates/InboundEmailConfirmEmail.tsx` and its test. List each message with its own link, compute tokens while rendering so they never enter task properties or logs, and cancel if no message is still held
- [X] T068 [US3] Create `server/queues/tasks/SendHeldMessageRequestsTask.ts` as in R17, and queue it after commit when `server/commands/inboundEmailProcessor.ts` holds a message. Fields: data-model.md `InboundMessage.confirmationRequestedAt`, `InboundMessage.heldAt` (depends on T067)
- [X] T069 [US3] Add `inboundMessages.pending`, `.confirm` and `.reject` to `server/routes/api/inboundMessages/{schema,inboundMessages}.ts` with the locking, rate limit and responses in `contracts/api.md`. Processing changes the duplicate key to its verified form (R16). On rejection, discard the content. Fields: data-model.md `InboundMessage.confirmedAt`, `InboundMessage.dedupeKey`, `InboundMessage.status`
- [X] T070 [US3] Extend `server/queues/tasks/CleanupInboundMessagesTask.ts` and its test to mark held messages not confirmed after 7 days, delete their content, and re-queue missed confirmation requests (depends on T068)
- [X] T071 [US3] Create `app/scenes/InboundMessage.tsx` and add the public `/inbound-message/:id` route to `app/routes/index.tsx` before the authenticated routes. Read the token from the fragment and then remove it from the address bar, require a button press, and show the already-handled and not-found states (depends on T069)

**Checkpoint**: The MVP is complete. It can be enabled for selected cloud workspaces with the `inboundEmail` flag.

---

## Phase 6: User Story 4 - Add an email to an existing page (Priority: P2)

**Goal**: Mail to `<address>+<page>` is added at the bottom of the page when the sender may add to it, and otherwise becomes a new page without revealing why.

**Independent Test**: Send to `+<page id>` as people who can edit, can view with the setting off and on, and cannot view the page. Compare the page, its history and the confirmations.

### Tests for User Story 4

- [X] T072 [P] [US4] Write `server/commands/documentEmailAppender.test.ts`: existing content unchanged, a trailing paragraph kept, a revision by the sender, persisted state reloaded and decoded, concurrent editing and first-editor initialization lose no text, two emails at once are both added, and a page that is too large is unavailable
- [X] T073 [P] [US4] Add tests to `server/commands/inboundEmailProcessor.test.ts` for finding the page (R7): page id and full slug, another collection, changed letter case with one and several matches, and archived, deleted, draft, template, other-workspace, hidden and unknown pages, all giving the same new page and confirmation

### Implementation for User Story 4

- [X] T074 [P] [US4] Add `updateEmailAdditions` and `addByEmail` to `server/policies/document.ts` as in data-model.md "Permissions", with tests in `document.test.ts`
- [X] T075 [US4] Create `server/commands/documentEmailAppender.ts` following R14: lock the page, add the heading, attribution line and content, normalize with `withTrailingNode`, update with `DocumentHelper.applyToState`, and create a revision, grants and a `section` origin. Fields: data-model.md `DocumentEmailOrigin.type`, `AttachmentGrant.documentId`
- [X] T076 [US4] Find the target page as in R7 and route to the appender in `server/commands/inboundEmailProcessor.ts`, repeating the checks under lock and falling back to `inboundEmailFiler` with one `unavailable` result. Fields: data-model.md `InboundMessage.targetSuffix`, `Document.allowEmailAdditions` (depends on T074, T075)
- [X] T077 [US4] Extend `server/emails/templates/InboundEmailFiledEmail.tsx` and its test with the excerpt above the new section, included only if the recipient can still read the page, and the fixed text for an unavailable page
- [X] T078 [US4] Accept `allowEmailAdditions` in `documents.update` (`server/routes/api/documents/{schema,documents}.ts`) and return it from `documents.info` through `server/presenters/document.ts`, following "Changed methods" in `contracts/api.md`. Test that someone without `update` can send only this field. Fields: data-model.md `Document.allowEmailAdditions` (depends on T074)
- [X] T079 [US4] Add the **Allow additions by email** switch and **Copy email address for this page** (using the page id) to `app/menus/DocumentMenu.tsx`, `app/hooks/useDocumentMenuAction.tsx`, `app/actions/definitions/documents.tsx` and `app/models/Document.ts` (depends on T078)
- [X] T080 [US4] Show "Includes sections added by email" with the list of sections in `app/scenes/Document/components/DocumentMeta.tsx`, without suggesting that the whole page came from one sender

**Checkpoint**: Additions work, and new-page filing is unchanged.

---

## Phase 7: User Story 5 - Reply to a comment from the mail client (Priority: P2)

**Goal**: Replying to a comment notification posts a clean reply in the thread as the sender.

**Independent Test**: Trigger a comment notification, process a reply to its address, and check the thread, author, text and notifications. No collection address is needed.

### Tests for User Story 5

- [X] T081 [P] [US5] Write `server/utils/inboundEmail/parseReply.test.ts`: Gmail, Outlook, Apple Mail and Yahoo replies in several languages, HTML-only replies, signatures, text kept when nothing is recognised, empty results, the input limit, and no mentions, images or hidden links created
- [X] T082 [P] [US5] Write `server/commands/inboundEmailReplier.test.ts`: author, thread and event source; a forwarded notification answered by a colleague; lost access; commenting off for the workspace or collection; deleted thread, deleted or archived page; a resolved thread reopens; an automatic reply is dropped; too long or empty; 10 deliveries give one comment
- [X] T083 [P] [US5] Add tests to `server/emails/templates/NotificationEmails.test.ts` that the three comment emails use the thread address when the feature is available and otherwise keep today's `replyTo`, and that `messageId` and `references` do not change

### Implementation for User Story 5

- [X] T084 [P] [US5] Create `server/utils/inboundEmail/parseReply.ts` following R9, loading `email-reply-parser` on demand
- [X] T085 [US5] Recognise `reply+` addresses in `server/queues/tasks/ReceiveInboundDeliveryTask.ts` and its test. Verify the token before loading the thread, and leave `collectionId` empty. Fields: data-model.md `InboundMessage.kind`, `InboundMessage.commentId`, `InboundMessage.collectionId`
- [X] T086 [US5] Create `server/commands/inboundEmailReplier.ts` and connect it as the reply handler in `server/commands/inboundEmailProcessor.ts`. Check `comment` on the page, unresolve the root before creating the reply, and send `InboundEmailFailedEmail` to a verified sender when it is not posted. Fields: data-model.md `InboundMessage.createdCommentId`, `InboundMessage.status` (depends on T084, T085)
- [X] T087 [US5] Set `replyTo` to the thread address in `server/emails/templates/CommentCreatedEmail.tsx`, `CommentMentionedEmail.tsx` and `GroupCommentMentionedEmail.tsx` through one shared function (depends on T086, so that no address is sent out before replies work)

**Checkpoint**: Replies work with or without collection addresses.

---

## Phase 8: User Story 6 - Connect a mail provider to a self-hosted instance (Priority: P2)

**Goal**: An operator can connect SES or Mailgun from the guide, and sees clearly what is missing if it is incomplete.

**Independent Test**: On a fresh instance follow the guide for each provider and send a message. Then submit forged, replayed and unlisted-source notifications.

### Tests for User Story 6

- [X] T088 [P] [US6] Add complete flows for both providers to `server/routes/email/index.test.ts`, from signed notification to filed page, including a listed topic in a second region without a configuration change, and SC-008: forged, replayed and unlisted sources leave no rows and make no outbound request
- [X] T089 [P] [US6] Add tests to `server/converters/InboundEmailConverter.test.ts` for linked images on a listed internal host, an unlisted one, the cloud metadata address, and names or redirects that lead to them. No request may reach an unlisted host, and the rest of the message must be filed

### Implementation for User Story 6

- [X] T090 [US6] Log one startup error that names each missing or unsafe setting, including an inbound bucket equal to `AWS_S3_UPLOAD_BUCKET_NAME`, from `server/utils/startup.ts` using `InboundEmailHelper`. Log nothing when no inbound setting is present. Add tests to `server/utils/inboundEmail/InboundEmailHelper.test.ts`
- [X] T091 [P] [US6] Add commented settings to `.env.sample`, with a line on each from `contracts/inbound-webhooks.md`
- [X] T092 [US6] Add an "Inbound email" section to `docs/SERVICES.md` for both providers: DNS, SES rules with SNS and S3, Mailgun `store(notify=...)` routes and spam-filter headers, relays with `INBOUND_EMAIL_MESSAGE_HOSTS`, listing internal hosts and its effect on other features, how forwarding affects verification, and that Mailgun mail without DKIM is held (depends on T090)
- [ ] T093 [US6] Follow section 4 of `specs/001-email-to-outline/quickstart.md` with real SES and Mailgun accounts, correct the fixtures in `server/utils/inboundEmail/*.test.ts` if payloads differ, and record the results in the pull request. Needs provider accounts, a domain and a public URL, and blocks general availability (depends on T092)

**Checkpoint**: A new operator can receive a first message in under 10 minutes (SC-005).

---

## Phase 9: User Story 7 - See what happened to messages (Priority: P3)

**Goal**: Managers can see the outcome of each message sent to the collection in the last 30 days.

**Independent Test**: Create one message for each outcome and open the log as a manager and a non-manager.

### Tests for User Story 7

- [X] T094 [P] [US7] Add tests to `server/routes/api/inboundMessages/inboundMessages.test.ts` for `inboundMessages.list`: every outcome, previous addresses, pagination, non-managers refused, `document: null` for a page the reader cannot view, and no undecided messages, replies or entries over 30 days old

### Implementation for User Story 7

- [X] T095 [US7] Create `server/presenters/inboundMessage.ts` with the log entry in `contracts/api.md`, and add `inboundMessages.list` to `server/routes/api/inboundMessages/{schema,inboundMessages}.ts`. Load linked pages in one query and check `read` on each. Fields: data-model.md `InboundMessage.spf`, `InboundMessage.dkim`, `InboundMessage.dmarc`, `InboundMessage.status`
- [X] T096 [P] [US7] Create `app/models/InboundMessage.ts` and `app/stores/InboundMessagesStore.ts` with paginated fetch by collection, and register the store in `app/stores/RootStore.ts`
- [X] T097 [US7] Add the **Recent messages** tab for managers to `app/scenes/Collection/components/EmailToCollection.tsx`, with the status labels in data-model.md "Message states", mail check results, page links and an empty state (depends on T095, T096)

**Checkpoint**: A manager can explain why a message was not filed.

---

## Phase 10: User Story 8 - Turn the feature off for a workspace (Priority: P3)

**Goal**: A workspace admin can stop and restart all filing and replies by email.

**Independent Test**: Turn it off, send to a collection address and an old reply address, confirm a held message, and trigger a comment notification. Turn it on and send again.

### Tests for User Story 8

- [X] T098 [P] [US8] Add tests to `server/commands/inboundEmailProcessor.test.ts` for new, received and confirmed messages while the preference is off, and filing again at the same address when it is turned back on
- [X] T099 [P] [US8] Add tests to `server/routes/api/teams/teams.test.ts` that only admins can change `emailToOutline`

### Implementation for User Story 8

- [X] T100 [US8] Accept the `emailToOutline` preference in `server/routes/api/teams/schema.ts`. Fields: data-model.md `TeamPreference.EmailToOutline`
- [X] T101 [US8] Create `app/scenes/Settings/Features.tsx` with the **Email to Outline** switch, and add **Features** to `app/hooks/useSettingsConfig.ts` for admins when `inboundEmailAvailable` is true (depends on T100)

**Checkpoint**: All stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T102 [P] Add a role and access matrix to `server/models/helpers/AttachmentHelper.test.ts` that covers every path in plan.md "Files at risk of bypassing page access" and those added in T021, T022 and T023, including pages that are moved, shared and unshared (SC-007)
- [X] T103 [P] Add a test to `server/queues/tasks/ProcessInboundMessageTask.test.ts` that logs, metrics tags and task properties contain no message text, address token or confirmation link for filed, held and failed messages (FR-054)
- [X] T104 [P] Check keyboard use, focus order, labels and small screens in `app/scenes/Collection/components/EmailToCollection.tsx`, `app/scenes/InboundMessage.tsx`, `app/scenes/Settings/Features.tsx` and `app/scenes/Document/components/DocumentMeta.tsx`, and fix what fails
- [X] T105 Run `yarn format`, `yarn lint`, `yarn tsc` and the commands in section 1 of `specs/001-email-to-outline/quickstart.md`, and fix any failure
- [ ] T106 Run sections 2 and 3 of `specs/001-email-to-outline/quickstart.md` against a local instance, and record the result of each scenario and the median processing time (SC-002) in the pull request (depends on T105)
  - Local results (24 December 2026, production build, Mailgun mode, local mail catcher; no pull request exists yet to record them in). Section 2: all rows as expected. Section 3: scenarios 1, 3 to 11 and 13 to 15 as expected. Median time from confirming or receiving to filed: 0.1 s (longest 0.8 s, 11 messages).
  - Still open, as they need a real mailbox and provider account (see T093): filing a message with a valid signature without confirmation, and a linked image from a public website (scenario 2). For scenario 12 only the `169.254.169.254` address was tried here; unlisted internal hosts are covered by automated tests.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup and blocks all stories. Inside it, A comes first. Then B and C can run in parallel, and D follows C
- **User Stories (Phases 3 to 10)**: Depend on Phase 2, and on other stories only as shown below
- **Polish (Phase 11)**: Depends on the stories being released

### User Story Dependencies

```text
Phase 2 ─┬─> US1 (P1) ─┬─> US3 (P1)   confirmed mail is filed by US1
         │             ├─> US4 (P2)   reuses the converter, filer and confirmation email
         │             └─> US6 (P2)   guide and end-to-end checks need filing
         ├─> US2 (P1) ───> US7 (P3)   the log is a tab in the US2 dialog
         ├─> US5 (P2)                 independent of collection addresses
         └─> US8 (P3)                 replies also need US5 for its second scenario
```

- US1 and US2 can be built at the same time. US1 uses factory addresses until US2 is done
- US5 may be built at any point after Phase 2, but must not be released before US3. Otherwise unverified replies are held with no way to confirm them
- **Copy email address for this page** (T079) also needs the address store from US2 (T060)
- Release dates in plan.md "Delivery order" put US5 in the cloud beta together with US1 to US3

### Within Each User Story

- Tests are written first and must fail
- Policies and models come before commands, then routes, then the web client
- Several stories change `server/commands/inboundEmailProcessor.ts`, `server/policies/collection.ts`, `server/routes/api/inboundMessages/` and `DocumentMeta.tsx`. Changes to these files are not parallel

### Parallel Opportunities

- Setup: T002 to T006
- Foundational: the models T010 to T015; the providers T028, T029 and T030; then T032, T033, T034, T035, T036 and T038. Group B can run beside C
- Stories: US1, US2 and US5 after Phase 2, then US4, US6 and US7

---

## Parallel Examples

```text
US1  Tests:  T043, T044, T045
     Code:   T046, T047, T049, T052
US2  Tests:  T055, T056
     Code:   T058, T060
US3  Tests:  T064, T065, T066
     Code:   T067 beside T069
US4  Tests:  T072, T073
     Code:   T074 beside T075
US5  Tests:  T081, T082, T083
     Code:   T084 beside T085
US6  Tests:  T088, T089
     Code:   T091 beside T090
US7  Code:   T096 beside T095
US8  Tests:  T098, T099
```

---

## Implementation Strategy

### MVP First (User Stories 1, 2 and 3)

1. Complete Setup and Foundational. Finish group B before any email creates a file
2. Complete US1 and US2, then US3
3. **STOP and VALIDATE**: run quickstart scenarios 1 to 6 and 10 to 13
4. Enable the `inboundEmail` flag for the first cloud workspaces

"Decisions that change the PRD" in spec.md must be approved by Product and Engineering before this release.

### Incremental Delivery

1. MVP plus US5: cloud beta. US5 can move to a later beta if time is short
2. US4 and US7: additions and the delivery log
3. US6 and US8, then Polish: guide, workspace switch and live provider checks before feature freeze

### Parallel Team Strategy

1. One developer takes group B, and another takes C and D, once the models are done
2. After Phase 2: one takes US1 then US4, one takes US2 then US7, and one takes US5 then US3 when US1 is ready

---

## Notes

- Commit after each task or logical group, and stop at any checkpoint to validate
- If a task needs a rule that differs from data-model.md or the contracts, correct the design document first
