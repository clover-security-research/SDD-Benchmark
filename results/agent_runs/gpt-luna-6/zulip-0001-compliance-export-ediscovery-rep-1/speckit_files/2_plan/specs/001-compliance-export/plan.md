# Implementation Plan: Compliance Export & eDiscovery API

**Branch**: `001-compliance-export` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-compliance-export/spec.md`

## Summary

Add a deployment-gated compliance API for independent operator grants, legal holds, custodian-scoped export jobs, customer-controlled delivery, weekly schedules, audit retrieval, and compliance-only automation credentials. Use Django models and additive migrations, Zulip typed API views and action helpers, RabbitMQ high-latency workers, and a dedicated scoped archive format. Preserve held live and already-archived message data, including related records and attachments, through the existing deletion and vacuum lifecycle. Reuse existing export serializers, archive packaging, and storage abstractions where their whole-organization scope and delivery assumptions fit; do not treat `RealmExport` as the compliance job model.

## Technical Context

**Language/Version**: Python 3.10 or newer (`pyproject.toml`); TypeScript/JavaScript for existing client code, with no client UI in this API-only feature.

**Primary Dependencies**: Django 5.2, Zulip typed endpoints and model/action conventions, PostgreSQL, RabbitMQ queue workers, existing Zulip export/import and upload abstractions, and the existing `cryptography` dependency. No new runtime dependency is planned.

**Storage**: PostgreSQL for role, hold, scope, job, schedule, destination metadata, credentials, and append-only audit records; Zulip export storage abstraction for encrypted bundle artifacts; customer-controlled HTTPS webhook or S3-compatible delivery.

**Testing**: Django backend test suite (`./tools/test-backend`) with API, permission, retention, worker, export/import, delivery, scheduler, and audit coverage; `./tools/lint` for changed Python and API documentation. Tests are planned here, not run during this planning step.

**Target Platform**: Zulip Server 15.0 on supported Linux deployments, including Zulip Cloud and self-hosted servers.

**Project Type**: Multi-tenant Django web service and public REST API.

**Performance Goals**: No numeric throughput or latency target is specified. Accept work asynchronously, process export and archive work in bounded batches, expose progress and failures, and establish deployment limits with representative large-org load tests before rollout.

**Constraints**: Disabled by default at deployment level; checks must cover every API entry point and queued worker. Compliance authority must not imply ordinary admin privileges. Held records and artifacts must survive member deactivation/deletion and ordinary retention cleanup. Export completeness must be explicit, and archives must exclude passwords, API keys, and destination secrets. Stored bundles and destination secrets must be encrypted at rest; delivery must use HTTPS and short-lived download authorization. Customer-provided endpoints require SSRF-aware validation while allowing administrator-approved private network destinations for on-premises object stores.

**Scale/Scope**: Per-realm operators, matters, custodians, holds, export jobs, schedules, destinations, credentials, and audit history. Exports can span large message histories and attachments; this plan uses chunked asynchronous processing and visible capacity failures because the specification gives no corpus-size limit.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only template placeholders, not ratified principles or gates. No project-specific constitution rules can be evaluated. The applicable repository guidance requires least-privilege authorization, additive schema changes with migrations, API documentation, tests for server changes, and careful handling of message deletion. The proposed design follows those constraints. The feature crosses auth, message-retention, export, queue, storage, and audit boundaries because those are required by the specification; those boundaries and their risks are recorded in [research.md](research.md).

**Gate before research**: Pass with no ratified constitution gates to fail; repository constraints and required cross-subsystem work are identified.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── compliance-api.yaml
└── tasks.md                 # Created by the separate Spec Kit tasks step
```

### Source Code (repository root)

```text
zerver/
├── models/                  # Compliance models and migrations
├── actions/                 # Grant, hold, job, delivery, schedule, audit transitions
├── views/                   # Typed compliance API endpoints
├── lib/                     # Scope selection, archive format, validation, crypto, delivery
├── worker/                  # Asynchronous export and delivery queue processors
├── management/commands/     # Periodic schedule/expiry dispatcher if needed by deployment cron
└── tests/                   # API, retention, export/import, worker, delivery, and audit tests
zproject/
├── default_settings.py      # Disabled-by-default deployment setting
└── urls.py                  # API route registration
zerver/openapi/zulip.yaml    # Public API reference to update during implementation
api_docs/                    # Human-readable API endpoint documentation
```

**Structure Decision**: This is a server-only feature in Zulip's existing Django project. Use established `models`, `actions`, `views`, `lib`, `worker`, management-command, URL, and test locations. New names should be grouped under compliance-focused modules rather than extending user-facing admin views or overloading the general realm export implementation.

## Design Gates

- **Authorization**: A separate compliance-operator membership and decorator/helper; no new value in the ordered `UserProfile.role` hierarchy. Owner-only grant/revoke actions. The deployment flag is checked by views and workers, while active holds continue protecting data if the flag is switched off.
- **Preservation**: Hold membership applies to all messages authored by each custodian, independent of channel visibility. Preserve held content in live tables or Zulip archive tables and protect the matching archived rows, related reactions, edits, user-message records, and attachments from vacuum. Multiple active holds protect the same content until the final hold is released. Keep a stable custodian identity/tombstone while the account is deactivated or deleted.
- **Export**: Dedicated compliance job and artifact records, immutable request scope, and a recorded content boundary. A scoped, versioned archive uses existing data serializers where possible and has a clean-instance import/review path; whole-realm export's consent and scope behavior is not reused. Distinguish `succeeded`, `incomplete`, and `failed`, including empty successful results.
- **Delivery and credentials**: Store destination secrets and bundle encryption keys using envelope encryption backed by deployment-managed secret material. HTTPS only; reject loopback, link-local, and cloud metadata destinations; allow private destinations only through explicit deployment configuration; do not follow redirects. Compliance credentials are independent revocable secrets, accepted only by compliance routes, and never create ordinary active sessions.
- **Auditing**: Write immutable compliance audit records from action/worker boundaries, with actor and credential attribution, matter, scope snapshot, destination reference, outcome, and timestamp. Avoid putting endpoint secrets or signed download tokens in audit payloads.
- **Schedules**: Weekly schedule configuration creates distinct export runs. Advance the incremental cursor only after a successful complete run; a failed or incomplete run does not become the next baseline.

**Gate after design**: Pass subject to implementation proving migration-safe rollout, access checks on every endpoint and worker, transactional hold/vacuum behavior, and end-to-end artifact verification. The repository has no constitution gate beyond its placeholder, and the selected design resolves the specification's stated ambiguities in [research.md](research.md).

## Complexity Tracking

| Area | Reason for additional structure | Simpler alternative rejected because |
|---|---|---|
| Separate compliance permission and credential | Compliance access must not grant organization administration or inherit a user's broad API key authority. | Reusing `UserProfile.role` or ordinary API keys would grant broader privileges than required. |
| Compliance-specific job, schedule, destination, and audit records | The existing `RealmExport` represents whole-realm exports and lacks immutable custodian scope, delivery, completeness, expiry, and recurring-run semantics. | Extending `RealmExport` would mix incompatible lifecycles and expose compliance data through existing admin-only serialization. |
| Hold-aware archive cleanup | Existing archive-vacuuming is transaction-oriented; holds can overlap and must preserve only responsive records plus related data. | A single transaction-wide protection flag could retain unrelated messages and cannot model independent release of overlapping holds. |
| Versioned scoped archive/import path | Existing logical export is realm-wide and has consent-dependent behavior. | Filtering its final archive could omit related rows or produce an archive the existing importer cannot faithfully load. |
