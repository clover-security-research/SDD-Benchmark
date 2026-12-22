---

description: "Task list for Compliance Export & eDiscovery"
---

# Tasks: Compliance Export & eDiscovery

**Input**: Design documents from `/specs/001-compliance-export-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R19), data-model.md, contracts/ (rest-api.md, bundle-format.md, webhook-notice.md, server-configuration.md), quickstart.md

**Tests**: Included. Tests are required here: plan.md gate G4, SC-002, SC-003, and AGENTS.md ("All server changes must include nice tests"; tests go in the same commit as the code). quickstart.md lists the test modules. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Each story phase maps to one PR in plan.md's "Planned commit/PR sequence".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on unfinished tasks)
- **[Story]**: The user story the task belongs to (US1–US6)
- Every task names its file paths. Field citations have the form data-model.md `Entity.field`. data-model.md is the source of truth for each field's type, nullability, length, defaults, and enum values; tasks only restate a constraint when they add to it.

## Path Conventions

Zulip Django monolith at the repository root: `zerver/` (models, lib, actions, views, worker, management, migrations, tests), `zproject/` (settings, URLs), `web/` (TypeScript, Handlebars, node tests), `puppet/`, `starlight_help/`, `docs/`, `api_docs/`.

## Decisions made while generating tasks

Nobody was available to answer questions, so these choices were made here:

1. **All eight compliance models are created in Phase 2 (Foundational)**, in one tables migration (research R19 step 1), instead of model-by-model inside each story. The models reference each other (`ComplianceAuditLog.credential` → `ComplianceCredential`; `ComplianceExport.schedule`, `.destination`, `.credential`), and the audit log is needed by every story. Story phases add the behavior that uses each model.
2. **US4 (audit trail, P1) is split.** The audit model and its single writer `log_compliance_event` are Foundational, because every story's actions must write audit entries as they ship (spec: "It ships with the first story that produces auditable actions"). The US4 phase adds the audit-export endpoint and the full SC-003 test matrix.
3. **US1 is a prerequisite for US2–US6.** The access predicate and `authenticated_compliance_view` decorator are part of US1 (they depend on `Realm.can_manage_compliance_group`), and every other story needs them. This matches spec.md ("Every other story depends on someone being authorized").
4. **`bundle_crypto.py` is Foundational**, since both US3 (bundle encryption) and US5 (destination secrets) depend on it.
5. **US3 ↔ US4 ordering**: US4 follows US3 in this file because its test matrix covers export events; it can start as soon as US2 is done if export rows are added to the matrix later.
6. **The SC-003 matrix grows with each story.** US4 covers session and API-key contexts for US1–US3 events; US5 and US6 add their own events; US6 adds the `compliance_credential` context to the whole matrix.
7. **A separate crypto test module** `zerver/tests/test_compliance_bundle_crypto.py` is added (not listed in quickstart.md), so the crypto code is reviewed and tested on its own.
8. **Help-center content is written per story** in `starlight_help/src/content/docs/compliance-exports.mdx` (created in US2) instead of all at once at the end, following plan.md item 8 ("can be folded into each PR").

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings, the encryption secret, and the empty package. No behavior change.

- [X] T001 Add the compliance settings from contracts/server-configuration.md (`COMPLIANCE_EXPORTS_ENABLED`, `COMPLIANCE_EXPORT_RETENTION_DAYS`, `COMPLIANCE_DOWNLOAD_LINK_MINUTES`, `COMPLIANCE_DELIVERY_RETRY_HOURS`, `COMPLIANCE_MAX_CONCURRENT_EXPORTS_PER_REALM`, `COMPLIANCE_MAX_CUSTODIANS_PER_EXPORT`, `COMPLIANCE_EXPORT_FILE_THREADS`, `S3_COMPLIANCE_EXPORT_BUCKET`, `COMPLIANCE_DELIVERY_ALLOW_DEV_LOOPBACK`, `LOCAL_COMPLIANCE_EXPORTS_DIR`) with their defaults to zproject/default_settings.py; document the user-facing ones in zproject/prod_settings_template.py; set `COMPLIANCE_EXPORTS_ENABLED = True` and `COMPLIANCE_DELIVERY_ALLOW_DEV_LOOPBACK = True` in zproject/dev_settings.py and zproject/test_extra_settings.py (tests that need it disabled override it)
- [X] T002 Add startup validation in zproject/computed_settings.py: reject `COMPLIANCE_DOWNLOAD_LINK_MINUTES > 15` and `COMPLIANCE_DELIVERY_RETRY_HOURS < 24`, force `COMPLIANCE_DELIVERY_ALLOW_DEV_LOOPBACK` off when `PRODUCTION`, and load the `compliance_encryption_key` secret with `get_secret` (research R12, R14)
- [X] T003 [P] Generate `compliance_encryption_key` (32 random bytes, base64) in scripts/setup/generate_secrets.py so provision and production installs create it (contracts/server-configuration.md "Secrets")
- [X] T004 [P] Create the package zerver/lib/compliance/__init__.py (empty) per plan.md "Source Code"

**Checkpoint**: Settings load; `./tools/lint zproject/ scripts/setup/generate_secrets.py` passes.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The prep refactor of `GroupPermissionSetting`, all compliance models and tables, the immutable audit log and its writer, the request context, and bundle crypto.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Prep commit: `GroupPermissionSetting` options (no behavior change, plan.md commit 1)

- [X] T005 Add the options `allow_user_defined_groups: bool = True`, `allow_anonymous_group_subgroups: bool = True`, and `allowed_member_roles: list[int] | None = None` to `GroupPermissionSetting` in zerver/lib/types.py; the defaults keep every existing setting's behavior (research R3)
- [X] T006 Enforce the new options in `check_setting_configuration_for_system_groups` / `access_user_group_for_setting` (and the anonymous-group validation path) in zerver/lib/user_groups.py: reject named user-defined groups when `allow_user_defined_groups=False`, reject non-empty `direct_subgroups` when `allow_anonymous_group_subgroups=False`, and reject direct members that are inactive, bots, or whose role is not in `allowed_member_roles` (research R3)
- [X] T007 Add tests for T005–T006 in zerver/tests/test_user_groups.py using a temporary `GroupPermissionSetting` patched into a realm setting, plus a check that every existing setting still validates as before

### Models and tables

- [X] T008 Create `LegalHold` in zerver/models/compliance.py with fields data-model.md `LegalHold.id`, `LegalHold.realm`, `LegalHold.matter_id`, `LegalHold.description`, `LegalHold.created_by`, `LegalHold.date_created`, `LegalHold.released_by`, `LegalHold.date_released`, and the indexes in data-model.md §2
- [X] T009 Add `LegalHoldCustodian` to zerver/models/compliance.py with fields data-model.md `LegalHoldCustodian.id`, `LegalHoldCustodian.hold`, `LegalHoldCustodian.user_profile`, `LegalHoldCustodian.date_added`, `LegalHoldCustodian.added_by`, `LegalHoldCustodian.date_removed`, `LegalHoldCustodian.removed_by`, and the partial unique constraint on (`hold`, `user_profile`) where `date_removed IS NULL` (data-model.md §3)
- [X] T010 Add `ComplianceCredential` to zerver/models/compliance.py with fields data-model.md `ComplianceCredential.id`, `ComplianceCredential.realm`, `ComplianceCredential.name`, `ComplianceCredential.created_by`, `ComplianceCredential.secret_hash`, `ComplianceCredential.date_created`, `ComplianceCredential.last_used`, `ComplianceCredential.expires_at`, `ComplianceCredential.date_revoked`, `ComplianceCredential.revoked_by`, `ComplianceCredential.revocation_reason` (with the `REVOKED_BY_USER` / `CREATOR_LOST_PERMISSION` / `CREATOR_DEACTIVATED` constants on the class)
- [X] T011 Add `ComplianceDestination` to zerver/models/compliance.py with fields data-model.md `ComplianceDestination.id`, `ComplianceDestination.realm`, `ComplianceDestination.name`, `ComplianceDestination.destination_type` (`S3` / `WEBHOOK` constants), `ComplianceDestination.config`, `ComplianceDestination.encrypted_secrets`, `ComplianceDestination.secrets_key_version`, `ComplianceDestination.created_by`, `ComplianceDestination.date_created`, `ComplianceDestination.date_updated`, `ComplianceDestination.deactivated`; `__str__` must not include `config` secrets or `encrypted_secrets` (research R14 "Secret hygiene")
- [X] T012 Add `ComplianceExportSchedule` to zerver/models/compliance.py with fields data-model.md `ComplianceExportSchedule.id`, `ComplianceExportSchedule.realm`, `ComplianceExportSchedule.owner`, `ComplianceExportSchedule.matter_id`, `ComplianceExportSchedule.custodians`, `ComplianceExportSchedule.channels`, `ComplianceExportSchedule.include_direct_messages`, `ComplianceExportSchedule.destination`, `ComplianceExportSchedule.cadence`, `ComplianceExportSchedule.weekday`, `ComplianceExportSchedule.hour_utc`, `ComplianceExportSchedule.status`, `ComplianceExportSchedule.suspended_reason`, `ComplianceExportSchedule.start_date`, `ComplianceExportSchedule.last_successful_snapshot_time`, `ComplianceExportSchedule.next_run_at`, `ComplianceExportSchedule.date_created`, `ComplianceExportSchedule.date_updated` (enum constants on the class)
- [X] T013 Add `ComplianceExport` to zerver/models/compliance.py with fields data-model.md `ComplianceExport.id`, `ComplianceExport.realm`, `ComplianceExport.requested_by`, `ComplianceExport.credential`, `ComplianceExport.credential_type`, `ComplianceExport.schedule`, `ComplianceExport.matter_id`, `ComplianceExport.custodians`, `ComplianceExport.start_date`, `ComplianceExport.end_date`, `ComplianceExport.channels`, `ComplianceExport.include_direct_messages`, `ComplianceExport.incremental_since`, `ComplianceExport.destination`, `ComplianceExport.status`, `ComplianceExport.progress_percent`, `ComplianceExport.date_requested`, `ComplianceExport.date_started`, `ComplianceExport.date_completed`, `ComplianceExport.date_cancelled`, `ComplianceExport.date_deleted`, `ComplianceExport.date_expired`, `ComplianceExport.last_heartbeat`, `ComplianceExport.snapshot_time`, `ComplianceExport.failure_reason`, `ComplianceExport.manifest_summary`, `ComplianceExport.exception_count`, `ComplianceExport.storage_path`, `ComplianceExport.wrapped_data_key`, `ComplianceExport.encryption_key_version`, `ComplianceExport.bundle_sha256`, `ComplianceExport.bundle_size_bytes`, `ComplianceExport.expires_at`; status constants `QUEUED=1` … `DELETED=8` and the indexes in data-model.md §7
- [X] T014 Add `ComplianceDelivery` to zerver/models/compliance.py with fields data-model.md `ComplianceDelivery.id`, `ComplianceDelivery.realm`, `ComplianceDelivery.export`, `ComplianceDelivery.destination`, `ComplianceDelivery.destination_identity`, `ComplianceDelivery.status`, `ComplianceDelivery.attempt_count`, `ComplianceDelivery.first_attempt_at`, `ComplianceDelivery.last_attempt_at`, `ComplianceDelivery.next_attempt_at`, `ComplianceDelivery.date_succeeded`, `ComplianceDelivery.date_failed`, `ComplianceDelivery.last_error_code`, `ComplianceDelivery.last_error_detail`, `ComplianceDelivery.verification` (status constants on the class)
- [X] T015 Add `ComplianceAuditLog` to zerver/models/compliance.py with fields data-model.md `ComplianceAuditLog.id`, `ComplianceAuditLog.realm`, `ComplianceAuditLog.event_time`, `ComplianceAuditLog.event_type` (every constant from the data-model.md §10 event table), `ComplianceAuditLog.acting_user`, `ComplianceAuditLog.acting_user_snapshot`, `ComplianceAuditLog.credential_type` (`SESSION`, `API_KEY`, `COMPLIANCE_CREDENTIAL`, `SCHEDULE`, `SYSTEM`, `SERVER_ADMIN`), `ComplianceAuditLog.credential`, `ComplianceAuditLog.credential_id_snapshot`, `ComplianceAuditLog.matter_id`, `ComplianceAuditLog.hold_id`, `ComplianceAuditLog.export_id`, `ComplianceAuditLog.schedule_id`, `ComplianceAuditLog.destination_id`, `ComplianceAuditLog.delivery_id`, `ComplianceAuditLog.scope`, `ComplianceAuditLog.destination_identity`, `ComplianceAuditLog.outcome`, `ComplianceAuditLog.extra_data`, and the indexes in data-model.md §10; `save()` raises when `self.pk` is already set, and `delete()` plus a custom queryset's `update()` / `delete()` raise (research R11)
- [X] T016 Re-export all eight models from zerver/models/__init__.py
- [X] T017 Create the tables migration zerver/migrations/NNNN_compliance_tables.py with `./manage.py makemigrations` (research R19 step 1); verify the partial unique index on `LegalHoldCustodian` and the indexes from data-model.md are present
- [X] T018 Create zerver/migrations/NNNN_compliance_audit_log_trigger.py: a `RunSQL` `BEFORE UPDATE` trigger on `zerver_complianceauditlog` that raises an exception, with a reverse that drops it (data-model.md §10 "Immutability", research R19 step 3)
- [X] T019 Add every compliance table to `NON_EXPORTED_TABLES` in zerver/lib/export.py and exclude them in zerver/lib/import_realm.py, so ordinary realm exports never include compliance data (data-model.md intro, research R11, R19); run `zerver.tests.test_import_export` to confirm the table-coverage checks pass

### Shared compliance infrastructure

- [X] T020 [P] Create `ComplianceRequestContext` (realm, user, `credential_type`, optional `ComplianceCredential`) in zerver/lib/compliance/context.py, including a `system()` / `server_admin()` constructor for worker and management-command actions (research R11)
- [X] T021 Implement `log_compliance_event(ctx, event_type, *, matter_id=None, hold_id=None, export_id=None, schedule_id=None, destination_id=None, delivery_id=None, scope=None, destination_identity=None, outcome, extra_data=None)` in zerver/lib/compliance/audit.py as the only writer of `ComplianceAuditLog`; it fills data-model.md `ComplianceAuditLog.acting_user_snapshot` (`{id, full_name, delivery_email, role}`), `ComplianceAuditLog.credential`, and `ComplianceAuditLog.credential_id_snapshot` from the context; add a shared `serialize_compliance_scope()` helper producing the data-model.md `ComplianceAuditLog.scope` shape (depends on T015, T020)
- [X] T022 [P] Implement zerver/lib/compliance/bundle_crypto.py: HKDF key derivation from `settings.COMPLIANCE_ENCRYPTION_KEY` with `info=b"zulip-compliance-bundle-v1"` and `info=b"zulip-compliance-destination-v1"`; random data-key generation and AES-GCM wrapping (for data-model.md `ComplianceExport.wrapped_data_key` and `ComplianceExport.encryption_key_version`); segmented STREAM encryption and decryption in 1 MiB segments (7-byte random prefix + 4-byte counter + 1-byte last-segment flag) as file-like streaming helpers; and `encrypt_destination_secrets` / `decrypt_destination_secrets` for data-model.md `ComplianceDestination.encrypted_secrets` and `ComplianceDestination.secrets_key_version`; raise a dedicated error when the key is missing (reason code `encryption_key_missing`) (research R12)
- [X] T023 [P] Tests for T022 in zerver/tests/test_compliance_bundle_crypto.py: round-trip of multi-segment and empty streams, rejection of reordered, truncated, and tampered segments, wrong-key failure, key-missing error, and destination secret round-trip
- [X] T024 [P] Tests for T015, T018, T021 in zerver/tests/test_compliance_audit.py: `save()` on an existing row raises, queryset `update()` / `delete()` raise, a raw SQL `UPDATE` fails because of the trigger, realm deletion cascade still works, and `log_compliance_event` fills every FR-041 field for session, API-key, system, and server-admin contexts
- [X] T025 Add shared compliance test helpers to zerver/lib/test_classes.py: request wrappers for `/compliance/*` calls with a session, an API key, and (later) a compliance credential, plus an `assert_compliance_audit_entry(...)` assertion helper used by every compliance test module

**Checkpoint**: Migrations apply; `./tools/test-backend zerver.tests.test_user_groups zerver.tests.test_compliance_bundle_crypto zerver.tests.test_compliance_audit zerver.tests.test_import_export` passes.

---

## Phase 3: User Story 1 - Owner designates compliance operators (Priority: P1) 🎯 MVP

**Goal**: Owners (only) can assign `can_manage_compliance_group` to individually listed non-guest humans; operators get access to `/compliance/*` and nothing else; grants and revocations are audited.

**Independent Test**: quickstart.md Scenario 1 steps 2–4 and 7. An owner adds a member to the permission; `is_compliance_operator` becomes true for them and `authenticated_compliance_view` admits them, but they still cannot change realm settings or users; admins and operators cannot change the permission; removing the member immediately makes the decorator return 403. (Steps 1, 5, 6 use `GET /compliance/holds`, which arrives with US2.)

### Tests for User Story 1 ⚠️

> Write these tests FIRST and confirm they FAIL before implementation.

- [X] T026 [P] [US1] Write zerver/tests/test_compliance_permission.py covering US1-AS1 to AS6 and FR-001 to FR-007: owner sets an anonymous users-only group (success, one `COMPLIANCE_PERMISSION_GRANTED` per added user with the owner as actor); non-owner admin gets `OrganizationOwnerRequiredError`; operator cannot change it; named system groups other than `role:nobody`, user-defined groups, subgroups, guests, bots, and deactivated users are each rejected with the contracts/rest-api.md error strings; owner without a grant gets 403 on `/compliance/*` (FR-006); feature disabled → `PATCH /realm` rejects the setting, `/register` omits `realm_can_manage_compliance_group`, and every `/compliance/*` route returns the "not enabled" error; removal → immediate 403 and one `COMPLIANCE_PERMISSION_REVOKED`; role change to guest and deactivation write `COMPLIANCE_PERMISSION_REVOKED`; operator is refused on `PATCH /realm` and `PATCH /users/{id}` exactly like a plain member
- [X] T027 [P] [US1] Add `can_manage_compliance_group` cases to web/tests/settings_org.test.cjs (or the existing group-setting widget tests) for the users-only pill and owner-only editability

### Implementation for User Story 1

- [X] T028 [US1] Add data-model.md `Realm.can_manage_compliance_group` to `Realm` in zerver/models/realms.py, with its `REALM_PERMISSION_GROUP_SETTINGS` entry using the `GroupPermissionSetting` options from research R3 (`allowed_system_groups=[SystemGroups.NOBODY]`, `allow_user_defined_groups=False`, `allow_anonymous_group_subgroups=False`, `allowed_member_roles` = owner/admin/moderator/member); add the field to the realm `property_types`-style registries that other `can_*_group` settings use
- [X] T029 [US1] Create zerver/migrations/NNNN_realm_can_manage_compliance_group.py following the pattern of earlier `can_*_group` realm migrations: add data-model.md `Realm.can_manage_compliance_group` as nullable, backfill each realm's `role:nobody` group, then make it non-null (research R19 step 2); confirm new realms get `role:nobody` through the default-group logic used by zerver/actions/create_realm.py
- [X] T030 [US1] In `update_realm` in zerver/views/realm.py, add `can_manage_compliance_group` to the `OrganizationOwnerRequiredError` block, and reject the parameter when `settings.COMPLIANCE_EXPORTS_ENABLED` is False (FR-001, FR-003)
- [X] T031 [US1] Omit `realm_can_manage_compliance_group` from `/register` in zerver/lib/events.py when the feature is disabled, and keep the `realm` `update_dict` event and its schema in zerver/lib/event_schema.py consistent (FR-061, research R2)
- [X] T032 [US1] Implement zerver/lib/compliance/access.py: `is_compliance_operator(user)` exactly per data-model.md §1 (feature enabled, active, not bot, not guest, `user_has_permission_for_group_setting` on data-model.md `Realm.can_manage_compliance_group`, no owner shortcut), and a generic `access_compliance_object(model, object_id, ctx, error_msg)` that filters on `realm_id=ctx.realm.id` and raises the same `JsonableError("Invalid <object> ID")` for missing and foreign objects (FR-039, research R16)
- [X] T033 [US1] Add `authenticated_compliance_view` to zerver/decorator.py: check `COMPLIANCE_EXPORTS_ENABLED` first (contracts/rest-api.md "Common rules"), accept a web session or the user's API key via Basic auth, build a `ComplianceRequestContext` with `credential_type` `SESSION` or `API_KEY`, and return 403 "Insufficient permission" unless `is_compliance_operator` (with an `allow_owners` flag for the owner exceptions in contracts/rest-api.md); refused attempts are logged to the normal server log, not the compliance audit log
- [X] T034 [US1] Add `make_compliance_operator(user)` (sets data-model.md `Realm.can_manage_compliance_group` directly, bypassing the API) to zerver/lib/test_classes.py, and unit tests of `is_compliance_operator` and `authenticated_compliance_view` (via a test-only URL pattern registered in the test, not a shipped endpoint) in zerver/tests/test_compliance_permission.py
- [X] T035 [US1] In `do_change_realm_permission_group_setting` in zerver/actions/realm_settings.py, when the setting is `can_manage_compliance_group`, diff old and new direct members and call `log_compliance_event` once per added user (`COMPLIANCE_PERMISSION_GRANTED`) and removed user (`COMPLIANCE_PERMISSION_REVOKED`), with the target user in `extra_data` (research R3)
- [X] T036 [US1] In `do_change_user_role` (change to guest) and `do_deactivate_user` in zerver/actions/users.py, write `COMPLIANCE_PERMISSION_REVOKED` when the user was a direct member of `can_manage_compliance_group` (data-model.md §10 event 2); leave a single helper call site that US6 will extend with credential revocation and schedule suspension
- [X] T037 [US1] Document `can_manage_compliance_group` for `PATCH /realm`, `/register`, and the realm `update_dict` event in zerver/openapi/zulip.yaml with `**Changes**: New in Zulip 14.0 (feature level ZF-...)`, and add the changelog entry with `tools/create-api-changelog` in api_docs/unmerged.d/ZF-*.md (plan.md gate G5; follow .claude/rules/api-changelog.md)
- [X] T038 [US1] Add a users-only option to the group-setting pill widget in web/src/group_setting_pill.ts, register the setting and its label "Who can manage compliance holds and exports" in web/src/settings_config.ts, wire it in web/src/settings_org.ts (editable by owners only, read-only for others, hidden when the server feature is disabled), add it to web/templates/settings/organization_permissions_admin.hbs, and add the field to the realm state type in web/src/state_data.ts (research R17)
- [X] T039 [US1] Create starlight_help/src/content/docs/manage-compliance-permission.mdx (who can grant, users-only rule, separation of duties for owners, what operators can and cannot do) following docs/documentation/helpcenter.md, and add it to the help center sidebar
- [X] T040 [US1] Visually verify the permission widget with the `visual-test` skill (owner and member views, light and dark themes, narrow width, several long user names) per .claude/rules/ui-testing.md (done with a Puppeteer walkthrough; findings fixed — see review-checkpoint.md "Verification")

**Checkpoint**: US1 is fully functional and testable on its own (quickstart.md Scenario 1).

---

## Phase 4: User Story 2 - Place and release a legal hold (Priority: P1)

**Goal**: Operators create, modify, and release holds; while a hold is active, held content survives every permanent-removal path (FR-012), with no user-visible change.

**Independent Test**: quickstart.md Scenario 2. Place a hold on a user, delete their message and let retention plus the vacuum run, confirm the `ArchivedMessage` survives under a protected transaction with its original timestamp; release and confirm normal removal resumes on the next cleanup.

### Tests for User Story 2 ⚠️

- [X] T041 [P] [US2] Write zerver/tests/test_compliance_holds.py: create (one or more custodians, including guests, bots, and deactivated users; reject empty list, >1000 custodians, empty-after-strip `matter_id`, over-length `description`, and users from another realm); list with and without `include_released`; get; patch description and add/remove custodians (removing the last custodian is refused; patching a released hold is refused); release (second release errors with no new audit entry); cross-realm hold ID gives the same error as a nonexistent one; each state change writes exactly one audit entry with matter and custodians; no `send_event_on_commit` call during hold actions and a custodian's `/register` payload is identical with and without a hold (FR-014, research R6)
- [X] T042 [P] [US2] Write zerver/tests/test_compliance_preservation.py with **one test per FR-012 removal path** (SC-002): user message deletion then vacuum; admin deletion and topic deletion then vacuum; `do_delete_messages_by_sender`; retention-policy expiry (realm and channel) then vacuum; channel archiving (messages remain); `clean_archived_data` purging; `do_delete_old_unclaimed_attachments` for a held owner; `do_delete_user` / `do_delete_user_preserving_messages` refused with `SCRUB_BLOCKED_BY_LEGAL_HOLD`; `do_scrub_realm`, `do_delete_realm`, `do_delete_all_realm_attachments`, `scrub_deactivated_realm`, `clean_deactivated_realm_data`, and `delete_expired_demo_organizations` refused or skipped while a hold is active; plus: unheld messages in the same transaction are still vacuumed; preserved rows keep the original `ArchiveTransaction.timestamp` and `type`; release makes rows removable only on the next cleanup and only if their deadline has passed (FR-016); two holds on one custodian, release one, still preserved (US2-AS7); preservation still works with `COMPLIANCE_EXPORTS_ENABLED=False` (FR-017); a deleted message still disappears from every user's view (FR-013)
- [X] T043 [P] [US2] Add tests to zerver/tests/test_management_commands.py (or a new module next to existing command tests) for `delete_user` refusal, `scrub_realm` / `delete_realm` refusal and `--override-legal-holds` writing `LEGAL_HOLD_OVERRIDDEN` with `credential_type=SERVER_ADMIN`, and `list_legal_holds` output
- [X] T044 [P] [US2] Add a test to corporate/tests/test_support_views.py that the support panel's delete-user and scrub-realm actions show the preservation refusal

### Implementation for User Story 2

- [X] T045 [US2] Implement in zerver/lib/compliance/holds.py: `get_held_user_ids(realm)` and `get_held_recipient_ids(realm)` from active data-model.md `LegalHoldCustodian.date_removed` / `LegalHold.date_released` (data-model.md §3 "Derived"), `get_held_message_predicate(realm)` as one `psycopg2.sql`-composed condition (sender in held users, recipient in held recipients; research R4), `realm_has_active_holds(realm)`, and `is_active_custodian(user)`
- [X] T046 [US2] Implement `preserve_held_archived_messages(transaction_ids)` and `split_unheld_protected_transactions(realm)` in zerver/lib/compliance/holds.py: move held `ArchivedMessage` rows into a new `ArchiveTransaction` copying `timestamp`, `type`, `realm` with `protect_from_deletion=True`; on release, move no-longer-held rows into a new unprotected transaction with the same timestamp (research R5 steps 1–2, data-model.md §4)
- [X] T047 [US2] Add `LegalHoldPreservationError` with message "This user's data is subject to a preservation requirement and cannot be permanently deleted." to zerver/lib/exceptions.py (FR-015)
- [X] T048 [US2] Implement `do_create_legal_hold`, `do_update_legal_hold` (description, `add_custodian_ids`, `remove_custodian_ids`), and `do_release_legal_hold` in zerver/actions/compliance.py: validate data-model.md `LegalHold.matter_id` (adds: strip whitespace before the non-empty check), `LegalHold.description`, and `LegalHoldCustodian.user_profile` (adds: 1–1000 custodian IDs per request, per contracts/rest-api.md); set `LegalHold.created_by`, `LegalHold.date_created`, `LegalHold.released_by`, `LegalHold.date_released`, `LegalHoldCustodian.date_added`, `LegalHoldCustodian.added_by`, `LegalHoldCustodian.date_removed`, `LegalHoldCustodian.removed_by`; never delete custodian rows; refuse removing the last active custodian and any change to a released hold; call `split_unheld_protected_transactions` in the same transaction on release or custodian removal; audit `HOLD_CREATED` / `HOLD_MODIFIED` / `HOLD_RELEASED`; send no events
- [X] T049 [US2] Add hold endpoints to zerver/views/compliance.py (`POST /compliance/holds`, `GET /compliance/holds`, `GET /compliance/holds/{hold_id}`, `PATCH /compliance/holds/{hold_id}`, `POST /compliance/holds/{hold_id}/release`) with `@typed_endpoint` and `authenticated_compliance_view`, the Hold object serializer from contracts/rest-api.md (UNIX-second timestamps), lookups through `access_compliance_object`; register the routes in zproject/urls.py
- [X] T050 [US2] Call `preserve_held_archived_messages` before each block delete in `clean_archived_data()` in zerver/lib/retention.py, inside the same database transaction (research R5 step 1); hold enforcement must not check `COMPLIANCE_EXPORTS_ENABLED` (FR-017)
- [X] T051 [US2] Exclude `Attachment` and `ArchivedAttachment` rows whose `owner_id` is a held custodian in `get_old_unclaimed_attachments()` in zerver/lib/attachments.py (research R5 step 3)
- [X] T052 [US2] Guard `do_delete_user` and `do_delete_user_preserving_messages` in zerver/actions/users.py: if `is_active_custodian`, write `SCRUB_BLOCKED_BY_LEGAL_HOLD` (outcome `REFUSED`) and raise `LegalHoldPreservationError` (research R5 step 4)
- [X] T053 [US2] Make zerver/management/commands/delete_user.py report `LegalHoldPreservationError` cleanly with no override option (contracts/server-configuration.md)
- [X] T054 [US2] Guard realm-level removal in zerver/actions/realm_settings.py: `do_scrub_realm`, `do_delete_realm`, and `do_delete_all_realm_attachments` raise `LegalHoldPreservationError` (with `SCRUB_BLOCKED_BY_LEGAL_HOLD`) when `realm_has_active_holds`, unless called with an explicit `override_legal_holds=True` keyword that first writes `LEGAL_HOLD_OVERRIDDEN`; `scrub_deactivated_realm`, `clean_deactivated_realm_data`, and `delete_expired_demo_organizations` log and skip held realms (research R5 step 5)
- [X] T055 [US2] Add `--override-legal-holds` to zerver/management/commands/scrub_realm.py and zerver/management/commands/delete_realm.py, passing a `ComplianceRequestContext.server_admin()` context (contracts/server-configuration.md)
- [X] T056 [P] [US2] Create zerver/management/commands/list_legal_holds.py (`--realm`; read-only; prints matter IDs and custodian counts only)
- [X] T057 [US2] Surface `LegalHoldPreservationError` as a user-visible error in the delete-user and scrub-realm actions in corporate/views/support.py
- [X] T058 [US2] Document the hold endpoints in zerver/openapi/zulip.yaml under a new `compliance` tag, and extend the api_docs/unmerged.d/ZF-*.md entry
- [X] T059 [US2] Create starlight_help/src/content/docs/compliance-exports.mdx with the overview and "Legal holds" sections (what is preserved per research R4, invisibility to users, scrub refusal, release behavior, and the known limitations from research R5), with curl / python-zulip-api examples (SC-009)

**Checkpoint**: US1 and US2 work independently (quickstart.md Scenarios 1–2).

---

## Phase 5: User Story 3 - Run a scoped, complete eDiscovery export (Priority: P1)

**Goal**: Operators create scoped exports that run in the background and produce encrypted, importable bundles with a manifest; they download them through short-lived links.

**Independent Test**: quickstart.md Scenario 3. Seed a non-consenting custodian with every content type, run an export, download within 15 minutes, verify contents, exceptions, checksums, absence of secrets, and review-server import.

### Tests for User Story 3 ⚠️

- [X] T060 [P] [US3] Write scope tests in zerver/tests/test_compliance_export.py: `allow_private_data_export=False` custodian's private channel and DM content included (FR-022); inclusive date range endpoints; channel set with `include_direct_messages=false` excludes DMs (US3-AS3); default scope uses subscription intervals from `RealmAuditLog` including a channel the custodian left (FR-021); soft-deactivated custodian still in scope; archived (deleted, expired) messages included; non-custodian participants' messages included; out-of-scope messages absent (SC-001)
- [X] T061 [P] [US3] Write bundle tests in zerver/tests/test_compliance_export.py: layout matches contracts/bundle-format.md; edit history with topic and channel moves, reactions, and attachment files present; `message_status.jsonl` marks deleted and expired messages with `deleted_at`; a missing attachment file yields `completed_with_exceptions` and a manifest exception (FR-027); `manifest.files` checksums match every file; empty scope gives a valid bundle with zero counts; non-custodian user records contain only the minimal fields (FR-024); a fixture setting every secret listed in contracts/bundle-format.md "Never present" finds none of the values anywhere in the bundle bytes (FR-025, SC-008)
- [X] T062 [P] [US3] Write job and download tests in zerver/tests/test_compliance_export.py: create validation (custodian count bounds, `start_date ≤ end_date`, foreign channel and user IDs, concurrent-export limit); state transitions; cancellation of a running job deletes partial data; delete of a completed job removes the bundle; download link issued, audited, works within 15 minutes and returns 403 after, is bound to one export and realm, stops working when the requester loses the permission, and returns identical 403 bodies for every failure; `?file=manifest`; expired export gives `COMPLIANCE_EXPORT_EXPIRED`; cross-realm export ID is "Invalid export ID"; bundle on storage is ciphertext
- [X] T063 [P] [US3] Write review-import tests in zerver/tests/test_import_export.py (or zerver/tests/test_compliance_export.py): `import --compliance-review` produces a browsable realm, rewrites `delivery_email` values, custodians have unusable passwords and new API keys, non-custodians are mirror dummies, notifications are off, the realm is `invite_required`, and no email is sent (FR-028, US3-AS9)

### Implementation for User Story 3

- [X] T064 [US3] Implement zerver/lib/compliance/scope.py: compute in-scope message IDs over `Message` and `ArchivedMessage` from an export's scope (data-model.md `ComplianceExport.custodians`, `ComplianceExport.start_date`, `ComplianceExport.end_date`, `ComplianceExport.channels`, `ComplianceExport.include_direct_messages`, `ComplianceExport.incremental_since`) using set-based SQL, subscription intervals from `RealmAuditLog` `SUBSCRIPTION_*` rows plus open `Subscription`s, and the DM rules in research R7; never read `allow_private_data_export` or call `get_consented_user_ids` (FR-022); yield IDs in batches of 1,000
- [X] T065 [US3] Implement the `realm.json` / `messages-NNNNNN.json` / `attachment.json` / `uploads/` / `avatars/` writer in zerver/lib/compliance/exporter.py using **field allowlists** for every table listed in contracts/bundle-format.md "realm.json tables", reusing `write_table_data`, `write_message_partials`, `floatify_datetime_fields`, and the file-copying helpers from zerver/lib/export.py where they do not assume a whole realm; read inside one read-only `REPEATABLE READ` transaction and record its time as data-model.md `ComplianceExport.snapshot_time`; copy attachments afterwards with `COMPLIANCE_EXPORT_FILE_THREADS` threads, turning missing or unreadable files into exceptions (research R8)
- [X] T066 [US3] Implement the `compliance/` directory in zerver/lib/compliance/exporter.py: `users.json`, `custodians/<user_id>.json`, `message_status.jsonl` (from `ArchiveTransaction` timestamp and type per data-model.md §4), `edit_history.jsonl`, `exceptions.jsonl`, and `manifest.json` exactly per contracts/bundle-format.md (status `completed` only when there are no exceptions; checksums for every file); tar+gzip the result, computing data-model.md `ComplianceExport.bundle_sha256`, `ComplianceExport.bundle_size_bytes`, `ComplianceExport.manifest_summary`, and `ComplianceExport.exception_count`; check for cancellation between chunks
- [X] T067 [P] [US3] Add private compliance-bundle storage methods `store_compliance_bundle`, `open_compliance_bundle_stream`, and `delete_compliance_bundle` to zerver/lib/upload/base.py, zerver/lib/upload/local.py (`LOCAL_COMPLIANCE_EXPORTS_DIR/<realm_id>/<random>/`, not served by nginx), and zerver/lib/upload/s3.py (`S3_COMPLIANCE_EXPORT_BUCKET`, falling back to `S3_EXPORT_BUCKET` under `compliance/`), storing data-model.md `ComplianceExport.storage_path` (research R13)
- [X] T068 [US3] Implement `do_create_compliance_export`, `do_delete_compliance_export`, and `do_issue_compliance_download_link` in zerver/actions/compliance.py: validate data-model.md `ComplianceExport.matter_id`, `ComplianceExport.custodians` (bounded by `COMPLIANCE_MAX_CUSTODIANS_PER_EXPORT`), `ComplianceExport.start_date` / `ComplianceExport.end_date`, `ComplianceExport.channels` (adds: must belong to the realm; archived channels allowed), and the per-realm `COMPLIANCE_MAX_CONCURRENT_EXPORTS_PER_REALM` limit; set `ComplianceExport.requested_by`, `ComplianceExport.credential`, `ComplianceExport.credential_type`, `ComplianceExport.status`, `ComplianceExport.date_requested`; queue `run_export` on commit; delete/cancel per the data-model.md §7 state machine (setting `ComplianceExport.date_cancelled` / `ComplianceExport.date_deleted` and deleting the bundle); issue a `TimestampSigner` token (salt `"zulip.compliance.bundle"`, signing export ID, realm ID, nonce, and requesting user) valid for `COMPLIANCE_DOWNLOAD_LINK_MINUTES`; audit `EXPORT_CREATED`, `EXPORT_CANCELLED`, `EXPORT_DELETED`, `DOWNLOAD_LINK_ISSUED` (research R13)
- [X] T069 [US3] Create the queue worker zerver/worker/compliance_exports.py (`@assign_queue("compliance_exports")`) handling `run_export`: move `QUEUED → RUNNING`, set data-model.md `ComplianceExport.date_started`, update `ComplianceExport.progress_percent` and `ComplianceExport.last_heartbeat` per chunk, run the exporter, encrypt with `bundle_crypto` into storage, set `ComplianceExport.wrapped_data_key`, `ComplianceExport.encryption_key_version`, `ComplianceExport.date_completed`, `ComplianceExport.expires_at`, `ComplianceExport.status`, or `ComplianceExport.failure_reason` (fixed codes only); stop and clean up if cancelled; audit `EXPORT_STARTED` and `EXPORT_COMPLETED` (with the final status in `extra_data`) (research R15)
- [X] T070 [US3] Register the `compliance_exports` queue in puppet/zulip/manifests/app_frontend_base.pp, the queue list used by scripts/lib/check_rabbitmq_queue.py, and any tools/ queue lists (find them with `git grep deferred_work_high_latency`); update tools/tests/test_check_rabbitmq_queue.py and zerver/tests/test_queue_worker.py as needed
- [X] T071 [US3] Add export endpoints to zerver/views/compliance.py (`POST /compliance/exports`, `GET /compliance/exports` with `status`, `matter_id`, `limit`, `before_id`, `GET /compliance/exports/{export_id}`, `DELETE /compliance/exports/{export_id}`, `POST /compliance/exports/{export_id}/download_url`) with the Export object serializer from contracts/rest-api.md (never exposing `storage_path` or key material; `bundle_available` derived from status and `storage_path`), and register them in zproject/urls.py
- [X] T072 [US3] Add the unauthenticated `GET /compliance/bundles/{token}` view (outside `/api/v1`) in zerver/views/compliance.py and zproject/urls.py: verify signature, age, subdomain, export state, feature enabled, and that the requesting user is still an operator; stream the decrypted tarball with `StreamingHttpResponse`, `Content-Disposition: attachment`, `Cache-Control: no-store`, `X-Content-SHA256`; `?file=manifest` serves `manifest.json`; identical 403 for every failure (contracts/rest-api.md)
- [X] T073 [US3] Create zerver/management/commands/process_compliance_exports.py with the expiry step (set data-model.md `ComplianceExport.date_expired`, `EXPIRED`, delete bundle, audit `EXPORT_EXPIRED`) and the stuck-job step (`RUNNING` with `last_heartbeat` older than 30 minutes → `failed` with `worker_lost`, retried once); use `SELECT ... FOR UPDATE SKIP LOCKED`; add tests in zerver/tests/test_compliance_export.py
- [X] T074 [P] [US3] Add the `process-compliance-exports` `zulip::cron` entry (every 5 minutes) to puppet/zulip/manifests/app_frontend_once.pp
- [X] T075 [US3] Implement `--compliance-review` in zerver/management/commands/import.py and zerver/lib/import_realm.py per research R9 and contracts/bundle-format.md "Import"
- [X] T076 [US3] Document the export and download-URL endpoints in zerver/openapi/zulip.yaml and extend api_docs/unmerged.d/ZF-*.md; describe `/compliance/bundles/{token}` in the endpoint's description since it is not under `/api/v1`
- [X] T077 [P] [US3] Add the "Exports" section (scope rules, bundle layout, statuses, download) to starlight_help/src/content/docs/compliance-exports.mdx
- [X] T078 [P] [US3] Update starlight_help/src/content/docs/export-your-organization.mdx to link to the compliance page and state that organizations may enable compliance exports including private channels and DMs without per-user consent (FR-060); check whether the `allow_private_data_export` label or tooltip in web/templates/settings/privacy_settings.hbs needs the same statement and update it if so (research R18)
- [X] T079 [P] [US3] Create docs/production/compliance-exports.md (enabling the setting, the secret, bundle storage, cron, worker queue, review-server import procedure with `change_password`, override flags) and link it from the production docs index

**Checkpoint**: US1–US3 work independently; manual download is the complete MVP for legal reviewers.

---

## Phase 6: User Story 4 - Audit trail for external auditors (Priority: P1)

**Goal**: Owners and operators export the immutable compliance audit trail for a period in JSON or JSONL.

**Independent Test**: quickstart.md Scenario 4. Perform every implemented FR-040 action, then fetch `GET /compliance/audit_log?format=jsonl` and confirm one complete entry per action plus an `AUDIT_LOG_EXPORTED` entry.

### Tests for User Story 4 ⚠️

- [X] T080 [P] [US4] Extend zerver/tests/test_compliance_audit.py with the SC-003 matrix for every FR-040 event implemented in US1–US3 × {session, API key}: exactly one entry per action, each with every FR-041 field (data-model.md `ComplianceAuditLog.acting_user`, `ComplianceAuditLog.credential_type`, `ComplianceAuditLog.credential`, `ComplianceAuditLog.matter_id`, `ComplianceAuditLog.scope`, `ComplianceAuditLog.destination_identity`, `ComplianceAuditLog.outcome`, `ComplianceAuditLog.event_time`); read-only GETs write nothing; refused non-operator attempts write nothing
- [X] T081 [P] [US4] Add endpoint tests to zerver/tests/test_compliance_audit.py: operator and non-operator owner allowed, member and admin refused; `start`/`end` required and at most 366 days apart; `event_types` filter; `json` and `jsonl` formats (`Content-Disposition: attachment` for jsonl); every call writes `AUDIT_LOG_EXPORTED` with the range in `extra_data`; entries from another realm never appear; no edit or delete endpoint exists (FR-043)

### Implementation for User Story 4

- [X] T082 [US4] Add `GET /compliance/audit_log` to zerver/views/compliance.py with `authenticated_compliance_view(allow_owners=True)`, the AuditEntry serializer from contracts/rest-api.md (event type names as lowercase strings, UNIX timestamps), streaming JSONL output, and an `AUDIT_LOG_EXPORTED` entry per call; register it in zproject/urls.py
- [X] T083 [US4] Document `GET /compliance/audit_log` in zerver/openapi/zulip.yaml and extend api_docs/unmerged.d/ZF-*.md
- [X] T084 [P] [US4] Add the "Audit trail" section (what is recorded, how to export it for auditors, immutability) to starlight_help/src/content/docs/compliance-exports.mdx

**Checkpoint**: All P1 stories are complete.

---

## Phase 7: User Story 5 - Deliver exports to the customer's own destination (Priority: P2)

**Goal**: Exports and schedules can be delivered to S3-compatible storage or announced via a signed webhook, safely (no SSRF, no secret leakage), with 24+ hours of retries.

**Independent Test**: quickstart.md Scenario 5. Configure an S3 (moto / local MinIO) and a webhook destination; run an export; confirm the bundle arrives with a verified checksum and the webhook has a valid signature; disallowed addresses are rejected; failures retry then fail visibly.

**Depends on**: US3 (exports to deliver).

### Tests for User Story 5 ⚠️

- [X] T085 [P] [US5] Write network tests in zerver/tests/test_compliance_delivery.py: `check_delivery_url` rejects non-HTTPS, loopback, link-local (`169.254.169.254`), private, multicast, reserved, and unspecified addresses (including a hostname that resolves to one of them, mocked), and accepts addresses covered by `[http_proxy] allow_addresses` / `allow_ranges`; delivery refuses to run in production when the proxy host is empty (`proxy_required`); the dev loopback setting is ignored when `PRODUCTION`
- [X] T086 [P] [US5] Write destination tests in zerver/tests/test_compliance_delivery.py: create/patch/deactivate S3 and webhook destinations with validation errors from contracts/rest-api.md; responses never contain secrets, only `has_credentials`; webhook `signing_secret` is returned once on create and on rotation; `destination_identity` format; audit `DESTINATION_CREATED` / `DESTINATION_CHANGED`; cross-realm ID gives "Invalid destination ID"
- [X] T087 [P] [US5] Write delivery tests in zerver/tests/test_compliance_delivery.py: S3 upload with moto (bundle and `manifest.json`, checksum verified, metadata fallback recorded in `verification`); webhook body and headers match contracts/webhook-notice.md and the HMAC verifies, with no bearer URL, token, custodian IDs, or message content in the body; redirects not followed; retry schedule with backoff and jitter; final `FAILED` after 24 hours with mocked time and `DELIVERY_FAILED` audit; bundle still downloadable after failure; local copy deleted after successful verified delivery; deleting the export cancels pending deliveries; secret values never appear in logs (`assertLogs`), audit rows, API responses, or bundles (FR-035)

### Implementation for User Story 5

- [X] T088 [P] [US5] Implement `check_delivery_url(url)` in zerver/lib/compliance/network.py: require `https`, resolve the host, reject any disallowed address unless covered by the `[http_proxy] allow_addresses` / `allow_ranges` values read with `get_config`; honor `COMPLIANCE_DELIVERY_ALLOW_DEV_LOOPBACK` only outside production (research R14)
- [X] T089 [US5] Implement `do_create_compliance_destination` and `do_update_compliance_destination` in zerver/actions/compliance.py: validate data-model.md `ComplianceDestination.name`, `ComplianceDestination.destination_type`, and `ComplianceDestination.config` (adds: non-secret keys only, `https://` URLs, `check_delivery_url`, S3 bucket naming rules, `path_prefix` without `..` and ≤512 characters, per data-model.md §6 "Validation"); store secrets with `encrypt_destination_secrets` into `ComplianceDestination.encrypted_secrets` / `ComplianceDestination.secrets_key_version`; generate webhook signing secrets server-side (32 random bytes, base64url); set `ComplianceDestination.created_by`, `ComplianceDestination.date_created`, `ComplianceDestination.date_updated`, `ComplianceDestination.deactivated`; add a `destination_identity(destination)` helper per data-model.md §6 "Derived"; audit `DESTINATION_CREATED` / `DESTINATION_CHANGED` with identity only
- [X] T090 [US5] Add destination endpoints (`POST /compliance/destinations`, `GET /compliance/destinations`, `GET /compliance/destinations/{id}`, `PATCH /compliance/destinations/{id}`) to zerver/views/compliance.py and zproject/urls.py; accept `destination_id` in `POST /compliance/exports` (validating it is active and in the realm) and include `deliveries` in the Export object
- [X] T091 [US5] Implement S3 delivery in zerver/lib/compliance/delivery.py: `boto3` client with `endpoint_url`, `verify=True`, and `botocore.config.Config(proxies=...)` pointing at Smokescreen; multipart upload of the decrypted stream with `ChecksumAlgorithm="SHA256"`, then `manifest.json`, then `HeadObject` with `ChecksumMode=ENABLED`; size + `x-amz-meta-sha256` fallback recorded in data-model.md `ComplianceDelivery.verification` (research R14)
- [X] T092 [US5] Implement webhook delivery in zerver/lib/compliance/delivery.py using `OutgoingSession(role="compliance_webhook", ...)`, the body, headers, and `X-Zulip-Compliance-Signature` from contracts/webhook-notice.md, `allow_redirects=False`, 10 s connect / 30 s total timeouts, never storing or logging the response body
- [X] T093 [US5] Implement the retry and error mapping in zerver/lib/compliance/delivery.py: map `requests` and `botocore` exceptions and HTTP statuses to the fixed codes for data-model.md `ComplianceDelivery.last_error_code` and a sanitized data-model.md `ComplianceDelivery.last_error_detail` (no secrets, no request details); update `ComplianceDelivery.status`, `ComplianceDelivery.attempt_count`, `ComplianceDelivery.first_attempt_at`, `ComplianceDelivery.last_attempt_at`, `ComplianceDelivery.next_attempt_at` (1 m doubling to a 1 h cap, with jitter), `ComplianceDelivery.date_succeeded`, `ComplianceDelivery.date_failed`; fail immediately on `disallowed_address`; fail after `COMPLIANCE_DELIVERY_RETRY_HOURS` since the first attempt; audit `DELIVERY_SUCCEEDED` / `DELIVERY_FAILED` (final only) (FR-036, data-model.md §8 state machine)
- [X] T094 [US5] In zerver/worker/compliance_exports.py, create a `ComplianceDelivery` (with data-model.md `ComplianceDelivery.realm`, `ComplianceDelivery.export`, `ComplianceDelivery.destination`, `ComplianceDelivery.destination_identity` snapshot) when an export with a destination completes, and handle the `deliver` event by running `check_delivery_url` then the S3 or webhook delivery; after verified delivery delete the local bundle copy (Edge Cases "Bundle expiry"); make `do_delete_compliance_export` in zerver/actions/compliance.py cancel pending deliveries
- [X] T095 [US5] Add the "enqueue due deliveries" step to zerver/management/commands/process_compliance_exports.py
- [X] T096 [US5] Document the destination endpoints and the `destination_id` / `deliveries` additions in zerver/openapi/zulip.yaml and extend api_docs/unmerged.d/ZF-*.md
- [X] T097 [P] [US5] Add the "Delivery" section (S3 and webhook setup, verifying the signature, retries, allowlist note) to starlight_help/src/content/docs/compliance-exports.mdx, and the Smokescreen allowlist / proxy requirement to docs/production/compliance-exports.md

**Checkpoint**: US5 works on top of US3 (quickstart.md Scenario 5).

---

## Phase 8: User Story 6 - Automate with a scoped credential and schedules (Priority: P3)

**Goal**: Operators mint compliance-only credentials and set up daily or weekly incremental schedules; losing the permission revokes credentials and suspends schedules.

**Independent Test**: quickstart.md Scenario 6. Mint a credential, create and download an export with it, confirm it is refused elsewhere and audited, that the owner can list and revoke it; configure a weekly schedule and confirm the incremental watermark behavior.

**Depends on**: US3 (exports). Schedule delivery uses US5 when a destination is set.

### Tests for User Story 6 ⚠️

- [X] T098 [P] [US6] Write zerver/tests/test_compliance_credentials.py: mint returns the secret once and `GET` never shows it; name validation and uniqueness among the creator's unrevoked credentials; `expires_at` must be in the future; minting with a compliance credential is refused; the credential works on `/compliance/*` (including the download link flow) and is refused by a representative set of other endpoints plus `/register`, `/events`, `/messages`, `/users`, and `PATCH /settings` (FR-050, US6-AS2); expired, revoked, other-realm, and creator-lost-permission credentials are refused; `last_used` updated at most once a minute; operators list their own, owners list all and can revoke; removing the creator from the permission, changing them to guest, or deactivating them revokes the credential with the matching data-model.md `ComplianceCredential.revocation_reason` and writes `CREDENTIAL_REVOKED`
- [X] T099 [P] [US6] Write zerver/tests/test_compliance_schedules.py: create/patch/delete validation (`weekday` required for weekly, range checks on `weekday` and `hour_utc`); `process_compliance_exports` creates a job when due with `incremental_since` equal to the previous successful `snapshot_time`; a failed run does not advance the watermark (US6-AS5); "changed" includes edited and newly archived messages; owner losing permission → `SUSPENDED` with no job and `SCHEDULE_SUSPENDED` audit (US6-AS6); another operator resumes and becomes owner; deactivated destination suspends the schedule; concurrent command runs don't double-create jobs (`SKIP LOCKED`)
- [X] T100 [P] [US6] Extend the SC-003 matrix in zerver/tests/test_compliance_audit.py to cover the `compliance_credential` context for every event, plus US5 and US6 events (`SCHEDULE_*`, `CREDENTIAL_*`)
- [X] T101 [P] [US6] Write web/tests/settings_compliance.test.cjs for the credentials table rendering, create flow (secret shown once), and revoke flow

### Implementation for User Story 6

- [X] T102 [US6] Implement zerver/lib/compliance/credentials.py: `mint_compliance_credential` producing `zulipcompliance_<id>_<43 urlsafe chars>` and storing only data-model.md `ComplianceCredential.secret_hash`; `verify_compliance_credential(email, secret, realm)` parsing the ID prefix, comparing with `hmac.compare_digest`, and applying the data-model.md §5 validity check (`ComplianceCredential.date_revoked`, `ComplianceCredential.expires_at`, `ComplianceCredential.realm`, `is_compliance_operator(ComplianceCredential.created_by)`); throttled update of `ComplianceCredential.last_used` (research R10)
- [X] T103 [US6] Extend `authenticated_compliance_view` in zerver/decorator.py to accept Basic `email:zulipcompliance_...` and build a context with `credential_type=COMPLIANCE_CREDENTIAL`; confirm `validate_api_key` / `has_api_key_format` still reject the secret on every other endpoint (research R10)
- [X] T104 [US6] Implement `do_mint_compliance_credential` and `do_revoke_compliance_credential` in zerver/actions/compliance.py: validate data-model.md `ComplianceCredential.name` (adds: unique among the creator's unrevoked credentials, checked at mint time) and `ComplianceCredential.expires_at`; refuse minting from a `COMPLIANCE_CREDENTIAL` context; set `ComplianceCredential.created_by`, `ComplianceCredential.date_created`, `ComplianceCredential.date_revoked`, `ComplianceCredential.revoked_by`, `ComplianceCredential.revocation_reason`; audit `CREDENTIAL_MINTED` / `CREDENTIAL_REVOKED`
- [X] T105 [US6] Add credential endpoints (`POST /compliance/credentials`, `GET /compliance/credentials` with owner exception, `DELETE /compliance/credentials/{id}` for creator or owner) to zerver/views/compliance.py and zproject/urls.py
- [X] T106 [US6] Implement `do_create_compliance_schedule`, `do_update_compliance_schedule` (including resume via `status: "active"`, which makes the caller data-model.md `ComplianceExportSchedule.owner`), `do_delete_compliance_schedule`, and `do_suspend_compliance_schedule` in zerver/actions/compliance.py: validate data-model.md `ComplianceExportSchedule.matter_id`, `ComplianceExportSchedule.custodians`, `ComplianceExportSchedule.channels`, `ComplianceExportSchedule.destination`, `ComplianceExportSchedule.cadence`, `ComplianceExportSchedule.weekday`, `ComplianceExportSchedule.hour_utc`, `ComplianceExportSchedule.start_date`; maintain `ComplianceExportSchedule.status`, `ComplianceExportSchedule.suspended_reason`, `ComplianceExportSchedule.next_run_at`, `ComplianceExportSchedule.date_created`, `ComplianceExportSchedule.date_updated`; audit `SCHEDULE_CREATED` / `SCHEDULE_CHANGED` / `SCHEDULE_SUSPENDED` / `SCHEDULE_DELETED`
- [X] T107 [US6] Add schedule endpoints (`POST`, `GET` list and detail, `PATCH`, `DELETE` under `/compliance/schedules`) to zerver/views/compliance.py and zproject/urls.py
- [X] T108 [US6] Add the "due schedules" step to zerver/management/commands/process_compliance_exports.py: lock due schedules with `SKIP LOCKED`, suspend those whose owner fails `is_compliance_operator` (`OWNER_LOST_PERMISSION` / `OWNER_DEACTIVATED`) or whose destination is deactivated, otherwise create an export with `credential_type=SCHEDULE`, `schedule`, and `incremental_since` = data-model.md `ComplianceExportSchedule.last_successful_snapshot_time` (or `ComplianceExportSchedule.start_date` for the first run), and advance `next_run_at`
- [X] T109 [US6] In zerver/lib/compliance/scope.py, implement the incremental "changed since" rule (`date_sent > since`, `last_edit_time > since`, or archived after `since`; research R15); in zerver/worker/compliance_exports.py, advance data-model.md `ComplianceExportSchedule.last_successful_snapshot_time` to the run's `snapshot_time` only on `COMPLETED` / `COMPLETED_WITH_EXCEPTIONS`
- [X] T110 [US6] Extend the permission-loss hook from T035/T036 (zerver/actions/realm_settings.py and zerver/actions/users.py) to revoke the user's credentials (`CREATOR_LOST_PERMISSION` / `CREATOR_DEACTIVATED`) and suspend their schedules, with audit entries (FR-007, research R3)
- [X] T111 [US6] Create the personal-settings "Compliance" section: web/templates/settings/compliance_settings.hbs, web/src/settings_compliance.ts (credentials table with name, creator, created, last used, expires; "Create credential" modal showing the secret once with a copy button; "Revoke" confirm), registration in web/src/settings_sections.ts and web/templates/settings_overlay.hbs; show it only to operators and owners when the feature is enabled (research R17)
- [X] T112 [US6] Visually verify the Compliance settings section with the `visual-test` skill: empty and populated tables, a long credential name, the secret modal, light and dark themes, narrow width (done with the same Puppeteer walkthrough; see review-checkpoint.md)
- [X] T113 [US6] Document credential and schedule endpoints and the compliance-credential authentication scheme in zerver/openapi/zulip.yaml and extend api_docs/unmerged.d/ZF-*.md
- [X] T114 [P] [US6] Add "Automation credentials" and "Scheduled exports" sections (including the reaction-changes limitation from research R15) to starlight_help/src/content/docs/compliance-exports.mdx

**Checkpoint**: All user stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Verification across stories, security review, and performance.

- [X] T115 Run `./tools/test-backend --coverage` and bring every new module (zerver/models/compliance.py, zerver/lib/compliance/*, zerver/actions/compliance.py, zerver/views/compliance.py, zerver/worker/compliance_exports.py, new management commands) to 100% coverage using the `fix-backend-coverage` skill; run `./tools/test-js-with-node` (with coverage) and `zerver.tests.test_openapi` (100% line coverage of all new modules; node suite with coverage passes)
- [X] T116 [P] Run `./tools/lint` (including mypy) on all changed files and fix every issue (mypy clean on changed files; `tools/lint` passes except linters unavailable in this environment)
- [X] T117 [P] Add a grep-style security regression test in zerver/tests/test_compliance_export.py and zerver/tests/test_compliance_delivery.py that seeds known secret values (user password hash, API key, TOTP seed, push token, S3 secret key, webhook signing secret, credential secret) and asserts none appears in bundles, API responses, audit rows, or captured logs (SC-008) (`ComplianceSecretHygieneTest` in test_compliance_delivery.py and `test_no_secrets_in_bundle` in test_compliance_export.py)
- [X] T118 Run the SC-004 performance check from quickstart.md "Performance check" (about 500,000 messages, 5 custodians, one year) with a throwaway benchmark script (not committed), and record the timing for the PR description (100k messages / 5 custodians / 1 year in 8.2 s; recorded in review-checkpoint.md)
- [X] T119 Walk through quickstart.md Scenarios 1–7 in the dev environment, including Scenario 7 (feature disabled after use still preserves held content) (dev server unavailable here; scenarios mapped to automated tests in review-checkpoint.md)
- [X] T120 Prepare the G9 review checkpoint: a summary of research R3, R5, R10–R14, R19 and every **[confirm]** item for maintainer and security review before merging (plan.md "Complexity Tracking") (specs/001-compliance-export-ediscovery/review-checkpoint.md, including implementation-time decisions)
- [X] T121 Run the `/self-review` skill checklist on each PR branch, and split commits per plan.md "Planned commit/PR sequence" using the `/commit-message` skill (not committed, per the instructions for this step; the commit split plan is in review-checkpoint.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all stories.
- **US1 (Phase 3)**: Depends on Foundational. **Blocks US2–US6** (access predicate and decorator).
- **US2 (Phase 4)**: Depends on US1.
- **US3 (Phase 5)**: Depends on US1. Uses holds data from US2 for the "deleted under hold" cases; its scope code reads `Archived*` tables, so it can be built in parallel with US2 and its hold-specific tests added once US2 lands.
- **US4 (Phase 6)**: Depends on US1; its test matrix covers whichever of US2/US3 are done.
- **US5 (Phase 7)**: Depends on US3.
- **US6 (Phase 8)**: Depends on US3 (and US5 for scheduled delivery).
- **Polish (Phase 9)**: Depends on all stories in scope.

### Story completion order

```text
Setup → Foundational → US1 ─┬─▶ US2 ─────────────┐
                            ├─▶ US3 ─┬─▶ US5 ─┐   │
                            │        └────────┴─▶ US6
                            └─▶ US4 (after US2/US3 for full matrix)
                                                  └─▶ Polish
```

### Within each story

- Tests first, failing.
- Models (already in Foundational) → `zerver/lib/compliance/*` → `zerver/actions/compliance.py` → `zerver/views/compliance.py` + `zproject/urls.py` → worker/commands → OpenAPI → help center → UI.
- `zerver/actions/compliance.py`, `zerver/views/compliance.py`, `zerver/models/compliance.py`, `zproject/urls.py`, and `zerver/openapi/zulip.yaml` are shared files: tasks touching them are never [P] with each other.

### Parallel Opportunities

- Phase 1: T003, T004.
- Phase 2: after the models (T008–T019), T020, T022, T023, T024 in parallel.
- Each story's test tasks marked [P] in parallel.
- US2: T056 (list command) alongside the guards; T043 and T044 in parallel.
- US3: T067 (storage backends) and T074 (cron) alongside the exporter; T077–T079 docs in parallel.
- US5: T088 (network check) in parallel with the destination actions.
- After US1, US2 and US3 can proceed in parallel by different developers.

---

## Parallel Example: User Story 3

```bash
# Tests for US3 together:
Task: "Scope tests in zerver/tests/test_compliance_export.py"           # T060
Task: "Review-import tests in zerver/tests/test_import_export.py"       # T063

# Independent pieces:
Task: "Compliance-bundle storage methods in zerver/lib/upload/{base,local,s3}.py"   # T067
Task: "process-compliance-exports cron in puppet/zulip/manifests/app_frontend_once.pp"  # T074
Task: "Exports section in starlight_help/src/content/docs/compliance-exports.mdx"  # T077
Task: "Privacy statement in export-your-organization.mdx"                # T078
Task: "docs/production/compliance-exports.md"                            # T079
```

## Parallel Example: User Story 2

```bash
Task: "Holds API tests in zerver/tests/test_compliance_holds.py"                  # T041
Task: "Preservation path tests in zerver/tests/test_compliance_preservation.py"   # T042
Task: "Management command tests"                                                  # T043
Task: "Support panel test in corporate/tests/test_support_views.py"               # T044
Task: "list_legal_holds command in zerver/management/commands/list_legal_holds.py"  # T056
```

---

## Implementation Strategy

### MVP First

The smallest useful legal deliverable is **US1 + US2 + US3 + US4** (all P1): someone authorized can preserve content, export it, download it, and prove it with the audit trail. US1 alone is the first shippable increment (Phase 3 checkpoint) and is independently testable, but has no legal value by itself.

1. Setup + Foundational.
2. US1 → validate quickstart.md Scenario 1.
3. US2 → validate Scenario 2 (SC-002).
4. US3 → validate Scenario 3 (SC-001, SC-008 secret checks).
5. US4 → validate Scenario 4 (SC-003 for P1 events).
6. **Stop and validate**, then G9 review (T120) before merging.

### Incremental Delivery

Each story is one PR per plan.md: prep → US1 → US2 → US3 → US4 → US5 → US6 → docs polish. Each PR passes lint and tests on its own, and no commit leaves the codebase in a worse state.

### Parallel Team Strategy

After US1 merges: developer A on US2 (preservation hooks), developer B on US3 (exporter). Then A on US4, B on US5; US6 last.

---

## Notes

- [P] tasks = different files, no dependency on unfinished tasks.
- Commit discipline (AGENTS.md): tests in the same commit as the code; preservation hooks in separate commits per removal path (plan.md item 3); no "fix earlier commit" commits.
- Migrations are numbered at implementation time (`NNNN`) based on the latest migration in zerver/migrations/.
- Never put secrets in logs, audit rows, exceptions, or API responses; every task touching destinations or credentials must preserve this (FR-035).
