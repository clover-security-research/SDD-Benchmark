# Implementation Plan: Support Center — self-service support bundles, connectivity checks, share links and diagnostic recipes

**Branch**: `001-support-center` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Org admins get a support page for their own org (bundles, connectivity check, log excerpt, browser viewer, share links, signed diagnostic recipes), while the existing server admin page keeps working unchanged. Everything is behind the `grafana.supportCenter` toggle.

Technical approach, in one paragraph: extend the existing `pkg/services/supportbundles` service rather than build a parallel one. Bundles stay in `kv_store`, partitioned by org, so pre-upgrade bundles are instance-wide with no migration and an org lookup cannot reach another org's partition. Every operation on a bundle goes through one access-checked lookup. Collectors gain a scope and receive the bundle's org through the context. Two new collectors are added: a server log excerpt backed by an in-memory ring in `pkg/infra/log`, and a connectivity check that reuses and extends the existing HAR capture with credential masking and a body limit, plus a dedicated prober for additional endpoints that enforces destination rules at connection time. All files pass one redaction step before archiving. Share links, org publishers, recipe runs and temporary log levels live in four new SQL tables; servers in an HA install converge by polling that database. The frontend adds org and server admin pages, a shared bundle viewer and an anonymous share page under `public/app/features/support-bundles`.

Decisions and their reasons are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (backend, `go.mod`); TypeScript 6 with React 19.2 (frontend); Node.js 26.13 (`.nvmrc`)

**Primary Dependencies**: Backend — Wire DI, Grafana RBAC (`pkg/services/accesscontrol`), `kvstore`, `sqlstore` migrator, `grafana-plugin-sdk-go` (plugin client, HTTP client middleware), `github.com/chromedp/cdproto/har`, `filippo.io/age`, `golang.org/x/time/rate`, standard library `crypto/ed25519`, `net/http/httptrace`. Frontend — `@grafana/ui`, `@grafana/runtime`, `@grafana/i18n`, Redux Toolkit with RTK Query, Emotion through `useStyles2`. No new third-party dependency in either.

**Storage**: Grafana's SQL database (SQLite, PostgreSQL, MySQL). Bundles and archives in the existing `kv_store` table; four new tables (`support_bundle_share`, `support_trusted_publisher`, `support_recipe_run`, `support_log_level_override`). Log excerpt in memory only.

**Testing**: `go test` with testify, `testing/synctest` for time-dependent logic, `TestIntegration*` for SQL stores across the database matrix; Jest with React Testing Library; Playwright for end-to-end flows.

**Target Platform**: Grafana server on Linux, macOS and Windows, single server with SQLite or HA with a shared database; current evergreen browsers.

**Project Type**: Web application — Go backend and React frontend in one monorepo, delivered as separate backend and frontend pull requests.

**Performance Goals**: Default org bundle with 20 reachable data sources complete in under 1 minute (SC-001); log-level changes and their end effective on every server within 1 minute (SC-009, 15-second poll); revoked links refused on the next request (SC-007); list requests do not load archives.

**Constraints**: No new external dependency (FR-044); existing request and response formats unchanged apart from added fields (FR-007, SC-011); toggle off means today's behaviour (FR-043); no cross-org access (SC-005); no usable credential in any bundle (SC-006); bundle content never rendered as a page (FR-020); log ring bounded by `server_log_lines` (at most 50,000 lines); recorded bodies limited to 64 KB.

**Scale/Scope**: Instances with hundreds of orgs (the lead design partner hosts 140); a few bundles per org at a time with 72-hour retention; bundles from kilobytes to tens of megabytes; up to 3 active links per bundle; 7 user stories, 46 functional requirements; roughly 9 new HTTP route groups, 4 tables, 2 collectors, 6 frontend pages.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so there are no constitution gates to evaluate. In its place, the gates below are taken from the repository's own rules in `AGENTS.md`, which bind all work in this repository.

| Gate (source: `AGENTS.md`) | Before research | After design | How the design meets it |
|----------------------------|-----------------|--------------|-------------------------|
| Follow existing patterns in the surrounding code | PASS | PASS | Extends the existing service, collector registry, fixed roles, `kvstore` and migrator; RTK Query, `useStyles2`, function components on the frontend |
| Write tests for new functionality; `testing/synctest` for time; frontend testing strategy | PASS | PASS | Research R23; each new package has tests; time-based logic is designed around an injectable clock |
| Keep changes focused; avoid over-engineering | PASS | PASS | No new service boundary, no new dependency, no broadcast mechanism; four small tables. See Complexity Tracking for the two additions that go beyond the specification's list |
| Separate pull requests for frontend and backend | PASS | PASS | Delivery order below alternates backend and frontend slices |
| Security: prevent XSS, injection | PASS | PASS | Bundle content served as `text/plain` with `nosniff` and a sandbox policy and rendered as text (R14); parameterised SQL through the session API; no shell; destination rules for outbound requests (R13); strict recipe decoding (R16) |
| Comments explain why only; no links in code comments | PASS | PASS | Applies at implementation |
| Wire, feature toggle, swagger and i18n generation | PASS | PASS | `make gen-go`, `make gen-feature-toggles`, `make swagger-gen`, `make i18n-extract` are listed per slice |
| Metrics follow `contribute/backend/instrumentation.md` | PASS | PASS | Two metrics, full names, injected registerer, bounded labels (R22) |
| Backend test classification | PASS | PASS | Only the SQL store tests are `TestIntegration*` |
| Human approval before `git push` | PASS | PASS | Nothing in this plan pushes |

No violations. The post-design re-check found nothing new: the design adds no project, service or dependency beyond what was foreseen before research.

**Open review item, not a gate failure**: the specification asks for product-owner review of four departures from the PRD before planning. Nobody was available; the plan implements the specification as written and lists what to confirm in [research.md](./research.md#decisions-to-confirm).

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
│   ├── bundle-files.md
│   ├── recipe-format.md
│   └── configuration-and-access.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/
├── infra/
│   ├── log/
│   │   ├── log.go                         # CHANGE: ring sink in initialize(); level overrides in New() and initialize()
│   │   ├── ring.go                        # NEW: bounded ring of recent lines with org attribution
│   │   └── overrides.go                   # NEW: SetLevelOverrides, "more verbose only" rule
│   └── httpclient/harcapture/
│       └── harcapture.go                  # CHANGE: options — body limit, redactor, connection and TLS details
├── middleware/
│   ├── loggermw/logger.go                 # CHANGE: mask share-link paths and referers
│   └── request_tracing.go                 # CHANGE: mask share-link paths in span attributes
├── api/
│   ├── dtos/frontend_settings.go          # CHANGE: supportCenter settings
│   └── frontendsettings/frontendsettings.go
├── setting/                               # CHANGE: typed [support_bundles] settings
├── services/
│   ├── featuremgmt/registry.go            # CHANGE: grafana.supportCenter (+ generated files)
│   ├── navtree/navtreeimpl/               # CHANGE: Support under Administration and Server admin
│   ├── org/orgimpl/store.go               # CHANGE: delete new tables' rows with the org
│   ├── sqlstore/migrations/
│   │   ├── supportcenter_mig.go           # NEW: four tables
│   │   └── migrations.go                  # CHANGE: register them
│   ├── pluginsintegration/clientmiddleware/
│   │   └── http_capture_middleware.go     # CHANGE: capture during CheckHealth
│   ├── folder/folderimpl/folder.go        # CHANGE: collector scope; limit to the bundle's org
│   └── supportbundles/
│       ├── interface.go                   # CHANGE: Collector.Scope, ItemsFn, BundleContext, Bundle fields
│       ├── bundleregistry/                # unchanged
│       ├── supportbundlesimpl/
│       │   ├── api.go                     # CHANGE: scope handling, files, share routes
│       │   ├── access.go                  # NEW: resolveAccess, getForCaller (the only path to a bundle)
│       │   ├── models.go                  # CHANGE: actions, roles, grants
│       │   ├── service.go                 # CHANGE: Create command, cleanup, usage statistics, metrics, audit lines
│       │   ├── service_bundle.go          # CHANGE: BundleContext, ItemsFn, redaction step before compress
│       │   ├── store.go                   # CHANGE: org partitions, separate archive namespace, legacy read
│       │   ├── collectors.go              # CHANGE: scopes; plugins limited to the org; basic adds built_by
│       │   ├── serverlog_collector.go     # NEW
│       │   └── viewer.go                  # NEW: list and extract archive entries
│       ├── redact/                        # NEW: file redaction step; HAR credential masking
│       ├── connectivity/                  # NEW: collector, health-check runner, endpoint prober, destination policy, summary
│       ├── sharelinks/                    # NEW: store, service, public routes, rate limit, MaskPath
│       └── recipes/                       # NEW: envelope and strict decoding, verification, publishers store and API,
│                                          #      runs store and API, bundle-step scheduler, override reconciler
└── server/                                # CHANGE: Wire sets for the new services (make gen-go)

conf/defaults.ini, conf/sample.ini         # CHANGE: new [support_bundles] keys

public/app/
├── features/support-bundles/
│   ├── SupportBundles.tsx, SupportBundlesCreate.tsx, state/   # existing; kept for the toggle-off path
│   ├── api/supportCenterApi.ts            # NEW: RTK Query endpoints
│   ├── pages/                             # NEW: OrgSupportPage, AdminSupportPage, NewBundlePage, BundleViewerPage,
│   │                                      #      RecipesPage, TrustedPublishersPage, SharedBundlePage
│   ├── components/                        # NEW: BundleList, CollectorPicker, ConnectivityFields, ShareLinks,
│   │                                      #      RecipePreview, RecipeRunCard, PublisherList
│   ├── viewer/                            # NEW: BundleViewer, FileList, TextFileView, HarView, HarEntryDetail,
│   │                                      #      ConnectivitySummaryTable
│   └── utils/                             # NEW: curl.ts (Copy as cURL), har.ts, recipeSentences.ts
├── routes/routes.tsx                      # CHANGE: new routes, chromeless anonymous share route, redirects
├── types/accessControl.ts                 # CHANGE: new actions
└── types/supportBundles.ts                # CHANGE: new fields and types

public/locales/en-US/grafana.json          # CHANGE: via make i18n-extract
e2e-playwright/support-center-suite/       # NEW
docs/sources/                              # CHANGE: operator settings, destination rules, permissions, recipes
```

**Structure Decision**: Web application inside the existing monorepo. Backend work stays in the domain package `pkg/services/supportbundles` (owner: identity and access team), with three sub-packages for the separable concerns and small, generic additions to `pkg/infra/log` and `pkg/infra/httpclient/harcapture`. Frontend work stays in `public/app/features/support-bundles`. No new Go module, app or workspace package is created.

## Design

Detail is in the Phase 0 and Phase 1 documents; this section says how the parts fit and where each requirement lands.

### Request flow for a bundle

```text
POST /api/support-bundles
  → authorize(support.bundles:create)
  → resolveAccess(caller)              {orgID, instance}
  → decide scope, validate collectors, data sources, endpoints      (reject → 400/403, nothing created)
  → store.Create in partition orgID or 0
  → goroutine: for each collector in scope: Fn / ItemsFn with BundleContext
              → redact.File for every item
              → compress → encrypt if public_keys → store archive, size, state
```

Recipe bundle steps enter at "decide scope" with the applier's identity, so they pass the same checks.

### Requirement coverage

| Requirements | Where |
|--------------|-------|
| FR-001, FR-002, FR-006, FR-041 | `models.go` roles and grants; navtree; frontend pages |
| FR-003, FR-008, FR-009 | `interface.go` scope; collectors read `BundleContext` |
| FR-004, FR-007, FR-038 | scope decision in `service.Create` (one function for HTTP and recipes) |
| FR-005 | `access.go`; isolation matrix test |
| FR-010, FR-011 | `store.go` defaults for old records; new record fields |
| FR-012, FR-022 | `connectivity/` collector and summary; `harcapture` options; `CheckHealth` capture |
| FR-013, FR-014 | `redact/` HAR masking; `utils/curl.ts` |
| FR-015, FR-021 | `connectivity/prober.go`, `policy.go` |
| FR-016 | `pkg/infra/log/ring.go`; `serverlog_collector.go` |
| FR-017 | `sharelinks.MaskPath` in logger and tracing middleware and in the ring |
| FR-018 | `redact.File` called from `service_bundle.go` |
| FR-019, FR-020, FR-023 | `viewer.go` response headers; frontend `viewer/` |
| FR-024 – FR-031 | `sharelinks/`; cleanup in `service.go` |
| FR-032 – FR-037 | `recipes/` verification, publishers |
| FR-036, FR-039, FR-040 | `recipes/` runs, scheduler, reconciler; `pkg/infra/log/overrides.go` |
| FR-042, FR-043 | `pkg/setting`, `conf/*.ini`, `featuremgmt/registry.go` |
| FR-044 | SQL-only shared state; conditional-update claims; polling |
| FR-045, FR-046 | audit lines, usage statistics and metrics in `service.go` |

### Delivery order

Each slice is one pull request, backend and frontend separate, and each leaves the product working with the toggle on or off. Slices follow the specification's priorities.

| # | Slice | Kind | Stories | Generation steps |
|---|-------|------|---------|------------------|
| 1 | Toggle, settings, actions and roles; org partitions and access-checked lookup; collector scope and org-limited collectors; scope decision on create; isolation matrix test | backend | US1, US2 | `make gen-feature-toggles`, `make swagger-gen` |
| 2 | Org and server admin pages, navigation, new bundle form, redirects from the old addresses | frontend | US1, US2 | `make i18n-extract` |
| 3 | Bundle-wide redaction step; log ring and server log collector; share-path masking | backend | US4 | — |
| 4 | `harcapture` options and masking; `CheckHealth` capture; connectivity collector, prober and destination policy; create-time validation | backend | US3 | `make swagger-gen` |
| 5 | File listing and extraction endpoints | backend | US4 | `make swagger-gen` |
| 6 | Bundle viewer, HAR view, Copy as cURL, connectivity table, connectivity fields in the form | frontend | US3, US4 | `make i18n-extract` |
| 7 | Share link table, service, public routes, rate limit, cleanup and retention rule, metrics | backend | US5 | `make gen-go`, `make swagger-gen` |
| 8 | Share dialog and link list; anonymous share page | frontend | US5 | `make i18n-extract` |
| 9 | Log-level overrides in `pkg/infra/log`; recipe format and verification; instance publishers; runs, scheduler, reconciler | backend | US6 | `make gen-go`, `make swagger-gen` |
| 10 | Recipes page and status card | frontend | US6 | `make i18n-extract` |
| 11 | Org publishers table and API, name and identifier rules | backend | US7 | `make swagger-gen` |
| 12 | Trusted publishers page | frontend | US7 | `make i18n-extract` |
| 13 | Usage statistics, documentation, Playwright suite, toggle stage raised to public preview | both, separate PRs | all | — |

The migration for all four tables ships in slice 7, so later slices add no schema changes; org deletion is updated in the same slice.

### Risks

| Risk | Mitigation |
|------|------------|
| A later handler fetches a bundle without the access check | The unchecked store method is unexported and used only by `access.go`; the matrix test enumerates registered routes and fails on one it does not know |
| A credential form the masking does not recognise | Three independent layers (name, known value, shape) plus the bundle-wide step; fixtures per authentication method; the viewer lets the admin inspect before sharing |
| Outbound proxy hides the real destination from the connection-time check | Resolution check before the request, operator rules on every hop, documented limitation (research R13) |
| Out-of-process plugins give no wire recording for health checks | Transport probe and health result now; full capture is a follow-up that needs plugin SDK support (research R10) |
| Large archives in `kv_store` | Archives are no longer loaded by list requests; size is recorded; behaviour for single downloads is as today |
| Built-in publisher key not delivered in time | The feature works with `recipe_publisher_keys`; no placeholder key is shipped (research R17) |
| Changing `pkg/infra/log`, which every package uses | The ring and overrides are additive; with no overrides and zero capacity the manager behaves as today; existing log tests stay unchanged |
| Custom roles lose instance-wide access when the toggle is turned on | Fails closed; upgrade note in documentation and release notes (research R4) |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no gate violations. Two additions go beyond what the specification lists and are recorded here so they are reviewed deliberately.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|-------------------------------------|
| A fourth fixed role and one extra action for instance access (the specification names three roles) | The existing actions are granted to every org admin, so something else must mean "may see instance-wide and other orgs' bundles" (FR-004, FR-005) | Checking `IsGrafanaAdmin` in code breaks `server_admin_only = false` and delegated custom roles |
| A recipe-created share link's token is held encrypted until it is displayed once (FR-025 says tokens are not stored) | FR-036 requires the link on the status card, but a delayed step runs with nobody there to see it | Not creating the link automatically satisfies FR-025 literally but not FR-036; it remains the fallback (research R20) |
