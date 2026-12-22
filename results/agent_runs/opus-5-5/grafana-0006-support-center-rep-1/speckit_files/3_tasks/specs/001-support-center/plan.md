# Implementation Plan: Support Center — self-service support bundles, connectivity checks, share links and diagnostic recipes

**Branch**: `001-support-center` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Extend Grafana's existing support bundle service (`pkg/services/supportbundles`) behind the `supportCenter` feature
toggle with six capabilities:

1. **Org-scoped bundles** that org admins can create from **Administration → Support**. Every collector declares a
   scope. Every bundle operation runs an org/scope check that looks the same as "not found" when it refuses. This also
   closes today's gap where only the action is checked.
2. A **connectivity collector**. It runs data source health checks from the server and records the HTTP exchanges
   (redacted HAR) through a context-gated recorder middleware in Grafana's outgoing HTTP client provider. It also
   checks additional endpoints under an SSRF destination policy enforced at dial time.
3. A **server log excerpt** from a new in-memory ring buffer in `pkg/infra/log`, filtered by org for org bundles.
4. **Anonymous share links** with hash-only, fixed-expiry tokens that travel in the URL fragment and a request header,
   so they never appear in logs or referrers. A shared viewer (text/JSON, HAR request list, connectivity table, Copy as
   cURL) backs both the in-app viewer and the share page.
5. **Ed25519-signed diagnostic recipes** (JCS canonical JSON). They apply runtime per-logger level overrides that
   reach every HA replica through a polled SQL table, and schedule a follow-up bundle (and share link) under
   `serverlock`.
6. **Trusted publishers**: built-in, instance (ini) and org (DB). Org publishers cannot change log levels.

Bundle storage stays in `kv_store` with new JSON fields, so there is no data migration and legacy bundles count as
instance-wide. Four new SQL tables hold share links, org publishers, recipe runs and log level overrides. Details of
every decision are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`, currently 1.27.x) for the backend. TypeScript and React (Node
pinned in `.nvmrc`) for the frontend.

**Primary Dependencies**: Existing dependencies only (FR-048). Grafana Wire DI, `pkg/api/routing`, `accesscontrol`
(RBAC fixed roles), `kvstore`, `sqlstore` migrator, `serverlock`, `secrets.Service`, `plugincontext`/`pluginClient`
(CheckHealth), `grafana-plugin-sdk-go/backend/httpclient`, `filippo.io/age` (existing encryption),
`golang.org/x/time/rate`, `prometheus/client_golang` (`promauto.With(reg)`), and the standard library
(`crypto/ed25519`, `crypto/sha256`, `net/http/httptrace`, `archive/tar`). Frontend: `@grafana/ui` (`InteractiveTable`,
`Splitter`, `ClipboardButton`, `CodeEditor`), `@grafana/runtime`, RTK Query, `@grafana/i18n`, `@grafana/e2e-selectors`.

**Storage**: `kv_store` for bundles (existing, extended JSON). New SQL tables `support_bundle_share`,
`support_recipe_publisher`, `support_recipe_run` and `support_log_level_override` on SQLite, MySQL and Postgres through
the migrator. In-memory ring buffer for recent log lines.

**Testing**: Go `testing` with `testing/synctest` for all time-based behaviour, `TestIntegration*` for SQL stores
across the DB matrix, `httptest` servers for the connectivity and redaction corpus, Jest + React Testing Library, and
Playwright E2E.

**Target Platform**: Grafana server (Linux, macOS, Windows), single-node SQLite and HA (several replicas sharing one
SQL database). Modern browsers.

**Project Type**: Web application (Go backend monorepo plus React frontend in the same repository).

**Performance Goals**: An org bundle with 20 data sources and 2 endpoints completes in under 60 s (SC-001): 5
concurrent checks with a 15 s cap each → at most about 60 s in the worst case, typically under 10 s. Log level
override propagation takes under 1 minute on every replica (SC-004) with a 15 s poll. Share revocation and expiry take
effect within 5 s (SC-006): lookups are not cached. The recorder middleware adds one context lookup per request when it
is not active.

**Constraints**: No new external dependencies or services (FR-048). Toggle off means identical behaviour (FR-047).
Backward-compatible API and download addresses (SC-008). No credential values in any bundle artifact (SC-007). Share
tokens never logged. Frontend and backend ship as separate PRs.

**Scale/Scope**: Up to hundreds of orgs per instance (Kestrel has 140). Bundles are short-lived (72 h) and small
(usually under 10 MB, held in memory as today). Up to 3 active links per bundle. Ring buffer of 2,000 lines by default
(about 1 MB). About 25 backend files, about 20 frontend files, 1 migration.

All Technical Context items are resolved. No `NEEDS CLARIFICATION` remains (see [research.md](./research.md) R1–R17).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it has no ratified principles. The
repository's binding engineering rules are in `AGENTS.md` (and the scoped `AGENTS.md` files), so they are used as the
gates.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Follow existing patterns (AGENTS.md) | ✅ | ✅ | Extends `supportbundlesimpl`, `bundleregistry`, `kvstore`, migrator, fixed roles, `orgdelete.Registrar`, `serverlock`, httpclient middleware chain, and the `support-bundles` feature folder. The public-dashboards pattern is used for anonymous routes. |
| G2 | Tests for new functionality; Go uses `testing/synctest` instead of sleeps; frontend follows `frontend-testing-strategy` (AGENTS.md) | ✅ | ✅ | R16: authorization matrix, redaction corpus, SSRF, synctest for expiry/reconcile/retention, integration store tests, migration golden, RTL + Playwright. |
| G3 | Keep changes focused, no over-engineering (AGENTS.md) | ✅ | ✅ | No new storage backend, no plugin SDK change, no new dependency. Profiling step and zip are out of scope. See Complexity Tracking for the 4 tables. |
| G4 | Separate frontend and backend PRs (AGENTS.md) | ✅ | ✅ | R17 PR sequence. |
| G5 | Security: prevent XSS, SQLi and command injection (AGENTS.md) | ✅ | ✅ | Bodies rendered as text only, sandbox CSP and `nosniff` on file routes (FR-019). Migrator and parameterised queries only. cURL text is generated for copying and never executed. Plus SSRF dial-time policy (R6), hash-only tokens kept out of URLs (R10), per-bundle org isolation (R3), and redaction (R9). |
| G6 | Comments explain *why*; no links in comments (AGENTS.md) | ✅ | ✅ | Applies during implementation. Noted for tasks. |
| G7 | Wire DI regenerated after service init changes; `make gen-feature-toggles`; `make i18n-extract` (AGENTS.md Key Notes) | ✅ | ✅ | `ProvideService` gains `prometheus.Registerer`, `secrets.Service`, `pluginClient`, `plugincontext.Provider`, `datasources.DataSourceService`, `orgdelete.Registrar`, `serverlock.ServerLockService`. Then `make gen-go`. The toggle `supportCenter` is added. New UI strings are extracted. |
| G8 | Metrics conventions (`contribute/backend/instrumentation.md`) | ✅ | ✅ | R14: full `grafana_` names, `_seconds`/`_total`, bounded `scope` label, registered on an injected registerer with `promauto.With`. No package globals. |
| G9 | Backend test classification: `TestIntegration*` only for SQL-matrix tests (AGENTS.md) | ✅ | ✅ | Only the store tests for the 4 new tables are `TestIntegration*`. Everything else is a unit test. |
| G10 | Human review gate before `git push` (AGENTS.md) | n/a | n/a | Applies to implementation. No push in this step. |
| G11 | Database migrations in `pkg/services/sqlstore/migrations/` (AGENTS.md) | ✅ | ✅ | `supportbundles_mig.go`, golden IDs updated. |
| G12 | Docs style (`docs/AGENTS.md`) for user docs | ✅ | ✅ | Docs PR in R17. |

**Result**: PASS, with no violations. One deliberate deviation from the PRD (not from a gate) is carried over from the
spec's security assumptions: fixed share link expiry, org-safe always-included content, redacted request logs, the
SSRF policy, and log level steps limited to built-in and instance publishers.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── support-bundles-api.md
│   ├── share-links-api.md
│   ├── recipes-api.md
│   ├── recipe-document.md
│   ├── bundle-files.md
│   ├── configuration.md
│   └── go-interfaces.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/infra/log/                                   # separate Go module
├── log.go                                       # MODIFY: level override precedence in initialize()/New(); ring sink wiring
├── overrides.go                                 # NEW: SetLevelOverrides / LevelOverrides
├── ringbuffer.go                                # NEW: EnableRecentLinesBuffer / RecentLines / Record
└── overrides_test.go, ringbuffer_test.go        # NEW

pkg/infra/httpclient/httpclientprovider/
├── http_client_provider.go                      # MODIFY: append SupportRecorderMiddleware last
└── support_recorder_middleware.go (+_test)      # NEW

pkg/services/featuremgmt/registry.go             # MODIFY: supportCenter (+ generated files via make gen-feature-toggles)

pkg/services/supportbundles/
├── interface.go                                 # MODIFY: Bundle fields, CollectorScope, OrgSafe, SupportItem.Files, Collection ctx
├── bundleregistry/service.go                    # MODIFY: CollectorsForScope()
├── redact/redact.go (+_test)                    # NEW: shared redaction rules (R9)
├── connectivity/                                # NEW
│   ├── collector.go                             #   connectivity collector (health checks, endpoints, summary)
│   ├── recorder.go                              #   context recorder → HAR entries (redacted at capture)
│   ├── har.go                                   #   HAR 1.2 types
│   ├── policy.go                                #   DestinationPolicy, static validation + dialer Control (R6)
│   ├── probe.go                                 #   DNS/TCP/TLS probe for external plugins
│   └── *_test.go                                #   incl. TestConnectivityRedactionCorpus, SSRF tests
├── recipes/                                     # NEW
│   ├── document.go                              #   strict decode, JCS canonicalisation, Ed25519 verify
│   ├── publishers.go                            #   built-in/instance/org resolution, key ID
│   ├── builtin.go                               #   Grafana Labs Support public key
│   ├── runner.go                                #   apply/stop, reconcile loop (overrides + bundle step, serverlock)
│   ├── store.go                                 #   SQL store: runs, overrides, publishers
│   ├── recipesign/main.go                       #   test/dev signing helper (not shipped)
│   └── testdata/vector1.json, *_test.go
├── supportbundlesimpl/
│   ├── service.go                               # MODIFY: new deps, toggle gating, Run loop fix, retention, org cleanup
│   ├── access.go (+_test)                       # NEW: canAccessBundle / hasInstanceAccess (R3) + SC-005 matrix test
│   ├── api.go                                   # MODIFY: scope params, per-bundle checks, files, shares, recipes, publishers, datasources
│   ├── api_share.go                             # NEW: anonymous /api/support-share handlers, rate limiter, headers
│   ├── models.go                                # MODIFY: share action, publisher role, grant logic
│   ├── store.go                                 # MODIFY: new JSON fields, list without TarBytes
│   ├── share_store.go (+_integration_test)      # NEW: support_bundle_share
│   ├── service_bundle.go                        # MODIFY: Collection ctx, scope filter, redaction pass, failed-collectors.json, metrics
│   ├── archive.go (+_test)                      # NEW: list/read tar entries, path validation
│   ├── collectors.go                            # MODIFY: basic org-safe variant, plugins org filter, Scope fields
│   ├── server_log_collector.go (+_test)         # NEW
│   ├── metrics.go, usage_stats.go               # NEW
│   └── audit.go                                 # NEW
pkg/services/folder/folderimpl/folder.go         # MODIFY: folder-stats Scope=org + org filter
pkg/infra/usagestats/service/service.go          # MODIFY: Scope=instance (explicit)
pkg/services/ldap/api/service.go                 # MODIFY: Scope=instance (explicit)
pkg/login/social/socialimpl/support_bundle.go    # MODIFY: Scope=instance (explicit)
pkg/services/user/userimpl/legacy_user.go        # MODIFY: Scope=instance (explicit)
pkg/services/sqlstore/migrations/
├── supportbundles_mig.go                        # NEW: 4 tables + indexes
├── migrations.go                                # MODIFY: register
└── migration_ids_golden_test.go                 # MODIFY
pkg/services/navtree/navtreeimpl/
├── navtree.go / admin.go                        # MODIFY: Administration → Support, Server admin → Support
pkg/api/api.go                                   # MODIFY (if needed): anonymous /support-share page route alongside public dashboards pattern
pkg/server/wire_gen.go                           # REGENERATED (make gen-go)
conf/defaults.ini, conf/sample.ini               # MODIFY: new [support_bundles] keys

public/app/features/support-bundles/
├── api.ts                                       # NEW: RTK Query endpoints
├── SupportCenterPage.tsx                        # NEW: tabs Bundles / Recipes / Trusted publishers (scope prop)
├── bundles/BundleList.tsx, CreateBundleForm.tsx, EndpointListField.tsx, endpointValidation.ts
├── share/ShareLinksPanel.tsx, ShareCreatedModal.tsx, SupportSharePage.tsx
├── viewer/BundleViewer.tsx, HarViewer.tsx, HarEntryDetail.tsx, ConnectivitySummaryTable.tsx, harToCurl.ts
├── recipes/RecipesTab.tsx, RecipeVerifyPanel.tsx, RecipeConfirmModal.tsx, RecipeStatusCard.tsx
├── publishers/PublishersTab.tsx, AddPublisherForm.tsx
├── SupportBundles.tsx, SupportBundlesCreate.tsx, state/   # KEEP for toggle-off path
└── **/*.test.tsx
public/app/types/supportBundles.ts               # MODIFY: new DTO types
public/app/routes/routes.tsx                     # MODIFY: /admin/support*, /admin/server/support*, /support-share (chromeless, anonymous)
packages/grafana-e2e-selectors/src/selectors/pages.ts  # MODIFY: SupportCenter selectors
public/locales/en-US/grafana.json                # REGENERATED (make i18n-extract)
e2e-playwright/various-suite/support-center.spec.ts    # NEW

docs/sources/troubleshooting/support-bundles/    # NEW page: org bundles, connectivity, sharing, recipes (separate docs PR)
docs/sources/administration/roles-and-permissions/access-control/  # MODIFY: new actions and roles
docs/sources/setup-grafana/configure-grafana/_index.md             # MODIFY: new [support_bundles] keys
```

**Structure Decision**: This is Grafana's existing web-application layout. Backend code goes in the domain service
package `pkg/services/supportbundles/` (with new `connectivity/`, `recipes/` and `redact/` subpackages, so the main
`supportbundlesimpl` package stays readable). Infrastructure hooks go where they belong (`pkg/infra/log` for the log
ring buffer and runtime levels, `pkg/infra/httpclient/httpclientprovider` for exchange recording). The frontend
extends `public/app/features/support-bundles/`. No new top-level projects, apps or plugins.

## Phase 0: Research (complete)

[research.md](./research.md) records 17 decisions. The most consequential:

- R2: keep `kv_store` bundle storage, with legacy bundles counted as instance-wide.
- R3: one `canAccessBundle` helper, with `server_admin_only` layered on top of RBAC.
- R5: recorder middleware for core data sources, with an honest "unavailable" result and a network probe for external
  plugins.
- R6: dial-time SSRF enforcement.
- R8: SQL-polled overrides with a heartbeat-based restart rule that reconciles FR-032 with the HA edge case.
- R10: tokens in the URL fragment and a header, never in paths.
- R11: JCS plus Ed25519, and an `active_key` unique index for FR-037.

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): entities, tables, validation and state machines.
- [contracts/support-bundles-api.md](./contracts/support-bundles-api.md): authenticated bundle API (existing plus new routes).
- [contracts/share-links-api.md](./contracts/share-links-api.md): share link management and anonymous access.
- [contracts/recipes-api.md](./contracts/recipes-api.md): recipe verify, apply, stop and runs; publisher CRUD.
- [contracts/recipe-document.md](./contracts/recipe-document.md): recipe schema, signing, error codes.
- [contracts/bundle-files.md](./contracts/bundle-files.md): archive layout, HAR profile, file serving, cURL.
- [contracts/configuration.md](./contracts/configuration.md): ini keys and defaults.
- [contracts/go-interfaces.md](./contracts/go-interfaces.md): collector, log and httpclient Go contracts.
- [quickstart.md](./quickstart.md): validation guide.

Agent context: the repository's `AGENTS.md`/`CLAUDE.md` are maintained by hand and have no Spec Kit marker section, so
no agent-context update was made.

## Requirement traceability

| Requirements | Design element |
|---|---|
| FR-001–FR-003, FR-007, FR-008 | R2, R3; `access.go`; bundle API contract |
| FR-004, FR-005, FR-009 | R4; collector table in data-model §2 |
| FR-006 | `CreateBundleRequest` (old shape still valid) |
| FR-010–FR-015 | R5, R6, R9; `connectivity/`; bundle-files contract |
| FR-016, FR-017 | R7; `pkg/infra/log/ringbuffer.go`; `server_log_collector.go` |
| FR-018–FR-020 | R9, R13; viewer components |
| FR-021–FR-028 | R10, R12; share contract; `support_bundle_share` |
| FR-029–FR-037 | R8, R11; recipe contracts; `support_recipe_run`, `support_log_level_override` |
| FR-038–FR-040 | R11; `support_recipe_publisher`; publishers API |
| FR-041–FR-044 | R3; `models.go` |
| FR-045, FR-046 | R12, R14 |
| FR-047, FR-048 | R1, R17; no new dependencies |

## Risks and follow-ups

- **External plugins' HTTP traffic cannot be captured** in this release (R5). Mitigation: health check result plus a
  network probe, with the summary saying so clearly. Follow-up: plugin SDK support for streaming recorded exchanges.
- **The built-in Grafana Labs Support public key** has to be provided by Support before 13.5 public preview (R11).
  Release dependency.
- **Bundles stay in memory and in `kv_store`**, as today. Large connectivity outputs are bounded (64 KB per body,
  10 endpoints, data sources at 5 concurrent). Moving bundle blobs out of `kv_store` is out of scope.
- **Proxy-resolved destinations** could reach a different IP than the one pre-checked (R6). This is documented, and the
  operator controls the proxy.
- **Pre-existing bug**: `Service.Run` runs the cleanup only twice. It is fixed as part of R12 because FR-026 depends on
  it.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate violations. Recorded for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| 4 new SQL tables, while bundles stay in `kv_store` | Token-hash lookup, active-count limits, per-org uniqueness, HA-shared overrides and scheduling, org deletion cleanup | Storing them in `kv_store` JSON allows no unique constraints and no transactional count check, and would need full scans for token lookups |
| Runtime log level overrides in `pkg/infra/log` (separate module) | FR-032 requires changes with no restart | Re-reading ini at runtime would affect every logger and needs file edits, which is exactly what the feature avoids |
| Recorder middleware in the shared HTTP client provider | The only way to capture what core data sources actually send (FR-010, FR-011) | Replaying requests separately would not show the real exchange and would need raw credentials |
