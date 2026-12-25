# Tasks: Compliance Export & eDiscovery

**Input**: Design documents from `specs/001-compliance-ediscovery-export/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/compliance-api.md, quickstart.md

**Tests**: Included. `plan.md` names the test modules and `quickstart.md` gives the test commands, and `AGENTS.md` requires tests in the same commit as each server change. Write each story's tests in the same commit as its implementation.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Story priorities come from `spec.md`: US1–US4 are P1, US5 is P2, US6 is P3.

**Citation convention**: A task that implements a constrained field cites it as `data-model.md` `Entity.field`. Each constrained field is cited in at least one implementing task.

**Commit discipline**: `plan.md` "Commit Plan" orders the work. Phase 2 contains the prep and schema commits. Each later phase is one or more commits, each passing `./tools/lint` and its tests on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US6, present only in user story phases
- Migration files are named `NNNN_...` in the plan; the number is assigned when the migration is generated.

## Path Conventions

Zulip is a single Django project. Paths are relative to the repository root.

---

## Phase 1: Setup (Shared Infrastructure and Spikes)

**Purpose**: Server settings, and the spikes that `research.md` hands to tasks. Spike results are written back into `research.md` before the dependent tasks start.

- [ ] T001 Add `COMPLIANCE_EXPORT_ENABLED = False`, `COMPLIANCE_BUNDLE_EXPIRY_DAYS = 30`, `COMPLIANCE_DOWNLOAD_LINK_TTL_SECONDS = 900`, `COMPLIANCE_DELIVERY_MAX_ATTEMPTS`, `COMPLIANCE_DELIVERY_BACKOFF_BASE_SECONDS`, and `COMPLIANCE_ALLOW_PRIVATE_DESTINATIONS = False` in `zproject/default_settings.py` (FR-006, FR-029, FR-031, FR-037; research R6, R9)
- [ ] T002 [P] Spike S-1: confirm that edit history (`MessageEditHistory`) and reactions for edited messages are exported by the per-message serializers in `zerver/lib/export.py`. Record the result in `specs/001-compliance-ediscovery-export/research.md` under S-1 (research "Open items")
- [ ] T003 [P] Spike S-2: measure export throughput on a large fixture with the helpers from `zerver/lib/export.py`. Record the measured number in `specs/001-compliance-ediscovery-export/research.md` under S-2. Do not commit a throughput target before this result exists (plan "Performance Goals")
- [ ] T004 [P] Spike S-3: confirm that a per-user export loads through `zerver/lib/import_realm.py` into a clean realm, and note any gaps. Record the result in `specs/001-compliance-ediscovery-export/research.md` under S-3
- [ ] T005 [P] Spike S-4: confirm that a compliance token prefix does not collide with `API_KEY_LENGTH` in `zerver/models/users.py`, and that `authenticated_rest_api_view` in `zerver/decorator.py` can tag endpoints by scope. Record the result in `specs/001-compliance-ediscovery-export/research.md` under S-4
- [ ] T006 [P] Spike S-5: confirm a boto3 multipart upload over HTTPS to a self-hosted MinIO in the development environment, using a client built from a customer endpoint rather than `get_bucket` in `zerver/lib/upload/s3.py`. Record the result in `specs/001-compliance-ediscovery-export/research.md` under S-5
- [ ] T007 [P] Confirm how a deferred queue event can be re-enqueued after a delay in `zerver/lib/queue.py`, for delivery backoff (FR-037). Record the mechanism in `specs/001-compliance-ediscovery-export/research.md` under R7. If none exists, record that the backoff will be a periodic sweep instead

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared infrastructure that every user story depends on: the audit writer, the operator-group setting and its owner-only validator, the feature-switch guard, the crypto primitives, and the prep commits for export and retention.

**⚠️ CRITICAL**: No user story work begins until this phase is complete.

- [ ] T008 Extract the per-user and per-message helpers that the realm export uses (`get_single_user_config`, `export_messages_single_user`, `export_partial_message_files`, `fetch_reaction_data`, `fetch_attachment_data`) from `zerver/lib/export.py` into callable functions. Make no behavior change. Run `./tools/test-backend zerver.tests.test_export` (plan Commit Plan step 1; research R3)
- [ ] T009 Add the hold-aware query hook and `ArchiveTransaction.protect_from_deletion` plumbing to `zerver/lib/retention.py`, with no holds yet, so the hook is a no-op (plan Commit Plan step 2; research R2)
- [ ] T010 Add the `ComplianceAuditRecord` model to `zerver/models/compliance.py`. It has no foreign keys to users, realms, or jobs. `event_type` takes the 16 values in `data-model.md` `ComplianceAuditRecord.event_type`, and `is_routine` is set as in `data-model.md` `ComplianceAuditRecord.is_routine` (FR-041, FR-045; research R5)
- [ ] T011 Create migration `zerver/migrations/NNNN_compliance_audit_record.py` for the `ComplianceAuditRecord` table, its indexes `(realm_string_id, event_time)`, `(job_id)`, and `(matter_id)`, and a PostgreSQL trigger that rejects UPDATE and DELETE, per `data-model.md` `ComplianceAuditRecord` Immutability (FR-044). Follow `docs/subsystems/schema-migrations.md`
- [ ] T012 Create `zerver/actions/compliance_audit.py` with `do_record_compliance_audit`, the only writer of `ComplianceAuditRecord`. It accepts no credential or message-content fields. `destination_summary` holds only the kind and endpoint host, per `data-model.md` `ComplianceAuditRecord.destination_summary` (FR-042, FR-043)
- [ ] T013 [P] Create `zerver/tests/test_compliance_audit.py` with the foundational tests: the trigger refuses UPDATE and DELETE, and `do_record_compliance_audit` persists actor, matter, scope, outcome, and time (FR-044)
- [ ] T014 Add `can_manage_compliance_group` to `REALM_PERMISSION_GROUP_SETTINGS` in `zerver/models/realms.py`, with `allow_nobody_group=True`, `allow_everyone_group=False`, and `default_group_name` set to nobody. Default is empty, per `data-model.md` `Realm.can_manage_compliance_group` (FR-001; research R1)
- [ ] T015 Create migration `zerver/migrations/NNNN_compliance_operator_group.py` that adds `Realm.can_manage_compliance_group` and backfills existing realms to the nobody system group, following the two-step pattern in `docs/subsystems/schema-migrations.md` if the column is NOT NULL (research R9 step 2)
- [ ] T016 Add `validate_can_manage_compliance_group` to `zerver/lib/user_groups.py`, modeled on `validate_can_manage_all_groups`, so that only realm owners may change the setting. Ship it in the same commit as T014 (FR-001; research R1 REVIEW)
- [ ] T017 Create `zerver/lib/compliance.py` with `is_compliance_enabled()`, which reads `settings.COMPLIANCE_EXPORT_ENABLED`, and `require_compliance_operator(user_profile)`, which checks the switch and then `UserProfile.has_permission("can_manage_compliance_group")` on every call. It never grants access through `is_realm_owner` or `is_realm_admin` (FR-002–FR-006; contract Authorization; research R1)
- [ ] T018 Add the chunked AES-256-GCM stream encrypt and decrypt functions to `zerver/lib/compliance_crypto.py`. Use fixed-size chunks, nonce derived from a per-bundle random prefix and the chunk index, and the chunk index as associated data, so bundles are never held in memory (FR-030; research R4)
- [ ] T019 Add key wrap and unwrap functions to `zerver/lib/compliance_crypto.py`, using AES-GCM with a KEK loaded as `COMPLIANCE_KEK` through `zproject/config.py`. Store the KEK identifier with each wrapped key, per `data-model.md` `ComplianceBundle.wrapped_data_key` and `ComplianceBundle.kek_id` (research R4)
- [ ] T020 [P] Add known-answer tests in `zerver/tests/test_compliance_crypto.py` for the chunked stream format, key wrap and unwrap, and that the KEK identifier is stored with each wrapped key (research R4 REVIEW)

**Checkpoint**: The audit writer, operator-group setting, owner-only validator, feature-switch guard, and crypto primitives are in place. User stories can start.

---

## Phase 3: User Story 1 - Delegate compliance access without administrator rights (Priority: P1)

**Goal**: A realm owner grants the compliance operator role to a non-administrator member. The operator can use the compliance surfaces but cannot change realm settings, manage users, or manage channels. Owners and administrators not in the group are refused every compliance action.

**Independent Test**: Grant the group to a regular member. Confirm that member can reach the compliance surfaces and is refused every administrative action. Confirm that an owner or administrator outside the group is refused every compliance action. Confirm that revocation and the feature switch both take effect on the next request.

### Tests for User Story 1 ⚠️

- [ ] T021 [P] [US1] Create `zerver/tests/test_compliance_permissions.py` with cases showing: an operator may use compliance surfaces; an operator is refused realm settings changes, user management, and channel management, with nothing changed (FR-003); a realm owner and an administrator outside the group are refused every compliance action (FR-004); revoked membership is refused on the next request (FR-005) (spec US1 AC1–AC4)
- [ ] T022 [P] [US1] Add to `zerver/tests/test_compliance_permissions.py` a case showing that with `COMPLIANCE_EXPORT_ENABLED` off, every compliance endpoint refuses with the same error, the error does not reveal whether the caller is an operator, and no hold, export, destination, or audit record is removed (FR-006; contract Authorization; spec US1 AC5)
- [ ] T023 [P] [US1] Add to `zerver/tests/test_user_groups.py` cases showing that only realm owners can change `can_manage_compliance_group`, and that an administrator cannot add themselves to the group (FR-001; research R1 REVIEW)

### Implementation for User Story 1

- [ ] T024 [US1] Create `zerver/views/compliance.py` with a decorator that calls `require_compliance_operator` from `zerver/lib/compliance.py` for every compliance view, and add the `/json/compliance/` route prefix in `zproject/urls.py` (plan Project Structure; contract Authorization)
- [ ] T025 [US1] Verify in `zerver/actions/user_groups.py` that membership edits to the compliance group use the owner-only check from `validate_can_manage_compliance_group` in `zerver/lib/user_groups.py`. Add the check if the existing path does not already cover it (FR-001; decision recorded below)

**Checkpoint**: The role gate works. Every later story uses `require_compliance_operator`.

---

## Phase 4: User Story 2 - Place and release a legal hold on custodians (Priority: P1)

**Goal**: A compliance operator opens a hold for a matter and names custodians. Messages those custodians sent or received are preserved against user deletion and retention-policy expiry. The custodian cannot see the hold.

**Independent Test**: Place a hold on a test member. Have that member delete a message. Confirm the content is still available to the export builder. Confirm the member's view and API responses contain no sign of the hold.

### Tests for User Story 2 ⚠️

- [ ] T026 [P] [US2] Create `zerver/tests/test_compliance_holds.py` with cases showing: a hold on five custodians records matter, operator, and time (spec US2 AC1); a custodian's deletion preserves content while the custodian's own view is unchanged (FR-008, FR-009); no custodian-reachable endpoint reports holds (FR-010); deleting a custodian's account keeps the hold (FR-014); two holds keep content until both are released (FR-012); a second release is refused; a non-operator is refused place and release (spec US2 AC7)
- [ ] T027 [P] [US2] Add held-message cases to `zerver/tests/test_retention.py`: the `RETENTION_POLICY_BASED` archiving queries exclude held messages; `run_archiving` sets `ArchiveTransaction.protect_from_deletion` for chunks containing held messages; `clean_archived_data` skips protected transactions; releasing one hold unprotects only content no other active hold covers (FR-008, FR-013; research R2)

### Implementation for User Story 2

- [ ] T028 [US2] Add `ComplianceHold` and `ComplianceHoldCustodian` to `zerver/models/compliance.py` per `data-model.md` `ComplianceHold` and `ComplianceHoldCustodian`, with `(hold, custodian_user_id)` unique per `data-model.md` `ComplianceHoldCustodian`
- [ ] T029 [US2] Create migration `zerver/migrations/NNNN_compliance_holds.py` for the hold and custodian tables (research R9 step 3)
- [ ] T030 [US2] Create `zerver/actions/compliance_hold.py` with `do_place_compliance_hold`. It trims and validates `matter_id` as non-empty and at most 128 characters, per `data-model.md` `ComplianceHold.matter_id`. It requires at least one custodian, who must be a realm member, per `data-model.md` Validation rules. It records the acting operator and time, writes a `hold_placed` audit record, and triggers the protection recompute (FR-007; spec US2 AC1)
- [ ] T031 [US2] Add `do_release_compliance_hold` to `zerver/actions/compliance_hold.py`. It sets `ComplianceHold.released_at` and `released_by_*` once only, per `data-model.md` `ComplianceHold.released_at`. It refuses a second release, writes a `hold_released` audit record, and triggers the protection recompute (FR-011, FR-013)
- [ ] T032 [US2] Add a held-content helper to `zerver/lib/retention.py`. A message is held when its sender, or any `UserMessage` recipient, is a custodian with at least one active hold, per `data-model.md` Derived state (research R2 rule)
- [ ] T033 [US2] Implement in `zerver/lib/retention.py` the recompute of `ArchiveTransaction.protect_from_deletion` at hold placement and release. A transaction stays protected while any active hold covers any message in it (FR-012; research R2 step 3)
- [ ] T034 [US2] In `zerver/lib/retention.py`, make `run_archiving` set `protect_from_deletion=True` in the same transaction as the move when the moved chunk contains held messages. This covers user deletion through `do_delete_messages` (FR-008; research R2 step 1)
- [ ] T035 [US2] In `zerver/lib/retention.py`, exclude held messages from the `RETENTION_POLICY_BASED` source queries in `move_expired_messages_to_archive_by_recipient` and its callers, so expired-but-held content is not moved (FR-008; research R2 step 2)
- [ ] T036 [US2] Add `POST /json/compliance/holds`, `GET /json/compliance/holds` (`matter_id?`, `include_released`), and `POST /json/compliance/holds/{hold_id}/release` to `zerver/views/compliance.py` and `zproject/urls.py` (contract Holds)

**Checkpoint**: Holds are placed, released, and enforced against deletion and retention.

---

## Phase 5: User Story 3 - Run a complete, scoped eDiscovery export (Priority: P1)

**Goal**: An operator defines an export by custodians, an optional UTC date range, and an optional channel set. The export builder writes an encrypted bundle with a manifest and fingerprint. It is never reported complete when content in scope was not captured. It runs in a background worker.

**Independent Test**: Seed a custodian with messages in a public channel, a private channel, and a DM, with no consent to private sharing. Export. Confirm all three appear, check the manifest, and load the bundle into a clean organization.

### Tests for User Story 3 ⚠️

- [ ] T037 [P] [US3] Create `zerver/tests/test_compliance_export.py` with cases showing: public, private, and DM content are all included for a custodian who never consented (FR-016, FR-018; spec US3 AC1–AC2); date bounds are inclusive and in UTC, with days just outside excluded (FR-019); a channel set narrows channel messages and keeps DMs, and the manifest states this (FR-017); edits, reactions, and attachments are included (spec US3 AC5); a custodian with no in-scope messages appears with zero (FR-025); a channel ID outside the realm is refused (`data-model.md` Validation rules); deleting a job leaves holds unchanged (spec edge case)
- [ ] T038 [P] [US3] Add to `zerver/tests/test_compliance_export.py` failure-injection cases: an unreadable attachment or a count mismatch yields `partial` or `failed` with a reason, and never `completed` (FR-024; SC-004)
- [ ] T039 [P] [US3] Add to `zerver/tests/test_compliance_export.py` a round-trip test that loads the bundle into a clean realm with `zerver/lib/import_realm.py`, and checks that messages, senders, timestamps, edits, reactions, and attachments match (FR-022; SC-003; spike S-3)
- [ ] T040 [P] [US3] Add to `zerver/tests/test_compliance_export.py` download and expiry cases: a download link expires after `COMPLIANCE_DOWNLOAD_LINK_TTL_SECONDS`; an expired job refuses download with an explicit status; a revoked operator is refused when the bundle is fetched (FR-028, FR-029, FR-031)

### Implementation for User Story 3

- [ ] T041 [US3] Add `ComplianceExportJob` to `zerver/models/compliance.py` with the scope, status, timing, manifest, and expiry fields from `data-model.md` `ComplianceExportJob`. `status` takes the values in its transition table, per `data-model.md` `ComplianceExportJob.status`. `scope_from_date` and `scope_to_date` are inclusive UTC, per `data-model.md` `ComplianceExportJob.scope_from_date` and `ComplianceExportJob.scope_to_date`. `scope_channel_ids` is nullable, per `data-model.md` `ComplianceExportJob.scope_channel_ids`. Delivery fields are added in US5
- [ ] T042 [US3] Add `ComplianceBundle` to `zerver/models/compliance.py`, one-to-one with the job, per `data-model.md` `ComplianceBundle`. `sha256_hex` is `char(64)`, per `data-model.md` `ComplianceBundle.sha256_hex`. `cipher` is fixed to `aes-256-gcm-chunked-v1`, per `data-model.md` `ComplianceBundle.cipher`
- [ ] T043 [US3] Create migration `zerver/migrations/NNNN_compliance_export_jobs.py` for the job and bundle tables (research R9 step 4, first part)
- [ ] T044 [US3] Create `zerver/actions/compliance_export.py` with `do_create_compliance_export`. It requires a non-empty custodian list, requires `scope_from_date <= scope_to_date` when both are set, per `data-model.md` Validation rules, and requires channel IDs to belong to the realm. It creates the job `queued`, writes an `export_created` audit record, and enqueues with `queue_event_on_commit` (FR-015, FR-026)
- [ ] T045 [US3] Create `zerver/lib/compliance_export.py` with scope resolution. Participation is sending the message or holding a `UserMessage` row. Date bounds use start-of-day and end-of-day in UTC. The channel set restricts channel messages only. The code never calls `get_consented_user_ids` (FR-016–FR-019; research R3)
- [ ] T046 [US3] Add the count-then-verify completeness guard to `zerver/lib/compliance_export.py`. It counts in-scope IDs first, writes the bundle, then recounts per custodian and per channel. A mismatch or a batch error sets `partial` or `failed` with `failure_reason`, per `data-model.md` `ComplianceExportJob.failure_reason`, and never `completed` (FR-024; SC-004)
- [ ] T047 [US3] Add the manifest builder to `zerver/lib/compliance_export.py`, following the `Manifest` section of `data-model.md`. It records `export_started_at` from the job's `started_at`, always includes `channel_scope_statement`, records the hold IDs captured at start (decision below), lists every custodian with zero counts when empty, and includes the fingerprint (FR-017, FR-023, FR-025; `data-model.md` Manifest rules)
- [ ] T048 [US3] Add the bundle writer to `zerver/lib/compliance_export.py`. It streams the plaintext tar through the chunked encryption in `zerver/lib/compliance_crypto.py`, computes SHA-256 of the plaintext tar stream into `ComplianceBundle.sha256_hex`, and stores the wrapped key and KEK ID. The upload goes through `zerver/lib/upload/` as `upload_export_tarball` does (FR-023, FR-030; research R4)
- [ ] T049 [US3] Register the `compliance_export` queue event handler in `zerver/worker/deferred_work.py` on the high-latency queue. The handler sets `running`, then `completed`, `partial`, or `failed`, and sets `started_at` and `finished_at` (FR-026; research R7)
- [ ] T050 [US3] Add `POST /json/compliance/exports`, `GET /json/compliance/exports` (`matter_id?`, `status?`, pagination), `GET /json/compliance/exports/{job_id}`, and `DELETE /json/compliance/exports/{job_id}` to `zerver/views/compliance.py` and `zproject/urls.py` (contract Export jobs)
- [ ] T051 [US3] Add `do_delete_compliance_export` to `zerver/actions/compliance_export.py`. It removes the bundle object, sets `bundle_deleted_at`, keeps the job row with status `deleted`, and writes a `bundle_deleted` audit record (FR-027; spec US4 AC5; `data-model.md` `ComplianceExportJob.bundle_deleted_at`)
- [ ] T052 [P] [US3] Add a signed, short-lived download token generator and verifier to `zerver/lib/compliance_export.py`. Its TTL comes from `COMPLIANCE_DOWNLOAD_LINK_TTL_SECONDS` (FR-028, FR-029)
- [ ] T053 [US3] Add `POST /json/compliance/exports/{job_id}/download` to `zerver/views/compliance.py`. It returns `{url, expires_at}`, refuses expired or deleted jobs with an explicit status, and writes a `download_issued` audit record (contract Bundle download; FR-029)
- [ ] T054 [US3] Add the bundle serving route in `zproject/urls.py` and `zerver/views/compliance.py`. It checks the signed token, and re-runs `require_compliance_operator` on each request (FR-028, FR-033)
- [ ] T055 [US3] Create `zerver/management/commands/expire_compliance_bundles.py`. It sets `expired` on completed or partial jobs whose `bundle_expires_at` has passed, and never replaces a bundle silently (FR-031; `data-model.md` `ComplianceExportJob.bundle_expires_at`; status transitions)
- [ ] T056 [US3] Set the default `ComplianceBundle` expiry to `COMPLIANCE_BUNDLE_EXPIRY_DAYS` days after completion in `zerver/actions/compliance_export.py`, per `data-model.md` `ComplianceExportJob.bundle_expires_at` (FR-031)

**Checkpoint**: Scoped exports run in the background, pass the completeness guard, download through authorized links, and expire visibly.

---

## Phase 6: User Story 4 - Audit trail for every compliance action (Priority: P1)

**Goal**: Every compliance action writes an audit record that users cannot edit or delete. Auditors can retrieve and export the trail for a date range. Records survive actor and job deletion and role revocation.

**Independent Test**: Perform one of each action (place hold, release hold, create export, deliver, download, delete bundle). Retrieve the trail as an operator acting as auditor. Confirm each record has actor, matter, scope, destination where applicable, and time. Attempt to edit or delete a record and confirm it is refused.

### Tests for User Story 4 ⚠️

- [ ] T057 [P] [US4] Add to `zerver/tests/test_compliance_audit.py` a matrix test: each of hold placed, hold released, export created, export completed or failed, download issued, and bundle deleted writes one record with the required fields (SC-001; FR-042)
- [ ] T058 [P] [US4] Add to `zerver/tests/test_compliance_audit.py` cases showing: records contain no credentials and no message content (FR-043); records survive actor deletion, role revocation, and job deletion (FR-045); no PATCH or DELETE route exists for audit records (FR-044; contract Audit trail)
- [ ] T059 [P] [US4] Add to `zerver/tests/test_compliance_audit.py` audit-listing cases: `GET /json/compliance/audit` returns records in the date range in UTC inclusive; `format=jsonl` streams JSON Lines; `include_routine=false` omits routine token activity (FR-046, FR-050)

### Implementation for User Story 4

- [ ] T060 [US4] Add `GET /json/compliance/audit` to `zerver/views/compliance.py` and `zproject/urls.py` with `date_from`, `date_to` (UTC, inclusive), `include_routine=false`, and `format` (`json` or `jsonl`). Auditors are compliance operators in v1 (contract Audit trail; decision below)
- [ ] T061 [US4] Add the audit listing query and JSON Lines streaming to `zerver/lib/compliance.py`. Routine records are filtered out unless `include_routine` is set, per `data-model.md` `ComplianceAuditRecord.is_routine`, and results are filtered by `ComplianceAuditRecord.event_time` (FR-046, FR-050)
- [ ] T062 [US4] Verify that every action in `zerver/actions/compliance_hold.py`, `zerver/actions/compliance_export.py`, and `zerver/views/compliance.py` writes its `ComplianceAuditRecord.event_type`. Add any missing call, using the values listed in `data-model.md` `ComplianceAuditRecord.event_type` (FR-041)

**Checkpoint**: Every P1 action leaves a tamper-refused record that auditors can retrieve.

---

## Phase 7: User Story 5 - Deliver exports to the customer's destination, once or on a schedule (Priority: P2)

**Goal**: An operator configures an HTTPS webhook or an S3-compatible store as a destination. Completed exports are delivered there with retries. Schedules produce incremental runs.

**Independent Test**: Configure an S3 destination and a webhook destination against test receivers. Run an export with each. Confirm the bundle arrives in the bucket, the webhook receives the notice, and both outcomes are recorded. Set a weekly schedule and confirm the second run covers only the period since the first successful run.

### Tests for User Story 5 ⚠️

- [ ] T063 [P] [US5] Create `zerver/tests/test_compliance_delivery.py` with cases showing: an `http://` URL or endpoint is refused on save and on send (FR-035); stored credentials are never returned by any read endpoint (FR-036); a failed attempt is retried with increasing waits, and after the limit the job shows `delivery_failed` with the reason while `status` stays `completed` (FR-037, FR-038); `delivered` is set only after the destination confirms (FR-038); link-local and metadata addresses are always refused, and a private address is refused for webhooks (research R6)
- [ ] T064 [P] [US5] Add to `zerver/tests/test_compliance_delivery.py` schedule cases: the second successful run covers only the period after the first, and the manifest states the period (FR-039); with the switch off, scheduled runs do nothing and the schedule is kept (FR-040)

### Implementation for User Story 5

- [ ] T065 [US5] Add `ComplianceDeliveryDestination` to `zerver/models/compliance.py` per `data-model.md` `ComplianceDeliveryDestination`. `kind` takes `webhook` or `s3`, per `data-model.md` `ComplianceDeliveryDestination.kind`. `webhook_url` and `s3_endpoint` are HTTPS-only, per `data-model.md` `ComplianceDeliveryDestination.webhook_url` and `ComplianceDeliveryDestination.s3_endpoint`
- [ ] T066 [US5] Add `ComplianceExportSchedule` to `zerver/models/compliance.py` per `data-model.md` `ComplianceExportSchedule`. `cadence` takes `daily` or `weekly`, per `data-model.md` `ComplianceExportSchedule.cadence`. `last_successful_period_end` is nullable, per `data-model.md` `ComplianceExportSchedule.last_successful_period_end`
- [ ] T067 [US5] Add the delivery and schedule fields to `ComplianceExportJob` in `zerver/models/compliance.py`: `destination`, `schedule`, `period_start`, `period_end`, `delivery_status`, `delivery_attempts`, `delivery_failure_reason`, and `delivered_at`. Cite `data-model.md` `ComplianceExportJob.delivery_status`, `ComplianceExportJob.delivery_failure_reason`, `ComplianceExportJob.delivered_at`, `ComplianceExportJob.period_start`, and `ComplianceExportJob.schedule`
- [ ] T068 [US5] Create migration `zerver/migrations/NNNN_compliance_delivery.py` for the destination and schedule tables and the job's delivery columns (research R9 step 4, second part)
- [ ] T069 [US5] Create `zerver/lib/compliance_delivery.py` with `validate_destination_url`. It requires HTTPS for `webhook_url` and `s3_endpoint`, and runs on save and before every send (FR-035; research R6)
- [ ] T070 [US5] Add the SSRF guard to `zerver/lib/compliance_delivery.py`. It always blocks link-local and cloud-metadata ranges. It allows private ranges for S3 only when `COMPLIANCE_ALLOW_PRIVATE_DESTINATIONS` is set. It checks the resolved address at send time, and never follows redirects (research R6 REVIEW)
- [ ] T071 [US5] Create `zerver/actions/compliance_destination.py` with create and update. It encrypts credentials with the KEK from `zerver/lib/compliance_crypto.py` into `encrypted_credentials`, sets `credentials_hint` to the last four characters of the access key ID, per `data-model.md` `ComplianceDeliveryDestination.credentials_hint`, and writes `destination_configured` or `destination_changed` without credentials (FR-036, FR-043; `data-model.md` `ComplianceDeliveryDestination.encrypted_credentials`)
- [ ] T072 [US5] Add `POST`, `PATCH`, and `GET /json/compliance/destinations` to `zerver/views/compliance.py` and `zproject/urls.py`. `GET` never returns credential values (contract Delivery destinations; FR-036)
- [ ] T073 [US5] Add the webhook sender to `zerver/lib/compliance_delivery.py`, using `zerver/lib/outgoing_http.py`. It POSTs a notice with job ID, status, and a fetch link that requires FR-028 authorization. Only a 2xx response counts as delivered (FR-033, FR-038)
- [ ] T074 [US5] Add the S3 sender to `zerver/lib/compliance_delivery.py`. It builds a boto3 client from the customer's endpoint, region, and decrypted credentials, not `get_bucket`. It uses multipart upload for large bundles, and counts success only after the final PutObject or complete-multipart call (FR-034, FR-038; research R6; spike S-5)
- [ ] T075 [US5] Add retry with exponential backoff and jitter to `zerver/lib/compliance_delivery.py`. It uses `COMPLIANCE_DELIVERY_MAX_ATTEMPTS` and `COMPLIANCE_DELIVERY_BACKOFF_BASE_SECONDS`, updates `delivery_attempts` and `delivery_failure_reason`, and uses the mechanism recorded under T007. After the limit it sets `delivery_status` to `delivery_failed` and leaves `status` and the bundle unchanged (FR-037; `data-model.md` `ComplianceExportJob.delivery_status`)
- [ ] T076 [US5] Write `delivery_succeeded` and `delivery_failed` audit records from `zerver/lib/compliance_delivery.py` (FR-041; `data-model.md` `ComplianceAuditRecord.event_type`)
- [ ] T077 [US5] Add `POST`, `PATCH`, and `GET /json/compliance/schedules` to `zerver/views/compliance.py` and `zproject/urls.py`, and `zerver/actions/compliance_schedule.py` for create and enable/cadence updates (contract Schedules; `data-model.md` `ComplianceExportSchedule.cadence`)
- [ ] T078 [US5] Create `zerver/management/commands/run_compliance_schedules.py`. It returns without doing anything when `COMPLIANCE_EXPORT_ENABLED` is off, and never deletes schedules (FR-040). For each due schedule it enqueues one export. The first run uses the full scope. Later runs set `period_start` to `last_successful_period_end`. It writes `schedule_run_started` and `schedule_run_completed` records (FR-039, FR-041; research R7)
- [ ] T079 [US5] Advance `ComplianceExportSchedule.last_successful_period_end` in `zerver/actions/compliance_export.py` when a job reaches `completed`, not when delivery succeeds (FR-039; decision below)
- [ ] T080 [US5] Add cron entries for `run_compliance_schedules` and `expire_compliance_bundles` next to the `archive_messages` cron entry. Find it with `git grep archive_messages puppet/` (research R7)

**Checkpoint**: Exports reach customer destinations, retry, and run on schedules.

---

## Phase 8: User Story 6 - Automate compliance workflows with a scoped token (Priority: P3)

**Goal**: A compliance operator mints a long-lived token limited to compliance export actions. The token cannot perform administrative actions, can be revoked, and its routine polling stays out of default audit listings.

**Independent Test**: Mint a token. Use it to create and check an export. Confirm it is refused for administrative actions. Revoke it and confirm the next request is refused. Poll it and confirm the routine calls are omitted from the default audit listing but present in the full trail.

### Tests for User Story 6 ⚠️

- [ ] T081 [P] [US6] Create `zerver/tests/test_compliance_token.py` with cases showing: the token is shown once and only its SHA-256 is stored (FR-047); the token is refused on administrative endpoints and on compliance endpoints not tagged for scope, with the same refusal as any unauthorized request (FR-048); revocation applies on the next request, and operators and owners may revoke (FR-049); routine polling is omitted from the default audit listing and included with `include_routine=true` (FR-050)

### Implementation for User Story 6

- [ ] T082 [US6] Add `ComplianceExportToken` to `zerver/models/compliance.py` per `data-model.md` `ComplianceExportToken`. `token_hash` is unique and `char(64)`, per `data-model.md` `ComplianceExportToken.token_hash`. `scope` is fixed to `compliance_export`, per `data-model.md` `ComplianceExportToken.scope`. `revoked_at` is checked on every request, per `data-model.md` `ComplianceExportToken.revoked_at`
- [ ] T083 [US6] Create migration `zerver/migrations/NNNN_compliance_tokens.py` for the token table (research R9 step 4, third part)
- [ ] T084 [US6] Create `zerver/actions/compliance_token.py` with `do_mint_compliance_token`, which generates a random token, stores its SHA-256 and a `token_prefix` per `data-model.md` `ComplianceExportToken.token_prefix`, and writes `token_minted`. Add `do_revoke_compliance_token`, which sets `revoked_at` and `revoked_by_user_id` and writes `token_revoked` (FR-047, FR-049)
- [ ] T085 [US6] In `zerver/decorator.py`, make the API-key path recognize the compliance token prefix (spike S-4). Check `revoked_at` and update `last_used_at` on each request. Refuse token use on any endpoint not tagged `compliance_export` (FR-048, FR-049; research R8)
- [ ] T086 [US6] Tag the hold, export, and bundle-download endpoints in `zerver/views/compliance.py` with the `compliance_export` scope. Destinations, schedules, tokens, and audit reads are not tagged (decision below; spec US6 scope)
- [ ] T087 [US6] Add `POST /json/compliance/tokens`, `GET /json/compliance/tokens`, and `POST /json/compliance/tokens/{id}/revoke` to `zerver/views/compliance.py` and `zproject/urls.py`. `GET` returns the prefix, name, last-used time, and revoked state, never the token (contract Compliance-export tokens)
- [ ] T088 [US6] Set `is_routine` on audit records written for routine token reads in `zerver/decorator.py` and `zerver/actions/compliance_audit.py`, so that default listings omit them while the full trail keeps them (FR-050; `data-model.md` `ComplianceAuditRecord.is_routine`)

**Checkpoint**: Automation tokens work with a fixed scope, and their routine activity is separated from the audit listing.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Public API docs, help center, the operator UI, decryption tooling for reviewers, and the verification and review gates from `research.md`.

- [ ] T089 Add the compliance endpoints to `zerver/openapi/zulip.yaml` with the double-entry changelog entries in `.claude/rules/api-changelog.md`. Run `./tools/test-backend zerver.tests.test_openapi`
- [ ] T090 [P] Create the help-center article `starlight_help/src/content/docs/compliance-export.md` for compliance operators, following `docs/documentation/helpcenter.md`
- [ ] T091 [P] Create `tools/compliance-bundle-decrypt` to decrypt a bundle with the dev KEK and recompute the SHA-256 of the plaintext tar, so a reviewer can check it against the manifest (quickstart scenarios 5 and 6; research R4)
- [ ] T092 Add the compliance settings page for operators only in `web/src/settings/`, with its Node tests in `web/tests/` (plan Project Structure; `.claude/rules/frontend.md`)
- [ ] T093 Run the visual test from `.claude/skills/visual-test/SKILL.md` on the compliance settings page, covering light and dark themes and narrow widths (`.claude/rules/ui-testing.md`)
- [ ] T094 Verify the commit series follows the plan's Commit Plan. Each commit passes `./tools/lint <changed files>` and its own tests. Run `./tools/test-backend zerver.tests.test_compliance_holds zerver.tests.test_compliance_export zerver.tests.test_compliance_delivery zerver.tests.test_compliance_audit zerver.tests.test_compliance_token zerver.tests.test_compliance_permissions zerver.tests.test_retention zerver.tests.test_openapi`, and `./tools/test-js-with-node`
- [ ] T095 Prepare the PR description listing the review gates in `specs/001-compliance-ediscovery-export/research.md`: R2 (retention), R4 (crypto), R5 (audit trigger), R6 (SSRF), R8 (tokens), R9 (migrations). `AGENTS.md` requires maintainer review for these

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. The spikes (T002–T007) may run in parallel. Their results feed T041–T048, T075, and T085.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **US1 (Phase 3)**: Depends on Foundational. Blocks all other stories, since every later endpoint calls `require_compliance_operator`.
- **US2 (Phase 4)**: Depends on US1 and on T010–T012.
- **US3 (Phase 5)**: Depends on US1 and US2. The export snapshot of holds needs the hold model, and the retention work in US2 keeps held content in `zerver_message` for scope resolution.
- **US4 (Phase 6)**: Depends on the actions from US2 and US3, because it verifies their audit writes.
- **US5 (Phase 7, P2)**: Depends on US3, since it delivers completed jobs.
- **US6 (Phase 8, P3)**: Depends on US1 and on the endpoints from US2 and US3, which it tags.
- **Polish (Phase 9)**: Depends on the stories it documents. T094 and T095 run last.

### Within Each Story

- Tests come first in each phase. They are written in the same commit as the implementation.
- Models before actions, actions before views, views before URL routing.
- Migrations come directly after the models they create.

### Parallel Opportunities

- Setup spikes T002–T007 run together.
- In Foundational, T013 and T020 run in parallel with the implementation tasks in other files.
- In each story, the test tasks marked [P] run together.
- In Polish, T090, T091 run in parallel.

### Parallel Example: User Story 3

```text
# Tests for US3 together:
T037 zerver/tests/test_compliance_export.py: scope and manifest cases
T038 zerver/tests/test_compliance_export.py: failure-injection cases
T039 zerver/tests/test_compliance_export.py: import round-trip
T040 zerver/tests/test_compliance_export.py: download and expiry cases

# Independent helpers together:
T052 zerver/lib/compliance_export.py: download token
T048 zerver/lib/compliance_export.py: bundle writer (after T046, T047)
```

---

## Implementation Strategy

### MVP First

All four P1 stories (US1–US4) form the MVP. A hold without an export, or an export without an audit trail, cannot support the legal workflow the spec describes. Stop after US4 and verify with the quickstart scenarios 1–4, 6, 9, 11, and 12 before starting delivery.

### Incremental Delivery

1. Setup and Foundational: audit writer, operator group, switch, crypto
2. US1: role gate and its tests
3. US2: holds and retention enforcement, behind `COMPLIANCE_EXPORT_ENABLED`
4. US3: export builder, manifest, bundle, download
5. US4: audit listing and invariants
6. US5: delivery and schedules
7. US6: scoped tokens

Each checkpoint is shippable behind the switch, and the switch is off by default.

---

## Decisions Taken Without Review

No one was available to answer questions during this task-generation run. Each choice below was made from the design documents. Items marked **REVIEW** need maintainer confirmation before merge.

1. **Tests are included.** `plan.md` names the test modules and `quickstart.md` gives the test commands, and `AGENTS.md` requires tests with each server change. Test tasks are written in the same commit as the implementation they cover. No TDD ordering is imposed beyond that.
2. **Auditors are compliance operators in v1 (T060).** `contracts/compliance-api.md` leaves the auditor decision open. No separate `audit_read` scope is added, because that would add a second permission model with no spec requirement behind it. A separate auditor role can be added later without changing the audit table.
3. **Compliance-group membership changes are owner-only (T025).** FR-001 says the group "can be changed only by realm owners". I read that as covering membership, not only the setting. T025 verifies this and adds the check if the existing path does not cover it. **REVIEW.**
4. **Hold snapshot is stored in the manifest (T047).** `data-model.md` says a job "stores the hold set it captured at `started_at`", but no field for it exists in the data model. I put it in `manifest.scope` rather than adding a column. This is a data-model gap. **REVIEW.**
5. **Bundles are a separate table (T042).** `data-model.md` allows either a separate `ComplianceBundle` or columns on the job. I chose a separate table, so bundle deletion and expiry can be tracked apart from the job row.
6. **Schedule boundary advances on export completion, not on delivery (T079).** The spec says each run covers "the period since the last successfully completed run". A failed delivery does not make the export incomplete, so the boundary still moves. A delivery failure is reported on the job and does not block the next run.
7. **Token scope covers holds, exports, and bundle download only (T086).** The spec's US6 names those three workflows. Destinations, schedules, token management, and audit reads stay operator-only, so a leaked automation token cannot change where data goes or read the trail.
8. **The default session listing is not implemented (FR-050).** `research.md` finds no session-listing surface in the codebase, so only the audit listing applies (T088).
9. **MVP is all P1 stories.** The skill's default is US1 alone. A partial legal workflow is not useful on its own, so I stopped the MVP at US4.

---

## Completion Report Summary

- **Total tasks**: 95 (T001–T095)
- **Setup**: 7 tasks (T001–T007), including 5 spikes
- **Foundational**: 13 tasks (T008–T020)
- **US1**: 5 tasks (T021–T025)
- **US2**: 11 tasks (T026–T036)
- **US3**: 20 tasks (T037–T056)
- **US4**: 6 tasks (T057–T062)
- **US5**: 18 tasks (T063–T080)
- **US6**: 8 tasks (T081–T088)
- **Polish**: 7 tasks (T089–T095)
- **Parallel opportunities**: spikes T002–T007; test tasks within each story; T013, T020, T052, T090, T091
- **Independent test criteria**: as written in each story's phase header
- **Suggested MVP**: Phases 1–6 (US1–US4), all P1
