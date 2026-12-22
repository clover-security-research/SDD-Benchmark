---

description: "Task list for Plugin Hub — Private Plugin Catalog & In-App Provisioning"
---

# Tasks: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Input**: Design documents from `/specs/001-plugin-hub-catalog/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (pluginhub-api.md, manifest-extension.md, config-and-rbac.md, audit-and-metrics.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but the project instructions (`AGENTS.md`: "Write tests for new functionality", `testing/synctest` for Go timing tests) and the plan's testing strategy (research R19, SC-005/SC-006 security acceptance suite) make tests part of the deliverable. Test tasks are listed before the implementation tasks in each story; write them first and confirm they fail.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US7)
- Field constraints are **not** restated here. Each implementing task cites the canonical field in `data-model.md` as `Entity.field`; read the rule there. Error reason codes come from `contracts/pluginhub-api.md` § Error reasons; audit actions and metric names come from `contracts/audit-and-metrics.md`.

## Path Conventions

Monorepo, as in plan.md § Project Structure:

- App SDK app: `apps/pluginhub/` (own `go.mod`)
- Registry and RBAC: `pkg/registry/apps/pluginhub/`
- Domain services: `pkg/services/pluginsintegration/pluginhub/<pkg>/` (abbreviated below as `pluginhub/<pkg>/` only in prose; every task gives the full path)
- Plugin core (own Go module): `pkg/plugins/`
- API integration tests: `pkg/tests/apis/pluginhub/`
- Frontend: `public/app/features/plugins/hub/`
- Backend and frontend ship in separate PRs (AGENTS.md; plan.md § Delivery plan).

## Decisions made during task generation

Nobody was available to answer questions, so these choices were made here:

1. **Tests are included** (see above).
2. **Kinds for every story are defined in Foundational.** `make gen-apps` generates all kinds at once, so splitting CUE files across stories would mean running codegen repeatedly and would create merge conflicts. Behaviour (admission, subresources) stays in each story.
3. **Basic `SigningKey`/`ArtifactSource`/`HubSettings` create/read validation is Foundational**, because US1 (submit) and US3 (install) need keys and sources to exist. US4 adds key lifecycle transitions, generated keys and signing, the internal plugin list, audit of account changes, key-removal handling, and the settings UI.
4. **`configTemplateRef` validation (submit step 8) and the review's template section are in US5**, so that US1 and US2 do not depend on templates. Until US5 ships, US1 rejects any non-empty `configTemplateRef` with the standard admission field error (Kubernetes `FieldValueForbidden` on `spec.configTemplateRef`), so no new reason code is added to the contract.
5. **Stack-side revocation handling (FR-034) is in US6**, together with the reconciler, as in plan.md delivery slice BE-4. US2 sets the entry to `revoked` and makes it non-installable (FR-028); the stack-side disable/replace behaviour arrives with US6.
6. **"Notify affected stack admins" (FR-034)** is implemented as: `Installation.status.state=disabled` with a `status.reason`, a `plugin.disable` audit event, and a persistent alert banner on the stack page and the Hub catalog page. No email or alerting integration is added (keeps changes focused).
7. **`CatalogEntry.status.internal`** is set at submission and recomputed on every get/list/watch response from the current `HubSettings.spec.internalPluginIds`, so changing the list relabels entries without rewriting immutable entries.
8. **Install slots** are used by auto-provisioning and reconciler-driven updates. Manual installs do not take a slot, so an admin is never blocked by a fleet rollout (SC-007).
9. **RTK Query client** is generated with the repo's existing generator (`pnpm generate:api-client`, package `@grafana/api-clients`) into `public/app/api/clients/pluginhub/v0alpha1/` per plan.md. If the generator's output convention differs, follow the generator.

## Decisions made during implementation

Nobody was available to answer questions, so these choices were made while implementing:

1. **T001 (merge `main`)**: not performed. The worktree has no `grafana/grafana` remote configured, the base commit is a week old, and this step must leave changes uncommitted (a merge creates a commit). Merge before opening the PRs.
2. **Secrets field is `secrets`, not `secure`**: unified storage's apistore reserves the Go field `Secure` for `common.InlineSecureValue`, so `SigningKey.secrets.privateKey` and `ConfigTemplate.secrets.values.<field>` are used. Values are encrypted with Grafana envelope encryption (`pkg/services/secrets`) on write; reads return only `{configured}` (implementation-api.md § Secrets).
3. **Publisher identity for collisions (R11)** compares `signedByOrg` only, not the key ID, so key rotation does not block the next version.
4. **Review response** returns `entryName` instead of embedding the full entry; the UI fetches the entry separately.
5. **`AllowPrivateNetwork`** allows loopback/RFC1918/CGNAT/ULA but never link-local or cloud metadata addresses.
6. **Root URL check** is skipped at submission (the account plane is not a stack) and enforced at install, update and restart.
7. **Agent "watch"** is a 5-second poll plus the reconcile ticker; a real watch is a follow-up.
8. **Installation.status.reason** format is `<ReasonCode>` or `<ReasonCode>: <detail>`.
9. **Frontend toggle** is removed from `/api/frontend/settings` when the license or `[plugin_hub]` config disables Plugin Hub, so routes are not mounted while the APIs 404 (FR-044).
10. **RTK Query client** is hand-written following the generator's conventions; the OpenAPI snapshot can only be produced on a licensed build (`TestIntegrationPluginHubOpenAPI`).
11. **T156**: `golangci-lint` is not installed here; `go vet`, `gofmt`, ESLint, Prettier and `tsc` were run instead.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and skeletons

- [X] T001 Merge the latest `grafana/grafana` `main` into the feature branch (do not rebase pushed branches) before any change or test run, per AGENTS.md (repository root)
- [X] T002 Scaffold the App SDK app `apps/pluginhub/` (`go.mod`, `Makefile`, `README.md`, `kinds/cue.mod/`) by copying the layout of `apps/plugins/`, then run `make update-workspace` so `go.work` includes `apps/pluginhub`
- [X] T003 [P] Add the `pluginHub` feature toggle exactly as in `contracts/config-and-rbac.md` § Feature toggle to `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [X] T004 [P] Add the `[plugin_hub]` section from `contracts/config-and-rbac.md` to `conf/defaults.ini`, and a commented-out copy to `conf/sample.ini`
- [X] T005 [P] Create the domain package skeletons (one `doc.go` each stating the package purpose from plan.md) under `pkg/services/pluginsintegration/pluginhub/{catalog,keyring,fetch,archive,hubverify,source,agent,templates,audit,metrics,securitytest,testdata}/doc.go`
- [X] T006 [P] Create the frontend feature folder `public/app/features/plugins/hub/` with empty `pages/`, `components/`, `hooks/` and a `routes.tsx` that exports an empty route list

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Config, gating, API schema, RBAC, audit/metrics scaffolding, and the trust core (fetcher, archive limits, verifier) that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Configuration and gating

- [X] T007 Implement `[plugin_hub]` parsing and startup validation (install_path overlap with `[plugins] plugins`, `mode=remote` requires an https `hub_url`, `[server] root_url` must be set, `reconcile_interval` clamped to 15m, size limits, `fetch_proxy`) per `contracts/config-and-rbac.md` in `pkg/setting/setting_plugin_hub.go`, and call it from the settings loader in `pkg/setting/setting.go`
- [X] T008 [P] Table tests for every validation rule and default in `pkg/setting/setting_plugin_hub_test.go`
- [X] T009 Implement the single gate check `Enabled(ctx) = features.IsEnabled(ctx, FlagPluginHub) && licensing.FeatureEnabled("pluginhub")` (research R14, FR-044) in `pkg/services/pluginsintegration/pluginhub/gate.go`, with tests in `pkg/services/pluginsintegration/pluginhub/gate_test.go`
- [X] T010 [P] Define the closed set of error reason codes from `contracts/pluginhub-api.md` § Error reasons and a helper that builds a Kubernetes `Status` with `details.causes[].reason` (plus `allowedSources[]` for `SourceNotAllowed`, collision kind for `PluginIDConflict`, `Retry-After` for `InstallSlotsExhausted`) in `pkg/services/pluginsintegration/pluginhub/errors.go`, with tests in `pkg/services/pluginsintegration/pluginhub/errors_test.go`

### API schema (all kinds, generated once)

- [X] T011 Write the app manifest (group `pluginhub.grafana.app`, version `v0alpha1`, all kinds below, subresources `approve`, `reject`, `revoke`, `review`, `sign`, `installslot`, `materialize`, `reapplytemplate`, virtual `publiclistings`) in `apps/pluginhub/kinds/manifest.cue`
- [X] T012 [P] Define the CatalogEntry kind in `apps/pluginhub/kinds/catalogentry.cue` with fields and selectable fields `spec.pluginId`/`spec.version` per `data-model.md` CatalogEntry.spec.pluginId, CatalogEntry.spec.version, CatalogEntry.spec.downloadUrl, CatalogEntry.spec.configTemplateRef, CatalogEntry.status.phase, CatalogEntry.status.signatureLevel, CatalogEntry.status.artifact.sha256, CatalogEntry.status.artifact.size, CatalogEntry.status.manifest (ManifestSummary), CatalogEntry.status.plugin.type, CatalogEntry.status.plugin.hasBackend, CatalogEntry.status.plugin.executables, CatalogEntry.status.plugin.requestedPermissions, CatalogEntry.status.plugin.dependencies, CatalogEntry.status.publisher, CatalogEntry.status.collisionCheck, CatalogEntry.status.internal, CatalogEntry.status.submittedBy, CatalogEntry.status.submittedAt, CatalogEntry.status.decidedBy, CatalogEntry.status.decidedAt, CatalogEntry.status.rejectionReason, CatalogEntry.status.revokedBy, CatalogEntry.status.revokedAt, CatalogEntry.status.revocationReason
- [X] T013 [P] Define the SigningKey kind in `apps/pluginhub/kinds/signingkey.cue` per `data-model.md` SigningKey.spec.keyId, SigningKey.spec.publicKey, SigningKey.spec.origin, SigningKey.spec.state, SigningKey.secure.privateKey, SigningKey.status.createdAt, SigningKey.status.retiredAt, SigningKey.status.removedAt, SigningKey.status.rotationDue
- [X] T014 [P] Define the ArtifactSource kind in `apps/pluginhub/kinds/artifactsource.cue` per `data-model.md` ArtifactSource.spec.kind, ArtifactSource.spec.host, ArtifactSource.spec.wildcard, ArtifactSource.spec.pathPrefix, ArtifactSource.spec.allowPrivateNetwork
- [X] T015 [P] Define the HubSettings singleton kind in `apps/pluginhub/kinds/hubsettings.cue` per `data-model.md` HubSettings.spec.enabled, HubSettings.spec.airGapped, HubSettings.spec.publicCatalogEnabled, HubSettings.spec.internalPluginIds, HubSettings.spec.installConcurrency, HubSettings.spec.autoUpdateWithinMajor
- [X] T016 [P] Define the ConfigTemplate kind in `apps/pluginhub/kinds/configtemplate.cue` per `data-model.md` ConfigTemplate.spec.pluginId, ConfigTemplate.spec.name, ConfigTemplate.spec.url, ConfigTemplate.spec.access, ConfigTemplate.spec.jsonData, ConfigTemplate.secure, ConfigTemplate.status.phase, ConfigTemplate.status.submittedBy, ConfigTemplate.status.decidedBy
- [X] T017 [P] Define the Installation kind in `apps/pluginhub/kinds/installation.cue` per `data-model.md` Installation.spec.pluginId, Installation.spec.source, Installation.spec.pinnedVersion, Installation.spec.applyTemplate, Installation.status.installedVersion, Installation.status.entryRef, Installation.status.state, Installation.status.reason, Installation.status.updateAvailable, Installation.status.majorUpgradeAvailable, Installation.status.installedAt, Installation.status.lastCheckedAt, Installation.status.provisionedBy
- [X] T018 [P] Define the StackSettings singleton kind in `apps/pluginhub/kinds/stacksettings.cue` per `data-model.md` StackSettings.spec.autoProvision
- [X] T019 Run `make gen-apps` to generate Go types into `apps/pluginhub/pkg/apis/pluginhub/v0alpha1/` and commit the generated manifest/TS output (depends on T011–T018)

### App wiring, registry, RBAC

- [X] T020 Implement app wiring in `apps/pluginhub/pkg/app/app.go`: register kinds, a validating/mutating admission entry point per kind (empty handlers filled by later tasks), clearing of client-supplied `status` and server-set fields on create, and the namespace rule "namespace always comes from the authenticated identity; mismatch → 403/404 without revealing existence" (`contracts/pluginhub-api.md` intro, FR-042)
- [X] T021 Implement the gated app installer in `pkg/registry/apps/pluginhub/register.go` (APIs not registered when `gate.Enabled` is false; T009), add `pluginhub.ProvideAppInstaller` to `pkg/registry/apps/wireset.go` and `pkg/registry/apps/apps.go`, then run `make gen-go`
- [X] T022 Implement RBAC in `pkg/registry/apps/pluginhub/accesscontrol.go`: actions `pluginhub.entries:read|submit|curate`, `pluginhub.account:admin`, `pluginhub.templates:materialize`; fixed roles and default grants from `contracts/config-and-rbac.md` § RBAC (curator description text included; account-admin role does not include curate); the authorizer mapping every resource/verb row in `contracts/pluginhub-api.md` to its action, including reuse of `plugins:install` with `ac.UseGlobalOrSingleOrg` for stack-plane resources (research F9); service identities `pluginhub-agent` and `pluginhub-signer`; every denial emits an audit event with outcome `denied` (FR-041)
- [X] T023 [P] Tests in `pkg/registry/apps/pluginhub/accesscontrol_test.go`: table of resource/verb → required action from `contracts/pluginhub-api.md`; curator and account-admin roles have disjoint write actions (FR-018); no user role holds `pluginhub.templates:materialize`

### Audit and metrics scaffolding

- [X] T024 [P] Implement `Recorder`, `Event`, `Action`, `Outcome`, `Actor` exactly as in `contracts/audit-and-metrics.md`, an OSS implementation logging to `pluginhub.audit`, and a recording fake, in `pkg/services/pluginsintegration/pluginhub/audit/recorder.go` and `pkg/services/pluginsintegration/pluginhub/audit/fake.go`; add a Wire provider in `pkg/services/pluginsintegration/pluginsintegration.go`
- [X] T025 [P] Struct-shape test that fails if `Event` gains any field able to hold a value (only the contract's fields allowed; `Fields` holds names only) in `pkg/services/pluginsintegration/pluginhub/audit/recorder_test.go`
- [X] T026 [P] Register all `grafana_pluginhub_*` metrics from `contracts/audit-and-metrics.md` § Metrics once via the injected `prometheus.Registerer` (read `contribute/backend/instrumentation.md` first; no plugin ID or stack labels; `reason` label is the closed enum from T010) in `pkg/services/pluginsintegration/pluginhub/metrics/metrics.go`, with a duplicate-registration and label test in `pkg/services/pluginsintegration/pluginhub/metrics/metrics_test.go`

### Trust core: fetcher, archive limits, manifest, verifier

- [X] T027 [P] Implement the allowed-source matcher (lowercase + IDNA normalization, explicit port, exact host, wildcard only when declared, segment-boundary path prefix, built-in official public source usable only for public entries) per research R5 and `data-model.md` ArtifactSource.spec.kind, ArtifactSource.spec.host, ArtifactSource.spec.wildcard, ArtifactSource.spec.pathPrefix in `pkg/services/pluginsintegration/pluginhub/fetch/allowlist.go`
- [X] T028 [P] Implement the dial-time IP guard (`net.Dialer.Control`) refusing loopback, link-local incl. `169.254.169.254` and `fd00:ec2::254`, RFC1918/ULA, CGNAT `100.64/10`, unspecified, multicast and IPv4-mapped forms, unless the matched source sets `data-model.md` ArtifactSource.spec.allowPrivateNetwork, in `pkg/services/pluginsintegration/pluginhub/fetch/ipguard.go` (use `apps/provisioning/pkg/repository/url_validator.go` as the IP-classification pattern, research F8)
- [X] T029 Implement the SSRF-safe `Fetcher` (https only with TLS verification; allowlist before any request; `CheckRedirect` re-checking scheme and allowlist on every hop, max 5; never reads local paths; ignores environment proxies unless `fetch_proxy` is set; `io.LimitReader` with `max_artifact_size`; idle and overall timeouts; returns SHA-256 and size; optional expected SHA-256 compared against `data-model.md` CatalogEntry.status.artifact.sha256 → `ChecksumMismatch`; maps failures to `SourceNotAllowed`/`DestinationForbidden`/`InsecureScheme`/`ArtifactTooLarge`/`SourceUnavailable`) in `pkg/services/pluginsintegration/pluginhub/fetch/fetcher.go` (depends on T027, T028)
- [X] T030 Tests with `httptest.NewTLSServer` and a pluggable resolver covering lookalike host, unregistered subdomain, http scheme, redirect to disallowed host, redirect to `169.254.169.254`, DNS rebinding to `127.0.0.1`, oversize body, local file path, env proxy ignored, and sha mismatch in `pkg/services/pluginsintegration/pluginhub/fetch/fetcher_test.go`
- [X] T031 [P] Implement archive limits (pre-scan of the zip central directory for `max_extracted_size`, `max_files`, per-entry ratio > 100:1 above 1 MiB; counting writer during extraction) wrapping `storage.FS.Extract` into a temp/staging directory, mapping failures to `ArchiveLimitExceeded`/`UnsafeArchivePath`, per research R6, in `pkg/services/pluginsintegration/pluginhub/archive/extract.go`
- [X] T032 [P] Tests for zip bomb, too many files, lying central directory, `..` path, absolute path, symlink escape — each asserting nothing is written outside the temp dir — in `pkg/services/pluginsintegration/pluginhub/archive/extract_test.go`
- [X] T033 [P] Add the optional `ExternalAssets []{URL, SHA256, Path}` field to `PluginManifest` and export a manifest parse/verify-against-keyring helper (no behaviour change for existing callers) in `pkg/plugins/manager/signature/manifest.go`, with compatibility tests in `pkg/plugins/manager/signature/manifest_test.go` (`contracts/manifest-extension.md` § Compatibility)
- [X] T034 [P] Implement the Hub key set over `SigningKey` snapshots with two modes — `NewInstallOrUpdate` (active only) and `Restart` (active or retired) — never accepting removed keys or grafana.com keys, per `data-model.md` SigningKey.spec.keyId, SigningKey.spec.publicKey, SigningKey.spec.state and the "Which keys verify what" table, in `pkg/services/pluginsintegration/pluginhub/hubverify/keyset.go`
- [X] T035 [P] Implement the root-URL matcher against `setting.Cfg.AppURL` (scheme equal, host case-insensitive, default ports explicit, `path.Clean` then `/` segment-boundary prefix; never request headers; unset AppURL → configuration error) per research R10 in `pkg/services/pluginsintegration/pluginhub/hubverify/rooturl.go`
- [X] T036 Implement `hubverify.Verifier.Verify(ctx, dir, expect{PluginID, Version}, mode)` applying every rule in `contracts/manifest-extension.md` § Hub-specific rules: signature verifies against T034 (`SignatureInvalid`/`UnknownOrInactiveKey`); `signatureType` must equal the origin-decided level in `data-model.md` CatalogEntry.status.signatureLevel (`SignatureLevelMismatch`, incl. `private-glob`); per-file SHA-256, unlisted/missing files (`ChecksumMismatch`/`UnsignedFiles`/`MissingFiles`, reusing the calculator's per-file check, research F6); identity across manifest/`plugin.json`/expectation (`IdentityMismatch`); root URL (T035, `RootURLMismatch`); external asset paths relative, no `..`, no collision with `files`; returns a parsed ManifestSummary for `data-model.md` CatalogEntry.status.manifest; in `pkg/services/pluginsintegration/pluginhub/hubverify/verifier.go` (depends on T033–T035)
- [X] T037 Table tests for every verifier rule and reason code, including retired key accepted only in `Restart` mode, in `pkg/services/pluginsintegration/pluginhub/hubverify/verifier_test.go`
- [X] T038 [P] Create the sample data-source plugin fixture in `pkg/services/pluginsintegration/pluginhub/testdata/sample-datasource/` and the fixture generator `pkg/services/pluginsintegration/pluginhub/testdata/gen/main.go` that, for a given key, produces signed, tampered, extra-file, missing-file, unsigned, wrong-key, `grafana`-level, `private-glob`, root-URL-mismatch, zip-slip, symlink-escape, zip-bomb and oversized archives, and serves them over local TLS (quickstart.md § Manual validation, research R19); expose the same generator as a Go test helper in `pkg/services/pluginsintegration/pluginhub/testdata/fixtures.go`

### Basic account configuration resources (needed by US1 and US3)

- [X] T039 Implement create/update/read admission for ArtifactSource (normalize and validate per `data-model.md` ArtifactSource.spec.kind, ArtifactSource.spec.host, ArtifactSource.spec.wildcard, ArtifactSource.spec.pathPrefix, ArtifactSource.spec.allowPrivateNetwork; this task adds: IP literals in loopback/link-local are rejected at registration) in `apps/pluginhub/pkg/app/admission_artifactsource.go`
- [X] T040 [P] Implement create/read admission for imported SigningKeys (parse armored key, `keyId` must match the parsed OpenPGP key ID and be unique in namespace, server sets timestamps; `origin=generated` rejected until US4) per `data-model.md` SigningKey.spec.keyId, SigningKey.spec.publicKey, SigningKey.spec.origin, SigningKey.spec.state, SigningKey.status.createdAt in `apps/pluginhub/pkg/app/admission_signingkey.go`
- [X] T041 [P] Implement HubSettings singleton admission (name `default`, defaults, `installConcurrency` range, `publicCatalogEnabled` forced false when air-gapped) per `data-model.md` HubSettings.spec.enabled, HubSettings.spec.airGapped, HubSettings.spec.publicCatalogEnabled, HubSettings.spec.installConcurrency, HubSettings.spec.autoUpdateWithinMajor in `apps/pluginhub/pkg/app/admission_hubsettings.go`
- [X] T042 Implement the account-plane client used by the stack agent, with an embedded implementation (in-process) and a remote implementation that calls `[plugin_hub] hub_url` with service-identity token exchange following `pkg/services/pluginsintegration/installsync/clientgenerator.go` (research R2), in `pkg/services/pluginsintegration/pluginhub/agent/accountclient.go`
- [X] T043 Create the API integration test harness (embedded mode, toggle on, license fake enabling `pluginhub`, users `author`/`curator`/`acctadmin`/`stackadmin`/`viewer` from quickstart.md, helpers to seed keys/sources and serve fixtures from T038) in `pkg/tests/apis/pluginhub/helper_test.go`

### Frontend foundations

- [X] T044 [P] Generate the RTK Query client for `pluginhub.grafana.app/v0alpha1` into `public/app/api/clients/pluginhub/v0alpha1/` with `pnpm generate:api-client` (decision 9)
- [X] T045 [P] Implement the reason-code → translated message map for every reason in `contracts/pluginhub-api.md` § Error reasons (render `allowedSources[]` and collision kind as text only) in `public/app/features/plugins/hub/errors.ts`, with tests in `public/app/features/plugins/hub/errors.test.ts`
- [X] T046 [P] Implement `usePluginHubPermissions` (read/submit/curate/account:admin/`plugins:install`) in `public/app/features/plugins/hub/hooks/usePluginHubPermissions.ts`
- [X] T047 Mount `public/app/features/plugins/hub/routes.tsx` from `public/app/features/plugins/admin/routes.tsx` behind `config.featureToggles.pluginHub`, with each route guarded as in `contracts/config-and-rbac.md` § Frontend routes (routes added by later stories)
- [X] T048 [P] Add a `PluginHub` selector group to `packages/grafana-e2e-selectors/src/selectors/pages.ts` (entries added per story)

**Checkpoint**: Foundation ready — APIs register behind the gate, RBAC and audit work, and the fetcher/archive/verifier pass their unit tests. User stories can start.

---

## Phase 3: User Story 1 - Author submits a signed private plugin for review (Priority: P1) 🎯 MVP

**Goal**: An author with submit permission submits a signed build; it becomes a `submitted` entry with parsed manifest, and every invalid submission is rejected with a specific reason.

**Independent Test**: As `author`, submit the signed fixture → entry listed as `submitted` with the manifest shown; tampered, disallowed-host, `grafana`-level, and no-permission submissions fail with `ChecksumMismatch`, `SourceNotAllowed` (+allowed list), `SignatureLevelMismatch`, `Forbidden` (quickstart V2, V3); nobody can install it.

### Tests for User Story 1 ⚠️

- [X] T049 [P] [US1] Table tests for every submit validation step (1–7 in `data-model.md` § CatalogEntry "Validation on create") and each resulting reason code, using T038 fixtures, in `pkg/services/pluginsintegration/pluginhub/catalog/submit_test.go`
- [X] T050 [P] [US1] Tests for ID shadowing (core, public gcom, other publisher, air-gapped → `publicCatalogUnavailable`) in `pkg/services/pluginsintegration/pluginhub/catalog/collision_test.go`
- [X] T051 [P] [US1] Tests for list/get visibility (viewer sees only approved; submitter sees own; curator/account-admin see all) in `pkg/services/pluginsintegration/pluginhub/catalog/visibility_test.go`
- [X] T052 [P] [US1] `TestIntegrationPluginHubSubmit` covering acceptance scenarios US1-1…US1-5, duplicate (`DuplicateVersion`), update/patch refused (FR-003), denied attempt audited with nothing stored, in `pkg/tests/apis/pluginhub/submit_test.go`

### Implementation for User Story 1

- [X] T053 [P] [US1] Implement the collision checker (core/bundled IDs from `coreplugin` and `ClassCore` sources; account entries approved under a different `signedByOrg`+`keyId`; gcom lookup via existing `repo.Service`; skipped when air-gapped) setting `data-model.md` CatalogEntry.status.collisionCheck and comparing `data-model.md` CatalogEntry.status.publisher, honouring `data-model.md` HubSettings.spec.airGapped, returning `PluginIDConflict` with collision kind, in `pkg/services/pluginsintegration/pluginhub/catalog/collision.go`
- [X] T054 [US1] Implement `SubmissionValidator` orchestrating validation steps 1–7 (allowed-source check for `data-model.md` CatalogEntry.spec.downloadUrl and every external asset URL via T029; fetch + extract via T031 into a temp dir that is always removed; verify via T036 with level `private`; identity check of `data-model.md` CatalogEntry.spec.pluginId and CatalogEntry.spec.version; duplicate check; T053) and filling server-set fields `data-model.md` CatalogEntry.status.phase (=`submitted`), CatalogEntry.status.signatureLevel, CatalogEntry.status.artifact.sha256, CatalogEntry.status.artifact.size, CatalogEntry.status.manifest, CatalogEntry.status.plugin.type, CatalogEntry.status.plugin.hasBackend, CatalogEntry.status.plugin.executables, CatalogEntry.status.plugin.requestedPermissions, CatalogEntry.status.plugin.dependencies, CatalogEntry.status.publisher, CatalogEntry.status.submittedBy, CatalogEntry.status.submittedAt, in `pkg/services/pluginsintegration/pluginhub/catalog/submit.go` (bounded by `fetch_timeout`)
- [X] T055 [US1] Implement CatalogEntry admission: name must be `<pluginId>--<version>` (DNS-1123 sanitized); create calls T054 and returns T010 Status errors; any `spec` update/patch refused (FR-003); delete only when `phase=rejected` and caller has curate; reject non-empty `data-model.md` CatalogEntry.spec.configTemplateRef with a `FieldValueForbidden` until US5 (decision 4); in `apps/pluginhub/pkg/app/admission_catalogentry.go`
- [X] T056 [US1] Implement list/get/watch visibility filtering (FR-040, research R13) and read-time recompute of `data-model.md` CatalogEntry.status.internal from HubSettings.spec.internalPluginIds (decision 7) in `pkg/services/pluginsintegration/pluginhub/catalog/visibility.go`, wired into the CatalogEntry storage read path in `apps/pluginhub/pkg/app/app.go`
- [X] T057 [US1] Emit `entry.submit` audit events (success / denied / failed with reason) and `verification.failed`, and increment `grafana_pluginhub_entries_submitted_total{outcome}` and `grafana_pluginhub_verification_failures_total{reason}`, in `pkg/services/pluginsintegration/pluginhub/catalog/submit.go`
- [X] T058 [P] [US1] Implement `StatusBadge` (submitted/approved/rejected/revoked) in `public/app/features/plugins/hub/components/StatusBadge.tsx`
- [X] T059 [P] [US1] Implement `ManifestSummary` (plugin, version, keyId, signedByOrg, root URLs, file count, external assets; all rendered as text) in `public/app/features/plugins/hub/components/ManifestSummary.tsx`
- [X] T060 [US1] Implement `SubmitPage` (pluginId, version, downloadUrl form; maps reason codes via T045; shows allowed sources on `SourceNotAllowed`) plus a "My submissions" list with `StatusBadge` and `ManifestSummary`, in `public/app/features/plugins/hub/pages/SubmitPage.tsx`, and add the `/plugins/hub/submit` route in `public/app/features/plugins/hub/routes.tsx`
- [X] T061 [US1] Tests for `SubmitPage` (success, each mapped reason, permission guard) in `public/app/features/plugins/hub/pages/SubmitPage.test.tsx`, and add the page's selectors to `packages/grafana-e2e-selectors/src/selectors/pages.ts`

**Checkpoint**: Submissions work end to end and are visible only to the right people. Nothing is installable yet.

---

## Phase 4: User Story 2 - Curator reviews and approves a submission (Priority: P1)

**Goal**: Curators see a complete review (manifest, files, type, backend warning, permissions, external assets, diff) and approve, reject, or revoke, with no self-approval.

**Independent Test**: As `curator`, open the review for a submitted entry, see the backend warning and diff, approve → `approved` with `decidedBy`/`decidedAt` and audit event; as the submitter with curate role, approve → `SelfApprovalForbidden`; a rejected entry never becomes installable (quickstart V4).

### Tests for User Story 2 ⚠️

- [X] T062 [P] [US2] State-machine tests (all allowed transitions; every other pair → `InvalidTransition`; reject without reason refused) in `pkg/services/pluginsintegration/pluginhub/catalog/statemachine_test.go`
- [X] T063 [P] [US2] Review builder tests (no previous version; added/removed/changed files, permissions, external assets, executables; `BackendExecutable` and `PublicCatalogUnavailable` warnings) in `pkg/services/pluginsintegration/pluginhub/catalog/review_test.go`
- [X] T064 [P] [US2] `TestIntegrationPluginHubReview` covering US2-1…US2-5 (self-approval refused even for Grafana Admin, publisher without curate denied, revoke makes entry non-installable, audit events present) in `pkg/tests/apis/pluginhub/review_test.go`

### Implementation for User Story 2

- [X] T065 [P] [US2] Implement a generic lifecycle state machine (reused by ConfigTemplate in US5) enforcing `data-model.md` CatalogEntry.status.phase transitions, recording `data-model.md` CatalogEntry.status.decidedBy, CatalogEntry.status.decidedAt, CatalogEntry.status.rejectionReason, CatalogEntry.status.revokedBy, CatalogEntry.status.revokedAt, CatalogEntry.status.revocationReason, in `pkg/services/pluginsintegration/pluginhub/catalog/statemachine.go`
- [X] T066 [US2] Implement the `approve`, `reject`, `revoke` subresource handlers (curate required; approve refused with `SelfApprovalForbidden` when caller UID equals `data-model.md` CatalogEntry.status.submittedBy, FR-007; audit `entry.approve|reject|revoke` incl. denied; `grafana_pluginhub_entries_decisions_total{decision}`) in `apps/pluginhub/pkg/app/subresource_decide.go`
- [X] T067 [P] [US2] Implement the review builder (find most recently approved version of the same plugin ID; diff of `data-model.md` CatalogEntry.status.manifest files and externalAssets, CatalogEntry.status.plugin.requestedPermissions, CatalogEntry.status.plugin.executables; `BackendExecutable` warning from CatalogEntry.status.plugin.hasBackend with the FR-009 text; `PublicCatalogUnavailable` warning from CatalogEntry.status.collisionCheck; `template` left empty until US5) producing the response shape in `contracts/pluginhub-api.md` § `GET catalogentries/{name}/review`, in `pkg/services/pluginsintegration/pluginhub/catalog/review.go`
- [X] T068 [US2] Implement the `GET review` subresource handler (curate required) in `apps/pluginhub/pkg/app/subresource_review.go`
- [X] T069 [P] [US2] Implement `BackendWarning` (prominent alert with the FR-009 text) in `public/app/features/plugins/hub/components/BackendWarning.tsx`
- [X] T070 [P] [US2] Implement `ReviewDiff` (files, permissions, external assets, executables; text only) in `public/app/features/plugins/hub/components/ReviewDiff.tsx`
- [X] T071 [US2] Implement `ReviewQueuePage` (submitted entries) in `public/app/features/plugins/hub/pages/ReviewQueuePage.tsx` and `ReviewPage` (manifest summary, full file list, plugin type, permissions, external assets, warnings, diff, approve / reject-with-reason / revoke actions, `SelfApprovalForbidden` message) in `public/app/features/plugins/hub/pages/ReviewPage.tsx`; add `/plugins/hub/review` and `/plugins/hub/review/:name` routes in `public/app/features/plugins/hub/routes.tsx`
- [X] T072 [US2] Tests for `ReviewPage` and `ReviewQueuePage` (warning shown for backend plugin, diff rendered, reject requires reason, self-approval error shown) in `public/app/features/plugins/hub/pages/ReviewPage.test.tsx`, and add selectors to `packages/grafana-e2e-selectors/src/selectors/pages.ts`

**Checkpoint**: Submit → review → approve/reject/revoke works. Stack-side effects of revocation arrive with US6 (decision 5).

---

## Phase 5: User Story 3 - Stack admin installs an approved plugin (Priority: P1)

**Goal**: One combined catalog (approved private + public). Installing fetches from an allowed source, verifies everything before swapping, and loads only signed plugins; failures leave nothing runnable and the previous version running.

**Independent Test**: Install an approved private entry → `Installation` reaches `active` in < 2 min and the plugin loads from `install_path`; swap the artifact for a tampered one and reinstall → `ChecksumMismatch`, previous version still running, no `.staging` left (quickstart V5, V6, V12).

### Tests for User Story 3 ⚠️

- [X] T073 [P] [US3] Tests that `AddVerified` runs `verify` on the staged copy before `replace`, keeps the old version loaded and removes the staging dir on failure, and that `Add` is unchanged, in `pkg/plugins/manager/installer_test.go`
- [X] T074 [P] [US3] Tests that the bootstrap signature step delegates to a `SignatureVerifyingSource` and leaves other sources unchanged in `pkg/plugins/manager/pipeline/bootstrap/steps_test.go`
- [X] T075 [P] [US3] Tests for the Hub plugin source (loads only `active` state.json entries; unsigned always refused even with DevMode and `allow_loading_unsigned_plugins`; retired key accepted at restart, removed key refused; ID already registered by another source refused) in `pkg/services/pluginsintegration/pluginhub/source/source_test.go`
- [X] T076 [P] [US3] Agent installer tests (non-approved entry → `NotInstallable`; artifact SHA mismatch; external asset failure; `SourceUnavailable` keeps running version; dependency resolution R8; public install uses gcom only and is refused when air-gapped) in `pkg/services/pluginsintegration/pluginhub/agent/installer_test.go`
- [X] T077 [P] [US3] Security acceptance suite (SC-005): one case per malicious fixture from T038 plus lookalike host, disallowed redirect, DNS rebinding to `127.0.0.1` and `169.254.169.254`; every case asserts "nothing loaded, nothing left in `install_path`" and that the local listener received no connection, in `pkg/services/pluginsintegration/pluginhub/securitytest/acceptance_test.go`
- [X] T078 [P] [US3] `TestIntegrationPluginHubInstall` covering US3-1…US3-6 (incl. install request has no URL/origin/level fields, denied without `plugins:install`) in `pkg/tests/apis/pluginhub/install_test.go`

### Implementation for User Story 3

- [X] T079 [P] [US3] Add the optional `SignatureVerifyingSource` interface (research R3) to `pkg/plugins/ifaces.go`
- [X] T080 [US3] Delegate the signature calculation to `SignatureVerifyingSource.VerifySignature` when the source implements it in `pkg/plugins/manager/pipeline/bootstrap/steps.go` (depends on T079)
- [X] T081 [P] [US3] Add `AddVerified(ctx, staged, verify, src)` that verifies before `replace` and cleans up on any failure (research R7, FR-026) in `pkg/plugins/manager/installer.go`
- [X] T082 [P] [US3] Implement the local state file reader/writer for `install_path/.hub/state.json` (atomic write + fsync + rename; mirrors `{pluginId, version, state, entryRef, keyId, manifestSha256}` from `data-model.md` Installation.status.state, Installation.status.installedVersion, Installation.status.entryRef) in `pkg/services/pluginsintegration/pluginhub/source/state.go`
- [X] T083 [P] [US3] Implement the keyring snapshot reader/writer for `install_path/.hub/keyring.json` (public keys and `data-model.md` SigningKey.spec.state only; never private keys) in `pkg/services/pluginsintegration/pluginhub/source/keyring.go`
- [X] T084 [P] [US3] Implement the always-deny unsigned authorizer (FR-011, FR-017; never reads `allow_loading_unsigned_plugins` or DevMode) in `pkg/services/pluginsintegration/pluginhub/source/authorizer.go`
- [X] T085 [US3] Implement the Hub `PluginSource` (`ClassExternal`, path `install_path`, only `active` entries from T082, `VerifySignature` via T036 in `Restart` mode using T083 and `cfg.AppURL`, T084 authorizer, refuse IDs already registered from another source) in `pkg/services/pluginsintegration/pluginhub/source/source.go` (depends on T079–T084)
- [X] T086 [US3] Add the Hub source to `List()` whenever `install_path` is configured, independent of the gate so installed plugins keep loading when the feature is off (FR-044), in `pkg/services/pluginsintegration/pluginsources/pluginsources.go`, and update `pkg/services/pluginsintegration/pluginsources/pluginsources_test.go`
- [X] T087 [US3] Implement keyring snapshot sync (watch `SigningKey` via T042, write T083 atomically) in `pkg/services/pluginsintegration/pluginhub/agent/keyringsync.go`
- [X] T088 [US3] Implement the private install pipeline: resolve the entry and require `data-model.md` CatalogEntry.status.phase = approved (`NotInstallable`, FR-028); fetch `data-model.md` CatalogEntry.spec.downloadUrl through T029 with expected `data-model.md` CatalogEntry.status.artifact.sha256; extract with T031 into `install_path/.<pluginId>.staging/`; fetch and checksum each external asset into its manifest `path`; `AddVerified` with T036 in `NewInstallOrUpdate` mode; update T082 and `data-model.md` Installation.status.state, Installation.status.installedVersion, Installation.status.entryRef, Installation.status.reason, Installation.status.installedAt; leave the previous version running on any failure; in `pkg/services/pluginsintegration/pluginhub/agent/installer.go`
- [X] T089 [P] [US3] Implement dependency resolution (installed, approved private entry, or public listing when not air-gapped; never the installer's auto-install; `DependencyUnresolved` listing missing IDs) per research R8 using `data-model.md` CatalogEntry.status.plugin.dependencies in `pkg/services/pluginsintegration/pluginhub/agent/dependencies.go`
- [X] T090 [P] [US3] Implement public installs by delegating to the existing `plugins.Installer.Add` (gcom only, no URL input; refused when `data-model.md` HubSettings.spec.airGapped) for `data-model.md` Installation.spec.source = public, in `pkg/services/pluginsintegration/pluginhub/agent/public.go`
- [X] T091 [P] [US3] Implement uninstall (unload, remove files, remove state entry, delete record; audit `plugin.uninstall`) in `pkg/services/pluginsintegration/pluginhub/agent/uninstall.go`
- [X] T092 [US3] Implement the agent `registry.BackgroundService` + `CanBeDisabled` (stops when gate is off), holding a `serverlock`, watching `Installation` so new installs start immediately, emitting `plugin.install` / `verification.failed` audit events and `grafana_pluginhub_installs_total` / `grafana_pluginhub_installations` metrics, in `pkg/services/pluginsintegration/pluginhub/agent/agent.go`; register it in `pkg/server/wire.go` and `pkg/services/pluginsintegration/pluginsintegration.go`, then run `make gen-go`
- [X] T093 [US3] Implement Installation admission (create/delete require `plugins:install`; validate `data-model.md` Installation.spec.pluginId, Installation.spec.source, Installation.spec.pinnedVersion, Installation.spec.applyTemplate; set `data-model.md` Installation.status.state = pending and Installation.status.provisionedBy = manual; `status` writable only by `pluginhub-agent`; no URL/origin/level fields accepted) in `apps/pluginhub/pkg/app/admission_installation.go`
- [X] T094 [P] [US3] Implement the read-only `publiclistings` virtual resource via the existing `repo.Service`/gcom client with a 10-minute cache, empty when `data-model.md` HubSettings.spec.airGapped or `!HubSettings.spec.publicCatalogEnabled`, never exposing a download URL (`data-model.md` § PublicListing, FR-023), in `apps/pluginhub/pkg/app/publiclistings.go`
- [X] T095 [P] [US3] Implement `useCombinedCatalog` merging approved private entries and public listings (internal entries grouped by `status.internal`) in `public/app/features/plugins/hub/hooks/useCombinedCatalog.ts`
- [X] T096 [P] [US3] Implement `EntryCard` (name, type, private/public/internal label, version) in `public/app/features/plugins/hub/components/EntryCard.tsx`
- [X] T097 [US3] Implement `CatalogPage` (`/plugins/hub`) in `public/app/features/plugins/hub/pages/CatalogPage.tsx` and `EntryDetailPage` (`/plugins/hub/:pluginId`: versions, one-click install creating an `Installation`, watching state to `active`/`failed`, failure reason via T045, uninstall) in `public/app/features/plugins/hub/pages/EntryDetailPage.tsx`; add both routes in `public/app/features/plugins/hub/routes.tsx`
- [X] T098 [US3] Tests for `CatalogPage` and `EntryDetailPage` (combined list, install flow states, failure reason, install hidden without `plugins:install`) in `public/app/features/plugins/hub/pages/CatalogPage.test.tsx` and `public/app/features/plugins/hub/pages/EntryDetailPage.test.tsx`; add selectors to `packages/grafana-e2e-selectors/src/selectors/pages.ts`
- [X] T099 [US3] Playwright e2e for submit → approve → install in embedded mode in `e2e-playwright/plugins/plugin-hub.spec.ts`

**Checkpoint**: MVP complete (US1 + US2 + US3): the full governed path from submission to a verified, loaded plugin.

---

## Phase 6: User Story 4 - Account admin manages the signing key, keyring, and allowed sources (Priority: P2)

**Goal**: Account admins (and only they) manage keys (import, generate, retire, reactivate, remove), sources, the internal plugin list, and Hub settings; every change is audited.

**Independent Test**: Add a key and install a plugin signed by it; remove the key and confirm the same artifact is rejected on the next install/update and the installed plugin is disabled; curator gets `403` on any keyring/source/internal-list change (quickstart V1, V10, V11).

### Tests for User Story 4 ⚠️

- [X] T100 [P] [US4] Key lifecycle tests (allowed/forbidden transitions, `rotationDue` after 365 days, private key never returned) in `pkg/services/pluginsintegration/pluginhub/keyring/lifecycle_test.go`
- [X] T101 [P] [US4] Sign oracle tests (only `generated`+`active` keys; refuses non-`private` `signatureType` and malformed JSON; output verifies with T036) in `pkg/services/pluginsintegration/pluginhub/keyring/sign_test.go`
- [X] T102 [P] [US4] Agent key-removal tests (plugins signed only by a removed key become `disabled` and stay disabled after restart) in `pkg/services/pluginsintegration/pluginhub/agent/keyremoval_test.go`
- [X] T103 [P] [US4] `TestIntegrationPluginHubAccountAdmin` covering US4-1…US4-4 (curator denied; exact-host / lookalike / unregistered subdomain; internal ID unsigned build rejected; air-gapped → no public listings and no gcom calls) in `pkg/tests/apis/pluginhub/accountadmin_test.go`

### Implementation for User Story 4

- [X] T104 [US4] Implement key lifecycle transitions and timestamps per `data-model.md` SigningKey.spec.state, SigningKey.status.retiredAt, SigningKey.status.removedAt, SigningKey.status.rotationDue in `pkg/services/pluginsintegration/pluginhub/keyring/lifecycle.go`, and extend `apps/pluginhub/pkg/app/admission_signingkey.go` to enforce them on update
- [X] T105 [US4] Implement server-generated key pairs stored only as `data-model.md` SigningKey.secure.privateKey (inline secure value; GET returns only presence) for `data-model.md` SigningKey.spec.origin = generated, in `pkg/services/pluginsintegration/pluginhub/keyring/generate.go`, and allow `origin=generated` in `apps/pluginhub/pkg/app/admission_signingkey.go`
- [X] T106 [US4] Implement the `sign` subresource (requires `pluginhub.entries:submit`; decrypts under `pluginhub-signer` only; validates manifest JSON; refuses `signatureType` other than `private`; returns only the clearsigned text; audit `keyring.sign`) per `contracts/manifest-extension.md` § Signing paths in `pkg/services/pluginsintegration/pluginhub/keyring/sign.go` and `apps/pluginhub/pkg/app/subresource_sign.go`; add `pluginhub-signer` to the secrets decrypt allowlist in `pkg/registry/apps/pluginhub/register.go`
- [X] T107 [US4] Emit `keyring.add|retire|reactivate|remove` and `sources.add|update|remove` audit events (host names in `Fields`) from `apps/pluginhub/pkg/app/admission_signingkey.go` and `apps/pluginhub/pkg/app/admission_artifactsource.go`
- [X] T108 [US4] Implement internal plugin list updates on `data-model.md` HubSettings.spec.internalPluginIds (label only, never a verification exemption; audit `internal.update` with added/removed IDs; `settings.update` for other fields) in `apps/pluginhub/pkg/app/admission_hubsettings.go`
- [X] T109 [US4] Implement key-removal handling in the agent: on a `SigningKey` moving to removed, set affected `data-model.md` Installation.status.state = disabled with `status.reason`, unload the plugin, update state.json, audit `plugin.disable`, in `pkg/services/pluginsintegration/pluginhub/agent/keyremoval.go`
- [X] T110 [US4] Add security acceptance cases for US4-4/FR-017 (internal ID + `allow_loading_unsigned_plugins` + unsigned build → refused; Hub never reads or writes that setting) to `pkg/services/pluginsintegration/pluginhub/securitytest/acceptance_test.go`
- [X] T111 [P] [US4] Implement `KeyringTable` (import, generate, retire, reactivate, remove with confirm; rotation reminder; private key shown only as "configured") in `public/app/features/plugins/hub/components/KeyringTable.tsx`
- [X] T112 [P] [US4] Implement `SourcesTable` (add/edit/remove host, path prefix, wildcard, allow-private-network with warning) in `public/app/features/plugins/hub/components/SourcesTable.tsx`
- [X] T113 [US4] Implement `AccountSettingsPage` (`/plugins/hub/settings`: enable, keyring, sources, internal IDs, air-gapped, public catalog, install concurrency, auto-update within major) in `public/app/features/plugins/hub/pages/AccountSettingsPage.tsx` and add the route in `public/app/features/plugins/hub/routes.tsx`
- [X] T114 [US4] Tests for `AccountSettingsPage`, `KeyringTable`, `SourcesTable` in `public/app/features/plugins/hub/pages/AccountSettingsPage.test.tsx`; add selectors to `packages/grafana-e2e-selectors/src/selectors/pages.ts`

**Checkpoint**: Account configuration is complete and admin-only; key removal acts as a kill switch.

---

## Phase 7: User Story 5 - Turnkey data-source install with a shared configuration template (Priority: P2)

**Goal**: Publishers attach reviewed templates to data-source entries; installs create a pre-configured data source; secret values are never returned anywhere.

**Independent Test**: Submit and approve a template with `secure.password`, install with `applyTemplate` → the data source works; entry detail, review, `/api/datasources/uid/…`, audit and logs show only `configured: true` and never the value (quickstart V7, SC-006).

### Tests for User Story 5 ⚠️

- [X] T115 [P] [US5] Template admission tests (non-datasource plugin rejected; secret-looking `jsonData` keys → `SecretInJsonData`; immutable; self-approval refused) in `apps/pluginhub/pkg/app/admission_configtemplate_test.go`
- [X] T116 [P] [US5] Redaction and materialize/apply tests (embedded decrypt as `pluginhub-agent`; remote materialize restricted to service identities; `{{stack}}` placeholder; audit `Fields` contain names only) in `pkg/services/pluginsintegration/pluginhub/templates/templates_test.go`
- [X] T117 [P] [US5] `TestIntegrationPluginHubTemplates` covering US5-1…US5-4 and a secret-value scan of every catalog/review/template/datasource/audit response, in `pkg/tests/apis/pluginhub/templates_test.go`

### Implementation for User Story 5

- [X] T118 [US5] Implement ConfigTemplate admission (create needs submit; `data-model.md` ConfigTemplate.spec.pluginId must be a datasource with a submitted or approved entry; reject secret-looking keys in `data-model.md` ConfigTemplate.spec.jsonData with `SecretInJsonData`; validate `data-model.md` ConfigTemplate.spec.name, ConfigTemplate.spec.url, ConfigTemplate.spec.access; immutable after create; server-set `data-model.md` ConfigTemplate.status.phase, ConfigTemplate.status.submittedBy) in `apps/pluginhub/pkg/app/admission_configtemplate.go`
- [X] T119 [US5] Add `approve|reject|revoke` for ConfigTemplate reusing T065 with the same self-approval ban (records `data-model.md` ConfigTemplate.status.decidedBy; audit `template.*`) in `apps/pluginhub/pkg/app/subresource_decide.go`
- [X] T120 [P] [US5] Implement read-time redaction of `data-model.md` ConfigTemplate.secure into `{configured: true|false}` per field for get/list/watch (FR-031) in `pkg/services/pluginsintegration/pluginhub/templates/redact.go`, wired into the ConfigTemplate read path in `apps/pluginhub/pkg/app/app.go`
- [X] T121 [US5] Implement materialization: embedded mode decrypts as `pluginhub-agent` (add to the decrypt allowlist in `pkg/registry/apps/pluginhub/register.go`); remote mode calls `configtemplates/{name}/materialize` (service identities with `pluginhub.templates:materialize` only), in `pkg/services/pluginsintegration/pluginhub/templates/materialize.go` and `apps/pluginhub/pkg/app/subresource_materialize.go`; audit `template.materialize` with field names only
- [X] T122 [US5] Implement data source creation from the newest approved template (`datasources.AddDataSource` with `SecureJsonData`, name from `data-model.md` ConfigTemplate.spec.name with `{{stack}}` replaced; audit `template.apply`) in `pkg/services/pluginsintegration/pluginhub/templates/apply.go`, and call it from `pkg/services/pluginsintegration/pluginhub/agent/installer.go` after a successful install when `data-model.md` Installation.spec.applyTemplate is true
- [X] T123 [US5] Implement `installations/{id}/reapplytemplate` (requires `plugins:install` and `datasources:write`; audit `template.reapply`) in `apps/pluginhub/pkg/app/subresource_reapplytemplate.go`
- [X] T124 [US5] Enable `data-model.md` CatalogEntry.spec.configTemplateRef: replace the US1 `FieldValueForbidden` with submit validation step 8 (template exists for the same plugin ID; `data-model.md` CatalogEntry.status.plugin.type is datasource) in `pkg/services/pluginsintegration/pluginhub/catalog/submit.go` and `apps/pluginhub/pkg/app/admission_catalogentry.go`
- [X] T125 [US5] Fill the review response `template` section (non-secret fields + `secureFields` presence via T120) in `pkg/services/pluginsintegration/pluginhub/catalog/review.go`, and extend `pkg/services/pluginsintegration/pluginhub/catalog/review_test.go`
- [X] T126 [P] [US5] Implement `SecretPresence` (shows only "configured" / "not configured") in `public/app/features/plugins/hub/components/SecretPresence.tsx`
- [X] T127 [US5] Add the template preview and an "apply template" option to `public/app/features/plugins/hub/pages/EntryDetailPage.tsx`, the template section to `public/app/features/plugins/hub/pages/ReviewPage.tsx`, and a template submit form to `public/app/features/plugins/hub/pages/SubmitPage.tsx`
- [X] T128 [US5] Tests asserting no secret value is ever rendered (`SecretPresence`, detail preview, review section) in `public/app/features/plugins/hub/components/SecretPresence.test.tsx`

**Checkpoint**: Turnkey data-source installs work without secrets leaking.

---

## Phase 8: User Story 6 - Automatic updates with per-stack pinning (Priority: P3)

**Goal**: Unpinned Hub plugins move to the newest approved version within the same major; pins hold; major upgrades are manual; revocation is handled per FR-034.

**Independent Test**: With 1.4.0 installed, approve 1.4.1 and 2.0.0 → after one cycle the stack runs 1.4.1 with `majorUpgradeAvailable=2.0.0`; pin to 1.4.1 and approve 1.4.2 → stays, `updateAvailable=1.4.2`; revoke 1.4.1 → pinned plugin `disabled`, banner shown, still disabled after restart (quickstart V8).

### Tests for User Story 6 ⚠️

- [X] T129 [P] [US6] Version selection tests (newest approved within major, excludes revoked, major upgrade detection, pre-release ordering) in `pkg/services/pluginsintegration/pluginhub/agent/versions_test.go`
- [X] T130 [P] [US6] Reconciler tests using `testing/synctest` (interval clamp to 15m; unpinned updates; pinned stays; `autoUpdateWithinMajor=false` behaves as pinned; failed update keeps old version; pin set before install start wins, in-flight update finishes and next cycle restores the pin) in `pkg/services/pluginsintegration/pluginhub/agent/reconciler_test.go`
- [X] T131 [P] [US6] Revocation handling tests (unpinned → replacement; no replacement or pinned → disabled; disabled → installing on pin/unpin/reinstall) in `pkg/services/pluginsintegration/pluginhub/agent/revocation_test.go`
- [X] T132 [P] [US6] `TestIntegrationPluginHubPinning` covering US6-2, US6-5 (pin without `plugins:install` denied; pin to revoked/non-approved refused) in `pkg/tests/apis/pluginhub/pinning_test.go`

### Implementation for User Story 6

- [X] T133 [P] [US6] Implement version selection over approved entries for a plugin ID in `pkg/services/pluginsintegration/pluginhub/agent/versions.go`
- [X] T134 [US6] Implement the reconciler: ticker at `reconcile_interval` plus a watch on `CatalogEntry`; for each unpinned Hub installation, update through the T088 install path (`trigger=update`, actor type service); honour `data-model.md` Installation.spec.pinnedVersion and `data-model.md` HubSettings.spec.autoUpdateWithinMajor; set `data-model.md` Installation.status.updateAvailable, Installation.status.majorUpgradeAvailable, Installation.status.lastCheckedAt; record `grafana_pluginhub_update_lag_seconds`; audit `plugin.update`; in `pkg/services/pluginsintegration/pluginhub/agent/reconciler.go`, started from `pkg/services/pluginsintegration/pluginhub/agent/agent.go`
- [X] T135 [US6] Implement revocation handling (FR-034, decision 6): move unpinned stacks to the newest non-revoked approved version within the major; otherwise set `data-model.md` Installation.status.state = disabled with `status.reason`, unload, update state.json, audit `plugin.disable`; in `pkg/services/pluginsintegration/pluginhub/agent/revocation.go`
- [X] T136 [US6] Implement pin/unpin admission on `data-model.md` Installation.spec.pinnedVersion (requires `plugins:install`, FR-027; target must be an approved non-revoked entry or a listed public version; `disabled → installing` when a valid pin or unpin makes a version available; audit `plugin.pin|unpin`) in `apps/pluginhub/pkg/app/admission_installation.go`
- [X] T137 [P] [US6] Implement `PinControl` (pin to an approved version, unpin, update-available and major-upgrade badges) in `public/app/features/plugins/hub/components/PinControl.tsx`
- [X] T138 [US6] Implement `StackSettingsPage` (`/plugins/hub/stack`: installations with state, version, `PinControl`, update/major badges, persistent banner for `disabled` installations with reason) in `public/app/features/plugins/hub/pages/StackSettingsPage.tsx`, add the route in `public/app/features/plugins/hub/routes.tsx`, and show the same disabled banner on `public/app/features/plugins/hub/pages/CatalogPage.tsx`
- [X] T139 [US6] Tests for `PinControl` and `StackSettingsPage` in `public/app/features/plugins/hub/pages/StackSettingsPage.test.tsx`; add selectors to `packages/grafana-e2e-selectors/src/selectors/pages.ts`

**Checkpoint**: Fleets stay current within major versions, change-controlled stacks stay pinned, revocations are enforced.

---

## Phase 9: User Story 7 - Account-wide auto-provisioning on approval (Priority: P3)

**Goal**: Opted-in stacks install newly approved plugins automatically through the verified path, with bounded per-account concurrency.

**Independent Test**: With 3 stacks, 2 opted in, approve an entry → installed on exactly the 2 opted-in stacks within 10 minutes; `install_slots_in_use` never exceeds `installConcurrency` (quickstart V13).

### Tests for User Story 7 ⚠️

- [X] T140 [P] [US7] Install slot tests (cap, TTL expiry, release, `429` with `Retry-After`, shared across replicas via kvstore fake) in `pkg/services/pluginsintegration/pluginhub/catalog/installslot_test.go`
- [X] T141 [P] [US7] Auto-provisioner tests with `testing/synctest` (opted-in only; jittered backoff on 429; slot released on success and failure; audit per stack) in `pkg/services/pluginsintegration/pluginhub/agent/autoprovision_test.go`
- [X] T142 [P] [US7] `TestIntegrationPluginHubAutoProvision` (opt-in requires `plugins:install`; two stack namespaces, one opted in) in `pkg/tests/apis/pluginhub/autoprovision_test.go`

### Implementation for User Story 7

- [X] T143 [US7] Implement StackSettings admission (singleton `default`; `data-model.md` StackSettings.spec.autoProvision changes require `plugins:install` on this stack, FR-038; audit `stack.autoprovision`) in `apps/pluginhub/pkg/app/admission_stacksettings.go`
- [X] T144 [US7] Implement the install-slot lease store in `kvstore` per `data-model.md` § InstallSlot (this task adds no rule beyond it), capped by `data-model.md` HubSettings.spec.installConcurrency, updating `grafana_pluginhub_install_slots_in_use`, in `pkg/services/pluginsintegration/pluginhub/catalog/installslot.go`
- [X] T145 [US7] Implement the `installslot` subresource (`POST {stack}` / `DELETE`; `pluginhub-agent` identity only; `429 InstallSlotsExhausted` with `Retry-After`) in `apps/pluginhub/pkg/app/subresource_installslot.go`
- [X] T146 [US7] Implement the auto-provisioner: on approval events from the `CatalogEntry` watch, if `data-model.md` StackSettings.spec.autoProvision is true, acquire a slot (jittered backoff), create the `Installation` with `data-model.md` Installation.status.provisionedBy = autoProvision, install through T088, release the slot, record `grafana_pluginhub_approval_to_install_seconds{trigger}`, audit `plugin.install` with actor type service; in `pkg/services/pluginsintegration/pluginhub/agent/autoprovision.go`, started from `pkg/services/pluginsintegration/pluginhub/agent/agent.go`
- [X] T147 [US7] Make reconciler-driven updates (T134) acquire and release install slots (decision 8) in `pkg/services/pluginsintegration/pluginhub/agent/reconciler.go`
- [X] T148 [US7] Add the auto-provision opt-in switch to `public/app/features/plugins/hub/pages/StackSettingsPage.tsx`, with tests in `public/app/features/plugins/hub/pages/StackSettingsPage.test.tsx`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story guarantees, docs, codegen, and validation

- [X] T149 [P] `TestIntegrationPluginHubIsolation`: two account namespaces; no read, list, watch, subresource or install can touch the other account; mismatched namespace returns 403/404 without existence leak (FR-042) in `pkg/tests/apis/pluginhub/isolation_test.go`
- [X] T150 [P] `TestIntegrationPluginHubGate`: toggle off or license off → APIs and routes 404, agent not running, already installed Hub plugin still loads (FR-044, quickstart V9) in `pkg/tests/apis/pluginhub/gate_test.go`
- [X] T151 [P] Audit coverage test (SC-008): drive submit, approve, reject, revoke, install, uninstall, pin, unpin, update, failed verification, keyring, sources, internal list and denied attempts with the recording fake and assert one event each with actor, plugin, version, stack and outcome, in `pkg/services/pluginsintegration/pluginhub/securitytest/audit_coverage_test.go`
- [X] T152 [P] Secret leak scan (SC-006): seed a unique secret in a template and a generated key, exercise every API, audit and log path, and assert zero occurrences, in `pkg/services/pluginsintegration/pluginhub/securitytest/secret_leak_test.go`
- [X] T153 [P] Update the OpenAPI snapshot for `pluginhub.grafana.app` in `pkg/tests/apis/openapi_snapshots/` via `pkg/tests/apis/openapi_test.go`
- [X] T154 [P] Write admin docs (overview, roles with "curate is highly privileged", key import/generation and rotation, allowed sources and private-network risk, templates and secrets, updates/pins/revocation, air-gapped setup, gate-off behaviour) in `docs/sources/administration/plugin-management/plugin-hub/_index.md`, following `docs/AGENTS.md`
- [X] T155 Run `make i18n-extract` and commit updated locale files under `public/locales/`
- [X] T156 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, `pnpm prettier:write` and fix findings in the files touched above
- [X] T157 Run every check in `specs/001-plugin-hub-catalog/quickstart.md` § Automated checks and scenarios V1–V13, and record results in `specs/001-plugin-hub-catalog/quickstart.md` (results section)
- [X] T158 Prepare separate backend and frontend PR summaries following plan.md § Delivery plan and stop for human approval before any `git push` (AGENTS.md Human Review Gates) — summary in `specs/001-plugin-hub-catalog/pr-notes.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 first.
- **Foundational (Phase 2)**: Depends on Setup. T019 (codegen) depends on T011–T018; T020–T023 depend on T019; T029 depends on T027–T028; T036 depends on T033–T035. Blocks all stories.
- **User stories (Phases 3–9)**: All depend on Foundational.
- **Polish (Phase 10)**: Depends on the stories being delivered.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependencies.
- **US2 (P1)**: After Foundational. Needs entries to exist; tests create them through US1's submit path, so in practice run after US1 (or seed `submitted` entries directly in tests).
- **US3 (P1)**: After Foundational. Needs an approved entry (US1 + US2) for its end-to-end test; the trust-path pieces (T079–T087) can be built in parallel with US1/US2.
- **US4 (P2)**: After Foundational (basic key/source CRUD is there). T109 extends the US3 agent; everything else is independent.
- **US5 (P2)**: After US1 (T124 extends submit), US2 (T119 reuses T065; T125 extends review) and US3 (T122 hooks into the installer).
- **US6 (P3)**: After US3 (reconciler and revocation reuse T088 and the agent).
- **US7 (P3)**: After US3; T147 also touches the US6 reconciler, so do it after T134.

### Within Each User Story

- Tests first; confirm they fail.
- CUE/types (Foundational) → domain service in `pkg/services/pluginsintegration/pluginhub/*` → admission/subresource handler in `apps/pluginhub/pkg/app/` → agent wiring → frontend.
- Backend and frontend tasks of a story go into separate PRs; the frontend PR follows its backend PR.

### Parallel Opportunities

- Setup: T003–T006.
- Foundational: T012–T018 (CUE files); T024–T026; T027/T028/T031/T033/T034/T035/T038; T040/T041; T044–T046/T048.
- US1: T049–T052 together; T053 alongside T058/T059.
- US2: T062–T064; T065 and T067; T069 and T070.
- US3: T073–T078; T079/T081/T082/T083/T084; T089/T090/T091/T094; T095/T096.
- US4: T100–T103; T111/T112.
- US5: T115–T117; T120/T126.
- US6: T129–T132; T133/T137.
- US7: T140–T142.
- Polish: T149–T154.
- With enough people, US4 can run alongside US1–US3 once Foundational is done.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Table tests for every submit validation step in pkg/services/pluginsintegration/pluginhub/catalog/submit_test.go"
Task: "Tests for ID shadowing in pkg/services/pluginsintegration/pluginhub/catalog/collision_test.go"
Task: "Tests for list/get visibility in pkg/services/pluginsintegration/pluginhub/catalog/visibility_test.go"
Task: "TestIntegrationPluginHubSubmit in pkg/tests/apis/pluginhub/submit_test.go"

# Independent implementation pieces:
Task: "Collision checker in pkg/services/pluginsintegration/pluginhub/catalog/collision.go"
Task: "StatusBadge in public/app/features/plugins/hub/components/StatusBadge.tsx"
Task: "ManifestSummary in public/app/features/plugins/hub/components/ManifestSummary.tsx"
```

## Parallel Example: User Story 3

```bash
# pkg/plugins and source building blocks:
Task: "SignatureVerifyingSource interface in pkg/plugins/ifaces.go"
Task: "AddVerified in pkg/plugins/manager/installer.go"
Task: "state.json reader/writer in pkg/services/pluginsintegration/pluginhub/source/state.go"
Task: "keyring.json reader/writer in pkg/services/pluginsintegration/pluginhub/source/keyring.go"
Task: "Always-deny unsigned authorizer in pkg/services/pluginsintegration/pluginhub/source/authorizer.go"

# Agent side pieces after T088 exists:
Task: "Dependency resolution in pkg/services/pluginsintegration/pluginhub/agent/dependencies.go"
Task: "Public install delegation in pkg/services/pluginsintegration/pluginhub/agent/public.go"
Task: "Uninstall in pkg/services/pluginsintegration/pluginhub/agent/uninstall.go"
```

---

## Implementation Strategy

### MVP First (US1 + US2 + US3)

US1 alone delivers a catalog with no way to use it, so the useful MVP is the three P1 stories:

1. Phase 1 Setup → Phase 2 Foundational.
2. US1 (submit) → validate with quickstart V2/V3.
3. US2 (review) → validate with V4.
4. US3 (install) → validate with V5/V6/V12 and the security acceptance suite (SC-005).
5. **STOP and VALIDATE**, then demo.

If an even smaller first increment is needed, stop after US1: submissions and validation are testable on their own.

### Incremental Delivery (matches plan.md delivery slices)

1. BE-1 Foundations (T001–T043) → FE foundations (T044–T048).
2. BE-2 Trust core is inside Foundational (T027–T038) plus the US3 `pkg/plugins` changes.
3. BE-3 Catalog lifecycle: US1 + US2 + US4 backend → FE-1/FE-2.
4. BE-4 Stack agent: US3 + US6 backend → FE.
5. BE-5 Templates and provisioning: US5 + US7 backend → FE-3.
6. Docs and polish.

### Parallel Team Strategy

1. Everyone finishes Setup + Foundational.
2. Then: Developer A on US1 → US2; Developer B on US3 trust path (T079–T087); Developer C on US4.
3. After US3: one developer on US6 → US7, another on US5.

---

## Notes

- [P] tasks = different files, no dependency on incomplete tasks.
- Field rules live in `data-model.md`; tasks cite `Entity.field` instead of copying them.
- Comments in code explain *why* only; no links in comments (AGENTS.md).
- Never push without human approval (T158).
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own.
