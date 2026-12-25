---

description: "Task list for Private Plugin Catalog & In-App Provisioning (Plugin Hub)"
---

# Tasks: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Input**: Design documents from `/specs/001-plugin-hub/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md defines a test strategy (acceptance matrices for SC-006, SC-007, SC-008, unit, `TestIntegration*`, RTL) and the repository rules in `AGENTS.md` require tests for new functionality. Test tasks sit next to the code they cover; they are not required to be written first.

**Organization**: Tasks are grouped by user story. Inside each story, backend and frontend tasks are under separate headings because they ship as separate PRs (backend first, per plan.md "Delivery slices").

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 … US8)
- Every task names the file(s) it creates or changes

## Path Conventions

- Backend service: `pkg/services/pluginsintegration/pluginhub/` (abbreviated below as `…/pluginhub/`)
- Migrations: `pkg/services/sqlstore/migrations/pluginhub/`
- Plugin module hooks: `pkg/plugins/` (separate Go module — must not import `pkg/services`)
- Frontend: `public/app/features/plugins/hub/`
- Field constraints are cited as `data-model.md` `Entity.field`, using the entity headings of [data-model.md](./data-model.md). The cited definition is canonical; tasks do not restate it.
- Research decisions are cited as R1 … R13 ([research.md](./research.md)); API shapes are in [contracts/](./contracts/).

## Decisions made while generating tasks

Nobody was available to answer questions; these choices were made here and apply to the whole list.

| # | Decision | Reason |
|---|----------|--------|
| D1 | Test tasks are included. | See **Tests** above. |
| D2 | Signing-key generation and the minimal `GET`/`POST /admin/keys` routes are in Phase 2, not in US7 (P3). | data-model.md requires an active key before any submission is accepted, so US1 (P1) cannot be tested without one. Rotation and retirement stay in US7. |
| D3 | `fetch` and `archive` are in Phase 2. | Both are used by US1 (submission), US3 (install) and US7 (plan slice B3). Phase 2 reads allowed hosts from configuration only; hosts registered through the API are added in US7. |
| D4 | The reconciler is created in US3 with index sync and revocation removal only. Updates and pins are added in US5, auto-provisioning and member sync in US8. | US2 scenario 6 (installed copies stop loading after revocation) needs an installation to exist, so its stack-side effect is delivered and tested in US3. |
| D5 | The approved-index table and the install-lease table are created in US3 and used in-process on the authority; the HTTPS member path is US8. | Lets US1–US7 be validated on a single instance (quickstart "Setup"). |
| D6 | "Notify the stack admin" is implemented as `Installation.state` / `Installation.last_error_code` shown in `GET /stack/installations` and the stack page, plus an audit event. | research R8 defines failure surfacing this way; no separate notification channel is designed. |
| D7 | Private entries are merged into the Browse list in US3 (install needs a place to start from); US6 adds origin and signature labelling for public and private rows and the origin-separation tests. | Keeps US3 testable through the UI without pulling all of US6 forward. |
| D8 | `.specify/memory/constitution.md` is an unfilled template, so it imposes no gates; the `AGENTS.md` rules listed in plan.md "Constitution Check" are applied instead. | Same position as plan.md. |
| D9 | Documentation under `docs/` is not tasked. | spec.md Assumptions: documentation ships with GA and is not specified here. |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, configuration and empty package trees (start of slice B1)

- [X] T001 Add the `pluginHub` feature toggle (experimental, default off, exposed to the frontend) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to regenerate the Go and frontend toggle files
- [X] T002 [P] Add the `[plugin_hub]` settings struct and parser in `pkg/setting/setting_plugin_hub.go` with tests in `pkg/setting/setting_plugin_hub_test.go`, covering every key in contracts/rbac-config-metrics.md "Configuration": refuse a non-`https` `catalog_url`, resolve `stack_id` in the order of R1, parse `allowed_hosts` as exact lower-cased `host[:port]` values, and mark `catalog_token` as a secret setting so settings views and logs redact it
- [X] T003 [P] Add the `[plugin_hub]` section with the defaults and comments from contracts/rbac-config-metrics.md to `conf/defaults.ini` and `conf/sample.ini`
- [X] T004 [P] Create the backend package tree from plan.md "Source Code" with a package doc file each, starting at `pkg/services/pluginsintegration/pluginhub/pluginhub.go` (sub-packages `api`, `fleetapi`, `catalog`, `signing`, `fetch`, `archive`, `install`, `reconcile`, `template`, `adoption`, `audit`, `metrics`, `store`)
- [X] T005 [P] Create the frontend feature folder with shared DTO types for contracts/http-api.md (entry summary, entry detail, review document, installation, error codes) in `public/app/features/plugins/hub/types.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Gate, permissions, audit, metrics, base tables, signing, fetching and archive scanning that every story builds on (slices B1, B2 part, B3)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Backend

- [X] T006 Define domain types, status/kind/source/state enums and the fixed error-code set from contracts/http-api.md "Common behaviour" in `…/pluginhub/models.go`
- [X] T007 Implement `Gate` (toggle `pluginHub` + `licensing.FeatureEnabled("plugin.hub")` + `[plugin_hub] enabled`, R2) and the service interfaces in `…/pluginhub/pluginhub.go`, with a table test using the licensing test double in `…/pluginhub/pluginhub_test.go` (closed in OSS, closed when any one input is off)
- [X] T008 [P] Create the migration entry point `AddMigration` in `pkg/services/sqlstore/migrations/pluginhub/migrations.go` and the `plugin_hub_audit` table in `pkg/services/sqlstore/migrations/pluginhub/audit_mig.go` (data-model.md `Audit Event.actor`, `Audit Event.action`, `Audit Event.outcome`, `Audit Event.reason_code`, `Audit Event.detail`)
- [X] T009 [P] Add the `plugin_hub_signing_key` table in `pkg/services/sqlstore/migrations/pluginhub/signing_key_mig.go` (data-model.md `Signing Key.key_id`, `Signing Key.public_key`, `Signing Key.private_key`, `Signing Key.level`, `Signing Key.state`)
- [X] T010 [P] Add the `plugin_hub_stack` table in `pkg/services/sqlstore/migrations/pluginhub/stack_mig.go` (data-model.md `Stack.stack_id`, `Stack.app_url`, `Stack.token_hash`, `Stack.auto_provision`)
- [ ] T011 Register `pluginhub.AddMigration` in `pkg/services/sqlstore/migrations/migrations.go` and add the new migration IDs to `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` (depends on T008–T010)
- [X] T012 [P] Implement the append-only audit store (insert and list only) and the structured `plugin.hub.audit` log line (R11) in `…/pluginhub/audit/audit.go`, enforcing data-model.md `Audit Event.detail` and the action list of data-model.md `Audit Event.action`; integration test `TestIntegrationPluginHubAudit` in `…/pluginhub/audit/audit_test.go`
- [X] T013 [P] Implement the Prometheus collectors from contracts/rbac-config-metrics.md "Metrics", registered once through the injected registerer with fixed label enumerations per `contribute/backend/instrumentation.md`, in `…/pluginhub/metrics/metrics.go` with a registration test in `…/pluginhub/metrics/metrics_test.go`
- [X] T014 Define actions `plugins.catalog:submit` and `plugins.catalog:curate`, the fixed roles `fixed:plugins.catalog:publisher` and `fixed:plugins.catalog:curator` (curator description text from contracts/rbac-config-metrics.md, FR-003) and an authorize middleware that writes a `refused` audit event on every denial (R5, FR-051) in `…/pluginhub/accesscontrol.go`, with tests in `…/pluginhub/accesscontrol_test.go` (depends on T012)
- [X] T015 Register the two fixed roles next to the existing plugin roles in `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go` and assert in `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol_test.go` that neither is granted to Viewer, Editor or organization Admin (FR-003)
- [X] T016 [P] Implement the signing-key store in `…/pluginhub/store/signing_key.go` (private key encrypted through `secrets.Service`; no method returns ciphertext or plaintext to a DTO; `active → retired` one-way per data-model.md `Signing Key.state`), integration test `TestIntegrationPluginHubSigningKeyStore` in `…/pluginhub/store/signing_key_test.go`
- [X] T017 [P] Implement the stack store and own-stack bootstrap (insert this instance's row from the resolved stack ID and configured root URL, empty credential per data-model.md `Stack.token_hash`) in `…/pluginhub/store/stack.go`, integration test `TestIntegrationPluginHubStackStore` in `…/pluginhub/store/stack_test.go`
- [X] T018 Implement key generation (no import, no export; reject an ID equal to a Grafana key ID per data-model.md `Signing Key.key_id`) and the account keyring (active keys only, closed when the gate is closed) in `…/pluginhub/signing/keys.go` with tests in `…/pluginhub/signing/keys_test.go` (depends on T016)
- [X] T019 [P] Implement the canonical content digest over `{pluginId, version, files}` (data-model.md `Catalog Entry.content_digest`, R3) in `…/pluginhub/signing/digest.go` with tests in `…/pluginhub/signing/digest_test.go` proving it does not change with key or `rootUrls`
- [X] T020 Implement manifest building and clear-signing (manifest v2, `signatureType: "private"`, never `private-glob`, `rootUrls` = exact `Stack.app_url` values from data-model.md, `keyId` of the signing key; private key decrypted only inside the signer) in `…/pluginhub/signing/manifest.go` with tests in `…/pluginhub/signing/manifest_test.go` that verify the output with the existing `pkg/plugins/manager/signature` calculator (depends on T017–T019)
- [X] T021 [P] Implement the location rules checked before any network activity (R4: `https` only, no userinfo, exact host and port after lower-casing and IDNA normalisation, no wildcard/suffix/pattern, IP literal only when registered) and the effective allowed-host provider reading `[plugin_hub] allowed_hosts` in `…/pluginhub/fetch/rules.go`, with a table test in `…/pluginhub/fetch/rules_test.go` (case, port, IDN, suffix look-alikes, userinfo, IP literals)
- [X] T022 Implement the allowlisting fetcher in `…/pluginhub/fetch/fetcher.go`: direct connections only (no proxy env), at most 3 redirects each re-checked with T021, dialer that refuses loopback/link-local/multicast/unspecified addresses and connects to the address it checked, streaming size cap, header and idle timeouts, store credentials attached only to the store host and dropped on cross-host redirect, user-facing errors limited to the fixed codes with upstream detail logged server-side only (FR-020–FR-023), `fetch_refused_total` metric
- [X] T023 Add the SC-008 acceptance matrix in `…/pluginhub/fetch/fetcher_test.go` using `httptest` TLS servers: direct, redirect and asset attempts against a decoy server that must record zero requests; error values carry no status, body, IP or resolver text (depends on T022)
- [X] T024 [P] Implement the pre-extraction zip scan in `…/pluginhub/archive/scan.go` (R6 step 4: file count and unpacked size limits, streamed bounded hashing, every file present in the supplied file map with the same hash, no unlisted file, no absolute or `..` names, symlink targets inside the root and listed; a hashing mode that builds the file map for submission) with tests in `…/pluginhub/archive/scan_test.go` (unlisted file, traversal, symlink escape, bombs by size and by count), `verification_failures_total` metric
- [X] T025 Create the route registration behind the gate (every `/api/plugin-hub` route returns `404` when closed; "A" routes return `404` on a member), the fixed error-body mapper and the uniform `404 {"message": "Not found"}` helper in `…/pluginhub/api/api.go` and `…/pluginhub/api/errors.go`, with tests in `…/pluginhub/api/api_test.go` (depends on T007, T014)
- [X] T026 Implement `GET /admin/keys` (public material only) and `POST /admin/keys` behind `ReqGrafanaAdmin`, audited as `key_add`, in `…/pluginhub/api/admin_keys.go` with tests in `…/pluginhub/api/admin_keys_test.go` asserting no response field ever holds private key material (FR-034) (depends on T018, T025)
- [X] T027 Add the Plugin Hub providers to the Wire set in `pkg/services/pluginsintegration/pluginsintegration.go`, register the service in `pkg/server/wire.go`, and run `make gen-go` to regenerate `pkg/server/wire_gen.go` (depends on T007–T026)

### Frontend

- [X] T028 [P] Add `PluginsCatalogSubmit` and `PluginsCatalogCurate` to `AccessControlAction` in `public/app/types/accessControl.ts`
- [X] T029 [P] Create the RTK Query API slice with base query, tag types and the fixed error-code mapping to translated messages in `public/app/features/plugins/hub/api/pluginHubApi.ts` and register its reducer and middleware in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts`
- [X] T030 [P] Implement the frontend gate (`config.featureToggles.pluginHub` and `config.licenseInfo.enabledFeatures['plugin.hub']`) and permission helpers (submit, curate, install, server admin) in `public/app/features/plugins/hub/permissions.ts` with tests in `public/app/features/plugins/hub/permissions.test.ts`
- [X] T031 Declare the five routes from contracts/rbac-config-metrics.md "Frontend" (lazy pages, hidden when the gate is closed) in `public/app/features/plugins/hub/routes.tsx` and include them in `public/app/routes/routes.tsx` (depends on T030)
- [X] T032 Add a gated "Plugin Hub" child item under the Plugins node in `pkg/services/navtree/navtreeimpl/admin.go`, visible only when the gate is open and the user holds submit, curate or install, with a test in `pkg/services/navtree/navtreeimpl/navtree_test.go` (backend PR; depends on T007, T014)

**Checkpoint**: Gate, roles, audit, signing, fetch and archive are in place; with the toggle off nothing is reachable. User stories can start.

---

## Phase 3: User Story 1 - Submit an internal plugin for review (Priority: P1) 🎯 MVP

**Goal**: An author with only the submit permission submits a build from a permitted host; it is fetched, hashed, signed and stored as `submitted`, and the author can see their own submissions.

**Independent Test**: quickstart.md scenario 1 — submit returns `201` / `submitted` with file list and hashes; caller-supplied status is ignored; four forbidden locations return `source_not_permitted` with no request made; core ID returns `identifier_reserved`; repeat returns `duplicate_version`; a viewer gets `403` and a `refused` audit event.

### Backend (slice B4, submit half)

- [X] T033 [P] [US1] Add the `plugin_hub_entry` table (unique `(plugin_id, version)`) in `pkg/services/sqlstore/migrations/pluginhub/entry_mig.go` and its migration IDs in `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` — data-model.md `Catalog Entry.uid`, `Catalog Entry.plugin_id`, `Catalog Entry.version`, `Catalog Entry.kind`, `Catalog Entry.origin`, `Catalog Entry.signature_level`, `Catalog Entry.archive_url`, `Catalog Entry.archive_sha256`, `Catalog Entry.content_digest`, `Catalog Entry.files`, `Catalog Entry.assets`, `Catalog Entry.plugin_json`, `Catalog Entry.has_backend`, `Catalog Entry.requested_permissions`, `Catalog Entry.status`, `Catalog Entry.status_reason`, `Catalog Entry.submitted_by`, `Catalog Entry.submitted_at`, `Catalog Entry.decided_by`, `Catalog Entry.approved_at`, `Catalog Entry.revoked_at`, `Catalog Entry.has_template`
- [X] T034 [P] [US1] Add the `plugin_hub_entry_signature` table (unique `(entry_uid, key_id)`) in `pkg/services/sqlstore/migrations/pluginhub/entry_signature_mig.go` — data-model.md `Entry Signature.entry_uid`, `Entry Signature.key_id`, `Entry Signature.manifest`, `Entry Signature.root_urls_hash`
- [X] T035 [US1] Implement the entry store in `…/pluginhub/store/entry.go`: insert, get, list by status/submitter, insert/get signatures; no update method for any column other than those data-model.md "Catalog Entry — Rules" allows (FR-009); a unique violation maps to `duplicate_version`. Integration test `TestIntegrationPluginHubEntryStore` in `…/pluginhub/store/entry_test.go` (depends on T033, T034)
- [X] T036 [P] [US1] Implement the identifier reservation check (core plugins, installed non-private plugins, and the public catalog through the existing grafana.com client when `public_catalog_check` is true, failing closed when it is enabled and unreachable; R10, FR-011, data-model.md `Catalog Entry.plugin_id`) in `…/pluginhub/catalog/reserved.go` with tests in `…/pluginhub/catalog/reserved_test.go`
- [X] T037 [US1] Implement `catalog.Submit` in `…/pluginhub/catalog/submit.go` in the processing order of contracts/http-api.md "`POST /entries` request" (body validation → location rules → reserved ID → duplicate → fetch archive and declared assets → limits → hash files → `plugin.json` ID/version equals the request → derive `Catalog Entry.has_backend` and `Catalog Entry.requested_permissions` → sign → store); system-set values per data-model.md `Catalog Entry.status`, `Catalog Entry.submitted_by`, `Catalog Entry.signature_level`, `Catalog Entry.origin`, `Catalog Entry.kind`; refuse when no active key exists (data-model.md `Signing Key.state`); a refusal stores nothing but an audit event; `entries_submitted_total` metric (depends on T020, T022, T024, T035, T036)
- [X] T038 [US1] Add submit tests in `…/pluginhub/catalog/submit_test.go`: caller-supplied `status`/`submittedBy`/`decidedBy`/`signatureLevel`/`origin` ignored; disallowed host, `http`, userinfo and suffix look-alike refused with zero requests to a decoy; undeclared asset never fetched and asset hash mismatch refused (FR-024); archive `plugin.json` ID or version mismatch refused; oversized archive refused; duplicate refused; every refusal audited
- [X] T039 [P] [US1] Implement the summary and detail DTOs and the visibility projection (data-model.md "Derived views": summary for signed-in users on approved entries only; detail for the submitter of the entry, curators, `plugins:install` holders and server admins; everything else `404`; FR-012, FR-013) in `…/pluginhub/api/dto.go` with a per-role projection table test in `…/pluginhub/api/dto_test.go`
- [X] T040 [US1] Implement `POST /entries` (requires `plugins.catalog:submit`), `GET /entries` (with `?status=` and `?mine=true` rules) and `GET /entries/{uid}` in `…/pluginhub/api/entries.go` with tests in `…/pluginhub/api/entries_test.go`, including: no `PUT`/`PATCH`/`DELETE` route exists on entries, a user without submit gets `403` plus a `refused` audit event, and a non-approved entry is `404` for an unrelated user (depends on T037, T039)

### Frontend (slice F1, submit half)

- [X] T041 [P] [US1] Add `submitEntry`, `listEntries` and `getEntry` endpoints to `public/app/features/plugins/hub/api/pluginHubApi.ts`
- [X] T042 [P] [US1] Build `SubmitForm` (plugin ID, version, archive URL, declared assets; no status or signature inputs; translated messages for the fixed error codes) in `public/app/features/plugins/hub/components/SubmitForm.tsx` with RTL tests in `public/app/features/plugins/hub/components/SubmitForm.test.tsx`
- [X] T043 [US1] Build `SubmissionsPage` ("my submissions" with status, rendered as text nodes only; submit action hidden without the submit permission) in `public/app/features/plugins/hub/pages/SubmissionsPage.tsx` with RTL tests in `public/app/features/plugins/hub/pages/SubmissionsPage.test.tsx` (depends on T041, T042)

**Checkpoint**: A build can be submitted and seen as `submitted`; nothing is installable yet.

---

## Phase 4: User Story 2 - Review and approve a submission (Priority: P1)

**Goal**: A curator sees what they are approving (manifest summary, files, backend flag, requested permissions, artifact source, diff against the previous approved version) and approves, declines or revokes; the submitter can never approve their own entry.

**Independent Test**: quickstart.md scenario 2 — submitter with the curator role gets `403 self_approval`; review shows the backend flag before the approve action and "no previous approved version" for a first version; a hostile `plugin.json` name is shown literally; approve sets `approved` and `decidedBy`; a second version shows a diff; concurrent approve and revoke yield exactly one success and one `409`.

### Backend (slice B4, decision half)

- [X] T044 [US2] Add conditional status-transition methods (`UPDATE … WHERE status = <from>`, reporting whether a row changed) to `…/pluginhub/store/entry.go` for the three transitions of data-model.md `Catalog Entry.status`, writing only `Catalog Entry.status_reason`, `Catalog Entry.decided_by`, `Catalog Entry.approved_at` and `Catalog Entry.revoked_at`; extend `…/pluginhub/store/entry_test.go` with a concurrent approve/revoke test proving exactly one winner
- [X] T045 [US2] Implement `Approve`, `Decline` and `Revoke` in `…/pluginhub/catalog/decide.go`: self-approval refused after the permission check and for Grafana Admins too (FR-004, data-model.md `Catalog Entry.submitted_by`); reason required for decline and revoke; revoking one's own entry allowed; `409` when the entry is not in the source status; audit event per outcome; `entry_decisions_total` metric; tests in `…/pluginhub/catalog/decide_test.go` (depends on T044)
- [X] T046 [P] [US2] Implement the review document in `…/pluginhub/catalog/review.go` per contracts/http-api.md "Review document": flags (`hasBackend`, `elevatedPermissions`), `canApprove` / `cannotApproveReason`, `previous`, and the file and permission diff against the most recently approved entry of the same plugin ID, with `previous: null` and no `diff` for a first version; tests in `…/pluginhub/catalog/review_test.go`
- [X] T047 [US2] Implement `GET /entries/{uid}/review`, `POST /entries/{uid}/approve`, `/decline` and `/revoke` (all require `plugins.catalog:curate`) in `…/pluginhub/api/review.go` with tests in `…/pluginhub/api/review_test.go`: non-curator gets `403` plus a `refused` audit event, `403 self_approval`, `409` on wrong status, missing reason rejected (depends on T045, T046)

### Frontend (slice F1, review half)

- [X] T048 [P] [US2] Add `getReview`, `approveEntry`, `declineEntry` and `revokeEntry` endpoints with cache invalidation to `public/app/features/plugins/hub/api/pluginHubApi.ts`
- [X] T049 [P] [US2] Build `HighTrustFlags` (backend component and elevated-permission warnings) in `public/app/features/plugins/hub/components/HighTrustFlags.tsx` with RTL tests in `public/app/features/plugins/hub/components/HighTrustFlags.test.tsx`
- [X] T050 [P] [US2] Build `ReviewSummary` and `FileList` (manifest summary, artifact host, requested permissions, file hashes — text nodes only, no `dangerouslySetInnerHTML`, no markdown, no `href` built from submission data; R13, FR-015) in `public/app/features/plugins/hub/components/ReviewSummary.tsx` and `public/app/features/plugins/hub/components/FileList.tsx`
- [X] T051 [P] [US2] Build `VersionDiff` (files and permissions added/removed/changed; explicit "no previous approved version" state instead of an empty diff) in `public/app/features/plugins/hub/components/VersionDiff.tsx` with RTL tests in `public/app/features/plugins/hub/components/VersionDiff.test.tsx`
- [X] T052 [US2] Build `ReviewQueuePage` (submitted entries; hidden without curate) in `public/app/features/plugins/hub/pages/ReviewQueuePage.tsx` with RTL tests in `public/app/features/plugins/hub/pages/ReviewQueuePage.test.tsx` (depends on T048)
- [X] T053 [US2] Build `ReviewEntryPage` in `public/app/features/plugins/hub/pages/ReviewEntryPage.tsx`: `HighTrustFlags` rendered before the approve action, approve disabled with the reason when `canApprove` is false, decline and revoke dialogs requiring a reason; RTL tests in `public/app/features/plugins/hub/pages/ReviewEntryPage.test.tsx` covering flag order, self-approval state and inert rendering of `<img src=x onerror=alert(1)>` as literal text (depends on T048–T051)

**Checkpoint**: Entries move `submitted → approved | revoked`; approved entries are ready to install.

---

## Phase 5: User Story 3 - Install an approved plugin into a stack (Priority: P1)

**Goal**: A stack admin installs an approved entry in one action; exactly the reviewed build is fetched, scanned, staged, verified and only then loaded. Anything unsigned, altered, wrongly keyed or without an approved entry never loads.

**Independent Test**: quickstart.md scenario 3 — install succeeds and the plugin loads with signature "private"; `submitted`/`revoked` entries return `409 not_approved`; a modified archive returns `artifact_mismatch` with no files left and an `integrity_mismatch` audit event; a copied directory without an approved entry fails with `not_approved`; an edited file gives `modified`; a user without `plugins:install` gets `403`. Then revoke an installed entry and observe it unload at the next reconciliation.

### Backend — `pkg/plugins` hooks (slice B2)

- [X] T054 [US3] Extend `KeyRetriever` to report key origin (`grafana` or `account`) and add the approval-checker interface in `pkg/plugins/ifaces.go`; carry the verifying key ID and origin on `Signature` in `pkg/plugins/models.go` (interfaces only — no import of `pkg/services`)
- [X] T055 [US3] Add the key-origin binding to `validateManifest` in `pkg/plugins/manager/signature/manifest.go` (R3: an account key is accepted only for `signatureType == "private"`; a Grafana key behaves exactly as today; a manifest `keyId` only selects among already trusted keys) with new cases in `pkg/plugins/manager/signature/manifest_test.go`, including a Grafana-signed `private` fixture that still verifies (FR-054) (depends on T054)
- [X] T056 [US3] Add the approval-binding validation step (no-op unless an account key verified; otherwise requires the checker to confirm plugin ID, version and content digest; fails closed on checker error) in `pkg/plugins/manager/pipeline/validation/steps.go` with tests in `pkg/plugins/manager/pipeline/validation/steps_test.go` (depends on T054)
- [X] T057 [US3] Add a strict add-from-verified-archive entry point to `pkg/plugins/manager/installer.go` that fails (not logs) on plugin ID or version mismatch, runs a caller-supplied preflight against the staging directory, and swaps only after it passes so the previous version keeps running on failure (R6 steps 5–8, F2, F9); tests in `pkg/plugins/manager/installer_test.go`

### Backend — stack side (slices B2, B5, start of B7)

- [X] T058 [P] [US3] Add the `plugin_hub_installation` table in `pkg/services/sqlstore/migrations/pluginhub/installation_mig.go` — data-model.md `Installation.plugin_id`, `Installation.entry_uid`, `Installation.version`, `Installation.source`, `Installation.manifest_key_id`, `Installation.state`, `Installation.last_error_code`, `Installation.installed_by`
- [X] T059 [P] [US3] Add the `plugin_hub_approved_index` table in `pkg/services/sqlstore/migrations/pluginhub/approved_index_mig.go` — data-model.md `Approved Index.entry_uid`, `Approved Index.plugin_id`, `Approved Index.version`, `Approved Index.content_digest`, `Approved Index.archive_sha256`, `Approved Index.has_template`, `Approved Index.synced_at`
- [X] T060 [P] [US3] Add the `plugin_hub_install_lease` table in `pkg/services/sqlstore/migrations/pluginhub/install_lease_mig.go` — data-model.md `Install Lease.stack_id`, `Install Lease.entry_uid`, `Install Lease.expires_at`
- [ ] T061 [US3] Append the IDs of the migrations from T058–T060 to `pkg/services/sqlstore/migrations/testdata/migration_ids.txt`
- [X] T062 [P] [US3] Implement the installation store in `…/pluginhub/store/installation.go` with integration test `TestIntegrationPluginHubInstallationStore` in `…/pluginhub/store/installation_test.go` (one row per plugin per data-model.md `Installation.plugin_id`; `Installation.last_error_code` limited to the fixed error set)
- [X] T063 [P] [US3] Implement the approved-index store in `…/pluginhub/store/approved_index.go` (authority: read through `plugin_hub_entry` where status is approved; member: atomic replace per data-model.md "Approved Index") with integration test `TestIntegrationPluginHubApprovedIndex` in `…/pluginhub/store/approved_index_test.go`
- [X] T064 [P] [US3] Implement the lease store in `…/pluginhub/store/lease.go`: acquire only while unexpired rows are below `max_concurrent_installs` (data-model.md `Install Lease.expires_at`, FR-027), release, 15-minute TTL (R12); integration test `TestIntegrationPluginHubLeaseStore` in `…/pluginhub/store/lease_test.go` plus a `testing/synctest` expiry test (no sleeps)
- [X] T065 [US3] Define `catalog.Client` (sync, acquire lease, release lease, report, adopt — mirroring contracts/fleet-sync-api.md) in `…/pluginhub/catalog/client.go` and its in-process authority implementation in `…/pluginhub/catalog/client_local.go`: a lease is issued only for an approved entry (`not_approved` otherwise) and returns the manifest signed by an active key whose `rootUrls` include the caller's `Stack.app_url`; tests in `…/pluginhub/catalog/client_local_test.go` (depends on T063, T064)
- [X] T066 [US3] Implement the approval checker (lookup in the approved index by plugin ID, version and content digest; error when the index is unreadable or the gate is closed) in `…/pluginhub/install/approval.go` with tests in `…/pluginhub/install/approval_test.go` (depends on T056, T063)
- [X] T067 [US3] Make the key retriever consult the account keyring last (after Grafana static and dynamic keys, only when the gate is open, reporting origin `account`) in `pkg/services/pluginsintegration/keyretriever/retriever.go` with tests in `pkg/services/pluginsintegration/keyretriever/retriever_test.go` proving an account key can never shadow a Grafana key ID (depends on T018, T054)
- [X] T068 [US3] Add the approval step to the validation stage in `pkg/services/pluginsintegration/pipeline/pipeline.go`, wire the checker and keyring in `pkg/services/pluginsintegration/pluginsintegration.go`, and run `make gen-go` (depends on T056, T066, T067)
- [X] T069 [US3] Implement the stack installer in `…/pluginhub/install/installer.go` following R6 steps 1–9 without the template step: resolve from the approved index → lease → fetch (archive SHA-256 must equal data-model.md `Catalog Entry.archive_sha256`) → scan against the signed file map → extract to staging with `storage.FS`, add declared assets, write the stored `MANIFEST.txt` (a `MANIFEST.txt` inside the archive is never used) → ID/version equal the entry, target not a core plugin or a plugin of another origin (FR-026) → preflight signature and approval on staging → swap and load → record installation → release lease; on any failure remove staging, keep the previous version, write an audit event (`integrity_mismatch` for hash failures) and set `Installation.last_error_code`; `installs_total` and `install_duration_seconds` metrics (depends on T022, T024, T057, T062, T065, T066)
- [X] T070 [US3] Add installer tests in `…/pluginhub/install/installer_test.go`: happy path; altered archive leaves no files; unlisted file, traversal entry and escaping link; ID and version mismatch; lease refused (`install_capacity`); failed update keeps the old version loaded
- [X] T071 [US3] Add the SC-006 acceptance matrix in `…/pluginhub/install/acceptance_test.go`: unsigned, altered after review, untrusted key, wrong-level key (account key on a non-`private` manifest), wrong root URL (including partial and look-alike matches), and valid account signature without an approved entry — each refused and never loaded (depends on T055, T068, T069)
- [X] T072 [US3] Implement `GET /stack`, `GET /stack/installations`, `POST /stack/installations` (body `{entryUid}` only; any URL or extra field ignored; FR-019) and `DELETE /stack/installations/{pluginId}` requiring `plugins:install` on the receiving stack in `…/pluginhub/api/stack.go` with tests in `…/pluginhub/api/stack_test.go`: `403` without the permission, `404` for unknown or not-visible UIDs, `409 not_approved`, `409` when already installed at that version, `429 install_capacity`, no route accepts a target stack (FR-005) (depends on T069)
- [X] T073 [P] [US3] Refuse `POST /api/plugins/{pluginId}/install` and `/uninstall` with `409` when the plugin ID has a Plugin Hub installation and the gate is open, in `pkg/api/plugins.go` with tests in `pkg/api/plugins_test.go` (unchanged behaviour with the gate closed; FR-045, FR-054)
- [X] T074 [US3] Create the reconciler background service in `…/pluginhub/reconcile/reconcile.go`: `IsDisabled` from the gate, `reconcile_interval` with jitter under a `serverlock`, immediate run on the authority's own stack after an approval, and per run: sync the approved index and keyring → unload and remove Plugin Hub installations whose entry is revoked or no longer verifies, setting data-model.md `Installation.state` and writing an audit event (FR-017, D6) → refresh re-signed manifests on disk; errors isolated per plugin; `reconcile_duration_seconds` metric (depends on T065, T069)
- [X] T075 [US3] Add reconciler tests using `testing/synctest` in `…/pluginhub/reconcile/reconcile_test.go`: revoked entry unloads at the next run and its data sources remain; authority unreachable keeps the last index and performs no installs; no index ever synced means privately signed plugins do not load; gate closed means the service does not run

### Frontend (slice F2, install part)

- [X] T076 [P] [US3] Add `getStack`, `listInstallations`, `installEntry` and `uninstallPlugin` endpoints to `public/app/features/plugins/hub/api/pluginHubApi.ts`
- [X] T077 [US3] Merge approved private entries into the Browse list client-side (R10) in `public/app/features/plugins/admin/pages/Browse.tsx` and `public/app/features/plugins/admin/helpers.ts`, only when the gate is open, with tests in `public/app/features/plugins/admin/pages/Browse.test.tsx` showing the list is unchanged with the gate closed (depends on T076)
- [X] T078 [US3] Add the private install and uninstall control (sends `entryUid` only; hidden without `plugins:install`; fixed error codes mapped to messages) in `public/app/features/plugins/admin/components/InstallControls/PrivateInstallControls.tsx` and use it from `public/app/features/plugins/admin/pages/PluginDetails.tsx`, with RTL tests in `public/app/features/plugins/admin/components/InstallControls/PrivateInstallControls.test.tsx` (depends on T076)

**Checkpoint**: MVP lifecycle complete on a single instance — submit → approve → install → revoke.

---

## Phase 6: User Story 4 - Install a data-source plugin pre-configured (Priority: P2)

**Goal**: A submission can carry a shared configuration template; installing creates a ready-to-use data source. Secret values are write-only for every role, cannot be redirected to another destination, and are destroyed on decline or revoke.

**Independent Test**: quickstart.md scenario 4 — install creates a working data source; every role sees secret field names with `true` and never values in list, detail, review, audit and the data source; the server log has no match for the secret; changing the URL returns `409 template_locked`; detach clears secrets and unlocks; revoke deletes secret rows and clears bound data-source secrets at the next reconciliation.

### Backend (slice B6)

- [X] T079 [P] [US4] Add the `plugin_hub_template` and `plugin_hub_template_secret` tables (unique `(entry_uid, field_name)`) in `pkg/services/sqlstore/migrations/pluginhub/template_mig.go` — data-model.md `Shared Configuration Template.entry_uid`, `Shared Configuration Template.ds_name`, `Shared Configuration Template.ds_type`, `Shared Configuration Template.url`, `Shared Configuration Template.access`, `Shared Configuration Template.json_data`, `Shared Configuration Template.secret_field_names`, `Shared Configuration Template.field_name`, `Shared Configuration Template.value`
- [X] T080 [P] [US4] Add the `plugin_hub_template_datasource` table in `pkg/services/sqlstore/migrations/pluginhub/template_datasource_mig.go` — data-model.md `Template Binding.org_id`, `Template Binding.datasource_uid`, `Template Binding.entry_uid`, `Template Binding.locked`, `Template Binding.secret_field_names`
- [ ] T081 [US4] Append the IDs of the migrations from T079 and T080 to `pkg/services/sqlstore/migrations/testdata/migration_ids.txt`
- [X] T082 [P] [US4] Implement the template store in `…/pluginhub/store/template.go`: insert with the entry in one transaction, read non-secret settings and field names, decrypt secrets through a single method used only by lease issuing, delete secret rows keeping `Shared Configuration Template.secret_field_names`; no update method (FR-009); integration test `TestIntegrationPluginHubTemplateStore` in `…/pluginhub/store/template_test.go`
- [X] T083 [P] [US4] Implement the template-binding store in `…/pluginhub/store/template_binding.go` with integration test `TestIntegrationPluginHubTemplateBindingStore` in `…/pluginhub/store/template_binding_test.go`
- [X] T084 [US4] Implement template validation and secret intake in `…/pluginhub/template/template.go`: type equals the plugin ID (data-model.md `Shared Configuration Template.ds_type`), `jsonData` keys and secret field names disjoint (data-model.md `Shared Configuration Template.json_data`), secret values encrypted with `secrets.Service` before anything is logged or persisted (R7, FR-038); tests in `…/pluginhub/template/template_test.go` (depends on T082)
- [X] T085 [US4] Accept `template` in `POST /entries`: encrypt `secureJsonData` in the handler in `…/pluginhub/api/entries.go`, store the template with the entry and set data-model.md `Catalog Entry.has_template` in `…/pluginhub/catalog/submit.go` (depends on T084)
- [X] T086 [US4] Add template non-secret settings and `secureFields: {name: true}` to the entry detail DTO in `…/pluginhub/api/dto.go` (visible to curate and install holders and the submitter; FR-039) and the `templateFields` diff (`added`, `removed`, `secureAdded`, `secureRemoved`) to `…/pluginhub/catalog/review.go`, with tests in `…/pluginhub/catalog/review_test.go`
- [X] T087 [US4] Delete template secret rows in the same transaction as the `→ revoked` transition (decline and revoke) in `…/pluginhub/catalog/decide.go` and `…/pluginhub/store/entry.go` (FR-041), with a test in `…/pluginhub/catalog/decide_test.go` that also covers rollback when the transition loses the race (depends on T082)
- [X] T088 [US4] Return the template (with decrypted `secureJsonData`) and the artifact-store credential only inside the lease document for an approved entry in `…/pluginhub/catalog/client_local.go`, never logged or persisted (contracts/fleet-sync-api.md "Lease document")
- [X] T089 [US4] Implement template application in `…/pluginhub/template/apply.go`: create the data source in the installing user's organization (`auto_provision_org_id` for system installs) with default permissions, write secrets straight into the data source's encrypted secure JSON, record the binding with data-model.md `Template Binding.locked`; call it as R6 step 9 from `…/pluginhub/install/installer.go`; tests in `…/pluginhub/template/apply_test.go` (depends on T083, T088)
- [X] T090 [US4] Add an update-guard hook to the data source service in `pkg/services/datasources/service/datasource.go` (interface in `pkg/services/datasources/datasources.go`, no-op when unset) and implement the Plugin Hub guard in `…/pluginhub/template/guard.go`: refuse changes to the settings in data-model.md `Template Binding.locked` with code `template_locked` while template-supplied secrets are present, on every update path (HTTP API, provisioning files, Kubernetes-style API); delete the binding when the data source is deleted; tests `TestPluginHubTemplateGuard` in `pkg/services/datasources/service/pluginhub_guard_test.go` and `…/pluginhub/template/guard_test.go` (depends on T083)
- [X] T091 [US4] Implement detach (clear every template-supplied secret, remove the binding, audit `template_detach`) in `…/pluginhub/template/detach.go` and `POST /stack/datasources/{uid}/detach-template` requiring `datasources:write` on that data source in `…/pluginhub/api/stack.go`, with tests in `…/pluginhub/template/detach_test.go` (depends on T090)
- [X] T092 [US4] Extend `…/pluginhub/reconcile/reconcile.go` to clear template-supplied secrets from bound data sources of revoked entries, with a `testing/synctest` case in `…/pluginhub/reconcile/reconcile_test.go` (depends on T089)
- [X] T093 [US4] Add the SC-007 acceptance test in `…/pluginhub/api/secrets_acceptance_test.go`: submit a template with known secret values, then serialize every DTO (list, detail, review, diff, installations, audit list), every audit row and the captured log output for each role and assert the values never appear (depends on T085–T092)

### Frontend (slice F2, template part)

- [X] T094 [P] [US4] Build `TemplateFields` (non-secret settings as text; secret fields shown by name as "set", never a value or a reveal control) in `public/app/features/plugins/hub/components/TemplateFields.tsx` with RTL tests in `public/app/features/plugins/hub/components/TemplateFields.test.tsx`
- [X] T095 [US4] Add the template section to `public/app/features/plugins/hub/components/SubmitForm.tsx` (secret inputs write-only and cleared after submit) and extend `public/app/features/plugins/hub/components/SubmitForm.test.tsx`
- [X] T096 [US4] Show `TemplateFields` and the template field-name diff on `public/app/features/plugins/hub/pages/ReviewEntryPage.tsx` and `public/app/features/plugins/hub/components/VersionDiff.tsx`, and the "will be configured for you" preview before install in `public/app/features/plugins/admin/components/InstallControls/PrivateInstallControls.tsx` (depends on T094)
- [X] T097 [US4] Add the `detachTemplate` endpoint to `public/app/features/plugins/hub/api/pluginHubApi.ts`, and a template-locked notice with a detach action (confirmation stating that the shared credentials will be cleared) in `public/app/features/plugins/hub/components/TemplateLockNotice.tsx`, rendered from `public/app/features/datasources/components/EditDataSource.tsx` when the gate is open; RTL tests in `public/app/features/plugins/hub/components/TemplateLockNotice.test.tsx`

**Checkpoint**: One install action yields a configured data source; no view returns a credential value.

---

## Phase 7: User Story 5 - Keep plugins current and pin where change is controlled (Priority: P2)

**Goal**: Unpinned installations move to the newest eligible approved version automatically; pinned ones stay put; a failed update leaves the previous version running; a pin never keeps a revoked version loaded.

**Independent Test**: quickstart.md scenario 5 — approve 1.5.0 and an unpinned stack moves within one reconcile interval; pin holds while 1.6.0 is approved and unpin releases it; 2.0.0 is skipped until `allowMajorUpdates` is set; a broken 1.7.0 archive leaves 1.6.0 running with `lastErrorCode` and a failed `update` audit event; revoking a pinned version unloads it and flags the pin stale.

### Backend (slice B7, update and pin part)

- [ ] T098 [P] [US5] Add the `plugin_hub_pin` table in `pkg/services/sqlstore/migrations/pluginhub/pin_mig.go` and its ID in `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` — data-model.md `Pin.plugin_id`, `Pin.version`, `Pin.entry_uid`, `Pin.stale`, `Pin.pinned_by`
- [X] T099 [P] [US5] Implement the pin store in `…/pluginhub/store/pin.go` with integration test `TestIntegrationPluginHubPinStore` in `…/pluginhub/store/pin_test.go`
- [X] T100 [P] [US5] Implement the account-policy and stack-setting accessors over `kvstore` namespace `plugin.hub` in `…/pluginhub/store/settings.go` — data-model.md `Account Policy.allow_major_updates` and `Stack Setting.auto_provision` — with tests in `…/pluginhub/store/settings_test.go`
- [X] T101 [P] [US5] Implement `GET` and `PUT /admin/policy` (server admin, audited as `policy_set`) in `…/pluginhub/api/admin_policy.go` with tests in `…/pluginhub/api/admin_policy_test.go`, and include `policy.allowMajorUpdates` in the sync result of `…/pluginhub/catalog/client_local.go` (depends on T100)
- [X] T102 [US5] Implement update-target selection as a pure function in `…/pluginhub/reconcile/update.go` (R8: highest approved, non-revoked version greater than the installed one, same origin, same major unless data-model.md `Account Policy.allow_major_updates`; never a downgrade; pinned plugins skipped) with a table test in `…/pluginhub/reconcile/update_test.go` covering pin, major, downgrade, submitted, revoked and origin cases (FR-042–FR-045)
- [X] T103 [US5] Add the update step to `…/pluginhub/reconcile/reconcile.go` through the installer with source `update` (data-model.md `Installation.source`): on failure the installed version keeps running, `Installation.last_error_code` is set and a failed `update` audit event is written (FR-046); `update_lag_seconds` and `installations` metrics; `testing/synctest` cases in `…/pluginhub/reconcile/reconcile_test.go` (depends on T102)
- [X] T104 [US5] Make revocation removal ignore pins and flag the pin per data-model.md `Pin.stale` (row kept, FR-047) in `…/pluginhub/reconcile/reconcile.go`, with a `testing/synctest` case in `…/pluginhub/reconcile/reconcile_test.go` (depends on T099)
- [X] T105 [US5] Implement `PUT` and `DELETE /stack/installations/{pluginId}/pin` requiring `plugins:install` in `…/pluginhub/api/stack.go`: body `{version}` only, the version must be an approved entry (data-model.md `Pin.version`), install it when it is not the installed one; make a manual install of a version lower than the installed one set a pin to it; add `pinnedVersion` and `availableUpdate` to `GET /stack/installations`; audit `pin` and `unpin` including refusals; tests in `…/pluginhub/api/stack_test.go` (depends on T099, T102)

### Frontend (slice F3, update and pin part)

- [X] T106 [P] [US5] Add `pinPlugin`, `unpinPlugin`, `getPolicy` and `setPolicy` endpoints to `public/app/features/plugins/hub/api/pluginHubApi.ts`
- [X] T107 [P] [US5] Build `PinControl` (pick an approved version, pin, unpin, stale-pin warning; hidden without `plugins:install`) in `public/app/features/plugins/hub/components/PinControl.tsx` with RTL tests in `public/app/features/plugins/hub/components/PinControl.test.tsx`
- [X] T108 [US5] Build `StackPage` (installations with version, state, pinned version, available update and last failure as translated messages) in `public/app/features/plugins/hub/pages/StackPage.tsx` with RTL tests in `public/app/features/plugins/hub/pages/StackPage.test.tsx` (depends on T106, T107)

**Checkpoint**: Updates, pins and failure surfacing work on a single stack.

---

## Phase 8: User Story 6 - One catalog for public and private plugins (Priority: P3)

**Goal**: Public and private plugins appear in one list, each labelled with origin and signature level; the public path is untouched and neither kind can pose as the other.

**Independent Test**: quickstart.md scenario 6 — `/plugins` shows both kinds with origin and signature badges; a public plugin installs from grafana.com exactly as before; `POST /api/plugins/<private id>/install` returns `409`.

### Backend

- [X] T109 [P] [US6] Add origin-separation tests in `…/pluginhub/install/origin_test.go`: a Grafana-signed manifest never satisfies a private entry, an account key never validates a non-`private` manifest, the installer refuses a target that is an installed public or core plugin, update selection never changes origin, and submission of a public-catalog ID is refused (FR-029–FR-031, FR-045, US6 scenarios 3 and 4)
- [X] T110 [P] [US6] Add a regression test in `pkg/plugins/repo/service_test.go` (or the existing public-install test file in `pkg/plugins/repo/`) asserting that the public install path does not use the Plugin Hub fetcher or allowed-host list and is unchanged with the gate open (FR-050, FR-054)

### Frontend (slice F2, catalog part)

- [X] T111 [P] [US6] Build `OriginBadge` (origin `public` / `private` plus signature level, text only) in `public/app/features/plugins/hub/components/OriginBadge.tsx` with RTL tests in `public/app/features/plugins/hub/components/OriginBadge.test.tsx`
- [X] T112 [US6] Show `OriginBadge` on every row in `public/app/features/plugins/admin/components/PluginListItemBadges.tsx` and on the details header in `public/app/features/plugins/admin/components/PluginDetailsHeaderSignature.tsx` when the gate is open; extend `public/app/features/plugins/admin/components/PluginListItemBadges.test.tsx` (depends on T111)
- [X] T113 [US6] Keep public and private rows distinct in the merge in `public/app/features/plugins/admin/helpers.ts` (a private entry never replaces or hides a public row with the same ID; public rows keep the existing install and update controls) with tests in `public/app/features/plugins/admin/helpers.test.ts`

**Checkpoint**: One list, clearly labelled; public behaviour unchanged.

---

## Phase 9: User Story 7 - Manage account trust settings (Priority: P3)

**Goal**: An account admin (server admin on the authority) rotates signing keys with overlap and a retirement impact warning, registers artifact hosts and the artifact store, and adopts specific legacy builds of designated internal plugins. Nobody else can change or read these settings, and private key material is never retrievable.

**Independent Test**: quickstart.md scenario 7 — a curator gets `403` on every `/admin/*` route; a `302` to a host that is not allowed fails and that host receives nothing; after adding a second key and re-signing, retiring the first keeps refreshed installations loading while a copy with only the old manifest stops verifying; a designated unsigned build does not load until adopted, and a modified copy does not load after; `GET /admin/keys` returns public keys only.

### Backend (slice B9)

- [X] T114 [P] [US7] Add the `plugin_hub_allowed_host` table in `pkg/services/sqlstore/migrations/pluginhub/allowed_host_mig.go` — data-model.md `Permitted Artifact Host.host`, `Permitted Artifact Host.is_artifact_store`, `Permitted Artifact Host.auth_type`, `Permitted Artifact Host.auth_user`, `Permitted Artifact Host.auth_secret`
- [X] T115 [P] [US7] Add the `plugin_hub_internal_plugin` table in `pkg/services/sqlstore/migrations/pluginhub/internal_plugin_mig.go` — data-model.md `Internal Plugin Designation.plugin_id`
- [X] T116 [P] [US7] Add the `plugin_hub_stack_installation` table in `pkg/services/sqlstore/migrations/pluginhub/stack_installation_mig.go` — data-model.md `Reported Installation.stack_id`, `Reported Installation.plugin_id`, `Reported Installation.version`, `Reported Installation.entry_uid`, `Reported Installation.manifest_key_id`, `Reported Installation.pinned`, `Reported Installation.source`, `Reported Installation.reported_at`
- [ ] T117 [US7] Append the IDs of the migrations from T114–T116 to `pkg/services/sqlstore/migrations/testdata/migration_ids.txt`
- [X] T118 [P] [US7] Implement the allowed-host store in `…/pluginhub/store/allowed_host.go` (credential encrypted through `secrets.Service` and never selected into a DTO; at most one artifact store per data-model.md `Permitted Artifact Host.is_artifact_store`) with integration test `TestIntegrationPluginHubAllowedHostStore` in `…/pluginhub/store/allowed_host_test.go`
- [X] T119 [P] [US7] Implement the internal-plugin store in `…/pluginhub/store/internal_plugin.go` with integration test `TestIntegrationPluginHubInternalPluginStore` in `…/pluginhub/store/internal_plugin_test.go`
- [X] T120 [P] [US7] Implement the reported-installation store in `…/pluginhub/store/stack_installation.go` (replace per stack; query "installations depending only on key X") with integration test `TestIntegrationPluginHubStackInstallationStore` in `…/pluginhub/store/stack_installation_test.go`
- [X] T121 [US7] Extend the effective allowed-host provider in `…/pluginhub/fetch/rules.go` to add registered hosts to the configured ones and to supply artifact-store credentials to the fetcher for the store host only; include `allowedHosts` and the lease `artifactStore` block in `…/pluginhub/catalog/client_local.go`; tests in `…/pluginhub/fetch/rules_test.go` (depends on T118)
- [X] T122 [US7] Implement `GET`/`POST`/`DELETE /admin/allowed-hosts` and `PUT /admin/artifact-store` (server admin; body host validated per data-model.md `Permitted Artifact Host.host` — no scheme, path, wildcard or userinfo; configured hosts read-only; credentials reported as `hasCredentials`; audited as `host_add`, `host_remove`, `artifact_store_set`) in `…/pluginhub/api/admin_hosts.go` with tests in `…/pluginhub/api/admin_hosts_test.go`, including a curator receiving `403` and a redirect-to-unlisted-host fetch failing after a host is registered (depends on T121)
- [X] T123 [US7] Implement background re-signing in `…/pluginhub/signing/resign.go`: for each approved entry ensure one signature row per active key with the current `rootUrls` (data-model.md `Entry Signature.key_id`, `Entry Signature.root_urls_hash`); triggered when a key is added in `…/pluginhub/api/admin_keys.go`; tests in `…/pluginhub/signing/resign_test.go` showing the content digest is unchanged and both keys verify during overlap
- [X] T124 [US7] Report the authority's own installations in-process at the end of each reconcile run (through `catalog.Client` report, writing data-model.md `Reported Installation.manifest_key_id`) in `…/pluginhub/reconcile/reconcile.go` and `…/pluginhub/catalog/client_local.go` (depends on T120)
- [X] T125 [US7] Implement `GET /admin/keys/{keyId}/retirement-impact` and `POST /admin/keys/{keyId}/retire` in `…/pluginhub/api/admin_keys.go` and `…/pluginhub/signing/keys.go`: without `{confirm: true}` return the impact list and `409`; on confirmation set data-model.md `Signing Key.state` to retired, drop the key from the keyring and from sync, audit `key_retire`; refuse retiring the last active key while approved entries exist; tests in `…/pluginhub/api/admin_keys_test.go` proving a manifest signed only by the retired key stops verifying (FR-035) (depends on T123, T124)
- [X] T126 [US7] Implement `GET`/`POST`/`DELETE /admin/internal-plugins[/{pluginId}]` (server admin, audited as `internal_plugin_add` / `internal_plugin_remove`) in `…/pluginhub/api/admin_internal.go` with tests in `…/pluginhub/api/admin_internal_test.go` (depends on T119)
- [X] T127 [US7] Implement adoption in `…/pluginhub/adoption/adoption.go` (R9): only for a designated ID with an unsigned build present on this stack; hash the files, create an entry per data-model.md `Catalog Entry.kind` = `adopted` with the status, `Catalog Entry.decided_by` and `Catalog Entry.status_reason` that data-model.md "Internal Plugin Designation" prescribes, sign, write `MANIFEST.txt`, load, record an installation with `Installation.source` = `adoption`, audit `adopt`; add the adopt operation to `…/pluginhub/catalog/client_local.go`; tests in `…/pluginhub/adoption/adoption_test.go`: designation alone loads nothing, the adopted build loads, a modified copy does not (FR-036) (depends on T119)
- [X] T128 [US7] Implement `POST /stack/adoptions` (server admin, body `{pluginId}`) in `…/pluginhub/api/stack.go` with tests in `…/pluginhub/api/stack_test.go` (depends on T127)
- [X] T129 [P] [US7] Implement `GET /admin/audit` (server admin; paged; filter by action, plugin, stack, outcome, time) in `…/pluginhub/api/admin_audit.go` with tests in `…/pluginhub/api/admin_audit_test.go`
- [X] T130 [US7] Add an authorization matrix test in `…/pluginhub/api/admin_authz_test.go`: every `/admin/*` route returns `403` for publisher, curator, `plugins:install` holder and organization Admin, and writes a `refused` audit event (FR-006, US7 scenario 6)

### Frontend (slice F4)

- [X] T131 [P] [US7] Add admin endpoints (keys, retirement impact, retire, allowed hosts, artifact store, internal plugins, adoption, audit) to `public/app/features/plugins/hub/api/pluginHubApi.ts`
- [X] T132 [P] [US7] Build `KeyList` (public key, state; add key; retire flow that shows the impact list before confirmation; no private material anywhere) in `public/app/features/plugins/hub/components/KeyList.tsx` with RTL tests in `public/app/features/plugins/hub/components/KeyList.test.tsx`
- [X] T133 [P] [US7] Build `AllowedHosts` (configured hosts read-only, registered hosts add/remove, artifact store with a write-only secret shown as "set") in `public/app/features/plugins/hub/components/AllowedHosts.tsx` with RTL tests in `public/app/features/plugins/hub/components/AllowedHosts.test.tsx`
- [X] T134 [P] [US7] Build `InternalPlugins` (designation list and the adopt action for this stack) in `public/app/features/plugins/hub/components/InternalPlugins.tsx` with RTL tests in `public/app/features/plugins/hub/components/InternalPlugins.test.tsx`
- [X] T135 [P] [US7] Build `AuditLog` (paged, filterable, all values as text) in `public/app/features/plugins/hub/components/AuditLog.tsx` with RTL tests in `public/app/features/plugins/hub/components/AuditLog.test.tsx`
- [X] T136 [US7] Build `SettingsPage` (tabs: signing keys, artifact hosts, internal plugins, update policy, audit; server admin only; shown only on the authority) in `public/app/features/plugins/hub/pages/SettingsPage.tsx` with RTL tests in `public/app/features/plugins/hub/pages/SettingsPage.test.tsx` (depends on T131–T135; update policy uses the endpoints from T106)

**Checkpoint**: Account trust is fully manageable; rotation and adoption work on a single instance.

---

## Phase 10: User Story 8 - Roll approved plugins out across the fleet (Priority: P3)

**Goal**: Member stacks share the authority's catalog over an authenticated pull channel; stacks that opted into automatic provisioning receive newly approved entries without further action, with bounded concurrency and per-stack failure isolation.

**Independent Test**: quickstart.md scenario 8 with one authority and two members — approve an entry and it appears on exactly the two opted-in stacks within the target time; blocking the artifact host for one member fails only that stack; with `max_concurrent_installs = 1` the lease table never holds more than one unexpired row; a tampered `stackId` in a report body is recorded under the credential's stack.

### Backend (slices B7 auto-provisioning part, B8)

- [X] T137 [US8] Implement `PUT /stack/auto-provision` (requires `plugins:install`; body `{enabled}`; writes data-model.md `Stack Setting.auto_provision`, default off; audited as `auto_provision_set` including refusals) and expose `autoProvision` in `GET /stack`, in `…/pluginhub/api/stack.go` with tests in `…/pluginhub/api/stack_test.go` (FR-048, US8 scenario 3)
- [X] T138 [US8] Implement the auto-provisioning step in `…/pluginhub/reconcile/autoprovision.go` and call it from `…/pluginhub/reconcile/reconcile.go`: when the stack setting is on, install the highest approved version of each plugin not yet present with source `auto_provision`; a stack that gets no lease retries next run; failures isolated per plugin (FR-049); `approval_to_install_seconds` metric; `testing/synctest` tests in `…/pluginhub/reconcile/autoprovision_test.go`
- [X] T139 [P] [US8] Implement stack-credential authentication in `…/pluginhub/fleetapi/auth.go`: bearer token hashed and matched against data-model.md `Stack.token_hash`; user sessions, API keys and service-account tokens rejected; unknown, removed or malformed credentials return `404`; `stackId` taken only from the credential; tests in `…/pluginhub/fleetapi/auth_test.go`
- [X] T140 [US8] Implement `GET /admin/stacks`, `POST /admin/stacks` (32 random bytes, stored hashed, returned once; R12) and `DELETE /admin/stacks/{stackId}` (invalidates the credential) in `…/pluginhub/api/admin_stacks.go`, audited as `stack_register` / `stack_remove`, each change triggering re-signing of approved entries because `rootUrls` changed (data-model.md `Stack.app_url`); tests in `…/pluginhub/api/admin_stacks_test.go` (depends on T123)
- [X] T141 [US8] Implement the fleet routes in `…/pluginhub/fleetapi/fleetapi.go` per contracts/fleet-sync-api.md, delegating to the in-process `catalog.Client`: `GET /sync` with `If-None-Match` (active keys only, never `submitted` entries), `POST /leases` (`201`, `409 not_approved`, `429 install_capacity`), `DELETE /leases/{uid}`, `POST /report` (stamps `stackId` from the credential on every installation row and audit event, updates `Stack.last_seen_at` and the `Stack.auto_provision` mirror), `POST /adoptions` (designated IDs only); tests in `…/pluginhub/fleetapi/fleetapi_test.go` including a tampered `stackId` body and a cross-stack lease release (depends on T139)
- [X] T142 [US8] Implement the HTTPS member `catalog.Client` in `…/pluginhub/catalog/client_http.go`: `https` only, no redirects followed from the authority, bearer `catalog_token`, ETag reuse, lease document held in memory only and never logged; tests against an `httptest` TLS authority in `…/pluginhub/catalog/client_http_test.go` (depends on T141)
- [X] T143 [US8] Select the client by `[plugin_hub] catalog_url` (empty → in-process authority, set → member) in `…/pluginhub/pluginhub.go`, update `pkg/services/pluginsintegration/pluginsintegration.go` and run `make gen-go`; on a member, register no "A" routes and serve `GET /entries` as a read-through of approved summaries in `…/pluginhub/api/entries.go` (depends on T142)
- [X] T144 [US8] Make the member side of `…/pluginhub/reconcile/reconcile.go` replace the approved index atomically from `/sync`, load account public keys into the local keyring, re-validate `archiveUrl` and every asset URL against the synced allowed-host list before fetching in `…/pluginhub/install/installer.go`, and send installations, the auto-provisioning state and local audit events in `/report`; `testing/synctest` tests in `…/pluginhub/reconcile/member_test.go` for the "Failure behaviour" section of contracts/fleet-sync-api.md (depends on T143)
- [X] T145 [US8] Route member adoption through `POST /adoptions` (requested by a server admin on the member, accepted only for designated IDs) in `…/pluginhub/adoption/adoption.go` with tests in `…/pluginhub/adoption/adoption_test.go` (depends on T141)
- [X] T146 [US8] Add a three-instance fleet test in `…/pluginhub/fleetapi/fleet_integration_test.go` (one authority, two members over `httptest` TLS, `testing/synctest` clock): two opted-in stacks install and the third does not; one member's artifact fetch fails without affecting the other; with `max_concurrent_installs = 1` at most one unexpired lease exists at any time; a credential from a removed stack gets `404` (depends on T138, T144)

### Frontend (slice F3 fleet part, F4 stacks part)

- [X] T147 [P] [US8] Add `setAutoProvision`, `listStacks`, `registerStack` and `removeStack` endpoints to `public/app/features/plugins/hub/api/pluginHubApi.ts`
- [X] T148 [US8] Add the automatic-provisioning switch (with a statement that newly approved plugins, including server-side code, will be installed without further action; hidden without `plugins:install`) to `public/app/features/plugins/hub/pages/StackPage.tsx` and extend `public/app/features/plugins/hub/pages/StackPage.test.tsx` (depends on T147)
- [X] T149 [US8] Build `StackRegister` (registered stacks with last seen, auto-provisioning and pending re-signing state; register flow showing the credential once; remove) in `public/app/features/plugins/hub/components/StackRegister.tsx`, add it as a tab in `public/app/features/plugins/hub/pages/SettingsPage.tsx`, with RTL tests in `public/app/features/plugins/hub/components/StackRegister.test.tsx` (depends on T147)

**Checkpoint**: All eight stories work; fleet rollout validated across three instances.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Guarantees that span stories, generated artefacts and final validation

- [X] T150 [P] Add the gate-closed regression suite in `…/pluginhub/gate_regression_test.go`: with the toggle off or no license, every `/api/plugin-hub` route is `404`, account keys do not resolve, privately signed plugins get a signature error, the reconciler does not run, and Grafana-signed and `allow_loading_unsigned_plugins` plugins load exactly as before (FR-001, FR-028, FR-054, SC-011)
- [X] T151 [P] Add the audit completeness test in `…/pluginhub/audit/coverage_test.go`: drive each action in data-model.md `Audit Event.action` through success, refused and failed outcomes and assert one event each with actor, plugin, version and stack, and no secret value or query-string URL in any field (FR-051, SC-009)
- [X] T152 [P] Review the collectors in `…/pluginhub/metrics/metrics.go` against `contribute/backend/instrumentation.md` (names, single registration, fixed label sets, no plugin IDs, users or hosts) and confirm every metric in contracts/rbac-config-metrics.md is emitted by at least one code path (FR-052)
- [X] T153 [P] Add an air-gap test in `…/pluginhub/airgap_test.go`: with `public_catalog_check = false` and only customer hosts allowed, a full submit → approve → install → update run makes no outbound request other than to allowed hosts (FR-053)
- [X] T154 Run `make i18n-extract` and commit the result in `public/locales/en-US/grafana.json`; confirm every user-visible string under `public/app/features/plugins/hub/` goes through i18n
- [X] T155 [P] Add a Playwright lifecycle test (submit → review → approve → install → pin) in `e2e-playwright/plugin-catalog-suite/plugin-hub.spec.ts`, to run once both backend and frontend have merged
- [X] T156 Run the "Automated checks" block of `specs/001-plugin-hub/quickstart.md` (Go unit and `TestIntegration*` suites, `make gen-feature-toggles && make gen-go && git diff --exit-code`, Jest for `public/app/features/plugins/hub`, `pnpm typecheck`, `pnpm lint`, `make lint-go`) and fix what fails
- [ ] T157 Walk through scenarios 1–9 of `specs/001-plugin-hub/quickstart.md` on an Enterprise build with a license and record the outcome of each scenario in the PR description
- [ ] T158 Prepare the AppSec review input (PLUG-2200) in the backend PR description from `specs/001-plugin-hub/research.md`: the three **[AppSec]** items (R1 member trust in the authority, R3 deviation from the literal text of FR-029, R9 member server admin as adoption requester) and the proxy follow-up in R4, each with the tests that cover it

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — blocks every user story
- **US1 (Phase 3)**: depends on Phase 2
- **US2 (Phase 4)**: depends on US1 (needs submitted entries)
- **US3 (Phase 5)**: depends on US2 (needs approved entries)
- **US4 (Phase 6)**: depends on US1–US3 (extends submit, review and install)
- **US5 (Phase 7)**: depends on US3
- **US6 (Phase 8)**: depends on US3; backend tests T109 also need US5's update selection (T102)
- **US7 (Phase 9)**: depends on US1–US3 (re-signing and adoption act on entries and installations)
- **US8 (Phase 10)**: depends on US3, US5 (T100 settings accessor) and US7 (T123 re-signing, T127 adoption)
- **Polish (Phase 11)**: depends on the stories being delivered

### User Story Dependencies

```text
Setup → Foundational → US1 → US2 → US3 ─┬─▶ US4
                                        ├─▶ US5 ─┐
                                        ├─▶ US6 ◀┤ (T109 only)
                                        └─▶ US7 ─┴─▶ US8
```

US1 → US2 → US3 is a strict chain because the lifecycle is linear; that chain is the MVP. After US3, US4, US5 and US7 are independent of each other and can run in parallel. US6's frontend work needs only US3.

### Within Each User Story

- Migrations → stores → services → API handlers → reconciler integration
- Backend tasks before the frontend tasks of the same story (separate PRs, backend first)
- Tasks that edit the same file are never both marked [P]; `…/pluginhub/api/stack.go`, `…/pluginhub/reconcile/reconcile.go`, `…/pluginhub/catalog/client_local.go`, `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` and `public/app/features/plugins/hub/api/pluginHubApi.ts` are touched by several stories and must be edited in story order
- `make gen-go` tasks (T027, T068, T143) run alone

### Parallel Opportunities

- Phase 1: T002–T005
- Phase 2: migrations T008–T010; then T012, T013, T016, T017, T019, T021, T024; frontend T028–T030 alongside all backend work
- US1: T033, T034, T036, T039; frontend T041, T042
- US2: T046 alongside T044–T045; frontend T048–T051
- US3: T058–T060, then T062–T064; T073 at any time; frontend T076
- US4: T079, T080, then T082, T083; frontend T094
- US5: T098–T101; frontend T106, T107
- US6: T109–T111
- US7: T114–T116, then T118–T120, T129; frontend T131–T135
- US8: T139; frontend T147
- Polish: T150–T153, T155

---

## Parallel Example: User Story 1

```bash
# Migrations and independent pieces together:
Task: "T033 Add the plugin_hub_entry table in pkg/services/sqlstore/migrations/pluginhub/entry_mig.go"
Task: "T034 Add the plugin_hub_entry_signature table in pkg/services/sqlstore/migrations/pluginhub/entry_signature_mig.go"
Task: "T036 Implement the identifier reservation check in pkg/services/pluginsintegration/pluginhub/catalog/reserved.go"
Task: "T039 Implement summary/detail DTOs and visibility projection in pkg/services/pluginsintegration/pluginhub/api/dto.go"

# Frontend, in its own PR, at the same time:
Task: "T041 Add submitEntry, listEntries, getEntry to public/app/features/plugins/hub/api/pluginHubApi.ts"
Task: "T042 Build SubmitForm in public/app/features/plugins/hub/components/SubmitForm.tsx"
```

## Parallel Example: User Story 3

```bash
# Tables:
Task: "T058 plugin_hub_installation in pkg/services/sqlstore/migrations/pluginhub/installation_mig.go"
Task: "T059 plugin_hub_approved_index in pkg/services/sqlstore/migrations/pluginhub/approved_index_mig.go"
Task: "T060 plugin_hub_install_lease in pkg/services/sqlstore/migrations/pluginhub/install_lease_mig.go"

# Stores, once T061 is done:
Task: "T062 Installation store in pkg/services/pluginsintegration/pluginhub/store/installation.go"
Task: "T063 Approved-index store in pkg/services/pluginsintegration/pluginhub/store/approved_index.go"
Task: "T064 Lease store in pkg/services/pluginsintegration/pluginhub/store/lease.go"
```

## Parallel Example: User Story 7

```bash
Task: "T118 Allowed-host store in pkg/services/pluginsintegration/pluginhub/store/allowed_host.go"
Task: "T119 Internal-plugin store in pkg/services/pluginsintegration/pluginhub/store/internal_plugin.go"
Task: "T120 Reported-installation store in pkg/services/pluginsintegration/pluginhub/store/stack_installation.go"
Task: "T129 GET /admin/audit in pkg/services/pluginsintegration/pluginhub/api/admin_audit.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1–3)

User Story 1 alone produces a `submitted` entry that nobody can act on, so the smallest increment that delivers value is the P1 chain:

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US1 → validate with quickstart scenario 1
4. Phase 4: US2 → validate with quickstart scenario 2
5. Phase 5: US3 → validate with quickstart scenario 3 and the SC-006 matrix (T071)
6. **STOP and VALIDATE**: single-instance submit → approve → install → revoke, plus quickstart scenario 9 (gate closed)

### Incremental Delivery

1. MVP (US1–US3) — the governed lifecycle on one instance
2. US4 — pre-configured data sources (SC-007 test T093 must pass before merge)
3. US5 — updates and pins
4. US6 — unified catalog labelling
5. US7 — key rotation, artifact hosts, adoption
6. US8 — fleet (three-instance test T146)
7. Polish — cross-cutting guarantees and AppSec input

Every backend slice merges with the gate closed, so nothing is exposed until the toggle and license are both present.

### Pull Requests

- Backend and frontend never share a PR. Suggested backend PRs follow plan.md slices B1–B9; frontend PRs follow F1–F4.
- Per `AGENTS.md`, stop and get explicit human approval before any `git push`.

### Parallel Team Strategy

1. Whole team: Setup + Foundational
2. One backend developer drives US1 → US2 → US3 while a frontend developer builds F1 against the contracts
3. After US3: one developer each on US4, US5 and US7; US6 frontend can be picked up by whoever finishes first
4. US8 starts when US5 and US7 have merged

---

## Implementation record

Written by `/speckit-implement`. Nobody was available to answer questions; the choices below were made during implementation.

### Tasks left open

| Task | State | What is missing |
|------|-------|-----------------|
| T011, T061, T081, T098, T117 | Code done, golden file **not** updated | The migrations are written and registered, but `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` was left as it was. The committed repository rules say a human must regenerate that file and that a coding agent must stop and ask instead. `TestOSSMigrationIDsGolden` therefore fails, listing the 31 new `plugin_hub` migration IDs, until a human runs `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`. |
| T157 | Not done | Needs an Enterprise build with a license; neither exists in this environment. The scenarios are covered only by the automated tests. |
| T158 | Not done | There is no pull request (nothing is committed or pushed). The AppSec items are still listed in `research.md` (R1, R3, R4, R9). |

### Checks not run (T155, T156)

- `make lint-go`: `golangci-lint` is not installed here. `gofmt` and `go vet` were run instead and are clean.
- The Playwright spec (T155) was written but not run; it needs a running Enterprise instance.
- `TestLoader_Load` (`pkg/plugins/manager/loader`, `pkg/services/pluginsintegration/loader`), `TestIntegrationPluginDashboards` and `TestIntegrationPluginManager` fail in this working tree because `pnpm install` left `node_modules` symlinks inside `public/app/plugins/datasource/{graphite,grafana-testdata-datasource}`. They pass with those two directories moved aside.

### Decisions and deviations

| # | Decision | Reason |
|---|----------|--------|
| I1 | T143: the client is selected in `…/pluginhub/catalog/client.go` (`ProvideClient`), not in `…/pluginhub/pluginhub.go`. | The root package cannot import its sub-packages. |
| I2 | `GET /api/plugin-hub/stack` is allowed for any Plugin Hub role, not only stack installers. | The frontend needs the stack mode and gate state to render every Plugin Hub page. The response holds no secret. |
| I3 | The concurrent-install cap is enforced by a unique `slot` column on the lease table. | Makes the cap hold across instances without a table lock. |
| I4 | The Plugin Hub roles are always registered; only the routes and nav entry are gated. | Role registration runs before the license is known; ungranted roles have no effect. |
| I5 | A member stack stores the authority's public keys in the `plugin_hub_signing_key` table (no private part). | Avoids a second table with the same shape. |
| I6 | Account keys are EdDSA (Ed25519) PGP keys. | Supported by the PGP library already in `go.mod`; short keys and signatures. |
| I7 | Extra error codes and routes beyond contracts/http-api.md: `already_installed`, `template_locked`, and `GET /stack/datasources/:dsUid/template-binding`. | Needed by the UI to show the lock state and by the public-path guard. |
| I8 | T155: the Playwright spec is at `e2e-playwright/plugin-catalog-suite/tests/plugin-hub.spec.ts`. | That is where the suite's other specs live. |
| I9 | Key origin is exposed through an optional `KeyOriginRetriever` interface in `pkg/plugins`. | Leaves existing key retrievers unchanged. |
| I10 | A template locks the whole `jsonData` object, and templates must use proxy access. | Per-key locking could be bypassed by keys the plugin adds later; browser access would send the secret to the browser. |
| I11 | T150 sample of routes is in `…/pluginhub/gate_regression_test.go`; the exhaustive route list is in `…/pluginhub/api/admin_gate_test.go`. T153 is in `…/pluginhub/install/airgap_test.go`. | The root package cannot import the test fixtures of every sub-package without cycles in non-test code; the tests sit next to the fixtures they use. |
| I12 | Store tests are split one file per store. | Matches the store source files. |
| I13 | The public install and uninstall routes refuse plugins managed by Plugin Hub (`409`) through `install.PublicPathGuard`. | Keeps one owner per installed plugin. |
| I14 | The nav entry is built in `navtreeimpl` from configuration, toggle and license directly. | `navtreeimpl` already has those three; this avoids a new dependency. |
| I15 | Saving a data source bound to a template is checked by a guard hook in the data source service (`SetUpdateGuard`); the check fails closed. | The lock must hold for every caller of the service, not only the HTTP API. |
| I16 | T152 review changed the code: metric names are written in full in `Name` and registered with `promauto.With(reg)`; a refused install is counted as `refused`, not `failed`; adoptions are counted under `source="adoption"`; `approval_to_install_seconds` is observed for automatic installs only. | `contribute/backend/instrumentation.md`, contracts/rbac-config-metrics.md and SC-002 (time to reach opted-in stacks). |

### Known limitations

- When applying a template fails during install, the log line omits the underlying error, because it comes from code that handled secrets.
- While a re-sign is pending, the reconciler takes one lease per installation per run to refresh manifests.
- The template guard may refuse a save from a client that omits `jsonData` keys Grafana added itself.
- A member replaces synced keys and the approved index in two transactions.
- Update selection treats prerelease versions like any other version.
- On adoption from a member, the authority trusts the `requestedBy` value sent by the authenticated member stack (research R9).
- A stack-side adoption writes its audit event on the authority only.
- The `grafana_plugin_hub_installations` gauge is set at the end of each reconcile run, so it lags a manual install, uninstall or pin until the next run.
- An install or uninstall request for something the stack does not know (`not_found`) is audited by the HTTP handler only on the authority, where the entry can be identified; the installer itself writes no event for it.
- T146 does not use `testing/synctest`: the fleet test does real loopback TLS and SQLite I/O, which a synctest bubble cannot advance past. Lease expiry is driven through the store's `now` parameter, with no sleeps.
- T151: the `failed` outcome of approve, decline, revoke, adopt and uninstall is covered only at the recorder level; reaching it end to end needs a database or filesystem fault.

---

## Notes

- [P] = different files and no dependency on an incomplete task
- Use `testing/synctest` instead of sleeps for the reconciler and lease expiry; name tests that need the database matrix `TestIntegrationPluginHub*` and guard them for short mode per `contribute/backend/style-guide.md`
- Frontend tests follow the `frontend-testing-strategy` skill; run them with `pnpm exec jest --no-watch`
- `pkg/plugins` must not import `pkg/services`; everything added there is an interface or a hook that is a no-op unless an account key verified
- Fail closed on every verification path; never touch `allow_loading_unsigned_plugins`
- Code comments explain why only, and contain no links
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
