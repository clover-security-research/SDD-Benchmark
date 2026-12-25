# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

## Summary

Extend the existing support bundle service (`pkg/services/supportbundles`) so org admins can create org-scoped bundles, inspect them in a browser viewer, share them through expiring unauthenticated links, and apply signed diagnostic recipes that temporarily raise log levels. Approach: keep the existing bundle KV store and `/api/support-bundles` routes (backwards compatible, additive fields); add org/scope fields and collector scope; add SQL tables (migrations) for share links, trusted publishers, recipe runs and log-level overrides so any replica can serve any request; add a connectivity collector with an SSRF-guarded recording HTTP client producing HAR; add an in-memory log ring buffer and a runtime logger-level override facility in `pkg/infra/log`; add new frontend pages under `public/app/features/support-bundles` (org page, viewer, recipes, publishers, public share page). Everything is behind the `supportCenter` feature toggle.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`), TypeScript/React (Node per `.nvmrc`)

**Primary Dependencies**: Existing Grafana packages: `accesscontrol`, `kvstore`, `sqlstore` + migrations, `httpclient` provider, `datasources` + plugin `CheckHealth`, `usagestats`, `infra/log`, `prometheus` metrics, `setting`, RTK Query, `@grafana/ui`; Go stdlib `crypto/ed25519`, `crypto/sha256`, `archive/tar`. No new external dependency.

**Storage**: Bundles stay in the existing namespaced KV store (JSON adds `orgId`, `scope`, `recipeRunUid`, `replica`). New SQL tables (SQLite/MySQL/Postgres via `sqlstore/migrations`): `support_share_link`, `support_trusted_publisher`, `support_recipe_run`, `support_log_override`. See [data-model.md](./data-model.md).

**Testing**: `go test` (unit; `TestIntegration*` for DB-backed stores per repo conventions; `testing/synctest` for expiry/countdown logic); Jest + React Testing Library per `frontend-testing-strategy`; Playwright E2E for create → share → revoke.

**Target Platform**: Grafana server (Linux, single-node SQLite and multi-replica HA) and browser.

**Project Type**: Web application (Go backend + React frontend in one monorepo). Backend and frontend ship as separate PRs per AGENTS.md.

**Performance Goals**: Default bundle with ≤20 data sources completes < 60 s (SC-001); recipe log level active on all replicas ≤ 10 s (SC-007); share page file open < 30 s.

**Constraints**: 15 s per endpoint, 10 redirects, 64 KB body cap, ≤10 endpoints, ≤3 active links per bundle, link TTL 7 d fixed from creation, token = 32 random bytes with only SHA-256 stored, no new external dependency, backwards-compatible API.

**Scale/Scope**: Tens of bundles per org; bundle tars held in KV (existing behavior); 8 new entities; ~12 new HTTP routes; ~6 new frontend routes.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there are no project-specific gates to violate. In its place the plan is checked against the repository's `AGENTS.md`:

| Rule (AGENTS.md) | Status |
|---|---|
| Follow existing patterns (Wire DI, services in `pkg/services/<domain>`, logic out of handlers) | Pass — extends `supportbundlesimpl`; new sub-packages are plain structs wired in `ProvideService`. |
| Tests for new functionality; `synctest` over sleeps | Pass — planned in quickstart/tasks. |
| Separate frontend and backend PRs | Pass — see Delivery Slices. |
| Security (XSS, SSRF, injection) | Pass — HAR bodies as text only, outbound guard, hashed tokens, parameterized SQL. |
| Metrics conventions (`contribute/backend/instrumentation.md`) | Pass — new metrics registered once via `prometheus.Registerer`, labels bounded (`scope`, `publisher_type`). |
| Feature toggle via `featuremgmt` + `make gen-feature-toggles` | Pass — `supportCenter` added to `registry.go`. |
| Backend integration test classification | Pass — DB-matrix tests named `TestIntegration*`. |
| Unified-storage compatibility | N/A — not touched. |

**Post-design re-check**: Pass. Two items flagged as risks (not violations) in research.md: R3 (capturing plugin-side HTTP exchanges) and R6 (restart semantics of overrides).

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── http-api.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/infra/log/
├── ringbuffer.go            # bounded in-memory recent-lines buffer (log excerpt)
└── override.go              # runtime per-logger level override + restore

pkg/services/featuremgmt/registry.go      # supportCenter toggle (then make gen-feature-toggles)
pkg/setting / conf/defaults.ini           # [support_bundles] new keys; conf/sample.ini docs

pkg/services/supportbundles/
├── interface.go                          # Bundle +OrgID/Scope/RecipeRunUID/Replica; Collector +Scope/Always
├── bundleregistry/service.go             # scope-aware collector listing
└── supportbundlesimpl/
    ├── models.go                         # new actions (share, publishers), roles, org grants
    ├── api.go                            # org-aware list/create/get/delete; viewer file routes
    ├── store.go                          # org/scope filtering over KV; legacy => instance scope
    ├── collectors.go                     # basic (org-safe variant), log excerpt collector
    ├── connectivity/                     # collector, guarded recording client, HAR writer, summary
    ├── redact/                           # shared credential/secret masking
    ├── share/                            # link service, SQL store, public API, rate limit
    ├── recipes/                          # parse, canonicalize, verify (ed25519), runner, publishers store
    └── migrations in pkg/services/sqlstore/migrations/supportcenter_mig.go

public/app/features/support-bundles/
├── SupportBundles.tsx, SupportBundlesCreate.tsx   # extended (org + server admin variants)
├── viewer/                                        # file tree, text, HAR, summary table, copy-as-cURL
├── share/                                         # share dialog, links table, public page
├── recipes/                                       # paste/upload, plain-language steps, status card
├── publishers/                                    # trusted publishers
└── api/                                           # RTK Query endpoints
public/app/routes/routes.tsx                       # /support, /support/shared/:token, admin routes
public/app/core/navigation / nav tree              # Administration → Support; Server admin → Support
```

**Structure Decision**: Single monorepo web application; extend the existing `supportbundles` service rather than creating a new service, so existing routes, permissions, KV data and tests keep working. New concerns live in sub-packages for independent testing.

## Delivery Slices

1. **Backend A** — toggle, config, org/scope model, role changes, org-aware API, redaction, log ring buffer, basic/log collectors (US1 backend, US6).
2. **Backend B** — connectivity collector + outbound guard + HAR (US1/US2 data).
3. **Backend C** — share links, public API, retention, rate limit (US3).
4. **Backend D** — publishers, recipes, log-level overrides (US4, US5).
5. **Frontend** — org page, viewer, share, recipes, publishers (US1–US5 UI); separate PR(s).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New SQL tables beside the KV bundle store | Share-link lookup by token hash, counters, and cross-replica overrides need indexed, atomic updates | KV JSON blobs cannot do atomic counters or hash lookup across replicas (FR-040) |
| Logging package change (`pkg/infra/log`) | Runtime logger-level override and recent-lines buffer do not exist | Re-reading config (`log.Reload`) cannot do timed per-logger overrides |
