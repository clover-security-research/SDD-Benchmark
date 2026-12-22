# Implementation Plan — Private Plugin Catalog & In-App Provisioning

**Branch** `001-private-plugin-hub` · **Date** 2026-11-29 · [Feature specification](spec.md)

## Summary

Extend Grafana's Plugins administration with an account-private catalog beside Marketplace results. A Go service owns submission, review, trust policy and deployment intent. Stack workers stage and verify releases before handing them to the existing plugin runtime and applying optional data-source defaults. Enterprise and Cloud supply account identity, stack routing and eligibility through product integrations.

## Technical Context

| Area | Approach |
|---|---|
| Language and tooling | Go 1.27.4 as pinned in `go.mod`. TypeScript, React, Node 26.13.0 and pnpm 12.21.0 as pinned by the checkout. |
| Primary dependencies | Grafana access control, SQL store, plugin installer and loader, Marketplace client, secrets service, data-source service, usage reporting, Wire, Redux Toolkit Query and Grafana UI. |
| Storage | Account-owned SQL records for policy, review, deployments and durable operations. Registered stores hold artifact bytes. Stack-local plugin storage holds staged and active files. Existing secrets service protects credentials. |
| Testing | Go policy and state-transition tests, SQL integration and recovery tests, React Testing Library, Playwright for browser and stack workflows. |
| Platform and project type | Grafana web application and Go server, including eligible Enterprise self-hosted and Cloud deployments. Offline operation is supported with local distribution and imported trust. |
| Performance and scale | Account-wide fan-out with finite per-account active installs and durable overflow. Median completed fleet rollout under 10 minutes and p90 update lag under 48 hours. Report rollout incompleteness alongside latency. |
| Constraints | Server-side account and stack authorization, verified artifact activation, write-only configuration, air-gap enforcement and independent legacy local-plugin behavior. |

## Constitution Check

**Before research** — The constitution contains template placeholders and has no ratified gates. Apply repository guidance for focused changes, existing service boundaries, Wire and feature-toggle generation, and testing new behavior.

**After design** — Pass against applicable repository guidance. The design uses thin API handlers and existing Grafana runtime and persistence primitives. Backend and frontend changes can be reviewed in separate PRs with the API contract established first. Product-provider integration tests and the pre-GA security review remain release gates.

## Project Structure

Design artifacts live alongside the specification in `specs/001-private-plugin-hub/`.

| Location | Planned responsibility |
|---|---|
| `pkg/services/pluginhub/` | Account domain, storage, review, desired state, reconciliation and audit integration |
| `pkg/api/`, `pkg/server/`, `pkg/services/featuremgmt/` | API adapters, dependency wiring and feature registration |
| `pkg/services/sqlstore/migrations/` | Hub persistence schema |
| `pkg/services/pluginsintegration/`, `pkg/plugins/` | Marketplace, staging, verification, activation and reload integration |
| `pkg/services/secrets/`, `pkg/services/datasources/` | Existing credential and data-source services |
| `public/app/features/plugins/admin/` | Unified catalog, review, trust settings, preview and rollout UI |
| `e2e-playwright/` | Browser acceptance with eligible fixture deployments |

## Delivery Design

1. Establish product adapters, account/stack authorization, persistence and feature gating. Return unavailable from Hub routes and disable Hub work when eligibility is absent. Keep admission for existing local plugins on its current path. Cover FR-001, FR-005 and FR-013.
2. Implement immutable submission and review, registered sources and distinct public/account trust policies. Attach approval to the verified artifact digest and template revision. Federate readable public listings through Marketplace. Cover FR-002 to FR-004 and FR-007 to FR-009.
3. Add durable stack operations and activation through the existing runtime. Verify staged content, validate template access, and compensate failed installation steps using durable operation state. Cover FR-006, FR-010 and FR-012.
4. Add pin and update reconciliation, fleet status and audit, and eligible usage reporting. Establish baseline telemetry for adoption and unsigned loading, and product dashboards for rollout latency, incomplete rollouts and update lag. Cover FR-011 to FR-014.
5. Validate the partner preview workflow and first-attempt provisioning rate, complete security review and GA documentation and enablement, then proceed through Enterprise GA and subsequent Cloud rollout. Treat dates and release versions from the specification as product targets.

## Complexity Tracking

No constitution exceptions apply.
