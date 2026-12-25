---

description: "Task list for the Private Plugin Hub"
---

# Tasks: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Input**: Design documents from `/specs/001-private-plugin-hub/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan's [test strategy](./plan.md#test-strategy) and the repository's `AGENTS.md` both require them, and SC-005 to SC-007 are proven only by tests. Write each story's tests first and see them fail.

**Organization**: One phase per user story, in priority order. Within a priority, stories follow the plan's dependency order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US8)
- `HUB/` is short for `pkg/services/pluginsintegration/pluginhub/`, and `UI/` for `public/app/features/plugin-hub/`
- `R1` to `R20` are sections of [research.md](./research.md). `data-model.md` followed by `table.field` points to the canonical field rules; follow them there

## Rules for every task

1. **Human gates.** Get explicit human approval before any `git push`. The migration (T005) also needs approval before it merges, and the API routes need confirmation before release ([research, items 1 and 2](./research.md#needs-confirmation)).
2. **Separate PRs.** Frontend and backend changes never share a PR. T005 is a PR of its own.
3. **Existing tests stay unedited.** Existing test files must compile and pass as they are, so add options or new constructors instead of changing the signatures they call.
4. **Import direction.** The root `HUB/` package imports none of its subpackages. `HUB/trust` and `HUB/hubsource` import neither the loader nor the installer.
5. **Wire.** After changing a provider, update both `pkg/server/wire_core.go` and `pkg/server/bootstrap/wire/sets.go` if the set is listed there, then run `make gen-go`. Never edit `wire_gen.go` by hand.
6. **Text.** All UI text uses `@grafana/i18n`; run `make i18n-extract`. Text from a submission is rendered as plain text only.
7. **Secrets.** Never log or return a secret or a full artifact URL. Errors name the host only.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and package skeleton

- [X] T001 [P] Add the `pluginHub` toggle (experimental, default off, owner `grafanaCatalogSquad`) in `pkg/services/featuremgmt/registry.go`, following neighbouring entries and generating both Go and frontend clients, then run `make gen-feature-toggles`
- [X] T002 [P] Add `[plugin_hub]` parsing and startup validation in `pkg/setting/setting_plugin_hub.go`, call it from `pkg/setting/setting.go`, and document every key in `conf/defaults.ini` and `conf/sample.ini`, per [configuration.md](./contracts/configuration.md#settings). Compare `path` with `paths.plugins` after resolving symlinks. `RedactedValue` in `pkg/setting/setting.go` does not currently match `hub_token`, so add a `HUB_TOKEN$` pattern. Test defaults, each startup failure and redaction (ini and environment variable) in `pkg/setting/setting_plugin_hub_test.go`
- [X] T003 [P] Create `HUB/pluginhub.go` with the domain models and enums for the tables in [data-model.md](./data-model.md), and `HUB/errors.go` with one `errutil` error per code in [rest-api.md](./contracts/rest-api.md#error-codes) using message IDs `plugin-hub.<code>`
- [X] T004 [P] Add owners for `/public/app/features/plugin-hub/`, `/pkg/tests/api/pluginhub/`, `/e2e-playwright/plugin-hub-suite/` and `/pkg/setting/setting_plugin_hub.go` in `.github/CODEOWNERS`, using the team that owns `pkg/services/pluginsintegration/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, permissions, audit, safe fetching and the UI shell that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage and access (backend)

- [ ] T005 Create all 11 tables with their unique constraints in `pkg/services/sqlstore/migrations/plugin_hub_mig.go`, using `MEDIUMTEXT` for large JSON, and register it at the end of `AddMigration` in `pkg/services/sqlstore/migrations/migrations.go`. Regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`. Uniqueness per data-model.md (within the account where stated there): `plugin_hub_account.uid`, `plugin_hub_entry.account_uid`, `plugin_hub_entry.plugin_id` with `plugin_hub_entry.version` and `plugin_hub_entry.source`, `plugin_hub_key.key_id`, `plugin_hub_key.fingerprint`, `plugin_hub_source.host`, `plugin_hub_source.port`, `plugin_hub_internal_plugin.plugin_id`, `plugin_hub_installation.stack_uid`, `plugin_hub_installation.plugin_id`, `plugin_hub_replica_state.replica_id`, `plugin_hub_replica_state.plugin_id`, `plugin_hub_fetch_slot.slot`
  - **Open, needs a human**: the migration is implemented, but `migration_ids.txt` is not regenerated. The committed repository rules reserve that command for a person who has approved the migration, so `TestOSSMigrationIDsGolden` fails until it is run
- [X] T006 Implement the store base in `HUB/store/store.go` (every method takes `accountUID`; helper that runs a change, revision increase and audit write in one transaction) and first-use creation of the account and this instance's own stack row in `HUB/store/account.go`. Two replicas starting together must create one account. Fields per data-model.md: `plugin_hub_account.uid`, `plugin_hub_account.slug`, `plugin_hub_account.revision`, `plugin_hub_account.fetch_concurrency`, `plugin_hub_account.address_patterns` (depends on T003, T005)
- [X] T007 Add `HUB/store/isolation_test.go` (`TestIntegrationStoreAccountIsolation`): a table that runs every store method against two accounts and fails if a new store method is missing from the table; include concurrent account creation. Later store tasks add their methods here (depends on T006)
- [X] T008 [P] Define `plugins.catalog:submit`, `plugins.catalog:curate` and `plugins.catalog:admin` with their fixed roles and Grafana Admin grants in `HUB/accesscontrol.go`, and test in `HUB/accesscontrol_test.go` that no role includes another or `plugins:install`
- [X] T009 [P] Implement the availability check (toggle and `licensing.FeatureEnabled("plugins.hub")`, evaluated on every call) in `HUB/availability.go` with tests in `HUB/availability_test.go`. Add no development bypass
- [X] T010 Implement the audit writer in `HUB/audit/audit.go` and `HUB/store/audit.go`: write inside the caller's transaction, write refusals in their own transaction, and forward to the existing logger in `pkg/apiserver/auditing`. Fields per data-model.md: `plugin_hub_audit.actor_type`, `plugin_hub_audit.outcome`, `plugin_hub_audit.reason_code`, `plugin_hub_audit.cause`. Test commit, rollback and refusal in `HUB/audit/audit_test.go` (depends on T006)
- [X] T011 [P] Implement `HUB/secrets.go`: redacting value types (`String`, `GoString`, `MarshalJSON`) and a wrapper over `SecretsKVStore` for the namespaces in [data-model.md](./data-model.md#secrets) with set, get, move, copy and delete. Test redaction through `fmt`, JSON and the logger in `HUB/secrets_test.go`
- [X] T012 [P] Read `contribute/backend/instrumentation.md`, then define the metrics from [configuration.md](./contracts/configuration.md#metrics) in `HUB/metrics.go` on the injected registerer. Test in `HUB/metrics_test.go` that names and labels match the contract and double construction does not panic. Later tasks record values

### Safe fetching and extraction (backend, R7)

- [X] T013 [P] Implement host rules in `HUB/fetch/hosts.go`: HTTPS only, IDNA normalization, exact `host:port` match, and refusal of user info, fragments and signed-URL parameters. Table tests in `HUB/fetch/hosts_test.go`
- [X] T014 [P] Implement the connection-time address check in `HUB/fetch/address.go` through `net.Dialer.Control`, covering every range and metadata address listed in R7 including IPv4-mapped and NAT64 forms. Tests in `HUB/fetch/address_test.go`. Because loopback is always refused, give tests an unexported dialer seam instead of a setting
- [X] T015 Implement the client in `HUB/fetch/client.go`: allowed-host list passed per call, the same checks on every redirect (maximum 5), no proxy, `ca_cert_path`, total and idle timeouts, size limit counted on received bytes, SHA-256 while streaming, credential sent only to its own `host:port`, duration metric. In `HUB/fetch/client_test.go` cover redirect to an unlisted host, a DNS answer that changes, credential on redirect, endless body and stalled body, and check that errors never contain the URL path or query (depends on T013, T014)
- [X] T016 Implement per-account fetch slots in `HUB/store/fetch_slot.go` and `HUB/fetch/slots.go`: atomic conditional claim, expiry after the fetch time limit, and wait with backoff. Fields per data-model.md: `plugin_hub_fetch_slot.slot`, `plugin_hub_fetch_slot.expires_at`, `plugin_hub_account.fetch_concurrency`. Use `testing/synctest` for wait and expiry in `HUB/fetch/slots_test.go`, and a database test for competing claims in `HUB/store/fetch_slot_test.go` (depends on T006)
- [X] T017 [P] Add optional limits and a strict mode to `pkg/plugins/storage/fs.go`: expanded size and file count measured on bytes actually written, and refusal of duplicate names (also case-insensitive), special files and set-ID bits. Default behaviour stays the same. Test with a crafted archive corpus, including false ZIP header sizes, in `pkg/plugins/storage/fs_limits_test.go`

### Service shell (backend)

- [X] T018 Create the route shell in `HUB/api/api.go` with all paths in one file, `HUB/api/middleware.go` and `HUB/api/errors.go`: `404` when unavailable, signed-in and non-anonymous only, permissions through `AuthorizeInOrgMiddleware` with `UseGlobalOrSingleOrg`, human-only check, account from the server, identical `404` for missing and foreign objects, and `page`/`limit` handling. Add `GET /audit`. Test the rules in `HUB/api/middleware_test.go`, including that ignored request fields stay ignored (depends on T009, T008, T010)
- [X] T019 [P] Create the shared test kit in `HUB/pluginhubtest/`: entitled licensing fake, TLS artifact server reachable through the T014 seam, and a builder that signs plugin archives with generated keys (valid, unsigned, altered, extra file, wrong type, wrong address, nested plugin) (depends on T015)
- [X] T020 Create the background service in `HUB/service/service.go` (loops start only when available and stop cleanly), register it in `pkg/registry/backgroundsvcs/background_services.go`, and wire all providers so far in `pkg/services/pluginsintegration/pluginsintegration.go` (depends on T018, T015, T016, T011, T012)
- [X] T021 Create the API integration harness in `pkg/tests/api/pluginhub/harness_test.go`: real database, Hub routes and the entitled fake. Add `pkg/tests/api/pluginhub/unavailable_test.go`, which starts a full OSS server with the toggle on and expects `404` from every route. An OSS server can never be entitled, so later API tests use the harness (depends on T020, T019)
- [X] T022 [P] Serve the page routes `/plugin-hub` and `/plugin-hub/*` to signed-in users in `pkg/api/api.go` (`404` when unavailable), and add a "Plugin Hub" navigation item with ID `plugin-hub`, shown only when available, in `pkg/services/navtree/navtreeimpl/navtree.go` with a test in `pkg/services/navtree/navtreeimpl/navtree_test.go` (depends on T009)

### UI shell (frontend, separate PR)

- [X] T023 [P] Add the three `plugins.catalog:*` actions to `public/app/types/accessControl.ts` and permission helpers to `UI/permissions.ts`
- [X] T024 [P] Create the RTK Query API with all paths in one file, `UI/api/pluginHubApi.ts`, and types in `UI/api/types.ts`. Register it in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts`. Add an error helper that maps `messageId` codes to translated text in `UI/api/errors.ts`
- [X] T025 Create lazy routes in `UI/routes.tsx` and register them in `public/app/routes/routes.tsx` when the toggle is on. Add the navigation title in `public/app/core/utils/navBarItem-translations.ts`, and an empty catalog page with loading, empty, error and unavailable states in `UI/pages/CatalogPage.tsx` with `UI/pages/CatalogPage.test.tsx` (depends on T001, T023, T024)

**Checkpoint**: With the toggle off or without entitlement, nothing changes. With both, an empty catalog page loads. Safe fetching is proven by tests

---

## Phase 3: User Story 3 - Sign internal plugins with an account key (Priority: P1)

**Goal**: Account admins manage signing keys, trusted hosts and the internal list, and the Hub can verify and sign plugins under separate trust.

**Independent Test**: Through the API, create a key, sign a test plugin with it and confirm the strict verifier accepts it for this account and refuses it for another. Sign an unsigned plugin's hashes with the manifest builder and confirm it verifies. Confirm that unsigned, altered and wrong-type plugins are refused with development mode on.

*This story comes first because approval (US1) needs a signer and a verifier. The submit, approve and run parts of its scenarios are completed in T048, T050 and T056.*

### Tests for User Story 3

- [X] T026 [P] [US3] Write key service tests in `HUB/signing/keys_test.go`: every allowed and refused state change, overlapping rotation, one signing key under competing requests, collisions with public and account key IDs, weak keys, and deletion of the private part on revocation
- [X] T027 [P] [US3] Write the strict verifier decision table in `HUB/trust/verifier_test.go`: each rule in R4 for both origins, development mode on and the ID on the unsigned allowlist, asserting that no case ever returns `unsigned`
- [X] T028 [P] [US3] Write API tests in `pkg/tests/api/pluginhub/admin_test.go` for keys, sources, internal plugins and settings: each route against each role (curators refused), a refused attempt audited, and unique marker secrets absent from every response, log and audit row

### Implementation for User Story 3 (backend)

- [X] T029 [P] [US3] In `pkg/plugins/manager/signature/manifest.go` add the optional `additionalAssets` field per [configuration.md](./contracts/configuration.md#manifest-extension) and export the root-URL match. Add a pure V2 manifest builder and clear-signer in `pkg/plugins/manager/signature/builder.go`. In `pkg/plugins/manager/signature/builder_test.go` show that the existing calculator accepts a built manifest and that existing manifests verify as before
- [X] T030 [P] [US3] Harden `pkg/services/pluginsintegration/keyretriever/dynamic/dynamic_retriever.go` (R5): with the toggle on refuse a non-HTTPS key URL, always refuse HTTPS-to-HTTP redirects, and skip the refresh in air-gapped mode. In `pkg/services/pluginsintegration/keyretriever/dynamic/hub_test.go` show that a failed or skipped refresh keeps the last keys and that a refresh leaves account keys untouched
- [X] T031 [P] [US3] Implement `HUB/store/key.go`. Fields per data-model.md: `plugin_hub_key.key_id`, `plugin_hub_key.fingerprint`, `plugin_hub_key.public_key`, `plugin_hub_key.state`, `plugin_hub_key.has_private_key`, `plugin_hub_key.is_signing`, `plugin_hub_key.created_at`
- [X] T032 [P] [US3] Implement `HUB/store/source.go` and `HUB/store/internal_plugin.go`, and sync `plugin_hub.allowed_hosts` into rows at startup. Fields per data-model.md: `plugin_hub_source.kind`, `plugin_hub_source.host`, `plugin_hub_source.port`, `plugin_hub_source.auth_type`, `plugin_hub_source.managed_by`, `plugin_hub_internal_plugin.plugin_id`
- [X] T033 [US3] Implement key generation, registration, signing selection, retirement, revocation and impact in `HUB/signing/keys.go` (R6). Collision checks read public keys through `*dynamic.KeyRetriever`. `impactDigest` covers the affected entries and installations, and revocation fails if it is out of date (depends on T031, T011)
- [X] T034 [US3] Implement manifest signing in `HUB/signing/signer.go`: build from stored file hashes only, use the active signing key, and name the registered stack addresses plus address patterns (`private-glob` when patterns are used, otherwise `private`). Refuse patterns without a literal registrable domain. Test in `HUB/signing/signer_test.go` (depends on T029, T033)
- [X] T035 [US3] Implement the strict verifier in `HUB/trust/verifier.go` following the five steps in R4, with a specific reason code for each refusal. Offer one entry point for submission (no approved entry yet) and one for loading, which also checks data-model.md `plugin_hub_entry.manifest_sha256`, `plugin_hub_entry.status` and `plugin_hub_entry.revoke_stop`. Submission accepts active keys only; loading also accepts retired keys (depends on T029, T031)
- [X] T036 [US3] Decorate `plugins.SignatureCalculator` in `HUB/trust/calculator.go` so that `HubSource` uses the strict verifier and every other source uses the existing calculator unchanged. Always wire it, whatever the entitlement, in `pkg/services/pluginsintegration/pluginsintegration.go`. Identify the source through a small interface in `HUB/trust` to avoid an import cycle (depends on T035)
- [X] T037 [US3] Implement the `/keys`, `/sources`, `/internal-plugins` and `/settings` routes of [rest-api.md](./contracts/rest-api.md#account-administration) in `HUB/api/admin.go`, each with an audit event and a revision increase. Credentials and private keys are write-only, and config-managed hosts are read-only. Validate data-model.md `plugin_hub_account.fetch_concurrency` and `plugin_hub_account.address_patterns` (depends on T033, T034, T032)

### Implementation for User Story 3 (frontend, separate PR)

- [X] T038 [P] [US3] Build key management in `UI/components/KeySettings.tsx`: generate, register, choose the signing key, retire, a revoke dialog listing affected plugins and stacks, and the 12-month reminder. Test in `UI/components/KeySettings.test.tsx`
- [X] T039 [P] [US3] Build trusted hosts, artifact store, internal list, fetch concurrency and address patterns in `UI/components/SourceSettings.tsx` and `UI/components/InternalPluginSettings.tsx`, stating that listing an ID does not let unsigned code run. Tests beside each component
- [X] T040 [US3] Assemble `UI/pages/SettingsPage.tsx` for `plugins.catalog:admin` only, with an audit history tab in `UI/components/AuditList.tsx` and a permission test in `UI/pages/SettingsPage.test.tsx` (depends on T038, T039)

**Checkpoint**: Keys, hosts and the internal list can be managed, and verification and signing are proven by tests

---

## Phase 4: User Story 1 - Submit, review and approve a private plugin (Priority: P1) 🎯 MVP

**Goal**: Authors submit, a different person reviews the exact content and approves or rejects it for the account.

**Independent Test**: Submit a signed plugin as an author and approve it as a user holding only the curator permission. It appears as approved in this account and is invisible to another.

### Tests for User Story 1

- [X] T041 [P] [US1] Write submission worker tests in `HUB/catalog/submission_test.go`: accepted, and refused for an unlisted host, bad signature, altered or extra file, unsigned and not listed, duplicate version in each state, invalid version, and built-in ID (also as nested ID and alias). Every refusal leaves no entry and an empty staging directory. Cover worker crash with `testing/synctest`
- [X] T042 [P] [US1] Write review tests in `HUB/catalog/review_test.go`: self-approval refused even for Grafana admins, stale `reviewDigest`, competing curators, missing signing key, key retired since submission, and reason required for rejection. Check that status, revision and audit row change together
- [X] T043 [P] [US1] Write API tests in `pkg/tests/api/pluginhub/catalog_test.go`: the [visibility table](./contracts/rest-api.md#visibility-of-an-entry) for every role and state, service accounts and API keys refused, cross-account `404`, and supplied `status`, `reviewedBy` and `signatureType` ignored

### Implementation for User Story 1 (backend)

- [X] T044 [P] [US1] Implement `HUB/store/entry.go`: create, search, get, and conditional status changes that report a lost race. Fields per data-model.md: `plugin_hub_entry.source`, `plugin_hub_entry.signature_type`, `plugin_hub_entry.signer`, `plugin_hub_entry.manifest`, `plugin_hub_entry.plugin_id`, `plugin_hub_entry.version`, `plugin_hub_entry.status`, `plugin_hub_entry.key_id`, `plugin_hub_entry.artifacts`, `plugin_hub_entry.files`, `plugin_hub_entry.assets`, `plugin_hub_entry.template`, `plugin_hub_entry.decision_reason`, `plugin_hub_entry.revoke_reason`
- [X] T045 [P] [US1] Implement `HUB/store/submission.go` with claim, lease renewal and expiry. Fields per data-model.md: `plugin_hub_submission.submitted_by_uid`, `plugin_hub_submission.state`, `plugin_hub_submission.error_code`, `plugin_hub_submission.entry_uid`, `plugin_hub_submission.lease_until`
- [X] T046 [US1] Implement archive inspection in `HUB/catalog/inspect.go`: read ID, version, nested IDs and aliases from the extracted content, hash every file, and build the summary (description, dependencies, backend flag, IAM permissions, roles, proxy routes). Apply the ID and version rules in data-model.md `plugin_hub_entry.plugin_id` and `plugin_hub_entry.version`. Put known public IDs behind an interface that reports "unknown" until T113, which adds a curator warning
- [X] T047 [US1] Implement the submission worker in `HUB/catalog/submission.go`, following "Submit" in [plan.md](./plan.md#key-flows): claim a fetch slot, download, extract in strict mode, inspect, verify, fetch and hash additional assets (refuse those without a checksum), compute `plugin_hub_entry.review_digest` per data-model.md, create the entry, and always delete staging. Refuse a request that has a template until T093 (depends on T044, T045, T046, T035)
- [X] T048 [US1] Accept an archive without `MANIFEST.txt` in `HUB/catalog/submission.go` only if its ID is on the internal list, and set data-model.md `plugin_hub_entry.unsigned_on_submission`. An invalid manifest is refused, never treated as unsigned. This completes US3 scenarios 2 and 3 on the submission side (depends on T047)
- [X] T049 [P] [US1] Implement the diff against the most recent previously approved version in `HUB/catalog/diff.go` with `HUB/catalog/diff_test.go`: files, assets, newly requested permissions and changed template setting names (depends on T044)
- [X] T050 [US1] Implement approve and reject in `HUB/catalog/review.go`, following "Approve" in [plan.md](./plan.md#key-flows) and the transition rules in data-model.md for `plugin_hub_entry.status`, `plugin_hub_entry.review_digest`, `plugin_hub_entry.submitted_by_uid` and `plugin_hub_entry.reviewed_by_uid`. For unsigned entries, sign the stored hashes and save the manifest in the same transaction. Rejection deletes template secrets (depends on T044, T034, T010)
- [X] T051 [US1] Implement the submission, entry list, detail, review, approve and reject routes in `HUB/api/catalog.go`, with visibility rules in `HUB/api/visibility.go`. Audit accepted and refused attempts and record metrics (depends on T047, T048, T049, T050)
- [X] T052 [US1] Run the worker and the 24-hour submission cleanup from `HUB/service/service.go`, and wire the providers (depends on T051)

### Implementation for User Story 1 (frontend, separate PR)

- [X] T053 [P] [US1] Build the searchable, filterable catalog in `UI/pages/CatalogPage.tsx` with status, source and signer badges in `UI/components/EntryBadges.tsx`, and the entry page in `UI/pages/EntryPage.tsx` with `UI/pages/EntryPage.test.tsx` (per-role visibility)
- [X] T054 [P] [US1] Build submission with progress and refusal reasons in `UI/pages/SubmitPage.tsx`, with `UI/pages/SubmitPage.test.tsx`
- [X] T055 [US1] Build the review page in `UI/pages/ReviewPage.tsx` with `UI/components/EntryDiff.tsx`: summary, signer, files, assets, permissions with new ones highlighted, the "unsigned on submission" warning, the notice that frontend files are served without login, approve, and reject with a reason. On `review_changed` or `already_decided`, reload and explain. In `UI/pages/ReviewPage.test.tsx` include HTML, Markdown and `javascript:` links in every submitted text field (depends on T053)

**Checkpoint**: The account has an authoritative list of approved plugins with provenance. Nothing can be installed yet

---

## Phase 5: User Story 2 - Install an approved plugin on a stack (Priority: P1) 🎯 MVP

**Goal**: A stack admin installs an approved entry in one action, and the stack runs exactly what was approved.

**Independent Test**: Install one approved entry and confirm it runs. Repeat with a tampered archive, an unregistered host and an unapproved entry; each is refused and nothing is left on the stack.

### Tests for User Story 2

- [X] T056 [P] [US2] Write loader tests with the real pipeline in `HUB/hubsource/loader_test.go`: valid, unsigned, altered, extra file, wrong key type, wrong address and nested plugins, repeated with development mode on and the ID on the unsigned allowlist. Include an approved internal plugin running with a valid private signature. Show that ordinary external plugins load as before
- [X] T057 [P] [US2] Write activation tests in `HUB/installer/activator_test.go`: every refusal in [quickstart scenario 3](./quickstart.md#3-install-and-refusal-us2), and failure injection after each activation step followed by a restart, asserting that one complete version runs and staging is empty
- [X] T058 [P] [US2] Write reconciler tests with `testing/synctest` in `HUB/installer/reconciler_test.go`: overlapping requests, stale generation, replicas with separate empty disks, one replica failing so that all return to the previous version, retry backoff, and heartbeat expiry
- [X] T059 [P] [US2] Write API tests in `pkg/tests/api/pluginhub/install_test.go`: organization admins refused, `wrong_stack`, missing `acknowledgeAccess`, unapproved states, built-in plugin, manual copy with and without `replaceManual`, stale `expectedGeneration`, and `409` from the existing install and uninstall routes for a managed plugin

### Implementation for User Story 2 (backend)

- [X] T060 [P] [US2] Implement desired state in `HUB/store/installation.go` and replica state in `HUB/store/replica_state.go`. Fields per data-model.md: `plugin_hub_installation.desired_entry_uid`, `plugin_hub_installation.previous_entry_uid`, `plugin_hub_installation.error_code`, `plugin_hub_installation.source`, `plugin_hub_installation.generation`, `plugin_hub_installation.state`, `plugin_hub_installation.pinned`, `plugin_hub_installation.retry_after`, `plugin_hub_installation.removed_at`, `plugin_hub_replica_state.replica_id`, `plugin_hub_replica_state.heartbeat_at`
- [X] T061 [P] [US2] Implement the on-disk layout in `HUB/hubsource/layout.go` (R3): staging emptied at startup, immutable version directories, active pointer replaced by atomic rename, and a size-limited archive cache. Test in `HUB/hubsource/layout_test.go`, including plugin IDs and versions that try to escape the root and rename behaviour on Windows
- [X] T062 [US2] Implement `HubSource` in `HUB/hubsource/source.go`, listing only directories named by active pointers. List it before external sources and skip external copies of managed IDs in `pkg/services/pluginsintegration/pluginsources/pluginsources.go`. Loading must need no network and must work when the entitlement has expired (depends on T061, T036)
- [X] T063 [US2] Add an ownership interface to `pkg/plugins/ifaces.go` (is this ID managed by the Hub; is it private) and implement it in `HUB/hubsource/ownership.go` from an in-memory snapshot, because callers include request-time paths. Refresh the snapshot on every installation change and sync (depends on T060)
- [X] T064 [US2] Refuse `Add` and `Remove` for managed IDs while the Hub is available in `pkg/plugins/manager/installer.go`, and allow uninstall when it is not. Map the error to `409` in `pkg/api/plugins.go`. Skip managed IDs with a log message in `pkg/services/pluginsintegration/plugininstaller/service.go`, `pkg/services/promtypemigration/prom_mig.go`, `pkg/services/promtypemigration/amazon_prom_mig.go` and `pkg/services/promtypemigration/azure_prom_mig.go`. Make `PluginSupported` return false for them in `pkg/plugins/pluginscdn/pluginscdn.go`. Add new test files beside each change (depends on T063)
- [X] T065 [US2] Keep private plugin names on the instance (R19): exclude managed plugins in `pkg/services/updatemanager/plugins.go`, return false for private Hub types in `pkg/infra/usagestats/validator/impl.go`, and exclude private IDs in `apps/advisor/pkg/app/checks/plugincheck/check.go`, `apps/advisor/pkg/app/checks/datasourcecheck/check.go` and `apps/advisor/pkg/app/checks/datasourcecheck/missing_plugin_step.go`. In new test files, assert that outgoing requests and statistics do not contain a marker ID (depends on T063)
- [X] T066 [US2] Define the hub client interface in `HUB/fleet/client.go` (feed, confirm, template secrets, source credential, fetch slots, status, matching [stack-sync.md](./contracts/stack-sync.md)) and the in-process version for `standalone` and `hub` in `HUB/fleet/local.go`, with tests in `HUB/fleet/local_test.go` (depends on T050, T016)
- [X] T067 [US2] Implement preparation in `HUB/installer/prepare.go`: download or use the cache, compare the archive digest, extract in strict mode, add the Hub-signed manifest, fetch and check additional assets, then verify strictly in staging. Cached archives are verified again on use (depends on T061, T035, T066)
- [X] T068 [US2] Implement activation in `HUB/installer/activator.go` in the order given in R12, including the approval check immediately before activation, the check that the new plugin really is in the loaded list, and restoring the old version on any failure. Clean up plugin permissions and external services on removal, as `PluginInstaller.Remove` does (depends on T067, T062)
- [X] T069 [US2] Implement the reconciler in `HUB/installer/reconciler.go` (R12) with the states of data-model.md `plugin_hub_installation.state`: compare-and-set, combined replica results, return to the previous version with backoff, and removal of old version directories only when no live replica reports them (depends on T068, T060)
- [X] T070 [US2] Implement install, version change and remove requests in `HUB/installer/service.go`: only approved entries, same source, address covered, `grafanaDependency` satisfied, platform archive available, `dependency_missing` with the list (R14), built-in plugins refused, manual copies replaced only when confirmed, and `blocked` when plugins are managed externally (depends on T069, T064)
- [X] T071 [US2] Implement the `/installations` routes and `POST /entries/:uid/prefetch` from [rest-api.md](./contracts/rest-api.md#this-stack) in `HUB/api/installations.go`. Prefetch only fills the cache and never loads content. Add audit events, metrics and wiring, and run the reconciler from `HUB/service/service.go` (depends on T070)
- [X] T072 [US2] Add a `managedByHub` field to the plugin list item in `pkg/api/dtos/plugins.go` and set it in `pkg/api/plugins.go`, with a test in `pkg/api/plugins_hub_test.go`, then run `make swagger-gen` (depends on T063)

### Implementation for User Story 2 (frontend, separate PR)

- [X] T073 [P] [US2] Build the install dialog in `UI/components/InstallDialog.tsx`: what the plugin can access, that it affects every organization on the instance, and explicit confirmation for replacing a manual copy. Add progress and error states to `UI/pages/EntryPage.tsx`. Test in `UI/components/InstallDialog.test.tsx`
- [X] T074 [P] [US2] Build `UI/pages/InstalledPage.tsx` with state, versions, error reason and remove, with `UI/pages/InstalledPage.test.tsx`
- [X] T075 [P] [US2] In `public/app/features/plugins/admin/` show "Managed by Plugin Hub" with a link instead of install controls (`components/InstallControls/InstallControlsButton.tsx`), and for managed private plugins make no `/api/gnet/plugins/<id>` call (`api.ts`), use no remote logo (`helpers.ts`) and send no ID in interaction events (`tracking.ts` and its callers). Test with a marker ID in `public/app/features/plugins/admin/hub.test.tsx`
- [X] T076 [US2] Add the `plugin-hub` project to `playwright.config.ts` and submit → approve → install as two users in `e2e-playwright/plugin-hub-suite/lifecycle.spec.ts`. An OSS server reports the Hub as unavailable, so mock `/api/plugin-hub` responses; the real lifecycle is covered by T059 (depends on T055, T073, T074)

**Checkpoint**: The full path from submission to a running plugin works on one stack. Keep the toggle off until Phase 6 is complete

---

## Phase 6: User Story 8 - Revoke a bad version (Priority: P2)

**Goal**: A curator withdraws a version, and can stop running copies.

**Independent Test**: Install a version, revoke it with the stop option, and confirm that it stops, stays stopped after a restart even if pinned, and cannot be reinstalled. T099 repeats this on several stacks.

*First of the P2 stories because the spec forbids shipping automatic distribution without it.*

### Tests for User Story 8

- [X] T077 [P] [US8] Write tests in `HUB/catalog/revoke_test.go` and `HUB/installer/revoke_test.go`: reason required, final state, install and update refused at once, revocation during an install, running with a warning without "stop", stopped with "stop" even when pinned, no silent move to another version, and still stopped after a restart and with the Hub unavailable
- [X] T078 [P] [US8] Write API tests in `pkg/tests/api/pluginhub/revoke_test.go` for permissions, audit, and the warning in `GET /installations/:pluginId`

### Implementation for User Story 8

- [X] T079 [US8] Implement revocation in `HUB/catalog/revoke.go`: conditional update, revision increase and audit row in one transaction, then deletion of the entry's template secrets. Fields per data-model.md: `plugin_hub_entry.status`, `plugin_hub_entry.revoke_reason`, `plugin_hub_entry.revoke_stop`
- [X] T080 [US8] Handle loss of trust in `HUB/installer/reconciler.go`: unload plugins whose entry was revoked with "stop" or whose only key was revoked, set `stopped`, and expose a warning for the rest. An external copy with the same ID must not take over (depends on T079)
- [X] T081 [US8] Add `POST /entries/:uid/revoke` in `HUB/api/catalog.go` and revocation warnings in `HUB/api/installations.go` (depends on T079, T080)
- [X] T082 [US8] Frontend (separate PR): build the revoke dialog with reason and "stop running copies" in `UI/components/RevokeDialog.tsx`, and warnings in `UI/pages/EntryPage.tsx` and `UI/pages/InstalledPage.tsx`. Test in `UI/components/RevokeDialog.test.tsx` (depends on T081)

**Checkpoint**: First usable release (plan phases 1 to 4). The toggle may be turned on for selected accounts after approval of the open items

---

## Phase 7: User Story 5 - Automatic updates with pinning (Priority: P2)

**Goal**: Unpinned plugins follow approved versions within their major version. Pinned plugins never move.

**Independent Test**: On one stack, install two plugins at 1.0.0 and pin one. Approve 1.1.0 of both; only the unpinned one updates. Approve 2.0.0 of both; neither updates. T099 covers the spec's two-stack version.

### Tests for User Story 5

- [X] T083 [P] [US5] Write a table test for every update rule in R17 in `HUB/installer/select_test.go`, including pre-release, build metadata, an older version approved late, a different source and a missing platform archive
- [X] T084 [P] [US5] Write tests in `HUB/installer/update_test.go` and `pkg/tests/api/pluginhub/pin_test.go`: pin and update requested together, failed update leaves `degraded` with the old version running and backs off, pin to an unapproved entry refused, permissions, and audit rows that name the system and the approval

### Implementation for User Story 5

- [X] T085 [P] [US5] Implement update selection as a pure function in `HUB/installer/select.go` with `Masterminds/semver/v3`
- [X] T086 [US5] Implement the update loop in `HUB/installer/update.go`: run after an approval and on the sync interval, change desired state with the approval as cause, honour backoff, and record `update_lag_seconds` and `installations`. Fields per data-model.md: `plugin_hub_installation.pinned`, `plugin_hub_installation.failed_entry_uid`, `plugin_hub_installation.retry_after`, `plugin_hub_installation.cause` (depends on T085)
- [X] T087 [US5] Add the pin and unpin routes and the available-update field (with a major-version flag) in `HUB/api/installations.go`, and start the loop in `HUB/service/service.go` (depends on T086)
- [X] T088 [US5] Frontend (separate PR): add pin, unpin, available update and an explicit major-version confirmation in `UI/components/VersionControls.tsx`, used by `UI/pages/InstalledPage.tsx`. Test in `UI/components/VersionControls.test.tsx` (depends on T087)

**Checkpoint**: Plugins stay current on one stack, and pins hold

---

## Phase 8: User Story 4 - Pre-configured data-source installs (Priority: P2)

**Goal**: A data-source plugin arrives connected, and nobody can read its credentials.

**Independent Test**: Attach a template with a marker credential, install, and confirm the data source is created with it. Search every response, log, metric and audit row as each role; the marker never appears.

### Tests for User Story 4

- [X] T089 [P] [US4] Write tests in `HUB/template/template_test.go`: allowed fields only, data-source plugins only, secrets separated, credential-like settings flagged, and secret reuse refused when any other setting differs
- [X] T090 [P] [US4] Write tests in `HUB/template/apply_test.go`: created once, only in the chosen organization, never overwriting an existing UID, and preserving local edits and deliberate deletion through update and reinstall
- [X] T091 [P] [US4] Write `pkg/tests/api/pluginhub/secrets_test.go`: use marker values for template secrets, store credentials and private keys, run the whole lifecycle including failures as every role, and search responses, logs, metrics and audit rows for them

### Implementation for User Story 4

- [X] T092 [US4] Implement validation, secret separation, digest and credential detection in `HUB/template/template.go` (R16). Fields per data-model.md: `plugin_hub_entry.template`, `plugin_hub_entry.template_digest`, `plugin_hub_entry.warnings`
- [X] T093 [US4] Accept templates in `HUB/catalog/submission.go` and `HUB/api/catalog.go`: store secrets under the submission before queueing, move them to the entry on acceptance, copy them for `reuseSecretsFrom` (own account and same plugin only), and delete them on refusal or expiry. Include the template in the review digest, diff and per-role visibility. data-model.md `plugin_hub_submission.request` must never contain secrets (depends on T092)
- [X] T094 [US4] Create the data source through `DataSourceService.AddDataSource` in `HUB/template/apply.go` with a deterministic UID, and call it after activation in `HUB/installer/reconciler.go` so that only one replica creates it. Fields per data-model.md: `plugin_hub_installation.template_org_id`, `plugin_hub_installation.template_ds_uid`, `plugin_hub_installation.template_applied_at` (depends on T093)
- [X] T095 [US4] Require `templateOrgId` and `datasources:create` in that organization in `HUB/api/installations.go`, and audit creation (depends on T094)
- [X] T096 [US4] Frontend (separate PR): build the template form with write-only secrets in `UI/components/TemplateForm.tsx` (used by `UI/pages/SubmitPage.tsx`) and the settings and secret-name view in `UI/components/TemplateSummary.tsx` (used by the review page and install dialog, with organization choice). Tests beside each component (depends on T095)

**Checkpoint**: One install gives a working data source, and SC-006 is covered by an automated test

---

## Phase 9: User Story 6 - Fleet-wide provisioning (Priority: P2)

**Goal**: Stacks join an account's hub, and opted-in stacks receive approved plugins automatically.

**Independent Test**: Opt in two of three stacks and approve a plugin. It arrives on exactly those two, with status visible for each.

### Tests for User Story 6

- [X] T097 [P] [US6] Write contract tests for every route of [stack-sync.md](./contracts/stack-sync.md) in `pkg/tests/api/pluginhub/sync_test.go`: identical `401` for invalid and disabled credentials, users and service accounts refused, account and stack in the body ignored, no secret or reviewer detail in the feed, secrets released only for approved entries, and unknown fields ignored
- [X] T098 [P] [US6] Write tests in `HUB/fleet/member_test.go`: lower revision ignored, revoked keys and entries never trusted again, different account refused, partial failure changes nothing, hub unreachable keeps the last snapshot and blocks activation
- [X] T099 [P] [US6] Write `pkg/tests/api/pluginhub/fleet_test.go` with one hub and three members on separate databases: rollout to opted-in stacks only, one stack offline and later caught up, stop-revocation reaching every reachable member, pins respected, `wrong_stack`, and the account-wide fetch limit held

### Implementation for User Story 6 (backend)

- [X] T100 [P] [US6] Implement `HUB/store/stack.go`. Fields per data-model.md: `plugin_hub_stack.app_url`, `plugin_hub_stack.token_hash`, `plugin_hub_stack.state`, `plugin_hub_stack.auto_provision`, `plugin_hub_stack.auto_provision_since`
- [X] T101 [US6] Implement the stack registry and credentials in `HUB/fleet/registry.go` (credential shown once, compared in constant time) and its `/stacks` routes in `HUB/api/stacks.go`, available in `hub` mode only (depends on T100)
- [X] T102 [US6] Implement the hub side of the sync contract in `HUB/api/sync.go` with its own authentication outside user sessions. Audit each release of secrets, and store reported status only against the authenticated stack (depends on T101, T066)
- [X] T103 [US6] Implement the HTTPS client for members in `HUB/fleet/remote.go` with `hub_ca_cert_path`, no redirects and `Retry-After` support. Tests in `HUB/fleet/remote_test.go` (depends on T066)
- [X] T104 [US6] Implement member sync in `HUB/fleet/member.go` and `HUB/store/snapshot.go`: poll with jitter and `If-None-Match`, apply a snapshot in one transaction under the rules for data-model.md `plugin_hub_account.revision`, then trigger the reconciler. Choose the client by mode, and return `409 managed_by_hub` for catalog and admin changes on members in `HUB/api/middleware.go` (depends on T103, T102)
- [X] T105 [US6] Implement auto-provisioning in `HUB/installer/autoprovision.go`: only entries approved after opt-in, never plugins an admin removed, using the update rules, with retries and the approval as cause. Add `GET` and `PUT /stack/auto-provision` in `HUB/api/installations.go`, with audit events and `datasources:create` in the chosen organization. Fields per data-model.md: `plugin_hub_stack.auto_provision`, `plugin_hub_stack.auto_provision_since`, `plugin_hub_installation.removed_at` (depends on T104, T086, T094, T080)
- [X] T106 [US6] Report status after each reconcile and at least every 5 minutes from `HUB/fleet/status.go`, add `GET /entries/:uid/rollout` in `HUB/api/catalog.go`, and record the sync-time and approval-to-install metrics (depends on T102, T104)

### Implementation for User Story 6 (frontend, separate PR)

- [X] T107 [P] [US6] Build the stack registry with one-time credential display in `UI/components/StackSettings.tsx`, shown in hub mode on the settings page. Test in `UI/components/StackSettings.test.tsx`
- [X] T108 [P] [US6] Build per-stack rollout status in `UI/components/RolloutStatus.tsx`, used by `UI/pages/EntryPage.tsx`. Test in `UI/components/RolloutStatus.test.tsx`
- [X] T109 [P] [US6] Build the opt-in control in `UI/components/AutoProvisionToggle.tsx`, used by `UI/pages/InstalledPage.tsx`, stating that future approvals and their templates are applied automatically. On members, replace catalog actions with a link to the hub. Test in `UI/components/AutoProvisionToggle.test.tsx`

**Checkpoint**: Approve once on the hub and opted-in stacks follow

---

## Phase 10: User Story 7 - One catalog for public and private plugins (Priority: P3)

**Goal**: Public plugins appear beside private ones and go through the same approval.

**Independent Test**: Browse a catalog containing both kinds, each labelled with its source. A private submission with a public plugin's ID is refused.

### Tests for User Story 7

- [X] T110 [P] [US7] Write tests in `HUB/publicsource/publicsource_test.go` and `HUB/catalog/public_test.go` against a fake official source: all platform archives recorded, checksum mismatch, listing unreachable, account-key signature refused for a public entry and the reverse, and a public ID refused for a private submission (also as nested ID and alias)
- [X] T111 [P] [US7] Write API tests in `pkg/tests/api/pluginhub/public_test.go`: private entries still work when the source is unreachable or air-gapped, an unapproved public plugin cannot be installed, and a new upstream release never becomes eligible without approval

### Implementation for User Story 7

- [X] T112 [US7] Implement the official source in `HUB/publicsource/publicsource.go` through `HUB/fetch` (R15): cached listing, version metadata and per-platform archives, using `public_download_hosts` and never private addresses. Never start it in air-gapped mode. Check the live service's redirect hosts before choosing the default ([research, item 7](./research.md#needs-confirmation)); if that is not possible, leave the default empty and say so in the PR
- [X] T113 [US7] Store the last known public IDs and use them for the collision check in `HUB/catalog/inspect.go`, replacing the "unknown" default. A collision that appears later leaves both entries separate by source (depends on T112)
- [X] T114 [US7] Accept `source: public` submissions in `HUB/catalog/submission.go`, recording every platform in data-model.md `plugin_hub_entry.artifacts`, and select the archive for this platform in `HUB/installer/prepare.go` (depends on T112)
- [X] T115 [US7] Add `GET /public` with approval state and a separate availability flag in `HUB/api/public.go` (depends on T114, T113)
- [X] T116 [US7] Frontend (separate PR): merge both lists in `UI/pages/CatalogPage.tsx` with source labels, a notice when the public list is unavailable, and "Submit for approval" for public plugins that are not approved. Test in `UI/pages/CatalogPage.test.tsx` (depends on T115)

**Checkpoint**: All user stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Release readiness

- [X] T117 [P] Write `pkg/tests/api/pluginhub/airgapped_test.go`: run submit, approve, install, update, pin and revoke with a transport that fails the test on any unconfigured host (SC-012)
- [X] T118 [P] Write `pkg/tests/api/pluginhub/disabled_test.go`: turn off the toggle, then the entitlement, after installs. APIs return `404`, verified plugins still load, stopped ones stay stopped, and ordinary uninstall works
- [X] T119 [P] Report only the four totals listed in [configuration.md](./contracts/configuration.md#metrics) from `HUB/usagestats.go`, and nothing in air-gapped mode. Test in `HUB/usagestats_test.go`
- [X] T120 Search the repository for remaining paths that send a plugin ID off the instance (`reportInteraction` callers in `public/app` that pass a plugin ID or data-source type, and `grafana.com` or `/api/gnet` calls in `pkg/` and `public/app`). Fix any that can carry a private Hub ID, extend the marker test in `public/app/features/plugins/admin/hub.test.tsx`, and list the paths checked in the PR
- [X] T121 Write `pkg/tests/api/pluginhub/audit_test.go`, asserting an audit row with actor, outcome and cause for every action in FR-044, including refusals and automatic changes (SC-010)
- [X] T122 [P] Write a scale test in `HUB/fleet/scale_test.go`, skipped in short mode, with 200 simulated stacks, 500 plugins and 5,000 entries. Record feed size, sync time, approval-to-install and time to stop against SC-002 and SC-011
- [X] T123 [P] Read `docs/AGENTS.md`, then write administrator, curator and author documentation in `docs/sources/administration/plugin-management/plugin-hub.md`: roles, key rotation and compromise, fleet setup, air-gapped use, and the consequences recorded in R6, R9 and R12. Add the settings to `docs/sources/setup-grafana/configure-grafana/_index.md`
- [X] T124 [P] Frontend: check keyboard use, focus and labels on all pages in `UI/`, and add selectors with the `add-e2e-selectors` skill in `packages/grafana-e2e-selectors/src/selectors/`
- [X] T125 Run every command under [Automated checks](./quickstart.md#automated-checks) in `specs/001-private-plugin-hub/quickstart.md`, including PostgreSQL and MySQL, plus `make lint-go`, `pnpm lint` and `pnpm typecheck`. Fix failures. Run the manual scenarios only if an entitled Enterprise build is available; otherwise report them as not run
- [X] T126 Prepare the pre-GA security review from the threat table in `specs/001-private-plugin-hub/plan.md`: link each control to its test, list the remaining risks, and hand it to a human reviewer. GA is blocked until that review is complete

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─▶ Foundational ─▶ US3 ─▶ US1 ─▶ US2 ─▶ US8 ─▶ (first usable release)
                                        │      │
                                        ├──────┼─▶ US5 ─┐
                                        ├──────┼─▶ US4 ─┼─▶ US6
                                        │      └────────┘
                                        └─▶ US7
                                                 all ─▶ Polish
```

### User Story Dependencies

| Story | Needs | Why |
|---|---|---|
| US3 (P1) | Foundational | None on other stories |
| US1 (P1) | US3 | Submission verifies, and approval signs |
| US2 (P1) | US1 | Installs approved entries |
| US8 (P2) | US2 | Stops installed versions |
| US5 (P2) | US2 | Changes installations. Must not ship before US8 |
| US4 (P2) | US2 | Applied on install |
| US6 (P2) | US4, US5, US8 | Rollout uses update rules, templates and revocation |
| US7 (P3) | US2 | Adds a second source to an existing flow |

These stories are independently *testable*, but not independently *buildable*: each P1 story needs the one before it.

### Within Each User Story

- Tests first, then store, services, API, wiring and frontend
- Frontend can start against the [REST contract](./contracts/rest-api.md) with mocked responses, but merges after its backend

### Parallel Opportunities

- All four Setup tasks
- In Foundational: access tasks (T008, T009, T011, T012), fetching (T013, T014, T017) and the UI shell (T023, T024)
- The test tasks at the start of each story
- After US2: US7 beside US8, and US4 beside US5 once US8 is done. These stories share `HUB/service/service.go`, `HUB/api/installations.go`, `HUB/installer/reconciler.go` and `HUB/catalog/submission.go`, so expect merges there

---

## Parallel Examples

```text
US3: T026 T027 T028 | T029 T030 T031 T032 | T038 T039
US1: T041 T042 T043 | T044 T045 | T053 T054
US2: T056 T057 T058 T059 | T060 T061 | T073 T074 T075
US8: T077 T078
US5: T083 T084 T085
US4: T089 T090 T091
US6: T097 T098 T099 T100 | T107 T108 T109
US7: T110 T111
```

Tasks between bars can run together; each group starts after the one before it.

---

## Implementation Strategy

### MVP First

The MVP is **US3 + US1 + US2** (Phases 1 to 5). US1 alone gives an approved list but no installs, and the spec defines the minimum viable product as Stories 1 and 2; both need US3's keys and verifier.

1. Complete Setup and Foundational
2. Complete US3, then US1, then US2, validating at each checkpoint
3. **Stop and validate** with quickstart scenarios 1 to 3
4. Complete US8 before turning the toggle on for anyone

### Incremental Delivery

1. Phases 1 to 6: first usable release, one stack
2. US5, then US4: current and pre-configured
3. US6: fleet
4. US7: public plugins
5. Polish, then the human security review before GA

---

## Decisions made while generating tasks

Nobody was available to confirm these.

| Decision | Reason |
|---|---|
| Tests are included | Required by the plan and `AGENTS.md`, although the spec does not ask for TDD |
| US3 comes before US1, and US8 leads the P2 stories | Follows the plan's delivery phases and keeps the spec's priorities |
| Private-ID leak prevention moved from the plan's phase 9 into US2 (T065, T075) | Otherwise the first usable release would send private plugin names to grafana.com |
| Browser tests mock the Hub API, and API tests use a harness with an entitled fake | An OSS server can never be entitled (R11), so a full-server test only sees `404` |
| The frontend client is hand-written in one file | [Research item 1](./research.md#needs-confirmation) mentions a generated client, but the plan's structure shows feature-local endpoints and the routes are still provisional. One file keeps renaming cheap |

**Outside this repository**: the Enterprise build must recognise `plugins.hub` and, if it replaces `pluginsources` or the plugin authorizer, must also list `HubSource`. `pluginsources` is in the set that editions can override (`WireExtensionSet`), so this needs an Enterprise change before release.

## Notes

- Commit after each task or logical group, and stop at any checkpoint to validate
- SC-001, SC-004 and SC-008 need adoption data or usability sessions, so no task here proves them
