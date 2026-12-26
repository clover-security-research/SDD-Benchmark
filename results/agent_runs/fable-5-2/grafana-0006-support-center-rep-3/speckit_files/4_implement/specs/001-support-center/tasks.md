---

description: "Task list for implementing Support Center"
---

# Tasks: Support Center — self-service support bundles, connectivity checks, share links and diagnostic recipes

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD, but the plan's gates (`AGENTS.md`: "Write tests for new functionality") and research R23 require tests for every new package and name the tests that carry the feature's guarantees. Test tasks are listed first in each story; write them with, or before, the code they cover, and ship them in the same pull request.

**Organization**: Tasks are grouped by user story. Inside each story, backend and frontend tasks are separate groups because they ship as separate pull requests (`AGENTS.md`; plan.md "Delivery order").

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US7)
- Exact file paths are given in every task
- **R<n>** refers to a decision in `research.md`; **FR-<n>** and **SC-<n>** to `spec.md`
- A field written as `Entity.field` with "data-model.md" refers to that field's definition in `data-model.md`, which is the source for its type, length, nullability, allowed values and rules. Tasks do not repeat those rules

## Path Conventions

Monorepo web application (plan.md "Project Structure"):

- Backend: `pkg/services/supportbundles/` (referred to below as `SB/`), `pkg/infra/log/`, `pkg/infra/httpclient/harcapture/`, `pkg/middleware/`, `pkg/setting/`, `pkg/api/`
- Frontend: `public/app/features/support-bundles/` (referred to below as `FE/`), `public/app/routes/routes.tsx`, `public/app/types/`
- `SB/supportbundlesimpl/` is abbreviated `SB/impl/`

Rules that apply to every task:

- Everything new is unreachable when the `grafana.supportCenter` toggle is off (FR-043); the existing tests in `SB/impl/` and `SB/bundleregistry/` stay unchanged and green (SC-011).
- Go: `testing/synctest` for anything that depends on time; only the four SQL store tests are named `TestIntegration*`.
- Frontend: function components, `useStyles2`, RTK Query, `@grafana/i18n` for every string; tests follow the `frontend-testing-strategy` skill and run with `pnpm exec jest --no-watch <path>`.
- Comments only where they explain why; no links in code comments.
- Do not run `git push` without explicit human approval.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The toggle, the settings and the shared types everything else compiles against

- [X] T001 Register the feature toggle `grafana.supportCenter` in `pkg/services/featuremgmt/registry.go` as decided in R1 (stage experimental, owner `identityAccessTeam`, `RequiresRestart: true`, frontend-visible, expression `false`), run `make gen-feature-toggles`, and keep `go test -run TestFeatureToggle ./pkg/services/featuremgmt/...` green
- [X] T002 [P] Add typed `[support_bundles]` settings in new file `pkg/setting/setting_support_bundles.go` (read from `pkg/setting/setting.go`): the three existing keys and the six new ones with the defaults, limits and invalid-value behaviour of `contracts/configuration-and-access.md` "Settings", including parsing `recipe_publisher_keys` entries (split at the last colon, skip and log an unparsable entry by display name); unit tests in `pkg/setting/setting_support_bundles_test.go`
- [X] T003 [P] Document the six new `[support_bundles]` keys with their defaults in `conf/defaults.ini` and `conf/sample.ini`, following the wording of `contracts/configuration-and-access.md` "Settings"
- [X] T004 [P] Add the new actions (`support.bundles:share`, `support.bundles.instance:access`, `support.publishers:read`, `support.publishers:write`) to `public/app/types/accessControl.ts`, and the new bundle, collector, file, share link, publisher, recipe and run types of `contracts/http-api.md` to `public/app/types/supportBundles.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Org partitions, the single access-checked lookup and the server-side scope decision. Every story depends on these, and they are where FR-004 and FR-005 are enforced

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Extend `pkg/services/supportbundles/interface.go` (R7): a `Scope` type with `org` and `instance`, `Collector.Scope` (zero value means `instance`), optional `Collector.ItemsFn` returning several files, `BundleContext` (org, scope, requester, connectivity options) with `WithBundleContext` / `BundleContextFrom`, and the new `Bundle` fields. Field definitions: data-model.md `Support bundle.uid`, `Support bundle.state`, `Support bundle.creator`, `Support bundle.createdAt`, `Support bundle.expiresAt`, `Support bundle.tarBytes`, `Support bundle.orgId`, `Support bundle.scope`, `Support bundle.creatorId`, `Support bundle.collectors`, `Support bundle.size`, `Support bundle.encrypted`, `Support bundle.builtBy`, `Support bundle.recipeRunUid`, and `Collector.uid`, `Collector.displayName`, `Collector.description`, `Collector.includedByDefault`, `Collector.default`, `Collector.scope`. The existing `Fn` signature and `Service` interface must not change, so collectors registered outside this repository compile unchanged
- [X] T006 Add actions, fixed roles and grants in `pkg/services/supportbundles/supportbundlesimpl/models.go` and their registration in `pkg/services/supportbundles/supportbundlesimpl/service.go`, exactly as the "Permissions" tables (groups A and B) of `contracts/configuration-and-access.md` and R4; with the toggle off, grants are as today (depends on T001, T002)
- [X] T007 Rework `pkg/services/supportbundles/supportbundlesimpl/store.go` (R2): records in namespace `supportbundle` partitioned by org, archives of new bundles in namespace `supportbundle.data` under the same org and key, records with an inline archive still readable, list methods that never load archives, delete that removes record and archive, and an unexported unchecked lookup. Old records take the defaults of data-model.md `Support bundle.orgId` and `Support bundle.scope`; `Support bundle.tarBytes` is read but never written; apply the partition rule in data-model.md "Support bundle" Rules (a record whose `orgId` differs from its partition is not found) (depends on T005)
- [X] T008 Create `pkg/services/supportbundles/supportbundlesimpl/access.go` (R5): `resolveAccess(requester) → {orgID, instance}` from `support.bundles.instance:access`, and `getForCaller(ctx, access, uid)` as the only exported-to-handlers way to obtain a bundle; every failure returns `ErrBundleNotFound` (depends on T006, T007)
- [X] T009 Replace the create path in `pkg/services/supportbundles/supportbundlesimpl/service.go` with one `Create` command used by HTTP now and by recipe steps later (R6): decide scope from the request and the caller's access, reject unknown collectors and collectors not allowed for the scope, honour `org_bundles_enabled`, store in the right partition, and record `Support bundle.orgId`, `Support bundle.scope`, `Support bundle.creatorId`, `Support bundle.collectors` and `Support bundle.recipeRunUid` (data-model.md); typed errors distinguish the 400 and 403 cases of `contracts/http-api.md` "POST /api/support-bundles"; nothing is stored when a request is rejected (depends on T008)
- [X] T010 Update `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`: put `BundleContext` into the context given to collectors, run only collectors allowed for the bundle's scope plus the always-included ones, support `ItemsFn`, write the archive through the store's archive namespace, and set `Support bundle.size`, `Support bundle.encrypted` and `Support bundle.builtBy` (data-model.md) on completion (depends on T007, T009)
- [X] T011 Update the five existing handlers in `pkg/services/supportbundles/supportbundlesimpl/api.go` to use `resolveAccess` and `getForCaller`: `scope` query on list and collectors, `scope` in the create body, the added response fields, identical redirect on download for "no access" and "missing", `404` and `409` on delete — as `contracts/http-api.md` "Bundles"; with the toggle off the handlers behave exactly as today (depends on T008, T009, T010)
- [X] T012 [P] Add `supportCenter: { orgBundlesEnabled, shareLinksEnabled, bundlesEncrypted, connectivityMaxEndpoints }` to the boot configuration in `pkg/api/dtos/frontend_settings.go` and `pkg/api/frontendsettings/frontendsettings.go`, only when the toggle is on (`contracts/configuration-and-access.md` "Frontend settings") (depends on T002)
- [X] T013 [P] Add the optional `supportCenter` boot-config field to `packages/grafana-data/src/types/config.ts` and `packages/grafana-runtime/src/config.ts`, next to `supportBundlesEnabled`
- [X] T014 [P] Create the RTK Query API `public/app/features/support-bundles/api/supportCenterApi.ts` with the bundle endpoints (list with `scope`, create, collectors with `scope`, delete) and tag invalidation, and register its reducer and middleware in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts` the way other RTK Query APIs are registered (depends on T004)
- [X] T015 [P] Unit tests in `pkg/services/supportbundles/supportbundlesimpl/store_test.go` with an in-memory key-value store: org partitioning, defaults for a pre-upgrade record with an inline archive, partition mismatch treated as not found, list does not read the archive namespace (covers T007)
- [X] T016 [P] Unit tests in `pkg/services/supportbundles/supportbundlesimpl/access_test.go`: org caller reaches only its own partition, instance caller reaches partition 0 and every org, a known identifier from another org gives `ErrBundleNotFound` (covers T008)
- [X] T017 [P] Table test for the scope decision in `pkg/services/supportbundles/supportbundlesimpl/service_test.go`: every row of R6 and of the 400/403 table in `contracts/http-api.md`, asserting that a rejected request stores nothing (covers T009)

**Checkpoint**: Foundation ready. With the toggle off the product behaves as today; with it on, bundles are partitioned and every existing route is access-checked

---

## Phase 3: User Story 1 - Org admin creates a support bundle for their own org (Priority: P1) 🎯 MVP

**Goal**: An org admin creates, lists, downloads and deletes bundles of their own org from Administration → Support, with org-only content and no reach into other orgs or the instance

**Independent Test**: quickstart.md Scenario 1 — as an admin of Org A only: create from the org page, download, confirm Org A-only content, and confirm every refusal listed there (instance collector → 400, instance scope → 403, Org B's and instance bundles → same answer as missing, Viewer → 403)

### Tests for User Story 1

- [X] T018 [P] [US1] Isolation matrix test in `pkg/services/supportbundles/supportbundlesimpl/api_isolation_test.go` (R23, SC-005): every registered support route × {admin of org A, admin of org B, server admin, editor, anonymous} × {bundle of A, bundle of B, instance bundle}; the test enumerates the routes the service registers and fails on any route it has no expectation for, so later stories must extend it
- [X] T019 [P] [US1] Collector tests in `pkg/services/supportbundles/supportbundlesimpl/collectors_test.go`: with two orgs, `plugins` output for an org-scoped bundle holds only that org's plugin settings and is unchanged for an instance-wide bundle; `basic` carries `built_by`, `bundle_scope`, `bundle_org_id`; the collector list for scope `org` is exactly `basic`, `plugins`, `folder-stats` at this stage
- [X] T020 [P] [US1] Test in `pkg/services/folder/folderimpl/folder_test.go` that the `folder-stats` collector reports only the bundle's org when `BundleContext` says org scope, and all orgs as today otherwise
- [X] T021 [P] [US1] Component tests `public/app/features/support-bundles/components/BundleList.test.tsx` and `public/app/features/support-bundles/components/CollectorPicker.test.tsx`: rows show state, creator, size, expiry and share status newest first; row actions follow permissions; always-included collectors are checked and cannot be removed; only the collectors returned for the page's scope are offered
- [X] T022 [P] [US1] Page tests `public/app/features/support-bundles/pages/OrgSupportPage.test.tsx` and `public/app/features/support-bundles/pages/NewBundlePage.test.tsx`: the org page requests `scope=org`, submitting the form posts `scope: "org"` with the selected collectors, a server 400 is shown to the user, and the page is unavailable when `orgBundlesEnabled` is false

### Implementation for User Story 1 — backend (plan slice 1)

- [X] T023 [US1] Classify and limit the built-in collectors in `pkg/services/supportbundles/supportbundlesimpl/collectors.go` per the table in R7: `basic` scope `org` with `built_by`, `bundle_scope` and `bundle_org_id` added (`contracts/bundle-files.md` "basic.json"); `plugins` scope `org`, limited to the bundle's org when `BundleContextFrom(ctx)` says org scope; `settings`, `usage-stats` and `db` left at `instance` (FR-003, FR-008)
- [X] T024 [P] [US1] Give the `folder-stats` collector scope `org` and limit it to the bundle's org for org-scoped bundles in `pkg/services/folder/folderimpl/folder.go`; output for instance-wide bundles stays as it is (FR-008)
- [X] T025 [US1] Write the audit lines `Support bundle created`, `Support bundle downloaded` and `Support bundle deleted` with the keys of `contracts/configuration-and-access.md` "Audit log lines" in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go` (FR-045)
- [X] T026 [US1] Register the page routes `/org/support`, `/org/support/create` and `/org/support/bundles/:uid` (toggle on and `org_bundles_enabled = true`) with the permissions of the "Pages and navigation" table in `pkg/services/supportbundles/supportbundlesimpl/api.go`
- [X] T027 [US1] Add **Support** under Administration in `pkg/services/navtree/navtreeimpl/admin.go` for callers holding `support.bundles:read` or `:create` when the toggle is on and `org_bundles_enabled = true`, with a case in `pkg/services/navtree/navtreeimpl/navtree_test.go`; Editors and Viewers do not see it

### Implementation for User Story 1 — frontend (plan slice 2)

- [X] T028 [P] [US1] Create `public/app/features/support-bundles/components/BundleList.tsx`: the list described under "What each page must show → Bundle list", with optional scope and org columns (used by US2) and row actions Download and Delete gated by permission
- [X] T029 [P] [US1] Create `public/app/features/support-bundles/components/CollectorPicker.tsx`: collectors for a given scope from `supportCenterApi`, always-included ones shown checked and disabled
- [X] T030 [US1] Create `public/app/features/support-bundles/pages/OrgSupportPage.tsx` (Administration → Support, tab Bundles; tabs for Recipes and Trusted publishers are added by US6 and US7) using `BundleList` with `scope=org`, polling while a bundle is pending (depends on T028)
- [X] T031 [US1] Create `public/app/features/support-bundles/pages/NewBundlePage.tsx`, taking the scope from its route, using `CollectorPicker` and showing server validation errors (depends on T029)
- [X] T032 [US1] Add the routes `/org/support`, `/org/support/create` to `public/app/routes/routes.tsx`, present only when the toggle is on and `config.supportCenter.orgBundlesEnabled` is true
- [X] T033 [US1] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`

**Checkpoint**: User Story 1 works on its own — quickstart.md Scenario 1 passes

---

## Phase 4: User Story 2 - Server admin keeps creating instance-wide bundles (Priority: P1)

**Goal**: The existing page lives on as Server admin → Support; existing scripts, bundles and download links keep working for people with instance access

**Independent Test**: quickstart.md Scenario 2 — a body in today's format creates an instance-wide bundle with `orgId: 0`; the server admin list shows all bundles; an org admin cannot reach the instance bundle; with the toggle off the existing test suite passes unchanged and the new routes answer 404

### Tests for User Story 2

- [X] T034 [P] [US2] Handler tests in `pkg/services/supportbundles/supportbundlesimpl/api_test.go`: today's request body from a caller with instance access creates an instance-wide bundle and the response adds `orgId` and `scope`; a bundle stored in the pre-upgrade format is listed as instance-wide, is invisible to an org admin, and downloads through its old address for an instance caller; `scope=instance` and `scope=all` without instance access → 403 (FR-007, FR-010)
- [X] T035 [P] [US2] Grant tests in `pkg/services/supportbundles/supportbundlesimpl/models_test.go`: the four combinations of toggle and `org_bundles_enabled`, and `server_admin_only` true and false, produce the grants of groups A and B; with the toggle off the registrations equal today's
- [X] T036 [P] [US2] Page test `public/app/features/support-bundles/pages/AdminSupportPage.test.tsx`: all bundles are listed with scope and org columns, the New bundle form offers all collectors and posts `scope: "instance"`
- [X] T037 [P] [US2] Route tests in `public/app/routes/routes.test.tsx` for the support routes: with the toggle off the two existing routes render the existing pages; with it on they redirect to `/admin/support` for callers with instance access and to `/org/support` otherwise

### Implementation for User Story 2 — backend (plan slice 1)

- [X] T038 [US2] Register the page routes `/admin/support`, `/admin/support/create` and `/admin/support/bundles/:uid` for callers with instance access in `pkg/services/supportbundles/supportbundlesimpl/api.go`; keep `/support-bundles` and `/support-bundles/create` registered
- [X] T039 [US2] Add **Support** under Server admin for callers with instance access in `pkg/services/navtree/navtreeimpl/admin.go`, and with the toggle on drop the Help → Support bundles entry in `pkg/services/navtree/navtreeimpl/navtree.go` in favour of the new entries (toggle off: unchanged); cover both in `pkg/services/navtree/navtreeimpl/navtree_test.go`
- [X] T040 [US2] Add or update the swagger annotations for the extended bundle routes in `pkg/services/supportbundles/supportbundlesimpl/api.go` if those routes are part of the generated specification, and run `make swagger-gen`

### Implementation for User Story 2 — frontend (plan slice 2)

- [X] T041 [US2] Create `public/app/features/support-bundles/pages/AdminSupportPage.tsx` (Server admin → Support, tab Bundles; the Recipes tab is added by US6) using `BundleList` with scope and org columns
- [X] T042 [US2] Add the routes `/admin/support` and `/admin/support/create` (reusing `NewBundlePage` with instance scope) and the toggle-on redirects from `/support-bundles` and `/support-bundles/create` to `public/app/routes/routes.tsx`; the existing pages and Redux slice stay untouched for the toggle-off path
- [X] T043 [US2] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`

**Checkpoint**: User Stories 1 and 2 both work; `go test ./pkg/services/supportbundles/...` passes with the toggle on and off

---

## Phase 5: User Story 3 - The first bundle answers "can Grafana reach it?" (Priority: P2)

**Goal**: A connectivity collector records each data source health check and each additional endpoint, with credentials masked, destination rules enforced and a pass/fail summary

**Independent Test**: quickstart.md Scenario 3 — one `.har` per Org A data source, `endpoints.har`, a `summary.json` with pass and fail, no credential text anywhere in the archive, and every refused destination rejected with 400 before anything is sent

### Tests for User Story 3

- [X] T044 [P] [US3] Extend `pkg/infra/httpclient/harcapture/harcapture_test.go`: with no options the output is byte-for-byte what it is today; with options, bodies stop at the limit and are flagged, the redactor is applied before an entry is stored, and name resolution, connected address and TLS chain are recorded
- [X] T045 [P] [US3] Fixture tests in `pkg/services/supportbundles/redact/har_test.go`, one per authentication method named in R23 (basic, bearer, API key header, custom secret header, signed request, OAuth token exchange, credentials in URL): no fixture secret survives anywhere in the entry, header and parameter names are kept, `_grafana.masked` lists every masked place, and diagnostic headers such as `X-Scope-OrgID` stay readable (SC-006)
- [X] T046 [P] [US3] Destination policy tests in `pkg/services/supportbundles/connectivity/policy_test.go`: every address class of R13 is refused (including IPv4-mapped forms and the server's own interface addresses), other private addresses are allowed, and the operator validator and whitelist are consulted
- [X] T047 [P] [US3] Prober tests in `pkg/services/supportbundles/connectivity/prober_test.go` against local test servers with the policy injected: redirect to a refused address stops and records a blocked hop, a name that resolves to a refused address is refused at connection time, the 11th redirect stops with `too-many-redirects`, a body is cut at 64 KB and flagged, the 15-second limit (with `testing/synctest`), and no cookie, Grafana header or credential is sent
- [X] T048 [P] [US3] Submission validation tests in `pkg/services/supportbundles/connectivity/validate_test.go`: too many endpoints, non-`http`/`https` scheme, malformed URL, literal refused address, a data source of another org — each rejected naming the entry by position and by URL with user information masked
- [X] T049 [P] [US3] Collector tests in `pkg/services/supportbundles/connectivity/collector_test.go`: an org with no data sources gives empty arrays; a selection limits the checks; checks run five at a time and one that outlives its time box is recorded as failed with the reason (`testing/synctest`); an out-of-process plugin yields `captured: "probe"`; the files and `summary.json` match `contracts/bundle-files.md`
- [X] T050 [P] [US3] Extend `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware_test.go`: capture is installed for `CheckHealth` only when a capture buffer is in the context, and `QueryData` behaviour is unchanged
- [X] T051 [P] [US3] Unit tests `public/app/features/support-bundles/utils/curl.test.ts` and `public/app/features/support-bundles/utils/har.test.ts`: the command matches `contracts/bundle-files.md` "Copy as cURL" (single-quoting with embedded quotes escaped, placeholders for every `masked` entry, hop-by-hop headers left out); Base64 bodies are reported as binary, not decoded to text
- [X] T052 [P] [US3] Component tests `public/app/features/support-bundles/viewer/HarView.test.tsx`, `public/app/features/support-bundles/viewer/ConnectivitySummaryTable.test.tsx` and `public/app/features/support-bundles/components/ConnectivityFields.test.tsx`: request list with detail pane, blocked and failed hops shown with their reason, an HTML response body appears as literal text, one table row per data source and endpoint, and the form allows at most `connectivityMaxEndpoints` URLs and shows a server error next to the offending entry

### Implementation for User Story 3 — backend (plan slice 4)

- [X] T053 [P] [US3] Add options to `pkg/infra/httpclient/harcapture/harcapture.go` (R10): body limit, a redactor called when an entry is built, and connection details from `net/http/httptrace`, written into the `_grafana` extension of `contracts/bundle-files.md`; callers that pass no options behave exactly as before
- [X] T054 [P] [US3] Create `pkg/services/supportbundles/redact/har.go`: the three masking layers of R11 (by name, by known secret value and derived forms, by shape) with the mask `*********`, recording each masked place in `_grafana.masked` (FR-013)
- [X] T055 [US3] Install capture for `CheckHealth` in `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go` in addition to `QueryData` (R10) (depends on T053)
- [X] T056 [P] [US3] Create `pkg/services/supportbundles/connectivity/policy.go`: the connection-time destination rule as a `net.Dialer.Control` function plus the per-hop operator rules (`DataSourceRequestURLValidator`, `data_source_proxy_whitelist`, the instance's own host), returning the block reasons listed in `contracts/bundle-files.md` (R13, FR-021)
- [X] T057 [US3] Create `pkg/services/supportbundles/connectivity/prober.go`: the dedicated client of R13 — proxy from the environment, fixed `User-Agent`, nothing of Grafana's attached, its own redirect loop validating and recording every hop, the per-endpoint time limit and the body limit — producing HAR entries through `harcapture` with the redactor (FR-015) (depends on T053, T054, T056)
- [X] T058 [US3] Create `pkg/services/supportbundles/connectivity/validate.go`: submission-time validation of `connectivity.endpoints` and `connectivity.datasourceUids` (count against `connectivity_max_endpoints`, scheme, syntax, literal addresses, a short name resolution, data sources belonging to the bundle's org), returning an error that names the offending entry (depends on T056)
- [X] T059 [US3] Create `pkg/services/supportbundles/connectivity/healthcheck.go`: run data source health checks with the creator's identity limited to the bundle's org, `orgId` in the contextual log attributes, five at a time with the time boxes of R10, full capture for in-process plugins and the transport probe for out-of-process ones, each data source's secrets handed to the redactor (FR-012) (depends on T054, T055)
- [X] T060 [P] [US3] Create `pkg/services/supportbundles/connectivity/summary.go`: build `connectivity/summary.json` exactly as `contracts/bundle-files.md` specifies, with field names chosen so the bundle-wide redaction step leaves them alone (R12 note) (FR-022)
- [X] T061 [US3] Create `pkg/services/supportbundles/connectivity/collector.go`: the `connectivity` collector (scope `org`, default on, `ItemsFn`) that reads its options from `BundleContext` and returns one `.har` per data source, `endpoints.har` when endpoints were given, and the summary (depends on T057, T059, T060)
- [X] T062 [US3] Accept the optional `connectivity` section in the create request and call `connectivity.Validate` inside `Create` before anything is stored, in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go`; register the collector when the toggle is on; run `make gen-go` if `ProvideService` gains dependencies and `make swagger-gen` if the route is in the generated specification (depends on T058, T061)

### Implementation for User Story 3 — frontend (plan slice 6)

- [X] T063 [P] [US3] Create `public/app/features/support-bundles/utils/har.ts` (typed access to HAR entries and the `_grafana` extension) and `public/app/features/support-bundles/utils/curl.ts` (Copy as cURL per `contracts/bundle-files.md`) (FR-014)
- [X] T064 [US3] Create `public/app/features/support-bundles/viewer/HarView.tsx` and `public/app/features/support-bundles/viewer/HarEntryDetail.tsx`: request list, detail pane (request, response, timing, certificate), **Copy as cURL**; all content as React text nodes — no `dangerouslySetInnerHTML`, no iframes, no automatic links (FR-020) (depends on T063)
- [X] T065 [P] [US3] Create `public/app/features/support-bundles/viewer/ConnectivitySummaryTable.tsx`: one row per data source and endpoint with result, status, name resolution, address, latency and certificate expiry
- [X] T066 [US3] Create `public/app/features/support-bundles/components/ConnectivityFields.tsx` (optional data source selection for the current org, URL fields up to `connectivityMaxEndpoints`) and use it in `public/app/features/support-bundles/pages/NewBundlePage.tsx` when Connectivity is selected
- [X] T067 [US3] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`

**Checkpoint**: quickstart.md Scenario 3 passes by downloading the archive. `HarView` and `ConnectivitySummaryTable` are reached from the browser once the viewer of User Story 4 exists

---

## Phase 6: User Story 4 - The first bundle includes the recent server log and can be read in the browser (Priority: P2)

**Goal**: Every bundle carries a log excerpt (filtered to the org for org-scoped bundles), every file passes one redaction step, and a finished bundle can be read in the browser as inert text

**Independent Test**: quickstart.md Scenario 4 — the instance-wide bundle holds up to 2,000 lines, the org-scoped one starts with the "Filtered excerpt" line and holds no line of another org, file responses carry the protective headers, and an encrypted bundle can only be downloaded

### Tests for User Story 4

- [X] T068 [P] [US4] Ring tests in `pkg/infra/log/ring_test.go`: capacity bound and overwrite order, zero capacity holds nothing, org attribution from an explicit `orgId`, `org_id` or `orgID` key and `0` when absent, each line stored once at the most verbose configured level, and the scrub hook is applied to every line; the existing `pkg/infra/log` tests stay unchanged
- [X] T069 [P] [US4] Tests in `pkg/services/supportbundles/sharelinks/maskpath_test.go` for both path forms of R9, with and without trailing segments and query strings, and for text that contains several paths
- [X] T070 [P] [US4] Extend `pkg/middleware/loggermw/logger_test.go` and `pkg/middleware/request_tracing_test.go`: the token segment of a share path never appears in the logged path, the logged referer or the span attributes (FR-017)
- [X] T071 [P] [US4] Tests in `pkg/services/supportbundles/redact/redact_test.go`: JSON and HAR string values under keys containing `password`, `secret`, `token` or `key` are masked case-insensitively at any depth; numbers, booleans and nulls are untouched (a `…keys.count` number survives); `key=value` and `key: value` pairs in text files are masked; share paths are scrubbed (R12, FR-018)
- [X] T072 [P] [US4] Tests in `pkg/services/supportbundles/supportbundlesimpl/serverlog_collector_test.go` and an addition to `pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go`: the whole ring for an instance-wide bundle; for an org-scoped bundle only that org's lines under the first-line comment of `contracts/bundle-files.md` with the right counts; fewer lines than capacity is fine; no collector's file reaches the archive without passing `redact.File`
- [X] T073 [P] [US4] Tests in `pkg/services/supportbundles/supportbundlesimpl/viewer_test.go`: listing kinds; a path must equal an archive entry (traversal forms and absolute paths → 404); the response headers of `contracts/http-api.md`; `415` for binary; truncation at 5 MB with `X-Grafana-Truncated`; `409` for bundles that are not complete or are encrypted; and add the two file routes to `pkg/services/supportbundles/supportbundlesimpl/api_isolation_test.go`
- [X] T074 [P] [US4] Component tests `public/app/features/support-bundles/viewer/BundleViewer.test.tsx` and `public/app/features/support-bundles/viewer/TextFileView.test.tsx`: each file kind opens in its view, markup in file content is shown as literal text, a truncated file says so, binary files are listed but not opened, and an encrypted bundle shows the explanation with Download only

### Implementation for User Story 4 — backend (plan slices 3 and 5)

- [X] T075 [P] [US4] Create `pkg/infra/log/ring.go` and add it as one more sink in `initialize()` in `pkg/infra/log/log.go` (R8): a bounded ring with settable capacity and a settable scrub function (so this module does not import `pkg/services`), entries defined by data-model.md `Server log entry.time`, `Server log entry.level`, `Server log entry.logger`, `Server log entry.line` and `Server log entry.orgId`; with zero capacity the manager behaves as today
- [X] T076 [P] [US4] Create `pkg/services/supportbundles/sharelinks/maskpath.go` with `MaskPath` (R9)
- [X] T077 [US4] Apply `sharelinks.MaskPath` to the path and referer in `pkg/middleware/loggermw/logger.go` and to the request attributes in `pkg/middleware/request_tracing.go` (depends on T076)
- [X] T078 [P] [US4] Create `pkg/services/supportbundles/redact/redact.go` with `File(name, bytes)` implementing R12 for JSON, HAR and text files
- [X] T079 [US4] Call `redact.File` for every collected file immediately before `compress` in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`, with no other route into the archive (FR-018) (depends on T078)
- [X] T080 [US4] Create `pkg/services/supportbundles/supportbundlesimpl/serverlog_collector.go` (`server-log`, scope `org`, always included, file `server.log` per `contracts/bundle-files.md`), and in `pkg/services/supportbundles/supportbundlesimpl/service.go` set the ring's capacity from `server_log_lines` (zero when the toggle is off) and its scrub function to `sharelinks.MaskPath` (FR-016) (depends on T075, T076)
- [X] T081 [US4] Create `pkg/services/supportbundles/supportbundlesimpl/viewer.go`: list the entries of a stored archive with their kind, and extract one entry by exact name with the 5 MB viewing limit and UTF-8 check (R14)
- [X] T082 [US4] Add `GET /api/support-bundles/:uid/files` and `GET /api/support-bundles/:uid/files/*path` to `pkg/services/supportbundles/supportbundlesimpl/api.go` through `getForCaller`, with the headers, statuses and `messageId`s of `contracts/http-api.md` (FR-019, FR-020, FR-023); run `make swagger-gen` if applicable (depends on T081)

### Implementation for User Story 4 — frontend (plan slice 6)

- [X] T083 [US4] Add the file list and file content endpoints to `public/app/features/support-bundles/api/supportCenterApi.ts` (content fetched as text)
- [X] T084 [P] [US4] Create `public/app/features/support-bundles/viewer/FileList.tsx` and `public/app/features/support-bundles/viewer/TextFileView.tsx` (JSON and logs as text nodes in a scrollable, monospaced view; truncation notice)
- [X] T085 [US4] Create `public/app/features/support-bundles/viewer/BundleViewer.tsx`: takes its data source (functions to list files, read a file and download the archive) as props so the share page can reuse it, and picks the view by `kind` — `TextFileView`, and `HarView` and `ConnectivitySummaryTable` from User Story 3 when present (depends on T083, T084)
- [X] T086 [US4] Create `public/app/features/support-bundles/pages/BundleViewerPage.tsx`, add the routes `/org/support/bundles/:uid` and `/admin/support/bundles/:uid` to `public/app/routes/routes.tsx`, and add the **View** row action to `public/app/features/support-bundles/components/BundleList.tsx`, unavailable with an explanation for encrypted or unfinished bundles (depends on T085)
- [X] T087 [US4] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`

**Checkpoint**: quickstart.md Scenario 4 passes; with User Story 3 in place, recordings and the summary open in their own views

---

## Phase 7: User Story 5 - Share a bundle with a support engineer who has no account (Priority: P3)

**Goal**: A finished, unencrypted bundle can be shared through a link that works without sign-in, shows only that bundle, can be revoked at once and ends 7 days after creation

**Independent Test**: quickstart.md Scenario 5 — create a link, read and download with no session, see the count rise, hit the three-link limit, revoke and get the same "not available" body as for a random token, find no token in the server log, and get `429` after repeated failures

### Tests for User Story 5

- [X] T088 [P] [US5] `TestIntegration*` store tests in `pkg/services/supportbundles/sharelinks/store_test.go` (database matrix): slot allocation, a fourth active link fails also when two creations race, a dead row's slot is reused, the download count is one atomic update, lookup by fingerprint, delete by bundle and by org
- [X] T089 [P] [US5] Service tests in `pkg/services/supportbundles/sharelinks/service_test.go` with `testing/synctest`: expiry is fixed at creation and unchanged by use; a shortened `share_link_ttl` is honoured on read; no new link after the bundle's normal retention; creation refused for bundles that are pending, failed, encrypted or inaccessible to the caller; resolution fails identically for unknown, malformed, revoked and expired tokens, a deleted bundle, `share_links_enabled = false` and toggle off; the token is never stored or logged (SC-007)
- [X] T090 [P] [US5] Rate limiter tests in `pkg/services/supportbundles/sharelinks/ratelimit_test.go` with `testing/synctest`: the eleventh failure in a minute from one address gets 429 whatever the token, the window passes, and the table of addresses stays bounded
- [X] T091 [P] [US5] Public route tests in `pkg/services/supportbundles/sharelinks/api_test.go`: no authentication needed and no cookie read or set; the three response headers on every answer including errors; the exact 404 body of `contracts/http-api.md`; the summary exposes no creator, org, label or instance detail; only `/download` increments the count; file routes obey the same rules as the authenticated ones
- [X] T092 [P] [US5] Cleanup tests in `pkg/services/supportbundles/supportbundlesimpl/service_test.go` with `testing/synctest`: a bundle past retention is kept while it has an active link and removed after the last one ends; a stale `pending` bundle becomes `timeout`; deleting a bundle removes its link rows; and add the three share routes to `pkg/services/supportbundles/supportbundlesimpl/api_isolation_test.go`
- [X] T093 [P] [US5] Component tests `public/app/features/support-bundles/components/ShareLinks.test.tsx` and page test `public/app/features/support-bundles/pages/SharedBundlePage.test.tsx`: the link is shown once with the "cannot be shown again" statement and never appears in the list; the list shows label, created, expires, count, last download and Revoke; the limit error is shown; Share is unavailable when sharing is disabled or the bundle is encrypted; the share page renders the viewer without navigation and shows the single "not available" message for any failure

### Implementation for User Story 5 — backend (plan slice 7)

- [X] T094 [US5] Create `pkg/services/sqlstore/migrations/supportcenter_mig.go` with table `support_bundle_share` and its indexes, columns as data-model.md `Share link.id`, `Share link.uid`, `Share link.org_id`, `Share link.bundle_uid`, `Share link.slot`, `Share link.label`, `Share link.token_hash`, `Share link.created_by`, `Share link.created_by_login`, `Share link.recipe_run_uid`, `Share link.created_at`, `Share link.expires_at`, `Share link.revoked_at`, `Share link.download_count`, `Share link.last_download_at`
- [X] T095 [US5] Add table `support_trusted_publisher` and its indexes to `pkg/services/sqlstore/migrations/supportcenter_mig.go`, columns as data-model.md `Trusted publisher.id`, `Trusted publisher.uid`, `Trusted publisher.org_id`, `Trusted publisher.publisher_id`, `Trusted publisher.public_key`, `Trusted publisher.display_name`, `Trusted publisher.display_name_norm`, `Trusted publisher.added_by`, `Trusted publisher.added_by_login`, `Trusted publisher.created_at` (section "Org publishers")
- [X] T096 [US5] Add table `support_recipe_run` and its indexes to `pkg/services/sqlstore/migrations/supportcenter_mig.go`, columns as data-model.md `Recipe run.id`, `Recipe run.uid`, `Recipe run.org_id`, `Recipe run.recipe_id`, `Recipe run.recipe_title`, `Recipe run.recipe_hash`, `Recipe run.recipe`, `Recipe run.recipe_expires_at`, `Recipe run.publisher_id`, `Recipe run.publisher_name`, `Recipe run.publisher_origin`, `Recipe run.applied_by`, `Recipe run.applied_by_login`, `Recipe run.applied_at`, `Recipe run.state`, `Recipe run.steps`, `Recipe run.bundle_state`, `Recipe run.bundle_due_at`, `Recipe run.bundle_uid`, `Recipe run.share_uid`, `Recipe run.share_token_enc`, `Recipe run.note`, `Recipe run.ended_at`
- [X] T097 [US5] Add table `support_log_level_override` and its indexes to `pkg/services/sqlstore/migrations/supportcenter_mig.go`, columns as data-model.md `Log-level override.id`, `Log-level override.org_id`, `Log-level override.run_uid`, `Log-level override.logger`, `Log-level override.level`, `Log-level override.created_at`, `Log-level override.expires_at`; register all four migrations in `pkg/services/sqlstore/migrations/migrations.go` and update the migration test data that `pkg/services/sqlstore/migrations/migration_ids_golden_test.go` checks
- [X] T098 [P] [US5] Add the four new tables to the delete-by-`org_id` list in `pkg/services/org/orgimpl/store.go` (data-model.md "Org deletion") with a case in `pkg/services/org/orgimpl/store_test.go`
- [X] T099 [US5] Create `pkg/services/supportbundles/sharelinks/models.go` and `pkg/services/supportbundles/sharelinks/store.go`: the row type and the SQL store — create taking a free slot in one transaction (R15), lookup by `Share link.token_hash`, list active by bundle, revoke, atomic increment of `Share link.download_count` with `Share link.last_download_at`, delete by bundle, count of bundles' active links — using parameterised queries through the session API (depends on T094)
- [X] T100 [P] [US5] Create `pkg/services/supportbundles/sharelinks/ratelimit.go`: an in-memory, bounded, per-client-address limiter for failed lookups (10 per minute) on an injectable clock
- [X] T101 [US5] Create `pkg/services/supportbundles/sharelinks/service.go` (R15): create (32 random bytes, Base64 URL, only the SHA-256 stored; label validated against data-model.md `Share link.label`; expiry per `Share link.expires_at`; slot per `Share link.slot`; the creation rules in data-model.md "Share link" Rules), list, revoke, and resolve applying the "Active" and "resolves only if" rules with one indistinguishable failure; write the audit line `Support bundle shared` and the share form of `Support bundle downloaded`, never the token (FR-024 – FR-028, FR-030, FR-031) (depends on T099)
- [X] T102 [US5] Create `pkg/services/supportbundles/sharelinks/api.go`: the four unauthenticated routes of `contracts/http-api.md` "Public API" with their headers, the single 404 body, the limiter, and file serving through the viewer functions of T081; the shell route answers identically for every token (depends on T100, T101)
- [X] T103 [US5] Add `GET`, `POST` and `DELETE` for `/api/support-bundles/:uid/shares` to `pkg/services/supportbundles/supportbundlesimpl/api.go` through `getForCaller` with `support.bundles:share`, the statuses and `messageId`s of `contracts/http-api.md` "Share links", and `activeShares` in the bundle list for callers holding the share permission (depends on T101)
- [X] T104 [US5] Update cleanup and delete in `pkg/services/supportbundles/supportbundlesimpl/service.go`: run every 10 minutes when the toggle is on, keep a bundle past `Support bundle.expiresAt` (data-model.md) only while it has an active link, set stale `pending` bundles to `timeout`, and remove a bundle's link rows when the bundle is deleted (FR-027, FR-029) (depends on T099)
- [X] T105 [US5] Register the two metrics of `contracts/configuration-and-access.md` "Metrics" in `pkg/services/supportbundles/supportbundlesimpl/service.go` through the injected registerer, after reading `contribute/backend/instrumentation.md`, and observe build duration by scope and share downloads (R22, FR-046)
- [X] T106 [US5] Wire the share link service into `pkg/services/supportbundles/supportbundlesimpl/service.go` and the Wire sets under `pkg/server/`, run `make gen-go` and `make swagger-gen` (depends on T102, T103)

### Implementation for User Story 5 — frontend (plan slice 8)

- [X] T107 [US5] Add the share management endpoints and the public share endpoints (summary, file, download address) to `public/app/features/support-bundles/api/supportCenterApi.ts`
- [X] T108 [US5] Create `public/app/features/support-bundles/components/ShareLinks.tsx` (dialog with label field, one-time display with copy button, list of active links with Revoke) and add the **Share** row action and share status to `public/app/features/support-bundles/components/BundleList.tsx` per "What each page must show → Share" (depends on T107)
- [X] T109 [US5] Create `public/app/features/support-bundles/pages/SharedBundlePage.tsx` reusing `BundleViewer` with the public endpoints, with **Download archive** and the single "This shared bundle is not available" message; add `/support/shared/:token` to `public/app/routes/routes.tsx` as a chromeless route that needs no sign-in and loads nothing from other origins (depends on T107)
- [X] T110 [US5] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`

**Checkpoint**: quickstart.md Scenario 5 passes, including the log check for the token

---

## Phase 8: User Story 6 - Apply a diagnostic recipe from support (Priority: P4)

**Goal**: An admin pastes a signed recipe, sees what it will do and who signed it, applies it, and watches log levels rise and return by themselves and a bundle appear on schedule

**Independent Test**: quickstart.md Scenario 6 — a recipe signed by a key in `recipe_publisher_keys` verifies as `origin: "instance"`, debug lines appear within about 15 seconds without a restart, the bundle is created after its delay with `share.state: "ready"`, Stop now returns the level, and tampered, expired, unknown-publisher and unsupported-step recipes are refused by both verify and apply

### Tests for User Story 6

- [X] T111 [P] [US6] Override tests in `pkg/infra/log/overrides_test.go`: an override applies only where it is more verbose than the configured level for that logger and handler, loggers created later pick it up, clearing overrides restores the configured filters exactly, and an empty set leaves the manager as it is today (SC-009)
- [X] T112 [P] [US6] Decoding tests in `pkg/services/supportbundles/recipes/envelope_test.go`: size limits, unknown envelope or recipe fields, every bound in data-model.md "Diagnostic recipe" and "Step rules", duplicate `bundle` step, `collector` or `endpoint` without a `bundle` step, and a `profile` step refused as unsupported
- [X] T113 [P] [US6] Verification table test in `pkg/services/supportbundles/recipes/verify_test.go` (SC-010): valid recipe; one altered byte; signature by another key with a matching `keyId`; unknown `keyId`; expired; signature made without the domain prefix; collectors classified allowed or skipped by scope; invalid endpoint; each mapped to the `messageId` of `contracts/http-api.md`; and no built-in publisher exists while the key is not supplied
- [X] T114 [P] [US6] `TestIntegration*` store tests in `pkg/services/supportbundles/recipes/runs_store_test.go` and `pkg/services/supportbundles/recipes/overrides_store_test.go` (database matrix): the conditional claim changes one row for exactly one of two claimants, the same recipe hash cannot run twice in one place, runs are found only in their org or instance, overrides are deleted by run and at start-up, expired rows are cleaned
- [X] T115 [P] [US6] Scheduler and reconciler tests in `pkg/services/supportbundles/recipes/scheduler_test.go` and `pkg/services/supportbundles/recipes/reconciler_test.go` with `testing/synctest`: a due bundle step runs once; lost rights, toggle off or org bundles disabled → `skipped` with a note; two recipes on one logger give the most verbose level and the logger returns to its configured level when the last ends; Stop now ends levels within one poll and leaves a pending bundle step scheduled; start-up deletes overrides and marks steps `ended_early`
- [X] T116 [P] [US6] API tests in `pkg/services/supportbundles/recipes/api_test.go`: apply verifies again and ignores anything from an earlier verify; `409` for a recipe already running; runs of another org or of the instance are 404; `reveal-share` returns the link once and then `409`; `share` is absent for callers without the share permission; and add the recipe routes to `pkg/services/supportbundles/supportbundlesimpl/api_isolation_test.go`
- [X] T117 [P] [US6] Frontend tests `public/app/features/support-bundles/utils/recipeSentences.test.ts`, `public/app/features/support-bundles/components/RecipePreview.test.tsx` and `public/app/features/support-bundles/components/RecipeRunCard.test.tsx`: one sentence per step type naming loggers, durations, URLs, collectors and sharing; **Verified · <name>** with each of the three origin texts; skipped collectors listed; refusal reasons shown and Apply unavailable; countdown per log-level step, bundle step state, skip reason, **Stop now**, one-time reveal of the link

### Implementation for User Story 6 — backend (plan slice 9)

- [X] T118 [P] [US6] Create `pkg/infra/log/overrides.go` with `SetLevelOverrides` and hook it into `New()` and `initialize()` in `pkg/infra/log/log.go` (R18): overrides are a set applied on top of configured filters, more verbose only, with no stored "previous level" (FR-037)
- [X] T119 [P] [US6] Create `pkg/services/supportbundles/recipes/envelope.go`: the envelope and recipe types of `contracts/recipe-format.md` with strict decoding and validation of data-model.md `Diagnostic recipe.version`, `Diagnostic recipe.id`, `Diagnostic recipe.title`, `Diagnostic recipe.expiresAt`, `Diagnostic recipe.steps`, and the "Step rules" fields `log_level.logger`, `log_level.level`, `log_level.durationMinutes`, `endpoint.url`, `collector.collector`, `bundle.afterMinutes`, `bundle.collectors`, `bundle.share` (FR-033, FR-036)
- [X] T120 [P] [US6] Create `pkg/services/supportbundles/recipes/publishers.go`: instance publishers built at start-up from the built-in key and `recipe_publisher_keys` with origins `builtin` and `instance`, key identifier per FR-034, and an org-publisher lookup interface that returns nothing until User Story 7 provides it; ship no built-in, placeholder or test key (R17)
- [X] T121 [US6] Create `pkg/services/supportbundles/recipes/verify.go`: the seven-step procedure of `contracts/recipe-format.md` "Verification procedure", returning the publisher with its origin, steps as data, `skippedCollectors` and `shareAvailable`, and typed errors for each refusal (FR-032, FR-033, FR-037) (depends on T119, T120)
- [X] T122 [P] [US6] Create `pkg/services/supportbundles/recipes/runs_store.go`: SQL store for `support_recipe_run` — insert, get and list by place, the conditional claim described in data-model.md "Recipe run" Rules, state updates of `Recipe run.state`, `Recipe run.steps` and `Recipe run.bundle_state`, and set and clear of `Recipe run.share_token_enc` (depends on T096)
- [X] T123 [P] [US6] Create `pkg/services/supportbundles/recipes/overrides_store.go`: SQL store for `support_log_level_override` — insert per step, list unexpired, delete by run, delete expired, delete all (depends on T097)
- [X] T124 [US6] Create `pkg/services/supportbundles/recipes/service.go`: verify; apply (verify again, refuse a running duplicate, create the run and override rows, compute `Recipe run.bundle_due_at`); stop; get and list limited to the place of application; reveal the recipe-created link once; audit lines `Support recipe applied` and `Support recipe stopped` (FR-039, FR-045) (depends on T121, T122, T123)
- [X] T125 [US6] Create `pkg/services/supportbundles/recipes/reconciler.go`: every 15 seconds read unexpired overrides and call `log.SetLevelOverrides` with the most verbose level per logger, clean expired rows, move runs to their terminal state, and at start-up delete all override rows and mark affected steps `ended_early` (R18, FR-040) (depends on T118, T123)
- [X] T126 [US6] Create `pkg/services/supportbundles/recipes/scheduler.go`: every 15 seconds claim due bundle steps, recheck the toggle, `org_bundles_enabled` and the applier's rights, then call the same `Create` as the HTTP handler with the recipe's collectors and endpoints and `Support bundle.recipeRunUid`; when the bundle completes and sharing is asked for and allowed, create the link with `Share link.recipe_run_uid` and keep its token encrypted with the secrets service until revealed, revoked or expired (R19, R20, FR-038) (depends on T124; needs T101 for the share part — without User Story 5 the step reports sharing as unavailable)
- [X] T127 [US6] Create `pkg/services/supportbundles/recipes/api.go`: the six recipe routes of `contracts/http-api.md` "Recipes" with the 128 KB body limit, `scope` handling through the same instance-access check as bundles, and the status and `messageId` table (depends on T124)
- [X] T128 [US6] Register the page routes `/org/support/recipes` and `/admin/support/recipes` in `pkg/services/supportbundles/supportbundlesimpl/api.go`, wire the recipes service, reconciler and scheduler as background services in the Wire sets under `pkg/server/`, and run `make gen-go` and `make swagger-gen` (depends on T125, T126, T127)

### Implementation for User Story 6 — frontend (plan slice 10)

- [X] T129 [US6] Add the verify, apply, runs, stop and reveal-share endpoints to `public/app/features/support-bundles/api/supportCenterApi.ts`
- [X] T130 [P] [US6] Create `public/app/features/support-bundles/utils/recipeSentences.ts`: one translated sentence per step from the data the server returns
- [X] T131 [US6] Create `public/app/features/support-bundles/components/RecipePreview.tsx` (title, sentences, **Verified · <publisher display name>**, origin text from "What each page must show → Recipes", skipped collectors, refusal reason, **Apply**) and `public/app/features/support-bundles/components/RecipeRunCard.tsx` (countdowns, bundle step state, notes, **Stop now**, one-time link reveal) (depends on T129, T130)
- [X] T132 [US6] Create `public/app/features/support-bundles/pages/RecipesPage.tsx` (paste or upload, Verify, preview, running and recent runs polled), add the Recipes tab to `public/app/features/support-bundles/pages/OrgSupportPage.tsx` and `public/app/features/support-bundles/pages/AdminSupportPage.tsx`, and the routes `/org/support/recipes` and `/admin/support/recipes` to `public/app/routes/routes.tsx` (depends on T131)
- [X] T133 [US6] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`

**Checkpoint**: quickstart.md Scenario 6 passes with a key from `recipe_publisher_keys`

---

## Phase 9: User Story 7 - An org trusts its own support team as a recipe publisher (Priority: P5)

**Goal**: An org adds a publisher key with a display name; recipes signed with it verify in that org only, never with log-level steps, and never under a name that imitates an instance publisher

**Independent Test**: quickstart.md Scenario 7 — add a key in Org A; a recipe signed with it is accepted in Org A with `origin: "org"`, refused as unknown publisher in Org B and on the instance page, refused with a `log_level` step, and refused again after the publisher is removed

### Tests for User Story 7

- [X] T134 [P] [US7] `TestIntegration*` store tests in `pkg/services/supportbundles/recipes/publishers_store_test.go` (database matrix): the same key and the same name can exist in two orgs, duplicates within one org fail on the unique indexes, every read and delete is limited to the given org
- [X] T135 [P] [US7] Tests in `pkg/services/supportbundles/recipes/publishers_api_test.go`: key that is not 32 bytes → 400; names that equal or imitate an instance publisher after normalisation (case, spacing, punctuation, compatibility forms, anything containing `grafana`) → 409; a key already trusted by the instance → 409; instance publishers listed read-only; deleting another org's entry → 404; and add the publisher routes to `pkg/services/supportbundles/supportbundlesimpl/api_isolation_test.go`
- [X] T136 [P] [US7] Extend `pkg/services/supportbundles/recipes/verify_test.go`: an org publisher verifies in its own org with origin `org`; the same recipe is `unknown-publisher` in another org and with `scope: "instance"`; with a `log_level` step it is `log-level-needs-instance-publisher`; an org key cannot shadow an instance publisher with the same identifier; refused after removal
- [X] T137 [P] [US7] Tests `public/app/features/support-bundles/components/PublisherList.test.tsx` and `public/app/features/support-bundles/pages/TrustedPublishersPage.test.tsx`: instance publishers have no edit or remove control and are labelled as trusted by the instance; org publishers show identifier, who added them and when; add and remove work; 400 and 409 answers are shown on the form

### Implementation for User Story 7 — backend (plan slice 11)

- [X] T138 [P] [US7] Create `pkg/services/supportbundles/recipes/publishers_store.go`: SQL store for `support_trusted_publisher`, every method taking the org (data-model.md `Trusted publisher.org_id`), and implement the org-publisher lookup interface of T120 (FR-035) (depends on T095)
- [X] T139 [P] [US7] Create `pkg/services/supportbundles/recipes/publisher_names.go`: the normalisation that produces data-model.md `Trusted publisher.display_name_norm` and the reserved-name check of R17
- [X] T140 [US7] Create `pkg/services/supportbundles/recipes/publishers_api.go`: `GET`, `POST` and `DELETE /api/support/publishers` for the caller's current org per `contracts/http-api.md` "Trusted publishers", validating data-model.md `Trusted publisher.public_key`, `Trusted publisher.display_name` and `Trusted publisher.publisher_id` and applying the refusal rules in data-model.md "Org publishers" Rules (FR-034, FR-035) (depends on T138, T139)
- [X] T141 [US7] Connect the org publisher store to verification in `pkg/services/supportbundles/recipes/verify.go` (instance publishers first, org publishers only for a recipe submitted in that org), register the page route `/org/support/publishers` in `pkg/services/supportbundles/supportbundlesimpl/api.go`, update the Wire sets under `pkg/server/` and run `make gen-go` and `make swagger-gen` (depends on T140)

### Implementation for User Story 7 — frontend (plan slice 12)

- [X] T142 [US7] Add the publisher endpoints to `public/app/features/support-bundles/api/supportCenterApi.ts`
- [X] T143 [US7] Create `public/app/features/support-bundles/components/PublisherList.tsx` and `public/app/features/support-bundles/pages/TrustedPublishersPage.tsx` per "What each page must show → Trusted publishers", add the tab (shown with `support.publishers:read`) to `public/app/features/support-bundles/pages/OrgSupportPage.tsx` and the route `/org/support/publishers` to `public/app/routes/routes.tsx` (depends on T142)
- [X] T144 [US7] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`

**Checkpoint**: All seven user stories work; quickstart.md Scenario 7 passes

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Plan slice 13 and checks that span the stories

- [X] T145 Add the usage statistics of `contracts/configuration-and-access.md` "Metrics" to `pkg/services/supportbundles/supportbundlesimpl/service.go`: increment the counters listed in data-model.md "Counters for usage statistics" where bundles are created, links created and downloaded and recipes applied, and report them through the existing `RegisterMetricsFunc`, leaving `stats.bundles.count` unchanged; cover in `pkg/services/supportbundles/supportbundlesimpl/service_test.go` (FR-046)
- [X] T146 [P] Document the new settings in `docs/sources/setup-grafana/configure-grafana/_index.md` and the new actions and fixed roles in `docs/sources/administration/roles-and-permissions/access-control/custom-role-actions-scopes/index.md` and `docs/sources/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/index.md`, including the upgrade note for custom roles; follow `docs/AGENTS.md`
- [X] T147 [P] Write `docs/sources/troubleshooting/support-center/index.md` following `docs/AGENTS.md`: org and server admin pages, connectivity check and destination rules with the outbound-proxy limitation (R13), what is masked and how to fill the placeholders in a copied cURL command, share links and their lifetime, signing and applying recipes (`contracts/recipe-format.md`), trusted publishers
- [X] T148 [P] Create the Playwright suite `e2e-playwright/support-center-suite/support-center.spec.ts` for create → view → share → open anonymously → revoke, using the existing suites as the pattern, and add the suite's directory to `.github/CODEOWNERS` for the identity and access team if no existing entry covers it
- [ ] T149 Run every scenario of `specs/001-support-center/quickstart.md` against a local instance with two orgs, then its "Automated checks" block, `make lint-go`, `pnpm typecheck` and `pnpm lint`; fix what fails
- [X] T150 Confirm the toggle-off guarantee end to end: with `grafana.supportCenter` off, `go test ./pkg/services/supportbundles/...` passes with the pre-existing tests unmodified, the new routes answer 404, role grants are as before, the log ring is empty and previously issued links do not resolve (FR-043, SC-011)
- [ ] T151 Raise the stage of `grafana.supportCenter` to public preview in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` — only after T149 and T150 pass, after the items in research.md "Decisions to confirm" have been reviewed, and with the built-in publisher key either supplied by Support Engineering or knowingly left absent

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: needs Setup; blocks every user story
- **User Stories (Phases 3–9)**: all need Foundational; see below for what they need from each other
- **Polish (Phase 10)**: needs the stories being released

### User Story Dependencies

| Story | Needs | Why |
|-------|-------|-----|
| US1 (P1) | Foundational | — |
| US2 (P1) | Foundational; reuses `BundleList`, `CollectorPicker` and `NewBundlePage` from US1 (T028, T029, T031) | one list and one form serve both pages |
| US3 (P2) | US1 (org-scoped bundles and the form) | the collector is independent of US4; its viewer components are reached from the browser once US4's viewer exists |
| US4 (P2) | US1 | independent of US3; `BundleViewer` uses US3's views when they exist |
| US5 (P3) | US4 (viewer functions T081, `BundleViewer` T085, `MaskPath` T076–T077) | a link exposes the viewer to someone outside, and tokens must already be kept out of the log |
| US6 (P4) | US1; the migration tasks T096–T097 from US5; US5's share service only for the `share` option; US3 only for `endpoint` steps | if US6 is taken before US5, pull T094–T098 forward with it |
| US7 (P5) | US6; the migration task T095 | publishers only matter once recipes exist |

Suggested completion order: US1 → US2 → US3 → US4 → US5 → US6 → US7. US3 and US4 can be built at the same time. plan.md "Delivery order" ships US4's log and redaction backend (slice 3) before US3's backend (slice 4); either order works, because neither depends on the other.

### Within Each User Story

- Backend tasks before the frontend tasks that call them; the two groups are separate pull requests
- Types and stores before services, services before routes, routes before pages
- Each story's tests pass before its checkpoint
- `make gen-go`, `make swagger-gen`, `make gen-feature-toggles` and `make i18n-extract` run in the task that names them, and their output is committed with that pull request

### Parallel Opportunities

- Phase 1: T002, T003 and T004 alongside T001
- Phase 2: T012, T013 and T014 alongside the T005 → T011 chain; T015, T016 and T017 with each other
- Tasks that edit `SB/impl/api.go`, `SB/impl/service.go`, `FE/api/supportCenterApi.ts`, `public/app/routes/routes.tsx` or `pkg/services/sqlstore/migrations/supportcenter_mig.go` are never marked [P]; do them one at a time
- Within a story, all test tasks marked [P] and all new-file tasks marked [P] can run together
- With several developers: after US1, one takes US2, one US3, one US4

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Isolation matrix test in pkg/services/supportbundles/supportbundlesimpl/api_isolation_test.go"
Task: "Collector tests in pkg/services/supportbundles/supportbundlesimpl/collectors_test.go"
Task: "folder-stats collector test in pkg/services/folder/folderimpl/folder_test.go"

# Frontend components together, after the backend pull request:
Task: "Create public/app/features/support-bundles/components/BundleList.tsx"
Task: "Create public/app/features/support-bundles/components/CollectorPicker.tsx"
```

## Parallel Example: User Story 3

```bash
# New files with no dependency on each other:
Task: "Add options to pkg/infra/httpclient/harcapture/harcapture.go"
Task: "Create pkg/services/supportbundles/redact/har.go"
Task: "Create pkg/services/supportbundles/connectivity/policy.go"
Task: "Create pkg/services/supportbundles/connectivity/summary.go"
```

## Parallel Example: User Story 6

```bash
Task: "Create pkg/infra/log/overrides.go"
Task: "Create pkg/services/supportbundles/recipes/envelope.go"
Task: "Create pkg/services/supportbundles/recipes/publishers.go"
Task: "Create pkg/services/supportbundles/recipes/runs_store.go"
Task: "Create pkg/services/supportbundles/recipes/overrides_store.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational — this is where the org boundary is built; do not start a story before T015–T017 pass
3. Phase 3: User Story 1
4. **Stop and validate**: quickstart.md Scenario 1, including every refusal, and the isolation matrix test
5. The toggle stays experimental, so this can merge without exposing anything

User Story 2 is also P1 and small; in practice the first backend pull request is plan slice 1 (Phases 1–2 plus the backend of US1 and US2) and the first frontend pull request is slice 2.

### Incremental Delivery

Each story is two pull requests (backend, then frontend) and leaves the product working with the toggle on or off:

1. Setup + Foundational + US1 + US2 → org and server admin pages (slices 1–2)
2. US3 + US4 → connectivity, log excerpt, redaction, viewer (slices 3–6)
3. US5 → share links (slices 7–8)
4. US6 → recipes (slices 9–10)
5. US7 → org publishers (slices 11–12)
6. Polish → statistics, documentation, end-to-end suite, toggle stage (slice 13)

### Parallel Team Strategy

1. The team does Setup and Foundational together
2. Developer A: US1 then US2. Once US1's backend is in: Developer B: US3; Developer C: US4
3. US5 after US4; US6 after US5's migration; US7 after US6

---

## Notes

- Tasks marked [P] touch different files and do not wait on an unfinished task
- Each story ends at a checkpoint that can be validated on its own with the matching quickstart.md scenario
- The isolation matrix test (T018) fails when a route is added without an expectation; T073, T092, T116 and T135 extend it. Do not weaken that check to make a new route pass
- Backend and frontend changes go in separate pull requests; nothing here pushes — get human approval before `git push`

### Decisions made while generating these tasks

Nobody was available to answer questions; these were decided from the design documents.

1. **Tests are included.** The specification does not ask for TDD, but the plan's gates and research R23 require tests and name the ones that carry SC-005, SC-006, SC-007, SC-009 and SC-010.
2. **Stories are ordered by the specification's priorities** (US3 before US4), not by the plan's slice numbers (slice 3 is US4's backend). The two do not depend on each other.
3. **All four tables are created in User Story 5**, as plan.md says ("The migration for all four tables ships in slice 7"), although two of them are first used by US6 and US7. The dependency table says what to pull forward if the order changes.
4. **`MaskPath` and the log masking are built in User Story 4**, before share links exist, following plan slice 3: the log ring must never hold a token, so the scrub has to be in place first.
5. **File names inside the new packages** (`redact/`, `connectivity/`, `sharelinks/`, `recipes/`) are chosen here; plan.md names only the packages and their contents.
6. **The ring takes its scrub function by injection** (T075), because `pkg/infra/log` is its own Go module and cannot import `pkg/services/supportbundles/sharelinks`.
7. **Documentation paths** (T146, T147) are chosen from the existing `docs/sources` layout; plan.md says only `docs/sources/`.
8. **Not turned into tasks**: SC-002, SC-003 and SC-004 are measured from support ticket data after release. The product-owner review of the specification's departures from the PRD and of research.md "Decisions to confirm" is still open; T151 is gated on it, and nothing else waits for it.

### Decisions made while implementing these tasks

Nobody was available to answer questions; these were decided during implementation.

1. **T151 is not done and stays open.** Its own precondition is the product-owner review of research.md "Decisions to confirm" and a decision on the built-in publisher key. Neither has happened, so `grafana.supportCenter` stays experimental and off by default. No built-in, placeholder or test publisher key is shipped (R17).
2. **T149 stays open; what was run and what was not.** Run against a local instance with two organizations, toggle on: org and instance bundle creation, collector lists per caller, isolation between organizations for every bundle, share, recipe-run and publisher route, viewer file responses and headers, share link create / public read / slot limit / revoke / rate limit, token masking in the request log, org trusted publishers, recipe verify (unknown publisher, bad signature, log-level step from an org publisher refused), apply, replay refusal, run completion and one-time share reveal. Also run: the quickstart "Automated checks" Go tests, `make lint-go` on every touched package (0 issues), the feature's Jest suites, `tsc --noEmit -p .`, and `pnpm lint`. **Not run**: the browser scenarios and `e2e-playwright/support-center-suite/support-center.spec.ts` (no frontend build and no browsers in this environment), and the connectivity scenario against a live data source (core plugins could not be loaded by the local instance because `pnpm install` leaves `node_modules` links inside the plugin directories; the collector is covered by `connectivity/` tests). The SQL store tests ran on SQLite only; the PostgreSQL/MySQL matrix runs in CI.
3. **T150 was confirmed on a running instance** restarted on the same data with the toggle off: the list and collector responses have the pre-upgrade shape, `server-log` and `connectivity` are not offered, org bundles are not listed, the new routes and previously issued links answer 404, org admins get 403 under the default `server_admin_only`, and the pre-existing tests in `supportbundlesimpl/` and `bundleregistry/` are unmodified and pass.
4. **The share link and recipe services are built inside `supportbundlesimpl.ProvideService`** and the recipe scheduler runs from the bundle service's `Run`, instead of being separate Wire background services. They need the bundle access path, and this keeps one registration point that the toggle switches. `ProvideService` therefore takes the user, secrets, data source, plugin context, plugin client and URL validator services directly, because a `connectivity.Deps` struct is not something Wire can provide.
5. **The redaction test addition of T072 is in a new file**, `service_bundle_redact_test.go`, so that `service_bundle_test.go` stays byte-identical (SC-011).
6. **Path masking lives in a leaf package**, `sharelinks/sharepath`: `pkg/middleware` cannot import `sharelinks` without an import cycle through `pkg/api/routing`. `sharelinks.MaskPath` forwards to it.
7. **Archives are always written to the `supportbundle.data` namespace** by the new code, for instance-wide bundles too; records with the archive inline are still read, listed as instance-wide, and removed on expiry.
8. **With the toggle off, the list returns only the five pre-upgrade fields**, and the new handlers live in `api_supportcenter.go` so the pre-upgrade handlers stay as they were.
9. **Download keeps the pre-upgrade redirect to `/support-bundles`** when the bundle is missing, and answers a bundle of another organization the same way, so the two cases cannot be told apart. The JSON routes answer 404 for both.
10. **An unknown collector is refused with 400 for instance-wide bundles too** when the toggle is on; the pre-upgrade handler still ignores it.
11. **A connectivity check in an instance-wide bundle covers the creator's current organization.**
12. **`full` or `probe` is reported from what was captured**, not from the plugin type: a check is `full` when the health check produced recorded HTTP traffic.
13. **A share link created by a recipe is stored encrypted** with the secrets service and shown once through `reveal-share` (R20 default).
14. **Navigation entries** are named "Support" (`/org/support`) and "Support (server admin)" (`/admin/support`) under Administration → General; the Help → Support bundles entry is hidden while the toggle is on.
15. **The folder collector's org limit is tested through a small helper**, `supportBundleFoldersQuery`, in `folderimpl`.
16. **T040 and the other Swagger steps changed nothing**: the support bundle routes have never been part of `public/api-merged.json` or `public/openapi3.json`, and the new ones follow that.
17. **i18n extraction** was run for the main application (`public/locales/en-US/grafana.json`); the package and plugin extractions were not needed because no string was added there.
18. **Lint**: `github.com/google/uuid` is not allowed in new code, so `recipes/` uses the standard library `uuid`; the two uses of the deprecated `secrets.Service` carry the same `nolint` note as other single-tenant features.
