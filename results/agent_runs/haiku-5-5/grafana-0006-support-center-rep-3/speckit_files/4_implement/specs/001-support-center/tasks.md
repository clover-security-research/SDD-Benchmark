---

description: "Task list for Support Center"

---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Testing section and AGENTS.md ("Write tests for new functionality") require them, even though the spec does not ask for TDD. Write each story's tests before its implementation tasks.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**PRs**: Backend tasks (Go, `pkg/`, `conf/`) ship as PR 1. Frontend tasks (`public/app/`, `packages/`, `e2e/`) ship as PR 2 and depend only on `contracts/support-bundles-api.md`. Both are behind the `supportCenter` toggle (AGENTS.md: separate PRs).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Constrained fields cite `data-model.md` by `Entity.field`, for example (data-model.md, `Share link.label`)

## Path Conventions

- Backend: `pkg/services/supportbundles/`, `pkg/infra/log/`, `pkg/services/sqlstore/migrations/`, `pkg/services/featuremgmt/`, `pkg/api/dtos/`, `pkg/server/`
- Frontend: `public/app/features/support-bundles/`, `public/app/routes/`, `public/app/core/navtree/sections/`
- E2E: `e2e/support-center/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle and configuration defaults that every later task reads

- [X] T001 Register the `supportCenter` toggle (public preview stage, FR-038) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [X] T002 [P] Add the six new `[support_bundles]` keys with their defaults (`org_bundles_enabled`, `share_links_enabled`, `share_link_ttl`, `server_log_lines`, `connectivity_max_endpoints`, `recipe_publisher_keys`) to `conf/defaults.ini` and mirror them in `conf/sample.ini` (contracts/configuration.md section 2, FR-039)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared schema, interfaces, redaction, access rules, metrics and wiring that all user stories use. No story work starts until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create `pkg/services/sqlstore/migrations/support_center_mig.go` with tables `support_bundle_share_link`, `support_recipe_publisher`, `support_recipe_run` and `support_log_level_override`, their columns and the indexes in data-model.md "Migration notes". Constrained columns: (data-model.md, `Share link.token_hash`) unique; (data-model.md, `Share link.bundle_uid`) indexed; (data-model.md, `Recipe publisher.identifier`) unique with `org_id`; (data-model.md, `Recipe run.recipe_id`) unique with `org_id`; (data-model.md, `Log-level override.ends_at`) indexed with `ended_at`. Register it in the migration list
- [X] T004 [P] Add migration integration test `pkg/services/sqlstore/migrations/support_center_mig_integration_test.go` (`TestIntegrationSupportCenterMigration`) checking that all four tables and the unique indexes exist on SQLite, MySQL and PostgreSQL
- [X] T005 Extend `Collector` in `pkg/services/supportbundles/interface.go` with `Scope` (`organization` | `instance`) and `AlwaysIncluded` (data-model.md, `Collector.Scope`; FR-003, FR-004), and extend `Bundle` with `OrganizationID`, `Scope`, `Collectors`, `RecipeRunID`, `Encrypted`, `Size` and `Replica` (data-model.md, `Support bundle.organizationId`, `Support bundle.scope`, `Support bundle.encrypted`, `Support bundle.size`, `Support bundle.replica`)
- [X] T006 Classify existing collectors with a scope and always-included flag, wherever they are registered (`pkg/services/supportbundles/supportbundlesimpl/collectors.go`, `db_collector.go`, `pkg/services/supportbundles/bundleregistry/service.go`). Instance scope: `basic`, `settings`, `db`, `usage-stats`, `users`, LDAP and OAuth collectors (LDAP, OAuth and `users` not on by default). Organization scope: `plugins`, `folder-stats`, `connectivity`. Existing collector output must not change (spec Assumptions)
- [X] T007 Store changes in `pkg/services/supportbundles/supportbundlesimpl/store.go`: read a missing `organizationId` as `0` and derive scope from it (FR-040). Validate that `scope = organization` requires `organizationId > 0` and `scope = instance` requires `organizationId = 0` (data-model.md, `Support bundle.organizationId`, `Support bundle.scope`). Add table tests in `pkg/services/supportbundles/supportbundlesimpl/store_test.go`
- [X] T008 [P] Create `pkg/services/supportbundles/redaction/redaction.go` and `redaction_test.go`: (a) JSON keys whose name contains `password`, `secret`, `token` or `key` (case-insensitive) become `*********`; (b) text lines matching `(password|secret|token|key)\S*\s*[=:]\s*\S+` are masked; (c) HAR request and response headers `Authorization`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`, names containing `api-key`, `apikey`, `x-api-key` or `token`, and credential-like URL query parameters are masked. Table-driven tests with fixtures (research R-02; FR-014; SC-008)
- [X] T009 Pass every `SupportItem` through redaction in `bundle()` in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`, before compression and before encryption. Add a test in `service_bundle_test.go` that a secret value in any file never appears unmasked in the archive (FR-014)
- [X] T010 Create `pkg/services/supportbundles/supportbundlesimpl/access.go`: fixed-role registrations (reader and writer granted to `OrgAdmin` always; new sharer role for `support.bundles:share` and publisher-writer role for `support.publishers:manage`, both granted to `OrgAdmin` and `GrafanaAdmin`); and `canUseScope(user, scope)` implementing the scope gate (instance scope requires `GrafanaAdmin` when `server_admin_only` is true; organization scope requires the action permission in the current org) (research R-09; FR-035, FR-036). Unit tests for the `server_admin_only` true and false matrix in `access_test.go`
- [X] T011 Create `pkg/services/supportbundles/supportbundlesimpl/metrics.go`: histogram `grafana_support_bundle_creation_duration_seconds` with label `scope` (`organization`, `instance`) and counter `grafana_support_bundle_share_downloads_total`, both via `promauto.With(reg)` with full names in `Name` and the registerer injected (research R-12; FR-043; `contribute/backend/instrumentation.md`). Test that two services with separate registries do not collide
- [X] T012 Parse and validate the new settings in `pkg/services/supportbundles/supportbundlesimpl/config.go` (new file): `share_link_ttl` > 0 and <= 168h, `server_log_lines` 1 to 10000, `connectivity_max_endpoints` 0 to 10, `recipe_publisher_keys` whitespace-separated 32-byte base64 Ed25519 keys. Invalid values fail startup naming the key (contracts/configuration.md section 2). Tests in `config_test.go`
- [X] T013 Update `ProvideService` in `pkg/services/supportbundles/supportbundlesimpl/service.go` to take the registerer, the `httpclient.Provider`, the SQL store and the new config, then run `make gen-go` and commit the regenerated `pkg/server/wire_core.go` and `pkg/server/bootstrap/wire/` (AGENTS.md Wire DI)
- [X] T014 Register the new route group in `pkg/services/supportbundles/supportbundlesimpl/api.go` behind the `supportCenter` toggle. Existing routes keep their behaviour when the toggle is off. Test in `api_toggle_test.go` that new routes return 404 when the toggle is off (contracts/configuration.md section 1)
- [X] T015 [P] Expose `supportCenter` and the effective `org_bundles_enabled`, `share_links_enabled`, `connectivity_max_endpoints` and `server_log_lines` in `pkg/api/dtos/frontend_settings.go` (contracts/configuration.md section 5; PR 1 carries the payload, PR 2 reads it)
- [X] T016 [P] Create the RTK Query base slice `public/app/features/support-bundles/state/api.ts` on `/api/support-bundles` with the tag types for bundles, shares, recipes, publishers and collectors. Endpoints are added per story (AGENTS.md: RTK Query for new data fetching; research R-14)
- [X] T017 [P] Create `public/app/features/support-bundles/viewer/TextFileView.tsx` that renders JSON and log content as plain text with no HTML parsing (FR-015). It is used by the viewer (US8) and the share page (US2)

**Checkpoint**: Foundation ready. Story work can start in parallel.

---

## Phase 3: User Story 1 - Org admin creates a bundle for their organization (Priority: P1) 🎯 MVP

**Goal**: An organization administrator creates, lists, downloads and deletes support bundles for their current organization from Administration → Support.

**Independent Test**: Sign in as an organization administrator of a non-default organization, create a bundle with default collectors, and confirm it completes, is listed under that organization only, and contains the basic information and server log files.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T018 [P] [US1] Unit tests for the organization list filter and newest-first ordering in `pkg/services/supportbundles/supportbundlesimpl/api_org_test.go`
- [X] T019 [P] [US1] `TestIntegrationOrgBundleList` in `pkg/services/supportbundles/supportbundlesimpl/store_integration_test.go`: listing filters by `organizationId` and never returns another org's bundles
- [X] T020 [P] [US1] Handler tests in `api_org_test.go`: org admin creating `scope=organization` gets 201 with `organizationId`; `scope=instance` gets 403 when `server_admin_only` is true; Editor and Viewer get 403 (FR-036)
- [X] T021 [P] [US1] Jest and React Testing Library test `public/app/features/support-bundles/org/OrgSupportPage.test.tsx`: lists only org bundles and hides create controls without permission

### Implementation for User Story 1

- [X] T022 [US1] Implement `GET /api/support-bundles` for the organization in `pkg/services/supportbundles/supportbundlesimpl/api_org.go`. Return state, creator, size, expiry, scope, `organizationId`, collectors, encrypted, replica and `shareStatus`, newest first (contracts/support-bundles-api.md GET; FR-006). `shareStatus` is filled in by T042
- [X] T023 [US1] Extend `POST /api/support-bundles` in `api_org.go` with optional `scope`. Non-GrafanaAdmin callers default to `organization`. A legacy request with only `collectors` still works. The response adds `scope` and `organizationId` (FR-001, FR-005). Refuse organization scope when `org_bundles_enabled` is false
- [X] T024 [US1] Implement `GET /api/support-bundles/:uid` and `DELETE /api/support-bundles/:uid` in `api_org.go` with `support.bundles:read` and `support.bundles:delete` plus the scope gate. Keep the 409 for pending bundles (contracts/support-bundles-api.md)
- [X] T025 [US1] Implement `GET /api/support-bundles/collectors` in `api_org.go`, returning `uid`, `displayName`, `description`, `scope`, `alwaysIncluded` and `includedByDefault`. The organization page receives only `scope = organization` collectors (FR-003)
- [X] T026 [US1] In `service_bundle.go`, record `organizationId`, `scope`, `collectors`, `creator` and `size` on the bundle. Add the always-included `basic` collector regardless of the selection (FR-004). Observe the creation duration histogram with `scope` (T011)
- [X] T027 [US1] Log one Info line on create and on delete with `bundleId`, `orgId` and `userLogin` (FR-041). Count bundles created per scope in usage stats (FR-042)
- [X] T028 [US1] Create `public/app/features/support-bundles/org/OrgSupportPage.tsx` (bundle list through `state/api.ts`, create button), `org/OrgCreateBundleForm.tsx` (collector picker limited to `scope = organization`) and `org/BundleRow.tsx` (state, creator, size, expiry, share status)
- [X] T029 [US1] Add the route `/admin/support` in `public/app/routes/routes.tsx`, gated by the `supportCenter` setting, and the Administration → Support entry in `public/app/core/navtree/sections/admin.navEntry.ts`
- [X] T030 [US1] Add `data-testid` selectors for the org page controls through the e2e-selectors package (see the `add-e2e-selectors` skill)
- [ ] T031 [US1] Playwright test `e2e/support-center/org-bundle.spec.ts`: an org admin creates a bundle, and an Editor sees no create or share controls (quickstart section 2)

**Checkpoint**: User Story 1 works independently. This is the MVP.

---

## Phase 4: User Story 2 - Share a finished bundle with support without a Grafana account (Priority: P1)

**Goal**: An org admin creates a share link for a finished bundle, and a support engineer without a Grafana account can open it, browse files, read them and download the archive. Revoking the link stops access at once.

**Independent Test**: Create a bundle, create a share link, open the link in a signed-out browser session, confirm the file list, file viewing and archive download all work, then revoke the link and confirm it stops working immediately.

### Tests for User Story 2 ⚠️

- [X] T032 [P] [US2] Unit tests in `pkg/services/supportbundles/share/token_test.go`: 32 random bytes, base64url without padding (43 characters), SHA-256 hash stored, plaintext never logged (FR-017)
- [X] T033 [P] [US2] `TestIntegrationShareLinkLimit` in `pkg/services/supportbundles/share/store_integration_test.go`: concurrent creates cannot exceed 3 active links per bundle, `token_hash` is unique, and revoke takes effect on the next read (FR-019, FR-021; SC-005)
- [X] T034 [P] [US2] `synctest` test in `pkg/services/supportbundles/share/expiry_test.go`: a link is refused 7 days after creation, a download does not extend expiry, and `share_link_ttl` is honoured (FR-022; SC-005)
- [X] T035 [P] [US2] Handler tests in `pkg/services/supportbundles/supportbundlesimpl/api_shared_test.go`: anonymous routes never call RBAC middleware; every refusal returns 404 with the identical `not found or expired` body; unknown, revoked, expired, deleted, incomplete and encrypted bundles are refused (data-model.md "Access rule")
- [X] T036 [P] [US2] Jest test `public/app/features/support-bundles/shares/ShareLinkDialog.test.tsx`: the URL is shown once, and the list shows label, creation time, expiry and download count
- [ ] T037 [P] [US2] Playwright test `e2e/support-center/share-link.spec.ts`: a signed-out browser opens the link, reads a file, downloads the archive, then the revoked link is refused

### Implementation for User Story 2

- [X] T038 [US2] Create `pkg/services/supportbundles/share/token.go` with token generation (`crypto/rand`, 32 bytes, `base64.RawURLEncoding`), SHA-256 hashing and the URL builder `https://<grafana>/support/shared/<token>` from the root URL (research R-11; FR-017)
- [X] T039 [US2] Create the SQL link store `pkg/services/supportbundles/share/store.go` on `support_bundle_share_link`. Create uses `INSERT ... SELECT ... WHERE count < 3`. Also add list, idempotent revoke, and download counter update. Constrained columns: (data-model.md, `Share link.token_hash`), (data-model.md, `Share link.bundle_uid`), (data-model.md, `Share link.org_id`), (data-model.md, `Share link.expires_at`), (data-model.md, `Share link.revoked_at`), (data-model.md, `Share link.download_count`), (data-model.md, `Share link.last_downloaded_at`)
- [X] T040 [US2] Implement the signed-in share routes in `api_org.go`: `POST /:uid/shares` (409 for not complete, encrypted, `share_links_enabled = false` and the 3-link limit, with a message that names the limit; the `url` is returned only here), `GET /:uid/shares` (no token, no URL), and `DELETE /:uid/shares/:linkId` (204, idempotent). Permission `support.bundles:share` plus the scope gate. Label is optional and at most 120 characters (data-model.md, `Share link.label`). Log `shareLabel` (FR-041)
- [X] T041 [US2] Implement the anonymous routes in `pkg/services/supportbundles/supportbundlesimpl/api_shared.go`, registered outside the signed-in group: `GET shared/:token`, `GET shared/:token/files/:name` and `GET shared/:token/download`. The download increments the counter and the metric (T011), sets `Cache-Control: no-store`, and does not change `expiresAt` (contracts/support-bundles-api.md section 3; FR-018, FR-022)
- [X] T042 [US2] Populate `shareStatus` (active links and max 3) in the list response in `api_org.go`
- [X] T043 [US2] Revoke all links in the same handler as bundle delete (FR-021). In the cleanup job, keep a bundle while it has an unexpired, unrevoked link past its 72-hour expiry (FR-023)
- [X] T044 [US2] Create `public/app/features/support-bundles/shares/ShareLinkDialog.tsx` (label, create, URL shown once with copy) and `shares/ShareLinkList.tsx` (label, created, expiry, downloads, last download, revoke). Mount them in `org/BundleRow.tsx`
- [X] T045 [US2] Create `public/app/features/support-bundles/shared/SharedBundlePage.tsx` for `/support/shared/:token`. Use `TextFileView` (T017) and a download link. Register it as a public route in `public/app/routes/routes.tsx`, confirming the anonymous-route pattern used by public dashboards (research open item 7)

**Checkpoint**: User Stories 1 and 2 work independently.

---

## Phase 5: User Story 3 - Support checks connectivity from the Grafana server (Priority: P1)

**Goal**: A bundle records each data source's health check and up to 10 extra URLs as HAR files, with a summary table, and the viewer can copy any request as a cURL command with credentials masked.

**Independent Test**: Create a bundle with the connectivity collector and two extra URLs, one reachable and one failing. Confirm one HAR file per data source and one for the endpoints, a summary table with pass or fail per item, and a working "Copy as cURL" for each recorded request.

### Tests for User Story 3 ⚠️

- [X] T046 [P] [US3] `synctest` tests in `pkg/services/supportbundles/connectivity/endpoints_test.go`: a 15-second timeout is recorded as failed with a timeout reason while other results are still produced; redirects stop at 10; at most 5 endpoints are fetched concurrently (FR-009; research R-04)
- [X] T047 [P] [US3] Unit tests in `connectivity/body_test.go`: only the first 64 KB of a response body is kept (FR-007)
- [X] T048 [P] [US3] Validation tests in `api_org_test.go`: a non-`http`/`https` URL and an 11th URL are refused with 400 naming the field (FR-009; contracts/support-bundles-api.md POST)
- [X] T049 [P] [US3] Unit tests in `connectivity/har_test.go`: credential headers and query parameters in recorded exchanges are masked, and the request shape is unchanged (FR-008; research R-02)
- [X] T050 [P] [US3] Jest tests `viewer/HarView.test.tsx` (masked values shown, "Copy as cURL" output uses the masked values) and `viewer/SummaryTable.test.tsx` (pass and fail rows with all columns) under `public/app/features/support-bundles/`

### Implementation for User Story 3

- [X] T051 [US3] Locate the alert-notification proxy and TLS settings used for outbound notifications, then implement the endpoint fetch to use the same settings through `httpclient.Provider` (FR-011, research open item 1). Add a parity test. Record the finding in `research.md` R-04
- [X] T052 [US3] Create `connectivity/datasource.go`: run each selected data source's health check under `harcapture.WithCapture` with a 15-second deadline through the `pluginClient.CheckHealth` path (research R-03; FR-007). Write one HAR file per data source. A data source without a health check is recorded as "not checkable". Confirm the not-implemented response with a test plugin fixture (research open item 2)
- [X] T053 [US3] Create `connectivity/endpoints.go`: fetch each extra URL with GET through `httpclient.Provider`, 15-second timeout, redirects up to 10, 64 KB body cap, concurrency 5, one `harcapture` buffer per URL, written into one `endpoints.har` (FR-009; research R-04). The recipe `endpoint` step will reuse this function (T083)
- [X] T054 [US3] Create `connectivity/summary.go`: one row per data source and extra endpoint with pass or fail, status code, DNS result, resolved address, latency, TLS certificate expiry, and "not checkable" where it applies. Write it as the bundle summary file (FR-010)
- [X] T055 [US3] Wire the connectivity collector into bundle creation in `service_bundle.go`, with `dataSourceUids` and `extraUrls` from the POST body. Validate `extraUrls` (http/https only, at most `connectivity_max_endpoints`) before the bundle is created (contracts/support-bundles-api.md POST)
- [X] T056 [US3] Create `public/app/features/support-bundles/viewer/HarView.tsx` (request list, detail pane with headers, status, timing and body as text, "Copy as cURL" using the masked values) and `viewer/SummaryTable.tsx` (summary table)
- [X] T057 [US3] In `org/OrgCreateBundleForm.tsx`, add the extra URL list (max 10, http/https checked client-side, server is the authority) and show the connectivity collector for organization scope
- [ ] T058 [US3] Playwright test `e2e/support-center/connectivity.spec.ts`: a bundle with one reachable and one failing URL shows pass and fail rows and a working copy-as-cURL (quickstart section 3)

**Checkpoint**: User Stories 1, 2 and 3 work independently.

---

## Phase 6: User Story 4 - Support receives the recent server log with every bundle (Priority: P2)

**Goal**: Every bundle contains the most recent server log lines at the current level, and `basic.json` names the replica that produced them.

**Independent Test**: Generate known log lines on a running server, create a bundle, and confirm the server log excerpt ends with those lines and contains no more than the configured number of lines.

### Tests for User Story 4 ⚠️

- [X] T059 [P] [US4] Unit tests in `pkg/infra/log/logbuffer_test.go`: bounded capacity with the oldest lines dropped, only lines at the effective level are kept, and concurrent writes are safe under `-race`
- [X] T060 [P] [US4] Unit tests in `pkg/services/supportbundles/logexcerpt/logexcerpt_test.go`: at most N most recent lines are returned; when `[log] enabled = false`, the file says so rather than being missing (research R-05)
- [X] T061 [P] [US4] Test in `service_bundle_test.go` that `basic.json` records `replica` from `InstanceID`, falling back to the hostname (FR-013)
- [X] T062 [P] [US4] `TestIntegrationServerLogExcerpt` in `service_bundle_integration_test.go`: a bundle's `server-logs.txt` ends with the known lines and has at most `server_log_lines` lines (FR-012; SC-003)

### Implementation for User Story 4

- [X] T063 [US4] Create `pkg/infra/log/logbuffer.go`: a bounded ring of formatted lines at the effective level, attached after the level filter in `ReadLoggingConfig` in `pkg/infra/log/log.go`. Capacity comes from `server_log_lines` at startup (research R-05)
- [X] T064 [US4] Create `pkg/services/supportbundles/logexcerpt/logexcerpt.go`: copy the last N lines into `server-logs.txt`. Scope is organization and instance, `AlwaysIncluded` is true (FR-004). Register it in `bundleregistry` (FR-012)

**Checkpoint**: User Story 4 works independently.

---

## Phase 7: User Story 5 - Support sends a signed recipe that turns on debug logging for a few hours (Priority: P2)

**Goal**: An administrator pastes a signed recipe, sees its plain-language steps with a "Verified · <publisher>" label, and applies it. Debug loggers change level for the stated time and are restored automatically on every replica. A bundle step can create a bundle and share link later. Stop now restores everything.

**Independent Test**: Apply a test recipe signed by a trusted test publisher, confirm the named logger changes level and the countdown is shown, press Stop now, and confirm the level is restored. Then apply a recipe with a bundle step and confirm the bundle is created after the stated delay.

### Tests for User Story 5 ⚠️

- [X] T065 [P] [US5] Canonical JSON test vector in `pkg/services/supportbundles/recipe/canonical_test.go`: sorted keys at every depth, no HTML escaping, floats refused, `null` refused in the body (contracts/recipe-format.md section 3)
- [X] T066 [P] [US5] Verification tests in `recipe/verify_test.go`: check order (unknown publisher, expiry, key match, signature, steps); a one-character edit gives `bad_signature`; unknown top-level or step fields are refused; fixed reason strings (contracts/recipe-format.md section 2; FR-025, FR-044; SC-007)
- [X] T067 [P] [US5] Step validation tests in `recipe/steps_test.go`: unknown logger name refused with the name shown; invalid level refused; `minutes` 0 and 1441 refused; non-`http`/`https` endpoint refused; unknown collector UID refused for the scope; at most one `bundle` step; `afterMinutes` 0 to 1440; at most 20 steps; `id` pattern (contracts/recipe-format.md section 1; FR-028)
- [X] T068 [P] [US5] `synctest` tests in `pkg/services/supportbundles/schedule/overrides_test.go`: a 240-minute override is restored within one reconciler tick (15 s), Stop restores immediately and is idempotent, a restarted replica does not re-apply older overrides, and the 1-minute restore bound holds (research R-06; SC-006)
- [X] T069 [P] [US5] `TestIntegrationRecipeRunStore` in `recipe/store_integration_test.go`: a second apply of the same `recipe_id` in the same org returns the existing run (FR-034), and the conditional claim lets exactly one replica move `bundle_state` from `scheduled` to `running` (research R-07)
- [X] T070 [P] [US5] Handler tests in `pkg/services/supportbundles/supportbundlesimpl/api_recipes_test.go`: dry run returns steps and the label without creating a run; 201 for a new run and 200 for an existing one; 403 for unknown publisher or bad signature; 410 for expired; a second stop returns 200 with the same state
- [X] T071 [P] [US5] Jest tests `public/app/features/support-bundles/recipes/RecipePaste.test.tsx` and `recipes/RecipeStatusCard.test.tsx`: plain-language steps, "Verified · <name>" label, countdown per `log_level` step, idempotent Stop now

### Implementation for User Story 5

- [X] T072 [US5] Add `SetLoggerLevelOverride(name, level)` and `ClearLoggerLevelOverride(name)` to `logManager` in `pkg/infra/log/log.go`, reusing the named-logger initialise path under the existing mutex (research R-06)
- [X] T073 [US5] Create `recipe/model.go` and `recipe/canonical.go`: decode with `UseNumber`, refuse floats, encode with sorted keys, no insignificant whitespace, `SetEscapeHTML(false)` (research R-07)
- [X] T074 [US5] Create `recipe/verify.go`: Ed25519 verification over the canonical body, publisher lookup in the order org, instance, built-in, and the fixed reason strings. Create `recipe/builtin.go` with an empty built-in key constant, since the key material is not available (research R-08, open item 4)
- [X] T075 [US5] Create `recipe/steps.go`: validate each step against the rules in contracts/recipe-format.md section 1. Constrained fields: (data-model.md, `Log-level override.logger_name`) must be a known name from `[log] filters` or the known list; (data-model.md, `Log-level override.level`) one of `debug`, `info`, `warn`, `error`; (data-model.md, `Log-level override.ends_at`) at most 1,440 minutes from `created_at`
- [X] T076 [US5] Create the SQL stores `recipe/store.go` on `support_recipe_run` and `support_log_level_override`. Constrained columns: (data-model.md, `Recipe run.recipe_id`), (data-model.md, `Recipe run.title`, 200 characters), (data-model.md, `Recipe run.publisher_source`), (data-model.md, `Recipe run.state`), (data-model.md, `Recipe run.bundle_state`), (data-model.md, `Log-level override.ended_at`), (data-model.md, `Log-level override.created_at`). Ending an override is idempotent
- [X] T077 [US5] Create `schedule/reconciler.go`, run on every replica every 15 seconds from `ProvideService`. Each tick: apply overrides with `ends_at > now`, `ended_at` null and `created_at` after this process started; revert overrides with `ends_at <= now`, restoring the configured level; claim due bundle steps with a conditional update (research R-06, R-07; SC-006)
- [X] T078 [US5] Implement `POST /api/support-bundles/recipes` in `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go`: dry run (`?dryRun=true`), then apply. Apply is idempotent per org (FR-034). Enforce the scope gate for instance scope (FR-032). Run `endpoint` steps through `connectivity/endpoints.go` (T053), with the FR-009 rules (FR-029, FR-045). Refuse the whole recipe on any failure (FR-025, SC-007)
- [X] T079 [US5] Implement `GET /api/support-bundles/recipes` and `POST /api/support-bundles/recipes/:runId/stop` in `api_recipes.go`. Stop restores every override of the run and cancels a scheduled bundle step, and is idempotent. Return the run status object from contracts/support-bundles-api.md section 4. Log and count usage per publisher source (FR-033, FR-041, FR-042)
- [ ] T080 [US5] In the reconciler, create the recipe's bundle after `afterMinutes` in the applying scope with the listed and always-included collectors. With `share` true, create a share link (FR-031). If the run was stopped, do not create the bundle. Deleting a run cancels a scheduled step and deletes its bundle with its links (spec edge cases)
- [X] T081 [US5] Create `public/app/features/support-bundles/recipes/RecipePaste.tsx` (paste or upload, dry run, plain-language steps, "Verified · <name>" label, refusal reasons) and `recipes/RecipeStatusCard.tsx` (countdown per `log_level` step, Stop now, share link when ready, per-replica failures)
- [X] T082 [US5] Add the route `/admin/support/recipes` in `public/app/routes/routes.tsx`, the Recipes link on the organization page, and the recipe RTK Query endpoints in `state/api.ts`
- [ ] T083 [US5] Playwright test `e2e/support-center/recipe-status-card.spec.ts` using a test publisher key: apply, see the countdown, Stop now, and see the level restored (quickstart section 6)

**Checkpoint**: User Stories 1 to 5 work independently.

---

## Phase 8: User Story 6 - Trusted publishers for recipes (Priority: P2)

**Goal**: Org admins add and remove publishers for their own organization. Server admins add instance publishers in configuration. A publisher's identifier is computed from its key.

**Independent Test**: As an organization administrator, add a publisher with a display name and public key, paste a recipe signed by it, and confirm the label shows that display name. Confirm the publisher does not appear or verify in a different organization.

### Tests for User Story 6 ⚠️

- [X] T084 [P] [US6] `TestIntegrationRecipePublisherStore` in `pkg/services/supportbundles/publisher/store_integration_test.go`: `(org_id, identifier)` uniqueness returns 409; `display_name` is at most 120 characters; `public_key` must be 32 bytes (data-model.md, `Recipe publisher.identifier`, `Recipe publisher.display_name`, `Recipe publisher.public_key`)
- [X] T085 [P] [US6] Handler tests in `api_publishers_test.go`: DELETE of a built-in or instance publisher returns 403; removing an org publisher makes later recipes from it refused while applied runs keep their state; a publisher does not verify in another org (US6 scenario 4)
- [X] T086 [P] [US6] Jest test `public/app/features/support-bundles/publishers/PublisherTable.test.tsx`: add-form validation, read-only rows for built-in and instance publishers

### Implementation for User Story 6

- [X] T087 [US6] Create `pkg/services/supportbundles/recipe/keys.go`: the identifier is the first 16 lowercase hex characters of SHA-256 of the raw 32-byte public key (FR-027; contracts/recipe-format.md section 4)
- [X] T088 [US6] Create the SQL store `pkg/services/supportbundles/publisher/store.go` on `support_recipe_publisher`, scoped by `org_id`. The identifier is computed from the key, never taken from input (data-model.md, `Recipe publisher.org_id`)
- [X] T089 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/api_publishers.go`: `GET` (org publishers plus read-only built-in and instance publishers), `POST` (201; 400 for a bad key; 409 for a duplicate), and `DELETE` (204 for org publishers only; 403 otherwise). Permission `support.publishers:manage`. Log each change
- [X] T090 [US6] In `recipe/verify.go`, limit org publisher lookup to the recipe's own org, with instance and built-in sources usable everywhere (FR-026; research R-08)
- [X] T091 [US6] Create `public/app/features/support-bundles/publishers/PublisherTable.tsx` and `publishers/PublisherAddForm.tsx`, and add the route `/admin/support/publishers` in `public/app/routes/routes.tsx`

**Checkpoint**: User Stories 1 to 6 work independently.

---

## Phase 9: User Story 7 - Server administrator keeps instance-wide bundles (Priority: P2)

**Goal**: Server admins keep creating instance-wide bundles from Server admin → Support with the same collectors as before, plus the server log excerpt. Existing API callers keep working unchanged.

**Independent Test**: As a server administrator, create a bundle from the server administration page and confirm it is instance-scoped and contains the same files as before plus the server log excerpt.

### Tests for User Story 7 ⚠️

- [X] T092 [P] [US7] Legacy compatibility test in `pkg/services/supportbundles/supportbundlesimpl/api_legacy_test.go`: `POST` with only `collectors` returns 201 and adds `scope: "instance"` and `organizationId: 0` (FR-005; SC-009)
- [X] T093 [P] [US7] Test in `store_test.go` that a bundle stored without `organizationId` lists as instance-wide with its download link unchanged (FR-040)
- [X] T094 [P] [US7] Regression test in `service_bundle_test.go` that the file set and content of existing collectors are unchanged, and that instance bundles include `server-logs.txt` (spec Assumptions; FR-004)
- [X] T095 [P] [US7] Jest test `public/app/features/support-bundles/SupportBundles.test.tsx`: page heading is "Server admin → Support", all collectors are offered, and the server log note is shown

### Implementation for User Story 7

- [X] T096 [US7] Rename the instance page in `public/app/features/support-bundles/SupportBundles.tsx` to Server admin → Support, offer all collectors, and add the always-included server log note in `SupportBundlesCreate.tsx`. Rename the entry in `public/app/core/navtree/sections/help.navEntry.ts` and keep the URL `/support-bundles`
- [X] T097 [US7] Show the shared recipe components on the instance page with scope `instance`. Applying requires the instance rights from FR-032

**Checkpoint**: User Stories 1 to 7 work independently.

---

## Phase 10: User Story 8 - Bundle viewer before sharing (Priority: P3)

**Goal**: The creator, and anyone able to view the bundle, opens each file in the browser: JSON and logs as text, HAR as a request list with a detail pane, and the summary as a table. Encrypted bundles offer download only.

**Independent Test**: Open a bundle created with connectivity checks, view one file of each type, and confirm the rendering.

### Tests for User Story 8 ⚠️

- [X] T098 [P] [US8] Backend tests in `pkg/services/supportbundles/supportbundlesimpl/api_files_test.go`: the file list returns names and sizes; content type follows the file kind; encrypted bundles return 409; the scope gate applies
- [X] T099 [P] [US8] Jest test `public/app/features/support-bundles/viewer/BundleViewer.test.tsx`: JSON and logs render as text, HAR renders as a list with a detail pane, the summary renders as a table, and an encrypted bundle shows download only (FR-015, FR-016)

### Implementation for User Story 8

- [X] T100 [US8] Implement `GET /api/support-bundles/:uid/files` and `GET /api/support-bundles/:uid/files/:name` in `api_org.go`, with read permission and the scope gate. Use `text/plain; charset=utf-8` for JSON and logs, `application/json` for HAR and summary. Return 409 for encrypted bundles (contracts/support-bundles-api.md section 1)
- [X] T101 [US8] Create `public/app/features/support-bundles/viewer/BundleViewer.tsx` (file list and per-file pane) that mounts `TextFileView` (T017), `HarView` (T056) and `SummaryTable` (T056). Encrypted bundles show download only (FR-016)
- [X] T102 [US8] Open the viewer from `org/BundleRow.tsx` and the instance page for complete, unencrypted bundles

**Checkpoint**: All user stories are independently functional.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story verification, database coverage, documentation and security checks

- [X] T103 [P] Redaction end-to-end test (SC-008) in `service_bundle_integration_test.go`: a bundle built from a data source with a password, a secret header, an `Authorization` header and a `Cookie` finds no unmasked value in any archive file
- [X] T104 [P] Feature-toggle-off test for the whole feature (quickstart section 11): new routes return 404, the frontend routes are not registered, and `/support-bundles` and the legacy endpoint are unchanged
- [X] T105 Run `make gen-go` and `make gen-feature-toggles` and confirm no generated diff remains. Run `make lint-go`
- [X] T106 [P] Review every new metric and label against `contribute/backend/instrumentation.md` (registration, duplicate registration, bounded labels)
- [X] T107 [P] Documentation in `docs/` per `docs/AGENTS.md`: `[support_bundles]` reference for the new keys (note that `server_log_lines` takes effect after restart), and a short user guide. Find the existing support-bundle docs page with a search for `support_bundles` under `docs/`
- [X] T108 Run the integration suites on all databases: `make devenv sources=postgres_tests,mysql_tests`, then `make test-go-integration-postgres` and the MySQL equivalent. Confirm the SQLite run passes
- [ ] T109 Run `pnpm typecheck`, `pnpm lint`, `pnpm exec jest --no-watch public/app/features/support-bundles` and `pnpm e2e:playwright e2e/support-center/*.spec.ts`
- [X] T110 Security review of the diff: SQL is parameterised only; HAR, log and recipe text is rendered as text and never executed; tokens and recipe secrets are never logged. Record the recipe SSRF trade-off (spec Assumptions) and the existing diagnostics HAR redaction gap (research open item 5) for the security review. Do not report vulnerabilities in the repository (AGENTS.md)
- [ ] T111 Run the quickstart validation (`specs/001-support-center/quickstart.md`) end to end and record the outcome of each section

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 10)**: All depend on Foundational. Priority order is P1 (US1, US2, US3), then P2 (US4 to US7), then P3 (US8)
- **Polish (Phase N)**: Depends on the stories that ship in the release

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent MVP
- **US2 (P1)**: Starts after Foundational. Uses `shareStatus` from T042, which touches the same file as US1 (`api_org.go`). Coordinate by merging US1 first
- **US3 (P1)**: Starts after Foundational. Its HAR and summary viewers (T056) are reused by US8 (T101)
- **US4 (P2)**: Starts after Foundational. Independent
- **US5 (P2)**: Depends on US3 for the endpoint fetcher (T053). Its log-level override (T072) is in `pkg/infra/log/log.go` and does not need US4's buffer. Its bundle step uses US1 and US2 (T040, T080)
- **US6 (P2)**: Depends on US5's verifier (T074, T090). Its publisher store is independent
- **US7 (P2)**: Depends on US1 (bundle API) and US5 (recipe components on the instance page)
- **US8 (P3)**: Depends on US3 (T056) and Foundational T017

### Within Each User Story

- Tests are written first and must fail before implementation
- Stores before services, services before handlers, handlers before frontend wiring
- Backend PR before frontend PR for each story

### Parallel Opportunities

- Setup: T002 runs alongside T001
- Foundational: T004, T008, T015, T016, T017 can start once their dependencies are in place
- Within a story, all test tasks marked [P] can run in parallel
- Backend and frontend tasks in a story can run in parallel once the API contract (`contracts/support-bundles-api.md`) is fixed

---

## Parallel Example: User Story 2

```bash
# Launch all tests for User Story 2 together:
Task: "Unit tests in pkg/services/supportbundles/share/token_test.go"
Task: "TestIntegrationShareLinkLimit in pkg/services/supportbundles/share/store_integration_test.go"
Task: "synctest expiry test in pkg/services/supportbundles/share/expiry_test.go"
Task: "Handler tests in pkg/services/supportbundles/supportbundlesimpl/api_shared_test.go"
Task: "Jest test public/app/features/support-bundles/shares/ShareLinkDialog.test.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 3 (User Story 1)
3. **STOP and VALIDATE**: test User Story 1 independently (quickstart section 2)
4. Demo if ready

### Incremental Delivery

1. Foundation, then US1 (MVP)
2. Add US2 (share links) and US3 (connectivity). Together with US1 these are the P1 release
3. Add US4 to US7 (P2). US5 is the largest step and needs US3's fetcher
4. Add US8 (viewer)
5. Each story adds value without breaking earlier ones

### Team Strategy

After Foundational, one team can take the backend stories and another the frontend stories, as long as the frontend tasks for a story wait for that story's API to exist.

---

## Notes

- **Test inclusion**: Tests are included as a planning decision (plan.md Testing and AGENTS.md). The spec does not request TDD.
- **Built-in key**: The Grafana Labs Support public key is not in the repository (research R-08, open item 4). `recipe/builtin.go` stays empty until Grafana Labs supplies it. Tests use a test publisher.
- **Always-included collectors**: `basic` and `server-logs` are added to every bundle regardless of scope (FR-004), even though `basic` is classified as instance-scoped.
- **Open items**: Research open items 1 (T051), 2 (T052), 3 (not required for SC-006), 5 (T110) and 6 (restart semantics, decided in research R-06) are tracked above.
- **[P] tasks**: different files, no dependency on incomplete tasks.
- Commit after each task or logical group. No push without human approval (AGENTS.md).
