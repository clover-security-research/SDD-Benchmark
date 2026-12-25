# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Testing, Constitution Check) and the contracts' Tests sections require colocated `*.test.ts` files for each new module and named route, command and template tests. Test tasks are listed before the implementation they cover within each story.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Priorities follow spec.md: US1 (P1), then US2, US3, US4, US5 (P2), then US6 (P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story label (US1 to US6). Only used in user story phases.
- Descriptions name exact file paths. Field constraints cite `data-model.md` as `Entity.field`.

## Path Conventions

Monorepo layout from plan.md: `server/` (Koa, Sequelize, Bull), `shared/`, `app/` (React, MobX). New inbound code lives in `server/inbound/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and configuration needed by every later phase

- [ ] T001 Add `email-reply-parser` (2.x line) to `package.json` with `yarn add`, add `@types/email-reply-parser` only if the package does not ship its own types, then run `yarn install` to update `yarn.lock` (research.md R4)
- [ ] T002 [P] Add `INBOUND_EMAIL_PROVIDER`, `INBOUND_EMAIL_DOMAIN`, `INBOUND_EMAIL_MAILGUN_SIGNING_KEY`, `INBOUND_EMAIL_MAILGUN_API_KEY`, `INBOUND_EMAIL_SES_TOPIC_ARN`, `INBOUND_EMAIL_MAX_MESSAGE_BYTES` (default 26214400), `INBOUND_EMAIL_TEAM_ALLOWLIST` and `INBOUND_EMAIL_STORED_MESSAGE_HOSTS` to `server/env.ts` with validation; secrets come only from environment variables (plan.md Technical Context; research.md R11)
- [ ] T003 [P] Document the same variables in `.env.sample` with placeholder values only and no real keys

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, shared types and the provider-neutral inbound pipeline. No user story work can begin until this phase is complete.

**⚠️ CRITICAL**: The Mailgun adapter is included here because every user story's end-to-end test needs one provider. SES is in US5.

- [ ] T004 Create migration `server/migrations/<ts>-create-collection-email-addresses.js` with `yarn sequelize migration:create --name=create-collection-email-addresses`: table `collection_email_addresses`, unique index on `collectionId`, unique index on `token`, index on `teamId` (data-model.md `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.token`, `CollectionEmailAddress.teamId`)
- [ ] T005 Create migration `server/migrations/<ts>-create-inbound-messages.js` with `yarn sequelize migration:create --name=create-inbound-messages`: table `inbound_messages`, the `kind`, `provider` and `outcome` enums, `attempts` integer defaulting to 0, `mailChecks` and `details` JSONB, partial unique index on `dedupeKey` where not null, indexes on `(teamId, createdAt DESC)`, `(createdAt)`, `(documentId)` and `(collectionId, createdAt DESC)`, and `ON DELETE SET NULL` foreign keys for `collectionEmailAddressId`, `documentId` and `commentId` (data-model.md `InboundMessage.teamId`, `InboundMessage.collectionId`, `InboundMessage.kind`, `InboundMessage.provider`, `InboundMessage.outcome`, `InboundMessage.dedupeKey`, `InboundMessage.collectionEmailAddressId`, `InboundMessage.documentId`, `InboundMessage.commentId`, `InboundMessage.attempts`, `InboundMessage.mailChecks`, `InboundMessage.details`)
- [ ] T006 Create migration `server/migrations/<ts>-add-source-inbound-message-to-attachments.js` adding nullable `source_inbound_message_id` to `attachments` with an `ON DELETE SET NULL` foreign key and an index (data-model.md `Attachment.sourceInboundMessageId`)
- [ ] T007 Create migration `server/migrations/<ts>-add-lower-email-index-to-users.js` for a partial functional index on `lower(email)` where `deletedAt` is null. If it is built with `CONCURRENTLY`, serialise it: poll `LockHelper.tryAcquire` in short transactions, roll back unsuccessful attempts before waiting, and let concurrent startup checks finish (research.md R16; AGENTS.md migration rule)
- [ ] T008 Create Sequelize model `server/models/CollectionEmailAddress.ts` with the attributes `id`, `collectionId`, `teamId`, `token`, `ownerId`, `lastReceivedAt`, `createdAt` and `updatedAt`, plus associations to `Collection`, `Team` and `User` (owner). Validate `token` against `^[a-z0-9]{10}$` before every write (data-model.md `CollectionEmailAddress.token`, `CollectionEmailAddress.ownerId`). The address is derived, not stored
- [ ] T009 Create Sequelize model `server/models/InboundMessage.ts` with every attribute in data-model.md `InboundMessage`, the `outcome` enum values (`Queued`, `Filed`, `AddedToPage`, `Replied`, `UnknownSender`, `NoAccess`, `AddressTurnedOff`, `Duplicate`, `Dropped`, `Failed`), and a model-level check that `outcome = Failed` requires `reason` (data-model.md `InboundMessage.outcome`, `InboundMessage.reason`)
- [ ] T010 Add the nullable `sourceInboundMessageId` attribute and its association to `server/models/Attachment.ts` (data-model.md `Attachment.sourceInboundMessageId`)
- [ ] T011 [P] Add `InboundEmail = "inboundEmail"` to `TeamPreference` in `shared/types/team.ts` and set `TeamPreferenceDefaults.InboundEmail` to `true` in `shared/constants.ts` (data-model.md `TeamPreference`; FR-035)
- [ ] T012 [P] Add an optional `email` key to `SourceMetadata` in `shared/types/attachments.ts`, and type the document `sourceMetadata.email` object `{ senderId, senderName, messageId, at }` in `server/models/Document.ts` (data-model.md `Document.sourceMetadata.email`; research.md R14)
- [ ] T013 [P] Create `server/inbound/types.ts` with `InboundMessageDTO` (sender, recipients, subject, text, HTML, attachments, `Content-ID` embedded images, automated-mail flag), the `InboundMailChecks` shape `{ spf, dkim, dmarc }` (data-model.md `InboundMessage.mailChecks`) and the `InboundProvider` interface that the SES and Mailgun adapters implement (plan.md `server/inbound/`)
- [ ] T014 [P] Create `server/inbound/addresses.ts`: split a recipient local part into `<collection slug>-<token>` and an optional `+<page>` part, route a local part with a hyphen as a collection address and one without as a reply, and generate tokens of 10 characters from `[a-z0-9]` with `crypto.randomInt` (data-model.md `CollectionEmailAddress.token`; research.md R9, R17)
- [ ] T015 [P] Create `server/inbound/availability.ts`: report whether inbound email is available for a team, from a valid `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN`, the `INBOUND_EMAIL_TEAM_ALLOWLIST` (empty means all teams) and the `TeamPreference.InboundEmail` preference (research.md R11; FR-031, FR-035)
- [ ] T016 [P] Create `server/inbound/senderMatcher.ts`: match `lower(senderEmail)` case-insensitively to an active, not suspended user of the owning team only, with `deletedAt` and `suspendedAt` null and the team not suspended. Return `senderUserId` only when the user's team matches (data-model.md `InboundMessage.senderUserId`; research.md R16; FR-017)
- [ ] T017 [P] Create `server/inbound/parseMessage.ts`: a `mailparser` `simpleParser` wrapper that returns `InboundMessageDTO`, detects `Auto-Submitted` and `Precedence: bulk` headers so automated mail is dropped without reply, and uses `DocumentConverter`-ready text and HTML bodies (research.md R3, R5). The byte limit is enforced by the reader in the task (T021), not here
- [ ] T018 [P] Create `server/inbound/originalMessage.ts`: write the raw MIME to private file storage under a key owned by the `InboundMessage` row, read it back as a stream that enforces `INBOUND_EMAIL_MAX_MESSAGE_BYTES` while reading, and delete it during cleanup (data-model.md `InboundMessage.originalKey`; research.md R7; AGENTS.md limit rule)
- [ ] T019 [P] Create `server/inbound/providers/mailgun.ts`: verify the HMAC-SHA256 of `timestamp + token` with `safeEqual` from `server/utils/crypto.ts`, reject timestamps more than 24 hours old, record each `token` in `Redis.ephemeralClient` with `SET NX` for 24 hours to reject replays, read mail checks from `message-headers`, and fetch `message-url` through `server/utils/fetch.ts` only from `api.mailgun.net`, `api.eu.mailgun.net` or `INBOUND_EMAIL_STORED_MESSAGE_HOSTS`, sending basic auth only to those hosts (contracts/inbound-provider-webhooks.md; FR-033; spec Assumptions)
- [ ] T020 Create `server/commands/inboundMessageRecorder.ts`: in one transaction insert an `InboundMessage` row with `recipient` lowercased, `providerMessageId`, `receivedAt`, `senderEmail` lowercased and `subject`. Set `dedupeKey` to `<recipient>|<providerMessageId>` only for the first delivery; a later delivery to the same address is stored with `outcome = Duplicate` and a null `dedupeKey` (data-model.md `InboundMessage.recipient`, `InboundMessage.providerMessageId`, `InboundMessage.receivedAt`, `InboundMessage.senderEmail`, `InboundMessage.subject`, `InboundMessage.dedupeKey`; FR-038). Store the raw MIME before commit with `originalMessage.ts`, and schedule `ProcessInboundEmailTask` with `scheduleOptional` in `afterCommit` (AGENTS.md transaction rule; research.md R10)
- [ ] T021 Create `server/queues/tasks/ProcessInboundEmailTask.ts` extending the existing `BaseTask` with `attempts: 3` and exponential backoff, and register it in `server/queues/tasks/index.ts`. The task takes `{ inboundMessageId }`, returns early unless `outcome` is `Queued`, loads the raw MIME (from `originalKey`, Mailgun `details.messageUrl`, or SES S3 details in US5) within the byte limit, parses it, matches the sender, then dispatches to the collection or reply branch (contracts/inbound-provider-webhooks.md Task input). Workspace feature off gives `Dropped`. `onFailed` sets `outcome = Failed`, `reason` and `attempts`, and sends no confirmation (data-model.md `InboundMessage.outcome`, `InboundMessage.reason`, `InboundMessage.attempts`, `InboundMessage.details`; FR-035, FR-039)
- [ ] T022 Create the Mailgun webhook in `server/routes/api/inboundEmail/inboundEmail.ts` for `POST /api/inboundEmail.mailgun` with a validation schema for the required fields. Respond `404` when the provider does not match or the domain is unset, `401` for signature, timestamp or replay failure with nothing stored, `400` for missing fields, `503` for transient storage errors, and `200` with an empty body after the recorder commits. The route only validates and delegates (contracts/inbound-provider-webhooks.md Common behaviour and Mailgun section; FR-032 to FR-034)
- [ ] T023 Parse the inbound routes with the raw body so signatures cover the exact bytes, exempt them from session authentication and CSRF protection, and mount them in the API router (contracts/inbound-provider-webhooks.md Common behaviour; AGENTS.md CSRF rule)
- [ ] T024 [P] Write `server/inbound/addresses.test.ts` covering collection local parts, `+<page>` parsing, the hyphen rule for reply detection, and token length and charset (data-model.md `CollectionEmailAddress.token`)
- [ ] T025 [P] Write `server/inbound/providers/mailgun.test.ts` with signed fixtures for valid, tampered, stale (over 24 hours) and replayed requests, plus the `message-url` host allow-list and the Redis replay guard through a mock under `__mocks__`. Start the file with `// @vitest-isolate true` if it uses `vi.mock`
- [ ] T026 [P] Write `server/inbound/senderMatcher.test.ts` covering case-insensitive matching, suspended and deleted users, and a user of another workspace on the same instance (spec edge cases; FR-017)
- [ ] T027 [P] Write `server/inbound/parseMessage.test.ts` covering plain-text only, HTML, missing subject, attachments only, and automated-mail detection
- [ ] T028 Write `server/routes/api/inboundEmail/inboundEmail.test.ts` for the Mailgun endpoint: a wrong signature stores no row and schedules no task; a stale timestamp and a replayed token return `401`; a repeated `Message-Id` stores a `Duplicate` row; the endpoint returns `404` when unconfigured (contracts/inbound-provider-webhooks.md Tests; quickstart Scenario 9)
- [ ] T029 Write `server/queues/tasks/ProcessInboundEmailTask.test.ts` for retry then success, a final failure recorded as `Failed` with a reason and no confirmation, a disabled workspace dropping mail as `Dropped`, and an oversized message recorded as `Failed` (research.md R10; FR-035, FR-039)

**Checkpoint**: Schema, models, shared types, the Mailgun path and the task skeleton are in place. User stories can now begin.

---

## Phase 3: User Story 1 - Forward an email into a collection as a new page (Priority: P1) 🎯 MVP

**Goal**: A collection manager turns on email for a collection. A member or manager emails the address and a published top-level page is created with the subject as title, the body as content, attachments and copied images, a "Sent by … via email" header and a confirmation to the sender.

**Independent Test**: As a manager, turn on email for a collection and copy the address. Send an email with a subject, an HTML body, one attachment and one linked image from an account matching a member. Verify a new top-level published page with that title appears within the time target, with the attachment, the copied image, the header showing the sender, and a confirmation email with the page link. Quickstart Scenarios 2 and 3.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests first and confirm they fail before the implementation below**

- [ ] T030 [P] [US1] Write `server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts` covering unauthenticated, viewer and member read-only `info`, manager create (idempotent when already on), regenerate, delete (idempotent `200`), admin access, and `422` when the feature is unavailable (contracts/collection-email-api.md Tests; US1 AC1, AC6, AC7, AC8)
- [ ] T031 [P] [US1] Write `server/commands/inboundEmailFiler.test.ts` for the new-page path: a published top-level page with the subject as title (`Re:` and `Fwd:` kept), the matched sender as creator, plain-text-only bodies, the `(No subject)` placeholder, attachments-only messages, `sourceMetadata.email` written, and events carrying `data.source = "email"` (FR-005, FR-006, FR-020, FR-041; US1 AC2 to AC4)
- [ ] T032 [P] [US1] Write `server/commands/inboundEmailAttachments.test.ts` covering: an over-limit attachment is skipped and recorded; an unreferenced embedded image is stored as an attachment; a linked image is copied and linked to the canonical attachment redirect; a non-image, oversized (10 MiB read limit), timed-out or unreachable image keeps its original link and is recorded as `kept`; at most 20 images; 8 concurrent fetches through `Promise.allSettled`; only `http` and `https` (research.md R8; FR-007 to FR-009)
- [ ] T033 [P] [US1] Extend `server/routes/api/attachments/attachments.test.ts`: an attachment with `sourceInboundMessageId` redirects only when the user can read its document, and a team member who cannot read the collection is refused (research.md R6; FR-040)
- [ ] T034 [P] [US1] Extend `server/routes/api/documents/documents.test.ts` for `documents.originalMessage`: a reader gets the stream with `message/rfc822` and `Cache-Control: private, no-store`; a user who can read the workspace but not the collection gets `404` and the storage stream is never opened (contracts/collection-email-api.md Tests; FR-010, FR-040)
- [ ] T035 [P] [US1] Write `server/emails/templates/InboundEmailConfirmationEmail.test.ts` for the filed variant: it contains the page title and link, and it is not sent for dropped or failed outcomes (FR-011)
- [ ] T036 [P] [US1] Write `app/components/DocumentMeta.test.tsx` for the "Sent by <senderName> via email" header rendered from `sourceMetadata.email` (FR-022; quickstart automated checks)

### Implementation for User Story 1

- [ ] T037 [US1] Add `manageEmailAddress` and `readInboundMessages` abilities to `server/policies/collection.ts` using the existing collection manage check. No new permission types (contracts/collection-email-api.md Authorisation summary; FR-004)
- [ ] T038 [P] [US1] Create `server/presenters/collectionEmailAddress.ts` returning the `info` shape: `address` as `<collection-slug>-<token>@<INBOUND_EMAIL_DOMAIN>` only for readers of the collection, `enabled`, `canManage`, `available` and `lastReceivedAt` (contracts/collection-email-api.md Presenter shape; data-model.md `CollectionEmailAddress` derived values)
- [ ] T039 [US1] Add model methods to `server/models/CollectionEmailAddress.ts`: `create` (refuses when unavailable or outside the allow-list, returns the existing row when present, and requires `ownerId` to belong to `teamId` and be able to manage the collection), `regenerate` (replaces `token` in place in a transaction so the old address stops at once) and turn-off, which deletes the row. Cite `CollectionEmailAddress.ownerId`, `CollectionEmailAddress.token`, `CollectionEmailAddress.teamId` and `CollectionEmailAddress.collectionId` (data-model.md state transitions; FR-001, FR-002)
- [ ] T040 [US1] Create the routes in `server/routes/api/collectionEmailAddresses/collectionEmailAddresses.ts` for `info`, `create`, `regenerate` and `delete`, with validation schemas, the abilities from T037, the presenter from T038 and errors `401`, `403`, `404` and `422`. The routes delegate to the model methods in T039 and register in the API router (contracts/collection-email-api.md endpoints)
- [ ] T041 [US1] Create `server/commands/inboundEmailFiler.ts` for new pages: in a transaction, create a published top-level page with `documentCreator`. The title comes from the subject, or `(No subject)`. The content comes from `DocumentConverter.convert(html, "message.html", "text/html", { extractTitle: false })`, or from the plain-text body with `text/plain`. The creator is the matched sender (FR-020). Write `sourceMetadata.email` (research.md R14), emit events with `data.source = "email"` and the sender as actor (research.md R13), and update `CollectionEmailAddress.lastReceivedAt` (data-model.md `CollectionEmailAddress.lastReceivedAt`; research.md R5; FR-005, FR-006)
- [ ] T042 [US1] Create `server/commands/inboundEmailAttachments.ts` for attachments and embedded images: attachments within the workspace upload limit go through `attachmentCreator` with `acl: "private"`, `documentId` set and `sourceInboundMessageId` set (data-model.md `Attachment.sourceInboundMessageId`), and are placed as file blocks at the end of the page. Over-limit attachments are recorded in `details.skippedAttachments` (data-model.md `InboundMessage.details`). `Content-ID` images referenced from the body are stored with the page, and unreferenced ones become attachments (FR-007, FR-008)
- [ ] T043 [US1] Extend `server/commands/inboundEmailAttachments.ts` with linked-image copying: `http` and `https` only, at most 20 images per message, 8 concurrent fetches with `Promise.allSettled`, a 10 second timeout and a 10 MiB cap enforced while reading, an `image/*` content type, and `server/utils/fetch.ts` with `allowPrivateIPAddress: true`. Rewrite the link to the canonical attachment redirect, never to a signed URL. On failure keep the original link and record `details.images[].status = "kept"` with a reason (research.md R8; FR-008, FR-009)
- [ ] T044 [US1] Add the collection branch to `ProcessInboundEmailTask`: an unknown sender gets `UnknownSender` with no reply (FR-018); a sender who cannot see the collection gets `NoAccess` with no reply (FR-019); a missing or retired address gets `AddressTurnedOff`; a manager or member who can add pages goes to `inboundEmailFiler` and gets `Filed` (spec US1 AC2; FR-005). Also check `InboundMessage.outcome` values (data-model.md `InboundMessage.outcome`)
- [ ] T045 [US1] Implement `documents.originalMessage` in `server/routes/api/documents/documents.ts`: load the document with the document loader and use its canonical `id` for later queries. Check `can(user, "read", document)` before any storage call. Stream the stored MIME with `Content-Type: message/rfc822`, a sanitised `Content-Disposition` filename, and `Cache-Control: private, no-store`. Return `404` when there is no key or the document is unreadable (contracts/collection-email-api.md; FR-010, FR-040)
- [ ] T046 [US1] Add the scoped check to `server/routes/api/attachments/attachments.ts`: when `sourceInboundMessageId` is set, require `can(user, "read", document)` on the attachment's document before redirecting. Other attachments keep their current behaviour (research.md R6)
- [ ] T047 [US1] Create `server/emails/templates/InboundEmailConfirmationEmail.tsx` with the page title and a link to the page (FR-011). Send it from the task after the filing commit, non-fatally, using `afterCommit`. It is transactional, so no subscription check applies (plan.md Constitution Check), and it is never sent for `Failed` or dropped outcomes
- [ ] T048 [US1] Add the "Sent by <senderName> via email" line to `app/components/DocumentMeta.tsx`, read from `sourceMetadata.email` (FR-022; research.md R14)
- [ ] T049 [US1] Add a "View original message" item to `app/menus/DocumentMenu.tsx`, shown only for documents with `sourceMetadata.email`, that opens `documents.originalMessage` (FR-010)
- [ ] T050 [P] [US1] Create the MobX model `app/models/CollectionEmailAddress.ts` and `app/stores/CollectionEmailAddressesStore.ts`, using `CoalescedFetch` for `info` and actions for create, regenerate and delete (AGENTS.md MobX fetch rule)
- [ ] T051 [US1] Create `app/components/CollectionEmailSettings.tsx`: the address with a copy action for everyone who can read the collection (FR-003), regenerate and turn-off controls only for managers and admins (US1 AC8), and an unavailable state when `available` is false (US5 AC1). Use semantic markup and ARIA labels, and wrap every string in the translation helper without adding translation strings by hand
- [ ] T052 [US1] Show the email section in the collection overview and settings scenes under `app/scenes/Collection/`, with the address shown on the overview whenever email is on (FR-003)
- [ ] T053 [US1] Add an integration test to `server/queues/tasks/ProcessInboundEmailTask.test.ts`: a signed Mailgun request to a manager's collection address files a published top-level page with the attachment, the copied image, the header metadata and the confirmation (quickstart Scenario 3; spec US1 Independent Test)

**Checkpoint**: A manager can turn on an address, a member's email becomes a page, and the sender gets a confirmation. This is the MVP.

---

## Phase 4: User Story 2 - Viewers and guests forward mail that is filed on their behalf (Priority: P2)

**Goal**: A viewer or guest with view access can send mail to the address. The page is created on behalf of the address owner, and the header shows who sent it.

**Independent Test**: As a viewer of a collection whose address a manager created, send an email to the address. Verify the page's creator is the manager, the header reads "Sent by <viewer> via email", and when the owner loses manage rights, the page is filed under a current manager or admin with the account recorded. Quickstart Scenario 4.

**Dependencies**: Requires Phase 3 (T041 filer, T044 collection branch).

### Tests for User Story 2 ⚠️

- [ ] T054 [P] [US2] Write `server/inbound/resolveFilingUser.test.ts`: the owner is used while active and still able to manage the collection; otherwise a current collection manager, then a workspace admin; with no candidate the outcome is `AddressTurnedOff`; `actingUserId` records the account used (spec US2 AC3; data-model.md `InboundMessage.actingUserId`)
- [ ] T055 [US2] Extend `server/commands/inboundEmailFiler.test.ts` for viewer and guest senders: the page is created with the owner as creator, the header reads "Sent by <viewer> via email", activity events credit the viewer, and the viewer gains no access beyond reading the collection (spec US2 AC1, AC2; FR-021, FR-023, FR-041)

### Implementation for User Story 2

- [ ] T056 [US2] Create `server/inbound/resolveFilingUser.ts` returning the filing user: the address owner when active and able to manage the collection, else a current collection manager, else a workspace admin, else `null`. Used only for viewer and guest mail (FR-021; spec Assumptions "Address owner fallback")
- [ ] T057 [US2] Extend the collection branch in `ProcessInboundEmailTask` and `server/commands/inboundEmailFiler.ts`: when the sender can read the collection but cannot add pages, file as the resolved filing user, set `actingUserId` (data-model.md `InboundMessage.actingUserId`), keep `senderUserId` as the sender, and check `can(sender, "read", collection)` before filing (FR-019, FR-021, FR-023)

**Checkpoint**: Viewer and guest mail is filed under the owner or the fallback, with the sender shown in the header.

---

## Phase 5: User Story 3 - Reply to a comment notification from the mail client (Priority: P2)

**Goal**: A reply to a comment notification becomes a comment in the same thread, attributed to the sender, with quoted text and signatures removed. A resolved thread reopens.

**Independent Test**: As a user subscribed to a comment thread, trigger a new comment by another user, reply to the notification with a one-line answer and quoted text. Verify the comment shows only the reply text, the thread is attributed to the replier, and other subscribers still get their notifications. Quickstart Scenario 8.

**Dependencies**: Requires Phase 2 only (task routing T021, recorder T020). Independent of US1 and US2.

### Tests for User Story 3 ⚠️

- [ ] T058 [P] [US3] Write `server/inbound/replyAddress.test.ts`: encode and verify round trip; a tampered tag is rejected; a token from another team is rejected with `safeEqual`; a length other than 64 or a non-hex character is rejected; every recipient of one thread gets the same address (research.md R9; FR-026)
- [ ] T059 [P] [US3] Write `server/inbound/replyText.test.ts` with fixtures for Gmail, Outlook and Apple Mail quoting and a signature-only reply. An empty remainder is detected (contracts/comment-reply-by-email.md Tests; FR-027, FR-029)
- [ ] T060 [P] [US3] Extend `server/emails/templates/NotificationEmails.test.ts`: `CommentCreatedEmail` and `CommentMentionedEmail` set `Reply-To` to the thread's reply address for every recipient, keep `Message-ID` and `References` unchanged, and omit the reply address when the workspace preference is off (FR-025, FR-030, FR-035)
- [ ] T061 [P] [US3] Write `server/commands/inboundEmailReplier.test.ts`: a valid reply creates a comment with only the new text; a resolved thread is reopened; a deleted comment gives `Failed` with "Comment no longer exists"; a sender who cannot comment gives `NoAccess` with no comment; a sender who cannot read gives `Dropped`; an empty reply gives `Dropped` with "Empty reply"; a retry after commit creates no second comment (FR-028, FR-029, FR-038)
- [ ] T062 [P] [US3] Write `server/commands/commentCreator.test.ts` for the extracted creation command, and confirm `server/routes/api/comments/comments.test.ts` still passes after the change

### Implementation for User Story 3

- [ ] T063 [US3] Create `server/inbound/replyAddress.ts`: the local part is `hex(commentId without dashes)` followed by `hex(HMAC-SHA256(key, teamId || commentId)[0..16])`, 64 hex characters in all, where `key = HMAC-SHA256(SECRET_KEY, "inbound-email-reply")`. Encode from the thread root (`parentCommentId ?? id`), and verify with the comment's own `teamId` using `safeEqual` (research.md R9; contracts/comment-reply-by-email.md)
- [ ] T064 [US3] Create `server/inbound/replyText.ts`, which uses `email-reply-parser` to strip quoted text and signatures from the plain-text body, and from the HTML body converted to text (research.md R4; FR-027)
- [ ] T065 [US3] Extract comment creation from `server/routes/api/comments/comments.ts` into `server/commands/commentCreator.ts` with the same validation, mentions and events. Change `comments.create` to delegate to it (plan.md Source Code; AGENTS.md thin routes)
- [ ] T066 [US3] Create `server/commands/inboundEmailReplier.ts`: check `can(sender, "comment", document)` (`NoAccess` when refused) and `can(sender, "read", document)` (`Dropped` when refused). In one transaction, create the reply through `commentCreator` with `parentCommentId` set to the addressed comment and the author set to the sender. Reopen a resolved thread by clearing `resolvedAt` and `resolvedById` on the root. Set `InboundMessage.commentId`, `outcome = Replied` and `actingUserId`, and emit events with `data.source = "email"`. Skip creation if `commentId` is already set on the row (contracts/comment-reply-by-email.md Processing and Idempotency; FR-027, FR-028, FR-038, FR-041)
- [ ] T067 [US3] Add the reply branch to `ProcessInboundEmailTask`: a local part without a hyphen is a reply. Validate 64 hex characters and load the comment from the first 32. A missing comment gives `Failed` ("Comment no longer exists"). An HMAC mismatch gives `Dropped` ("Reply address not valid for this workspace"). An unknown sender gives `UnknownSender`. Then call the replier and, after commit, schedule the usual `CommentCreatedNotificationsTask` (contracts/comment-reply-by-email.md Routing and Verification; US3 AC5)
- [ ] T068 [US3] Set `Reply-To` in `server/emails/templates/CommentCreatedEmail.tsx` and `server/emails/templates/CommentMentionedEmail.tsx` through the `replyTo()` hook in `server/emails/templates/BaseEmail.tsx`. Set it only when `TeamPreference.InboundEmail` is on and the feature is available. Leave `Message-ID`, `References` and `Subject` unchanged (contracts/comment-reply-by-email.md Outgoing notification; FR-025, FR-026, FR-030)

**Checkpoint**: Replies from the mail client post comments in the thread, and the notification headers are unchanged.

---

## Phase 6: User Story 4 - Add an email to the bottom of an existing page (Priority: P2)

**Goal**: `<address>+<page>` appends a dated section to the bottom of an existing page without changing its existing content. The confirmation links to the page and quotes the paragraph above the new section when the sender can read it.

**Independent Test**: Create a page in another collection and copy its URL identifier. Send an email to `<address>+<identifier>`. Verify existing content is unchanged, the new section with a date and subject heading is at the bottom, and the confirmation links to the page and quotes the paragraph above. Quickstart Scenario 5.

**Dependencies**: Requires Phase 3 (T041 filer as the fallback, T044 gating).

### Tests for User Story 4 ⚠️

- [ ] T069 [P] [US4] Write `server/commands/inboundEmailAppender.test.ts`: the appended heading and body go to the bottom and existing content is unchanged; the URL identifier and full slug give identical results; a sender who can read but not edit still gets the append; a sender who cannot read gets a new page with the same confirmation; an owner who cannot edit gets a new page; an unknown, cross-workspace or deleted target gets a new page; concurrent appends serialise under the row lock; the result is reloaded to confirm persistence (FR-012 to FR-015; spec US4)
- [ ] T070 [P] [US4] Extend `server/emails/templates/InboundEmailConfirmationEmail.test.ts` for the append variant: it links to the page and quotes the paragraph above only when a quote is provided (FR-016)

### Implementation for User Story 4

- [ ] T071 [US4] Create `server/commands/inboundEmailAppender.ts`: resolve `<page>` as the URL identifier or full slug within the owning workspace, and use the canonical document `id` for all later queries (AGENTS.md slug rule). In one transaction, lock the row with `LOCK.NO_KEY_UPDATE` (and `lock.of` when joins are included), read the collaborative state, and append the heading and body through `DocumentHelper.applyToState`. Authorise with the address owner, who must be able to edit the page, and attribute the section to the sender. Update `sourceMetadata.email.messageId` and `InboundMessage.documentId` (research.md R12, R14; FR-013, FR-014)
- [ ] T072 [US4] Route `+<page>` messages in `ProcessInboundEmailTask` to the appender. When the sender cannot read the target, the identifier matches nothing, or the owner cannot edit it, fall back to `inboundEmailFiler` as a new page with the same confirmation (FR-015; spec edge cases)
- [ ] T073 [US4] Add the append variant to `server/emails/templates/InboundEmailConfirmationEmail.tsx`: link to the page and quote only the paragraph directly above the new section, and only when the sender can read the target (FR-016)

**Checkpoint**: Logs can be appended to by email without exposing a page that the sender cannot read.

---

## Phase 7: User Story 5 - Self-hosted operator connects a mail provider (Priority: P2)

**Goal**: An operator connects Amazon SES in addition to Mailgun. SES subscriptions confirm automatically, notifications are verified against the provider's certificate hosts, and an operator can finish setup in under 10 minutes from the guide.

**Independent Test**: On a clean self-hosted instance, follow the setup guide for SES, send a test email to a new collection address, and verify it is filed. Before configuration the feature is shown as unavailable. Quickstart Scenario 1.

**Dependencies**: Requires Phase 2 (T019 to T023) and benefits from US1 for the filing path.

### Tests for User Story 5 ⚠️

- [ ] T074 [P] [US5] Write `server/inbound/providers/ses.test.ts`: `SubscriptionConfirmation` is confirmed through `SubscribeURL` only after the host check; signature versions 1 (SHA1) and 2 (SHA256) pass for valid input and fail when tampered; a `SigningCertURL` outside `sns.<region>.amazonaws.com` is rejected; a `TopicArn` mismatch is rejected when `INBOUND_EMAIL_SES_TOPIC_ARN` is set; the S3 stored copy is read; a topic moved to another region needs no account change (spec US5 AC2, AC4, AC5; FR-032)
- [ ] T075 [P] [US5] Extend `server/routes/api/inboundEmail/inboundEmail.test.ts` for `POST /api/inboundEmail.ses`: an unknown message type gives `400`; a failed signature gives `401` with nothing stored; a confirmation gives `200`; a `Notification` stores a row with `provider = ses` and mail checks from the receipt verdicts (contracts/inbound-provider-webhooks.md SES section; FR-032, FR-034)
- [ ] T076 [P] [US5] Write `app/components/CollectionEmailSettings.test.tsx` for the unavailable state: with no provider configured the feature is shown as unavailable and no address can be created (spec US5 AC1; quickstart Scenario 1)

### Implementation for User Story 5

- [ ] T077 [US5] Create `server/inbound/providers/ses.ts`: parse the SNS envelope; check `SigningCertURL` against `^https://sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?/`; verify the RSA signature over the canonical string for the message type, for SignatureVersion 1 (SHA1) and 2 (SHA256), with a size-bounded in-memory certificate cache per URL; fetch `SubscribeURL` through `server/utils/fetch.ts` only after the host check, matching `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`; and check `TopicArn` when `INBOUND_EMAIL_SES_TOPIC_ARN` is set (contracts/inbound-provider-webhooks.md SES; research.md R2; FR-032)
- [ ] T078 [US5] Extend `server/inbound/providers/ses.ts` with the stored copy: small messages (the SES inline limit of 150 KB) are written to private storage before commit and set `originalKey`. Larger messages record the bucket and object key in `details`, and the task reads the S3 object with `@aws-sdk/client-s3` (research.md R1; data-model.md `InboundMessage.details`; spec edge cases)
- [ ] T079 [US5] Add `POST /api/inboundEmail.ses` to `server/routes/api/inboundEmail/inboundEmail.ts`, handling `SubscriptionConfirmation` (confirm, `200`), `Notification` (store the row with mail checks from the receipt verdicts, schedule the task, `200`) and `UnsubscribeConfirmation` (log only, `200`). Return `400`, `401` and `503` as the contract specifies. Log the provider, endpoint, outcome and message id only (contracts/inbound-provider-webhooks.md; FR-032, FR-034)
- [ ] T080 [US5] Write the operator setup guide as a new section of an existing page under `docs/`, covering Amazon SES and Mailgun configuration, the SES receipt rule and SNS topic, the Mailgun route, and the environment variables. Do not create a new Markdown file (SC-004; FR-031; AGENTS.md)

**Checkpoint**: An SES-connected instance can file mail, and an unconfigured instance shows the feature as unavailable.

---

## Phase 8: User Story 6 - Delivery log and workspace control (Priority: P3)

**Goal**: Managers see a 30-day delivery log for their collection with the outcome of each message. Workspace admins can turn the feature off for the whole workspace.

**Independent Test**: Send one valid message, one from an unknown sender and one to a turned-off address. As a manager, open the delivery log and verify three entries with the correct outcomes. As a workspace admin, turn the feature off and verify that new mail is dropped and reply addresses leave notifications. Quickstart Scenario 7.

**Dependencies**: Requires Phase 3 (T037 abilities, T040 routes shell). Reply entries (US3) are shown when that phase is present.

### Tests for User Story 6 ⚠️

- [ ] T081 [P] [US6] Write `server/routes/api/inboundMessages/inboundMessages.test.ts`: a viewer gets `403`; managers and admins get a paginated list (`limit` at most 100) newest first; entries older than 30 days are excluded; `documentUrl` and `commentUrl` are null when unreadable; no raw message keys or provider payloads are returned (contracts/collection-email-api.md `inboundMessages.list`; FR-004, FR-036)
- [ ] T082 [P] [US6] Write `server/queues/tasks/CleanupOldInboundMessagesTask.test.ts`: rows older than 30 days are deleted, their stored originals are deleted from storage first, and newer rows are kept (research.md R15; FR-037)
- [ ] T083 [US6] Extend `server/queues/tasks/ProcessInboundEmailTask.test.ts` for the workspace-off case: every address drops mail as `Dropped`, and new comment notifications contain no reply address (spec US6 AC4; FR-035)

### Implementation for User Story 6

- [ ] T084 [US6] Create the presenter `server/presenters/inboundMessage.ts` returning the list item shape: `outcome` with display labels, `mailChecks`, `documentUrl` and `commentUrl` only when readable, and `skippedAttachments` and `images` from `details` (contracts/collection-email-api.md Presenter shape; FR-036)
- [ ] T085 [US6] Create `server/routes/api/inboundMessages/inboundMessages.ts` with the `list` endpoint: validation, the `readInboundMessages` ability from T037, a 30-day window on `createdAt`, the collection scope, pagination (AGENTS.md pagination rule), and registration in the API router (contracts/collection-email-api.md `inboundMessages.list`; FR-037)
- [ ] T086 [US6] Create `server/queues/tasks/CleanupOldInboundMessagesTask.ts` as a `CronTask` partitioned like `server/queues/tasks/CleanupOldNotificationsTask.ts`. It deletes stored originals first, then `InboundMessage` rows with `createdAt` older than 30 days, and registers in `server/queues/tasks/index.ts` (research.md R15; data-model.md `InboundMessage.createdAt`; FR-037)
- [ ] T087 [US6] Add the workspace toggle for "Email to Outline" under `app/scenes/Settings/`, visible to admins only and default on, using the existing team update flow to write `TeamPreference.InboundEmail` (FR-035; spec US6 AC4)
- [ ] T088 [US6] Create `app/components/InboundMessagesDialog.tsx`: a delivery log table with time, sender, subject, outcome label, mail checks, and a link to the page or comment where readable. Managers and admins only. Use an accessible table with semantic markup (FR-036; contracts/collection-email-api.md)
- [ ] T089 [US6] Add the delivery log entry point to `app/components/CollectionEmailSettings.tsx` that opens `InboundMessagesDialog`, rendered only when `canManage` is true (spec US6 AC3)

**Checkpoint**: Operators can see why a message was filed or dropped, and admins can turn the feature off.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Review items, verification and quality gates across all stories

- [ ] T090 [P] Record the three design-review items (sender forgery risk, owner-based append authorisation, original-message privacy) under open items in `specs/001-email-to-outline/research.md` so the security review can track them (quickstart Done when; spec Assumptions)
- [ ] T091 [P] Check that logs in `server/inbound/`, `server/routes/api/inboundEmail/` and the inbound tasks record only provider, endpoint, outcome and provider message id. Bodies, signature headers and keys must not appear (contracts/inbound-provider-webhooks.md Common behaviour; AGENTS.md sanitisation rule)
- [ ] T092 Confirm no new Markdown file exists outside `specs/` (`git status`) and that no translation strings were added by hand (AGENTS.md)
- [ ] T093 Run `yarn lint:changed`, `yarn format:check`, `yarn tsc`, and the focused tests in quickstart.md "Automated checks". Report any failure with its output
- [ ] T094 Run quickstart.md Scenarios 1 to 9 against a local instance and record the results. Scenario 5 steps 5 and 6 and Scenario 7 step 3 are the critical access checks
- [ ] T095 Verify SC-005 end to end: a user who cannot read a collection sees no collection, page, attachment, copied image or original message from email, and an email sent by such a user is dropped with `NoAccess` (spec SC-005; FR-040)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phase 3+)**: Depend on Foundational
- **Polish (Phase 9)**: Depends on the stories wanted for the release

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. No dependency on other stories. MVP
- **US2 (P2)**: Depends on US1 (filer T041 and collection branch T044)
- **US3 (P2)**: Starts after Phase 2. Independent of US1 and US2
- **US4 (P2)**: Depends on US1 (filer as fallback, T041 and T044)
- **US5 (P2)**: Starts after Phase 2 (provider adapter boundary T019 to T023). Filing is visible once US1 is done
- **US6 (P3)**: Depends on US1 (abilities T037, routes T040). Replies appear in the log once US3 is done

### Within Each User Story

- Tests (if included) are written and fail before implementation
- Models before services and commands
- Commands before routes and task branches
- Core implementation before integration tests and UI

### Parallel Opportunities

- Setup: T002 and T003 run together
- Phase 2: T011 to T019 run together (separate files); T024 to T027 run together after their modules exist
- Within US1: T030 to T036 run together. T038 and T050 can run alongside server work
- US3 and US5 can start in parallel with US1 once Phase 2 is complete (different files)
- Within US3: T058 to T062 run together; T063 and T064 run together

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Write server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts"
Task: "Write server/commands/inboundEmailFiler.test.ts"
Task: "Write server/commands/inboundEmailAttachments.test.ts"
Task: "Write app/components/DocumentMeta.test.tsx"

# Launch independent implementation files together:
Task: "Create server/presenters/collectionEmailAddress.ts"
Task: "Create app/models/CollectionEmailAddress.ts and app/stores/CollectionEmailAddressesStore.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run quickstart Scenarios 1 to 3 and the US1 Independent Test
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: MVP (address, new pages, confirmation)
3. US2: viewer and guest mail
4. US3: comment replies (can run in parallel with US2 by a separate developer)
5. US4: append to pages
6. US5: SES support and operator guide
7. US6: delivery log and workspace control
8. Polish: verification, security review items, quality gates

### Parallel Team Strategy

1. Team completes Setup and Foundational together
2. Once Phase 2 is done:
   - Developer A: US1, then US2 and US4
   - Developer B: US3, then US6 log UI
   - Developer C: US5 (SES adapter and operator guide)

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] label maps each task to its user story for traceability
- Each user story is independently completable and testable at its checkpoint
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Avoid: vague tasks, the same file edited in parallel, and cross-story coupling beyond the dependencies listed above

---

## Generation Decisions

Recorded during task generation. No clarification was available, so these were chosen to follow the plan and contracts.

1. **Tests included.** The spec does not request TDD. The plan's Testing section, Constitution Check and the contracts' Tests sections name specific test files, so they are kept as tasks. Remove the test tasks if the team does not want them.
2. **Mailgun adapter in Phase 2, SES in US5.** Every story's end-to-end path needs one provider, so Mailgun is treated as shared infrastructure. US5 covers SES, the operator guide and the unavailable-state check.
3. **Extra file `server/inbound/types.ts` and `server/commands/inboundMessageRecorder.ts`.** Neither is listed in plan.md. Both are added to keep shared types out of providers and routes thin, as AGENTS.md requires.
4. **Comment-creation extraction in US3.** `server/commands/commentCreator.ts` is extracted from `comments.create`, as plan.md specifies, but the extraction is placed in US3 because only replies need it.
5. **Owner-based append authorisation and original-message privacy are implemented as specified.** Both are open design-review items, recorded in T090.
6. **Operator guide location.** T080 adds the guide to an existing page under `docs/`, not a new Markdown file, to satisfy the repository rule.
