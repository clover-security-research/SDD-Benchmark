---
description: "Implementation tasks for History Import"
---

# Tasks: History Import

**Input** — `specs/001-import-history/`
**Prerequisites** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [validation guide](quickstart.md).

Tasks use sequential IDs. `[P]` marks work that can overlap with the companion tasks listed below. Story labels map to the specification. Write the story's automated checks before implementing the corresponding behavior. Use offline fixtures and a provisioned Zulip environment.

## Phase 1 — Setup

- [X] T001 Verify the existing new-organization import and realm export baselines using `zerver/tests/test_slack_importer.py`, `zerver/tests/test_mattermost_importer.py`, `zerver/tests/test_microsoft_teams_importer.py`, `zerver/tests/test_import_export.py`, and `zerver/tests/test_realm_export.py`. Identify reusable fixtures and set up the populated test realm described in `specs/001-import-history/quickstart.md`.

## Phase 2 — Foundational prerequisites

- [X] T002 Define normalized preview metadata, deterministic entity and batch keys, and the reader/adapter interface in `zerver/data_import/history_import.py` for the three source converters.
- [X] T003 Add realm-scoped workflow models, indexes, uniqueness constraints and additive migrations in `zerver/models/history_import.py`, `zerver/models/__init__.py`, and `zerver/migrations/`. Implement the persisted fields in `data-model.md`: `HistoryImport.Realm`, `HistoryImport.creator`, `HistoryImport.source kind`, `HistoryImport.state and revision`, `HistoryImport.archive reference`, `HistoryImport.exclusions`, `HistoryImport.active preview`, `HistoryImport.current approval`, `HistoryImport.UTC requested time`, `HistoryImport.phase`, `HistoryImport.counters`, `HistoryImport.timestamps`, and `HistoryImport.failure code`.
- [X] T004 Implement the related records and additive migrations in `zerver/models/history_import.py` and `zerver/migrations/` using the exact field labels in `data-model.md`: `ImportArchive.Run`, `ImportArchive.upload object or protected HTTPS location`, `ImportArchive.immutable content identity`, `ImportArchive.reader format`, `ImportArchive.size`, `ImportArchive.protected credential reference`; `ImportPreview.Run`, `ImportPreview.revision`, `ImportPreview.archive identity`, `ImportPreview.source channel and person mappings`, `ImportPreview.counts/date bounds`, `ImportPreview.exclusions`, `ImportPreview.role and active-status changes`, `ImportPreview.membership deltas`, `ImportPreview.access conflicts`, `ImportPreview.scope digest`; `ImportDecision.Run`, `ImportDecision.preview revision and scope digest`, `ImportDecision.owner actor`, `ImportDecision.approved or declined`, `ImportDecision.timestamp`; `ImportSlot.Deployment slot 1 or 2`, `ImportSlot.claimed run`, `ImportSlot.heartbeat and fencing epoch`; `ImportCheckpoint.Run`, `ImportCheckpoint.phase`, `ImportCheckpoint.stable source batch key or source entity key`, `ImportCheckpoint.destination reference`, `ImportCheckpoint.outcomes and committed counts`; `ImportSummary.Run`, `ImportSummary.applied channel/user/message/file counts`, `ImportSummary.unavailable file references with safe labels and reasons`, and `ImportSummary.partial results`.
- [X] T005 Add separate deployment and per-realm availability settings and the Administrators-default permission group in `zproject/default_settings.py`, `zerver/models/realms.py`, `zerver/actions/create_realm.py`, `zerver/lib/events.py`, `zerver/views/realm.py`, and `zerver/migrations/`. Expose the realm setting through existing group serialization and sync, restrict editing to owners, and centralize current actor/realm checks in `zerver/lib/history_import_permissions.py`.
- [X] T006 Implement locked state transitions, revision checks and transition audit records in `zerver/actions/history_import.py` and `zerver/models/realm_audit_logs.py`. Include actor or system, import ID and available counts. Publish queue and notification work after commit with durable transition/recipient deduplication. Enforce the state/revision, decision and terminal cleanup rules for the `HistoryImport.state and revision`, `ImportDecision.preview revision and scope digest`, `ImportDecision.owner actor`, `ImportDecision.approved or declined`, and `ImportArchive.protected credential reference` fields in `data-model.md`.

## Phase 3 — US1: Bring history into an existing organization (P1, MVP)

**Goal** — An eligible owner previews and starts a merge from each supported source, including linked exports over the upload limit.

**Independent test** — In a populated realm, submit each supported source as owner, exclude one channel and verify the preview, resulting destinations, and exclusion. Refresh an oversized archive link and verify the original preview and schedule still govern execution.

### Tests

- [X] T007 [P] [US1] Add collection, detail, patch and submit contract and lifecycle tests in `zerver/tests/test_history_import.py` for availability, realm isolation, invalid inputs, stale previews, estimates, exclusions, owner auto-authorization, expiry and same/different archive replacement. Verify a populated-realm owner run for each source and exercise the last-active-owner safeguard.
- [X] T008 [P] [US1] Add offline conversion and selective-read fixture cases in `zerver/tests/test_slack_importer.py`, `zerver/tests/test_mattermost_importer.py`, and `zerver/tests/test_microsoft_teams_importer.py`. Cover stable source keys, malformed metadata, resource limits and unchanged new-organization conversions.

### Implementation

- [X] T009 [P] [US1] Adapt Slack conversion in `zerver/data_import/slack.py` to expose source roles, identities, channels, membership, threads, DMs and supported metadata via the normalized interface.
- [X] T010 [P] [US1] Adapt Mattermost conversion in `zerver/data_import/mattermost.py` to expose normalized metadata and reply chains and support independent metadata reads from the compatible indexed package.
- [X] T011 [P] [US1] Adapt Teams conversion in `zerver/data_import/microsoft_teams.py` to expose normalized metadata and existing Teams conversation conversion.
- [X] T012 [P] [US1] Implement staged upload and bounded HTTPS archive readers in `zerver/lib/history_import_archive.py` and indexed packaging in `zerver/data_import/history_import_package.py`. Enforce the input, size, credential, reader and verified identity rules for `ImportArchive.upload object or protected HTTPS location`, `ImportArchive.size`, `ImportArchive.protected credential reference`, `ImportArchive.reader format`, and `ImportArchive.immutable content identity` in `data-model.md`. Use deployment-controlled egress for every request and redirect, selective metadata reads, protected secret references, and fresh pinned content verification at execution.
- [X] T013 [US1] Implement background preview, canonical effects and realm-local mapping in `zerver/lib/history_import_preview.py` and `zerver/worker/history_import.py`. Apply FR-009–013 and the role table, detect ambiguity and both private-history exposure directions, preserve person/DM scope when excluding channels, and discard stale worker results. Implement `ImportPreview.source channel and person mappings`, `ImportPreview.counts/date bounds`, `ImportPreview.exclusions`, `ImportPreview.role and active-status changes`, `ImportPreview.membership deltas`, `ImportPreview.access conflicts`, and `ImportPreview.scope digest` as defined in `data-model.md`. Notify the creator when ready.
- [X] T014 [US1] Implement authorized current-realm writes for users, channels, subscriptions and basic historical messages in `zerver/actions/history_import_write.py`. Coordinate checks with live changes in `zerver/actions/users.py`, `zerver/actions/streams.py` and `zerver/actions/user_groups.py`. Preserve matched settings and inactivity, enforce the active-owner guard, use exact DM participants and source topic rules with the fallback, and suppress live-send side effects. Implement the `Imported entities` rules in `data-model.md` and atomically persist `ImportCheckpoint.stable source batch key or source entity key`, `ImportCheckpoint.destination reference`, and `ImportCheckpoint.outcomes and committed counts` with each batch.
- [X] T015 [US1] Wire due-run dispatch, transactional slot/realm claims, heartbeat and fenced recovery in `zerver/management/commands/dispatch_history_imports.py`, `zerver/worker/history_import.py`, and `zerver/actions/history_import.py`. Enforce `ImportSlot.Deployment slot 1 or 2`, `ImportSlot.claimed run`, `ImportSlot.heartbeat and fencing epoch`, `HistoryImport.UTC requested time`, and `ImportCheckpoint.phase` in `data-model.md`. Revalidate before and between commits, return drift to review with committed effects intact, and release capacity on terminal transitions. Register the worker and periodic scan using the scheduled-job pattern in `zproject/computed_settings.py`, `tools/run-dev`, and `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`.
- [X] T016 [US1] Implement typed collection, detail, patch and submit endpoints in `zerver/views/history_import.py` and `zproject/urls.py` per `contracts/interfaces.md`. Handle recoverable expiry, verified refresh, explicit content replacement, exclusions, conflict errors and same-transaction owner approval. Serialize paginated sanitized effects, permitted actions and phase progress.
- [X] T017 [US1] Add the settings navigation, history table and upload/link setup and preview form in `web/src/settings_history_import.ts`, `web/src/settings.ts`, `web/templates/settings/history_import.hbs`, and `web/templates/settings_overlay.hbs`. Follow the export pattern for statuses, polling, banners and translated labels. Include write-only source credentials, channel exclusions and immediate or scheduled submission.

## Phase 4 — US2: Delegate migration with owner approval (P1)

**Goal** — A manager can prepare and schedule history while an owner reviews changes and controls authorization.

**Independent test** — Use a non-owner manager, two owners and an ordinary member to verify mobile review, approval or decline, revised scheduling, cancellation, and drift requiring renewed authorization.

### Tests

- [X] T018 [P] [US2] Add decision, cancel and realm group update contract cases in `zerver/tests/test_history_import.py`. Test role changes, cross-realm access, both owners' notifications, reviewed revisions, decline, rescheduling and action races using a frozen clock and separate database transactions.
- [X] T019 [P] [US2] Add Node coverage for permitted controls, status polling, stale revision handling and banners in `web/tests/settings_history_import.test.cjs`.

### Implementation

- [X] T020 [US2] Complete delegated lifecycle transitions in `zerver/actions/history_import.py`. Send every current owner the Notification Bot summary and review link, allow the first valid decision, allow manager-owner edits as authorized by FR-002 and FR-008, and preserve current approval across time changes and verified same-archive refresh. Compare approved effects against live data and clear approval on drift. Apply `HistoryImport.current approval`, `ImportPreview.scope digest`, and `ImportDecision.preview revision and scope digest` from `data-model.md`.
- [X] T021 [US2] Add decision, cancel and authenticated browser review routes in `zerver/views/history_import.py` and `zproject/urls.py`. Recheck actor, realm and revisions on every action and progress read, including when a user loses permission after opening the page.
- [X] T022 [US2] Implement the mobile-capable review page in `templates/zerver/history_import_review.html`, `web/src/history_import_review.ts`, and `web/styles/history_import.css`. Show current revision, effect details, conflicts, partial/final results and authorized mutation controls with status banners, translations and keyboard navigation.
- [X] T023 [US2] Add the owner permission group control and pending-run actions in `web/src/settings_history_import.ts` and `web/templates/settings/history_import.hbs`. Show the decision actor and revised time, and expose edit, reschedule or cancel according to server permissions.

## Phase 5 — US3: Find imported conversations and files (P1)

**Goal** — Members can find original conversations and open copied files using Zulip's access rules.

**Independent test** — Import mixed live and historical fixtures containing channel threads, exact-participant DMs, deactivated users, metadata and reachable or unavailable files. Verify chronology, attribution, access and alert suppression with the source offline. Verify that conflicting private channels require exclusion.

### Tests

- [X] T024 [P] [US3] Extend `zerver/tests/test_history_import.py` with access, retention, suppressed alert/unread/mention/edit-history, supported metadata, credential isolation, file retries and authorized offline access cases. Exercise interrupted commits, stale epochs, slot contention, terminal cleanup, partial counts and no duplicate messages or uploads.
- [X] T025 [P] [US3] Add mixed chronological pagination and timestamp tie cases to `zerver/tests/test_message_fetch.py`, `web/tests/message_fetch.test.cjs`, and `web/tests/recent_view.test.cjs`. Exercise legacy ID-based fetch, narrow/search results, topics and recent conversations.

### Implementation

- [X] T026 [P] [US3] Implement authorized attachment retrieval and upload staging in `zerver/lib/history_import_files.py`. Use deployment-approved egress, scope Slack/Teams credentials to their authorized service destinations, retry recoverable failures, and stage with stable run-owned keys. Keep the original link on failure and record sanitized diagnostics. Enforce normal attachment authorization and the stage/reconcile semantics of `ImportCheckpoint.destination reference` and `ImportSummary.unavailable file references with safe labels and reasons` in `data-model.md`.
- [X] T027 [P] [US3] Add time-aware history fetch and search ordering using `(date_sent, id)` in `zerver/views/message_fetch.py` and `zerver/lib/narrow_helpers.py`, preserving legacy ID fetch and live cursors.
- [X] T028 [US3] Finalize historical writes in `zerver/actions/history_import_write.py` and `zerver/worker/history_import.py`. Persist supported reactions, referenced custom emoji with existing-name precedence, pins/stars, and sender-owned upload links. Commit references with messages and checkpoints, reconcile staged objects after recovery, and synchronize search/client state while suppressing send events and imported-message badges. Enforce the `Imported entities` rules and `ImportCheckpoint.outcomes and committed counts` from `data-model.md`.
- [X] T029 [US3] Integrate chronological navigation and mixed-history updates into `web/src/message_fetch.ts`, `web/src/message_list_data.ts`, and `web/src/recent_view_data.ts`. Verify channel/topic, narrow/search and DM navigation including reload and live arrival.
- [X] T030 [US3] Finalize outcome handling in `zerver/actions/history_import.py`, `zerver/views/history_import.py`, and `web/src/settings_history_import.ts`. Derive committed totals and partial results using `ImportSummary.applied channel/user/message/file counts`, `ImportSummary.partial results`, and `ImportSummary.unavailable file references with safe labels and reasons` from `data-model.md`. Send deduplicated completion DMs to creator and all owners, split long lists within message limits, paginate record details, and offer manual announcement via regular compose.

## Phase 6 — Polish and cross-cutting verification

- [X] T031 [P] Document all new operations, settings, error codes, and history fetch mode in `zerver/openapi/zulip.yaml` and a matching `api_docs/unmerged.d/` entry generated by `tools/create-api-changelog`. Run the OpenAPI checks.
- [X] T032 [P] Document existing-organization import and linked export preparation in `starlight_help/src/content/docs/import-history.mdx`. Link it from `starlight_help/src/content/docs/import-from-slack.mdx`, `starlight_help/src/content/docs/import-from-mattermost.mdx`, `starlight_help/src/content/docs/import-from-microsoft-teams.mdx`, and `starlight_help/src/content/docs/import-from-rocketchat.mdx`. Explain Rocket.Chat's new-organization scope.
- [X] T033 [P] Document egress, approved private stores, workers, periodic scans, and rollout in `docs/production/deployment.md`. Specify Cloud design partner gating for 2027-02-01, general Cloud access for 2027-03-16 and Server 13.0 deployment opt-in, with the default change deferred to the 13.1 release configuration. Verify deployment and per-realm controls against `zproject/default_settings.py` and `zerver/tests/test_history_import.py`.
- [ ] T034 Add redacted timings, conversion warnings, and file diagnostics in `zerver/worker/history_import.py`, and weekly starts, completions, durations, message volumes and categorized failures in `analytics/lib/history_import.py`. Use committed events and summaries and establish the support-ticket baseline and post-launch reliability and adoption reporting windows from SC-001, SC-003 and SC-004.
- [ ] T035 Run `specs/001-import-history/quickstart.md` including targeted backend and Node suites, lint, migration checks, the existing new-realm import regressions and desktop/mobile browser validation. Record bytes and preview time for representative 118 GB Slack and 64 GB Mattermost exports, median million-message runtime under live traffic, bounded usage, and disconnected-source history and file access against SC-002, SC-005 and SC-006.

## Dependencies and execution order

`Setup → Foundation → US1 → US2 / US3 → Polish`

- US1 owns the initial owner-run path and shared mapping and writer. T009–T012 use the shared adapter contract from T002. T013 integrates those inputs, T014 applies the effects, and T015–T017 connect execution and the user-facing workflow.
- US2 extends US1's record, pages and scheduling. US3 extends US1's writer and adds member-facing history behavior. After US1, prepare both increments concurrently where listed below. Write T018 before T024 when both use the same backend test file. Finish T020–T023 before T030 in the shared workflow files and T015 before T028 in the worker.
- T031–T033 can run together once their interfaces and behavior are settled. T034 follows the completed lifecycle and writer. T035 follows the preceding tasks.

### Parallel examples by story

- **US1** — Pair T007 with T008. Then work on the three source adapters and archive reader (T009–T012) concurrently.
- **US2** — Pair backend contract tests T018 with Node coverage T019.
- **US3** — Pair import behavior tests T024 with pagination tests T025. Then implement file retrieval T026 and chronological fetching T027 in parallel.

## Implementation strategy

1. Complete setup and foundation, then demo US1 using the owner-run path for each source.
2. Add delegated review and scheduling, then verify owner decisions, cancellation and drift independently of the history browsing checks.
3. Finish member-facing chronology, metadata and file recovery, then run the full quickstart before rollout. The US1 MVP is an implementation checkpoint. Release includes all three P1 stories.


## Implementation verification

- The backend regression run passed 478 tests across history import, the
  three existing converters, realm import/export, message fetch, realm
  settings, and OpenAPI. It included a race between approval and
  cancellation on separate database connections.
- The full Node suite, TypeScript check, webpack compilation, and
  Django migration consistency check passed. Chromium verified the
  organization settings list and the owner review and approval flow,
  including a 390-pixel-wide review page.
- Fixture runs merged Slack, Mattermost, and Teams history into a
  populated realm. An imported private Mattermost attachment remained
  available to the authorized user after disconnecting the source.
  The range-reader fixture checked selective ZIP metadata transfer.
- T034 has implementation coverage for redacted worker timings and
  committed-run metrics. Establishing the numerical support-ticket
  baseline requires historical support data that is unavailable here.
- T035 remains open for the representative 118 GB Slack and 64 GB
  Mattermost archive measurements, the million-message run under
  concurrent live traffic, and the production-scale disconnected-source
  exercise across all sources.
