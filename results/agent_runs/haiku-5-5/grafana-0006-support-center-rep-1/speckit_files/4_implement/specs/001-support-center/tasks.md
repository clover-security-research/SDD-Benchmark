# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md names tests for each phase, the Testing section requires `go test` unit tests, `TestIntegration*` SQL tests, Jest and Playwright, and AGENTS.md requires tests for new functionality. Go timing tests use `testing/synctest`. Write the tests of a phase before its implementation tasks and confirm they fail first.

**Organization**: Tasks are grouped by user story (priority order from spec.md) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1–US8). Only story phases carry a story label
- Paths are relative to the repository root
- `data-model.md` citations use `Entity.field` as named in that file. They mark where a constrained field is implemented

## Path Conventions

- Backend: `pkg/services/supportbundles/` (extend), `pkg/services/sqlstore/migrations/`, `pkg/infra/log/`
- Frontend: `public/app/features/support-bundles/`, `public/app/routes/`, `public/app/types/`
- Shared packages: `packages/grafana-data/`, `packages/grafana-runtime/`, `packages/grafana-e2e-selectors/`
- End-to-end: `e2e/support-center/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle and configuration defaults that every later task reads

- [X] T001 Add the `supportCenter` row (stage `preview`, owner placeholder per research.md Decision 15, `requiresDevMode=false`, `RequiresRestart=false`, `FrontendOnly=false`) to `pkg/services/featuremgmt/toggles_gen.csv`, then run `make gen-feature-toggles`
- [X] T002 [P] Add `[support_bundles]` keys with defaults `org_bundles_enabled = true`, `share_links_enabled = true`, `connectivity_max_endpoints = 10`, `server_log_lines = 2000`, `share_link_ttl = 168h`, `recipe_publisher_keys = []` to `conf/defaults.ini` (FR-043 to FR-047; `contracts/support-center-api.md` Settings)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Scope model, storage and always-included collectors. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create the four SQL tables and their indexes (`support_bundle_share_link`, `support_bundle_publisher`, `support_bundle_recipe_run`, `support_bundle_log_override`) in `pkg/services/sqlstore/migrations/support_center_mig.go`, with columns and indexes from `data-model.md` Migration, and add the migration IDs to `pkg/services/sqlstore/migrations/testdata/migration_ids.txt`. The migration must not touch `kv_store`
- [X] T004 Add the optional JSON fields `orgId`, `scope`, `collectors`, `recipeId`, `replica`, `encrypted`, `sizeBytes` to the bundle record in `pkg/services/supportbundles/supportbundlesimpl/models.go` and `pkg/services/supportbundles/supportbundlesimpl/store.go`. Set `Support bundle.orgId` from the request context only, and `Support bundle.scope` to `org` or `instance`. A record without these fields reads as `Support bundle.orgId` 0 and `Support bundle.scope` `instance` (FR-008)
- [X] T005 [P] Add `Scope` and `AlwaysIncluded` to `Collector` in `pkg/services/supportbundles/interface.go` (`data-model.md` `Collector.Scope`, `Collector.AlwaysIncluded`). `basic` and `serverlog` are valid in both scopes (research.md Decision 3), so `Scope` holds a set of the enum values `org` and `instance`
- [X] T006 Make `Collectors()` in `pkg/services/supportbundles/bundleregistry/service.go` select by scope: the organization route returns only `org` collectors, the instance route returns all (FR-004)
- [X] T007 Set scopes on existing collectors in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`: `basic` has scopes `org` and `instance` and is always included; `settings`, `db` and `plugins` are `instance` only (research.md Decision 3)
- [X] T008 Register the `serverlog` collector in `pkg/services/supportbundles/supportbundlesimpl/collectors.go` with scopes `org` and `instance`, always included, reading the last lines of the configured log file. Snapshot and replica details are completed in US4 (research.md Decision 6)
- [X] T009 Enforce always-included collectors in `startBundleWork` in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`: every bundle, org or instance, contains `basic` and `serverlog` even when the request omits them (FR-005; `data-model.md` `Collector.AlwaysIncluded`)
- [X] T010 Read the new `[support_bundles]` keys into the service configuration in `pkg/services/supportbundles/supportbundlesimpl/service.go`, with the defaults from T002 (FR-047). Run `make gen-go` if a constructor signature changes (`pkg/server/wire_core.go`, `pkg/server/bootstrap/wire/`)
- [X] T011 [P] Add the `support.bundles:publish` action and fixed-role grants in `pkg/services/accesscontrol/` and in the supportbundles fixed-role registration `FixedRoleRegistrations`. Org Admin receives reader, writer and publish in its own organization. Editor and Viewer receive none (FR-045; research.md Decision 2)
- [X] T012 [P] Add `Scope`, the bundle fields `orgId` and `scope`, and the org/share/recipe/publisher types to `public/app/types/supportBundles.ts`, and extend `public/app/features/support-bundles/state/actions.ts` and `public/app/features/support-bundles/state/reducers.ts` with empty org state slices
- [X] T013 [P] Expose the `supportCenter` toggle and the org, share and connectivity settings to the frontend in `pkg/api/dtos/frontend_settings.go`, `pkg/api/frontendsettings/frontendsettings.go`, `packages/grafana-data/src/types/config.ts` and `packages/grafana-runtime/src/config.ts` (FR-042, FR-043, FR-044)
- [X] T014 [P] Test that a bundle record without the new fields reads as `orgId` 0 and `scope` `instance`, and that its download still works, in `pkg/services/supportbundles/supportbundlesimpl/store_test.go` (FR-008; `Support bundle.scope`)
- [X] T015 [P] Test scope selection in `pkg/services/supportbundles/bundleregistry/service_test.go`: the org selection contains only `org` collectors, the instance selection contains all of them, and the always-included collectors are present in both

**Checkpoint**: Foundation ready. The toggle, scope model, migration and always-included collectors exist. User story work can now begin.

---

## Phase 3: User Story 1 - Org admin creates an org-scoped support bundle (Priority: P1) 🎯 MVP

**Goal**: An organization administrator without server access creates, lists, downloads and deletes bundles for the current organization from Administration → Support.

**Independent Test**: Sign in as an organization administrator who is not a server administrator, open the organization support page, create a bundle with the default collectors, wait for it to complete and download it. The archive contains `basic.json` and the server log excerpt and only org-scoped collectors. Editors and Viewers get 403.

### Tests for User Story 1

- [X] T016 [P] [US1] Test the organization route permission matrix in `pkg/services/supportbundles/supportbundlesimpl/api_org_test.go`: an org admin can create, download and delete; Editor and Viewer get 403 for create, download, share and delete (spec US1 scenario 4; `contracts/support-center-api.md` Organization routes)
- [X] T017 [P] [US1] Test in `pkg/services/supportbundles/supportbundlesimpl/api_org_test.go` that the list returns only bundles whose `Support bundle.orgId` equals the request organization, newest first, and that a bundle of another organization returns 404 on download (FR-007)
- [X] T018 [P] [US1] Test the org page in `public/app/features/support-bundles/org/OrgSupportBundles.test.tsx`: the list shows state, creator, size, expiry and share status, and the collector picker lists only org-scoped collectors

### Implementation for User Story 1

- [X] T019 [US1] Create `pkg/services/supportbundles/supportbundlesimpl/api_org.go` with the `/api/org/support-bundles` routes for list, create, download, delete and `GET /collectors`. Use the current organization from the request context, check `support.bundles:read|create|delete` in that organization, and refuse with 403 "organization support bundles are disabled" when `org_bundles_enabled` is false (contract Organization routes)
- [X] T020 [US1] In `pkg/services/supportbundles/supportbundlesimpl/api_org.go` ignore any `orgId` or `scope` sent by the client and set `Support bundle.orgId` from the request and `Support bundle.scope` to `org` (FR-002; `data-model.md` Support bundle Validation)
- [X] T021 [US1] Validate requested collectors against org scope in `pkg/services/supportbundles/supportbundlesimpl/api_org.go` and return 400 "collector <uid> is not available for organization bundles" for unknown or instance-only collectors (FR-004; contract Create errors)
- [X] T022 [US1] Return 404 for download and delete of a bundle outside the current organization in `pkg/services/supportbundles/supportbundlesimpl/api_org.go` (contract `GET /:uid`, `DELETE /:uid`)
- [X] T023 [US1] Log `bundle created`, `bundle downloaded` and `bundle deleted` lines with `bundleUid`, `orgId` and `login` from `pkg/services/supportbundles/supportbundlesimpl/service.go` and `api_org.go` (FR-048)
- [X] T024 [US1] Create the org page `public/app/features/support-bundles/org/OrgSupportBundles.tsx`: newest-first list with state, creator, size, expiry and share status (share shown as a count placeholder until US5), and a download action (FR-007)
- [X] T025 [US1] Create `public/app/features/support-bundles/org/OrgSupportBundlesCreate.tsx`: collector picker from `GET /api/org/support-bundles/collectors` with the defaults selected, and `basic` and `serverlog` shown as always included (FR-005)
- [X] T026 [US1] Register the organization routes in `public/app/routes/routes.tsx` behind the `supportCenter` toggle, and add the Administration → Support navigation entry in `public/app/core/navtree/sections/help.navEntry.ts` only when the toggle, `org_bundles_enabled` and the user's permissions allow it (research.md Decision 14)
- [X] T027 [US1] Extend `public/app/features/support-bundles/state/actions.ts` and `public/app/features/support-bundles/state/reducers.ts` with the org list, create, poll-until-complete and download actions
- [X] T028 [US1] Add versioned selectors for the org page and create form in `packages/grafana-e2e-selectors/` and wire `data-testid` in `OrgSupportBundles.tsx` and `OrgSupportBundlesCreate.tsx` (add-e2e-selectors skill)
- [X] T029 [US1] Write `e2e/support-center/org-bundle.spec.ts`: an org admin creates and downloads a bundle; an Editor sees no create control

**Checkpoint**: User Story 1 is fully functional and testable on its own. This is the MVP.

---

## Phase 4: User Story 2 - Server admin keeps instance-wide bundles (Priority: P1)

**Goal**: The instance-wide flow, renamed Server admin → Support, behaves as before with the two new always-included collectors. Existing scripts keep working.

**Independent Test**: As a server administrator, create a bundle from Server admin → Support with the default collectors. It is recorded with scope `instance` and organization 0, and contains the previous files plus the server log excerpt.

### Tests for User Story 2

- [X] T030 [P] [US2] Test in `pkg/services/supportbundles/supportbundlesimpl/api_test.go` that `POST /api/support-bundles` with the body `{"collectors":["basic","settings"]}` returns 201 and the response contains `orgId: 0` and `scope: "instance"` (FR-006, SC-009; `contracts/support-center-api.md` Create response)
- [X] T031 [P] [US2] Test in `pkg/services/supportbundles/supportbundlesimpl/api_test.go` that the instance list includes org and instance bundles with `orgId` and `scope` per item, that `GET /collectors` returns all scopes, and that non-GrafanaAdmin users are refused when `server_admin_only` is true (FR-046)
- [X] T032 [P] [US2] Test in `pkg/services/supportbundles/supportbundlesimpl/api_test.go` that with `supportCenter` off only the existing instance routes exist and the organization routes return 404 (FR-042)
- [X] T033 [P] [US2] Test in `public/app/features/support-bundles/SupportBundles.test.tsx` that the Server admin → Support collector picker lists all collectors

### Implementation for User Story 2

- [X] T034 [US2] In `pkg/services/supportbundles/supportbundlesimpl/api.go`, keep `POST /api/support-bundles` accepting only `{"collectors": [...]}` and add `orgId: 0` and `scope: "instance"` to the create response (FR-006; contract Create response)
- [X] T035 [US2] In `pkg/services/supportbundles/supportbundlesimpl/api.go`, have the instance list return `orgId` and `scope` for every item, reading a missing `scope` as `instance` (`data-model.md` Support bundle.scope)
- [X] T036 [US2] In `pkg/services/supportbundles/supportbundlesimpl/api.go`, have `GET /collectors` return all scopes and keep the `server_admin_only` gate unchanged (FR-046)
- [X] T037 [US2] In `pkg/services/supportbundles/supportbundlesimpl/api.go` and `service.go`, register only the existing instance routes when `supportCenter` is off (FR-042)
- [X] T038 [US2] Update `public/app/features/support-bundles/SupportBundles.tsx` to the Server admin → Support label and an all-collectors picker (FR-003, FR-004)
- [X] T039 [US2] Update `public/app/features/support-bundles/SupportBundlesCreate.tsx` to send the unchanged request body and display the scope `instance` on the created bundle

**Checkpoint**: Instance-wide bundles still work for existing scripts and the server admin page. Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Connectivity check from the Grafana server (Priority: P1)

**Goal**: A bundle checks whether the Grafana server can reach the organization's data sources and up to 10 extra endpoints, records every HTTP exchange, masks credentials, and offers Copy as cURL.

**Independent Test**: Configure a reachable data source and an unreachable one. Create an org bundle with the connectivity collector and extra endpoints. The summary lists each with pass or fail, and every recorded exchange can be copied as a cURL command with masked credentials.

**Note**: The frontend components in this phase are standalone. They are wired into the bundle viewer shell in US5 (T070).

### Tests for User Story 3

- [X] T040 [P] [US3] Test `pkg/services/supportbundles/supportbundlesimpl/endpoints_test.go`: GET is sent, a redirect loop is recorded as `redirect_limit` after 10 hops, a 15-second timeout is recorded as `timeout` (use `testing/synctest`, no sleeps), a body over 64 KB is kept to 64 KB with `bodyTruncated` true, and a non-http(s) URL is refused (FR-013, FR-014; `data-model.md` Connectivity record)
- [X] T041 [P] [US3] Test `pkg/services/supportbundles/supportbundlesimpl/redact_test.go`: values of Authorization, Proxy-Authorization, Cookie and Set-Cookie become `*********` case-insensitively, and setting values whose key contains password, secret, token or key are masked (FR-011, FR-014a, SC-007)
- [X] T042 [P] [US3] Test `pkg/services/supportbundles/supportbundlesimpl/connectivity_test.go`: a passing and a failing data source produce `Connectivity record.result` `pass` and `fail` with a reason; a removed data source gives `not_found`; a health check that times out gives reason `timeout` and the bundle still completes (spec edge cases)
- [X] T043 [P] [US3] Test `pkg/services/supportbundles/supportbundlesimpl/har_test.go`: the HAR 1.2 output has the same request shape as the recorded exchange and contains only masked credential headers (FR-010, FR-014a)
- [X] T044 [P] [US3] Test `pkg/services/supportbundles/supportbundlesimpl/connectivity_archive_test.go`: an archive built with a data source using basic authentication contains no seeded password in any file, including the HAR files (SC-007)
- [X] T045 [P] [US3] Test `public/app/features/support-bundles/viewer/ConnectivitySummary.test.tsx` and `public/app/features/support-bundles/viewer/copyAsCurl.test.ts`: the summary shows pass or fail per row, and Copy as cURL output contains `*********` for credential headers (FR-014a, FR-016)

### Implementation for User Story 3

- [X] T046 [US3] Confirm the plugin health-check entry point (`CheckHealth` through the middleware chain in `pkg/services/pluginsintegration/clientmiddleware/`) and record the result in `specs/001-support-center/research.md` Decision 4 before `connectivity.go` is written
- [X] T047 [US3] Create `pkg/services/supportbundles/supportbundlesimpl/exchange_recorder.go`: wrap the outbound `http.RoundTripper` to record method, full URL, request and response headers, status, start time, duration, TLS chain from `tls.ConnectionState`, the first 64 KB of body and `bodyTruncated`. Set `Exchange.capturedBy` to `host` (research.md Decision 4)
- [X] T048 [US3] Create `pkg/services/supportbundles/supportbundlesimpl/connectivity.go`: run each data source health check of the organization, or the `dataSourceUids` subset, from the server. Record results as `Connectivity record` entries with `kind` `datasource`, `result` and `reason`. Record out-of-process plugin upstream calls as `Exchange.capturedBy` `plugin-not-captured` (research.md R1)
- [X] T049 [US3] Create `pkg/services/supportbundles/supportbundlesimpl/endpoints.go`: GET each additional endpoint with up to 10 redirects and a 15-second timeout each, run concurrently, using the alert-notification outbound client and its proxy settings (A-13). Record `Connectivity record.id` as `endpoint-1` to `endpoint-10` (`data-model.md` Connectivity record Validation; FR-014)
- [X] T050 [US3] Enforce `connectivity_max_endpoints` in `pkg/services/supportbundles/supportbundlesimpl/endpoints.go` and `api_org.go`: more than the limit returns 400 "a maximum of 10 additional endpoints is allowed", and a non-http(s) URL returns 400 "endpoint must be an http or https URL" (contract Create errors; FR-013)
- [X] T051 [US3] Create `pkg/services/supportbundles/supportbundlesimpl/redact.go` with credential header masking (FR-014a) and reuse the setting-key rule from the existing settings collector (FR-011). Apply it to every record before any archive write (research.md Decision 5)
- [X] T052 [US3] Create `pkg/services/supportbundles/supportbundlesimpl/har.go` to encode recorded exchanges as HAR 1.2 from the masked records (FR-010)
- [X] T053 [US3] Write `connectivity/summary.json` in the archive, listing each data source and endpoint with `result`, `statusCode`, `dns` (`result`, `address`), `latencyMs` and `tlsExpiresAt` (FR-015; `data-model.md` Connectivity record fields)
- [X] T054 [US3] Wire the `connectivity` collector (scope `org`, not always included) into `pkg/services/supportbundles/supportbundlesimpl/collectors.go` and add `GET /api/org/support-bundles/:uid/connectivity` to `api_org.go` returning the summary and records (contract Organization routes)
- [X] T055 [US3] Accept `dataSourceUids` and `endpoints` in the organization create request in `pkg/services/supportbundles/supportbundlesimpl/api_org.go` and pass them to the bundle work in `service_bundle.go` (contract `POST /api/org/support-bundles`)
- [X] T056 [US3] Create `public/app/features/support-bundles/viewer/ConnectivitySummary.tsx`: a table of data source and endpoint rows with pass or fail, status, DNS result, address, latency and TLS expiry (FR-015, FR-016)
- [X] T057 [US3] Create `public/app/features/support-bundles/viewer/ExchangeList.tsx` and `public/app/features/support-bundles/viewer/copyAsCurl.ts`: list each recorded exchange with a Copy as cURL action that builds the command from the masked record, and a note that says credential values are masked and the command repeats the request shape, not the secret (FR-014a)
- [X] T058 [US3] Add a data source multi-select (default all) and an endpoint list limited to 10 with inline validation to `public/app/features/support-bundles/org/OrgSupportBundlesCreate.tsx` (FR-013)
- [ ] T059 [US3] Add versioned selectors for the connectivity summary, exchange list and Copy as cURL action in `packages/grafana-e2e-selectors/` (add-e2e-selectors skill)

**Checkpoint**: Connectivity results are recorded, masked and visible as standalone components. User Story 3 works independently at the API and component level.

---

## Phase 6: User Story 5 - Bundle viewer and share link (Priority: P1)

**Goal**: An organization administrator reviews a finished bundle in the browser and creates up to 3 revocable, expiring share links. A person without a Grafana account opens a link, reads the files and downloads the archive.

**Independent Test**: Create a completed bundle and a share link. Open the link in a private session with no account, read a file and download the archive. Revoke the link and confirm it no longer works.

### Tests for User Story 5

- [X] T060 [P] [US5] Test `pkg/services/supportbundles/supportbundlesimpl/share_store_test.go`: only the SHA-256 fingerprint is stored (`Share link.token_fingerprint`), a fourth active link is refused with 409 and the existing links are unchanged, revoked and expired links are not active, and `Share link.expires` is fixed at creation (FR-022, FR-024, FR-027; A-01)
- [X] T061 [P] [US5] Test `pkg/services/supportbundles/supportbundlesimpl/api_shared_test.go`: unknown, revoked, expired (`testing/synctest`) and deleted-bundle links return 404; responses contain no other bundle or organization data; an archive download increments `Share link.download_count` and sets `Share link.last_download` (FR-023, FR-025, SC-008)
- [X] T062 [P] [US5] Test in `pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go` (`testing/synctest`): a bundle with an active link is kept past the 72-hour retention until its last active link expires or is revoked (FR-028; `Support bundle.expiresAt`)
- [X] T063 [P] [US5] Write `pkg/services/supportbundles/supportbundlesimpl/share_store_integration_test.go` as `TestIntegrationShareStore...` covering the unique `Share link.token_fingerprint` and the active-link count on SQLite, MySQL and PostgreSQL
- [X] T064 [P] [US5] Test `public/app/features/support-bundles/share/ShareDialog.test.tsx` and `public/app/features/support-bundles/share/ShareLinkList.test.tsx`: the full link is shown once, the label is optional, and the list shows label, created, expiry, download count, last download and revoke (FR-024, FR-025)
- [X] T065 [P] [US5] Test `public/app/features/support-bundles/viewer/BundleViewer.test.tsx`: JSON and log files render as text, HAR renders as a request list with a detail pane, the summary renders as a table, and an encrypted bundle hides the viewer and share actions (FR-020, FR-021)

### Implementation for User Story 5

- [X] T066 [US5] Create `pkg/services/supportbundles/supportbundlesimpl/share_store.go`: generate a 32-byte token with `crypto/rand` as base64url, store `Share link.token_fingerprint` as hex SHA-256, copy `Share link.org_id` from the bundle, set `Share link.expires` to creation plus `share_link_ttl`, and enforce the limit of 3 active links per bundle in the insert transaction (FR-022, FR-024, FR-027; research.md Decision 7)
- [X] T067 [US5] Create `pkg/services/supportbundles/supportbundlesimpl/api_shared.go` with the anonymous, token-scoped routes `GET /api/support-bundles/shared/:token`, `.../files/:name` and `.../archive`. Each request checks fingerprint, revocation, expiry and bundle existence, and the response holds no other data (FR-023)
- [X] T068 [US5] Add the organization share routes `POST`, `GET` and `DELETE` under `/api/org/support-bundles/:uid/shares` in `pkg/services/supportbundles/supportbundlesimpl/api_org.go`. `POST` returns `url` only once, `GET` never returns a token, and all routes are gated by `share_links_enabled` (FR-022, FR-025, FR-044; contract Share routes)
- [X] T069 [US5] Refuse the viewer and share routes for encrypted bundles (`Support bundle.encrypted`) in `api_org.go` and `api_shared.go`. Encrypted archives remain downloadable (FR-021)
- [X] T070 [US5] Wire the viewer shell in `public/app/features/support-bundles/viewer/BundleViewer.tsx`: file list, text view for JSON and logs, HAR request list with detail pane, and summary table using `ConnectivitySummary` and `ExchangeList` from US3. Hide viewer and share actions when `encrypted` is true (FR-020, FR-021, A-08)
- [X] T071 [US5] Revoke all share links in the bundle delete path in `pkg/services/supportbundles/supportbundlesimpl/service.go` (FR-026)
- [X] T072 [US5] Change the cleanup loop in `pkg/services/supportbundles/supportbundlesimpl/service.go` to skip bundles that have an active link, and extend the read-time `expiresAt` to the last active link's expiry (FR-028; `data-model.md` Support bundle.expiresAt)
- [X] T073 [US5] Register `/support/shared/:token` as an unauthenticated route beside the public dashboards routes in `pkg/api/api.go` (research.md Decision 8)
- [X] T074 [US5] Log `bundle shared`, `bundle revoked` and `bundle downloaded` lines with `bundleUid`, `orgId`, `login` and `shareLabel` from `api_org.go` and `api_shared.go` (FR-048)
- [X] T075 [US5] Create `public/app/features/support-bundles/share/ShareDialog.tsx` (optional label, full link shown once with a copy action) and `public/app/features/support-bundles/share/ShareLinkList.tsx` (label, created, expiry, download count, last download, revoke) (FR-022, FR-025)
- [X] T076 [US5] Create `public/app/features/support-bundles/share/SharedBundlePage.tsx` as a restricted route tree that renders only the file list, the viewer and the archive download, with no navigation or user menu. Register it in `public/app/routes/routes.tsx` outside the authenticated routes (FR-023; research.md Decision 8)
- [X] T077 [US5] Add versioned selectors for the share and shared-page controls in `packages/grafana-e2e-selectors/`, then write `e2e/support-center/share-link.spec.ts`: create a link, open it in a private session, download the archive, revoke it, and confirm access returns not found (SC-008)

**Checkpoint**: Viewer and share links work end to end, and revocation and deletion take effect immediately.

---

## Phase 7: User Story 6 - Diagnostic recipe turns on debug logging without a restart (Priority: P1)

**Goal**: Support sends a signed recipe. The administrator pastes it, sees the steps and the verified publisher, and applies it. The logger runs at the requested level for the requested time, then reverts. The recipe can schedule a bundle with endpoints and collectors, and share the result.

**Independent Test**: Sign a recipe with a trusted test key from instance configuration. Paste it, confirm the verified label and step descriptions, apply it, confirm the logger is at debug during the window and restored afterwards, and confirm the scheduled bundle is created and shared.

**Note**: This story needs US3 (endpoint steps and connectivity) and US5 (share step). Publishers from configuration are enough for it. Organization-added publishers are US7.

### Tests for User Story 6

- [X] T078 [P] [US6] Test canonical form in `pkg/services/supportbundles/supportbundlesimpl/recipe_test.go` against the vectors in `pkg/services/supportbundles/supportbundlesimpl/testdata/recipe_vectors.json`: sorted UTF-16 keys, no whitespace, integers only, and `null`, non-integer numbers and non-ASCII strings refused as `malformed` (`contracts/recipe-format.md` Canonical form)
- [X] T079 [P] [US6] Test refusals in `pkg/services/supportbundles/supportbundlesimpl/recipe_test.go` in the verification order of `contracts/recipe-format.md`: `malformed`, `publisher_untrusted` naming the key id, `expired`, `signature_invalid` for a tampered step, `invalid_step` for `durationMinutes` 1441, an unknown logger, an out-of-scope collector and a second `bundle` step. Assert that nothing is applied in each case (FR-030, FR-037, SC-006)
- [X] T080 [P] [US6] Test in `pkg/infra/log/log_test.go` that the runtime per-logger override applies to existing and newly created loggers, clears back to the restore level, and needs no restart (FR-034)
- [X] T081 [P] [US6] Test `pkg/services/supportbundles/supportbundlesimpl/logoverride_reconciler_test.go` with `testing/synctest`: a debug override of 240 minutes is applied and restored within one 10-second tick of `Log level override.ends_at`; Stop now restores immediately; startup marks active rows `restored` and does not re-apply them (FR-034, FR-035, SC-005)
- [X] T082 [P] [US6] Test `pkg/services/supportbundles/supportbundlesimpl/logoverride_store_test.go`: at most one active row per logger (`Log level override` rules), a later step replaces `level` and `ends_at` and keeps `restore_level`, so a logger is never left at debug (spec edge case: two recipes)
- [X] T083 [P] [US6] Test `pkg/services/supportbundles/supportbundlesimpl/recipe_service_test.go`: the scheduled bundle contains the listed collectors plus `basic` and `serverlog`, the recipe endpoints are checked, `Support bundle.recipeId` is set, `share` creates a link, a second apply of the same `Recipe run.recipe_id` in the same org returns 409 (FR-038, FR-041), Stop now does not cancel the bundle (A-06), and the conditional claim creates one bundle when two replicas race
- [X] T084 [P] [US6] Write `pkg/services/supportbundles/supportbundlesimpl/recipe_store_integration_test.go` as `TestIntegrationRecipeStore...` covering `Recipe run.recipe_id` unique with `org_id` on SQLite, MySQL and PostgreSQL (FR-041)
- [X] T085 [P] [US6] Test `public/app/features/support-bundles/recipes/RecipePaste.test.tsx`: the label `Verified · <publisher display name>` appears, steps show in plain language, each refusal code shows its message, and nothing is applied before the apply action (FR-029, FR-031)
- [X] T086 [P] [US6] Test `public/app/features/support-bundles/recipes/RecipeStatusCard.test.tsx`: a countdown per active override, the scheduled bundle state, the share link label, and a Stop now control with the note that the scheduled bundle still runs (FR-039, A-06)

### Implementation for User Story 6

- [X] T087 [US6] Add a runtime per-logger level override (set and clear) to `pkg/infra/log/log.go`, consulted by `logManager` when it builds per-logger filters. `Reload()` keeps active overrides (research.md Decision 11)
- [X] T088 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/publisher_store.go` with the built-in placeholder publisher constant that fails verification until the real key is supplied (research.md Decision 10, R2), instance keys parsed from `recipe_publisher_keys` at startup with invalid entries logged and ignored, and key identifier validation: `Trusted publisher.key_id` must equal the first 16 hex characters of SHA-256 of the public key (FR-033)
- [X] T089 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/recipe.go`: the recipe model, the canonical JSON encoder restricted to the recipe subset, and Ed25519 verification with `crypto/ed25519`, in the verification order of `contracts/recipe-format.md`. Use no new dependency (research.md Decision 9)
- [X] T090 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/recipe_store.go`: `Recipe run` rows, with `Recipe run.recipe_id` unique with `org_id` enforced inside the insert transaction (FR-041), and `state` and `bundle_state` values per `data-model.md`
- [X] T091 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/logoverride_store.go`: `Log level override` rows with at most one active row per `logger`, keeping `restore_level` from the first override (`data-model.md` Log level override rules)
- [X] T092 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/logoverride_reconciler.go`: a 10-second reconciler with an injected clock that applies active rows locally, restores levels at `ends_at` or after Stop now, claims due scheduled bundles by a conditional update, and marks active rows `restored` at server start (FR-034, FR-035; research.md Decisions 11 and 12)
- [X] T093 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/recipe_service.go`: apply the verified steps. `log_level` creates overrides; `endpoint` adds to the bundle's endpoints; `collector` adds to the bundle's collectors; `bundle` sets `Recipe run.bundle_due_at` and `bundle_state` `scheduled`. A created bundle sets `Support bundle.recipeId`, and `share` creates a link stored on the run (FR-036 to FR-038)
- [X] T094 [US6] In `recipe_service.go`, Stop now restores every level changed by the run immediately, sets `Recipe run.state` to `stopped` and `Recipe run.stopped`, and leaves the scheduled bundle running (FR-039, A-06)
- [X] T095 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go` with `/api/org/support-recipes`: `POST /verify` (verify only), `POST /` (verify and apply, 201 or 409), `GET /`, `GET /:id`, `POST /:id/stop`, and 422 refusals with the `code` values in the contract. Gate with `support.bundles:create` and `read` (FR-029, FR-040; contract Recipe routes)
- [X] T096 [US6] Log `recipe applied`, `recipe stopped` and `recipe refused` lines with the recipe id, `orgId` and `login` from `recipe_service.go` and `api_recipes.go` (FR-048)
- [X] T097 [US6] Create `public/app/features/support-bundles/recipes/RecipePaste.tsx`: paste or upload a recipe, call verify, show each step in plain language with `Verified · <publisher display name>`, show the refusal message for each code, and apply only on an explicit action (FR-029, FR-031)
- [X] T098 [US6] Create `public/app/features/support-bundles/recipes/RecipeStatusCard.tsx`: countdown per active override, bundle state, share link label and the Stop now control (FR-039)
- [X] T099 [US6] Add the recipe state to `public/app/features/support-bundles/state/actions.ts` and `public/app/features/support-bundles/state/reducers.ts`, and register the recipes page in `public/app/routes/routes.tsx` behind the toggle
- [X] T100 [US6] Add versioned selectors for the recipe paste, verified label, step list and status card in `packages/grafana-e2e-selectors/`, then write `e2e/support-center/recipe.spec.ts` using a test key from instance configuration: paste, verify, apply, and see the status card

**Checkpoint**: Recipes verify, apply, restore and schedule correctly on the org page. SC-005 and SC-006 are covered by tests.

---

## Phase 8: User Story 4 - Server log excerpt in every bundle (Priority: P2)

**Goal**: Every bundle contains a point-in-time snapshot of the most recent server log lines, capped at `server_log_lines`, and records which replica produced it.

**Independent Test**: Log a known marker on the server, create a bundle, and confirm the excerpt contains the marker, is no longer than `server_log_lines`, and that `basic.json` names the replica.

**Note**: The `serverlog` collector and always-included rule exist from T008 and T009. This phase completes the snapshot, the limit and the replica identifier.

### Tests for User Story 4

- [X] T101 [P] [US4] Test `pkg/services/supportbundles/supportbundlesimpl/collectors_serverlog_test.go`: the default limit is 2,000 lines, a configured `server_log_lines` is honored, fewer lines than the limit return all lines with no error, and lines written after the snapshot starts are excluded (FR-017, FR-018)
- [X] T102 [P] [US4] Test `pkg/services/supportbundles/supportbundlesimpl/collectors_basic_test.go`: `basic.json` records `Support bundle.replica`, and records that the excerpt is empty when the log is only written to stdout (FR-019; research.md R3)

### Implementation for User Story 4

- [X] T103 [US4] Complete the `serverlog` collector in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`: take a point-in-time snapshot at the start of collection, read the last `server_log_lines` lines from the configured log file, and write an empty excerpt with a note when no file is available (FR-017, FR-018; research.md Decision 6)
- [X] T104 [US4] Write `Support bundle.replica` into `basic.json` in `pkg/services/supportbundles/supportbundlesimpl/collectors.go`, using the configured replica identifier and falling back to the host name (FR-019)
- [X] T105 [US4] Confirm the supported log destinations and record them in `specs/001-support-center/research.md` R3 before the excerpt source is finalized

**Checkpoint**: Each bundle includes a bounded, point-in-time log excerpt identified by replica.

---

## Phase 9: User Story 7 - Trusted publishers (Priority: P2)

**Goal**: Organization administrators add publisher keys with a display name for their own organization. Recipes signed by those keys show that name as verified there.

**Independent Test**: As an organization administrator, add a publisher. Paste a recipe signed with the matching private key and confirm it is verified under the display name. Remove the publisher and confirm the same recipe is refused.

### Tests for User Story 7

- [X] T106 [P] [US7] Test `pkg/services/supportbundles/supportbundlesimpl/publisher_store_test.go`: a key identifier that does not match the key is refused on add (FR-033, US7-5); a key registered in organization A is untrusted in organization B (US7-2); an instance key is trusted in any organization (US7-3); removing a publisher makes its recipes refused while already-applied overrides keep running (spec edge case)
- [X] T107 [P] [US7] Test `pkg/services/supportbundles/supportbundlesimpl/api_publishers_test.go`: list, add and remove require `support.bundles:publish`, Editor gets 403, and add returns `keyId`, `displayName`, `createdBy` and `created` (FR-032; US7-1)
- [X] T108 [P] [US7] Write `pkg/services/supportbundles/supportbundlesimpl/publisher_store_integration_test.go` as `TestIntegrationPublisherStore...` covering `Trusted publisher.key_id` unique per organization on SQLite, MySQL and PostgreSQL
- [X] T109 [P] [US7] Test `public/app/features/support-bundles/publishers/OrgPublishers.test.tsx`: the list shows key id, display name and creation details, and the add form rejects a malformed public key

### Implementation for User Story 7

- [X] T110 [US7] Extend `pkg/services/supportbundles/supportbundlesimpl/publisher_store.go` with organization publishers in `support_bundle_publisher` (`Trusted publisher.org_id`) and the lookup order built-in, then instance, then the applying organization (`data-model.md` Trusted publisher scope lookup)
- [X] T111 [US7] Create `pkg/services/supportbundles/supportbundlesimpl/api_publishers.go` with `GET`, `POST` and `DELETE` on `/api/org/support-publishers` per the contract. `POST` refuses a key identifier that does not match the key (FR-033)
- [X] T112 [US7] In `pkg/services/supportbundles/supportbundlesimpl/recipe_service.go`, store the publisher type found by the lookup in `Recipe run.publisher_type` for usage statistics (FR-049)
- [X] T113 [US7] Create `public/app/features/support-bundles/publishers/OrgPublishers.tsx` with the list, the add form (key identifier shown, display name, public key) and remove, and register it in `public/app/routes/routes.tsx` behind the toggle and `org_bundles_enabled`
- [X] T114 [US7] Add versioned selectors for the publisher list and form in `packages/grafana-e2e-selectors/` and wire them into `OrgPublishers.tsx`

**Checkpoint**: Organization publishers are managed, scoped to their organization, and recipes show the display name.

---

## Phase 10: User Story 8 - Server admin applies instance-wide recipes and bundles (Priority: P3)

**Goal**: A server administrator applies recipes from Server admin → Support → Recipes. Their log steps apply to the whole server and their bundle step creates an instance-wide bundle.

**Independent Test**: As a server administrator, apply a verified recipe with a log step on the instance page. The level changes for the duration and the resulting bundle is instance-scoped.

### Tests for User Story 8

- [X] T115 [P] [US8] Test `pkg/services/supportbundles/supportbundlesimpl/api_recipes_test.go`: `/api/support-recipes` requires GrafanaAdmin when `server_admin_only` is true, and an organization administrator gets 403 (US8-2)
- [X] T116 [P] [US8] Test in `pkg/services/supportbundles/supportbundlesimpl/recipe_service_test.go` that an instance recipe changes the server-wide level for its duration and creates a bundle with `Support bundle.scope` `instance` and `Support bundle.orgId` 0 (US8-1)

### Implementation for User Story 8

- [X] T117 [US8] Add `/api/support-recipes` routes in `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go` with `Recipe run.org_id` 0 for instance-wide application (contract Recipe routes)
- [X] T118 [US8] In `pkg/services/supportbundles/supportbundlesimpl/recipe_service.go`, apply instance log steps server-wide and create instance-scoped bundles for bundle steps
- [X] T119 [US8] Create `public/app/features/support-bundles/recipes/InstanceRecipes.tsx` reusing `RecipePaste` and `RecipeStatusCard` under Server admin → Support → Recipes, and register the route in `public/app/routes/routes.tsx`

**Checkpoint**: Instance-wide recipes work alongside organization recipes.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Observability, usage statistics, integration coverage, and release readiness across all stories

- [X] T120 Register the histogram `grafana_support_bundle_creation_duration_seconds` with label `scope` and the counter `grafana_support_bundle_share_downloads_total` with no labels in `pkg/services/supportbundles/supportbundlesimpl/metrics.go`, using the injected registerer and no package-level `promauto`. Review against `contribute/backend/instrumentation.md` (FR-050; research.md Decision 13)
- [X] T121 Add usage statistics in `pkg/services/supportbundles/supportbundlesimpl/service.go` through `usageStats.RegisterMetricsFunc`: bundles per scope, collectors selected, share links created, share downloads, and recipes applied per publisher type (FR-049)
- [X] T122 Audit the FR-048 log lines in `service.go`, `api_org.go`, `api_shared.go`, `api_recipes.go` and `recipe_service.go`: every create, download, share, revoke, delete, apply, stop and refuse line carries `bundleUid`, `orgId`, `login` and, for shares, `shareLabel`
- [X] T123 Confirm `make gen-go` and `make gen-feature-toggles` leave no diff after the final constructor and toggle changes (`pkg/server/wire_core.go`, `pkg/services/featuremgmt/toggles_gen.csv`)
- [X] T124 Run the integration suites across the database matrix: `make devenv sources=postgres_tests,mysql_tests`, then `make test-go-integration-postgres` and the MySQL integration target, covering all `TestIntegration*` tests from T063, T084 and T108
- [ ] T125 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, `pnpm exec jest --no-watch public/app/features/support-bundles` and `pnpm e2e:playwright e2e/support-center/` and record the results
- [ ] T126 Run each scenario in `specs/001-support-center/quickstart.md` against a local instance, and record pass or fail for each in that file's terms
- [ ] T127 Replace the built-in placeholder publisher in `pkg/services/supportbundles/supportbundlesimpl/publisher_store.go` with the Grafana Labs Support public key once the Support team provides it. BLOCKED on external input; blocks GA only (research.md Decision 10, R2)
- [ ] T128 Request security review of the items flagged in `specs/001-support-center/research.md` R3 to R7 and spec A-02, A-03, A-05 and A-13, covering credential masking, log exposure, server-wide log levels, outbound requests and share-link rate limiting
- [ ] T129 Prepare separate backend and frontend change sets, as AGENTS.md requires, with the backend set covering `pkg/` and the frontend set covering `public/app/`, `packages/` and `e2e/`. Do not run `git push` without explicit human approval (AGENTS.md Human Review Gates)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 10)**: Depend on Foundational. Ordered by priority: US1, US2, US3, US5, US6 (P1), then US4, US7 (P2), then US8 (P3)
- **Polish (Final Phase)**: Depends on the user stories being complete

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent. This is the MVP.
- **US2 (P1)**: Starts after Foundational. Independent of US1 at the API level. Shares `api.go` with US1's routes.
- **US3 (P1)**: Starts after Foundational and US1 (bundles and org create route). Its viewer components are wired in US5.
- **US5 (P1)**: Starts after US1 (bundles, download) and US3 (summary and exchange components for the viewer).
- **US6 (P1)**: Starts after US3 (endpoint steps and connectivity) and US5 (share step). Its publisher lookup uses configuration only.
- **US4 (P2)**: Starts after Foundational. Completes the `serverlog` collector from T008. Independent of other stories.
- **US7 (P2)**: Starts after US6 (`recipe.go` and the lookup seam from T088).
- **US8 (P3)**: Starts after US6 and US7 (recipe apply path and publisher lookup).

### Within Each User Story

- Tests are written first and must fail before implementation
- Stores before services, services before routes, backend before the frontend pages that call them
- Story complete before the next priority starts

### Parallel Opportunities

- Setup: T002 runs in parallel with T001
- Foundational: T005, T011, T012, T013, T014 and T015 run in parallel (different files)
- Within each story, test tasks marked [P] run in parallel
- Backend and frontend tasks of a story can run in parallel once the API contract in `contracts/support-center-api.md` is fixed
- Different stories can be taken by different people after Foundational, except where a dependency is listed above

### Parallel Example: User Story 3

```bash
# Tests in parallel (different files):
Task: T040 endpoints_test.go
Task: T041 redact_test.go
Task: T042 connectivity_test.go
Task: T043 har_test.go
Task: T045 ConnectivitySummary.test.tsx and copyAsCurl.test.ts

# Backend recorders in parallel once tests exist:
Task: T047 exchange_recorder.go
Task: T051 redact.go
Task: T052 har.go
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001 to T002)
2. Complete Phase 2: Foundational (T003 to T015). This is critical and blocks all stories
3. Complete Phase 3: User Story 1 (T016 to T029)
4. **STOP and VALIDATE**: an organization administrator creates and downloads an org bundle, and Editors and Viewers are refused (SC-001, US1 independent test)
5. Ship the backend and frontend change sets for the MVP after review

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → org bundles (MVP)
3. US2 → instance compatibility confirmed (SC-009)
4. US3 → connectivity checks and masking (SC-007)
5. US5 → viewer and share links (SC-004, SC-008)
6. US6 → recipes, log restore and scheduled bundles (SC-005, SC-006)
7. US4, US7 → log excerpt limits and organization publishers
8. US8 → instance-wide recipes
9. Polish → metrics, usage statistics, integration and release checks

### Public Preview Scope

Public preview (Grafana 13.5) requires US1 to US6. US4, US7 and US8 are P2 and P3. Their scope is part of the same preview unless product decides otherwise.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- [Story] labels map each task to its user story for traceability
- Each user story phase is independently testable at its checkpoint
- Verify that tests fail before implementing
- `TestIntegration*` names run the SQL matrix. SQLite-only and SQL-independent tests run once in the normal suite (AGENTS.md)
- Test-only fixtures use neutral keys and identifiers. The real Grafana Labs Support key is not stored in this repository (T127)

### Decisions recorded during task generation

- **Tests included**: plan.md names tests in each phase and AGENTS.md requires them, so test tasks are included in every story phase.
- **Phase order**: user stories follow spec priority (P1 then P2 then P3). The plan's five delivery phases are kept as PR groupings, not as the task order. The serverlog collector is moved into Foundational (T008) because US1's acceptance scenario 2 already requires it in every org bundle.
- **Collector scope as a set**: `data-model.md` names `Collector.Scope` as a single enum, but research.md Decision 3 gives `basic` and `serverlog` both scopes. T005 stores a set of the enum values. This needs confirming in the data model.
- **Viewer wiring**: the connectivity components in US3 are standalone and are wired into the viewer shell in US5 (T070), which avoids making US3 depend on the share work.
- **Built-in publisher**: US7-4 expects the built-in key to verify recipes, but research.md R2 says the key is a placeholder that fails closed until the Support team supplies it. Tests use a test key injected through the publisher seam (T088, T127).
- **Frontend and backend PRs**: kept as separate change sets (T129), as AGENTS.md requires. Frontend tasks depend on the contract and do not wait for backend merges.
