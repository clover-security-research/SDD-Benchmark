# Implementation Plan: Rulesets and Push Protection

**Feature** `001-rulesets-push-protection` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Organization owners define a common policy once. Repository admins see the inherited requirements and can add local ones. Evaluate each authorized ref change against every applicable ruleset before publication, retaining the existing protected-branch and protected-tag decisions. Give contributors a restricted explanation for a rejected push and reviewers a time-limited, auditable way to grant an exception.

## Technical context

| Area | Implementation choice |
| --- | --- |
| Project and platform | Extend the Gitea server and Git hook command in the existing Go 1.27 module (toolchain go1.27.4). Support existing HTTP/SSH transports and Gitea deployment platforms. |
| Dependencies | Native Git plumbing, chi routers, XORM, existing Gitea key verification, queues, webhook egress policy, notifications, audit and metrics. Server-rendered Go templates with TypeScript enhancements and existing CSS utilities. |
| Storage | Add versioned, indexed tables compatible with SQLite, PostgreSQL, MySQL and SQL Server. Keep policy configuration and historical evidence separate. |
| Cost and limits | Default 75 rulesets per owning scope, 180 days of history and a 10-second external delivery timeout. Stream commit traversal and file additions, reuse blob/diff reads within the receive, and skip binary files and files above 1 MiB. External HTTP delivery runs outside the receive path. |
| Tests | Go unit and SQLite integration tests, multi-database migration coverage, focused Playwright UI coverage, Vitest when client logic warrants it. Measure push latency and memory with overlapping policies and a many-commit receive at staging. |

## Constitution check

Before research, `.specify/memory/constitution.md` contained an unratified template with no enforceable gates. The repository instructions supply the applicable design and validation conventions. After design, the plan uses existing packages and tooling, retains current authorization and branch protection, and includes migration, API generation and targeted testing. Neither gate requires an exception.

## Project structure

| Repository location | Responsibility |
| --- | --- |
| `models/ruleset/`, `modelmigration/` | New XORM records, indexed access, transactional decisions and schema registration/migration. |
| `services/ruleset/`, `modules/glob/`, `modules/git/`, `services/asymkey/` | New shared policy service composing existing helpers for selectors, Git inspection and signature verification. |
| `cmd/hook.go`, `routers/private/`, `modules/private/`, `modules/repository/` | Receive-batch identity, trusted actor/PR context, pre-publication decisions and post-publication reconciliation. |
| `services/repository/`, `services/pull/`, `services/release/` | Direct ref writers, merge readiness and PR head-change triggers. |
| `routers/api/v1/`, `modules/structs/`, `routers/web/`, `templates/`, `web_src/` | REST contracts, settings, inherited policy listing, blocked push, review, Insights and checks panel. Localize in `options/locale/locale_en-US.json`. |
| `modules/egress/`, `modules/queue/`, `services/webhook/`, `services/notify/`, `services/mailer/` | Controlled outbound delivery, status publication and notifications. |
| `modules/setting/`, `custom/conf/app.example.ini`, `services/cron/`, `services/audit/`, `modules/metrics/` | Operator controls, retention and reporting. |
| `tests/integration/`, `tests/e2e/`, `docs/` | Acceptance coverage and concise guides for setting policy, using exceptions, API management and coexistence with existing protections. |

## Implementation sequence

1. **Persist and target policies (FR-001–003, FR-020).** Land schema, settings, permissions and management UI/API first. Scope the configurable limit transactionally. Resolve inherited policies on current repository ownership/name and default branch. Offer read-only inherited rows and owner-only mutation. The global switch skips enforcement, jobs and management mutations. Default both feature and built-ins on. Upgrades seed zero policies.
2. **Gate ref updates (FR-003–009, FR-017).** Authenticate before evaluation. Carry credential identity and the trusted merge context across internal Git pushes. Compute operation kind from full ref and old/new objects, including deletion and non-fast-forward updates. Check every matching non-disabled policy. Within each, resolve actor bypass, then branch grant, then all configured rules. Verify qualifying PR approvals and typed checks against the reviewed source head. Persist per-rule evidence and honor the combined Active and legacy decision. Evaluate violations appear only in Insights. Avoid duplicate evaluations on merge previews. Inventory direct ref creation, renames, deletion, contents and release-tag writers and route them through the same gate wherever they do not invoke receive-pack.
3. **Inspect incoming history (FR-007–008).** Use quarantined objects and the traversal in the research decision. Share commit verification and diff reads across eligible policies. Fail closed on incomplete Active inspection and return a safe diagnostic. Persist the rejected evidence and blocked link before replying to Git. A rejected ref must never be published to obtain its evidence.
4. **Deliver checks (FR-006, FR-014–016).** On accepted new heads and relevant PR synchronizations, enqueue durable deliveries and mark the associated revision pending. Bind inherited requirements per repository by owner-approved service ID. Make current-head success the only satisfying external outcome. Apply outbound policy on each hop and cap time, retries and sanitized response text as specified in the contract.
5. **Review exceptions (FR-009–013, FR-018–019).** Connect all three reason entry points to one request service. Require the rejected contributor, a blocking branch rule and designated teams. Preserve the first decision and enforce both deadlines on reads and use. A grant covers repeated retries including rebases. Every use records its request ID. Neither a grant nor a listed actor bypasses another policy or grants write permission.
6. **Report and validate (FR-017–021, SC-001–005).** Apply repository visibility before counting and paging Insights. Export evaluation counts, blocked secret types, request status counts, decision-time median, external check latency and failure rate. Use decision timestamps for the median and failed terminal deliveries over completed deliveries for failure rate. Record configured audit events for policy CRUD mutations, decisions and check registration/removal. Use masked projections throughout shared surfaces. Collect rollout measures described in research. Stage with Ostara and Lumen on 2027-02-22, verify beta detector parity, protocol interoperability and entry-point coverage before the 2027-03-15 freeze, and target GA on 2027-04-20.

## Validation and design artifacts

Use isolated matcher, traversal, rule and expiry tests for boundary cases. Use real receive-pack integration tests to verify ref immutability and quarantine access, plus competing reviewer transactions and stale service responses. Exercise public/private readers and organization filters at the HTTP boundary. Run `make fmt`, applicable lint targets, `make generate-swagger` and Swagger validation with the implementation.

- [Research and decisions](research.md)
- [Data model and state transitions](data-model.md)
- [API, Git, UI and external service contracts](contracts/interfaces.md)
- [Quickstart and acceptance scenarios](quickstart.md)
