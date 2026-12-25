# Implementation Plan: Audit Log & Compliance Streaming

**Feature** `001-audit-compliance-streaming` · **Release** 1.29 · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Extend Gitea's audit packages with opt-in compliance capture. A privileged mutation, its sanitized evidence and its delivery work commit together in the application database. Search and delivery use ownership recorded at the time of the action. An independently administered witness preserves control history and lets reviewers verify the newest covered event even after retention cleanup.

## Technical context

| Area | Plan |
| --- | --- |
| Runtime | Gitea server, CLI and workers. Go 1.27, toolchain go1.27.4 from `go.mod`. Existing XORM transaction contexts, web middleware, Go templates and English locale. |
| Storage | Support SQLite, PostgreSQL, MySQL and MSSQL for the Gitea database. Use an independently administered PostgreSQL witness for compliance evidence. |
| Integration | Existing actor and origin contexts, action catalog, organization owner checks, cron, outbound policy, credential encryption and TLS. |
| Operating limits | Bounded query pages, export chunks and delivery batches. One destination per scope. Probe within five minutes even when idle. Run cleanup at least daily. |
| Pilot gates | Reconcile every exercised privileged operation. Zero seeded secret values or cross-tenant disclosures. Complete an org investigation in five minutes. Deliver 95% within one minute at each healthy receiver and drain a one-hour outage. Every active hold and every protected discrepancy must be accounted for. |
| Validation | Go unit and integration tests, migration/upgrade tests on supported engines and a timed browser workflow. Exercise restart, concurrency, independent witness failure and actual TLS transport. |

## Constitution check

Before research, `.specify/memory/constitution.md` contained an unratified template with no project-specific gates. Repository instructions and FR-001–015 govern this design. After design, the proposed packages, routes, storage model and validation workflow fit the existing project structure. Independent witness provisioning is the explicit deployment cost of FR-013 and FR-014. There are no unresolved constitutional exceptions.

## Project structure

| Repository path | Responsibility |
| --- | --- |
| `modules/setting/audit.go`, `custom/conf/app.example.ini` | Parse the compliance switch, witness connection and bootstrap defaults. Document configuration in the configuration cheat sheet per `docs/development.md`. |
| `models/audit/`, `models/user/`, `modelmigration/` | Add registered models, immutable event projections, state, indexes and designation. Register versioned schema changes using repository migration conventions. |
| `services/audit/`, `services/cron/`, `modules/egress/` | Own typed capture, protected evidence, authorized query, restart recovery, delivery, probes and cleanup. Reuse the egress policy on the actual connection. |
| `services/auth/`, `services/org/`, `services/repository/`, `services/packages/`, `services/actions/`, `cmd/`, `routers/` | Bind real operation and permission decisions to audit capture across shared services and entry points. |
| `routers/web/`, `templates/admin/audit/`, `templates/org/`, `templates/shared/audit/`, `options/locale/locale_en-US.json` | Expose site and org investigations, exports, controls and delivery health. Use server-rendered forms and existing CSRF protections. |
| `tests/integration/`, `tests/e2e/` | Validate scope, deployment, upgrades, operational failures and the two admin workflows. Keep pure projection and protocol tests beside Go packages. |

## Integration sequence

1. **Establish the recording boundary (FR-001–005, FR-013).** Inventory each privileged action by subsystem, entry point, common write or policy function, actor evidence and acceptance fixture. Trace web and REST calls to their shared service. Include Git over SSH/HTTP and private hooks, package registry protocols, runner RPC, CLI, cron and authentication provider callbacks wherever they exercise the privilege. Cover login success/failure, membership and role changes, repository visibility/protection and transfers, package publication/deletion or access changes, Actions credentials/secrets/runner changes, admin-only reads and policy writes. Each path needs an owner for recording a successful, failed or denied outcome. Extend integration coverage until each applicable inventory cell maps to an exercised fixture.
2. **Make failure behavior explicit.** Return audit errors to the mutation caller using its existing transaction context. Persist denials independently of rolled-back mutations. For operations with Git/filesystem or remote side effects, durably record an attributed intent before executing, then append the outcome under the same operation reference. Reconcile interrupted operations against authoritative state before retrying or reporting success. Fail closed before session issuance or privileged effects on evidence failure. Do not recursively audit the internal writes made to record a user action.
3. **Publish authorized reads (FR-006–008, FR-015).** Route list and export through one query implementation. Derive transfer projections inside the transfer transaction. Preserve a separate legacy view. Count daily events and query usage by day and area, and delivery successes/failures by destination ID. Calculate retention coverage from effective age and retained time bounds, and count distinct retained events matching any live hold. Restrict instance aggregates to site admins. Keep raw filters, URLs and principal names out of metric labels.
4. **Protect policy transitions and cleanup (FR-012–014).** Provision the witness before activation. Sequence holds, releases, expiry and purge against the same retention state. Validate from the independently known history through the latest covered head. Capture operator disablement before accepting operations outside coverage. In a mixed or failed rollout, block privileged writes until nodes agree on the effective state.
5. **Enable independent streaming (FR-009–011).** Enqueue sanitized copies atomically, lease work per destination and resume on restart. Validate the destination for every connection, including idle probes. Test both protocols with a real TLS listener. Delivery failure affects delivery health and backlog without undoing committed mutations.
6. **Validate rollout.** Check disabled, legacy-only, compliance-only and combined settings, witness interruption and restoration, and disable/re-enable transitions. Use the pilot gates above to decide release readiness.

## Design artifacts

[Research decisions](research.md) · [Data model and recovery](data-model.md) · [Administration contract](contracts/admin.md) · [Streaming contract](contracts/streaming.md) · [Validation quickstart](quickstart.md)
