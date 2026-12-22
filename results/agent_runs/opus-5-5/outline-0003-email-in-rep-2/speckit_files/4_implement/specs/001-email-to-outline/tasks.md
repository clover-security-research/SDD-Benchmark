---

description: "Task list for Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api.md, provider-webhooks.md, email-addresses.md, ui.md), quickstart.md

**Tests**: Included. The decision was made without the user: plan.md (Technical Context, R22), quickstart.md §1 and `AGENTS.md` ("Write unit tests … in a collocated .test.ts file") all ask for collocated Vitest tests. SC-006, SC-007 and SC-008 also need permission and forged-sender tests. Test tasks come before the implementation tasks of each story. Server tests that use `vi.mock` must start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so that each story can be built and tested on its own. Phases follow the spec's priority order: P1 (US1, US2, US3), then P2 (US4, US5, US7), then P3 (US6).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US7)
- Field constraints are cited as data-model.md `Entity.field` and are not repeated here. data-model.md is the canonical source.

## Path Conventions

Outline monorepo (plan.md "Project Structure"): `server/`, `app/`, `shared/`, `plugins/inbound-email/`. Tests are collocated `*.test.ts` files. `.eml` fixtures live under the existing `server/test/fixtures/` directory.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, configuration and fixtures used by every story

- [X] T001 Add the `email-reply-parser` runtime dependency with `yarn add email-reply-parser`, which updates package.json and yarn.lock (research R23)
- [X] T002 [P] Add `INBOUND_EMAIL_PROVIDER` (`ses` | `mailgun`), `INBOUND_EMAIL_DOMAIN`, `INBOUND_EMAIL_MAX_MESSAGE_SIZE` (default 26214400) and `INBOUND_EMAIL_MAX_ATTACHMENTS` (default 50) with validators and JSDoc to server/env.ts (research R2)
- [X] T003 [P] Create the plugin manifest plugins/inbound-email/plugin.json, following plugins/slack/plugin.json (research R1)
- [X] T004 [P] Create the plugin environment class in plugins/inbound-email/server/env.ts with the SES settings (`INBOUND_EMAIL_SES_TOPIC_ARNS`, `_SES_BUCKET`, `_SES_KEY_PREFIX`, `_SES_REGION`, optional `_SES_ACCESS_KEY_ID`/`_SES_SECRET_ACCESS_KEY`), `INBOUND_EMAIL_SNS_TEST_ENDPOINT` (unset by default) and the Mailgun settings (`_MAILGUN_API_KEY`, `_MAILGUN_WEBHOOK_SIGNING_KEY`, `_MAILGUN_STORAGE_HOSTS`). Add a validator that rejects an SES inbound bucket equal to `AWS_S3_UPLOAD_BUCKET_NAME` (research R2, R5)
- [X] T005 [P] Document every `INBOUND_EMAIL_*` variable as a short SES and Mailgun setup guide in comments in .env.sample (SC-005, plan "No new non-Spec-Kit Markdown files")
- [X] T006 [P] Add the `.eml` fixtures `html-with-images.eml`, `text-only.eml`, `reply-quoted.eml`, `auto-reply.eml`, `dsn.eml` and `many-attachments.eml` (51 parts) to server/test/fixtures/inbound-email/ (quickstart.md Prerequisites)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, availability gates, raw-message reading and the processing skeleton that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 [P] Create shared enums `InboundMessageKind`, `InboundMessageStatus`, `InboundMessageReason`, `InboundMessageOutcome`, `InboundProviderId` and `DocumentEmailSourceKind` in shared/types/inboundEmail.ts, with values taken from data-model.md `InboundMessage.kind`, `InboundMessage.status`, `InboundMessage.reason`, `InboundMessage.provider` and `DocumentEmailSource.kind`. Export them from shared/types/index.ts
- [X] T008 [P] Add `TeamPreference.EmailIn` and its `TeamPreferences` type entry to shared/types/team.ts, and add the default to `TeamPreferenceDefaults` in shared/constants.ts (data-model.md `Team.TeamPreference.EmailIn`)
- [X] T009 [P] Add `TeamFlag.EmailIn` to server/models/Team.ts (data-model.md `Team.TeamFlag.EmailIn`)
- [X] T010 [P] Create the migration server/migrations/<ts>-create-collection-email-addresses.js with `yarn sequelize migration:create --name=create-collection-email-addresses`. Use the columns, foreign keys and indexes in data-model.md §1: `CollectionEmailAddress.id`, `CollectionEmailAddress.teamId`, `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.localPart`, `CollectionEmailAddress.token`, `CollectionEmailAddress.ownerId`, `CollectionEmailAddress.lastReceivedAt`, `CollectionEmailAddress.retiredAt`, `CollectionEmailAddress.retiredById`, `CollectionEmailAddress.createdAt`, `CollectionEmailAddress.updatedAt`, including the partial unique index on `collectionId` where `retiredAt` is null
- [X] T011 [P] Create the migration server/migrations/<ts>-create-inbound-messages.js with the columns, foreign keys (cascade or set null as specified) and all indexes in data-model.md §2: `InboundMessage.id`, `InboundMessage.teamId`, `InboundMessage.provider`, `InboundMessage.providerDeliveryId`, `InboundMessage.recipient`, `InboundMessage.kind`, `InboundMessage.collectionEmailAddressId`, `InboundMessage.requestedTarget`, `InboundMessage.commentThreadId`, `InboundMessage.sourceLocation`, `InboundMessage.rawMessageKey`, `InboundMessage.messageId`, `InboundMessage.fromAddress`, `InboundMessage.fromName`, `InboundMessage.subject`, `InboundMessage.receivedAt`, `InboundMessage.spfVerdict`, `InboundMessage.dkimVerdict`, `InboundMessage.dmarcVerdict`, `InboundMessage.authenticated`, `InboundMessage.status`, `InboundMessage.reason`, `InboundMessage.senderId`, `InboundMessage.actorId`, `InboundMessage.documentId`, `InboundMessage.commentId`, `InboundMessage.skippedAttachments`, `InboundMessage.dedupeKey`, `InboundMessage.confirmationTokenHash`, `InboundMessage.confirmationExpiresAt`, `InboundMessage.confirmedAt`, `InboundMessage.processedAt`, `InboundMessage.createdAt`, `InboundMessage.updatedAt`
- [X] T012 [P] Create the migration server/migrations/<ts>-create-document-email-sources.js with the columns, foreign keys and the (`documentId`, `createdAt`) index in data-model.md §3: `DocumentEmailSource.id`, `DocumentEmailSource.teamId`, `DocumentEmailSource.documentId`, `DocumentEmailSource.kind`, `DocumentEmailSource.senderId`, `DocumentEmailSource.attachmentId`, `DocumentEmailSource.messageId`, `DocumentEmailSource.subject`, `DocumentEmailSource.receivedAt`, `DocumentEmailSource.createdAt`, `DocumentEmailSource.updatedAt`
- [X] T013 [P] Create the Sequelize model server/models/CollectionEmailAddress.ts with associations, model-level validation of data-model.md `CollectionEmailAddress.localPart` and `CollectionEmailAddress.token`, the derived getters `address` and `isActive` (data-model.md §1 "Derived values"), and static `findActiveForCollection`, `findByLocalPart` and an idempotent `createForCollection(collection, user, { transaction })` that sets data-model.md `CollectionEmailAddress.ownerId`. Export it from server/models/index.ts
- [X] T014 [P] Create the Sequelize model server/models/InboundMessage.ts with associations and the validation rules in data-model.md §2, covering data-model.md `InboundMessage.kind`, `InboundMessage.collectionEmailAddressId`, `InboundMessage.commentThreadId`, `InboundMessage.status`, `InboundMessage.confirmationTokenHash`, `InboundMessage.confirmationExpiresAt`, `InboundMessage.documentId` and `InboundMessage.commentId`. Add an `isTerminal` getter and normalize `InboundMessage.spfVerdict`, `InboundMessage.dkimVerdict` and `InboundMessage.dmarcVerdict` to the lowercase verdict set. Export it from server/models/index.ts
- [X] T015 [P] Create the Sequelize model server/models/DocumentEmailSource.ts with associations to `Document`, `User` (sender) and `Attachment`, and data-model.md `DocumentEmailSource.kind` validated against the shared enum. Export it from server/models/index.ts
- [X] T016 Add `buildCollectionEmailAddress`, `buildInboundMessage` and `buildDocumentEmailSource` factories to server/test/factories.ts (depends on T013–T015)
- [X] T017 Create server/models/helpers/InboundEmailHelper.ts with JSDoc. Include `isConfigured()`, `isAvailable(team)`, which checks data-model.md `Team.TeamFlag.EmailIn` on cloud only, and `isEnabled(team)`, which checks data-model.md `Team.TeamPreference.EmailIn` (research R2). Include the `InboundProvider` interface and `SourceLocation` type (data-model.md `InboundMessage.sourceLocation`), plus `registerProvider`/`getProvider` (contracts/provider-webhooks.md "Common"). Include `logContext(inboundMessage)` for the `"inbound-email"` Logger category (research R20)
- [X] T018 Add address generation to server/models/helpers/InboundEmailHelper.ts. `generateToken()` uses `crypto.randomInt` (data-model.md `CollectionEmailAddress.token`). `slugPart(collection)` uses server/utils/slugify.ts, then truncation and the `"collection"` fallback. `buildLocalPart(collection)` builds data-model.md `CollectionEmailAddress.localPart` (research R12). Add `parseRecipient(address)` for the `collection-local` branch of contracts/email-addresses.md: compare the domain case-insensitively, split off the `+page-ref` into `requestedTarget` (data-model.md `InboundMessage.requestedTarget`), take the token from the last `-` and require an exact stored-`localPart` match (depends on T017)
- [X] T019 Add `isAutoGenerated(parsedMessage, envelopeSender)` to server/models/helpers/InboundEmailHelper.ts, implementing every rule in research R17. Do not drop mail only because of `Precedence: list`. Add `buildDedupeKey(scopeId, senderId, messageId)` (data-model.md `InboundMessage.dedupeKey`, research R18), and derive missing Message-IDs as `<deliveryId@provider.inbound>` (data-model.md `InboundMessage.messageId`) (depends on T018)
- [X] T020 [P] Write server/models/helpers/InboundEmailHelper.test.ts covering availability gates (unconfigured, cloud without flag, preference off), token alphabet and length, slug transliteration, truncation to 64 characters and the empty-slug fallback, recipient parsing (unknown token, mismatched slug, `+` sub-address, domain case), every auto-generated rule (including `Precedence: list` not being dropped), and dedupe keys that differ per sender
- [X] T021 Create server/utils/InboundMessageReader.ts. It opens the raw stream for an `InboundMessage.sourceLocation`: `inline` keys are read from Outline FileStorage, and other types go through `InboundEmailHelper.getProvider`. A byte-counting `Transform` destroys the stream past `INBOUND_EMAIL_MAX_MESSAGE_SIZE`. At the same time the bytes are copied to private storage at `inbound-email/<teamId>/<id>.eml`, which sets data-model.md `InboundMessage.rawMessageKey`. Later reads come from that copy. Parsing uses the streaming `MailParser` and aborts at `INBOUND_EMAIL_MAX_ATTACHMENTS + 1` parts. The result is typed as `{ headers, from, subject, messageId, html, text, textAsHtml, attachments[] }` or a `too_large` / `too_many_attachments` limit error (research R7, R8)
- [X] T022 [P] Write server/utils/InboundMessageReader.test.ts. Cover: reading stops as soon as the size limit is passed (assert the bytes consumed, not only the result); the 51-attachment fixture aborts; the durable copy is written and reused on the second read; inline and provider-backed sources are read
- [X] T023 Create server/queues/tasks/ProcessInboundMessageTask.ts with props `{ inboundMessageId: string; confirmed?: boolean }`, `attempts: 4` with exponential backoff, and `onFailed` setting `failed` / `processing_error`. It delegates to `inboundMessageProcessor` (research R18)
- [X] T024 Create server/commands/inboundMessageProcessor.ts with the pipeline skeleton from plan.md "Processing pipeline". Load the row and return when it is terminal. If `InboundEmailHelper.isEnabled` is false, drop with `feature_disabled`. Read through `InboundMessageReader`; on a limit error, fail with `too_large` / `too_many_attachments`. Drop `auto_generated` mail. Store `fromAddress`/`fromName`/`subject`/`messageId` within the column limits of data-model.md `InboundMessage.fromAddress`, `InboundMessage.fromName`, `InboundMessage.subject` and `InboundMessage.messageId`. Match the sender within the team by exact, case-insensitive email equality among active users who are not invited; otherwise drop with `unknown_sender` and send no reply (FR-018, research R10). Dispatch on `kind` to a handler registry. A kind with no handler fails with `processing_error`. Set `status`, `reason`, `processedAt` and `dedupeKey` in the handler's transaction; a unique violation on `dedupeKey` drops the message with `duplicate`. Log only `InboundEmailHelper.logContext` fields (FR-046) (depends on T019, T021, T023)
- [X] T025 Add a static `InboundMessage.recordIntake({ provider, providerDeliveryId, recipients, sourceLocation, verdicts, receivedAt, envelopeSender })` to server/models/InboundMessage.ts. For each recipient on `INBOUND_EMAIL_DOMAIN` it resolves the team with `InboundEmailHelper.parseRecipient` (unresolvable recipients are logged only). It inserts with `ON CONFLICT DO NOTHING` on (`provider`, `providerDeliveryId`, `recipient`) and schedules `ProcessInboundMessageTask` from `afterCommit` with non-fatal scheduling (research R3, R18). Cite data-model.md `InboundMessage.provider`, `InboundMessage.providerDeliveryId`, `InboundMessage.recipient`, `InboundMessage.receivedAt` (depends on T018, T023)
- [X] T026 Write the foundational outcome tests in server/commands/inboundMessageProcessor.test.ts: a terminal row is skipped; feature off → `feature_disabled`; unknown, suspended, deleted and invited senders → `unknown_sender` with no email sent; `auto-reply.eml` and `dsn.eml` → `auto_generated`; the oversized fixture → `failed`. Add server/queues/tasks/ProcessInboundMessageTask.test.ts covering four attempts and the `onFailed` → `processing_error` path

**Checkpoint**: Foundation ready. An `InboundMessage` row with an `inline` source can be processed end to end up to dispatch.

---

## Phase 3: User Story 1 - Forward an email into a collection as a new page (Priority: P1) 🎯 MVP

**Goal**: Mail to an active collection address from a member who can add pages becomes a published top-level page. The page keeps the converted content, images and attachments, has "Sent by … via email", offers a private original message, and the sender gets a confirmation. Unauthenticated mail is held for sender confirmation and is never bounced.

**Independent Test**: Create a collection address with the factory (T016). Record `html-with-images.eml` as an `inline` `InboundMessage` from an editor with aligned SPF/DKIM pass, then run `ProcessInboundMessageTask`. Verify the page, the stored `cid:` and linked images, the PDF file block, `documents.email_sources`, `documents.email_original` (allowed for readers, 404 for others), and the confirmation email. Repeat with failing checks and confirm through `inboundMessages.confirm` (quickstart.md §2 rows 3–5).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, and make sure they FAIL before implementation**

- [X] T027 [P] [US1] Add filing tests to server/commands/inboundMessageProcessor.test.ts. The page is published at the top level and its creator is the sender. The title is the subject unchanged, including "Re:"/"Fwd:". An empty subject gives "Untitled email from <name>". HTML keeps headings, lists, tables and links; text-only mail keeps links; scripts, handlers and `javascript:` links are removed. Attachments within the upload limit become file blocks and larger ones go to `skippedAttachments`. `cid:` and linked images become page attachments, and a failed image keeps its original `src`. The original `.eml` is a private `message/rfc822` attachment. `DocumentEmailSource` is created. Events carry `source: "email"`. A retry reuses the deterministic document and attachment IDs, and the same Message-ID from two different senders gives two pages
- [X] T028 [P] [US1] Add authentication tests to server/commands/inboundMessageProcessor.test.ts. DMARC pass, aligned SPF pass and aligned DKIM pass are processed at once. Unaligned or failed checks lead to `awaiting_confirmation` and a confirmation email to the account address, never to the `From` address. The 11th outstanding hold gives `dropped` / `confirmation_limit`. Verdicts are stored for every message (SC-007)
- [X] T029 [P] [US1] Add alignment unit tests (subdomain alignment, several `d=` domains, the SES topmost `Authentication-Results`) to server/models/helpers/InboundEmailHelper.test.ts
- [X] T030 [P] [US1] Add `documents.email_sources` and `documents.email_original` route tests to server/routes/api/documents/documents.test.ts. Cover a reader, a non-reader (404), a slug `id` input, no attachment ID in the response, and a 302 with `Content-Disposition: attachment` and `Cache-Control: private, no-store`
- [X] T031 [P] [US1] Add the `message/rfc822` guard tests to server/routes/api/attachments/attachments.test.ts (`attachments.redirect` returns 404 to a workspace member who cannot read the document) and to plugins/storage/server/api/files.test.ts (unsigned `files.get`)
- [X] T032 [P] [US1] Write server/routes/api/inboundMessages/inboundMessages.test.ts for `inboundMessages.confirmation_info` and `inboundMessages.confirm`. A different user gets 404. API-key auth is refused. A second use, a wrong token or an expired hold gives the 400 `ValidationError`. A successful confirm schedules `ProcessInboundMessageTask` with `confirmed: true`. Two concurrent confirms succeed only once
- [X] T033 [P] [US1] Write server/emails/templates/InboundEmailFiledEmail.test.ts and server/emails/templates/InboundEmailConfirmSenderEmail.test.ts. Call `send` directly and assert the recipient is the account address, the `Auto-Submitted: auto-generated` and `X-Outline-Notification` headers are set, and the content follows contracts/email-addresses.md
- [X] T034 [P] [US1] Add tests to server/models/helpers/TextHelper.test.ts. With `documentId` and `imagesOnly`, `replaceImagesWithAttachments` sets `documentId` on created attachments, rejects responses that are not images, and keeps the original URL for private-network hosts not in `ALLOWED_PRIVATE_IP_ADDRESSES`

### Implementation for User Story 1

- [X] T035 [P] [US1] Add an optional `documentId` (and keep support for a caller-supplied `id`) to server/commands/attachmentCreator.ts so that email attachments follow the page lifecycle (data-model.md §4, `Attachment.acl` private)
- [X] T036 [P] [US1] Extend `TextHelper.replaceImagesWithAttachments` in server/models/helpers/TextHelper.ts with `{ documentId, imagesOnly }` options. Pass them to `attachmentCreator`/`FileStorage.storeFromUrl` with a 10 s timeout and the size cap, using the default filtered `@server/utils/fetch`. Never set `allowPrivateIPAddress: true` (FR-012, research R9)
- [X] T037 [US1] Add `isAuthenticated({ verdicts, envelopeSender, fromAddress, dkimDomains, sesAuthResults })` to server/models/helpers/InboundEmailHelper.ts. It implements the relaxed alignment rule in research R10 and sets data-model.md `InboundMessage.authenticated`
- [X] T038 [US1] Create `buildInboundEmailContent(inboundMessage, parsed, { actor, document, transaction })` in server/commands/inboundEmailFiler.ts. HTML goes through `DocumentConverter.htmlToProsemirror` without title extraction; text-only mail goes through `textAsHtml`. `cid:` parts become deterministic attachments (data-model.md `Attachment.id` derivation in §4). Remote images go through `TextHelper.replaceImagesWithAttachments`. File parts become `attachment` nodes at the end, or entries in `skippedAttachments` when over `AttachmentHelper.presetToMaxUploadSize` (data-model.md `InboundMessage.skippedAttachments`). The original becomes a private `message/rfc822` `original.eml` attachment (data-model.md `Attachment.contentType`, `Attachment.acl`) (research R9, R15) (depends on T035, T036)
- [X] T039 [US1] Implement `inboundEmailFiler` in server/commands/inboundEmailFiler.ts. In one transaction, create a published top-level document with the deterministic id and title (data-model.md `Document.id`, `Document.title`) through the existing document creation command, with event data `{ source: "email", senderId, inboundMessageId }`. Create a `DocumentEmailSource` of kind `created` (data-model.md `DocumentEmailSource.senderId`, `DocumentEmailSource.attachmentId`, `DocumentEmailSource.messageId`, `DocumentEmailSource.subject`, `DocumentEmailSource.receivedAt`). Set `status = filed`, `documentId`, `actorId`, `dedupeKey` and update `CollectionEmailAddress.lastReceivedAt` (FR-007–FR-014, FR-045) (depends on T038)
- [X] T040 [US1] Register the `collection` kind handler in server/commands/inboundMessageProcessor.ts. If the address is retired, or the collection is deleted or archived, drop with `address_turned_off`. If the sender can `createDocument` in the collection, the actor is the sender and the message goes to `inboundEmailFiler`. Otherwise drop with `no_access`; US5 adds the viewer branch (FR-019, FR-021, FR-022) (depends on T039)
- [X] T041 [US1] Add the authentication gate to server/commands/inboundMessageProcessor.ts after sender matching, unless `confirmed` is set. When `isAuthenticated` is false, hold the message. Set `awaiting_confirmation` with a random 32-byte token, stored only as its SHA-256 hash (data-model.md `InboundMessage.confirmationTokenHash`), and set data-model.md `InboundMessage.confirmationExpiresAt` and `InboundMessage.senderId`. Hold at most 10 messages per user and drop further ones with `confirmation_limit`. Send `InboundEmailConfirmSenderEmail` from `afterCommit` (FR-024, research R10) (depends on T037, T042)
- [X] T042 [P] [US1] Create server/emails/templates/InboundEmailConfirmSenderEmail.tsx (subject, time, target, single link `/email/confirm/<id>?token=…`, expiry, the "If you did not send this, ignore this email." text, and the auto-generated headers) and export it from server/emails/templates/index.ts (contracts/email-addresses.md)
- [X] T043 [P] [US1] Create server/emails/templates/InboundEmailFiledEmail.tsx (page title and link, skipped attachments, a failure variant for `too_large` / `too_many_attachments`, and the auto-generated headers; send only to the account email). Export it from server/emails/templates/index.ts. Schedule it from `afterCommit` in server/commands/inboundMessageProcessor.ts for `filed` and the limit failures only (FR-025)
- [X] T044 [US1] Add the `confirmed` path to server/commands/inboundMessageProcessor.ts and server/queues/tasks/ProcessInboundMessageTask.ts. A row whose `confirmedAt` is set and whose status is `received` skips the authentication gate and reads from `rawMessageKey` (data-model.md `InboundMessage.confirmedAt`)
- [X] T045 [US1] Create server/queues/tasks/CleanupInboundMessagesTask.ts as a daily `CronTask`, following server/queues/tasks/CleanupOldNotificationsTask.ts. Holds past data-model.md `InboundMessage.confirmationExpiresAt` become `dropped` / `not_confirmed` (FR-024). US6 extends this task
- [X] T046 [P] [US1] Create server/presenters/documentEmailSource.ts and export it from server/presenters/index.ts. Present `{ id, kind, sender, subject, receivedAt, hasOriginal }` and never the attachment ID (contracts/api.md `documents.email_sources`)
- [X] T047 [P] [US1] Add the `readEmailSources` ability (`can read document`) to server/policies/document.ts
- [X] T048 [US1] Add `documents.email_sources` and `documents.email_original` (GET and POST) to server/routes/api/documents/documents.ts and their zod schemas to server/routes/api/documents/schema.ts. After loading the document, use its `id`. Return 404 when the user cannot read it. `email_original` redirects to a signed URL (≤ 5 min) with `Content-Disposition: attachment; filename="original.eml"` and `Cache-Control: private, no-store` (FR-013, FR-014) (depends on T046, T047)
- [X] T049 [P] [US1] Add the guard to `attachments.redirect` in server/routes/api/attachments/attachments.ts: a `message/rfc822` attachment with a `documentId` requires `can(user, "read", document)`, otherwise 404 (research R15)
- [X] T050 [P] [US1] Add the same `message/rfc822` read guard to unsigned `files.get` requests in plugins/storage/server/api/files.ts
- [X] T051 [US1] Create server/routes/api/inboundMessages/inboundMessages.ts and server/routes/api/inboundMessages/schema.ts with `inboundMessages.confirmation_info` and `inboundMessages.confirm`. Use `auth({ type: AuthenticationType.APP })`, `transaction()` and `rateLimiter(RateLimiterStrategy.TenPerMinute)` on confirm. Consume the token atomically with a single conditional `UPDATE … RETURNING` (research R11). Schedule `ProcessInboundMessageTask { confirmed: true }` from `afterCommit`. Mount the router in server/routes/api/index.ts (depends on T044)
- [X] T052 [P] [US1] Create the client model app/models/DocumentEmailSource.ts. Add `fetchEmailSources(documentId)` to app/stores/DocumentsStore.ts, deduplicated with `KeyedCoalescedFetch` and kept in an `observable.map` keyed by document ID (contracts/ui.md)
- [X] T053 [US1] Show "Sent by <name> via email", with the name linking to the user, in app/components/DocumentMeta.tsx when a `created` source exists. Use `useComputed` for the narrow value (depends on T052)
- [X] T054 [US1] Add a "View original message" action to app/actions/definitions/documents.tsx (one source → download via `documents.email_original`; several → submenu by date and subject), shown only with `readEmailSources` and `hasOriginal`. Add it to app/menus/DocumentMenu.tsx (depends on T052)
- [X] T055 [US1] Create the scene app/scenes/EmailConfirm.tsx, with the confirmed, expired/used and not-available states and an **Add to Outline** button that calls `inboundMessages.confirm`. Register the lazy route `/email/confirm/:id` in app/routes/authenticated.tsx (contracts/ui.md)

**Checkpoint**: User Story 1 works on its own through the processing task with fixtures. Real mail delivery also needs US7, the provider plugin.

---

## Phase 4: User Story 2 - Turn on, share, regenerate and turn off a collection address (Priority: P1)

**Goal**: Managers and admins turn email on, regenerate it and turn it off. Readers can see and copy the address. Admins can turn the feature off for the workspace.

**Independent Test**: Run server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts for every persona. Then, in the UI as Marco and as Teo, follow quickstart.md §2 rows 1, 2, 9 and 10.

### Tests for User Story 2 ⚠️

- [X] T056 [P] [US2] Write server/models/CollectionEmailAddress.test.ts. Cover: `createForCollection` is idempotent; `regenerate` retires the old row, makes the regenerating user the owner, and blocks a competing regenerate until commit (separate transactions); the partial unique index allows one active row; `retire` is idempotent
- [X] T057 [P] [US2] Write server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts. Cover `info`/`create`/`regenerate`/`delete` for a manager, an admin, an editor, a viewer, a guest, a non-member (404) and a personal collection. Check that slug `collectionId` input persists the canonical UUID, that `owner` is shown only to managers, that the address is `<slug>-<10 chars>@<domain>`, the events and their `data`, and that every route returns 404 when the feature is disabled
- [X] T058 [P] [US2] Add processor tests to server/commands/inboundMessageProcessor.test.ts. Mail to a regenerated old address, a turned-off address, or an archived or deleted collection gives `address_turned_off`. Mail sent while the workspace preference is off gives `feature_disabled`
- [X] T059 [P] [US2] Add `teams.update` tests to server/routes/api/teams/teams.test.ts: `preferences.emailIn` can be changed only by admins and only when the feature is available

### Implementation for User Story 2

- [X] T060 [P] [US2] Add `collections.email_enabled`, `collections.email_regenerated` and `collections.email_disabled` to the `CollectionEvent` union in server/types.ts (data-model.md §9)
- [X] T061 [US2] Add `regenerate(user, { transaction })` and `retire(user, { transaction })` to server/models/CollectionEmailAddress.ts. Lock the active row with `LOCK.NO_KEY_UPDATE` and `lock.of`. Set data-model.md `CollectionEmailAddress.retiredAt` and `CollectionEmailAddress.retiredById`, and insert the new row with data-model.md `CollectionEmailAddress.ownerId` = the regenerating user (FR-002, FR-003, research R12)
- [X] T062 [P] [US2] Add the `readEmailAddress` and `manageEmailAddress` abilities to server/policies/collection.ts and `manageEmailIn` to server/policies/team.ts, following the rules in contracts/api.md "Policies"
- [X] T063 [P] [US2] Create server/presenters/collectionEmailAddress.ts and export it from server/presenters/index.ts. Include `owner` only when the caller has `manageEmailAddress`
- [X] T064 [US2] Create server/routes/api/collectionEmailAddresses/collectionEmailAddresses.ts and schema.ts with `collectionEmailAddresses.info`, `.create`, `.regenerate` and `.delete` per contracts/api.md. Make them thin, with `transaction()` and rate limits. Write events with `{ addressId }` / `{ addressId, previousAddressId }` only. Mount the router in server/routes/api/index.ts (depends on T061–T063)
- [X] T065 [US2] Accept `preferences.emailIn` (boolean) in server/routes/api/teams/schema.ts, and in server/routes/api/teams/teams.ts authorize `manageEmailIn` when it changes
- [X] T066 [P] [US2] Create app/models/CollectionEmailAddress.ts and app/stores/CollectionEmailAddressesStore.ts (`fetchForCollection`, `create`, `regenerate`, `delete`, kept in an `observable.map` keyed by `collectionId`, fetches deduplicated with `KeyedCoalescedFetch`). Register the store in app/stores/RootStore.ts
- [X] T067 [US2] Add the "Copy email address" (`readEmailAddress` and an active address; toast "Email address copied") and "Email to collection…" (`manageEmailAddress`) actions to app/actions/definitions/collections.tsx, and add them to app/menus/CollectionMenu.tsx (depends on T066)
- [X] T068 [US2] Create app/components/CollectionEmailDialog.tsx. When email is off, show the explanation and **Turn on email**. When it is on, show the address with an `aria-label`led copy button, "Anyone who can see this collection can send email here.", **Regenerate address** with the confirmation "The current address will stop working immediately.", and **Turn off email**. Leave a slot for Recent messages (US6) (depends on T066)
- [X] T069 [US2] Add the "Send email to this collection" footer with a copy button to app/scenes/Collection/components/Overview.tsx, shown only with `readEmailAddress` and an active address (depends on T066)
- [X] T070 [US2] Add a "Features" `SettingsSection` with an **Email to Outline** switch that saves `TeamPreference.EmailIn` to app/scenes/Settings/Details.tsx, visible only with `manageEmailIn` (research R21 spec interpretation)

**Checkpoint**: US1 and US2 together let a manager create an address in the UI and have mail filed through it.

---

## Phase 5: User Story 3 - Reply to a comment notification by email (Priority: P1)

**Goal**: Comment notification emails carry a `reply+<thread-token>` Reply-To. Replies from users who can comment are posted to the thread with quotes and signatures removed, and they behave like in-app replies.

**Independent Test**: Trigger a comment notification and assert its Reply-To and the unchanged Message-ID and References. Record `reply-quoted.eml` to that address from an authenticated user and process it. Verify the reply comment, the stripped text, the author, the `comments.create` event and the notifications (quickstart.md §2 row 11).

### Tests for User Story 3 ⚠️

- [X] T071 [P] [US3] Add thread-token tests to server/models/helpers/InboundEmailHelper.test.ts. The token is the same for every recipient, a tampered MAC is rejected with a constant-time compare, the token is lowercase, the local part is 48 characters, and nothing is stored (data-model.md `ThreadReplyToken.token`)
- [X] T072 [P] [US3] Add Reply-To tests for `CommentCreatedEmail`, `CommentMentionedEmail` and `GroupCommentMentionedEmail` to server/emails/templates/NotificationEmails.test.ts: the reply address is used when enabled, the old behaviour is kept when disabled or unconfigured, and Message-ID, References and In-Reply-To are unchanged
- [X] T073 [P] [US3] Add reply tests to server/commands/inboundMessageProcessor.test.ts. A reply is posted as the sender. A forwarded colleague's reply is posted as the colleague. No document access, commenting disabled or a non-member → dropped, with nothing sent. A resolved thread gets the reply, and is reopened only when the sender can `update` the document. An empty reply → `empty_reply`. A deleted thread → `thread_not_found`. Replies while the feature is off are dropped. An unauthenticated reply is held (reuses T041)

### Implementation for User Story 3

- [X] T074 [US3] Add `threadToken(threadId)`, `replyAddress(threadId)` and `verifyThreadToken(token)` to server/models/helpers/InboundEmailHelper.ts, implementing data-model.md `ThreadReplyToken.token`. Extend `parseRecipient` with the `reply-local` branch of contracts/email-addresses.md, so an invalid MAC is logged only and a valid token resolves to the thread's team and sets data-model.md `InboundMessage.commentThreadId` (FR-027)
- [X] T075 [P] [US3] Return `InboundEmailHelper.replyAddress(comment.parentCommentId ?? comment.id)` from `replyTo` in server/emails/templates/CommentCreatedEmail.tsx when `isEnabled(team)`, keeping the current behaviour otherwise (FR-026)
- [X] T076 [P] [US3] Make the same `replyTo` change in server/emails/templates/CommentMentionedEmail.tsx
- [X] T077 [P] [US3] Make the same `replyTo` change in server/emails/templates/GroupCommentMentionedEmail.tsx
- [X] T078 [US3] Create server/commands/inboundEmailReplier.ts. Take the text (plain text first, otherwise HTML converted to text), strip it with `email-reply-parser` plus Outline's own footer markers, and drop it with `empty_reply` if nothing is left. Check `can(sender, "comment", document)` and team commenting. Call `Comment.createWithCtx` with `parentCommentId = threadId` (data-model.md `Comment.parentCommentId`), `createdById = sender` and `commentParser` data, with event data `{ source: "email" }`. Reopen the thread with `unresolve()` + `saveWithCtx` only when the sender can `unresolve` the comment and `update` the document. Set `replied`, `commentId` and `dedupeKey` (FR-028–FR-031, research R16)
- [X] T079 [US3] Register the `reply` kind handler in server/commands/inboundMessageProcessor.ts. If the thread or document is missing, drop with `thread_not_found`. Otherwise call `inboundEmailReplier`. Send no confirmation email for replies (depends on T078)

**Checkpoint**: All three P1 stories work. This completes the cloud beta scope, given a provider from US7.

---

## Phase 6: User Story 4 - Add an email to the bottom of an existing page (Priority: P2)

**Goal**: `<address>+<page>` appends a dated section to a page the sender can edit. Every other target falls back to filing a new page, and the sender sees no difference.

**Independent Test**: Process fixtures addressed to `+<urlId>` and `+<full slug>` for a page the sender can edit, and to a page they cannot edit and a missing ID. Compare the document content before and after, and compare the confirmation emails byte for byte across the fallback cases (quickstart.md §2 row 8).

### Tests for User Story 4 ⚠️

- [X] T080 [P] [US4] Add append tests to server/commands/inboundMessageProcessor.test.ts. A `+urlId` and a `+full-slug` target in the same collection or another collection of the team is appended. Existing content is unchanged after reloading the persisted collaborative state, and a trailing paragraph is kept. The confirmation quotes the paragraph above the new section. Deleted, archived, template, draft, other-team and non-editable targets, and a nonexistent ID, are filed as new pages with `reason = target_unavailable` and a confirmation identical to normal filing. Editability is checked against the sender, never the owner

### Implementation for User Story 4

- [X] T081 [US4] Create server/commands/inboundEmailAppender.ts. Resolve `requestedTarget` with `parseDocumentSlug` and `Document.findByPk(urlId, { userId: sender.id })` scoped to the address's team. Reject deleted, archived, template and draft pages and pages where `can(sender, "update")` is false. Build a level-2 heading `"<received date, team locale> — <subject>"` plus the content from `buildInboundEmailContent`. Apply it through `documentUpdater` with `editMode: "append"`, reading the paragraph above inside the same lock. Create a `DocumentEmailSource` of kind `appended`, use event data `{ source: "email", inboundMessageId }`, and set `appended` (FR-015, FR-016, research R13)
- [X] T082 [US4] In the `collection` handler in server/commands/inboundMessageProcessor.ts, try `inboundEmailAppender` first when `requestedTarget` is set (data-model.md `InboundMessage.requestedTarget`). On any rejection, file a new page with the internal reason `target_unavailable` (FR-017) (depends on T081)
- [X] T083 [US4] Add the appended variant to server/emails/templates/InboundEmailFiledEmail.tsx (page title, link, and the quoted paragraph above the new section). Make the fallback path produce exactly the same output as normal filing (FR-025)

**Checkpoint**: Appending works without changing US1 behaviour.

---

## Phase 7: User Story 5 - Viewers and guests send email to a collection (Priority: P2)

**Goal**: Senders who can read but cannot add pages have their mail filed with the address owner as the acting user. The page still shows the real sender.

**Independent Test**: As a viewer and as a guest with view access, process a fixture. Verify that `createdById` is the owner, the source sender is the viewer, and the log has both. Remove the owner's permission → `owner_no_access`. Regenerate as another manager → filed again (quickstart.md §2 row 6).

### Tests for User Story 5 ⚠️

- [X] T084 [P] [US5] Add viewer and guest persona tests to server/commands/inboundMessageProcessor.test.ts. A viewer or guest with read access → filed, with the owner as actor and the sender recorded. An owner who lost Manage, or who is suspended or removed → `failed` / `owner_no_access`. After regeneration the new owner is used. A non-reader → `no_access`. No collection, page or original becomes readable to anyone who could not read it before (SC-006)

### Implementation for User Story 5

- [X] T085 [US5] Add access-table step 2 to the `collection` handler in server/commands/inboundMessageProcessor.ts. If the sender can `read` the collection but not `createDocument`, use the address owner (data-model.md `CollectionEmailAddress.ownerId`) as the actor when the owner is active and can `createDocument`; otherwise fail with `owner_no_access`. Set data-model.md `InboundMessage.actorId` and `InboundMessage.senderId` separately, and keep `DocumentEmailSource.senderId` as the sender (FR-020, FR-022, research R14)
- [X] T086 [US5] Make sure that in server/commands/inboundEmailFiler.ts the document is created with the actor's permissions and creator, while event data carries `senderId` and the confirmation is still sent to the sender's account address

**Checkpoint**: Viewers and guests can send to collections, and no new access is granted.

---

## Phase 8: User Story 7 - Connect a mail provider on a self-hosted install (Priority: P2)

**Goal**: The `plugins/inbound-email` plugin verifies and records Amazon SES (SNS) and Mailgun notifications. It is registered only when configured, and nothing about email appears otherwise.

**Independent Test**: Run the plugin test files. Follow quickstart.md §2 (Mailgun `body-mime` with curl, rows 13–14), §3 (SES through LocalStack) and §4 (unconfigured install).

### Tests for User Story 7 ⚠️

- [X] T087 [P] [US7] Write plugins/inbound-email/server/providers/SNSVerifier.test.ts with a locally generated RSA certificate served through server/test/msw.ts. Cover: topics not on the allow-list are rejected before any fetch; non-SNS hosts, mismatched regions, ports, userinfo and non-`.pem` paths are rejected; GovCloud and China hosts are accepted; signature versions 1 and 2; a stale `Timestamp`; a certificate over 64 KB; the test endpoint is accepted only when configured; a subscription URL is visited only for an allowed ARN
- [X] T088 [P] [US7] Write plugins/inbound-email/server/providers/MailgunVerifier.test.ts. Cover a valid signature, a bad signature, a timestamp older than 24 h and one more than 5 min ahead, a reused token → rejected, and a Redis error → fail closed
- [X] T089 [P] [US7] Write plugins/inbound-email/server/providers/SESProvider.test.ts and plugins/inbound-email/server/providers/MailgunProvider.test.ts. SES reads only from the allowed bucket and prefix and never from the file-storage bucket. For Mailgun, storage hosts and operator-allowed hosts are accepted, the API key is sent only to Mailgun hosts, redirects are not followed, and the size cap stops reading the stream
- [X] T090 [P] [US7] Write plugins/inbound-email/server/api/inboundEmail.test.ts. Cover SES inline and S3 notifications, recipients fanned out with one row each, a retried delivery giving no duplicate row, non-`Received` notifications ignored, forged notifications → 400/406 with nothing stored or fetched (SC-008), the `169.254.169.254` `message-url` → 406, and both routes → 404 when unconfigured

### Implementation for User Story 7

- [X] T091 [P] [US7] Implement plugins/inbound-email/server/providers/SNSVerifier.ts per research R4 and contracts/provider-webhooks.md, with the verification order, the in-process 24 h LRU certificate cache, `crypto.X509Certificate` subject and validity checks, and the subscription confirmation GET through the filtered fetch (FR-034)
- [X] T092 [P] [US7] Implement plugins/inbound-email/server/providers/SESProvider.ts. Parse the receipt JSON into intake input (verdicts from `receipt.*Verdict`, envelope `mail.source`). Store inline `content` to private storage as `{ type: "inline", key }`. Accept S3 locations only for the allowed bucket and prefix. `openRawMessage` uses a dedicated `S3Client` with the inbound credentials (FR-035, research R5)
- [X] T093 [P] [US7] Implement plugins/inbound-email/server/providers/MailgunVerifier.ts: HMAC with `safeEqual`, the time window, and the single-use token via `SET NX EX 87000` on `Redis.defaultClient`, failing closed (FR-036, research R6, plan Complexity Tracking)
- [X] T094 [P] [US7] Implement plugins/inbound-email/server/providers/MailgunProvider.ts. Validate `message-url` hosts. `openRawMessage` uses `@server/utils/fetch` with `redirect: "manual"`, `Accept: message/rfc2822` and Basic auth only for Mailgun hosts. Read verdicts from `X-Mailgun-Spf` and `X-Mailgun-Dkim-Check-Result`. Store `body-mime` inline up to the size limit. Derive `providerDeliveryId` per contracts/provider-webhooks.md (FR-037)
- [X] T095 [US7] Create plugins/inbound-email/server/api/schema.ts and plugins/inbound-email/server/api/inboundEmail.ts with `POST inboundEmail.ses.webhooks` and `POST inboundEmail.mailgun.webhooks`. They are unauthenticated and rate limited per IP. They verify first, call `InboundMessage.recordIntake`, and respond 200/400/406/503 per contracts/provider-webhooks.md without fetching any content (FR-033) (depends on T091–T094)
- [X] T096 [US7] Create plugins/inbound-email/server/index.ts. It registers the API router and calls `InboundEmailHelper.registerProvider` only when `INBOUND_EMAIL_PROVIDER`, `INBOUND_EMAIL_DOMAIN` and the provider's required settings are present, following plugins/slack/server/index.ts (FR-032)
- [X] T097 [US7] Add an integration test to plugins/inbound-email/server/api/inboundEmail.test.ts. A signed Mailgun `body-mime` webhook from an authenticated member leads, after the queued task runs, to a filed page (end to end through US1)

**Checkpoint**: Real mail reaches Outline through SES or Mailgun.

---

## Phase 9: User Story 6 - Review recent messages in the delivery log (Priority: P3)

**Goal**: Managers see 30 days of messages for the collection's current and previous addresses, with the outcome, mail checks and page link.

**Independent Test**: Seed `InboundMessage` rows with every status and reason across a current and a retired address, plus one 31 days old. Call `inboundMessages.list` as a manager (all recent rows, mapped outcomes, `target_unavailable` shown as Filed) and as an editor (refused). Open Recent messages in the dialog (quickstart.md §2 row 15, §5).

### Tests for User Story 6 ⚠️

- [X] T098 [P] [US6] Add `inboundMessages.list` tests to server/routes/api/inboundMessages/inboundMessages.test.ts. Cover current and retired addresses, ordering newest first, pagination (limit ≤ 100), the 30-day window, outcome mapping (never `target_unavailable`), the sender and actor fields, a link to a page in another collection that grants no access, editors and viewers refused, and slug `collectionId`
- [X] T099 [P] [US6] Write server/queues/tasks/CleanupInboundMessagesTask.test.ts with the clock advanced 8 and 31 days. Holds become `not_confirmed`, rows and their `rawMessageKey` objects are deleted after 30 days, and page `.eml` attachments and `DocumentEmailSource` rows are kept

### Implementation for User Story 6

- [X] T100 [P] [US6] Create server/presenters/inboundMessage.ts and export it from server/presenters/index.ts. Map data-model.md `InboundMessage.status` and `InboundMessage.reason` to the outcome table in data-model.md §2, and present only the fields in contracts/api.md `InboundMessageLogEntry`, with `checks` from data-model.md `InboundMessage.spfVerdict`, `InboundMessage.dkimVerdict` and `InboundMessage.dmarcVerdict`
- [X] T101 [US6] Add `inboundMessages.list` to server/routes/api/inboundMessages/inboundMessages.ts and its schema to server/routes/api/inboundMessages/schema.ts. Authorize `manageEmailAddress`, join through all of the collection's addresses, limit to the last 30 days, order by `createdAt DESC` and paginate (FR-041) (depends on T100)
- [X] T102 [US6] Extend server/queues/tasks/CleanupInboundMessagesTask.ts to delete rows older than 30 days in batches, like CleanupOldEventsTask, and to schedule deletion of their `rawMessageKey` objects (FR-042)
- [X] T103 [P] [US6] Create app/models/InboundMessage.ts and app/stores/InboundMessagesStore.ts (paginated per collection with `fetchPage`) and register the store in app/stores/RootStore.ts
- [X] T104 [US6] Create app/components/CollectionEmailDialog/RecentMessages.tsx using app/components/Table.tsx (Time, Sender, Subject, Outcome with text badges, SPF/DKIM/DMARC badges, Page link, semantic header cells). Add it to the Recent messages section of app/components/CollectionEmailDialog.tsx (depends on T068, T103)

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Quality, security and validation across stories

- [X] T105 [P] Check that every new log call in server/commands/inbound*.ts, server/utils/InboundMessageReader.ts and plugins/inbound-email/server/ uses `InboundEmailHelper.logContext` and does not log bodies, subjects, attachments, tokens or keys (FR-046)
- [X] T106 [P] Check JSDoc on every exported function and class in the new server, plugin and app files, member ordering and named exports (`AGENTS.md`)
- [X] T107 Run a permission review of every new route and ability against the spec's persona access table (SC-006) and the forged-sender cases (SC-007). Add any missing cases to the existing test files listed above
- [X] T108 Run `yarn tsc`, `yarn lint` and `yarn format`, and fix all issues in the changed files
- [X] T109 Run every test file listed in quickstart.md §1 and walk through quickstart.md §2–§5 manually

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001–T006 can start at once.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories. Order inside the phase: T007–T015 run in parallel → T016 and T017 → T018 → T019 → T021 and T023 → T024, T025 → tests T020, T022 and T026 alongside their code.
- **User stories (Phases 3–9)**: All depend on Foundational.
- **Polish (Phase 10)**: Depends on the stories being shipped.

### User Story Dependencies

- **US1 (P1)**: Needs only Foundational. Its tests create addresses with factories.
- **US2 (P1)**: Needs only Foundational. It is the user-facing way to create the addresses that US1 files into.
- **US3 (P1)**: Needs only Foundational for authenticated replies. Holding unauthenticated replies reuses the US1 confirmation gate (T041, T051, T055).
- **US4 (P2)**: Depends on US1 (`buildInboundEmailContent`, `InboundEmailFiledEmail`, the filing fallback).
- **US5 (P2)**: Depends on US1 (the `collection` handler) and uses US2's `regenerate` for ownership transfer.
- **US7 (P2)**: Needs only Foundational (`InboundMessage.recordIntake`, `InboundProvider`). Its end-to-end test (T097) needs US1.
- **US6 (P3)**: Depends on US2 (dialog, `manageEmailAddress`) and extends US1's cleanup task.

### Within Each User Story

- Tests are written first and fail before implementation.
- Models and helpers → commands → routes and presenters → client stores → UI.
- Tasks editing the same file (for example server/commands/inboundMessageProcessor.ts or server/models/helpers/InboundEmailHelper.ts) are sequential and not marked [P].

### Parallel Opportunities

- Setup: T002–T006.
- Foundational: the three migrations T010–T012, the three models T013–T015, and the shared type and flag edits T007–T009.
- US1: the tests T027–T034; T035, T036, T042, T043, T046, T047, T049, T050 and T052 touch different files.
- US2: tests T056–T059; T060, T062, T063 and T066.
- US3: T075–T077 (three email templates).
- US7: the four provider modules T091–T094 and their tests T087–T089.
- After Foundational, US1, US2, US3 and US7 can be built in parallel by different people.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Filing tests in server/commands/inboundMessageProcessor.test.ts"            # T027 (then T028 in the same file)
Task: "documents.email_sources/email_original tests in server/routes/api/documents/documents.test.ts"  # T030
Task: "rfc822 guard tests in server/routes/api/attachments/attachments.test.ts and plugins/storage/server/api/files.test.ts"  # T031
Task: "Confirm route tests in server/routes/api/inboundMessages/inboundMessages.test.ts"  # T032
Task: "Template tests in server/emails/templates/InboundEmail*.test.ts"             # T033

# Launch independent US1 building blocks together:
Task: "Optional documentId in server/commands/attachmentCreator.ts"                # T035
Task: "documentId/imagesOnly in server/models/helpers/TextHelper.ts"               # T036
Task: "InboundEmailConfirmSenderEmail in server/emails/templates/"                 # T042
Task: "documentEmailSource presenter in server/presenters/documentEmailSource.ts"  # T046
Task: "readEmailSources in server/policies/document.ts"                            # T047
```

## Parallel Example: User Story 7

```bash
Task: "SNSVerifier in plugins/inbound-email/server/providers/SNSVerifier.ts"        # T091
Task: "SESProvider in plugins/inbound-email/server/providers/SESProvider.ts"        # T092
Task: "MailgunVerifier in plugins/inbound-email/server/providers/MailgunVerifier.ts"  # T093
Task: "MailgunProvider in plugins/inbound-email/server/providers/MailgunProvider.ts"  # T094
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: run the US1 tests and quickstart.md §2 rows 3–5 with fixtures processed through the task.
5. To receive real mail in a demo, add the Mailgun half of US7 (T088, T089, T093–T097). This decision was made without the user: US7 is P2 in the spec, but it is the only path for real mail, so the cloud beta (US1–US3) needs at least one provider from US7 before deployment.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → filing works from fixtures (MVP).
3. US2 → managers turn addresses on and off in the UI.
4. US3 → reply by email.
5. US7 → SES and Mailgun intake (required to deploy the beta).
6. US4 → appending, then US5 → viewers (12 February 2027 milestone).
7. US6 → delivery log (12 February 2027 milestone).

### Parallel Team Strategy

1. The team completes Setup and Foundational together.
2. Then: Developer A takes US1 → US4 → US5 (processor and content). Developer B takes US2 → US6 (addresses, UI and log). Developer C takes US7 (provider plugin) and then US3 (replies).

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to a story in spec.md for traceability.
- The spec interpretations in plan.md (FR-030 reopen rule, the location of the FR-043 switch, the FR-041 outcomes, the confirmation cap) are built as described in research.md and stay flagged for product review.
- Do not add translation strings manually; UI strings are extracted automatically.
- Commit after each task or logical group, and stop at any checkpoint to validate a story on its own.

## Implementation Notes

Decisions made during `/speckit-implement` without a reviewer available:

1. **Deterministic IDs**: `InboundEmailHelper.deterministicId(...parts)` formats a SHA-256 digest as a version 4 UUID, not uuidv5 as data-model.md says, because `Document`/`Attachment` ids are validated with `IsUUID(4)`.
2. **`InboundMessage.envelopeSender`** (VARCHAR 320) was added. SPF alignment and loop detection need it, and data-model.md does not list it.
3. **Plugin router**: the inbound-email plugin always mounts its router, and each webhook returns 404 unless the feature is configured and the provider matches. Providers are registered only when configured. This keeps the routes testable, because plugins load before tests set env.
4. **Outcome `processing`**: added to `InboundMessageOutcome` for rows still in `received`. List entries also include `status`.
5. **Email templates** use default exports, because the template registry reads `module.default`.
6. **Appended section heading date** uses `env.DEFAULT_LANGUAGE`, because teams have no language setting.
7. **Size-limit failures**: the reader returns the headers, From and subject when the header block was read before the limit. The failure email goes to a matched sender unless the mail was automatic.
8. **Append path**: `documentUpdater` gained an `appendNodes` (ProseMirror JSON) prop backed by `DocumentHelper.appendNodesToDocument`. The appender locks the document row and reloads it with state.
9. **Dedupe key**: built from the address id (or thread id), the sender id and the Message-ID, falling back to the inbound message id.
10. **Unsafe links**: link marks whose scheme is not http, https or mailto (for example `javascript:`) are removed when filing; the link text is kept.
11. **Recent messages UI**: uses a plain accessible table instead of `Table.tsx`, which scrolls with the window and does not work inside a modal.
12. **T109**: every automated test file in quickstart.md §1 passes. The manual walkthrough in §2–§5 needs a live SES or Mailgun account and was not run; T097 covers the end-to-end path with signed Mailgun webhooks.
