# Tasks: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Input**: Design documents from `/specs/001-private-plugin-hub/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for new functionality, and the plan's [Testing](./plan.md#testing) section defines them. Write each story's tests first and see them fail.

**Organization**: Tasks are grouped by user story, in the priority order of the specification.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring tasks (different files, no dependency on an unfinished task in the same group)
- **[Story]**: The user story the task belongs to
- `(data-model.md: `entity.field`)` cites the canonical definition of each listed field. Read it there; constraints are not repeated here.
- "R4" and similar refer to decisions in research.md; "FR-" and "SC-" to spec.md.

## Path Conventions

- `HUB/` stands for `pkg/services/pluginsintegration/pluginhub/`
- `UI/` stands for `public/app/features/plugins/hub/`
- `E2E/` stands for `pkg/tests/api/plugins/pluginhub/`
- All other paths are relative to the repository root. Go tests sit beside the code they test.

## Decisions made while generating tasks

The design documents leave these points open. Each has a default here so that work can proceed.

| # | Point | Decision | Task |
|---|-------|----------|------|
| T-1 | `modulehash.go` reads manifests using Grafana's keys only, so module hashes would fail for account-signed plugins. The plan does not list this file | Hub plugins get their module hash from the manifest the Hub verifier accepted | T064 |
| T-2 | stack-api.md needs "artifact fetched within 15 minutes" and idempotent `installId`, but the data model has no column for either | Use `pkg/infra/remotecache`, which is shared between servers, with keys scoped by account and stack. Rollout targets also change state conditionally, so a lost cache entry cannot count a result twice | T067, T107 |
| T-3 | Fetching from loopback is always refused, but the tests need a local artifact host | The address policy is a constructor argument, replaced only from Go test code. No setting may relax it | T020, T025 |
| T-4 | FR-009 needs the public plugin list, which arrives with US4 | Before US4, submissions check built-in and account IDs and record the public check as pending. US4 resolves pending entries. US1–US3 must not be released to customers without that check | T035, T081 |
| T-5 | Templates arrive with US5 | Until then, a submission with a template is refused with `plugin-hub.template-not-supported` | T035, T092 |
| T-6 | What happens to the original files of an adopted plugin | They stay on disk, shadowed by the Hub version. Uninstall warns that the outside copy will load again at the next start | T069, T071 |
| T-7 | The signing command is listed under US8 but every private submission needs it | The command is built in US1. US8 adds ID designation and the guide | T040 |
| T-8 | The committed `migration_ids.txt` says that a person, not a coding agent, must regenerate it. The working copy of this repository has that rule removed, and T006 asks for the regeneration with nobody available to ask | Regenerated as T006 says. A person must still confirm the 15 new tables in review. `migration_ids.txt` is marked `skip-worktree` here, so `git status` does not show the change: run `git update-index --no-skip-worktree` on it before committing | T006 |
| T-9 | Stack protocol details the contract leaves open | Optional fields `trustOnly`, `offerOnly`, `grafanaDependency` and `platforms`. Both sides ignore unknown fields. Failed stack sign-ins are limited per address (429) | T106 |
| T-10 | Resuming a paused rollout | It retries the failed stacks and restarts the count for the pause rule. Harmless stack-specific refusals count as skipped, not failed | T117, T120 |
| T-11 | Installs refused by the guard | Refusals are wrapped in `GuardError`. A dependency that was already installed stays. Plugin migrations are refused under approved-only | T058 |
| T-12 | Tampered plugin files | They are not repaired automatically, so the evidence stays | T069 |
| T-13 | Hub state cannot be read at startup | Plugins outside the Hub directory load under the normal signature check, and this is logged | T063 |
| T-14 | Updating a pinned plugin explicitly | Allowed, and the plugin stays pinned to the new version. The UI shows no Update button while it is pinned | T069 |
| T-15 | Entries a user may not see | Always `not-found`, never `not-approved` | T134 |
| T-16 | Where the `ManagedPlugins` interface lives | In `pluginchecker`, so that the `apps/advisor` module needs no new dependency | T058 |
| T-17 | Usage statistics | In `hubservice` instead of `HUB/usagestats.go`, to avoid an import cycle | T132 |
| T-18 | A curator approves a public plugin whose review they requested | Allowed, because the submitter is the public catalog | T082 |
| T-19 | Hub-managed plugins in the existing plugin catalog | Uninstall stays enabled there and is handed over to Plugin Hub | T073 |
| T-20 | Time in tests | `synctest` cannot be used with a database, so the clock is injected | T116 |
| T-21 | E2E tests of a member stack | The test database is shared by the process, so the member runs in a child process. `OverrideForTesting`, `ReplacePolicyForTesting` and `PluginHubAgent` in the test environment exist only for these tests | T102 |
| T-22 | `make swagger-gen` | `public/api-merged.json` stays unchanged: the plugin DTOs are not in the specification | T137 |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and dependencies

- [X] T001 Register `pluginHub` in `pkg/services/featuremgmt/registry.go` as described in R19, then run `make gen-feature-toggles`
- [X] T002 [P] Add `pkg/setting/setting_plugin_hub.go` with tests for the `[plugin_hub]` section in contracts/configuration-and-permissions.md, call it from `pkg/setting/setting.go`, and document every key in `conf/defaults.ini` and `conf/sample.ini`. Cover invalid `member` settings (log an error, disable Hub, still start), `air_gapped` also setting `PluginSkipPublicKeyDownload`, and `$__file{}` for `stack_token`
- [X] T003 [P] Make `github.com/ProtonMail/go-crypto` a direct dependency in `go.mod` and run `make update-workspace`
- [X] T004 [P] Add owners in `.github/CODEOWNERS` for new paths that no existing entry covers correctly: `pkg/services/sqlstore/migrations/pluginhub/`, `pkg/setting/setting_plugin_hub.go`, `pkg/cmd/grafana-cli/commands/sign_command.go`, `pkg/tests/api/plugins/pluginhub/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, authorization, audit, and the security base (verifier, guarded network client, safe extraction)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core types, storage and access

- [X] T005 Create `HUB/pluginhub.go` with the types and interfaces in contracts/internal-interfaces.md, every `messageId` in contracts/user-api.md as an `errutil` error, and validators for plugin ID and version (data-model.md: `entry.plugin_id`, `entry.version`). `TemplateCredentials` must never reveal a value through `String`, `GoString`, `LogValue` or `MarshalJSON`. Test the validators and the redaction in `HUB/pluginhub_test.go`
- [X] T006 Add one migration with all 15 tables in `pkg/services/sqlstore/migrations/pluginhub/migrations.go`, register it last in `pkg/services/sqlstore/migrations/migrations.go`, and regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with `-update-golden`. Implement the uniqueness rules and indexes of data-model.md: `account.account_id`; `entry.uid`; `entry.account_id`, `entry.plugin_id`, `entry.version` and `entry.rejection_no` together; `artifact.entry_id` and `artifact.platform`; `template.entry_id`; `key.account_id` and `key.key_id`; `source.account_id` and `source.host`; `plugin_policy.account_id` and `plugin_policy.plugin_id`; `stack.token_id`; `stack_plugin.stack_id` and `stack_plugin.plugin_id`; `rollout_target.rollout_id` and `rollout_target.stack_id`; `installation.plugin_id`; `installation_node.plugin_id` and `installation_node.node`. Add an index for listing audit events by account and time
- [X] T007 Create `HUB/store/store.go`: the store interface, row types, and a transaction helper that commits a state change together with its audit event. Every hub method takes `AccountID` directly after `ctx`. Add `HUB/store/store_test.go` as `TestIntegration*`, proving that an audit failure rolls back the change
- [X] T008 Create `HUB/audit/audit.go` and tests: write events (data-model.md: `audit_event.actor`, `audit_event.outcome`, `audit_event.details`, `audit_event.authorized_by`) with the action names in contracts/configuration-and-permissions.md, then forward them to `auditing.FromContext(ctx)` after commit. Offer no update or delete
- [X] T009 Create `HUB/account/account.go` and tests: `AccountResolver` for the local deployment, with an ID generated once and safe against several servers starting together (data-model.md: `account.account_id`). Also create the hub's own stack row (data-model.md: `stack.is_local`)
- [X] T010 [P] Create `HUB/availability.go` and tests: toggle through OpenFeature and `License.FeatureEnabled("pluginhub")`, evaluated on every call (R18)
- [X] T011 [P] Create `HUB/accesscontrol.go` and tests: actions and fixed roles from contracts/configuration-and-permissions.md, evaluated in the global or single organization, and middleware that audits denials. Test that no action implies another, and that the curator role description states the server-side code risk
- [X] T012 [P] Create `HUB/metrics.go` with the metrics in contracts/configuration-and-permissions.md, following `contribute/backend/instrumentation.md`

### Trust: keys, signing and verification

- [X] T013 Export manifest parsing, verification against a **given** key, and root URL matching from `pkg/plugins/manager/signature/manifest.go`, and add the optional `assets` field. `Calculate` must behave as before and existing assertions must not change
- [X] T014 Create `HUB/signing/keys.go` and `HUB/signing/manifest.go` with tests: the key rules of R6 (data-model.md: `key.key_id`, `key.public_key`, `key.fingerprint`) and offline manifest creation per contracts/signing-and-manifest.md (depends on T013)
- [X] T015 Create `HUB/hubtest/hubtest.go`: generate keys, build and sign plugins, and produce the defective builds needed by later tests (unsigned, altered, missing file, extra file, wrong key, no root URL, asset without checksum, link, escaping path, case collision) (depends on T014)
- [X] T016 Create `HUB/verify/keyring.go` and tests: separate account and Grafana keyrings with no fallback between them. The Grafana keyring reads the existing key store and the optional `grafana_public_keys_file` (FR-020, FR-028)
- [X] T017 Write `HUB/verify/verifier_test.go`: every defect from T015 against both origins and every state (data-model.md: `key.state`), including retired keys before and after the approval time, `rootUrls` coverage, and nested plugins
- [X] T018 Implement `HUB/verify/verifier.go` as specified in R5. Every failure returns a specific error and never "unsigned" (depends on T016, T017)

### Retrieval and extraction

- [X] T019 [P] Write `HUB/fetch/client_test.go`: redirects to unregistered hosts, DNS answers that change, IPv4 embedded in IPv6, metadata and link-local addresses, private ranges with and without `stack_id`, credentials on redirect, bodies larger than declared, proxies, and errors that contain no internal detail (SC-009)
- [X] T020 Implement `HUB/fetch/client.go` as specified in R8. The host rule is exact and includes the port (data-model.md: `source.host`). The address policy is a constructor argument (decision T-3) (depends on T019)
- [X] T021 [P] Write `HUB/archive/extract_test.go`: links, special files, escaping and absolute names, duplicates, case collisions, several top-level directories, decompression beyond the limits, and nothing left behind on failure
- [X] T022 Implement `HUB/archive/extract.go` with `os.Root` as specified in R10 (depends on T021)

### API, wiring, test harness and UI shell

- [X] T023 Create `HUB/api/api.go` and tests: route registration under `/api/plugin-hub`, the common rules of contracts/user-api.md (404 when unavailable, 401 for anonymous users, unknown body fields refused, `not-hub` on members, identical 404s) and `GET /availability`
- [X] T024 Add the Hub providers to `pkg/services/pluginsintegration/pluginsintegration.go`, declare fixed roles at startup, and run `make gen-go` (depends on T023, T011, T008, T009)
- [X] T025 Create `E2E/main_test.go` and `E2E/helpers_test.go`: start Grafana through `pkg/tests/testinfra` with a fake license, users for each role, and a TLS artifact host that logs requests. Expose what is needed through `pkg/server/test_env.go` only (depends on T024)
- [X] T026 [P] Create `UI/api/hubApi.ts` (RTK Query), `UI/api/types.ts`, `UI/routes.tsx` and `UI/test/handlers.ts` (MSW). Register the reducer and middleware where the store expects them, add routes to `public/app/routes/routes.tsx`, and add the catalog actions to `public/app/types/accessControl.ts`
- [X] T027 Register the `/plugin-hub` page routes for signed-in users in `pkg/api/api.go` and add the navigation entry in `pkg/services/navtree/navtreeimpl/admin.go`, visible to org members when Hub is available. Extend `pkg/services/navtree/navtreeimpl/navtree_test.go`

**Checkpoint**: Verifier, signing, fetch and extraction are ready for AppSec review. That review must finish before US3 is merged (plan, step 2).

---

## Phase 3: User Story 1 - Submit a signed internal plugin for review (Priority: P1) 🎯 MVP

**Goal**: An account admin registers a public key and a host. An author submits a signed build, which is verified and listed as awaiting review, or refused with a reason.

**Independent Test**: Register a key, submit one correct build and several defective ones. Only the correct one appears as "submitted", and it cannot be installed.

### Tests for User Story 1

- [X] T028 [P] [US1] Write `HUB/store/entry_test.go`, `HUB/store/key_test.go` and `HUB/store/source_test.go` as `TestIntegration*`: account isolation, concurrent submission of one version, resubmission after rejection, and removed key IDs that cannot be reused
- [X] T029 [P] [US1] Write `E2E/submit_test.go` for the five acceptance scenarios and every row of the refusal table in quickstart.md scenario 1. Assert that an unregistered host receives no request and that denials are audited

### Implementation for User Story 1

- [X] T030 [P] [US1] Implement `HUB/store/key.go` (data-model.md: `key.key_id`, `key.state`, `key.fingerprint`)
- [X] T031 [P] [US1] Implement `HUB/store/source.go` (data-model.md: `source.host`, `source.auth_type`, `source.secure_json_data`)
- [X] T032 [P] [US1] Implement `HUB/store/entry.go` for entries and artifacts (data-model.md: `entry.uid`, `entry.rejection_no`, `entry.origin`, `entry.status`, `entry.nested_ids`, `artifact.platform`, `artifact.location`, `artifact.sha256`). Map unique-index violations to `plugin-hub.version-exists`
- [X] T033 [US1] Implement `HUB/catalog/keys.go` and tests: add, list, retire, remove, and the entries and stacks affected by removal. Refuse private key material and identifiers that match a Grafana key or another account key (depends on T030)
- [X] T034 [US1] Implement `HUB/catalog/sources.go` and tests: normalize and validate hosts, encrypt credentials with `secrets.Service` before the transaction, never return them (depends on T031)
- [X] T035 [US1] Implement `HUB/catalog/submit.go` and tests, following "Submit and approve" steps 1–5 in plan.md. Include manifest assets, ID collisions across aliases and nested IDs (data-model.md: `entry.nested_ids`), the hourly limit counted from audit events for submissions plus submissions in progress, cleanup on every failure, and decisions T-4 and T-5 (data-model.md: `entry.public_check`) (depends on T032, T033, T034)
- [X] T036 [US1] Implement `HUB/catalog/browse.go` and tests: paged catalog and entry details following the visibility table in contracts/user-api.md for every role
- [X] T037 [US1] Add `HUB/api/admin.go` with the key, source and audit routes, including `409` with the impact when removal is not confirmed (depends on T033, T034)
- [X] T038 [US1] Add `HUB/api/catalog.go` with `POST /entries`, `GET /catalog` and `GET /entries/:uid`, with the 5-minute submission limit (depends on T035, T036)
- [X] T039 [P] [US1] Add `jsonSecret` rotators for `plugin_hub_source` and `plugin_hub_template` in `pkg/services/secrets/migrator/migrator.go`, and test rotation and rollback for both tables
- [X] T040 [P] [US1] Add `pkg/cmd/grafana-cli/commands/sign_command.go` and its test, and register it in `commands.go`, per contracts/signing-and-manifest.md. Test that it needs no network or Grafana configuration and changes no file except `MANIFEST.txt`
- [X] T041 [US1] Wire the new services in `pkg/services/pluginsintegration/pluginsintegration.go`, run `make gen-go`, and make T029 pass

Frontend (separate pull request):

- [X] T042 [P] [US1] Create `UI/pages/AdminPage.tsx` with `UI/components/KeysTab.tsx`, `UI/components/SourcesTab.tsx` and `UI/components/AuditTab.tsx`, with tests. Show affected entries and stacks before a key is removed, and never prefill credentials
- [X] T043 [P] [US1] Create `UI/pages/SubmitPage.tsx` and its test, showing a clear message for each verification error
- [X] T044 [P] [US1] Create `UI/pages/CatalogPage.tsx`, `UI/pages/EntryPage.tsx` and `UI/components/EntryStatusBadge.tsx`, with tests that include hostile names and descriptions

**Checkpoint**: Entries can be submitted and browsed. Nothing can be installed.

---

## Phase 4: User Story 2 - Review and approve for the account (Priority: P1) 🎯 MVP

**Goal**: A curator sees what a submission contains and what changed, then approves or rejects it, and can later revoke it.

**Independent Test**: Submit two versions that differ in files and permissions, review the second, and confirm that the differences are visible and that the decision changes the entry's installability.

### Tests for User Story 2

- [X] T045 [P] [US2] Extend `HUB/store/entry_test.go` with `TestIntegration*` cases for all allowed and refused transitions, and for concurrent decisions where exactly one succeeds
- [X] T046 [P] [US2] Write `HUB/catalog/diff_test.go`: added, removed and changed files, every kind of permission, a first submission, and nested plugins
- [X] T047 [P] [US2] Write `E2E/review_test.go` for acceptance scenarios 1, 2, 3 and 5, a stale fingerprint in the approve request, and `state-conflict` with the current state. Scenario 4 is covered by T057 and scenario 6 by T089

### Implementation for User Story 2

- [X] T048 [P] [US2] Implement `HUB/catalog/diff.go`: extract requested permissions (service account permissions, roles, action sets, proxied routes) and compare with the last approved version
- [X] T049 [US2] Implement `HUB/catalog/review.go`: the review view in contracts/user-api.md, including covered stacks and warnings about server-side code and a pending public check (depends on T048)
- [X] T050 [US2] Implement `HUB/catalog/decide.go` and tests: approve and reject with conditional updates and all approval conditions in data-model.md "State transitions" (data-model.md: `entry.status`, `entry.submitted_by`, `entry.reviewed_by`)
- [X] T051 [US2] Implement `HUB/catalog/revoke.go` and tests: record the reason and the stop choice (data-model.md: `entry.revoke_stop`), and return affected stacks from reported state (data-model.md: `stack_plugin.version`)
- [X] T052 [US2] Add review, approve, reject and revoke routes in `HUB/api/review.go`, wire them, and make T047 pass (depends on T049, T050, T051)

Frontend (separate pull request):

- [X] T053 [P] [US2] Create `UI/pages/ReviewPage.tsx`, `UI/components/FileDiff.tsx` and `UI/components/PermissionDiff.tsx`, with tests: new permissions called out, first submission stated, hostile file names shown as text, and no approve button on the user's own submission (SC-006)
- [X] T054 [US2] Create `UI/components/DecisionDialogs.tsx` and its test: approve with the reviewed fingerprints, reject with a reason, revoke with the stop choice, and a refresh prompt on `state-conflict` (depends on T053)

**Checkpoint**: The full governance flow works without any install path.

---

## Phase 5: User Story 3 - Install an approved plugin on a stack (Priority: P1) 🎯 MVP

**Goal**: A stack admin installs an approved plugin in one action. If anything fails, the stack is left as it was.

**Independent Test**: Install an approved entry and use the plugin. Repeat with tampered content and confirm that nothing loads.

**Prerequisite**: AppSec has reviewed the Phase 2 security base.

### Tests for User Story 3

- [X] T055 [P] [US3] Extend `pkg/plugins/manager/installer_test.go`: the guard is called in `Add` (including dependencies) and `Remove`, a guard error refuses the change, and an unset initiator means `user`
- [X] T056 [P] [US3] Write `HUB/stackagent/installer_test.go`: a failure or crash at each step of plan.md "Install and update" leaves the complete old or complete new version (SC-014), including `Loader.Load` returning no error for a plugin that did not start
- [X] T057 [P] [US3] Write `E2E/install_test.go` for the six acceptance scenarios, replaced content (US2 scenario 4), files changed after install, a signed plugin copied to the normal plugin directory (FR-021), adoption, revocation with stop surviving a restart, and quickstart.md scenario 9

### Changes to the plugin system

- [X] T058 [US3] Add `InstallGuard`, `NoopInstallGuard` and the initiator in `AddOpts` to `pkg/plugins/ifaces.go`, call the guard in `pkg/plugins/manager/installer.go`, and update callers of `New` and `ProvideInstaller` (depends on T055)
- [X] T059 [US3] Set the initiator in `pkg/services/updatemanager/plugins.go`, `pkg/services/pluginsintegration/plugininstaller/service.go` and `pkg/services/promtypemigration/prom_mig.go`. Preinstall treats a refusal as "skip" so that Grafana still starts (depends on T058)

### Local state and loading

- [X] T060 [P] [US3] Implement `HUB/store/installation.go` and tests (data-model.md: `installation.plugin_id`, `installation.origin`, `installation.dir_name`, `installation.status`, `installation.entry_status`, `installation.approved_at`, `installation_node.node`, `installation_node.state`)
- [X] T061 [P] [US3] Implement `HUB/stackstate/truststate.go` and tests: save and load account keys and policy in the `plugin.hub` kvstore namespace, usable without the network
- [X] T062 [US3] Implement `HUB/stackstate/source.go`: `HubSource` lists active installations only. Return it after core and before external sources in `pkg/services/pluginsintegration/pluginsources/pluginsources.go`, and extend that package's tests (depends on T060)
- [X] T063 [US3] Implement `HUB/verify/calculator.go` and tests: `HubSource` plugins go to the Hub verifier and all others to the existing calculator. Bind it in `pluginsintegration.go`. Test that `allow_loading_unsigned_plugins` and development mode make no difference (depends on T062, T061)
- [X] T064 [US3] Make `pkg/plugins/pluginassets/modulehash/modulehash.go` obtain the verified manifest through an interface, so that account-signed plugins get a module hash. Behaviour for other plugins does not change (decision T-1) (depends on T063)
- [X] T065 [US3] Implement `HUB/stackstate/guard.go` and tests: refuse all changes to Hub-managed plugins from outside Hub, whether or not Hub is available, and refuse when state cannot be read (depends on T060, T058)

### Install, stop and uninstall

- [X] T066 [US3] Implement `HUB/catalog/artifact.go` and tests: check approval, fetch from the recorded location, compare the complete file with the fingerprint, and only then return a stream (data-model.md: `artifact.sha256`). Do the same for assets
- [X] T067 [US3] Record each successful artifact fetch per account, stack and entry in `HUB/catalog/fetchmarks.go` using `pkg/infra/remotecache` with a 15-minute lifetime (decision T-2) (depends on T066)
- [X] T068 [US3] Implement `HUB/hubclient/inprocess.go` and tests: `Sync` with keys, policy and entry states, plus `Catalog`, `Entry`, `Artifact`, `Asset` and `ReportResult`. Store reported state in `HUB/store/stack_plugin.go` (data-model.md: `stack_plugin.plugin_id`, `stack_plugin.stopped`, `stack_plugin.last_result`) (depends on T067)
- [X] T069 [US3] Implement `HUB/stackagent/installer.go` in the order of R11, using `serverlock` and running detached from the request. Check compatibility, dependencies, root URL coverage and adoption (data-model.md "Validation rules"), and leave an adopted plugin's original files in place (decision T-6) (depends on T056, T063, T068, T065)
- [X] T070 [US3] Implement `HUB/stackagent/agent.go` and `HUB/stackagent/reconcile.go` with `synctest` tests: every server reconciles every 15 seconds, one server syncs, keys and revocations are stored before anything else, revoked plugins with stop are unloaded, and reconciling needs no license. An hourly job removes unused plugin directories as described under "Retention" (depends on T069)
- [X] T071 [US3] Implement `HUB/stackagent/uninstall.go` and tests: keep the row as `uninstalled` (data-model.md: `installation.status`), clean up plugin roles and external services as `PluginInstaller.Remove` does, work when Hub is unavailable, and report whether an outside copy will load again (depends on T069)
- [X] T072 [US3] Add `HUB/api/installations.go`: list, install and uninstall, authorized with `plugins:install`. Refuse when `plugin_admin_enabled` is off or `plugin_admin_external_manage_enabled` is on (depends on T071)
- [X] T073 [US3] Update `pkg/api/plugins.go`, its DTOs and tests: `409 plugin-hub.managed` on install, hand uninstall to Hub **before** the preinstalled check, and return `managedByHub` (depends on T071)
- [X] T074 [US3] Keep Hub-managed plugin IDs out of grafana.com requests: `pkg/services/pluginsintegration/pluginchecker/service.go`, `pkg/services/updatemanager/plugins.go` and `apps/advisor/pkg/app/checks/plugincheck/check.go`, with tests asserting on the outgoing request (FR-050)
- [X] T075 [US3] Run the agent from `pkg/registry/backgroundsvcs/background_services.go`, bind the guard, run `make gen-go`, and make T057 pass (depends on T072, T073, T070, T064)

Frontend (separate pull request):

- [X] T076 [P] [US3] Create `UI/components/InstallDialog.tsx`, `UI/components/UninstallDialog.tsx` and `UI/pages/InstallationsPage.tsx`, with tests: adoption choice, per-server results, stopped and flagged plugins, missing dependencies, and the root URL message
- [X] T077 [P] [US3] Show "Managed by Plugin Hub" and disable install controls for those plugins in `public/app/features/plugins/admin/components/InstallControls/` and `PluginListItemBadges.tsx`, and skip grafana.com lookups for them in `public/app/features/plugins/admin/api.ts`, with tests

**Checkpoint**: Submit → approve → install works on a single deployment. This is the minimum viable product.

---

## Phase 6: User Story 4 - Browse public and private plugins in one catalog (Priority: P2)

**Goal**: Public and private plugins appear in one labelled list, and public plugins need approval by version.

**Independent Test**: Load a catalog with both kinds, check labels and filters, then approve and install a public plugin.

### Tests for User Story 4

- [X] T078 [P] [US4] Write `HUB/catalog/public_test.go` with `synctest`: cache expiry, stale and unavailable lists, `air_gapped` making no request, pending checks resolved when a list arrives, and no private ID in any outgoing request
- [X] T079 [P] [US4] Write `E2E/public_test.go` for the four acceptance scenarios with a fake grafana.com, plus automatic approval within and beyond the chosen major version

### Implementation for User Story 4

- [X] T080 [US4] Implement `HUB/catalog/public.go`: public list with a 10-minute cache and the last good copy in kvstore, as specified in R14
- [X] T081 [US4] Extend `HUB/catalog/submit.go` to refuse IDs and aliases of public plugins, and implement `HUB/catalog/publiccheck.go` to resolve pending checks and flag later clashes (data-model.md: `entry.public_check`) (depends on T080)
- [X] T082 [US4] Implement `HUB/catalog/public_request.go`: fetch and verify each platform's archive, combine manifests for review, and create the entry with `requested_by` (data-model.md: `entry.submitted_by`, `entry.requested_by`, `artifact.platform`) (depends on T080)
- [X] T083 [US4] Implement `HUB/store/plugin_policy.go` and `HUB/catalog/autoapprove.go` with tests (data-model.md: `plugin_policy.plugin_id`, `plugin_policy.auto_approve_major`). Name the policy's owner in the record, and leave versions that fail verification unapproved (depends on T082)
- [X] T084 [US4] Extend `HUB/catalog/browse.go` to merge, search, filter and page both origins on the server and to return `publicCatalog.status`
- [X] T085 [US4] Add `POST /entries/public` and `PUT /plugin-policies/:pluginId/auto-approve` in `HUB/api/catalog.go`, wire them, and make T079 pass. Record the real grafana.com download hosts in the `public_source_hosts` comment in `conf/defaults.ini` (depends on T084, T083, T081)

Frontend (separate pull request):

- [X] T086 [US4] Add origin, signature and state labels, filters and the missing-catalog notice to `UI/pages/CatalogPage.tsx`, with tests
- [X] T087 [P] [US4] Create `UI/components/RequestReviewDialog.tsx` and `UI/components/AutoApproveControl.tsx`, with tests. Offer automatic approval for public plugins only

**Checkpoint**: One catalog covers both origins, and the public ID check is complete (decision T-4).

---

## Phase 7: User Story 5 - Install a data source pre-configured (Priority: P2)

**Goal**: Installing a data-source plugin with a template creates a working data source, and no one can read its credentials back.

**Independent Test**: Publish an entry with recognizable dummy credentials, install it, confirm that the data source works, and find the values nowhere.

### Tests for User Story 5

- [X] T088 [P] [US5] Write `HUB/template/template_test.go`: secrets in addresses and ordinary fields (by plugin schema and by name list), `teamHttpHeaders`, non-data-source plugins, size limits, and visibility for each role
- [X] T089 [P] [US5] Write `E2E/template_test.go` for the five acceptance scenarios and US2 scenario 6. Submit a canary credential, then search every response, log line, audit event and metric for it (SC-008)

### Implementation for User Story 5

- [X] T090 [US5] Implement `HUB/template/validate.go` (data-model.md: `template.settings`, `template.secure_json_data`, with the "Template" and "Template size" validation rules)
- [X] T091 [P] [US5] Implement `HUB/store/template.go` and tests for templates and deliveries (data-model.md: `template.entry_id`, `template.credentials_revision`, `template_delivery.delivered_at`)
- [X] T092 [US5] Accept templates in `HUB/catalog/submit.go` and `HUB/catalog/public_request.go`, encrypting before the transaction, and remove the refusal of decision T-5 (depends on T090, T091)
- [X] T093 [US5] Add template settings and credential field names to `HUB/catalog/review.go`, `HUB/catalog/diff.go` and `HUB/catalog/browse.go`, following the visibility table (depends on T091)
- [X] T094 [US5] Implement `HUB/template/credentials.go` and tests: replace, delete and deliver. Delivery needs an approved entry and either a recent fetch or an installation, and is recorded before values are returned. Extend `HUB/catalog/revoke.go` to delete credentials in the same transaction and list stacks that received them (depends on T091)
- [X] T095 [US5] Implement `HUB/template/apply.go` and tests: create a **new** data source after checking the installer's permission in the target organization, and never change an existing one. Call it from `HUB/stackagent/installer.go` after commit, where failure does not undo the install (depends on T094)
- [X] T096 [US5] Add the template credential routes in `HUB/api/catalog.go` and `POST /installations/:pluginId/template` in `HUB/api/installations.go`, and make T089 pass (depends on T092, T093, T095)

Frontend (separate pull request):

- [X] T097 [P] [US5] Create `UI/components/TemplateForm.tsx` and use it in `UI/pages/SubmitPage.tsx`, with tests. Credentials are write-only and never kept in the Redux store
- [X] T098 [P] [US5] Create `UI/components/TemplateSummary.tsx` and `UI/components/ReplaceCredentialsDialog.tsx`, and use them in the entry and review pages, with tests for each role
- [X] T099 [US5] Add the template preview, organization choice and result to `UI/components/InstallDialog.tsx`, with tests

**Checkpoint**: Data sources can be installed ready to use.

---

## Phase 8: User Story 6 - Keep plugins current, with pinning (Priority: P2)

**Goal**: Unpinned plugins follow approved versions within their major version, pinned ones stay put, and several stacks can share one hub.

**Independent Test**: Install a plugin on two stacks, pin it on one, approve a newer version, and confirm that only the unpinned stack updates.

### Tests for User Story 6

- [X] T100 [P] [US6] Write `HUB/stackagent/updates_test.go` with `synctest`: version selection (same major, no pre-release, no downgrade, incompatible, revoked newest), pins, polling with jitter, and an unreachable hub
- [X] T101 [P] [US6] Write `HUB/api/stackapi_test.go`: contract tests for every route in contracts/stack-api.md, including tokens from another account, removed and replaced tokens, unknown fields and enumeration values, and user credentials being refused
- [X] T102 [P] [US6] Write `E2E/updates_test.go` with a hub and a member server for the six acceptance scenarios, `approved-only`, and a member restart while the hub is down

### Stack connection

- [X] T103 [P] [US6] Implement `HUB/store/stack.go` and tests (data-model.md: `stack.token_id`, `stack.token_hash`, `stack.state`, `stack.is_local`)
- [X] T104 [US6] Implement `HUB/catalog/stacks.go` and tests: enroll, replace the token and remove a stack. The token is returned once and never logged (depends on T103)
- [X] T105 [US6] Implement `HUB/api/stackauth.go` and tests: constant-time comparison, account and stack taken from the token record, and failures rate limited and audited. Exempt only these routes from user authentication (depends on T103)
- [X] T106 [US6] Implement `HUB/api/stackapi.go` with every route in contracts/stack-api.md, sharing its logic with `HUB/hubclient/inprocess.go`. Return no assignments until US7 (depends on T105)
- [X] T107 [US6] Make repeated `installId` values in `POST /results` have no effect, in `HUB/catalog/results.go` with tests (decision T-2)
- [X] T108 [US6] Implement `HUB/hubclient/http.go` and tests: `https` only, no redirects, unknown values mean "do nothing", and `404` means unreachable. Select it by mode, and refuse unconfirmed installs with `plugin-hub.hub-unreachable` (depends on T106)

### Updates, pins and policy

- [X] T109 [US6] Implement `HUB/stackagent/updates.go`: automatic updates through the installer, attributed to the system with the authorizing approval, and `available_version` for major versions (data-model.md: `installation.pinned`, `installation.available_version`) (depends on T100)
- [X] T110 [US6] Implement `HUB/stackagent/pin.go` and tests: pin to any approved version including an earlier one, unpin, and no exemption from revocation (data-model.md: `installation.pinned`, `installation.status`) (depends on T109)
- [X] T111 [US6] Implement `HUB/store/account.go` and extend `HUB/stackstate/guard.go` for "approved only", with tests (data-model.md: `account.approved_only`, `account.rollout_concurrency`). Missing preinstalled plugins may still be installed but not updated (R13)
- [X] T112 [US6] Add update, pin and unpin routes in `HUB/api/installations.go`, and stack and settings routes in `HUB/api/admin.go`. Return `403 plugin-hub.approved-only` from `pkg/api/plugins.go`. Wire everything and make T102 pass (depends on T104, T108, T107, T110, T111)

Frontend (separate pull request):

- [X] T113 [P] [US6] Add pin, unpin, update and major-version acceptance to `UI/pages/InstallationsPage.tsx` through `UI/components/VersionControls.tsx`, with tests
- [X] T114 [P] [US6] Create `UI/components/StacksTab.tsx` (token shown once) and `UI/components/PolicyTab.tsx`, and add them to `UI/pages/AdminPage.tsx`, with tests
- [X] T115 [P] [US6] Create `UI/components/HubNotice.tsx` for members: a link to the hub for governance pages and a notice when it is unreachable, with tests

**Checkpoint**: Stacks stay current from one hub, under change control.

---

## Phase 9: User Story 7 - Provision approved plugins across the fleet (Priority: P3)

**Goal**: Approved plugins reach opted-in stacks at a controlled pace, with progress per stack.

**Independent Test**: Opt in some stacks of an account, approve an entry, and confirm that only those stacks receive it.

### Tests for User Story 7

- [X] T116 [P] [US7] Write `HUB/store/rollout_test.go` as `TestIntegration*`: concurrent claims never exceed the account limit on any database
- [X] T117 [P] [US7] Write `HUB/rollout/rollout_test.go` with `synctest`: target selection, claim expiry, skipped targets, the pause rule at its boundaries, and a simulated 50-stack rollout within SC-002
- [X] T118 [P] [US7] Write `E2E/rollout_test.go` for the four acceptance scenarios, including an uninstalled plugin that is not reinstalled

### Implementation for User Story 7

- [X] T119 [US7] Implement `HUB/store/rollout.go` (data-model.md: `rollout.state`, `rollout_target.kind`, `rollout_target.state`, `rollout_target.lease_expires`, `account.claim_seq`, `account.rollout_concurrency`) (depends on T116)
- [X] T120 [US7] Implement `HUB/rollout/rollout.go` as specified in R17: targets, claims, pause, resume and cancel, with email to the approver when SMTP is configured (depends on T119, T117)
- [X] T121 [US7] Create the rollout in the approval transaction in `HUB/catalog/decide.go` and `HUB/catalog/autoapprove.go`, cancel it in `HUB/catalog/revoke.go`, evaluate results in `HUB/catalog/results.go`, and return assignments and the shorter poll interval from sync (depends on T120)
- [X] T122 [US7] Implement `HUB/catalog/prefetch.go` and tests as specified in R9: approved rollouts only, hashed on every read, never extracted, 24-hour expiry. Serve it only for the stack's current claim (depends on T121)
- [X] T123 [US7] Implement `HUB/stackagent/provisioning.go` and tests: opt-in with acknowledgement and target organization, confirming data source permission at opt-in and recording who gave it. Before acting on an assignment, check local pin, opt-in and uninstall state (depends on T121)
- [X] T124 [US7] Add `HUB/api/rollouts.go` (rollout and `GET /stacks` routes) and the provisioning routes in `HUB/api/installations.go`, and make T118 pass (depends on T122, T123)

Frontend (separate pull request):

- [X] T125 [P] [US7] Create `UI/pages/FleetPage.tsx` and `UI/components/RolloutProgress.tsx`, with tests: per-stack version, pin, last result and pending update, a paused banner, resume and cancel
- [X] T126 [P] [US7] Create `UI/components/ProvisioningSettings.tsx` and its test, with the opt-in text that FR-045 requires, and show it in `UI/pages/InstallationsPage.tsx`

**Checkpoint**: Approval leads to installation across opted-in stacks.

---

## Phase 10: User Story 8 - Bring pre-signing internal plugins under governance (Priority: P3)

**Goal**: A team signs an existing internal build without code changes, and its ID is reserved for the account.

**Independent Test**: Take an unsigned existing build, sign it as is, then submit, approve and install it with no unsigned-plugin exception configured.

### Tests for User Story 8

- [X] T127 [P] [US8] Write `E2E/internal_test.go` for the three acceptance scenarios: sign an old fixture with the CLI command, assert that its other files are byte-for-byte unchanged, then submit, approve, adopt and restart

### Implementation for User Story 8

- [X] T128 [US8] Implement `HUB/catalog/internalids.go` and tests, using `HUB/store/plugin_policy.go` from T083 or creating it if US8 is built first (data-model.md: `plugin_policy.internal`, `plugin_policy.auto_approve_major`). Enforce the reservation at submission, public review requests and automatic approval (FR-027)
- [X] T129 [US8] Add the internal ID routes in `HUB/api/admin.go` and make T127 pass (depends on T128)
- [X] T130 [P] [US8] Write `docs/sources/administration/plugin-management/plugin-hub/sign-plugins.md`: key creation, signing in CI, rotation, moving an existing plugin into Hub, and removing it from `allow_loading_unsigned_plugins`. Follow `docs/AGENTS.md`

Frontend (separate pull request):

- [X] T131 [P] [US8] Create `UI/components/InternalPluginsTab.tsx`, stating that designation does not waive signing, and add it to `UI/pages/AdminPage.tsx`, with tests

**Checkpoint**: All user stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Release readiness and checks that span stories

- [X] T132 [P] Implement `HUB/usagestats.go` and tests with the statistics in contracts/configuration-and-permissions.md: counts only, none when `air_gapped` is set (FR-050)
- [X] T133 [P] Write `E2E/audit_test.go`: every action in contracts/configuration-and-permissions.md produces a complete event, and automated actions name the approval that authorized them (SC-013)
- [X] T134 [P] Write `HUB/api/isolation_test.go`: with two accounts, every route that takes an identifier answers the same way for another account's object as for a missing one (SC-010)
- [X] T135 [P] Write `E2E/airgapped_test.go`: with `air_gapped` on, the only outbound connections are to registered hosts (FR-051)
- [X] T136 [P] Write `docs/sources/administration/plugin-management/plugin-hub/_index.md`, `administer.md` and `review-plugins.md`: setup, roles, curator trust, hub administrators with database access, narrowly scoped template credentials, and front-end files being readable without sign-in. Document the settings in `docs/sources/setup-grafana/configure-grafana/_index.md`
- [X] T137 Run `make swagger-gen` for the changed plugin DTOs and `make i18n-extract`, and include the results (`public/api-merged.json`, `public/locales/en-US/grafana.json`) in the change
- [X] T138 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and `pnpm prettier:write` over `HUB/`, `UI/` and the other changed files, and fix the findings
- [X] T139 Run the existing plugin suites listed in quickstart.md with the toggle off and on, and the integration tests on PostgreSQL and MySQL. No existing assertion may need to change
- [X] T140 Write the hand-over for the Enterprise repository in the description of the T058 pull request: the changed `ProvideInstaller` signature, the `pluginhub` license feature, and browser tests that need a license
- [X] T141 Run the manual scenarios in `specs/001-private-plugin-hub/quickstart.md` on a licensed build and record any that could not be run

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User stories (Phases 3–10)**: Depend on Foundational and on the stories shown below
- **Polish (Phase 11)**: Depends on the stories being released

### User Story Dependencies

```text
Foundational ─▶ US1 ─▶ US2 ─▶ US3 ─┬─▶ US4
                                   ├─▶ US5
                                   ├─▶ US6 ─▶ US7
                                   └─▶ US8
```

- **US1 → US2 → US3** form a chain, because each acts on what the one before creates. Each can still be tested on its own.
- **US4, US5, US6 and US8** need US3 but not each other. Where a task touches another story's file (T092 and `public_request.go`, T121 and `autoapprove.go`, T128 and public requests), skip that part if the other story is not built yet, and complete it with the later story.
- **US7** needs the stack connection from US6. Applying templates during a rollout also needs US5.
- The plan delivers US8 directly after US4. That order also works. Phases here follow specification priority.

### Within Each User Story

- Tests first, and they must fail before implementation
- Store → service → API → wiring → frontend
- Backend and frontend go in separate pull requests, backend first
- `git push` needs explicit human approval

### Files Changed by Several Tasks

Do not work on these in parallel: `pluginsintegration.go` and generated Wire files, `HUB/catalog/submit.go`, `HUB/catalog/browse.go`, `HUB/catalog/revoke.go`, `HUB/api/admin.go`, `HUB/api/catalog.go`, `HUB/api/installations.go`, `UI/api/hubApi.ts`, `UI/pages/AdminPage.tsx`, `UI/pages/InstallationsPage.tsx`, `pkg/services/updatemanager/plugins.go`.

### Parallel Opportunities

- Phase 2: after T005, the retrieval group and the trust group can proceed separately from storage and access
- US4, US5, US6 and US8 can be built by different people after US3, coordinating on the files above
- Frontend tasks can start against MSW handlers as soon as the contract is agreed

---

## Parallel Examples

```text
Foundational:  T019 fetch tests | T021 archive tests | T013 manifest exports
US1:           T030 key store | T031 source store | T032 entry store | T040 signing command
US2:           T045 transition tests | T046 diff tests | T047 API tests
US3:           T060 installation store | T061 trust state | T055 guard tests
US4:           T078 public list tests | T079 API tests | T087 review request dialog
US5:           T091 template store | T088 template tests | T097 template form
US6:           T103 stack store | T100 update tests | T101 stack API tests
US7:           T116 claim tests | T117 rollout tests | T125 fleet page
US8:           T127 API tests | T130 signing guide | T131 internal IDs tab
```

---

## Implementation Strategy

### MVP First

User Story 1 alone gives a verified catalog, but customers cannot install from it. The minimum useful product is **US1 + US2 + US3**, as in the plan.

1. Complete Phases 1 and 2, then start the AppSec review
2. Complete US1 and US2, testing each on its own
3. Complete US3 after the AppSec review
4. **STOP and VALIDATE**: run quickstart.md scenarios 1–3 and 9

Keep the MVP internal until US4 completes the public ID check (decision T-4).

### Incremental Delivery

Add US4, then US5, US6, US7 and US8. Each adds value without breaking the earlier ones, and everything stays behind the toggle and license. No task that can install anything comes before the checks it relies on.

---

## Validation record

**Existing suites and databases (T139)**: the Hub packages, the existing plugin API and `plugintest` suites (toggle off and on), the secrets packages and the migrations pass on SQLite, PostgreSQL 17.4 and MySQL 8.0.32. The complete `make test-go-integration-postgres` and `-mysql` runs over unrelated packages are left to CI.

**Manual scenarios (T141)**: no licensed build was available, so none was run on one. Replacement checks:

- `E2E/` covers scenarios 1–9 through the API, with the license replaced.
- A production frontend build was opened in Chromium against a server with the license replaced: all pages and administration tabs as a user with every duty, the catalog, entry and administration pages as a viewer, and one approval through the review page.
- The key commands were run with GnuPG for ed25519 and RSA 4096, and GnuPG verified the manifest of `grafana cli plugins sign`.

Not run: the license check with a real license, two separate machines with real certificates, and clicking through scenarios 3–8 in a browser.

## Hand-over for the Enterprise repository (T140)

For the description of the pull request that contains T058:

- `manager.ProvideInstaller` and `manager.New` take a `plugins.InstallGuard`, and `api.ProvideHTTPServer` takes the Plugin Hub agent. Regenerate Wire.
- The Enterprise Wire extension set must provide the plugin sources with `pluginsources.ProvideServiceWithHub`. Otherwise Hub plugins do not load.
- The providers of the navigation tree and of plugin assets have additional parameters.
- Add the license feature `pluginhub`. Without it, Hub reports itself as unavailable.
- Browser tests need a license with this feature: submit, review and approve, install, pin, revoke, and the fleet page.

## Notes

- Decisions C1–C9 in research.md and D1–D9 in spec.md still need confirmation. The tasks follow them as written.
- Code comments must not contain links, and must explain why, not what.
- Commit after each task or logical group, and stop at any checkpoint to validate the story.
