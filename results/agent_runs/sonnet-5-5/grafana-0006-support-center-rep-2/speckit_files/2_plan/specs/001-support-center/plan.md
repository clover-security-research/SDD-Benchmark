# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

## Summary

Extend the existing support-bundle service (`pkg/services/supportbundles`) so org admins can build org-scoped bundles, run a connectivity check, share bundles through unauthenticated expiring links, and apply signed diagnostic recipes that temporarily raise log levels. The approach is additive and sits behind the `supportCenter` toggle:

- **Bundle model**: Bundles move from the KV-store-only record to a SQL-backed record with `org_id` and `scope`. Legacy KV bundles are read as instance-wide. The `POST/GET/DELETE /api/support-bundles` paths and payloads are unchanged. Responses gain `orgId` and `scope`.
- **Collectors**: Each collector declares a scope (org or instance) and a context-carried org ID. Org-scoped collectors only read data for that org.
- **Connectivity**: A new collector runs each data source's health check with the existing `harcapture` buffer, then applies mandatory redaction, which `harcapture` does not do today. Extra endpoints are fetched with a hardened HTTP client (SSRF guard, per-hop re-check, 10 redirects, 15 s, 64 KB body).
- **Server log excerpt**: An in-memory ring buffer is added as a handler in `pkg/infra/log`. The always-included collector reads it, filters by org and redacts.
- **Share links**: New SQL table storing a SHA-256 hash of a 256-bit token. A separate unauthenticated, rate-limited, read-only route group serves the file list, a file and the archive at `/support/shared/<token>`. Responses are identical for every failure mode.
- **Recipes**: An Ed25519-signed JSON document is verified against built-in, config-defined and org-added trusted publishers. Steps are log-level, endpoint, collector and bundle. Runs and log overrides are persisted in SQL. Every replica polls the override table and applies or reverts levels through a new dynamic-level API on the log manager, so no external dependency is added (FR-039).
- **Frontend**: Existing `support-bundles` feature gains an org-scoped page (Administration → Support), a file viewer, a share dialog, a public share page, a Recipes tab and a Trusted publishers tab. The server admin page is renamed.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`); TypeScript 5.x / React 18 (frontend)

**Primary Dependencies**: Existing Grafana packages: `pkg/infra/log`, `pkg/infra/httpclient/harcapture`, `pkg/services/accesscontrol`, `pkg/api/routing`, `pkg/services/sqlstore/migrator`, `pkg/services/pluginsintegration` (health check), `pkg/services/datasources`, `pkg/infra/usagestats`, Prometheus client. Go stdlib `crypto/ed25519` and `crypto/sha256`. Frontend uses `@grafana/ui`, RTK Query and Emotion. No new third-party dependencies.

**Storage**: Grafana SQL database (SQLite, MySQL, Postgres) via `sqlstore` and migrations for the new tables. Bundle archive bytes stay in the existing KV-store namespace (`supportbundle`), which is the compatibility path for old links and old bundles. Metadata moves to SQL (see data-model.md).

**Testing**: `go test` (unit plus `TestIntegration*` for SQL store and multi-org isolation); Jest and React Testing Library for the frontend; one Playwright flow for the share page. Prefer `testing/synctest` over sleeps.

**Target Platform**: Grafana server, single node and multi-replica (HA); browser frontend.

**Project Type**: Web application (Go backend plus React frontend in a monorepo).

**Performance Goals**: Default org bundle with 20 data sources under 60 s (SC-001). Recipe level change on the serving replica under 10 s, on all replicas under 60 s (SC-005). Link revocation effective under 60 s (SC-004). In practice it is immediate, since every request checks SQL.

**Constraints**: Bundle creation timeout stays 20 min, with a bounded connectivity phase (per data source 30 s, 10 in parallel). Response bodies capped at 64 KB. Log buffer default 2,000 lines, memory only. No new external dependencies. Backward compatible API with `supportCenter` off.

**Scale/Scope**: About 8 new HTTP routes, 4 new tables, 3 new collectors, about 6 frontend pages. Bundles are small tar.gz files held in KV, as today.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified project principles to gate against. The repository's `AGENTS.md` is treated as the operative rule set:

| Rule (AGENTS.md) | Status |
|---|---|
| Follow surrounding patterns (Wire DI, services in `pkg/services/<domain>`, handlers thin) | PASS: extends `supportbundlesimpl`, new sub-packages in the same tree |
| Tests for new functionality (synctest, RTL) | PASS: see Testing |
| Focused changes; separate frontend and backend PRs | PASS: delivery split in research.md R16 |
| Security (XSS, injection, SSRF) | PASS: R4, R6, R9 and the viewer render text only |
| Metrics follow `contribute/backend/instrumentation.md` | PASS: R14; no per-bundle or per-token labels |
| Feature toggles via `make gen-feature-toggles` | PASS: `supportCenter` added to `registry.go` |
| Migrations tested on all databases | PASS: integration tests via the SQL matrix |
| Unified storage compatibility | N/A: not touched |

**Gate result**: PASS, with no unjustified violations. Re-checked after Phase 1 design: still PASS. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── bundles-api.md
│   ├── share-api.md
│   ├── recipes-api.md
│   └── recipe-format.md
├── checklists/requirements.md
└── tasks.md              # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/infra/log/
├── ringbuffer.go             # in-memory recent-lines handler (new)
└── levels.go                 # SetLoggerLevelOverride / ClearOverride on logManager (new)

pkg/services/supportbundles/
├── interface.go              # Bundle gains OrgID, Scope; Collector gains Scope, AlwaysIncluded
├── bundleregistry/           # scope-aware Collectors(scope)
├── supportbundlesimpl/
│   ├── api.go, models.go     # org-scoped authz, new actions and roles
│   ├── service.go            # org-bundles setting, retention extension, startup stuck-job sweep
│   ├── store.go              # kvstore archive + SQL metadata (sqlstore.go new)
│   ├── collectors.go         # scope tags; logExcerptCollector (new)
│   ├── connectivity/         # datasource health + HAR, endpoint checker, summary, redaction
│   ├── redact/               # shared secret masking (settings, headers, URL, body, log lines)
│   ├── sharing/              # token, store, public handlers, rate limiter
│   └── recipes/              # format, verify, publishers, runner, overrides, store
├── supportbundlestest/fake.go
pkg/services/sqlstore/migrations/supportcenter/   # 4 tables (new)
pkg/services/featuremgmt/registry.go              # supportCenter toggle (+ generated files)
pkg/services/navtree/navtreeimpl/navtree.go       # Administration → Support, Server admin → Support
pkg/setting/ + conf/defaults.ini + conf/sample.ini  # new [support_bundles] keys
pkg/api/api.go / pkg/server/wire_core.go          # route registration, wire

public/app/features/support-bundles/
├── SupportBundles.tsx, SupportBundlesCreate.tsx  # scope-aware, shared list component
├── viewer/                    # text, request list + detail, summary table, Copy as cURL
├── share/                     # ShareDialog, SharedBundlePage (public, no nav)
├── recipes/                   # RecipesPage, RecipeSteps, RecipeStatusCard
├── publishers/                # TrustedPublishersPage
└── api/                       # RTK Query endpoints
public/app/routes/routes.tsx   # new routes incl. /support/shared/:token (public, chromeless)
```

**Structure Decision**: Web application inside the existing monorepo. All backend code stays under `pkg/services/supportbundles` as sub-packages, so the registry, the role declaration and the KV store are reused. Frontend code extends `public/app/features/support-bundles`. The log buffer and dynamic-level hooks live in `pkg/infra/log`, since the logging manager owns the loggers.

## Complexity Tracking

No constitution violations. Two places carry more design weight and are justified in research.md: SQL polling for multi-replica log overrides (R7), and redaction layered on `harcapture` (R4).
