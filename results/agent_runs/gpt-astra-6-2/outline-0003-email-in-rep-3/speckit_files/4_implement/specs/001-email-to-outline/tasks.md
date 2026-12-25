---
description: "Implementation tasks for Email to Outline"
---

# Tasks: Email to Outline

Use [the plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [acceptance guide](quickstart.md). Paths below are repository-relative. Proposed model and field identifiers refer to the corresponding records and field descriptions in the data model. Generate migration filenames with Sequelize CLI and retain its timestamp.

## Phase 1 — Setup

- [X] T001 Verify mailparser, maintained SNS validation and regional AWS client support against research.md in specs/001-email-to-outline; add only missing runtime packages/types with Yarn in `package.json` and `yarn.lock`.
- [X] T002 Define typed single-provider settings, domain, topic/partition, object prefixes, regional credentials, relay attestation and separate internal image origin/network settings in `server/env.ts`. Document complete SES and Mailgun configurations in `.env.sample`. Keep incomplete installations inactive.

## Phase 2 — Shared foundation

- [X] T003 Add the effective eligibility helper in `server/models/helpers/InboundEmailHelper.ts`, preference and entitlement types in `shared/types/team.ts` and `shared/types/plans.ts`, and admin update validation/presentation through teams.update. Implement data-model.md `Team.preferences.inboundEmail` using the contract’s missing-value behavior, configured service and cloud entitlement.
- [X] T004 Generate additive routing migrations under `server/migrations/` and implement/register `server/models/CollectionEmailAddress.ts` and `server/models/ThreadReplyAddress.ts`. Implement data-model.md `CollectionEmailAddress.id`, data-model.md `CollectionEmailAddress.teamId`, data-model.md `CollectionEmailAddress.collectionId`, data-model.md `CollectionEmailAddress.enabledById`, data-model.md `CollectionEmailAddress.baseLocalPart`, data-model.md `CollectionEmailAddress.domain`, data-model.md `CollectionEmailAddress.createdAt`, data-model.md `CollectionEmailAddress.retiredAt`, data-model.md `CollectionEmailAddress.lastDeliveryAt` and data-model.md `ThreadReplyAddress.id`, data-model.md `ThreadReplyAddress.teamId`, data-model.md `ThreadReplyAddress.rootCommentId`, data-model.md `ThreadReplyAddress.token`, data-model.md `ThreadReplyAddress.createdAt`, including active/base/root/token uniqueness, immutable issuance identity, collision retry and root removal.
- [X] T005 Generate receipt migration and register `server/models/InboundMessage.ts`. Implement data-model.md `InboundMessage.id`, data-model.md `InboundMessage.receivedAt`, data-model.md `InboundMessage.providerArrivalAt`, data-model.md `InboundMessage.provider`, data-model.md `InboundMessage.providerRequestId`, data-model.md `InboundMessage.teamId`, data-model.md `InboundMessage.addressId`, data-model.md `InboundMessage.threadReplyAddressId`, data-model.md `InboundMessage.envelopeRecipient`, data-model.md `InboundMessage.messageId`, data-model.md `InboundMessage.idempotencyKey`, data-model.md `InboundMessage.fromMailbox`, data-model.md `InboundMessage.senderId`, data-model.md `InboundMessage.actorId`, data-model.md `InboundMessage.subject`, data-model.md `InboundMessage.spf`, data-model.md `InboundMessage.dkim`, data-model.md `InboundMessage.dmarc`, data-model.md `InboundMessage.identityEvidence`, data-model.md `InboundMessage.storageLocator`, data-model.md `InboundMessage.attemptCount`, data-model.md `InboundMessage.leaseExpiresAt`, data-model.md `InboundMessage.nextAttemptAt`, data-model.md `InboundMessage.state`, data-model.md `InboundMessage.resultKind`, data-model.md `InboundMessage.reasonCode`, data-model.md `InboundMessage.completedAt`, data-model.md `InboundMessage.documentId`, data-model.md `InboundMessage.commentId`, data-model.md `InboundMessage.contributionId`. Include transport identity, recipient-scoped uniqueness and history/recovery indexes.
- [X] T006 Implement durable per-envelope receipt staging in `server/commands/inboundEmailReceive.ts`. Before acknowledging, persist bounded immutable bytes or approved durable reference and recoverable work. Deduplicate transport retries then canonical full recipient plus case-preserving Message-ID or namespaced original-byte digest before effects. Dispatch non-fatally after commit.
- [X] T007 [P] Implement SES subscription and delivery handling in `server/routes/inboundEmailSes.ts` per the callback contract. Verify regional partition, certificate and exact topic before confirmation via SNS. Accept scoped SES rule recipients and bounded Base64 or approved S3 objects.
- [X] T008 [P] Implement regional Mailgun stored-message and configured MinIO relay handling in `server/routes/inboundEmailMailgun.ts`. Bound form parsing, verify timestamp/token signature and fingerprint through the inclusive retry window, fetch authoritative envelope and original with origin-scoped credentials and reject credential-bearing redirects.
- [X] T009 Mount both callbacks in `server/routes/index.ts` before generic body parsing with selected-provider gating, uniform 400/403/413/503 handling and generic durable success per contracts/interfaces.md. Carry provider-controlled aligned identity or authenticated forwarding evidence separately from diagnostic verdicts.
- [X] T010 Implement collection/reply routing and exact case-insensitive single active From-account lookup in `server/commands/inboundEmailResolve.ts`. Bind evidence to the outer mailbox, full configured recipient and workspace. Support trusted group/Exchange forwarding despite missing checks. Classify ambiguous identity, retired addresses, unavailable teams and unknown senders without disclosure.
- [X] T011 Implement versioned receipt-ID dispatch in `server/queues/tasks/ProcessInboundEmailTask.ts` and due/expired-lease reconciliation through `server/services/cron.ts`. Claim conditionally, lock before effects, make terminal redelivery inert and schedule three increasing-delay retries after initial transient failure. Provide separate collection and thread dispatch points for the story handlers.

## Phase 3 — US1 · Forward a notice into a collection (P1, MVP)

**Goal and independent check.** Use an enabled collection fixture and forward a formatted notice with images and a PDF from a phone as creator and guest. Verify one top-level published page, visible sender and authorized mobile original, then check confirmation and revoke access to every asset URL.

- [X] T012 [P] [US1] Add publication and delegated filing scenarios in `server/commands/inboundEmailFile.test.ts`, including concurrent redelivery, owner revocation, empty subject, attachment-only mail, file limit boundaries and confirmation suppression after access loss.
- [X] T013 [P] [US1] Cover reader access, mobile preview, byte-exact download, ranges, alternate attachment paths and access changes after move/log expiry in `server/routes/api/emailContributions/emailContributions.test.ts`.
- [X] T014 [US1] Generate contribution, asset and outbox migrations and register `server/models/EmailContribution.ts`, `server/models/EmailContributionAsset.ts` and `server/models/EmailConfirmation.ts`. Implement data-model.md `EmailContribution.receiptIdentity`, data-model.md `EmailContribution.teamId`, data-model.md `EmailContribution.collectionId`, data-model.md `EmailContribution.addressId`, data-model.md `EmailContribution.documentId`, data-model.md `EmailContribution.kind`, data-model.md `EmailContribution.senderId`, data-model.md `EmailContribution.actorId`, data-model.md `EmailContribution.deliveryTimestamp`, data-model.md `EmailContribution.subject`, data-model.md `EmailContribution.sectionAnchor`, data-model.md `EmailContribution.originalAssetId`, data-model.md `ContributionAsset.contributionId`, data-model.md `ContributionAsset.documentId`, data-model.md `ContributionAsset.role`, data-model.md `ContributionAsset.filename`, data-model.md `ContributionAsset.mediaType`, data-model.md `ContributionAsset.byteCount`, data-model.md `ContributionAsset.storageKey`, data-model.md `ContributionAsset.attachmentId`, data-model.md `ContributionAsset.contentId` and data-model.md `ConfirmationIntent.receiptIdentity`, data-model.md `ConfirmationIntent.documentId`, data-model.md `ConfirmationIntent.contributionId`, data-model.md `ConfirmationIntent.senderId`, data-model.md `ConfirmationIntent.omittedFileNames`, data-model.md `ConfirmationIntent.precedingParagraph`, data-model.md `ConfirmationIntent.state`. Keep per-contribution assets independent of history retention and purge on permanent document deletion.
- [X] T015 [US1] Convert bounded streaming MIME in `server/converters/InboundEmailConverter.ts` with part-count, decoded per-file and aggregate limits. Stage exact original privately, reuse HTML import and plain-text paragraph handling, map CID images, copy permitted linked images with bounded DNS/redirect-aware fetches and safe link fallback. Keep ordered file blocks and omitted filenames.
- [X] T016 [US1] Wire the collection handler in `server/queues/tasks/ProcessInboundEmailTask.ts` to `server/commands/inboundEmailFile.ts`. Lock receipt and active generation, recheck eligibility, sender read and current filing authority, select creator or enabling actor, and publish via documentCreator with canonical UUID and unchanged subject prefixes. Commit page, assets, provenance, ordinary event, outcome and unique confirmation intent atomically.
- [X] T017 [US1] Implement authenticated emailContributions.original preview/download in `server/routes/api/emailContributions/emailContributions.ts` and register route/schema. Enforce current document read on every byte path including `server/routes/api/attachments/attachments.ts` and `server/storage/files/LocalStorage.ts`. Use uniform missing responses, safe filenames, inert responsive preview without remote loads, private no-store/nosniff streaming and stable local media URLs.
- [X] T018 [US1] Process claimed outbox entries with `server/queues/tasks/EmailConfirmationTask.ts` and `server/emails/templates/EmailFilingConfirmation.tsx`. Reauthorize current account and page immediately before send, include only permitted title/link, omissions and eligible append excerpt. Use stable Message-ID, retry definite non-submission and reconcile ambiguous SMTP handoff before replay. Clear settled excerpts.
- [X] T019 [US1] Present contribution source, sender, actor and original action via `server/presenters/document.ts` and `app/scenes/Document/components/EmailContribution.tsx`. Integrate with the page header, revision history and activity renderers and ordinary live events so delegated filing identifies the actual sender.

## Phase 4 — US2 · Manage a collection address (P1)

**Goal and independent check.** Enable, copy, rotate and disable an address as manager. Compare the reader menu and Overview, attempt a stale rotation and deliver to the retired generation.

- [X] T020 [P] [US2] Exercise the four info/enable/regenerate/disable RPC contracts, slug input, authorization, idempotent enable/disable and competing rotations in `server/routes/api/collectionEmails/collectionEmails.test.ts`.
- [X] T021 [P] [US2] Cover manager, reader and guest controls, shared address refresh and accessible copy feedback in `app/scenes/Collection/components/EmailToCollection.test.tsx`.
- [X] T022 [US2] Implement validated, rate-limited collectionEmails RPCs in `server/routes/api/collectionEmails/collectionEmails.ts` with collection policy and presenter. Serialize on canonical collection, preserve owner on rotation, enforce expectedAddress conflicts, retire immediately and audit create/rotate/remove without routable mailbox.
- [X] T023 [US2] Share gated info/mutations through `app/stores/CollectionEmailsStore.ts`, wire `app/menus/CollectionMenu.tsx` and `app/scenes/Collection/index.tsx` to copy and display the Overview footer. Add manager dialog in `app/scenes/Collection/components/EmailToCollection.tsx` explaining sender/owner rights, with keyboard/mobile actions and stale conflict refetch.
- [X] T024 [US2] Wire the admin Email to Outline switch into the existing Features settings in `app/scenes/Settings/Application.tsx`. Consume effective server availability, preserve address generations on toggle and refresh reader/manager state.

## Phase 5 — US3 · Answer a comment in a mail client (P1)

**Goal and independent check.** Reply from a phone and forward a notification to a second account. Verify shared addressing, current commenter rights, stripped text, conditional reopening and one ordinary subscriber notification.

- [X] T025 [P] [US3] Cover root-shared Reply-To, unchanged threading headers, individual/group mentions and send-time disablement in `server/emails/templates/NotificationEmails.test.ts`.
- [X] T026 [P] [US3] Cover forwarded author identity, current permissions, signature-only/quoted-only mail, resolved/deleted roots and duplicate delivery in `server/commands/inboundEmailReply.test.ts`.
- [X] T027 [US3] Atomically resolve/create the eligible root address at send time for `server/emails/templates/CommentCreatedEmail.tsx`, `server/emails/templates/CommentMentionedEmail.tsx` and `server/emails/templates/GroupCommentMentionedEmail.tsx`. Preserve Message-ID, References, subscriber selection and document-only mentions.
- [X] T028 [US3] Wire thread dispatch to `server/commands/inboundEmailReply.ts`. Strip signatures/history, lock current root, recheck workspace, sender, document and comment policy, then reopen only for accepted text. Use Comment.createWithCtx with canonical IDs and atomically commit outcome with ordinary comment event and subscriber processing.
- [X] T029 [US3] Present matched reply author and email source via `server/presenters/comment.ts` and the existing comment/activity UI, preserving ordinary live thread updates.

## Phase 6 — US4 · Add a notice to a running log (P2)

**Goal and independent check.** Send to URL ID and full slug of a visible cross-collection read-only log during editing. Verify both dated sections, edits, original links and confirmation excerpts. Compare missing and inaccessible target fallbacks.

- [X] T030 [P] [US4] Exercise suffix resolution, delegated rights, indistinguishable fallback, excerpts and concurrent appends/editor initialization in `server/commands/inboundEmailAppend.test.ts`. Reload and decode persisted Y.js state.
- [X] T031 [P] [US4] Exercise distinct section anchors and original actions for repeated subjects in `app/scenes/Document/components/EmailContribution.test.tsx`.
- [X] T032 [US4] Resolve plus-suffix in `server/commands/inboundEmailAppend.ts` from the collection filing handler. Require current receiving access and active same-team destination visibility, allow email-only read-only append, and recheck enabling authority. Use the ordinary new-page path for missing, foreign, archived, deleted or invisible targets without retaining target details. Disabled/unknown routes drop.
- [X] T033 [US4] Integrate append with `server/commands/documentUpdater.ts`. Lock NO_KEY_UPDATE of Document before reading/rechecking content and state, derive preceding paragraph and stable date/subject heading under lock, append converted nodes/files, normalize withTrailingNode and merge via DocumentHelper.applyToState. Commit provenance, assets, excerpt intent, receipt and revision together, then broadcast ordinary live update.
- [X] T034 [US4] Bind each appended heading to its sender and original action in `app/scenes/Document/components/EmailContribution.tsx`; verify the confirmation template consumes only the committed section’s preceding paragraph when still authorized.

## Phase 7 — US5 · Connect a provider and diagnose delivery (P2)

**Goal and independent check.** Time each provider walkthrough from provisioned prerequisites to first page. Deliver recognized and unknown mail, compare manager/viewer history and verify redaction after destination access loss.

- [X] T035 [P] [US5] Cover both provider callback contracts including subscription handshake, inline/storage limits, regional reads, trusted relay, credential scoping, 24-hour retry boundary, durable acknowledgment and restart in `server/routes/inboundEmail.test.ts`.
- [X] T036 [P] [US5] Extend `server/routes/api/collectionEmails/collectionEmails.test.ts` with manager-only recent RPC, 30-day cutoff, stable pagination, unavailable checks, retired generations and current-link redaction.
- [X] T037 [US5] Add validated collectionEmails.recent and history presenter in `server/routes/api/collectionEmails/collectionEmails.ts`. Page recognized collection deliveries across generations, newest first by time/ID, returning diagnostic outcomes and only currently readable destination details.
- [X] T038 [US5] Add paginated Recent messages in `app/scenes/Collection/components/EmailToCollection.tsx` using manager-only data from `app/stores/CollectionEmailsStore.ts`. Render time, sender, subject, distinct outcomes, available checks and authorized links at mobile width.
- [X] T039 [US5] Schedule retention in `server/queues/tasks/InboundEmailRetentionTask.ts` and `server/services/cron.ts`. Purge expired diagnostics, duplicate/drop/reply staging and abandoned uploads while retaining compact redrive tombstones, contribution identities and page-owned originals.
- [X] T040 [US5] Publish self-host walkthroughs in existing `README.md` covering MX, HTTPS, verified domain, scoped provider permissions, settings and first filing for SES inline/S3 and Mailgun US/EU or configured relay/MinIO. Explain trusted forwarding setup, missing mail checks and manager diagnosis.
- [X] T041 [US5] Instrument receipt, processing and terminal transitions in `server/commands/inboundEmailReceive.ts` and `server/queues/tasks/ProcessInboundEmailTask.ts`. Correlate provider request and Message-ID without content or secrets. Measure deduplicated received/filed/dropped/failed, drop reasons, arrival-to-publish latency and the workspace adoption and reply-source denominators defined in plan.md.

## Phase 8 — Polish and release validation

- [ ] T042 Run the focused Vitest suites, typecheck, lint and phone-only acceptance flows in `specs/001-email-to-outline/quickstart.md`. Check revocation, concurrent delivery/append, worker recovery and uncertain confirmation handoffs against the contracts.
- [ ] T043 Validate both real provider walkthroughs and record times against the ten-minute target in `specs/001-email-to-outline/quickstart.md`. Follow the rollout checkpoints in `specs/001-email-to-outline/plan.md`: migrate and deploy compatible workers before ingress, verify gate rollback and draining, then evaluate latency, failure and time-windowed adoption/reply targets.

The local results and outstanding external prerequisites for T042 and T043 are recorded in [the quickstart validation record](quickstart.md#validation-record-for-24-december-2026).

## Dependencies and parallel examples

Setup → Foundation → US1, US2 and US3. US4 extends US1 filing, storage and confirmation. US5 uses US1 results and US2 management. Final release validation joins all five stories. Within a story, write its focused tests before implementation and verify they detect the missing behavior. Run parallel examples only after their prerequisites.

| Story | Independent work |
| --- | --- |
| US1 | T012 and T013 cover distinct command and access surfaces. |
| US2 | T020 and T021 exercise RPCs and accessible controls separately. |
| US3 | T025 and T026 exercise outgoing and incoming mail independently. Sequence worker registration with US1 if both touch the dispatch table. |
| US4 | T030 and T031 cover transaction behavior and presentation independently. |
| US5 | T035 and T036 cover provider ingress and authenticated history separately. |

## Implementation strategy

Demonstrate US1 first using a seeded active generation. Add US2 for self-service address management and US3 for mobile replies. Deliver US4 and US5 against their independent checks before broad release. Keep provider ingress gated until its workers and storage migrations are available.
