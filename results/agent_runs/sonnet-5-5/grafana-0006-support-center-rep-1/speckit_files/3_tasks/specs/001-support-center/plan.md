# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

## Summary

Extend the existing support-bundles service (`pkg/services/supportbundles`) into a "Support Center":
org-scoped bundles for org admins, a connectivity-check collector (HAR per data source and endpoint),
a server-log-excerpt collector backed by an in-memory ring buffer, public expiring share links, and
signed diagnostic recipes that temporarily override log levels on all replicas. Everything is gated
by a new `supportCenter` feature toggle and stays backwards compatible with `/api/support-bundles`.

Technical approach (details in [research.md](./research.md)):

- Replace the KV-backed bundle store with SQL tables (new migrations) so bundles can be filtered by
  org and scope, share links can be hashed/looked up, and any replica can serve any request. Legacy KV
  bundles are read through as instance-scoped, org 0.
- Collectors gain `Scope`; the bundle builder filters offered/selected collectors by scope and passes
  an org-aware context. Org-scoped builds receive an org-safe Basic collector and a log excerpt
  filtered by org attribution, plus redaction applied to every file.
- Connectivity: run each data source health check through an HTTP-recording RoundTripper (HAR writer)
  and probe extra endpoints with a guarded outbound client (allow/deny rules + loopback/link-local/
  metadata refusal after DNS and redirects).
- Share links: 32-byte random tokens, SHA-256 hash stored, fixed expiry, unauthenticated
  `/api/support-bundles/shared/:token/...` routes with identical failure responses and per-client rate
  limit; public SPA page `/support/shared/:token`.
- Recipes: Ed25519 signatures over canonical JSON; publishers at built-in/instance/org level; a log
  override manager in `pkg/infra/log` applies overrides locally and a DB-backed table + short poll
  converges replicas; a scheduler runs `bundle` steps from stored run state.
- Frontend: new Support Center pages under `public/app/features/support-bundles/` (RTK Query),
  routes for `/org/support`, `/admin/support`, and public `/support/shared/:token`.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`), TypeScript/React 18 (Node per `.nvmrc`)

**Primary Dependencies**: existing: Wire DI, `pkg/infra/log` (go-kit), `pkg/infra/httpclient`, xorm via `db.DB`, `accesscontrol`, `filippo.io/age`, `usagestats`, Prometheus client, RTK Query, `@grafana/ui`, Emotion. New third-party dependencies: none (Ed25519 and HAR serialization use stdlib/hand-written types).

**Storage**: Grafana SQL database (SQLite/MySQL/Postgres) via new tables in `pkg/services/sqlstore/migrations/`; legacy `kvstore` namespace `supportbundle` read-only fallback.

**Testing**: `go test` (unit + `TestIntegration*` for SQL), Jest + React Testing Library, Playwright for the end-to-end flow.

**Target Platform**: Grafana server (single node and HA) and browser UI.

**Project Type**: web-service + SPA inside the Grafana monorepo.

**Performance Goals**: default bundle for an org with ≤20 data sources in <60 s (SC-001); log level propagation to all replicas ≤60 s (SC-005); share endpoint stays cheap (hash lookup by indexed column).

**Constraints**: ≤10 endpoints, 64 KB per HAR body, 2,000 log lines default (bounded memory ring buffer, ~ a few MB), 15 s per endpoint, 10 redirects, 3 active links per bundle, link TTL fixed 7 d, log override ≤1,440 min; no cookies/caching on public endpoints; no new external services.

**Scale/Scope**: hundreds of bundles per instance (72 h retention); bundles stored as blobs in DB (see Risks); ~10 new HTTP endpoints, 5 new tables, 4 new collectors/features, 3 new frontend pages.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so there are no
formal gates to violate. In its place the plan was checked against the repository's own rules
(`AGENTS.md`): follow existing patterns (Wire, `accesscontrol` fixed roles, kvstore→SQL migrations
convention, RTK Query); tests for new functionality (using `testing/synctest` for expiry/countdown
logic); focused changes; separate frontend and backend PRs; security (XSS: bodies shown as plain
text; SSRF: guarded client; no secrets in bundles); metrics follow `contribute/backend/instrumentation.md`
(no org/user/token labels). **Result: PASS** (pre- and post-design).

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   └── recipe-format.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/infra/log/
├── ringbuffer.go            # bounded in-memory formatted-line buffer + handler hook
└── overrides.go             # per-logger temporary level overrides (set/clear/list)

pkg/services/featuremgmt/registry.go       # supportCenter toggle (+ make gen-feature-toggles)
pkg/setting/                                # support_bundles settings parsing (new keys)
conf/defaults.ini, conf/sample.ini          # new [support_bundles] keys

pkg/services/sqlstore/migrations/
└── supportbundles_mig.go    # tables: support_bundle, support_bundle_share, support_publisher,
                             #         support_recipe_run, support_log_override

pkg/services/supportbundles/
├── interface.go             # Collector.Scope, Bundle.OrgID/Scope, Scope type
├── supportbundlesimpl/
│   ├── api.go               # org + server routes, scope/org authorization
│   ├── api_shared.go        # public share endpoints, rate limiting
│   ├── models.go            # new actions/roles (share, publishers)
│   ├── store.go, store_sql.go, store_legacy.go
│   ├── service.go, service_bundle.go  # scope-aware build, retention, cleanup
│   ├── collectors.go        # scope declarations, org-safe basic collector
│   ├── logcollector.go      # server log excerpt (org-filtered)
│   ├── redact.go            # file/header/URL/body redaction
│   ├── share.go             # token gen/hash, limits, audit
│   └── metrics.go
├── connectivity/            # HAR types/recorder, health-check runner, guarded endpoint client, summary
├── recipes/                 # canonical form, signature verify, validation, publishers, runs, scheduler
└── supportbundlestest/fake.go

pkg/api/ , pkg/services/navtree/navtreeimpl/navtree.go   # nav entries, frontend settings flag

public/app/features/support-bundles/
├── api/ (RTK Query endpoints)
├── OrgSupportPage.tsx, ServerSupportPage.tsx, SupportBundlesCreate.tsx (updated)
├── viewer/ (FileList, TextViewer, HarViewer, SummaryTable, copyAsCurl.ts)
├── SharedBundlePage.tsx     # public, no auth
├── recipes/ (RecipeApply, RunStatusCard, Publishers)
public/app/routes/routes.tsx, public/app/core/navtree/…   # routes + nav
```

**Structure Decision**: Extend the existing `supportbundles` backend package tree and
`support-bundles` frontend feature folder rather than creating a new service, because bundles,
collectors, roles and routes already live there. Two new sub-packages (`connectivity`, `recipes`)
keep HAR/SSRF and signing logic isolated and unit-testable. Log override logic lives in
`pkg/infra/log` because the logger registry is private to that package.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Five new SQL tables replacing KV | Org/scope filtering, token-hash lookup, per-link counters, HA convergence | KV namespace cannot be queried by org/token hash and stores whole list per scan |
| Cross-replica poll of override table | SC-005 requires convergence in ≤1 min on HA with no new infra | Pub/sub needs infra Grafana's OSS does not guarantee |

## Risks & Open Items (carried into tasks)

- Out-of-process (backend plugin) data sources perform their HTTP calls inside the plugin process; their exchanges cannot be intercepted from the server. The plan records a server-side recorded probe of the data source URL and the `CheckHealth` result, and flags HAR completeness as in-process-only (see research R3).
- Log-line org attribution depends on the `orgId` context attribute (set in `contexthandler.go`); lines lacking it are treated as server-wide (spec assumption).
- Bundle blobs in SQL: enforce a max archive size and report oversize (spec edge case).
