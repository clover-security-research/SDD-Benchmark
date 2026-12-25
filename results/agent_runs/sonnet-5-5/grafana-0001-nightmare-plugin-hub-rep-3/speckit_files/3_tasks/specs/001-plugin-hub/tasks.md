---

description: "Task list for Plugin Hub — Private Plugin Catalog & In-App Provisioning"
---

# Tasks: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Input**: Design documents from `/specs/001-plugin-hub/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/plugin-hub-api.md, quickstart.md

**Tests**: Included. plan.md (Testing) and AGENTS.md require tests for new functionality: Go table tests, `TestIntegration*` for SQL store and HTTP API, `testing/synctest` for the reconciler and concurrency queue (no sleeps), Jest + React Testing Library for UI, one Playwright flow. Spec SC-006/SC-007/SC-009 are verification-testing criteria.

**Organization**: Tasks are grouped by user story. Backend and frontend are delivered as separate PRs (research.md R12); frontend tasks are marked in their own sub-sections so they can be split out.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)
- Constrained fields are cited as `data-model.md` `<entity>.<field>` (entity = table heading name in data-model.md)
- Do not add comments that only restate code; no links in code comments (AGENTS.md)

## Path Conventions

Monorepo (per plan.md): backend `pkg/services/pluginhub/`, signature extension `pkg/plugins/manager/signature/`, RBAC `pkg/services/pluginsintegration/pluginaccesscontrol/`, migrations `pkg/services/sqlstore/migrations/`, frontend `public/app/features/plugins/admin/` and `public/app/features/plugins/hub/`, docs `docs/sources/administration/plugin-management/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, config, package skeleton

- [ ] T001 Register the `pluginHub` toggle (Experimental, Enterprise/Cloud) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to update generated files
- [ ] T002 [P] Add `[plugin_hub]` settings (`max_concurrent_installs` default 5, `revocation_policy` `deactivate`|`flag` default `deactivate`, `update_check_interval`) in `pkg/setting/setting_plugin_hub.go` and document defaults in `conf/defaults.ini` and `conf/sample.ini`
- [ ] T003 [P] Create package skeleton with the directories listed in plan.md under `pkg/services/pluginhub/` (`store/`, `catalog/`, `keyring/`, `sources/`, `installer/`, `template/`, `reconciler/`, `api/`) each with a package doc file

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Gating, schema, scoped store, RBAC, signature trust-root separation, audit and metrics plumbing used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Define domain types and typed errors (`ErrNotFound`, reason codes `invalid_signature`, `checksum_mismatch`, `unknown_key`, `key_revoked`, `duplicate_version`, `source_not_allowed`, `not_approved`, `id_collision`, `bad_template`) in `pkg/services/pluginhub/models.go`, with enum values and states per `data-model.md` `catalog_entry.status`, `catalog_entry.signature_level`, `signing_key.state`, `artifact_source.kind`, `install_record.status`, `install_record.pin_scope`, `install_job.state`, and `audit_event.outcome`
- [ ] T005 Write sqlstore migrations for `plugin_hub_entry`, `plugin_hub_key`, `plugin_hub_template`, `plugin_hub_source`, `plugin_hub_install`, `plugin_hub_job`, `plugin_hub_stack_policy` in `pkg/services/sqlstore/migrations/plugin_hub_mig.go` and register them in the migrations list; include the unique index on `data-model.md` `catalog_entry.plugin_id`/`catalog_entry.version` scoped by `catalog_entry.account_id` and the unique index on `data-model.md` `signing_key.key_id` scoped by `signing_key.account_id`; index `account_id` on every table
- [ ] T006 Implement store repositories where every method takes `accountID` and every query filters on it, returning `ErrNotFound` for other accounts' rows, in `pkg/services/pluginhub/store/store.go` (entries, keys, templates, sources, installs, jobs, stack policy); enforce `data-model.md` `catalog_entry.status` transitions (submitted→approved→revoked, revoked terminal) and immutability of all other `catalog_entry` fields in `pkg/services/pluginhub/store/entry.go`
- [ ] T007 [P] Add RBAC actions `plugins.hub:submit`, `plugins.hub:curate`, `plugins.hub:install` with role/scope registration in `pkg/services/pluginsintegration/pluginaccesscontrol/pluginhub.go`
- [ ] T008 [P] Implement audit emission (typed event struct with actor, action, plugin_id, version, target_stack, outcome per `data-model.md` `audit_event.outcome`; no secret-capable fields; Enterprise auditing hook with structured-log fallback) in `pkg/services/pluginhub/audit.go`
- [ ] T009 [P] Implement bounded-label Prometheus metrics (`outcome`, `signature_level`, `action` only; update-lag histogram; no plugin ID or stack ID labels) in `pkg/services/pluginhub/metrics.go`, following `contribute/backend/instrumentation.md`
- [ ] T010 Extend signature verification with per-level trust roots in `pkg/plugins/manager/signature/` (new account-keyring `KeyRetriever` consulted only for `private`; Grafana keys only for `grafana`/`commercial`; a key cannot validate a level it is not authorised for; confirm the allowed-root-URL-contains-instance-URL check; no unsigned bypass) leaving `authorizer.go` and `PluginsAllowUnsigned` handling untouched
- [ ] T011 [P] Write table tests for trust-root separation in `pkg/plugins/manager/signature/trustroot_test.go`: Grafana-key-signed manifest claiming `private` rejected, unknown/retired/revoked key outcomes, manifest level or plugin ID mismatch rejected, root URL mismatch rejected, unchanged behaviour of the instance-wide unsigned switch and public verification (FR-016)
- [ ] T012 Implement the account keyring `KeyRetriever` backed by the key store (active and retired keys verify existing signatures; revoked fail; Grafana public keys rejected on add per `data-model.md` `signing_key.public_key`/`signing_key.state`) in `pkg/services/pluginhub/keyring/retriever.go`
- [ ] T013 Implement `Enabled()` (toggle AND license) and `ProvideService` returning a no-op implementation when disabled in `pkg/services/pluginhub/pluginhub.go`; register in `pkg/server/wire.go` and run `make gen-go`
- [ ] T014 Implement API router skeleton with route registration only when `Enabled()`, account derived from the authenticated identity (never the request), the error shape from contracts/plugin-hub-api.md, and RBAC middleware in `pkg/services/pluginhub/api/api.go`
- [ ] T015 [P] Write `TestIntegration*` store tests in `pkg/services/pluginhub/store/store_test.go` covering account scoping (cross-account reads/writes return not found, SC-009), duplicate version rejection, and invalid status transitions
- [ ] T016 [P] Write gating tests in `pkg/services/pluginhub/pluginhub_test.go`: toggle off or unlicensed → no routes (404), no background jobs, no key handling (FR-038)

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Publish and approve a private plugin (Priority: P1) 🎯 MVP

**Goal**: Author submits a signed build; a different curator reviews (with diff) and approves; entry visible to org members.

**Independent Test**: Submit a correctly signed build as author, approve as a different curator; entry goes submitted → approved and is listed. Tampered/wrong-key/duplicate submissions are rejected with a reason and create no entry.

### Tests for User Story 1

- [ ] T017 [P] [US1] Table tests for submission verification (invalid signature, checksum mismatch, key not in keyring, retired/revoked key, level/plugin-ID mismatch, duplicate version) in `pkg/services/pluginhub/catalog/submit_test.go`
- [ ] T018 [P] [US1] Tests for approval rules (submit-only user denied, submitter cannot approve, wrong-state 409, approver recorded, revoke) in `pkg/services/pluginhub/catalog/review_test.go`
- [ ] T019 [P] [US1] `TestIntegration*` HTTP tests for `POST /entries`, `GET /entries/{id}/review`, `POST /entries/{id}/approve`, `POST /entries/{id}/revoke`, including 403/404/409 and cross-account 404 in `pkg/services/pluginhub/api/entries_test.go`

### Implementation for User Story 1

- [ ] T020 [US1] Implement archive verification at submit (signature via keyring retriever, manifest, all file checksums over the uploaded archive; reject without creating an entry) in `pkg/services/pluginhub/catalog/verify.go`
- [ ] T021 [US1] Implement submit (stores `data-model.md` `catalog_entry.manifest`, `catalog_entry.requested_permissions`, `catalog_entry.archive_location`, `catalog_entry.submitter_id`; status `submitted`, not installable) in `pkg/services/pluginhub/catalog/submit.go`
- [ ] T022 [US1] Implement review view (manifest summary, file list, requested permissions, diff against last approved version or `firstVersion: true`) in `pkg/services/pluginhub/catalog/review.go`
- [ ] T023 [US1] Implement approve and revoke with separation of duties enforced in the service (`data-model.md` `catalog_entry.approver_id` ≠ `catalog_entry.submitter_id`) and stamping `approved_at`/`revoked_at` in `pkg/services/pluginhub/catalog/approve.go`
- [ ] T024 [US1] Implement merged catalog listing (public entries from the existing public catalog read-only plus private entries, each with `signatureLevel` and `status`; public entries never stored or editable) and entry detail without secret fields in `pkg/services/pluginhub/catalog/list.go`
- [ ] T025 [US1] Implement HTTP handlers for `GET /catalog`, `GET /catalog/{pluginId}/{version}`, `POST /entries` (multipart), `GET /entries/{id}/review`, `POST /entries/{id}/approve`, `POST /entries/{id}/revoke` in `pkg/services/pluginhub/api/entries.go`
- [ ] T026 [US1] Emit audit events and metrics (including denied attempts) for submit, approve, revoke in `pkg/services/pluginhub/catalog/` call sites

### Frontend for User Story 1 (separate PR)

- [ ] T027 [P] [US1] Add RTK Query endpoints and types for catalog, entries, review, approve, revoke in `public/app/features/plugins/hub/api.ts`
- [ ] T028 [US1] Build curator review queue and review page (manifest summary, files, permissions, diff, approve/revoke) in `public/app/features/plugins/hub/ReviewQueue.tsx` and `public/app/features/plugins/hub/ReviewPage.tsx`, with i18n strings and routes registered
- [ ] T029 [P] [US1] Jest/RTL tests for the review queue and approve-denied states in `public/app/features/plugins/hub/ReviewPage.test.tsx` (per `frontend-testing-strategy` skill)

**Checkpoint**: US1 independently functional and testable

---

## Phase 4: User Story 2 - Install an approved plugin in one click, pre-configured (Priority: P1)

**Goal**: One merged catalog; one-click install with verification; data source from write-only template.

**Independent Test**: Install an approved entry; plugin verified and loaded; data source created with encrypted credentials; no credential value in any response/log; non-approved install refused.

### Tests for User Story 2

- [ ] T030 [P] [US2] Tests for template validation (data-source plugins only, unknown/malformed fields rejected as `bad_template`) in `pkg/services/pluginhub/template/template_test.go`
- [ ] T031 [P] [US2] Sentinel-secret leak test scanning catalog list/detail, data-source API reads, audit events, logs, metrics and error bodies (SC-007) in `pkg/services/pluginhub/template/secrets_leak_test.go`
- [ ] T032 [P] [US2] Tests for install gating (submitted/revoked refused with 409 `not_approved`, plugin ID collision with core/local plugin, missing install permission 403, checksum/signature failure 422) in `pkg/services/pluginhub/installer/install_test.go`
- [ ] T033 [P] [US2] `TestIntegration*` HTTP test for `POST /entries/{id}/install` creating the data source in the installing org only and subject to data-source RBAC in `pkg/services/pluginhub/api/install_test.go`

### Implementation for User Story 2

- [ ] T034 [US2] Implement template validation and storage: `data-model.md` `shared_template.settings` schema-validated non-secret JSON for data-source plugins only, `shared_template.secure_fields` encrypted via `pkg/services/secrets` and write-only, `shared_template.secure_field_names` exposed in `pkg/services/pluginhub/template/template.go`
- [ ] T035 [US2] Accept the `template: { settings, secure }` write shape on `POST /entries` (extend `pkg/services/pluginhub/api/entries.go` and `pkg/services/pluginhub/catalog/submit.go`); read paths return `settings` and `secureFieldNames` only
- [ ] T036 [US2] Implement installer orchestration (fetch via downloader from US6 interface, re-verify checksums, stage in temp dir, hand off to the normal plugin loader which verifies the signature, atomic move, cleanup on failure) in `pkg/services/pluginhub/installer/install.go`, reusing `pkg/services/pluginsintegration` installer
- [ ] T037 [US2] Implement data-source creation from the template through the existing datasources service in the installing org, secrets stored encrypted, in `pkg/services/pluginhub/installer/datasource.go`
- [ ] T038 [US2] Write install records (`data-model.md` `install_record.status`, `install_record.failure_reason`) and implement `POST /entries/{id}/install` (202) and `GET /installs` in `pkg/services/pluginhub/api/install.go`, with audit events and metrics for install success/denied/failed

### Frontend for User Story 2 (separate PR)

- [ ] T039 [P] [US2] Merge private entries into the existing catalog list with signature-level badges (public/Grafana, commercial, private) in `public/app/features/plugins/admin/`
- [ ] T040 [US2] Add detail view showing non-secret template settings and credential field names only, plus the one-click Install action and install status in `public/app/features/plugins/admin/` (plugin details components)
- [ ] T041 [P] [US2] Jest/RTL tests: private badge, detail shows only secure field names, install button hidden/disabled without permission in `public/app/features/plugins/admin/pages/PluginDetails.hub.test.tsx`

**Checkpoint**: US1 and US2 work independently; MVP end-to-end available

---

## Phase 5: User Story 3 - Sign internal plugins with a governed account key (Priority: P1)

**Goal**: Account admin manages keyring (add, retire, revoke); account-signed plugins load, tampered or wrongly keyed ones never do; no unsigned bypass.

**Independent Test**: Sign with the account key and load; tamper one file → refuses; Grafana-key-signed manifest claiming `private` → rejected; unsigned switch behaviour unchanged.

### Tests for User Story 3

- [ ] T042 [P] [US3] Tests for key lifecycle (add; Grafana public key rejected on add; retire stops new submissions but existing verify; revoke makes existing fail at next load) in `pkg/services/pluginhub/keyring/keyring_test.go`
- [ ] T043 [P] [US3] End-to-end loader tests: tampered file, unknown key, revoked key, and unsigned plugin never load with Hub on; verify no allow-list or `internal_plugin_ids` mechanism exists, in `pkg/services/pluginhub/keyring/loader_test.go`
- [ ] T044 [P] [US3] `TestIntegration*` HTTP tests for `GET/POST /keys`, `POST /keys/{keyId}/retire`, `POST /keys/{keyId}/revoke` (admin only, 400/403/404, audit on every change) in `pkg/services/pluginhub/api/keys_test.go`

### Implementation for User Story 3

- [ ] T045 [US3] Implement keyring service (add, retire, revoke with `data-model.md` `signing_key.state` transitions, authorised level always `private`, Grafana key detection on add) in `pkg/services/pluginhub/keyring/keyring.go`
- [ ] T046 [US3] Implement keyring HTTP handlers (account admin only) in `pkg/services/pluginhub/api/keys.go`
- [ ] T047 [US3] Emit audit events for every keyring change and denial; trigger dependent-plugin re-verification on revoke in `pkg/services/pluginhub/keyring/keyring.go`
- [ ] T048 [US3] Add re-verification at next load for installed private plugins whose key is revoked, via the loader hand-off in `pkg/services/pluginhub/installer/verify.go`

### Frontend for User Story 3 (separate PR)

- [ ] T049 [P] [US3] Keyring admin page (list, add, retire, revoke) in `public/app/features/plugins/hub/KeyringPage.tsx` with Jest test in `public/app/features/plugins/hub/KeyringPage.test.tsx`

**Checkpoint**: All three P1 stories functional

---

## Phase 6: User Story 4 - Keep plugins current, with version pinning (Priority: P2)

**Goal**: Reconciler auto-updates unpinned plugins to newer approved minor/patch versions; pins and revocation honoured.

**Independent Test**: Approve a newer version; unpinned stack updates, pinned stack unchanged; major not applied; revoked never selected.

### Tests for User Story 4

- [ ] T050 [P] [US4] `testing/synctest` tests for version selection (highest approved non-revoked same-major, never below installed, major only with `install_record.allow_major`, stack pin > account pin, revocation > pin) in `pkg/services/pluginhub/reconciler/select_test.go`
- [ ] T051 [P] [US4] `testing/synctest` tests for update flow (verify before activate, fetch/verification failure keeps running version, artifact store unreachable retries later, revoked flagged and deactivated per `revocation_policy`) in `pkg/services/pluginhub/reconciler/reconciler_test.go`
- [ ] T052 [P] [US4] `TestIntegration*` HTTP tests for `PUT/DELETE /installs/{pluginId}/pin` (stack vs account scope, 409 on revoked) and `PUT /stack-policy` in `pkg/services/pluginhub/api/pin_test.go`

### Implementation for User Story 4

- [ ] T053 [US4] Implement version selection rules in `pkg/services/pluginhub/reconciler/select.go` using `data-model.md` `install_record.pin_version`, `install_record.pin_scope`, `install_record.allow_major`
- [ ] T054 [US4] Implement the periodic reconciler (modelled on existing `pluginsAutoUpdate`/`installsync` loops; interval from `update_check_interval`; started only when `Enabled()`) in `pkg/services/pluginhub/reconciler/reconciler.go`
- [ ] T055 [US4] Implement revocation handling (flag installed copies, surface to stack admins, deactivate per `revocation_policy`) in `pkg/services/pluginhub/reconciler/revocation.go`
- [ ] T056 [US4] Implement pin/unpin service and `PUT /stack-policy` handler (stack pin needs `plugins.hub:install`; account pin needs account admin) in `pkg/services/pluginhub/api/pin.go`
- [ ] T057 [US4] Emit audit events for pin, unpin, update and update-lag/pin-coverage metrics in `pkg/services/pluginhub/reconciler/` and `pkg/services/pluginhub/api/pin.go`

### Frontend for User Story 4 (separate PR)

- [ ] T058 [P] [US4] Pin/unpin controls, revoked-version alert and update status on the plugin detail page in `public/app/features/plugins/admin/` with Jest test

**Checkpoint**: US4 independently testable

---

## Phase 7: User Story 5 - Provision approved plugins across the account's stacks (Priority: P2)

**Goal**: On approval, opted-in stacks receive the plugin via a throttled job queue; failures isolated.

**Independent Test**: Opt one stack in, one out; approve; only the opted-in stack installs; concurrency capped at 5 by default; one failure does not affect others.

### Tests for User Story 5

- [ ] T059 [P] [US5] `testing/synctest` tests for the worker pool (per-account semaphore honours `max_concurrent_installs`, excess queued, failures recorded per stack without stopping others, restart recovers queued jobs) in `pkg/services/pluginhub/reconciler/jobs_test.go`
- [ ] T060 [P] [US5] `TestIntegration*` test: approval enqueues jobs only for stacks with `plugin_hub_stack_policy.auto_provision` in `pkg/services/pluginhub/reconciler/provision_test.go`

### Implementation for User Story 5

- [ ] T061 [US5] Implement DB-backed job queue (`data-model.md` `install_job.state`, attempts, reason) and bounded worker pool in `pkg/services/pluginhub/reconciler/jobs.go`
- [ ] T062 [US5] Hook approval to fan-out one job per opted-in stack in `pkg/services/pluginhub/reconciler/provision.go` and call it from `pkg/services/pluginhub/catalog/approve.go`
- [ ] T063 [US5] Surface per-stack failure reasons through `GET /installs` in `pkg/services/pluginhub/api/install.go` and record install metrics

### Frontend for User Story 5 (separate PR)

- [ ] T064 [P] [US5] Stack auto-provisioning opt-in toggle and fleet install status view in `public/app/features/plugins/hub/ProvisioningPage.tsx` with Jest test

**Checkpoint**: US5 independently testable

---

## Phase 8: User Story 6 - Source control and artifact integrity (Priority: P2)

**Goal**: Hardened downloader and safe unpack; allowed sources per level; air-gap safe.

**Independent Test**: Registered host installs; unregistered/loopback/redirect-to-unlisted hosts refused; `../` zip fails leaving no directory; public entries only from the public distribution source.

> Note: the US2 installer depends on the `sources.Downloader` interface (T068). Implement T065–T072 before T036 completes if both stories are developed together.

### Tests for User Story 6

- [ ] T065 [P] [US6] Downloader tests with `httptest` TLS servers: HTTPS required, resolved-IP blocking at dial time (loopback, link-local, private, DNS rebinding), redirect to non-allowed host refused, each hop re-validated, internal host allowed only when `artifact_source.allow_internal` set, in `pkg/services/pluginhub/sources/downloader_test.go`
- [ ] T066 [P] [US6] Source policy tests (public entries only from public distribution regardless of registrations; private from account store or registered hosts; stored `archive_location` untrusted; assets use same rules) in `pkg/services/pluginhub/sources/policy_test.go`
- [ ] T067 [P] [US6] Unpack tests (path traversal, absolute paths, symlinks escaping, files not in manifest → fail with no leftover directory) in `pkg/services/pluginhub/installer/unpack_test.go`

### Implementation for User Story 6

- [ ] T068 [US6] Implement source registry and policy (`data-model.md` `artifact_source.kind`, `artifact_source.host`, `artifact_source.allow_internal`; `public` kind system-defined and valid only for public entries) in `pkg/services/pluginhub/sources/policy.go`
- [ ] T069 [US6] Implement `sources.Downloader` (HTTPS only, `net.Dialer.Control` IP check, redirects disabled with per-hop re-validation) used for archives, prefetch and manifest-listed assets in `pkg/services/pluginhub/sources/downloader.go`; reuse `pkg/plugins/repo` for the public level
- [ ] T070 [US6] Implement hardened safe unpack (reject `..`, absolute paths, escaping links, files not in signed manifest; extract to temp dir, atomic rename, delete on failure), extending the zip extraction in `pkg/plugins/storage`, called from `pkg/services/pluginhub/installer/unpack.go`
- [ ] T071 [US6] Implement `GET/POST/DELETE /sources` handlers (account admin, 400 invalid host, audit events) in `pkg/services/pluginhub/api/sources.go`
- [ ] T072 [US6] Ensure no outbound plugin content or telemetry when the configured sources are custom/air-gapped in `pkg/services/pluginhub/metrics.go` and `pkg/services/pluginhub/audit.go`, with a test in `pkg/services/pluginhub/airgap_test.go`

### Frontend for User Story 6 (separate PR)

- [ ] T073 [P] [US6] Artifact source admin page in `public/app/features/plugins/hub/SourcesPage.tsx` with Jest test

**Checkpoint**: US6 independently testable

---

## Phase 9: User Story 7 - Audit, observe and revoke (Priority: P3)

**Goal**: Complete audit coverage including denials; revoke blocks installs and updates; telemetry without sensitive content.

**Independent Test**: Perform each action and see an audit event with actor, plugin, version, target stack, outcome; revoke blocks installs; metrics carry only bounded labels.

### Tests for User Story 7

- [ ] T074 [P] [US7] Audit coverage test asserting an event for each of submit, approve, revoke, install, pin, update, keyring change and every denied attempt (SC-008) in `pkg/services/pluginhub/audit_test.go`
- [ ] T075 [P] [US7] Metrics test asserting only `outcome`, `signature_level`, `action` labels and absence of plugin/stack IDs or secrets in `pkg/services/pluginhub/metrics_test.go`

### Implementation for User Story 7

- [ ] T076 [US7] Close audit gaps: ensure all denial paths in `pkg/services/pluginhub/api/` emit events with outcome `denied` and none contain secrets
- [ ] T077 [US7] Finalise adoption metrics (entries published, approvals, installs, update lag, pin coverage) registered once per `contribute/backend/instrumentation.md` in `pkg/services/pluginhub/metrics.go`
- [ ] T078 [US7] Verify revoke precedence end to end (not installable, excluded from updates, flagged on installed stacks, pin does not override) with an integration test in `pkg/services/pluginhub/api/revoke_test.go`

**Checkpoint**: All user stories complete

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T079 [P] User documentation and enablement guide (FR-039) in `docs/sources/administration/plugin-management/plugin-hub.md`, following `docs/AGENTS.md`
- [ ] T080 [P] Playwright flow publish → approve → install in `e2e-playwright/plugin-hub/plugin-hub.spec.ts` (per `frontend-testing-strategy` skill)
- [ ] T081 [P] Cross-account integration test suite exercising every endpoint with another account's IDs expecting indistinguishable 404 (SC-009) in `pkg/services/pluginhub/api/crossaccount_test.go`
- [ ] T082 Run `make gen-go`, `make lint-go`, `pnpm lint`, `pnpm typecheck`, `pnpm i18n-extract`/`make i18n-extract`, and fix findings
- [ ] T083 Run the quickstart.md scenarios and automated commands in `specs/001-plugin-hub/quickstart.md` and record results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (10)**
- Foundational blocks all stories. It includes the keyring retriever and trust-root separation that US1 submit verification needs; US3 adds key lifecycle, admin API, and loader-level guarantees on top.

### User Story Dependencies

- **US1 (P1)**: after Foundational. Uses the keyring retriever (T012); keys are added by direct store access in tests until US3's API exists.
- **US2 (P1)**: after Foundational; needs approved entries (US1 approve) and the downloader interface from US6 (T068–T069, T070). Build those first or stub the interface.
- **US3 (P1)**: after Foundational; independent of US1/US2 for its tests.
- **US4 (P2)**: needs US2 installer and US1 approve.
- **US5 (P2)**: needs US2 installer and US1 approve; shares reconciler package with US4 but separate files.
- **US6 (P2)**: after Foundational; independent. Recommended before US2 completes.
- **US7 (P3)**: after the actions it audits exist (US1–US6).

### Within Each Story

Tests first (must fail), then store/services, then handlers, then frontend (separate PR).

### Parallel Opportunities

- Setup: T002, T003. Foundational: T007, T008, T009, T011, T015, T016 after their prerequisites.
- After Foundational: US1, US3, US6 can proceed in parallel by different developers; then US2; then US4/US5.
- All `[P]` tests within a story; frontend tasks in parallel with backend of other stories once API contracts are stable.

---

## Parallel Example: User Story 1

```bash
Task: "Table tests for submission verification in pkg/services/pluginhub/catalog/submit_test.go"
Task: "Tests for approval rules in pkg/services/pluginhub/catalog/review_test.go"
Task: "Integration HTTP tests in pkg/services/pluginhub/api/entries_test.go"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup → Phase 2 Foundational
2. US1 (submit/approve) with US6's downloader/unpack (T065–T070), then US2 (install) and US3 (keyring admin) — all P1 together form the minimum viable governed install path, since install without verification and source control is unsafe to release
3. Validate with quickstart scenarios 1–3 and 6, then demo behind the toggle

### Incremental Delivery

Backend PR order follows research.md R12: (1) schema/store/submit/list/toggle/RBAC, (2) signing/keyring, (3) downloader/installer, (4) provisioning/templates, (5) reconciler/pinning, (6) audit/metrics. Frontend PRs follow each backend increment. Docs ship with GA.

## Notes

- [P] = different files, no dependency on incomplete tasks
- Every verification failure must leave the running version and plugin directory untouched
- Never log or return credential values; use typed structs without secret fields
- Commit after each task or logical group; frontend and backend in separate PRs
