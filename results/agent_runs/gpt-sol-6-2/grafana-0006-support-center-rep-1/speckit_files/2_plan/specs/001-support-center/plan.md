# Implementation Plan — Support Center

**Feature** — `001-support-center` | **Date** — 2026-12-09 | **Spec** — [Support Center](spec.md)

## Summary

Extend Grafana's support bundle service with organization-scoped collection, authenticated inspection, anonymous sharing, and signed diagnostic recipes. Keep the existing instance routes and permissions compatible. Use Grafana's shared SQL database for bundle metadata, archive bytes, share verifiers, publisher trust and durable recipe scheduling. Apply scope and disclosure checks in the service before collection, storage and delivery.

## Technical Context

| Area | Choice |
|---|---|
| Language and toolchain | Go 1.27.4, TypeScript 6, React 19, Node 26.13.0 and pnpm 12.21.0 as pinned in the checkout |
| Dependencies | Existing Grafana routing, access control, sqlstore migrations, plugin health APIs, structured logs, usage reporting, Prometheus, age encryption, Grafana UI and Emotion. Use Go Ed25519 with a tested RFC 8785 canonicalizer. |
| Storage | SQLite on single-node installations. Existing shared MySQL or PostgreSQL for HA. Shared SQL owns publication, share validity and scheduling. |
| Testing | Go unit tests with injected clocks or synctest where applicable, SQL integration tests across supported engines, Jest and React Testing Library, Playwright for browser journeys |
| Target and project type | Grafana browser UI and Go server for self-managed and Cloud deployments |
| Performance goals | Finish the representative five-data-source and two-endpoint run within 60 seconds. Apply stop and expiry across replicas within one minute. |
| Constraints | Enforce tenant scope throughout collection and delivery. Keep legacy routes and age archive downloads. Use bounded collection and shared storage with no new external service. |
| Scope | Three independently verifiable increments covering collection, sharing and recipes. Follow release gates in FR-019. |

## Constitution Check

**Before research** — The constitution is an unfilled template. Apply the repository's AGENTS.md gates for focused changes, existing conventions, security, tests and incremental frontend/backend review.

**After design** — Pass. The design extends the existing service and UI, uses Grafana's supported SQL backends, and places authorization and sanitization at the owning service boundary. SQL invariants have integration coverage planned for SQLite, MySQL and PostgreSQL. Metrics use bounded labels. Wire and feature flag generation are explicit. Frontend and backend changes can land separately behind the toggle.

## Project Structure

```text
specs/001-support-center/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   └── support-center.md
└── quickstart.md

pkg/services/supportbundles/       service contracts, registry, collection, persistence and handlers
pkg/services/sqlstore/migrations/ shared SQL schema
pkg/services/featuremgmt/         rollout toggle and generated artifacts
pkg/api/frontendsettings/        capability settings for navigation and routes
pkg/api/dtos/                    frontend settings DTO
pkg/infra/log/                   scoped logging controls and bounded capture
pkg/server/                      dependency injection
conf/defaults.ini                support_bundles settings
public/app/features/support-bundles/  pages, API client, archive viewer and recipes
public/app/routes/               route registration and navigation integration
e2e-playwright/                   browser coverage
```

## Implementation sequence

1. **Collection and compatibility (FR-001–009, FR-016–017).** Extend the registry with scope, defaults and mandatory collectors. Add relational persistence, scoped authorization and an adapter for legacy KV bundles. Keep existing entry points. Build bounded collection with per-target outcomes, typed disclosure rules, captured logs and connectivity artifacts. Publish complete archives atomically. Add org and server navigation, bundle list and inspection. Check collector scope on admission and again at execution, and use org-filtered reads for every org artifact.
2. **Share lifecycle (FR-010–011).** Add transactional create, revoke and retention handling. Authorize anonymous page data, individual files and archives through a fresh SQL check. Count successful archive responses at authorization and dispatch, with no promise of client receipt. Add link management and signed-out viewer using the same sanitized artifact metadata.
3. **Recipes (FR-012–015).** Implement scoped publisher management, strict recipe verification, preview and atomic apply. Reuse the collection authorization path for delayed steps. Coordinate jobs across replicas with fenced claims and unique logical results. Reconcile logging overrides separately on each replica and expose run status, countdowns and Stop now.
4. **Operational acceptance (FR-018–019, SC-001–005).** Register bounded scope duration metrics and shared download counter once through Grafana's registerer. Extend usage reporting with scope, collector and publisher-type dimensions. Emit sanitized structured events with bundle UID, applicable org, actor and optional label. Add `supportCenter` to feature management and regenerate with `make gen-feature-toggles`. Ship off in 13.4 nightly, enable by default for 13.5 preview including Cloud, and remove the toggle for 13.6 GA. Regenerate Wire if providers change. Measure first-attempt success and ticket outcomes during preview using the cohorts in the spec.

## Complexity Tracking

No gate exceptions. Shared SQL coordination is required for concurrent link limits, immediate cross-replica revocation and single logical scheduled results.
