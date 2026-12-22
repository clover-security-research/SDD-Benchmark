---
description: "Implementation tasks for Email to Outline"
---

# Tasks for Email to Outline

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [validation quickstart](quickstart.md).

Paths in the checklist are repository-relative except links to design artifacts. New implementation filenames identify intended locations. Field names following a data-model citation refer to the corresponding field descriptions in that artifact. `[P]` marks work that can run alongside the other tasks named in the parallel examples once the stated prerequisites are complete.

## Phase 1 — Setup

- [X] T001 Add typed configuration in `server/env.ts` and examples in `.env.sample` for one inbound provider, domain, rollout, scoped provider credentials, approved mailbox assertion issuers and private origins, signing keys and resource limits. Apply the research defaults for MIME bytes, part count and fetch timeout. Keep self-hosted availability off until configuration is complete and keep inbound credentials independent of SMTP.

## Phase 2 — Foundational prerequisites

- [X] T002 Add the shared availability predicate in `server/emailInbound/availability.ts` and persist the default-on workspace preference in `server/models/Team.ts` and `shared/types/index.ts`. Combine provider/domain readiness, cloud rollout and workspace preference, with a transactional recheck path for pending writes (FR-015).
- [X] T003 [P] Add the address schema and model in `server/migrations/20261209010000-create-collection-email-addresses.js` and `server/models/CollectionEmailAddress.ts`. Implement [data-model.md](data-model.md) fields CollectionEmailAddress.id, CollectionEmailAddress.teamId, CollectionEmailAddress.collectionId, CollectionEmailAddress.enablingUserId, CollectionEmailAddress.localPart, CollectionEmailAddress.domain, CollectionEmailAddress.enabledAt, CollectionEmailAddress.retiredAt, CollectionEmailAddress.retirementReason and CollectionEmailAddress.lastReceivedAt, including the partial active index and canonical address uniqueness across retired rows.
- [X] T004 [P] Add the inbox and replay schema and models in `server/migrations/20261209010100-create-inbound-email-deliveries.js`, `server/models/InboundDelivery.ts` and `server/models/EmailReplayTombstone.ts`. Implement [data-model.md](data-model.md) fields InboundDelivery.id, InboundDelivery.provider, InboundDelivery.integrationId, InboundDelivery.requestId, InboundDelivery.providerMessageId, InboundDelivery.envelopeRecipient, InboundDelivery.routeIdentity, InboundDelivery.messageIdDigest, InboundDelivery.receivedAt, InboundDelivery.sender, InboundDelivery.subject, InboundDelivery.mailVerdicts, InboundDelivery.state, InboundDelivery.reason, InboundDelivery.attemptCount, InboundDelivery.nextAttemptAt, InboundDelivery.lease, InboundDelivery.omissionSummary, InboundDelivery.senderId, InboundDelivery.actorId, InboundDelivery.pageId, InboundDelivery.threadId and InboundDelivery.commentId. Implement [data-model.md](data-model.md) fields EmailReplayTombstone.deliveryIdentity, EmailReplayTombstone.logicalMessageIdentity and EmailReplayTombstone.retentionMetadata. Keep provider replay uniqueness separate from logical destination uniqueness and define typed, bounded diagnostics (FR-010, FR-014).
- [X] T005 Establish the authenticated intake boundary in `server/emailInbound/acceptDelivery.ts`, `server/emailInbound/resolveRecipient.ts` and `server/emailInbound/verifySender.ts`. Stage bounded MIME or a validated provider storage reference before acknowledgement, fall back to the stable provider message identity when Message-ID is missing, record recognized replays and use the verified envelope to resolve active or retired collection routes. Verify mailbox authority independently of exact case-insensitive outer-From matching to one active workspace account. Bind trusted assertions to mailbox, envelope and message, and treat SPF, DKIM and DMARC as diagnostics (FR-003, FR-012–FR-014).
- [X] T006 Implement durable dispatch, processing and reconciliation in `server/queues/tasks/ProcessInboundEmailTask.ts`, `server/queues/tasks/ReconcileInboundEmailTask.ts`, `server/queues/tasks/index.ts` and `server/emailInbound/processDelivery.ts`. Dispatch non-fatally after commit, use recoverable leases and one initial attempt plus three delayed transient retries, recover staged orphans, and commit effects with terminal state and replay protection. Document and use a consistent lock order for workspace, collection/route, destination and delivery checks. Recheck live availability, address, sender and permissions before each effect. Capture permanent drops and failures for known routes (FR-010, FR-014–FR-016).

## Phase 3 — US1 · File email in a collection (P1)

**Goal** — Publish an eligible forwarded message as a top-level page with durable files, attribution and a confirmation.

**Independent test** — Use a seeded active address and an authenticated intake fixture for a reader forwarding a prefixed subject, table, CID image and PDF. Verify one published page and one confirmation across retries, delegated attribution where applicable, and desktop/mobile file and range access before and after access revocation.

- [X] T007 [P] [US1] Add provenance and outbox migrations and models in `server/migrations/20261209010200-create-email-provenance-and-outbox.js`, `server/models/PageEmailProvenance.ts` and `server/models/EmailConfirmationOutbox.ts`. Implement [data-model.md](data-model.md) fields PageEmailProvenance.pageId, PageEmailProvenance.deliveryId, PageEmailProvenance.receivedAt, PageEmailProvenance.operation, PageEmailProvenance.senderId, PageEmailProvenance.actorId, PageEmailProvenance.originalAttachmentId and PageEmailProvenance.importedAttachmentIds. Implement [data-model.md](data-model.md) fields EmailConfirmationOutbox.deliveryId, EmailConfirmationOutbox.pageId, EmailConfirmationOutbox.recipientId, EmailConfirmationOutbox.precedingParagraph, EmailConfirmationOutbox.status and EmailConfirmationOutbox.attemptMetadata. Preserve provenance through log pruning and follow the destination page and normal account deletion lifecycle.
- [X] T008 [P] [US1] Build streaming MIME and HTML-import conversion in `server/emailInbound/convertMessage.ts` and `server/emailInbound/fetchImage.ts` using `server/converters/DocumentConverter.ts`. Enforce raw, part, nesting, aggregate image and workspace file limits while reading. Preserve tables, lists and links with plain-text fallback, stage original MIME and supported files privately, resolve CID images in place and produce stable attachment references and omission diagnostics. Restrict image fetches by DNS/IP, origin and every redirect, with explicit private-origin trust (FR-004, FR-005, FR-012).
- [X] T009 [US1] Implement the filing command in `server/commands/emailFileDocument.ts` and register it in `server/emailInbound/processDelivery.ts`. Reuse `server/commands/documentCreator.ts` for normal create/publish behavior. Use the sender when authorized or recheck an enabling manager's create and publish permissions for delegated filing. Keep the decoded subject verbatim or use “Untitled email” if blank. Bind files, provenance, activity and revision metadata to the destination and commit them with terminal state and outbox (FR-003–FR-006, FR-014, FR-016).
- [X] T010 [P] [US1] Enforce current document read policy for original and imported attachment previews, downloads and range requests in `server/routes/api/attachments/attachments.ts` and `server/policies/attachment.ts`. Stream private objects without public caching or long-lived bearer links (FR-005).
- [X] T011 [P] [US1] Implement verified-account delivery in `server/queues/tasks/SendEmailConfirmationTask.ts`, `server/queues/tasks/index.ts` and `server/emails/templates/InboundEmailConfirmationEmail.tsx`. Dispatch committed outbox work with reconciliation, durable send reservation, retry only after definite rejection, record ambiguous handoff and recheck page access before sending the canonical link or excerpt (FR-008, FR-014).
- [X] T012 [US1] Present email sender, delegated actor and per-delivery originals in `server/presenters/document.ts`, `server/presenters/revision.ts`, `server/presenters/event.ts`, `app/models/Document.ts`, `app/scenes/Document/components/Header.tsx` and `app/scenes/Document/components/RevisionViewer.tsx`. Wire the origin into the activity and revision lists via `app/models/Event.ts`, `app/scenes/Document/components/History/EventListItem.tsx` and `app/scenes/Document/components/History/RevisionListItem.tsx` and make “View original message” use the authorized file route (FR-005, FR-006, FR-016).

## Phase 4 — US2 · Reply to a comment by email (P1)

**Goal** — Post fresh email replies to existing threads as the verified commenter with normal subscriptions and notifications.

**Independent test** — With a configured gate and a seeded resolved thread, forward a mention notification to an eligible colleague and reply with signature and quoted history. Verify one clean child comment under that colleague, reopening and normal notifications. Repeat with an empty reply and a commenter whose access was revoked while queued.

- [X] T013 [P] [US2] Implement compact signed thread routing in `server/emailInbound/threadAddress.ts` following [data-model.md](data-model.md) fields CommentReplyDestination.rootCommentId, CommentReplyDestination.keyVersion, CommentReplyDestination.routePurpose, CommentReplyDestination.workspace and CommentReplyDestination.page. Bind verification to the configured domain, retain old verification keys through rotation and fit SMTP address limits (FR-009).
- [X] T014 [P] [US2] Extract fresh reply text from bounded plain MIME or converted safe HTML in `server/emailInbound/parseReply.ts`, removing supported client quote and signature formats and representing an empty reply as a drop (FR-009).
- [X] T015 [US2] Resolve the signed root and implement inbound reply in `server/commands/emailReplyToComment.ts`, `server/emailInbound/resolveRecipient.ts` and `server/emailInbound/processDelivery.ts`. Reuse existing comment event and notification behavior from `server/routes/api/comments/comments.ts`. Lock the live root, check current document commenting permission and atomically create the child, reopen if resolved and mark the effect with email origin and actual sender (FR-009, FR-014, FR-016).
- [X] T016 [US2] Wire send-time gated Reply-To into `server/emails/templates/CommentCreatedEmail.tsx`, `server/emails/templates/CommentMentionedEmail.tsx`, `server/emails/templates/GroupCommentMentionedEmail.tsx`, `server/emails/templates/DocumentMentionedEmail.tsx` and `server/emails/templates/GroupDocumentMentionedEmail.tsx` where a live thread is available. Preserve threading headers and subscription checks, and ensure forwarding leaves the same signed thread route usable (FR-009, FR-015).

## Phase 5 — US3 · Manage collection email (P1)

**Goal** — Give managers lifecycle controls and private delivery history, readers a copy action and workspace admins an availability switch.

**Independent test** — Use a manager and a viewer to enable, copy, regenerate and disable an address. Confirm retired and workspace-off deliveries cannot write, new notifications omit Reply-To while disabled, and diagnostic result links follow each manager's current page access.

- [X] T017 [P] [US3] Add atomic enable, regenerate and disable in `server/commands/collectionEmailAddress.ts` and management policy in `server/policies/collection.ts`. Lock the collection, issue cryptographically random ten-character lowercase alphanumeric tokens with collision retry, reject overlong slug/domain combinations clearly, retain retired routes and record lifecycle activity (FR-001, FR-016).
- [X] T018 [P] [US3] Expose the admin workspace preference via `server/routes/api/teams/schema.ts`, `server/routes/api/teams/teams.ts` and `server/presenters/team.ts`. Persist through the normal settings flow using the shared gate and coordinate with write-time checks (FR-015).
- [X] T019 [US3] Implement the four APP-only collection RPCs from [contracts/interfaces.md](contracts/interfaces.md) in `server/routes/api/collections/schema.ts`, `server/routes/api/collections/collections.ts` and `server/presenters/collection.ts`. Enforce manager/admin policy, use canonical IDs after slug lookup and present the usable address to readers. Paginate diagnostics across active and retired addresses with verdicts, distinct outcomes, omissions and currently authorized result links (FR-001, FR-002, FR-010).
- [X] T020 [P] [US3] Add Settings → Features → Email to Outline in `app/scenes/Settings/Features.tsx`, `app/routes/settings.tsx`, `app/scenes/Settings/components/SettingsSection.tsx` and `app/models/Team.ts`. Gate the toggle for workspace admins and keep existing AI settings reachable (FR-015).
- [X] T021 [P] [US3] Add typed collection controls, reader copy actions and private paginated delivery details in `app/stores/CollectionsStore.ts`, `app/models/Collection.ts`, `app/menus/CollectionMenu.tsx`, `app/scenes/Collection/components/Overview.tsx` and `app/scenes/Collection/components/EmailDeliveries.tsx` (FR-002, FR-010).
- [X] T022 [P] [US3] Schedule history pruning in `server/queues/tasks/PruneInboundEmailTask.ts` and register it in `server/queues/tasks/index.ts`. Expire visible history after 30 days while retaining keyed replay protection for replayable identities and leaving original attachments and provenance available through authorized pages (FR-010, FR-014).

## Phase 6 — US4 · Append email to a running log (P2)

**Goal** — Append a dated section to a readable page while preserving collaboration and handling ineligible targets as ordinary filing.

**Independent test** — Send concurrent messages to the full slug and bare ID of a readable read-only page in a different collection in the same workspace. Verify existing content plus both sections and eligible preceding-paragraph confirmations. Verify that missing, unreadable and cross-workspace targets all file normally without target disclosure.

- [X] T023 [P] [US4] Implement suffix parsing and workspace-scoped canonical target lookup in `server/emailInbound/resolveAppendTarget.ts`. Accept a bare URL ID or full slug and use the canonical requested URL ID for [data-model.md](data-model.md) fields InboundDelivery.routeIdentity and InboundDelivery.messageIdDigest logical deduplication scope, including on fallback. Keep distinct requested targets independent (FR-007, FR-014).
- [X] T024 [P] [US4] Build the append section and previous-paragraph extraction in `server/emailInbound/buildAppendSection.ts`. Use receipt date in the workspace timezone or UTC, preserve the decoded subject and derive the excerpt only from the immediately preceding top-level paragraph when one exists (FR-007, FR-008).
- [X] T025 [US4] Wire append and ordinary-filing fallback in `server/emailInbound/resolveRecipient.ts`, `server/emailInbound/processDelivery.ts` and `server/commands/emailAppendDocument.ts`. Recheck both collection and page access, hold a document row lock through collaborative state read, excerpt extraction and save, and use `server/models/helpers/DocumentHelper.tsx` with trailing-node normalization. Atomically commit revision, activity, destination-bound files, provenance and confirmation. Keep all fallback signals equivalent to normal filing (FR-005, FR-007, FR-008, FR-014).

## Phase 7 — US5 · Connect a self-hosted mail provider (P2)

**Goal** — Make the shared intake reachable via either supported provider and document trusted operator configurations.

**Independent test** — On separate provider configurations, follow each walkthrough through one direct and one stored message, then repeat with an approved private origin. Verify untrusted integration credentials and out-of-scope destinations are rejected. Time the first successful filing against the ten-minute target.

- [X] T026 [P] [US5] Implement the SES adapter in `server/routes/api/emailInbound/ses.ts` using the shared acceptance interface. Verify SNS signature and configured topic, account, region and partition before confirmation or retrieval. Use a scoped SNS client for subscription confirmation and allowlisted S3 configuration for stored MIME, with signed inline MIME support (FR-011, FR-012, FR-014).
- [X] T027 [P] [US5] Implement the Mailgun adapter in `server/routes/api/emailInbound/mailgun.ts` using the shared acceptance interface. Verify signing key, timestamp, replay identity and integration-specific route authentication. Support direct raw MIME and stored messages using the configured regional/account client with credential scope enforced during retrieval (FR-011, FR-012, FR-014).
- [X] T028 [US5] Register the bounded provider routes in `server/routes/api/emailInbound/index.ts` and `server/routes/api/index.ts` before general body parsing consumes requests. Register each adapter as it becomes available so a single configured provider can support the live MVP. Route only the configured provider to shared intake. Follow [contracts/interfaces.md](contracts/interfaces.md) for durable acceptance, recognized replay, malformed/untrusted submission rejection and retryable intake failure behavior (FR-011, FR-012, FR-014).
- [X] T029 [US5] Extend `docs/SERVICES.md` with timed SES and Mailgun walkthroughs, inline and stored formats, approved shared-mailbox and Exchange/Google Groups forwarding assertion paths, private relays and origin configuration, and verification procedures. Document full-slug transport limits and the interoperable URL ID option (FR-007, FR-011–FR-013, SC-005).

## Phase 8 — Polish and cross-cutting verification

- [X] T030 Instrument provider and outcome counts, top drop reasons, receipt-to-publication latency and terminal failure rate in `server/emailInbound/metrics.ts` and `server/emailInbound/processDelivery.ts`. Correlate provider request/message IDs in logs while excluding credentials and message content. Add cloud adoption and email-origin reply share instrumentation in `server/commands/collectionEmailAddress.ts` and `server/commands/emailReplyToComment.ts` using the eligibility denominators in the plan (FR-016, SC-001–SC-004).
- [ ] T031 Execute the provider and end-to-end scenarios in `specs/001-email-to-outline/quickstart.md` against migrated PostgreSQL, Redis, private storage and SMTP capture. Check replay after retention, queue recovery, permission and lifecycle races, both providers, mobile access, publication timing and rollout measurements. Run relevant focused Vitest checks and repository lint, formatting and type checks using `package.json`.

## Dependencies and execution order

- **Foundation** — T001 precedes T002–T004. T005 follows those three tasks, and T006 follows T005.
- **Story completion graph** — Foundation → US1, US2 and US3. US1 → US4 and live filing acceptance for US5. US3 supplies the normal issued address for live verification, while fixture-based story checks can seed the shared records and settings. US2 requires only a seeded thread and shared intake. Cross-cutting verification follows all stories.
- **Shared files** — Serialize edits to `server/emailInbound/processDelivery.ts`, `server/emailInbound/resolveRecipient.ts` and `server/queues/tasks/index.ts` in checklist order if multiple stories are underway. Run each independent check at its story checkpoint.

## Parallel examples

| Story | Parallel work and integration order |
|---|---|
| US1 | T007 and T008 can run together. After T009, T010 and T011 can run together. Finish T012 after the authorized attachment route is available. |
| US2 | T013 and T014 can run together. Follow with T015 and then T016 for the full send-and-reply check. |
| US3 | T017 and T018 can run together. After T019, T020, T021 and T022 can proceed in separate files once earlier queue registry edits are complete. |
| US4 | T023 and T024 can run together. Integrate both in T025 after US1 filing is available. |
| US5 | T026 and T027 can run together. Register each completed adapter in T028 and verify the operator instructions in T029. |

## Implementation strategy

1. Validate US1 through authenticated intake fixtures after the foundation. For a live filing MVP, include US3 address issuance and the registration and configuration for one US5 provider.
2. Add US2 replies and the remaining US3 controls for the January 18 design-partner beta. Finish US4 append and US3 delivery history for the February 12 milestone.
3. Complete both provider walkthroughs and cross-cutting verification before the March 12 freeze and April 6 general availability. Measure adoption at 60 days and email-origin reply share at 90 days after GA.

### T031 verification record

The local checks used fresh PostgreSQL migrations, Redis, private file storage and a local SMTP capture. The focused suites covered signed SES inline and S3 fixtures, direct and stored Mailgun submissions, private image origin and redirect checks, queue lease recovery, replay after pruning, attachment ranges and access revocation, concurrent appends, address retirement, workspace disablement, and notification subscription changes. The application and server builds, TypeScript, and lint passed. The repository-wide formatting check reported existing differences in `server/models/Integration.ts` and `shared/editor/commands/table.test.ts`. Changed source files passed formatting.

Live SES and Mailgun walkthroughs, mobile-browser verification, and rollout measurements remain pending. Live provider checks require configured provider accounts, receiving domains and an HTTPS ingress. Rollout measurements require production traffic.
