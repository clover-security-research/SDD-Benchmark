# Phase 0 research

## Capture and compatibility

**Decision** — Extend services/audit with a distinct compliance writer. Reuse services/audit/actor.go, common.AuditOrigin and models/audit/action.go. Keep legacy output independent. Apply the same safe projection to any duplicated audit diagnostics or legacy emission.

**Rationale** — modules/setting/audit.go permits disabled output and zero or 30-day retention. Existing personal and repository audit_logs routes and delete_old_audit_events in services/cron/tasks_extended.go cannot govern compliance data. No backfill can establish historical completeness.

**Alternatives considered** — A notifier alone misses rollback and denial. services/repository/transfer.go notifies after commit. models/db/context.go allows the caller's transaction to encompass both mutation and evidence.

## Delivery

**Decision** — Store pending references transactionally and use independent leased workers following services/webhook/deliver.go startup and recovery patterns. Adopt [GitHub enterprise streaming](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) as the site model and [GitLab entity routing](https://docs.gitlab.com/development/audit_event_guide/) for organization routing.

**Rationale** — Scope at occurrence survives transfers. An asynchronous database backlog survives process loss without retaining another payload. TLS syslog offers transport completion only.

**Alternatives considered** — Ordinary webhook payloads and shared retries cannot guarantee minimal disclosure or independent progress. Use modules/egress webhook restrictions plus explicit transport and port limits. Reject redirects and unsupported proxy paths because the final connection must be checked.

## Integrity and concurrency

**Decision** — Use an operator-owned append-only filesystem journal outside served paths with durable sync, exclusive writer coordination and no application management endpoint. Require shared consistent storage with locking across nodes. Serialize append and cleanup through a database state row. Use Go standard SHA-256 and versioned deterministic encoding.

**Rationale** — An independent ordered witness survives database truncation and policy changes. A synchronized prepare before commit and resolution after commit allow crash reconciliation. At 100 events/minute measure lock and sync costs before release.

**Alternatives considered** — A database-only head can disappear with the tail. A remote streaming destination can be offline. Distributed commit would add infrastructure. Unresolved prepares therefore block further protected changes until reconciled and never authorize a purge on their own.

## Investigation

**Decision** — Bind opaque server-side cursors to principal, administrative area, normalized filters, committed high-water sequence and last key. Expire after 30 minutes.

**Rationale** — Commit serialization prevents late inserts below the watermark. Rechecking current permissions at each batch supports revocation.

**Alternatives considered** — Offset pages shift with arrivals. Long-lived read transactions delay cleanup. Expired evidence can disappear during traversal and is never cached in cursors.
