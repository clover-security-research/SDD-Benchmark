---

description: "Task list for Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: `plan.md`, `spec.md`, `data-model.md`, `contracts/inbound-email.md`, `research.md`, and `quickstart.md`

**Tests**: Focused tests are included because the feature design specifies independent validation criteria and names focused Vitest paths in `quickstart.md`.

**Organization**: Tasks are grouped by user story to support independent implementation and validation.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add shared types and configuration needed by the inbound mail feature.

- [ ] T001 [P] Define normalized inbound message, provider, and authentication result types in `shared/types/email.ts`.
- [ ] T002 [P] Add validated inbound provider, domain, size limit, and provider credential configuration in `server/env.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist feature state and establish authenticated, deduplicated provider ingress before story workflows are implemented.

- [ ] T003 Add address, delivery, source, and reply-token tables, indexes, foreign keys, and the workspace feature preference in `server/migrations/20261222120000-add-email-to-outline-schema.js`.
- [ ] T004 Implement address generation persistence, lookup, and active-state transitions in `server/models/CollectionEmailAddress.ts`; use `data-model.md` as the canonical definition for `CollectionEmailAddress.id`, `CollectionEmailAddress.teamId`, `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.tokenHash`, `CollectionEmailAddress.tokenEncrypted`, `CollectionEmailAddress.state`, `CollectionEmailAddress.enabledById`, `CollectionEmailAddress.createdAt`, `CollectionEmailAddress.disabledAt`, and `CollectionEmailAddress.replacedById`.
- [ ] T005 Implement delivery lifecycle, idempotency lookup, and 30-day retention fields in `server/models/InboundEmailDelivery.ts`; use `data-model.md` as the canonical definition for `InboundEmailDelivery.id`, `InboundEmailDelivery.teamId`, `InboundEmailDelivery.collectionId`, `InboundEmailDelivery.collectionEmailAddressId`, `InboundEmailDelivery.provider`, `InboundEmailDelivery.providerMessageId`, `InboundEmailDelivery.senderEmail`, `InboundEmailDelivery.subject`, `InboundEmailDelivery.receivedAt`, `InboundEmailDelivery.state`, `InboundEmailDelivery.authenticationResults`, `InboundEmailDelivery.failureCode`, `InboundEmailDelivery.documentId`, `InboundEmailDelivery.commentId`, `InboundEmailDelivery.createdAt`, `InboundEmailDelivery.updatedAt`, and `InboundEmailDelivery.expiresAt`.
- [ ] T006 Implement durable original-message source relations in `server/models/DocumentEmailSource.ts`; use `data-model.md` as the canonical definition for `DocumentEmailSource.id`, `DocumentEmailSource.documentId`, `DocumentEmailSource.attachmentId`, `DocumentEmailSource.provider`, `DocumentEmailSource.providerMessageId`, `DocumentEmailSource.senderUserId`, `DocumentEmailSource.senderEmail`, `DocumentEmailSource.subject`, `DocumentEmailSource.messageDate`, `DocumentEmailSource.operation`, and `DocumentEmailSource.createdAt`.
- [ ] T007 Implement thread-scoped reply token and comment idempotency/source models in `server/models/CommentEmailReplyToken.ts` and `server/models/CommentEmailSource.ts`; use `data-model.md` as the canonical definition for `CommentEmailReplyToken.id`, `CommentEmailReplyToken.teamId`, `CommentEmailReplyToken.rootCommentId`, `CommentEmailReplyToken.tokenHash`, `CommentEmailReplyToken.tokenEncrypted`, `CommentEmailReplyToken.createdAt`, `CommentEmailReplyToken.revokedAt`, `CommentEmailSource.id`, `CommentEmailSource.commentId`, `CommentEmailSource.teamId`, `CommentEmailSource.provider`, `CommentEmailSource.providerMessageId`, `CommentEmailSource.senderUserId`, and `CommentEmailSource.receivedAt`.
- [ ] T008 Add the default-disabled `TeamPreference.emailToOutline` setting and workspace administrator update validation in `server/models/Team.ts`, `server/routes/api/teams/schema.ts`, and `server/routes/api/teams/teams.ts`; use `data-model.md` as the canonical definition for `TeamPreference.emailToOutline`.
- [ ] T009 [P] Verify Mailgun HMAC-SHA256 signatures in constant time, reject stale timestamps, and normalize the envelope recipient and raw MIME in `server/services/email/MailgunInboundEmailProvider.ts`.
- [ ] T010 [P] Validate trusted SNS certificate URLs and signatures, require the configured topic and bucket, validate S3 object keys, and read SES MIME within configured byte limits in `server/services/email/SesInboundEmailProvider.ts`.
- [ ] T011 Add request-size enforcement before buffering, the raw-body allowlist, and public webhook routes for `POST /api/email.mailgun/mime` and `POST /api/email.ses.webhooks` in `server/routes/api/index.ts` and `server/routes/api/email/email.ts`.
- [ ] T012 Implement durable inbound job enqueueing, provider/message deduplication, shared dispatch, and retry handling in `server/queues/tasks/InboundEmailTask.ts` and `server/commands/inboundEmailProcessor.ts`.
- [ ] T013 Implement scheduled cleanup of delivery-history rows after their retention period in `server/queues/tasks/CleanupInboundEmailDeliveriesTask.ts`.
- [ ] T014 [P] Verify Mailgun and SES signature, envelope-recipient, and normalization behavior in `server/services/email/InboundEmailProvider.test.ts`.
- [ ] T015 Verify shared queueing, duplicate delivery, retry, and safe rejection behavior in `server/commands/inboundEmailProcessor.test.ts`.

**Checkpoint**: Authenticated provider events normalize to a durable, deduplicated job and the shared data model is available to each story.

---

## Phase 3: User Story 1 - Create a page from email (Priority: P1) 🎯 MVP

**Goal**: A permitted sender can email a collection address to create a published page with durable attachments, sender attribution, an accessible original message, and a confirmation link.

**Independent Test**: Send HTML and plain-text messages from an active collection viewer to an enabled address; verify the published page title/body, attachments and linked images, sender attribution, original-message permissions, and confirmation link.

### Tests for User Story 1

- [ ] T016 [P] [US1] Verify HTML/plain-text conversion, attachment handling, attribution, access control, and confirmation behavior in `server/commands/inboundEmailPageCreator.test.ts`.
- [ ] T017 [P] [US1] Verify original-message lookup authorizes through the canonical document and returns not-found for inaccessible sources in `server/routes/api/email/email.test.ts`.

### Implementation for User Story 1

- [ ] T018 [US1] Parse MIME, convert HTML or plain text to Outline content, fetch linked images through the existing SSRF-aware helper with the configured internal-host allowlist, and enforce streaming attachment limits in `server/models/helpers/InboundEmailHelper.tsx`.
- [ ] T019 [US1] Create a published top-level page under the address enabler while recording sender attribution and the original MIME source in `server/commands/inboundEmailPageCreator.ts`.
- [ ] T020 [US1] Add an authorized original-message presenter and `documents.emailSource` handler in `server/presenters/DocumentEmailSourcePresenter.ts` and `server/routes/api/email/email.ts`.
- [ ] T021 [US1] Send a successful page-filing confirmation with the page title and link in `server/emails/templates/InboundEmailConfirmationEmail.tsx`.
- [ ] T022 [US1] Connect the shared processor's collection-message path to page creation and persist the filed outcome atomically in `server/commands/inboundEmailProcessor.ts`.

**Checkpoint**: A collection viewer can create and access an email-authored page independently of append, reply, and management flows.

---

## Phase 4: User Story 2 - Reply to a comment by email (Priority: P1)

**Goal**: A permitted active user can reply to a notification by email, with reply text cleaned, the correct author and thread retained, and ordinary notifications continuing.

**Independent Test**: Reply to a comment notification from the registered address of a permitted active user; verify the cleaned reply appears under that user in the correct thread, a resolved thread reopens, and subscribers receive normal notifications.

### Tests for User Story 2

- [ ] T023 [P] [US2] Verify sender matching, comment permission, quote/signature removal, duplicate suppression, resolved-thread reopening, and notifications in `server/commands/commentEmailReplyHandler.test.ts`.

### Implementation for User Story 2

- [ ] T024 [US2] Create and resolve opaque thread reply tokens, and add a reply address only when workspace email and provider configuration are active, in `server/commands/commentEmailReplyTokenCreator.ts` and `server/emails/templates/CommentCreatedEmail.tsx`.
- [ ] T025 [US2] Normalize provider-stripped or quoted email reply content and add replies through the context-aware comment path with current workspace permission checks in `server/models/helpers/EmailReplyHelper.ts` and `server/commands/commentEmailReplyHandler.ts`.
- [ ] T026 [US2] Persist the comment source/idempotency relation and reopen resolved root threads transactionally in `server/commands/commentEmailReplyHandler.ts`.
- [ ] T027 [US2] Dispatch token-addressed messages from the shared processor to the reply handler and record the comment delivery outcome in `server/commands/inboundEmailProcessor.ts`.

**Checkpoint**: Email replies create one authorized comment in the notified thread and preserve standard comment notifications.

---

## Phase 5: User Story 3 - Append an email to an existing page (Priority: P2)

**Goal**: A sender who can view a collection and target page can append a dated section without edit permission, while inaccessible targets silently fall back to a new page.

**Independent Test**: Send to an enabled collection address with a page UUID and full slug; verify each accessible target receives the dated subject/body section without changes to earlier content or sharing, while an inaccessible or missing target creates a new page without disclosing target details.

### Tests for User Story 3

- [ ] T028 [P] [US3] Verify UUID and slug targeting, view-only append, concurrent state preservation, fallback behavior, and confirmation context in `server/commands/inboundEmailAppender.test.ts`.

### Implementation for User Story 3

- [ ] T029 [US3] Resolve UUID or full slug to a canonical document ID after address lookup and authorize collection and target visibility in `server/commands/inboundEmailAppender.ts`.
- [ ] T030 [US3] Lock the target with `NO_KEY_UPDATE`, reload collaborative state under the lock, append the dated subject/body through `DocumentHelper.applyToState`, normalize the trailing node, and preserve sharing and existing content in `server/commands/inboundEmailAppender.ts`.
- [ ] T031 [US3] Fall back to the page-creation path for missing or inaccessible targets without returning target details in `server/commands/inboundEmailAppender.ts`.
- [ ] T032 [US3] Record sender activity and original-message source, then include the page link and preceding paragraph in the append confirmation in `server/commands/inboundEmailAppender.ts` and `server/emails/templates/InboundEmailConfirmationEmail.tsx`.
- [ ] T033 [US3] Route addressed page targets through append processing and persist the appended outcome atomically in `server/commands/inboundEmailProcessor.ts`.

**Checkpoint**: UUID and slug append targets work for view-only senders, and inaccessible targets remain undisclosed.

---

## Phase 6: User Story 4 - Manage collection email and review deliveries (Priority: P2)

**Goal**: Collection managers control one active address and review recent outcomes; collection viewers can find and copy the active address.

**Independent Test**: Enable an address as a manager, view and copy it as a contributor, rotate it and verify the previous generation is rejected, disable it, and review manager-only delivery history limited to 30 days.

### Tests for User Story 4

- [ ] T034 [P] [US4] Verify enable, disable, rotate, role checks, reader address visibility, and cursor-paginated safe delivery history in `server/routes/api/collectionEmails/collectionEmails.test.ts`.
- [ ] T035 [P] [US4] Verify collection address instructions, manager controls, and delivery history rendering in `app/scenes/Collection/components/EmailSettings.test.tsx`.

### Implementation for User Story 4

- [ ] T036 [US4] Implement atomic enable, disable, and rotate commands with active-address uniqueness and immediate old-token invalidation in `server/commands/collectionEmailUpdater.ts`.
- [ ] T037 [US4] Add manager-only collection email mutation and paginated delivery endpoints, plus reader-authorized active-address presentation, in `server/routes/api/collectionEmails/collectionEmails.ts` and `server/presenters/CollectionEmailPresenter.ts`.
- [ ] T038 [US4] Add safe delivery-history presentation with authentication results, failure codes, authorized page links, and no message content in `server/presenters/InboundEmailDeliveryPresenter.ts`.
- [ ] T039 [US4] Add client address/delivery models and collection email store actions in `app/models/CollectionEmail.ts` and `app/stores/CollectionEmailStore.ts`.
- [ ] T040 [US4] Add collection overview instructions, copy action, manager enable/disable/rotate controls, and recent delivery history in `app/scenes/Collection/components/EmailSettings.tsx` and `app/scenes/Collection/components/Overview.tsx`.
- [ ] T041 [US4] Add the workspace administrator Email to Outline preference control in `app/scenes/Settings/Preferences.tsx`.

**Checkpoint**: Managers control address generations and inspect delivery outcomes while viewers can discover the active address.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete provider setup documentation and validate the feature against its end-to-end scenarios.

- [ ] T042 [P] Document Amazon SES and Mailgun self-hosted setup, required environment configuration, and a sub-ten-minute setup path in `README.md`.
- [ ] T043 Validate the implemented migration, focused feature tests, provider-backed flow, size limits, and retention scenarios against `specs/001-email-to-outline/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; shared DTO and provider configuration tasks can begin immediately.
- **Foundational (Phase 2)**: Depends on Phase 1 and blocks all story work. It provides the schema, models, provider adapters/routes, durable queueing, and cleanup.
- **User Stories (Phases 3–6)**: Each depends on the shared foundation. Stories can be implemented in parallel after Phase 2, subject to shared-file coordination for `server/commands/inboundEmailProcessor.ts` and templates.
- **Polish (Phase 7)**: Depends on the desired stories being complete.

### User Story Dependencies

- **US1 (P1)**: Depends only on Setup and Foundational phases; MVP increment.
- **US2 (P1)**: Depends only on Setup and Foundational phases; can proceed independently of US1.
- **US3 (P2)**: Depends only on Setup and Foundational phases; uses the shared message conversion and processor interfaces.
- **US4 (P2)**: Depends only on Setup and Foundational phases; can proceed independently of content processing stories.

### Within Each User Story

- Write the listed tests before implementing the story behavior.
- Implement helpers and core commands before wiring the shared processor or UI.
- Complete each story's independent test criteria before treating it as delivered.

### Parallel Opportunities

- T001 and T002 can run in parallel; T009 and T010 can run in parallel.
- T014 and T015 can run in parallel after the shared provider/processor implementation is in place.
- US1 and US2 test tasks can run in parallel with US3 and US4 test tasks after Phase 2; the four stories can then be assigned independently, coordinating shared processor/template edits.
- In US4, API tests and UI tests are separate files; API/presenter work and client model/store/UI work can proceed in parallel after the foundation.
- T042 can run independently of implementation once provider configuration names are settled; T043 requires implemented behavior.

## Parallel Example: User Story 1

```bash
# Validate original-message authorization independently from page creation behavior:
Task: "Verify original-message lookup authorizes through the canonical document and returns not-found for inaccessible sources in server/routes/api/email/email.test.ts"
Task: "Verify HTML/plain-text conversion, attachment handling, attribution, access control, and confirmation behavior in server/commands/inboundEmailPageCreator.test.ts"
```

## Parallel Example: User Story 4

```bash
# Develop and validate the management API and the collection interface in separate files:
Task: "Verify enable, disable, rotate, role checks, reader address visibility, and cursor-paginated safe delivery history in server/routes/api/collectionEmails/collectionEmails.test.ts"
Task: "Verify collection address instructions, manager controls, and delivery history rendering in app/scenes/Collection/components/EmailSettings.test.tsx"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2 so verified inbound messages can be queued and deduplicated.
2. Complete Phase 3 and validate page creation, sender access, original-message authorization, and confirmation independently.
3. Release the collection-email page capture workflow as the MVP increment.

### Incremental Delivery

1. Complete shared provider ingress and persistence.
2. Add US1 page creation and validate it independently.
3. Add US2 email comment replies, then US3 append, validating each independently.
4. Add US4 address controls and delivery history; complete provider setup documentation and quickstart validation.

### Parallel Team Strategy

1. Complete Setup and Foundational phases together.
2. Assign US1 page creation, US2 comment replies, US3 append, and US4 management to separate implementers after Phase 2.
3. Coordinate the small shared edits to `server/commands/inboundEmailProcessor.ts` and `server/emails/templates/InboundEmailConfirmationEmail.tsx` before integrating each story.

## Notes

- `[P]` tasks touch separate files and have no dependency on incomplete tasks.
- `[US#]` labels map implementation and test work to the priorities in `spec.md`.
- `data-model.md` is canonical for field constraints; model tasks cite every constrained field they implement.
- Original message storage follows the related page's access rules; delivery history never returns raw content.
- Workspace feature disablement and address state are rechecked immediately before content side effects.
