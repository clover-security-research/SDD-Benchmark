---

description: "Task list for History Import into an Existing Organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R16), data-model.md, contracts/history-import-api.md, quickstart.md

**Tests**: Required. AGENTS.md demands tests in the same commit as the code they cover, and the plan lists the test modules. Each implementation task below therefore has its tests in the same story phase, and the commit that lands a task includes them.

**Organization**: Tasks are grouped by user story. Foundational work (setting, model, downloader, archive reading) blocks every story. Per AGENTS.md, each commit must be minimal, coherent and pass lint and tests alone, so the "Commit grouping" section at the end maps tasks onto the plan's 10-commit sequence.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1–US7); none for Setup, Foundational and Polish
- Citations such as `data-model.md Realm.can_import_history_group` point at the canonical field definition. Constraints are not restated here.

## Path Conventions

Zulip layout: `zerver/models/`, `zerver/actions/`, `zerver/views/`, `zerver/lib/history_import/` (new package), `zerver/worker/`, `zerver/tests/`, `web/src/`, `web/templates/`, `web/tests/`, `web/e2e-tests/`, `starlight_help/src/content/docs/`, `docs/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, settings and fixtures

- [X] T001 Create the `zerver/lib/history_import/` package with an empty `__init__.py` (module list in plan.md "Source Code")
- [X] T002 [P] Add server settings `HISTORY_IMPORT_ENABLED` (default per R12: on for Zulip Cloud, off for self-hosted until 13.1), `HISTORY_IMPORT_ALLOWED_PRIVATE_NETWORKS` (R3), the upload/concurrency limits (two imports per server, eight parallel downloads per import, 5,000-message batches; FR-036) to `zproject/default_settings.py` and `zproject/computed_settings.py`; enable the feature in `zproject/dev_settings.py`
- [X] T003 [P] Add typed errors (authorization, feature disabled, invalid archive or link, credential validation failure, invalid state transition, import running — see the contract's error list) to `zerver/lib/exceptions.py`
- [X] T004 [P] Add test fixtures: extend the Slack, Mattermost and Teams fixtures under `zerver/tests/fixtures/` with the cases in quickstart.md (case-differing email match, deactivated match, no match, ambiguous/missing email, source-deactivated person, admin/guest roles, same-named and private channels, DMs, a dead file URL)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Everything every user story needs. No story work starts until this phase is done.

**⚠️ CRITICAL**: Includes a migration and security-sensitive code. AGENTS.md says to pause for maintainer discussion on these; the decisions are recorded in research.md R2, R3, R13, R15.

- [X] T005 Prep refactor (no behavior change, own commit): factor the file download and credential-header logic in `zerver/data_import/import_util.py` so a host policy can be injected; confirm `zerver.tests.test_slack_importer`, `test_mattermost_importer`, `test_microsoft_teams_importer` and `test_import_export` still pass (FR-038)
- [X] T006 Add the `can_import_history_group` realm group setting and the `history_import_enabled` flag in `zerver/models/realms.py`, citing `data-model.md Realm.can_import_history_group` and `data-model.md Realm.history_import_enabled`; register in `Realm.REALM_PERMISSION_GROUP_SETTINGS` with the `GroupPermissionSetting` options of R13 (owner-only edit, Administrators default)
- [X] T007 Write the migration `zerver/migrations/08xx_*.py` (next number after `0818`) adding both realm columns plus the backfill of the default group for existing realms, following the `can_summarize_topics_group` pattern (commit `4ca28bb850`); run `./tools/check-schemas`/`makemigrations --check` equivalents (depends on T006)
- [X] T008 Wire the setting through the backend: `PATCH /realm` owner-only in `zerver/views/realm.py`, `zerver/lib/events.py` and `zerver/lib/event_types.py` (`realm_can_import_history_group` in register and update events), realm-creation default group in `zerver/actions/create_realm.py`/`zerver/lib/user_groups.py` as needed, and a helper `can_import_history(user)` = owner or group member (R13) in `zerver/lib/history_import/__init__.py` (depends on T007)
- [X] T009 Document the setting double-entry: `zerver/openapi/zulip.yaml` (PATCH /realm, GET /register, realm update event), `api_docs/changelog.md` and `version.py` (`API_FEATURE_LEVEL` 526 → 527, R15); add tests in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py` for owner-only change and default value (depends on T008)
- [X] T010 Create the `HistoryImport` and `HistoryImportSourceId` models in `zerver/models/history_imports.py` (export from `zerver/models/__init__.py`), citing `data-model.md HistoryImport.source_type`, `HistoryImport.status`, `HistoryImport.archive_kind`, `HistoryImport.archive_url`, `HistoryImport.archive_fingerprint`, `HistoryImport.encrypted_credentials`, `HistoryImport.excluded_channels`, `HistoryImport.approved_changes`, `HistoryImport.scheduled_start`, `HistoryImport.progress`, `HistoryImportSourceId.kind`, plus both indexes and the unique constraint on `HistoryImportSourceId`; define status constants and the allowed-transition table from the state machine
- [X] T011 Add audit-log event types `HISTORY_IMPORT_CREATED` … `HISTORY_IMPORT_CANCELLED` (231–238, per data-model.md "Audit log"; plan.md's 231–237 is a typo) to `zerver/models/realm_audit_logs.py` and the audit-log event-type docs/tests that enumerate them, and write the migration for the two new tables (depends on T010)
- [X] T012 [P] Implement credential encryption `encrypt`/`decrypt`/`wipe` with PyNaCl `SecretBox` (R2, FR-030) in `zerver/lib/history_import/credentials.py`, with tests in `zerver/tests/test_history_import_actions.py` including a log-redaction test (the token must never appear in logs, audit extra_data or API responses)
- [X] T013 [P] Implement the guarded downloader in `zerver/lib/history_import/safe_download.py` on top of `OutgoingSession` (R3, FR-025, FR-027): per-hop destination resolution refusing loopback/private/link-local/metadata ranges, manual redirect following with the same checks, operator allowlist with direct connection, vendor-scoped credentials dropped on cross-host redirects, HTTP `Range` support; tests in `zerver/tests/test_history_import_downloads.py` covering `127.0.0.1`, `169.254.169.254`, redirect-to-internal, allowlisted host, and credentials not sent to non-vendor hosts (SC-008)
- [X] T014 Implement archive handling in `zerver/lib/history_import/archive.py` (R4, FR-003, FR-004, FR-012): upload storage and size check, `https`-only link validation per `data-model.md HistoryImport.archive_url`, zip central-directory and tar-head reads via Range requests, small-metadata extraction, archive fingerprint computation for `data-model.md HistoryImport.archive_fingerprint`, and a clear failure for servers without Range support; tests in `zerver/tests/test_history_import_downloads.py` (depends on T013)
- [X] T015 [P] Implement `zerver/lib/history_import/channels.py` matching logic (R9, FR-018): `Stream.name__iexact` match, multiple source channels merging into one, privacy comparison (private source vs more visible match → excluded by default and flagged; private match → merge without new subscribers); tests in `zerver/tests/test_history_import_channels.py`
- [X] T016 [P] Implement `zerver/lib/history_import/people.py` matching core (R8, FR-014, FR-016): case-insensitive `delivery_email` match, detection of missing/duplicate/ambiguous emails producing placeholder decisions, and the role-mapping table from the spec ("Role mapping"); tests in `zerver/tests/test_history_import_people.py`

**Checkpoint**: Setting, models, downloader, archive reader, and the shared matching modules exist. Stories can begin.

---

## Phase 3: User Story 1 - Merge a legacy workspace's history into the live organization (Priority: P1) 🎯 MVP

**Goal**: A run merges channels, topics, DMs, people, reactions and messages into the live realm, silently, with original timestamps.

**Independent Test**: Start from a realm with existing channels/users/messages, run the engine on a small Slack export through the action layer (approval bypassed by an owner), and verify the US1 scenarios with zero notifications (quickstart scenario 1).

- [X] T017 [US1] Implement the batched merge engine in `zerver/lib/history_import/merge.py` (R1, R6, R7; FR-018–FR-023): conversion via the existing converters into `settings.IMPORT_TMPFILE_DIRECTORY` (deleted afterwards), mapping layer through `HistoryImportSourceId` written in the same transaction as each object, direct `Message`/`UserMessage` insertion (read flag set, no mention flags, original `date_sent`, no edit history, no `do_send_messages`), `bulk_import_user_message_data` reuse, DM-group joining of existing conversations (FR-021), `imported from <source>` topic default (FR-020), reactions/custom emoji/pinned/starred (FR-023, same-named emoji keep Zulip's), cache and first/last-message repairs per batch
- [X] T018 [US1] Extend `zerver/lib/history_import/people.py` with account creation for unmatched active people (passwordless, no invitation email, name/avatar/time zone from source; FR-015) and the author mapping used by the merge engine (depends on T016)
- [X] T019 [US1] Extend `zerver/lib/history_import/channels.py` with channel creation via `create_stream_if_needed` (acting_user=None; R9) and subscription of active source members who did not leave (FR-019), honoring the FR-018 private-match rule (depends on T015)
- [X] T020 [US1] Tests in `zerver/tests/test_history_import_merge.py`: merge into `#design` keeping settings, new channel creation, original-timestamp ordering, DM joining, thread-to-topic, reactions/emoji/pinned/starred, no `ScheduledEmail`, no queue events, no mention/unread/edit-history side effects for group mentions (SC-007), Mattermost and Teams fixtures as well as Slack (depends on T017–T019)
- [X] T021 [US1] Add `run_history_import(history_import)` in `zerver/actions/history_import.py` that takes the per-realm advisory lock, performs `approved → running → completed` for the simplest path, wipes credentials on completion, and writes `HISTORY_IMPORT_STARTED`/`_COMPLETED` audit rows (FR-031); test in `zerver/tests/test_history_import_actions.py` (depends on T017, T012, T011)

**Checkpoint**: The engine merges history end to end under test. This is the MVP (no UI, no approval flow yet).

---

## Phase 4: User Story 2 - Preview, exclude channels, and get owner approval (Priority: P1)

**Goal**: Create → preview → exclude → submit → owner approval, via REST, with nothing written before approval.

**Independent Test**: As a non-owner import manager create an import, wait for preview, exclude a channel, submit; verify owner DMs, no writes before approval, exclusion honored; repeat as owner (quickstart scenario 2).

- [X] T022 [US2] Implement `zerver/lib/history_import/preview.py` (R5, FR-007–FR-009): lightweight readers over `archive.py`, reuse of `people.py`/`channels.py`, channels to create/merge, matched vs new people, message/file estimates, date range, the account-change list (role elevations including owner grants, FR-018 flags, placeholders) stored in `data-model.md HistoryImport.preview`; tests in `zerver/tests/test_history_import_actions.py`
- [X] T023 [US2] Implement state transitions in `zerver/actions/history_import.py` per the state machine: `create` (validates credentials per FR-002, status `setup → previewing`), `submit`, `approve` (snapshots `data-model.md HistoryImport.approved_changes`, owners only, FR-013), `decline`, `cancel`, each with its audit-log row and credential wipe on terminal states (FR-030, FR-031)
- [X] T024 [US2] Add Notification Bot DMs in `zerver/actions/history_import.py` / `zerver/lib/history_import/summary.py` (R10, FR-010): approval request to every active owner with the preview summary, elevations/flags and the `/#organization/history-import/<id>` link; preview-ready notification to the manager (FR-006); stays awaiting approval if no owner exists
- [X] T025 [US2] Add the worker event `history_import_preview` in `zerver/worker/deferred_work_high_latency.py` and `zerver/worker/deferred_work.py`; test in `zerver/tests/test_history_import_worker.py`
- [X] T026 [US2] Implement the REST views in `zerver/views/history_import.py` and routes in `zproject/urls.py`: `POST/GET /history_imports`, `GET/PATCH /history_imports/{id}` (excluded channels), `POST .../submit|approve|decline|cancel`, per the contract and Permissions table (FR-001, FR-033); never return credentials; feature-disabled error (FR-035)
- [X] T027 [US2] Make the run honor `excluded_channels` and the approved elevation set (R8: re-derive at run time, apply owner grants only if approved) in `zerver/lib/history_import/merge.py`/`people.py`
- [X] T028 [US2] Tests in `zerver/tests/test_history_import_views.py`: permission matrix (owner / import manager / other member → denied), disabled feature, owner submission skipping approval, non-owner submission DMs, decline writes nothing, nothing written before approval, exclusion honored
- [X] T029 [US2] Document the endpoints in `zerver/openapi/zulip.yaml` (all REST endpoints in the contract, excluding schedule/announce fields added later) with `api_docs/changelog.md` entry under feature level 527, and make `zerver.tests.test_openapi` pass

**Checkpoint**: US1 and US2 work together through the API.

---

## Phase 5: User Story 3 - Schedule the run and keep it alive until it starts (Priority: P2)

**Goal**: Scheduled start, link replacement and cancellation before the run starts.

**Independent Test**: Approve with a future start, replace the link and change the time, verify the run at the new time; verify refusals while running (quickstart scenario 3).

- [X] T030 [US3] Add `scheduled_start` handling per `data-model.md HistoryImport.scheduled_start` (null = as soon as approved; past or before-approval times start immediately) and link replacement in `zerver/actions/history_import.py`, including the FR-012 fingerprint comparison that returns the import to `awaiting_approval` on mismatch and the "running is immutable" refusal
- [X] T031 [US3] Create the cron dispatcher `zerver/management/commands/start_due_history_imports.py` (R11) enqueuing due `approved` imports, add it to the cron/supervisor configuration under `puppet/` as other minute-level jobs are, and add the `history_import_run` worker event in `zerver/worker/deferred_work_high_latency.py` and `zerver/worker/deferred_work.py`, enforcing the two-per-server limit by requeueing (FR-036, R6)
- [X] T032 [US3] Extend `PATCH /history_imports/{id}` in `zerver/views/history_import.py` for `scheduled_start` and `archive_url`, with owner-cancel-until-start and manager-cancel-before-approval rules; update `zerver/openapi/zulip.yaml` accordingly
- [X] T033 [US3] Tests in `zerver/tests/test_history_import_actions.py`, `test_history_import_views.py` and `test_history_import_worker.py`: dispatcher starts due imports only, past-time immediate start, link replacement with same fingerprint keeps approval, mismatch returns to approval, refusals while running, owner cancel, concurrency cap requeue

**Checkpoint**: Scheduled imports run unattended.

---

## Phase 6: User Story 4 - People, roles and offboarding are handled correctly (Priority: P2)

**Goal**: Safe matching, role elevation rules, and deactivated accounts staying deactivated.

**Independent Test**: Run the people fixture and verify each outcome in the US4 scenarios (quickstart scenario 4).

- [X] T034 [US4] Extend `zerver/lib/history_import/people.py` with: higher-of role elevation for matched accounts (FR-017), no changes to deactivated accounts (roles untouched, still attributed messages), never deactivating active accounts, new deactivated accounts for source-deactivated people, deactivated placeholders for missing/ambiguous emails (FR-016) without overwriting or duplicating accounts, and system-attributed (`acting_user=None`, import id in `extra_data`) audit rows for account, role and subscription changes (FR-032)
- [X] T035 [US4] Ensure `preview.py` lists every elevation and placeholder (FR-008) and the completion summary reports placeholders; adjust `merge.py` to attribute messages to deactivated matches
- [X] T036 [US4] Tests in `zerver/tests/test_history_import_people.py`: case-insensitive match keeping name/avatar/time zone, deactivated match stays deactivated (SC-006), Administrator stays Administrator, Member elevated to mapped higher role, owner grant only when approved, every row of the role mapping table, ambiguous and missing emails

---

## Phase 7: User Story 5 - Files survive the shutdown of the source (Priority: P2)

**Goal**: Files are re-hosted as Zulip uploads owned by the sender; failures don't fail the run.

**Independent Test**: Import with standard-host, customer-domain and dead-URL files (quickstart scenario 5).

- [X] T037 [US5] Add the file download phase to `zerver/lib/history_import/merge.py` using `safe_download.py`: eight parallel downloads per import (FR-036), Slack bot token / Graph credentials only for vendor hosts (FR-024, FR-025), upload via `zerver/lib/upload` as the sender's attachment with `HistoryImportSourceId` FILE dedup, retries, and original link retained with a recorded URL and HTTP status on final failure (FR-026, FR-031)
- [X] T038 [US5] Confirm and implement the Teams/SharePoint/OneDrive vendor host set (open item in R3) in `zerver/lib/history_import/safe_download.py`
- [X] T039 [US5] Tests in `zerver/tests/test_history_import_merge.py` and `test_history_import_downloads.py`: authenticated Slack download, customer-domain file, dead URL listed in summary without failing the run, private-address file URL refused unless allowlisted, credentials never sent to non-vendor hosts, resumed run does not duplicate files

---

## Phase 8: User Story 6 - Follow progress and receive the summary (Priority: P3)

**Goal**: Progress by phase, completion/failure DMs, resume, and the announcement.

**Independent Test**: Observe phase counts during a run; kill the worker mid-run and resume; verify the DM (quickstart scenario 6).

- [X] T040 [US6] Persist phase and counts in `data-model.md HistoryImport.progress` (phases: downloading archive, converting, downloading files, writing) and resumption from the last committed batch in `merge.py`; failed retryable → running transition (FR-028)
- [X] T041 [US6] Implement `zerver/lib/history_import/summary.py` completion and failure DMs (FR-029) to the creator and all owners listing channels created/merged, accounts created/matched, messages, files and failed files, and `POST /history_imports/{id}/announce` ("Welcome to your history") in `zerver/views/history_import.py` with openapi docs
- [X] T042 [US6] Tests in `zerver/tests/test_history_import_merge.py`, `test_history_import_actions.py` and `test_history_import_worker.py`: interruption at several batch boundaries with no duplicate messages, accounts or files (SC-009), redelivered queue event, progress shown in `GET /history_imports/{id}`, summary contents, failure DM, announce permissions

---

## Phase 9: User Story 7 - Administer who may import and see audit trail (Priority: P3)

**Goal**: Group setting UI, server switch behavior and complete audit trail.

**Independent Test**: Owner changes the group and access follows; every lifecycle step is audited (quickstart scenario 7).

- [X] T043 [P] [US7] Add `can_import_history_group` to the web UI: `web/src/settings_config.ts`, `web/src/group_permission_settings.ts`, `web/src/settings_components.ts`, `web/src/settings_org.ts`, `web/src/state_data.ts`, `web/src/server_events_dispatch.js`, `web/templates/settings/organization_permissions_admin.hbs`, with the owner-only control; update `web/tests/` realm-setting fixtures (`web/tests/lib/example_settings.cjs`) and run `./tools/test-js-with-node`
- [X] T044 [US7] Implement the Import history panel in `web/src/settings_history_import.ts` and `web/templates/settings/history_import_admin.hbs` (layout of Export organization): list of imports, creation form (source, credentials, upload or link), preview view with exclusions, schedule control, link replacement, approval view at `/#organization/history-import/<id>` with Approve/Decline buttons, progress polling, announce button; register in `web/src/settings_org.ts`/`settings_data.ts`, add styles in `web/styles/settings.css`, hide the panel when the user cannot import or the feature is off (depends on T026, T030, T041)
- [X] T045 [US7] Node tests in `web/tests/settings_history_import.test.cjs` and a Puppeteer flow in `web/e2e-tests/history-import.test.ts` (create → preview → submit → approve)
- [ ] T046 [US7] Visually verify the panel with the `/visual-test` skill following `.claude/rules/ui-testing.md` (light and dark themes, narrow widths, long channel names, error and empty states) and fix any issues found
- [X] T047 [US7] Audit-trail tests in `zerver/tests/test_history_import_actions.py`: each lifecycle step logs the import id, approver and summary counts and never credentials (FR-031); disabled-server-switch and per-organization-flag behavior on Cloud vs self-hosted (FR-035)

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T048 [P] Write the help-center article `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx` after reading `docs/documentation/helpcenter.md` in full (FR-037)
- [X] T049 [P] Update `starlight_help/src/content/docs/import-from-slack.mdx`, `import-from-mattermost.mdx`, `import-from-microsoft-teams.mdx` and `import-from-rocketchat.mdx` to link to the new article instead of asking customers to email support for deletion (FR-037); update the "Who can import history" mention in the organization permissions help article if one exists
- [X] T050 [P] Operator docs for `HISTORY_IMPORT_ENABLED` and `HISTORY_IMPORT_ALLOWED_PRIVATE_NETWORKS` (`zulip.conf` `[history_import] allowed_private_hosts`, R3) in `docs/production/` and the corresponding puppet/`zulip.conf` plumbing
- [X] T051 Add a changelog entry in `docs/overview/changelog.md` (via the `/write-changelog` skill) for the feature
- [X] T052 Run the FR-038 regression suites (`test_slack_importer`, `test_mattermost_importer`, `test_microsoft_teams_importer`, `test_import_export`), `./tools/test-backend` for all `test_history_import_*` modules, `./tools/test-js-with-node`, and `./tools/lint`; confirm backend coverage is complete for the new modules
- [ ] T053 Run the quickstart.md manual scenarios 1–7 in `./tools/run-dev`, and finish with the `/self-review` checklist before suggesting a PR

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (10)**.
- Within Foundational: T005 (prep, first), T006 → T007 → T008 → T009; T010 → T011; T013 → T014; T012, T015, T016 are parallel once the models exist.

### User Story Dependencies

- **US1 (P1)**: after Foundational. MVP.
- **US2 (P1)**: after US1's engine (T017, T021); adds preview, approval, REST.
- **US3 (P2)**: after US2 (needs approved imports and the worker).
- **US4 (P2)**: after Foundational; extends `people.py` from US1 (T018), so sequence after US1. Independent of US2/US3.
- **US5 (P2)**: after US1 (extends `merge.py`); independent of US2–US4.
- **US6 (P3)**: after US1 and US2 (summary DMs use the owner-DM helpers).
- **US7 (P3)**: UI after US2/US3/US6 endpoints; T043 can start once T009 is done.

### Parallel Opportunities

- Setup: T002, T003, T004.
- Foundational: T012, T013, T015, T016 in parallel; T043 (settings UI) can run alongside any backend story after T009.
- After US1: US4 and US5 touch different files from US2/US3 (`people.py` and `merge.py` file download vs `views`/`actions`) and can run in parallel; take care with shared edits to `merge.py` (T027, T037, T040 — sequence these).

```text
# Example: Foundational parallel batch
Task: "Credentials in zerver/lib/history_import/credentials.py"            (T012)
Task: "Guarded downloader in zerver/lib/history_import/safe_download.py"   (T013)
Task: "Channel matching in zerver/lib/history_import/channels.py"          (T015)
Task: "Person matching in zerver/lib/history_import/people.py"             (T016)
```

---

## Commit grouping (plan.md "Commit sequence")

1. T005 prep refactor
2. T006–T009 realm setting (with migration, events, openapi, changelog, tests) and T043 UI portion may follow as its own commit
3. T010, T011 model, migration, audit-log types
4. T012, T013 credentials and guarded downloader with tests (T038 lands with US5)
5. T014, T022 archive handling and preview
6. T015–T020, T027, T034–T037, T039–T040 people/channel/merge engine, checkpointing and resume
7. T021, T023–T025, T030–T031, T041 (actions, worker, dispatcher, notifications)
8. T026, T028, T029, T032 REST API, openapi, changelog
9. T044–T046 settings UI and tests
10. T048–T051 help center and operator docs

Tasks listed above for later stories may be folded into the earlier commit that owns the same file, as long as every commit passes lint and tests on its own.

## Implementation Strategy

### MVP First

1. Phase 1 and 2.
2. Phase 3 (US1): the engine merges history under test.
3. Phase 4 (US2): owner approval is a launch condition (goal G5), so US1 alone is not shippable. The MVP for release is US1 + US2.
4. Validate with quickstart scenarios 1–2.

### Incremental Delivery

Add US3 (scheduling), US4 (people hardening, which must land before any release because of its security rules, even though it is P2), US5 (files), then US6, US7 and docs. Keep `HISTORY_IMPORT_ENABLED` off by default for self-hosted servers until 13.1.

## Notes

- Decisions made without live input: tasks include tests throughout (AGENTS.md requires it); plan.md's audit event range 231–237 is corrected to 231–238 per data-model.md; research.md's `ImportedSourceId` is `HistoryImportSourceId` per data-model.md.
- `[P]` tasks touch different files and have no unfinished dependencies.
- Never reference line numbers in comments or commit messages; follow `.claude/rules/*`.

## Implementation notes (decisions made without live input)

- Imported messages get new auto-assigned ids, so they sort after the
  messages already in a channel rather than interleaved by date
  (a deviation from the FR-022 wording); `date_sent` is preserved.
- A failed import wipes its credentials, so it cannot be retried
  without entering them again.
- The Mattermost `team_admin` role maps to Moderator and
  `system_admin` to Administrator, overriding the converter's default.
- T046 (visual check with `/visual-test`) and T053 (manual quickstart
  scenarios in `./tools/run-dev`) were not performed in this session;
  the panel is covered by node tests and an unrun Puppeteer flow
  (`web/e2e-tests/history-import.test.ts`).
- The `can_import_history_group` control is shown in the Permissions
  settings regardless of the server flag; the Import history panel is
  hidden unless the feature is enabled and the user may import.
