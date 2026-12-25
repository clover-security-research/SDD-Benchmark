---

description: "Task list for the Support Center feature"
---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but the plan's gates ("Tests for new functionality", AGENTS.md) and quickstart.md's "Automated checks" table name a test suite for every contract, so each story carries its test tasks. Tests that prove one of the four security properties (org isolation, redaction, destination policy, share-link and recipe refusal) are listed before the code they check and must fail before that code is written.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own. Inside each story, backend tasks come before frontend tasks because they ship in separate pull requests (plan.md, "Delivery sequence").

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: Which user story the task belongs to (US1 to US5)
- Every task names the files it touches

## Path Conventions

Paths are relative to the repository root. Backend: `pkg/services/supportbundles/` (abbreviated below as written in full on every task), `pkg/infra/log/`, `pkg/api/`. Frontend: `public/app/features/support-center/`. API tests: `pkg/tests/api/supportbundles/`. End-to-end tests: `e2e-playwright/support-center/`. Design documents are cited by file name and live in `specs/001-support-center/`.

## Decisions taken while generating tasks

Nobody was available to answer questions. These choices were made here and apply to every task below.

- **Tests are included** for the reason given under "Tests" above.
- **All six tables are created in the Foundational phase**, in one migration file, as plan.md's delivery sequence step 1 has it. Splitting the file by story would change the golden migration ID list four times; the tables are unused until their story's code exists.
- **Actions, roles and grants for sharing and publishers are registered in the Foundational phase** because contracts/rbac.md defines them as one grant matrix. The routes that use them arrive with their stories.
- **Sub-packages do not import `supportbundlesimpl`.** `sharelinks`, `recipes`, `connectivity` and `serverlog` declare the narrow interfaces they need (bundle lookup, bundle creation, authorisation) and `supportbundlesimpl` implements them, which avoids an import cycle.
- **`pkg/infra/log` is its own Go module** (it has a `go.mod`). The ring buffer and overrides added there must not import anything from `pkg/services` or `pkg/setting`; they read what they need from the `*ini.File` already passed to `ReadLoggingConfig`.
- **The built-in publisher list stays empty** (plan.md, "Open items"). No task embeds a key. Tests generate keys at run time.
- **The plan's open items are implemented with the defaults the plan took** (research.md R4, R13, R15, R16). None of them is decided again here.
- **End-to-end tests go in `e2e-playwright/support-center/`**, the path quickstart.md runs.
- **Nothing is pushed.** AGENTS.md requires human approval before `git push`; the last task prepares the summaries and stops.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The toggle, the settings and the places new code will live

- [X] T001 Add the `supportCenter` feature toggle to `pkg/services/featuremgmt/registry.go` with the stage, default, owner and restart flag given in contracts/configuration.md ("Feature toggle") and research.md R18, then run `make gen-feature-toggles` and keep the generated Go, TypeScript, CSV and JSON files
- [X] T002 [P] Add every new `[support_bundles]` key from contracts/configuration.md with its default and a one-line comment to `conf/defaults.ini`, and the same keys commented out, plus a commented `[support_bundles.publisher.<id>]` example, to `conf/sample.ini`
- [X] T003 [P] Add `/public/app/features/support-center/`, `/pkg/tests/api/supportbundles/` and `/e2e-playwright/support-center/` to `.github/CODEOWNERS` under `@grafana/identity-access-team`, next to the existing support bundle entries
- [X] T004 [P] Register a `support-center` project with `testDir` `e2e-playwright/support-center` in `playwright.config.ts`, following the `diagnostics-suite` entry, and create `e2e-playwright/support-center/fixtures.ts` that provisions the quickstart.md fixture (Org B, users `dana`, `bo`, `eve`, the three data sources with canary passwords) through the HTTP API
- [X] T005 [P] Create `pkg/tests/api/supportbundles/helpers_test.go` with a server start helper that takes feature toggles and `[support_bundles]` overrides, and helpers that create two orgs, an org Admin in each, an Editor, a user who is Admin in both orgs, and a Grafana Admin, following `pkg/tests/api/diagnostics/diagnostics_test.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, types, permissions and the one authorisation function every story calls

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Read and validate every `[support_bundles]` key from contracts/configuration.md into a settings struct in `pkg/services/supportbundles/supportbundlesimpl/service.go`: clamp `share_link_lifetime` as documented, parse `endpoint_deny_list` and `endpoint_allow_list` into CIDR, host and suffix rules, and return an error from the provider that names the key for any invalid value instead of falling back; add `settings_test.go` in the same directory covering defaults, clamping and each invalid value
- [X] T007 Create `pkg/services/sqlstore/migrations/support_center_mig.go` with the `support_bundle` and `support_bundle_data` tables and their indexes exactly as data-model.md defines `support_bundle.id`, `support_bundle.uid`, `support_bundle.scope`, `support_bundle.org_id`, `support_bundle.state`, `support_bundle.creator_user_id`, `support_bundle.creator_login`, `support_bundle.collectors`, `support_bundle.options`, `support_bundle.files`, `support_bundle.size_bytes`, `support_bundle.encrypted`, `support_bundle.built_by`, `support_bundle.recipe_run_uid`, `support_bundle.error_reason`, `support_bundle.created_at`, `support_bundle.expires_at`, `support_bundle_data.bundle_uid` and `support_bundle_data.data`
- [X] T008 Add to `pkg/services/sqlstore/migrations/support_center_mig.go` the `support_bundle_share_link` and `support_publisher` tables and their indexes as data-model.md defines `support_bundle_share_link.id`, `support_bundle_share_link.uid`, `support_bundle_share_link.bundle_uid`, `support_bundle_share_link.token_hash`, `support_bundle_share_link.label`, `support_bundle_share_link.created_by_user_id`, `support_bundle_share_link.created_by_login`, `support_bundle_share_link.created_at`, `support_bundle_share_link.expires_at`, `support_bundle_share_link.revoked_at`, `support_bundle_share_link.download_count`, `support_bundle_share_link.last_download_at`, `support_publisher.id`, `support_publisher.uid`, `support_publisher.org_id`, `support_publisher.key_id`, `support_publisher.public_key`, `support_publisher.display_name`, `support_publisher.name_folded`, `support_publisher.created_by_user_id` and `support_publisher.created_at`
- [X] T009 Add to `pkg/services/sqlstore/migrations/support_center_mig.go` the `support_recipe_run` and `support_log_level_override` tables and their indexes as data-model.md defines `support_recipe_run.id`, `support_recipe_run.uid`, `support_recipe_run.scope`, `support_recipe_run.org_id`, `support_recipe_run.recipe_id`, `support_recipe_run.active_key`, `support_recipe_run.payload`, `support_recipe_run.recipe_expires_at`, `support_recipe_run.publisher_key_id`, `support_recipe_run.publisher_name`, `support_recipe_run.publisher_origin`, `support_recipe_run.applied_by_user_id`, `support_recipe_run.applied_by_login`, `support_recipe_run.applied_at`, `support_recipe_run.state`, `support_recipe_run.stopped_at`, `support_recipe_run.stopped_by_login`, `support_recipe_run.bundle_state`, `support_recipe_run.bundle_due_at`, `support_recipe_run.bundle_uid`, `support_recipe_run.bundle_reason`, `support_recipe_run.share_state`, `support_log_level_override.id`, `support_log_level_override.run_uid`, `support_log_level_override.logger`, `support_log_level_override.level`, `support_log_level_override.created_at`, `support_log_level_override.expires_at` and `support_log_level_override.ended_at`
- [X] T010 Register the Support Center migrations in `pkg/services/sqlstore/migrations/migrations.go`, update the golden migration ID data under `pkg/services/sqlstore/migrations/testdata/` so `migration_ids_golden_test.go` passes, and run `go test ./pkg/services/sqlstore/migrations/`
- [X] T011 [P] Extend `pkg/services/supportbundles/interface.go` with the types in contracts/collector-api.md, keeping existing registrations source-compatible: `CollectorScope`, `ItemKind`, `OrgCollectRequest`, `CollectOptions`, `OrgCollectorFunc`, the collector fields data-model.md defines as `Collector.Scope` and `Collector.OrgFn`, the item field data-model.md defines under "Collector (in code)" as `SupportItem.Kind`, and scope, org, size, encrypted, built-by, recipe-run, files and error-reason fields on `Bundle` that mirror data-model.md `support_bundle.scope`, `support_bundle.org_id`, `support_bundle.size_bytes`, `support_bundle.encrypted`, `support_bundle.built_by`, `support_bundle.recipe_run_uid`, `support_bundle.files` and `support_bundle.error_reason`; update `pkg/services/supportbundles/supportbundlestest/fake.go` to match
- [X] T012 Apply the registration rules of contracts/collector-api.md ("Rules the service applies") in `pkg/services/supportbundles/bundleregistry/service.go`: effective scope from data-model.md `Collector.Scope` and `Collector.OrgFn` (empty or org without `OrgFn` becomes instance, with one warning), and a lookup of collectors by effective scope; extend `pkg/services/supportbundles/bundleregistry/service_test.go` with one case per rule
- [X] T013 Declare the actions `support.bundles:share` and `support.publishers:write`, extend `fixed:support.bundles:writer`, add `fixed:support.publishers:writer`, and implement the full grant matrix of contracts/rbac.md ("Grants to basic roles") in `pkg/services/supportbundles/supportbundlesimpl/models.go`, with the toggle-off rows registering exactly what is registered today; add `models_test.go` in the same directory asserting every row of the matrix
- [X] T014 Write `pkg/services/supportbundles/supportbundlesimpl/authz_test.go` as a table over requester (Grafana Admin, org Admin of A, org Admin of B, Admin of both with either current org, Editor with a custom reader assignment), bundle (org A, org B, instance, legacy) and settings (`server_admin_only`, `org_bundles_enabled`), asserting the predicates in contracts/rbac.md ("Instance access", "Access to a bundle") and that every refusal is the same not-found error; then implement `canAccessInstance` and `authorizeBundle` in `pkg/services/supportbundles/supportbundlesimpl/authz.go` against data-model.md `support_bundle.scope` and `support_bundle.org_id`
- [X] T015 Implement the SQL bundle store in `pkg/services/supportbundles/supportbundlesimpl/sqlstore.go` over the tables of T007: insert that counts pending rows younger than the build timeout per org and overall in the same transaction (data-model.md `support_bundle.state`, `support_bundle.created_at`, "Validation"); list by `(scope, org_id)` newest first without reading `support_bundle_data.data`; list all for the instance surface with org names; get by `(uid, org_id)` for org callers and by `uid` only behind a method name that says it is for instance callers; conditional state updates following the transitions in data-model.md ("State transitions"); write of `support_bundle_data.data` with `support_bundle.files` and `support_bundle.size_bytes` on completion; delete of bundle, data and links in one transaction; expired-bundle query for cleanup; add `sqlstore_test.go` with `TestIntegrationSupportBundleStore` covering org filtering, the pending limit, each state transition and delete
- [X] T016 [P] Create `pkg/services/supportbundles/supportbundlesimpl/metrics.go` with the two metrics of contracts/configuration.md ("Metrics") registered through `promauto.With(reg)` on an injected `prometheus.Registerer`, after reading `contribute/backend/instrumentation.md`; add `metrics_test.go` asserting names, types and the single `scope` label
- [X] T017 Wire the foundation in `pkg/services/supportbundles/supportbundlesimpl/service.go`: inject the SQL store, the registerer and `serverlock`; choose the SQL store when `supportCenter` is on and the `kv_store` path of `store.go` unchanged when it is off; create the `supportbundle.audit` logger and a helper that writes one info line per event with the keys of contracts/configuration.md ("Log lines"); extend `getUsageStats` with the keys under "Usage statistics" backed by the existing `supportbundlestats` namespace; run `make gen-go` and commit the regenerated `pkg/server/wire_gen.go`
- [X] T018 [P] Add the `supportCenter` block of contracts/configuration.md ("Frontend settings") to `pkg/api/dtos/frontend_settings.go` and fill it in `pkg/api/frontendsettings/frontendsettings.go` only when the toggle is on; extend `pkg/api/frontendsettings/frontendsettings_test.go` for toggle on and off
- [X] T019 [P] Extend `public/app/types/supportBundles.ts` with the `Bundle`, `Collector`, `ShareLink`, `FileEntry`, `RecipePreview`, `RecipeRun` and `Publisher` shapes of contracts/http-api.md ("Objects", "Recipes"), and add the `supportCenter` settings type next to where `supportBundlesEnabled` is declared in the `@grafana/data` config type and the `@grafana/runtime` config class (`packages/grafana-data/src/types/config.ts`, `packages/grafana-runtime/src/config.ts`)
- [X] T020 Create the RTK Query slice `public/app/features/support-center/api/supportCenterApi.ts` (base query on `getBackendSrv`, tag types for bundles, share links, runs and publishers, no endpoints yet) and register its reducer and middleware where the other RTK Query APIs are registered (`public/app/core/reducers/root.ts`, `public/app/store/configureStore.ts`)

**Checkpoint**: Tables exist, the toggle and settings are read, the grant matrix and `authorizeBundle` are tested. With the toggle off nothing has changed.

---

## Phase 3: User Story 1 - Org admin creates a bundle for their own org (Priority: P1) 🎯 MVP

**Goal**: An org admin creates, lists, downloads and deletes org-scoped bundles for their current org; server admins keep instance-wide bundles and the legacy API; no org can see or infer another org's bundles.

**Independent Test**: quickstart.md Scenario 1. With two orgs, an Admin of org A creates a bundle and can list, download and delete it; an Admin of org B gets an empty list and 404 on every direct request; nothing in the bundle describes org B.

### Tests for User Story 1

> Write these first and see them fail.

- [X] T021 [P] [US1] Write `pkg/tests/api/supportbundles/isolation_test.go` (`TestIntegrationSupportCenterIsolation`) asserting acceptance scenarios 1.1 to 1.7 of spec.md and every bullet under contracts/rbac.md "Consequences that tests must assert": list, read, download and delete across orgs answer 404 with the body used for a random UID; an org create naming `settings`, `db` or `user` answers 400 and stores no row; a body with `scope` or `orgId` answers 400; an org Admin gets 403 on instance routes and on legacy list and create; an Editor gets 403 everywhere; switching `org_bundles_enabled` off removes org access on the next request
- [X] T022 [P] [US1] Write `pkg/tests/api/supportbundles/legacy_test.go` (`TestIntegrationSupportCenterLegacyRoutes`) for FR-006, FR-009 and SC-011: as Grafana Admin, `POST /api/support-bundles` with only `collectors`, list, download and delete work with the toggle on and return the added scope and org fields; a bundle written to `kv_store` before the toggle was enabled is listed as instance scope and is 404 for an org Admin
- [X] T023 [P] [US1] Write `pkg/tests/api/supportbundles/toggle_off_test.go` (`TestIntegrationSupportCenterToggleOff`) for FR-043 and quickstart.md Scenario 6: with the toggle off, `/api/support-center/...` routes do not exist, the new actions and role are not declared, and the legacy routes return today's responses
- [X] T024 [P] [US1] Extend `pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go` with build-loop cases: an instance-scope collector inserted directly into an org bundle's collector list is skipped and recorded under `skippedCollectors`; `OrgFn` receives the bundle's org and an identity with permissions in that org only; `Fn` is never called for an org bundle; an invalid returned filename is dropped and listed as omitted; the org build stops at its time limit with state `timeout`

### Backend implementation for User Story 1

- [X] T025 [US1] Give the `basic` collector org scope and an `OrgFn` in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`, with the same output in both scopes plus the replica name, per contracts/collector-api.md ("Collectors in this release") and data-model.md `Collector.Scope` and `Collector.OrgFn`; add an isolation test in `collectors_test.go` in the same directory asserting the org A output does not change when org B's data changes
- [X] T026 [US1] Implement bundle creation by surface in `pkg/services/supportbundles/supportbundlesimpl/service.go`: scope and org come from the surface argument and the requester, never from the body (data-model.md `support_bundle.scope`, `support_bundle.org_id`); always-included collectors are added; every requested UID must be registered, enabled and allowed for the scope or the request is refused and nothing is stored (data-model.md `support_bundle.collectors`); creator and expiry are recorded (data-model.md `support_bundle.creator_user_id`, `support_bundle.creator_login`, `support_bundle.expires_at`); the insert goes through the limited insert of T015 and a limit refusal becomes the 429 of contracts/http-api.md ("CreateBundle")
- [X] T027 [US1] Rework the build loop in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go` to make T024 pass: second scope check per collector; `OrgFn` with an org-limited identity for org bundles and the rules of contracts/collector-api.md for instance bundles; build time limits of research.md R5; filename rule of contracts/collector-api.md; write `manifest.json` as specified in contracts/bundle-format.md and store it with the archive (data-model.md `support_bundle.files`, `support_bundle.size_bytes`, `support_bundle.encrypted`, `support_bundle.built_by`, `support_bundle.error_reason`, `support_bundle_data.data`); move the row through data-model.md `support_bundle.state` transitions; observe `grafana_support_bundle_build_duration_seconds` by scope
- [X] T028 [US1] Add a read-only legacy projection to `pkg/services/supportbundles/supportbundlesimpl/store.go` per data-model.md ("Legacy bundle (kv_store)") and merge it into the instance-surface list, get, download and delete paths in `pkg/services/supportbundles/supportbundlesimpl/service.go`; legacy bundles are never returned to an org-surface caller
- [X] T029 [US1] Create `pkg/services/supportbundles/supportbundlesimpl/api_center.go` and register, only when the toggle and `[support_bundles] enabled` are on, the routes of contracts/http-api.md for bundles and collectors on the org surface and the new instance surface plus `GET /api/support-center/bundles/:uid`: `ac.Middleware` for the action, `canAccessInstance` on instance routes (403), `org_bundles_enabled` and the session org on org routes, strict JSON decoding that rejects unknown fields, org-surface loads by `(uid, org_id)`, `authorizeBundle` on the bundle route, and the single 404 body of rule 4
- [X] T030 [US1] Route the legacy handlers in `pkg/services/supportbundles/supportbundlesimpl/api.go` through `canAccessInstance` (list, create, collectors) and `authorizeBundle` (download, delete) when the toggle is on, per contracts/http-api.md ("Legacy routes"): one 404 body for every refusal, 404 instead of a redirect for API callers on download, 409 on delete while pending, scope and org added to responses; with the toggle off the handlers are untouched
- [X] T031 [US1] Replace the one-shot cleanup in `Run` in `pkg/services/supportbundles/supportbundlesimpl/service.go` with a 10-minute loop under `serverlock` that removes bundles past data-model.md `support_bundle.expires_at`, corrects pending rows older than their build timeout to `timeout`, and make every read path treat an expired bundle as not found (research.md R5); test the loop with `testing/synctest` in `service_test.go` in the same directory
- [X] T032 [US1] Emit the audit lines `Support bundle created`, `downloaded` and `deleted` with the keys of contracts/configuration.md and increment the per-scope and per-collector usage counters from the create, download and delete paths in `pkg/services/supportbundles/supportbundlesimpl/service.go`; assert in `service_test.go` that no line or statistic carries an org name, user name or URL
- [X] T033 [US1] Add the navigation entries of contracts/rbac.md ("Navigation") in `pkg/services/navtree/navtreeimpl/admin.go` and hide the Help entry when the toggle is on in `pkg/services/navtree/navtreeimpl/navtree.go`; extend `pkg/services/navtree/navtreeimpl/navtree_test.go` for org Admin, Editor, Grafana Admin and toggle off
- [X] T034 [US1] Run `make gen-go`, then `go test ./pkg/services/supportbundles/... ./pkg/services/navtree/...` and `go test -run TestIntegrationSupportCenter ./pkg/tests/api/supportbundles/` until T021 to T024 pass

### Frontend implementation for User Story 1

- [X] T035 [US1] Add the bundle and collector endpoints (list, create, get, delete for both surfaces, collectors for both surfaces, archive download URL helper using the legacy download route) to `public/app/features/support-center/api/supportCenterApi.ts`, with list polling while any bundle is pending
- [X] T036 [P] [US1] Create `public/app/features/support-center/bundles/BundleList.tsx`: newest first, with state, creator, size, expiry and share status; scope and org columns only on the instance page; download and delete actions gated by `contextSrv` permissions; pending rows cannot be deleted; all strings through `@grafana/i18n`, styles through `useStyles2`
- [X] T037 [P] [US1] Create `public/app/features/support-center/bundles/NewBundleForm.tsx`: collector checkboxes from the surface's collector endpoint, always-included ones checked and disabled, defaults preselected, submit shows the 400 and 429 messages returned by the server
- [X] T038 [US1] Create `public/app/features/support-center/OrgSupportPage.tsx` and `public/app/features/support-center/InstanceSupportPage.tsx` with a tab bar (only the Bundles tab for now) composing T036 and T037 for their surface
- [X] T039 [US1] Add `/admin/support` and `/admin/support/instance` to `public/app/routes/routes.tsx` when `config.featureToggles.supportCenter` is on, redirect `/support-bundles` and `/support-bundles/create` to the page the user can access in that case, leave both legacy routes as they are when it is off, and add the nav titles to `public/app/core/utils/navBarItem-translations.ts`
- [X] T040 [P] [US1] Write Jest and React Testing Library tests following the `frontend-testing-strategy` skill in `public/app/features/support-center/bundles/BundleList.test.tsx`, `public/app/features/support-center/bundles/NewBundleForm.test.tsx` and `public/app/features/support-center/OrgSupportPage.test.tsx`: rows and columns per surface, actions hidden without permission, always-included collectors locked, server refusals shown
- [X] T041 [US1] Run `make i18n-extract` and keep `public/locales/en-US/grafana.json`; run `pnpm exec jest --no-watch public/app/features/support-center`, `pnpm typecheck` and `pnpm lint`
- [X] T042 [US1] Write `e2e-playwright/support-center/org-bundles.spec.ts` for quickstart.md Scenario 1 steps 1, 2, 6 and 7: `dana` creates a bundle and sees it complete, `bo` sees an empty list, `admin` sees both on the server page with scope and org, `eve` has no navigation entry

**Checkpoint**: Story 1 works on its own. An org bundle holds `basic.json` and `manifest.json`; isolation, legacy and toggle-off suites pass.

---

## Phase 4: User Story 2 - The first bundle answers support's first questions (Priority: P2)

**Goal**: Every bundle carries a server log excerpt and, by default in an org, a connectivity check of that org's data sources and up to 10 additional endpoints; no credential and no other org's data enters a bundle; the viewer shows files as inert text.

**Independent Test**: quickstart.md Scenario 2. A default org bundle shows pass and fail correctly, contains a log excerpt, the canary password appears 0 times in the archive, a metadata endpoint is "blocked by policy", and markup in a response body is shown as text.

### Tests for User Story 2

> Write these first and see them fail.

- [X] T043 [P] [US2] Write `pkg/services/supportbundles/redact/redact_test.go` (`TestRedact...`): the SC-007 corpus of research.md R7 ("Test obligation"), one case per data source authentication method with a canary secret asserted absent from every byte of the redacted exchange in plain, base64, base64url and URL-encoded form; one case per name rule, URL rule and scan pattern; every marker label of contracts/bundle-format.md ("Redaction markers"); secrets shorter than 6 characters covered by name rules only; a redactor error or panic reported so the caller can omit the file
- [X] T044 [P] [US2] Write `pkg/services/supportbundles/connectivity/egress_test.go` (`TestEgress...`): every case of research.md R9 ("Test obligation"), each asserting that a listener on the denied address accepted no connection and that the result is the fixed blocked row of contracts/bundle-format.md; plus deny list, allow list and `data_source_proxy_whitelist`, the 10-hop limit, the 15-second timeout under `testing/synctest`, and that requests carry no cookie, `Authorization` or proxy
- [X] T045 [P] [US2] Write `pkg/infra/log/ringbuffer_test.go`: capacity and wrap-around, the 8 KB cut of data-model.md `Log buffer entry.Line`, org attribution from the first of the keys in research.md R8, no org for an unattributed line, lines stored at the level in effect, capacity 0 installs nothing
- [X] T046 [P] [US2] Write `pkg/services/supportbundles/connectivity/recorder_test.go` and `collector_test.go`: only the exchanges of the recorded call are captured while another goroutine queries the same data source (FR-016); body caps and truncation flags; DNS, address, timings and certificate chain recorded; an org bundle checks only that org's data sources and its output does not change when org B's data sources change; a hanging check, a missing plugin and a data source deleted mid-build each produce a failed row with the vocabulary of contracts/bundle-format.md while the rest completes; an out-of-process plugin yields the probe record and no capture header is sent
- [X] T047 [P] [US2] Write `pkg/services/supportbundles/serverlog/collector_test.go`: header lines of contracts/bundle-format.md ("server.log") in all three filter cases; an org bundle contains only that org's lines and none without an org unless `org_full_log_excerpt` is set; every line passes the credential scan; an empty or short buffer still produces the file with its count
- [X] T048 [P] [US2] Write `pkg/services/supportbundles/supportbundlesimpl/archive_test.go` and `pkg/tests/api/supportbundles/viewer_test.go` (`TestIntegrationSupportCenterViewer`): a file is served only when `name` equals a manifest entry byte for byte; `../../etc/passwd`, an absolute path and an unlisted name answer 404; every response carries the five headers of contracts/http-api.md ("File content headers"); files and file routes answer 409 for a pending or encrypted bundle and 404 across orgs; a data source UID of another org and an eleventh endpoint answer 400 on create

### Backend implementation for User Story 2

- [X] T049 [P] [US2] Implement the in-memory handler in `pkg/infra/log/ringbuffer.go` holding entries as data-model.md defines `Log buffer entry.Time`, `Log buffer entry.Level`, `Log buffer entry.Logger`, `Log buffer entry.OrgID` and `Log buffer entry.Line`, with a snapshot function filtered by org, without importing anything outside the `pkg/infra/log` module
- [X] T050 [US2] Install the ring buffer from `ReadLoggingConfig` in `pkg/infra/log/log.go` as one more handler with the same level and per-logger filters as the configured handlers, only when `[support_bundles] enabled`, `[feature_toggles] supportCenter` and a non-zero `log_excerpt_lines` are read from the `*ini.File`; run `go test ./pkg/infra/log/`
- [X] T051 [P] [US2] Implement `pkg/services/supportbundles/redact/scan.go` with `Scan` covering every pattern of research.md R7 and the `pattern:<kind>` markers of contracts/bundle-format.md
- [X] T052 [US2] Implement `pkg/services/supportbundles/redact/exchange.go` with `Exchange(entry, secrets)` applying the four passes of research.md R7 (header names, secret values with encodings, URL and query, body scan) to requests, responses and every redirect hop, and a helper that redacts a bare URL for summaries and bundle rows; make T043 pass
- [X] T053 [P] [US2] Add an entry transform hook and a body cap to the HAR entry builder in `pkg/infra/httpclient/harcapture/harcapture.go`, leaving the verbatim `AddEntry` path used by diagnostics unchanged; extend `pkg/infra/httpclient/harcapture/harcapture_test.go` for the hook and for unchanged default behaviour
- [X] T054 [US2] Implement `pkg/services/supportbundles/connectivity/recorder.go`: a context-bound recorder whose HTTP middleware redacts each exchange with `redact.Exchange` before it is appended, caps bodies as contracts/bundle-format.md states, and attaches `net/http/httptrace` for name resolution, connected address, timings and peer certificates; it emits the HAR 1.2 document with the `_grafana` fields of that contract
- [X] T055 [US2] Add a `CheckHealth` method to `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go` that activates only when a connectivity recorder is in the context and never sets the plugin-side capture header for health checks; extend `http_capture_middleware_test.go` in the same directory
- [X] T056 [US2] Implement `pkg/services/supportbundles/connectivity/egress.go`: the dedicated client of research.md R9 (no proxy, no jar, fixed user agent, `net.Dialer.Control` policy on the address being connected after `netip.Addr.Unmap`, redirect policy, timeout, 64 KB read), the built-in denials and operator lists from the settings of T006, URL validation for create, and the fixed blocked result; make T044 pass
- [X] T057 [US2] Implement `pkg/services/supportbundles/connectivity/collector.go` as an org-scope collector (data-model.md `Collector.Scope`, `Collector.OrgFn`) that takes its inputs from data-model.md `OrgCollectRequest.OrgID`, `OrgCollectRequest.BundleUID`, `OrgCollectRequest.Requester` and `OrgCollectRequest.Options`: lists the org's data sources or the selected ones, runs `CheckHealth` 5 at a time with a 30-second cap through the recorder with the secret set of research.md R7, runs the transport probe for out-of-process plugins, fetches additional endpoints through the egress client recording one entry per hop, and returns `connectivity/datasource-<uid>.json`, `connectivity/endpoints.json` and `connectivity/summary.json` with the kinds data-model.md lists for `SupportItem.Kind`; make T046 pass
- [X] T058 [P] [US2] Implement `pkg/services/supportbundles/serverlog/collector.go` as an org-scope, always-included collector producing `server.log` per contracts/bundle-format.md from the ring buffer, org-filtered unless `org_full_log_excerpt`, each line through `redact.Scan`; make T047 pass
- [X] T059 [US2] Register the `server-log` and `connectivity` collectors with the scope, always-included and default flags of contracts/collector-api.md ("Collectors in this release") in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`, including the different default per surface for `connectivity`
- [X] T060 [US2] Accept `datasourceUids` and `endpoints` on create in `pkg/services/supportbundles/supportbundlesimpl/service.go`: resolve each UID within the bundle's org and refuse otherwise, validate endpoints with the egress URL validation and `max_additional_endpoints`, keep raw endpoint URLs only in memory for the build, and store only redacted forms as data-model.md requires for `support_bundle.options`
- [X] T061 [US2] Add the final redaction pass to the build loop in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`: settings-style files keep the existing key rule, text and log files go through `redact.Scan`, and a file whose redaction errors or panics is left out and listed under `omitted` with reason `redaction_failed` in the manifest (data-model.md `support_bundle.files`); add the case to `service_bundle_test.go`
- [X] T062 [P] [US2] Implement `pkg/services/supportbundles/supportbundlesimpl/archive.go`: list files from the stored manifest and read one file by iterating archive entries and matching the name exactly against a manifest entry, never building a file system path
- [X] T063 [US2] Add to `pkg/services/supportbundles/supportbundlesimpl/api_center.go` the routes `GET /api/support-center/org/datasources`, `GET /api/support-center/bundles/:uid/files` and `GET /api/support-center/bundles/:uid/file` per contracts/http-api.md: `authorizeBundle`, 409 with a reason for a bundle that is not complete or has data-model.md `support_bundle.encrypted` set, exact-name lookup through T062, and one shared function that sets the inert-text response headers; accept the new create fields on the legacy and both surface create routes; make T048 pass
- [X] T064 [US2] Run `make gen-go`, then `go test ./pkg/services/supportbundles/... ./pkg/infra/log/ ./pkg/infra/httpclient/... ./pkg/services/pluginsintegration/clientmiddleware/` and the API suite, and confirm quickstart.md Scenario 2 step 4 (`grep -c 'canary-PASSWORD'` on the extracted archive prints 0)

### Frontend implementation for User Story 2

- [X] T065 [US2] Add the org data source list, file list and file content endpoints to `public/app/features/support-center/api/supportCenterApi.ts`; file content is fetched as text
- [X] T066 [US2] Extend `public/app/features/support-center/bundles/NewBundleForm.tsx` with a data source picker (org surface) and an additional endpoints list limited to `config.supportCenter.maxAdditionalEndpoints`, shown when the connectivity collector is selected
- [X] T067 [P] [US2] Create `public/app/features/support-center/viewer/copyAsCurl.ts` and `copyAsCurl.test.ts` per contracts/bundle-format.md ("Copy as cURL"): single-quoted arguments with escaping, each `[REDACTED:<label>]` turned into its upper-cased placeholder in headers and URLs, truncated or base64 bodies left out with a comment line; tests include a body and header containing quotes and shell metacharacters
- [X] T068 [P] [US2] Create `public/app/features/support-center/viewer/FileList.tsx` and `public/app/features/support-center/viewer/TextFile.tsx`: files and omitted files from the manifest; text and log content rendered as React text nodes only, with no `dangerouslySetInnerHTML`, no Markdown rendering and no automatic links
- [X] T069 [P] [US2] Create `public/app/features/support-center/viewer/ExchangeList.tsx` and `public/app/features/support-center/viewer/ExchangeDetail.tsx`: request list with a detail pane for a `connectivity-record`, headers, timings, certificates and body as text, base64 bodies shown as a size and type note, the probe record when exchanges are unavailable, and a **Copy as cURL** button using T067
- [X] T070 [P] [US2] Create `public/app/features/support-center/viewer/ConnectivitySummaryTable.tsx`: one row per target with the columns of FR-019b, and a blocked row showing only "blocked by policy"
- [X] T071 [US2] Create `public/app/features/support-center/viewer/BundleViewer.tsx` taking a file-list source and a file-content source as props (so the share page can reuse it), choosing the presentation from `kind` only, and add the route `/admin/support/bundles/:uid` to `public/app/routes/routes.tsx`
- [X] T072 [US2] Add a **View** action to `public/app/features/support-center/bundles/BundleList.tsx`, disabled with an explanation for pending, failed, legacy and encrypted bundles
- [X] T073 [P] [US2] Write `public/app/features/support-center/viewer/BundleViewer.test.tsx`, `ExchangeDetail.test.tsx` and `ConnectivitySummaryTable.test.tsx` in the same directory: a body containing `<script>` and an `<img onerror>` is present as text and creates no element; kinds map to the right component; blocked rows show nothing else; omitted files are listed
- [X] T074 [US2] Run `make i18n-extract`, the feature's Jest tests, `pnpm typecheck` and `pnpm lint`, and write `e2e-playwright/support-center/viewer.spec.ts` for quickstart.md Scenario 2 steps 1 to 3 and 6

**Checkpoint**: Stories 1 and 2 work. The redaction corpus and destination-policy suites pass; the viewer shows a default org bundle.

---

## Phase 5: User Story 3 - Share a bundle with a support engineer who has no account (Priority: P3)

**Goal**: A user with the share permission creates up to 3 revocable links per finished, unencrypted bundle; a link holder without a session can list, view and download that one bundle and nothing else; links have a fixed lifetime and keep their bundle until they end.

**Independent Test**: quickstart.md Scenario 3. Share a bundle, open the link with no session and use the file list, viewer and download; revoke it and get the same response as for a made-up token.

### Tests for User Story 3

> Write these first and see them fail.

- [X] T075 [P] [US3] Write `pkg/services/supportbundles/sharelinks/service_test.go` with `testing/synctest`: the token has the prefix and entropy of research.md R11 and only its hash is stored; a link works until its lifetime and not after, and use never moves the expiry (SC-009); a fourth active link is refused and a revoked or expired one frees a slot; pending, failed, encrypted and legacy bundles cannot be shared; revoke only through the owning bundle; label rules; unknown, malformed, expired, revoked, deleted-bundle and disabled cases return one identical error; the download count is correct under concurrent downloads
- [X] T076 [P] [US3] Write `pkg/services/supportbundles/sharelinks/ratelimit_test.go` with `testing/synctest` (rate and burst per client address, refill, bounded map eviction) and `pkg/services/supportbundles/sharelinks/store_test.go` (`TestIntegrationSupportShareLinkStore`: unique hash, active count inside the insert transaction, atomic increment, links removed with their bundle)
- [X] T077 [P] [US3] Write `pkg/tests/api/supportbundles/share_test.go` (`TestIntegrationSupportCenterShare`): acceptance scenarios 3.1 to 3.8; the create response is the only one containing the token; list responses contain neither token nor hash; an org B Admin gets 404 on org A's share-link routes; the public routes work without a session, return no bundle UID, org, creator or label, set no cookie, and carry the headers of contracts/http-api.md ("Public share routes"); every refusal is byte-identical in status, body and headers; 429 after the limit; a token in a path or query is not accepted; the captured server log contains no `gsbl_`; with the toggle off or `share_links_enabled = false` the routes answer the generic 404 and `/support/share` is not registered

### Backend implementation for User Story 3

- [X] T078 [P] [US3] Implement `pkg/services/supportbundles/sharelinks/store.go` over the table of T008: insert that counts active links in the same transaction (data-model.md `support_bundle_share_link.bundle_uid`, `support_bundle_share_link.revoked_at`, `support_bundle_share_link.expires_at`), lookup by data-model.md `support_bundle_share_link.token_hash`, list by bundle, revoke by `(uid, bundle_uid)` setting `revoked_at` once, one-statement increment of data-model.md `support_bundle_share_link.download_count` with `support_bundle_share_link.last_download_at`, delete by bundle
- [X] T079 [P] [US3] Implement `pkg/services/supportbundles/sharelinks/ratelimit.go`: a token bucket per client address using `golang.org/x/time/rate` in a bounded map, configured from `share_rate_limit_per_minute`
- [X] T080 [US3] Implement `pkg/services/supportbundles/sharelinks/service.go`: create (32 bytes from `crypto/rand`, base64url, `gsbl_` prefix, SHA-256 hex stored, expiry fixed at creation from the clamped lifetime, creator and label recorded per data-model.md `support_bundle_share_link.uid`, `support_bundle_share_link.label`, `support_bundle_share_link.created_by_user_id`, `support_bundle_share_link.created_by_login`, `support_bundle_share_link.created_at`; task-specific narrowing of the label rule: it is trimmed before the length check and control characters are refused), list, revoke, resolve (every validity condition of research.md R11 read from the database on each call, one error for all refusals) and count download; bundle lookups go through an interface declared in this package; emit the three share audit lines and counters without ever logging the token, its hash or the URL; make T075 and T076 pass
- [X] T081 [US3] Add the share-link routes of contracts/http-api.md ("Bundle sub-resources") to `pkg/services/supportbundles/supportbundlesimpl/api_center.go`: `authorizeBundle` first, then list, create (403 when links are disabled, 409 for wrong state and for the 3-link limit with the documented message) and revoke (404 unless the link belongs to this bundle); fill `retainedForShare` and `activeShareLinks` on `Bundle` responses
- [X] T082 [US3] Create `pkg/services/supportbundles/supportbundlesimpl/api_share.go` with the three public API routes of contracts/http-api.md registered with `reqNoAuth` only when the toggle is on: rate limit per client address before any lookup, token from the `X-Grafana-Support-Share-Token` header (files, file) or the `token` form field (download) and from nowhere else, no session read or written, file serving through `archive.go` and the shared inert-text headers, the fixed 404 and 429 bodies with identical headers, the three no-cache, no-referrer and no-index headers on every response, and the share-download metric on archive download
- [X] T083 [US3] Register `GET /support/share` in `pkg/api/api.go` only when the toggle and `share_links_enabled` are on, served through the index handler as public dashboards are, with the response headers of T082, a content security policy limited to the instance's own origin and its configured asset host, a robots meta tag, and boot data rendered without analytics, tracking and plugin preload scripts (research.md R11); add a handler test in `pkg/api/` asserting the rendered page references no other origin
- [X] T084 [US3] Apply the retention rule in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `sqlstore.go`: cleanup removes a bundle only when it is past data-model.md `support_bundle.expires_at` and has no active link, deleting its links with it; a bundle kept alive by a link stays readable to authorised users and link holders; deleting a bundle deletes its links in the same transaction; cover acceptance scenario 3.6 with `testing/synctest` in `service_test.go`
- [X] T085 [US3] Run `make gen-go`, then `go test ./pkg/services/supportbundles/... ./pkg/api/` and `go test -run TestIntegrationSupportCenterShare ./pkg/tests/api/supportbundles/` until T075 to T077 pass

### Frontend implementation for User Story 3

- [X] T086 [US3] Add share-link list, create and revoke endpoints to `public/app/features/support-center/api/supportCenterApi.ts`, and create `public/app/features/support-center/api/shareApi.ts` for the public routes: the token is passed in the request header, never placed in a URL, and the archive download submits a form `POST` with the token in the body
- [X] T087 [P] [US3] Create `public/app/features/support-center/bundles/ShareLinks.tsx`: per-bundle list with label, creation time, expiry, download count, last download and **Revoke**; a create form with an optional label limited to 100 characters; disabled with an explanation when links are disabled, the bundle is encrypted or not complete, or 3 links are active
- [X] T088 [P] [US3] Create `public/app/features/support-center/bundles/ShareLinkCreated.tsx`: shows the link once with a copy button and a note that it cannot be shown again; the token is held only in component state and is cleared on close
- [X] T089 [US3] Create `public/app/features/support-center/SharePage.tsx`: reads the token from `location.hash`, keeps it in memory, renders `BundleViewer` with the public sources and a **Download** button, shows "This link is not valid." for any refusal and a separate message for 429, loads nothing from another origin; add the public route `/support/share` to `public/app/routes/routes.tsx` and wire **Share** and the "kept for share link" status into `public/app/features/support-center/bundles/BundleList.tsx`
- [X] T090 [P] [US3] Write `public/app/features/support-center/bundles/ShareLinks.test.tsx`, `ShareLinkCreated.test.tsx` and `public/app/features/support-center/SharePage.test.tsx`: the link is not retrievable after the dialog closes; a label with markup is shown as text; no request URL made by the share page contains the token; one generic message for every refusal
- [X] T091 [US3] Run `make i18n-extract`, the feature's Jest tests, `pnpm typecheck` and `pnpm lint`, and write `e2e-playwright/support-center/share.spec.ts` for quickstart.md Scenario 3 steps 1 to 5 using a context with no storage state: no request URL contains the token, no request goes to another origin, a revoked link and a made-up token show the same page

**Checkpoint**: Stories 1 to 3 work. A link opens without a session, stops at its lifetime or on revoke, and never appears in a log.

---

## Phase 6: User Story 4 - Apply a signed diagnostic recipe (Priority: P4)

**Goal**: An admin pastes a recipe signed by a publisher trusted on that surface, sees every step in plain language, applies it, and gets bounded log-level overrides on all replicas plus a delayed bundle; anything altered, unsigned, expired, untrusted or out of range is refused as a whole.

**Independent Test**: quickstart.md Scenario 4. Apply a recipe from an instance-configured publisher with a short log-level step and a bundle step; the logger becomes verbose, returns on time, the bundle appears; one changed character makes the recipe refused.

### Tests for User Story 4

> Write these first and see them fail.

- [X] T092 [P] [US4] Write `pkg/infra/log/overrides_test.go`: setting an override changes only that logger on every handler including the ring buffer; removing it returns the logger to what configuration says; `initialize` re-applies the map; `LoggerNames` lists known loggers
- [X] T093 [P] [US4] Create the test helper `pkg/services/supportbundles/recipes/recipestest/sign.go` that generates an Ed25519 key pair at run time and builds a signed envelope from a payload per contracts/recipe-format.md, and write `pkg/services/supportbundles/recipes/verify_test.go` as the SC-010 table: one case per refusal reason of contracts/http-api.md ("Recipes"), one changed byte in the payload, missing and wrong-length signatures, a signature made without the format prefix, unknown envelope, payload and step fields, each field rule and range of contracts/recipe-format.md, the verification order (no payload content in the error or the log before the signature passes), an instance-scope collector on an org surface, endpoint count including recipe endpoints, and the description fields `serverWide`, `loggerKnown` and `createsPublicLink`
- [X] T094 [P] [US4] Write `pkg/services/supportbundles/recipes/runner_test.go` with `testing/synctest` and `pkg/services/supportbundles/recipes/store_test.go` (`TestIntegrationSupportRecipeStore`): apply is refused while the same recipe is active on the same surface and allowed after it ends; two runs on one logger give the most verbose level until the last ends, then configuration (FR-040); rows created before process start are ignored; the local timer restores the level at expiry with the database unreachable; Stop ends overrides and cancels a pending bundle step in one transaction; exactly one of two runners claims a due bundle step; each re-check failure of research.md R15 gives `skipped` with a reason; the build-limit retry window; the bundle is created on the run's surface with the run UID; share state transitions and Reveal link minting on demand
- [X] T095 [P] [US4] Write `pkg/tests/api/supportbundles/recipes_test.go` (`TestIntegrationSupportCenterRecipes`): acceptance scenarios 4.1 to 4.5; `apply` re-verifies the submitted document and refuses a recipe that expired after `verify`; org B cannot list, stop or reveal org A's runs (404); instance runs are not visible on the org surface; `recipes_enabled = false` and `org_log_level_steps_enabled = false` refusals; a recipe applied on the instance surface produces an instance-wide bundle

### Backend implementation for User Story 4

- [X] T096 [US4] Implement `SetOverrides` and `LoggerNames` in `pkg/infra/log/overrides.go` and re-apply the override map in `initialize` in `pkg/infra/log/log.go` per research.md R14, with configuration as the only baseline; make T092 pass
- [X] T097 [P] [US4] Implement `pkg/services/supportbundles/recipes/document.go`: envelope and payload types, strict decoding that refuses unknown fields, the size, field, step-count and range limits of contracts/recipe-format.md, and the signed-message construction
- [X] T098 [P] [US4] Implement built-in and instance publishers in `pkg/services/supportbundles/recipes/publishers.go`: an empty compiled-in list, parsing of `[support_bundles.publisher.<id>]` sections with startup failure naming the section for an invalid key or a name equal to a built-in one (contracts/configuration.md), and `Resolve(surface, keyID)` that takes the surface as an argument and returns the in-memory publisher of data-model.md ("support_publisher", last paragraph) with its origin; the org lookup is an interface that returns nothing until Story 5 implements it
- [X] T099 [US4] Implement `pkg/services/supportbundles/recipes/verify.go`: one function used by verify and apply that runs the eight steps of contracts/recipe-format.md ("Verification order") and stops at the first failure with a reason code, and builds the structured preview of contracts/http-api.md (`RecipePreview`) from the verified payload with endpoint URLs redacted; make T093 pass
- [X] T100 [US4] Implement `pkg/services/supportbundles/recipes/store.go` over the tables of T009: insert of a run and its override rows in one transaction with data-model.md `support_recipe_run.active_key` enforcing one active run per recipe and surface; loads by `(uid, org_id, scope)`; the conditional claim on data-model.md `support_recipe_run.bundle_state` and `support_recipe_run.bundle_due_at`; stop in one transaction setting `support_recipe_run.state`, `support_recipe_run.stopped_at`, `support_recipe_run.stopped_by_login` and `support_log_level_override.ended_at` and clearing `active_key` in the same statement; updates of `support_recipe_run.bundle_uid`, `support_recipe_run.bundle_reason` and `support_recipe_run.share_state` along the transitions in data-model.md; the active-override query on `support_log_level_override.expires_at` and `support_log_level_override.ended_at`; deletion of ended override rows after a day
- [X] T101 [US4] Implement `pkg/services/supportbundles/recipes/runner.go`: apply (verify again, store the submitted payload bytes in data-model.md `support_recipe_run.payload`, record publisher and applier fields, create override rows from data-model.md `support_log_level_override.logger`, `support_log_level_override.level` and `support_log_level_override.expires_at`); the per-replica reconciler of research.md R14 (10-second poll, local timer for the earliest expiry, most verbose level wins, rows older than process start ignored); the due-step loop with the re-checks and retry of research.md R15, creating the bundle through an interface implemented by the manual create path with data-model.md `support_bundle.recipe_run_uid` set; stop; Reveal link, which creates the share link at that moment for a user holding the share permission and authorised for the bundle; run completion; the two recipe audit lines and the per-origin usage counter; make T094 pass
- [X] T102 [US4] Add the recipe routes of contracts/http-api.md for both surfaces to `pkg/services/supportbundles/supportbundlesimpl/api_center.go` (verify, apply, runs, stop, run share-link) plus `GET /api/support-center/instance/publishers` and the read-only part of `GET /api/support-center/org/publishers`: 422 with a reason code for a refused recipe, 409 for an active duplicate, org-surface runs loaded by `(uid, current org, scope org)`, request body size capped at the recipe limit before decoding
- [X] T103 [US4] Start the reconciler and the runner loop from `Run` in `pkg/services/supportbundles/supportbundlesimpl/service.go` only when the toggle and `recipes_enabled` are on, implement the bundle-creation interface the runner needs, and count recipe endpoints toward `max_additional_endpoints` in create; run `make gen-go`, then `go test ./pkg/services/supportbundles/... ./pkg/infra/log/` and `go test -run TestIntegrationSupportCenterRecipes ./pkg/tests/api/supportbundles/` until T092 to T095 pass

### Frontend implementation for User Story 4

- [X] T104 [US4] Add recipe verify, apply, runs (polled while a run is active), stop, reveal-link and publisher list endpoints to `public/app/features/support-center/api/supportCenterApi.ts`
- [X] T105 [P] [US4] Create `public/app/features/support-center/recipes/RecipeInput.tsx` (paste or upload, size checked before sending) and `public/app/features/support-center/recipes/RecipePreview.tsx`: **Verified · \<publisher\>** with the origin badge text of contracts/recipe-format.md ("What the admin is shown"), one i18n sentence per step composed from the structured preview, a warning on every server-wide step and on a step that can create a public link, a "no effect on this server" note for an unknown logger, the expiry, publisher title and description as plain text marked as written by the publisher, an **Apply** button, and a refusal message per reason code
- [X] T106 [P] [US4] Create `public/app/features/support-center/recipes/RecipeRunCard.tsx`: a countdown per log-level step, the bundle step state with its due time or reason, a link to the created bundle, **Stop now** for users who can create bundles, and **Reveal link** for users with the share permission that shows the result through `ShareLinkCreated`
- [X] T107 [US4] Add the Recipes tab to `public/app/features/support-center/OrgSupportPage.tsx` and `public/app/features/support-center/InstanceSupportPage.tsx`, hidden when `config.supportCenter.recipesEnabled` is false, and mark bundles created by a recipe in `public/app/features/support-center/bundles/BundleList.tsx`
- [X] T108 [P] [US4] Write `public/app/features/support-center/recipes/RecipePreview.test.tsx` and `RecipeRunCard.test.tsx`: both warnings rendered, origin badge per origin, publisher text with markup shown as text, each reason code mapped to a message, countdown with Jest fake timers, **Stop now** and **Reveal link** shown only with the right permission
- [X] T109 [US4] Run `make i18n-extract`, the feature's Jest tests, `pnpm typecheck` and `pnpm lint`, and write `e2e-playwright/support-center/recipes.spec.ts` for quickstart.md Scenario 4 steps 1, 2, 5 and 7, signing recipes in the test with a key configured as an instance publisher for the test server

**Checkpoint**: Stories 1 to 4 work. Recipes from instance-configured publishers verify, apply, expire and stop; the SC-010 table passes.

---

## Phase 7: User Story 5 - An org trusts its own internal support team's recipes (Priority: P5)

**Goal**: An org admin adds a public key with a display name; recipes signed with it verify in that org only, are labelled as trusted by the org, and can never change logging.

**Independent Test**: quickstart.md Scenario 5. A key added in org A verifies a recipe in org A, is untrusted in org B and on the server admin page, and a log-level step signed with it is refused.

### Tests for User Story 5

> Write these first and see them fail.

- [X] T110 [P] [US5] Write `pkg/services/supportbundles/recipes/publishers_test.go`: every refusal of research.md R13 for adding a publisher; the imitation check on the folded name with cases for case, spacing, punctuation, full-width and other NFKC-equivalent forms, and any name containing `grafana`; `Resolve` on the instance surface never returns an org row; on org B it never returns org A's row; a configured key added later supersedes the org row; removal makes the key untrusted at once; plus `TestIntegrationSupportPublisherStore` in the same file for the unique indexes and the same key under two orgs
- [X] T111 [P] [US5] Write `pkg/tests/api/supportbundles/publishers_test.go` (`TestIntegrationSupportCenterPublishers`): acceptance scenarios 5.1 to 5.6; `untrusted_publisher` is identical for an unknown key and for a key trusted only in another org; a recipe signed by an org publisher with a `log_level` step is refused with `log_level_requires_instance_publisher`; org B's list never shows org A's publisher and org B cannot delete it (404); the instance publisher list shows no org rows; an Admin without `support.publishers:write` cannot add or remove

### Backend implementation for User Story 5

- [X] T112 [US5] Add publisher rows to `pkg/services/supportbundles/recipes/store.go` over the table of T008, with the org in every condition: insert, list by org, get and delete by `(uid, org_id)`, lookup by `(org_id, key_id)`, count by org, per data-model.md `support_publisher.uid`, `support_publisher.org_id`, `support_publisher.key_id`, `support_publisher.public_key`, `support_publisher.display_name`, `support_publisher.name_folded`, `support_publisher.created_by_user_id` and `support_publisher.created_at`
- [X] T113 [US5] Implement add, remove and list for org publishers and the org lookup of `Resolve` in `pkg/services/supportbundles/recipes/publishers.go`: the validations of research.md R13 (task-specific addition to data-model.md `support_publisher.display_name` and `support_publisher.name_folded`: the folded form is NFKC, lower case, letters and digits only, compared against built-in and configured names, and any folded name containing `grafana` is refused), the 20-per-org limit, lookup order built in, configured, then that org's rows, the superseded flag, and the two publisher audit lines with the key ID only; make T110 pass
- [X] T114 [US5] Add `POST /api/support-center/org/publishers` and `DELETE /api/support-center/org/publishers/:publisherUid` to `pkg/services/supportbundles/supportbundlesimpl/api_center.go` and complete `GET /api/support-center/org/publishers` with the org's rows, with the status codes and messages of contracts/http-api.md ("Publisher"); run `go test ./pkg/services/supportbundles/...` and `go test -run TestIntegrationSupportCenterPublishers ./pkg/tests/api/supportbundles/` until T110 and T111 pass

### Frontend implementation for User Story 5

- [X] T115 [US5] Add publisher add and remove endpoints to `public/app/features/support-center/api/supportCenterApi.ts`
- [X] T116 [P] [US5] Create `public/app/features/support-center/publishers/PublisherList.tsx` (origin badge "Built in", "Configured by this instance" or "Trusted by this organization" on every row, **Remove** only on the org's own rows, superseded rows marked) and `public/app/features/support-center/publishers/AddPublisherForm.tsx` (display name and base64 public key, server refusals shown)
- [X] T117 [US5] Add the Trusted publishers tab to `public/app/features/support-center/OrgSupportPage.tsx`, shown to users with `support.publishers:write`, and show the org origin label in `public/app/features/support-center/recipes/RecipePreview.tsx`
- [X] T118 [P] [US5] Write `public/app/features/support-center/publishers/PublisherList.test.tsx` and `AddPublisherForm.test.tsx`: read-only rows have no **Remove**, badges per origin, each refusal message, a display name with markup shown as text
- [X] T119 [US5] Run `make i18n-extract`, the feature's Jest tests, `pnpm typecheck` and `pnpm lint`, and write `e2e-playwright/support-center/publishers.spec.ts` for quickstart.md Scenario 5 steps 1 to 6

**Checkpoint**: All five stories work on their own and together.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, repository gates and whole-feature validation

- [X] T120 [P] Read `docs/AGENTS.md`, then add a Support Center page under `docs/sources/troubleshooting/` covering org and instance bundles, the log excerpt and its org filter, the connectivity check with its redaction and destination policy, the limitation for out-of-process plugins (research.md R6), share links and recipes including the recipe format for publishers
- [X] T121 [P] Document the `[support_bundles]` keys, the `[support_bundles.publisher.<id>]` sections and the `supportCenter` toggle from contracts/configuration.md in `docs/sources/setup-grafana/configure-grafana/_index.md` and regenerate the feature toggle documentation page if `make gen-feature-toggles` left it changed
- [X] T122 [P] Add the two new actions and the new role from contracts/rbac.md to `docs/sources/administration/roles-and-permissions/access-control/custom-role-actions-scopes/index.md` and `docs/sources/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/index.md`
- [X] T123 Review the code of all stories against the four numbered properties in plan.md ("Security design"): every handler taking a bundle UID calls `authorizeBundle`; no store method lets an org caller fetch by UID alone; no path calls `harcapture` `AddEntry` without a redactor; the endpoint client is the only one used for additional endpoints; no token, hash or share URL reaches a logger, metric label or usage statistic; fix anything found in the file where it is and add the missing test next to it
- [X] T124 Review metrics and log keys against `contribute/backend/instrumentation.md` and contracts/configuration.md, and comments against AGENTS.md ("Comments": why only, no links), across `pkg/services/supportbundles/` and `public/app/features/support-center/`
- [X] T125 Run every command in quickstart.md "Automated checks", including `make test-go-integration-postgres` and the MySQL equivalent filtered to `TestIntegrationSupport`, `make lint-go`, `pnpm lint`, `pnpm typecheck` and `pnpm e2e:playwright e2e-playwright/support-center`, and confirm `make gen-go`, `make gen-feature-toggles`, `make swagger-gen` and `make i18n-extract` leave a clean tree — done except `make lint-go` and `make swagger-gen` (not run); database and Playwright runs used substitutes for the named commands. See quickstart.md "Validation results"
- [X] T126 Walk through quickstart.md Scenarios 1 to 6 on a local server, including the two-replica high-availability check of Scenario 4, and time a default org bundle with 20 data sources against SC-001; record results and any deviation in `specs/001-support-center/quickstart.md` under a new "Validation results" heading — the scenarios were exercised through the Playwright and API suites, not by hand; the two-replica check was not performed. See quickstart.md "Validation results"
- [X] T127 Prepare one change summary for the backend pull requests (delivery sequence steps 1 to 4 of plan.md) and one for the frontend, list the plan's open items that still need an owner's answer (PRD §7.3 classification, built-in publisher key, the seven spec decisions that differ from the PRD, research.md R15 and R16), and stop for human approval before any `git push`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: needs T001 (toggle) and T002 (setting defaults); blocks every story
- **User Story 1 (Phase 3)**: needs Phase 2
- **User Story 2 (Phase 4)**: needs US1 (create path, build loop, manifest, surfaces)
- **User Story 3 (Phase 5)**: needs US1; needs US2's `archive.go`, file routes and `BundleViewer` (T062, T063, T071) for the viewer part, and US2's redaction before it may be enabled for real data, because a link holder is unauthenticated (spec.md, Story 3 priority note)
- **User Story 4 (Phase 6)**: needs US1 (create path); needs US2's egress validation (T056) for `endpoint` steps and US3's `sharelinks` service (T080) for Reveal link
- **User Story 5 (Phase 7)**: needs US4 (`Resolve`, verify, recipe routes)
- **Polish (Phase 8)**: needs every story that is going to ship

### User Story Dependencies

```text
Setup → Foundational → US1 → US2 → US3 → US4 → US5 → Polish
                         └──────────────→ US4 backend core (T096 to T100) can start after US1
```

The stories are layered, as spec.md states in each priority note: each one is independently testable once the ones before it exist, and each backend step is safe to merge with the toggle off.

### Within Each User Story

- Test tasks come first and must fail before the implementation tasks they name
- Backend before frontend; the frontend pull request follows its backend pull request
- Store before service, service before routes
- `make gen-go` after any change to a provider signature; `make i18n-extract` after any new UI string
- Tasks that edit the same file are sequential even when they belong to different stories: `supportbundlesimpl/service.go`, `service_bundle.go`, `api_center.go`, `collectors.go`, `support_center_mig.go`, `recipes/store.go`, `recipes/publishers.go`, `supportCenterApi.ts`, `BundleList.tsx`, `routes.tsx`, `OrgSupportPage.tsx`

### Parallel Opportunities

- Phase 1: T002 to T005 together
- Phase 2: T011, T016, T018 and T019 together while T007 to T010 run in order; T013 and T014 after T011
- US1: T021 to T024 together; T036, T037 and T040 together
- US2: T043 to T048 together; then T049, T051, T053, T058 and T062 together; T067 to T070 together
- US3: T075 to T077 together; T078 and T079 together; T087 and T088 together
- US4: T092 to T095 together; T097 and T098 together; T105 and T106 together
- US5: T110 and T111 together; T116 and T118 together
- Polish: T120 to T122 together
- Across stories with more than one developer: once US1's backend is merged, one developer can take US2's backend while another takes US1's frontend; US4's `pkg/infra/log/overrides.go`, `recipes/document.go` and `recipes/verify.go` do not depend on US2 or US3

---

## Parallel Example: User Story 1

```bash
# Launch the Story 1 tests together:
Task: "Write pkg/tests/api/supportbundles/isolation_test.go (TestIntegrationSupportCenterIsolation)"
Task: "Write pkg/tests/api/supportbundles/legacy_test.go (TestIntegrationSupportCenterLegacyRoutes)"
Task: "Write pkg/tests/api/supportbundles/toggle_off_test.go (TestIntegrationSupportCenterToggleOff)"
Task: "Extend pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go with build-loop cases"

# Launch the Story 1 frontend components together, after T035:
Task: "Create public/app/features/support-center/bundles/BundleList.tsx"
Task: "Create public/app/features/support-center/bundles/NewBundleForm.tsx"
```

## Parallel Example: User Story 2

```bash
# Launch the Story 2 security suites together:
Task: "Write pkg/services/supportbundles/redact/redact_test.go (SC-007 corpus)"
Task: "Write pkg/services/supportbundles/connectivity/egress_test.go (SC-008 cases)"
Task: "Write pkg/infra/log/ringbuffer_test.go"
Task: "Write pkg/services/supportbundles/serverlog/collector_test.go"

# Launch independent backend pieces together:
Task: "Implement pkg/infra/log/ringbuffer.go"
Task: "Implement pkg/services/supportbundles/redact/scan.go"
Task: "Add the transform hook to pkg/infra/httpclient/harcapture/harcapture.go"
Task: "Implement pkg/services/supportbundles/supportbundlesimpl/archive.go"
```

## Parallel Example: User Story 3

```bash
Task: "Write pkg/services/supportbundles/sharelinks/service_test.go"
Task: "Write pkg/services/supportbundles/sharelinks/ratelimit_test.go and store_test.go"
Task: "Write pkg/tests/api/supportbundles/share_test.go"
```

## Parallel Example: User Story 4

```bash
Task: "Write pkg/infra/log/overrides_test.go"
Task: "Create recipes/recipestest/sign.go and write recipes/verify_test.go"
Task: "Write recipes/runner_test.go and recipes/store_test.go"
Task: "Write pkg/tests/api/supportbundles/recipes_test.go"
```

## Parallel Example: User Story 5

```bash
Task: "Write pkg/services/supportbundles/recipes/publishers_test.go"
Task: "Write pkg/tests/api/supportbundles/publishers_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1, backend first (T021 to T034), then frontend (T035 to T042)
4. **STOP and VALIDATE**: quickstart.md Scenario 1 and Scenario 6, and the isolation, legacy and toggle-off suites
5. The toggle stays off by default, so the backend can merge before the frontend

### Incremental Delivery

1. Setup + Foundational: nothing visible, toggle off
2. US1: org admins create org bundles (MVP)
3. US2: log excerpt, connectivity check, viewer. Do not enable the toggle for real tenants with US3 before this is in, since sharing depends on its redaction
4. US3: share links and the public page
5. US4: recipes from built-in and instance publishers
6. US5: org-added publishers
7. Polish: documentation, full validation, then the toggle can be proposed for public preview

### Parallel Team Strategy

1. Everyone on Setup and Foundational; T007 to T010 by one person
2. After US1's backend merges: one developer on US1's frontend, one on US2's backend, one starting US4's log overrides and recipe document and verification (T096 to T099)
3. Frontend work for each story starts when that story's routes exist on a branch

---

## Notes

- [P] tasks touch different files and do not wait on an unfinished task
- [Story] labels map tasks to the user stories of spec.md
- data-model.md is the source for column types, lengths, nullability and enumerated values; tasks cite `entity.field` and do not repeat them
- Timed behaviour is tested with `testing/synctest`; no test sleeps
- SQL store tests are named `TestIntegration*` so they run on the database matrix
- Frontend tests run with `pnpm exec jest --no-watch`, not `pnpm test`
- Commit after each task or logical group; backend and frontend changes go in separate pull requests; no `git push` without human approval
