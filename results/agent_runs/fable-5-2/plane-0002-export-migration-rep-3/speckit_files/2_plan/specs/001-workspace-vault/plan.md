# Implementation Plan: Workspace Export, Backup & Migration Service ("Vault")

**Branch**: `001-workspace-vault` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-vault/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Vault adds three capabilities to a workspace, all admin-only and behind one instance switch that is off by default:

1. **Export** – a background job streams the workspace's live data and attachment files into a single encrypted archive in platform object storage; admins poll status and get a fresh 10-minute download link per request.
2. **Scheduled backup** – one schedule per workspace produces exports on a recurrence, enforces retention, and optionally delivers each archive to a customer-owned S3-compatible bucket or HTTPS endpoint.
3. **Import** – an archive (staged upload, platform-held archive, or HTTPS URL) is verified, validated and written into a new workspace (clone, new identifiers) or an existing one (migrate, identifiers preserved when collision-free).

Technical approach: everything is built inside the existing Django API (`apps/api`) and React web app (`apps/web`), following the repository's current layout. A new `plane/utils/vault/` package holds the engine (archive envelope, entity registry, transform interpreter, outbound guard, key management); new models live in `plane/db/models/vault.py`; endpoints in `plane/app/views/vault/`; Celery tasks in `plane/bgtasks/vault_*.py`. The design reuses what the repository already has: `plane.utils.url_security.pinned_fetch` / `plane.utils.ip_address.is_blocked_ip` for outbound safety, `cryptography` for AES-256-GCM, `zipfile` for the inner container, `boto3` for platform storage, `allow_permission`/`ROLE` for authorization, `webhook_send_task` for audit events, `WorkspaceMemberInvite` for members, and `validate_html_content` for rich-text sanitisation. No new Python or npm dependency is required.

The decisions behind this approach are in [research.md](./research.md); entities in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation scenarios in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, Django 5.2.17, DRF 3.18.3); TypeScript strict (`apps/web`, React + react-router + MobX; shared `packages/*`)

**Primary Dependencies**: Existing only — Celery 5.5 + django-celery-beat (background and periodic jobs), boto3 1.34 / botocore (platform storage; SigV4 signing for customer buckets), `cryptography` 50 (AES-256-GCM, HKDF), `requests` 2.33 via `plane.utils.url_security` (pinned outbound HTTP), `nh3` + `plane.utils.content_validator` (rich-text sanitisation), stdlib `zipfile`/`sqlite3`/`hashlib`. Frontend: `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`, `@plane/services`, `@plane/types`, `@plane/constants`.

**Storage**: PostgreSQL (new `vault_*` tables, one new column on `webhooks`); S3-compatible object storage (platform bucket: archives under `vault/archives/`, staged uploads under `vault/staging/`); Redis (DRF throttle counters, import progress); worker-local scratch directory (`VAULT_WORK_DIR`) for import unpacking.

**Testing**: pytest + pytest-django in the Docker test stack (`docker-compose-test.yml`), markers `unit` / `contract` / `slow`, under `apps/api/plane/tests/`; vitest in `packages/services`; `pnpm check` (oxfmt, OxLint, tsc) for the web app; `pnpm --filter=@plane/i18n sync:check` for locales.

**Target Platform**: Linux containers — API (gunicorn/uvicorn), Celery worker and beat, web (Vite build). Works with AWS S3 and MinIO (`USE_MINIO`).

**Project Type**: Web application (Django REST backend + React frontend in a pnpm/turbo monorepo).

**Performance Goals**: Export of a workspace with 100,000 work items in under 20 minutes (SC-001); export and import memory independent of workspace size (batched reads of 2,000 rows, 4 MiB encryption chunks, 16 MiB storage parts); status endpoints p95 < 200 ms.

**Constraints**: Download links ≤ 10 minutes and never persisted; no secret, link, storage key or key material in logs, webhooks, status responses or archives; every customer-supplied address goes through one outbound guard; imports verify the whole archive with key material before any write and are all-or-nothing; feature unreachable (404) when switched off; a stuck export claim clears within 1 hour; import/restore size capped at 50 GiB by default (`VAULT_MAX_ARCHIVE_BYTES`).

**Scale/Scope**: Per workspace: 1 manual export in flight, 1 schedule, 1 destination. ~9 new tables, ~20 REST endpoints, 6 Celery tasks (3 periodic), 1 workspace-settings area with four sections plus a clone entry on workspace creation, new strings in 23 locales.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholder principle names only), so the project has no ratified constitutional gates. Nobody was available to ratify one, and writing a constitution is a separate step (`/speckit-constitution`). The gates below are therefore taken from the repository's binding conventions in `AGENTS.md`, which is the closest thing to a constitution this repository has.

| Gate (source: `AGENTS.md`) | Pre-research | Post-design | How the design meets it |
|---|---|---|---|
| Use existing languages, frameworks and structure | PASS | PASS | Backend code goes in `plane/db/models`, `plane/app/{views,urls,serializers}`, `plane/bgtasks`, `plane/utils`; frontend in `apps/web/{app,components,store,hooks}` and `packages/{services,types,constants,i18n}`. No new app, service or package. |
| Dependencies via uv / `catalog:` only | PASS | PASS | No new dependency. `cryptography`, `boto3`, `requests`, `nh3` are already pinned. |
| All features require unit tests, existing framework per package | PASS | PASS (one noted gap) | pytest unit + contract suites for every backend module; vitest for the new `packages/services` client. `apps/web` has no test runner today, so UI components are covered by type/lint checks and the quickstart scenarios — same as every other web feature. |
| Migrations generated with `makemigrations`, lockfile committed | PASS | PASS | One `db` migration (`0126_…`) generated by the command, with `migrations_lockfile.txt`. |
| Strict TypeScript, oxfmt/OxLint clean | PASS | PASS | New TS is typed through `@plane/types`; `pnpm check` is a completion gate. |
| MobX stores in the app's `store/`; primitives from `@makeplane/propel`, composites from `@plane/blocks` | PASS | PASS | `apps/web/store/vault/`; no new primitives. |
| Translations: `en` is source of truth, all locales keep the same keys | PASS | PASS | New keys under `workspace-settings.json` for all locales via the `translate` skill; `sync:check` is a completion gate. |
| New `.py`/`.ts`/`.tsx` files carry the `COPYRIGHT.txt` header; PRs target `preview` | PASS | PASS | Called out as a task-level rule. |
| Errors handled with try/except and proper types, logged appropriately | PASS | PASS | Vault defines typed errors with stable codes; `log_exception` is used with redaction so no secret reaches logs. |

No violations requiring justification. Complexity that goes beyond the simplest possible build is driven by explicit spec requirements and is recorded in Complexity Tracking for transparency.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── archive-format.md
│   ├── transform-dsl.md
│   └── webhook-events.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── migrations_lockfile.txt                  # rewritten by makemigrations
└── plane/
    ├── celery.py                            # + 3 beat entries (dispatch, retention, reaper)
    ├── settings/common.py                   # + VAULT_* settings, throttle rates, CELERY_IMPORTS
    ├── db/
    │   ├── models/vault.py                  # new models (see data-model.md)
    │   ├── models/webhook.py                # + Webhook.vault flag
    │   ├── models/__init__.py               # exports
    │   └── migrations/0126_*.py             # generated
    ├── app/
    │   ├── serializers/vault.py
    │   ├── urls/vault.py                    # registered in app/urls/__init__.py
    │   └── views/vault/
    │       ├── base.py                      # VaultBaseEndpoint: feature switch → 404, audit helper
    │       ├── export.py                    # start / list / status / download-link
    │       ├── schedule.py                  # schedule + destination + test
    │       ├── encryption.py                # key info, transfer-secret issuance
    │       ├── upload.py                    # staged multipart upload
    │       ├── importer.py                  # migrate + clone start / status / cancel
    │       └── audit.py
    ├── throttles/vault.py                   # restore-from-URL per-workspace and per-user
    ├── bgtasks/
    │   ├── vault_export_task.py             # run export, finalize, emit webhook, enqueue delivery
    │   ├── vault_delivery_task.py           # push to customer destination with bounded retries
    │   ├── vault_import_task.py             # fetch → verify → validate → write
    │   └── vault_maintenance_task.py        # dispatch due backups, retention, stale-job reaper
    ├── license/api/views/instance.py        # + is_workspace_vault_enabled in instance config
    ├── utils/
    │   ├── instance_config_variables/core.py  # + ENABLE_WORKSPACE_VAULT
    │   └── vault/
    │       ├── __init__.py
    │       ├── config.py                    # feature switch + limits
    │       ├── errors.py                    # typed errors, stable codes, redaction
    │       ├── audit.py                     # record() with allow-listed metadata
    │       ├── keys.py                      # workspace keys, key wrapping, transfer secret, secret box
    │       ├── envelope.py                  # chunked AES-256-GCM stream writer/reader
    │       ├── container.py                 # safe ZIP writer/reader (layout, limits)
    │       ├── manifest.py                  # manifest schema, versions, upgrade steps
    │       ├── storage.py                   # VaultObjectStore over platform S3 (multipart, presign, purge)
    │       ├── outbound.py                  # the single outbound guard
    │       ├── destinations.py              # S3 (SigV4 over guard) and HTTPS delivery clients
    │       ├── registry.py                  # entity specs: queryset, fields, live parents, writers
    │       ├── exporter.py                  # snapshot read → container → envelope → parts
    │       ├── transforms.py                # declarative transform validator + interpreter
    │       ├── importer.py                  # preflight (validate, collisions, roles) and writer
    │       └── schedule.py                  # recurrence validation and next-run computation
    └── tests/
        ├── factories.py                     # + vault factories
        ├── unit/utils/vault/                # envelope, container, manifest, transforms, outbound, keys, registry, schedule
        ├── unit/bg_tasks/test_vault_*.py    # export, delivery, import, maintenance
        ├── unit/models/test_vault_models.py
        └── contract/app/test_vault_*_app.py # authz matrix, scoping, feature switch, links, imports

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/
│   ├── page.tsx                             # sections: exports, backups, import, encryption
│   └── header.tsx
├── app/(all)/create-workspace/              # + "clone from archive" entry point
├── components/vault/                        # export list, schedule form, destination form, import wizard,
│                                            #   transfer-secret dialog, clone form, audit list
├── store/vault/                             # MobX stores, registered in root.store.ts
└── hooks/store/use-vault.ts

apps/admin/app/(all)/(dashboard)/workspace/  # + instance toggle for ENABLE_WORKSPACE_VAULT

packages/
├── services/src/vault/                      # VaultService + multipart upload helper (+ vitest)
├── types/src/vault.ts                       # request/response types; instance config flag
├── constants/src/vault.ts                   # statuses, limits, error codes
├── constants/src/settings/workspace.ts      # + settings nav entry (admin only)
└── i18n/src/locales/*/workspace-settings.json  # + vault keys, all locales
```

**Structure Decision**: Web application using the repository's existing split — Django backend in `apps/api/plane` and React frontend in `apps/web` with shared code in `packages/*`. Vault is not a new Django app: its models join the `db` app (single migration graph and lockfile), and its engine is a `plane/utils/vault/` package so that views and tasks stay thin and the security-critical pieces (envelope, container, transforms, outbound guard) are pure, independently unit-testable modules. The existing issue CSV/XLSX/JSON exporter (`export_task.py`, `ExporterHistory`) is left untouched.

## Implementation Phases

Ordered to match the spec's story priorities; each phase is independently shippable behind the switch.

| Phase | Delivers | Stories / FRs |
|---|---|---|
| A. Foundations | Feature switch, models + migration, audit recorder, key management, envelope, container, object store, typed errors/redaction | FR-012, FR-041–FR-044 |
| B. Export & download | Entity registry with per-entity deletion tests, snapshot exporter, atomic claim + heartbeat + reaper, multipart finalize, status and download-link endpoints, webhook event, web UI export section | US1; FR-001–FR-011, FR-013 |
| C. Scheduled backups | Schedule CRUD, dispatcher, retention, outbound guard, destinations (S3 + HTTPS), delivery with retries, web UI backup section | US3; FR-014–FR-024 |
| D. Import core & clone | Staged upload, verify/unpack, manifest + record validation, transform interpreter, clone writer (new ids, assets, invitations), status/report, clone UI | US2; FR-025–FR-036, FR-038–FR-039 |
| E. Migrate & cross-instance | Collision preflight, id-preserving writer, restore-from-URL with throttles, transfer secret issuance and use, format-version upgrade path, import UI | US4; FR-033, FR-037, FR-040, FR-043 |
| F. Hardening | Hostile-archive suite (SC-007), internal-address suite (SC-006), log/webhook/response secret scan (SC-010), 100k-item performance run (SC-001), locale sync | SC-001–SC-011 |

## Post-Design Constitution Re-check

Re-evaluated after Phase 1 (data model, contracts, quickstart): all gates in the table above still pass. The design added no dependency, no new project/package, and one migration. The only deliberate departure from "simplest thing" is listed below.

## Complexity Tracking

> No gate violations. The rows below record non-trivial design choices that a reviewer might read as over-engineering, with the requirement that forces each one.

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| Custom chunked AEAD envelope around a ZIP container | FR-025/FR-041: whole-archive authenticity tied to key material, tamper and truncation detection, bounded memory | Password-protected ZIP (weak, not authenticated end to end); Fernet (whole payload in memory); in-manifest checksum (forgeable, explicitly ruled out by the spec) |
| SigV4-signed S3 calls sent through the outbound guard instead of a boto3 client for customer buckets | FR-020/FR-022: boto3 resolves and connects on its own, which would be a destination type that bypasses the guard | boto3 with a pre-validated endpoint (re-resolves at connect: DNS rebinding and redirect exposure) |
| New `VaultAuditRecord` table | FR-012 requires a durable audit trail; the repository has none (`APIActivityLog` covers only external API-token requests and stores path + query) | Application logs only (not durable, not queryable by admins, wider access) |
| Separate staged multipart upload endpoints | Archives up to 50 GiB cannot pass through Django (`DATA_UPLOAD_MAX_MEMORY_SIZE` is 5 MiB) or a single presigned POST (5 GiB S3 limit) | Single presigned POST as used for assets (size limit); streaming through the API (ties up web workers) |
