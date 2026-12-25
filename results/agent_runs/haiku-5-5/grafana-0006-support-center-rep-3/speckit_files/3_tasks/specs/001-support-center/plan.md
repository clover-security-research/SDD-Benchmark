# Implementation Plan: Support Center

**Branch**: `001-support-center` (name only; no git branch is created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Support Center extends the existing support-bundle feature (`pkg/services/supportbundles`, `public/app/features/support-bundles`) so that organization administrators can create, view, share and delete bundles for their own organization, and so that support engineers can open a share link without a Grafana account. Bundles gain four always-on or opt-in collectors: a recent server-log excerpt from an in-memory buffer, and a connectivity collector that records the HTTP exchanges of each data source health check plus up to 10 extra endpoints as HAR files. Support can send a signed, expiring recipe whose `log_level`, `endpoint`, `collector` and `bundle` steps are verified against Ed25519 publisher keys and applied on every replica.

Technical approach (details and alternatives in [research.md](./research.md)):

- Keep bundle archives and metadata in the existing KV store (`supportbundle` namespace) and add an `organization_id` field defaulting to 0, so existing bundles become instance-wide with no migration (FR-040).
- Put the state that needs uniqueness, limits or cross-replica coordination in new SQL tables created by sqlstore migrations: share links, publishers, recipe runs and log-level overrides.
- Redact every file in one place inside the bundle writer, before compression and encryption (FR-014).
- Reuse the existing `harcapture` context buffer and the diagnostics path for health-check HAR capture; use the shared `httpclient.Provider` for extra endpoints.
- Add a runtime per-logger override to `pkg/infra/log`, applied and reverted by a reconciler that every replica runs against the SQL table, so no restart and no settings sync is needed.
- Gate everything behind the `supportCenter` feature toggle (FR-038) and ship the backend and frontend as separate PRs (AGENTS.md).

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`) for the backend; TypeScript 5 / React 18 function components for the frontend (Node version pinned in `.nvmrc`).

**Primary Dependencies**: Existing only. Backend: Wire DI, `pkg/infra/httpclient` (`httpclient.Provider`), `pkg/infra/httpclient/harcapture`, `grafana-plugin-sdk-go` (v0.300.0, HAR capture through `__har__` frames), `prometheus/client_golang` via `promauto.With(reg)`, `filippo.io/age` (already used for bundle encryption), Go standard library `crypto/ed25519`, `crypto/sha256`, `crypto/rand`. Frontend: RTK Query for new data fetching, Emotion via `useStyles2`, `@grafana/ui`, `@grafana/e2e-selectors`, React Testing Library. No new third-party module is planned. JSON canonicalisation for recipe signatures uses a small in-repo encoder (see research R-07), because `go.mod` has no RFC 8785 library.

**Storage**: Existing KV store (namespace `supportbundle`) for bundle archives and metadata, unchanged in shape apart from an `organization_id` field. New tables via sqlstore migrations in `pkg/services/sqlstore/migrations/`: `support_bundle_share_link`, `support_recipe_publisher`, `support_recipe_run`, `support_log_level_override`. Full schema in [data-model.md](./data-model.md).

**Testing**: Backend: `go test` with `testify`; `testing/synctest` for every time-based assertion (15 s endpoint timeout, 15 s reconciler cadence, 1-minute restore bound); `TestIntegration*` for the SQL-backed stores so they run in the SQLite/MySQL/Postgres matrix; redaction table tests in the bundle package. Frontend: Jest + React Testing Library per `frontend-testing-strategy`; `panel-testing-strategy` does not apply, but the HAR viewer reuses no panel code. E2E: Playwright for org-admin flow, anonymous share-page flow and the recipe status card.

**Target Platform**: Grafana server (Linux, macOS for dev) on SQLite (default), MySQL and PostgreSQL; single-node and multi-replica deployments; Grafana Cloud stacks at public preview.

**Project Type**: Web service with embedded SPA (monorepo: Go backend in `pkg/`, React frontend in `public/app/`, shared packages in `packages/`). Not an `apps/` SDK app and not unified storage.

**Performance Goals**: Bundle creation completes within the existing 20-minute bundle timeout; typical bundles finish within a minute (SC-001). Endpoint checks run with bounded concurrency (5) so 10 endpoints at the 15-second timeout finish in about 30 seconds worst case, not 150. Log excerpt collection is in-memory and O(lines). Share-link access is one indexed lookup (SC-004).

**Constraints**: Each recorded body is truncated to 64 KB (FR-007). Log-level overrides are reverted within 1 minute of their end time (SC-006). Share links and bundles expire on time, checked at access, not only at cleanup (SC-005). A recipe is never applied if its signature, publisher or expiry fails (SC-007). No credential value may appear unmasked in any archive file (SC-008). Existing support-bundle API callers keep working (SC-009). Encrypted bundles never offer viewer or share (FR-016). Build must not change any existing collector output (spec Assumptions).

**Scale/Scope**: Bundles are kept 72 hours (longer while a link is active), so the live set is small: tens of bundles per org. At most 3 active links per bundle (FR-019), at most 10 extra endpoints (FR-009). Recipes: a handful per org. Log buffer: at most 10,000 lines (validation cap on `server_log_lines`), default 2,000.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles), so there are no constitution principles to check. The gates below are taken from `AGENTS.md`, the repository's governing guidance. This is recorded as a planning decision (research R-16), not a waiver.

| Gate (source) | Status | How the plan satisfies it |
|---|---|---|
| Follow existing patterns; keep changes focused (AGENTS.md Principles) | PASS | Extends `supportbundles`, `harcapture`, `httpclient`, `pkg/infra/log`; no new service layer for the API. |
| Tests for new functionality; `testing/synctest` over sleeps (AGENTS.md) | PASS (planned) | Test plan in Testing above and in [quickstart.md](./quickstart.md). |
| Frontend tests per `frontend-testing-strategy` (AGENTS.md) | PASS (planned) | Jest + RTL and Playwright, as above. |
| Separate PRs for frontend and backend (AGENTS.md) | PASS | Two PRs. Backend first; frontend depends only on [contracts/support-bundles-api.md](./contracts/support-bundles-api.md). |
| Security: XSS, SQL injection, command injection (AGENTS.md) | PASS (planned) | Parameterised SQL only. HAR and log text rendered as text, never HTML. Recipe content is data, never executed. Share token is 32 random bytes, stored as SHA-256 hash. |
| Security issues reported privately (AGENTS.md) | N/A | Not a vulnerability report. The recipe SSRF trade-off from the spec goes to the security review, not this repository. |
| Metrics follow `contribute/backend/instrumentation.md`: registration, duplicates, label cardinality (AGENTS.md Code Review Rules) | PASS (planned) | Two metrics, both registered through the injected `prometheus.Registerer`. One label `scope` with 2 values. No label from user input. See R-12. |
| Wire DI regenerated after service init changes (AGENTS.md Commands) | PLANNED | `make gen-go` is needed because `ProvideService` gains a registerer and new dependencies. |
| Feature toggle via `pkg/services/featuremgmt`; `make gen-feature-toggles` (AGENTS.md) | PLANNED | `supportCenter` added to `registry.go`, then codegen (R-15). |
| Migrations under `pkg/services/sqlstore/migrations/`; test on Postgres and MySQL (AGENTS.md Key Notes) | PLANNED | New migration file; `TestIntegration*` store tests; `make test-go-integration-postgres`. |
| Backend test classification: `TestIntegration*` for SQL matrix (AGENTS.md) | PASS (planned) | SQL stores use `TestIntegration*`; pure logic (redaction, canonical JSON, signature, token) runs in the normal suite. |
| Unified storage compatibility rules (AGENTS.md) | N/A | The feature does not touch `pkg/storage/unified/`. |
| Comments only for non-obvious *why*; no links in comments (AGENTS.md) | PASS (planned) | Applies to all new code. |
| Human review before `git push` (AGENTS.md) | PASS | Nothing is pushed by this plan. |
| Documentation style in `docs/` (AGENTS.md, docs/AGENTS.md) | PLANNED | Config reference and a short user guide are part of the frontend/doc PR, not this plan step. |

**Result**: PASS. No gate is violated, so the Complexity Tracking table records only the deliberate design choices that add scope.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output: decisions R-01 to R-16
├── data-model.md                 # Phase 1 output: entities, SQL tables, KV fields
├── quickstart.md                 # Phase 1 output: validation guide
├── contracts/
│   ├── support-bundles-api.md    # HTTP API contract (org, instance, shared, recipes, publishers)
│   ├── recipe-format.md          # Signed recipe wire format, canonical form, verification
│   └── configuration.md          # [support_bundles] and feature toggle contract
├── checklists/
│   └── requirements.md           # Existing spec quality checklist
└── tasks.md                      # Phase 2 output (/speckit-tasks). NOT created by /speckit-plan.
```

### Source Code (repository root)

Backend (PR 1, Go):

```text
pkg/infra/log/
├── log.go                         # + SetLoggerLevelOverride / ClearLoggerLevelOverride on logManager (R-06)
└── logbuffer.go                   # NEW: bounded ring buffer of formatted lines at the active level (R-05)

pkg/infra/httpclient/harcapture/
└── harcapture.go                  # unchanged API; ToHAR output is redacted by the bundle writer, not here (R-02)

pkg/services/featuremgmt/
└── registry.go                    # + supportCenter toggle (generated files regenerated, R-15)

pkg/services/sqlstore/migrations/
└── support_center_mig.go          # NEW: four tables and indexes (data-model.md)

pkg/services/supportbundles/
├── interface.go                   # Collector gains Scope and AlwaysIncluded; Bundle gains OrganizationID, Scope, ShareLinks summary field handled by API layer only
├── bundleregistry/service.go      # unchanged behaviour; Collectors() returns scope metadata
├── redaction/                     # NEW: key-name masking, HAR header and query masking, text-line masking (R-02)
├── connectivity/                  # NEW: data-source health-check capture, extra endpoint fetcher, summary builder (R-03, R-04)
├── logexcerpt/                    # NEW: collector over the log buffer, replica identifier (R-05)
├── recipe/                        # NEW: recipe model, canonical JSON, Ed25519 verify, step validation, built-in key placeholder (R-07, R-08)
├── share/                         # NEW: token generation, hashing, link store, limits (R-09)
├── schedule/                      # NEW: reconciler loop for log overrides and due recipe bundle steps (R-06, R-07)
└── supportbundlesimpl/
    ├── service.go                 # ProvideService gains registerer, log buffer, httpclient provider, sql; registers new collectors; starts reconciler
    ├── service_bundle.go          # bundle() passes every file through redaction; checks scope/org; records metrics and logs
    ├── store.go                   # Bundle JSON gains organization_id (default 0); List filters by org in the API layer
    ├── api.go                     # Existing routes kept; new org-scoped, shared, recipe and publisher routes (contracts/)
    ├── api_org.go                 # NEW: org-scoped handlers that call the scope gate (R-09, R-10)
    ├── api_shared.go              # NEW: anonymous share handlers, token check, download counter
    ├── api_recipes.go             # NEW: paste, list, apply, stop, status for recipes
    ├── api_publishers.go          # NEW: list, add, remove publishers
    ├── access.go                  # NEW: fixed-role registrations and scope gate helpers (R-09)
    ├── metrics.go                 # NEW: histogram and counter, promauto.With(reg) (R-12)
    └── *_test.go                  # unit tests next to each file; *_integration_test.go with TestIntegration*

pkg/api/
└── dtos/frontend_settings.go      # + supportCenter-related frontend settings if any beyond existing supportBundlesEnabled

pkg/server/wire_core.go            # regenerated with make gen-go
pkg/server/bootstrap/wire/        # regenerated with make gen-go
conf/defaults.ini                  # [support_bundles] new keys (contracts/configuration.md)
conf/sample.ini                    # mirror of new keys
```

Frontend (PR 2, TypeScript/React), depends only on the API contract:

```text
public/app/features/support-bundles/
├── SupportBundles.tsx             # Server admin → Support (renamed); instance scope; keeps existing list + create
├── SupportBundlesCreate.tsx       # Existing create form, extended with extra URLs, server log note, scope
├── org/                           # NEW: Administration → Support for the current organization
│   ├── OrgSupportPage.tsx         # Bundle list (org only), create, Trusted publishers link, Recipes link
│   ├── OrgCreateBundleForm.tsx    # Collector picker limited to scope=organization, extra URL list (max 10)
│   └── BundleRow.tsx              # State, creator, size, expiry, share status, links with label/created/expiry/downloads
├── viewer/                        # NEW: bundle viewer (FR-015)
│   ├── BundleViewer.tsx           # File list, per-file pane
│   ├── TextFileView.tsx           # JSON and logs as text (no HTML)
│   ├── HarView.tsx                # Request list + detail pane, copy-as-cURL with masked values
│   └── SummaryTable.tsx           # Connectivity summary table (FR-010)
├── shares/                        # NEW: share link creation (shown once), list, revoke
├── recipes/                       # NEW: paste/upload, plain-language step list, "Verified · <name>", status card, Stop now, countdown
├── publishers/                    # NEW: Trusted publishers table (display name, identifier, add, remove)
├── shared/                        # NEW: anonymous share page /support/shared/:token (no Grafana session)
├── state/
│   ├── actions.ts                 # Existing (instance page)
│   ├── reducers.ts                # Existing (instance page)
│   └── api.ts                     # NEW: RTK Query endpoints for org, shares, recipes, publishers (AGENTS.md)
└── __tests__ or *.test.tsx        # colocated tests per frontend-testing-strategy

public/app/core/navtree/sections/
├── admin.navEntry.ts              # + Administration → Support (org)
└── help.navEntry.ts               # Server admin entry renamed; keep url /support-bundles

public/app/routes/routes.tsx       # + /admin/support, /admin/support/recipes, /admin/support/publishers, public /support/shared/:token
packages/grafana-data/src/types/config.ts   # + featureToggles typing only if the toggle is read in the frontend
e2e/ or public/e2e/ Playwright       # org-admin flow, anonymous share flow, recipe status card
```

**Structure Decision**: Extend the existing `pkg/services/supportbundles` tree rather than creating a new top-level service, because the feature is the same product surface and reuses its collectors, KV store and routes. Shared mechanics (log buffer, log-level override) live in `pkg/infra/log` because they must sit under the logger. Each new concern gets its own subpackage so that unit tests need no database. SQL-backed stores live beside their feature. The frontend keeps the existing `support-bundles` folder and adds sub-folders by concern.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The Constitution Check has no violations. The table records the deliberate choices that add scope beyond the simplest design, so reviewers can challenge them.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Four new SQL tables beside the existing KV store | Share-link limit (max 3 active), unique token hash, one run per recipe per org, and cross-replica log-level state need atomic writes and uniqueness that KV cannot enforce (research R-01). | Keeping everything in KV: no transactions or unique constraints, so the limits and idempotency rules in FR-019 and FR-034 would be racy. |
| A reconciler loop running on every replica | Log-level reversion within 1 minute (SC-006) and scheduled recipe bundle steps must survive restarts and work on any replica (R-06, R-07). | An in-process `time.AfterFunc`: lost on restart and not replicated. Pushing through settings sync: the mechanism is not verified (see research Open items). |
| Separate `scope` gate in handlers on top of RBAC | Org admins must create org bundles while `server_admin_only` still restricts instance bundles (FR-036). The existing fixed-role grants cannot express both (R-09). | Changing `server_admin_only` semantics: would break FR-036 and existing scripts (SC-009). |
| In-repo canonical JSON encoder | Recipe signatures need a stable byte form and no RFC 8785 library is vendored (R-07). | Adding a module: more review surface and a dependency for a small, fully specified grammar. |
