# Implementation Plan: Audit Log & Compliance Streaming

**Feature identifier** `001-audit-compliance-streaming` · **Checkout** detached at `23836eb610` · **Date** 2026-11-27 · [Specification](spec.md)

## Summary

Extend Gitea’s existing audit service with an opt-in compliance capture path that returns persistence errors to privileged callers. Persist a sanitized event and its delivery work together. Add scoped investigation and NDJSON export, isolated SIEM delivery, hold-aware cleanup, and verification against independently protected evidence.

## Technical Context

| Area | Decision |
| --- | --- |
| Language and framework | Go 1.27 with repository toolchain, XORM via `models/db`, existing web router, Go templates and English locale |
| Storage | Existing supported SQLite, PostgreSQL, MySQL and MSSQL configurations. Separate compliance tables and an operator-provisioned integrity journal with independent storage authority |
| Runtime | Existing Gitea server, hook processes and workers. Standard Go HTTP, TLS and JSON libraries |
| Tests | Go unit and integration tests, controlled HTTPS and TLS syslog receivers, and pilot workload and usability exercises |
| Scale | One million retained events, ten concurrent readers, and 100,000-record bounded-memory exports |
| Performance | At least 95% of pilot first pages within two seconds, first export record within five seconds, and 99% of events within one minute at 10 events/s. Deliver the entire 30-minute backlog within ten minutes of recovery |
| Defaults | Compliance off in 1.29, 180-day compliance retention, verification on, seven-day delivery retry deadline after first failure |

## Constitution Check

The repository constitution is an unfilled Spec Kit template. It defines no ratified gates. Apply the repository instructions and development guides for the affected areas, including existing routing, migration and test conventions, focused coverage and standard Make targets.

The post-design review confirms that the plan stays within the existing Go application and follows those conventions. The separately administered journal is required by FR-010’s trust boundary. No constitution exceptions are needed.

## Project Structure

| Location | Responsibility |
| --- | --- |
| `models/audit/`, `modelmigration/v29/` | Compliance models, indexes and upgrade registration |
| `services/audit/` | Capture, safe event schemas, scoped reads, streaming, retention and verification |
| `modules/setting/audit.go`, `custom/conf/` | Operator configuration and defaults |
| `routers/web/admin/`, `routers/web/org/setting/`, `routers/web/shared/audit/`, `routers/web/web.go` | Admin and org pages, exports and authorization |
| `templates/admin/audit/`, `templates/org/settings/`, `options/locale/locale_en-US.json` | Existing navigation, filter forms, evidence views and destination health |
| `routers/web/auth/`, `routers/common/`, `routers/private/`, `routers/api/`, `services/` | Privileged mutation and rejection boundaries across transports |
| `services/cron/`, `routers/init.go` | Lifecycle wiring, delivery polling, probes and cleanup |
| `tests/integration/` | Database, authorization, failure and delivery acceptance |

Design artifacts are [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Design sequence

1. Establish the compliance schema, activation epochs, typed action inventory and required capture API. Map each action and denial to its service or protocol boundary, actor fields, authorization-derived scope, safe before/after fields and failure behavior. Include authentication, credentials and secrets, site privilege and service-account designation, organization membership, repository lifecycle and protected settings/refs, package publication/deletion, runner lifecycle, privileged workflow operations and audit administration. Validate reachability through web, API, Git and worker entry points where applicable.
2. Convert DB-backed mutations to propagate capture errors through `db.WithTx`; record denials separately with safe scope derivation. For external mutations, durably stage the operation before the side effect, correlate its transaction/receipt with the outcome and reconcile interrupted operations. Capture both per-org projections of a transfer as one operation. Expose only finalized events to exports and delivery.
3. Add role-gated investigation, stable filter navigation and streaming exports. Keep legacy audit logging behind its existing settings and keep its cleanup isolated from compliance tables.
4. Add generation-scoped delivery, host-policy-enforced dialing, receiver auth, probes and sanitized status. Expose aggregate daily site counters for event volume, query use, delivery results and retention/hold coverage.
5. Enable hold-aware cleanup and integrity verification with explicit coverage markers and protected purge receipts. Exercise crash recovery at cross-store boundaries before pilot sign-off.
