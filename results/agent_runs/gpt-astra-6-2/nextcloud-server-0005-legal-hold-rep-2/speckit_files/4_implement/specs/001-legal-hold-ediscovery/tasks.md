---
description: "Implementation checklist for Legal Hold and eDiscovery"
---

<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Legal Hold and eDiscovery

Use [the specification](spec.md), [plan](plan.md), [research decisions](research.md), [data model](data-model.md) and [interface contracts](contracts/interfaces.md). App paths starting with `lib/`, `src/`, `templates/`, `appinfo/` or `tests/` are relative to `apps/legal_hold/` unless prefixed with `./`, which denotes the repository root. Proposed new filenames identify implementation targets. Field citations use the entity and field labels in the data model's table.

Write failing behavior tests before implementing the corresponding logic. Extend unit coverage alongside each implementation task, including affected server and bundled-app suites. Apply the contract's response codes, session and CSRF rules, stable pagination and audit requirements to every route. Register new routes, services, settings, jobs and commands in the app as each increment lands.

## Phase 1 · Setup

- [X] T001 Declare the Nextcloud 36 app in `appinfo/info.xml`, bootstrap it in `lib/AppInfo/Application.php` and add it only to shippedApps in `core/shipped.json`. Verify fresh-install disabled and explicit enablement.
- [X] T002 [P] Configure the Vue 3/TypeScript workspace entry in `./vite.config.ts`, `src/main.ts` and `templates/workspace.php` using the server build.
- [X] T003 [P] Set up app test bootstrap and reusable admin, manager, guest, disabled-account, clock and storage fixtures in `tests/bootstrap.php` and `tests/Fixtures/CaseFixture.php`.

## Phase 2 · Foundation

- [X] T004 [P] Define policy and audit behavior tests in `tests/Unit/CasePolicyTest.php` and `tests/Integration/AuditTrailTest.php`, including target-manager eligibility, invisible IDs, transaction rollback, relay replay and loss of membership.
- [X] T005 [P] Create portable schema and indexes in `lib/Migration/Version1000Date20261225000000.php` for all entities in [data-model.md](data-model.md). Enforce unique active mappings, exact case-sensitive identity with verified digest indexes, durable checkpoints, historical links and independent admin retention. Exercise migration and uniqueness on SQLite and PostgreSQL in `tests/Integration/SchemaTest.php`.
- [ ] T006 Implement the case repository and centralized authority checks in `lib/Db/CaseRepository.php` and `lib/Service/CasePolicy.php` using caller and target delegation, local membership, role, action and current case state. Reuse these checks at request and worker boundaries.
- [ ] T007 Implement transactional sequenced events, redacted subjects and idempotent admin audit relay via CriticalActionPerformedEvent in `lib/Service/AuditTrail.php` and `lib/BackgroundJob/RelayAudit.php`. Map [data-model.md](data-model.md): Case log and admin audit.Monotonic case sequence, Case log and admin audit.timestamp, Case log and admin audit.actor or job, Case log and admin audit.case ID, Case log and admin audit.subject, Case log and admin audit.action, Case log and admin audit.outcome.
  - Replay validation failed on SQLite and PostgreSQL. After a recipient appended an audit event, a simulated loss of acknowledgement rolled back the relay checkpoint. The retry emitted the same event ID a second time. The case log and independent database audit row remain transactional.
- [ ] T008 Implement renewable job leases, atomic checkpoints and opaque private staging with reader lifetime tracking in `lib/Db/JobLease.php` and `lib/Storage/EvidenceStore.php`. Cover competing workers, lease loss and interrupted writes in `tests/Integration/JobRecoveryTest.php`.

## Phase 3 · US1 · Open a confidential case (P1, MVP)

**Independent test.** Open two cases under separate managers. Verify guest entry only to the invited case, identical absent/invisible responses, admin visibility and owner-only team controls for non-admins.

- [ ] T009 [P] [US1] Test create/list/detail, membership, eligible handover, admin settings and authorization failures from the HTTP contract in `tests/Integration/CaseRoutesTest.php`.
- [ ] T010 [P] [US1] Exercise separate manager, guest and admin browser sessions, direct links, revocation and guest navigation in `./tests/playwright/legal-hold-cases.spec.ts`.
- [ ] T011 [US1] Implement delegated creation, scoped lists, team changes, atomic transfer and audit in `lib/Service/CaseService.php` and `lib/Controller/CaseController.php`. Map [data-model.md](data-model.md): Case.ID, Case.name, Case.matter number, Case.description, Case.owner UID, Case.default hold type, Case.opened/closed times, Case.status, Membership.case, Membership.local UID.
- [ ] T012 [US1] Register delegated section and admin-only defaults, notice template, intervals, retention and internal-recipient configuration in `appinfo/info.xml`, `lib/Settings/Admin.php` and `src/components/AdminSettings.vue`. Apply FR-028 defaults to new cases.
- [ ] T013 [US1] Wire authenticated case entry, list, case creation, details, membership and transfer controls in `appinfo/routes.php` and `src/components/CaseWorkspace.vue`. Support invited guests independently of delegated settings. Keep case data out of public shares, pickers and Files.

## Phase 4 · US2 · Preserve a custodian's files (P1)

**Independent test.** Place two holds, overwrite known bytes through an existing collaborator session, delete a subtree and empty trash. Compare each captured revision and verify that release and cleanup respect the remaining hold. Exercise silent and notified assignments with a controllable clock.

- [ ] T014 [P] [US2] Cover account lookup, placement, repeated assignment, type changes, personal notice access, acknowledgement and reminder schedules across both channels in `tests/Integration/HoldNoticeTest.php`.
- [ ] T015 [P] [US2] Exercise open streams, concurrent placement, ordinary and optimized writes, moves, DAV chunk completion, directory deletion, retention, manual purge and failed capture in `tests/Integration/PreservationTest.php`. Compare bytes and run expiry/cleanup with overlapping, released, newly held and control accounts.
- [ ] T016 [US2] Implement storage-owner fencing and historical assignment service in `lib/Storage/OwnerFence.php` and `lib/Service/AssignmentService.php`. Serialize placement/release with mutations across nodes, deduplicate active assignments and audit each transition. Map [data-model.md](data-model.md): Account fence and assignment.Persistent lock identity per storage owner, Account fence and assignment.Assignment ID, Account fence and assignment.case, Account fence and assignment.UID, Account fence and assignment.start/end, Account fence and assignment.active type, Account fence and assignment.notice text, Account fence and assignment.acknowledgement time, Account fence and assignment.next reminder.
- [ ] T017 [US2] Register a logical home-storage wrapper for all eligible owners in `lib/AppInfo/Application.php` and `lib/Storage/HoldWrapper.php`. Hold the shared fence through stream close and order owner/item locks for moves. Route optimized writes including `apps/dav/lib/Upload/ChunkingV2Plugin.php` through it. Cover the mutation paths and exclusions in research.md.
- [ ] T018 [US2] Implement pre-mutation verified staging, assignment entitlements, subtree capture before first removal, completion recording and crash reconciliation in `lib/Storage/RevisionCapture.php` and `lib/BackgroundJob/ReconcileCaptures.php`. Refuse destruction on capture failure and retain ambiguous revisions. Map [data-model.md](data-model.md): Revision.Owner, Revision.stable file ID, Revision.capture sequence/time, Revision.reason, Revision.original path/name, Revision.native size, Revision.SHA-256, Revision.private blob key, Revision.capture and mutation status.
- [ ] T019 [US2] Add optional fenced expiry checks for automatic, command, per-file and resize purges in `apps/files_versions/lib/Storage.php` and `apps/files_trashbin/lib/Trashbin.php` via `./lib/public/Files/Retention/IExpiryPolicy.php`. Preserve existing expiry for controls and recheck final release/re-placement before each nightly batch in `lib/BackgroundJob/CleanupRevisions.php`. Guard app disablement while assignments remain.
- [ ] T020 [US2] Implement generation-checked notification and email dispatch, independent delivery outcomes, personal authenticated confirmation and idempotent acknowledgement in `lib/Service/NoticeService.php`, `lib/Controller/NoticeController.php` and `lib/BackgroundJob/SendReminders.php`. Apply FR-008–011 on placement, switch, release and retry. Map [data-model.md](data-model.md): Notice/outbox.Assignment, Notice/outbox.generation, Notice/outbox.channel, Notice/outbox.initial/reminder, Notice/outbox.due time, Notice/outbox.attempt, Notice/outbox.delivery outcome, Notice/outbox.sent time.
- [ ] T021 [US2] Connect scoped local UID/name/email lookup including disabled accounts, placement, type override, release, delivery and acknowledgement status in `lib/Controller/CustodianController.php` and `src/components/Custodians.vue`. Provide custodian confirmation in `src/components/Notice.vue`; verify silent non-disclosure across Files, tags, DAV and messages.

## Phase 5 · US3 · Find and review evidence (P2)

**Independent test.** Seed file, calendar and contact matches plus one truncated source. Verify saved observations, coverage reasons, current viewer bytes and sharing after edits, entitled recovery after deletion and case-local tagging.

- [ ] T022 [P] [US3] Test provider capability discovery, disabled accounts, scoped enumeration, partial pages, resumable collection, rerun and result deletion in `tests/Integration/SearchRoutesTest.php`.
- [ ] T023 [P] [US3] Test reference encoding through HTTP, scope on preview/history/download, current and deleted bytes, removed assignments and independent tags in `tests/Integration/ItemRoutesTest.php`. Include DAV IDs containing colons and escaped UID delimiters.
- [ ] T024 [US3] Adapt the account-scoped registry and Files/Calendars/Contacts providers in `lib/Search/ProviderRegistry.php`. Translate advertised properties into typed filters/projections, require eligible home nodes or owned DAV collections on enumeration and lookup, and advertise content search only when supported.
- [ ] T025 [US3] Implement case-scoped submit/poll/rerun/delete and leased collection one custodian at a time in `lib/Controller/SearchController.php` and `lib/BackgroundJob/CollectResults.php`. Commit immutable rows with cursors, preserve available matches and report per-source truncation, outages and property errors. Map [data-model.md](data-model.md): Search/result set.Case, Search/result set.submitter, Search/result set.selected UIDs/providers, Search/result set.normalized text/date filters and property projection, Search/result set.submission/completion times, Search/result set.status, Search/result set.cursor, Search/result set.count, Search/result set.sanitized reason, Search/result set.run, Search/result set.reference, Search/result set.UID, Search/result set.provider, Search/result set.projected values.
- [ ] T026 [US3] Implement the contract's reference codec and shared scoped resolver in `lib/Service/ItemResolver.php`. Resolve independently of saved rows, verifying active assignment, provider ownership and capture entitlement before reading. Map [data-model.md](data-model.md): Reference and tag.Stable provider-qualified owner-scoped native ID.
- [ ] T027 [US3] Implement the item route, preview, versions, sharing metadata, captured history and native download in `lib/Controller/ItemController.php`; use T026 for every read, identify deletion-time fallback and audit views/downloads.
- [ ] T028 [US3] Seed standard decisions and implement case-local custom labels and assignments in `lib/Service/ReviewTags.php` and `lib/Controller/TagController.php`; preserve decisions across result deletion. Map [data-model.md](data-model.md): Reference and tag.case, Reference and tag.label, Reference and tag.reference, Reference and tag.tag.
- [ ] T029 [US3] Build property/filter selection, grouped paged results, progress, coverage, rerun/delete, viewer, download and tag interactions in `src/components/Collection.vue` and `src/components/ItemViewer.vue`. Test partial results and saved-versus-current values in `src/components/Collection.spec.ts`.

## Phase 6 · US4 · Produce and deliver a collection (P2)

**Independent test.** Produce filtered, checked and pasted selections, reconcile every native and manifest row, then update a source and reuse its reference after result deletion. Deliver through a transient failure and inspect the receipt and sanitized attempt history.

- [ ] T030 [P] [US4] Exercise all selection contracts, malformed and cross-case lines, partial coverage, duplicate and colliding paths, expiry and exact manifest reconciliation in `tests/Integration/ProductionTest.php`. Test 50,000 distinct references and rejection of 50,001 before lookup.
- [ ] T031 [P] [US4] Test authenticated probes and uploads, credential redaction, recipient checks on every subrequest, redirects, configuration changes, retry cutoff, lease loss and ambiguous receipts in `tests/Integration/DeliveryTest.php`.
- [ ] T032 [US4] Materialize exactly one authorized selection, count pasted lines before deduplication, persist coverage and audit cutoff and queue creation in `lib/Service/ProductionService.php`. Return a safe line/row error if any member fails validation. Map [data-model.md](data-model.md): Export and entries.Case, Export and entries.actor, Export and entries.selection, Export and entries.optional filter, Export and entries.source coverage, Export and entries.state, Export and entries.creation/log high-water mark, Export and entries.expiry, Export and entries.storage key, Export and entries.archive size.
- [ ] T033 [US4] Build recoverable paged manifests and streamed private ZIPs in `lib/BackgroundJob/BuildProduction.php`. Reauthorize and resolve each native, hash the staged bytes and implement exact ZIP paths, collision handling, loadfile.csv and caselog.csv from contracts/interfaces.md. Publish atomically only after reconciliation. Map [data-model.md](data-model.md): Export and entries.reference, Export and entries.resolved revision/version, Export and entries.path in ZIP, Export and entries.digest, Export and entries.size, Export and entries.dates, Export and entries.review tags.
- [ ] T034 [US4] Implement create/status/download endpoints in `lib/Controller/ExportController.php` and expired blob cleanup in `lib/BackgroundJob/ExpireExports.php`; enforce membership and timestamp at download and publication, coordinate in-flight readers and record download events.
- [ ] T035 [US4] Implement case-local destination CRUD with write-only ICredentialsManager secrets, version invalidation and audited authenticated test action in `lib/Service/DestinationService.php` and `lib/Controller/DestinationController.php`. Map [data-model.md](data-model.md): Destination.Case, Destination.display name, Destination.transport, Destination.canonical endpoint, Destination.on-prem flag, Destination.public parameters, Destination.credential-store identifier, Destination.configuration version.
- [ ] T036 [US4] Implement a restrictive per-request recipient policy in `./lib/private/Http/Client/DnsPinMiddleware.php` and `lib/Delivery/RecipientClient.php`. Enforce TLS, approved origin/base path, address resolution and pinning, admin-approved private ranges and redirect restrictions for every adapter request even with permissive instance defaults. Limit responses to 4096 bytes of redacted plain text and status.
- [ ] T037 [US4] Implement authenticated WebDAV PROPFIND/PUT and S3-compatible signed probe/upload in `lib/Delivery/WebDavTransport.php` and `lib/Delivery/S3Transport.php`. Route all traffic through T036 and reuse stable remote keys across retries.
- [ ] T038 [US4] Confirm partner workspace, API version, native ZIP ingest and completion receipts against the Relativity sandbox before enabling `lib/Delivery/RelativityTransport.php`. Use T036 for import and polling and reconcile prior receipts before repeating imports.
- [ ] T039 [US4] Implement delivery submission, leased attempts, status and capped exponential retry in `lib/Controller/DeliveryController.php` and `lib/BackgroundJob/DeliverProduction.php`. Recheck authority, open case, version, approval, expiry and 24-hour deadline before sending. Persist terminal outcomes and audit each attempt without remote bodies. Map [data-model.md](data-model.md): Delivery and attempt.Export, Delivery and attempt.destination version, Delivery and attempt.initiating UID, Delivery and attempt.deadline, Delivery and attempt.state, Delivery and attempt.next attempt, Delivery and attempt.start/end, Delivery and attempt.status code, Delivery and attempt.sanitized excerpt, Delivery and attempt.outcome, Delivery and attempt.remote receipt, Delivery and attempt.attempts.
- [ ] T040 [US4] Connect selections, partial-coverage warnings, safe validation errors, production downloads, credential entry, connection tests and delivery history in `src/components/Productions.vue` and `src/components/Destinations.vue`. Cover guest workflows and plain-text response rendering in `src/components/Destinations.spec.ts`.

## Phase 7 · US5 · Close the matter and account for the evidence (P2)

**Independent test.** Close a populated case with a shared custodian. Verify the close time, released assignments, read-only saved records, unexpired archive access and the other case's continuing hold. Explicitly delete the closed case and verify the independent admin trail.

- [ ] T041 [P] [US5] Test closure and deletion routes, queued workers racing closure, ongoing reads, shared evidence and denial of mutations/live reads in `tests/Integration/CaseLifecycleTest.php`.
- [ ] T042 [P] [US5] Reconcile every FR-029 action, worker identity and production cutoff against both trails and verify reports and aggregate-only telemetry with consent changes in `tests/Integration/AccountabilityTest.php`.
- [ ] T043 [US5] Implement authorized close and explicit closed-case deletion in `lib/Service/CaseLifecycle.php` and `lib/Controller/CaseController.php`. Lock case then affected owners in deterministic order, commit closure and releases together, invalidate pending work, preserve authorized historical reads and revoke immediately on deletion. Clean private data safely after durable independent deletion audit.
- [ ] T044 [US5] Add paginated authorized log read and read-only closed workspace, closure and explicit deletion controls in `lib/Controller/LogController.php` and `src/components/CaseWorkspace.vue`. Show saved rows, tags, logs and eligible archives through guarded routes.
- [ ] T045 [US5] Implement FR-028 admin-only CLI reports in `lib/Command/Cases.php`, `lib/Command/Custodians.php` and `lib/Command/HeldAccounts.php` and per-account preservation usage in `src/components/AdminSettings.vue`. Verify counts across overlapping holds and cleanup.
- [ ] T046 [US5] Implement the six FR-030 aggregate measures in `lib/Reporting/AggregateReport.php` and wire them to the instance telemetry publisher. Check opt-in before computing and publishing; allowlist only the specified metrics.

## Phase 8 · Polish and cross-cutting validation

- [ ] T047 [P] Run `build/autoloaderchecker.sh` after adding PHP files, build the Vue entry and run app and affected storage, DAV, versions and trash suites on SQLite and PostgreSQL via `./autotest.sh`. Verify translated, keyboard-accessible workspace and notice flows with frontend and browser suites.
- [ ] T048 [P] Run the live exercises in `specs/001-legal-hold-ediscovery/quickstart.md` on a disposable instance, including worker loss and concurrent closure, cleanup and reads. Record fixture counts, manifest hashes, denied accesses, timings and sanitized receipts against SC-001–006. Verify coordinated activation after old requests drain and ordinary behavior when disabled. Have the human contributor repeat the guest-led scenario before submission.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US3 → US4 → US5 → final validation. This is the integration order. US3 uses US2's assignment and capture entitlements. US4 reuses US3's resolver and decisions. US5's closure service can start once US2 releases work; complete its worker, archive and audit checks after US3 and US4. Test each story against its own seeded fixtures.

| Story | Parallel example once prerequisites are complete |
| --- | --- |
| US1 | T009 route tests and T010 browser scenarios |
| US2 | T014 notice scenarios and T015 storage races |
| US3 | T022 collection contracts and T023 item contracts |
| US4 | T030 ZIP reconciliation and T031 transport fixtures |
| US5 | T041 lifecycle races and T042 accountability checks |

## Implementation strategy

Deliver US1 as the access-boundary MVP, then enable preservation only after lossless capture and overlapping-hold checks pass. Add collection and review, then production and delivery, then closure and accountability. Review the cross-subsystem design with maintainers in a discussion ticket before implementation. Use the plan's review boundaries for separate changes. Validate guest-led, silent, calendar, internal delivery and Relativity return-reference flows for the January 28 design-partner beta and complete SC-001–006 before the February 18 freeze and March 25 release.
