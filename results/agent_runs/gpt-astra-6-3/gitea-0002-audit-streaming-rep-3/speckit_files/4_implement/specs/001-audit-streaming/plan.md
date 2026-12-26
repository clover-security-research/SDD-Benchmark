# Implementation Plan: Audit Log & Compliance Streaming

**Branch** `001-audit-streaming` (detached checkout) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add opt-in compliance recording to Gitea 1.29. Commit sanitized evidence and forwarding obligations with privileged changes. Use one authorization and query service for web, API and export. Preserve independent proof of policy decisions and ledger coverage.

## Technical Context

- **Language and dependencies** Go 1.27 (toolchain go1.27.4), XORM, existing web and API v1 routers, Go templates, existing queue and cron, standard HTTP, TLS and JSON packages.
- **Storage and platform** Gitea server and workers sharing the supported SQL backend, including SQLite, MySQL/MariaDB and PostgreSQL. Operator-provided immutable witness and TLS receivers.
- **Testing** Go unit tests, migration tests, SQLite integration and CI database matrix, browser acceptance and controlled TLS fixtures.
- **Scale and constraints** Bound memory by batch size for 100,000 events. At 100 events/minute for an hour deliver 99% within 60 seconds and recover ten minutes of backlog within 15 minutes. No unrecorded success, unauthorized disclosure or silent loss.

## Constitution Check

Before research, pass. The constitution contains only unratified placeholders. Apply AGENTS.md, development guides and spec.md as review criteria. GitHub and GitLab precedents are linked in [research](research.md).

After design, pass. The design uses existing packages, isolates compatibility behavior, specifies migrations and tests, and documents the independent trust dependency. No constitutional exceptions or unresolved decisions.

## Project Structure

### Documentation (this feature)

`specs/001-audit-streaming/` contains spec.md, plan.md, [research.md](research.md), [data-model.md](data-model.md), [contracts/audit.md](contracts/audit.md) and [quickstart.md](quickstart.md).

### Source Code (repository root)

- modules/setting/audit.go and custom/conf/app.example.ini define options. Mirror configuration text in the companion Gitea docs cheat sheet per docs/development.md.
- models/audit, models/user and modelmigration/v29 own storage, account classification and additive schema changes. Register migrations and exercise upgrades with existing data.
- services/audit owns capture, policy, query, verification and dispatch. routers/common supplies request facts. services/cron schedules maintenance.
- routers/web/{admin,org/setting,shared/audit}, templates/{admin/audit,org/settings,shared/audit} and options/locale/locale_en-US.json extend existing views. routers/api/v1 and modules/structs expose equivalent operations and Swagger.
- Colocate unit tests and extend tests/integration/admin_audit_test.go with role and transport fixtures.

## Phase 0 conclusions

Adopt the decisions in research.md. Before rollout inventory each action against web, API, Git/SSH, CLI, background and runner paths. Record its authoritative mutation, identity source, denial branch, external effects and fault-injection test. Block release for uncovered privileged paths.

## Phase 1 design

### Activation and capture (FR-001–006)

Default COMPLIANCE=false. Require RECORD_OUTPUT=database, valid retention and functioning witness on activation. Reject invalid startup combinations before serving writes. Persist activation under a database lock. Require coordinated worker upgrades and refuse mixed modes. On disable record a boundary, warn at startup and in Admin, pause dispatch and cleanup, retain holds and evidence, and mark the gap on resume. Gate legacy deletion in services/cron and the model after first activation. Freeze preactivation rows separately as unverified, outside compliance exports. Never-enabled sites retain existing behavior.

Instrument authoritative services for authentication/session issuance, credentials, repository permissions and visibility, organization roles, packages, Actions secrets and runners, user and site administration. Include command and automated callers. Resolve principal, delegation, runner and credential IDs from trusted authentication state, IP from trusted proxy handling and ownership from locked resources. Reject metadata overrides. Use a typed action schema and sanitize before encoding, logging or enqueueing. Suppress duplicate notifier writes for covered operations.

Within the outer transaction capture previous values, perform mutation, derive actual result and append event, witness intent and outbox rows. Propagate every error to rollback. Record denial or failure separately after rollback with bounded reason codes. If unavailable, deny the operation and raise a safe operator alarm. Stage blobs and defer publication, session return and notifications until commit. For external effects persist intent before execution, use idempotent reconciliation and keep results pending until durable outcome recording. Require a reversible staging or gated publication path before enabling each subsystem.

### Investigation (FR-007–009, FR-018)

Resolve live site or organization authority at each request and export batch. Apply one scope predicate before all filters, lookups and aggregates. Keep legacy user/repository readers isolated. Capture a sequence ceiling before logging the read. Use descending keyset pages and invalidate on relevant cleanup. Stream bounded batches with completion indicators. Render filters, detail differences, export status and scoped daily metrics through shared templates. Count query use by requested scope and delivery outcomes by destination owner. Compute held and expired counts with distinct events, including their overlap.

### Preservation (FR-013–017)

Serialize policy updates, hold activation and bounded hourly cleanup transactions through the same versioned policy row. Re-evaluate age, expiry and every hold at deletion. Preserve independent manifests before removal and reconcile receipts per contracts/audit.md. Record access, attempts, decisions and effective changes without recursively auditing internal inserts. Verify ordered ranges against independent receipts, including the latest head. Expose coverage intervals and discrepancies.

### Forwarding (FR-010–012)

Create one obligation per matching active revision transactionally. Enqueue IDs after commit, replay on startup and scan due rows every ten seconds. Lease bounded batches per destination with fair concurrency and lease recovery. Retry unconfirmed handoffs with jittered exponential delay capped at one minute. Probe every four minutes independently. Serialize destination replacement with dispatch, drain in-flight work and pause old revisions. Keep their copies until confirmed or explicitly retired. See the contract for transport checks.

## Complexity Tracking

The separate ledger prevents legacy cleanup from bypassing holds. The external witness supplies an independent history that SQL administrators cannot rewrite. No additional queue service is required.
