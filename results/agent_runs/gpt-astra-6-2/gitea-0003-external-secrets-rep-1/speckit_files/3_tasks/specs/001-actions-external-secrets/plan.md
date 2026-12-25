# Implementation Plan: External Secret Backends & Rotation for Actions

**Feature** `001-actions-external-secrets` · **Checkout** detached HEAD · **Date** 2026-12-24 · **Input** [Release 1.29 specification](spec.md)

## Summary

Resolve external references when Gitea assigns a trusted Actions job. Keep connection credentials on the server, authorize the final path and field against the caller's grant, and read under a separate identity that the backend can deny and audit. Deliver values only after the entire job preflight succeeds. Ordinary Actions secrets keep their existing dispatch path. The feature defaults off.

## Technical context

| Area | Design |
| --- | --- |
| Server and clients | Go 1.27 (repository toolchain go1.27.4), chi, XORM, Go templates, Actions jobparser and actionslib runner messages. Use the existing Prometheus collector. Use maintained provider clients with an injected policy-aware HTTP client and explicit credential sources. |
| Deployment | Existing Gitea server and SQL database on SQLite, MySQL, PostgreSQL or MSSQL. Support concurrent Gitea instances. Negotiate runner support for protected delivery and lifecycle control. Companion runner/protocol changes are a release dependency. |
| Scope | Organization-owned repositories, Vault including the internal pilot, and KMS-backed AWS Secrets Manager. Resolve latest in 1.29. Backend administrators own role bindings, freshness controls and rotation. |
| Costs and bounds | Scope temporary values to one task incarnation. The configured reuse window defaults to 60 seconds, capped at lease expiry. Never hold an assignment transaction during remote I/O. Bound calls by cancellation and timeouts. Cache misses and backend failures must remain distinguishable. |
| Testing | Go table tests for grammar, grant matching and provider state. SQLite integration via real router, scheduler and runner RPC boundaries with controlled backends and clocks. Exercise migration portability in database CI. Confirm provider semantics against live pilot backends before release. |

## Constitution check

**Before research — pass.** The checked-in constitution contains template placeholders only. No ratified principles or exceptions apply. Repository guidance governs layering, migrations, API conventions, tests and configuration documentation. The specification supplies the release gates for authorization, freshness and lifecycle.

**After design — pass for planning.** The design locates policy in services, uses the existing database and egress layers, and gates each provider mode on enforceable properties. The [validation guide](quickstart.md) maps the five acceptance outcomes to observable results. Live-provider evidence and companion runner interoperability are implementation release gates.

## Project structure

| Location | Planned responsibility |
| --- | --- |
| `modules/setting/actions.go`, `custom/conf/app.example.ini` | Instance switch and TTL. Document both in the configuration cheat sheet companion change. |
| `models/actions/`, `models/audit/`, `modelmigration/` | Connection/grant records, task ownership and cleanup state, audit metadata, additive schema and indexes. |
| `modules/actions/jobparser/`, `services/actions/` | Preserve reference syntax during ingestion and matrix/reusable expansion. At dispatch resolve the trusted caller, evaluate inputs, authorize and assemble the ephemeral runner response. |
| `modules/egress/`, new `services/actions/externalsecrets/` | Shared checked transport, scoped provider authentication, field projection, authoritative version checks, renewal and cleanup. |
| `routers/api/actions/runner/`, `routers/api/actions/` | Capability negotiation, attempt-bound execution and reporting, safe logs, outputs and summaries. |
| `routers/api/v1/`, `modules/structs/`, `routers/web/org/`, `templates/org/settings/` | Owner-only CRUD, redacted status and grants through the same service. Add Swagger descriptions and regenerate the public API. |
| `routers/web/repo/`, `templates/repo/actions/`, `options/locale/locale_en-US.json` | Show server-recorded resolution outcomes to existing authorized job viewers. |
| `services/cron/`, `modules/metrics/`, `tests/integration/` | Periodic reachability, outstanding lease reconciliation, operator metrics and acceptance coverage. |

## Execution design

1. **Configure and grant (FR-001–004).** Start with storage, strict org-owner checks and management surfaces. Serialize edits with revision checks. Include configuration audit in the mutation transaction. Apply instance policy at save and on every provider operation, including STS and freshness checks. Reject redirects and any proxy mode that cannot enforce destination policy. Health probes exercise connectivity without reading a secret.
2. **Resolve (FR-005–009, FR-011).** Extend the job parser at expression boundaries. Resolve the caller chain, repository ownership, execution origin and environment from server state. Evaluate inputs once, reject ambiguous addressing, then match every exact field before contacting providers. Read under scoped backend identities. After I/O reconfirm the live task and authorization revisions before handing off values. Denials fail the job once with a value-free reason. Generic task assembly errors currently requeue, so give terminal preflight errors a distinct outcome.
3. **Maintain authority (FR-009–012).** Each resolution is a new authorization decision, including within TTL. Use authoritative provider evidence or fail closed. Bind any lease to its exact task. Record cleanup intent before issuance, reconcile interrupted issuance using an attempt-specific backend handle, and release on terminal transitions or assignment loss. Gate leased delivery on a runner that stops dependent processes before their last acknowledged deadline even if disconnected. Passthrough requires backend checks at use time and an exact read-only field scope. Document supported deployments in [research](research.md).
4. **Observe (FR-013–014).** Store structured reason codes and reference identities. Build summaries from those records. Count distinct participating orgs from enabled connections, resolutions by outcome and cache decision, and leases by lifecycle state. Compute hit ratio over eligible lookups, excluding pre-lookup denials. Observe time from an authoritative rotation timestamp to the first successful delivery of the new generation once per connection/path/generation using an atomic marker. Omit unknown rotation times. Use bounded provider/mode/outcome labels. Keep paths, org names and handles out of metric labels.

## Phase outputs

- [Research and provider decisions](research.md)
- [Data model and transitions](data-model.md)
- [Owner management contract](contracts/management.md)
- [Workflow and runner contract](contracts/runtime.md)
- [Quickstart and acceptance runs](quickstart.md)
