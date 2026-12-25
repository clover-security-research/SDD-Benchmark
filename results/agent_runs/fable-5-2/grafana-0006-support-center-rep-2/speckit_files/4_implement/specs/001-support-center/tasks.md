---

description: "Task list for the Support Center feature"
---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md has a test strategy with a named proof per security invariant, and the repository rules (`AGENTS.md`) require tests for new functionality. Go tests use `testing/synctest` for anything time-based and `TestIntegration*` for store tests; frontend tests follow the `frontend-testing-strategy` skill.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own. Inside each story, backend and frontend tasks are under separate headings because they ship as separate pull requests (plan.md, gate 4).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- File paths are relative to the repository root

## Path Conventions

- Backend service: `pkg/services/supportbundles/` (abbreviated below as `…/supportbundles/` only in prose, never in task paths)
- Shared backend infrastructure: `pkg/infra/log/`, `pkg/infra/httpclient/`
- Migrations: `pkg/services/sqlstore/migrations/supportbundles/`
- Frontend: `public/app/features/support-bundles/`
- Design references: `R<n>` = decision in `specs/001-support-center/research.md`; `contracts/<file>` = file in `specs/001-support-center/contracts/`; `data-model.md` → `table.column` = canonical field definition in `specs/001-support-center/data-model.md`

## Decisions made while generating tasks

Nobody was available to confirm these; each stands unless changed.

- **Tests are included**, written alongside the code they cover (not strict test-first), because plan.md asks for them per area.
- **All six tables are created in Phase 2**, so there is one migration registration and org deletion can be wired once; the stores that use them are built in the story that needs them.
- **The manifest is written by the build pipeline in Phase 2** (data-model.md and quickstart Scenario 1 expect `manifest.json` in every bundle); User Story 3 adds only the file endpoint and viewer on top of it.
- **All text redaction patterns (R7 pass 3) are implemented in Phase 2**, so no bundle is ever archived without them; User Stories 4 and 5 add the proofs for share tokens and log lines.
- **The publishers role is declared in User Story 7** (plan phase H); the share action and the widened grants are in User Story 1 (plan phase B).
- **The built-in Grafana Labs Support key (R12) is not invented.** The built-in list stays empty until the key is supplied; T143 tracks it.
- **No task pushes.** `git push` needs explicit human approval (`AGENTS.md`).

---

## Decisions made while implementing

- **T143 stays open.** The Grafana Labs Support public key was not supplied, so the built-in publisher list is empty and no key was invented.
- **T144 stays open.** The two-org walkthrough and the two-backend PostgreSQL step need a full deployment with a built frontend. In its place a server was started with the toggle on and the bundle, file, share-link, public-share, legacy and admin routes were exercised over HTTP; the scenarios are otherwise covered by the automated tests.
- **T145 stays open.** It is the later 13.5 change and is not part of this one.
- **T142.** `golangci-lint` was run on the touched backend packages rather than on the whole repository; `pnpm typecheck` ran in full; ESLint, Prettier and Jest ran on the feature's files. Integration tests ran on SQLite only.
- **T097.** The Playwright journey is written but was not run. It skips itself unless the server was started with `supportCenter` on; `scripts/grafana-server/custom.ini` was left unchanged so that the navigation seen by the other end-to-end suites does not change.
- **Share view `expiresAt`** is the link's expiry, not the bundle's.
- **Navigation.** With the toggle on, the page is listed as "Support" (`/support`) and the instance-wide list keeps its own entry.
- **Instance-wide bundles** are still created and listed through `/api/support-bundles`; `/api/admin/support` adds the per-bundle view, files, links, publishers and recipes.
- **Summary fields that do not apply** are left out of `connectivity/summary.json` rather than written empty.
- **A host name is refused if any address it resolves to is denied**, and a zoned entry in a CIDR setting is a startup error.
- **`Content-Disposition`** uses the unquoted form for simple file names.
- **Downloaded archives keep `manifest.json`**, which names the bundle and its org; the public JSON responses do not.
- **Migration golden file.** `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` was regenerated; it carries Git's skip-worktree bit in this checkout, so the change does not appear in `git status`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle and configuration that everything else reads

- [X] T001 Add the `supportCenter` feature toggle (stage experimental, expression `false`, R19) in `pkg/services/featuremgmt/registry.go` and regenerate the toggle files with `make gen-feature-toggles`
- [X] T002 [P] Add the new `[support_bundles]` keys with their defaults, and a commented `[support_bundles.publisher.<id>]` example, to `conf/defaults.ini` and `conf/sample.ini` exactly as listed in `contracts/configuration.md` (Settings)
- [X] T003 Parse the new settings into the service's settings struct in `pkg/services/supportbundles/supportbundlesimpl/service.go`: every key of `contracts/configuration.md`, `share_link_lifetime` capped at 30 days, CIDR and host lists validated at startup, and `orgBundlesActive = toggle on AND org_bundles_enabled` computed once (R4)
- [X] T004 [P] Add settings-parsing tests (defaults, lifetime cap, malformed CIDR, `orgBundlesActive` truth table) in `pkg/services/supportbundles/supportbundlesimpl/service_settings_test.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, collector scope, the build pipeline with redaction, and the shared frontend plumbing (plan phase A)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Backend

- [X] T005 Extend `pkg/services/supportbundles/interface.go` additively (R5): `CollectorScope` (zero value = instance), `CollectRequest` (org, scope, selected data source UIDs, extra endpoints), `Collector.Scope`, `Collector.CollectFn`, and the new `Bundle` fields of `contracts/http-api.md` (Bundle); existing fields and JSON names unchanged
- [X] T006 [P] Create the `support_bundle` and `support_bundle_chunk` migrations in `pkg/services/sqlstore/migrations/supportbundles/bundle_mig.go`, with columns, types, nullability, defaults and indexes exactly as defined in data-model.md → `support_bundle.uid`, `support_bundle.org_id`, `support_bundle.scope`, `support_bundle.state`, `support_bundle.state_reason`, `support_bundle.creator_user_id`, `support_bundle.creator_login`, `support_bundle.request`, `support_bundle.manifest`, `support_bundle.encrypted`, `support_bundle.size_bytes`, `support_bundle.recipe_run_uid`, `support_bundle.created_at`, `support_bundle.expires_at`, `support_bundle_chunk.bundle_uid`, `support_bundle_chunk.seq`, `support_bundle_chunk.data`
- [X] T007 [P] Create the `support_bundle_share_link` migration in `pkg/services/sqlstore/migrations/supportbundles/share_link_mig.go`, exactly as defined in data-model.md → `support_bundle_share_link.uid`, `support_bundle_share_link.bundle_uid`, `support_bundle_share_link.org_id`, `support_bundle_share_link.token_hash`, `support_bundle_share_link.label`, `support_bundle_share_link.created_by_user_id`, `support_bundle_share_link.created_by_login`, `support_bundle_share_link.created_at`, `support_bundle_share_link.expires_at`, `support_bundle_share_link.revoked_at`, `support_bundle_share_link.download_count`, `support_bundle_share_link.last_download_at`
- [X] T008 [P] Create the `support_publisher` migration in `pkg/services/sqlstore/migrations/supportbundles/publisher_mig.go`, exactly as defined in data-model.md → `support_publisher.uid`, `support_publisher.org_id`, `support_publisher.display_name`, `support_publisher.name_skeleton`, `support_publisher.public_key`, `support_publisher.fingerprint`, `support_publisher.key_id`, `support_publisher.added_by_user_id`, `support_publisher.added_by_login`, `support_publisher.created_at`
- [X] T009 [P] Create the `support_recipe_run` and `support_log_override` migrations in `pkg/services/sqlstore/migrations/supportbundles/recipe_run_mig.go`, exactly as defined in data-model.md → `support_recipe_run.uid`, `support_recipe_run.org_id`, `support_recipe_run.scope`, `support_recipe_run.recipe_id`, `support_recipe_run.recipe_title`, `support_recipe_run.recipe_expires_at`, `support_recipe_run.active_key`, `support_recipe_run.publisher_type`, `support_recipe_run.publisher_name`, `support_recipe_run.publisher_fingerprint`, `support_recipe_run.applied_by_user_id`, `support_recipe_run.applied_by_login`, `support_recipe_run.applied_at`, `support_recipe_run.state`, `support_recipe_run.steps`, `support_recipe_run.bundle_uid`, `support_recipe_run.ended_at`, `support_log_override.id`, `support_log_override.run_uid`, `support_log_override.step_index`, `support_log_override.logger`, `support_log_override.level`, `support_log_override.ends_at`, `support_log_override.created_at`
- [X] T010 Register the four migration files in `pkg/services/sqlstore/migrations/migrations.go` and update the golden migration IDs in `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` (depends on T006 to T009)
- [X] T011 Implement the SQL bundle store in `pkg/services/supportbundles/supportbundlesimpl/store_sql.go`: create, get, list by org (newest first) and list all, state update with reason (values of data-model.md → `support_bundle.state`, `support_bundle.state_reason`), manifest and size update, chunked archive write and read (data-model.md → `support_bundle_chunk.seq`, `support_bundle_chunk.data`; total size checked before the first chunk), count of pending bundles per org, expired and stale-pending queries, and delete of a bundle with its chunks and links in one transaction; parameterised queries only
- [X] T012 Add the `kv_store` read-through to `pkg/services/supportbundles/supportbundlesimpl/store_sql.go` using the existing store in `pkg/services/supportbundles/supportbundlesimpl/store.go` (R2): earlier bundles are listed, fetched and deleted as `scope = instance`, `org_id = 0`, no manifest (data-model.md → `support_bundle.scope`, `support_bundle.org_id`, `support_bundle.manifest`); new bundles are written to SQL only
- [X] T013 [P] Add `TestIntegrationSupportBundleStore*` (per-org listing, chunk round-trip above 1 MiB, transactional delete, read-through of a `kv_store` bundle as instance-wide, pending count) in `pkg/services/supportbundles/supportbundlesimpl/store_sql_test.go`
- [X] T014 [P] Create the redaction pipeline entry point (one function every file passes through, dispatching by file kind; mask literal `*********`) in `pkg/services/supportbundles/redact/redact.go`
- [X] T015 [P] Implement the text pass (R7 pass 3: bearer and basic tokens, `key=value` pairs with secret-looking keys, credentials in URLs, Grafana token prefixes, session cookie values, JWT-shaped strings, `gsb_` share tokens) in `pkg/services/supportbundles/redact/text.go` with table-driven tests in `pkg/services/supportbundles/redact/text_test.go`
- [X] T016 Rework the build in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go` to the pipeline of plan.md (Design overview): collectors chosen from the stored bundle row, `CollectFn` or `Fn` run with per-collector failure recorded instead of failing the bundle, every file through `redact` (invariant 5), manifest stored on the row and written as `manifest.json` per `contracts/bundle-contents.md` (kinds of data-model.md → `support_bundle.manifest`; no manifest when encrypted, data-model.md → `support_bundle.encrypted`), tar.gz, `age` encryption as today, size check against `max_bundle_size_mb` ending in `error` with a reason (data-model.md → `support_bundle.size_bytes`, `support_bundle.state_reason`), chunks, then `complete`; write the `timeout` state with a context that is not already cancelled (depends on T005, T011, T014)
- [X] T017 Update `pkg/services/supportbundles/supportbundlesimpl/service.go`: select the store by toggle (off → existing `kv_store` behaviour untouched; on → SQL store with read-through), run cleanup in a real loop, remove bundles whose data-model.md → `support_bundle.expires_at` has passed, and mark `pending` bundles older than the build timeout plus five minutes as `timeout` (R16; state transitions of data-model.md → `support_bundle.state`)
- [X] T018 [P] Register `grafana_support_bundle_build_duration_seconds` (histogram, label `scope`) and `grafana_support_bundle_share_downloads_total` (counter) once on the injected registerer, following `contribute/backend/instrumentation.md`, in `pkg/services/supportbundles/supportbundlesimpl/metrics.go`; observe build duration from T016's pipeline
- [X] T019 [P] Add the audit helper (logger `supportbundle.audit`, one `Info` line per action with the fields of `contracts/configuration.md`, Audit log lines) in `pkg/services/supportbundles/supportbundlesimpl/audit.go`
- [X] T020 [P] Add the usage-statistics collector with the keys of `contracts/configuration.md` (Usage statistics) through the existing `RegisterMetricsFunc`, with counters the stories increment, in `pkg/services/supportbundles/supportbundlesimpl/usagestats.go`
- [X] T021 Update the service providers for the new dependencies (SQL store, registerer, settings) in `pkg/services/supportbundles/supportbundlesimpl/service.go` and regenerate Wire with `make gen-go` (`pkg/server/wire_gen.go`)
- [X] T022 Extend `pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go`: a canary secret emitted by a fake collector never appears in the archive; a failed collector is named in `manifest.json` and the bundle completes; an oversized archive ends in `error`; a build past the timeout is stored as `timeout` (`testing/synctest`); with the toggle off the existing create, list, download and delete behaviour is unchanged (SC-013)
- [X] T023 [P] Add the cleanup-loop tests (runs repeatedly, expired bundles removed, stale `pending` marked `timeout`) with `testing/synctest` in `pkg/services/supportbundles/supportbundlesimpl/service_cleanup_test.go`
- [X] T024 [P] Update the fake service for the extended interface in `pkg/services/supportbundles/supportbundlestest/fake.go`
- [X] T025 Expose `supportCenter: { orgBundlesEnabled, shareLinksEnabled, maxExtraEndpoints, instanceDiagnosticsForOrgAdmins, encrypted }` in the boot data (`contracts/http-api.md`, Frontend settings) in `pkg/api/dtos/frontend_settings.go` and `pkg/api/frontendsettings/frontendsettings.go`, only when the toggle is on

### Frontend

- [X] T026 [P] Add the `supportCenter` settings type and default to `packages/grafana-data/src/types/config.ts` and `packages/grafana-runtime/src/config.ts`
- [X] T027 [P] Add the bundle, file, link, publisher, recipe and run types of `contracts/http-api.md` and `contracts/bundle-contents.md` to `public/app/types/supportBundles.ts`, and the actions `support.bundles:share` and `support.publishers:write` to `public/app/types/accessControl.ts`
- [X] T028 Create the RTK Query API (base definition, tag types, registration in the root reducer and middleware) in `public/app/features/support-bundles/api/supportApi.ts`; endpoints are added per story

**Checkpoint**: Foundation ready. With the toggle off nothing has changed; with it on, instance-wide bundles are stored in SQL, redacted and carry a manifest.

---

## Phase 3: User Story 1 - Org admin creates a support bundle for their own org (Priority: P1) 🎯 MVP

**Goal**: Org admins create, list, download and delete bundles of their own org from Administration → Support; server admins keep the instance page; the tenant boundary is enforced by the server.

**Independent Test**: Quickstart Scenario 1. With two orgs, an org A admin creates a bundle that completes, appears only in org A's list and holds only org A data; an org B admin gets the "not found" response for every operation on it, even with its identifier.

### Backend for User Story 1

- [X] T029 [US1] Update `pkg/services/supportbundles/supportbundlesimpl/models.go`: add `support.bundles:share` to the writer role, and grant reader and writer to org Admin and Grafana Admin when `orgBundlesActive`, otherwise exactly as today (`contracts/configuration.md`, Roles and actions; R4)
- [X] T030 [US1] Implement places and authorisation in `pkg/services/supportbundles/supportbundlesimpl/authz.go` (R3): the org and instance places, the instance-entitlement check (server admin, or `server_admin_only = false` and org role Admin), the entitlement middleware, and `authorizeBundle(requester, place, bundle)` returning one identical not-found error for "missing", "other org" and "instance-wide without entitlement" (rule of data-model.md → `support_bundle.org_id` and `support_bundle.scope`: `scope = org` ⇔ `org_id > 0`)
- [X] T031 [P] [US1] Add table-driven tests for `authorizeBundle` and entitlement ({own org, other org, instance bundle, unknown UID} × {org admin, server admin, admin with `server_admin_only = false`, editor}) in `pkg/services/supportbundles/supportbundlesimpl/authz_test.go`
- [X] T032 [US1] Implement create in `pkg/services/supportbundles/supportbundlesimpl/service.go`: org and scope taken from the place only (invariant 1), requested collectors validated against the scope (unknown or instance-scoped in an org bundle → 400 naming the collector), defaults for the place when omitted, `max_concurrent_bundles_per_org` → 429, row inserted `pending` with the request JSON (data-model.md → `support_bundle.request`, `support_bundle.creator_login`, `support_bundle.expires_at`), and the picker list filtered by place
- [X] T033 [US1] Enforce scope again at build in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go` (R5, invariant 4): for a stored org bundle run only collectors with `Scope == org` and a `CollectFn`, plus the allowlisted always-included `basic`; `IncludedByDefault` collectors from elsewhere are not pulled in
- [X] T034 [US1] Register the org route tree `/api/support/bundles` (list, create, collectors, get, download, delete) and the instance tree `/api/admin/support/bundles/:uid` in `pkg/services/supportbundles/supportbundlesimpl/api_org.go`, per `contracts/http-api.md` (Bundles): 404 when the toggle or `[support_bundles] enabled` is off, `org_bundles_enabled` gate on the org place, every `:uid` handler obtaining its bundle only through `authorizeBundle`, view and download requiring state `complete`
- [X] T035 [US1] Update the legacy routes in `pkg/services/supportbundles/supportbundlesimpl/api.go`: entitlement enforcement on list, create, collectors and delete whenever `orgBundlesActive` was true at startup, whatever the toggle says later (invariant 3); download served through `authorizeBundle` with the existing redirect for refusals; responses additionally carry `orgId` and `scope`; request format unchanged
- [X] T036 [P] [US1] Give the plugin collector `Scope = org` and a `CollectFn` that reads plugin settings of the bundle's org only, leaving its `Fn` and instance-wide output as is, in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`
- [X] T037 [P] [US1] Give the folder statistics collector `Scope = org` and a `CollectFn` limited to the bundle's org, leaving its `Fn` as is, in `pkg/services/folder/folderimpl/folder.go`
- [X] T038 [US1] Emit the `bundle.created`, `bundle.downloaded` and `bundle.deleted` audit lines and increment the per-scope and per-collector usage counters from the handlers in `pkg/services/supportbundles/supportbundlesimpl/api_org.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T039 [P] [US1] Add the navigation entries of `contracts/configuration.md` (Administration → Support at `/support`; Server admin → Support at `/support-bundles`; Help entry unchanged with the toggle off) in `pkg/services/navtree/navtreeimpl/navtree.go` and `pkg/services/navtree/navtreeimpl/admin.go`
- [X] T040 [P] [US1] Remove an org's rows from `support_bundle` (with chunks and links), `support_publisher` and `support_recipe_run` (with overrides) on org deletion in `pkg/services/org/orgimpl/store.go` (data-model.md, Relationships), with a test in `pkg/services/org/orgimpl/store_test.go`
- [X] T041 [P] [US1] Add handler tests in `pkg/services/supportbundles/supportbundlesimpl/api_org_test.go`: every bundle route × {own org, other org, instance bundle, unknown UID} gives byte-identical 404s for the three refusals (SC-007); a `scope` or `orgId` in the body or query is ignored; Editor and Viewer are refused; instance-scoped collector → 400; third concurrent bundle → 429; toggle off → 404
- [X] T042 [P] [US1] Add legacy-route tests in `pkg/services/supportbundles/supportbundlesimpl/api_test.go`: with the startup flag set and the toggle off at request time, an org admin is still refused list, create and delete; a server admin's existing create, list, download and delete requests work unchanged and responses include `orgId: 0`, `scope: "instance"`
- [X] T043 [P] [US1] Add service tests with a fake registry in `pkg/services/supportbundles/supportbundlesimpl/service_scope_test.go`: an instance-scoped or untagged collector, or an org-tagged collector without `CollectFn`, never runs for an org bundle even when the stored request names it (SC-005)
- [X] T044 [P] [US1] Add collector tests proving org-limited output with two orgs: plugins in `pkg/services/supportbundles/supportbundlesimpl/collectors_test.go` and folder statistics in `pkg/services/folder/folderimpl/folder_test.go`

### Frontend for User Story 1

- [X] T045 [US1] Add the bundle endpoints (list, create, collectors, get, delete, download URL) for the org and admin places to `public/app/features/support-bundles/api/supportApi.ts`
- [X] T046 [P] [US1] Create the bundle list (newest first; state with reason, creator, size, expiry, share status; download and delete; actions hidden until `complete`; polling while `pending`) in `public/app/features/support-bundles/org/BundleList.tsx`
- [X] T047 [P] [US1] Create the create form with the picker fed by the place's collectors endpoint (always-included ones shown as such) in `public/app/features/support-bundles/org/CreateBundleForm.tsx`
- [X] T048 [US1] Create the org page with tabs (Bundles now; Recipes and Trusted publishers added by later stories) in `public/app/features/support-bundles/org/SupportPage.tsx` and add the `/support` route, guarded by the toggle, `supportCenter.orgBundlesEnabled` and the read or create permission, in `public/app/routes/routes.tsx`
- [X] T049 [P] [US1] Add the Support entries to the frontend nav sections in `public/app/core/navtree/sections/admin.navEntry.ts` and keep `public/app/core/navtree/sections/help.navEntry.ts` unchanged when the toggle is off
- [X] T050 [P] [US1] Relabel the instance pages "Support" and add org and scope columns in `public/app/features/support-bundles/SupportBundles.tsx`, `public/app/features/support-bundles/SupportBundlesCreate.tsx` and `public/app/features/support-bundles/state/reducers.ts`
- [X] T051 [P] [US1] Add React Testing Library tests: list columns and hidden actions for unfinished bundles in `public/app/features/support-bundles/org/BundleList.test.tsx`; the picker offers only what the endpoint returns and a 400 or 429 message is shown in `public/app/features/support-bundles/org/CreateBundleForm.test.tsx`
- [X] T052 [US1] Extract the new strings with `make i18n-extract` into `public/locales/en-US/grafana.json`

**Checkpoint**: User Story 1 works on its own and is the MVP.

---

## Phase 4: User Story 2 - The first bundle answers "can Grafana reach it?" (Priority: P2)

**Goal**: The connectivity collector records each data source health check and up to 10 extra endpoints, with credentials masked and disallowed destinations blocked, and writes a summary.

**Independent Test**: Quickstart Scenario 2. One healthy and one unreachable data source plus one extra endpoint give the right pass/fail rows and records; no credential value appears anywhere in the bundle; a disallowed address is "blocked by policy".

### Backend for User Story 2

- [X] T053 [P] [US2] Extend the recorder in `pkg/infra/httpclient/harcapture/harcapture.go` (R6): DNS, connect, TLS, first-byte and receive timings and the resolved address through `net/http/httptrace`, the peer certificate chain, a 64 KiB response-body cap with a truncation marker, written under `_grafana` as in `contracts/bundle-contents.md` (Exchange records); update the package doc to say Support Center redacts on its side; tests in `pkg/infra/httpclient/harcapture/harcapture_test.go`
- [X] T054 [US2] Add the transport-nearest recorder middleware, inert when the context carries no buffer, in `pkg/infra/httpclient/httpclientprovider/capture_middleware.go` and install it after the authentication and signing middlewares in `pkg/infra/httpclient/httpclientprovider/http_client_provider.go`
- [X] T055 [P] [US2] Add tests in `pkg/infra/httpclient/httpclientprovider/capture_middleware_test.go`: an `Authorization` header added by the SDK basic-auth middleware is seen by the recorder (position); concurrent requests on one client are recorded only when their context has a buffer (FR-015)
- [X] T056 [P] [US2] Let the capture buffer pass through for `CheckHealth` in `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go`, with a test in `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware_test.go`
- [X] T057 [P] [US2] Implement the exchange-record pass (R7 pass 1: header values by name and by the data source's secret header names, URL user info, secret query parameters including AWS signing parameters, JSON and form body fields; a `masked` entry with `location`, `name`, `kind` for every masked spot) in `pkg/services/supportbundles/redact/har.go`
- [X] T058 [P] [US2] Implement the known-value pass (R7 pass 2: every decrypted secure value and the basic-auth password, searched raw, URL-encoded, base64 and inside `user:pass` base64) in `pkg/services/supportbundles/redact/knownvalues.go`
- [X] T059 [P] [US2] Implement the destination rules (R8) in `pkg/services/supportbundles/connectivity/destination.go`: always-denied loopback, link-local, unspecified, multicast, their IPv4-mapped forms and the server's own interface addresses; `endpoint_deny_cidrs`, `endpoint_allow_hosts` / `endpoint_allow_cidrs`, `endpoint_deny_private_ranges`; resolver and interface lookup injectable
- [X] T060 [P] [US2] Implement request validation for extra endpoints and selected data sources in `pkg/services/supportbundles/connectivity/validate.go`: at most `max_extra_endpoints`, `http`/`https` only, host required, no user info, length ≤ 2,048, every data source UID in the bundle's org and readable by the creator; errors name the problem
- [X] T061 [US2] Implement the extra-endpoint client in `pkg/services/supportbundles/connectivity/endpoint_client.go` (R8): single `GET`, no cookie jar or Grafana headers, fixed user agent, instance proxy settings, `DataSourceRequestURLValidator` on the first URL and each redirect target, dial function that checks every candidate address and connects to the checked IP literal (invariant 6), own redirect loop (max 10) validating and recording each hop, sentinel "blocked by policy" error that sends nothing and keeps no content, 15 s total, recorder of T053 (depends on T059)
- [X] T062 [US2] Implement the health-check runner in `pkg/services/supportbundles/connectivity/healthcheck.go` (R6): plugin context built from the creating user, `DataSourceRequestValidator` applied, one capture buffer per check in that check's context, 15 s per check, 10 in parallel, at most `connectivity_max_datasources`, 5 minutes overall, the rest listed as "not checked"; non-HTTP and externally-run plugins yield a result with `exchangeRecordNote`
- [X] T063 [P] [US2] Implement the summary builder (rows and values of `contracts/bundle-contents.md`, `connectivity/summary.json`; a blocked row has no status, address, latency, certificate or record) in `pkg/services/supportbundles/connectivity/summary.go`
- [X] T064 [US2] Implement and register the `connectivity` collector (`Scope = org`, default, `CollectFn`) in `pkg/services/supportbundles/connectivity/collector.go`: runs T062 and T061, masks with T057 and T058 before returning, emits `connectivity/<datasource-uid>.har`, `connectivity/endpoints.har` and `connectivity/summary.json`; provide it through Wire and run `make gen-go` (`pkg/server/wire_gen.go`)
- [X] T065 [US2] Call the `connectivity` validation from create and store the `connectivity` block in the request JSON (data-model.md → `support_bundle.request`) in `pkg/services/supportbundles/supportbundlesimpl/service.go`; dispatch `*.har` files to the exchange-record pass in `pkg/services/supportbundles/redact/redact.go`
- [X] T066 [P] [US2] Add golden redaction tests against `httptest` servers in `pkg/services/supportbundles/redact/har_test.go` and `pkg/services/supportbundles/redact/knownvalues_test.go`: basic, bearer, API-key header, secret custom header, SigV4, URL user info, secret query and body fields, cookies and set-cookie, on every redirect hop; the canary secret appears nowhere and each record shows a `masked` entry of the right kind (SC-006)
- [X] T067 [P] [US2] Add destination-rule tests with an injected resolver and dialer in `pkg/services/supportbundles/connectivity/destination_test.go` and `pkg/services/supportbundles/connectivity/endpoint_client_test.go`: loopback, link-local, metadata address, own interfaces, IPv4-mapped forms, redirect to a denied address, rebinding resolver, allow and deny settings, private ranges on and off, 11th redirect fails, 15 s timeout with `testing/synctest`; the denied server asserts it received no connection (SC-009)
- [X] T068 [P] [US2] Add runner and collector tests in `pkg/services/supportbundles/connectivity/healthcheck_test.go` and `pkg/services/supportbundles/connectivity/collector_test.go`: one record per data source, cap and overall limit produce "not checked" rows, a hanging check fails after 15 s and the bundle still completes, the summary matches the contract
- [X] T069 [P] [US2] Add create-validation tests (11 endpoints, `ftp://`, malformed URL, data source of another org → 400 naming the problem) in `pkg/services/supportbundles/connectivity/validate_test.go` and extend `pkg/services/supportbundles/supportbundlesimpl/api_org_test.go`

### Frontend for User Story 2

- [X] T070 [US2] Add the data source selection and the extra-endpoint inputs (limit from `supportCenter.maxExtraEndpoints`, `http`/`https` check, shown only when connectivity is selected) to `public/app/features/support-bundles/org/CreateBundleForm.tsx`, sending the `connectivity` block of `contracts/http-api.md`
- [X] T071 [P] [US2] Extend `public/app/features/support-bundles/org/CreateBundleForm.test.tsx`: the endpoint limit and scheme check, the request body sent, and a server 400 message shown

**Checkpoint**: User Stories 1 and 2 work; bundles carry connectivity results with no credentials.

---

## Phase 5: User Story 3 - Review a bundle in the browser before sending it (Priority: P3)

**Goal**: Each file of a finished, unencrypted bundle can be opened in the browser as inert content.

**Independent Test**: Quickstart Scenario 3. Every file kind is shown in its intended form; markup in a recorded body shows as characters; a name outside the manifest and any file of an encrypted bundle give 404.

### Backend for User Story 3

- [X] T072 [US3] Add reading one archive member by manifest name (name compared with the stored manifest entries, never used as a path; data-model.md → `support_bundle.manifest`) to `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`
- [X] T073 [US3] Add `GET /api/support/bundles/:uid/files` and `GET /api/admin/support/bundles/:uid/files` to `pkg/services/supportbundles/supportbundlesimpl/api_org.go` per `contracts/http-api.md` (File): the inert-delivery headers (invariant 12), 404 when the name is not in the manifest, the bundle is not `complete` or it is encrypted, 413 above the 10 MiB viewer limit (R16); `files` and `failedCollectors` on the single-bundle response, absent for encrypted bundles
- [X] T074 [P] [US3] Add handler tests in `pkg/services/supportbundles/supportbundlesimpl/api_files_test.go`: exact headers; `../../etc/passwd` and an unknown name → 404; encrypted bundle → 404 and no `files`; other org → the same 404; oversized file → 413

### Frontend for User Story 3

- [X] T075 [US3] Add the file endpoint (text response) and the single-bundle query with manifest to `public/app/features/support-bundles/api/supportApi.ts`
- [X] T076 [P] [US3] Create the file list (including failed collectors) in `public/app/features/support-bundles/viewer/FileList.tsx` and the read-only text view rendering content only as React text nodes in `public/app/features/support-bundles/viewer/TextFileView.tsx`
- [X] T077 [P] [US3] Create Copy as cURL (method, address, non-secret headers and body, with a named placeholder such as `<AUTHORIZATION_BEARER_TOKEN>` for every `masked` entry, shell-quoted) in `public/app/features/support-bundles/viewer/curl.ts` with tests in `public/app/features/support-bundles/viewer/curl.test.ts`
- [X] T078 [US3] Create the exchange-record view (request list, detail pane with headers, timings, certificates, truncation note, text-only body, Copy as cURL) in `public/app/features/support-bundles/viewer/ExchangeRecordView.tsx` (depends on T077)
- [X] T079 [P] [US3] Create the connectivity summary table in `public/app/features/support-bundles/viewer/ConnectivitySummaryTable.tsx`
- [X] T080 [US3] Create the viewer page, taking its data source as a prop so the share page can reuse it, in `public/app/features/support-bundles/viewer/BundleViewerPage.tsx`; add the `/support/bundles/:uid` route in `public/app/routes/routes.tsx` and a View action, not offered for encrypted or unfinished bundles, in `public/app/features/support-bundles/org/BundleList.tsx`
- [X] T081 [P] [US3] Add tests in `public/app/features/support-bundles/viewer/BundleViewerPage.test.tsx` and `public/app/features/support-bundles/viewer/ExchangeRecordView.test.tsx`: each file kind opens in its view; a body containing `<script>` and HTML renders as text with no element created; no View action for an encrypted bundle

**Checkpoint**: User Stories 1 to 3 work; what a bundle holds can be reviewed before it leaves.

---

## Phase 6: User Story 4 - Share a bundle with support through a link (Priority: P4)

**Goal**: A link shown once gives sign-in-free read access to one bundle, with fixed expiry, immediate revocation and a retention hold.

**Independent Test**: Quickstart Scenario 4. A link opens with no session, lists, views and downloads; it stops at once on revoke, on bundle deletion and at its expiry, with the same response as a link that never existed.

### Backend for User Story 4

- [X] T082 [P] [US4] Implement token generation and hashing (R10: `gsb_` + 32 bytes from `crypto/rand`, base64url; hex SHA-256 for data-model.md → `support_bundle_share_link.token_hash`; strict format parsing) in `pkg/services/supportbundles/sharelinks/token.go` with tests in `pkg/services/supportbundles/sharelinks/token_test.go`
- [X] T083 [US4] Implement the link store in `pkg/services/supportbundles/sharelinks/store.go`: insert with the at-most-3-active check inside the transaction, lookup by hash, list by bundle, revoke (data-model.md → `support_bundle_share_link.revoked_at`), download counter update (data-model.md → `support_bundle_share_link.download_count`, `support_bundle_share_link.last_download_at`), active-link counts per bundle; data-model.md → `support_bundle_share_link.expires_at` is written at insert and by no other statement (invariant 8); data-model.md → `support_bundle_share_link.label` and `support_bundle_share_link.org_id` set as defined there
- [X] T084 [P] [US4] Implement the per-source-IP limiter (bounded LRU of `golang.org/x/time/rate` limiters; `share_rate_limit_per_minute`, burst 20) in `pkg/services/supportbundles/sharelinks/ratelimit.go` with `testing/synctest` tests in `pkg/services/supportbundles/sharelinks/ratelimit_test.go`
- [X] T085 [US4] Add the link routes (list, create, revoke) under `/api/support/bundles/:uid/links` and `/api/admin/support/bundles/:uid/links` to `pkg/services/supportbundles/supportbundlesimpl/api_org.go` per `contracts/http-api.md` (Share links): bundle through `authorizeBundle`, share permission, bundle `complete`, share links on (403 when off), 409 at 3 active, label length, the full URL `<root_url>/support/share#gsb_…` returned only in the create response, `activeLinks` on bundle responses, `bundle.shared` and `link.revoked` audit lines, usage counter
- [X] T086 [US4] Implement the public API in `pkg/services/supportbundles/supportbundlesimpl/api_public.go` per `contracts/public-share-api.md`: token from `X-Grafana-Support-Share-Token` only, rate limiter over all three routes with 429 and `Retry-After`, per-request database checks (not revoked, not expired, bundle exists and is `complete`, share links on, toggle on) with no cache, one shared code path producing byte-identical 404s, the four response headers, metadata, inert file (reusing T072's rules) and archive download; download increments the counter, the Prometheus counter and the usage counter and writes the `bundle.sharedDownload` audit line with the label and never the token or hash (invariant 7)
- [X] T087 [US4] Serve the application shell for `GET /support/share` without sign-in (`reqNoAuth`, `hs.Index`) with the four response headers in `pkg/api/api.go`, only when the toggle is on
- [X] T088 [US4] Add the retention hold to cleanup in `pkg/services/supportbundles/supportbundlesimpl/service.go`: a bundle is removed only when its data-model.md → `support_bundle.expires_at` has passed and it has no active link (active as defined for data-model.md → `support_bundle_share_link.revoked_at` and `support_bundle_share_link.expires_at`)
- [X] T089 [P] [US4] Add `TestIntegrationSupportShareLinkStore*` (fourth active link refused under concurrency, revoked and expired links free a slot, links removed with their bundle, hash unique) in `pkg/services/supportbundles/sharelinks/store_test.go`
- [X] T090 [P] [US4] Add public-API tests with `testing/synctest` in `pkg/services/supportbundles/supportbundlesimpl/api_public_test.go`: missing, malformed, unknown, expired and revoked tokens, deleted bundle, share links off and toggle off all give the same bytes and headers; downloads never move the expiry; revoke and delete apply to the next request; rate limit → 429; encrypted bundle → download only; the response reveals no bundle identifier, org, creator or label (FR-037)
- [X] T091 [P] [US4] Add tests in `pkg/services/supportbundles/supportbundlesimpl/api_links_test.go`: the link is returned once and no list field can rebuild it; other org → 404; missing share permission → 403; captured log output of a create and a shared download contains neither the token nor its hash (FR-024, FR-031)
- [X] T092 [P] [US4] Extend `pkg/services/supportbundles/supportbundlesimpl/service_cleanup_test.go`: a bundle past 72 hours with an active link is kept, then removed after the link expires or is revoked (FR-035)

### Frontend for User Story 4

- [X] T093 [US4] Add the link endpoints and the public share endpoints (token sent in the request header, never in a URL) to `public/app/features/support-bundles/api/supportApi.ts`
- [X] T094 [US4] Create the share dialog in `public/app/features/support-bundles/org/ShareLinksModal.tsx`: the pre-share notice of FR-026 with a link to the viewer, optional label, the link shown once with a copy button, the list (label, created, expiry, download count, last download), revoke, the 409 explanation; add the Share action and share-status column, hidden when `supportCenter.shareLinksEnabled` is false or the permission is missing, in `public/app/features/support-bundles/org/BundleList.tsx`
- [X] T095 [US4] Create the anonymous share page in `public/app/features/support-bundles/share/SharePage.tsx` (reads the token from the URL fragment, reuses `viewer/`, shows creation time, expiry, file list, Download; download only when encrypted; one "not available" state for every failure) and add the `/support/share` route with `allowAnonymous: true` and no navigation chrome in `public/app/routes/routes.tsx`
- [X] T096 [P] [US4] Add tests in `public/app/features/support-bundles/org/ShareLinksModal.test.tsx` and `public/app/features/support-bundles/share/SharePage.test.tsx`: notice shown before creation; link visible once and absent after reopening; the token is sent as a header and appears in no request URL; encrypted bundle shows download only
- [X] T097 [P] [US4] Add the Playwright journey (create a link signed in, open it with no session, view a file, copy as cURL, download, revoke, reload → not available) in `e2e-playwright/unauthenticated/support-share.spec.ts`

**Checkpoint**: User Stories 1 to 4 work; a bundle can be handed to support without an attachment.

---

## Phase 7: User Story 5 - Recent server log in instance-wide bundles (Priority: P5)

**Goal**: Instance-wide bundles always carry the most recent server log lines; org bundles do only where the operator has enabled instance diagnostics for org admins.

**Independent Test**: Quickstart Scenario 5. An instance-wide bundle has `server.log` with the header line and masked secrets; an org bundle on a default-configured instance has none.

### Backend for User Story 5

- [X] T098 [P] [US5] Implement the bounded ring (last N lines, each truncated to 4 KiB, logfmt, safe for concurrent writers, snapshot oldest first) in `pkg/infra/log/ringbuffer.go` with tests in `pkg/infra/log/ringbuffer_test.go`
- [X] T099 [US5] Add the ring as an extra sink that receives lines passing the current level and filters, off until switched on with a line count, with an accessor for the current level, in `pkg/infra/log/log.go`; tests in `pkg/infra/log/log_test.go`
- [X] T100 [US5] Implement and register the `serverlog` collector (instance scope, always included; `server.log` with the header line of `contracts/bundle-contents.md` naming the replica, level and line count) in `pkg/services/supportbundles/supportbundlesimpl/serverlog_collector.go`
- [X] T101 [US5] Switch the ring on at startup when the feature is active and `server_log_lines > 0` in `pkg/services/supportbundles/supportbundlesimpl/service.go`, and add `serverlog` to the org-bundle always-included allowlist only when `org_admin_instance_diagnostics` is true in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`
- [X] T102 [P] [US5] Add tests in `pkg/services/supportbundles/supportbundlesimpl/serverlog_collector_test.go`: instance-wide bundle holds up to the configured lines with the header; an org bundle has no `server.log` by default and has it with the setting on; lines carrying a `gsb_` token, password, bearer token, session identifier and URL credentials are masked in the archived file (FR-025)

### Frontend for User Story 5

- [X] T103 [US5] Show the note that the server log is available in instance-wide bundles, when `supportCenter.instanceDiagnosticsForOrgAdmins` is false, in `public/app/features/support-bundles/org/CreateBundleForm.tsx`, with a test in `public/app/features/support-bundles/org/CreateBundleForm.test.tsx`

**Checkpoint**: User Stories 1 to 5 work.

---

## Phase 8: User Story 6 - Apply a signed diagnostic recipe (Priority: P6)

**Goal**: A recipe signed by a built-in or instance publisher is verified, shown in plain language and applied: temporary logging changes on every replica, endpoint and collector additions, and a delayed bundle, with a status card and Stop now.

**Independent Test**: Quickstart Scenario 6. A recipe signed with a test key registered as an instance publisher raises the named loggers on every replica, counts down, restores at the deadline and produces the follow-up bundle; a tampered, expired, unknown-publisher or over-limit recipe is refused with nothing changed.

### Backend for User Story 6

- [X] T104 [P] [US6] Implement strict envelope and payload decoding with every size, field and limit of `contracts/recipe-format.md` (unknown fields and step types refused, at most one `bundle` step, `endpoint` and `collector` steps need one) in `pkg/services/supportbundles/recipes/envelope.go`
- [X] T105 [P] [US6] Add the built-in publisher list (empty until the key of R12 is supplied; no key is invented) in `pkg/services/supportbundles/recipes/builtin_publishers.go`
- [X] T106 [P] [US6] Parse `[support_bundles.publisher.<id>]` sections into instance publishers (32-byte Ed25519 key, fingerprint and key identifier derived as for data-model.md → `support_publisher.fingerprint` and `support_publisher.key_id`; a malformed key or duplicate name is logged as an error and skipped) in `pkg/services/supportbundles/publishers/instance.go` with tests in `pkg/services/supportbundles/publishers/instance_test.go`
- [X] T107 [US6] Implement the scoped lookup in `pkg/services/supportbundles/publishers/lookup.go` (invariant 10): candidates for a key identifier in a context, built-in and instance first, then the applying org's entries through an interface that User Story 7 implements; instance context never includes org entries
- [X] T108 [US6] Implement the single verification function used by both `verify` and `apply`, in the order of `contracts/recipe-format.md` (Verification order) with the refusal codes of `contracts/http-api.md` (Recipes), plus the server-written plain-language step summaries and notices, in `pkg/services/supportbundles/recipes/verify.go` (depends on T104, T107; collector scope from the registry, endpoint validation from T060)
- [X] T109 [P] [US6] Add the level-override API to `pkg/infra/log/log.go`: a function that takes a map of logger name to level and layers it over the configured filters, can only raise verbosity, and restores the configured level when an entry is absent; tests in `pkg/infra/log/log_test.go`
- [X] T110 [US6] Implement the override store (insert per logging step, read rows not yet ended, delete by run, delete all, delete expired) in `pkg/services/supportbundles/logoverrides/store.go`, using data-model.md → `support_log_override.run_uid`, `support_log_override.step_index`, `support_log_override.logger`, `support_log_override.level`, `support_log_override.ends_at` as defined there
- [X] T111 [US6] Implement the 10-second poller that computes the most verbose level per logger from the store on the replica's own clock and hands it to T109, clears overrides when the feature is off, and offers the startup reset, in `pkg/services/supportbundles/logoverrides/poller.go` (R14)
- [X] T112 [US6] Implement the run store in `pkg/services/supportbundles/recipes/runs_store.go`: insert with data-model.md → `support_recipe_run.active_key` making "already active" a constraint violation, list and get filtered by org (data-model.md → `support_recipe_run.org_id`, `support_recipe_run.scope`), step updates in the JSON of data-model.md → `support_recipe_run.steps`, conditional claim of a due bundle step, end of run clearing `active_key` and setting data-model.md → `support_recipe_run.state` and `support_recipe_run.ended_at`, with publisher columns data-model.md → `support_recipe_run.publisher_type`, `support_recipe_run.publisher_name`, `support_recipe_run.publisher_fingerprint` taken from the payload verified during apply
- [X] T113 [US6] Implement apply and stop in `pkg/services/supportbundles/recipes/service.go`: apply re-runs T108 on the envelope it is given and consults nothing from an earlier verify (invariant 9), refuses a duplicate active run with `recipe.alreadyActive`, inserts the run and the override rows in one transaction, stores `share: true` on the bundle step without creating a link; stop deletes the run's overrides, cancels pending steps and ends the run as `stopped`
- [X] T114 [US6] Implement the 30-second scheduler in `pkg/services/supportbundles/recipes/scheduler.go` (R15): mark logging steps `done` at `endsAt`; claim due bundle steps; re-check toggle, support bundles, org bundles and that the applier still exists, is enabled and holds the create permission or instance entitlement, cancelling with the reason otherwise (FR-047); create the bundle through the normal create path with the run's org and scope, the folded endpoint and collector steps and data-model.md → `support_bundle.recipe_run_uid`; record data-model.md → `support_recipe_run.bundle_uid`; complete the run when all steps are final
- [X] T115 [US6] Wire recipes into `pkg/services/supportbundles/supportbundlesimpl/service.go`: start the poller and scheduler, end every active logging step and delete its rows at startup with the reason "server restart" (R14), delete expired override rows in cleanup, restore levels when the feature is off; update providers and run `make gen-go` (`pkg/server/wire_gen.go`)
- [X] T116 [US6] Add the recipe routes (verify, apply, runs list, run, stop) under `/api/support/recipes` and `/api/admin/support/recipes` to `pkg/services/supportbundles/supportbundlesimpl/api_org.go` per `contracts/http-api.md` (Recipes): 422 with `code` and `message`, 409 for `recipe.alreadyActive`, runs of another org answered as not found, a server admin may stop any run through the admin route, `canShare` computed as the contract states, `recipe.applied` and `recipe.stopped` audit lines, per-publisher-type usage counter
- [X] T117 [P] [US6] Add a recipe signer and key generator for tests to `pkg/services/supportbundles/supportbundlestest/recipes.go`
- [X] T118 [P] [US6] Add table-driven verification tests with generated keys in `pkg/services/supportbundles/recipes/verify_test.go`: one altered payload byte, past `expiresAt`, unknown key, unknown step type, unknown field, 21 steps, `durationMinutes` 1441, `delayMinutes` 1441, bad logger name or level, two bundle steps, endpoint step without a bundle step, logging by an org admin with the setting off and on, instance-scoped collector in an org, invalid endpoint; each returns its code (SC-012); built-in and instance candidates are tried before org ones
- [X] T119 [P] [US6] Add apply and run tests in `pkg/services/supportbundles/recipes/service_test.go` and `TestIntegrationSupportRecipeRunStore*` in `pkg/services/supportbundles/recipes/runs_store_test.go`: apply verifies again and refuses a recipe that expired or whose publisher was removed after preview; a refused apply leaves no run and no override row; a second apply of the same recipe is refused until the first ends; no link row exists after a bundle step with `share: true`
- [X] T120 [P] [US6] Add override tests with `testing/synctest` and two poller instances over one store in `pkg/services/supportbundles/logoverrides/poller_test.go`: applied on both within one poll, most verbose wins for two runs on one logger, ends on time with the applying instance stopped, Stop now, startup reset, feature off, a less verbose level has no effect (SC-011)
- [X] T121 [P] [US6] Add scheduler tests with `testing/synctest` in `pkg/services/supportbundles/recipes/scheduler_test.go`: the bundle step runs at `dueAt` with the run's org and scope; it is cancelled with a reason when the toggle, org bundles or the applier's permission is gone; two schedulers never run the same step twice
- [X] T122 [P] [US6] Add handler tests in `pkg/services/supportbundles/supportbundlesimpl/api_recipes_test.go`: refusal codes and statuses, another org's run view and stop → 404, server admin stop through the admin route, `canShare` true only with the share permission, a complete bundle and share links on

### Frontend for User Story 6

- [X] T123 [US6] Add the recipe endpoints (verify, apply, runs, run, stop) for both places to `public/app/features/support-bundles/api/supportApi.ts`
- [X] T124 [P] [US6] Create the review (Verified, publisher display name and type, steps in plain language, server notices including the sign-in-free link notice, refusal message by code, Apply) in `public/app/features/support-bundles/org/RecipeReview.tsx`
- [X] T125 [P] [US6] Create the status card (publisher, applier and time, each step's state and reason, countdown per logging step, Stop now, and a Share action when `canShare` that calls the normal link endpoint and shows the link once) in `public/app/features/support-bundles/org/RecipeRunCard.tsx`
- [X] T126 [US6] Create the Recipes tab (paste or upload, verify, review, list of run cards with polling) in `public/app/features/support-bundles/org/RecipesTab.tsx`; add it to `public/app/features/support-bundles/org/SupportPage.tsx` and, bound to the admin place, to `public/app/features/support-bundles/SupportBundles.tsx`
- [X] T127 [P] [US6] Add tests in `public/app/features/support-bundles/org/RecipeReview.test.tsx` and `public/app/features/support-bundles/org/RecipeRunCard.test.tsx`: publisher type always shown next to the name; share notice shown when a step asks for sharing; refusal messages; countdown with fake timers; Stop now calls the endpoint; Share appears only when `canShare`

**Checkpoint**: User Stories 1 to 6 work with built-in and instance publishers.

---

## Phase 9: User Story 7 - An org trusts its own support team's recipes (Priority: P7)

**Goal**: An org admin adds a publisher key for their own org; recipes signed with it verify in that org only, marked as org-added, and can never drive logging.

**Independent Test**: Quickstart Scenario 7. A key added in org A verifies a recipe in org A and is an unknown publisher in org B; org B can add the same key independently.

### Backend for User Story 7

- [X] T128 [US7] Declare `fixed:support.publishers:writer` with `support.publishers:write`, granted to org Admin and Grafana Admin when `orgBundlesActive` and not declared otherwise, in `pkg/services/supportbundles/supportbundlesimpl/models.go`
- [X] T129 [P] [US7] Implement the name skeleton (NFKC, case folding, marks and punctuation removed, look-alike mapping, mixed-script detection; R13) producing data-model.md → `support_publisher.name_skeleton`, in `pkg/services/supportbundles/publishers/skeleton.go` with tests in `pkg/services/supportbundles/publishers/skeleton_test.go`
- [X] T130 [US7] Implement validation for adding an org publisher (R13) in `pkg/services/supportbundles/publishers/validate.go`: key decodes to a 32-byte Ed25519 public key (data-model.md → `support_publisher.public_key`), name within data-model.md → `support_publisher.display_name`, key not a built-in or instance key, skeleton not equal to a built-in or instance publisher's, no mixed scripts
- [X] T131 [US7] Implement the org publisher store in `pkg/services/supportbundles/publishers/store.go`: add (unique per org on data-model.md → `support_publisher.fingerprint`; data-model.md → `support_publisher.org_id` always the caller's org), list and delete filtered on the caller's org, candidates by data-model.md → `support_publisher.key_id` for one org; plug it into the lookup interface of `pkg/services/supportbundles/publishers/lookup.go`
- [X] T132 [US7] Add the publisher routes to `pkg/services/supportbundles/supportbundlesimpl/api_org.go` per `contracts/http-api.md` (Trusted publishers): org list (built-in and instance read-only plus this org's entries, each with `type`), add, delete of this org's entries only (another org's entry → 404), admin list of built-in and instance publishers, 400 and 409 cases, `publisher.added` and `publisher.removed` audit lines
- [X] T133 [P] [US7] Add `TestIntegrationSupportPublisherStore*` in `pkg/services/supportbundles/publishers/store_test.go` and validation tests in `pkg/services/supportbundles/publishers/validate_test.go`: the same key in two orgs succeeds and each sees only its own row; duplicate in one org refused; instance key refused; imitating names ("Test Support", "Test  Supp0rt") refused; malformed key refused
- [X] T134 [P] [US7] Extend `pkg/services/supportbundles/recipes/verify_test.go` and add `pkg/services/supportbundles/supportbundlesimpl/api_publishers_test.go`: a recipe signed with org A's key verifies in org A as type `org`, is `recipe.unknownPublisher` in org B and at instance level; a logging step from it gives `recipe.loggingNeedsInstancePublisher`; an endpoint and bundle recipe from it is accepted; removing the publisher makes a later apply fail while a running recipe keeps its end time; the routes refuse callers without `support.publishers:write`

### Frontend for User Story 7

- [X] T135 [US7] Add the publisher endpoints to `public/app/features/support-bundles/api/supportApi.ts`
- [X] T136 [US7] Create the Trusted publishers tab (list with type, key identifier and who added it; built-in and instance rows read-only; add form with display name and key; remove; add and remove hidden without `support.publishers:write`; names rendered as plain text) in `public/app/features/support-bundles/org/PublishersTab.tsx` and add it to `public/app/features/support-bundles/org/SupportPage.tsx`
- [X] T137 [P] [US7] Add tests in `public/app/features/support-bundles/org/PublishersTab.test.tsx`: type shown for every row; read-only rows have no remove action; 400 and 409 messages shown; a name containing markup renders as text

**Checkpoint**: All user stories work independently.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, generated files, final validation and rollout (plan phase I)

- [X] T138 [P] Write the Support Center user documentation (org bundles, connectivity check and what is masked, viewer, share links, recipes, trusted publishers, the known gap for externally-run plugins from R6), following `docs/AGENTS.md`, under `docs/sources/troubleshooting/support-center/`
- [X] T139 [P] Document the new `[support_bundles]` settings, the publisher sections, what `server_admin_only = false` grants (R3) and the proxy note for extra endpoints (R8) in `docs/sources/setup-grafana/configure-grafana/_index.md`
- [X] T140 [P] Document the `support.bundles:share` and `support.publishers:write` actions and the `fixed:support.publishers:writer` role in the reference pages under `docs/sources/administration/roles-and-permissions/access-control/`
- [X] T141 Run `make i18n-extract`, `make gen-feature-toggles` and `make gen-go` and confirm no diff remains in `public/locales/en-US/grafana.json`, `pkg/services/featuremgmt/` and `pkg/server/wire_gen.go`
- [X] T142 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and the automated checks of `specs/001-support-center/quickstart.md` (Automated checks), fixing what they report; review new code comments against `AGENTS.md` (why only, no links)
- [ ] T143 Add the Grafana Labs Support public key to `pkg/services/supportbundles/recipes/builtin_publishers.go` once Grafana Labs Support and Security supply it (R12); blocked on that input and required before public preview
- [ ] T144 Walk through Scenarios 1 to 7 and the switch-off checks of `specs/001-support-center/quickstart.md` on a two-org instance, and the HA step of Scenario 6 on two backends sharing one PostgreSQL database
- [ ] T145 For the 13.5 change only: set `supportCenter` to public preview and on by default in `pkg/services/featuremgmt/registry.go`, regenerate with `make gen-feature-toggles`, and add the upgrade notes (custom-role holders and instance-wide access, R3; restart ends logging steps, R14; toggle changes need a restart, R4 and R9) under `docs/sources/upgrade-guide/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks every user story
- **User Stories (Phases 3 to 9)**: All depend on Foundational; see below for dependencies between stories
- **Polish (Phase 10)**: Depends on the stories being delivered; T145 is a separate, later change

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 (P1) ─┬─▶ US2 (P2) ─┐
                                   ├─▶ US3 (P3) ─┼─▶ US4 (P4)
                                   ├─▶ US5 (P5)  │
                                   └─────────────┴─▶ US6 (P6) ─▶ US7 (P7)
```

- **US1 (P1)**: After Foundational. No dependency on other stories.
- **US2 (P2)**: After US1 (needs org-scoped bundles, `authorizeBundle` and scope enforcement). Testable alone by unpacking the downloaded archive.
- **US3 (P3)**: After US1. Shows US2's exchange records and summary when present, but text and JSON files make it testable without US2.
- **US4 (P4)**: After US3 (the share page reuses the viewer and the file-reading rules of T072). US2 should be merged first so that what becomes reachable without sign-in is already masked.
- **US5 (P5)**: After US1. Independent of US2 to US4 in code; ordered after US4 as the spec prioritises.
- **US6 (P6)**: After US1 and US2 (endpoint validation, T060). Uses US4 for the Share action on the status card and US5's setting for org-admin logging steps; without them those two paths are simply unavailable.
- **US7 (P7)**: After US6.

### Within Each User Story

- Backend before frontend (separate pull requests; the frontend needs the routes)
- Stores and packages before the service, the service before the routes
- Tests accompany the code they cover and must pass before the story's checkpoint
- Tasks that touch `supportbundlesimpl/api_org.go`, `supportbundlesimpl/service.go`, `supportbundlesimpl/service_bundle.go`, `api/supportApi.ts`, `org/BundleList.tsx` or `routes/routes.tsx` are sequential with each other

### Parallel Opportunities

- Phase 2: the four migration files (T006 to T009); redaction (T014, T015), metrics, audit and usage stats (T018 to T020); the frontend types (T026, T027)
- US1: collectors (T036, T037), navigation (T039), org deletion (T040) and all test files (T041 to T044) once the routes exist; frontend components T046, T047, T049, T050
- US2: recorder (T053), `CheckHealth` pass-through (T056), both redaction passes (T057, T058), destination rules (T059), validation (T060) and summary (T063)
- US3: viewer components T076, T077, T079
- US4: token (T082) and limiter (T084); the four test files (T089 to T092)
- US5: the ring (T098) alongside nothing else in `pkg/infra/log/log.go`
- US6: envelope (T104), built-in list (T105), instance publishers (T106), log override API (T109), test signer (T117); frontend T124 and T125
- US7: skeleton (T129); tests T133, T134
- After US1, US2, US3 and US5 can be worked on by different people at the same time

---

## Parallel Example: User Story 1

```bash
# Backend, after T034 and T035 (routes) are in place:
Task: "Org-aware plugin collector in pkg/services/supportbundles/supportbundlesimpl/collectors.go"            # T036
Task: "Org-aware folder statistics collector in pkg/services/folder/folderimpl/folder.go"                     # T037
Task: "Navigation entries in pkg/services/navtree/navtreeimpl/navtree.go and admin.go"                        # T039
Task: "Org deletion rows in pkg/services/org/orgimpl/store.go"                                                # T040
Task: "Tenant isolation handler tests in pkg/services/supportbundles/supportbundlesimpl/api_org_test.go"      # T041
Task: "Legacy-route entitlement tests in pkg/services/supportbundles/supportbundlesimpl/api_test.go"          # T042

# Frontend, after T045 (endpoints):
Task: "Bundle list in public/app/features/support-bundles/org/BundleList.tsx"                                 # T046
Task: "Create form in public/app/features/support-bundles/org/CreateBundleForm.tsx"                           # T047
Task: "Frontend nav sections in public/app/core/navtree/sections/admin.navEntry.ts"                           # T049
Task: "Instance page relabel and columns in public/app/features/support-bundles/SupportBundles.tsx"           # T050
```

## Parallel Example: User Story 2

```bash
Task: "Recorder extensions in pkg/infra/httpclient/harcapture/harcapture.go"                                  # T053
Task: "CheckHealth pass-through in pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go" # T056
Task: "Exchange-record redaction in pkg/services/supportbundles/redact/har.go"                                # T057
Task: "Known-value redaction in pkg/services/supportbundles/redact/knownvalues.go"                            # T058
Task: "Destination rules in pkg/services/supportbundles/connectivity/destination.go"                          # T059
Task: "Request validation in pkg/services/supportbundles/connectivity/validate.go"                            # T060
```

## Parallel Example: User Story 6

```bash
Task: "Strict envelope and payload decoding in pkg/services/supportbundles/recipes/envelope.go"               # T104
Task: "Built-in publisher list in pkg/services/supportbundles/recipes/builtin_publishers.go"                  # T105
Task: "Instance publishers from configuration in pkg/services/supportbundles/publishers/instance.go"          # T106
Task: "Level-override API in pkg/infra/log/log.go"                                                            # T109
Task: "Recipe signer for tests in pkg/services/supportbundles/supportbundlestest/recipes.go"                  # T117
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1 (backend change, then frontend change)
4. **STOP and VALIDATE**: Quickstart Scenario 1 and the tenant-isolation tests (T041 to T043)
5. Ship behind `supportCenter` (off)

### Incremental Delivery

Each step is one backend and one frontend pull request behind the toggle, validated with its quickstart scenario:

1. Setup + Foundational → toggle-off behaviour proven unchanged (T022)
2. US1 → org bundles with the tenant boundary (MVP)
3. US2 → connectivity results, credentials masked, destinations restricted
4. US3 → viewer
5. US4 → share links (only after US2 and US3 are merged)
6. US5 → server log excerpt
7. US6 → recipes with built-in and instance publishers
8. US7 → org publishers
9. Polish → documentation, final validation, then the 13.5 toggle change (T145)

### Parallel Team Strategy

1. The team completes Setup and Foundational together, then US1
2. After US1: one developer on US2, one on US3, one on US5
3. US4 starts when US2 and US3 are merged; US6 when US2 is merged; US7 after US6

---

## Notes

- [P] tasks touch different files and do not depend on unfinished tasks
- Field constraints are not repeated in tasks: `data-model.md → table.column` points at the canonical definition
- The six decisions marked **REVIEW** in research.md (R3 twice, R6, R8, R12, R14) stand as written; the tasks implement them and T138, T139 and T145 document them
- Backend and frontend changes go in separate pull requests; commit after each task or logical group; do not `git push` without explicit human approval
- Stop at any checkpoint to validate the story on its own
