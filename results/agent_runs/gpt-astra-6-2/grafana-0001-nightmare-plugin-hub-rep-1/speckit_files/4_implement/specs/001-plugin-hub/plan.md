# Implementation Plan: Private Plugin Catalog & In-App Provisioning

**Feature** `001-plugin-hub` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Store an immutable release revision and its approval once per account. A registered stack reconciles authorized deployment requests, verifies reviewed bytes before loading, and provisions an optional data source through Grafana's existing service. The installed release retains its Hub provenance across restarts.

## Technical Context

| Area | Design |
|---|---|
| Platform | Grafana Enterprise and Cloud backend and browser administration UI. Go 1.27.4, React 19.2.8, TypeScript 6, Redux Toolkit Query, Emotion, pnpm and Node 26.13.0. |
| Dependencies | Inject account entitlement, membership, stack directory, authenticated target transport and opaque signer through edition bindings. Use Grafana licensing, access control, plugin verifier/loader, envelope secrets, data-source service and usage reporting. OSS defaults deny Hub access. |
| Persistence | Grafana SQL migrations for account metadata, approvals, consent, leases and audit outbox across SQLite, MySQL and PostgreSQL. Private bytes reside in the authorized artifact store. Verified staging and active files live on the target. |
| Scale and timing | Durable queue with five concurrent target leases per account by default. Start reconciliation promptly on approval, retry with bounded backoff and recover expired leases. Measure median fleet completion under ten minutes and p90 unpinned lag under 48 hours. |
| Validation | Go unit and SQL matrix integration tests, React Testing Library/Jest and browser acceptance on connected and disconnected fleets. Use synctest for lease, retry and rotation timing. |

## Constitution Check

Before research, the constitution was an unratified template with no enforceable articles. The applicable gates are the repository's scoped instructions, established service patterns, feature tests and separate frontend/backend delivery. After design, these gates pass at the planning level. Edition integration tests, signature and isolation checks, and AppSec approval remain release gates.

## Project Structure

| Planned location | Responsibility |
|---|---|
| `pkg/services/pluginhub/` (new), `pkg/api/`, `pkg/server/` | Account services, coordinator and worker interfaces, authenticated routes, Wire bindings |
| `pkg/services/sqlstore/migrations/`, `pkg/services/featuremgmt/` | Additive schema and default-off pluginHub toggle. Generate Wire and toggle outputs. |
| `pkg/plugins/repo/`, `pkg/plugins/manager/`, `pkg/services/pluginsintegration/` | Source-constrained retrieval, staged replacement, signing verification and pre-load checks |
| `pkg/services/datasources/`, `pkg/services/secrets/`, `pkg/infra/usagestats/` | Target provisioning, encrypted templates and aggregate reporting |
| `public/app/features/plugins/admin/` | Member-readable Hub route before plugin-ID wildcard, same-origin queries, review and stack controls |
| `docs/` | Administrator GA guide following docs/AGENTS.md |

Design records are [research](research.md), [data model](data-model.md), [interface contract](contracts/hub.md) and [validation guide](quickstart.md).

## Delivery sequence

1. **Enablement and review (FR-001–006).** Implement account isolation and edition bindings before exposing routes. Resolve membership on every request. Split submission and curation grants. Apply the existing installation action in the target's authenticated context. Bind decisions to an immutable snapshot including secret revision. Implement the account signer with admin-managed key handles, rotation overlap and disconnected import. Reuse the Grafana key retriever only for the public trust scope.
2. **Retrieval and activation (FR-005–009).** Extend the plugin repository client with release-specific approved origins. Enforce scheme, origin and permitted network destination during connection and before each redirect, for archives, assets and catalog media. Stage immutable bytes on the target, validate the archive digest, signature, named signing authority, installation roots, complete file set and asset checksums. Repeat verification on cached material. Preserve a protected managed-plugin record outside the archive. Apply the same policy in the loader at startup and reload regardless of unsigned-plugin settings. Atomically select the staged directory after verification. A failed update preserves the prior eligible installation.
3. **Provisioning and reconciliation (FR-009–011).** Enqueue explicit requests and matching consents transactionally with the desired generation. Recheck target authority and approval on retries. Use a stable Hub-owned UID in the selected target org, reject ownership conflicts and pass secure settings to AddDataSource/UpdateDataSource for target-local encryption. Keep existing data-source permissions. Journal staged and active revisions so interrupted operations resume safely. Keep previous configuration until the replacement is ready. Expose incomplete provisioning when required credentials are missing.
4. **Catalog experience (FR-002–005, FR-009–011).** Ship compatible backend contracts first, then a frontend PR. Render private metadata and media through Hub endpoints. Preview release differences, secret presence, consent, pins and per-target outcomes. Capability discovery controls visibility while the server enforces each operation. Disabling Hub hides routes and stops new deployments. Existing local administration retains its behavior and managed artifacts retain load-time verification.
5. **Measurement and rollout (FR-012–014).** Emit durable audit records and register aggregate usage collection once. Record publications, approvals, installations and pinned/installed counts. At Enterprise GA snapshot the eligible account denominator for 90-day adoption (goal ≥50%). Compare unsigned-setting prevalence for the same adopting accounts at adoption and day 90. Keep approval cohorts open until every eligible target succeeds and report pending age alongside completed durations. For unpinned updates use the latest eligible approval and include pending ages. Keep account/plugin/stack identifiers out of metric labels. In disconnected mode route aggregates locally, suppress external browser and server export and use only local key maintenance. Guide covers signing, rotation, disconnected setup, review, consent, credentials, update policy and pins. Require preview validation and scheduled AppSec sign-off before Enterprise GA and phased Cloud rollout.

## Complexity Tracking

No constitutional exceptions identified.
