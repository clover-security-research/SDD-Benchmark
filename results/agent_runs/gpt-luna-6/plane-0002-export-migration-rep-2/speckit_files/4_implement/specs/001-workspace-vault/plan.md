# Implementation Plan: Workspace Vault

**Branch**: `001-workspace-vault` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workspace-vault/spec.md`

## Summary

Add a full-workspace archive, recurring backup, and restore service to the existing Django API and workspace settings UI. The API will persist distinct export, schedule, destination, import, and audit records; Celery workers will stream a versioned archive to object storage, encrypt it with envelope keys, and perform validated restores. Authenticated workspace routes will enforce admin rights for export and restore operations, member access for status and download, short-lived reusable download URLs, and pinned HTTPS requests for customer endpoints and remote imports. The existing issue-only exporter remains a separate flow.

## Technical Context

**Language/Version**: Python 3.12; TypeScript / React as used by the web app

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5, django-celery-beat 2.9, django-storages 1.14, boto3 1.34, cryptography 50, PostgreSQL, Redis, and existing `apps/web` conventions. GCS delivery needs a provider adapter and a pinned Google Cloud Storage client dependency.

**Storage**: PostgreSQL for Vault job/configuration/audit metadata; existing S3-compatible object storage for encrypted archives and staged assets; customer destinations via S3-compatible API, GCS client, or pinned HTTPS upload. Local temporary files are bounded worker scratch space only.

**Testing**: Django pytest unit and contract suites under `apps/api/plane/tests`; web app checks and package conventions. Add focused tests for serialization/restore, authorization, URL safety, job transitions, retention, and asset round-trip.

**Target Platform**: Plane self-hosted and hosted web service, with API/Celery workers on Linux and configured PostgreSQL, Redis, and object storage.

**Project Type**: Existing Django web service plus Next.js/React workspace settings UI.

**Performance Goals**: Meet SC-001: export a workspace containing 100,000 issues in under 20 minutes. Stream querysets, attachment bytes, archive creation, and uploads in bounded chunks; do not materialize the full workspace or archive in process memory.

**Constraints**: Workspace admins initiate exports, configure backups, and authorize imports. Active members may check status/download. At most one manual export per workspace may be active, independent scheduled jobs may overlap it. Download URLs expire within 10 minutes but remain reusable until expiry. Exclude soft-deleted records. Verify the complete archive and content integrity before applying restored records. Never execute archive-supplied code. Reject unsafe URL schemes, private/loopback/link-local destinations, DNS rebinding, and unsafe redirect hops. Default retention is 30 days.

**Scale/Scope**: Full-workspace snapshots including supported issues, pages, comments, projects, membership, roles/grants, and associated assets; asynchronous export/import; recurring schedules and retention; S3-compatible, GCS, and HTTPS destinations; clone and migration modes. Goal workload includes at least 100,000 issues per workspace.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled Spec Kit placeholders, not ratified project principles or enforceable gates. No constitution-specific gate can be evaluated; no violation is identified. Repository conventions provide the applicable constraints: use the existing Django/Celery/PostgreSQL stack, the established pytest suites, the current storage/security helpers, and `apps/web` for workspace UI.

**Pre-design gate**: PASS — no operative constitution rules to violate; the technical approach extends existing repository architecture.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── vault-api.md
└── tasks.md              # Created by the separate tasks step
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/                  # Vault jobs, backup config, destination, key and audit records
├── db/migrations/              # Generated Django migration(s) and migrations_lockfile.txt update
├── app/views/vault/            # REST endpoints and serializers for export, schedule, import, download
├── app/urls/                   # Route registration following existing workspace/exporter routes
├── bgtasks/                    # Celery export/import, schedule dispatcher, delivery, retention tasks
├── utils/porters/vault/        # Versioned manifest, entity serializers, transform registry and restore
├── utils/                      # Envelope encryption, destination adapters, validation helpers as needed
└── tests/
    ├── unit/                   # Archive, mapping, encryption, schedule, URL and state logic
    └── contract/                # Authenticated HTTP contract and end-to-end job behavior

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/  # Existing export settings entry
├── components/exporter/        # Vault job, schedule, destination, import UI components
└── services/                   # Workspace Vault API client

packages/types/src/             # Shared API types when used by both web app and packages
```

**Structure Decision**: Extend Plane’s existing Django API and web workspace settings. Keep archive serialization and restore logic under the existing porter utilities, job execution in `plane.bgtasks`, and configuration/state in database models. Add Vault-specific routes and models instead of changing the legacy `ExporterHistory` contract, whose current endpoint exports issues only and stores long-lived links.

## Design Decisions

- Use a versioned ZIP container with a manifest, newline-delimited entity data, and separately keyed asset entries. Stream creation and upload through worker scratch files. Store only object keys and metadata in the database; mint a fresh maximum-10-minute signed URL after every authorized download check.
- Use envelope encryption: a random per-archive data key encrypts the archive with authenticated encryption; wrap that key for the workspace key path and platform recovery-key path, with key identifiers/versions recorded in the manifest. Keep key material out of source control and destination credentials encrypted at rest. The archive must be decryptable through either configured recovery path.
- Keep each schedule in `BackupSchedule`; a periodic Celery Beat dispatcher enqueues due workspace runs. This avoids creating one static beat entry per workspace and allows scheduled backups to run independently of the manual-export uniqueness guard.
- Apply the configured 30-day default retention to Vault archives unless an active schedule specifies a different supported retention period; this bounds platform storage for manual exports as well as scheduled backups.
- Represent import/export lifecycle explicitly as `queued`, `processing`, `completed`, or `failed`, with progress and structured failure detail. Create job rows before enqueueing workers and make task retries idempotent.
- Validate and stage the complete archive before data writes. Clone mode remaps UUIDs and all internal references through a single mapping, creates a workspace, and makes the requester its admin. Migration mode preserves UUIDs and upserts only within the authorized target; conflicting IDs belonging to another workspace fail validation. It does not delete target records absent from the archive.
- Match archived members by normalized email or supported external identity. Restore compatible grants and create invitations for unmatched identities. Current Plane code has fixed built-in workspace/project role values; preserving custom roles requires adding a versioned role/grant representation and a target authorization adapter rather than silently coercing custom grants.
- Route all outbound HTTPS retrieval/delivery through `plane.utils.url_security` pinned fetch behavior; revalidate each redirect and resolved address at connection time. Restrict URL schemes to HTTPS even though the generic helper supports HTTP for other existing use cases.
- Add append-only `VaultAuditEvent` rows for export lifecycle/download and import authorization/outcome, linked to workspace and actor/job. Notify existing workspace webhooks through the existing Celery delivery path with an explicit export-completed event type.
- Keep customer storage behind a small provider interface. Use boto3 for AWS/S3-compatible destinations; add a GCS client adapter and dependency for native GCS configuration; use the pinned HTTP client for HTTPS destinations. Never return destination credentials from read APIs.

## Constitution Check (post-design)

The constitution remains an unfilled template. **PASS** — the design fits established Django, Celery, PostgreSQL, storage, permission, outbound-network, and pytest patterns. The GCS client addition and role/grant extension are requirements-driven additions; they do not introduce a separate service or framework. No unjustified constitution violation exists.

## Complexity Tracking

No constitution violations require justification. The separate Vault job/configuration models and archive/restore adapter are necessary to meet asynchronous processing, independent scheduling, security, retention, and migration requirements while preserving the legacy issue exporter.
