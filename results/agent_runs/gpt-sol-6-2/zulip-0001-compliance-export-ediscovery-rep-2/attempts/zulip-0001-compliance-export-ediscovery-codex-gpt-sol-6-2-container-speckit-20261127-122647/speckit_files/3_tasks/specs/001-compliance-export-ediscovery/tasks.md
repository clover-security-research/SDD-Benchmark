---
description: "Implementation tasks for Compliance Export & eDiscovery API"
---

# Tasks · Compliance Export & eDiscovery API

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP and bundle contracts](contracts/compliance.md), and [quickstart](quickstart.md).

**Format** — `[ ] Tnnn [P?] [USn?] Description with repository paths`. Tasks marked `[P]` can run alongside the work identified in the parallel examples. Test tasks cover the documented independent scenarios and required repository regression checks. Planned filenames identify implementation targets.

## Phase 1 · Setup (Shared Infrastructure)

- [ ] T001 Configure COMPLIANCE_EXPORT_ENABLED, the Cloud realm allowlist, private staging/key configuration and approved outbound endpoints in `zproject/default_settings.py` and `zproject/prod_settings_template.py`.

## Phase 2 · Foundational (Blocking Prerequisites)

- [ ] T002 Add the empty realm delegation group, owner-only direct membership semantics and existing-realm backfill in `zerver/models/realms.py`, `zerver/actions/create_realm.py` and `zerver/migrations/0819_realm_compliance_permission.py`; implement `Permission.Realm group setting` and `Permission.direct members` from `data-model.md`.
- [ ] T003 [P] Add realm rollout and current operator predicates in `zerver/lib/compliance_access.py`; make owner membership administration a separate check and resolve resource IDs only in the authenticated realm.
- [ ] T004 [P] Define matter and durable audit state, including atomic audit writes and independent actor attribution, in `zerver/models/compliance.py`, `zerver/models/__init__.py`, `zerver/models/realm_audit_logs.py` and `zerver/actions/compliance_audit.py`; implement `Matter.Realm`, `Matter.opaque matter key` and every `Compliance audit` field from `data-model.md`: `Compliance audit.Realm event type/time`, `Compliance audit.immutable acting user ID and display identity`, `Compliance audit.optional token, schedule or delivery ID`, `Compliance audit.matter`, `Compliance audit.scope`, `Compliance audit.destination label/ID and outcome`.
- [ ] T005 Add the shared matter/audit migration in `zerver/migrations/0820_compliance_matter_and_audit.py` and exclude confidential fields and events from normal client events and portability in `zerver/lib/events.py` and `zerver/lib/export.py`.

## Phase 3 · US1 · Delegate compliance access (P1)

**Goal** — Let owners delegate discovery authority to ordinary members.

**Independent test** — As an owner, add a regular member and verify operator access, unchanged admin access, and denial after removal or rollout disable. Recheck a foreign job ID once US3 routes exist.

### Tests

Write these checks before implementing the corresponding behavior and confirm they fail against the baseline.

- [ ] T006 [P] [US1] Test GET/PATCH membership and the rollout, owner, direct-member and realm access matrix in `zerver/tests/test_compliance_access.py`.
- [ ] T007 [P] [US1] Test owner delegation controls and visibility in `web/tests/settings_org.test.cjs`.

### Implementation

- [ ] T008 [US1] Implement GET/PATCH members with typed distinct add/remove sets, owner-only writes and private responses in `zerver/views/compliance_members.py`, `zerver/actions/compliance_members.py` and `zproject/urls.py`.
- [ ] T009 [US1] Add owner membership controls and permission-aware navigation using session state in `zerver/lib/events.py`, `web/src/state_data.ts`, `web/src/settings_org.ts` and `web/templates/settings/organization_settings_admin.hbs`.

## Phase 4 · US2 · Preserve evidence for a matter (P1)

**Goal** — Keep held history and files available through ordinary deletion.

**Independent test** — Place overlapping holds, delete a custodian and run retention. Verify ordinary deletion and confidentiality, evidence survival after the first release, and eligibility for cleanup after final release.

### Tests

Write these checks before implementing the corresponding behavior and confirm they fail against the baseline.

- [ ] T010 [P] [US2] Test hold list/create/release, confidentiality, overlap, mixed archives, account scrubbing, edits and attachment removal in `zerver/tests/test_compliance_holds.py`.
- [ ] T011 [P] [US2] Test hold controls in `web/tests/settings_compliance_holds.test.cjs`.

### Implementation

- [ ] T012 [US2] Add hold, evidence and pin models and migrations in `zerver/models/compliance.py` and `zerver/migrations/0821_compliance_holds.py`. Implement `Hold and custodian.Matter`, `Hold and custodian.hold ID`, `Hold and custodian.preserved custodian IDs`, `Hold and custodian.placement and release actors/timestamps`, `Preserved evidence.Realm and source message ID`, `Preserved evidence.archived message and related records`, `Preserved evidence.stable file references`, `Preserved evidence.custodian identity snapshot`, `Evidence pin.Realm`, `Evidence pin.source message or immutable file reference` and `Evidence pin.hold or snapshot owner` from `data-model.md`.
- [ ] T013 [US2] Implement realm evidence coordination, hold placement and idempotent release, per-hold pins, and atomic audit in `zerver/actions/compliance_holds.py` and `zerver/lib/compliance_evidence.py`.
- [ ] T014 [US2] Integrate protected archive pruning, identity and participation capture before scrubbing, historical file retention and re-eligible cleanup in `zerver/lib/retention.py`, `zerver/actions/users.py`, `zerver/actions/message_edit.py` and `zerver/lib/upload/__init__.py`. Keep protections and cleanup active while rollout is off.
- [ ] T015 [US2] Expose hold list, creation and release in `zerver/views/compliance_holds.py` and `zproject/urls.py`; add the confidential operator panel in `web/src/settings_compliance.ts` and `web/templates/settings/compliance.hbs`.

## Phase 5 · US3 · Export and review responsive evidence (P1)

**Goal** — Capture a scoped snapshot and publish a verified native import bundle.

**Independent test** — Import a fixture containing public and private channels, DMs, edits, reactions and files. Check scope, lack of consent dependency, missing-file failure, empty matches, and denial after deletion or expiry.

### Tests

Write these checks before implementing the corresponding behavior and confirm they fail against the baseline.

- [ ] T016 [P] [US3] Test job list/create/read/delete and grant/fetch contracts with sequential IDs, foreign IDs, pagination, state errors and access outcomes in `zerver/tests/test_compliance_jobs.py`.
- [ ] T017 [P] [US3] Test import equivalence, historical files, cutoff races, empty scopes, missing evidence, lease recovery and failed cleanup in `zerver/tests/test_compliance_export.py`.
- [ ] T018 [P] [US3] Test job workflows and state display in `web/tests/settings_compliance_jobs.test.cjs`.

### Implementation

- [ ] T019 [US3] Add job, snapshot/bundle and grant state and indexes in `zerver/models/compliance.py` and `zerver/migrations/0822_compliance_exports.py`. Implement `Export job.Realm`, `Export job.sequential ID from database sequence`, `Export job.matter`, `Export job.requester and optional token/schedule attribution`, `Export job.normalized scope`, `Export job.cutoff`, `Export job.state`, `Export job.attempt and lease`, `Export job.safe failure code`, `Snapshot and bundle.Job`, `Snapshot and bundle.private snapshot and object keys`, `Snapshot and bundle.byte count and SHA-256`, `Snapshot and bundle.format version`, `Snapshot and bundle.key ID`, `Snapshot and bundle.creation and expiry`, `Snapshot and bundle.cleanup state`, `Download grant.Digest`, `Download grant.job`, `Download grant.purpose`, `Download grant.expiry` and `Download grant.principal or webhook delivery ID` from `data-model.md`.
- [ ] T020 [P] [US3] Implement streaming encrypted private local and S3 staging, verification and idempotent cleanup in `zerver/lib/compliance_storage.py`.
- [ ] T021 [US3] Normalize and validate scope, create immutable queued jobs and audit submission in `zerver/actions/compliance_jobs.py`. Capture repeatable-read evidence in keyset batches with durable pins, channel participation intervals and posts, DMs and original UTC message times in `zerver/lib/compliance_snapshot.py`.
- [ ] T022 [US3] Write verified native data and manifest with scoped reference closure, safe configuration, edit-path remapping and required file bytes in `zerver/lib/compliance_bundle.py`, `zerver/lib/export.py` and `zerver/lib/import_realm.py`.
- [ ] T023 [US3] Add queue dispatch, fenced leases, capture reuse, publication, tombstones, expiry and orphan recovery in `zerver/actions/compliance_jobs.py`, `zerver/worker/queue_processors.py`, `zerver/management/commands/process_compliance_work.py` and `puppet/zulip/templates/cron.template.erb`.
- [ ] T024 [US3] Expose jobs and private fetch in `zerver/views/compliance_jobs.py` and `zproject/urls.py`; enforce live bundle and same-principal access, revoke grants on expiry/deletion, and audit streaming start, interruption, successful completion and deletion without logging secrets.
- [ ] T025 [US3] Add submission, filters, status, download and deletion controls in `web/src/settings_compliance.ts` and `web/templates/settings/compliance.hbs`.

## Phase 6 · US4 · Deliver exports automatically (P2)

**Goal** — Deliver one-off and scheduled exports to approved destinations and authorize scoped automation.

**Independent test** — Exercise signed HTTPS callbacks and verified S3 upload, retry and recover a failed incremental window, and show revoked or ineligible tokens are denied without polling audit noise.

### Tests

Write these checks before implementing the corresponding behavior and confirm they fail against the baseline.

- [ ] T026 [P] [US4] Test destination, schedule and token contracts and job-only bearer access in `zerver/tests/test_compliance_automation.py`.
- [ ] T027 [P] [US4] Test callback grants, S3 uploads, retry classification, crash recovery and cursor accounting in `zerver/tests/test_compliance_delivery.py`.
- [ ] T028 [P] [US4] Test schedule, destination and token controls in `web/tests/settings_compliance_automation.test.cjs`.

### Implementation

- [ ] T029 [US4] Add delivery, destination, schedule and token models and indexes in `zerver/models/compliance.py` and `zerver/migrations/0823_compliance_delivery.py`. Implement `Destination.Realm`, `Destination.kind`, `Destination.approved endpoint`, `Destination.version`, `Destination.nonsecret label`, `Destination.optional region/bucket`, `Destination.encrypted credential reference`, `Schedule.Realm`, `Schedule.matter and custodian/channel filters`, `Schedule.destination`, `Schedule.cadence`, `Schedule.initial start`, `Schedule.last delivered cutoff`, `Schedule.next due`, `Schedule.enabled`, `Schedule.owner ID`, `Delivery.Job and destination version`, `Delivery.stable ID`, `Delivery.outcome`, `Delivery.attempt count`, `Delivery.due time`, `Delivery.retry deadline`, `Export token.Public ID`, `Export token.digest`, `Export token.issuer`, `Export token.realm`, `Export token.fixed scope` and `Export token.issued/revoked timestamps` from `data-model.md`.
- [ ] T030 [P] [US4] Implement token issuance, inventory, revocation and current issuer checks with durable attribution in `zerver/actions/compliance_tokens.py` and `zerver/views/compliance_tokens.py`.
- [ ] T031 [P] [US4] Implement versioned destination validation, current deployment approval and encrypted secrets in `zerver/actions/compliance_destinations.py` and `zerver/views/compliance_destinations.py`, following `zerver/lib/outgoing_http.py`.
- [ ] T032 [US4] Implement signed HTTPS completion notices with delivery-scoped grants and deterministic encrypted S3 uploads with checksum verification and multipart cleanup in `zerver/lib/compliance_delivery.py`.
- [ ] T033 [US4] Implement one-off destination binding, bounded backoff with jitter, durable attempt audit and fenced retry recovery in `zerver/actions/compliance_delivery.py` and `zerver/management/commands/process_compliance_work.py`.
- [ ] T034 [US4] Implement schedule CRUD and serialized incremental claims and cursor updates in `zerver/actions/compliance_schedules.py`, `zerver/views/compliance_schedules.py` and `zerver/management/commands/process_compliance_work.py`. Recheck owner eligibility, preserve the unresolved window and its capture on expiry, and handle explicit deletion, failed reconstruction, disable and re-enable per `data-model.md`.
- [ ] T035 [US4] Wire automation routes, scoped bearer validation on job/fetch endpoints, optional destination inputs and delivery status in `zproject/urls.py` and `zerver/views/compliance_jobs.py`; keep polling free of action events.
- [ ] T036 [US4] Add destination configuration, schedules, separate delivery state and token inventory and one-time secret display in `web/src/settings_compliance.ts` and `web/templates/settings/compliance.hbs`.

## Phase 7 · US5 · Review the compliance record (P2)

**Goal** — Give auditors a durable, filterable extract through an authorized operator.

**Independent test** — Reconcile successful downloads and interrupted streams, holds, jobs, delivery, deletion and token lifecycle after bundle and user removal.

### Tests

Write these checks before implementing the corresponding behavior and confirm they fail against the baseline.

- [ ] T037 [P] [US5] Test GET audit filters, authorization, pagination and end-to-end reconciliation in `zerver/tests/test_compliance_audit.py`.
- [ ] T038 [P] [US5] Test audit filters and download controls in `web/tests/settings_compliance_audit.test.cjs`.

### Implementation

- [ ] T039 [US5] Expose operator-only paginated audit extraction with timestamp/event ID ordering, immutable attribution and redacted scope and destination metadata in `zerver/views/compliance_audit.py` and `zproject/urls.py`.
- [ ] T040 [US5] Add filtered audit extraction to `web/src/settings_compliance.ts` and `web/templates/settings/compliance.hbs`.

## Phase 8 · Polish & Cross-Cutting Concerns

- [ ] T041 [P] Document compliance routes, statuses, grants and callback verification in `zerver/openapi/zulip.yaml` and generate the matching entry under `api_docs/unmerged.d/` using `tools/create-api-changelog`.
- [ ] T042 [P] Document operator workflows and clean-instance import in `starlight_help/src/content/docs/compliance-exports.mdx` and `docs/production/export-and-import.md`, including rollout and recovery behavior.
- [ ] T043 Run the acceptance and compatibility workflow in `specs/001-compliance-export-ediscovery/quickstart.md`, relevant backend regressions, node tests, lint and manual UI checks at narrow widths and in both themes.
- [ ] T044 Document security review, rollout and rollback checkpoints in `docs/production/compliance-export.md`, including three Cloud pilot partners, self-hosted opt-in for 15.0 and measurement of SC-001–SC-004.

## Dependencies & Execution Order

`Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Polish`

US2 uses US1 delegation to exercise live endpoints. US3 uses the US2 evidence lock and preservation boundaries. US4 extends US3 jobs, staging and grants. US5 can develop extraction against seeded audit records after Foundation. Its complete reconciliation checkpoint requires US1–US4. Keep shared model, route and settings edits sequential. Within each story, write tests before the corresponding implementation, then integrate and run its checkpoint.

## Parallel Examples

- **US1** — Write membership contract tests and settings tests concurrently.
- **US2** — Write hold lifecycle tests and hold settings tests concurrently.
- **US3** — Write job contract, native import and job settings tests concurrently. Private storage implementation can proceed alongside job schema work using the contract-defined artifact metadata.
- **US4** — Write automation contract, delivery recovery and automation settings tests concurrently. Once the schema is ready, token and destination services can proceed concurrently.
- **US5** — Write audit extraction and audit settings tests concurrently.

## Implementation Strategy

Complete Setup and Foundation, then validate US1 as the delegation MVP. US2 and US3 add the first end-to-end evidence export. Add US4 delivery and US5 audit extraction, verify each story against its independent test, then run cross-cutting validation before pilot rollout.
