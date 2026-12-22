---
description: "Implementation tasks for History Import"
---

# Tasks: History Import

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/history-import.md), and [validation quickstart](quickstart.md).

**Format** — Each task has an ID and repository-relative paths. [P] marks work that can run alongside the tasks identified in the dependency section. Story tasks carry their user story ID.

Field references use the record and field names from the data model table. Test tasks follow the design’s validation requirements and Zulip’s server test requirements.

## Phase 1 — Setup

- [X] T001 Verify the development environment using `tools/provision` and establish the existing new-organization importer regression baseline using `tools/test-backend` and the converter suites in `specs/001-history-import/quickstart.md`.

## Phase 2 — Foundational prerequisites

- [X] T002 Define lifecycle, private input references, preview revisions, checkpoints and intents in `zerver/models/history_imports.py`, export them via `zerver/models/__init__.py`, and generate additive migrations in `zerver/migrations/` following `docs/subsystems/schema-migrations.md`. Implement [data-model.md](data-model.md) definitions for `HistoryImport.ID`, `HistoryImport.realm`, `HistoryImport.creator`, `HistoryImport.source`, `HistoryImport.state`, `HistoryImport.archive reference`, `HistoryImport.preview revision`, `HistoryImport.scheduled UTC time`, `HistoryImport.decision actor/time`, `HistoryImport.approval revision`, `HistoryImport.timestamps`, `HistoryImport.progress`, `HistoryImport.terminal summary`, and `HistoryImport.diagnostic code`. Apply [data-model.md](data-model.md) to `Archive and credentials.Upload staging key or protected HTTPS URL`, `Archive and credentials.archive identity evidence`, and `Archive and credentials.protected Slack token or Graph credentials scoped to the run`.
- [X] T003 Extend T002’s model and migrations in `zerver/models/history_imports.py` and `zerver/migrations/` with relational and uniqueness constraints. Apply [data-model.md](data-model.md) to `Preview revision.Run`, `Preview revision.revision`, `Preview revision.source date bounds and counts`, `Preview revision.exclusions`, `Preview revision.candidate destinations`, `Preview revision.identity effects`, `Preview revision.access conflicts`, and `Preview revision.canonical reviewed-effect digest`. Apply [data-model.md](data-model.md) to `Source mappings.Run`, `Source mappings.entity kind`, `Source mappings.source key`, `Source mappings.destination user/channel/recipient/message/attachment ID as applicable`, `Source mappings.provenance`, and `Source mappings.outcome`.
- [X] T004 Complete T003’s schema in `zerver/models/history_imports.py` and `zerver/migrations/` and implement atomic transitions, auditing and retryable notification dispatch in `zerver/actions/history_imports.py`. Apply [data-model.md](data-model.md) to `Execution claim and progress.Server scope`, `Execution claim and progress.slot`, `Execution claim and progress.run`, `Execution claim and progress.lease expiry`, `Execution claim and progress.fencing generation`, `Execution claim and progress.phase`, `Execution claim and progress.committed cursor`, and `Execution claim and progress.counters`. Apply [data-model.md](data-model.md) to `Audit and notification intents.Realm audit actor`, `Audit and notification intents.import ID`, `Audit and notification intents.transition`, `Audit and notification intents.timestamp`, `Audit and notification intents.safe summary`, and `Audit and notification intents.durable recipient-specific notification intent`.
- [X] T005 [P] Implement deployment-authorized archive and asset I/O in `zerver/lib/history_import_io.py` and configuration in `zproject/default_settings.py`. Enforce connection and redirect authorization, source credential boundaries, protected secrets, redaction, bounded retries, timeouts, archive expansion limits and staging quotas. Preserve existing upload-limit semantics and support bounded HTTPS ZIP ranges with stable representation, incremental manifest reads, identity proofs and full private execution staging.
- [X] T006 Add the default-off server opt-in and realm pilot gate in `zproject/default_settings.py`, add the Administrators-default realm group in `zerver/models/realms.py` and `zerver/migrations/`, and enforce live realm and role checks in `zerver/actions/history_imports.py`. Centralize sanitized list access and owner or eligible creator detail and action scopes.
- [X] T007 Implement transactional claim acquisition, lease renewal, fencing and queue reconciliation in `zerver/worker/history_imports.py` and `zerver/management/commands/reconcile_history_imports.py`. Wire reconciliation into the deployment’s existing periodic job configuration, including recovery of missed preview jobs and two-slot execution after approval and due time.

## Phase 3 — US1: Bring history into the existing organization (P1, MVP)

**Goal** — An owner can preview, exclude channels and immediately import into a live realm.

**Independent test** — Run one small export from each supported source into an existing realm. Check accounts, exclusions, channel merges, interleaved channel and DM history, and quiet message delivery.

### Tests

- [X] T008 [P] [US1] Add owner API and execution acceptance coverage in `zerver/tests/test_history_import.py` and chronology contract coverage in `zerver/tests/test_message_fetch.py`. Cover all three sources, both archive inputs, access conflicts and drift, role and account effects, quiet writes, retry fencing, and chronological anchors, pagination and search.
- [X] T009 [P] [US1] Add settings and message-order coverage in `web/tests/settings_org.test.cjs` and `web/tests/message_fetch.test.cjs`, including gating, preview and exclusions, chronological history intermixed with live arrivals, equal timestamps, refresh and unread navigation.

### Implementation

- [X] T010 [US1] Extract reusable source parsing and transforms in `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py`, and `zerver/data_import/microsoft_teams.py`. Add stable import-local identities, channel membership, privacy and message/file records in `zerver/data_import/history_import.py`, with private spooling for large datasets and existing new-realm converter behavior.
- [X] T011 [US1] Build background previews and execution preflight in `zerver/lib/history_import_plan.py` and `zerver/worker/history_imports.py`. Include the contract’s estimates, exclusions, audience and history-access conflicts, case-insensitive channel and trustworthy email matches, unresolved identities, source role mapping, inactive status and last-owner checks. Freeze reviewed effects and handle changed or unavailable archives before writes. Re-preview changed effects before writes and report committed progress if drift prevents continuation.
- [X] T012 [US1] Write mapped accounts, channels, memberships and DM recipients in `zerver/lib/history_import_write.py`, applying the `Published history.Existing UserProfile, Stream, Recipient, Subscription, Message, UserMessage, Reaction, RealmEmoji and Attachment records` definition in [data-model.md](data-model.md). Preserve destination settings and subscriptions, retain matched profiles and preferences, create passwordless users without invitation mail, and apply channel exclusions and reviewed access effects using transactional locks and revalidation.
- [X] T013 [US1] Extend `zerver/lib/history_import_write.py` and `zerver/worker/history_imports.py` to persist messages and access rows in fenced batches with source-key checkpoints and committed counters. Preserve attribution, time, topics, reactions, destination emoji precedence and supported stars. Report unsupported pins per `specs/001-history-import/data-model.md`. Suppress delivery, unread, mention and edit-history effects and refresh derived data after commit.
- [X] T014 [P] [US1] Implement the opt-in chronological contract in `zerver/views/message_fetch.py` and add indexed query support in `zerver/migrations/` after the foundation migrations. Preserve visibility, ID anchors, read pointers and default API order while fetching and searching by `(date_sent, id)` in both directions.
- [X] T015 [US1] Add gated list, creation, detail, exclusion edits and owner submission endpoints in `zerver/views/history_imports.py` and `zproject/urls.py`. Wire upload staging, background preview, preview-ready DMs and immediate approval through `zerver/actions/history_imports.py` using revision guards and durable intents.
- [X] T016 [US1] Add the owner workflow and permission setting in `web/src/settings_org.ts`, `web/src/settings_history_import.ts`, `web/templates/settings/history_import.hbs` and `web/styles/settings.css`. Render status and the full preview, surface actionable errors and wire exclusions and immediate submission.
- [X] T017 [US1] Carry opt-in chronology through conversations, DM views, search, pagination and live updates in `web/src/message_fetch.ts` and `web/src/message_list.ts`, using the affected-realm signal exposed by `zerver/lib/events.py`.

## Phase 4 — US2: Delegate preparation and approve a scheduled run (P2)

**Goal** — Eligible managers can submit a scheduled run for an owner’s decision and refresh eligible pre-run details.

**Independent test** — Submit as a non-owner, approve from a mobile browser, refresh an equivalent archive link, move the schedule, and observe one start. Exercise decline and cancellation separately and confirm zero history writes.

### Tests

- [X] T018 [P] [US2] Extend lifecycle contract tests in `zerver/tests/test_history_import.py` for owner-only decisions, all-owner review DMs, revocation, realm isolation, stale revisions, simultaneous decisions, cancellation races, schedules and link equivalence.
- [X] T019 [P] [US2] Extend `web/tests/settings_org.test.cjs` for manager visibility and review-link routing, decision controls, pre-run edits and cancellation permissions.

### Implementation

- [X] T020 [US2] Implement delegated submission, review intents, decisions, schedule edits, verified link refresh and cancellation in `zerver/actions/history_imports.py` and `zerver/views/history_imports.py`. Register decision and cancel routes in `zproject/urls.py`. Preserve approval for equivalent refresh or rescheduling and require a new preview and submission for materially different inputs.
- [X] T021 [US2] Integrate delegated lifecycle with ready-run reconciliation in `zerver/worker/history_imports.py`, including race-safe decisions and starts, capacity wakeups, and execution after the later of approval and schedule.
- [X] T022 [US2] Implement manager submission and schedule controls and authenticated mobile review deep links in `web/src/settings_history_import.ts` and `web/templates/settings/history_import.hbs`. Present safe summaries, scoped details and explicit approve, decline and cancel actions.

## Phase 5 — US3: Preserve files and review completion (P3)

**Goal** — Import accessible files, preserve failed source links, and show progress and completion.

**Independent test** — Preview a range-capable linked export, then import one accessible file and one that exhausts retries. Verify the copied file’s access, original failed link, visible progress and completion DMs.

### Tests

- [X] T023 [P] [US3] Extend `zerver/tests/test_history_import.py` for bounded preview reads, credential isolation, transfer retries, sender ownership and attachment visibility, recovery after interruption, committed counts, redaction, scoped details and summary DMs.
- [X] T024 [P] [US3] Add progress and completion rendering coverage in `web/tests/settings_org.test.cjs` for active phases, safe summaries and scoped file failures.

### Implementation

- [X] T025 [US3] Implement authorized file transfer and publication in `zerver/lib/history_import_files.py` and `zerver/lib/history_import_write.py`. Use source-specific authentication, bounded retries, deterministic staging keys and stable attachment mappings. Apply the published attachment ownership and authorization definition in [data-model.md](data-model.md) under `Published history.Existing UserProfile, Stream, Recipient, Subscription, Message, UserMessage, Reaction, RealmEmoji and Attachment records`. Rewrite successful links and retain exhausted source links in message content.
- [X] T026 [US3] Integrate file transfer, committed progress, terminal reports, sanitized diagnostics and idempotent completion DMs in `zerver/worker/history_imports.py` and `zerver/actions/history_imports.py`. Derive counts from committed outcomes, report partial writes, and clear secrets, staging and claims on terminal handling.
- [X] T027 [US3] Present the phase and counts, scoped success and failure detail, and a separate normal-send welcome announcement option in `web/src/settings_history_import.ts` and `web/templates/settings/history_import.hbs`.

## Phase 6 — Polish and cross-cutting requirements

- [X] T028 [P] Document import endpoints and opt-in chronological semantics in `zerver/openapi/zulip.yaml` and update both API changelog entries per `.claude/rules/api-changelog.md` and `api_docs/changelog.md`.
- [X] T029 [P] Add `starlight_help/src/content/docs/import-history.mdx` and link it from `starlight_help/src/content/docs/import-from-slack.mdx`, `starlight_help/src/content/docs/import-from-mattermost.mdx`, `starlight_help/src/content/docs/import-from-microsoft-teams.mdx` and `starlight_help/src/content/docs/import-from-rocketchat.mdx`. Explain Rocket.Chat’s new-organization eligibility and the existing-organization workflow for supported sources.
- [X] T030 Configure release gating in `zproject/default_settings.py` and record Cloud pilot enrollment for 2027-02-01, general availability for 2027-03-16, Server 13.0 opt-in and the separate 13.1 default change in `docs/production/history-import.md`. Identify the Cloud configuration owner if enrollment and activation live outside this repository.
- [X] T031 Instrument phase durations, starts, completions, message counts and sanitized failure reasons in `zerver/worker/history_imports.py`. Document launch metrics, support baseline and distinct-organization reporting in `docs/production/history-import.md` using the windows and denominators in `specs/001-history-import/quickstart.md`.
- [X] T032 Run `tools/lint`, `tools/test-backend` and `tools/test-js-with-node` per `specs/001-history-import/quickstart.md`. Validate migrations and representative query volume, test desktop and mobile settings and review links using `.claude/rules/ui-testing.md`, and record preview latency and million-message execution results against the stated targets.

## Dependencies and parallel execution

- Setup → foundation → US1 → US2 → US3 → final validation. US2 builds on the immediate-run lifecycle. US3 uses the same writer and staging layer. Its transfer tests can use an owner-created run with an immediate schedule.
- Foundation: T005 can proceed alongside T002–T004. T006 follows the model and lifecycle work. T007 follows T004 and T006.
- US1: T008 and T009 can be written together and should fail before implementation. After the foundation and test setup, T014 can run alongside T010–T013. T015 follows preview planning and lifecycle wiring. T016 follows the settings API and T017 follows the chronological fetch contract.
- US2: T018 and T019 can run together and should fail before implementation. Complete T020 before integrating T021 and T022.
- US3: T023 and T024 can run together and should fail before implementation. Complete T025 before T026, then wire T027 to the resulting progress and report data.
- Polish: T028 and T029 can run together once the behavior and interfaces settle. T032 follows documentation, rollout gating and instrumentation.

## Implementation strategy

Validate uploads, linked previews and one immediate owner import per supported source after US1, including chronology and quiet delivery. This is the MVP checkpoint. Add delegated review and scheduling in US2, followed by file preservation and completion reporting in US3. Use the cross-cutting verification phase as the release checkpoint.
