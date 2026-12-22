# Implementation Plan: Workspace Export, Backup & Migration ("Vault")

**Branch**: `001-workspace-vault-export` | **Date**: 2026-11-22 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-workspace-vault-export/spec.md`

## Summary

Vault adds full-workspace export, scheduled backups with retention and customer-owned destinations, and import (clone into a new workspace, or migrate into an existing one) to Plane. It is gated behind an instance feature flag and ships in the spec's six rollout phases.

Technical approach, grounded in what the repository already has (details in [research.md](./research.md)):

- **Backend**: Django 5.2 / DRF in `apps/api`. Models in `plane/db/models/vault.py` (one `db` migration). Domain logic in a new `plane/vault/` package (policy, flags, keys, archive format, export registry, importer, transforms, egress, audit/redaction). Celery tasks in `plane/bgtasks/vault_*.py`. Session-only web endpoints in `plane/app/views/vault/`.
- **Export**: per-entity exporters built on the soft-delete-filtering managers plus explicit parent-liveness filters. They write gzipped JSONL chunks, then finalize into a signed, segment-encrypted `.plvault` archive ([contracts/archive-format.md](./contracts/archive-format.md)) streamed to object storage by multipart upload.
- **Access**: `can_manage_exports` = workspace Admin or a `VaultExportGrant` holder. Downloads use a fresh ≤10-minute presigned link per authorized request that is never stored. Job/status/webhook/audit payloads are allow-listed so they never carry links or keys.
- **Concurrency**: Postgres partial unique indexes (one active manual and one active scheduled export per workspace, one import per target) with `lock_expires_at` sweeping. This replaces the PRD's check-then-set marker.
- **Crypto**: a per-archive AES-256-GCM data key (STREAM segments). The key is wrapped by a per-workspace key from a pluggable `KeyProvider` (`aws_kms` on Cloud, `local` on self-managed) and optionally by an Argon2id-derived transfer secret. An instance Ed25519 signature covers the envelope, the ciphertext hash and the manifest hash. There is no platform recovery key.
- **Egress**: every outbound Vault call goes through the existing `plane.utils.url_security.pinned_fetch`, HTTPS only, with no redirects. boto3 (S3, S3-compatible, and GCS through its S3-interop API) is routed through the same pinned client by a botocore `before-send` hook. The operator allow-list lives in instance configuration.
- **Import**: fetch → verify (signature, trust, decryption authorization, safe tar, exact inventory) → validate (schema, closure of references inside the archive, migrate id conflicts, strict transform DSL) → a single atomic write. Members become capped `WorkspaceMemberInvite`s; assets come only from archive bytes.
- **Frontend**: a new "Backup & migration" page in workspace settings (`apps/web`), Vault types/service/MobX store, instance controls in `apps/admin`, and i18n keys for every locale.

## Technical Context

**Language/Version**: Python 3.12 (`requires-python >=3.12,<3.13`) for `apps/api`. TypeScript (strict) with React for `apps/web` and `apps/admin`.

**Primary Dependencies**: Django 5.2.17, djangorestframework 3.18.3, Celery 5.5.3 + django_celery_beat 2.9.0 (DatabaseScheduler), boto3 1.34.96 / botocore, django-storages (`S3Storage`), cryptography 50.0.0 (AES-GCM, Ed25519, Argon2id, HKDF), requests 2.33.0 through `pinned_fetch`, Redis. **No new Python dependencies.** The AWS KMS provider uses boto3's `kms` client, which is already installed. Frontend: MobX, `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`, `@plane/types`, `@plane/services`.

**Storage**: PostgreSQL for jobs, schedules, destinations, grants, keys, trusted sources and audit events. S3/MinIO via `S3Storage` for chunks, archives and import sources, all under the `vault/` prefix. The worker's local temp dir (`VAULT_WORK_DIR`) holds import extraction only.

**Testing**: pytest + pytest-django + factory-boy + freezegun in `docker-compose-test.yml`, with markers `unit`, `contract`, `slow`. Tests live in `apps/api/plane/tests/unit/vault/` and `apps/api/plane/tests/contract/app/vault/`. Frontend uses the existing per-package test setup. `pnpm check`, `ruff`, i18n `sync:check`.

**Target Platform**: Linux containers (API, Celery worker, beat) for self-managed (Docker/Kubernetes) and Plane Cloud.

**Project Type**: Web application (Django API + React web/admin apps in a pnpm/turbo monorepo).

**Performance Goals**: 100k work items with comments and attachments exported in < 20 min (SC-001). 99% of scheduled backups start within 15 min of their due time (SC-011; the dispatcher ticks every minute). Download links are issued in < 300 ms (presign only).

**Constraints**: Constant worker memory for archives up to 50 GB (streaming, 1 MiB segments, 64 MiB multipart parts). Job max 6 h (Celery `time_limit` = lock expiry). Download links ≤ 10 min. Restore-from-URL: 5 per workspace per hour, 50 GB cap. Schedules at most hourly with 1–365 day retention. Nothing outside the target workspace is ever written, and no archive data is written before all verification and validation passes.

**Scale/Scope**: Workspaces up to 100k+ issues and many GB of attachments. About 32 exported entity types. 6 rollout phases. Roughly 20 new API endpoints, 11 models (10 new plus 1 field on `Webhook`), 8 Celery tasks, 1 new settings page.

All Technical Context unknowns are resolved in [research.md](./research.md). There are no remaining NEEDS CLARIFICATION items.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and has no ratified principles, so there are no constitution gates to fail. As the spec's Assumptions say, the binding constraints come from repository conventions (`AGENTS.md`). These are used as the gate:

| Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|
| Use existing languages, frameworks and structure (user input, AGENTS.md) | PASS | PASS | Django/DRF/Celery/boto3/cryptography only. Models in `plane.db`, tasks in `bgtasks`, views in `plane.app`, UI in `apps/web` settings. No new dependencies. |
| Every feature has unit tests in the package's framework (AGENTS.md) | PASS | PASS | pytest unit and contract suites per story ([quickstart.md](./quickstart.md) §1). Frontend store/service tests. |
| Migrations via `makemigrations`, lockfile committed (AGENTS.md) | PASS | PASS | One `db` migration plus `migrations_lockfile.txt` ([data-model.md](./data-model.md)). |
| Copyright header on new `.py/.ts/.tsx` (AGENTS.md) | PASS | PASS | Listed as a release check. |
| i18n: `en` is the source and every locale has the same keys (AGENTS.md) | PASS | PASS | Keys in `workspace-settings.json` for all locales via the `translate` skill. |
| Components from propel/blocks, MobX stores in the app's `store/` (AGENTS.md) | PASS | PASS | research R19 |
| Spec security requirements ship with their phase, not later (spec Rollout) | PASS | PASS | Phase plan below pairs every phase with its FRs and tests. |
| FR-071: no secret that decrypts across workspaces | PASS (design) | **PASS with documented deviation** | Cloud must use `aws_kms` (enforced at startup). The self-managed `local` provider's KEK is held by the customer-operator. See Complexity Tracking. |

Result: **PASS**. No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault-export/
├── plan.md                 # This file
├── research.md             # Phase 0: decisions R1–R20
├── data-model.md           # Phase 1: models, constraints, state machines
├── quickstart.md           # Phase 1: validation guide
├── contracts/
│   ├── rest-api.md                    # Web API endpoints and payloads
│   ├── archive-format.md              # .plvault container, crypto, manifest
│   ├── transform-dsl.md               # Transform directives and validation rules
│   └── webhook-export-completed.md    # export.completed payload
├── checklists/requirements.md         # (from /speckit-specify)
└── tasks.md                # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/vault.py                     # VaultExportJob, VaultExportChunk, VaultExportGrant,
│                                          # VaultBackupSchedule, VaultBackupDestination, VaultImportJob,
│                                          # VaultMemberIntent, VaultTrustedSource, VaultSigningKey,
│                                          # VaultWorkspaceKey, VaultAuditEvent
├── db/models/webhook.py                   # + Webhook.vault_export
├── db/migrations/0126_vault.py            # generated; + migrations_lockfile.txt
├── vault/                                 # domain package (no models)
│   ├── __init__.py
│   ├── flags.py                           # is_vault_enabled(workspace)
│   ├── policy.py                          # can_manage_exports, is_workspace_admin, role caps
│   ├── audit.py, redaction.py             # VaultAuditEvent writer + scrubber, plane.vault logger
│   ├── keys/                              # KeyProvider base, local.py, aws_kms.py, signing.py
│   ├── archive/                           # format.py (header/envelope), stream_cipher.py,
│   │                                      # writer.py, reader.py, safe_tar.py, transfer.py (Argon2id)
│   ├── export/                            # registry.py, entities.py (per-entity exporters),
│   │                                      # chunker.py, assets.py, finalize.py, locks.py
│   ├── importer/                          # pipeline.py, unlock.py, validate.py, references.py,
│   │                                      # conflicts.py, writer.py, members.py, assets.py, report.py
│   ├── transforms/                        # schema.py (validator), interpreter.py, template.py,
│   │                                      # order.py, lookup.py, helpers.py, budget.py
│   ├── egress/                            # guard.py (https-only wrapper over pinned_fetch),
│   │                                      # boto_pinned.py (before-send hook), destinations.py, fetch.py
│   └── schedule.py                        # cron validation and next_run_at
├── bgtasks/
│   ├── vault_export_task.py               # vault_export_run, vault_export_finalize
│   ├── vault_schedule_task.py             # vault_dispatch_due_backups, vault_deliver_backup
│   ├── vault_maintenance_task.py          # vault_reap_stale_jobs, vault_expire_archives
│   ├── vault_import_task.py               # vault_import_run, vault_import_cleanup_assets
│   └── vault_webhook_task.py              # export.completed → webhook_send_task
├── app/
│   ├── urls/vault.py                      # registered in app/urls/__init__.py
│   ├── views/vault/                       # status, exports, download_link, grants, schedule,
│   │                                      # destination, imports, trusted_sources, audit
│   ├── serializers/vault.py               # allow-listed output serializers; write-only credentials
│   └── permissions/vault.py               # DRF permission wrapping policy + flag (404 when off)
├── throttles/vault.py                     # VaultRestoreUrlThrottle (5/hour)
├── license/api/views/vault.py             # instance trusted sources, identity
├── middleware/logger.py                   # skip body logging for /vault/ paths (defence in depth)
├── db/management/commands/vault_decrypt.py # offline decrypt with transfer secret
├── settings/common.py                     # VAULT_* settings, CELERY_IMPORTS, throttle rate
├── celery.py                              # beat: dispatch (1 min), reap (5 min), expire (hourly)
└── tests/
    ├── unit/vault/                        # egress, archive, safe_tar, transforms, schedule, redaction, policy
    └── contract/app/vault/                # authz matrix, no-leak, lock, deletion fidelity, round-trip,
                                           # migrate conflicts, members, restore-from-url, performance (slow)

apps/web/
├── app/routes/core.ts                     # + :workspaceSlug/settings/backups
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/backups/{page,header}.tsx
├── components/vault/                      # export-panel, export-job-list, download-button,
│                                          # schedule-form, destination-form, import-wizard,
│                                          # clone-modal, trusted-sources, export-grants, audit-list
├── services/vault.service.ts
├── store/workspace/vault.store.ts         # MobX; never holds download URLs
└── components/web-hooks/…                 # + "Export" event toggle

apps/admin/app/(all)/(dashboard)/vault/    # instance flag, allow-list, egress hosts, trusted instances

packages/types/src/vault.ts                # TVaultExportJob, TVaultSchedule, TVaultDestination, TVaultImportJob…
packages/i18n/src/locales/*/workspace-settings.json   # vault.* keys, all locales
```

**Structure Decision**: Use the existing monorepo web-application layout. The backend follows Plane's existing placement: models in `plane.db`, Celery tasks in `plane.bgtasks`, session endpoints in `plane.app`, instance-level endpoints in `plane.license`. The only new top-level backend package is `plane/vault/`, a plain Python package for domain logic that can be tested without HTTP. Frontend work goes into `apps/web` (settings page, store, service, components), `apps/admin` (instance controls) and the shared `packages/types` and `packages/i18n`. The legacy issue CSV export (`settings/exports`, `ExporterHistory`) is left unchanged.

## Design Highlights by Requirement Area

| Area | FRs | Design (see research) |
|---|---|---|
| Export jobs, locks, chunks | FR-001–008 | R10, R11. Partial unique index plus `lock_expires_at`. Exporter registry with a completeness test. Chunk hashes are verified at finalize. Random object key under `vault/{workspace_id}/`. |
| Download and access | FR-010–015 | R2, R6. Policy function. A `download-link` POST mints a presigned GET (≤600 s, attachment) and stores nothing. 404 across workspaces. Session-only endpoints. |
| Deletion fidelity | FR-020–024 | R11. `objects` managers plus parent filters. `all_objects` is banned in the export package by a test. Parametrized fidelity test. The importer drops `deleted_at` rows. |
| Schedules and destinations | FR-025–035 | R13, R14. Cron string validated to at most hourly. Minute dispatcher with `skip_locked`. Credentials encrypted under the workspace key with only a hint returned. botocore `before-send` routes through `pinned_fetch`. Delivery failure keeps the archive. |
| Import | FR-040–049 | R9, R15. Staged pipeline. Reference closure. Any-existing-id conflict check in migrate. One atomic write. Capped invites and member intents. Assets come only from archive bytes. |
| Integrity | FR-050–054 | R7, R12, [archive-format.md](./contracts/archive-format.md). |
| Transforms | FR-060–067 | R16, [transform-dsl.md](./contracts/transform-dsl.md). |
| Encryption and keys | FR-070–073 | R8. |
| Rate limits, audit, flag, report | FR-080–083 | R4, R5, R17, data-model `report`. |

## Delivery Phases (spec Rollout; each phase ships its own security requirements and tests)

| Phase | Scope | FRs | Exit tests |
|---|---|---|---|
| 0 | Models and migration, flag, policy, key providers, signing key, archive writer/reader, exporter registry, chunked export, finalize, locks, reaper | FR-001–008, 020–023, 050, 053, 070–073, 082 | archive unit tests, deletion fidelity, lock concurrency, performance benchmark |
| 1 | Export API, download-link, grants, audit + redaction, `export.completed` webhook, web settings page (export panel) | FR-010–015, 081 | authz matrix, no-link-leak, webhook payload key set |
| 2 | Schedules, dispatcher, retention, destinations, egress wrapper and botocore hook, delivery + notifications, admin allow-list | FR-025–035 | egress suite (all destination kinds), schedule validation, delivery failure path |
| 3 | Import pipeline: unlock, verify, safe tar, validation, transforms | FR-051–052, 054, 060–067, 024 | integrity suite, transform corpus |
| 4 | Clone and migrate writers, reference closure, id conflicts, members/roles, assets, report, import UI | FR-040–049, 083 | round-trip fidelity, member/role caps, conflict, hostile asset labels |
| 5 | Restore-from-URL, trusted sources (workspace + instance), cross-instance, `vault_decrypt` command | FR-080, 052 (cross-instance) | restore-from-URL suite, cross-instance migration |

## Risks

- **Large single import transaction** (100k+ rows): mitigated by `bulk_create` batching, a raised `statement_timeout` for the import transaction only, and testing at 100k issues. If WAL or lock pressure turns out too high, the fallback is staging tables, which would need a design change and is recorded here.
- **botocore `before-send` coupling**: pinned to boto3 1.34.96. Contract tests exercise put/multipart/head/delete through the hook so a boto upgrade that changes behaviour is caught.
- **Grants model divergence**: everything goes through `policy.can_manage_exports`, so switching to Grants later is a single change.
- **Download links are bearer tokens for up to 10 minutes**: accepted by the spec. Mitigated by per-request minting, no persistence, `no-store`, and the `attachment` disposition.

## Complexity Tracking

| Violation / deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Self-managed `local` key provider uses an instance KEK (`VAULT_KEK`) that can unwrap every workspace key on that instance (partial tension with FR-071) | Self-managed installs have no KMS. Without some root key, scheduled backups could not encrypt unattended. | Requiring a KMS for self-managed would block the 1.11 self-managed rollout and air-gapped customers. On self-managed the operator is the customer, so no third party holds the key. Multi-tenant (Cloud, `IS_SELF_MANAGED=False`) is **forced** onto `aws_kms` at startup, and there is no platform recovery key in any mode. |
| New `plane/vault/` domain package (about 40 modules) | Crypto, archive, transform and egress logic must be unit-testable without HTTP and must not be scattered across views and tasks | Putting it in `plane/utils/` would mix security-critical code with generic helpers and make the `all_objects` ban and the registry completeness test harder to scope. |
| Custom archive container instead of zip/tar.gz | Needs streaming authenticated encryption, a signature over everything, and truncation detection for 50 GB files | ZIP lacks authenticated streaming and has a history of path traversal problems. gpg and age add native dependencies. |
