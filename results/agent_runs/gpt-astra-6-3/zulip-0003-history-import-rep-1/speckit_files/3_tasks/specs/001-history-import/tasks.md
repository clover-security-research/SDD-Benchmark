# Tasks: History import into an existing organization

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contract](contracts/history-import.md) and [quickstart](quickstart.md).

## Format and paths

Paths start at the repository root. [P] marks independent work within a ready group. Story numbers follow spec.md. Model citations use snake_case for prose fields, AuditEvent for “Audit event” and NotificationOutbox for “Notification outbox”. File progress belongs to Checkpoint. Migration names are proposed against 0818. Use the next available sequence if the branch advances.

## Phase 1: Setup

Prepare isolated fixtures and establish the compatibility baseline.

- [ ] T001 [P] Generate synthetic linked and uploaded exports for all three providers with overlapping accounts, channels, private conversations, files and indexed and mixed layouts in `zerver/tests/fixtures/history_import/build.py`.
- [ ] T002 [P] Provision the disposable stack and record baseline new-realm importer results and live send/read timings alongside the validation commands in `specs/001-history-import/quickstart.md`.

## Phase 2: Foundational prerequisites

Complete these shared controls before beginning the stories.

- [ ] T003 [P] Define operator key, storage, authorized destination and pilot settings and implement FR-026 date/version defaults with a central eligibility predicate in `zerver/lib/history_import_access.py` in `zproject/default_settings.py`.
- [ ] T004 [P] Register the group permission and add an additive batched backfill and new-realm initialization in `zerver/migrations/0819_history_import_permission.py` and `zerver/actions/create_realm.py` in `zerver/models/realms.py`. See data-model.md — `Realm.can_import_history_group`.
- [ ] T005 Define indexed requests, private inputs and transition records, export through `zerver/models/__init__.py` and migrate in `zerver/migrations/0820_history_import.py` in `zerver/models/history_import.py`. See data-model.md — `HistoryImport.realm`, `HistoryImport.creator`, `HistoryImport.source`, `HistoryImport.workspace_key`, `HistoryImport.state`, `HistoryImport.revision`, `HistoryImport.preview_version`, `HistoryImport.due_time`, `HistoryImport.display_zone`, `HistoryImport.decision_actor`, `HistoryImport.decision_time`, `HistoryImport.created_at`, `HistoryImport.started_at`, `HistoryImport.finished_at`, `HistoryImport.phase`, `HistoryImport.counts`, `HistoryImport.safe_error_category`, `ImportInput.request`, `ImportInput.upload_key`, `ImportInput.locator`, `ImportInput.archive_identity`, `ImportInput.provider_credentials`, `ImportInput.key_version`, `AuditEvent.request`, `AuditEvent.version`, `AuditEvent.transition`, `AuditEvent.timestamp`, `AuditEvent.actor`, `AuditEvent.counts`, `AuditEvent.safe_warnings`, `NotificationOutbox.event`, `NotificationOutbox.recipient`, `NotificationOutbox.delivery_id`.
- [ ] T006 [P] Lock and validate realm, related IDs, rollout, actor, state and revision on mutation, committing transition audit and retryable deduplicated bot outbox entries atomically in `zerver/actions/history_import.py`.
- [ ] T007 [P] Bind authenticated encryption to realm and request, redact secrets and signed parameters, purge terminal staging and inputs and sweep interrupted cleanup in `zerver/management/commands/cleanup_history_imports.py` in `zerver/lib/history_import_storage.py`.
- [ ] T008 [P] Enforce HTTPS, operator-approved resolved connection addresses and redirect checks, limiting Slack and Graph credentials to their provider origins and sanitizing errors in `zerver/lib/history_import_http.py`.

## Phase 3: User Story 1 — Review a migration before committing (P1, MVP)

**Goal** — Let managers prepare and narrow a read-only preview.

**Independent test** — Preview 60 Mattermost channels against 41 matches. Exclude one match and one creation and verify 40 matches and 18 creations, no account or conversation changes and no outsider access.


### Tests

- [ ] T009 [P] [US1] Cover collection, detail, creation and exclusion contract responses, owner settings, revoked access, foreign IDs, stale revisions and the 60-channel acceptance case in `zerver/tests/test_history_import.py`.
- [ ] T010 [P] [US1] Exercise single-use uploader and realm binding, exact limit, excess byte, zero, unlimited and disabled setup in `zerver/tests/test_tusd.py`.
- [ ] T011 [P] [US1] Verify all adapters, metadata-only range logs, invalid credentials, malformed archives, repack guidance, role matrix, ambiguous email, last owner and audience warnings in `zerver/tests/test_history_import_preview.py`.

### Implementation

- [ ] T012 [US1] Persist versioned immutable snapshots and scoped mappings with uniqueness constraints and migration `zerver/migrations/0821_history_import_preview.py` in `zerver/models/history_import.py`. See data-model.md — `Preview.request`, `Preview.version`, `Preview.adapter_version`, `Preview.directory_snapshot_digest`, `Preview.review_digest`, `Preview.date_bounds`, `Preview.volume`, `Preview.file_totals`, `Preview.exclusions`, `PersonMatch.preview`, `PersonMatch.source_id`, `PersonMatch.destination_id`, `PersonMatch.proposed_creation`, `PersonMatch.normalized_key`, `PersonMatch.current_role`, `PersonMatch.proposed_role`, `PersonMatch.current_status`, `PersonMatch.proposed_status`, `ChannelMatch.preview`, `ChannelMatch.source_id`, `ChannelMatch.destination_id`, `ChannelMatch.proposed_creation`, `ChannelMatch.normalized_key`, `ChannelMatch.current_privacy`, `ChannelMatch.proposed_privacy`, `ChannelMatch.current_history_policy`, `ChannelMatch.proposed_history_policy`, `ChannelMatch.membership_deltas`, `ChannelMatch.affected_audiences`, `ChannelMatch.totals`.
- [ ] T013 [P] [US1] Wire owner-only permission updates, initial state in `zerver/lib/events.py` and live group changes to Who can import history in `web/src/settings_org.ts` in `zerver/views/realm.py`.
- [ ] T014 [P] [US1] Issue private history handles with inclusive MAX_WEB_DATA_IMPORT_SIZE_MB enforcement and consume once on authorized creation in `zerver/views/tusd.py`.
- [ ] T015 [P] [US1] Implement bounded ZIP/ZIP64 listing and metadata reads with verified partial responses, local upload scans and trusted identity checks per research.md. Add hashed manifest packaging for mixed layouts in `tools/package-history-import` in `zerver/data_import/history_archive.py`.
- [ ] T016 [US1] Define stable directory, summary and bounded payload iterators and validate exclusive input and provider credential combinations in `zerver/data_import/history_adapter.py`.
- [ ] T017 [P] [US1] Validate bot workspace, load its directory and estimate volume from calibrated daily sizes using shared Slack helpers in `zerver/data_import/history_slack.py`.
- [ ] T018 [P] [US1] Parse credential-free ordered metadata prefixes or indexed summaries and reject unsupported linked layouts with recovery instructions in `zerver/data_import/history_mattermost.py`.
- [ ] T019 [P] [US1] Validate Graph tenant access and extract people, channels, chats and indexed totals with existing Teams helpers in `zerver/data_import/history_microsoft_teams.py`.
- [ ] T020 [US1] Compute realm-local case-insensitive delivery email and channel matches, FR-013 higher roles, inactivity, active-owner guard and private or expanded audience deltas. Block unresolved identities in `zerver/lib/history_import_preview.py`.
- [ ] T021 [US1] Register background preview work, filter exclusions before deriving work, retain workspace people and independent DMs, deduplicate files, digest material scope, discard stale results and notify creator via `zerver/worker/history_import_notifications.py` in `zerver/worker/history_import_preview.py`.
- [ ] T022 [US1] Register authenticated paginated GETs, POST and exclusion PATCH in `zproject/urls.py` with contract errors, permitted actions, editable setup failures and preview refresh in `zerver/views/history_import.py`.
- [ ] T023 [US1] Register Import history beside exports and build translated Zod-backed table, all states, Start import, upload/link forms, recovery guidance, readiness banner, named impacts, estimates and exclusions in `web/templates/settings/history_import.hbs` in `web/src/settings_history_import.ts`.

## Phase 4: User Story 2 — Authorize a weekend migration (P1)

**Goal** — Bind one owner decision to reviewed work and dispatch only when due.

**Independent test** — Schedule Slack from a manager account, race mobile and desktop decisions, renew the same object and observe one due claim with a stub merge. Repeat for decline, cancellation, late approval, owner self-submit and changed bytes.


### Tests

- [ ] T024 [P] [US2] Exercise submit, decide, cancel and timing PATCH contracts, decision races, revoked authority, frozen edits, digest drift and safe GET links in `zerver/tests/test_history_import_decisions.py`.
- [ ] T025 [P] [US2] Race three due requests across workers, including same-realm contention, disabled rollout, expiry, replay, stage failure and generation fencing in `zerver/tests/test_history_import_dispatch.py`.

### Implementation

- [ ] T026 [US2] Add shared capacity slots and durable batch and transfer mappings with constraints in `zerver/migrations/0822_history_import_execution.py` in `zerver/models/history_import.py`. See data-model.md — `RunSlot.id`, `RunSlot.request`, `RunSlot.lease_expiry`, `RunSlot.generation`, `Checkpoint.request`, `Checkpoint.object_kind`, `Checkpoint.source_key`, `Checkpoint.destination_id`, `Checkpoint.committed_batch`, `Checkpoint.workspace`, `Checkpoint.conversation`, `Checkpoint.native_message_key`, `Checkpoint.attempts`, `Checkpoint.next_retry`, `Checkpoint.sanitized_location`, `Checkpoint.status`, `Checkpoint.result`, `Checkpoint.phase_totals`, `Checkpoint.elapsed_time`.
- [ ] T027 [US2] Implement FR-008–010 transitions and freeze rules, offset and IANA scheduling, same-object renewal and fresh review on changed identity. Preserve superseded decisions and notify all owners with summary links in `zerver/actions/history_import.py`.
- [ ] T028 [US2] Expose submit, decide, cancel and timing or renewal PATCH with current authority, revision and reviewed digest validation in `zerver/views/history_import.py`.
- [ ] T029 [P] [US2] Add localized zone and earliest controls, renewal, submission, decision banner and responsive authenticated Approve / Decline and cancel page in `web/templates/settings/history_import.hbs` with conflict refresh in `web/src/settings_history_import.ts`.
- [ ] T030 [P] [US2] Schedule periodic due and expired lease dispatch via `puppet/zulip/files/cron.d/history-imports`, atomically serializing realm writes and slot claims, queuing overflow and freezing edits in `zerver/management/commands/dispatch_history_imports.py`.
- [ ] T031 [US2] Register queue consumer, renew leases, reserve private capacity and stream and verify all bytes anew. Recheck enablement, authority and locked impact, release on drift for renewed consent or fail inaccessible inputs before writes in `zerver/worker/history_import.py`.

## Phase 5: User Story 3 — Find both histories together (P1)

**Goal** — Merge ordinary searchable history while preserving live traffic and access.

**Independent test** — For each provider post live messages during import, disconnect the source, find a known decision and open its file. Check tied dates, exact DM access, current subscriptions and zero alerts or reactivations.


### Tests

- [ ] T032 [P] [US3] Cover negotiated GET /messages anchors, inclusion flags, filters, ties, both directions, unauthorized anchors, search, recency and legacy ID windows in `zerver/tests/test_history_import_order.py`.
- [ ] T033 [P] [US3] Exercise FR-011–019 for all sources, offboarding, private access, exclusions, concurrent sends, unsafe drift, interruption after commit and duplicate-free restart in `zerver/tests/test_history_import_merge.py`.
- [ ] T034 [P] [US3] Simulate provider and private stores, redirects, denied addresses, interrupted copies, eight transfers, timeout and exhausted retries with safe fallback in `zerver/tests/test_history_import_files.py`.
- [ ] T035 [P] [US3] Verify chronological insertion, live refresh and stable anchors across fetched pages and content-free events in `web/tests/history_import_order.test.cjs`.

### Implementation

- [ ] T036 [US3] Fence each batch under lease and target locks, revalidate expected state including prior writes, pause on disablement, commit mappings and counts with writes and report unsafe partial failures in `zerver/lib/history_import_merge.py`.
- [ ] T037 [US3] Apply reviewed matches and promotions first under owner locks, preserve matched profiles, create passwordless source profiles without invites and use account actions for inactivity and session invalidation in `zerver/actions/history_import_people.py`.
- [ ] T038 [US3] Create missing channels with source settings, preserve matched configuration and subscriptions, add only current included members and resolve personal and group DM recipients by exact mapped sets including sender in `zerver/actions/history_import_channels.py`.
- [ ] T039 [P] [US3] Copy included files under mapped senders with deterministic private staging, reconciliation, eight transfers per run, 120-second attempts and 1/4/16-second retries. Persist safe failures and retain original links on exhaustion. Apply network controls to avatars and emoji in `zerver/lib/history_import_files.py`.
- [ ] T040 [P] [US3] Normalize bounded payload batches through Slack and Mattermost thread helpers and Teams grouping, applying FR-016 fallback topics and mapping used emoji with destination precedence in `zerver/data_import/history_adapter.py`.
- [ ] T041 [US3] Bulk render and insert original senders and dates, authorized read rows, reactions, pins and stars, rewrite and associate attachments, maintain search and invalidate caches after commit without fanout, mention flags or edits in `zerver/actions/history_import_messages.py`.
- [ ] T042 [US3] Connect verified staging to the merge phases, resume confirmed work, finalize missing-file successes, release slots and emit content-free refresh events to authorized clients through `zerver/lib/events.py` in `zerver/worker/history_import.py`.
- [ ] T043 [US3] Implement negotiated authorized tuple windows through `zerver/views/message_fetch.py`, retain legacy defaults and event cursors, update search and topic and DM recency in `zerver/lib/topic.py` and `zerver/lib/message.py` in `zerver/lib/narrow.py`.
- [ ] T044 [US3] Compare query plans and add justified concurrent realm and recipient date/ID indexes with matching state in `zerver/models/messages.py` in `zerver/migrations/0823_history_import_order.py`. See data-model.md — `Message.realm`, `Message.recipient`, `Message.date_sent`, `Message.id`.
- [ ] T045 [US3] Negotiate chronological retrieval by feature level in `web/src/message_fetch.ts`, update insertion, anchors, pagination, search and recent conversations and refetch authorized windows on invalidation in `web/src/server_events_dispatch.js` in `web/src/message_list_data.ts`.

## Phase 6: User Story 4 — Account for the results (P2)

**Goal** — Reconcile progress, warnings and completion with actual writes.

**Independent test** — Reopen a running import with one good and one unavailable file. Compare final counts and bot reports, verify both links and confirm no announcement until explicitly requested.


### Tests

- [ ] T046 [P] [US4] Cover detail pagination, four phase counts, audit reconciliation, bounded deduplicated notifications, redaction, partial failure and authorized once-only announce POST in `zerver/tests/test_history_import_results.py`.
- [ ] T047 [P] [US4] Cover authorized polling, stale state refresh, banners, missing-file versus intervention outcomes and explicit announcement confirmation in `web/tests/settings_history_import.test.cjs`.

### Implementation

- [ ] T048 [US4] Return persisted download, conversion, file and write counts, timings, warnings and paginated sanitized failures. Implement confirmed creator or owner announcement once through normal channel send permissions in `zerver/views/history_import.py`.
- [ ] T049 [P] [US4] Deliver completion totals and every missing reference to creator and current owners in bounded retry-safe messages without private bodies or signed parameters in `zerver/worker/history_import_notifications.py`.
- [ ] T050 [P] [US4] Poll while detail is open, stop on permission loss, show four counters, outcome banner and failure pages and offer confirmed Welcome to your history in `web/templates/settings/history_import.hbs` in `web/src/settings_history_import.ts`.
- [ ] T051 [P] [US4] Schedule weekly aggregate reporting from audit records with starts, completions, distinct realms, waits, phase durations, volumes, categorized failures and missing-file successes in `analytics/management/commands/history_import_report.py`.

## Phase 7: Polish & cross-cutting concerns

Gate release on compatibility, security, performance and documentation review.

- [ ] T052 [P] Document all contract routes, permission, ordering and events with examples, feature level in `version.py` and double-entry updates in `api_docs/changelog.md`. Include relevant entries with each API increment in `zerver/openapi/zulip.yaml`.
- [ ] T053 [P] Follow `docs/documentation/helpcenter.md`, cover setup, repacking, review, irreversible effects and results, link from all four `starlight_help/src/content/docs/import-from-{slack,mattermost,microsoft-teams,rocketchat}.mdx` articles, replace deletion advice and clarify Rocket.Chat scope in `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx`.
- [ ] T054 [P] Exercise quickstart browser flows on mobile and desktop, both themes, keyboard navigation, responsive bot links, permission loss and live sends in `web/e2e-tests/history_import.test.ts`.
- [ ] T055 [P] Document keys, private stores, capacity, periodic jobs, restart, cleanup, partial failure intervention and FR-026 rollout gates in `docs/production/history-import.md`.
- [ ] T056 Run listed checks plus all new backend modules, browser, migration and API checks. Record rollout boundary, cleanup, security, query-plan and unchanged new-realm results in `specs/001-history-import/quickstart.md`.
- [ ] T057 Record SC-002/005 medians and full linked load trial with live latency, contention, disk and memory, verify SC-006 and define post-launch SC-001/003/004 reporting windows and thresholds in `specs/001-history-import/quickstart.md`.

## Dependencies & execution order

Setup (T001–T002) → foundation (T003–T008) → US1 (T009–T023) → US2 (T024–T031) → US3 (T032–T045) → US4 (T046–T051) → release checks (T052–T057).

US2 consumes the immutable US1 digest. US3 requires a fenced US2 claim. US4 reconciles US3 checkpoints. For isolated testing, seed reviewed requests, approved claims or recorded outcomes respectively. Keep dispatch disabled outside tests until the merge consumer is complete.

Within each story, establish failing acceptance cases first, then implement in order. Complete each parallel group before its consumers. Run focused tests and lint before each coherent commit and include the applicable part of T052 with each interface change.

## Parallel examples

- **US1** — After T016, implement Slack, Mattermost and Teams adapters concurrently (T017–T019).
- **US2** — After T028, build mobile decision controls (T029) alongside dispatch (T030).
- **US3** — After T038, develop file copying (T039) alongside payload normalization (T040).
- **US4** — After T048, split bot delivery, settings presentation and reporting (T049–T051).

## Implementation strategy

Deliver US1 first as a preview-only MVP and validate its no-write boundary. Add scheduling against a stub, then exercise real merges in isolated pilots. Reconcile outcomes before enabling production execution. Run T052–T055 concurrently for final review, then T056 and T057. Treat post-launch metrics as follow-up measurements.
