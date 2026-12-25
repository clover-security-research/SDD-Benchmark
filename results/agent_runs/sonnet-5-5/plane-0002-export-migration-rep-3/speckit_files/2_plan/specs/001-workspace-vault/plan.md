# Implementation Plan: Workspace Vault (Export, Backup & Migration)

**Branch**: `001-workspace-vault` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-vault/spec.md`

## Summary

Vault adds full-fidelity, encrypted workspace archives: export + secure per-request download, scheduled backups with SSRF-guarded customer destinations, clone/migrate import, restore-from-URL, and a closed-set transform DSL. It is implemented as a new Django app-module inside `apps/api` (`plane/vault/`), reusing Celery, the existing S3/MinIO storage settings, the SSRF-safe `pinned_fetch` client (`plane/utils/url_security.py`), `plane.utils.ip_address`, and the `allow_permission`/`ROLE` permission layer. Security-critical choices (decided in [research.md](./research.md)): per-workspace envelope encryption (AES-256-GCM chunked, DEK wrapped by a per-workspace KEK that is itself wrapped by an instance master secret held outside the DB, no platform-wide recovery key), authenticity via HMAC-SHA256 over the manifest and chunk digests keyed from the workspace key, atomic Redis `SET NX EX` in-flight claims, per-request presigned links never persisted, and a streaming, allow-list-only archive reader. A small admin UI in `apps/web` follows in later phases; the backend is the contract-bearing part and is planned in full here.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`); TypeScript (strict) for web UI in `apps/web`

**Primary Dependencies**: Django 5.2, DRF, Celery 5.5 + django_celery_beat (DatabaseScheduler), boto3 1.34, `cryptography` 50 (already pinned; AESGCM/HKDF/HMAC), `requests` 2.33 (via `pinned_fetch`), Redis (existing cache/Celery broker). No new third-party dependency is required. GCS destinations use the S3-interoperability (HMAC key) endpoint through boto3, avoiding a new SDK.

**Storage**: PostgreSQL (new tables, see [data-model.md](./data-model.md)); object storage via existing S3/MinIO (`AWS_S3_*` settings) under a private `vault/<workspace_id>/` prefix; Redis for in-flight claims and rate limits.

**Testing**: pytest (`plane/tests/unit`, `plane/tests/contract`), run through `docker-compose-test.yml`; web via the existing vitest setup if UI is built.

**Target Platform**: Linux server (Docker/K8s Plane deployment, self-managed and Cloud)

**Project Type**: Web application, backend-led (Django API + Celery workers, React web app)

**Performance Goals**: 100k-issue workspace exported <20 min (SC-001); constant memory irrespective of workspace size.

**Constraints**: Streaming/chunked I/O (64 MiB max in memory per chunk, default 8 MiB); archive limits default: 50 GiB total, 2M files, 20:1 expansion ratio, 2 h wall time (all instance-configurable); download links 10 min; restore-from-URL 5/hour/workspace.

**Scale/Scope**: ~12 entity exporters/importers, 6 new models, ~18 endpoints, 5 Celery tasks, delivered in six phases behind a flag.

**Resolved unknowns** (full detail in research.md): authenticity mechanism (HMAC keyed from workspace key), feature-flag mechanism (instance configuration `VAULT_ENABLED`, no flag service exists), Grants dependency (not present; interim `ROLE.ADMIN` check behind a single `can_export`/`can_import` seam), cron scheduling (own `VaultBackupSchedule` + a minute-tick dispatcher task rather than per-row beat entries).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so no constitution gate can fail. The repository's own rules in `AGENTS.md` are applied as the effective gates:

| Gate (AGENTS.md) | Status |
|---|---|
| New models via `makemigrations <app> -n <name>`; commit `migrations_lockfile.txt` | Planned (phase 1 migration) |
| `uv`-managed deps only; no new deps | Pass: none needed |
| Ruff lint config `apps/api/ruff.toml` | Pass |
| Tests for all features (pytest, existing framework) | Pass: test-per-FR plan in quickstart |
| `COPYRIGHT.txt` header on new `.py`/`.ts`/`.tsx` | Planned |
| Translations: en source + all locales, `sync:check` | Planned for UI strings |
| PRs target `preview` | Noted |

Post-design re-check: pass. No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── vault-api.openapi.yaml
│   ├── archive-format.md
│   └── transform-dsl.md
├── checklists/
└── tasks.md             # created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
apps/api/plane/
├── vault/                         # new, self-contained feature package
│   ├── __init__.py
│   ├── flags.py                   # VAULT_ENABLED check, permission seam (can_export/can_import)
│   ├── crypto/                    # envelope keys, chunked AES-GCM stream, HMAC manifest auth, audit
│   ├── archive/                   # writer, safe reader (limits, traversal), manifest schema
│   ├── exporters/                 # one module per entity; all use live-only manager (FR-010)
│   ├── importers/                 # per-entity importers, id remap, member/role reconciliation
│   ├── transforms/                # closed-set DSL parser/validator/executor, safe path/template
│   ├── egress.py                  # destination + restore-URL validation on pinned_fetch / ip_address
│   ├── destinations/              # s3, gcs(S3-interop), https push clients (credential decrypt at use)
│   ├── services/                  # export_service, import_service, backup_service, download_service
│   └── throttles.py               # restore-from-URL rate limit
├── db/models/vault.py             # VaultExportJob, VaultArchive, WorkspaceKey, BackupSchedule,
│                                  #   BackupDestination, BackupRun, ImportJob
├── app/views/vault/               # DRF views (workspace-scoped, flag + permission gated)
├── app/serializers/vault.py
├── app/urls/vault.py              # mounted at workspaces/<slug>/vault/...
├── bgtasks/vault_*.py             # export, import, backup_dispatch, retention, restore_fetch
└── tests/{unit,contract}/vault/   # per-FR tests incl. hostile-archive and soft-delete-per-entity suites
apps/web/                          # phase 2+: Vault settings page (exports, backups, import); i18n in packages/i18n
```

**Structure Decision**: Backend-led feature isolated in `plane/vault/` with thin model/view/url/task entry points placed in the repo's existing locations (`db/models`, `app/views`, `app/urls`, `bgtasks`) so conventions and discovery (model `__init__` exports, URL include, Celery autodiscovery) match the codebase. The existing `ExporterHistory`/`export-issues` CSV/XLSX/JSON export is left untouched; Vault is a separate flow.

## Phasing (mirrors spec priorities)

1. P1 Export/download: models, keys, archive writer, export job, status/download endpoints, audit webhook, flag.
2. P1 Backups: schedules, destinations, egress guard, retention, run history.
3. P2 Clone and migrate: safe reader, importers, id remap, members/roles reconciliation.
4. P3 Restore from URL, then transform DSL (shared archive reader from phase 3).

## Complexity Tracking

No constitution violations. (Custom crypto layout is justified in research.md: it is composed from `cryptography` primitives, not a new algorithm.)
