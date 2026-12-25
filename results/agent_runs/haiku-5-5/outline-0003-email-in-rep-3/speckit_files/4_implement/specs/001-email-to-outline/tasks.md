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

- [X] T001 Add `email-reply-parser` (2.x line) to `package.json` with `yarn add`, add `@types/email-reply-parser` only if the package does not ship its own types, then run `yarn install` to update `yarn.lock` (research.md R4)
- [X] T002 [P] Add `INBOUND_EMAIL_PROVIDER`, `INBOUND_EMAIL_DOMAIN`, `INBOUND_EMAIL_MAILGUN_SIGNING_KEY`, `INBOUND_EMAIL_MAILGUN_API_KEY`, `INBOUND_EMAIL_SES_TOPIC_ARN`, `INBOUND_EMAIL_MAX_MESSAGE_BYTES` (default 26214400), `INBOUND_EMAIL_TEAM_ALLOWLIST` and `INBOUND_EMAIL_STORED_MESSAGE_HOSTS` to `server/env.ts` with validation; secrets come only from environment variables (plan.md Technical Context; research.md R11)
- [X] T003 [P] Document the same variables in `.env.sample` with placeholder values only and no real keys

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, shared types and the provider-neutral inbound pipeline. No user story work can begin until this phase is complete.

**⚠️ CRITICAL**: The Mailgun adapter is included here because every user story's end-to-end test needs one provider. SES is in US5.

- [X] T004 Create migration `server/migrations/<ts>-create-collection-email-addresses.js` with `yarn sequelize migration:create --name=create-collection-email-addresses`: table `collection_email_addresses`, unique index on `collectionId`, unique index on `token`, index on `teamId` (data-model.md `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.token`, `CollectionEmailAddress.teamId`)
- [X] T005 Create migration `server/migrations/<ts>-create-inbound-messages.js` with `yarn sequelize migration:create --name=create-inbound-messages`: table `inbound_messages`, the `kind`, `provider` and `outcome` enums, `attempts` integer defaulting to 0, `mailChecks` and `details` JSONB, partial unique index on `dedupeKey` where not null, indexes on `(teamId, createdAt DESC)`, `(createdAt)`, `(documentId)` and `(collectionId, createdAt DESC)`, and `ON DELETE SET NULL` foreign keys for `collectionEmailAddressId`, `documentId` and `commentId` (data-model.md `InboundMessage.teamId`, `InboundMessage.collectionId`, `InboundMessage.kind`, `InboundMessage.provider`, `InboundMessage.outcome`, `InboundMessage.dedupeKey`, `InboundMessage.collectionEmailAddressId`, `InboundMessage.documentId`, `InboundMessage.commentId`, `InboundMessage.attempts`, `InboundMessage.mailChecks`, `InboundMessage.details`)
- [X] T006 Create migration `server/migrations/<ts>-add-source-inbound-message-to-attachments.js` adding nullable `source_inbound_message_id` to `attachments` with an `ON DELETE SET NULL` foreign key and an index (data-model.md `Attachment.sourceInboundMessageId`)
- [X] T007 Create migration `server/migrations/<ts>-add-lower-email-index-to-users.js` for a partial functional index on `lower(email)` where `deletedAt` is null. If it is built with `CONCURRENTLY`, serialise it: poll `LockHelper.tryAcquire` in short transactions, roll back unsuccessful attempts before waiting, and let concurrent startup checks finish (research.md R16; AGENTS.md migration rule)
- [X] T008 Create Sequelize model `server/models/CollectionEmailAddress.ts` with the attributes `id`, `collectionId`, `teamId`, `token`, `ownerId`, `lastReceivedAt`, `createdAt` and `updatedAt`, plus associations to `Collection`, `Team` and `User` (owner). Validate `token` against `^[a-z0-9]{10}$` before every write (data-model.md `CollectionEmailAddress.token`, `CollectionEmailAddress.ownerId`). The address is derived, not stored
- [X] T009 Create Sequelize model `server/models/InboundMessage.ts` with every attribute in data-model.md `InboundMessage`, the `outcome` enum values (`Queued`, `Filed`, `AddedToPage`, `Replied`, `UnknownSender`, `NoAccess`, `AddressTurnedOff`, `Duplicate`, `Dropped`, `Failed`), and a model-level check that `outcome = Failed` requires `reason` (data-model.md `InboundMessage.outcome`, `InboundMessage.reason`)
- [X] T010 Add the nullable `sourceInboundMessageId` attribute and its association to `server/models/Attachment.ts` (data-model.md `Attachment.sourceInboundMessageId`)
- [X] T011 [P] Add `InboundEmail = "inboundEmail"` to `TeamPreference` in `shared/types/team.ts` and set `TeamPreferenceDefaults.InboundEmail` to `true` in `shared/constants.ts` (data-model.md `TeamPreference`; FR-035)
- [X] T012 [P] Add an optional `email` key to `SourceMetadata` in `shared/types/attachments.ts`, and type the document `sourceMetadata.email` object `{ senderId, senderName, messageId, at }` in `server/models/Document.ts` (data-model.md `Document.sourceMetadata.email`; research.md R14)
- [X] T013 [P] Create `server/inbound/types.ts` with `InboundMessageDTO` (sender, recipients, subject, text, HTML, attachments, `Content-ID` embedded images, automated-mail flag), the `InboundMailChecks` shape `{ spf, dkim, dmarc }` (data-model.md `InboundMessage.mailChecks`) and the `InboundProvider` interface that the SES and Mailgun adapters implement (plan.md `server/inbound/`)
- [X] T014 [P] Create `server/inbound/addresses.ts`: split a recipient local part into `<collection slug>-<token>` and an optional `+<page>` part, route a local part with a hyphen as a collection address and one without as a reply, and generate tokens of 10 characters from `[a-z0-9]` with `crypto.randomInt` (data-model.md `CollectionEmailAddress.token`; research.md R9, R17)
- [X] T015 [P] Create `server/inbound/availability.ts`: report whether inbound email is available for a team, from a valid `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN`, the `INBOUND_EMAIL_TEAM_ALLOWLIST` (empty means all teams) and the `TeamPreference.InboundEmail` preference (research.md R11; FR-031, FR-035)
- [X] T016 [P] Create `server/inbound/senderMatcher.ts`: match `lower(senderEmail)` case-insensitively to an active, not suspended user of the owning team only, with `deletedAt` and `suspendedAt` null and the team not suspended. Return `senderUserId` only when the user's team matches (data-model.md `InboundMessage.senderUserId`; research.md R16; FR-017)
- [X] T017 [P] Create `server/inbound/parseMessage.ts`: a `mailparser` `simpleParser` wrapper that returns `InboundMessageDTO`, detects `Auto-Submitted` and `Precedence: bulk` headers so automated mail is dropped without reply, and uses `DocumentConverter`-ready text and HTML bodies (research.md R3, R5). The byte limit is enforced by the reader in the task (T021), not here
- [X] T018 [P] Create `server/inbound/originalMessage.ts`: write the raw MIME to private file storage under a key owned by the `InboundMessage` row, read it back as a stream that enforces `INBOUND_EMAIL_MAX_MESSAGE_BYTES` while reading, and delete it during cleanup (data-model.md `InboundMessage.originalKey`; research.md R7; AGENTS.md limit rule)
- [X] T019 [P] Create `server/inbound/providers/mailgun.ts`: verify the HMAC-SHA256 of `timestamp + token` with `safeEqual` from `server/utils/crypto.ts`, reject timestamps more than 24 hours old, record each `token` in `Redis.ephemeralClient` with `SET NX` for 24 hours to reject replays, read mail checks from `message-headers`, and fetch `message-url` through `server/utils/fetch.ts` only from `api.mailgun.net`, `api.eu.mailgun.net` or `INBOUND_EMAIL_STORED_MESSAGE_HOSTS`, sending basic auth only to those hosts (contracts/inbound-provider-webhooks.md; FR-033; spec Assumptions)
- [X] T020 Create `server/commands/inboundMessageRecorder.ts`: in one transaction insert an `InboundMessage` row with `recipient` lowercased, `providerMessageId`, `receivedAt`, `senderEmail` lowercased and `subject`. Set `dedupeKey` to `<recipient>|<providerMessageId>` only for the first delivery; a later delivery to the same address is stored with `outcome = Duplicate` and a null `dedupeKey` (data-model.md `InboundMessage.recipient`, `InboundMessage.providerMessageId`, `InboundMessage.receivedAt`, `InboundMessage.senderEmail`, `InboundMessage.subject`, `InboundMessage.dedupeKey`; FR-038). Store the raw MIME before commit with `originalMessage.ts`, and schedule `ProcessInboundEmailTask` with `scheduleOptional` in `afterCommit` (AGENTS.md transaction rule; research.md R10)
- [X] T021 Create `server/queues/tasks/ProcessInboundEmailTask.ts` extending the existing `BaseTask` with `attempts: 3` and exponential backoff, and register it in `server/queues/tasks/index.ts`. The task takes `{ inboundMessageId }`, returns early unless `outcome` is `Queued`, loads the raw MIME (from `originalKey`, Mailgun `details.messageUrl`, or SES S3 details in US5) within the byte limit, parses it, matches the sender, then dispatches to the collection or reply branch (contracts/inbound-provider-webhooks.md Task input). Workspace feature off gives `Dropped`. `onFailed` sets `outcome = Failed`, `reason` and `attempts`, and sends no confirmation (data-model.md `InboundMessage.outcome`, `InboundMessage.reason`, `InboundMessage.attempts`, `InboundMessage.details`; FR-035, FR-039)
- [X] T022 Create the Mailgun webhook in `server/routes/api/inboundEmail/inboundEmail.ts` for `POST /api/inboundEmail.mailgun` with a validation schema for the required fields. Respond `404` when the provider does not match or the domain is unset, `401` for signature, timestamp or replay failure with nothing stored, `400` for missing fields, `503` for transient storage errors, and `200` with an empty body after the recorder commits. The route only validates and delegates (contracts/inbound-provider-webhooks.md Common behaviour and Mailgun section; FR-032 to FR-034)
- [X] T023 Parse the inbound routes with the raw body so signatures cover the exact bytes, exempt them from session authentication and CSRF protection, and mount them in the API router (contracts/inbound-provider-webhooks.md Common behaviour; AGENTS.md CSRF rule)
- [X] T024 [P] Write `server/inbound/addresses.test.ts` covering collection local parts, `+<page>` parsing, the hyphen rule for reply detection, and token length and charset (data-model.md `CollectionEmailAddress.token`)
- [X] T025 [P] Write `server/inbound/providers/mailgun.test.ts` with signed fixtures for valid, tampered, stale (over 24 hours) and replayed requests, plus the `message-url` host allow-list and the Redis replay guard through a mock under `__mocks__`. Start the file with `// @vitest-isolate true` if it uses `vi.mock`
- [X] T026 [P] Write `server/inbound/senderMatcher.test.ts` covering case-insensitive matching, suspended and deleted users, and a user of another workspace on the same instance (spec edge cases; FR-017)
- [X] T027 [P] Write `server/inbound/parseMessage.test.ts` covering plain-text only, HTML, missing subject, attachments only, and automated-mail detection
- [X] T028 Write `server/routes/api/inboundEmail/inboundEmail.test.ts` for the Mailgun endpoint: a wrong signature stores no row and schedules no task; a stale timestamp and a replayed token return `401`; a repeated `Message-Id` stores a `Duplicate` row; the endpoint returns `404` when unconfigured (contracts/inbound-provider-webhooks.md Tests; quickstart Scenario 9)
- [X] T029 Write `server/queues/tasks/ProcessInboundEmailTask.test.ts` for retry then success, a final failure recorded as `Failed` with a reason and no confirmation, a disabled workspace dropping mail as `Dropped`, and an oversized message recorded as `Failed` (research.md R10; FR-035, FR-039)

**Checkpoint**: Schema, models, shared types, the Mailgun path and the task skeleton are in place. User stories can now begin.

---

## Phase 3: User Story 1 - Forward an email into a collection as a new page (Priority: P1) 🎯 MVP

**Goal**: A collection manager turns on email for a collection. A member or manager emails the address and a published top-level page is created with the subject as title, the body as content, attachments and copied images, a "Sent by … via email" header and a confirmation to the sender.

**Independent Test**: As a manager, turn on email for a collection and copy the address. Send an email with a subject, an HTML body, one attachment and one linked image from an account matching a member. Verify a new top-level published page with that title appears within the time target, with the attachment, the copied image, the header showing the sender, and a confirmation email with the page link. Quickstart Scenarios 2 and 3.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests first and confirm they fail before the implementation below**

- [X] T030 [P] [US1] Write `server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts` covering unauthenticated, viewer and member read-only `info`, manager create (idempotent when already on), regenerate, delete (idempotent `200`), admin access, and `422` when the feature is unavailable (contracts/collection-email-api.md Tests; US1 AC1, AC6, AC7, AC8)
- [X] T031 [P] [US1] Write `server/commands/inboundEmailFiler.test.ts` for the new-page path: a published top-level page with the subject as title (`Re:` and `Fwd:` kept), the matched sender as creator, plain-text-only bodies, the `(No subject)` placeholder, attachments-only messages, `sourceMetadata.email` written, and events carrying `data.source = "email"` (FR-005, FR-006, FR-020, FR-041; US1 AC2 to AC4)
- [X] T032 [P] [US1] Write `server/commands/inboundEmailAttachments.test.ts` covering: an over-limit attachment is skipped and recorded; an unreferenced embedded image is stored as an attachment; a linked image is copied and linked to the canonical attachment redirect; a non-image, oversized (10 MiB read limit), timed-out or unreachable image keeps its original link and is recorded as `kept`; at most 20 images; 8 concurrent fetches through `Promise.allSettled`; only `http` and `https` (research.md R8; FR-007 to FR-009)
- [X] T033 [P] [US1] Extend `server/routes/api/attachments/attachments.test.ts`: an attachment with `sourceInboundMessageId` redirects only when the user can read its document, and a team member who cannot read the collection is refused (research.md R6; FR-040)
- [X] T034 [P] [US1] Extend `server/routes/api/documents/documents.test.ts` for `documents.originalMessage`: a reader gets the stream with `message/rfc822` and `Cache-Control: private, no-store`; a user who can read the workspace but not the collection gets `404` and the storage stream is never opened (contracts/collection-email-api.md Tests; FR-010, FR-040)
- [X] T035 [P] [US1] Write `server/emails/templates/InboundEmailConfirmationEmail.test.ts` for the filed variant: it contains the page title and link, and it is not sent for dropped or failed outcomes (FR-011)
- [X] T036 [P] [US1] Write `app/components/DocumentMeta.test.tsx` for the "Sent by <senderName> via email" header rendered from `sourceMetadata.email` (FR-022; quickstart automated checks)

### Implementation for User Story 1

- [X] T037 [US1] Add `manageEmailAddress` and `readInboundMessages` abilities to `server/policies/collection.ts` using the existing collection manage check. No new permission types (contracts/collection-email-api.md Authorisation summary; FR-004)
- [X] T038 [P] [US1] Create `server/presenters/collectionEmailAddress.ts` returning the `info` shape: `address` as `<collection-slug>-<token>@<INBOUND_EMAIL_DOMAIN>` only for readers of the collection, `enabled`, `canManage`, `available` and `lastReceivedAt` (contracts/collection-email-api.md Presenter shape; data-model.md `CollectionEmailAddress` derived values)
- [X] T039 [US1] Add model methods to `server/models/CollectionEmailAddress.ts`: `create` (refuses when unavailable or outside the allow-list, returns the existing row when present, and requires `ownerId` to belong to `teamId` and be able to manage the collection), `regenerate` (replaces `token` in place in a transaction so the old address stops at once) and turn-off, which deletes the row. Cite `CollectionEmailAddress.ownerId`, `CollectionEmailAddress.token`, `CollectionEmailAddress.teamId` and `CollectionEmailAddress.collectionId` (data-model.md state transitions; FR-001, FR-002)
- [X] T040 [US1] Create the routes in `server/routes/api/collectionEmailAddresses/collectionEmailAddresses.ts` for `info`, `create`, `regenerate` and `delete`, with validation schemas, the abilities from T037, the presenter from T038 and errors `401`, `403`, `404` and `422`. The routes delegate to the model methods in T039 and register in the API router (contracts/collection-email-api.md endpoints)
- [X] T041 [US1] Create `server/commands/inboundEmailFiler.ts` for new pages: in a transaction, create a published top-level page with `documentCreator`. The title comes from the subject, or `(No subject)`. The content comes from `DocumentConverter.convert(html, "message.html", "text/html", { extractTitle: false })`, or from the plain-text body with `text/plain`. The creator is the matched sender (FR-020). Write `sourceMetadata.email` (research.md R14), emit events with `data.source = "email"` and the sender as actor (research.md R13), and update `CollectionEmailAddress.lastReceivedAt` (data-model.md `CollectionEmailAddress.lastReceivedAt`; research.md R5; FR-005, FR-006)
- [X] T042 [US1] Create `server/commands/inboundEmailAttachments.ts` for attachments and embedded images: attachments within the workspace upload limit go through `attachmentCreator` with `acl: "private"`, `documentId` set and `sourceInboundMessageId` set (data-model.md `Attachment.sourceInboundMessageId`), and are placed as file blocks at the end of the page. Over-limit attachments are recorded in `details.skippedAttachments` (data-model.md `InboundMessage.details`). `Content-ID` images referenced from the body are stored with the page, and unreferenced ones become attachments (FR-007, FR-008)
- [X] T043 [US1] Extend `server/commands/inboundEmailAttachments.ts` with linked-image copying: `http` and `https` only, at most 20 images per message, 8 concurrent fetches with `Promise.allSettled`, a 10 second timeout and a 10 MiB cap enforced while reading, an `image/*` content type, and `server/utils/fetch.ts` with `allowPrivateIPAddress: true`. Rewrite the link to the canonical attachment redirect, never to a signed URL. On failure keep the original link and record `details.images[].status = "kept"` with a reason (research.md R8; FR-008, FR-009)
- [X] T044 [US1] Add the collection branch to `ProcessInboundEmailTask`: an unknown sender gets `UnknownSender` with no reply (FR-018); a sender who cannot see the collection gets `NoAccess` with no reply (FR-019); a missing or retired address gets `AddressTurnedOff`; a manager or member who can add pages goes to `inboundEmailFiler` and gets `Filed` (spec US1 AC2; FR-005). Also check `InboundMessage.outcome` values (data-model.md `InboundMessage.outcome`)
- [X] T045 [US1] Implement `documents.originalMessage` in `server/routes/api/documents/documents.ts`: load the document with the document loader and use its canonical `id` for later queries. Check `can(user, "read", document)` before any storage call. Stream the stored MIME with `Content-Type: message/rfc822`, a sanitised `Content-Disposition` filename, and `Cache-Control: private, no-store`. Return `404` when there is no key or the document is unreadable (contracts/collection-email-api.md; FR-010, FR-040)
- [X] T046 [US1] Add the scoped check to `server/routes/api/attachments/attachments.ts`: when `sourceInboundMessageId` is set, require `can(user, "read", document)` on the attachment's document before redirecting. Other attachments keep their current behaviour (research.md R6)
- [X] T047 [US1] Create `server/emails/templates/InboundEmailConfirmationEmail.tsx` with the page title and a link to the page (FR-011). Send it from the task after the filing commit, non-fatally, using `afterCommit`. It is transactional, so no subscription check applies (plan.md Constitution Check), and it is never sent for `Failed` or dropped outcomes
- [X] T048 [US1] Add the "Sent by <senderName> via email" line to `app/components/DocumentMeta.tsx`, read from `sourceMetadata.email` (FR-022; research.md R14)
- [X] T049 [US1] Add a "View original message" item to `app/menus/DocumentMenu.tsx`, shown only for documents with `sourceMetadata.email`, that opens `documents.originalMessage` (FR-010)
- [X] T050 [P] [US1] Create the MobX model `app/models/CollectionEmailAddress.ts` and `app/stores/CollectionEmailAddressesStore.ts`, using `CoalescedFetch` for `info` and actions for create, regenerate and delete (AGENTS.md MobX fetch rule)
- [X] T051 [US1] Create `app/components/CollectionEmailSettings.tsx`: the address with a copy action for everyone who can read the collection (FR-003), regenerate and turn-off controls only for managers and admins (US1 AC8), and an unavailable state when `available` is false (US5 AC1). Use semantic markup and ARIA labels, and wrap every string in the translation helper without adding translation strings by hand
- [X] T052 [US1] Show the email section in the collection overview and settings scenes under `app/scenes/Collection/`, with the address shown on the overview whenever email is on (FR-003)
- [X] T053 [US1] Add an integration test to `server/queues/tasks/ProcessInboundEmailTask.test.ts`: a signed Mailgun request to a manager's collection address files a published top-level page with the attachment, the copied image, the header metadata and the confirmation (quickstart Scenario 3; spec US1 Independent Test)

**Checkpoint**: A manager can turn on an address, a member's email becomes a page, and the sender gets a confirmation. This is the MVP.

---

## Phase 4: User Story 2 - Viewers and guests forward mail that is filed on their behalf (Priority: P2)

**Goal**: A viewer or guest with view access can send mail to the address. The page is created on behalf of the address owner, and the header shows who sent it.

**Independent Test**: As a viewer of a collection whose address a manager created, send an email to the address. Verify the page's creator is the manager, the header reads "Sent by <viewer> via email", and when the owner loses manage rights, the page is filed under a current manager or admin with the account recorded. Quickstart Scenario 4.

**Dependencies**: Requires Phase 3 (T041 filer, T044 collection branch).

### Tests for User Story 2 ⚠️

- [X] T054 [P] [US2] Write `server/inbound/resolveFilingUser.test.ts`: the owner is used while active and still able to manage the collection; otherwise a current collection manager, then a workspace admin; with no candidate the outcome is `AddressTurnedOff`; `actingUserId` records the account used (spec US2 AC3; data-model.md `InboundMessage.actingUserId`)
- [X] T055 [US2] Extend `server/commands/inboundEmailFiler.test.ts` for viewer and guest senders: the page is created with the owner as creator, the header reads "Sent by <viewer> via email", activity events credit the viewer, and the viewer gains no access beyond reading the collection (spec US2 AC1, AC2; FR-021, FR-023, FR-041)

### Implementation for User Story 2

- [X] T056 [US2] Create `server/inbound/resolveFilingUser.ts` returning the filing user: the address owner when active and able to manage the collection, else a current collection manager, else a workspace admin, else `null`. Used only for viewer and guest mail (FR-021; spec Assumptions "Address owner fallback")
- [X] T057 [US2] Extend the collection branch in `ProcessInboundEmailTask` and `server/commands/inboundEmailFiler.ts`: when the sender can read the collection but cannot add pages, file as the resolved filing user, set `actingUserId` (data-model.md `InboundMessage.actingUserId`), keep `senderUserId` as the sender, and check `can(sender, "read", collection)` before filing (FR-019, FR-021, FR-023)

**Checkpoint**: Viewer and guest mail is filed under the owner or the fallback, with the sender shown in the header.

---

## Phase 5: User Story 3 - Reply to a comment notification from the mail client (Priority: P2)

**Goal**: A reply to a comment notification becomes a comment in the same thread, attributed to the sender, with quoted text and signatures removed. A resolved thread reopens.

**Independent Test**: As a user subscribed to a comment thread, trigger a new comment by another user, reply to the notification with a one-line answer and quoted text. Verify the comment shows only the reply text, the thread is attributed to the replier, and other subscribers still get their notifications. Quickstart Scenario 8.

**Dependencies**: Requires Phase 2 only (task routing T021, recorder T020). Independent of US1 and US2.

### Tests for User Story 3 ⚠️

- [X] T058 [P] [US3] Write `server/inbound/replyAddress.test.ts`: encode and verify round trip; a tampered tag is rejected; a token from another team is rejected with `safeEqual`; a length other than 64 or a non-hex character is rejected; every recipient of one thread gets the same address (research.md R9; FR-026)
- [X] T059 [P] [US3] Write `server/inbound/replyText.test.ts` with fixtures for Gmail, Outlook and Apple Mail quoting and a signature-only reply. An empty remainder is detected (contracts/comment-reply-by-email.md Tests; FR-027, FR-029)
- [X] T060 [P] [US3] Extend `server/emails/templates/NotificationEmails.test.ts`: `CommentCreatedEmail` and `CommentMentionedEmail` set `Reply-To` to the thread's reply address for every recipient, keep `Message-ID` and `References` unchanged, and omit the reply address when the workspace preference is off (FR-025, FR-030, FR-035)
- [X] T061 [P] [US3] Write `server/commands/inboundEmailReplier.test.ts`: a valid reply creates a comment with only the new text; a resolved thread is reopened; a deleted comment gives `Failed` with "Comment no longer exists"; a sender who cannot comment gives `NoAccess` with no comment; a sender who cannot read gives `Dropped`; an empty reply gives `Dropped` with "Empty reply"; a retry after commit creates no second comment (FR-028, FR-029, FR-038)
- [X] T062 [P] [US3] Write `server/commands/commentCreator.test.ts` for the extracted creation command, and confirm `server/routes/api/comments/comments.test.ts` still passes after the change

### Implementation for User Story 3

- [X] T063 [US3] Create `server/inbound/replyAddress.ts`: the local part is `hex(commentId without dashes)` followed by `hex(HMAC-SHA256(key, teamId || commentId)[0..16])`, 64 hex characters in all, where `key = HMAC-SHA256(SECRET_KEY, "inbound-email-reply")`. Encode from the thread root (`parentCommentId ?? id`), and verify with the comment's own `teamId` using `safeEqual` (research.md R9; contracts/comment-reply-by-email.md)
- [X] T064 [US3] Create `server/inbound/replyText.ts`, which uses `email-reply-parser` to strip quoted text and signatures from the plain-text body, and from the HTML body converted to text (research.md R4; FR-027)
- [X] T065 [US3] Extract comment creation from `server/routes/api/comments/comments.ts` into `server/commands/commentCreator.ts` with the same validation, mentions and events. Change `comments.create` to delegate to it (plan.md Source Code; AGENTS.md thin routes)
- [X] T066 [US3] Create `server/commands/inboundEmailReplier.ts`: check `can(sender, "comment", document)` (`NoAccess` when refused) and `can(sender, "read", document)` (`Dropped` when refused). In one transaction, create the reply through `commentCreator` with `parentCommentId` set to the addressed comment and the author set to the sender. Reopen a resolved thread by clearing `resolvedAt` and `resolvedById` on the root. Set `InboundMessage.commentId`, `outcome = Replied` and `actingUserId`, and emit events with `data.source = "email"`. Skip creation if `commentId` is already set on the row (contracts/comment-reply-by-email.md Processing and Idempotency; FR-027, FR-028, FR-038, FR-041)
- [X] T067 [US3] Add the reply branch to `ProcessInboundEmailTask`: a local part without a hyphen is a reply. Validate 64 hex characters and load the comment from the first 32. A missing comment gives `Failed` ("Comment no longer exists"). An HMAC mismatch gives `Dropped` ("Reply address not valid for this workspace"). An unknown sender gives `UnknownSender`. Then call the replier and, after commit, schedule the usual `CommentCreatedNotificationsTask` (contracts/comment-reply-by-email.md Routing and Verification; US3 AC5)
- [X] T068 [US3] Set `Reply-To` in `server/emails/templates/CommentCreatedEmail.tsx` and `server/emails/templates/CommentMentionedEmail.tsx` through the `replyTo()` hook in `server/emails/templates/BaseEmail.tsx`. Set it only when `TeamPreference.InboundEmail` is on and the feature is available. Leave `Message-ID`, `References` and `Subject` unchanged (contracts/comment-reply-by-email.md Outgoing notification; FR-025, FR-026, FR-030)

**Checkpoint**: Replies from the mail client post comments in the thread, and the notification headers are unchanged.

---

## Phase 6: User Story 4 - Add an email to the bottom of an existing page (Priority: P2)

**Goal**: `<address>+<page>` appends a dated section to the bottom of an existing page without changing its existing content. The confirmation links to the page and quotes the paragraph above the new section when the sender can read it.

**Independent Test**: Create a page in another collection and copy its URL identifier. Send an email to `<address>+<identifier>`. Verify existing content is unchanged, the new section with a date and subject heading is at the bottom, and the confirmation links to the page and quotes the paragraph above. Quickstart Scenario 5.

**Dependencies**: Requires Phase 3 (T041 filer as the fallback, T044 gating).

### Tests for User Story 4 ⚠️

- [X] T069 [P] [US4] Write `server/commands/inboundEmailAppender.test.ts`: the appended heading and body go to the bottom and existing content is unchanged; the URL identifier and full slug give identical results; a sender who can read but not edit still gets the append; a sender who cannot read gets a new page with the same confirmation; an owner who cannot edit gets a new page; an unknown, cross-workspace or deleted target gets a new page; concurrent appends serialise under the row lock; the result is reloaded to confirm persistence (FR-012 to FR-015; spec US4)
- [X] T070 [P] [US4] Extend `server/emails/templates/InboundEmailConfirmationEmail.test.ts` for the append variant: it links to the page and quotes the paragraph above only when a quote is provided (FR-016)

### Implementation for User Story 4

- [X] T071 [US4] Create `server/commands/inboundEmailAppender.ts`: resolve `<page>` as the URL identifier or full slug within the owning workspace, and use the canonical document `id` for all later queries (AGENTS.md slug rule). In one transaction, lock the row with `LOCK.NO_KEY_UPDATE` (and `lock.of` when joins are included), read the collaborative state, and append the heading and body through `DocumentHelper.applyToState`. Authorise with the address owner, who must be able to edit the page, and attribute the section to the sender. Update `sourceMetadata.email.messageId` and `InboundMessage.documentId` (research.md R12, R14; FR-013, FR-014)
- [X] T072 [US4] Route `+<page>` messages in `ProcessInboundEmailTask` to the appender. When the sender cannot read the target, the identifier matches nothing, or the owner cannot edit it, fall back to `inboundEmailFiler` as a new page with the same confirmation (FR-015; spec edge cases)
- [X] T073 [US4] Add the append variant to `server/emails/templates/InboundEmailConfirmationEmail.tsx`: link to the page and quote only the paragraph directly above the new section, and only when the sender can read the target (FR-016)

**Checkpoint**: Logs can be appended to by email without exposing a page that the sender cannot read.

---

## Phase 7: User Story 5 - Self-hosted operator connects a mail provider (Priority: P2)

**Goal**: An operator connects Amazon SES in addition to Mailgun. SES subscriptions confirm automatically, notifications are verified against the provider's certificate hosts, and an operator can finish setup in under 10 minutes from the guide.

**Independent Test**: On a clean self-hosted instance, follow the setup guide for SES, send a test email to a new collection address, and verify it is filed. Before configuration the feature is shown as unavailable. Quickstart Scenario 1.

**Dependencies**: Requires Phase 2 (T019 to T023) and benefits from US1 for the filing path.

### Tests for User Story 5 ⚠️

- [X] T074 [P] [US5] Write `server/inbound/providers/ses.test.ts`: `SubscriptionConfirmation` is confirmed through `SubscribeURL` only after the host check; signature versions 1 (SHA1) and 2 (SHA256) pass for valid input and fail when tampered; a `SigningCertURL` outside `sns.<region>.amazonaws.com` is rejected; a `TopicArn` mismatch is rejected when `INBOUND_EMAIL_SES_TOPIC_ARN` is set; the S3 stored copy is read; a topic moved to another region needs no account change (spec US5 AC2, AC4, AC5; FR-032)
- [X] T075 [P] [US5] Extend `server/routes/api/inboundEmail/inboundEmail.test.ts` for `POST /api/inboundEmail.ses`: an unknown message type gives `400`; a failed signature gives `401` with nothing stored; a confirmation gives `200`; a `Notification` stores a row with `provider = ses` and mail checks from the receipt verdicts (contracts/inbound-provider-webhooks.md SES section; FR-032, FR-034)
- [X] T076 [P] [US5] Write `app/components/CollectionEmailSettings.test.tsx` for the unavailable state: with no provider configured the feature is shown as unavailable and no address can be created (spec US5 AC1; quickstart Scenario 1)

### Implementation for User Story 5

- [X] T077 [US5] Create `server/inbound/providers/ses.ts`: parse the SNS envelope; check `SigningCertURL` against `^https://sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?/`; verify the RSA signature over the canonical string for the message type, for SignatureVersion 1 (SHA1) and 2 (SHA256), with a size-bounded in-memory certificate cache per URL; fetch `SubscribeURL` through `server/utils/fetch.ts` only after the host check, matching `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`; and check `TopicArn` when `INBOUND_EMAIL_SES_TOPIC_ARN` is set (contracts/inbound-provider-webhooks.md SES; research.md R2; FR-032)
- [X] T078 [US5] Extend `server/inbound/providers/ses.ts` with the stored copy: small messages (the SES inline limit of 150 KB) are written to private storage before commit and set `originalKey`. Larger messages record the bucket and object key in `details`, and the task reads the S3 object with `@aws-sdk/client-s3` (research.md R1; data-model.md `InboundMessage.details`; spec edge cases)
- [X] T079 [US5] Add `POST /api/inboundEmail.ses` to `server/routes/api/inboundEmail/inboundEmail.ts`, handling `SubscriptionConfirmation` (confirm, `200`), `Notification` (store the row with mail checks from the receipt verdicts, schedule the task, `200`) and `UnsubscribeConfirmation` (log only, `200`). Return `400`, `401` and `503` as the contract specifies. Log the provider, endpoint, outcome and message id only (contracts/inbound-provider-webhooks.md; FR-032, FR-034)
- [X] T080 [US5] Write the operator setup guide as a new section of an existing page under `docs/`, covering Amazon SES and Mailgun configuration, the SES receipt rule and SNS topic, the Mailgun route, and the environment variables. Do not create a new Markdown file (SC-004; FR-031; AGENTS.md)

**Checkpoint**: An SES-connected instance can file mail, and an unconfigured instance shows the feature as unavailable.

---

## Phase 8: User Story 6 - Delivery log and workspace control (Priority: P3)

**Goal**: Managers see a 30-day delivery log for their collection with the outcome of each message. Workspace admins can turn the feature off for the whole workspace.

**Independent Test**: Send one valid message, one from an unknown sender and one to a turned-off address. As a manager, open the delivery log and verify three entries with the correct outcomes. As a workspace admin, turn the feature off and verify that new mail is dropped and reply addresses leave notifications. Quickstart Scenario 7.

**Dependencies**: Requires Phase 3 (T037 abilities, T040 routes shell). Reply entries (US3) are shown when that phase is present.

### Tests for User Story 6 ⚠️

- [X] T081 [P] [US6] Write `server/routes/api/inboundMessages/inboundMessages.test.ts`: a viewer gets `403`; managers and admins get a paginated list (`limit` at most 100) newest first; entries older than 30 days are excluded; `documentUrl` and `commentUrl` are null when unreadable; no raw message keys or provider payloads are returned (contracts/collection-email-api.md `inboundMessages.list`; FR-004, FR-036)
- [X] T082 [P] [US6] Write `server/queues/tasks/CleanupOldInboundMessagesTask.test.ts`: rows older than 30 days are deleted, their stored originals are deleted from storage first, and newer rows are kept (research.md R15; FR-037)
- [X] T083 [US6] Extend `server/queues/tasks/ProcessInboundEmailTask.test.ts` for the workspace-off case: every address drops mail as `Dropped`, and new comment notifications contain no reply address (spec US6 AC4; FR-035)

### Implementation for User Story 6

- [X] T084 [US6] Create the presenter `server/presenters/inboundMessage.ts` returning the list item shape: `outcome` with display labels, `mailChecks`, `documentUrl` and `commentUrl` only when readable, and `skippedAttachments` and `images` from `details` (contracts/collection-email-api.md Presenter shape; FR-036)
- [X] T085 [US6] Create `server/routes/api/inboundMessages/inboundMessages.ts` with the `list` endpoint: validation, the `readInboundMessages` ability from T037, a 30-day window on `createdAt`, the collection scope, pagination (AGENTS.md pagination rule), and registration in the API router (contracts/collection-email-api.md `inboundMessages.list`; FR-037)
- [X] T086 [US6] Create `server/queues/tasks/CleanupOldInboundMessagesTask.ts` as a `CronTask` partitioned like `server/queues/tasks/CleanupOldNotificationsTask.ts`. It deletes stored originals first, then `InboundMessage` rows with `createdAt` older than 30 days, and registers in `server/queues/tasks/index.ts` (research.md R15; data-model.md `InboundMessage.createdAt`; FR-037)
- [X] T087 [US6] Add the workspace toggle for "Email to Outline" under `app/scenes/Settings/`, visible to admins only and default on, using the existing team update flow to write `TeamPreference.InboundEmail` (FR-035; spec US6 AC4)
- [X] T088 [US6] Create `app/components/InboundMessagesDialog.tsx`: a delivery log table with time, sender, subject, outcome label, mail checks, and a link to the page or comment where readable. Managers and admins only. Use an accessible table with semantic markup (FR-036; contracts/collection-email-api.md)
- [X] T089 [US6] Add the delivery log entry point to `app/components/CollectionEmailSettings.tsx` that opens `InboundMessagesDialog`, rendered only when `canManage` is true (spec US6 AC3)

**Checkpoint**: Operators can see why a message was filed or dropped, and admins can turn the feature off.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Review items, verification and quality gates across all stories

- [X] T090 [P] Record the three design-review items (sender forgery risk, owner-based append authorisation, original-message privacy) under open items in `specs/001-email-to-outline/research.md` so the security review can track them (quickstart Done when; spec Assumptions)
- [X] T091 [P] Check that logs in `server/inbound/`, `server/routes/api/inboundEmail/` and the inbound tasks record only provider, endpoint, outcome and provider message id. Bodies, signature headers and keys must not appear (contracts/inbound-provider-webhooks.md Common behaviour; AGENTS.md sanitisation rule)
- [X] T092 Confirm no new Markdown file exists outside `specs/` (`git status`) and that no translation strings were added by hand (AGENTS.md)
- [X] T093 Run `yarn lint:changed`, `yarn format:check`, `yarn tsc`, and the focused tests in quickstart.md "Automated checks". Report any failure with its output
- [ ] T094 Run quickstart.md Scenarios 1 to 9 against a local instance and record the results. Scenario 5 steps 5 and 6 and Scenario 7 step 3 are the critical access checks
- [X] T095 Verify SC-005 end to end: a user who cannot read a collection sees no collection, page, attachment, copied image or original message from email, and an email sent by such a user is dropped with `NoAccess` (spec SC-005; FR-040)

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

## Implementation Decisions

- T001: Pinned `email-reply-parser@^2` (resolves to 2.3.9, which ships its own types, so no `@types` package). Plain `yarn add` would have installed 3.x.
- T002: Secrets and the SES topic ARN are rejected unless `INBOUND_EMAIL_PROVIDER` is set (`CannotUseWithout`). The domain must be a valid FQDN, the team allowlist entries must be UUIDs, and the stored-message hosts must be FQDNs. None of these are exposed through `@Public`.
- T004: `collectionId` and `teamId` cascade on delete. `ownerId` is nullable with `ON DELETE SET NULL`, so an owner who is deleted does not delete the address, and the fallback owner rule applies instead.
- T005: Physical column names are camelCase, as in the existing models (table names stay snake_case). `collectionId` uses `ON DELETE SET NULL` so the delivery log outlives the collection. `teamId` cascades.
- T006: The column is `sourceInboundMessageId`, not `source_inbound_message_id`. The data-model snake_case claim does not match the codebase, and the model attribute must map to the column without a custom `field`.
- T007: The index is built non-concurrently inside a transaction. A `CREATE INDEX CONCURRENTLY` on another connection waits on the snapshot held by the advisory-lock transaction, so it would deadlock. Startup already holds the `migrations` lock, and the build only briefly blocks writes to `users`.
- T008 and T009: `InboundMessage` types `mailChecks` and `details` inline. T013 should reuse `InboundMessageMailChecks` from the model, or the two should be reconciled. `failedRequiresReason` is a model-level validator. `CollectionEmailAddress` and `InboundMessage` are registered in `server/models/index.ts`, which Sequelize needs for the `Attachment` association.
- T011: Added `[TeamPreference.InboundEmail]?: boolean` to the `TeamPreferences` type, which `tsc` requires.
- T012: The `email` object type is `SourceMetadataEmail` in `shared/types/attachments.ts`, because shared code cannot import from `server/`. `server/models/Document.ts` is unchanged, since its `sourceMetadata` already uses that type.
- T013: `InboundMailChecks` reuses `InboundMessageMailChecks` from the model, so there is one shape. `InboundProvider` only declares `provider` and `fetchRawMessage`. Each adapter verifies its own webhook, because Mailgun signs a timestamp and token while SES signs an SNS canonical string.
- T014: The token is the last 10 characters after the final hyphen of the local part, so slugs may contain hyphens. Routing lowercases the recipient first, and a recipient at any other domain is not routable.
- T016: The `lower()` comparison uses the unqualified `email` column, so the `lower(email)` partial index can serve it. The team suspension check is a separate lookup.
- T017: `simpleParser` runs with `keepCidLinks: true`. Without it, mailparser rewrites `cid:` links to data URIs, and the filer could not map embedded images to their parts. Image parts with a Content-ID go to `embeddedImages`. T042 decides which of them are unreferenced and moves those to attachments.
- T018: The byte limit is checked on each chunk as it is read, and the stream is destroyed when the loop exits. `InboundMessageTooLargeError` is added to `server/errors.ts`, so the task can tell an oversized message from a transient read failure.
- T019: The replay token is recorded only after the signature and timestamp pass. The route releases it when storage fails, so Mailgun's retry is accepted. A Redis error during the replay check returns `503`, failing closed. Stored-message fetches refuse redirects, so the API key cannot follow one to another host. The `message-url` must be HTTPS, and it is sent with basic auth to every allowed host.
- T020: The recorder stores only deliveries for collection addresses that exist. `teamId` is required on the row, so a recipient with an unknown token, or a reply address, is acknowledged with `200` and not stored. Reply resolution is added with US3, and the `details` type gains `messageUrl`. Storage and row insert run in one transaction. A same-address duplicate loses its `dedupeKey` and gets no task. A concurrent duplicate hits the unique index, and the route then answers `503`, so the retry sees `Duplicate`.
- T021: `ProcessInboundEmailTask` is picked up by `requireDirectory`, so `server/queues/tasks/index.ts` needs no edit. Its job ID is one per message. The collection and reply branches are not implemented yet. Until T044 and the reply story replace `route()`, a routable message is recorded as `Dropped` with a reason. A message with no stored content, or one over the byte limit, is recorded as `Failed` at once, without retries. Each run increments `attempts`, and `finish()` only changes rows that are still `Queued`.
- T022 and T023: The provider check runs before body validation, so an unconfigured endpoint returns `404` whatever the body contains. The CSRF exemption is explicit in `server/middlewares/csrf.ts`, not only the transport check. Raw body parsing covers `inboundEmail.(ses|mailgun)`.
- T024 to T029: The test database is shared between files and is not truncated, so each test uses its own token and recipient, and counts rows by recipient. The stream limit test shows that a too-large body is rejected. It cannot show that reading stops early, because msw buffers the response before node-fetch reads it.
- T030 and T039: the model methods are `CollectionEmailAddress.enable`, `regenerate` and `disable`, not `create` and turn-off. A static `create` would override Sequelize's signature. The manage check runs in the route with `authorize`, and the model checks that the owner belongs to the collection's workspace and that inbound email is available. The model does not import `@server/policies`, because that would create a module cycle through `models/index`.
- T030 and T040: `can()` returns the membership ID list for members, not a boolean, so `canManage` is coerced with `!!`. The address is returned whenever email is on, even when `available` is false, so the UI can show the unavailable state with the address still visible.
- T041: the page title is the subject cut to `DocumentValidation.maxTitleLength` (100 characters). The header's `senderName` is the matched user's name, not the From header name, because the header is controlled by the sender. `documentCreator` takes an `eventSource` option, which sets `data.source` on its events. The filer sets the row to `Filed` inside its own transaction under a `NO_KEY_UPDATE` lock, so a retry after a crash cannot file the same mail twice.
- T041 and T044: plain-text bodies go through `DocumentConverter.convert` with `text/plain`, as the plan says. Linked images are fetched before the filing transaction opens, so no row lock is held during network requests.
- T042: `attachmentCreator` takes optional `acl`, `documentId` and `sourceInboundMessageId` props, so email files are stored `private` and linked to their page without a second write. An embedded image that the body references but that exceeds the upload limit is recorded as skipped, and its `cid:` link is left in place. Its link cannot be rendered, and this is a known gap.
- T043: `copyLinkedImages` takes an optional `timeoutMs` (default 10 seconds), so that the timeout path can be tested without waiting. Fetch errors are mapped to a reason: `timeout` for aborts and timeouts, otherwise `unreachable`. The other reasons are `limit`, `unsupported`, `not an image` and `too large`.
- T044: until US2 adds viewer and guest handling, a sender who can read a collection but cannot add pages gets `NoAccess`. The address check runs before the sender check, so a removed address reports `AddressTurnedOff` even when the sender is unknown. The confirmation is scheduled after the filing transaction has returned, inside a non-fatal try and catch, instead of through `afterCommit`, because the filer's transaction is already committed at that point.
- T045: `documents.originalMessage` is a `GET` route, as the contract says. It serves the most recent message with an original key for the page, so an appended page shows its latest mail. A page the user cannot read, or whose original has been purged, returns `404`. The `Content-Disposition` file name is the message subject with unsafe characters replaced.
- T046: an email attachment requested by an anonymous user, or whose page is missing, returns `403` (`AuthorizationError`), matching the existing private-attachment check.
- T047: the confirmation uses the `Notification` category without an unsubscribe footer, because it is transactional. `beforeSend` reloads the row and sends only for the `Filed` outcome, so a dropped or failed message can never send.
- T053: the end-to-end test stores files in memory by spying on `FileStorage.store` and `getFileStream`, so the raw message written at intake can be read back by the task. It does not mock the storage module.
- T036: the test renders `DocumentMeta` with the shared stores and sets `stores.auth.currentUserId`, so no hook mock is needed. It covers the sent-by line, its absence without email, and that an email page is not described as imported.
- T048: the server presenter did not return `sourceMetadata.email`, so `server/presenters/document.ts` now returns `email: { senderName, at }` only (no IDs). `DocumentMeta` skips its "Imported" branch for pages with `sourceMetadata.email`, because the presenter sets `importedAt` to `createdAt` when there is no import, which would otherwise label every untouched email page as imported.
- T049: the item is the `viewOriginalMessage` action in `app/actions/definitions/documents.tsx`, listed in `useDocumentMenuAction`, which is what `DocumentMenu` renders. It calls `documents.originalMessage` through `client.get` with `download: true`, so the browser saves the `.eml` file that the route sends as an attachment.
- T050: `CollectionEmailAddressesStore` disables the generic RPC actions (`actions = []`) and names its mutations `enable`, `regenerate` and `disable`, because the base `create` and `delete` have a different signature. The model is keyed by the collection ID, since a collection has at most one address. `fetchInfo` uses `KeyedCoalescedFetch`.
- T051: regenerate and turn off confirm through `ConfirmationDialog`. Regenerate is disabled while the feature is unavailable, and turn off stays enabled so that a manager can remove an address. Users who can read the collection but not manage it see the section only while email is on.
- T052: the settings surface is the collection edit dialog (`app/components/Collection/CollectionForm.tsx`), because `app/scenes/Collection` has no settings scene. The overview section is shown above the editor. Known gap: the Overview tab is hidden for readers of a collection with no description (`showOverview` in the scene is unchanged), so those members cannot see the address until that rule is revised.
- T054 and T056: `resolveFilingUser` returns the user or `null`, and it does not return the outcome. `ProcessInboundEmailTask.route()` maps `null` to `AddressTurnedOff` and that mapping is tested in `ProcessInboundEmailTask.test.ts`. A candidate must be active and pass `manageEmailAddress` and `createDocument` on a collection loaded for that candidate. Managers are users with an Admin membership, direct or through a group, and team admins are checked last, in creation order. The owner is checked first and skipped in the later passes.
- T055 and T057: the page is created by the filing user (`createdById` and `actingUserId`), while `lastModifiedById`, the page events and `senderUserId` stay with the sender. The stored attachments record the sender as their uploader, not the filing user. `inboundEmailFiler` takes `filingUser`, which defaults to the sender. A sender who cannot read the collection still gets `NoAccess` (FR-019), and a viewer with no candidate gets `AddressTurnedOff` with no confirmation.
- T074 and T077: a `TopicArn` mismatch is `401` and is checked before the certificate is fetched, inside `verifySnsEnvelope`. The signing certificate cache holds 20 entries in memory and evicts the oldest. A certificate that cannot be fetched is `503`, so SNS retries. The tests sign with a generated RSA key and serve its public key in place of the certificate, which `createVerify` accepts.
- T077: `confirmSubscription` also rejects a `SubscribeURL` with a port or credentials, `400`. Confirming the subscription with SNS fails with `503`, so that it is retried.
- T078: the S3 client uses the topic region when `INBOUND_EMAIL_SES_TOPIC_ARN` is set, and `AWS_REGION` otherwise, with `followRegionRedirects`. The receipt rule's bucket may be in another region. The object's declared length is checked before it is read. Inline SES content goes through the recorder's existing `storeOriginalMessage` path, so no separate write is needed. The bounded stream reader is `readBoundedStream` in `originalMessage.ts`, which `readOriginalMessage` now uses too.
- T078: the details store the S3 location as `bucket` and `objectKey`, and `InboundMessageDetails` gains both fields. `ProcessInboundEmailTask` changes only the no-content check and `providerFor`. The task-level read of an S3 copy is covered by `ses.test.ts` through `sesProvider.fetchRawMessage`, not by a new task test, because the task test file is shared with the reply story.
- T079: a `Notification` is recorded once for each recipient in `receipt.recipients`, through `recordInboundMessage`. Addresses that are not collection addresses are not stored. A storage failure returns `503` for the whole request, and SNS retries it, which is safe because the same message to the same address is a duplicate. A header type that does not match the envelope is `400`. An unknown message type is `400` from the schema.
- T080: `docs/` has no self-hosting or environment variables page, so the operator guide is a new `## Inbound email` section of `docs/SERVICES.md`, the existing page that already documents env vars and service roles. The guide recommends an S3 action with the SNS topic set, because only that form carries messages of any size. An SNS-only rule with UTF-8 encoding is documented as the inline option, limited to 150 KB.
- T075: the mailgun route test's `buildAddress` helper moved to module scope so that the SES tests can share it. The SNS signing fixture is `server/test/sns.ts`.
- T058 and T063: The reply token is `hex(commentId)` followed by a 32 character tag, where the tag is HMAC-SHA256 over `teamId` and the dashed comment ID concatenated, with a key derived from `SECRET_KEY`. Verification parses the token, loads the comment, and compares the tag with `safeEqual` against the document's workspace. Uppercase tokens are rejected, because routing lowercases the recipient first.
- T059 and T064: Plain text uses `email-reply-parser` visible text. The parser keeps a signature that comes first in the message, so the text is also cut at the RFC 3676 delimiter line (`-- `). HTML is converted with `DocumentConverter` (markdown), and the reply is then stripped the same way. The reply text is parsed as markdown with `commentParser`.
- T065: `commentCreator` takes the whole route body (document load and authorization, image copy, anchoring and the create), either as `text` or `data`, plus an optional `source`. The route only delegates. The `CommentEvent` data source type gains `"email"`.
- T066 and T067: Read access is checked before comment access. The comment policy already requires read, so checking comment first would turn a sender who cannot read into `NoAccess`, which contradicts the outcome table in the contract. The `NoAccess` reason does not mention the workspace commenting setting, because the policy does not expose which setting refused. The reason is generic.
- T067: The comment event from `commentCreator` (with `data.source = "email"`) already schedules `CommentCreatedNotificationsTask` through `NotificationsProcessor` after commit. Scheduling the task again would send each notification twice, so the reply branch does not schedule it. Subscribers are still notified through the event. This replaces the explicit scheduling step in the task text.
- T067: `matchSender` now includes the sender's team. The comment policy reads `actor.team` for commenting preferences, and the sender was otherwise loaded without it. The reply branch depends on this.
- T067: The task verifies the reply token before it checks the sender, so a forged token is `Dropped` even when the sender is unknown. A missing comment is `Failed` as the contract says. The recorder stores nothing for either case, so these outcomes are reached only when a thread is deleted after the message was recorded.
- Recorder (US3): A reply is recorded only when the token verifies against the workspace of an existing comment. The row takes `teamId` from the document, and `kind = reply`. `collectionId`, `collectionEmailAddressId`, `documentId` and `commentId` stay null until processing. `documentId` is left empty so that the page's original message view never shows reply mail. An unresolved recipient is acknowledged with `200` and nothing is stored.
- T068: `replyTo()` is synchronous, and the workspace preference needs a database load. So `beforeSend` computes the reply address with `replyAddressForThread` and returns it, and `replyTo()` returns it when set. Otherwise the existing sender-address behaviour is kept. The address is only set when inbound email is configured, allowed for the workspace and turned on in its preferences.
- T069 and T071: The recipient is lowercased when it is received, so a mixed-case urlId cannot be matched exactly. The appender matches `lower("urlId")` inside the owning workspace, and it returns no page when two pages match. Drafts and templates are not targets. The query has no functional index, so a `lower("urlId")` index is a follow-up if this lookup gets slow on large workspaces.
- T071: The appender checks the owner (active, same workspace, can `update`) and the sender (can `read`) before it prepares content, and again under the page's `NO_KEY_UPDATE` lock. The row is locked too, so a non-queued row throws, as the filer does. A failed check returns null, and the task then files the message as a new page.
- T071: The section is a level 2 heading, `YYYY-MM-DD: subject` in UTC from the receipt time, with `(No subject)` when there is none. Body conversion, attachments, embedded images and linked images are shared with the filer through `server/commands/inboundEmailContent.ts`, which is extracted from `inboundEmailFiler.ts`, so cid images in an append still resolve.
- T071: The save goes through `saveWithCtx` with the sender's context, so the `documents.update` event is attributed to the sender with `data.source = "email"`. The deprecated `text` column is not rewritten, as `documentCollaborativeUpdater` does not rewrite it either.
- T071 and T073: The block index where the section starts is stored in `details.sectionStart`, which needs no migration. The quoted paragraph is not stored, because the delivery log is visible to collection managers, who may not be able to read the target page. The paragraph is read from the page when the confirmation is sent.
- T072: The append is tried before the collection read check. A sender who cannot read the address's collection can therefore still append to a page they can read elsewhere, as FR-014 allows. A row with `AddedToPage` is not overwritten by `finish()`, the same as `Filed`.
- T072: The confirmation method is renamed `sendConfirmation`, because it now covers both outcomes. The `+<page>` identifier comes from the stored recipient, through `routeInboundRecipient`.
- T073: The quote is only shown when the block at `sectionStart` is still a heading and the block above it is a paragraph with text. An empty paragraph above the section gives no quote.
- T081 and T085: the list is `InboundMessage.findAndCountForLog`, a model method that filters by team, collection and the 30-day `createdAt` cutoff. The route checks the page and comment for each row with `can(user, "read", ...)`, so a deleted or unreadable target gives `null` links. `senderName` is the matched workspace user's name, not the From header name. The outcome `label` strings are English in the presenter, as the contract shows them, so they are not in the translation catalogue (known gap).
- T084: the presenter's `commentUrl` is `<document path>?commentId=<id>`, which matches the app's `commentPath` helper. It is only included when the page is also readable.
- T083: the collection and reply drop tests cover the workspace-off case. The Reply-To check is a `CommentCreatedEmail.send()` in the task test file, so the test covers the same `beforeSend` path that the notification uses.
- T086: `CleanupOldInboundMessagesTask` uses `Props.limit`, which the scheduler already splits per partition, as the cap per run. Original deletes run with `Promise.allSettled`. A row whose original fails to delete stays for the next hourly run, and the task does not loop on it.
- T087: the toggle is in the Behavior section of `app/scenes/Settings/Details.tsx`. It is shown only when `user.isAdmin`, and its default comes from `TeamPreferenceDefaults`, so it is on until an admin turns it off.
- T088: the dialog reads the list through `InboundMessagesStore.fetchPage` (only the `List` action is enabled). It keeps the current page in local state and shows 25 entries per page.
- T089: the "View delivery log" button is in the `canManage` block and is shown whether email is on or off, so a manager can still read the last 30 days after turning email off.
- T076: the component test wraps the render in a router and `ActionContextProvider`, because the app `Button` needs both.
- T090: the three design-review items are recorded under open items in `research.md`, each with its status and current mitigation. Residual risk for the S3 path: the bucket and object key are kept in the row's `details`, which the delivery log does not expose, so this is internal only.
- T091: every logger call in `server/inbound/`, the inbound route, the inbound tasks and the recorder was checked. Each logs only provider, endpoint, outcome, provider message ID, or the inbound message ID. No code changed. Known residual: the route's storage-failure logs pass the error to `Logger.error`, which sends the error object to Sentry. A non-unique database error from the row insert carries its parameters (sender, subject, mail checks, details), so those reach Sentry. Production log lines carry only the message and stack. Follow-up: strip `parameters` before reporting.
- T093: `providerFor` in `ProcessInboundEmailTask.ts` used `provider` in a template literal after both enum branches, so the type was `never` and lint failed. It now uses `String(provider)`. Two warnings are left: `Overview.tsx` reads `childRef.current` during render (existing code), and `ProcessInboundEmailTask.test.ts` stringifies `props.body`.
- T094: not marked. Verified through automated tests: Scenarios 1 (422 and unavailable state), 4, 5 (append, URL identifier and slug, sender who cannot edit, unreadable target), 7 steps 3 and 4, 8 (Reply-To, Message-ID and References, reply text, reopen, empty reply), and 9 (401 for signature and timestamp, duplicate row). Partly verified: 2 (API copy and visibility; the UI copy action and hidden member controls have no test), 3 (end-to-end test; no live timing, no check of table or list retention). Not verified: live browser runs, real Mailgun or SES delivery, and the verify-outline stack. Not matching the spec: Scenario 6 step 1 and Scenario 7 steps 1 and 2 expect messages to a turned-off or regenerated address to be logged as `Address turned off`. The recorder stores nothing for an unknown token (T020), and turning off removes the row that holds the team, so no entry is written. The spec edge case and FR-036 want one. Fixing this needs a design change, so it is left open.
- T095: existing tests cover each entry point: address info refused to non-readers, delivery log refused to viewers, original message 404 without opening storage, attachment redirect 403 for same-team non-readers, and the sender who cannot read gets `NoAccess`. Added assertions to the `NoAccess` task test: the row has no `documentId`, and no attachment has the row as `sourceInboundMessageId`.
- Overview gap (T052): `app/scenes/Collection/index.tsx` now keeps the Overview tab for readers of a collection with no description when email is on. The scene fetches the address state (`collectionEmailAddresses.fetchInfo`) only for such readers, and `showOverview` also checks the enabled state. Side effect: the Overview then shows the email section and an empty read-only editor. The app has no scene tests, so this is verified by `tsc` and lint only.
