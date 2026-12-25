---

description: "Task list for Compliance Export & eDiscovery"
---

# Tasks: Compliance Export & eDiscovery

**Input**: Design documents from `/specs/001-compliance-export-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/compliance-api.md, quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but `AGENTS.md` requires tests in the same commit as every server change (100% backend coverage; test style per `.claude/rules/testing.md`). Test tasks are therefore listed before the implementation they cover. Per research.md R-12, each Zulip commit must be independently green, so a story's tests and implementation land together.

**Organization**: Tasks are grouped by user story. Priority order is US1, US2, US3, US6 (all P1), then US4, US5 (P2), then US7 (P3). Story numbers follow spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1..US7)
- Entity fields are cited as `data-model.md` `Entity.field`; the constraint itself lives only in data-model.md.

## Path Conventions

Single Django project (see plan.md "Source Code"): models in `zerver/models/`, helpers in `zerver/lib/compliance/`, actions in `zerver/actions/`, views in `zerver/views/`, workers in `zerver/worker/`, tests in `zerver/tests/`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server gate, settings and package skeleton.

- [ ] T001 Add `ZULIP_COMPLIANCE_EXPORT_ENABLED = False`, `COMPLIANCE_APPROVED_INTERNAL_ENDPOINTS = []`, `COMPLIANCE_DOWNLOAD_LINK_TTL` (15 min) and `COMPLIANCE_BUNDLE_RETENTION_DAYS = 30` to `zproject/default_settings.py`, and enable the flag in `zproject/dev_settings.py` (research.md R-2, R-9)
- [ ] T002 [P] Register a new `compliance_encryption_key` secret (generated in dev, read via `get_secret`) in `zproject/config.py`/`zproject/computed_settings.py` and `scripts/setup/generate_secrets.py` (research.md R-8)
- [ ] T003 [P] Create the package `zerver/lib/compliance/__init__.py` per plan.md structure

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, role gate and audit recorder that every story depends on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T004 Add `Realm.can_manage_compliance_group` (`GroupPermissionSetting`, owners-only editable, empty system group default, `allow_nobody_group=True`) to `zerver/models/realms.py`, citing `data-model.md` `Realm.can_manage_compliance_group`; wire it into realm-setting plumbing (`zerver/lib/user_groups.py`/`zerver/actions/realm_settings.py`, `zerver/views/realm.py`, `zerver/lib/events.py`, `zerver/openapi/zulip.yaml` realm property lists) following existing group-setting patterns found by `git grep`
- [ ] T005 Create `zerver/models/compliance.py` with `ComplianceHold`, `HoldCustodian`, `ComplianceDestination`, `ComplianceExportJob`, `ComplianceDelivery`, `ComplianceToken`, `ComplianceAuditEntry`; cite `data-model.md` `ComplianceHold.matter_id`, `ComplianceHold.date_released`, `HoldCustodian.user`, `ComplianceDestination.kind`, `ComplianceDestination.encrypted_credentials`, `ComplianceExportJob.state`, `ComplianceExportJob.scope_custodian_ids`, `ComplianceExportJob.scope_date_start`, `ComplianceExportJob.scope_date_end`, `ComplianceExportJob.scope_channel_ids`, `ComplianceExportJob.schedule_interval_days`, `ComplianceExportJob.last_exported_message_id`, `ComplianceExportJob.date_expires`, `ComplianceDelivery.state`, `ComplianceDelivery.attempt_count`, `ComplianceToken.token_hash`, `ComplianceAuditEntry.event_type` (no FKs on the audit table); export them from `zerver/models/__init__.py`
- [ ] T006 Add `RealmExport.EXPORT_COMPLIANCE` export type in `zerver/models/realm_exports.py` (research.md R-4)
- [ ] T007 Write the single migration `zerver/migrations/08xx_compliance_*.py` (use `./tools/renumber-migrations` conventions): tables from T005, the realm column from T004, and the Postgres trigger forbidding UPDATE/DELETE/TRUNCATE on the audit table (`data-model.md` `ComplianceAuditEntry`; research.md R-11). Depends on T004–T006
- [ ] T008 [P] Implement `record_compliance_audit` in `zerver/lib/compliance/audit.py` plus the credential-free `destination_for_audit` serializer, citing `data-model.md` `ComplianceAuditEntry.destination` and `ComplianceAuditEntry.scope`
- [ ] T009 Implement `require_compliance_operator` in `zerver/lib/compliance/permissions.py`: checks the server flag and group membership via `can_manage_compliance_group`, raises one uniform 404-style error for flag-off/wrong-realm/non-member, and records `access_denied` via T008 (research.md R-1, R-11). Depends on T008
- [ ] T010 [P] Add the compliance views module skeleton `zerver/views/compliance.py` and the `/api/v1/compliance/` and `/json/compliance/` route group in `zproject/urls.py` (empty route table filled by later stories)
- [ ] T011 [P] Run `./tools/test-backend` for migration checks (`test_migrations`, `test_models` style) and `./tools/lint` mypy over new modules; fix typing/lint failures in files from T004–T010

**Checkpoint**: Foundation ready — user stories can begin.

---

## Phase 3: User Story 1 - Grant a separate compliance operator role (Priority: P1) 🎯 MVP

**Goal**: Owners designate compliance operators who gain no other admin power.

**Independent Test**: Assign a non-admin to the group; they reach a compliance endpoint but cannot change realm settings; owner-not-in-group, non-members, and operators editing the group are denied; flag off denies everyone.

### Tests for User Story 1

- [ ] T012 [P] [US1] Write `zerver/tests/test_compliance_permissions.py` covering all five acceptance scenarios (empty default denies owner; owner assigns member; operator cannot act as admin; operator and admin cannot change the group, only owners; flag off), plus uniform denial output and the `access_denied` audit entry

### Implementation for User Story 1

- [ ] T013 [US1] Enforce owner-only changes to `can_manage_compliance_group` in `zerver/views/realm.py` / `zerver/actions/realm_settings.py` (research.md R-1), citing `data-model.md` `Realm.can_manage_compliance_group`
- [ ] T014 [US1] Add a minimal read-only `GET /compliance/holds` route returning an empty list, guarded by `require_compliance_operator`, in `zerver/views/compliance.py` and `zproject/urls.py`, so the role is reachable end to end (replaced by the real list in US2)

**Checkpoint**: US1 fully testable independently.

---

## Phase 4: User Story 2 - Place and release a legal hold (Priority: P1)

**Goal**: Holds preserve custodians' messages against deletion and retention while leaving non-held users unchanged, invisibly to custodians.

**Independent Test**: Hold a custodian; delete messages and run retention; held messages remain, others are archived; release restores ordinary behavior; audit shows both events.

### Tests for User Story 2

- [ ] T015 [P] [US2] Write `zerver/tests/test_compliance_holds.py`: create/release/list, overlapping holds (release one keeps preservation), sender and DM/huddle coverage, `do_delete_messages`, `do_delete_messages_by_sender`, `archive_messages` retention, `clean_archived_data`, non-held users unchanged, deactivated custodian, and that no event/serializer exposes holds (FR-009)
- [ ] T016 [P] [US2] Write account-deletion tests in `zerver/tests/test_compliance_holds.py` for `do_delete_user` and `do_delete_user_preserving_messages` blocked under hold, `deletion_blocked` audit entry, and unblocked after release
- [ ] T017 [P] [US2] Add a test that enumerates `Message` deletion call sites (research.md R-3 risk) in `zerver/tests/test_compliance_holds.py`

### Implementation for User Story 2

- [ ] T018 [P] [US2] Implement `get_held_message_ids(realm, ids)` and the held-users helper in `zerver/lib/compliance/holds.py`, using `data-model.md` `HoldCustodian.user` and `ComplianceHold.date_released` (active ⇔ not released); at most one indexed query per batch; honored even when the server flag is off (research.md R-2)
- [ ] T019 [US2] Exclude held ids in `move_messages_to_archive`, retention selection queries, and `clean_archived_data` in `zerver/lib/retention.py` (research.md R-3). Depends on T018
- [ ] T020 [US2] Make callers that notify clients of deletion skip held ids (`zerver/actions/message_delete.py` and related) so clients are not told held messages vanished; run the `git grep` audit of other deletion paths recorded in R-3 and route any bypass through the choke point
- [ ] T021 [US2] Implement `do_create_hold`, `do_release_hold`, and hold listing in `zerver/actions/compliance.py` with same-realm custodian validation, `data-model.md` `ComplianceHold.matter_id` handling, and `hold_placed`/`hold_released` audit entries (placement time recorded per Edge Cases)
- [ ] T022 [US2] Implement `POST /holds`, `GET /holds`, `POST /holds/{id}/release` in `zerver/views/compliance.py` (replacing T014's placeholder) and `zproject/urls.py`; lookups by `(realm_id, id)` with uniform denial
- [ ] T023 [US2] Block `do_delete_user` and `do_delete_user_preserving_messages` for held custodians in `zerver/actions/users.py` (FR-011), recording `deletion_blocked` via `zerver/lib/compliance/audit.py`; deactivation remains allowed
- [ ] T024 [US2] Add explicit-hold-state-free guarantees: verify no hold field appears in `zerver/lib/events.py`, `zerver/lib/message.py` or user-facing serializers (covered by T015 assertions)

**Checkpoint**: US1 and US2 work independently.

---

## Phase 5: User Story 3 - Run a scoped, complete eDiscovery export (Priority: P1)

**Goal**: A scoped, consent-independent, secret-free, complete export that fails or is marked incomplete rather than silently omitting content.

**Independent Test**: Realm with public/private channels and DMs, non-consenting custodian: export includes all in-scope and no out-of-scope content, no secrets, loads into a clean instance; a missing attachment yields `INCOMPLETE`.

### Tests for User Story 3

- [ ] T025 [P] [US3] Write `zerver/tests/test_compliance_export.py`: scope selection (date range inclusive both ends, default channel set, explicit channel set, whole conversation for intelligibility, minimal other-participant user records), consent bypass, empty-result export, cross-realm and invalid scope rejection (empty custodians, inverted range), citing `data-model.md` `ComplianceExportJob.scope_custodian_ids`, `ComplianceExportJob.scope_date_start`, `ComplianceExportJob.scope_date_end`, `ComplianceExportJob.scope_channel_ids`
- [ ] T026 [P] [US3] In `zerver/tests/test_compliance_export.py` add secrets-denylist test (api_key, password, tokens, sessions, bot API keys, push device tokens, integration URLs with keys, destination credentials) over the whole bundle, completeness/state tests (missing attachment → `INCOMPLETE` with `missing_items`, failed chunk → `FAILED`, never `SUCCEEDED`), and an export-then-import round trip into a clean realm

### Implementation for User Story 3

- [ ] T027 [P] [US3] Implement scope validation and message selection in `zerver/lib/compliance/scope.py` (same-realm users/channels, non-empty custodians, start ≤ end, participation per spec Assumptions), citing `data-model.md` `ComplianceExportJob.scope_custodian_ids`, `ComplianceExportJob.scope_date_start`, `ComplianceExportJob.scope_date_end`, `ComplianceExportJob.scope_channel_ids`
- [ ] T028 [US3] Extend `zerver/lib/export.py` (`do_export_realm`, `export_realm_wrapper`) with the `EXPORT_COMPLIANCE` type: optional `ComplianceScope` (custodian ids, dates, channel ids, min-message-id watermark), consent-set bypass for in-scope data only, scope-filtered message/reaction/edit-history/attachment/user-record export, and a completeness report from export stats (research.md R-4, FR-019). Depends on T027
- [ ] T029 [US3] Audit secret-bearing tables and fields in `zerver/lib/export.py` (`EXCLUDED_USER_PROFILE_FIELDS`, bot/push/session/integration data) and extend exclusions so T026 passes
- [ ] T030 [US3] Create the `compliance_export` queue and worker in `zerver/worker/compliance_export.py` (register in `zerver/lib/queue.py`/`zproject/computed_settings.py` queue lists and `puppet` worker config per `git grep deferred_work`); state transitions `REQUESTED → STARTED → SUCCEEDED|INCOMPLETE|FAILED` per `data-model.md` `ComplianceExportJob.state`; no-op when the flag is off
- [ ] T031 [US3] Implement `do_create_export` in `zerver/actions/compliance.py` creating the `ComplianceExportJob` + 1:1 `RealmExport`, `data-model.md` `ComplianceExportJob.date_expires`, enqueueing the worker, and writing an `export_created` audit entry (and `export_failed` on failure)
- [ ] T032 [US3] Implement `POST /exports` and `GET /exports/{id}` (status, completeness report) in `zerver/views/compliance.py` and `zproject/urls.py`, with uniform denial for foreign/unknown ids and credential-free output
- [ ] T033 [US3] Enforce S3 server-side encryption on bundle upload and mode 0600 for local uploads in `zerver/lib/upload/` for compliance bundles (research.md R-9; flagged R-13 for maintainer review)

**Checkpoint**: US1–US3 independently functional (status read via API).

---

## Phase 6: User Story 6 - Audit every compliance action (Priority: P1)

**Goal**: Operators (and through them auditors) can read a complete, immutable, filterable, exportable trail.

**Independent Test**: Perform each action type, read `/audit`, confirm one entry per action with required fields, denials recorded, and that update/delete are rejected by the database.

### Tests for User Story 6

- [ ] T034 [P] [US6] Write `zerver/tests/test_compliance_audit.py`: one entry per action type with actor, matter, scope, destination, time; denial entries; DB-level UPDATE/DELETE/TRUNCATE rejected by the trigger; entries survive job/hold/token/user deletion; visibility only to operators (custodians and owners-not-in-group see none); filters (`event_type`, `matter_id`, `since`, `exclude_routine`, `group_by`), cursor pagination, `format=csv|json`

### Implementation for User Story 6

- [ ] T035 [US6] Implement the audit read query (filters, `routine` grouping, cursor pagination) in `zerver/lib/compliance/audit.py` citing `data-model.md` `ComplianceAuditEntry.event_type`
- [ ] T036 [US6] Implement `GET /audit` with `format=json|csv` in `zerver/views/compliance.py` and `zproject/urls.py`; ensure no Django admin or other write path exists for the table (research.md R-11)
- [ ] T037 [US6] Verify every earlier action (hold, export, denial, deletion-blocked) emits an entry with all required fields; fix gaps in `zerver/actions/compliance.py`

**Checkpoint**: All P1 stories complete.

---

## Phase 7: User Story 4 - Deliver exports to a customer destination (Priority: P2)

**Goal**: Webhook or S3-compatible delivery, one-off or scheduled, SSRF-safe with protected credentials.

**Independent Test**: Deliver to a test S3-compatible store and a webhook receiver; forced transient failure retries with backoff; `http://` and unapproved private addresses are rejected; scheduled runs have no gaps or duplicates; credentials never appear in outputs.

### Tests for User Story 4

- [ ] T038 [P] [US4] Write `zerver/tests/test_compliance_delivery.py`: destination validation (non-HTTPS webhook, private/loopback/metadata ranges, approved `host:port`, DNS rebinding pin, redirects not followed), webhook payload content (no message content), S3-compatible upload with path-style addressing, backoff schedule and max 5 attempts ending `DELIVERED` or `DELIVERY_FAILED`, citing `data-model.md` `ComplianceDelivery.state` and `ComplianceDelivery.attempt_count`
- [ ] T039 [P] [US4] In `zerver/tests/test_compliance_delivery.py` add scheduled-export tests (watermark advances only on success, no gaps or duplicates across runs, `data-model.md` `ComplianceExportJob.last_exported_message_id`) and a credential-leak test across API responses, logs, error messages, and audit entries

### Implementation for User Story 4

- [ ] T040 [P] [US4] Implement destination SSRF policy and Fernet credential encryption in `zerver/lib/compliance/destinations.py` (re-validate at delivery, IP pinning, scrubbed errors), citing `data-model.md` `ComplianceDestination.kind` and `ComplianceDestination.encrypted_credentials`
- [ ] T041 [P] [US4] Implement webhook and S3-compatible delivery with exponential backoff (1m, 5m, 30m, 2h, 12h; max 5) in `zerver/lib/compliance/delivery.py`, using the Smokescreen proxy settings where configured (research.md R-6, R-8)
- [ ] T042 [US4] Add the `compliance_delivery` queue and worker to `zerver/worker/compliance_export.py` with queue registration as in T030; set `DELIVERY_PENDING`/`DELIVERED`/`DELIVERY_FAILED` and write `export_delivered`/`export_failed` audit entries
- [ ] T043 [US4] Accept `destination` and `schedule_interval_days` in `do_create_export` and `POST /exports` (`zerver/actions/compliance.py`, `zerver/views/compliance.py`), citing `data-model.md` `ComplianceExportJob.schedule_interval_days`; return credential-free output
- [ ] T044 [US4] Implement incremental scheduled-run selection (`id > last_exported_message_id AND id <= max id at run start`) in `zerver/lib/compliance/scope.py` and `zerver/lib/export.py` (research.md R-7)
- [ ] T045 [US4] Create `zerver/management/commands/run_compliance_schedules.py` to enqueue scheduled runs, due delivery retries and bundle expiry (`export_expired` audit); add the cron entry in `puppet/zulip/manifests/` (flagged R-13)

**Checkpoint**: US4 independently functional.

---

## Phase 8: User Story 5 - Manage export jobs and download bundles (Priority: P2)

**Goal**: List, view, download via short-lived link, delete, and expire bundles.

**Independent Test**: List shows only own-realm jobs; download link works then expires; foreign/unauthorized ids get identical errors; delete removes bundle but keeps audit; expiry marks `EXPIRED`.

### Tests for User Story 5

- [ ] T046 [P] [US5] Write job-management tests in `zerver/tests/test_compliance_export.py`: realm-scoped list, download link TTL (override `COMPLIANCE_DOWNLOAD_LINK_TTL`), identical error for foreign/unauthorized/nonexistent ids (SC-009), delete keeps audit entries, concurrent delete/download consistency, retention expiry via `run_compliance_schedules`

### Implementation for User Story 5

- [ ] T047 [US5] Implement `GET /exports`, `POST /exports/{id}/download` (presigned URL for S3, signed short-lived local URL otherwise) and `DELETE /exports/{id}` in `zerver/views/compliance.py` and `zproject/urls.py`; audit `export_downloaded`/`export_deleted`
- [ ] T048 [US5] Implement `do_delete_export` and bundle-expiry handling (`DELETED`, `EXPIRED` states, `data-model.md` `ComplianceExportJob.date_expires`) in `zerver/actions/compliance.py`; wire expiry into T045's command

**Checkpoint**: US5 independently functional.

---

## Phase 9: User Story 7 - Automate with a scoped long-lived token (Priority: P3)

**Goal**: Revocable, expiring tokens limited to compliance routes; activity stays visible.

**Independent Test**: Mint, use on a compliance call, fail on any other endpoint, see audit and activity entries, lose role/deactivate → rejected, revoke → rejected.

### Tests for User Story 7

- [ ] T049 [P] [US7] Write `zerver/tests/test_compliance_tokens.py`: mint requires role, token valid only on compliance routes, expiry, revocation, role loss and deactivation, `token_minted`/`token_used`/`token_revoked` entries with `via_token`, `routine` flag on polling and `exclude_routine` filtering, `UserActivity` visibility, token secret shown once and stored only as `data-model.md` `ComplianceToken.token_hash`

### Implementation for User Story 7

- [ ] T050 [P] [US7] Implement mint/verify/revoke in `zerver/lib/compliance/tokens.py` (hashed secret, per-request re-check of group membership and `is_active`), citing `data-model.md` `ComplianceToken.token_hash`
- [ ] T051 [US7] Add the `compliance_api_view` HTTP Basic decorator accepting only compliance routes in `zerver/decorator.py` (or `zerver/lib/compliance/permissions.py`), recording `UserActivity` with a distinct client name and setting `routine` on read-only polling (research.md R-10)
- [ ] T052 [US7] Implement `POST /tokens`, `GET /tokens`, `DELETE /tokens/{id}` in `zerver/views/compliance.py` and `zproject/urls.py`, with audit entries

**Checkpoint**: All user stories independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T053 [P] Document every endpoint, the new realm setting and event/field additions in `zerver/openapi/zulip.yaml` with `New in Zulip 15.0 (feature level ZF-XXXXXX)`, bump `API_FEATURE_LEVEL` in `version.py`, add `api_docs/unmerged.d/ZF-*.md` per `.claude/rules/api-changelog.md`; make `zerver.tests.test_openapi` pass
- [ ] T054 [P] Write the compliance-operator help center article in `starlight_help/src/content/docs/` after reading `docs/documentation/helpcenter.md`
- [ ] T055 [P] Document server settings, approved internal endpoints, the encryption key, queues and the cron command in `docs/production/`
- [ ] T056 Run the quickstart.md automated and manual scenarios (`./tools/test-backend zerver.tests.test_compliance_*`, `zerver.tests.test_openapi`), plus a repo-wide `./tools/lint`
- [ ] T057 Confirm 100% backend coverage for new modules (`./tools/test-backend --coverage`; use `/fix-backend-coverage` if gaps) and run `/self-review`
- [ ] T058 Security pre-mortem: re-check that no secret reaches logs/responses (SC-007), that holds do not appear in any event, and record the R-13 maintainer-review items in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories.
- **US1 (3)** first; it needs only Phase 2.
- **US2 (4)** needs Phase 2 and replaces the US1 placeholder route (T014 → T022).
- **US3 (5)** needs Phase 2; independent of holds (a scope may name a custodian not under hold).
- **US6 (6)** needs Phase 2; its verification task T037 follows US2/US3 implementation.
- **US4 (7)** depends on US3 (export jobs, worker).
- **US5 (8)** depends on US3 (jobs) and shares `run_compliance_schedules` with US4 (T048 after T045).
- **US7 (9)** needs Phase 2 and US6's audit read path for its filters (T035).
- **Polish (10)** last.

### Within Each Story

Tests → lib helpers → actions → views/routes. Models and migration already exist from Phase 2. Tasks editing the same file (`zerver/views/compliance.py`, `zerver/actions/compliance.py`, `zproject/urls.py`) are not marked [P].

### Parallel Opportunities

- Setup: T002, T003.
- Foundational: T008 and T010 after T005; T011 last.
- Each story's test tasks run in parallel with each other; lib helpers in different files (T018; T027; T040/T041; T050) are [P].
- After Phase 2, US1, US2, US3 and US6 may be staffed in parallel; merge conflicts concentrate in `zerver/views/compliance.py` and `zproject/urls.py`.

## Parallel Example: User Story 4

```text
Task: "Write zerver/tests/test_compliance_delivery.py destination/webhook/S3/backoff tests" (T038)
Task: "Add scheduled-export and credential-leak tests" (T039)
Task: "Implement destinations.py SSRF policy and encryption" (T040)
Task: "Implement delivery.py webhook and S3 delivery" (T041)
```

## Implementation Strategy

### MVP First

1. Phases 1–2, then US1 (role) → validate.
2. US2 (holds) and US3 (export) deliver the P1 preservation and collection value; US6 completes the P1 audit story.
3. **Stop and validate**: the P1 set is the smallest defensible release; US1 alone is only the role gate.

### Incremental Delivery

Follow the research.md R-12 commit sequence: realm setting/flag/permission helper → audit table/trigger → holds + enforcement → account-deletion block → scope/export type → jobs API/workers/download → destinations/delivery/schedules → tokens → audit read API → docs. Each commit includes its tests and passes lint and tests alone. Because the plan prescribes a single migration, T007 lands in the first commit that needs the tables; coordinate with maintainers per R-13 before implementation.

## Notes

- Migrations, security design and API shape need maintainer review before implementation (AGENTS.md "When to Pause and Discuss").
- Do not add references to line numbers in comments or commit messages.
