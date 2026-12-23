---

description: "Task list for Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: No test implementation tasks are included because the feature specification does not explicitly request TDD or test-writing work. Each story retains an independent validation criterion below.

**Organization**: Tasks are grouped by user story. Complete the setup and foundational phases first, then deliver the stories in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with another marked task because it touches separate files and has no unfinished dependency.
- **[Story]**: Story traced to `spec.md` (US1–US5).
- Each task names the implementation file path.

## Path Conventions

This feature extends the existing Outline monorepo under `server/`, `app/`, and `shared/`, with feature documentation under `specs/001-email-to-outline/`.

## Phase 1: Setup

**Purpose**: Add deployment configuration needed by both supported inbound providers.

- [X] T001 Add inbound email domain, provider credentials, provider selection, expected SES topic/region/S3 settings, Mailgun signing key, and deployment enable switch to `server/env.ts` and `.env.sample`.

## Phase 2: Foundational

**Purpose**: Establish the shared inbound message contract and bounded request settings used by provider adapters and processing.

- [X] T002 Define the normalized provider-neutral inbound message and authentication-result types in `server/types/InboundEmail.ts`, and add shared recipient parsing and configured size/time limit helpers in `server/utils/inboundEmail.ts`.

**Checkpoint**: Provider-specific routes and story implementation can now use one normalized message shape and deployment configuration.

## Phase 3: User Story 1 - Set Up a Collection Email Address (Priority: P1)

**Goal**: Let collection managers create, copy, rotate, and disable a collection address, while exposing it only to collection readers and letting workspace administrators disable intake.

**Independent Test**: Enable email on a collection, copy and rotate its address, disable it, and confirm the old address is inactive; verify readers can see the active address, non-readers cannot, and the workspace switch suppresses intake availability.

### Implementation for User Story 1

- [X] T003 [US1] Add the `CollectionEmailAddress` Sequelize model and migration in `server/models/CollectionEmailAddress.ts` and `server/migrations/<timestamp>-create-collection-email-addresses.js`, including relationships and one-active-address-per-collection partial unique index. Implement fields and rules cited from `data-model.md`: `CollectionEmailAddress.id`, `CollectionEmailAddress.teamId`, `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.ownerId`, `CollectionEmailAddress.localPart`, `CollectionEmailAddress.status`, `CollectionEmailAddress.replacedById`, `CollectionEmailAddress.createdAt`, `CollectionEmailAddress.updatedAt`, and `CollectionEmailAddress.disabledAt`.
- [X] T004 [US1] Implement transactional address issuance and rotation, cryptographically random normalized local parts, retired-address preservation, and collection-manager authorization in `server/commands/collectionEmailAddressCreator.ts` and `server/commands/collectionEmailAddressUpdater.ts`.
- [X] T005 [US1] Add create, rotate, and disable RPC schemas and handlers, require collection email management permission, and reject address mutations through the general collection update payload in `server/routes/api/collections/schema.ts` and `server/routes/api/collections/collections.ts`.
- [X] T006 [US1] Present the active address only after collection read authorization, and omit it from public/share presenters, in `server/presenters/collection.ts`.
- [X] T007 [US1] Persist the administrator-controlled intake switch, restrict its update to workspace administrators, and make its effective value require deployment configuration in `server/models/Team.ts`, `server/routes/api/teams/schema.ts`, `server/routes/api/teams/teams.ts`, and `server/utils/emailInbound.ts` (Team setting: `data-model.md` `Team.emailIntakeEnabled`).
- [X] T008 [US1] Add collection address and workspace intake fields to client models and RPC state types in `app/models/Collection.ts`, `app/models/Team.ts`, and `shared/types/team.ts`.
- [X] T009 [US1] Add address create, rotate, and disable actions to the collections client store in `app/stores/CollectionsStore.ts`.
- [X] T010 [US1] Add an accessible collection email address panel with copy, enable, rotate, and disable controls to `app/scenes/Collection/components/CollectionEmailSettings.tsx`, and mount it from `app/scenes/Collection/index.tsx`.
- [X] T011 [US1] Add the workspace administrator email intake toggle to `app/scenes/Settings/Details.tsx`.

**Checkpoint**: Collection managers can manage an address, authorized readers can see it, and administrators can switch workspace intake off.

## Phase 4: User Story 2 - Create a Page from Email (Priority: P1)

**Goal**: Accept authenticated SES and Mailgun messages durably, then create a published page with converted content, sender attribution, and page-scoped source files.

**Independent Test**: With an active collection address, submit a valid provider message from an active account that can read the collection; verify a published page, readable content, sender attribution, supported attachments/images, original message, and confirmation link. Verify duplicate delivery does not create duplicate content and oversized files are omitted.

### Implementation for User Story 2

- [X] T012 [US2] Add the `EmailDelivery` Sequelize model and migration in `server/models/EmailDelivery.ts` and `server/migrations/<timestamp>-create-email-deliveries.js`, including target-scoped Message-ID and provider-delivery uniqueness and delivery state transitions. Implement fields and rules cited from `data-model.md`: `EmailDelivery.id`, `EmailDelivery.teamId`, `EmailDelivery.targetType`, `EmailDelivery.collectionId`, `EmailDelivery.collectionEmailAddressId`, `EmailDelivery.commentRootId`, `EmailDelivery.provider`, `EmailDelivery.providerDeliveryId`, `EmailDelivery.messageId`, `EmailDelivery.senderEmail`, `EmailDelivery.headerFrom`, `EmailDelivery.subject`, `EmailDelivery.receivedAt`, `EmailDelivery.authenticationResults`, `EmailDelivery.status`, `EmailDelivery.attemptCount`, `EmailDelivery.outcomeDetail`, `EmailDelivery.documentId`, `EmailDelivery.originalAttachmentId`, `EmailDelivery.processedAt`, `EmailDelivery.createdAt`, and `EmailDelivery.updatedAt`.
- [X] T013 [P] [US2] Implement the SES SNS ingress adapter at `POST /api/email/inbound/ses`, validating SNS signatures, certificate URL, configured topic and region, and subscription confirmation; route using envelope recipients, retrieve the raw MIME object from S3, and enforce bounded reads in `server/routes/api/email/inbound/ses.ts`.
- [X] T014 [P] [US2] Implement the Mailgun multipart ingress adapter at `POST /api/email/inbound/mailgun`, verifying timestamp/token HMAC in constant time, enforcing timestamp tolerance and replay protection, streaming multipart limits, and using envelope sender/recipient in `server/routes/api/email/inbound/mailgun.ts`.
- [X] T015 [US2] Persist normalized collection and comment-target deliveries before provider acknowledgment, resolve duplicate provider IDs and target-scoped Message-IDs idempotently, then enqueue after commit in `server/commands/inboundEmailDeliveryCreator.ts` and `server/routes/api/email/inbound/index.ts`.
- [X] T016 [US2] Add the durable delivery queue task with initial processing plus at most three retries, safe terminal failure state, and recovery for committed deliveries whose enqueue failed in `server/queues/tasks/ProcessInboundEmailTask.ts` and `server/queues/tasks/index.ts`.
- [X] T017 [US2] Implement collection delivery authorization and page creation: match the SMTP envelope sender case-insensitively to an active workspace account, require read access to the addressed collection, file under the address owner when the sender cannot create there, preserve the received subject, create a published top-level page, and record the actual sender in page activity/header metadata in `server/commands/inboundEmailProcessor.ts`, `server/commands/documentCreator.ts`, `server/models/Document.ts`, and `app/scenes/Document/components/Header.tsx`.
- [X] T018 [US2] Parse MIME with the existing mailparser dependency, convert HTML or plain text through `DocumentConverter`, preserve supported structures and CID images, enforce workspace upload limits, retain the original `.eml`, and associate accepted files with the resulting page in `server/commands/emailMessageContentImporter.ts` and `server/commands/attachmentCreator.ts` (source and ownership rules: `data-model.md` `Document.email source attribution`, `EmailDelivery.originalAttachmentId`, and `Attachment.document-scoped access flag`).
- [X] T019 [US2] Copy linked images through the existing filtered fetch path with allowlist, redirect, timeout, content-type, and streaming byte checks in `server/commands/emailMessageContentImporter.ts` and `server/utils/fetch.ts`.
- [X] T020 [US2] Mark email-origin attachments as document-scoped and enforce document-read authorization for their redirects without changing other private attachment behavior in `server/models/Attachment.ts` and `server/routes/api/attachments/attachments.ts` (`data-model.md` `Attachment.document-scoped access flag`).
- [X] T021 [US2] Send the matched account a capture confirmation containing the resulting page title and link using `server/emails/templates/EmailCaptureConfirmationEmail.tsx` and register it in `server/emails/templates/index.ts`.

**Checkpoint**: Signed provider messages are acknowledged only after durable acceptance and produce one authorized, attributed page with retained content.

## Phase 5: User Story 3 - Add Email to an Existing Page (Priority: P2)

**Goal**: Route an optional page identifier in the recipient local part and append a dated section to the resolved page, falling back to new page creation when the target is missing.

**Independent Test**: Send messages to an address with a short page ID and a full slug; verify each appends a dated titled section without changing prior content or access, including to a page in another collection and without sender edit access. Verify an unknown identifier creates a new collection page and append confirmation includes the preceding paragraph when available.

### Implementation for User Story 3

- [X] T022 [US3] Parse optional `+pageIdentifier` recipient suffixes and resolve short IDs or full slugs to canonical document IDs before writes in `server/utils/inboundEmail.ts` and `server/commands/inboundEmailProcessor.ts`.
- [X] T023 [US3] Implement append as a dated subject/body section using a target-document row lock, ProseMirror fragments, and `DocumentHelper.applyToState` through the existing document save/event pipeline in `server/commands/inboundEmailAppender.ts` and `server/models/helpers/DocumentHelper.tsx`.
- [X] T024 [US3] Allow append after confirming the sender can read the addressed collection, without requiring edit permission on the target page or changing its access; fall back to the User Story 2 page creator when lookup fails in `server/commands/inboundEmailProcessor.ts`.
- [X] T025 [US3] Include the appended page title, link, and immediately preceding paragraph when present in the existing confirmation flow in `server/emails/templates/EmailCaptureConfirmationEmail.tsx`.

**Checkpoint**: Valid targets receive a serialized append while missing targets use the existing page-creation path.

## Phase 6: User Story 4 - Reply to a Comment by Email (Priority: P2)

**Goal**: Add eligible email replies to the correct comment thread with normal authorization, attribution, notifications, and resolved-thread reopening.

**Independent Test**: Reply to a threaded comment notification from an active account authorized to comment; verify quoted text/signature are removed, the reply is attributed correctly, normal subscribers are notified, and a resolved thread reopens. Verify unknown, inactive, or unauthorized senders create no comment.

### Implementation for User Story 4

- [X] T026 [US4] Add the reusable `CommentEmailReplyToken` Sequelize model and migration in `server/models/CommentEmailReplyToken.ts` and `server/migrations/<timestamp>-create-comment-email-reply-tokens.js`, store only a unique token hash, and invalidate tokens when their root comment/document is permanently removed or intake is disabled. Implement fields cited from `data-model.md`: `CommentEmailReplyToken.id`, `CommentEmailReplyToken.teamId`, `CommentEmailReplyToken.documentId`, `CommentEmailReplyToken.rootCommentId`, `CommentEmailReplyToken.tokenHash`, `CommentEmailReplyToken.createdAt`, and `CommentEmailReplyToken.updatedAt`.
- [X] T027 [US4] Generate or load an opaque root-thread reply token and add its configured inbound address as Reply-To while preserving Message-ID, References, and In-Reply-To threading in `server/models/Notification.ts`, `server/emails/templates/BaseEmail.tsx`, and `server/emails/mailer.tsx`.
- [X] T028 [US4] Implement comment delivery processing: match the envelope sender to an active workspace account, recheck comment authorization, strip quoted text/signatures, reopen resolved roots transactionally, and create replies through `Comment.createWithCtx` in `server/commands/emailCommentReplier.ts`.
- [X] T029 [US4] Suppress reply addresses when effective workspace/deployment intake is disabled and route accepted reply-token deliveries into `emailCommentReplier` in `server/commands/inboundEmailProcessor.ts` and `server/emails/templates/CommentCreatedEmail.tsx`.

**Checkpoint**: Eligible replies follow Outline's normal comment event and subscriber-notification path; rejected senders do not mutate threads.

## Phase 7: User Story 5 - Review Recent Email Delivery (Priority: P3)

**Goal**: Let collection managers review the last 30 days of delivery outcomes and links to resulting pages.

**Independent Test**: Produce filed, appended, unknown-sender, disabled-address, and failed deliveries; verify managers see time, sender, subject, safe outcome, SPF/DKIM/DMARC results, and page links where relevant. Verify entries older than 30 days are absent and non-managers are denied.

### Implementation for User Story 5

- [X] T030 [US5] Add an email delivery presenter for safe status, outcome detail, authentication results, and resulting page link in `server/presenters/emailDelivery.ts`, using `EmailDelivery.receivedAt`, `EmailDelivery.senderEmail`, `EmailDelivery.subject`, `EmailDelivery.status`, `EmailDelivery.outcomeDetail`, `EmailDelivery.authenticationResults`, and `EmailDelivery.documentId` from `data-model.md`.
- [X] T031 [US5] Add the `collections.emailDeliveries.list` RPC schema and handler with collection-manager authorization, newest-first pagination, and an enforced `receivedAt >= now - 30 days` cutoff in `server/routes/api/collections/schema.ts` and `server/routes/api/collections/collections.ts`, using `EmailDelivery.receivedAt`, `EmailDelivery.collectionEmailAddressId`, and `EmailDelivery.collectionId` from `data-model.md`.
- [X] T032 [US5] Add delivery history client model/store fetch and collection manager history UI showing safe outcomes, auth results, and page links in `app/models/EmailDelivery.ts`, `app/stores/CollectionsStore.ts`, and `app/scenes/Collection/components/EmailDeliveryHistory.tsx`.
- [X] T033 [P] [US5] Add scheduled cleanup for delivery metadata older than 30 days while preserving original messages attached to retained pages in `server/queues/tasks/CleanupOldEmailDeliveriesTask.ts` and `server/queues/tasks/index.ts`.

**Checkpoint**: Managers can diagnose recent outcomes while the server-enforced date window remains effective if cleanup runs late.

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Keep operator setup and deployment behavior aligned with the implemented provider and workspace controls.

- [X] T034 Update the existing self-hosted inbound email configuration and setup steps to match the implemented environment names and provider paths in `specs/001-email-to-outline/quickstart.md`.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; config is consumed by the shared foundation and provider adapters.
- **Foundational (Phase 2)**: Depends on Setup; establishes the message shape and shared bounded-input helpers.
- **User Stories (Phase 3+)**: Depend on the foundational phase. Complete US1 before enabling real collection addresses; US2 supplies durable collection processing used by US3 and shared ingress used by US4. US5 reads delivery records produced by US2 and US4.
- **Polish (Phase 8)**: Depends on the provider and workspace configuration paths being implemented.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; provides managed addresses and the workspace intake gate.
- **US2 (P1)**: Starts after Phase 2; operational use depends on an address from US1. Owns collection message persistence, provider adapters, and page creation.
- **US3 (P2)**: Depends on US2 page creation and shared delivery processing for its missing-target fallback.
- **US4 (P2)**: Depends on US2 provider ingress and durable delivery queue, plus the intake gate from US1.
- **US5 (P3)**: Depends on US2 delivery persistence and outcomes; comment delivery outcomes from US4 are excluded from collection history.

### Parallel Opportunities

- After T012, T013 and T014 can be implemented in parallel because SES and Mailgun adapters use separate files and the same normalized inbound contract.
- Within US5, cleanup scheduling (T033) can proceed in parallel with client history work (T032) once the delivery model exists.
- US3, US4, and US5 can be staffed separately after their stated US2/US1 prerequisites are complete.

## Parallel Example: Provider Adapters (US2)

```text
Task: T013 SES SNS/S3 ingress in server/routes/api/email/inbound/ses.ts
Task: T014 Mailgun signed multipart ingress in server/routes/api/email/inbound/mailgun.ts
```

## Implementation Strategy

### MVP First

1. Complete Phase 1 and Phase 2.
2. Complete US1 address management and workspace intake control.
3. Complete US2 signed provider ingestion and collection page creation.
4. Validate the US1 and US2 independent criteria before broadening delivery.

### Incremental Delivery

1. Deliver managed collection addresses and workspace control (US1).
2. Deliver inbound page creation with durable idempotency (US2).
3. Add append-by-email (US3) and comment replies (US4) as separate increments.
4. Add manager delivery history and retention (US5).
5. Complete self-hosted setup alignment.

### Parallel Team Strategy

1. Complete Setup and Foundational phases together.
2. Assign address management (US1) and provider adapter work (US2) after agreeing on the shared delivery contract.
3. After durable provider processing is in place, assign append (US3), comment replies (US4), and delivery history (US5) to separate owners subject to the dependency graph.

## Notes

- [P] marks tasks on distinct files that can proceed concurrently after their dependencies.
- Story labels identify user-story implementation tasks; setup, foundational, and polish tasks intentionally have no story label.
- Data-model task descriptions cite canonical fields instead of duplicating their constraints.
