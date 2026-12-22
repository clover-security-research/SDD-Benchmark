---

description: "Task list for Support Center (support bundles, connectivity checks, share links, diagnostic recipes)"
---

# Tasks: Support Center — Self-Service Support Bundles, Connectivity Checks, Share Links and Diagnostic Recipes

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-api.md, recipe-format.md, bundle-archive.md, configuration-and-permissions.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but the repository rules (AGENTS.md: "Write tests for new functionality", `testing/synctest` instead of sleeps, `frontend-testing-strategy` skill) and the plan's testing strategy (research.md R-21) require tests. Within each story, test tasks come first and should fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Field citations**: Constrained fields are cited as `data-model.md §<section> <Entity>.<field>`, where `<Entity>` is the SQL table (for persisted entities) or the Go/JSON type named in that section. data-model.md is the canonical source for these constraints; tasks only state a constraint when they add to or narrow it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names the exact file(s) it changes

## Path Conventions

Grafana monorepo (see plan.md "Project Structure"): backend in `pkg/`, frontend in `public/app/`, shared packages in `packages/`, Playwright specs in `e2e-playwright/`. Go tests sit next to the code (`*_test.go`), Jest tests next to components (`*.test.tsx`/`*.test.ts`). Backend and frontend land in separate PRs (plan.md "Delivery slices"); no `git push` without human approval (AGENTS.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration keys and empty package skeletons

- [X] T001 Register the `supportCenter` feature toggle (stage experimental, owner `grafanaOperatorExperienceSquad`, `RequiresRestart: true`, Go + React generation, per research.md R-18 and contracts/configuration-and-permissions.md) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` to update the generated files in `pkg/services/featuremgmt/` and `packages/grafana-data/src/types/featureToggles.gen.ts`
- [X] T002 [P] Add the new `[support_bundles]` keys with defaults and comments (`org_bundles_enabled`, `share_links_enabled`, `share_link_ttl`, `server_log_lines`, `connectivity_max_endpoints`, `connectivity_allowed_cidrs`, `connectivity_blocked_cidrs`, `max_active_log_overrides`, `recipe_publisher_keys`; values from contracts/configuration-and-permissions.md) to `conf/defaults.ini` and `conf/sample.ini`
- [X] T003 [P] Create package skeletons with a `doc.go` explaining each package's responsibility (research.md R-01): `pkg/services/supportbundles/redact/doc.go`, `pkg/services/supportbundles/connectivity/doc.go`, `pkg/services/supportbundles/sharelink/doc.go`, `pkg/services/supportbundles/recipes/doc.go`, `pkg/services/supportbundles/recipes/recipestest/doc.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Config, schema, metadata store, collector scope model, authorisation helper, roles, redaction and log ring buffer that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T004 [P] Write table tests for settings parsing (defaults, valid values, out-of-range and unparsable values falling back to defaults with a warning; bounds from contracts/configuration-and-permissions.md) in `pkg/services/supportbundles/supportbundlesimpl/config_test.go`
- [X] T005 [P] Write table tests for the redactors (`Headers`, `URL`, `LogLine`, `JSON`, line-based text pass, HAR redaction) covering every header/query/key rule in spec FR-016, FR-022, FR-023 and the markers in contracts/bundle-archive.md "Redaction markers" in `pkg/services/supportbundles/redact/redact_test.go`
- [X] T006 [P] Write ring buffer tests (capacity eviction, start time, structured record retention, concurrent writes, level filtering) in `pkg/infra/log/ringbuffer_test.go`
- [X] T007 [P] Write registry tests asserting collectors without a scope are rejected and `ScopedCollectors(org)` returns only org-scope plus always-included collectors in `pkg/services/supportbundles/bundleregistry/service_test.go`
- [X] T008 [P] Write `TestIntegrationSupportBundleMetaStore` (insert/get/list newest-first/list by org/update state/delete, legacy KV backfill idempotency) in `pkg/services/supportbundles/supportbundlesimpl/metastore_test.go`
- [X] T009 [P] Write the authorisation matrix unit tests for `authorizeBundle` and `authorizeScope` (server admin vs org admin vs editor/viewer; `server_admin_only` true/false; org bundle of current org, other org, instance bundle; every action) in `pkg/services/supportbundles/supportbundlesimpl/authz_test.go`

### Implementation for Foundational

- [X] T010 Implement the `config` struct and parsing/validation of all `[support_bundles]` keys with startup warnings on fallback (research.md R-17) in `pkg/services/supportbundles/supportbundlesimpl/config.go`, and use it from `ProvideService` in `pkg/services/supportbundles/supportbundlesimpl/service.go`
- [X] T011 Create the migration for the five tables with all columns, defaults and indexes exactly as data-model.md §1 `support_bundle`, §4 `support_bundle_share_link`, §5 `support_recipe_publisher`, §7 `support_recipe_run` and §8 `support_log_override` define them in `pkg/services/sqlstore/migrations/support_center_mig.go`, register it in `pkg/services/sqlstore/migrations/migrations.go`, and update the expected IDs in `pkg/services/sqlstore/migrations/migration_ids_golden_test.go`
- [X] T012 Extend the bundle domain model in `pkg/services/supportbundles/interface.go`: add `CollectorScope` (`org`|`instance`), `Collector.Scope` (data-model.md §2 `Collector.Scope`), `CollectRequest` and `ConnectivityOptions` (data-model.md §2 `CollectRequest`), change `CollectorFunc` to `func(ctx, CollectRequest) (*SupportItem, error)` (research.md R-05), and add the new `Bundle` fields (`OrgID`, `Scope`, `CreatorUserID`, `Collectors`, `RecipeRunUID`, `SizeBytes`, `Encrypted`, `Files`, `Errors`, `Replica`) matching data-model.md §1 `support_bundle.org_id`, `support_bundle.scope`, `support_bundle.state`, `support_bundle.creator_user_id`, `support_bundle.collectors`, `support_bundle.recipe_run_uid`, `support_bundle.size_bytes`, `support_bundle.encrypted`, `support_bundle.files`, `support_bundle.errors`, `support_bundle.replica`
- [X] T013 Require a scope on registration (log and ignore collectors without one) and add `ScopedCollectors(scope)` in `pkg/services/supportbundles/bundleregistry/service.go`, and update the fake in `pkg/services/supportbundles/supportbundlestest/fake.go`
- [X] T014 [P] Migrate the `basic`, `settings` and `plugins` collectors to the new signature with their data-model.md §2 classification (`Collector.Scope`, `IncludedByDefault`, `Default`) without changing their instance output in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`
- [X] T015 [P] Migrate the `db` collector (instance, default on) to the new signature in `pkg/services/supportbundles/supportbundlesimpl/db_collector.go`
- [X] T016 [P] Migrate the `usage-stats` collector (instance, default on) to the new signature in `pkg/infra/usagestats/service/service.go`
- [X] T017 [P] Migrate the `oauth-*` collectors (instance, default off) to the new signature in `pkg/login/social/socialimpl/support_bundle.go`
- [X] T018 [P] Migrate the `auth-ldap` collector (instance, default off) to the new signature in `pkg/services/ldap/api/support_bundle.go` (registration in `pkg/services/ldap/api/service.go`)
- [X] T019 [P] Migrate the `folder-stats` collector (org scope, default on) to the new signature, keeping its current output for now (org filtering is T037) in `pkg/services/folder/folderimpl/folder.go`
- [X] T020 [P] Migrate the `users` collector (instance, default off) to the new signature in `pkg/services/user/userimpl/legacy_user.go`
- [X] T021 Implement the `support_bundle` metadata store (CRUD, `ListAll`, `ListByOrg` newest first, `ListExpired`, state/size/manifest/error updates) enforcing data-model.md §1 `support_bundle.scope` ⇔ `support_bundle.org_id` consistency, and the `serverlock`-guarded backfill of legacy KV bundles as described in data-model.md §1 "Validation and rules" (FR-012) in `pkg/services/supportbundles/supportbundlesimpl/metastore.go`
- [X] T022 Keep the KV archive store shape unchanged but split metadata out of it: archive bytes read/write/delete by UID only, `List` no longer used for listing, in `pkg/services/supportbundles/supportbundlesimpl/store.go`
- [X] T023 Implement `authorizeScope(requester, scope, action)` and `authorizeBundle(ctx, requester, bundle, action)` per research.md R-03 and contracts/http-api.md "Authorisation shorthand" (instance → server admin when `server_admin_only`, org → action in current org and data-model.md §1 `support_bundle.org_id` equals requester org; failures indistinguishable from not found) in `pkg/services/supportbundles/supportbundlesimpl/authz.go`
- [X] T024 Add action `support.bundles:share` to the writer role, the new `fixed:support.publishers:writer` role with `support.publishers:write`, and toggle/`org_bundles_enabled`-aware grants to `Admin` and `Grafana Admin` (contracts/configuration-and-permissions.md "RBAC", research.md R-04) in `pkg/services/supportbundles/supportbundlesimpl/models.go`, plus a grants test in `pkg/services/supportbundles/supportbundlesimpl/models_test.go`
- [X] T025 [P] Implement the redactors `Headers(h, extraNames)`, `URL(u)`, `LogLine(keyvals)`, `JSON(b)`, `Text(b)` and `HAR(har)` (research.md R-07) in `pkg/services/supportbundles/redact/redact.go`
- [X] T026 [P] Implement the structured `RingBuffer` handler with configurable capacity and start time, and `AddHandler` to attach it at the default level (research.md R-09, R-17) in `pkg/infra/log/ringbuffer.go` and `pkg/infra/log/log.go`
- [X] T027 Add the `server-logs` collector (instance scope, always included; data-model.md §2 `Collector.Scope`) that writes `server.log` in logfmt with the header line from contracts/bundle-archive.md, applying `redact.LogLine` and supporting an org filter hook (filter itself implemented in T038), in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`; create the ring buffer from `server_log_lines` in `ProvideService` in `pkg/services/supportbundles/supportbundlesimpl/service.go` only when the toggle is on
- [X] T028 Add the audit logger helper (`supportbundle.audit`, fields `bundleUID`, `orgID`, `user`/`shareLinkUID`+`shareLinkLabel`, never tokens) and register Prometheus metrics `grafana_support_bundle_duration_seconds{scope}` and `grafana_support_bundle_share_downloads_total` with `promauto.With(reg)` (research.md R-19, `contribute/backend/instrumentation.md`) in `pkg/services/supportbundles/supportbundlesimpl/observability.go`
- [X] T029 Wire the new dependencies (`db.DB`, `featuremgmt.FeatureToggles`, `serverlock`, `prometheus.Registerer`) into `ProvideService` in `pkg/services/supportbundles/supportbundlesimpl/service.go` and run `make gen-go` to update `pkg/server/wire_gen.go`
- [X] T030 [P] Add the five new tables to the org deletion list (research.md R-16) in `pkg/services/org/orgimpl/store.go`, with a case in the existing org deletion test in `pkg/services/org/orgimpl/store_test.go`

**Checkpoint**: Foundation ready — `go build ./...` passes, the toggle exists, tables migrate on SQLite, existing server admin flow still works with the toggle off

---

## Phase 3: User Story 1 - Org admin creates an org-scoped support bundle (Priority: P1) 🎯 MVP

**Goal**: An Org Admin who is not a server admin creates, lists, downloads and deletes bundles for their current org from Administration → Support; bundles contain only that org's data plus org-safe always-included files.

**Independent Test**: With the toggle on, sign in as an Org Admin of org A only, create a bundle with default collectors, download it and confirm it contains `basic.json`, a filtered `server.log`, org A's `plugins.json`/`folders.json` and nothing from org B (quickstart.md "Manual scenarios" §1).

### Tests for User Story 1

- [X] T031 [P] [US1] Write the org-isolation API matrix test (org admin of A vs bundles of org B and instance bundles for list, download, delete; instance-scope collector from org context → 400; missing scope from org admin → 403; editor/viewer → 403) in `pkg/services/supportbundles/supportbundlesimpl/api_test.go`
- [X] T032 [P] [US1] Write tests for `plugins` org filtering (org bundle returns only the bundle org's plugin settings; instance output unchanged) in `pkg/services/supportbundles/supportbundlesimpl/collectors_test.go`
- [X] T033 [P] [US1] Write tests for `folder-stats` org filtering in `pkg/services/folder/folderimpl/folder_test.go`
- [X] T034 [P] [US1] Write server log org filter tests (same-org kept, other-org dropped, unattributed lines with user/data source/request keys dropped, header says `filtered=org:<id>`) in `pkg/services/supportbundles/supportbundlesimpl/serverlogs_test.go`
- [X] T035 [P] [US1] Write bundle build tests (scope-aware collector set, collector failure → `errors.json` and bundle still completes, redaction pass applied per file type, manifest recorded, `basic.json` has `replica`/`bundleScope`/`orgId` and no per-org data) in `pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go`
- [X] T036 [P] [US1] Write Jest/RTL tests for the org Support page (bundle list rendering, empty state, delete, download link) and the org create page (only org collectors selectable, always-included fixed) in `public/app/features/support-bundles/org/SupportPage.test.tsx` and `public/app/features/support-bundles/org/OrgBundleCreate.test.tsx`

### Implementation for User Story 1

- [X] T037 [P] [US1] Filter `folder-stats` output to `req.OrgID` when `req.Scope == org` (FR-007) in `pkg/services/folder/folderimpl/folder.go`
- [X] T038 [US1] Implement the org filter for the server log excerpt (key list from research.md R-09, kept next to its tests) in `pkg/services/supportbundles/supportbundlesimpl/serverlogs.go`, and use it from the `server-logs` collector in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`
- [X] T039 [US1] Filter the `plugins` collector to the bundle org's plugin settings for org scope, and add `replica`, `bundleScope`, `orgId` to `basic.json` without per-org data (FR-034, contracts/bundle-archive.md) in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`
- [X] T040 [US1] Make `create` scope-aware: validate requested collectors against scope (FR-006), always add included collectors, persist the metadata row with data-model.md §1 `support_bundle.collectors`, `support_bundle.creator_login`, `support_bundle.creator_user_id`, `support_bundle.expires` set, in `pkg/services/supportbundles/supportbundlesimpl/service.go`
- [X] T041 [US1] Make the bundle builder scope-aware: pass `CollectRequest` to collectors, record collector failures as `errors.json` (data-model.md §1 `support_bundle.errors`), run the bundle-wide redaction pass before `compress` (FR-023), record data-model.md §1 `support_bundle.files`, `support_bundle.size_bytes`, `support_bundle.encrypted`, `support_bundle.replica` and the final `support_bundle.state`, and observe the duration histogram, in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`
- [X] T042 [US1] Extend the HTTP handlers per contracts/http-api.md §1: `GET /collectors?scope=`, `POST /api/support-bundles` with optional `scope` (default `instance`) returning `orgId`/`scope`, `GET /api/support-bundles?orgOnly=` listing from the metadata store, and `authorizeBundle` on download (legacy redirect kept) and delete; register only the new behaviour when the toggle is on, in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T043 [US1] Delete the metadata row, the KV archive and (once US4 exists) share link rows on delete and in the cleanup loop in `pkg/services/supportbundles/supportbundlesimpl/service.go`
- [X] T044 [US1] Write audit lines for created/downloaded/deleted and usage stats `stats.support_bundles.created.{org,instance}.count` and `stats.support_bundles.collector.<uid>.count` (contracts/configuration-and-permissions.md "Observability") in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T045 [US1] Add the Administration → Support nav node (visible with `support.bundles:read` or `:create` in the current org, toggle on, `org_bundles_enabled`) in `pkg/services/navtree/navtreeimpl/admin.go`, with a test in `pkg/services/navtree/navtreeimpl/navtree_test.go`
- [X] T046 [P] [US1] Create the RTK Query API slice (`getCollectors`, `listBundles`, `createBundle`, `deleteBundle`) with types mirroring contracts/http-api.md §1 in `public/app/features/support-bundles/api/supportCenterApi.ts`
- [X] T047 [P] [US1] Add e2e selectors for the Support page, bundle list rows and create form in `packages/grafana-e2e-selectors/src/selectors/pages.ts`
- [X] T048 [US1] Build the org Support page (tabs Bundles · Recipes · Trusted publishers, with Recipes/Publishers tabs hidden until US6/US7; bundle list newest first with state, creator, size, expiry, download and delete) in `public/app/features/support-bundles/org/SupportPage.tsx`
- [X] T049 [US1] Build the org New bundle page (org collectors only, defaults preselected, always-included shown fixed, posts `scope: "org"`) in `public/app/features/support-bundles/org/OrgBundleCreate.tsx`
- [X] T050 [US1] Register `/admin/support` and `/admin/support/create` (toggle on) in `public/app/routes/routes.tsx` and add the nav title in `public/app/core/utils/navBarItem-translations.ts`

**Checkpoint**: US1 is fully functional — org admins self-serve bundles; quickstart §1 passes

---

## Phase 4: User Story 2 - Server admin keeps instance-wide bundles (Priority: P1)

**Goal**: Server admins keep creating instance-wide bundles from Server admin → Support with all collectors; legacy scripts and download links keep working.

**Independent Test**: As a server admin, run `POST /api/support-bundles` with `{"collectors":[...]}` and download via the existing path; confirm an instance-wide bundle with unchanged collector output (quickstart.md §2).

### Tests for User Story 2

- [X] T051 [P] [US2] Write compatibility tests (legacy body → 201 instance bundle with `orgId: 0`, `scope: "instance"`; legacy download path works; server admin list shows all bundles with scope and org; org admin denied instance access with `server_admin_only = true`; toggle off → today's behaviour) in `pkg/services/supportbundles/supportbundlesimpl/api_compat_test.go`
- [X] T052 [P] [US2] Write a test that pre-upgrade KV bundles appear as instance-wide with no org after backfill and still download in `pkg/services/supportbundles/supportbundlesimpl/metastore_test.go`
- [X] T053 [P] [US2] Update Jest tests for the server admin pages (scope/org columns, all collectors offered) in `public/app/features/support-bundles/SupportBundles.test.tsx` and `public/app/features/support-bundles/SupportBundlesCreate.test.tsx`

### Implementation for User Story 2

- [X] T054 [US2] Ensure the instance path in `handleCreate`/`handleList`/`handleGetCollectors` uses `authorizeScope(instance)` and returns all bundles with data-model.md §1 `support_bundle.scope` and `support_bundle.org_id`, keeping the response fields of today, in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T055 [US2] Run the legacy backfill on service start under `serverlock` before the first list, and keep the legacy KV-only behaviour when the toggle is off, in `pkg/services/supportbundles/supportbundlesimpl/service.go`
- [X] T056 [US2] Move the server admin entry to Server admin → Support when the toggle is on (keep the help-menu entry when off) in `pkg/services/navtree/navtreeimpl/navtree.go` and `pkg/services/navtree/navtreeimpl/admin.go`
- [X] T057 [P] [US2] Extend bundle types with `orgId`, `scope`, `collectors`, `sizeBytes` in `public/app/features/support-bundles/state/reducers.ts` and `public/app/features/support-bundles/state/actions.ts`
- [X] T058 [US2] Rename the page to "Support" and add scope and org columns in `public/app/features/support-bundles/SupportBundles.tsx`, and show collector scope in `public/app/features/support-bundles/SupportBundlesCreate.tsx` (all strings through `t()`)

**Checkpoint**: US1 and US2 both work; SC-008 compatibility verified

---

## Phase 5: User Story 3 - Connectivity check from the Grafana server (Priority: P2)

**Goal**: A `connectivity` collector runs data source health checks with HTTP capture, probes DNS/TCP/TLS, fetches up to N extra endpoints through an SSRF guard and writes a summary plus HAR request logs.

**Independent Test**: In an org with one healthy and one failing data source plus one extra endpoint, create a bundle with `connectivity` and check `connectivity/summary.json` and the `.har` files (quickstart.md §3).

### Tests for User Story 3

- [X] T059 [P] [US3] Write `harcapture` tests for the 64 KB body cap with `_truncated`, TLS chain capture into `_tls`, and the redaction hook in `pkg/infra/httpclient/harcapture/harcapture_test.go`
- [X] T060 [P] [US3] Write tests that `CheckHealth` installs the capture middleware for core plugins in `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware_test.go`
- [X] T061 [P] [US3] Write guard tests (loopback, link-local incl. `169.254.169.254` and `fd00:ec2::254`, unspecified, multicast blocked in org context; `connectivity_allowed_cidrs`/`connectivity_blocked_cidrs`; instance context blocks only loopback and metadata; DNS rebinding via dial-time check; redirect to blocked address) in `pkg/services/supportbundles/connectivity/guard_test.go`
- [X] T062 [P] [US3] Write endpoint fetch tests (10-redirect cap, 15 s timeout with `synctest`, blocked → `result=blocked` and no body, credentials redacted) in `pkg/services/supportbundles/connectivity/endpoints_test.go`
- [X] T063 [P] [US3] Write collector tests (pass/fail per data source, `not_checked` without health check, `not_run` when the 5 min budget is exceeded, concurrency limit 8, external plugin `trafficCaptured=false`) using `synctest` in `pkg/services/supportbundles/connectivity/collector_test.go`
- [X] T064 [P] [US3] Write API validation tests for the `connectivity` create section (too many endpoints, non-http(s), malformed, >2,048 chars, data source UID from another org → 400) in `pkg/services/supportbundles/supportbundlesimpl/api_test.go`

### Implementation for User Story 3

- [X] T065 [P] [US3] Extend `harcapture` with a 64 KB body cap and `_truncated` marker, TLS certificate chain capture into `_tls`, and a pre-serialisation redaction hook; update the package doc that says no redaction is done (research.md R-06, R-07) in `pkg/infra/httpclient/harcapture/harcapture.go`
- [X] T066 [P] [US3] Add a `CheckHealth` method to the HTTP capture middleware that installs the contextual capture middleware via `sdkhttpclient.WithContextualMiddleware` in `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go`
- [X] T067 [P] [US3] Implement `Guard` (dial-time resolved-IP check via `net.Dialer.Control`, org/instance policies, allow/block CIDRs, pre-resolution check when a proxy is configured) in `pkg/services/supportbundles/connectivity/guard.go`
- [X] T068 [P] [US3] Implement the server-side DNS/TCP/TLS prober for data source hosts (no HTTP request, no credentials) in `pkg/services/supportbundles/connectivity/prober.go`
- [X] T069 [P] [US3] Define the summary types and writer for `connectivity/summary.json` with data-model.md §3 `ConnectivityResult.kind`, `ConnectivityResult.result`, `ConnectivityResult.reason`, `ConnectivityResult.statusCode`, `ConnectivityResult.dns`, `ConnectivityResult.resolvedIP`, `ConnectivityResult.latencyMs`, `ConnectivityResult.tlsExpiry`, `ConnectivityResult.requestLog`, `ConnectivityResult.trafficCaptured` in `pkg/services/supportbundles/connectivity/summary.go`
- [X] T070 [US3] Implement the endpoint fetcher (instance outgoing client with proxy settings, `GET`, 10 redirects, 15 s timeout, guard, HAR recording to `connectivity/endpoints.har`) in `pkg/services/supportbundles/connectivity/endpoints.go`
- [X] T071 [US3] Implement the `connectivity` collector (org scope, default on; data-model.md §2 `Collector.Scope`): load data sources for `req.OrgID` under a service identity, run health checks with capture (concurrency 8, 30 s per data source, 5 min budget), probe hosts, apply `redact.HAR` with data-source-configured header names, write `connectivity/datasources/<ds-uid>.har` and the summary, in `pkg/services/supportbundles/connectivity/collector.go`
- [X] T072 [US3] Add `ConnectivityOptions` validation (data-model.md §3 "Validation"; limit from `connectivity_max_endpoints`; data source UIDs must belong to the bundle org) and persist data-model.md §1 `support_bundle.connectivity` with URL user-info redacted, in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T073 [US3] Register the connectivity collector and inject the datasources service, plugin client and HTTP client provider into `ProvideService` in `pkg/services/supportbundles/supportbundlesimpl/service.go`, then run `make gen-go`
- [X] T074 [US3] Add the connectivity section (data source multi-select limited to the org, extra endpoints list with client-side validation and server error display) to `public/app/features/support-bundles/org/OrgBundleCreate.tsx`, extend `createBundle` types in `public/app/features/support-bundles/api/supportCenterApi.ts`, and cover it in `public/app/features/support-bundles/org/OrgBundleCreate.test.tsx`

**Checkpoint**: Connectivity summary and request logs are in bundles; quickstart §3 passes

---

## Phase 6: User Story 4 - Share a bundle with a support engineer who has no Grafana account (Priority: P2)

**Goal**: Admins create up to 3 bearer-token share links per bundle; anyone with a link sees the bundle info and downloads the archive without a session; links can be revoked and expire from creation.

**Independent Test**: Create a link for a completed bundle, open it signed out, download the archive, revoke and confirm the link fails with "not found" at once (quickstart.md §4 steps 3–8).

### Tests for User Story 4

- [X] T075 [P] [US4] Write `TestIntegrationSupportShareLinkStore` (≤ 3 active links enforced in the transaction, token hash uniqueness, revoke, expired links inactive, download count/last download update, delete by bundle and org) in `pkg/services/supportbundles/sharelink/store_test.go`
- [X] T076 [P] [US4] Write token tests (32 random bytes, base64url, SHA-256 hex hash, malformed token rejection) in `pkg/services/supportbundles/sharelink/token_test.go`
- [X] T077 [P] [US4] Write public handler tests (uniform `404 {"message":"not found"}` for malformed/unknown/expired/revoked/deleted/disabled/toggle-off; no session read or created; response headers `Cache-Control`, `Referrer-Policy`, `nosniff`; TTL never extended by downloads using `synctest`; token absent from captured log output) in `pkg/services/supportbundles/sharelink/handlers_test.go`
- [X] T078 [P] [US4] Write rate limiter tests (per-IP token bucket and failure counter → `429`) using `synctest` in `pkg/services/supportbundles/sharelink/ratelimit_test.go`
- [X] T079 [P] [US4] Write authenticated share API tests (create 201 with URL once, 409 incomplete/encrypted, 422 fourth link, 404 when `share_links_enabled = false`, revoke idempotent, cross-org link operations → 404) and cleanup retention tests (bundle with active link kept past 72 h, removed after last link ends) in `pkg/services/supportbundles/supportbundlesimpl/api_share_test.go`
- [X] T080 [P] [US4] Write Jest/RTL tests for the share links panel (link shown once, label/created/expiry/download count/last download, revoke, Share hidden for encrypted bundles or when disabled) and the share page (reads token from fragment, sends header, shows "not found") in `public/app/features/support-bundles/share/ShareLinksPanel.test.tsx` and `public/app/features/support-bundles/share/SharePage.test.tsx`

### Implementation for User Story 4

- [X] T081 [P] [US4] Implement token generation and hashing (data-model.md §4 `support_bundle_share_link.token_hash`) in `pkg/services/supportbundles/sharelink/token.go`
- [X] T082 [US4] Implement the share link store with data-model.md §4 `support_bundle_share_link.label` (task adds: trim before validation), `support_bundle_share_link.expires`, `support_bundle_share_link.revoked`, `support_bundle_share_link.download_count`, `support_bundle_share_link.last_download`, `support_bundle_share_link.created_by_user_id`, `support_bundle_share_link.org_id`, and the active-link rule and limit from data-model.md §4 "Rules", in `pkg/services/supportbundles/sharelink/store.go`
- [X] T083 [P] [US4] Implement the per-IP rate limiter (`golang.org/x/time/rate`, 10 req/s burst 20, 20 failures per 10 min → `429`; research.md R-11) in `pkg/services/supportbundles/sharelink/ratelimit.go`
- [X] T084 [US4] Implement the unauthenticated handlers `GET /api/public/support-share/bundle` and `POST /api/public/support-share/download` (token from `X-Grafana-Support-Share-Token` header or form field `token`, uniform 404, security headers, download counter, audit line with link UID and label, `grafana_support_bundle_share_downloads_total`) per contracts/http-api.md §2 in `pkg/services/supportbundles/sharelink/handlers.go`
- [X] T085 [US4] Add the authenticated share endpoints `POST /api/support-bundles/:uid/share-links` and `DELETE /api/support-bundles/:uid/share-links/:linkUid` with `authorizeBundle(share)`, the complete/non-encrypted check and `share_links_enabled`, and include `activeShareLinks` in list responses, in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T086 [US4] Register the public routes with `reqNoAuth` (toggle on and sharing enabled) and the chromeless `GET /support/share` index route in `pkg/api/api.go`, wiring the handlers from `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T087 [US4] Change cleanup to run hourly under `serverlock`, skip bundles with active links, delete bundles once their last link ended, and delete share link rows with their bundle (data-model.md §1 state transitions) in `pkg/services/supportbundles/supportbundlesimpl/service.go`
- [X] T088 [US4] Add audit lines for shared/revoked and usage stats `stats.support_bundles.share_links.count` and `stats.support_bundles.share_downloads.count` in `pkg/services/supportbundles/supportbundlesimpl/service.go`
- [X] T089 [P] [US4] Add RTK Query endpoints `createShareLink`, `revokeShareLink`, `getBundleInfo` and a separate unauthenticated client for `/api/public/support-share/*` in `public/app/features/support-bundles/api/supportCenterApi.ts`
- [X] T090 [US4] Build the share links panel (Share dialog with optional label ≤ 100 chars, link displayed once with copy button, links table, Revoke) in `public/app/features/support-bundles/share/ShareLinksPanel.tsx` and add the Share action to bundle rows in `public/app/features/support-bundles/org/SupportPage.tsx` and `public/app/features/support-bundles/SupportBundles.tsx`
- [X] T091 [US4] Build the chromeless public share page (token from URL fragment, bundle info and file list as text, download via form POST, uniform "not found" state) in `public/app/features/support-bundles/share/SharePage.tsx` and register the `/support/share` chromeless route in `public/app/routes/routes.tsx`
- [X] T092 [US4] Add `shareLinks` (only for callers with `support.bundles:share`) to `GET /api/support-bundles/:uid/info` once T096 exists, in `pkg/services/supportbundles/supportbundlesimpl/api.go`

**Checkpoint**: Share links work end to end; SC-005 and SC-009 verified

---

## Phase 7: User Story 5 - Bundle viewer (Priority: P2)

**Goal**: Authorised users (and share link holders) view each bundle file in the browser: text for JSON/logs/Markdown, HAR request list with detail pane and Copy as cURL, connectivity summary as a table.

**Independent Test**: Open a completed bundle in the viewer, check each file renders correctly, use Copy as cURL, and confirm a traversal path returns 404 (quickstart.md §4 steps 1–2).

### Tests for User Story 5

- [X] T093 [P] [US5] Write file access tests (only manifest paths served, `../../etc/passwd` → 404, encrypted or incomplete → 409, headers `text/plain`/`application/json`, `nosniff`, CSP `default-src 'none'; sandbox`, `Content-Disposition: attachment`; same via public endpoint) in `pkg/services/supportbundles/supportbundlesimpl/files_test.go`
- [X] T094 [P] [US5] Write unit tests for Copy as cURL generation (method, URL, headers, body, `[REDACTED]` placeholders kept, shell quoting safe against injection) in `public/app/features/support-bundles/viewer/curl.test.ts`
- [X] T095 [P] [US5] Write Jest/RTL tests for `BundleViewer`, `HarViewer` and `ConnectivitySummary` (file list, text rendering, a `<script>` body rendered as text and never executed, request detail pane, summary table columns) in `public/app/features/support-bundles/viewer/BundleViewer.test.tsx`, `public/app/features/support-bundles/viewer/HarViewer.test.tsx` and `public/app/features/support-bundles/viewer/ConnectivitySummary.test.tsx`

### Implementation for User Story 5

- [X] T096 [US5] Implement `readArchiveEntry(bundle, path)` that matches only data-model.md §1 `support_bundle.files` manifest paths and refuses when `support_bundle.encrypted` is true or `support_bundle.state` is not `complete`, plus `GET /api/support-bundles/:uid/info` and `GET /api/support-bundles/:uid/files?path=` with `authorizeBundle(read)` and the response headers from contracts/http-api.md §1, in `pkg/services/supportbundles/supportbundlesimpl/files.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T097 [US5] Add `GET /api/public/support-share/files?path=` using `readArchiveEntry` in `pkg/services/supportbundles/sharelink/handlers.go` and register it in `pkg/api/api.go`
- [X] T098 [P] [US5] Implement Copy as cURL generation from HAR entries in `public/app/features/support-bundles/viewer/curl.ts`
- [X] T099 [P] [US5] Build `HarViewer` (request list with method/URL/status/time, detail pane with headers, timing, `_tls` chain, body as text via React text nodes only, Copy as cURL) in `public/app/features/support-bundles/viewer/HarViewer.tsx`
- [X] T100 [P] [US5] Build `ConnectivitySummary` table from data-model.md §3 `ConnectivityResult` fields in `public/app/features/support-bundles/viewer/ConnectivitySummary.tsx`
- [X] T101 [US5] Build `BundleViewer` (file list from `/info`, pick renderer per contracts/bundle-archive.md "Viewer rendering contract", read-only `CodeEditor`/`<pre>` for text, unavailable state for encrypted bundles) accepting a data source of either the authenticated or the public API, in `public/app/features/support-bundles/viewer/BundleViewer.tsx`
- [X] T102 [US5] Add `getBundleFile` (authenticated and public) to `public/app/features/support-bundles/api/supportCenterApi.ts`, register `/admin/support/bundles/:uid` and `/support-bundles/:uid` viewer routes in `public/app/routes/routes.tsx`, and link bundle rows to the viewer (with `ShareLinksPanel` embedded) in `public/app/features/support-bundles/org/SupportPage.tsx` and `public/app/features/support-bundles/SupportBundles.tsx`
- [X] T103 [US5] Embed `BundleViewer` (public API mode) in the share page in `public/app/features/support-bundles/share/SharePage.tsx`

**Checkpoint**: Viewer works for authenticated users and through share links

---

## Phase 8: User Story 6 - Apply a signed diagnostic recipe (Priority: P3)

**Goal**: Admins paste a signed recipe, see it verified with plain-language steps, apply it to raise logger levels on all replicas for a bounded time, and get a delayed bundle (optionally shared); Stop now reverts everything.

**Independent Test**: Sign a recipe with a key configured in `recipe_publisher_keys`, apply it, confirm the logger level changes without restart, then expires or is stopped, and the bundle step runs (quickstart.md §5 steps 3–7).

### Tests for User Story 6

- [X] T104 [P] [US6] Write `SetFilterOverrides` and `KnownLoggerNames` tests (overrides merged into handler filters, most verbose wins, clearing restores configured filters) in `pkg/infra/log/log_test.go`
- [X] T105 [P] [US6] Write JCS tests against RFC 8785 vectors restricted to strings, booleans, integers, arrays and objects (key ordering by UTF-16 code units, escaping, float rejection) in `pkg/services/supportbundles/recipes/jcs_test.go`
- [X] T106 [P] [US6] Write parse and verify tests for every refusal reason in contracts/http-api.md §3 (`untrusted_publisher`, `invalid_signature`, `expired`, `malformed`, `unknown_field`, `unknown_step`, `duration_out_of_range`, `instance_collector_in_org`, `unknown_logger`, `trace_not_allowed`, `endpoint_invalid`), duplicate JSON keys, modified field after signing, and plain-language step descriptions, in `pkg/services/supportbundles/recipes/verify_test.go`
- [X] T107 [P] [US6] Write `TestIntegrationSupportRecipeRunStore` (duplicate active `(org_id, recipe_id)` refused, `max_active_log_overrides` limit, stop sets `stopped` on overrides, due-bundle query) in `pkg/services/supportbundles/recipes/runstore_test.go`
- [X] T108 [P] [US6] Write reconciler and scheduler tests with `synctest` (10 s reconcile applies/expires overrides, toggle off restores levels, bundle step runs when due including after downtime, stopped run skips bundle, completion/failed state transitions) in `pkg/services/supportbundles/recipes/reconciler_test.go` and `pkg/services/supportbundles/recipes/scheduler_test.go`
- [X] T109 [P] [US6] Write recipe API tests (verify/apply/runs/stop authorisation per scope, cross-org run access → 404, 409 on duplicate apply and override limit, reveal link once then 410) in `pkg/services/supportbundles/supportbundlesimpl/api_recipes_test.go`
- [X] T110 [P] [US6] Write Jest/RTL tests for the recipes page (paste → verified banner and steps, refusal reason shown, Apply disabled until verified) and status card (countdowns, pending bundle time, Stop now, Reveal link once) in `public/app/features/support-bundles/recipes/RecipesPage.test.tsx` and `public/app/features/support-bundles/recipes/RecipeStatusCard.test.tsx`

### Implementation for User Story 6

- [X] T111 [P] [US6] Add `SetFilterOverrides(map[string]string) error` and `KnownLoggerNames() []string` (research.md R-10) in `pkg/infra/log/log.go`
- [X] T112 [P] [US6] Implement RFC 8785 canonicalisation for the restricted recipe schema in `pkg/services/supportbundles/recipes/jcs.go`
- [X] T113 [P] [US6] Define `Recipe` and the `Step` tagged union with strict decoding (unknown fields and duplicate keys refused) and per-field validation of data-model.md §6 `Recipe.id`, `Recipe.title`, `Recipe.keyId`, `Recipe.expiresAt`, `Recipe.steps`, `LogLevelStep.logger`, `LogLevelStep.level`, `LogLevelStep.durationMinutes`, `EndpointStep.url`, `CollectorStep.collector`, `BundleStep.afterMinutes`, `BundleStep.collectors`, `BundleStep.share` (also contracts/recipe-format.md "Fields") in `pkg/services/supportbundles/recipes/recipe.go`
- [X] T114 [P] [US6] Add the built-in Grafana Labs Support public key (origin `builtin`) and parsing of `recipe_publisher_keys` into configured publishers (origin `configured`; invalid entries skipped with a warning) with key ID computed per data-model.md §5 `support_recipe_publisher.key_id`, in `pkg/services/supportbundles/recipes/builtin.go` and `pkg/services/supportbundles/recipes/publishers.go`
- [X] T115 [P] [US6] Implement the test-only signer (key pair generation, document signing, key ID) in `pkg/services/supportbundles/recipes/recipestest/signer.go`
- [X] T116 [US6] Implement `Verify(ctx, document, context)` (structure, trust set lookup through a `TrustSet` interface — built-in ∪ configured for now, org publishers added in US7 — Ed25519 signature over JCS bytes, expiry, step rules incl. scope/collector/logger/trace/endpoint checks, plain-language step descriptions) in `pkg/services/supportbundles/recipes/verify.go`
- [X] T117 [US6] Implement the recipe run and override store with data-model.md §7 `support_recipe_run.state`, `support_recipe_run.scope`, `support_recipe_run.recipe_id`, `support_recipe_run.recipe_canonical`, `support_recipe_run.publisher_origin`, `support_recipe_run.bundle_due`, `support_recipe_run.bundle_uid`, `support_recipe_run.share_link_uid`, `support_recipe_run.failure` and data-model.md §8 `support_log_override.logger`, `support_log_override.level`, `support_log_override.valid_until`, `support_log_override.stopped`, including the duplicate-run and active-override-limit checks inside the apply transaction (data-model.md §7 and §8 "Rules") in `pkg/services/supportbundles/recipes/runstore.go`
- [X] T118 [US6] Implement `Apply` (re-verify the same document, insert run and overrides, compute bundle due time) and `Stop` (stop overrides, cancel pending bundle, state `stopped`) in `pkg/services/supportbundles/recipes/service.go`
- [X] T119 [US6] Implement the per-replica override reconciler (every 10 s, most verbose active override per logger, fall back to configured filters, not started when toggle off) in `pkg/services/supportbundles/recipes/reconciler.go`
- [X] T120 [US6] Implement the `serverlock`-guarded scheduler (every 30 s, due runs → build bundle in the run's org/scope with `creator` = applier and data-model.md §1 `support_bundle.recipe_run_uid` set, endpoint/collector steps merged, `recipe.json` written; if `share`, create a link storing data-model.md §4 `support_bundle_share_link.token_reveal_encrypted` via the secrets service and `support_bundle_share_link.recipe_run_uid`; run state transitions per data-model.md §7) in `pkg/services/supportbundles/recipes/scheduler.go`
- [X] T121 [US6] Add `recipe.json` support (run UID, recipe ID, publisher name/origin) to the bundle builder and an internal `CreateForRecipe` entry point in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go` and `pkg/services/supportbundles/supportbundlesimpl/service.go`
- [X] T122 [US6] Add the recipe endpoints `POST /api/support-recipes/verify`, `POST /api/support-recipes/apply`, `GET /api/support-recipes/runs`, `GET /api/support-recipes/runs/:uid`, `POST /api/support-recipes/runs/:uid/stop` (contracts/http-api.md §3) and `POST /api/support-bundles/:uid/share-links/:linkUid/reveal` (wipes the encrypted token after first reveal) in `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T123 [US6] Start the reconciler and scheduler from `Service.Run`, inject the secrets service, and run `make gen-go`, in `pkg/services/supportbundles/supportbundlesimpl/service.go`
- [X] T124 [US6] Add audit lines for recipe applied/stopped and usage stats `stats.support_recipes.applied.{builtin,configured,org}.count` in `pkg/services/supportbundles/recipes/service.go`
- [X] T125 [P] [US6] Add RTK Query endpoints `verifyRecipe`, `applyRecipe`, `listRecipeRuns`, `getRecipeRun`, `stopRecipeRun`, `revealShareLink` in `public/app/features/support-bundles/api/supportCenterApi.ts`
- [X] T126 [US6] Build `RecipeStatusCard` (per-override countdown, pending bundle time, produced bundle link, Stop now, Reveal link once for users with share permission) in `public/app/features/support-bundles/recipes/RecipeStatusCard.tsx`
- [X] T127 [US6] Build `RecipesPage` (paste or upload, "Verified · <publisher>" banner, plain-language steps, refusal reason, explicit Apply, list of runs with status cards) for org and instance context in `public/app/features/support-bundles/recipes/RecipesPage.tsx`, enable the Recipes tab in `public/app/features/support-bundles/org/SupportPage.tsx`, and register `/support-bundles/recipes` in `public/app/routes/routes.tsx`

**Checkpoint**: Recipes verify, apply, revert and produce bundles on all replicas; SC-006 verified

---

## Phase 9: User Story 7 - Trusted recipe publishers for internal support teams (Priority: P3)

**Goal**: Org admins with the publishers permission add and delete Ed25519 publisher keys trusted only in their org; built-in and configured publishers are read-only.

**Independent Test**: Add a publisher key in org A, verify a recipe signed with it in org A (accepted, labelled as org-added) and in org B (refused as untrusted) (quickstart.md §5 steps 1–4).

### Tests for User Story 7

- [X] T128 [P] [US7] Write `TestIntegrationSupportRecipePublisherStore` (unique `(org_id, key_id)`, same key in another org allowed, delete scoped to org) in `pkg/services/supportbundles/recipes/publisherstore_test.go`
- [X] T129 [P] [US7] Write display-name imitation tests (NFKC, case folding, stripping non-alphanumerics, containment both ways, deny list `grafana`/`grafanalabs`) and per-org trust set tests (org A publisher trusted in A only; key ID clash with built-in/configured refused) in `pkg/services/supportbundles/recipes/publishers_test.go`
- [X] T130 [P] [US7] Write publisher API tests (list includes read-only built-in/configured; 400 bad key; 409 key ID in trust set; 422 imitation name; delete of built-in/configured or other org → 404; requires `support.publishers:write`) in `pkg/services/supportbundles/supportbundlesimpl/api_publishers_test.go`
- [X] T131 [P] [US7] Write Jest/RTL tests for the publishers page (read-only rows for built-in/configured, add form errors, delete) in `public/app/features/support-bundles/publishers/PublishersPage.test.tsx`

### Implementation for User Story 7

- [X] T132 [US7] Implement the org publisher store with data-model.md §5 `support_recipe_publisher.org_id`, `support_recipe_publisher.key_id`, `support_recipe_publisher.display_name`, `support_recipe_publisher.public_key` (key ID always computed, never taken from input) in `pkg/services/supportbundles/recipes/publisherstore.go`
- [X] T133 [US7] Implement the display-name imitation check and the per-org `TrustSet` (built-in ∪ configured ∪ publishers of org O; instance context excludes org publishers; org-added publishers flagged so the banner says "(added by this org)") in `pkg/services/supportbundles/recipes/publishers.go`, and use it from `pkg/services/supportbundles/recipes/verify.go`
- [X] T134 [US7] Add `GET/POST/DELETE /api/support-recipes/publishers` with org(`support.publishers:write`) authorisation and audit lines for publisher added/removed (contracts/http-api.md §4) in `pkg/services/supportbundles/supportbundlesimpl/api_publishers.go`, registered from `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T135 [P] [US7] Add RTK Query endpoints `listPublishers`, `addPublisher`, `deletePublisher` in `public/app/features/support-bundles/api/supportCenterApi.ts`
- [X] T136 [US7] Build `PublishersPage` (table with key ID, display name, origin, creator, created time; add form for base64 key and display name; delete for org rows only) in `public/app/features/support-bundles/publishers/PublishersPage.tsx`, enable the Trusted publishers tab (shown with `support.publishers:write`) in `public/app/features/support-bundles/org/SupportPage.tsx`, and show "(added by this org)" in the verified banner in `public/app/features/support-bundles/recipes/RecipesPage.tsx`

**Checkpoint**: All seven user stories work independently

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end coverage, i18n, docs, security review and validation across all stories

- [X] T137 [P] Write the Playwright journey (org admin creates bundle → opens viewer → creates share link → opens it in a signed-out context → downloads → revokes → link shows "not found") in `e2e-playwright/various-suite/support-center.spec.ts`
- [X] T138 [P] Run `make i18n-extract` and commit the new strings in `public/locales/en-US/grafana.json`
- [X] T139 [P] Update the support bundle docs (Administration → Support, collector scopes, connectivity check, share links, recipes, trusted publishers, new settings) in a new page `docs/sources/troubleshooting/support-center/index.md` (linked from `docs/sources/troubleshooting/_index.md`; no support bundle page exists today) and the RBAC actions/roles reference in `docs/sources/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/index.md` (separate docs PR; follow `docs/AGENTS.md`)
- [X] T140 [P] Document the new `[support_bundles]` keys in `docs/sources/setup-grafana/configure-grafana/_index.md`
- [X] T141 Add a toggle-off regression test (no new routes, no new grants, no ring buffer/reconciler/scheduler, existing share links 404, server admin flow unchanged; FR-049) in `pkg/services/supportbundles/supportbundlesimpl/toggle_off_test.go`
- [X] T142 Review all new handlers and components for XSS (no `dangerouslySetInnerHTML`, text-only rendering), token leakage (no token in logs, paths or referrers), SSRF and SQL parameterisation, and fix findings in the affected files under `pkg/services/supportbundles/` and `public/app/features/support-bundles/`
- [X] T143 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, `go test ./pkg/services/supportbundles/... ./pkg/infra/httpclient/harcapture/... ./pkg/services/pluginsintegration/clientmiddleware/...`, `(cd pkg/infra/log && go test ./...)` and `pnpm exec jest --no-watch public/app/features/support-bundles`, fixing failures in the affected files
- [X] T144 Run the manual and HA scenarios in `specs/001-support-center/quickstart.md` and record any deviations as follow-up tasks in `specs/001-support-center/tasks.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)** and **US2 (Phase 4)**: Depend on Foundational only; both P1
- **US3 (Phase 5)**: Depends on Foundational; its create-form task T074 extends US1's `OrgBundleCreate.tsx`
- **US4 (Phase 6)**: Depends on Foundational and on completed bundles (US1 or US2); T092 depends on T096 (US5)
- **US5 (Phase 7)**: Depends on the manifest recorded in T041 (US1); T103 depends on T091 (US4); HAR/summary rendering is most useful after US3
- **US6 (Phase 8)**: Depends on Foundational and US1 (bundle creation); the `share: true` path of T120 depends on the share link store (T082, US4); endpoint steps use US3's validation (T072)
- **US7 (Phase 9)**: Depends on US6 (verification and `TrustSet` interface in T116)
- **Polish (Phase 10)**: Depends on all desired stories

### User Story Dependencies

```text
Setup → Foundational ─┬─▶ US1 (P1) ─┬─▶ US3 (P2) ─────────────┐
                      │             ├─▶ US4 (P2) ◀─▶ US5 (P2)  ├─▶ US6 (P3) ─▶ US7 (P3) ─▶ Polish
                      └─▶ US2 (P1) ─┘                          │
```

US4 and US5 only touch each other in two integration tasks (T092, T103); the rest of each story is independent.

### Within Each User Story

- Tests first; they should fail before implementation
- Stores/models before services, services before HTTP handlers, handlers before frontend
- `make gen-go` after any `ProvideService` signature change (T029, T073, T123)
- Backend tasks and frontend tasks of a story go into separate PRs (plan.md "Delivery slices")

### Parallel Opportunities

- Setup: T002 and T003 in parallel after T001
- Foundational: all test tasks T004–T009 in parallel; collector migrations T014–T020 in parallel after T012/T013; T025, T026, T030 in parallel
- US1: T031–T036 in parallel; T037, T046, T047 in parallel with backend work
- US2: T051–T053 in parallel; T057 in parallel with backend tasks
- US3: T059–T064 in parallel; T065–T069 in parallel (different packages/files)
- US4: T075–T080 in parallel; T081, T083, T089 in parallel
- US5: T093–T095 in parallel; T098–T100 in parallel
- US6: T104–T110 in parallel; T111–T115 in parallel
- US7: T128–T131 in parallel; T135 in parallel with backend tasks
- Once Foundational is done, US1 and US2 can be staffed in parallel, then US3, US4 and US5 in parallel

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Org-isolation API matrix test in pkg/services/supportbundles/supportbundlesimpl/api_test.go"
Task: "plugins org filtering tests in pkg/services/supportbundles/supportbundlesimpl/collectors_test.go"
Task: "folder-stats org filtering tests in pkg/services/folder/folderimpl/folder_test.go"
Task: "Server log org filter tests in pkg/services/supportbundles/supportbundlesimpl/serverlogs_test.go"
Task: "Org Support page tests in public/app/features/support-bundles/org/SupportPage.test.tsx"

# Independent implementation pieces together:
Task: "folder-stats org filter in pkg/services/folder/folderimpl/folder.go"
Task: "RTK Query slice in public/app/features/support-bundles/api/supportCenterApi.ts"
Task: "e2e selectors in packages/grafana-e2e-selectors/src/selectors/pages.ts"
```

## Parallel Example: User Story 3

```bash
Task: "harcapture body cap/TLS/redaction hook in pkg/infra/httpclient/harcapture/harcapture.go"
Task: "CheckHealth capture in pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go"
Task: "Guard in pkg/services/supportbundles/connectivity/guard.go"
Task: "Prober in pkg/services/supportbundles/connectivity/prober.go"
Task: "Summary types in pkg/services/supportbundles/connectivity/summary.go"
```

## Parallel Example: User Story 6

```bash
Task: "SetFilterOverrides/KnownLoggerNames in pkg/infra/log/log.go"
Task: "JCS in pkg/services/supportbundles/recipes/jcs.go"
Task: "Recipe types and strict decoding in pkg/services/supportbundles/recipes/recipe.go"
Task: "Built-in and configured publishers in pkg/services/supportbundles/recipes/builtin.go"
Task: "Test signer in pkg/services/supportbundles/recipes/recipestest/signer.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart.md §1 and the org-isolation matrix test
5. Because US2 is also P1 and protects backward compatibility, ship US1 together with US2 before enabling the toggle anywhere

### Incremental Delivery (matches plan.md delivery slices)

1. BE-1: Setup + Foundational + US1/US2 backend → FE-1: US1/US2 frontend
2. BE-2: US3 backend → FE: connectivity form section (T074)
3. BE-3: US4 + US5 backend → FE-2: viewer, share panel, public share page
4. BE-4: US6 + US7 backend → FE-3: recipes and publishers UI
5. Polish: E2E spec, i18n, docs PR, security review, quickstart validation

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Then: Developer A on US1, Developer B on US2
3. Then: A on US3, B on US4, C on US5
4. Then: US6 followed by US7

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a user story for traceability
- Use `testing/synctest` for every time-based behaviour (TTL, reconciler, scheduler, timeouts); no sleeps
- Only `TestIntegration*` for SQL stores; pure logic tests run in the normal suite
- Comments only explain "why"; no links in code comments
- Stop for human approval before any `git push`

## Implementation Notes and Follow-ups

Decisions and deviations recorded during `/speckit-implement`:

- **T001**: The toggle is registered as `grafana.supportCenter` (`featuremgmt.FlagGrafanaSupportCenter`) because the registry requires the `component.flagName` format. The frontend flag is generated into the OpenFeature files (`openfeature.gen.ts`, `openfeature-types.gen.d.ts`) instead of `featureToggles.gen.ts`.
- **T011**: `TestOSSMigrationIDsGolden` fails until the golden file is regenerated. The repository rule says a human must run `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`. Follow-up for a human reviewer.
- **T045/T056**: Both nav entries live under Administration → General: `support-center` (org, `/admin/support`) and `support-bundles` (instance, `/support-bundles`). The help-menu entry is kept only while the toggle is off. The frontend static nav builder (`public/app/core/navtree/sections`) mirrors this. It approximates `server_admin_only` with "is server admin" because the frontend cannot read that setting.
- **T086**: Public share routes are registered from `supportbundlesimpl` (still with `reqNoAuth`) instead of `pkg/api/api.go`, because `pkg/api` cannot import the service without an import cycle.
- **T085**: A share link cannot be created for a bundle that has already expired (`409`). Otherwise the link would keep the bundle for a full link lifetime.
- **T114**: The built-in Grafana Labs Support public key in `recipes/builtin.go` is a placeholder. It must be replaced with the real key before release (follow-up).
- **T137**: The Playwright spec (`e2e-playwright/various-suite/support-center.spec.ts`) was written but not run in this environment.
- **T138**: Strings were extracted with the repository's i18n extraction into `public/locales/en-US/grafana.json`.
- **T143**: `go build ./pkg/...`, `go vet`, gofmt, all Support Center Go packages (with `-race`), the `pkg/infra/log` module, navtree/orgimpl/folderimpl/featuremgmt tests, Jest (support-bundles and navtree), ESLint/Prettier on the changed files and `pnpm typecheck` all pass. `golangci-lint` (`make lint-go`) is not installed in this environment and was not run.
- **T144**: The manual and HA scenarios in quickstart.md need a running multi-replica deployment and were not run here. Follow-up: run quickstart.md §1–§7 before turning the toggle on anywhere.
- Follow-up: `ensureBackfill` imports legacy KV-only bundles once per process. Bundles created afterwards by a toggle-off replica during a rolling upgrade are imported only after a restart.
