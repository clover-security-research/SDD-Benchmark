---

description: "Task list for Support Center"
---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R16), data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for new functionality, and plan.md has a Test strategy. Within a story, write its tests first and see them fail.

**Organization**: One phase per user story, in priority order. Each story lists backend before frontend, because the two are delivered as separate pull requests.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with the neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: the user story from spec.md
- "R4" and similar refer to research.md; "FR-001" and similar to spec.md
- `data-model.md: Table.field` means the canonical definition of that field; its constraints are not repeated here

## Path Conventions

- Paths are relative to the repository root.
- `IMPL` = `pkg/services/supportbundles/supportbundlesimpl`
- `UI` = `public/app/features/support-bundles`

## Rules for every task

- With `supportCenter` off, today's behaviour must not change. The only exception is the `kvstore` log change (T006).
- Business logic goes in services. Handlers bind, call the service and map errors.
- Go tests of expiry, timers, heartbeats and schedules use `testing/synctest`, not sleeps. Only tests that need the database matrix are named `TestIntegration*`.
- Frontend tests follow the `frontend-testing-strategy` skill. User-visible text goes through i18n. Use `useStyles2` and `@grafana/ui`.
- Run `make gen-go` after changing a service constructor.
- Do not run `git push` without explicit human approval.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin today's behaviour, then add the toggle.

- [X] T001 Before changing any code, record the toggle-off contract in `IMPL/api_test.go`: status, body and headers of the five current `/api/support-bundles` routes (including the redirect for a missing download and the 500s on delete), and the role grants from `FixedRoleRegistrations` for both `server_admin_only` values. These tests must keep passing in every later phase
- [X] T002 Register `supportCenter` in `pkg/services/featuremgmt/registry.go` (experimental, expression `false`, `Generate{LegacyGo: true, React: true}`, R3) and run `make gen-feature-toggles`; commit the regenerated files in `pkg/services/featuremgmt/`, `packages/grafana-data/src/types/featureToggles.gen.ts` and `packages/grafana-runtime/src/internal/openFeature/`
- [X] T003 [P] Add owners in `.github/CODEOWNERS` for new paths that no existing entry covers: `e2e-playwright/various-suite/support-center.spec.ts`, `e2e-playwright/unauthenticated/support-share.spec.ts` and `docs/sources/troubleshooting/support-center/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, storage, access check, masking, cleanup and records that every story uses (plan slice 0).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Settings and schema

- [X] T004 [P] Parse and validate all `[support_bundles]` settings from contracts/configuration.md in `pkg/setting/setting_support_bundles.go`, called from `pkg/setting/setting.go`, with tests in `pkg/setting/setting_support_bundles_test.go`. Cover the destination entry forms and `Display Name:base64key` entries. An invalid value returns an error that names the setting and stops startup
- [X] T005 [P] Document the new settings with their defaults in `conf/defaults.ini` and `conf/sample.ini`
- [X] T006 [P] Log the value length instead of the value in every debug line of `pkg/infra/kvstore/sql.go`, and test in `pkg/infra/kvstore/kvstore_test.go` that a stored value never appears in log output (R8)
- [X] T007 Create `pkg/services/sqlstore/migrations/support_center_mig.go` with the bundle tables and their indexes. Columns as defined in data-model.md: `support_bundle.id`, `support_bundle.uid`, `support_bundle.org_id`, `support_bundle.scope`, `support_bundle.state`, `support_bundle.creator_login`, `support_bundle.creator_id`, `support_bundle.collectors`, `support_bundle.connectivity_org_id`, `support_bundle.size`, `support_bundle.encrypted`, `support_bundle.recipe_run_id`, `support_bundle.builder`, `support_bundle.heartbeat_at`, `support_bundle.build_slot`, `support_bundle.stored_slot`, `support_bundle.created_at`, `support_bundle.expires_at`; and data-model.md: `support_bundle_chunk.id`, `support_bundle_chunk.bundle_uid`, `support_bundle_chunk.org_id`, `support_bundle_chunk.seq`, `support_bundle_chunk.data`
- [X] T008 Add the link and publisher tables with their indexes to `pkg/services/sqlstore/migrations/support_center_mig.go`. Columns as defined in data-model.md: `support_bundle_share.id`, `support_bundle_share.uid`, `support_bundle_share.bundle_uid`, `support_bundle_share.org_id`, `support_bundle_share.token_hash`, `support_bundle_share.label`, `support_bundle_share.slot`, `support_bundle_share.created_by`, `support_bundle_share.created_at`, `support_bundle_share.expires_at`, `support_bundle_share.revoked_at`, `support_bundle_share.download_count`, `support_bundle_share.last_download_at`; and data-model.md: `support_recipe_publisher.id`, `support_recipe_publisher.uid`, `support_recipe_publisher.org_id`, `support_recipe_publisher.key_id`, `support_recipe_publisher.fingerprint`, `support_recipe_publisher.public_key`, `support_recipe_publisher.display_name`, `support_recipe_publisher.name_key`, `support_recipe_publisher.created_by`, `support_recipe_publisher.created_at`
- [X] T009 Add the run and step tables with their indexes to `pkg/services/sqlstore/migrations/support_center_mig.go`. Columns as defined in data-model.md: `support_recipe_run.id`, `support_recipe_run.uid`, `support_recipe_run.org_id`, `support_recipe_run.recipe_id`, `support_recipe_run.title`, `support_recipe_run.active_key`, `support_recipe_run.publisher_source`, `support_recipe_run.publisher_fingerprint`, `support_recipe_run.publisher_name`, `support_recipe_run.applied_by`, `support_recipe_run.applied_by_id`, `support_recipe_run.state`, `support_recipe_run.bundle_uid`, `support_recipe_run.applied_at`, `support_recipe_run.finished_at`; and data-model.md: `support_recipe_step.id`, `support_recipe_step.run_id`, `support_recipe_step.org_id`, `support_recipe_step.idx`, `support_recipe_step.type`, `support_recipe_step.state`, `support_recipe_step.params`, `support_recipe_step.logger`, `support_recipe_step.level`, `support_recipe_step.due_at`, `support_recipe_step.started_at`, `support_recipe_step.ends_at`, `support_recipe_step.reason`
- [ ] T010 Call the new migrations last in `AddMigration` in `pkg/services/sqlstore/migrations/migrations.go`, then regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with the command in `migration_ids_golden_test.go`. Only added lines at the end are acceptable. Flag the schema change for human review in the pull request
  - **Open, needs a human**: the migrations are registered, but the golden file was not regenerated. The committed `contribute/backend/database.md` and `migration_ids_golden_test.go` reserve that command for a person. `TestOSSMigrationIDsGolden` fails until someone runs `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`

### Bundle model, store and access

- [X] T011 [P] Extend `pkg/services/supportbundles/interface.go` with the bundle's new fields, and with `CollectRequest`, `Collector.Scope` and `Collector.CollectFn` as defined in data-model.md: `Collector.Scope`, `Collector.CollectFn`. Existing collectors must compile unchanged
- [X] T012 Add filtering by scope, including always-included collectors, and a fixed collector order to `pkg/services/supportbundles/bundleregistry/service.go`; test in `service_test.go` that an undeclared scope is instance-wide (depends on T011)
- [X] T013 [P] Write `TestIntegration*` tests in `IMPL/sqlstore_test.go`: simultaneous creation yields one build per org, a 21st stored bundle is refused, instance-wide bundles are exempt, each state transition is conditional, a late builder cannot revive a bundle, expired bundles read as missing before cleanup, and a multi-chunk archive round-trips
- [X] T014 Implement the bundle and chunk store in `IMPL/sqlstore.go`: create, list, get, stream, heartbeat, finish, fail and delete. Follow the rules and states in data-model.md for `support_bundle.build_slot`, `support_bundle.stored_slot`, `support_bundle.state`, `support_bundle.heartbeat_at`, `support_bundle.expires_at` and `support_bundle_chunk.data`. Org callers' queries include the org ID. The availability condition takes active links into account (depends on T007, T008, T011)
- [X] T015 [P] Write a table test in `IMPL/access_test.go` covering each caller type (server admin, instance access through `server_admin_only = false`, org admin of the same org, org admin of another org, Editor) against org-scoped and instance-wide items, with `org_bundles_enabled` on and off (R2)
- [X] T016 Implement scope selection and `authorizeBundle` in `IMPL/access.go` per R2, written so that links, publishers and runs can use the same rules. A refusal returns the same error value as a missing row (depends on T014)
- [X] T017 Add the `support.bundles:share` and `support.publishers:write` actions, the publisher writer role and the grants from contracts/configuration.md to `IMPL/models.go`. With the toggle off or `org_bundles_enabled` off, grants match T001; test in `IMPL/models_test.go`

### Masking

- [X] T018 [P] Write tests in `pkg/services/supportbundles/redact/redact_test.go`: nested JSON keys, logfmt and JSON log lines, authorization values, credentials in URLs, everything `setting.RedactedValue` masks today, malformed input, and a panic that drops the file
- [X] T019 Implement layer 1 of R6 in `pkg/services/supportbundles/redact/redact.go`, applied by file name and content and returning either the masked file or an omission reason

### Service, records and background work

- [X] T020 [P] Add the two metrics from contracts/configuration.md in `IMPL/metrics.go`, with the full name in `Name` and an injected `prometheus.Registerer`. Read `contribute/backend/instrumentation.md` first; test in `IMPL/metrics_test.go`
- [X] T021 [P] Add the audit helper in `IMPL/audit.go` with the fixed events and fields from contracts/configuration.md and logger `supportbundle.audit`. Values are key-value pairs only. Test in `IMPL/audit_test.go` that control characters cannot forge a line
- [X] T022 [P] Add best-effort usage counters in `IMPL/usage_stats.go` using the `supportbundlestats` namespace and the names in contracts/configuration.md, with unknown collectors counted as `other`; test in `IMPL/usage_stats_test.go`
- [X] T023 Wire settings, store, access, masking, metrics, audit and usage statistics into `IMPL/service.go`. Add `active(ctx)`, which is true only when the toggle was on at startup and is on now (R3). While it is off, use the current code path. If the toggle was turned off at runtime, original routes additionally require instance access and new routes return 404. Run `make gen-go` (depends on T004, T017, T016, T019, T020, T021, T022)
- [X] T024 Define typed service errors with `messageId` and their mapping to the statuses in contracts/rest-api.md, in `IMPL/errors.go`, with a test in `IMPL/errors_test.go` that "missing" and "not allowed" give identical responses
- [X] T025 Implement recurring work in `IMPL/cleanup.go`, started from `Run` in `IMPL/service.go`: fail abandoned builds every minute, and remove expired bundles, links and 30-day-old runs every 10 minutes. A bundle is deleted only when no active link exists. With the toggle off, keep today's loop and only remove expired rows from the new tables. Test recurrence with `synctest` in `IMPL/cleanup_test.go` (depends on T023)
- [X] T026 Register one `orgdelete.Renderer` for each of the six tables in `IMPL/org_delete.go` (R16), with a `TestIntegration*` test in `IMPL/org_delete_test.go` that deleting an org removes only its rows and that a running build then discards its result (depends on T023)
- [X] T027 Add the `supportCenter` object from contracts/configuration.md to `pkg/api/dtos/frontend_settings.go` and `pkg/api/frontendsettings/frontendsettings.go`, tested in `frontendsettings_test.go`; omit it while the feature is off

### Frontend base

- [X] T028 [P] Add the `supportCenter` settings type to `packages/grafana-data/src/types/config.ts` and `packages/grafana-runtime/src/config.ts`, the new actions to `public/app/types/accessControl.ts`, and the API types from contracts/rest-api.md to `public/app/types/supportBundles.ts` without changing the existing ones
- [X] T029 Create the RTK Query API with tags for bundles, runs, publishers and log levels in `UI/api/supportCenterApi.ts`, and register it in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts` (depends on T028)

**Checkpoint**: With the toggle off, T001 still passes. With it on, the store, access check and masking are tested and ready to use.

---

## Phase 3: User Story 1 - Org admin creates a bundle for their own org (Priority: P1) 🎯 MVP

**Goal**: An org admin creates, lists, downloads and deletes bundles for their org, with a server log excerpt, and never sees another org's data.

**Independent Test**: quickstart.md Scenario 1: with two orgs, create and download a default bundle as an admin of org A. It has the expected files and nothing from org B.

### Tests for User Story 1

- [X] T030 [P] [US1] Write tests for the active feature in `IMPL/api_support_center_test.go`: list, create, collectors, download and delete, by role and by org. Include default scope selection, `settings` refused in an org-scoped request with no bundle created, 409 at the limits and when deleting a pending bundle, and identical responses for another org's identifier and an invented one
- [X] T031 [P] [US1] Write tests in `pkg/infra/log/recent_test.go` and `pkg/infra/log/attribution_test.go`: line, count and total-size limits, long lines, concurrent writes under `-race`, attribution from context only, conflicting attributions meaning no org, and unchanged console and file output
- [X] T032 [P] [US1] Write builder tests in `IMPL/service_bundle_support_center_test.go`: a failing or panicking collector, a masking failure, manifest content, encryption, the 20-minute timeout, heartbeats, and the creator switching orgs during a build

### Backend for User Story 1

- [X] T033 [P] [US1] Implement `WithOrgAttribution` and its contextual provider in `pkg/infra/log/attribution.go` (R7)
- [X] T034 [P] [US1] Implement the bounded line buffer in `pkg/infra/log/recent.go`, limited as in data-model.md "Log line in memory" and "Limits"
- [X] T035 [US1] Feed the buffer from `pkg/infra/log/composite_logger.go` with lines that at least one handler accepts, and strip the attribution pair before calling handlers. Connect it in `pkg/infra/log/log.go` so the buffer exists only when enabled (depends on T033, T034)
- [X] T036 [P] [US1] Set org attribution on the request context and `ReqContext.Logger` once the user is known, in `pkg/services/contexthandler/contexthandler.go`, with a test in `contexthandler_test.go` (depends on T035)
- [X] T037 [P] [US1] Set org attribution in `WithRuleKey` in `pkg/services/ngalert/models/alert_rule.go`, with a test in `alert_rule_test.go` (depends on T035)
- [X] T038 [US1] Implement the always-included `server-logs` collector in `IMPL/log_collector.go` with the header from contracts/bundle-files.md. Filter by org only for org-scoped bundles when the instance has more than one org, counted at build time; test in `IMPL/log_collector_test.go`. Enable the buffer at startup only when the feature is active (depends on T035)
- [X] T039 [P] [US1] In `IMPL/collectors.go`, add `instance_name` to `basic.json`, and give the `plugins` collector org scope and a `CollectFn` that returns only the bundle org's settings in org-scoped bundles. Instance-wide and toggle-off output stays as today
- [X] T040 [P] [US1] Give `folder-stats` org scope and a `CollectFn` limited to the bundle's org in `pkg/services/folder/folderimpl/folder.go`, keeping instance-wide output unchanged; test in `folder_test.go`
- [X] T041 [P] [US1] Implement `manifest.json` in `IMPL/manifest.go` per contracts/bundle-files.md, using fixed reason codes only
- [X] T042 [US1] Build bundles in `IMPL/service_bundle.go` as in plan.md "Building a bundle": a fresh context with trace, org attribution and a requester copy without an ID token; heartbeat; panic isolation per collector; masking of every file; compression, optional encryption and chunked writing; conditional completion; and the duration metric. Leave the toggle-off path alone (depends on T038, T041, T023)
- [X] T043 [US1] Implement create, list, get, stream and delete for the active feature in `IMPL/service.go`, with scope choice, collector validation, ownership checks, audit lines and usage counts (depends on T042, T024)
- [X] T044 [US1] Serve the active-feature versions of the five bundle routes in `IMPL/api.go` per contracts/rest-api.md, streaming downloads and taking the file extension from the bundle's own `encrypted` value. Register the `/admin/support` page routes (depends on T043)
- [X] T045 [US1] Add **Support** under Administration in `pkg/services/navtree/navtreeimpl/admin.go` with the access rule from contracts/configuration.md, tested in `navtree_test.go`

### Frontend for User Story 1

- [X] T046 [P] [US1] Add the matching entry in `public/app/core/navtree/sections/admin.navEntry.ts`, titles in `public/app/core/utils/navBarItem-translations.ts`, and tests in `public/app/core/navtree/buildNavTree.test.ts`
- [X] T047 [P] [US1] Build the bundle list in `UI/bundles/BundleList.tsx`: newest first, with state, creator, size, expiry, share status, download and delete. Poll only while a bundle is pending. Explain a reached limit. Test in `UI/bundles/BundleList.test.tsx`
- [X] T048 [P] [US1] Build the create form in `UI/bundles/CreateBundleForm.tsx`: collectors for the given scope, always-included ones shown as not removable, and the masking warning (FR-031). Test in `UI/bundles/CreateBundleForm.test.tsx`
- [X] T049 [US1] Build the tabbed org page in `UI/pages/OrgSupportPage.tsx` and add the `/admin/support` route, only when the feature is active, in `public/app/routes/routes.tsx`. No deprecation notice (FR-065). Test loading, empty, error and access-denied states in `UI/pages/OrgSupportPage.test.tsx` (depends on T047, T048)

**Checkpoint**: Org admins can create and download bundles for their own org. This is the MVP.

---

## Phase 4: User Story 2 - Prove what Grafana can reach (Priority: P1)

**Goal**: Bundles show the result of every data source and extra endpoint check, with masked recordings.

**Independent Test**: quickstart.md Scenario 2: with one working and one failing data source and one endpoint, check the summary and recordings, and find none of the configured credentials.

**⚠️ Security**: needs a named reviewer (plan.md, Security review points). Do not enable without T019 and T056.

### Tests for User Story 2

- [X] T050 [P] [US2] Write recorder tests in `pkg/infra/httpclient/exchangerecorder/recorder_test.go`: headers added by basic auth, custom headers and SigV4 are seen; concurrent traffic is not recorded; bodies stream; connection failures and TLS chains are recorded; the 500-exchange limit is stated
- [X] T051 [P] [US2] Write recording masking tests in `pkg/services/supportbundles/redact/recording_test.go`: a unique secret per authentication method in every encoding listed in R6, token exchanges, redirects and referrers, a secret across the 64 KB cut, compressed and binary bodies, short secrets, and error messages
- [X] T052 [P] [US2] Write destination tests in `pkg/services/supportbundles/connectivity/guard_test.go`: every blocked range in every IPv4 and IPv6 spelling, a rebinding resolver, redirects to blocked addresses, deny over allow, the data source proxy allowlist, and the proxy path including names that cannot be resolved locally. Assert that the destination receives no request
- [X] T053 [P] [US2] Write collector tests in `pkg/services/supportbundles/connectivity/collector_test.go`: each status and `unavailable` reason in contracts/bundle-files.md, data sources the creator may not query, no data sources, and the 60-second limit under `synctest`

### Backend for User Story 2

- [X] T054 [P] [US2] Implement the context-activated recorder and its middleware in `pkg/infra/httpclient/exchangerecorder/recorder.go` per R4, keeping bodies up to 64 KB plus the longest known secret form
- [X] T055 [US2] Install the recorder middleware last, after SigV4, in `pkg/infra/httpclient/httpclientprovider/http_client_provider.go` and update `http_client_provider_test.go` (depends on T054)
- [X] T056 [P] [US2] Implement layer 2 of R6 in `pkg/services/supportbundles/redact/recording.go`: header allow list, URL parameters, body fields, known-secret replacement, then cutting. Report the names of masked items
- [X] T057 [P] [US2] Implement destination rules and the two guarded transports in `pkg/services/supportbundles/connectivity/guard.go`, following the evaluation order in R5 and checking the address actually connected to
- [X] T058 [US2] Write masked HAR 1.2 output with the underscore fields from contracts/bundle-files.md in `pkg/services/supportbundles/connectivity/har.go` (depends on T054, T056)
- [X] T059 [US2] Implement endpoint validation and checks in `pkg/services/supportbundles/connectivity/endpoints.go`: own redirect loop, 15-second limit, nothing carried between hops, and a blocked result that reveals no details (depends on T057, T058)
- [X] T060 [US2] Implement data source checks in `pkg/services/supportbundles/connectivity/datasources.go` per R4: selection by `datasources:query` and the guardian, the request validator, `CheckHealth` in a fresh context, collection of the data source's secrets for masking, and the not-checkable and not-recordable cases (depends on T058)
- [X] T061 [US2] Implement the `connectivity` collector in `pkg/services/supportbundles/connectivity/collector.go`: 10 checks at a time, 60 seconds in total, `summary.json` and one recording per check. Instance-wide bundles use and name the org the admin was in (depends on T059, T060)
- [X] T062 [US2] Accept and validate the `connectivity` options in `IMPL/api.go` and `IMPL/service.go`, store the checked org as defined in data-model.md: `support_bundle.connectivity_org_id`, and register the collector. A rejected endpoint names the problem; a data source UID the caller cannot query is rejected without saying whether it exists. Never store or log submitted URLs. Run `make gen-go` (depends on T061, T044)
- [X] T063 [US2] Add an end-to-end secret sweep in `IMPL/secrets_test.go`: seed a unique secret per authentication method and proxy setting, build a bundle, and search every file and the captured server log in all encodings (SC-006) (depends on T062)

### Frontend for User Story 2

- [X] T064 [US2] Add data source selection and up to `maxEndpoints` endpoint URLs in `UI/bundles/ConnectivityOptions.tsx`, used by `UI/bundles/CreateBundleForm.tsx`, showing server validation messages and the org being checked. Test in `UI/bundles/ConnectivityOptions.test.tsx`

**Checkpoint**: Bundles prove what Grafana can reach, and contain no credentials.

---

## Phase 5: User Story 3 - Review a bundle in the browser before sharing (Priority: P2)

**Goal**: Every file in a finished unencrypted bundle can be read safely in Grafana.

**Independent Test**: quickstart.md Scenario 3: open each file type, compare it with the archive, and confirm that recorded HTML does not run.

### Tests for User Story 3

- [X] T065 [P] [US3] Write tests in `IMPL/files_test.go`: listing and `kind`, exact security headers, paths not in the bundle and traversal attempts, 409 for encrypted bundles, and other orgs' bundles treated as missing
- [X] T066 [P] [US3] Write `UI/viewer/curl.test.ts` for the rules in R13, including a property test that parses the output with a real shell: one `curl` command, arguments unchanged, whatever the URL, headers, method or body

### Backend for User Story 3

- [X] T067 [US3] Implement listing and streaming of single files from the stored archive in `IMPL/files.go`, matching names against the archive index only (R13)
- [X] T068 [US3] Add `/files` and `/files/*` with the headers from contracts/rest-api.md to `IMPL/api.go`, and the `/admin/support/bundles/:uid` page route (depends on T067)

### Frontend for User Story 3

- [X] T069 [P] [US3] Implement the pure `toCurl` function in `UI/viewer/curl.ts` per R13, returning notes for omitted headers and incomplete bodies
- [X] T070 [P] [US3] Build the virtualized text view for JSON and logs in `UI/viewer/TextFileView.tsx`, with a test in `TextFileView.test.tsx`
- [X] T071 [P] [US3] Build the connectivity table, with plain-language reasons for missing values, in `UI/viewer/ConnectivitySummaryView.tsx`, with a test in `ConnectivitySummaryView.test.tsx`
- [X] T072 [US3] Build the request list and detail pane with **Copy as cURL** in `UI/viewer/RecordingView.tsx`, showing masked, cut and omitted markers and stating that the command is for POSIX shells. Test in `RecordingView.test.tsx` that recorded HTML renders as text (depends on T069)
- [X] T073 [US3] Build `UI/viewer/BundleViewer.tsx`, which takes its file source as a prop so the share page can reuse it, with a fallback to plain text when a file cannot be parsed. Test in `BundleViewer.test.tsx` (depends on T070, T071, T072)
- [X] T074 [US3] Add `UI/pages/BundleViewerPage.tsx` and its route in `public/app/routes/routes.tsx`. In `UI/bundles/BundleList.tsx`, link finished bundles to the viewer with the masking warning, and offer only download for encrypted ones, with the reason (depends on T073)

**Checkpoint**: People can review a bundle before sending it.

---

## Phase 6: User Story 4 - Share a bundle by link (Priority: P2)

**Goal**: Someone without an account can read or download one bundle through a link that expires and can be revoked.

**Independent Test**: quickstart.md Scenario 4: create a link, use it signed out, revoke it, and confirm it stops working.

**⚠️ Security**: needs a named reviewer. Do not enable without token redaction (T078 to T085).

### Tests for User Story 4

- [X] T075 [P] [US4] Write `TestIntegration*` tests in `IMPL/shares_test.go`: at most 3 active links under simultaneous requests, slot reuse after expiry, cleanup racing link creation, bundle retention until the last link ends, atomic download count, and expiry unaffected by downloads
- [X] T076 [P] [US4] Write tests in `IMPL/share_api_test.go`: byte-identical 404s for malformed, unknown, expired, revoked, disabled and not-ready links; share headers on every response; no creator, org or label; no extra rights for a signed-in visitor; 429; and links failing as soon as the toggle turns off
- [X] T077 [P] [US4] Write tests in `pkg/middleware/safe_path_test.go` and `IMPL/token_leak_test.go`: encoded path variants, and no token in captured logs (including `Referer`), spans, metrics or errors after link requests

### Backend for User Story 4

- [X] T078 [P] [US4] Implement `SafeRequestPath` and `SafeRequestURI` in `pkg/middleware/safe_path.go` (R11). If `loggermw` or `authn` cannot import `pkg/middleware` without a cycle, put the helper in a small leaf package that all four callers use
- [X] T079 [US4] Use the helper in `pkg/middleware/request_tracing.go`, `pkg/middleware/gziper.go`, `pkg/middleware/loggermw/logger.go` and `pkg/services/authn/clients/render.go`, extending their tests (depends on T078)
- [X] T080 [US4] Implement links in `IMPL/shares.go` per R12, following the rules in data-model.md for `support_bundle_share.bundle_uid`, `support_bundle_share.token_hash`, `support_bundle_share.label`, `support_bundle_share.slot`, `support_bundle_share.expires_at`, `support_bundle_share.revoked_at` and `support_bundle_share.download_count`. Creation updates the bundle row in the same transaction; deleting a bundle deletes its links
- [X] T081 [P] [US4] Implement the per-address, shared and concurrent-archive limits from R12 in `IMPL/ratelimit.go`, with a `synctest` test in `IMPL/ratelimit_test.go`
- [X] T082 [US4] Add the signed-in link routes to `IMPL/api.go`, and the public page and API routes to `IMPL/share_api.go`, with one fixed 404, the required headers, rate limits before any database call, audit lines, usage counts and the download metric. Include links and the effective expiry in the bundle list (depends on T080, T081, T079, T067)
- [X] T083 [P] [US4] Render the share page without the tag manager block, using `pkg/api/index.go`, `pkg/api/dtos/index.go` and `public/views/index.html`, tested in `pkg/api/index_test.go`
- [X] T084 [P] [US4] Send the share page headers from `pkg/services/frontend/frontend_service.go`, tested in `frontend_service_test.go`

### Frontend for User Story 4

- [X] T085 [P] [US4] On `/support/shared/*`, including under a sub-path, register no telemetry backends in `public/app/core/services/echo/init.ts` and skip plugin preloading in `public/app/app.ts`, with a test in `public/app/core/services/echo/init.test.ts`
- [X] T086 [P] [US4] Build `UI/bundles/ShareDrawer.tsx`: optional label, link shown once with copy, the warnings that anyone holding the link can read the bundle and that masking may miss values, a link to the viewer, existing links with their usage, and **Revoke**. Open it from `UI/bundles/BundleList.tsx`. Test in `ShareDrawer.test.tsx`
- [X] T087 [US4] Build the chromeless `UI/pages/SharedBundlePage.tsx` with the reused viewer, download, expiry and one message for every invalid link, and add its route to `public/app/routes/routes.tsx`. No links into the rest of Grafana. Test in `SharedBundlePage.test.tsx` (depends on T085)

**Checkpoint**: Support can open a bundle without an account, and the token is in no log or telemetry.

---

## Phase 7: User Story 5 - Apply a signed diagnostic recipe (Priority: P2)

**Goal**: An admin verifies and applies a signed recipe. Log levels rise on every replica and return by themselves.

**Independent Test**: quickstart.md Scenarios 5 and 6: with an operator-added test key, verify, apply, see debug output, then confirm levels return at the end time and after **Stop now**.

**⚠️ Security**: needs a named reviewer. Never compile in a test key.

### Tests for User Story 5

- [X] T088 [P] [US5] Create the signing helper in `pkg/services/supportbundles/recipes/recipestest/sign.go`, usable from tests and to prepare recipes for quickstart.md
- [X] T089 [US5] Write tests in `pkg/services/supportbundles/recipes/verify_test.go`: RFC 8785 vectors, every refusal reason in contracts/recipe-format.md and their order, duplicate fields at each level, every limit, a matching key identifier with a different key, and log-level steps by publisher source (depends on T088)
- [X] T090 [P] [US5] Write tests in `pkg/infra/log/overrides_test.go`: the most detailed level wins, a logger never becomes quieter, child loggers and loggers registered later follow, and configured levels return
- [X] T091 [P] [US5] Write tests in `pkg/services/supportbundles/recipes/runs_test.go`: `TestIntegration*` for one running copy per org and for exactly-once delayed bundles with several schedulers; `synctest` for timers, overlapping recipes, an unreachable database, restart, stop, and access lost before a delayed step

### Backend for User Story 5

- [X] T092 [P] [US5] Make configured levels comparable in `pkg/infra/log/log.go` and `pkg/infra/log/composite_logger.go`, and implement `SetLevelOverrides` in `pkg/infra/log/overrides.go` (R8)
- [X] T093 [P] [US5] Implement publisher resolution in `pkg/services/supportbundles/recipes/publishers.go`: an empty built-in list until Grafana Labs Support supplies its key, operator keys from settings, and an interface for org keys. Key parsing and identifiers follow R10; fields and lookup order follow "Publisher (resolved)" in data-model.md
- [X] T094 [US5] Implement strict parsing, canonicalisation, signature check, rules and blockers in one function in `pkg/services/supportbundles/recipes/verify.go`, per contracts/recipe-format.md (depends on T093)
- [X] T095 [US5] Implement the run and step store in `pkg/services/supportbundles/recipes/store.go`, with the states and rules in data-model.md for `support_recipe_run.active_key`, `support_recipe_run.publisher_source`, `support_recipe_run.state`, `support_recipe_run.bundle_uid`, `support_recipe_step.type`, `support_recipe_step.state`, `support_recipe_step.params`, `support_recipe_step.due_at`, `support_recipe_step.ends_at` and `support_recipe_step.reason`. For runs from the server page, add the admin's current org to `support_recipe_step.params` of the bundle step (see Decisions)
- [X] T096 [US5] Implement apply and stop in `pkg/services/supportbundles/recipes/runs.go`. Apply calls the function from T094 on the submitted document, checks permissions, and creates the run, steps and optional link in one transaction. Stop cancels steps and revokes the link of a bundle that will not be built. Define here the small interface for creating bundles and links (depends on T094, T095, T080)
- [X] T097 [US5] Implement level synchronisation in `pkg/services/supportbundles/recipes/levelsync.go` per R9: 10-second polling with jitter, a local timer per change, steps from before this process started ignored, and one audit line per ended change across replicas (depends on T092, T095)
- [X] T098 [US5] Implement delayed bundle steps in `pkg/services/supportbundles/recipes/scheduler.go`: claim the step and insert the bundle in one transaction, resolve the person again and re-check membership and permissions (R16), and handle reached limits as in Decisions (depends on T096)
- [X] T099 [US5] Connect recipes to the bundle service, background loops, audit and usage statistics in `IMPL/service.go`, using the interface from T096 to avoid an import cycle. Run `make gen-go` (depends on T097, T098)
- [X] T100 [US5] Add the verify, apply, stop and runs routes in `IMPL/recipes_api.go` and the `/admin/support/recipes` page route, per contracts/rest-api.md. Cover roles, orgs, scope, the share permission and `shareUrl` returned only once in `IMPL/recipes_api_test.go` (depends on T099)

### Frontend for User Story 5

- [X] T101 [P] [US5] Build paste or upload, and the review with publisher, source, plain-language steps, whole-server notice, warnings, blockers and refusal reasons, in `UI/recipes/RecipeReview.tsx`. **Apply** is available only for the exact text that was verified. Test in `RecipeReview.test.tsx`
- [X] T102 [P] [US5] Build `UI/recipes/RunStatusCard.tsx`: step states, countdowns, **Stop now**, the link shown once with the note that it opens when the bundle is ready, and the restart note. Test in `RunStatusCard.test.tsx`
- [X] T103 [US5] Combine them in `UI/recipes/RecipesTab.tsx`, which takes the scope as a prop, add it as a tab of `UI/pages/OrgSupportPage.tsx`, and add the route to `public/app/routes/routes.tsx`. Test in `RecipesTab.test.tsx` (depends on T101, T102)

**Checkpoint**: Recipes from built-in or operator-added publishers work from end to end.

---

## Phase 8: User Story 6 - Trust an internal support team's key (Priority: P3)

**Goal**: An org admin adds a publisher's key, and that publisher's recipes are accepted in that org only.

**Independent Test**: Add a key in org A, verify a recipe signed with it there, and confirm the same recipe is refused in org B.

### Tests for User Story 6

- [X] T104 [P] [US6] Write tests in `pkg/services/supportbundles/recipes/publisher_store_test.go` and `IMPL/publishers_api_test.go`: the same key added by two orgs, no trust or hint in other orgs or on the server page, reuse of a built-in or operator name or key refused (including case, spacing and Unicode variants), log-level steps refused, and removal cancelling remaining steps

### Backend for User Story 6

- [X] T105 [US6] Implement org publishers in `pkg/services/supportbundles/recipes/publisher_store.go`, following the rules in data-model.md for `support_recipe_publisher.org_id`, `support_recipe_publisher.key_id`, `support_recipe_publisher.fingerprint`, `support_recipe_publisher.public_key`, `support_recipe_publisher.display_name` and `support_recipe_publisher.name_key`, and connect it to the resolver in `publishers.go`. Removal cancels that key's remaining steps in the org in the same transaction
- [X] T106 [US6] Add the publisher routes in `IMPL/publishers_api.go` per contracts/rest-api.md, with audit lines, and the `/admin/support/publishers` page route (depends on T105)

### Frontend for User Story 6

- [X] T107 [US6] Build `UI/publishers/PublishersTab.tsx` (list with source, add, remove with a warning about cancelled steps), and add it as a tab of `UI/pages/OrgSupportPage.tsx` with a route in `public/app/routes/routes.tsx`. Test in `PublishersTab.test.tsx`

**Checkpoint**: Internal support teams can publish recipes for the orgs that trust them.

---

## Phase 9: User Story 7 - Server admin keeps instance-wide bundles and oversight (Priority: P3)

**Goal**: Existing scripts and bundles keep working, and server admins can see and stop every log-level change.

**Independent Test**: quickstart.md Scenario 7, then apply a recipe as an org admin and stop it as server admin.

The bundle tasks need only US1 (plan slice 1) and can start right after it. The log-level tasks need US5.

### Tests for User Story 7

- [X] T108 [P] [US7] Write tests in `IMPL/compat_test.go`: a script sending only `collectors` as server admin; legacy bundles listed as instance-wide, downloadable and deletable, and hidden from org admins; expired legacy bundles removed; `server_admin_only = true` refusing org admins every instance-wide route; and bundles created with the toggle on hidden while it is off
- [X] T109 [P] [US7] Write tests in `IMPL/log_levels_api_test.go`: changes from several orgs listed with all fields, stopping one leaves the rest of its recipe running, and org admins refused

### Backend for User Story 7

- [X] T110 [US7] Implement the legacy adapter in `IMPL/legacy_store.go` over the existing `IMPL/store.go`: list, read, delete and expire as instance-wide, detecting encryption from the first bytes (R1). Use it from `IMPL/service.go` and `IMPL/cleanup.go`
- [X] T111 [US7] Move a legacy bundle into the new tables under the same identifier, in one transaction, when its first link is created, in `IMPL/legacy_store.go` and `IMPL/shares.go`, tested in `IMPL/legacy_store_test.go` (depends on T110, T080)
- [X] T112 [US7] Add the log-level list and stop routes in `IMPL/log_levels_api.go` per contracts/rest-api.md (depends on T099)
- [X] T113 [US7] Add the "Server admin" section `cfg/server` with **Support** in `pkg/services/navtree/models.go` and `pkg/services/navtree/navtreeimpl/admin.go`, removed when empty. Show the Help entry in `navtree.go` only with the feature off. Register the `/admin/server/support` page routes in `IMPL/api.go`. Test in `navtree_test.go`

### Frontend for User Story 7

- [X] T114 [P] [US7] Mirror the navigation changes in `public/app/core/navtree/constants.ts`, `sections/admin.navEntry.ts` and `sections/help.navEntry.ts`, and `public/app/core/utils/navBarItem-translations.ts`, with tests in `buildNavTree.test.ts`
- [X] T115 [P] [US7] Build `UI/recipes/LogLevelsTab.tsx` with org, recipe, publisher, person, end time and stop, with a test in `LogLevelsTab.test.tsx`
- [X] T116 [US7] Build `UI/pages/ServerSupportPage.tsx` from the existing list, form, recipes and log-level components with instance scope, showing org and scope per bundle and the org whose data sources are checked. Add its routes and the server viewer route in `public/app/routes/routes.tsx`. Test in `ServerSupportPage.test.tsx` (depends on T115)
- [X] T117 [US7] Make `/support-bundles` and `/support-bundles/create` in `public/app/routes/routes.tsx` show today's pages with the feature off, and otherwise redirect to the server page, or to the org page without instance access. Test in `UI/pages/LegacyRedirect.test.tsx` (depends on T116)

**Checkpoint**: All user stories work, and upgrades keep existing scripts and bundles working.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Release checks across all stories (plan slice 7).

- [X] T118 [P] Add a test in `IMPL/isolation_test.go` that calls every by-identifier route (bundles, files, links, runs, log levels, publishers) as an admin of another org and expects the "missing" response. Fail when a registered route is not in the table (SC-005)
- [X] T119 [P] Benchmark `FromContext` and `Log` with the buffer off and on in `pkg/infra/log/recent_bench_test.go`, comparing with the base commit. No measurable cost is acceptable with the toggle off
- [X] T120 Turn on `supportCenter` for end-to-end tests in `scripts/grafana-server/custom.ini`, and fix any navigation assumptions this breaks in `e2e-playwright/`
- [X] T121 [P] Write `e2e-playwright/various-suite/support-center.spec.ts`: create, view, share and revoke, and a recorded page with a script that does not run (depends on T120)
- [X] T122 [P] Write `e2e-playwright/unauthenticated/support-share.spec.ts`: open a link signed out, find a failing request, download, and assert that no telemetry or third-party request is made (depends on T120)
- [X] T123 [P] Write user and operator documentation in `docs/sources/troubleshooting/support-center/`, following `docs/AGENTS.md`: bundles, sharing, recipes, publisher trust, masking limits, endpoint restrictions, the residual risks in plan.md, the "Decisions to confirm" that affect operators, and how to turn org access off
- [X] T124 [P] Update the settings reference in `docs/sources/setup-grafana/configure-grafana/`, and roles and actions in `docs/sources/administration/roles-and-permissions/access-control/custom-role-actions-scopes/index.md` and `rbac-fixed-basic-role-definitions/index.md`
- [X] T125 Compare every audit event, field, metric and usage counter in contracts/configuration.md with what the code emits, and add the missing assertions to `IMPL/audit_test.go` and `IMPL/usage_stats_test.go`
- [X] T126 Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`; then run `pnpm typecheck`, `pnpm lint`, `pnpm prettier:check` and `make lint-go`, and fix what they report
- [X] T127 Run the automated checks in `specs/001-support-center/quickstart.md`, including the PostgreSQL and MySQL integration tests and `-race` for `pkg/infra/log`
- [X] T128 Run Scenarios 1–7 of `specs/001-support-center/quickstart.md` by hand, including two replicas, a default bundle with 20 data sources and 2 endpoints in under 1 minute (SC-001), and a bundle above 25 MB through a link (SC-007). Report any scenario that was not run
- [X] T129 Prepare a change summary per pull request, backend before frontend, listing the security review points in `specs/001-support-center/plan.md` that need a named reviewer, and wait for human approval before `git push`

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ──▶ Foundational ──▶ US1 ─┬─▶ US2
                                ├─▶ US3 ──▶ US4 ──▶ US5 ─┬─▶ US6
                                │                        └─▶ US7 (log levels)
                                └─▶ US7 (bundles)
US2 ──▶ US5 (endpoint steps)
US4 ──▶ US7 (sharing legacy bundles)
All stories ──▶ Polish
```

### User story dependencies

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | – |
| US2 (P1) | US1 | Adds a collector and form options to bundles |
| US3 (P2) | US1 | Views finished bundles. Recordings to view come from US2, but tests can use sample files |
| US4 (P2) | US1, US3 | The share page reuses the file reader (T067) and viewer (T073) |
| US5 (P2) | US1, US4 | Recipes create bundles and links. Endpoint steps also need T059 and T062 from US2 |
| US6 (P3) | US5 | Adds a publisher source to verification |
| US7 (P3) | US1 for bundles, US4 for T111, US5 for log levels and server recipes | Reuses their components |

The toggle stays off until all stories are complete, so a finished story can be merged without being exposed.

### Within each story

- Tests first, then packages without dependencies, the service, routes, and the interface.
- `IMPL/service.go`, `IMPL/api.go` and `public/app/routes/routes.tsx` are changed by several stories. If stories run in parallel, merge changes to these files one at a time.

### Parallel opportunities

- **Foundational**: T004, T005 and T006; T013, T015 and T018; T020, T021 and T022.
- **After US1**: US2, US3 and the bundle part of US7 can proceed at the same time.
- **During US4**: the parts of US5 that need no links (T092, T093, T094, T095, T097) can start early.
- **Frontend** work can start against contracts/rest-api.md with mocked responses once T029 is done.

---

## Parallel Examples

```bash
# User Story 1: tests, then independent backend pieces, then components
T030 T031 T032
T033 T034 T039 T040 T041
T046 T047 T048

# User Story 2
T050 T051 T052 T053
T054 T056 T057

# User Story 3
T065 T066
T069 T070 T071

# User Story 4
T075 T076 T077
T078 T081 T083 T084
T085 T086

# User Story 5
T088 T090 T091
T092 T093
T101 T102

# User Story 6: backend and frontend can run side by side against the contract
T105 T107

# User Story 7
T108 T109
T114 T115
```

---

## Implementation Strategy

### MVP first

1. Complete Setup and Foundational.
2. Complete User Story 1, then stop and run quickstart.md Scenario 1.
3. Demonstrate it on a test instance with the toggle on.

US1 alone removes the server admin dependency. It does not yet prove connectivity, so US2, also P1, follows directly.

### Incremental delivery

| Increment | Adds | Validate with |
|---|---|---|
| 1 | US1 | Scenario 1 |
| 2 | US2, and the bundle part of US7 | Scenarios 2 and 7 |
| 3 | US3 | Scenario 3 |
| 4 | US4 | Scenario 4 |
| 5 | US5, and the log-level part of US7 | Scenarios 5 and 6 |
| 6 | US6 | Scenario 5, step 7 |
| 7 | Polish | All |

Each increment is one or more backend pull requests followed by frontend ones.

---

## Decisions

Made while generating these tasks, because the design documents leave them open or disagree. Confirm them in review.

1. **Six tables, not five.** plan.md says five, but data-model.md defines six. The tasks follow data-model.md.
2. **A delayed bundle step that meets a limit.** If another bundle is being built in the org, the step stays `pending` and is tried again at the next poll. If the org already has 20 stored bundles, the step becomes `failed` with a reason and its link is revoked.
3. **Connectivity org for recipes applied on the server page.** `support_recipe_run.org_id` is 0 for these runs, so the admin's current org is kept with the bundle step's parameters. FR-026 needs it when the bundle is built later.
4. **Test files and small source files** that plan.md does not name (for example `errors.go`, `org_delete.go`, `legacy_store.go`, `recipes_api.go`) keep separate concerns out of `service.go` and `api.go`.

## Not covered by tasks

These depend on people or on a later release:

- Turning the toggle on by default in 13.5, with an upgrade guide entry about org admins gaining access, and removing the toggle and old pages in 13.6 (FR-063).
- Adding the Grafana Labs Support public key once it is supplied (FR-058). Until then the built-in list is empty.
- Recording health checks of plugins in separate processes, which needs a plugin SDK release (R4).
- Measuring SC-002 and SC-003 from support tickets after GA.
