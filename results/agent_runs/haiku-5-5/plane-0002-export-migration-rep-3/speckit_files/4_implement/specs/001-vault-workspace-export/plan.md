# Implementation Plan: Vault — Workspace Export, Backup & Migration

**Branch**: `001-vault-workspace-export` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-vault-workspace-export/spec.md`

## Summary

Vault adds four capabilities to the Plane API and web app: (1) a background full export of a workspace into a single encrypted archive, downloadable only by admins and the requester through short-lived links; (2) scheduled backups with retention, delivered to a customer-owned S3-compatible bucket or HTTPS endpoint; (3) clone of a workspace into a new one; (4) migrate into an existing workspace, and restore from a URL. Clone, migrate and restore share one import pipeline that validates the archive (hash, encryption, transform directives) before any write and writes all-or-nothing.

The technical approach follows the existing repository patterns: Django/DRF views under `apps/api/plane/app`, domain logic under `apps/api/plane/utils`, Celery tasks under `apps/api/plane/bgtasks` scheduled through `django_celery_beat`, models under `apps/api/plane/db/models`, and settings UI under `apps/web/app/(all)/[workspaceSlug]/(settings)`. Vault does not reuse the existing issue exporter (`ExporterHistory`): that feature stores a presigned URL on the row and cannot meet FR-007. Vault reuses the existing SSRF guard (`plane/utils/ip_address.py`), the S3 storage configuration, Celery, `django_celery_beat`, and the outgoing webhook pipeline. Every decision taken where the spec or the repository left a gap is recorded in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`); TypeScript/React for `apps/web`

**Primary Dependencies**: Django 5.2.17, Django REST Framework 3.18.3, Celery 5.5.3 with django_celery_beat 2.9.0 (DatabaseScheduler), django-storages 1.14.6 and boto3 1.34.96, cryptography 50.0.0 (AES-GCM), requests 2.33.0 (HTTPS destinations), redis 5.0.4 / django-redis 7.0.0 (short-lived locks and rate limits). No new third-party dependency is planned.

**Storage**: PostgreSQL (new `vault` tables and a partial unique constraint for the manual-export limit); Vault-managed S3-compatible bucket for chunks and archives (separate prefix, never publicly readable); customer destinations (S3-compatible, GCS via its S3-interoperability endpoint, or HTTPS upload).

**Testing**: pytest 9 with pytest-django under `apps/api/plane/tests` (markers `unit`, `contract`, `smoke`; `--strict-markers`), run in the isolated `docker-compose-test.yml` stack. Web tests use the existing per-package framework of `apps/web`.

**Target Platform**: Linux containers: Django API (gunicorn), Celery workers and Celery beat, Postgres, Redis, RabbitMQ broker, S3-compatible object storage.

**Project Type**: Web service (Django API and Celery workers) with a web UI for workspace settings.

**Performance Goals**: A 100,000-issue export completes within 20 minutes (FR-010, SC-001). Chunked writes keep memory bounded by chunk size, not workspace size. 99% of scheduled backups are delivered within 1 hour of their scheduled time, excluding destination outages longer than the retry window (SC-007).

**Constraints**:
- Download links are 10-minute, presigned, minted per request, and never stored on a job or returned by a status view (FR-007).
- Every customer-supplied outbound address passes the SSRF guard before a connection, and again on each redirect (FR-019, FR-027, SC-005).
- Secrets (destination credentials, workspace keys, recovery key) never appear in responses, webhooks, activity logs or errors (FR-018).
- Transform directives are data, not code. No `eval`, no `exec`, no unrestricted Python expressions (FR-034, FR-035).
- Import is all-or-nothing and writes nothing before validation passes (FR-028, SC-004).
- The whole feature is off unless the Vault flag is on (FR-041).
- Migrations are generated with `makemigrations` and the lockfile is committed with them (AGENTS.md).

**Scale/Scope**: Per-workspace exports up to 100,000+ issues plus attachments; per-workspace schedules (retention 1–365 days); restore-from-URL rate-limited to 10 starts per workspace per hour. Out of scope for v1: customer-managed keys, field-level redaction, DSAR flow, HA/replication (spec §Scope).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has no ratified principles. The gates below are therefore taken from the repository's binding rules in `AGENTS.md` and from the spec's own requirements. The gate source is recorded here so that a later constitution can replace it.

| Gate | Source | Status |
|------|--------|--------|
| Feature has unit tests and uses the package's existing test framework | AGENTS.md (Testing) | PASS: test plan in quickstart.md and tasks |
| Migrations generated with `makemigrations`; `migrations_lockfile.txt` committed with them | AGENTS.md (Migrations) | PASS: planned for every model change |
| Python dependencies managed through uv; no new dependency unless pinned | AGENTS.md (Backend dependencies) | PASS: design uses only dependencies already pinned |
| New `.py`, `.ts`, `.tsx` files carry the COPYRIGHT.txt header | AGENTS.md (Pull requests) | PASS: required for every new file |
| Web primitives from `@makeplane/propel`; Plane-specific composites from `@plane/blocks` | AGENTS.md (Components) | PASS: UI plan uses existing settings patterns |
| Stores in each app's `store/` folder | AGENTS.md (State) | PASS: Vault web state goes in `apps/web/store` |
| Spec FR-041: gated behind a platform feature flag | spec.md | PASS: `VAULT_ENABLED` gate on every entry point (research.md R-06) |
| Spec FR-005, FR-006, FR-007: download authorization and link lifetime | spec.md | PASS: designed in contracts/vault-api.md |

**Result**: No gate violations. No unjustified complexity. Complexity Tracking is not needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-vault-workspace-export/
├── spec.md                 # Feature specification (input)
├── plan.md                 # This file (/speckit-plan output)
├── research.md             # Phase 0: decisions R-01 … R-14
├── data-model.md           # Phase 1: entities, fields, state transitions
├── quickstart.md           # Phase 1: runnable validation guide
├── contracts/
│   ├── vault-api.md        # HTTP endpoints (app API), auth, responses, errors
│   ├── archive-format.md   # Bundle layout, manifest, hashing, encryption envelope
│   ├── transform-directives.md  # Directive grammar and validation rules
│   └── webhook-events.md   # export.completed payload
├── checklists/
│   └── requirements.md
└── tasks.md                # Produced by /speckit-tasks (NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/vault.py                 # NEW: Vault models (see data-model.md)
│   │   ├── models/webhook.py               # CHANGE: add `export` event flag
│   │   └── migrations/00NN_vault_*.py      # NEW: generated; migrations_lockfile.txt updated
│   ├── utils/vault/                        # NEW: domain logic, no HTTP
│   │   ├── flags.py                        # VAULT_ENABLED gate
│   │   ├── crypto.py                       # envelope encryption (AES-256-GCM, per-workspace KEK)
│   │   ├── archive_format.py               # manifest, content hash, bundle read/write
│   │   ├── entity_writer.py                # chunked, live-only (soft-delete filtered) entity export
│   │   ├── entity_reader.py                # archive → staging records
│   │   ├── transforms.py                   # directive validation + restricted evaluator
│   │   ├── egress.py                       # outbound guard wrapper: resolve, pin, redirect re-check
│   │   ├── destinations.py                 # S3-compatible and HTTPS delivery
│   │   ├── importer.py                     # clone / migrate pipeline (validate, then write)
│   │   └── activity.py                     # workspace activity log writes (no secrets)
│   ├── bgtasks/
│   │   ├── vault_export_task.py            # NEW: chunked export + finalize
│   │   ├── vault_backup_task.py            # NEW: scheduled run + retry policy
│   │   ├── vault_import_task.py            # NEW: clone / migrate / restore-from-URL
│   │   ├── vault_maintenance_task.py       # NEW: retention, stale-lease sweeper, chunk cleanup
│   │   └── webhook_task.py                 # CHANGE: map export.completed to webhook delivery
│   ├── app/
│   │   ├── serializers/vault.py            # NEW
│   │   ├── views/vault/                    # NEW: exports, downloads, schedules, destinations, imports, activity
│   │   └── urls/vault.py                   # NEW; registered in app/urls/__init__.py
│   ├── settings/common.py                  # CHANGE: VAULT_* settings, CELERY_IMPORTS
│   └── celery.py                           # CHANGE: beat entries for maintenance and retention
└── plane/tests/
    ├── unit/vault/                         # NEW: crypto, format, transforms, egress, importer, writer
    ├── unit/bg_tasks/test_vault_*.py       # NEW: export, backup, import, maintenance
    ├── contract/app/test_vault_*.py        # NEW: authz matrix, download refusal, flag off, schedule API
    └── smoke/test_vault_smoke.py           # NEW: export → download → clone end to end (flag on)

apps/web/
└── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/   # NEW: export & download, backups, imports
    # Services, store, components follow the existing `exports` settings page
    # (apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/)
```

**Structure Decision**: Keep the repository's layout instead of creating a new Django app. Models live in `plane/db/models` (one module, `vault.py`), HTTP in `plane/app`, background work in `plane/bgtasks`, domain code in `plane/utils/vault` (the same place as `utils/exporters` and `utils/porters`), and UI in the existing workspace-settings route group. A separate Django app would add a second migrations lockfile entry and a second settings surface with no benefit. The `plane/utils/vault` package is kept free of HTTP and Celery imports so it can be unit-tested without a broker.

## Delivery Sequence

The spec's Appendix D phases map to these steps. Each step ends with its tests passing and the flag still off by default.

1. **Phase 0, export engine and encryption (User Story 1 foundation)**: models for keys, jobs and archives; chunked writer; envelope encryption; manifest and hash; manual-export limit (R-03).
2. **Phase 1, download, status and audit (User Story 1)**: authenticated download endpoint that mints 10-minute links (R-05); activity log (R-08); `export.completed` webhook (R-09).
3. **Phase 2, scheduler, destinations and egress guard (User Story 2)**: `django_celery_beat` schedules (R-04); destinations with write verification; egress guard with redirect re-check (R-07); retry policy; retention job.
4. **Phases 3 and 4, transforms, integrity, clone and migrate (User Stories 3 and 4)**: directive validator and evaluator (R-10); import pipeline with all-or-nothing staging (R-11); member and role reconstruction with caps; attachment restore with per-file hash check. Custom roles depend on the Grants work outside this repository (R-12).
5. **Phase 5, restore-from-URL and cross-instance (User Story 4)**: URL import through the egress guard, rate-limited (R-13); cross-instance key handover is gated on Identity and Infra (R-14).

## Complexity Tracking

Not applicable. No constitution violation requires justification.

## Open Items Carried Into Tasks

- The Grants model and custom roles (FR-030) do not exist in this repository. Import of archives that contain custom roles is refused until that dependency lands (R-12).
- The spec's compliance risk on deletion vs. archive retention and the Identity review of the link change are unchanged. They are not blockers for this plan, but they must be resolved before Cloud GA.
