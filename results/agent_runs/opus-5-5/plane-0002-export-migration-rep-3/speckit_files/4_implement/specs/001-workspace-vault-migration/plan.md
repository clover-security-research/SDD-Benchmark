# Implementation Plan: Workspace Export, Backup & Migration ("Vault")

**Branch**: `001-workspace-vault-migration` | **Date**: 2026-11-27 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-vault-migration/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Vault adds three capabilities, all behind `FEATURE_VAULT`:
- full-fidelity, admin-only, encrypted **workspace export**;
- **scheduled backups** with retention and optional push to customer-owned S3, GCS, S3-compatible or HTTPS destinations;
- **clone/migrate import** of an archive into a new or existing workspace, with a closed transform DSL.

**Technical approach.** Everything is built inside the existing Django API (`apps/api/plane`) and web app (`apps/web`). No new service and no new Python dependencies are added.

**Export.** Exports are Celery jobs on a dedicated `vault` queue:
1. A declarative entity registry builds every queryset through one `live_queryset()` function. It excludes soft-deleted records and children of soft-deleted parents for every entity type.
2. Rows stream as gzip JSONL chunks into a tar.
3. The tar is encrypted as a chunked AES-256-GCM stream under a per-archive DEK.
4. The result is uploaded with S3 multipart upload and becomes downloadable only after `CompleteMultipartUpload`.

**Keys.** DEKs are wrapped by a per-workspace key through a pluggable `KeyProvider`: AWS KMS per-workspace keys on Cloud, and a file-mounted master key on self-managed installs. Archives can also be protected by a passphrase (portable) or by a customer X25519 public key (customer destinations). Support recovery is opt-in per workspace and needs two-person approval.

**Downloads.** A download is a 302 to a freshly generated 5-minute presigned GET. The link is never stored, returned in a body, or logged.

**Single active export.** One active manual export per workspace is enforced by a PostgreSQL partial unique constraint, plus a heartbeat reaper so the claim expires if a worker dies.

**Egress.** All user-supplied outbound traffic goes through a Vault wrapper over the existing DNS-pinned `url_security` client: HTTPS-only, no userinfo, full blocked-range list, no proxies, redirects refused or re-validated. Bucket requests are SigV4-signed with botocore and sent through the pinned client, never through boto3 with a user-supplied endpoint.

**Import** runs in two passes on worker scratch:
1. **Verify**: AEAD, manifest HMAC, per-member hashes, tar-shape allow-list, decompression limits, schema, and transform-rule validation.
2. **Apply**: a single DB transaction with compensating file cleanup. IDs are remapped whenever they exist anywhere on the instance. Members become invitations capped at the importer's role. Files are restored only from inside the archive.

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2.17, DRF 3.18.3) for `apps/api`; TypeScript (strict) with React and React Router (Vite) for `apps/web`

**Primary Dependencies**:
- **Already in `apps/api/pyproject.toml`; no additions**: Celery 5.5 with django_celery_beat, `cryptography` 50 (AES-GCM, HKDF, Scrypt, X25519, AES-KW), boto3/botocore (platform storage and SigV4 signing only), requests 2.33 via `plane.utils.url_security` (pinned egress), `zxcvbn`, `pytz`, and the stdlib `tarfile`/`gzip`.
- **Web**: MobX, `@makeplane/propel`, `@plane/blocks`, `@plane/services`, `@plane/types`, `@plane/i18n`, `@plane/constants`.

**Storage**:
- PostgreSQL: new `Vault*` tables in app `db`, and a `vault` column on `webhooks`.
- Platform object storage (S3/MinIO via `S3Storage`) under the private prefixes `vault/archives/…` and `vault/imports/…`.
- Worker-local scratch dir (`VAULT_SCRATCH_DIR`) for import verification.
- Key material lives in AWS KMS, or behind a file-mounted master key for the `local` provider.

**Testing**:
- pytest with pytest-django, factory-boy, freezegun and pytest-mock, using the `unit`, `contract` and `slow` markers. Run via `docker-compose-test.yml`.
- vitest for `packages/services`.
- `pnpm check`, plus `pnpm --filter=@plane/i18n sync:check`.

**Target Platform**: Linux containers (API, worker, beat) for Plane Cloud and self-managed installs; modern browsers for the web app.

**Project Type**: Web application (Django REST backend, Celery workers, React web frontend) in a pnpm/turbo monorepo.

**Performance Goals**:
- A workspace with 100k issues and typical comments and attachments exports in under 20 min (SC-001). Budget: ≥ 20k rows/s serialization and ≥ 50 MB/s file streaming (R-20).
- Status endpoints p95 < 200 ms.

**Constraints**:
- Archives up to 50 GB.
- Decompression ratio ≤ 100:1.
- ≤ 200 transform rules and ≤ 50 helpers.
- Restore-from-URL timeout 60 min. Rate limits of 5 per user per hour and 10 per workspace per day.
- Download links ≤ 10 min (5 min chosen).
- Retention 1–365 days, default 30.
- Flat memory use during export and import (streaming).
- No new third-party dependencies.

**Scale/Scope**:
- Workspaces with more than 100k issues and about 1M child rows.
- One schedule per workspace, dispatched by a single beat task.
- About 40 exported entity types (see the registry in [data-model.md](./data-model.md)).
- 6 user stories (P1–P4).

All Technical Context unknowns were resolved in [research.md](./research.md) (R-01 to R-22). No `NEEDS CLARIFICATION` items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has placeholder principles and no ratified rules. Filling it is the separate `/speckit-constitution` step and was not part of this request. To keep a real gate, the plan is checked against the repository's binding rules in `AGENTS.md`, plus the spec's non-negotiable security requirements.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---------------|-----------|-------------|----------|
| G1 | Use the repo's languages, frameworks and structure (user input, AGENTS.md) | PASS | PASS | Django models in `plane/db/models`, views in `plane/app/views`, tasks in `plane/bgtasks`, MobX store in `apps/web/store`, services in `packages/services`, types in `packages/types` (R-01, R-21) |
| G2 | Every feature has unit tests in the package's existing framework (AGENTS.md: Testing) | PASS | PASS | pytest unit, contract and slow suites, plus vitest for the service (R-22, quickstart) |
| G3 | Migrations are generated with `makemigrations` and committed with `migrations_lockfile.txt`, never hand-edited (AGENTS.md: Migrations) | PASS | PASS | A single `db/0126_vault` migration (data-model.md header) |
| G4 | Backend deps go through uv with `pyproject.toml` and `uv.lock` committed (AGENTS.md) | PASS | PASS | No new dependencies (Technical Context) |
| G5 | New `.py`, `.ts` and `.tsx` files carry the `COPYRIGHT.txt` header (AGENTS.md: Pull requests) | PASS | PASS | Applies to every file in the Project Structure below |
| G6 | Translations: `en` is the source and every locale has the same keys, edited via the `translate` skill and checked with `sync:check` (AGENTS.md) | PASS | PASS | Keys go under `workspace_settings.settings.vault.*` in all 22 locales (R-21) |
| G7 | Components: primitives from `@makeplane/propel`, composites from `@plane/blocks` subpath imports; internal packages via `workspace:*` (AGENTS.md) | PASS | PASS | R-21 |
| G8 | Strict TypeScript, OxLint and oxfmt clean (`pnpm check`) | PASS | PASS | quickstart "Automated suites" |
| G9 | Security requirements FR-002 and FR-004 (admin-only, re-checked every request), FR-007 to FR-009 (no stored or logged links) and FR-017 (egress) are met by design rather than by later hardening (spec "Decisions that differ from the PRD") | PASS | PASS | R-03, R-04, R-09; [rest-api.md](./contracts/rest-api.md) global rules; [egress-policy.md](./contracts/egress-policy.md) |
| G10 | No platform-wide decryption key (FR-036) | PASS | PASS | R-06: per-workspace KMS key or local WKEK; recovery is opt-in per workspace; no `VAULT_RECOVERY_KEY` |

**Codebase findings that shaped the design.** These are not gate failures:
- `WorkSpaceAdminPermission` also admits Members, so Vault uses its own admin-only check (R-03).
- `APIActivityLog` persists response bodies for API-key calls, which is why downloads are 302-only and Vault is app-API-only in v1 (R-04).
- `FileAsset.is_deleted` is separate from `deleted_at` (R-08).
- `url_security` allows `http` and userinfo, and boto3 is not DNS-pinned (R-09).
- There is no existing audit log and no workspace-creation limit (R-14, R-18).

**Result**: all gates pass, before and after design. The items under Complexity Tracking are justified deviations from "simplest possible", not gate violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault-migration/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R-01..R-22
├── data-model.md        # Phase 1: Vault models, state machines, entity registry
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── rest-api.md        # App API endpoints, payloads, error codes
│   ├── archive-format.md  # .plvault v1 container + verification order
│   ├── transform-dsl.md   # Closed rule/helper grammar + negative vectors
│   ├── egress-policy.md   # Outbound request policy for all Vault egress
│   └── webhook-events.md  # vault_export / vault_backup / vault_import payloads
├── checklists/requirements.md   # (from /speckit-specify)
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── db/models/
│   │   ├── vault.py                    # NEW: VaultExportJob, VaultArchive, VaultWorkspaceKey, VaultRecoveryKey,
│   │   │                               #      VaultRecoveryRequest, VaultExportPublicKey, VaultBackupSchedule,
│   │   │                               #      VaultBackupDestination, VaultImportJob, VaultImportInviteGrant, VaultAuditEntry
│   │   ├── webhook.py                  # + Webhook.vault BooleanField
│   │   └── __init__.py                 # export new models
│   ├── db/migrations/0126_vault.py     # generated
│   ├── app/
│   │   ├── permissions/vault.py        # NEW: VaultFeatureEnabled, admin-only checks (not WorkSpaceAdminPermission)
│   │   ├── serializers/vault.py        # NEW: allow-listed read serializers; write-only credentials
│   │   ├── views/vault/                # NEW: export.py, archive.py, backup.py, destination.py, export_key.py,
│   │   │                               #      recovery.py, import_.py, audit.py
│   │   ├── views/workspace/invite.py   # + consume VaultImportInviteGrant on accept
│   │   └── urls/vault.py               # NEW; registered in app/urls/__init__.py
│   ├── license/api/views/instance.py   # + config.is_vault_enabled
│   ├── throttles/vault.py              # NEW: import/restore-url user+workspace throttles
│   ├── bgtasks/
│   │   ├── vault_export_task.py        # NEW: run export / scheduled backup, push to destination
│   │   ├── vault_import_task.py        # NEW: fetch (url), verify, apply, cleanup
│   │   └── vault_maintenance_task.py   # NEW: dispatch schedules, reap stale jobs, retention, workspace purge
│   ├── celery.py                       # + beat entries; route vault_* tasks to "vault" queue
│   ├── settings/common.py              # + FEATURE_VAULT, VAULT_* settings, throttle rates, egress allow-lists
│   ├── utils/vault/                    # NEW domain package
│   │   ├── registry.py                 #   entity registry + live_queryset() + EXCLUDED_MODELS
│   │   ├── crypto.py                   #   chunked AES-GCM stream, header/TLV, HKDF, scrypt, X25519 wrap
│   │   ├── keys.py                     #   KeyProvider: aws_kms, local
│   │   ├── archive_writer.py           #   tar + gzip chunk writer → crypto stream → multipart sink
│   │   ├── archive_reader.py           #   pass-1 verifier (tar allow-list, hashes, bombs)
│   │   ├── egress.py                   #   validate_vault_url, vault_fetch, stream_to_file_capped
│   │   ├── destinations/               #   s3_signed.py (SigV4 via botocore, pinned send), https.py
│   │   ├── transform/                  #   schema.py, paths.py, template.py, order_expr.py, engine.py
│   │   ├── importer/                   #   planner.py (ID map/conflicts), apply.py, members.py, files.py
│   │   ├── audit.py                    #   record_vault_audit, assert_no_secrets
│   │   ├── webhooks.py                 #   vault_webhook_activity + payload serializer
│   │   ├── redaction.py                #   logging filter for presigned-URL params
│   │   └── cli/                        #   vault_keygen.py, vault_decrypt.py (standalone)
│   ├── db/management/commands/         # + vault_keygen.py, vault_decrypt.py, vault_inspect.py (dev)
│   └── tests/
│       ├── unit/utils/vault/           # test_crypto, test_archive_*, test_egress*, test_transform_*,
│       │                               # test_registry_completeness, test_export_soft_delete, test_import_*
│       ├── unit/bg_tasks/test_vault_*.py
│       ├── contract/app/test_vault_*.py   # per endpoint × role matrix; no-secrets assertions
│       └── fixtures/vault/             # valid + hostile archive builders
apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/
│   ├── page.tsx, header.tsx            # NEW: tabs Exports | Backups | Import | Audit (admin-only)
├── components/vault/                   # NEW: export-list, export-start-modal, passphrase-once-modal,
│                                       #      backup-schedule-form, destination-form, export-key-form,
│                                       #      import-wizard (clone/migrate, upload, url), import-report, audit-table
└── store/vault.store.ts                # NEW MobX store (wired in store/root.store.ts)
packages/
├── services/src/workspace/vault.service.ts   # NEW (+ vitest)
├── types/src/vault.ts                        # NEW; exported from index.ts
├── constants/src/settings/workspace.ts       # + "vault" settings entry, access: [ADMIN]
└── i18n/src/locales/<lang>/workspace-settings.json  # + workspace_settings.settings.vault.* (all locales)
```

**Structure Decision**: This is a web application in the existing monorepo. Backend code extends `apps/api/plane` following its existing app, view, url, task and util layering. Frontend code extends `apps/web` and the shared packages. The legacy per-project exporter (`ExporterHistory`, `export_task.py`, the `/settings/exports` page) is left untouched, as the spec assumes.

## Delivery phases

These map to the spec priorities and PRD rollout. They are the basis for `/speckit-tasks`.

1. **Foundation** (blocks everything):
   - flag, models and migration
   - permissions
   - registry with soft-delete tests
   - crypto and keys
   - audit and redaction
   - egress module
2. **US1 Export and download (P1)**: export task, single-active constraint and reaper, download redirect, webhooks, UI Exports tab.
3. **US2 Clone (P2)**: archive reader (pass 1), importer apply for clone, members as invitations, file restore, UI Import (clone).
4. **US3 Backups (P2)**: schedule and dispatcher, retention, destinations (signed S3/GCS/S3-compatible, HTTPS), export keys and recipient wrap, failure notifications, UI Backups tab.
5. **US4 Migrate (P3)**: conflict planner (remap/fail), passphrase archives, multipart upload import, rollback tests.
6. **US5 Transforms (P3)**: DSL validator and engine, negative vectors.
7. **US6 Restore from URL (P4)**: URL source, redirect re-validation, capped streaming, throttles.
8. **Cross-cutting**: recovery opt-in and two-person approval, 100k benchmark, i18n sync, docs.

## Complexity Tracking

> These deviations from "simplest possible" are justified as follows. No constitution or AGENTS.md gate is violated.

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Custom chunked AEAD container instead of an off-the-shelf encrypted ZIP | Streaming 50 GB archives, truncation detection, and authenticity before plaintext is processed (FR-034) | Encrypted ZIP is weak or non-standard and cannot be verified in a stream. Fernet is whole-message with a 33% size blow-up |
| `KeyProvider` abstraction with two backends | Cloud needs KMS per-workspace keys (FR-035, FR-036). Self-managed installs often have no KMS | A KMS-only design would break self-managed installs. A `SECRET_KEY`-derived key is a platform-wide key in plain settings, which the spec forbids |
| Hand-assembled SigV4 requests sent through the pinned client | Custom bucket endpoints must be DNS-pinned and SSRF-checked (FR-017, US3-AS3/AS4) | boto3 does its own DNS resolution, which leaves the rebinding window open. Socket-level hooks into botocore are brittle |
| Hand-written transform parser and evaluator | Closed grammar with no attribute access and no code execution (FR-030 to FR-033) | `str.format`, Jinja and `eval`-like libraries expose attribute traversal or code execution. `simpleeval` and `jsonschema` would be new dependencies |
| Dedicated `vault` Celery queue | Long exports must not starve existing queues (webhooks, emails) | The shared default queue lets a 20-minute job delay user-facing tasks |
| Two-pass import with scratch storage | Nothing may be written before the whole archive is verified (FR-028, FR-034) | A single streaming pass would have to write before reaching later members or `manifest.sig` |
