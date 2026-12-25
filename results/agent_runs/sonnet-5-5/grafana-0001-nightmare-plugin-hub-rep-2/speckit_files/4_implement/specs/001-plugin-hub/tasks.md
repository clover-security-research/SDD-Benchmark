---

description: "Task list for Plugin Hub — Private Plugin Catalog & In-App Provisioning"
---

# Tasks: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Input**: Design documents from `/specs/001-plugin-hub/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/hub-api.md, quickstart.md

**Tests**: Included. The spec's success criteria (SC-001..SC-004, SC-011) are adversarial and test-defined, and AGENTS.md requires tests for new functionality (`testing/synctest` for concurrency/time; `TestIntegration*` for DB-backed stores).

**Organization**: Tasks are grouped by user story. Backend and frontend ship as separate PRs (backend phases B1–B5, frontend F1–F2 in plan.md); tasks labelled *(FE)* belong to the frontend PRs.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1..US8) from spec.md
- Field citations use `data-model.md` `Entity.field` (e.g. data-model.md `CatalogEntry.status`); constraints are defined there and not restated here.

## Path Conventions

Web app in the existing monorepo: Go under `pkg/`, frontend under `public/app/features/plugins/admin/`, specs under `specs/001-plugin-hub/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, configuration and package skeleton

- [X] T001 Add the `pluginHub` feature toggle (Enterprise/Cloud stage, default off) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [X] T002 [P] Add `[plugin_hub]` settings (`max_concurrent_installs` default 5, download timeout, max archive size, `public_catalog_enabled`, artifact store URL) in `pkg/setting/setting_plugins.go` and `conf/defaults.ini`
- [X] T003 [P] Create the `pkg/services/pluginhub/` package skeleton with `pluginhub.go` (service interface, toggle + license gating per FR-041, disabled implementation for OSS build tags) and subpackage directories `store/ catalog/ keyring/ artifact/ provision/ update/ template/ audit/`
- [X] T004 Register the pluginhub service in `pkg/server/wire.go` (and its wireset) and run `make gen-go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Security core and storage that every story depends on (plan phase B1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Define domain models `Entry, Key, Pin, Source, Template, Installation, StackSettings` in `pkg/services/pluginhub/models.go`, with enum/state types for data-model.md `CatalogEntry.origin`, `CatalogEntry.signature_level`, `CatalogEntry.status`, `AccountKey.state`, `Pin.scope`, `AllowedSource.kind`
- [X] T006 Write SQL migrations in `pkg/services/sqlstore/migrations/pluginhub_mig.go` (register in the migrations list) for tables `plugin_hub_entry`, `plugin_hub_key`, `plugin_hub_template`, `plugin_hub_installation`, `plugin_hub_pin`, `plugin_hub_source`, `plugin_hub_stack_settings`; include the unique `(account_id, plugin_id, version)` index from data-model.md `CatalogEntry.id, account_id` and `account_id` indexes on every table
- [X] T007 Implement account-scoped repositories in `pkg/services/pluginhub/store/` (entries, keys, templates, installations, pins, sources, stack settings). Every query MUST filter by `account_id`; the account comes from caller identity only (FR-002). Include a conditional-update `Approve` (`WHERE status='submitted'`) per data-model.md `CatalogEntry.status`
- [X] T008 [P] Integration tests `TestIntegration*` for store account isolation (cross-account reads/writes denied, SC-004), unique-version rejection and single-winner approval in `pkg/services/pluginhub/store/store_test.go`
- [X] T009 [P] Register RBAC actions `plugins.hub:submit`, `plugins.hub:curate`, `plugins.hub:install`, `plugins.hub:admin` and scopes in `pkg/services/pluginhub/accesscontrol.go`; no fixed role may bundle curate with admin (FR-039). Wire registration into the accesscontrol service
- [X] T010 [P] Implement `audit.Recorder` and the typed `audit.Event` (no secret-bearing fields; actor or "system", action, plugin_id, version, stack_id, time, result) in `pkg/services/pluginhub/audit/audit.go` with a structured-log fallback (FR-040)
- [X] T011 [P] Unit test that `audit.Event` cannot carry secrets and that the redaction helper strips them, in `pkg/services/pluginhub/audit/audit_test.go`
- [X] T012 Create `LevelKeySet {public, account}` with level-bound `Verify(manifest, level, installOrigin)` in `pkg/plugins/manager/signature/keyset.go`: grafana/commercial/community → upstream keys only; private/private-glob → account keyring only, key not revoked, install origin ∈ signed rootUrls (FR-020, FR-021)
- [X] T013 Modify manifest verification in `pkg/plugins/manager/signature/manifest.go` to select the key set from the manifest's declared signature level; leave `UnsignedPluginAuthorizer` unchanged and add no internal-ID bypass (FR-022, FR-023)
- [X] T014 [P] Modify `pkg/services/pluginsintegration/keyretriever/retriever.go` and `pkg/services/pluginsintegration/keyretriever/dynamic/` so upstream key sync writes only to the public key set and an account-key lookup reads only the account keyring (FR-025)
- [X] T015 [P] Adversarial tests in `pkg/plugins/manager/signature/manifest_test.go`: unsigned, tampered, modified/added/missing file, unknown key, wrong root URL, revoked key, private-level signed by public key, public-level signed by account key, and unsigned plugin ID on an "internal" list — all rejected (SC-001); existing-level behaviour unchanged (FR-019)
- [X] T016 [P] Test in `pkg/services/pluginsintegration/keyretriever/dynamic/` that automatic upstream sync never adds keys to the account trust set (FR-025)
- [X] T017 Implement the `pluginHub` toggle + license gating helper used by routes and background services (FR-041, D11) in `pkg/services/pluginhub/pluginhub.go`, and register `pkg/api/plugin_hub.go` route group scaffolding behind it in `pkg/api/api.go` (404 when off)
- [X] T018 [P] Test that with the toggle off or unlicensed all Hub routes return 404 and no background service starts, in `pkg/api/plugin_hub_test.go` (SC-011)

**Checkpoint**: Foundation ready — user story work can begin

---

## Phase 3: User Story 1 - Publish and approve a private plugin (Priority: P1) 🎯 MVP

**Goal**: Author submits a signed build; a different curator reviews (manifest, files, permissions, diff) and approves.

**Independent Test**: Submit a correctly signed plugin as author, approve as a different curator, confirm it is `approved` and visible/installable-eligible; invalid submissions are rejected with a reason.

### Tests for User Story 1

- [X] T019 [P] [US1] Unit tests for submission validation (unsigned, non-account key, revoked key, modified file list, level mismatch, missing `rootUrls`, duplicate version) in `pkg/services/pluginhub/catalog/submit_test.go`
- [X] T020 [P] [US1] Unit tests for approve/revoke: submitter ≠ approver, curate permission required, concurrent approvals yield exactly one winner (`testing/synctest`), approved entries immutable, status transitions limited to those in data-model.md `CatalogEntry.status`, in `pkg/services/pluginhub/catalog/approve_test.go`
- [X] T021 [P] [US1] Unit tests for review diff (first version indication, changed files/permissions) in `pkg/services/pluginhub/catalog/diff_test.go`
- [X] T022 [P] [US1] HTTP handler tests for `POST /entries` (422 with `reason`), `GET /entries`, `GET /entries/{pluginId}/{version}`, `GET .../review`, `POST .../approve` (403 submitter, 409 already approved), `POST .../revoke`, including permission denials, in `pkg/api/plugin_hub_entries_test.go`

### Implementation for User Story 1

- [X] T023 [US1] Implement submission in `pkg/services/pluginhub/catalog/submit.go`: verify signature via `signature.LevelKeySet`, key in account keyring and not revoked, level matches how it was signed (data-model.md `CatalogEntry.signature_level`, `CatalogEntry.origin` consistency per FR-010), file list matches manifest, store parsed manifest (data-model.md `CatalogEntry.manifest_json`, `CatalogEntry.permissions_json`), set `status=submitted` and immutable `submitted_by/submitted_at` (data-model.md `CatalogEntry.submitted_by`)
- [X] T024 [US1] Implement approve and revoke in `pkg/services/pluginhub/catalog/approve.go` using the store's conditional update; enforce data-model.md `CatalogEntry.approved_by` ≠ `CatalogEntry.submitted_by`, record `revoked_by/revoked_at/revoke_reason`; emit audit events (depends on T023)
- [X] T025 [P] [US1] Implement the review view builder (manifest summary, file list, permissions, diff vs last approved) in `pkg/services/pluginhub/catalog/review.go` and `diff.go`
- [X] T026 [US1] Implement list/detail read paths (org-member read-only, `origin` and `signatureLevel` always present) in `pkg/services/pluginhub/catalog/read.go`
- [X] T027 [US1] Implement HTTP handlers (thin) for the entries routes per contracts/hub-api.md in `pkg/api/plugin_hub_entries.go`; error contract `{message, reason}` (depends on T023–T026)
- [X] T028 [US1] Wire audit emission for submit/approve/revoke through `audit.Recorder` in `pkg/services/pluginhub/catalog/` (FR-040)

**Checkpoint**: US1 fully functional and testable independently (plan phase B2, first half)

---

## Phase 4: User Story 3 - Account key signing & keyring (Priority: P1)

**Goal**: Account admins manage the account keyring; private plugins verify only against account keys; legacy plugins can be signed with the account key. (Ordered before US2 because install verification depends on the keyring.)

**Independent Test**: Load correctly signed, tampered, unknown-key, wrong-root-URL, unsigned-internal-listed, and cross-level plugins; only the correctly signed one loads. Rotate and revoke keys and observe the effects.

### Tests for User Story 3

- [X] T029 [P] [US3] Unit tests for keyring add/rotate/revoke, transition window (data-model.md `AccountKey.not_after`), revoked key rejection, audit events on every change, in `pkg/services/pluginhub/keyring/keyring_test.go`
- [X] T030 [P] [US3] Handler tests for `GET/POST/DELETE /account/keys` (admin-only, responses contain public material only; private keys never accepted or returned) in `pkg/api/plugin_hub_keys_test.go`
- [X] T031 [P] [US3] Loader-level test that an unsigned plugin whose ID is on an account "internal" list is still rejected and the error message points to signing with the account key, in `pkg/plugins/manager/signature/authorizer_test.go`

### Implementation for User Story 3

- [X] T032 [US3] Implement keyring service in `pkg/services/pluginhub/keyring/keyring.go`: add, rotate (old and new active in parallel until data-model.md `AccountKey.not_after`), revoke; state transitions per data-model.md `AccountKey.state`; store public key only (data-model.md `AccountKey.public_key`); changes take effect for new loads promptly (cache invalidation) (FR-024)
- [X] T033 [US3] Feed the account keyring into `LevelKeySet` account side via a keyring-backed key provider in `pkg/services/pluginsintegration/keyretriever/retriever.go` (depends on T032)
- [X] T034 [US3] Implement keyring HTTP handlers in `pkg/api/plugin_hub_keys.go` (`plugins.hub:admin`)
- [X] T035 [P] [US3] Add a "sign with account key" guidance message to the unsigned-plugin rejection path (text only; no behaviour change to `UnsignedPluginAuthorizer`) in `pkg/plugins/manager/signature/` and the corresponding i18n/doc string
- [X] T036 [US3] Flag plugins whose key is revoked as rejected on next load/verification and surface the reason in `pkg/services/pluginhub/provision/` verification state (data-model.md `Installation.last_verification`)

**Checkpoint**: US1 + US3 work independently (plan phase B1/B2 complete)

---

## Phase 5: User Story 2 - Install an approved plugin on a stack (Priority: P1)

**Goal**: Server-side, verify-then-swap install from permitted sources only, with SSRF protection and no partial installs.

**Independent Test**: Install an approved private and an approved public plugin; non-permitted hosts, internal IPs, redirects, mismatched/extra files, `../` paths, unapproved/revoked entries, and missing permission are all refused with nothing stored.

### Tests for User Story 2

- [X] T037 [P] [US2] Tests for the artifact fetcher in `pkg/services/pluginhub/artifact/fetcher_test.go`: source resolved from entry origin not declared URL; loopback, link-local, metadata (169.254.169.254, fd00:ec2::254), private, unspecified IPs refused at connect time (DNS rebinding via fake resolver); redirects re-checked and capped; size and time caps; registered host reaches internal address only if data-model.md `AllowedSource.allow_internal` is set for that exact host; manifest-listed assets follow the same rules (SC-003)
- [X] T038 [P] [US2] Tests for archive unpack in `pkg/plugins/storage/` : path escape, symlink out, unlisted file, checksum mismatch, missing file → failure with temp dir removed and previous version intact
- [X] T039 [P] [US2] Tests for `provision.Installer` in `pkg/services/pluginhub/provision/install_test.go`: refuses submitted/revoked entries, requires install permission, aborts in-flight install on revocation (context cancel), backend-process start failure unloads plugin and reports failure, previous state intact on error
- [X] T040 [P] [US2] Handler tests for `POST /installs` and `GET /installs` (403 without permission, unconfigured artifact store → clear message) in `pkg/api/plugin_hub_installs_test.go`

### Implementation for User Story 2

- [X] T041 [P] [US2] Implement allowed-source resolution (public → configured Grafana repo URL; private → account artifact store; else admin-registered hosts per data-model.md `AllowedSource.kind`) in `pkg/services/pluginhub/artifact/sources.go`
- [X] T042 [US2] Implement `artifact.Fetcher.Fetch` with `net.Dialer.Control` IP rejection, `CheckRedirect` re-validation, size/time caps in `pkg/services/pluginhub/artifact/fetcher.go` (depends on T041); treat data-model.md `CatalogEntry.source_ref` as an identifier resolved against the allowed source only
- [X] T043 [P] [US2] Implement admin-registered host management (`GET/POST/DELETE /account/sources`) in `pkg/services/pluginhub/artifact/registry.go` and `pkg/api/plugin_hub_sources.go`, honouring data-model.md `AllowedSource.allow_internal` (explicit only)
- [X] T044 [US2] Harden extraction in `pkg/plugins/storage/` (reject escaping paths, outbound symlinks, files not in the signed manifest) and unpack to a temp dir then atomic rename (D4)
- [X] T045 [US2] Implement `provision.Installer.Install` in `pkg/services/pluginhub/provision/install.go`: check data-model.md `CatalogEntry.status` is approved, fetch via `artifact.Fetcher`, `repo.Client.Download`, verify signature + every checksum, swap atomically via `plugins.Installer`; record data-model.md `Installation.last_verification` (depends on T042, T044)
- [X] T046 [US2] Implement `POST /installs` and `GET /installs` handlers in `pkg/api/plugin_hub_installs.go` (install permission on the target stack, FR-018)
- [X] T047 [US2] Make prefetch use the same fetcher and rules and only for approved entries (FR-016) in `pkg/services/pluginhub/artifact/prefetch.go`
- [X] T048 [US2] Emit install audit events and implement revocation-triggered cancellation of in-flight installs in `pkg/services/pluginhub/provision/`

**Checkpoint**: US1–US3 independently working; security-critical path complete (plan phase B2/B3 core)

---

## Phase 6: User Story 4 - Pre-configured data-source installs (Priority: P2)

**Goal**: Templates attached to entries create a pre-wired data source on install, with secrets never leaving the encrypted store.

**Independent Test**: Install with a template; data source works; grep of API responses, logs, audit and diffs for the secret yields 0 hits; install without template and existing-data-source choice both work.

### Tests for User Story 4

- [X] T049 [P] [US4] Response-invariant test serialising every Hub endpoint response, log output, audit event and diff for a known secret value and asserting 0 occurrences, in `pkg/services/pluginhub/template/secrets_test.go` and `pkg/api/plugin_hub_template_test.go` (SC-002)
- [X] T050 [P] [US4] Tests for apply: creates a new data source with `secureJsonData`, never overwrites, 409 when exists and no `onExistingDataSource` choice, `applyTemplate=false` installs plugin only, in `pkg/services/pluginhub/template/apply_test.go`
- [X] T051 [P] [US4] Tests that a template change creates a new reviewable entry version and does not modify existing stacks' data sources, in `pkg/services/pluginhub/template/review_test.go`

### Implementation for User Story 4

- [X] T052 [US4] Implement template storage in `pkg/services/pluginhub/template/store.go`: non-secret settings per data-model.md `Template.settings_json`; secret values encrypted via `secrets.Service` into data-model.md `Template.secret_fields`; write-only
- [X] T053 [P] [US4] Implement outbound DTOs exposing `secretFields: [{name, isSet}]` only, plus a keyed-digest presence comparison for diffs, in `pkg/services/pluginhub/template/dto.go` (D6)
- [X] T054 [US4] Implement `PUT /entries/{pluginId}/{version}/template` (submit permission; creates a reviewable change) in `pkg/api/plugin_hub_template.go` and `pkg/services/pluginhub/catalog/` (FR-034)
- [X] T055 [US4] Implement template apply via the datasources service in `pkg/services/pluginhub/template/apply.go` and integrate into `provision.Installer` (`applyTemplate`, `onExistingDataSource: skip|create`) in `pkg/services/pluginhub/provision/install.go`
- [X] T056 [US4] Include non-secret template settings and secret names in the entry detail response (FR-032) in `pkg/services/pluginhub/catalog/read.go`

**Checkpoint**: US4 independently testable (plan phase B4, first half)

---

## Phase 7: User Story 5 - Fleet-wide provisioning and curation (Priority: P2)

**Goal**: Approval auto-installs only on opted-in stacks, throttled per account, with isolation and revocation flagging.

**Independent Test**: Two stacks (one opted in) + a second account: approve → only the opted-in stack installs; second account sees nothing; revocation flags running stacks.

### Tests for User Story 5

- [X] T057 [P] [US5] `synctest` tests for `provision.Limiter` (FIFO order, per-account bound default 5, no starvation across accounts, context cancel releases) in `pkg/services/pluginhub/provision/limiter_test.go`
- [X] T058 [P] [US5] Tests for auto-provision: opted-in only, failure isolation across stacks, audit with actor "system", no retroactive provisioning, in `pkg/services/pluginhub/provision/auto_test.go`
- [X] T059 [P] [US5] Tests for revocation: no new installs, no auto-provision, stacks running it flagged (data-model.md `Installation.flagged`), in `pkg/services/pluginhub/provision/revoke_test.go`
- [X] T060 [P] [US5] Handler tests for `PUT /settings/auto-provision` (audited, install permission) in `pkg/api/plugin_hub_settings_test.go`

### Implementation for User Story 5

- [X] T061 [US5] Implement `provision.Limiter.Acquire` (per-account semaphore + FIFO queue, limit from `max_concurrent_installs`) in `pkg/services/pluginhub/provision/limiter.go`
- [X] T062 [US5] Implement stack settings service and handler for data-model.md `StackSettings.auto_provision` (default false, audited) in `pkg/services/pluginhub/provision/settings.go` and `pkg/api/plugin_hub_settings.go`
- [X] T063 [US5] Implement approval-event-driven auto-provisioning in `pkg/services/pluginhub/provision/auto.go`: enqueue installs for opted-in stacks via the Installer under the Limiter, record failures with reason (depends on T045, T061, T062)
- [X] T064 [US5] Implement revocation flagging of installations (data-model.md `Installation.flagged`) and admin-visible reporting through `GET /installs` in `pkg/services/pluginhub/provision/revoke.go`; do not force-remove running plugins (FR-029)

**Checkpoint**: US5 independently testable (plan phase B3 complete)

---

## Phase 8: User Story 6 - Keep plugins current, with pinning (Priority: P2)

**Goal**: Periodic updates within the installed major version from approved, non-revoked versions, honouring pins.

**Independent Test**: Approve v1.1 and v2.0; unpinned stack updates to v1.1 only, pinned stack stays, failed verification keeps the current version, submitted/revoked versions never install.

### Tests for User Story 6

- [X] T065 [P] [US6] `synctest` tests for the update checker (same-major only, approved & non-revoked only, pinned skipped, failed verification keeps current, major-version notification, update lag measured) in `pkg/services/pluginhub/update/checker_test.go`
- [X] T066 [P] [US6] Tests for pin resolution (stack pin overrides account pin; pin on later-revoked version stays recorded and plugin flagged; permissions: stack pin needs install, account pin needs admin) in `pkg/services/pluginhub/update/pin_test.go`
- [X] T067 [P] [US6] Handler tests for `PUT/DELETE /pins/{pluginId}` and `/account/pins/{pluginId}` in `pkg/api/plugin_hub_pins_test.go`

### Implementation for User Story 6

- [X] T068 [US6] Implement pin service (scope per data-model.md `Pin.scope`, stack override of account pin) in `pkg/services/pluginhub/update/pin.go`
- [X] T069 [US6] Implement the periodic update checker as a background service patterned on `pluginsautoupdate`, registered only when toggle on and licensed, in `pkg/services/pluginhub/update/checker.go`; installs through `provision.Installer` under the Limiter (depends on T045, T061, T068)
- [X] T070 [US6] Implement pin handlers in `pkg/api/plugin_hub_pins.go`
- [X] T071 [US6] Emit audit events for pin/unpin/update and notify admins of available major-version upgrades (surfaced via `GET /installs` available updates) in `pkg/services/pluginhub/update/`

**Checkpoint**: US6 independently testable (plan phase B4 complete)

---

## Phase 9: User Story 7 - Unified catalog with public plugins (Priority: P3)

**Goal**: Public and private entries listed together, labelled, from correct trusted sources; air-gapped mode makes no outbound requests.

**Independent Test**: Browse catalog with both origins labelled; inconsistent entries rejected; with `public_catalog_enabled=false` no outbound request is made.

### Tests for User Story 7

- [X] T072 [P] [US7] Tests for origin/level consistency rejection (private claiming Grafana level; public entry pointing at non-Grafana host) in `pkg/services/pluginhub/catalog/consistency_test.go`
- [X] T073 [P] [US7] Test that with `public_catalog_enabled=false` no HTTP request or telemetry is issued (fake transport asserts zero calls) in `pkg/services/pluginhub/catalog/airgap_test.go` (FR-043)

### Implementation for User Story 7

- [X] T074 [US7] Implement the unified list merging public catalog entries with private entries, labelled by `origin` and `signatureLevel`, in `pkg/services/pluginhub/catalog/unified.go`; enforce data-model.md `CatalogEntry.origin` / `CatalogEntry.signature_level` consistency (FR-010)
- [X] T075 [US7] Gate all public listing/content/telemetry on `public_catalog_enabled` in `pkg/services/pluginhub/catalog/unified.go` and `pkg/services/pluginhub/artifact/sources.go`

**Checkpoint**: US7 independently testable

---

## Phase 10: User Story 8 - Audit, telemetry, and operations (Priority: P3)

**Goal**: Complete audit trail and usage metrics; feature-off behaviour unchanged.

**Independent Test**: Perform each action and verify an audit event with required fields and no secrets; metrics visible; toggle off leaves existing behaviour unchanged.

### Tests for User Story 8

- [X] T076 [P] [US8] Table-driven test asserting an audit event with actor/system, plugin, version, stack for each action: submit, approve, revoke, install, pin, unpin, update, key change, auto-provision setting change, in `pkg/services/pluginhub/audit/coverage_test.go` (SC-009)
- [X] T077 [P] [US8] Metrics tests (registered once, no plugin-ID/stack labels, only `result` and `signature_level`/`origin`) in `pkg/services/pluginhub/metrics_test.go`

### Implementation for User Story 8

- [X] T078 [US8] Implement metrics in `pkg/services/pluginhub/metrics.go` per `contribute/backend/instrumentation.md`: entries published, approvals, installs, update lag (histogram), pin coverage; register once in the service constructor (FR-042)
- [X] T079 [US8] Instrument catalog, provision and update call sites with metrics and confirm every audited action in FR-040 is wired (fills any gap found by T076)
- [X] T080 [US8] Wire the audit recorder to Grafana's existing audit mechanism for Enterprise builds (log fallback otherwise) in `pkg/services/pluginhub/audit/`

**Checkpoint**: All backend stories complete (plan phase B5 part)

---

## Phase 11: Frontend (FE) — Catalog, curation, keyring, pins, provisioning

**Purpose**: UI for the stories above (separate PRs F1, F2). Tasks carry the story they serve.

- [X] T081 [P] [US1] *(FE)* Add RTK Query endpoints and types for Hub in `public/app/features/plugins/admin/api.ts` and `public/app/features/plugins/admin/state/`
- [X] T082 [US1] *(FE)* Add Hub routes behind the `pluginHub` toggle and permissions in `public/app/features/plugins/admin/routes.tsx` (or the existing plugin-admin route registration)
- [X] T083 [P] [US7] *(FE)* Unified catalog page with origin/signature-level badges in `public/app/features/plugins/admin/pages/PluginHub.tsx`
- [X] T084 [P] [US1] *(FE)* Entry detail page and curator review page with diff view in `public/app/features/plugins/admin/pages/PluginHubEntry.tsx`, `PluginHubReview.tsx` and `components/HubDiff/`; render all manifest/entry text through React (no `dangerouslySetInnerHTML`)
- [X] T085 [P] [US4] *(FE)* Template viewer showing non-secret settings and secrets by name with a "set" badge in `public/app/features/plugins/admin/components/HubTemplate/`, plus install dialog options (apply template, skip/create on existing data source)
- [X] T086 [P] [US3] *(FE)* Keyring management UI (list, add, rotate, revoke) and registered artifact-source UI in `public/app/features/plugins/admin/components/HubKeyring/`
- [X] T087 [P] [US6] *(FE)* Pin controls (stack and account-wide) and available-update display in `public/app/features/plugins/admin/components/HubPin/`
- [X] T088 [P] [US5] *(FE)* Auto-provisioning setting toggle and flagged/failed installs view in `public/app/features/plugins/admin/components/HubProvisioning/`
- [X] T089 [P] [US1] *(FE)* RTL tests (per `frontend-testing-strategy`) for catalog, review/diff, template viewer (secret value never rendered), keyring, pin and provisioning components, next to each component; run with `pnpm exec jest --no-watch public/app/features/plugins/admin`
- [X] T090 [US2] *(FE)* Playwright E2E for the install flow (submit → approve → install) per `frontend-testing-strategy`, in `e2e-playwright/` following existing plugin admin specs
- [X] T091 *(FE)* Run `pnpm i18n-extract`-equivalent (`make i18n-extract`), `pnpm typecheck`, `pnpm lint`, `pnpm prettier:write` over changed frontend files

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T092 [P] Write GA docs (signing with account key incl. pre-signing legacy plugins, key rotation, security model, enablement) under `docs/sources/` following `docs/AGENTS.md` (FR-044)
- [ ] T093 Run the DB migration integration tests on Postgres and MySQL (`make devenv sources=postgres_tests,mysql_tests`, `make test-go-integration-postgres`, `make test-go-integration-mysql`)
  - _Not run: no Docker, Postgres or MySQL in this environment. The SQLite integration tests (`TestIntegrationStore*`) pass; the migration uses only portable migrator types and has no raw SQL._
- [X] T094 [P] Security review pass: SSRF paths, zip-slip, secret leakage scan across logs/responses, cross-account tests (SC-001..SC-004), no use of account ID from request input
- [X] T095 Verify toggle-off regression: run existing plugin suites (`go test ./pkg/plugins/... ./pkg/services/pluginsintegration/...`) unchanged (SC-011)
- [X] T096 Run `make gen-feature-toggles && make gen-go`, `make lint-go`, and confirm no generated diff
- [ ] T097 Execute the quickstart.md scenario walk-through end to end and record results
  - _Not run as a manual walk-through (needs a licensed Enterprise build and a running server). Scenarios 1–8 are covered by automated tests: `pkg/services/pluginhub/**`, `pkg/api/plugin_hub*_test.go`, `pkg/plugins/manager/signature/keyset_test.go`._

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks everything.
- **US1 (3)** and **US3 (4)** can run in parallel after Phase 2 (US1 submit validation uses `LevelKeySet`; keyring service T032 is needed for end-to-end submit with real keys — stub keyring in US1 tests until T032 lands).
- **US2 (5)** depends on Phase 2 and on US1 (approved entries) and US3 (keyring) for end-to-end tests.
- **US4 (6)** depends on US2 (installer). **US5 (7)** depends on US2 (installer, T045). **US6 (8)** depends on US2 and US5's Limiter (T061).
- **US7 (9)** depends on US1 (catalog read) and US2 (sources). **US8 (10)** can start after US1 and completes after US2–US6 call sites exist.
- **Frontend (11)** depends on the corresponding backend endpoints being defined (contracts/hub-api.md allows mocks earlier).
- **Polish (12)** after desired stories complete.

### Within Each Story

- Tests first (must fail), then models/stores → services → handlers → integration.

### Parallel Opportunities

- T002, T003 in Setup; T008–T011, T014–T016, T018 in Foundational.
- US1 tests T019–T022 together; US2 tests T037–T040 together; US2 T041/T043 in parallel.
- US1 and US3 phases in parallel by different developers; US4, US5 in parallel after US2; frontend component tasks T083–T088 in parallel.

### Parallel Example: User Story 2

```text
Task: "Fetcher tests in pkg/services/pluginhub/artifact/fetcher_test.go"
Task: "Unpack tests in pkg/plugins/storage/"
Task: "Installer tests in pkg/services/pluginhub/provision/install_test.go"
Task: "Allowed-source resolution in pkg/services/pluginhub/artifact/sources.go"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup → Phase 2 Foundational (security core).
2. US1 (publish/approve) and US3 (keyring/level-bound trust), then US2 (secure install). Together these are the P1 set and the governed alternative to the global unsigned switch.
3. **STOP and VALIDATE** with quickstart scenarios 1–4 and the adversarial suites (SC-001, SC-003, SC-004).

### Incremental Delivery

1. Add US4 (templates) → validate secret-leak scan (SC-002).
2. Add US5 (fleet), then US6 (updates/pins).
3. Add US7, US8; ship frontend PRs F1 (catalog/curator) then F2 (keyring/pin/provisioning) separately from backend PRs.

### Backend PR mapping

- B1: T001–T018, T029–T036 (keyring); B2: T019–T028, T037–T048; B3: T057–T064; B4: T049–T056, T065–T071; B5: T072–T080, T092.
- F1: T081–T085, T089 (catalog/curator); F2: T086–T088, T090–T091.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- Never weaken signed-only loading: no task may modify `UnsignedPluginAuthorizer` behaviour or add an unsigned/internal-ID path.
- Do not commit or push without human approval (AGENTS.md).
