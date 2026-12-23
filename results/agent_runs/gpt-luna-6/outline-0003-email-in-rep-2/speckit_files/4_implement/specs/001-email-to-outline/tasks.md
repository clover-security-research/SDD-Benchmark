---
description: "Task list for Email to Outline"
---

# Tasks: Email to Outline

**Input**: Design documents from `/specs/001-email-to-outline/`

**Prerequisites**: `plan.md`, `spec.md`; also `research.md`, `data-model.md`, `contracts/inbound-email.md`, and `quickstart.md`

**Tests**: No separate test-authoring tasks are included because the specification does not explicitly request them. Each story retains an independent acceptance criterion for implementation verification.

**Organization**: Tasks are grouped by user story in priority order. Shared persistence and inbound processing are foundational prerequisites.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with another task because it changes different files and has no dependency on unfinished tasks.
- **[Story]**: User story label for story-specific tasks.
- Every task includes the target file path.

## Path Conventions

- Server code uses `server/` for Koa routes, commands, models, migrations, converters, queues, and email templates.
- Client code uses `app/` for React scenes, models, and stores.
- Shared API types use `shared/` when a type must be used by both client and server.

---

## Phase 1: Setup

**Purpose**: Add the deployment configuration needed for authenticated inbound email providers.

- [X] T001 Add inbound email provider, signing, domain, payload-limit, and SES receipt configuration to `server/env.ts` and `.env.sample`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish durable address/delivery state and the shared verified-receipt processing path before story-specific content handling.

- [X] T002 Create Sequelize models and a migration for collection addresses, reply addresses, delivery records, and the team email flag in `server/models/CollectionEmailAddress.ts`, `server/models/EmailReplyAddress.ts`, `server/models/InboundEmailDelivery.ts`, `server/models/Team.ts`, and `server/migrations/<timestamp>-create-inbound-email-tables.js`; implement the canonical fields and constraints from `data-model.md` for `CollectionEmailAddress.id`, `CollectionEmailAddress.teamId`, `CollectionEmailAddress.collectionId`, `CollectionEmailAddress.addressToken`, `CollectionEmailAddress.enabled`, `CollectionEmailAddress.enabledById`, `CollectionEmailAddress.enabledAt`, `CollectionEmailAddress.disabledAt`, `CollectionEmailAddress.createdAt`, `CollectionEmailAddress.updatedAt`, `EmailReplyAddress.id`, `EmailReplyAddress.teamId`, `EmailReplyAddress.threadId`, `EmailReplyAddress.addressToken`, `EmailReplyAddress.enabled`, `EmailReplyAddress.createdAt`, `EmailReplyAddress.updatedAt`, `InboundEmailDelivery.id`, `InboundEmailDelivery.teamId`, `InboundEmailDelivery.collectionEmailAddressId`, `InboundEmailDelivery.emailReplyAddressId`, `InboundEmailDelivery.provider`, `InboundEmailDelivery.providerMessageId`, `InboundEmailDelivery.idempotencyKey`, `InboundEmailDelivery.senderEmail`, `InboundEmailDelivery.subject`, `InboundEmailDelivery.receivedAt`, `InboundEmailDelivery.mailChecks`, `InboundEmailDelivery.status`, `InboundEmailDelivery.outcome`, `InboundEmailDelivery.senderUserId`, `InboundEmailDelivery.documentId`, `InboundEmailDelivery.commentId`, `InboundEmailDelivery.processedAt`, `InboundEmailDelivery.expiresAt`, `InboundEmailDelivery.createdAt`, `InboundEmailDelivery.updatedAt`, and `Team.emailEnabled`.
- [X] T003 Implement Mailgun signature verification and SES SNS/S3 verification, envelope-recipient resolution, independent delivery registration for each valid recipient, bounded raw-message intake, durable delivery registration, and duplicate acknowledgement in `server/routes/api/email/inbound.ts`, `server/routes/api/email/schema.ts`, and `server/commands/inboundEmailReceiver.ts`.
- [X] T004 Implement atomic delivery claiming, terminal-state protection, per-delivery dispatch, idempotent queueing, and 30-day delivery cleanup in `server/queues/tasks/InboundEmailTask.ts`, `server/queues/tasks/CleanupInboundEmailDeliveriesTask.ts`, and `server/queues/queue.ts`.

**Checkpoint**: Provider receipts are authenticated, bounded, persisted, deduplicated, and queued without mutating content in the request handler.

---

## Phase 3: User Story 1 - Forward email into a collection (Priority: P1) 🎯 MVP

**Goal**: Let an active collection viewer file a message as a published page with readable content, accessible source material, sender attribution, and confirmation.

**Independent Test**: Enable an address for a collection, send a message from an active viewer, and verify a published root-level page contains the subject and converted body, eligible attachments, source message, and actual sender attribution; verify the sender receives the page link.

### Implementation for User Story 1

- [X] T005 [P] [US1] Convert parsed HTML or plain-text email bodies into sanitized Outline document content, preserving tables, lists, links, and inline images in `server/converters/InboundEmailConverter.ts`.
- [X] T006 [US1] Implement collection-message processing that resolves an active non-suspended sender, checks collection visibility, creates the published root page, preserves subject prefixes, stores eligible attachments and the original `.eml`, attributes view-only submissions to the endpoint enabler, and records the terminal delivery outcome in `server/commands/inboundCollectionEmailProcessor.ts`.
- [X] T007 [US1] Expose sender attribution separately from page creator in `server/presenters/document.ts` and render both identities in `app/scenes/Document/components/DocumentMeta.tsx`.
- [X] T008 [US1] Implement transactional first-time collection address enablement and return the generated address to the manager in `server/commands/collectionEmailAddressCreator.ts`, `server/routes/api/collections/schema.ts`, and `server/routes/api/collections/collections.ts`.
- [X] T009 [US1] Add collection address enable/copy controls for authorized managers and display the enabled address to collection viewers in `app/scenes/Collection/components/CollectionMeta.tsx`, `app/models/Collection.ts`, and `app/stores/CollectionsStore.ts`.
- [X] T010 [US1] Send a success confirmation with page title and link after page creation in `server/emails/templates/InboundEmailFiledEmail.tsx` and `server/commands/inboundCollectionEmailProcessor.ts`.

**Checkpoint**: A viewer can receive an address-enabled collection page from one eligible email without granting the sender additional permissions.

---

## Phase 4: User Story 2 - Append an email to an existing page (Priority: P1)

**Goal**: Append an email as a dated section while preserving existing page content and sharing settings, including for view-only senders and pages in another collection.

**Independent Test**: Send a message to an enabled collection address with a visible short page ID or full slug; verify the dated section is appended, prior content and sharing remain unchanged, and the confirmation includes the link and preceding paragraph. Verify missing or inaccessible targets fall back to a new collection page.

### Implementation for User Story 2

- [X] T011 [US2] Resolve optional short IDs and full slugs to canonical visible page IDs and fall back to page creation for missing or inaccessible targets in `server/commands/inboundCollectionEmailProcessor.ts`.
- [X] T012 [US2] Append the dated subject/body section under a target document row lock and save through the existing revision and collaboration path without requiring edit permission in `server/commands/inboundDocumentAppender.ts`.
- [X] T013 [US2] Attach eligible files and the original `.eml` to the append target while preserving its access boundary in `server/commands/inboundDocumentAppender.ts`.
- [X] T014 [US2] Include the target page title, link, and immediately preceding paragraph in append confirmations in `server/emails/templates/InboundEmailFiledEmail.tsx` and `server/commands/inboundDocumentAppender.ts`.

**Checkpoint**: A sender who can view both the addressed collection and target page can append without editing permissions or content disclosure through fallback behavior.

---

## Phase 5: User Story 3 - Reply to a comment notification by email (Priority: P1)

**Goal**: Let an active permitted user reply to a comment notification from email, with the reply attributed to that user and attached to the correct thread.

**Independent Test**: Reply to a comment notification, including quoted text and a signature; verify one reply appears under the replying account in the correct thread, normal notifications run, resolved threads reopen when permitted, and unauthorized replies create no comment.

### Implementation for User Story 3

- [X] T015 [US3] Create and resolve opaque thread reply addresses without embedding recipient identity in `server/commands/emailReplyAddressCreator.ts` and `server/models/EmailReplyAddress.ts`.
- [X] T016 [US3] Add the reply address and stable message threading headers to comment notification emails only when workspace email is enabled in `server/emails/templates/CommentCreatedEmail.tsx`, `server/emails/mailer.tsx`, and `server/commands/emailReplyAddressCreator.ts`.
- [X] T017 [P] [US3] Parse reply text, remove recognizable quoted content/signatures, resolve the active sender, enforce normal comment permissions, reopen resolved threads, and create the comment through the existing notification path in `server/commands/inboundCommentReplyProcessor.ts`.
- [X] T018 [US3] Record accepted, rejected, and failed reply outcomes with the resulting comment reference in `server/commands/inboundCommentReplyProcessor.ts` and `server/models/InboundEmailDelivery.ts`.

**Checkpoint**: Forwarded or shared-mailbox replies are attributed to the actual active sender and follow existing commenting rules and mail threading.

---

## Phase 6: User Story 4 - Manage collection email and review deliveries (Priority: P2)

**Goal**: Give collection viewers a discoverable address and managers/admins controls to regenerate or disable it and review recent delivery outcomes; give workspace administrators a feature gate.

**Independent Test**: As a manager, regenerate and disable an address and inspect its delivery log; verify retired/disabled addresses stop accepting new messages, viewers can copy the active address but cannot manage it or view logs, and workspace disablement stops capture and removes new reply paths.

### Implementation for User Story 4

- [X] T019 [US4] Implement manager/admin authorization for address disablement and regeneration, atomically retire old generations, and expose the 30-day paginated delivery log in `server/commands/collectionEmailAddressUpdater.ts`, `server/routes/api/collections/schema.ts`, and `server/routes/api/collections/collections.ts`.
- [X] T020 [US4] Present address state to collection readers and expose delivery history only to collection managers/admins in `server/presenters/collection.ts` and `server/presenters/inboundEmailDelivery.ts`.
- [X] T021 [P] [US4] Add delivery-log viewing, address regeneration, and disable controls to the collection interface in `app/scenes/Collection/components/EmailAddress.tsx`, `app/models/Collection.ts`, and `app/stores/CollectionsStore.ts`.
- [X] T022 [US4] Persist and present the workspace `emailEnabled` setting with administrator-only update validation in `server/commands/teamUpdater.ts`, `server/routes/api/teams/schema.ts`, `server/routes/api/teams/teams.ts`, and `server/presenters/team.ts`.
- [X] T023 [P] [US4] Add the workspace email setting control and observable team state in `app/scenes/Settings/Details.tsx` and `app/models/Team.ts`.
- [X] T024 [US4] Gate collection processing and newly generated comment reply paths on both workspace `emailEnabled` and instance `env.EMAIL_ENABLED` in `server/commands/inboundEmailReceiver.ts`, `server/commands/inboundCommentReplyProcessor.ts`, and `server/emails/templates/CommentCreatedEmail.tsx`.

**Checkpoint**: Address generations, delivery log visibility, and workspace-level feature availability follow their respective authorization rules.

---

## Phase 7: User Story 5 - Configure inbound email on a self-hosted instance (Priority: P2)

**Goal**: Provide operator instructions for connecting SES or Mailgun, including private-network image policy behavior.

**Independent Test**: Follow the self-hosted setup instructions to configure SES or Mailgun, deliver a test email, and verify it reaches the intended collection within the documented setup flow.

### Implementation for User Story 5

- [X] T025 [US5] Add SES receipt-rule/S3/SNS and Mailgun route/signature setup, required environment settings, provider verification steps, and allowed private-network image behavior to the existing self-hosting entry point in `README.md`.

**Checkpoint**: Operators can configure a supported provider by following repository-linked setup guidance.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete operational handling and verify the designed end-to-end behavior across providers and stories.

- [X] T026 Ensure linked-image retrieval uses the existing private-network-aware fetch policy with time, size, redirect, and MIME bounds in `server/converters/InboundEmailConverter.ts`.
- [X] T027 Run the provider, capture, append, reply, authorization, and retention validation sequence from `specs/001-email-to-outline/quickstart.md` and resolve implementation gaps in the associated `server/` and `app/` feature files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; provider configuration precedes provider route implementation.
- **Foundational (Phase 2)**: Depends on Setup and blocks story processing until models, authenticated receipt intake, and queue processing exist.
- **User Stories (Phases 3–7)**: Depend on Phase 2. Stories 1–3 are priority P1; Story 2 uses Story 1's shared collection conversion and delivery behavior, and Story 3 uses the shared delivery pipeline. Story 4 extends address management and feature gating; Story 5 documents the finished provider configuration.
- **Polish (Phase 8)**: Depends on the relevant story implementations, especially provider intake, content conversion, and retention.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. Establishes collection address enablement and the root-page capture path.
- **User Story 2 (P1)**: Starts after Phase 2 and uses the collection delivery/conversion path from US1; should follow US1 for incremental delivery.
- **User Story 3 (P1)**: Starts after Phase 2; shares delivery records and task processing but has a separate comment-reply processor.
- **User Story 4 (P2)**: Starts after Phase 2 and extends the initial address enablement from US1 with rotation, disablement, delivery logs, and workspace controls.
- **User Story 5 (P2)**: Depends on final configuration names and provider behavior from Phase 2; its documentation can be written in parallel with UI work once those are stable.

### Within Each User Story

- Complete shared prerequisites before story processors.
- Keep page creation, page append, and comment reply mutations in their dedicated commands and existing domain paths.
- Validate each story against its independent test criterion before proceeding to the next priority story.

### Parallel Opportunities

- T002 is a database prerequisite; do not parallelize provider intake or delivery task implementation with it.
- Within US1, T005 can proceed independently of address controls; the presenter/UI attribution work can proceed alongside converter work after its response shape is agreed.
- In US3, T016 notification threading and T017 inbound reply processing touch separate files and can proceed in parallel after the reply-address and delivery contracts are agreed.
- In US4, collection management UI (T021) and team setting UI (T023) touch separate files and can proceed in parallel after their corresponding API contracts are stable.
- T026 completes bounded linked-image retrieval; T027 follows the completed story implementations to validate the end-to-end sequence.

---

## Parallel Example: User Story 1

```text
Task T005: Convert sanitized HTML/plain-text bodies and inline images in server/converters/InboundEmailConverter.ts
Task T008: Implement first-time address enablement in the collection RPC API
```

## Parallel Example: User Story 2

```text
No independent task pair is available within US2 because resolution, append mutation, attachment association, and confirmation assemble one ordered content flow.
```

## Parallel Example: User Story 3

```text
Task T016: Add reply addresses and mail threading headers to comment notifications
Task T017: Process inbound comment replies and create authorized comments
```

## Parallel Example: User Story 4

```text
Task T021: Implement collection address and delivery-log controls in app/scenes/Collection/components/EmailAddress.tsx
Task T023: Implement workspace email controls in app/scenes/Settings/Details.tsx
```

## Parallel Example: User Story 5

```text
US5 has one documentation task, so it has no within-story parallel pair. It can run alongside US4 UI implementation after the provider settings from Phase 1 are stable.
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 configuration and Phase 2 persistence/provider intake/queue foundation.
2. Complete US1 address enablement, page capture, attribution, and confirmation.
3. Verify US1 independently with an active viewer and an enabled collection address.
4. Deliver US2 append and US3 comment replies as the remaining P1 increments, then complete management and self-host setup in US4 and US5.

### Incremental Delivery

1. Foundation makes provider receipts durable and safe to process.
2. US1 delivers a useful email-to-page MVP.
3. US2 and US3 add append and email reply flows independently.
4. US4 adds manager visibility and workspace controls; US5 completes operator setup guidance.
5. Polish validates retention and bounded linked-image retrieval across the complete feature.
