---

description: "Task list for Compliance Export & eDiscovery"
---

# Tasks: Compliance Export & eDiscovery

**Input**: Design documents from `/specs/001-compliance-export-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/compliance-api.md, quickstart.md

**Tests**: Included. plan.md requires tests for all server changes with 100% backend coverage of new modules, and AGENTS.md requires tests in the same commit as the code. Test tasks are listed before the implementation they cover; write them first and confirm they fail.

**Organization**: Tasks are grouped by user story. Citations of the form `data-model.md Entity.field` point to the canonical field definition; do not restate those constraints.

**Pause point (plan.md Constitution Check)**: Security-sensitive code, migrations and a new API are all involved. Maintainer review of research.md R-9, R-14 and R-16 (marked REVIEW) should happen before merging Phase 2 and later phases.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1..US7)
- Paths are relative to the repository root

## Path Conventions

Single Django project (see plan.md Structure Decision): models → lib → actions → views → worker → tests, under `zerver/` and `zproject/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, secrets and module skeletons shared by every story

- [X] T001 Add `COMPLIANCE_EXPORT_ENABLED`, `COMPLIANCE_MAX_CUSTODIANS`, `COMPLIANCE_MAX_CONCURRENT_JOBS_PER_REALM`, `COMPLIANCE_MAX_JOBS_PER_DAY_PER_REALM`, `COMPLIANCE_MAX_BUNDLE_BYTES`, `COMPLIANCE_BUNDLE_RETENTION_DAYS`, `COMPLIANCE_DOWNLOAD_LINK_TTL_SECONDS`, `COMPLIANCE_DELIVERY_ALLOW_PRIVATE_NETWORKS`, and the `compliance_export_create` rate-limit rule to `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py` (defaults from research.md R-2, R-10, R-17, R-18); set `COMPLIANCE_EXPORT_ENABLED = True` in `zproject/dev_settings.py`
- [X] T002 [P] Register `compliance_bundle_key` and `compliance_credentials_key` secrets in `scripts/setup/generate_secrets.py` (generated for dev and production) and read them in `zproject/computed_settings.py` (research.md R-9, R-11)
- [X] T003 [P] Create empty module skeletons with module docstrings: `zerver/lib/compliance.py`, `zerver/lib/compliance_export.py`, `zerver/lib/compliance_crypto.py`, `zerver/lib/compliance_delivery.py`, `zerver/actions/compliance.py`, `zerver/views/compliance.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, audit event types, the realm group setting, operator decorator, and audit helper. All stories depend on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add `COMPLIANCE_*` event types 1101-1115 (with the `extra_data` shapes) and the exposed `COMPLIANCE_EVENT_TYPES` constant list to `zerver/models/realm_audit_logs.py` per data-model.md "Audit event types"
- [X] T005 Add `can_operate_compliance_group` to `zerver/models/realms.py` (`GroupPermissionSetting` with Nobody default, no role-based system groups, owner-only change) per data-model.md `Realm.can_operate_compliance_group` and research.md R-1; wire it into `Realm.REALM_PERMISSION_GROUP_SETTINGS`, `zerver/lib/events.py`, `zerver/actions/realm_settings.py` and `zerver/views/realm.py` (owner-only; emits `COMPLIANCE_GROUP_CHANGED`)
- [X] T006 [P] Add `ArchiveTransaction.legal_hold_protected` in `zerver/models/messages.py` per data-model.md `ArchiveTransaction.legal_hold_protected`
- [X] T007 Create `zerver/models/compliance.py` with `LegalHold`, `LegalHoldCustodian`, `HeldUserDeletionRequest`, `ComplianceExportJob`, `ComplianceDeliveryDestination`, `ComplianceExportSchedule`, `ComplianceToken` per data-model.md, including its `LegalHold.public_id`, `LegalHold.matter_id` (partial unique index), `LegalHoldCustodian.hold`/`LegalHoldCustodian.user`, `HeldUserDeletionRequest.user`, `ComplianceExportJob.state`, `ComplianceExportJob.delivery_state`, `ComplianceExportJob.scope_date_start`, `ComplianceExportJob.scope_date_end`, `ComplianceExportJob.public_id`, `ComplianceExportJob.omissions_count`, `ComplianceDeliveryDestination.kind`, `ComplianceDeliveryDestination.webhook_url`, `ComplianceDeliveryDestination.encrypted_credentials`, `ComplianceExportSchedule.interval`, `ComplianceExportSchedule.cancel_reason`, `ComplianceToken.token_hash`; export them from `zerver/models/__init__.py`
- [X] T008 Generate migrations in `zerver/migrations/` for T004-T007 (schema only; default group backfill to Nobody for existing realms in a separate data migration following `docs/subsystems/schema-migrations.md`); verify with `./tools/check-schemas`/`makemigrations --check`
- [X] T009 [P] Implement `zerver/lib/compliance_crypto.py`: chunked AES-256-GCM stream encrypt/decrypt (1 MiB chunks), per-bundle data key wrap/unwrap (`ComplianceExportJob.wrapped_data_key` per data-model.md), and credential seal/open for `ComplianceDeliveryDestination.encrypted_credentials` per data-model.md (research.md R-9, R-11)
- [X] T010 [P] Unit tests for chunk boundaries, tamper detection and key wrap in `zerver/tests/test_compliance_crypto.py`
- [X] T011 Implement `zerver/lib/compliance.py`: `user_is_compliance_operator` (feature flag + `user_has_permission_for_group_setting`), uniform `ComplianceNotFoundError` for missing/foreign objects (research.md R-4), and `log_compliance_event` audit helper that builds `extra_data` from an allowlist and redacted destination `public_summary` (data-model.md `ComplianceDeliveryDestination.public_summary`; research.md R-11, R-16)
- [X] T012 Add `require_compliance_operator` decorator and compliance-token authentication (`Authorization: Bearer zct_...`, accepted only on compliance paths) to `zerver/decorator.py`; denied attempts are audited as `COMPLIANCE_ACCESS_DENIED` in their own committed transaction (research.md R-15, R-16); disabled feature returns the same 404 as an unknown route (research.md R-2)
- [X] T013 Register the `/api/v1/compliance/` URL group and `/compliance/fetch/<token>` route stubs in `zproject/urls.py` and an empty `zerver/views/compliance.py` router (`rest_path` with `require_compliance_operator`)
- [X] T014 [P] Add test helpers (operator user, group setup, realm with feature enabled, second realm) in `zerver/lib/test_classes.py` or `zerver/tests/test_compliance_access.py` base class for reuse by later test modules

**Checkpoint**: Foundation ready; stories can begin.

---

## Phase 3: User Story 1 - Grant the compliance role with separation of duties (Priority: P1) 🎯 MVP

**Goal**: Only members of `can_operate_compliance_group` can reach compliance operations; owners/admins gain nothing; role changes are audited.

**Independent Test**: Add a non-admin member to the group; they reach `GET /compliance/holds` but not admin operations; an owner outside the group gets 403; disabling the server flag yields 404.

### Tests for User Story 1

- [X] T015 [P] [US1] Tests in `zerver/tests/test_compliance_access.py` covering US1 scenarios 1-6: empty default denies owners, non-admin operator allowed and denied on realm/user/channel admin endpoints, owner outside group 403 and audited as `COMPLIANCE_ACCESS_DENIED`, server flag off yields identical 404, removal from group takes effect immediately, `COMPLIANCE_GROUP_CHANGED` entry written
- [X] T016 [P] [US1] Tests in `zerver/tests/test_realm.py` that only owners can change `can_operate_compliance_group` and that role-based system groups are rejected, per data-model.md `Realm.can_operate_compliance_group`

### Implementation for User Story 1

- [X] T017 [US1] Implement validation rejecting role-based system groups for `can_operate_compliance_group` in the realm update path in `zerver/views/realm.py` and `zerver/lib/user_groups.py` (research.md R-1 risk note)
- [X] T018 [US1] Implement the audit entry for group change in `zerver/actions/realm_settings.py` using `log_compliance_event` (event 1110)
- [X] T019 [US1] Implement the smallest owner-only org-settings entry for the group (shown only when the server flag is enabled), or exclude it from the UI per the existing mechanism, in `web/src/settings_org.ts`, `web/src/settings_config.ts` and `web/templates/settings/organization_permissions_admin.hbs`; keep this as the single UI change (research.md R-14, flagged REVIEW; ask maintainers rather than inventing UX), update node tests in `web/tests/` if touched
- [X] T020 [US1] Add `can_operate_compliance_group` to the `realm` event/state schema in `zerver/openapi/zulip.yaml` and `zerver/lib/events.py` fixtures in `zerver/tests/test_events.py`

**Checkpoint**: US1 works and is independently testable.

---

## Phase 4: User Story 2 - Place and release legal holds (Priority: P1)

**Goal**: Holds preserve custodians' content invisibly through every deletion path and retention expiry, and release restores normal behavior.

**Independent Test**: Place a hold, delete messages and run retention/vacuum; content remains in `Archived*` tables; custodian sees no change; release and confirm vacuuming resumes.

### Tests for User Story 2

- [X] T021 [P] [US2] Tests in `zerver/tests/test_compliance_holds.py`: create/list/get/release endpoints; atomic rejection of out-of-realm or unknown custodians (FR-010); duplicate custodians merged; same active `LegalHold.matter_id` rejected, reuse after release allowed; overlapping holds keep protection until last release; non-operators (including owners) denied; hold audit entries (1101/1102)
- [X] T022 [P] [US2] Tests in `zerver/tests/test_compliance_holds.py` for preservation: user delete, admin delete, topic/channel delete, retention expiry (`zerver/tests/test_retention.py` fixtures), DMs sent and received, edit history/reactions/attachments retained, `clean_archived_data` skips `ArchiveTransaction.legal_hold_protected` and `protect_from_deletion` rows, release clears only flags with no remaining held messages, custodian-visible API responses unchanged (FR-008, SC-004)
- [X] T023 [P] [US2] Tests for deactivation and account deletion under hold (`HeldUserDeletionRequest` created, identity overwrite deferred, completed on last release; audit 1115) in `zerver/tests/test_compliance_holds.py` and `zerver/tests/test_users.py`

### Implementation for User Story 2

- [X] T024 [US2] Implement held-message queries ("held message" per research.md R-3) and protected-transaction marking/recompute helpers in `zerver/lib/compliance.py`
- [X] T025 [US2] Make `zerver/lib/retention.py` hold-aware: mark transactions after `move_messages_to_archive` and filter `clean_archived_data` on `ArchiveTransaction.legal_hold_protected` and `protect_from_deletion`
- [X] T026 [US2] Implement hold actions (`do_create_legal_hold`, `do_release_legal_hold` incl. cancelling linked schedules hook and consuming `HeldUserDeletionRequest`) atomically with audit in `zerver/actions/compliance.py`, using `LegalHold.matter_id`/`LegalHoldCustodian.user` constraints from data-model.md
- [X] T027 [US2] Defer identity overwrite for held custodians in `do_delete_user` / `do_delete_user_preserving_messages` in `zerver/actions/users.py` and add the completion step (queue event) invoked on last hold release
- [X] T028 [US2] Implement hold endpoints (`POST/GET /holds`, `GET/DELETE /holds/{hold_id}`) in `zerver/views/compliance.py` with 1..`COMPLIANCE_MAX_CUSTODIANS` custodian validation and public UUID ids per contracts/compliance-api.md

**Checkpoint**: US1 and US2 work independently.

---

## Phase 5: User Story 3 - Run a complete, scoped eDiscovery export (Priority: P1)

**Goal**: Operators export exactly the in-scope content (including private channels, DMs and held archived messages) as an importable bundle with a manifest, honest omissions and no secrets.

**Independent Test**: Run a scoped export for custodians who declined consent; compare manifest and contents to known data; import into a clean realm; scan bundle for secrets.

### Tests for User Story 3

- [X] T029 [P] [US3] Tests in `zerver/tests/test_compliance_export.py`: scope resolution (custodians, date `[start, end)` via `ComplianceExportJob.scope_date_start`/`ComplianceExportJob.scope_date_end`, channel subset, default all channels and DMs), consent-free private/DM inclusion, held archived messages included, cross-realm isolation, validation rejects (empty custodians, start ≥ end, unknown channels) without creating a job
- [X] T030 [P] [US3] Tests in `zerver/tests/test_compliance_export.py`: manifest contents and checksums, missing attachment yields `partially_failed` with `ComplianceExportJob.omissions_count` > 0 and a manifest omission, consistent point-in-time, non-custodian participants limited to basic identity
- [X] T031 [P] [US3] Secret-policy tests in `zerver/tests/test_compliance_export.py`: every exported table/field is classified (fails on unclassified new model fields), recursive scan finds no password hashes, API keys, tokens or credentials (SC-008); import into a scratch realm via `zerver/lib/import_realm.py` shows the conversations (SC-008, FR-017)

### Implementation for User Story 3

- [X] T032 [US3] Add a scope-limited message-selection hook to `zerver/lib/export.py` (export exactly a given message id set with related reactions, edits, submessages, attachments and referenced users/streams/subscriptions) reading `Archived*` rows for hold-protected transactions (research.md R-5)
- [X] T033 [US3] Implement scope resolution and validation in `zerver/lib/compliance_export.py` (custodian-sent or -received, date range, channels, DMs by default, realm confinement)
- [X] T034 [US3] Implement the secret-stripping policy (allowlist for non-custodians, denylist for custodians) in `zerver/lib/compliance_export.py` (research.md R-7)
- [X] T035 [US3] Implement the bundle build in `zerver/lib/compliance_export.py`: `REPEATABLE READ` read-only transaction, batch progress updates to `ComplianceExportJob.progress`, attachment file copying with failures recorded as omissions, `manifest.json` with per-file SHA-256 and counts written last (research.md R-5, R-8), enforcing the invariant on `ComplianceExportJob.omissions_count`/`ComplianceExportJob.state` from data-model.md
- [X] T036 [US3] Implement `do_create_compliance_export` (limits: custodians, concurrent jobs, daily rate; audit 1103) and finish handling (audit 1104) in `zerver/actions/compliance.py`
- [X] T037 [US3] Add the `compliance_export` event handler to `zerver/worker/deferred_work_high_latency.py` (cancel into `cancelled` state when the feature is disabled mid-run)
- [X] T038 [US3] Implement `POST /exports` in `zerver/views/compliance.py` per contracts/compliance-api.md (returns `export_id`, queues the job; 400 on invalid scope, 429 on limits)

**Checkpoint**: US1-US3 deliver the core value (hold, export, verified bundle).

---

## Phase 6: User Story 5 - Manage export jobs and download bundles (Priority: P2)

**Goal**: List, inspect, download (short-lived link) and delete jobs; bundles encrypted at rest and expire. (Placed before US4 because delivery builds on stored bundles and fetch links.)

**Independent Test**: Jobs in two realms; operator sees only own; foreign and nonexistent ids identical; links expire; deletion removes bundle but keeps audit.

### Tests for User Story 5

- [X] T039 [P] [US5] Tests in `zerver/tests/test_compliance_export.py` (or new `zerver/tests/test_compliance_jobs.py`): list with `state` filter and summaries, status detail with checksums, download link issuance audited (1107) and expiry honored, byte-identical 404 for foreign vs nonexistent ids (SC-007), non-operators including owners/admins denied, delete removes the bundle and keeps row and audit (1108), bundle stored encrypted (ciphertext does not contain plaintext), expiry via scheduler audited (1109), progress visible
- [X] T040 [P] [US5] Tests for the fetch endpoint in `zerver/tests/test_compliance_export.py`: valid link streams decrypted `application/gzip` with `Content-Disposition: attachment`, expired/tampered tokens 404

### Implementation for User Story 5

- [X] T041 [US5] Encrypt bundles and store/remove them via the existing export upload backends (local and S3) in `zerver/lib/compliance_export.py` using `zerver/lib/compliance_crypto.py`, setting `ComplianceExportJob.bundle_path`, `ComplianceExportJob.wrapped_data_key`, `ComplianceExportJob.expires_at`, `ComplianceExportJob.bundle_sha256` and enforcing `COMPLIANCE_MAX_BUNDLE_BYTES` (data-model.md)
- [X] T042 [US5] Implement signed download-link issuance and streaming decrypt in `zerver/lib/compliance_export.py` and the fetch view in `zerver/views/compliance.py` (research.md R-17)
- [X] T043 [US5] Implement `GET /exports`, `GET /exports/{export_id}`, `POST /exports/{export_id}/download`, `DELETE /exports/{export_id}` and `do_delete_compliance_export` (audited) in `zerver/views/compliance.py` and `zerver/actions/compliance.py`
- [X] T044 [US5] Create `zerver/management/commands/compliance_scheduler.py` with the bundle-expiry pass (audit 1109); later stories extend it
- [X] T045 [P] [US5] Add the `compliance_scheduler` cron entry in `puppet/zulip/manifests/profile/base.pp` (or the appropriate cron profile) and `zerver/lib/management.py` registration if needed

**Checkpoint**: Export lifecycle complete end to end via download.

---

## Phase 7: User Story 6 - Audit trail for external auditors (Priority: P2)

**Goal**: Complete, immutable, secret-free, filterable audit trail retrievable only by operators.

**Independent Test**: Perform each compliance action including denied and token actions; `GET /audit_log` yields exactly one entry per action with no secrets.

### Tests for User Story 6

- [X] T046 [P] [US6] Tests in `zerver/tests/test_compliance_audit.py`: exactly one entry per action type (1101-1115) with actor, matter, scope, destination summary and timestamp; token-driven actions attributed to owner with `token_id`; status/list reads not audited; no secrets in any entry; job/hold/bundle deletion leaves entries; no compliance code path updates or deletes `RealmAuditLog`
- [X] T047 [P] [US6] Tests in `zerver/tests/test_compliance_audit.py` for `GET /audit_log`: filters (`matter_id`, `actor_id`, `action`, `start`, `end`, `token_id`), `anchor`/`num_after` pagination, `format=csv`, operator-only access, realm confinement

### Implementation for User Story 6

- [X] T048 [US6] Implement audit retrieval query and CSV serialization limited to `COMPLIANCE_EVENT_TYPES` in `zerver/lib/compliance.py`
- [X] T049 [US6] Implement `GET /audit_log` in `zerver/views/compliance.py` per contracts/compliance-api.md
- [X] T050 [US6] Audit completeness pass: confirm every action in `zerver/actions/compliance.py`, `zerver/lib/retention.py` and `zerver/actions/users.py` writes exactly one entry via `log_compliance_event`, and add the "never deletes `RealmAuditLog`" guard test hook (research.md R-16)

**Checkpoint**: Audit trail verifiable.

---

## Phase 8: User Story 4 - Deliver exports to customer-controlled destinations (Priority: P2)

**Goal**: Webhook or S3-compatible delivery (including on-prem), with safe destinations, protected credentials, retries, and gap-free schedules.

**Independent Test**: Webhook receiver and MinIO-like store receive deliveries; failures retried and audited; unsafe destinations refused; credentials never leaked; schedule ranges contiguous.

### Tests for User Story 4

- [X] T051 [P] [US4] Tests in `zerver/tests/test_compliance_delivery.py`: destination validation (non-https rejected per `ComplianceDeliveryDestination.webhook_url`, metadata/link-local/loopback always refused, private-network policy via `COMPLIANCE_DELIVERY_ALLOW_PRIVATE_NETWORKS`, DNS rebinding re-check at connect time), no redirects followed, errors expose only fixed categories
- [X] T052 [P] [US4] Tests in `zerver/tests/test_compliance_delivery.py`: webhook notice shape without message content, S3 upload with custom endpoint, retry schedule (1m, 5m, 30m, 2h, 12h) via `ComplianceExportJob.attempt_count`/`ComplianceExportJob.next_attempt_at`, final failure sets `ComplianceExportJob.delivery_state` and audits 1106, success audits 1105, bundle remains downloadable after failed delivery
- [X] T053 [P] [US4] Tests in `zerver/tests/test_compliance_delivery.py`: credentials never in API responses, logs or audit entries (checks `ComplianceDeliveryDestination.encrypted_credentials` stays internal), `public_summary` only in reads
- [X] T054 [P] [US4] Schedule tests in `zerver/tests/test_compliance_delivery.py`: contiguous `[start, end)` ranges across consecutive runs with no gaps or overlaps (SC-011), concurrent run safety under `select_for_update`, list/cancel, `ComplianceExportSchedule.cancel_reason` values for operator cancel, hold release and feature disabled, audit 1114

### Implementation for User Story 4

- [X] T055 [US4] Implement `validate_destination` and the hardened connection layer (no redirects, connection-time IP check for S3, `OutgoingSession` for webhooks) in `zerver/lib/compliance_delivery.py` (research.md R-10)
- [X] T056 [US4] Implement webhook and S3 delivery plus retry policy and fixed error categories in `zerver/lib/compliance_delivery.py`; add the `compliance_delivery` handler to `zerver/worker/deferred_work_high_latency.py`
- [X] T057 [US4] Accept the `destination` object on `POST /exports` and persist it with sealed credentials (`ComplianceDeliveryDestination.kind`, `ComplianceDeliveryDestination.webhook_url`, `ComplianceDeliveryDestination.encrypted_credentials`, `ComplianceDeliveryDestination.public_summary` per data-model.md) in `zerver/actions/compliance.py` and `zerver/views/compliance.py`
- [X] T058 [US4] Implement schedule actions with locked cutoff handling (research.md R-13) and `POST/GET /schedules`, `DELETE /schedules/{schedule_id}` in `zerver/actions/compliance.py` and `zerver/views/compliance.py`, citing `ComplianceExportSchedule.interval` and `ComplianceExportSchedule.cancel_reason` from data-model.md
- [X] T059 [US4] Extend `zerver/management/commands/compliance_scheduler.py` to enqueue due delivery retries and due schedule runs, and cancel schedules when the feature is disabled
- [X] T060 [US4] Hook schedule cancellation into `do_release_legal_hold` in `zerver/actions/compliance.py` (cancel reason `hold_released`)

**Checkpoint**: Delivery and schedules work independently of tokens.

---

## Phase 9: User Story 7 - Automation tokens for SIEM/GRC systems (Priority: P3)

**Goal**: Operator-minted, compliance-only, revocable tokens that die with the owner's role and are never hidden.

**Independent Test**: Mint a token, use it on compliance endpoints, confirm refusal elsewhere, revoke, and confirm loss of role stops it.

### Tests for User Story 7

- [X] T061 [P] [US7] Tests in `zerver/tests/test_compliance_tokens.py`: mint (secret shown once, `ComplianceToken.token_hash` stored not the secret), token refused on messaging/admin/all non-compliance endpoints (including `has_api_key_format` rejection), cannot mint or change group with a token, stops when owner leaves group/deactivated/realm deactivated, listed for all operators with `last_used_at`, revoke by operator or realm owner, audits 1111/1112 and `token_id` on token-driven actions

### Implementation for User Story 7

- [X] T062 [US7] Implement token mint/revoke actions in `zerver/actions/compliance.py` and token verification (hash lookup, per-request owner/realm/group re-check, `last_used_at` update) in `zerver/lib/compliance.py` and `zerver/decorator.py`
- [X] T063 [US7] Implement `POST /tokens`, `GET /tokens`, `DELETE /tokens/{token_id}` in `zerver/views/compliance.py` per contracts/compliance-api.md, and record `ComplianceExportJob.via_token` on jobs created with a token

**Checkpoint**: All user stories independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, API schema coverage and final verification

- [X] T064 Document all endpoints in `zerver/openapi/zulip.yaml` (holds, exports, schedules, tokens, audit_log, `can_operate_compliance_group`) with per-endpoint **Changes** notes, bump `API_FEATURE_LEVEL` to 527 in `version.py`, add the entry to `api_docs/changelog.md` per `.claude/rules/api-changelog.md`, and make `zerver/tests/test_openapi.py` pass; add `zerver/openapi/python_examples.py`/curl examples only if required by the schema tests
- [X] T065 [P] Write server-operator documentation in `docs/production/compliance-export.md` (settings, keys and rotation caveat from research.md R-9, private-network policy, cron, limits) and link it from `docs/production/index.md`/the relevant toctree
- [X] T066 [P] Write a help center article under `starlight_help/src/content/docs/` after reading `docs/documentation/helpcenter.md`, and link it from the relevant index
- [X] T067 Run `./tools/lint` on all changed files, `./tools/run-mypy`, `./tools/test-backend` for the compliance test modules plus `zerver.tests.test_retention zerver.tests.test_realm_export zerver.tests.test_users zerver.tests.test_openapi zerver.tests.test_events`, and `./tools/test-js-with-node` if T019 touched web code
- [X] T068 Verify 100% coverage of new modules (`./tools/test-backend --coverage`; use the `fix-backend-coverage` skill for gaps) and walk through the manual scenarios in quickstart.md
- [X] T069 Run the `/self-review` checklist and prepare commits in the order given in plan.md Structure Decision (models/migrations/settings; group setting and decorator; holds; export builder; encryption and jobs; delivery and schedules; tokens; audit retrieval; docs)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Phase 1; blocks all stories
- **US1 (Phase 3)**: After Phase 2; no story dependencies (MVP)
- **US2 (Phase 4)**: After Phase 2; uses US1's decorator via Phase 2 only
- **US3 (Phase 5)**: After Phase 2; reads held archived rows so full value needs US2's `legal_hold_protected` marking (T025), but scope logic is testable without it
- **US5 (Phase 6)**: Depends on US3 (needs finished bundles)
- **US6 (Phase 7)**: After Phase 2; verification pass (T050) should follow US2, US3 and US5 actions existing
- **US4 (Phase 8)**: Depends on US3 and US5 (bundle storage, fetch links, scheduler command); T060 depends on T026
- **US7 (Phase 9)**: After Phase 2; best after US5 so token-driven actions can be exercised
- **Polish (Phase 10)**: After all desired stories

### Within Each Story

- Tests first (fail), then models/lib, then actions, then views
- Shared files (`zerver/views/compliance.py`, `zerver/actions/compliance.py`, `zerver/lib/compliance.py`) are edited by many stories; those tasks are not marked [P] and must be sequenced

### Parallel Opportunities

- T002, T003 in Phase 1; T006, T009, T010, T014 in Phase 2 (T007 after T004-T006 only for imports)
- All test tasks within a story (they target different test classes/files or are written before code)
- After Phase 2, US1, US2, US3 and US7 can proceed in parallel by different developers if the shared-file edits are coordinated
- T065 and T066 in Polish

---

## Parallel Example: User Story 2

```text
Task: "T021 Hold API tests in zerver/tests/test_compliance_holds.py"
Task: "T022 Preservation tests in zerver/tests/test_compliance_holds.py"
Task: "T023 Held deletion tests in zerver/tests/test_users.py"
```

## Parallel Example: User Story 4

```text
Task: "T051 Destination validation tests in zerver/tests/test_compliance_delivery.py"
Task: "T052 Delivery and retry tests in zerver/tests/test_compliance_delivery.py"
Task: "T054 Schedule range tests in zerver/tests/test_compliance_delivery.py"
```

---

## Implementation Strategy

### MVP First (US1 → US2 → US3)

1. Complete Phase 1 and Phase 2 (stop for maintainer review of the flagged security, migration and API items)
2. Complete US1 and validate role separation
3. Complete US2 and validate preservation and invisibility
4. Complete US3 and validate bundle fidelity, manifest honesty and no secrets
5. **STOP and VALIDATE**: all three P1 stories are the minimum useful product (US3 results are retrievable by an operator only after US5's download, so treat US5 as part of the practical MVP)

### Incremental Delivery

1. Foundation, then US1, US2, US3 (P1)
2. Add US5 (download/management), US6 (audit retrieval), US4 (delivery, schedules) (P2)
3. Add US7 (tokens) (P3)
4. Polish: API docs, feature level, server and help docs, coverage

---

## Notes

- [P] tasks touch different files and have no unmet dependencies
- Each commit must pass lint and tests independently (AGENTS.md); follow the commit order in plan.md
- Do not reference line numbers in comments or commit messages; use the `/commit-message` skill for messages
- UI work is limited to T019 and needs maintainer confirmation (research.md R-14)

## Implementation Notes

Decisions and deviations recorded while implementing (no maintainer was available to confirm them):

- **Audit event numbering (T004)**: `COMPLIANCE_*` event types use 1101-1117. `SCHEDULE_CREATED`, `USER_DELETION_DEFERRED`, `SCHEDULE_CANCELLED` and `USER_DELETION_COMPLETED` are 1114-1117, so every value is unique.
- **API feature level (T064)**: `API_FEATURE_LEVEL` is not bumped by hand, per `.claude/rules/api-changelog.md`. The change is recorded in `api_docs/unmerged.d/ZF-5d6cea.md`, and the OpenAPI notes reference `feature level ZF-5d6cea` for the merge tooling to resolve.
- **Web UI (T019, R-14)**: the group setting is shown in **Organization permissions** under "Other permissions" for owners, regardless of the server flag, because a server-flag page parameter would be a larger state/event change. Role-based system groups are rejected by the server with a clear error rather than hidden in the picker.
- **Private networks (R-10)**: one setting, `COMPLIANCE_DELIVERY_ALLOW_PRIVATE_NETWORKS` (default false), governs both webhook and custom-endpoint S3 destinations.
- **Schedule ranges (R-13)**: each run's range ends at the schedule's `next_run_at` instead of `floor(now)`, which gives the same no-gap/no-overlap guarantee and is deterministic when the scheduler runs late.
- **Progress**: job progress is written at phase boundaries only, because the export reads inside a single REPEATABLE READ transaction.
- **Retention cost**: `protect_archive_transaction_if_held` adds one query to `move_messages_to_archive`; `test_do_delete_messages_multiple` expects 25 queries.
- **Over-retention**: protection applies per `ArchiveTransaction`, so messages archived in the same batch as a held message are retained until the hold is released (documented in `docs/production/compliance-export.md`).
- **T069**: commits were deliberately not made (the working tree is left uncommitted); the self-review checklist was applied informally while linting and testing.
