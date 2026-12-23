# Implementation Plan: Workspace Vault

**Branch**: `001-workspace-vault` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workspace-vault/spec.md`

## Summary

Add an authenticated workspace archive service to the Django API and workspace settings UI. Dedicated persistent Vault jobs will run through Celery, create and validate encrypted versioned archives, and record progress and terminal outcomes. Archives remain in private object storage; the API checks current workspace authority before issuing a resumable download URL that expires within ten minutes. Backup schedules and destination configurations are separate records. Imports validate integrity, schema, transformations, permissions, and target conflicts before applying data. Public HTTPS delivery and remote retrieval reuse the API's DNS-pinned outbound HTTP protections.

## Technical Context

**Language/Version**: Python 3.12 for `apps/api`; TypeScript with the repository's Next.js/React workspace app.

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5, django-celery-beat 2.9, PostgreSQL, Redis, boto3/S3Storage, and the already-pinned `cryptography` package. Add and lock the official Google Cloud Storage Python client for native GCS destinations. Reuse `plane.utils.url_security.pinned_fetch` for safe HTTPS requests. Frontend follows existing Next.js workspace settings, service, store, and SWR patterns.

**Storage**: PostgreSQL for jobs, schedules, destinations, access audit, and key metadata; private S3-compatible storage for platform archives; customer-selected S3, GCS, S3-compatible, or HTTPS destinations for delivery. Customer credentials and wrapped archive keys are encrypted with deployment-managed key material and never returned by serializers.

**Testing**: API unit and contract tests with pytest/pytest-django. `apps/web` currently has type/lint scripts but no test runner, so add a minimal Vitest config and `test` script using the workspace's existing `vitest` catalog dependency, following `apps/live/vitest.config.ts`. Cover job transitions, authorization, archive/transform validation, SSRF controls, migration outcomes, delivery adapters, frontend services, and role-gated UI states.

**Target Platform**: Plane's containerized web/API/Celery deployment with PostgreSQL, Redis, and private object storage.

**Project Type**: Existing multi-app web service and workspace frontend.

**Performance Goals**: Produce and make downloadable an archive for 100,000 issues in under 20 minutes under the agreed representative load profile. Process data and assets in bounded batches; expose coarse progress by phase and counts.

**Constraints**: Only active workspace members can view workspace job status or request downloads; only workspace admins can create exports, schedules, and destinations. Restore/remote restore require target workspace admin authority; clone requires an authenticated actor allowed to create a workspace and assigns that actor admin after archive preflight. Download authorization is checked at link issuance, links expire within 600 seconds, and object storage supports HTTP byte ranges. Reject unsafe HTTPS destinations and remote URLs when any resolved address is prohibited; pin the connection to validated addresses and revalidate each redirect. Verify archive integrity and all transformations before target writes. Bound archive size, remote fetch duration, helper count/size/depth, and transformation work through deployment-configurable limits. Never expose destination credentials, encryption keys, or raw provider errors in API responses or audit payloads.

**Scale/Scope**: Workspace-level full export/import, recurring backup, retention, and delivery; both existing-workspace migration and new-workspace clone. Live records and linked assets only. Per-user export, customer-managed encryption keys, and HA/replication are outside initial scope.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the unfilled Spec Kit template placeholders; it defines no ratified principles, constraints, or gates. Therefore there are no constitution-defined violations to justify. Apply repository guidance from `AGENTS.md`: keep TypeScript strict and typed, follow Django/TypeScript directory conventions, add unit tests for the feature, and use the documented migration/lockfile workflow.

**Pre-research gate**: PASS — no active constitutional gate is defined; the design uses existing app boundaries and dependencies where available.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── vault-api.yaml
```

### Source Code (repository root)

```text
apps/api/plane/
├── app/
│   ├── serializers/vault.py
│   ├── views/vault/                 # job, schedule, destination, import endpoints
│   └── urls/vault.py
├── bgtasks/vault_task.py            # export/import/delivery/cleanup/dispatch jobs
├── db/
│   ├── models/vault.py              # archive, job, schedule, destination, audit records
│   └── migrations/                  # generated Django migrations
└── utils/vault/                     # archive format, crypto, manifest, transform, storage adapters

apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/
apps/web/components/vault/
apps/web/services/vault.service.ts
apps/web/store/workspace/vault.store.ts
apps/web/vitest.config.ts              # follows apps/live test configuration
apps/web/tests/vault/                  # API service, polling, and role-gated UI tests
packages/constants/src/settings/workspace.ts
packages/constants/src/fetch-keys.ts
packages/types/src/settings.ts
packages/types/src/vault.ts
packages/i18n/src/locales/<lang>/workspace-settings.json
```

Tests live beside existing API test suites under `apps/api/plane/tests/unit` and `apps/api/plane/tests/contract`; add the small Vitest setup under `apps/web` because that app currently has no test runner. API routes are registered through `app/urls/__init__.py`; database models through `db/models/__init__.py`; generated migrations and `apps/api/migrations_lockfile.txt` are committed together.

**Structure Decision**: Keep Vault as a dedicated domain inside the existing Django API and workspace settings app. Do not extend the issue-only `ExporterHistory` model or project export UI because Vault has different data scope, authorization, encryption, schedule, delivery, retention, and download requirements. Follow the existing Django app route/view/serializer/model/Celery organization and settings-page patterns.

## Design Decisions

- Persist job state in PostgreSQL; Celery is the executor, not the source of truth. Use a periodic due-schedule dispatcher for per-workspace schedules instead of generating one static beat entry per customer schedule.
- Represent manual exports and scheduled backups as distinct job types. Enforce one queued/running manual export per workspace with a conditional unique constraint or a transaction-scoped database lock; scheduled jobs are not blocked by this rule.
- Create an archive manifest with a format version, source schema version, entity inventory, asset path inventory, declared transformation data, encryption envelope metadata, and a content digest. Use a documented versioned archive layout. Stream records/assets in bounded batches to private storage rather than building the archive in memory.
- Encrypt archive content with authenticated encryption and a per-archive data key. Wrap the data key for workspace access and an audited operational recovery path using deployment-managed key material. Version key identifiers and record recovery-key use. Use a chunked authenticated format with unique nonces per chunk; integrity verification must finish before import writes. The existing `cryptography` dependency is reused.
- Keep only private object keys and metadata in job records. After checking active membership, create an S3-compatible signed GET URL valid for at most 600 seconds; the object store's byte-range GET behavior supports resume during that validity window. Record each link issuance in a separate access audit record. Do not return archive URLs in status/list responses.
- Use a dedicated destination adapter interface. Use boto3 for S3/S3-compatible providers and the official Google Cloud Storage client for GCS. Use the existing pinned HTTP client for HTTPS delivery and remote retrieval, with redirects revalidated hop by hop. Credentials are encrypted before persistence and redacted from errors, statuses, and webhook payloads.
- Separate archive parsing/transformation from persistence. Validate the complete manifest, digest, schema, declarative operation allow-list, bounds, identity/grant references, and (for restore) target conflicts first. Stage remote archive/assets in isolated temporary storage, then apply database writes in a transaction with cleanup of staged objects after failure. Restore/remote restore require admin authority over the selected existing target; clone has no existing target and creates its new workspace only after archive preflight, granting the initiating user admin. Clone remaps record identifiers; restore preserves source identifiers and fails on collisions.
- Expose only a fixed declarative transformation language (`enum_map`, `rename_field`, `sort_array`, bounded string template substitution, and table lookup). Helpers expand only into those operations. Set initial configurable limits at 25 helpers, 16 KiB per helper, nesting depth 8, and 1,000 total operations. Do not evaluate Python, JavaScript, SQL, shell, or arbitrary template expressions.
- Current Plane workspace membership has built-in numeric roles and a `company_role` label rather than a general custom-role permission model. The archive preserves native workspace/project grants and role labels. Import maps representable grants only; any permission definition that cannot be represented by the target's supported role model is reported and rejected during preflight rather than silently broadening access.
- Implement status and download access for active members, while export/schedule/destination configuration and import initiation check admin authority at the target. Recheck authorization on each status/detail/download request rather than trusting job initiator identity alone. Record job completion and download/recovery events for audit; dispatch the completion event to configured workspace audit webhooks using existing webhook delivery patterns.
- Schedule recurrence uses a supported daily/weekly cadence and workspace timezone, with a configurable default retention of 30 days. Validate destination URLs at save and send time. Retention cleanup marks archives unavailable to new access while allowing an already-issued valid link or in-progress restore to finish, then deletes the stored object.

## Constitution Check (post-design)

**Post-design gate**: PASS — the design remains inside the existing API and frontend projects and reuses Django, Celery, PostgreSQL, Redis, storage, URL-security, and frontend conventions. No constitutional rule is available to conflict with the proposed dependencies or architecture. The GCS client is the only new runtime dependency; the migration must declare it in `apps/api/pyproject.toml` and update `apps/api/uv.lock` using the repository's pinned uv version.

## Complexity Tracking

No constitution-defined violation requires an exception. Vault adds archive crypto, provider adapters, and declarative transforms because they are direct requirements of export portability, destination delivery, and safe cross-version restore. Reusing the issue exporter would omit these capabilities and weaken its distinct authorization and download behavior.
