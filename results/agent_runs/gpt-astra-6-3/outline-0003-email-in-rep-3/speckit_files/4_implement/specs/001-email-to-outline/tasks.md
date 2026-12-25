---
description: "Implementation tasks for Email to Outline"
---

# Tasks: Email to Outline

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [provider](contracts/providers.md) and [application](contracts/application.md) contracts, [quickstart](quickstart.md).

Paths start at the repository root. [P] marks independent work within a ready batch. Use the acceptance scenarios below as checkpoints. Field citations use the model table’s record names and descriptive labels where no property name was assigned.

## Phase 1 — Setup

- [X] T001 Prepare the disposable Node 24 and Yarn environment in specs/001-email-to-outline/quickstart.md with isolated PostgreSQL, Redis, private storage, SMTP capture and mocked provider boundaries. Verify the baseline build.
- [X] T002 [P] Define typed provider, verdict, route, delivery outcome, email event and TeamPreference values in shared/types.ts following both contracts.
- [X] T003 [P] Validate domain, single provider, scoped credentials, regions, relay, local development and internal image configuration in server/env.ts and document example values in .env.sample. Keep incomplete installations unavailable.

## Phase 2 — Foundational prerequisites

- [X] T004 Generate additive transactional migrations with Yarn Sequelize CLI under server/migrations/ for the six records in specs/001-email-to-outline/data-model.md including UUIDs, timestamps, team-safe references, uniqueness, due-work and history indexes, durable keys and independent deletion lifetimes. Migrate both disposable databases without seeding addresses.
- [X] T005 [P] Implement server/models/CollectionEmailAddress.ts per data-model.md (CollectionEmailAddress.teamId, CollectionEmailAddress.collectionId, CollectionEmailAddress.activatedById, CollectionEmailAddress.immutable slug snapshot, CollectionEmailAddress.unique normalized mailbox digest, CollectionEmailAddress.protected active local part, CollectionEmailAddress.lastReceivedAt, CollectionEmailAddress.retiredAt). Include collision retry and permanent retirement.
- [X] T006 [P] Implement server/models/ThreadEmailAddress.ts per data-model.md (ThreadEmailAddress.teamId, ThreadEmailAddress.rootCommentId, ThreadEmailAddress.unique random token digest, ThreadEmailAddress.encrypted recoverable token) with atomic root lookup or creation and deletion invalidation.
- [X] T007 [P] Implement server/models/InboundDelivery.ts per data-model.md (InboundDelivery.provider, InboundDelivery.requestId, InboundDelivery.providerMessageId, InboundDelivery.receivedAt, InboundDelivery.addressId, InboundDelivery.rootId, InboundDelivery.staged object reference, InboundDelivery.approved locator, InboundDelivery.senderId, InboundDelivery.From, InboundDelivery.subject, InboundDelivery.SPF, InboundDelivery.DKIM, InboundDelivery.DMARC, InboundDelivery.actorId, InboundDelivery.documentId, InboundDelivery.commentId, InboundDelivery.status, InboundDelivery.reason, InboundDelivery.attempts, InboundDelivery.leaseUntil, InboundDelivery.nextAttemptAt). Implement conditional lease transitions.
- [X] T008 [P] Implement server/models/InboundMessageKey.ts per data-model.md (InboundMessageKey.unique keyed digest, InboundMessageKey.deliveryId) with recipient-scoped provider retry coalescing and transactional logical claims using trimmed case-preserved Message-ID or exact MIME digest.
- [X] T009 Register T005–T008 in server/models/index.ts and implement availability in server/policies/inboundEmail.ts with default-on preference, complete self-host configuration, FR-001 partner and GA dates, separate February gates and shared configuration locks for publication.
- [X] T010 [P] Implement SNS verification, trusted regional subscription confirmation and SES receipt extraction in server/routes/inbound/ses.ts per contracts/providers.md including certificate checks, topic restrictions, partition DNS, failover, local-only overrides, 150 KiB decoded boundary and authorized S3 references.
- [X] T011 [P] Implement trusted ingress, bounded form parsing, constant-time signature validation, inclusive timestamp checks and atomic token-to-payload binding through expiry in server/routes/inbound/mailgun.ts per contracts/providers.md. Permit identical retries after persistence failure.
- [X] T012 [P] Implement private streaming staging and retrieval in server/storage/InboundEmailStorage.ts for exact inline bytes, scoped SES objects, US/EU Mailgun and mapped relay or MinIO locations. Enforce origin, account, prefix, timeout and byte limits during reads and refuse credentialed redirects.
- [X] T013 [P] Implement envelope parsing in server/commands/inboundEmailRoute.ts using the application contract. Normalize only the base mailbox, preserve suffix case, reserve reply routes, reject malformed or premature plus routes and distinguish retired addresses from unknown routes.
- [X] T014 Mount selected HTTPS hooks before generic parsing in server/routes/index.ts and server/routes/inbound/index.ts with ephemeral rate limits, transport caps and exact provider response codes. Persist each known recipient, trusted checks and last receipt before empty acknowledgement. Keep unknown routes aggregate-only, clean rollback staging and enqueue non-fatally after commit.
- [X] T015 Implement bounded streaming mailparser extraction in server/converters/InboundEmailConverter.ts preserving CIDs and original bytes. Limit parts and decoded totals, reject loops, DSNs, automatic mail and ambiguous From headers while allowing forwarding regardless of verdicts.
- [X] T016 Implement shared mutation dispatch in server/commands/inboundEmailProcess.ts with fresh locked availability and route checks, exact case-insensitive single active team From match, logical claim and atomic outcome. Record Unknown sender, Address turned off and No access without side effects. Fail closed for unimplemented handlers.
- [X] T017 Implement server/queues/tasks/InboundEmailTask.ts and server/queues/tasks/SweepInboundEmailTask.ts with bounded concurrency, retrieval and parsing outside locks, pending recovery, ownership checks at commit, duplicate winner recovery and transient retries after 10, 60 and 300 seconds. Register both in server/queues/tasks/index.ts.

**Checkpoint** — Both adapters can persist a receipt before acknowledgement. Restart and duplicate delivery preserve one owner. Story work starts after T017.

## Phase 3 — US1 Capture a forwarded notice (P1, MVP)

**Goal** — Publish a private, attributed page and send one receipt.

**Independent test** — Seed an active address. Forward rich mail as an editor and plain text as a viewer. Compare page, actor, sender, original and confirmation. Revoke access and try saved URLs. Verify rejected senders leave only a reason in delivery history.

- [X] T018 [P] [US1] Implement server/models/EmailContribution.ts per data-model.md (EmailContribution.unique durable source key, EmailContribution.documentId, EmailContribution.senderId, EmailContribution.actorId, EmailContribution.createdAt, EmailContribution.section anchor, EmailContribution.originalAttachmentId, EmailContribution.private attachment associations). Preserve earlier contributions and clean assets on permanent deletion.
- [X] T019 [P] [US1] Implement server/models/EmailConfirmation.ts per data-model.md (Confirmation intent.contributionId, Confirmation intent.accountId, Confirmation intent.previous paragraph anchor, Confirmation intent.previous paragraph digest, Confirmation intent.skipped file warnings, Confirmation intent.state, Confirmation intent.claimedAt) with atomic dispatch claims.
- [X] T020 [P] [US1] Build anonymous image copying in server/storage/InboundImage.ts with pinned HTTP(S) resolution, redirect revalidation, exact approved internal exceptions, unconditional metadata denial, timeouts, streaming aggregate budgets and placeholders.
- [X] T021 [US1] Register T018–T019 in server/models/index.ts and implement sanitized import in server/converters/InboundEmailConverter.ts using Outline HTML schema or escaped text, preserved prefixes or Untitled, in-place CID and copied images, trailing file blocks through the inclusive upload limit, skipped-file warnings and atomic original storage failure.
- [X] T022 [US1] Implement paginated emailContributions.list and streaming file GET in server/routes/api/emailContributions/emailContributions.ts and mount in server/routes/api/index.ts. Validate IDs, authorize current parent reads for originals and derivatives, use private no-store, nosniff and safe download disposition for .eml.
- [X] T023 [US1] Close alternative asset paths in server/routes/api/attachments/attachments.ts and server/presenters/attachment.ts. Route protected images and previews through T022 and exclude public unfurls, cached redirects and reusable signed links.
- [X] T024 [US1] Implement server/commands/inboundEmailCreate.ts and connect server/commands/inboundEmailProcess.ts to documentCreator. Require current collection readDocument, prefer sender createDocument, otherwise require the active activating manager’s creation right. Publish top-level with inherited privacy, contribution, assets, activity, revision, Filed and confirmation intent together. Clean staged failures.
- [X] T025 [P] [US1] Carry durable sender, actor and origin through server/models/Revision.ts, server/presenters/revision.ts and server/queues/processors/WebsocketsProcessor.ts while preserving standard notifications and live events.
- [X] T026 [P] [US1] Implement server/queues/tasks/EmailConfirmationTask.ts and server/emails/templates/EmailConfirmation.tsx with post-commit dispatch, pending recovery, fresh account and page checks, automatic title, link and warnings, loop headers and suppression on access loss. Reconcile uncertain claims without resending or republishing. Register in server/queues/tasks/index.ts.
- [X] T027 [US1] Render per-section “Sent by <sender> via email”, distinct filing actor, history and activity attribution and mobile View original message using app/scenes/Document/index.tsx and app/scenes/Document/components/EmailContributions.tsx with paginated authorized data.

## Phase 4 — US2 Control collection intake (P1)

**Goal** — Let managers control intake and readers copy active addresses.

**Independent test** — Enable, copy from both surfaces, rotate and disable. Check stale writes conflict, both retired routes stay dead, nonreaders see nothing and switching off blocks queued work and Reply-To even after a client refresh.

- [X] T028 [P] [US2] Implement admin-only preference validation and exclusive switch writes in server/routes/api/teams/schema.ts and server/routes/api/teams/teams.ts. Expose effective eligibility and invalidate clients on changes.
- [X] T029 [P] [US2] Implement locked enable, regenerate and disable in server/commands/collectionEmailUpdate.ts with same-team admin or Manage checks, expected-ID conflicts, immutable activating identity per generation, audit events and post-commit invalidation.
- [X] T030 [US2] Add validated authenticated info and mutation RPCs in server/routes/api/collectionEmails/collectionEmails.ts and mount in server/routes/api/index.ts. Apply CSRF, canonical IDs and reader-only address disclosure outside public payloads.
- [X] T031 [US2] Implement coalesced info fetching, mutations and invalidation on membership, switch and generation changes in app/stores/CollectionEmailsStore.ts and register in app/stores/RootStore.ts.
- [X] T032 [P] [US2] Add the gated admin Email to Outline switch under Features in app/scenes/Settings/Preferences.tsx.
- [X] T033 [P] [US2] Add Email to collection management, reader contribution explanation, copy, regenerate and disable controls with stale refresh and reader Copy email address in app/menus/CollectionMenu.tsx and app/components/CollectionEmailDialog.tsx.
- [X] T034 [P] [US2] Add the active reader-only Send email to this collection footer in app/scenes/Collection/components/Overview.tsx using the same store value.

## Phase 5 — US3 Answer a comment from email (P1)

**Goal** — Route clean replies to the correct conversation independently of collection intake.

**Independent test** — Reply on mobile to a resolved thread and forward a mention to a second commenter. Check actual authors, reopening, clean text and subscriber mail. Repeat with deleted, unauthorized, quote-only and disabled cases and expect no mutation.

- [X] T035 [P] [US3] Set shared root Reply-To at send time in server/emails/templates/CommentCreatedEmail.tsx, server/emails/templates/CommentMentionedEmail.tsx and server/emails/templates/GroupCommentMentionedEmail.tsx. Preserve BaseEmail threading and omit when unavailable.
- [X] T036 [P] [US3] Strip client quote and signature delimiters conservatively in server/converters/EmailReply.ts. Return new text only and discard empty replies and files.
- [X] T037 [P] [US3] Extract the ordinary comments.create path from server/routes/api/comments/comments.ts into server/commands/commentCreator.ts preserving validation, rights, createWithCtx and subscriber events.
- [X] T038 [US3] Wire replies in server/commands/inboundEmailProcess.ts to lock and recheck live root, document, workspace and commenting rights, reopen and create atomically as the matched sender with email origin and Replied outcome. Never fall through to capture or confirmation.

## Phase 6 — US4 Maintain a running log (P2)

**Goal** — Append once to a readable log without granting general edit rights.

**Independent test** — Race short-ID and full-slug deliveries, a duplicate, live edits and first initialization. Decode persisted Y.js and check two sections, prior edits, sharing and eligible excerpts. Compare missing, foreign and unreadable fallback and simulate SMTP failure.

- [X] T039 [P] [US4] Implement same-team case-sensitive short-ID and slug resolution in server/commands/inboundEmailTarget.ts with current addressed collection and live destination read checks, canonical UUIDs and indistinguishable unavailable results.
- [X] T040 [P] [US4] Add previous paragraph anchor and digest verification in server/queues/tasks/EmailConfirmationTask.ts and render only the still-readable unchanged excerpt in server/emails/templates/EmailConfirmation.tsx.
- [X] T041 [US4] Implement narrowly scoped append in server/commands/inboundEmailAppend.ts using server/commands/documentUpdater.ts save semantics. Lock only Document with NO_KEY_UPDATE, reload latest state, recheck rights, capture preceding paragraph, append workspace receipt date (UTC fallback), subject, body and files, normalize with withTrailingNode and apply DocumentHelper.applyToState. Preserve sharing, revisions and live sync.
- [X] T042 [US4] Connect gated plus routes in server/commands/inboundEmailProcess.ts to commit section attribution, originals, Added to page and one receipt intent with the append. Use T024 only for unavailable targets and propagate operational errors.

## Phase 7 — US5 Connect mail and investigate delivery (P2)

**Goal** — Enable unassisted setup and private delivery diagnostics.

**Independent test** — Time each guide separately to first filing under ten minutes. Compare inline and stored delivery, invalid proofs, failed and absent checks, retired routes and exhausted retries. Verify restricted links and 30-day expiry.

- [X] T043 [P] [US5] Implement gated management-only collectionEmails.recent in server/routes/api/collectionEmails/collectionEmails.ts with validated limit and offset, indexed newest-first 30-day history across generations, receipt time, sender, subject, verdicts or unreported, all contract outcomes and reasons. Authorize each target before returning titles or links.
- [X] T044 [P] [US5] Register server/queues/tasks/CleanupInboundEmailTask.ts in server/queues/tasks/index.ts to clear completed staging promptly, sweep orphans and purge expired history and temporary bytes after 30 days while preserving digest tombstones, contributions and private assets.
- [X] T045 [P] [US5] Complete both operator walkthroughs in specs/001-email-to-outline/quickstart.md with actual environment keys, DNS, trusted forwarding boundary, scoped credentials, SES partitions and failover, Mailgun regional and relay storage, Google Groups, Exchange shared mailboxes, plus preservation and inline and stored test deliveries.
- [X] T046 [US5] Add gated paginated Recent messages in app/components/CollectionEmailDialog.tsx and app/stores/CollectionEmailsStore.ts with manager-only visibility, authorized links and cache eviction on permission loss.

## Phase 8 — Polish and cross-cutting concerns

- [X] T047 Instrument server/queues/tasks/InboundEmailTask.ts and server/routes/inbound/index.ts with redacted provider request and message IDs, counts, leading drop reasons, processing and publication medians and distinct valid-address failure ratio including drops in the denominator. Document SC-001 and SC-003 cohort queries and measurement dates in specs/001-email-to-outline/quickstart.md.
- [ ] T048 Run focused Vitest regressions, type checks, scoped formatting and lint plus the provider, concurrency, outage, privacy, mobile and five unassisted acceptance scenarios in specs/001-email-to-outline/quickstart.md. Record results against SC-001–006 and schedule post-GA measurements.
- [X] T049 Document migration-before-worker-before-web deployment, partner gates on January 18 and February 12, GA April 6 (2027), guide publication and gate-first rollback with job drain and retained private serving in specs/001-email-to-outline/quickstart.md.

## Dependencies and execution order

Setup → foundation → US1 → US4. Foundation → US2 → US5. Foundation → US3 independently. All five → polish. US5 can exercise capture and append outcomes with fixtures before end-to-end validation. US1 records drop reasons immediately. The manager-facing history arrives with US5. Verify switch effects on notification headers once US3 lands.

Run numbered work in order within each phase except independent batches. Finish T004 before T005–T008 and T009 before T010–T013. Serialize edits to shared registries, dispatch and API mounts across branches.

## Parallel examples by story

| Story | Ready work |
|---|---|
| US1 | T018, T019 and T020 together, then T025 and T026 after T024 |
| US2 | T028 with T029, then T032–T034 after T031 |
| US3 | T035–T037 together before dispatch integration |
| US4 | T039 with T040 after capture |
| US5 | T043–T045 together after management |

## Implementation strategy

Validate US1 first with a fixture address. Deliver US2 and US3 for the partner beta before enabling real workspaces. Add US4 and US5 incrementally behind the February gates. Require all independent checkpoints and release checks before GA. Keep unsupported plus routes closed throughout.

## Implementation checkpoint

See [validation results](quickstart.md#implementation-validation-on-december-24-2026) for the environment, implementation decisions and measured outcomes. T048 passed the local automated checks. Live provider timing and unassisted mobile participant sessions remain unverified.
