# Implementation Plan: Compliance Export & eDiscovery API

**Branch**: `001-compliance-ediscovery` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-compliance-ediscovery/spec.md`

## Summary

Add an opt-in, realm-scoped compliance API for owner-managed operator and auditor access, confidential legal holds, complete scoped exports, scheduled delivery, narrowly scoped automation credentials, and a durable audit trail. Implement this as a dedicated Django domain using Zulip's REST endpoint, PostgreSQL model and migration, queue worker, upload-storage, and API documentation conventions. Long-running export and delivery work is asynchronous. Held content uses Zulip's archival mechanism with custodian-specific protected archive transactions, while completed bundles use private encrypted storage and a versioned restore-capable format.

## Technical Context

**Language/Version**: Python 3.10+; repository currently pins Django 5.2.x.

**Primary Dependencies**: Django ORM and typed endpoints, PostgreSQL, Zulip's existing deferred-work queues, existing message/archive and upload abstractions, boto3 for S3-compatible delivery, and requests for HTTPS webhooks.

**Storage**: PostgreSQL for realm grants, holds, job/schedule/destination/credential metadata, delivery attempts, and compliance audit events; private local or S3-compatible artifact storage for encrypted export bundles. Preserve message content through Zulip's `ArchivedMessage`, related archived rows, and `ArchiveTransaction` machinery.

**Testing**: Zulip Django backend tests under `zerver/tests/`, API contract checks for `zerver/openapi/zulip.yaml`, and the repository's Python lint/type-check tooling. The implementation should add regression coverage for retention/deletion, authorization, scoped export fidelity, worker retries, restore, secret handling, and audit durability.

**Target Platform**: Zulip Server 15.0 on supported Linux deployments, including Zulip Cloud and self-hosted servers. Delivery requires outbound HTTPS to configured customer endpoints and S3-compatible endpoints.

**Project Type**: Django web service with asynchronous queue workers and management-command scheduling.

**Performance Goals**: API requests validate and enqueue work without building bundles inline. Workers process exports in bounded database/storage batches. Meet SC-003's 99% success target when source data and configured destinations are available and valid. The spec sets no fixed latency, throughput, or maximum realm size; do not invent a user-visible size cap, and report a job as incomplete if resource or content failures prevent full processing.

**Constraints**: Compliance data and bundles must be realm-isolated, encrypted at rest, and inaccessible to ungranted users. Full/private content export does not depend on portability consent. Held messages must survive user deletion, manual deletion, and retention expiry until all relevant holds are released. A bundle cannot be marked complete when any in-scope required component is omitted. Delivery secrets and signed fetch URLs must not enter logs or audit detail. API changes follow Zulip's OpenAPI and double-entry changelog conventions.

**Scale/Scope**: Any supported realm size; use indexed, chunked queries and streaming archive creation. Cover all requested custodians, their channel and direct-message conversations, edits, reactions, attachments, identity/configuration context, and audit events for the requested period. No frontend is specified; this plan adds REST APIs and backend scheduling only.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is the untouched Spec Kit template: its principles, constraints, and governance sections contain placeholders rather than ratified rules. There are therefore no project-constitution gates that can be evaluated or claimed as passed. The plan uses the concrete repository constraints in `AGENTS.md` and Zulip documentation: keep writes in actions, use Django models and migrations, preserve existing API/auth conventions, document public API changes, and add backend regression tests with the implementation.

**Pre-research gate**: No ratified constitution violation is identifiable. The principal design risks are authorization boundaries, retention/deletion data loss, and cross-customer delivery; Phase 0 records explicit mitigations for these.

**Post-design gate**: No ratified principle conflicts are identifiable. A new compliance domain, schema migration, worker processing, and private storage path are necessary to meet distinct data access, preservation, audit, and delivery requirements; they are bounded to the server backend and public REST API. Verify migration safety and the deletion/retention invariants before implementation is considered complete.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-ediscovery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── compliance-api.md
└── tasks.md              # Created only by the separate speckit-tasks step
```

### Source Code (repository root)

```text
zerver/
├── actions/compliance.py               # Mutations and domain audit writes
├── decorator.py                        # Compliance authorization decorator integration
├── lib/
│   ├── compliance_authorization.py     # Operator, auditor, and token checks
│   ├── compliance_exports.py          # Scope resolution, archive building, completeness
│   └── compliance_storage.py          # Private encrypted artifacts and delivery adapters
├── management/commands/
│   └── run_compliance_schedules.py     # Dispatch due recurring exports
├── migrations/                         # Compliance schema and realm setting
├── models/
│   ├── __init__.py                     # Export new models
│   └── compliance.py                   # Grants, holds, jobs, delivery, credentials, audit
├── tests/test_compliance.py             # API, domain, retention, worker, and audit coverage
├── views/compliance.py                  # Typed REST endpoints
└── worker/compliance_exports.py         # Async export and delivery processing

zproject/urls.py                         # Register REST routes
zerver/openapi/zulip.yaml                 # Public REST contract
api_docs/                                 # API guides and unmerged changelog entry
```

**Structure Decision**: Implement a single Django backend feature within `zerver/`, following the existing split between views, actions, libraries, models, workers, migrations, and tests. Register its REST routes in `zproject/urls.py`; document those routes in the repository OpenAPI source and API changelog. No standalone service, frontend, or third-party framework is needed.

## Complexity Tracking

No constitution-defined violations can be recorded because the checked-in constitution is unfilled. The additional compliance models and worker/storage modules are required to keep permissions, durable evidence, and secret-bearing delivery code separate from ordinary realm administration and export behavior.
