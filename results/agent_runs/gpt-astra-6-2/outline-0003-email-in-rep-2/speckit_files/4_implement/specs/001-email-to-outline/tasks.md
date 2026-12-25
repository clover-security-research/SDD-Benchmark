---
description: "Implementation tasks for Email to Outline"
---

# Tasks for Email to Outline

Use [the specification](spec.md) for acceptance, [the plan](plan.md) for release order, and [the data model](data-model.md) for persistence constraints. Paths are repository-relative. New module names below are proposed implementation locations. Generate migration timestamps with the repository’s Sequelize CLI.

## Phase 1 — Setup

- [X] T001 Inventory available MIME, AWS, signature verification and outbound mail support in `package.json`. Use Yarn to add only missing dependencies for the choices in `specs/001-email-to-outline/research.md` and update `yarn.lock`.
- [X] T002 Define disabled-by-default configuration in `server/env.ts` and document it in `.env.sample`. Validate one provider/domain, scoped credentials, topic/partition/region and storage tuples, approved test/failover origins, relay trust, sender attestation, image hosts, resource budgets and reconcilable confirmation transport.

## Phase 2 — Shared foundation and staging capture

- [X] T003 Generate the additive inbound schema migration in `server/migrations/` with the CLI name create-inbound-email. Implement keys, relationships, uniqueness, runnable and pagination indexes, leases, tombstones and retention boundaries for the records in data-model.md. Register the corresponding Sequelize models in `server/models/index.ts` as they are added below.
- [X] T004 [P] Implement route and capture models in `server/models/CollectionEmailAddress.ts` and `server/models/InboundReceipt.ts`. Follow data-model.md for Collection email address.teamId, Collection email address.collectionId, Collection email address.enabledById, Collection email address.immutable canonical mailbox and domain, Collection email address.createdAt, Collection email address.retiredAt, Collection email address.lastReceivedAt, Inbound receipt.provider, Inbound receipt.request ID, Inbound receipt.verified provider delivery ID, Inbound receipt.normalized envelope recipient including suffix, Inbound receipt.arrival time, Inbound receipt.private staged object key or configured storage reference and Inbound receipt.receipt state.
- [X] T005 [P] Implement the logical claim and immutable provenance models in `server/models/InboundDelivery.ts` and `server/models/EmailContribution.ts`. Apply data-model.md definitions for Logical delivery.recipient, Logical delivery.identity kind and value, Logical delivery.provider, Logical delivery.receivedAt, Logical delivery.address/team/thread IDs when known, Logical delivery.From, Logical delivery.subject, Logical delivery.SPF/DKIM/DMARC, Logical delivery.senderId, Logical delivery.actorId, Logical delivery.stage, Logical delivery.outcome, Logical delivery.reason, Logical delivery.attempts, Logical delivery.nextAttemptAt, Logical delivery.result pointers, Email contribution.unique deliveryId, Email contribution.teamId, Email contribution.documentId, Email contribution.optional rootCommentId and replyId, Email contribution.senderId, Email contribution.actorId, Email contribution.mode, Email contribution.stable section anchor for append and Email contribution.original blob ID for page modes.
- [X] T006 [P] Implement effective availability in `server/models/Team.ts`, `shared/types.ts`, `server/routes/api/teams/schema.ts` and the team presenter. Apply data-model.md Workspace switch.inboundEmail preference and Workspace switch.independent server rollout/configuration gate. Expose availability separately and restrict preference updates to workspace admins.
- [X] T007 [P] Build the SES adapter in `server/inboundEmail/ses.ts` against `specs/001-email-to-outline/contracts/providers.md`. Verify signed SNS JSON and text/plain using the configured topic, partition and certificate trust, confirm through the approved regional client, and capture inline base64 or a scoped versioned S3 reference.
- [X] T008 [P] Build the Mailgun and relay adapter in `server/inboundEmail/mailgun.ts` against the provider contract. Verify timestamp/token HMAC and retry window, bind matching replays atomically, reject conflicts and resolve authoritative envelope, evidence and MIME from the regional service or authenticated relay manifest.
- [X] T009 Mount the configured HTTPS hook via `server/routes/index.ts` and `server/routes/inboundEmail.ts`. Rate-limit and bound bytes during reads, enforce per-purpose origins and credentials across redirects, redact secrets, persist each verified envelope recipient and private bytes or trusted locator before 2xx, acknowledge duplicates and distinguish invalid input from retryable capture failure.
- [X] T010 Implement claim, deduplication and recovery in `server/queues/tasks/ProcessInboundEmailTask.ts` and `server/services/cron.ts`. Schedule non-fatally after commit, recover unscheduled receipts, claim parsed identities per recipient, persist failure without usable identity, fence stale leases under lock and retry only outstanding stages after 1/5/20 minutes. Bound concurrency, drain started operations on failure and redrive outstanding post-commit effects.
- [X] T011 Implement shared mutation-time checks in `server/commands/inboundEmailAuthorize.ts`. Serialize route and team switch checks with management writes, resolve a single attested From by exact case-insensitive active workspace account lookup, independently record reported or unavailable mail checks and persist specific drop reasons. Recheck current membership and mode-specific authority inside the content transaction.

## Phase 3 — US1 Forward a notice into a collection (P1, MVP)

Goal and independent check — Seed an enabled collection and forward formatted mail from a phone. A second reader can see the attributed root page, PDF and images and open its original. The sender receives one confirmation.

- [X] T012 [P] [US1] Cover filing, delegated creation, long subjects, empty subject/body, denied access and transactional recovery using `server/commands/inboundEmailFile.test.ts`, including concurrent duplicates and ambiguous confirmation acceptance.
- [X] T013 [P] [US1] Cover private media, range requests and revoked access in `server/routes/api/emailFiles.test.ts`; cover bounded parts, failed images and HTML/plain conversion in `server/converters/InboundEmailConverter.test.ts`.
- [X] T014 [US1] Implement private staging and file ownership in `server/models/EmailFile.ts` using data-model.md Private email file.contributionId, Private email file.documentId, Private email file.kind, Private email file.random private storage key, Private email file.sanitized name, Private email file.MIME type and Private email file.byte size. Preserve original bytes, reuse staged parts on retry and cascade on permanent deletion.
- [X] T015 [US1] Implement bounded streaming MIME conversion in `server/converters/InboundEmailConverter.ts`, sharing body import with `server/converters/MimeArchiveConverter.ts`. Prefer sanitized HTML, retain tables/lists/links, escape plain text, map CID and copied images in place, keep alt text on failure and append eligible files in order. Limit aggregate bytes and part count, report oversized omissions and support attachment-only messages.
- [X] T016 [US1] Implement credential-free linked image copying in `server/inboundEmail/fetchImage.ts` and connect it to the converter. Enforce DNS and redirect checks at connection time, approved internal hosts, metadata exclusions, time/byte budgets and decoded image type per provider contract.
- [X] T017 [US1] Widen document and revision titles to TEXT via a CLI migration under `server/migrations/`; adapt `server/models/Document.ts` and `server/models/Revision.ts` for verbatim email subjects and subsequent saves of unchanged titles while preserving ordinary edit limits.
- [X] T018 [US1] Implement confirmation intents and submission in `server/models/EmailConfirmation.ts` and `server/queues/tasks/ConfirmInboundEmailTask.ts` using data-model.md Confirmation intent.unique contributionId, Confirmation intent.registered sender account ID, Confirmation intent.preceding paragraph snapshot if present, Confirmation intent.omitted filenames, Confirmation intent.submission key, Confirmation intent.status, Confirmation intent.attempt timestamps and Confirmation intent.provider acknowledgment. Reconcile uncertain submission before retry, recheck destination visibility and send allowed title/link, excerpt and omissions to the registered mailbox.
- [X] T019 [US1] Implement root filing in `server/commands/inboundEmailFile.ts` and dispatch from `server/queues/tasks/ProcessInboundEmailTask.ts`. Use documentCreator with full subject or “Untitled email”, no parent and published state. Recheck reader and creator or enabling manager, then commit page, provenance, files, normal email-source event and confirmation intent together.
- [X] T020 [US1] Mount authenticated GET /api/emailFiles/:id in `server/routes/api/emailFiles.ts`. Stream through current document policy on every request with private no-store headers, safe type/disposition and stable editor references. Apply the same boundary to export, metadata and attachment access.
- [X] T021 [US1] Expose contribution attribution and authorized original actions via `server/presenters/document.ts` and `app/scenes/Document/index.tsx`. Show “Sent by <sender> via email”, distinguish sender from filing actor in history/activity and support one-action mobile original access.

## Phase 4 — US2 Manage a collection address (P1)

Goal and independent check — Enable a route as manager, copy it as reader from the header and Overview, rotate and disable it. Only the currently active route accepts queued or new mail.

- [X] T022 [P] [US2] Exercise collectionEmails.info/enable/regenerate/disable in `server/routes/api/collectionEmails/collectionEmails.test.ts` with reader, manager and admin, slug inputs, concurrent enables/rotation and queued-mail retirement.
- [X] T023 [P] [US2] Implement the workspace admin Features switch in `app/scenes/Settings/Application.tsx` using effective availability and the team preference RPC.
- [X] T024 [US2] Implement validated collection address RPCs in `server/routes/api/collectionEmails/collectionEmails.ts` and register them with the API router. Use canonical collection UUID, reader/management policy flags, idempotent enable and a collection row lock for changes. Mint the snapshotted slug plus hyphen and ten uniformly random lowercase alphanumerics, retry collisions, atomically retire/replace and audit without tokens.
- [X] T025 [US2] Add reader copy and manager dialog actions in `app/actions/definitions/collections.tsx` and `app/hooks/useCollectionMenuAction.tsx`. In `app/scenes/Collection/components/EmailToCollection.tsx` explain sender eligibility and expose enable, copy, regenerate and disable with current state after mutations.
- [X] T026 [US2] Add “Send email to this collection” to `app/scenes/Collection/components/Overview.tsx` for eligible readers with an active route. Verify keyboard, screen reader and touch access for both entry points.

## Phase 5 — US3 Answer a comment from a phone (P1)

Goal and independent check — Reply to a notification with a signature and quoted history. Subscribers see only the new text once from the actual respondent. Exercise a forwarded notification and a resolved thread without enabling a collection address.

- [X] T027 [P] [US3] Cover stable cross-recipient reply addresses, feature disablement and existing threading headers for all comment notification variants in `server/emails/templates/NotificationEmails.test.ts`.
- [X] T028 [P] [US3] Cover plain/HTML quote stripping, forwarded mail, revoked commenting rights, unavailable roots, empty replies, reopening and duplicate deliveries in `server/commands/inboundEmailReply.test.ts`.
- [X] T029 [US3] Implement token creation and validation in `server/inboundEmail/threadRoute.ts` per data-model.md Thread routing.root comment UUID, Thread routing.workspace binding and Thread routing.versioned keyed authenticator encoded in a mailbox-safe token. Resolve the live root and respect SMTP local-part limits.
- [X] T030 [US3] Wire send-time Reply-To into `server/emails/templates/CommentCreatedEmail.tsx`, `server/emails/templates/CommentMentionedEmail.tsx` and `server/emails/templates/GroupCommentMentionedEmail.tsx` for new comments, replies and mentions. Check availability and preserve Message-ID, References, In-Reply-To and disabled behavior.
- [X] T031 [US3] Dispatch thread mail to `server/commands/inboundEmailReply.ts` from the processing task. Strip quotes/signatures, reject empty content, verify respondent read/comment policy and workspace commenting setting, reopen resolved root and create child via shared comment creation in one transaction with provenance, activity, notifications and live updates.

## Phase 6 — US4 Add a notice to a running log (P2)

Goal and independent check — Append to a readable read-only page in another collection by URL ID and full slug. Compare persisted and live content, original access and the confirmation excerpt against the page immediately before each append.

- [X] T032 [P] [US4] Exercise concurrent appends, first-editor initialization, intervening edits, fallback and excerpt visibility with independent database transactions in `server/commands/inboundEmailAppend.test.ts`. Reload and decode persisted Y.js state.
- [X] T033 [P] [US4] Expose per-section sender and one-action original links in `app/scenes/Document/components/EmailContribution.tsx` and integrate them into the document view using the stable append anchor.
- [X] T034 [US4] Dispatch plus-suffixed recipients from `server/queues/tasks/ProcessInboundEmailTask.ts` to `server/commands/inboundEmailAppend.ts`. Resolve the ID/slug as the sender, require current addressed collection and target read rights in the same team, and use the canonical document UUID. For missing, deleted, foreign or unreadable targets invoke root filing without revealing target details.
- [X] T035 [US4] In `server/commands/inboundEmailAppend.ts` take Document-scoped NO_KEY_UPDATE through save, read latest collaborative state and snapshot the immediately preceding paragraph if present. Append UTC date/subject heading, body and files, normalize with withTrailingNode and apply via DocumentHelper.applyToState. Commit section anchor, destination-owned files, provenance, event and confirmation together and disseminate using documentCollaborativeUpdater’s post-commit pattern.

## Phase 7 — US5 Connect mail and investigate delivery (P2)

Goal and independent check — Time each provider walkthrough, deliver the same mail twice and inspect Recent messages. A manager sees one filing, its result and the reason for an unknown sender. Readers cannot access the log.

- [X] T036 [P] [US5] Exercise the provider contract using signed SES and Mailgun fixtures in `server/routes/inboundEmail.test.ts`. Cover subscription confirmation, inline/stored MIME, partitions, regional and relay paths, identity evidence, replay window/conflicts, rejected origins, capture failure and duplicate acknowledgments.
- [X] T037 [P] [US5] Cover manager-only listDeliveries, pagination, exact retention boundary, retired addresses and current result visibility in `server/routes/api/collectionEmails/listDeliveries.test.ts`.
- [X] T038 [P] [US5] Publish both timed operator walkthroughs in existing `README.md` with MX, credentials, trust evidence, reconcilable transport, regional endpoints, SES base64 versus S3 receipt rules, Mailgun store/notify and private relay steps, and a first filing check.
- [X] T039 [US5] Implement listDeliveries in `server/routes/api/collectionEmails/collectionEmails.ts` with validated bounded cursor and descending time/ID, addressed-collection scope, 30-day cutoff and manager/admin policy. Present time, From, subject, checks, named outcomes and other reasons, checking current destination access before returning result metadata.
- [X] T040 [US5] Add Recent messages to `app/scenes/Collection/components/EmailToCollection.tsx` and render accessible paginated rows in `app/scenes/Collection/components/EmailDeliveryHistory.tsx` per the application contract.
- [X] T041 [US5] Schedule daily cleanup in `server/services/cron.ts` and `server/queues/tasks/PruneInboundEmailTask.ts`. Expire operational details, retired routes and abandoned staging while retaining minimal identity/confirmation tombstones, permanent provenance and page-owned files.

## Phase 8 — Polish and release qualification

- [X] T042 [P] Instrument received/filed/dropped counts by provider and bounded reason, latency, distinct valid-address failure rate and eligible-workspace adoption/reply measures in `server/logging/inboundEmail.ts` and the processing path. Correlate request and message IDs while excluding MIME, tokens and credentials.
- [ ] T043 Run the focused suites, type checks, lint, migrations and all acceptance runs in `specs/001-email-to-outline/quickstart.md`. Record provider setup times, mobile results, live collaboration, restart/uncertain handoff recovery, revocation, log expiry and rollout rollback in that document. Qualify confirmation transport before beta.
- [X] T044 Record staging, beta, append/history, freeze and GA readiness against `specs/001-email-to-outline/plan.md`, including median under 30 seconds, Failed under 1%, the day-60 enabled-address and day-90 reply adoption measures, and the data-preserving disablement procedure.

## Dependencies and parallel execution

Setup → foundation → US1, US2 and US3. Use a seeded route for US1 and a seeded delivery for US2 retirement checks. US3 uses shared receipt infrastructure independently of collection routing. US1 → US4. US2 → US5 manager UI. US5 provider qualification can start after foundation; its end-to-end check needs US1. Complete all stories before final qualification. Serialize integrations touching the same worker, router or document scene.

| Phase or story | Parallel example after prerequisites |
|---|---|
| Foundation | After T003, build models, gates and provider adapters (T004–T008) in separate files. |
| US1 | Write filing/recovery and private-file/converter checks (T012 and T013) together. |
| US2 | Write management RPC checks (T022) alongside the Features switch (T023). |
| US3 | Write notification header and inbound command checks (T027 and T028) together. |
| US4 | Cover concurrent server writes (T032) while adding section actions (T033). |
| US5 | Run provider fixture development, history contract checks and operator guide work (T036–T038) independently. |

## Implementation strategy

Demonstrate the smallest capture MVP with phases 1–3 and a seeded active address. Ship the design-partner beta with US2 so managers can provision it themselves and US3 for the independent reply workflow. Qualify the provider and confirmation paths used in each rollout before enabling traffic. Add US4 and US5 for the February increment and rerun the earlier story checkpoints before GA.

**T043 qualification status.** Local acceptance results and the outstanding live-provider and production confirmation checks are recorded in [quickstart.md](quickstart.md).
