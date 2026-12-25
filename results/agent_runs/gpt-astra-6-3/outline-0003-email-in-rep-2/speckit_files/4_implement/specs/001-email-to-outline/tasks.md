# Tasks: Email to Outline

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/intake.md](contracts/intake.md) and [quickstart.md](quickstart.md). Paths below start at the repository root. New module names are proposed. Generate migration timestamps with Yarn Sequelize CLI. [P] marks independent work within the waves below.

## Phase 1 — Setup

- [X] T001 Add a maintained SNS validator with a controllable certificate loader via Yarn in package.json and review yarn.lock for scoped changes.
- [X] T002 [P] Define typed provider, route, outcome, reason, check and RPC payloads from contracts/intake.md in shared/types/EmailIntake.ts.
- [X] T003 [P] Validate single-provider selection, inbound domain, trusted issuers, digest keys, regional destinations, separate credentials, private grants and resource limits in server/env.ts and document placeholders in .env.sample. Keep unconfigured deployments operational.

## Phase 2 — Foundation blocking all stories

- [X] T004 Generate server/migrations/<timestamp>-email-intake.js and register models in server/models/index.ts with UUIDs, UTC dates, workspace-safe foreign keys, uniqueness, retention boundaries and lookup indexes from data-model.md. Include durable Mailgun token binding and reversible migration order.
- [X] T005 [P] Implement availability in server/models/Team.ts and server/presenters/team.ts using data-model.md Team.email intake preference, deployment readiness and cloud rollout. Share the gate with workers and outbound templates.
- [X] T006 [P] Implement generation storage, collision retries, permanent digest reservations and active lookup in server/models/CollectionEmailAddress.ts per data-model.md CollectionEmailAddress.teamId, CollectionEmailAddress.collectionId, CollectionEmailAddress.ownerId, CollectionEmailAddress.address, CollectionEmailAddress.enabledAt, CollectionEmailAddress.retiredAt and CollectionEmailAddress.lastReceivedAt.
- [X] T007 [P] Implement replay tombstones and diagnostic persistence in server/models/EmailReceipt.ts and server/models/EmailDelivery.ts per data-model.md Receipt key.digest, EmailDelivery.receiptId, EmailDelivery.generationId, EmailDelivery.rootId, EmailDelivery.provider, EmailDelivery.requestId, EmailDelivery.messageId, EmailDelivery.teamId, EmailDelivery.collectionId, EmailDelivery.receivedAt, EmailDelivery.sender, EmailDelivery.subject, EmailDelivery.senderId, EmailDelivery.actorId, EmailDelivery.verdicts, EmailDelivery.stagingReference, EmailDelivery.attempt, EmailDelivery.nextAttemptAt, EmailDelivery.leaseExpiry, EmailDelivery.status, EmailDelivery.reason, EmailDelivery.omissions, EmailDelivery.documentId, EmailDelivery.commentId and EmailDelivery.completedAt.
- [X] T008 [P] Build scoped streaming retrieval in server/utils/email/retrieve.ts with separate service credentials, scheme/host/port/path and resolved-network pinning, no userinfo or redirects, explicit private grants, byte caps and deadlines.
- [X] T009 [P] Verify signed SNS notifications and subscriptions in server/routes/email/ses.ts using T008, approved regional topics and certificate/confirmation paths. Bind confirmation token, auto-confirm after verification and accept base64 through 150 KB or approved S3 references with verdicts and failover.
- [X] T010 [P] Verify stored forms in server/routes/email/mailgun.ts with constant-time timestamp/token HMAC, clock tolerance, inclusive 24-hour window and atomic token-to-payload binding. Use T008 for regional or mapped MinIO retrieval and require independently authenticated envelope metadata.
- [X] T011 [P] Implement trusted assertion verification in server/utils/email/identity.ts binding issuer, mailbox, recipient, time and raw digest. Reject automation and missing/multiple From, require exact case-insensitive active workspace membership and treat checks as diagnostic only.
- [X] T012 Implement server/commands/receiveEmail.ts to persist immutable private bytes or trusted locators before acknowledgment, reject and count missing IDs, atomically reserve each envelope recipient and insert received work per data-model.md Receipt key.digest. Schedule non-fatally after commit.
- [X] T013 Mount bounded configured-only POST hooks in server/routes/index.ts and server/routes/email.ts before generic parsing. Apply contracts/intake.md schemas and opaque 400/403/503/200 responses without waiting for conversion.
- [X] T014 Implement server/queues/tasks/ProcessEmailTask.ts with bounded streaming mailparser, part/depth/aggregate limits, envelope-only routing, exclusive reply namespace, literal issued base and strict suffix parsing. Fence claims and terminal writes per data-model.md EmailDelivery.attempt, EmailDelivery.leaseExpiry, EmailDelivery.nextAttemptAt, EmailDelivery.status and EmailDelivery.reason. Keep network work outside locks and recheck identity, gate and destination under coordinated locks before mutation. Drop unsupported routes safely.
- [X] T015 Register periodic recovery in server/queues/index.ts and server/queues/tasks/RecoverEmailTask.ts for unscheduled, due and expired claims, terminal staging cleanup and abandoned uploads. Apply data-model.md transitions without replaying completed work.

**Checkpoint** — Durable duplicate acceptance survives a queue outage. Unverified mail cannot reach content handlers.

## Phase 3 — US1 Capture a forwarded message (P1, MVP)

**Goal and independent check** — Seed an enabled generation. Forward formatted mail as creator and plain text as viewer. Verify attribution, one confirmation, durable images and PDF, byte-identical original and zero bytes from saved URLs after revocation.

- [X] T016 [P] [US1] Model permanent filings and private children in server/models/EmailContribution.ts and server/models/EmailObject.ts per data-model.md EmailContribution.filing UUID, EmailContribution.documentId, EmailContribution.senderId, EmailContribution.actorId, EmailContribution.receivedAt, EmailContribution.original object key, EmailContribution.stable section marker and child EmailObject.id, EmailObject.role, EmailObject.media type, EmailObject.safe display name, EmailObject.size and EmailObject.private key. Release only after permanent removal and revision reference checks.
- [X] T017 [P] [US1] Implement server/models/EmailConfirmation.ts per data-model.md Confirmation.contributionId, Confirmation.userId, Confirmation.preceding paragraph and Confirmation.state with atomic claims, transient context cleanup and abandoned-send reconciliation.
- [X] T018 [US1] Build server/utils/email/convert.ts using Outline HTML import sanitization or literal text, exact raw .eml retention, CID and independently approved linked-image copies, trailing file blocks within workspace limits and logged omissions without remote fallback.
- [X] T019 [US1] Implement server/commands/fileEmail.ts and dispatch from server/queues/tasks/ProcessEmailTask.ts. Lock source and revalidate generation and reader including guests. Publish top-level via documentCreator with full subject or Untitled, even for files alone. Prefer direct creation, otherwise recheck owner creation rights solely for this action and record visible failure if invalid. Commit content, objects, both identities, source, activity, receipt outcome, last receipt time and confirmation intent together.
- [X] T020 [P] [US1] Register GET emailFiles.download in server/routes/api/emailFiles/emailFiles.ts and server/routes/api/index.ts. Enforce current page read for originals, files, images, ranges and thumbnails with indistinguishable denials, private no-store, nosniff, safe dispositions and no storage redirects.
- [X] T021 [P] [US1] Dispatch committed intents in server/queues/tasks/ConfirmEmailTask.ts and server/emails/templates/EmailFiledEmail.tsx. Reload active recipient, current mailbox and read permission in beforeSend, use current title and canonical link, suppress revoked sends, retry only definite pre-acceptance failures and reconcile ambiguous sends independently.
- [X] T022 [US1] Expose authorized contribution metadata in server/presenters/document.ts and render per-section sender credit, View original message and protected previews in app/scenes/Document/components/EmailContribution.tsx and app/scenes/Document/index.tsx. Preserve stable authenticated references in shared/editor/nodes/Attachment.tsx and distinguish actor and sender in revision and activity views via server/presenters/revision.ts and server/presenters/event.ts.

## Phase 4 — US2 Answer a comment from email (P1)

**Goal and independent check** — With no collection address, answer a forwarded mention as another commenter. Expect one clean attributed reply, reopening and subscriber updates. Revocation or empty text must leave resolution unchanged.

- [X] T023 [P] [US2] Implement atomic get-or-create and current document lookup in server/models/EmailThreadRoute.ts per data-model.md Thread route.root Comment UUID and Thread route.token. Invalidate deleted roots.
- [X] T024 [P] [US2] Strip quoted HTML, plain separators, signatures and empty results in server/utils/email/replyText.ts.
- [X] T025 [US2] Add gated asynchronous beforeSend lookup and synchronous replyTo in server/emails/templates/CommentCreatedEmail.tsx, server/emails/templates/CommentMentionedEmail.tsx and server/emails/templates/GroupCommentMentionedEmail.tsx. Share root routing across replies and recipients while preserving subscriptions, fallback and conversation headers.
- [X] T026 [US2] Extract shared posting from server/routes/api/comments/comments.ts into server/commands/replyByEmail.ts and connect server/queues/tasks/ProcessEmailTask.ts. Lock root, recheck page read and comment policy, createWithCtx as sender under root, reopen atomically and record source, normal events and replied outcome. Never fall back to filing or confirmation.

## Phase 5 — US3 Manage collection intake (P1)

**Goal and independent check** — Enable twice, copy as reader on mobile and desktop, rotate or disable with mail queued and verify retired mail drops. Workspace suspension hides discovery and stops replies while retaining generations.

- [X] T027 [P] [US3] Add admin-only preference validation and update in server/routes/api/teams/schema.ts and server/routes/api/teams/teams.ts coordinated with worker locks. Wire the Features switch in app/scenes/Settings/Features.tsx and app/routes/settings.tsx and app/hooks/useSettingsConfig.ts.
- [X] T028 [P] [US3] Define explicit workspace admin or collection manager authority in server/policies/collection.ts and implement locked idempotent enable, regenerate and disable in server/commands/manageCollectionEmail.ts. Format issued slug and token per FR-002, preserve across renames, transfer ownership on rotation, retire immediately and audit actor, action and generation via Event.
- [X] T029 [US3] Register validated info, enable, regenerate and disable RPCs in server/routes/api/collectionEmails/schema.ts, server/routes/api/collectionEmails/collectionEmails.ts and server/routes/api/index.ts. Resolve canonical collection IDs, reauthorize session and restrict active discovery to available readers.
- [X] T030 [US3] Wire app/stores/CollectionEmailsStore.ts into app/stores/RootStore.ts with coalesced reads and invalidation on generation, policy or availability changes.
- [X] T031 [P] [US3] Add authorized Email to collection controls and reader Copy email address with feedback in app/menus/CollectionMenu.tsx and app/scenes/Collection/components/EmailSettings.tsx.
- [X] T032 [P] [US3] Add responsive Send email to this collection footer with sender eligibility help and accessible copy feedback in app/scenes/Collection/components/Overview.tsx.

## Phase 6 — US4 Maintain a running log (P2)

**Goal and independent check** — As a viewer append by short ID and slug across collections during live edits. Reload Yjs and verify both sections, prior text, files, sharing and excerpts. Compare inaccessible and missing target fallback.

- [X] T033 [P] [US4] Resolve case-sensitive suffixes in server/utils/email/resolvePage.ts within team, requiring source and published target read. Return one unmatched result for absent, private, foreign, archived or deleted targets.
- [X] T034 [P] [US4] Extend server/emails/templates/EmailFiledEmail.tsx to include only still-current readable context per data-model.md Confirmation.preceding paragraph.
- [X] T035 [US4] Implement server/commands/appendEmail.ts with scoped Document NO_KEY_UPDATE lock through save, reload and reauthorize, append UTC receipt-date and subject heading plus converted nodes without edit grants. Apply withTrailingNode and DocumentHelper.applyToState to current state, preserving sharing and history. Commit canonical contribution, prior paragraph intent, events and appended outcome together.
- [X] T036 [US4] Gate suffix handling in server/queues/tasks/ProcessEmailTask.ts, routing every valid unmatched result through server/commands/fileEmail.ts with identical responses and actual destination confirmation. Preserve per-section originals and attribution in app/scenes/Document/components/EmailContribution.tsx.

## Phase 7 — US5 Connect and monitor delivery (P2)

**Goal and independent check** — Configure each provider on a fresh instance. Compare duplicates, forwarded check failures, retries and expired records against manager-only Recent messages. Verify originals survive expiry.

- [X] T037 [P] [US5] Expand specs/001-email-to-outline/quickstart.md with separate timed SES and Mailgun walkthroughs using actual settings, trusted assertion provisioning and stripping, Exchange, Groups and shared mailbox examples, DNS, regional failover, size boundaries, private relay mappings and first filing.
- [X] T038 [P] [US5] Implement manager-only collectionEmails.list in server/routes/api/collectionEmails/schema.ts and server/routes/api/collectionEmails/collectionEmails.ts with bounded descending time/ID cursor across generations, strict 30-day read cutoff, contract labels, safe reasons, omissions, unreported checks and freshly authorized page links only.
- [X] T039 [P] [US5] Schedule bounded diagnostic expiry in server/queues/tasks/PurgeEmailTask.ts and server/queues/index.ts retaining receipt tombstones, contributions and objects.
- [X] T040 [P] [US5] Instrument server/utils/email/metrics.ts and server/queues/tasks/ProcessEmailTask.ts for provider/outcome counts, distinct valid failure rate, receipt-to-visible histogram, ranked drop reasons and request/message correlation without content, subjects, signed URLs or secrets.
- [X] T041 [US5] Add gated paginated Recent messages to app/stores/CollectionEmailsStore.ts and app/scenes/Collection/components/EmailSettings.tsx with time, sender, subject, result, reason, omissions, checks and permitted links. Clear stale rows on policy changes.

## Phase 8 — Polish and cross-cutting concerns

- [X] T042 Review localized US English, keyboard labels, responsive controls and revoked-access states across app/scenes/Collection/components/EmailSettings.tsx and app/scenes/Document/components/EmailContribution.tsx. Run focused checks from specs/001-email-to-outline/quickstart.md where available, Yarn type checking, formatting and linting.
- [X] T043 Rehearse specs/001-email-to-outline/quickstart.md including concurrent replay, interrupted confirmations, retry exhaustion, first-editor races, subscriber and live updates, saved-link revocation and provider timing. Record SC-002 and SC-004–007 evidence and outstanding partner trials there.
- [X] T044 Document staged gates, rollback drain preserving authorized reads, and day-60 active cloud workspace adoption and day-90 notification-enabled reply share measurements against SC-001 and SC-003 in specs/001-email-to-outline/quickstart.md.

## Dependencies and execution order

Setup → foundation → {US1, US2, US3}. US1 → US4. US3 → US5 diagnostics. US5 provider walkthroughs and metrics can start after foundation. End-to-end US5 acceptance uses US1 and US3. All stories → polish.

Complete T001 then T002/T003. After T004 run T005–T008 together. After those run T009–T011 together, then T012–T015 in order. Serialize edits to shared registries and ProcessEmailTask.ts across stories. Within each story follow ID order except for these parallel examples.

- **US1** — Run T016 with T017, then T020 with T021 after T019.
- **US2** — Run T023 with T024 before integrating notifications and posting.
- **US3** — Run T027 with T028, then T031 with T032 after T030.
- **US4** — Run T033 with T034 before T035.
- **US5** — Run T037–T040 together, then integrate T041.

## Implementation strategy

Deliver foundation and US1 first against a seeded generation. Add US2 and US3 for the January 18 partner beta with both adapters. Enable US4 and US5 diagnostics February 12. Complete acceptance before March 12 freeze and target April 6 GA. Use the existing acceptance guide for verification. The specification requests no separate automated test deliverables.

Data-model citations use descriptive field names where the model supplies prose only. The dated migration path is a CLI placeholder.
