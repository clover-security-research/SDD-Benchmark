# Tasks: Email to Outline

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), both contracts and [quickstart.md](quickstart.md). Code paths start at the repository root. Design paths are relative to this file. [P] marks independent work within a ready batch.

## Phase 1 — Setup

- [ ] T001 Prepare the isolated Node and Yarn environment, PostgreSQL, Redis, private storage and mail sandbox per quickstart.md and verify installed dependencies in package.json.
- [ ] T002 [P] Define typed preferences, intake outcomes, reasons, event sources and RPC payloads in shared/types/inboundEmail.ts following contracts/application.md.
- [ ] T003 [P] Validate domain, single provider, regional settings, separate relay credentials and private image allowlist in server/env.ts per contracts/providers.md. Leave unconfigured installations off.

## Phase 2 — Foundational prerequisites

- [ ] T004 Generate server/migrations/<timestamp>-add-inbound-email.js with the data-model.md CLI command and implement additive schema, foreign keys, indexes, token reservations, Mailgun retry bindings and durable dispatch intent for all records. Run yarn db:migrate on the isolated database.
- [ ] T005 [P] Implement the shared availability predicate in server/models/Team.ts using operational configuration and FR-01 cloud cohorts and dates. Map data-model.md Team.inboundEmail, Team.generation and Team.availability.
- [ ] T006 [P] Map and index receipt diagnostics in server/models/Delivery.ts per data-model.md Delivery.provider, Delivery.providerRequestId, Delivery.providerMessageId, Delivery.Message-ID, Delivery.envelopeRecipient, Delivery.receivedAt, Delivery.teamId, Delivery.generation, Delivery.addressId, Delivery.rootId, Delivery.From, Delivery.subject, Delivery.SPF, Delivery.DKIM, Delivery.DMARC, Delivery.senderId, Delivery.actorId, Delivery.state, Delivery.reason, Delivery.attemptCount, Delivery.nextAttemptAt, Delivery.leaseExpiry, Delivery.leaseVersion, Delivery.privateStagingReference, Delivery.omissions, Delivery.documentId, Delivery.commentId, Delivery.finishedAt and Delivery.id.
- [ ] T007 [P] Implement durable reservation and canonical promotion in server/models/ReceiptKey.ts per data-model.md Receipt key.digest, Receipt key.recipient, Receipt key.Message-ID, Receipt key.providerIdentity, Receipt key.namespace and Receipt key.receiptId. Resolve races to one winner and release duplicate staging.
- [ ] T008 Register models in server/models/index.ts as introduced and implement atomic per-envelope receipt, routing snapshot, private staging and after-commit scheduleOptional in server/commands/inboundEmailReceive.ts. Require stable identity before publication.
- [ ] T009 [P] Implement trusted regional SNS verification, signed token confirmation, SES envelope and verdict extraction, inline boundary and scoped S3 reads in server/routes/api/inboundEmail/ses.ts per contracts/providers.md.
- [ ] T010 [P] Implement regional Mailgun verification, inclusive retry window, durable immutable token binding, authoritative envelope checks and separately signed relay/MinIO retrieval with digest verification in server/routes/api/inboundEmail/mailgun.ts per contracts/providers.md.
- [ ] T011 [P] Implement exact single active workspace From matching, route parsing and locked generation, membership and destination rechecks in server/commands/inboundEmailAuthorize.ts. Keep mail verdicts diagnostic and reject unsupported routes until handlers exist.
- [ ] T012 Mount TLS-only provider POST handlers before ordinary RPC authentication in server/routes/api/index.ts and server/routes/api/inboundEmail/webhooks.ts. Enforce ephemeral Redis limits, streaming bounds and all contracts/providers.md response codes. Acknowledge durable intake before conversion and redact sensitive request data from tracing and logs.
- [ ] T013 Implement atomic claims, version fencing, canonical deduplication before effects, handler dispatch, transactional terminal outcomes and persistent Bull retry scheduling per data-model.md transitions in server/queues/tasks/ProcessInboundEmailTask.ts.
- [ ] T014 Register recurring recovery in server/queues/tasks/RecoverInboundEmailTask.ts and the existing scheduler for missed dispatch, expired leases, due retries and orphan cleanup. Release transient payloads on terminal outcomes.

**Checkpoint** — Keep ingress gated until compatible handlers are deployed. All stories require this foundation.

## Phase 3 — US1 Manage a collection address (P1, MVP)

**Goal** — Give managers control and readers safe copy access.
**Independent test** — Compare admin, manager, reader and outsider UI and RPC access. Rotate, disable and re-enable with queued mail. Verify stale versions and old variants cannot act.

- [ ] T015 [P] [US1] Cover rollout boundaries, slug IDs, concurrent enables, stale rotations, role denial, audit events and pending work across disable/re-enable in server/routes/api/inboundEmail/inboundEmail.test.ts.
- [ ] T016 [US1] Implement address generation, collision retry and stable rename behavior in server/models/CollectionEmailAddress.ts per contracts/application.md and data-model.md CollectionEmailAddress.teamId, CollectionEmailAddress.collectionId, CollectionEmailAddress.enabledById, CollectionEmailAddress.localPart, CollectionEmailAddress.domain, CollectionEmailAddress.createdAt, CollectionEmailAddress.retiredAt, CollectionEmailAddress.lastReceivedAt and CollectionEmailAddress.id.
- [ ] T017 [US1] Add admin preference validation and transactional disable fencing to server/routes/api/teams/schema.ts and server/routes/api/teams/teams.ts. Present effective availability in server/presenters/team.ts.
- [ ] T018 [US1] Add manager/admin and reader checks in server/policies/collection.ts and serialize idempotent enable, versioned regeneration and disable with contextual events in server/commands/collectionEmailAddressUpdate.ts. Preserve the enabler only on rotation.
- [ ] T019 [US1] Register authenticated info and mutation RPCs in server/routes/api/index.ts and server/routes/api/inboundEmail/inboundEmail.ts with Zod in server/routes/api/inboundEmail/schema.ts. Resolve canonical IDs and exclude addresses from shares and generic lists.
- [ ] T020 [P] [US1] Register responsive Settings → Features in app/scenes/Settings/Features.tsx and bind the admin toggle to app/models/Team.ts.
- [ ] T021 [P] [US1] Register app/stores/InboundEmailStore.ts with coalesced info reads, versioned actions and invalidation on address events, availability changes and membership loss. Publish scoped invalidations from server/queues/processors/WebsocketsProcessor.ts.
- [ ] T022 [US1] Wire accessible management, eligibility help, copy and reader footer actions into app/hooks/useCollectionMenuAction.tsx, app/menus/CollectionMenu.tsx and app/scenes/Collection/components/Overview.tsx. Hide unavailable controls.

## Phase 4 — US2 Publish a forwarded message (P1)

**Goal** — Publish private pages with accurate authorship and one confirmation.
**Independent test** — Forward distinct editor HTML and viewer text notices with files and images. Compare mobile originals byte for byte, verify attribution and receipts, then revoke access and replay saved links.

- [ ] T023 [P] [US2] Exercise direct and delegated filing, missing rights, ambiguous senders, replay, omissions and confirmation failure in server/commands/inboundEmailFile.test.ts.
- [ ] T024 [P] [US2] Cover protected original, preview, range, export and redirect access after moves and revocation in server/routes/api/attachments/attachments.test.ts.
- [ ] T025 [US2] Map durable attribution in server/models/EmailContribution.ts per data-model.md EmailContribution.receiptId, EmailContribution.documentId, EmailContribution.sectionNodeId, EmailContribution.senderId, EmailContribution.actorId, EmailContribution.receivedAt, EmailContribution.subject, EmailContribution.originalAttachmentId and EmailContribution.attachmentIds. Preserve historical identities.
- [ ] T026 [P] [US2] Implement the outbox in server/models/Confirmation.ts per data-model.md Confirmation.contributionId, Confirmation.userId, Confirmation.priorParagraphSnapshot, Confirmation.omissions, Confirmation.transportKey, Confirmation.status, Confirmation.createdAt and Confirmation.updatedAt.
- [ ] T027 [US2] Implement private staging, original preservation, contribution binding and permanent page cleanup in server/models/Attachment.ts per data-model.md Attachment.protected, Attachment.contributionId, Attachment.originalBytes and Attachment.staged.
- [ ] T028 [P] [US2] Build bounded mailparser conversion in server/converters/InboundEmailConverter.ts using DocumentConverter.htmlToProsemirror, escaped text fallback, preserved prefixes and Untitled fallback. Resolve CID and copy images with per-hop safe fetch checks, remove remote alternatives and append eligible files in order with omissions.
- [ ] T029 [P] [US2] Enforce current page policy on every protected file route and export in server/routes/api/attachments/attachments.ts and server/models/helpers/AttachmentHelper.ts. Add paginated contributions and authenticated original download in server/routes/api/inboundEmail/inboundEmail.ts per contracts/application.md including private streaming and indistinguishable denial.
- [ ] T030 [US2] Connect unsuffixed routing to server/commands/inboundEmailFile.ts and server/commands/documentCreator.ts. Check source access before fetch and under lock, publish an inherited top-level page as sender or eligible enabler, fail visibly on lost delegation and commit provenance, objects, outcome, events and confirmation intent together.
- [ ] T031 [P] [US2] Persist and propagate data-model.md Event.origin, Event.contributionId and Event.receiptId in server/models/Event.ts and server/presenters/event.ts with actual sender and actor through normal activity, subscriber and live update processing.
- [ ] T032 [P] [US2] Dispatch confirmations independently after commit with recovery in server/queues/tasks/InboundEmailConfirmationTask.ts and server/emails/templates/InboundEmailConfirmationEmail.tsx. Reload recipient and access before send, include current title, link and omissions, reconcile uncertain sends and purge temporary excerpts.
- [ ] T033 [P] [US2] Show sender attribution and mobile View original message actions for each contribution in app/scenes/Document/components/Header.tsx and app/scenes/Document/components/History/History.tsx.

## Phase 5 — US3 Answer a comment from a phone (P1)

**Goal** — Route notification replies to the correct discussion under current permissions.
**Independent test** — Compare reply headers across templates and recipients. Reply from a phone and via a colleague. Verify clean authorship, reopening and subscriber mail. Denied and empty replies must leave threads unchanged.

- [ ] T034 [P] [US3] Cover concurrent token creation, threading headers and disabled send-time behavior in server/emails/templates/BaseEmail.test.tsx.
- [ ] T035 [P] [US3] Cover forwarded, quoted, signed, denied, deleted, duplicate and resolved-thread cases in server/commands/inboundEmailReply.test.ts.
- [ ] T036 [US3] Implement atomic root token allocation and permanent nonreuse in server/models/Comment.ts per data-model.md Comment.replyToken, Comment.parentCommentId, Comment.origin, Comment.receiptId and Comment.authorId.
- [ ] T037 [P] [US3] Apply effective send-time Reply-To without changing Message-ID or References in server/emails/templates/BaseEmail.tsx, server/emails/templates/CommentCreatedEmail.tsx, server/emails/templates/CommentMentionedEmail.tsx and server/emails/templates/GroupCommentMentionedEmail.tsx.
- [ ] T038 [P] [US3] Strip HTML and plain-text quotations and signatures in server/converters/InboundReplyConverter.ts and reject empty or ambiguous remnants.
- [ ] T039 [US3] Register reply routing in server/queues/tasks/ProcessInboundEmailTask.ts and lock the root in server/commands/inboundEmailReply.ts. Recheck commenting rules and page access, atomically reopen and createWithCtx as sender with email activity and subscriber notifications. Keep standalone permissions unchanged and retain neither raw reply nor confirmation.

## Phase 6 — US4 Maintain a running log (P2)

**Goal** — Append a section without losing concurrent edits or revealing inaccessible targets.
**Independent test** — Send both suffix forms during live editing. Reload Yjs state and compare edits, headings, original actions and prior paragraphs. Compare inaccessible targets with missing ones.

- [ ] T040 [P] [US4] Exercise case-sensitive routing, malformed suffixes, cross-collection readers, all fallback cases and excerpt privacy in server/commands/inboundEmailAppend.test.ts.
- [ ] T041 [P] [US4] Race first-editor initialization, live edits and distinct appends in server/commands/documentUpdater.test.ts. Reload and decode persisted state including trailing paragraph.
- [ ] T042 [US4] Resolve short and full suffixes per contracts/application.md in server/commands/inboundEmailAppend.ts. Recheck source and team-wide target under a scoped Document NO_KEY_UPDATE lock before reading state. Drop malformed variants and reuse US2 filing for every ineligible target.
- [ ] T043 [US4] Integrate server/commands/documentUpdater.ts with server/commands/inboundEmailAppend.ts for a server-built reader append only. Capture adjacent paragraph, add stable dated heading in workspace time or UTC, body and files. Use withTrailingNode, DocumentHelper.applyToState and generation safeguards. Commit US2 records with appended outcome and broadcast after commit.
- [ ] T044 [P] [US4] Register suffix dispatch in server/queues/tasks/ProcessInboundEmailTask.ts and expose authorized section locators in server/routes/api/inboundEmail/inboundEmail.ts and app/scenes/Document/components/History/History.tsx.
- [ ] T045 [P] [US4] Include only the still-readable adjacent paragraph for successful appends in server/emails/templates/InboundEmailConfirmationEmail.tsx and keep fallback receipts indistinguishable from ordinary filing.

## Phase 7 — US5 Connect and monitor delivery (P2)

**Goal** — Let operators configure either provider and managers investigate delivery safely.
**Independent test** — Time each fresh setup through first publication. Reconcile retries, forwarded mail with failed checks, drops and failures against manager history and provider metrics.

- [ ] T046 [P] [US5] Exercise signed provider fixtures, regional changes, size boundaries, tampering, relay isolation and retry age per contracts/providers.md in server/routes/api/inboundEmail/webhooks.test.ts.
- [ ] T047 [P] [US5] Verify interrupted dispatch, lease races, retry intervals, expiry and replay after pruning in server/queues/tasks/ProcessInboundEmailTask.test.ts.
- [ ] T048 [P] [US5] Cover manager-only history, cursor ties, retired addresses and unreadable destination redaction in server/routes/api/inboundEmail/inboundEmail.test.ts.
- [ ] T049 [US5] Implement manager/admin recent RPC, bounded cursor validation and per-viewer result filtering per contracts/application.md in server/routes/api/inboundEmail/schema.ts and server/routes/api/inboundEmail/inboundEmail.ts.
- [ ] T050 [P] [US5] Implement daily durable aggregation in server/queues/tasks/InboundEmailMetricsTask.ts for distinct provider counts, median publication time, valid-address failure rate, leading drops and SC-01/03 adoption denominators. Use opaque request and message correlation.
- [ ] T051 [P] [US5] Complete separate timed SES and Mailgun walkthroughs in specs/001-email-to-outline/contracts/providers.md with actual configuration names, regional migration, relay setup, verification and troubleshooting steps.
- [ ] T052 [P] [US5] Add paginated Recent messages to app/menus/CollectionMenu.tsx and app/stores/InboundEmailStore.ts with time, sender, subject, pending and terminal labels, safe reasons, available checks and authorized links only.
- [ ] T053 [P] [US5] Schedule aggregation before batched retention in server/queues/tasks/PruneInboundEmailTask.ts per data-model.md. Remove expired diagnostics and temporary objects across outcomes while preserving replay protection, attribution, originals and files.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T054 Run all new collocated suites and quickstart.md regression commands, yarn tsc, yarn lint and scoped oxfmt checks. Resolve failures in the affected files.
- [ ] T055 Execute quickstart.md runs 1–7 including mobile usability, provider timing, concurrency, privacy and representative latency and failure thresholds. Verify run 8 measurement readiness and schedule the two post-GA observations.
- [ ] T056 Rehearse migration-first deployment and rollback from plan.md in staging. Verify gated ingress, worker recovery, backlog monitoring, preserved private reads and replay safety.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US4. US3 needs the foundation and US1 workspace gate and can proceed alongside US2. Serialize shared worker registration and reuse the event mapping from T031 for replies, moving that mapping forward if US3 runs first. US5 provider checks can begin after foundation. Complete US5 after US1–US4 for full outcome coverage, then polish. Within each story establish its checks first, implement records and commands, then integrate and verify the independent test.

## Parallel examples

| Story | Ready work |
|---|---|
| US1 | T020 settings and T021 store after RPC integration |
| US2 | T028 conversion and T029 protected reads after T027 |
| US3 | T037 headers and T038 extraction after T036 |
| US4 | T040 routing and T041 concurrency coverage |
| US5 | T049 history, T050 aggregation and T051 walkthroughs after contract checks. T052 and T053 follow that batch. |

## Implementation strategy

Validate US1 as the controls-only MVP with seeded receipts. Add US2 for the first end-to-end filing pilot and US3 for the complete P1 experience. Validate US4 with live editors and US5 with each provider separately before expanding rollout. Keep real ingress disabled for incomplete routes.
