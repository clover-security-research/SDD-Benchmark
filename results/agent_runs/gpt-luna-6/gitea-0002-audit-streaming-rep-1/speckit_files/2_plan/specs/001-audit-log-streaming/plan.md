# Implementation Plan: Audit Log and Compliance Streaming

**Branch**: `001-audit-log-streaming` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-log-streaming/spec.md`

## Summary

Extend Gitea's existing opt-in audit logging into a compliance feature for site and organization administrators. Reuse the current audit event model, action catalogue, recording service, scoped web pages, NDJSON export, and retention task. Add immutable event identity and outcome/target data, server-enforced query APIs, pre-storage redaction, database-backed delivery outbox and destination management, legal holds, service-account controls, retention administration, and integrity verification. Keep the feature disabled until an operator enables `[audit].RECORD_OUTPUT`.

## Technical Context

**Language/Version**: Go 1.27 (from `go.mod`); TypeScript and Vue 3 for interactive frontend changes, with Go HTML templates for simple admin pages.

**Primary Dependencies**: Existing chi routing, XORM and `models/db`, Gitea's `modules/queue`, `modules/egress/policy`, `modules/secret`, existing audit services, and existing API Swagger conventions. No new dependency is planned.

**Storage**: Gitea's supported SQL databases through XORM (SQLite, PostgreSQL, MySQL, MSSQL). Extend `audit_event`; add destination, delivery/outbox, hold, policy, and integrity checkpoint/state tables through `modelmigration`.

**Testing**: Go unit tests beside models and services; integration tests for database, API authorization, migrations, delivery retries and retention; focused frontend tests for any interactive components; e2e only for the administrator workflows that cannot be covered at a lower layer.

**Target Platform**: Self-hosted Gitea web service on supported server platforms and databases.

**Project Type**: Existing Go web application with Vue/TypeScript and Go-template frontend.

**Performance Goals**: Searchable events within 5 seconds of action completion; at least 95% of events delivered to healthy destinations within 60 seconds, per SC-001 and SC-004.

**Constraints**: Feature remains operator opt-in and reports inactive while disabled. Redact sensitive nested fields before persistence and every read/delivery path. Enforce site and organization authorization on the server. Delivery is asynchronous and at least once, so recipients deduplicate by stable event ID. Use secure transports and Gitea's egress policy. Preserve supported-database compatibility and the spec's 365-day default retention and hold precedence.

**Scale/Scope**: Existing audit instrumentation across authentication, repository, organization, package, Actions, and administration areas; two reader scopes; site and organization destinations; NDJSON HTTPS and RFC 5424 syslog over TLS; retention, legal holds, redaction, service-account policy, and integrity checks.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is the untouched Spec Kit template: it contains no ratified principles or gates. No constitutional requirements can be evaluated from it. Treat the repository's `AGENTS.md` instructions and backend, frontend, development, testing, and refactoring guides as the applicable project constraints. No conflicts with those constraints are identified; the plan extends the existing audit subsystem and does not add dependencies or a new top-level project.

**Gate before research**: Pass with the constitution limitation recorded; repository architecture and contribution constraints are known.

**Gate after design**: Pass. The design uses existing Gitea layers and database migration, routing, queue, egress, secret-storage, and testing patterns. New tables are limited to state that cannot be represented safely in the existing event row.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-log-streaming/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── audit-api.yaml
    └── audit-streaming.md
```

### Source Code (repository root)

```text
models/audit/                 # event, destination, delivery, hold, and integrity persistence
services/audit/               # recording, redaction, querying, routing, delivery, retention, integrity
modules/setting/              # operator opt-in and audit defaults
modelmigration/v29/           # schema migration; register the next migration in migrations.go
routers/api/v1/admin/         # site-wide query and export API
routers/api/v1/org/           # organization-scoped query and export API
routers/web/admin/            # site audit management and integrity views
routers/web/org/setting/       # organization destination management
routers/web/shared/audit/     # shared search, export, and presentation logic
templates/admin/audit/        # site management and integrity pages
templates/org/settings/       # organization stream destination settings
templates/shared/audit/      # event list and shared controls
web_src/js/                   # only for controls needing client-side interaction
modules/structs/              # API request/response types
routers/api/v1/swagger/       # API schema registration
options/locale/locale_en-US.json
tests/integration/            # end-to-end database, authorization, and delivery flows
```

**Structure Decision**: Keep audit persistence and business rules in the existing `models/audit` and `services/audit` packages. Add web/API handlers at their existing Gitea layer boundaries, use the current API structs and Swagger registration, and add SQL changes through the next `modelmigration/v29` migration. Keep delivery workers within `services/audit` and use `modules/queue` plus persisted outbox rows for recovery after restart.

## Complexity Tracking

No constitution violations are identified. The additional tables support independent destination state, retry recovery, hold matching, and retained integrity evidence; combining these into event metadata would make authorization, cleanup, and retry state difficult to enforce and query.
