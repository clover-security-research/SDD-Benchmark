---

description: "Task list for Support Center"
---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan requires tests for new behaviour and a dedicated test for each security invariant, and `AGENTS.md` asks for tests with new functionality. In each story, write the tests first and see them fail.

**Organization**: Tasks are grouped by user story. Backend and frontend tasks are in separate subsections because they ship in separate PRs. PR labels (B1, F1, …) refer to the [delivery table](plan.md#delivery).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story the task belongs to (US1 to US7)
- "R1" to "R16" are sections of [research.md](research.md); "FR-nnn" are requirements in [spec.md](spec.md)
- Field references such as `support_bundle.uid` point to the definition in [data-model.md](data-model.md), which is the only source for types and constraints

## Path Conventions

- `SB/` stands for `pkg/services/supportbundles/supportbundlesimpl/`
- `UI/` stands for `public/app/features/support-bundles/`
- All other paths are relative to the repository root

## Decisions made while generating tasks

Nobody was available to answer questions. These choices were made here.

| Decision | Reason |
|---|---|
| US5 (viewer) comes before US4 (share links). Both are P2. | The share dialog and the shared page reuse the viewer and the file reader. |
| The first releasable increment is US1 to US3, not US1 alone. | The plan forbids enabling the toggle for org admins before B2, B3 and B4 are merged. US1 is still a testable development checkpoint. |
| All seven tables are created in the Foundational phase. | The plan puts them in B1. |
| Toggle-on API responses use their own DTOs. | New fields on `supportbundles.Bundle` or `Collector` would change toggle-off responses, which FR-051 forbids. |
| `/bootdata` gets a "shared page" mode, a fixed query parameter without the token. | The plan covers the index page, but the separate frontend service loads settings through `/bootdata`, which would use the visitor's session and return analytics settings (FR-030, FR-032). |
| Frontend settings are grouped in one `supportCenter` object, omitted while the toggle is off. | Keeps toggle-off settings unchanged. |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings, and a safety net for today's behaviour (PR B1)

- [X] T001 Add regression tests for the current behaviour in `SB/api_legacy_test.go`: response bodies and status codes of the five existing routes, download headers with and without `public_keys`, redirect to `/support-bundles` for missing or unfinished bundles, and role grants for both values of `server_admin_only`. They must pass before any other change and stay green with the toggle off
- [X] T002 [P] Register `supportCenter` in `pkg/services/featuremgmt/registry.go` (experimental, `Expression: "false"`, `RequiresRestart`, `Generate{LegacyGo, React}`, see R15) and run `make gen-feature-toggles`, committing the generated files in `pkg/services/featuremgmt/` and `packages/grafana-runtime/src/internal/openFeature/`
- [X] T003 [P] Document the new `[support_bundles]` keys and defaults from [rest-api.md](contracts/rest-api.md#settings-support_bundles) in `conf/defaults.ini` and `conf/sample.ini`
- [X] T004 [P] Parse all `[support_bundles]` settings into one struct in `SB/settings.go`, with tests in `SB/settings_test.go` for defaults, environment overrides, and invalid durations, counts or host/CIDR entries (log an error; invalid allow-list entries never widen access)
  - **Done differently.** The settings are in their own package, `pkg/services/supportbundles/bundlesettings/`, because `navtree` and the frontend settings need them and may not import `SB/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Scope model, storage, access decision, redaction and archive format, used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Scope and storage (PR B1)

- [X] T005 Add `Scope`, `ScopedFn`, `CollectRequest` and `ConnectivityOptions` to `pkg/services/supportbundles/interface.go` per [internal-interfaces.md](contracts/internal-interfaces.md#collectors-pkgservicessupportbundles). Keep `Fn` and its signature. Exclude new fields from the existing JSON output
- [X] T006 Make `pkg/services/supportbundles/bundleregistry/service.go` treat an empty scope as instance, and an org-scoped collector without `ScopedFn` as instance with an error log (R3). Cover both in `pkg/services/supportbundles/bundleregistry/service_test.go`
- [X] T007 Create `pkg/services/sqlstore/migrations/support_center_mig.go`, call it from the end of `pkg/services/sqlstore/migrations/migrations.go`, and add the bundle tables with their indexes, whatever the toggle state. Fields, each as defined in `data-model.md`:
  - `support_bundle.uid`, `support_bundle.scope`, `support_bundle.org_id`, `support_bundle.state`, `support_bundle.creator`, `support_bundle.creator_id`, `support_bundle.collectors`, `support_bundle.options`, `support_bundle.encrypted`, `support_bundle.size_bytes`, `support_bundle.recipe_run_id`, `support_bundle.builder`, `support_bundle.heartbeat_at`, `support_bundle.share_seq`, `support_bundle.created_at`, `support_bundle.expires_at`
  - `support_bundle_payload.bundle_id`, `support_bundle_payload.data`
  - `support_bundle_share.bundle_id`, `support_bundle_share.token_hash`, `support_bundle_share.label`, `support_bundle_share.created_by`, `support_bundle_share.created_at`, `support_bundle_share.expires_at`, `support_bundle_share.revoked_at`, `support_bundle_share.download_count`, `support_bundle_share.last_download_at`
  - `support_usage_counter.name`, `support_usage_counter.value`
- [X] T008 Add the recipe and publisher tables with their indexes to `pkg/services/sqlstore/migrations/support_center_mig.go`. Fields, each as defined in `data-model.md`:
  - **Done differently.** `support_recipe_run` also has `applied_org_id`, and `title` has length 200; see `data-model.md`
  - `support_publisher.org_id`, `support_publisher.name`, `support_publisher.name_normalized`, `support_publisher.key_id`, `support_publisher.public_key`, `support_publisher.created_by`, `support_publisher.created_at`
  - `support_recipe_run.uid`, `support_recipe_run.scope`, `support_recipe_run.org_id`, `support_recipe_run.recipe_id`, `support_recipe_run.title`, `support_recipe_run.recipe`, `support_recipe_run.publisher_name`, `support_recipe_run.publisher_key_id`, `support_recipe_run.publisher_source`, `support_recipe_run.applied_by`, `support_recipe_run.applied_by_id`, `support_recipe_run.applied_at`, `support_recipe_run.ends_at`, `support_recipe_run.state`, `support_recipe_run.active_key`, `support_recipe_run.bundle_state`, `support_recipe_run.bundle_due_at`, `support_recipe_run.share_requested`
  - `support_log_override.run_id`, `support_log_override.logger`, `support_log_override.level`, `support_log_override.starts_at`, `support_log_override.ends_at`, `support_log_override.lifted_at`
- [ ] T009 Regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`. Only additions may appear in the diff
  - **Needs a person.** The committed `contribute/backend/database.md` and `migration_ids_golden_test.go` say that coding agents must not regenerate this file. The migrations are registered, so the test fails until someone reviews `support_center_mig.go` and runs the command
- [X] T010 [P] Write `TestIntegration*` tests in `SB/sqlstore_test.go`: create, get, list by scope newest first, conditional transitions out of `pending`, effective expiry with and without an active link, refusal to delete a live pending bundle, deletion of payload and links with the bundle, counters, and that list queries never read payloads
- [X] T011 Implement the SQL store in `SB/sqlstore.go`, with row types in `SB/models.go`. Enforce the scope/org rule and lifecycle defined in `data-model.md` for `support_bundle.scope`, `support_bundle.org_id`, `support_bundle.state` and `support_bundle.expires_at`. Increment `support_usage_counter.value` atomically, using only the fixed `support_usage_counter.name` set from `data-model.md`
- [X] T012 Implement the legacy adapter in `SB/legacy_store.go` over the unchanged `SB/store.go`: every KV bundle is instance-wide with org 0, `encrypted` comes from the age file header, and sharing is unsupported (R1). Test it in `SB/legacy_store_test.go`
- [X] T013 [P] Write a table test of the access matrix in `SB/access_test.go`: server admin or not, `server_admin_only`, `org_bundles_enabled`, same or other org, instance-wide bundle, legacy bundle, expired bundle, missing bundle. All denials must return the same error value
- [X] T014 Implement the only access decision in `SB/access.go` per R2: load by UID and action, list filter, and scope resolution for create. Nothing outside this file (and later the share token lookup) may load a bundle for a caller

### Redaction and archive (PR B2)

- [X] T015 [P] Write tests in `SB/redact/redact_test.go`: nested JSON under matching keys, numbers and arrays, everything `setting.RedactedValue` masks today, authorization values, URL credentials, `key=value` secrets, private key blocks, share links, Markdown (`db.md`), idempotence, and an error for unparseable JSON
- [X] T016 Implement the bundle redactor in `SB/redact/redact.go` per R6 layer 2 and FR-022
- [X] T017 [P] Write tests in `SB/archive_test.go`: manifest contents and fixed reason codes, a file whose redaction fails is dropped and listed, per-file and total size limits with the truncation list, path sanitising, encryption, and that the writer cannot accept a file that has not been through the redactor
- [X] T018 Implement the archive writer in `SB/archive.go` per [bundle-format.md](contracts/bundle-format.md#manifestjson) and the limits in `data-model.md` for `support_bundle_payload.data`. Reuse `compress` and `encrypt` from `SB/service_bundle.go`

### Roles, audit and metrics (PR B1)

- [X] T019 Add `support.bundles:share`, `support.publishers:write` and `fixed:support.publishers:writer` to `SB/models.go`, with grants per [rest-api.md](contracts/rest-api.md#roles). Keep the exported `FixedRoleRegistrations(bool)` signature and its toggle-off result; add a separate function for the toggle-on case. Test all setting combinations in `SB/models_test.go`
- [X] T020 [P] Implement the audit logger in `SB/audit.go` with the actions and fields from [rest-api.md](contracts/rest-api.md#audit-log-entries). In `SB/audit_test.go`, check that there is one entry per action, control characters cannot forge an entry, and no API accepts a token
- [X] T021 [P] Implement `SB/metrics.go` with the two metrics from [rest-api.md](contracts/rest-api.md#metrics), registered once through the injected registerer. Read `contribute/backend/instrumentation.md` first. Test in `SB/metrics_test.go`

**Checkpoint**: Storage, access, redaction and archive work in isolation. User-visible behaviour is unchanged with the toggle on or off

---

## Phase 3: User Story 1 - Org admin creates a support bundle for their org (Priority: P1)

**Goal**: An org admin creates, lists, downloads and deletes bundles that cover only their org.

**Independent Test**: With two orgs, create a bundle as the admin of org A, download it and confirm that it holds nothing of org B, and that org B's admin gets "not found" for list, download and delete ([quickstart scenario 1](quickstart.md#1-org-bundle-and-isolation-us1-sc-001-sc-006)).

### Backend tests (PR B1, B2)

- [X] T022 [P] [US1] Write org isolation tests in `SB/api_test.go`: org B's direct requests match those for a random UID byte for byte; 403 and no row for instance scope, instance collectors or disabled org bundles; 400 for unknown collectors; 429 at the fourth pending bundle; Viewer and Editor denied; switching org switches the list
- [X] T023 [P] [US1] Write `synctest` tests in `SB/build_test.go`: a panicking, failing or hanging collector does not fail the bundle, at most 3 concurrent builds, heartbeat while waiting and building, a sweep after 2 silent minutes, a late builder cannot overwrite a swept bundle, and the 20-minute limit
- [X] T024 [P] [US1] Add two-org tests for the Plugins collector in `SB/collectors_test.go` and the Folder collector in `pkg/services/folder/folderimpl/folder_test.go`: org output covers that org only, a non-positive org ID is an error, and instance output is unchanged

### Backend implementation (PR B1, B2)

- [X] T025 [P] [US1] Give the Plugins collector in `SB/collectors.go` org scope and a `ScopedFn` that passes the org to `GetPluginSettings`. In org scope, return an error if the settings lookup fails
- [X] T026 [P] [US1] Give the Folder collector in `pkg/services/folder/folderimpl/folder.go` org scope and a `ScopedFn` that passes the org in both the query and the identity's permission map (R3)
- [X] T027 [US1] Implement the build pipeline in `SB/build.go`: capture the creator's identity and org at request time, wait for one of 3 slots, run collectors with panic and time limits, write through `SB/archive.go`, and store with a conditional state change. Maintain `support_bundle.builder`, `support_bundle.heartbeat_at`, `support_bundle.encrypted` and `support_bundle.size_bytes` as defined in `data-model.md`. Observe the duration metric
- [X] T028 [US1] Implement the toggle-on list, create, collectors, download and delete handlers in `SB/api_v2.go`, with their DTOs, per [rest-api.md](contracts/rest-api.md#bundles-apisupport-bundles). Load every bundle through `SB/access.go` and write audit entries. The `.age` suffix follows `support_bundle.encrypted`, as defined in `data-model.md`
- [X] T029 [US1] Implement `SB/cleanup.go`: every 10 minutes under `serverlock`, remove expired bundles and links, fail abandoned builds, and clean up legacy entries. The new tables are cleaned whatever the toggle state. Replace the single-pass `select` in `Run` in `SB/service.go` with a loop (F4, FR-011). Test with `synctest` in `SB/cleanup_test.go`
- [X] T030 [US1] Register org deletion for `support_bundle`, `support_bundle_payload`, `support_bundle_share`, `support_publisher`, `support_recipe_run` and `support_log_override` through `orgdelete.Registrar`, children first, in `SB/orgdelete.go`. Add a `TestIntegration*` test in `SB/orgdelete_test.go` that another org's rows survive
- [X] T031 [US1] In `SB/service.go`, evaluate the toggle once, choose the legacy or new path, and declare roles accordingly. In `SB/api.go`, register the index routes from [ui.md](contracts/ui.md) with their access rules, only when the toggle is on. Run `make gen-go`
- [X] T032 [US1] Expose a `supportCenter` settings object (org bundles enabled, sharing enabled, link lifetime, endpoint limit, whether instance access needs a server admin, whether bundles are encrypted) in `pkg/api/dtos/frontend_settings.go` and `pkg/api/frontendsettings/frontendsettings.go`, omitted while the toggle is off. Test in `pkg/api/frontendsettings/frontendsettings_test.go`
- [X] T033 [US1] Add the **Support** entry at `/admin/support` to `pkg/services/navtree/navtreeimpl/admin.go` for callers with read or create in the org, with a test in `pkg/services/navtree/navtreeimpl/navtree_test.go`

### Frontend (PR F1)

- [X] T034 [P] [US1] Add the `supportCenter` settings type to `packages/grafana-data/src/types/config.ts` and `packages/grafana-runtime/src/config.ts`, and the share and publisher actions to `public/app/types/accessControl.ts`
- [X] T035 [P] [US1] Add versioned selectors for the Support pages to `packages/grafana-e2e-selectors/src/selectors/pages.ts` (use the `add-e2e-selectors` skill)
- [X] T036 [US1] Create the RTK Query API in `UI/api/supportCenterApi.ts` (list, collectors, create, delete) and types in `UI/api/types.ts`. Register it in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts`
- [X] T037 [P] [US1] Write tests in `UI/bundles/BundleListPage.test.tsx` and `UI/bundles/NewBundlePage.test.tsx` (use the `frontend-testing-strategy` skill): only org collectors offered, always-included ones checked and disabled, polling only while a bundle is pending, actions hidden without permission, no deprecation notice, and API errors shown
- [X] T038 [US1] Build the page shell with tabs in `UI/SupportCenterPage.tsx` and the list in `UI/bundles/BundleListPage.tsx`: state, creator, size, expiry and share status, with download and delete, per [ui.md](contracts/ui.md#behaviour)
- [X] T039 [US1] Build the create form in `UI/bundles/NewBundlePage.tsx`
- [X] T040 [US1] Add `/admin/support` and `/admin/support/new` to `public/app/routes/routes.tsx`, and the org entry to `public/app/core/navtree/sections/admin.navEntry.ts` with a case in `public/app/core/navtree/buildNavTree.test.ts`, only with the toggle on

**Checkpoint**: US1 works in development. Do not enable the toggle for org admins yet

---

## Phase 4: User Story 2 - Server admin keeps creating instance-wide bundles (Priority: P1)

**Goal**: Existing scripts, downloads and bundles keep working for server admins and stay hidden from org admins.

**Independent Test**: Upgrade an instance that has bundles and a creation script. The server admin sees everything, the script still creates an instance-wide bundle, and org admins see none of the old bundles ([quickstart scenario 2](quickstart.md#2-upgrade-and-compatibility-us2-sc-011)).

### Backend (PR B1)

- [X] T041 [P] [US2] Write upgrade and compatibility tests in `SB/compat_test.go`: KV bundles listed, downloaded and deleted by a server admin and "not found" for org admins; a collectors-only request creates an instance bundle; unknown collectors ignored in instance requests; `server_admin_only = false` keeps the wider access; a toggle-off run after a toggle-on run behaves as today and all new routes return 404
- [X] T042 [US2] Merge legacy and SQL bundles in the instance list in `SB/api_v2.go`, with `scope`, `orgId` and `orgName`, honour `?scope=`, and record `connectivityOrgId` in `support_bundle.options` as defined in `data-model.md`
- [X] T043 [US2] Add the **Server admin: Support** entry at `/admin/support/server` to `pkg/services/navtree/navtreeimpl/admin.go` for callers with instance access. Remove the Help entry from `pkg/services/navtree/navtreeimpl/navtree.go` when the toggle is on. Extend `pkg/services/navtree/navtreeimpl/navtree_test.go`

### Frontend (PR F1)

- [X] T044 [P] [US2] Extend `UI/bundles/BundleListPage.test.tsx` and `public/app/core/navtree/buildNavTree.test.ts`: scope and org columns on the server page only, all collectors on the server form, server entry only with instance access, and Help entry gone with the toggle on and unchanged with it off
- [X] T045 [US2] Add the instance variant to `UI/bundles/BundleListPage.tsx` and `UI/bundles/NewBundlePage.tsx`, and the routes `/admin/support/server` and `/admin/support/server/new` to `public/app/routes/routes.tsx`
- [X] T046 [US2] Redirect `/support-bundles` and `/support-bundles/create` to the server or org page by access in `public/app/routes/routes.tsx` when the toggle is on. Update `public/app/core/navtree/sections/admin.navEntry.ts` and `public/app/core/navtree/sections/help.navEntry.ts`. Leave `UI/SupportBundles.tsx` and `UI/SupportBundlesCreate.tsx` as they are for toggle-off

**Checkpoint**: US1 and US2 work together, with toggle-off tests from T001 still green

---

## Phase 5: User Story 3 - The first bundle shows whether Grafana can reach things and what the log said (Priority: P1) 🎯 MVP complete

**Goal**: Default bundles include a masked connectivity check and a log excerpt limited to the org.

**Independent Test**: With a healthy and a broken data source holding known secrets and two extra endpoints, build a bundle, check the results and confirm that no secret appears anywhere in it (quickstart scenarios [3](quickstart.md#3-connectivity-and-masking-us3-sc-007) and [4](quickstart.md#4-log-excerpt-us3)).

### Server log excerpt (PR B3)

- [X] T047 [P] [US3] Write tests in `pkg/infra/log/capture_test.go`: capture follows the `[log]` level and filters rather than per-output levels, sees contextual attributes, survives `ReadLoggingConfig`, and passes `-race`. Add a benchmark showing no added allocation when detached
- [X] T048 [US3] Implement `SetCapture`, `Entry` and `KnownLoggers` in `pkg/infra/log/capture.go` and `pkg/infra/log/log.go` per [internal-interfaces.md](contracts/internal-interfaces.md#logging-pkginfralog-separate-module)
- [X] T049 [P] [US3] Add `orgId` to `instrumentContext` in `pkg/services/pluginsintegration/clientmiddleware/contextual_logger_middleware.go`, omitted when not positive, with a test in `pkg/services/pluginsintegration/clientmiddleware/contextual_logger_middleware_test.go`
- [X] T050 [P] [US3] Write tests in `SB/logexcerpt/logexcerpt_test.go`: attribution rules from R10 including conflicts and text values, an org excerpt with no other org's or unattributed lines, per-org limit, 32 MiB cap and its eviction, 4 KiB lines that stay valid JSON, log text containing newlines, and an omission note without a count
- [X] T051 [US3] Implement the per-org buffers and the always-included log collector in `SB/logexcerpt/logexcerpt.go`, producing `logs/server.log` and `logs/meta.json` per [bundle-format.md](contracts/bundle-format.md#logsserverlog). It must not log from the capture path
- [X] T052 [US3] Attach capture in `SB/service.go` only when the toggle is on. Run the log collector last in `SB/build.go`

### Recording and masking (PR B4)

- [X] T053 [P] [US3] Write tests in `pkg/infra/httpclient/harcapture/bounded_test.go`: 64 KiB body and total limits, the caller still receives the full body and original error, a missing redactor is an error, a secret straddling the limit does not survive in part, compressed and undecodable bodies, TLS certificates, and unchanged `WithCapture` output
- [X] T054 [US3] Implement `WithBoundedCapture` in `pkg/infra/httpclient/harcapture/bounded.go` per [internal-interfaces.md](contracts/internal-interfaces.md#http-capture-pkginfrahttpclientharcapture), with the custom fields from [bundle-format.md](contracts/bundle-format.md#har-files)
- [X] T055 [P] [US3] Write canary tests in `SB/redact/recording_test.go` for basic auth, bearer token, custom header, key in URL, signed request and OAuth token response. Search the output for the raw, URL-encoded, JSON-escaped, base64, base64url, hex and `user:password` forms, and check that names and positions stay visible. Cover secrets shorter than 4 characters
- [X] T056 [US3] Implement the recording redactor in `SB/redact/recording.go` per R6 layer 1 and FR-015, including the header allow-list
- [X] T057 [US3] Extend `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go` to `CheckHealth`: capture in-process traffic, send the capture header, and extract, remove and size-limit `__har__` from `JSONDetails`. Add tests to `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware_test.go`, including that malformed recordings never fail the check and ordinary health checks are unchanged

### Connectivity (PR B4)

- [X] T058 [P] [US3] Write address policy tests in `SB/connectivity/policy_test.go` with an injected resolver and interface list: every refused and conditional range in R7, IPv4-mapped, NAT64 and 6to4 forms, own interface addresses, allow-list by host, IP and CIDR, and loopback still refused when allow-listed
- [X] T059 [US3] Implement the address policy in `SB/connectivity/policy.go`
- [X] T060 [P] [US3] Write endpoint client tests in `SB/connectivity/endpoints_test.go`: DNS answer changing between check and connection, redirect to a blocked address, 10-redirect and 15-second limits, no cookies or Grafana headers, proxy pinning for `http` and `https` with the original Host and TLS name, and refusals that reveal no address
- [X] T061 [US3] Implement the only client for user-supplied URLs in `SB/connectivity/endpoints.go` per R7, running `DataSourceRequestURLValidator` on every hop
- [X] T062 [P] [US3] Implement the DNS, TCP and TLS probe in `SB/connectivity/probe.go` per R5 step 3, with tests in `SB/connectivity/probe_test.go` that it sends no HTTP or credentials and is skipped for secure SOCKS and outgoing proxies
- [X] T063 [P] [US3] Write health check tests in `SB/connectivity/datasources_test.go`: only data sources of the org that the creator may query, `needs_user` for `oauthPassThru`, validator refusal, plugin error or panic, 30-second and 2-minute limits, 5 at once, 20 MiB total, and `not_run` and `truncated` marking
- [X] T064 [US3] Implement the health checks in `SB/connectivity/datasources.go` per R4, following `checkDatasourceHealth` in `pkg/api/datasources.go`. Build the redactor from the data source's decrypted secrets, and fail closed if they cannot be decrypted
- [X] T065 [US3] Implement the connectivity collector in `SB/connectivity/collector.go`: `summary.json`, one HAR per data source and `endpoints.har` per [bundle-format.md](contracts/bundle-format.md#connectivitysummaryjson), org-scoped and on by default. Mask `message` and `url`. Golden-file test in `SB/connectivity/collector_test.go`
- [X] T066 [US3] Accept and validate `connectivity.dataSourceUids` and `connectivity.endpoints` in `SB/api_v2.go` per the create error table, store them in `support_bundle.options` as defined in `data-model.md`, register the collector in `SB/service.go`, and run `make gen-go`. Add cases to `SB/api_test.go`
- [X] T067 [US3] Write the end-to-end secret test in `SB/canary_test.go`: build a full org bundle and a full instance bundle with distinctive secrets in data sources, settings and log lines, and check that none appears in any file or in captured server log output (SC-007)

### Frontend (PR F1)

- [X] T068 [P] [US3] Write tests in `UI/bundles/EndpointsField.test.tsx`: add and remove rows, configured limit, `http`/`https` only, user info refused, and hidden when the connectivity collector is not selected
- [X] T069 [US3] Build `UI/bundles/EndpointsField.tsx` and use it in `UI/bundles/NewBundlePage.tsx`, with the note about private addresses. Extend the create mutation in `UI/api/supportCenterApi.ts`

**Checkpoint**: US1 to US3 form the first usable release (MVP). The toggle may be enabled for org admins on test instances

---

## Phase 6: User Story 5 - Read a bundle in the browser (Priority: P2)

**Goal**: Users read text, recordings and the connectivity summary safely in the browser and copy an exchange as cURL.

**Independent Test**: Open every file type of a bundle holding hostile response bodies. It displays correctly, runs nothing, and the copied command is safe to paste ([quickstart scenario 6](quickstart.md#6-viewer-us5)).

### Backend (PR B5)

- [X] T070 [P] [US5] Write tests in `SB/files_test.go`: list and kinds, exact path matching, traversal and encoded paths, response headers on every file response, 409 for encrypted and unfinished bundles based on how the bundle was stored, another org's bundle not found, and legacy bundles readable
- [X] T071 [US5] Implement a size-bounded archive reader in `SB/archive_reader.go` that rejects oversized decompressed data and returns only entries of that archive
- [X] T072 [US5] Implement `GET /:uid/files` and `GET /:uid/files/*` in `SB/files_api.go` per [rest-api.md](contracts/rest-api.md#files), loading through `SB/access.go`, and register them in `SB/api.go`. Write the file handlers so that US4 can call them after a token lookup

### Frontend (PR F2)

- [X] T073 [P] [US5] Write tests in `UI/viewer/curl.test.ts`: single quotes, newlines, control characters, leading `@` and `-`, glob characters, unknown methods, masked values as `<REDACTED>`, and truncated bodies. Run a sample through a real shell where available
- [X] T074 [P] [US5] Implement the cURL builder in `UI/viewer/curl.ts` per R16
- [X] T075 [P] [US5] Write tests in `UI/viewer/BundleViewer.test.tsx`: each file kind, HTML and script bodies shown as text with no element created, fallback to text for malformed HAR or summary, 1 MiB limit with download offer, and keyboard use
- [X] T076 [P] [US5] Add file list and file content queries (text response) to `UI/api/supportCenterApi.ts`
- [X] T077 [P] [US5] Build the recording view in `UI/viewer/HarView.tsx`: request table, detail pane and **Copy as cURL**
- [X] T078 [P] [US5] Build the summary table in `UI/viewer/ConnectivitySummaryView.tsx`, showing `failed`, `blocked`, `needs_user`, `not_run` and "exchanges not recorded" as distinct text
- [X] T079 [US5] Build `UI/viewer/BundleViewer.tsx` with the file list, text view and the two views above, taking its data source as a prop so that the shared page can reuse it
- [X] T080 [US5] Add the page `UI/viewer/BundleViewerPage.tsx` at `/admin/support/bundles/:uid` in `public/app/routes/routes.tsx`, and a **View** action in `UI/bundles/BundleListPage.tsx`, disabled with an explanation for encrypted bundles

**Checkpoint**: Signed-in users can review a bundle before sharing it

---

## Phase 7: User Story 4 - Share a bundle through a link (Priority: P2)

**Goal**: A signed-out support engineer opens one bundle through a link that expires and can be revoked.

**Independent Test**: Create a link, open it signed out, view and download. Revocation, expiry and bundle deletion each stop it on the next request ([quickstart scenario 5](quickstart.md#5-share-link-us4-sc-008)).

### Keep tokens out of logs and analytics (PR B5, before the share routes)

- [X] T081 [P] [US4] Add a token-masking helper for `/support/shared/…` and `/api/support/shared/…`, with or without a sub-path or trailing segments, to `pkg/util/uri_sanitize.go` and call it from `SanitizeURI`. Cover encoded slashes and absolute URLs in `pkg/util/uri_sanitize_test.go`
- [X] T082 [US4] Use the helper in `pkg/middleware/loggermw/logger.go` (`path`), `pkg/middleware/request_tracing.go` (`http.url`, `url.path`), `pkg/middleware/gziper.go` and the missing-write error in `pkg/web/context.go`, with a test for each in the matching `_test.go` file

### Share links (PR B5)

- [X] T083 [P] [US4] Write `TestIntegration*` tests in `SB/share_test.go`: 10 simultaneous creations leave exactly 3 active links; only the hash is stored; expiry, revocation, bundle deletion and disabled sharing each stop the next lookup; use does not extend a link; the bundle outlives its 72 hours while a link is active; revoking through another bundle's UID is not found; label rules
- [X] T084 [US4] Implement link creation, revocation and token lookup in `SB/share.go` per R11. Follow the definitions in `data-model.md` for `support_bundle_share.token_hash`, `support_bundle_share.label`, `support_bundle_share.expires_at`, `support_bundle_share.revoked_at`, `support_bundle_share.download_count`, `support_bundle_share.last_download_at` and the serialising `support_bundle.share_seq`
- [X] T085 [P] [US4] Write tests in `SB/share_api_test.go`: one identical 404 for unknown, malformed, expired, revoked, deleted and disabled; a visitor's session has no effect; both rate limits with `synctest`; response headers; download count; and that the token is absent from captured logs, spans, metrics and audit entries
- [X] T086 [US4] Implement `POST /:uid/shares` and `DELETE /:uid/shares/:id`, and the public routes under `/api/support/shared`, in `SB/share_api.go` per [rest-api.md](contracts/rest-api.md#shared-access-apisupportshared), with rate limiting in `SB/ratelimit.go`. Reuse the file handlers from T072. Add the active links to the list response in `SB/api_v2.go`

### Shared page on the server (PR B5)

- [X] T087 [P] [US4] Write tests in `pkg/api/index_test.go`, `pkg/api/bootdata_test.go` and `pkg/services/frontend/index_test.go`: with a signed-in visitor, the shared page and its boot data hold an empty identity, no navigation, data sources or app plugins, and no analytics, Faro or tag manager settings, even when an index hook adds them
- [X] T088 [US4] Add a shared-page flag to `pkg/services/contexthandler/model/model.go`, carry it through the context copy in `pkg/services/contexthandler/contexthandler.go`, and apply it after index hooks run in `pkg/api/index.go` and in `pkg/api/bootdata.go` for the fixed `/bootdata` query parameter
- [X] T089 [US4] Serve `/support/shared/:token` without sign-in from `SB/api.go` and from `pkg/services/frontend/frontend_service.go`, with the referrer, robots and no-store headers and always the same HTML. Set the flag in `pkg/services/frontend/index.go` and `pkg/services/frontend/index.html`, so the boot script requests the shared mode without sending the token

### Frontend (PR F2)

- [X] T090 [P] [US4] Write tests in `UI/bundles/ShareDialog.test.tsx`: files and warning shown first, URL shown once and gone after closing, URL absent from the Redux store and query cache, limit message, revoke, and usage details in the row
- [X] T091 [P] [US4] Write tests in `UI/shared/SharedBundlePage.test.tsx`: files and download work, one "link not available" page for every failure, no sign-in prompt, and a separate message for 429. Extend `public/app/core/services/echo/Echo.test.ts` for no backend on shared paths, including under a sub-path
- [X] T092 [US4] Build `UI/bundles/ShareDialog.tsx` and the share rows in `UI/bundles/ShareList.tsx`, and use them in `UI/bundles/BundleListPage.tsx`. Add create and revoke to `UI/api/supportCenterApi.ts` without keeping the URL in the mutation cache
- [X] T093 [US4] Build `UI/shared/SharedBundlePage.tsx` on `UI/viewer/BundleViewer.tsx` with **Download** and the expiry date, using requests that never trigger the sign-in redirect. Add the chromeless route `/support/shared/:token` to `public/app/routes/routes.tsx`
- [X] T094 [US4] Skip all echo backends on shared paths in `public/app/core/services/echo/init.ts`, and stop session recording there in `public/app/core/services/meticulous.ts`

**Checkpoint**: Bundles can be reviewed, shared, tracked and revoked

---

## Phase 8: User Story 6 - Apply a signed diagnostic recipe (Priority: P2)

**Goal**: An admin applies a verified recipe that raises log levels for a limited time and then builds a bundle.

**Independent Test**: Apply a recipe signed by an instance-trusted test key, see debug entries without a restart, and confirm that levels return and the bundle is created ([quickstart scenario 7](quickstart.md#7-recipe-us6-sc-005-sc-009)).

**Before starting**: Confirm the step field names in [recipe.md](contracts/recipe.md). See [External dependencies](#external-dependencies).

### Log level overrides (PR B3)

- [X] T095 [P] [US6] Write tests in `pkg/infra/log/override_test.go`: only more detail is ever added, the most detailed of several wins, clearing restores the configured level, derived and later-created loggers follow, overrides survive `ReadLoggingConfig`, and the `-race` run passes. Benchmark the unused case
- [X] T096 [US6] Implement `SetLevelOverrides` in `pkg/infra/log/override.go` and `pkg/infra/log/log.go` per R8

### Verification (PR B6)

- [X] T097 [P] [US6] Write tests in `SB/recipe/verify_test.go`, with a signing helper in `SB/recipe/recipetest/sign.go`: RFC 8785 vectors, altered content, duplicate names, unknown fields and steps, trailing data, oversized document, expiry, a colliding `keyId` with another key, every step rule, and a fuzz test that execution uses only verified bytes
- [X] T098 [US6] Implement strict parsing, verification and step rules in `SB/recipe/recipe.go` and `SB/recipe/verify.go`, in the order given in [recipe.md](contracts/recipe.md#verification-order)
- [X] T099 [P] [US6] Implement the built-in and configured publishers behind one lookup interface in `SB/recipe/publishers.go`, with an embedded and for now empty `SB/recipe/builtin_publisher.txt`. Test in `SB/recipe/publishers_test.go` that an invalid configured entry is skipped with an error and that without a built-in key such recipes are refused as unknown

### Runs and scheduling (PR B6)

- [X] T100 [P] [US6] Write `TestIntegration*` tests in `SB/recipe/store_test.go`: a recipe is active once per scope, re-applying completes a finished run first, stop and claim race with exactly one winner, two replicas claim one bundle once, and another org cannot read or stop a run
- [X] T101 [US6] Implement the run store in `SB/recipe/store.go`. Follow the definitions and transitions in `data-model.md` for `support_recipe_run.state`, `support_recipe_run.active_key`, `support_recipe_run.bundle_state`, `support_recipe_run.bundle_due_at`, `support_recipe_run.ends_at`, `support_recipe_run.recipe_id`, `support_recipe_run.title` and `support_recipe_run.publisher_source`
- [X] T102 [P] [US6] Write `synctest` tests in `SB/recipe/scheduler_test.go`: levels end on time when the database is unreachable, overrides present at the first poll are ignored after a restart, overlapping runs, the 150-second and 5-second rules, a late bundle after a restart, and `denied` when the user lost permission or no longer exists
- [X] T103 [US6] Implement the 10-second poll, local end timers and bundle claiming in `SB/recipe/scheduler.go` per R9. Follow the definitions in `data-model.md` for `support_log_override.logger`, `support_log_override.level`, `support_log_override.starts_at`, `support_log_override.ends_at` and `support_log_override.lifted_at`
- [X] T104 [US6] Let `SB/build.go` build a bundle claimed by a run: rebuild the user with `ResolveIdentity`, repeat every scope, collector, endpoint and permission check, set `support_bundle.recipe_run_id` as defined in `data-model.md`, and take the log excerpt before the levels end
- [X] T105 [P] [US6] Write tests in `SB/recipe_api_test.go`: every refusal code with no step run and no row written, apply repeating all checks after a successful verify, log-level steps refused when `org_recipe_log_levels_enabled` is off, run visibility for the org and the server admin, and audit entries
- [X] T106 [US6] Implement the list, verify, apply and stop routes in `SB/recipe_api.go` per [rest-api.md](contracts/rest-api.md#recipes-apisupportrecipes), wire the scheduler into `SB/service.go`, remove finished runs older than 7 days in `SB/cleanup.go`, and run `make gen-go`

### Frontend (PR F3)

- [X] T107 [P] [US6] Write tests in `UI/recipes/RecipesPage.test.tsx`: paste and upload, nothing applied before **Apply**, editing clears the preview, each refusal reason, whole-server notice, unknown logger warning, countdown with fake timers and without repeated announcements, **Stop now**, and one-click share for authorised users only
- [X] T108 [US6] Add recipe endpoints and types to `UI/api/supportCenterApi.ts` and `UI/api/types.ts`. Send the document as an unmodified string
- [X] T109 [US6] Build `UI/recipes/RecipePreview.tsx` and `UI/recipes/StepDescription.tsx`: **Verified · name**, source of trust and translated plain-language steps
- [X] T110 [US6] Build `UI/recipes/RunCard.tsx` with countdowns, bundle state, **Stop now** and **Create share link**, using the dialog from T092. Say so when the answering replica is not applying a level
- [X] T111 [US6] Build `UI/recipes/RecipesPage.tsx`, and add `/admin/support/recipes` and `/admin/support/server/recipes` to `public/app/routes/routes.tsx` and the tabs in `UI/SupportCenterPage.tsx`

**Checkpoint**: Recipes from instance-trusted publishers work end to end

---

## Phase 9: User Story 7 - Trust an internal support team's recipes (Priority: P3)

**Goal**: Org admins trust a publisher for their own org, without gaining control of server log levels.

**Independent Test**: Add one key in two orgs and not in a third. Recipes verify only in the first two and cannot change log levels ([quickstart scenario 8](quickstart.md#8-publishers-us7)).

### Backend (PR B6)

- [X] T112 [P] [US7] Write tests in `SB/recipe/names_test.go`: case, spacing, separators, NFKC, look-alike characters, mixed scripts, and clashes with built-in, configured and org names
- [X] T113 [US7] Implement name normalisation in `SB/recipe/names.go` per R13, producing `support_publisher.name_normalized` as defined in `data-model.md`
- [X] T114 [P] [US7] Write `TestIntegration*` tests in `SB/recipe/org_publishers_test.go`: the same key in two orgs, no trust in a third org or on the server page, log-level steps refused with `logLevelNotTrusted`, the instance publisher winning a later clash, and removal leaving an active run untouched but refusing new recipes
- [X] T115 [US7] Implement org publishers in `SB/recipe/org_publishers.go` behind the interface from T099. Compute the key identifier on the server. Follow the definitions in `data-model.md` for `support_publisher.org_id`, `support_publisher.name`, `support_publisher.key_id` and `support_publisher.public_key`
- [X] T116 [US7] Implement the publisher routes in `SB/publisher_api.go` per [rest-api.md](contracts/rest-api.md#publishers-apisupportpublishers), with audit entries. Test in `SB/publisher_api_test.go` that instance publishers cannot be altered and another org's entry is not found

### Frontend (PR F3)

- [X] T117 [P] [US7] Write tests in `UI/publishers/PublishersPage.test.tsx`: sources labelled, only org entries removable, name and key errors shown, and the page hidden without permission
- [X] T118 [US7] Build `UI/publishers/PublishersPage.tsx`, add its endpoints to `UI/api/supportCenterApi.ts`, and add `/admin/support/publishers` to `public/app/routes/routes.tsx` and the tab in `UI/SupportCenterPage.tsx`

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Statistics, documentation and validation across stories

- [X] T119 [P] Report the usage statistics of FR-053 from `support_usage_counter.name` and `support_usage_counter.value`, as defined in `data-model.md`, in `SB/usagestats.go`. Keep `stats.bundles.count`. Check in `SB/usagestats_test.go` that every counter is incremented by its action
- [X] T120 [P] Write a test in `SB/invariants_test.go` that walks all registered toggle-on routes and fails if one that takes a bundle, share, run or publisher identifier has no cross-org case (SC-006)
- [X] T121 [P] Write the Playwright test `e2e-playwright/various-suite/support-center.spec.ts`: create, view, share, open signed out, revoke, and an accessibility check of each page. Use the selectors from T035, and enable the toggle for this test
  - The spec passes against a local server with the toggle on; the browser ran in the Playwright container image because the host lacks its system libraries
- [X] T122 [P] Run `make i18n-extract` for the new UI text and commit `public/locales/en-US/grafana.json`
- [X] T123 [P] Write the user guide in `docs/sources/troubleshooting/support-center/index.md` (follow `docs/AGENTS.md`): bundles, what is masked and what is not, sharing, recipes, publishers, usable logger names, and which gaps in org logs are expected
- [X] T124 [P] Document settings in `docs/sources/setup-grafana/configure-grafana/_index.md`, including MySQL `max_allowed_packet`, private endpoint allow-listing, proxy-only DNS, and reverse proxies that log share links
- [X] T125 [P] Document the new actions and roles in `docs/sources/administration/roles-and-permissions/access-control/custom-role-actions-scopes/index.md` and `docs/sources/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/index.md`
- [X] T126 [P] Write the upgrade notes in `docs/sources/upgrade-guide/upgrade-v13/upgrade-v13.5/index.md`: new default access for org admins, changed result for individually granted bundle roles, moved page, and bundles hidden when the toggle is turned off
- [X] T127 Run the automated checks in [quickstart.md](quickstart.md#automated-checks), including the PostgreSQL and MySQL suites, `make lint-go`, `pnpm lint` and `pnpm typecheck`, and fix what they find
  - Still failing: `TestOSSMigrationIDsGolden`, until T009 is done. The Gitea based tests under `pkg/tests/apis/provisioning` and, on PostgreSQL, `TestIntegrationListFiles` fail in the same way without this feature on the machine used
- [X] T128 Walk through all nine scenarios in [quickstart.md](quickstart.md#scenarios), including two replicas and toggle off, and correct `specs/001-support-center/quickstart.md` where it does not match
  - Loki could not be checked as a separate-process data source because its plugin is not bundled. Traces were checked by the test in `SB/share_api_test.go`, not on the running server

---

## External dependencies

These need people outside this repository. They are not tasks here.

| Item | Needed for | If missing |
|---|---|---|
| Grafana Labs Support public key | Release of US6 | T099 ships without a built-in publisher. Testing uses configured keys. |
| Confirmed recipe step field names | Start of T097 | Build with the names in [recipe.md](contracts/recipe.md). A later change breaks recipes already signed. |
| Plugin SDK recording for `CheckHealth` | Full recordings in US3 | Separate-process plugins report `not_recorded`. Nothing here is blocked. |
| Confirmation of spec decisions D-1 to D-10 | The affected story | Build as the spec states. |

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup (T001–T004)
  └─ Foundational (T005–T021)
       └─ US1 (P1)
            ├─ US2 (P1)
            ├─ US3 (P1) ──────────────┐
            └─ US5 (P2) ── US4 (P2) ──┤
                                      └─ US6 (P2) ── US7 (P3)
Polish: after the stories being released
```

### User Story Dependencies

- **US1**: Foundational only.
- **US2**: US1, whose handlers and pages it extends.
- **US3**: US1 for the build pipeline and the create form. The logging, recording and address policy tasks (T047 to T064) can start right after Foundational.
- **US5**: US1. The recording and summary views can be built against sample files before US3 is done.
- **US4**: US5 for the file handlers and viewer. T081 and T082 have no dependency and must be merged before the share routes.
- **US6**: US3 for log capture and connectivity, and US4 for **Create share link**. T095 to T099 can start right after Foundational.
- **US7**: US6 for verification and the publisher interface.

### Within Each User Story

- Write the tests and see them fail, then implement.
- Store, then service, then handlers, then frontend.
- Backend is merged before the frontend that uses it.

### Files touched by several tasks

Do not work on these in parallel: `SB/service.go`, `SB/api.go`, `SB/api_v2.go`, `SB/build.go`, `SB/models.go`, `UI/api/supportCenterApi.ts`, `UI/bundles/BundleListPage.tsx`, `public/app/routes/routes.tsx`. Where a [P] task shares one of them with another story, the marker applies only within its own story.

---

## Parallel Examples

```text
Foundational: T010, T013, T015, T017 (tests), T020 and T021. Not T011 with T019: both edit models.go
US1:          T022, T023, T024 (tests), then T025 and T026; T034 and T035
US2:          T041 and T044 (tests)
US3:          three tracks: log excerpt T047–T052, recording T053–T057, connectivity T058–T065
US5:          T070 with T073–T078, once the file format is fixed
US4:          T081, T083, T085, T087 (tests and helper); T090 and T091
US6:          T095, T097, T099, T100, T102, T105, T107
US7:          T112, T114, T117
Polish:       T119–T126
```

---

## Implementation Strategy

### MVP First (US1 to US3)

1. Complete Setup and Foundational.
2. Complete US1 and check isolation with two orgs. Keep the toggle off outside development.
3. Complete US2 and check that existing scripts and bundles still work.
4. Complete US3. **Stop and validate** with quickstart scenarios 1 to 4.
5. The toggle may now be enabled for org admins on test instances.

US1 alone is not releasable: it lacks the connectivity check and the log excerpt that make a first bundle sufficient.

### Incremental Delivery

1. MVP: org bundles with connectivity and logs (B1 to B4, F1).
2. Add US5 and US4: view and share (B5, F2).
3. Add US6 and US7: recipes and publishers (B6, F3).
4. Documentation ships alongside each step.

### Parallel Team Strategy

After Foundational, one developer can take US1 and US2, a second the log excerpt and level overrides, and a third recording and connectivity. Frontend work starts when the US1 API is fixed.

---

## Notes

- Never commit backend and frontend changes in one PR. T002, whose generated files span both, goes with B1.
- Commit after each task or logical group. Pushing needs human approval, per `AGENTS.md`.
- Turning the toggle on by default in 13.5 and removing it at GA are separate changes.
