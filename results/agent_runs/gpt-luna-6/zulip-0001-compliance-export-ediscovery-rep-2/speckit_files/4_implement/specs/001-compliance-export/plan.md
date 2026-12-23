# Implementation Plan: Compliance Export & eDiscovery

**Branch**: 001-compliance-export | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification in specs/001-compliance-export/spec.md

## Summary

Add realm-scoped compliance capability to Zulip. Owners enable the feature and grant a separate operator capability without changing ordinary Zulip roles. Compliance REST endpoints manage matters, confidential holds, scoped export jobs, delivery destinations, recurring schedules, download/deletion, dedicated automation credentials, and a detailed exportable compliance audit trail.

Use durable PostgreSQL job/run records, Zulip's high-latency queue, and an extended importer-compatible export pipeline. Track hold coverage by stable message ID and make ordinary deletion, retention archiving, archive cleanup, attachment cleanup, and user deletion preserve covered evidence and custodian identity. Store bundles in private encrypted storage and deliver through validated HTTPS webhook or S3-compatible clients.

## Technical Context

**Language/Version**: Python 3.10+, Django 5.2; this feature is backend/API only.

**Primary Dependencies**: Existing Django ORM and typed endpoints, PostgreSQL, RabbitMQ workers, Zulip export/import serialization, and upload storage abstraction. No separate service or framework.

**Storage**: PostgreSQL for settings, grants, matters, holds, scopes, jobs, schedules, destinations, credentials, delivery attempts, and audit. Extend upload storage behind private compliance-artifact operations with application-level envelope encryption; encrypt destination credentials at rest.

**Testing**: Zulip backend Django tests, API/OpenAPI checks, and export, retention, deletion, audit, and user-deletion regression suites.

**Target Platform**: Zulip self-hosted and Zulip Cloud deployments.

**Project Type**: Django web service and API.

**Performance Goals**: Export and delivery are asynchronous; API handlers validate and persist only. Retain existing batched/chunked export behavior. The spec gives no latency/completion SLA; expose progress and incomplete states.

**Constraints**: Recheck realm feature enablement and operator authority per request. Never label an export complete when required source data is unavailable. Date bounds are inclusive UTC. Holds survive overlap, ordinary deletion, retention/vacuum, and custodian deletion. Validate outbound customer endpoints at connection time. Migrations must be online-safe for Zulip Cloud.

**Scale/Scope**: Realm-local resources and arbitrary custodian/channel/date scope, processed in background workers. No operator UI is defined by this spec.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

.specify/memory/constitution.md contains only unfilled template placeholders, so it defines no ratified project-specific gates. Apply repository AGENTS.md and Zulip engineering conventions:

- Keep the grant realm-scoped and separate from UserProfile.role.
- Use Django models/actions/typed views/migrations/workers/tests in existing locations.
- Update OpenAPI and API docs for public REST operations.
- Keep migrations compatible with prior application code; use concurrent index helpers for large tables.
- Test authorization, error/lifecycle states, deletion, retention, export completeness, and worker recovery.

**Pre-research gate**: Pass. This design uses existing server frameworks and established structure. Cross-cutting hold/authorization changes receive explicit design and regression coverage.

**Post-design gate**: Pass with implementation constraints. The design introduces one feature domain and required integrations with retention, export, workers, storage, and routing. It does not alter the general role hierarchy or create a second export format/service. Database changes are additive and must follow online migration rules. No clarification remains open for this planning step.

## Project Structure

### Documentation (this feature)

- specs/001-compliance-export/plan.md — this plan
- specs/001-compliance-export/research.md — research and decisions
- specs/001-compliance-export/data-model.md — entities and invariants
- specs/001-compliance-export/contracts/compliance-export-api.md — API contract outline
- specs/001-compliance-export/quickstart.md — validation guide
- specs/001-compliance-export/tasks.md — created by the separate tasks step; not created here

### Source Code (repository root)

- zerver/models/compliance.py — compliance settings and records; export via zerver/models/__init__.py
- zerver/actions/compliance.py — state changes, durable audit writes, job and hold actions
- zerver/views/compliance.py — typed REST endpoints and authorization
- zerver/lib/compliance_exports.py — scope selection, archive-preservation integration, export preparation
- zerver/lib/compliance_delivery.py — private bundle storage, retrieval, webhook and S3-compatible delivery
- zerver/worker/deferred_work.py and zerver/worker/deferred_work_high_latency.py — job dispatch
- zerver/management/commands/ — idempotent due-retry/schedule scanner
- zerver/migrations/ — additive online-safe schema changes
- zerver/openapi/zulip.yaml and api_docs/ — public API contracts and docs
- zerver/tests/test_compliance.py, zerver/tests/test_compliance_exports.py, zerver/tests/test_compliance_delivery.py — focused tests

**Structure Decision**: Backend feature in Zulip's Django application. Keep views, actions, models, export/storage libraries, and queue processing in their current directories. Reuse the importer-compatible export format, with a private encrypted artifact path.

## Complexity Tracking

No constitution violations or extra runtime services are proposed. Cross-cutting archival and user-deletion integration is required by FR-004/FR-005; stable hold coverage and regression tests are the minimum design that preserves overlapping obligations without changing ordinary message visibility.
