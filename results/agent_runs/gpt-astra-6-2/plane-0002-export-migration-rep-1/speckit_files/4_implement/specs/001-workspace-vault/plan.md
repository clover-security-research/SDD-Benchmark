# Implementation Plan: Vault workspace export, backup and migration

**Feature** `001-workspace-vault` · **Checkout** detached HEAD · **Date** 2026-12-24 · **Input** [Vault specification](spec.md)

## Summary

Build a workspace-wide archive pipeline alongside Plane's issue exporter. An admin submits a job, a Celery worker assembles a private encrypted recovery point, and members retrieve the published object through an audited redirect. Scheduled delivery reuses that archive. Restore validates the entire archive in private staging, then publishes either a fresh clone with remapped IDs or a migration with preserved IDs under target authority.

## Technical Context

| Area | Design |
|---|---|
| Runtime | Python 3.12, Django 5.2.17, Django REST Framework and Celery 5.5.3 in the API and worker containers. Strict TypeScript, React Router and MobX in the web app. |
| Persistence | PostgreSQL owns job admission, inventories, schedules, leases and publication. RabbitMQ dispatches work. Private object storage holds encrypted archives and isolated staging objects. Use the existing boto3 dependency for Plane storage. |
| Trust dependencies | Participating instances provision trusted signers and authorized key wrapping/unwrapping. Grants and verified identity providers supply target-scoped decisions. Gate dependent stages closed until these integrations are provisioned. |
| Validation | pytest unit, session API contract and smoke suites with PostgreSQL and MinIO. Exercise two deployments for migration. Check frontend lint, types, translations and flows. |
| Performance | Under 20 minutes from accepted submission to download-ready for the 100,000-issue fixture. Measure queue, snapshot, asset read, compression, encryption and publication time, peak RSS and staging bytes. |
| Scope | Four user journeys on enterprise partner, self-managed and Cloud deployments. Bound worker memory with streaming, batch database reads and bounded object I/O. Default 30-day retention and UTC schedules. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contains an unratified template with no adopted principles. Apply the repository's development guide. Keep Vault in the existing application, generate Django migrations and their lockfile together, pin new dependencies with uv, cover features with unit tests, and use the existing web packages and locale workflow.

## Project Structure

| Repository path | Responsibility |
|---|---|
| `specs/001-workspace-vault/` | This plan, research.md, data-model.md, contracts/ and quickstart.md |
| `apps/api/plane/db/models/`, `apps/api/plane/db/migrations/` | Vault state, constraints and generated migrations |
| `apps/api/plane/app/{urls,views,serializers}/` | Session endpoints, workspace policy and response projections |
| `apps/api/plane/utils/` | Vault entity registry, archive format, verification, transforms and outbound transport |
| `apps/api/plane/bgtasks/`, `apps/api/plane/celery.py` | Job execution, schedule ticks, retention, delivery and retry |
| `apps/api/plane/tests/{unit,contract,smoke}/` | State, API and journey coverage |
| `apps/web/app/`, `apps/web/components/`, `apps/web/store/` | Member download, admin settings, workspace creation and restore journeys |
| `packages/types/`, `packages/services/`, `packages/i18n/` | Typed contracts, session client and localized UI strings |

The [research decisions](research.md) explain the storage, identity and trust boundaries. The [data model](data-model.md) defines transaction and retry semantics. The [HTTP contract](contracts/http.md), [archive format](contracts/archive.md) and [event and delivery contract](contracts/events.md) specify interoperability.

## Delivery sequence

1. **Encrypted export** (FR-001–003, FR-014). Establish the job ledger, schema registry, snapshot boundary, chunk reconciliation, object publication and key grants. Recover abandoned jobs using a timed lease and fenced attempt ID. Queue through a durable database handoff so broker interruption cannot strand an accepted request.
2. **Member download and audit** (FR-004–005). Authorize on the owning workspace for each read. Serialize concurrent link issuance and commit the redacted activity entry before redirecting. Publish the completion event from the same transaction as job completion through a retryable outbox.
3. **Scheduled delivery** (FR-006–008). Claim UTC occurrences independently of manual jobs. Track customer delivery attempts separately, scope destination secrets to one origin, and garbage-collect only Plane's retained copies. At retention expiry deny new reads and remove the object even if an issued link still has time left.
4. **Verified import and transforms** (FR-009, FR-012–014). Stage direct uploads privately. Verify signer trust, explicit source key access, schema, declared paths, content hashes and helper program before publishing. Persist generated values and ID mappings for deterministic retries.
5. **Target restoration** (FR-009–011). Resolve identity, delegation and references against the target. Use a single database commit for all visible state, including invite and notification intents. Establish the clone owner first within that transaction and preserve their authority. Use private, verified staged blobs addressable through committed asset records. Roll back on any changed permission or collision.
6. **URL restore and cross-instance migration** (FR-008–009, FR-014–015). Add a rate-limited fetch with validated connections and bounded staging. Require participating instances to agree on trust, schema and authorized key access. Validate with separate source and target credentials.

Enforce cohort and stage eligibility server-side at admission and in worker dispatch. Expose available actions to the web UI. Promote through enterprise design partners, self-managed 1.11 and Cloud GA after the corresponding validation gates pass. The PRD's 2026-08-18 target is historical. Measure schedule adoption as distinct eligible enterprise workspaces with enabled schedules divided by eligible enterprise workspaces at day 90 (target ≥60%).

## Validation and rollout gates

Exercise the four journeys in [quickstart.md](quickstart.md). Compare restored graphs against an independent live-data fixture in each mode, including custom roles, page references, attachment bytes and invitations. A release candidate must pass the concurrency, failure-atomicity, retention and access checks as well as the timed export benchmark. Disable new admissions for a cohort to pause rollout. Preserve expiry enforcement, audit and cleanup for already accepted archives.

## Post-design constitution check

The design uses Plane's established backend, worker, web and test boundaries. The proposed models require generated migrations and the API migration lockfile. The validation guide includes unit and integration gates. No ratified constitutional constraint requires an exception.
