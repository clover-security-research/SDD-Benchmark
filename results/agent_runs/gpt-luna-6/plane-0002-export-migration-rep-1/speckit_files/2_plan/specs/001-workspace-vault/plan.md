# Implementation Plan: Workspace Vault

**Branch**: `001-workspace-vault` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workspace-vault/spec.md`

## Summary

Add a workspace Vault domain to the existing Plane Django API and web application. Persist export/import jobs, backup policies, destinations, and audit outcomes in PostgreSQL; run archive creation, restore, scheduled delivery, and retention cleanup in Celery workers; store encrypted archive objects in configured S3-compatible storage; expose authenticated DRF endpoints; and add a Vault workflow to workspace settings. Use a versioned, manifest-based archive format, batch database reads/writes, stage artifacts before publishing, and reuse the repository's URL pinning and webhook infrastructure.

## Technical Context

**Language/Version**: Python 3.12, TypeScript, Django 5.2, React 19

**Primary Dependencies**: Django REST Framework 3.18, Celery 5.5 with Redis, PostgreSQL, boto3/django-storages, `cryptography`, existing workspace permission helpers, Plane web `APIService`/SWR/MobX patterns

**Storage**: PostgreSQL for job/policy/destination metadata; configured S3-compatible object storage for staged and completed archives and attachment payloads; external S3/GCS/S3-compatible/HTTPS destinations for configured copies

**Testing**: API pytest suite (`apps/api/plane/tests/{unit,contract,smoke}`); web package checks and existing app test conventions; migration graph/lockfile validation; i18n sync check

**Target Platform**: Plane self-managed and cloud deployments; Django API, Celery worker/beat, PostgreSQL, Redis, and configured object storage

**Project Type**: Existing multi-app web application with a Django/DRF backend and React/TypeScript frontend

**Performance Goals**: Export a workspace with 100,000 issues in under 20 minutes (SC-001); stream records and files in bounded batches; avoid loading the complete archive or attachment set into worker memory

**Constraints**: Enforce current membership/admin authorization on every request; exclude soft-deleted records by default; do not expose credentials or reusable download secrets; persist resumable job status; reject unsafe outbound targets using DNS-pinned connections; validate archive integrity and transforms before writes; keep archive schema and transformations deterministic across instances

**Scale/Scope**: One manual export per workspace at a time; recurring jobs across many workspaces; 100,000-issue performance target; full live workspace records, memberships, roles/grants, and referenced attachments; migration or clone into an existing/new target workspace

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the generated placeholder text (`[PRINCIPLE_*]`, `[SECTION_*]`, and `[GOVERNANCE_RULES]`); it defines no ratified project principles or gates. No constitution-specific violations can therefore be evaluated. The plan follows the repository instructions supplied for this checkout: Python dependencies use `uv`, generated migrations and `migrations_lockfile.txt` stay in sync, new Python/TypeScript files receive the copyright header, locale keys stay aligned, and app primitives use existing Plane/Propel conventions.

**Gate result**: Pass with repository-level constraints applied; there are no active constitution rules to waive.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── api.md
└── tasks.md              # Not created by this plan step
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/vault.py                 # Vault jobs, policies, destinations, audit events
├── db/models/__init__.py              # Export model symbols
├── db/migrations/                     # Generated migration(s) and migration lock update
├── app/views/vault/                   # DRF endpoints and serializers
├── app/urls/vault.py                  # Workspace Vault routes
├── bgtasks/vault_task.py              # Export, import, delivery, and cleanup jobs
├── celery.py                          # Periodic due-backup dispatch/retention schedules
├── utils/vault/                       # Manifest, archive, crypto, serializer, import services
└── tests/{unit,contract,smoke}/       # Unit and endpoint/flow coverage

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/
├── components/vault/                  # Export, schedule, import, job-status UI
├── services/vault/                    # Typed API client
└── store/                             # Only shared reactive state that needs persistence

packages/types/src/                    # Vault API and archive job types, if shared
packages/i18n/src/locales/*/           # Settings translations in all supported locales
```

**Structure Decision**: Keep Vault inside the existing `apps/api/plane` Django service rather than creating a new deployable service. Add a dedicated `utils/vault` domain package and API route group, while following the existing `plane.db.models`, `plane.app.views`, `plane.app.urls`, and `plane.bgtasks` conventions. Add a dedicated Vault settings route and service/client so the feature does not change the meaning of the existing issue exporter at `/settings/exports`.

## Design Decisions

- A Vault archive is a versioned single-file envelope containing an encrypted payload and a manifest. Use a fresh data-encryption key per archive with authenticated encryption; wrap it with an admin-managed archive passphrase for portability between instances. Never persist the passphrase in plaintext or include it in job responses, logs, audits, or webhooks. This passphrase requirement resolves the spec's missing portable-key handoff. Scheduled policies retain only an encrypted key-encryption credential. Recovery operators use a separate, access-controlled key envelope and every recovery decrypt is audited.
- Use a declarative JSON transform registry with stable transform IDs, schema-version bounds, strict input schemas, ordered application, and no dynamic imports/eval/template execution. Reject the complete import before mutation if any transform is unknown or invalid.
- Build archives from live workspace-scoped querysets using deterministic entity order and bounded iterators; stream attachment objects into the encrypted archive. Validate that an export is complete before setting its published object key and completed status. Stage import attachments and parsed records first, then apply database changes in a transaction and clean staged objects on failure.
- Use authenticated application endpoints for status and content. Re-check current workspace membership for every download request, stream byte ranges only inside the 10-minute authorization window, and avoid returning object-store presigned URLs to clients.
- Dispatch due backups through a periodic Celery beat scanner over persisted policy due times. Use database row locking/idempotency keys so overlapping beat ticks cannot schedule duplicate runs. Retention cleanup deletes expired artifact objects and records an auditable outcome.
- Reuse `plane.utils.url_security.pinned_fetch_following_redirects` (and its bounded-read helpers) for archive URL fetches and HTTPS destinations. Validate HTTPS destination and DNS results at connection time; never rely on save-time resolution alone.
- Persist destination credentials encrypted with an instance-managed secret key, return credential-presence metadata only, and apply redaction centrally to status, audit, exception, and webhook serialization.
- Route export-completed and backup-outcome events through the existing webhook task system with an allowlisted payload of IDs, type, timestamps, and outcome only.

## Constitution Check (Post-Design)

The constitution remains an uninitialized placeholder, so the gate remains **Pass with repository-level constraints applied**. The design does not introduce a new service, dependency, language, or deployment topology. The archive format, dedicated API, database models, and worker tasks are required by the specified portability, authorization, scheduling, and performance behaviors; no simpler existing component covers them. No constitution violations require a complexity waiver.

## Complexity Tracking

No active constitution violations.
