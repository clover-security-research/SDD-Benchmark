---

description: "Task list for Support Center — self-service support bundles, connectivity checks, share links and diagnostic recipes"
---

# Tasks: Support Center — self-service support bundles, connectivity checks, share links and diagnostic recipes

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (http-api.md, collector-interface.md, configuration.md, recipe-format.md, ui-routes.md), quickstart.md

**Tests**: Test tasks are included. The spec does not demand TDD explicitly, but the repository's binding guidance (`AGENTS.md` › Principles, plan gate G2) requires tests for new functionality, `testing/synctest` for time-based Go logic, `TestIntegration*` for SQL stores, and the `frontend-testing-strategy` skill for frontend tests. Decision recorded here because nobody was available to confirm it: tests are written first within each story and must fail before the implementation tasks that follow them.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Delivery slices from plan.md map onto phases as follows: B1 → Phases 1–2 + US1 + US2 (backend), B2 → US3 (backend), B3 → US4 + US5 (backend), B4 → US6 + US7 (backend), B5 → Polish, F1–F3 → the frontend tasks of the matching stories. Backend and frontend tasks of a story ship in separate PRs (AGENTS.md).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names its exact file path(s)
- Field constraints are cited as `data-model.md §<section> <entity>.<field>`; data-model.md is the canonical source and constraints are not restated unless a task narrows them

## Path Conventions

Grafana monorepo: Go backend under `pkg/`, React frontend under `public/app/`, shared packages under `packages/`, Playwright under `e2e-playwright/`. Short forms used below:

- `SB` = `pkg/services/supportbundles`
- `SBI` = `pkg/services/supportbundles/supportbundlesimpl`
- `SC` = `public/app/features/support-center`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration keys and SQL schema that everything else builds on

- [X] T001 Add the `supportCenter` feature toggle (stage experimental, owner `grafanaOperatorExperienceSquad`, `Generate{LegacyGo: true, LegacyFrontend: true}`) per contracts/configuration.md › Feature toggle in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` and commit the regenerated files (`pkg/services/featuremgmt/toggles_gen.*`, `packages/grafana-data/src/types/featureToggles.gen.ts`)
- [X] T002 [P] Add the new `[support_bundles]` keys with their defaults and comments (`org_bundles_enabled`, `share_links_enabled`, `share_link_ttl`, `server_log_lines`, `connectivity_max_endpoints`, `connectivity_check_concurrency`, `connectivity_check_timeout`, `connectivity_blocked_cidrs`, `connectivity_blocked_hosts`, `connectivity_allowed_cidrs`, `recipe_publisher_keys`, `log_override_poll_interval`) per contracts/configuration.md to `conf/defaults.ini` and `conf/sample.ini`
- [X] T003 [P] Create the typed config loader `supportCenterConfig` (parse every key from contracts/configuration.md, apply the documented ranges, log and fall back to the default on invalid values, never fail startup) in `pkg/services/supportbundles/supportbundlesimpl/config.go` with table tests in `pkg/services/supportbundles/supportbundlesimpl/config_test.go`
- [X] T004 Create the migration file with all five tables and every migration ID listed at the top of data-model.md, using the column types for `data-model.md §1 support_bundle.*`, `§4 support_bundle_share.*`, `§5 support_recipe_publisher.*`, `§7 support_recipe_run.*` and `§8 support_log_override.*`, in `pkg/services/sqlstore/migrations/supportcenter_mig.go`, and register it in `pkg/services/sqlstore/migrations/migrations.go`
- [X] T005 Add the new migration IDs to the golden list in `pkg/services/sqlstore/migrations/migration_ids_golden_test.go` and run `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden` (depends on T004)
- [X] T006 [P] Create the per-request toggle helper (`isSupportCenterEnabled(ctx)` via `openfeature.NewDefaultClient().Boolean`, plus a `requireSupportCenter` route middleware that answers 404 when off, per research R-01) in `pkg/services/supportbundles/supportbundlesimpl/toggle.go` with tests in `pkg/services/supportbundles/supportbundlesimpl/toggle_test.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Collector contract, bundle metadata store, per-bundle authorisation, RBAC, redaction and the scope-aware bundler that every user story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

- [X] T007 [P] Write registry tests for `CollectorsForScope` (org ⇒ org-scoped + always-included, instance ⇒ all, sorted by UID, empty scope treated as instance) and `ValidateCollectors` (instance collector in org scope ⇒ `ErrCollectorNotAllowed` naming the UID; unknown UIDs ignored) in `pkg/services/supportbundles/bundleregistry/service_test.go`
- [X] T008 [P] Write `TestIntegrationSupportBundleStore` covering insert/get/list-by-org newest first/list-all/update-state/delete and the invariant of `data-model.md §1 support_bundle.scope` with `support_bundle.org_id` in `pkg/services/supportbundles/supportbundlesimpl/store_sql_test.go`
- [X] T009 [P] Write `canAccessBundle` table tests (same-org org bundle, other-org org bundle, instance bundle from org route, server admin on instance routes, `server_admin_only` true/false, failures map to `ErrBundleNotFound`) per research R-03 in `pkg/services/supportbundles/supportbundlesimpl/authz_test.go`
- [X] T010 [P] Write fixed-role grant tests for `org_bundles_enabled` true/false × `server_admin_only` true/false, including the new share action and publishers role per contracts/configuration.md › RBAC, in `pkg/services/supportbundles/supportbundlesimpl/models_test.go`
- [X] T011 [P] Write redaction tests (settings rule, every header name and query-parameter pattern listed in `data-model.md §3 HAR entry` Redaction, URL user-info, bearer/basic in log lines, `password|secret|token|key` fields in logfmt and JSON lines, `gsb_` share tokens) in `pkg/services/supportbundles/redact/redact_test.go`

### Implementation for Foundational

- [X] T012 Extend the collector contract exactly as contracts/collector-interface.md: `CollectorScope`, `CollectorParams`, `SupportFile`, `SupportItem.Files`, `Collector.Scope`, `Collector.ScopedFn`, `Collector.EffectiveScope()` (`data-model.md §2 Collector.Scope`, `Collector.ScopedFn`, `Collector.IncludedByDefault`), and add `OrgID`, `Scope`, `Collectors`, `Size`, `Encrypted`, `ErrorReason`, `RecipeRunUID`, `Shares` fields to the `Bundle` type per contracts/http-api.md › Common schemas, in `pkg/services/supportbundles/interface.go`
- [X] T013 Implement `CollectorsForScope` and `ValidateCollectors`/`ErrCollectorNotAllowed` in `pkg/services/supportbundles/bundleregistry/service.go` (depends on T012; makes T007 pass)
- [X] T014 [P] Update the fake to the new contract (scope, `ScopedFn`, `CollectorsForScope`) in `pkg/services/supportbundles/supportbundlestest/fake.go` (depends on T012)
- [X] T015 Implement the SQL metadata store for `support_bundle` (`Insert`, `Get(uid)`, `ListByOrg(orgID)` newest first, `ListAll`, `UpdateState`, `Delete`) honouring `data-model.md §1 support_bundle.uid`, `support_bundle.org_id`, `support_bundle.scope`, `support_bundle.state`, `support_bundle.error_reason`, `support_bundle.creator_login`, `support_bundle.creator_user_id`, `support_bundle.collectors`, `support_bundle.options`, `support_bundle.size_bytes`, `support_bundle.encrypted`, `support_bundle.built_by`, `support_bundle.recipe_run_uid`, `support_bundle.expires_at`, with parameterised xorm queries, in `pkg/services/supportbundles/supportbundlesimpl/store_sql.go` (depends on T004; makes T008 pass)
- [X] T016 Keep the kvstore archive document format unchanged (`data-model.md §1` Storage) and add `GetArchive(uid)`/`PutArchive`/`DeleteArchive`/`ListKeys` helpers used by the SQL-backed service in `pkg/services/supportbundles/supportbundlesimpl/store.go`
- [X] T017 Add `ActionShare` (`support.bundles:share`), `ActionPublishersRead`, `ActionPublishersWrite`, the existing reader/writer roles with share added to writer, the new `fixed:support.bundles:publishers:writer` role, and the grant logic driven by `org_bundles_enabled`/`server_admin_only` per contracts/configuration.md › RBAC in `pkg/services/supportbundles/supportbundlesimpl/models.go` (makes T010 pass)
- [X] T018 Implement `isInstanceEligible(user)` (`IsGrafanaAdmin || !server_admin_only`) and `canAccessBundle(user, bundle, action, routeContext)` returning `ErrBundleNotFound` on every refusal, per research R-03 and FR-008, in `pkg/services/supportbundles/supportbundlesimpl/authz.go` (depends on T015, T017; makes T009 pass)
- [X] T019 [P] Implement the shared redaction package (`Settings`, `HeaderValue(name, secureHeaderNames)`, `QueryParams(url)`, `URLUserInfo`, `LogLine`, `ShareTokens`, placeholder `setting.RedactedPassword`) per `data-model.md §3 HAR entry` Redaction and FR-019/FR-020 in `pkg/services/supportbundles/redact/redact.go` (makes T011 pass)
- [X] T020 Make the service scope-aware: `Create(ctx, CreateRequest{Scope, OrgID, Collectors, Endpoints, Datasources, Requester, RecipeRunUID})` writes a `support_bundle` row plus the KV document, validates collectors with `ValidateCollectors` before anything is created (FR-005), always adds `IncludedByDefault` collectors, and `Get`/`List`/`Remove` read SQL metadata; inject `clock func() time.Time` (research R-15) in `pkg/services/supportbundles/supportbundlesimpl/service.go` (depends on T013, T015, T016)
- [X] T021 Update the bundler: call `ScopedFn` with `CollectorParams` (falling back to `Fn`), support multi-file `SupportItem.Files` (reject `..` and absolute paths), pass every file through `redact` before tar (FR-020), turn collector errors and panics into `errors/<uid>.txt`, write `manifest.json` (scope, orgId, collectors, builtBy, createdAt, file list per `data-model.md §3`), and on completion record `data-model.md §1 support_bundle.size_bytes`, `support_bundle.encrypted`, `support_bundle.built_by`, `support_bundle.state`, `support_bundle.error_reason`, in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go` (depends on T019, T020)
- [X] T022 Extend bundler tests (ScopedFn precedence, multi-file output, panic → `errors/<uid>.txt` and bundle still `complete`, manifest contents, redaction applied to every file, archive failure → `error` with reason) in `pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go` (depends on T021)
- [X] T023 Wire the new dependencies (`db.DB`, `prometheus.Registerer`, config loader) into `ProvideService` and regenerate with `make gen-go` in `pkg/server/wire_core.go` and `pkg/server/wire_gen.go` (depends on T020)
- [X] T024 [P] Add the frontend types (`Bundle` with `orgId`, `scope`, `collectors`, `size`, `encrypted`, `errorReason`, `recipeRunUid`, `shares`; `Collector.scope`; `ShareLink`, `FileEntry`, `FileContent`, `VerifyResult`, `RecipeRun`, `Publisher` per contracts/http-api.md) in `public/app/types/supportBundles.ts`
- [X] T025 Create the RTK Query API skeleton (`createApi` + `createBaseQuery` from `@grafana/api-clients/rtkq`, `SupportContext = 'org' | 'instance'` selecting `/api/org/support` or `/api/support-bundles` / `/api/admin/support`, tag types `Bundle`, `Share`, `RecipeRun`, `Publisher`) and register its reducer/middleware in the store in `public/app/features/support-center/api/supportCenterApi.ts` (depends on T024)
- [X] T026 [P] Add `pages.SupportCenter.*` selectors (new bundle button, collector checkbox, share button, share URL field, revoke button, recipe textarea, verify, apply, stop now, publisher add) per contracts/ui-routes.md › i18n and e2e selectors in `packages/grafana-e2e-selectors/src/selectors/pages.ts`

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - Org admin creates an org-scoped support bundle (Priority: P1) 🎯 MVP

**Goal**: An Org Admin who is not a server admin creates, lists, downloads and deletes bundles for their current org from Administration → Support; contents are limited to that org plus instance-level facts.

**Independent Test**: quickstart.md S1 — sign in as `dana` (Admin of org A only), create a default bundle, download it, confirm `manifest.json` says `scope: org` and `plugins.json`/`folders.json` mention only org A; cross-org and instance bundle UIDs give the same 404 as a random UID; `eve` (Editor) gets no access.

### Tests for User Story 1 ⚠️

- [X] T027 [P] [US1] Write org API tests: collectors list contains only org-scoped + always-included; create returns 201 with `scope:"org"` and the caller's org; `{"collectors":["settings"]}` returns 400 naming `settings` and creates no row; get/archive/delete of another org's bundle or an instance bundle returns a body identical to a random UID; Editor gets 403; `org_bundles_enabled=false` refuses; toggle off ⇒ 404, in `pkg/services/supportbundles/supportbundlesimpl/api_org_test.go`
- [X] T028 [P] [US1] Write collector tests: `plugins` in org scope returns only `params.OrgID` settings and in instance scope is byte-for-byte unchanged; `basic` contains only instance-level facts (version, edition, OS/arch, database type, `built_by`, enabled features) in both scopes, in `pkg/services/supportbundles/supportbundlesimpl/collectors_test.go`
- [X] T029 [P] [US1] Write a test that the `folder-stats` collector in org scope lists only the bundle org's folders and in instance scope matches the previous output in `pkg/services/folder/folderimpl/folder_supportbundle_test.go`
- [X] T030 [P] [US1] Write component tests for the org bundle list (newest first, state/creator/size/expiry/collectors/share status columns, polling while pending, Download/Delete actions) in `public/app/features/support-center/components/BundleList.test.tsx`
- [X] T031 [P] [US1] Write component tests for the New bundle drawer (always-included checked and disabled, defaults pre-checked, only org collectors offered, server 400 message shown next to the named collector) in `public/app/features/support-center/components/NewBundleDrawer.test.tsx`

### Implementation for User Story 1

- [X] T032 [P] [US1] Classify collectors per `data-model.md §2 Collector` classification table: `basic` (instance, always, default) gains `edition`, `database_type`, `built_by`, `enabled_features`; `settings` instance; `plugins` becomes `Scope=org` with a `ScopedFn` that queries `pluginsettings.GetArgs{OrgID}` in org scope, in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`
- [X] T033 [P] [US1] Set `Scope: instance` explicitly on the database collector in `pkg/services/supportbundles/supportbundlesimpl/db_collector.go`
- [X] T034 [P] [US1] Make `folder-stats` `Scope=org` with a `ScopedFn` that, in org scope, uses a service identity limited to `params.OrgID` with `folders:read` on `folders:*` (research R-04), leaving instance output unchanged, in `pkg/services/folder/folderimpl/folder.go`
- [X] T035 [US1] Implement the org routes `GET /api/org/support/collectors`, `GET|POST /api/org/support/bundles`, `GET|DELETE /api/org/support/bundles/:uid`, `GET /api/org/support/bundles/:uid/archive` per contracts/http-api.md §1, taking `data-model.md §1 support_bundle.org_id` only from `SignedInUser.GetOrgID()` (FR-003), checking `org_bundles_enabled`, wrapping with `requireSupportCenter` and `ac.Middleware`, and calling `canAccessBundle` on every per-bundle route, in `pkg/services/supportbundles/supportbundlesimpl/api_org.go` (makes T027 pass)
- [X] T036 [US1] Register the org routes from `registerAPIEndpoints` in `pkg/services/supportbundles/supportbundlesimpl/service.go` (depends on T035)
- [X] T037 [P] [US1] Serve the SPA for `/admin/support` and `/admin/support/*` (read or create in the current org, toggle on, `org_bundles_enabled`) per contracts/http-api.md §5 in `pkg/api/api.go`
- [X] T038 [P] [US1] Add the Administration nav item `support-center` → "Support" (`/admin/support`) and retitle/redirect the Help item per contracts/ui-routes.md › Navigation in `pkg/services/navtree/navtreeimpl/admin.go` and `pkg/services/navtree/navtreeimpl/navtree.go`, with tests in `pkg/services/navtree/navtreeimpl/navtree_test.go`
- [X] T039 [US1] Add org bundle endpoints (`getCollectors`, `listBundles`, `getBundle`, `createBundle`, `deleteBundle`, archive download URL helper) to `public/app/features/support-center/api/supportCenterApi.ts`
- [X] T040 [P] [US1] Implement `BundleList` (columns and actions per contracts/ui-routes.md › Bundles tab; 2 s polling while any bundle is pending; `context` prop) in `public/app/features/support-center/components/BundleList.tsx` (makes T030 pass)
- [X] T041 [P] [US1] Implement `NewBundleDrawer` (collector checklist from `…/collectors`, always-included locked, defaults pre-checked, server error placement) in `public/app/features/support-center/components/NewBundleDrawer.tsx` (makes T031 pass)
- [X] T042 [US1] Implement `OrgSupportPage` with the Bundles tab (Recipes and Trusted publishers tabs hidden until their stories land) using `useStyles2`, `t()`/`<Trans>` and the e2e selectors in `public/app/features/support-center/pages/OrgSupportPage.tsx` (depends on T039–T041)
- [X] T043 [US1] Add the `/admin/support` route (only when `config.featureToggles.supportCenter`) in `public/app/routes/routes.tsx`

**Checkpoint**: User Story 1 is fully functional — the MVP

---

## Phase 4: User Story 2 - Server admin keeps instance-wide bundles (Priority: P1)

**Goal**: Server admins keep creating instance-wide bundles with every collector from Server admin → Support; legacy bundles and download addresses keep working; non-eligible users are refused.

**Independent Test**: quickstart.md S2 — a bundle created on the base commit is listed as `scope: instance`, `orgId: 0` after upgrade and still downloads at `/api/support-bundles/<uid>`; `POST /api/support-bundles {"collectors":["settings","db"]}` returns 201 with legacy fields plus `orgId`/`scope`; `dana` gets 403; the list shows bundles of every org.

### Tests for User Story 2 ⚠️

- [X] T044 [P] [US2] Extend the legacy API tests: legacy body still creates `scope:"instance"`; response keeps `uid,state,creator,createdAt,expiresAt` and adds the new fields; non-eligible caller gets 403 on list/create; list returns org and instance bundles; `GET /api/support-bundles/:uid` streams for eligible admins and for the bundle org's admin, and redirects to `/support-bundles` for everyone else exactly as for a missing UID, in `pkg/services/supportbundles/supportbundlesimpl/api_test.go`
- [X] T045 [P] [US2] Write `TestIntegrationLegacyImport` (KV entries without rows become `data-model.md §1 support_bundle.scope`=`instance`/`support_bundle.org_id`=0 rows; idempotent via the `supportbundle_meta/legacy_import_done` marker; runs under serverlock) in `pkg/services/supportbundles/supportbundlesimpl/legacy_import_test.go`
- [X] T046 [P] [US2] Write a synctest cleanup test (hourly loop keeps ticking; expired bundles without shares are removed from SQL and KV; orphan KV entries removed once the import marker is set; pending bundles are never deleted) in `pkg/services/supportbundles/supportbundlesimpl/cleanup_test.go`
- [X] T047 [P] [US2] Write component tests for `InstanceSupportPage` (title "Server admin → Support", all collectors offered, Scope and Org columns) in `public/app/features/support-center/pages/InstanceSupportPage.test.tsx`

### Implementation for User Story 2

- [X] T048 [US2] Add the instance-eligibility check to every `/api/support-bundles*` route, the per-bundle `canAccessBundle` check (redirect for the browser download route, 404 elsewhere), `scope` on `GET /collectors`, all-bundle listing and the extended response per contracts/http-api.md §2 and research R-22, in `pkg/services/supportbundles/supportbundlesimpl/api.go` (makes T044 pass)
- [X] T049 [P] [US2] Implement the one-time legacy import under serverlock `support-bundles-legacy-import` per `data-model.md §1` Legacy import in `pkg/services/supportbundles/supportbundlesimpl/legacy_import.go` and invoke it from `Run` in `pkg/services/supportbundles/supportbundlesimpl/service.go` (makes T045 pass)
- [X] T050 [US2] Rewrite the cleanup loop in `Run` to tick hourly in a real loop (fixing the single-tick `select` bug, research R-19), delete per `data-model.md §1 support_bundle.expires_at` from SQL and KV, and remove orphan KV archives, in `pkg/services/supportbundles/supportbundlesimpl/service.go` (depends on T049; makes T046 pass)
- [X] T051 [US2] Add instance endpoints (all-collector list, all-bundle list, create, delete) to `public/app/features/support-center/api/supportCenterApi.ts` (context `instance`)
- [X] T052 [US2] Add Scope and Org columns to `BundleList` when `context === 'instance'` in `public/app/features/support-center/components/BundleList.tsx`
- [X] T053 [US2] Implement `InstanceSupportPage` (title "Server admin → Support", Bundles tab, `?new=1` opens the drawer) in `public/app/features/support-center/pages/InstanceSupportPage.tsx` (makes T047 pass)
- [X] T054 [US2] Route `/support-bundles` to `InstanceSupportPage` when the toggle is on (existing `SupportBundles` when off) and redirect `/support-bundles/create` to `/support-bundles?new=1` when on, in `public/app/routes/routes.tsx`
- [X] T055 [P] [US2] List the server admin "Support" entry among the server-admin pages of the Administration section for instance-eligible users in `pkg/services/navtree/navtreeimpl/admin.go`

**Checkpoint**: User Stories 1 and 2 both work independently; existing support-bundle tests pass unchanged (SC-009)

---

## Phase 5: User Story 3 - Default bundle includes server log and connectivity evidence (Priority: P1)

**Goal**: Every bundle gets a redacted, org-filtered server log excerpt; org-scoped bundles can include a connectivity check with per-data-source HAR traffic, up to 10 SSRF-guarded extra endpoints and a summary table.

**Independent Test**: quickstart.md S3 — in org A with one reachable and one unreachable data source, create a default bundle with two extra endpoints; check `server-log.txt` (only `orgId=A`, secrets redacted), `connectivity/datasources/<uid>.har` (credentials `*********`), `connectivity/endpoints.har`, and `connectivity/summary.json`; loopback/metadata endpoints are `blocked by policy`; bad endpoints give 400 naming the entry.

### Tests for User Story 3 ⚠️

- [X] T056 [P] [US3] Write ring-buffer tests (capacity bound, `orgId` extraction from keyvals, `RecentLines(&orgID)` filters out other orgs and org-less lines, `RecentLines(nil)` returns all, `total` reported when fewer lines exist) in `pkg/infra/log/ringbuffer_test.go`
- [X] T057 [P] [US3] Write a test that a request-context logger from `log.New(...).FromContext(ctx)` carries `orgId` after identity resolution in `pkg/services/contexthandler/contexthandler_test.go`
- [X] T058 [P] [US3] Write HAR capture tests (redactor hook applied in `ToHAR`, body capped per `data-model.md §3 HAR entry` `response.content.text` with `_truncated`/`size`, binary as base64, `_tls` chain, `_resolvedIP`, `timings.dns/connect/ssl`) in `pkg/infra/httpclient/harcapture/harcapture_test.go`
- [X] T059 [P] [US3] Write a test that `CheckHealth` sets `X-Grafana-HAR-Capture` and captures entries like `QueryData` in `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware_test.go`
- [X] T060 [P] [US3] Write outbound policy tests (loopback, link-local, 169.254.169.254, `fd00:ec2::254`, unspecified, multicast, metadata hostnames blocked; RFC 1918 allowed; `connectivity_blocked_cidrs`/`_hosts` with `*.` wildcard; `connectivity_allowed_cidrs` override; dial-time check defeats a rebinding resolver) in `pkg/services/supportbundles/supportbundlesimpl/connectivity/policy_test.go`
- [X] T061 [P] [US3] Write endpoint fetcher tests with `httptest` servers (GET only, 10-redirect cap, non-http(s) hop stops chain, redirect to blocked address → `blocked by policy` with hop recorded, 15 s timeout, no credentials or cookies sent, body capped) in `pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints_test.go`
- [X] T062 [P] [US3] Write connectivity collector tests with fakes (one HAR per data source named by UID, only selected UIDs checked, other-org UID rejected, hanging check recorded as failed while others complete, overall deadline ⇒ `not checked (time limit)`, panic isolated, summary rows populated) in `pkg/services/supportbundles/supportbundlesimpl/connectivity/collector_test.go`
- [X] T063 [P] [US3] Write server-log collector tests (org scope filtered, instance scope unfiltered, `server-log.json` has `replica`, `lines`, `requestedLines`, `orgFiltered`; bearer token and `gsb_` token redacted) in `pkg/services/supportbundles/supportbundlesimpl/serverlog_collector_test.go`
- [X] T064 [P] [US3] Extend org API tests for create validation (`ftp://x`, `not a url`, 11 endpoints ⇒ 400 naming the entry; data source UID from another org ⇒ 400) and for `GET /api/org/support/datasources` in `pkg/services/supportbundles/supportbundlesimpl/api_org_test.go`

### Implementation for User Story 3

- [X] T065 [P] [US3] Implement the bounded ring buffer `{time, orgID, line}` with console-format lines and `RecentLines(orgID *int64) ([]string, int)` per research R-05 in `pkg/infra/log/ringbuffer.go` (makes T056 pass)
- [X] T066 [US3] Attach the ring-buffer handler in `ReadLoggingConfig` at the default level and filters, sized from `[support_bundles] server_log_lines`, in `pkg/infra/log/log.go` (depends on T065)
- [X] T067 [P] [US3] Add `log.WithContextualAttributes(ctx, []any{"orgId", orgID})` once the identity is resolved in `pkg/services/contexthandler/contexthandler.go` (makes T057 pass)
- [X] T068 [P] [US3] Extend `harcapture` with a `Redactor` hook applied in `Buffer.ToHAR`, the 64 KB body cap and base64 binary handling, TLS chain capture and `httptrace` DNS/connect/TLS timings and resolved IP per `data-model.md §3 HAR entry` in `pkg/infra/httpclient/harcapture/harcapture.go` (makes T058 pass)
- [X] T069 [P] [US3] Add `CheckHealth` capture to `HTTPCaptureMiddleware` in `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go` (makes T059 pass)
- [X] T070 [P] [US3] Implement the outbound address policy (`Dialer.Control` IP check, pre-resolution of the target host when a proxy is configured, config-driven block/allow lists) per research R-09 in `pkg/services/supportbundles/supportbundlesimpl/connectivity/policy.go` (makes T060 pass)
- [X] T071 [P] [US3] Define the summary model with rows per `data-model.md §3 Connectivity summary row` fields `kind`, `name`, `uid`, `type`, `result`, `statusCode`, `dns`, `resolvedIP`, `latencyMs`, `tlsCertExpiry`, `reason`, `redirects`, `trafficFile` in `pkg/services/supportbundles/supportbundlesimpl/connectivity/summary.go`
- [X] T072 [US3] Implement the endpoint fetcher (dedicated client from instance outbound settings, no auth middleware, no cookie jar, `CheckRedirect` walker recording `data-model.md §3 Connectivity summary row.redirects`, HAR via `harcapture` with the redactor, writes `connectivity/endpoints.har`) in `pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go` (depends on T068, T070, T071; makes T061 pass)
- [X] T073 [US3] Implement the connectivity collector (`UID: connectivity`, `Scope: org`, default on): per data source `GetDataSource` in `params.OrgID`, `plugincontext.Provider.GetWithDataSource` with an org service identity, request validator, `CheckHealth` with `harcapture.WithCapture` and 15 s timeout, semaphore of `connectivity_check_concurrency`, overall `connectivity_check_timeout`, direct DNS/TLS probe for external plugins, data source secure header names passed to the redactor, writes `connectivity/datasources/<dsUID>.har` and `connectivity/summary.json`, in `pkg/services/supportbundles/supportbundlesimpl/connectivity/collector.go` (depends on T069, T071, T072; makes T062 pass)
- [X] T074 [P] [US3] Implement the server-log collector (`UID: server-log`, instance scope, always included) writing redacted `server-log.txt` and `server-log.json` with replica identity from `cfg.InstanceName` + hostname in `pkg/services/supportbundles/supportbundlesimpl/serverlog_collector.go` (depends on T065; makes T063 pass)
- [X] T075 [US3] Register the `server-log` and `connectivity` collectors, validate `data-model.md §1 support_bundle.options` (endpoints count against `connectivity_max_endpoints`, http/https absolute; data source UIDs in `support_bundle.org_id`) before creating the row, and pass `Endpoints`/`Datasources` through `CollectorParams`, in `pkg/services/supportbundles/supportbundlesimpl/service.go` (depends on T073, T074)
- [X] T076 [US3] Accept optional `endpoints` and `datasources` on both create routes and add `GET /api/org/support/datasources` (`[{uid,name,type}]` for the current org) in `pkg/services/supportbundles/supportbundlesimpl/api_org.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go` (depends on T075; makes T064 pass)
- [X] T077 [US3] Inject the plugin client, `plugincontext.Provider`, `datasources.DataSourceService` and request validator into `ProvideService` and regenerate with `make gen-go` in `pkg/server/wire_core.go` and `pkg/server/wire_gen.go` (depends on T075)
- [X] T078 [US3] Add `listDatasources` to `public/app/features/support-center/api/supportCenterApi.ts` and, when connectivity is selected, a data source multi-select (empty = all) and an "Additional endpoints" list with client-side http/https validation and server errors next to the named entry in `public/app/features/support-center/components/NewBundleDrawer.tsx`, with added cases in `public/app/features/support-center/components/NewBundleDrawer.test.tsx`

**Checkpoint**: All P1 stories are complete

---

## Phase 6: User Story 4 - Inspect a bundle in the browser (Priority: P2)

**Goal**: Users with read access view an unencrypted bundle's files in the browser as inert text, HAR request lists with Copy as cURL, and a connectivity summary table; encrypted bundles offer download only.

**Independent Test**: quickstart.md S4 — open a completed bundle; JSON renders as text, HAR as list + detail, summary as table; Copy as cURL output has redacted credentials; a `<script>` body shows as literal text; `…/files/content` returns JSON with `nosniff` and the CSP sandbox; an encrypted bundle returns 409 and the UI shows download only.

### Tests for User Story 4 ⚠️

- [X] T079 [P] [US4] Write file API tests (manifest listing with `kind`; JSON envelope with `encoding` utf8/base64; `truncated` above 5 MB; `Content-Type: application/json`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox; default-src 'none'`; unknown or `..` path ⇒ 404; encrypted ⇒ 409 `bundle is encrypted`; other-org bundle ⇒ not found) in `pkg/services/supportbundles/supportbundlesimpl/api_files_test.go`
- [X] T080 [P] [US4] Write Copy as cURL tests (POSIX single-quote escaping with `'\''`, pseudo-headers and `Content-Length` dropped, `*********` kept, binary body omitted with the `# body omitted (binary, N bytes)` comment) in `public/app/features/support-center/utils/curl.test.ts`
- [X] T081 [P] [US4] Write `HarViewer` tests (request list columns, detail pane headers/timings/TLS/body, `<script>alert(1)</script>` rendered as text with no DOM elements created, Copy as cURL writes to the clipboard) in `public/app/features/support-center/components/viewer/HarViewer.test.tsx`
- [X] T082 [P] [US4] Write `BundleViewer` tests (file tree, renderer chosen by `kind`, summary table, encrypted bundle shows the Alert and Download only) in `public/app/features/support-center/components/viewer/BundleViewer.test.tsx`

### Implementation for User Story 4

- [X] T083 [US4] Implement the shared file handlers (`listFiles(bundle)`, `fileContent(bundle, path)` streaming-decompress the tar.gz per request, kind detection json/text/har/summary/binary, 5 MB cap, safety headers, 409 for encrypted per `data-model.md §1 support_bundle.encrypted`) per research R-13 in `pkg/services/supportbundles/supportbundlesimpl/api_files.go` (makes T079 pass)
- [X] T084 [US4] Register `GET …/:uid/files` and `GET …/:uid/files/content?path=` on the org routes and the instance routes, behind `canAccessBundle`, in `pkg/services/supportbundles/supportbundlesimpl/api_org.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go` (depends on T083)
- [X] T085 [P] [US4] Implement `toCurl(harEntry)` per contracts/ui-routes.md › Copy as cURL in `public/app/features/support-center/utils/curl.ts` (makes T080 pass)
- [X] T086 [P] [US4] Implement `TextFileView` (read-only `CodeEditor` or `<pre>` with text nodes only) in `public/app/features/support-center/components/viewer/TextFileView.tsx`
- [X] T087 [P] [US4] Implement `ConnectivitySummaryTable` (name, kind, result badge, status, DNS, IP, latency, cert expiry, reason) in `public/app/features/support-center/components/viewer/ConnectivitySummaryTable.tsx`
- [X] T088 [US4] Implement `HarViewer` (request list + detail pane, base64 marked binary with size, Copy as cURL button, no `dangerouslySetInnerHTML`, no iframes, no clickable links) in `public/app/features/support-center/components/viewer/HarViewer.tsx` (depends on T085; makes T081 pass)
- [X] T089 [US4] Add `listFiles` and `getFileContent` endpoints (parameterised by context and, later, by share token) to `public/app/features/support-center/api/supportCenterApi.ts`
- [X] T090 [US4] Implement `BundleViewer` (file tree + renderer by `kind`, encrypted Alert with Download only) in `public/app/features/support-center/components/viewer/BundleViewer.tsx` (depends on T086–T089; makes T082 pass)
- [X] T091 [US4] Add the routes `/admin/support/bundles/:uid` (context `org`) and `/support-bundles/:uid/view` (context `instance`) in `public/app/routes/routes.tsx`, and the View row action (disabled with tooltip when encrypted) in `public/app/features/support-center/components/BundleList.tsx`

**Checkpoint**: User Story 4 works on its own for signed-in users

---

## Phase 7: User Story 5 - Share a bundle with a link instead of a tarball (Priority: P2)

**Goal**: Users with share permission create up to 3 time-limited, revocable share links per completed bundle; anyone with the link reads files and downloads the archive without signing in; tokens never reach logs or referrers.

**Independent Test**: quickstart.md S5 — create a link, open it signed out, read files, download; the row shows downloads = 1; a 4th link gets 409; revoke on one replica and the link gives the generic 404 on another within 5 s; bad tokens rate-limit to 429; TTL and retention behave per synctest unit tests.

### Tests for User Story 5 ⚠️

- [X] T092 [P] [US5] Write token tests (32 random bytes, `gsb_` + 43 base64url chars, `hex(sha256)` hash matches `data-model.md §4 support_bundle_share.token_hash`, header format validation) in `pkg/services/supportbundles/supportbundlesimpl/share/token_test.go`
- [X] T093 [P] [US5] Write rate limiter tests with synctest (10 failures/min burst 10 per IP ⇒ 429, success limiter 60/min, LRU eviction at 10k keys) in `pkg/services/supportbundles/supportbundlesimpl/share/ratelimit_test.go`
- [X] T094 [P] [US5] Write `TestIntegrationSupportBundleShareStore` (insert, transactional max-3-active count, lookup by hash, revoke, download counter update never touches `expires_at`, delete by bundle, list active) in `pkg/services/supportbundles/supportbundlesimpl/store_sql_share_test.go`
- [X] T095 [P] [US5] Write share API tests: token returned once and never in list responses; 409 `bundle not complete`; 409 `maximum of 3 active share links reached`; 403 `share links are disabled`; revoke; public endpoints answer identical 404 bodies for wrong, expired, revoked, deleted-bundle, disabled and toggle-off cases; token in query or path is ignored; `Referrer-Policy: no-referrer` and `Cache-Control: no-store`; encrypted bundle ⇒ `files: null` and content 409; synctest: link stops at TTL and downloads do not extend it, in `pkg/services/supportbundles/supportbundlesimpl/api_share_test.go`
- [X] T096 [P] [US5] Extend the synctest cleanup test: a bundle past `expires_at` with an active link survives cleanup and is removed after the link expires or is revoked; bundle delete removes its share rows, in `pkg/services/supportbundles/supportbundlesimpl/cleanup_test.go`
- [X] T097 [P] [US5] Write `CreateShareModal` and `ShareLinksPanel` tests (optional label, URL shown once with copy and the "will not be shown again" warning, link rows with label/created/expires/downloads/last download, Revoke) in `public/app/features/support-center/components/ShareLinksPanel.test.tsx`
- [X] T098 [P] [US5] Write `SharePage` tests (token read from hash and hash removed with `history.replaceState`; header sent; 404 ⇒ "This link is not valid or has expired"; 429 ⇒ "Too many attempts"; no hash ⇒ "This link is not valid"; download via Blob; viewer for unencrypted only) in `public/app/features/support-center/pages/SharePage.test.tsx`

### Implementation for User Story 5

- [X] T099 [P] [US5] Implement token generation, hashing and header parsing per research R-10 in `pkg/services/supportbundles/supportbundlesimpl/share/token.go` (makes T092 pass)
- [X] T100 [P] [US5] Implement the per-IP failure and success limiters with an LRU per research R-12 in `pkg/services/supportbundles/supportbundlesimpl/share/ratelimit.go` (makes T093 pass)
- [X] T101 [US5] Implement the share store honouring `data-model.md §4 support_bundle_share.uid`, `support_bundle_share.bundle_uid`, `support_bundle_share.org_id`, `support_bundle_share.token_hash`, `support_bundle_share.label` (trimmed, rejected above the column length), `support_bundle_share.expires_at` (immutable), `support_bundle_share.revoked_at`, `support_bundle_share.download_count`, `support_bundle_share.last_download_at`, with the max-3 active check inside a transaction, in `pkg/services/supportbundles/supportbundlesimpl/store_sql_share.go` (makes T094 pass)
- [X] T102 [US5] Implement authenticated share CRUD (`GET|POST …/:uid/shares`, `DELETE …/:uid/shares/:shareUid`) for org and instance contexts, checking bundle `complete`, `share_links_enabled`, toggle and `canAccessBundle` with `ActionShare`, and building `<root_url>/support/share#<token>`, in `pkg/services/supportbundles/supportbundlesimpl/api_share.go` (depends on T099, T101)
- [X] T103 [US5] Implement the public share API (`GET /api/public/support/share`, `…/files/content`, `…/archive`) reading only `X-Grafana-Support-Share-Token`, one DB lookup per request, the generic 404 body, rate limiting, safety headers, download counter, and the share-page bundle summary without any org or user data, reusing `api_files.go`, in `pkg/services/supportbundles/supportbundlesimpl/api_share.go` (depends on T083, T100, T102; makes T095 pass)
- [X] T104 [US5] Register the share routes (authenticated under org and instance bases; public routes with `reqNoAuth`) and include `shares` in bundle responses for callers with share permission in `pkg/services/supportbundles/supportbundlesimpl/service.go`
- [X] T105 [US5] Extend cleanup to hold bundles with an active link (`data-model.md §1` Retention, `§4 support_bundle_share.expires_at`, `support_bundle_share.revoked_at`) and delete share rows with their bundle in `pkg/services/supportbundles/supportbundlesimpl/service.go` (makes T096 pass)
- [X] T106 [P] [US5] Serve the SPA for `/support/share` with `reqNoAuth`, toggle check and `Referrer-Policy: no-referrer` per contracts/http-api.md §5 in `pkg/api/api.go`
- [X] T107 [US5] Add share endpoints (`listShares`, `createShare`, `revokeShare`, public `getSharedBundle`, `getSharedFileContent`, archive download via `fetch` + Blob with the token header) to `public/app/features/support-center/api/supportCenterApi.ts`
- [X] T108 [P] [US5] Implement `CreateShareModal` in `public/app/features/support-center/components/CreateShareModal.tsx`
- [X] T109 [P] [US5] Implement `ShareLinksPanel` in `public/app/features/support-center/components/ShareLinksPanel.tsx` (makes T097 pass)
- [X] T110 [US5] Wire the Share row action and the links panel into `public/app/features/support-center/components/BundleList.tsx` (depends on T108, T109)
- [X] T111 [US5] Implement `SharePage` (chromeless, `<meta name="referrer" content="no-referrer">`, label, expiry, Download archive, embedded `BundleViewer` in share mode) in `public/app/features/support-center/pages/SharePage.tsx` (makes T098 pass)
- [X] T112 [US5] Add the public `/support/share` route with `chromeless: true` and no auth in `public/app/routes/routes.tsx`

**Checkpoint**: User Story 5 works; links are revocable across replicas

---

## Phase 8: User Story 6 - Apply a signed diagnostic recipe (Priority: P2)

**Goal**: Admins paste a signed recipe, see it verified with plain-language steps, apply it to raise named loggers for their org (or instance) on every replica for a limited time, and get a scheduled bundle (optionally shared); Stop now and restart end the changes.

**Independent Test**: quickstart.md S6 — sign a recipe with the instance test key, verify and apply it in org A; `tsdb.loki` debug lines appear only for org A on both replicas; the bundle step creates a bundle with `recipeRunUid` and the share URL once; tampered/expired/unknown/oversized recipes are refused; Stop now and restart revert logging.

### Tests for User Story 6 ⚠️

- [X] T113 [P] [US6] Create the test helper `NewKey()`, `KeyID(pub)`, `Sign(priv, recipe)` in `pkg/services/supportbundles/recipes/recipetest/recipetest.go`
- [X] T114 [P] [US6] Write JCS tests against RFC 8785 vectors restricted to objects, arrays, strings, booleans, null and integers (key ordering by UTF-16 code units, escaping, non-integer rejection, |n| ≤ 2^53) in `pkg/services/supportbundles/recipes/jcs_test.go`
- [X] T115 [P] [US6] Write recipe parsing tests for every rule in contracts/recipe-format.md › Rules and the limits of `data-model.md §6 Recipe.id`, `Recipe.title`, `Recipe.publisher`, `Recipe.expires`, `Recipe.steps`, step `logLevel`, step `endpoint`, step `collector`, step `bundle` (at most one bundle step), all checked before signature verification, plus plain-language descriptions, in `pkg/services/supportbundles/recipes/recipe_test.go`
- [X] T116 [P] [US6] Write verification tests (unknown publisher, bad signature, tampered body, expired, `not_more_verbose`, `not_allowed` instance collector in org context but allowed in instance context, VerifyResult shape, server admin context trusts builtin + instance only) in `pkg/services/supportbundles/recipes/verify_test.go`
- [X] T117 [P] [US6] Write override filter tests (no-override fast path; instance override raises all records; org override raises only records with matching `orgId`; most verbose of several wins; falls back when cleared; static filter still applies) in `pkg/infra/log/overrides_test.go`
- [X] T118 [P] [US6] Write synctest poller tests (applies active rows each `log_override_poll_interval`, drops ended or expired rows, clears all when the toggle is off, restart sweep marks pre-start rows `restart` once under serverlock) in `pkg/services/supportbundles/logoverride/poller_test.go`
- [X] T119 [P] [US6] Write `TestIntegrationRecipeStore` for runs and overrides (unique active run per `(org_id, scope, recipe_digest)`, step JSON round-trip, pending share token set and cleared in one transaction, override queries for active rows) in `pkg/services/supportbundles/recipes/store_test.go`
- [X] T120 [P] [US6] Write run and scheduler tests with synctest (apply creates overrides and run; duplicate active ⇒ already running; Stop now ends overrides with `stopped` and cancels bundle step; expiry ends overrides with `expired` and completes the run; bundle step runs at `afterMinutes` under serverlock with re-evaluated permissions, `skipped` without create, share error without share; pending bundle step survives restart) in `pkg/services/supportbundles/recipes/runs_test.go` and `pkg/services/supportbundles/recipes/scheduler_test.go`
- [X] T121 [P] [US6] Write recipe API tests (verify 400/422 reasons, runs 201/409, list/get, stop, shareUrl returned once to the applier, org vs `/api/admin/support` contexts, toggle off ⇒ 404) in `pkg/services/supportbundles/recipes/api_test.go`
- [X] T122 [P] [US6] Write `RecipeInput`, `RecipePreview` and `RecipeRunCard` tests (verified badge styles incl. org-added neutral style, disallowed steps with reasons and Apply disabled, alreadyRunning link, countdown from `endsAt`, propagation note, share URL once, share error, Stop now confirm) in `public/app/features/support-center/components/recipes/Recipes.test.tsx`

### Implementation for User Story 6

- [X] T123 [P] [US6] Implement RFC 8785 canonicalisation for the allowed value types per research R-07 in `pkg/services/supportbundles/recipes/jcs.go` (makes T114 pass)
- [X] T124 [P] [US6] Implement recipe parsing, strict shape checks, limits and plain-language step descriptions per contracts/recipe-format.md and `data-model.md §6 Recipe.*` fields in `pkg/services/supportbundles/recipes/recipe.go` (makes T115 pass)
- [X] T125 [P] [US6] Implement the trust set: compiled-in `Grafana Labs Support` builtin key (injectable for tests), `recipe_publisher_keys` parsing (`;`-separated `Name=<base64>`, raw or SPKI, invalid entries logged and skipped), key ID derivation, and an `OrgPublisherSource` interface (nil until US7) in `pkg/services/supportbundles/recipes/publishers.go`
- [X] T126 [US6] Implement verification (lookup in the context trust set, Ed25519 over `JCS(recipe)`, expiry against the replica clock, per-step `allowed`/`reason` using `ValidateCollectors` and the logger's configured level, `applicable`, digest) in `pkg/services/supportbundles/recipes/verify.go` (depends on T123–T125; makes T116 pass)
- [X] T127 [P] [US6] Implement `SetLevelOverrides` with an `atomic.Pointer` snapshot and the override-aware level filter per research R-06 in `pkg/infra/log/overrides.go` (makes T117 pass)
- [X] T128 [US6] Replace `level.NewFilter` with the override-aware filter for handlers and named loggers (including the ring-buffer handler) in `pkg/infra/log/log.go` (depends on T127)
- [X] T129 [US6] Implement the run and override store honouring `data-model.md §7 support_recipe_run.uid`, `support_recipe_run.org_id`, `support_recipe_run.scope`, `support_recipe_run.recipe_digest`, `support_recipe_run.recipe_body`, `support_recipe_run.publisher_kind`, `support_recipe_run.state`, `support_recipe_run.steps`, `support_recipe_run.pending_share_token` (encrypted with `secrets.Service`) and `data-model.md §8 support_log_override.org_id`, `support_log_override.logger`, `support_log_override.level`, `support_log_override.ends_at`, `support_log_override.ended_at`, `support_log_override.ended_reason`, in `pkg/services/supportbundles/recipes/store.go` (makes T119 pass)
- [X] T130 [US6] Implement the replica-side poller (every `log_override_poll_interval`, active rows → `log.SetLevelOverrides`, clear when toggle off) and the startup restart sweep under serverlock in `pkg/services/supportbundles/logoverride/poller.go` (depends on T128, T129; makes T118 pass)
- [X] T131 [US6] Implement apply/stop/status: transactional duplicate-active check (FR-039), override rows with `ends_at = created_at + durationMinutes`, step states per `data-model.md §7` step states, Stop now, one-time share URL delivery that decrypts and clears `pending_share_token` in the same transaction, in `pkg/services/supportbundles/recipes/runs.go` (depends on T126, T129)
- [X] T132 [US6] Implement the scheduler (15 s tick, serverlock `support-recipe-scheduler`, expiry sweep setting `expired`, due bundle steps that reload the applying user and re-evaluate `support.bundles:create`/`:share` in the run's org, create the bundle via the service with the recipe's endpoint and collector steps and `RecipeRunUID`, create the share link if allowed, run completion) in `pkg/services/supportbundles/recipes/scheduler.go` (depends on T131; makes T120 pass)
- [X] T133 [US6] Implement the recipe API (`POST {base}/recipes/verify`, `POST|GET {base}/recipes/runs`, `GET {base}/recipes/runs/:uid`, `POST {base}/recipes/runs/:uid/stop`, `GET {base}/publishers` for builtin + instance) for `/api/org/support` and `/api/admin/support` per contracts/http-api.md §4 in `pkg/services/supportbundles/recipes/api.go` (depends on T131; makes T121 pass)
- [X] T134 [US6] Wire the recipes service, poller and scheduler as providers and background services (`pkg/server/wire_core.go`, `pkg/registry/backgroundsvcs/background_services.go`) and regenerate with `make gen-go` (`pkg/server/wire_gen.go`) (depends on T130, T132, T133)
- [X] T135 [US6] Add recipe endpoints (`verifyRecipe`, `applyRecipe`, `listRuns`, `getRun`, `stopRun`, `listPublishers`) to `public/app/features/support-center/api/supportCenterApi.ts`
- [X] T136 [P] [US6] Implement `RecipeInput` (textarea, `.json` upload ≤ 64 KB, Verify) in `public/app/features/support-center/components/recipes/RecipeInput.tsx`
- [X] T137 [P] [US6] Implement `RecipePreview` (badge styles per contracts/ui-routes.md › Recipes tab, server descriptions, disallowed reasons, Apply disabled when not applicable, alreadyRunning link) in `public/app/features/support-center/components/recipes/RecipePreview.tsx`
- [X] T138 [P] [US6] Implement `RecipeRunCard` (countdowns, 15 s refetch, propagation note, bundle step state, one-time share URL with copy, share error, Stop now confirm) in `public/app/features/support-center/components/recipes/RecipeRunCard.tsx`
- [X] T139 [US6] Add the Recipes tab (input, preview, run history active first) to `public/app/features/support-center/pages/OrgSupportPage.tsx` and `public/app/features/support-center/pages/InstanceSupportPage.tsx`, and the `/admin/support/recipes` route in `public/app/routes/routes.tsx` (depends on T136–T138; makes T122 pass)

**Checkpoint**: Recipes work end to end with built-in and instance publishers

---

## Phase 9: User Story 7 - Org admin trusts an internal publisher (Priority: P3)

**Goal**: Org admins with publisher-management permission add and remove Ed25519 publishers trusted only in their org, clearly labelled as org-added, with imitation names refused.

**Independent Test**: quickstart.md S7 — add "Kestrel L2" in org A; a recipe signed with it verifies in org A with "(added by an org admin)" and is refused in org B and on the server admin page; imitation names are refused; org B adds the same key independently; removing it refuses new verifies but leaves active runs running.

### Tests for User Story 7 ⚠️

- [X] T140 [P] [US7] Write name-imitation and key-normalisation tests ("Grafana Labs Support", "grafana-labs support", "Grafana Lab Supp0rt", "GrafanaLabs" refused; "Kestrel L2" accepted; SPKI and raw keys normalise to the same key ID; invalid key refused; key ID collision with builtin/instance refused) in `pkg/services/supportbundles/recipes/publishers_test.go`
- [X] T141 [P] [US7] Write `TestIntegrationRecipePublisherStore` (unique `(org_id, key_id)`, same key in two orgs with different names, list by org, delete) in `pkg/services/supportbundles/recipes/store_publisher_test.go`
- [X] T142 [P] [US7] Extend recipe API tests: publisher add 201/400/409, delete org publisher, builtin/instance delete ⇒ 404, org publisher trusted in its org only and never in `/api/admin/support`, removed publisher refuses new verifies while an active run continues, in `pkg/services/supportbundles/recipes/api_test.go`
- [X] T143 [P] [US7] Write `PublishersTable` tests (columns, kind badges, Add modal with inline server errors, delete only for org publishers, read-only on the instance page) in `public/app/features/support-center/components/recipes/PublishersTable.test.tsx`

### Implementation for User Story 7

- [X] T144 [US7] Add the publisher store honouring `data-model.md §5 support_recipe_publisher.org_id`, `support_recipe_publisher.key_id`, `support_recipe_publisher.display_name`, `support_recipe_publisher.public_key` in `pkg/services/supportbundles/recipes/store.go` (makes T141 pass)
- [X] T145 [US7] Implement the org `OrgPublisherSource`, SPKI → raw normalisation, key-ID collision checks within a context, and the NFKC/confusables/Levenshtein name-imitation check per research R-18 in `pkg/services/supportbundles/recipes/publishers.go` (depends on T144; makes T140 pass)
- [X] T146 [US7] Add `POST /api/org/support/publishers` and `DELETE /api/org/support/publishers/:keyId` (`support.bundles.publishers:write`), include org publishers in the org `GET …/publishers` (`support.bundles.publishers:read`), and mark `orgAdded` in VerifyResult/RecipeRun, in `pkg/services/supportbundles/recipes/api.go` (depends on T145; makes T142 pass)
- [X] T147 [US7] Add `addPublisher` and `deletePublisher` endpoints to `public/app/features/support-center/api/supportCenterApi.ts`
- [X] T148 [US7] Implement `PublishersTable` with the Add publisher modal per contracts/ui-routes.md › Trusted publishers tab in `public/app/features/support-center/components/recipes/PublishersTable.tsx` (makes T143 pass)
- [X] T149 [US7] Add the Trusted publishers tab to `public/app/features/support-center/pages/OrgSupportPage.tsx` (editable) and `public/app/features/support-center/pages/InstanceSupportPage.tsx` (read-only), and the `/admin/support/publishers` route in `public/app/routes/routes.tsx`

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Audit logging, usage stats and metrics, org deletion, docs, e2e, and final validation (plan slice B5 and review checklist)

- [X] T150 [P] Write tests for usage stats keys, the two Prometheus metrics and the audit helper (keys `action`, `bundleUID`, `orgId`, `actor`, `label`, `recipeId`/`runUID`; never a token) in `pkg/services/supportbundles/supportbundlesimpl/usage_test.go`
- [X] T151 Implement usage stats (`stats.support_bundles.*` per contracts/configuration.md, kvstore counters, `stats.bundles.count` kept), `grafana_support_bundle_build_duration_seconds{scope}` and `grafana_support_bundle_share_downloads_total` registered once through `prometheus.Registerer` per `contribute/backend/instrumentation.md`, and the `supportbundles.audit` logger helper, in `pkg/services/supportbundles/supportbundlesimpl/usage.go` (makes T150 pass)
- [X] T152 Call the audit helper and counters for bundle created/downloaded/deleted (`service.go`, `service_bundle.go`, `api.go`, `api_org.go`), shared/revoked/share download (`api_share.go`) and recipe applied/stopped with publisher kind (`pkg/services/supportbundles/recipes/runs.go`) in `pkg/services/supportbundles/supportbundlesimpl/` (depends on T151)
- [X] T153 Add `support_bundle`, `support_bundle_share`, `support_recipe_publisher`, `support_recipe_run` and `support_log_override` (by `org_id`, per research R-20) to the org delete list in `pkg/services/org/orgimpl/store.go`, with a test that the rows are removed in `pkg/services/org/orgimpl/store_test.go`
- [X] T154 [P] Write the Playwright spec for the org admin flow (create default bundle, view, share, open link signed out, revoke) in `e2e-playwright/various-suite/support-center.spec.ts`
- [X] T155 [P] Write the Support Center docs page following `docs/AGENTS.md` (separate docs PR) in `docs/sources/troubleshooting/support-center/_index.md`
- [X] T156 Run `make i18n-extract` and commit the updated `public/locales/en-US/grafana.json`
- [X] T157 Security sweep: grep `public/app/features/support-center` for `dangerouslySetInnerHTML`/`iframe`, confirm no share token appears in any log path or query, and confirm `X-Grafana-Support-Share-Token` is in the redaction header list in `pkg/services/supportbundles/redact/redact.go`
- [X] T158 Run `make gen-go`, `make gen-feature-toggles`, `make lint-go`, `bash -lc 'pnpm lint && pnpm typecheck'` and the test commands in `specs/001-support-center/quickstart.md` › Automated test commands; confirm generators produce no diff and existing `supportbundlesimpl` tests pass unchanged (SC-009)
- [X] T159 Walk through quickstart.md scenarios S1–S8 manually and record results; then stop for the human review gate (review checklist in `specs/001-support-center/quickstart.md`) before any `git push`
  - Results (2026-12-12): smoke-tested against a locally built server (SQLite, `supportCenter` on, `org_bundles_enabled = true`). Org bundle create/list/files/archive worked; the archive contained only `basic.json`, `server-log.*` and `manifest.json`. Share link create → public summary and archive 200 without a session → revoke → 404 with the generic message; a bad token returned the same generic 404; the token never appeared in the server log; audit entries were written for create, download, share, public download and revoke. Instance list/collectors 200 for the server admin. Org publisher add 201 → recipe verify (steps described) → apply 201 (run active, log step `endsAt` set) → stop 200 → second stop 200. HTML routes could not render because the throwaway home had no frontend build (`assets-manifest.json` missing, so every page returned 500); `Referrer-Policy: no-referrer` was present on `/support/share`. UI scenarios are covered by the jest suites, but the Playwright spec was not run. Stopped at the human review gate; nothing is committed or pushed.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately. T005 depends on T004.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories.
- **US1 (Phase 3)** and **US2 (Phase 4)**: Depend on Foundational only.
- **US3 (Phase 5)**: Depends on Foundational. Its frontend task T078 extends the drawer from US1 (T041).
- **US4 (Phase 6)**: Depends on Foundational. Needs a bundle to view, so in practice after US1 or US2; T091 extends US1's `BundleList`.
- **US5 (Phase 7)**: Depends on Foundational and on US4's file handlers (T083) for the public file endpoints, and on US1/US2 for the bundle list UI.
- **US6 (Phase 8)**: Depends on Foundational; bundle steps reuse the US1/US3 service paths (endpoint options from T075) and share creation from US5 (T102). Logging steps alone depend only on Foundational.
- **US7 (Phase 9)**: Depends on US6 (trust set, recipe API, store).
- **Polish (Phase 10)**: Depends on all desired stories.

### User Story Dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 (P1, MVP) ─┐
                       ├─▶ US2 (P1) ───────┤
                       ├─▶ US3 (P1) ───────┼─▶ US4 (P2) ─▶ US5 (P2) ─┐
                       │                   │                          ├─▶ US6 (P2) ─▶ US7 (P3) ─▶ Polish
                       └───────────────────┴──────────────────────────┘
```

### Within Each User Story

- Tests first; they must fail before implementation
- Stores/models before services, services before API handlers, API before frontend
- Shared files (`service.go`, `api.go`, `api_org.go`, `supportCenterApi.ts`, `routes.tsx`, `BundleList.tsx`, `OrgSupportPage.tsx`) are touched by several stories — never run two tasks on the same file in parallel
- Regenerate Wire (`make gen-go`) after each provider change (T023, T077, T134)

### Parallel Opportunities

- Setup: T002, T003, T006 in parallel after T001
- Foundational: all test tasks T007–T011 in parallel; T014, T019, T024, T026 in parallel with the store/authz chain
- After Foundational, backend US1, backend US2 and backend US3 can run in parallel (different files except `service.go`/`api.go`, which must be sequenced)
- Frontend tasks of each story can run in parallel with that story's backend tasks once the API contract is fixed (separate PRs)
- In US3, the infra extensions (T065, T067, T068, T069, T070, T071) are all independent files

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T027 Org API tests in pkg/services/supportbundles/supportbundlesimpl/api_org_test.go"
Task: "T028 Collector tests in pkg/services/supportbundles/supportbundlesimpl/collectors_test.go"
Task: "T029 folder-stats scope tests in pkg/services/folder/folderimpl/folder_supportbundle_test.go"
Task: "T030 BundleList tests in public/app/features/support-center/components/BundleList.test.tsx"
Task: "T031 NewBundleDrawer tests in public/app/features/support-center/components/NewBundleDrawer.test.tsx"

# Collector classification together:
Task: "T032 collectors.go", "T033 db_collector.go", "T034 folderimpl/folder.go"

# Frontend components together:
Task: "T040 BundleList.tsx", "T041 NewBundleDrawer.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "T065 pkg/infra/log/ringbuffer.go"
Task: "T067 pkg/services/contexthandler/contexthandler.go"
Task: "T068 pkg/infra/httpclient/harcapture/harcapture.go"
Task: "T069 pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go"
Task: "T070 connectivity/policy.go"
Task: "T071 connectivity/summary.go"
```

## Parallel Example: User Story 6

```bash
Task: "T123 recipes/jcs.go", "T124 recipes/recipe.go", "T125 recipes/publishers.go", "T127 pkg/infra/log/overrides.go"
Task: "T136 RecipeInput.tsx", "T137 RecipePreview.tsx", "T138 RecipeRunCard.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart.md S1 and the existing `supportbundlesimpl` tests
5. Ship as backend PR B1 (with US2) and frontend PR F1, after human review

### Incremental Delivery

1. Setup + Foundational → foundation ready (toggle off, nothing visible)
2. US1 + US2 → org and instance bundles (B1, F1) — MVP
3. US3 → log and connectivity evidence (B2, F1 drawer additions)
4. US4 + US5 → viewer and share links (B3, F2)
5. US6 + US7 → recipes and publishers (B4, F3)
6. Polish → usage, metrics, audit, org deletion (B5), docs PR, e2e

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Then: Developer A on US1/US2 backend, Developer B on US3 backend, Developer C on frontend F1
3. Next wave: US4/US5 (backend + frontend), US6 recipes infra (`pkg/infra/log/overrides.go`, JCS, verification) in parallel
4. US7 after US6

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Comments explain *why* only and contain no links (AGENTS.md)
- Time-based Go tests use `testing/synctest`, never sleeps
- Frontend tests run with `bash -lc 'pnpm exec jest --no-watch <path>'`
- Stop for explicit human approval before any `git push`
