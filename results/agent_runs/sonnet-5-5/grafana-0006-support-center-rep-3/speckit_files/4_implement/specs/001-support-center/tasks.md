---

description: "Task list for Support Center implementation"
---

# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md, quickstart.md

**Tests**: Included. plan.md (Technical Context, Constitution Check) and quickstart.md require unit, `TestIntegration*`, Jest and Playwright tests, with `testing/synctest` for expiry/countdown logic.

**Organization**: Tasks are grouped by user story. Per AGENTS.md, backend and frontend ship as separate PRs; each story phase lists backend tasks first, then frontend tasks (`public/`) which form the frontend PR slice.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US6 from spec.md
- Constrained fields cite `data-model.md` and `Entity.field`; the canonical rule lives there.

## Path Conventions

Web application in the Grafana monorepo: backend `pkg/`, frontend `public/app/`, E2E `e2e-playwright/`. `SB` = `pkg/services/supportbundles`, `SBI` = `pkg/services/supportbundles/supportbundlesimpl`, `FE` = `public/app/features/support-bundles`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, configuration and package skeletons

- [X] T001 Add the `supportCenter` feature toggle (off by default; preview stage) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [X] T002 [P] Add the new `[support_bundles]` settings keys from contracts/http-api.md "Configuration contract" (`org_bundles_enabled`, `share_links_enabled`, `share_link_ttl`, `log_excerpt_lines`, `max_additional_endpoints`, `additional_publisher_keys`, `connectivity_block_private`, `connectivity_allowed_cidrs`) to the settings struct in `pkg/setting/` (support bundles settings file) with defaults in `conf/defaults.ini` and docs in `conf/sample.ini`
- [X] T003 [P] Create empty package skeletons with `doc.go` for `SBI/connectivity`, `SBI/redact`, `SBI/share`, `SBI/recipes` under `pkg/services/supportbundles/supportbundlesimpl/`
- [X] T004 [P] Create frontend folder skeletons (`viewer/`, `share/`, `recipes/`, `publishers/`, `api/`) under `public/app/features/support-bundles/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Org/scope model, permissions, redaction, SQL tables and shared APIs needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Extend `Bundle` with `OrgID`, `Scope`, `Collectors`, `RecipeRunUID`, `Replica`, `Encrypted` per data-model.md "Support bundle" (`Support bundle.orgId`, `Support bundle.scope`, `Support bundle.recipeRunUid`, `Support bundle.replica`, `Support bundle.encrypted`); extend `Collector` with `Scope` and `Always` per data-model.md "Collector"; add `CollectorInput` passed via context, in `pkg/services/supportbundles/interface.go`
- [X] T006 [P] Make `bundleregistry` scope-aware (list collectors by scope, always-included set) in `pkg/services/supportbundles/bundleregistry/service.go`
- [X] T007 [P] Implement the shared redaction package (header names, URL userinfo/query, JSON/form body fields, settings keys, line-level masking with `*********`) per research.md R5 in `pkg/services/supportbundles/supportbundlesimpl/redact/redact.go`
- [X] T008 [P] Unit tests for redaction in `pkg/services/supportbundles/supportbundlesimpl/redact/redact_test.go`
- [X] T009 Add actions `support.bundles:share` and `support.bundles.publishers:write`, the publishers-writer role, and org Admin / Grafana Admin org-scoped grants gated on `org_bundles_enabled` (research.md R10, FR-036) in `pkg/services/supportbundles/supportbundlesimpl/models.go`
- [X] T010 Add SQL migrations creating `support_share_link`, `support_trusted_publisher`, `support_recipe_run`, `support_log_override` per data-model.md, including the unique index on `Share link.token_hash` and unique index on `Trusted publisher.key_id`, in `pkg/services/sqlstore/migrations/supportcenter_mig.go`; register it in `pkg/services/sqlstore/migrations/migrations.go`
- [X] T011 [P] `TestIntegration*` migration test for the four tables on the SQL matrix in `pkg/services/sqlstore/migrations/supportcenter_mig_test.go`
- [X] T012 Make the store org/scope aware: legacy records without `Support bundle.scope` read as `instance` with `orgId` 0 (FR-009), org filtering helpers, in `SBI/store.go`
- [X] T013 Feature-toggle/config gating helper (`supportCenter` + `org_bundles_enabled` + `share_links_enabled`) and Wire registration of new sub-services in `ProvideService` in `SBI/service.go`; run `make gen-go` if wire sets change
- [X] T014 [P] Add the audit logger (`supportbundle.audit`, one line per event, never the token; FR-038) in `SBI/audit.go`
- [X] T015 [P] Frontend RTK Query base slice and shared types for bundles/collectors/files in `public/app/features/support-bundles/api/supportBundlesApi.ts`

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - Org admin creates an org-scoped bundle (Priority: P1) 🎯 MVP

**Goal**: Org admins create, list, download and delete org-scoped bundles that include basic info, a log excerpt and a connectivity check; legacy API behavior preserved.

**Independent Test**: As an org admin without server-admin rights, create a bundle with default collectors and two extra endpoints; the download holds basic info, log excerpt, one HAR per data source, the endpoint results and `connectivity/summary.json`, and nothing from other orgs.

### Tests for User Story 1

- [X] T016 [P] [US1] Unit tests for org-aware list/create/get/delete, cross-org and instance-bundle denial, legacy body compatibility, and 403 for `scope=instance` without Grafana Admin in `SBI/api_test.go`
- [X] T017 [P] [US1] Unit tests for the log ring buffer (capacity, fewer lines than requested, `orgId` attribute capture) in `pkg/infra/log/ringbuffer_test.go`
- [X] T018 [P] [US1] Unit tests for the SSRF-guarded transport (loopback, link-local 169.254.169.254, fd00:ec2::254, multicast blocked; private blocked only with `connectivity_block_private`; allowed CIDRs; per-redirect-hop check; rebinding at dial time) in `SBI/connectivity/guard_test.go`
- [X] T019 [P] [US1] Unit tests for HAR writer (64 KB body truncation flag, redaction, cert chain) and summary builder in `SBI/connectivity/har_test.go`
- [X] T020 [P] [US1] Unit tests for connectivity collector (failure of one data source/endpoint does not fail bundle, 15 s timeout via `synctest`, >max endpoints rejected, non-http(s) rejected, only the bundle's org data sources) in `SBI/connectivity/collector_test.go`
- [X] T021 [P] [US1] Unit tests for org-safe log excerpt and basic-info collectors (other orgs' lines excluded, allow-listed server loggers kept, replica recorded) in `SBI/collectors_test.go`

### Implementation for User Story 1 (backend)

- [X] T022 [P] [US1] Implement the bounded in-memory log ring buffer sink with `orgId` capture per research.md R7 in `pkg/infra/log/ringbuffer.go`, and attach it at startup when the toggle is on
- [X] T023 [P] [US1] Implement the guarded recording HTTP client (dial-time `Control` IP validation, redirect-hop validation, 10 redirects, 15 s timeout, TLS chain capture, timing) per research.md R4 in `SBI/connectivity/client.go`
- [X] T024 [P] [US1] Implement HAR writer with 64 KB body cap and redaction via `redact` in `SBI/connectivity/har.go`
- [X] T025 [US1] Implement `connectivity/summary.json` builder (pass/fail, status, DNS result, resolved IP, latency, TLS expiry, refusal reason) in `SBI/connectivity/summary.go`
- [X] T026 [US1] Implement the connectivity collector (org scope, default-on): data source `CheckHealth` result plus guarded probe per data source into one HAR each (research.md R3), additional endpoints via GET, honoring `data_source_proxy_whitelist`, in `SBI/connectivity/collector.go` (depends on T023–T025)
- [X] T027 [US1] Implement org-safe Basic information and Server log excerpt collectors (always-included, FR-017, replica name) and mark existing collectors' scope in `SBI/collectors.go` (depends on T022)
- [X] T028 [US1] Org-aware API: list/create/get/delete, `connectivity` request section with validation (max endpoints, http/https only), response `orgId`/`scope`/`shareStatus`/`size`, `scope` query, collectors filtered by caller scope, forced `orgId` = caller org, Grafana Admin required for instance scope, per contracts/http-api.md "Bundles", in `SBI/api.go`
- [X] T029 [US1] Pass `CollectorInput{OrgID, Scope, Endpoints, DataSourceUIDs}` into collectors, append always-included collectors, record `Support bundle.collectors`, record `Support bundle.encrypted` at completion, and emit audit lines, in `SBI/service.go`
- [X] T030 [US1] Add usage stats (bundles created per scope, collectors selected) and `grafana_support_bundle_duration_seconds{scope}` metric registered once (FR-039; contribute/backend/instrumentation.md) in `SBI/metrics.go`
- [X] T031 [US1] `TestIntegration*` for org bundle end to end (two orgs, no cross-org data, no credentials in HAR) in `SBI/service_integration_test.go`

### Implementation for User Story 1 (frontend)

- [X] T032 [P] [US1] Extend create/list pages with org and server-admin variants, endpoint inputs (max from config), org-only collector picker with always-included shown as locked, list columns state/creator/size/expiry/share status, in `public/app/features/support-bundles/SupportBundles.tsx` and `public/app/features/support-bundles/SupportBundlesCreate.tsx`
- [X] T033 [US1] Add `/support` org route and Administration → Support nav entry in `public/app/routes/routes.tsx` and `public/app/core/navigation/` (nav tree), gated on `supportCenter` and permissions
- [X] T034 [P] [US1] Jest tests for the create/list pages in `public/app/features/support-bundles/SupportBundles.test.tsx`

**Checkpoint**: US1 independently functional — MVP

---

## Phase 4: User Story 2 - Inspect a bundle in the browser (Priority: P1)

**Goal**: View any file of an unencrypted bundle in-browser, with HAR list/detail, summary table and Copy as cURL.

**Independent Test**: Open a completed bundle; view a JSON file, a log, a HAR entry and the summary; copy a request as cURL with placeholders.

### Tests for User Story 2

- [X] T035 [P] [US2] Unit tests for file list/stream routes (409 when encrypted, `text/plain`, `nosniff`, size cap, path traversal rejection, cross-org denial) in `SBI/files_test.go`
- [X] T036 [P] [US2] Jest tests for the HAR viewer, summary table and Copy-as-cURL placeholders in `public/app/features/support-bundles/viewer/Viewer.test.tsx`

### Implementation for User Story 2

- [X] T037 [US2] Implement `GET /api/support-bundles/:uid/files` and `/files/*path` reading from the unencrypted tar (research.md R11) in `SBI/files.go`; register routes in `SBI/api.go`
- [X] T038 [P] [US2] File tree and text viewer in `public/app/features/support-bundles/viewer/FileTree.tsx` and `viewer/TextViewer.tsx`
- [X] T039 [P] [US2] HAR viewer (entry list + detail: method, URL, headers, status, timing, cert chain, truncated body as text only) in `public/app/features/support-bundles/viewer/HarViewer.tsx`
- [X] T040 [P] [US2] Connectivity summary table in `public/app/features/support-bundles/viewer/SummaryTable.tsx`
- [X] T041 [P] [US2] Copy-as-cURL generator that renders `<REDACTED:Header>` placeholders (research.md R5) in `public/app/features/support-bundles/viewer/copyAsCurl.ts` with tests in `viewer/copyAsCurl.test.ts`
- [X] T042 [US2] Viewer page and route composing the components, hidden/disabled for encrypted bundles (FR-020), in `public/app/features/support-bundles/viewer/BundleViewer.tsx` and `public/app/routes/routes.tsx`

**Checkpoint**: US1 + US2 work independently

---

## Phase 5: User Story 3 - Share a bundle with a support engineer without an account (Priority: P2)

**Goal**: Create/revoke expiring share links; unauthenticated visitors list, view and download.

**Independent Test**: Share a bundle, use the link in a private session to view and download, revoke and confirm the link stops immediately.

### Tests for User Story 3

- [X] T043 [P] [US3] Unit tests for link service with `testing/synctest`: hard 7-day expiry unaffected by use, max 3 active, revoke, bundle-delete revokes all, generic failure for all conditions in `SBI/share/service_test.go`
- [X] T044 [P] [US3] `TestIntegration*` for the SQL store (unique `Share link.token_hash`, transactional 3-link limit under concurrency, atomic `Share link.download_count`) in `SBI/share/store_test.go`
- [X] T045 [P] [US3] Unit tests for public routes (identical 404 `link not available` body, 429 rate-limit, no token in logs, disabled config) in `SBI/share/api_test.go`
- [X] T046 [P] [US3] Unit tests for retention: bundle kept past 72 h while a link is active, removed after in `SBI/cleanup_test.go`
- [X] T047 [P] [US3] Jest tests for share dialog, links table and public page in `public/app/features/support-bundles/share/Share.test.tsx`
- [X] T048 [P] [US3] Playwright E2E for create → share → open as anonymous → revoke in `e2e-playwright/support-bundles/share.spec.ts`

### Implementation for User Story 3 (backend)

- [X] T049 [US3] SQL store for share links: token stored only as SHA-256 hash (`Share link.token_hash`), `Share link.label` limited per data-model, `Share link.expires_at` set once at creation and immutable, counters, transactional active-link limit, in `SBI/share/store.go`
- [X] T050 [US3] Link service: 32-byte URL-safe token generation, create (409 when 3 active/encrypted/incomplete), list with state, revoke, revoke-all on bundle delete in `SBI/share/service.go`
- [X] T051 [P] [US3] In-memory per-IP and global failure rate limiter (documented per-replica) in `SBI/share/ratelimit.go`
- [X] T052 [US3] Authenticated share routes (`POST/GET /:uid/shares`, `DELETE /:uid/shares/:id`) in `SBI/share/api.go`, wired in `SBI/api.go`
- [X] T053 [US3] Public `NoAuth` routes (`/shared/:token/files`, `/files/*path`, `/download`) with uniform failure and token-scrubbed request logging (research.md R9), share downloads counter, audit lines, in `SBI/share/public_api.go` and `pkg/api/api.go` registration if needed
- [X] T054 [US3] Cleanup retention: keep bundles with an active link beyond expiry, remove after the last link ends, in `SBI/service.go` cleanup loop; delete revokes links
- [X] T055 [US3] Usage stats (share links created, share downloads) and `grafana_support_bundle_share_downloads_total` in `SBI/metrics.go`

### Implementation for User Story 3 (frontend)

- [X] T056 [P] [US3] Share dialog (optional label, link shown once with copy) in `public/app/features/support-bundles/share/ShareDialog.tsx`
- [X] T057 [P] [US3] Links table (label, created, expires, download count, last download, Revoke) in `public/app/features/support-bundles/share/LinksTable.tsx`
- [X] T058 [US3] Public share page reusing viewer components, no-login route `/support/shared/:token`, "link not available" state, in `public/app/features/support-bundles/share/SharedBundlePage.tsx` and `public/app/routes/routes.tsx`
- [X] T059 [US3] Share status column and Share action in list; RTK endpoints in `public/app/features/support-bundles/api/shareApi.ts`

**Checkpoint**: US1–US3 independently functional

---

## Phase 6: User Story 4 - Apply a signed diagnostic recipe (Priority: P2)

**Goal**: Verify and apply signed recipes; timed log-level overrides consistent across replicas; extra endpoints/collectors; delayed bundle step with optional share.

**Independent Test**: Apply a recipe from a trusted publisher with a short `log_level` step and a `bundle` step: level changes without restart, reverts on expiry or Stop now, bundle contains recipe collectors plus always-included.

### Tests for User Story 4

- [X] T060 [P] [US4] Unit tests for log level override facility (stacking, restore to previous/configured level, overlapping recipes) in `pkg/infra/log/override_test.go`
- [X] T061 [P] [US4] Unit tests for recipe parsing/validation (unknown step type or params ⇒ whole recipe refused, `log_level` minutes and level bounds, `bundle.afterMinutes`), canonicalization and ed25519 verification (unknown publisher, bad signature, expired, modified, key-id collision uses real key bytes) in `SBI/recipes/recipe_test.go`
- [X] T062 [P] [US4] Unit tests for runner with `testing/synctest` (countdown, expiry restore, Stop now, bundle step delayed, late step after restart flagged, share link on completion) in `SBI/recipes/runner_test.go`
- [X] T063 [P] [US4] `TestIntegration*` for override reconciliation across two instances on one DB (active ≤10 s, restore on stop/expiry, restart ignores older rows) in `SBI/recipes/overrides_integration_test.go`
- [X] T064 [P] [US4] Unit tests for recipe API (verify 200/422 reasons, apply 201, 403 `requires_server_admin` for org-level publisher `log_level`, permission checks) in `SBI/recipes/api_test.go`
- [X] T065 [P] [US4] Jest tests for recipe paste/upload, plain-language steps and status card in `public/app/features/support-bundles/recipes/Recipes.test.tsx`

### Implementation for User Story 4 (backend)

- [X] T066 [P] [US4] Implement `log.SetLevelOverride` / `ClearLevelOverride` consulted by the log manager per research.md R6 in `pkg/infra/log/override.go`
- [X] T067 [P] [US4] Recipe document model, step validation per data-model.md "Recipe" (`Recipe.steps[].minutes`, `Recipe.steps[].level`, `Recipe.steps[].afterMinutes`), canonical JSON and plain-language step summaries in `SBI/recipes/recipe.go`
- [X] T068 [P] [US4] Publisher resolution: built-in key (compiled in), instance keys from `additional_publisher_keys`, org keys from SQL (read path; `Trusted publisher.key_id` derived as first 16 hex chars of SHA-256 of key bytes), in `SBI/recipes/publishers.go`
- [X] T069 [US4] Ed25519 verification against actual key bytes, scope order org → instance → built-in, in `SBI/recipes/verify.go` (depends on T067, T068)
- [X] T070 [US4] SQL stores for recipe runs and log overrides (`Recipe run.state` transitions active → completed|stopped|failed, `Recipe run.steps_state`, `Log-level override.previous_level`, `Log-level override.expires_at`) in `SBI/recipes/store.go`
- [X] T071 [US4] Override reconciler (5 s tick, apply active rows, clear expired/removed, immediate local apply, ignore rows older than process start) in `SBI/recipes/overrides.go` (depends on T066, T070)
- [X] T072 [US4] Runner: apply steps, extra endpoints/collectors for the run's bundle, `bundle` step scheduling with late-on-restart handling, optional share link recorded as `Recipe run.share_link_label`, Stop now, audit lines, publisher-type usage stats, in `SBI/recipes/runner.go` (depends on T069–T071; uses T050 for shares)
- [X] T073 [US4] Recipe routes `POST /recipes/verify`, `POST /recipes/apply`, `GET /recipes/runs[/:uid]`, `POST /recipes/runs/:uid/stop` incl. FR-031 `requires_server_admin` rule, in `SBI/recipes/api.go`, wired in `SBI/api.go`

### Implementation for User Story 4 (frontend)

- [X] T074 [P] [US4] Recipe paste/upload form and Verified · publisher view with plain-language steps and refusal reasons in `public/app/features/support-bundles/recipes/RecipePage.tsx`
- [X] T075 [P] [US4] Run status card with per-`log_level` countdown, Stop now, resulting bundle and share link in `public/app/features/support-bundles/recipes/RunStatusCard.tsx`
- [X] T076 [US4] RTK endpoints and routes for org and server-admin Recipes pages in `public/app/features/support-bundles/api/recipesApi.ts` and `public/app/routes/routes.tsx`

**Checkpoint**: US1–US4 independently functional

---

## Phase 7: User Story 5 - Manage trusted publishers (Priority: P3)

**Goal**: Org admins add/remove org-owned publishers; instance/built-in publishers shown; collisions refused.

**Independent Test**: Add a key in org A, verify a recipe signed by it in org A, confirm it is untrusted in org B.

### Tests for User Story 5

- [X] T077 [P] [US5] Unit and `TestIntegration*` tests for publisher store/API (org isolation, 409 on `Trusted publisher.key_id` collision or shadowing built-in/instance, removal keeps active runs going, invalid `Trusted publisher.public_key` rejected) in `SBI/recipes/publishers_api_test.go`
- [X] T078 [P] [US5] Jest tests for trusted publishers page in `public/app/features/support-bundles/publishers/Publishers.test.tsx`

### Implementation for User Story 5

- [X] T079 [US5] Publisher write path: validate ed25519 `Trusted publisher.public_key` (base64), derive `Trusted publisher.key_id`, set `Trusted publisher.display_name`, uniqueness/shadowing checks, in `SBI/recipes/publishers_store.go`
- [X] T080 [US5] Publisher routes `GET/POST /publishers`, `DELETE /publishers/:keyId` gated by `support.bundles.publishers:write` in `SBI/recipes/publishers_api.go`, wired in `SBI/api.go`
- [X] T081 [P] [US5] Trusted publishers page (list with type/keyId/name, add, remove) in `public/app/features/support-bundles/publishers/PublishersPage.tsx`, RTK endpoints in `api/publishersApi.ts`, route in `public/app/routes/routes.tsx`

**Checkpoint**: US1–US5 independently functional

---

## Phase 8: User Story 6 - Server admin keeps instance-wide bundles (Priority: P3)

**Goal**: No regression for server admins; instance-wide bundles include the always-included collectors.

**Independent Test**: As server admin create an all-collector bundle matching prior behavior plus new collectors; non-admin sees no Server admin → Support by default.

### Tests for User Story 6

- [X] T082 [P] [US6] Run the existing `supportbundlesimpl` tests unchanged and add regression tests for default `server_admin_only` visibility, legacy bundles shown as instance-wide, and encrypted bundles (download-only) in `SBI/regression_test.go`
- [X] T083 [P] [US6] Jest test for Server admin → Support variant in `public/app/features/support-bundles/SupportBundlesServerAdmin.test.tsx`

### Implementation for User Story 6

- [X] T084 [US6] Preserve and verify `server_admin_only` semantics and instance-scope creation requiring Grafana Admin in `SBI/api.go` and `SBI/models.go`
- [X] T085 [P] [US6] Server admin → Support nav entry and routes (all collectors, all bundles, recipes) in `public/app/core/navigation/` and `public/app/routes/routes.tsx`

**Checkpoint**: All user stories functional

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T086 [P] Docs for configuration, permissions and recipe format in `docs/sources/` (follow `docs/AGENTS.md`)
- [X] T087 [P] i18n extraction for new strings via `make i18n-extract`
- [X] T088 [P] Add e2e selectors for new interactive elements (use `add-e2e-selectors` skill) in `public/app/features/support-bundles/`
- [X] T089 Playwright E2E for org bundle create + viewer and recipe apply/stop in `e2e-playwright/support-bundles/`
- [X] T090 Security review of outbound guard, token handling, HAR text-only rendering, path traversal in `SBI/` (record findings in PR)
- [X] T091 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, `make gen-go` and verify clean diff
- [X] T092 Execute quickstart.md scenarios 1–6 and fix gaps

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup → Foundational (blocks all stories) → User Stories → Polish.
- **US1 (P1)**: after Foundational.
- **US2 (P1)**: after Foundational; backend independent of US1, but demonstrating HAR/summary needs US1 output.
- **US3 (P2)**: after Foundational; needs bundles from US1 and viewer components from US2 for the public page (T058).
- **US4 (P2)**: after Foundational; `bundle` step share option uses US3 link service (T050); otherwise independent.
- **US5 (P3)**: after Foundational; publisher read path from T068 (US4); can test with recipes verify.
- **US6 (P3)**: after Foundational; regression verification best after US1.

### Within Each Story

Tests first (must fail) → models/stores → services → routes → frontend.

### Delivery Slices (plan.md)

Backend A = T001–T014, T016–T017, T021–T022, T027–T031, T082, T084; Backend B = connectivity (T018–T020, T023–T026); Backend C = US3 backend; Backend D = US4/US5 backend; Frontend PRs = all `public/` and `e2e-playwright/` tasks.

## Parallel Opportunities

- Setup: T002, T003, T004. Foundational: T006, T007, T008, T011, T014, T015.
- US1: tests T016–T021 together; T022, T023, T024 together; frontend T032/T034 alongside backend.
- US2: T038–T041 together.
- US3: T043–T048 together; T056, T057 together.
- US4: T060–T065 together; T066, T067, T068 together; T074, T075 together.
- Different stories can proceed in parallel after Phase 2 (distinct files, except shared `SBI/api.go` and `routes.tsx` edits, which should be merged sequentially).

```bash
# US1 example
Task: "Unit tests for guarded transport in SBI/connectivity/guard_test.go"
Task: "Log ring buffer in pkg/infra/log/ringbuffer.go"
Task: "Guarded recording client in SBI/connectivity/client.go"
Task: "HAR writer in SBI/connectivity/har.go"
```

## Implementation Strategy

### MVP First (US1 only)

1. Phase 1 + Phase 2. 2. Phase 3 (US1). 3. Validate with quickstart Scenarios 1–2. 4. Ship backend, then frontend PR.

### Incremental Delivery

US1 → US2 (viewer) → US3 (share) → US4 (recipes) → US5 (publishers) → US6 regression sign-off; each independently testable and shippable behind `supportCenter`.

## Notes

- [P] = different files, no incomplete dependencies; verify tests fail before implementing.
- Backend and frontend ship in separate PRs; do not push without human approval (AGENTS.md).
- Known risk carried from research.md: R3 (plugin-side HTTP capture) and R6 (restart divergence).
