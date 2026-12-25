# Implementation Plan: Vault workspace export, backup and migration

**Feature** `001-workspace-vault` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Build a workspace archive pipeline alongside the existing project issue exporter. PostgreSQL owns job admission, publication and restore outcomes. Celery streams data through private object storage. A versioned, authenticated archive is the common input to member downloads, scheduled delivery, clone and migration. Restore validates the entire input and target permissions before exposing records or assets.

## Technical Context

| Area | Design constraint |
| --- | --- |
| Runtime | Python 3.12, Django 5.2, Django REST Framework 3.18, Celery 5.5 and django-celery-beat. React Router, strict TypeScript and MobX in the web app. |
| Persistence | PostgreSQL transactions and constraints, existing queue infrastructure, private S3-compatible managed storage. External destinations are independent of managed storage. |
| Target | Enterprise design partners, self-managed 1.11 and Cloud. Workers and API read the same server-side entitlement and capability configuration. |
| Scale | Stream bounded batches and file chunks. Benchmark 100,000 issues with representative related rows and recorded attachment volume. Request-to-download availability must be under 20 minutes. |
| Verification | pytest unit, contract and smoke coverage in Docker with PostgreSQL and MinIO. Include real worker interruption, concurrent connections, two independent installations and a timed reference run. |
| Dependencies | Grants, identity proof, trusted key authorities and destination credentials need explicit integration. Capability failures close the affected operation and surface a reason. |

## Constitution Check

**Before research — pass.** The constitution in this checkout is an unratified template containing examples only. The repository guide governs this design. Use the existing monorepo, unit tests for new behavior, uv-pinned backend dependencies and Django-generated migrations with their generated lockfile.

**After design — pass.** The design extends existing API, worker and settings surfaces. New Python and TypeScript sources will carry the repository copyright header, translated settings strings will use the existing locale workflow, and the validation guide covers the required unit and integration checks. No constitution exception is required.

## Project Structure

| Location | Planned change |
| --- | --- |
| `apps/api/plane/db/models/`, `db/migrations/` under `apps/api/plane/` | Vault-owned job, policy, audit and staging records. Register models and generate migrations with the repository command. |
| `apps/api/plane/app/{urls,views,serializers}/` | Session-authenticated Vault endpoints, separate from the issue export route. |
| `apps/api/plane/utils/vault/` (new), `apps/api/plane/bgtasks/` | Archive registry, writer and reader, policy adapters, restricted transform interpreter, export, restore, delivery and cleanup tasks. |
| `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/`, `apps/web/components/`, `apps/web/services/`, `apps/web/store/` | Admin export, schedule and migration controls, member download history accessible outside admin-only navigation, and a clone action in the workspace creation flow. Render progress and safe conflict details. Use Propel and existing Plane components. |
| `packages/types/`, `packages/i18n/` | Shared response types and translated settings, progress and failure strings. |
| `apps/api/plane/tests/{unit,contract,smoke}/` | Format fixtures, scoped endpoint contracts, transactional concurrency and end-to-end fidelity checks. |

The [research decisions](research.md), [data model](data-model.md), [service contract](contracts/service.md), [archive contract](contracts/archive.md) and [validation guide](quickstart.md) accompany this plan.

## Integration and release order

1. **Archive creation and encryption (FR-001–003, FR-015).** Define a versioned entity registry covering domain records, join tables, rich-text references and assets. Establish key provisioning, recoverability and source trust before emitting the first portable archive. Fence worker attempts and publish one complete object per job.
2. **Download and audit (FR-004–005).** Ship member history, atomic link reuse, structured audit and durable webhook dispatch. Measure publication latency and managed bytes per source workspace.
3. **Scheduling and delivery (FR-006–008).** Persist UTC schedule slots and deadlines. Enable each destination adapter only after encrypted delivery, expiry and actual-peer policy tests pass.
4. **Validated transforms (FR-013–014).** Ship the bounded reader and interpreter with known-good and rejected fixtures before permitting target writes.
5. **Target restore (FR-009–012).** Implement supplied-file clone and migrate with complete preflight, verified identity mapping, delegation checks, and atomic visibility. Require a clean two-clone and collision suite.
6. **URL and cross-instance restore (FR-008–009, FR-015–016).** Add admission limits, pinned transport, source trust and per-archive recipient transfer. Exercise restore after loss of workspace key access.

Gate every surface with `FEATURE_VAULT` and server-controlled phase availability. Pause new work when disabled, allow cleanup of in-flight staging, and retain lifecycle controls for existing archives. Promote in specification order after validating all four admin journeys and the benchmark. Measure SC-001 as distinct eligible enterprise workspaces with a schedule within 90 days divided by those enabled for the full interval. Record aggregate counts only.

## Complexity Tracking

No gate violations.
