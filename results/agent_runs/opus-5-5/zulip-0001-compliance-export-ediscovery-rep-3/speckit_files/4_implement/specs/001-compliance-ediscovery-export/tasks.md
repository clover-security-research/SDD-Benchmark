---

description: "Task list for Compliance Export & eDiscovery"
---

# Tasks: Compliance Export & eDiscovery

**Input**: Design documents from `specs/001-compliance-ediscovery-export/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R20), data-model.md, contracts/ (rest-api.md, bundle-format.md, webhook.md, server-settings.md), quickstart.md

**Tests**: Included. The spec makes "User Scenarios & Testing" mandatory, plan gate G3 requires ~98% backend coverage, and `AGENTS.md` requires tests in the same commit as the code they cover. Each story lists its test tasks first. Write them before (or together with) the implementation, confirm they fail without it, and commit them in the same commit as the code they test. Do not commit failing tests on their own.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US7 from spec.md)
- Every task names exact file paths. Paths are relative to the repository root.

## Decisions made while generating tasks (nobody was available to ask)

- **D1 — Permission field is foundational.** Every story needs `compliance_access_check`, which reads `Realm.can_manage_compliance_group`. So the field, its migrations, and the access helpers are in Phase 2. US1 keeps the user-visible part: the owner-only guard, owner-only visibility, role-change audit, the capabilities endpoint, and the web-app picker.
- **D2 — All compliance models are created in one foundational migration.** This follows the plan's `0819_compliance_models.py` and commit step 3. The models have FKs to each other (job → token, schedule, destination), so splitting them by story would need several migrations that alter each other's tables.
- **D3 — `ArchiveTransaction` change gets its own migration in US2.** The plan's project structure lists only 0819–0822, but the `preserved_from_type` column is a separate core-table change (Complexity Tracking). Putting it in its own migration keeps the US2 commit reviewable. The name is `0823_archivetransaction_preserved_from_type.py`. All migration numbers must be renumbered to follow the latest migration on `upstream/main` when work starts.
- **D4 — US5 is before US4.** Both are P2. The US4 webhook `fetch_url` reuses US5's signed download link (webhook.md). The plan's commit sequence also puts download (step 7) before delivery (step 8).
- **D5 — OpenAPI documentation goes with each story.** The plan puts OpenAPI at step 11, but `zerver/tests/test_openapi.py` fails for any undocumented `rest_path` route, and `AGENTS.md` requires API docs in the same commit as the API change. Each story documents its own endpoints in `zerver/openapi/zulip.yaml` and adds lines to the one `api_docs/unmerged.d/ZF-*.md` file created in Setup.
- **D6 — Rate limits are in the Polish phase,** following plan step 11. Every compliance view is written to call one shared helper from Phase 2. That helper is a no-op until T084 gives it the rate-limit domains.
- **D7 — The compliance-token view flag and auth path are in US7.** Until US7, compliance endpoints accept a web session and the normal API key only. That is enough to test US1–US6.

## Path Conventions

Zulip Django monolith: `zerver/` (models, lib, actions, views, worker, tests, migrations), `zproject/` (settings, urls), `web/` (TypeScript web app), `puppet/`, `starlight_help/`, `docs/`, `api_docs/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, secrets, and the feature switch that all compliance code is gated on.

- [X] T001 Rebase the branch on `upstream/main`, then run `./tools/provision` if it is out of date. Record the latest `zerver/migrations/` number and use it to renumber the migrations planned in T008, T009, and T032.
- [X] T002 Add the `COMPLIANCE_*` server settings with the defaults and types in contracts/server-settings.md (`COMPLIANCE_FEATURES_ENABLED`, `COMPLIANCE_FEATURES_REALM_SUBDOMAINS`, `COMPLIANCE_DOWNLOAD_LINK_SECONDS`, `COMPLIANCE_BUNDLE_EXPIRY_DAYS`, `COMPLIANCE_DELIVERY_RETRY_DELAYS_SECONDS`, `COMPLIANCE_DELIVERY_TIMEOUT_SECONDS`, `COMPLIANCE_DELIVERY_ALLOW_UNPROXIED`, `COMPLIANCE_DELIVERY_ALLOWED_ADDRESSES`, `S3_COMPLIANCE_EXPORT_BUCKET`, `COMPLIANCE_EXPORT_S3_SSE`, `COMPLIANCE_EXPORT_S3_KMS_KEY_ID`) in zproject/default_settings.py, and add commented examples to zproject/prod_settings_template.py
- [X] T003 [P] Add the `compliance_credentials_encryption_key` secret (32 random bytes, base64) in scripts/setup/generate_secrets.py, and read it with `get_secret` as `COMPLIANCE_CREDENTIALS_ENCRYPTION_KEY` in zproject/computed_settings.py (research R13)
- [X] T004 [P] Set `COMPLIANCE_FEATURES_ENABLED = True` and `COMPLIANCE_DELIVERY_ALLOW_UNPROXIED = True` in zproject/dev_settings.py and zproject/test_settings.py, and give the test settings a fixed test encryption key
- [X] T005 Create the API changelog file with `./tools/create-api-changelog`, which creates api_docs/unmerged.d/ZF-xxxxxx.md. Each story adds its own lines to this file (D5).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The permission field, all compliance models, the audit writer, realm-scoped access helpers, and credential attribution. Every story uses these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T006 Add `allow_only_direct_user_members: bool = False` to `GroupPermissionSetting` in zerver/lib/types.py (data-model.md `GroupPermissionSetting.allow_only_direct_user_members`). Enforce it next to the `require_system_group` checks in zerver/lib/user_groups.py: when the flag is set, reject any value other than `role:nobody` or an anonymous group with `direct_subgroups == []`.
- [X] T007 Add `can_manage_compliance_group` to `Realm` in zerver/models/realms.py, and register it in `Realm.REALM_PERMISSION_GROUP_SETTINGS` with the configuration in data-model.md `Realm.can_manage_compliance_group`
- [X] T008 Create the three permission migrations, following the `can_manage_billing_group` migrations 0681–0683 (zerver/migrations/0681_realm_can_manage_billing_group.py and the two after it). Add a nullable FK in zerver/migrations/0820_realm_can_manage_compliance_group.py, backfill `role:nobody` for every realm with `RunPython` in zerver/migrations/0821_set_can_manage_compliance_group.py, and make the FK non-null in zerver/migrations/0822_alter_realm_can_manage_compliance_group.py (data-model.md `Realm.can_manage_compliance_group`)
- [X] T009 Create zerver/models/compliance.py with `LegalHold`, `LegalHoldCustodian`, `ComplianceExportSchedule`, `ComplianceDeliveryDestination`, `ComplianceExportJob` (with its custodian and channel through tables), `ComplianceDeliveryAttempt`, `ComplianceAPIToken`, `ComplianceAuditLog`, and `CompliancePreservedFile`, plus the `ComplianceAuditEventType` IntEnum and the job, schedule, destination, credential-type, and revocation-reason enums. Match every field type, nullability, default, `on_delete`, index, and `unique_together` in data-model.md "New models". Re-export the models from zerver/models/__init__.py, and generate zerver/migrations/0819_compliance_models.py with `./manage.py makemigrations`. Note: the 0819 migration only creates tables, so it can come before 0820–0822 or after them; keep the numbering the plan uses.
- [X] T010 Make `ComplianceAuditLog` append-only in zerver/models/compliance.py (data-model.md `ComplianceAuditLog` "Immutability"): `save()` raises when `self.pk` is already set, `delete()` raises, and a custom manager/queryset raises on `delete()` and `update()`
- [X] T011 [P] Add `RealmExport.EXPORT_COMPLIANCE = 4` in zerver/models/realms.py (or wherever `RealmExport` is defined) without adding it to `EXPORT_TYPES` (data-model.md `RealmExport`), and add every new `zerver_compliance*` and `zerver_legalhold*` table to `NON_EXPORTED_TABLES` in zerver/lib/export.py (research R7)
- [X] T012 Create zerver/lib/compliance.py with:
  - `compliance_features_enabled(realm)` (research R17)
  - `is_compliance_operator(user)`, which checks direct membership in data-model.md `Realm.can_manage_compliance_group` and `user.is_active`
  - `compliance_access_check(user, *, allow_owner_read=False)`, which raises `ResourceNotFoundError("Feature not available")` when the switch is off and `UnauthorizedError`/403 `"Insufficient permission"` otherwise (contracts/rest-api.md "Common rules")
  - realm-scoped resolvers `access_custodians(user, ids)` and `access_channels(user, ids)`, which allow deactivated users and bots and give one identical `"Invalid user ID"` / `"Invalid channel ID"` error for other-realm and nonexistent ids (research R20, FR-021)
  - a `compliance_rate_limit(request, user, domain)` helper that is a no-op until T084 (D6)
- [X] T013 Add credential attribution: record the credential type (`session` or `api_key`; data-model.md `ComplianceExportJob.credential_type`) and an optional token id on `RequestNotes` in zerver/lib/request.py, and set it in the session and API-key auth paths in zerver/decorator.py (research R15 "Credential attribution")
- [X] T014 Create zerver/actions/compliance.py with one audit writer, `write_compliance_audit_log(*, realm, event_type, acting_user, credential_type, acting_token, matter_id, hold, job, schedule_id, extra_data)`. It must be called inside the caller's `transaction.atomic`. It adds the actor snapshot (`acting_user_id`, `acting_user_email`, `token_name`) to `extra_data`, and accepts only an already-redacted destination dict (data-model.md `ComplianceAuditLog.event_type`, `ComplianceAuditLog.acting_user`, `ComplianceAuditLog.credential_type`, `ComplianceAuditLog.matter_id`, `ComplianceAuditLog.extra_data`; research R19). Also add `get_credential_context(request)`, which reads T013's `RequestNotes` fields.
- [X] T015 Create zerver/views/compliance.py with only the shared view preamble, `compliance_access_check` plus credential context. Endpoint views come in the story phases.
- [X] T016 [P] Add foundational tests in zerver/tests/test_compliance_permission.py:
  - new realms and backfilled existing realms default to `role:nobody`
  - `allow_only_direct_user_members` rejects named groups, role system groups, and anonymous groups with subgroups
  - `compliance_access_check` refuses everyone when the switch is off, and `COMPLIANCE_FEATURES_REALM_SUBDOMAINS` limits the feature to listed realms
  - owners and administrators who are not members are refused (FR-004)
  - `ComplianceAuditLog` raises on update and delete
- [X] T017 [P] Add a test in zerver/tests/test_import_export.py asserting that every new compliance table is classified in `NON_EXPORTED_TABLES`, and that an ordinary realm export contains no compliance tables

**Checkpoint**: The models are migrated, the permission exists (default nobody), and access helpers and the audit writer are available. User stories can begin.

---

## Phase 3: User Story 1 - Owner grants the compliance role without granting admin (Priority: P1) 🎯 MVP

**Goal**: Owners, and only owners, can make specific users compliance operators. Operators gain no admin powers, and the setting's value is visible only to owners.

**Independent Test**: As an owner, add a member to `can_manage_compliance_group`. `GET /compliance/capabilities` reports `can_manage_compliance: true` for that member. The member is refused on `PATCH /realm`, user deactivation, channel changes, and changes to the compliance setting. A non-member is refused on compliance features. The grant appears in the compliance audit trail.

### Tests for User Story 1

- [X] T018 [P] [US1] Extend zerver/tests/test_compliance_permission.py (US1 scenarios 1–5, FR-001–FR-006, FR-042):
  - only owners can change the setting; admins and the operator themself are refused
  - an operator is refused on `PATCH /realm`, `DELETE /users/{id}`, `PATCH /streams/{id}`, and the compliance setting itself
  - `GET /compliance/capabilities` returns the right result for operators, non-operators, owners, and with the switch off
  - removing or deactivating a member takes effect on the next request
  - adding and removing members writes one `COMPLIANCE_ROLE_GRANTED`/`COMPLIANCE_ROLE_REVOKED` entry each, with `added_user_ids`/`removed_user_ids`
- [X] T019 [P] [US1] Add tests to zerver/tests/test_events.py and zerver/tests/test_home.py: `realm_can_manage_compliance_group` appears in `/register` only for owners, and only when the feature is enabled. `realm`/`update_dict` events for this setting go only to owners (research R2).
- [X] T020 [P] [US1] Add node tests for the owner-only picker in web/tests/settings_org.test.cjs (or the closest existing settings test), and add the field to web/tests/lib/example_realm.cjs

### Implementation for User Story 1

- [X] T021 [US1] Add the owner-only guard for `can_manage_compliance_group` next to the `can_manage_billing_group` check in zerver/views/realm.py. It raises `OrganizationOwnerRequiredError`. Accept the setting only when `compliance_features_enabled(realm)`.
- [X] T022 [US1] Restrict visibility to owners: include `realm_can_manage_compliance_group` in `fetch_initial_state_data` in zerver/lib/events.py only for owners with the feature enabled, and send the `update_dict` event for this property only to owners in the realm-setting update action in zerver/actions/realm_settings.py. Update the event schema in zerver/lib/event_types.py.
- [X] T023 [US1] In zerver/actions/realm_settings.py, when `can_manage_compliance_group` changes, compute the added and removed direct members and write `COMPLIANCE_ROLE_GRANTED`/`COMPLIANCE_ROLE_REVOKED` with `write_compliance_audit_log` (FR-042). Expose a `compliance_operators_removed(realm, user_ids, acting_user)` hook. US4 (T070) and US7 (T082) extend it.
- [X] T024 [US1] Implement `GET /compliance/capabilities` in zerver/views/compliance.py and route it with `rest_path("compliance/capabilities", ...)` in zproject/urls.py. The response shape is in contracts/rest-api.md "Capabilities".
- [X] T025 [US1] Wire the web-app picker for "Who can manage compliance", following how `can_manage_billing_group` is wired:
  - the setting definition in web/src/settings_config.ts and web/src/group_permission_settings.ts
  - the realm schema in web/src/state_data.ts
  - event handling in web/src/server_events_dispatch.js
  - render and save in web/src/settings_org.ts and web/src/settings_components.ts
  - the row in web/templates/settings/organization_permissions_admin.hbs

  Show the row only to owners, and only when `realm_can_manage_compliance_group` is present. The picker offers users only, with no groups.
- [X] T026 [US1] Document `can_manage_compliance_group` in `PATCH /realm`, `POST /register`, and the `realm` event in zerver/openapi/zulip.yaml, and document `GET /compliance/capabilities`. Use `**Changes**: New in Zulip 14.0 (feature level ZF-xxxxxx).` and add the entries to api_docs/unmerged.d/ZF-xxxxxx.md.
- [X] T027 [US1] Check the picker with the `/visual-test` skill (quickstart.md §3): as an owner in light and dark themes and at a narrow width, and as a non-owner admin and with the switch off, where the row must be absent

**Checkpoint**: The compliance role can be granted and is correctly scoped. US2–US7 are unblocked.

---

## Phase 4: User Story 2 - Place and release a legal hold (Priority: P1)

**Goal**: Operators place and release holds. While a hold is active, custodians' in-scope content survives deletion, retention, and vacuuming without any user-visible change.

**Independent Test**: Hold a user. That user deletes a DM, then retention runs and `clean_archived_data` runs after the vacuuming delay. The rows survive in a `LEGAL_HOLD` transaction, and the message is gone from user views. Release the hold; the next vacuum removes the rows (quickstart.md §2 steps 2, 3, 10).

### Tests for User Story 2

- [X] T028 [P] [US2] Create zerver/tests/test_legal_holds.py with API tests for holds (US2 scenarios 1, 6, 7; FR-007, FR-021, FR-012):
  - create, list (`status` filter), get, and release a hold
  - releasing a hold twice returns `"Hold already released"`
  - an empty or over-long `matter_id`, an empty custodian list, or an other-realm custodian is refused with the generic `"Invalid user ID"` error
  - non-operators are refused
  - an owner who is not an operator gets the reduced oversight list
  - one `HOLD_CREATED`/`HOLD_RELEASED` audit entry is written per action
- [X] T029 [P] [US2] Add preservation tests to zerver/tests/test_legal_holds.py and zerver/tests/test_retention.py (US2 scenarios 2, 3, 5, 6; FR-008–FR-010, FR-013):
  - a held sender's channel message, and both sides of a held custodian's 1:1 and group DMs, survive `clean_archived_data` in a `LEGAL_HOLD` transaction with the original `timestamp` and `preserved_from_type`
  - unheld rows in the same source transaction are vacuumed on schedule
  - retention archiving behaves exactly as before
  - with two holds, releasing one keeps the content; releasing the last one followed by a vacuum removes it
  - reactions and submessages move with their message
- [X] T030 [P] [US2] Add tests for attachments and account deletion in zerver/tests/test_legal_holds.py (FR-011, R5, R6):
  - `remove_attachment` for a custodian keeps the stored file and creates a `CompliancePreservedFile`, while the user-visible behavior stays the same
  - `do_delete_user` and `do_delete_user_preserving_messages` are refused for an active custodian; operators get the message with the matter, and other users get the generic message
  - deactivation is still allowed
  - `scrub_realm` and `delete_realm` log a warning, and `scrub_realm` writes `REALM_DESTRUCTION_WITH_ACTIVE_HOLDS`
- [X] T031 [P] [US2] Add confidentiality tests to zerver/tests/test_legal_holds.py (FR-012, US2 scenario 4): a custodian's `/register`, events, user-profile API responses, and their own user export (`custom_fetch_realm_audit_logs_for_user`) contain no information about the hold

### Implementation for User Story 2

- [X] T032 [US2] Add the `ArchiveTransaction.LEGAL_HOLD = 3` type and the nullable `preserved_from_type` column in zerver/models/messages.py (data-model.md `ArchiveTransaction.LEGAL_HOLD`, `ArchiveTransaction.preserved_from_type`), with zerver/migrations/0823_archivetransaction_preserved_from_type.py (D3)
- [X] T033 [US2] Create zerver/lib/legal_holds.py with:
  - `get_active_custodian_ids(realm)` (data-model.md `LegalHoldCustodian` "Derived")
  - `is_active_custodian(user)`
  - the "covered" `ArchivedMessage` predicate from research R3, built with `psycopg2.sql` composition like zerver/lib/retention.py
- [X] T034 [US2] Implement `rehome_held_archived_messages(realm)` and `unprotect_released_archived_messages(realm)` in zerver/lib/legal_holds.py (research R3). Move rows in batches by updating `archive_transaction_id` into one `LEGAL_HOLD` transaction per source transaction, created with `protect_from_deletion=True` and a non-null realm. Copy the source `timestamp` and set `preserved_from_type`. On release, move rows that are no longer covered into an unprotected transaction with the original type and timestamp (data-model.md `ArchiveTransaction` "State transitions").
- [X] T035 [US2] Make `clean_archived_data()` in zerver/lib/retention.py call `rehome_held_archived_messages` for every realm with active holds before it selects transactions to vacuum. This must run regardless of the feature switch (research R17).
- [X] T036 [US2] Preserve held files in `remove_attachment` in zerver/lib/attachments.py. When the attachment's owner is an active custodian, or covered messages reference the file, create a `CompliancePreservedFile` (data-model.md `CompliancePreservedFile.path_id`, `CompliancePreservedFile.message_ids`) and delete the `Attachment`/`ImageAttachment` rows, but keep the stored file. Make `do_delete_old_unclaimed_attachments` in zerver/actions/uploads.py skip files that have a `CompliancePreservedFile` row.
- [X] T037 [US2] Implement `do_create_legal_hold` and `do_release_legal_hold` in zerver/actions/compliance.py:
  - validate data-model.md `LegalHold.matter_id` and `LegalHold.description`
  - resolve custodians with `access_custodians` (data-model.md `LegalHoldCustodian.user_profile`)
  - set data-model.md `LegalHold.date_released` and `LegalHold.released_by` on release, and refuse a second release
  - write `HOLD_CREATED`/`HOLD_RELEASED` audit entries
  - call `rehome_held_archived_messages` on create and `unprotect_released_archived_messages` on release

  Add `access_legal_hold(user, hold_id)` to zerver/lib/compliance.py. It gives the identical `"Invalid hold ID"` error for other-realm and nonexistent ids.
- [X] T038 [US2] Implement the hold endpoints in zerver/views/compliance.py and route them in zproject/urls.py: `POST /compliance/holds`, `GET /compliance/holds` (the operator view, and the reduced owner oversight view), `GET /compliance/holds/{hold_id}`, and `POST /compliance/holds/{hold_id}/release`. Response shapes are in contracts/rest-api.md "Legal holds", and each view calls `compliance_rate_limit`.
- [X] T039 [US2] Refuse permanent deletion of active custodians in `do_delete_user` and `do_delete_user_preserving_messages` in zerver/actions/users.py. Raise `JsonableError("This account cannot be deleted because it is subject to a compliance hold.")` and write `HELD_USER_DELETION_REFUSED` (research R6). Check that zerver/management/commands/delete_user.py and corporate/views/support.py show the error cleanly.
- [X] T040 [US2] Warn about active holds in `do_delete_realm`/`do_scrub_realm` in zerver/actions/realm_settings.py, and in zerver/management/commands/delete_realm.py and zerver/management/commands/scrub_realm.py. Log and print the number of active holds. `scrub_realm` also writes `REALM_DESTRUCTION_WITH_ACTIVE_HOLDS`. Neither operation is blocked (contracts/server-settings.md "Management-command behavior changes").
- [X] T041 [US2] Document the hold endpoints in zerver/openapi/zulip.yaml, and add them to api_docs/unmerged.d/ZF-xxxxxx.md

**Checkpoint**: Holds preserve content with no user-visible change. US2 works on its own.

---

## Phase 5: User Story 3 - Run a complete scoped eDiscovery export (Priority: P1)

**Goal**: Operators run background exports scoped to custodians, a date range, and channels. The exports include private channels and DMs regardless of consent, contain no secrets, carry a manifest, and import into a clean server.

**Independent Test**: A custodian has consent off, plus public, private, DM, and group-DM messages, edits, a move, reactions, an attachment, and a deleted-while-held message. Running an export produces a bundle with exactly the in-scope ids, a correct manifest, and no secrets, and `import_realm` into a new subdomain succeeds (quickstart.md §1 `test_compliance_export`).

### Tests for User Story 3

- [X] T042 [P] [US3] Create zerver/tests/test_compliance_export.py with scope tests (US3 scenarios 1–4, 7; FR-014–FR-016, FR-021, FR-023, FR-024; research R8):
  - private-channel, DM, and group-DM content is included even when consent is off
  - inclusive UTC range boundaries work, and a date-only `end` means 23:59:59.999999
  - a channel set excludes DMs unless `include_direct_messages` is explicitly true, and omitting `include_direct_messages` when `channel_ids` is given is an error
  - channel-topic context includes other senders' messages in in-scope topics
  - DMs between non-custodians are never included
  - a deleted-while-held message is included in `compliance/message_metadata.json` with its deletion time and reason
  - invalid scopes give the three errors listed in contracts/rest-api.md
  - other-realm user, channel, and hold ids give errors identical to nonexistent ones
- [X] T043 [P] [US3] Add bundle tests to zerver/tests/test_compliance_export.py (US3 scenarios 5, 6, 8; FR-017–FR-020; SC-002, SC-003, SC-010):
  - the bundle layout matches contracts/bundle-format.md
  - the secrets scan finds none of the seeded secrets: `api_key`, password hash, TOTP/static tokens, session key, compliance-token secret/hash, delivery credential, webhook signing secret
  - non-custodian participants are exported as minimal mirror dummies
  - manifest totals and per-custodian/per-conversation counts are correct, and a channel the custodian never posted in gets a zero entry with a `note`
  - an injected missing upload appears in `omitted_items` while the job still succeeds, but a failure to write messages fails the job
  - an empty scope succeeds with a labeled empty manifest
  - `import_realm` of the bundle into a new subdomain succeeds and the messages render
- [X] T044 [P] [US3] Add lifecycle tests to zerver/tests/test_compliance_export.py (FR-022; edge case "feature switch turned off"):
  - the job moves from `queued` to `running` to `succeeded`, and progress updates as it goes
  - turning the switch off between phases, or setting `cancel_requested`, gives `cancelled` and removes the temp dir
  - creating an export writes exactly one `EXPORT_CREATED`, and reaching the end state writes one `EXPORT_SUCCEEDED`/`EXPORT_FAILED`/`EXPORT_CANCELLED`
  - `RealmExport` gets no rows, and `/export/realm` cannot request `EXPORT_COMPLIANCE`

### Implementation for User Story 3

- [X] T045 [US3] Implement scope validation in zerver/lib/compliance_export.py:
  - parse `start`/`end` (ISO date or datetime, UTC, where a date-only `end` means the end of that day)
  - refuse an empty custodian list, `end < start`, or a `start` in the future
  - require `include_direct_messages` when `channel_ids` is given

  This covers data-model.md `ComplianceExportJob.custodians`, `ComplianceExportJob.channels`, `ComplianceExportJob.include_direct_messages`, `ComplianceExportJob.start`, `ComplianceExportJob.end`, and `ComplianceExportJob.matter_id`.
- [X] T046 [US3] Implement scope-to-ids computation in zerver/lib/compliance_export.py, following research R8:
  - live DM and group-DM ids, and channel-topic ids, gathered with `get_id_list_gently_from_database`
  - archived ids from held `ArchivedMessage` rows
  - participant ids
  - incremental mode through data-model.md `ComplianceExportJob.changed_since` (`date_sent` or `last_edit_time` after the cutoff, plus archived rows whose `ArchiveTransaction.timestamp` is after it)
- [X] T047 [US3] Add the internal compliance mode to zerver/lib/export.py, following research R7. `do_export_realm` takes an optional `compliance_scope` (`custodian_ids`, `participant_ids`, `message_ids`, `archived_message_ids`). In this mode:
  - export full non-secret records for custodians, and minimal mirror dummies for participants, reusing the consent-export dummying in `custom_fetch_user_profile`
  - write live and archived messages into the same `messages-*.json` partials
  - limit `UserMessage` rows to exported users
  - use archived reactions, submessages, and attachments for archived ids
  - export only the channels that are referenced, and null realm FKs to channels that are not exported
  - export uploads for referenced attachments plus `CompliancePreservedFile`s, and avatars for exported users only

  It must not require consent and must not create `RealmExport` rows (data-model.md `RealmExport`).
- [X] T048 [US3] Write `compliance/manifest.json` and `compliance/message_metadata.json` in zerver/lib/compliance_export.py, using the schemas in contracts/bundle-format.md. Read the deletion reason and time from data-model.md `ArchiveTransaction.preserved_from_type` and the transaction `timestamp`. Record per-item upload failures in `omitted_items` (FR-020 invariant), and store the manifest in data-model.md `ComplianceExportJob.manifest`.
- [X] T049 [P] [US3] Add private bundle storage methods to the upload backends: `store_compliance_bundle`, `delete_compliance_bundle`, and `get_compliance_bundle_download`. They go in zerver/lib/upload/base.py, zerver/lib/upload/local.py, and zerver/lib/upload/s3.py (research R10).
  - S3: use `S3_COMPLIANCE_EXPORT_BUCKET`, falling back to `S3_AUTH_UPLOADS_BUCKET` and never the avatar bucket. Pass `ServerSideEncryption`/KMS settings.
  - Local: store under `LOCAL_FILES_DIR/compliance_exports/<realm_id>/<random>/` with mode 0600.
  - Record data-model.md `ComplianceExportJob.bundle_path`, `ComplianceExportJob.bundle_sha256`, and `ComplianceExportJob.bundle_size_bytes`.

  Add tests in zerver/tests/test_upload.py.
- [X] T050 [US3] Implement `do_create_compliance_export` in zerver/actions/compliance.py. It creates the job in `QUEUED` with data-model.md `ComplianceExportJob.credential_type`, `ComplianceExportJob.created_by_token`, a random `ComplianceExportJob.download_nonce`, and `ComplianceExportJob.matter_id` (copied from `hold_id` when given, with custodians defaulting to the hold's). It writes `EXPORT_CREATED` with the scope, and enqueues `{"type": "compliance_export", "job_id": …}` with `queue_event_on_commit` (research R9).
- [X] T051 [US3] Handle `compliance_export` events in zerver/worker/deferred_work_high_latency.py by calling a `run_compliance_export(job_id)` runner in zerver/lib/compliance_export.py. The runner:
  - moves through data-model.md `ComplianceExportJob.state` (`QUEUED → RUNNING → SUCCEEDED|FAILED|CANCELLED`)
  - updates data-model.md `ComplianceExportJob.progress` after each phase and batch
  - re-checks `compliance_features_enabled` and `cancel_requested` between phases
  - sets data-model.md `ComplianceExportJob.failure_reason` with no message content
  - tars, hashes, and stores the bundle with T049
  - sets `expires_at` from `COMPLIANCE_BUNDLE_EXPIRY_DAYS` (data-model.md `ComplianceExportJob.expires_at`)
  - writes exactly one end-state audit entry
- [X] T052 [US3] Implement `POST /compliance/exports`, `GET /compliance/exports` (with `matter_id`, `state`, `anchor`, and `limit` ≤200 filters, realm-scoped only), and `GET /compliance/exports/{export_id}` in zerver/views/compliance.py, and route them in zproject/urls.py. The Export object shape is in contracts/rest-api.md. Add `access_compliance_export_job(user, export_id)` to zerver/lib/compliance.py, which gives the identical `"Invalid export ID"` error. These endpoints accept no `delivery` param until US4.
- [X] T053 [US3] Document the export create, list, and get endpoints in zerver/openapi/zulip.yaml, and add them to api_docs/unmerged.d/ZF-xxxxxx.md

**Checkpoint**: The P1 MVP is complete: role, holds, and complete exports. Bundles can be checked from storage in tests.

---

## Phase 6: User Story 5 - Manage export jobs and download bundles (Priority: P2)

*(Ordered before US4; see D4.)*

**Goal**: Operators download bundles through short-lived signed links, delete jobs, and expire old bundles. Each organization's jobs are isolated from every other organization.

**Independent Test**: Create jobs in two realms. An operator in one realm lists, gets, downloads, and deletes only their own realm's jobs, and other-realm ids look like nonexistent ones. Links stop working after 15 minutes or after deletion. Cleanup expires bundles older than 30 days. Each step is audited.

### Tests for User Story 5

- [X] T054 [P] [US5] Add tests to zerver/tests/test_compliance_export.py (US5 scenarios 1–6; FR-033–FR-037):
  - list, get, download, and delete across two realms give identical responses for other-realm and nonexistent ids
  - a download link works within `COMPLIANCE_DOWNLOAD_LINK_SECONDS` and returns 404 `"Invalid or expired link"` after expiry (using `time_machine`), after deletion, and after expiry of the bundle
  - S3 gives a 302 to a 60 s presigned URL, and local storage gives an `X-Accel-Redirect`
  - deleting a running job sets `cancel_requested`
  - deletion removes the bundle and keeps the audit rows
  - `run_compliance_tasks` expires bundles past `expires_at` and writes `BUNDLE_EXPIRED`
  - one `BUNDLE_DOWNLOAD_LINK_ISSUED`/`BUNDLE_DELETED` entry is written per action

### Implementation for User Story 5

- [X] T055 [US5] Implement `do_issue_compliance_download(job, acting_user, credential, *, via)` in zerver/actions/compliance.py. It requires `SUCCEEDED` and a bundle, signs `{job, realm, nonce}` with `TimestampSigner(salt="compliance_bundle")`, returns `(url, expires_at)`, and writes `BUNDLE_DOWNLOAD_LINK_ISSUED` with `details.via` (research R11; data-model.md `ComplianceExportJob.download_nonce`).
- [X] T056 [US5] Implement `POST /compliance/exports/{export_id}/download_url` in zerver/views/compliance.py, and the unauthenticated `serve_compliance_bundle(request, token)` view. Route the first with `rest_path` and the second with `path("compliance/exports/bundle/<token>", ...)` in zproject/urls.py, following `serve_file_unauthed_from_token`. The view checks `max_age`, re-loads the job with a realm filter, checks the state and nonce, and then delegates to `get_compliance_bundle_download`.
- [X] T057 [US5] Implement `do_delete_compliance_export` in zerver/actions/compliance.py and `DELETE /compliance/exports/{export_id}` in zerver/views/compliance.py:
  - delete the bundle and the delivery destination
  - rotate `download_nonce` and clear `bundle_path`
  - set `DELETED` and `date_deleted`, or set `cancel_requested` if the job is running
  - write `BUNDLE_DELETED` (data-model.md `ComplianceExportJob.state`, `ComplianceExportJob.bundle_path`, `ComplianceExportJob.download_nonce`)
- [X] T058 [US5] Create zerver/management/commands/run_compliance_tasks.py. Its first task expires bundles: claim `SUCCEEDED` jobs past data-model.md `ComplianceExportJob.expires_at` with `select_for_update(skip_locked=True)`, delete each bundle, rotate the nonce, set `EXPIRED`, and write `BUNDLE_EXPIRED`. Its second task deletes `CompliancePreservedFile` rows and their files once no active hold covers them (research R14).
- [X] T059 [P] [US5] Add `zulip::cron { 'run-compliance-tasks': minute => '*/5' }` in puppet/zulip/manifests/app_frontend_once.pp (contracts/server-settings.md "Cron")
- [X] T060 [US5] Document the download-URL and delete endpoints in zerver/openapi/zulip.yaml, and add them to api_docs/unmerged.d/ZF-xxxxxx.md

**Checkpoint**: Exports can be retrieved and cleaned up without delivery configured.

---

## Phase 7: User Story 4 - Deliver exports to the customer's destination, on demand or on a schedule (Priority: P2)

**Goal**: Exports can be pushed to an S3-compatible store or announced to a webhook, with SSRF protections, encrypted write-only credentials, retries, and recurring incremental schedules.

**Independent Test**: With mocked `requests` and boto3, a webhook and an S3 destination receive the correct payload and objects through the proxy configuration. Transient failures retry on the configured ladder until a final `failed`. Loopback, private, link-local, and metadata addresses are refused. A weekly schedule exports only content changed since its last cutoff, and it suspends when its owning operator loses the role (quickstart.md §1 `test_compliance_delivery`).

### Tests for User Story 4

- [X] T061 [P] [US4] Create zerver/tests/test_compliance_delivery.py with delivery tests (US4 scenarios 1–5; FR-025–FR-030; SC-003, SC-008):
  - the webhook body, headers, and `v1=` HMAC match contracts/webhook.md, with no message content in the body
  - the signing secret is returned once
  - S3 object keys match contracts/webhook.md, the manifest is uploaded last, and the boto3 `Config` has the proxies and does not use Zulip's own S3 credentials
  - destinations are refused at config time: `https://127.0.0.1`, `10.x`, `169.254.169.254`, `fd00:ec2::254`, and http webhooks, unless the address is in `COMPLIANCE_DELIVERY_ALLOWED_ADDRESSES`
  - a 3xx response is a failed attempt
  - with no proxy and `COMPLIANCE_DELIVERY_ALLOW_UNPROXIED` false, delivery is refused
  - the retry ladder follows `COMPLIANCE_DELIVERY_RETRY_DELAYS_SECONDS`, and the final failure writes `EXPORT_DELIVERY_FAILED` while the bundle stays downloadable
  - credentials never appear in API responses, audit `extra_data`, or log output
- [X] T062 [P] [US4] Add schedule tests to zerver/tests/test_compliance_delivery.py (US4 scenarios 6–7; FR-031–FR-032):
  - create, list, PATCH (pause, resume, replace delivery), and delete schedules, with one audit entry each
  - a due run creates a separate job with `credential_type=SCHEDULE` and `changed_since = last_successful_cutoff`, and exports only new or edited content
  - the cutoff advances only on success
  - removing the owning operator from the role, or deactivating them, gives `SUSPENDED` with a reason and `SCHEDULE_SUSPENDED`, and no run happens
  - PATCH cannot reactivate a suspended schedule
  - `confirm` by another operator reactivates it and makes them the owner
  - deleting a schedule deletes its destination credentials

### Implementation for User Story 4

- [X] T063 [US4] Create zerver/lib/compliance_delivery.py with:
  - AES-GCM `encrypt_credentials`/`decrypt_credentials`, using `COMPLIANCE_CREDENTIALS_ENCRYPTION_KEY` and AAD `"{realm_id}:{destination_id}"` (research R13; data-model.md `ComplianceDeliveryDestination.encrypted_credentials`)
  - `validate_delivery_destination(realm, payload)`, which enforces data-model.md `ComplianceDeliveryDestination.type`, `ComplianceDeliveryDestination.webhook_url`, `ComplianceDeliveryDestination.s3_endpoint_url`, `ComplianceDeliveryDestination.s3_region`, `ComplianceDeliveryDestination.s3_bucket`, and `ComplianceDeliveryDestination.s3_path_prefix`, plus the IP-literal pre-check against `COMPLIANCE_DELIVERY_ALLOWED_ADDRESSES` (research R12)
  - `redacted_destination_dict(destination)`, which returns `credentials_set: true` and never the credentials
- [X] T064 [US4] Implement webhook and S3 delivery in zerver/lib/compliance_delivery.py, following contracts/webhook.md:
  - webhook: `OutgoingSession(role="compliance_delivery", timeout=COMPLIANCE_DELIVERY_TIMEOUT_SECONDS)` with `allow_redirects=False`, the signed headers, a delivery UUID that is stable across retries, and a fresh `fetch_url` from `do_issue_compliance_download(..., via="webhook")` on each attempt
  - S3: boto3 with `Config(proxies=..., retries={"max_attempts": 1}, signature_version="s3v4")`, uploading the tarball and then the `.manifest.json`
  - refuse delivery when no proxy is configured, unless `COMPLIANCE_DELIVERY_ALLOW_UNPROXIED` is set
- [X] T065 [US4] Implement the retry state machine in zerver/lib/compliance_delivery.py and add a `compliance_delivery` event handler in zerver/worker/deferred_work_high_latency.py:
  - record a `ComplianceDeliveryAttempt` for each attempt (data-model.md `ComplianceDeliveryAttempt.attempt_number`, `ComplianceDeliveryAttempt.error`, `ComplianceDeliveryAttempt.next_attempt_at`)
  - move data-model.md `ComplianceExportJob.delivery_state` through `PENDING → DELIVERED | RETRYING → DELIVERED | FAILED`
  - write `EXPORT_DELIVERED`/`EXPORT_DELIVERY_FAILED` with the redacted destination
  - enqueue the first delivery from `run_compliance_export` when a job with a destination reaches `SUCCEEDED`, and send the `export.failed` webhook notice when it reaches `FAILED`
- [X] T066 [US4] Add a second task to zerver/management/commands/run_compliance_tasks.py: claim attempts whose `next_attempt_at` is due with `select_for_update(skip_locked=True)` and enqueue `compliance_delivery` events for them
- [X] T067 [US4] Accept the `delivery` param on `POST /compliance/exports` in zerver/views/compliance.py and `do_create_compliance_export` in zerver/actions/compliance.py. Create the destination with encrypted credentials, return `webhook_signing_secret` once, include the redacted destination in `EXPORT_CREATED`, and add the `delivery` object to the Export response (contracts/rest-api.md "Exports").
- [X] T068 [US4] Implement the schedule actions in zerver/actions/compliance.py: `do_create_compliance_schedule`, `do_update_compliance_schedule` (pause or resume, change scope or frequency, replace the destination), `do_confirm_compliance_schedule`, and `do_delete_compliance_schedule`. Enforce the transitions in data-model.md `ComplianceExportSchedule.state`, and validate data-model.md `ComplianceExportSchedule.matter_id`, `ComplianceExportSchedule.scope` (with the T045 validator), `ComplianceExportSchedule.frequency`, and `ComplianceExportSchedule.next_run_at`. On confirm, set data-model.md `ComplianceExportSchedule.confirmed_by`. Write the matching `SCHEDULE_*` audit entry (with `schedule_id_snapshot`) for each action, and add `access_compliance_schedule(user, id)` to zerver/lib/compliance.py.
- [X] T069 [US4] Add a third task to zerver/management/commands/run_compliance_tasks.py: claim `ACTIVE` schedules whose `next_run_at` is due, check that the owning operator (data-model.md `ComplianceExportSchedule.created_by`, or `confirmed_by` after confirmation) is still an operator, create a job with `credential_type=SCHEDULE` and `changed_since` set from data-model.md `ComplianceExportSchedule.last_successful_cutoff`, and advance `next_run_at`. In `run_compliance_export`, advance `last_successful_cutoff` only when the job succeeds.
- [X] T070 [US4] Suspend schedules when their owning operator loses access: extend the `compliance_operators_removed` hook from T023 in zerver/actions/realm_settings.py, and add a hook in `do_deactivate_user` in zerver/actions/users.py. Both set `SUSPENDED` with data-model.md `ComplianceExportSchedule.suspended_reason` and write `SCHEDULE_SUSPENDED`.
- [X] T071 [US4] Implement `POST/GET /compliance/export_schedules`, `PATCH/DELETE /compliance/export_schedules/{schedule_id}`, and `POST /compliance/export_schedules/{schedule_id}/confirm` in zerver/views/compliance.py, and route them in zproject/urls.py. Response shapes are in contracts/rest-api.md "Export schedules".
- [X] T072 [US4] Document the `delivery` param, the schedule endpoints, and the outbound webhook notice in zerver/openapi/zulip.yaml, and add them to api_docs/unmerged.d/ZF-xxxxxx.md

**Checkpoint**: Delivery and schedules work on top of US3 and US5.

---

## Phase 8: User Story 6 - Audit every compliance action (Priority: P2)

**Goal**: Operators and owners can view, filter, and export the immutable compliance audit trail. Every action in US6 scenario 1 is recorded exactly once.

**Independent Test**: Perform each compliance action with a session and with an API key. Each action produces exactly one entry with the actor, credential type, matter, scope, and redacted destination. Filters and the NDJSON export return all matching entries. GET and polling requests add no entries.

### Tests for User Story 6

- [X] T073 [P] [US6] Create zerver/tests/test_compliance_audit_log.py (US6 scenarios 1–4; FR-038–FR-042; SC-005, SC-007):
  - one entry per action across every `ComplianceAuditEventType`, for session and API-key credentials
  - GET and list calls write no entries
  - each filter works: `matter_id`, `acting_user_id`, `token_id`, `credential_type`, `event_types`, `start`/`end`, and `anchor`/`limit` paging
  - the NDJSON export writes `AUDIT_LOG_EXPORTED` with the filters
  - owners who are not operators can read the trail, and other users cannot
  - no endpoint updates or deletes entries
  - a cross-realm matrix iterates every compliance endpoint with ids from the `lear` and `zephyr` realms and asserts responses identical to those for nonexistent ids

### Implementation for User Story 6

- [X] T074 [US6] Implement a `serialize_compliance_audit_entry` helper and `GET /compliance/audit_log` with the filters and paging in contracts/rest-api.md "Audit trail" (limit ≤1000, `found_oldest`) in zerver/views/compliance.py. Owners have read access (`allow_owner_read=True`). Route it in zproject/urls.py.
- [X] T075 [US6] Implement `GET /compliance/audit_log/export` in zerver/views/compliance.py as a streamed `application/x-ndjson` attachment with the same filters. Write `AUDIT_LOG_EXPORTED` with the filters through zerver/actions/compliance.py, and route it in zproject/urls.py.
- [X] T076 [US6] Document both audit endpoints and the AuditEntry schema in zerver/openapi/zulip.yaml, and add them to api_docs/unmerged.d/ZF-xxxxxx.md

**Checkpoint**: The audit trail can be reviewed and exported.

---

## Phase 9: User Story 7 - Automation token for SIEM/GRC integration (Priority: P3)

**Goal**: Operators mint hashed, compliance-only tokens for automation. The tokens fail on every non-compliance endpoint, are revoked automatically on role loss or deactivation, and are fully audited.

**Independent Test**: Mint a token with a session. It works on `GET /api/v1/compliance/exports` and gets a 401 on `/messages`, `/users`, `/realm`, and `/register`. It cannot mint tokens. Revoking it, or removing its owner from the role, stops it immediately. Its state-changing calls are audited with the token id, and its polling is not (quickstart.md §2 step 7).

### Tests for User Story 7

- [X] T077 [P] [US7] Create zerver/tests/test_compliance_tokens.py (US7 scenarios 1–4; FR-039, FR-043–FR-046; SC-005):
  - the secret is shown once and only `token_hash`/`token_prefix` are stored
  - the token works on compliance endpoints marked [T] and gets a 401 everywhere else
  - an email mismatch is refused
  - `POST /compliance/tokens` with a token is refused
  - the token's owner or an organization owner can revoke it
  - removal from the role or deactivation revokes it automatically with the right `revocation_reason`
  - `last_used_at` is throttled to one update per minute
  - owners see all tokens with `?all=true`
  - actions done with a token are audited with `credential_type=compliance_token` and the token id, and GET polling is not audited

### Implementation for User Story 7

- [X] T078 [US7] Create zerver/actions/compliance_tokens.py with `do_create_compliance_token` and `do_revoke_compliance_token`:
  - the token format is `zcompliance_` + `secrets.token_urlsafe(32)`
  - store data-model.md `ComplianceAPIToken.token_hash` (SHA-256) and `ComplianceAPIToken.token_prefix`
  - enforce data-model.md `ComplianceAPIToken.name` uniqueness among non-revoked tokens
  - set data-model.md `ComplianceAPIToken.revoked_by` and `ComplianceAPIToken.revocation_reason` on revocation
  - write `TOKEN_CREATED`/`TOKEN_REVOKED`
- [X] T079 [US7] Add the compliance-token auth path:
  - in zerver/lib/rest.py, add an `allow_compliance_token` view flag that makes `rest_dispatch` use `authenticated_compliance_api_view` for `/api/` requests
  - in zerver/decorator.py, implement `authenticated_compliance_api_view`. It accepts the normal API key or Basic `email:zcompliance_…`. For a token, it looks up the token by hash, requires it to be unrevoked and the email to match its owner, runs `validate_account_and_subdomain` and `compliance_access_check`, sets the `RequestNotes` credential to `compliance_token` with the token id, and updates data-model.md `ComplianceAPIToken.last_used_at` at most once per minute.
  - Validity must follow data-model.md `ComplianceAPIToken` "Validity".
- [X] T080 [US7] Add the `allow_compliance_token` flag to every endpoint marked [T] in contracts/rest-api.md in zproject/urls.py. Leave it off `POST /compliance/tokens`.
- [X] T081 [US7] Implement `POST /compliance/tokens` (session or API key only), `GET /compliance/tokens` (own tokens for operators; `?all=true` for owners), and `DELETE /compliance/tokens/{token_id}` (the token's owner or an organization owner) in zerver/views/compliance.py. Add `access_compliance_token` to zerver/lib/compliance.py, and route the endpoints in zproject/urls.py.
- [X] T082 [US7] Revoke tokens automatically: extend the `compliance_operators_removed` hook in zerver/actions/realm_settings.py (reason `LOST_PERMISSION`) and the `do_deactivate_user` hook in zerver/actions/users.py (reason `DEACTIVATED`). Each revocation writes `TOKEN_REVOKED`.
- [X] T083 [US7] Document the token endpoints and the compliance-token Basic auth scheme for [T] endpoints in zerver/openapi/zulip.yaml, and add them to api_docs/unmerged.d/ZF-xxxxxx.md

**Checkpoint**: All seven user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Rate limits, documentation, and full validation.

- [X] T084 Add the `compliance_read`, `compliance_write`, `compliance_export_create`, and `compliance_download` domains to `RATE_LIMITING_RULES` in zproject/default_settings.py with the values in research R18. Add a `RateLimitedComplianceToken` class in zerver/lib/rate_limiter.py, and make `compliance_rate_limit` in zerver/lib/compliance.py apply the per-user and per-token limits (FR-047). Add tests in zerver/tests/test_compliance_audit_log.py, or a new zerver/tests/test_compliance_rate_limits.py, asserting a 429 with `Retry-After` and that export creation is limited more strictly than reads.
- [X] T085 [P] Write the help-center article starlight_help/src/content/docs/compliance-exports-and-legal-holds.mdx, following docs/documentation/helpcenter.md (FR-048). It must cover:
  - who can grant the role
  - that exports bypass per-member consent
  - that holds are confidential
  - what holds do and do not preserve (reaction removals; content removed before the hold)
  - that account deletion is refused while a user is held
  - API-first usage, with links to the API docs
- [X] T086 [P] Cross-link the new article from starlight_help/src/content/docs/export-your-organization.mdx, starlight_help/src/content/docs/manage-permissions.mdx, and starlight_help/src/content/docs/user-roles.mdx, and add the article to the help-center sidebar configuration
- [X] T087 [P] Document the server-admin setup in docs/production/settings.md and docs/production/system-configuration.md (contracts/server-settings.md):
  - the `COMPLIANCE_*` settings
  - the `compliance_credentials_encryption_key` secret and what happens if it is lost
  - the Smokescreen `allow_addresses`/`allow_ranges` for on-prem destinations, including the warning that this allowlist is global
  - that local-storage deployments need an encrypted filesystem (research R10)
- [X] T088 Finish api_docs/unmerged.d/ZF-xxxxxx.md and check every compliance endpoint's OpenAPI entry with `./tools/test-backend zerver.tests.test_openapi` and `zerver/openapi/test_curl_examples.py`
- [X] T089 Run `./tools/lint` on the changed paths and the full quickstart.md §1 test list, including `./tools/test-backend --coverage`. Fix gaps until `zerver/lib/compliance*.py`, `zerver/lib/legal_holds.py`, `zerver/actions/compliance*.py`, and `zerver/views/compliance.py` have full coverage (use the `/fix-backend-coverage` skill if needed), and run `./tools/test-js-with-node`.
- [X] T090 Run the quickstart.md §2 manual walkthrough and the §4 performance spot check (one custodian with 100,000 messages, which must finish in ≤1 h per SC-009). Record the results for the PR description.
- [X] T091 Run the `/self-review` skill checklist. Split the work into the commit sequence in plan.md "Implementation sequencing", with tests and docs in the same commit as their code. Flag research R1, R3, R5, R8, R10, and R11 for maintainer discussion in the PR (plan gate G6).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all stories.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on Foundational. It is independent of US1 at the code level, but testing it needs an operator, which is set directly in test fixtures.
- **US3 (Phase 5)**: Depends on Foundational. It uses US2's held archived rows for the "deleted-while-held" case (T046, T048). Build US2 first, or stub that scenario until US2 lands.
- **US5 (Phase 6)**: Depends on US3 (the job and bundle exist).
- **US4 (Phase 7)**: Depends on US3 (the export runner) and US5 (`do_issue_compliance_download`, `run_compliance_tasks`).
- **US6 (Phase 8)**: Depends on Foundational (the audit writer). Its full-coverage test T073 needs every audited action, so run it after US1–US5 and US7, or extend it as stories land.
- **US7 (Phase 9)**: Depends on Foundational and US1 (the operator-removal hook). It adds the [T] flag to routes from earlier stories.
- **Polish (Phase 10)**: Depends on all stories.

### Story completion order

```
Setup → Foundational → US1 → US2 → US3 → US5 → US4
                         │                 └──────→ US6 (full-matrix test last)
                         └──────────────────────────→ US7
```

### Within each story

- Tests first (confirm they fail), then lib helpers, then actions (with audit), then views and URLs, then OpenAPI docs. Commit tests with their code.
- `zerver/actions/compliance.py`, `zerver/views/compliance.py`, `zproject/urls.py`, `zerver/openapi/zulip.yaml`, and `api_docs/unmerged.d/ZF-xxxxxx.md` are shared by every story. Tasks that touch them run in sequence, never in parallel.

### Parallel Opportunities

- Setup: T003 and T004 can run together after T002.
- Foundational: T011, T016, and T017 can run in parallel with T012–T015 once T009 is done.
- Each story's test tasks ([P]) are in separate files or separate test classes and can be written in parallel.
- US3: T049 (upload backends) can run in parallel with T045–T048.
- US5: T059 (puppet) can run in parallel with T055–T058.
- Polish: T085, T086, and T087 (docs) can run in parallel.
- Once US3 is done, US7 can proceed in parallel with US5 and US4 if the work on shared files (`urls.py`, `views/compliance.py`, `zulip.yaml`) is coordinated.

---

## Parallel Example: User Story 3

```bash
# Tests, written together (separate test classes in one file, or split across files):
Task: "T042 Scope tests in zerver/tests/test_compliance_export.py"
Task: "T043 Bundle/secrets/import tests in zerver/tests/test_compliance_export.py"
Task: "T044 Lifecycle tests in zerver/tests/test_compliance_export.py"

# Independent implementation pieces:
Task: "T049 Private bundle storage in zerver/lib/upload/{base,local,s3}.py"
Task: "T045–T048 Scope, export mode, and manifest in zerver/lib/compliance_export.py and zerver/lib/export.py"
```

## Parallel Example: User Story 2

```bash
Task: "T028 Hold API tests in zerver/tests/test_legal_holds.py"
Task: "T029 Preservation tests in zerver/tests/test_retention.py"
Task: "T032 ArchiveTransaction LEGAL_HOLD + migration in zerver/models/messages.py"
```

---

## Implementation Strategy

### MVP First (P1 stories: US1 + US2 + US3)

1. Phase 1: Setup → Phase 2: Foundational.
2. Phase 3: US1. Validate the role scoping on its own; this is already safe to ship behind the switch.
3. Phase 4: US2. Validate that preservation works and that nothing changes for users.
4. Phase 5: US3. Validate completeness, the absence of secrets, and the import round-trip.
5. **STOP and VALIDATE**: The P1 set gives a defensible hold-and-export workflow. In tests, bundles are read from storage directly.

US1 alone is the smallest shippable increment. The smallest increment with value for eDiscovery is US1–US3.

### Incremental Delivery

1. US5: downloads and cleanup make exports usable by people.
2. US4: delivery and schedules make exports usable by automation.
3. US6: audit review makes the process defensible to auditors.
4. US7: tokens for SIEM/GRC.

The feature stays behind `COMPLIANCE_FEATURES_ENABLED=False` in production until the Polish docs are done (plan G2).

---

## Notes

- Every constrained field cites `data-model.md` `Entity.field`. The canonical constraints are there, so do not restate them in code comments.
- Every lookup by id must go through a realm-scoped `access_*` helper. Never filter by id alone (FR-021, FR-035).
- Never put credentials, token secrets or hashes, or message content in `to_api_dict()` output, logs, audit `extra_data`, or webhook bodies (FR-018, FR-026, FR-029).
- Commit each coherent step with its tests and docs. Do not leave temporary TODOs or commit fixups.

---

## Implementation notes (decisions made during `/speckit-implement`; nobody was available to ask)

- **I1 (T001)**: The checkout has no `upstream` remote, so no rebase was possible. The latest migration was `0818`, so the planned numbers `0819`–`0823` were kept. A Docker dev container (`tools/setup/dev-vagrant-docker`) was provisioned to run the real test suites.
- **I2 (T005)**: `tools/create-api-changelog` runs `git add`, and this step must not stage or commit anything, so `api_docs/unmerged.d/ZF-c0e5a1.md` was created by hand with the same naming scheme.
- **I3 (T006)**: The new `allow_only_direct_user_members` field is part of `server_supported_permission_settings` in `/register`, so it is documented in the OpenAPI schema and changelog, and the web app's zod schema was updated.
- **I4 (T011/T047)**: `RealmExport.EXPORT_COMPLIANCE` is translated inside `do_export_realm` into the consent-export machinery, with the custodians as the only consenting users. As a result, every other user of the organization appears in the bundle as a minimal mirror dummy, not only conversation participants; realm-level tables (groups, settings, subscriptions) reference them, and dropping them would break `manage.py import`. Their private content is never included. Avatars are limited to custodians and participants.
- **I5 (T047/T048)**: Files preserved by holds (`CompliancePreservedFile`) are written to `compliance/preserved_files/` in the bundle, not `uploads/`, because no attachment row references them and the importer would reject them.
- **I6 (T051)**: The export runner rehomes held archived rows before computing the scope. Without it, content deleted after a hold was placed was missing from exports until the next `clean_archived_data` run (found by the import round-trip test).
- **I7 (T064)**: Webhook delivery ids are deterministic per export and state (`uuid5`), so they are stable across retries without storing extra state.
- **I8 (T069)**: A scheduled run's `end` is the time the run started; `last_successful_cutoff` is set to that `end` on success, and the next run uses it as `changed_since`.
- **I9 (T072/T075)**: Zulip's API doc tooling only supports JSON responses, so `GET /compliance/audit_log/export` has a hand-written page, `api_docs/export-compliance-audit-log.md`. `test_openapi.test_attributes` skips non-JSON responses.
- **I10 (T025)**: The picker is a new "Compliance" subsection of Organization settings → Organization permissions. It is rendered only when the user is an owner and `realm_can_manage_compliance_group` is present in `/register`. It never offers groups. The setting is also listed under a "Compliance" heading in `realm_group_permission_settings`, because `check_group_permission_settings_data` requires every realm setting to be there. The group permissions panel skips settings whose value is not visible to the user.
- **I11 (T084)**: The new rate-limit domains are also declared (empty) in `zproject/test_extra_settings.py`, like the other domains.
- **I12 (T090)**: The quickstart §2 walkthrough is covered by the automated end-to-end tests (holds → deletion → vacuum → export → download → import into a new realm → token → audit), which ran in the provisioned container. The 100,000-message performance spot check (§4) was not run in this environment and is left for the PR.
- **I13 (T091)**: Nothing was committed, as instructed for this step. The changes are left in the working tree for splitting into the commit sequence from plan.md. The PR must flag research R1, R3, R5, R8, R10, and R11 for maintainer review.
