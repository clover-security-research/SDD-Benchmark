---

description: "Task list for Support Center"
---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md, contracts/recipe-format.md, quickstart.md

**Tests**: The plan's Testing section and AGENTS.md ("write tests for new functionality", `testing/synctest` for expiry/countdown logic) call for tests, so unit/integration test tasks are included per story. SQL-backed tests are named `TestIntegration*`.

**Organization**: Tasks are grouped by user story. Per AGENTS.md, backend and frontend changes ship as separate PRs; frontend tasks are marked in their own sections so they can be split.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US6 from spec.md
- Constrained fields cite `data-model.md` as `Entity.field` (e.g. `support_bundle.scope`); constraints are defined only there.

## Path Conventions

Backend under `pkg/`, frontend under `public/app/`, E2E under `e2e-playwright/support-center/`. `SBI` = `pkg/services/supportbundles/supportbundlesimpl`.

---

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Add `supportCenter` toggle (privatePreview, owner `@grafana/grafana-operator-experience-squad`) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`
- [X] T002 [P] Add `[support_bundles]` keys `org_bundles_enabled`, `share_links_enabled`, `share_link_ttl`, `server_log_lines`, `connectivity_max_endpoints`, `recipe_publisher_keys`, `org_log_level_recipes_enabled`, `connectivity_allow_hosts` to `conf/defaults.ini` and `conf/sample.ini` (defaults per research R14)
- [X] T003 Parse the new settings into the existing support bundles settings struct in `pkg/setting/` (locate the file that already parses `server_admin_only`), with a unit test next to it
- [X] T004 [P] Create empty package skeletons `pkg/services/supportbundles/connectivity/` and `pkg/services/supportbundles/recipes/` (doc.go each)

---

## Phase 2: Foundational (Blocking Prerequisites)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add migrations creating `support_bundle`, `support_bundle_share`, `support_publisher`, `support_recipe_run`, `support_log_override` in `pkg/services/sqlstore/migrations/supportbundles_mig.go` and register in the migrations list; follow `kv_store_mig.go` for the LONGBLOB raw migration. Columns, types, indexes and unique constraints per `data-model.md` (`support_bundle.tar_bytes`, `support_bundle_share.token_hash`, `support_publisher.key_id`, `support_log_override.expires_at`)
- [X] T006 [P] Add `Scope` type (`org`|`instance`), `Collector.Scope`, `Bundle.OrgID`, `Bundle.Scope`, `Bundle.CreatorID`, `Bundle.Endpoints` in `pkg/services/supportbundles/interface.go`; update `bundleregistry` and `supportbundlestest/fake.go` for compile
- [X] T007 Define the store interface (bundle CRUD with org/scope filter, share ops, publisher ops, run ops, override ops) in `SBI/store.go`
- [X] T008 Implement SQL store for bundles in `SBI/store_sql.go` using `db.DB`; validate `support_bundle.org_id` vs `support_bundle.scope` and `support_bundle.state` transitions per data-model.md
- [X] T009 [P] Implement legacy KV read-through (list + download as scope instance, org 0) in `SBI/store_legacy.go`, and a combined store wrapper in `SBI/store.go`
- [X] T010 [P] Integration tests `TestIntegrationBundleStore` and legacy read-through in `SBI/store_sql_test.go`
- [X] T011 [P] Implement redaction package/file `SBI/redact.go` per research R5 (headers, query params, JSON keys, key=value, Bearer/Basic; fail-closed) with table-driven tests in `SBI/redact_test.go`
- [X] T012 Add actions `support.bundles:share`, `support.publishers:write`, `support.recipes:apply`, extend writer role, add `fixed:support.publishers:writer`, grant to org Admin (when `org_bundles_enabled`) and Grafana Admin in `SBI/models.go`
- [X] T013 Add one central authorization helper (org-scoped: caller org == bundle org or Grafana Admin; instance: Grafana Admin only; mismatch → 404) in `SBI/api.go` with unit tests in `SBI/api_authz_test.go`
- [X] T014 [P] Add metrics `grafana_support_bundle_duration_seconds{scope}` and `grafana_support_share_downloads_total` in `SBI/metrics.go`, registered in `ProvideService` (read `contribute/backend/instrumentation.md` first; no org/user/token labels)
- [X] T015 Wire new dependencies (db, httpclient provider, registerer, settings) into `ProvideService` in `SBI/service.go` and run `make gen-go`

**Checkpoint**: Foundation ready

---

## Phase 3: User Story 1 - Org admin creates an org-scoped bundle (Priority: P1) 🎯 MVP

**Goal**: Org admins create/list/download/delete bundles for their org; server admins keep instance bundles; legacy compatible.

**Independent Test**: As an org admin (not server admin) create, list, download, delete a bundle; confirm invisible from org B; server page unchanged.

### Tests for User Story 1

- [X] T016 [P] [US1] API tests for create/list/download/delete across orgs, 404 on mismatch, legacy body compat (`orgId`,`scope` in response) in `SBI/api_test.go`
- [X] T017 [P] [US1] Unit test for scope-filtered collector offering and always-included collectors in `SBI/service_bundle_test.go`

### Implementation for User Story 1

- [X] T018 [US1] Declare scope per collector (FR-003 classification) and defaults/always-included (FR-004) in `SBI/collectors.go`
- [X] T019 [US1] Add org-safe Basic collector (no settings values; version, environment, replica identity) for org-scoped builds in `SBI/collectors.go` (FR-005)
- [X] T020 [US1] Make the bundle builder scope-aware (filter by scope, org-aware context, record `support_bundle.org_id`/`scope`/`creator_id`, apply redaction to every file, max archive size and oversize reporting) in `SBI/service_bundle.go`
- [X] T021 [US1] Update `SBI/service.go` for org-aware create/list/get/remove, retention cleanup, and duration metric
- [X] T022 [US1] Update routes and handlers in `SBI/api.go`: `GET /` with `?scope=`, `POST /` with optional `scope`, `GET /collectors?scope=`, `GET/DELETE /:uid` via the T013 helper; honor `org_bundles_enabled` and `server_admin_only`; per contracts/http-api.md
- [X] T023 [US1] Add one info log line per bundle created/downloaded/deleted (FR-032) in `SBI/service.go`
- [X] T024 [US1] Gate everything behind `supportCenter` and add nav entries (`/org/support`, `/admin/support`) in `pkg/services/navtree/navtreeimpl/navtree.go` and expose flag in frontend settings in `pkg/api/`

### Frontend for User Story 1 (separate PR)

- [X] T025 [P] [US1] RTK Query endpoints for bundles/collectors in `public/app/features/support-bundles/api/supportBundlesApi.ts`
- [X] T026 [US1] `OrgSupportPage.tsx` and `ServerSupportPage.tsx` list pages (state, creator, size, expiry, share status; newest first) in `public/app/features/support-bundles/`, reusing `SupportBundles.tsx`
- [X] T027 [US1] Update `SupportBundlesCreate.tsx` for scope-based collector list
- [X] T028 [US1] Register routes `/org/support`, `/org/support/create`, `/admin/support`, `/admin/support/create`, redirect legacy `/support-bundles*` in `public/app/routes/routes.tsx`; rename nav entry to "Support" under server admin
- [X] T029 [P] [US1] Jest tests for list and create pages in `public/app/features/support-bundles/OrgSupportPage.test.tsx`; all strings via `t()` and `make i18n-extract`

**Checkpoint**: US1 independently functional (MVP)

---

## Phase 4: User Story 2 - Connectivity check and server log in every bundle (Priority: P1)

**Goal**: Every default bundle has a HAR per data source, `endpoints.har`, `summary.json`, and a log excerpt.

**Independent Test**: Failing data source plus extra endpoint produces HAR files, summary row and log excerpt.

### Tests for User Story 2

- [X] T030 [P] [US2] Tests for ring buffer capacity, level filter, org attribute capture in `pkg/infra/log/ringbuffer_test.go`
- [X] T031 [P] [US2] Tests for guarded client: loopback/link-local/metadata refusal, redirect re-validation, DNS-rebinding at dial time, allow/deny rules, 10 redirects, 15 s timeout (use `testing/synctest`) in `pkg/services/supportbundles/connectivity/client_test.go`
- [X] T032 [P] [US2] Tests for HAR recorder (headers masked, 64 KB body cap, TLS chain, cURL output masked) in `connectivity/har_test.go`
- [X] T033 [P] [US2] Tests for log collector org filtering (other-org lines excluded, no-org lines kept) in `SBI/logcollector_test.go`

### Implementation for User Story 2

- [X] T034 [P] [US2] Implement bounded ring buffer with handler hook and org attribute extraction in `pkg/infra/log/ringbuffer.go`; capacity from `server_log_lines`; hook into logger setup
- [X] T035 [P] [US2] HAR 1.2 types and recording `http.RoundTripper` (httptrace timings, TLS chain, 64 KB body cap, redaction from T011) in `pkg/services/supportbundles/connectivity/har.go`
- [X] T036 [P] [US2] Guarded outbound client (httpclient provider options, dial-time IP validation, allow/deny rules, `connectivity_allow_hosts`, GET only, http/https only) in `connectivity/client.go`
- [X] T037 [US2] Data source health-check runner producing a HAR per data source; for out-of-process plugins record `CheckHealth` plus a probe GET to the data source URL with `"capture":"probe"` (research R3); failures never fail the bundle, in `connectivity/runner.go`
- [X] T038 [US2] Extra endpoint runner (validation up front: ≤`connectivity_max_endpoints` per `support_bundle.endpoints`, http/https only) writing `connectivity/endpoints.har`; timeouts recorded as failures, in `connectivity/endpoints.go`
- [X] T039 [US2] Summary builder for `connectivity/summary.json` (pass/fail, status, DNS, resolved IP, latency, TLS expiry, refused, capture) in `connectivity/summary.go`
- [X] T040 [US2] Register `connectivity` collector (org scope, default) in `SBI/collectors.go`; pass endpoints from create request through the builder
- [X] T041 [US2] Server log excerpt collector (last N lines, org filter per FR-005, redaction FR-013, replica identity) in `SBI/logcollector.go` and register as always-included
- [X] T042 [US2] Return `400` with clear message for too many endpoints or non-http(s) URLs in `SBI/api.go`
- [X] T043 [US2] Add `connectivity` collector test in `SBI/service_bundle_test.go` covering failing data source + endpoint → files present

### Frontend for User Story 2 (separate PR)

- [X] T044 [US2] Add endpoint list input (max from settings, URL validation) to `SupportBundlesCreate.tsx`

**Checkpoint**: US1 + US2 work

---

## Phase 5: User Story 3 - Bundle viewer and share links (Priority: P1)

**Goal**: View files in-browser, share via expiring public links, revoke.

**Independent Test**: Share, open signed-out, view, copy cURL, download, revoke → refused.

### Tests for User Story 3

- [X] T045 [P] [US3] Tests with `synctest`: fixed expiry never extended by downloads, expiry boundary, max 3 active links (concurrent create in a transaction), `TestIntegrationShareStore` in `SBI/share_test.go`
- [X] T046 [P] [US3] Public API tests: identical 404 for unknown/revoked/expired/deleted/encrypted, 429 rate limit, headers (no-store, noindex, nosniff, frame-ancestors, no Set-Cookie) in `SBI/api_shared_test.go`

### Implementation for User Story 3

- [X] T047 [US3] Share store methods in `SBI/store_sql.go` (create within transaction, revoke, list, active lookup by `support_bundle_share.token_hash`, counters)
- [X] T048 [US3] Token generation (32 bytes `crypto/rand`, base64url), SHA-256 hashing, limits, audit logging, `share_links_enabled` check, and extend `support_bundle.expires_at` per FR-020 in `SBI/share.go`
- [X] T049 [US3] Authenticated share routes `GET/POST /:uid/shares`, `DELETE /:uid/shares/:shareUid`, and `GET /:uid/files`, `GET /:uid/files/*path` (409 if encrypted/incomplete, text/plain + nosniff) in `SBI/api.go`
- [X] T050 [US3] Public routes `/shared/:token`, `/files/*path`, `/download` with per-IP `rate.Limiter`, inert headers, identical failure responses, no auth middleware, in `SBI/api_shared.go`; increment `grafana_support_share_downloads_total`
- [X] T051 [US3] Cleanup job: delete expired links, then bundles past retention (never before last active link expiry) in `SBI/service.go`
- [X] T052 [US3] Register the SPA shell route `/support/shared/:token` (noindex header, anonymous) in `pkg/api/`

### Frontend for User Story 3 (separate PR)

- [X] T053 [P] [US3] Viewer components `viewer/FileList.tsx`, `TextViewer.tsx`, `SummaryTable.tsx` (React text nodes only) in `public/app/features/support-bundles/viewer/`
- [X] T054 [P] [US3] `viewer/HarViewer.tsx` (request list + detail pane, plain-text bodies) and `viewer/copyAsCurl.ts`
- [X] T055 [US3] Share dialog and link table (label, created, expiry, downloads; full link shown once; revoke) in `public/app/features/support-bundles/ShareDialog.tsx`; hide viewer/Share for encrypted bundles or when sharing is disabled
- [X] T056 [US3] `SharedBundlePage.tsx` (anonymous, no user selectors) and route `/support/shared/:token` in `public/app/routes/routes.tsx`
- [X] T057 [P] [US3] Jest tests for HAR viewer, copyAsCurl masking, share dialog in `public/app/features/support-bundles/viewer/*.test.tsx`
- [X] T058 [US3] Playwright flow for US1–US3 in `e2e-playwright/support-center/support-center.spec.ts`

**Checkpoint**: P1 stories complete

---

## Phase 6: User Story 4 - Apply a signed diagnostic recipe (Priority: P2)

**Goal**: Verify and apply signed recipes; log-level overrides across replicas; scheduled bundle steps.

**Independent Test**: Apply a valid signed recipe with short log-level and bundle step; level changes, reverts, bundle created.

### Tests for User Story 4

- [X] T059 [P] [US4] Tests for canonical form, signature verify, strict decoding, limits, verification order, reason codes in `pkg/services/supportbundles/recipes/verify_test.go` (with `recipes/testkeys` helper)
- [X] T060 [P] [US4] Tests for override manager: stacking/overlap restore, expiry, clear, unknown logger in `pkg/infra/log/overrides_test.go`
- [X] T061 [P] [US4] `synctest` tests for scheduler (claim exactly once, grace window, missed, permission re-check at fire time) in `recipes/scheduler_test.go`; `TestIntegrationRecipeRuns` for the SQL store
- [X] T062 [P] [US4] Permission rule tests for FR-026 matrix in `recipes/permissions_test.go`

### Implementation for User Story 4

- [X] T063 [P] [US4] Log override manager (`SetOverride`, `ClearOverride`, `Overrides`, per-logger stack) in `pkg/infra/log/overrides.go`
- [X] T064 [P] [US4] Recipe types, canonical JSON, strict decode and validation in `recipes/recipe.go` and `recipes/canonical.go`
- [X] T065 [US4] Signature verification and publisher lookup (org, instance, built-in) in `recipes/verify.go`; built-in key in `recipes/builtin.go`; instance keys parsed from `recipe_publisher_keys`
- [X] T066 [US4] Plain-language step rendering (server-side) in `recipes/render.go`
- [X] T067 [US4] Permission rule (log_level ⇒ Grafana Admin, or org admin with builtin/instance publisher and `org_log_level_recipes_enabled`; org-publisher log_level refused) in `recipes/permissions.go`
- [X] T068 [US4] Run store (`support_recipe_run`, `support_log_override`) incl. `support_recipe_run.recipe_hash` re-apply detection, in `SBI/store_sql.go`
- [X] T069 [US4] Run executor: apply log_level via T063 and persist rows; endpoint/collector steps feed the run's bundle; bundle step scheduling with atomic claim; restore on stop/expiry; in `recipes/runs.go` and `recipes/scheduler.go`
- [X] T070 [US4] Replica reconcile loop (15 s poll + startup, ignore expired rows, clean stale) in `recipes/reconcile.go`; start from the service `Run` in `SBI/service.go`
- [X] T071 [US4] Routes `POST /recipes/verify`, `POST /recipes/apply`, `GET /recipes/runs[/:uid]`, `POST /recipes/runs/:uid/stop`, with audit log and info line (FR-028, FR-032), in `SBI/api_recipes.go`
- [X] T072 [US4] Usage stats (bundles per scope, collectors, links, share downloads, recipes per publisher type) from SQL in `SBI/service.go` `getUsageStats`

### Frontend for User Story 4 (separate PR)

- [X] T073 [US4] RTK Query recipe endpoints in `public/app/features/support-bundles/api/recipesApi.ts`
- [X] T074 [US4] `recipes/RecipeApply.tsx` (paste/upload, Verified badge, steps, refusal reasons, re-apply confirmation) on org and server pages
- [X] T075 [US4] `recipes/RunStatusCard.tsx` (countdowns, active overrides, Stop now, bundle and share link)
- [X] T076 [P] [US4] Jest tests for `RecipeApply` and `RunStatusCard` in `public/app/features/support-bundles/recipes/*.test.tsx`

**Checkpoint**: US4 works

---

## Phase 7: User Story 5 - Trusted publishers (Priority: P2)

**Goal**: Org admins manage org-level publishers; keys isolated per org.

**Independent Test**: Add key in org A, verify in A, untrusted in B; collision refused generically.

### Tests for User Story 5

- [X] T077 [P] [US5] API and `TestIntegrationPublishers` tests: key ID derivation, per-org trust, unique `support_publisher.key_id` collision with generic 409, built-in/instance not removable, in `SBI/api_publishers_test.go`

### Implementation for User Story 5

- [X] T078 [US5] Publisher store (add/list/remove) in `SBI/store_sql.go` using `support_publisher.key_id`, `support_publisher.name`, `support_publisher.public_key`
- [X] T079 [US5] Public key parsing (base64 raw or PEM) and key ID computation in `recipes/keys.go`
- [X] T080 [US5] Routes `GET/POST /publishers`, `DELETE /publishers/:keyId` (`support.publishers:write`) in `SBI/api_publishers.go`; merged list with `kind` and `removable`

### Frontend for User Story 5 (separate PR)

- [X] T081 [US5] `recipes/Publishers.tsx` (list, add with name + key, remove) and Jest test `Publishers.test.tsx`

---

## Phase 8: User Story 6 - Server admin continuity (Priority: P3)

**Goal**: Regression protection for server admins and config switches.

**Independent Test**: Existing server flow unchanged; `server_admin_only` and `org_bundles_enabled` honored.

- [X] T082 [P] [US6] Tests: `server_admin_only=true` denies org admin on server page/instance creation; `org_bundles_enabled=false` hides org page; existing collector output unchanged in `SBI/api_test.go`
- [X] T083 [US6] Ensure nav/route gating and roles honor both settings (T012, T024); fix gaps in `SBI/models.go` and `pkg/services/navtree/navtreeimpl/navtree.go`
- [X] T084 [US6] Verify instance-wide recipe apply on the server page with Grafana Admin (log_level allowed) in `SBI/api_recipes_test.go`

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T085 [P] Multi-org leak test: no other-org data in org bundles, no credentials in any bundle (SC-007) in `SBI/service_bundle_test.go`
- [X] T086 [P] Documentation for the new settings and toggle in `docs/sources/` (read `docs/AGENTS.md` first)
- [X] T087 Run `make gen-go`, `make lint-go`, `pnpm lint`, `pnpm typecheck`, `make i18n-extract`, `make gen-feature-toggles`
- [X] T088 Run quickstart.md scenarios 1–5 and fix discrepancies, including two-instance override convergence (SC-005)
- [X] T089 Final security review: SSRF, XSS (no `dangerouslySetInnerHTML`), public endpoint headers, metric label audit

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocks all) → stories.
- **US1** first (MVP); **US2** depends on US1 builder (T020); **US3** depends on US1 store/API and US2 file output for viewer content; **US4** depends on US1–US3 (bundle step, share link) and T063; **US5** depends on T065 verify lookup and can start after T012/T005; **US6** after US1 and US4.
- Within a story: tests → store/models → services → endpoints → frontend. Frontend tasks need the backend contract only, so they can start in parallel once contracts are fixed.

## Parallel Examples

- Phase 2: T009, T010, T011, T014 in parallel after T007.
- US2: T034, T035, T036 together; tests T030–T033 together.
- US3: T053 and T054 viewer components together while backend T047–T050 proceeds.
- US4: T059–T062 tests, then T063 and T064 together.

## Implementation Strategy

- **MVP**: Phase 1 + 2 + US1 (org-scoped bundles), validate independently.
- Then US2 and US3 (remaining P1), then US4 and US5 (P2), then US6 and Polish.
- Backend PRs land before their frontend PRs, behind `supportCenter` (off by default).
