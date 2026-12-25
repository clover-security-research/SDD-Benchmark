# Implementation Plan: External Secret Backends and Rotation for Actions

**Branch** 001-actions-external-secrets (Spec Kit identifier, detached checkout at 23836eb610)  
**Date** 2026-12-24 · **Input** [Feature specification](spec.md)

## Summary

For 1.29, add owner-managed Vault and AWS connections and resolve explicit references at task claim. Preserve local secrets and ordinary jobs. Gate rollout on provider enforcement, verified provenance and runner support. [Research](research.md) records the integration decisions.

## Technical Context

- **Language and platform** — Go 1.27, Gitea server and Actions runners, existing Go templates and English locale. Use server-rendered forms.
- **Dependencies** — actionslib, YAML v4, Connect RPC, XORM, modules/secret and modules/egress. Add only required AWS SDK v2 modules. Use Go HTTP for Vault.
- **Storage** — Existing SQLite, MySQL, PostgreSQL and SQL Server databases. [Data model](data-model.md) separates durable control records from transient secrets.
- **Testing** — Go unit tests with fake clock and provider transports, SQLite integration, migration matrix and Playwright owner flow. Validate real provider policies separately.
- **Performance and scope** — No provider calls on ordinary jobs. Bound parallel reads per instance, cancel on first failure and index due cleanup. Two providers, latest only. Measure 100 invalidations per provider and pilot outcomes in [quickstart](quickstart.md).

## Constitution Check

Before research, the constitution contained only unratified placeholders. No project principles were available to enforce. Repository guidance and FR-001–015 govern design. After design, both interfaces share authorization, outbound checks cover all operations, and unsupported guarantees deny access. No constitutional exceptions. Positive provider and runner trials remain release gates.

## Project Structure

### Documentation (this feature)

specs/001-actions-external-secrets/ contains plan.md, spec.md, research.md, data-model.md, quickstart.md and contracts/{management,workflow}.md.

### Source Code (repository root)

| Area | Planned changes |
|---|---|
| modules/setting/actions.go, custom/conf/app.example.ini | Default EXTERNAL_SECRETS false and EXTERNAL_SECRETS_REUSE_TTL 60s. Zero disables reuse. |
| models/actions, modelmigration | Register additive tables, revision transactions and due-access queries. Encrypt configuration with modules/secret and setting.SecretKey. |
| services/actions/externalsecrets | Shared policy, reference parser, provider adapters, audit and lifecycle coordination. |
| routers/web/web.go, routers/web/org, templates/org, options/locale/locale_en-US.json | Owner settings, grants, approval and audit views per [management contract](contracts/management.md). |
| routers/api/v1/api.go, routers/api/v1/org, modules/structs | Organization-only routes and separate write and response DTOs. Generate Swagger. |
| services/actions/task.go, reusable_workflow.go and rerun.go in that package | Preserve root provenance, resolve after claim and handle terminal failures per [workflow contract](contracts/workflow.md). |
| routers/api/actions/runner, routers/api/actions/job_summary.go, services/cron | Capability checks, protected start and heartbeat, output controls, health and recovery workers. |
| tests/integration, tests/e2e | Cross-interface and runner acceptance scenarios. |

## Delivery sequence

1. Establish settings, migrations and owner management (FR-001–005). CheckHostIPs on save and NewHTTPTransport from the same egress policy on each request. Require HTTPS, reject userinfo, redirects and proxy overrides, disable connection reuse and SDK endpoint discovery. Include STS, login and cleanup. Schedule bounded health probes without secret reads.
2. Implement attempt authorization and adapter contracts (FR-006–011). Verify origin at event ingestion and retain immutable links through reruns. Hold environment jobs for owner approval before dispatch. Revalidate all decisions at delivery. Launch adapters always miss. Any future reuse requires current proof and exact org, connection revision, identity, repo, environment, attempt, path, key and version match within both TTL and lease.
3. Coordinate lifecycle (FR-012–013). Renew ahead of expiry only after fresh policy and version checks. On completion, failure, timeout, cancellation, lost runner, withdrawal or disable, stop execution and enqueue release. Reconcile on startup and periodically across nodes with claimed rows. Keep cleanup running while disabled. Drain protected work before rolling configuration changes across nodes.
4. Record safe events for every change and decision including failed releases (FR-014–015). Aggregate distinct configured orgs, resolution attempts by result, hits over hits plus misses, active leases and first successful delivery minus provider rotation time per resource version. Report unavailable for absent timestamps or empty denominators. Expose aggregate counts through instance metrics without resource labels.

## Complexity Tracking

Runner protocol support and provider-side fencing are external dependencies. Validate them before enabling protected jobs. Stock AWS eventual consistency and document-wide permissions cannot establish every guarantee. Keep affected operations unavailable until a compatible deployment proves them.
