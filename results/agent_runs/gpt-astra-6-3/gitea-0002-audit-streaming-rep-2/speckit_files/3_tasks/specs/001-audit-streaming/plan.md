# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-streaming` (Spec Kit identifier, detached HEAD at 23836eb610) | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: specs/001-audit-streaming/spec.md

## Summary

Add opt-in compliance recording to Gitea 1.29. Commit evidence and scoped delivery references with privileged changes. Serve authorized projections through shared Go services and preserve independently verifiable boundaries across cleanup. All four stories are release requirements.

## Technical Context

- Language and platform — Go 1.27 (toolchain 1.27.4), Gitea server and workers, Go HTML templates, existing frontend utilities.
- Dependencies — XORM, existing router and authorization middleware, modules/queue, services/cron, modules/egress, standard JSON, TLS and SHA-256. External immutable witness for protected deployments.
- Storage — SQLite, PostgreSQL, MySQL and MSSQL. Register new models and verify startup schema sync and upgrades under modelmigration conventions.
- Testing — Go unit and integration tests, browser tests for investigator and confirmation flows, controlled TLS receivers and isolated witness.
- Performance and scale — Bounded reads over 100,000 events, 99% of 10,000 arrivals within 60 seconds, recovery within 15 minutes at twice incoming capacity after ten minutes offline.
- Constraints — Preserve disabled installations, fail closed on recording errors, retain control history throughout 1.29, avoid credential-bearing copies and cross-scope disclosures.

## Constitution Check

Before research — Pass. The constitution is an unratified placeholder with no enforceable gates. Apply AGENTS.md, the specification and repository guides. Reviewed GitHub and GitLab prior art in [research](research.md).

After design — Pass. Existing layers and test conventions cover all four stories. Separate storage isolates legacy cleanup. The independent witness implements the specified trust boundary. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-streaming/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/interfaces.md
  quickstart.md
```

### Source Code (repository root)

```text
modules/setting/                       audit switch and operator settings
models/audit/                          compliance tables and transactional queries
services/audit/                        capture, projection, verification and delivery
services/cron/                         cleanup and probes
routers/init.go                        startup reconciliation and workers
routers/api/v1/                        admin and org endpoints
routers/web/                           admin and org pages
templates/admin/  templates/org/        audit views
options/locale/locale_en-US.json        UI strings
tests/integration/  tests/e2e/          access, recovery and browser coverage
```

Keep persistence in models and decisions in services. Share policy between web, API and workers. Extend domain services and early authorization guards where outcomes originate.

## Implementation sequence

1. **Lifecycle and capture (FR-001–006, 015).** Add COMPLIANCE=false independent of RECORD_OUTPUT. At coordinated startup drain prior workers, serialize mode changes under the state row and refuse mixed-mode writers. Record the closing transition before entering dormant mode. On reactivation open a new interval and show the gap since last confirmed coverage, including uncertain shutdowns. While dormant hide routes and navigation and stop all compliance work. Leave legacy behavior intact. While enabled route any parallel legacy writes through the same sanitizer.
2. Build an operation matrix across web, API v1, package and Actions protocols, CLI and jobs. Cover authentication and credential issuance, repository access and visibility, organization teams and roles, package publish/delete, Actions secrets and runners, site and audit administration. Assign one owner per outcome. Capture early denials at guards and domain failures after rollback in an independent transaction. Use db.WithTx and propagate insert errors to the outer commit. Withhold sessions, tokens and response success until durable. Stage external effects privately with durable intent and idempotent recovery, publish only through a committed visibility decision. Block paths lacking such a boundary until adapted. Alert operators with safe codes on failure and return unavailable. Never infer success from a notification. Prevent recursive logging of internal appends and worker bookkeeping.
3. **Investigation (FR-007–009, 017).** Implement [model](data-model.md) projections and [interfaces](contracts/interfaces.md) once. Resolve current roles before data access. Capture snapshot before recording the read. Audit export start and completion, cancellation or interruption. Recheck each chunk and stop on revocation. Render Admin → Audit and Org → Audit with shared filters, complete and human views, health and permitted controls. Use CSRF protection, escaped templates and localized messages.
4. **Preservation (FR-013–016).** Implement versioned previews, hold serialization, witnessed epochs and daily bounded purge transactions as described in the model. Verify surviving history before accepting expiry. Keep independent proof accessible across mode changes.
5. **Streaming (FR-010–012, 017).** Follow services/webhook/deliver.go worker lifecycle. Wake per generation after commit, scan due SQL rows on startup and periodically, lease work across nodes and reclaim expired leases. Limit batches to 100 events and 1 MiB, sending oversized records individually. Isolate destinations with fair scheduling and bounded timeouts. Retry transport errors, 429 and 5xx with jittered exponential delay from one second to 15 minutes. Pause permanent failures for correction. Fence edits against active sends, cancel and drain before acknowledging replacement. Recheck active generation and policy immediately before sending. Persist safe health counters independently of evidence expiry.
6. **Release validation.** Follow [quickstart](quickstart.md), including failure injection, workload and pilot gates. Update configuration examples and operator guides. Run make fmt, make generate-swagger and applicable make lint-go, make lint-templates, make lint-js and make lint-css targets after implementation.
