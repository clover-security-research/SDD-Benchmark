---

description: "Task list for Plugin Hub — Private Plugin Catalog & In-App Provisioning"
---

# Tasks: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Input**: Design documents from `/specs/001-plugin-hub-catalog/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R18), data-model.md, contracts/ (http-api, signing-and-verification, audit-events, configuration), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but the repository's binding guidance (`AGENTS.md` → Principles: "Write tests for new functionality") and plan gates G2, G8 and S1–S5 require them. The quickstart lists the suites that must exist. Go tests use `testing/synctest` instead of sleeps. Only DB-matrix API tests use the `TestIntegration*` prefix. Frontend tests follow the `frontend-testing-strategy` skill.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US8)
- `data-model.md Entity.field` citations point to the canonical field rules. Do not restate those rules in code comments. Implement them as written there.

## Path Conventions

This is a monorepo web application (see plan.md → Project Structure):

- App SDK app: `apps/pluginhub/` (own `go.mod`)
- App registration: `pkg/registry/apps/pluginhub/`
- Plugin system extensions: `pkg/plugins/`
- Instance-side Hub services: `pkg/services/pluginsintegration/pluginhub/`
- CLI: `pkg/cmd/grafana-cli/commands/`
- API integration tests: `pkg/tests/apis/pluginhub/`
- Frontend: `public/app/features/plugins/hub/`, `public/app/features/plugins/admin/`, `public/app/api/clients/pluginhub/v0alpha1/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration, and the empty app module.

- [X] T001 Add the `pluginHub` feature toggle to `pkg/services/featuremgmt/registry.go` (stage `FeatureStageExperimental`, owner `grafanaCatalogSquad`, `Expression: "false"`, generate LegacyGo and LegacyFrontend, per research.md R16), then run `make gen-feature-toggles` and commit the generated files
- [X] T002 [P] Add the `[plugin_hub]` section with keys `account_namespace`, `install_path`, `reconcile_interval`, `max_concurrent_installs`, `max_archive_bytes` and `air_gapped` to `conf/defaults.ini` and `conf/sample.ini`, using the exact defaults in contracts/configuration.md
- [X] T003 [P] Create `pkg/setting/setting_plugin_hub.go` with a `PluginHubSettings` struct on `setting.Cfg` that parses `[plugin_hub]` (expand `${paths.data}` in `install_path`, parse `reconcile_interval` as a duration, and reject `max_concurrent_installs < 1` and `max_archive_bytes < 1`), plus `pkg/setting/setting_plugin_hub_test.go` covering defaults and overrides
- [X] T004 Create the App SDK app skeleton `apps/pluginhub/` with `go.mod` (use the same `replace` directives as `apps/plugins/go.mod`), a `Makefile` that includes `../sdk.mk` and has a `generate` target, and `apps/pluginhub/kinds/manifest.cue` declaring group `pluginhub.grafana.app` and version `v0alpha1`. Then run `make update-workspace` so `go.work` includes the module
- [X] T005 [P] Create the frontend feature folder with `public/app/features/plugins/hub/routes.tsx` exporting `getPluginHubRoutes()` (empty route list, returns `[]` unless `config.featureToggles.pluginHub` is on) and wire it into `public/app/routes/routes.tsx` next to `getPluginCatalogRoutes`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Kinds, registration, permissions, namespace isolation, audit, metrics, and the security core (trust roots, strict extract, fetch guard, Hub source). Every story depends on this phase.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Kinds and codegen

- [X] T006 [P] Define the `CatalogEntry` kind in `apps/pluginhub/kinds/catalogentry.cue` with every field from data-model.md `CatalogEntry` (`spec.pluginId`, `spec.version`, `spec.signatureLevel`, `spec.source.kind`, `spec.source.url`, `spec.artifact.blobUid`, `spec.artifact.sha256`, `spec.artifact.sizeBytes`, `spec.manifest`, `spec.pluginType`, `spec.hasBackend`, `spec.requestedPermissions`, `spec.internal`, `spec.template`, `spec.submittedBy`, `status.phase`, `status.decidedBy`, `status.decidedAt`, `status.reason`, `status.template.secureFields`, `status.previousApproved`), the embedded `Manifest` (data-model.md `Manifest.plugin`, `Manifest.version`, `Manifest.signatureType`, `Manifest.keyId`, `Manifest.signedByOrg`, `Manifest.signedByOrgName`, `Manifest.rootUrls`, `Manifest.files`, `Manifest.assets`) and `Template` values (data-model.md `Template.type`, `Template.access`, `Template.url`, `Template.jsonData`, `Template.secure` as `common.InlineSecureValues`). Encode enum types, the `spec.pluginId` regex and max length, and the `status.reason` max length directly in CUE, and add the `pluginhub.grafana.app/plugin-id` and `pluginhub.grafana.app/phase` selectable labels
- [X] T007 [P] Define the `SigningKey` kind in `apps/pluginhub/kinds/signingkey.cue` with data-model.md `SigningKey.spec.keyId` (regex), `SigningKey.spec.publicKey`, `SigningKey.spec.state` (enum), `SigningKey.status.fingerprint`, `SigningKey.status.createdAt`, `SigningKey.status.stateChangedAt` and `SigningKey.status.stateChangedBy`
- [X] T008 [P] Define the `AllowedSource` kind in `apps/pluginhub/kinds/allowedsource.cue` with data-model.md `AllowedSource.spec.host`, `AllowedSource.spec.scheme` (enum `https` only), `AllowedSource.spec.pathPrefix`, `AllowedSource.spec.allowPrivateNetwork` (default `false`) and `AllowedSource.spec.description`
- [X] T009 [P] Define the `Installation` kind in `apps/pluginhub/kinds/installation.cue` with data-model.md `Installation.spec.pluginId`, `Installation.spec.version`, `Installation.spec.trigger` (enum), `Installation.spec.applyTemplate`, `Installation.spec.overwriteExisting` (default `false`), `Installation.status.state` (enum), `Installation.status.runningVersion`, `Installation.status.desiredVersion`, `Installation.status.updateAvailable`, `Installation.status.pinBroken`, `Installation.status.lastError` (code enum), `Installation.status.datasourceUid` and `Installation.status.approvedAt`
- [X] T010 [P] Define the `Pin` kind in `apps/pluginhub/kinds/pin.cue` with data-model.md `Pin.spec.pluginId`, `Pin.spec.version` and `Pin.spec.reason`
- [X] T011 [P] Define the `StackSettings` kind in `apps/pluginhub/kinds/stacksettings.cue` with data-model.md `StackSettings.spec.autoProvision`, `StackSettings.spec.autoProvisionTemplates` and `StackSettings.spec.datasourceOrgId`, using the defaults listed there
- [X] T012 Register all six kinds and the custom routes listed in contracts/http-api.md (`/submit`, `/catalog`, `catalogentries/{name}/review|approve|reject|revoke|artifact`) in `apps/pluginhub/kinds/manifest.cue`, then run `make gen-apps` to produce `apps/pluginhub/pkg/apis/pluginhub/v0alpha1/` and `apps/pluginhub/plugin/src/generated/` (depends on T006–T011)

### Registration, gating, permissions and isolation

- [X] T013 Create `apps/pluginhub/pkg/app/app.go` with the App SDK `app.Config` wiring (kinds, empty custom route handlers returning `501` for now, validator and mutator hooks) and a namespace guard that returns `403` for any request whose `{ns}` is not the configured account namespace (account kinds) or this instance's stack namespace (stack kinds), per data-model.md (namespace scoping) and FR-038
- [X] T014 Create `pkg/registry/apps/pluginhub/register.go` (`ProvideAppInstaller`, modelled on `pkg/registry/apps/plugins/register.go`) that registers the app only when `features.IsEnabledGlobally(featuremgmt.FlagPluginHub) && licensing.FeatureEnabled("pluginhub")` (FR-040), add it to `pkg/registry/apps/wireset.go`, and run `make gen-go`
- [X] T015 [P] Create `pkg/registry/apps/pluginhub/accesscontrol.go` declaring actions `pluginhub.entries:read`, `pluginhub.entries:submit`, `pluginhub.entries:curate`, `pluginhub.trust:write` and fixed roles `fixed:pluginhub:reader` (Viewer), `fixed:pluginhub:submitter` (no default grant), `fixed:pluginhub:curator` (Grafana Admin, description states that approval authorizes server-side code execution) and `fixed:pluginhub:trust-admin` (Grafana Admin), per research.md R10. `trust:write` must not be part of the curator role
- [X] T016 [P] Create `apps/pluginhub/pkg/app/authz.go` mapping each verb and route in contracts/http-api.md to its required action (stack kinds use the existing `plugins:install`), plus `apps/pluginhub/pkg/app/authz_test.go` with a table test over every row of the contract's permission columns
- [X] T017 [P] Add a license test stub for the `pluginhub` feature and a shared harness in `pkg/tests/apis/pluginhub/helpers_test.go` that starts Grafana with `pluginHub=true`, creates the `admin`, `author` (submitter role) and `viewer` users from quickstart.md, and exposes typed clients for the account and stack namespaces

### Audit and metrics

- [X] T018 [P] Define `AuditEvent` implementing `auditing.Sinkable` in `apps/pluginhub/pkg/audit/event.go` with exactly the fields in contracts/audit-events.md (no field that can hold secret values, `jsonData` values, archive contents, public key material or request bodies) and helpers `Emit(ctx, ev)` (uses `auditing.FromContext`) and `EmitBackground(ev)` (uses `auditing.DefaultLogger`) that also log through the `pluginhub` logger at info level, or warn for failures. Add `apps/pluginhub/pkg/audit/event_test.go` that marshals every action and asserts that no input secret value appears in the output (SC-006). This lives in the app module so both the app and `pkg/services/pluginsintegration/pluginhub/audit.go` can share it
- [X] T019 [P] Create `pkg/services/pluginsintegration/pluginhub/metrics.go` registering, once through an injected `prometheus.Registerer`, the five metrics with the label sets in research.md R15 (no `plugin_id` label), following `contribute/backend/instrumentation.md`, plus `metrics_test.go` asserting names, labels, and that registering twice fails

### Security core in `pkg/plugins` (backwards compatible, off for non-Hub sources)

- [X] T020 Create `pkg/plugins/manager/signature/trustroot.go` with a `TrustRootSelector` interface `KeyRetrieverFor(src plugins.PluginSource, sigType plugins.SignatureType) (plugins.KeyRetriever, error)` and a default implementation that returns the existing global retriever for every type. Change `Signature.Calculate`/`Verify` in `pkg/plugins/manager/signature/manifest.go` to resolve keys through the selector and to accept an optional "require root URLs" policy from the selector (research.md R3, R4)
- [X] T021 [P] Add tests to `pkg/plugins/manager/signature/trustroot_test.go` proving that existing `manifest_test.go` cases pass unchanged with the default selector, and that a non-Hub source never consults a non-default retriever
- [X] T022 [P] Add a `StrictExtract` option to `pkg/plugins/storage/fs.go` that implements every rule in contracts/signing-and-verification.md section 3 that applies during extraction (reject any symlink or symlink mode bit, absolute or rooted names including `\`, `C:` and `\\server`, `..` after cleaning, resolution outside the target checked with `os.Root`, total uncompressed size above a passed-in cap, more than 10,000 entries), and remove the target directory on any failure. Extend `pkg/plugins/storage/fs_test.go` with a case per rule, plus a test that the default extractor still allows contained symlinks
- [X] T023 [P] Create `pkg/plugins/repo/fetchguard/fetchguard.go` implementing contracts/signing-and-verification.md section 4 rules 1–3: a `Client` built for exactly one level from an allowlist of data-model.md `AllowedSource.spec.host`, `AllowedSource.spec.scheme`, `AllowedSource.spec.pathPrefix` and `AllowedSource.spec.allowPrivateNetwork` entries; exact host and port matching; `path.Clean` prefix matching; `CheckRedirect` re-checking every hop (max 5); a dialer `Control` hook that refuses the listed IP ranges after DNS resolution (including IPv4-mapped forms), allows private and loopback ranges only when the matched source has `allowPrivateNetwork`, and always refuses `169.254.169.254` and `fd00:ec2::254`; and proxy handling where the allowlist applies to the request URL and the proxy must itself be allowed. Return a typed `ErrSourceNotAllowed` carrying the host
- [X] T024 [P] Create `pkg/plugins/repo/fetchguard/fetchguard_test.go` with `httptest` servers covering a disallowed host, a disallowed redirect hop (assert the target listener receives no connection), more than 5 hops, `http` scheme, a path-prefix mismatch, loopback refused by default and allowed with `allowPrivateNetwork`, the metadata address refused even with `allowPrivateNetwork`, and a DNS name that resolves to a private IP (custom resolver)

### Instance-side Hub verification and source

- [X] T025 Create `pkg/services/pluginsintegration/pluginhub/accountkeys.go`, a `plugins.KeyRetriever` that reads `SigningKey` resources only from the configured account namespace, returns keys whose data-model.md `SigningKey.spec.state` is `active` or `retired`, and treats `revoked` and missing keys as not found. It falls back to `<install_path>/.keyring.json` (mode `0600`, active and retired entries only) when the Hub API is unavailable or the feature is disabled, per data-model.md "Cached keyring file" and research.md R16. Add `accountkeys_test.go`
- [X] T026 Create `pkg/services/pluginsintegration/pluginhub/trustroot.go`, the Hub `TrustRootSelector` that implements the trust root table in contracts/signing-and-verification.md section 2: for the Hub source, `grafana`/`commercial`/`community` → `keyretriever.Service` only, `private` → the account retriever (T025) only with non-empty `rootUrls` and an exact `app_url` match required, and `private-glob`/unsigned/unknown → refused; non-Hub sources → the default selector. Add `trustroot_test.go` covering every row, including "account key ID presented on a public level fails" and "Grafana key ID presented on the private level fails" (FR-018) (depends on T020, T025)
- [X] T027 Create `pkg/services/pluginsintegration/pluginhub/source.go`, a `plugins.PluginSource` (`plugins.ClassExternal`) over `[plugin_hub] install_path`, and register it in `pkg/services/pluginsintegration/pluginsources/pluginsources.go` whenever the directory exists, even when the toggle is off (FR-040, research.md R16)
- [X] T028 Add a Hub validation step to `pkg/services/pluginsintegration/pipeline/` that, for plugins from the Hub source, requires `SignatureStatusValid` and ignores `PluginsAllowUnsigned` / `allow_loading_unsigned_plugins` and the "internal" label (FR-020, research.md R5). Add a pipeline test that loads an unsigned Hub plugin whose ID is on the unsigned allowlist and asserts that it is refused
- [X] T029 Create `pkg/services/pluginsintegration/pluginhub/service.go` with the gating helper (`toggle && license`), Wire providers for the account retriever, the Hub selector, the Hub source, metrics and the fetch guard factory, add them to `pkg/server/wire.go`, and run `make gen-go`

### Frontend foundation

- [X] T030 [P] Generate the RTK Query client for `pluginhub.grafana.app/v0alpha1` into `public/app/api/clients/pluginhub/v0alpha1/` following the pattern of the other generated clients in `public/app/api/clients/` (OpenAPI from the app), and add the `pluginhub.grafana.app` snapshot to `pkg/tests/apis/openapi_snapshots/`
- [X] T031 [P] Add a `PluginHub` section to `packages/grafana-e2e-selectors/src/selectors/pages.ts` (versioned per the `add-e2e-selectors` skill) with selectors for the submit form, review queue, review detail, trust settings, install dialog, pin control and source badge

**Checkpoint**: The app is registered behind the toggle and license, permissions and isolation are enforced, and the trust roots, strict extract, fetch guard and Hub source are in place. User stories can start.

---

## Phase 3: User Story 1 - Submit a privately signed plugin to the account catalog (Priority: P1) 🎯 MVP

**Goal**: An author signs an internal plugin with the account key and submits it. A `submitted` entry with the verified manifest is created. It is not installable.

**Independent Test**: As `author`, submit a correctly signed archive. Confirm an entry exists with `status.phase=submitted`, the parsed manifest and `signatureLevel=private`, and that an `Installation` for it is refused with `entry_not_approved`. Each negative row in quickstart.md section 2 fails with its code and creates no entry.

### Tests for User Story 1

- [X] T032 [P] [US1] Create a shared test fixture package `pkg/plugins/manager/signature/signtest/signtest.go` that generates an OpenPGP key pair and builds signed v2 plugin archives (options for tamper, unlisted file, symlink, `../` entry, empty `rootUrls`, wrong key, custom ID and version, backend executable, extra assets), so the app, service and integration tests share one fixture
- [X] T033 [P] [US1] Write unit tests in `apps/pluginhub/pkg/app/submit_test.go` for every `400` code listed under "Submit" in contracts/http-api.md, `409 AlreadyExists` on duplicate ID and version, `403` without `pluginhub.entries:submit`, and assert that no blob and no entry remain after any failure
- [X] T034 [P] [US1] Write `TestIntegrationPluginHubSubmit` in `pkg/tests/apis/pluginhub/submit_test.go` covering quickstart.md section 2 end to end (success, every negative row, and a `viewer` who cannot see the `submitted` entry)
- [X] T035 [P] [US1] Write CLI tests in `pkg/cmd/grafana-cli/commands/sign_command_test.go` and `keygen_command_test.go` (key files and modes, `MANIFEST.txt` that `signature.Calculate` accepts with the generated public key, and exit 1 on missing `plugin.json`, a non-signing key, or empty or non-https root URLs)

### Implementation for User Story 1

- [X] T036 [P] [US1] Implement `grafana cli plugins keygen` in `pkg/cmd/grafana-cli/commands/keygen_command.go` and register it in `pkg/cmd/grafana-cli/commands/commands.go`, per contracts/signing-and-verification.md section 5 (private key file mode `0600`)
- [X] T037 [P] [US1] Implement `grafana cli plugins sign` in `pkg/cmd/grafana-cli/commands/sign_command.go` and register it in `commands.go`. It writes a v2 clearsigned `MANIFEST.txt` with `signatureType=private`, `keyId`, `rootUrls` and SHA-256 values for every file, per contracts/signing-and-verification.md section 5, with no shell execution (FR-024)
- [X] T038 [US1] Implement the submission verifier in `apps/pluginhub/pkg/app/verify.go`: strict extract (T022) into a temp dir capped by `max_archive_bytes`, then `signature.Calculate` with a selector that accepts only `active` account keys, then the checks for data-model.md `Manifest.keyId`, `Manifest.rootUrls` (non-empty), `Manifest.files`, `Manifest.assets` (each must pass the private fetch guard allowlist check, without fetching) and `CatalogEntry.spec.pluginId` / `CatalogEntry.spec.version` (must match both `plugin.json` and the manifest). Map each failure to its Hub code from contracts/http-api.md (`key_unknown` versus `key_not_active` for a retired key) and always remove the temp dir
- [X] T039 [US1] Implement the ID collision check in `apps/pluginhub/pkg/app/verify.go` per data-model.md `CatalogEntry.spec.pluginId` and the admission rule on core and public IDs: reject with `id_collision` when the ID is a core plugin ID or a grafana.com public plugin ID, unless an earlier `CatalogEntry` in this account already owns it. In air-gapped mode, check core IDs only (FR-041)
- [X] T040 [US1] Implement manifest summary extraction in `apps/pluginhub/pkg/app/verify.go` that fills data-model.md `CatalogEntry.spec.manifest`, `CatalogEntry.spec.signatureLevel` (from the verified manifest only, never from client input), `CatalogEntry.spec.pluginType`, `CatalogEntry.spec.hasBackend` and `CatalogEntry.spec.requestedPermissions` from `plugin.json` and the archive
- [X] T041 [US1] Implement `POST /submit` in `apps/pluginhub/pkg/app/submit.go`: multipart `archive` or `url` (the URL is fetched once through the private fetch guard and recorded only as data-model.md `CatalogEntry.spec.source.url`; `CatalogEntry.spec.source.kind` is `upload` or `url`, never `public`), run the verifier, store the archive with unified storage `PutResourceBlob` and set `CatalogEntry.spec.artifact.blobUid`, `CatalogEntry.spec.artifact.sha256` and `CatalogEntry.spec.artifact.sizeBytes`, set `CatalogEntry.spec.submittedBy` from the caller identity, create the entry with the deterministic name from data-model.md (so duplicates return `409 AlreadyExists`) and `status.phase=submitted`, enforce the per-account concurrency limit for URL fetches (`429`), emit audit `submit` (success and failure), and increment `grafana_pluginhub_entries_submitted_total{level}`. Delete the blob if entry creation fails
- [X] T042 [US1] Implement create and update admission in `apps/pluginhub/pkg/app/validation.go` for `CatalogEntry`: reject generic `create` (only `/submit` may create, through a service identity), enforce the update immutability rules in data-model.md "Validation (admission, on update)" for `CatalogEntry.spec.artifact`, `CatalogEntry.spec.manifest`, `CatalogEntry.spec.submittedBy` and `CatalogEntry.spec.signatureLevel`, reject client writes to `status`, allow the submitter to update `spec` only in phase `submitted`, and allow `CatalogEntry.spec.internal` to change only with `pluginhub.trust:write`. Add `validation_test.go`
- [X] T043 [US1] Implement the visibility storage wrapper in `apps/pluginhub/pkg/app/visibility.go` (pattern: `apps/plugins/pkg/app/storage_wrapper.go`) that filters list, get and watch so data-model.md `CatalogEntry.status.phase` `submitted` and `rejected` entries are visible only to the user whose UID equals `CatalogEntry.spec.submittedBy` `uid` and to holders of `pluginhub.entries:curate` (FR-007). Return `404` (not `403`) for hidden entries on get. Add `visibility_test.go`
- [X] T044 [US1] Implement `DELETE /catalogentries/{name}` rules in `apps/pluginhub/pkg/app/validation.go`: allowed only with `pluginhub.entries:curate` and only in phase `submitted` or `rejected`, and delete the artifact blob as well
- [X] T045 [P] [US1] Build `public/app/features/plugins/hub/pages/SubmitPage.tsx` (archive upload or https URL, error code → translated message mapping, submitted entry summary on success) using the generated client, `useStyles2` and `t()`, register it at `/plugins/hub/submit` in `routes.tsx` behind `pluginhub.entries:submit`, and add `SubmitPage.test.tsx` covering success and each error code
- [X] T046 [P] [US1] Build `public/app/features/plugins/hub/pages/MySubmissionsPage.tsx` listing the current user's entries with phase and, for `rejected`, the reason (data-model.md `CatalogEntry.status.reason`), registered at `/plugins/hub/submissions`, with `MySubmissionsPage.test.tsx`

**Checkpoint**: Authors can sign and submit. Entries are verified, stored immutably and hidden from non-curators.

---

## Phase 4: User Story 2 - Review and approve a submission (Priority: P1)

**Goal**: A curator (not the submitter) reviews a submission with every review element and approves, rejects or revokes it.

**Independent Test**: With one `submitted` entry and a different curator, `GET …/review` returns every element in contracts/http-api.md "Review", approve sets `approved` with `decidedBy` and emits audit `approve`, the submitter's own approve returns `403 self_approval`, and `viewer` sees the entry only after approval.

### Tests for User Story 2

- [X] T047 [P] [US2] Write unit tests in `apps/pluginhub/pkg/app/lifecycle_test.go` for the full transition table in data-model.md (every allowed and every disallowed transition → `409 invalid_transition`), self-approval `403` even with curate, missing reason `400` for reject and revoke, a reason over the length limit, and audit and metric emission per transition
- [X] T048 [P] [US2] Write unit tests in `apps/pluginhub/pkg/app/review_test.go` for `serverSideExecutionNotice` (backend, executable mode bit, non-read-only permission, and none), the file, permission and template diffs, `diff=null` without a previous approved version, and an assertion that a known secret value never appears in the marshalled response
- [X] T049 [P] [US2] Write `TestIntegrationPluginHubReview` in `pkg/tests/apis/pluginhub/review_test.go` covering quickstart.md section 3

### Implementation for User Story 2

- [X] T050 [US2] Implement `approve`, `reject` and `revoke` in `apps/pluginhub/pkg/app/lifecycle.go`: require `pluginhub.entries:curate`, enforce the data-model.md `CatalogEntry.status.phase` transition table, compare the caller UID with `CatalogEntry.spec.submittedBy` `uid` on approve (`403 self_approval`), require `CatalogEntry.status.reason` for reject and revoke, write `CatalogEntry.status.decidedBy` and `CatalogEntry.status.decidedAt` through the status subresource with the service identity, update the `pluginhub.grafana.app/phase` label, emit audit (`approve`, `reject`, `revoke`), and increment `grafana_pluginhub_entry_decisions_total{decision}`
- [X] T051 [US2] Compute data-model.md `CatalogEntry.status.previousApproved` in `apps/pluginhub/pkg/app/lifecycle.go` when an entry is submitted and when any entry with the same `pluginId` is approved or revoked: the latest `approved` entry with a lower semver (use `pkg/plugins/repo/version.go`)
- [X] T052 [US2] Implement `GET /catalogentries/{name}/review` in `apps/pluginhub/pkg/app/review.go` with the exact response shape in contracts/http-api.md "Review": allowed for curators and, read-only, for the submitter. Build the file list from data-model.md `Manifest.files`, compute `serverSideExecutionNotice` from `CatalogEntry.spec.hasBackend` and `CatalogEntry.spec.requestedPermissions`, and diff against `CatalogEntry.status.previousApproved` (files added, removed and changed; permissions added and removed). Template fields are added in US6 (T087); until then `template` is omitted
- [X] T053 [P] [US2] Build `public/app/features/plugins/hub/pages/ReviewQueuePage.tsx` (submitted entries, filterable by plugin ID) at `/plugins/hub/review`, behind `pluginhub.entries:curate`, with `ReviewQueuePage.test.tsx`
- [X] T054 [P] [US2] Build `public/app/features/plugins/hub/components/ServerSideNotice.tsx` (prominent `Alert` explaining that approval allows server-side code execution, FR-037) and `public/app/features/plugins/hub/components/VersionDiff.tsx` (file and permission diff rendered as plain text, never as HTML), with tests
- [X] T055 [US2] Build `public/app/features/plugins/hub/pages/ReviewDetailPage.tsx` at `/plugins/hub/review/:name` showing the manifest summary, file list, plugin type, backend flag, requested permissions, `ServerSideNotice`, `VersionDiff`, and approve, reject (reason required) and revoke (reason required) actions. Hide approve when the viewer is the submitter, and surface `self_approval` errors. Add `ReviewDetailPage.test.tsx` (depends on T053, T054)

**Checkpoint**: Submissions can be governed. Approved entries become visible to every account member.

---

## Phase 5: User Story 3 - Install an approved plugin on a stack (Priority: P1)

**Goal**: A stack admin installs an approved private entry in one action. The artifact is fetched, strictly extracted, verified against the correct trust root before the swap, and loaded.

**Independent Test**: Install an approved entry and confirm `status.state=loaded` and that the plugin is usable. Then confirm a tampered archive, a disallowed host or redirect, a root URL mismatch, a non-approved entry and a caller without `plugins:install` are each refused, with nothing loaded and no staging directory left.

### Tests for User Story 3

- [X] T056 [P] [US3] Write unit tests in `pkg/services/pluginsintegration/pluginhub/installer_test.go` for each failure in contracts/signing-and-verification.md section 3 (assert the staging dir is gone and the previous version is still loaded), SHA-256 mismatch against `X-Pluginhub-Sha256`, wrong ID or version, wrong level, `root_url_mismatch`, and a successful fresh install and a successful replace
- [X] T057 [P] [US3] Write unit tests in `apps/pluginhub/pkg/app/installation_validation_test.go` for `entry_not_approved` (submitted, rejected, revoked, missing), `conflict_existing` with and without `overwriteExisting`, and `403` without `plugins:install`
- [X] T058 [P] [US3] Write `TestIntegrationPluginHubInstall` in `pkg/tests/apis/pluginhub/install_test.go` covering quickstart.md section 4 (use the test hook for the tampered blob, and a local listener to prove no request reaches `169.254.169.254`)

### Implementation for User Story 3

- [X] T059 [US3] Implement `GET /catalogentries/{name}/artifact` in `apps/pluginhub/pkg/app/artifact.go`: callers are the reconciler service identity or `plugins:install` in a stack of this account; `404` unless data-model.md `CatalogEntry.status.phase` is `approved`; stream the blob with `X-Pluginhub-Sha256` from `CatalogEntry.spec.artifact.sha256`; and a per-account semaphore of `max_concurrent_installs` that returns `429` with `Retry-After` when full (FR-016)
- [X] T060 [US3] Implement `Installation` admission in `apps/pluginhub/pkg/app/validation.go`: require `plugins:install` in the stack; reject with `400 entry_not_approved` unless the entry for data-model.md `Installation.spec.pluginId` and `Installation.spec.version` is `approved`; return `409 conflict_existing` when a non-Hub copy of the plugin ID is installed and `Installation.spec.overwriteExisting` is false; and default `Installation.spec.trigger` to `manual` for user requests (only the auto-provisioning service identity may set `auto`)
- [X] T061 [US3] Implement the verify-before-swap installer in `pkg/services/pluginsintegration/pluginhub/installer.go` per research.md R6 and contracts/signing-and-verification.md section 3: download through the private fetch guard client (the in-process artifact endpoint, T059) and compare SHA-256, strict extract into `.<id>.hub-staging-<random>` under `install_path`, run `Signature.Calculate` with the Hub selector (T026) and require `Valid`, the expected ID and version (hard failure) and the expected level, then reuse the existing `replace()` swap from `pkg/plugins/manager/installer.go` and load. On any failure, `os.RemoveAll(staging)`, keep the previous version, and return an error mapped to a data-model.md `Installation.status.lastError` code
- [X] T062 [US3] Implement the first reconciler loop in `pkg/services/pluginsintegration/pluginhub/reconciler.go` as a `registry.BackgroundService` (disabled unless toggle and license are on) with an informer watch on `Installation` in the stack namespace, an injectable clock, and periodic resync every `reconcile_interval` ±20% jitter. For each `Installation` it installs the requested version, handles `DELETE` as uninstall (emit audit `uninstall`), and writes data-model.md `Installation.status.state`, `Installation.status.runningVersion`, `Installation.status.lastError` and `Installation.status.approvedAt` (copied from the entry's `CatalogEntry.status.decidedAt`), following the `Installation` state machine in data-model.md. Status writes happen only on the replica that holds `serverlock` `pluginhub-status-<stack>`, while every replica converges its own disk. Emit audit `install` or `verification_failure` and increment `grafana_pluginhub_installs_total{trigger,outcome}`. Use `testing/synctest` in `reconciler_test.go`
- [X] T063 [US3] Implement asset prefetch in `pkg/services/pluginsintegration/pluginhub/installer.go`: only after the entry is `approved` and the plugin has verified on this stack, fetch each data-model.md `Manifest.assets` URL through the private fetch guard. A refused fetch produces `fetch_refused` and audit `verification_failure` with reason `source_not_allowed` (contracts/signing-and-verification.md section 4 rules 4–5, FR-013)
- [X] T064 [US3] Exclude Hub-managed plugin IDs (any ID with an `Installation` in this stack) from auto-update in `pkg/services/updatemanager/plugins.go` so the two updaters do not fight (research.md R11), with a test in `pkg/services/updatemanager/plugins_test.go`
- [X] T065 [P] [US3] Build `public/app/features/plugins/hub/components/InstallDialog.tsx` (version picker, warning and explicit `overwriteExisting` confirmation when a non-Hub copy exists, progress from `Installation.status.state`, and an error message per `lastError.code`), with `InstallDialog.test.tsx`
- [X] T066 [US3] Wire the Hub install path into `public/app/features/plugins/admin/pages/PluginDetails.tsx`: for private entries, the install button opens `InstallDialog` and creates an `Installation` through the generated client. Public entries keep the existing `POST /api/plugins/{id}/install` path. Show the install button only with `plugins:install`. Extend `PluginDetails.test.tsx` (depends on T065)

**Checkpoint**: The P1 lifecycle (submit → review → approve → install) works end to end. This is the MVP.

---

## Phase 6: User Story 4 - Manage the account signing key and trust settings (Priority: P2)

**Goal**: Account admins (and only they) add, retire and revoke keys and manage additional allowed hosts. Revocation unloads affected plugins within one cycle.

**Independent Test**: As `admin`, register a key, sign and install a plugin with it, then revoke the key. Confirm that the plugin unloads within one cycle with `lastError.code=key_revoked`, that new submissions with that key fail, and that `author` and a curator without `trust:write` get `403` on any keyring or allowed-source write.

### Tests for User Story 4

- [X] T067 [P] [US4] Write unit tests in `apps/pluginhub/pkg/app/signingkey_validation_test.go` (private key block rejected, more than one primary key or a key that cannot sign rejected, a Grafana public key ID rejected, every allowed and disallowed state transition, `409` on delete while a non-revoked entry references the key) and `allowedsource_validation_test.go` (wildcards, non-https, invalid hosts)
- [X] T068 [P] [US4] Write `TestIntegrationPluginHubKeyring` in `pkg/tests/apis/pluginhub/keyring_test.go` covering quickstart.md section 1 and section 5 step 5 (revoked key → unloaded within one cycle; retired key → existing installs keep verifying but new submissions fail with `key_not_active`), plus an emptied keyring

### Implementation for User Story 4

- [X] T069 [US4] Implement `SigningKey` admission in `apps/pluginhub/pkg/app/validation.go`: write requires `pluginhub.trust:write` and read requires curate or `trust:write`; validate data-model.md `SigningKey.spec.keyId` (uniqueness, and no collision with a known Grafana public key ID from `keyretriever`), `SigningKey.spec.publicKey` (parse with `ProtonMail/go-crypto/openpgp`, reject any private key material, require exactly one signing-capable primary key) and `SigningKey.spec.state` (allowed transitions only, `revoked` is terminal); set `SigningKey.status.fingerprint`, `SigningKey.status.createdAt`, `SigningKey.status.stateChangedAt` and `SigningKey.status.stateChangedBy` server-side; block delete with `409` while any non-revoked `CatalogEntry` has that `keyId`; and emit audit `keyring_change` with `keyId` and `state` only
- [X] T070 [US4] Implement `AllowedSource` admission in `apps/pluginhub/pkg/app/validation.go`: write requires `pluginhub.trust:write`; validate data-model.md `AllowedSource.spec.host` (hostname with optional port, no wildcards), `AllowedSource.spec.scheme` and `AllowedSource.spec.pathPrefix`; only `trust:write` may set `AllowedSource.spec.allowPrivateNetwork`; and emit audit `allowed_sources_change` with `host`
- [X] T071 [US4] Make the private fetch guard factory in `pkg/services/pluginsintegration/pluginhub/service.go` (and the copy used by `/submit` in the app) rebuild its allowlist from an informer on `AllowedSource` in the account namespace, so changes apply without a restart
- [X] T072 [US4] Extend `pkg/services/pluginsintegration/pluginhub/reconciler.go` to watch `SigningKey` and, on every event and every resync, re-run verification on every loaded Hub plugin against the current keyring; unload any that fail, set `Installation.status.state=unloaded` with `Installation.status.lastError` code `key_revoked` (data-model.md), notify stack admins, and emit audit `verification_failure` (FR-022, contracts/signing-and-verification.md section 6). Also rewrite `.keyring.json` without revoked keys on each cycle (data-model.md "Cached keyring file")
- [X] T073 [US4] Add a stack admin notification helper in `pkg/services/pluginsintegration/pluginhub/notify.go` used for key revocation, entry revocation and broken pins. It logs at warn level, increments a bounded `reason` label on the installs metric outcome `error`, and records the condition on the `Installation` status so the UI can show a banner. Reuse it from T072, T079 and T081
- [X] T074 [US4] Implement the "internal" label toggle: `PATCH` of data-model.md `CatalogEntry.spec.internal` only with `pluginhub.trust:write` (already enforced in T042). Add a UI switch in `ReviewDetailPage.tsx` visible only with `trust:write`, and assert in `trustroot_test.go` that the label has no effect on verification
- [X] T075 [P] [US4] Build `public/app/features/plugins/hub/pages/TrustSettingsPage.tsx` at `/plugins/hub/trust` behind `pluginhub.trust:write`: a key list with age (from `status.createdAt`), state and fingerprint, add key (paste the public key; show the admission error when a private key is pasted), retire and revoke with confirmation, and allowed sources add and remove, including a separate confirmation for `allowPrivateNetwork`. Add `TrustSettingsPage.test.tsx`

**Checkpoint**: Trust is fully admin-managed and revocation is enforced.

---

## Phase 7: User Story 5 - Keep plugins up to date, with per-stack pinning (Priority: P2)

**Goal**: Unpinned installations follow the latest approved version within their major version. Pins hold a stack on a version. Revocation handling works for pinned and unpinned copies.

**Independent Test**: Install 1.0.0 on two stacks and pin one. Approve 1.1.0: the unpinned stack runs 1.1.0 within one cycle, and the pinned stack stays on 1.0.0 with `updateAvailable=1.1.0`. Approve 2.0.0: no automatic upgrade. Revoke 1.0.0: the pinned stack unloads with `pinBroken=true`.

### Tests for User Story 5

- [X] T076 [P] [US5] Write `testing/synctest` reconciler tests in `pkg/services/pluginsintegration/pluginhub/reconciler_versions_test.go` for: desired version selection within a major version, two quick approvals converging on the highest (no flapping), a pin holding the version with `updateAvailable` set, a major version boundary holding the version with `updateAvailable` set, an explicit `spec.version` major upgrade, an update whose verification fails keeping the previous version running, a revoked unpinned version moving to the latest eligible one or unloading, and a revoked pinned version unloading with `pinBroken=true`
- [X] T077 [P] [US5] Write `TestIntegrationPluginHubPinning` in `pkg/tests/apis/pluginhub/pinning_test.go` covering quickstart.md section 5 steps 1–4, plus audit `pin` and `unpin` with actor, plugin, version and stack

### Implementation for User Story 5

- [X] T078 [US5] Implement `Pin` admission in `apps/pluginhub/pkg/app/validation.go`: require `plugins:install` in the stack, require data-model.md `Pin.spec.version` to reference an existing `approved` `CatalogEntry` for `Pin.spec.pluginId` at creation time (`400 entry_not_approved` otherwise), and emit audit `pin` on create and `unpin` on delete with actor, plugin, version and stack
- [X] T079 [US5] Implement desired version computation in `pkg/services/pluginsintegration/pluginhub/reconciler.go` per research.md R11: add watches on `CatalogEntry` (account namespace) and `Pin`; compute data-model.md `Installation.status.desiredVersion` from a full snapshot of eligible versions (approved, not revoked, same major version as the installed version, via `pkg/plugins/repo/version.go`) or from the pin; set `Installation.status.updateAvailable` when a pin or major version boundary holds back a newer approved version; never change a pinned installation except to unload it when the pinned version is revoked (set `Installation.status.pinBroken`); unload copies of a revoked version and move unpinned copies to the latest eligible version, if any (FR-029, FR-030); and treat a user change of `Installation.spec.version` across a major version as the explicit upgrade (FR-026). Emit audit `update` and increment `grafana_pluginhub_installs_total{trigger="update"}`. Notify via T073
- [X] T080 [US5] Record update lag in `pkg/services/pluginsintegration/pluginhub/reconciler.go`: when a version reaches `loaded`, observe `grafana_pluginhub_update_lag_seconds` as now minus data-model.md `Installation.status.approvedAt`, and refresh the `grafana_pluginhub_installations{pinned}` gauge after each cycle
- [X] T081 [US5] Back off with jitter on `429` from the artifact endpoint in `pkg/services/pluginsintegration/pluginhub/reconciler.go` (honor `Retry-After`, set `lastError.code=rate_limited`), with a `testing/synctest` case in `reconciler_versions_test.go`
- [X] T082 [P] [US5] Build `public/app/features/plugins/hub/components/PinControl.tsx` (pin to the running version with an optional reason, unpin, "update available" badge, "pin broken" warning, and an explicit "upgrade to major version" action that patches `spec.version` after confirmation), and render it in `public/app/features/plugins/admin/pages/PluginDetails.tsx` for Hub-installed plugins. Add `PinControl.test.tsx`

**Checkpoint**: Fleet updates and change control work, and revocation is applied safely.

---

## Phase 8: User Story 6 - Install a data-source plugin pre-configured (Priority: P3)

**Goal**: Entries can carry a shared data-source template. Secrets stay in the secrets service and are never returned. Installing with explicit confirmation creates a ready data source server-side.

**Independent Test**: Submit an entry with `jsonData.tlsAuth=true` and `secure.password=s3cr3t`. `grep s3cr3t` finds nothing in any captured response, audit output or server log. Installing with `applyTemplate=true` without the confirmation header fails with `template_not_confirmed`. With the header, a data source is created with `secureJsonFields.password=true`. Declining creates no data source.

### Tests for User Story 6

- [X] T083 [P] [US6] Write unit tests in `apps/pluginhub/pkg/app/template_test.go` for template validation (wrong `type`, non-datasource entry, each secret-like `jsonData` key name → `secret_in_jsondata`), `status.template.secureFields` computation, and the template diff (field changes, secure fields added, removed and changed, with no values in the output)
- [X] T084 [P] [US6] Write unit tests in `pkg/services/pluginsintegration/pluginhub/templates_test.go` (data source created in `datasourceOrgId` with encrypted secrets, plaintext never logged, applied only once, `datasourceUid` recorded, and no data source when `applyTemplate=false`)
- [X] T085 [P] [US6] Write `TestIntegrationPluginHubTemplates` in `pkg/tests/apis/pluginhub/templates_test.go` covering quickstart.md section 6. Capture every response for `viewer`, the curator review, the catalog list, the audit sink output and the server log, and assert that the secret value appears in none of them (SC-006)

### Implementation for User Story 6

- [X] T086 [US6] Accept the optional `template` part in `POST /submit` (`apps/pluginhub/pkg/app/submit.go`) and validate it in `apps/pluginhub/pkg/app/template.go` against data-model.md `CatalogEntry.spec.template`, `Template.type`, `Template.access`, `Template.url`, `Template.jsonData` (secret-like key heuristic → `secret_in_jsondata`) and `Template.secure` (written through the secrets service as `common.InlineSecureValues`, so reads return names and references only). Compute data-model.md `CatalogEntry.status.template.secureFields`. Extend the update admission (T042) so the template is immutable after approval
- [X] T087 [US6] Add the `template` block (non-secret values plus `secureFields`) and the template diff (`changed`, `secureFieldsAdded`, `secureFieldsRemoved`, and `secureFieldsChanged` from the secure value version only) to the review response in `apps/pluginhub/pkg/app/review.go`, matching the shape in contracts/http-api.md "Review" (FR-035)
- [X] T088 [US6] Require header `X-Pluginhub-Template-Confirmed: true` when data-model.md `Installation.spec.applyTemplate` is true, in the `Installation` admission in `apps/pluginhub/pkg/app/validation.go` (`400 template_not_confirmed` otherwise, FR-033). Only the auto-provisioning service identity is exempt, and only when the stack has `StackSettings.spec.autoProvisionTemplates` set (data-model.md)
- [X] T089 [US6] Implement `pkg/services/pluginsintegration/pluginhub/templates.go`: after a successful first install with `applyTemplate=true`, decrypt the template secure values as the Hub service identity (register it as the only allowed decrypter), create the data source through the datasources service in org data-model.md `StackSettings.spec.datasourceOrgId` with `secureJsonData` encrypted at rest, drop the plaintext, and set data-model.md `Installation.status.datasourceUid`. Apply once only, and call it from the reconciler (T062) (FR-034, research.md R12)
- [X] T090 [P] [US6] Build `public/app/features/plugins/hub/components/TemplatePreview.tsx` (non-secret values in full, secret fields by name with "configured" or "not configured", never a value), use it in `InstallDialog.tsx` with explicit "Apply configuration" and "Install without configuration" choices (send the confirmation header only after "Apply"), and in `ReviewDetailPage.tsx` together with the template part of `VersionDiff.tsx`. Add `TemplatePreview.test.tsx` and extend `InstallDialog.test.tsx`

**Checkpoint**: Turnkey data-source installs work with zero secret exposure.

---

## Phase 9: User Story 7 - One catalog that includes public plugins (Priority: P3)

**Goal**: A single catalog lists approved private entries and public grafana.com plugins, each labelled with its source and level. Air-gapped mode never contacts public endpoints.

**Independent Test**: With `air_gapped=false`, `GET …/catalog?source=all` returns both kinds with `source` and `signatureLevel`. With `air_gapped=true`, an integration test whose transport fails on any `grafana.com` host passes and only private items are returned.

### Tests for User Story 7

- [X] T091 [P] [US7] Write unit tests in `apps/pluginhub/pkg/app/catalog_test.go` for merging (latest approved version per `pluginId` plus `versions`, revoked and non-visible entries excluded, `query`, `type` and `source` filters), the absence of any download URL in the response, and the air-gapped mode making zero public calls
- [X] T092 [P] [US7] Write `TestIntegrationPluginHubCatalog` in `pkg/tests/apis/pluginhub/catalog_test.go` covering quickstart.md section 7, with an `http.RoundTripper` that fails the test on any `grafana.com` host when `air_gapped=true`

### Implementation for User Story 7

- [X] T093 [US7] Implement `GET /catalog` in `apps/pluginhub/pkg/app/catalog.go` with the item shape in contracts/http-api.md "Unified catalog view": private items from visible `CatalogEntry` resources (data-model.md `CatalogEntry.spec.internal` shown as `internal`, and `hasTemplate` from `CatalogEntry.spec.template`), merged with public plugins from the existing grafana.com listing through the public fetch guard, only when `air_gapped=false`. Never include or accept a download URL (FR-009)
- [X] T094 [US7] Enforce air-gapped mode across Hub code paths: in `pkg/services/pluginsintegration/pluginhub/service.go`, make the public fetch guard factory return a client that refuses every request when `air_gapped=true`, have the dynamic key retriever fall back to static keys, and disable Hub usage telemetry (FR-041, research.md R13)
- [X] T095 [US7] Verify that public installs through the existing `POST /api/plugins/{id}/install` path use only Grafana keys and never the account keyring (US3-AS5). Add a test in `pkg/services/pluginsintegration/pluginhub/trustroot_test.go` that installs a public-level plugin into a non-Hub source while an account key with the same `keyId` exists, and asserts that the account key is never consulted
- [X] T096 [P] [US7] Build `public/app/features/plugins/hub/components/SourceBadge.tsx` (source `private`/`public`, signature level, and an "internal" tag) and use it in `public/app/features/plugins/admin/pages/Browse.tsx` and `PluginDetails.tsx`. When `pluginHub` is on, Browse reads from `GET /catalog` and hides public items when the response marks the deployment as air-gapped. Add `SourceBadge.test.tsx` and extend `Browse.test.tsx`

**Checkpoint**: One catalog, clearly labelled, and fully offline when air-gapped.

---

## Phase 10: User Story 8 - Auto-provision approved plugins across opted-in stacks (Priority: P3)

**Goal**: When an entry is approved, it is installed on every opted-in stack, with the same verification, and templates are applied only where the stack has also opted in.

**Independent Test**: Opt in two of three stacks, approve an entry, and confirm `Installation`s with `trigger=auto` exist on exactly those two stacks and reach `loaded` within the target time.

### Tests for User Story 8

- [X] T097 [P] [US8] Write unit tests in `apps/pluginhub/pkg/app/autoprovision_test.go`: only opted-in stacks get an `Installation`, `applyTemplate` follows `autoProvisionTemplates`, an existing `Installation` is not overwritten, a non-Hub copy results in no overwrite, and installs stay within the concurrency limit
- [X] T098 [P] [US8] Write `TestIntegrationPluginHubAutoProvision` in `pkg/tests/apis/pluginhub/autoprovision_test.go` covering quickstart.md section 8 with three stack namespaces

### Implementation for User Story 8

- [X] T099 [US8] Implement `StackSettings` admission in `apps/pluginhub/pkg/app/validation.go`: the only allowed name is `default`, `PUT` requires `plugins:install` in the stack, and the defaults for data-model.md `StackSettings.spec.autoProvision`, `StackSettings.spec.autoProvisionTemplates` and `StackSettings.spec.datasourceOrgId` are applied by a mutator
- [X] T100 [US8] Implement `apps/pluginhub/pkg/app/autoprovision.go`, triggered by a successful approve (T050): for every stack namespace in the account whose `StackSettings.spec.autoProvision` is true, create an `Installation` as the auto-provisioning service identity with data-model.md `Installation.spec.trigger=auto` and `Installation.spec.applyTemplate` set to the stack's `StackSettings.spec.autoProvisionTemplates`. Skip stacks that already have an `Installation` for the plugin ID. Installs then go through the normal reconciler and verification path
- [X] T101 [P] [US8] Add an auto-provisioning section to `public/app/features/plugins/hub/pages/TrustSettingsPage.tsx`, or a new `StackSettingsPage.tsx` at `/plugins/hub/stack` behind `plugins:install`, with toggles for `autoProvision` and `autoProvisionTemplates` (the second is disabled unless the first is on). Add a test

**Checkpoint**: Fleet rollout is automatic for opted-in stacks.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Toggle-off behavior, E2E, docs, codegen and the security acceptance pass.

- [X] T102 Write `TestIntegrationPluginHubToggleOff` in `pkg/tests/apis/pluginhub/toggleoff_test.go` covering quickstart.md section 9 (routes return `404`, installed Hub plugins load from the cached keyring, and a plugin whose key was revoked before shutdown does not load) (FR-040)
- [X] T103 [P] Write the cross-account isolation test `TestIntegrationPluginHubIsolation` in `pkg/tests/apis/pluginhub/isolation_test.go`: reads, installs, artifact downloads and key lookups against another account namespace return `403` with no data (FR-038, edge case "Cross-account access")
- [X] T104 [P] Write the E2E test `e2e-playwright/plugin-hub/plugin-hub.spec.ts` covering submit → review → approve → install → pin, using the selectors from T031
- [X] T105 [P] Write the docs under `docs/sources/administration/plugin-management/plugin-hub/` (`_index.md`, `sign-internal-plugins.md` covering `keygen` and `sign` as the documented replacement for the unsigned allowlist per FR-024, `curate.md` stating that approval is a privileged action per FR-037, `trust-settings.md`, `configuration.md` mirroring contracts/configuration.md), following `docs/AGENTS.md`, and link them from `docs/sources/administration/plugin-management/plugin-sign.md`
- [X] T106 [P] Run `make i18n-extract` and commit the updated `public/locales/en-US/grafana.json`
- [X] T107 [P] Regenerate and commit all generated artifacts: `make gen-apps`, `make gen-go`, `make gen-feature-toggles`, the OpenAPI snapshot in `pkg/tests/apis/openapi_snapshots/`, and the RTK Query client in `public/app/api/clients/pluginhub/v0alpha1/`. Confirm `git status` shows no further changes after a second run
- [X] T108 Run the security acceptance pass from quickstart.md "Automated checks" and its negative tables, and confirm 100% refusal for SC-005 and SC-007 and zero secret matches for SC-006. Record the results in `specs/001-plugin-hub-catalog/checklists/security-acceptance.md` as input to the pre-GA AppSec review
- [X] T109 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and `pnpm prettier:write`, and fix any findings in the touched files
- [X] T110 Run every manual scenario in quickstart.md against `make run` and `pnpm start`, and fix any deviations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T004 must finish before Phase 2 kinds work.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.** Internal order: T006–T011 → T012 → T013; T020 → T026; T025 → T026; T026–T028 → T029. T022, T023 and T024 can run in parallel with the kinds work.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on Foundational. Its tests need entries, so they use the US1 submit path (T041) or create fixtures through the service identity.
- **US3 (Phase 5)**: Depends on Foundational. End-to-end it needs an approved entry (US1 + US2). Unit tests use fixtures.
- **US4 (Phase 6)**: Depends on Foundational. T072 extends the reconciler from US3 (T062).
- **US5 (Phase 7)**: Depends on US3 (reconciler and installer).
- **US6 (Phase 8)**: Depends on US1 (submit), US2 (review) and US3 (install and reconciler).
- **US7 (Phase 9)**: Depends on Foundational and on the visibility wrapper (T043). Otherwise independent.
- **US8 (Phase 10)**: Depends on US2 (approve hook) and US3 (installation and reconciler).
- **Polish (Phase 11)**: Depends on every story that is in scope for the release.

### User Story Dependency Graph

```text
Setup ─► Foundational ─┬─► US1 ─┬─► US2 ─┬─► US3 ─┬─► US5
                       │        │        │        ├─► US6 (also US1, US2)
                       │        │        │        └─► US8 (also US2)
                       │        │        └──────────► US4 (T072 extends US3 reconciler)
                       │        └───────────────────► US7 (visibility wrapper)
                       └──────────────────────────────────────────► Polish
```

### Within Each User Story

- Tests first, and they must fail before the implementation exists
- Admission and validation before routes, and routes before UI
- Backend before frontend for the same story (they also ship as separate PRs, per research.md R18)

### Parallel Opportunities

- Setup: T002, T003 and T005 run in parallel after T001.
- Foundational: T006–T011 (six CUE files), T015–T019, T021–T024, T030 and T031 are all [P].
- US1: T032–T035 (tests) and T036–T037 (CLI) run in parallel. T045 and T046 (frontend) run in parallel once the client exists.
- US2: T047–T049 and T053–T054 run in parallel.
- US3: T056–T058 and T065 run in parallel.
- US4 and US7 can be staffed in parallel with US5 once US3 is done.
- Polish: T103–T107 run in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests and fixtures together:
Task: "Create signtest fixture package in pkg/plugins/manager/signature/signtest/signtest.go"
Task: "Write submit unit tests in apps/pluginhub/pkg/app/submit_test.go"
Task: "Write TestIntegrationPluginHubSubmit in pkg/tests/apis/pluginhub/submit_test.go"
Task: "Write CLI tests in pkg/cmd/grafana-cli/commands/sign_command_test.go and keygen_command_test.go"

# CLI commands together:
Task: "Implement keygen in pkg/cmd/grafana-cli/commands/keygen_command.go"
Task: "Implement sign in pkg/cmd/grafana-cli/commands/sign_command.go"

# Frontend pages together:
Task: "Build SubmitPage.tsx in public/app/features/plugins/hub/pages/"
Task: "Build MySubmissionsPage.tsx in public/app/features/plugins/hub/pages/"
```

## Parallel Example: Foundational security core

```bash
Task: "StrictExtract option in pkg/plugins/storage/fs.go"
Task: "fetchguard package in pkg/plugins/repo/fetchguard/fetchguard.go"
Task: "fetchguard tests in pkg/plugins/repo/fetchguard/fetchguard_test.go"
Task: "Trust root selector tests in pkg/plugins/manager/signature/trustroot_test.go"
```

---

## Implementation Strategy

### MVP First (P1 stories: US1 + US2 + US3)

US1 alone is independently testable (submit and verify), but customers only get value once an entry can be approved and installed. The MVP is therefore all three P1 stories:

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete US1. **Validate**: quickstart.md section 2.
3. Complete US2. **Validate**: quickstart.md section 3.
4. Complete US3. **Validate**: quickstart.md section 4.
5. Stop and demo the governed submit → approve → install path.

### Incremental Delivery

1. MVP (US1–US3)
2. US4: trust settings and revocation (needed before broad rollout, because key revocation is a security control)
3. US5: updates and pinning
4. US6, US7 and US8 in any order

### PR Slicing (research.md R18; separate backend and frontend PRs per AGENTS.md)

1. Toggle, settings, kinds and app skeleton: T001–T004, T006–T019
2. Trust roots, strict extract, fetch guard and Hub source: T020–T029 (ask for early AppSec review)
3. Lifecycle routes, audit and metrics: US1 and US2 backend tasks
4. Installer, reconciler and pins: US3, US4 and US5 backend tasks
5. Templates: US6 backend tasks
6. CLI signing: T035–T037
7. Frontend, as one or more PRs: T005, T030–T031 and every `public/` and `packages/` task

Do not run `git push` without explicit human approval (AGENTS.md "Human Review Gates").

---

## Notes

- Decisions made while generating this file, because no one was available to answer questions:
  - **Tests are included** even though the spec does not ask for TDD, because AGENTS.md requires tests for new functionality and the plan's gates and quickstart depend on them.
  - **`AuditEvent` lives in `apps/pluginhub/pkg/audit/`** instead of only in `pkg/services/pluginsintegration/pluginhub/audit.go` (plan.md). App routes such as submit and approve must emit the same event type, and the app module can import `pkg/apiserver/auditing` but not the instance-side service package. The plan's `audit.go` becomes a thin wrapper for reconciler emissions.
  - **Signing fixture package `pkg/plugins/manager/signature/signtest/`** was added so that the app, service, CLI and integration tests share one way to build signed archives.
  - **Stack admin notification (T073)** has no dedicated channel in the design docs. It is implemented as a status condition plus a warn log and a metric, and the UI surfaces it. A real notification channel (email or in-app) is left for a later iteration.
  - **US2 depends on US1 and US3 depends on US2 end to end.** The spec calls them independently testable, and their unit tests are, through fixtures. Their integration tests need the earlier story's path.
  - **The stack auto-provisioning UI (T101)** is not named in plan.md. A minimal settings surface was added so that US8 can be operated without the API.
- Decisions made during implementation (no one was available to answer questions):
  - **`install_path` default** is written as an empty value in `conf/defaults.ini` (meaning `${paths.data}/plugins-hub`), because Grafana expands `${...}` in ini values as environment variables. The parser still resolves a literal `${paths.data}` token.
  - **CatalogEntry visibility and caller-dependent write rules** use Grafana's `NamespaceScopedStorageAuthorizerProvider` hook instead of a hand-rolled storage wrapper, because Grafana's installer configures key functions only on an unwrapped store.
  - **Hub-internal API calls run as the service identity**, because in-process clients otherwise carry the caller's identity.
  - **License test stub**: `pluginhub.OverrideLicenseForTests(t)` enables the license feature for in-process integration tests on OSS builds.
  - **Submissions accept only the `private` signature level.** Root URLs are not matched against the receiving instance at submit time.
  - **`grafana_pluginhub_installs_total`** has a bounded `reason` label for notifications (T073), in addition to the R15 labels.
  - **The frontend reads the `pluginHub` toggle through one helper**, because the toggle has no React/OpenFeature target yet.
  - **T110** was validated through the integration suites, which run every quickstart.md section against a real in-process Grafana. An interactive `make run` / `pnpm start` session was not possible in this environment. The Playwright spec (T104) is written but was not run, and it is not yet registered as a project in `playwright.config.ts`.
- [P] tasks touch different files and have no dependency on an incomplete task.
- Several tasks edit `apps/pluginhub/pkg/app/validation.go` (T042, T044, T060, T069, T070, T078, T088, T099). They are not marked [P] for that reason. Run them in order, or split the file per kind if parallel work is needed.
- Go comments explain why only and contain no links (AGENTS.md).
- Commit after each task or logical group, and stop at each checkpoint to validate the story on its own.
