---
description: "Implementation tasks for Email to Outline"
---

# Tasks for Email to Outline

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Format** — `[ID] [P?] [Story?] Description`. Tasks marked `[P]` can run alongside the specified peer tasks once their shared prerequisites are complete.

**Sequencing decision** — Build durable ingress and a provider-neutral fixture path in the foundation. US5 connects live providers. US3 delivers address setup before the beta and adds Recent messages for the February increment. The spec's independent tests are verification checkpoints using the quickstart.

## Phase 1 — Setup

- [X] T001 Define provider/domain, scoped storage and relay, approved image sources, and streaming budget configuration in `server/env.ts` and `.env.sample`. Validate each integration's configuration before treating it as available.

## Phase 2 — Foundational prerequisites

- [X] T002 Implement effective inbound enablement in `server/models/Team.ts` and `server/routes/api/teams/{schema,teams}.ts` using admin-only preference updates, cloud rollout enrollment, and self-hosted opt-in with configured provider/domain. Expose the effective capability and make preference updates serialize with content writes.
- [X] T003 [P] Implement route persistence in `server/migrations/20261012120100-create-inbound-email-routes.js`, `server/models/CollectionEmailAddress.ts`, and `server/models/EmailThreadRoute.ts`. Apply workspace-scoped UUID relations and timestamps and enforce the [data-model.md](data-model.md) definitions for `Collection email address.workspace`, `Collection email address.collection`, `Collection email address.normalized local-part`, `Collection email address.immutable slug snapshot`, `Collection email address.ten-character token`, `Collection email address.enabling user`, `Collection email address.created/disabled times`, `Collection email address.last receipt`, `Thread route.workspace`, `Thread route.root comment`, `Thread route.opaque token`, and `Thread route.creation time`. Include address tombstones and uniqueness for active collections and root threads.
- [X] T004 Create inbox, deduplication, contribution, asset, and confirmation persistence in `server/migrations/20261012120200-create-inbound-email-deliveries.js` and `server/models/{InboundEmailDelivery,InboundEmailReceipt,EmailContribution,EmailAsset,EmailConfirmationIntent}.ts`. Use workspace-scoped UUID relations, timestamps, uniqueness, and due-work/history indexes. Apply [data-model.md](data-model.md) constraints for `Inbox and history.provider integration ID`, `Inbox and history.request ID`, `Inbox and history.recognized recipient`, `Inbox and history.route generation`, `Inbox and history.Message-ID`, `Inbox and history.fallback key`, `Inbox and history.verified account`, `Inbox and history.From evidence class`, `Inbox and history.sender display`, `Inbox and history.subject`, `Inbox and history.mail verdicts`, `Inbox and history.state`, `Inbox and history.outcome`, `Inbox and history.reason`, `Inbox and history.lease`, `Inbox and history.attempts`, `Inbox and history.retry time`, `Inbox and history.private MIME reference`, and `Inbox and history.optional contribution`. Apply the same source for `Deduplication receipt.recipient key`, `Deduplication receipt.digest of Message-ID or fallback`, and `Deduplication receipt.terminal marker`.
- [X] T005 Complete contribution, asset, and confirmation schema and model constraints in `server/migrations/20261012120200-create-inbound-email-deliveries.js` and `server/models/{EmailContribution,EmailAsset,EmailConfirmationIntent}.ts`. Apply [data-model.md](data-model.md) to `Email contribution.unique delivery identity`, `Email contribution.workspace`, `Email contribution.sender`, `Email contribution.acting user`, `Email contribution.page or reply comment`, `Email contribution.kind`, `Email contribution.received time`, `Email contribution.source`, `Email contribution.associated assets`, `Email contribution.private MIME original`, and `Email contribution.optional append context`. Apply the same source to `Email asset.contribution`, `Email asset.page`, `Email asset.attachment or private original key`, `Email asset.validated MIME`, `Email asset.byte length`, `Confirmation intent.unique page contribution`, `Confirmation intent.state`, `Confirmation intent.recipient account ID`, `Confirmation intent.safe omission descriptors`, and `Confirmation intent.bounded preceding paragraph snapshot`.
- [X] T006 Implement normalized envelope routing, durable acceptance, and scoped private staging in `server/commands/recordInboundEmail.ts` and `server/storage/files/InboundEmailStorage.ts`. Persist before acknowledgment, retain retired-route outcomes for known collections, reserve recipient plus canonical dedup identity before content writes, and resolve missing Message-ID via stable delivery identity or message digest. Schedule by delivery ID after commit with non-fatal queue error handling.
- [X] T007 [P] Verify independently trusted mailbox evidence bound to the outer From, envelope recipient, message and freshness in `server/utils/inboundEmail/verifyMailbox.ts`. Use exact case-insensitive matching against active accounts in the routed workspace and preserve provider verdicts separately, including unknown verdicts and failed checks.
- [X] T008 Implement the leased worker and recovery sweep in `server/queues/tasks/ProcessInboundEmailTask.ts`, `server/commands/processInboundEmail.ts`, and `server/services/cron.ts`. Reconcile unscheduled work and expired leases, bound retries to four total attempts with increasing delays, and record terminal outcomes. Fence stale attempts and serialize content commits by delivery, workspace feature state and route in a consistent lock order. Revalidate actor/account, current policy and generation before writes. Expose a normalized receipt entry point for fixture-based validation.

## Phase 3 — US1, File an email in a collection (P1)

**Goal** — Publish a top-level page from an eligible email and return a private page and source link.

**Independent test** — Submit formatted mail with a PDF using an enabled fixture address. Repeat as a viewer or guest and revoke page access before trying the original and asset links again.

- [X] T009 [P] [US1] Implement bounded MIME conversion in `server/converters/InboundEmailConverter.ts` and approved image retrieval in `server/utils/inboundEmail/fetchImage.ts`. Reuse mailparser and `server/converters/DocumentConverter.ts` for HTML import parity, use plain text fallback, retain full subjects with the blank-subject fallback, preserve inline images, and stage copied images and file blocks. Honor upload and aggregate limits while reading, record oversized omissions, and constrain image requests through redirects and connection resolution, including explicitly configured internal sources.
- [X] T010 [P] [US1] Widen document titles to text in `server/migrations/20261012120300-widen-document-titles.js` and `server/models/Document.ts`. Accept bounded full subjects on the inbound path while preserving ordinary RPC title limits.
- [X] T011 [US1] Implement collection filing in `server/commands/fileInboundEmail.ts` using `server/commands/documentCreator.ts` and register it in `server/commands/processInboundEmail.ts`. Require current collection read access. File as the sender when eligible or as the still-eligible enabling manager. Commit publication, sender and actor attribution, original and asset relations, Filed outcome, and one confirmation intent together. Emit the ordinary contextual activity and live update events with email source attribution.
- [X] T012 [P] [US1] Implement the page confirmation template and dispatcher in `server/emails/templates/InboundEmailConfirmation.tsx` and `server/queues/tasks/SendInboundEmailConfirmationTask.ts`. Claim before sending, resolve the current account mailbox and page link, suppress after access loss, include oversized omissions and optional prior paragraph, and clear the snapshot at terminal disposition. Retry definitively unaccepted sends only and record ambiguous SMTP submissions without replaying content or sending a second confirmation.
- [X] T013 [US1] Implement authenticated page-scoped original and asset streaming in `server/routes/api/attachments/attachments.ts` and `server/presenters/document.ts`. Recheck current page read permission for every request, return originals as private `.eml` downloads, and cover share, preview and export paths so unauthenticated readers cannot obtain bytes.
- [X] T014 [US1] Surface sender attribution and original message actions in `app/scenes/Document/components/Header.tsx`, `app/scenes/Document/components/SharedHeader.tsx`, and `app/models/Document.ts`. Verify the action and protected rendering at mobile width and in previews, with page activity distinguishing the sender and filing actor.
- [X] T015 [US1] Register confirmation recovery and private-object cleanup in `server/services/cron.ts` and `server/storage/files/InboundEmailStorage.ts`. Recover committed pending sends, expire abandoned staged files and unused MIME, and retain committed page assets and originals through history purge until page lifecycle cleanup.

## Phase 4 — US2, Reply to a comment notification (P1)

**Goal** — Route authorized inbox replies into the original thread with ordinary notifications.

**Independent test** — Reply to a forwarded notification above a signature and quoted text. Verify the authorized reply reopens the thread, then revoke commenting permission and verify a later reply leaves the thread unchanged.

- [X] T016 [P] [US2] Add stable root-thread Reply-To generation in `server/models/EmailThreadRoute.ts` and apply it at send time in `server/emails/templates/{CommentCreatedEmail,CommentMentionedEmail,GroupCommentMentionedEmail}.tsx` and `server/queues/processors/NotificationsProcessor.ts`. Cover new comments, replies and mentions, preserve threading headers, and omit Reply-To when effective enablement is off.
- [X] T017 [P] [US2] Strip signatures and quoted history from bounded reply content in `server/converters/InboundEmailReplyConverter.ts`. Return no content for a reply that is empty after cleanup.
- [X] T018 [US2] Create authorized replies in `server/commands/replyToInboundEmail.ts` and wire dispatch in `server/commands/processInboundEmail.ts`. Reuse the policy and event path in `server/routes/api/comments/comments.ts` and `server/policies/comment.ts`. Lock the live root before mutation and commit reply, reopen and Replied attribution together. Drop empty, deleted-thread and unauthorized deliveries without notifications.

## Phase 5 — US3, Manage an address and review delivery (P1)

**Goal** — Give readers an address they can copy and managers lifecycle controls and private diagnostics.

**Independent test** — Enable as a manager, copy as a reader, send a message, inspect its outcome as manager, then rotate or disable while a delivery is queued and verify the stale delivery cannot write.

- [X] T019 [P] [US3] Add Settings → Features → Email to Outline in `app/scenes/Settings/Features.tsx`, `app/routes/settings.tsx`, and `app/models/Team.ts`. Use the admin settings capability and expose configured availability while preserving the direct AI settings route.
- [X] T020 [US3] Implement lifecycle policy and RPC in `server/policies/collection.ts`, `server/routes/api/collections/{collections,schema}.ts`, and `server/commands/updateCollectionEmailAddress.ts`. Resolve slugs to canonical IDs. Enable idempotently, generate secure collision-safe addresses, atomically retire on rotation, create a fresh generation on re-enable, and audit lifecycle changes. Serialize with worker commits.
- [X] T021 [US3] Expose the current address and server capabilities in `server/presenters/collection.ts`, `app/models/Collection.ts`, `app/stores/CollectionsStore.ts`, `app/menus/CollectionMenu.tsx`, and `app/scenes/Collection/components/Overview.tsx`. Add reader copy and instructions and capability-gated lifecycle controls.
- [X] T022 [US3] Implement paginated manager/admin Recent messages in `server/routes/api/collections/{collections,schema}.ts` and `server/presenters/inboundEmailDelivery.ts`. Return the six collection outcomes, time, sender, subject and independent checks. Apply a separate destination read check before showing link or destination details. Purge history metadata after 30 days via `server/services/cron.ts` while retaining originals and minimal terminal dedup receipts per route lifecycle.
- [X] T023 [US3] Show Recent messages and paginated outcome details in `app/scenes/Collection/components/RecentEmailMessages.tsx`, `app/scenes/Collection/components/Overview.tsx`, and `app/stores/CollectionsStore.ts`. Honor the manager capability and server redaction, including Unknown sender and cross-collection results.

## Phase 6 — US4, Append an email to a running log (P2)

**Goal** — Append a dated section to a readable page through a collection address suffix.

**Independent test** — Append twice concurrently using a readable cross-collection target while editing collaboratively. Verify both sections and the live edit persist, and exercise unreadable-target fallback and missing collection access.

- [X] T024 [P] [US4] Parse ten-character URL IDs and full slugs in `server/utils/inboundEmail/resolveAppendTarget.ts`. Require addressed-collection read access before resolving a workspace-scoped target and normalize missing, unreadable and out-of-workspace destinations to ordinary filing. Use the loaded page's canonical UUID.
- [X] T025 [P] [US4] Implement a transaction-scoped, read-authorized append in `server/commands/appendInboundEmail.ts`. Lock the destination with targeted `NO_KEY_UPDATE` before reading content or Y.js state. Append a workspace-time-zone date and subject heading plus body and files. Use `withTrailingNode` and `DocumentHelper.applyToState`, coordinate persistence and live propagation via `server/collaboration/APIUpdateExtension.ts`, and capture the preceding paragraph from the locked state.
- [X] T026 [US4] Wire append and uniform filing fallback in `server/commands/processInboundEmail.ts`. Recheck current authorization inside the content transaction and commit Added to page, source, assets, activity and confirmation intent with the append. Verify persisted collaborative state and confirm that revoked collection access causes neither a write nor a confirmation.

## Phase 7 — US5, Connect an inbound mail provider (P2)

**Goal** — Let self-hosted operators connect either provider within configured trust boundaries.

**Independent test** — Follow both provider walkthroughs with an attachment through inline and stored flows, repeat a valid delivery, and verify an unapproved source receives neither a request nor credentials.

- [X] T027 [P] [US5] Implement the SES adapter in `server/utils/inboundEmail/ses.ts`. Verify SNS signatures and configured topic/subscription identity, handle subscription confirmation and inline MIME, and resolve receipt-action objects only with scoped regional S3 credentials against the configured bucket and prefix.
- [X] T028 [P] [US5] Implement the Mailgun adapter in `server/utils/inboundEmail/mailgun.ts`. Authenticate signed raw MIME and stored callbacks, bind retrieval and credentials to the authorized integration and origin, and support explicitly approved compatible storage with equivalent authenticated evidence. Bound reads and validate source boundaries across redirects.
- [X] T029 [US5] Mount `POST /webhooks/inbound-email/:provider` in `server/routes/inboundEmail.ts` and `server/routes/index.ts`. Use configured integration and authenticated envelope routing before calling durable receipt. Acknowledge accepted, duplicate and terminal routing drops without disclosure, reject invalid requests, and signal retry for transient persistence failure.
- [ ] T030 [US5] Extend `docs/SERVICES.md` and `.env.sample` with provider/domain setup, attested forwarding, authorized subscriptions or routes, approved storage and image sources, and inline/stored operator walkthroughs. Verify the intended setup can be completed in under ten minutes per provider with prerequisites ready.

## Phase 8 — Polish and cross-cutting verification

- [X] T031 Instrument receipt, filing, drops, latency and terminal failures in `server/commands/{recordInboundEmail,processInboundEmail}.ts` and `server/logging/{Metrics,Logger}.ts`. Report median processing time and leading normalized drop reasons by provider, and correlate restricted diagnostics with request ID and Message-ID without using either identifier as a metric label.
- [ ] T032 Run the focused verification in `specs/001-email-to-outline/quickstart.md` with disposable services. Cover lifecycle races, concurrency, retry/fencing, late replay after purge, ambiguous confirmation, authorization and direct assets, live collaboration and real provider walkthroughs. Run targeted existing regressions, formatting, lint and type checks.
- [ ] T033 Review rollout evidence against `specs/001-email-to-outline/spec.md`. Measure receipt-to-visible latency and terminal failure rate, and establish reporting for adoption, email reply share, provider setup time and beta first-attempt usability over the specified release windows.

## Implementation verification

- T014 passed a 390px browser check for downloading an original and hiding source mail in an anonymous share preview. The download authorization regression also covers access loss after page deletion.
- T030 operator instructions cover both providers. Live setup timing requires provisioned provider accounts, receiving domains, and relay credentials.
- T032 disposable PostgreSQL and Redis covered concurrent filing and appending, persisted Y.js content, rotation of queued mail, delivery retries, replay after history removal, thread reopening, ambiguous SMTP confirmation, direct downloads, a 390px share preview, and signed provider fixtures for SES inline and Mailgun inline and stored mail. A browser connected to the collaboration service also retained two simultaneous inbound appends and an interactive edit after reloading. Live provider delivery is still pending.
- T033 three local fixture filings had a median of 0.122 seconds from recorded receipt to committed outcome. Two test runs deliberately injected terminal storage failures. The operator guide defines the production metrics and study windows. Adoption, reply share, provider setup time, first-attempt usability, and production latency and failure targets require rollout evidence.

## Dependencies and execution order

`Setup → Foundation → US1 → US4 → Final verification`

`Foundation → US2, US3, and US5 → Final verification`

- T002 and T003 can run together. T003 precedes T004, and T004 precedes T005. T006 uses the persistence models. T007 can run during T006. T008 joins both paths and uses the effective workspace flag.
- US1 uses an enabled address fixture until T020 is available. US4 uses US1 conversion, filing fallback, asset storage and confirmation. US2 uses a resolved-thread fixture. US3 uses seeded deliveries until live ingress is available. US5 adapters and endpoint can be built against the normalized receipt interface. Live end-to-end verification requires either a filing or reply path.
- Coordinate shared edits to `server/commands/processInboundEmail.ts` and `server/services/cron.ts`. Validate history redaction again after cross-collection append is integrated.

## Parallel examples

| Story | Tasks that can run together | Integration |
| --- | --- | --- |
| US1 | T009 conversion, T010 title storage and T012 confirmation dispatcher | T011 joins conversion and title storage. T015 schedules confirmation recovery |
| US2 | T016 notification addressing and T017 reply cleanup | T018 uses the stable route and cleaned content |
| US3 | T019 workspace settings and T020 collection lifecycle | T021 uses the lifecycle contract. T023 follows T022 |
| US4 | T024 target resolution and T025 collaborative append command | T026 composes both with normal filing |
| US5 | T027 SES and T028 Mailgun | T029 mounts both adapters. T030 verifies the documented flows |

## Implementation strategy

1. Validate US1 as the first increment with a configured collection fixture, normalized provider receipt and mail sink.
2. For the January beta, add US2 and US3 address setup (T019–T021), and wire the launch provider through US5. Confirm filing, replying and address setup end to end before rollout.
3. For February, add US4 and US3 history (T022–T023), including destination redaction. Complete both provider walkthroughs and cross-cutting verification for freeze and general availability.
