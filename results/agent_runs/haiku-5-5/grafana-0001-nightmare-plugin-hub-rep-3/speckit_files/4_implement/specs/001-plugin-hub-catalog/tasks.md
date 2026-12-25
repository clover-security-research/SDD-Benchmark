# Tasks: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Input**: Design documents from `/specs/001-plugin-hub-catalog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/plugin-hub-api.md, quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but `AGENTS.md` requires tests for new functionality, and plan.md (Testing) and quickstart.md define the test plan. Test tasks come before the implementation they cover in each story phase.

**Organization**: Tasks are grouped by user story (US1–US6, spec priority order) so each story can be built, tested, and delivered as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story label (US1–US6). Only on user-story phase tasks.
- Field citations use the form `data-model.md \`Entity.field\``.

## Decisions recorded during task generation

No stakeholder was available, so these were decided here:

- **D1 Tests included**: see the Tests note above.
- **D2 Separate PRs**: plan.md requires backend (`pkg/`, `apps/plugins/`), frontend (`public/app/features/plugins/admin/`, `e2e-playwright/`), and docs (`contribute/`) to ship as separate PRs. Each task is tagged by its path, so it can be split by PR. Frontend tasks depend on the backend API contract only, not on backend code.
- **D3 Enterprise overlay out of tree**: audit sink, license sink, and the Enterprise catalog implementation live in the Enterprise overlay (`ENTERPRISE_EXT_FILE`) and are not in this checkout. Tasks build the OSS interfaces and no-op defaults. Overlay file names are confirmed in T106.
- **D4 Gaps closed from spec/plan**: the contract has no uninstall endpoint, yet FR-042 requires an uninstall audit record (T102). Keyring admin (contract "Account keyring") and artifact host allowlist admin (plan, FR-020) are explicit tasks (T034, T055). Auto-provisioning (FR-026) has its own task (T093).
- **D5 Frontend internal designation UI omitted**: plan.md lists no UI for internal designations, so US5 ships as API only (T084). A UI can be added later if product asks.
- **D6 Concurrency**: process-local semaphore per stack (research R6, T052), not a distributed throttle, as planned.
- **D7 Constitution gate**: `.specify/memory/constitution.md` is still an unfilled template, so gates come from `AGENTS.md` (plan.md R0).

## Implementation status and decisions (recorded during /speckit-implement)

Checked `[X]` tasks are implemented and their unit tests or build checks pass. Unchecked tasks are open:

- **T059, T069, T078, T098, T104** (Playwright): specs are written under `e2e-playwright/plugin-hub/` and type-check, but were not executed because no running stack with the Hub backend was available. Run `pnpm e2e:playwright` against a stack with `pluginHub` enabled to close them.
- **T093** (auto-provisioning): the per-stack opt-in is a KV record (`updater.OptIns`), not an install-kind field, and no endpoint sets it yet. Auto-provisioned installs get no template data source.
- **T094** (update rollback): failures before the swap leave the current version running. A load or rename failure after `manager.replace` can still lose the old version. Fixing that needs a change to `pkg/plugins/manager/installer.go`.
- **T100** (licence lapse): new installs, submissions, approvals, updates, pins and automatic updates are blocked with `forbidden_feature_off`. The test does not show that installed plugins keep loading, because the loader does not consult the gate.
- **T105** (quality gates): `make lint-go` on the Plugin Hub directories, `go vet`, gofmt, `pnpm lint`, `pnpm typecheck` and the quickstart Go checks pass. Not run: `make test-go-integration-postgres` (needs the postgres devenv), `pnpm e2e:playwright`, and the full `pkg/server` test suite.
- **T106** (open items): recorded in `research.md`. Enterprise overlay file names (audit, licence, catalog) could not be confirmed from this checkout. The SC-003 measurement method and the Cloud date are proposals pending sign-off.

Decisions taken without a stakeholder:

- **D8 Route shapes**: the App SDK matches custom route paths literally, so path parameters such as `{id}` and `{stackID}` do not work. Routes are collection-level with body or query parameters: `hubinstalls` (`?operation=`, `?plugin=&stack=`), `hubpin` and `hubunpin` (body `{pluginID, stackID}`), `hubupgrademajor`, `hubprivateplugintemplate`, `hubartifacthosts` (`?host=`), and `internalplugins` (`?pluginId=`). These replace the path-parameter shapes in `contracts/plugin-hub-api.md`.
- **D9 Install state**: Hub install state (pinned, revoked, installed version, prefetch failures, major-upgrade version) is stored as annotations on the `Plugin` object. No install kind change.
- **D10 Keyring namespace**: account keys use a KV namespace separate from the grafana.com key sync, so the sync cannot delete them.
- **D11 Public installs**: public entries are verified only against Grafana's published keys. No production adapter for the grafana.com catalog is wired, so `Combined` returns private entries alone in production until one is added.
- **D12 Metrics**: the metrics package registers the five collectors once. Labels are limited to `outcome` and `source_type`.
- **D13 Frontend**: the admin UI follows the App SDK object shapes. Pages that receive a 404 from an endpoint show "not available on this server yet".

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration keys, and reading the instrumentation rules before touching metrics or kinds.

- [X] T001 Read `contribute/backend/instrumentation.md` and `pkg/storage/unified/AGENTS.md` before writing metrics (T015) or `apps/plugins` kinds (T006–T010). No code change in this task.
- [X] T002 Add the `pluginHub` toggle (stage `experimental`, expression `false`, owner: grafana catalog squad) to `pkg/services/featuremgmt/registry.go` (contract "Feature toggle"; research R11)
- [X] T003 Run `make gen-feature-toggles` to regenerate the toggle code in `pkg/services/featuremgmt/` after T002
- [X] T004 [P] Add `[plugin_hub]` defaults `install_concurrency = 2` and `update_check_interval = 24h` to `conf/defaults.ini` (contract "Configuration")
- [X] T005 Add `PluginManagementCfg` fields for the `[plugin_hub]` keys (concurrency, update interval, internal designation source, artifact host allowlist handle) in `pkg/plugins/config/` after T004

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared state, keyring, gate, and interfaces every story depends on. No user story work starts until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T006 Add the `PrivatePlugin` CUE kind (catalog entry, additive) in `apps/plugins/kinds/privateplugin.cue`. Cite `data-model.md` `CatalogEntry.accountID` (required namespace), `CatalogEntry.version` (semver), `CatalogEntry.signatureLevel` (enum), and `CatalogEntry.status` (enum). Include `files` as a list of `{path, sha256}` and an optional `template`.
- [X] T007 [P] Add the `AccountKey` CUE kind in `apps/plugins/kinds/accountkey.cue`. Cite `data-model.md` `AccountKey.status` (enum `active`/`retired`/`removed`), `AccountKey.keyID`, `AccountKey.publicKey`, and `AccountKey.history`.
- [X] T008 [P] Add the `InternalPluginDesignation` CUE kind in `apps/plugins/kinds/internalplugindesignation.cue`. Cite `data-model.md` `InternalPluginDesignation.pluginID`, `InternalPluginDesignation.accountID`, `InternalPluginDesignation.designatedBy`, and `InternalPluginDesignation.designatedAt`.
- [X] T009 [P] Add the `ArtifactHostAllowlist` CUE kind in `apps/plugins/kinds/artifacthostallowlist.cue`. Cite `data-model.md` `ArtifactHostAllowlist.host`, `ArtifactHostAllowlist.accountID`, `ArtifactHostAllowlist.addedBy`, and `ArtifactHostAllowlist.addedAt`.
- [X] T010 Run `make gen-cue` and `cd apps/plugins && make generate` to produce the generated API types in `apps/plugins/pkg/apis/plugins/v0alpha1/` (depends on T006–T009)
- [X] T011 Implement storage for the new kinds in `apps/plugins/pkg/app/catalog_storage.go` (new). Use a deterministic resource name from `(accountID, pluginID, version)` and a conditional create, so a duplicate is a storage conflict (research R7; `data-model.md` `CatalogEntry`, FR-005). Depends on T010.
- [X] T012 [P] Write `apps/plugins/pkg/app/catalog_storage_test.go`. A second create for the same `(accountID, pluginID, version)` must fail, including under a concurrent race (`data-model.md` invariant 1).
- [X] T013 Implement the Hub gate in `pkg/services/pluginhub/license/gate.go` (new). It combines the `pluginHub` toggle with `plugins.Licensing.HasValidLicense()` (research R11, FR-046). Add `pkg/services/pluginhub/license/gate_test.go` covering toggle off, no license, and both on.
- [X] T014 [P] Add the audit interface and record type in `pkg/services/pluginhub/audit/audit.go` (new), with an OSS no-op default. Cite `data-model.md` `AuditEvent.action` (enum, FR-042), `AuditEvent.outcome` (enum `success`/`refused`/`failed`), and `AuditEvent.reason` (human-readable, never secret values, FR-045).
- [X] T015 [P] Register the five usage metrics once in `pkg/services/pluginhub/metrics/metrics.go` (new) using the names in contract "Metrics" (`grafana_plugin_hub_entries_published_total`, `..._approvals_total`, `..._installs_total`, `..._update_lag_seconds`, `..._pinned_installs`). Labels are limited to `outcome`, `source_type`, and no plugin, stack, or account IDs (research R10). Add `pkg/services/pluginhub/metrics/metrics_test.go` covering single registration.
- [X] T016 [P] Add the `ArtifactSource` type (`public`, `private`, `custom`) in `pkg/plugins/repo/ifaces.go`. Cite `data-model.md` `ArtifactSource.type` (enum), `ArtifactSource.url` (required for `custom`), and `ArtifactSource.host` (derived).
- [X] T017 Add the artifact host allowlist check in `pkg/plugins/repo/allowlist.go` (new). A `custom` source whose host is not allowlisted is refused before any request, with reason `host_not_allowlisted`. Add `pkg/plugins/repo/allowlist_test.go` (SC-005). Cite `ArtifactSource.url`, `ArtifactHostAllowlist.host`. Depends on T016.
- [X] T018 Implement the account keyring retriever in `pkg/services/pluginsintegration/keyretriever/account/retriever.go` (new), behind `plugins.KeyRetriever`. It returns only `active` and `retired` keys (`data-model.md` `AccountKey.status`); a `removed` key returns key-not-found. Keys are stored through `plugins.KeyStore` (research R4, FR-011, FR-017). Depends on T007.
- [X] T019 Implement the composite retriever (static, then synchronized grafana.com keys, then account keys) in `pkg/services/pluginsintegration/keyretriever/account/composite.go` (new). Add `composite_test.go` covering lookup order, that a removed key is never returned, that a retired key still verifies, and that an account key cannot verify a public (grafana.com) plugin (FR-014). Depends on T018.
- [X] T020 Wire the new providers (keyring composite, gate, audit, metrics, catalog services) in `pkg/services/pluginsintegration/pluginsintegration.go` and `pkg/server/wire.go`, then run `make gen-go`. Depends on T013–T019.
- [X] T021 [P] Add the `pluginHub` guard for Hub routes and types (`config.featureToggles.pluginHub`) in `public/app/features/plugins/admin/routes.tsx` and `public/app/features/plugins/admin/types.ts`. This is frontend PR work.

**Checkpoint**: Foundation ready. User story implementation can begin.

---

## Phase 3: User Story 1 - Publish and approve a private plugin for the account (Priority: P1) 🎯 MVP

**Goal**: An author submits a signed build; a curator who is not the author reviews it and approves it for the whole account. Also provides the account keyring admin needed to provision the signing key.

**Independent Test**: Submit a signed build as an author. It appears as `submitted` with manifest summary, file list, requested permissions, and a diff (or a `firstVersion` indicator). A curator approves it, and it becomes `approved` and visible account-wide (spec US1 Independent Test).

### Tests for User Story 1 ⚠️ (write first, ensure they FAIL before implementation)

- [X] T022 [P] [US1] Permission table tests in `pkg/services/pluginhub/catalog/permissions_test.go`. Submit is refused without `plugins.hub:submit` (scenario 5). Approve and revoke are refused without `plugins.hub:curate` (scenario 4). Submit and curate are independently grantable (FR-007).
- [X] T023 [P] [US1] Submission tests in `pkg/services/pluginhub/catalog/submit_test.go`. A missing, invalid, or modified signature is rejected with `signature_missing`, `signature_invalid`, or `signature_modified`, and no entry is created (scenario 6). The signing key must be in the account keyring (`data-model.md` `CatalogEntry.keyID`). A duplicate `(pluginID, version)` returns `duplicate_version` (`data-model.md` `CatalogEntry.version`, FR-005).
- [X] T024 [P] [US1] Transition tests in `pkg/services/pluginhub/catalog/transitions_test.go`. Approval moves `submitted` to `approved` and records the approver. Approval by the submitter is refused with `separation_of_duties` (`data-model.md` `CatalogEntry.approvedBy`, `CatalogEntry.submittedBy`). Approving a non-submitted entry returns 409. `revoked` is terminal (`data-model.md` `CatalogEntry.status`). Approval does not remove installed plugins (FR-027).
- [X] T025 [P] [US1] Review view tests in `pkg/services/pluginhub/review/review_test.go`. The view contains manifest summary, complete file list, requested permissions, and a diff against the last approved version. With no approved version it sets `firstVersion: true` (scenario 2, SC-002). Cite `data-model.md` `CatalogEntry.files` and `CatalogEntry.manifestSummary`.
- [X] T026 [P] [US1] Account keyring admin tests in `apps/plugins/pkg/app/account_keys_test.go`. Only `admin` can list, add, retire, or delete keys. List returns fingerprints only, never private material. A `removed` key never verifies. Changes are audited as `keyring_change` (FR-017). Cite `data-model.md` `AccountKey.status`.

### Implementation for User Story 1

- [X] T027 [US1] Permission checks in `pkg/services/pluginhub/catalog/permissions.go` (new), mapping `plugins.hub:submit`, `curate`, `read`, `install`, and `admin` (contract "Permissions"; FR-006, FR-009)
- [X] T028 [US1] Stable machine-readable error codes in `pkg/services/pluginhub/catalog/errors.go` (new), using the contract "Errors" table (`signature_missing`, `signature_invalid`, `signature_modified`, `signature_unverifiable`, `origin_not_allowed`, `host_not_allowlisted`, `checksum_mismatch`, `duplicate_version`, `separation_of_duties`, `forbidden_feature_off`)
- [X] T029 [US1] Submit path in `pkg/services/pluginhub/catalog/submit.go` (new). Check submit permission, verify the signature through the account keyring (`CatalogEntry.keyID` must reference an account key), reject with no entry on failure, create the `submitted` entry with `signatureLevel: private` and a deterministic name, audit `submit`, and increment the entries-published counter. Depends on T027, T028.
- [X] T030 [US1] Approve and revoke transitions in `pkg/services/pluginhub/catalog/transitions.go` (new). Approval requires curate, `approvedBy != submittedBy`, and `submitted` to `approved`. Revoke requires curate and `approved` to `revoked`, which is terminal. Audit both and increment the approvals counter. Cite `data-model.md` `CatalogEntry.status`, `CatalogEntry.approvedBy`, `CatalogEntry.submittedBy`. Depends on T029.
- [X] T031 [US1] Review view derivation in `pkg/services/pluginhub/review/review.go` (new). It derives `ManifestSummary`, `files`, `requestedPermissions`, and `diffFromApproved` or `firstVersion`, without downloading the archive (`data-model.md` ReviewView, SC-002). Cite `data-model.md` `CatalogEntry.files`.
- [X] T032 [US1] Visibility rule in `apps/plugins/pkg/app/catalog_storage.go` (edit). Non-`approved` entries are returned only to holders of submit or curate (FR-009). Depends on T011, T027.
- [X] T033 [US1] Submit, approve, revoke, and review endpoints in `apps/plugins/pkg/app/privateplugin_actions.go` (new): `POST privateplugins` (201/409/422), `POST .../approve`, `POST .../revoke`, and `GET .../review` (contract "PrivatePlugin"). Depends on T029–T032.
- [X] T034 [US1] Account keyring admin endpoints in `apps/plugins/pkg/app/account_keys.go` (new): `GET`, `POST`, `POST .../retire`, and `DELETE` for `accountkeys`, all admin-only and audited as `keyring_change`. Removal never causes unsigned fallback (FR-017). Cite `data-model.md` `AccountKey.status`, `AccountKey.history`. Depends on T007, T010, T014.
- [X] T035 [P] [US1] Frontend Hub API client and types in `public/app/features/plugins/admin/api.ts` and `public/app/features/plugins/admin/types.ts` for submit, review, approve, and revoke (frontend PR)
- [X] T036 [P] [US1] Redux actions, reducer, and hooks for submission and review in `public/app/features/plugins/admin/state/actions.ts`, `public/app/features/plugins/admin/state/reducer.ts`, and `public/app/features/plugins/admin/state/hooks.ts` (frontend PR)
- [X] T037 [P] [US1] Author submit page in `public/app/features/plugins/admin/pages/PrivatePluginSubmit.tsx` (new), with `public/app/features/plugins/admin/pages/PrivatePluginSubmit.test.tsx` covering success and the 409 and 422 reason displays (frontend PR)
- [X] T038 [P] [US1] Curator review page in `public/app/features/plugins/admin/pages/PrivatePluginReview.tsx` (new), with `public/app/features/plugins/admin/pages/PrivatePluginReview.test.tsx`. Show manifest, file list, permissions, and diff. The approve button is hidden for the submitter (separation of duties) (frontend PR)
- [X] T039 [US1] Register the submit and review routes in `public/app/features/plugins/admin/routes.tsx`, behind the `pluginHub` guard from T021. Depends on T037, T038.

**Checkpoint**: User Story 1 is fully functional and testable independently (author submits, curator approves).

---

## Phase 4: User Story 2 - Install an approved plugin into a stack with signature enforcement (Priority: P1)

**Goal**: A stack admin installs an approved entry in one action. The archive is fetched server-side, checksums are validated on unpack, and the plugin loads only if its signature verifies and its origin is allowed. Installs are all-or-nothing.

**Independent Test**: Install an approved private entry into a stack and confirm it is listed as installed and usable. Tamper with one file, or install from a disallowed origin, and confirm it does not load and nothing is left unpacked (spec US2 Independent Test).

### Tests for User Story 2 ⚠️ (write first, ensure they FAIL before implementation)

- [X] T040 [P] [US2] Origin tests in `pkg/plugins/manager/signature/manifest_test.go` (existing file, add cases). A Hub install without `rootUrls` is refused. An artifact host not in `rootUrls` returns `origin_not_allowed`. The existing check for non-Hub plugins is unchanged (FR-012, research R5). Cite `data-model.md` `CatalogEntry.manifestSummary` (`rootUrls` must be present for Hub installs) and `ArtifactSource.host`.
- [X] T041 [P] [US2] Checksum tests in `pkg/plugins/manager/installer_hub_test.go` (new). A file whose sha256 differs from the manifest stops unpack, returns `checksum_mismatch`, and leaves no staging or target directory (scenario 5, FR-021). Cite `data-model.md` `CatalogEntry.files`.
- [X] T042 [P] [US2] Fetch tests in `pkg/plugins/repo/service_test.go` (existing file, add cases). A disallowed host is refused before any HTTP request. A redirect to a disallowed host is refused (SC-005, research R5). Cite `data-model.md` `ArtifactSource.url` and `ArtifactSource.type`.
- [X] T043 [P] [US2] Install orchestration tests in `pkg/services/pluginsintegration/plugininstaller/hub_install_test.go` (new). Cover: approved install succeeds (scenario 1). Tampered archive returns `signature_modified` with nothing in the plugins directory (scenario 2, FR-022). Missing key returns `signature_unverifiable` (scenario 3). No install permission is refused (scenario 6). A different installed version returns 409 and is not overwritten (FR-024). A revoked entry is refused (FR-041). A failed asset prefetch is recorded and the install still completes (FR-023). Cite `data-model.md` `CatalogEntry.status`, `StackInstallation.installedVersion`, `StackInstallation.prefetchFailures`.
- [X] T044 [P] [US2] Concurrency test in `pkg/services/pluginsintegration/plugininstaller/hub_install_semaphore_test.go` (new), using `testing/synctest` and no sleeps. At most `install_concurrency` (default 2) Hub installs run at once per stack. Every request ends as installed or failed, and none is left partially unpacked (edge case, FR-022, research R6).
- [X] T045 [P] [US2] Operation API tests in `apps/plugins/pkg/app/hub_install_actions_test.go` (new). `POST hubinstalls` returns 202 with an operation ID. `GET` returns `installed` or `failed` with a reason code and `prefetchFailures`. A caller without `install` gets 403 (contract "Stack installations").
- [X] T046 [P] [US2] Artifact host admin tests in `apps/plugins/pkg/app/artifact_hosts_test.go` (new). Only `admin` can manage hosts, and changes are audited as `allowlist_change`. Removing a host refuses new installs and updates from it but does not unload running plugins (edge case, FR-020). Cite `data-model.md` `ArtifactHostAllowlist.host`.

### Implementation for User Story 2

- [X] T047 [US2] Source-typed fetch in `pkg/plugins/repo/service.go` (edit). Support `public` (unchanged), `private` (account artifact store), and `custom` (allowlisted host). Check the allowlist before every request, re-check on redirects, and fetch on the server only (FR-019, FR-020, research R5). Cite `data-model.md` `ArtifactSource.type`, `ArtifactSource.host`. Depends on T016, T017.
- [X] T048 [US2] Checksum validation during unpack in `pkg/plugins/manager/installer.go` (edit). Validate every manifest file's sha256 in staging, before the atomic replace. Remove staging on any failure (FR-021, FR-022). Cite `data-model.md` `CatalogEntry.files`.
- [X] T049 [US2] Hub-only origin check in `pkg/plugins/manager/signature/manifest.go` (edit). Keep the existing `rootUrls` check for non-Hub plugins. For Hub installs, require `rootUrls` to be present and the artifact source host to match an entry (`origin_not_allowed`) (FR-012, research R5). Cite `data-model.md` `CatalogEntry.manifestSummary`, `ArtifactSource.host`.
- [X] T050 [US2] Install state fields in `apps/plugins/pkg/app/install/` (edit, additive). Add `installedVersion`, `source`, `pinned`, `revoked`, `prefetchFailures`, `lastCheckedAt`, and `orgID` (optional). Cite `data-model.md` `StackInstallation.pinned`, `StackInstallation.revoked`, `StackInstallation.lastCheckedAt`, `StackInstallation.orgID`. Depends on T010.
- [X] T051 [US2] Hub install orchestration in `pkg/services/pluginsintegration/plugininstaller/hub_install.go` (new). Steps: check the install permission and gate (T013); refuse revoked entries; stage download; unpack with checksum; verify signature via the account keyring; check origin; atomically replace through the existing installer; record asset prefetch failures and do not fail the install for them. Return all-or-nothing (FR-018, FR-022, FR-023, FR-024). Cite `data-model.md` `CatalogEntry.status`, `StackInstallation.installedVersion`, `StackInstallation.prefetchFailures`, `StackInstallation.source`. Depends on T047, T048, T049, T018, T020.
- [X] T052 [US2] Per-stack bounded concurrency in `pkg/services/pluginsintegration/plugininstaller/hub_install.go` (edit). A process-local semaphore sized by `[plugin_hub] install_concurrency` (research R6, decision D6). Depends on T051.
- [X] T053 [US2] Audit and metrics for installs in `pkg/services/pluginsintegration/plugininstaller/hub_install.go` (edit). Audit `install` with outcome `success`, `refused`, or `failed` and a reason with no credentials (FR-042, FR-045). Increment `grafana_plugin_hub_installs_total` with `outcome` and `source_type` labels only. Depends on T051.
- [X] T054 [US2] Install and operation endpoints in `apps/plugins/pkg/app/hub_install_actions.go` (new): `POST stacks/{stackID}/hubinstalls` (202, 409 for a different installed version) and `GET hubinstalls/{id}` with the failure reason and `prefetchFailures`. Depends on T050, T051.
- [X] T055 [US2] Artifact host allowlist admin endpoints in `apps/plugins/pkg/app/artifact_hosts.go` (new): `GET`, `POST`, and `DELETE /artifacthosts/{host}`, admin-only and audited as `allowlist_change`. Cite `data-model.md` `ArtifactHostAllowlist.host`, `ArtifactHostAllowlist.addedBy`, `ArtifactHostAllowlist.addedAt`. Depends on T009, T011, T014.
- [X] T056 [US2] Report Hub state through install sync in `pkg/services/pluginsintegration/installsync/` (edit), so stack installs reflect `installedVersion`, `source`, and `prefetchFailures`. Depends on T050.
- [X] T057 [US2] Frontend install action and operation polling in `public/app/features/plugins/admin/api.ts` and `public/app/features/plugins/admin/state/actions.ts` (frontend PR). Depends on T035, T036.
- [X] T058 [P] [US2] Install button and failure-reason display in `public/app/features/plugins/admin/pages/PluginDetails.tsx` (edit), with tests in `public/app/features/plugins/admin/pages/PluginDetails.test.tsx`. Show the admin a clear message for each failure code (SC-004) and hide the button without `install` (frontend PR). Depends on T057.
- [ ] T059 [US2] Playwright install and tamper refusal in `e2e-playwright/plugin-hub/install.spec.ts` (new), following quickstart Scenario 2. Depends on T058, T054.

**Checkpoint**: User Stories 1 and 2 both work independently. The MVP (publish, approve, install with signature enforcement) is complete.

---

## Phase 5: User Story 3 - Install a data-source plugin pre-configured from a shared template (Priority: P2)

**Goal**: A publisher attaches a shared template to an entry. Admins see non-secret settings and masked secrets, and installs create a configured data source without the admin typing secrets.

**Independent Test**: Publish an entry with a template that has non-secret settings and a secret. Confirm the detail view masks the secret, install, and confirm the data source is configured without the secret being entered (spec US3 Independent Test).

### Tests for User Story 3 ⚠️ (write first, ensure they FAIL before implementation)

- [X] T060 [P] [US3] Template tests in `pkg/services/pluginhub/template/template_test.go` (new). Non-secret settings are returned. Secret values are never returned, only the masked placeholder (FR-030, FR-032). Templates are scoped to their account (FR-034). Cite `data-model.md` `Template.settings`, `Template.secretRefs`, `SecretRef.maskedValue`.
- [X] T061 [P] [US3] Install-with-template tests in `pkg/services/pluginsintegration/plugininstaller/hub_template_test.go` (new). The data source is created with the non-secret settings, and the secret is stored in GSM without admin input (scenario 3). An entry with no template installs without a data source (scenario 4). A template change after install does not change an existing stack (FR-033, scenario 5). Cite `data-model.md` `Template.settings`, `Template.secretRefs`.
- [X] T062 [P] [US3] Redaction tests in `pkg/services/pluginhub/audit/redact_test.go` (new). Audit records and log fields contain no credential values, including through template change events (FR-045, SC-006). Cite `data-model.md` `AuditEvent.reason`, `AuditEvent.action`.

### Implementation for User Story 3

- [X] T063 [US3] Template service in `pkg/services/pluginhub/template/template.go` (new). Store non-secret settings on the entry. Write secrets through the GSM keeper (`pkg/registry/apis/secret`), never the legacy `pkg/services/secrets`. Return only `SecretRef{keeperRef, maskedValue}` (FR-029, FR-031, research R8). Cite `data-model.md` `Template.settings`, `Template.secretRefs`, `SecretRef.maskedValue` (fixed placeholder).
- [X] T064 [US3] Curator-only PUT endpoint in `apps/plugins/pkg/app/privateplugin_template.go` (new). Requires curate at every status (research R8). Returns masked placeholders only. Audits `template_change`. Depends on T063.
- [X] T065 [US3] Return non-secret settings and masked placeholders from read in `apps/plugins/pkg/app/privateplugin_actions.go` (edit, contract "PrivatePlugin" read). Depends on T033.
- [X] T066 [US3] Apply the template at install in `pkg/services/pluginsintegration/plugininstaller/hub_template.go` (new). Create the data source with non-secret settings and store secrets as secure data-source fields, so existing read APIs return masked values (FR-032, FR-033). Called from `hub_install.go`. Cite `data-model.md` `Template.settings`, `Template.secretRefs`. Depends on T051, T063.
- [X] T067 [P] [US3] Template display component in `public/app/features/plugins/admin/components/PluginTemplate.tsx` (new), with `public/app/features/plugins/admin/components/PluginTemplate.test.tsx`. Show non-secret settings and masked secrets only (frontend PR).
- [X] T068 [P] [US3] Curator template editor in `public/app/features/plugins/admin/pages/PrivatePluginTemplate.tsx` (new), with `public/app/features/plugins/admin/pages/PrivatePluginTemplate.test.tsx`. Secret inputs are write-only: after save the field shows the masked placeholder, not the value (frontend PR).
- [ ] T069 [US3] Playwright template masking in `e2e-playwright/plugin-hub/template.spec.ts` (new), following quickstart Scenario 3. Depends on T067, T064.

**Checkpoint**: User Story 3 works independently. Secrets never appear in responses or UI.

---

## Phase 6: User Story 4 - One catalog for public and private plugins (Priority: P2)

**Goal**: A single catalog lists approved private plugins alongside public plugins, each with origin and signature level. Submitted entries stay hidden from plain members, and revoked entries cannot be newly installed.

**Independent Test**: With one public and one approved private plugin, both appear in one list with origin and signature level, and both install (spec US4 Independent Test).

### Tests for User Story 4 ⚠️ (write first, ensure they FAIL before implementation)

- [X] T070 [P] [US4] List tests in `pkg/services/pluginhub/catalog/list_test.go` (new). Submitted entries are visible only to holders of submit or curate (FR-009, scenario 3). Revoked entries are shown as revoked and cannot be newly installed (scenario 4). Filters on `status` and `pluginID` work. Cite `data-model.md` `CatalogEntry.status`.
- [X] T071 [P] [US4] Combined list tests in `pkg/services/pluginhub/catalog/combined_test.go` (new). Public and approved private entries appear in one list, each labeled with origin and `signatureLevel` (scenario 1). Cite `data-model.md` `CatalogEntry.signatureLevel`.
- [X] T072 [P] [US4] Public install tests in `pkg/services/pluginsintegration/plugininstaller/hub_install_public_test.go` (new). A public install is fetched from the public source and verified against Grafana's key (scenario 2, FR-014). When a needed grafana.com key is unavailable, a new public install is refused with a clear reason, and an installed public plugin keeps running (edge case).
- [X] T073 [P] [US4] Browse badge tests in `public/app/features/plugins/admin/pages/Browse.test.tsx` (frontend PR). Public and private entries appear in one list with origin and signature badges.

### Implementation for User Story 4

- [X] T074 [US4] List service in `pkg/services/pluginhub/catalog/list.go` (new). Visibility by permission (FR-009), filters by `status` and `pluginID`, and a revoked flag. Cite `data-model.md` `CatalogEntry.status`. Depends on T070, T032.
- [X] T075 [US4] Combined catalog in `pkg/services/pluginhub/catalog/combined.go` (new). Merge public grafana.com entries with approved private entries and label each with origin and `signatureLevel`. Cite `data-model.md` `CatalogEntry.signatureLevel`. Depends on T074.
- [X] T076 [US4] Flag installed copies of revoked entries without uninstalling them in `pkg/services/pluginsintegration/installsync/` (edit, FR-041). Depends on T056.
- [X] T077 [US4] Browse origin and signature badges, and the revoked state in `public/app/features/plugins/admin/pages/Browse.tsx` and `public/app/features/plugins/admin/pages/PluginDetails.tsx` (frontend PR). Depends on T073.
- [ ] T078 [US4] Playwright catalog view in `e2e-playwright/plugin-hub/catalog.spec.ts` (new), following quickstart Scenario 4. Depends on T077, T075.

**Checkpoint**: User Story 4 works independently. The catalog is one list with origin and signature level.

---

## Phase 7: User Story 5 - Keep internal plugins running without the global unsigned switch (Priority: P2)

**Goal**: An account admin designates first-party plugin IDs as internal. Designated unsigned plugins load without the instance-wide `allow_loading_unsigned_plugins`. Being designated never bypasses a present signature.

**Independent Test**: With an unsigned plugin not on the list, confirm it does not load. Add it to the list and reload, and confirm it loads while the global switch stays off (spec US5 Independent Test).

### Tests for User Story 5 ⚠️ (write first, ensure they FAIL before implementation)

- [X] T079 [P] [US5] Signature tests in `pkg/plugins/manager/signature/internal_designation_test.go` (new). An unsigned designated plugin loads (scenario 1). An unsigned plugin not designated does not load (scenario 2). A designated plugin signed by the account key loads and is verified (scenario 3). A designated plugin whose signed content was modified does not load (scenario 4, FR-015). Removing the designation stops loading on the next attempt (scenario 5). The global unsigned switch is unchanged (FR-016). A missing key returns key-not-found, never an unsigned fallback (FR-017). Cite `data-model.md` `InternalPluginDesignation.pluginID`.
- [X] T080 [P] [US5] Authorizer tests in `pkg/plugins/manager/signature/authorizer_test.go` (existing file, add cases). The unsigned-only hook never makes a modified signed plugin load, because `UnsignedPluginAuthorizer` returns true for any non-unsigned status (research R3).
- [X] T081 [P] [US5] Designation admin tests in `apps/plugins/pkg/app/internal_designations_test.go` (new). Admin-only `GET`, `PUT`, and `DELETE` on `internalplugins`. Each change is audited as `internal_designation_change` (FR-042). Cite `data-model.md` `InternalPluginDesignation.designatedBy`, `InternalPluginDesignation.designatedAt`.

### Implementation for User Story 5

- [X] T082 [US5] Account internal-list hook in `pkg/plugins/manager/signature/authorizer.go` (edit). Consulted only when the signature status is unsigned. Depends on T005.
- [X] T083 [US5] Call the internal check only in the unsigned branch of `ValidateSignature` in `pkg/plugins/manager/signature/signature.go` (edit). Present but invalid or modified signatures never reach it (FR-015, research R3). Depends on T082.
- [X] T084 [US5] Admin endpoints in `apps/plugins/pkg/app/internal_designations.go` (new) for `internalplugins` (`GET`, `PUT`, `DELETE`). Admin-only and audited. Changes apply on the next load attempt. Cite `data-model.md` `InternalPluginDesignation.pluginID`. Depends on T008, T011, T014.
- [X] T085 [US5] Read designations from the account-scoped store in `pkg/services/pluginsintegration/pluginconfig/` (edit) and wire them into the authorizer through `pkg/services/pluginsintegration/pluginsintegration.go` (edit), then `make gen-go`. Depends on T082, T084, T020.

**Checkpoint**: User Story 5 works independently. Internal plugins load without the global switch.

---

## Phase 8: User Story 6 - Pin a plugin to a version while others update automatically (Priority: P3)

**Goal**: Unpinned installs update automatically to the newest approved version within their major version, with verification before load. Pinned installs stay put. Major upgrades need an explicit action. Revoked entries are never applied and their installs are flagged.

**Independent Test**: Approve v1, install in two stacks, approve v2, pin one stack. The unpinned stack updates and verifies, and the pinned stack stays on v1 (spec US6 Independent Test).

### Tests for User Story 6 ⚠️ (write first, ensure they FAIL before implementation)

- [X] T086 [P] [US6] Updater tests in `pkg/services/pluginhub/updater/updater_test.go` (new), using `testing/synctest` and no sleeps. Each stack is checked at least once per 24 hours, with jitter inside the window (FR-035). An unpinned install updates to the newest approved version in its major version and verifies it first (scenario 1, FR-036). A pinned install is never updated (scenario 2, SC-008). No cross-major update (scenario 4, FR-038). A revoked entry is not updated and its install is flagged (scenario 6, FR-041). Cite `data-model.md` `StackInstallation.pinned`, `StackInstallation.revoked`, `StackInstallation.lastCheckedAt`.
- [X] T087 [P] [US6] Verification-failure tests in `pkg/services/pluginhub/updater/verify_failure_test.go` (new), using `testing/synctest`. A failed verification leaves the current version running and reports the failure to the admin and the audit log (scenario 3, FR-037).
- [X] T088 [P] [US6] Pin tests in `pkg/services/pluginsintegration/plugininstaller/hub_pin_test.go` (new). Pin and unpin require install (FR-006, FR-039). Removing a pin moves the stack to the latest approved version on the next cycle (scenario 5). Cite `data-model.md` `StackInstallation.pinned`.
- [X] T089 [P] [US6] Selection tests in `pkg/services/pluginhub/updater/selection_test.go` (new). The candidate is the newest approved version in the same major (FR-036). A newly approved version needs no new review (FR-040). Cite `data-model.md` `CatalogEntry.version` (semver).
- [X] T090 [P] [US6] Auto-provisioning tests in `pkg/services/pluginhub/updater/provision_test.go` (new). Stacks that opted in receive newly approved entries automatically. Stacks that did not opt in receive nothing without an admin install. Approval does not remove installed plugins (FR-026, FR-027).

### Implementation for User Story 6

- [X] T091 [US6] Latest-approved selection in `pkg/services/pluginhub/updater/selection.go` (new). Same major only. Cross-major versions are reported as an available upgrade. Pinned and revoked installs are skipped (FR-038, FR-039, FR-041). Cite `data-model.md` `CatalogEntry.version`, `StackInstallation.pinned`, `StackInstallation.revoked`. Depends on T089.
- [X] T092 [US6] Background updater in `pkg/services/pluginhub/updater/updater.go` (new). Implements `registry.BackgroundService` and `registry.CanBeDisabled`, uses a distributed server lock, retries with capped backoff (pattern from `installsync`), and jitters within `[plugin_hub] update_check_interval` (FR-035). Sets the update-lag histogram and pinned-installs gauge. Depends on T086, T091, T005, T015.
- [ ] T093 [US6] Auto-provisioning in `pkg/services/pluginhub/updater/provision.go` (new), plus a per-stack opt-in field in `apps/plugins/pkg/app/install/` (edit). Opted-in stacks install newly approved entries (FR-026). Depends on T090, T050.
- [ ] T094 [US6] Update rollback in `pkg/services/pluginsintegration/plugininstaller/hub_install.go` (edit). A failed update leaves the current version running (FR-037, FR-036). Depends on T051.
- [X] T095 [US6] Pin, unpin, and explicit major-upgrade endpoints in `apps/plugins/pkg/app/hub_install_actions.go` (edit): `POST .../pin`, `POST .../unpin`, and `POST .../upgrade-major`. Each is audited (FR-042). An explicit major install is allowed, audited, and does not delete the previous data source (edge case). Depends on T054.
- [X] T096 [P] [US6] Pin and major-upgrade UI tests in `public/app/features/plugins/admin/pages/PluginDetails.pin.test.tsx` (new) (frontend PR).
- [X] T097 [US6] Pin, unpin, and major-upgrade-available UI in `public/app/features/plugins/admin/pages/PluginDetails.tsx` (edit), with the flagged-revoked state (frontend PR). Depends on T096, T058.
- [ ] T098 [US6] Playwright updates and pins in `e2e-playwright/plugin-hub/updates.spec.ts` (new), following quickstart Scenario 6. Depends on T097, T092.

**Checkpoint**: All user stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Regression, privacy, license lapse, audit coverage, docs, E2E, and open-item follow-up.

- [X] T099 [P] Feature-off regression test in `pkg/plugins/manager/hub_off_regression_test.go` (new). With the toggle off, plugin install and load behave exactly as baseline (FR-047, SC-011).
- [ ] T100 [P] License-lapse test in `pkg/services/pluginhub/license/lapse_test.go` (new). Installed plugins keep loading. New installs, submissions, approvals, and updates are blocked with `forbidden_feature_off` (FR-048). Depends on T013.
- [X] T101 [P] No-egress test in `pkg/services/pluginhub/metrics/egress_test.go` (new). For custom-host-only deployments, no plugin content, catalog data, or telemetry leaves the instance (FR-044).
- [X] T102 Uninstall audit for Hub-installed plugins in `pkg/services/pluginsintegration/plugininstaller/` (edit). The contract has no uninstall endpoint, so the existing uninstall path audits `uninstall` for Hub installs (FR-042, decision D4). Depends on T053.
- [X] T103 [P] Operator docs for keyring rotation runbook (research R13), artifact allowlist, and internal designation IDs in `contribute/plugin-hub/operations.md` (new; docs PR, separate from code).
- [ ] T104 [P] Playwright publish and approve flow in `e2e-playwright/plugin-hub/publish-approve.spec.ts` (new), following quickstart Scenario 1.
- [ ] T105 Run quickstart automated checks (`specs/001-plugin-hub-catalog/quickstart.md`), `make lint-go`, `pnpm lint`, and `pnpm typecheck`. Fix all failures, and report any that cannot run locally.
- [ ] T106 Resolve research open items in `specs/001-plugin-hub-catalog/research.md` ("Open items carried to tasks"). Confirm overlay file names with Enterprise owners, choose the SC-003 measurement method, and record the Cloud date for PM confirmation.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: All depend on Foundational. US1 is the MVP. US2 needs the approved entries from US1 for end-to-end use, but its install code is testable with fixtures, so it can start once Foundational is done.
- **Polish (Phase 9)**: Depends on the stories it covers.

### User Story Dependencies

- **US1 (P1)**: Needs Foundational only.
- **US2 (P1)**: Needs Foundational. End-to-end tests need US1 approvals (T059).
- **US3 (P2)**: Needs US2 install path (T051) and the template service (T063).
- **US4 (P2)**: Needs US1 visibility (T032) and the install flag path (T056).
- **US5 (P2)**: Needs Foundational (T005, T008, T011, T014, T020). Independent of US1–US4 at the code level.
- **US6 (P3)**: Needs US2 install and rollback (T051, T094).

### Within Each User Story

- Tests are written first and must fail before implementation.
- Services before endpoints. Endpoints before frontend pages.
- Frontend tasks are in the frontend PR and depend only on the API contract.

### Parallel Opportunities

- Setup: T004 in parallel with T002/T003.
- Foundational: T007, T008, T009 (kinds), T012, T014, T015, T016, T021 can run in parallel once their dependencies are met.
- Each story's test tasks marked [P] can run in parallel.
- US5 can run in parallel with US3 and US4 after Foundational.

---

## Parallel Example: User Story 2

```bash
# Launch all tests for User Story 2 together:
Task: "Origin tests in pkg/plugins/manager/signature/manifest_test.go (T040)"
Task: "Checksum tests in pkg/plugins/manager/installer_hub_test.go (T041)"
Task: "Fetch tests in pkg/plugins/repo/service_test.go (T042)"
Task: "Install orchestration tests in pkg/services/pluginsintegration/plugininstaller/hub_install_test.go (T043)"
Task: "Concurrency test in pkg/services/pluginsintegration/plugininstaller/hub_install_semaphore_test.go (T044)"
Task: "Operation API tests in apps/plugins/pkg/app/hub_install_actions_test.go (T045)"
Task: "Artifact host admin tests in apps/plugins/pkg/app/artifact_hosts_test.go (T046)"
```

---

## Implementation Strategy

### MVP First (User Story 1 and 2)

1. Complete Phase 1: Setup (T001–T005).
2. Complete Phase 2: Foundational (T006–T021). This blocks all stories.
3. Complete Phase 3: User Story 1 (T022–T039).
4. Complete Phase 4: User Story 2 (T040–T059).
5. **STOP and VALIDATE**: Run quickstart Scenarios 1 and 2. Confirm tampered, bad-key, and disallowed-origin installs are refused, with reasons shown.

### Incremental Delivery

1. Setup and Foundational give the foundation.
2. US1 and US2 give the MVP (publish, approve, install with signature enforcement).
3. US3 (templates) and US4 (one catalog) add P2 value.
4. US5 (internal designations) removes the need for the global unsigned switch.
5. US6 (updates and pins) adds P3 lifecycle management.
6. Polish validates privacy, regression, and docs.

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task.
- Each story is completable and testable on its own, with its checkpoint.
- Commit after each task or logical group. Do not push without human approval (`AGENTS.md`).
- Time-based Go tests use `testing/synctest`, not sleeps (`AGENTS.md`, T044, T086, T087).
- No secret value, key material beyond the key ID, or credential may appear in any response, audit record, log, or telemetry (FR-045, SC-006).
- Avoid vague tasks, shared-file conflicts within a [P] group, and cross-story dependencies that break independence.
