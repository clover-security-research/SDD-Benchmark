---
description: "Dependency-ordered implementation tasks for Vault"
---

# Tasks — Vault Workspace Export, Backup & Migration

**Inputs** — plan.md, spec.md, research.md, data-model.md, contracts/vault.md, quickstart.md.

Paths are repository-relative except design citations, which resolve within this feature directory. In field citations, names follow the grouped entity and field labels in data-model.md. [P] marks work that can proceed concurrently with the specified peer tasks.

## Phase 1 — Setup

- [ ] T001 Inventory portable models and map existing workspace authorization, verified identity, Grants, audit, secret storage and key custody integrations. Record supported reuse and missing adapters in `specs/001-workspace-data-portability/research.md`.

## Phase 2 — Foundational

- [ ] T002 [P] Implement disabled-by-default cohort capability and fail-closed scoped workspace admin, Grants admin and clone creation authorization adapters in `apps/api/plane/utils/vault_access.py`.
- [ ] T003 [P] Define Job and Archive persistence and indexes in `apps/api/plane/db/models/vault.py` and register them in `apps/api/plane/db/models/__init__.py`. Implement data-model.md fields `Job.UUID`, `Job.mode`, `Job.source or target workspace`, `Job.requesting actor or scheduler`, `Job.state`, `Job.stage`, `Job.counters`, `Job.safe failure code`, `Job.attempt fence`, `Job.lease expiry`, `Job.timestamps`, `Archive and recovery point.UUID`, `Archive and recovery point.producing job`, `Archive and recovery point.owner workspace`, `Archive and recovery point.format and schema versions`, `Archive and recovery point.encrypted object reference`, `Archive and recovery point.byte count`, `Archive and recovery point.ciphertext digest`, `Archive and recovery point.snapshot timestamp`, `Archive and recovery point.expiry`, `Archive and recovery point.wrapped data key` and `Archive and recovery point.workspace key version`.
- [ ] T004 Generate the foundational Django migration with makemigrations in `apps/api/plane/db/migrations/` and include the regenerated `apps/api/migrations_lockfile.txt`.
- [ ] T005 Implement transactional job claims, fenced attempt transitions, safe retries, stale lease recovery and terminal slot release in `apps/api/plane/utils/vault_jobs.py` and register reconciliation in `apps/api/plane/celery.py`.

## Phase 3 — US1 Export and securely download a workspace (P1, MVP)

**Independent test** — Export linked live and deleted content, race two starts, resume a transfer across lease expiry and check ciphertext, audit records and denial after role revocation.

### Tests

- [ ] T006 [P] [US1] Cover export submission and job listing/detail, conflict, workspace scope, lease issuance, Range and If-Range, expiry and revocation in `apps/api/plane/tests/contract/app/test_vault_exports.py` per contracts/vault.md.
- [ ] T007 [P] [US1] Cover ownership and live-parent filtering, shared live assets, archive authentication, missing assets, fenced finalization and safe audit retries in `apps/api/plane/tests/unit/utils/test_vault_export.py`.

### Implementation

- [ ] T008 [P] [US1] Build the typed portable entity registry and bounded PostgreSQL snapshot traversal with live-parent filtering, relationship closure and immutable asset capture in `apps/api/plane/utils/vault_snapshot.py`.
- [ ] T009 [P] [US1] Implement versioned .plane framing, unique archive data keys wrapped by workspace key custody, authenticated ordered chunks and final manifest, incremental digesting and private multipart writes in `apps/api/plane/utils/vault_archive.py` and `apps/api/plane/settings/storage.py`.
- [ ] T010 [US1] Persist download leases and audit/outbox records in `apps/api/plane/db/models/vault.py` and generate the migration in `apps/api/plane/db/migrations/` and regenerate `apps/api/migrations_lockfile.txt`. Implement data-model.md fields `Download lease.opaque handle digest`, `Download lease.archive`, `Download lease.workspace`, `Download lease.actor`, `Download lease.issued and expiry times`, `Audit and key authorization.audit event ID`, `Audit and key authorization.job/workspace`, `Audit and key authorization.actor`, `Audit and key authorization.action`, `Audit and key authorization.timestamp`, `Audit and key authorization.outcome` and `Audit and key authorization.safe transfer metadata`.
- [ ] T011 [US1] Run exports with progress and stage timings, verify all objects before fenced finalization, and commit ready state and completion outbox intent together in `apps/api/plane/bgtasks/vault_export_task.py`. Reconcile abandoned uploads and expire and retry deletion of managed copies in `apps/api/plane/bgtasks/vault_cleanup_task.py` and `apps/api/plane/celery.py`.
- [ ] T012 [US1] Dispatch signed, sanitized completion events to authorized configured subscribers with stable event IDs and retry in `apps/api/plane/bgtasks/vault_audit_task.py`.
- [ ] T013 [US1] Register session/CSRF-protected export, job and download endpoints from contracts/vault.md in `apps/api/plane/app/urls/vault.py`, `apps/api/plane/app/urls/__init__.py`, `apps/api/plane/app/views/vault.py` and `apps/api/plane/app/serializers/vault.py`. Enforce actor-bound lease renewal and periodic stream authorization, strong ciphertext ETag and Range semantics, safe status and transfer auditing.
- [ ] T014 [US1] Wire capability-gated settings navigation and the export workflow with polling, error feedback and lease-aware download resumption into `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx`, `apps/web/app/routes.ts`, `apps/web/services/vault.service.ts`, `packages/constants/src/settings/index.ts`, `packages/types/src/vault.ts` and `packages/i18n/src/locales/en/common.json` with locale parity.

## Phase 4 — US2 Schedule and retain workspace backups (P2)

**Independent test** — Dispatch one nightly occurrence twice while a manual job runs. Verify one recovery point, separate destination outcomes for all providers, and access denial and managed-object deletion at expiry.

### Tests

- [ ] T015 [P] [US2] Cover authorized schedule and destination configuration, credential redaction and separate recovery-point and delivery statuses in `apps/api/plane/tests/contract/app/test_vault_backups.py`.
- [ ] T016 [P] [US2] Cover UTC occurrence deduplication, DST gaps and repeats, retention edits, expiry retry, four delivery providers and egress policy rejection in `apps/api/plane/tests/unit/utils/test_vault_backups.py`.

### Implementation

- [ ] T017 [P] [US2] Build shared vetted HTTPS transport in `apps/api/plane/utils/vault_outbound.py` using `apps/api/plane/utils/url_security.py` conventions. Validate authorization, DNS, pinned address, TLS hostname and peer on each hop. Apply operator-approved isolated private policy only to backup delivery and block control-plane, loopback and link-local traffic.
- [ ] T018 [P] [US2] Persist schedule, destination revision and delivery records in `apps/api/plane/db/models/vault.py` and generate the migration in `apps/api/plane/db/migrations/` and regenerate `apps/api/migrations_lockfile.txt`. Implement data-model.md fields `Backup schedule.workspace`, `Backup schedule.enabled`, `Backup schedule.local nightly time`, `Backup schedule.IANA time zone`, `Backup schedule.retention`, `Backup schedule.next UTC due time`, `Backup schedule.optional destination`, `Destination and delivery.workspace`, `Destination and delivery.provider`, `Destination and delivery.bucket or URL and prefix`, `Destination and delivery.secret reference`, `Destination and delivery.egress policy reference`, `Destination and delivery.archive`, `Destination and delivery.frozen destination revision`, `Destination and delivery.state`, `Destination and delivery.attempt count` and `Destination and delivery.sanitized outcome`.
- [ ] T019 [US2] Claim one durable job per schedule and UTC due instant in `apps/api/plane/bgtasks/vault_backup_task.py` and `apps/api/plane/celery.py`. Freeze retention and destination revision at occurrence creation, honor DST policy and reuse export and expiry processing.
- [ ] T020 [US2] Implement encrypted S3, GCS, compatible S3 and HTTPS PUT delivery with protected credential references, stable keys, idempotent retries and uncertainty reporting in `apps/api/plane/bgtasks/vault_delivery_task.py`. If needed, pin the GCS SDK in `apps/api/pyproject.toml` and `apps/api/uv.lock`.
- [ ] T021 [US2] Expose schedule and destination APIs and separate delivery state in `apps/api/plane/app/urls/vault.py`, `apps/api/plane/app/views/vault.py` and `apps/api/plane/app/serializers/vault.py`. Add the backup controls and recovery-point status to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx`, `apps/web/services/vault.service.ts`, `packages/types/src/vault.ts` and `packages/i18n/src/locales/en/common.json` with locale parity.

## Phase 5 — US3 Clone a workspace into a new workspace (P3)

**Independent test** — Upload a fixture, resolve an ambiguous user and approve its latest preview. Check one new workspace with remapped links, target-owned assets, operator admin rights and expected invites and grants, including after approval replay.

### Tests

- [ ] T022 [P] [US3] Cover clone initiation and upload completion, operator job scope, preview resolution, stale revisions and approval replay in `apps/api/plane/tests/contract/app/test_vault_clones.py`.
- [ ] T023 [P] [US3] Cover archive verification, bounded typed transforms, identity and grant resolution, ID remapping, defaults reconciliation and atomic publication in `apps/api/plane/tests/unit/utils/test_vault_clone.py`.

### Implementation

- [ ] T024 [P] [US3] Persist private import staging and revisioned approval records in `apps/api/plane/db/models/vault.py` and generate the migration in `apps/api/plane/db/migrations/` and regenerate `apps/api/migrations_lockfile.txt`. Implement data-model.md fields `Import staging and preview.job`, `Import staging and preview.archive integrity result`, `Import staging and preview.mode`, `Import staging and preview.target or intended clone`, `Import staging and preview.stable ID map`, `Import staging and preview.staged asset inventory`, `Import staging and preview.identity resolutions`, `Import staging and preview.role and grant diffs`, `Import staging and preview.revision` and `Import staging and preview.approval actor/time`.
- [ ] T025 [P] [US3] Implement the bounded archive reader in `apps/api/plane/utils/vault_archive_reader.py`. Verify framing, manifest, sizes, digests, typed references and canonical paths before review. Reject duplicates, oversized or incomplete input and unsupported formats.
- [ ] T026 [P] [US3] Implement ordered typed schema transforms in `apps/api/plane/utils/vault_transforms.py` with enum mapping, field rename, numeric ordering, formatting, lookups and approved helpers. Bound helper compositions and field access, and make slugification, time and unique ID generation deterministic across retries.
- [ ] T027 [US3] Stage verified uploads and target-owned assets, build revisioned previews with verified issuer/subject or policy-approved unambiguous email, require ambiguous resolutions, prepare invites and compute role and effective grant diffs in `apps/api/plane/utils/vault_import.py` and `apps/api/plane/bgtasks/vault_import_task.py`. Reclaim private staging on failure or cancellation.
- [ ] T028 [US3] Publish clones transactionally in `apps/api/plane/utils/vault_publish.py`. Recheck creation authority, preview revision, identity and grant delegation, remap portable IDs and links, reconcile defaults, assign operator admin, commit result and terminal state together, and enqueue invite notifications after commit.
- [ ] T029 [US3] Register clone creation, upload completion, job status, preview, resolution and approval routes in `apps/api/plane/app/urls/vault.py` and adapters in `apps/api/plane/app/views/vault_import.py` and `apps/api/plane/app/serializers/vault_import.py`.
- [ ] T030 [US3] Add creation, upload, review and approval UI in `apps/web/app/vault/clones/page.tsx`, `apps/web/app/routes.ts`, `apps/web/services/vault.service.ts`, `packages/types/src/vault.ts` and `packages/i18n/src/locales/en/common.json` with locale parity.

## Phase 6 — US4 Migrate or restore across instances (P3)

**Independent test** — Restore an older supported fixture onto existing workspaces on a second instance using file and approved HTTPS inputs. Confirm preserved IDs and byte-identical assets. Verify rejected integrity, authority, URL and collision cases publish nothing.

### Tests

- [ ] T031 [P] [US4] Cover existing-workspace file/URL staging, preview and approval plus source key transfer, scope, stale revisions and URL limit responses in `apps/api/plane/tests/contract/app/test_vault_migrations.py`.
- [ ] T032 [P] [US4] Cover cross-instance key binding and audited recovery, URL quotas and redirect policy, supported transforms, global/live/soft-deleted collisions, revoked Grants and retry idempotence in `apps/api/plane/tests/unit/utils/test_vault_migration.py`.

### Implementation

- [ ] T033 [US4] Add the URL active slot and rolling-hour start ledger for `Job.source or target workspace` in data-model.md and persist `Audit and key authorization.archive`, `Audit and key authorization.workspace`, `Audit and key authorization.recipient fingerprint`, `Audit and key authorization.approver`, `Audit and key authorization.expiry` and `Audit and key authorization.usage status` from data-model.md in `apps/api/plane/db/models/vault.py`. Generate the migration in `apps/api/plane/db/migrations/` and regenerate `apps/api/migrations_lockfile.txt`.
- [ ] T034 [P] [US4] Implement source-authorized archive key wrapping bound to archive, destination instance and approved recipient fingerprint, target unwrap and workspace-specific auditable recovery in `apps/api/plane/utils/vault_key_transfer.py`.
- [ ] T035 [P] [US4] Implement approved public HTTPS ingest with bounded reads, validated redirects, concurrent fetch slot release and rolling-hour start limits in `apps/api/plane/bgtasks/vault_url_import_task.py`, using the shared transport and private staging pipeline.
- [ ] T036 [P] [US4] Extend publication to existing targets in `apps/api/plane/utils/vault_publish.py`. Preserve portable IDs, map target-owned workspace/user/storage references, reject global and target collisions including soft-deleted rows, and recheck target Grants and delegation inside the publication transaction.
- [ ] T037 [US4] Wire existing-target imports and source key-transfer endpoints in `apps/api/plane/app/urls/vault.py`, `apps/api/plane/app/views/vault_import.py` and `apps/api/plane/app/serializers/vault_import.py`. Require target Grants before ingest, bind uploads and transfer envelopes to authorized sessions, and return safe error codes and rate-limit retry times.
- [ ] T038 [US4] Add existing-target file/URL restore and cross-instance transfer controls with review and safe failure feedback in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx`, `apps/web/services/vault.service.ts`, `packages/types/src/vault.ts` and `packages/i18n/src/locales/en/common.json` with locale parity.

## Phase 7 — Polish and cross-cutting validation

- [ ] T039 [P] Implement eligible-workspace and configured-schedule telemetry for the 90-day Cloud adoption measure in `apps/api/plane/bgtasks/vault_metrics_task.py` and stage rollout configuration in `apps/api/plane/celery.py`.
- [ ] T040 [P] Run the Docker backend suites, migration graph and lockfile checks, web type checks and locale parity checks. Record results in `specs/001-workspace-data-portability/quickstart.md`.
- [ ] T041 Run the quickstart browser and two-instance walkthroughs, disabled-capability checks, fidelity and authorization acceptance cases and 100,000-issue benchmark. Record release-gate results and first-attempt operator completion in `specs/001-workspace-data-portability/quickstart.md` after T040.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 ───────────┐
                        └──→ US3 ────────┴→ US4 → Release validation
```

US2 reuses export and cleanup. US3 reuses the archive format and job infrastructure, and can be validated with a fixture while US2 is underway. US4 reuses US2 outbound transport and US3 staging, review and publication. Order changes to shared models, migration lockfile, routes, web services and locale files across branches. Start each story with its tests and confirm they fail against the unimplemented behavior.

### Parallel examples

- Foundation — T002 and T003 after setup.
- US1 — T006 and T007 together, then T008 and T009 together.
- US2 — T015 and T016 together, then T017 and T018 together.
- US3 — T022 and T023 together, then T024, T025 and T026 together.
- US4 — T031 and T032 together, then T034, T035 and T036 after T033.
- Release — T039 and T040 together, then T041.

## Implementation strategy

Deliver US1 as the MVP after setup and foundation. Validate export and resumable download independently before adding scheduled backups and clone. Add existing-target migration and cross-instance restore once shared outbound and import components pass their story checks. Run release gates before staged enablement for enterprise design partners, self-managed customers and Cloud.

## Task-generation decisions

The constitution is an unratified template, so tasks follow the repository guide and feature plan. Unit and contract tasks implement the coverage specified in the plan and repository guide. New Vault modules use proposed paths within the plan's package layout.
