# Implementation Plan: Audit Log & Compliance Streaming

**Branch** `001-audit-streaming` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [spec.md](spec.md)

**Input** [Gitea 1.29 feature specification](spec.md)

## Summary

Add an opt-in compliance ledger alongside existing activity logs. Commit sanitized outcomes with protected changes, expose scoped investigation and controls, and forward immutable records asynchronously. Preserve policy and expiry evidence in an operator-controlled journal.

## Technical Context

- **Language/Version** Go 1.27 (toolchain 1.27.4), Go HTML templates and existing Tailwind utilities.
- **Primary dependencies** Gitea web and API v1 routers, XORM, services/cron, modules/egress, standard JSON, HTTP and TLS. No new runtime service.
- **Storage** SQLite, PostgreSQL, MySQL and SQL Server plus durable operator journal.
- **Testing** Go unit, migration and integration tests, Playwright browser checks and timed receiver trials.
- **Target platform and project type** Self-hosted Gitea web service, CLI and background processes sharing configuration and storage.
- **Performance goals and scope** 100,000 searchable events, 100/minute, 99% healthy delivery within one minute, 15-minute outage drained within 30 minutes. Bound reads and sends to 100 records per batch.
- **Constraints** Fail closed on evidence loss. No receiver dependency in the write path. Keep existing audit data and permissions separate.

## Constitution Check

Before Phase 0 the constitution contained only template placeholders and no ratified gates. Repository checks cover prior art, package boundaries, migrations, localization and tests. Passed for planning. After Phase 1 the design retains these boundaries and documents validation below. No exceptions or unresolved choices.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-streaming/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/audit.md
  quickstart.md
```

### Source Code (repository root)

```text
modules/setting/   custom/conf/app.example.ini   modules/egress/
models/audit/      modelmigration/v29/           modules/structs/
services/audit/    services/cron/                services/repository/
routers/web/       routers/api/v1/               routers/common/
templates/admin/   templates/org/                options/locale/locale_en-US.json
cmd/               tests/integration/            tests/e2e/
```

**Structure decision** — Keep persistence in models, orchestration in services and permission adapters in routers. Extend existing subsystem entry points. Use shared template partials and localized forms.

## Phase 0 findings

[Research](research.md) resolves storage, trust boundaries, pagination and delivery choices. Keep legacy RECORD_OUTPUT and RETENTION_DAYS unchanged. Document COMPLIANCE=false and JOURNAL_PATH in the example ini and companion configuration cheat sheet PR. Require the journal when enabled. Coordinate configuration changes across all processes with traffic drained. Close coverage on shutdown and mark restart uncertainty since last durable checkpoint, including unclean stops. On disabled startup leave evidence untouched and register no compliance work. Reopen with a visible interval on reactivation.

## Phase 1 design

### Capture and disclosure (FR-001–009, FR-015)

Inventory each privileged operation against web, API, Git HTTP/SSH, package protocols, Actions RPC, CLI, jobs and internal services. Map authentication, credentials, grants, membership, roles, repository lifecycle and visibility, packages, workflows, secrets, runners, site settings and audit reads/writes to one owning service boundary each. Test every applicable combination with success, denial and failure. Capture middleware rejections before dispatch and suppress duplicate handler events via operation ID. Resolve initiator before impersonation, effective doer afterward and token/runner IDs from authentication. Snapshot ownership before mutation. Service classification never suppresses a privileged event.

Project typed safe fields before logging or persistence. Within db.WithTx append via the same context before outer commit. Roll back on error. Record denied and failed outcomes in a fresh transaction after rollback, including failed sign-ins. Gate session issuance and protected response bytes on durable recording. For external effects stage work privately, persist intent before execution and finalize outcome before reporting success. Reconcile interrupted intents against actual state on restart, compensate where possible and flag unresolved results. Return generic unavailable errors and alert operators without request values. Internal appends, probes and counters do not recursively audit themselves.

Share one scope resolver and query service across UI and API. Apply [contract](contracts/audit.md) checks before data access. Freeze the watermark before recording the read. Reauthorize independently of cached request roles. Stream bounded batches with cancellation and stop on revocation.

### Preservation (FR-013–017)

Use [model](data-model.md) transitions for append, holds and verification. Schedule hourly bounded cleanup with catch-up on startup, monitoring oldest eligible age against 24 hours. Recompute previews under the write lock. Require renewed confirmation if counts or policy changed. Keep independent policy evidence even while chaining is off. Report aggregate UTC daily metrics using scoped counters and indexed hold predicates.

### Forwarding (FR-010–012)

Wake workers after commit and poll due work every five seconds. Use per-generation leases with expiration, fair scheduling, bounded concurrent sends and ten-second deadlines. Schedule independent probes every four minutes. Retry with exponential delay from five seconds capped at five minutes. Recheck generation, eligibility and policy before sending. Coordinate in-flight sends with replacement and expiry through short per-destination leases. Never hold the ledger lock during network I/O. Recover expired leases on startup.

### Validation and rollout

Apply additive migrations first. Verify disabled compatibility, enable on a disposable installation and follow [quickstart](quickstart.md). Exercise crash boundaries, concurrent writers and cleanup on each database. Run make fmt, make generate-swagger, make lint-go, make lint-templates and migration tests during implementation. Disable and restart to suspend activity without dropping state. Retain the journal and database together during backup and restore.
