# Implementation Plan: Support Center

**Branch**: `001-support-center` (directory name only; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

## Summary

Support Center extends Grafana's existing support bundle service (`pkg/services/supportbundles/`, UI in `public/app/features/support-bundles/`) in five areas:

1. **Org-scoped bundles**: organization administrators create, list, download, share and delete bundles for their current org. Server administrators keep the instance-wide page. Bundles record `orgId` and `scope`. Two always-included collectors (Basic information, Server log excerpt) are added to every bundle.
2. **Connectivity checks**: data source health checks and up to 10 additional endpoints are run from the Grafana server. Results are recorded as exchanges and summarised, with credential values masked before archiving.
3. **Share links**: a completed bundle can have up to 3 active, expiring, revocable links. Only a SHA-256 fingerprint of each token is stored. Anonymous access is limited to a token-scoped page and download.
4. **Diagnostic recipes**: signed (Ed25519) recipes are verified before anything is shown or applied. Their steps set temporary log levels that are restored automatically, schedule a bundle with endpoints and collectors, and can share the result.
5. **Trusted publishers**: publisher keys come from the built-in Grafana Labs Support key, instance configuration, and organization administrators.

Technical approach, decided in [research.md](./research.md):

- Keep the existing bundle record and archive in the KV store, so existing bundles keep working (FR-008). Add new fields as optional JSON so old records read as instance-scoped, org 0.
- Store share links, publishers, recipe runs and log-level overrides in new SQL tables created by a migration in `pkg/services/sqlstore/migrations/`. This gives indexed lookup by token fingerprint, shared state across replicas (FR-051), and a database-backed log override that every replica reconciles.
- Add a runtime per-logger override API to `pkg/infra/log`. A background reconciler in each replica applies active overrides and restores levels when they expire or are stopped (FR-034, FR-035).
- Verify recipes with Ed25519 over an RFC 8785 (JCS) canonical form, restricted to the JSON subset the recipe schema uses. This needs no new Go dependency.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`) for the backend; TypeScript 5 / React 18 for the frontend (Node version pinned in `.nvmrc`)

**Primary Dependencies**: Backend: the existing `pkg/infra/kvstore`, `pkg/infra/db` (xorm via `sqlstore`), `pkg/services/accesscontrol`, `pkg/services/featuremgmt`, `pkg/infra/usagestats`, `pkg/infra/tracing`, `filippo.io/age` (already used for bundle encryption), Go standard library `crypto/ed25519`, `crypto/sha256`, `crypto/rand`, `archive/tar`, `compress/gzip`. Frontend: `@grafana/runtime` (`getBackendSrv`), `@grafana/ui`, `@grafana/data`, Redux Toolkit slices (existing `state/` pattern), Emotion via `useStyles2`. No new third-party dependencies are planned.

**Storage**: Bundle records and archives: existing KV store (`kv_store` table, namespace `supportbundle`). New SQL tables: `support_bundle_share_link`, `support_bundle_publisher`, `support_bundle_recipe_run`, `support_bundle_log_override`. All are created by one migration in `pkg/services/sqlstore/migrations/`. SQLite (default), MySQL and PostgreSQL are supported.

**Testing**: Backend: `go test` unit tests (`*_test.go` beside the code) with `testing/synctest` for expiry, reconciler and retention timing; `TestIntegration*` tests for the SQL stores across the database matrix. Frontend: Jest with React Testing Library (`pnpm exec jest --no-watch`), following `frontend-testing-strategy`. E2E: Playwright (`pnpm e2e:playwright`) for the org page, share link and recipe flows.

**Target Platform**: Grafana server (Linux, macOS, Windows, Docker); single-node SQLite and multi-replica installations.

**Project Type**: Web application: Grafana backend service plus frontend pages (monorepo with `pkg/` and `public/app/`).

**Performance Goals**: Typical bundle completes in under 1 minute (SC-001). Log level restoration within 1 minute of the scheduled end (SC-005); the reconciler interval is 10 seconds. Additional endpoint checks run concurrently, each bounded by its own 15-second timeout.

**Constraints**: Additional endpoints: max 10, 15 s timeout, 10 redirects, 64 KB body capture. Share links: max 3 active per bundle, TTL 168 h by default. Recipe log steps: 1 to 1,440 minutes. Bundle retention: 72 h, extended while a link is active. No new external service (A-19). No new archive size cap (A-14). Metrics must follow `contribute/backend/instrumentation.md` (no package-level `promauto` variables; register on the injected registerer). Unified storage compatibility rules do not apply (no changes under `pkg/storage/unified/`).

**Scale/Scope**: Support-team usage per instance, not end-user traffic. Expected bundles per instance: tens at a time (72 h retention). Share links: at most 3 per bundle. Publishers: tens per org. Recipe runs: one per recipe ID per org.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles and governance sections contain placeholders such as `[PRINCIPLE_1_NAME]`. No ratified principles exist to check against, so no gate can fail.

The repository rules in `AGENTS.md` are applied as the working gates:

- **Follow existing patterns**: extend `pkg/services/supportbundles/`, `public/app/features/support-bundles/`, and the `[support_bundles]` configuration section. Pass.
- **Tests for new functionality**: each phase below names its tests. Go timing tests use `testing/synctest`. Pass.
- **Focused changes**: no new dependencies; no changes outside the listed areas. Pass.
- **Separate PRs for frontend and backend**: the phases below are split into backend and frontend PRs. Pass.
- **Security (XSS, SQL injection, command injection)**: SQL uses parameterised xorm queries; the frontend renders recipe and bundle content as text, never as HTML; the share page exposes no other route. Pass, subject to review in Phase 4.
- **Metrics review against `contribute/backend/instrumentation.md`**: metric names and labels from PRD §11 are used as specified. Registration uses the injected registerer. Pass, subject to review in Phase 5.
- **Comments**: only where needed to explain why; no links in code comments. Pass.
- **Human review gates**: no `git push` is performed by this plan. Pass.

Result: **PASS** (with the constitution note recorded above).

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0: decisions and their rationale
├── data-model.md            # Phase 1: entities, tables, state transitions
├── quickstart.md            # Phase 1: runnable validation scenarios
├── contracts/
│   ├── support-center-api.md   # HTTP API contract (org, shared, recipes, publishers)
│   └── recipe-format.md        # Signed recipe format and canonical form
├── checklists/
│   └── requirements.md
└── tasks.md                 # Created later by /speckit-tasks (NOT created by this step)
```

### Source Code (repository root)

```text
pkg/
├── infra/
│   └── log/
│       └── log.go                         # ADD: runtime per-logger level override (set, restore) consulted by logManager
├── services/
│   ├── featuremgmt/
│   │   └── toggles_gen.csv                # ADD row: supportCenter (regenerated via make gen-feature-toggles)
│   ├── sqlstore/migrations/
│   │   └── support_center_mig.go          # NEW: four tables and indexes; migration_ids.txt updated
│   ├── accesscontrol/                     # ADD publish action and fixed-role grants (org-scoped)
│   └── supportbundles/
│       ├── interface.go                   # EXTEND: Scope, Recipe-related types, Collector.Scope and AlwaysIncluded
│       ├── bundleregistry/                # EXTEND: scope-aware Collectors() selection
│       ├── supportbundlestest/fake.go     # EXTEND: fakes for new interfaces
│       └── supportbundlesimpl/
│           ├── service.go                 # EXTEND: wire new stores and services; retention respects active links
│           ├── store.go                   # EXTEND: optional orgId/scope/recipeId/collectors fields in bundle JSON
│           ├── api.go                     # EXTEND: instance routes, scope-aware create/list/download/delete
│           ├── api_org.go                 # NEW: /api/org/support-bundles routes (current org)
│           ├── api_shared.go              # NEW: /api/support-bundles/shared/:token (anonymous, token-scoped)
│           ├── api_recipes.go             # NEW: recipe paste, verify, apply, status, stop
│           ├── api_publishers.go          # NEW: publisher list, add, remove
│           ├── collectors.go              # EXTEND: mark basic and server-log as always included
│           ├── connectivity.go            # NEW: data source and endpoint connectivity collector
│           ├── endpoints.go               # NEW: additional endpoint checker (GET, 10 redirects, 15 s, 64 KB)
│           ├── exchange_recorder.go       # NEW: records request/response/timing/TLS per exchange
│           ├── redact.go                  # NEW: credential header and setting-key masking
│           ├── har.go                     # NEW: HAR 1.2 encoding of recorded exchanges
│           ├── share_store.go             # NEW: SQL share links (fingerprint, TTL, revocation, counters)
│           ├── publisher_store.go         # NEW: SQL publishers (org or instance) and built-in key
│           ├── recipe.go                  # NEW: recipe model, canonical JSON, Ed25519 verification
│           ├── recipe_store.go            # NEW: SQL recipe runs and uniqueness per org
│           ├── recipe_service.go          # NEW: apply, schedule, stop, status
│           ├── logoverride_store.go       # NEW: SQL log overrides with restore levels
│           ├── logoverride_reconciler.go  # NEW: per-replica reconciler (10 s) with synctest-friendly clock
│           ├── metrics.go                 # NEW: histogram by scope; share download counter (injected registerer)
│           └── *_test.go                  # Unit tests beside each file; integration tests as TestIntegration*
├── setting/                               # No change to struct; [support_bundles] keys read via section like today
└── server/
    ├── wire_core.go                       # REGENERATED via make gen-go
    └── bootstrap/wire/                    # REGENERATED via make gen-go

conf/defaults.ini                          # ADD keys under [support_bundles]: org_bundles_enabled, share_links_enabled,
                                           #   connectivity_max_endpoints, server_log_lines, share_link_ttl, recipe_publisher_keys

pkg/api/dtos/frontend_settings.go          # ADD frontend settings flags for org page, recipes and share links
pkg/api/frontendsettings/frontendsettings.go

packages/grafana-data/src/types/config.ts  # ADD config flags (supportCenter, org bundle settings)
packages/grafana-runtime/src/config.ts

public/app/
├── features/support-bundles/
│   ├── SupportBundles.tsx                 # EXISTING instance page (Server admin → Support); collector picker lists all
│   ├── SupportBundlesCreate.tsx           # EXISTING; scope-aware
│   ├── org/                               # NEW: Administration → Support (org bundles, collector picker, list)
│   ├── viewer/                            # NEW: bundle viewer (text, HAR request list + detail, summary table, Copy as cURL)
│   ├── share/                             # NEW: share dialog, link list, revoke; shared page (token route)
│   ├── recipes/                           # NEW: paste/upload, verified label, steps, status card with countdown and Stop now
│   ├── publishers/                        # NEW: org publisher list and add form (key id, display name, public key)
│   └── state/                             # EXTEND: actions and reducers for org, shared, recipes, publishers
├── routes/routes.tsx                      # ADD routes behind the supportCenter toggle
├── types/supportBundles.ts                # EXTEND: Scope, share link, recipe, publisher types
└── core/navtree/sections/help.navEntry.ts # ADD org nav entry (Administration → Support) behind the toggle

packages/grafana-e2e-selectors/           # ADD versioned selectors for new interactive elements (add-e2e-selectors)
e2e/                                      # Playwright specs for org bundle, share link and recipe flows
```

**Structure Decision**: Extend the existing `supportbundles` service (`pkg/services/supportbundles/supportbundlesimpl/`) rather than create a second service. The feature shares the bundle record, collector registry, retention loop and archive code. New concerns (share links, publishers, recipes, log overrides, connectivity) are separate files inside the same package, with their own SQL stores. The log override runtime API lives in `pkg/infra/log`, because the logger is process-wide and no other package can change it safely. The frontend adds sub-folders to the existing `public/app/features/support-bundles/` feature directory and reuses its Redux `state/` pattern.

## Phases and delivery split

Each phase is a separate reviewable change. Backend and frontend changes ship as separate PRs (AGENTS.md). Frontend PRs depend on the API contract in [contracts/support-center-api.md](./contracts/support-center-api.md), which is fixed in Phase 0 and changed only with a compatibility note.

| Phase | Scope (spec user stories) | Backend | Frontend | Done when |
|---|---|---|---|---|
| 1 | Foundations: toggle, settings, migration, scope model, org permissions (US1, US2, FR-002–FR-008, FR-042–FR-047) | Toggle row, `[support_bundles]` keys, migration, scope fields, org routes, permission grants | Org page (list, create, download), instance page rename and scope-filtered collector picker | Org admin creates and downloads an org bundle; Editor and Viewer are refused; SC-009 regression passes |
| 2 | Connectivity and log excerpt (US3, US4, FR-009–FR-019) | Connectivity collector, endpoint checker, exchange recorder, redaction, HAR encoding, server log snapshot with replica id | Summary table, exchange list, Copy as cURL with masking note | SC-007 masking test passes; endpoint limit and timeout tests pass |
| 3 | Viewer and share links (US5, FR-020–FR-028) | Share store, anonymous API, TTL, limits, revocation, retention extension, download counter | Viewer, share dialog (shown once), link list, shared page | Revoke and delete stop access at once (SC-008); anonymous page exposes no other route |
| 4 | Recipes and publishers (US6, US7, FR-029–FR-041) | Canonical JSON, Ed25519 verification, publisher store, recipe runs, log overrides and reconciler, scheduled bundle, Stop now | Paste/upload, verified label, step list, status card | SC-005 and SC-006 tests pass; restart restores all levels |
| 5 | Instance recipes, observability and usage (US8, FR-048–FR-051, SC-010 readiness) | Instance-scoped recipes, logs, usage stats, histogram and counter | Server admin Recipes page | Metrics review against instrumentation.md; usage stats appear |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations: the constitution is unfilled, so there are no ratified principles to violate.

The following choices add complexity beyond the minimum. Each is needed to meet the spec.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Four new SQL tables beside the KV store | Share-link lookup by fingerprint, recipe uniqueness per org, and replica-shared log overrides need indexed queries and transactions, which the KV store does not provide | Storing everything in KV would require full scans for each token check and cannot enforce per-org uniqueness atomically |
| Per-replica log override reconciler | FR-035 requires changes on every replica; a process-wide logger cannot be changed from another process | Applying the level only on the receiving replica breaks FR-035 |
| Hand-written RFC 8785 canonicalisation restricted to the recipe subset | Signature must cover the content in a canonical form (FR-030) without a new dependency | Adding a general JCS library is possible; it is rejected only to avoid a new dependency for a restricted schema. Revisit if the schema grows |
