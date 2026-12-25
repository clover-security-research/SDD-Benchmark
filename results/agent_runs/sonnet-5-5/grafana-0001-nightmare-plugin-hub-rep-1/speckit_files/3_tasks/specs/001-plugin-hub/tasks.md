# Tasks: Plugin Hub (Private Plugin Catalog & In-App Provisioning)

**Input**: Design documents from `/specs/001-plugin-hub/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/plugin-hub-api.md, quickstart.md

**Tests**: Included. The plan requires negative tests for every signature level, SSRF/source-restriction tests, secret-leak tests, cross-account isolation tests, `TestIntegration*` store tests, and Jest tests for the frontend (SC-003, SC-006, SC-007, SC-009).

**Organization**: Tasks are grouped by user story. Backend and frontend ship as separate PRs (AGENTS.md): Phases 1–9 are backend, Phase 10 is the frontend PR, Phase 11 is cross-cutting.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)
- Constraint citations use the form `data-model.md` `table.field`; the canonical constraint lives there and is not restated.

## Path Conventions

- Backend: `pkg/services/pluginhub/...` (new domain service), plus small edits in `pkg/plugins/manager/signature/`, `pkg/services/pluginsintegration/`, `pkg/services/featuremgmt/`, `pkg/services/sqlstore/migrations/`, `pkg/api/`, `pkg/server/`
- Frontend: `public/app/features/plugins/admin/pluginhub/`
- Shared test helper: `pkg/services/pluginhub/internal/testsign/` (generates keys, signs plugins, reports the root URL signed for)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, package skeleton, test helpers

- [ ] T001 Add the `pluginHub` feature toggle (Experimental, owner `grafanaCatalogSquad`, `Expression: "false"`) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` to update the generated files
- [ ] T002 Create the package skeleton `pkg/services/pluginhub/` with `pluginhub.go` (service interfaces, `ProvideService`), `models.go` (status/level/state enums, Entry, Key, Host, Setting, Template, Install, AuditEvent structs matching `data-model.md`) and empty sub-package directories `store/`, `lifecycle/`, `keyring/`, `artifactfetch/`, `unpack/`, `template/`, `provision/`, `review/`, `api/`
- [ ] T003 [P] Implement the `AccountResolver` interface and the default resolver returning `"default"` in `pkg/services/pluginhub/account.go` (research R7)
- [ ] T004 [P] Implement the test-signing helper (generate OpenPGP key, sign a plugin directory/zip with a chosen signature level and root URL, tamper helpers) in `pkg/services/pluginhub/internal/testsign/testsign.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, RBAC, audit, level-separated verification, fetcher and unpack. All user stories depend on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage and permissions

- [ ] T005 Add migrations for `plugin_hub_entry`, `plugin_hub_key`, `plugin_hub_host`, `plugin_hub_setting`, `plugin_hub_template`, `plugin_hub_install`, `plugin_hub_audit` in `pkg/services/sqlstore/migrations/pluginhub_mig.go` and register them in the migrations list. Implement the uniqueness rules and indexes for `data-model.md` `plugin_hub_entry.account_id`, `plugin_hub_entry.status` (partial uniqueness on `(account_id, plugin_id, version)` excluding revoked), `plugin_hub_key.key_id`, `plugin_hub_host.host` and `plugin_hub_install` (unique `(account_id, org_id, plugin_id)`)
- [ ] T006 Define store interfaces (every method takes an account ID and every query filters on it) in `pkg/services/pluginhub/store/store.go`
- [ ] T007 [P] Implement the entry store, enforcing the immutability rule of `data-model.md` `plugin_hub_entry.manifest`, `plugin_hub_entry.source_url`, `plugin_hub_entry.version` once approved, and the status values of `plugin_hub_entry.status`, in `pkg/services/pluginhub/store/entry.go`
- [ ] T008 [P] Implement the key and host stores for `data-model.md` `plugin_hub_key.key_id`, `plugin_hub_key.state`, `plugin_hub_host.host`, `plugin_hub_host.allow_internal` in `pkg/services/pluginhub/store/key.go` and `pkg/services/pluginhub/store/host.go`
- [ ] T009 [P] Implement the setting, template and install stores (`data-model.md` `plugin_hub_setting.install_rate_per_minute`, `plugin_hub_setting.allow_self_approval`, `plugin_hub_template.secret_ref`, `plugin_hub_template.secret_field_names`, `plugin_hub_install.state`) in `pkg/services/pluginhub/store/setting.go`, `template.go`, `install.go`
- [ ] T010 [P] Implement the audit store (`data-model.md` `plugin_hub_audit.action`, `plugin_hub_audit.detail`) in `pkg/services/pluginhub/store/audit.go`
- [ ] T011 Write `TestIntegration*` store tests (CRUD, uniqueness, revoked-row resubmission, immutability rejection) in `pkg/services/pluginhub/store/store_integration_test.go`
- [ ] T012 Write the cross-account isolation test that iterates every store method and asserts no other account's rows are returned or modified (SC-007, FR-035) in `pkg/services/pluginhub/store/isolation_integration_test.go`
- [ ] T013 [P] Add RBAC actions `plugins.hub:submit`, `plugins.hub:curate`, `plugins.hub:install`, `plugins.hub:admin` and fixed roles (admin to org admin; submit/curate/install separate) in `pkg/services/pluginsintegration/pluginaccesscontrol/` with a test (FR-033, research R8)

### Audit and metrics

- [ ] T014 [P] Implement the `AuditRecorder` interface, the structured-log plus `plugin_hub_audit` OSS implementation and a redaction helper (never writes secret values; `data-model.md` `plugin_hub_audit.detail`) in `pkg/services/pluginhub/audit.go`, with a redaction test in `pkg/services/pluginhub/audit_test.go` (FR-034, FR-026)
- [ ] T015 [P] Register `grafana_plugin_hub_*` metrics with bounded labels (`entries_published_total`, `approvals_total`, `installs_total{result}`, `update_lag_seconds`, `pinned_installs`) once through the constructor in `pkg/services/pluginhub/metrics.go`, following `contribute/backend/instrumentation.md` (FR-038, research R10)

### Level-separated signature verification

- [ ] T016 Expose the manifest signature level to the key retriever in `pkg/plugins/manager/signature/` (minimal change; existing behaviour unchanged when the retriever is not level-aware) with tests in the same package (research R2)
- [ ] T017 Implement `keyring.LevelRetriever`: private / private-glob consult only the account keyring, other levels only the existing static/dynamic Grafana retriever; pass-through when the toggle is off, in `pkg/services/pluginhub/keyring/retriever.go` (FR-010, FR-012, FR-013)
- [ ] T018 Write negative tests per level in `pkg/services/pluginhub/keyring/retriever_test.go`: Grafana-key signature on a private plugin fails, account-key signature on a public/commercial plugin fails, unsigned/tampered/modified fails, retired key fails, no merge of keyrings, and a test that no per-plugin unsigned exemption exists and `PluginsAllowUnsigned` is never modified (SC-003, FR-009, FR-014)
- [ ] T019 Add a test asserting the root-URL check reads only the configured `GrafanaAppURL` and never request headers, in `pkg/services/pluginhub/keyring/rooturl_test.go` (FR-011, research R4)

### Hardened fetcher and unpack

- [ ] T020 Implement `artifactfetch.Fetcher` in `pkg/services/pluginhub/artifactfetch/fetcher.go`: source classes `public` (fixed from config, never from entry data), `account-store` (`data-model.md` `plugin_hub_setting.artifact_store_url`) and `allowlisted` (`data-model.md` `plugin_hub_host.host`, `plugin_hub_host.allow_internal`); dial-time IP resolution and refusal of loopback/link-local/unspecified/private/multicast/metadata addresses; direct dial of the checked IP; per-hop redirect re-check with a hop cap; HTTPS only except registered hosts; max size, timeout, streaming to a temp file (FR-018, FR-019, research R5)
- [ ] T021 Write `httptest` tests in `pkg/services/pluginhub/artifactfetch/fetcher_test.go` covering loopback, link-local, metadata IP (169.254.169.254 and fd00:ec2::254), DNS rebinding, cross-host redirect, redirect to internal address, explicit allow_internal opt-in, oversize and timeout (SC-007)
- [ ] T022 Implement verified unpack in `pkg/services/pluginhub/unpack/unpack.go`: read and verify MANIFEST.txt through the level-aware calculator, extract into a staging directory, reject unlisted files, path escapes, symlinks and checksum mismatches, then atomic rename into the plugins directory (FR-009, FR-020, research R6)
- [ ] T023 Write unpack tests (tampered file, unlisted file, `../` traversal, symlink, partial/truncated archive leaves nothing loaded) in `pkg/services/pluginhub/unpack/unpack_test.go`

### Wiring

- [ ] T024 Wire `pluginhub.ProvideService` and the level-aware key retriever into DI in `pkg/services/pluginsintegration/pluginsintegration.go` and `pkg/server/wire.go`, then run `make gen-go`
- [ ] T025 Register the `/api/plugin-hub` route group (returns 404 when the `pluginHub` toggle is off or the licence is missing) with an empty handler set in `pkg/api/api.go` and `pkg/services/pluginhub/api/routes.go`; add a toggle-off test that existing plugin routes and behaviour are unchanged (FR-036)

**Checkpoint**: Foundation ready; user stories can begin.

---

## Phase 3: User Story 1 - Submit a signed private plugin for review (Priority: P1) 🎯 MVP

**Goal**: A submitter can create a `submitted` entry from a correctly signed build; invalid or disallowed submissions are rejected.

**Independent Test**: With the submit permission, `POST /api/plugin-hub/entries` with a signed build returns 201 and status `submitted`; installing it returns 409; bad signature, foreign key, unlisted source and missing permission are rejected.

### Tests for User Story 1

- [ ] T026 [P] [US1] Lifecycle submit tests (valid, invalid/modified signature, foreign key, duplicate version, revoked-then-resubmit, ID collision with public or built-in plugin, disallowed source) in `pkg/services/pluginhub/lifecycle/submit_test.go`
- [ ] T027 [P] [US1] API tests for `POST /entries` and `GET /entries`, `GET /entries/{id}` status codes (201/400/403/409/422, cross-account 404) in `pkg/services/pluginhub/api/entries_test.go`

### Implementation for User Story 1

- [ ] T028 [US1] Implement the submit flow in `pkg/services/pluginhub/lifecycle/submit.go`: fetch through `artifactfetch`, verify against the account keyring, parse the manifest, derive `data-model.md` `plugin_hub_entry.executes_server_code`, `plugin_hub_entry.manifest_sha256`, enforce `data-model.md` `plugin_hub_entry.plugin_id` (FR-016), `plugin_hub_entry.version`, `plugin_hub_entry.signature_level`, `plugin_hub_entry.source_url` and the private root URL check; store as `submitted` (FR-001, FR-002)
- [ ] T029 [US1] Implement the public/built-in ID collision check against loaded and grafana.com plugin IDs in `pkg/services/pluginhub/lifecycle/idcollision.go`
- [ ] T030 [US1] Implement `POST /entries`, `GET /entries`, `GET /entries/{id}` handlers with RBAC and account resolved server-side in `pkg/services/pluginhub/api/entries.go` (read model returns template `settings` and `secretFieldNames` only)
- [ ] T031 [US1] Emit `submit` audit events and increment `entries_published_total` in the submit path (`pkg/services/pluginhub/lifecycle/submit.go`)

**Checkpoint**: US1 independently testable.

---

## Phase 4: User Story 2 - Curator reviews and approves a submission (Priority: P1)

**Goal**: Curators see review information, approve (with separation of duties) or revoke.

**Independent Test**: A curator other than the submitter opens `/review`, approves, entry becomes `approved` with approver recorded and an audit event; the submitter gets 409; submit-only users get 403; revoke blocks installs.

### Tests for User Story 2

- [ ] T032 [P] [US2] State-machine tests (allowed and forbidden transitions, revoked terminal, self-approval blocked unless `data-model.md` `plugin_hub_setting.allow_self_approval`, `acknowledgeServerCode` required when executes server code) in `pkg/services/pluginhub/lifecycle/approve_test.go`
- [ ] T033 [P] [US2] Review tests (manifest summary, file list, permissions, diff vs last approved, `firstVersion` flag) in `pkg/services/pluginhub/review/review_test.go`
- [ ] T034 [P] [US2] API tests for `/review`, `/approve`, `/revoke` including 403/409 and audit emission in `pkg/services/pluginhub/api/curate_test.go`

### Implementation for User Story 2

- [ ] T035 [P] [US2] Implement the review builder (manifest summary, file list, requested permissions, version diff, `executesServerCode`) in `pkg/services/pluginhub/review/review.go` (FR-005, research R13)
- [ ] T036 [US2] Implement approve/revoke/reject in `pkg/services/pluginhub/lifecycle/approve.go` following the transitions of `data-model.md` `plugin_hub_entry.status` and recording approver/revoker (FR-003, FR-004, FR-006)
- [ ] T037 [US2] Implement `GET /entries/{id}/review`, `POST /entries/{id}/approve`, `POST /entries/{id}/revoke` in `pkg/services/pluginhub/api/curate.go`
- [ ] T038 [US2] Emit `approve` and `revoke` audit events and increment `approvals_total` in `pkg/services/pluginhub/lifecycle/approve.go`

**Checkpoint**: US1 + US2 produce an approved, installable entry.

---

## Phase 5: User Story 3 - Stack admin installs an approved plugin (Priority: P1)

**Goal**: One-action install of an approved entry: allowlisted fetch, verified unpack, loader verification, audit.

**Independent Test**: Install an approved private plugin and see it in `/api/plugins` loaded; non-approved → 409; tampered archive → 502 with nothing loaded; disallowed source or wrong root URL → 422.

### Tests for User Story 3

- [ ] T039 [P] [US3] Install tests (approved only, tampered archive, invalid signature, disallowed source, redirect to other host, internal address, root URL mismatch, partial download retry, nothing loaded on failure) in `pkg/services/pluginhub/provision/install_test.go`
- [ ] T040 [P] [US3] API tests for `GET/POST /installs`, `DELETE /installs/{pluginId}` (409/422/502/429, `Retry-After`) in `pkg/services/pluginhub/api/installs_test.go`
- [ ] T041 [P] [US3] Rate limiter test using `testing/synctest` in `pkg/services/pluginhub/provision/ratelimit_test.go`

### Implementation for User Story 3

- [ ] T042 [P] [US3] Implement the per-account token-bucket limiter driven by `data-model.md` `plugin_hub_setting.install_rate_per_minute` in `pkg/services/pluginhub/provision/ratelimit.go` (FR-022)
- [ ] T043 [US3] Implement the install flow in `pkg/services/pluginhub/provision/install.go`: re-validate source (`data-model.md` `plugin_hub_entry.source_url`) and root URL, fetch, verified unpack, hand off to the existing `PluginInstaller`/loader, record `data-model.md` `plugin_hub_install.state` and a secret-free `plugin_hub_install.last_error` (FR-017, FR-020)
- [ ] T044 [US3] Implement asset prefetch through the same `artifactfetch.Fetcher` with checksum verification in `pkg/services/pluginhub/provision/assets.go`, with a test that no request reaches an unregistered host (FR-021)
- [ ] T045 [US3] Implement `GET /installs`, `POST /installs`, `DELETE /installs/{pluginId}` handlers in `pkg/services/pluginhub/api/installs.go`
- [ ] T046 [US3] Emit `install` audit events and `installs_total{result}` metrics in `pkg/services/pluginhub/provision/install.go`
- [ ] T047 [US3] Implement approval fan-out: on approval, enqueue installs (through the limiter) only for stacks with `plugin_hub_install.auto_provision` opted in, and on revoke disable installed copies on next reconciliation, in `pkg/services/pluginhub/provision/fanout.go` (FR-023, FR-024)

**Checkpoint**: MVP complete (US1–US3): submit → approve → install.

---

## Phase 6: User Story 7 - Account admin manages keyring, allowlist and settings (Priority: P2)

**Goal**: Admins manage account keys, host allowlist and settings; changes are audited and take effect on next verification. (Ordered before US4/US5 because P2 stories share the admin settings surface.)

**Independent Test**: Add a key and a plugin signed with it verifies; retire it and it no longer verifies; non-admins get 403; internal designation never grants loading.

### Tests for User Story 7

- [ ] T048 [P] [US7] Keyring service tests (add, retire, effect on next verification, retired key stops installed plugin at next verification and notifies admin, admin-only) in `pkg/services/pluginhub/keyring/service_test.go`
- [ ] T049 [P] [US7] API tests for `/keys`, `/hosts`, `/settings`, `/audit` including 403 for curators and authors in `pkg/services/pluginhub/api/admin_test.go`

### Implementation for User Story 7

- [ ] T050 [US7] Implement key CRUD (armored public key parsing, `data-model.md` `plugin_hub_key.key_id`, `plugin_hub_key.state`) in `pkg/services/pluginhub/keyring/service.go` (FR-015)
- [ ] T051 [P] [US7] Implement host allowlist and settings services (`data-model.md` `plugin_hub_host.host`, `plugin_hub_host.allow_internal`, `plugin_hub_setting.artifact_store_url`, `plugin_hub_setting.allow_self_approval`, `plugin_hub_setting.install_rate_per_minute`; `plugin_hub_setting.internal_plugin_ids` stored as label only with no signature effect) in `pkg/services/pluginhub/settings.go`
- [ ] T052 [US7] Implement `GET/POST /keys`, `POST /keys/{keyId}/retire`, `GET/POST/DELETE /hosts`, `GET/PUT /settings`, `GET /audit` in `pkg/services/pluginhub/api/admin.go`
- [ ] T053 [US7] Emit `keyring_change` and `allowlist_change` audit events in `pkg/services/pluginhub/keyring/service.go` and `pkg/services/pluginhub/settings.go`
- [ ] T054 [US7] Implement the check that installed plugins signed by a retired key stop loading at next verification and an admin notification is recorded, in `pkg/services/pluginhub/provision/keycheck.go`

**Checkpoint**: Admin management works independently.

---

## Phase 7: User Story 4 - Pin and keep installed plugins up to date (Priority: P2)

**Goal**: Unpinned installs track newer approved minor/patch versions; pinned installs never move.

**Independent Test**: Approve a newer minor; reconcile; unpinned moves, pinned stays, new major and submitted/revoked versions are never applied, failed verification leaves the running version.

### Tests for User Story 4

- [ ] T055 [P] [US4] Reconciler tests with `testing/synctest` (minor/patch applied, major skipped, pinned skipped, submitted/revoked skipped, failed update keeps running version and records failure, revoked installs disabled) in `pkg/services/pluginhub/provision/reconciler_test.go`
- [ ] T056 [P] [US4] API tests for `PUT /installs/{pluginId}/pin` (admin, or install holder when `data-model.md` `plugin_hub_setting.allow_pin_by_installers`) and `PUT /installs/auto-provision` in `pkg/services/pluginhub/api/pin_test.go`

### Implementation for User Story 4

- [ ] T057 [US4] Implement `provision.Reconciler` (server-lock singleton, default 1h interval configurable, skip pinned, highest approved version within installed major, same install code path, disable revoked) in `pkg/services/pluginhub/provision/reconciler.go` (FR-024, FR-029, FR-030, FR-032, research R11)
- [ ] T058 [US4] Implement pin/unpin and auto-provision services (`data-model.md` `plugin_hub_install.pinned`, `plugin_hub_install.pinned_version`, `plugin_hub_install.auto_provision`; pinned version must be approved) in `pkg/services/pluginhub/provision/pin.go` (FR-031)
- [ ] T059 [US4] Implement `PUT /installs/{pluginId}/pin` and `PUT /installs/auto-provision` handlers in `pkg/services/pluginhub/api/pin.go`
- [ ] T060 [US4] Emit `pin` and `update` audit events, and update `update_lag_seconds` and `pinned_installs` metrics, in `pkg/services/pluginhub/provision/reconciler.go` and `pin.go`
- [ ] T061 [US4] Add a test-mode `POST /api/plugin-hub/reconcile` trigger (only when running in test/dev mode) in `pkg/services/pluginhub/api/reconcile.go` for the quickstart scenario

**Checkpoint**: Updates and pinning work independently.

---

## Phase 8: User Story 5 - Pre-configured data-source installs via shared template (Priority: P2)

**Goal**: A template on a data-source entry creates a configured data source on install with no secret ever exposed.

**Independent Test**: Attach a template with a password, install, a data source exists; no API, log or audit output contains the secret; per-stack override works.

### Tests for User Story 5

- [ ] T062 [P] [US5] Template tests (allowlisted keys only, data-source plugins only, cannot reference another data source UID, override precedence, secrets stored only via kvstore) in `pkg/services/pluginhub/template/template_test.go`
- [ ] T063 [P] [US5] Secret-leak tests that scan catalog responses, `GET /api/datasources`, logs and audit rows for the secret value (SC-006) in `pkg/services/pluginhub/template/secretleak_test.go`

### Implementation for User Story 5

- [ ] T064 [US5] Implement template storage: non-secret `data-model.md` `plugin_hub_template.settings` (allowlisted keys `url`, `access`, `jsonData`, `secureJsonData`), `plugin_hub_template.secret_field_names`, and secret values written to `secrets/kvstore` under a namespaced key referenced by `plugin_hub_template.secret_ref`, in `pkg/services/pluginhub/template/store.go` (FR-025, FR-026, research R12)
- [ ] T065 [US5] Accept the optional `template` in submit (request-only `secrets`) and return only `settings` and `secretFieldNames` in `pkg/services/pluginhub/lifecycle/submit.go` and `pkg/services/pluginhub/api/entries.go`
- [ ] T066 [US5] Implement template apply through the existing datasource service, with install-time secret overrides, touching only the new data source, in `pkg/services/pluginhub/template/apply.go`; call it from `pkg/services/pluginhub/provision/install.go` (FR-027, FR-028)

**Checkpoint**: Template installs work independently.

---

## Phase 9: User Story 6 - Unified catalog of public and private plugins (Priority: P3)

**Goal**: One list of public and private plugins, labelled by origin and level; public entries always come from the platform-fixed source.

**Independent Test**: List shows both kinds with `origin` and `signatureLevel`; a public install is fetched from the fixed Grafana source regardless of entry data and verified with Grafana keys.

### Tests for User Story 6

- [ ] T067 [P] [US6] Catalog merge and pagination tests (filters `status`, `pluginId`, `origin`, labels) in `pkg/services/pluginhub/catalog_test.go`
- [ ] T068 [P] [US6] Test that a public entry's download source ignores any account-supplied `sourceUrl`, and that public verification uses only Grafana keys, in `pkg/services/pluginhub/artifactfetch/publicsource_test.go`

### Implementation for User Story 6

- [ ] T069 [US6] Implement the public-catalog projection from `repo.Service` merged with private entries, with `origin` and `signatureLevel`, in `pkg/services/pluginhub/catalog.go`; use it from `GET /entries` in `pkg/services/pluginhub/api/entries.go` (FR-007, FR-008)
- [ ] T070 [US6] Route public-entry installs through the fixed public source class in `pkg/services/pluginhub/provision/install.go` (FR-018)

**Checkpoint**: All backend stories complete.

---

## Phase 10: Frontend (separate PR)

**Purpose**: Thin React admin surface; the server enforces all authorization (research R14).

- [ ] T071 [P] Implement RTK Query endpoints and types for all contract routes in `public/app/features/plugins/admin/pluginhub/api.ts`
- [ ] T072 [P] [US6] Catalog page with origin/signature labels, filters and pagination in `public/app/features/plugins/admin/pluginhub/pages/Catalog.tsx`
- [ ] T073 [P] [US1] Submit form (plugin ID, version, source URL, optional template) in `public/app/features/plugins/admin/pluginhub/components/SubmitForm.tsx`
- [ ] T074 [P] [US2] Entry detail and review page (manifest summary, files, permissions, diff, server-code warning with required acknowledgement, approve/revoke) in `public/app/features/plugins/admin/pluginhub/pages/EntryReview.tsx`
- [ ] T075 [P] [US3] Install action with source/root URL/integrity error display and secret override inputs in `public/app/features/plugins/admin/pluginhub/components/InstallButton.tsx`
- [ ] T076 [P] [US7] Keyring, Hosts and Settings pages in `public/app/features/plugins/admin/pluginhub/pages/Keyring.tsx`, `Hosts.tsx`, `Settings.tsx`
- [ ] T077 [P] [US4] Installs view with pin/unpin and auto-provision toggle in `public/app/features/plugins/admin/pluginhub/pages/Installs.tsx`
- [ ] T078 [P] [US5] Template detail panel showing settings and secret field names only in `public/app/features/plugins/admin/pluginhub/components/TemplateDetail.tsx`
- [ ] T079 Register routes behind the `pluginHub` toggle and RBAC actions in `public/app/features/plugins/admin/routes.tsx`, with i18n strings extracted via `make i18n-extract`
- [ ] T080 [P] Jest + React Testing Library tests for the pages and components above, following the `frontend-testing-strategy` skill, in `public/app/features/plugins/admin/pluginhub/*.test.tsx`
- [ ] T081 Playwright happy-path smoke test (submit → approve → install) in `e2e-playwright/plugin-hub/pluginhub.spec.ts`; use the `add-e2e-selectors` skill for selectors

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T082 [P] Write documentation and the enablement guide (FR-039) under `docs/sources/administration/plugin-management/plugin-hub.md`, following `docs/AGENTS.md`
- [ ] T083 [P] Add a custom-source (air-gapped) test asserting no outbound requests or telemetry beyond configured sources in `pkg/services/pluginhub/airgap_test.go` (FR-037)
- [ ] T084 [P] Add an end-to-end audit completeness test: every governed action (submit, approve, revoke, install, pin, update, keyring change, allowlist change) yields an event with actor, plugin, version and target stack (SC-009) in `pkg/services/pluginhub/audit_completeness_test.go`
- [ ] T085 Run `make lint-go`, `go test ./pkg/services/pluginhub/...`, `go test -run TestIntegration ./pkg/services/pluginhub/store/...`, `pnpm typecheck`, and `pnpm exec jest --no-watch public/app/features/plugins/admin/pluginhub`; fix findings
- [ ] T086 Run the `quickstart.md` scenarios (automated checks, E2E, pinning, template, toggle off) and record any deviations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → all user stories → **Frontend (10)** and **Polish (11)**
- Frontend tasks need the backend contract (not necessarily the backend merged); ship as a separate PR.

### User Story Dependencies

- **US1 (P1)**: after Foundational.
- **US2 (P1)**: after Foundational; needs US1 entries for end-to-end use (tests can seed the store).
- **US3 (P1)**: after Foundational; needs approved entries (US2) for end-to-end use.
- **US7 (P2)**: after Foundational; independent. Retired-key check (T054) uses the install path from US3.
- **US4 (P2)**: after US3 (reuses install code path).
- **US5 (P2)**: after US1 (submit) and US3 (install hook-in at T066).
- **US6 (P3)**: after US1 (list endpoint) and US3 (install routing).

### Within Each Story

- Tests first and confirmed failing, then services, then handlers, then audit/metrics.

### Parallel Opportunities

- Setup: T003, T004. Foundational: T007–T010, T013–T015 in parallel after T006; T016–T019 (verification) run parallel to T020–T023 (fetch/unpack).
- After Foundational, US1, US2 and US7 can proceed in parallel (different packages). US4 and US5 can proceed in parallel once US3 install lands.
- All frontend tasks T071–T078 are parallel (distinct files).

## Parallel Example: User Story 1

```text
Task: "Lifecycle submit tests in pkg/services/pluginhub/lifecycle/submit_test.go"   (T026)
Task: "API tests for POST /entries in pkg/services/pluginhub/api/entries_test.go"   (T027)
```

## Implementation Strategy

### MVP First (US1 → US2 → US3)

1. Setup and Foundational (storage, level-separated verification, fetcher, unpack).
2. US1, US2, US3 give submit → approve → install. Stop and validate with quickstart §2.
3. Backend PR(s) per the plan's delivery phases; then frontend PR.

### Incremental Delivery

1. Add US7 (admin management), then US4 (pin/updates) and US5 (templates).
2. Add US6 (unified catalog).
3. Frontend, docs, and polish.

## Notes

- Every user-visible failure path must leave nothing loaded.
- Never log or audit secret values; never add IDs to `PluginsAllowUnsigned`.
- Do not `git push` without explicit human approval (AGENTS.md).
