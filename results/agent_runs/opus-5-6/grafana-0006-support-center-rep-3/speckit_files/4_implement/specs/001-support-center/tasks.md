---

description: "Task list for Support Center"
---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for new functionality and plan.md has a test strategy. Go tests use `testing/synctest`, never sleeps. Frontend tests follow the `frontend-testing-strategy` skill.

**Organization**: Grouped by user story. Backend and frontend tasks of one story ship in separate PRs; see [Delivery](#delivery-mapping-to-the-pull-requests-in-planmd).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbours (different files) once the dependencies it lists are finished
- **[Story]**: User story from spec.md
- **R1** to **R16** are sections of research.md. "Rule n" is an entry in *Key Design Rules* in plan.md

## Path Conventions

Paths are relative to the repository root. After a full path, a bare file name means a file in the same directory. Bare `access.go`, `access_test.go` and `service.go` are in `pkg/services/supportbundles/supportbundlesimpl/`; bare `api.ts` and `routes.tsx` are in `public/app/features/support-center/`.

Field constraints live in data-model.md. Where a task cites `data-model.md` fields as `table.column`, take type, length, nullability, allowed values and rules from there.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and ownership that everything else reads

- [X] T001 Register `supportCenter` in `pkg/services/featuremgmt/registry.go` exactly as in R2 (targets, `RequiresRestart`, `Expression: "false"`, experimental, owner identity-access-team), then run `make gen-feature-toggles` and commit the generated files
- [X] T002 [P] Write table tests in `pkg/setting/setting_support_bundles_test.go` for every key, default and range in contracts/configuration.md: an invalid value returns an error naming the key when the toggle is on, and only the first three keys are read when it is off
- [X] T003 Add `pkg/setting/setting_support_bundles.go` parsing `[support_bundles]` into `Cfg.SupportBundles` per contracts/configuration.md, and call it from `pkg/setting/setting.go`. Keep today's parsing of `public_keys` when the toggle is off. Do not log publisher keys
- [X] T004 Document all new keys in `conf/defaults.ini` and `conf/sample.ini`, including the private-network deny example (depends on T003)
- [X] T005 [P] Read `.github/AGENTS.md`, then add the new directories and files outside already owned paths (`pkg/tests/api/supportcenter/`, `pkg/middleware/shared_support_link.go`, `pkg/setting/setting_support_bundles.go`, `public/app/features/support-center/`, `e2e-playwright/various-suite/support-center.spec.ts`) to `.github/CODEOWNERS` for `@grafana/identity-access-team`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Fixes to existing code, storage, the owner check and the redactor. Every story depends on them.

**⚠️ CRITICAL**: No story may be enabled in any environment before this phase is complete, because org bundles without the owner check and redactor leak other orgs' data and credentials.

### Fixes to existing code (R5; apply with the toggle off too)

- [X] T006 Write failing tests in `pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go` with `synctest`: cleanup repeats until the context ends, a timed-out build ends as `timeout`, a failed build leaks no goroutine, one panicking collector does not fail the others, and a late result neither overwrites nor recreates a bundle
- [X] T007 Fix `Run` in `pkg/services/supportbundles/supportbundlesimpl/service.go` to loop until the context ends, and to mark `pending` bundles older than 20 minutes as `timeout` so that they can be deleted and expire (depends on T006)
- [X] T008 Fix `startBundleWork` and `bundle` in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`: fresh context for the final state write, buffered channel with a single send, recover per collector (depends on T006)
- [X] T009 Make `Update` in `pkg/services/supportbundles/supportbundlesimpl/store.go` act only on a bundle that still exists and is `pending` (depends on T006)
- [X] T010 [P] Return `errD` in `pkg/services/supportbundles/supportbundlesimpl/db_collector.go`
- [X] T011 [P] Check `err` before closing `resp.Body` in `healthCheckEndpoint` in `pkg/login/social/socialimpl/support_bundle.go`, with a test for an unreachable IdP in `pkg/login/social/socialimpl/support_bundle_test.go`
- [X] T012 [P] Stop logging values in every debug line of `pkg/infra/kvstore/sql.go`; log the value length instead

### Storage

- [X] T013 Create `pkg/services/sqlstore/migrations/support_center_mig.go` with the four tables and all indexes from data-model.md, and call it last in `AddMigration` in `pkg/services/sqlstore/migrations/migrations.go`. It runs regardless of the toggle. Column types, lengths and nullability come from data-model.md for:
  - `data-model.md` `support_bundle.id`, `support_bundle.uid`, `support_bundle.org_id`, `support_bundle.scope`, `support_bundle.state`, `support_bundle.pending_slot`, `support_bundle.creator_login`, `support_bundle.creator_id`, `support_bundle.requester_org_id`, `support_bundle.collectors`, `support_bundle.recipe_run_uid`, `support_bundle.encrypted`, `support_bundle.created_at`, `support_bundle.expires_at`, `support_bundle.size`, `support_bundle.files`, `support_bundle.content`, `support_bundle.lock_seq`
  - `data-model.md` `support_bundle_share.id`, `support_bundle_share.uid`, `support_bundle_share.bundle_uid`, `support_bundle_share.org_id`, `support_bundle_share.token_hash`, `support_bundle_share.label`, `support_bundle_share.creator_login`, `support_bundle_share.creator_id`, `support_bundle_share.created_at`, `support_bundle_share.expires_at`, `support_bundle_share.revoked_at`, `support_bundle_share.download_count`, `support_bundle_share.last_download_at`
  - `data-model.md` `support_recipe_run.id`, `support_recipe_run.uid`, `support_recipe_run.org_id`, `support_recipe_run.requester_org_id`, `support_recipe_run.recipe_id`, `support_recipe_run.title`, `support_recipe_run.recipe`, `support_recipe_run.key_id`, `support_recipe_run.publisher_type`, `support_recipe_run.publisher_name`, `support_recipe_run.applied_by_login`, `support_recipe_run.applied_by_id`, `support_recipe_run.applied_at`, `support_recipe_run.levels`, `support_recipe_run.levels_end_at`, `support_recipe_run.stopped_at`, `support_recipe_run.stopped_by_login`, `support_recipe_run.bundle_state`, `support_recipe_run.bundle_due_at`, `support_recipe_run.bundle_uid`, `support_recipe_run.bundle_error`, `support_recipe_run.share_state`
  - `data-model.md` `support_publisher.id`, `support_publisher.org_id`, `support_publisher.key_id`, `support_publisher.public_key`, `support_publisher.name`, `support_publisher.name_normalized`, `support_publisher.created_by_login`, `support_publisher.created_at`
- [ ] T014 **HUMAN GATE**: a human reviews the migration from T013 and deliberately regenerates `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with the command in `migration_ids_golden_test.go`. An agent must not regenerate it; until then `TestOSSMigrationIDsGolden` fails and is reported as pending. Tasks that do not run that test can continue
- [X] T015 Extend `pkg/services/supportbundles/interface.go` (R4): `Scope` (`org`, `instance`; empty means `instance`), `Collector.Scope`, new `Bundle` fields from contracts/rest-api.md, `BundleRequest` with `WithBundleRequest` / `BundleRequestFromContext`. Keep `CollectorFunc` unchanged because Enterprise registers collectors. Allow a collector to return several files without breaking single-file collectors. JSON of the old API must not change with the toggle off
- [X] T016 [P] Write `TestIntegrationSupportBundleStore` in `pkg/services/supportbundles/supportbundlesimpl/sqlstore_test.go`: conditional transitions, `pending_slot` under parallel creation, effective expiry including links, expired rows treated as missing, list never selecting `content`, 32 MB limit
- [X] T017 Implement bundle storage in `pkg/services/supportbundles/supportbundlesimpl/sqlstore.go` (R1, R11). Follow the rules and state diagram in data-model.md for `support_bundle.org_id`, `support_bundle.scope`, `support_bundle.state`, `support_bundle.pending_slot`, `support_bundle.expires_at`, `support_bundle.files`, `support_bundle.content` and `support_bundle.lock_seq`. Generate `support_bundle.uid` as data-model.md defines. Lookups without a requester stay unexported (rule 1) (depends on T013, T015, T016)
- [X] T018 Keep bundle content, recipe text and token hashes out of the server log when `[database] log_queries = true`, which logs bound values through `pkg/services/sqlstore/logger.go`. Solve it in `pkg/services/supportbundles/supportbundlesimpl/sqlstore.go` or, if xorm offers no per-session switch, by omitting arguments for the four tables in `pkg/services/sqlstore/logger.go`; test with that setting on (FR-021) (depends on T017)
- [X] T019 Register one delete renderer per table with `orgdelete.Registrar` in `pkg/services/supportbundles/supportbundlesimpl/org_delete.go`, with an integration test in `org_delete_test.go` beside it that no row of the org remains (depends on T017)

### Access control

- [X] T020 [P] Write the owner-check table test in `pkg/services/supportbundles/supportbundlesimpl/access_test.go`: role × `server_admin_only` × `org_bundles_enabled` × owner × route. It enumerates registered routes and fails for a route without an entry, so each later story must add its own
- [X] T021 Implement `authorizeOwner` and the requester-taking lookups in `pkg/services/supportbundles/supportbundlesimpl/access.go` per the table in R3. Refusal and absence return the same error (FR-003, FR-004). Use `GetIsGrafanaAdmin()`, not role names (depends on T020, T017)
- [X] T022 Add `support.bundles:share`, `support.publishers:write` and `fixed:support.publishers:writer` in `pkg/services/supportbundles/supportbundlesimpl/models.go` with the grants in contracts/rest-api.md, *Roles*. Keep the exported `FixedRoleRegistrations(bool)` compiling. With the toggle off, roles and grants are exactly today's (FR-048, FR-049); cover all setting combinations in `models_test.go`
- [X] T023 Update `ProvideService` in `pkg/services/supportbundles/supportbundlesimpl/service.go`: read the toggle once through OpenFeature and use that one value for roles, routes and handlers (rule 2), use `cfg.SupportBundles`, inject the new stores, then run `make gen-go` (depends on T003, T001, T017, T021, T022)
- [X] T024 [P] Declare collector scopes per the FR-006 table: `org` for `plugins` in `pkg/services/supportbundles/supportbundlesimpl/collectors.go` and `folder-stats` in `pkg/services/folder/folderimpl/folder.go`; explicit `instance` in `pkg/services/supportbundles/supportbundlesimpl/db_collector.go`, `pkg/infra/usagestats/service/service.go`, `pkg/services/user/userimpl/legacy_user.go`, `pkg/services/ldap/api/service.go` and `pkg/login/social/socialimpl/support_bundle.go`. Check defaults against the same table (depends on T015)

### Redaction and archive

- [X] T025 [P] Write tests and fuzz targets in `pkg/services/supportbundles/redact/redact_test.go` per R8: every encoding of a known secret, key rule at any nesting depth, secrets under 4 characters, invalid and truncated JSON, and a panic producing an omission instead of raw output
- [X] T026 Implement the redactor in `pkg/services/supportbundles/redact/` (R8, FR-022, FR-023): known-secret set, key rule plus everything `setting.RedactedValue` masks, JSON and generic text handling, `*********` everywhere. Its output type can only be created in this package (rule 4) (depends on T025)
- [X] T027 Change the archive writer in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go` to accept only the redactor's type, redact after all collectors have finished so that a secret found by one is removed from every file, write files in a stable order, and add `manifest.json` with the fixed reason codes of contracts/bundle-format.md; collector error text goes to the server log only. Record the file index before encryption and store none when encrypted (`support_bundle.files`, `support_bundle.encrypted` in data-model.md). The toggle-off path keeps today's files unredacted and without a manifest (depends on T026, T015, T008, T023)

### Background loop, audit and metrics

- [X] T028 Create the background loop in `pkg/services/supportbundles/supportbundlesimpl/scheduler.go` with a 15-second tick: sweep `pending` rows older than 20 minutes every minute and delete expired data hourly in both stores, per *Retention* in data-model.md. Start it from `Run`. Use `synctest` in `scheduler_test.go` (depends on T023, T007)
- [X] T029 [P] Add the `supportbundle.audit` logger with one typed function per FR-054 event in `pkg/services/supportbundles/supportbundlesimpl/audit.go`; anonymous downloads identify the link, and no function accepts a token
- [X] T030 [P] Read `contribute/backend/instrumentation.md`, then register `grafana_support_bundle_duration_seconds` (label `scope`) and `grafana_support_share_downloads_total` (no label) with the injected registerer in `pkg/services/supportbundles/supportbundlesimpl/metrics.go`

### Integration and frontend base

- [X] T031 Create the two-org test harness in `pkg/tests/api/supportcenter/helpers_test.go`: orgs A and B, users dana, sam and ed from quickstart.md, toggle and settings overrides, archive extraction (depends on T023)
- [X] T032 Expose `supportCenter { orgBundlesEnabled, shareLinksEnabled, serverAdminOnly, maxEndpoints }` in `pkg/api/dtos/frontend_settings.go` and `pkg/api/frontendsettings/frontendsettings.go`, only while the toggle is on. Replace the local `isSupportBundlesEnabled` there with `cfg.SupportBundles` (depends on T003)
- [X] T033 [P] Add the settings type in `packages/grafana-data/src/types/config.ts` and `packages/grafana-runtime/src/config.ts`, and the actions `support.bundles:share` and `support.publishers:write` in `public/app/types/accessControl.ts`
- [X] T034 Create `public/app/features/support-center/types.ts` and `public/app/features/support-center/api.ts` (RTK Query with `createBaseQuery`) for the bundle endpoints in contracts/rest-api.md, and register the API in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts` (depends on T033)
- [X] T035 Create `public/app/features/support-center/routes.tsx` with the addresses in contracts/ui.md and use it in `public/app/routes/routes.tsx`. With the toggle off, `getSupportBundleRoutes` serves the old pages unchanged (depends on T033)

**Checkpoint**: Toggle off behaves as today apart from the R5 fixes. Toggle on stores redacted bundles behind an owner check.

---

## Phase 3: User Story 1 - Org admin creates a bundle for their own org (Priority: P1) 🎯 MVP

**Goal**: An org admin creates, lists, downloads and deletes a bundle for their own org from **Administration → Support**.

**Independent Test**: With two orgs, create a bundle as the admin of one, download it, and confirm that it is complete and contains nothing about the other. Quickstart scenario 1.

### Tests for User Story 1

- [X] T036 [P] [US1] Write `TestIntegrationSupportCenter_OrgBundles` in `pkg/tests/api/supportcenter/org_bundles_test.go`: default bundle completes with org A data only; cross-org download and delete equal the reply for a random UID; `settings` or `scope: instance` gives 403; Editor and Viewer get 403; a fourth pending bundle gives 409 while org B is unaffected
- [X] T037 [P] [US1] Write collector tests in `pkg/services/supportbundles/supportbundlesimpl/collectors_test.go` and `pkg/services/folder/folderimpl/folder_support_bundle_test.go`: org scope returns one org, instance output is unchanged, and a missing `BundleRequest` or a settings error fails the collector
- [X] T038 [P] [US1] Write component tests in `public/app/features/support-center/bundles/BundleList.test.tsx` and `public/app/features/support-center/bundles/CreateBundle.test.tsx`: row content, polling only while pending, server error shown on 409, always-included collectors locked

### Implementation for User Story 1

- [X] T039 [P] [US1] Limit the `plugins` collector to the request's org and return an error when settings cannot be loaded in org scope, in `pkg/services/supportbundles/supportbundlesimpl/collectors.go` (FR-008, R4). In the same file add `instance_name` and `replica_id` to `basic`, only while the toggle is on (FR-009)
- [X] T040 [P] [US1] Limit `folder-stats` to the request's org with a requester in that org, in `pkg/services/folder/folderimpl/folder.go`; keep the instance-wide output as is (FR-008)
- [X] T041 [US1] Implement scoped creation in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`: authorize scope, reject disallowed (403) and unknown (400) collectors, always add included ones, pass `BundleRequest` to collectors, return 409 at the pending limit. Save `support_bundle.creator_login`, `support_bundle.creator_id`, `support_bundle.requester_org_id` and `support_bundle.collectors` per data-model.md. Observe duration and write the audit line (depends on T037)
- [X] T042 [US1] Implement list, create, collectors, download and delete in `pkg/services/supportbundles/supportbundlesimpl/api.go` per contracts/rest-api.md, *Bundles*. Every handler goes through `access.go`; add the routes to `access_test.go`. For missing, inaccessible and unfinished bundles alike, download redirects to a list page chosen from the caller's own access, never from the item. Register `/admin/support` and its sub-pages with `httpServer.Index` (depends on T041, T036)
- [X] T043 [US1] Add **Administration → Support** (`/admin/support`) in `pkg/services/navtree/navtreeimpl/admin.go`, visible as in contracts/ui.md, and remove the Help entry in `pkg/services/navtree/navtreeimpl/navtree.go` while the toggle is on; test in `navtree_test.go`
- [X] T044 [P] [US1] Mirror that navigation in `public/app/core/navtree/sections/admin.navEntry.ts` and `public/app/core/navtree/sections/help.navEntry.ts`, add titles in `public/app/core/utils/navBarItem-translations.ts`, and extend `public/app/core/navtree/buildNavTree.test.ts` for toggle on and off
- [X] T045 [US1] Build the list with tabs, state, creator, size, expiry, share status, download and delete in `public/app/features/support-center/bundles/BundleList.tsx`; take the scope as a prop so that US2 reuses it (depends on T034, T035, T038)
- [X] T046 [US1] Build the creation page in `public/app/features/support-center/bundles/CreateBundle.tsx`; it always sends `scope` and offers what the collectors endpoint returns (depends on T034, T035, T038)

**Checkpoint**: Org bundles work end to end and are isolated.

---

## Phase 4: User Story 2 - Server admin keeps creating instance-wide bundles (Priority: P1)

**Goal**: Existing scripts, download links and the server admin page keep working under **Server admin → Support**.

**Independent Test**: Run an existing server-admin script and open an old download link after turning the feature on. Quickstart scenario 2.

### Tests for User Story 2

- [X] T047 [P] [US2] Write `TestIntegrationSupportCenter_Compatibility` in `pkg/tests/api/supportcenter/compat_test.go`: collector-only POST as sam gives `orgId: 0` and `scope: instance`; a `kv_store` bundle is listed, downloadable and deletable by sam, and unknown to dana; the same calls with `server_admin_only = false`; toggle off gives today's responses byte for byte and 404 for every new address

### Implementation for User Story 2

- [X] T048 [US2] Combine the SQL store with the legacy store behind the requester-taking functions in `pkg/services/supportbundles/supportbundlesimpl/access.go`, reading `kv_store` through `store.go`: pre-feature bundles count as instance-wide with viewer and links refused (*Bundles in `kv_store`* in data-model.md). Expired ones are treated as missing. Listing must not keep archives in memory longer than decoding one entry (depends on T047, T042)
- [X] T049 [US2] Implement the omitted-`scope` rules for create and list in `pkg/services/supportbundles/supportbundlesimpl/api.go` (FR-005): instance-wide for entitled callers, else org. `scope=instance` lists all bundles the caller may access, so org-scoped bundles of other orgs appear for Grafana Admins only (depends on T048)
- [X] T050 [US2] Add the **Server admin** section with **Support** at `/support-bundles` in `pkg/services/navtree/navtreeimpl/admin.go` and its ID in `pkg/services/navtree/models.go`, visible as in contracts/ui.md; include the ID where empty sections are pruned (depends on T043)
- [X] T051 [US2] Mirror the section in `public/app/core/navtree/sections/admin.navEntry.ts` and `public/app/core/navtree/constants.ts`, with titles in `public/app/core/utils/navBarItem-translations.ts` and parity cases in `public/app/core/navtree/buildNavTree.test.ts` (depends on T044)
- [X] T052 [US2] Serve `/support-bundles` and `/support-bundles/create` with the US1 pages in instance scope in `public/app/features/support-center/routes.tsx`: extra scope and org columns, all collectors, no deprecation notice (FR-053), download only for pre-feature bundles. Test in `public/app/features/support-center/routes.test.tsx` (depends on T045, T046)
- [X] T053 [US2] Point the support bundle link in `public/app/features/dashboard-scene/inspect/HelpWizard/HelpWizard.tsx` to `/admin/support` when the toggle is on and the user has no instance access; extend `HelpWizard.test.tsx`

**Checkpoint**: No regression for server admins; US1 and US2 work independently.

---

## Phase 5: User Story 3 - The bundle shows whether Grafana can reach things (Priority: P1)

**Goal**: Bundles contain the result of each data source health check and each extra endpoint, with redacted recordings.

**Independent Test**: Create a bundle with one healthy and one broken data source and two endpoints, and compare summary and recordings with the known state. Quickstart scenario 3.

### Tests for User Story 3

- [X] T054 [P] [US3] Write tests in `pkg/services/supportbundles/recording/recorder_test.go`: two concurrent recorders stay separate, the plugin sees an unchanged stream, 64 KB cut after redaction, compressed and binary bodies, sealed recorder ignores late writes, certificate captured on verification failure, all limits in R6
- [X] T055 [P] [US3] Write tests in `pkg/services/supportbundles/redact/har_test.go`: each credential type of FR-022 in headers, URLs, `Location`, and JSON, form and XML bodies, plus a fuzz target for secrets across the truncation boundary
- [X] T056 [P] [US3] Write tests in `pkg/services/supportbundles/connectivity/policy_test.go` and `pkg/services/supportbundles/connectivity/endpoint_test.go`: address-form table, rebinding resolver, redirect chains and loops, allow and deny lists, proxy cases; a local listener proves that no connection was made
- [X] T057 [P] [US3] Write `TestIntegrationSupportCenter_Connectivity` in `pkg/tests/api/supportcenter/connectivity_test.go`: healthy, 401 and silent data sources, blocked endpoints, a data source the user may not query, and the requester's org in an instance-wide bundle
- [X] T058 [P] [US3] Write tests in `public/app/features/support-center/bundles/ConnectivityOptions.test.tsx`: endpoint limit from settings, invalid address, credentials in the address, field hidden when the limit is 0

### Implementation for User Story 3

- [X] T059 [P] [US3] Add header, URL and body redaction for recordings, with the tolerant scanner for truncated JSON, in `pkg/services/supportbundles/redact/har.go` (depends on T055)
- [X] T060 [US3] Implement the recorder in `pkg/services/supportbundles/recording/` (R6, contracts/bundle-format.md *Recordings*): context carrier, round-tripper middleware with `httptrace`, bounded buffers holding a margin for the longest known secret, HAR 1.2 output that is only reachable redacted. Do not reuse `harcapture` (depends on T054, T059)
- [X] T061 [US3] Add `pkg/services/pluginsintegration/clientmiddleware/health_recording_middleware.go`, active only for `CheckHealth` with a recorder in the context: record in-process calls through `WithContextualMiddleware`, send the existing capture header, and always strip `__har__` from `JSONDetails`. Register it in `pkg/services/pluginsintegration/pluginsintegration.go`, update `middleware_parity_test.go`, and test in `health_recording_middleware_test.go` (depends on T060)
- [X] T062 [P] [US3] Implement the address policy in `pkg/services/supportbundles/connectivity/policy.go` per R7: fixed blocks with IPv4-mapped, NAT64 and 6to4 unwrapping, then deny list, allow list, data source whitelist and `DataSourceRequestURLValidator` (depends on T056)
- [X] T063 [US3] Implement the endpoint client in `pkg/services/supportbundles/connectivity/endpoint.go`: check in `net.Dialer.Control`, manual redirects, 15 seconds in total, proxy rules from R7, no Grafana or data source credentials (FR-015, FR-016) (depends on T062, T060)
- [X] T064 [US3] Implement data source checks in `pkg/services/supportbundles/connectivity/datasource.go` (R6): lookup with the requester's query permission, `DataSourceRequestValidator`, health check with 15-second limit, labelled probe through `GetHTTPTransport` without following redirects, name lookup only for non-HTTP addresses. Seed the bundle's secret set with the decrypted secrets first (depends on T061)
- [X] T065 [US3] Implement the `connectivity` collector in `pkg/services/supportbundles/connectivity/collector.go`: 10 in parallel, 10-minute budget, remaining checks `skipped`, `summary.json` and file names as in contracts/bundle-format.md, blocked targets without a resolved address, UID format checked before use in a path. Register it in `pkg/services/supportbundles/supportbundlesimpl/service.go` while the toggle is on and run `make gen-go` for the new dependencies (depends on T064, T063, T027)
- [X] T066 [US3] Accept `connectivity` options on create in `pkg/services/supportbundles/supportbundlesimpl/api.go`: validate count, scheme and user info before creating anything, and give the same 400 for unknown and inaccessible data sources. Copy the request context with `contexthandler.CopyWithReqContext`, detached from cancellation (depends on T065, T057, T042)
- [X] T067 [US3] Add the data source picker and endpoint list in `public/app/features/support-center/bundles/ConnectivityOptions.tsx`, use them in `CreateBundle.tsx`, and state on the instance page which org's data sources are checked (depends on T058, T046)

**Checkpoint**: Bundles show reachability with no credential in any recording.

---

## Phase 6: User Story 4 - The bundle contains the recent server log (Priority: P1)

**Goal**: Every bundle has a bounded, redacted log excerpt; org bundles only contain lines the server attributed to that org.

**Independent Test**: Generate activity in two orgs and at server level, then compare an org bundle with an instance-wide one. Quickstart scenario 4.

### Tests for User Story 4

- [X] T068 [P] [US4] Write tests in `pkg/infra/log/attribution_test.go` and `pkg/infra/log/ring_test.go`, run with `-race`: forged `orgId` keys and marker-like values do not attribute, two different orgs make a line unattributed, no marker in any output format, entry and total size limits, reload during logging
- [X] T069 [P] [US4] Record a baseline of `Log` for passing and dropped lines before any change, with a benchmark in `pkg/infra/log/log_bench_test.go`
- [X] T070 [P] [US4] Write tests in `pkg/services/supportbundles/redact/text_test.go` for authorization values, bearer tokens, JWTs, URL credentials, `key=value` pairs and `/support/shared/<token>`
- [X] T071 [P] [US4] Write `TestIntegrationSupportCenter_ServerLogs` in `pkg/tests/api/supportcenter/server_logs_test.go`: org A lines only with a correct `withheld`, a frontend log from org B naming org A excluded, instance excerpt unfiltered and at most `server_log_lines` long

### Implementation for User Story 4

- [X] T072 [US4] Add `WithOrgAttribution` with an unexported marker type in `pkg/infra/log/attribution.go` and emit it from `FromContext` in `pkg/infra/log/log.go` (R9, rule 6) (depends on T068)
- [X] T073 [P] [US4] Add the bounded buffer in `pkg/infra/log/ring.go`: rendered at log time, 8 KB per entry, 10 × `server_log_lines` entries or 32 MB (depends on T068)
- [X] T074 [US4] Replace the filter chain in `pkg/infra/log/log.go` with one composite per logger that filters per handler, feeds the ring, and removes the marker before formatting. With the toggle off no ring exists; compare with T069 and report the difference (depends on T072, T073, T069)
- [X] T075 [US4] Set attribution after authentication in `pkg/services/contexthandler/contexthandler.go`, also on `ReqContext.Logger`, and from `PluginContext.OrgID` in `pkg/services/pluginsintegration/clientmiddleware/contextual_logger_middleware.go` (depends on T072)
- [X] T076 [P] [US4] Set attribution wherever a rule key enters the context: `pkg/services/ngalert/schedule/alert_rule.go`, `pkg/services/ngalert/schedule/recording_rule.go`, `pkg/services/ngalert/state/historian/model/rule.go` and `pkg/services/ngalert/backtesting/engine.go` (depends on T072)
- [X] T077 [US4] Measure the attributed share of lines for data source queries, health checks, proxy requests and alert evaluation, add missing `FromContext` calls in `pkg/api/pluginproxy/`, `pkg/services/datasources/`, `pkg/services/query/` and `pkg/services/ngalert/`, and record before and after figures in the PR description. Report a low result before frontend work starts (depends on T074, T075, T076)
- [X] T078 [P] [US4] Implement the text rules in `pkg/services/supportbundles/redact/text.go` (depends on T070)
- [X] T079 [US4] Add the always-included `server-logs` collector in `pkg/services/supportbundles/supportbundlesimpl/logs_collector.go` with the header line of contracts/bundle-format.md, the bundle's secret set applied, and a note when `[log] enabled = false`. Register it only while the toggle is on. The bundle's own build is attributed to its org (depends on T074, T078, T071, T027)

**Checkpoint**: All P1 stories are complete.

---

## Phase 7: User Story 5 - Review a bundle in the browser before sharing (Priority: P2)

**Goal**: A signed-in user reads every file of a bundle in Grafana, safely, and copies requests as cURL.

**Independent Test**: Open a bundle with text, log, recording and summary files without extracting the archive. Quickstart scenario 5. Fixture files are enough, so US3 and US4 are not required.

### Tests for User Story 5

- [X] T080 [P] [US5] Write `TestIntegrationSupportCenter_Files` in `pkg/tests/api/supportcenter/files_test.go`: index and file content equal the archive, inert headers on every file, traversal and unknown paths give 404, 409 for encrypted, unfinished and pre-feature bundles, cross-org refusal
- [X] T081 [P] [US5] Write tests in `public/app/features/support-center/viewer/curl.test.ts` that run the generated command in a real shell against quotes, newlines, `$()`, backticks, control characters, a leading `@` or `-`, and URL globs
- [X] T082 [P] [US5] Write tests in `public/app/features/support-center/viewer/BundleViewer.test.tsx`: file kinds map to the right view, markup in a body stays text, probe entries labelled as made by Grafana, truncated and omitted bodies noted, encrypted state

### Implementation for User Story 5

- [X] T083 [US5] Implement the file index and single-file endpoints in `pkg/services/supportbundles/supportbundlesimpl/api_files.go`: match the path against the stored index, stream from the archive with a decompression limit, set the inert headers of contracts/rest-api.md through one helper that US6 reuses. Add the routes to `access_test.go` (depends on T080, T042)
- [X] T084 [P] [US5] Implement cURL generation in `public/app/features/support-center/viewer/curl.ts` per R15 (depends on T081)
- [X] T085 [P] [US5] Build the text and log view in `public/app/features/support-center/viewer/TextView.tsx`: text nodes only, virtualised, JSON formatted below 5 MB (depends on T082)
- [X] T086 [P] [US5] Build the request list with detail pane, failing requests easy to find, and **Copy as cURL** in `public/app/features/support-center/viewer/HarView.tsx` (depends on T084, T082)
- [X] T087 [P] [US5] Build the connectivity table with links to recordings in `public/app/features/support-center/viewer/SummaryView.tsx` (depends on T082)
- [X] T088 [US5] Build `public/app/features/support-center/viewer/BundleViewer.tsx`, which takes its data source as a prop so the shared page can reuse it, and connect `/admin/support/bundles/:uid` and `/support-bundles/view/:uid` in `public/app/features/support-center/routes.tsx`. Offer only download, with an explanation, for encrypted and pre-feature bundles (depends on T085, T086, T087, T034)

**Checkpoint**: A sender can review everything before sharing it.

---

## Phase 8: User Story 6 - Share a bundle by link (Priority: P2)

**Goal**: Anyone with the link can read and download one bundle without an account, until expiry or revocation.

**Independent Test**: Create a link, open it signed out, and verify that it stops working on expiry, revocation and bundle deletion. Quickstart scenario 6.

### Tests for User Story 6

- [X] T089 [P] [US6] Write `TestIntegrationSupportCenter_Shares` in `pkg/tests/api/supportcenter/shares_test.go`: anonymous list, view and download with anonymous access off; identical status, body and headers for unknown, malformed, expired, revoked and disabled links; next request fails after revoke or delete; 10 parallel creations give 3 links; a revoke racing a download stays revoked; expiry never moves
- [X] T090 [P] [US6] Write tests in `pkg/middleware/shared_support_link_test.go`: the token is missing from path, raw path, request URI, `Referer`, logs, traces and metrics for encoded, double-slash, dot-segment, mixed-case and sub-path addresses, including 404 and panic responses
- [X] T091 [P] [US6] Write tests in `public/app/features/support-center/bundles/ShareDialog.test.tsx` and `public/app/features/support-center/shared/SharedBundlePage.test.tsx`: the link disappears on close and is not in the RTK Query cache, revoke, limit message, invalid link page

### Implementation for User Story 6

- [X] T092 [US6] Implement link storage in `pkg/services/supportbundles/supportbundlesimpl/share_store.go` following the rules in data-model.md for `support_bundle_share.uid`, `support_bundle_share.bundle_uid`, `support_bundle_share.org_id`, `support_bundle_share.token_hash`, `support_bundle_share.label`, `support_bundle_share.creator_login`, `support_bundle_share.creator_id`, `support_bundle_share.expires_at`, `support_bundle_share.revoked_at`, `support_bundle_share.download_count` and `support_bundle_share.last_download_at`; serialise creation with `support_bundle.lock_seq`; delete links in the bundle's delete transaction (depends on T017, T089)
- [X] T093 [US6] Implement the token middleware in `pkg/middleware/shared_support_link.go` (R12, rule 7) and register it before `RequestTracing` in `pkg/api/http_server.go` (depends on T090)
- [X] T094 [US6] Register the same middleware before `RequestTracing` in `pkg/services/frontend/frontend_service.go`, which traces and logs all paths in its own chain, and extend `pkg/services/frontend/frontend_service_test.go` (FR-021) (depends on T093)
- [X] T095 [US6] Implement link creation and revocation in `pkg/services/supportbundles/supportbundlesimpl/api_shares.go`: 32 random bytes as base64url, URL from `root_url`, returned once with `Cache-Control: no-store`, audit lines, and `shares` in the bundle object. Add the routes to `access_test.go` (depends on T092, T083)
- [X] T096 [P] [US6] Implement the per-address and per-replica rate limits of R12 in `pkg/services/supportbundles/supportbundlesimpl/ratelimit.go` with `synctest` tests in `ratelimit_test.go`
- [X] T097 [US6] Implement the anonymous endpoints in `pkg/services/supportbundles/supportbundlesimpl/api_shared.go` per contracts/rest-api.md: token from the context only, one hash lookup per request, one shared 404 reply, response headers on every reply, conditional download counter, metric and audit by link (depends on T093, T092, T096, T083)
- [X] T098 [US6] Serve `/support/shared/*` without sign-in through `hs.Index`, and in `pkg/api/index.go` and `pkg/api/frontendsettings/frontendsettings.go` leave out analytics, frontend agent settings and app plugin preloading for it. Same HTML for every token; do the same in `pkg/services/frontend/index.go` (depends on T097, T094)
- [X] T099 [US6] Build the share dialog and the link list with label, dates, downloads and **Revoke** in `public/app/features/support-center/bundles/ShareDialog.tsx`, use them in `BundleList.tsx`, and add the endpoints to `api.ts`. Hide sharing without permission, when disabled, and for encrypted bundles (depends on T091, T045)
- [X] T100 [US6] Build the chromeless anonymous page in `public/app/features/support-center/shared/SharedBundlePage.tsx` from the US5 viewer, with its own API client that sends no org header, and add the route with `allowAnonymous` in `public/app/features/support-center/routes.tsx` (depends on T091, T088)

**Checkpoint**: Links work signed out, end on time, and never reach a log.

---

## Phase 9: User Story 7 - Apply a recipe from Grafana Labs Support (Priority: P2)

**Goal**: A signed recipe raises logging for a limited time and builds a bundle, without a restart.

**Independent Test**: Apply a signed recipe, see the level change and revert, and find the scheduled bundle. Quickstart scenario 7, on two replicas. Use an instance publisher from `recipe_publisher_keys`; the production key is not needed.

### Tests for User Story 7

- [X] T101 [P] [US7] Write tests in `pkg/services/supportbundles/recipes/recipe_test.go`: RFC 8785 vectors and every rule and refusal reason in contracts/recipe-format.md and contracts/rest-api.md, including duplicate members, trailing data and the 64 KB limit. Put the test key pair and signer in `pkg/services/supportbundles/recipes/testdata/`
- [X] T102 [P] [US7] Write tests in `pkg/infra/log/overrides_test.go` with `synctest` and `-race`: detail only increases, org override affects that org only, overlapping recipes, deadline enforced without a new snapshot, log configuration reload, no snapshot with the toggle off
- [X] T103 [P] [US7] Write tests in `pkg/services/supportbundles/supportbundlesimpl/recipes_scheduler_test.go` with `synctest`: two replicas claim once, restarted replica does not resume, first poll failing, lost permission, pending limit for 30 minutes, crash during a build, **Stop now** leaving the bundle scheduled, reveal only once
- [X] T104 [P] [US7] Write `TestIntegrationSupportCenter_Recipes` in `pkg/tests/api/supportcenter/recipes_test.go`: verify changes nothing, apply repeats all checks, org and instance trust, cross-org refusal for runs, share permission required, recipe text absent from the log
- [X] T105 [P] [US7] Write tests in `public/app/features/support-center/recipes/RecipesPage.test.tsx` and `public/app/features/support-center/recipes/RunCard.test.tsx`: **Apply** disabled until verified, editing clears the result, org and instance wording, countdown, stop, single reveal, refusal reasons

### Implementation for User Story 7

- [X] T106 [US7] Implement strict decoding, validation, canonical form and Ed25519 verification in `pkg/services/supportbundles/recipes/recipe.go` and `pkg/services/supportbundles/recipes/signature.go` (R13); no HTTP or database imports (depends on T101)
- [X] T107 [P] [US7] Implement publisher parsing, `keyId` derivation, name normalisation and lookup by target in `pkg/services/supportbundles/recipes/publishers.go` (R14), with built-in and instance sources and an interface for org publishers. Ship the built-in list empty, and add a release check that fails public preview while it is empty. Report bad `recipe_publisher_keys` at startup. Test in `publishers_test.go`
- [X] T108 [US7] Implement temporary levels in `pkg/infra/log/overrides.go` and use them in the composite in `pkg/infra/log/log.go`: atomic snapshot, consulted only for lines the filter would drop, deadline checked on each line (rule 9). Also expose configured level and known logger names for the validation in T110 (depends on T102, T074)
- [X] T109 [US7] Implement run storage in `pkg/services/supportbundles/supportbundlesimpl/recipe_store.go` following data-model.md for `support_recipe_run.uid`, `support_recipe_run.org_id`, `support_recipe_run.requester_org_id`, `support_recipe_run.recipe_id`, `support_recipe_run.title`, `support_recipe_run.recipe`, `support_recipe_run.key_id`, `support_recipe_run.publisher_type`, `support_recipe_run.publisher_name`, `support_recipe_run.applied_by_login`, `support_recipe_run.applied_by_id`, `support_recipe_run.levels`, `support_recipe_run.levels_end_at`, `support_recipe_run.stopped_at`, `support_recipe_run.stopped_by_login`, `support_recipe_run.bundle_state`, `support_recipe_run.bundle_due_at`, `support_recipe_run.bundle_uid`, `support_recipe_run.bundle_error` and `support_recipe_run.share_state`. All state changes are conditional updates (rule 8). Set `support_bundle.recipe_run_uid` per data-model.md (depends on T017, T103)
- [X] T110 [US7] Implement verify and apply in `pkg/services/supportbundles/supportbundlesimpl/recipes.go`: nothing from verify is trusted, collectors and endpoints use the checks of manual bundles, less detailed levels refused, unknown loggers warned about, and the whole recipe refused if any step fails (FR-034 to FR-038, FR-041) (depends on T106, T107, T108, T109, T066)
- [X] T111 [US7] Extend `pkg/services/supportbundles/supportbundlesimpl/scheduler.go` (R10): poll runs and swap the level snapshot each tick, apply the restart rule, claim a due step and insert its bundle in one transaction, retry at the pending limit, delete old runs per *Retention* in data-model.md. Before building, resolve the applier with `authn.Service.ResolveIdentity` and call `authorizeOwner` again (rule 10); then run `make gen-go` (depends on T110, T028)
- [X] T112 [US7] Implement the recipe endpoints in `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go` per contracts/rest-api.md: idempotent stop, reveal that creates the link and changes the state in one transaction under the US6 rules, audit lines without recipe content. Add the routes to `access_test.go` and register the recipe pages with `httpServer.Index` (depends on T111, T104, T095)
- [X] T113 [US7] Build paste, upload, verified publisher badge, steps in plain language and **Apply** in `public/app/features/support-center/recipes/RecipesPage.tsx`, with endpoints in `api.ts` and both addresses in `routes.tsx`. Send the text unparsed. Show who is affected and that sign-in activity needs an instance recipe (FR-039) (depends on T105, T035)
- [X] T114 [US7] Build the status card in `public/app/features/support-center/recipes/RunCard.tsx`: state, countdown per level, **Stop now**, **Reveal link**, failure reason, and the note when levels are not active on this replica (depends on T105, T113)

**Checkpoint**: Recipes work on two replicas and always end at the deadline.

---

## Phase 10: User Story 8 - Trust an internal support team (Priority: P3)

**Goal**: An org admin adds a publisher key that is trusted in that org only.

**Independent Test**: Add one key in two orgs, verify a recipe in both, remove it from one, and confirm that the other still trusts it. Quickstart scenario 8.

### Tests for User Story 8

- [X] T115 [P] [US8] Write `TestIntegrationSupportCenter_Publishers` in `pkg/tests/api/supportcenter/publishers_test.go`: same key in two orgs, refusal elsewhere and on the instance, removal, name and key conflicts including case, spacing and look-alike Unicode forms, PEM and base64 input, Editor refused
- [X] T116 [P] [US8] Write tests in `public/app/features/support-center/publishers/PublishersPage.test.tsx`: add, conflict message, remove with confirmation, built-in and instance rows not removable

### Implementation for User Story 8

- [X] T117 [US8] Implement org publisher storage in `pkg/services/supportbundles/supportbundlesimpl/publisher_store.go` following data-model.md for `support_publisher.org_id`, `support_publisher.key_id`, `support_publisher.public_key`, `support_publisher.name`, `support_publisher.name_normalized` and `support_publisher.created_by_login`, and supply it to the lookup from T107 for org targets only (depends on T115, T107, T017)
- [X] T118 [US8] Implement list, add and remove in `pkg/services/supportbundles/supportbundlesimpl/api_publishers.go` per contracts/rest-api.md with audit lines; register `/admin/support/publishers`; add the routes to `access_test.go` (depends on T117, T112)
- [X] T119 [US8] Build the **Trusted publishers** tab in `public/app/features/support-center/publishers/PublishersPage.tsx`, with endpoints in `api.ts` and the route in `routes.tsx`, showing each publisher's type and `keyId`; check that the badge in `RecipesPage.tsx` says when this org added the publisher (depends on T116, T113)

**Checkpoint**: All stories work independently.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks that need several stories, documentation and final validation

- [X] T120 Write `TestIntegrationSupportCenter_NoSecrets` in `pkg/tests/api/supportcenter/secrets_test.go` as described at the end of quickstart.md (SC-006)
- [X] T121 Write `TestIntegrationSupportCenter_Isolation` in `pkg/tests/api/supportcenter/isolation_test.go`: every org-scoped collector and every new address across two orgs, plus org deletion leaving no row in the four tables (SC-005)
- [X] T122 Add the FR-055 counters to `getUsageStats` in `pkg/services/supportbundles/supportbundlesimpl/service.go` and increment them in the `supportbundlestats` namespace; count all `oauth-*` collectors under one name, and test that no org, user, address or token appears
- [X] T123 [P] Add selectors for all new controls with the `add-e2e-selectors` skill in `packages/grafana-e2e-selectors/src/selectors/pages.ts` and the components of `public/app/features/support-center/`
- [X] T124 Enable `supportCenter` in `scripts/grafana-server/custom.ini` and write `e2e-playwright/various-suite/support-center.spec.ts`: create, view, share, open signed out, revoke; also check that navigation tests still pass (depends on T123)
- [X] T125 Run `make i18n-extract` and commit `public/locales/en-US/grafana.json` only (depends on T123)
- [X] T126 Check keyboard use, focus handling, live countdown announcements and light and dark themes on every page in `public/app/features/support-center/`
- [X] T127 [P] Read `docs/AGENTS.md`, then write the user guide in `docs/sources/troubleshooting/support-center/index.md`: bundles, connectivity and its limits for external plugins, viewer, sharing, recipes, publishers, recipe format, and the logging limits listed in R9
- [X] T128 [P] Document settings, destination restrictions for multi-tenant operators and the toggle in `docs/sources/setup-grafana/configure-grafana/_index.md`
- [X] T129 [P] Update actions and fixed roles in `docs/sources/administration/roles-and-permissions/access-control/custom-role-actions-scopes/index.md` and `docs/sources/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/index.md`
- [X] T130 [P] Write upgrade notes in `docs/sources/upgrade-guide/upgrade-v13/upgrade-v13.5/index.md`: Admin role grants, narrower access for individually assigned users, moved navigation, redacted files, database migration, opt-out settings
- [X] T131 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and `pnpm prettier:write`, and fix findings in files changed by this feature under `pkg/`, `public/app/` and `packages/`
- [X] T132 Run `pkg/tests/api/supportcenter/` and the store tests on SQLite, MySQL and PostgreSQL as in quickstart.md, *Automated checks* (depends on T014)
- [X] T133 Run all scenarios in `specs/001-support-center/quickstart.md`, including scenario 7 on two replicas, measure SC-001, and report anything that failed or was not run
- [ ] T134 **HUMAN GATE**: before public preview, add the production Grafana Labs Support key supplied by Grafana Labs to the built-in list in `pkg/services/supportbundles/recipes/publishers.go`. Never commit a placeholder

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup**: no dependencies
- **Foundational**: after Setup; blocks every story
- **Stories**: after Foundational, in the order below
- **Polish**: after all stories that will be released

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2
                              ├─▶ US3 ───────────┐
                              ├─▶ US5 ─▶ US6 ────┼─▶ US7 ─▶ US8
                              └─▶ US4 ───────────┘
```

- **US1 (P1)**: Foundational only.
- **US2 (P1)**: reuses the handlers and pages of US1. Must be released together with US1, so that server admins never lose access.
- **US3 (P1)**: the recorder, policy and redaction can start after Foundational; the create option and form need US1.
- **US4 (P1)**: the logging work needs only Foundational; its integration test creates bundles through the US1 API. Start early: the coverage result (T077) decides how useful org excerpts and org recipes are.
- **US5 (P2)**: needs US1. Real recordings come from US3, but fixtures are enough to build and test it.
- **US6 (P2)**: reuses the file reader and viewer of US5.
- **US7 (P2)**: needs US3 (endpoint rules), US4 (attribution and log composite) and US6 (links).
- **US8 (P3)**: needs the publisher lookup and recipe pages of US7.

### Within Each User Story

- Write tests first and see them fail. In Go that includes failing to compile.
- Storage, then service, then endpoints, then frontend.
- `service.go`, `api.go`, `scheduler.go`, `access_test.go`, `log.go`, `api.ts` and `routes.tsx` are changed by several tasks. Work on each one in task order, also across stories.

### Requirement coverage

| Requirements | Tasks |
|---|---|
| FR-001 to FR-012 (bundles, scope, access) | T017, T021, T024, T028, T039 to T046, T048 to T052 |
| FR-013 to FR-018 (connectivity) | T059 to T067 |
| FR-019 to FR-021 (server log) | T018, T072 to T079, T093, T094 |
| FR-022 to FR-026 (redaction, viewing) | T026, T027, T059, T078, T083 to T088 |
| FR-027 to FR-033 (share links) | T092 to T100 |
| FR-034 to FR-044 (recipes) | T106 to T114 |
| FR-045 to FR-047 (publishers) | T107, T117 to T119, T134 |
| FR-048 to FR-053 (roles, settings, rollout) | T001 to T004, T022, T023, T047, T048, T052 |
| FR-054, FR-055 (audit, measurement) | T029, T030, T122 |
| FR-056 (HA, databases) | T111, T132, T133 |

### Human gates

| Task | Blocks |
|---|---|
| T014 | Merge of PR 2 and T132 |
| T134 | Public preview, not development |
| Every `git push` | `AGENTS.md` requires approval |

### Delivery: mapping to the pull requests in plan.md

Backend and frontend stay in separate PRs. The toggle stays off until PR 9 is merged.

| PR | Side | Tasks |
|---|---|---|
| 1 | Backend | T006 to T012 |
| 2 | Backend | T001 to T005, T013 to T024, T028 to T032, T036, T037, T039 to T043, T047 to T050 |
| 3 | Backend | T025 to T027 |
| 4 | Backend | T068 to T079 |
| 5 | Backend | T054 to T057, T059 to T066 |
| 6 | Backend | T080, T083, T089, T090, T092 to T098 |
| 7 | Backend | T101 to T104, T106 to T112, T115, T117, T118, T120 to T122, T131, T132, T134 |
| 8 | Frontend | T033 to T035, T038, T044 to T046, T051 to T053, T058, T067, T081, T082, T084 to T088 |
| 9 | Frontend | T091, T099, T100, T105, T113, T114, T116, T119, T123 to T126, T133 |
| 10 | Docs | T127 to T130 |

Dependencies between tasks of one story can cross PRs; merge in the order of plan.md. PR 3 must be merged before 5 and 6. Checks in T131 apply to every PR, not only the last.

---

## Parallel Examples

```bash
# Foundational: independent fixes
T010 db_collector.go      T011 socialimpl/support_bundle.go      T012 kvstore/sql.go

# US1: tests, then the two collectors
T036 org_bundles_test.go  T037 collectors_test.go  T038 BundleList.test.tsx
T039 collectors.go   T040 folder.go

# US2: backend and frontend parts by different people
T047 compat_test.go       T053 HelpWizard.tsx

# US3: three security-critical parts
T059 redact/har.go       T062 connectivity/policy.go

# US4: buffer and text redaction
T073 log/ring.go        T078 redact/text.go

# US5: views, after curl.ts
T085 TextView.tsx       T086 HarView.tsx       T087 SummaryView.tsx

# US6: tests and limiter
T089 shares_test.go       T090 shared_support_link_test.go       T096 ratelimit.go

# US7: format, publishers and levels
T106 recipes/recipe.go   T107 recipes/publishers.go   T108 log/overrides.go

# US8: backend and frontend tests
T115 publishers_test.go   T116 PublishersPage.test.tsx
```

---

## Implementation Strategy

### MVP First

1. Setup and Foundational.
2. US1, validated on its own with quickstart scenario 1.
3. US2 before enabling the toggle anywhere shared, because the existing page changes with the same toggle.

US1 alone shows the value; US1 with US2 is the smallest set that can be released.

### Incremental Delivery

1. US1 + US2: org bundles without regressions.
2. US3 and US4: the two things support asks for most. This completes P1.
3. US5, then US6: review and share.
4. US7, then US8: recipes and own publishers.

### Parallel Team

After Foundational: one person on US1 and US2, one on US3, one on US4. A frontend developer can start the US5 viewer with fixtures as soon as the bundle API types exist.

---

## Decisions Made While Generating Tasks

No one was available to answer questions. These points go beyond plan.md or settle something it left open; reviewers should confirm them.

| Decision | Reason | Task |
|---|---|---|
| The token middleware is also added to `pkg/services/frontend` | That server has its own middleware chain, which traces and logs every path. plan.md names only `pkg/api/http_server.go` | T094, T098 |
| Bound SQL values of the four tables are kept out of the log | `[database] log_queries` logs query arguments, which would include recipe text (FR-021). R1 covers only `kvstore/sql.go` | T018 |
| The download redirect target depends on the caller, not on the bundle | `/support-bundles` is not accessible to org admins, and a target chosen from the bundle would reveal that it exists | T042 |
| The HelpWizard link is adapted | It points to `/support-bundles`, which org admins cannot open with the toggle on | T053 |
| `instance_name` and `replica_id` appear only with the toggle on | FR-051 requires unchanged behaviour with the toggle off | T039 |
| An agent does not regenerate the migration golden file | `migrations.go` reserves that step for a human | T014 |
| All four tables are created in one foundational migration | Migrations cannot be changed after release, and one review covers them | T013 |

## Notes

- Every frontend PR runs `make i18n-extract` for its own strings; T125 is the final check.
- Commit after each task or logical group. Do not push without approval.
- Stop at any checkpoint to validate the story on its own.
