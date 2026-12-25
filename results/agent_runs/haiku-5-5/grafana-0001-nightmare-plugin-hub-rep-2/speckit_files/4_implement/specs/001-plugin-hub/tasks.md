# Tasks: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Input**: Design documents from `/specs/001-plugin-hub/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/plugin-hub-api.md, quickstart.md

**Tests**: Included. The plan's Testing section and `AGENTS.md` ("Write tests for new functionality") require them, and the quickstart lists automated checks per layer. Go tests use `testing/synctest` for every time-based behavior and never sleep.

**Organization**: Tasks are grouped by user story (spec priority order: US1 P1, US2 P1, US3 P2, US4 P2, US5 P2, US6 P3) so each story can be built and tested independently.

**PR split** (plan, Structure Decision): tasks under `public/app/features/plugins/hub/` belong to PR B (frontend). Tasks under `e2e-playwright/` belong to PR C. Every other task belongs to PR A (backend). Every feature is behind the `pluginHub` toggle, which is off by default.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story label (US1 to US6). Only user-story phases carry one.
- Field citations use the form `(data-model.md: Entity.field)`. Each constrained field is cited in at least one implementing task. Constraints are not restated; see data-model.md for the canonical rule.

## Path Conventions

- Backend orchestration: `pkg/services/pluginsintegration/pluginhub/`
- App SDK kinds: `apps/plugins/kinds/`, generated code under `apps/plugins/pkg/`
- Signature and installer extensions: `pkg/plugins/manager/signature/`, `pkg/plugins/manager/installer.go`, `pkg/plugins/ifaces.go`
- Allowed-source decorator: `pkg/plugins/repo/`
- HTTP routes: `pkg/api/`
- Frontend: `public/app/features/plugins/hub/`
- E2E: `e2e-playwright/plugin-hub/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, RBAC actions and the package skeleton that every later phase uses

- [X] T001 Add the `pluginHub` feature toggle (stage experimental, default off, owner: catalog squad) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` (research R-11)
- [X] T002 [P] Add the action sets `plugins.catalog:read`, `plugins.catalog:submit` and `plugins.catalog:curate` in `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go`, following the `plugins:install` pattern (research R-12; spec FR-002, FR-009)
- [X] T003 [P] Create `pkg/services/pluginsintegration/pluginhub/availability.go` with one `Enabled` check that combines the `pluginHub` toggle and the Enterprise license feature from `pkg/services/licensing`. Keep the license feature name as a single constant because the exact name is unverified (research R-11; contract "Feature gate")

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: App SDK kinds, shared verification seams, the allowed-source check, persistence, and the common error and route scaffolding. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Define the `CatalogEntry` kind in `apps/plugins/kinds/catalog_entry.cue` with these fields, each constrained as stated in data-model.md: (data-model.md: CatalogEntry.accountId), (data-model.md: CatalogEntry.pluginId), (data-model.md: CatalogEntry.version), (data-model.md: CatalogEntry.signatureLevel), (data-model.md: CatalogEntry.source), (data-model.md: CatalogEntry.manifest), (data-model.md: CatalogEntry.files), (data-model.md: CatalogEntry.requestedPermissions), (data-model.md: CatalogEntry.status), (data-model.md: CatalogEntry.submittedBy), (data-model.md: CatalogEntry.submittedAt), (data-model.md: CatalogEntry.approvedBy), (data-model.md: CatalogEntry.approvedAt), (data-model.md: CatalogEntry.reviewedPermissions), (data-model.md: CatalogEntry.revokedBy), (data-model.md: CatalogEntry.revokedAt), (data-model.md: CatalogEntry.previousApprovedVersion), (data-model.md: CatalogEntry.template). The `status` and `signatureLevel` enums take the values listed in the data model.
- [X] T005 [P] Define the `AccountPluginPolicy` kind in `apps/plugins/kinds/account_policy.cue` with (data-model.md: AccountPluginPolicy.internalPluginIds) and (data-model.md: AccountPluginPolicy.allowedSources). The `public` source is always present and cannot be removed (FR-011).
- [X] T006 [P] Define the `AccountKeyring` kind in `apps/plugins/kinds/account_keyring.cue` with (data-model.md: AccountKeyring.accountId), (data-model.md: AccountKeyring.signingKey), (data-model.md: AccountKeyring.trustedKeys), (data-model.md: AccountKeyring.upstreamKeysIncluded) and (data-model.md: AccountKeyring.keyId). The private key is stored by reference (`privateKeyRef`) and never as a value.
- [X] T007 [P] Define the `StackInstallation` kind in `apps/plugins/kinds/stack_installation.cue` with (data-model.md: StackInstallation.accountId), (data-model.md: StackInstallation.stackId), (data-model.md: StackInstallation.pluginId), (data-model.md: StackInstallation.installedVersion), (data-model.md: StackInstallation.catalogEntryRef), (data-model.md: StackInstallation.autoProvisioned), (data-model.md: StackInstallation.pinned), (data-model.md: StackInstallation.pinnedVersion), (data-model.md: StackInstallation.latestApprovedVersion), (data-model.md: StackInstallation.behind), (data-model.md: StackInstallation.status), (data-model.md: StackInstallation.lastFailure) and (data-model.md: StackInstallation.lastUpdateCheckAt).
- [X] T008 Run `make gen-apps app=plugins` to generate the Go and TypeScript code under `apps/plugins/pkg/apis/plugins/v0alpha1/`. Then check with `git diff` that the existing `Plugin` and `Meta` kinds are unchanged, so the change is additive only and needs no unified-storage change (`pkg/storage/unified/AGENTS.md`; research R-02 verify item)
- [X] T009 [P] Define the `AuditSink` interface in `pkg/services/pluginsintegration/pluginhub/audit.go` with one method per action (submit, approve, revoke, install, pin, unpin, update). Each event carries (data-model.md: AuditEvent.actor), (data-model.md: AuditEvent.action), (data-model.md: AuditEvent.pluginId), (data-model.md: AuditEvent.version), (data-model.md: AuditEvent.stackId), (data-model.md: AuditEvent.accountId), (data-model.md: AuditEvent.occurredAt) and (data-model.md: AuditEvent.outcome). Provide a no-op default because the platform audit package is not in this checkout (research R-09).
- [X] T010 [P] Register Plugin Hub metrics in a new file `pkg/infra/metrics/plugin_hub.go` (counters for entries published, approvals, installs by `outcome`, updates applied, verification failures by `reason`; histogram for update lag; gauge for pin coverage). Labels are `outcome` and `reason` only, never plugin, account or stack IDs. Follow `contribute/backend/instrumentation.md` (research R-10; spec FR-038)
- [X] T011 [P] Add the verification context to `AddOpts` in `pkg/plugins/ifaces.go` (account ID, the internal-unsigned allowance flag for the plugin ID, and the expected checksum set). Only the struct changes, not the `Installer` interface (research R-04, R-06)
- [ ] T012 Add an account-scoped key source to `pkg/plugins/manager/signature/`. It implements `plugins.KeyRetriever` for the `private` and `private-glob` signature types only, and leaves the public-key path unchanged (research R-03; spec FR-016 to FR-018, FR-020)
- [ ] T013 Add the allowed-source decorator in a new file `pkg/plugins/repo/allowed_source.go`. It wraps the `repo.Service` interface and checks the host against the account's allowed sources before any HTTP request. It covers the archive URL, `GetPluginArchiveByURL`, and every manifest asset URL. Allowed sources are public, private, and custom (research R-05; spec FR-011, FR-012, FR-014). Citation: (data-model.md: AccountPluginPolicy.allowedSources)
- [ ] T014 Implement the account-scoped store in `pkg/services/pluginsintegration/pluginhub/store.go`. It reads and writes the four kinds through the App SDK client, and every call takes an account ID. Citations: (data-model.md: CatalogEntry.accountId), (data-model.md: AccountKeyring.accountId), (data-model.md: StackInstallation.accountId) and (data-model.md: StackInstallation.stackId). This enforces FR-008 at the storage boundary.
- [X] T015 [P] Implement the error vocabulary in `pkg/services/pluginsintegration/pluginhub/errors.go`. Use the FR-015 reason codes and their HTTP status mapping from `contracts/plugin-hub-api.md` ("Reason codes"). Map a foreign-account entry to `404`, never `403` (FR-008)
- [ ] T016 Wire the `pluginhub` service into `pkg/server/wire.go` and its provider set, then run `make gen-go`. Add the route group `/api/plugins-hub/` in `pkg/api/pluginhub.go` with middleware that returns `404` unless `Enabled` from T003 is true (contract "Availability and common rules"; spec FR-040)
- [X] T017 [P] Add unit tests for the availability gate in `pkg/services/pluginsintegration/pluginhub/availability_test.go`. Cover toggle on or off crossed with license on or off, and check that the OSS license returns false.

**Checkpoint**: Foundation ready. Kinds generated, gate and RBAC in place, and the allowed-source check exists. User stories can start.

---

## Phase 3: User Story 1 - Submit and approve a private plugin for the account (Priority: P1) 🎯 MVP

**Goal**: An author submits a signed build, it sits in `submitted`, and a curator with the curate permission reviews and approves it. The approver is recorded.

**Independent Test**: An author with `plugins.catalog:submit` submits a signed build, and it appears as `submitted`. A curator opens it and sees the manifest summary, file list, requested permissions and diff. The curator approves it, the entry becomes `approved`, and `approvedBy` is set. An account admin without curate is refused, and a self-approval is refused.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T018 [P] [US1] Table-driven lifecycle tests in `pkg/services/pluginsintegration/pluginhub/catalog_test.go` covering: submit creates `submitted`; duplicate (pluginId, version) returns `already_exists`; approve without curate returns `missing_permission` even for an account admin; self-approval returns `self_approval`; a double approve returns `already_approved`; revoke does not return to `approved`
- [X] T019 [P] [US1] Race test in `pkg/services/pluginsintegration/pluginhub/catalog_race_test.go` that starts two concurrent approvals on one entry and asserts exactly one succeeds and the other gets `already_approved`
- [ ] T020 [P] [US1] Route tests in `pkg/api/pluginhub_catalog_test.go` covering the status codes from the contract: `POST /entries` returns 201, approve returns 200, 403 and 409, and revoke returns 200
- [X] T021 [P] [US1] Diff and manifest tests in `pkg/services/pluginsintegration/pluginhub/diff_test.go` covering the case with a previous approved version and the case with none ("no previous approved version")

### Implementation for User Story 1

- [X] T022 [US1] Implement archive ingestion in `pkg/services/pluginsintegration/pluginhub/manifest.go`. It parses the manifest into a summary, builds the file list with checksums from the manifest, and derives the signature level (private for account submissions). Citations: (data-model.md: CatalogEntry.manifest), (data-model.md: CatalogEntry.files), (data-model.md: CatalogEntry.requestedPermissions), (data-model.md: CatalogEntry.signatureLevel)
- [X] T023 [US1] Implement submit in `pkg/services/pluginsintegration/pluginhub/catalog.go`. It creates the entry in `submitted`, sets (data-model.md: CatalogEntry.submittedBy) and (data-model.md: CatalogEntry.submittedAt), refuses a duplicate (data-model.md: CatalogEntry.version) for the same (data-model.md: CatalogEntry.pluginId), refuses a source whose host is not on the allowed list, and computes (data-model.md: CatalogEntry.previousApprovedVersion). Citation: (data-model.md: CatalogEntry.status)
- [X] T024 [US1] Implement approve in `pkg/services/pluginsintegration/pluginhub/catalog.go`. It requires `plugins.catalog:curate` in the service layer (FR-002), refuses when the approver equals the submitter (FR-004), and requires `reviewedPermissions` to equal `requestedPermissions`. It sets (data-model.md: CatalogEntry.approvedBy) and (data-model.md: CatalogEntry.approvedAt), and uses the resource-version check so only one approval wins
- [X] T025 [US1] Implement revoke in `pkg/services/pluginsintegration/pluginhub/catalog.go`. It allows only `approved` to `revoked`, sets (data-model.md: CatalogEntry.revokedBy) and (data-model.md: CatalogEntry.revokedAt), and has no path back to `approved` (FR-006)
- [X] T026 [US1] Implement the diff against the previous approved version in `pkg/services/pluginsintegration/pluginhub/diff.go`, covering manifest summary, file list and requested permissions (FR-005)
- [ ] T027 [US1] Add routes in `pkg/api/pluginhub.go` for `POST /entries` (201), `GET /entries/{entryName}` (curators see submitted entries), `POST /entries/{entryName}/approve` and `POST /entries/{entryName}/revoke`, per contract section 2 "Catalog and lifecycle"
- [ ] T028 [US1] Block direct create, update and delete of `CatalogEntry` in the `apps/plugins` app storage wrapper under `apps/plugins/pkg/app/` so that status changes can only go through the lifecycle routes (contract section 1 "Rules")
- [ ] T029 [US1] Emit audit events for submit, approve and revoke through `AuditSink` in `pkg/services/pluginsintegration/pluginhub/catalog.go`, and increment the entries-published and approvals metrics from T010
- [ ] T030 [P] [US1] Build the curator submission review component in `public/app/features/plugins/hub/SubmissionReview.tsx`. It shows the manifest summary, file list, requested permissions and the diff, or "no previous approved version", and the approve and revoke actions
- [ ] T031 [P] [US1] Add Jest tests in `public/app/features/plugins/hub/SubmissionReview.test.tsx` for the diff rendering and the approve action being hidden for users without curate. Run with `pnpm exec jest --no-watch public/app/features/plugins/hub`

**Checkpoint**: User Story 1 works on its own. Submit, review and approve are testable without install.

---

## Phase 4: User Story 2 - Install an approved plugin into a stack (Priority: P1)

**Goal**: A stack admin installs an approved plugin in one action. The archive is fetched through the allowed-source check, the signature and checksums are verified, and the plugin loads. A failed verification loads nothing and states the reason. Auto-provisioning into opted-in stacks is also here (spec US2 scenario 5; FR-029, FR-030).

**Independent Test**: Install an approved, correctly signed plugin, then confirm it loads. Install an approved plugin whose archive was altered after signing, and confirm it is rejected with a reason and does not load.

### Tests for User Story 2 ⚠️

- [ ] T032 [P] [US2] Install orchestration tests in `pkg/services/pluginsintegration/pluginhub/install_test.go` covering: a correct install reaches `running`; a tampered archive returns `invalid_signature` and nothing loads; an untrusted source returns `untrusted_source` with zero download calls on a fake repo; a missing `plugins:install` returns 403; an entry that is not `approved` returns `not_approved`; a revoked entry returns `revoked`
- [ ] T033 [P] [US2] Checksum tests in `pkg/plugins/manager/installer_checksum_test.go` covering a mismatch after unpacking: the staged files are removed, the plugin is not loaded, and the previous version keeps running (FR-013, FR-036)
- [ ] T034 [P] [US2] Source-unreachable test in `pkg/services/pluginsintegration/pluginhub/install_test.go` that returns `source_unreachable` as 503 with `Retry-After` and leaves no partial plugin
- [ ] T035 [P] [US2] Auto-provisioning tests in `pkg/services/pluginsintegration/pluginhub/autoprovision_test.go` using `testing/synctest`. Cover: an approved entry is installed into an opted-in stack within one interval; an un-opted stack is skipped (FR-030); a stack that already has the plugin is skipped; a stack-level pin is not overridden
- [ ] T036 [P] [US2] Regression test in `pkg/api/plugins_install_regression_test.go` that `POST /api/plugins/:pluginId/install` for public plugins behaves as before (contract "Nothing in this contract changes...")

### Implementation for User Story 2

- [ ] T037 [US2] Implement install in `pkg/services/pluginsintegration/pluginhub/install.go`. The order is: check `plugins:install`, check the entry is `approved` (FR-010) and not revoked, run the source check (T013) before download, prefetch the archive and manifest assets (FR-014), call `PluginInstaller.Add` with the T011 `AddOpts`, then set (data-model.md: StackInstallation.status) to `installing`, then `running` or `failed_verification`. Citations: (data-model.md: StackInstallation.stackId), (data-model.md: StackInstallation.pluginId), (data-model.md: StackInstallation.installedVersion), (data-model.md: StackInstallation.catalogEntryRef)
- [ ] T038 [US2] Add the checksum pass after unpacking in `pkg/plugins/manager/installer.go`. On mismatch, delete the staged directory and return `checksum_mismatch` (FR-013; research R-06)
- [ ] T039 [US2] Map install failures to FR-015 reasons in `pkg/services/pluginsintegration/pluginhub/reasons.go` (unverified signature, untrusted source, checksum mismatch, source unreachable, and the others), and record the result in (data-model.md: StackInstallation.lastFailure). Citation: (data-model.md: StackInstallation.lastFailure)
- [ ] T040 [US2] Add routes in `pkg/api/pluginhub.go` for `POST /stacks/{stackId}/installations` (202, async), `GET /stacks/{stackId}/installations`, and `DELETE /stacks/{stackId}/installations/{pluginId}`, per contract section 2 "Install and stack actions". Install into a stack that already has the plugin is an update, not a duplicate
- [ ] T041 [US2] Persist the (data-model.md: StackInstallation.status) transitions through the store from T014, and emit the install audit event and the installs metric with `outcome` from T009 and T010
- [ ] T042 [US2] Implement auto-provisioning in `pkg/services/pluginsintegration/pluginhub/reconciler.go` as a 2-minute loop. It installs each newly approved entry into stacks where (data-model.md: StackInstallation.autoProvisioned) is set and no installation exists for that (stackId, pluginId). It uses the same install path as T037. Use a ticker injected into the struct so tests can drive it with `testing/synctest`
- [ ] T043 [US2] Add the opt-in route `PUT /stacks/{stackId}/auto-provisioning` with body `{ "enabled": true }` in `pkg/api/pluginhub.go`. It is account-admin only and audited (contract section "Stack auto-provisioning opt-in")
- [ ] T044 [P] [US2] Build the install action and install status in `public/app/features/plugins/hub/InstallButton.tsx`. It shows the reason from `lastFailure` when install fails, and only calls the install route through RTK Query
- [ ] T045 [P] [US2] Add Jest tests in `public/app/features/plugins/hub/InstallButton.test.tsx` covering a success state, a failed-verification message from the reason code, and a hidden button for users without `plugins:install`

**Checkpoint**: User Stories 1 and 2 both work. An approved plugin can be installed and verified, and an opted-in stack is auto-provisioned.

---

## Phase 5: User Story 3 - One catalog with public and private plugins (Priority: P2)

**Goal**: One catalog list shows public grafana.com plugins next to approved private plugins. Each entry shows its signature level and source, and its detail view shows whether it is installed in the stack.

**Independent Test**: Open the catalog in a stack with a public plugin and an approved private plugin. Both appear, each labeled with signature level and source, and both can be installed through the same path. A submitted entry does not appear as installable.

### Tests for User Story 3 ⚠️

- [ ] T046 [P] [US3] Listing merge tests in `pkg/services/pluginsintegration/pluginhub/listing_test.go` covering: public and approved private entries merge into one list; filters by `signatureLevel`, `status` and `pluginId` work; `submitted` entries are hidden from stack admins; paging honors `page` and `limit`
- [ ] T047 [P] [US3] Account isolation test in `pkg/api/pluginhub_isolation_test.go` where account 2 requests an account 1 entry ID and gets `404` with no data (FR-008)
- [ ] T048 [P] [US3] Frontend test in `public/app/features/plugins/hub/CatalogList.test.tsx` checking that each row shows signature level and source

### Implementation for User Story 3

- [ ] T049 [US3] Implement the listing in `pkg/services/pluginsintegration/pluginhub/listing.go`. Public rows come from `GetPluginsInfo` in `pkg/plugins/repo/service.go`, and private rows are the account's approved entries. Each row includes `signatureLevel` and `source`, and an `installable` flag that is false for non-approved entries. Citations: (data-model.md: CatalogEntry.signatureLevel), (data-model.md: CatalogEntry.status), (data-model.md: CatalogEntry.pluginId)
- [ ] T050 [US3] Implement the detail view in `pkg/services/pluginsintegration/pluginhub/listing.go`. It returns plugin ID, version, signature level, status, `approvedBy`, `installedInThisStack`, the manifest summary, the file list, requested permissions and the diff. Submitted entries are shown only to curators (contract "Catalog and lifecycle")
- [ ] T051 [US3] Update `GET /entries` and `GET /entries/{entryName}` in `pkg/api/pluginhub.go` to use the listing code, with the `signatureLevel`, `status`, `pluginId`, `page` and `limit` query parameters from the contract. Return 404 for entries from other accounts (data-model.md: CatalogEntry.accountId)
- [ ] T052 [P] [US3] Build the catalog list in `public/app/features/plugins/hub/CatalogList.tsx` with signature-level and source badges and paging, and add it as a tab in the existing admin page under `public/app/features/plugins/admin/` (research R-13)
- [ ] T053 [P] [US3] Build the entry detail in `public/app/features/plugins/hub/EntryDetail.tsx`, showing plugin ID, version, signature level, status, approver, and whether it is installed in this stack

**Checkpoint**: The catalog lists public and private entries in one place. Each entry is installable only when approved.

---

## Phase 6: User Story 4 - Internal plugins and account-key signing (Priority: P2)

**Goal**: An account admin manages the signing key and the trusted keyring. Private plugins verify against the account keyring and their `rootUrls`. A designated internal plugin ID may load unsigned, but an invalid or modified signature is always rejected.

**Independent Test**: (a) A plugin signed with the account key verifies and loads. (b) A plugin signed with a key not in the keyring is rejected. (c) An unsigned legacy plugin on the internal list loads, and an unsigned plugin not on the list stays blocked.

### Tests for User Story 4 ⚠️

- [ ] T054 [P] [US4] Verification matrix test in `pkg/plugins/manager/signature/account_key_test.go` covering, for the same table: valid account-key plugin loads; `key_not_in_keyring`; `origin_mismatch`; `internal_list_violation`; internal-listed unsigned plugin loads; internal-listed plugin with a bad signature returns `invalid_signature`. This is the SC-002 table.
- [ ] T055 [P] [US4] Restart test in `pkg/services/pluginsintegration/pluginhub/restart_verify_test.go` that a Hub-installed plugin is re-verified on loader startup using its `StackInstallation` outcome and the internal list (research R-04)
- [ ] T056 [P] [US4] Keyring tests in `pkg/services/pluginsintegration/pluginhub/keyring_test.go` covering: more than one trusted key can be held; removing a trusted key does not uninstall but marks installs for re-verification at the next update check; the private key is never returned
- [ ] T057 [P] [US4] Route tests in `pkg/api/pluginhub_keyring_test.go` covering `GET /account/keyring` response shape (no private key), `PUT /account/policy` requiring account admin, and audit events for custom-source adds and internal-ID changes

### Implementation for User Story 4

- [ ] T058 [US4] Implement the keyring service in `pkg/services/pluginsintegration/pluginhub/keyring.go`. It creates or replaces the signing key with the private key stored through `secrets.Service` and referenced only, adds and removes trusted keys, and sets `upstreamKeysIncluded`. Citations: (data-model.md: AccountKeyring.signingKey), (data-model.md: AccountKeyring.trustedKeys), (data-model.md: AccountKeyring.upstreamKeysIncluded), (data-model.md: AccountKeyring.keyId)
- [ ] T059 [US4] Implement the keyring adapter in `pkg/services/pluginsintegration/pluginhub/keyring_adapter.go` that satisfies `plugins.KeyRetriever` from T012. It looks up `keyId` in the account keyring for `private` and `private-glob` types, and includes the upstream Grafana public keys so federated public plugins verify (FR-018, FR-022)
- [ ] T060 [US4] Implement the internal-list allowance in `pkg/plugins/manager/signature/` and the install path. An unsigned plugin is allowed only if its ID is in (data-model.md: AccountPluginPolicy.internalPluginIds). An invalid or modified signature is always rejected (FR-021, FR-023). The instance-wide `allow_loading_unsigned_plugins` setting is not read or changed
- [ ] T061 [US4] Re-verify Hub-installed plugins on loader startup, using the verification outcome in the `StackInstallation` record and the internal allowance (research R-04)
- [ ] T062 [US4] Add routes in `pkg/api/pluginhub.go` for `GET /account/policy`, `PUT /account/policy`, `GET /account/keyring`, `PUT /account/keyring/signing-key`, `POST /account/keyring/trusted-keys` and `DELETE /account/keyring/trusted-keys/{keyId}`, per the contract. Responses never include the private key (FR-027). Citations: (data-model.md: AccountPluginPolicy.allowedSources) for the `public` source rule
- [ ] T063 [US4] Emit audit events for adding a custom source, changing internal IDs, and changing the keyring, through `AuditSink` in `pkg/services/pluginsintegration/pluginhub/keyring.go`
- [ ] T064 [P] [US4] Build the account settings UI for the policy, internal IDs, sources and keyring in `public/app/features/plugins/hub/AccountSettings.tsx`. It shows only key IDs and public keys
- [ ] T065 [P] [US4] Add Jest tests in `public/app/features/plugins/hub/AccountSettings.test.tsx` checking that the private key is never rendered and that the `public` source cannot be removed

**Checkpoint**: Private plugins verify against the account keyring. The internal list allows unsigned legacy plugins but never a bad signature.

---

## Phase 7: User Story 5 - Pre-configured installs from a shared template (Priority: P2)

**Goal**: A publisher attaches a template to a data-source plugin. On install the data source is configured with the template's values. A stack admin sees the non-secret settings and the masked secret names. Secret values never appear in any response.

**Independent Test**: Approve a data-source plugin with a template. Open its detail and confirm non-secret settings are shown and secrets are masked. Install it, and confirm the data source is configured and its secret works, while no secret value appears in any response.

### Tests for User Story 5 ⚠️

- [ ] T066 [P] [US5] Template validation tests in `pkg/services/pluginsintegration/pluginhub/template_test.go` covering a field present in both settings and secrets, which is refused at submit (data-model.md: SharedConfigurationTemplate.secretFields)
- [ ] T067 [P] [US5] Snapshot test in `pkg/services/pluginsintegration/pluginhub/template_test.go` that a template edit after approval does not change `approvedTemplate` and does not change existing installs (data-model.md: SharedConfigurationTemplate frozen snapshot)
- [ ] T068 [P] [US5] Secret-leak test in `pkg/api/pluginhub_template_test.go` that no response from the entry, preview, install or datasource routes contains a plaintext secret, and that datasource responses carry `secureJsonFields` only (FR-027, FR-028; research R-08 verify item)
- [ ] T069 [P] [US5] Frontend test in `public/app/features/plugins/hub/TemplatePreview.test.tsx` checking that secret fields show as set and masked

### Implementation for User Story 5

- [ ] T070 [US5] Add the template to the submit path in `pkg/services/pluginsintegration/pluginhub/catalog.go`. It rejects a field name that is in both settings and secrets, and stores the non-secret values in the entry. Citations: (data-model.md: SharedConfigurationTemplate.nonSecretSettings), (data-model.md: SharedConfigurationTemplate.secretFields)
- [ ] T071 [US5] Encrypt secret values with `secrets.Service.EncryptJsonData` in `pkg/services/pluginsintegration/pluginhub/secrets.go` before storage, and never return them. Citation: (data-model.md: SharedConfigurationTemplate.secretValues)
- [ ] T072 [US5] Copy the template into `approvedTemplate` at approval in `pkg/services/pluginsintegration/pluginhub/catalog.go`. The detail view and install read only this snapshot (data-model.md: SharedConfigurationTemplate frozen snapshot)
- [ ] T073 [US5] Add `GET /stacks/{stackId}/installations/{pluginId}/template-preview` in `pkg/api/pluginhub.go`. It returns non-secret settings and secret field names, with secret values masked (FR-025)
- [ ] T074 [US5] Apply `approvedTemplate` on datasource installs in `pkg/services/pluginsintegration/pluginhub/install.go`. Create the data source through the existing datasource service with the non-secret settings and the decrypted secrets, so the result is configured without manual entry (FR-026). Citations: (data-model.md: SharedConfigurationTemplate.nonSecretSettings), (data-model.md: SharedConfigurationTemplate.secretValues)
- [ ] T075 [P] [US5] Build the masked template view in `public/app/features/plugins/hub/TemplatePreview.tsx` and add it to `EntryDetail.tsx` from T053

**Checkpoint**: A data-source plugin installs pre-configured, and no secret is ever shown.

---

## Phase 8: User Story 6 - Keep installed plugins current, or pin them (Priority: P3)

**Goal**: Unpinned installs move to the latest approved version within the same major version. Pinned installs stay on their pinned version and are reported as behind. A failing update keeps the running version and records the failure. Revoked versions are never moved to.

**Independent Test**: Install two plugins, pin one, approve newer versions of both (same major), and run the reconciler. The unpinned plugin moves, and the pinned plugin stays and reports `pinned` and `behind`. A newer version with a bad signature does not load.

### Tests for User Story 6 ⚠️

- [ ] T076 [P] [US6] Reconciler update tests in `pkg/services/pluginsintegration/pluginhub/reconciler_update_test.go` using `testing/synctest`, covering: an unpinned install moves to a newer same-major approved version; a pinned install stays and is reported `behind`; a major-version approval does not move the install (FR-035); no curation review is needed (FR-034)
- [ ] T077 [P] [US6] Failure test in `pkg/services/pluginsintegration/pluginhub/reconciler_update_test.go` that a newer version with a failing signature is not applied, the running version keeps working, and `lastFailure` records the reason (FR-036)
- [ ] T078 [P] [US6] Revocation test in `pkg/services/pluginsintegration/pluginhub/reconciler_update_test.go` that the reconciler never moves a stack to a revoked version, and that a pin to a revoked version is marked `revoked` but kept running
- [ ] T079 [P] [US6] Pin route tests in `pkg/api/pluginhub_pin_test.go` covering: pin to a non-approved version is refused; a pin that would cross a major version returns `major_version_boundary`; pin and unpin are audited; a pin takes precedence over auto-provisioning
- [ ] T080 [P] [US6] Frontend test in `public/app/features/plugins/hub/StackInstallations.test.tsx` checking that installed version, latest approved version, pinned state and behind state are shown (FR-033)

### Implementation for User Story 6

- [ ] T081 [US6] Extend the reconciler in `pkg/services/pluginsintegration/pluginhub/reconciler.go` with an hourly update pass (SC-005). It sets (data-model.md: StackInstallation.latestApprovedVersion), (data-model.md: StackInstallation.behind) and (data-model.md: StackInstallation.lastUpdateCheckAt), and compares major versions before applying (data-model.md: StackInstallation.installedVersion)
- [ ] T082 [US6] Implement the update apply path in `pkg/services/pluginsintegration/pluginhub/reconciler.go`. It installs the new version through the T037 install path with verification, skips pinned installs, and on failure keeps the old version and sets (data-model.md: StackInstallation.lastFailure). Citations: (data-model.md: StackInstallation.pinned), (data-model.md: StackInstallation.pinnedVersion)
- [ ] T083 [US6] Set (data-model.md: StackInstallation.status) to `revoked` and `source_removed` where they apply, and make sure the update pass never moves to a revoked entry. Citation: (data-model.md: CatalogEntry.status)
- [ ] T084 [US6] Implement pin and unpin in `pkg/services/pluginsintegration/pluginhub/pin.go`. A pin target must be an approved version (FR-032), and a cross-major pin returns `major_version_boundary`. Citation: (data-model.md: StackInstallation.pinnedVersion)
- [ ] T085 [US6] Add routes `POST /stacks/{stackId}/installations/{pluginId}/pin` and `DELETE .../pin` in `pkg/api/pluginhub.go`, and emit pin and unpin audit events. Also emit the update audit event from the reconciler
- [ ] T086 [US6] Record the update-lag histogram and the pin-coverage gauge from T010 in `pkg/services/pluginsintegration/pluginhub/reconciler.go`
- [ ] T087 [P] [US6] Build the stack installations view in `public/app/features/plugins/hub/StackInstallations.tsx` showing installed version, latest approved version, pinned, behind and status, with pin and unpin actions

**Checkpoint**: Updates and pins behave per spec. Pinned plugins stay put, and failed updates are safe.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end coverage, compliance checks and cleanup that touch several stories

- [ ] T088 [P] Write the Playwright journey in `e2e-playwright/plugin-hub/approve-and-auto-provision.spec.ts` covering quickstart scenarios 1, 2 and 7 (PR C)
- [ ] T089 [P] Confirm that no SQL migration was added under `pkg/services/sqlstore/migrations/` (plan Storage; AGENTS.md "Database migrations")
- [ ] T090 Review every new metric in `pkg/infra/metrics/plugin_hub.go` against `contribute/backend/instrumentation.md`: names, duplicate registration, and that no plugin, account or stack IDs appear as labels (research R-10)
- [ ] T091 [P] Check that no new Go or TypeScript comment contains a link, and that comments only explain why (AGENTS.md "Comments")
- [ ] T092 [P] Verify with a test that the OSS build keeps Plugin Hub unavailable and that existing plugins load unchanged (FR-040; quickstart scenario 8)
- [ ] T093 [P] Verify that no response, log line or metric carries a secret value or plugin content, and that custom-source installs send nothing to external services (FR-039; FR-027)
- [ ] T094 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and the targeted test commands listed in quickstart "Automated checks"
- [ ] T095 Run the quickstart validation (`quickstart.md` scenarios 1 to 8) and record the result for each scenario

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Starts immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: All depend on Foundational.
  - US1 and US2 are P1 and should run first. US2 needs the approved entries from US1 for its tests, so US1 is first in practice.
  - US3, US4 and US5 are P2 and can run in parallel after US1 (US5 needs the approval path from US1 and the install path from US2).
  - US6 is P3 and extends the reconciler from US2 (T042), so it runs after US2.
- **Polish (Phase 9)**: Depends on the stories it covers.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependency.
- **US2 (P1)**: After Foundational. Uses approved entries from US1 in tests.
- **US3 (P2)**: After US1 (listing reads entries) and US2 (`installedInThisStack`).
- **US4 (P2)**: After Foundational (T012 and T059 build on the signature seam). Independent of US1 and US2 for backend. Its restart check (T061) needs the install record from US2.
- **US5 (P2)**: After US1 (template in submit and approve) and US2 (datasource install path).
- **US6 (P3)**: After US2 (reconciler, install path).

### Within Each User Story

- Tests come first and must fail before implementation.
- Kind and storage before service logic. Service before routes. Backend before frontend within a story (frontend is PR B).

### Parallel Opportunities

- Setup: T002 and T003 can run together.
- Foundational: T005, T006, T007, T009, T010, T011, T015 and T017 can run together. T008 must wait for T004 to T007.
- Each story's test tasks (marked [P]) can be written in parallel.
- Frontend tasks (T030, T031, T044, T045, T048, T052, T053, T064, T065, T069, T075, T080, T087) can run in parallel with backend work in their story.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Table-driven lifecycle tests in pkg/services/pluginsintegration/pluginhub/catalog_test.go"
Task: "Race test in pkg/services/pluginsintegration/pluginhub/catalog_race_test.go"
Task: "Route tests in pkg/api/pluginhub_catalog_test.go"
Task: "Diff and manifest tests in pkg/services/pluginsintegration/pluginhub/diff_test.go"

# Frontend for US1 alongside backend:
Task: "Build the curator submission review component in public/app/features/plugins/hub/SubmissionReview.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 and 2)

The first shippable slice is the P1 pair. It covers the lifecycle plus install with verification, which is the outcome the platform team asked for. Auto-provisioning (T042) is part of US2 and can follow once install works.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks everything)
3. Complete Phase 3: US1 (submit and approve)
4. Complete Phase 4: US2 (install, verify, auto-provision)
5. **STOP and VALIDATE**: quickstart scenarios 1 and 2
6. Demo the approve → install journey

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → validate lifecycle
3. US2 → validate install and verification (MVP)
4. US3 → unified catalog
5. US4 → account signing and internal list (replaces the global unsigned switch for legacy internal plugins)
6. US5 → templates
7. US6 → updates and pins
8. Polish and E2E

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task.
- [Story] labels map each task to its user story for traceability.
- Every story can be tested independently, and each has a checkpoint.
- Verify tests fail before implementing.
- Commit after each task or logical group.
- Stop at any checkpoint to validate a story independently.
- Avoid vague tasks and same-file conflicts. Several tasks touch `pkg/api/pluginhub.go` and `pluginhub/catalog.go`. Do those sequentially, not in parallel.

### Decisions recorded by the task generator (no one was available to answer)

1. **Tests included.** The plan's Testing section and `AGENTS.md` require tests for new functionality. Test tasks are generated per story.
2. **Story order.** Spec priority order, with US1 before US2 because both are P1 and US2 depends on US1 data.
3. **Auto-provisioning placed in US2.** Spec US2 scenario 5 covers it. The update pass that extends the same reconciler is in US6 (T081 to T082).
4. **Open research items carried as tasks, not blockers.** The audit interface (R-09) uses a no-op default (T009). The license feature name (R-11) is one constant (T003). Both have an explicit verify step, so implementation can proceed.
5. **Route prefix.** `/api/plugins-hub/` is used as the contract proposes. It is not yet confirmed with the API owners.
6. **Frontend and e2e tasks** are labeled by PR in the header, not by a separate phase, to keep each story whole.
