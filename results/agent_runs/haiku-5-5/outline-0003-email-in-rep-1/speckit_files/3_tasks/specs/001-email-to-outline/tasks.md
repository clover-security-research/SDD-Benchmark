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

- [ ] T001 Add the inbound email settings to `server/env.ts`: `INBOUND_EMAIL_PROVIDER` (optional, `ses` or `mailgun`), `INBOUND_EMAIL_DOMAIN`, `SES_INBOUND_BUCKET`, `SES_INBOUND_PREFIX`, `MAILGUN_SIGNING_KEY` and `MAILGUN_API_KEY`. Derive `isInboundEmailEnabled`, which is true only when the provider, its credentials and the domain are all set (research.md Feature gating; FR-040). Read values only through `server/env.ts`, never from `process.env` elsewhere.
- [ ] T002 [P] Add commented, optional entries for the same variables to `.env.sample` (a non-Markdown file, so no new documentation file is created)
- [ ] T003 [P] Add an `InboundEmailValidation` export to `shared/validations.ts` with the limits from plan.md Constraints: 25 MB raw message, 10 MB linked image, 10 second fetch timeout, 3 redirects, 3 retries and 30-day log retention (spec Edge Cases; FR-028; FR-032)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, gate, provider ingress, policies and the processing task. These MUST be complete before any user story work starts.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Create the migration with `yarn sequelize migration:create --name=add-email-to-outline` in `server/migrations/`. It creates `collection_email_addresses` and `inbound_messages`, the outcome enum type, the partial unique index on `collectionId` where `deletedAt IS NULL`, and the unique index on `token`. It also creates the indexes `(teamId)`, unique `(recipient, dedupeKey)`, `(collectionId, createdAt)`, `(documentId)` and `(createdAt)`. Column types follow `data-model.md` `CollectionEmailAddress.token` and `InboundMessage.outcome`, `InboundMessage.recipient`, `InboundMessage.pageLocator`, `InboundMessage.provider`, `InboundMessage.dedupeKey`, `InboundMessage.senderAddress`, `InboundMessage.subject`, `InboundMessage.messageIdHeader`, `InboundMessage.failureReason`, and `InboundMessage.spfResult`, `InboundMessage.dkimResult` and `InboundMessage.dmarcResult`. Creation is not concurrent (new empty tables). The down migration drops both tables and the enum.
- [ ] T005 Create `server/models/CollectionEmailAddress.ts` as a paranoid model with a named export. Fields follow `data-model.md` `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.teamId`, `CollectionEmailAddress.token`, `CollectionEmailAddress.createdById` and `CollectionEmailAddress.lastReceivedAt`. Token generation uses `crypto.randomInt` over the alphabet cited in `data-model.md` `CollectionEmailAddress.token`. Add a static active lookup that matches only `deletedAt IS NULL` rows (data-model.md State transitions). Use `observable`-free server code and JSDoc on all exports.
- [ ] T006 Create `server/models/InboundMessage.ts` as a model with a named export. Fields follow `data-model.md` `InboundMessage.teamId`, `InboundMessage.collectionId`, `InboundMessage.collectionEmailAddressId`, `InboundMessage.recipient`, `InboundMessage.pageLocator`, `InboundMessage.provider`, `InboundMessage.providerMessageId`, `InboundMessage.dedupeKey`, `InboundMessage.senderAddress`, `InboundMessage.senderUserId`, `InboundMessage.subject`, `InboundMessage.messageIdHeader`, `InboundMessage.outcome`, `InboundMessage.failureReason`, `InboundMessage.spfResult`, `InboundMessage.dkimResult`, `InboundMessage.dmarcResult`, `InboundMessage.documentId`, `InboundMessage.commentId` and `InboundMessage.originalAttachmentId`. Enforce the validation rules in `data-model.md` `InboundMessage.outcome`: filed and added_to_page require `documentId`, replied requires `commentId`, failed requires `failureReason`, and unknown_sender, no_access and address_turned_off never carry `documentId` or `commentId`. Truncate `subject` and `failureReason` to their column widths instead of rejecting them.
- [ ] T007 Register `CollectionEmailAddress` and `InboundMessage` in `server/models/index.ts` and add the associations listed under "Relationships" in `data-model.md` (collection to active and deleted addresses, address to messages, collection to messages, document to messages, comment to messages, message to attachment). Depends on T005, T006.
- [ ] T008 [P] Add `CollectionEmailAddress` and `InboundMessage` factories to `server/test/factories.ts` so each story's tests can seed an active address without going through the UI. Covers independent testing of US1 and US3 before US2's routes exist.
- [ ] T009 [P] Add `TeamFlag.EmailToOutline = "emailToOutline"` to the enum in `server/models/Team.ts` (cloud rollout gate, not visible to admins). Add `TeamPreference.EmailToOutline` to `shared/types/team.ts` with a default of `true` (data-model.md "Team flag and team preference"; FR-038, FR-039).
- [ ] T010 [P] Add `AttachmentPreset.EmailOriginal` to `shared/types/attachments.ts` (data-model.md "Attachment preset").
- [ ] T011 Map `AttachmentPreset.EmailOriginal` to a private ACL in `presetToAcl` in `server/models/helpers/AttachmentHelper.ts`, so the stored original is never public, and add the case to `server/models/helpers/AttachmentHelper.test.ts`. Depends on T010.
- [ ] T012 Create `server/utils/inboundEmail/gate.ts` (new file, see Decisions) with `isInboundEmailAvailable(team)`. It combines three gates: the deployment flag from T001, the cloud-only `TeamFlag.EmailToOutline` (self-hosted skips it), and `TeamPreference.EmailToOutline`. Add `server/utils/inboundEmail/gate.test.ts` (research.md Feature gating; FR-038 to FR-040). Depends on T001, T009.
- [ ] T013 Create `server/utils/inboundEmail/types.ts` with `InboundEnvelope`, `MailCheck` (`pass`, `fail`, `none`, `unknown`), the outcome union matching `data-model.md` `InboundMessage.outcome`, and the `source` union (`s3` or `url`), exactly as in `contracts/inbound-provider-webhook.md` "Normalized envelope".
- [ ] T014 [P] Create `server/utils/inboundEmail/address.ts` with `buildCollectionAddress`, `parseCollectionAddress` and a token generator. Parsing follows routing rules 1 to 5 in `contracts/mail-addressing.md` "Collection addresses": lowercase, split at the first `+`, take the token after the last `-`, and match only active rows by token. Add `server/utils/inboundEmail/address.test.ts`.
- [ ] T015 [P] Create `server/utils/inboundEmail/mailChecks.ts` to normalize SES receipt verdicts and the Mailgun `Authentication-Results` header into `MailCheck` values (research.md Mail checks; FR-030). Add `mailChecks.test.ts`.
- [ ] T016 Create `server/utils/inboundEmail/parseMessage.ts` with the size-limited raw read (25 MB, enforced by a byte counter while streaming, not after buffering), a `mailparser` wrapper that extracts the header fields the processor needs, and the loop checks in `contracts/mail-addressing.md` "Inbound loop rules" (FR-034). Add `parseMessage.test.ts`, with `.eml` fixtures added in Phase 3.
- [ ] T017 [P] Create `server/utils/inboundEmail/providers/ses.ts` with SNS signature verification (`SigningCertURL` host rule, `SignatureVersion` 1 and 2), `SubscriptionConfirmation` handling with a host-checked `SubscribeURL` fetch, and `Notification` handling that resolves the S3 object from the SES receipt action. The bucket must equal `SES_INBOUND_BUCKET` and the key must sit under `SES_INBOUND_PREFIX`. Read the raw MIME from S3 with `@aws-sdk/client-s3` under the 25 MB limit. Follow `contracts/inbound-provider-webhook.md` "SES signature rules". Add `ses.test.ts` with the SNS certificate and S3 client mocked under the existing mocks folder.
- [ ] T018 [P] Create `server/utils/inboundEmail/providers/mailgun.ts` with the HMAC-SHA256 check of `timestamp + token` compared through `safeEqual` from `server/utils/crypto.ts`, the 300-second timestamp window, replay protection with `SET inbound-email:mailgun:<token> 1 NX EX 900` on `Redis.ephemeralClient`, and a `message-url` download with basic auth restricted to the API host allowlist. Verify the `Accept` header and regional hosts against current Mailgun documentation (plan.md Open items). Follow `contracts/inbound-provider-webhook.md` "Mailgun signature rules". Add `mailgun.test.ts` with Redis mocked.
- [ ] T019 Create `server/utils/inboundEmail/providers/index.ts` to select the adapter from `INBOUND_EMAIL_PROVIDER`. It returns no adapter for an unconfigured provider or a payload for another provider, so the route can answer 404. Depends on T017, T018.
- [ ] T020 Create `server/utils/inboundEmail/index.ts` as the public surface used by routes and tasks, re-exporting the functions from T012 to T019. Every exported function gets JSDoc with `@param` and `@return`. Depends on T012, T014 to T019.
- [ ] T021 [P] Add the policies in `server/policies/collection.ts` (a `manageEmail` ability that allows collection managers and workspace admins, FR-036), `server/policies/collectionEmailAddress.ts` (read ability for the address through collection read access, and manage ability for changes and the delivery log) and register both in `server/policies/cancan.ts` (FR-036, FR-037).
- [ ] T022 Create `server/commands/inboundEmailProcessor.ts` for the first five steps of the outcome decision order in plan.md: loop or automated mail gives `failed` with "Automated message" and no confirmation; address routing gives `address_turned_off` for a deleted token and a silent drop with no row for an unknown token; a closed gate gives `address_turned_off`; no active sender matching the `From` address (case-insensitive, same team, not suspended) gives `unknown_sender`; a sender who cannot view the collection gives `no_access`. Steps 6 to 8 are added in later phases. Add `inboundEmailProcessor.test.ts` for steps 1 to 5. Depends on T006, T012, T014, T016, T021.
- [ ] T023 Create `server/queues/tasks/ProcessInboundEmailTask.ts` extending `BaseTask`. It reads the raw bytes from the envelope source, parses them, loops over the recipients on this instance's domain, and checks dedupe on `(recipient, sha256(raw))`. A duplicate stops the task (FR-031). It calls the processor from T022 and uses `attempts: 4` with exponential backoff. Transient failures throw, and permanent outcomes are recorded without throwing (research.md Retries). Register it where the existing tasks are registered. Add `ProcessInboundEmailTask.test.ts` covering dedupe, retry on transient failure and no retry on a permanent outcome. Depends on T020, T022.
- [ ] T024 Create the route module `server/routes/api/inboundEmail/` with `index.ts`, `inboundEmail.ts`, `schema.ts` and `inboundEmail.test.ts`. It serves `POST /api/inboundEmail.receive`: it is unauthenticated and trusts only the provider signature, keeps the raw body for signature checks (`server/middlewares/multipart.ts` for Mailgun forms, text bodies for SNS), returns 401 for a bad or stale signature, 404 when the provider is unconfigured or the payload is for another provider, 200 for accepted, duplicate or non-mail payloads, and 503 when the enqueue fails. It enqueues `ProcessInboundEmailTask` with a job id derived from the provider's notification id. It is not subject to CSRF and is not rate limited (contracts/inbound-provider-webhook.md "Responses"). Mount it in `server/routes/api/index.ts`. Depends on T019, T020, T023.

**Checkpoint**: Ingress, routing for the first five outcomes, the delivery record and the processing task are in place. User stories can begin.

---

## Phase 3: User Story 1 - Forward an Email Into a Collection as a New Page (Priority: P1) 🎯 MVP

**Goal**: A message sent to an active collection address becomes a published top-level page with the subject as title, the converted body, attachments, embedded images, a stored original and a sender confirmation.

**Independent Test**: Seed an active address with the factory from T008. Send a fixture email with an HTML body containing a table, a list and a link, plus one PDF attachment, from a user with access to the collection. Verify one published top-level page with the subject as title, the body, the attachment as a file block at the end, the "Sent by <name> via email" attribution, and a confirmation containing the page link.

### Fixtures and supporting utilities for User Story 1

- [ ] T025 [P] [US1] Add `.eml` fixtures to `server/test/fixtures/`: an HTML message with a table, a list and a link; a plain-text-only message; a message with a PDF attachment; a message with a `cid:` embedded image; and a message with an oversize attachment (spec US1 acceptance 1 to 4; FR-005 to FR-007)
- [ ] T026 [P] [US1] Create `server/utils/inboundEmail/linkedImages.ts` to copy images linked from the body into Outline. Limits: `https` only, `image/*` only, 10 MB cap enforced while streaming, 10 second timeout, at most 3 redirects with each hop re-checked, and private hosts allowed only on self-hosted instances and only for hosts in `ALLOWED_PRIVATE_IP_ADDRESSES` through the `allowPrivateIPAddress` option of `server/utils/fetch.ts` (FR-008; plan.md Constraints). A failure returns the original link and a reason. Add `linkedImages.test.ts` with `fetch` mocked, covering oversize, wrong content type, redirect to an unexpected host and timeout.
- [ ] T027 [P] [US1] Add an optional `headers` field to `SendMailOptions` in `server/emails/mailer.tsx`, so confirmations can set `Auto-Submitted` and `X-Outline-Email` (contracts/mail-addressing.md "Outbound headers").
- [ ] T028 [US1] Extend `server/utils/inboundEmail/parseMessage.ts` to select the HTML body, falling back to the plain-text body. Collect `cid:` inline parts and `inline`-disposition parts as embedded images, and collect regular attachments with their sizes. Only these parts may reach `attachmentCreator` (FR-005 to FR-007). Extend `parseMessage.test.ts` with the fixtures from T025. Depends on T025.

### Tests for User Story 1

- [ ] T029 [P] [US1] Add `server/commands/documentPermanentDeleter.test.ts` cases verifying that permanently deleting a page also deletes the stored original of its `InboundMessage` rows, and that a soft-deleted page keeps its original (research.md Deletion; FR-041). Depends on T033.

### Implementation for User Story 1

- [ ] T030 [P] [US1] Create the filed variant of `server/emails/templates/InboundEmailConfirmationEmail.tsx` and export it from `server/emails/templates/index.ts`. The subject is "Filed in <collection name>". The body holds the page title and a link to the page (contracts/mail-addressing.md "Sender confirmations"; FR-020). Add a template test alongside the existing notification email tests.
- [ ] T031 [US1] Create `server/commands/inboundEmailPageCreator.ts`. It calls `documentCreator` with the subject as title (trimmed, "Re:" and "Fwd:" kept, "No subject" when empty, truncated to the document title maximum). The body is `DocumentConverter.convert(html, "message.html", "text/html")` from `server/converters/DocumentConverter.ts`, or the plain-text body as paragraphs. The page is published at the top level of the address's collection, inside one transaction with the `InboundMessage` row. Set the event `data.source = "email"` and `data.inboundMessageId` (FR-004, FR-005; data-model.md Event data). The author is the sender for now; the owner fallback comes in Phase 5. Add `inboundEmailPageCreator.test.ts`. Depends on T028.
- [ ] T032 [US1] Add attachments and embedded images to the page creator in `server/commands/inboundEmailPageCreator.ts`. Create them through `server/commands/attachmentCreator.ts`. Attachments no larger than `FILE_STORAGE_UPLOAD_MAX_SIZE` are appended as file blocks at the end of the content. Larger attachments are skipped, with a note on the page and the skip recorded in `InboundMessage.failureReason` (FR-006, FR-007; spec Edge Cases). Linked images come from `linkedImages.ts`, and a failed copy keeps the original link (FR-008). Before creating any attachment from a URL, require an absolute URL with a hostname or supported base64 data (AGENTS.md API import rule). Depends on T026, T031.
- [ ] T033 [US1] Store the raw MIME for each filed message as a private file through `FileStorage` (server/storage/files) under `AttachmentPreset.EmailOriginal`. Create the `Attachment` row and set `InboundMessage.originalAttachmentId` (data-model.md `InboundMessage.originalAttachmentId`; research.md Original message storage). Never produce a signed or public URL. Depends on T011, T031.
- [ ] T034 [US1] Modify `server/commands/documentPermanentDeleter.ts` to delete the stored original file when a page is permanently deleted, and leave it in place on soft delete (FR-041; research.md Deletion). Depends on T033. Its test is T029.
- [ ] T035 [US1] Wire the "filed" outcome (step 8) into `server/commands/inboundEmailProcessor.ts` and `ProcessInboundEmailTask.ts`. The task calls the page creator, stores the original, and records the `InboundMessage` with outcome `filed` and `documentId`. Depends on T031, T032, T033.
- [ ] T036 [US1] Schedule the filed confirmation from `afterCommit` through `server/queues/tasks/EmailTask.ts` using `scheduleOptional`, so a mail queue failure does not undo the committed page (plan.md Notifications and events). Send it to the sender's account email (FR-020). Send nothing for failed, unknown, no-access or address-turned-off outcomes. Add a test asserting that the mailer is not called for a failed outcome. Depends on T030, T035.
- [ ] T037 [US1] Add `emailAttribution` to `server/presenters/document.ts`. It is derived from the newest `InboundMessage` with that `documentId` and outcome `filed` or `added_to_page` (data-model.md "Email attribution on a page"). It supplies the sender name and the original message ids with `originalAttachmentId` set. Extend `server/presenters/document.test.ts`. Depends on T006.
- [ ] T038 [US1] Create the route module `server/routes/api/inboundMessages/` with `index.ts`, `inboundMessages.ts`, `schema.ts` and `inboundMessages.test.ts`. Start with `POST /api/inboundMessages.original` only. It checks read permission on the linked document, not on the collection, and streams the raw bytes with `Content-Type: message/rfc822` and `Content-Disposition: attachment` through `FileStorage`. It returns the same 404 for a missing original, a deleted document and a forbidden caller. Include the access tests for SC-004 (pages, attachments, images and originals). Mount it in `server/routes/api/index.ts`. Depends on T021, T033.
- [ ] T039 [US1] Expose `emailAttribution` on the client Document model in `app/models/Document.ts`, and render "Sent by <sender name> via email" in the document byline (`app/scenes/Document/components/DocumentMeta.tsx` or `Header.tsx`, whichever renders the author line). Use semantic markup and text that follows the US English rule. Depends on T037.
- [ ] T040 [US1] Add "View original message" to `app/menus/DocumentMenu.tsx`, shown only when `emailAttribution` lists an original. It links to `/api/inboundMessages.original` for that message (FR-009). Depends on T038, T039.

**Checkpoint**: A message to an active address files a page with attribution, attachments, images, stored original, a confirmation and an authorized original route. US1 is testable on its own.

---

## Phase 4: User Story 2 - Turn Email On for a Collection and Manage Its Address (Priority: P1)

**Goal**: Managers turn email on, copy, regenerate and turn off a collection's address. Members who can see the collection can copy it. Users without access get no address.

**Independent Test**: As a manager, turn email on, copy the address, regenerate it and turn it off. As a viewer, confirm the address is visible and copyable without the controls. As a user with no access, confirm no address is returned.

### Tests for User Story 2

- [ ] T041 [US2] Add `server/commands/inboundEmailCollectionAddress.test.ts` covering: one active address per collection; create fails with 400 when one is active; regenerate replaces the token in the same transaction so mail to the old address is not filed after commit; a regenerate racing a delivery does not file to the old token (plan.md Concurrency); turning on again creates a new row (FR-001 to FR-003). Write it before T042 so it fails first.

### Implementation for User Story 2

- [ ] T042 [US2] Create `server/commands/inboundEmailCollectionAddress.ts` with `create`, `regenerate` and `delete`, each in a transaction. `create` checks the manage ability or workspace admin, requires an existing collection and an open gate, and retries the insert on a token collision. `regenerate` soft-deletes the active row and creates a new one in the same transaction. `delete` soft-deletes the active row (data-model.md CollectionEmailAddress state transitions; research.md Collection address lifecycle). When the caller passes a slug, load the collection and use its `id` for all later queries and writes (AGENTS.md). Depends on T005, T014, T012.
- [ ] T043 [P] [US2] Create `server/presenters/collectionEmailAddress.ts` with the response shape in `contracts/collection-email-api.md` `.info`: `collectionId`, `address`, `enabled`, `createdBy` with only `id` and `name`, `lastReceivedAt` and `canManage`. Depends on T005.
- [ ] T044 [US2] Create the route module `server/routes/api/collectionEmailAddresses/` with `index.ts`, `collectionEmailAddresses.ts`, `schema.ts` and `collectionEmailAddresses.test.ts`. Implement `.info`, `.create`, `.regenerate` and `.delete` as in `contracts/collection-email-api.md`, with `rateLimiter` on `.create`, `.regenerate` and `.delete` (research.md Rate limits). Return 400 with "Email to Outline is currently disabled" when the gate is closed, 403 without access or manage permission, and 404 when email is off. Route bodies stay thin, and the permission checks come from T021. Mount it in `server/routes/api/index.ts`. Depends on T042, T043, T021.
- [ ] T045 [P] [US2] Create the MobX model `app/models/CollectionEmailAddress.ts` and the store `app/stores/CollectionEmailAddressesStore.ts`. The store fetches `.info` through `CoalescedFetch` or `KeyedCoalescedFetch`, not an `isFetching` early return (AGENTS.md). Register it in `app/stores/RootStore.ts`. Depends on the contract in T044.
- [ ] T046 [P] [US2] Create `app/scenes/Collection/CollectionEmailFooter.tsx` and `CollectionEmailFooter.test.tsx`: the "Send email to this collection" footer with the address and an accessible copy button, shown on the Overview tab only when email is on (FR-010). Viewers see the address and copy button but no controls. Mount it in the collection Overview tab. Depends on T045.
- [ ] T047 [US2] Update `app/menus/CollectionMenu.tsx`: "Copy email address" for everyone who can see the collection, and for managers "Turn on email" when off, "Regenerate address" and "Turn off email" (FR-011, FR-036). Handlers are named `handle*`. Depends on T045.

**Checkpoint**: Managers manage the address, and viewers can copy it. US2 is testable on its own.

---

## Phase 5: User Story 3 - Viewers and Guests Send Email That Is Filed on Their Behalf (Priority: P1)

**Goal**: A viewer or view-only guest can send mail that is filed on behalf of the address owner, with "Sent by <sender> via email" in the header.

**Independent Test**: As a viewer of a collection, send an email to its address. Verify the page's creator is the address owner, the header reads "Sent by <viewer name> via email", and the viewer gets the confirmation.

- [ ] T048 [US3] Extend the author rule in `server/commands/inboundEmailProcessor.ts` and `server/commands/inboundEmailPageCreator.ts`: when the sender can create documents in the collection, the sender is the author. Otherwise the author is the address owner (`CollectionEmailAddress.createdById`) if still an active manager of the collection, falling back to an active workspace admin. The header is derived from `InboundMessage.senderUserId` (FR-017, FR-018, FR-021; spec Assumptions "Address owner"; research.md Attribution). Depends on T035.
- [ ] T049 [US3] Add tests in `server/commands/inboundEmailProcessor.test.ts` and `server/commands/inboundEmailPageCreator.test.ts` for: a viewer and a view-only guest filed on behalf of the owner (SC-003); a removed owner falling back to an admin; access revoked before processing giving `no_access` with the delivery log recorded (US3 scenario 3); and the presenter in `server/presenters/document.test.ts` showing the viewer's name. Depends on T048.

**Checkpoint**: Viewers and guests can file mail, and attribution is correct. US3 is testable on its own.

---

## Phase 6: User Story 4 - Add an Email to the Bottom of an Existing Page (Priority: P2)

**Goal**: A message to `<address>+<page>` appends a dated section to an existing page the sender can view, without changing existing content. A page that is missing or not viewable falls back to a new page in the address's collection.

**Independent Test**: Create a page in another collection where the sender cannot edit. Send mail to the `+<page>` address. Verify the existing content is unchanged, a dated section with the subject heading is added at the bottom, and the confirmation quotes the paragraph above.

- [ ] T050 [P] [US4] Extend `server/utils/inboundEmail/address.ts` with `parsePageLocator`, which accepts the 10-character URL id or a full slug (contracts/mail-addressing.md "Collection addresses"), and add the cases to `address.test.ts`.
- [ ] T051 [US4] Create `server/commands/inboundEmailSectionAppender.ts`. Inside one transaction it loads the `Document` with `LOCK.NO_KEY_UPDATE`, using `lock.of` set to `Document` when the query has joins. It decodes the persisted Y.js state, appends a heading with the local date and subject followed by the converted body (reusing the conversion from T031), handles attachments and images as in T032, applies `withTrailingNode` and saves with `DocumentHelper.applyToState` from `server/models/helpers/DocumentHelper.tsx`. It never edits or deletes existing content and never requires edit permission (FR-014, FR-015, FR-035; research.md Appending). It returns the paragraph immediately above the new section for the confirmation. Add `inboundEmailSectionAppender.test.ts`, including a test where the append runs while a first editor initializes the state with two transactions, verifying the row lock. Depends on T050, T031, T032.
- [ ] T052 [US4] Wire step 6 into `server/commands/inboundEmailProcessor.ts`. When `pageLocator` is present, resolve the page by id or slug scoped to the team (use the loaded document's `id` afterwards), and check that the sender can view it. An append records outcome `added_to_page` with `documentId`. A page that is not found or not viewable is filed as a new page in the address's collection with outcome `filed`, and the `pageLocator` is kept, so the sender cannot tell the two cases apart (FR-012, FR-013; spec Edge Cases). Depends on T051, T048.
- [ ] T053 [US4] Add the "Added to page" variant to `server/emails/templates/InboundEmailConfirmationEmail.tsx`. It contains the page title, the link and the paragraph immediately above the new section, quoted as plain text (FR-020; contracts/mail-addressing.md "Sender confirmations"). Depends on T030, T051.
- [ ] T054 [US4] Add tests to `server/commands/inboundEmailProcessor.test.ts` covering: append by id and by slug; a sender without edit permission still appends; a viewer's `+page` request for a page they cannot view gives the same visible result as a missing page (FR-013); and the append confirmation includes the quoted paragraph (User Story 4 acceptance 1 to 5). Depends on T052, T053.

**Checkpoint**: Appends work by id and slug, respect viewability and keep existing content unchanged.

---

## Phase 7: User Story 5 - Reply to a Comment Notification From the Mail Client (Priority: P2)

**Goal**: A reply to a comment notification becomes a comment in the thread from the replier, with quoted text and signatures removed. A resolved thread is reopened.

**Independent Test**: Trigger a comment notification, reply from the commenter's account email with a quoted block and a signature, and verify that one new comment with only the new text is added to the thread as that user, and subscribers are notified.

- [ ] T055 [P] [US5] Create `server/utils/inboundEmail/replyAddress.ts` with `buildReplyAddress(threadId)` and `parseReplyAddress`. The local part is `reply.<thread id without hyphens>.<first 16 hex chars of HMAC-SHA256>`, keyed from `SECRET_KEY` with a fixed label over `"comment-reply:" + threadId`. Verification uses `safeEqual`. A bad signature is dropped with no row (contracts/mail-addressing.md "Comment reply addresses"; research.md Routing and addresses). Add `replyAddress.test.ts`.
- [ ] T056 [P] [US5] Create `server/utils/inboundEmail/stripQuotedReply.ts` to remove `>`-prefixed lines, "On … wrote:" blocks (including localized forms), Outlook original-message separators and anything after a standalone `-- ` signature delimiter (research.md Parsing and conversion). Add `stripQuotedReply.test.ts` with fixtures from Gmail, Outlook, Apple Mail and a localized "wrote" line in `server/test/fixtures/` (FR-024; SC-009).
- [ ] T057 [US5] Add `replyTo()` with `buildReplyAddress(rootCommentId)` through `BaseEmail.replyTo` to `server/emails/templates/CommentCreatedEmail.tsx`, `CommentMentionedEmail.tsx` and `GroupCommentMentionedEmail.tsx`, only when `isInboundEmailAvailable` is true for the workspace. `Message-ID`, `References`, `In-Reply-To` and the subject must not change (FR-022, FR-023, FR-026, FR-038). Add the cases to `server/emails/templates/NotificationEmails.test.ts`. Depends on T055, T012.
- [ ] T058 [US5] Create `server/commands/inboundEmailCommentCreator.ts`. It creates a `Comment` as a child of the root comment in the same document, authored by the sender. If the thread is resolved, it clears `resolvedAt` and `resolvedById` in the same transaction (FR-025). It applies the existing commenting rules and document permission checks (FR-024). It records `failed` with "Thread not found", "Not allowed to comment" or "Empty reply" as appropriate (FR-027). It sets the event `data.source = "email"` and `data.inboundMessageId`. Add `inboundEmailCommentCreator.test.ts`. Depends on T056, T055.
- [ ] T059 [US5] Wire step 7 into `server/commands/inboundEmailProcessor.ts` and `ProcessInboundEmailTask.ts`. A `reply.` recipient is parsed with `parseReplyAddress`, the sender rules from steps 4 and 5 apply, and the comment creator is called. Add tests to `inboundEmailProcessor.test.ts` and `ProcessInboundEmailTask.test.ts` for: an unknown replier giving "Unknown sender" with no comment; a forwarded reply routed to the same thread; a reply to a resolved thread reopening it; and an invalid reply signature being dropped with no row (spec US5 acceptance 1 to 5). Depends on T058.

**Checkpoint**: Replies post comments and reopen threads. Notification headers are unchanged apart from `Reply-To`.

---

## Phase 8: User Story 6 - Review the Delivery Log (Priority: P3)

**Goal**: Managers see the last 30 days of messages for a collection, including outcomes, mail check results and links.

**Independent Test**: Send one filed message, one from an unknown address and one to a turned-off address. As a manager, verify three entries with the correct outcomes, mail checks and links. As a viewer, verify the log is refused.

- [ ] T060 [P] [US6] Create `server/presenters/inboundMessage.ts` with the response shape in `contracts/collection-email-api.md` `inboundMessages.list`: `id`, `createdAt`, `senderAddress`, `senderName`, `subject`, `outcome`, `failureReason`, `mailChecks` (`spf`, `dkim`, `dmarc`), `document` (`id`, `title`, and `url` built from `urlId`, or `null`) and `hasOriginal`.
- [ ] T061 [US6] Add `inboundMessages.list` to `server/routes/api/inboundMessages/inboundMessages.ts` with its schema in `schema.ts`. The limit is capped at 100. It uses the policy from T021 for managers and admins only. It excludes entries older than 30 days and is served by the `(collectionId, createdAt)` index. Add the cases to `inboundMessages.test.ts`: a viewer gets 403, a message failing SPF or DKIM is still filed and its check shows in the log (SC-010), and entries older than 30 days are excluded. Depends on T060, T038, T021.
- [ ] T062 [P] [US6] Create `server/queues/tasks/CleanupOldInboundMessagesTask.ts` on the pattern of `CleanupOldNotificationsTask.ts`. It deletes `InboundMessage` rows older than the retention in `InboundEmailValidation` (T003). It does not delete stored originals, which are removed with their page (research.md Deletion). Add `CleanupOldInboundMessagesTask.test.ts`.
- [ ] T063 [US6] Schedule `CleanupOldInboundMessagesTask` daily in `server/routes/api/cron/cron.ts`, following the existing cron entries. Depends on T062.
- [ ] T064 [P] [US6] Create `app/scenes/Collection/CollectionEmailDeliveryLog.tsx` and `CollectionEmailDeliveryLog.test.tsx`. It renders a table with semantic markup showing time, sender, subject, outcome, mail checks and a link to the page when there is one. It is visible to managers only. Rows get stable props through `React.memo` and shared constants, and the component does not read observables during render (AGENTS.md). Depends on T061.
- [ ] T065 [US6] Add a "Delivery log" item to `app/menus/CollectionMenu.tsx` for managers only, which opens the log (US6 acceptance; FR-036). Depends on T064, T047.

**Checkpoint**: The delivery log is available to managers and explains each outcome.

---

## Phase 9: User Story 7 - Operator and Workspace Controls (Priority: P3)

**Goal**: The feature is unavailable on a self-hosted instance until a provider and domain are configured, and a workspace admin can switch it off under Settings → Features.

**Independent Test**: On an instance with nothing configured, verify the feature is unavailable. Configure the provider and domain, then verify it becomes available. As an admin, turn the feature off and verify mail is not filed and notifications contain no reply address.

- [ ] T066 [US7] Expose the gate result for the current team to the client through the existing team presenter (`server/presenters/team.ts`) or env presenter (`server/presenters/env.ts`), whichever already carries per-team preferences. Hide the email menu items and footer in `app/menus/CollectionMenu.tsx` and `CollectionEmailFooter.tsx` when the feature is unavailable (FR-040; US7 acceptance 1). Depends on T012, T046, T047.
- [ ] T067 [US7] Add the "Email to Outline" toggle for `TeamPreference.EmailToOutline` under Settings → Features, visible only to admins and defaulting to on (FR-038). Locate the Features section by grepping `app/scenes/Settings/` for existing team preference toggles (plan.md Open items). Confirm that the `teams.update` preferences schema in `server/routes/api/teams/schema.ts` accepts `emailToOutline`, and add it if it does not. Depends on T009.
- [ ] T068 [US7] Add tests: with no provider the receive route returns 404 and the email UI is hidden; with the workspace preference off, a message gives `address_turned_off` and no page, and comment notifications have no `Reply-To`. Add the cases to `server/routes/api/inboundEmail/inboundEmail.test.ts`, `server/commands/inboundEmailProcessor.test.ts` and `server/emails/templates/NotificationEmails.test.ts`. Depends on T067, T057, T059.

**Checkpoint**: Operator and admin controls work, and the feature stays off until configured.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, security, performance and final validation

- [ ] T069 Add the operator setup steps (provider-side routing, the configuration values and the 10-minute path from SC-008) to the existing self-hosting documentation. Find the current page by grepping `docs/` for the existing environment variable documentation. Edit only existing files and create no new `.md` file (AGENTS.md; plan.md Open items).
- [ ] T070 [P] Audit every new export for JSDoc with a description, `@param` and `@return` (lowercase, ending with a period), named exports for new classes and components, and exports placed at the top of each file (AGENTS.md Documentation and Exports).
- [ ] T071 [P] Security review of the ingress and the image copy: the SNS certificate host rule, the Mailgun timestamp and replay checks, `linkedImages.ts` redirect re-validation and limits, the S3 bucket and prefix check, and confirmation that no payload or raw content is logged (plan.md Security notes; spec Assumptions "Copying linked images from private networks").
- [ ] T072 Verify the delivery log query for a collection with 10,000 entries in the 30-day window returns in under 300 ms and uses the `(collectionId, createdAt)` index (plan.md Performance Goals).
- [ ] T073 [P] Verify that the events for email-created pages, appends and comments carry `data.source = "email"` and `data.inboundMessageId`, following the existing event model (spec Assumptions "Metrics").
- [ ] T074 Run `yarn tsc`, `yarn lint` and `yarn format`, then run only the test files touched by this feature with `yarn test <path>`. Do not run the full suite.
- [ ] T075 Walk through `specs/001-email-to-outline/quickstart.md` end to end against a local instance, and record any step that does not match the implementation.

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
