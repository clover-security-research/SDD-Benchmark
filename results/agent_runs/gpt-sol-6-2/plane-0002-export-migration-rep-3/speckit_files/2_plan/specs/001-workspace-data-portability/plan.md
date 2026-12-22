# Implementation Plan — Vault Workspace Export, Backup & Migration

**Feature** `001-workspace-data-portability` · **Date** 2026-11-27 · [Specification](spec.md)

The worktree is detached. Spec Kit resolved the feature identifier from the feature directory.

## Summary

Add Vault workspace settings and a Django/Celery pipeline to export live data to encrypted portable archives, retain and deliver scheduled backups, and preview and publish clone and migration imports.

## Technical Context

- **Language and framework** — Python 3.12, Django 5.2 and Django REST Framework. React Router, TypeScript, MobX and existing data-fetching conventions in the web app.
- **Workers and persistence** — Celery 5.5 and Beat, deployment broker, PostgreSQL for jobs and coordination, private S3-compatible managed object storage. Use existing boto3 and cryptography dependencies. For GCS, prefer an official SDK integrated with the outbound policy and pin any new dependencies with uv.
- **Testing and deployment** — Django pytest unit and contract coverage via Docker Compose and browser validation via the web app. Support self-managed and Cloud deployments using a disabled-by-default server capability with staged cohort enablement.
- **Performance and scale** — 100,000 issues plus representative comments and attachments in under 20 minutes from acceptance to ready on release benchmark infrastructure. Bound worker memory with batched database reads, incremental hashing and streaming multipart writes. Capture queue and per-stage timings.
- **Constraints** — Workspace authorization and key isolation, renewable download leases up to 10 minutes, one active manual export per workspace, separate scheduled occurrence deduplication, one active URL fetch and five starts per target per rolling hour, and transactionally published imports.

## Constitution Check

**Before research.** The constitution file contains the unratified template. Apply the repository development guide and feature requirements as the planning gates. The feature fits the existing API, worker, and web applications.

**After design.** Pass. The design follows Django migrations and the generated lockfile, uv dependency pinning, workspace authorization, React Router settings and service conventions, i18n parity, and unit and contract testing. The Grants adapter and workspace key custody must be available before enabling dependent operations. The design includes those integrations in scope.

## Project Structure

- `apps/api/plane/app/{urls,views,serializers}/` — workspace-scoped Vault API alongside existing exporter and workspace endpoints.
- `apps/api/plane/db/{models,migrations}/` — Vault state, constraints, indexes and expiry metadata.
- `apps/api/plane/bgtasks/` and `apps/api/plane/celery.py` — dispatch, schedule scans, reconciliation, delivery and cleanup.
- `apps/api/plane/utils/` and `apps/api/plane/settings/storage.py` — portable serializers, archive validation and transformation, outbound policy and managed storage.
- `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/`, `apps/web/services/`, `packages/constants/src/settings/`, `packages/types/` and `packages/i18n/` — Vault routes, status polling, contracts, navigation and translations.
- `apps/api/plane/tests/{unit,contract}/` — regression and interface coverage.
- `specs/001-workspace-data-portability/` — [research](research.md), [data model](data-model.md), [contracts](contracts/vault.md) and [quickstart](quickstart.md).

## Design sequence

1. **Export and download · FR-001–004, FR-011–012.** Add the feature capability and scoped endpoints. Enumerate portable entities and dependencies from Django models, including through tables, attachments and grants. Publish a single encrypted object only after successful verification. Persist completion and audit intent together. Reuse workspace webhook dispatch and signing with an explicit Vault subscription and sanitized structured logs.
2. **Backups · FR-005–006.** Add UTC occurrence dispatch, retention and separate provider delivery. Reconcile stale work and orphaned objects using fenced attempts. Enforce expiry when listing or opening an archive and independently retry its deletion.
3. **Import, clone and migration · FR-007–011.** Build a private upload flow, versioned archive reader, transformation engine and review screen. Use Grants authority for existing targets and workspace creation policy for clones. Reuse invite models and enqueue notifications after commit. Stage attachments under private target keys and publish their database references with the imported records. Reconcile clone seed defaults with imported content.
4. **Cross-instance URL restore · FR-006–008, FR-011.** Add approved public HTTPS ingest, bounded fetch and workspace-scoped transfer grants. Reuse `plane/utils/url_security.py` connection pinning and capped reads. Enforce scheme, destination and peer restrictions at every hop, including provider operations.
5. **Rollout · FR-012, SC-001–005.** Enable for enterprise design partners, then self-managed customers, then Cloud. Enforce eligibility in the API and workers and expose a computed capability to the web app. Track eligible Cloud workspaces and configured schedules for 90-day adoption, benchmark time to ready, run fidelity and authorization gates, and record first-attempt success for operator walkthroughs.
