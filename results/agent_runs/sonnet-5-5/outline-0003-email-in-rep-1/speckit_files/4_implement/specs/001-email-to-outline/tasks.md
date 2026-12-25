---

description: "Task list for Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (inbound-endpoints.md, api.md, email-formats.md), quickstart.md

**Tests**: Included. plan.md (Technical Context: Vitest, colocated `.test.ts`), quickstart.md section 1 and success criteria SC-006/SC-007 require automated coverage of signature rejection, replay, SSRF refusal, idempotency, access and fallback cases. Server tests that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story. Story order follows spec.md priorities. Shared pieces needed by every story (models, migrations, policies, plugin skeleton, pipeline skeleton) are in Phase 2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1 to US7) from spec.md
- Paths are relative to the repository root. `PLUGIN` = `plugins/inbound-email`.

## Conventions for data-model citations

Constrained fields are cited as `data-model.md` `Entity.field`. The canonical constraint lives in data-model.md; tasks only add what is task-specific.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, configuration and shared types

- [X] T001 Create the plugin skeleton `PLUGIN/plugin.json` and empty `PLUGIN/server`, `PLUGIN/client`, `PLUGIN/shared` directories, mirroring `plugins/slack/plugin.json` (id `inbound-email`)
- [X] T002 [P] Define provider and domain configuration in `PLUGIN/server/env.ts` per research.md R11: `INBOUND_EMAIL_PROVIDER` (`ses`|`mailgun`), `INBOUND_EMAIL_DOMAIN`, `INBOUND_EMAIL_SES_ALLOWED_ACCOUNTS`, optional SES bucket/region and SNS host override, `MAILGUN_API_KEY`, `MAILGUN_WEBHOOK_SIGNING_KEY`, `INBOUND_EMAIL_ALLOWED_FETCH_HOSTS`, and a cloud rollout setting for FR-027. Export a helper `isInboundEmailActive()` that is true only when the provider and domain are set (and the Mailgun keys when `mailgun`)
- [X] T003 [P] Extend shared types: add optional `email` to `SourceMetadata` in `shared/types/attachments.ts` per data-model.md `Page email source` (`email.messageId`, `email.senderUserId`, `email.senderName`, `email.inboundEmailId`, `email.originalAttachmentId`); add `AttachmentPreset.InboundEmail` in the same file; add `TeamPreference.InboundEmail` (default true) in `shared/types/team.ts` and `shared/constants` defaults, citing data-model.md `Workspace setting`
- [X] T004 [P] Add `collectionEmails.enable`, `collectionEmails.regenerate`, `collectionEmails.disable` to the event types in `server/types.ts` (FR-004) and allow `data.source = "email"` on document and comment events (FR-029)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, authorization and the processing pipeline skeleton that all stories use

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create migration `server/migrations/<timestamp>-create-collection-email-addresses.js` via `yarn sequelize migration:create`, implementing data-model.md `CollectionEmailAddress.localPart` (unique), `CollectionEmailAddress.collectionId` (ON DELETE CASCADE), `CollectionEmailAddress.createdById`, `CollectionEmailAddress.lastReceivedAt` and `CollectionEmailAddress.disabledAt`, with the partial unique index on active rows per collection and the index on `teamId`
- [X] T006 Create migration `server/migrations/<timestamp>-create-inbound-emails.js` implementing every field of data-model.md `InboundEmail` (including `InboundEmail.provider`, `InboundEmail.spf`, `InboundEmail.dkim`, `InboundEmail.dmarc`, `InboundEmail.outcome`, `InboundEmail.attempts`) and its three indexes (unique `provider, messageId, recipient`; `collectionId, createdAt DESC`; `createdAt`)
- [X] T007 [P] Create model `server/models/CollectionEmailAddress.ts` (depends on T005) with `CollectionEmailAddress.localPart` generation using a CSPRNG token (shape per data-model.md `CollectionEmailAddress.localPart` and contracts/email-formats.md), a static `findActiveByLocalPart`, and a `regenerate` method that disables the current row and inserts a new one in one transaction (data-model.md `CollectionEmailAddress.disabledAt`); register in `server/models/index.ts`
- [X] T008 [P] Create model `server/models/InboundEmail.ts` (depends on T006) with enums for `InboundEmail.provider`, `InboundEmail.spf`/`dkim`/`dmarc` and `InboundEmail.outcome`; truncate `InboundEmail.subject` on set; register in `server/models/index.ts`
- [X] T009 [P] Add model tests `server/models/CollectionEmailAddress.test.ts` covering token shape, uniqueness, single active address per collection, regenerate transaction and tombstone lookup
- [X] T010 Add `buildCollectionEmailAddress` and `buildInboundEmail` factories in `server/test/factories.ts` (depends on T007, T008)
- [X] T011 [P] Create policies `server/policies/collectionEmailAddress.ts` (read = can read collection; manage = collection manage or workspace admin) and `server/policies/inboundEmail.ts` (read = manager of the collection only), and register them in `server/policies/index.ts`; add `server/policies/collectionEmailAddress.test.ts`
- [X] T012 [P] Add the private preset to `server/models/helpers/AttachmentHelper.ts`: `AttachmentPreset.InboundEmail` uses private ACL, the workspace upload limit for attachments and a separate cap for the original message (data-model.md `Attachment`); add a test next to the helper if one exists, otherwise `server/models/helpers/AttachmentHelper.test.ts`
- [X] T013 [P] Accept the `inboundEmail` boolean preference in `server/routes/api/team/schema.ts` (and wherever preferences are validated) so the existing `team.update` carries it (api.md), citing data-model.md `Workspace setting`
- [X] T014 [P] Create shared address helpers `PLUGIN/shared/address.ts`: build and parse `<localPart>[+<page>]@<domain>` and `reply+<token>@<domain>` per contracts/email-formats.md; malformed page suffix parses as "no page"; add `PLUGIN/shared/address.test.ts`
- [X] T015 [P] Create `PLUGIN/server/helpers/ParsedMessage.ts`: a `mailparser` wrapper exposing from, to/cc recipients, Message-ID, subject, html, text, attachments, inline `cid` parts, and `isAutomated` detection per research.md R10 (`Auto-Submitted`, `X-Auto-Response-Suppress`, `Precedence`, null return-path); add `ParsedMessage.test.ts` with fixture messages under `PLUGIN/server/test/fixtures/`
- [X] T016 [P] Create `PLUGIN/server/helpers/SenderResolver.ts`: match From case-insensitively to exactly one active (non-suspended) user in the team (ambiguous means unknown), compute `verified = any(pass)` from the SPF/DKIM/DMARC record (research.md R4), and choose the author: sender when verified and able to create documents in the collection, else the address owner (`CollectionEmailAddress.createdById`) with fallback to another collection manager or admin, else a `no_owner` failure (FR-014..016, FR-023); add `SenderResolver.test.ts`
- [X] T017 Create the provider abstraction `PLUGIN/server/providers/InboundProvider.ts` (interface: `verify`, `record`, `fetchRawMessage(inboundEmail)`) and a test-only provider `PLUGIN/server/test/FixtureProvider.ts` that returns raw MIME fixtures, so the pipeline can be tested before real providers exist
- [X] T018 Create the main pipeline `PLUGIN/server/tasks/ProcessInboundEmailTask.ts` (depends on T007, T008, T015, T016, T017): load the `InboundEmail` row, set `attempts` (max 3 with backoff, terminal `failed`, per data-model.md `InboundEmail.attempts` and `InboundEmail.outcome` transitions), re-check feature active and `TeamPreference.InboundEmail`, resolve the recipient to a collection address or reply address, classify drops (`address_off`, unknown sender, no access to the collection, collection deleted or archived), update `CollectionEmailAddress.lastReceivedAt`, and dispatch to pluggable handlers (new page, append, reply) added by later stories; log provider request id and Message-ID on every line and increment `Metrics` counters (FR-026, FR-030)
- [X] T019 Register the plugin in `PLUGIN/server/index.ts` through `PluginManager` (`Hook.API`, `Hook.Task`, `Hook.Processor`, `Hook.EmailTemplate`) only when `isInboundEmailActive()` is true (FR-022); add `PLUGIN/server/index.test.ts` asserting nothing is registered when unconfigured
- [X] T020 [P] Write pipeline tests `PLUGIN/server/tasks/ProcessInboundEmailTask.test.ts` for idempotency on `(provider, messageId, recipient)`, retry then `failed` after the third attempt, `address_off` for disabled and regenerated addresses, unknown sender, ambiguous sender, suspended sender and no collection access (the first drop scenarios of US3 and the edge cases list)

**Checkpoint**: Foundation ready; mail fixtures can be pushed through the pipeline and are dropped or routed correctly

---

## Phase 3: User Story 1 - Forward an email into a collection (Priority: P1) 🎯 MVP

**Goal**: A message to a collection address becomes a published top-level page with attachments, images, "via email" attribution, a private original message and a confirmation email.

**Independent Test**: Create an address with the factory, push a fixture with a table, a PDF, a `cid:` image and a linked image through the pipeline from an editor, then from a viewer, and verify the page, attachment, copied images, attribution, original-message access and confirmation email.

### Tests for User Story 1

- [X] T021 [P] [US1] Tests for `ImageCopier` in `PLUGIN/server/helpers/ImageCopier.test.ts`: copies a public image, leaves a plain link for unreachable, oversize, non-image and private-host URLs (SSRF, FR-008), honors `ALLOWED_PRIVATE_IP_ADDRESSES` only when not cloud hosted, revalidates redirects
- [X] T022 [P] [US1] Tests for `MessageConverter` in `PLUGIN/server/helpers/MessageConverter.test.ts`: HTML to Prosemirror using the HTML import conversion, plain text fallback, empty message is a failure, long subject truncated to the maximum title length, `Re:`/`Fwd:` kept
- [X] T023 [P] [US1] Pipeline tests in `PLUGIN/server/tasks/FileNewPage.test.ts` for acceptance scenarios US1.1 to US1.6: editor creates the page as creator, plain text body, `cid:` and linked images remain after the source link breaks, viewer and view-only guest file on behalf of the owner (FR-016), unverified sender (all checks fail) files as the owner (FR-023, SC-008), oversized attachment skipped and noted, owner unavailable falls back to a manager or admin, otherwise `failed`
- [X] T024 [P] [US1] Tests for `EmailFiledEmail` in `server/emails/templates/EmailFiledEmail.test.ts` (or under `PLUGIN/server/emails/`): sent to the Outline account address only (never Reply-To), not sent to automated senders, suppressed in `beforeSend` for a missing or suspended sender, omission note shown
- [X] T025 [P] [US1] Tests for `collectionEmails.original` in `PLUGIN/server/api/original.test.ts`: reader gets a redirect/stream, non-reader gets 404, access is rechecked per request, no public ACL or stable unauthenticated URL (FR-009, SC-006)

### Implementation for User Story 1

- [X] T026 [P] [US1] Implement `PLUGIN/server/helpers/ImageCopier.ts` using the SSRF-filtering `fetch`, mime sniffing, per-image and total byte caps enforced while streaming, timeouts and failure-to-link behavior (research.md R8); reuse `TextHelper.replaceImagesWithAttachments` where it meets those limits; stored image URLs must be stable attachment URLs, not signed URLs
- [X] T027 [P] [US1] Implement `PLUGIN/server/helpers/MessageConverter.ts`: convert the HTML part with `DocumentConverter`/`HtmlPreprocessor`, fall back to text, build title from `InboundEmail.subject` (truncate to the max title length), append attachments as file blocks at the end via `attachmentCreator` using `AttachmentPreset.InboundEmail`, skip attachments above the workspace upload limit and return an `omitted` list (FR-005..007)
- [X] T028 [US1] Store the original message in `PLUGIN/server/helpers/OriginalMessageStore.ts`: write the raw message as a private attachment (size cap while streaming), set `InboundEmail.originalAttachmentId`, link it to the document, and record `Document.sourceMetadata.email` including `email.originalAttachmentId` (FR-009, FR-017); the attachment is deleted with the page
- [X] T029 [US1] Implement `PLUGIN/server/tasks/FileNewPage.ts` (depends on T026 to T028, called from T018): create the published top-level page with `documentCreator`, choose author per `SenderResolver`, set `sourceMetadata.email` with `email.senderName`, emit normal events with `data.source = "email"` (FR-029), set `InboundEmail` outcome `filed`, `documentId`, `filedAsUserId` using `afterCommit` non-fatal scheduling for the confirmation
- [X] T030 [P] [US1] Create `PLUGIN/server/emails/EmailFiledEmail.tsx` extending `BaseEmail` per contracts/email-formats.md (title, link, omission note, no content the sender cannot read); recipient is the sender's account email; reload recipient and re-check in `beforeSend`; register with `Hook.EmailTemplate`
- [X] T031 [US1] Implement `collectionEmails.original` in `PLUGIN/server/api/original.ts` (authenticated, `AuthenticationType.APP`, zod schema, `can(user, "read", document)`, load by canonical id, short-lived signed redirect or stream, 404 otherwise); wire it into the plugin router in T019's `index.ts`
- [X] T032 [P] [US1] Expose `sourceMetadata.email` (sender name, message id presence, `originalAttachmentId` presence) in `server/presenters/document.ts` and the `Document` client model in `app/models/Document.ts`, without leaking data to readers who should not see it
- [X] T033 [P] [US1] Show "Sent by <name> via email" in the document header and history/activity: update the component under `app/components/DocumentMeta*` (and revision/event rendering in `app/components/EventListItem.tsx`) driven by `sourceMetadata.email`
- [X] T034 [US1] Add a "View original message" item to `app/menus/DocumentMenu.tsx` that opens `collectionEmails.original`, visible only when `sourceMetadata.email.originalAttachmentId` is set

**Checkpoint**: User Story 1 works end to end from the pipeline; provider ingestion and address management follow in US5 and US3

---

## Phase 4: User Story 2 - Reply to a comment notification by email (Priority: P1)

**Goal**: A reply to a comment notification email is posted into the thread as the verified sender with quoted text and signature removed.

**Independent Test**: Send a comment notification, check its Reply-To, push a reply fixture from the recipient (verified), and verify a reply authored by them; unverified and unauthorized replies are dropped.

### Tests for User Story 2

- [X] T035 [P] [US2] Tests for `ReplyToken` in `PLUGIN/server/helpers/ReplyToken.test.ts`: round trip, same token for every recipient, tampered tag and truncated tokens rejected, constant-time compare, local part within 64 characters
- [X] T036 [P] [US2] Tests for `QuoteStripper` in `PLUGIN/server/helpers/QuoteStripper.test.ts` against a fixture corpus (`On … wrote:`, Original Message, `From:/Sent:` blocks, localized variants, `> ` quotes, `-- ` signatures, Outlook `#divRplyFwdMsg`/blockquote); empty remainder yields nothing
- [X] T037 [P] [US2] Notification tests in `server/emails/templates/NotificationEmails.test.ts`: comment created, comment mentioned and group comment mentioned carry `reply+<token>` Reply-To only when the feature is active and the team preference is on; `Message-ID`/`References` unchanged; reply address omitted and actor Reply-To restored when inactive
- [X] T038 [P] [US2] Pipeline tests in `PLUGIN/server/tasks/PostReply.test.ts` for US2.1 to US2.4: reply posted as the recipient with stripped text, forwarded-notification colleague authors it, no comment permission is dropped with reason, resolved thread reopens, unverified sender dropped (FR-021), deleted document or thread dropped, nothing left after stripping is not posted

### Implementation for User Story 2

- [X] T039 [P] [US2] Implement `PLUGIN/server/helpers/ReplyToken.ts` per research.md R7: `base64url(threadId) + "." + 16-char HMAC` keyed from `env.SECRET_KEY` with a purpose string; export `encodeReplyToken`/`decodeReplyToken`
- [X] T040 [P] [US2] Implement `PLUGIN/server/helpers/QuoteStripper.ts` per research.md R6 (prefers the HTML part, converts with the comment parser; same interface if a library replaces it later)
- [X] T041 [US2] Add an optional reply-address hook to `server/emails/templates/BaseEmail.tsx` and use it in `CommentCreatedEmail.tsx`, `CommentMentionedEmail.tsx` and `GroupCommentMentionedEmail.tsx` in `server/emails/templates/`; the reply address takes precedence over the actor `replyTo`; re-check feature active and `TeamPreference.InboundEmail` in `beforeSend` (FR-019, FR-027)
- [X] T042 [US2] Implement `PLUGIN/server/tasks/PostReply.ts` (called from T018): decode token, load the thread by canonical id, require verified sender, require `can(user, "createComment", document)` through the normal rules, strip quotes, create the comment through the existing comment creation logic (`server/commands/` or the comments route model methods) with `data.source = "email"`, reopen a resolved thread, set outcome `replied` and `InboundEmail.commentId` (FR-020, FR-021, FR-029); thread subscribers are notified by the normal events

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Turn on, copy, regenerate and turn off a collection address (Priority: P1)

**Goal**: Managers manage the address; everyone who can see the collection can copy it.

**Independent Test**: As a manager enable, copy, regenerate, and disable; mail to the old or disabled address is dropped; a non-manager sees only copy; a user without access sees nothing.

### Tests for User Story 3

- [X] T043 [P] [US3] API tests in `PLUGIN/server/api/collectionEmails.test.ts` for info, enable (idempotent, 400 when inactive), regenerate, disable, authorization (manager, editor, viewer, no access returns 404, API-key auth rejected), slug and UUID inputs both persist the canonical id, events emitted without the token in event data (FR-004)
- [X] T044 [P] [US3] Processor tests in `PLUGIN/server/processors/CollectionEmailProcessor.test.ts`: collection deleted or archived disables addresses; team preference off does not delete addresses

### Implementation for User Story 3

- [X] T045 [US3] Implement `PLUGIN/server/api/collectionEmails.ts` (`info`, `enable`, `regenerate`, `disable`) with zod schemas in `PLUGIN/server/api/schema.ts`, `auth()` with `AuthenticationType.APP`, `rateLimiter`, policies from T011, transactions, `Event.createFromContext` for `collectionEmails.*`, and a presenter `PLUGIN/server/presenters/collectionEmailAddress.ts`; follow contracts/api.md and register in the plugin router
- [X] T046 [P] [US3] Implement `PLUGIN/server/processors/CollectionEmailProcessor.ts` to disable addresses on collection delete or archive (data-model.md `CollectionEmailAddress.disabledAt`) and register under `Hook.Processor`
- [X] T047 [P] [US3] Create the client model and store: `PLUGIN/client/stores` or `app/models/CollectionEmailAddress.ts` plus store registration following existing client patterns, with `info`, `enable`, `regenerate`, `disable` calls (use `CoalescedFetch` for info)
- [X] T048 [US3] Add a "Copy email address" action (and manager-only enable/regenerate/disable entries) to `app/menus/CollectionMenu.tsx`, visible only when the feature is active for the workspace and the collection is readable
- [X] T049 [P] [US3] Add the "Send email to this collection" footer with a copy control to the Overview tab under `app/scenes/Collection/` (new component `app/scenes/Collection/components/EmailFooter.tsx`)
- [X] T050 [P] [US3] Add the collection settings section with the address, short explanation, copy button and manager controls in `PLUGIN/client/components/AddressPanel.tsx`, registered from `PLUGIN/client/index.tsx` into the collection edit scene (follow the placement used by existing collection settings)

**Checkpoint**: All P1 stories are independently functional

---

## Phase 6: User Story 4 - Add an email to an existing page (Priority: P2)

**Goal**: `<address>+<page>` appends a dated section to a readable page, leaving existing content untouched, with a fallback to a new page.

**Independent Test**: Send to `<address>+<urlId>` and verify the dated section at the bottom, unchanged earlier content, and a confirmation quoting the paragraph above; unreadable or archived targets file a new page without revealing anything.

### Tests for User Story 4

- [X] T051 [P] [US4] Pipeline tests in `PLUGIN/server/tasks/AppendToPage.test.ts` for US4.1 to US4.5: append in another collection the sender can read, read-only page append succeeds, full slug resolves to the same page, missing, deleted, unreadable, archived and template targets all fall back to a new page with an identical outcome and confirmation (no signal), malformed suffix falls back; reload and decode persisted state to verify existing nodes are byte-identical and the trailing paragraph exists, including concurrent first-editor initialization; two concurrent appends both persist

### Implementation for User Story 4

- [X] T052 [US4] Implement `PLUGIN/server/tasks/AppendToPage.ts` (called from T018): resolve the target once and use the canonical `id` thereafter (FR-011), require `read` and appendable state (not archived, deleted, template), otherwise delegate to `FileNewPage` identically (FR-013); convert the body with `MessageConverter`, build `## <date> – <subject>` followed by body and file blocks, apply under a row lock with `withTrailingNode` and `DocumentHelper.applyToState`, create a revision and event with `data.source = "email"`, record `sourceMetadata`/revision metadata for the "via email" display (data-model.md `Page email source`), set outcome `added_to_page`
- [X] T053 [US4] Extend `EmailFiledEmail.tsx` (PLUGIN/server/emails) to include the paragraph above the new section for appends, only when the sender can read the page, and add a test case to the T024 test file
- [X] T054 [P] [US4] Show "via email" attribution for appended sections in history and activity: update `app/components/EventListItem.tsx` (and revision list rendering if separate) using the revision/event metadata recorded in T052

**Checkpoint**: User Stories 1 to 4 work independently

---

## Phase 7: User Story 5 - Self-hosted operator connects a mail provider (Priority: P2)

**Goal**: SES (SNS) and Mailgun inbound webhooks authenticate every request, record and enqueue, and support large messages; the feature is inert when unconfigured.

**Independent Test**: Post valid and forged SNS and Mailgun fixtures to the endpoints; valid ones create `InboundEmail` rows and a filed page, forged ones return 401 with no row and no outbound request.

### Tests for User Story 5

- [X] T055 [P] [US5] Tests for `SesProvider` in `PLUGIN/server/providers/SesProvider.test.ts` (`// @vitest-isolate true` if mocking): valid signature versions 1 and 2, bad signature, certificate or subscribe URL off the allowed host pattern (all AWS partitions, `.cn`), operator override host, unauthorized account id, account match across regions, subscription confirmation followed only after checks, no outbound request on rejection, large message read from the configured bucket with a byte cap
- [X] T056 [P] [US5] Tests for `MailgunProvider` in `PLUGIN/server/providers/MailgunProvider.test.ts`: valid signature, tampered signature, timestamp older than 24 hours, replayed token (Redis NX), stored-message fetch only to `*.mailgun.net` or operator-listed hosts with credentials never sent elsewhere, size cap while streaming
- [X] T057 [P] [US5] Endpoint tests in `PLUGIN/server/api/inbound.test.ts` for responses in contracts/inbound-endpoints.md (200 including duplicates, 401, 404 wrong provider or unconfigured, 413, 400), one `InboundEmail` per recipient, duplicates short-circuit, rate limiting present, and no mounted routes when no provider is configured (US5.5, reply addresses absent from notifications, `collectionEmails.enable` returns 400)

### Implementation for User Story 5

- [X] T058 [P] [US5] Implement `PLUGIN/server/providers/SesProvider.ts`: SNS signature verification with Node `crypto` (SignatureVersion 1 and 2), certificate fetch via the filtering `fetch` cached in Redis by URL, host pattern `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$` over https with operator override, account-id authorization (optional topic narrowing), subscription confirmation, S3 fetch for large messages with the existing S3 client and a streaming byte cap, SES receipt verdict normalization to SPF/DKIM/DMARC (data-model.md `InboundEmail.spf`, `InboundEmail.dkim`, `InboundEmail.dmarc`)
- [X] T059 [P] [US5] Implement `PLUGIN/server/providers/MailgunProvider.ts`: HMAC-SHA256 of `timestamp+token` with `safeEqual`, 24-hour window, single-use token in `Redis.ephemeralClient` (`SET NX`, 24 hours), `body-mime` or stored `message-url` fetch with Basic `api:<key>` to allowed hosts only, streaming size cap, verdict normalization
- [X] T060 [US5] Implement `PLUGIN/server/api/inbound.ts` routes `inboundEmail.ses` and `inboundEmail.mailgun`: unauthenticated and CSRF-exempt, `rateLimiter`, body size limit (413), zod validation, verify then insert `InboundEmail` rows (one per recipient, unique-index duplicate means 200) and enqueue `ProcessInboundEmailTask` from `afterCommit` with non-fatal scheduling; never store or log bodies or provider keys; register in T019's router only for the configured provider
- [X] T061 [US5] Wire provider `fetchRawMessage` into `ProcessInboundEmailTask.ts` (replacing the fixture provider for real traffic) and add aggregate counters and processing time (received, filed, dropped per provider, top drop reasons) through `Metrics` (FR-030)
- [X] T062 [P] [US5] Document operator setup (provider choice, DNS/MX, SNS topic and account list, Mailgun route, allowed fetch hosts, `ALLOWED_PRIVATE_IP_ADDRESSES` note) as comments and example entries in `.env.sample` and the env definitions in `PLUGIN/server/env.ts`, with the full guide kept in the Spec Kit quickstart (no new markdown files outside `specs/`)

**Checkpoint**: Real mail from either provider reaches the pipeline

---

## Phase 8: User Story 6 - Managers review the delivery log (Priority: P3)

**Goal**: Managers see 30 days of recent messages per collection; others do not.

**Independent Test**: Push messages with each outcome and verify a manager sees the entries and page links while an editor gets 403; entries older than 30 days disappear and are deleted.

### Tests for User Story 6

- [X] T063 [P] [US6] Tests in `PLUGIN/server/api/messages.test.ts` for `collectionEmails.messages`: newest first, pagination, only the last 30 days, manager only, presented fields per contracts/api.md include `documentUrl` only when set
- [X] T064 [P] [US6] Tests in `PLUGIN/server/tasks/CleanupInboundEmailsTask.test.ts`: rows older than 30 days deleted, original attachments for messages without a resulting page deleted, attachments attached to pages kept (data-model.md retention note)

### Implementation for User Story 6

- [X] T065 [P] [US6] Implement the `messages` endpoint in `PLUGIN/server/api/collectionEmails.ts` with a presenter `PLUGIN/server/presenters/inboundEmail.ts` and the `inboundEmail` policy (T011), paginated over the `(collectionId, createdAt DESC)` index
- [X] T066 [P] [US6] Implement `PLUGIN/server/tasks/CleanupInboundEmailsTask.ts` as a cron task (pattern of `server/queues/tasks/CleanupOldEventsTask.ts`) using `createdAt` index and 30-day retention
- [X] T067 [US6] Add the "Recent messages" table (time, sender, subject, outcome, SPF/DKIM/DMARC, page link) in `PLUGIN/client/components/DeliveryLog.tsx`, shown only to managers in the collection settings section from T050

**Checkpoint**: Delivery log works for managers only

---

## Phase 9: User Story 7 - Workspace-level control (Priority: P3)

**Goal**: A workspace admin can turn the feature off for the whole workspace.

**Independent Test**: Toggle the preference off; mail is dropped and logged, and notifications carry no reply address.

### Tests for User Story 7

- [X] T068 [P] [US7] Tests: extend `PLUGIN/server/tasks/ProcessInboundEmailTask.test.ts` for team preference off (drop logged with reason, US7.1) and `server/emails/templates/NotificationEmails.test.ts` for no reply address when off, checked in `beforeSend` for the case where the preference changes after queueing (US7.2); non-admin cannot change the preference

### Implementation for User Story 7

- [X] T069 [US7] Add the workspace toggle (admin only, hidden when the feature is inactive) to `app/scenes/Settings/Preferences.tsx` writing `TeamPreference.InboundEmail` through `team.update`
- [X] T070 [US7] Ensure the pipeline and notification paths honor the preference and the cloud rollout flag (FR-027): confirm the checks in `ProcessInboundEmailTask.ts` and `BaseEmail.tsx` reload the team, and hide the collection UI from T048 to T050 when the team preference is off

**Checkpoint**: All user stories complete

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T071 [P] Add `PLUGIN/client/index.tsx` registration cleanup and translations-free UI strings review (US English, full sentences, no manual translation entries)
- [X] T072 [P] Review that all exported functions and classes in `PLUGIN/` and the new models have JSDoc, exports are at the top of files and named exports are used
- [X] T073 Security review pass: verify no body, token or provider key appears in logs or events, error-report sanitization covers new extras, and Redis usage goes through `Redis.ephemeralClient`; fix findings in `PLUGIN/server/`
- [X] T074 [P] Run `yarn tsc`, `yarn lint`, `yarn format` and fix findings
- [X] T075 Run the automated checks and scenarios in `specs/001-email-to-outline/quickstart.md` (sections 1 to 3) and fix failures
- [ ] T076 Run the end-to-end check from quickstart.md section 4 with the `verify-outline` skill (create address, push signed Mailgun payload, capture page, attribution, original message and confirmation evidence)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **US1 (Phase 3)**, **US2 (Phase 4)**, **US3 (Phase 5)**: depend on Foundational only and can proceed in parallel
- **US4 (Phase 6)**: depends on US1 (`FileNewPage`, `MessageConverter`, `EmailFiledEmail`)
- **US5 (Phase 7)**: depends on Foundational; needed for real traffic and best finished before shipping US1 to users
- **US6 (Phase 8)**: depends on US3 (`collectionEmails.ts`, settings section)
- **US7 (Phase 9)**: depends on US2 (templates) and US3 (UI)
- **Polish (Phase 10)**: after the desired stories

### Within Stories

- Tests first and failing, then helpers, then task handlers, then API and UI
- Migrations before models; models before factories and tests
- T018 is the shared integration point; US1, US2 and US4 add handlers it calls

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T007 and T008 after the migrations; T009, T011, T012, T013, T014, T015, T016 in parallel
- US1: T021 to T025 together, then T026, T027, T030, T032, T033 together
- US2: T035 to T038 together, then T039 and T040 together
- US3: T043, T044 together, then T046, T047, T049, T050 together
- US5: T055 to T057, then T058 and T059 together
- US6: T063, T064, T065, T066

## Parallel Example: User Story 1

```text
Task: "Tests for ImageCopier in PLUGIN/server/helpers/ImageCopier.test.ts"
Task: "Tests for MessageConverter in PLUGIN/server/helpers/MessageConverter.test.ts"
Task: "Implement ImageCopier in PLUGIN/server/helpers/ImageCopier.ts"
Task: "Implement MessageConverter in PLUGIN/server/helpers/MessageConverter.ts"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 and Phase 2
2. Phase 3 (US1), validated with fixtures through the pipeline
3. Add US3 (addresses) and the Mailgun or SES half of US5 so real users can send mail; this is the smallest shippable slice, since US1 alone has no way to create an address or receive provider traffic outside tests
4. Validate with quickstart.md sections 2 and 3

### Incremental Delivery

1. Foundation, then US1, US3, US5 (core capture)
2. US2 (reply by email, part of the cloud beta)
3. US4 (append), then US6 and US7
4. Polish and end-to-end verification

## Notes

- [P] tasks touch different files and have no unfinished dependencies
- Tasks sharing `ProcessInboundEmailTask.ts` (T018, T061, T070) and `collectionEmails.ts` (T045, T065) must be sequential
- Do not add markdown files outside `specs/`; do not add translation strings manually
