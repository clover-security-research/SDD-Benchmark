---

description: "Task list for Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (provider-webhooks.md, collections-api.md, addressing-and-email.md), quickstart.md

**Tests**: The spec does not ask for TDD, but plan.md (Testing) and quickstart.md (Automated checks) require collocated Vitest tests for signature rejection, idempotency, access denial, private storage and SSRF refusal. Test tasks are therefore included, placed before the implementation they cover. Any server test using `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US6)
- Constrained fields cite `data-model.md` and the exact `Entity.field`; the canonical constraint is not restated unless the task narrows it.

## Path Conventions

Web-application monorepo (see plan.md Project Structure): new plugin in `plugins/inbound-email/` (`server/`, `client/`, `shared/`), core extensions in `server/models`, `server/migrations`, `server/policies`, `server/presenters`, `server/emails/templates`, `shared/`, and `app/`. Every exported function and class gets JSDoc, named exports only, no `any`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton and configuration

- [ ] T001 Create plugin manifest `plugins/inbound-email/plugin.json` (id, name, priority, description) following `plugins/webhooks/plugin.json`
- [ ] T002 [P] Create operator environment class in `plugins/inbound-email/server/env.ts` with the variables listed under "Environment" in `contracts/provider-webhooks.md`; the feature is active only when both provider and domain are set; expose an `isActive` helper
- [ ] T003 [P] Create shared constants in `plugins/inbound-email/shared/constants.ts`: outcome and reason codes from `contracts/addressing-and-email.md`, address token length and regex, 30-day retention
- [ ] T004 Create `plugins/inbound-email/server/index.ts` registering the API router, tasks and (client) hooks via `PluginManager.add`, returning early when the feature is inactive; stub `plugins/inbound-email/client/index.tsx`
- [ ] T005 [P] Add `TeamPreference.InboundEmail` (default `true`) per `data-model.md` `TeamPreference.InboundEmail` to the preference enum and defaults in `shared/types.ts` (and the preference type map used by `server/models/Team.ts`), plus event names `collections.email_enabled`, `collections.email_regenerated`, `collections.email_disabled` in the server event types

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, policies, addressing, sender resolution and the shared inbound pipeline that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data model

- [ ] T006 Create migration for `collection_email_addresses` in `server/migrations/` (via `yarn sequelize migration:create`), implementing `data-model.md` `CollectionEmailAddress.token`, `CollectionEmailAddress.retiredAt`, `CollectionEmailAddress.lastReceivedAt` and `CollectionEmailAddress.createdById` with the partial unique index on `collectionId` where `retiredAt IS NULL` and the unique `token` index over all rows
- [ ] T007 Create migration for `inbound_messages` in `server/migrations/` implementing `data-model.md` `InboundMessage.kind`, `InboundMessage.provider`, `InboundMessage.outcome`, `InboundMessage.subject`, `InboundMessage.checks` and `InboundMessage.flagged`, with the unique (`recipient`, `messageId`) index, the (`collectionId`, `createdAt` desc) index and the `createdAt` index; use `CREATE INDEX CONCURRENTLY` conventions per AGENTS.md if needed
- [ ] T008 Create migration adding `data-model.md` `Document.emailSource` and `data-model.md` `Comment.source` columns to `documents` and `comments` in `server/migrations/`
- [ ] T009 [P] Create model `server/models/CollectionEmailAddress.ts` (token per `data-model.md` `CollectionEmailAddress.token`, active/retired scopes, associations to Team, Collection, User; token generator using `crypto.randomInt`, 10 characters per R6) and register it in `server/models/index.ts`
- [ ] T010 [P] Create model `server/models/InboundMessage.ts` (fields per `data-model.md` `InboundMessage.outcome`, `InboundMessage.checks`, `InboundMessage.subject`; truncation of subject is the narrowing: truncate on set) and register it in `server/models/index.ts`
- [ ] T011 [P] Add `emailSource` (`data-model.md` `Document.emailSource`; always replaced, never mutated in place) to `server/models/Document.ts` and `source` (`data-model.md` `Comment.source`) to `server/models/Comment.ts`
- [ ] T012 [P] Add `server/models/CollectionEmailAddress.test.ts` covering token format and uniqueness, single active address per collection, retired tokens never reused or resolvable; add factories `buildCollectionEmailAddress` and `buildInboundMessage` to `server/test/factories.ts`

### Policies and presenters

- [ ] T013 Add abilities `readEmailAddress` (anyone who can read the collection), `manageEmailAddress` (manage/update on the collection) and `readEmailLog` (manager only) to `server/policies/collection.ts`, with tests in `server/policies/collection.test.ts` for viewer, guest, non-member and manager
- [ ] T014 [P] Extend `server/presenters/collection.ts` with `emailAddress` (`string | null`, only when `readEmailAddress` passes and the feature is active for the team, per `contracts/collections-api.md`), `server/presenters/document.ts` with `emailSource` (`senderName`, `sentAt`, readers only) and `server/presenters/comment.ts` with `source`

### Addressing and sender resolution

- [ ] T015 [P] Implement address generation and parsing in `plugins/inbound-email/server/helpers/addressing.ts` per `contracts/addressing-and-email.md` and R6 and R8: collection, append (`+<page id or slug>`) and reply (`reply+<threadId>.<mac>`) grammar, case-insensitive, token-only lookup, constant-time MAC verification before any DB access; test in `plugins/inbound-email/server/helpers/addressing.test.ts` including tampered, truncated and case-rewritten tokens
- [ ] T016 [P] Implement sender resolution in `plugins/inbound-email/server/helpers/senderResolver.ts`: parse From (display name ignored), case-insensitive match on `users.email` within the address's `teamId`, exclude suspended and deleted users; test in `plugins/inbound-email/server/helpers/senderResolver.test.ts` including cross-workspace non-match
- [ ] T017 [P] Implement `plugins/inbound-email/server/helpers/metrics.ts` (`inbound_email.received|filed|dropped` tagged by provider and reason, processing time) and a logging helper that always adds `requestId` and `messageId` (FR-036)

### Shared pipeline

- [ ] T018 Implement `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts` as a `BaseTask` (3 attempts, exponential backoff): re-check the fetch allow-list on any location, parse with `mailparser`, enforce `INBOUND_EMAIL_MAX_MESSAGE_SIZE` and `INBOUND_EMAIL_MAX_ATTACHMENTS` while consuming, collect and de-duplicate recipients per R17, detect automated mail per R18, claim an `InboundMessage` row per (recipient, Message-ID) so retries create no duplicates and terminal rows return without side effects, dispatch per recipient kind to the story commands (T029, T037, T045), and record outcome, reason and checks; parse failures end `failed` with reason `parse_error`
- [ ] T019 [P] Implement authorized-location message retrieval in `plugins/inbound-email/server/providers/fetchMessage.ts` per R5: host allow-list (built-in provider hosts plus `INBOUND_EMAIL_FETCH_ALLOWED_HOSTS`), credentials only to provider hosts, no cross-host redirects, hard byte cap while streaming, SSRF agent honoring `ALLOWED_PRIVATE_IP_ADDRESSES`; test in `plugins/inbound-email/server/providers/fetchMessage.test.ts` for disallowed host, credential leakage, redirect and oversize
- [ ] T020 [P] Implement `plugins/inbound-email/server/helpers/emailToContent.ts` converting HTML via `DocumentConverter.htmlToProsemirror` (plain text to paragraphs), neutralizing hostile content as HTML imports do, plain-text-only subject, empty subject default "Untitled", title truncated to the document title limit, whitespace-only body with attachments allowed; test in `plugins/inbound-email/server/helpers/emailToContent.test.ts`
- [ ] T021 [P] Implement private email-derived storage helper in `plugins/inbound-email/server/helpers/storeEmailFiles.ts`: attachments within `FILE_STORAGE_UPLOAD_MAX_SIZE` and the original `.eml` (`contentType: message/rfc822`) as `Attachment` rows with `AttachmentPreset.DocumentAttachment`, private ACL and `documentId` set (R14), oversized ones skipped and recorded with reason `oversized_attachment`; `cid:` images stored and rewritten to attachment redirect URLs; file blocks appended at the end of content; test in `plugins/inbound-email/server/helpers/storeEmailFiles.test.ts` asserting no public ACL
- [ ] T022 [P] Implement SSRF-safe remote image copy in `plugins/inbound-email/server/helpers/copyRemoteImages.ts` per R13 (`FileStorage.storeFromUrl`, images only, size limits, private hosts only via `ALLOWED_PRIVATE_IP_ADDRESSES`, failures leave the original link); test in `plugins/inbound-email/server/helpers/copyRemoteImages.test.ts` refusing loopback, private, link-local and redirect-to-private destinations
- [ ] T023 Implement `plugins/inbound-email/server/providers/index.ts` dispatching the enabled provider and a shared `enqueueInbound` function that enqueues `ProcessInboundMessageTask` from `afterCommit`-safe, non-fatal code with a bounded raw payload; unauthentic requests must reach no code that stores or enqueues anything

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Forward an email into a collection (Priority: P1) 🎯 MVP

**Goal**: A message to a collection address becomes a published top-level page with attachments, images, attribution, original message and a confirmation.

**Independent Test**: With an address row created by factory, POST a signed Mailgun payload (HTML body, PDF, `cid:` image) from a known user; verify page, file blocks, private `.eml`, "Sent by … via email" and confirmation email. Also verify viewer filing and unknown sender behavior.

### Tests for User Story 1

- [ ] T024 [P] [US1] Mailgun webhook tests in `plugins/inbound-email/server/api/inbound.test.ts`: wrong signature, timestamp over 24 hours, replayed token (200, no effect), valid request enqueues once
- [ ] T025 [P] [US1] Command test `plugins/inbound-email/server/commands/fileInboundEmail.test.ts`: creator is sender when they can add pages; viewer/guest filing as `CollectionEmailAddress.createdById` with real sender in `Document.emailSource`; `creator_unavailable` drop; unknown sender, no collection access, deleted/archived collection and workspace-off drops; oversized attachment skipped; duplicate Message-ID creates one page; no confirmation to unknown senders or for automated mail
- [ ] T026 [P] [US1] Test `documents.emailOriginal` in `plugins/inbound-email/server/api/documentEmail.test.ts`: reader gets a signed redirect, non-reader gets 404, document without email source gets 404

### Implementation for User Story 1

- [ ] T027 [US1] Implement Mailgun verification in `plugins/inbound-email/server/providers/mailgun.ts` per R4 (HMAC-SHA256 of `timestamp + token`, `timingSafeEqual`, 24-hour window, small future skew, Redis replay key on `Redis.ephemeralClient` for 24 hours), mapping `recipient`, `sender`, `from`, `subject`, `Message-Id`, `body-mime` or `message-url` and SPF/DKIM results to the task input
- [ ] T028 [US1] Implement `POST /api/inboundEmail.mailgun` in `plugins/inbound-email/server/api/inbound.ts` and its zod schema in `plugins/inbound-email/server/api/schema.ts` per `contracts/provider-webhooks.md`: no cookie or API-key auth, per-IP `rateLimiter`, body cap while streaming, 406 for bad signature or stale timestamp, 200 for replay; mount in `plugins/inbound-email/server/index.ts`
- [ ] T029 [US1] Implement `plugins/inbound-email/server/commands/fileInboundEmail.ts` per R11 and R12: collection checks (`readCollection`), creator selection, `documentCreator` with `publish: true`, no parent, converted content, files from T021, images from T022, `sourceMetadata` and `Document.emailSource`; use a transaction and schedule the confirmation and any optional background work from `afterCommit`, non-fatal
- [ ] T030 [P] [US1] Create `server/emails/templates/InboundEmailConfirmationEmail.tsx` (a `BaseEmail`): sent only to the matched user's account email, page title and link, optional preceding-paragraph excerpt only when the sender can read it; never for automated mail, replies or unknown senders (contract `addressing-and-email.md`); add a template test following `server/emails/templates/NotificationEmails.test.ts`
- [ ] T031 [US1] Implement `documents.emailOriginal` in `plugins/inbound-email/server/api/documentEmail.ts` per `contracts/collections-api.md`: authorize `read` on the document, 404 without email source or access, redirect to the short-lived signed URL of the stored `.eml`
- [ ] T032 [P] [US1] Add page header attribution "Sent by <person> via email" in `app/scenes/Document/components/DocumentMeta.tsx` using `emailSource` from the presenter, and a "View original message" item in `app/menus/DocumentMenu.tsx` that calls `documents.emailOriginal`; add the field to `app/models/Document.ts`
- [ ] T033 [US1] Update `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts` dispatch to call `fileInboundEmail`, update `CollectionEmailAddress.lastReceivedAt`, and ensure the page and activity events match the equivalent in-app action (FR-034)

**Checkpoint**: User Story 1 works end to end with Mailgun and is testable independently (addresses created by factory)

---

## Phase 4: User Story 2 - Set up and manage a collection address (Priority: P1)

**Goal**: Managers enable, regenerate and disable the address; everyone who can see the collection can copy it.

**Independent Test**: As manager enable, copy, regenerate (old token dropped), disable; as viewer see copy only; as outsider the address is not disclosed.

### Tests for User Story 2

- [ ] T034 [P] [US2] API tests in `plugins/inbound-email/server/api/collectionEmail.test.ts`: enable is idempotent, regenerate retires and creates in one transaction, disable retires, non-manager 403, no-access 404 with no disclosure, feature inactive returns 400 `inbound_email_unavailable`, events recorded, mail to a retired token ends `address_off`

### Implementation for User Story 2

- [ ] T035 [US2] Implement `collections.enableEmail`, `collections.regenerateEmail`, `collections.disableEmail` in `plugins/inbound-email/server/api/collectionEmail.ts` with zod schemas in `plugins/inbound-email/server/api/schema.ts`, `auth` (API and APP), `rateLimiter`, `transaction`, policy `manageEmailAddress`, and events (FR-035) following `contracts/collections-api.md`; mount in `plugins/inbound-email/server/index.ts`
- [ ] T036 [US2] Make address resolution in `ProcessInboundMessageTask` (`plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts`) treat retired rows, deleted or archived collections and the team preference off as outcome `address_off` immediately, with no content and no disclosure (FR-002, FR-033)
- [ ] T037 [P] [US2] Add `CollectionEmailMenu` in `plugins/inbound-email/client/components/CollectionEmailMenu.tsx` (copy address with the text "Anyone who can see this collection can send email here"; turn on, regenerate and turn off for managers only) and wire into `app/menus/CollectionMenu.tsx` through the plugin hook mechanism; add `emailAddress` to `app/models/Collection.ts`
- [ ] T038 [P] [US2] Add `EmailFooter` "Send email to this collection" in `plugins/inbound-email/client/components/EmailFooter.tsx`, shown on the collection Overview tab in `app/scenes/Collection/` only when `emailAddress` is present
- [ ] T039 [P] [US2] Add the workspace toggle for `TeamPreference.InboundEmail` (admin only) in `app/scenes/Settings/Features.tsx` if present, otherwise `app/scenes/Settings/Preferences.tsx`, and enforce the cloud feature flag per R16 in `plugins/inbound-email/server/env.ts`

**Checkpoint**: Stories 1 and 2 both work through the real management API and UI

---

## Phase 5: User Story 3 - Reply to a comment notification by email (Priority: P2)

**Goal**: Replying to a comment notification posts a cleaned reply into the thread as the replying user.

**Independent Test**: Trigger a comment notification, assert `Reply-To` is `reply+…`, deliver a reply with a quoted tail, and verify the cleaned reply in the thread by the sender, reopening a resolved thread.

### Tests for User Story 3

- [ ] T040 [P] [US3] Template tests in `server/emails/templates/NotificationEmails.test.ts` (extend): reply address present when the feature is active, absent when inactive or the team preference is off, `Message-ID` and `References` unchanged, subscription check in `beforeSend` still returns false for unsubscribed recipients
- [ ] T041 [P] [US3] Test `plugins/inbound-email/server/helpers/replyText.test.ts` for quoted-text patterns, signature delimiter, mobile signatures, HTML-only quote selectors and empty results
- [ ] T042 [P] [US3] Test `plugins/inbound-email/server/commands/replyInboundEmail.test.ts`: posts as sender, forwarded-notification colleague, cannot-comment and cannot-see drop with `cannot_comment`, `empty_reply`, `thread_missing`, `bad_token`, resolved thread reopened, DMARC fail sets `InboundMessage.flagged` and still posts, feature-off drop, no confirmation sent

### Implementation for User Story 3

- [ ] T043 [P] [US3] Implement `plugins/inbound-email/server/helpers/replyText.ts` per R7 (new in-plugin helper; no existing reply parser exists in the repo)
- [ ] T044 [US3] Add thread reply address generation (`reply+<threadId>.<mac>`, root is the parent comment id if present else the comment id) to `plugins/inbound-email/server/helpers/addressing.ts` and expose it for core templates through a small exported function
- [ ] T045 [US3] Implement `plugins/inbound-email/server/commands/replyInboundEmail.ts`: verify token, load thread, require current ability to comment on the document, strip quoted text, convert to comment content, create through the existing comment creation path so events, notifications and websockets match in-app (FR-034), set `Comment.source` to `email` (`data-model.md` `Comment.source`), reopen resolved threads (FR-024), set reason `reopened_thread`
- [ ] T046 [US3] Set `replyTo` to the thread reply address when the feature is active for the team in `server/emails/templates/CommentCreatedEmail.tsx`, `server/emails/templates/CommentMentionedEmail.tsx` and `server/emails/templates/GroupCommentMentionedEmail.tsx`, falling back to the existing actor reply-to otherwise; leave Message-ID and References untouched
- [ ] T047 [US3] Wire the `reply` kind into `ProcessInboundMessageTask` dispatch in `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts`
- [ ] T048 [P] [US3] Show an email marker on comments with `source` equal to `email` in `app/components/Comments/` (comment header) and add `source` to `app/models/Comment.ts`

**Checkpoint**: Reply by email works independently of collection addresses

---

## Phase 6: User Story 4 - Add an email to an existing page (Priority: P2)

**Goal**: `<address>+<page>` appends a dated section to a readable page without changing existing content.

**Independent Test**: Send to the `+<page id>` and `+<slug>` forms; verify a heading `<date> – <subject>` and body at the bottom, content untouched, confirmation quotes the preceding paragraph; unreadable page behaves as not found and files a new page.

### Tests for User Story 4

- [ ] T049 [P] [US4] Test `plugins/inbound-email/server/commands/appendInboundEmail.test.ts`: append to read-only page, cross-collection append, id and slug resolve the same page, existing content and earlier revisions untouched, unreadable, draft-of-another, archived and deleted pages are indistinguishable and fall back to filing with `page_not_found`, guest limited to readable pages, confirmation excerpt only from readable content, concurrent appends both persist

### Implementation for User Story 4

- [ ] T050 [US4] Implement `plugins/inbound-email/server/commands/appendInboundEmail.ts` per R11: resolve by urlId or slug, require `readDocument` plus published and not archived or deleted (otherwise treat as not found), row lock (`LOCK.NO_KEY_UPDATE`, `lock.of` Document) held through save, `withTrailingNode`, `DocumentHelper.applyToState`, level-2 heading `<date> – <subject>`, converted body, file blocks, revision and events attributed to the real sender through `updateWithCtx`; do not change `Document.emailSource` unless the page was created by email (`data-model.md` `Document.emailSource`); schedule the confirmation from `afterCommit`
- [ ] T051 [US4] Add append dispatch with `page_not_found` fallback to `fileInboundEmail` in `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts`; the fallback still passes the collection checks and records the reason on the `filed` row
- [ ] T052 [US4] Extend `InboundEmailConfirmationEmail` in `server/emails/templates/InboundEmailConfirmationEmail.tsx` with the preceding-paragraph excerpt for appends, reading only from a document the sender can read

**Checkpoint**: Appends work and never widen access

---

## Phase 7: User Story 6 - Operator connects a mail provider (Priority: P2)

**Goal**: SES support with strict verification, plus per-workspace off switch and feature-off behavior. (Mailgun is delivered in Phase 3.)

**Independent Test**: Deliver signed SNS notifications and confirm filing; send bad-signature, bad-cert-host, wrong-topic, unsigned notifications and confirm nothing is stored or enqueued.

### Tests for User Story 6

- [ ] T053 [P] [US6] SES tests in `plugins/inbound-email/server/providers/ses.test.ts` using real SNS fixtures: v1 and v2 signatures, wrong or non-AWS cert host, non-https, userinfo, non-`.pem`, topic not in `INBOUND_EMAIL_SES_TOPIC_ARNS`, multiple topics accepted, test-cert host only when explicitly allowed, `SubscriptionConfirmation` followed only when verified and `SubscribeURL` host is the same SNS family
- [ ] T054 [P] [US6] Tests in `plugins/inbound-email/server/api/inbound.test.ts` (extend) for `POST /api/inboundEmail.ses`: 401 or 400 with nothing stored or queued for each invalid case, embedded `content` and S3-action payloads enqueue once
- [ ] T055 [P] [US6] Test the inactive configuration in `plugins/inbound-email/server/index.test.ts`: no provider means no address in presenter, no reply address in notifications and endpoints not mounted or returning 400

### Implementation for User Story 6

- [ ] T056 [US6] Implement `plugins/inbound-email/server/providers/ses.ts` per R3 with Node `crypto`: signature versions 1 and 2, certificate URL validation, certificate fetch through the SSRF-filtered agent with cache keyed by URL, topic binding, auto-confirmation after verification
- [ ] T057 [US6] Implement `POST /api/inboundEmail.ses` in `plugins/inbound-email/server/api/inbound.ts` per `contracts/provider-webhooks.md` (SNS `text/plain` or JSON body, `x-amz-sns-message-type`, SES receipt mapping for embedded content and S3 action, body cap while streaming, rate limit)
- [ ] T058 [US6] Honor `TeamPreference.InboundEmail` off and inactive provider in all entry points: presenter (T014), notification `replyTo` (T046), pipeline drops with reason `feature_off` (T036); add assertions to the tests in T034 and T040

**Checkpoint**: Both providers are accepted only when authentic

---

## Phase 8: User Story 5 - Delivery log (Priority: P3)

**Goal**: Managers see the last 30 days of messages with outcome and mail checks; older entries are removed.

**Independent Test**: Produce filed, unknown-sender and address-off messages; verify manager listing, non-manager 403, and cleanup past 30 days.

### Tests for User Story 5

- [ ] T059 [P] [US5] Test `collections.emailMessages` in `plugins/inbound-email/server/api/collectionEmail.test.ts` (extend): manager sees entries newest first with checks and `documentId`, pagination, non-manager 403, no-access 404, DMARC-failing known-sender message is filed and visible
- [ ] T060 [P] [US5] Test `plugins/inbound-email/server/tasks/CleanupInboundMessagesTask.test.ts`: rows older than 30 days and the stored `.eml` of unfiled messages are deleted; filed messages' `.eml` stays with the page

### Implementation for User Story 5

- [ ] T061 [US5] Implement `collections.emailMessages` in `plugins/inbound-email/server/api/collectionEmail.ts` with pagination, policy `readEmailLog` and a presenter in `plugins/inbound-email/server/presenters/inboundMessage.ts` per `contracts/collections-api.md`; reasons are shown to managers only
- [ ] T062 [P] [US5] Implement `plugins/inbound-email/server/tasks/CleanupInboundMessagesTask.ts` as a daily `CronTask` per R15 and register it in `plugins/inbound-email/server/index.ts`
- [ ] T063 [P] [US5] Implement the "Recent messages" dialog in `plugins/inbound-email/client/components/RecentMessages.tsx` (time, sender, subject, outcome label, mail checks, page link), opened from `CollectionEmailMenu` for managers only; add the store method on `app/stores/CollectionsStore.ts`

**Checkpoint**: All user stories independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Hardening and validation across stories

- [ ] T064 [P] Add end-to-end access-control test in `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.test.ts` covering SC-005 and SC-006: senders without access produce no content, no confirmation and no disclosure; email-derived files are not retrievable without page authorization; retry after a mid-processing failure creates no duplicates
- [ ] T065 [P] Verify the plugin with `yarn tsc`, `yarn lint` and `yarn format` and fix issues in the new and changed files
- [ ] T066 [P] Write the operator setup guide for SES and Mailgun (provider rules, DNS, environment variables from `contracts/provider-webhooks.md`) in the existing documentation location under `docs/`, and add the new variables to `.env.sample`
- [ ] T067 Run the automated checks and manual scenarios in `specs/001-email-to-outline/quickstart.md`; use the `verify-outline` skill for browser evidence of the collection menu, footer, Recent messages dialog, header attribution and "View original message"

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **US1 (Phase 3)** and **US2 (Phase 4)**: Both P1, depend on Foundational only. US1 uses factories for addresses, so US2 is not required for US1 tests
- **US3 (Phase 5)**: Depends on Foundational; shares `ProcessInboundMessageTask` and the Mailgun endpoint from US1 for end-to-end delivery
- **US4 (Phase 6)**: Depends on US1 (`fileInboundEmail`, confirmation email)
- **US6 (Phase 7)**: Depends on Foundational; SES endpoint reuses `inbound.ts` from US1 (T028)
- **US5 (Phase 8)**: Depends on Foundational and on the API file created in US2 (T035)
- **Polish (Phase 9)**: After the desired stories

### Within Each Story

- Tests first, expected to fail, then models/helpers, commands, endpoints, UI
- Edits to the shared files `ProcessInboundMessageTask.ts`, `inbound.ts`, `collectionEmail.ts` and `index.ts` are sequential, not parallel

### Parallel Opportunities

- Phase 1: T002, T003, T005
- Phase 2: T009 to T012 after migrations; T014 to T017; T019 to T022
- US1: T024 to T026 together; T030 and T032 alongside T027 to T029
- US2: T037 to T039 after T035
- US3: T040 to T043 and T048 together
- US5, US6 test tasks are all parallel; US2, US3 and US6 can proceed in parallel after Foundational with separate developers

## Parallel Example: User Story 1

```text
Task: "Mailgun webhook tests in plugins/inbound-email/server/api/inbound.test.ts"
Task: "Command test plugins/inbound-email/server/commands/fileInboundEmail.test.ts"
Task: "Test documents.emailOriginal in plugins/inbound-email/server/api/documentEmail.test.ts"
Task: "Create InboundEmailConfirmationEmail in server/emails/templates/InboundEmailConfirmationEmail.tsx"
Task: "Header attribution in app/scenes/Document/components/DocumentMeta.tsx"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup, then Phase 2 Foundational
2. Phase 3 User Story 1 (Mailgun forward-to-collection, addresses created by factory or database seed)
3. **STOP and VALIDATE** with the independent test above
4. Add US2 immediately after, since without it addresses cannot be created in a real deployment (both are P1)

### Incremental Delivery

1. Setup + Foundational
2. US1 + US2 → usable MVP (forward to collection with self-service address management)
3. US3 (reply by email), then US4 (append), then US6 (SES), each tested independently
4. US5 (delivery log), then Polish

### Notes

- The spec says reply-text parsing is reused, but none exists in the repo; T043 creates it (research R7).
- Security departures from the PRD (private `.eml`, read-only append, operator-authorized SES sources and fetch hosts, SSRF-safe images) are covered by T019, T021, T022, T050 and T056.
- Commit after each task or logical group.
