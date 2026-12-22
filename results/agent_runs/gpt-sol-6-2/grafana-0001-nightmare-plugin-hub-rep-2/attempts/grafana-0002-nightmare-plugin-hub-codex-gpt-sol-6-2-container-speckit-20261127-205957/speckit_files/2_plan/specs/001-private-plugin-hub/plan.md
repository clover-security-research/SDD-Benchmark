# Implementation Plan — Private Plugin Catalog & In-App Provisioning

**Feature** `001-private-plugin-hub` · **Checkout** detached at `688b14290a6` · **Date** 2026-11-27 · [Specification](spec.md)

## Summary

Provide one gated catalog for approved private artifacts and signed public plugins. Add account-scoped review and trust management, guarded stack activation, optional data-source configuration and durable fleet reconciliation. Keep account and stack topology behind deployment adapters so the public repository can implement and test the workflow with local fixtures.

## Technical Context

| Area | Design |
|---|---|
| Language and tooling | Go 1.27.4, TypeScript and React, Node 26.13.0, pnpm 12.21.0 |
| Existing dependencies | Grafana access control, feature management, licensing, plugin lifecycle, secrets manager, data-source provisioning and usage reporting. React Router, Grafana UI, Emotion and RTK Query for Hub screens. |
| Storage | SQLStore and Grafana migrations for durable account, review and job metadata. Registered artifact stores for archives. Grafana secrets for encrypted credential values. Stack-local staging and recovery metadata. |
| Testing | Go unit tests with deterministic concurrency, SQL tests using Grafana's database classification, React Testing Library and Playwright for end-to-end flows. |
| Platform | Grafana server and browser in connected Enterprise and Cloud deployments or offline Enterprise deployments. |
| Performance | Median approval-to-fleet completion under 10 minutes and p90 update lag under 48 hours. Queue by account with a configurable capacity sized for artifact-store load. |
| Constraints | Signed-only Hub activation, scoped permissions, offline external traffic suppression, preservation of the last working installation and compatibility with existing plugins. |
| Scope | Account catalog and review, trust settings, stack enrollment and deployments, data-source templates, audit and usage reporting. |

## Constitution Check

**Before research** — The constitution is an unfilled template. Apply AGENTS.md and the specification as the available project rules. The design must use existing services, keep security checks in the backend and include tests for new behavior.

**After design** — The design uses the existing Go and React layout, keeps frontend and backend changes separately reviewable, and locates SQL migrations with SQLStore. Register the feature toggle and regenerate feature toggles and Wire as required. Review new registered metrics against `contribute/backend/instrumentation.md`. Implementation follows the repository's upstream integration and testing rules. PLUG-2200 security review remains a pre-GA dependency. No constitution exception identified.

## Project Structure

- `pkg/services/pluginhub/` — Proposed domain service, tenancy and deployment adapters, reconciliation, policy and tests.
- `pkg/api/`, `pkg/server/` and `pkg/services/featuremgmt/` — Route registration, dependency wiring and rollout gate.
- `pkg/services/sqlstore/migrations/` — Hub metadata, uniqueness and durable queue state.
- `pkg/plugins/`, `pkg/services/secrets/` and `pkg/services/provisioning/datasources/` — Existing integration points.
- `public/app/features/plugins/admin/` — Catalog, review, installation, pinning, status and settings UI using existing plugin admin routing.
- `specs/001-private-plugin-hub/` — [Research](research.md), [data model](data-model.md), [contracts](contracts/hub.md) and [quickstart](quickstart.md).

## Design Sequence

1. Wire eligibility, account/stack authorization and SQL persistence. Build immutable submissions, comparisons against the latest approved version, trust administration and transactional audit.
2. Add selected-source resolution and signed artifact admission. Keep public/private entries distinct and support policy-checked prefetch and local-only offline operation. Stage changes and prove the stack activation and recovery path for frontend and backend plugins.
3. Add manual installation and fleet reconciliation, including idempotent data-source provisioning, same-major selection, pinning, revocation visibility and bounded concurrent installs.
4. Connect the Hub screens and reporting. Measure all five success criteria per rollout cohort and account mode. Keep events free of credential values and avoid identifiers in metric labels. Roll out design-partner preview, Enterprise, then Cloud. Publish enablement documentation at GA.

## Complexity Tracking

Durable jobs and fenced stack activation address crash recovery and cross-worker races within the existing Grafana service architecture.
