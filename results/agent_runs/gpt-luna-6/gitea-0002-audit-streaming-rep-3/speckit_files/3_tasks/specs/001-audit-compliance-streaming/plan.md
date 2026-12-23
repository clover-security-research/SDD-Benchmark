# Implementation Plan: Audit Log and Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-compliance-streaming/spec.md`

## Summary

Extend Gitea's existing audit-event model and recording service to capture structured, redacted privileged events, then add scope-safe query and administration APIs, retention holds, integrity verification, and durable delivery to NDJSON or TLS syslog destinations. Reuse the existing audit views, JSONL export, database and migration layers, cron framework, queue patterns, and egress policy. Keep recording gated by the existing `[audit].RECORD_OUTPUT` setting, whose default is disabled.

## Technical Context

**Language/Version**: Go version declared in `go.mod`; TypeScript/Vue 3 and Go HTML templates for existing admin pages.

**Primary Dependencies**: Existing Gitea packages, XORM, Gitea queue/cron systems, HTTP client and `modules/egress`; no new dependency is expected.

**Storage**: Gitea's supported SQL databases through XORM (SQLite, MySQL, PostgreSQL, MSSQL); schema changes in `modelmigration/` and model registration under `models/`.

**Testing**: Go unit and integration tests using the existing SQLite defaults and supported database matrix; Vitest and Playwright only for changed frontend behavior. See `docs/testing.md`.

**Target Platform**: Self-hosted Gitea server.

**Project Type**: Existing Go web application with REST API, Go templates, and Vue/TypeScript frontend.

**Performance Goals**: Meet SC-004: at least 99% of events reach a healthy destination within 60 seconds. Use bounded batches and asynchronous delivery so destination latency does not hold up the request that records an event.

**Constraints**: Feature disabled by default through `[audit].RECORD_OUTPUT`; redact sensitive values before persistence; enforce instance/org authorization on every list and export; use portable database operations; outbound destinations must pass the instance egress policy during connection and redirect handling; retries are at-least-once and events carry stable identifiers for receiver deduplication.

**Scale/Scope**: Build on the existing `audit_event` table and event catalogue across authentication, repository, organization, package, Actions, and administration actions. The spec does not set a maximum event volume; batch and retry storage must be bounded per worker without dropping persisted events.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only the generated placeholder text and no ratified principles or gates. No constitution-based gate can be evaluated. Repository guidance applies: preserve Go package layering, follow API Swagger conventions, use database migrations for persisted model changes, and cover new behavior with the existing test types.

**Gate result**: No ratified constitution violations identified. The implementation needs schema additions and a worker because the requirements explicitly require persistence, holds, integrity evidence, and delivery retries; these fit the existing Gitea model/service/cron architecture.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── audit-api.yaml
└── tasks.md              # Created by the separate tasks step
```

### Source Code (repository root)

```text
models/audit/                 # Extend Event and add settings, hold, destination,
                              # delivery and integrity persistence models
models/user/                  # Add auditable service-account designation
modelmigration/               # Add schema migration and migration model
modules/setting/              # Preserve the default-off audit gate; map settings
services/audit/               # Redaction, attribution, event recording, integrity,
                              # query authorization helpers, and delivery services
services/cron/                # Retention cleanup and destination health/retry scheduling
routers/api/v1/               # Site and organization audit query/export/management APIs
routers/web/admin/            # Site-level audit configuration and management handlers
routers/web/org/setting/       # Organization destination and audit handlers
routers/web/shared/audit/     # Shared scoped query and view behavior
templates/admin/audit/         # Site administration views
templates/org/settings/        # Organization audit stream views
web_src/js/                   # Focused frontend behavior where existing templates need it
tests/                        # Existing Go unit/integration and web e2e locations
```

**Structure Decision**: Extend the existing Gitea backend and UI packages. Current audit persistence and query code is in `models/audit/`; recording and export are in `services/audit/`; list/export handlers are already shared by site, organization, user, and repository pages. No separate service or project is needed.

## Constitution Check (Post-Design)

The design continues to use the existing Go/XORM layers, migration flow, API schema process, and UI stack. No new runtime dependency or separate project is introduced. The database-backed delivery outbox and integrity manifest add models to meet explicit durability and verification requirements; they do not violate any ratified constitution rule (none is present).

## Complexity Tracking

No constitution violations require an exception.
