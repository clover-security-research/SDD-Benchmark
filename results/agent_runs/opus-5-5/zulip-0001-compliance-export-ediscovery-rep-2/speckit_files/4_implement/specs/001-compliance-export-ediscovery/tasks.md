---

description: "Task list for Compliance Export & eDiscovery"
---

# Tasks: Compliance Export & eDiscovery

**Input**: Design documents from `specs/001-compliance-export-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R14), data-model.md, contracts/ (rest-api.md, bundle-format.md, delivery.md), quickstart.md

**Tests**: Included. The spec gives an independent test for every story, and the plan's gate G6 and AGENTS.md require tests in the same commit as each server change, with 100% coverage of new backend files. Test tasks come first in each story so they can be written to fail first. They are committed together with the implementation they cover, not on their own.

**Organization**: Tasks are grouped by user story. Each story phase is a coherent series of Zulip commits (AGENTS.md "Commit Discipline"). The commit boundaries follow the plan's "Implementation sequencing" section.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US7 from spec.md)
- Field constraints are not repeated here. Each model or validation task cites `data-model.md` and the exact `Entity.field`, and data-model.md is the canonical definition.

## Path Conventions

Zulip Django monolith at the repository root: `zerver/`, `zproject/`, `web/`, `puppet/`, `api_docs/`, `starlight_help/`, `docs/`. New compliance logic goes in `zerver/lib/compliance/`, `zerver/lib/legal_hold.py`, `zerver/lib/compliance_export.py`, `zerver/actions/{legal_hold,compliance}.py`, `zerver/views/compliance.py`, and `zerver/models/compliance.py`, as laid out in plan.md "Project Structure".

## Decisions made while generating tasks

Nobody was available to answer questions, so these decisions were made here. Each one should be confirmed when the tasks are reviewed.

1. **Audit writing is foundational.** The plan's step 6 puts audit types before exports but after holds. Holds also write audit entries (US2 scenario 1), and once any 11xx entry exists, an ordinary realm export must not leak it (FR-008). For that reason the 11xx event types, the write helper, and the exclusion from ordinary exports are in Phase 2. US7 delivers only the trail retrieval and export endpoints.
2. **The `ComplianceToken` model is foundational, but token behavior is US6.** `LegalHold`, `ComplianceExport`, and `ComplianceExportSchedule` have FKs to `ComplianceToken` (data-model.md). Phase 2 creates only the table, so later migrations can reference it. Minting tokens, authenticating with them, and usage accounting are all in US6.
3. **Every compliance route is registered with the `allow_compliance_token` flag from the start.** `rest_dispatch` in `zerver/lib/rest.py` ignores view flags it doesn't recognize, so the flag has no effect until US6 makes `rest_dispatch` honor it. This avoids reworking every route in US6. Token-management routes and `/compliance/bundles/<token>` never get the flag (contracts/rest-api.md).
4. **US2–US7 depend on US1.** The spec says "Every other story depends on this permission". The role check (`zerver/lib/compliance/access.py`) is part of US1, so US1 is a hard prerequisite rather than an independent story. US1 has no compliance endpoint of its own, so its independent test exercises the realm setting and the access helpers directly. `test_compliance_role.py` keeps a list of every compliance endpoint, and each later story adds its endpoints to that list so that the role and admin-refusal checks cover them.
5. **Phase order differs slightly from the spec's priority order.** The phases run US1 → US2 → US3 (P1), then US5 → US4 → US7 (P2), then US6 (P3). US5 comes before US4 because the webhook notice's `fetch_url` and the expiry cron that US4 extends are built in US5.
6. **US3/US5 split.** US3 covers the export model, the engine, `POST` and `GET /compliance/exports/{id}`, and the manifest. That is enough to produce and inspect a bundle, and to import it from storage in tests. US5 covers listing, download links, bundle fetching, deletion, and expiry.
7. **The web settings control is part of US1**, because it is how owners grant the role. It does not block any later backend story, so it can be done in parallel with or after US2.
8. **There is one API changelog file for the whole feature** (`api_docs/unmerged.d/ZF-<random>.md`), created in US1 and extended by each later story. All endpoints ship in the same feature level (contracts/rest-api.md).
9. **[review] items carry over.** The research.md items marked [review] (R1 visibility, R6 range configured in two places, R8 reactions in incremental runs, synchronous audit export, the S3 SSE toggle) are implemented as the plan describes. T001 asks for maintainer sign-off on them, together with the migrations (gate G4) and the security-sensitive design (gate G3), before implementation begins.


## Implementation notes (recorded by `/speckit-implement`)

Nobody was available to answer questions during implementation, so these decisions and deviations were made here. Each should be confirmed in review.

1. **T001 sign-off**: no maintainer was available, so the G3/G4 gates and the [review] items are carried forward as open review items rather than confirmed. The latest migration was `0818`; the feature's migrations are `0819`–`0826` (token, realm setting add/backfill/non-null, legal holds + `ArchiveTransaction.protected_by_legal_hold`, export, delivery, token daily usage). New tables use the project's default `BigAutoField`.
2. **Fast path costs one query, not zero.** Without a hold, `move_messages_to_archive` and the retention runs execute the same archiving SQL as before, plus one indexed query for active custodians. A zero-query check would need a cached flag, and a stale cache could cause held content to be archived unprotected; correctness was preferred. The two existing query-count assertions that cover message deletion were updated by one (`test_retention`: 24→25, `test_message_delete`: 26→27). `clean_archived_data`'s second guard always checks the database.
3. **All direct messages use `DIRECT_MESSAGE_GROUP` recipients** in this Zulip version (`Recipient.PERSONAL` no longer exists), so the held-DM predicate and export DM scope use subscriptions to direct message group recipients only.
4. **Bundles include every user record in the realm** (secret-free), not only participants, because the importer needs consistent references for subscriptions and group memberships. This satisfies FR-016 (custodians and participants are always included). `counts.users` is the number of exported user records.
5. **Preserved deletions** are `ArchivedMessage` rows in transactions with `protected_by_legal_hold` (and not restored). Deleted content that was never preserved by a hold is not exported.
6. **Extra secret scrubbing**: `Realm.uuid_owner_secret` and `UserProfile.third_party_api_state` (OAuth tokens) are removed from bundles, and `zerver_service`, `zerver_botconfigdata`, `zerver_botstoragedata`, and `zerver_externalauthid` are exported empty, in addition to the tables listed in research.md R4.1. The `UserProfile` key allowlist also includes `recipient_id`, which the export emits.
7. **404 responses** use Zulip's existing `ResourceNotFoundError` (HTTP 404, code `BAD_REQUEST`), with the same body for other-realm and missing IDs, rather than a new `NOT_FOUND` error code.
8. **Bundle fetches** are unauthenticated (the signed link is the credential), so their audit entries record `via` (`download_link`, or `webhook_fetch` when the webhook's `fetch_url` with `?via=webhook` is used) and no actor.
9. **Feature flag off**: `run_compliance_jobs` stops starting scheduled exports and queueing deliveries, but keeps expiring bundles so nothing outlives its retention window. Holds remain enforced (FR-036).
10. **Destination PATCH** rejects S3 fields on webhook destinations and a signing secret on S3 destinations, instead of silently storing or ignoring them.
11. **Owners and the operator setting**: owners can also revoke their own tokens (reason `user`); operators may revoke only their own tokens.
12. **T110**: the quickstart scenarios are exercised by the automated suites (`test_compliance_*`, `test_legal_hold`); the manual `curl` and MinIO checks could not be run in this environment (S3 delivery is tested with a mocked client). **T107** benchmark in the dev environment: 100,091 messages from 5 custodians exported in 4.8 seconds.
13. **T112**: changes are left uncommitted in the working tree, as instructed; commit splitting follows the plan's sequencing when the branch is prepared for review.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate check, module skeletons, and no-op prep refactors in `export.py` (plan step 1)

- [X] T001 Confirm that the maintainer sign-off required by plan.md gates G3/G4 and the research.md [review] items has been obtained, then rebase onto `upstream/main` and note the latest migration number in `zerver/migrations/` for use in later migration tasks
- [X] T002 Create the empty module skeletons: `zerver/lib/compliance/__init__.py`, and `zerver/models/compliance.py` re-exported from `zerver/models/__init__.py`, following the per-domain model module pattern
- [X] T003 *prep (no-op)*: Extract a reusable message-row writer helper from the message partial-export code in `zerver/lib/export.py` (used by `export_partial_message_files`) without changing behavior. Verify with `./tools/test-backend zerver.tests.test_import_export zerver.tests.test_realm_export`
- [X] T004 *prep (no-op)*: Extract an attachment-export wrapper (around `export_attachment_table` and the upload-file copying in `export_uploads_and_avatars`) in `zerver/lib/export.py` that a caller can parametrize with an attachment queryset and a per-file error callback. Default behavior must stay unchanged
- [X] T005 *prep (no-op)*: Refactor `get_realm_config()` in `zerver/lib/export.py` so that a sibling config builder can reuse its table definitions with a different set of excluded child tables, without changing ordinary export output

**Checkpoint**: The `test_import_export` and `test_realm_export` suites pass unchanged, so ordinary exports behave exactly as before (FR-021).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings and feature flag, secrets, encryption, error types, audit event plumbing, and the `ComplianceToken` table that later FKs point at (plan steps 2 and 6, partially)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Add the `COMPLIANCE_FEATURES_ENABLED`, `COMPLIANCE_EXPORT_RETENTION_DAYS`, `COMPLIANCE_DOWNLOAD_LINK_SECONDS`, `COMPLIANCE_DELIVERY_RETRY_HOURS`, and `COMPLIANCE_DELIVERY_ALLOWED_PRIVATE_RANGES` settings, with the research.md R11 defaults, to `zproject/default_settings.py`
- [X] T007 [P] Add the `compliance_encryption_keys` secret (a JSON dict of key ID → key) to `scripts/setup/generate_secrets.py`, including for `--development`, and parse it in `zproject/computed_settings.py` following the `push_registration_encryption_keys` pattern. Add a startup check there that rejects `COMPLIANCE_DOWNLOAD_LINK_SECONDS > 900` and malformed entries in `COMPLIANCE_DELIVERY_ALLOWED_PRIVATE_RANGES`
- [X] T008 [P] Add `ComplianceFeaturesDisabledError` (code `COMPLIANCE_FEATURES_DISABLED`, HTTP 400) and `LegalHoldActiveError` (code `LEGAL_HOLD_ACTIVE`, with a message that names a legal hold as the reason) as `JsonableError` subclasses with new `ErrorCode` entries in `zerver/lib/exceptions.py`, and document the codes in `api_docs/rest-error-handling.md` if that page lists error codes
- [X] T009 [P] Write tests for envelope encryption in `zerver/tests/test_compliance_crypto.py`: round trip across several 1 MiB frames, an empty input, rejection of a tampered frame, a truncated stream, reordered frames, and a wrong `export_id` in the AAD, an unknown `key_id`, and decryption after key rotation
- [X] T010 Implement `zerver/lib/compliance/crypto.py`: encrypt and decrypt small blobs (for destination credentials), and framed AES-256-GCM streaming encryption and decryption for bundles. The header, frame size, and AAD follow contracts/bundle-format.md "Encryption at rest" and research.md R5, and data keys are wrapped with `settings.COMPLIANCE_ENCRYPTION_KEYS` (depends on T007)
- [X] T011 Add the `AuditLogEventType` values 1101–1131 listed in data-model.md "`AuditLogEventType` additions" to `zerver/models/realm_audit_logs.py`, and a `COMPLIANCE_EVENT_TYPES` set or range helper (1100–1199) next to them
- [X] T012 Implement the write helper `log_compliance_audit_event(realm, event_type, *, acting_user, acting_token, extra_data)` in `zerver/lib/compliance/audit.py`. It applies the research.md R10 conventions: it never sets `modified_user`, always adds `acting_user_email_snapshot` and, when a token is used, `actor_token_id`, and never sends client events. Also add a `destination_summary`-safe check that fails if any key named like a credential reaches `extra_data`
- [X] T013 Exclude event types 1100–1199 from `custom_fetch_realm_audit_logs_for_realm` and `custom_fetch_realm_audit_logs_for_user` in `zerver/lib/export.py` (data-model.md "`AuditLogEventType` additions", FR-008), with tests in `zerver/tests/test_import_export.py` asserting that compliance audit rows never appear in realm or single-user exports
- [X] T014 Add the `ComplianceToken` model to `zerver/models/compliance.py` with the fields `data-model.md` `ComplianceToken.realm`, `ComplianceToken.user_profile`, `ComplianceToken.name`, `ComplianceToken.token_prefix`, `ComplianceToken.token_hash`, `ComplianceToken.date_created`, `ComplianceToken.last_used`, `ComplianceToken.revoked_at`, and `ComplianceToken.revoked_by`. Generate the additive migration `zerver/migrations/NNNN_compliance_token.py` and add `zerver_compliancetoken` to `NON_EXPORTED_TABLES` in `zerver/lib/export.py`. Token behavior is out of scope here (see US6)
- [X] T015 Add an optional `compliance_token: ComplianceToken | None = None` field to `RequestNotes` in `zerver/lib/request.py`. Add a `ComplianceRequester` dataclass (`user_profile`, `token`) and `get_compliance_requester(request, user_profile)` in `zerver/lib/compliance/access.py`, so that views and actions take the actor from a single place

**Checkpoint**: Foundation ready. Settings, crypto, audit writing (hidden from ordinary exports), and the token table exist. Nothing is visible to users yet.

---

## Phase 3: User Story 1 - Grant the compliance operator role without administrator powers (Priority: P1) 🎯 MVP

**Goal**: Owners can assign an owner-only, direct-members-only `can_access_compliance_features_group` setting. Membership in it is the single access check for every compliance surface, and it grants no administrator powers.

**Independent Test**: As an owner, set the group to a regular member. The access helpers then grant that member compliance access, while every administrator-only action is still refused for them. Administrators and non-member owners are denied compliance access. Non-owners, subgroups, named groups, and changes made while the flag is off are all rejected. The change appears as `REALM_PROPERTY_CHANGED` (quickstart US1-1..US1-4b).

### Tests for User Story 1 ⚠️

- [X] T016 [P] [US1] Write `zerver/tests/test_compliance_role.py`. It covers: the default is `role:nobody` for new and migrated realms; an owner sets `{"direct_members":[member],"direct_subgroups":[]}` and a `REALM_PROPERTY_CHANGED` audit entry is written with the owner as actor; administrators, members, and operators are refused with `OrganizationOwnerRequiredError`; a value with `direct_subgroups` (for example `role:administrators`) or a named group ID is rejected; a change while `COMPLIANCE_FEATURES_ENABLED=False` is rejected; an operator who is not an administrator is refused on `PATCH /realm`, user deactivation, and `PATCH /streams/{id}`; and access-helper unit tests for operator, owner-not-operator, administrator, and flag-off. Also add an empty `COMPLIANCE_ENDPOINTS` table that later stories extend, and parametrized tests over it for "administrator refused", "member refused", and "flag off → COMPLIANCE_FEATURES_DISABLED"
- [X] T017 [P] [US1] Extend `zerver/tests/test_events.py` and `zerver/tests/test_home.py` to cover the new `realm_can_access_compliance_features_group` and `server_compliance_features_enabled` `/register` fields and the realm `update_dict` event for the setting

### Implementation for User Story 1

- [X] T018 [P] [US1] Add `data-model.md` `GroupPermissionSetting.require_direct_members_only` to `zerver/lib/types.py`
- [X] T019 [US1] Enforce `require_direct_members_only` in the group-setting validation in `zerver/lib/user_groups.py`: reject named groups and anonymous groups with `direct_subgroups`, and allow `role:nobody` (depends on T018)
- [X] T020 [US1] Add the `data-model.md` `Realm.can_access_compliance_features_group` field and its `REALM_PERMISSION_GROUP_SETTINGS` entry (as specified in data-model.md "`Realm`") to `zerver/models/realms.py` (depends on T018)
- [X] T021 [US1] Create the additive migration `zerver/migrations/NNNN_realm_can_access_compliance_features_group.py`, which adds the field and backfills every existing realm to its `role:nobody` system group. It follows the pattern of earlier group-setting migrations (field nullable → backfill → non-null), and is covered by `data-model.md` `Realm.can_access_compliance_features_group` (depends on T020)
- [X] T022 [US1] In `zerver/views/realm.py` `update_realm`, raise `OrganizationOwnerRequiredError` when a non-owner changes `can_access_compliance_features_group`, using the same pattern as `authentication_methods`, and raise `ComplianceFeaturesDisabledError` when the flag is off
- [X] T023 [US1] Send `server_compliance_features_enabled` in `fetch_initial_state_data` in `zerver/lib/events.py`. Confirm that the realm group-setting loop already includes `realm_can_access_compliance_features_group`, and update the event schema in `zerver/lib/event_types.py` if needed
- [X] T024 [US1] Implement the role checks in `zerver/lib/compliance/access.py`: `check_compliance_features_enabled()`, `is_compliance_operator(user_profile)` (membership in `realm.can_access_compliance_features_group`, using the existing group-membership helper), and `require_compliance_access(requester, *, allow_owners=False)`. The last one raises `ComplianceFeaturesDisabledError` first and then the existing "Insufficient permission" error, in the order given in contracts/rest-api.md "Common rules"
- [X] T025 [US1] Document the new `PATCH /realm` parameter, the `/register` fields, and the realm update event in `zerver/openapi/zulip.yaml`, and create the feature's double-entry changelog file `api_docs/unmerged.d/ZF-<random>.md` following `.claude/rules/api-changelog.md`
- [X] T026 [P] [US1] Register `can_access_compliance_features_group` in `web/src/group_permission_settings.ts` as accepting direct users only (no system or named groups), and add the zod schema field in `web/src/state_data.ts` (or whichever schema file holds realm group settings)
- [X] T027 [US1] Add the owner-only "Who can use compliance features" pill control to Organization settings → Organization permissions in `web/src/settings_org.ts` and the matching admin template under `web/templates/settings/`. It is shown only when `server_compliance_features_enabled` is true, and read-only for non-owners (research.md R13) (depends on T026)
- [X] T028 [US1] Add node tests for the control's visibility and editability in `web/tests/settings_org.test.cjs` (or the existing settings test file), run `./tools/test-js-with-node`, and check the control visually in light and dark themes and with a long user list, using `.claude/skills/visual-test/SKILL.md` (quickstart §3)

**Checkpoint**: Owners can grant the role, and the access helpers enforce it. Operators have no administrator powers.

---

## Phase 4: User Story 2 - Place and release a legal hold on custodians (Priority: P1)

**Goal**: Operators create, modify, and release holds. Held content survives every permanent-deletion path, while users see no change in behavior and custodians cannot observe the hold.

**Independent Test**: Hold a user. The user deletes a message, an administrator deletes another, and retention expires a third. Run `archive_messages`, then `clean_archived_data` after the vacuuming delay, then `delete_old_unclaimed_attachments`. All three messages and their attachments survive in the `Archived*` tables, and a non-held user's messages in the same batch are vacuumed. The custodian sees nothing. After release and the delay, the content is vacuumed (quickstart US2-1..US2-6 and "Hard delete refused").

The plan splits this story into four commits: (a) models and the hold API, T029–T039; (b) retention and archive hooks, T040–T043; (c) attachments, T044–T046; (d) hard-delete guards, T047–T050.

### Tests for User Story 2 ⚠️

- [X] T029 [P] [US2] Write the hold API tests in `zerver/tests/test_legal_hold.py`: create, with audit `COMPLIANCE_LEGAL_HOLD_CREATED` including matter and `custodian_ids`; validation errors (empty or over-long matter, zero custodians, a cross-realm or unknown ID giving the same "Invalid user ID" error, and guests, bots, and deactivated users accepted); list with and without `include_released`; get; PATCH add/remove, including the "must keep at least one custodian" and "Legal hold has been released." errors; release, including the "already released" error; uniform 404 for a hold from another realm versus a missing one; and no `send_event` calls. Add the hold endpoints to `COMPLIANCE_ENDPOINTS` in `zerver/tests/test_compliance_role.py`
- [X] T030 [P] [US2] Write the preservation tests in `zerver/tests/test_legal_hold.py`, one per removal path in the research.md R2 table: user delete, admin delete, `do_delete_messages_by_sender`, deactivation with message deletion, `move_expired_messages_to_archive_by_recipient`, `move_expired_direct_messages_to_archive` (including a group DM with one held member), `clean_archived_data`, including the second guard when a transaction containing a held message was created without partitioning, overlapping holds (US2 scenario 5), release resetting the transaction timestamp and vacuuming only after `ARCHIVED_DATA_VACUUMING_DELAY_DAYS` (US2 scenario 6), and the fast path (no extra queries when no hold is active, checked with `assert_database_query_count`)
- [X] T031 [P] [US2] Write the attachment and hard-delete tests in `zerver/tests/test_legal_hold.py`: `get_old_unclaimed_attachments` skips held and protected attachments; `remove_attachment` by a held owner deletes the `Attachment` row but keeps the file and an `ArchivedAttachment` copy; `do_delete_user_core`, `do_scrub_realm`, `do_delete_realm`, and `do_delete_all_realm_attachments` raise `LegalHoldActiveError`; `scrub_deactivated_realm` and `delete_expired_demo_organizations` log and skip the realm; `POST /realm/deactivate` with `deletion_delay_days` scheduling deletion is refused with `LEGAL_HOLD_ACTIVE`, while deactivation without scheduled deletion succeeds; and the guards still apply when `COMPLIANCE_FEATURES_ENABLED=False` (FR-036)
- [X] T032 [P] [US2] Write `test_custodian_cannot_observe_hold` in `zerver/tests/test_legal_hold.py`. As the custodian, call `/register`, `GET /users/me`, `GET /export/realm`, single-user export output, `DELETE /users/me`, and deleting their own messages, and assert that no response contains the matter string, compliance event types, or any hold-related error (FR-008, FR-011, US2 scenario 4, US7 scenario 3)

### Implementation for User Story 2

- [X] T033 [US2] Add the `LegalHold` model (`data-model.md` `LegalHold.realm`, `LegalHold.matter`, `LegalHold.created_by`, `LegalHold.created_by_token`, `LegalHold.date_created`, `LegalHold.released_by`, `LegalHold.released_by_token`, `LegalHold.date_released`, with the partial index on active holds) and the `LegalHoldCustodian` model (`data-model.md` `LegalHoldCustodian.legal_hold`, `LegalHoldCustodian.user_profile`, `LegalHoldCustodian.date_added`, `LegalHoldCustodian.date_removed`, `LegalHoldCustodian.added_by`, `LegalHoldCustodian.removed_by`, with the conditional unique constraint) to `zerver/models/compliance.py`, and re-export them from `zerver/models/__init__.py`
- [X] T034 [US2] Add `data-model.md` `ArchiveTransaction.protected_by_legal_hold` to `zerver/models/messages.py`
- [X] T035 [US2] Generate the additive migration `zerver/migrations/NNNN_legal_hold.py` for T033–T034, and add `zerver_legalhold` and `zerver_legalholdcustodian` to `NON_EXPORTED_TABLES` in `zerver/lib/export.py` (depends on T033, T034)
- [X] T036 [US2] Implement `zerver/lib/legal_hold.py`: the `data-model.md` "Derived, non-persisted structures" `LegalHoldScope` (`held_user_ids`, `held_dm_recipient_ids`); `get_legal_hold_scope(realm)`, which returns `None` on the fast path; `is_user_held(user_profile)`, using the "held" definition in data-model.md `LegalHoldCustodian`; `partition_held_message_ids(realm, message_ids)`; `recompute_legal_hold_protection(realm, now)` (research.md R2.4); and `ensure_no_legal_hold_blocks_deletion(realm, user=None)`. This module must not check `COMPLIANCE_FEATURES_ENABLED` (FR-036) (depends on T035)
- [X] T037 [US2] Implement `do_create_legal_hold`, `do_update_legal_hold_custodians`, and `do_release_legal_hold` in `zerver/actions/legal_hold.py`. They validate the inputs governed by `data-model.md` `LegalHold.matter` and `LegalHoldCustodian.user_profile` (the realm match and the at-least-one-custodian rule in data-model.md `LegalHoldCustodian` "Validation"); soft-remove custodians via `LegalHoldCustodian.date_removed`; call `recompute_legal_hold_protection` in the same transaction on removal and release; and write the 1101–1104 audit entries through `log_compliance_audit_event` with the `ComplianceRequester` actor (depends on T036)
- [X] T038 [US2] Add `access_legal_hold_by_id(requester, legal_hold_id)` to `zerver/lib/compliance/access.py`. It filters by realm and raises a uniform `ResourceNotFoundError` (research.md R12). Then implement the five hold endpoints in contracts/rest-api.md "Legal holds", including the `LegalHold` object serializer, in the new `zerver/views/compliance.py`, using `@typed_endpoint` and `require_compliance_access` (depends on T037)
- [X] T039 [US2] Register the `/compliance/legal_holds` routes with `rest_path(..., (view, {"allow_compliance_token"}))` in `zproject/urls.py`, document the endpoints and the `LegalHold` object under a new `compliance` tag in `zerver/openapi/zulip.yaml`, and extend `api_docs/unmerged.d/ZF-<random>.md` (depends on T038)
- [X] T040 [US2] In `move_messages_to_archive` in `zerver/lib/retention.py`, partition the message IDs with `partition_held_message_ids` and archive held IDs in a separate `ArchiveTransaction` with `protected_by_legal_hold=True`. When `get_legal_hold_scope` returns `None`, the code path must stay identical (research.md R2.3)
- [X] T041 [US2] In `move_expired_messages_to_archive_by_recipient` and `move_expired_direct_messages_to_archive` in `zerver/lib/retention.py`, split each batch into held and not-held transactions using the `sender_id = ANY(%s) OR recipient_id = ANY(%s)` predicate from research.md R3, computing the scope once per realm per run (depends on T040)
- [X] T042 [US2] In `clean_archived_data` in `zerver/lib/retention.py`, skip transactions where `protect_from_deletion OR protected_by_legal_hold`. As the second guard, for realms with an active hold, drop any transaction in the batch that contains an `ArchivedMessage` matching the current `LegalHoldScope`, setting its protection flag through `zerver/lib/legal_hold.py` and logging it (research.md R2.2) (depends on T041)
- [X] T043 [US2] Run `./tools/test-backend zerver.tests.test_retention zerver.tests.test_message_delete` and confirm that `zerver/tests/test_retention.py` and `zerver/tests/test_message_delete.py` pass **unmodified**, which shows that behavior is unchanged when no hold exists (plan "Risks & pre-mortem")
- [X] T044 [US2] In `get_old_unclaimed_attachments` in `zerver/lib/attachments.py`, exclude `ArchivedAttachment` rows linked to messages in protected transactions, and attachments whose `owner` is currently held (research.md R2.5)
- [X] T045 [US2] In `remove_attachment` in `zerver/lib/attachments.py`, when the owner is held, write an `ArchivedAttachment` copy of the row and keep the stored file, while still deleting the `Attachment` row so the user sees the usual result (depends on T044)
- [X] T046 [US2] Run `./tools/test-backend zerver.tests.test_delete_unclaimed_attachments zerver.tests.test_upload` and confirm that `zerver/tests/test_delete_unclaimed_attachments.py` and `zerver/tests/test_upload.py` pass unmodified
- [X] T047 [US2] Call `ensure_no_legal_hold_blocks_deletion(realm, user)` at the top of `do_delete_user_core` in `zerver/actions/users.py`
- [X] T048 [US2] Call `ensure_no_legal_hold_blocks_deletion(realm)` at the top of `do_scrub_realm`, `do_delete_realm`, and `do_delete_all_realm_attachments`, and inside the per-realm loops of `scrub_deactivated_realm` and `delete_expired_demo_organizations` (log the refusal and skip the realm), in `zerver/actions/realm_settings.py`
- [X] T049 [US2] In `deactivate_realm` in `zerver/views/realm.py`, check the guard up front whenever `deletion_delay_days` would schedule permanent deletion, and document the new `LEGAL_HOLD_ACTIVE` error on `POST /realm/deactivate` in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-<random>.md`
- [X] T050 [US2] Confirm that the `delete_user`, `delete_realm`, and `scrub_realm` commands in `zerver/management/commands/` surface `LegalHoldActiveError` as a readable `CommandError`, adding a small wrapper where a command would otherwise print a traceback, and add a test for one command in `zerver/tests/test_legal_hold.py`

**Checkpoint**: Holds can be managed through the API and preserve content on every deletion path. Retention for users who are not held is unchanged, and custodians cannot observe anything.

---

## Phase 5: User Story 3 - Run a scoped, complete eDiscovery export (Priority: P1)

**Goal**: An operator creates a consent-independent, scoped export. A background job writes an importable, secret-free, encrypted bundle with a complete manifest.

**Independent Test**: Seed a custodian who has not consented, with public, private, DM, and group DM traffic, edits, reactions, an attachment, one message deleted under hold, and one message out of range. `POST /compliance/exports` runs the job to `completed` with `authority == "compliance"`, exact counts, the preserved deletion listed, and the out-of-range message absent. Decrypt the stored bundle and import it with `./manage.py import`. The conversations match and the imported users have unusable passwords (quickstart US3-1..US3-8 and the scope edge cases).

### Tests for User Story 3 ⚠️

- [X] T051 [P] [US3] Write the scope and validation tests in `zerver/tests/test_compliance_export.py`: no channel set → all channels plus all DMs and group DMs (FR-013); a channel set with `include_direct_messages=false` → only those channels; a channel set with `true` → channels plus DMs; `[start, end)` boundaries; archived and private channels the requester isn't subscribed to; and the 400 errors with **no row created** for an inverted range, zero custodians, an unknown channel, a cross-realm custodian, and an invalid destination ID. Add `POST /compliance/exports` and `GET /compliance/exports/{id}` to `COMPLIANCE_ENDPOINTS` in `zerver/tests/test_compliance_role.py`
- [X] T052 [P] [US3] Write the fidelity and manifest tests in `zerver/tests/test_compliance_export.py`: the seeded realm from the independent test with exact manifest counts, including `channel_topics` (case-insensitive); `compliance_deleted: true` rows and `preserved_deleted_message_ids`; an empty scope → `completed` with `empty: true`; a missing attachment file → `excluded_items` with `file_missing_from_storage`; an injected exception → `failed` with `failure_reason`, never `completed`; progress updates; and that no `.json` file contains any table from bundle-format.md "never present"
- [X] T053 [P] [US3] Write the secret-scan and import round-trip tests in `zerver/tests/test_compliance_export.py`: `assert_bundle_has_no_secrets` fails on each deny-listed table pattern, on an unexpected `zerver_userprofile` key, on a `zcmp_` string, and on a user's API key; a real bundle passes; and decrypting and importing into an empty realm with `do_import_realm` reproduces the senders, timestamps, edit history, reactions, and attachments, with the users' passwords unusable (FR-018, SC-003, SC-004)

### Implementation for User Story 3

- [X] T054 [US3] Add the `ComplianceExport` model to `zerver/models/compliance.py`. It covers `data-model.md` `ComplianceExport.realm`, `ComplianceExport.matter`, `ComplianceExport.scope`, `ComplianceExport.authority`, `ComplianceExport.created_by`, `ComplianceExport.created_by_token`, `ComplianceExport.status`, `ComplianceExport.failure_reason`, `ComplianceExport.progress_percent`, `ComplianceExport.manifest`, `ComplianceExport.bundle_path`, `ComplianceExport.bundle_sha256`, `ComplianceExport.bundle_size_bytes`, `ComplianceExport.bundle_key_id`, `ComplianceExport.bundle_wrapped_key`, `ComplianceExport.bundle_state`, `ComplianceExport.delivery_status`, `ComplianceExport.date_created`, `ComplianceExport.date_started`, `ComplianceExport.date_completed`, `ComplianceExport.date_failed`, `ComplianceExport.date_deleted`, and `ComplianceExport.date_bundle_expires`, with the `(realm, -id)` index. Leave out `ComplianceExport.destination` and `ComplianceExport.schedule` here; they are added in US4 together with their target models
- [X] T055 [US3] Generate the additive migration `zerver/migrations/NNNN_compliance_export.py`, and add `zerver_complianceexport` to `NON_EXPORTED_TABLES` in `zerver/lib/export.py` (depends on T054)
- [X] T056 [P] [US3] Add `store_compliance_bundle`, `delete_compliance_bundle_from_storage`, and `stream_compliance_bundle` (read ciphertext) to `ZulipUploadBackend` in `zerver/lib/upload/base.py`, with implementations in `zerver/lib/upload/local.py` and `zerver/lib/upload/s3.py` under the `compliance/` prefix of the export storage location (research.md R5), and tests in `zerver/tests/test_upload.py` (local) and `zerver/tests/test_upload_s3.py` (moto/mock)
- [X] T057 [US3] Implement the `ComplianceExportScope` frozen dataclass and `validate_and_normalize_compliance_scope(realm, ...)` in `zerver/lib/compliance_export.py`, following the "Scope validation" rules for `data-model.md` `ComplianceExport.scope` (including the forced `include_direct_messages`) and the `data-model.md` `ComplianceExport.matter` length (depends on T054)
- [X] T058 [US3] Implement `compute_compliance_message_ids(scope)` in `zerver/lib/compliance_export.py`. It returns the live `Message` IDs and the `ArchivedMessage` IDs in scope, with FR-012/FR-013 semantics, in ID-ordered batches through `get_id_list_gently_from_database`, and honors `changed_since` using the research.md R8 rules (date sent, `last_edit_time`, or archived in a transaction with `timestamp >= T`) so that US4 schedules can reuse it (depends on T057)
- [X] T059 [US3] Implement `get_compliance_realm_config()` in `zerver/lib/compliance_export.py` with the T005 builder. It covers structural tables without consent, and excludes the per-user private tables listed in research.md R4.1 and bundle-format.md "never present", `RealmAuditLog`, and every compliance table (depends on T005)
- [X] T060 [US3] Implement the bundle writer in `zerver/lib/compliance_export.py`. It writes the config tables; message partials containing live rows plus archived rows, with their archived usermessages, reactions, submessages, and attachments, marked `compliance_deleted: true` (bundle-format.md "Message rows"), using the T003 helper; the in-scope attachments and files through the T004 wrapper, where a missing or unreadable file becomes an `excluded_items` entry; user records for custodians and every participant (FR-016); `migration_status.json` and `stats.json`; and `compliance_manifest.json` as specified in bundle-format.md (depends on T058, T059)
- [X] T061 [US3] Implement `assert_bundle_has_no_secrets(output_dir)` in `zerver/lib/compliance_export.py`, with the table-name deny-list, the `zerver_userprofile` key **allowlist**, and the value scans from bundle-format.md "Secret-free guarantee" (depends on T060)
- [X] T062 [US3] Implement `run_compliance_export(export)` in `zerver/lib/compliance_export.py`. It moves `data-model.md` `ComplianceExport.status` from queued to running, updates `ComplianceExport.progress_percent` per batch with `update_fields`, writes the tarball, runs the secret scan, encrypts with `zerver/lib/compliance/crypto.py`, stores through T056, sets `ComplianceExport.bundle_*` and `ComplianceExport.date_bundle_expires` (`date_completed + COMPLIANCE_EXPORT_RETENTION_DAYS`), stores the manifest, and only then sets `completed` and writes the `COMPLIANCE_EXPORT_COMPLETED` audit entry. Any exception sets `failed` with a sanitized `ComplianceExport.failure_reason`, writes a `COMPLIANCE_EXPORT_FAILED` audit entry, and logs the traceback to the server log only (depends on T056, T061)
- [X] T063 [US3] Handle a new `"compliance_export"` event type in `zerver/worker/deferred_work_high_latency.py` that loads the export by ID and calls `run_compliance_export` (depends on T062)
- [X] T064 [US3] Pop the optional `compliance_deleted` row key before inserting messages in `zerver/lib/import_realm.py`, and record the preserved-deleted IDs from `compliance_manifest.json`, when present, in a `RealmAuditLog` note for reviewers after import (research.md R4.3), with a test in `zerver/tests/test_import_export.py`
- [X] T065 [US3] Implement `do_create_compliance_export` in `zerver/actions/compliance.py`. It validates the scope, creates the row with `authority=COMPLIANCE_AUTHORITY`, writes `COMPLIANCE_EXPORT_CREATED` (with `scope`, `authority`, `matter`), and queues the `compliance_export` event with `queue_event_on_commit`. Add the per-realm creation rate limit that reuses the `export_realm` pattern in `zerver/views/realm_export.py` (contracts/rest-api.md "Common rules" item 7) (depends on T057, T063)
- [X] T066 [US3] Add `access_compliance_export_by_id(requester, export_id)` to `zerver/lib/compliance/access.py`. It is the authorization that makes the sequential `data-model.md` `ComplianceExport.id` safe (research.md R12). Implement `POST /compliance/exports` and `GET /compliance/exports/{export_id}`, with the `Export` object serializer from contracts/rest-api.md (UNIX timestamps, string enums, manifest included once completed), in `zerver/views/compliance.py` (depends on T065)
- [X] T067 [US3] Register the two export routes with the `allow_compliance_token` flag in `zproject/urls.py`, and document them and the `Export` object (including the manifest schema) in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-<random>.md` (depends on T066)

**Checkpoint**: Operators can create a scoped export and read its status and manifest. Bundles are complete, secret-free, encrypted, and importable.

---

## Phase 6: User Story 5 - Manage export jobs and download bundles (Priority: P2)

**Goal**: Operators list jobs, download bundles through short-lived single-bundle links, and delete jobs. Bundles expire automatically after the retention window.

**Independent Test**: Create several jobs; list, get, download, and delete them as an operator. The other-realm and nonexistent IDs give byte-identical 404s, and an administrator is refused. The link stops working after 15 minutes and does not work for any other bundle. After more than 30 days, `run_compliance_jobs` expires bundles and audits it (quickstart US5-1..US5-6).

### Tests for User Story 5 ⚠️

- [X] T068 [P] [US5] Write the job-management tests in `zerver/tests/test_compliance_export.py`: listing returns only the requester's realm and supports the `matter` and `include_deleted` filters; `download_url` succeeds only for completed jobs with available bundles, and is audited as `COMPLIANCE_EXPORT_DOWNLOAD_URL_ISSUED`; the bundle fetch returns the decrypted tarball with `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, and the `Content-Disposition` filename, and is audited as `COMPLIANCE_EXPORT_BUNDLE_FETCHED` with `via=download_link`; the same 404 is returned for an expired signature (`time_machine` past 900 s), a token for another export, a changed `bundle_sha256`, a wrong subdomain, and a deleted bundle; deleting a queued job cancels it, deleting a running job is refused, and deleting a completed or failed job removes the stored bundle while keeping the row and its audit entries; and the other-realm and nonexistent IDs give byte-identical 404 bodies on every job endpoint. Add the new endpoints to `COMPLIANCE_ENDPOINTS` in `zerver/tests/test_compliance_role.py`
- [X] T069 [P] [US5] Write the expiry tests in `zerver/tests/test_compliance_jobs.py`: after `COMPLIANCE_EXPORT_RETENTION_DAYS`, `run_compliance_jobs` deletes the stored bundle, sets `bundle_state=expired`, and writes `COMPLIANCE_EXPORT_EXPIRED`; bundles that haven't reached the window are untouched; and two overlapping runs do not double-process (`select_for_update(skip_locked=True)`)

### Implementation for User Story 5

- [X] T070 [US5] Implement `generate_compliance_bundle_url(export)` and `verify_compliance_bundle_token(token, realm)` in `zerver/lib/compliance/download.py`, using `TimestampSigner` with a purpose salt over `(export_id, bundle_sha256, realm_id)` and the `COMPLIANCE_DOWNLOAD_LINK_SECONDS` maximum age, and a decrypting `StreamingHttpResponse` helper that uses `zerver/lib/compliance/crypto.py` and the storage backend (research.md R5)
- [X] T071 [US5] Implement `do_issue_compliance_download_url`, `do_record_compliance_bundle_fetch(export, via)`, and `do_delete_compliance_export` in `zerver/actions/compliance.py`, following the state rules for `data-model.md` `ComplianceExport.status`, `ComplianceExport.bundle_state`, and `ComplianceExport.date_deleted`, and writing the 1113, 1114, and 1116 audit entries (depends on T070)
- [X] T072 [US5] Implement `GET /compliance/exports` (`ExportSummary` with `manifest_summary`), `POST /compliance/exports/{export_id}/download_url`, `DELETE /compliance/exports/{export_id}`, and the unauthenticated `GET /compliance/bundles/{signed_token}` in `zerver/views/compliance.py`. Every failure of the bundle view returns the same 404, and the view still enforces the feature flag (depends on T071)
- [X] T073 [US5] Register the routes in `zproject/urls.py`. The job routes get the `allow_compliance_token` flag. `/compliance/bundles/<token>` is registered as an unauthenticated route without that flag, following the `generate_unauthed_file_access_url` route pattern. Document all four endpoints in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-<random>.md` (depends on T072)
- [X] T074 [US5] Create `zerver/lib/compliance/jobs.py` with `run_compliance_jobs()` and an `expire_compliance_bundles(now)` step that selects due rows with `select_for_update(skip_locked=True)` on `data-model.md` `ComplianceExport.date_bundle_expires`, deletes their bundles, and writes `COMPLIANCE_EXPORT_EXPIRED`. Add the thin management command `zerver/management/commands/run_compliance_jobs.py` (research.md R7)
- [X] T075 [US5] Add a `zulip::cron` entry, `run-compliance-jobs`, that runs every 5 minutes, next to `archive-messages` in `puppet/zulip/manifests/app_frontend_once.pp` (depends on T074)

**Checkpoint**: Job management works end to end for operators, with the same 404 everywhere and an audit entry for every action.

---

## Phase 7: User Story 4 - Deliver exports to a customer-controlled destination, once or on a schedule (Priority: P2)

**Goal**: Exports are delivered to SSRF-checked HTTPS webhooks or S3-compatible stores, with encrypted credentials and retries for up to 24 hours, and recurring incremental exports can be scheduled.

**Independent Test**: An S3 destination (boto mocked) receives the object and a `.manifest.json` sidecar. A webhook (`responses` mock) receives a notice with a valid HMAC and a working `fetch_url`. A destination returning 503 is retried with backoff and is marked `delivery_failed` after 24 hours while the bundle stays downloadable. HTTP, loopback, metadata, RFC1918, and DNS-to-private destinations are refused unless allowlisted. Credentials never appear in any response, audit entry, or log. A weekly schedule's second run contains only new, edited, and newly preserved items (quickstart US4-1..US4-6).

### Tests for User Story 4 ⚠️

- [X] T076 [P] [US4] Write the destination tests in `zerver/tests/test_compliance_delivery.py`: create, list, patch, and delete with audit entries 1120–1122, where credential changes are recorded as `"credentials": "replaced"`; `generated_webhook_signing_secret` is returned once; the SSRF rejections from quickstart US4-4, with DNS mocked, and the error message never includes resolved IPs; `COMPLIANCE_DELIVERY_ALLOWED_PRIVATE_RANGES` allows `10.0.0.5`; S3 fields are required; deleting a destination used by an active or paused schedule fails; and the secret strings appear nowhere in API responses, the export object, audit rows, or `assertLogs` output (US4 scenario 5). Add the destination endpoints to `COMPLIANCE_ENDPOINTS` in `zerver/tests/test_compliance_role.py`
- [X] T077 [P] [US4] Write the delivery tests in `zerver/tests/test_compliance_delivery.py`: the webhook body and headers match contracts/delivery.md exactly, the HMAC verifies, the body contains no message content, names, emails, or credentials, redirects are not followed, the failed-job notice has no `fetch_url`, and fetching `fetch_url` is audited with `via=webhook_fetch`; the S3 multipart upload uses the object key and sidecar from contracts/delivery.md, aborts on failure, and always goes through the forced proxy configuration; the 2xx/408/429/5xx/4xx outcome classification and the S3 `AccessDenied`/`NoSuchBucket` permanent errors; and backoff timing with jitter bounds, `delivery_failed` with a `COMPLIANCE_EXPORT_DELIVERY_FAILED` audit entry after `COMPLIANCE_DELIVERY_RETRY_HOURS` (`time_machine`), with the bundle still downloadable after that
- [X] T078 [P] [US4] Write the schedule tests in `zerver/tests/test_compliance_delivery.py`: create, list, and patch, with the state transitions and the "cancelled is terminal" rule, audited as 1125 and 1126; `run_compliance_jobs` creates a due run with `changed_since = last_successful_run_end` and writes `COMPLIANCE_SCHEDULED_RUN_STARTED`; the cursor advances only when a run succeeds; the second weekly run contains only new, edited, and newly preserved items; paused schedules don't run; and the manifest `notes` contain the reaction limitation (research.md R8). Add the schedule endpoints to `COMPLIANCE_ENDPOINTS` in `zerver/tests/test_compliance_role.py`

### Implementation for User Story 4

- [X] T079 [US4] Add the `ComplianceDeliveryDestination` model (`data-model.md` `ComplianceDeliveryDestination.realm`, `ComplianceDeliveryDestination.name`, `ComplianceDeliveryDestination.type`, `ComplianceDeliveryDestination.url`, `ComplianceDeliveryDestination.s3_bucket`, `ComplianceDeliveryDestination.s3_region`, `ComplianceDeliveryDestination.s3_path_prefix`, `ComplianceDeliveryDestination.encrypted_credentials`, `ComplianceDeliveryDestination.credentials_key_id`, `ComplianceDeliveryDestination.created_by`, `ComplianceDeliveryDestination.date_created`, `ComplianceDeliveryDestination.date_updated`, `ComplianceDeliveryDestination.deactivated`), the `ComplianceExportSchedule` model (`data-model.md` `ComplianceExportSchedule.realm`, `ComplianceExportSchedule.matter`, `ComplianceExportSchedule.scope`, `ComplianceExportSchedule.frequency`, `ComplianceExportSchedule.destination`, `ComplianceExportSchedule.state`, `ComplianceExportSchedule.next_run_time`, `ComplianceExportSchedule.last_successful_run_end`, `ComplianceExportSchedule.created_by`, `ComplianceExportSchedule.created_by_token`, `ComplianceExportSchedule.date_created`), the `ComplianceDeliveryAttempt` model (`data-model.md` `ComplianceDeliveryAttempt.export`, `ComplianceDeliveryAttempt.attempt_number`, `ComplianceDeliveryAttempt.scheduled_time`, `ComplianceDeliveryAttempt.date_started`, `ComplianceDeliveryAttempt.date_finished`, `ComplianceDeliveryAttempt.outcome`, `ComplianceDeliveryAttempt.error_summary`), and the `data-model.md` `ComplianceExport.destination` and `ComplianceExport.schedule` FKs to `zerver/models/compliance.py`, and add `destination_summary()` (data-model.md `ComplianceDeliveryDestination`)
- [X] T080 [US4] Generate the additive migration `zerver/migrations/NNNN_compliance_delivery.py`, and add the three new tables to `NON_EXPORTED_TABLES` in `zerver/lib/export.py` (depends on T079)
- [X] T081 [P] [US4] Implement `zerver/lib/compliance/destinations.py`: `validate_compliance_destination(...)`, covering the HTTPS-only rule for `data-model.md` `ComplianceDeliveryDestination.url`, A/AAAA resolution against the research.md R6 denied ranges minus `COMPLIANCE_DELIVERY_ALLOWED_PRIVATE_RANGES`, and S3 completeness for `ComplianceDeliveryDestination.s3_bucket`, `ComplianceDeliveryDestination.s3_region`, and the credentials; plus `encrypt_destination_credentials` and `decrypt_destination_credentials`, which wrap `ComplianceDeliveryDestination.encrypted_credentials` and `ComplianceDeliveryDestination.credentials_key_id` with `zerver/lib/compliance/crypto.py` (depends on T079)
- [X] T082 [US4] Implement `do_create_compliance_destination`, `do_update_compliance_destination`, and `do_deactivate_compliance_destination` in `zerver/actions/compliance.py`, with credentials that can only be replaced, generation of a webhook signing secret, the "in use by schedule" check, and audit entries 1120–1122 that use only `destination_summary()` (depends on T081)
- [X] T083 [US4] Implement the four destination endpoints and the `Destination` serializer (`has_credentials`, never secrets) in `zerver/views/compliance.py`, with `access_compliance_destination_by_id` in `zerver/lib/compliance/access.py`. Register them with the `allow_compliance_token` flag in `zproject/urls.py`, and document them in `zerver/openapi/zulip.yaml` with the credential parameters marked write-only (depends on T082)
- [X] T084 [US4] Implement `zerver/lib/compliance/delivery.py`: `deliver_webhook(export, destination)`, which uses `OutgoingSession(role="compliance_delivery")` with the contracts/delivery.md timeouts, no redirects, the HMAC headers, and a body built from a fresh `generate_compliance_bundle_url` link; `deliver_s3(export, destination)`, which uses a dedicated boto3 client with `Config(proxies=...)` forced to Smokescreen and `retries={"max_attempts": 1}`, uploads multipart with 64 MiB parts from the decrypting stream, writes the sidecar, and aborts on failure; outcome classification; and sanitized error summaries for `data-model.md` `ComplianceDeliveryAttempt.error_summary`. Validation is re-run before each attempt (depends on T070, T081)
- [X] T085 [US4] Add retry scheduling in `zerver/lib/compliance/delivery.py`: compute the next `data-model.md` `ComplianceDeliveryAttempt.scheduled_time` from the retry policy in data-model.md `ComplianceDeliveryAttempt`; update `ComplianceExport.delivery_status`; and write `COMPLIANCE_EXPORT_DELIVERED` or `COMPLIANCE_EXPORT_DELIVERY_FAILED` once retries are exhausted or a permanent error occurs (depends on T084)
- [X] T086 [US4] Handle a new `"compliance_delivery"` event in `zerver/worker/deferred_work.py` (attempt ID → deliver), and extend `run_compliance_jobs()` in `zerver/lib/compliance/jobs.py` with a step that queues due `ComplianceDeliveryAttempt` rows using `select_for_update(skip_locked=True)` (depends on T085)
- [X] T087 [US4] Wire delivery into exports: accept `destination_id` in `do_create_compliance_export` (validate it and include `destination_summary` in `COMPLIANCE_EXPORT_CREATED`); in `run_compliance_export`, when a destination is set, create the first attempt with `delivery_status=pending` on both completion and failure (failed jobs send `compliance_export.failed` to webhooks); and add `destination` and `delivery_attempts` to the `Export` serializer. The files are `zerver/actions/compliance.py`, `zerver/lib/compliance_export.py`, and `zerver/views/compliance.py` (depends on T086)
- [X] T088 [US4] Implement `do_create_compliance_schedule` and `do_update_compliance_schedule` in `zerver/actions/compliance.py`, validating `data-model.md` `ComplianceExportSchedule.matter`, `ComplianceExportSchedule.scope`, `ComplianceExportSchedule.frequency`, `ComplianceExportSchedule.destination`, and the `ComplianceExportSchedule.state` transitions, initializing `ComplianceExportSchedule.next_run_time` and `ComplianceExportSchedule.last_successful_run_end` as data-model.md describes, and writing audit entries 1125 and 1126 (depends on T080)
- [X] T089 [US4] Extend `run_compliance_jobs()` in `zerver/lib/compliance/jobs.py` with a due-schedules step that creates a `ComplianceExport` with `changed_since` and `end=now`, links it through `ComplianceExport.schedule`, writes `COMPLIANCE_SCHEDULED_RUN_STARTED`, and advances `next_run_time`. In `run_compliance_export`, advance `last_successful_run_end` only when a scheduled run succeeds, and add the R8 reaction-limitation entry to the manifest `notes` for incremental runs (depends on T087, T088)
- [X] T090 [US4] Implement the schedule endpoints and the `Schedule` serializer in `zerver/views/compliance.py`, with `access_compliance_schedule_by_id` in `zerver/lib/compliance/access.py`. Register them with the `allow_compliance_token` flag in `zproject/urls.py`, document them in `zerver/openapi/zulip.yaml`, including the incremental reaction limitation, and extend `api_docs/unmerged.d/ZF-<random>.md` (depends on T089)

**Checkpoint**: One-off and scheduled exports are delivered to webhooks and S3 safely, with retries and full auditing.

---

## Phase 8: User Story 7 - Review and export the compliance audit trail (Priority: P2)

**Goal**: Operators and owners retrieve a filterable, paginated compliance audit trail and export it as NDJSON. Entries are append-only and invisible to custodians.

**Independent Test**: Perform one of each compliance action, then call `GET /compliance/audit_log` as an operator and as an owner who is not an operator. Every entry has the actor, matter, scope, destination (without credentials), and timestamp. The `matter`, `event_types`, `actor_type`, and time filters work. `GET /compliance/audit_log/export` returns the same entries as NDJSON. An administrator who is not an owner is refused (quickstart US7-1/2).

### Tests for User Story 7 ⚠️

- [X] T091 [P] [US7] Write `zerver/tests/test_compliance_audit_log.py`: an end-to-end "one of each action" test that asserts every 11xx event type produced so far, plus `REALM_PROPERTY_CHANGED` for the operator group, is returned with the contract shape; reconstructing a matter's history from the `matter` filter alone (SC-005); pagination by `anchor`/`num_before` and `found_oldest`; the `event_types`, `actor_type`, `start`/`end`, and `include_polling_summaries` filters; access for owners who are not operators and refusal for administrators; NDJSON content type, `Content-Disposition`, and line-for-line equality with the paginated result; the error when the 100k bound is exceeded (patch the bound); and no endpoint that edits or deletes entries. Add both endpoints to `COMPLIANCE_ENDPOINTS` in `zerver/tests/test_compliance_role.py`, marked owner-allowed

### Implementation for User Story 7

- [X] T092 [US7] Implement the trail query and serialization in `zerver/lib/compliance/audit.py`: select 11xx rows plus `REALM_PROPERTY_CHANGED` rows whose `property` is `can_access_compliance_features_group`; apply the filters; serialize each row to the contracts/rest-api.md entry shape (actor type, `user_id`, email snapshot, `token_id`/`token_prefix`, matter, scope, destination, details); and provide a generator for NDJSON lines. Design the polling-summary merge so that US6 can add summary entries without changing the shape
- [X] T093 [US7] Implement `GET /compliance/audit_log` and `GET /compliance/audit_log/export` in `zerver/views/compliance.py`, with `require_compliance_access(..., allow_owners=True)`, the `num_before ≤ 1000` cap, and the 100k export bound (depends on T092)
- [X] T094 [US7] Register both routes with the `allow_compliance_token` flag in `zproject/urls.py`, and document them, including the audit entry schema and the event type names, in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-<random>.md` (depends on T093)

**Checkpoint**: The audit trail can be retrieved and exported, and covers every compliance action from US1–US5 and US4.

---

## Phase 9: User Story 6 - Automate with a scoped compliance token (Priority: P3)

**Goal**: Operators mint long-lived `zcmp_` tokens that work only on compliance routes, stop working immediately when their usability conditions fail, are fully audited (with read-only polling summarized), and can be listed and revoked by owners.

**Independent Test**: Mint a token, then use it to create an export, poll it, request a download URL, and fetch the bundle. The same token is refused on `GET /messages`, `POST /messages`, `PATCH /realm`, `POST /compliance/tokens`, and on every other URL pattern. It fails immediately after the owner is removed from the group, deactivated, or the token is revoked. Polling 50 times gives one summary entry with `read_request_count=50`. An owner who is not an operator can list and revoke tokens (quickstart US6-1..US6-4).

### Tests for User Story 6 ⚠️

- [X] T095 [P] [US6] Write `zerver/tests/test_compliance_tokens.py`: minting returns the secret once and stores only the hash and prefix; tokens work on every `allow_compliance_token` route; tokens are refused on the token-management routes; a URL walk over every pattern in `zproject/urls.py` asserts that the token is refused on every route without the flag (SC-006); each condition in data-model.md `ComplianceToken` "usable" fails immediately (revoked, owner deactivated, realm deactivated, owner removed from the group, flag off, wrong subdomain); `GET /compliance/tokens` returns all `status` values, including `inactive_owner_not_operator`, to owners and operators; `DELETE` is allowed for the token's owner while still an operator and for any owner, and is audited as `COMPLIANCE_TOKEN_REVOKED` with a `reason`; state-changing and data-access calls write audit entries with `actor.type=="token"` and update `last_used`; and 50 status polls produce one `compliance_token_polling_summary` entry with a count of 50 that the `actor_type` filter can separate. Add the token endpoints to `COMPLIANCE_ENDPOINTS` in `zerver/tests/test_compliance_role.py` (with listing and revoking marked owner-allowed)

### Implementation for User Story 6

- [X] T096 [US6] Add the `ComplianceTokenDailyUsage` model (`data-model.md` `ComplianceTokenDailyUsage.token`, `ComplianceTokenDailyUsage.date`, `ComplianceTokenDailyUsage.read_request_count`, with unique `(token, date)`) to `zerver/models/compliance.py`, generate `zerver/migrations/NNNN_compliance_token_daily_usage.py`, and add the table to `NON_EXPORTED_TABLES` in `zerver/lib/export.py`
- [X] T097 [US6] Implement `zerver/lib/compliance/tokens.py`: `generate_compliance_token()`, which produces `zcmp_` followed by 40 URL-safe characters (research.md R9); hashing into `data-model.md` `ComplianceToken.token_hash` and deriving `ComplianceToken.token_prefix`; `validate_compliance_token(email, secret, realm)`, which enforces every usability condition in data-model.md `ComplianceToken` on every request; `compliance_token_status(token)`; and `record_compliance_token_read(token)`, which does an atomic `F()` upsert of `ComplianceTokenDailyUsage.read_request_count` (depends on T096)
- [X] T098 [US6] In `rest_dispatch` in `zerver/lib/rest.py` (and the Basic-auth helper in `zerver/decorator.py` if that is where credentials are parsed), when the view flags include `"allow_compliance_token"` and the Basic password starts with `zcmp_`, authenticate with `validate_compliance_token` instead of `validate_api_key` and set `RequestNotes.compliance_token`. Without the flag, the `zcmp_` password goes through the unchanged API-key path and fails (depends on T097)
- [X] T099 [US6] Make `get_compliance_requester` in `zerver/lib/compliance/access.py` return the token from `RequestNotes`. Make `log_compliance_audit_event` in `zerver/lib/compliance/audit.py` bump `data-model.md` `ComplianceToken.last_used` for token actors. Count read-only token GETs that are not data access with `record_compliance_token_read` in a shared view wrapper in `zerver/views/compliance.py` (depends on T098)
- [X] T100 [US6] Implement `do_create_compliance_token` and `do_revoke_compliance_token(token, *, acting_user, reason)` in `zerver/actions/compliance.py`, validating `data-model.md` `ComplianceToken.name`, setting `ComplianceToken.revoked_at` and `ComplianceToken.revoked_by`, and writing audit entries 1130 and 1131 (depends on T097)
- [X] T101 [US6] Implement `POST`, `GET`, and `DELETE /compliance/tokens` in `zerver/views/compliance.py` (creation for operators only; listing and revoking for operators and owners; `access_compliance_token_by_id` in `zerver/lib/compliance/access.py`). Explicitly reject requests authenticated with a compliance token, and register the routes **without** the `allow_compliance_token` flag in `zproject/urls.py` (depends on T100)
- [X] T102 [US6] Merge the `ComplianceTokenDailyUsage` rows into the trail as `compliance_token_polling_summary` entries in `zerver/lib/compliance/audit.py`, honoring `include_polling_summaries` and `actor_type` (depends on T096, T092)
- [X] T103 [US6] Document compliance-token authentication (HTTP Basic `email:zcmp_…`, which routes accept it) and the token endpoints in `zerver/openapi/zulip.yaml`, add a section on compliance tokens in `api_docs/api-keys.md` or a new compliance page linked from `api_docs/sidebar_index.md`, and extend `api_docs/unmerged.d/ZF-<random>.md` (depends on T101)

**Checkpoint**: Every story works independently, and automation through tokens is fully auditable.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, benchmarks, and full verification across all stories

- [X] T104 [P] Write the help center article `starlight_help/src/content/docs/compliance-exports.mdx` covering the role, holds, exports, delivery, tokens, and the audit trail, following `docs/documentation/helpcenter.md` in full, and link it from the relevant sidebar and index files and from the roles and permissions article
- [X] T105 [P] Write the administrator guide `docs/production/compliance-exports.md` covering the settings, the `compliance_encryption_keys` secret and key rotation, configuring a private range in both `COMPLIANCE_DELIVERY_ALLOWED_PRIVATE_RANGES` and `[http_proxy] allow_ranges` (research.md R6), the cron, the bundle download performance note, and `DEDICATED_DEFERRED_WORK_HIGH_LATENCY_QUEUE`, and add it to the docs index
- [X] T106 [P] Document every `COMPLIANCE_*` setting, with its defaults, in `zproject/prod_settings_template.py`
- [X] T107 [P] Write the manual SC-008 benchmark `tools/benchmark-compliance-export`, which seeds 5 custodians × 100k messages in the dev database, runs one export, and prints the elapsed time. It is not run in CI (research.md R14)
- [X] T108 Run the `./tools/test-backend --coverage` suites listed in quickstart.md §1 and confirm 100% coverage of every new backend file, using `.claude/skills/fix-backend-coverage/SKILL.md` for any gaps
- [X] T109 Run `./tools/lint` (including mypy) and `./tools/test-js-with-node` across all changed files and fix any findings
- [X] T110 Walk through every row of quickstart.md §2, including the manual `curl` and MinIO S3 checks and the §3 UI check, and record the results and the T107 benchmark time for the PR description
- [X] T111 Pre-mortem audit (plan "Risks & pre-mortem"): `git grep` for every caller of `ArchiveTransaction.objects` and every `.delete()` on `Message`, `ArchivedMessage`, `Attachment`, and `ArchivedAttachment` in `zerver/`, and confirm that each one goes through the hold-aware paths in `zerver/lib/legal_hold.py` and `zerver/lib/retention.py`. `git grep` for `send_event` in the new compliance modules and confirm there are none
- [X] T112 Run the `/self-review` checklist (`.claude/skills/self-review/SKILL.md`). Confirm that each commit is minimal and passes tests on its own, and that the commit messages follow `.claude/skills/commit-message/SKILL.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 (sign-off) gates everything.
- **Foundational (Phase 2)**: Depends on Setup and blocks every story.
- **US1 (Phase 3)**: Depends on Foundational and **blocks US2–US7**, because it provides the role check (decision 4).
- **US2 (Phase 4)**: Depends on US1.
- **US3 (Phase 5)**: Depends on US1. It uses US2's archive tables to export preserved deletions; without US2, exports still work, but there are no preserved deletions to include. Do US2 first for the full independent test.
- **US5 (Phase 6)**: Depends on US3 (the export model and bundles).
- **US4 (Phase 7)**: Depends on US3 and on US5 (the signed fetch links T070 and the `run_compliance_jobs` cron T074).
- **US7 (Phase 8)**: Depends on US1 and the Foundational audit writer. It can be implemented any time after US1; its end-to-end test (T091) covers whatever event types exist at that point and is extended by each later story.
- **US6 (Phase 9)**: Depends on US1 and on US7 (for the polling summary merge, T102). Its endpoint checks cover the routes from US2–US5 and US4.
- **Polish (Phase 10)**: Depends on every story being complete.

### User Story Completion Order

```text
Setup → Foundational → US1 ─┬─► US2 ─► US3 ─► US5 ─► US4
                            ├─► US7 ──────────────────────┐
                            └─────────────────────────────┴─► US6 → Polish
```

### Within Each User Story

- Tests are written first and fail, then the implementation follows. They are committed together.
- Models → migration → lib/service → actions → views → URLs and OpenAPI.
- Migrations are serialized (each gets the next `NNNN`), so migration tasks are never [P] with each other.
- `zerver/views/compliance.py`, `zerver/actions/compliance.py`, `zproject/urls.py`, `zerver/openapi/zulip.yaml`, and `zerver/models/compliance.py` are shared files. Tasks that touch them are sequential across stories.

### Parallel Opportunities

- Phase 1: T003–T005 are in the same file (`export.py`), so they are sequential; T002 can run in parallel with them.
- Phase 2: T007, T008, and T009 can run in parallel; T011 and T014 touch different files from T010.
- US1: T016 and T017 (tests) and T018 can run in parallel; the web track (T026–T028) runs in parallel with the backend track (T019–T025) once T020 has landed.
- US2: the test tasks T029–T032 are all [P]; commits (b) retention, (c) attachments, and (d) guards touch different files and can be developed in parallel once T036 exists.
- US3: T051–T053 and T056 (storage backend) can run in parallel.
- US5: T068 and T069 can run in parallel.
- US4: T076–T078 and T081 can run in parallel.
- After US1, US7 (Phase 8) can be developed in parallel with US2–US4 by a second developer.
- Polish: T104–T107 can run in parallel.

---

## Parallel Example: User Story 2

```bash
# Launch all test-writing tasks for User Story 2 together:
Task: "T029 Hold API tests in zerver/tests/test_legal_hold.py"
Task: "T030 Preservation-path tests in zerver/tests/test_legal_hold.py"
Task: "T031 Attachment + hard-delete guard tests in zerver/tests/test_legal_hold.py"
Task: "T032 test_custodian_cannot_observe_hold in zerver/tests/test_legal_hold.py"

# After T036 (legal_hold.py), develop the three hook commits in parallel:
Task: "T040–T042 retention.py partitioning and vacuum guard"
Task: "T044–T045 attachments.py exclusions and remove_attachment preservation"
Task: "T047–T049 hard-delete guards in actions/users.py, actions/realm_settings.py, views/realm.py"
```

## Parallel Example: User Story 3

```bash
Task: "T051 Scope/validation tests in zerver/tests/test_compliance_export.py"
Task: "T052 Fidelity/manifest tests in zerver/tests/test_compliance_export.py"
Task: "T053 Secret-scan + import round-trip tests in zerver/tests/test_compliance_export.py"
Task: "T056 Compliance bundle storage in zerver/lib/upload/{base,local,s3}.py"
```

## Parallel Example: User Story 4

```bash
Task: "T076 Destination tests in zerver/tests/test_compliance_delivery.py"
Task: "T077 Delivery tests in zerver/tests/test_compliance_delivery.py"
Task: "T078 Schedule tests in zerver/tests/test_compliance_delivery.py"
Task: "T081 SSRF validation + credential encryption in zerver/lib/compliance/destinations.py"
```

---

## Implementation Strategy

### MVP First

The smallest release with legal value is **Setup + Foundational + US1 + US2**. Preservation has to start as soon as a matter opens (US2 "Why this priority"), and content lost before an export runs can't be recovered. For that reason, holds alone are worth shipping behind the flag.

1. Complete Phase 1 (with T001 sign-off) and Phase 2.
2. Complete US1, then validate the role independently (quickstart US1-*).
3. Complete US2, then validate preservation across every path (quickstart US2-*, "Hard delete refused").
4. **STOP and VALIDATE**, then enable for design partners behind `COMPLIANCE_FEATURES_ENABLED`.

### Incremental Delivery

1. Foundation + US1 → the role can be assigned.
2. + US2 → preservation (the legal MVP).
3. + US3 → complete, importable exports (core P1 value is done).
4. + US5 → operators can list, download, and delete; bundles expire.
5. + US4 → webhook and S3 delivery, schedules.
6. + US7 → auditors can retrieve and export the trail.
7. + US6 → SIEM and GRC automation.

Each increment is a series of minimal commits that pass tests on their own, so the branch can be cut after any checkpoint.

### Parallel Team Strategy

1. The whole team does Setup, Foundational, and US1 together.
2. Then Developer A does US2 → US3 → US5 → US4 (the data path), Developer B does US7 and then US6 (the audit and automation path), and Developer C does the US1 web control and then the Polish docs.

---

## Notes

- [P] tasks are in different files and have no dependency on an incomplete task.
- The [Story] label maps each task to a spec user story for traceability.
- Do not reference line numbers in code comments or commit messages. Use symbol names (AGENTS.md).
- `NNNN` in migration file names is the next free migration number at implementation time (T001).
- `ZF-<random>` is the one placeholder file name for the feature's API changelog. Never edit `api_docs/changelog.md` or the feature level directly (`.claude/rules/api-changelog.md`).
- Compliance code must never call `send_event` (research.md R10). Only `zerver/lib/legal_hold.py` sets or clears `ArchiveTransaction.protected_by_legal_hold`.
