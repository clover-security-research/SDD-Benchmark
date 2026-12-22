---

description: "Task list for Private Plugin Catalog & In-App Provisioning (Plugin Hub)"
---

# Tasks: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Input**: Design documents from `/specs/001-private-plugin-hub/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (pluginhub-api.md, rbac.md, audit-events.md, ui.md), quickstart.md

**Tests**: Included. The spec asks for automated verification (SC-006 to SC-009 "verified by automated tests"), research R-16 names the suites, and `AGENTS.md` (which the plan uses in place of the unfilled constitution) requires tests for new functionality. Go tests use `testing/synctest` instead of sleeps. Frontend tests follow the `frontend-testing-strategy` skill.

**Organization**: Tasks are grouped by user story so each story can be built and tested on its own. Backend and frontend tasks in the same story ship as separate PRs (R-17, AGENTS.md).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US7)
- Field constraints are cited as `data-model.md` `Entity.field`. data-model.md is the canonical source. Tasks restate a rule only when they narrow it.

## Decisions made while generating tasks (no one was available to ask)

- **TD-1 Tests are generated.** See "Tests" above.
- **TD-2 Minimum key and source setup is foundational.** US1 can only be tested if the account has a signing key and an allowed source. So the `SigningKey` create route, the `AccountKeySet`, the `HubSettings` kind, and the `[plugin_hub] artifact_store_url` default source are in Phase 2. US6 adds rotate/retire, allowed-source editing with full validation, the settings UI, and auto-provisioning.
- **TD-3 The sign route belongs to US7** (R-8a). US1 to US3 tests sign fixtures with a test key in Go (T020), not through the route.
- **TD-4 The audit emitter and metrics collectors are foundational.** Each story emits its own actions and has its own audit tests. A completeness test across all actions is in the Polish phase.
- **TD-5 Story order follows spec priority** (US1 to US3 are P1, US4 to US6 are P2, US7 is P3), even though the R-17 delivery split puts some US6 parts earlier. TD-2 covers that.
- **TD-6 Generated frontend client.** Code is generated with `pnpm generate:api-client` into `packages/grafana-api-clients/src/clients/rtkq/pluginhub/` and re-exported from `public/app/api/clients/pluginhub/v0alpha1/index.ts`, which is the pattern the other clients (for example `provisioning`) use. The plan names only the second path.

## Decisions made while implementing (no one was available to ask)

- **ID-1 Hub source trust for public plugins.** `pluginsources.PluginHub` verifies Hub-installed public plugins with the Grafana key bundled in the product (`statickey`) through `GrafanaKeySet`, so loading never needs a network call (matches D-12) and `pluginsources.ProvideService` keeps its Wire signature.
- **ID-2 No unsigned bypass for Hub plugins.** The Hub source implements a new `signature.OptionsSource` interface. `Calculate` uses the source's key-set options and reports every failure as `invalid`, never `unsigned`, so the unsigned-plugin authorizer is never consulted (R-3, R-6).
- **ID-3 Install record.** Which trust set applies to each Hub install is stored in `<install_path>/.installs.json`, next to (not inside) the plugin directories, so it is never an unsigned file of a plugin. Disabled installs stay on disk and are never discovered.
- **ID-4 Secrets.** `ConfigTemplate.secure` and `SigningKey.secure` use the App SDK inline secure values stored by unified storage. The owning API group can always decrypt its own inline values, so no extra decrypt allow-list entry was needed (T101). Account-level secure values live in the `default` namespace on a single instance.
- **ID-5 Template status.** `ConfigTemplate.status.decidedGeneration` was added so that an edit after either an approval or a rejection returns the template to `pending`. The template reconciler derives `phase`, `secureFields`, and `lastEditedBy` (from an annotation the mutation hook sets from the request identity).
- **ID-6 Template data sources** are created with `datasources.DataSourceService`, which stores `secureJsonData` encrypted and write-only, instead of calling the data source API over HTTP.
- **ID-7 Updates only move forward.** Auto-update never picks a version lower than the installed one, so a revoked installed version is reported (and disabled when security-critical) rather than silently downgraded. A `Disabled` install stays disabled until someone pins or targets another version.
- **ID-8 Metrics naming.** The entries gauge is `grafana_pluginhub_entries{phase}` (no `_total`), because `contribute/backend/instrumentation.md` reserves `_total` for counters. A `grafana_pluginhub_submissions_total` and `grafana_pluginhub_throttled_requeues_total` counter were added. Collectors are built once with `promauto.With(reg)`.
- **ID-9 Integration tests** need an Enterprise license, so every `TestIntegrationPluginHub*` except the gating test skips in OSS. The gating test boots a real server and passes. In this workspace the test server only starts after moving the `node_modules` folders that `pnpm install` creates inside `public/app/plugins/datasource/{graphite,grafana-testdata-datasource}`, which is unrelated to this feature.
- **ID-10 OpenAPI snapshot and client.** The app is not registered in OSS, so `pkg/tests/apis/openapi_snapshots/pluginhub.grafana.app-v0alpha1.json` was built from the App SDK manifest schemas and the RTK client generated from it. Frontend toggle reads go through `public/app/features/plugins/hub/featureToggle.ts` (with an ESLint suppression), because `pluginHub` is a legacy frontend toggle.
- **ID-11 Disable events** (`install.disable`) carry no `trigger`, because the contract's trigger values describe installs and updates only.
- **ID-12 Fetch failures.** A direct URL whose host resolves to a blocked address is `422 FetchFailed` (detail `SourceNotAllowed`) at submit time. During installs any blocked hop is recorded as `RedirectNotAllowed`.

## Path Conventions

Grafana monorepo (plan.md "Project Structure"): the new app is in `apps/pluginhub/`, its registration in `pkg/registry/apps/pluginhub/`, shared plugin hardening in `pkg/plugins/` and `pkg/services/pluginsintegration/`, the frontend in `public/app/features/plugins/{admin,hub}/`, integration tests in `pkg/tests/apis/pluginhub/`, and e2e tests in `e2e-playwright/plugin-hub/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration, and the app module skeleton

- [X] T001 Add the `pluginHub` feature toggle (Stage experimental, owner `grafanaCatalogSquad`, expression `"false"`, legacy Go and frontend generation, per R-14) to `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [X] T002 [P] Add a `[plugin_hub]` section with `install_path`, `artifact_store_url`, `max_archive_bytes` (256 MiB), `max_archive_uncompressed_bytes` (1 GiB), `max_archive_files` (10000), `rollout_concurrency` (10), `rollout_rps` (5), and `air_gapped` (false) to `conf/defaults.ini` and a commented copy to `conf/sample.ini`
- [X] T003 [P] Parse `[plugin_hub]` into a `PluginHubSettings` struct (default `install_path` = `<paths.plugins>/.pluginhub`; `artifact_store_url` must be `https`) in `pkg/setting/setting_plugin_hub.go`, call it from `pkg/setting/setting.go`, and add tests in `pkg/setting/setting_plugin_hub_test.go`
- [X] T004 Create the `apps/pluginhub/` module (`go.mod`, `Makefile` modelled on `apps/plugins/Makefile`, `kinds/cue.mod`), and run `make update-workspace` to add it to `go.work`
- [X] T005 Create `apps/pluginhub/kinds/manifest.cue` declaring group `pluginhub.grafana.app`, version `v0alpha1`, the six kinds, and the custom routes listed in `contracts/pluginhub-api.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Kinds, tenancy, RBAC, shared plugin hardening (verifier, fetcher, extraction limits), key set, audit, metrics, and app registration that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Kinds and codegen

- [X] T006 [P] Define the `CatalogEntry` kind (cluster scope) in `apps/pluginhub/kinds/catalogentry.cue` with every field in `data-model.md` `CatalogEntry`, including the enums and patterns for `CatalogEntry.spec.pluginId`, `CatalogEntry.spec.version`, `CatalogEntry.spec.origin`, `CatalogEntry.spec.pluginType`, `CatalogEntry.spec.artifact.sha256`, `CatalogEntry.status.phase`, `CatalogEntry.status.signatureLevel`, and the length limit on `CatalogEntry.status.rejection.reason`
- [X] T007 [P] Define the `ConfigTemplate` kind (cluster scope) in `apps/pluginhub/kinds/configtemplate.cue` per `data-model.md` `ConfigTemplate`, including `ConfigTemplate.spec.datasource.access`, `ConfigTemplate.secure` (inline secure values), `ConfigTemplate.status.phase`, and `ConfigTemplate.status.approvedGeneration`
- [X] T008 [P] Define the `SigningKey` kind (cluster scope) in `apps/pluginhub/kinds/signingkey.cue` per `data-model.md` `SigningKey`, including `SigningKey.status.keyId`, `SigningKey.status.algorithm`, `SigningKey.status.state`, and `SigningKey.secure.privateKey`
- [X] T009 [P] Define the `HubSettings` kind (cluster-scoped singleton `default`) in `apps/pluginhub/kinds/hubsettings.cue` per `data-model.md` `HubSettings`, including `HubSettings.spec.allowedSources`, `HubSettings.spec.internalPluginIds`, `HubSettings.spec.airGapped`, and `HubSettings.spec.publicCatalogEnabled`
- [X] T010 [P] Define the `Installation` kind (namespaced) in `apps/pluginhub/kinds/installation.cue` per `data-model.md` `Installation`, including `Installation.metadata.name`, `Installation.spec.trigger`, `Installation.status.state`, and `Installation.status.signatureLevel`
- [X] T011 [P] Define the `StackSettings` kind (namespaced singleton `default`) in `apps/pluginhub/kinds/stacksettings.cue` per `data-model.md` `StackSettings.spec.autoProvision`
- [X] T012 Run `make gen-apps` to generate Go types into `apps/pluginhub/pkg/apis/pluginhub/v0alpha1/` and commit the generated files (depends on T005 to T011)

### Tenancy and app wiring

- [X] T013 Implement the `AccountResolver` interface, its single-instance implementation (account = instance, R-2), and a stub resolver for tests with two accounts in `apps/pluginhub/pkg/account/resolver.go`
- [X] T014 Implement the mutation hook that sets the account label from the request identity and blocks changes to it, plus the read and list filter that returns `NotFound` on mismatch, per the common rule in `data-model.md` (`metadata.labels["pluginhub.grafana.app/account"]`, FR-002), in `apps/pluginhub/pkg/app/tenancy.go`
- [X] T015 Create `apps/pluginhub/pkg/app/app.go` with the app, the admission chain (mutation and validation), the authorizer, and the service identity used by routes and reconcilers. Plain user `create`/`update`/`patch` of `CatalogEntry` and direct `/status` writes on every kind are denied (R-7)
- [X] T016 Define the RBAC actions and fixed roles from `contracts/rbac.md` (curator and author roles are not granted to any basic role by default) in `pkg/registry/apps/pluginhub/accesscontrol.go`, following `pkg/registry/apps/plugins/accesscontrol.go`
- [X] T017 Register the app only when the `pluginHub` toggle is on **and** `licensing.FeatureEnabled("pluginHub")` is true in `pkg/registry/apps/pluginhub/register.go`. Wire it in `pkg/registry/apps/apps.go` and `pkg/registry/apps/wireset.go`, then run `make gen-go`

### Shared plugin hardening (opt-in, zero value keeps current behaviour)

- [X] T018 Add the `TrustedKeySet` interface (key ID → public key and level) and `GrafanaKeySet`, which wraps the existing key retriever and can only return `grafana`/`commercial`/`community`, in `pkg/plugins/manager/signature/keyset.go` (R-3)
- [X] T019 Add the `WithKeySet`, `WithDerivedLevel`, and `WithStrictRootURLs` options to `Calculate` in `pkg/plugins/manager/signature/manifest.go`. With the options set: the level comes from the key set that verified the signature, a manifest `signatureType` that conflicts with it fails, `private-glob` is refused, an empty `rootUrls` fails, and `rootUrls` is only ever compared to `cfg.GrafanaAppURL`. Existing callers keep their behaviour (depends on T018)
- [X] T020 [P] Add test helpers that generate an Ed25519 OpenPGP key and sign a fixture plugin directory into a `MANIFEST.txt` (options: rootUrls, signatureType, unsigned file, modified file, foreign key) in `pkg/plugins/manager/signature/testutil/sign.go`
- [X] T021 Write `pkg/plugins/manager/signature/manifest_hub_test.go`: spoofed key ID (account manifest naming a Grafana key and the reverse), level mismatch, `private-glob` refused, missing `rootUrls`, `rootUrls` mismatch with server config, and an unchanged result for the existing public path (depends on T019, T020)
- [X] T022 [P] Add `ExtractOpts{MaxTotalBytes, MaxFiles, MaxFileBytes}`, enforced on bytes actually copied rather than zip header sizes, to `pkg/plugins/storage/fs.go` (zero = unlimited) with tests for too-large, too-many-files, a lying header, `..`, absolute paths, and symlink escape in `pkg/plugins/storage/fs_limits_test.go` (R-5)
- [X] T023 [P] Let callers inject an `*http.Client` through a constructor option in `pkg/plugins/repo/client.go`, keep the existing default, and add a test in `pkg/plugins/repo/client_test.go`
- [X] T024 Implement the SSRF-safe fetcher in `pkg/services/pluginsintegration/pluginhub/fetch/fetch.go`: exact `(https, host, port)` allowlist with port 443 by default and IDNA normalisation, `CheckRedirect` that re-checks every hop (at most 3), a `Dialer.Control` that blocks loopback, RFC 1918, ULA, link-local, CGNAT, multicast, and unspecified addresses after DNS resolution (except a literal IP that is itself a registered source with `allowInternalAddress`), no proxy from the environment, a streaming size cap, and a streaming SHA-256 (R-4; `data-model.md` `HubSettings.spec.allowedSources`)
- [X] T025 Write fetcher tests with `httptest.NewTLSServer` in `pkg/services/pluginsintegration/pluginhub/fetch/fetch_test.go`: exact match vs suffix/substring/wildcard, http refused, redirect to a disallowed host, redirect to `169.254.169.254`, a DNS-rebinding stub resolver, the size cap, and the hop limit (depends on T024)
- [X] T026 Implement `AccountKeySet` (backed by non-retired `SigningKey` objects of the caller's account; returns only `private` or `internal`, and `internal` only when the plugin ID is in `HubSettings.spec.internalPluginIds`; writes and reads the public-key-only cache `<install_path>/.keyring.json`) in `pkg/services/pluginsintegration/pluginhub/keyset/keyset.go`, with tests in `keyset_test.go` (`data-model.md` `SigningKey.status.state`, `SigningKey.status.publicKey`)
- [X] T027 Implement the server-side `SigningKey` create route: generate an Ed25519 key pair, store the private key only as an inline secure value, return the public key and state with no private material, and return `409` if an active key exists. Code in `apps/pluginhub/pkg/lifecycle/signingkey.go`; `data-model.md` `SigningKey.secure.privateKey`, `SigningKey.status.keyId`, `SigningKey.status.state` (R-9, TD-2)
- [X] T028 Implement the allowed-source resolver, which builds the per-request allowlist from `[plugin_hub] artifact_store_url` and `HubSettings.spec.allowedSources` (and the grafana.com origin only for public entries), in `apps/pluginhub/pkg/verify/sources.go`

### Audit and metrics

- [X] T029 [P] Implement the `audit.Emitter` interface and the OSS sink (the `pkg/apiserver/auditing` logger with category `pluginhub`) using the record schema in `contracts/audit-events.md` and `data-model.md` "Audit Event", in `apps/pluginhub/pkg/audit/emitter.go`. The `reason` field only accepts machine reason codes
- [X] T030 [P] Register the `grafana_pluginhub_*` collectors from R-13 once, with no plugin or account labels, in `apps/pluginhub/pkg/metrics/metrics.go` (check against `contribute/backend/instrumentation.md`)

### Frontend foundation

- [X] T031 [P] Run `pnpm generate:api-client` for `pluginhub.grafana.app/v0alpha1` (output in `packages/grafana-api-clients/src/clients/rtkq/pluginhub/`) and re-export it from `public/app/api/clients/pluginhub/v0alpha1/index.ts` (TD-6)
- [X] T032 [P] Add the `pages.PluginHub` selector namespace in `packages/grafana-e2e-selectors/src/selectors/pages.ts`
- [X] T033 Add Hub routes (`/plugins/hub/submissions`, `/plugins/hub/review`, `/plugins/hub/review/:name`, `/plugins/hub/settings`, `/plugins/hub/stack`) behind `config.featureToggles.pluginHub` and `contextSrv.hasPermission` checks in `public/app/features/plugins/admin/routes.tsx`, with placeholder pages in `public/app/features/plugins/hub/pages/`
- [X] T034 Write the integration test harness (test server with toggle and license on, users author/curator/stackadmin/viewer/admin, TLS artifact server, signing fixtures from T020) in `pkg/tests/apis/pluginhub/helpers_test.go`, and a gating test (toggle off or no license returns `404`, quickstart V-0) in `pkg/tests/apis/pluginhub/gating_test.go`

**Checkpoint**: The API group registers, the account key exists, the verifier, fetcher, and extraction limits are in place, and stories can start

---

## Phase 3: User Story 1 - Submit a privately signed plugin to the account catalog (Priority: P1) 🎯 MVP

**Goal**: An author with the submit permission sends an artifact URL. The server fetches, extracts, and verifies it, then creates a `submitted` entry with a derived signature level and a recorded fingerprint.

**Independent Test**: Quickstart V-3 and V-4. A valid submission returns `201` with `phase=submitted`, `signatureLevel=private`, and `spec.artifact.sha256`. A viewer gets `403`, a duplicate version `409 AlreadyExists`, a traversal archive `422 ArchiveRejected`, a disallowed host `422 SourceNotAllowed` with no request made, and an unknown `signatureLevel` field `400`.

### Tests for User Story 1 ⚠️

> Write these tests first and check that they fail before implementing.

- [X] T035 [P] [US1] Unit tests for the submit pipeline's order and short-circuits (source check before any I/O, fetch, extract, verify, duplicate check), the unknown-field rejection, and each reason code in `apps/pluginhub/pkg/submit/submit_test.go`
- [X] T036 [P] [US1] Unit tests for review payload derivation (`hasBackend` from `backend: true` or executables, `iam.permissions`, external assets, file count) in `apps/pluginhub/pkg/verify/review_test.go`
- [X] T037 [P] [US1] Integration test `TestIntegrationPluginHubSubmit` for US1 AS1 to AS5 in `pkg/tests/apis/pluginhub/submit_test.go`

### Implementation for User Story 1

- [X] T038 [US1] Implement extraction into a temporary `os.Root` with the `[plugin_hub]` limits, the Hub verifier call with `AccountKeySet`, and review data derivation in `apps/pluginhub/pkg/verify/verify.go` and `apps/pluginhub/pkg/verify/review.go` (`data-model.md` `CatalogEntry.spec.manifest`, `CatalogEntry.spec.review`)
- [X] T039 [US1] Implement the manifest asset check (every asset must be on an allowed source and have a checksum, otherwise `AssetNotAllowed`), with no fetch of the assets at submit time (FR-026, D-4), in `apps/pluginhub/pkg/verify/assets.go`
- [X] T040 [US1] Implement the `POST /submissions` route in `apps/pluginhub/pkg/submit/submit.go`. Follow the processing order in `contracts/pluginhub-api.md`. Accept only `artifactUrl` and reject unknown fields. Derive the name per `data-model.md` `CatalogEntry.metadata.name`. Set `CatalogEntry.spec.pluginId`, `CatalogEntry.spec.version` (must equal `plugin.json` `info.version`), `CatalogEntry.spec.origin` (= `private`), `CatalogEntry.spec.pluginType`, `CatalogEntry.spec.artifact.url`, `CatalogEntry.spec.artifact.sha256`, `CatalogEntry.spec.artifact.sizeBytes`, `CatalogEntry.status.signatureLevel` (derived only), `CatalogEntry.status.signingKeyRef`, `CatalogEntry.status.phase` (= `submitted`), `CatalogEntry.status.submittedBy`, and `CatalogEntry.status.submittedAt`, all from data-model.md. Create the entry through the service identity
- [X] T041 [US1] Add the `CatalogEntry` validating admission rule: `spec` must be byte-identical on update, except `spec.templateRef` for the service identity (`data-model.md` `CatalogEntry.spec.templateRef`, FR-013), in `apps/pluginhub/pkg/app/validate_catalogentry.go`, with tests in `validate_catalogentry_test.go`
- [X] T042 [US1] Emit `entry.submit` audit events (success, failure, and denied, with reason codes) and increment the metrics in `apps/pluginhub/pkg/submit/submit.go`
- [X] T043 [P] [US1] Build the Submissions page (artifact URL form only; the user's own entries with status and rejection reason) in `public/app/features/plugins/hub/pages/Submissions.tsx`, with tests in `public/app/features/plugins/hub/__tests__/Submissions.test.tsx`

**Checkpoint**: Submissions work and are verified. Entries can't be installed yet.

---

## Phase 4: User Story 2 - Review and approve a submission (Priority: P1)

**Goal**: A curator who is not the submitter reviews the manifest, files, permissions, backend flag, assets, and diff against the last approved version, then approves, rejects, or revokes.

**Independent Test**: Quickstart V-5. The author can't approve their own entry (`409 SelfApprovalForbidden`). A viewer can't approve (`403`). A curator sees `baseline: null` for the first version and a diff for the second, then approves and an `entry.approve` audit line is written.

### Tests for User Story 2 ⚠️

- [X] T044 [P] [US2] State machine unit tests for every allowed and disallowed transition, self-approval with curate held, rejection reason length, and a race between two curators producing one `409`, in `apps/pluginhub/pkg/lifecycle/entry_test.go`
- [X] T045 [P] [US2] Unit tests for the review diff (added, removed, modified, unchanged files; added and removed permissions; `backendChanged`; first-version baseline) in `apps/pluginhub/pkg/verify/diff_test.go`
- [X] T046 [P] [US2] Integration test `TestIntegrationPluginHubReview` for US2 AS1 to AS6 and RBAC invariants 1, 2, and 5 from `contracts/rbac.md` in `pkg/tests/apis/pluginhub/review_test.go`

### Implementation for User Story 2

- [X] T047 [US2] Implement `GET /catalogentries/{name}/review` (baseline = the most recently approved version of the same plugin ID, using the plugin-id label) with the response shape in `contracts/pluginhub-api.md`, in `apps/pluginhub/pkg/verify/diff.go` and the route handler in `apps/pluginhub/pkg/app/routes_review.go`
- [X] T048 [US2] Implement the `/approve`, `/reject`, and `/revoke` routes in `apps/pluginhub/pkg/lifecycle/entry.go` per the state machine in `data-model.md` (`CatalogEntry.status.phase`). Enforce caller ≠ `CatalogEntry.status.submittedBy`. Set `CatalogEntry.status.approvedBy`/`rejectedBy`/`revokedBy` and `CatalogEntry.status.decidedAt`/`revokedAt`. Require `CatalogEntry.status.rejection.reason` on reject. Set `CatalogEntry.status.revocation` on revoke. Use `resourceVersion` for optimistic concurrency
- [X] T049 [US2] Emit `entry.approve`, `entry.reject`, and `entry.revoke` audit events (including `denied` for self-approval and missing permission), and increment `grafana_pluginhub_transitions_total` in `apps/pluginhub/pkg/lifecycle/entry.go`
- [X] T050 [P] [US2] Build the `FileDiffTable`, `PermissionsDiff`, and `BackendCodeWarning` components in `public/app/features/plugins/hub/components/FileDiffTable.tsx`, `PermissionsDiff.tsx`, and `BackendCodeWarning.tsx`
- [X] T051 [P] [US2] Build the ReviewQueue page (`submitted` entries; pending templates are added in US4) in `public/app/features/plugins/hub/pages/ReviewQueue.tsx`
- [X] T052 [US2] Build the ReviewDetail page per `contracts/ui.md`: Approve disabled with an explanation for the submitter, Reject requires a reason, Revoke has a reason and a security-critical checkbox, and the approval confirmation repeats the backend-code warning (FR-044). Code in `public/app/features/plugins/hub/pages/ReviewDetail.tsx` (depends on T050)
- [X] T053 [US2] Write ReviewDetail and ReviewQueue tests (self-approval disabled state, backend warning in the modal, "First version" baseline) in `public/app/features/plugins/hub/__tests__/ReviewDetail.test.tsx`

**Checkpoint**: US1 and US2 together give a governed catalog (submit, review, approve).

---

## Phase 5: User Story 3 - Install an approved plugin on a stack (Priority: P1)

**Goal**: A stack admin sees private and public plugins in one catalog and installs one in a single action. The installed bytes match the reviewed fingerprint and are verified before loading.

**Independent Test**: Quickstart V-6, V-7, and V-8. An approved private entry and a public plugin both install with signature `valid`. Swapping the artifact after review gives `Failed` / `FingerprintMismatch` with nothing loaded. A redirect to a disallowed host or a metadata IP fails. Install permission on stack A does not allow stack B.

### Tests for User Story 3 ⚠️

- [X] T054 [P] [US3] Installation reconciler unit tests (status not installable, fingerprint mismatch before extraction, checksum failure, load failure keeps the previous version, replace confirmation) in `apps/pluginhub/pkg/reconcile/installation_test.go`
- [X] T055 [P] [US3] Hub plugin source tests (Hub plugins never go through the unsigned authorizer, read-only mode when the toggle is off, the external source skips `install_path`) in `pkg/services/pluginsintegration/pluginsources/pluginhub_test.go`
- [X] T056 [P] [US3] Integration test `TestIntegrationPluginHubInstall` for US3 AS1 to AS6, including RBAC invariant 3 (cross-stack) and the cross-account `404` using the stub `AccountResolver`, in `pkg/tests/apis/pluginhub/install_test.go`
- [X] T057 [P] [US3] Write the start of the security regression suite `TestPluginHubNeverLoadsUntrustedArtifacts`, table-driven over the SC-006 cases (swapped artifact, unsigned, modified, spoofed key ID, foreign key), in `apps/pluginhub/pkg/reconcile/security_regression_test.go`

### Implementation for User Story 3

- [X] T058 [US3] Add the `PluginHub` plugin source (class `external`, Hub verifier with `AccountKeySet` for private and `GrafanaKeySet` for public, never the unsigned authorizer, read-only when the toggle is off) and make the standard external source skip `install_path` in `pkg/services/pluginsintegration/pluginsources/pluginhub.go` and `pkg/services/pluginsintegration/pluginsources/pluginsources.go`. Wire it in `pkg/services/pluginsintegration/pluginsintegration.go` and run `make gen-go` (R-6)
- [X] T059 [US3] Implement the `Installation` admission rules: set the name from `spec.pluginId` and set `spec.trigger` on the server (`data-model.md` `Installation.metadata.name`, `Installation.spec.trigger`); return `422 NotInstallable` when no approved, non-revoked entry matches (FR-041); return `409 ExistsOutsideHub` unless `Installation.spec.replaceExisting` is set (FR-047). Code in `apps/pluginhub/pkg/app/validate_installation.go`
- [X] T060 [US3] Implement the Installation reconciler in `apps/pluginhub/pkg/reconcile/installation.go`: resolve the target version as `data-model.md` "Resolving the target version" describes (first install path only; pins and same-major updates are added in US5), fetch with the safe client, check the digest against `CatalogEntry.spec.artifact.sha256` before extracting, extract with limits, verify, stage and `replace` through `PluginInstaller` (the previous version stays on failure), and write `Installation.status.state`, `Installation.status.installedVersion`, `Installation.status.installedSha256`, `Installation.status.signatureLevel`, and `Installation.status.lastResult` (reason codes only) from `data-model.md`
- [X] T061 [US3] Implement replacing a plugin installed outside the Hub (`PluginInstaller.Remove`, then a Hub install; audited) and uninstall on `DELETE` (keeps any created data source and says so in the response) in `apps/pluginhub/pkg/reconcile/installation.go`
- [X] T062 [US3] Implement the `GET /publiccatalog` read-through that returns `origin=public` items whose artifact URL is always built by the system from `cfg.GrafanaComURL` (`data-model.md` `CatalogEntry.spec.artifact.url`, D-2) and that returns `404` when `HubSettings.spec.publicCatalogEnabled` is false, in `apps/pluginhub/pkg/app/routes_publiccatalog.go`
- [X] T063 [US3] Emit `install.create`, `install.update`, and `install.uninstall` audit events and increment `grafana_pluginhub_installs_total{trigger,outcome}` in `apps/pluginhub/pkg/reconcile/installation.go`
- [X] T064 [P] [US3] Merge approved Hub entries with public plugins, add origin and signature-level badges, and add an origin filter in `public/app/features/plugins/admin/pages/Browse.tsx` (FR-018), with tests in `public/app/features/plugins/admin/pages/Browse.test.tsx`
- [X] T065 [US3] Add the `PluginHubTab` with a one-action Install button, install progress from `Installation.status.state`, and a replace confirmation modal in `public/app/features/plugins/admin/components/PluginHubTab/PluginHubTab.tsx`, and mount it in `public/app/features/plugins/admin/pages/PluginDetails.tsx`, with tests in `PluginHubTab.test.tsx`

**Checkpoint**: MVP is complete (submit → review → approve → install), with fingerprint, checksum, and signature checks.

---

## Phase 6: User Story 4 - Pre-configured data-source install via a shared configuration template (Priority: P2)

**Goal**: A publisher attaches a template to a data-source entry. A curator approves it. A stack admin can choose to apply it at install. Secret values are never shown.

**Independent Test**: Quickstart V-9 and V-10. A viewer sees `secureFields:[{name:"password",configured:true}]` only. The secret string is not found in any response, log, or audit event. Installing with `applyTemplate:true` creates a data source with `secureJsonFields.password=true`. Editing the template sets `phase=pending`.

### Tests for User Story 4 ⚠️

- [X] T066 [P] [US4] Template validation and lifecycle unit tests (secret-looking `jsonData` keys rejected, any change resets the phase to `pending`, last editor can't approve, installs apply it only when the approved generation matches) in `apps/pluginhub/pkg/lifecycle/template_test.go`
- [X] T067 [P] [US4] Redaction test `TestPluginHubNoSecretLeak` that puts a canary secret in a template and checks every Hub route response, error, log line, and audit event for it, in `apps/pluginhub/pkg/app/redaction_test.go` (SC-007)
- [X] T068 [P] [US4] Integration test `TestIntegrationPluginHubTemplate` for US4 AS1 to AS5 in `pkg/tests/apis/pluginhub/template_test.go`

### Implementation for User Story 4

- [X] T069 [US4] Implement `ConfigTemplate` admission in `apps/pluginhub/pkg/app/validate_configtemplate.go`: `data-model.md` `ConfigTemplate.spec.pluginId` must point to a `datasource` entry; enforce `ConfigTemplate.spec.datasource.access` and the secret-key check on `ConfigTemplate.spec.datasource.jsonData`; reset `ConfigTemplate.status.phase` to `pending` on any change to `spec` or `ConfigTemplate.secure`; record the last editor
- [X] T070 [US4] Add `status.secureFields` (`[{name, configured}]`) to `ConfigTemplate` reads (FR-062) in `apps/pluginhub/pkg/app/configtemplate_read.go`
- [X] T071 [US4] Implement the template `/approve` and `/reject` routes (the last editor can't approve; approve sets `ConfigTemplate.status.approvedBy`, `ConfigTemplate.status.approvedAt`, and `ConfigTemplate.status.approvedGeneration`, and sets `CatalogEntry.spec.templateRef` on matching approved entries through the service identity; all from `data-model.md`) in `apps/pluginhub/pkg/lifecycle/template.go`
- [X] T072 [US4] In the Installation reconciler, when `data-model.md` `Installation.spec.applyTemplate` is true and the template's approved generation is current, create the data source through the datasource API (`pkg/registry/apis/datasource`) with secure values copied server-side by the secret service into the stack namespace, and set `Installation.status.datasourceRef`. Code in `apps/pluginhub/pkg/reconcile/template_apply.go` (R-10)
- [X] T073 [US4] Emit `template.create`, `template.update`, `template.approve`, and `template.reject` audit events with no secure contents in `apps/pluginhub/pkg/lifecycle/template.go`
- [X] T074 [P] [US4] Add the template preview (non-secret settings and secret names with a "configured" chip) and the "Apply configuration template" checkbox to `public/app/features/plugins/admin/components/PluginHubTab/TemplatePreview.tsx`, with a redaction test in `TemplatePreview.test.tsx`
- [X] T075 [US4] Add pending templates to the ReviewQueue and a template review panel in `public/app/features/plugins/hub/pages/ReviewQueue.tsx` and `public/app/features/plugins/hub/pages/ReviewDetail.tsx`

**Checkpoint**: Data-source plugins can be installed with a pre-configured data source, and secrets never leave the server.

---

## Phase 7: User Story 5 - Automatic updates with per-stack version pinning (Priority: P2)

**Goal**: Unpinned installs move to the newest approved version within the same major. Pinned installs stay put. Major updates need an explicit action. Revocation is applied to installs.

**Independent Test**: Quickstart V-11 and V-12. With 1.0.0 on stacks A and B and A pinned, approving 1.1.0 and 2.0.0 moves B to 1.1.0 within 10 minutes while A stays on 1.0.0, and both show `majorUpdateAvailable=2.0.0`. A viewer pinning gets `403`. Pinning a revoked version gets `422`. A security-critical revocation sets B to `Disabled`.

### Tests for User Story 5 ⚠️

- [X] T076 [P] [US5] Target-version resolution unit tests (pin > targetVersion > newest same-major approved non-revoked; major update only flagged; revoked versions never chosen) in `apps/pluginhub/pkg/reconcile/resolve_test.go`
- [X] T077 [P] [US5] Revocation reconciler tests (non-critical notifies, security-critical disables and keeps files, invalid pin flagged) in `apps/pluginhub/pkg/reconcile/revocation_test.go`
- [X] T078 [P] [US5] Integration test `TestIntegrationPluginHubUpdates` for US5 AS1 to AS6 in `pkg/tests/apis/pluginhub/updates_test.go`

### Implementation for User Story 5

- [X] T079 [US5] Implement full target-version resolution per `data-model.md` "Resolving the target version", using `Installation.spec.pin`, `Installation.spec.targetVersion`, and `Installation.status.majorUpdateAvailable`, in `apps/pluginhub/pkg/reconcile/resolve.go`, and call it from `apps/pluginhub/pkg/reconcile/installation.go`
- [X] T080 [US5] Add `PATCH` validation for `data-model.md` `Installation.spec.pin` (`422 PinNotAllowed` for a revoked or non-approved version) and `Installation.spec.targetVersion` (required for a major upgrade) in `apps/pluginhub/pkg/app/validate_installation.go`
- [X] T081 [US5] Implement the entry reconciler (on approval, wake installations of the same plugin ID; on revocation, set `data-model.md` `Installation.status.revoked` and `Installation.status.pinInvalid`, and when `CatalogEntry.status.revocation` is security-critical set `Installation.status.state` to `Disabled` and unload the plugin while keeping its files) in `apps/pluginhub/pkg/reconcile/entry.go`
- [X] T082 [US5] Add the 5-minute periodic resync and record `grafana_pluginhub_update_lag_seconds` and `grafana_pluginhub_pinned_installations` in `apps/pluginhub/pkg/reconcile/resync.go`
- [X] T083 [US5] Emit `install.pin`, `install.unpin`, `install.update` (with `trigger: auto_update`, success and failure), and `install.disable` audit events in `apps/pluginhub/pkg/reconcile/installation.go` and `apps/pluginhub/pkg/reconcile/entry.go`
- [X] T084 [P] [US5] Add pin and unpin controls and banners for a major update, a revoked version (security-critical state), and an invalid pin to `public/app/features/plugins/admin/components/PluginHubTab/PinControls.tsx` and `PluginHubTab/Banners.tsx`, with tests in `PinControls.test.tsx`

**Checkpoint**: Fleets stay current within the same major version, and pins and revocations are honoured.

---

## Phase 8: User Story 6 - Account admin manages signing key, trusted keyring, sources, and auto-provisioning (Priority: P2)

**Goal**: Account admins rotate and retire keys and manage allowed sources, internal IDs, and air-gapped mode. Stack admins opt into auto-provisioning, which rolls out under per-account throttling.

**Independent Test**: Quickstart V-1, V-14, and V-15. The admin adds a source and rotates the key. A curator or author gets `403` on every settings and key write. After the old key is retired, its entries show `needsResigning=true` and stop loading. Opted-in stacks get newly approved entries and others don't. When air-gapped, `/publiccatalog` returns `404` and nothing connects to grafana.com.

### Tests for User Story 6 ⚠️

- [X] T085 [P] [US6] Key lifecycle unit tests (rotate makes a new active key, rotated keys still verify, the active key can't be retired, retire sets `needsResigning`, exactly one active key) in `apps/pluginhub/pkg/lifecycle/signingkey_test.go`
- [X] T086 [P] [US6] Throttle unit tests using `testing/synctest` (concurrency and rps limits, exponential backoff from 1 s to 60 s, `Throttled` state rather than `Failed`) in `apps/pluginhub/pkg/reconcile/throttle_test.go`
- [X] T087 [P] [US6] Air-gapped egress test `TestPluginHubAirGappedNoEgress` (a dialer that records every connection; only registered sources are allowed) in `apps/pluginhub/pkg/app/airgapped_test.go`
- [X] T088 [P] [US6] Integration test `TestIntegrationPluginHubAccountAdmin` for US6 AS1 to AS5 and RBAC invariant 4 in `pkg/tests/apis/pluginhub/accountadmin_test.go`

### Implementation for User Story 6

- [X] T089 [US6] Implement the `/rotate` and `/retire` routes, using the transitions in `data-model.md` `SigningKey.status.state`, and on retire set `CatalogEntry.status.needsResigning` on the entries it signed, in `apps/pluginhub/pkg/lifecycle/signingkey.go`. Update the `AccountKeySet` cache in `pkg/services/pluginsintegration/pluginhub/keyset/keyset.go` so retired keys stop verifying
- [X] T090 [US6] Implement `HubSettings` validation (https only, no wildcard host, port 1 to 65535, blocked IP ranges need `allowInternalAddress`; `airGapped` forces `publicCatalogEnabled=false`) per `data-model.md` `HubSettings.spec.allowedSources`, `HubSettings.spec.airGapped`, and `HubSettings.spec.publicCatalogEnabled`, in `apps/pluginhub/pkg/app/validate_hubsettings.go`
- [X] T091 [US6] Apply air-gapped mode (from `HubSettings.spec.airGapped` or `[plugin_hub] air_gapped`): disable Hub grafana.com key sync and use the bundled public key, turn off public listing, and make the usage-stats collector report nothing. Code in `apps/pluginhub/pkg/app/airgapped.go` and `apps/pluginhub/pkg/metrics/usagestats.go` (D-12, FR-081)
- [X] T092 [US6] Implement the per-account token bucket and concurrency semaphore from `[plugin_hub] rollout_concurrency` and `rollout_rps`, with backoff requeue and the `Throttled` status, in `apps/pluginhub/pkg/reconcile/throttle.go`, and use it from the installation reconciler
- [X] T093 [US6] Extend the entry reconciler so that on approval it creates `Installation` objects with `trigger: auto_provision` only in stacks whose `data-model.md` `StackSettings.spec.autoProvision` is true, in `apps/pluginhub/pkg/reconcile/entry.go`
- [X] T094 [US6] Emit `signingkey.create`, `signingkey.rotate`, `signingkey.retire`, `settings.allowedsources.update`, `settings.airgapped.update`, and `stacksettings.autoprovision.update` audit events in `apps/pluginhub/pkg/lifecycle/signingkey.go` and `apps/pluginhub/pkg/app/settings_audit.go`
- [X] T095 [P] [US6] Build the `SigningKeys` component (create, rotate, retire, copy public key; never shows private material) and the `AllowedSources` editor (scheme fixed to https, host, port) in `public/app/features/plugins/hub/components/SigningKeys.tsx` and `public/app/features/plugins/hub/components/AllowedSources.tsx`
- [X] T096 [US6] Build the HubSettings page (allowed sources, air-gapped toggle, signing keys) in `public/app/features/plugins/hub/pages/HubSettings.tsx`, with tests in `public/app/features/plugins/hub/__tests__/HubSettings.test.tsx` (depends on T095)
- [X] T097 [P] [US6] Build the StackSettings page (auto-provision opt-in; Hub installs with state, pin, and last result) in `public/app/features/plugins/hub/pages/StackSettings.tsx`, with tests in `public/app/features/plugins/hub/__tests__/StackSettings.test.tsx`

**Checkpoint**: Admin controls, key lifecycle, air-gapped mode, and fleet auto-provisioning work.

---

## Phase 9: User Story 7 - First-party internal plugins without the global unsigned switch (Priority: P3)

**Goal**: An account admin lists a legacy plugin ID as internal and signs the build once with the account key through the Hub. It loads with level `internal` and never needs the global unsigned switch.

**Independent Test**: Quickstart V-2 and V-13. For a listed ID, an unsigned build is refused, a build signed by a foreign key is refused, and a build signed by the account key loads as `internal`. Adding `grafana-clock-panel` returns `422 InternalIdCollision`.

### Tests for User Story 7 ⚠️

- [X] T098 [P] [US7] Sign route unit tests (requires `signingkeys:sign`, needs an active key, rootUrls required, archive size limit, no catalog entry created, `KeyNotActive`) in `apps/pluginhub/pkg/lifecycle/sign_test.go`
- [X] T099 [P] [US7] Add the internal-list cases (unsigned, modified, foreign key, account key gives `internal`) to `TestPluginHubNeverLoadsUntrustedArtifacts` in `apps/pluginhub/pkg/reconcile/security_regression_test.go`
- [X] T100 [P] [US7] Integration test `TestIntegrationPluginHubInternal` for US7 AS1 to AS3 in `pkg/tests/apis/pluginhub/internal_test.go`

### Implementation for User Story 7

- [X] T101 [US7] Implement `POST /signingkeys/{name}/sign` (multipart `archive` + `rootUrls[]`; decrypt `data-model.md` `SigningKey.secure.privateKey` only inside the route under the service identity; return `MANIFEST.txt`; never create an entry) in `apps/pluginhub/pkg/lifecycle/sign.go`, and add `pluginhub.grafana.app` to the secret decrypt allow-list
- [X] T102 [US7] Validate `data-model.md` `HubSettings.spec.internalPluginIds` against the bundled public plugin ID list and, when not air-gapped, the grafana.com catalog (`422 InternalIdCollision`), and allow legacy IDs in `CatalogEntry.spec.pluginId` only when they are on this list, in `apps/pluginhub/pkg/app/validate_hubsettings.go` and `apps/pluginhub/pkg/submit/submit.go`
- [X] T103 [US7] Emit `signingkey.sign` and `settings.internalids.update` audit events in `apps/pluginhub/pkg/lifecycle/sign.go` and `apps/pluginhub/pkg/app/settings_audit.go`
- [X] T104 [US7] Add the internal plugin IDs editor and a "Sign a build" dialog (file upload and rootUrls; downloads `MANIFEST.txt`) to `public/app/features/plugins/hub/pages/HubSettings.tsx` and `public/app/features/plugins/hub/components/SignBuildModal.tsx`, with tests in `public/app/features/plugins/hub/__tests__/SignBuildModal.test.tsx`

**Checkpoint**: All seven user stories work on their own.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Completeness checks, end-to-end validation, docs, and i18n

- [X] T105 [P] Audit completeness test that runs every action in `contracts/audit-events.md`, checks that all required fields are present (SC-008), and checks that `denied` events for cross-account requests don't name the other account's object, in `apps/pluginhub/pkg/audit/completeness_test.go`
- [X] T106 [P] RBAC invariant test over the fixed roles (no role with `entries:curate` holds any `settings:*` or `signingkeys:*` action) in `pkg/registry/apps/pluginhub/accesscontrol_test.go`
- [X] T107 [P] Integration test for the toggle-off edge case (Hub installs still load and are verified after a restart with the toggle off; APIs return `404`), quickstart V-16, in `pkg/tests/apis/pluginhub/toggleoff_test.go`
- [X] T108 [P] Playwright e2e test for submit → approve → install in `e2e-playwright/plugin-hub/submit-approve-install.spec.ts`
- [X] T109 [P] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`
- [X] T110 [P] Write administrator docs (enabling, roles, signing, allowed sources, air-gapped mode, templates, pinning) in `docs/sources/administration/plugin-management/plugin-hub/_index.md`, following `docs/AGENTS.md`
- [X] T111 Check that comments added across the changes explain *why* and contain no links (AGENTS.md), and run `make lint-go`, `pnpm lint`, and `pnpm typecheck`
- [X] T112 Run every automated suite and manual scenario (V-0 to V-17) in `specs/001-private-plugin-hub/quickstart.md` and record the results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every story
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (entries only exist through `/submissions`)
- **US3 (Phase 5)**: Depends on US2 (only `approved` entries install). Public-catalog install (T062, T064) only needs Foundational
- **US4 (Phase 6)**: Depends on US3 (the template is applied by the installation reconciler)
- **US5 (Phase 7)**: Depends on US3
- **US6 (Phase 8)**: Key rotation and settings work (T089 to T091, T095, T096) only needs Foundational. Auto-provisioning and throttling (T092, T093, T097) need US3
- **US7 (Phase 9)**: Needs Foundational and the HubSettings validation from T090. Its load tests need US3
- **Polish (Phase 10)**: Depends on the stories that are in scope

### User Story Dependencies

```text
Setup → Foundational ─┬─ US1 → US2 → US3 ─┬─ US4
                      │                   ├─ US5
                      │                   └─ US6 (auto-provision part)
                      ├─ US6 (keys, settings, air-gapped)
                      └─ US7 (sign route; load tests after US3)
```

US1 to US3 form a chain because the lifecycle is a chain (submit → approve → install). Each one can still be checked on its own at its checkpoint.

### Within Each User Story

- Tests are written first and must fail before implementation
- Admission and validation before routes, routes before reconcilers, backend before UI
- Backend and frontend tasks go in separate PRs (R-17)

### Parallel Opportunities

- Setup: T002 and T003 alongside T001
- Foundational: the kinds T006 to T011; then T018, T022, T023, T024, T029 to T032 (different packages)
- Inside each story, every task marked [P] (tests and frontend components)
- After US3: US4, US5, and the second half of US6 can run in parallel on different packages. They all touch `apps/pluginhub/pkg/reconcile/installation.go`, so merges into that file need coordination

---

## Parallel Example: User Story 3

```bash
# Tests first, all at once:
Task: "Installation reconciler unit tests in apps/pluginhub/pkg/reconcile/installation_test.go"
Task: "Hub plugin source tests in pkg/services/pluginsintegration/pluginsources/pluginhub_test.go"
Task: "TestIntegrationPluginHubInstall in pkg/tests/apis/pluginhub/install_test.go"
Task: "TestPluginHubNeverLoadsUntrustedArtifacts in apps/pluginhub/pkg/reconcile/security_regression_test.go"

# The frontend Browse merge alongside the backend reconciler:
Task: "Merge Hub entries and badges in public/app/features/plugins/admin/pages/Browse.tsx"
```

## Parallel Example: Foundational

```bash
Task: "CatalogEntry kind in apps/pluginhub/kinds/catalogentry.cue"
Task: "ConfigTemplate kind in apps/pluginhub/kinds/configtemplate.cue"
Task: "SigningKey kind in apps/pluginhub/kinds/signingkey.cue"
Task: "Extraction limits in pkg/plugins/storage/fs.go"
Task: "SSRF-safe fetcher in pkg/services/pluginsintegration/pluginhub/fetch/fetch.go"
Task: "Audit emitter in apps/pluginhub/pkg/audit/emitter.go"
```

---

## Implementation Strategy

### MVP First (US1 + US2 + US3)

The spec marks US1 to US3 as P1 and calls them the MVP together. US1 on its own (submissions with no review or install) can be demoed but is not useful to customers.

1. Complete Phase 1 and Phase 2
2. Complete US1 and check its checkpoint (quickstart V-3, V-4)
3. Complete US2 and check its checkpoint (V-5)
4. Complete US3 and check its checkpoint (V-6 to V-8, and the SC-006 suite)
5. **STOP and VALIDATE**. Demo submit → approve → install

### Incremental Delivery

1. MVP (US1 to US3)
2. Add US6 (keys, settings, air-gapped, auto-provision)
3. Add US5 (auto-update, pins, revocation handling)
4. Add US4 (templates)
5. Add US7 (internal plugins and the sign route)

Each increment ships behind `pluginHub` as separate backend and frontend PRs (R-17).

---

## Notes

- [P] tasks touch different files and don't depend on unfinished tasks
- The [Story] label maps a task to its user story
- Never push without human approval (AGENTS.md "Human Review Gates")
- Codegen runs after changes: `make gen-feature-toggles` (T001), `make gen-apps` (T012), `make gen-go` (T017, T058), `make update-workspace` (T004), `make i18n-extract` (T109)
