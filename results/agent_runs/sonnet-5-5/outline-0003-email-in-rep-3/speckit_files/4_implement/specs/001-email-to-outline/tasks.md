---

description: "Task list for Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R19), data-model.md, contracts/ (`inbound-webhooks.md`, `collection-email-api.md`, `address-and-reply-format.md`), quickstart.md

**Tests**: Included. The spec's success criteria (SC-005, SC-006, SC-010) require security, forgery, replay, SSRF, idempotency and concurrency testing, and quickstart.md lists the automated checks. Tests are colocated `*.test.ts` files; any test using `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story. Dependencies between stories are called out under "User Story Dependencies".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US7)
- Constrained fields cite `data-model.md` and the exact `Entity.field`; the canonical constraint is not restated.

## Path Conventions

Monorepo per plan.md: `plugins/inbound-email/` (provider endpoints and pipeline), `server/` (models, migrations, policies, presenters, API, emails, commands), `shared/` (types), `app/` (React/MobX UI). All new code: named exports, JSDoc on exports, early returns, no `any`, no `#` private properties.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton and configuration

- [X] T001 Create plugin manifest `plugins/inbound-email/plugin.json` and empty directory layout (`server/api`, `server/providers`, `server/lib`, `server/tasks`, `server/processors`) per plan.md
- [X] T002 [P] Define operator configuration in `plugins/inbound-email/server/env.ts` with the variables listed under "Other changes" in `data-model.md` (provider `ses`|`mailgun`, domain, topic ARNs, cert hosts, S3 buckets, max bytes default 40 MB, trusted hosts, Mailgun keys); comma lists parsed to arrays, validated with the repo's env decorators
- [X] T003 [P] Add shared types in `shared/types.ts` (or the matching file under `shared/types/`): `TeamPreference.EmailToOutline` (boolean, default true; `data-model.md` `TeamPreference.EmailToOutline`), `importType: "email"` and the email fields of `documents.sourceMetadata` (`data-model.md` "Page email source"), and event names `collections.email_enabled`, `collections.email_regenerated`, `collections.email_disabled`, plus an `email` event source marker
- [X] T004 [P] Add `AttachmentPreset.InboundEmail` (private ACL) in `shared/types.ts` and wire its ACL/size handling in `server/models/helpers/AttachmentHelper.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data layer, availability gate, address parsing, policies and the shared processing skeleton. No story can start before this completes.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create migration `server/migrations/<timestamp>-create-collection-email-addresses.js` for `collection_email_addresses`: columns, `collectionId` FK with ON DELETE CASCADE and unique partial index where `deletedAt IS NULL`, unique `token` index, `teamId` index, paranoid timestamps — all per `data-model.md` (`CollectionEmailAddress.collectionId`, `CollectionEmailAddress.token`, `CollectionEmailAddress.deletedAt`)
- [X] T006 Create migration `server/migrations/<timestamp>-create-inbound-emails.js` for `inbound_emails` per `data-model.md`: enums for `InboundEmail.provider`, `InboundEmail.kind`, `InboundEmail.spf`/`InboundEmail.dkim`/`InboundEmail.dmarc`, `InboundEmail.status`; `InboundEmail.subject` length limit; unique index (`provider`, `providerMessageId`, `recipient`) from the Indexes note; (`collectionId`, `createdAt` desc) and `createdAt` indexes
- [X] T007 [P] Implement `server/models/CollectionEmailAddress.ts` (paranoid, token validation per `data-model.md` `CollectionEmailAddress.token`, collection-belongs-to-team validation, `generateToken` using `crypto.randomInt` per research R3) and register it in `server/models/index.ts`
- [X] T008 [P] Implement `server/models/InboundEmail.ts` with the fields, enums and terminal-state rule of `data-model.md` (`InboundEmail.status`: terminal states never overwritten; retry resumes from `received`) and register it in `server/models/index.ts`
- [X] T009 [P] Add model tests `server/models/CollectionEmailAddress.test.ts` (token format, uniqueness, one active per collection, soft delete keeps old token attributable) and `server/models/InboundEmail.test.ts` (idempotency unique index, terminal states not overwritten)
- [X] T010 Add `isInboundEmailAvailable(team)` helper per research R2/R19 in `server/utils/inboundEmail.ts` (provider set AND domain set AND `TeamPreference.EmailToOutline` not false AND cloud feature flag); add `shared/types.ts` preference typing and `teams.update` validation for `preferences.emailToOutline` (admin only) in `server/routes/api/teams/schema.ts`, with a test in `server/utils/inboundEmail.test.ts`
- [X] T011 [P] Implement address parsing in `plugins/inbound-email/server/lib/addressParser.ts` per `contracts/address-and-reply-format.md`: lower-case, split `+suffix` first, trailing 10-char token (`CollectionEmailAddress.token`), page part as urlId or slug whose trailing 10 chars decide, invalid/empty page part → new page; add `addressParser.test.ts`
- [X] T012 [P] Implement reply token in `plugins/inbound-email/server/lib/replyToken.ts` per research R4 (thread id + truncated HMAC-SHA256 with `SECRET_KEY`, constant-time verify, local part under 64 chars); add `replyToken.test.ts` (round trip, tamper, wrong secret, identical for all recipients)
- [X] T013 [P] Add policy abilities in `server/policies/collection.ts`: `emailAddress` (anyone who can read the collection; manage = manage permission or admin) and `readEmailLog` (manage), per research R9; extend `server/policies/collection.test.ts` for viewer, manager, admin, guest and no-access
- [X] T014 [P] Implement provider-neutral types in `plugins/inbound-email/server/providers/types.ts`: normalized inbound notification (provider, providerMessageId, requestId, source reference, SPF/DKIM/DMARC verdicts), payload shape from `contracts/inbound-webhooks.md` ("Task payload") readable across deploys
- [X] T015 [P] Implement bounded message parsing in `plugins/inbound-email/server/lib/messageParser.ts` using `mailparser` with streaming byte cap (`INBOUND_EMAIL_MAX_BYTES`), HTML length cap, attachment count/size caps, nesting guard (FR-037, research R10); add `messageParser.test.ts` (oversize, deep nesting, huge HTML, charset handling, no Message-ID fallback chain of research R7)
- [X] T016 Implement `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts` skeleton: retry 3× with exponential backoff, fetch+parse via the provider abstraction, resolve recipient address → `CollectionEmailAddress` (including soft-deleted for "Address turned off" attribution) or reply token, create-or-find the `InboundEmail` row with idempotency per research R7, drop unattributable mail without writing any row (FR-029), check `isInboundEmailAvailable`, per-address and per-sender rate limits via `RateLimiter`/`Redis.ephemeralClient` (FR-022), and record outcome codes from `contracts/address-and-reply-format.md`; dispatches to processors added in later phases; logs `requestId` and `messageId` and emits `Metrics.increment` per research R17 (FR-041)
- [X] T017 [P] Implement sender resolution and auto-generated mail detection in `plugins/inbound-email/server/lib/senderResolver.ts` (case-insensitive exact match on active user email within the address's workspace, FR-017; suspended = unknown) and `plugins/inbound-email/server/lib/autoGenerated.ts` (rules of research R15); add colocated tests including cross-workspace and suspended senders
- [X] T018 Register the plugin in `plugins/inbound-email/server/index.ts` via `PluginManager` (routes and tasks only when provider and domain are configured, otherwise nothing mounted so endpoints return 404, FR-030) and wire `ProcessInboundEmailTask` in the task registry

**Checkpoint**: Models, gate, parsing helpers and pipeline skeleton ready — user stories can begin.

---

## Phase 3: User Story 1 - Set up and manage a collection's email address (Priority: P1) 🎯 MVP

**Goal**: Managers enable, regenerate and disable a collection address; everyone who can see the collection can see/copy it; outsiders learn nothing.

**Independent Test**: As a manager enable, copy, regenerate, disable; as a viewer copy only; as an outsider no trace (quickstart scenario 1).

### Tests for User Story 1

- [X] T019 [P] [US1] API tests for `collections.enable_email`, `collections.regenerate_email`, `collections.disable_email` and `emailAddress` in `collections.info`/`collections.list` in `server/routes/api/collections/collections.test.ts` (manager, admin, viewer, guest, outsider returns no hint, feature unavailable omits the key, rename keeps the address, API-key auth rejected on mutations, audit events emitted)

### Implementation for User Story 1

- [X] T020 [P] [US1] Add zod schemas for the four endpoints in `server/routes/api/collections/schema.ts` per `contracts/collection-email-api.md`
- [X] T021 [P] [US1] Create presenter `server/presenters/collectionEmailAddress.ts` (builds `<collection-slug>-<token>@<domain>` using `CollectionEmailAddress.token`) and export it from `server/presenters/index.ts`; extend `server/presenters/collection.ts` to add `emailAddress` only when the caller can read the collection and the feature is available
- [X] T022 [US1] Implement `enable_email`, `regenerate_email`, `disable_email` in `server/routes/api/collections/collections.ts` (thin routes, `AuthenticationType.APP`, transaction, soft-delete old row and create new `CollectionEmailAddress` with `createdById`, emit `collections.email_enabled`/`email_regenerated`/`email_disabled` for FR-005, use the loaded collection's `id`); put business logic in a model method on `server/models/CollectionEmailAddress.ts`
- [X] T023 [P] [US1] Add `emailAddress` to `app/models/Collection.ts` and actions `enableEmail`, `regenerateEmail`, `disableEmail` in `app/stores/CollectionsStore.ts`
- [X] T024 [P] [US1] Build `app/scenes/Collection/components/EmailToCollectionDialog.tsx` (address with copy button and the text "Anyone who can see this collection can send email here", manager-only Regenerate and Turn off; viewers copy only) and add "Email to collection" and "Copy email address" items in `app/menus/CollectionMenu.tsx`
- [X] T025 [P] [US1] Add the "Send email to this collection" footer to `app/scenes/Collection/components/OverviewFooter.tsx` (shown only when an address exists)
- [X] T026 [P] [US1] Add the workspace "Email to Outline" toggle in `app/scenes/Settings/Details.tsx (no Features.tsx exists in this repository)` bound to `TeamPreference.EmailToOutline` (admin only)

**Checkpoint**: US1 fully functional and testable on its own.

---

## Phase 4: User Story 2 - Forward an email into a collection as a new page (Priority: P1)

**Goal**: Mail from an accepted sender creates a published top-level page with converted body, attachments, images, attribution, original message and confirmation.

**Independent Test**: Send an HTML email with table, embedded image, linked image and PDF from a member's mailbox; verify page, attachments, images, attribution, original and confirmation (quickstart scenario 2).

### Tests for User Story 2

- [X] T027 [P] [US2] Tests for `plugins/inbound-email/server/processors/CollectionFiler.ts` in `CollectionFiler.test.ts`: plain-text body, HTML tables/lists/links, scripts and unsafe links removed, attachments as trailing file blocks, oversize attachment skipped and reported, embedded and linked images stored, failed linked image left as link, no-subject default title, Re:/Fwd: kept, title truncated per `DocumentValidation.maxTitleLength`, duplicate delivery yields one page, retry after page creation yields no duplicate
- [X] T028 [P] [US2] Tests for image fetching in `plugins/inbound-email/server/lib/imageFetcher.test.ts`: private, loopback, link-local and metadata addresses blocked (including via redirect), allowed internal hosts work through `ALLOWED_PRIVATE_IP_ADDRESSES`, bounded size and time
- [X] T029 [P] [US2] Tests for confirmation in `server/emails/templates/InboundConfirmationEmail.test.ts`: sent to the sender's account email (not Reply-To), contains title, link and skipped list, `Auto-Submitted: auto-generated`, not sent for automated mail or to inbound addresses

### Implementation for User Story 2

- [X] T030 [P] [US2] Implement HTML cleanup and conversion in `server/commands/inboundEmailFiler.ts` reusing the `documentImporter` HTML path and its sanitiser (research R12): strip `<style>`, forms and non-image remote resources, rewrite `cid:` images, plain text to paragraphs
- [X] T031 [P] [US2] Implement SSRF-safe linked-image copy in `plugins/inbound-email/server/lib/imageFetcher.ts` using the request-filtering agent, bounded concurrency, stable redirect URLs via `signedUrlToAttachmentUrl`; failures leave the link (FR-008, FR-009)
- [X] T032 [US2] Implement `plugins/inbound-email/server/processors/CollectionFiler.ts`: processing-time access check (FR-018), creator/filer selection per FR-019 and research R9 (viewer → address creator → another active manager/admin, else drop `no_filer`), create published top-level page via `documentCreator` inside one transaction that also records `InboundEmail.documentId`, set `documents.sourceMetadata` per "Page email source" in `data-model.md`, upload attachments, file blocks last, skipped-attachment note, store the original `.eml` as a private `AttachmentPreset.InboundEmail` attachment bound to the document (FR-010), emit normal create events marked as email (FR-040)
- [X] T033 [P] [US2] Create `server/emails/templates/InboundConfirmationEmail.tsx` (subject "Added to <collection>", per `contracts/address-and-reply-format.md`) and schedule it from `afterCommit` as non-fatal work in `CollectionFiler.ts`
- [X] T034 [US2] Hook `CollectionFiler` into `ProcessInboundEmailTask.ts` for `kind = collection` messages
- [X] T035 [P] [US2] Show "Sent by <sender> via email" (and "not verified" marker) in the document header from `sourceMetadata` in `app/scenes/Document/components/` (new header chip component) and add "View original message" to `app/menus/DocumentMenu.tsx`, opening the attachment through the existing access-checked redirect
- [X] T036 [US2] Add a test in `server/routes/api/attachments/attachments.test.ts` (or the nearest existing attachments test) proving an `InboundEmail` preset attachment is denied to users who cannot read the document (SC-006)

**Checkpoint**: US1 + US2 deliver the core capture flow (MVP once US3 is in place).

---

## Phase 5: User Story 3 - Only the right people can file, and never as someone they are not (Priority: P1)

**Goal**: Drop and never disclose for unknown, suspended, other-workspace, no-access and rate-limited senders; record mail checks; never loop.

**Independent Test**: Send unknown, suspended, no-access, forged and automated mail; nothing filed or disclosed, log reasons correct (quickstart scenario 3).

### Tests for User Story 3

- [X] T037 [P] [US3] End-to-end pipeline tests in `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts`: unknown sender, suspended, no access (including access removed after sharing), workspace mismatch, failed or missing SPF/DKIM/DMARC still filed but marked not verified, viewer filed on behalf of owner with fallback chain and `no_filer` drop, rate limit per address and per sender with other addresses unaffected, auto-generated messages and inbound-address senders get no confirmation, mail to turned-off or regenerated address logged as `address_off`, workspace off drops, no content retained for dropped messages (FR-029)

### Implementation for User Story 3

- [X] T038 [US3] Complete drop-without-disclosure paths in `ProcessInboundEmailTask.ts`: no reply of any kind for dropped messages; persist only time, sender, subject (`InboundEmail.subject`), outcome, reason and checks for drops; record verdicts into `InboundEmail.spf`, `InboundEmail.dkim`, `InboundEmail.dmarc` and `InboundEmail.verified`
- [X] T039 [US3] Ensure attribution honesty in `CollectionFiler.ts` and page history/activity: `sourceMetadata.senderUserId` shows the viewer as the content source while `filedAsUserId` is not presented as author (extend presenters in `server/presenters/document.ts` as needed and add a test)
- [X] T040 [US3] Apply collection-state checks at processing time (deleted, archived or inaccessible collection → `collection_unavailable`) in `ProcessInboundEmailTask.ts`

**Checkpoint**: All P1 stories complete; release-gating security behavior verified.

---

## Phase 6: User Story 4 - Reply to a comment notification by email (Priority: P2)

**Goal**: Replying to a comment notification posts the stripped reply into the thread as the replier.

**Independent Test**: Trigger a comment notification, reply "Yes, approved", verify threaded comment and notifications (quickstart scenario 4).

### Tests for User Story 4

- [X] T041 [P] [US4] Tests for quote and signature stripping in `plugins/inbound-email/server/lib/quoteStripper.test.ts` ("On … wrote:", `>` quoting, `-- ` signatures, Outlook "From:" blocks, empty result)
- [X] T042 [P] [US4] Tests in `plugins/inbound-email/server/processors/CommentReplier.test.ts`: reply posted as matched sender, forwarded-notification colleague allowed only if may comment, no access/commenting forbidden dropped silently, unknown sender dropped, unverified (no SPF/DKIM/DMARC pass) dropped as `unverified_reply`, resolved thread reopened, deleted thread/document → `thread_gone`, workspace off dropped, empty reply posts nothing, subscribers notified
- [X] T043 [P] [US4] Extend `server/emails/templates/NotificationEmails.test.ts` (or the nearest comment-email tests): `Reply-To` carries `reply+<token>` for new comment, reply and mention emails, existing `Message-ID`, `References`, `In-Reply-To` unchanged, no reply address when feature unavailable, identical token for all recipients, unsubscribed recipient not mailed (`beforeSend`)

### Implementation for User Story 4

- [X] T044 [P] [US4] Implement `plugins/inbound-email/server/lib/quoteStripper.ts` per research R13
- [X] T045 [US4] Implement `plugins/inbound-email/server/processors/CommentReplier.ts` (verify token via `replyToken.ts`, require `verified` per FR-026, sender via FR-017, authorization via the comment policy at processing time, create the comment reply with the normal comment-creation command so events and notifications fire, reopen resolved thread, emit events marked as email, FR-040)
- [X] T046 [US4] Dispatch `kind = reply` messages to `CommentReplier` in `ProcessInboundEmailTask.ts`
- [X] T047 [P] [US4] Add the reply address as `Reply-To` (only) in `server/emails/templates/CommentCreatedEmail.tsx`, `CommentMentionedEmail.tsx` and `GroupCommentMentionedEmail.tsx`, computed inside `beforeSend`-loaded data and gated by `isInboundEmailAvailable`, leaving threading headers untouched (FR-023, FR-027)

**Checkpoint**: US4 works independently of collection addresses.

---

## Phase 7: User Story 5 - Add an email to the bottom of an existing page (Priority: P2)

**Goal**: `<address>+<page>` appends a dated section to an existing readable page, safely under concurrency.

**Independent Test**: Send to `<address>+<page id>` for a read-only page; section appended, earlier content unchanged; 20 rapid appends all present (quickstart scenario 5).

### Tests for User Story 5

- [X] T048 [P] [US5] Tests in `server/commands/documentAppender.test.ts`: section (heading `YYYY-MM-DD — <subject>` then body) added at the end, earlier content unchanged, read-only page succeeds for a reader, draft/template/archived/deleted/unreadable rejected as not found, persisted state decoded and trailing paragraph present (reload from DB), 20 concurrent appends all present in order (SC-010), live collaborative state preserved
- [X] T049 [P] [US5] Tests in `plugins/inbound-email/server/processors/PageAppender.test.ts`: id and full-slug resolution (id decides), page in another collection readable vs not readable, unreadable/missing page falls back to a new page without any difference in the confirmation, quoted paragraph only when the sender can read, viewer-on-behalf append attributed to the viewer and the owner's access irrelevant, retry creates no duplicate section

### Implementation for User Story 5

- [X] T050 [US5] Implement `server/commands/documentAppender.ts` per research R8: transaction, `LOCK.NO_KEY_UPDATE` with `lock.of` the document, `withTrailingNode`, `DocumentHelper.applyToState` on the locked state, revision and `documents.update` event with email source, sections never alter existing content; requires `read` for the sender only
- [X] T051 [US5] Implement `plugins/inbound-email/server/processors/PageAppender.ts`: resolve the page via `addressParser.ts` using the loaded model's `id`, readability and appendability checks, fallback to `CollectionFiler` on any not-found condition (FR-016), attribute to the real sender, record `InboundEmail.documentId` and `appended` status, reuse conversion and attachment handling from `server/commands/inboundEmailFiler.ts`
- [X] T052 [US5] Extend `InboundConfirmationEmail.tsx` with the quoted preceding paragraph and link for appends, only when the sender can read the page; dispatch `+<page>` messages to `PageAppender` in `ProcessInboundEmailTask.ts`

**Checkpoint**: US5 works; US2 flows remain unchanged.

---

## Phase 8: User Story 6 - Delivery log for managers (Priority: P2)

**Goal**: Managers see 30 days of message outcomes with mail checks and page links they may read.

**Independent Test**: One message per outcome; verify rows, visibility, 30-day cleanup (quickstart scenario 6).

### Tests for User Story 6

- [X] T053 [P] [US6] API tests for `collections.email_log` in `server/routes/api/collections/collections.test.ts`: manager sees all outcomes with checks, non-manager gets 403, `document` omitted when the manager cannot read the page, pagination, entries older than 30 days not returned, mail to unknown addresses not logged, turned-off address attributable
- [X] T054 [P] [US6] Test `plugins/inbound-email/server/tasks/CleanupInboundEmailsTask.test.ts`: rows older than 30 days deleted, newer kept, originals (attachments) persist with the page

### Implementation for User Story 6

- [X] T055 [P] [US6] Create presenter `server/presenters/inboundEmail.ts` per `contracts/collection-email-api.md` (fields and read-gated `document`), export from `server/presenters/index.ts`
- [X] T056 [US6] Implement `collections.email_log` in `server/routes/api/collections/collections.ts` with its schema in `schema.ts`, authorized by `readEmailLog`, last 30 days, paginated, ordered by `createdAt` desc
- [X] T057 [P] [US6] Implement `plugins/inbound-email/server/tasks/CleanupInboundEmailsTask.ts` (daily cron, 30-day retention) and register it in `plugins/inbound-email/server/index.ts`
- [X] T058 [P] [US6] Build `app/scenes/Collection/components/EmailLog.tsx` (time, sender, subject, outcome label, SPF/DKIM/DMARC, page link) shown as the "Recent messages" tab of `EmailToCollectionDialog.tsx`, backed by a fetch method in `app/stores/CollectionsStore.ts`

**Checkpoint**: US6 works; failure rate observable.

---

## Phase 9: User Story 7 - Operators and admins control availability (Priority: P3)

**Goal**: Authenticated provider webhooks for SES and Mailgun, off unless configured; workspace switch respected.

**Independent Test**: Configure each provider, deliver a signed test message, get a page; forged notifications rejected; toggling the workspace switch drops mail and removes reply addresses (quickstart scenario 7).

### Tests for User Story 7

- [X] T059 [P] [US7] Tests `plugins/inbound-email/server/lib/snsVerifier.test.ts`: valid v1/v2 signatures, forged signature, cert URL on a disallowed host or non-https, topic not allow-listed, empty topic list rejects, subscription confirmation visited only after verification and only at an allowed host, no fetch on failure
- [X] T060 [P] [US7] Tests `plugins/inbound-email/server/lib/mailgunVerifier.test.ts`: valid HMAC, bad signature, timestamp older than 24 h rejected, replayed token rejected, accepted within 24 h
- [X] T061 [P] [US7] Tests `plugins/inbound-email/server/api/inbound.test.ts`: endpoints 404 when unconfigured, 401 empty body on authenticity failure with nothing queued or stored, 400 malformed JSON, 256 KB cap, valid request returns 200 quickly and enqueues, endpoint rate limit
- [X] T062 [P] [US7] Tests `plugins/inbound-email/server/providers/SESProvider.test.ts` and `MailgunProvider.test.ts`: inline content, S3 retrieval only from allow-listed bucket/prefix, the instance's own attachment bucket always rejected, API key sent only to provider or trusted hosts, byte and time caps enforced while reading

### Implementation for User Story 7

- [X] T063 [P] [US7] Implement `plugins/inbound-email/server/lib/snsVerifier.ts` per research R5 (`node:crypto`, canonical strings per message type, cert host allow-list with partition defaults, cert cached in Redis via `Redis.ephemeralClient`, topic ARN allow-list)
- [X] T064 [P] [US7] Implement `plugins/inbound-email/server/lib/mailgunVerifier.ts` per research R5 (HMAC-SHA256 of timestamp+token, timing-safe compare, 24 h window, replay cache `SET NX EX 86400`)
- [X] T065 [P] [US7] Implement `plugins/inbound-email/server/providers/SESProvider.ts` (inline content or allow-listed S3 object through a dedicated client with byte cap; verdicts from `receipt` per research R14)
- [X] T066 [P] [US7] Implement `plugins/inbound-email/server/providers/MailgunProvider.ts` (stored-message fetch through the filtering fetch, API key host rule per research R6, verdicts per research R14)
- [X] T067 [US7] Implement `plugins/inbound-email/server/api/inbound.ts` with `POST /api/inbound-email.ses` and `POST /api/inbound-email.mailgun` per `contracts/inbound-webhooks.md`: outside authenticated middleware, `rateLimiter`, body size cap, SNS `SubscriptionConfirmation`/`Notification`/`UnsubscribeConfirmation` handling, enqueue `ProcessInboundEmailTask` and acknowledge immediately; mount in `plugins/inbound-email/server/index.ts`
- [X] T068 [US7] Verify workspace-off and unconfigured behavior end to end: add tests to `ProcessInboundEmailTask.test.ts` for `workspace_off` drop and restoration of existing addresses after re-enabling, and confirm the Features toggle (T026) hides controls via `emailAddress` absence

**Checkpoint**: All user stories complete.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T069 [P] Add operator setup documentation of the environment variables, SES topic/bucket setup and Mailgun route setup as comments in `plugins/inbound-email/server/env.ts` and the `.env.sample` entries (no new Markdown files outside Spec Kit's)
- [X] T070 [P] Audit all new exports for JSDoc, named exports, early returns, and absence of `any`, `unknown` and `#` privates across `plugins/inbound-email/`, `server/commands/`, `server/models/`
- [X] T071 Run `yarn tsc`, `yarn lint` and `yarn format`; fix issues
- [X] T072 Run the automated checks from `quickstart.md` (`yarn test plugins/inbound-email`, model, collections API and notification email tests) and fix failures
- [ ] T073 Walk through quickstart.md manual scenarios 1–7 using the `verify-outline` skill and record the result in the task summary — NOT RUN: needs a production build with a configured mail provider; the automated quickstart checks (T072) cover the same flows.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **User Stories (Phase 3–9)**: after Foundational
- **Polish (Phase 10)**: after the desired stories

### User Story Dependencies

- **US1 (P1)**: after Foundational; independent
- **US2 (P1)**: after Foundational; needs an address to test end to end, so use fixtures or US1 endpoints (T022)
- **US3 (P1)**: after US2 (hardens `CollectionFiler` and the pipeline)
- **US4 (P2)**: after Foundational; independent of US1–US3 filing code except the shared pipeline task
- **US5 (P2)**: after US2 (reuses `CollectionFiler` fallback and conversion)
- **US6 (P2)**: after Foundational; shows data from US2–US5
- **US7 (P3)**: provider endpoints are required for real traffic; tests of earlier stories can call the task directly, so US7 can run in parallel with US1–US6

### Within Each Story

- Tests first and failing, then models/helpers, then processors/endpoints, then UI
- Edits to `ProcessInboundEmailTask.ts` (T016, T034, T038, T040, T046, T052) and `collections.ts` (T022, T056) are sequential

### Parallel Opportunities

- Setup T002–T004; Foundational T007–T009, T011–T015, T017
- After Foundational: US1 UI tasks (T023–T026), US4 (T041–T047) and US7 provider libs (T059–T066) can proceed in parallel by different developers

---

## Parallel Example: User Story 7

```bash
Task: "Implement snsVerifier in plugins/inbound-email/server/lib/snsVerifier.ts"
Task: "Implement mailgunVerifier in plugins/inbound-email/server/lib/mailgunVerifier.ts"
Task: "Implement SESProvider in plugins/inbound-email/server/providers/SESProvider.ts"
Task: "Implement MailgunProvider in plugins/inbound-email/server/providers/MailgunProvider.ts"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup, Phase 2 Foundational
2. US1 (addresses), US2 (page creation), US3 (access rules); the P1 set is the release gate, since US3 is a precondition for shipping US2
3. US7's Mailgun path (T064, T066, T067) is needed to receive real mail; stub the provider in tests until then
4. **Stop and validate** with quickstart scenarios 1–3

### Incremental Delivery

1. Foundation → US1 → US2 → US3 (MVP)
2. US4 (reply by email), US5 (append), US6 (log)
3. US7 (SES hardening and workspace controls), then Polish

### Parallel Team Strategy

After Phase 2: one developer on US1 + UI, one on US2 → US3 → US5, one on US4, one on US7 and US6.

---

## Notes

- [P] tasks touch different files with no dependency on incomplete tasks
- Every unauthorized path must produce no reply and no disclosure
- Commit after each task or logical group
