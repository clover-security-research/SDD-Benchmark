---
description: "Implementation checklist for workspace Vault"
---

# Tasks: Vault workspace export, backup and migration

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [HTTP](contracts/api.md), [archive](contracts/archive.md) and [validation guide](quickstart.md).

**Format and paths** IDs follow execution order. [P] identifies independent work within a ready group. Paths start at repository root. Model citations use the table's entity and prose field names. Apply COPYRIGHT.txt to new source and test files. Write the specified validation suites before their implementations and run them at each checkpoint. Use the translate skill for locale changes and keep every locale synchronized.

## Phase 1: Setup

- [X] T001 Prepare the disposable stack and controlled providers in specs/001-workspace-vault/quickstart.md using ./setup.sh and docker-compose-test.yml. Confirm exact uv and pnpm tooling.
- [X] T002 [P] Pin a maintained five-field cron parser and required managed key bindings with uv in apps/api/pyproject.toml and apps/api/uv.lock.
- [X] T003 [P] Build reusable tenant, identity, linked live/deleted inventory, simulated clock, DNS, storage, key and event sink fixtures in apps/api/plane/tests/conftest.py.

## Phase 2: Foundational prerequisites

**Gate** Complete shared persistence, authorization, dispatch and transport before story work. Keep producers disabled.

- [X] T004 [P] Cover concurrent admission, stale leases, outbox replay, inactive members and stale Grants decisions in apps/api/plane/tests/unit/test_vault_core.py.
- [X] T005 [P] Exercise the customer transfer contract with controlled DNS, mixed answers, peer changes, redirects, retries, multipart requests and credential isolation in apps/api/plane/tests/contract/test_vault_transport.py.
- [X] T006 Define shared Django models, relations, indexes and constraints in apps/api/plane/db/models/vault.py and export through apps/api/plane/db/models/__init__.py per data-model.md `Vault entitlement.workspace`, `Vault entitlement.enabled flag`, `Vault entitlement.key reference`, `Vault entitlement.policy revision`, `Job.kind`, `Job.owning workspace`, `Job.proposed clone slug`, `Job.actor`, `Job.schedule`, `Job.due time`, `Job.progress phase`, `Job.processed`, `Job.total`, `Job.lease token`, `Job.heartbeat`, `Job.safe error code`, `Job.item`, `Job.timestamps`, `Job.result counts` and the Job lifecycle.
- [X] T007 Add snapshot and event persistence in apps/api/plane/db/models/vault.py per data-model.md `Archive.successful export`, `Archive.source workspace`, `Archive.object key`, `Archive.version`, `Archive.length`, `Archive.digest`, `Archive.key IDs`, `Archive.completion`, `Archive.expiry`, `Archive.deletion timestamps`, `Archive.encrypted GET URL`, `Archive.fixed expiry`, `Audit and outbox.actor/service`, `Audit and outbox.workspace`, `Audit and outbox.job`, `Audit and outbox.archive`, `Audit and outbox.action`, `Audit and outbox.time`, `Audit and outbox.safe path/query`, `Audit and outbox.reason`, `Audit and outbox.approval ID`, `Audit and outbox.outcome`, `Audit and outbox.event`, `Audit and outbox.recipient`, `Audit and outbox.retry time` and `Audit and outbox.acknowledgement`.
- [X] T008 Complete occurrence and delivery schema including immutable run snapshots in apps/api/plane/db/models/vault.py per data-model.md `Schedule.workspace`, `Schedule.cron`, `Schedule.next UTC instant`, `Schedule.retention`, `Schedule.destination revision`, `Schedule.paused`, `Schedule.removed timestamps`, `Destination revision.workspace`, `Destination revision.kind`, `Destination revision.HTTPS endpoint`, `Destination revision.bucket`, `Destination revision.region`, `Destination revision.encrypted secret reference`, `Destination revision.revision`, `Delivery.archive`, `Delivery.destination revision`, `Delivery.state` (pending through failed), `Delivery.attempts`, `Delivery.safe reason`, `Delivery.receipt`, `Delivery.remote object name` and `Delivery.idempotency key`.
- [X] T009 Add restore tables and uniqueness safeguards in apps/api/plane/db/models/vault.py per data-model.md `URL start.operator`, `URL start.existing target`, `URL start.job`, `URL start.admission time`, `Import staging.source type/ID`, `Import staging.normalized payload`, `Import staging.target ID`, `Import staging.edge list`, `Import staging.relative path`, `Import staging.digest`, `Import staging.private object version`, `Identity and grants.source member`, `Identity and grants.User`, `Identity and grants.WorkspaceMemberInvite`, `Identity and grants.custom role definitions`, `Identity and grants.resource/action grants` and `Identity and grants.pending invite grants`.
- [X] T010 Generate and inspect the additive migration under apps/api/plane/db/migrations/ with uv run python manage.py makemigrations db -n workspace_vault from apps/api. Include generated apps/api/migrations_lockfile.txt and check for drift.
- [X] T011 [P] Implement active membership, entitlement, admin role 20, creator policy and fail-closed local/external Grants decisions in apps/api/plane/app/permissions/vault.py and apps/api/plane/utils/vault/grants.py.
- [X] T012 [P] Implement transactional enqueue, token claims, batch progress, fenced completion, safe failure, stale sweeps and durable retry dispatch in apps/api/plane/utils/vault/jobs.py and apps/api/plane/bgtasks/vault_jobs.py. Register periodic work in apps/api/plane/celery.py.
- [X] T013 [P] Implement bounded HTTPS GET and PUT with validated public peer pinning and per-request checks from contracts/api.md in apps/api/plane/utils/vault/transport.py. Require T005 to pass.
- [X] T014 [P] Implement append-only sanitized events, query allowlisting and log/trace redaction for requests, redirects and provider errors in apps/api/plane/utils/vault/audit.py and apps/api/plane/settings/common.py.
- [X] T015 [P] Define strict contract types in packages/types/src/vault.ts and packages/types/src/index.ts. Wire session/CSRF requests and tenant-scoped MobX state with polling cancellation in apps/web/services/vault.service.ts, apps/web/store/vault.store.ts and apps/web/store/root.store.ts.

## Phase 3: User Story 1 - Take a portable copy (P1, MVP)

**Goal** Admins export once and members resume protected downloads.

**Independent test** Race starts, compare decrypted inventory to live fixtures, resume across sessions and check expiry, denied requests, audit entries and one logical webhook.

### Tests

- [X] T016 [P] [US1] Cover export routes, authentication, CSRF, no-store, workspace isolation, races, polling, Range, revocation, fixed leases and audit/webhook payloads in apps/api/plane/tests/contract/test_vault_exports.py.
- [X] T017 [P] [US1] Check signed v2 wire format, both wrapping routes, manifest hashes, multipart interruption and quotas in apps/api/plane/tests/contract/test_vault_archive.py.
- [X] T018 [P] [US1] Classify every scoped model and verify parent-chain exclusions, joins, embedded links and missing assets in apps/api/plane/tests/unit/test_vault_inventory.py.
- [X] T019 [P] [US1] Exercise crash recovery, manual retry, webhook replay, cleanup and byte accounting in apps/api/plane/tests/smoke/test_vault_export.py.
- [X] T020 [P] [US1] Cover member navigation, admin actions, overlap, progress and retry states in apps/web/components/vault/exports.test.tsx.

### Implementation

- [X] T021 [P] [US1] Register portable models and explicit exclusions in apps/api/plane/utils/vault/inventory.py. Stage ordered repeatable-read keyset batches, live references and immutable asset versions before network transfer.
- [X] T022 [P] [US1] Implement managed per-archive key generation, dual wrapping, issuer signing and encrypted link storage in apps/api/plane/utils/vault/keys.py using contracts/archive.md.
- [X] T023 [US1] Stream hashed NDJSON, relationships, verified assets and signed manifest through bounded authenticated v2 frames in apps/api/plane/utils/vault/writer.py. Finalize private multipart storage and abort incomplete writes in apps/api/plane/utils/vault/storage.py.
- [X] T024 [US1] Recheck entitlement and authority, run the pipeline and atomically commit fenced success, usage, expiry and signed export.completed outbox in apps/api/plane/bgtasks/vault_export.py. Retry configured recipients with stable event IDs.
- [X] T025 [US1] Enforce lifecycle cutoffs, retry object deletion, reconcile abandoned uploads and debit usage only after deletion in apps/api/plane/bgtasks/vault_cleanup.py and apps/api/plane/celery.py.
- [X] T026 [US1] Implement atomic manual start with winning job on conflict, member list/detail, locked signed GET reuse, download redirects and admin audit pagination in apps/api/plane/app/views/vault/exports.py and apps/api/plane/app/serializers/vault.py. Audit issuance and all requests including denials. Register apps/api/plane/app/urls/vault.py in apps/api/plane/app/urls/__init__.py alongside existing exports.
- [X] T027 [US1] Add a member-accessible Vault entry outside the admin guard in apps/web/app/(all)/[workspaceSlug]/layout.tsx and reuse the panel in apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx and apps/web/components/vault/exports.tsx. Preserve legacy controls, gate admin actions/history, show progress, resumable downloads and remedies. Add copy in packages/i18n/src/locales/en/common.json and synchronize locales.

## Phase 4: User Story 2 - Keep nightly backups (P2)

**Goal** Admins manage recurring protection and distinguish managed success from customer delivery.

**Independent test** Simulate 31 daily runs with duplicate ticks. Expect 30 managed and 31 customer objects, correct usage and accessible managed results after skipped or rejected delivery.

### Tests

- [X] T028 [P] [US2] Cover schedule, history and destination contracts including validation, revision changes, redaction and deletion rules in apps/api/plane/tests/contract/test_vault_schedules.py.
- [X] T029 [P] [US2] Validate signed provider requests, HTTPS headers, completion, retries and prohibited peer changes across all four adapters in apps/api/plane/tests/contract/test_vault_delivery.py.
- [X] T030 [P] [US2] Test UTC cron semantics, missed ticks, pause, retention and concurrent manual runs in apps/api/plane/tests/unit/test_vault_schedule.py. Run the 31-day inventory scenario in apps/api/plane/tests/smoke/test_vault_backups.py.
- [X] T031 [P] [US2] Check UTC preview, write-only rotation and separate delivery states in apps/web/components/vault/backups.test.tsx.

### Implementation

- [X] T032 [P] [US2] Implement five-field UTC validation, day-field OR semantics, preview, skip-locked bounded catch-up and durable occurrence snapshots in apps/api/plane/utils/vault/schedules.py.
- [X] T033 [P] [US2] Implement encrypted revision rotation, origin replacement checks and pending revision retention in apps/api/plane/utils/vault/destinations.py. Add botocore S3/compatible, GCS XML HMAC and HTTPS PUT adapters using shared transport in apps/api/plane/utils/vault/delivery.py.
- [X] T034 [US2] Register minute ticks in apps/api/plane/celery.py and apps/api/plane/bgtasks/vault_backups.py. Apply snapshot expiry in apps/api/plane/bgtasks/vault_export.py and dispatch independent idempotent deliveries after commit with receipts, bounded retries, aborts and safe failure history.
- [X] T035 [US2] Expose admin schedule and destination CRUD, pause and paginated run outcomes per HTTP contract in apps/api/plane/app/views/vault/schedules.py, apps/api/plane/app/serializers/vault_schedules.py and apps/api/plane/app/urls/vault.py.
- [X] T036 [US2] Connect scheduling, destination replacement and managed expiry/delivery history to apps/web/components/vault/backups.tsx and apps/web/components/vault/exports.tsx through apps/web/store/vault.store.ts and apps/web/services/vault.service.ts. Synchronize packages/i18n/src/locales/en/common.json across locales.

## Phase 5: User Story 3 - Clone a template (P2)

**Goal** Create independent workspaces through a reusable validated importer.

**Independent test** Clone twice by file and URL. Compare disjoint IDs, cyclic and embedded links, caller ownership, grants and asset hashes. Reject an occupied slug without changes.

### Tests

- [X] T037 [P] [US3] Cover absolute clone/status routes, creator policy, context membership, input exclusivity, recovery approval and operator-wide URL limits in apps/api/plane/tests/contract/test_vault_clones.py.
- [X] T038 [P] [US3] Test archive reader trust, framing, malformed inventories, path aliases, quotas and integrity before conversion in apps/api/plane/tests/contract/test_vault_reader.py.
- [X] T039 [P] [US3] Cover all directive operations, helper limits, deterministic retries, forbidden outputs and invalid intermediate values in apps/api/plane/tests/unit/test_vault_conversions.py.
- [X] T040 [P] [US3] Check identity disagreement, disabled accounts, delegation and verified invite acceptance in apps/api/plane/tests/unit/test_vault_grants.py. Exercise double cloning, slug races and interrupted publication in apps/api/plane/tests/smoke/test_vault_clone.py.
- [X] T041 [P] [US3] Test source selection, creation authority, recovery fields, retry timing and result counts in apps/web/components/vault/clone.test.tsx.

### Implementation

- [X] T042 [P] [US3] Implement independent source access, managed unwrap and actor/archive-bound approved recovery with durable attempt and outcome audit in apps/api/plane/utils/vault/recovery.py.
- [X] T043 [P] [US3] Compile the entire versioned business-field directive graph and implement enum, rename, position, format, lookup and call with bounded custom helpers, slugify, stable now and persisted uuid in apps/api/plane/utils/vault/conversions.py.
- [X] T044 [P] [US3] Implement exclusive private upload or protected remote GET, serialized rolling operator admission across slugs, failed-start retention and Retry-After before fetch in apps/api/plane/utils/vault/intake.py.
- [X] T045 [US3] Validate v2 envelope, frames, issuer binding, exact signed manifest, inventory, recomputed hashes, references and canonical paths under quotas before conversion in apps/api/plane/utils/vault/reader.py. Stage verified assets privately under target/job paths.
- [X] T046 [US3] Persist normalized active rows and stable fresh IDs, resolve cycles, joins, embedded references and FileAsset mappings in apps/api/plane/utils/vault/mapping.py. Reject external edges and path conflicts.
- [X] T047 [US3] Resolve verified email and trusted provider subjects, validate scoped role delegation and stage users or invitations in apps/api/plane/utils/vault/identities.py. Integrate restored permissions in apps/api/plane/utils/vault/grants.py and recheck verified acceptance, scope and delegation in apps/api/plane/app/views/workspace/invite.py.
- [X] T048 [US3] Implement locked atomic clone publication in apps/api/plane/utils/vault/publish.py per data-model.md lifecycle. Recheck policy, lease, slug, identity and grants, preserve caller ownership/admin, suppress defaults and signals, batch records then edges and commit counts, completion and invitation outbox together.
- [X] T049 [US3] Orchestrate staged import with worker reauthorization, progress and safe item failures in apps/api/plane/bgtasks/vault_import.py. Purge temporary input and staging on both outcomes and reconcile only unreferenced job objects in apps/api/plane/bgtasks/vault_cleanup.py.
- [X] T050 [US3] Register creator admission and initiator-only status with continuing authorization in apps/api/plane/app/urls/vault.py, apps/api/plane/app/views/vault/imports.py and apps/api/plane/app/serializers/vault_imports.py.
- [X] T051 [US3] Wire explicit clone mode, name, slug, upload/URL, key route, approval, progress, retry and counts in apps/web/components/vault/imports.tsx and apps/web/components/vault/exports.tsx via apps/web/services/vault.service.ts and apps/web/store/vault.store.ts. Synchronize packages/i18n/src/locales/en/common.json across locales.

## Phase 6: User Story 4 - Move or restore a workspace (P3)

**Goal** Restore trusted earlier and current bundles into an authorized existing target with preserved IDs.

**Independent test** Move signed v1 and v2 fixtures across instances by both key routes. Compare transformed rows, IDs, assets, grants, invitations and counts. Verify denial before transfer and unchanged inventories after failure.

### Tests

- [X] T052 [P] [US4] Cover migration admission, continuing Grants, source-only denial, independent rolling operator/target races and retry boundaries in apps/api/plane/tests/contract/test_vault_migrations.py.
- [X] T053 [P] [US4] Add signed compatible v1 fixtures and test version dispatch, approved cross-instance rewrap and unregistered version rejection in apps/api/plane/tests/contract/test_vault_versions.py.
- [X] T054 [P] [US4] Test root mapping, collisions and conflicting memberships in apps/api/plane/tests/unit/test_vault_migration.py. Exercise self-managed to Cloud fidelity, acceptance, revocation, corrupt input, rollback and orphan reconciliation in apps/api/plane/tests/smoke/test_vault_migration.py.
- [X] T055 [P] [US4] Verify target selection, migration permissions, error items and summary in apps/web/components/vault/migration.test.tsx.

### Implementation

- [X] T056 [P] [US4] Register the compatible signed v1 reader alongside v2 in apps/api/plane/utils/vault/reader.py and integrate approved source-side rewrap in apps/api/plane/utils/vault/recovery.py.
- [X] T057 [P] [US4] Extend apps/api/plane/utils/vault/intake.py with operator-then-target locking, atomic dual counters and retry delay until both permit admission. Gate scoped POST and status before input processing with current target Grants in apps/api/plane/app/views/vault/imports.py and apps/api/plane/app/urls/vault.py.
- [X] T058 [US4] Map the source root to the target and preserve owned IDs in apps/api/plane/utils/vault/mapping.py. Recheck target Grants, policy, identity, conflicting permissions, IDs and paths under lock in apps/api/plane/utils/vault/publish.py. Dispatch this mode in apps/api/plane/bgtasks/vault_import.py without overwriting target work.
- [X] T059 [US4] Connect existing-target migration, permission-aware controls, throttling and corrective results in apps/web/components/vault/imports.tsx, apps/web/services/vault.service.ts and apps/web/store/vault.store.ts. Synchronize packages/i18n/src/locales/en/common.json across locales.

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T060 [P] Benchmark the fixed 100,000-issue workspace in apps/api/plane/tests/smoke/test_vault_performance.py. Record request-to-ready duration, peak memory and batch sizes against SC-002.
- [X] T061 [P] Define the distinct eligible enterprise scheduling metric and day-90 measurement in apps/api/plane/utils/vault/metrics.py with denominator and deduplication tests in apps/api/plane/tests/unit/test_vault_metrics.py.
- [X] T062 Run Docker Vault suites, web component tests, pnpm check, locale parity, migration checks and browser scenarios in specs/001-workspace-vault/quickstart.md. Require zero fidelity defects, disclosures or unauthorized changes and verify existing issue exports.
- [X] T063 Document schema/readers-first deployment, trust and provider readiness, design partner pilot (9/10), self-managed 1.11 and Cloud gates, day-90 adoption target (60%) and rollback preserving readers, keys, cleanup and audit in specs/001-workspace-vault/quickstart.md.

## Dependencies & Execution Order

Setup → Foundation → US1 → {US2, US3} → US4 after US3 → Polish after all stories.

US2 is independent of US3 and US4. US3 uses the US1 bundle and member surface. US4 extends the US3 importer. The single additive migration includes later tables so the shared job constraints can be installed together. Within each phase run tests first, then independent modules, integration and the independent checkpoint. Serialize changes to shared routes, stores, locale files and worker registration.

## Parallel examples by story

| Story | Ready together after preceding gate | Implementation after tests |
| --- | --- | --- |
| US1 | T016–T020 | T021 and T022 |
| US2 | T028–T031 | T032 and T033 |
| US3 | T037–T041 | T042–T044 |
| US4 | T052–T055 | T056 and T057 |

## Implementation Strategy

Deliver phases 1–3 as the manual export MVP behind entitlement. Validate the member download and audit flow before enabling it. Develop scheduling and cloning independently with separate fixtures, coordinating shared file edits. Validate each increment before enabling its producers. Add migration after clone fidelity passes, then apply the release gates in phase 7.
