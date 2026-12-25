# Tasks: Vault workspace export, backup and migration

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [HTTP contract](contracts/api.md), [bundle profile](contracts/bundle.md) and [validation](quickstart.md).

Paths start at repository root. [P] marks independent work within a ready group. Add COPYRIGHT.txt headers to new Python and TypeScript files. Field citations use the model table's record names and prose fields normalized to snake_case. Destination and delivery, Import session mappings and Audit and outbox use separate record names for each component.

## Phase 1: Setup

- [ ] T001 Pin the AWS Encryption SDK and required keyring support with uv 0.12.21 in apps/api/pyproject.toml and regenerate apps/api/uv.lock. Verify Python 3.12 imports.
- [ ] T002 [P] Prepare enabled and disabled tenants, distinct actors, controllable time, private storage, KMS, quota, Grants and audit doubles in apps/api/plane/tests/conftest.py for the Vault suites.
- [ ] T003 [P] Define typed job, error, archive, schedule, delivery and restore response interfaces from contracts/api.md in packages/types/src/vault.ts and export through packages/types/src/index.ts.

## Phase 2: Foundational prerequisites

- [ ] T004 Start the durable schema in apps/api/plane/db/models/vault.py and apps/api/plane/db/models/__init__.py with model-wide UUID, UTC, ownership, lifecycle, uniqueness and cascade rules. Implement data-model.md fields for configuration and execution in the following field groups.
  - [data-model.md](data-model.md) — `VaultConfig.id`, `VaultConfig.workspace`, `VaultConfig.enabled_cohort`, `VaultConfig.quota_account`, `VaultConfig.current_workspace_key_version`, `VaultConfig.wrapped_copies`, `VaultConfig.historical_versions`
  - [data-model.md](data-model.md) — `Job.id`, `Job.workspace`, `Job.clone_reservation`, `Job.actor`, `Job.kind`, `Job.idempotency_key`, `Job.schedule`, `Job.due_time`, `Job.progress`, `Job.safe_error_code`, `Job.lease_deadline`, `Job.attempt_token`, `Job.payload_fingerprint`, `Job.status`
- [ ] T005 Complete archive, scheduling and recovery tables and indexes in apps/api/plane/db/models/vault.py using these data-model.md definitions.
  - [data-model.md](data-model.md) — `Archive.id`, `Archive.source_job`, `Archive.workspace`, `Archive.object_key`, `Archive.object_version`, `Archive.byte_size`, `Archive.manifest_digest`, `Archive.custody_version`, `Archive.completion`, `Archive.expiry`, `Archive.deletion_state`
  - [data-model.md](data-model.md) — `Capability.id`, `Capability.archive`, `Capability.encrypted_token`, `Capability.lookup_hash`, `Capability.issued`, `Capability.expires`
  - [data-model.md](data-model.md) — `Schedule.id`, `Schedule.workspace`, `Schedule.creator`, `Schedule.cron`, `Schedule.retention_days`, `Schedule.destination`, `Schedule.paused`, `Schedule.next_due`, `Schedule.last_outcome`
  - [data-model.md](data-model.md) — `Destination.id`, `Destination.workspace`, `Destination.endpoint`, `Destination.version`, `Destination.type`, `Destination.bucket`, `Destination.prefix`, `Destination.encrypted_credential_reference`
  - [data-model.md](data-model.md) — `Delivery.id`, `Delivery.archive`, `Delivery.destination_version`, `Delivery.attempt_count`, `Delivery.receipt`, `Delivery.safe_failure`, `Delivery.retry_time`, `Delivery.state`
  - [data-model.md](data-model.md) — `RecoveryRequest.id`, `RecoveryRequest.workspace`, `RecoveryRequest.archive_digest`, `RecoveryRequest.customer_evidence_reference`, `RecoveryRequest.reason`, `RecoveryRequest.operator`, `RecoveryRequest.approver`, `RecoveryRequest.expiry`, `RecoveryRequest.outcome`, `RecoveryRequest.recipient`
- [ ] T006 Complete staging, throttling and event tables in apps/api/plane/db/models/vault.py using these data-model.md definitions.
  - [data-model.md](data-model.md) — `ImportSession.id`, `ImportSession.job`, `ImportSession.mode`, `ImportSession.source_digest`, `ImportSession.encrypted_locator`, `ImportSession.private_upload_handle`, `ImportSession.target`, `ImportSession.normalized_slug_reservation`, `ImportSession.trust_receipt`, `ImportSession.evaluation_time`, `ImportSession.result_counts`
  - [data-model.md](data-model.md) — `ImportMapping.id`, `ImportMapping.session`, `ImportMapping.entity_type`, `ImportMapping.source_id`, `ImportMapping.target_id`, `ImportMapping.staged_row`, `ImportMapping.pending_grants`, `ImportMapping.immutable_file_handle`
  - [data-model.md](data-model.md) — `FetchAttempt.id`, `FetchAttempt.operator`, `FetchAttempt.target`, `FetchAttempt.start_time`, `FetchAttempt.active_lease`
  - [data-model.md](data-model.md) — `Audit.id`, `Audit.event_id`, `Audit.workspace`, `Audit.actor`, `Audit.job`, `Audit.timestamp`, `Audit.action`, `Audit.sanitized_path`, `Audit.sanitized_query`, `Audit.result`, `Audit.reason_code`
  - [data-model.md](data-model.md) — `Outbox.id`, `Outbox.event`, `Outbox.receiver`, `Outbox.retry_state`
- [ ] T007 From apps/api run uv run python manage.py makemigrations db -n vault and verify apps/api/plane/db/migrations/ and generated apps/api/migrations_lockfile.txt together against a clean database.
- [ ] T008 [P] Implement cohort gates, fail-closed adapter readiness, session/CSRF enforcement, scoped lookup and shared action checks for views and workers in apps/api/plane/utils/vault/policy.py per contracts/api.md.
- [ ] T009 [P] Implement transactional submission, fingerprint replay/conflict, post-commit dispatch, missed-send sweep, heartbeat, fenced progress/publication and bounded stale-attempt recovery in apps/api/plane/utils/vault/jobs.py and register tasks in apps/api/plane/bgtasks/vault.py and apps/api/plane/celery.py.
- [ ] T010 [P] Implement immutable sanitized audit records including denied requests, query allowlisting, secret-safe errors and transactional receiver retries in apps/api/plane/utils/vault/audit.py.
- [ ] T011 [P] Implement shared controlled HTTPS transport in apps/api/plane/utils/vault/transport.py following research.md for all DNS answers, pinned dial, peer/TLS checks, proxies, retries and redirect policy. Cover mixed and changing answers, mapped addresses and origin changes with fake connections in apps/api/plane/tests/unit/vault/test_transport.py.

**Checkpoint** Verify schema installation, adapter gating and worker registration before story work.

## Phase 3: User Story 1 – Export and retrieve a workspace (P1, MVP)

**Goal** Deliver one verified snapshot with accountable member access.

**Independent test** Race two starts, interrupt a worker, reopen history and compare recovered live inventory. Check two-device reuse, expiry, revoked membership and failed attachment handling.

### Tests

- [ ] T012 [P] [US1] Cover HTTP status codes, concurrent submission and issuance, status without renewal, range reads, expiry, foreign and revoked access, redaction, webhook replay and unchanged legacy exports in apps/api/plane/tests/contract/vault/test_exports.py.
- [ ] T013 [P] [US1] Classify every workspace model and verify v2 payloads, digests, transitive deletion and embedded edges against golden inventory in apps/api/plane/tests/contract/vault/test_bundle_writer.py.
- [ ] T014 [P] [US1] Exercise both custody routes, rotation, approval denial and replay, lost dispatch, stale workers, quota and file failures, orphan cleanup and atomic success in apps/api/plane/tests/smoke/vault/test_snapshot.py.
- [ ] T015 [P] [US1] Cover role visibility, backoff, navigation, workspace reset and failure guidance in apps/web/store/vault.test.ts.

### Implementation

- [ ] T016 [P] [US1] Build live content and relationship registry, operational exclusions, ownership traversal, optional edge cleanup and repeatable-read batched extraction with pinned file versions in apps/api/plane/utils/vault/inventory.py.
- [ ] T017 [P] [US1] Implement independent KMS wraps, historical key lookup, memory-only per-bundle custody and signing in apps/api/plane/utils/vault/custody.py and authenticated evidence, approval, audit and recipient-bound redemption in apps/api/plane/app/views/vault/recovery.py.
- [ ] T018 [US1] Stream the complete signed v2 ZIP64 profile through authenticated SDK frames into private workspace multipart staging in apps/api/plane/utils/vault/bundle.py. Apply plan.md batch defaults and verify parts and final object.
- [ ] T019 [US1] Connect snapshot workers in apps/api/plane/bgtasks/vault.py to manual contention handling, fresh snapshot retries, quota reservation/extension, atomic publication and signed export.completed outbox delivery through controlled transport. Reap abandoned uploads and reservations.
- [ ] T020 [US1] Implement clock-based retention, capability invalidation, exact-version deletion, confirmed quota release and audited reconciliation in apps/api/plane/utils/vault/retention.py and schedule cleanup in apps/api/plane/celery.py.
- [ ] T021 [US1] Implement locked shared capability reuse and replacement, private read-only GET/HEAD range gateway and issuance/download audit in apps/api/plane/app/views/vault/download.py. Redact bearer paths in apps/api/plane/utils/vault/audit.py and ingress configuration in apps/proxy/Caddyfile.ce and apps/proxy/Caddyfile.aio.ce.
- [ ] T022 [US1] Wire recovery, gateway, export POST, paginated jobs, detail and download routes in apps/api/plane/app/urls/vault.py and apps/api/plane/app/urls/__init__.py with thin apps/api/plane/app/views/vault/exports.py and conditional safe fields and response headers in apps/api/plane/app/serializers/vault.py.
- [ ] T023 [US1] Implement typed submission, resumable polling, download and sensitive state reset in apps/web/services/vault.service.ts and apps/web/store/vault.ts. Mount gated Propel controls, history, remediation and toast feedback alongside legacy exports in apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx.

## Phase 4: User Story 2 – Keep nightly recovery copies (P2)

**Goal** Automate retained backups and optional customer delivery.

**Independent test** Simulate nightly runs during manual export, interrupt delivery, retry identical bytes and advance through expiry while paused. Verify newer and customer copies survive.

### Tests

- [ ] T024 [P] [US2] Test admin-only schedule and destination list, create and update within contracts/api.md, invalid inputs, masking, omitted credentials and independent retry responses in apps/api/plane/tests/contract/vault/test_schedules.py.
- [ ] T025 [P] [US2] Exercise duplicate ticks, pause/resume, captured retention, usage, failed removal reconciliation and all four delivery adapters under outage in apps/api/plane/tests/smoke/vault/test_backups.py.
- [ ] T026 [P] [US2] Test UTC validation, masked edits and separate retry status in apps/web/components/vault/backups.test.tsx.

### Implementation

- [ ] T027 [P] [US2] Implement Beat cron validation, future occurrence calculation, pause/resume and atomic due claims independent of manual jobs in apps/api/plane/utils/vault/schedules.py.
- [ ] T028 [P] [US2] Implement versioned secret storage and authenticated S3, GCS XML, custom bucket and HTTPS PUT adapters with controlled transport, stable retry keys and receipts in apps/api/plane/utils/vault/delivery.py.
- [ ] T029 [US2] Register due sweeps and delivery retries in apps/api/plane/celery.py and apps/api/plane/bgtasks/vault.py. Capture retention and destination at claim, reuse snapshot publication and retain separate delivery outcomes without extending expiry.
- [ ] T030 [US2] Implement schedule, destination and delivery retry endpoints with usage, expiry, history and masked responses in apps/api/plane/app/views/vault/backups.py, apps/api/plane/app/serializers/vault.py and apps/api/plane/app/urls/vault.py.
- [ ] T031 [US2] Connect admin cron, retention, pause/resume, next run, history, usage, destination and retry controls in apps/web/components/vault/backups.tsx through apps/web/services/vault.service.ts and mount on apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx.

## Phase 5: User Story 3 – Clone a template (P3)

**Goal** Restore an authorized upload into a new workspace using a reusable validation and publication pipeline.

**Independent test** Clone both fixture versions twice. Compare disjoint IDs, links, file hashes, caller administration and grants. Force a slug race and rollback and verify no visible changes or invitations.

### Tests

- [ ] T032 [P] [US3] Build signed v1/v2 fixtures and rejection cases for every integrity, path, expansion, schema and instruction rule in contracts/bundle.md in apps/api/plane/tests/contract/vault/test_bundle_reader.py.
- [ ] T033 [P] [US3] Verify deterministic directives, typed helpers, protected aliases, graph cycles and static/runtime budgets in apps/api/plane/tests/unit/vault/test_transform.py.
- [ ] T034 [P] [US3] Test clone POST and caller-only status, eligibility, entitlement, slug races and replay in apps/api/plane/tests/contract/vault/test_clones.py.
- [ ] T035 [P] [US3] Compare two full clones, deferred access, verified acceptance, rollback and crash replay in apps/api/plane/tests/smoke/vault/test_clone.py.
- [ ] T036 [P] [US3] Exercise upload validation, conflicts and result counts in apps/web/components/vault/clone.test.tsx.

### Implementation

- [ ] T037 [P] [US3] Implement bounded encrypted input staging, authorized decryption, enrolled signature/context checks, strict entry/path validation, streamed limits and all digest checks before transformation in apps/api/plane/utils/vault/reader.py per contracts/bundle.md.
- [ ] T038 [P] [US3] Implement registered v1 conversion, whole-tree validation and ordered typed interpreter for every directive and built-in in contracts/bundle.md in apps/api/plane/utils/vault/transform.py. Persist deterministic values and enforce helper limits and protected fields through aliases.
- [ ] T039 [P] [US3] Implement verified email and trusted issuer matching, transactional Grants policy, pending invitations and verified deferred assignment in apps/api/plane/utils/vault/identity.py and apps/api/plane/app/views/workspace/invite.py.
- [ ] T040 [US3] Stage validated active rows, fresh owned IDs, join and embedded reference maps and exclusive private target assets in apps/api/plane/utils/vault/restore.py. Reject foreign, deleted, ambiguous or incomplete graphs.
- [ ] T041 [US3] Implement locked final rechecks, workspace and caller-admin creation first, ordered inserts, deferred edges, file publication, invitation outbox, counts and replay in apps/api/plane/utils/vault/publish.py. Suppress premature side effects and clean failed staging separately in apps/api/plane/bgtasks/vault.py.
- [ ] T042 [US3] Wire authenticated clone upload and caller-only status in apps/api/plane/app/views/vault/clones.py and apps/api/plane/app/urls/vault.py. Check creation and source rights before ingestion, reserve normalized slug, audit outcomes and dispatch restore.
- [ ] T043 [US3] Add creation entry, name, slug, upload, authorization, progress, conflict and result UI in apps/web/app/(all)/create-workspace/page.tsx and apps/web/components/vault/clone.tsx using apps/web/services/vault.service.ts.

## Phase 6: User Story 4 – Migrate between instances (P3)

**Goal** Preserve source IDs in an existing target and enable authorized remote sources for both modes.

**Independent test** Import earlier and current archives by upload and HTTPS into separate targets. Compare golden content, identities and unchanged unrelated rows. Verify denied starts fetch nothing and late failures publish nothing.

### Tests

- [ ] T044 [P] [US4] Test imports and clone URL contracts, exclusive source selection, rights before retrieval, rolling windows, lease expiry, concurrency and retry headers in apps/api/plane/tests/contract/vault/test_imports.py.
- [ ] T045 [P] [US4] Exercise two-instance trust and recipient binding, both modes and sources, ID and natural-key collisions including deleted rows, revoked authority, identity conflicts, rollback and duplicate completion in apps/api/plane/tests/smoke/vault/test_migration.py.
- [ ] T046 [P] [US4] Test source switching, throttling feedback, conflict summaries and results in apps/web/components/vault/import.test.tsx.

### Implementation

- [ ] T047 [P] [US4] Implement authenticated enrolled-target bundle key rewrapping and trust receipts scoped to source, archive and recipient in apps/api/plane/utils/vault/transfer.py and apps/api/plane/app/views/vault/transfer.py. Keep target permission independent.
- [ ] T048 [P] [US4] Implement operator-first rolling reservations, target limits, clone exception, latest blocking deadline, lease renewal/cancellation and bounded HTTPS retrieval via controlled transport in apps/api/plane/utils/vault/fetch.py.
- [ ] T049 [US4] Extend apps/api/plane/utils/vault/restore.py and apps/api/plane/utils/vault/publish.py for preserved owned IDs, target root mapping, no overwrite, preflight and locked conflict checks, current settings rights and identity/grant revalidation.
- [ ] T050 [US4] Register transfer and import routes in apps/api/plane/app/urls/vault.py and implement audited admin submission and operator-only detail in apps/api/plane/app/views/vault/imports.py. Share upload-or-URL validation with apps/api/plane/app/views/vault/clones.py and enqueue only after authorization and applicable reservations. Return contract retry metadata.
- [ ] T051 [US4] Connect both modes to trusted transfer and fetch workers in apps/api/plane/bgtasks/vault.py with encrypted locator handling, lease release on every exit and the same validation and atomic publication pipeline.
- [ ] T052 [US4] Add shared source selector, migration settings form, retry time, outcomes and conflicts in apps/web/components/vault/import.tsx and apps/web/components/vault/clone.tsx via apps/web/services/vault.service.ts. Mount in apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx.

## Phase 7: Polish & cross-cutting concerns

- [ ] T053 [P] Use the translate skill for Vault strings in packages/i18n/src/locales/en/common.json and matching locale files, wire all apps/web/components/vault/ controls and run pnpm --filter=@plane/i18n sync:check.
- [ ] T054 [P] Benchmark the fixed 100,000-issue fixture in apps/api/plane/tests/smoke/vault/test_scale.py per specs/001-workspace-vault/quickstart.md. Record queue, attachment volume, transaction age and peak RSS and tune through verified readiness under 20 minutes.
- [ ] T055 Run all commands and browser scenarios in specs/001-workspace-vault/quickstart.md against signed partner fixtures. Record nonempty suite results, zero fidelity/access defects, deadline compliance and five of six unaided admin successes in specs/001-workspace-vault/validation.md.
- [ ] T056 Document adapter readiness, partner → self-managed 1.11 → Cloud gates, rollback publication pause, continued cleanup/audit and key retention in specs/001-workspace-vault/quickstart.md. Define and schedule the day-90 distinct enabled enterprise activation check against SC-001 in specs/001-workspace-vault/validation.md.

## Dependencies & execution order

Setup → Foundation → US1 → {US2, US3} → Polish. US3 → US4 → Polish. US4 can proceed independently of US2. Complete all stories before final validation. T004 starts the schema and T005–T006 finish it before migration. Run T008–T011 together after T007. Write story tests first, then implement and rerun through the independent checkpoint. Serialize edits to shared routing, workers, service and settings files.

## Parallel examples

- US1 runs T012–T015 together, then T016 with T017.
- US2 runs T024–T026 together, then T027 with T028.
- US3 runs T032–T036 together, then T037–T039 together.
- US4 runs T044–T046 together, then T047 with T048.

## Implementation strategy

Validate the US1 MVP in isolation before enabling scheduled work. Add managed backups and delivery next. Prove upload cloning before enabling existing-target writes and remote retrieval. Keep each increment gated until its acceptance checks pass. Apply localization and repository checks to each increment before release.
