# Implementation Plan — External Secret Backends & Rotation for Actions

**Feature identifier** `001-actions-external-secrets` · **Checkout** detached HEAD · **Date** 2026-11-27 · [Specification](spec.md)

## Summary

Add opt-in organization-managed Vault and AWS Secrets Manager connections. Resolve explicitly declared references at job startup using the executing job's verified repository, environment and trigger. Apply Gitea grants and provider authorization before delivery. Support renewable dynamic values and read-only passthrough on eligible Vault configurations. Expose sanitized health, access and lease outcomes in Actions.

## Technical Context

- **Language and application** — Go 1.27 (toolchain 1.27.4), Gitea server-rendered Go templates, existing TypeScript conventions where interaction requires them.
- **Dependencies** — XORM, existing Connect runner RPC and action YAML parser, instance secret encryption, egress policy, Actions OIDC signing, Vault HTTP API and AWS SDK for Go v2 for signing and service calls. Coordinate parser and runner protocol support with the pinned Actions libraries.
- **Storage** — Existing SQLite, PostgreSQL, MySQL and SQL Server support through XORM. Add migrations for organization configuration, environment approval, sanitized audit, and cleanup state.
- **Testing** — Go unit tests, SQLite integration, focused UI validation, provider contract tests with local HTTPS fakes and a live disposable-provider pilot.
- **Target** — Gitea 1.29 and compatible Actions runners. External-provider operations use bounded timeouts and concurrency so a slow backend does not exhaust unrelated task picks. Start with fresh reads and zero in-process reuse.
- **Scope** — Organization-owned connections, job-start delivery, Vault dynamic credentials and eligible Vault passthrough. See [research decisions](research.md).

## Constitution Check

Pre-research pass. The constitution file is an unfilled template. Applicable gates come from repository guidance and the specification.

Post-design pass. The design uses Gitea's model/service/router layering, owner and job-viewer authorization, existing settings and egress infrastructure, explicit runner compatibility, and focused unit and end-to-end coverage. Provider capability checks, an authoritative environment record, and a runner deadline are required to enforce the specification. The plan records the AWS consistency boundary and acceptance validation.

## Project Structure

| Repository path | Responsibility |
| --- | --- |
| `modules/setting/`, `custom/conf/app.example.ini`, `modules/egress/` | Disabled-by-default option and outbound enforcement |
| `models/actions/`, `modelmigration/` | Configuration, environment approval, audit and lifecycle state |
| `modules/actions/jobparser/`, `services/actions/` | Parse declarations, propagate caller provenance, gate approvals and resolve authorized requests |
| `services/actions/externalsecrets/` | Provider contracts, canonical path mapping, transport and lease operations |
| `routers/api/actions/runner/`, Actions runner dependency | Capability negotiation, task delivery and deadline updates |
| `routers/api/v1/org/`, `routers/web/`, `services/forms/`, `templates/`, `options/locale/locale_en-US.json` | Owner management, approved-environment UI and job reference summaries |
| `services/cron/`, `modules/metrics/`, `tests/integration/` | Health, lifecycle recovery, aggregate observability and verification |

Design artifacts are [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

## Phase 0 — Decisions

Resolved provider authentication and freshness, job context and approval, outbound transport and runner coordination in [research.md](research.md).

## Phase 1 — Design

1. Add the instance flag and strict transport. Normalize endpoints on save and validate DNS and selected IPs. Check policy per request, on pooled connections, and at dial time. Use explicit credential sources, TLS verification and bounded response sizes. Reject redirects for all provider calls, including health and cleanup. Never propagate raw SDK errors or request bodies.
2. Add owner-only org routes under existing Actions management middleware. Apply one service for web and API validation. Encrypt auth settings with `modules/secret` and the instance secret key. Delete grants with a connection, tombstone cleanup state until expiry, and scope all lookups to org ID. Periodic probes record status using a non-secret endpoint or identity operation. Use revision checks to avoid applying outdated health results after an edit.
3. Preserve declarations through workflow parsing and reusable expansion. Before any backend call for a job, validate its full request set, deny forks and other secret-ineligible runs, and verify repository, environment, provider capability and grants. Authorize the canonical provider operation and use the same canonical target for the request. Recheck policy revisions before delivery. Use fresh provider reads and stage the entire result in memory.
4. Integrate resolution between claim and delivery in `services/actions/task.go`. Keep slow provider calls outside the claim transaction. Commit sanitized attempt state and durable cleanup records before sending a payload. Route deterministic preflight failures to terminal failure with normal job notifications and downstream scheduling. For an abandoned response, release issued leases and let any new claim resolve independently with a new attempt identity. Never send partial values or place external values in workflow payloads or persisted task outputs.
5. Negotiate a runner capability for startup masking, expiry enforcement and authenticated lease-deadline updates. Keep deadline enforcement local even if heartbeat fails. Reuse task cancellation, terminal status and cleanup hooks, with deadline-driven renewal, restart reconciliation and bounded release retries as described in the [data model](data-model.md). Filter known secret values before runner log and output submission. Protect terminal status from stale renewals.
6. Record owner mutations, job outcomes and lease transitions with fixed categories. Gate successful reference summaries by existing job-view permission and keep credentials and provider handles out. Export bounded-cardinality counters and aggregate active organizations, resolution counts, reuse hits/misses and lease usage. Measure rotation-to-effect latency in controlled checks using the change effective at provider validation and first post-change resolution.
7. Validate the release criteria in the [quickstart](quickstart.md), including pilot completion rate and real-provider authorization. During implementation run `make fmt`, `make lint-go lint-templates`, `make generate-swagger` and `make tidy` after relevant changes. Document admin opt-in and provider prerequisites.
