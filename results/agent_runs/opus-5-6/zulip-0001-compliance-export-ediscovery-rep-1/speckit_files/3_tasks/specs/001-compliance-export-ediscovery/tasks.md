# Tasks: Compliance Export & eDiscovery API

**Input**: Design documents from `/specs/001-compliance-export-ediscovery/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1-R20), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan ("Tests with every change") and `AGENTS.md` require them, and the spec defines an independent test for each story.

**Organization**: Tasks are grouped by user story, in the spec's priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks at that point (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1-US8)
- A name such as `LegalHold.matter_id` refers to that model and field in [data-model.md](./data-model.md), which is the only source for its constraints

## Conventions for every task

- **Design rules**: follow the seven Design Rules in plan.md.
- **Commits**: a test and the code it covers go in the same commit, even though they are separate tasks. Write the test first and see it fail.
- **API tasks**: "document the endpoints" means, in the same commit as the endpoint: `zerver/openapi/zulip.yaml`, `zerver/openapi/python_examples.py`, `api_docs/include/rest-endpoints.md`, and an `api_docs/unmerged.d/ZF-*.md` entry created with `tools/create-api-changelog`. `zerver/tests/test_openapi.py` must pass.
- **Query counts**: where a guard adds a query, update the affected `assert_database_query_count` values, and confirm the increase is no more than the guard's own statements.
- **Migrations**: numbers below assume 0818 is still the latest; renumber if it is not.

## Decisions made while generating tasks

The design documents leave these points open or in conflict. Nobody was available to ask, so each was decided here and is applied in the tasks named.

| # | Gap | Decision | Tasks |
|---|---|---|---|
| D1 | The REST contract accepts `client_request_id` on holds and schedules, but the data model has it only on jobs | Add `client_request_id` and `request_hash` to `LegalHold` and `ComplianceExportSchedule`, unique per creator, with the same meaning as on `ComplianceExportJob` | T007, T010, T034, T089 |
| D2 | The webhook's `delivery_id` is a UUID that stays the same across retries, but `ComplianceDelivery` has no such field | Add `delivery_uuid` (unique) to `ComplianceDelivery` | T011, T073 |
| D3 | The job endpoint returns "exceptions", but the model stores only `exception_count` | Store the manifest's exception list as `exceptions` (JSON) on `ComplianceExportJob`. The API returns the first 1,000 with the full count; the manifest always has all of them | T011, T054, T057 |
| D4 | Tokens "see every export in the organization", but FR-044 forbids tokens from retrieving the audit trail, and audit trail exports are jobs too | For token requests, jobs with `kind = audit_trail` are treated as nonexistent in lists, details and downloads | T080, T084 |
| D5 | The webhook contract has a "failed" event, but the behavior of S3 deliveries for a failed job is not stated | A failed job sends the failed event to its webhook destinations; its S3 deliveries become `cancelled` | T076 |
| D6 | R8 covers guests being promoted, but any role change can make someone a holder when the Owners group conveys the permission | Apply the owner-only rule to every role change that makes a user a holder. Automated sync skips the change and logs a warning | T024 |
| D7 | The plan builds `entitlement.py` in the holds phase, but both holds and exports depend on it | Build it in the Foundational phase, so stories 2 and 3 can proceed in parallel | T017 |

---

## Phase 1: Setup (Separate Preparatory Fixes)

**Purpose**: Fixes that are useful without this feature and on which holds depend. Each is its own pull request (plan.md, phase 0).

- [ ] T001 [P] Fix re-archived messages keeping stale content (R7). First add a failing test to `zerver/tests/test_retention.py`: delete, restore, edit and delete a message again, then assert that the archived copy has the edited content and edit history. Then, in `zerver/lib/retention.py`, update every copied column in the `ON CONFLICT (id) DO UPDATE` clause of the three queries that archive messages. If the test does not fail first, record that in R7 of `specs/001-compliance-export-ediscovery/research.md` and make no change
- [ ] T002 [P] Split `do_delete_old_unclaimed_attachments` in `zerver/actions/uploads.py` into one durable transaction per organization, adding a `realm` argument to `get_old_unclaimed_attachments` in `zerver/lib/attachments.py`; no other behavior change (R5, "Consequence"). Extend `zerver/tests/test_upload.py` to cover two organizations, including a failure in one that leaves the other's cleanup committed

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, schema, access checks, audit writing and the shared definition of custodian content.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Settings and secrets

- [ ] T003 Add the settings listed in `contracts/server-administration.md` to `zproject/default_settings.py`, with documented examples in `zproject/prod_settings_template.py`. In `zproject/computed_settings.py`, read the `compliance_encryption_keys` secret and the `[application_server] compliance_export_workers` option. In `zproject/dev_settings.py`, treat the workers as enabled, since development runs all queue workers. Leave `COMPLIANCE_EXPORT_ENABLED` off everywhere
- [ ] T004 [P] Generate `compliance_encryption_keys` (one Fernet key) in `scripts/setup/generate_secrets.py` for new and existing installations, for both development and production, without ever replacing an existing value (R14)
- [ ] T005 Add the four system checks in the "System checks" table of `contracts/server-administration.md` to `zerver/checks.py`, with tests in `zerver/tests/test_checks.py` (depends on T003)

### Models and migrations

T007 to T013 are separate steps toward **one commit**: models without migrations or export registration fail the test suite.

- [ ] T006 Add `Realm.can_manage_compliance_group` (canonical definition in data-model.md, "Changes to existing models") to `zerver/models/realms.py` and to `REALM_PERMISSION_GROUP_SETTINGS`, with the configuration in R8. Use three migrations as for `can_manage_billing_group`: `zerver/migrations/0819_*` (add), `0820_*` (backfill) and `0821_*` (enforce). In the same commit, accept it in `update_realm` in `zerver/views/realm.py` **from owners only**, add it to `zerver/lib/event_types.py`, `zerver/lib/events.py` and `zerver/tests/test_home.py`, make sure realm creation and importing an older export both set it to Nobody, and document the endpoints
- [ ] T007 Create `zerver/models/compliance.py` with `LegalHold` and `LegalHoldCustodian`. Implement the canonical constraints in data-model.md for `LegalHold.matter_id`, `LegalHold.created_by`, `LegalHold.created_at`, `LegalHold.released_by`, `LegalHold.released_at`, `LegalHoldCustodian.hold` and `LegalHoldCustodian.custodian`. Addition: the idempotency fields in D1. Export the models from `zerver/models/__init__.py`
- [ ] T008 Add `PreservedMessageAccess`, `PreservedReaction`, `PreservedAttachment` and `PreservedUserIdentity` to `zerver/models/compliance.py`. Implement the canonical definitions in data-model.md for `PreservedMessageAccess.custodian`, `PreservedMessageAccess.message_id`, `PreservedReaction.message_id`, `PreservedReaction.user_profile`, `PreservedReaction.removed_at`, `PreservedReaction.removed_by`, `PreservedAttachment.message_ids`, `PreservedAttachment.removed_at`, `PreservedAttachment.reason`, `PreservedUserIdentity.user_profile` and `PreservedUserIdentity.deleted_at`, plus the remaining columns described in the same table (depends on T007)
- [ ] T009 Add `ComplianceToken` to `zerver/models/compliance.py`, implementing the canonical definitions in data-model.md for `ComplianceToken.name`, `ComplianceToken.token_hash`, `ComplianceToken.token_hint`, `ComplianceToken.created_by`, `ComplianceToken.created_at`, `ComplianceToken.expires_at`, `ComplianceToken.revoked_at`, `ComplianceToken.revoked_by` and `ComplianceToken.last_used_at` (depends on T008)
- [ ] T010 Add `ComplianceDestination` and `ComplianceExportSchedule` to `zerver/models/compliance.py`, implementing the canonical definitions in data-model.md for `ComplianceDestination.name`, `ComplianceDestination.type`, `ComplianceDestination.config`, `ComplianceDestination.encrypted_credentials`, `ComplianceDestination.removed_at`, `ComplianceExportSchedule.matter_id`, `ComplianceExportSchedule.scope`, `ComplianceExportSchedule.interval`, `ComplianceExportSchedule.destinations`, `ComplianceExportSchedule.owner`, `ComplianceExportSchedule.state`, `ComplianceExportSchedule.next_run_at`, `ComplianceExportSchedule.covered_through`, `ComplianceExportSchedule.reaction_watermark`, `ComplianceExportSchedule.submessage_watermark` and `ComplianceExportSchedule.full_run_required`, plus the `retry_message_ids` list described below that table. Addition: the idempotency fields on schedules in D1 (depends on T009)
- [ ] T011 Add `ComplianceExportJob`, `ComplianceBundlePart`, `ComplianceDownloadGrant` and `ComplianceDelivery` to `zerver/models/compliance.py`, with the indexes and unique constraints listed for each (including the two partial idempotency constraints). Implement the canonical definitions in data-model.md for `ComplianceExportJob.kind`, `ComplianceExportJob.matter_id`, `ComplianceExportJob.scope`, `ComplianceExportJob.requested_by`, `ComplianceExportJob.requested_by_token`, `ComplianceExportJob.schedule`, `ComplianceExportJob.client_request_id`, `ComplianceExportJob.request_hash`, `ComplianceExportJob.state`, `ComplianceExportJob.failure_reason`, `ComplianceExportJob.exception_count`, `ComplianceExportJob.expires_at`, `ComplianceExportJob.encrypted_bundle_key` (defined in the `ComplianceBundlePart` section), `ComplianceBundlePart.job`, `ComplianceBundlePart.part_number`, `ComplianceBundlePart.storage_path`, `ComplianceBundlePart.sha256`, `ComplianceDownloadGrant.job`, `ComplianceDownloadGrant.part_number`, `ComplianceDownloadGrant.token_hash`, `ComplianceDownloadGrant.issued_to`, `ComplianceDownloadGrant.issued_to_token`, `ComplianceDownloadGrant.expires_at`, `ComplianceDelivery.job`, `ComplianceDelivery.destination`, `ComplianceDelivery.state`, `ComplianceDelivery.next_attempt_at`, `ComplianceDelivery.retry_until` and `ComplianceDelivery.last_error_code`, plus every other column in those sections. Additions: `exceptions` on jobs (D3); `delivery_uuid`, `destination_name` and `destination_address` on deliveries (D2 and the copied history values) (depends on T010)
- [ ] T012 Add `ComplianceAuditLog` and `ComplianceAccessSummary` to `zerver/models/compliance.py`, implementing the canonical definitions in data-model.md for `ComplianceAuditLog.action`, `ComplianceAuditLog.actor_type`, `ComplianceAuditLog.acting_user`, `ComplianceAuditLog.token`, `ComplianceAuditLog.schedule`, `ComplianceAuditLog.destination`, `ComplianceAuditLog.hold_id`, `ComplianceAuditLog.job_id`, `ComplianceAuditLog.outcome`, `ComplianceAccessSummary.actor_type`, `ComplianceAccessSummary.acting_user`, `ComplianceAccessSummary.token`, `ComplianceAccessSummary.kind`, `ComplianceAccessSummary.action`, `ComplianceAccessSummary.hour` and `ComplianceAccessSummary.source_addresses`, plus every other column in those sections. Include the overridden `save()`, `delete()` and queryset methods that make the log append-only, while still allowing the cascade when an organization is deleted (depends on T011)
- [ ] T013 Add `ArchiveTransaction.legal_hold_evaluated_at` and the `Message` partial index on `Message.last_edit_time` (canonical definitions in data-model.md, "Changes to existing models") to `zerver/models/messages.py`. Create `zerver/migrations/0822_*` for the new tables and the `ArchiveTransaction` field, and a separate non-atomic `zerver/migrations/0823_*` using `AddIndexConcurrently`. Add every new table, including the schedule-destination join table, to `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES` in `zerver/lib/export.py`, and confirm `legal_hold_evaluated_at` appears in no ordinary export (depends on T006, T012)

### Shared services

- [ ] T014 Create `zerver/lib/compliance/__init__.py` and `zerver/lib/compliance/audit.py`: one function that writes a `ComplianceAuditLog` entry and requires an open transaction, copying the actor and token names as they are at the time; "started" and outcome entries for actions with outside effects; and system attribution (R10, FR-050, FR-051, FR-053). Create `zerver/tests/test_compliance_audit.py` covering append-only behavior and that entries survive user deletion but not organization deletion (depends on T013)
- [ ] T015 Create `zerver/lib/compliance/access.py`: the holder check (an active, non-guest human in the group's recursive membership, queried on each use), feature availability, conveying-group detection (R8), a decorator for operator views that follows the "Order of checks" in `contracts/rest-api.md`, and the single lookup helper that filters by realm. Add the contract's error codes and exception classes to `zerver/lib/exceptions.py`. Unavailable and unpermitted must give identical responses, as must missing and foreign records (depends on T013)
- [ ] T016 [P] Create `zerver/tests/test_compliance_entitlement.py`, covering each of the five rules in R2, plus: soft-deactivated custodians compared with `add_missing_messages`, readable messages compared with `bulk_access_messages`, protected and shared channel history, a change in history visibility, leaving and rejoining, a deleted custodian, archived messages, missing subscription history (active and inactive), and the exclusion of public channel messages the custodian never received or subscribed to
- [ ] T017 Create `zerver/lib/compliance/entitlement.py` implementing R2 for live and archived messages, in batches built with `psycopg2.sql` and with no per-message or per-custodian queries. For a batch of messages it returns which custodians are entitled and why (sent, received, conversation, channel history), and separately the custodians with unusable subscription history (depends on T013)

**Checkpoint**: The schema is in place, and nothing is reachable by users except an owner-only setting that has no effect.

---

## Phase 3: User Story 1 - Delegate compliance work without granting administration (Priority: P1) 🎯 MVP

**Goal**: Owners, and only owners, decide who can act as a compliance operator, and the role grants nothing else.

**Independent Test**: Grant the permission to an ordinary member. As that member, an ungranted administrator and an ungranted owner, call the hold list endpoint and a sample of administrative endpoints (quickstart section 1).

### Tests for User Story 1

- [ ] T018 [US1] Create `zerver/tests/test_compliance_permission.py` with a reusable check that every compliance route is refused for a member, administrator, ungranted owner, guest, bot, deactivated operator and operator in another organization, and for everyone when the feature is unavailable. Drive it from the URL configuration, so that a compliance route added later is covered or fails the test. Routes that the contract opens to others (the secret download link, and the token list for owners) need an explicit exception when they are added. Also assert that an operator gains no administrative ability or extra message access
- [ ] T019 [US1] In `zerver/tests/test_compliance_permission.py`, test every row of the "Closing indirect routes" table in R8, through both the views and the shared actions, including self-service join and leave, nested groups, an invitation accepted after its group became conveying, and the SCIM, SAML and LDAP sync paths. Assert that each change to who holds the permission is audited, and that a failed audit write prevents it (depends on T018)

### Implementation for User Story 1

- [ ] T020 [US1] In `zerver/views/realm.py` and `zerver/actions/realm_settings.py`, refuse values for `can_manage_compliance_group` that contain, directly or nested, a role group other than Nobody or Owners. Write a compliance audit entry in the same transaction as `do_change_realm_permission_group_setting`, in addition to the usual `RealmAuditLog` entry
- [ ] T021 [US1] Enforce the owner-only rule in the shared actions named in R8 in `zerver/actions/user_groups.py`, with `acting_user=None` skipping conveying groups and logging a warning. Audit each resulting change, including deactivating a conveying group. Check first in `zerver/views/user_groups.py` for a clear error. Make sure `add_subgroups_to_user_group` cannot nest a disallowed role group in a conveying group (depends on T020)
- [ ] T022 [US1] Make group sync in `zerver/lib/scim.py` and `zproject/backends.py` continue with the remaining groups when a conveying group is skipped. Extend `zerver/tests/test_scim.py` and `zerver/tests/test_auth_backends.py` (depends on T021)
- [ ] T023 [P] [US1] Refuse invitations into conveying groups unless created by an owner, in `zerver/views/invite.py` and `zerver/actions/invites.py`. Check again on acceptance in `process_new_human_user` in `zerver/actions/create_user.py`, where a group that has since become conveying is skipped without failing the signup
- [ ] T024 [US1] In `do_reactivate_user` (`zerver/actions/create_user.py`) and `do_change_user_role` (`zerver/actions/users.py`), require an owner when the change would make the user a holder (R8, extended by D6), with matching errors in `zerver/views/users.py`. Record in the compliance trail when deactivation, a role change or user deletion removes a holder (depends on T023)
- [ ] T025 [US1] Create `zerver/views/compliance.py` with `GET /compliance/holds`, including its filters and pagination, as the first guarded endpoint. Add its route to `zproject/urls.py` and document the endpoints
- [ ] T026 [US1] Add `realm_compliance_export_available` to `zerver/lib/events.py`, and document it for `POST /register` in `zerver/openapi/zulip.yaml`, with coverage in `zerver/tests/test_home.py` and `zerver/tests/test_events.py`. It must depend only on availability, never on whether holds, exports or operators exist
- [ ] T027 [US1] Add the setting to the organization permissions page, shown only when the feature is available and editable only by owners, following `can_manage_billing_group`: `web/src/group_permission_settings.ts`, `web/src/settings_components.ts`, `web/src/settings_config.ts`, `web/src/settings_org.ts`, `web/src/state_data.ts`, `web/src/server_events_dispatch.js` and `web/templates/settings/organization_settings_admin.hbs` (depends on T026)
- [ ] T028 [US1] Update `web/tests/dispatch.test.cjs`, `web/tests/settings_org.test.cjs`, `web/tests/lib/example_realm.cjs` and `web/tests/lib/example_settings.cjs`. Check the setting with the `visual-test` skill as an owner and as an administrator, in light and dark themes and at narrow width (depends on T027)

**Checkpoint**: The access boundary is complete. No compliance content is exposed yet.

---

## Phase 4: User Story 2 - Preserve custodians' content under legal hold (Priority: P1)

**Goal**: While a hold is effective, nothing in the product permanently destroys custodian content, and nobody but operators can tell.

**Independent Test**: Place a hold, exercise every path in the R1 table, run both cleanup commands with the clock moved forward, and check that the originals remain in the archive or preserved tables while users see ordinary deletion (quickstart section 2; database state stands in for the export until User Story 3).

### Tests for User Story 2

- [ ] T029 [US2] Create `zerver/tests/test_compliance_holds.py` covering every path in the R1 table for held and unheld content; content predating the hold, already archived, or sent by someone else to the custodian; overlapping holds; release followed by the standard recovery period; preservation continuing with the feature disabled or no operators left; and the hold endpoints, including invalid custodians, a repeated `client_request_id`, custodians who are operators, and release refused to a named custodian
- [ ] T030 [US2] In the same file, `zerver/tests/test_compliance_holds.py`, add a `ZulipTransactionTestCase` for a hold placed while a cleanup is running and the reverse, and for a lock timeout that creates nothing (R5, FR-012) (depends on T029)
- [ ] T031 [US2] In `zerver/tests/test_compliance_holds.py`, test non-disclosure (FR-015): events, API responses, upload lists and storage quota are the same with and without a hold; and ordinary organization exports, the custodian's own export and `RealmAuditLog` contain no trace of one (depends on T030)
- [ ] T032 [US2] In `zerver/tests/test_compliance_holds.py`, add the explicit list of functions that permanently destroy content (Design Rule 1). The test must fail when code in `zerver/` outside the list deletes messages, archive transactions, reactions, attachments or `UserMessage` rows (depends on T031)

### Implementation for User Story 2

- [ ] T033 [US2] Create `zerver/lib/compliance/holds.py` with the effective-hold query, the shared and exclusive per-organization advisory locks (R5), and helpers that write each kind of preserved evidence. Acquire the lock in its own statement **before** the statement that checks for holds: a combined statement uses a snapshot taken before the lock was granted and could miss a new hold. Without effective holds, the only further cost is that one indexed check
- [ ] T034 [US2] Create `zerver/actions/compliance.py` with the actions to create and release a hold, validating per data-model.md `LegalHold.matter_id` and `LegalHoldCustodian.custodian`, using the exclusive lock with a 10-second `lock_timeout`, writing the audit entry in the same transaction, and applying D1 to repeated requests (depends on T033)
- [ ] T035 [US2] Make `clean_archived_data` in `zerver/lib/retention.py` move held rows to a new transaction that sets `legal_hold_evaluated_at`, skip evaluated transactions, and evaluate them again only as described in R3. Process each organization in its own transactions, and leave `protect_from_deletion` behavior unchanged. Remove preserved evidence, and its files, once no effective hold covers it (depends on T033)
- [ ] T036 [US2] Preserve held files (R4) in `remove_attachment` in `zerver/lib/attachments.py`, and in `do_delete_old_unclaimed_attachments` in `zerver/actions/uploads.py`, for both `Attachment` and `ArchivedAttachment` rows. Make `--clean-up-storage` in `zerver/management/commands/delete_old_unclaimed_attachments.py` keep files that have a `PreservedAttachment` row (depends on T033)
- [ ] T037 [P] [US2] Copy reactions on held content to `PreservedReaction` in `do_remove_reaction` in `zerver/actions/reactions.py` (depends on T033)
- [ ] T038 [P] [US2] In `do_delete_user_core` in `zerver/actions/users.py`, before any row is overwritten or deleted, write `PreservedUserIdentity` for a deleted custodian or sender of held content (data-model.md defines what is kept for each), and `PreservedMessageAccess` for messages whose only evidence of access is about to be removed (depends on T033)
- [ ] T039 [P] [US2] Write `PreservedMessageAccess` before `UserMessage` rows are deleted for users losing access in `zerver/actions/message_edit.py`, and before `merge_streams` changes recipients in `zerver/actions/streams.py` (depends on T033)
- [ ] T040 [P] [US2] Raise `RealmHasLegalHoldsError` at the start of `do_scrub_realm` and `do_delete_realm` in `zerver/actions/realm_settings.py`, before billing changes or any deletion, and make `clean_deactivated_realm_data` log it and continue (R6). Show only the contract's message in `zerver/management/commands/scrub_realm.py`, `zerver/management/commands/delete_realm.py` and `corporate/views/support.py`, with a test in `corporate/tests/test_support_views.py` (depends on T033)
- [ ] T041 [US2] Add `POST /compliance/holds`, `GET /compliance/holds/{hold_id}` and `POST /compliance/holds/{hold_id}/release` to `zerver/views/compliance.py` and `zproject/urls.py`, following `contracts/rest-api.md`, and document the endpoints (depends on T034)
- [ ] T042 [US2] Measure hold creation for 1,000 custodians, and the added queries at each destruction point without holds, against the Performance Goals in plan.md. Pin the query counts in `zerver/tests/test_compliance_holds.py`, and record the measurements in the pull request (depends on T035, T036, T037, T038, T039, T041)

**Checkpoint**: Holds preserve everything in R1. From here on, a server with holds must not be downgraded to a release without this phase.

---

## Phase 5: User Story 3 - Produce a complete, scoped export (Priority: P1)

**Goal**: An operator requests a scoped export and gets a complete bundle, free of secrets, with a defensible manifest, which can be imported for review.

**Independent Test**: Seed known content, run an export through the API and worker, read the bundle from test storage, compare it with the expected set, and import it into an empty organization (quickstart sections 3 and 4).

### Tests for User Story 3

- [ ] T043 [US3] Create `zerver/tests/test_compliance_export.py`, with exact message sets for combinations of custodian, date and channel; private channels and direct messages without consent; edits, moves, polls, reactions and attachments; live, archived and held-deleted messages; a message that is both live and archived; boundary dates; empty results; and invalid scopes that list every bad ID
- [ ] T044 [US3] In `zerver/tests/test_compliance_export.py`, test that every field of every exported model is classified; that a search of the bundle finds none of the secrets in FR-023, each seeded with a known value; that third parties carry only the fields allowed by `contracts/bundle-format.md`; and that manifest counts, hashes, limitations and `custodian_bots` are correct (depends on T043)
- [ ] T045 [US3] In `zerver/tests/test_compliance_export.py`, test a deletion during a build, missing and corrupted files, a requester losing access mid-build, cancellation, a stalled job restarted once and then failed, running and queued limits, repeated requests with the same and different parameters, no plaintext left after success or failure, and tampered or reordered encrypted chunks (depends on T044)
- [ ] T046 [P] [US3] Create `zerver/tests/test_compliance_import.py`: round trip of authors, times, reactions, edits, polls and attachments; direct messages as private channels; deletion notices with unmodified raw text; only the reviewer can log in; no email, notification, welcome message or push registration; and refusal without `--reviewer-email`

### Implementation for User Story 3

- [ ] T047 [US3] Create `zerver/lib/compliance/export.py` with `COMPLIANCE_EXPORT_FIELDS`, classifying every field of each exported model as included or withheld (R11, FR-022, FR-023), and the row serializer that omits anything unlisted
- [ ] T048 [US3] In `zerver/lib/compliance/export.py`, add the reader: resolve the scope with its defaults, select messages only through `entitlement.py`, and stream rows in batches of 1,000 IDs within one `REPEATABLE READ` transaction. Write the files defined in `contracts/bundle-format.md`, including those under `compliance/`, using preserved evidence where the original is gone (depends on T047)
- [ ] T049 [US3] In `zerver/lib/compliance/export.py`, copy each attachment and emoji by its known path after the snapshot ends, recording an exception for each failure with a reason from `contracts/bundle-format.md`. Add the per-file fetch for both backends in `zerver/lib/upload/base.py`, `zerver/lib/upload/local.py` and `zerver/lib/upload/s3.py` (depends on T048)
- [ ] T050 [US3] In `zerver/lib/compliance/export.py`, write the manifest and split the archive into parts, following `contracts/bundle-format.md`. Work under `COMPLIANCE_EXPORT_TMPFILE_DIRECTORY`, and remove all working files on success, failure and cancellation (depends on T049)
- [ ] T051 [P] [US3] Create `zerver/lib/compliance/crypto.py` with `MultiFernet` encryption using `compliance_encryption_keys` (R14) and chunked AES-256-GCM for bundles (R13). Bind each chunk to its bundle, part, position and end-of-part marker, so that truncation or reordering is detected
- [ ] T052 [US3] Create `zerver/lib/compliance/storage.py` to store, open and delete `ComplianceBundlePart` files under random paths: encrypted by Zulip in a `compliance` directory for the local backend; in `S3_EXPORT_BUCKET` with server-side encryption requested and confirmed for S3, never falling back to the avatar bucket (R13). Test the S3 path with moto in `zerver/tests/test_compliance_export.py` (depends on T051)
- [ ] T053 [US3] Add job creation, claiming, completion and failure to `zerver/actions/compliance.py`: the Pydantic model for data-model.md `ComplianceExportJob.scope`, the idempotency rules for `ComplianceExportJob.client_request_id`, per-organization limits, refusal when a system check would fail, and an audit entry for every state change
- [ ] T054 [US3] Create `zerver/worker/compliance_exports.py` with the claiming, heartbeat and restart rules in R12. Between batches, and again before completing, check cancellation, availability and the requester's access. Store exceptions (D3), failing with fixed codes and no raw exception text in logs. Register the queue in `scripts/lib/check_rabbitmq_queue.py`, and cover it in `zerver/tests/test_queue_worker.py` (depends on T050, T052, T053)
- [ ] T055 [US3] Create `zerver/management/commands/process_compliance_tasks.py`, which detects stalled jobs and is safe to run repeatedly and concurrently (depends on T054)
- [ ] T056 [US3] Add the `compliance_exports` queue to `puppet/zulip/manifests/app_frontend_base.pp`, and a five-minute `process_compliance_tasks` cron job to `puppet/zulip/manifests/app_frontend_once.pp`, both only when `compliance_export_workers` is true (depends on T055)
- [ ] T057 [US3] Add `POST /compliance/exports` and `GET /compliance/exports/{job_id}` to `zerver/views/compliance.py` and `zproject/urls.py`, following `contracts/rest-api.md` and D3. Omit `destination_ids` until User Story 6. Document the endpoints (depends on T053)
- [ ] T058 [US3] Add review mode to `zerver/management/commands/import.py` and `zerver/lib/import_realm.py` (R18): detect the manifest, verify its file hashes, require `--reviewer-email`, import everyone else deactivated with an unusable password and a new API key, and suppress all notifications and onboarding (depends on T050)
- [ ] T059 [US3] In `zerver/lib/import_realm.py`, convert direct message conversations to private channels in review mode, subscribe the reviewer to every channel, and add deletion notices to rendered content only (R18) (depends on T058)

**Checkpoint**: Exports are complete and verifiable. Do not enable the feature for any organization until User Story 5 adds expiry.

---

## Phase 6: User Story 4 - Audit every compliance action (Priority: P1)

**Goal**: Operators can retrieve, filter and export a complete, readable audit trail that includes refusals.

**Independent Test**: Perform each action available so far, including refused attempts, and reconcile them one to one with the retrieved trail (quickstart section 7).

### Tests for User Story 4

- [ ] T060 [US4] In `zerver/tests/test_compliance_audit.py`, add: a reconciliation test listing every value of `ComplianceAuditLog.action`, which fails for a value no test produces; a forced audit failure for each action, asserting that nothing changed; every filter; first refusals and hourly summaries; refusals surviving a rolled-back request; retrieval auditing itself; and the exported file's contents and hashes. Later stories extend the reconciliation list

### Implementation for User Story 4

- [ ] T061 [US4] Add `ComplianceAccessSummary` writing to `zerver/lib/compliance/audit.py`, as an upsert safe under concurrency, implementing data-model.md `ComplianceAccessSummary.hour` and `ComplianceAccessSummary.source_addresses`. Record refusals from the view decorator in `zerver/lib/compliance/access.py`, outside the refused request's transaction (R10, FR-052). Do not record refusals while the feature is unavailable to the organization
- [ ] T062 [US4] Add `GET /compliance/audit_log`, with all filters in `contracts/rest-api.md` and labelled summaries, to `zerver/views/compliance.py` and `zproject/urls.py`, and document the endpoints (depends on T061)
- [ ] T063 [US4] Add `POST /compliance/audit_log/export` to `zerver/views/compliance.py` and `zproject/urls.py`, and build `audit_trail` jobs as JSON Lines and CSV with a manifest in `zerver/lib/compliance/export.py` (R19). Neutralize spreadsheet formulas in the CSV, and refuse destinations for this kind. Document the endpoints (depends on T062, T054)

**Checkpoint**: All P1 stories work. Holds, exports and their trail are defensible.

---

## Phase 7: User Story 5 - Manage and download exports (Priority: P2)

**Goal**: Operators list, download and delete exports, and bundles expire by themselves.

**Independent Test**: Follow one export from request through download, deletion and expiry, and try to reach it from another organization and an unprivileged account (quickstart section 3, steps 5 and 6).

### Tests for User Story 5

- [ ] T064 [US5] Create `zerver/tests/test_compliance_downloads.py`, covering list filters and pagination; identical responses for foreign and nonexistent jobs on every operation; links that stop working after 15 minutes, on deletion, on expiry, and when the operator loses the role; cancellation of queued and running jobs; both storage backends; response headers; deletion leaving held content and audit entries intact; and expiry with the feature disabled

### Implementation for User Story 5

- [ ] T065 [US5] Add download grants to `zerver/lib/compliance/storage.py`, implementing data-model.md `ComplianceDownloadGrant.token_hash`, `ComplianceDownloadGrant.issued_to` and `ComplianceDownloadGrant.expires_at`. Repeat every check on each use, and never log the secret
- [ ] T066 [US5] Add `POST /compliance/exports/{job_id}/download`, and `GET /compliance/download/{secret}` outside `/api/v1`, to `zerver/views/compliance.py` and `zproject/urls.py`: stream the decrypted part for local storage, or redirect to a 60-second URL for S3 (R13), with the statuses and headers in `contracts/rest-api.md`. Keep the secret out of request logs in `zerver/middleware.py`. Audit each link issued and used, and document the endpoints (depends on T065)
- [ ] T067 [US5] Add bundle removal, job deletion, cancellation and expiry to `zerver/actions/compliance.py`, following the states defined for data-model.md `ComplianceExportJob.state`. A bundle stays marked as present until its files are confirmed removed, so failed removals are retried
- [ ] T068 [US5] Add `GET /compliance/exports` and `DELETE /compliance/exports/{job_id}` to `zerver/views/compliance.py` and `zproject/urls.py`, and document the endpoints (depends on T066, T067)
- [ ] T069 [US5] Expire bundles and purge old grants in `zerver/management/commands/process_compliance_tasks.py`, and expire bundles daily in `zerver/management/commands/archive_messages.py` even when the feature or its workers are disabled (R12, FR-031) (depends on T067)

**Checkpoint**: The first version that can be enabled for an organization: permission, holds, exports, downloads, expiry and audit.

---

## Phase 8: User Story 6 - Deliver exports to the customer's own systems (Priority: P2)

**Goal**: Completed exports reach approved webhooks and S3-compatible stores, safely and with retries.

**Independent Test**: Deliver to a test store and webhook receiver, including failing, slow, redirecting and internal-network destinations (quickstart section 5).

### Tests for User Story 6

- [ ] T070 [US6] Create `zerver/tests/test_compliance_delivery.py` with tests of the outgoing session: loopback, private, link-local, metadata, mapped, 6to4 and NAT64 addresses; hosts with mixed public and private answers; an answer that changes between check and connection; redirects; URL credentials; `.netrc` and proxy variables; certificate failure; and an approved destination used by the wrong organization, host, port or address. Assert that no connection is attempted
- [ ] T071 [US6] In `zerver/tests/test_compliance_delivery.py`, add tests of webhook signatures and body contents; S3 single and multipart uploads, manifest last, both integrity methods and the unverified failure; the retry schedule; final failure and manual retry; a bundle deleted or expired during delivery; access lost before delivery; destination management; and credentials absent from responses, logs, errors and audit entries (depends on T070)

### Implementation for User Story 6

- [ ] T072 [US6] Create `zerver/lib/compliance/outgoing.py` with `ComplianceDeliverySession`, implementing R15 and the approved-destination matching in `contracts/server-administration.md`, for direct and proxied connections, and mapping every error to a code in `contracts/delivery.md`
- [ ] T073 [US6] Create `zerver/lib/compliance/delivery.py` with signed webhook delivery as in `contracts/delivery.md`, using `delivery_uuid` (D2) as `delivery_id` (depends on T072)
- [ ] T074 [US6] Add S3 delivery to `zerver/lib/compliance/delivery.py` (R16): botocore signing only, explicit credentials, multipart upload with abort on failure or cancellation, `defusedxml` parsing, and integrity confirmation of each object before success (depends on T073)
- [ ] T075 [US6] Add actions to `zerver/actions/compliance.py` to create, replace, remove and test destinations, and to queue, retry and cancel deliveries, implementing data-model.md `ComplianceDestination.name`, `ComplianceDestination.config`, `ComplianceDestination.encrypted_credentials` and `ComplianceDelivery.state`. Check addresses when saving, and require new credentials whenever the URL, endpoint or bucket changes (depends on T072)
- [ ] T076 [US6] Create `zerver/worker/compliance_deliveries.py`: check access and availability before each attempt, write "started" and outcome audit entries, apply the retry schedule for data-model.md `ComplianceDelivery.retry_until`, and handle failed jobs as in D5. Queue deliveries when `zerver/worker/compliance_exports.py` finishes a job, and register the queue in `scripts/lib/check_rabbitmq_queue.py` and `puppet/zulip/manifests/app_frontend_base.pp` (depends on T074, T075)
- [ ] T077 [US6] Make bundle removal in `zerver/actions/compliance.py` cancel pending deliveries and wait for the current one to stop before deleting files, recording the actual outcome. Requeue due and abandoned deliveries in `zerver/management/commands/process_compliance_tasks.py` (depends on T076)
- [ ] T078 [US6] Create `zerver/lib/compliance/notifications.py` to send operators the Notification Bot message for a final delivery failure, containing only the job ID and state (R20), and call it from `zerver/worker/compliance_deliveries.py` (depends on T076)
- [ ] T079 [US6] Add the five destination endpoints, `POST /compliance/exports/{job_id}/deliveries`, and `destination_ids` on export creation to `zerver/views/compliance.py` and `zproject/urls.py`, and document the endpoints. Add the new actions to the reconciliation list in `zerver/tests/test_compliance_audit.py` (depends on T075)

**Checkpoint**: Exports are delivered without manual handling. Downloads work as before.

---

## Phase 9: User Story 7 - Automate with a scoped token (Priority: P3)

**Goal**: External systems request and collect exports with a revocable credential that works for nothing else.

**Independent Test**: Use a token for each permitted operation, then confirm it is refused on every other route and after revocation (quickstart section 6, steps 1 and 2).

### Tests for User Story 7

- [ ] T080 [US7] Create `zerver/tests/test_compliance_tokens.py`: iterate over the whole URL configuration and assert that a token is refused by every route and method without the flag; every permitted operation without a session; the same 401 for invalid, expired and revoked tokens; the creator losing the role, being deactivated or being deleted; a running job when its token is revoked compared with when it expires; a token used on another organization's host; audit trail jobs hidden (D4); rate limits; polling summaries; and the owner's view of tokens

### Implementation for User Story 7

- [ ] T081 [US7] Add token creation and revocation to `zerver/actions/compliance.py`, implementing data-model.md `ComplianceToken.token_hash`, `ComplianceToken.token_hint`, `ComplianceToken.expires_at` and `ComplianceToken.revoked_at`. Return the secret only from creation, and revoke the token's unused download grants with it
- [ ] T082 [P] [US7] Add the `compliance_api_by_token` and `compliance_token_auth_by_ip` domains to `zerver/lib/rate_limiter.py` and `zproject/default_settings.py` (R9)
- [ ] T083 [US7] Add bearer authentication in `zerver/decorator.py`, and the `allow_compliance_token` and `audit_compliance_token_refusal` flags in `zerver/lib/rest.py`, following R9 and the token rows of the error table in `contracts/rest-api.md`. Check the creator's permission on every request, and update data-model.md `ComplianceToken.last_used_at` no more often than it specifies. Keep tokens out of logs (depends on T081, T082)
- [ ] T084 [US7] Flag the routes in `zproject/urls.py` according to the *Token* column in `contracts/rest-api.md`. In `zerver/views/compliance.py`, record the token on jobs, download grants and audit entries, hide audit trail jobs from tokens (D4), and count successful reads in `ComplianceAccessSummary`. Update the authentication notes in `zerver/openapi/zulip.yaml` (depends on T083)
- [ ] T085 [US7] Add the three token endpoints to `zerver/views/compliance.py` and `zproject/urls.py`, with `GET` also open to owners who are not operators, and document the endpoints. Add the new actions to the reconciliation list in `zerver/tests/test_compliance_audit.py` (depends on T081)

**Checkpoint**: The core API works from an external system without an interactive session.

---

## Phase 10: User Story 8 - Schedule recurring exports for an open matter (Priority: P3)

**Goal**: Incremental exports run on schedule, without gaps, and survive a change of operator.

**Independent Test**: Run several intervals with new, edited, deleted and late-arriving content, including a failed run, and compare the combined bundles with one full export (quickstart section 6, steps 3 and 4).

### Tests for User Story 8

- [ ] T086 [US8] Create `zerver/tests/test_compliance_schedules.py`: combined runs equal one full export across each kind of change in R17; a failed run widening the next window; exceptions retried; a transaction that commits late (in a `ZulipTransactionTestCase`); `full_run_required`; monthly intervals at the end of a month; never two unfinished runs; pause, resume and cancel; and an owner losing access, then takeover

### Implementation for User Story 8

- [ ] T087 [US8] Add change-window selection to `zerver/lib/compliance/export.py`, implementing R17 and data-model.md `ComplianceExportSchedule.reaction_watermark` and `ComplianceExportSchedule.submessage_watermark`, and state the limitation on removed reactions in the manifest
- [ ] T088 [P] [US8] Set data-model.md `ComplianceExportSchedule.full_run_required` in `merge_streams` in `zerver/actions/streams.py`, and wherever `zerver/lib/retention.py` restores messages
- [ ] T089 [US8] Add schedule creation, pause, resume, cancellation and takeover to `zerver/actions/compliance.py`, implementing data-model.md `ComplianceExportSchedule.state`, `ComplianceExportSchedule.interval` and `ComplianceExportSchedule.owner`, plus D1. Refuse to remove a destination that an active schedule uses
- [ ] T090 [US8] Start due runs in `zerver/management/commands/process_compliance_tasks.py`, at least five minutes after the due time. Advance data-model.md `ComplianceExportSchedule.covered_through`, the watermarks and `retry_message_ids` only when `zerver/worker/compliance_exports.py` completes the run successfully. Run every job as the schedule's owner, attributed to the schedule (depends on T087, T089)
- [ ] T091 [US8] When the owner has lost access, pause the schedule instead of running it, audit the pause, and notify the remaining operators through `zerver/lib/compliance/notifications.py` with only the schedule ID and state (R20) (depends on T090)
- [ ] T092 [US8] Add the four schedule endpoints to `zerver/views/compliance.py` and `zproject/urls.py`, and document the endpoints. Add the new actions to the reconciliation list in `zerver/tests/test_compliance_audit.py` (depends on T089)

**Checkpoint**: All user stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, wording and release checks that span the stories.

- [ ] T093 [P] Read `docs/documentation/helpcenter.md`, then write `starlight_help/src/content/docs/compliance-exports.mdx` for operators, covering every operator task, what bundles leave out, content deleted before a hold, and safe handling of bundles (FR-059), and add it to the sidebar in `starlight_help/astro.config.mjs`
- [ ] T094 [P] Update `starlight_help/src/content/docs/export-your-organization.mdx`, `starlight_help/src/content/docs/message-retention-policy.mdx`, `starlight_help/src/content/docs/gdpr-compliance.mdx`, `starlight_help/src/content/docs/delete-a-message.mdx` and `starlight_help/src/content/docs/manage-permissions.mdx` to be accurate about compliance exports and preservation (FR-058), without suggesting how to find out whether someone is a custodian
- [ ] T095 [P] Write `docs/production/compliance-exports.md` and add it to `docs/production/index.md`, covering everything in `contracts/server-administration.md`: setup, approving on-premises destinations, backing up and rotating encryption keys, disk space, review imports, preserved data growth, and the downgrade warning with its `protect_from_deletion` steps (plan.md, Rollback). Document `compliance_export_workers` in `docs/production/system-configuration.md`
- [ ] T096 [P] Make the private data export setting's text in `web/src/settings_config.ts` and `web/templates/settings/privacy_settings.hbs` accurate where `realm_compliance_export_available` is true. The wording must be the same for every member (FR-058). Update the web tests in `web/tests/`, and check it with the `visual-test` skill
- [ ] T097 [P] Create `zerver/tests/test_compliance_security.py` with a cross-story test that runs a hold, export, delivery, token request and schedule with known secrets, including forced exceptions in both workers, and asserts that none appears in logs, error reports, audit entries, bundles or ordinary exports (SC-003)
- [ ] T098 Run every scenario in `specs/001-compliance-export-ediscovery/quickstart.md` in a development environment, including all test commands in its "Automated tests" section plus the test files these tasks add, and fix whatever fails
- [ ] T099 Run `./tools/lint` and `./tools/test-backend --coverage` for all changed modules, confirm full coverage of `zerver/lib/compliance/`, `zerver/actions/compliance.py` and `zerver/views/compliance.py`, and work through the checklist in `.claude/skills/self-review/SKILL.md` (depends on T098)
- [ ] T100 Carry out the "Production-only checks" in `specs/001-compliance-export-ediscovery/quickstart.md` on a staging server, and record the results in `specs/001-compliance-export-ediscovery/research.md` under R13. This needs a person with access to such a server; if none is available, leave it unchecked and say so (depends on T099)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup (1) -> Foundational (2) -> US1 (3)
US1 -> US2 (4)
US1 -> US3 (5) -> US4 (6) and US5 (7)
US5 -> US6 (8) -> US8 (10)
US4 and US5 -> US7 (9)
All stories -> Polish (11)
```

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | Creates the first guarded view and the route test |
| US2 (P1) | US1, T001, T002 | Extends the view module. Preservation relies on both setup fixes |
| US3 (P1) | US1 | Can be built alongside US2, but its tests of content deleted under hold need US2 |
| US4 (P1) | US1; US3 for T063 only | Audit trail exports use the export worker |
| US5 (P2) | US3 | Downloads the bundles US3 creates |
| US6 (P2) | US3 and US5 | Bundle removal must cancel deliveries |
| US7 (P3) | US3, US4 (summaries), US5 (downloads) | Tokens call those endpoints |
| US8 (P3) | US3 and US6 | Schedules require a destination and operator notifications |

The stories are testable on their own, but not independent of one another, because each builds on the export pipeline.

`zerver/views/compliance.py`, `zerver/actions/compliance.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml` are shared by most stories. People working in parallel should expect small merge conflicts there.

### Requirement coverage

| Requirements | Tasks |
|---|---|
| FR-001 to FR-007, FR-057 | T006, T015, T018-T028 |
| FR-008 to FR-017 | T017, T029-T042 |
| FR-018 to FR-028 | T016, T017, T043-T059 |
| FR-029 to FR-032 | T051, T052, T057, T064-T069 |
| FR-033 to FR-040 | T070-T079 |
| FR-041, FR-042 | T086-T092 |
| FR-043 to FR-049 | T080-T085 |
| FR-050 to FR-055 | T012, T014, T060-T063 |
| FR-056 | Every task that adds endpoints; idempotency in T034, T053, T089 |
| FR-058, FR-059 | T093-T096 |

### Within each story

- Tests first, and seen to fail; then library code, actions, workers, and views with their documentation.
- A task without a stated dependency still follows the phases its story needs.

### Review gates

The plan asks maintainers to review these before they are merged. Prepare them as separate pull requests:

1. Hold guards: T033, T035, T036, T038
2. Outgoing connections: T072, T074
3. Token authentication: T083, T084

The decisions listed under "Needs confirmation before release" in research.md, and D1-D7 above, need confirmation before release but do not block implementation.

---

## Parallel Opportunities

- **Setup**: T001 and T002
- **Foundational**: T004 alongside the settings and model work; then, once T013 is done, T014, T015 and T016 with T017
- **Across stories**: US2 and US3 after US1; US5 and the first part of US4 after US3; US6 after US5, and US7 after US4 and US5
- **Polish**: the documentation, wording and security test tasks

### Parallel example: User Story 1

```bash
# After the tests, different files:
Task: "T020: refuse unsafe setting values in zerver/views/realm.py"
Task: "T023: refuse invitations in zerver/views/invite.py"
Task: "T025: add GET /compliance/holds in zerver/views/compliance.py"
Task: "T026: add the register field in zerver/lib/events.py"
```

### Parallel example: User Story 2

```bash
# After T033 (holds.py):
Task: "T037: preserve reactions in zerver/actions/reactions.py"
Task: "T038: preserve identity in zerver/actions/users.py"
Task: "T039: preserve access in zerver/actions/message_edit.py and streams.py"
Task: "T040: block deletion in zerver/actions/realm_settings.py"
```

### Parallel example: User Story 3

```bash
Task: "T046: write zerver/tests/test_compliance_import.py"
Task: "T051: create zerver/lib/compliance/crypto.py"
Task: "T047: create zerver/lib/compliance/export.py"
```

### Parallel example: User Stories 4 to 8

```bash
# US4: mostly sequential; T061 and T062 can proceed alongside US5
# US5:
Task: "T065: download grants in zerver/lib/compliance/storage.py"
Task: "T067: bundle removal in zerver/actions/compliance.py"
# US6, after T072:
Task: "T073: webhook delivery in zerver/lib/compliance/delivery.py"
Task: "T075: destination actions in zerver/actions/compliance.py"
# US7:
Task: "T081: token actions in zerver/actions/compliance.py"
Task: "T082: rate limits in zerver/lib/rate_limiter.py"
# US8:
Task: "T087: change windows in zerver/lib/compliance/export.py"
Task: "T088: full_run_required in zerver/actions/streams.py"
Task: "T089: schedule actions in zerver/actions/compliance.py"
```

---

## Implementation Strategy

### MVP

User Story 1 is the smallest increment that can be tested alone, but it gives operators nothing to do. Plan releases around these points instead:

1. **First protective release**: Setup, Foundational, US1 and US2. Holds preserve content before exports exist, which matters most because lost content cannot be recovered.
2. **First usable release**: add US3, US4 and US5. This is the earliest point at which to enable the feature for a design partner, because bundles do not expire before US5.

### Incremental delivery

3. Add US6 for delivery to review platforms.
4. Add US7, then US8, for automation and ongoing matters.
5. Finish Polish before general availability. Write each story's administrator warnings, especially the downgrade warning after US2, before that story is released.

The feature stays off by default throughout. Stop at each checkpoint and run the story's independent test before continuing.

### Rollback

Turning off `COMPLIANCE_EXPORT_ENABLED` stops exports and keeps holds. Once any hold exists, never deploy a release without US2 (plan.md, Rollback).
