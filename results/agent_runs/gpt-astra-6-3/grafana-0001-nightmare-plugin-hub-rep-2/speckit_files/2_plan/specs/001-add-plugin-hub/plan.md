# Implementation Plan: Plugin Hub

**Branch** `001-add-plugin-hub` (Spec Kit identifier, detached checkout) | **Date** 2026-12-25 | [Specification](spec.md)

## Summary

Build an account catalog in Grafana with immutable approvals and stack workers that verify each release locally. Keep ordinary plugin management independent. Deliver backend and frontend changes in separate PRs with Hub disabled by default.

## Technical Context

- Go 1.27.4 server, TypeScript 6, React 19, Node 26.13.0 and pnpm web client.
- Wire, featuremgmt, licensing, accesscontrol, plugin manager, data source and secrets services, RTK Query, Grafana UI and Emotion.
- Grafana SQL migrations for SQLite, PostgreSQL and MySQL. Private object storage, encrypted credentials and local immutable plugin directories.
- Go testing/synctest, SQL matrix, Jest with React Testing Library and Playwright on Enterprise and Cloud test deployments.
- Multiple accounts and stack replicas, five concurrent deliveries per account by default. Aim for median fleet completion under ten minutes and p90 eligible adoption under 48 hours.
- Require signed-only loads, offline operation and zero cross-account changes or credential disclosures. No public rehosting, new sandbox or billing changes.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains unratified placeholders only. Apply AGENTS.md conventions for service boundaries, tests, generated code and separate delivery.

**After design — pass.** Existing modules retain dependency direction. New interfaces isolate deployment-specific providers. Tests cover authority, trust and rollback. No new metrics or workspace modules planned. No exceptions.

## Project Structure

### Documentation

Under specs/001-add-plugin-hub/ keep [research](research.md), [data model](data-model.md), [interfaces](contracts/hub.md) and [validation guide](quickstart.md) alongside this plan and spec.

### Source code

| Repository path | Responsibility |
| --- | --- |
| pkg/services/pluginhub/ | New catalog, policy, SQL repository, signer, fetcher, dispatch and reconciliation services with colocated tests |
| pkg/api/ and pkg/server/ | Thin authenticated handlers, Wire providers and worker lifecycle |
| pkg/services/sqlstore/migrations/ | Additive schema, unique constraints and queue indexes |
| pkg/services/featuremgmt/, pkg/setting/ and conf/defaults.ini | Off-by-default pluginHub and source settings |
| pkg/services/pluginsintegration/ | RBAC, dedicated PluginSource, trust adapters and pipeline wiring |
| pkg/plugins/manager/ | Narrow injected validation interface where needed across the Go module boundary |
| public/app/features/plugins/ | Member route, hub/ pages, typed API, capability-aware controls and tests |
| docs/ | Operator guide following docs/AGENTS.md |

## Implementation design

### Account and publication (FR-001–005, FR-007)

Resolve account and stack from trusted deployment bindings. Require licensing FeatureEnabled and toggle even for activation, then active state for all normal operations. Recheck at job claim and commit. Keep Hub provenance after disablement and fail closed on subsequent Hub loads. Register independent roles. Generate toggles and Wire via `make gen-feature-toggles` and `make gen-go`.

Quarantine uploads, parse metadata without execution, compare declared identity and permissions against plugin.json and sign validated files for account-owned roots. Verify before listing. Import public candidates by upstream identity on submission. Compute review differences by path and digest, permissions, roots, source and safe configuration including credential change indicators. Approve with a compare-and-swap on release digest and predecessor revision. Commit audit and delivery intent together.

### Acquisition and runtime (FR-006–011)

Fetch through one bounded HTTPS client. Match normalized exact origin and permitted path, reject userinfo, ambiguous encodings and disallowed ports. Resolve and validate addresses at dial time, restrict internal destinations to explicitly configured networks, deny metadata and loopback, preserve TLS hostname verification and repeat policy on every redirect without forwarding credentials. Partition cache by account, publisher, origin and digest. Revalidate the full origin chain, policy and bytes on hits.

Bound compressed and expanded sizes, file count and duration. Extract under a fresh confined root using regular files only. Reject traversal, links, duplicate normalized names and unexpected entries. Verify signed manifest before asset retrieval. Require exact inventory excluding only signature metadata, matching hashes and plugin identity. Check full trusted fingerprint, purpose, status and exact configured external root including subpath for private builds. Repeat at activation, startup, reload and process restart before registration or execution. Keep staged content inaccessible to ordinary discovery and asset serving. Refuse local ID collisions. An explicit publisher switch requires authorized confirmation and fresh installation.

### Connection and rollout (FR-012–016)

Use an authenticated account service and stack-bound workers as described in [interfaces](contracts/hub.md). Validate destination against target outbound policy and reviewed auth schema before decrypting. Restrict credentials to that destination, including redirects. Serialize changes per stack and plugin. Fence stale workers with the current policy revision and lease. During cutover gate traffic to the affected plugin and connection, journal prior encrypted state and registry location, switch generation and use AddDataSource or UpdateDataSource with ownership and version checks. Clear obsolete managed secret fields. Verify initialized registry ID/version and connection health before publishing success. Restore prior valid state on error or interrupted commit before reopening access. Recheck trust on recovery. If restoration fails, block access and expose recovery status.

Use the [state transitions](data-model.md) for pin races and retries. Reconcile every participating replica before marking a stack complete. Flag running revoked builds immediately and prevent future loads without killing existing processes.

### Reporting and delivery (FR-017–018)

Provide local dashboards from account-scoped aggregate endpoints. Track eligible accounts publishing private builds within 90 days of Enterprise GA (≥50%), approval counts, install outcomes, pins over installations, major gaps and pre-adoption versus day-90 unsigned-policy prevalence in the same cohort (expect decline). Measure elapsed waits to last enrolled success and individual unpinned adoption from eligible approval. Retain unfinished observations as right-censored and report unreached percentiles explicitly. Keep deployment-wide aggregates restricted to authorized operators.

Publish enablement, role matrix, signing and key migration, offline setup, review, enrollment, pins, rollback and retry guidance. Validate partner preview with [quickstart](quickstart.md), require security review and acceptance gates before Enterprise GA, then stage Cloud cohorts. Halt new work via toggle on regression and retain journals, audit and trust records for recovery.
