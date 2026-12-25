---

description: "Task list for Plugin Hub"
---

# Tasks: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Input**: Design documents from `/specs/001-private-plugin-hub/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for new behaviour and plan.md defines a test strategy. Write each story's tests first and confirm they fail.

**Organization**: Tasks are grouped by user story. The three P1 stories run in dependency order: US3 (trust), US1 (catalog), US2 (install). US7 (withdraw, P2) comes straight after US2, because plan.md requires blocking to ship with installing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in its phase (different files) once any tasks named in "depends on" are done
- **[Story]**: The user story the task belongs to
- `R1`–`R20` and `F1`–`F16` refer to research.md; `FR-` and `SC-` refer to spec.md
- "data-model.md: `entity.field`" cites the canonical constraints for that field. Follow that definition; it is not repeated here

## Path Conventions

- `HUB/` = `pkg/services/pluginsintegration/pluginhub/`
- `UI/` = `public/app/features/plugins/hub/`
- All other paths are relative to the repository root
- Go tests sit beside the code. Tests that need the SQL database matrix are named `TestIntegration*`. Timed behaviour uses `testing/synctest`
- Frontend tests follow the `frontend-testing-strategy` skill

---

## Phase 1: Setup

**Purpose**: Toggle, settings and package skeleton

- [X] T001 Add the experimental, off-by-default `pluginHub` toggle owned by `grafanaCatalogSquad` in `pkg/services/featuremgmt/registry.go`, following `contribute/feature-toggles.md` (the spec fixes the name, so use the legacy generation targets that allow an unprefixed name), then run `make gen-feature-toggles`
- [X] T002 [P] Parse `[plugin_hub]` into a typed struct in `pkg/setting/setting_plugin_hub.go`, call it from `pkg/setting/setting.go`, and cover it in `pkg/setting/setting_plugin_hub_test.go`. Keys and defaults are in contracts/permissions-and-config.md. An invalid host or size must stop startup with a clear error. Only parse `air_gapped` here; T117 applies its effects
- [X] T003 [P] Document the `[plugin_hub]` section in `conf/defaults.ini` and `conf/sample.ini`, using the text in contracts/permissions-and-config.md
- [X] T004 [P] Define domain types for every entity, the status, origin, state and outcome enums, and the `Account` and `Stack` types in `HUB/models.go`, per data-model.md
- [X] T005 [P] Define `errutil` errors for every `pluginHub.*` `messageId` in contracts/rest-api.md in `HUB/errors.go`. Public messages must not contain credentials or source addresses
- [X] T006 [P] Check that `.github/CODEOWNERS` covers the new `pkg/setting`, `pkg/services/sqlstore/migrations/pluginhub/` and `UI/` files, and add `@grafana/grafana-catalog` entries where it does not

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, extension points, permissions, audit and the API and UI shells

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage

- [X] T007 Create the account-scoped tables (`plugin`, `entry`, `artifact`, `template_secret`, `key`, `source`, `internal_plugin`, `settings`, `rollout`, `download_lease`, `audit_event`) in `pkg/services/sqlstore/migrations/pluginhub/account.go`. Unique indexes, per data-model.md: `plugin_hub_plugin.account_id`, `plugin_hub_plugin.plugin_id`; `plugin_hub_entry.uid`, `plugin_hub_entry.account_id`, `plugin_hub_entry.plugin_id`, `plugin_hub_entry.version`; `plugin_hub_artifact.entry_id`, `plugin_hub_artifact.os`, `plugin_hub_artifact.arch`; `plugin_hub_template_secret.entry_id`, `plugin_hub_template_secret.name`; `plugin_hub_key.uid`, `plugin_hub_key.account_id`, `plugin_hub_key.key_id`, `plugin_hub_key.fingerprint`; `plugin_hub_source.uid`, `plugin_hub_source.account_id`, `plugin_hub_source.host`; `plugin_hub_internal_plugin.account_id`, `plugin_hub_internal_plugin.plugin_id`; `plugin_hub_rollout.account_id`, `plugin_hub_rollout.entry_id`, `plugin_hub_rollout.stack_id`; `plugin_hub_audit_event.event_uid`; and one row per account in `plugin_hub_settings`. `template` is nullable, per data-model.md: `plugin_hub_entry.template`. Column sizes must keep the indexes within MySQL key limits
- [X] T008 [P] Create the stack-scoped tables (`installation`, `replica_status`, `preference`, `template_datasource`) in `pkg/services/sqlstore/migrations/pluginhub/stack.go`. Unique indexes, per data-model.md: `plugin_hub_installation.stack_id`, `plugin_hub_installation.plugin_id`; `plugin_hub_replica_status.installation_id`, `plugin_hub_replica_status.instance_name`; `plugin_hub_template_datasource.org_id`, `plugin_hub_template_datasource.datasource_uid`; and one row per stack in `plugin_hub_preference`
- [X] T009 Register both files at the end of `AddMigration` in `pkg/services/sqlstore/migrations/migrations.go` and regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with the command in `migration_ids_golden_test.go` (depends on T007, T008)
- [X] T010 Define `AccountProvider`, `StackDirectory`, `AuditSink`, `InstallStore` and `CatalogStore` in `HUB/extension.go`, per contracts/extension-points.md. Compose `CatalogStore` from one sub-interface per domain (keys, sources, designations, settings, entries, template secrets, rollout, leases, audit). Define every sub-interface now so Enterprise can build against them; embed each in `CatalogStore` when its story implements it. Every account-scoped method takes an `Account`. Distinguish "not found" from "unavailable" (depends on T004, T005)
- [X] T011 Implement `LocalAccountProvider`, `LocalStackDirectory` and `NoopAuditSink` with tests in `HUB/hubimpl/local.go` (depends on T010)
- [X] T012 Implement the transactional base and append-only audit store in `HUB/store/catalog.go` and `HUB/store/audit.go`. The base must let a change and its audit event share one transaction. Per data-model.md: `plugin_hub_audit_event.actor_type`, `plugin_hub_audit_event.outcome`, `plugin_hub_audit_event.event_uid` (repeats are ignored), `plugin_hub_audit_event.count`, `plugin_hub_audit_event.reason_code`, `plugin_hub_audit_event.forwarded_at` (depends on T009, T010)
- [X] T013 Create the reusable conformance suite in `HUB/store/storetest/conformance.go`, run by `HUB/store/catalog_integration_test.go`. Start with account isolation, audit atomicity (a rolled-back change leaves no event) and repeated `event_uid`. Later store tasks extend it (depends on T012)

### Permissions, audit and activation

- [X] T014 Add `plugins.catalog:submit`, `plugins.catalog:curate` and `plugins.catalog:admin` with their three fixed roles in `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go`, and extend `accesscontrol_test.go`. Grants are in contracts/permissions-and-config.md. Organization Admin gets none, and no action implies another
- [X] T015 Implement the audit service in `HUB/hubimpl/audit.go` with tests in `audit_test.go`: success events written in the caller's transaction, refusals and failures recorded separately, identical refusals by one actor combined per minute with a count, and a slow or failing `AuditSink` never affecting the action (R15) (depends on T012, T011)
- [X] T016 Implement the activation check (toggle **and** `licensing.FeatureEnabled("pluginhub")`, evaluated on every call) in `HUB/hubimpl/activation.go`, with tests using `licensingtest.FakeLicensing` (R16)
- [X] T017 [P] Define all metrics from contracts/permissions-and-config.md in `HUB/hubimpl/metrics.go` with an injected registerer and fixed label sets, following `contribute/backend/instrumentation.md`, and test registration and label values
- [X] T018 Create the API shell in `HUB/api/api.go`: route registration through `routing.RouteRegister` under `/api/plugin-hub`, `404` on every path when inactive, refusal of anonymous users, pagination (at most 100 per page), and error mapping. Handlers only bind, authorize and map errors (depends on T016, T005)
- [X] T019 Add authorization in `HUB/api/authorize.go` that audits every refusal. Catalog actions use `UseGlobalOrg`; `plugins:install` uses `UseGlobalOrSingleOrg` (F13, R12) (depends on T018, T015, T014)
- [X] T020 [P] Create a table-driven permission matrix in `HUB/api/permissions_test.go`: every registered endpoint against every role, including Organization Admin and single-organization mode. It must fail when a registered route has no row, so each later endpoint has to add one (depends on T019)
- [X] T021 Bind the replaceable implementations in `WireExtensionSet` and the rest in `WireSet` in `pkg/services/pluginsintegration/pluginsintegration.go`, make the API service reachable from `pkg/registry/backgroundsvcs/background_services.go`, and run `make gen-go` (depends on T019, T017)

### Frontend shell (separate PR)

- [X] T022 [P] Add the three `plugins.catalog:*` actions to `public/app/types/accessControl.ts` and permission helpers with tests to `UI/permissions.ts`
- [X] T023 [P] Create the RTK Query base API with tag types and shared types in `UI/api/baseApi.ts` and `UI/api/types.ts`, register it in the store alongside the existing API clients, and map `pluginHub.*` message IDs to translated text in `UI/api/errors.ts`
- [X] T024 Add lazy routes under `/plugin-hub` in `UI/routes.tsx` and register them in `public/app/routes/routes.tsx`, present only when the toggle is on and `featureEnabled('pluginhub')` is true (depends on T022)
- [X] T025 [P] Create `UI/components/UntrustedText.tsx`, which renders author text as plain text only (R20), with tests for HTML, Markdown, link and script-like input
- [X] T026 Add a "Plugin Hub" entry for signed-in organization members in `pkg/services/navtree/navtreeimpl/admin.go`, shown only when Hub is active, with a test for active and inactive states. Ship in the backend PR (depends on T016)

**Checkpoint**: With the toggle and a fake licence on, `/api/plugin-hub` answers and refusals are audited. With either off, it returns `404`.

---

## Phase 3: User Story 3 - Establish account signing trust (Priority: P1)

**Goal**: Account admins manage keys, sources, internal designations and settings. Plugins can be signed offline, and the system can fetch, unpack and verify a build against the right trust set.

**Independent Test**: Register a key, verify a plugin signed with it, rotate to a second key, retire and revoke the first, and check the result for each. Confirm another account's key and a claimed `grafana` level are rejected.

### Tests for User Story 3

- [X] T027 [P] [US3] Write verifier table tests in `HUB/trust/verifier_test.go`, generating keys in the test. Cover: unsigned with development mode on and with the ID in `allow_loading_unsigned_plugins`; altered or extra files; unknown key; another account's key; an account key claiming `grafana`; a publisher mismatch; missing `rootUrls`; a non-matching stack address; text around the clear-signed block; assets altered, missing or also in `files`; and active, retired and revoked keys
- [X] T028 [P] [US3] Write fetcher tests in `HUB/fetch/client_test.go` with local TLS servers and an injected resolver. Cover: plain HTTP, `file:`, URLs with embedded credentials, unregistered hosts, redirects at each hop, DNS rebinding, IPv4-mapped and NAT64 forms, metadata addresses, private ranges with and without permission, credentials not forwarded to another host or a subdomain, ignored proxy variables, and size and time limits on bytes actually read
- [X] T029 [P] [US3] Write unpacking tests in `HUB/archive/unpack_test.go`. Cover: `../`, absolute paths, symlinks and special files, duplicate and case-only duplicate names, expansion beyond the limit, file count, both layouts in contracts/manifest.md, and no files left after a failure
- [X] T030 [P] [US3] Write key, source, designation and settings service tests in `HUB/hubimpl/account_admin_test.go`. Cover: private key material, multi-key files and public key IDs refused; key state transitions; credentials absent from every output; and an audit event for each change and refusal
- [X] T031 [P] [US3] Write tests for both `sign` forms in `pkg/cmd/grafana-cli/commands/sign_command_test.go`, including verification by the Hub verifier, `gpg`-equivalent output, and nothing written on failure

### Implementation for User Story 3

- [X] T032 [US3] Implement keys, sources, designations and settings in `HUB/store/keys.go`, `HUB/store/sources.go`, `HUB/store/internal_plugins.go` and `HUB/store/settings.go`, embed their interfaces in `CatalogStore`, and extend the conformance suite. Per data-model.md: `plugin_hub_key.state`, `plugin_hub_key.publisher` (immutable), `plugin_hub_source.host`, `plugin_hub_source.auth_type`, `plugin_hub_source.allow_private_network`, `plugin_hub_settings.max_concurrent_downloads`, `plugin_hub_settings.allow_major_updates`
- [X] T033 [US3] Implement key registration, retire and revoke in `HUB/hubimpl/keys.go`. The server computes the ID and fingerprint. Refuse private material, multi-key files, and any ID used by a static or cached Grafana key. Account keys never enter the existing key store (R5, FR-020, FR-021). Per data-model.md: `plugin_hub_key.public_key`, `plugin_hub_key.key_id`, `plugin_hub_key.fingerprint`, `plugin_hub_key.publisher`, `plugin_hub_key.state` (depends on T032)
- [X] T034 [P] [US3] Implement sources in `HUB/hubimpl/sources.go`: encrypt credentials with `secrets.Service`, merge read-only `allowed_hosts` entries, and never return a credential. Per data-model.md: `plugin_hub_source.host`, `plugin_hub_source.auth_type`, `plugin_hub_source.credential`, `plugin_hub_source.allow_private_network` (depends on T032)
- [X] T035 [P] [US3] Implement designations (merging read-only `internal_plugin_ids`) and account settings in `HUB/hubimpl/internal_plugins.go` and `HUB/hubimpl/settings.go`. A designation has no effect on verification (FR-023). Per data-model.md: `plugin_hub_internal_plugin.plugin_id`, `plugin_hub_settings.max_concurrent_downloads`, `plugin_hub_settings.allow_major_updates` (depends on T032)
- [X] T036 [P] [US3] Register the `credential` column for key rotation in `pkg/services/secrets/migrator/migrator.go` using the Base64 rotator, with a re-encryption test. Per data-model.md: `plugin_hub_source.credential` (depends on T009)
- [X] T037 [P] [US3] Implement the hardened client in `HUB/fetch/client.go` per R8: exact host match on every hop, the address check in the dialer's `Control` hook, per-request credentials, no environment proxy, and streamed limits with a running SHA-256
- [X] T038 [P] [US3] Implement safe unpacking to a caller-supplied staging directory in `HUB/archive/unpack.go`, enforcing the R8 limits on real bytes and removing everything on failure
- [X] T039 [P] [US3] Extend `pkg/plugins/manager/signature/manifest.go` with an optional `assets` field and a calculator option that accepts verified asset paths as expected files. Without the option, behaviour is unchanged. Add cases for both to `manifest_test.go`
- [X] T040 [US3] Implement `HUB/trust/verifier.go`: choose the key set from the **recorded origin** (table in R5), enforce every rule in contracts/manifest.md, reuse `signature.NewCalculator` with an origin-specific `KeyRetriever`, and return the verified manifest, level, fingerprint and publisher, or a fixed reason code. It must not import `pluginstore` (depends on T039, T033)
- [X] T041 [US3] Implement the shared "fetch → unpack → fetch and place assets → verify" step in `HUB/hubimpl/verifybuild.go`, used by adoption, submission, approval and install. It works only in `staging/<random>/` under `<paths.data>/plugin-hub` and always cleans up (depends on T037, T038, T040, T034)
- [X] T042 [US3] Implement adoption in `HUB/hubimpl/adoption.go` with tests: only for designated IDs, fetch and unpack the build, check its ID and version, and return an unsigned v2 manifest covering its exact contents (FR-024). Nothing is saved (depends on T041, T035)
- [X] T043 [P] [US3] Implement `plugins sign` in `pkg/cmd/grafana-cli/commands/sign_command.go` and register it in `commands.go` so that it runs without a server, configuration or network. Read the passphrase only from `GF_PLUGIN_SIGNING_KEY_PASSPHRASE` or a prompt (contracts/cli.md) (depends on T039)
- [X] T044 [US3] Add the key, source, designation, adoption-manifest, settings and audit-list endpoints in `HUB/api/account_admin.go` with Swagger annotations and permission-matrix rows. Request types may carry credentials; response types must have no field for them (depends on T033, T034, T035, T042)
- [X] T045 [US3] Build the Account Settings page (keys, sources, internal plugins with adoption, settings, audit) in `UI/pages/AccountSettings.tsx`, with components in `UI/components/account/`, endpoints in `UI/api/accountApi.ts`, and tests. Confirm key revocation with its consequences, and never pre-fill a credential (depends on T024, T023, T044)

**Checkpoint**: Trust can be administered, and any build can be verified or refused with a reason.

---

## Phase 4: User Story 1 - Submit and approve a private plugin (Priority: P1)

**Goal**: A governed catalog in which one person submits a signed build and a different person approves or rejects it.

**Independent Test**: Submit a signed plugin as an author, approve it as another user, and confirm that only members of that account see it as approved. Self-approval is refused and audited.

### Tests for User Story 1

- [X] T046 [P] [US1] Write submission tests in `HUB/hubimpl/submit_test.go`. Cover each "Submission" case in quickstart.md scenario 2, a duplicate version, ID collisions (core, preinstalled, `grafana-` prefix, public, other publisher, nested), and the public catalog being unreachable. Every failure must create nothing and leave staging empty
- [X] T047 [P] [US1] Write decision tests in `HUB/hubimpl/decide_test.go`. Cover: self-approval with every role held, service accounts refused, two simultaneous decisions, content changed since submission, key retired or revoked, source removed, and approval of a rejected entry
- [X] T048 [P] [US1] Write API tests in `HUB/api/entries_test.go` for the visible-fields table in contracts/rest-api.md (every role and status), `404` for another account's entry, and every error status

### Implementation for User Story 1

- [X] T049 [US1] Implement plugins, entries and artifacts in `HUB/store/entries.go`, embed the interface in `CatalogStore`, and extend the conformance suite with uniqueness, immutability, conflicting decisions and isolation. Per data-model.md: `plugin_hub_plugin.origin`, `plugin_hub_plugin.publisher`, `plugin_hub_entry.version`, `plugin_hub_entry.status`, `plugin_hub_entry.revision`, `plugin_hub_entry.submitter_type`, `plugin_hub_artifact.os`, `plugin_hub_artifact.arch`, `plugin_hub_artifact.sha256`, `plugin_hub_artifact.size`, `plugin_hub_artifact.manifest`
- [X] T050 [P] [US1] Implement ID reservation checks in `HUB/hubimpl/reservedids.go` per R13, including nested plugins. Fail closed when the public catalog is unreachable; use only local checks when `air_gapped` is set
- [X] T051 [US1] Implement account submission in `HUB/hubimpl/submit.go`: ID and version checks, then the shared build check, then the entry, plugin ownership, artifact and audit event in one transaction. Refuse `origin: public` until T116 and a `template` until T098, with `pluginHub.invalidRequest`. Record the submission and verification-failure metrics. Per data-model.md: `plugin_hub_entry.version`, `plugin_hub_entry.signature_level`, `plugin_hub_entry.key_fingerprint`, `plugin_hub_entry.submitter_type`, `plugin_hub_plugin.publisher`, `plugin_hub_artifact.sha256` (depends on T049, T050, T041)
- [X] T052 [US1] Implement the single "is this entry usable?" function in `HUB/hubimpl/usability.go` with table tests, following "When an entry is usable" in data-model.md, including the exception for a copy already installed when a version is revoked without blocking. Every later check calls this function. Per data-model.md: `plugin_hub_entry.status`, `plugin_hub_entry.blocked`, `plugin_hub_key.state` (depends on T049)
- [X] T053 [US1] Implement approve and reject in `HUB/hubimpl/decide.go`: human users only, submitter check inside the decision transaction, full re-fetch and checksum comparison before approval, and a required reason for rejection. A failed check leaves the entry submitted. Record the decision metric. Per data-model.md: `plugin_hub_entry.status`, `plugin_hub_entry.decided_by`, `plugin_hub_entry.decided_at`, `plugin_hub_entry.decision_reason`, `plugin_hub_entry.revision` (depends on T051)
- [X] T054 [US1] Build the review model and diff in `HUB/hubimpl/review.go` with tests, matching "Review response" in contracts/rest-api.md, against the highest lower approved version (depends on T049)
- [X] T055 [US1] Add list, detail, review, submit, approve and reject endpoints in `HUB/api/entries.go`, with role-dependent response mapping in `HUB/api/entry_dto.go`, Swagger annotations and permission-matrix rows. Per data-model.md: `plugin_hub_artifact.url` (depends on T053, T054)
- [X] T056 [US1] Build the Catalog page and submit dialog in `UI/pages/Catalog.tsx` and `UI/components/SubmitDialog.tsx`, with endpoints in `UI/api/entriesApi.ts` and per-role tests (depends on T023, T024, T055)
- [X] T057 [US1] Build the review page in `UI/pages/EntryReview.tsx` and `UI/components/review/` with tests: every item in FR-007 except the template (T105), highlighted new permissions, the FR-008 notice, a prominent service-account warning, approve and reject, and a clear message on a revision conflict. Render author text with `UntrustedText` (depends on T025, T056)

**Checkpoint**: Entries can be submitted, reviewed and decided. Nothing can be installed yet.

---

## Phase 5: User Story 2 - Install an approved plugin safely (Priority: P1)

**Goal**: One-action install that verifies everything before touching the running version, with rollback and convergence of all replicas.

**Independent Test**: Install an approved entry and confirm it runs. Change the content at the same address and confirm nothing is installed. Make a replacement fail at each step and confirm the old version still answers.

**⚠️ Release gate**: AppSec reviews R4, R5, R8 and R14 before this phase merges (plan.md, Security Design). Do not release it without Phase 6.

### Tests for User Story 2

- [X] T058 [P] [US2] Write installer tests in `HUB/install/installer_test.go` that inject a failure at every step in R4. The old version must still answer, with no partial files and no committed record. Also cover: content changed, not approved, key revoked, incompatible version or platform, missing dependencies named and not fetched, `takeOver`, CDN setting, a second concurrent change, and `plugin_admin_enabled = false`
- [X] T059 [P] [US2] Write load tests in `HUB/managed/source_test.go` and `HUB/trust/calculator_test.go`: a file changed on disk is refused at next load, a missing manifest is `Invalid` rather than `Unsigned`, a manual copy cannot shadow a Hub plugin, a directory without an active record is ignored, an unreachable catalog uses the last known state, and non-Hub sources give the same result as today
- [X] T060 [P] [US2] Write convergence tests with `testing/synctest` in `HUB/reconcile/converge_test.go`: two replicas with separate data directories converge with one install event, lost files are downloaded again, and failures back off from 1 minute to 1 hour
- [X] T061 [P] [US2] Write tests for every row of the R17 table and "Changes to existing endpoints" in contracts/rest-api.md, in `pkg/api/plugins_test.go`, `pkg/services/updatemanager/plugins_test.go`, `pkg/services/pluginsintegration/pluginchecker/checker_test.go` and `pkg/services/pluginsintegration/plugininstaller/service_test.go`

### Implementation for User Story 2

- [X] T062 [US2] Implement installations and replica status in `HUB/store/installations.go` with integration tests: optimistic locking, and `removed` rows kept. The stack audit event is written in the same transaction as the change. Per data-model.md: `plugin_hub_installation.state`, `plugin_hub_installation.revision`, `plugin_hub_installation.pinned`, `plugin_hub_installation.public_key`, `plugin_hub_installation.archive_sha256`, `plugin_hub_replica_status.instance_name`, `plugin_hub_replica_status.updated`
- [X] T063 [P] [US2] Forward stack events to the account's log in `HUB/hubimpl/auditforward.go` with retry and tests, doing nothing when both share one database. Per data-model.md: `plugin_hub_audit_event.forwarded_at`, `plugin_hub_audit_event.event_uid` (depends on T015)
- [X] T064 [US2] Implement the managed directory layout, plugin source and "is this Hub-managed?" lookup in `HUB/managed/source.go` and `HUB/managed/lookup.go` (R3). Only active installation records are supplied. Depend on the store and configuration only; never import `pluginstore`. Per data-model.md: `plugin_hub_installation.state` (depends on T062)
- [X] T065 [US2] Implement the load gate in `HUB/trust/gate.go` and call it from the managed source: recheck usability through T052 using the last known state when the catalog is unreachable. It must work with Hub inactive (R16) (depends on T052, T064)
- [X] T066 [US2] Implement the `plugins.SignatureCalculator` wrapper in `HUB/trust/calculator.go`: verify Hub sources with the recorded origin and stored key, report a missing signature as invalid, and delegate all other sources unchanged. Replace the binding in `pkg/services/pluginsintegration/pluginsintegration.go` (depends on T040, T064)
- [X] T067 [US2] Load the managed source after core sources and before other external sources in **both** paths in `pkg/services/pluginsintegration/pluginstore/store.go` (`ProvideService` and `starting`), with tests in `store_test.go`. Do this here rather than in `sources.Registry`, which Enterprise may replace (depends on T064, T066)
- [X] T068 [P] [US2] Implement the approved-archive cache in `HUB/install/cache.go` with tests: keyed by SHA-256, checksum rechecked on every read, and filled only from approved entries (FR-030)
- [X] T069 [US2] Implement the installer in `HUB/install/installer.go`, following R4 step by step for install, version change and uninstall. Confirm the plugin is in the loader's result (F9), serialize changes per plugin, and leave a manual copy's files in place. Take a download-limiter interface that is unlimited until T110. Record the install count, duration and verification-failure metrics. Per data-model.md: `plugin_hub_installation.desired_version`, `plugin_hub_installation.previous_version`, `plugin_hub_installation.state`, `plugin_hub_installation.revision` (depends on T041, T065, T067, T068)
- [X] T070 [US2] Implement the reconciler service, jitter and backoff, and the convergence loop in `HUB/reconcile/service.go` and `HUB/reconcile/converge.go`. The loop uses the installer, reports replica status and deletes stale status rows. Register it in `pkg/registry/backgroundsvcs/background_services.go`. The service must run even when Hub is inactive, because blocking depends on it. Maintain the installations and last-successful-sync gauges. Per data-model.md: `plugin_hub_replica_status.updated` (depends on T069)
- [X] T071 [US2] Implement install preview (blockers, address coverage, missing dependencies, manual copy) in `HUB/hubimpl/preview.go` with tests. Template fields come in T104 (depends on T069)
- [X] T072 [US2] Add list, preview, install and uninstall endpoints in `HUB/api/installations.go` with error mapping, Swagger annotations and permission-matrix rows (depends on T071)
- [X] T073 [US2] Change `pkg/api/plugins.go` for managed plugins: install returns `409 pluginHub.managedPlugin`, uninstall goes through the Hub installer even when Hub is inactive, and assets are served with `Cache-Control: no-cache` (depends on T069)
- [X] T074 [P] [US2] Exclude managed plugins in `pkg/services/pluginsintegration/pluginchecker/service.go` and `pkg/services/updatemanager/plugins.go` so their IDs are never sent to grafana.com, and skip them with a warning in `pkg/services/pluginsintegration/plugininstaller/service.go` (depends on T064)
- [X] T075 [US2] Complete the wiring in `pkg/services/pluginsintegration/pluginsintegration.go`, run `make gen-go`, and confirm that `managed` and `trust` cause no import cycle (depends on T070, T072, T073, T074)
- [X] T076 [US2] Build the Installations page and install dialog (preview, blockers, explicit take-over confirmation, uninstall, replica status) in `UI/pages/Installations.tsx` and `UI/components/InstallDialog.tsx`, with endpoints in `UI/api/installationsApi.ts` and tests (depends on T056, T072)
- [X] T077 [P] [US2] In `public/app/features/plugins/admin/`, route Hub-managed plugins to Plugin Hub and make no grafana.com lookup for their IDs, with tests in `api.test.ts` and `pages/PluginDetails.test.tsx`. Expose the managed marker in the existing plugin list response in `pkg/api/plugins.go` (backend PR) (depends on T073)
- [X] T078 [US2] Write `TestIntegrationPluginHub` in `pkg/tests/api/plugins/plugin_hub_test.go`. The test server uses OSS licensing, which keeps Hub off, so first add a test-only way to supply `licensingtest.FakeLicensing` in `pkg/tests/testinfra/testinfra.go` and the test wiring in `pkg/server/`; it must not be reachable from a production build or configuration. Then register a key and source, submit, approve, install, check the plugin answers, and check one audit event per action (quickstart.md scenario 1) (depends on T075)

**Checkpoint**: An approved plugin installs safely on one stack with several replicas.

---

## Phase 6: User Story 7 - Withdraw a bad plugin (Priority: P2, ships with US2)

**Goal**: Curators can revoke a version and, optionally, stop it everywhere.

**Independent Test**: Install and pin a version, revoke it with blocking, and confirm it stops within 15 minutes and stays off after a restart and with the toggle off.

### Tests for User Story 7

- [X] T079 [P] [US7] Write revocation tests in `HUB/hubimpl/revoke_test.go`: reason required, humans only, re-approval refused, conflicting revisions, and the affected-entry list for a revoked key
- [X] T080 [P] [US7] Write block-loop tests with `testing/synctest` in `HUB/reconcile/block_test.go`: blocked within 15 minutes, also when pinned, with Hub inactive, during a slow download, and on reconnection after an outage. An unavailable catalog never unblocks, and a revoked key stops everything signed only by it

### Implementation for User Story 7

- [X] T081 [US7] Implement revoke with optional blocking in `HUB/hubimpl/revoke.go`, and return affected entries when a key is revoked in `HUB/hubimpl/keys.go`. Per data-model.md: `plugin_hub_entry.status`, `plugin_hub_entry.blocked`, `plugin_hub_entry.revoked_by`, `plugin_hub_entry.revoked_at`, `plugin_hub_entry.revoke_reason`, `plugin_hub_entry.revision`, `plugin_hub_key.state` (depends on T053)
- [X] T082 [US7] Implement the 60-second block loop in `HUB/reconcile/block.go`, independent of the other loops: refresh entry and key state, save the block locally, unload the plugin, and flag copies revoked without blocking. A pin survives a block and no other version is chosen. Per data-model.md: `plugin_hub_installation.state`, `plugin_hub_installation.block_reason`, `plugin_hub_installation.flagged`, `plugin_hub_installation.pinned` (depends on T070, T052)
- [X] T083 [US7] Return `404` for a blocked plugin's assets in `pkg/api/plugins.go` even when a manual copy of the same ID exists on disk, with a test (depends on T082)
- [X] T084 [US7] Add the revoke endpoint in `HUB/api/entries.go` with Swagger annotations and a permission-matrix row (depends on T081)
- [X] T085 [US7] Add a revoke dialog (reason, block choice and its effect) in `UI/components/review/RevokeDialog.tsx`, and blocked and flagged states with reasons on the Installations page, with tests (depends on T057, T076, T084)

**Checkpoint**: First useful release (plan.md slices 0–3): trust, catalog, install and withdraw.

---

## Phase 7: User Story 4 - Keep plugins current, with pinning (Priority: P2)

**Goal**: Unpinned plugins follow newer approved versions; pinned plugins stay put.

**Independent Test**: With one pinned and one unpinned installation, approve a minor version and confirm only the unpinned one updates.

### Tests for User Story 4

- [X] T086 [P] [US4] Write table tests for every rule under "Update selection" in data-model.md in `HUB/reconcile/selection_test.go`, including another publisher or origin, pre-releases, no downgrade, and no fallback to an older candidate
- [X] T087 [P] [US4] Write update-loop and pin tests in `HUB/reconcile/update_test.go` and `HUB/hubimpl/pin_test.go`: one replica acts, a failed update keeps the old version and is visible, and pinning to another version runs a full install

### Implementation for User Story 4

- [X] T088 [P] [US4] Implement update selection as a pure function in `HUB/reconcile/selection.go`. Per data-model.md: `plugin_hub_settings.allow_major_updates`, `plugin_hub_installation.origin`, `plugin_hub_installation.publisher`, `plugin_hub_installation.pinned`
- [X] T089 [US4] Implement the update loop in `HUB/reconcile/update.go`, run by one replica through `serverlock` and only while Hub is active. It uses the installer, records the available version and last result, and observes update lag. Per data-model.md: `plugin_hub_installation.available_version`, `plugin_hub_installation.last_update_result`, `plugin_hub_installation.last_update_at` (depends on T088, T070)
- [X] T090 [US4] Implement pin and unpin in `HUB/hubimpl/pin.go`, and support `pin` in the install request. Per data-model.md: `plugin_hub_installation.pinned`, `plugin_hub_installation.desired_version`, `plugin_hub_installation.revision` (depends on T069)
- [X] T091 [US4] Add the pin and unpin endpoints in `HUB/api/installations.go` with Swagger annotations and permission-matrix rows (depends on T090)
- [X] T092 [US4] Show pins, available updates (including major versions offered but not applied) and update failures on `UI/pages/Installations.tsx`, with pin and unpin actions and tests (depends on T091, T089, T076)

**Checkpoint**: quickstart.md scenarios 3 and 4 pass.

---

## Phase 8: User Story 5 - Install a pre-configured data source (Priority: P2)

**Goal**: A template creates a working data source without its credentials ever being shown.

**Independent Test**: Publish an entry with a canary credential, search every view and output for it, install, and confirm the data source connects. Change its URL and confirm the credential is not sent.

### Tests for User Story 5

- [X] T093 [P] [US5] Write template validation tests in `HUB/hubimpl/template_test.go`: a wrong type, and secrets in visible settings (declared by the plugin, credential-like names at any depth, URLs containing credentials). Errors name the field and never its value
- [X] T094 [P] [US5] Write destination tests in `pkg/services/datasources/service/datasource_test.go`: credentials dropped when the type, URL, access, database, user or an unlisted `jsonData` key changes; kept for `nonDestinationKeys`; kept when new values are supplied; unrelated secrets and untracked data sources unaffected; and enforced with Hub inactive
- [X] T095 [P] [US5] Write creation tests in `HUB/hubimpl/template_datasource_test.go`: every `template.status` in contracts/rest-api.md, permission checked in the chosen organization, a failure not undoing the install, and an update never changing a customized data source (FR-040)

### Implementation for User Story 5

- [X] T096 [US5] Implement template secrets in `HUB/store/template_secrets.go` and tracked data sources in `HUB/store/template_datasources.go`, embed the interface in `CatalogStore`, and extend the conformance suite. Names cannot be added or removed after submission, and one method returns decrypted values, for the install service only. Per data-model.md: `plugin_hub_template_secret.name`, `plugin_hub_template_secret.value`, `plugin_hub_template_datasource.org_id`, `plugin_hub_template_datasource.datasource_uid`
- [X] T097 [P] [US5] Register the `value` column for key rotation in `pkg/services/secrets/migrator/migrator.go`, with a re-encryption test. Per data-model.md: `plugin_hub_template_secret.value`
- [X] T098 [US5] Validate templates and separate credentials in `HUB/hubimpl/template.go`, and accept `template` in `HUB/hubimpl/submit.go` (R14, FR-035). Per data-model.md: `Template.type`, `Template.nonDestinationKeys`, `Template.credentialNames`, `plugin_hub_entry.template` (depends on T096)
- [X] T099 [US5] Add the template and its diff, with changed destinations highlighted, to `HUB/hubimpl/review.go` and to entry detail in `HUB/api/entry_dto.go` as names with `configured` only (depends on T098)
- [X] T100 [US5] Implement credential replacement and its endpoint in `HUB/hubimpl/template_credentials.go` and `HUB/api/entries.go`, with the access rule from contracts/rest-api.md, an audit event and a permission-matrix row. The new value applies to data sources created afterwards. Per data-model.md: `plugin_hub_template_secret.name`, `plugin_hub_template_secret.value` (depends on T096)
- [X] T101 [US5] Declare a small destination-guard interface in `pkg/services/datasources/datasources.go`, implement it in `HUB/hubimpl/destination.go` using the database only (to avoid a wiring cycle), and call it in `UpdateDataSource` in `pkg/services/datasources/service/datasource.go` after admission has set the final values and before stored secrets are merged. Per data-model.md: `Template.nonDestinationKeys` (depends on T096)
- [X] T102 [P] [US5] Delete tracking rows with their data source in `pkg/services/datasources/service/store.go` and with their organization in `pkg/services/org/orgimpl/store.go`, with tests (depends on T096)
- [X] T103 [US5] Create the data source after a successful install in `HUB/hubimpl/template_datasource.go`: check `datasources:create` in the chosen organization, use the normal data source service so usual permissions apply, record tracking, and never fail the install. Per data-model.md: `plugin_hub_template_datasource.datasource_uid` (depends on T101, T069)
- [X] T104 [US5] Add template settings, credential names, `canCreateDatasource` and `queryAccess` to `HUB/hubimpl/preview.go`, and template handling to install in `HUB/api/installations.go` (depends on T103, T071)
- [X] T105 [US5] Add template input to `UI/components/SubmitDialog.tsx`, the template and diff to `UI/components/review/`, credential replacement in `UI/components/TemplateCredentials.tsx`, and the organization choice, query-access notice and result to `UI/components/InstallDialog.tsx`, with tests (depends on T099, T100, T104, T076, T057)

**Checkpoint**: quickstart.md scenario 5 passes.

---

## Phase 9: User Story 6 - Roll out across a fleet (Priority: P2)

**Goal**: Approve once and have the plugin arrive on every opted-in stack, within a download limit and with visible progress.

**Independent Test**: With three simulated stacks sharing one `CatalogStore`, opt in two, approve an entry, and confirm it installs on exactly those two with status shown for each.

**Scope**: Delivery across real stacks needs the Enterprise bindings (R1) and cannot be accepted from this repository.

### Tests for User Story 6

- [X] T106 [P] [US6] Write simulated-fleet tests with `testing/synctest` in `HUB/reconcile/rollout_test.go`: opted-in stacks only, only entries approved after opt-in, one failing stack isolated and retried, an uninstalled plugin not returning, and templates applied only with the second opt-in and while the person who opted in still has permission
- [X] T107 [P] [US6] Extend `HUB/store/storetest/conformance.go` with lease tests: the limit holds under concurrency, renewal, release, and recovery after expiry

### Implementation for User Story 6

- [X] T108 [P] [US6] Implement preferences in `HUB/store/preferences.go` and `HUB/hubimpl/preferences.go` with tests and auditing. Per data-model.md: `plugin_hub_preference.auto_provision`, `plugin_hub_preference.auto_provision_since`, `plugin_hub_preference.apply_templates`, `plugin_hub_preference.target_org_id`, `plugin_hub_preference.opted_in_by`
- [X] T109 [P] [US6] Implement rollout status and download leases in `HUB/store/rollout.go` and `HUB/store/leases.go`, and embed their interfaces in `CatalogStore`. Per data-model.md: `plugin_hub_rollout.state`, `plugin_hub_rollout.reason`, `plugin_hub_rollout.next_attempt_at`, `plugin_hub_download_lease.expires_at`
- [X] T110 [US6] Implement the lease-based limiter (R11) in `HUB/install/limiter.go` and use it for every installer download, so installs, updates, rollouts and convergence all count. Per data-model.md: `plugin_hub_settings.max_concurrent_downloads`, `plugin_hub_download_lease.expires_at` (depends on T109, T069)
- [X] T111 [US6] Implement the auto-provisioning loop in `HUB/reconcile/rollout.go`, run by one replica through `serverlock` while Hub is active, reporting status with fixed reason codes. Apply templates through T103. Per data-model.md: `plugin_hub_rollout.state`, `plugin_hub_rollout.reason`, `plugin_hub_preference.auto_provision_since`, `plugin_hub_preference.opted_in_by` (depends on T108, T110, T070, T103)
- [X] T112 [US6] Add the preferences and rollout-status endpoints in `HUB/api/preferences.go` and `HUB/api/rollout.go` with Swagger annotations and permission-matrix rows. `applyTemplates` requires a target organization and the caller's `datasources:create` there (depends on T111)
- [X] T113 [US6] Build the Rollout page in `UI/pages/Rollout.tsx` and the opt-in form in `UI/components/ProvisioningPreferences.tsx`, with endpoints in `UI/api/rolloutApi.ts` and tests (depends on T112, T076)

**Checkpoint**: quickstart.md scenario 7 passes with simulated stacks.

---

## Phase 10: User Story 8 - Browse public and private plugins together (Priority: P3)

**Goal**: One catalog with clear origins, account approval of public plugins, and an air-gapped mode.

**Independent Test**: On a connected account, check origin labels, nominate a public plugin, approve it and install it. With air-gapped mode on, confirm that only private entries appear and nothing outside is contacted.

### Tests for User Story 8

- [X] T114 [P] [US8] Write nomination tests in `HUB/hubimpl/nominate_test.go`: one artifact per platform, only Grafana's keys accepted, `sourceUrl` and `assets` refused, an unapproved public version not installable, and nominations refused when air-gapped
- [X] T115 [P] [US8] Write an air-gapped test in `pkg/tests/api/plugins/plugin_hub_airgapped_test.go` with a transport that fails on any unregistered destination, covering startup, browse, submit and install (SC-011)

### Implementation for User Story 8

- [X] T116 [US8] Implement public nominations in `HUB/hubimpl/nominate.go` and accept `origin: public` in submission. Archive locations come from grafana.com, never from the caller. Per data-model.md: `plugin_hub_plugin.origin`, `plugin_hub_plugin.publisher`, `plugin_hub_artifact.os`, `plugin_hub_artifact.arch`, `plugin_hub_artifact.sha256`, `plugin_hub_entry.signature_level` (depends on T051)
- [X] T117 [US8] Apply every forced change in R18 when `air_gapped` is set in `pkg/setting/setting_plugin_hub.go`, logging each one, with tests. Disable the grafana.com proxy in `pkg/api/grafana_com_proxy.go` and Angular pattern updates in `pkg/services/pluginsintegration/angulardetectorsprovider/dynamic.go`. Search for other uses of the grafana.com URLs and confirm each is covered or administrator-configured
- [X] T118 [US8] Merge public metadata from the existing `/api/gnet` proxy with Hub entries in `UI/pages/Catalog.tsx`, showing origin, publisher and approval status and offering nomination. Make no public request when air-gapped, exposing that flag to the frontend through the existing settings response. Include tests (depends on T116, T117, T056)

**Checkpoint**: quickstart.md scenario 8 passes.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Release readiness

- [X] T119 [P] Report counts of published entries, approvals, installs and pinned installs from `HUB/hubimpl/usagestats.go`, with tests that no ID, address or manifest content is included (FR-049). If the number of plugins exempted from signature checks is not already reported, add that count for SC-004
- [X] T120 [P] Write a canary test in `pkg/tests/api/plugins/plugin_hub_secrets_test.go` that submits template and source credentials, exercises every endpoint as every role, forces failures, and searches responses, logs, metrics and audit rows (SC-006)
- [X] T121 [P] Write an end-to-end test for every row of quickstart.md scenario 2 in `pkg/tests/api/plugins/plugin_hub_unsafe_test.go`, asserting that no plugin code ran and the managed directory is empty (SC-005)
- [X] T122 [P] Write inactive-Hub tests, using the test licence support from T078, in `pkg/tests/api/plugins/plugin_hub_inactive_test.go`: `404` everywhere, existing plugins unaffected, installed Hub plugins still verified, loaded and removable, and blocks still in force (FR-052)
- [X] T123 [P] Add a scale test with hundreds of simulated stacks and thousands of entries in `HUB/reconcile/scale_test.go`, checking the download limit, time to install, and that catalog queries use indexes
- [X] T124 [P] Add one Playwright flow from submission to install in `e2e-playwright/plugin-catalog-suite/tests/pluginHub.spec.ts`. OSS builds never activate Hub, so skip it when `/api/plugin-hub/entries` returns `404`; it runs on licensed builds, and T078 covers the flow in OSS
- [X] T125 [P] Write the user guide in `docs/sources/administration/plugin-management/plugin-hub.md`, following `docs/AGENTS.md`: submitting, reviewing, installing, pinning, templates and rollout
- [X] T126 [P] Write the enablement guide in `docs/sources/administration/plugin-management/plugin-hub-enable.md`: signing, adoption, key rotation, review responsibilities, revocation, settings, alerts, air-gapped limits, the Grafana downgrade effect and the remaining risks in plan.md (FR-054)
- [X] T127 Run `make swagger-gen` (`public/api-merged.json`), `make i18n-extract` (`public/locales/en-US/grafana.json`) and `make gen-go` (`pkg/server/wire_gen.go`), and include the generated files in the PR they belong to (backend or frontend)
- [X] T128 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and `pnpm prettier:write`, and fix the findings in files changed under `HUB/`, `UI/` and the existing paths listed in plan.md
- [X] T129 Run the automated checks in `specs/001-private-plugin-hub/quickstart.md`, including the PostgreSQL and MySQL suites. Run its manual scenarios if a licensed build is available, and report any scenario that was not run (depends on all earlier tasks)

---

## Dependencies & Execution Order

### Story order

```text
Setup → Foundational → US3 → US1 → US2 → US7 ─┬─► US4 ─────────┐
                                              ├─► US5 ─► US6 ──┼─► Polish
                                              └─► US8 ─────────┘
```

| Story | Needs | Why |
|---|---|---|
| US3 (P1) | Foundational | Keys, sources and verification come first |
| US1 (P1) | US3 | Submission verifies against account keys |
| US2 (P1) | US1 | Only approved entries can be installed |
| US7 (P2) | US2 | Stops installed copies; ships in the same release as US2 |
| US4 (P2) | US2 | Uses the installer |
| US5 (P2) | US2 | Creates a data source after an install |
| US6 (P2) | US2, US5 | US5 is needed only to apply templates; the rest of US6 can start after US2 |
| US8 (P3) | US1, US2 | Adds a second origin to submission and install |

The P1 stories depend on each other in sequence. Each is still testable alone once the stories before it exist.

### Within each story

- Tests first, then store, service, endpoints and UI
- Backend and frontend are separate PRs, backend first
- Several stories edit `HUB/api/entries.go`, `HUB/api/installations.go`, `UI/components/InstallDialog.tsx`, `pkg/api/plugins.go` and `pkg/services/secrets/migrator/migrator.go`. Coordinate when working on stories in parallel

### Outside this repository

- Enterprise/Cloud implements the four interfaces and the shared `CatalogStore` (R1). This can start after T013
- AppSec reviews R4, R5, R8 and R14 before Phase 5 merges
- The owners in research.md, "Items to confirm", confirm the assumed values

---

## Parallel Examples

### Setup and Foundational

```text
T002, T003, T004, T005, T006
T017, T022, T023, T025
```

### User Story 3

```text
Tests:          T027, T028, T029, T030, T031
Implementation: T037, T038, T039, T036
Then:           T034, T035 (after T032); T043 (after T039)
```

### User Story 1

```text
Tests:          T046, T047, T048
Implementation: T049, T050
```

### User Story 2

```text
Tests:          T058, T059, T060, T061
Implementation: T062, T063, T068; later T074 beside T065
```

### User Story 7

```text
Tests:          T079, T080
Implementation: T081, T082
```

### User Story 4

```text
Tests:          T086, T087
Implementation: T088, T090
```

### User Story 5

```text
Tests:          T093, T094, T095
Implementation: T096, T097; then T098, T100, T101, T102
```

### User Story 6

```text
Tests:          T106, T107
Implementation: T108, T109
```

### User Story 8

```text
Tests:          T114, T115
Implementation: T116, T117
```

---

## Implementation Strategy

### MVP

1. Complete Phases 1 and 2.
2. Complete US3, US1, US2 and US7 (Phases 3–6).
3. **Stop and validate** with quickstart.md scenarios 1, 2, 3, 6 and 9.

US1 alone is not a useful MVP here: it cannot verify a submission without US3, and gives users nothing to run without US2. US7 is included so that code cannot be deployed before it can be stopped. The earliest internal demo is the end of US1, which shows a governed catalog without installs.

### Incremental delivery

1. MVP: trust, catalog, install, withdraw
2. Add US4: updates and pinning
3. Add US5: templates
4. Add US6: rollout, accepted at fleet scale only with the Enterprise bindings
5. Add US8: public plugins and air-gapped mode
6. Finish Phase 11 before general availability

Everything stays behind the `pluginHub` toggle until then. Stop for human approval before any `git push`.

---

## Requirement Coverage

| Requirements | Main tasks |
|---|---|
| FR-001–FR-004 | T010, T013, T049, T053 |
| FR-005, FR-006 | T051, T050, T041 |
| FR-007–FR-009 | T054, T057, T025, T105 |
| FR-010 | T053, T081, T085 |
| FR-011–FR-015 | T014, T019, T020, T053 |
| FR-016 | T055, T048 |
| FR-017–FR-019 | T040, T066, T065 |
| FR-020, FR-021, FR-025 | T033 |
| FR-022–FR-024 | T043, T035, T042 |
| FR-026, FR-027 | T037, T034 |
| FR-028 | T039, T041, T073 |
| FR-029–FR-032 | T052, T065, T068, T038, T069 |
| FR-033 | T081, T082 |
| FR-034, FR-035 | T096, T098, T120 |
| FR-036, FR-037 | T104, T103 |
| FR-038–FR-040 | T100, T101, T095 |
| FR-041–FR-043 | T108, T111, T110, T113 |
| FR-044–FR-047 | T088, T089, T090 |
| FR-048 | T015, T012, T063 |
| FR-049 | T119, T017 |
| FR-050, FR-051 | T117, T118, T116 |
| FR-052, FR-053 | T016, T122, T069 |
| FR-054 | T125, T126 |

---

## Decisions Made While Generating Tasks

Nobody was available to confirm these. Each fills a gap in the design documents.

| Decision | Reason |
|---|---|
| Phases follow dependencies among the P1 stories, and US7 moves ahead of the other P2 stories | Matches plan.md's delivery slices |
| All tables are created in Phase 2 | Plan slice 0; shipped migrations cannot be changed |
| No separate prefetch feature; only the approved-archive cache | FR-030 limits prefetching but nothing requires it, and plan.md defines no trigger for it |
| Replacing a template credential does not change data sources that already exist | The documents do not say. FR-040 protects stack settings, and stack admins can enter the new value |
| The UI lives at `/plugin-hub`, outside `/plugins/:pluginId` | The documents give no UI path; this avoids confusion with a plugin ID |
| The Playwright flow is skipped on OSS builds | R16 allows no licence bypass; the Go integration test covers the flow |

---

## Decisions Made While Implementing

Nobody was available to confirm these either.

| Decision | Reason |
|---|---|
| Entries also store `name`, `nested_plugins` and `submitter_name`, and keys store `state_reason` | Needed for search, reserved nested IDs, the review page and the audit trail |
| Times are stored as Unix milliseconds | Same precision on all three databases |
| Errors `notFound`, `alreadyExists`, `installDisabled`, `forbidden` and `internal` were added, and an unreachable source answers `503` | The contract leaves these cases to common rules |
| Source fields `authType` and `allowPrivateNetwork` were added; changing a source's host or type requires its credential again | Otherwise a stored credential could be sent to another host |
| Credentials in a template are refused together with `direct` access | Grafana sends the password of such data sources to browsers (FR-034) |
| An unknown credential name is not repeated in the error | Someone may have swapped name and value (FR-034) |
| Plugin alias IDs count as reserved | They can take the place of a core or public plugin |
| `storage.googleapis.com` is accepted for public plugins only | grafana.com redirects downloads there |
| An expired key is treated like a retired one | Expiry would otherwise stop plugins that already run |
| Unused archives are removed from the cache after 7 days | Limits disk use |
| A person waits at most 2 minutes for a download slot, automatic installs 10 minutes | Fits request timeouts |
| The preferences API does not return who opted in | The audit log holds it |
| Air-gapped mode also turns off cloud migration and installs from the public catalog. Preinstalled plugins with an address outside grafana.com stay | The first two contact public services; the last is the administrator's own server |
| The advisor does not ask grafana.com about Hub plugins | Their IDs are confidential |
| `golang.org/x/term` became a direct dependency | `plugins sign` reads a passphrase; the module was already in the build |
| Responses gained `hubManaged` for plugins and `pluginHub` (`active`, `airGapped`) for frontend settings | The frontend needs both |
| Only `TestIntegrationPluginHub*` runs on every database; the air-gapped test and the query plan test use SQLite | A database server may need name lookups; query plans differ per database |

Known limits: `pkg/router/plugin.go` and `pkg/registry/apis/datasource/register.go` read the plugin sources directly and do not see Hub plugins. Enterprise must add Plugin Hub to its own background service and wire sets.
