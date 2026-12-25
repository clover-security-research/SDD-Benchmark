# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Test tasks are included. The spec does not explicitly request TDD, but plan.md's Testing strategy names the colocated test files and AGENTS.md requires tests for utilities and business logic. See "Decisions Made Without Clarification" at the end.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. The phases follow the priority order in spec.md: US1, US2 and US3 (P1), US4 and US5 (P2), US6 and US7 (P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks have no story label.
- Repository-relative file paths are given in each description.
- Entity fields are cited as `data-model.md` `Entity.field`. The canonical constraints live there and are not restated here.

## Path Conventions

- Monorepo: `server/` (Koa, Sequelize, queues), `app/` (React, MobX), `shared/` (types, editor)
- Server tests are colocated as `*.test.ts`. Tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.
- Test fixtures go in the existing `server/test/fixtures/` folder. Mocks go in the existing `server/__mocks__/` or `__mocks__/` folders. Do not create new test directories.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration values and shared limits that every later phase reads

- [X] T001 Add the inbound email settings to `server/env.ts`: `INBOUND_EMAIL_PROVIDER` (optional, `ses` or `mailgun`), `INBOUND_EMAIL_DOMAIN`, `SES_INBOUND_BUCKET`, `SES_INBOUND_PREFIX`, `MAILGUN_SIGNING_KEY` and `MAILGUN_API_KEY`. Derive `isInboundEmailEnabled`, which is true only when the provider, its credentials and the domain are all set (research.md Feature gating; FR-040). Read values only through `server/env.ts`, never from `process.env` elsewhere.
- [X] T002 [P] Add commented, optional entries for the same variables to `.env.sample` (a non-Markdown file, so no new documentation file is created)
- [X] T003 [P] Add an `InboundEmailValidation` export to `shared/validations.ts` with the limits from plan.md Constraints: 25 MB raw message, 10 MB linked image, 10 second fetch timeout, 3 redirects, 3 retries and 30-day log retention (spec Edge Cases; FR-028; FR-032)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, gate, provider ingress, policies and the processing task. These MUST be complete before any user story work starts.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create the migration with `yarn sequelize migration:create --name=add-email-to-outline` in `server/migrations/`. It creates `collection_email_addresses` and `inbound_messages`, the outcome enum type, the partial unique index on `collectionId` where `deletedAt IS NULL`, and the unique index on `token`. It also creates the indexes `(teamId)`, unique `(recipient, dedupeKey)`, `(collectionId, createdAt)`, `(documentId)` and `(createdAt)`. Column types follow `data-model.md` `CollectionEmailAddress.token` and `InboundMessage.outcome`, `InboundMessage.recipient`, `InboundMessage.pageLocator`, `InboundMessage.provider`, `InboundMessage.dedupeKey`, `InboundMessage.senderAddress`, `InboundMessage.subject`, `InboundMessage.messageIdHeader`, `InboundMessage.failureReason`, and `InboundMessage.spfResult`, `InboundMessage.dkimResult` and `InboundMessage.dmarcResult`. Creation is not concurrent (new empty tables). The down migration drops both tables and the enum.
- [X] T005 Create `server/models/CollectionEmailAddress.ts` as a paranoid model with a named export. Fields follow `data-model.md` `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.teamId`, `CollectionEmailAddress.token`, `CollectionEmailAddress.createdById` and `CollectionEmailAddress.lastReceivedAt`. Token generation uses `crypto.randomInt` over the alphabet cited in `data-model.md` `CollectionEmailAddress.token`. Add a static active lookup that matches only `deletedAt IS NULL` rows (data-model.md State transitions). Use `observable`-free server code and JSDoc on all exports.
- [X] T006 Create `server/models/InboundMessage.ts` as a model with a named export. Fields follow `data-model.md` `InboundMessage.teamId`, `InboundMessage.collectionId`, `InboundMessage.collectionEmailAddressId`, `InboundMessage.recipient`, `InboundMessage.pageLocator`, `InboundMessage.provider`, `InboundMessage.providerMessageId`, `InboundMessage.dedupeKey`, `InboundMessage.senderAddress`, `InboundMessage.senderUserId`, `InboundMessage.subject`, `InboundMessage.messageIdHeader`, `InboundMessage.outcome`, `InboundMessage.failureReason`, `InboundMessage.spfResult`, `InboundMessage.dkimResult`, `InboundMessage.dmarcResult`, `InboundMessage.documentId`, `InboundMessage.commentId` and `InboundMessage.originalAttachmentId`. Enforce the validation rules in `data-model.md` `InboundMessage.outcome`: filed and added_to_page require `documentId`, replied requires `commentId`, failed requires `failureReason`, and unknown_sender, no_access and address_turned_off never carry `documentId` or `commentId`. Truncate `subject` and `failureReason` to their column widths instead of rejecting them.
- [X] T007 Register `CollectionEmailAddress` and `InboundMessage` in `server/models/index.ts` and add the associations listed under "Relationships" in `data-model.md` (collection to active and deleted addresses, address to messages, collection to messages, document to messages, comment to messages, message to attachment). Depends on T005, T006.
- [X] T008 [P] Add `CollectionEmailAddress` and `InboundMessage` factories to `server/test/factories.ts` so each story's tests can seed an active address without going through the UI. Covers independent testing of US1 and US3 before US2's routes exist.
- [X] T009 [P] Add `TeamFlag.EmailToOutline = "emailToOutline"` to the enum in `server/models/Team.ts` (cloud rollout gate, not visible to admins). Add `TeamPreference.EmailToOutline` to `shared/types/team.ts` with a default of `true` (data-model.md "Team flag and team preference"; FR-038, FR-039).
- [X] T010 [P] Add `AttachmentPreset.EmailOriginal` to `shared/types/attachments.ts` (data-model.md "Attachment preset").
- [X] T011 Map `AttachmentPreset.EmailOriginal` to a private ACL in `presetToAcl` in `server/models/helpers/AttachmentHelper.ts`, so the stored original is never public, and add the case to `server/models/helpers/AttachmentHelper.test.ts`. Depends on T010.
- [X] T012 Create `server/utils/inboundEmail/gate.ts` (new file, see Decisions) with `isInboundEmailAvailable(team)`. It combines three gates: the deployment flag from T001, the cloud-only `TeamFlag.EmailToOutline` (self-hosted skips it), and `TeamPreference.EmailToOutline`. Add `server/utils/inboundEmail/gate.test.ts` (research.md Feature gating; FR-038 to FR-040). Depends on T001, T009.
- [X] T013 Create `server/utils/inboundEmail/types.ts` with `InboundEnvelope`, `MailCheck` (`pass`, `fail`, `none`, `unknown`), the outcome union matching `data-model.md` `InboundMessage.outcome`, and the `source` union (`s3` or `url`), exactly as in `contracts/inbound-provider-webhook.md` "Normalized envelope".
- [X] T014 [P] Create `server/utils/inboundEmail/address.ts` with `buildCollectionAddress`, `parseCollectionAddress` and a token generator. Parsing follows routing rules 1 to 5 in `contracts/mail-addressing.md` "Collection addresses": lowercase, split at the first `+`, take the token after the last `-`, and match only active rows by token. Add `server/utils/inboundEmail/address.test.ts`.
- [X] T015 [P] Create `server/utils/inboundEmail/mailChecks.ts` to normalize SES receipt verdicts and the Mailgun `Authentication-Results` header into `MailCheck` values (research.md Mail checks; FR-030). Add `mailChecks.test.ts`.
- [X] T016 Create `server/utils/inboundEmail/parseMessage.ts` with the size-limited raw read (25 MB, enforced by a byte counter while streaming, not after buffering), a `mailparser` wrapper that extracts the header fields the processor needs, and the loop checks in `contracts/mail-addressing.md` "Inbound loop rules" (FR-034). Add `parseMessage.test.ts`, with `.eml` fixtures added in Phase 3.
- [X] T017 [P] Create `server/utils/inboundEmail/providers/ses.ts` with SNS signature verification (`SigningCertURL` host rule, `SignatureVersion` 1 and 2), `SubscriptionConfirmation` handling with a host-checked `SubscribeURL` fetch, and `Notification` handling that resolves the S3 object from the SES receipt action. The bucket must equal `SES_INBOUND_BUCKET` and the key must sit under `SES_INBOUND_PREFIX`. Read the raw MIME from S3 with `@aws-sdk/client-s3` under the 25 MB limit. Follow `contracts/inbound-provider-webhook.md` "SES signature rules". Add `ses.test.ts` with the SNS certificate and S3 client mocked under the existing mocks folder.
- [X] T018 [P] Create `server/utils/inboundEmail/providers/mailgun.ts` with the HMAC-SHA256 check of `timestamp + token` compared through `safeEqual` from `server/utils/crypto.ts`, the 300-second timestamp window, replay protection with `SET inbound-email:mailgun:<token> 1 NX EX 900` on `Redis.ephemeralClient`, and a `message-url` download with basic auth restricted to the API host allowlist. Verify the `Accept` header and regional hosts against current Mailgun documentation (plan.md Open items). Follow `contracts/inbound-provider-webhook.md` "Mailgun signature rules". Add `mailgun.test.ts` with Redis mocked.
- [X] T019 Create `server/utils/inboundEmail/providers/index.ts` to select the adapter from `INBOUND_EMAIL_PROVIDER`. It returns no adapter for an unconfigured provider or a payload for another provider, so the route can answer 404. Depends on T017, T018.
- [X] T020 Create `server/utils/inboundEmail/index.ts` as the public surface used by routes and tasks, re-exporting the functions from T012 to T019. Every exported function gets JSDoc with `@param` and `@return`. Depends on T012, T014 to T019.
- [X] T021 [P] Add the policies in `server/policies/collection.ts` (a `manageEmail` ability that allows collection managers and workspace admins, FR-036), `server/policies/collectionEmailAddress.ts` (read ability for the address through collection read access, and manage ability for changes and the delivery log) and register both in `server/policies/cancan.ts` (FR-036, FR-037).
- [X] T022 Create `server/commands/inboundEmailProcessor.ts` for the first five steps of the outcome decision order in plan.md: loop or automated mail gives `failed` with "Automated message" and no confirmation; address routing gives `address_turned_off` for a deleted token and a silent drop with no row for an unknown token; a closed gate gives `address_turned_off`; no active sender matching the `From` address (case-insensitive, same team, not suspended) gives `unknown_sender`; a sender who cannot view the collection gives `no_access`. Steps 6 to 8 are added in later phases. Add `inboundEmailProcessor.test.ts` for steps 1 to 5. Depends on T006, T012, T014, T016, T021.
- [X] T023 Create `server/queues/tasks/ProcessInboundEmailTask.ts` extending `BaseTask`. It reads the raw bytes from the envelope source, parses them, loops over the recipients on this instance's domain, and checks dedupe on `(recipient, sha256(raw))`. A duplicate stops the task (FR-031). It calls the processor from T022 and uses `attempts: 4` with exponential backoff. Transient failures throw, and permanent outcomes are recorded without throwing (research.md Retries). Register it where the existing tasks are registered. Add `ProcessInboundEmailTask.test.ts` covering dedupe, retry on transient failure and no retry on a permanent outcome. Depends on T020, T022.
- [X] T024 Create the route module `server/routes/api/inboundEmail/` with `index.ts`, `inboundEmail.ts`, `schema.ts` and `inboundEmail.test.ts`. It serves `POST /api/inboundEmail.receive`: it is unauthenticated and trusts only the provider signature, keeps the raw body for signature checks (`server/middlewares/multipart.ts` for Mailgun forms, text bodies for SNS), returns 401 for a bad or stale signature, 404 when the provider is unconfigured or the payload is for another provider, 200 for accepted, duplicate or non-mail payloads, and 503 when the enqueue fails. It enqueues `ProcessInboundEmailTask` with a job id derived from the provider's notification id. It is not subject to CSRF and is not rate limited (contracts/inbound-provider-webhook.md "Responses"). Mount it in `server/routes/api/index.ts`. Depends on T019, T020, T023.

**Checkpoint**: Ingress, routing for the first five outcomes, the delivery record and the processing task are in place. User stories can begin.

---

## Phase 3: User Story 1 - Forward an Email Into a Collection as a New Page (Priority: P1) 🎯 MVP

**Goal**: A message sent to an active collection address becomes a published top-level page with the subject as title, the converted body, attachments, embedded images, a stored original and a sender confirmation.

**Independent Test**: Seed an active address with the factory from T008. Send a fixture email with an HTML body containing a table, a list and a link, plus one PDF attachment, from a user with access to the collection. Verify one published top-level page with the subject as title, the body, the attachment as a file block at the end, the "Sent by <name> via email" attribution, and a confirmation containing the page link.

### Fixtures and supporting utilities for User Story 1

- [X] T025 [P] [US1] Add `.eml` fixtures to `server/test/fixtures/`: an HTML message with a table, a list and a link; a plain-text-only message; a message with a PDF attachment; a message with a `cid:` embedded image; and a message with an oversize attachment (spec US1 acceptance 1 to 4; FR-005 to FR-007)
- [X] T026 [P] [US1] Create `server/utils/inboundEmail/linkedImages.ts` to copy images linked from the body into Outline. Limits: `https` only, `image/*` only, 10 MB cap enforced while streaming, 10 second timeout, at most 3 redirects with each hop re-checked, and private hosts allowed only on self-hosted instances and only for hosts in `ALLOWED_PRIVATE_IP_ADDRESSES` through the `allowPrivateIPAddress` option of `server/utils/fetch.ts` (FR-008; plan.md Constraints). A failure returns the original link and a reason. Add `linkedImages.test.ts` with `fetch` mocked, covering oversize, wrong content type, redirect to an unexpected host and timeout.
- [X] T027 [P] [US1] Add an optional `headers` field to `SendMailOptions` in `server/emails/mailer.tsx`, so confirmations can set `Auto-Submitted` and `X-Outline-Email` (contracts/mail-addressing.md "Outbound headers").
- [X] T028 [US1] Extend `server/utils/inboundEmail/parseMessage.ts` to select the HTML body, falling back to the plain-text body. Collect `cid:` inline parts and `inline`-disposition parts as embedded images, and collect regular attachments with their sizes. Only these parts may reach `attachmentCreator` (FR-005 to FR-007). Extend `parseMessage.test.ts` with the fixtures from T025. Depends on T025.

### Tests for User Story 1

- [X] T029 [P] [US1] Add `server/commands/documentPermanentDeleter.test.ts` cases verifying that permanently deleting a page also deletes the stored original of its `InboundMessage` rows, and that a soft-deleted page keeps its original (research.md Deletion; FR-041). Depends on T033.

### Implementation for User Story 1

- [X] T030 [P] [US1] Create the filed variant of `server/emails/templates/InboundEmailConfirmationEmail.tsx` and export it from `server/emails/templates/index.ts`. The subject is "Filed in <collection name>". The body holds the page title and a link to the page (contracts/mail-addressing.md "Sender confirmations"; FR-020). Add a template test alongside the existing notification email tests.
- [X] T031 [US1] Create `server/commands/inboundEmailPageCreator.ts`. It calls `documentCreator` with the subject as title (trimmed, "Re:" and "Fwd:" kept, "No subject" when empty, truncated to the document title maximum). The body is `DocumentConverter.convert(html, "message.html", "text/html")` from `server/converters/DocumentConverter.ts`, or the plain-text body as paragraphs. The page is published at the top level of the address's collection, inside one transaction with the `InboundMessage` row. Set the event `data.source = "email"` and `data.inboundMessageId` (FR-004, FR-005; data-model.md Event data). The author is the sender for now; the owner fallback comes in Phase 5. Add `inboundEmailPageCreator.test.ts`. Depends on T028.
- [X] T032 [US1] Add attachments and embedded images to the page creator in `server/commands/inboundEmailPageCreator.ts`. Create them through `server/commands/attachmentCreator.ts`. Attachments no larger than `FILE_STORAGE_UPLOAD_MAX_SIZE` are appended as file blocks at the end of the content. Larger attachments are skipped, with a note on the page and the skip recorded in `InboundMessage.failureReason` (FR-006, FR-007; spec Edge Cases). Linked images come from `linkedImages.ts`, and a failed copy keeps the original link (FR-008). Before creating any attachment from a URL, require an absolute URL with a hostname or supported base64 data (AGENTS.md API import rule). Depends on T026, T031.
- [X] T033 [US1] Store the raw MIME for each filed message as a private file through `FileStorage` (server/storage/files) under `AttachmentPreset.EmailOriginal`. Create the `Attachment` row and set `InboundMessage.originalAttachmentId` (data-model.md `InboundMessage.originalAttachmentId`; research.md Original message storage). Never produce a signed or public URL. Depends on T011, T031.
- [X] T034 [US1] Modify `server/commands/documentPermanentDeleter.ts` to delete the stored original file when a page is permanently deleted, and leave it in place on soft delete (FR-041; research.md Deletion). Depends on T033. Its test is T029.
- [X] T035 [US1] Wire the "filed" outcome (step 8) into `server/commands/inboundEmailProcessor.ts` and `ProcessInboundEmailTask.ts`. The task calls the page creator, stores the original, and records the `InboundMessage` with outcome `filed` and `documentId`. Depends on T031, T032, T033.
- [X] T036 [US1] Schedule the filed confirmation from `afterCommit` through `server/queues/tasks/EmailTask.ts` using `scheduleOptional`, so a mail queue failure does not undo the committed page (plan.md Notifications and events). Send it to the sender's account email (FR-020). Send nothing for failed, unknown, no-access or address-turned-off outcomes. Add a test asserting that the mailer is not called for a failed outcome. Depends on T030, T035.
- [X] T037 [US1] Add `emailAttribution` to `server/presenters/document.ts`. It is derived from the newest `InboundMessage` with that `documentId` and outcome `filed` or `added_to_page` (data-model.md "Email attribution on a page"). It supplies the sender name and the original message ids with `originalAttachmentId` set. Extend `server/presenters/document.test.ts`. Depends on T006.
- [X] T038 [US1] Create the route module `server/routes/api/inboundMessages/` with `index.ts`, `inboundMessages.ts`, `schema.ts` and `inboundMessages.test.ts`. Start with `POST /api/inboundMessages.original` only. It checks read permission on the linked document, not on the collection, and streams the raw bytes with `Content-Type: message/rfc822` and `Content-Disposition: attachment` through `FileStorage`. It returns the same 404 for a missing original, a deleted document and a forbidden caller. Include the access tests for SC-004 (pages, attachments, images and originals). Mount it in `server/routes/api/index.ts`. Depends on T021, T033.
- [X] T039 [US1] Expose `emailAttribution` on the client Document model in `app/models/Document.ts`, and render "Sent by <sender name> via email" in the document byline (`app/scenes/Document/components/DocumentMeta.tsx` or `Header.tsx`, whichever renders the author line). Use semantic markup and text that follows the US English rule. Depends on T037.
- [X] T040 [US1] Add "View original message" to `app/menus/DocumentMenu.tsx`, shown only when `emailAttribution` lists an original. It links to `/api/inboundMessages.original` for that message (FR-009). Depends on T038, T039.

**Checkpoint**: A message to an active address files a page with attribution, attachments, images, stored original, a confirmation and an authorized original route. US1 is testable on its own.

---

## Phase 4: User Story 2 - Turn Email On for a Collection and Manage Its Address (Priority: P1)

**Goal**: Managers turn email on, copy, regenerate and turn off a collection's address. Members who can see the collection can copy it. Users without access get no address.

**Independent Test**: As a manager, turn email on, copy the address, regenerate it and turn it off. As a viewer, confirm the address is visible and copyable without the controls. As a user with no access, confirm no address is returned.

### Tests for User Story 2

- [X] T041 [US2] Add `server/commands/inboundEmailCollectionAddress.test.ts` covering: one active address per collection; create fails with 400 when one is active; regenerate replaces the token in the same transaction so mail to the old address is not filed after commit; a regenerate racing a delivery does not file to the old token (plan.md Concurrency); turning on again creates a new row (FR-001 to FR-003). Write it before T042 so it fails first.

### Implementation for User Story 2

- [X] T042 [US2] Create `server/commands/inboundEmailCollectionAddress.ts` with `create`, `regenerate` and `delete`, each in a transaction. `create` checks the manage ability or workspace admin, requires an existing collection and an open gate, and retries the insert on a token collision. `regenerate` soft-deletes the active row and creates a new one in the same transaction. `delete` soft-deletes the active row (data-model.md CollectionEmailAddress state transitions; research.md Collection address lifecycle). When the caller passes a slug, load the collection and use its `id` for all later queries and writes (AGENTS.md). Depends on T005, T014, T012.
- [X] T043 [P] [US2] Create `server/presenters/collectionEmailAddress.ts` with the response shape in `contracts/collection-email-api.md` `.info`: `collectionId`, `address`, `enabled`, `createdBy` with only `id` and `name`, `lastReceivedAt` and `canManage`. Depends on T005.
- [X] T044 [US2] Create the route module `server/routes/api/collectionEmailAddresses/` with `index.ts`, `collectionEmailAddresses.ts`, `schema.ts` and `collectionEmailAddresses.test.ts`. Implement `.info`, `.create`, `.regenerate` and `.delete` as in `contracts/collection-email-api.md`, with `rateLimiter` on `.create`, `.regenerate` and `.delete` (research.md Rate limits). Return 400 with "Email to Outline is currently disabled" when the gate is closed, 403 without access or manage permission, and 404 when email is off. Route bodies stay thin, and the permission checks come from T021. Mount it in `server/routes/api/index.ts`. Depends on T042, T043, T021.
- [X] T045 [P] [US2] Create the MobX model `app/models/CollectionEmailAddress.ts` and the store `app/stores/CollectionEmailAddressesStore.ts`. The store fetches `.info` through `CoalescedFetch` or `KeyedCoalescedFetch`, not an `isFetching` early return (AGENTS.md). Register it in `app/stores/RootStore.ts`. Depends on the contract in T044.
- [X] T046 [P] [US2] Create `app/scenes/Collection/CollectionEmailFooter.tsx` and `CollectionEmailFooter.test.tsx`: the "Send email to this collection" footer with the address and an accessible copy button, shown on the Overview tab only when email is on (FR-010). Viewers see the address and copy button but no controls. Mount it in the collection Overview tab. Depends on T045.
- [X] T047 [US2] Update `app/menus/CollectionMenu.tsx`: "Copy email address" for everyone who can see the collection, and for managers "Turn on email" when off, "Regenerate address" and "Turn off email" (FR-011, FR-036). Handlers are named `handle*`. Depends on T045.

**Checkpoint**: Managers manage the address, and viewers can copy it. US2 is testable on its own.

---

## Phase 5: User Story 3 - Viewers and Guests Send Email That Is Filed on Their Behalf (Priority: P1)

**Goal**: A viewer or view-only guest can send mail that is filed on behalf of the address owner, with "Sent by <sender> via email" in the header.

**Independent Test**: As a viewer of a collection, send an email to its address. Verify the page's creator is the address owner, the header reads "Sent by <viewer name> via email", and the viewer gets the confirmation.

- [X] T048 [US3] Extend the author rule in `server/commands/inboundEmailProcessor.ts` and `server/commands/inboundEmailPageCreator.ts`: when the sender can create documents in the collection, the sender is the author. Otherwise the author is the address owner (`CollectionEmailAddress.createdById`) if still an active manager of the collection, falling back to an active workspace admin. The header is derived from `InboundMessage.senderUserId` (FR-017, FR-018, FR-021; spec Assumptions "Address owner"; research.md Attribution). Depends on T035.
- [X] T049 [US3] Add tests in `server/commands/inboundEmailProcessor.test.ts` and `server/commands/inboundEmailPageCreator.test.ts` for: a viewer and a view-only guest filed on behalf of the owner (SC-003); a removed owner falling back to an admin; access revoked before processing giving `no_access` with the delivery log recorded (US3 scenario 3); and the presenter in `server/presenters/document.test.ts` showing the viewer's name. Depends on T048.

**Checkpoint**: Viewers and guests can file mail, and attribution is correct. US3 is testable on its own.

---

## Phase 6: User Story 4 - Add an Email to the Bottom of an Existing Page (Priority: P2)

**Goal**: A message to `<address>+<page>` appends a dated section to an existing page the sender can view, without changing existing content. A page that is missing or not viewable falls back to a new page in the address's collection.

**Independent Test**: Create a page in another collection where the sender cannot edit. Send mail to the `+<page>` address. Verify the existing content is unchanged, a dated section with the subject heading is added at the bottom, and the confirmation quotes the paragraph above.

- [X] T050 [P] [US4] Extend `server/utils/inboundEmail/address.ts` with `parsePageLocator`, which accepts the 10-character URL id or a full slug (contracts/mail-addressing.md "Collection addresses"), and add the cases to `address.test.ts`.
- [X] T051 [US4] Create `server/commands/inboundEmailSectionAppender.ts`. Inside one transaction it loads the `Document` with `LOCK.NO_KEY_UPDATE`, using `lock.of` set to `Document` when the query has joins. It decodes the persisted Y.js state, appends a heading with the local date and subject followed by the converted body (reusing the conversion from T031), handles attachments and images as in T032, applies `withTrailingNode` and saves with `DocumentHelper.applyToState` from `server/models/helpers/DocumentHelper.tsx`. It never edits or deletes existing content and never requires edit permission (FR-014, FR-015, FR-035; research.md Appending). It returns the paragraph immediately above the new section for the confirmation. Add `inboundEmailSectionAppender.test.ts`, including a test where the append runs while a first editor initializes the state with two transactions, verifying the row lock. Depends on T050, T031, T032.
- [X] T052 [US4] Wire step 6 into `server/commands/inboundEmailProcessor.ts`. When `pageLocator` is present, resolve the page by id or slug scoped to the team (use the loaded document's `id` afterwards), and check that the sender can view it. An append records outcome `added_to_page` with `documentId`. A page that is not found or not viewable is filed as a new page in the address's collection with outcome `filed`, and the `pageLocator` is kept, so the sender cannot tell the two cases apart (FR-012, FR-013; spec Edge Cases). Depends on T051, T048.
- [X] T053 [US4] Add the "Added to page" variant to `server/emails/templates/InboundEmailConfirmationEmail.tsx`. It contains the page title, the link and the paragraph immediately above the new section, quoted as plain text (FR-020; contracts/mail-addressing.md "Sender confirmations"). Depends on T030, T051.
- [X] T054 [US4] Add tests to `server/commands/inboundEmailProcessor.test.ts` covering: append by id and by slug; a sender without edit permission still appends; a viewer's `+page` request for a page they cannot view gives the same visible result as a missing page (FR-013); and the append confirmation includes the quoted paragraph (User Story 4 acceptance 1 to 5). Depends on T052, T053.

**Checkpoint**: Appends work by id and slug, respect viewability and keep existing content unchanged.

---

## Phase 7: User Story 5 - Reply to a Comment Notification From the Mail Client (Priority: P2)

**Goal**: A reply to a comment notification becomes a comment in the thread from the replier, with quoted text and signatures removed. A resolved thread is reopened.

**Independent Test**: Trigger a comment notification, reply from the commenter's account email with a quoted block and a signature, and verify that one new comment with only the new text is added to the thread as that user, and subscribers are notified.

- [X] T055 [P] [US5] Create `server/utils/inboundEmail/replyAddress.ts` with `buildReplyAddress(threadId)` and `parseReplyAddress`. The local part is `reply.<thread id without hyphens>.<first 16 hex chars of HMAC-SHA256>`, keyed from `SECRET_KEY` with a fixed label over `"comment-reply:" + threadId`. Verification uses `safeEqual`. A bad signature is dropped with no row (contracts/mail-addressing.md "Comment reply addresses"; research.md Routing and addresses). Add `replyAddress.test.ts`.
- [X] T056 [P] [US5] Create `server/utils/inboundEmail/stripQuotedReply.ts` to remove `>`-prefixed lines, "On … wrote:" blocks (including localized forms), Outlook original-message separators and anything after a standalone `-- ` signature delimiter (research.md Parsing and conversion). Add `stripQuotedReply.test.ts` with fixtures from Gmail, Outlook, Apple Mail and a localized "wrote" line in `server/test/fixtures/` (FR-024; SC-009).
- [X] T057 [US5] Add `replyTo()` with `buildReplyAddress(rootCommentId)` through `BaseEmail.replyTo` to `server/emails/templates/CommentCreatedEmail.tsx`, `CommentMentionedEmail.tsx` and `GroupCommentMentionedEmail.tsx`, only when `isInboundEmailAvailable` is true for the workspace. `Message-ID`, `References`, `In-Reply-To` and the subject must not change (FR-022, FR-023, FR-026, FR-038). Add the cases to `server/emails/templates/NotificationEmails.test.ts`. Depends on T055, T012.
- [X] T058 [US5] Create `server/commands/inboundEmailCommentCreator.ts`. It creates a `Comment` as a child of the root comment in the same document, authored by the sender. If the thread is resolved, it clears `resolvedAt` and `resolvedById` in the same transaction (FR-025). It applies the existing commenting rules and document permission checks (FR-024). It records `failed` with "Thread not found", "Not allowed to comment" or "Empty reply" as appropriate (FR-027). It sets the event `data.source = "email"` and `data.inboundMessageId`. Add `inboundEmailCommentCreator.test.ts`. Depends on T056, T055.
- [X] T059 [US5] Wire step 7 into `server/commands/inboundEmailProcessor.ts` and `ProcessInboundEmailTask.ts`. A `reply.` recipient is parsed with `parseReplyAddress`, the sender rules from steps 4 and 5 apply, and the comment creator is called. Add tests to `inboundEmailProcessor.test.ts` and `ProcessInboundEmailTask.test.ts` for: an unknown replier giving "Unknown sender" with no comment; a forwarded reply routed to the same thread; a reply to a resolved thread reopening it; and an invalid reply signature being dropped with no row (spec US5 acceptance 1 to 5). Depends on T058.

**Checkpoint**: Replies post comments and reopen threads. Notification headers are unchanged apart from `Reply-To`.

---

## Phase 8: User Story 6 - Review the Delivery Log (Priority: P3)

**Goal**: Managers see the last 30 days of messages for a collection, including outcomes, mail check results and links.

**Independent Test**: Send one filed message, one from an unknown address and one to a turned-off address. As a manager, verify three entries with the correct outcomes, mail checks and links. As a viewer, verify the log is refused.

- [X] T060 [P] [US6] Create `server/presenters/inboundMessage.ts` with the response shape in `contracts/collection-email-api.md` `inboundMessages.list`: `id`, `createdAt`, `senderAddress`, `senderName`, `subject`, `outcome`, `failureReason`, `mailChecks` (`spf`, `dkim`, `dmarc`), `document` (`id`, `title`, and `url` built from `urlId`, or `null`) and `hasOriginal`.
- [X] T061 [US6] Add `inboundMessages.list` to `server/routes/api/inboundMessages/inboundMessages.ts` with its schema in `schema.ts`. The limit is capped at 100. It uses the policy from T021 for managers and admins only. It excludes entries older than 30 days and is served by the `(collectionId, createdAt)` index. Add the cases to `inboundMessages.test.ts`: a viewer gets 403, a message failing SPF or DKIM is still filed and its check shows in the log (SC-010), and entries older than 30 days are excluded. Depends on T060, T038, T021.
- [X] T062 [P] [US6] Create `server/queues/tasks/CleanupOldInboundMessagesTask.ts` on the pattern of `CleanupOldNotificationsTask.ts`. It deletes `InboundMessage` rows older than the retention in `InboundEmailValidation` (T003). It does not delete stored originals, which are removed with their page (research.md Deletion). Add `CleanupOldInboundMessagesTask.test.ts`.
- [X] T063 [US6] Schedule `CleanupOldInboundMessagesTask` daily in `server/routes/api/cron/cron.ts`, following the existing cron entries. Depends on T062.
- [X] T064 [P] [US6] Create `app/scenes/Collection/CollectionEmailDeliveryLog.tsx` and `CollectionEmailDeliveryLog.test.tsx`. It renders a table with semantic markup showing time, sender, subject, outcome, mail checks and a link to the page when there is one. It is visible to managers only. Rows get stable props through `React.memo` and shared constants, and the component does not read observables during render (AGENTS.md). Depends on T061.
- [X] T065 [US6] Add a "Delivery log" item to `app/menus/CollectionMenu.tsx` for managers only, which opens the log (US6 acceptance; FR-036). Depends on T064, T047.

**Checkpoint**: The delivery log is available to managers and explains each outcome.

---

## Phase 9: User Story 7 - Operator and Workspace Controls (Priority: P3)

**Goal**: The feature is unavailable on a self-hosted instance until a provider and domain are configured, and a workspace admin can switch it off under Settings → Features.

**Independent Test**: On an instance with nothing configured, verify the feature is unavailable. Configure the provider and domain, then verify it becomes available. As an admin, turn the feature off and verify mail is not filed and notifications contain no reply address.

- [X] T066 [US7] Expose the gate result for the current team to the client through the existing team presenter (`server/presenters/team.ts`) or env presenter (`server/presenters/env.ts`), whichever already carries per-team preferences. Hide the email menu items and footer in `app/menus/CollectionMenu.tsx` and `CollectionEmailFooter.tsx` when the feature is unavailable (FR-040; US7 acceptance 1). Depends on T012, T046, T047.
- [X] T067 [US7] Add the "Email to Outline" toggle for `TeamPreference.EmailToOutline` under Settings → Features, visible only to admins and defaulting to on (FR-038). Locate the Features section by grepping `app/scenes/Settings/` for existing team preference toggles (plan.md Open items). Confirm that the `teams.update` preferences schema in `server/routes/api/teams/schema.ts` accepts `emailToOutline`, and add it if it does not. Depends on T009.
- [X] T068 [US7] Add tests: with no provider the receive route returns 404 and the email UI is hidden; with the workspace preference off, a message gives `address_turned_off` and no page, and comment notifications have no `Reply-To`. Add the cases to `server/routes/api/inboundEmail/inboundEmail.test.ts`, `server/commands/inboundEmailProcessor.test.ts` and `server/emails/templates/NotificationEmails.test.ts`. Depends on T067, T057, T059.

**Checkpoint**: Operator and admin controls work, and the feature stays off until configured.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, security, performance and final validation

- [X] T069 Add the operator setup steps (provider-side routing, the configuration values and the 10-minute path from SC-008) to the existing self-hosting documentation. Find the current page by grepping `docs/` for the existing environment variable documentation. Edit only existing files and create no new `.md` file (AGENTS.md; plan.md Open items).
- [X] T070 [P] Audit every new export for JSDoc with a description, `@param` and `@return` (lowercase, ending with a period), named exports for new classes and components, and exports placed at the top of each file (AGENTS.md Documentation and Exports).
- [X] T071 [P] Security review of the ingress and the image copy: the SNS certificate host rule, the Mailgun timestamp and replay checks, `linkedImages.ts` redirect re-validation and limits, the S3 bucket and prefix check, and confirmation that no payload or raw content is logged (plan.md Security notes; spec Assumptions "Copying linked images from private networks").
- [X] T072 Verify the delivery log query for a collection with 10,000 entries in the 30-day window returns in under 300 ms and uses the `(collectionId, createdAt)` index (plan.md Performance Goals).
- [X] T073 [P] Verify that the events for email-created pages, appends and comments carry `data.source = "email"` and `data.inboundMessageId`, following the existing event model (spec Assumptions "Metrics").
- [X] T074 Run `yarn tsc`, `yarn lint` and `yarn format`, then run only the test files touched by this feature with `yarn test <path>`. Do not run the full suite.
- [X] T075 Walk through `specs/001-email-to-outline/quickstart.md` end to end against a local instance, and record any step that does not match the implementation.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phase 3 to 9)**: All depend on Foundational. US1 tests seed addresses through the factory in T008, so they do not wait for US2's UI.
- **Polish (Phase 10)**: Depends on the user stories it verifies.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent of US2 and US3 when tests seed an address.
- **US2 (P1)**: Starts after Foundational. Independent of US1 for address management.
- **US3 (P1)**: Extends US1's page creator (T048 depends on T035). Start after US1.
- **US4 (P2)**: Reuses the conversion and attachment work from US1 (T031, T032). Start after US1 and US3.
- **US5 (P2)**: Independent of the page flow after Foundational. It shares only the processor wiring.
- **US6 (P3)**: Depends on US1's `inboundMessages` route module (T038) and US2's menu (T047).
- **US7 (P3)**: Depends on the gate (T012) and on the notification template change in US5 (T057).

### Within Each User Story

- Tests seeded from factories come before the implementation they check when they stand alone.
- Models before commands, commands before routes, routes before client.
- Processor steps are added in the order of the decision list in plan.md, one story at a time.

### Parallel Opportunities

- Setup: T002 and T003 run in parallel.
- Foundational: T008, T009, T010, T014, T015, T017, T018 and T021 run in parallel once their dependencies are met.
- US1: T025, T026 and T027 run in parallel.
- US2: T043 and T045 run in parallel after T042.
- US5: T055 and T056 run in parallel.
- US6: T060, T062 and T064 run in parallel once their route dependencies are met.
- Polish: T070, T071 and T073 run in parallel.

---

## Parallel Example: User Story 1

```bash
# Fixtures, linked images and mailer headers in parallel:
Task: "Add .eml fixtures to server/test/fixtures/ (T025)"
Task: "Create server/utils/inboundEmail/linkedImages.ts with linkedImages.test.ts (T026)"
Task: "Add optional headers to SendMailOptions in server/emails/mailer.tsx (T027)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1 (T025 to T040)
4. **STOP and VALIDATE**: Run the US1 independent test with a seeded address
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational: ingress and routing in place
2. US1: forward to a new page (MVP)
3. US2: managers manage addresses in the UI
4. US3: viewers and guests send mail
5. US4 and US5: appends and replies
6. US6 and US7: delivery log, operator and admin controls
7. Polish: documentation, security, performance and validation

---

## Notes

- [P] tasks touch different files and have no unmet dependencies.
- Each story is a checkpoint; validate it before moving on.
- Verify tests fail before implementing where the story's test stands alone.
- Commit after each task or logical group.
- Avoid vague tasks, same-file conflicts across parallel stories, and cross-story dependencies that break independence.

---

## Decisions Made Without Clarification

No one was available to answer, so these choices were made here and are recorded for review:

1. **Test tasks are included.** The spec does not explicitly request TDD. The plan's Testing strategy names the test files, and AGENTS.md requires tests for utilities and business logic. Tests are therefore included inside each story.
2. **New file `server/utils/inboundEmail/gate.ts`.** The plan's structure does not list a file for the three-gate check. The gate has its own file so the routes, the processor, notification templates and the client exposure all call the same function.
3. **Page-not-found fallback is recorded as `filed`.** FR-013 requires the sender to see no difference, and the spec adds no separate outcome. The fallback is recorded as `filed` with `InboundMessage.pageLocator` kept, so the log still shows what was sent.
4. **Operator documentation (T069)** is an edit to an existing docs page, because AGENTS.md forbids new `.md` files. The plan left this open.
5. **Settings → Features location (T067)** was not found as a dedicated file. The task says to locate it by search and not to guess a path.
6. **Constitution.** `.specify/memory/constitution.md` still holds the unfilled template, so no constitutional gate applies. AGENTS.md was the rule source, as plan.md records.
7. **T001 provider type.** `INBOUND_EMAIL_PROVIDER` is typed as a string validated with `@IsIn(["ses", "mailgun"])`, not cast to a union, because the repo's rules forbid type assertions. `isInboundEmailEnabled` compares the string.
8. **T004 owner foreign key.** `collection_email_addresses.createdById` stays NOT NULL, as data-model.md says, with `ON DELETE CASCADE`, since a NOT NULL column cannot use `SET NULL`. A hard-deleted owner removes the address, and a manager must turn it on again. Soft-deleted owners keep the row, so the T048 fallback applies to them.
9. **T006 outcome enum location.** `InboundMessageOutcome` is exported from `server/models/InboundMessage.ts` because that model comes before the T013 `types.ts`. T013 should re-export it rather than define a second union.
10. **T009 team preference API.** The `TeamPreference.EmailToOutline` key is added to the type and the default only. It is not added to the `server/routes/api/teams/schema.ts` zod schema, which is left for the Settings → Features toggle task, so the update route does not accept it yet.
11. **T005/T006/T007 association shape.** New models extend `ParanoidModel` and `IdModel` and use named exports as AGENTS.md requires. The parent `HasMany` relations are added to `Collection`, `Document` and `Comment`, and `CollectionEmailAddress` gets `inboundMessages`, so the relations listed in data-model.md are all present.

12. **T011 private ACL is explicit.** `presetToAcl` returns `private` for `EmailOriginal` before the default branch, so a configured `AWS_S3_ACL` of `public-read` cannot make an original public. Reason: originals must never be public (FR-035, data-model.md attachment preset).
13. **T012 cloud flag check.** On cloud, the `EmailToOutline` flag must be greater than zero. Self-hosted ignores the flag entirely. Reason: matches research.md Feature gating, which skips the rollout gate self-hosted.
14. **T013 outcome type.** `InboundOutcome` is the template literal `` `${InboundMessageOutcome}` `` imported as a type from the model, so it has no second list of values. Reason: avoids a runtime import of the model and keeps one source of truth, as decision 9 asks.
15. **T014 token generator and parsing.** `generateCollectionToken` delegates to `CollectionEmailAddress.generateToken` (T005) rather than duplicating it. `parseCollectionAddress` is pure and does not query the database; the active-row lookup via `findActiveByToken` is left to the processor (T022). Reason: one token generator, and routing rules 1 to 5 stay testable without Postgres.
16. **T014 domain check.** Parsing returns null for an address outside `INBOUND_EMAIL_DOMAIN`. Reason: a recipient on another domain is not a collection address, and the silent drop rule applies.
17. **T015 mail check mapping.** SES `GRAY` maps to `none`, and `PROCESSING_FAILED`, `DISABLED` and missing values map to `unknown`. For Mailgun, only the first `Authentication-Results` value is read, only the first result per method is used, and a missing method is `unknown`. Reason: Mailgun prepends its own header, and an absent check is not a verified result.
18. **T016 size error.** `readRawMessage` throws a new `PayloadTooLargeError` (HTTP 413, added to `server/errors.ts`) when the byte counter passes the limit, and the `for await` loop stops pulling from the source. Reason: the task needs a permanent failure distinct from transient errors (research.md Retries).
19. **T016 loop reason and bounce.** All loop conditions return the single reason `AutomatedMessageReason` ("Automated message"), and a missing sender also counts as a loop per the contract. An empty Return-Path is a header that is present with no address; an absent header is not a bounce. Reason: follows contracts/mail-addressing.md and the mailparser behavior checked for `<>`.
20. **T017 adapter contract.** Each adapter exposes `accepts(body)` and `receive(body, enqueue)` through `InboundProviderAdapter` in `types.ts`, and the adapter owns queueing, so `enqueue` throws propagate to the route for a 503. Reason: the Mailgun replay claim must be released when enqueue fails, and only the adapter knows the claim.
21. **T017 SNS certificate cache.** The SNS signing certificate is cached in `Redis.ephemeralClient` for 24 hours, keyed by a hash of its URL. Reason: AGENTS.md asks for ephemeral Redis for request-path caches, and each notification would otherwise fetch the certificate again.
22. **T017 unset prefix.** With `SES_INBOUND_PREFIX` unset, any object key in the configured bucket is accepted. Reason: the prefix is optional in env.ts, and the bucket check still holds.
23. **T017 subscription fetch failure.** A failed `SubscribeURL` fetch is logged and the webhook still returns 200 (ignored). Reason: the contract requires 200 for confirmations, and the subscription can be confirmed again from the SNS console.
24. **T018 form field names.** The Mailgun signature fields are read as flat form fields (`timestamp`, `token`, `signature`), as posted by a Mailgun route, not nested as `signature.*`. Reason: the Mailgun docs pages checked did not document the Store webhook field layout, so this follows the route-forward format and must be confirmed in a live test. The `Accept: message/rfc2822` header and the `api.mailgun.net` and `api.eu.mailgun.net` hosts were confirmed against Mailgun documentation.
25. **T018 replay order.** The replay key is claimed after the signature, timestamp, recipient and URL checks pass, and it is released if enqueue fails. Reason: an unauthenticated request must not burn a token, and a failed enqueue must not make the provider's retry look like a duplicate.
26. **T019 selector and reader.** `selectInboundAdapter` returns null when `env.isInboundEmailEnabled` is false or the payload shape is for the other provider, and `readInboundSource` dispatches on the source kind. Reason: the route needs one 404 check, and the processing task (T023) needs one reader for both sources.
27. **T021 policy registration.** The new policy file is imported from `server/policies/index.ts`, where the other policy files are loaded, and `cancan.ts` is unchanged. Reason: `cancan.ts` does not import policy modules, so registration happens in the index.
28. **T021 manage action and personal collections.** The address policy uses the literal cancan `manage` action, so it covers the change routes and the delivery log. `manageEmail` on a personal collection is denied. Reason: the task names a `manage` ability, and a personal collection has no members to manage it, as with templates and pins.
29. **T022 dropped versus logged.** A recipient that matches no collection address, including a `reply.` address (added by T059), is dropped with no row. Reason: the delivery log is per collection, so a row without a collection has nowhere to show, and the silent-drop rule applies.
30. **T022 automated mail to a known token.** Loop and automated checks run after the address lookup, so automated mail to a deleted token is `failed`, and automated mail to an unknown token is dropped. Reason: a `failed` row needs a collection to appear in the log.
31. **T022 steps 6 to 8 are deferred.** A sender who passes steps 1 to 5 returns `status: routed` with the collection, address, sender and page locator, and nothing is written until T035 and later. Reason: the filing and append outcomes belong to the later tasks that write the page.
32. **T022 collection or workspace gone.** A soft-deleted collection, or a team that is missing or fails the gate, is `address_turned_off`. Reason: spec Edge Cases says mail to a deleted collection is logged as address turned off.
33. **T022 active sender.** A sender matches a user with the same workspace, a case-insensitive email and `suspendedAt` null, with no `lastActiveAt` check. Reason: spec FR-016 defines active as not suspended.
34. **T022 sender on the row.** `senderUserId` is set for `no_access` (the sender was matched) and left null for `unknown_sender`. Reason: the log should show which user was denied, and an unmatched sender has no user.
35. **T023 duplicate per recipient.** A duplicate skips only that recipient (`continue`), and other recipients are still processed. Reason: one message can be delivered to several recipients, and a duplicate for one must not block the rest.
36. **T023 oversized dedupe key.** A message above 25 MB is recorded as failed with "Message is larger than 25 MB", and its dedupe key is SHA-256 of the S3 bucket and key or of the Mailgun URL. Reason: the bytes are never read, so there is no hash of the raw message, and the row still needs a key for redelivery checks.
37. **T023 dedupe key content.** `dedupeKey` is the SHA-256 of the raw bytes only, and the recipient is part of the unique index. Reason: the index is `(recipient, dedupeKey)`, so hashing the recipient in as well would add nothing.
38. **T024 no raw body parser change.** The `.webhooks` raw-body parser in `server/routes/api/index.ts` is left unchanged, and the default parser handles the SNS text body and the Mailgun form. Reason: SNS signatures cover message fields and the Mailgun HMAC covers the timestamp and token, so no raw body is needed, and koa-body's `includeUnparsed` does not apply to multipart.
39. **T024 body validation.** A body that is neither text nor a form record fails the `validate` middleware with 400. Reason: the repo's validation convention applies, and such a body belongs to no provider. The contract does not list this status, so it is a decision.
40. **T023/T024 test approach.** The task test mocks `@aws-sdk/client-s3`, and the route test uses the real adapters with signed requests. Reason: the test setup loads all tasks eagerly, so a `vi.mock` of the inbound index would not reach the task; the S3 mock works because the SES reader imports the SDK at call time.
41. **T025 fixture names and sizes.** The new fixtures are `email-html-table-list-link.eml`, `email-plain-text-only.eml`, `email-pdf-attachment.eml`, `email-cid-image.eml` and `email-oversize-attachment.eml`, and the existing `email-plain-text.eml` is untouched. The oversize fixture carries a 12 KB attachment, not one above the 1 MB default limit. Reason: a committed fixture above the limit is impractical, and the size is asserted while the limit itself is tested in T032.
42. **T026 private hosts.** `allowPrivateIPAddress` stays `false`, and `ALLOWED_PRIVATE_IP_ADDRESSES` is passed as `allowIPAddressList` on self-hosted instances only, with an empty list on cloud. Reason: the `allowPrivateIPAddress` option would permit every private host, but the task allows only the listed hosts.
43. **T026 SVG is refused.** Only `image/*` types other than `image/svg+xml` are copied. Reason: SVG can carry script, and the page would serve it from this instance.
44. **T026 single time budget.** The 10 second limit is one `AbortController` timer across all redirect hops and the body read. Reason: the task names one timeout, and a single budget bounds the total time a copy can take.
45. **T028 cid links kept.** `simpleParser` runs with `keepCidLinks: true`, and a part is embedded when it has inline disposition or its `cid:` is referenced in the HTML. Reason: the default replaces cid links with data URIs, which would store the image bytes inside the page HTML, and T032 maps the kept links to stored attachments.
46. **T030 template registration.** `server/emails/templates/index.ts` is unchanged, because the lazy registry loads every template file by its file name. Reason: index only exports the registry, and a static import of the template would load the models eagerly.
47. **T030 confirmation headers.** `BaseEmail` gains an optional `headers` hook passed to the mailer, and the filed template sets `Auto-Submitted` and `X-Outline-Email` through it. Reason: the template must set the headers that contracts/mail-addressing.md requires, and no other template defines the hook, so their mail is unchanged.
48. **T031 plain-text body.** Each non-empty line becomes one paragraph, and blank lines are dropped. Reason: plain text must not be parsed as Markdown, and line breaks are kept.
49. **T031 HTML title.** The HTML body is converted with `extractTitle: false`, so the subject is the only title and a first heading stays in the body. Reason: the spec takes the title from the subject.
50. **T031 event data.** `documentCreator` takes an optional `eventData` option, which the page events carry. Reason: the data model needs `source` and `inboundMessageId` on the events, and the creator had no hook for them.
51. **T032 image sources.** Only `cid:` images that match an embedded part and `https` links are stored, and a `data:` image is kept as it is. Reason: the URL rule requires an absolute https URL with a host, and base64 image storage is not in scope.
52. **T032 unreferenced parts.** Embedded parts that the body never references are not stored. Reason: nothing on the page points at them, so storing them adds no value.
53. **T032 skip notes.** A skipped file adds a paragraph at the end of the page, and its reason is joined into `failureReason`. Reason: FR-006 requires both the note and the record.
54. **T033 original attachment.** The raw message is stored as `message.eml` with no `documentId`, through `attachmentCreator` with the `EmailOriginal` preset. Reason: research says the original is removed at permanent delete, and a page link would show it in the page attachment list.
55. **T034 direct removal.** Permanent delete destroys the original attachment directly, and the `BeforeDestroy` hook removes the file. Reason: each page has at most one original, and the result can be checked in the same run.
56. **T035 interim author.** A sender who cannot create documents is recorded as `failed` with "Not allowed to create a page" until T048 adds the owner fallback. Reason: a viewer must not create a page before the author rule exists.
57. **T035 row id.** The delivery row id is chosen before the page is created, so the page events can carry it, and the page, original and row are written in one transaction. Reason: the events need the id before the row exists.
58. **T036 scheduling.** The confirmation uses `new EmailTask().scheduleOptional` with `templateName` and props, and is sent to `sender.email`. Reason: the task names `scheduleOptional`, which `BaseEmail.schedule` does not provide, and FR-020 names the account email.
59. **T037 attribution shape.** The presenter returns `emailAttribution` as `{ senderName, originals }` (type in the new `shared/types/email.ts`), where `originals` lists the inbound message ids that hold a stored original, newest first. `senderName` falls back to the sender address when the user is gone, and public shares omit it. Reason: the byline needs only the name, and the menu needs only the message ids, so no other fields are exposed.
60. **T038 GET and POST.** `inboundMessages.original` is registered for GET and POST, with the id in the body or the query, as the existing redirect routes are. `AuthenticationHelper` maps `original` to `Scope.Read`. Reason: the menu link is a plain navigation, which needs GET, and an API key with read scope should be able to read an original.
61. **T038 original guard in attachments.redirect.** `attachments.redirect` answers 404 for an unattached private attachment that an inbound message references as its original. Reason: originals have no page, so any workspace member could otherwise redeem their id for a signed URL, which bypasses the page permission (SC-004). The guard runs only for unattached private attachments, so page images are unaffected.
62. **T038 missing index.** No index exists on `inbound_messages.originalAttachmentId`, so the guard's count scans that table for unattached private attachments. Reason: the migration from T004 is already fixed, and adding an index needs a follow-up migration, which is left for review.
63. **T038 SC-004 scope.** The access tests cover the original route and the redirect guard for originals. Page, attachment and image access follows the existing document and team rules and is covered by their own suites. Reason: the task names originals in its SC-004 tests, and the other rules are unchanged.
64. **T039 byline placement.** "Sent by <name> via email" renders in the shared `app/components/DocumentMeta.tsx` after the author line, and is hidden for revisions. A missing name shows "Sent via email". Reason: the shared component already renders the author line for the page and its history, and a revision describes an earlier state. No client unit test was added because the component has no existing test file to extend.
65. **T039 model field.** `Document.emailAttribution` is an observable without `@Field`, so it is never sent in a save request. Reason: the attribution is read only, and `@Field` fields are sent to the API.
66. **T040 link target.** "View original message" is an external-link action in `useDocumentMenuAction.tsx` that links to the newest original, `/api/inboundMessages.original?id=<message id>`. It is hidden when the page has no original. Reason: one menu entry is enough for FR-009, and the route sends the raw message as an attachment, so the browser saves the .eml file.
67. **T042 owner on regenerate.** Regenerate keeps the owner of the retired address (`createdById`), and does not take the caller as owner. Reason: the spec defines the owner as the manager who turned email on (spec Assumptions; data-model.md `createdById`).
68. **T042 gate order.** The gate check runs before the collection and permission checks in every command and in `.info`. Reason: contracts/collection-email-api.md says every route returns 400 when the gate is closed.
69. **T042 transactions.** The commands take `user` and `collectionId` and open their own transaction, rather than taking `ctx`. Reason: the filing path in the processor uses the same pattern, and the route then needs no transaction middleware.
70. **T042 token retry.** Each insert runs in a savepoint, and a unique violation re-checks for an active address before drawing a new token. Reason: a concurrent turn on must fail with 400, and a token collision must retry, and a failed insert aborts the outer Postgres transaction without a savepoint.
71. **T041 regeneration race.** The filing transaction in `inboundEmailProcessor.ts` takes a `FOR SHARE` lock on the routed address and records `address_turned_off` when it was retired. Regenerate takes `NO_KEY_UPDATE`, so it waits for an in-flight delivery and a later delivery sees the retired row. Reason: plan.md Concurrency requires that a regenerate racing a delivery never files to the old token after commit. This edits a file that T022 and T035 created.
72. **T044 rate limit.** Create, regenerate and delete use `RateLimiterStrategy.TenPerMinute`, and `.info` is not limited. Reason: research.md only says the turn on, off and regenerate routes use `rateLimiter`, so the strategy is an informed choice.
73. **T044 response state.** After a change, the route reloads the collection state with the same command used by `.info`, and presents that. Reason: the presenter needs the owner's name, which a freshly created row does not load.
74. **T043 presenter nulls.** `address` and `createdBy` are null when email is off, and an empty collection name uses the slug `untitled` in the address. Reason: the contract shows `address: null` when off, and the local part must not be empty.
75. **T046 footer content.** The footer shows only the address and a copy button, and it is not rendered on public shared collections. Reason: FR-010 asks only for the address, management controls are in the menu (FR-011), and the shared view has no session for `.info`.
76. **T047 menu location.** The email items are action definitions in `app/actions/definitions/collections.tsx`, listed by `useCollectionMenuAction`, and `CollectionMenu.tsx` loads the address state when the menu opens. Reason: the menu is built from actions, and loading on open avoids one request per sidebar row.
77. **T047 confirmations.** Regenerate and turn off open a confirmation dialog, and turn on does not. Reason: both change which address works at once, so they are destructive.
78. **T045 store identity.** The client model id is the collection id, and turning email off reloads the state rather than editing the model. Reason: the state is keyed by collection, and a reload returns the server's view after the delete.
79. **T048 author candidates.** The address owner is the author only when still an active manager (`manageEmail`) who can also create documents in the collection, and a fallback admin must be able to create documents there too. Reason: `documentCreator` authorizes `createDocument` for the author, so an author without that right would fail the page write.
80. **T048 no author.** A message with no owner or admin who qualifies is recorded as `failed` with "No active user can author this page". Reason: the spec does not name this case, and no page can be written without an author.
81. **T050 page id case.** `parsePageLocator` returns the lowercased last hyphen segment, and the lookup matches the URL id ignoring case. Reason: routing lowercases the whole recipient, but URL ids are mixed case.
82. **T052 page lookup.** Archived pages and templates never match a `+page` locator, and drafts match only for their creator through the read policy. Reason: an archived page is not one the sender can append to, and a missing match falls back to a new page, so the rule is safe.
83. **T051 section heading.** The heading is level 2, with the date in server local time as `YYYY-MM-DD` followed by the subject. Reason: the spec asks for a date without a format, and the ISO form is locale-neutral.
84. **T051 state source.** The appender reads the persisted Y.js state under the row lock, and derives state from the content for a page with no state before `applyToState`. Reason: `applyToState` does nothing without state, and an open editor's state is the source of truth.
85. **T052 append original.** An appended section also stores the raw message as its original, and the delivery row holds the page and the original. Reason: the attribution and "View original message" read rows that carry an original, so an appended section needs one too.
86. **T052 vanished page.** A page that disappears between the read check and the lock is filed as a new page in the same transaction. Reason: FR-013 requires the same visible result as a missing page, and one transaction keeps the message from being lost.
87. **T053 confirmation props.** The `variant` and `quotedParagraph` props are optional, and default to the filed variant. The added subject is "Added to “<page title>”". Reason: existing callers and the template test are unchanged, and the contract gives no subject for the added variant.
88. **T048 task test update.** `ProcessInboundEmailTask.test.ts` now expects a viewer's message to be filed on behalf of the owner, replacing the interim failure. Reason: T048 replaces the interim rejection that the test asserted.
89. **T055 signing input.** The signing key is an HMAC of `SECRET_KEY` with a fixed label, the signature covers the canonical UUID with hyphens, and `parseReplyAddress` takes the full recipient and returns that UUID. Reason: the lookup needs the UUID form, and the contract's `threadId` is the root comment id.
90. **T056 attribution wording.** Attribution lines are recognised from a set of English, French, German, Spanish, Italian, Portuguese, Russian, Dutch, Swedish, Polish, Finnish, Chinese and Japanese words, and a line that wraps is joined with the next one. Reason: Gmail wraps its "On … wrote:" line, and the spec names localized forms.
91. **T056 HTML-only replies.** A reply with no text part is converted by a tag stripper that drops blockquotes first, and it is less exact than the text rules. Reason: mailparser does not derive text from HTML, and SC-009 needs a fallback for HTML-only mail.
92. **T058 replied row shape.** A `replied` row carries the thread's team and collection, with no address and no `documentId`. Reason: data-model.md reserves `documentId` for pages created or appended, and attribution reads only filed and added rows.
93. **T059 where step 7 runs.** The processor handles reply recipients, and `ProcessInboundEmailTask.ts` needed no logic change because it already calls `processInboundRecipient` for each recipient. Reason: the comment, the delivery row and the reopen must share one transaction, which the task's loop cannot provide.
94. **T059 hard-deleted thread.** A reply whose root comment is hard-deleted is dropped with no row. Reason: `InboundMessage.teamId` is required and the thread is the only link to a workspace, so there is nowhere to record it.
95. **T059 deleted thread and sender.** A deleted thread gives "Thread not found" even when the sender could no longer view it. Reason: FR-027 asks for a failed row for a deleted thread, and access cannot be judged on a deleted document.
96. **T059 sender team.** `findActiveSender` now includes the team association, so the comment policy can read the workspace's commenting preference. Reason: policies read `actor.team`, which the earlier checks did not need.
97. **T057 Reply-To precedence.** With the feature on, the reply address replaces the actor email as Reply-To, and with it off the existing actor rule applies. Reason: FR-022 requires the reply address, and FR-038 removes it when the feature is off.
98. **T058 no replied confirmation.** No confirmation is sent for a reply. Reason: the contract lists a Replied confirmation, but no task names its template, and `InboundEmailConfirmationEmail` has only the filed and added variants, so this is left for review.
99. **T058 comment body.** Reply text becomes one paragraph per non-empty line and is not parsed as Markdown. Reason: this follows the page body rule in decision 48, so the characters are kept as typed.
100. **T060 empty mail checks.** A null SPF, DKIM or DMARC result is presented as `unknown`. Reason: the contract's check values are `pass | fail | none | unknown`, and the stored column is nullable when the provider sent no verdict.
101. **T061 limit cap by validation.** A `limit` above 100 is rejected by the schema with 400 rather than clamped. Reason: the contract says the schema caps the limit, and the existing `pagination` middleware rejects oversized limits the same way.
102. **T061 delivery log command.** The list logic is in `server/commands/inboundEmailDeliveryLog.ts` and not in the route. Reason: AGENTS.md keeps routes thin, and the gate and collection checks match the address routes.
103. **T061 document include not required.** The page include is a left join, so entries without a page are kept. Reason: the page default scope filters to published pages, which as an inner join would drop every unlinked entry.
104. **T061 index check.** No migration was added, because the `(collectionId, createdAt)` and `(createdAt)` indexes exist in the Phase 2 migration. The `originalAttachmentId` index is not listed in data-model.md's index list, so it is not added. Reason: the Phase 8 indexes the plan names are already present, and adding an unlisted index would diverge from the data model.
105. **T062 cleanup keyset batches.** The task deletes in keyset batches of 1000 with a per-run cap of 100000 and uses the daily interval. Reason: the cleanup pattern of CleanupOldSearchQueriesTask, and a daily run matches the 30-day retention.
106. **T063 scheduling in the task.** Scheduling is set by the task's `cron` getter with `TaskInterval.Day`, and `server/routes/api/cron/cron.ts` is unchanged. Reason: cron.ts has no per-task entries, and it schedules every task in the registry by its interval.
107. **T064 local data loading.** The delivery log component loads its page with `client.post` and keeps the page in local state, without a store. Reason: the task names only the component and its test, and the log is read-only and modal-scoped.
108. **T064 Time stub in tests.** The component test replaces the `Time` component with a plain `<time>` element. Reason: the lazily loaded locale time reads the current user from the stores, which the test does not set up, and the test is about the table.
109. **T065 menu visibility.** The "Delivery log" item is shown when the address state says the caller can manage email, whether or not email is currently on. Reason: the log keeps entries for 30 days after email is turned off, so managers can still review them.
110. **T065 menu location.** The item is added to the collection menu through `useCollectionMenuAction`, where the other email items are listed, and opens the log in a modal. Reason: the collection menu is built from that hook, and the modal matches the export and edit dialogs.
111. **T066 gate field on the team presenter.** `presentTeam` returns `emailToOutlineAvailable`, computed by `isInboundEmailAvailable`, and the client `Team` model holds it. Reason: the team presenter already carries per-team preferences and is re-sent on websocket team updates, so the client sees gate changes without a new route.
112. **T066 client hiding.** `getEmailAddressState` returns undefined when the workspace gate is closed, so every email action hides, and `CollectionMenu` and `CollectionEmailFooter` skip their address request. Reason: one check covers all five email items, and no request is made for a feature that is off.
113. **T067 toggle location.** The toggle is a section on the AI settings page (`app/scenes/Settings/AI.tsx`), shown only when `can.update`. Reason: the Features page was renamed to AI, and `settings/features` redirects there, so AI is the current Settings → Features scene. The page itself is already admin-only.
114. **T067 schema entry.** `emailToOutline` is added as a boolean to the `teams.update` preferences strict object. Reason: the strict object rejected the key, and decision 10 deferred this to this task.
115. **T068 existing coverage.** Route no-provider 404, preference-off `address_turned_off` and no-Reply-To cases already existed. The preference-off case now also asserts no page is created, and the UI hiding is tested in `CollectionEmailFooter.test.tsx`. Reason: avoids duplicate cases, and the missing assertion was the no-page check.
116. **T070 named exports.** New classes, stores and models use named exports. Tasks loaded by the registry (`ProcessInboundEmailTask`, `CleanupOldInboundMessagesTask`) and the email template (`InboundEmailConfirmationEmail`) keep a default export as well, because the registries read `module.default`. Presenters and routers keep default exports to match their siblings. Action constants and zod schema constants have no JSDoc, matching their siblings. Reason: AGENTS.md requires named exports for new components and classes, and the registries need the default.
117. **T071 inbound defenses.** `readSesRawMessage` refuses S3 keys outside `SES_INBOUND_PREFIX`, in addition to the bucket check. The Mailgun token is hashed before it is used in the replay key and the job id. Reason: the raw webhook token appeared in job ids that the queue logs on final failure, and the reader should not trust the receipt path alone.
118. **T071 accepted residuals.** The webhook route has no `rateLimiter`, because it is authenticated by provider signature and the replay claim. The queue logs job data on final failure; this holds the envelope but no MIME, and it is accepted as existing behavior. Non-OK and redirect response bodies in `linkedImages.ts` are not cancelled. Mailgun `Accept: message/rfc2822` is still unverified against provider docs. Reason: recorded for follow-up, not changed in this task.
119. **T072 measurement method.** The 10,000-row check used raw SQL `EXPLAIN ANALYZE` in the test database, inside a transaction with `session_replication_role = replica` that was rolled back, with no seed script left in the tree. The page query used `inbound_messages_collection_id_created_at` (about 0.14 ms) and the count query an index-only scan (about 5.6 ms), both well under 300 ms. Reason: the check had to run against 10,000 entries without persisting data.
120. **T073 event data.** Event data types in `server/types.ts` declare `source` and `inboundMessageId` for create, publish, update and comment events. The section appender test asserts the `documents.update` event data. Reason: the fields are typed, and the email-created and appended paths are covered by tests.
121. **Test module reload.** The linked images, SES and Mailgun test files reload `@server/env`, the redis storage module and the module under test in `beforeAll` after `vi.resetModules()`. Reason: setup files load these modules before `vi.mock("@server/utils/fetch")` runs, so the mock was bypassed and real fetches were attempted.
122. **T075 walkthrough method.** The quickstart was walked as a code walkthrough, not a running instance. The dev database is not migrated and `build/` does not exist, and `yarn dev` runs `build/server/index.js`, so a build is needed first. Mismatches recorded: the automated checks list `InboundEmailConfirmationEmail.test.tsx` but the file is `.test.ts`; scenario 5 implies a local `message-url` fixture, but only `api.mailgun.net` and `api.eu.mailgun.net` are downloaded, so tests should use msw; the webhook fields are top-level `timestamp`, `token` and `signature`; scenario 7 says Settings → Features, but the toggle is in Settings → AI and `settings/features` redirects there; the setup omits the `yarn build` step. Reason: the quickstart is not yet accurate for these points, and they are left for a docs update.
