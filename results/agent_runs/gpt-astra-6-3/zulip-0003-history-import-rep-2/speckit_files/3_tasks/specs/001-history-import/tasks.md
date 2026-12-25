# Tasks: History Import

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contract](contracts/history-import.md) and [validation guide](quickstart.md).

Paths are repository-relative. [P] indicates independent work within the batches below. Model citations use the prose field names in data-model.md, with spaces represented by underscores. Audit and delivery refer to the model's combined audit and delivery section. Include migrations with each persistent model change and contract documentation with each API change.

## Phase 1: Setup (Shared Infrastructure)

Prepare isolated fixtures and preserve existing importer behavior.

- [ ] T001 [P] Build disposable two-realm fixtures with owners, delegated managers, outsiders and interleaved pilot history in `zerver/tests/history_import_fixtures.py` following quickstart.md.
- [ ] T002 [P] Extract iterable parsing and topic helpers without behavior changes from `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py` and `zerver/data_import/microsoft_teams.py` into `zerver/data_import/history_adapters.py` and run the existing importer suites.

## Phase 2: Foundational (Blocking Prerequisites)

Complete before story integration. Keep execution disabled until release verification.

- [ ] T003 [P] Define Cloud partner and general UTC dates, Server 13.0 opt-in and 13.1 default, key reference, storage limits and outbound rules in `zproject/default_settings.py` per FR-001 and research.md.
- [ ] T004 [P] Add owner-controlled group, Administrators backfill and new-realm default in `zerver/models/realms.py` and `zerver/migrations/` per data-model.md `Realm.can_import_history_group`.
- [ ] T005 Create job, slot and access models in `zerver/models/history_import.py`, export in `zerver/models/__init__.py` and migrate indexes, uniqueness and slot seeds in `zerver/migrations/` per data-model.md `HistoryImport.realm`, data-model.md `HistoryImport.creator`, data-model.md `HistoryImport.source`, data-model.md `HistoryImport.state`, data-model.md `HistoryImport.revision`, data-model.md `HistoryImport.created`, data-model.md `HistoryImport.updated`, data-model.md `HistoryImport.scheduled`, data-model.md `HistoryImport.start`, data-model.md `HistoryImport.end`, data-model.md `HistoryImport.phase`, data-model.md `HistoryImport.counters`, data-model.md `HistoryImport.warning_codes`, data-model.md `HistoryImport.failure_reason`, data-model.md `HistoryImport.checkpoint`, data-model.md `HistoryImport.lease_generation`, data-model.md `HistoryImport.lease_expiry`, data-model.md `ArchiveAccess.job`, data-model.md `ArchiveAccess.private_upload_reference`, data-model.md `ArchiveAccess.encrypted_URL`, data-model.md `ArchiveAccess.encrypted_source_credentials`, data-model.md `ArchiveAccess.key_version`, data-model.md `ArchiveAccess.archive_identity`.
- [ ] T006 Centralize rollout, current nested membership, owner bypass, creator restrictions, realm validation, revision locks and transition guards in `zerver/actions/history_import.py` per contracts/history-import.md.
- [ ] T007 Persist transactional RealmAuditLog events, durations, warning aggregates and replay-safe bot outbox in `zerver/models/history_import.py` and `zerver/actions/history_import.py` for all FR-023 transitions per data-model.md `Audit.actor`, data-model.md `Audit.job_ID`, data-model.md `Audit.time`, data-model.md `Audit.counts`, data-model.md `Audit.phase_durations`, data-model.md `Audit.warning_aggregates`, data-model.md `Delivery.job`, data-model.md `Delivery.revision`, data-model.md `Delivery.event`, data-model.md `Delivery.recipient`, data-model.md `Delivery.part`, data-model.md `Delivery.bot_message_ID`.
- [ ] T008 [P] Implement job/realm-bound authenticated encryption, diagnostic redaction, atomic terminal access deletion and queued private object/scratch cleanup with orphan sweeps in `zerver/lib/history_import_storage.py` and `zerver/actions/history_import.py`.
- [ ] T009 [P] Implement HTTPS destination checks on resolution, connection and every redirect, explicit private exceptions, authorization stripping and origin-specific Slack/Graph credentials in `zerver/lib/history_import_fetch.py`.
- [ ] T010 Register authenticated CSRF-protected routes in `zproject/urls.py` and shared realm lookup, safe serializers and contract error envelopes in `zerver/views/history_import.py`. Document each increment in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/` via `tools/create-api-changelog`.

## Phase 3: User Story 1 - Review a migration before making changes (P1, MVP)

**Goal** Let authorized leads inspect and narrow scope. **Independent test** Preview all sources without account or conversation writes. Verify 60 Mattermost channels yield 41 named matches and 19 creations, then 18 after one exclusion. Inspect linked Slack byte logs.


### Tests

- [ ] T011 [P] [US1] Cover settings, registration, list, create, detail, review, exclusions and tusd contracts in `zerver/tests/test_history_import.py`, including rollout boundaries, revocation, cross-realm claims, errors and credential combinations.
- [ ] T012 [P] [US1] Exercise ZIP64 ranges, metadata budgets, index validation, unsafe paths, redirects, changed validators, all FR-013 mappings, ambiguous identities and shared files in `zerver/tests/test_history_preview.py`.
- [ ] T013 [P] [US1] Cover table permissions, source forms, polling, exclusion refresh and risk banners in `web/tests/settings_history_import.test.cjs`.

### Implementation

- [ ] T014 [US1] Persist immutable reviews and indexed scoped staging in `zerver/models/history_import.py` and `zerver/data_import/history_staging.py` per data-model.md `Review.version`, data-model.md `Review.object_identity`, data-model.md `Review.exclusion_set`, data-model.md `Review.totals`, data-model.md `Review.date_bounds`, data-model.md `Review.warnings`, data-model.md `Review.digest`, data-model.md `PersonMap.source_ID`, data-model.md `PersonMap.normalized_real_email`, data-model.md `PersonMap.target_ID`, data-model.md `PersonMap.mapped_role`, data-model.md `PersonMap.effective_role`, data-model.md `PersonMap.inactive_flag`, data-model.md `PersonMap.conflict`, data-model.md `ChannelMap.source_ID`, data-model.md `ChannelMap.name`, data-model.md `ChannelMap.privacy`, data-model.md `ChannelMap.destination_ID`, data-model.md `ChannelMap.existing_access_settings`, data-model.md `ChannelMap.current_source_member_keys`, data-model.md `ChannelMap.excluded_flag`, data-model.md `ChannelMap.statistics`, data-model.md `Conversation.channel`, data-model.md `Conversation.topic`, data-model.md `Conversation.mapped_DM_participants`.
- [ ] T015 [P] [US1] Wire owner-only permission updates, registration and change events in `zerver/views/realm.py`, `zerver/lib/events.py` and `web/src/group_permission_settings.ts`.
- [ ] T016 [P] [US1] Issue authenticated one-use realm/uploader handles in `zerver/views/tusd.py` and consume with size recheck in `zerver/views/history_import.py`. Validate FR-004 inputs, create job and queue preview after commit.
- [ ] T017 [P] [US1] Implement local scans and conditional bounded ZIP directory and metadata reads in `zerver/data_import/history_archive.py` per research.md, rejecting full responses before body reads and retaining no linked copy.
- [ ] T018 [P] [US1] Generate and validate optional history-index.json v1 per contract in `zerver/management/commands/build_history_index.py` and `zerver/data_import/history_index.py` using streaming adapters.
- [ ] T019 [US1] Resolve paginated Slack users.list, Teams manifests and bounded Mattermost prefixes or require indexing/upload in `zerver/data_import/history_preview.py`. Match delivery emails and channel names, project roles, inactivity, owner survival and audience changes.
- [ ] T020 [US1] Compute scoped daily-size estimates, date bounds, distinct files and merge pairs in `zerver/data_import/history_preview.py`. Retain people and independent DMs and digest material scope.
- [ ] T021 [US1] Queue revision-safe preview and exclusion recomputation in `zerver/worker/history_import.py`, return actionable editable errors and deliver creator readiness DMs through the outbox.
- [ ] T022 [US1] Implement newest-first list, permitted actions, detail, paged people/channels and pre-submit exclusion PATCH in `zerver/views/history_import.py`, invalidating stale readiness immediately.
- [ ] T023 [US1] Register Import history beside exports in `web/src/settings.ts` and build Start import, source forms, table, visible-job polling, review paging, risk banners and exclusions in `web/src/settings_history_import.ts` and `web/templates/settings/history_import.hbs`.

## Phase 4: User Story 2 - Authorize a scheduled cutover (P1)

**Goal** Bind a single owner decision to a reviewed scope. **Independent test** Seed a ready review, race two owners on mobile and desktop and observe one due claim with browsers closed using a stub executor. Verify renewal preserves approval and cancellation prevents start.


### Tests

- [ ] T024 [P] [US2] Test submit, approve, decline, cancel, schedule and link PATCH contracts, stale versions, disabled gates, owner auto-approval and manager isolation in `zerver/tests/test_history_decisions.py`.
- [ ] T025 [P] [US2] Race three realms, same-realm jobs, late decisions, lost leases and changed scope under a frozen clock in `zerver/tests/test_history_dispatch.py`.
- [ ] T026 [P] [US2] Exercise authenticated deep links, read-only GET, time zones and explicit decisions in `web/tests/settings_history_import.test.cjs`.

### Implementation

- [ ] T027 [US2] Persist superseded decisions in `zerver/models/history_import.py` per data-model.md `Decision.version`, data-model.md `Decision.actor`, data-model.md `Decision.outcome`, data-model.md `Decision.automatic_flag`, data-model.md `Decision.time`.
- [ ] T028 [US2] Implement locked conflict-free submission, automatic dual audit, owner decisions and pre-start cancellation in `zerver/actions/history_import.py` and `zerver/views/history_import.py`. DM every owner scope, risks and review link on delegated submission.
- [ ] T029 [US2] Implement immediate or UTC scheduling, rescheduling and verified same-object link swap before start in `zerver/views/history_import.py`, checking revision again after network verification.
- [ ] T030 [P] [US2] Implement periodic due and abandoned-job scans in `zerver/management/commands/dispatch_history_imports.py`, recheck gates and drift, claim job and free slot atomically, enqueue after commit and recover leases without repeating start.
- [ ] T031 [P] [US2] Wire authenticated #organization/import-history/{id}, zoned schedule, Update link, decision banners and permitted controls in `web/src/hashchange.ts`, `web/src/settings_history_import.ts` and responsive `web/styles/settings.css`.
- [ ] T032 [US2] Heartbeat and fence writes by generation in `zerver/worker/history_import.py`, release capacity on exit, fail expired access with resubmission guidance and supersede drifted reviews before writes.

## Phase 5: User Story 3 - Find old conversations alongside new ones (P1)

**Goal** Merge silently into a live pilot. **Independent test** Run a seeded approved file-free export, send concurrently and restart after 5,000 writes. Compare exact counts, search, recents, equal-time pages, private access and unread state as participants and outsiders.


### Tests

- [ ] T033 [P] [US3] Test sent-time fetch contract, hidden anchors, bidirectional search/topic/DM paging and legacy ID defaults in `zerver/tests/test_history_order.py`.
- [ ] T034 [P] [US3] Exercise all sources, exclusion effects, last-owner protection, account recovery, concurrent changes, interruption and silent replay in `zerver/tests/test_history_merge.py`.
- [ ] T035 [P] [US3] Test precise tie breaks, range refresh, binary search, summaries and separate unread/event cursors in `web/tests/message_list_data.test.cjs`.

### Implementation

- [ ] T036 [US3] Add receipts for every prerequisite and batch write in `zerver/models/history_import.py` with stable path/offset fallback and independent runs per data-model.md `WriteReceipt.job`, data-model.md `WriteReceipt.kind`, data-model.md `WriteReceipt.source_key`, data-model.md `WriteReceipt.destination_ID`.
- [ ] T037 [P] [US3] Implement disk admission, conditional full fetch, path, duplicate, symlink and expansion checks in `zerver/data_import/history_archive.py`. Track bytes and rebuild lost scratch from verified input.
- [ ] T038 [P] [US3] Add concurrent realm/recipient sent-time indexes in `zerver/migrations/` and opt-in order_by=sent_time with precise keys and access-filtered anchors in `zerver/lib/narrow.py` and `zerver/views/message_fetch.py`. Verify plans with EXPLAIN.
- [ ] T039 [US3] Stage included records before mutation in `zerver/data_import/history_conversion.py`, count conversion progress, compare actual scope with index and review, apply FR-015 thread and fallback topics and canonical DM sets.
- [ ] T040 [US3] Apply locked account mappings in `zerver/actions/history_merge.py`, preserving matched profiles, creating source profiles with unusable passwords and no invitations, promoting before deactivation and protecting active ownership.
- [ ] T041 [US3] Merge channels without changing settings or removing subscriptions, create missing channels with source metadata, add current members and resolve exact DM recipients in `zerver/actions/history_merge.py`.
- [ ] T042 [US3] Write time/source-key ordered batches of 5,000 plus remainder in `zerver/actions/history_messages.py` with rendered content, authors, timestamps, eligible read rows, used emoji with existing names preferred, reactions, pins and stars. Suppress FR-017 side effects and preserve indexing.
- [ ] T043 [US3] Integrate worker stages in `zerver/worker/history_import.py`, revalidate under lock, commit receipts, counts and checkpoints atomically, skip committed work, stop incompatible drift and publish access-filtered cache/range invalidations even on partial failure.
- [ ] T044 [US3] Request chronological pages and merge by precise time and ID in `web/src/message_fetch.ts` and `web/src/message_list_data.ts`, keeping ID cursors independent.
- [ ] T045 [US3] Refresh affected ranges and recent summaries on invalidations in `web/src/server_events_dispatch.js`, `web/src/pm_conversations.ts` and `web/src/stream_topic_history.ts`. Show phase counts, unknown totals and partial failures in `web/src/settings_history_import.ts`.

## Phase 6: User Story 4 - Verify files and reconcile results (P2)

**Goal** Preserve accessible files and account for failures. **Independent test** Disconnect source storage after a mixed-success run. Verify sender ownership, outsider denial, fallback URL, matching itemized DMs and one explicitly confirmed announcement.


### Tests

- [ ] T046 [P] [US4] Cover failure paging, completion recipients, duplicate delivery, announcement permissions and revision contract in `zerver/tests/test_history_results.py`.
- [ ] T047 [P] [US4] Test private provider and customer downloads, redirects, transient and permanent failures, concurrency, replay and access separation in `zerver/tests/test_history_files.py`.

### Implementation

- [ ] T048 [US4] Persist transfer outcomes and frozen actual totals with failed row references in `zerver/models/history_import.py` per data-model.md `FileResult.sender`, data-model.md `FileResult.source_file_key`, data-model.md `FileResult.attempt_count`, data-model.md `FileResult.sanitized_location`, data-model.md `FileResult.status`, data-model.md `FileResult.destination`, data-model.md `FileResult.failure_code`.
- [ ] T049 [US4] Stage scoped deterministic private copies in `zerver/data_import/history_files.py` with eight transfers per run, 120-second attempts, 1/2/4-second backoffs and progress in `zerver/worker/history_import.py`.
- [ ] T050 [US4] Claim sender uploads with receipts and attachment associations in `zerver/actions/history_messages.py`, rewrite successful links, preserve exhausted links and share only across compatible scopes and ownership.
- [ ] T051 [US4] Reconcile FR-022 counts from receipts, deliver numbered sanitized failure parts once to creator and current owners and implement confirmed send-authorized once-only announcement in `zerver/actions/history_import.py`.
- [ ] T052 [US4] Expose safe failure pages, outcome and announce routes in `zerver/views/history_import.py` and completion banner, file counts, destination/topic and confirmation in `web/src/settings_history_import.ts` and `web/templates/settings/history_import.hbs`.

## Phase 7: Polish & Cross-Cutting Concerns

Verify the complete release before enabling live dispatch.

- [ ] T053 [P] Configure supervised queue and periodic dispatcher for both deployments in `zproject/default_settings.py` and `puppet/zulip/`. Document rollout, keys, storage, indexing, recovery and cleanup in `docs/production/history-import.md`.
- [ ] T054 [P] Implement weekly source/outcome reports in `zerver/management/commands/report_history_imports.py` covering FR-023 and quickstart.md SC-001/003/004 windows, normalized ticket baseline and unavailable denominators.
- [ ] T055 [P] Publish Import history into an existing organization in `starlight_help/src/content/docs/import-history.mdx` per `docs/documentation/helpcenter.md`. Update sibling import-from-slack.mdx, import-from-mattermost.mdx, import-from-microsoft-teams.mdx and import-from-rocketchat.mdx per FR-025.
- [ ] T056 [P] Verify endpoint, registration, event and ordering coverage in `zerver/openapi/zulip.yaml`, `api_docs/unmerged.d/` and endpoint pages under `api_docs/` with OpenAPI tests and compatibility checks.
- [ ] T057 Run `specs/001-history-import/quickstart.md` regression commands plus all new backend suites, browser walkthroughs, responsive checks, terminal cleanup and redaction checks. Review migrations, network policy, account effects and query plans.
- [ ] T058 Record isolated repeated SC-002/005 load trials and SC-006 unaided participant results per `specs/001-history-import/quickstart.md`, including native/indexed layouts, both large archives, live latency and resource usage.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US4 → Release verification.

US2 consumes a ready US1 review. US3 consumes an approved US2 claim. US4 extends the US3 writer before final delivery. Fixture-based tests can isolate these boundaries. Within each phase follow ID order, running the parallel groups below together and joining before the next task. Write failing tests first and land them with their implementation. Serialize shared schema and API documentation edits.

### Parallel opportunities

Setup pairs T001 with T002. Foundation pairs T003 with T004 and later T008 with T009. Release work T053–T056 can proceed together before T057–T058.

### Parallel example for US1

Run T011–T013 together. After T014 split permissions, upload, archive reads and index work across T015–T018.

### Parallel example for US2

Run T024–T026 together. After T029 pair the dispatcher T030 with browser controls T031.

### Parallel example for US3

Run T033–T035 together. After T036 pair archive admission T037 with chronological queries T038.

### Parallel example for US4

Run result contract tests T046 alongside transfer tests T047 using the shared fixtures.

## Implementation Strategy

Deliver T001–T023 as a preview-only MVP in an isolated environment. Demonstrate each independent test before integrating the next story. Use a stub claim consumer for US2 and file-free fixtures for US3. Keep production workers gated through US4 and release checks. After rollout use T054 at weekly, 30-day and 60-day checkpoints.
