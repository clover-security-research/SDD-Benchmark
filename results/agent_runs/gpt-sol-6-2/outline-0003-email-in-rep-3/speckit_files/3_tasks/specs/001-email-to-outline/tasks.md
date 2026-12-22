---
description: "Implementation tasks for Email to Outline"
---

# Tasks: Email to Outline

**Input**: [Specification](spec.md), [implementation plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/inbound-email.md), and [quickstart](quickstart.md).

**Validation**: Each story has an independent acceptance exercise. Targeted verification follows the quickstart. `[P]` marks work that can run concurrently when its prerequisites are complete.

## Phase 1: Setup

- [ ] T001 Define instance readiness and validate the selected SES or Mailgun provider, domain, trust and storage settings, internal image origins, and signing secrets in `server/env.ts` and `.env.sample`.

## Phase 2: Foundational prerequisites

- [ ] T002 Add the default-on eligible workspace preference and server-only cloud rollout gate, with disabled behavior for unconfigured instances, in `shared/types/index.ts` and `server/models/Team.ts`. Implement [data-model.md](data-model.md) `Workspace availability.Existing Team setting for inbound enabled`, `Workspace availability.cloud eligibility gate`, and `Workspace availability.instance provider/domain readiness`.
- [ ] T003 [P] Generate the receipt and effect-key migration at `server/migrations/20261211000100-add-inbound-email-receipts.js` and add `server/models/InboundDelivery.ts` and `server/models/DeliveryEffectKey.ts`. Implement [data-model.md](data-model.md) `Delivery effect key.Unique keyed digest of typed Message-ID or provider-scoped stable fallback and complete normalized envelope destination`, `Delivery effect key.immutable effect status`, and the second unique provider-receipt/destination key. In the same model and migration implement [data-model.md](data-model.md) `Inbound delivery.Effect key`, `Inbound delivery.provider and request IDs`, `Inbound delivery.receipt timestamp`, `Inbound delivery.route and collection where known`, `Inbound delivery.From`, `Inbound delivery.subject`, `Inbound delivery.nullable verdicts`, `Inbound delivery.state/reason`, `Inbound delivery.attempt and next-attempt timestamps`, `Inbound delivery.lease`, `Inbound delivery.actual sender and effective actor`, `Inbound delivery.page/comment IDs`, `Inbound delivery.omission summary`, and `Inbound delivery.confirmation status`, including the history index and private receipt object reference.
- [ ] T004 [P] Implement authenticated SES ingress and approved inline and stored MIME resolution, including verified subscription handling, in `server/utils/inboundEmail/SESAdapter.ts` per the [provider contract](contracts/inbound-email.md).
- [ ] T005 [P] Implement authenticated Mailgun ingress, replay binding, raw and stored MIME modes, and approved relay provenance in `server/utils/inboundEmail/MailgunAdapter.ts` per the [provider contract](contracts/inbound-email.md).
- [ ] T006 [P] Verify trusted mailbox entitlement for the outer From, shared mailboxes, and attested forwards, then resolve an exact case-insensitive unique active workspace account in `server/utils/inboundEmail/sender.ts`. Record available diagnostics independently of entitlement.
- [ ] T007 [P] Add a workspace authorization barrier in `server/commands/inboundEmailAuthorization.ts` and wire conflicting locks into team preference, membership, group permission, and suspension writers. Recheck route, workspace and applicable target policies under the barrier at each content commit. Use consistent lock ordering with target writers.
- [ ] T008 Mount the bounded raw MIME endpoint before generic parsing in `server/routes/index.ts` and `server/routes/inboundEmail.ts`. Authenticate and normalize the complete envelope recipient, reserve transport dedupe before approved MIME retrieval, acknowledge only durable input or known duplicates, and honor the contract’s permanent and transient response codes.
- [ ] T009 Implement the common processing lifecycle in `server/queues/tasks/ProcessInboundEmailTask.ts` and `server/queues/processors/InboundEmailProcessor.ts`. Enqueue after receipt commit, reconcile due rows on startup and periodically, recover expired leases, and retry transient processing at 5, 10, and 20 seconds. Serialize final effect commits using the retained digest and distinguish terminal failures from policy drops.
- [ ] T010 [P] Implement bounded streaming MIME parsing and per-message input budgets in `server/utils/inboundEmail/parseMime.ts`, preserving plain text, HTML, CID references, subject, and headers needed for routing diagnostics and reply cleanup.

## Phase 3: User Story 1 — Forward email into a collection (P1)

**Goal**: File a published page with protected original and assets, real sender attribution, and a confirmation.

**Independent test**: Seed an enabled address, then forward formatted mail with a PDF, a CID image, and a linked image. Verify one published page with the expected title, formatting, files, original, and confirmation. Repeat as a viewer and verify fallback attribution and denial for a user without page access.

- [ ] T011 [P] [US1] Add issuance and routing persistence in `server/models/CollectionEmailAddress.ts` and `server/migrations/20261211000200-add-collection-email-addresses.js`. Implement [data-model.md](data-model.md) `Collection email address.ID`, `Collection email address.workspace and collection FKs`, `Collection email address.slug snapshot`, `Collection email address.token`, `Collection email address.enabling user`, `Collection email address.issued/revoked timestamps`, and `Collection email address.last receipt timestamp`, including live-row uniqueness, normalized alias uniqueness, collision retries, and revoked tombstones.
- [ ] T012 [P] [US1] Add source persistence and explicit document-bound attachment scope in `server/models/EmailSource.ts`, `server/models/Attachment.ts`, and `server/migrations/20261211000300-add-email-sources.js`. Implement [data-model.md](data-model.md) `Email source.Delivery effect key`, `Email source.document ID`, `Email source.sender ID/display snapshot`, `Email source.original object`, `Email source.optional section anchor`, and `Email source.received time and source kind`. Preserve originals after history expiry and link deletion to the page attachment lifecycle.
- [ ] T013 [P] [US1] Stage immutable originals, CID images, permitted remote images, and eligible files in `server/converters/InboundEmailConverter.ts` and `server/utils/inboundEmail/copyImage.ts`. Reuse HTML import and plain text fallback, enforce bounded reads and upload limits, validate each redirect and pin the validated connection, and record omissions with readable fallback.
- [ ] T014 [P] [US1] Implement durable confirmation intents in `server/models/InboundEmailConfirmation.ts` and `server/migrations/20261211000400-add-inbound-email-confirmations.js`. Implement [data-model.md](data-model.md) `Confirmation outbox.Unique effect key`, `Confirmation outbox.recipient user`, `Confirmation outbox.document`, `Confirmation outbox.title and preceding paragraph snapshot`, `Confirmation outbox.attempts`, `Confirmation outbox.next-attempt time`, and `Confirmation outbox.transport key and final status`.
- [ ] T015 [US1] Implement base-address filing in `server/commands/fileInboundEmail.ts` and `server/commands/documentCreator.ts`. Lock and recheck address, workspace and collection access, choose the sender or still-authorized enabling manager, preserve subject prefixes and use “Untitled email” for missing subjects. Commit publication, email attribution, ordinary event, source, assets, effect and outbox together. Wire dispatch in `server/queues/tasks/ProcessInboundEmailTask.ts`.
- [ ] T016 [P] [US1] Add authorized original and page-bound asset streaming in `server/routes/api/attachments/attachments.ts` and `server/routes/api/attachments/index.ts`. Use uniform denial, safe `message/rfc822` downloads, stable asset URLs and private/no-store responses. Apply the scope across redirects, previews, copies, shares and exports.
- [ ] T017 [P] [US1] Implement confirmation dispatch in `server/queues/tasks/SendInboundEmailConfirmationTask.ts` and `server/emails/templates/InboundEmailConfirmationEmail.tsx`. Reauthorize access before each attempt, send only to the matched account, recover pending intents, retry definitive pre-acceptance failures, and reconcile or record terminal uncertainty after an ambiguous submission or crash.
- [ ] T018 [US1] Add permitted original links and “Sent by [sender] via email” attribution to the page in `server/presenters/document.ts` and `app/scenes/Document/EmailSources.tsx`. Integrate in the document scene with signed-in mobile access, including separately linked originals for appended sections.

## Phase 4: User Story 2 — Manage collection email (P1)

**Goal**: Give managers and admins address controls and history, and give readers a way to find and copy the live address.

**Independent test**: Enable, copy, rotate, and disable with separate manager and reader accounts. Pause a delivery before commit and verify revocation wins when it commits first. Inspect mixed retained history after disablement and verify links follow current target permissions.

- [ ] T019 [US2] Implement audited enable, regenerate, and disable RPCs with canonical collection UUIDs, atomic rotation and conflicting route locks in `server/routes/api/collections/collections.ts`, `server/routes/api/collections/schema.ts`, and `server/policies/collection.ts`.
- [ ] T020 [P] [US2] Add the nullable reader-visible address and separate manage capability in `server/presenters/collection.ts` and `app/models/Collection.ts` after T011.
- [ ] T021 [P] [US2] Add the admin workspace preference through `server/routes/api/teams/teams.ts` and `app/scenes/Settings/InboundEmail.tsx` after T007. Preserve configured addresses on disable and apply rollout controls to eligible workspaces.
- [ ] T022 [P] [US2] Implement indexed, cursor-paginated 30-day history projection in `server/presenters/inboundDelivery.ts` and `server/models/InboundDelivery.ts` after T003. Include outcome labels, receipt time, sender, subject, verdicts, omissions, separate confirmation status, and permission-filtered links after address revocation.
- [ ] T023 [US2] Expose manager/admin history RPC and bind the address actions and Recent messages panel to collection state in `server/routes/api/collections/collections.ts`, `app/stores/CollectionsStore.ts`, and `app/scenes/Collection/InboundEmail.tsx`.
- [ ] T024 [US2] Wire copy and management actions into `app/hooks/useCollectionMenuAction.tsx` and show the reader address in the Overview footer through `app/scenes/Collection/index.tsx`.

## Phase 5: User Story 3 — Reply to comments from email (P1)

**Goal**: Route an authorized mail reply to its existing thread as the actual sender.

**Independent test**: Reply to a resolved thread notification with one line plus a signature and quoted history. Verify only the answer is posted, the thread reopens and ordinary notifications are sent. Repeat with forwarded mail, an unauthorized sender and an empty cleaned reply.

- [ ] T025 [US3] Implement opaque signed thread routes in `server/models/ThreadReplyRoute.ts` and `server/migrations/20261211000500-add-thread-reply-routes.js`. Implement [data-model.md](data-model.md) `Thread reply route.Unique opaque lookup ID`, `Thread reply route.team ID`, `Thread reply route.root comment ID`, and `Thread reply route.HMAC key version`, including one current alias per thread and constant-time signature verification.
- [ ] T026 [P] [US3] After T025, set eligible shared thread Reply-To in `server/emails/templates/CommentCreatedEmail.tsx`, `server/emails/templates/CommentMentionedEmail.tsx`, and `server/emails/templates/GroupCommentMentionedEmail.tsx`. Preserve existing headers and subscriptions.
- [ ] T027 [P] [US3] After T025, implement reply cleanup and an atomic authorized reply command in `server/utils/inboundEmail/cleanReply.ts` and `server/commands/replyToCommentByEmail.ts`. Lock the live root and relevant authorization rows, validate thread visibility and comment permission, reopen only with a successful nonempty reply, and emit the usual post-commit notification event with email source attribution.
- [ ] T028 [US3] Route the reserved thread alias to the reply command in `server/queues/tasks/ProcessInboundEmailTask.ts`, dedupe the committed reply and handle missing roots, empty replies and unauthorized senders without reopening or notifying.

## Phase 6: User Story 4 — Append email to a running log (P2)

**Goal**: Append a section to an eligible published page, with base-address filing as the fallback.

**Independent test**: As a viewer, send concurrent messages using a URL ID and full slug to a readable log with an editor open. Verify both dated sections appear once in stored and live state, and the confirmation includes the preceding paragraph when present. Verify a restricted or missing suffix files a new page without exposing the target.

- [ ] T029 [P] [US4] Resolve URL IDs and full slugs through the canonical document identifier in `server/utils/inboundEmail/resolveAppendTarget.ts`. Require collection and published same-workspace page read access, including across collections, and return uniform fallback for ineligible targets.
- [ ] T030 [P] [US4] Build dated subject headings, converted content and stable section anchors in `server/converters/InboundEmailSection.ts` using workspace receipt time with UTC fallback.
- [ ] T031 [US4] Append and capture the preceding paragraph under a document row lock in `server/commands/appendInboundEmail.ts` and `server/commands/documentUpdater.ts`. Recheck routing and access at commit, normalize trailing nodes, update latest persisted Yjs state and use the existing collaboration broadcast. Commit source, assets, ordinary update activity, effect, and confirmation with the append.
- [ ] T032 [US4] Wire the append branch and indistinguishable base-address fallback in `server/queues/tasks/ProcessInboundEmailTask.ts` and expose anchored originals and append confirmation context through `app/scenes/Document/EmailSources.tsx` and `server/emails/templates/InboundEmailConfirmationEmail.tsx`.

## Phase 7: User Story 5 — Connect a self-hosted mail provider (P2)

**Goal**: Make hosted and self-hosted provider configurations operable through the same ingestion path.

**Independent test**: Follow each provider walkthrough with DNS ready, send inline and stored samples through supported configurations, and verify filing and approved internal image persistence. Disable the workspace or remove readiness and verify mutations and new inbound Reply-To addresses are suppressed.

- [ ] T033 [P] [US5] Finalize the SES walkthrough with verified subscription, inline SNS, S3 and approved self-hosted relay storage examples in `specs/001-email-to-outline/quickstart.md` after T004 and T008.
- [ ] T034 [P] [US5] Add concrete annotated Mailgun raw-forward and stored-receipt setting examples, including transport provenance, approved storage, and internal image origins, to `.env.sample` after T005 and T008.
- [ ] T035 [US5] Align the Mailgun walkthrough and troubleshooting with the finalized environment examples in `specs/001-email-to-outline/quickstart.md`, including default-off readiness and the under-ten-minute setup exercise for both providers.

## Phase 8: Polish and cross-cutting validation

- [ ] T036 [P] Add bounded cleanup of expired history, thread operational details and abandoned staging in `server/queues/tasks/CleanupInboundEmailTask.ts`. Preserve address tombstones, compact effect keys, committed content, and page-bound objects. Avoid racing active leases.
- [ ] T037 [P] Add provider counts, bounded outcome reasons, receipt-to-commit timing and sanitized correlation in `server/utils/inboundEmail/metrics.ts`. Integrate into `server/routes/inboundEmail.ts` and `server/queues/processors/InboundEmailProcessor.ts`. Measure live-address adoption, email reply share and unique final failure rate with the populations and windows from SC-001–004.
- [ ] T038 Run the acceptance, recovery, permission-race, asset-access and collaboration scenarios in `specs/001-email-to-outline/quickstart.md` and the targeted checks it lists. Record results and any provider prerequisites that prevent live verification in that guide.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US4
                  ├→ US2 management and history
                  └→ US3 thread replies
Foundation + US1 + US2 availability + US3 Reply-To → US5 acceptance
All stories → final acceptance
```

- T003–T007 can run concurrently after setup and T002 as applicable. T008 requires T003–T005. T009 requires T008. T010 can run alongside the ingress adapters.
- US1 uses seeded addresses for acceptance. US2 depends on T011 for lifecycle work, T003 for history, and can use seeded outcomes. T023 follows T019 and T022. T024 follows T020 and T023.
- US3 depends on foundation and can use seeded workspace eligibility. Integrate T015, T028 and T032 serially because they edit the same processing task.
- US4 depends on US1 for base filing, source and confirmation. T031 follows T029 and T030. T032 follows T031.
- US5 uses the shared provider ingress and filing path. Its disablement exercise requires US2 and US3. Its internal image exercise uses the shared US1 converter. T035 follows T033 and T034.
- Run T036 and T037 after their persisted data and processing paths stabilize. T038 follows both.

## Parallel examples

| Story | Concurrent tasks |
|---|---|
| US1 | T011 address storage, T012 source/attachment storage, T013 conversion and T014 outbox storage. |
| US2 | T020 reader presentation, T021 workspace controls and T022 history projection after their respective shared prerequisites. |
| US3 | T026 templates and T027 reply command after T025. |
| US4 | T029 target resolution and T030 section conversion. |
| US5 | T033 SES walkthrough and T034 Mailgun environment examples. |

## Implementation strategy

1. Complete setup, foundation and US1. Validate the filing flow with a seeded address as the technical MVP.
2. Add US2 for a self-service collection pilot and US3 for the remaining P1 experience. Validate each story with its own prerequisites and accounts.
3. Deliver US4 appends and US5 provider setup, then run the full quickstart. Apply the plan’s rollout targets for the January 18 design-partner cohort, February 12 append/history milestone, March 12 freeze and April 6 GA in 1.15, subject to rollout decisions.
