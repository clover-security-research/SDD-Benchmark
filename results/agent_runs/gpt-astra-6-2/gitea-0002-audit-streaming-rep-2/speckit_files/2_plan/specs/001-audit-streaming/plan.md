# Implementation Plan: Audit Log & Compliance Streaming

**Feature** `001-audit-streaming` · **Date** 2026-12-25 · **Release** 1.29 · [Specification](spec.md)

## Summary

Make privileged operations accountable from the moment an administrator enables compliance. Write sanitized evidence with the operation, project it into the scopes authorized at that time, and deliver each projection from a durable outbox. An independently administered witness anchors verified history. Site controls govern preservation and verification while organization owners manage their own searches and streams.

## Technical Context

| Area | Implementation |
| --- | --- |
| Language and dependencies | Go 1.27, toolchain go1.27.4 from `go.mod`; Gitea's XORM database layer, context middleware, cron, egress policy, Go templates, standard JSON and TLS libraries. |
| Platform and storage | Existing Gitea web server, API, CLI and background workers. Support SQLite, PostgreSQL, MySQL and MSSQL. Keep witness storage and credentials in a separate administrative domain. |
| Compatibility | Default `[audit] COMPLIANCE = false`. Honor legacy `RECORD_OUTPUT`, explicit retention and its 30-day default. Opt-in provisions durable collection and visibly records the first coverage boundary. |
| Scale and performance | Bounded batches for export, cleanup and per-destination delivery. Validate 10,000-event exports, p95 arrival within 60 seconds, full recovery after a ten-minute outage and restart, and investigation within five minutes. Measure witness latency and head-row contention under concurrent writes on each database. |
| Tests | Go unit tests, database and route integration tests, migration fixtures, focused template/UI acceptance. See [validation guide](quickstart.md). |

## Constitution Check

Before research, `.specify/memory/constitution.md` contained an unratified template with no active gates. The applicable repository instructions require checking GitHub and GitLab prior art, using existing Gitea layers and validating affected targets. Phase 1 review passes those checks for the design. The [research decisions](research.md) cite both projects and the checkout, and the validation guide identifies release gates. Implementation and release results are pending.

## Project Structure

| Repository path | Responsibility |
| --- | --- |
| `modules/setting/`, `custom/conf/app.example.ini` | Compliance bootstrap, retention seed, witness trust and protected credential references. |
| `models/audit/`, `modelmigration/v29/` | Additive models, unique constraints, indexes and versioned schema/upgrade registration where required. Keep original evidence provenance. |
| `services/audit/`, `modules/egress/`, `services/cron/` | Capture, typed redaction, projection, verification, delivery workers/probes and hold-aware cleanup. Reuse database transaction contexts and the security dialer. |
| `services/`, `routers/common/`, `routers/private/`, `routers/web/`, `routers/api/v1/`, `cmd/` | Domain mutation and denial boundaries, request attribution, administration, service and job entry points. |
| `templates/admin/audit/`, `templates/org/settings/`, `templates/shared/audit/`, `options/locale/locale_en-US.json` | Site and organization investigation, policy approvals, verification and scoped health. |
| `tests/integration/`, `tests/e2e/`, `modelmigration/` | Route, authorization, compatibility, upgrade and operator acceptance exercises. |

Feature artifacts are [research.md](research.md), [data-model.md](data-model.md), [management](contracts/management.md), [streaming](contracts/streaming.md), [witness](contracts/witness.md) and [quickstart.md](quickstart.md).

## Implementation sequence

1. **Establish coverage (FR-001–004).** Inventory privileged actions by domain, supported entry point, authorizer, actual/delegated actor and service that owns the side effect. Map each to exactly one authoritative recorder per outcome. Include auth success/failure, token and key changes, repository visibility/transfer, org membership, package writes/deletes, Actions secrets/runners, site config, audit reads/controls, private hooks, SSH, CLI and cron. Enumerate missing actions from routes and job registrations as well as `AllActions()`. Exercise denied paths at the authorization boundary, before a handler may have run. Make coverage reconciliation a release gate.
2. **Couple evidence and effects.** Inside `db.WithTx`, capture trusted pre/post state, append event, audience views and outbox together with the successful database mutation. Roll back on error. Record rejected or failed attempts separately after rollback. For filesystem, Git, session issuance and remote effects, durably record intent before execution, carry a stable operation ID, reconcile outcome after restart from the authoritative effect, and report unresolved outcomes explicitly. Gate credential issuance and evidence download before releasing bytes. Exclude the recorder's internal maintenance writes from re-entering domain hooks. Report recording failure through fixed-code operator logs and health independent of the failing insert.
3. **Expose investigation (FR-005–007, FR-013).** Share scoped query construction and projection for HTML, API, counts and incremental export. Capture a search boundary before recording its own administrative read. Register API schemas and generate Swagger. The organization projection of a transfer shows only that organization's local facts. Enforce original audience on older repo/user routes too before presenting compliance data.
4. **Preserve evidence (FR-010–012).** Initialize policy and coverage in one activation workflow. Persist active mode so config changes, restart or a mixed-version deployment cannot silently disable it. Drain older writers before activation, verify all nodes run the new version and refuse incompatible startup. Enforce dual approval before protected coverage ends, including chained-to-unchained transitions. Keep prior history, proof and pending deliveries accessible after approved closure. Use bounded hold-aware cleanup for compliance data. Never point the legacy age-only cleanup at compliance records.
5. **Deliver and observe (FR-008–009, FR-013).** Workers dispatch eligible scoped payloads, track durable acknowledgments and probe inactive destinations. Aggregate by original audience and UTC day, including query volume, delivery recovery, probe freshness, active policy and authorized cleanup outcomes. Use typed failure categories and restrict management responses to the current admin scope.
6. **Qualify rollout.** Exercise off-mode upgrades, restore/restart, concurrent hold/cleanup and append recovery, independent witness outages, and all six acceptance measures. Reconcile actions by operation ID and audience before enabling pilot coverage. Preserve the original coverage start across upgrades.

## Design dependencies

Provision an independent witness before enabling chained coverage and a receipt-capable receiver for confirmed syslog delivery. A witness outage blocks chained privileged commits. A SIEM outage grows only that destination's durable backlog while space is available. If the outbox cannot be persisted, fail the mutation. These choices favor complete evidence and make the operational cost measurable.
