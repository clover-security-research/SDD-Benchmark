---

description: "Task list for Support Center (self-service support bundles, connectivity checks, share links and diagnostic recipes)"
---

# Tasks: Support Center — self-service support bundles, connectivity checks, share links and diagnostic recipes

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The repository rules (`AGENTS.md`: "Write tests for new functionality", `testing/synctest` instead of
sleeps, `frontend-testing-strategy` skill) and plan gates G2/G9 plus research R16 require them. SC-005 (authorization
matrix) and SC-007 (redaction corpus) are release gates.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7 from spec.md)
- Every task names exact file paths

## Path Conventions

Grafana monorepo (plan.md → Project Structure):

- Backend service: `pkg/services/supportbundles/` (`supportbundlesimpl/`, `bundleregistry/`, new `redact/`, `connectivity/`, `recipes/`)
- Infrastructure: `pkg/infra/log/` (separate Go module), `pkg/infra/httpclient/httpclientprovider/`
- Migrations: `pkg/services/sqlstore/migrations/`
- Frontend: `public/app/features/support-bundles/`, `public/app/types/supportBundles.ts`, `public/app/routes/routes.tsx`
- E2E: `e2e-playwright/various-suite/`

## Data-model citations

Constrained fields are cited as `data-model.md` `Entity.field`. Entity names map to data-model.md sections as follows:
`Bundle` and `ConnectivityRequest` = §1; `Collector` = §2; `ShareLink` = §3 (`support_bundle_share`);
`InstancePublisher` = §4a; `OrgPublisher` = §4b (`support_recipe_publisher`); `Recipe` and `RecipeStep` = §5 (step
validation table; `RecipeStep.logLevel`, `RecipeStep.endpoint`, `RecipeStep.collector`, `RecipeStep.bundle`);
`RecipeRun` and `StepState` = §6 (`support_recipe_run`); `LogLevelOverride` = §7 (`support_log_level_override`);
`ConnectivityResult` = §8. The canonical constraint lives in data-model.md; tasks only state an addition or narrowing.

## Decisions taken while generating tasks (nobody available to ask)

- **Phase order for P2 stories**: US5 (viewer) is placed **before** US4 (share links), although spec.md lists US4 first.
  Both are P2, and the share page (US4-2) reuses the viewer and the archive file API built in US5. Building US5 first
  avoids a forward dependency. Story labels keep spec.md numbering.
- **Copy as cURL and HAR rendering components** (FR-015, US2-7) are built and unit-tested in US2. US5 puts them into the
  bundle viewer page. US2's independent test (bundle contents) does not need the viewer page.
- **`share_links_enabled` in the UI** (US4-10): the contracts do not say how the frontend learns this setting. It is
  exposed as a new frontend setting `supportBundlesShareLinksEnabled`, next to the existing `supportBundlesEnabled`
  (`pkg/api/dtos/frontend_settings.go`, `pkg/api/frontendsettings/frontendsettings.go`). This changes no API response
  shape (SC-008).
- **New files not listed in plan.md**: `supportbundlesimpl/service_share.go` (share create/revoke logic, keeping
  `service.go` readable), `supportbundlesimpl/api_test.go`, `supportbundlesimpl/collectors_test.go`,
  `supportbundlesimpl/testdata/legacy_bundle.json` (SC-008 fixture). Page routes are registered in
  `supportbundlesimpl/api.go`, where the existing `/support-bundles` page routes already are, so `pkg/api/api.go` is
  not touched.
- **One migration** with all four tables goes in the Foundational phase (plan: "1 migration"). Each story adds its own
  store code and its `orgdelete` renderer.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration keys, shared frontend types and selectors

- [X] T001 Register the `supportCenter` feature toggle in `pkg/services/featuremgmt/registry.go` (stage public preview, `Expression: "false"`, `Generate{Go: true, React: true}`, owner identity-access team, per research.md R1), then run `make gen-feature-toggles` and commit the regenerated files (`pkg/services/featuremgmt/toggles_gen.go`, `toggles_gen.csv`, `toggles_gen.json`, `packages/grafana-data/src/types/featureToggles.gen.ts`)
- [X] T002 [P] Add the new `[support_bundles]` keys with their defaults and comments (`org_bundles_enabled`, `share_links_enabled`, `share_link_lifetime`, `server_log_lines`, `connectivity_max_endpoints`, `connectivity_private_allow_list`, `recipe_publishers`, `recipe_poll_interval`) to `conf/defaults.ini` and `conf/sample.ini`, as listed in contracts/configuration.md
- [X] T003 [P] Add the TypeScript DTOs from contracts/support-bundles-api.md, contracts/share-links-api.md, contracts/recipes-api.md and contracts/recipe-document.md (`BundleDTO`, `CreateBundleRequest`, `FileListDTO`, `ShareLinkDTO`, `ShareCreatedDTO`, `ShareInfoDTO`, `DatasourceOption`, `ConnectivitySummary`, HAR 1.2 entry types with the custom `_` fields from contracts/bundle-files.md, `RecipeVerifyResult`, `RecipeRunDTO`, `PublisherDTO`) to `public/app/types/supportBundles.ts`, with string-literal unions for `data-model.md` `Bundle.State`, `Bundle.Scope`, `ConnectivityResult.result`, `ConnectivityResult.kind`, `ConnectivityResult.capture`, `RecipeRun.state`, `RecipeRun.publisher_type` and `StepState` state values
- [X] T004 [P] Add a `SupportCenter` selector group in `packages/grafana-e2e-selectors/src/selectors/pages.ts` covering: page tabs, bundle list row, New bundle button, collector checkbox, data source picker, endpoint row and error, View/Share/Delete row actions, share-created URL and copy button, share links panel and Revoke button, viewer file list, HAR entry row, Copy as cURL button, recipe input, Verify/Apply/Confirm buttons, recipe status card and Stop now button, add-publisher form fields
- [X] T005 [P] Expose `supportBundlesShareLinksEnabled` (true only when `supportCenter` is on and `share_links_enabled=true`) in `pkg/api/dtos/frontend_settings.go` and `pkg/api/frontendsettings/frontendsettings.go`, and add the field to `packages/grafana-runtime/src/config.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Bundle and collector model, authorization helper, redaction, migration, settings, metrics, audit and
retention loop. All later stories rely on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T006 [P] Write table-driven tests for the shared redaction rules (`SensitiveName` containment and exact names, `RedactJSON` on nested objects and arrays, query-string and URL user-info redaction, form-encoded bodies, marker `*********`) in `pkg/services/supportbundles/redact/redact_test.go`
- [X] T007 [P] Write tests for `CollectorsForScope` (org scope returns only org collectors plus always-included OrgSafe ones; instance scope returns all; a collector with empty `Scope` never appears in org scope) in `pkg/services/supportbundles/bundleregistry/service_test.go`
- [X] T008 [P] Write tests for `canAccessBundle`/`hasInstanceAccess` covering every combination of bundle scope, bundle org, requester org, held action, Grafana-admin flag and `server_admin_only` (research.md R3) in `pkg/services/supportbundles/supportbundlesimpl/access_test.go`
- [X] T009 [P] Write a `testing/synctest` test that the fixed `Service.Run` loop runs cleanup on every 1h tick (not only twice), runs under `serverlock`, and removes expired bundles and bundles whose org no longer exists, in `pkg/services/supportbundles/supportbundlesimpl/service_test.go`

### Implementation for Foundational

- [X] T010 Extend the collector contract in `pkg/services/supportbundles/interface.go` per contracts/go-interfaces.md: `CollectorScope` constants, `Collector.Scope` and `Collector.OrgSafe` (`data-model.md` `Collector.Scope`, `Collector.OrgSafe`), `SupportFile` and `SupportItem.Files`, the `Collection` struct, and `WithCollection(ctx, Collection)` / `CollectionFromContext(ctx)`
- [X] T011 Extend `supportbundles.Bundle` in `pkg/services/supportbundles/interface.go` with the new JSON fields, using the types and zero values defined in `data-model.md` `Bundle.State`, `Bundle.Scope`, `Bundle.OrgID`, `Bundle.CreatorID`, `Bundle.Collectors`, `Bundle.Size`, `Bundle.Encrypted`, `Bundle.Replica`, `Bundle.RecipeRunUID`, `Bundle.FailedCollectors`, `Bundle.Connectivity`, plus the `ConnectivityRequest` type (`data-model.md` `ConnectivityRequest.datasourceUids`, `ConnectivityRequest.endpoints`; validation comes in US2)
- [X] T012 Update `pkg/services/supportbundles/supportbundlesimpl/store.go`: decode a missing scope as instance and a missing org as 0 (`data-model.md` `Bundle.Scope`, `Bundle.OrgID`); make `List()` decode into a struct without tar bytes (`data-model.md` `Bundle.TarBytes`); add an update method that persists `Size`, `Encrypted`, `Replica`, `FailedCollectors` and `State` on completion
- [X] T013 [P] Add `CollectorsForScope(scope)` to `pkg/services/supportbundles/bundleregistry/service.go` (returned entries keep `data-model.md` `Collector.UID`, `Collector.DisplayName`, `Collector.Description` unchanged), treating an empty scope as instance (`data-model.md` `Collector.Scope`) and admitting instance collectors into org scope only when they are always included and OrgSafe (`data-model.md` `Collector.IncludedByDefault`, `Collector.OrgSafe`)
- [X] T014 [P] Create the shared redaction package `pkg/services/supportbundles/redact/redact.go` per research.md R9: `Marker`, `SensitiveName`, `RedactJSON`, `RedactHeaders`, `RedactURL` (query values and user info), `RedactForm`, `RedactKeyVals`
- [X] T015 [P] Create migration `pkg/services/sqlstore/migrations/supportbundles_mig.go` with the four tables and indexes exactly as defined in `data-model.md` (`ShareLink.uid`, `ShareLink.bundle_uid`, `ShareLink.org_id`, `ShareLink.token_hash`, `ShareLink.label`, `ShareLink.expires_at`, `ShareLink.revoked_at`, `ShareLink.download_count`, `ShareLink.last_download_at`; `OrgPublisher.org_id`, `OrgPublisher.key_id`, `OrgPublisher.display_name`, `OrgPublisher.public_key` with unique `(org_id, key_id)`; all `RecipeRun` columns including the unique `RecipeRun.active_key` and indexed `RecipeRun.org_id`, `RecipeRun.next_action_at`; all `LogLevelOverride` columns with indexed `LogLevelOverride.run_uid`), and register it in `pkg/services/sqlstore/migrations/migrations.go`
- [ ] T016 Update the expected migration IDs in `pkg/services/sqlstore/migrations/migration_ids_golden_test.go` and run `go test -run TestMigrations ./pkg/services/sqlstore/migrations/` — **left for a human**: the golden test says coding agents must not regenerate `testdata/migration_ids.txt`. Run `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`; until then `TestOSSMigrationIDsGolden` fails listing the 4 new tables and their indexes (the other migration tests pass).
- [X] T017 [P] Create `pkg/services/supportbundles/supportbundlesimpl/access.go` with `hasInstanceAccess(requester, action)` (action held AND (`server_admin_only=false` OR Grafana admin)) and `canAccessBundle(requester, bundle, action)` (`data-model.md` `Bundle.Scope`, `Bundle.OrgID`), plus a shared `errBundleNotFound` that every refusal returns (FR-003)
- [X] T018 [P] Update `pkg/services/supportbundles/supportbundlesimpl/models.go`: add `ActionShare = "support.bundles:share"`, `support.publishers:read|write`, add share to `fixed:support.bundles:writer`, add `fixed:support.publishers:writer`, and grant reader/writer/publishers roles to basic role `Admin` and `Grafana Admin` when the toggle is on and `org_bundles_enabled=true`, falling back to today's `FixedRoleRegistrations(serverAdminOnly)` otherwise (FR-041–FR-044, research.md R3)
- [X] T019 [P] Create `pkg/services/supportbundles/supportbundlesimpl/metrics.go` registering `grafana_support_bundle_build_duration_seconds` (histogram, label `scope`, buckets from research.md R14) and `grafana_support_bundle_share_downloads_total` with `promauto.With(reg)` on an injected `prometheus.Registerer` (no package globals; follow `contribute/backend/instrumentation.md`)
- [X] T020 [P] Create `pkg/services/supportbundles/supportbundlesimpl/usage_stats.go` with best-effort kv counters in the `supportbundlestats` namespace and a `RegisterMetricsFunc` reporting the `stats.support_bundles.*` keys from research.md R14 (keep `stats.bundles.count`)
- [X] T021 [P] Create `pkg/services/supportbundles/supportbundlesimpl/audit.go` with one helper that writes the `Support bundle audit` info line on logger `supportbundle.audit` with the keys from contracts/support-bundles-api.md (Audit lines), with no parameter that could carry a share token
- [X] T022 Update `pkg/services/supportbundles/supportbundlesimpl/service.go`: read and clamp the new `[support_bundles]` settings only when `supportCenter` is on (contracts/configuration.md ranges), add the `prometheus.Registerer`, `orgdelete.Registrar`, `serverlock.ServerLockService`, `secrets.Service` and `org.Service` dependencies to `ProvideService`, keep every new code path inert with the toggle off (FR-047), then run `make gen-go` to regenerate `pkg/server/wire_gen.go`
- [X] T023 Update `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`: put a `Collection` in the context passed to `data-model.md` `Collector.Fn`, keep skipping collectors whose `Collector.EnabledFn` returns false (`data-model.md`), refuse a collector whose scope does not match the bundle (FR-004), add `Files` support, run every file through `redact` before archiving (FR-018), write `failed-collectors.json` and set `data-model.md` `Bundle.FailedCollectors` when a collector errors, set `Bundle.Collectors`, `Bundle.Size`, `Bundle.Encrypted`, `Bundle.Replica` on completion (`data-model.md`), and observe the build-duration metric by scope
- [X] T024 Fix `Service.Run` in `pkg/services/supportbundles/supportbundlesimpl/service.go` to loop on a 1h ticker under `serverlock`, deleting bundles where `now >= expiresAt` and bundles whose org no longer exists (research.md R2, R12); share-aware retention is added in US4
- [X] T025 [P] Create the RTK Query API `public/app/features/support-bundles/api.ts` (`createApi` over `getBackendSrv`) with the base endpoints list, create, delete, collectors and info, all taking a `scope` argument, with tag invalidation on create/delete

**Checkpoint**: Foundation ready. With the toggle off, behaviour is unchanged; user story work can begin.

---

## Phase 3: User Story 1 - Org admin creates and downloads a support bundle for their org (Priority: P1) 🎯 MVP

**Goal**: An org admin who is not a server admin can create, list, download and delete bundles for their current org
from **Administration → Support**. The bundles always include an org-safe Basic information file and an org-filtered
server log excerpt. Other orgs cannot reach them.

**Independent Test**: As an org admin (not server admin) of org A, create a bundle with default collectors, wait for
`complete`, download it; confirm it holds only org A data plus the always-included files; confirm an org B admin gets
the same 404 (or 302 for the legacy download) as for a random UID (quickstart.md §1).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T026 [P] [US1] Write the SC-005 authorization matrix test {org admin A, org admin B, server admin, editor} × {org-A bundle, org-B bundle, instance bundle} × {list, info, download, delete}, asserting that refused, missing and not-complete responses are byte-identical (404 JSON, or 302 for the legacy `GET /:uid`), in `pkg/services/supportbundles/supportbundlesimpl/access_test.go` (US4 and US5 extend it with share, revoke and files)
- [X] T027 [P] [US1] Write API tests in `pkg/services/supportbundles/supportbundlesimpl/api_test.go`: scope defaults for list and create (contracts/support-bundles-api.md Common rules), old request shape `{collectors}` from an org admin returns `scope: org` and `orgId` (US1-6), `support-bundles.collector-scope` and `support-bundles.collector-unknown` errors, `collectors?scope=org` returns only org collectors plus `basic` and `server-log`, list newest first without `tarBytes`, DELETE of a pending bundle returns 409
- [X] T028 [P] [US1] Write ring buffer tests (capacity, resize keeps newest, values copied as strings, honours level filters, concurrency) in `pkg/infra/log/ringbuffer_test.go`
- [X] T029 [P] [US1] Write server log collector tests (instance gets all lines; org gets only `orgId`/`org_id` == bundle org; header line counts and replica; redacted keys; `gsb_` tokens and `supportShareToken` keys removed) in `pkg/services/supportbundles/supportbundlesimpl/server_log_collector_test.go`
- [X] T030 [P] [US1] Write collector tests (org `basic.json` contains only the fields listed in contracts/bundle-files.md; instance `basic.json` unchanged plus `replica`; `plugins.json` lists only the bundle org's plugin settings) in `pkg/services/supportbundles/supportbundlesimpl/collectors_test.go`
- [X] T031 [P] [US1] Write React Testing Library tests for `BundleList` (newest first, state, creator, size, expiry, collectors, scope; download and delete actions) and `CreateBundleForm` (only org collectors offered, defaults preselected, always-included note, submit sends `{collectors}` with `scope=org`) in `public/app/features/support-bundles/bundles/BundleList.test.tsx` and `public/app/features/support-bundles/bundles/CreateBundleForm.test.tsx`

### Implementation for User Story 1

- [X] T032 [P] [US1] Create `pkg/infra/log/ringbuffer.go` with `EnableRecentLinesBuffer(capacity)`, `RecentLines()` and `Record`/`KeyVal` per contracts/go-interfaces.md (mutex-guarded fixed ring, values formatted to strings at capture)
- [X] T033 [US1] Register the ring buffer as an extra sink in `pkg/infra/log/log.go` with the same level filters as the root logger, so it holds lines logged at the current level; it does nothing until `EnableRecentLinesBuffer` is called
- [X] T034 [US1] Create the `server-log` collector in `pkg/services/supportbundles/supportbundlesimpl/server_log_collector.go` (Scope instance, OrgSafe, always included, preselected — `data-model.md` `Collector.Scope`, `Collector.OrgSafe`, `Collector.IncludedByDefault`, `Collector.Default`) writing `server.log` in logfmt with the header from contracts/bundle-files.md, org filtering per FR-016, and `redact.RedactKeyVals` plus share-token stripping (FR-017)
- [X] T035 [US1] In `pkg/services/supportbundles/supportbundlesimpl/service.go`, call `log.EnableRecentLinesBuffer(server_log_lines)` and register `server-log` only when `supportCenter` is on
- [X] T036 [US1] Update `pkg/services/supportbundles/supportbundlesimpl/collectors.go` and `db_collector.go`: set `Scope`/`OrgSafe` on `basic` (instance, OrgSafe), `settings` and `db` (instance), `plugins` (org) per `data-model.md` `Collector.Scope` and the §2 classification table; add the org-safe `basic` branch and `replica` field, and filter plugin settings by `CollectionFromContext(ctx).OrgID` in org bundles
- [X] T037 [P] [US1] Set `Scope` org on `folder-stats` and query folders with the bundle org and an org-scoped service identity in org bundles, in `pkg/services/folder/folderimpl/folder.go`
- [X] T038 [P] [US1] Set explicit `Scope: supportbundles.CollectorScopeInstance` on the `usage-stats`, `auth-ldap`, `oauth-<provider>` and `users` collectors in `pkg/infra/usagestats/service/service.go`, `pkg/services/ldap/api/service.go`, `pkg/login/social/socialimpl/support_bundle.go` and `pkg/services/user/userimpl/legacy_user.go` (output unchanged, FR-009)
- [X] T039 [US1] Change bundle creation and listing in `pkg/services/supportbundles/supportbundlesimpl/service.go` to take the requester and scope: record `data-model.md` `Bundle.UID`, `Bundle.Creator`, `Bundle.CreatedAt`, `Bundle.ExpiresAt` (unchanged), `Bundle.Scope`, `Bundle.OrgID` (from `requester.GetOrgID()` for org scope, 0 for instance), `Bundle.CreatorID`, `Bundle.Collectors` (requested plus always-included, registry order); list filtered by scope/org, newest first; increment the per-scope and per-collector usage counters
- [X] T040 [US1] Update `pkg/services/supportbundles/supportbundlesimpl/api.go` list, create and collectors handlers: `?scope=` parsing and defaults, 403 for `scope=instance` without instance access, create validation (`support-bundles.collector-unknown` only with the toggle on, `support-bundles.collector-scope`), a `BundleDTO` mapper that never includes tar bytes, and the `created` audit line
- [X] T041 [US1] Apply `canAccessBundle` to the existing `GET /:uid` download (keep the 302 to `/support-bundles` for missing, unreachable and not complete) and `DELETE /:uid` (404 when unreachable, 409 when pending), add `GET /:uid/info`, and write the `downloaded` and `deleted` audit lines, in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T042 [US1] Register the page routes `/admin/support` and `/admin/support/*` (needs read or create in the current org; toggle and `org_bundles_enabled` on) next to the existing page routes in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T043 [P] [US1] Add **Administration → Support** (General section, `ActionRead|ActionCreate` in the current org, only with the toggle and `org_bundles_enabled` on) in `pkg/services/navtree/navtreeimpl/admin.go`, with a test in `pkg/services/navtree/navtreeimpl/navtree_test.go`
- [X] T044 [P] [US1] Create `public/app/features/support-bundles/bundles/BundleList.tsx` (`InteractiveTable`: state, creator, size, expiry, collectors, scope, share-status count placeholder; download and delete actions; polls while any bundle is pending) using `api.ts`, `t()`/`<Trans>` and the e2e selectors
- [X] T045 [P] [US1] Create `public/app/features/support-bundles/bundles/CreateBundleForm.tsx` (collector picker from `collectors?scope=`, defaults preselected, always-included collectors shown as fixed with the "always included" note, submit through `api.ts`)
- [X] T046 [US1] Create `public/app/features/support-bundles/SupportCenterPage.tsx` with a `scope` prop and tabs (Bundles now; Recipes and Trusted publishers are added in US6/US7), rendering `BundleList` and a New bundle action that opens `CreateBundleForm`
- [X] T047 [US1] Add the routes `/admin/support` and `/admin/support/new` (scope `org`, only when `config.featureToggles.supportCenter`) to `public/app/routes/routes.tsx`, leaving the existing `/support-bundles` routes for the toggle-off path

**Checkpoint**: US1 works on its own: org admins create, list, download and delete org bundles; cross-org access is
refused identically (SC-005 for list/info/download/delete).

---

## Phase 4: User Story 2 - Connectivity check from the Grafana server (Priority: P1)

**Goal**: The preselected `connectivity` collector runs each data source's health check from the server, records
redacted HAR request logs per data source, checks up to 10 additional endpoints under the SSRF policy, and writes a
pass/fail summary. Viewers can copy any request as cURL.

**Independent Test**: In org A with one working and one unreachable data source, create a bundle with `connectivity`
and two endpoints; check `connectivity/datasources/<uid>.har`, `connectivity/endpoints.har` and
`connectivity/summary.json` (quickstart.md §2). Run `TestConnectivityRedactionCorpus`.

### Tests for User Story 2 ⚠️

- [X] T048 [P] [US2] Write destination policy tests in `pkg/services/supportbundles/connectivity/policy_test.go`: static validation error codes (`endpoint-limit`, `endpoint-invalid-url`, `endpoint-scheme`, `endpoint-userinfo`, `endpoint-forbidden-address`) with index/value details; dial-time blocking of loopback, link-local, `169.254.169.254`, `fd00:ec2::254`, unspecified, multicast and IPv4-mapped forms; private ranges allowed for instance, blocked for org unless the requested host matches the allow list (host, `*.suffix`, CIDR); a custom resolver that changes its answer between validation and dial; a redirect to a metadata address is blocked
- [X] T049 [P] [US2] Write recorder tests in `pkg/services/supportbundles/connectivity/recorder_test.go`: 64 KiB body cap with `_truncated`, binary/compressed bodies stored as size and MIME type with `_binary`, redaction applied before storage with `_redacted` names, TLS chain in `_tls`, one entry per redirect hop with `_redirectHop`, `_blocked` and `_error` entries, httptrace timings
- [X] T050 [P] [US2] Write middleware tests in `pkg/infra/httpclient/httpclientprovider/support_recorder_middleware_test.go`: pass-through without a recorder in the context, records the request after basic auth/custom headers are applied, and the caller still reads the full response body
- [X] T051 [P] [US2] Write collector tests in `pkg/services/supportbundles/connectivity/collector_test.go`: `TestConnectivityRedactionCorpus` (fake core data source `httptest` servers using basic auth, bearer token, API key header, cookie and SigV4; assert no secret substring appears anywhere in the produced archive) for SC-007; one HAR per data source named by UID; only selected data sources checked; external plugin → `capture: unavailable (external plugin)` with probe columns; no backend/health check → `not_checkable`; endpoint 15 s timeout and data source 15 s cap with concurrency 5 under `testing/synctest`; a failing data source is a recorded result, not a collector failure
- [X] T052 [P] [US2] Write Jest tests for `harToCurl` (placeholders `<REDACTED:name>`, single-quote escaping, hop-by-hop headers dropped, `--data-raw`, blocked entries still offered) in `public/app/features/support-bundles/viewer/harToCurl.test.ts`, and for `endpointValidation` (same rules and messages as the server) in `public/app/features/support-bundles/bundles/endpointValidation.test.ts`
- [X] T053 [P] [US2] Write RTL tests for `HarViewer`/`HarEntryDetail` (request list, detail pane with headers, timing, certificate chain; a `<script>alert(1)</script>` body is rendered as literal text; Copy as cURL button) and `ConnectivitySummaryTable` (all columns from `data-model.md` §8, failed/blocked/timeout rows) in `public/app/features/support-bundles/viewer/HarViewer.test.tsx` and `public/app/features/support-bundles/viewer/ConnectivitySummaryTable.test.tsx`

### Implementation for User Story 2

- [X] T054 [P] [US2] Create HAR 1.2 types with the custom fields from contracts/bundle-files.md (`_datasourceUid`, `_redirectHop`, `_truncated`, `_binary`, `_redacted`, `_tls`, `_blocked`, `_error`) and a `log.creator` builder in `pkg/services/supportbundles/connectivity/har.go`
- [X] T055 [US2] Create the exchange recorder in `pkg/services/supportbundles/connectivity/recorder.go`: `WithRecorder(ctx, rec)`, `RecorderFromContext(ctx)`, capture via `httptrace`, body tee through `io.LimitReader(64KiB+1)` that re-wraps the body for the caller, redaction through the `redact` package before an entry is stored (research.md R5, R9)
- [X] T056 [US2] Create `SupportRecorderMiddleware()` in `pkg/infra/httpclient/httpclientprovider/support_recorder_middleware.go` and append it **last** in `NewForConfig` in `pkg/infra/httpclient/httpclientprovider/http_client_provider.go` (one context lookup when inactive)
- [X] T057 [P] [US2] Create `pkg/services/supportbundles/connectivity/policy.go`: `DestinationPolicy{AllowPrivate, AllowList}`, `ValidateEndpoints(urls, max, scope)` enforcing `data-model.md` `ConnectivityRequest.endpoints` (duplicates removed) with the error codes from contracts/support-bundles-api.md, a `net.Dialer.Control` that checks every resolved IP, and the proxy rule from research.md R6 (pre-resolve the target, exempt the configured proxy); also call `validations.DataSourceRequestURLValidator`
- [X] T058 [P] [US2] Create the DNS/TCP/TLS network probe (no HTTP request, no credentials) used for external plugins in `pkg/services/supportbundles/connectivity/probe.go`, also subject to the destination policy
- [X] T059 [US2] Create the `connectivity` collector in `pkg/services/supportbundles/connectivity/collector.go` (Scope org, preselected — `data-model.md` `Collector.Scope`, `Collector.Default`): resolve data sources per `data-model.md` `ConnectivityRequest.datasourceUids` (instance scope: every org, labelled with org ID), run `CheckHealth` through `plugincontext.Provider.GetWithDataSource` with an org service identity in a worker pool of 5 with a 15 s timeout each, run endpoints through an `sdkhttpclient` client with instance proxy settings, 10-redirect limit, 15 s timeout and the policy dialer, and emit `connectivity/datasources/<uid>.har`, `connectivity/endpoints.har` and `connectivity/summary.json` as `SupportItem.Files`, with each result following `data-model.md` `ConnectivityResult.kind`, `ConnectivityResult.uid`, `ConnectivityResult.name`, `ConnectivityResult.type`, `ConnectivityResult.orgId`, `ConnectivityResult.url` (redacted), `ConnectivityResult.resolvedIp`, `ConnectivityResult.latencyMs`, `ConnectivityResult.healthStatus`, `ConnectivityResult.healthMessage`, `ConnectivityResult.result`, `ConnectivityResult.statusCode`, `ConnectivityResult.dns`, `ConnectivityResult.tlsExpiry`, `ConnectivityResult.capture`, `ConnectivityResult.harFile`, `ConnectivityResult.reason`
- [X] T060 [US2] Register the `connectivity` collector only when `supportCenter` is on, adding `pluginClient`, `plugincontext.Provider` and `datasources.DataSourceService` to `ProvideService` in `pkg/services/supportbundles/supportbundlesimpl/service.go`, then run `make gen-go` to regenerate `pkg/server/wire_gen.go`
- [X] T061 [US2] In `pkg/services/supportbundles/supportbundlesimpl/api.go`, validate the optional `connectivity` section on create (`ValidateEndpoints` with the bundle scope's policy, `support-bundles.datasource-unknown` for UIDs outside the bundle org, ignored unless `connectivity` is selected) and store it in `data-model.md` `Bundle.Connectivity`; add `GET /api/support-bundles/datasources` (`uid`, `name`, `type`, `checkable`, `reason`)
- [X] T062 [P] [US2] Create `public/app/features/support-bundles/bundles/endpointValidation.ts` mirroring the static server rules and `public/app/features/support-bundles/bundles/EndpointListField.tsx` (add/remove rows, up to the max, inline error naming the broken rule, highlights rows from server `details.index`)
- [X] T063 [US2] Add the data source picker (from a new `datasources` endpoint in `public/app/features/support-bundles/api.ts`) and `EndpointListField`, shown when `connectivity` is selected, to `public/app/features/support-bundles/bundles/CreateBundleForm.tsx`
- [X] T064 [P] [US2] Create `public/app/features/support-bundles/viewer/harToCurl.ts` per contracts/bundle-files.md (Copy as cURL)
- [X] T065 [P] [US2] Create `public/app/features/support-bundles/viewer/HarViewer.tsx` (request list on `InteractiveTable`, `Splitter` layout) and `public/app/features/support-bundles/viewer/HarEntryDetail.tsx` (request/response headers, timings, `_tls` chain, body in `<pre>` as text nodes only, `ClipboardButton` with `harToCurl`)
- [X] T066 [P] [US2] Create `public/app/features/support-bundles/viewer/ConnectivitySummaryTable.tsx` rendering `connectivity/summary.json` (pass/fail, status, DNS, resolved IP, latency, TLS expiry, capture, reason)

**Checkpoint**: US2 works on its own: a bundle with `connectivity` contains redacted per-data-source and endpoint HAR
files and a summary; forbidden endpoints are refused at the form and blocked at dial time.

---

## Phase 5: User Story 3 - Server admin keeps creating instance-wide bundles (Priority: P1)

**Goal**: Server admins keep the existing workflow on the renamed **Server admin → Support** page with every collector.
Pre-existing bundles and download addresses keep working; `server_admin_only` still guards instance access.

**Independent Test**: As a server admin, create an instance bundle with the pre-upgrade request shape, download a
bundle created before the upgrade from its saved URL, confirm legacy bundles show as instance-wide, and confirm an org
admin gets 403 on `scope=instance` (quickstart.md §3).

### Tests for User Story 3 ⚠️

- [X] T067 [P] [US3] Add a pre-feature bundle JSON fixture (no `scope`, `orgId`, `collectors` fields) captured from the current version in `pkg/services/supportbundles/supportbundlesimpl/testdata/legacy_bundle.json`
- [X] T068 [US3] Write SC-008 regression tests in `pkg/services/supportbundles/supportbundlesimpl/api_test.go`: as a server admin, replay `POST {collectors}`, `GET /`, `GET /:uid` and `DELETE /:uid` and get today's status codes and payload shape; the legacy fixture decodes as `scope: instance`, `orgId: 0` and downloads at `GET /:uid`; server admin list contains every org's bundles and instance bundles; `collectors?scope=instance` returns all collectors; with `server_admin_only=true`, an org admin gets 403 on `scope=instance` and on the `/admin/server/support` page route

### Implementation for User Story 3

- [X] T069 [US3] Register the page routes `/admin/server/support` and `/admin/server/support/*` (instance access via `hasInstanceAccess`) in `pkg/services/supportbundles/supportbundlesimpl/api.go`; with the toggle on, keep `/support-bundles` and `/support-bundles/create` serving the index so the frontend can redirect
- [X] T070 [US3] Make instance-scope list return every bundle (all orgs plus instance) and instance-scope collectors return all collectors in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T071 [P] [US3] Add **Server admin → Support** (instance access) in `pkg/services/navtree/navtreeimpl/admin.go` and point the Help menu "Support bundles" link at whichever page the user can reach in `pkg/services/navtree/navtreeimpl/navtree.go` (toggle on only), with cases in `pkg/services/navtree/navtreeimpl/navtree_test.go`
- [X] T072 [US3] Add `/admin/server/support` and `/admin/server/support/new` routes using `SupportCenterPage` with `scope="instance"`, and redirect `/support-bundles` and `/support-bundles/create` to the instance page for instance-capable users and the org page otherwise when `supportCenter` is on, in `public/app/routes/routes.tsx`
- [X] T073 [US3] Show an Org column for org bundles in instance scope in `public/app/features/support-bundles/bundles/BundleList.tsx`, and offer all collectors in `CreateBundleForm.tsx` for instance scope, with RTL cases added to `BundleList.test.tsx` and `CreateBundleForm.test.tsx` in `public/app/features/support-bundles/bundles/`

**Checkpoint**: US1–US3 (all P1) work; existing scripts and links keep working (SC-008).

---

## Phase 6: User Story 5 - Preview bundle contents before sharing (Priority: P2)

> Placed before US4 because the share page reuses this viewer (see Decisions).

**Goal**: Users with read access can open every file of an unencrypted, complete bundle in the browser: JSON and logs
as text, HAR as a request list with a detail pane, the connectivity summary as a table. Encrypted bundles show a
download-only message.

**Independent Test**: Open the viewer on a completed bundle as a reader, check each file kind renders as described;
confirm a user from another org gets 404 on `/files` (quickstart.md §5).

### Tests for User Story 5 ⚠️

- [X] T074 [P] [US5] Write archive tests (lists entries without the `/bundle/` prefix with `kind` per contracts/support-bundles-api.md `FileListDTO`; exact-match lookup; `..`, leading `/`, `\`, NUL rejected; works on `.tar.gz`; refuses encrypted archives) in `pkg/services/supportbundles/supportbundlesimpl/archive_test.go`
- [X] T075 [P] [US5] Add file-route cases to `pkg/services/supportbundles/supportbundlesimpl/api_test.go` (headers `nosniff`, sandbox CSP, `Content-Disposition: attachment`, `Cache-Control: no-store, private`, content types; 404 when encrypted or not complete; 400 `support-bundles.file-path-invalid`) and add `files` to the SC-005 matrix in `pkg/services/supportbundles/supportbundlesimpl/access_test.go`
- [X] T076 [P] [US5] Write RTL tests for `BundleViewer` (file list; JSON/log as read-only text; `.har` → `HarViewer`; `connectivity/summary.json` → `ConnectivitySummaryTable`; encrypted bundle shows "encrypted bundles can only be downloaded"; no `dangerouslySetInnerHTML`) in `public/app/features/support-bundles/viewer/BundleViewer.test.tsx`

### Implementation for User Story 5

- [X] T077 [P] [US5] Create `pkg/services/supportbundles/supportbundlesimpl/archive.go`: list tar.gz entries and read one entry by exact name, with path validation per contracts/bundle-files.md (Serving individual files) and research.md R13; refuse when `data-model.md` `Bundle.Encrypted` is true or `Bundle.State` is not complete
- [X] T078 [US5] Add `GET /:uid/files` and `GET /:uid/files/*` (action read, `canAccessBundle`, toggle on) with the response headers from contracts/bundle-files.md in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T079 [US5] Add `files` and `fileContent` endpoints to `public/app/features/support-bundles/api.ts`
- [X] T080 [US5] Create `public/app/features/support-bundles/viewer/BundleViewer.tsx` taking a data-source adapter prop (`listFiles`, `getFile`, `download`) so the authenticated page and the share page can both use it; render text/JSON with read-only `CodeEditor` or `<pre>`, dispatch `.har` to `HarViewer` and `connectivity/summary.json` to `ConnectivitySummaryTable`, show the encrypted-bundle message
- [X] T081 [US5] Add a **View** action for complete bundles in `public/app/features/support-bundles/bundles/BundleList.tsx` and the routes `/admin/support/bundles/:uid` and `/admin/server/support/bundles/:uid` rendering `BundleViewer` with the authenticated adapter in `public/app/routes/routes.tsx`

**Checkpoint**: US5 works on its own: the in-app viewer renders every file kind safely, including US2's HAR and summary.

---

## Phase 7: User Story 4 - Share a bundle with a support engineer who has no Grafana account (Priority: P2)

**Goal**: Users with share permission create up to 3 fixed-expiry share links per complete bundle. Anyone with an
active link sees the file list, the viewer and the download, and nothing else. Links stop on revoke, expiry, bundle
deletion or when sharing is disabled.

**Independent Test**: Create a link, open it in a private window (no session), read a file, download the archive;
revoke and confirm "This link is no longer available" (quickstart.md §4).

### Tests for User Story 4 ⚠️

- [X] T082 [P] [US4] Write `TestIntegrationSupportShareStore` in `pkg/services/supportbundles/supportbundlesimpl/share_store_integration_test.go`: insert/lookup by token hash, unique `token_hash`, the 3-active limit enforced inside one transaction (concurrent inserts), revoke-all for a bundle, download counter update without touching `expires_at`, org deletion renderer removes rows, 30-day purge
- [X] T083 [P] [US4] Write share service tests with `testing/synctest` in `pkg/services/supportbundles/supportbundlesimpl/service_share_test.go`: `TestShareLinkFixedExpiry` (download on day 6 does not extend; refused on day 7), not-complete → `share-not-complete`, 4th link → `share-limit`, `share_links_enabled=false` → `share-disabled` on create and unavailable on lookup, bundle delete revokes all links, retention keeps an expired bundle while it has an active link and removes it after the last link ends
- [X] T084 [P] [US4] Write anonymous API tests in `pkg/services/supportbundles/supportbundlesimpl/api_share_test.go`: token accepted only from `X-Grafana-Support-Share-Token`; identical 404 `support-share.unavailable` for missing header, unknown, revoked, expired, deleted, not complete, disabled and toggle off; 429 `support-share.rate-limited` after burst with no lookup; all required headers present (`Referrer-Policy`, `Cache-Control`, `nosniff`, `X-Robots-Tag`, sandbox CSP on files); encrypted bundle → no `files`, file routes 404, download works; download increments the counter and metric and writes an audit line containing the share UID and label but not the token; no session is created
- [X] T085 [P] [US4] Add `share` and `revoke` to the SC-005 matrix in `pkg/services/supportbundles/supportbundlesimpl/access_test.go`
- [X] T086 [P] [US4] Write RTL tests for `ShareLinksPanel` (label, created, expiry, download count, last download, status, Revoke), `ShareCreatedModal` (URL shown once, copy button, warning), the Share action rules (hidden for pending/failed bundles, without share permission, or when `supportBundlesShareLinksEnabled` is false) and `SupportSharePage` (reads the token from `location.hash`, sends the header, file list + viewer, encrypted → download only, unavailable page) in `public/app/features/support-bundles/share/ShareLinksPanel.test.tsx`, `public/app/features/support-bundles/share/ShareCreatedModal.test.tsx` and `public/app/features/support-bundles/share/SupportSharePage.test.tsx`

### Implementation for User Story 4

- [X] T087 [P] [US4] Create `pkg/services/supportbundles/supportbundlesimpl/share_store.go` for `support_bundle_share` following `data-model.md` `ShareLink.id`, `ShareLink.uid`, `ShareLink.bundle_uid`, `ShareLink.org_id`, `ShareLink.token_hash`, `ShareLink.label`, `ShareLink.created_by`, `ShareLink.created_at`, `ShareLink.expires_at` (never updated), `ShareLink.revoked_at`, `ShareLink.download_count`, `ShareLink.last_download_at`: create with the active-count check in the same transaction (FR-023), lookup by hash, list by bundle (last 30 days), revoke one, revoke all for a bundle, record download, purge rows older than 30 days, and the `orgdelete.Renderer` for `org_id`
- [X] T088 [US4] Create `pkg/services/supportbundles/supportbundlesimpl/service_share.go`: token generation (32 bytes `crypto/rand`, base64url, `gsb_` prefix) storing only the hex SHA-256, URL `<root_url>/support-share#<token>`, label trimming within `data-model.md` `ShareLink.label`, expiry `created_at + share_link_lifetime`, the active-link rule from data-model.md §3, `ResolveShare(token)` performing every check from research.md R10 with one indistinguishable error, `shareStatus` and `retainUntil` for DTOs, and audit lines `shared`/`share_revoked` plus usage counters
- [X] T089 [US4] In `pkg/services/supportbundles/supportbundlesimpl/service.go`: register the share-table `orgdelete` renderer, make bundle delete revoke all share rows before removing the kv row (data-model.md §1), and make the `Run` retention loop share-aware (FR-026) and purge old share rows
- [X] T090 [US4] Add the authenticated share routes `POST /:uid/shares` (action share), `GET /:uid/shares` (read), `DELETE /:uid/shares/:shareUid` (share), all behind `canAccessBundle`, plus `shareStatus` (count in list, links in `/info`) and `retainUntil` in `BundleDTO`, in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T091 [US4] Create `pkg/services/supportbundles/supportbundlesimpl/api_share.go`: anonymous `GET /api/support-share`, `/api/support-share/files/*`, `/api/support-share/download` and the page route `GET /support-share` (`httpServer.Index`, no `reqSignedIn`), registered only when the toggle is on; a per-IP LRU of `rate.Limiter` (10/min, burst 20, charged on failed lookups only); the headers from contracts/share-links-api.md; reuse `archive.go` for files; download increments the counter and metric and writes the `downloaded` audit line with `actor="share link"`
- [X] T092 [US4] Add share endpoints (create, list, revoke) and anonymous share endpoints that attach `X-Grafana-Support-Share-Token` to `public/app/features/support-bundles/api.ts`
- [X] T093 [P] [US4] Create `public/app/features/support-bundles/share/ShareCreatedModal.tsx` (label input, URL shown once, `ClipboardButton`, warning that anyone with the link can read the bundle until it expires) and `public/app/features/support-bundles/share/ShareLinksPanel.tsx` (expandable per-row list with Revoke; refusal message for `share-limit`)
- [X] T094 [US4] Add the **Share** action and expandable share status to `public/app/features/support-bundles/bundles/BundleList.tsx`, shown only for complete bundles, with share permission (`contextSrv.hasPermission('support.bundles:share')`) and `config.supportBundlesShareLinksEnabled`
- [X] T095 [US4] Create `public/app/features/support-bundles/share/SupportSharePage.tsx`: reads the token from `location.hash`, uses `BundleViewer` with a share adapter, downloads via `fetch` plus blob save, shows download only for encrypted bundles and a "This link is no longer available" page on 404/429
- [X] T096 [US4] Add the anonymous, chromeless `/support-share` route (no nav, no sign-in) in `public/app/routes/routes.tsx`

**Checkpoint**: US4 works on its own on top of US1/US5: links are created, used anonymously, limited, revoked and expire
on time (SC-006).

---

## Phase 8: User Story 6 - Apply a signed diagnostic recipe from support (Priority: P2)

**Goal**: Admins paste a signed recipe, see verified plain-language steps, confirm and apply. Log levels change at
runtime on every replica and revert on expiry, Stop now or restart; a follow-up bundle (and share link) is created
automatically.

**Independent Test**: Sign a recipe with a trusted test key (`recipesign`), apply it, confirm debug output appears with
no restart, confirm the revert after the duration or Stop now, and confirm the follow-up bundle is in the same org and
scope (quickstart.md §6 steps 1–8).

### Tests for User Story 6 ⚠️

- [X] T097 [P] [US6] Write override tests in `pkg/infra/log/overrides_test.go`: precedence override > `[log] filters` > mode level, empty map restores the configured state exactly, loggers created after `SetLevelOverrides` pick up the override, invalid level rejected, concurrent use, and the ring buffer follows overrides
- [X] T098 [P] [US6] Create the signing test vector `pkg/services/supportbundles/recipes/testdata/vector1.json` (key pair, recipe, canonical bytes, signature) and write document tests in `pkg/services/supportbundles/recipes/document_test.go`: vector round-trip, JCS canonicalisation, strict decoding (unknown fields, floats, duplicate keys, depth > 4, > 64 KiB → `recipe_malformed`), every error code from contracts/recipe-document.md including step index details, `profile` → `recipe_step_unknown_type`, signature checked before step validation, a one-character change → `recipe_signature_invalid`, plain-language summaries mention server-wide log changes and share links
- [X] T099 [P] [US6] Write `TestIntegrationSupportRecipeStore` in `pkg/services/supportbundles/recipes/store_integration_test.go`: unique `active_key` conflict on a duplicate apply and `NULL` allowed many times, effective override map (latest `created_at` per logger among non-expired rows), due-run query by `next_action_at`, org deletion renderers remove runs and overrides
- [X] T100 [P] [US6] Write runner tests with `testing/synctest` in `pkg/services/supportbundles/recipes/runner_test.go`: overrides applied locally at once and reverted at `expires_at` by the local timer; Stop now deletes overrides and cancels the bundle step; two recipes on one logger fall back to the next active one; bundle step runs once under `serverlock` at `waitMinutes`, creates the bundle in the applied org/scope with collectors ∪ collector steps ∪ always-included and recipe endpoints, and links it via `recipeRunUid`; permission lost or toggle off → step `failed` with reason and no bundle; share step creates a link and stores the encrypted URL returned once to the applier; restart rule and `TestOverrideReconcileHA` (two reconcilers sharing one SQLite DB: scale-out replica adopts refreshed overrides, single restarted node stops the run with `server restarted`); run state transitions per data-model.md §6
- [X] T101 [P] [US6] Add recipe API cases to `pkg/services/supportbundles/supportbundlesimpl/api_test.go`: `recipe_confirmation_required`, `recipe_share_forbidden` without share permission, `409 recipe_already_active` with `runUid`, runs listed per scope only, a run outside the scope → 404, stop of an ended run → `409 recipe_run_not_active`, org-page recipe with an instance collector → `recipe_collector_instance_scope`, `recipe_applied`/`recipe_stopped` audit lines and per-publisher-type usage counter
- [X] T102 [P] [US6] Write RTL tests for `RecipeVerifyPanel` (paste and upload, verified badge with publisher name and type, plain-language steps, specific refusal reason), `RecipeConfirmModal` (lists every step, server-wide log level warning, share link notice, sends `confirm: true`) and `RecipeStatusCard` (countdown per log level step, bundle step state, bundle and share link, Stop now, already-running case) in `public/app/features/support-bundles/recipes/RecipeVerifyPanel.test.tsx`, `public/app/features/support-bundles/recipes/RecipeConfirmModal.test.tsx` and `public/app/features/support-bundles/recipes/RecipeStatusCard.test.tsx`

### Implementation for User Story 6

- [X] T103 [P] [US6] Create `pkg/infra/log/overrides.go` with `SetLevelOverrides(map[string]string) error` and `LevelOverrides()` per contracts/go-interfaces.md
- [X] T104 [US6] Apply override precedence in `initialize()` and `New()` and rebuild the composite filters of `loggersByName` (and the ring buffer sink) on change in `pkg/infra/log/log.go`
- [X] T105 [P] [US6] Create `pkg/services/supportbundles/recipes/document.go`: envelope type, strict decoding, JCS canonicalisation (`UseNumber`, sorted keys, `SetEscapeHTML(false)`), Ed25519 verification, step validation and plain-language step summaries, enforcing `data-model.md` `Recipe.id`, `Recipe.title`, `Recipe.keyId`, `Recipe.expiresAt`, `Recipe.steps`, `RecipeStep.logLevel` (logger, level, durationMinutes; publisher type builtin/instance only), `RecipeStep.endpoint` (via `connectivity.ValidateEndpoints` with the applying scope's policy), `RecipeStep.collector` (org-scoped on the org page), `RecipeStep.bundle` (waitMinutes, collectors, shareLabel; at most one), with the error codes from contracts/recipe-document.md
- [X] T106 [P] [US6] Create `pkg/services/supportbundles/recipes/publishers.go`: public key parsing (PEM PKIX Ed25519 or base64 raw 32 bytes), `KeyID` (`data-model.md` `InstancePublisher.keyId`), parsing of `recipe_publishers` into instance publishers (`data-model.md` `InstancePublisher.displayName`, `InstancePublisher.type`, `InstancePublisher.publicKey`; invalid, empty-name or built-in-colliding entries logged at error and skipped), and a resolver ordered built-in → instance → current org that takes an `OrgPublisherLookup` interface (a no-op lookup until US7)
- [X] T107 [P] [US6] Create `pkg/services/supportbundles/recipes/builtin.go` with the Grafana Labs Support public key constant (placeholder until Support provides the real key; tests inject keys)
- [X] T108 [P] [US6] Create the test/dev signing helper `pkg/services/supportbundles/recipes/recipesign/main.go` (`-gen-key`, `-key`, `-in`) used by tests and quickstart.md §6
- [X] T109 [US6] Create `pkg/services/supportbundles/recipes/store.go` for runs and overrides following `data-model.md` `RecipeRun.id`, `RecipeRun.uid`, `RecipeRun.scope`, `RecipeRun.org_id`, `RecipeRun.recipe_id`, `RecipeRun.recipe_title`, `RecipeRun.recipe_json`, `RecipeRun.publisher_key_id`, `RecipeRun.publisher_name`, `RecipeRun.publisher_type`, `RecipeRun.applied_by`, `RecipeRun.applied_by_login`, `RecipeRun.applied_at`, `RecipeRun.updated_at`, `RecipeRun.state`, `RecipeRun.state_reason`, `RecipeRun.ended_at`, `RecipeRun.active_key`, `RecipeRun.steps_json` (`StepState`), `RecipeRun.next_action_at`, `RecipeRun.bundle_uid`, `RecipeRun.share_uid`, `RecipeRun.share_url_encrypted`, and `LogLevelOverride.id`, `LogLevelOverride.run_uid`, `LogLevelOverride.org_id`, `LogLevelOverride.logger`, `LogLevelOverride.level`, `LogLevelOverride.created_at`, `LogLevelOverride.expires_at`, `LogLevelOverride.refreshed_at`, `LogLevelOverride.refreshed_by`; map the `active_key` unique violation to an already-active error carrying the existing run UID; provide `orgdelete` renderers for both tables
- [X] T110 [US6] Create `pkg/services/supportbundles/recipes/runner.go`: `Apply` (re-verify at apply time, `confirm` required, share permission check, insert run with `active_key`, insert overrides, set `next_action_at`), `Stop`, and a reconcile loop every `recipe_poll_interval` that refreshes heartbeats, applies the effective override map through `log.SetLevelOverrides`, arms a local timer at the earliest expiry, applies the restart rule from research.md R8, runs due bundle steps inside `serverlock.LockExecuteAndRelease("support-recipe-run-<uid>")` after re-checking the toggle and the applier's permissions, encrypts the share URL with `secrets.Service`, and moves runs through the state machine in data-model.md §6
- [X] T111 [US6] Wire the recipe runner in `pkg/services/supportbundles/supportbundlesimpl/service.go` (toggle on only): start the reconcile loop from `Run`, register the run/override `orgdelete` renderers, expose an internal create-bundle entry point that sets `data-model.md` `Bundle.RecipeRunUID` and uses the applier's org and scope, and purge runs that ended more than 30 days ago in the retention loop
- [X] T112 [US6] Add the recipe routes from contracts/recipes-api.md (`POST /recipes/verify`, `POST /recipes/apply`, `GET /recipes/runs`, `GET /recipes/runs/:runUid`, `POST /recipes/runs/:runUid/stop`) with scope handling, `RecipeRunDTO` mapping (return `share.url` only to the applier and clear `share_url_encrypted` on first read), audit lines `recipe_applied`/`recipe_stopped`, and the per-publisher-type usage counter, in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T113 [US6] Add recipe endpoints (verify, apply, runs, run, stop) with run polling to `public/app/features/support-bundles/api.ts`
- [X] T114 [P] [US6] Create `public/app/features/support-bundles/recipes/RecipeVerifyPanel.tsx` (paste via `CodeEditor` or file upload, Verify, **Verified · <publisher>** badge with type, plain-language steps, refusal reason naming the step)
- [X] T115 [P] [US6] Create `public/app/features/support-bundles/recipes/RecipeConfirmModal.tsx` (lists every step, highlights server-wide log level changes and any share link, Apply sends `confirm: true`)
- [X] T116 [P] [US6] Create `public/app/features/support-bundles/recipes/RecipeStatusCard.tsx` (countdown per log level step, bundle step state, resulting bundle link and share URL when returned, Stop now)
- [X] T117 [US6] Create `public/app/features/support-bundles/recipes/RecipesTab.tsx` (verify → confirm → status cards for active and recent runs; on `recipe_already_active`, show the running run's card) and add the Recipes tab to `public/app/features/support-bundles/SupportCenterPage.tsx` for both scopes

**Checkpoint**: US6 works with the built-in or an instance publisher: verified recipes change log levels without a
restart on all replicas, revert reliably (SC-004) and produce the follow-up bundle.

---

## Phase 9: User Story 7 - Org admin trusts their own support team as a recipe publisher (Priority: P3)

**Goal**: Org admins manage org-level trusted publishers. Recipes signed by them verify only in that org and cannot
change log levels; org publishers can never claim a built-in or instance key ID.

**Independent Test**: As an org admin, add a public key named "Kestrel L2", verify a recipe signed by it in that org,
confirm the same recipe is refused in another org with `recipe_untrusted_key` (quickstart.md §6 steps 9–10).

### Tests for User Story 7 ⚠️

- [X] T118 [P] [US7] Write publisher tests in `pkg/services/supportbundles/recipes/publishers_test.go`: key ID is the first 16 lower-case hex chars of SHA-256 of the raw key; add-time errors `publisher_key_invalid`, `publisher_name_required`, `publisher_key_reserved` (built-in or instance key ID), `publisher_key_exists`; resolver finds org publishers only for the current org; a recipe from an org publisher with a log level step → `recipe_log_level_org_publisher`; deleting a publisher does not affect a running run
- [X] T119 [P] [US7] Add org publisher cases to `pkg/services/supportbundles/recipes/store_integration_test.go` (unique `(org_id, key_id)`, same key allowed in two orgs, org deletion removes rows) and publisher API cases to `pkg/services/supportbundles/supportbundlesimpl/api_test.go` (`GET ?scope=org` lists built-in, instance and current-org publishers; `GET ?scope=instance` read-only; POST status codes incl. 409 for `exists`; DELETE of built-in/instance → 404; another org's publisher invisible)
- [X] T120 [P] [US7] Write RTL tests for `PublishersTab` (key ID, display name, type, added by, added at; delete only for org rows) and `AddPublisherForm` (malformed key and empty name show specific messages; server error codes mapped to messages) in `public/app/features/support-bundles/publishers/PublishersTab.test.tsx` and `public/app/features/support-bundles/publishers/AddPublisherForm.test.tsx`

### Implementation for User Story 7

- [X] T121 [US7] Add org publisher persistence to `pkg/services/supportbundles/recipes/store.go` following `data-model.md` `OrgPublisher.id`, `OrgPublisher.org_id`, `OrgPublisher.key_id`, `OrgPublisher.display_name`, `OrgPublisher.public_key`, `OrgPublisher.created_by`, `OrgPublisher.created_at` (list, get by org and key ID, insert mapping the unique violation to `publisher_key_exists`, delete) and its `orgdelete` renderer
- [X] T122 [US7] In `pkg/services/supportbundles/recipes/publishers.go`, implement `AddOrgPublisher` validation (key parse, trimmed non-empty name, `publisher_key_reserved` against built-in and instance key IDs) and back the resolver's `OrgPublisherLookup` with the store for the current org only
- [X] T123 [US7] Wire the org publisher store and renderer in `pkg/services/supportbundles/supportbundlesimpl/service.go` and add the publisher routes from contracts/recipes-api.md (`GET /publishers?scope=`, `POST /publishers`, `DELETE /publishers/:keyId`, actions `support.publishers:read|write`, `PublisherDTO`) in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T124 [US7] Add publisher endpoints (list, add, delete) to `public/app/features/support-bundles/api.ts`
- [X] T125 [P] [US7] Create `public/app/features/support-bundles/publishers/AddPublisherForm.tsx` (display name and public key fields, client-side checks for empty name and key format, server error messages)
- [X] T126 [US7] Create `public/app/features/support-bundles/publishers/PublishersTab.tsx` (table of built-in, instance and org publishers; Add and Delete for org rows when the user holds `support.publishers:write`) and add the Trusted publishers tab (org scope; read-only list on instance scope) to `public/app/features/support-bundles/SupportCenterPage.tsx`

**Checkpoint**: All seven user stories work independently.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end coverage, toggle-off proof, i18n, docs, lint and validation

- [X] T127 [P] Write a toggle-off test (FR-047): no `connectivity` or `server-log` collector, new routes return 404, `/api/support-share` absent, role grants and list payload unchanged, unknown collector UIDs still ignored, in `pkg/services/supportbundles/supportbundlesimpl/service_test.go`
- [X] T128 [P] Write the Playwright E2E test (org admin creates a bundle with connectivity, opens the viewer, copies a request as cURL, shares it, opens the share link in a fresh unauthenticated browser context, downloads, revokes and sees "no longer available") in `e2e-playwright/various-suite/support-center.spec.ts`, following the `frontend-testing-strategy` skill
- [X] T129 [P] Add a test asserting that no audit line, server log excerpt line or request log ever contains a `gsb_` token across create, share, anonymous download and revoke in `pkg/services/supportbundles/supportbundlesimpl/api_share_test.go`
- [X] T130 Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`
- [X] T131 [P] Write the user docs page for org bundles, connectivity checks, share links and recipes in `docs/sources/troubleshooting/support-bundles/_index.md`, following `docs/AGENTS.md`
- [X] T132 [P] Document `support.bundles:share`, `support.publishers:read|write`, `fixed:support.publishers:writer` and the new org Admin grants in the RBAC reference under `docs/sources/administration/roles-and-permissions/access-control/` (the fixed roles and actions pages)
- [X] T133 [P] Document the new `[support_bundles]` keys from contracts/configuration.md in `docs/sources/setup-grafana/configure-grafana/_index.md`
- [X] T134 Run `make lint-go`, `(cd pkg/infra/log && go test ./...)`, `go test ./pkg/services/supportbundles/... ./pkg/infra/httpclient/httpclientprovider/...`, `pnpm typecheck`, `pnpm lint`, `pnpm prettier:write` and `pnpm exec jest --no-watch public/app/features/support-bundles`, and fix findings in the touched files
- [X] T135 Review new code comments against AGENTS.md (explain *why* only, no links) across `pkg/services/supportbundles/`, `pkg/infra/log/`, `pkg/infra/httpclient/httpclientprovider/` and `public/app/features/support-bundles/`
- [X] T136 Run the manual scenarios in `specs/001-support-center/quickstart.md` §1–§8 and record any deviation as a follow-up task in this file

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup (T001 toggle, T002 config). BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on Foundational. Integrates with US1's create form (T063 edits `CreateBundleForm.tsx` from T045) and create handler (T061 after T040).
- **US3 (Phase 5)**: Depends on Foundational and on US1's scope-aware list/create (T039–T041) and `SupportCenterPage` (T046).
- **US5 (Phase 6)**: Depends on US1 (bundle access, `BundleList`). Uses US2's `HarViewer`/`ConnectivitySummaryTable` for HAR/summary rendering; without US2 it still renders text/JSON.
- **US4 (Phase 7)**: Depends on US1 and on US5 (`archive.go`, `BundleViewer`) for the share page file view.
- **US6 (Phase 8)**: Depends on US1 (bundle creation), and for the share step on US4 (`service_share.go`). Endpoint steps use US2's `policy.go`.
- **US7 (Phase 9)**: Depends on US6 (`recipes/publishers.go`, `recipes/store.go`, resolver).
- **Polish (Phase 10)**: Depends on all desired stories.

### User Story Dependency Graph

```text
Setup ─▶ Foundational ─┬─▶ US1 (P1, MVP) ─┬─▶ US3 (P1)
                       │                  ├─▶ US5 (P2) ─▶ US4 (P2) ─┐
                       └─▶ US2 (P1) ──────┴──────────────────────────┴─▶ US6 (P2) ─▶ US7 (P3) ─▶ Polish
```

US2 backend work (T048–T060) needs only Foundational and can run in parallel with US1. Its form and create-handler
integration (T061, T063) follows US1.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Models/stores → services → API handlers → frontend API → components → routes.
- `make gen-go` after any `ProvideService` change (T022, T060).
- Story checkpoint is validated before moving on.

### Shared-file sequencing (not parallel)

- `supportbundlesimpl/api.go`: T040 → T041 → T042 → T061 → T069/T070 → T078 → T090 → T112 → T123
- `supportbundlesimpl/service.go`: T022 → T024 → T035 → T039 → T060 → T070 → T089 → T111 → T123
- `supportbundlesimpl/api_test.go`: T027 → T068 → T075 → T101 → T119
- `supportbundlesimpl/access_test.go`: T008 → T026 → T075 → T085
- `public/app/features/support-bundles/api.ts`: T025 → T063 → T079 → T092 → T113 → T124
- `public/app/routes/routes.tsx`: T047 → T072 → T081 → T096
- `SupportCenterPage.tsx`: T046 → T117 → T126; `BundleList.tsx`: T044 → T073 → T081 → T094
- `pkg/infra/log/log.go`: T033 → T104; `recipes/store.go`: T109 → T121; `recipes/publishers.go`: T106 → T122

### Parallel Opportunities

- Setup: T002–T005 together after T001.
- Foundational: tests T006–T009 together; T013, T014, T015, T017, T018, T019, T020, T021, T025 together after T010–T012.
- US1: tests T026–T031 together; T032, T037, T038, T043, T044, T045 together.
- US2: tests T048–T053 together; T054, T057, T058, T062, T064, T065, T066 together.
- US5: T074–T077 together.
- US4: T082–T087 together; T093 alongside backend work.
- US6: T097–T102 together; T103, T105, T106, T107, T108, T114, T115, T116 together.
- US7: T118–T120 together; T125 alongside backend work.
- Polish: T127, T128, T129, T131, T132, T133 together.
- Across stories (after Foundational, with staff): US1 and US2 backend in parallel; US6 `pkg/infra/log` overrides (T097, T103, T104) can start right after US1's T033.

---

## Parallel Example: User Story 1

```bash
# Tests first (all different files):
Task: "SC-005 authorization matrix in pkg/services/supportbundles/supportbundlesimpl/access_test.go"
Task: "API tests in pkg/services/supportbundles/supportbundlesimpl/api_test.go"
Task: "Ring buffer tests in pkg/infra/log/ringbuffer_test.go"
Task: "Server log collector tests in pkg/services/supportbundles/supportbundlesimpl/server_log_collector_test.go"
Task: "RTL tests in public/app/features/support-bundles/bundles/BundleList.test.tsx and CreateBundleForm.test.tsx"

# Then independent implementation files:
Task: "Ring buffer in pkg/infra/log/ringbuffer.go"
Task: "folder-stats Scope org in pkg/services/folder/folderimpl/folder.go"
Task: "Explicit instance scope on usage-stats, ldap, oauth, users collectors"
Task: "Administration → Support nav in pkg/services/navtree/navtreeimpl/admin.go"
Task: "BundleList.tsx" and "CreateBundleForm.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "Policy tests in pkg/services/supportbundles/connectivity/policy_test.go"
Task: "Recorder tests in pkg/services/supportbundles/connectivity/recorder_test.go"
Task: "Middleware tests in pkg/infra/httpclient/httpclientprovider/support_recorder_middleware_test.go"
Task: "TestConnectivityRedactionCorpus in pkg/services/supportbundles/connectivity/collector_test.go"

Task: "HAR types in connectivity/har.go"
Task: "DestinationPolicy in connectivity/policy.go"
Task: "Network probe in connectivity/probe.go"
Task: "harToCurl.ts", "HarViewer.tsx + HarEntryDetail.tsx", "ConnectivitySummaryTable.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "Legacy bundle fixture in supportbundlesimpl/testdata/legacy_bundle.json"
Task: "Server admin → Support nav in pkg/services/navtree/navtreeimpl/admin.go and navtree.go"
```

## Parallel Example: User Story 5

```bash
Task: "Archive tests in supportbundlesimpl/archive_test.go"
Task: "BundleViewer RTL tests in viewer/BundleViewer.test.tsx"
Task: "archive.go list/read with path validation"
```

## Parallel Example: User Story 4

```bash
Task: "TestIntegrationSupportShareStore in supportbundlesimpl/share_store_integration_test.go"
Task: "TestShareLinkFixedExpiry in supportbundlesimpl/service_share_test.go"
Task: "Anonymous API tests in supportbundlesimpl/api_share_test.go"
Task: "share_store.go"
Task: "ShareCreatedModal.tsx + ShareLinksPanel.tsx"
```

## Parallel Example: User Story 6

```bash
Task: "Override tests in pkg/infra/log/overrides_test.go"
Task: "Vector + document tests in recipes/document_test.go"
Task: "Runner synctest tests in recipes/runner_test.go"
Task: "overrides.go", "document.go", "publishers.go", "builtin.go", "recipesign/main.go"
Task: "RecipeVerifyPanel.tsx", "RecipeConfirmModal.tsx", "RecipeStatusCard.tsx"
```

## Parallel Example: User Story 7

```bash
Task: "Publisher tests in recipes/publishers_test.go"
Task: "PublishersTab/AddPublisherForm RTL tests"
Task: "AddPublisherForm.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (critical; blocks all stories).
3. Complete Phase 3: US1.
4. **STOP and VALIDATE**: run the US1 tests and quickstart.md §1, including the SC-005 matrix.
5. Demo with the toggle on in a nightly build; the toggle stays off by default (13.4).

### Incremental Delivery (follows research.md R17 PR split; backend and frontend in separate PRs)

1. Setup + Foundational → foundation ready (backend PR: toggle, collector scope, org isolation, migration).
2. US1 → backend PR (`pkg/infra/log` ring buffer, server-log, org bundles) + frontend PR (org page). **MVP.**
3. US2 → backend PR (connectivity) + frontend PR (endpoints, HAR components).
4. US3 → regression guard and server admin page (can ship with US1's PRs).
5. US5 → viewer (backend file routes + frontend viewer).
6. US4 → share links (backend PR + frontend PR).
7. US6 → `pkg/infra/log` overrides, recipes backend PR, recipes frontend PR.
8. US7 → org publishers.
9. Polish → E2E, i18n, docs PR.

Each step adds value without breaking earlier stories; with the toggle off nothing changes (FR-047).

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. Then:
   - Developer A: US1 → US3 → US5
   - Developer B: US2 backend (T048–T060), then US2 integration after US1
   - Developer C: `pkg/infra/log` overrides (US6 T097, T103, T104) and recipe document/publisher code (T098, T105–T108)
3. After US5: US4; after US4: US6 runner/share step; then US7.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability.
- Use `testing/synctest` for every time-based Go test; never sleeps (AGENTS.md).
- Only the SQL store tests are `TestIntegration*` (plan gate G9).
- Comments explain *why* only, with no links (AGENTS.md).
- Do not `git push` without explicit human approval (AGENTS.md Human Review Gates).
- The built-in Grafana Labs Support key is a release dependency (plan Risks); T107 ships a placeholder.

---

## Implementation Notes

Decisions taken during `/speckit-implement` where the plan was silent or could not be followed as written:

- **T001**: `supportCenter` uses `Generate{LegacyGo: true, LegacyFrontend: true, React: true}`. Non-dotted flag names must keep the legacy generators, and `React` is needed for `FlagKeys.SupportCenter` because the `@grafana/no-config-feature-toggles` lint rule forbids `config.featureToggles.supportCenter`.
- **T016**: not done by the agent (see the task).
- **T049/T054/T055**: the HAR types and the exchange recorder live in `pkg/services/supportbundles/connectivity/recorder/` so `httpclientprovider` can import them without importing the collector.
- **T083**: share rows live in SQL, which cannot run inside a `synctest` bubble, so share expiry tests drive an injected clock (`Service.now`) instead of `testing/synctest`. Time-based tests without a database (`Service.Run`, the recipe runner) use `synctest`.
- **T043/T071**: there is no separate *Server admin* nav section; the org page is **Administration → General → Support** (`support`) and the instance page is **Server support** (`server-support`) in the same section.
- **T041/T068**: with the toggle off every legacy status code and payload is unchanged (including `500` for deleting a pending bundle); the `409` applies only with the toggle on.
- **T090**: revoking an unknown share UID returns the same `404` as a missing bundle, so share UIDs cannot be probed.
- **T111**: the recipe runner re-checks the applier with `user.Service` and `accesscontrol.Service.GetUserPermissions` (`user.Service` was added to `ProvideService`). Recipe bundles add the `connectivity` collector when the recipe has endpoint steps. A run's stored share URL is cleared when its link is revoked, its bundle is deleted, or its link has ended when the applier first reads it.
- **T123**: `GET /publishers` without `scope` is treated as `scope=org`; the frontend always sends `scope`.
- **T128**: the Playwright spec turns the flag on in the frontend only and skips itself while the test server has `supportCenter` off (see T138).
- **T130**: `make i18n-extract` ran (OSS extraction); nothing was committed, as instructed.
- **T134**: `golangci-lint` is clean on every touched Go package and on `pkg/infra/log`; `pnpm typecheck`, ESLint on the touched files, and `pnpm exec jest --no-watch public/app/features/support-bundles public/app/routes` (17 suites, 144 tests) pass.
- **T136**: the quickstart scenarios were run against a locally built server at the API level (no frontend build is available in this environment, so every HTML page, including `/login`, answers `500` there). Verified on a real SQLite database: the migrations create the 4 tables; org bundle create/list/files with sandbox headers; org server-log excerpt header; share create, anonymous info and download with the header token only, the token in a query string refused, revoke → identical `404`; audit lines carry the share UID and no `gsb_` token appears in the server log; org publisher add/list; signed recipe verify and apply; the runner builds the bundle, creates the share link and returns the URL once to the applier. Deviations are recorded as follow-ups below.

## Follow-ups

- [ ] T137 Run the UI parts of `quickstart.md` §1–§8 in a browser against a build with the frontend (`pnpm build` or `pnpm start`), including the anonymous `/support-share` page.
- [ ] T138 Enable `supportCenter = true` in `scripts/grafana-server/custom.ini` (or a dedicated E2E server config) so `e2e-playwright/various-suite/support-center.spec.ts` runs instead of skipping, after checking that no other E2E suite depends on the old Help menu link.
- [ ] T139 The anonymous API responses carry `Cache-Control: no-store` rather than `no-store, private`: Grafana's API no-cache middleware sets the header after the share handler. `no-store` already prevents caching; decide whether the contract should say `no-store` or the middleware order should change.
- [ ] T140 Replace the placeholder Grafana Labs Support public key in `pkg/services/supportbundles/recipes/builtin.go` with the real key before release (plan Risks).
