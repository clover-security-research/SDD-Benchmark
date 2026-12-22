# Implementation Plan: Support Center — self-service support bundles, connectivity checks, share links and diagnostic recipes

**Branch**: `001-support-center` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Extend Grafana's existing support bundle service (`pkg/services/supportbundles`) into a **Support Center**, behind the `supportCenter` feature toggle:

1. **Org-scoped bundles.** Org admins create, list, view, share and delete bundles for their current org from **Administration → Support**. The server admin page keeps instance-wide bundles. Scope is chosen by the server from the route used and the caller's permissions. Every collector declares a scope. Org-scoped collectors receive the bundle's org and limit their output to it. Every per-bundle operation checks the bundle's org and scope, and refusals look the same as "not found".
2. **New collectors.** A **server log excerpt** (an in-memory ring buffer of formatted log lines on every replica, tagged with `orgId` so it can be filtered per org, and redacted) and a **connectivity check**. The connectivity check runs data source health checks with HAR capture (reusing `pkg/infra/httpclient/harcapture`, extended to `CheckHealth` and to redaction). It also fetches up to 10 extra endpoints through an SSRF-guarded outbound client and writes a summary table.
3. **Viewer and share links.** JSON endpoints list a bundle's files and return their contents as inert JSON envelopes, never as active documents. The new React viewer shows HAR files as a request list with a detail pane and offers Copy as cURL. Share links carry 256-bit tokens. Only a SHA-256 hash is stored in a new SQL table. Each bundle allows at most 3 active links, with a hard 7-day TTL. Links are checked against the database on every request, so revocation works across HA replicas at once. The token travels in the URL fragment and a request header, never in a path or query string, so it stays out of request logs and referrers.
4. **Diagnostic recipes.** Recipes are Ed25519-signed and canonicalised with RFC 8785 JCS. The service verifies them against the publishers trusted in the context: built-in, `recipe_publisher_keys`, and org publishers stored in SQL. Logging steps become rows in a `support_log_override` table. Every replica polls that table and applies the overrides through a new override-aware level filter in `pkg/infra/log`, which can scope overrides to an `orgId`. Bundle steps are stored and run by a scheduler under a server lock.

Backend and frontend ship as separate PRs, as `AGENTS.md` requires. The backend comes first and stays dark until the toggle is on. The frontend follows.

## Technical Context

**Language/Version**: Go 1.27.4 (backend, `go.mod`); TypeScript + React 19 (frontend, `package.json`)

**Primary Dependencies**:
- Backend: Wire DI, `pkg/api/routing` + `ac.Middleware` (RBAC), `pkg/infra/kvstore` (legacy bundle archives), `pkg/infra/db`/sqlstore migrator (new tables), `pkg/infra/serverlock` (single-runner jobs in HA), `pkg/infra/httpclient` + `harcapture`, the `pkg/services/pluginsintegration` plugin client middleware chain (`CheckHealth`), `plugincontext.Provider`, `datasources.DataSourceService`, `pkg/infra/log` (go-kit), `crypto/ed25519`, `filippo.io/age` (existing encryption), `golang.org/x/time/rate` (already a dependency), `secrets.Service` (encrypts the one-time share token from recipe bundle steps), OpenFeature (`featuremgmt` flag evaluation), `pkg/infra/usagestats`, Prometheus client.
- Frontend: `@grafana/ui`, `@grafana/runtime`, `@grafana/i18n`, RTK Query (`createApi` + `createBaseQuery` from `@grafana/api-clients/rtkq`), Emotion (`useStyles2`), React Router routes in `public/app/routes/routes.tsx`.
- No new third-party dependencies (see research R-07 on JCS).

**Storage**: Existing SQL database (SQLite, MySQL, PostgreSQL) via sqlstore migrations. There are 4 new tables (`support_bundle`, `support_bundle_share`, `support_recipe_publisher`, `support_recipe_run`) plus `support_log_override`. Bundle archives (`tarBytes`) stay in the existing `kv_store` namespace `supportbundle`, so legacy download addresses keep working. In-memory per replica: the log ring buffer and the effective log-override snapshot.

**Testing**: Go `testing` + testify. Time-dependent logic (TTL, expiry, recipe countdowns, override polling) uses `testing/synctest` as `AGENTS.md` requires. `TestIntegration*` tests cover SQL stores across the DB matrix. Frontend tests use Jest + React Testing Library (`pnpm exec jest --no-watch`), following the `frontend-testing-strategy` skill. Playwright e2e (`pnpm e2e:playwright`) covers the org admin and share-link flows.

**Target Platform**: Grafana server (Linux, macOS, Windows; single instance and HA), Grafana 13.5 public preview, GA in 13.6. Grafana Cloud uses only instance-level built-in publishers.

**Project Type**: Web service + SPA inside the Grafana monorepo (Go backend in `pkg/`, React frontend in `public/app/`).

**Performance Goals**: A default org bundle with up to 20 data sources and 2 endpoints completes in under 60 s (SC-001). A revoked or expired link is refused on every replica within 5 s (SC-007), which a database lookup on each request achieves. Logging overrides reach every replica within one poll interval (10 s default) and end within 1 min of their scheduled end (SC-004).

**Constraints**: Credentials are never stored unredacted (FR-013, FR-019, FR-020). There is no cross-org data leakage (SC-005). Share tokens never appear in paths, query strings, logs or referrers. Viewer content is never served as an active document. The ring buffer is bounded (`server_log_lines`, default 2,000). HAR bodies are capped at 64 KB. Recipes are capped at 64 KB and 50 steps. Health checks run with bounded concurrency (default 10) and an overall time limit (default 40 s). Existing `/api/support-bundles` request and response formats stay backwards compatible (FR-009, SC-009).

**Scale/Scope**: Multi-org instances with hundreds of orgs (for example Kestrel's 140 tenant orgs) and orgs with hundreds of data sources. About 25 new or changed backend files, about 20 new frontend files, 5 new SQL tables, 1 feature toggle, 12 new config keys, 3 new RBAC actions and 1 new fixed role.

No NEEDS CLARIFICATION items remain. All unknowns are resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and has no ratified principles. As recorded in research R-00, the gates below come from the repository's binding guidance in `AGENTS.md` (and `contribute/backend/instrumentation.md` for metrics), which works as this project's constitution.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Follow existing patterns (AGENTS.md › Principles) | PASS | PASS | Extends `supportbundlesimpl`, `bundleregistry`, `harcapture`, `clientmiddleware`, `pkg/infra/log`. Uses Wire, `ac.Middleware`, sqlstore migrator, kvstore, serverlock, RTK Query, `useStyles2`. |
| G2 | Tests for new functionality; `testing/synctest` instead of sleeps; frontend testing skill (AGENTS.md) | PASS | PASS | The test plan in quickstart.md covers unit, `TestIntegration*` and Jest/Playwright. Time-based tests use synctest (R-15). |
| G3 | Keep changes focused, no over-engineering | PASS | PASS | No new external dependencies. Archives stay in kvstore. There is no new app-platform resource (R-02). The polling-based HA propagation reuses the DB. |
| G4 | Separate PRs for frontend and backend | PASS | PASS | Delivery is split into backend PRs (B1–B5) and frontend PRs (F1–F3), see "Delivery slices". |
| G5 | Security: prevent XSS, SQLi, command injection | PASS | PASS | Inert JSON file envelopes plus text-only rendering (FR-023). Parameterised xorm queries. No shell use. Copy as cURL is built client-side with POSIX single-quote escaping. SSRF guard (R-09). Token hashing (R-10). |
| G6 | Metrics conventions, registration, cardinality (instrumentation.md) | PASS | PASS | Two metrics with the bounded label `scope∈{org,instance}`. Registered once through `prometheus.Registerer` in `ProvideService`. Names `grafana_support_bundle_*` (R-14). |
| G7 | Wire DI regenerated after service init changes (`make gen-go`) | PASS | PASS | New providers are listed in Project Structure. Quickstart includes `make gen-go`. |
| G8 | Feature toggles defined in `featuremgmt` + `make gen-feature-toggles` | PASS | PASS | `supportCenter`, evaluated through OpenFeature (R-01). |
| G9 | DB migrations in `pkg/services/sqlstore/migrations/`, tested on the DB matrix | PASS | PASS | data-model.md lists migration IDs. `TestIntegration*` store tests. Migration golden test updated. |
| G10 | Comments only explain "why"; no links in comments | PASS | PASS | This is a coding guideline for implementation. Noted in quickstart's review checklist. |
| G11 | Human review gate before `git push` | PASS | PASS | The plan does not push. Implementation must stop for approval before pushing. |
| G12 | Unified storage compatibility (`pkg/storage/unified/AGENTS.md`) | N/A | N/A | Nothing touches `pkg/storage/unified/`. Legacy SQL tables are used (R-02). |

**Result**: All gates pass and nothing needs to go in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md              # Org, instance and public share REST endpoints
│   ├── recipe-format.md         # Signed recipe document (public contract with publishers)
│   ├── collector-interface.md   # Go collector contract for in-tree/enterprise collectors
│   ├── configuration.md         # [support_bundles] keys, RBAC actions/roles, feature toggle
│   └── ui-routes.md             # Frontend routes, nav entries, viewer/share page behaviour
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/supportbundles/
├── interface.go                         # + CollectorScope, CollectorParams, Collector.Scope, Collector.ScopedFn; Bundle gains OrgID/Scope/...
├── bundleregistry/service.go            # + CollectorsForScope(scope)
├── supportbundlestest/fake.go           # updated fake
├── redact/                              # NEW: shared redaction (headers, cookies, query params, URL userinfo, log line patterns, share tokens)
│   ├── redact.go
│   └── redact_test.go
├── supportbundlesimpl/
│   ├── service.go                       # scope-aware create/list/get/remove; config; toggle; startup legacy import
│   ├── service_bundle.go                # collectors get CollectorParams; per-file redaction pass; error files; metrics
│   ├── authz.go                         # NEW: canAccessBundle (org/scope check → ErrBundleNotFound)
│   ├── api.go                           # existing /api/support-bundles (instance) + per-bundle authz
│   ├── api_org.go                       # NEW: /api/org/support/...
│   ├── api_files.go                     # NEW: file listing + inert content envelopes (shared by org/instance/share)
│   ├── api_share.go                     # NEW: share CRUD + /api/public/support/share/*
│   ├── models.go                        # + ActionShare, publisher actions, roles, grants by org_bundles_enabled
│   ├── store.go                         # kvstore archive store (unchanged format, + new optional fields)
│   ├── store_sql.go                     # NEW: support_bundle / support_bundle_share SQL store
│   ├── collectors.go                    # basic (org-safe variant), settings, plugins (org-filtered)
│   ├── db_collector.go                  # scope: instance
│   ├── serverlog_collector.go           # NEW
│   ├── connectivity/                    # NEW: connectivity collector
│   │   ├── collector.go                 # DS health checks with capture, bounded concurrency
│   │   ├── endpoints.go                 # extra endpoint fetcher (redirect walker)
│   │   ├── policy.go                    # outbound address policy (SSRF guard, Dialer.Control)
│   │   └── summary.go                   # summary.json model
│   ├── share/                           # NEW: token gen/hash, TTL, retention, rate limiter
│   └── usage.go                         # NEW: usage stats + Prometheus metrics
├── recipes/                             # NEW: diagnostic recipes
│   ├── jcs.go                           # RFC 8785 canonicalisation (restricted to recipe value types)
│   ├── recipe.go                        # parse, limits, step validation, plain-language descriptions
│   ├── verify.go                        # publisher lookup + Ed25519 verification
│   ├── publishers.go                    # built-in key, config keys, org publisher store, name-imitation check
│   ├── runs.go                          # apply/stop/status; duplicate-active detection
│   ├── scheduler.go                     # bundle steps (serverlock), override expiry, restart handling
│   ├── store.go                         # support_recipe_publisher / support_recipe_run / support_log_override
│   └── api.go                           # /api/org/support/recipes|publishers, /api/admin/support/recipes|publishers
└── logoverride/                         # NEW: replica-side poller applying overrides to pkg/infra/log

pkg/infra/log/
├── ringbuffer.go                        # NEW: bounded formatted-line buffer with orgId tagging
├── overrides.go                         # NEW: override registry + override-aware level filter
└── log.go                               # use override-aware filter; attach ring buffer handler

pkg/infra/httpclient/harcapture/harcapture.go   # + redaction hook, 64 KB body cap, TLS chain capture, DNS/IP timing
pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go  # + CheckHealth capture
pkg/services/contexthandler/contexthandler.go   # + contextual log attribute orgId
pkg/services/org/orgimpl/store.go               # org delete → delete support rows (+ event for override teardown)
pkg/services/sqlstore/migrations/supportcenter_mig.go  # NEW
pkg/services/featuremgmt/registry.go            # + supportCenter
pkg/services/navtree/navtreeimpl/{navtree.go,admin.go}  # nav entries
pkg/server/wire_core.go                         # new providers
conf/defaults.ini, conf/sample.ini              # new [support_bundles] keys
docs/sources/troubleshooting/support-center/      # NEW docs page (separate docs PR, follows docs/AGENTS.md)

public/app/features/support-center/      # NEW (frontend)
├── api/supportCenterApi.ts              # RTK Query (org + instance + share endpoints)
├── pages/OrgSupportPage.tsx             # tabs: Bundles | Recipes | Trusted publishers
├── pages/InstanceSupportPage.tsx        # Server admin → Support (all collectors, all bundles)
├── pages/SharePage.tsx                  # public, chromeless, token from URL fragment
├── components/BundleList.tsx, NewBundleDrawer.tsx, ShareLinksPanel.tsx, CreateShareModal.tsx
├── components/viewer/BundleViewer.tsx, HarViewer.tsx, ConnectivitySummaryTable.tsx, TextFileView.tsx
├── components/recipes/RecipeInput.tsx, RecipePreview.tsx, RecipeRunCard.tsx, PublishersTable.tsx
├── utils/curl.ts                        # Copy as cURL
└── **/*.test.ts(x)
public/app/features/support-bundles/     # existing pages kept; toggle-on routes to InstanceSupportPage
public/app/routes/routes.tsx             # /admin/support/*, /support/share
public/app/types/supportBundles.ts       # + org/scope fields
e2e-playwright/various-suite/support-center.spec.ts   # NEW
```

**Structure Decision**: This is the Grafana monorepo layout. Backend business logic lives in `pkg/services/supportbundles/**`, extending the existing service rather than adding a new one, so collectors, encryption and the download address are reused. The small infra extensions go in `pkg/infra/log` and `pkg/infra/httpclient/harcapture`. The frontend is a new feature folder `public/app/features/support-center`. The existing `support-bundles` pages remain and are used when the toggle is off.

### Delivery slices (separate backend/frontend PRs per AGENTS.md)

| Slice | Scope | Stories |
|---|---|---|
| B1 | Toggle, config, RBAC, `support_bundle` table + legacy import, scope-aware collectors, per-bundle authz, org API | US1, US2 |
| B2 | Log ring buffer + orgId attribute, server log collector, redaction package, connectivity collector (capture on CheckHealth, endpoints, SSRF policy, summary) | US3 |
| B3 | File listing/content API, share links + public share API, retention, rate limit | US4, US5 |
| B4 | Recipes: JCS, verification, publishers, runs, overrides, poller, scheduler | US6, US7 |
| B5 | Usage stats, metrics, audit log lines, org-delete cleanup | cross-cutting |
| F1 | Org + instance Support pages, bundle list/create, nav | US1, US2, US3 |
| F2 | Viewer, Copy as cURL, share UI + public share page | US4, US5 |
| F3 | Recipes + Trusted publishers UI | US6, US7 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. This section is intentionally empty.
