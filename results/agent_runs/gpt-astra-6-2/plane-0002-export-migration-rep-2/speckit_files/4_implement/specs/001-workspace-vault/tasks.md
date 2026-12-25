---
description: "Implementation tasks for Vault workspace export, backup and migration"
---

# Tasks: Vault workspace export, backup and migration

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [archive contract](contracts/archive.md), [service contract](contracts/service.md) and [validation guide](quickstart.md).

Paths are repository-relative. [P] identifies independent work within the indicated batch. Write story tests first and confirm they exercise the missing behavior. Include the repository copyright header in new Python and TypeScript sources. Add translated UI strings with each surface using the repository locale workflow.

## Phase 1: Setup

Prepare the dependency lock and reusable acceptance fixtures.

- [X] T001 [P] Pin the AWS Encryption SDK and any directly imported provider libraries in `apps/api/pyproject.toml`, regenerate `apps/api/uv.lock` with the required uv version and check the test image can import them.
- [X] T002 [P] Build deterministic source inventories, clocks, actors, Grants/key-authority doubles and private MinIO fixtures in `apps/api/plane/tests/vault_fixtures.py` following `specs/001-workspace-vault/quickstart.md`.

## Phase 2: Foundation

Establish shared authorization, persistent state and API boundaries before starting story work.

- [X] T003 [P] Implement default-off instance configuration, cohort entitlement, ordered phase checks and effective capability discovery in `apps/api/plane/license/api/views/instance.py` and `apps/api/plane/utils/vault/capabilities.py`. Gate HTTP intake and worker claims while permitting lifecycle cleanup and committed audit dispatch.
- [X] T004 [P] Integrate the Grants authority for creation, target administration, active membership and delegation in `apps/api/plane/utils/vault/authority.py`. Fail closed with scoped, actionable capability errors.
- [X] T005 Define and register the models grouped below in `apps/api/plane/db/models/vault.py` and `apps/api/plane/db/models/__init__.py`. Implement all cited ownership, type, index, uniqueness and transition constraints, including expected-state/generation comparisons.
  - [data-model.md](data-model.md), `ExportJob.workspace`, `ExportJob.actor`, `ExportJob.policy`, `ExportJob.due instant`, `ExportJob.trigger`, `ExportJob.generation`, `ExportJob.lease deadline`, `ExportJob.heartbeat`, `ExportJob.progress counts`, `ExportJob.failure code`, `ExportJob.retention`, `ExportJob.destination version`, `ExportJob.state`.
  - [data-model.md](data-model.md), `Archive.job`, `Archive.key`, `Archive.source ID`, `Archive.format version`, `Archive.sealed digest`, `Archive.byte count`, `Archive.completion`, `Archive.expiry`, `Archive.storage status`.
  - [data-model.md](data-model.md), `ExportPart.job`, `ExportPart.generation`, `ExportPart.ordinal`, `ExportPart.staging key`, `ExportPart.multipart ID`, `ExportPart.expected digest`, `ExportPart.actual digest`, `ExportPart.expected length`, `ExportPart.actual length`.
  - [data-model.md](data-model.md), `DownloadGrant.job`, `DownloadGrant.opaque token identifier`, `DownloadGrant.issued time`, `DownloadGrant.fixed expiration`, `DownloadGrant.signing-key version`.
  - [data-model.md](data-model.md), `BackupPolicy.workspace`, `BackupPolicy.enabled`, `BackupPolicy.cron`, `BackupPolicy.timezone`, `BackupPolicy.next due instant`, `BackupPolicy.retention days`, `BackupPolicy.destination version`.
  - [data-model.md](data-model.md), `DestinationVersion.workspace`, `DestinationVersion.kind`, `DestinationVersion.endpoint`, `DestinationVersion.bucket`, `DestinationVersion.protected credential handle`, `DestinationVersion.version`.
  - [data-model.md](data-model.md), `Delivery.job`, `Delivery.destination version`, `Delivery.attempt`, `Delivery.state`, `Delivery.safe reason`.
  - [data-model.md](data-model.md), `ImportJob.operator`, `ImportJob.mode`, `ImportJob.actual target FK`, `ImportJob.requested new slug/name`, `ImportJob.private upload handle`, `ImportJob.protected URL`, `ImportJob.source archive ID`, `ImportJob.idempotency key`, `ImportJob.request fingerprint`, `ImportJob.progress`, `ImportJob.fixed job time`, `ImportJob.authority decision`, `ImportJob.failure code`, `ImportJob.state`.
  - [data-model.md](data-model.md), `FetchAdmission.scope`, `FetchAdmission.accepted instants`, `FetchAdmission.active job/lease`.
  - [data-model.md](data-model.md), `RestoreMap.job`, `RestoreMap.entity type`, `RestoreMap.archived identifier`, `RestoreMap.chosen target identifier`.
  - [data-model.md](data-model.md), `AssetIntent.relative path`, `AssetIntent.reserved object`, `AssetIntent.expected size/digest`, `AssetIntent.creation receipt`.
  - [data-model.md](data-model.md), `IdentityIntent.job`, `IdentityIntent.target`, `IdentityIntent.verified identity reference`, `IdentityIntent.identity match`, `IdentityIntent.invite`, `IdentityIntent.status`.
  - [data-model.md](data-model.md), `RoleGrant.job`, `RoleGrant.target`, `RoleGrant.role definition`, `RoleGrant.grant set`.
  - [data-model.md](data-model.md), `Audit.workspace`, `Audit.job/archive`, `Audit.actor`, `Audit.action`, `Audit.timestamp`, `Audit.safe path and query context`, `Audit.reason/outcome`.
  - [data-model.md](data-model.md), `Outbox.event ID`, `Outbox.per-subscription delivery state`.
- [X] T006 Generate the Vault migration using `uv run python manage.py makemigrations db -n workspace_vault` from `apps/api/`. Verify the generated graph and `apps/api/migrations_lockfile.txt` on a clean database.
- [X] T007 Register the session-authenticated, CSRF-protected Vault URL module in `apps/api/plane/app/urls/__init__.py` and define shared safe error/status serialization in `apps/api/plane/app/serializers/vault.py` per the service contract.

## Phase 3: US1 — Export and download a workspace (P1, MVP)

**Independent test** — Export the live/deleted fixture concurrently, interrupt one attempt, compare the published inventory and bytes, then resume on a second device with the original link. Verify denials and audit evidence.

- [X] T008 [P] [US1] Cover registry completeness, exclusions, signature, envelope recipients and exact manifest/chunk/asset bytes in `apps/api/plane/tests/unit/test_vault_archive.py` against the archive contract.
- [X] T009 [P] [US1] Cover start/list/detail/download/content authorization, concurrent admission, fixed link lifetime, Range, expiry, redaction and webhook scoping in `apps/api/plane/tests/contract/test_vault_exports.py`.
- [X] T010 [P] [US1] Exercise simultaneous database connections, real worker interruption, incomplete multipart publication, lease recovery and two-device download in `apps/api/plane/tests/smoke/test_vault_export.py`.
- [X] T011 [US1] Inventory every workspace model and implement typed fields, joins, embedded references, natural keys, ancestor deletion and explicit exclusions in `apps/api/plane/utils/vault/registry.py`. Snapshot in repeatable-read keyset batches and verify asset versions against captured metadata.
- [X] T012 [US1] Implement trusted key-provider configuration and authorized, reason-bearing, audited workspace/recovery access in `apps/api/plane/utils/vault/keys.py`. Stream the contracted regular-file tar, exact signed Ed25519 manifest, ordered hash and framed committing encryption to private storage in `apps/api/plane/utils/vault/writer.py`.
- [X] T013 [US1] Implement transactional job admission, leased generation claims, sealed part verification, unique object publication, source byte accounting and durable completion outbox in `apps/api/plane/bgtasks/vault_export.py`. Reconcile pending jobs, fence abandoned workers and reap only attempt-owned objects. Register recurring reconciliation and manual archive retention cleanup in `apps/api/plane/celery.py`.
- [X] T014 [US1] Implement export routes in `apps/api/plane/app/urls/vault.py` and `apps/api/plane/app/views/vault/exports.py`: scope before lookup, paginate history, atomically reuse grants, audit requests including denials and issuance, stream seekable content with membership/expiry rechecks and apply private/no-store and referrer controls.
- [X] T015 [US1] Add workspace webhook opt-in in `apps/api/plane/db/models/webhook.py`, its settings API and web editor; generate its migration and lockfile. Dispatch signed export.completed from `apps/api/plane/bgtasks/webhook_task.py` with stable event ID, safe metadata and per-subscription retries.
- [X] T016 [US1] Wire typed service and MobX state in `apps/web/services/vault.service.ts` and `apps/web/store/vault.store.ts` to admin start/progress in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx` and a routable member history/download screen in `apps/web/app/(all)/[workspaceSlug]/vault/page.tsx`. Register routes/navigation, handle active-job conflicts and expose copy/resume and expiry.

## Phase 4: US2 — Keep nightly backups (P2)

**Independent test** — Advance a nightly UTC policy through a concurrent manual export, failed delivery, retry and 30-day expiry. Compare managed access, history, accounting and customer ciphertext.

- [X] T017 [P] [US2] Test policy/destination/retry contracts, credential redaction and actual-peer restrictions in `apps/api/plane/tests/contract/test_vault_policy.py`.
- [X] T018 [P] [US2] Test concurrent Beat claims, immutable policy snapshots, four delivery adapters, delivery retries and logical versus physical expiry in `apps/api/plane/tests/smoke/test_vault_backup.py`; unit-test cron boundaries in `apps/api/plane/tests/unit/test_vault_schedule.py`.
- [X] T019 [US2] Implement admin policy and immutable write-only destination configuration in `apps/api/plane/app/views/vault/policy.py` and register policy, destination and delivery-retry routes in `apps/api/plane/app/urls/vault.py`.
- [X] T020 [US2] Register a UTC minute dispatcher in `apps/api/plane/celery.py`; lock and advance due slots atomically in `apps/api/plane/bgtasks/vault_schedule.py`. Snapshot destination and retention, submit independently of manual admission and reuse US1 reconciliation and expiry accounting.
- [X] T021 [US2] Implement pinned HTTPS transport in `apps/api/plane/utils/url_security.py` and S3, GCS XML/HMAC, custom S3 and HTTPS ciphertext delivery in `apps/api/plane/utils/vault/delivery.py`. Enforce policy on every connection/retry, preserve signing hostname/TLS identity, deny upload redirects and limit private buckets to explicitly approved self-managed pairs.
- [X] T022 [US2] Claim delivery attempts in `apps/api/plane/bgtasks/vault_delivery.py`, persist skipped/success/safe failure independently of archive readiness and retry against the original destination during retention. Surface cron, next run, retention, credential types, destination controls and separate outcomes in `apps/web/components/workspace/vault/backup-policy.tsx` on the export settings page.

## Phase 5: US3 — Clone a template (P3)

**Independent test** — Clone the same supplied fixture twice. Compare disjoint local IDs, references, creator administration, verified grants, pending invites and attachment bytes. Reject a reused slug without side effects.

- [X] T023 [P] [US3] Test the full archive reader and all transform signatures, budgets, deterministic retries and rejection cases in `apps/api/plane/tests/unit/test_vault_reader.py`.
- [X] T024 [P] [US3] Test upload, idempotency, creator-scoped status and safe validation conflicts in `apps/api/plane/tests/contract/test_vault_clones.py`; cover two clones, interruption and identity-bound invitation acceptance in `apps/api/plane/tests/smoke/test_vault_clone.py`.
- [X] T025 [US3] Implement bounded streaming verification and private staging in `apps/api/plane/utils/vault/reader.py` per the archive contract, including trusted context/signature, exact inventory, recomputed entity hash, asset ownership/digests, canonical paths and rejection of undeclared or malformed entries before target writes.
- [X] T026 [US3] Implement the typed ordered interpreter in `apps/api/plane/utils/vault/transforms.py` for enum remap, rename, numeric order, format, record-local lookup and typed helper calls. Validate helper DAG and reserved fields, enforce budgets and persist time/ID assignments. Revalidate transformed graph and types.
- [X] T027 [US3] Resolve verified email and issuer-scoped subjects, authorized roles, delegable grants, ambiguous or conflicting matches and required/optional edges in `apps/api/plane/utils/vault/identity.py`. Integrate identity-bound pending grants with invitation acceptance, atomic proof/delegation checks and committed-only notifications.
- [X] T028 [US3] Implement shared restore preflight and commit in `apps/api/plane/utils/vault/restore.py` and `apps/api/plane/bgtasks/vault_restore.py`: reserve clone slug/UUID, allocate fresh ID map, rewrite graph and embedded edges, reserve create-only asset paths with durable ownership receipts, lock and recheck authority, publish creator-admin, active graph, derived state and intents atomically. Reconcile retries and clean confirmed orphans.
- [X] T029 [US3] Implement bounded private multipart intake, request fingerprints, idempotent start and scoped polling in `apps/api/plane/app/views/vault/clones.py` and `apps/api/plane/app/urls/vault.py`. Wire upload, new target selection, progress, conflict details and completed target into `apps/web/components/workspace/create-workspace-form.tsx`.

## Phase 6: US4 — Migrate to an existing workspace (P3)

**Independent test** — Restore a trusted second installation’s fixture to a populated target. Verify preserved IDs, transformed live graph and attachment bytes; source-only authorization, revoked grants and invalid inputs must leave the target intact.

- [X] T030 [P] [US4] Test existing-target routes, exact-one-source intake, upload/URL fingerprints, permission rechecks and target/creator rolling admission in `apps/api/plane/tests/contract/test_vault_imports.py`.
- [X] T031 [P] [US4] Test lost workspace unwrap access, denied recovery, wrong recipient and preserved-ID fidelity across independent installations in `apps/api/plane/tests/smoke/test_vault_migration.py`; cover transfer bindings in `apps/api/plane/tests/unit/test_vault_transfer.py`.
- [X] T032 [US4] Extend `apps/api/plane/utils/vault/restore.py` for supplied-file migration: bind the actual target, preserve local IDs, reject hidden/deleted PK, natural-key, membership and path collisions, preserve unrelated data and recheck target grants under commit locks.
- [X] T033 [US4] Implement existing-target import start/status in `apps/api/plane/app/views/vault/imports.py` and register routes in `apps/api/plane/app/urls/vault.py`. Require target administration before intake and acquisition; share US3 idempotency and validation.
- [X] T034 [US4] Add URL intake for migrate and clone in `apps/api/plane/utils/vault/fetch.py` and both start handlers. Enforce one active lease and five accepted starts per rolling hour per target/creator, return Retry-After, recheck authority, pin every HTTPS redirect/peer and bound size/time. Fence abandoned acquisitions and release slots after fetch.
- [X] T035 [US4] Implement authenticated source/recipient trust and restricted per-archive recovery/transfer in `apps/api/plane/utils/vault/transfer.py`, with an operator entry point in `apps/api/plane/db/management/commands/vault_recover.py`. Bind rewrap to digest and approved target, verify original source signature, audit request and outcome at both ends and expose no plaintext key material.
- [X] T036 [US4] Wire supplied-file and URL migration, explicit target display, progress and reconciliation errors into `apps/web/components/workspace/vault/migrate.tsx` on the exports settings page. Add gated URL source selection to `apps/web/components/workspace/create-workspace-form.tsx`.

## Phase 7: Polish and release validation

Validate all four journeys and their release gates.

- [X] T037 [P] Build and time the representative 100,000-issue fixture in `apps/api/plane/tests/smoke/test_vault_reference_100k.py`. Record workload, hardware, memory, staging and request-to-download time per quickstart; require under 1,200 seconds.
- [X] T038 [P] Implement aggregate publication latency, source-managed bytes and 90-day eligible enterprise schedule adoption measurements in `apps/api/plane/utils/vault/metrics.py`; verify the full-interval denominator and 60% target.
- [ ] T039 Execute `specs/001-workspace-vault/quickstart.md`, including real destinations, interrupted workers, independent installations, both fidelity comparisons and unaided admin UI journeys. Run backend unit/contract/smoke, migration, locale parity, frontend format/lint/type checks. Verify disabled and paused behavior and ordered phase/cohort promotion before release.

T039 remains open for managed destination validation and an unaided administrator walkthrough. The [quickstart validation record](quickstart.md#working-tree-validation-on-2026-12-25) documents the automated journeys, fidelity comparisons, real private S3-compatible delivery and timings.

## Dependencies and execution order

Setup → foundation → US1 (archive, then member download/audit). US2 consumes the published archive. US3 consumes the v1 format and can develop against a prepared fixture while US2 is underway. US4 reuses US3 validation/commit and US2 pinned transport. Enable scheduling before transforms, validate transforms before enabling supplied-file target writes, then enable URL and trusted cross-instance restore. Polish follows all four stories.

## Parallel examples

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T008, T009 and T010 cover format, HTTP and worker behavior in separate files. |
| US2 | T017 and T018 cover policy contracts and scheduled runs concurrently. |
| US3 | T023 and T024 cover archive interpretation and clone behavior concurrently. |
| US4 | T030 and T031 cover target admission and cross-installation fidelity concurrently. |

## Implementation strategy

Deliver phases 1–3 as the MVP. Validate archive publication before enabling member history and downloads. Add nightly backups, then validate the reader and transforms against fixtures before enabling clone and supplied-file migration. Enable URL and cross-instance restore after authorized transfer and recovery pass. Promote through enterprise design partners, self-managed 1.11 and Cloud GA using the server-controlled gates.
