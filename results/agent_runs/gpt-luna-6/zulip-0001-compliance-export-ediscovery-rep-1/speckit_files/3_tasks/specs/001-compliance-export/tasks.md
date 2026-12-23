---

description: "Task list for the Compliance Export & eDiscovery API feature"
---

# Tasks: Compliance Export & eDiscovery API

**Input**: Design documents from `/specs/001-compliance-export/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/compliance-api.yaml`

**Tests**: Included because the feature plan specifies backend API, retention, worker, export/import, delivery, scheduling, and audit coverage, and the repository requires tests for server changes.

**Organization**: Tasks are grouped by user story to support independent implementation and verification where the feature dependencies allow it.

## Phase 1: Setup

**Purpose**: Add the deployment-level feature switch required by every compliance path.

- [ ] T001 Add the disabled-by-default compliance export setting in `zproject/default_settings.py`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide the shared feature gate, realm-scope checks, and auditable state transitions before story-specific endpoints are implemented.

- [ ] T002 [P] Add foundational disabled-feature, cross-realm access, and append-only audit tests in `zerver/tests/test_compliance_export.py`.
- [ ] T003 Per `specs/001-compliance-export/data-model.md`, create the append-only compliance audit record model and migration in `zerver/models/compliance.py` and `zerver/migrations/0819_compliance_audit_record.py`, covering `Compliance audit record.realm`, `Compliance audit record.event timestamp`, `Compliance audit record.action`, `Compliance audit record.actor profile id`, `Compliance audit record.actor identity snapshot`, `Compliance audit record.credential id`, `Compliance audit record.matter`, `Compliance audit record.scope snapshot`, `Compliance audit record.destination reference`, `Compliance audit record.outcome`, and `Compliance audit record.safe detail`; retain records independently of profiles and bundles, exclude secrets and signed URLs, and support stable timestamp/id pagination.
- [ ] T004 Implement shared deployment-gate, realm-scope validation, and compliance audit-writing helpers in `zerver/lib/compliance.py` and `zerver/actions/compliance.py`; enforce the setting for API and worker entry points while leaving active holds intact when the setting is disabled.

**Checkpoint**: Shared feature-gate, realm-scope, and audit primitives are available; story implementation can proceed according to the dependencies below.

---

## Phase 3: User Story 1 - Grant a compliance operator role (Priority: P1)

**Goal**: Let owners grant and revoke a compliance capability that carries no ordinary organization administration authority.

**Independent Test**: With the feature enabled, grant and revoke a member's compliance role; verify compliance access follows the grant while organization settings, member, and channel administration remain denied. With the feature disabled, verify compliance access is unavailable.

### Tests for User Story 1

- [ ] T005 [P] [US1] Add owner grant/revoke, non-owner denial, invalid target, disabled-feature, and least-privilege tests in `zerver/tests/test_compliance_export.py`.

### Implementation for User Story 1

- [ ] T006 [US1] Per `specs/001-compliance-export/data-model.md`, create the `ComplianceOperator` and stable `ComplianceCustodian` models and migration in `zerver/models/compliance.py` and `zerver/migrations/0820_compliance_operator_custodian.py`; implement `Compliance operator.user_profile` uniqueness, `Compliance operator.granted_by` nullability, and `Compliance operator.granted_at`, plus `Compliance custodian.realm`, `Compliance custodian.user_profile` nullability, `Compliance custodian.source_user_id` immutability and per-realm uniqueness, and retained `Compliance custodian.identity_snapshot` attribution.
- [ ] T007 [US1] Implement owner-only grant/revoke actions, operator listing, and the shared operator-authorization helper in `zerver/actions/compliance.py` and `zerver/lib/compliance.py`, recording both transitions through the shared audit helper and rejecting inactive, bot, or cross-realm targets.
- [ ] T008 [US1] Implement `GET /compliance/operators`, `POST /compliance/operators`, and `DELETE /compliance/operators/{user_id}` in `zerver/views/compliance.py` and register them in `zproject/urls.py`, using shared feature and authorization checks.
- [ ] T009 [US1] Verify operator grants do not affect organization administration by testing settings, member, and channel administration denials in `zerver/tests/test_compliance_export.py`.

**Checkpoint**: Owners can manage the separate role and the grant can be verified without granting ordinary administrative rights.

---

## Phase 4: User Story 2 - Preserve custodians' content under legal hold (Priority: P1)

**Goal**: Preserve live and archived message evidence for custodians covered by any active matter hold, including related records and attachments.

**Independent Test**: Place overlapping holds on custodians, exercise ordinary deletion, retention expiry, and archive vacuum, then release holds individually and verify preservation lasts until the final release without the release itself deleting content.

### Tests for User Story 2

- [ ] T010 [P] [US2] Add hold creation/release, confidential hold behavior, overlapping-hold, private-channel/DM, custodian deletion, and pre-existing-vacuum limitation tests in `zerver/tests/test_compliance_export.py` and `zerver/tests/test_retention.py`.

### Implementation for User Story 2

- [ ] T011 [US2] Per `specs/001-compliance-export/data-model.md`, create `ComplianceHold` and hold-custodian models and migration in `zerver/models/compliance.py` and `zerver/migrations/0821_compliance_legal_holds.py`; implement `Legal hold.realm`, `Legal hold.matter_name`, `Legal hold.created_by`, `Legal hold.created_at`, `Legal hold.released_by`, `Legal hold.released_at`, `Legal hold.release_reason`, and `Hold custodian.hold`, `Hold custodian.custodian`, and `Hold custodian.created_at` with same-realm unique custodians, active/released terminal state, and explicit-operator release rules.
- [ ] T012 [US2] Implement hold create/list/detail/release actions and the `GET /compliance/holds`, `POST /compliance/holds`, `GET /compliance/holds/{hold_id}`, and `POST /compliance/holds/{hold_id}/release` endpoints in `zerver/actions/compliance.py`, `zerver/views/compliance.py`, and `zproject/urls.py`; require one or more unique same-realm custodians and an authorized operator, audit placement and release, and do not notify custodians.
- [ ] T013 [US2] Update message deletion, retention expiry, archive vacuum, and attachment cleanup in `zerver/actions/message_delete.py`, `zerver/lib/retention.py`, and `zerver/lib/attachments.py` to preserve held custodians' message-level records and related rows while any hold is active, without protecting unrelated messages in the same archive transaction.
- [ ] T014 [US2] Preserve the stable custodian identity through member deactivation/deletion in `zerver/actions/users.py` and `zerver/models/compliance.py`; ensure the hold remains active and content remains exportable until explicit release.
- [ ] T015 [US2] Record the hold-placement boundary and any unavailable pre-hold history in hold/export audit and status details through `zerver/actions/compliance.py` and `zerver/tests/test_compliance_export.py`.

**Checkpoint**: Holds protect live and archived evidence, including attachments and overlapping holds, while remaining confidential to custodians.

---

## Phase 5: User Story 3 - Run a complete scoped export (Priority: P1)

**Goal**: Produce an asynchronously generated, faithful, custodian-scoped archive with explicit completeness and a clean-instance review/import path.

**Independent Test**: Export a known corpus across public/private channels and direct messages, with edits, reactions, attachments, user records, and configuration; compare filtered and unfiltered bundle contents to expected records and verify incomplete sources never report success.

### Tests for User Story 3

- [ ] T016 [P] [US3] Add scope validation, timezone/date-boundary, private-content/no-consent, channel-filter plus DM, empty-result, clean-instance import, archive fidelity, secret-exclusion, and incomplete-source tests in `zerver/tests/test_compliance_export.py` and `zerver/tests/test_import_export.py`.

### Implementation for User Story 3

- [ ] T017 [US3] Per `specs/001-compliance-export/data-model.md`, create `ComplianceExportJob` and `ComplianceExportBundle` models and migration in `zerver/models/compliance.py` and `zerver/migrations/0822_compliance_export_jobs.py`; implement `Compliance export job.realm`, `Compliance export job.matter_name`, `Compliance export job.created_by`, `Compliance export job.credential`, `Compliance export job.schedule`, `Compliance export job.requested_at`, `Compliance export job.started_at`, `Compliance export job.finished_at`, `Compliance export job.status`, `Compliance export job.status_detail`, `Compliance export job.content_boundary_at`, `Compliance export job.custodian snapshot`, `Compliance export job.source user IDs`, `Compliance export job.selected channel IDs`, `Compliance export job.channel-name snapshots`, `Compliance export job.inclusive local start date`, `Compliance export job.inclusive local end date`, `Compliance export job.request-time timezone`, `Compliance export job.normalized UTC start`, `Compliance export job.exclusive UTC end`, `Compliance export job.source high-water marks`, `Compliance export job.destination`, `Compliance export job.destination snapshot`, `Compliance export job.source counts`, and `Compliance export job.omission/error details`; implement `Export bundle.job`, `Export bundle.encrypted artifact storage key/path`, `Export bundle.archive format version`, `Export bundle.checksum`, `Export bundle.size`, `Export bundle.created timestamp`, `Export bundle.delivered timestamp`, `Export bundle.expiry timestamp`, `Export bundle.deleted timestamp`, `Export bundle.wrapped per-bundle encryption key`, and `Export bundle.key identifier`.
- [ ] T018 [US3] Implement export request validation and immutable scope snapshotting in `zerver/lib/compliance_export.py` and `zerver/actions/compliance.py`; enforce at least one same-realm active custodian or retained custodian snapshot, valid same-realm channels, `start_date <= end_date`, inclusive organization-local date boundaries converted to UTC, and inclusion of custodian direct messages despite channel filters.
- [ ] T019 [US3] Implement chunked export processing and completeness accounting in `zerver/worker/compliance_export.py` and `zerver/lib/compliance_export.py`; include messages, metadata, edits, reactions, attachments, custodian records, and associated configuration, bypass ordinary private-content consent/view restrictions for authorized compliance scope, and produce distinct succeeded, incomplete, failed, and successful-empty outcomes.
- [ ] T020 [US3] Implement the versioned compliance archive writer and clean-instance review/import path in `zerver/lib/compliance_export.py` and `zerver/lib/import_realm.py`, reusing compatible Zulip serializers while excluding passwords, API keys, and destination secrets.
- [ ] T021 [US3] Implement `GET /compliance/exports` and `POST /compliance/exports` in `zerver/views/compliance.py` and register them in `zproject/urls.py`; queue export work after transaction commit and audit the immutable accepted scope.
- [ ] T022 [US3] Implement export job inspection in `zerver/views/compliance.py` and `zproject/urls.py` for `GET /compliance/exports/{export_id}`, exposing content boundary, completeness counts/issues, and delivery status without leaking secrets.

**Checkpoint**: An accepted scope yields a reviewable archive, and no uncertain or partial corpus is represented as a complete export.

---

## Phase 6: User Story 4 - Deliver and manage exports (Priority: P2)

**Goal**: Deliver completed bundles to customer-controlled HTTPS webhooks or S3-compatible stores, support weekly schedules and retries, and provide audited short-lived downloads and lifecycle management.

**Independent Test**: Configure webhook and S3-compatible destinations, run one-time and weekly exports, force transient and permanent delivery errors, and verify delivery state, retry behavior, schedule baselines, expiry, deletion, and download-link invalidation.

### Tests for User Story 4

- [ ] T023 [P] [US4] Add destination validation, encrypted-secret storage, webhook and S3 delivery, retry/backoff, scheduled-run baseline, short-lived download, expiry, deletion, and audit tests in `zerver/tests/test_compliance_export.py`, using mocked HTTP and S3-compatible services.

### Implementation for User Story 4

- [ ] T024 [US4] Per `specs/001-compliance-export/data-model.md`, create delivery destination, delivery attempt, and scheduled export models and migration in `zerver/models/compliance.py` and `zerver/migrations/0823_compliance_destinations_and_schedules.py`; implement `Delivery destination.realm`, `Delivery destination.name`, `Delivery destination.type`, `Delivery destination.created_by`, `Delivery destination.created_at`, `Delivery destination.updated_at`, `Delivery destination.disabled_at`, `Delivery destination.non-secret connection metadata`, `Delivery destination.webhook HTTPS endpoint`, `Delivery destination.encrypted authorization secret`, `Delivery destination.S3 bucket`, `Delivery destination.S3 region`, `Delivery destination.S3 endpoint URL`, `Delivery destination.S3 object prefix`, `Delivery destination.S3 access key id`, and `Delivery destination.encrypted S3 secret access key`; implement `Delivery attempt.job`, `Delivery attempt.destination`, `Delivery attempt.attempt number`, `Delivery attempt.started_at`, `Delivery attempt.finished_at`, `Delivery attempt.state`, `Delivery attempt.transient/permanent classification`, `Delivery attempt.safe response summary`, and `Delivery attempt.retry-after timestamp`; implement `Scheduled export.realm`, `Scheduled export.matter`, `Scheduled export.created_by`, `Scheduled export.immutable scope template`, `Scheduled export.destination`, `Scheduled export.weekly cadence`, `Scheduled export.weekday`, `Scheduled export.local time`, `Scheduled export.timezone`, `Scheduled export.next_run_at`, `Scheduled export.last_successful_run`, `Scheduled export.state`, `Scheduled export.created_at`, and `Scheduled export.updated_at` with timezone/scope/destination revalidation and successful-complete-run-only baseline advancement.
- [ ] T025 [US4] Implement destination create/list/detail/update/delete APIs in `zerver/views/compliance.py`, `zerver/actions/compliance.py`, and `zproject/urls.py`; encrypt stored credentials, never return secrets, audit changes, and prevent hard deletion while a schedule or pending delivery references a destination.
- [ ] T026 [US4] Implement destination URL validation and envelope encryption in `zerver/lib/compliance_delivery.py`; require HTTPS, reject loopback/link-local/metadata targets, allow private destinations only through deployment allow-list configuration, re-resolve at send time, disable redirects, and encrypt stored bundles and destination secrets at rest.
- [ ] T027 [US4] Implement webhook completion notices with scoped short-lived fetch URLs and S3-compatible uploads in `zerver/worker/compliance_delivery.py` and `zerver/lib/compliance_delivery.py`; support customer endpoint, region, bucket, and credentials for self-hosted/on-premises targets.
- [ ] T028 [US4] Implement independent delivery state and capped exponential backoff with jitter for transient failures in `zerver/worker/compliance_delivery.py`; record each attempt and expose final outcome without marking an incomplete export delivered successfully.
- [ ] T029 [US4] Implement weekly schedule create/list/detail/update/pause/delete and due-run dispatch in `zerver/views/compliance.py`, `zerver/actions/compliance.py`, `zerver/worker/compliance_schedule.py`, and `zerver/management/commands/run_compliance_schedules.py`; create distinct run jobs, perform a complete initial run, include new or changed responsive content since the prior successful run, and advance the incremental cursor only after a successful complete run.
- [ ] T030 [US4] Implement `POST /compliance/exports/{export_id}/download`, `DELETE /compliance/exports/{export_id}`, bundle expiry, and deletion in `zerver/views/compliance.py`, `zerver/actions/compliance.py`, and `zerver/worker/compliance_expiry.py`; stream decrypted artifacts only through authorized short-lived links, apply configurable undelivered expiry defaulting to 30 days, honor delivered-bundle retention policy, and invalidate access on expiry/deletion.

**Checkpoint**: Operators can track and deliver exports to supported destinations, schedule recurring runs, and safely retrieve or remove bundles.

---

## Phase 7: User Story 5 - Review the compliance audit trail and automate workflows (Priority: P2)

**Goal**: Provide a stable exportable compliance audit trail and a revocable automation credential restricted to compliance endpoints and excluded from ordinary active-session listings.

**Independent Test**: Perform representative hold, export, delivery, download, deletion, schedule, destination, and credential actions; verify audit attribution and scope, paginate/export records, and confirm credential use cannot reach ordinary APIs or appear as an active session.

### Tests for User Story 5

- [ ] T031 [P] [US5] Add credential mint/revoke/expiry/scope, no-session-authentication, issuer attribution, audit pagination, JSON Lines export, stable cursor, and secret-redaction tests in `zerver/tests/test_compliance_export.py`.

### Implementation for User Story 5

- [ ] T032 [US5] Per `specs/001-compliance-export/data-model.md`, create the compliance automation credential model and migration in `zerver/models/compliance.py` and `zerver/migrations/0824_compliance_credentials.py`; implement `Compliance automation credential.realm`, `Compliance automation credential.issued_to`, `Compliance automation credential.credential identifier`, `Compliance automation credential.secret hash`, `Compliance automation credential.created timestamp`, `Compliance automation credential.expiry`, `Compliance automation credential.revoked timestamp`, and `Compliance automation credential.last-used timestamp`, with a fixed compliance-only permission set, one-time cleartext secret display, and no operator grant or credential mint/revoke authority.
- [ ] T033 [US5] Implement dedicated bearer authentication for compliance routes in `zerver/decorator.py` and `zerver/lib/compliance.py`; validate feature state, realm, issuer grant, expiry, and revocation, reject use outside compliance endpoints, avoid creating `UserSession` records, and attribute actions to issuer and credential.
- [ ] T034 [US5] Implement credential list/mint/revoke endpoints in `zerver/views/compliance.py`, `zerver/actions/compliance.py`, and `zproject/urls.py`; return the secret only at mint time and audit credential lifecycle events.
- [ ] T035 [US5] Implement paginated `GET /compliance/audit-log` and JSON Lines `GET /compliance/audit-log/export` in `zerver/views/compliance.py` and `zproject/urls.py`; use stable timestamp/id cursors and include actor, matter, scope, destination, outcome, and timestamp while omitting secrets and signed URLs.
- [ ] T036 [US5] Ensure role, hold, export, delivery, download, deletion, schedule, destination, credential, and audit-export transitions append audit records through `zerver/actions/compliance.py` and the corresponding worker modules; preserve records independently of operator/custodian deletion and bundle expiry.

**Checkpoint**: Auditors can retrieve/export attributable immutable records, and automation credentials remain narrowly scoped and absent from normal sessions.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete public documentation, operational guidance, and end-to-end verification across all stories.

- [ ] T037 [P] Document all contract endpoints, request/response shapes, feature gating, authorization, and error outcomes in `zerver/openapi/zulip.yaml` and `api_docs/compliance.md`; create the generated API changelog entry under `api_docs/unmerged.d/ZF-XXXXXX.md` with `tools/create-api-changelog` and link the OpenAPI changes to the same feature level.
- [ ] T038 [P] Update `docs/production/export-and-import.md` with compliance archive handling, bundle lifecycle, private/on-premises destination configuration, and the distinction from ordinary realm exports.
- [ ] T039 Run the scenarios in `specs/001-compliance-export/quickstart.md` against focused backend tests, then run `./tools/lint` on changed backend, migration, and API documentation files; add representative large-organization load verification before rollout without inventing unsupported corpus-size limits.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes the deployment flag and can start immediately.
- **Foundational (Phase 2)**: Depends on T001; shared authorization and audit support blocks all user stories.
- **User Stories (Phases 3–7)**: Depend on the foundational phase. US2, US3, US4, and US5 use the operator, custodian, audit, and authorization primitives established earlier.
- **Polish (Phase 8)**: Depends on the implementation stories being complete; documentation tasks T037 and T038 can be prepared in parallel after the contract and behavior are stable.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; introduces operator grants and stable custodian identities used by other stories.
- **US2 (P1)**: Starts after US1; depends on custodian identity and compliance authorization.
- **US3 (P1)**: Starts after US1; uses custodian identity and authorization. It can proceed in parallel with US2 after US1, though its migration follows the US2 migration in the sequence shown here.
- **US4 (P2)**: Depends on US3 export jobs and bundles so delivery, schedules, download, and deletion operate on generated artifacts.
- **US5 (P2)**: Depends on the shared audit model/helper and US1 operator auth; credential/auth work can be prepared alongside US4, while its migration follows the US4 migration in the sequence shown here and full audit coverage verification follows all stories.

### Within Each User Story

- Complete its test tasks before implementation and verify tests fail for the missing behavior.
- Create/update its models and migration before actions and endpoints that use them.
- Complete core processing before delivery, schedule, or lifecycle integration.
- Preserve audit attribution at each state transition; do not defer all audit behavior to the final phase.

### Parallel Opportunities

- T002's tests can be authored alongside T003's model and T004's helper work; T004 itself depends on T003's audit model.
- After US1, US2 and US3 test/model/implementation work can proceed in parallel where migration sequencing permits; retention changes in US2 are independent of scoped archive work in US3.
- In US4, destination validation/encryption (T026) can proceed alongside scheduler implementation (T029) after model/API contracts are established; webhook/S3 delivery (T027) and retry handling (T028) are sequentially dependent.
- US5 credential and audit API work can proceed alongside US4 after the foundational audit model and US1 authorization exist; its migration follows the US4 migration.
- T037 and T038 are independent documentation updates after endpoint behavior is settled.

## Parallel Example: User Story 3

```bash
# Once US1 is complete, these independent US3 tasks can start in parallel:
Task: "Add scoped export validation and request-time scope snapshotting in zerver/lib/compliance_export.py"
Task: "Add export fidelity and completeness tests in zerver/tests/test_compliance_export.py"

# After export job and bundle models exist, implementation can split by file:
Task: "Implement chunked archive processing in zerver/worker/compliance_export.py"
Task: "Implement the versioned archive/import path in zerver/lib/import_realm.py"
```

## Parallel Example: User Story 1

```bash
# After shared feature-gate and audit primitives are ready, these separate files can be prepared together:
Task: "Add owner grant/revoke and least-privilege tests in zerver/tests/test_compliance_export.py"
Task: "Create operator and custodian models in zerver/models/compliance.py"
```

## Parallel Example: User Story 2

```bash
# After the hold schema is in place, these separate lifecycle files can be handled concurrently:
Task: "Update message deletion and archive vacuum protection in zerver/lib/retention.py"
Task: "Update attachment cleanup protection in zerver/lib/attachments.py"
```

## Parallel Example: User Story 4

```bash
# After US3 produces export bundles and destination models are available:
Task: "Implement safe endpoint validation and encryption in zerver/lib/compliance_delivery.py"
Task: "Implement weekly schedule dispatch and successful-run baselines in zerver/worker/compliance_schedule.py"
```

## Parallel Example: User Story 5

```bash
# After shared audit and operator foundations are ready:
Task: "Add credential and audit API tests in zerver/tests/test_compliance_export.py"
Task: "Create compliance automation credential model in zerver/models/compliance.py"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3: owner-managed least-privilege operator grants.
3. Validate grant/revoke, feature gating, and denial of ordinary administration.
4. Continue with US2 and US3 as the minimum preservation and eDiscovery capability; US1 alone is an authorization foundation, not the customer-facing compliance MVP.

### Incremental Delivery

1. Complete setup and shared authorization/audit foundations.
2. Add US1 to establish least-privilege operator access.
3. Add US2 and US3 to provide evidence preservation and complete scoped exports.
4. Add US4 for delivery, schedules, and bundle lifecycle.
5. Add US5 for audit review/export and compliance-only automation.

### Parallel Team Strategy

1. Complete Phase 1 and shared foundations together.
2. Complete US1 before parallel story work.
3. Split US2 preservation and US3 archive generation across separate modules after US1.
4. Start US5 credential/audit API work after the shared audit and operator foundations; start US4 after US3's job/bundle model and processing contract are available.
5. Complete cross-cutting audit verification and documentation after all behaviors are integrated.

## Notes

- Every executable task uses the required checkbox, sequential ID, applicable parallel marker/story label, and explicit file path.
- `[P]` is used only where tasks can change separate files without waiting on unfinished dependencies.
- Task-specific field constraints are sourced from `specs/001-compliance-export/data-model.md` in the implementing task for each constrained entity.
- The feature introduces sensitive retention, export, credential, and destination behavior; implementation should follow the security and migration boundaries in `plan.md` and `research.md`.
