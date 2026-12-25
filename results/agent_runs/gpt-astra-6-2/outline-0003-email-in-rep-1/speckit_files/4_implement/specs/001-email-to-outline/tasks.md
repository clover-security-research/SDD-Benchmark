---
description: "Implementation tasks for Email to Outline"
---

# Tasks: Email to Outline

Use [the specification](spec.md) for acceptance, [the plan](plan.md) and [research](research.md) for implementation decisions, and the [application](contracts/application.md) and [mail](contracts/mail.md) contracts for interfaces. Paths below are repository-relative. In field citations, the record name is the row heading in [the data model](data-model.md). For migrations, generate the named migration with Sequelize CLI and use its generated timestamp.

## Phase 1 — Setup

- [X] T001 Define and validate the selected provider, inbound domain, regional endpoints, trusted sender evidence, separate retrieval/image allowlists and private storage/receipt relay configuration in server/env.ts and .env.sample. Reuse installed clients and streaming mailparser, adding missing dependencies through package.json and yarn.lock.

## Phase 2 — Foundation

- [X] T002 [P] Add the typed default-on preference and effective availability helper in shared/types/team.ts, server/models/Team.ts and server/presenters/team.ts. Apply data-model.md → Team preference.inbound-email boolean through the existing preference setter. Combine it with cloud inboundEmail rollout or complete self-hosted configuration. Serialize preference changes against committing workers.
- [X] T003 [P] Generate the add-collection-email-addresses migration in server/migrations/ and register server/models/CollectionEmailAddress.ts. Implement the fields, active-generation and historical uniqueness rules from data-model.md → Collection address generation.ID, Collection address generation.teamId, Collection address generation.collectionId, Collection address generation.enabledById, Collection address generation.normalized domain, Collection address generation.frozen slug prefix, Collection address generation.ten-character random suffix, Collection address generation.enabledAt, Collection address generation.retiredAt, Collection address generation.lastReceivedAt. Leave existing collections unprovisioned.
- [X] T004 Generate the add-inbound-deliveries migration in server/migrations/ and register server/models/InboundDelivery.ts and server/models/DeliveryIdentity.ts. Implement data-model.md → Delivery identity.Opaque UUID, Delivery identity.unique fingerprint, Inbound delivery.Identity FK, Inbound delivery.provider and request ID, Inbound delivery.receipt time, Inbound delivery.received recipient, Inbound delivery.trusted sender mailbox, Inbound delivery.subject, Inbound delivery.nullable reported SPF/DKIM/DMARC, Inbound delivery.bounded provider envelope, Inbound delivery.private staging reference, Inbound delivery.optional team/address/root/sender/actor/document/comment/contribution FKs, Inbound delivery.processing state, Inbound delivery.attempt count, Inbound delivery.lease expiry, Inbound delivery.next attempt, Inbound delivery.result, Inbound delivery.reason and Inbound delivery.completedAt. Add the provider-event/recipient claim, replay tombstone and due-work/history indexes. Add FKs to later tables in their creating migrations.
- [X] T005 [P] Implement SES/SNS intake in server/routes/inboundEmail/ses.ts per contracts/mail.md, including signature and exact topic verification, authorized token confirmation, inline base64 and bounded S3 reads with configured region, partition, failover and prefix.
- [X] T006 [P] Implement Mailgun stored-message intake in server/routes/inboundEmail/mailgun.ts per contracts/mail.md, including the 24-hour token binding, clock skew check, authoritative regional body-mime retrieval and authenticated relay manifest for MinIO. Bind credentials to configured origins and copy expiring content to private staging.
- [X] T007 Mount both POST hooks in server/routes/index.ts and implement shared acceptance in server/commands/inboundEmailAccept.ts. Verify selected source before persistence, normalize each envelope recipient while preserving page suffix case, require provider-established evidence for the single From mailbox, retain diagnostics for forwards/groups and classify policy drops. Acknowledge only durable recoverable input or an existing claim. Return contract status codes and enqueue non-fatally after commit.
- [X] T008 Implement leased processing in server/queues/tasks/ProcessInboundEmailTask.ts and recovery scheduling in server/services/cron.ts. Claim the logical destination/Message-ID identity per data-model.md, preserving Message-ID local-part case and using stable provider fallback. Join concurrent claims, fence stale workers during finalization, sweep due rows after Redis loss, retry transient errors three times with increasing delays and clean unreferenced staging after the retry window.
- [X] T009 Implement transaction-scoped routing and policy helpers in server/commands/inboundEmailResolve.ts. Resolve active or retired collection generations and thread destinations by envelope, scope exact case-insensitive active-account matching to the derived team, and recheck eligibility, current address and sender policy under consistent locks before commit. Expose typed outcomes for drops, including unattributable operator-only deliveries.

## Phase 3 — US1 Forward a notice into a collection (P1, MVP)

**Independent test.** Seed an active address and forward a multipart notice as a creator and a reader. Compare the page, attribution, raw bytes, attachments and single receipt. Revoke access and retry copied asset URLs.

- [X] T010 [P] [US1] Cover multipart, text-only, attachment-only, missing subject, exact file limit, CID placement and unavailable/oversized omissions in server/converters/InboundEmailConverter.test.ts.
- [X] T011 [P] [US1] Exercise own and delegated filing, lost delegation, duplicate/crash recovery, ordinary activity, subscriber effects and receipt handoff in server/commands/inboundEmailFile.test.ts. Verify persisted effects after independent concurrent transactions.
- [X] T012 [P] [US1] Cover current document authorization for originals, generic file redirects, previews, thumbnails, HEAD and range reads after revocation in server/routes/api/attachments/inboundEmailAssets.test.ts.
- [X] T013 [US1] Generate the add-email-contributions migration and register server/models/EmailContribution.ts, server/models/Attachment.ts and server/models/OutboundReceipt.ts. Implement data-model.md → Email contribution.ID, Email contribution.kind, Email contribution.unique delivery identity FK, Email contribution.teamId, Email contribution.documentId, Email contribution.senderUserId, Email contribution.filingActorId, Email contribution.receivedAt, Email contribution.originalAttachmentId, Email contribution.optional stable appended heading node ID and revision reference; Email asset.contribution, Email asset.destination document, Email asset.role, Email asset.MIME type, Email asset.safe name, Email asset.byte length, Email asset.stable part identity, Email asset.private storage key; Outbound receipt.Unique identity FK, Outbound receipt.registered recipient user ID, Outbound receipt.destination and contribution IDs, Outbound receipt.result kind, Outbound receipt.omission summaries, Outbound receipt.optional preceding paragraph reference/text and Outbound receipt.durable handoff state. Enforce ownership, uniqueness, independent retention and page-purge cleanup.
- [X] T014 [US1] Stream private intact MIME and deterministic parts in server/converters/InboundEmailConverter.ts. Prefer sanitized HTML via server/converters/DocumentConverter.ts, preserve plain-text paragraphs, CID positions and trailing file blocks. Bound aggregate bytes, per-item reads and part counts. Check linked-image redirects and resolved addresses against image policy on every hop, drain outstanding reads and collect optional omissions.
- [X] T015 [US1] Protect marked attachments and derivatives in server/routes/api/attachments/attachments.ts, server/models/Attachment.ts and server/presenters/attachment.ts. Apply destination policy on every read, stream private no-store responses including ranges and original downloads, and close direct storage, signed URL and preview paths before exposing stable links.
- [X] T016 [US1] Wire filing into server/queues/tasks/ProcessInboundEmailTask.ts via server/commands/inboundEmailFile.ts and server/commands/documentCreator.ts. Publish at collection root with subject prefixes or “Untitled email”, recheck creator or enabling manager authority, and commit sender, filing actor, contribution, protected assets, normal email-source activity, idempotent event dispatch, receipt intent and terminal result atomically.
- [X] T017 [P] [US1] Deliver the receipt outbox through server/queues/tasks/InboundEmailReceiptTask.ts and server/emails/templates/InboundEmailReceipt.tsx. Reload registered recipient and page access, send canonical title/link and omissions, use stable Message-ID and idempotent relay submission or reconcile ambiguous handoffs before retry. Dispose of transient content after delivery.
- [X] T018 [P] [US1] Expose authorized contribution metadata via server/presenters/document.ts and render “Sent by <sender> via email”, mobile-accessible “View original message”, and sender-aware revision/activity details through app/scenes/Document/components/Header.tsx and the existing activity views.

## Phase 4 — US2 Answer a comment from a mail client (P1)

**Independent test.** Seed a root and send notifications to two recipients. Reply from a phone and from a forwarded notification. Verify the actual eligible sender's new words, thread state and subscriber notification.

- [X] T019 [P] [US2] Cover stable Reply-To across recipients and child notifications, unchanged threading headers and disabled-workspace sends in server/emails/templates/CommentCreatedEmail.test.ts.
- [X] T020 [P] [US2] Cover forwarded notifications, duplicate replies, resolved/deleted roots, revoked commenting, empty replies, signatures and quotes in server/commands/inboundEmailReply.test.ts.
- [X] T021 [US2] Generate the add-email-thread-destinations migration and implement atomic lazy insert-or-load in server/models/EmailThreadDestination.ts per data-model.md → Thread destination.rootCommentId, Thread destination.stable random reply token, Thread destination.lookup digest and Thread destination.recoverable encrypted token. Derive team/document from root, bind all children to it and invalidate on deletion.
- [X] T022 [P] [US2] Set eligible root Reply-To at send time in server/emails/templates/CommentCreatedEmail.tsx, server/emails/templates/CommentMentionedEmail.tsx and server/emails/templates/GroupCommentMentionedEmail.tsx including reply notifications. Preserve subscription checks, Message-ID and References.
- [X] T023 [P] [US2] Extract regular comment posting from server/routes/api/comments/comments.ts into a shared command and invoke it from server/commands/inboundEmailReply.ts. Strip quotes/signatures, lock root, recheck current document and workspace commenting policies, reopen and post atomically with ordinary email-source events and terminal result. Wire into server/queues/tasks/ProcessInboundEmailTask.ts without creating a page receipt.

## Phase 5 — US3 Manage a collection address (P1)

**Independent test.** Enable, copy, rotate and disable in desktop and mobile views as manager and reader. Deliver to old and new variants at each transition, including while a preference change is pending.

- [X] T024 [P] [US3] Exercise all lifecycle RPC contracts, stale versions, concurrent enables, canonical slug IDs, unauthorized discovery and rotation racing intake in server/routes/api/collectionEmails/collectionEmails.test.ts.
- [X] T025 [P] [US3] Add the admin Email to Outline toggle to app/scenes/Settings/Features.tsx via the existing team-update flow and register it in the settings feature surface. Hide unavailable configuration and refresh affected controls when preferences change.
- [X] T026 [US3] Implement validated info, enable, regenerate and disable RPCs under server/routes/api/collectionEmails/collectionEmails.ts and register in server/routes/api/index.ts. Enforce collection policy, canonical UUIDs, manager-only addressId, expectedAddressId conflicts and idempotence per contracts/application.md. Serialize on the collection, retry random collisions, preserve issued addresses on rename and emit transactional lifecycle audit events.
- [X] T027 [US3] Implement observable address state in app/stores/CollectionEmailsStore.ts and keyboard-accessible management dialog in app/scenes/Collection/components/EmailToCollection.tsx. Explain eligible senders/delegation, support all lifecycle actions and refresh on conflicts and live updates.
- [X] T028 [US3] Surface the management action and reader copy control in app/menus/CollectionMenu.tsx and the matching footer in app/scenes/Collection/components/Overview.tsx. Provide mobile copy feedback and suppress inactive or unauthorized addresses on all surfaces.

## Phase 6 — US4 Add a notice to a running log (P2)

**Independent test.** Address the same read-only log by short ID and full slug across collections while editing it live. Compare both sections, prior edits, original downloads and receipt excerpts. Repeat for inaccessible targets.

- [X] T029 [P] [US4] Test concurrent independent transactions, first-editor initialization, delayed editor saves, canonical IDs, delegated authority and indistinguishable fallback for foreign, missing and unreadable targets in server/commands/inboundEmailAppend.test.ts.
- [X] T030 [P] [US4] Test excerpt suppression on deleted, changed, ambiguous or inaccessible preceding paragraphs and correct per-section original selection in server/queues/tasks/InboundEmailReceiptTask.test.ts and app/scenes/Document/components/EmailContribution.test.tsx.
- [X] T031 [US4] Implement scoped plus routing in server/commands/inboundEmailResolve.ts and append in server/commands/inboundEmailAppend.ts. Recheck both read policies and delegated authority; use ordinary filing on unavailable target. Persist workspace receipt date (optional IANA team preference in shared/types/team.ts, UTC default). Lock only the canonical document with NO KEY UPDATE, reload current state, capture preceding paragraph, append one heading/body/files fragment, normalize with withTrailingNode and merge via server/models/helpers/DocumentHelper.tsx. Commit contribution, sender-attributed revision, assets, activity/live update, receipt and outcome together without changing sharing.
- [X] T032 [P] [US4] Connect the appended section's stable heading ID to its own sender and mobile original action in app/scenes/Document/components/EmailContribution.tsx and the document rendering path.
- [X] T033 [P] [US4] Extend server/queues/tasks/InboundEmailReceiptTask.ts to revalidate the captured preceding paragraph against current readable content immediately before sending the append confirmation. Use only the ordinary creation receipt on fallback.

## Phase 7 — US5 Connect mail and diagnose a delivery (P2)

**Independent test.** Follow each walkthrough on a fresh configured instance. Time first filing, replay the delivery, send from an unknown account and compare manager/reader history before and after retirement and expiry.

- [X] T034 [P] [US5] Exercise signed provider fixtures, unauthorized sources/locators, SES confirmation, inline/S3/failover, Mailgun retry boundaries, relay retrieval, durable acknowledgement and duplicate delivery in server/routes/inboundEmail/providers.test.ts.
- [X] T035 [P] [US5] Verify manager-only paginated history, all outcomes, nullable checks, retention boundary, retired variants and cross-collection metadata suppression in server/routes/api/collectionEmails/deliveries.test.ts.
- [X] T036 [P] [US5] Add separate operational SES and Mailgun walkthroughs to existing docs/SERVICES.md covering DNS, credentials, trusted identity evidence, endpoint setup, provider-specific size/retry/region behavior, relay configuration and timed first filing per specs/001-email-to-outline/quickstart.md.
- [X] T037 [US5] Implement collectionEmails.deliveries and its presenter in server/routes/api/collectionEmails/collectionEmails.ts and server/presenters/inboundDelivery.ts. Apply rolling 30-day cutoff before paging, stable descending order and current destination policy; return contract outcomes, checks and pending status, including while disabled.
- [X] T038 [P] [US5] Add Recent messages to app/scenes/Collection/components/EmailToCollection.tsx and paginated state to app/stores/CollectionEmailsStore.ts. Render time, sender, incoming subject, distinct outcomes, available checks and authorized links on mobile and desktop.
- [X] T039 [P] [US5] Implement expiry in server/queues/tasks/ExpireInboundEmailTask.ts and register in server/services/cron.ts. Purge expired diagnostics and unused staging while preserving replay tombstones, outstanding work and contributions/assets.

## Phase 8 — Polish and release validation

- [X] T040 Instrument server/queues/tasks/ProcessInboundEmailTask.ts and the existing event pipeline with deduplicated provider outcomes, drop reasons, receipt-to-publication time and source-tagged adoption/reply metrics per plan.md. Correlate restricted logs by provider request, message and internal identity without bodies, secrets or sender/subject metric labels.
- [ ] T041 Run targeted Vitest suites, yarn tsc and the scenarios in specs/001-email-to-outline/quickstart.md. Record both setup times, median latency and distinct failure ratio against SC-002/004/005. Check mobile flows, queue/storage recovery, revocation and feature pause with work pending; verify SC-001/003 denominators and observation windows before rollout.

## Dependencies and parallel execution

Setup → foundation → US1, US2 and US3. US4 requires US1 filing, conversion, asset protection and receipts. US5 history UI requires US3 management; validate its full outcome set after US4. Polish follows all stories. Seed addresses directly for US1 and US4 acceptance and seed deliveries for US3 and US5. Serialize migrations, model registration and edits to shared worker dispatch when integrating stories.

| Story | Parallel work once prerequisites are ready |
| --- | --- |
| US1 | T010–T012 cover different boundaries; after filing, T017 and T018 touch separate delivery and presentation paths. |
| US2 | T019 and T020 can start together; after T021, T022 and T023 can proceed together. |
| US3 | T024 and T025 can start together using the shared team preference contract. |
| US4 | T029 and T030 can start together; after T031, T032 and T033 use distinct files. |
| US5 | T034–T036 can start together; after T037, history rendering and retention can proceed together. |

## Implementation strategy

Validate the foundation and US1 with a provisioned collection as the staging MVP. Run the independent US2 and US3 checks before enabling design partners. Add cross-collection appends and manager history incrementally. Use the plan's release gates and quickstart before general availability.
