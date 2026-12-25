# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-inbound-email/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) and quickstart.md (Automated checks) explicitly require Vitest coverage for provider verification, MIME parsing, reply stripping, address parsing, idempotency, authorization and append behavior. Test tasks are listed in each phase before or alongside the implementation they cover.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Every task names the exact file path it creates or changes
- Data model citations use the form `data-model.md` `Entity.field` and name the canonical definition of each constrained field

## Path Conventions

- Server: `server/` (Koa, Sequelize, Bull tasks), shared types: `shared/`, web client: `app/`
- Migrations are generated with `yarn sequelize migration:create`, so the timestamp prefix in each migration file name is assigned at generation time

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types and configuration used by every later phase

- [ ] T001 [P] Create shared enums in `shared/types/inboundEmail.ts` for the outcome values (`Received`, `Filed`, `Added to page`, `Replied`, `Unknown sender`, `Address turned off`, `Dropped`, `Failed`), purposes, providers, mail check verdicts and the address shape. Canonical definitions: `data-model.md` `InboundMessage.outcome`, data-model.md `InboundMessage.purpose`, data-model.md `InboundMessage.provider`, data-model.md `InboundMessage.mailChecks`
- [ ] T002 [P] Add `InboundEmail` to the `TeamPreference` enum in `shared/types/team.ts`. The preference is stored in the existing `teams.preferences` JSON, with no migration. Canonical definition: `data-model.md` `TeamPreference.InboundEmail` (default on)
- [ ] T003 [P] Add the optional `inboundEmail` key (`messageId`, `senderId`, `senderName`) to `SourceMetadata` in `shared/types/attachments.ts`. Canonical definition: `data-model.md` `Document.sourceMetadata`
- [ ] T004 [P] Add `INBOUND_EMAIL_*` settings to `server/env.ts`: `INBOUND_EMAIL_PROVIDER`, `INBOUND_EMAIL_DOMAIN`, `INBOUND_EMAIL_MAILGUN_SIGNING_KEY`, `INBOUND_EMAIL_SES_BUCKET`, `INBOUND_EMAIL_MAX_MESSAGE_SIZE` (default 40 MiB), `INBOUND_EMAIL_ROLLOUT_TEAM_IDS` (cloud only). The feature stays off unless a provider and a domain are set (FR-041, research R14)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, provider authentication, ingestion, and the retryable worker skeleton. MUST be complete before any user story work.

**CRITICAL**: No user story work can begin until this phase is complete.

### Schema and models

- [ ] T005 Generate migration `add-collection-inbound-addresses` with `yarn sequelize migration:create --name=add-collection-inbound-addresses` and implement it in the generated file under `server/migrations/`. Create `collection_inbound_addresses` with a unique index on `token`, a partial unique index on `collectionId` where `active = true`, and an index on `(teamId, active)`. Include a working `down`. Canonical definitions: `data-model.md` `CollectionInboundAddress.token`, data-model.md `CollectionInboundAddress.active`, data-model.md `CollectionInboundAddress.collectionId`
- [ ] T006 Generate migration `add-inbound-messages` with `yarn sequelize migration:create --name=add-inbound-messages` and implement it under `server/migrations/`. Create `inbound_messages` with a unique index on `dedupeKey`, indexes on `(collectionId, receivedAt DESC)`, `(outcome, receivedAt)`, `documentId` and `commentId`, and set-null foreign keys. Include a working `down`. Canonical definitions: `data-model.md` `InboundMessage.dedupeKey`, data-model.md `InboundMessage.outcome`
- [ ] T007 Generate migration `add-comment-source-metadata` with `yarn sequelize migration:create --name=add-comment-source-metadata` and implement it under `server/migrations/`, adding a nullable JSONB `sourceMetadata` column to `comments`. Include a working `down`. Canonical definition: `data-model.md` `Comment.sourceMetadata`
- [ ] T008 [P] Create `server/models/CollectionInboundAddress.ts` with the attributes, associations (collection, team, creator) and default scopes from `data-model.md`. Canonical definitions: data-model.md `CollectionInboundAddress.token` (string(10)), data-model.md `CollectionInboundAddress.localPartSlug` (string(64)), data-model.md `CollectionInboundAddress.retiredAt`
- [ ] T009 [P] Create `server/models/InboundMessage.ts` with the attributes and associations from `data-model.md`. Canonical definitions: data-model.md `InboundMessage.recipient` and data-model.md `InboundMessage.senderAddress` (stored lower-cased), data-model.md `InboundMessage.attempts` (integer, default 0), data-model.md `InboundMessage.rawStorageKey` (nullable, null once purged)
- [ ] T010 Update `server/models/Comment.ts` to add `sourceMetadata` typed as an optional `inboundEmail` object (`messageId`, `senderId`, `senderName`). Canonical definition: `data-model.md` `Comment.sourceMetadata`

### Shared helpers and provider authentication

- [ ] T011 [P] Create `server/models/helpers/InboundEmailHelper.ts` with: `buildCollectionAddress` (collection name slug truncated to 40 characters, narrowing `data-model.md` `CollectionInboundAddress.localPartSlug` from 64), `generateToken` (10 characters from `[a-z0-9]` using `crypto`, satisfying `data-model.md` `CollectionInboundAddress.token`), `parseRecipient` (classify as `new`, `append` or `reply`, extract the token after the final `-` and before `+`, lower-case the input), `buildReplyAddress` (`reply.<first 20 hex of HMAC-SHA256(SECRET_KEY, "inbound-reply:" + rootCommentId)>`, research R8), `computeDedupeKey` (SHA-256 over normalized message id, recipient and purpose, falling back to raw bytes; `data-model.md` `InboundMessage.dedupeKey`, never empty), and `isInboundEmailAvailable` (environment settings plus data-model.md `TeamPreference.InboundEmail`)
- [ ] T012 [P] Create `server/utils/inboundEmail/providers/mailgun.ts` to verify the form-field signature (HMAC-SHA256 of `timestamp + token`, compared in constant time), reject timestamps older than 24 hours or more than 5 minutes in the future (FR-033), and record each `token` with Redis `SET NX` and a 24-hour TTL through `Redis.ephemeralClient` as a replay guard (contract `inbound-provider-webhooks.md`, research R1)
- [ ] T013 [P] Create `server/utils/inboundEmail/providers/ses.ts` to verify SNS message signatures (SignatureVersion 1 with SHA1, 2 with SHA256), require `https` and a host matching `sns.<region>.amazonaws.com` for `SigningCertURL` and `SubscribeURL`, enforce the 24-hour timestamp rule, confirm `SubscriptionConfirmation` by fetching `SubscribeURL`, and require the `S3` receipt bucket to equal `INBOUND_EMAIL_SES_BUCKET` (contract `inbound-provider-webhooks.md`, research R1). Do not require a topic ARN (FR-043)
- [ ] T014 [P] Create `server/utils/inboundEmail/parseMessage.ts` as a `mailparser` wrapper. Read the raw message in full with no truncation. Extract the normalized `Message-ID`, the `From` address, the sent date and the subject, truncating the stored subject to 1000 characters. Derive `mailChecks` (`spf`, `dkim`, `dmarc`, each `pass`, `fail`, `unknown` or absent) from `Authentication-Results`. Canonical definitions: `data-model.md` `InboundMessage.subject`, data-model.md `InboundMessage.mailChecks`
- [ ] T015 [P] Create `server/routes/api/inboundEmails/schema.ts` with zod schemas for the management and log requests and for the SNS envelope (contracts `inbound-email-management-api.md` and `inbound-provider-webhooks.md`)

### Ingestion and worker skeleton

- [ ] T016 Implement `inboundEmails.mailgun.webhooks` and `inboundEmails.ses.webhooks` handlers in `server/routes/api/inboundEmails/inboundEmails.ts`. Authenticate first (FR-032), then write the raw message to private storage at `inbound-emails/<inboundMessageId>.eml`, then insert the `InboundMessage` row with `ON CONFLICT DO NOTHING` on `dedupeKey` (`data-model.md` `InboundMessage.dedupeKey`) with outcome `Received` (`data-model.md` `InboundMessage.outcome`). On conflict remove the raw write and return 200. After commit, schedule `InboundEmailTask` with `attempts: 4` in a non-fatal call. Return the status codes in the contract (200, 400, 401, 404, 406, 413, 503). Do not create pages, comments or emails in the request
- [ ] T017 Register the inbound router in `server/routes/api/index.ts` and configure the body parser for `inboundEmails.*` routes. Routes ending in `.webhooks` already get the raw-body parser (research R2). Enforce `INBOUND_EMAIL_MAX_MESSAGE_SIZE` while reading, separately from `FILE_STORAGE_UPLOAD_MAX_SIZE`, and verify that koa-body rejects rather than truncates the `body-mime` field (research R3 open item). Return 404 for a provider that is not selected
- [ ] T018 Create `server/queues/tasks/InboundEmailTask.ts` extending `BaseTask` with `attempts: 4` and exponential backoff. Load the `InboundMessage` under `LOCK.NO_KEY_UPDATE` in a transaction, increment `attempts` (`data-model.md` `InboundMessage.attempts`), never reprocess a terminal row, and dispatch by `purpose` to handlers that the user story phases implement. Business outcomes are terminal and are not retried. The failure handler reloads the row under a lock, sets `Failed` with a user-safe `reason` (`data-model.md` `InboundMessage.reason`) and never overwrites a terminal success
- [ ] T019 Create `server/queues/tasks/InboundEmailRetrySweepTask.ts` to find `Received` rows (`data-model.md` `InboundMessage.outcome`, index on `(outcome, receivedAt)`) that were never scheduled, and re-enqueue them. This covers the non-fatal scheduling path in the contract. Register it with the existing cron task list
- [ ] T020 Sanitize inbound error-report extras in the existing logging and error-report sanitizer used by the server. Filter the signing key, SES signatures, raw headers and message bodies from the whole extras object (AGENTS.md logging rule). Locate the existing sanitizer under `server/utils/` or `server/logging/` and extend it, do not add a second one

### Foundational tests

- [ ] T021 [P] Create `server/utils/inboundEmail/providers/mailgun.test.ts` covering a valid signature, a bad signature, a missing field, an expired timestamp, a future timestamp beyond skew, and a replayed token (second `SET NX` fails)
- [ ] T022 [P] Create `server/utils/inboundEmail/providers/ses.test.ts` covering SignatureVersion 1 and 2, a non-SNS `SigningCertURL` host, a `SubscribeURL` host check, an expired timestamp, and a bucket that does not match `INBOUND_EMAIL_SES_BUCKET`
- [ ] T023 [P] Create `server/utils/inboundEmail/parseMessage.test.ts` covering multipart input, a subject over 1000 characters (truncated for storage), `Authentication-Results` parsing for each mail check, and a message larger than the limit (rejected, never truncated)
- [ ] T024 [P] Create `server/models/helpers/InboundEmailHelper.test.ts` covering the address build with a long name (40-character cap), token shape `^[a-z0-9]{10}$`, recipient parsing for `<slug>-<token>`, `<slug>-<token>+<page>` and `reply.<hex20>`, mixed-case input, the reply address derivation, the dedupe key with and without `Message-ID`, and feature availability with and without the team preference
- [ ] T025 Create `server/routes/api/inboundEmails/inboundEmails.test.ts` covering webhook behavior: a bad signature returns 401 with no `inbound_messages` row and no storage write (quickstart Scenario 7), an expired notification returns 406, an unselected provider returns 404, an oversized body returns 413, and a duplicate delivery returns 200 with exactly one row

**Checkpoint**: Schema, provider authentication, ingestion and the worker skeleton are in place. User stories can begin.

---

## Phase 3: User Story 1 - Turn on email for a collection (Priority: P1) 🎯 MVP

**Goal**: A collection manager turns on email for a collection, copies the address, regenerates it, or turns it off. Anyone who can see the collection can see and copy it.

**Independent Test**: As a manager, turn email on, copy the address, regenerate it and confirm the old address is dropped while the new one is shown. Turn email off and confirm the address is no longer active. As a viewer of the same collection, confirm the address is visible and copyable but the management actions are not.

### Tests for User Story 1

- [ ] T026 [P] [US1] Create `server/models/CollectionInboundAddress.test.ts` covering idempotent enable (an existing active row is returned unchanged), regenerate (the old row is retired with `retiredAt` and the new row is active, in one transaction), turn-off (no new row), and the partial unique index on active rows. Reload each model from the database before asserting (`data-model.md` `CollectionInboundAddress.active`)
- [ ] T027 [P] [US1] Create `app/stores/InboundEmailAddressesStore.test.ts` covering fetch deduplication through `CoalescedFetch`, the regenerate and turn-off updates, and the store's handling of a 404 when the feature is unavailable

### Implementation for User Story 1

- [ ] T028 [US1] Add transactional model methods to `server/models/CollectionInboundAddress.ts` (`enableForCollection`, `regenerate`, `disable`) that use `InboundEmailHelper.generateToken`, return the existing address when one is active, and set `retiredAt` on the previous row. Canonical definition: `data-model.md` `CollectionInboundAddress.active` (exactly one active row per collection)
- [ ] T029 [P] [US1] Create the presenter `server/presenters/inboundEmailAddress.ts` that returns `collectionId`, `enabled`, `address` (null when off) and `lastReceivedAt` (contract `inbound-email-management-api.md`)
- [ ] T030 [US1] Add `inboundEmailAddresses.info`, `inboundEmailAddresses.create`, `inboundEmailAddresses.regenerate` and `inboundEmailAddresses.delete` actions in `server/routes/api/inboundEmails/inboundEmails.ts`. Validate with the schemas from `server/routes/api/inboundEmails/schema.ts`, return `{ data, policies }` through `apiResponse`, and apply `rateLimiter(RateLimiterStrategy.TwentyFivePerMinute)` to write actions. Return 404 when the feature is unavailable and 404 for collections the caller cannot see
- [ ] T031 [US1] Authorize the actions in `server/routes/api/inboundEmails/inboundEmails.ts` with the existing cancan collection policies (`read` for `info`, the manage ability for create, regenerate and delete, which returns 403). Load the collection and use its loaded `id` for all later queries (AGENTS.md slug rule). Reject archived or deleted collections with 400 (contract)
- [ ] T032 [US1] Add the admin switch for the feature in the workspace settings UI under `app/scenes/settings/` (locate the existing team preferences screen). Toggle data-model.md `TeamPreference.InboundEmail` through the existing team update path. Canonical definition: `data-model.md` `TeamPreference.InboundEmail` (default on)
- [ ] T033 [US1] Expose the availability flag to the client through the existing team or config presenter so the UI can hide the feature when it is not configured (FR-041, spec User Story 7 scenario 1)
- [ ] T034 [P] [US1] Create `app/models/CollectionInboundAddress.ts` as the client model for the address payload
- [ ] T035 [US1] Create `app/stores/InboundEmailAddressesStore.ts` with `CoalescedFetch` or `KeyedCoalescedFetch` for fetch deduplication and with actions for info, create, regenerate and delete. Keep business logic in the store (AGENTS.md MobX rules)
- [ ] T036 [US1] Add the address panel to the collection Overview under `app/scenes/Collection/` (locate the Overview component). Show the address with a copy action and the explanation that anyone who can see the collection can send email to it. Show regenerate and turn-off actions only to managers and admins. Use `handleCopy`, `handleRegenerate` and `handleTurnOff` handlers, styled-components and ARIA labels. Hide the panel when the feature is unavailable

**Checkpoint**: User Story 1 is fully functional. A manager can turn email on, copy, regenerate and turn it off, and a viewer can copy.

---

## Phase 4: User Story 2 - Forward an email into a collection as a new page (Priority: P1)

**Goal**: Mail to a collection address becomes a published top-level page with the converted body, attachments, images, sender attribution, the original message and a confirmation.

**Independent Test**: With email on, send a message with an HTML body, a PDF attachment, an embedded image and a linked image from `dana@example.com`. Confirm a page appears at the top level of the collection within the time target, with the converted content, the attachment, both images, the sender attribution, the original message viewable, and a confirmation sent.

### Tests for User Story 2

- [ ] T037 [P] [US2] Create `server/utils/inboundEmail/toProsemirror.test.ts` covering HTML tables, lists and links kept (FR-010), a plain-text-only message split into paragraphs and escaped, and unsafe `href` and `src` values removed by `sanitizeUrl` (FR-015)
- [ ] T038 [P] [US2] Create `server/emails/templates/InboundEmailFiledEmail.test.ts` covering `beforeSend` returning false for a missing or suspended recipient, with the mailer asserted not to be called (AGENTS.md email rule, research R16)
- [ ] T039 [US2] Create `server/commands/inboundEmailFiler.test.ts` covering: a top-level published page with the exact subject as title (FR-009), attribution to the matched sender, attachments listed at the end, an oversize attachment skipped and logged, an unfetchable linked image left as its original link, a private-address link left unchanged when `ALLOWED_PRIVATE_IP_ADDRESSES` is empty (research R13), and a message with no HTML part filed as plain text
- [ ] T040 [US2] Create `server/queues/tasks/InboundEmailTask.test.ts` with the idempotency test from SC-009: deliver the same provider message twice concurrently and assert exactly one page exists. Add a test that a terminal row is not reprocessed, and a test that the failure handler does not overwrite a successful terminal outcome (quickstart Automated checks)
- [ ] T041 [P] [US2] Add tests to `server/routes/api/documents/documents.test.ts` for `documents.inboundEmailOriginal`: readers receive the `message/rfc822` body with the required headers, and users who cannot read the page receive 404

### Implementation for User Story 2

- [ ] T042 [US2] Implement the sender match in `server/models/helpers/InboundEmailHelper.ts` (`matchSender`): case-insensitive exact equality on `User.email` among active users (`suspendedAt` null, not deleted) in the address's team only (FR-020). Return `senderUserId` and nothing for unknown senders
- [ ] T043 [P] [US2] Create `server/utils/inboundEmail/toProsemirror.ts` that converts HTML with `DocumentConverter.htmlToProsemirror`, falls back to escaped plain-text paragraphs when there is no HTML part, and applies `sanitizeUrl` to link and image values (AGENTS.md security rule)
- [ ] T044 [US2] Create `server/commands/inboundEmailFiler.ts` that creates a published top-level document with `server/commands/documentCreator.ts`, using the message subject as the title. Attribute the page to the sender when the sender can create pages in the collection (FR-021). Store `Document.sourceMetadata.inboundEmail` (`messageId`, `senderId`, `senderName`) per `data-model.md` `Document.sourceMetadata`, and set the event `data.source` to `email` (FR-039)
- [ ] T045 [US2] Add attachment handling to `server/commands/inboundEmailFiler.ts`. Store attachments within `FILE_STORAGE_UPLOAD_MAX_SIZE` through `attachmentCreator` with the `DocumentAttachment` preset, list them at the end of the content, skip oversize attachments without truncation and record the skip in the log `reason`. Store `cid:` embedded images as page attachments (FR-011, FR-012)
- [ ] T046 [US2] Add linked-image copying to `server/commands/inboundEmailFiler.ts`. Accept only absolute `http` and `https` URLs with a hostname before queuing (AGENTS.md attachment rule). Fetch through `server/utils/fetch.ts` with a 5-second timeout per image, a 15-second total cap and a byte limit enforced while reading. Keep the original link when a fetch fails (FR-012, FR-013, research R20)
- [ ] T047 [US2] Wire the `new` purpose in `server/queues/tasks/InboundEmailTask.ts` to `inboundEmailFiler`. Set `documentId` on the row (`data-model.md` `InboundMessage.outcome` terminal `Filed`), and record `senderUserId` and `actingUserId`. Return the terminal `Unknown sender` or `Address turned off` outcome for business drops
- [ ] T048 [US2] Store the original message on the page path in `server/commands/inboundEmailFiler.ts` by keeping data-model.md `InboundMessage.rawStorageKey` set while the page exists (research R4, FR-014). Do not create an `Attachment` row for it
- [ ] T049 [US2] Add `documents.inboundEmailOriginal` in `server/routes/api/documents/documents.ts`. Check `read` on the page with the existing document policy in `server/policies/document.ts`, stream the stored file as `message/rfc822` with `Content-Disposition: attachment; filename="<safe-name>.eml"`, `Cache-Control: private, no-store` and `X-Content-Type-Options: nosniff`. Return 404 when the file is missing or the caller cannot read the page (contract `inbound-email-management-api.md`)
- [ ] T050 [P] [US2] Create `server/emails/templates/InboundEmailFiledEmail.tsx` with the page title and a link. The template's `beforeSend` reloads the recipient and returns false when the user is missing or suspended (research R16). Send to the sender's account email after each filed message (FR-025)
- [ ] T051 [US2] Add the "View original message" action to the document menu under `app/scenes/Document/` (locate the existing header menu). Show it to users who can read the page and call `documents.inboundEmailOriginal`. Use `handleViewOriginal` and an accessible menu item
- [ ] T052 [US2] Pass `sourceMetadata.inboundEmail` through the document presenter in `server/presenters/document.ts` (already returned) and type it on the client document model in `app/models/Document.ts` so the UI can read it

**Checkpoint**: User Story 2 works end to end. Forwarded mail creates a page, the sender receives a confirmation, and the original message is viewable only by readers of the page.

---

## Phase 5: User Story 3 - Reply to a comment notification from the mail client (Priority: P1)

**Goal**: A reply from a member's account email to a comment notification posts a comment in the same thread, with quoted text and signature removed. Notification threading headers are unchanged.

**Independent Test**: Trigger a comment notification for a member, reply from that member's account email with reply text plus a quoted message and a signature, and confirm a single new comment contains only the reply text, attributed to the member.

### Tests for User Story 3

- [ ] T053 [P] [US3] Create `server/utils/inboundEmail/stripReply.test.ts` with Gmail, Outlook and Apple Mail reply fixtures covering `>` quoting, reply headers ("On ... wrote:", "-----Original Message-----", `From:`/`Sent:`/`Subject:` blocks), and signatures after `-- ` or `--`. Include an HTML reply where `blockquote` is removed first (research R17)
- [ ] T054 [P] [US3] Create `server/commands/commentCreator.test.ts` covering the extracted rules: commenting disabled or not allowed, the anchor and text handling, and notification scheduling, with the route behavior unchanged
- [ ] T055 [P] [US3] Create `server/emails/templates/CommentCreatedEmail.test.ts` covering `Reply-To` set to the thread reply address when the feature is on, the unchanged commenter-address rule when it is off, and unchanged `Message-ID` and `References` (FR-031)
- [ ] T056 [P] [US3] Create `server/emails/templates/CommentMentionedEmail.test.ts` covering the same `Reply-To` rule and the unchanged headers
- [ ] T057 [US3] Extend `server/queues/tasks/InboundEmailTask.test.ts` with reply cases: `Replied` on success, a resolved thread is reopened before the comment is added (FR-030), `Dropped` with "Commenting is not allowed" (FR-029), `Unknown sender`, `Failed` for a deleted thread or comment, and `Dropped` when the feature is off for the workspace

### Implementation for User Story 3

- [ ] T058 [P] [US3] Create `server/utils/inboundEmail/stripReply.ts` implementing the removal order from research R17: `>` lines, reply headers and everything after them, then a trailing signature delimited by `-- ` or `--`. For HTML, remove `blockquote` elements before text extraction
- [ ] T059 [US3] Extract the body of `comments.create` into `server/commands/commentCreator.ts` (permission check through `commentingEnabled` and `authorize(user, "comment", document)`, text parsing, anchors, notification scheduling) and accept the actor as an argument. Update the existing route in `server/routes/api/comments/comments.ts` to call it with no behavior change (research R18)
- [ ] T060 [US3] Implement the `reply` purpose in `server/queues/tasks/InboundEmailTask.ts`. Resolve the thread from the HMAC token (`InboundEmailHelper`), confirm the document still exists, match the sender (`matchSender`), strip the reply with `stripReply`, and call `commentCreator`. Reopen a resolved root comment in the same transaction (FR-030). Set `replyCommentId` and `commentId` on the row (`data-model.md` `InboundMessage.commentId`)
- [ ] T061 [US3] Set `sourceMetadata.inboundEmail` on the created comment with `messageId`, `senderId` and `senderName` (`data-model.md` `Comment.sourceMetadata`) and record `data.source = "email"` on the comment event (FR-039)
- [ ] T062 [US3] Update `server/emails/templates/CommentCreatedEmail.tsx` so `Reply-To` is the thread reply address when the feature is on for the workspace (research R9, contract `comment-reply-address.md`). Keep the existing commenter-address rule when it is off
- [ ] T063 [P] [US3] Update `server/emails/templates/CommentMentionedEmail.tsx` with the same `Reply-To` rule as T062. Keep `Message-ID` and `References` unchanged (FR-031)

**Checkpoint**: User Story 3 works. Replies from the mail client post comments in the thread, and existing notifications keep their headers.

---

## Phase 6: User Story 4 - Add an email to an existing page (Priority: P2)

**Goal**: Mail sent to `<address>+<page>` is appended to the bottom of the page under a dated heading, and existing content is never changed.

**Independent Test**: Note a read-only page's id, send mail to `<collection-address>+<id>` and confirm the existing content is unchanged, a dated section with the subject is appended at the bottom, and the confirmation quotes the paragraph above.

### Tests for User Story 4

- [ ] T064 [US4] Create `server/commands/inboundEmailAppender.test.ts` covering: append by the 10-character URL id and by the full slug to the same page, append to a read-only page in another collection, an append that never changes existing content (FR-040), a missing or unreadable target that files as a new page with the same response (FR-019), and the locked read of the collaborative state under a concurrent first-editor initialization (AGENTS.md collaboration rule)
- [ ] T065 [US4] Extend `server/emails/templates/InboundEmailFiledEmail.test.ts` with the append confirmation: the quoted paragraph above the new section is included and the `beforeSend` check still applies

### Implementation for User Story 4

- [ ] T066 [US4] Add `resolvePageReference` to `server/models/helpers/InboundEmailHelper.ts`, accepting a 10-character URL id or a full slug and returning the loaded document's `id` for all later queries (AGENTS.md slug rule)
- [ ] T067 [US4] Create `server/commands/inboundEmailAppender.ts`: take `LOCK.NO_KEY_UPDATE` on the document with `lock.of` set to the document model, read the collaborative state under the lock and hold it through the save, then append a heading with the sent date (formatted in the workspace timezone, located in the team model per research R11) and the subject, followed by the converted body, using `DocumentHelper.applyToState` (research R11)
- [ ] T068 [US4] Authorize appends by the sender's read access to the page and not by editing settings (FR-018, FR-019). Record the sender as the author of the append (FR-021) and set `data.source = "email"` on the revision event (FR-039)
- [ ] T069 [US4] Wire the `append` purpose in `server/queues/tasks/InboundEmailTask.ts`. Fall back to filing a new page in the address's collection when the target does not exist or cannot be read, with a response that does not reveal whether the page exists (FR-019). Set `Added to page` and `documentId` on success
- [ ] T070 [US4] Update `server/emails/templates/InboundEmailFiledEmail.tsx` for appends: include the title, a link to the page and the paragraph immediately above the new section (FR-025)

**Checkpoint**: User Story 4 works. Appends never change existing content and the confirmation quotes the paragraph above.

---

## Phase 7: User Story 5 - Viewers forward mail on behalf of the address owner (Priority: P2)

**Goal**: A viewer who can read but not create pages sends mail to the address. The page is filed as the address owner, and the header reads "Sent by <name> via email".

**Independent Test**: As a viewer of the collection, send mail to its address. Confirm a page is created as the address owner, the header names the viewer, and the viewer's attribution appears in history.

### Tests for User Story 5

- [ ] T071 [US5] Extend `server/commands/inboundEmailFiler.test.ts` with viewer cases: the page creator is the active address owner, the `Sent by <viewer> via email` attribution is stored (FR-022), and an inactive owner produces `Address turned off` with a reason and no page (spec User Story 5 scenario 3)
- [ ] T072 [US5] Extend `server/commands/inboundEmailAppender.test.ts` with a viewer append: the append is recorded as made by the viewer when the viewer can read the page (spec User Story 5 scenario 2)

### Implementation for User Story 5

- [ ] T073 [US5] Implement the owner fallback in `server/commands/inboundEmailFiler.ts`: when the sender can see but cannot create pages, create the page as data-model.md `CollectionInboundAddress.createdById` only while that user is still an active collection manager. Otherwise record `Address turned off` with a reason (FR-022, research R10)
- [ ] T074 [US5] Store the viewer's `senderName` and `senderId` in `Document.sourceMetadata.inboundEmail` for owner-created pages (`data-model.md` `Document.sourceMetadata`) so the header can name the viewer
- [ ] T075 [US5] Add the "Sent by <name> via email" header to `app/scenes/Document/` (locate the document header). Show it on every email-created page (FR-023) and use the viewer name in the owner-created case (FR-022). Use full sentences and US English

**Checkpoint**: User Story 5 works. Viewers can forward mail, and the header and history show who sent it.

---

## Phase 8: User Story 6 - Check the delivery log (Priority: P2)

**Goal**: A collection manager sees the last 30 days of messages with outcome, mail checks and a link to the result. Viewers and non-members cannot see the log.

**Independent Test**: Send one message that files, one from an unknown sender and one to a turned-off address. Confirm the log shows each outcome. Confirm a viewer and a non-member cannot see the log.

### Tests for User Story 6

- [ ] T076 [P] [US6] Create `server/policies/inboundMessage.test.ts` covering read for collection managers and workspace admins only, with viewers and non-members denied (FR-038)
- [ ] T077 [P] [US6] Create `server/queues/tasks/CleanupOldInboundMessagesTask.test.ts` covering deletion of rows older than 30 days, deletion of the raw message for dropped and failed rows, retention of raw messages for filed rows whose page still exists, and `rawStorageKey` set to null once purged (`data-model.md` `InboundMessage.rawStorageKey`)
- [ ] T078 [US6] Extend `server/routes/api/inboundEmails/inboundEmails.test.ts` with `inboundMessages.list`: 30-day window, limit capped at 100, `receivedAt` descending order, `403` for viewers, `404` for non-members, and that failed mail checks are shown while the message is still filed (FR-034, SC-008)

### Implementation for User Story 6

- [ ] T079 [P] [US6] Create `server/policies/inboundMessage.ts` allowing read only to collection managers and workspace admins (FR-038)
- [ ] T080 [P] [US6] Create `server/presenters/inboundMessage.ts` with the fields in the contract (`id`, `receivedAt`, `purpose`, `sender`, `senderName`, `subject`, `outcome`, `reason`, `mailChecks`, `documentUrl`, `commentUrl`). Show `sender` to managers and admins only, and include the URLs only when the caller can still read the target (contract `inbound-email-management-api.md`)
- [ ] T081 [US6] Add `inboundMessages.list` to `server/routes/api/inboundEmails/inboundEmails.ts`. Combine the collection filter and the 30-day window with `Op.and` so each condition applies (AGENTS.md Sequelize rule). Cap `limit` at 100 and order by `receivedAt` descending
- [ ] T082 [US6] Record `mailChecks` on every row, including `Unknown sender`, `Address turned off` and `Dropped` outcomes, and keep the checks from changing the outcome (`data-model.md` `InboundMessage.mailChecks`). Use user-safe `reason` strings for each outcome (`data-model.md` `InboundMessage.reason`)
- [ ] T083 [US6] Create `server/queues/tasks/CleanupOldInboundMessagesTask.ts` that deletes rows with `receivedAt` older than 30 days and removes raw storage first for dropped and failed rows. Register it with the existing cron task list (research R15)
- [ ] T084 [P] [US6] Create `app/models/InboundMessage.ts` as the client model for log entries
- [ ] T085 [US6] Add the delivery log to the collection settings or Overview under `app/scenes/Collection/`. Show time, sender, subject, outcome, mail checks and a page link in a table with pagination, and hide it from viewers. Use `handleLoadMore` and accessible table markup. Add the fetch to `app/stores/InboundEmailAddressesStore.ts` or a sibling store with `CoalescedFetch`

**Checkpoint**: User Story 6 works. Managers can diagnose drops and the log is removed after 30 days.

---

## Phase 9: User Story 7 - Operator enables inbound email on a self-hosted instance (Priority: P3)

**Goal**: An operator enables inbound email with environment settings only. The feature stays off until the provider and domain are set.

**Independent Test**: On a fresh instance with no inbound settings, confirm the feature is off. Set the provider and domain, send a test message and confirm a page is filed. Send a notification with a bad signature and confirm it is rejected.

### Tests for User Story 7

- [ ] T086 [P] [US7] Extend `server/utils/inboundEmail/providers/ses.test.ts` with the `SubscriptionConfirmation` flow and a check that no topic ARN is required (FR-043)
- [ ] T087 [US7] Extend `server/routes/api/inboundEmails/inboundEmails.test.ts` with the operator scenarios: feature off and both webhooks return 404 when no provider is set, and a bad signature creates no row (quickstart Scenario 7)

### Implementation for User Story 7

- [ ] T088 [US7] Validate the settings in `server/env.ts`: the provider must be `ses` or `mailgun`, the domain is required when a provider is set, and the matching provider's credentials are required. Require `INBOUND_EMAIL_ROLLOUT_TEAM_IDS` only for cloud (FR-041, FR-042, research R14)
- [ ] T089 [US7] Add the operator setup section to the existing self-hosted environment documentation under `docs/` (edit the existing file; do not create a new Markdown file). Cover the variables, the SES and Mailgun steps, and that rotating `SECRET_KEY` invalidates reply addresses (contract `comment-reply-address.md`)
- [ ] T090 [US7] Confirm the client hides the feature when the availability flag is false (T033) and add a regression test for that case in `app/scenes/Collection/` (spec User Story 7 scenario 1)

**Checkpoint**: User Story 7 works. Operators can enable the feature with settings only, and unauthenticated notifications are rejected.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Verification and cleanup across all stories

- [ ] T091 [P] Add JSDoc (description, `@param`, `@return`, `@throws` where applicable) to every exported function and class in the new server files under `server/utils/inboundEmail/`, `server/commands/inboundEmail*.ts`, `server/models/helpers/InboundEmailHelper.ts` and `server/queues/tasks/InboundEmail*.ts` (AGENTS.md documentation rule)
- [ ] T092 [P] Confirm no new Markdown file was created outside `specs/001-inbound-email/` (AGENTS.md rule), and that new exports use named exports placed at the top of each file
- [ ] T093 Run `yarn lint`, `yarn format` and `yarn tsc` and fix any findings in the changed files
- [ ] T094 Run the automated checks from `quickstart.md` (`yarn test server/utils/inboundEmail`, and the command, task, template and route test files listed there)
- [ ] T095 Run the `verify-outline` workflow to capture screenshots of the collection address panel, the page header and the delivery log (quickstart End-to-end evidence)
- [ ] T096 Walk through quickstart Scenarios 1 to 7 and record any scenario that does not pass

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies, can start immediately
- **Foundational (Phase 2)**: Depends on Setup. Migrations (T005 to T007) run in order. BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational
  - US1 (address management) is the MVP and is needed by US2, US4, US5 and US6 for addresses
  - US2 depends on US1 (an address must exist) and on the shared sender match (T042)
  - US3 depends only on Foundational and the shared helpers, so it can run in parallel with US2
  - US4 depends on US2 (filer and confirmation template)
  - US5 depends on US2 and US4
  - US6 depends on the outcomes written by US2 to US5
  - US7 depends on Foundational and can run in parallel with the others
- **Polish (Final Phase)**: Depends on all desired stories

### Story Dependencies

| Story | Depends on | Notes |
|-------|------------|-------|
| US1 (P1) | Foundational | Independent MVP |
| US2 (P1) | US1, Foundational | Uses the address rows created by US1 |
| US3 (P1) | Foundational | Independent of US1 and US2 |
| US4 (P2) | US2 | Reuses the filer, the confirmation template and the sender match |
| US5 (P2) | US2, US4 | Changes the owner fallback in the filer and appender |
| US6 (P2) | US2, US3, US4 | Reads outcomes written by the other stories |
| US7 (P3) | Foundational | Mostly configuration and verification |

### Within Each User Story

- Tests are written alongside or before the code they cover
- Models before services, services before routes, routes before UI
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T001 to T004 can run in parallel
- Foundational models and helpers: T008, T009, T011 can run in parallel. Provider and parsing modules T012 to T015 can run in parallel. Foundational tests T021 to T024 can run in parallel
- US1: T026 and T027 in parallel, then T029 and T034 in parallel
- US2: T037, T038, T041 and T043 in parallel, T050 in parallel with the filer work
- US3: T053 to T056 in parallel, T058 in parallel with T059, T063 in parallel with T062
- US4: T064 and T065 can be drafted while T066 and T067 are built
- US6: T076, T077, T079, T080 and T084 in parallel
- US3 can run alongside US2 once Foundational is complete

---

## Parallel Example: User Story 2

```bash
# Tests and independent modules together:
Task: "Create server/utils/inboundEmail/toProsemirror.test.ts (T037)"
Task: "Create server/emails/templates/InboundEmailFiledEmail.test.ts (T038)"
Task: "Create server/utils/inboundEmail/toProsemirror.ts (T043)"
Task: "Create server/emails/templates/InboundEmailFiledEmail.tsx (T050)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: manager and viewer checks from User Story 1
5. Demo or deploy if ready

### Incremental Delivery

1. Setup + Foundational: ingestion and provider authentication work, but nothing is filed yet
2. Add User Story 1: addresses can be created and managed
3. Add User Story 2: forwarded mail files pages (first end-to-end value)
4. Add User Story 3: comment replies by email (the second P1 capability)
5. Add User Stories 4 and 5: appends and viewer forwarding
6. Add User Story 6: delivery log and retention
7. Add User Story 7 and Polish: operator setup and verification

### Parallel Team Strategy

1. Team completes Setup and Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1, then User Story 2
   - Developer B: User Story 3
   - Developer C: User Story 7 and the admin switch
3. Stories 4, 5 and 6 follow once US2 is merged

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map each task to a user story for traceability
- Each story is independently completable and testable at its checkpoint
- Test tasks are included because plan.md and quickstart.md require them. They are not an optional add-on
- Tasks name the file to change. Where a file is shared by several tasks (for example `inboundEmailFiler.ts`, `InboundEmailTask.ts`, `inboundEmails.ts`), those tasks are sequential and are not marked [P]
- Additions beyond the plan's file list: `InboundEmailRetrySweepTask.ts` (T019, from the contract's retry sweep), `server/presenters/inboundEmailAddress.ts` and `server/presenters/inboundMessage.ts` (presenters required by AGENTS.md), `server/policies/inboundMessage.test.ts`, and the `documents.inboundEmailOriginal` action in the existing documents router (contract)
- Decision: the operator guide is added to an existing file under `docs/`, not a new Markdown file (AGENTS.md)
- Decision: the team-level switch (T032) is placed in User Story 1 because FR-007 is part of collection addresses
- Avoid: vague tasks, same-file conflicts without sequencing, and cross-story dependencies beyond those listed above
