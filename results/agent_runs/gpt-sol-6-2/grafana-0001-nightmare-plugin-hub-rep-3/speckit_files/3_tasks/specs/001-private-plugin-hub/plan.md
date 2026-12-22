# Implementation Plan — Private Plugin Hub

**Feature identifier** `001-private-plugin-hub` · **Date** 2026-11-27 · [Feature specification](spec.md)

The checkout is detached at `688b14290a6`. Spec Kit resolved the feature from its configured directory.

## Summary

Add an entitlement-gated account catalog for publishing and reviewing private plugins alongside public listings. Install the selected signed version through Grafana's existing runtime using verified staging and recoverable activation. Coordinate opt-in deployments and same-major updates through a durable account queue. Keep trust, sources, templates, pins and audit attribution scoped to the appropriate account or stack.

## Technical Context

| Area | Choice |
|---|---|
| Languages | Go 1.27.4, TypeScript 6, React 19, Node 26.13.0 and pnpm 12.21.0 from checkout pins |
| Dependencies | Grafana HTTP routing, access control, feature management, Wire, plugin SDK/runtime, Grafana Secrets Manager, data-source service, RTK Query and Grafana UI |
| Storage | Grafana SQL-backed metadata and queue with SQLite, PostgreSQL and MySQL compatibility. Artifact bytes live in registered stores and stack staging. Secret values live in protected storage |
| Testing | Go unit and integration tests, React Testing Library/Jest, Playwright gated journey, isolated fixture deployment |
| Platform | Licensed Grafana Enterprise and entitled Grafana Cloud with product-supplied account, signer and stack adapters |
| Project type | Grafana web application and backend service |
| Performance | Median complete opt-in rollout under 10 minutes and p90 eligible update under 48 hours. Count incomplete rollouts explicitly |
| Constraints | Signed-only activation, independent authorization, per-account durable concurrency cap defaulting to five, isolated egress and reporting controls |
| Scope | Account catalog, signing trust, sources, fleet and templates. Existing instance-local behavior, public distribution and runtime are preserved |

## Constitution Check

**Before research.** The Spec Kit constitution is an unfilled template. Repository AGENTS.md provides the applicable gates, including existing patterns, focused changes, separate frontend/backend PRs, tests for new functionality and defensive input handling.

**After design.** The proposed service uses existing Grafana integration points and isolates Hub admission policy from legacy installation. Plan separate backend and frontend PRs behind the shared entitlement gate. Verify tests for policy, rollback, concurrency, legacy compatibility and UI journeys. Review reporting instrumentation against `contribute/backend/instrumentation.md`, use the documentation guidance for implementation-phase product docs, and require the scheduled security review before GA. No constitution exceptions identified.

## Project Structure

| Location | Planned responsibility |
|---|---|
| `pkg/services/pluginhub/` | New account domain service, persistence interfaces, rollout coordinator and product adapter contracts |
| `pkg/api/` | Thin authenticated Hub handlers and API registration |
| `pkg/server/`, `pkg/services/featuremgmt/` | Service wiring, generated toggle and default-disabled registration |
| `pkg/services/sqlstore/migrations/` | Version, policy, deployment and audit schema |
| `pkg/plugins/`, `pkg/services/pluginsintegration/` | Source-aware delivery, strict signature verification and managed runtime activation |
| `pkg/services/datasources/service/`, `pkg/infra/usagestats/` | Protected provisioning and connected aggregate reporting through existing interfaces |
| `public/app/features/plugins/` | Catalog, review, settings and stack status with existing routes and frontend conventions |
| `docs/` | Preview enablement, operator guidance and GA documentation |

## Design sequence

1. Add entitlement and account/stack authorization boundaries, storage, secret references and separate Hub routes. Exercise denied requests and legacy behavior before exposing UI.
2. Resolve approved source, verify signed manifest and immutable digest at submission, and save the sanitized review snapshot. Review uses the latest earlier approved SemVer snapshot for its comparison. Approval persists approver, audit and rollout intent atomically.
3. Implement bounded fan-out and reconciliation. Snapshot eligible opted-in targets for approval reporting and reconcile ongoing eligibility separately. Serialize work by stack and runtime plugin ID. Manual operations, pins, approval and update jobs share policy and fencing.
4. Stage and verify at the target. Bind activation to current eligibility and operation generation, then promote verified files, load runtime capabilities and apply the protected template. Journal changes and recover or roll back files, registration and configuration before reporting terminal status. A preserved running version can be reported ineligible for future deployment following revocation or trust loss.
5. Integrate catalog, review and admin/stack controls. Deliver connected reporting, offline acceptance and operator documentation before Enterprise GA. Use private preview evidence to assess usability and deployment metrics before Enterprise GA and Cloud rollout.

## Design artifacts

- [Research](research.md)
- [Data model](data-model.md)
- [API and UI contracts](contracts/hub.md)
- [Validation quickstart](quickstart.md)
