---

description: "Task list for History Import into an Existing Organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/rest-api.md, quickstart.md

**Tests**: Required. AGENTS.md mandates tests for all server changes (~100% backend coverage), so test tasks are included, written before the implementation they cover.

**Organization**: Tasks are grouped by user story. Paths follow the Zulip layout in plan.md. Per AGENTS.md, each task group below maps to a minimal coherent commit (see research.md R12 commit structure); lint (`./tools/lint`) and the relevant tests must pass per commit.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story (US1–US8) from spec.md
- Data-model citations use `data-model.md` + `Entity.field`

## Path Conventions

Backend in `zerver/` (lib in `zerver/lib/history_import/`), web app in `web/`, docs in `api_docs/`, `starlight_help/`, `docs/`. Tests in `zerver/tests/` and `web/tests/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, settings and sign-off gate

- [X] T001 Obtain maintainer sign-off on the open items in research.md ("Items needing maintainer sign-off": R1 re-keying, R7 Smokescreen bypass, R8 key derivation, migration review) and record the outcome at the end of research.md; do not start Phase 2 migrations or US1 ordering work before this
- [X] T002 [P] Create package skeleton `zerver/lib/history_import/__init__.py` plus empty module files `fetch.py`, `archive.py`, `preview.py`, `matching.py`, `merge.py`, `ordering.py`, `files.py`, `credentials.py` per plan.md
- [X] T003 [P] Add server settings `HISTORY_IMPORT_ENABLED`, `HISTORY_IMPORT_ENABLED_REALMS`, `HISTORY_IMPORT_MAX_RENUMBERED_MESSAGES` (default 2,000,000), `HISTORY_IMPORT_DENIED_NETWORKS` in `zproject/default_settings.py`; enable in `zproject/dev_settings.py`; Cloud-on / self-hosted-off defaults per FR-003; document in `zproject/prod_settings_template.py`
- [X] T004 [P] Add the `history_import` queue to `zerver/lib/queue.py` and `zproject/computed_settings.py` (queue registration) and create the worker stub `zerver/worker/history_import.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Group setting, model, audit types, credentials, hardened HTTP, archive reading, access control. Blocks all stories.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add `Realm.can_import_history_group` (data-model.md `Realm.can_import_history_group`; owners-only editable, default administrators, no nobody group) to `zerver/models/realms.py`, `zerver/lib/user_groups.py` permission-setting config, realm settings API/event schema (`zerver/lib/events.py`, `zerver/actions/realm_settings.py`, `zerver/views/realm.py`), `zerver/openapi/zulip.yaml`, and `zerver/tests/test_realm.py`; schema migration in `zerver/migrations/` following `docs/subsystems/schema-migrations.md`
- [X] T006 Create the `HistoryImport` model in `zerver/models/history_imports.py` with fields `HistoryImport.source`, `HistoryImport.status`, `HistoryImport.archive_kind`, `HistoryImport.archive_fingerprint`, `HistoryImport.encrypted_credentials`, `HistoryImport.channel_decisions`, `HistoryImport.scheduled_start`, `HistoryImport.preview`, `HistoryImport.progress`, `HistoryImport.summary`, `HistoryImport.failure_reason` and the remaining columns from data-model.md; add the partial unique index on `(realm)` for active statuses and the `(status, scheduled_start)` index; re-export in `zerver/models/__init__.py`; migration `zerver/migrations/08xx_historyimport.py` (depends on T005's migration)
- [X] T007 [P] Add `REALM_HISTORY_IMPORT_CREATED/_SUBMITTED/_APPROVED/_DECLINED/_STARTED/_COMPLETED/_FAILED/_CANCELLED` event types to `zerver/models/realm_audit_logs.py` (include in T006's migration state if needed; `extra_data` per data-model.md "Changes to existing models")
- [X] T008 [P] Write `zerver/tests/test_history_import_credentials.py` then implement `zerver/lib/history_import/credentials.py` (Fernet with HKDF key from `SECRET_KEY`+realm id+import id; encrypt/decrypt/delete; never log) for `HistoryImport.encrypted_credentials`
- [X] T009 [P] Write `zerver/tests/test_history_import_fetch.py` (loopback/link-local/metadata/IPv4-mapped IPv6 denied, private ranges allowed, https-only for archive links, redirect revalidation max 5, DNS-rebinding pin, credential allowlist, 120 s timeout, 3 retries with backoff) then implement `zerver/lib/history_import/fetch.py` per research.md R7
- [X] T010 [P] Write tests then implement `RangeRequestFile` and `ArchiveSource` (upload | link, central-directory TOC, metadata reads, fingerprint per R6 for `HistoryImport.archive_fingerprint`, clear errors for no `Accept-Ranges`, wrong-source, truncated, password-protected archives) in `zerver/lib/history_import/archive.py` and `zerver/tests/test_history_import_archive.py`
- [X] T011 Write tests then implement access helpers (server switch + realm allowlist, `can_import_history_group` membership or owner, re-evaluated per call) in `zerver/lib/history_import/__init__.py`/`zerver/actions/history_import.py`, covering FR-002, FR-003, FR-004; tests in `zerver/tests/test_history_import_permissions.py`
- [X] T012 Implement the state-machine skeleton in `zerver/actions/history_import.py`: transition functions using `select_for_update` for the `HistoryImport.status` transitions in data-model.md, with audit logging (T007) and credential clearing (T008) on terminal states; tests in `zerver/tests/test_history_import_actions.py`
- [X] T013 [P] Add pluggable file-fetcher and metadata-only entry points (no behavior change for the existing flow) in `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py`, `zerver/data_import/microsoft_teams.py` with regression tests in the existing data-import test modules

**Checkpoint**: Foundation ready; user stories can begin

---

## Phase 3: User Story 1 - Merge a source workspace's history into the live organization (Priority: P1) 🎯 MVP

**Goal**: Channels, DMs, people, messages and subscriptions from a source export are merged into an existing realm, chronologically ordered, silent and unmarked.

**Independent Test**: In a realm with existing channels and DMs, run the merge on small Slack, Mattermost and Teams fixtures; verify channels, DMs, senders, timestamps, topics, subscriptions, reactions, and that pre-existing content is unchanged (spec US1 scenarios 1–7; quickstart steps 1).

### Tests for User Story 1

- [X] T014 [P] [US1] Write `zerver/tests/test_history_import_matching.py` for channel matching by case-insensitive name, create-vs-merge, merged channel keeps settings, name collisions/invalid/over-length names (R4), DM recipient resolution joining existing conversations (R5)
- [X] T015 [P] [US1] Write `zerver/tests/test_history_import_ordering.py`: imported messages interleave chronologically with existing messages by `(date_sent, original id)`, tail re-keying repoints every table from `Message._meta.related_objects`, the test fails when an uncovered FK to `Message` is added, tail cap `HISTORY_IMPORT_MAX_RENUMBERED_MESSAGES` is enforced, resume is idempotent
- [X] T016 [P] [US1] Write `zerver/tests/test_history_import.py` end-to-end merge tests per source fixture (`zerver/tests/fixtures/{slack,mattermost,microsoft_teams}_fixtures`): senders/timestamps, topic rules (`imported from <source>`), current-vs-former subscribers, reactions/custom emoji (existing emoji kept on collision, FR-032), pins/stars, search indexing (R2), and that pre-existing data is untouched (SC-007)
- [X] T017 [P] [US1] Write silence tests in `zerver/tests/test_history_import.py`: no `UserMessage` unread, no mention/wildcard/alert-word flags, no emails/push/events enqueued, no edit history, no "Imported" marker (FR-030, FR-031, SC-008)

### Implementation for User Story 1

- [X] T018 [P] [US1] Implement channel and DM-recipient matching in `zerver/lib/history_import/matching.py` (R4, R5)
- [X] T019 [P] [US1] Implement chronological ID allocation and batched, resumable tail re-keying in `zerver/lib/history_import/ordering.py` (R1); emit a client reload event after the run
- [X] T020 [US1] Implement the merge run in `zerver/lib/history_import/merge.py`: channels (create/merge without changing settings), subscriptions of current members only without notifications (R4), silent read `Message`/`UserMessage` bulk insert (R2), reactions/emoji/pins/stars, checkpointed batches in `HistoryImport.progress` with `ON CONFLICT DO NOTHING` (R10, FR-038); uses T018, T019
- [X] T021 [US1] Implement the `run` phase of `zerver/worker/history_import.py` (status check under lock so an import is never applied twice, 2-per-server cap via advisory lock with delayed re-queue, FR-039) and wire `merge.py` through `zerver/actions/history_import.py`
- [X] T022 [US1] Add a minimal creation path (`POST /json/history_imports`, `GET /json/history_imports/{id}`) in `zerver/views/history_import.py` and `zerver/urls.py` using T011/T012, enough to exercise the run from the API in tests; extended in later stories

**Checkpoint**: US1 is functional and testable independently (MVP)

---

## Phase 4: User Story 2 - Preview, exclusions and scheduling before anything is written (Priority: P1)

**Goal**: Background preview, channel exclusions/privacy decisions, and scheduled start.

**Independent Test**: Create an import from a link and an upload; preview appears and notifies; figures match archive and realm; exclusions skip channels, messages and files; schedule is honored (spec US2; quickstart 1).

### Tests for User Story 2

- [X] T023 [P] [US2] Write `zerver/tests/test_history_import_preview.py`: every `Preview` key in data-model.md, privacy-mismatch flags in both directions, collision/name adjustments, realm-limit warnings, link archive never copied (only TOC + metadata reads), preview failure path with notification
- [X] T024 [P] [US2] Write tests in `zerver/tests/test_history_import_actions.py` for `HistoryImport.channel_decisions` validation (`include|exclude|merge|rename`, `rename` validated by `check_stream_name`), submission blocked until each mismatch has a decision (FR-013), excluded channels skipped entirely in a run, past `HistoryImport.scheduled_start` treated as as-soon-as-approved, scheduler picks due approved imports only (FR-016)

### Implementation for User Story 2

- [X] T025 [US2] Implement `zerver/lib/history_import/preview.py` (Preview JSON stored in `HistoryImport.preview`, including `renumber_tail_size` from `ordering.py`) and the `preview` branch of `zerver/worker/history_import.py` (status `previewing` → `ready`/`preview_failed`, manager notification via Notification Bot)
- [X] T026 [US2] Implement `PATCH /json/history_imports/{id}` (`channel_decisions`, `scheduled_start`) and `POST /json/history_imports/{id}/submit` validation in `zerver/views/history_import.py` and `zerver/actions/history_import.py`; apply exclusions/decisions in `merge.py` and `matching.py`
- [X] T027 [US2] Implement the minute-tick scheduler that enqueues due approved imports (`scheduled_jobs` pattern, R9) in `zerver/worker/history_import.py` / `scripts/`/cron entry used by existing scheduled jobs, with tests

**Checkpoint**: US1 and US2 work independently

---

## Phase 5: User Story 3 - Owner approval for imports started by non-owners (Priority: P1)

**Goal**: Non-owner submissions need owner approval; owner submissions skip it.

**Independent Test**: Submit as a non-owner administrator; all owners are DM'd; no run before approval; approve/decline/refusal paths; owner import skips approval (spec US3).

### Tests for User Story 3

- [X] T028 [P] [US3] Write approval tests in `zerver/tests/test_history_import_actions.py`: owner DMs with summary and link to `/#organization/history-imports/{id}` (R11), approve records approver/time, decline discards credentials, non-owner (including the creator) refused, owner submit goes `ready → approved`, run never starts unapproved/declined/cancelled (FR-018), cancel rules (FR-017: creator before approval, owners until run starts, none once running), no-reachable-owner surfaced to the manager
- [X] T029 [P] [US3] Write view tests in `zerver/tests/test_history_import_views.py` for `submit`, `approve`, `decline`, `cancel` in contracts/rest-api.md including error codes such as `HISTORY_IMPORT_RUNNING`

### Implementation for User Story 3

- [X] T030 [US3] Implement submit/approve/decline/cancel actions and the owner Notification Bot DMs in `zerver/actions/history_import.py` (reuse the `send_group_direct_message_to_admins` pattern)
- [X] T031 [US3] Add the `submit`, `approve`, `decline`, `cancel` endpoints to `zerver/views/history_import.py` and `zerver/urls.py`

**Checkpoint**: US1–US3 independently functional

---

## Phase 6: User Story 4 - People are matched, created and kept in sync with offboarding (Priority: P2)

**Goal**: Email matching, new account creation, raise-only roles, deactivation rules.

**Independent Test**: Import an export with matched, unmatched, source-deactivated and Zulip-deactivated people and varied roles; verify accounts, roles, status, no invitation emails (spec US4).

### Tests for User Story 4

- [X] T032 [P] [US4] Write `zerver/tests/test_history_import_people.py`: case-insensitive match on `delivery_email`, new active/deactivated accounts with no password and no invitation email, matched accounts keep name/avatar/timezone/settings/status, Zulip-deactivated users stay deactivated with no role raise and no subscriptions but attributed messages, raise-only role via explicit rank table for every FR-021 mapping, duplicate emails within export, missing email, bot/deactivated email matches, name/email collisions within a run, unknown-author placeholder (R3), role increases listed in the preview

### Implementation for User Story 4

- [X] T033 [US4] Implement people matching, account creation, rank-based role merge and the role mapping table in `zerver/lib/history_import/matching.py` and `merge.py` (R3, FR-019–FR-023), as system actions with no notifications (FR-037)
- [X] T034 [US4] Add `people_matched`, `people_new`, `role_increases` to `zerver/lib/history_import/preview.py`
- [X] T035 [US4] Implement `POST /json/history_imports/{id}/welcome` (FR-024, manual only, after completion, only to newly created accounts) in `zerver/views/history_import.py` and `zerver/actions/history_import.py` with tests in `zerver/tests/test_history_import_views.py`

**Checkpoint**: US1–US4 independently functional

---

## Phase 7: User Story 5 - Files are preserved, including from the customer's own hosts (Priority: P2)

**Goal**: Download files from any permitted host, store as uploads owned by the sender, report failures without failing the run.

**Independent Test**: Export with files on the source host, a customer host and an unreachable host; first two stored, third reported (spec US5; quickstart 3).

### Tests for User Story 5

- [X] T036 [P] [US5] Write `zerver/tests/test_history_import_files.py`: Slack token sent only to source-allowlisted hosts and never on cross-host redirects (FR-034), customer/private-network hosts fetched without credentials, loopback and metadata endpoints refused and reported, 3 retries with backoff then listed in `HistoryImport.summary` `failed_files[]` with original link kept, 8 parallel workers, uploads owned by the message sender

### Implementation for User Story 5

- [X] T037 [US5] Implement `zerver/lib/history_import/files.py` using `fetch.py` (token scoping, retries, 8-worker pool, `file_count` for preview) and integrate into the run's "downloading files" phase and message link rewriting in `merge.py`

**Checkpoint**: US5 independently verified

---

## Phase 8: User Story 6 - Very large archives by link, with link renewal (Priority: P2)

**Goal**: Link archives without copying, and link renewal that preserves preview/approval/schedule.

**Independent Test**: Create from a link, expire it, update it with the same archive (kept) and a different archive (rejected) (spec US6; quickstart 4).

### Tests for User Story 6

- [X] T038 [P] [US6] Write tests in `zerver/tests/test_history_import_views.py` and `test_history_import_archive.py`: link over upload cap accepted, no setup copy, run streams the archive at start, link update with matching `HistoryImport.archive_fingerprint` keeps preview/approval/schedule, mismatch rejected, non-https/SSRF/redirect rejected with a clear message, update/schedule change refused with `HISTORY_IMPORT_RUNNING` once running, API responses never expose credentials or the archive URL query string

### Implementation for User Story 6

- [X] T039 [US6] Add `archive_url` handling to `POST` and `PATCH /json/history_imports` (validation via `fetch.py`, fingerprint check via `archive.py`) and the run-start "downloading archive" streaming phase to local temp storage

**Checkpoint**: US6 independently verified

---

## Phase 9: User Story 7 - Progress, completion summary and audit trail (Priority: P3)

**Goal**: Phase progress, completion/failure DMs, summary and complete audit log.

**Independent Test**: Run an import; observe progress events; check summary DMs and audit entries (spec US7).

### Tests for User Story 7

- [X] T040 [P] [US7] Write tests in `zerver/tests/test_history_import_actions.py` for progress counts by phase, `history_import` events to managers/owners, completion/failure/cancellation DMs to the manager and every owner, summary keys per data-model.md "Completion Summary" including `org_state_differences[]` when org state changed between preview and run, and one audit-log entry per lifecycle event with import ID, actor/approver and counts (FR-044); resume after worker kill creates no duplicates (quickstart 5)

### Implementation for User Story 7

- [X] T041 [US7] Implement progress reporting, `history_import` events (`zerver/lib/events.py`, `zerver/tornado/`, event schema in `zerver/lib/event_schema.py`), summary building, completion/failure DMs, and structured phase-timing/converter-warning/per-file-failure logging in `zerver/actions/history_import.py`, `zerver/worker/history_import.py`, `merge.py`
- [X] T042 [US7] Implement the resume path (`failed → running`) and run-time realm-limit and archived-channel checks (fail before writing when limits would be exceeded) in `merge.py` and `zerver/actions/history_import.py`

**Checkpoint**: US7 independently verified

---

## Phase 10: User Story 8 - Controlling who can import (Priority: P3)

**Goal**: Group-based access, owners-only group editing, server switch; web UI.

**Independent Test**: Change the group, verify access; toggle the server setting (spec US8; quickstart 6).

### Tests for User Story 8

- [X] T043 [P] [US8] Write backend tests in `zerver/tests/test_history_import_permissions.py`: ordinary member denied page and all endpoints, administrator loses access (including to own in-progress import) after removal from the group, non-owner cannot change `Realm.can_import_history_group`, server switch off makes endpoints unavailable, `GET /register` returns `realm_can_import_history_group`
- [ ] T044 [P] [US8] Write node tests in `web/tests/` for the Import history panel (list, start-import flow, preview decisions, approve/decline buttons visibility by role) and the permissions setting

### Implementation for User Story 8

- [X] T045 [US8] Add the "Who can import history" group setting to Organization permissions in `web/src/settings_config.ts`, `web/src/settings_org.ts` and `web/templates/settings/organization_permissions_admin.hbs` (owners only)
- [X] T046 [US8] Build the "Import history" settings panel modeled on "Export organization": `web/src/history_import_ui.ts`, `web/templates/settings/admin_history_import_list.hbs`, `web/templates/settings/history_import_*.hbs`, `web/styles/`; hidden when unavailable; live updates from `history_import` events; times shown in the viewer's time zone; follow `.claude/rules/frontend.md`, `.claude/rules/css.md`, `.claude/rules/ui-testing.md`
- [ ] T047 [US8] Visually verify the panel in all states, themes and narrow widths using `.claude/skills/visual-test/SKILL.md`

**Checkpoint**: All user stories independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T048 [P] Add `GET /history_imports`, `POST/PATCH/...` endpoint definitions to `zerver/openapi/zulip.yaml` per contracts/rest-api.md and pass `zerver.tests.test_openapi`; write the API changelog via `tools/create-api-changelog` in `api_docs/unmerged.d/` following `.claude/rules/api-changelog.md`, plus `zerver/openapi/python_examples.py` entries if required
- [X] T049 [P] Write the help center article `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx` and update the four existing import-from-* articles to link to it (FR-045); read `docs/documentation/helpcenter.md` first and document the unknown-author attribution behavior
- [X] T050 [P] Update developer docs `docs/subsystems/export-and-import.md` (merge importer, re-keying, fetch safety model, credentials)
- [X] T051 Add a test that enumerates `Message._meta.related_objects` against the re-keying list (guard for future FKs) if not already covered by T015, and a scale sanity check of batch sizes/locking for FR-042 (small transactions, no long table locks)
- [X] T052 Run `./tools/lint`, `./tools/test-backend zerver.tests.test_history_import*` `zerver.tests.test_openapi`, `./tools/test-js-with-node`, then the manual quickstart.md steps 1–6
- [ ] T053 Run the `/self-review` checklist (`.claude/skills/self-review/SKILL.md`) and fix findings before proposing a PR

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (11)**
- T001 gates migrations (T005, T006) and ordering (T019)
- T006 depends on T005 (migration order); T012 depends on T006–T008; T011 depends on T005

### User Story Dependencies

- **US1 (P1)**: after Phase 2; MVP; no other story dependencies
- **US2 (P1)**: after Phase 2; builds on US1's `merge.py`/`matching.py` for exclusions (T026) but preview (T025) is independent
- **US3 (P1)**: after Phase 2; requires submit from T026 (US2)
- **US4 (P2)**: after US1 (extends `matching.py`/`merge.py`; US1 uses a basic mapping so tests remain independent)
- **US5 (P2)**: after US1 (hooks into `merge.py`); needs T009
- **US6 (P2)**: after T022 and T010
- **US7 (P3)**: after US1; progress/events integrate with US2/US3 actions
- **US8 (P3)**: backend permissions exist from T011; UI after US2/US3 endpoints

### Within Each Story

- Tests first (must fail), then libs, then actions, then views; commit when lint and tests pass

### Parallel Opportunities

- Setup T002–T004; Foundational T007–T010, T013 in parallel (different files)
- US1 tests T014–T017 together; T018 and T019 together
- After Phase 2, US4/US5/US6 can proceed in parallel with US2/US3 by different developers
- Polish T048–T050 in parallel

---

## Parallel Example: User Story 1

```bash
Task: "Write zerver/tests/test_history_import_matching.py (T014)"
Task: "Write zerver/tests/test_history_import_ordering.py (T015)"
Task: "Implement matching.py (T018)"
Task: "Implement ordering.py (T019)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 (including sign-off T001) and Phase 2
2. Phase 3 (US1); STOP and validate with the fixtures
3. US1 alone is not safe to ship to customers without US2/US3 (preview and approval, goal G5); treat the P1 trio (US1–US3) as the shippable MVP

### Incremental Delivery

1. Foundation → US1 → US2 → US3 (P1 MVP, design-partner release)
2. US4, US5, US6 (P2) → US7, US8 (P3) → Polish
3. Each story is added without breaking earlier stories

---

## Notes

- Constraints on `HistoryImport` and `Realm.can_import_history_group` fields are defined only in data-model.md and are cited, not restated
- Commits follow research.md R12 order; keep code moves separate from changes
- Avoid line-number references in comments and commit messages
