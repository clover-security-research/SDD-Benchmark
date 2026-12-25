# Implementation Plan: Support Center

**Branch**: `001-support-center` (no git branch created in this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

**Note**: Produced by the `/speckit-plan` workflow. Phase 0 output is [research.md](research.md). Phase 1 outputs are [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Summary

Support Center extends Grafana's existing support bundle feature (`pkg/services/supportbundles`) in four ways, all behind the `supportCenter` toggle:

1. **Organization scope.** Org admins create, list, download, share and delete bundles for their current org through a new `/api/org/support-bundles` family and an org Support page. Instance bundles keep the existing `/api/support-bundles` family and the renamed "Server admin → Support" page.
2. **Evidence capture.** Every bundle gets an in-memory server log excerpt (`server-log.txt`) and a connectivity check: a health check per data source plus up to 10 extra endpoints, each recorded as HTTP exchanges with redaction applied before storage.
3. **Sharing and viewing.** Share links are 256-bit random tokens stored as SHA-256 hashes, with a 3-link cap, revocation, 7-day expiry extended on download, and a public share page with no sign-in. A browser viewer shows files, recordings (with Copy as cURL) and the connectivity summary.
4. **Signed recipes.** Ed25519-signed recipes are verified against trusted publishers in their scope, then applied: bounded debug logging that reverts on a timer or Stop now, extra endpoints and collectors, and a delayed bundle with optional share link.

Technical approach (see research.md): bundle archives stay in the existing KV store; share links, publishers, recipes and logging overrides move into SQL tables with migrations, so HA installs work with no new service (FR-049). One 10-second reconciler per replica applies logging overrides, runs due recipe bundle steps and enforces expiry. Recipe logging changes are coordinated through the shared table, which gives every replica the same change within a bounded delay (FR-041).

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`) for the backend; TypeScript with React for the frontend (versions pinned in `package.json` and `.nvmrc`)

**Primary Dependencies**: Existing: `pkg/services/supportbundles` and its registry, `pkg/infra/kvstore`, `pkg/services/sqlstore` and migrations, `pkg/services/accesscontrol` (fixed roles and actions), `pkg/infra/httpclient` (outbound HTTP, as used by alert notifications), the plugin health-check path, `pkg/setting` (`RedactedValue`), `filippo.io/age` (already used for encryption), Grafana frontend stack (RTK Query, Emotion, `@grafana/ui`, `@grafana/runtime`). New, standard library only: `crypto/ed25519`, `crypto/sha256`, `crypto/rand`. No new third-party dependency is planned (research R8 rejects a JCS library).

**Storage**: Bundle metadata and `.tar.gz` archive in the existing KV store (namespace `supportbundle`, extended JSON, research R1). New SQL tables via `pkg/services/sqlstore/migrations/`: `support_bundle_share_link`, `support_recipe_publisher`, `support_recipe_applied`, `support_logging_override` (data-model.md). Works on SQLite, MySQL and PostgreSQL, the three backends the repo tests.

**Testing**: Go: `go test` unit tests in `pkg/services/supportbundles/...` and the new packages, with `testing/synctest` for every time-based behavior (reconciler, timeouts, expiry, lease claims). SQL-dependent tests use the `TestIntegration*` naming and the matrix from `contribute/backend/style-guide.md#integration-tests`. Frontend: Jest and React Testing Library per the `frontend-testing-strategy` skill. Playwright E2E for the org flow, share link flow and recipe apply, per the same skill.

**Target Platform**: Linux server (single node and multi-replica HA). Browsers: current Grafana-supported browsers. Share page is public and must render without any signed-in state.

**Project Type**: Web service (Go HTTP API and background reconciler) plus a React single-page application and one public page.

**Performance Goals**:
- Default org bundle (basic, server log, connectivity for every data source, no extra endpoints) completes in under 60 seconds at the 95th percentile on a typical instance (SC-001). Connectivity runs data source checks with bounded concurrency (4) and extra endpoints with bounded concurrency (4).
- Share page file list and summary load within 2 seconds for an archive up to the existing size bound; the archive is read once per request and not kept decompressed in memory.
- Logging override changes reach every replica within 10 seconds (reconciler tick, FR-041).

**Constraints**:
- No new external service (FR-049).
- Redaction is applied before anything is stored (FR-017); the cURL export and viewer never see unredacted data.
- Share token is never stored, logged or sent in a query string; share responses carry `Cache-Control: no-store` and `Referrer-Policy: no-referrer` (research R2, R11).
- Recipe logging is process-wide (spec Assumptions): every change is bounded to 1440 minutes and reverts automatically.
- Toggle off must leave existing behavior unchanged (FR-047).
- Extra endpoint checks reach private addresses by design (spec Assumptions); bounded by 10 URLs, 15-second timeout and http/https only.

**Scale/Scope**: Per bundle: at most 10 extra endpoints, one recording per data source, at most 3 active share links, log excerpt of 2000 lines by default. Per instance: tens of orgs, hundreds of data sources, a few thousand bundles inside the 72-hour retention window. Frontend: 3 new pages (org Support, org Recipes, public share), 1 renamed page, and the viewer components.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it contains placeholder principles (`[PRINCIPLE_1_NAME]` and so on) and no ratified rules, so no constitutional gate can be evaluated. Per the plan workflow, the repository's enforced rules in `AGENTS.md` and the nested AGENTS files are applied as the gates instead:

| Gate (source) | Status | How the plan satisfies it |
|---|---|---|
| Follow existing patterns (`AGENTS.md` Principles) | PASS | Extends `supportbundlesimpl`; reuses the registry, KV store, access control, `httpclient`, `RedactedValue` |
| Tests for new functionality (`AGENTS.md`) | PASS (planned) | Unit and integration tests listed in Technical Context; `synctest` for time behavior |
| `synctest` over sleeps (`AGENTS.md`, Go) | PASS (planned) | Reconciler, timeout, expiry and lease tests use `testing/synctest` |
| Frontend tests per `frontend-testing-strategy` (`AGENTS.md`) | PASS (planned) | Jest and RTL, Playwright E2E for critical flows |
| Keep changes focused; avoid over-engineering (`AGENTS.md`) | PASS with justification | See Complexity Tracking; each new component is required by a spec FR |
| Separate PRs for frontend and backend (`AGENTS.md`) | PASS (planned) | Backend PR (Go + migrations + toggle) and frontend PR, sequenced; see Phasing |
| Security: XSS, SQL injection, command injection (`AGENTS.md`) | PASS (planned) | Recorded text rendered as text nodes only; all SQL parameterized; no shell execution anywhere in the feature |
| Security issues reported via the security page, not in this repo (`AGENTS.md`) | N/A | Not a security report |
| Metrics review against `contribute/backend/instrumentation.md` (`AGENTS.md` Code Review Rules) | PASS (planned) | Label set limited to `scope`, `publisher_type` and bounded collector UIDs; no org, user or UID labels; naming verified before implementation (research R12) |
| No comments unless they explain why; no links in code comments (`AGENTS.md` Comments) | PASS (planned) | Applied in review |
| Human review before `git push` (`AGENTS.md` Human Review Gates) | PASS | No push in this step; implementation stops for review before any push |
| Backend changes that touch `pkg/storage/unified/` backward compatible (`AGENTS.md`) | N/A | No unified storage change |
| Wire DI regenerated after service init changes (`AGENTS.md`) | PLANNED | `make gen-go` after changing `ProvideService` arguments (new dependencies: SQL store, HTTP client provider) |
| Feature toggle generated (`AGENTS.md`) | PLANNED | `make gen-feature-toggles` after registering `supportCenter` |
| Migrations tested on SQL matrix (`AGENTS.md`) | PLANNED | `make devenv sources=postgres_tests,mysql_tests` then `make test-go-integration-postgres` |

**Initial gate result**: No unjustified violations. Two risks are recorded in Complexity Tracking and research.md, not hidden by the gate: the out-of-process plugin capture limit (R6) and the public publisher key input (R9).

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── http-api.md          # HTTP endpoints (instance, org, public share)
│   ├── bundle-archive.md    # Archive file layout and recording schema
│   └── recipe-format.md     # Signed recipe envelope and verification order
├── checklists/
│   └── requirements.md      # Spec quality checklist (input)
└── tasks.md                 # Phase 2 output (/speckit-tasks; NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/featuremgmt/
└── registry.go                       # + supportCenter toggle (public preview, default off)
                                      # toggles_gen.* regenerated by make gen-feature-toggles

pkg/services/supportbundles/
├── interface.go                      # + Collector.Scope (organization | instance)
├── bundleregistry/                   # unchanged
└── supportbundlesimpl/
    ├── service.go                    # + new deps via ProvideService; Run loop gains reconciler tick
    ├── api.go                        # existing instance routes; + share-link, files, recipe routes
    ├── api_org.go                    # NEW: /api/org/support-bundles family (org from context)
    ├── api_public.go                 # NEW: /api/public/support-bundles/share/:token family
    ├── api_recipes.go                # NEW: recipe verify, apply, applied list, stop
    ├── api_publishers.go             # NEW: publisher CRUD (instance and org)
    ├── models.go                     # + actions support.bundles:share, support.publishers:manage;
    │                                 #   org-scoped fixed roles granted to org Admin
    ├── service_bundle.go             # + org id, scope, connectivity and server-log collectors
    ├── store.go                      # KV bundle store; + org filtering and scope fields
    ├── store_share.go                # NEW: share link SQL store (transactional 3-link cap, hash lookup)
    ├── store_recipe.go               # NEW: publisher, applied recipe, logging override SQL store
    ├── collectors_server_log.go      # NEW: server-log collector (reads in-memory buffer)
    ├── connectivity.go               # NEW: datasource health checks + extra endpoints, recording
    ├── connectivity_transport.go     # NEW: recording RoundTripper (request as sent, redaction)
    ├── redact.go                     # NEW: header/body/log-line redaction on top of RedactedValue
    ├── recipe_verify.go              # NEW: envelope parse, canonical JSON, Ed25519, key id, expiry
    ├── recipe_steps.go               # NEW: step validation and limits
    ├── publishers_builtin.go         # NEW: built-in Grafana Labs Support key (R9 input needed)
    ├── share.go                      # NEW: token generation, hashing, expiry extension
    ├── reconciler.go                 # NEW: 10s loop: logging overrides, due recipe bundles, share cleanup
    ├── logging_levels.go             # NEW: per-logger level control (R5; may live in pkg/infra/log)
    ├── metrics.go                    # NEW: histogram, counters (R12)
    └── *_test.go                     # unit tests; TestIntegration* for SQL stores

pkg/infra/log/
├── log.go                            # + attach ring buffer handler when toggle on (R4)
└── ringbuffer.go                     # NEW: bounded in-memory handler for the server-log excerpt (R4)
                                      # + per-name level registry if the existing API lacks one (R5)

pkg/services/sqlstore/migrations/
└── support_center_migration.go       # NEW: four tables and indexes (data-model.md)

pkg/setting/
└── setting_support_bundles.go        # NEW config keys read from [support_bundles]:
                                      #   log_excerpt_lines (2000), share_link_ttl (168h),
                                      #   recipe_max_duration (1440m), extra_endpoint_max (10)
                                      # + defaults in conf/defaults.ini [support_bundles]

pkg/api/dtos/frontend_settings.go     # + supportCenterEnabled flag for the frontend
pkg/server/bootstrap/wire/           # regenerated by make gen-go

public/app/features/support-bundles/
├── SupportBundles.tsx                # existing server admin page; renamed "Server admin → Support"
├── SupportBundlesCreate.tsx          # existing; unchanged behavior
├── org/                              # NEW: organization Support page
│   ├── OrgSupportBundles.tsx         # list with state, creator, size, expiry, share status
│   ├── OrgCreateBundle.tsx           # default collectors, extra endpoints (max 10, http/https)
│   ├── ShareLinksPanel.tsx           # create (show once), list, revoke
│   └── api.ts                        # RTK Query endpoints for /api/org and /api/support-bundles
├── recipes/                          # NEW: Recipes page (org and server admin variants)
│   ├── RecipesPage.tsx               # paste or upload, verify badge, steps, apply
│   ├── AppliedRecipesPanel.tsx       # countdowns per logging step, Stop now
│   └── recipes.api.ts
├── publishers/                       # NEW: publishers management (org and server admin)
│   └── PublishersPage.tsx            # list (built-in shown, not removable), add, remove
├── viewer/                           # NEW: bundle viewer
│   ├── BundleViewer.tsx              # file tree and text view (JSON, logs)
│   ├── RecordingView.tsx             # request list, detail pane, Copy as cURL
│   ├── ConnectivitySummary.tsx       # table: pass/fail, status, DNS, address, latency, cert expiry
│   └── curl.ts                       # builds cURL from recorded method, URL and headers
└── share/                            # NEW: public share page (no sign-in)
    └── SharePage.tsx

public/app/routes/routes.tsx          # + org Support, Recipes, Publishers routes
                                      # + public /support-bundles/share/:token route
                                      # all gated by config.featureToggles.supportCenter

public/app/types/supportBundles.ts    # + types for scope, share links, recipes, recordings
public/app/types/accessControl.ts     # + ActionSupportBundlesShare, ActionSupportPublishersManage

public/app/core/navtree/sections/help.navEntry.ts  # org Support entry; server admin entry renamed

e2e/ or public/e2e/                   # Playwright flows: org bundle, share, recipe apply
```

**Structure Decision**: Extend the existing `supportbundlesimpl` package rather than creating a new service, because the bundle lifecycle, collector registry, KV store, access control and `Run` loop already live there and the spec says "reuse" for each. New files are split by responsibility inside the package (`api_*`, `store_*`, `recipe_*`, `connectivity*`, `redact.go`, `reconciler.go`). The one shared-infrastructure addition is a ring-buffer log handler and an optional logger-level registry in `pkg/infra/log`, because only the logging package can capture all server log output (R4, R5). The frontend stays in `public/app/features/support-bundles/`, with the existing instance pages left in place and new code grouped by page.

**Phasing and PRs** (AGENTS.md: separate frontend and backend PRs):
1. Backend PR A: toggle, migrations, org scope and fields, org routes, share links and public share API, redaction, server-log excerpt, connectivity recording, metrics, logs. Tests and `make gen-go`, `make gen-feature-toggles`.
2. Backend PR B: recipes (verify, steps, apply), publishers, logging overrides and reconciler, recipe bundle steps. Depends on A's migrations.
3. Frontend PR C: org page, share page, viewer, cURL export. Depends on A's API.
4. Frontend PR D: recipes and publishers pages, server admin rename. Depends on B's API.

Blocked items (research R6 out-of-process capture decision, R9 built-in publisher key) do not block PR A except where noted in research.md.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

The constitution is unfilled, so there are no constitutional violations. The table below records the non-trivial design choices, since AGENTS.md asks that complexity be justified.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two storage layers (KV for bundles, SQL for share links, publishers, recipes, overrides) | Share links need an atomic 3-link cap, hash lookup and revocation (FR-024, FR-025, FR-026); recipes and overrides must be visible to every replica (FR-041) | Everything in KV: no transactional count, no indexed token lookup; scanning all bundles per share request is O(n) and racy. Keeping bundles in KV avoids migrating existing data (FR-048) |
| Poll-based reconciler (10 s) for logging overrides and due recipe bundles | Converges every replica within a bounded delay with no new service (FR-041, FR-049); survives replica restarts through leases (R10) | Publishing changes on an in-process bus: does not cross replicas. A cluster coordination service: a new external dependency, forbidden by FR-049 |
| Restart rule `applied_at >= replica.startedAt` for overrides | Restart cancels overrides on that replica only (FR-040) without per-replica state rows | Storing per-replica override rows: more writes and cleanup for the same result |
| Two route families (instance and org) | Keeps the instance API byte-compatible (FR-005, SC-008) and makes the org scope check explicit (cross-org risk) | One family with a scope parameter: the scope check is easy to omit, which is the main cross-org risk |
| Own connectivity recording JSON instead of HAR | Must carry `coverage`, redaction metadata and the 64 KiB body cap (FR-009, FR-021) | HAR 1.2: no place for coverage or redaction markers without extensions |
| Recipe canonical JSON as a restricted grammar, no JCS dependency | Signed bytes must be deterministic (FR-034) with no new dependency | RFC 8785 library: new dependency for a narrow grammar |

**Risks carried forward (not resolved by this plan, need a decision before public preview)**:

1. **Out-of-process datasource HTTP capture (research R6).** Plugin processes make their own HTTP calls, which Grafana does not see. FR-008/FR-009 and SC-003 assume full capture. This plan ships recordings with `coverage: grafana-side` and a visible notice, which keeps the feature honest but does not meet "every outgoing HTTP exchange" for out-of-process plugins. Owner decision needed.
2. **Built-in publisher key (research R9).** The Grafana Labs Support public key must come from the support team. Until it is provided the built-in publisher is inactive and fails closed.
3. **Spec Assumptions flagged for security review** (already listed in the spec): process-wide recipe logging, org bundles containing instance-level content, and private-address extra endpoints. The plan adds no further mitigation beyond the spec's bounds.
4. **Unverified existing APIs** (research "Verify" items): log handler attachment, logger-level setter, plugin transport hook, `RedactedValue` pattern set, the background scheduler. Each has a task that confirms it before dependent work starts.
