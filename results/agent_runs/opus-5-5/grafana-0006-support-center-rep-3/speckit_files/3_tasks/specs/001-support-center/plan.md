# Implementation Plan: Support Center — Self-Service Support Bundles, Connectivity Checks, Share Links and Diagnostic Recipes

**Branch**: `001-support-center` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn the existing server-admin-only support bundle feature (`pkg/services/supportbundles`, `public/app/features/support-bundles`) into a Support Center behind the `supportCenter` feature toggle:

1. **Org-scoped bundles** for org admins, with a server-side scope decision and a per-bundle org check on every operation, including the existing download address. Collectors declare `org`/`instance` scope; `plugins` and `folder-stats` filter to the bundle's org.
2. A **connectivity collector** that runs data source health checks with HTTP capture (reusing `harcapture` and the plugin client capture middleware), probes DNS/TCP/TLS, and fetches up to 10 extra endpoints through an SSRF guard that checks resolved IPs at dial time.
3. A **server log excerpt** from a new in-memory ring buffer in `pkg/infra/log`, org-filtered for org bundles, plus one **bundle-wide redaction step** for headers, URLs, logs and JSON.
4. **Share links**: 32-byte bearer tokens stored as SHA-256 hashes, token kept in the URL fragment, unauthenticated chromeless viewer and download, ≤ 3 active links, creation-based TTL, uniform 404s, per-IP rate limiting.
5. **Signed diagnostic recipes**: strict JSON, RFC 8785 canonicalisation, Ed25519 verification against per-org trust sets (built-in, configured, org publishers), runtime log-level overrides propagated to all replicas through a SQL table and a 10 s reconciler, and a `serverlock`-guarded scheduler for delayed bundle steps.

Metadata, share links, publishers, recipe runs and overrides go into new SQL tables; archive bytes stay in the existing KV namespace so old download links and rollback keep working. All decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`) for the backend; TypeScript + React 18 for the frontend (Node pinned in `.nvmrc`).

**Primary Dependencies**: Existing only — Grafana `accesscontrol`, `featuremgmt`, `kvstore`, `sqlstore` migrator, `serverlock`, `secrets`, `usagestats`, `datasources`, plugin client + `pluginsintegration/clientmiddleware`, `pkg/infra/httpclient/harcapture`, `grafana-plugin-sdk-go` `backend/httpclient` (contextual middleware), `filippo.io/age` (existing encryption), `chromedp/cdproto/har` (existing HAR types), `golang.org/x/time/rate`, standard library `crypto/ed25519`, `crypto/sha256`, `crypto/rand`. Frontend: `@grafana/ui`, `@grafana/runtime`, `@grafana/i18n`, RTK Query via `@grafana/api-clients/rtkq`. No new third-party dependencies (RFC 8785 implemented in-package for the restricted recipe schema, R-13).

**Storage**: Grafana SQL database (SQLite / MySQL / PostgreSQL) — new tables `support_bundle`, `support_bundle_share_link`, `support_recipe_publisher`, `support_recipe_run`, `support_log_override` ([data-model.md](./data-model.md)); existing KV namespace `supportbundle` for archive bytes; in-memory per-replica log ring buffer.

**Testing**: Go `testing` + `testify`, `testing/synctest` for time-based logic, `TestIntegration*` for SQL stores across the DB matrix, `httptest`/`webtest` for API handlers; Jest + React Testing Library; one Playwright E2E spec.

**Target Platform**: Grafana server on Linux/macOS/Windows, single node (SQLite) and HA (MySQL/PostgreSQL, multiple replicas); modern browsers.

**Project Type**: Web application inside the Grafana monorepo (Go backend service + React feature module).

**Performance Goals**: Default org bundle for ≤ 50 data sources completes in < 1 min (SC-001); share page opens and download starts in < 30 s (SC-005); log-level overrides apply and revert on all replicas within 1 min (SC-006); revocation effective within 5 s on every replica (SC-009, achieved by no caching).

**Constraints**: Strict org isolation (SC-007); no credential values in archives; no HTML rendering of bundle content; share token never logged or sent in paths/referrers; connectivity bounded (concurrency 8, 30 s per data source, 15 s per endpoint, 5 min total, 64 KB bodies, 10 redirects); toggle off = today's behaviour; existing API and download paths unchanged; separate backend and frontend PRs.

**Scale/Scope**: Multi-org instances (e.g. 140 orgs), hundreds of data sources per org, bundles typically tens of MB and short-lived (72 h + link retention), ≤ 3 links per bundle, ≤ 10 concurrent log overrides, ring buffer 2,000 lines per replica. 7 user stories, 52 functional requirements.

No `NEEDS CLARIFICATION` items remain; the spec's own Assumptions and [research.md](./research.md) (R-01 … R-21) resolve every open point.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so (as recorded in the spec's Assumptions) the gates come from the repository's `AGENTS.md` principles and the contribution guides it references.

| Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|
| Follow existing patterns (AGENTS.md) | PASS | PASS | Extends `supportbundles` service, `FixedRoleRegistrations`, migrator, `serverlock`, `harcapture`, `reqNoAuth` + chromeless page pattern (snapshots/public dashboards), RTK Query |
| Tests for new functionality; `testing/synctest` over sleeps (AGENTS.md) | PASS | PASS | R-21; TTLs, reconciler, scheduler, timeouts tested with `synctest` |
| Frontend testing conventions (`frontend-testing-strategy` skill) | PASS | PASS | Jest/RTL per component + 1 Playwright journey |
| Keep changes focused, avoid over-engineering | PASS | PASS | No new external deps; polling SQL instead of pub/sub; in-package JCS for a restricted schema; per-replica override status deferred |
| Separate PRs for frontend and backend | PASS | PASS | Delivery split below |
| Security: XSS, SQL/command injection (AGENTS.md) | PASS | PASS | Text-only rendering + CSP/nosniff (R-12); xorm parameterised queries; no shell-outs; SSRF guard (R-08); redaction (R-07); hashed tokens (R-11); signature checks (R-13) |
| Metrics per `contribute/backend/instrumentation.md` | PASS | PASS | Full `grafana_` names, `promauto.With(reg)`, `_total`/`_seconds` suffixes, bounded label `scope` only (R-19) |
| Wire DI / codegen (`make gen-go`, `make gen-feature-toggles`, `make i18n-extract`) | PASS | PASS | New constructor params on `ProvideService` → `make gen-go`; toggle → `make gen-feature-toggles` |
| DB migrations in `pkg/services/sqlstore/migrations/`, tested on DB matrix | PASS | PASS | `support_center_mig.go`; `TestIntegration*` store tests; migration IDs golden test updated |
| Backend test classification (SQL matrix only where needed) | PASS | PASS | Pure logic tests are plain unit tests; only stores are `TestIntegration*` |
| Comments explain why; no links in comments | PASS | PASS | Applies at implementation |
| Human review gate before `git push` | N/A for planning | N/A | Applies at implementation |

No violations → Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   ├── recipe-format.md
│   ├── bundle-archive.md
│   └── configuration-and-permissions.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
conf/
├── defaults.ini                                   # new [support_bundles] keys
└── sample.ini

pkg/infra/log/                                     # separate Go module
├── ringbuffer.go (+_test)                         # NEW structured ring buffer handler
└── log.go                                         # AddHandler, SetFilterOverrides, KnownLoggerNames

pkg/infra/httpclient/harcapture/harcapture.go      # body cap, TLS chain, redaction hook
pkg/services/pluginsintegration/clientmiddleware/
└── http_capture_middleware.go                     # + CheckHealth capture

pkg/services/featuremgmt/registry.go               # supportCenter toggle (+ generated files)
pkg/services/sqlstore/migrations/
├── migrations.go                                  # register
└── support_center_mig.go                          # NEW 5 tables
pkg/services/org/orgimpl/store.go                  # org deletion table list
pkg/services/navtree/navtreeimpl/{admin.go,navtree.go}  # Administration → Support, Server admin → Support

pkg/services/supportbundles/
├── interface.go                                   # Collector.Scope, CollectRequest, Bundle fields
├── bundleregistry/service.go                      # scope required, ScopedCollectors()
├── redact/                                        # NEW headers/URL/log/JSON/HAR redaction
├── connectivity/                                  # NEW collector, prober, guard (SSRF), summary
├── sharelink/                                     # NEW store, token, public handlers, rate limiter
├── recipes/                                       # NEW parse, jcs, verify, publishers, runs,
│   ├── recipestest/                               #     scheduler, override reconciler; test signer
│   └── builtin.go                                 #     Grafana Labs Support key
└── supportbundlesimpl/
    ├── api.go                                     # extended + new routes, authorizeBundle
    ├── authz.go                                   # NEW scope/instance/org checks
    ├── config.go                                  # NEW settings parsing + validation
    ├── metastore.go                               # NEW support_bundle SQL store + KV backfill
    ├── store.go                                   # KV archive store (shape unchanged)
    ├── service.go / service_bundle.go             # scope-aware build, redaction pass, manifest, metrics
    ├── collectors.go                              # basic (replica), plugins (org filter), server-logs
    └── models.go                                  # actions + roles (share, publishers)

# Collectors updated for new signature/scope (same files as today):
pkg/infra/usagestats/service/service.go
pkg/login/social/socialimpl/support_bundle.go
pkg/services/ldap/api/support_bundle.go
pkg/services/folder/folderimpl/folder.go           # org filter
pkg/services/user/userimpl/legacy_user.go
pkg/api/api.go                                     # /support/share chromeless index route

public/app/features/support-bundles/
├── api/supportCenterApi.ts                        # NEW RTK Query endpoints
├── SupportBundles.tsx / SupportBundlesCreate.tsx  # server admin pages (renamed "Support")
├── org/SupportPage.tsx, OrgBundleCreate.tsx       # NEW Administration → Support
├── viewer/BundleViewer.tsx, HarViewer.tsx,        # NEW text/HAR/summary viewers, Copy as cURL
│   ConnectivitySummary.tsx, curl.ts
├── share/ShareLinksPanel.tsx, SharePage.tsx       # NEW links management + public chromeless page
├── recipes/RecipesPage.tsx, RecipeStatusCard.tsx  # NEW paste/verify/apply/status/stop
├── publishers/PublishersPage.tsx                  # NEW trusted publishers
└── **/*.test.tsx
public/app/routes/routes.tsx                       # new routes
public/app/core/utils/navBarItem-translations.ts   # nav titles
public/locales/en-US/grafana.json                  # via make i18n-extract
packages/grafana-e2e-selectors/src/selectors/pages.ts
e2e-playwright/various-suite/support-center.spec.ts
docs/sources/administration/roles-and-permissions/access-control/   # RBAC docs for new actions/roles (separate PR)
```

**Structure Decision**: Grafana monorepo layout — backend in `pkg/services/supportbundles/` (extended with focused sub-packages) plus small, targeted changes in `pkg/infra/log`, `pkg/infra/httpclient/harcapture`, plugin client middleware, migrations, org deletion and nav; frontend in the existing `public/app/features/support-bundles/` feature folder. Tests live next to the code (`*_test.go`, `*.test.tsx`) as everywhere in the repo.

### Delivery slices (separate PRs, backend before frontend)

1. **BE-1 Foundation (US1, US2)**: toggle, config, migrations, metadata store + backfill, collector scope + signature change, org filtering for `plugins`/`folder-stats`, `authorizeBundle` everywhere, roles, ring buffer + `server-logs`, redaction pass, metrics/usage/audit, org deletion.
2. **BE-2 Connectivity (US3)**: harcapture extensions, CheckHealth capture, prober, guard, collector.
3. **BE-3 Share + viewer APIs (US4, US5)**: manifest/file endpoints, share link store and public endpoints, rate limiting, retention in cleanup.
4. **BE-4 Recipes + publishers (US6, US7)**: JCS, verify, publishers, runs, reconciler, scheduler.
5. **FE-1** org Support page + create + server admin rename/nav; **FE-2** viewer + share UI + public share page; **FE-3** recipes + publishers UI; E2E.
6. **Docs** update for support bundles.

## Post-Design Constitution Re-check

Re-evaluated after writing [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md): all gates in the table above still PASS. The design adds no new external dependency or service, keeps existing endpoints and file names, and every security-sensitive decision (scope checks, redaction, SSRF guard, token handling, signature verification, text-only rendering) has a dedicated, unit-testable package and a quickstart scenario.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
