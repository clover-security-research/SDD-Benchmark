# Implementation Plan for Gitea Rulesets and Push Protection

**Feature** · `001-rulesets-push-protection`  
**Checkout** · Detached at `23836eb610`  
**Date** · 2026-12-09  
**Specification** · [spec.md](spec.md)

## Summary

Add organization and repository policies on top of existing branch and tag protection. Share targeting, authorization and evaluation across ref mutation paths. Store redacted Rule Insights, scope delegated approvals to the requesting contributor and branch, and run external checks asynchronously with authoritative results tied to the current pull request head.

## Technical Context

| Area | Repository stack and design |
| --- | --- |
| Languages | Go 1.27 with toolchain 1.27.4, Go HTML templates, TypeScript and CSS. Node ≥22.18 and pnpm 12.17.0. |
| Dependencies | Existing Git command wrappers, XORM models, Gitea router and service layers, queues, outbound transport, audit and notification services. Use Go regexp for custom patterns. |
| Storage | Instance database with SQLite, PostgreSQL, MySQL and MSSQL coverage. Git objects supply source material. Persist policy, evidence, requests and external check runs. |
| Testing | Go unit and integration tests, SQLite locally, database CI matrix, Playwright for the blocked-push workflow and visibility. |
| Platform | Existing self-hosted Gitea server, HTTP and SSH Git transports, API v1 and server-rendered web UI. |
| Performance | Exercise 340 repositories with one organization policy. Load policy per repository operation and reuse commit traversal, scanner and verification results within the operation. Measure receive latency on clean and blocked pushes. |
| Constraints | Decide before moving refs, keep outbound calls off the push path, bound scan and response sizes, enforce the specified expiry and retention windows, and preserve existing protection. |
| Scope | FR-001–021, all six user stories, and validation for SC-001–006. |

## Constitution Check

The constitution file contains the stock template with no ratified principles. The pre-research gate uses the supplied repository instructions and development guides. The design follows existing dependency direction, XORM transaction and pagination conventions, API v1 documentation, Go templates, and repository test tooling.

Post-design gate passes. Policies start empty on upgrades, new rulesets start in Evaluate, and legacy protection remains in the decision path. Web and API share permission checks and evidence projection. New tables and settings use repository registration and configuration conventions. The design adds no independent service or framework.

## Project Structure

| Paths | Responsibilities |
| --- | --- |
| `models/`, `models/init.go`, `modelmigration/` | Ruleset and result models, registration, schema evolution and lifecycle cleanup. |
| `services/ruleset/` (proposed), `modules/git/`, `services/asymkey/` | Policy CRUD, authorization, ref evaluation, Git traversal and signer verification. |
| `cmd/hook.go`, `routers/private/`, `services/pull/`, `services/repository/` | Trusted receive and mutation contexts, merge eligibility and accepted-update dispatch. |
| `services/notify/`, `services/mailer/`, `services/audit/`, `services/cron/`, `modules/metrics/`, `modules/egress/` | Reviewer notifications, audit, expiration and retention, telemetry and outbound transport. |
| `routers/web/`, `routers/api/v1/`, `modules/structs/`, `templates/`, `options/locale/locale_en-US.json` | Settings, Insights, finding and bypass views, API DTOs and Swagger. |
| `modules/setting/`, `custom/conf/` | Feature configuration, defaults and operator documentation. |
| `tests/integration/`, `tests/e2e/` | Transport, persistence, compatibility and user workflow coverage. |

## Design sequence

1. Establish the data model, configuration, matching and permission services. Resolve local and inherited rules at operation time. Route settings and read views through shared projections (FR-001–003, FR-018–020).
2. Inventory actual ref writers and wire trusted operation context into a shared evaluator. Keep Git receive batch decisions in pre-receive. For server-generated changes, check final proposed objects before publication and recheck merge prerequisites at the existing merge race boundary (FR-003–009, FR-017).
3. Persist evidence with each decision, match permanent actors by authenticated identity and add conditional request transitions, notifications and audit (FR-009–013, FR-017–019, FR-021).
4. Queue external runs after accepted ref changes and PR head changes. Gate merges on authoritative results, project safe status and diagnostics, and add registration and connection testing (FR-006, FR-014–016, FR-019).
5. Finish retention, metrics, operator docs and acceptance validation. Regenerate Swagger and run applicable formatting, lint and database checks (FR-020–021).

## Design artifacts

- [Research and decisions](research.md)
- [Data model and state transitions](data-model.md)
- [HTTP, web, Git and external service contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)
