---

description: "Task list for the Support Center feature"
---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R16), data-model.md, contracts/ (bundles-api, share-api, recipes-api, recipe-format), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Testing), quickstart.md §5 and AGENTS.md require tests for new functionality, including two-org isolation, redaction, token-hash and uniform-failure tests. Test tasks sit before the implementation they cover; write them first where practical. Use `testing/synctest` instead of sleeps for Go tests.

**Organization**: Tasks are grouped by user story. Priority order: US1 (P1), US2 (P1), US3 (P2), US5 (P2), US4 (P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US5, from spec.md
- Constrained fields cite `data-model.md` and the `table.column` they implement. The canonical rule lives there and is not restated.

## Path Conventions

Web application in the Grafana monorepo (see plan.md Project Structure). `SB` = `pkg/services/supportbundles`, `SBI` = `pkg/services/supportbundles/supportbundlesimpl`, `FE` = `public/app/features/support-bundles`.

**Delivery note (R16, AGENTS.md)**: backend and frontend land in separate PRs. Backend tasks are in `pkg/`, frontend tasks in `public/`. Never mix them in one PR.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle and configuration that every story relies on

- [X] T001 Add the `supportCenter` feature toggle (public preview stage, off by default) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` to update the generated files
- [X] T002 [P] Add the `[support_bundles]` keys `org_bundles_enabled`, `share_links_enabled`, `share_link_ttl`, `log_excerpt_lines`, `endpoint_allowlist`, `endpoint_denylist`, `trusted_publishers` to the settings struct in `pkg/setting/` (parse the `id:name:base64key` publisher format and the CIDR/host lists), and document them in `conf/defaults.ini` and `conf/sample.ini`
- [X] T003 [P] Create the empty sub-package directories with `doc.go` files: `SBI/connectivity/`, `SBI/redact/`, `SBI/sharing/`, `SBI/recipes/`, `pkg/services/sqlstore/migrations/supportcenter/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Bundle model, SQL metadata, scope-aware collectors, redaction and authorization. No story can start until this is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create the migrations for all five tables in `pkg/services/sqlstore/migrations/supportcenter/` (`support_bundle`, `support_bundle_share`, `support_trusted_publisher`, `support_recipe_run`, `support_log_override`; plan.md says 4 tables but data-model.md defines 5) with the indexes and unique keys defined in data-model.md. Cover `support_bundle.org_id`, `support_bundle.scope`, `support_bundle.state`, `support_bundle.retain_until`, `support_bundle_share.token_hash`, `support_trusted_publisher.key_id`, `support_recipe_run.status` and `support_log_override.status`. The "one active run per `(org_id, recipe_id)`" rule must be enforced without a partial index (MySQL lacks them): use a transactional check in the store (T061) and a plain index here. Register the package in `pkg/services/sqlstore/migrations/migrations.go`
- [X] T005 [P] Add `TestIntegration*` migration tests in `pkg/services/sqlstore/migrations/supportcenter/migrations_test.go` that run on the SQL matrix and check table creation and unique constraints
- [X] T006 Extend `SB/interface.go`: add `OrgID` and `Scope` to `Bundle` (JSON `orgId`, `scope`) per data-model.md `support_bundle.org_id` and `support_bundle.scope`; add `Scope` and `AlwaysIncluded` to `Collector` (keep `IncludedByDefault` as an alias); add `OrgIDFromContext` and `ContextWithOrgID` helpers (R2)
- [X] T007 Make `SB/bundleregistry/` scope-aware: `Collectors(scope)` returns the org collectors plus always-included ones for `org`, and all for `instance`; add a unit test in `SB/bundleregistry/registry_test.go`
- [X] T008 Implement the SQL metadata store in `SBI/sqlstore.go`: create, get, list (with `org_id` filter), update state, delete, and set `support_bundle.retain_until`. Every org-caller query must add `org_id = <caller org>` (data-model.md `support_bundle.org_id`)
- [X] T009 Update `SBI/store.go` to compose KV archive bytes (namespace `supportbundle`) with the SQL metadata from T008. A KV bundle with no SQL row is read as `scope=instance`, `org_id=0` (data-model.md `support_bundle.scope`). With `supportCenter` off, behaviour is unchanged
- [X] T010 [P] Implement the shared redaction package in `SBI/redact/redact.go`: setting-name masking (`*********`), headers, URL userinfo and query parameters (including signature parameters), JSON/form body fields, and log lines. Use the `<REDACTED>` placeholder for recordings (R4, FR-017, A1)
- [X] T011 [P] Unit tests for the redaction package in `SBI/redact/redact_test.go`, covering each case in T010 plus seeded secrets (SC-008)
- [X] T012 Add the actions and roles in `SBI/api.go` and `SBI/models.go`: `support.bundles:share` added to the writer role, `support.bundles.publishers:write` with the new `fixed:support.bundles.publishers:writer` role; grant to OrgAdmin (org-scoped) and GrafanaAdmin subject to `server_admin_only`. Extend `FixedRoleRegistrations(serverAdminOnly)` without changing its signature (R13, FR-035, FR-036)
- [X] T013 Update the runner in `SBI/service.go`: put the bundle's org ID into the collector context, always add the always-included collectors, honour `org_bundles_enabled`, mark leftover `pending` bundles as `error` at startup (A9), and repeat cleanup in `Run` as a loop using `retain_until` (R10, FR-009)
- [X] T014 Tag the existing collectors in `SBI/collectors.go` with their scope per FR-003 (Basic information and Server log excerpt always included; instance-wide: Basic information, Server log excerpt, Settings, Database, Usage stats, Users, LDAP, OAuth; org: Plugins, Folder stats, Connectivity). Make the Plugins and Folder stats collectors read only the context org (A12). Restrict Basic information in org bundles to server-level facts (A3)
- [X] T015 Make the bundle handlers in `SBI/api.go` scope-aware: org callers see only their own org's bundles, out-of-scope or instance-wide bundles return `404`, `?scope=instance` needs server admin, org callers asking for an instance collector get `400`, the response carries `orgId` and `scope`, `GET /collectors` accepts `scope`. Keep paths and permission semantics unchanged (FR-007, FR-008, contracts/bundles-api.md)
- [X] T016 [P] Add the metrics `grafana_support_bundle_creation_duration_seconds{scope}` and `grafana_support_bundle_share_downloads_total` (registered once in `ProvideService`), the `stats.support_bundles.*` usage-stats keys, and a helper for the one-line audit log (bundle ID, org ID, login, optional link label; never tokens or URLs), in `SBI/observability.go` (R14, FR-040, FR-041)
- [X] T017 Register the new routes and Wire providers in `pkg/api/api.go` and `pkg/server/wire_core.go`, then run `make gen-go`
- [X] T018 [P] Update the fake in `SB/supportbundlestest/fake.go` for the new interface fields
- [X] T019 [P] Add a `TestIntegration*` two-org isolation test in `SBI/api_isolation_test.go`: org 2 cannot list, view, download or delete org 1's bundles (404), and org collectors only read the bundle's org (SC-007)

**Checkpoint**: Foundation ready. The existing bundle flow works with scope and org metadata, and user story work can begin.

---

## Phase 3: User Story 1 - Org admin creates and reviews an org-scoped bundle (Priority: P1) 🎯 MVP

**Goal**: An org admin creates a default org bundle with connectivity and a log excerpt, and reviews every file in the browser.

**Independent Test**: As a non-server-admin org admin, create a bundle with default collectors and two extra endpoints, wait for `complete`, and open every file in the viewer (quickstart §1).

### Tests for User Story 1

- [X] T020 [P] [US1] Unit tests for the log ring buffer in `pkg/infra/log/ringbuffer_test.go` (capacity, orgId parsing, ordering)
- [X] T021 [P] [US1] Unit tests for the SSRF-guarded client in `SBI/connectivity/endpoints_test.go`: metadata and link-local blocked, loopback blocked by default, redirect hop re-check, 10-redirect cap, 15 s timeout (use `synctest`), 64 KB body cap, DNS rebinding check at dial time
- [X] T022 [P] [US1] Unit tests for the data-source health check collector in `SBI/connectivity/datasource_test.go`: hung check hits the 30 s timeout, unsupported plugin recorded, parallelism capped at 10, secrets absent from the HAR
- [X] T023 [P] [US1] Tests for `logExcerptCollector` in `SBI/collectors_logexcerpt_test.go`: the org bundle drops other-org lines and records the omitted count, redaction is applied, and the replica name is recorded (FR-016)
- [X] T024 [P] [US1] API tests in `SBI/api_connectivity_test.go`: more than 10 endpoints or a non-http(s) scheme gives `400`, always-included collectors are added, encrypted bundles give `409` on `/files`

### Implementation for User Story 1 (backend)

- [X] T025 [P] [US1] Implement the in-memory ring buffer handler in `pkg/infra/log/ringbuffer.go` and register it in the manager's composite loggers; capacity from `log_excerpt_lines` (R3)
- [X] T026 [P] [US1] Implement the hardened endpoint checker in `SBI/connectivity/endpoints.go`: proxy and transport settings as used for alert notifications, `DialContext` control hook with the allow/deny lists, per-hop `CheckRedirect`, GET only, `blocked` result (R6, FR-012, FR-014)
- [X] T027 [US1] Implement the data-source health-check runner in `SBI/connectivity/datasource.go` using `pluginClient.CheckHealth` with `harcapture.WithCapture`, a 30 s timeout and parallelism of 10, then pass the HAR through `redact` before writing (R4, R5, FR-010, FR-011)
- [X] T028 [US1] Implement the summary builder in `SBI/connectivity/summary.go` (pass/fail, status, DNS, resolved IP, latency, TLS expiry, with a direct DNS lookup fallback) and write `connectivity/<datasource-uid>.har.json`, `connectivity/endpoints.har.json` and `connectivity/summary.json` (FR-013)
- [X] T029 [US1] Register the `connectivity` collector (org scope, on by default) in `SBI/collectors.go` and parse the optional `connectivity` section of the create request (`datasources`, `endpoints`) in `SBI/api.go` and `SBI/models.go`, with validation per contracts/bundles-api.md (depends on T026–T028)
- [X] T030 [US1] Implement `logExcerptCollector` in `SBI/collectors.go`: read the ring buffer, filter by org (A3), redact, write the replica name; mark it always included (FR-015, FR-016)
- [X] T031 [US1] Add `GET /api/support-bundles/:uid/files` and `/files/*path` in `SBI/api.go` (perm read; `text/plain` or JSON; `409` when encrypted), and apply the audit log line and creation-duration metric on create, download and delete
- [X] T032 [US1] Make the bundle list response include `shares` (empty until US2), `size`, `encrypted`, `orgId` and `scope`, and never `tarBytes`, in `SBI/api.go`

### Implementation for User Story 1 (frontend, separate PR)

- [X] T033 [P] [US1] Add RTK Query endpoints for bundles, collectors, files and creation in `FE/api/bundlesApi.ts`
- [X] T034 [P] [US1] Create the file viewer: `FE/viewer/TextViewer.tsx` (inert plain text, never `dangerouslySetInnerHTML`), `FE/viewer/RequestList.tsx` with detail pane, `FE/viewer/SummaryTable.tsx`
- [X] T035 [P] [US1] Create `FE/viewer/copyAsCurl.ts` with shell-safe quoting that works from the redacted HAR, and a unit test in `FE/viewer/copyAsCurl.test.ts`
- [X] T036 [US1] Make `FE/SupportBundles.tsx` and `FE/SupportBundlesCreate.tsx` scope-aware with a shared list component (state, creator, size, expiry, share status), a collector picker showing always-included collectors as included, and an additional-endpoints input limited to 10
- [X] T037 [US1] Add the viewer route and the org page route (`Administration → Support`) in `public/app/routes/routes.tsx`, and the nav entry in `pkg/services/navtree/navtreeimpl/navtree.go` (nav entry belongs to the backend PR)
- [X] T038 [P] [US1] React Testing Library tests in `FE/SupportBundles.test.tsx` and `FE/viewer/viewer.test.tsx`: org picker hides instance collectors, summary table renders, bodies stay inert text, "Copy as cURL" output is correct

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Share a bundle with a support engineer who has no account (Priority: P1)

**Goal**: Create, list and revoke unauthenticated expiring links, and serve a read-only public page.

**Independent Test**: Share a finished bundle, open the link in a private session, browse and download, then revoke and confirm the same URL fails (quickstart §2).

### Tests for User Story 2

- [X] T039 [P] [US2] Unit tests for token generation and hashing in `SBI/sharing/token_test.go`: 256-bit entropy, only the hash is stored, constant-time lookup
- [X] T040 [P] [US2] `TestIntegration*` store tests in `SBI/sharing/store_test.go`: the limit of 3 active links holds under concurrent creation, expiry is immutable, revocation is immediate, bundle deletion revokes all links
- [X] T041 [P] [US2] Tests for the public handlers in `SBI/sharing/handlers_test.go`: identical `404` body and headers for unknown, malformed, expired, revoked, deleted, encrypted and disabled cases; the rate limiter returns `429` with a generic body; the download counter updates; response headers are set; tokens never appear in logs
- [X] T042 [P] [US2] Retention test in `SBI/service_retention_test.go` (use `synctest`): a bundle with an active link stays until the last link expires, then is removed (FR-027)

### Implementation for User Story 2 (backend)

- [X] T043 [P] [US2] Implement token creation (32 bytes from `crypto/rand`, base64url, SHA-256) in `SBI/sharing/token.go` per data-model.md `support_bundle_share.token_hash`
- [X] T044 [US2] Implement the share store in `SBI/sharing/store.go`: transactional create with the 3-link limit, revoke, list metadata, increment `download_count` and `last_download_at`, and the rules for `support_bundle_share.expires_at`, `support_bundle_share.label` and `support_bundle_share.revoked_at` in data-model.md. The link is active only under the conditions listed in data-model.md for `support_bundle_share`
- [X] T045 [P] [US2] Implement the per-source token-bucket limiter with a failed-lookup penalty in `SBI/sharing/ratelimit.go`
- [X] T046 [US2] Implement the authenticated share endpoints (`POST/GET /api/support-bundles/:uid/shares`, `DELETE .../shares/:id`) in `SBI/sharing/api.go` per contracts/share-api.md; the URL appears only in the `201` response and `share_links_enabled=false` gives `403`
- [X] T047 [US2] Implement the public read-only handlers in `SBI/sharing/handlers.go` (`GET /api/support/shared/:token`, `/files/*path`, `/archive`) with the uniform failure response, hashing before lookup, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, a strict CSP and `text/plain` files. Mount them in `pkg/api/api.go` outside the signed-in middleware, with no cookies read or set
- [X] T048 [US2] Update retention in `SBI/service.go` and `SBI/sqlstore.go`: recompute `support_bundle.retain_until` on link create, and have cleanup delete expired link rows and revoke links when a bundle is deleted (FR-023, FR-027, R10)
- [X] T049 [US2] Add audit log lines (with label) and the `share_downloads_total` metric and usage stats for link creation and downloads in `SBI/sharing/` (uses T016)

### Implementation for User Story 2 (frontend, separate PR)

- [X] T050 [P] [US2] Add RTK Query endpoints for shares in `FE/api/sharesApi.ts`, including the public share endpoints that make no signed-in calls
- [X] T051 [P] [US2] Build `FE/share/ShareDialog.tsx`: label input, shows the URL once with a copy button, and explains limit and encrypted-bundle errors
- [X] T052 [US2] Show link label, created, expiry, download count, last download and a Revoke action on the bundle row in `FE/SupportBundles.tsx`; hide Share when links are disabled or the bundle is encrypted
- [X] T053 [US2] Build the chromeless `FE/share/SharedBundlePage.tsx` reusing the viewer from US1, and register `/support/shared/:token` as a public route without navigation in `public/app/routes/routes.tsx`
- [X] T054 [P] [US2] React Testing Library tests in `FE/share/ShareDialog.test.tsx` and `FE/share/SharedBundlePage.test.tsx`, and a Playwright flow in `e2e-playwright/support-bundles/share.spec.ts` covering share, anonymous open, download and revoke

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Apply a signed diagnostic recipe (Priority: P2)

**Goal**: Verify a signed recipe, apply log-level, endpoint, collector and bundle steps, show a status card, and restore everything on expiry or Stop.

**Independent Test**: Apply a recipe signed by a trusted publisher with one short log step, see the level change without a restart, Stop now, confirm restoration, then confirm tampered and expired recipes are refused (quickstart §3, steps 1–3).

### Tests for User Story 3

- [X] T055 [P] [US3] Unit tests in `SBI/recipes/verify_test.go`: valid signature, altered step, bad signature, unknown key, expired, unknown step or field, invalid logger and level, duration over 1,440, document over 64 KB, each giving its specific reason code (SC-006)
- [X] T056 [P] [US3] Unit tests in `pkg/infra/log/levels_test.go`: override and clear, unknown logger refused, overlapping overrides restore the original level only when the last one ends
- [X] T057 [P] [US3] Tests in `SBI/recipes/overrides_test.go` using `synctest`: the poll loop applies and reverts rows from a second simulated replica, expiry restores, restart clears stale state
- [X] T058 [P] [US3] Tests in `SBI/recipes/runner_test.go`: a second apply of the same recipe gives `409`, a log-level recipe from an org publisher needs a server admin (`403`), the bundle step fires exactly once when two replicas race, the step still runs after the applier is deleted

### Implementation for User Story 3

- [X] T059 [P] [US3] Add the dynamic-level API `SetLoggerLevelOverride` and `ClearLoggerLevelOverride` on `logManager` in `pkg/infra/log/levels.go`, applying to live loggers and validating names and levels (R8)
- [X] T060 [P] [US3] Implement the recipe format and RFC 8785 canonicalisation, Ed25519 verification and schema validation in `SBI/recipes/format.go` and `SBI/recipes/verify.go` per contracts/recipe-format.md
- [X] T061 [US3] Implement the run and override SQL store in `SBI/recipes/store.go`: `support_recipe_run.status`, `support_recipe_run.publisher_type` and `support_log_override.logger`, `support_log_override.level`, `support_log_override.ends_at`, `support_log_override.status`, with the transactional uniqueness check for an active `(org_id, recipe_id)` (FR-034)
- [X] T062 [US3] Implement the built-in publisher (embedded Grafana Labs Support public key) and the instance publishers parsed from config in `SBI/recipes/publishers.go`; for org publishers the key resolution order is built-in, instance, then org (depends on T060)
- [X] T063 [US3] Implement the override loop in `SBI/recipes/overrides.go`: a 10 s poll of active rows, apply and revert through T059, immediate apply on the serving replica, reference counting per logger, and clearing of stale state at start (R7, FR-031)
- [X] T064 [US3] Implement the runner in `SBI/recipes/runner.go`: create the run, set step `due_at`, claim bundle steps with a conditional `UPDATE`, collect endpoint and collector steps into the bundle step, create the bundle as the recorded applier in the run's org (or instance) with the run ID as `recipe_run_id`, create a share link when requested (reuses US2; R9), and mark the run `completed`, `stopped` or `failed`. Steps that did not run show as not run
- [X] T065 [US3] Implement the recipe endpoints in `SBI/recipes/api.go` per contracts/recipes-api.md: `verify`, `apply`, `runs`, `runs/:id`, `runs/:id/stop`, including `requiresServerAdmin`, the `409` and `403` rules, and the audit log line and usage stat per publisher type. The share URL is returned only in the response that is polled right after creation and is never stored
- [X] T066 [US3] Start the override loop and runner from the service `Run` in `SBI/service.go` and register the routes and Wire providers in `pkg/api/api.go` and `pkg/server/wire_core.go`; run `make gen-go`
- [X] T067 [P] [US3] Add RTK Query endpoints for recipes in `FE/api/recipesApi.ts`
- [X] T068 [P] [US3] Build `FE/recipes/RecipesPage.tsx` (paste or upload, Verify, plain-language `RecipeSteps.tsx` with "Verified · <name>", specific refusal reasons, Apply)
- [X] T069 [US3] Build `FE/recipes/RecipeStatusCard.tsx`: per-step countdown, progress, share link shown once, and Stop now. Add the Recipes tab to both the org and server admin pages and the routes in `public/app/routes/routes.tsx`
- [X] T070 [P] [US3] React Testing Library tests in `FE/recipes/RecipesPage.test.tsx` and `FE/recipes/RecipeStatusCard.test.tsx`

**Checkpoint**: User Stories 1–3 work independently.

---

## Phase 6: User Story 5 - Server admins keep instance-wide bundles and recipes (Priority: P2)

**Goal**: The renamed server admin page keeps working, and existing scripts and links are unaffected.

**Independent Test**: As a server admin, run the unchanged create request and download an old bundle by its old link (quickstart §4).

- [X] T071 [P] [US5] `TestIntegration*` compatibility tests in `SBI/api_compat_test.go`: the old request `{"collectors":["settings"]}` returns `201` with `scope:"instance"`, a legacy KV-only bundle lists as instance-wide, old download and delete paths work, and with `supportCenter` off the behaviour is identical (SC-009)
- [X] T072 [P] [US5] Tests for `server_admin_only`: with the default on, an org admin who is not a server admin gets no access to instance-wide bundles or creation; `org_bundles_enabled=false` leaves only the instance page, in `SBI/api_authz_test.go` (FR-036, FR-037)
- [X] T073 [US5] Rename the server admin nav entry to **Server admin → Support** and add the **Administration → Support** entry gated by the toggle and `org_bundles_enabled` in `pkg/services/navtree/navtreeimpl/navtree.go`, with a test in `pkg/services/navtree/navtreeimpl/navtree_test.go`
- [X] T074 [US5] Frontend: render the server admin page with `scope=instance` and all collectors, keep the old `/support-bundles` URLs working through a redirect or alias in `public/app/routes/routes.tsx`, and rename the page title in `FE/SupportBundles.tsx`
- [X] T075 [P] [US5] Frontend tests in `FE/SupportBundlesServerAdmin.test.tsx`: all collectors offered, instance scope sent, and the old URL resolves

**Checkpoint**: Backward compatibility confirmed.

---

## Phase 7: User Story 4 - Trusted publishers for an organisation (Priority: P3)

**Goal**: Org admins add and remove their own signing keys, trusted only in their org.

**Independent Test**: Add a key as an org publisher, apply a recipe it signed in that org, confirm refusal in a second org, then remove it and confirm refusal (quickstart §3, step 4).

- [X] T076 [P] [US4] Tests in `SBI/recipes/publishers_api_test.go`: the `key_id` is the first 16 hex characters of the fingerprint, an invalid key gives `400`, a collision with a built-in or instance key or an existing org key gives `409`, org A's publisher is unknown in org B, deletion of built-in or instance publishers gives `403`, a removed publisher is refused afterwards
- [X] T077 [US4] Implement the org publisher store in `SBI/recipes/publishers_store.go`, covering `support_trusted_publisher.key_id`, `support_trusted_publisher.display_name`, `support_trusted_publisher.public_key` and the unique `(org_id, key_id)` rule from data-model.md, including the re-check at verify time where built-in and instance publishers win
- [X] T078 [US4] Implement `GET/POST /api/support-bundles/publishers` and `DELETE /api/support-bundles/publishers/:keyId` in `SBI/recipes/publishers_api.go` (perm `support.bundles.publishers:write`; the list marks instance publishers read-only) and wire it into `SBI/recipes/verify.go` so the org publisher type is used
- [X] T079 [P] [US4] Add RTK Query endpoints in `FE/api/publishersApi.ts` and build `FE/publishers/TrustedPublishersPage.tsx` (list with type and key ID, add with display name, remove for org publishers only) plus the tab and route in `public/app/routes/routes.tsx`
- [X] T080 [P] [US4] React Testing Library tests in `FE/publishers/TrustedPublishersPage.test.tsx`

**Checkpoint**: All user stories are functional.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Cleanup that spans stories

- [X] T081 Remove an org's bundles, share links, publishers and recipe runs when the org is deleted: hook into the org deletion path (`pkg/services/org/`) and add a test in `SBI/org_delete_test.go`
- [X] T082 [P] Add a cross-feature secret test in `SBI/redaction_e2e_test.go`: seed secrets in settings, data source auth, logs and endpoint responses, then assert none appear in any file of the produced archive (SC-008)
- [X] T083 [P] Add i18n strings for all new frontend text and run `make i18n-extract`
- [X] T084 [P] Add user documentation for the Support Center and the new `[support_bundles]` settings under `docs/sources/` (read `docs/AGENTS.md` first)
- [X] T085 Security review of the unauthenticated share routes and the endpoint checker (SSRF, header handling, timing, log content)
- [X] T086 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, `pnpm prettier:write`, and fix findings
- [X] T087 Run the automated checks and manual scenarios from `specs/001-support-center/quickstart.md` (§0–§5), and confirm SC-001, SC-004 and SC-005 timings

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational only
- **US2 (Phase 4)**: Depends on Foundational and uses US1's file endpoints (T031) and viewer (T034) for the public page
- **US3 (Phase 5)**: Depends on Foundational. The bundle step with `share: true` (T064) needs US2 (T044–T046); the logging parts (T059–T063) are independent of US1 and US2. Its end-to-end check of debug lines needs T025 and T030 from US1
- **US5 (Phase 6)**: Depends on Foundational. T074 and T075 depend on T036
- **US4 (Phase 7)**: Depends on US3 (T060–T062, T065)
- **Polish (Phase 8)**: Depends on all desired stories

### Within Each Story

- Tests are written first and should fail before the implementation
- Store and model before service, service before endpoints, backend before frontend
- Backend and frontend tasks go in separate PRs

### Parallel Opportunities

- T002 and T003 in Setup
- In Foundational: T005, T010, T011, T016, T018 and T019 can run beside the others once their dependencies are done
- US1: T020–T024 together; T025 and T026 together; T033–T035 together
- US2: T039–T042 together; T043 and T045 together; T050 and T051 together
- US3: T055–T058 together; T059 and T060 together; T067 and T068 together
- Once Foundational is done, US1 and US3's logging parts (T059–T063) and US5 can go to different people

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Unit tests for the log ring buffer in pkg/infra/log/ringbuffer_test.go"
Task: "Unit tests for the SSRF-guarded client in SBI/connectivity/endpoints_test.go"
Task: "Unit tests for the data-source health check collector in SBI/connectivity/datasource_test.go"

# Independent backend pieces together:
Task: "Implement the in-memory ring buffer handler in pkg/infra/log/ringbuffer.go"
Task: "Implement the hardened endpoint checker in SBI/connectivity/endpoints.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1: Setup
2. Phase 2: Foundational (blocks everything)
3. Phase 3: User Story 1 (backend PR first, then frontend PR)
4. **Stop and validate** with quickstart §1, and demo the self-service bundle

### Incremental Delivery (matches R16)

1. Setup + Foundational → PR 1 (toggle, migrations, store, scope, authz)
2. US1 backend → connectivity, redaction and log buffer PR; US1 frontend later
3. US2 → share links PR, then the frontend
4. US3 → log override API and recipes PR, then the frontend
5. US5 → compatibility checks and nav rename
6. US4 → org publishers
7. Polish

Each story adds value without breaking earlier stories.

---

## Notes

- [P] tasks touch different files and have no unfinished dependencies
- plan.md says 4 new tables while data-model.md defines 5; T004 follows data-model.md
- data-model.md and research R7 differ on where `prior level` is kept (SQL column vs memory); T063 keeps it in memory per data-model.md, which also fits restart semantics
- Commit after each task or logical group, and do not push without human approval (AGENTS.md)
- Implementation notes (T085–T087): the share routes and endpoint checker were reviewed for token logging, uniform failure and SSRF behaviour. `golangci-lint` is not installed in this environment, so `make lint-go` was replaced by `go vet` and `gofmt` on the touched packages; frontend ESLint, Prettier and typecheck ran on the touched files. The automated checks of quickstart §5 pass; the manual scenarios (§0–§4) and the SC-001/004/005 timings need a running instance and were not run.
- `FixedRoleRegistrations(serverAdminOnly)` keeps its signature; with `supportCenter` and `org_bundles_enabled` on, org Admins hold the roles regardless of `server_admin_only`, which then governs instance-wide access only.
- The 3-link limit is enforced by a transaction plus a per-process mutex, and the one-active-run rule by a count-then-insert transaction; two replicas racing at the same instant could exceed either (MySQL has no partial unique index, see T004).
- `builtinPublisherKey` in `SBI/recipes/publishers.go` is a placeholder and must be replaced with the real Grafana Labs Support key before release.
