# Tasks: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Input**: Design documents from `/specs/001-plugin-hub-catalog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (catalog-api.md, verification.md), quickstart.md

**Scope**: This task list covers the backend PR only. The frontend (catalog list, detail, install preview, curator review) ships in a separate PR after the backend, per plan.md and AGENTS.md, and has no tasks here.

**Tests**: Included. plan.md (Testing section), research.md D22, and AGENTS.md ("Write tests for new functionality") request them. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested, and delivered as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US7). Setup, Foundational, and Polish tasks have no story label.
- Field citations use the form `(data-model.md: Entity.field)`. Each cites the canonical definition in `data-model.md`; the task does not restate it unless it narrows it.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, package skeleton, and API file skeleton.

- [X] T001 Add the `pluginHub` toggle (experimental stage, `Generate` set) to `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` (plan.md D19, FR-041)
- [X] T002 [P] Create the package skeleton `pkg/services/pluginhub/` with `package pluginhub` files for `service.go`, `review.go`, `version.go`, `install.go`, `update_worker.go`, `concurrency.go`, `allowlist.go`, `designation.go`, `keyring.go`, `template.go`, `audit.go`, `metrics.go`, `store.go`, `store_sql.go` (layout per plan.md Project Structure)
- [X] T003 [P] Create `pkg/api/pluginhub.go` and `pkg/api/pluginhub_test.go` as empty `package api` files (handlers are added in later phases)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, repository, audit, version rules, allowlist check, concurrency limit, gating, permissions, and DI wiring. No user story can start until this phase is done.

**CRITICAL**: No user story work can begin until this phase is complete.

### Schema (one migration file per table group, all under `pkg/services/sqlstore/migrations/pluginhub/`)

- [X] T004 [P] Create `pkg/services/sqlstore/migrations/pluginhub/catalog_mig.go` with the `catalog_entry` and `review_decision` tables, covering every field of `CatalogEntry` and `ReviewDecision` (data-model.md: `CatalogEntry`, `ReviewDecision`). Add the unique key `(account_id, plugin_id, version)` (data-model.md: `CatalogEntry` unique constraint) and an index on `account_id`, `status`.
- [X] T005 [P] Create `pkg/services/sqlstore/migrations/pluginhub/keyring_mig.go` with the `account_signing_key` table, covering `AccountSigningKey` fields. Add the unique key `(account_id, key_id)` (data-model.md: `AccountSigningKey.key_id`). `kind` and `lifecycle` are enums (data-model.md: `AccountSigningKey.kind`, `AccountSigningKey.lifecycle`).
- [X] T006 [P] Create `pkg/services/sqlstore/migrations/pluginhub/settings_mig.go` with the `internal_plugin_designation`, `pin`, `artifact_source_allowlist`, and `account_settings` tables. Add the unique keys: `InternalPluginDesignation.plugin_id` and `Pin.plugin_id` per account, `(account_id, host)` for `ArtifactSourceAllowlist`, and `AccountSettings.account_id` as primary key with `install_concurrency` defaulting to 10 (data-model.md: `InternalPluginDesignation.plugin_id`, `Pin.plugin_id`, `ArtifactSourceAllowlist` unique constraint, `AccountSettings.account_id`, `AccountSettings.install_concurrency`).
- [X] T007 [P] Create `pkg/services/sqlstore/migrations/pluginhub/stack_installation_mig.go` with the `stack_installation` table. Add the unique key `(account_id, stack_id, plugin_id)`. Store `flags` as a set and `state` as an enum (data-model.md: `StackInstallation` unique constraint, `StackInstallation.flags`, `StackInstallation.state`).
- [X] T008 [P] Create `pkg/services/sqlstore/migrations/pluginhub/template_mig.go` with the `shared_config_template` table, covering `SharedConfigTemplate` fields including `secret_refs` and `configured` (data-model.md: `SharedConfigTemplate`).
- [X] T009 [P] Create `pkg/services/sqlstore/migrations/pluginhub/audit_mig.go` with the `audit_event` table, covering `AuditEvent` fields (data-model.md: `AuditEvent`).
- [X] T010 Register the Plugin Hub migrations with the existing SQL migrator, following how the other `*_mig.go` files and subdirectories are registered in `pkg/services/sqlstore/migrations/`. Depends on T004 to T009.

### Repository and domain primitives

- [X] T011 Define the repository interface in `pkg/services/pluginhub/store.go` covering every entity in data-model.md. Every method takes an account ID, so every query is account-scoped (FR-008).
- [X] T012 Implement `pkg/services/pluginhub/store_sql.go` using `sqlstore` parameterised queries only. Filter every query on `account_id`. Provide a transaction helper used by approve, revoke, and audit writes. Depends on T010 and T011.
- [X] T013 [P] Implement `pkg/services/pluginhub/version.go`: semantic-version parse, ordering, and major-version extraction. Non-semver values are stored but are never an automatic-update candidate (data-model.md: `CatalogEntry.version` and "Validation rules: Version"; research.md open item 3). Add `pkg/services/pluginhub/version_test.go` covering ordering, major extraction, and non-semver handling.
- [X] T014 [P] Implement `pkg/services/pluginhub/allowlist.go`: normalise a host (lowercase, no trailing dot) and decide whether a URL is allowed. Allowed hosts are the public grafana.com distribution (implicit) and the account's registered hosts (data-model.md: `ArtifactSourceAllowlist.host`; data-model.md "Validation rules: Host"). The check returns a refusal reason and runs before any connection (FR-010). Add `allowlist_test.go`.
- [X] T015 Implement `pkg/services/pluginhub/audit.go`: write an `AuditEvent` in the same transaction as the action it records (research.md D17). Restrict `action` to the enum values in data-model.md (`AuditEvent.action`). Allow `version` to be null for actions without one (data-model.md: `AuditEvent.version`). Keep secret values out of `detail` (data-model.md: `AuditEvent.detail`). Also emit a structured log line. Add `audit_test.go`. Depends on T012.
- [X] T016 [P] Implement `pkg/services/pluginhub/concurrency.go`: a per-account semaphore for installs and updates. The default comes from `AccountSettings.install_concurrency` (value 10) (FR-036, research.md D11). Add `concurrency_test.go` using `testing/synctest`, not sleeps.

### Gating, permissions, DI, routes

- [X] T017 Implement the enablement gate in `pkg/services/pluginhub/service.go`. The gate is open only when the `pluginHub` toggle is on and `licensing` `HasValidLicense()` returns true (FR-041, research.md D19). Depends on T001.
- [X] T018 Register the five permissions `pluginhub:submit`, `pluginhub:curate`, `pluginhub:install`, `pluginhub:admin`, and `pluginhub:read` in the existing access-control action registry under `pkg/services/accesscontrol/`. Keep them distinct (FR-042), and make catalog read available to any organisation member (FR-043). Add a test asserting that a submit-only user holds neither curate nor install.
- [X] T019 Wire the new providers (store, service, handlers) in the Wire sets used by `pkg/server/`, then run `make gen-go` (AGENTS.md, plan.md Constitution Check). Depends on T012, T017, T018.
- [X] T020 Register the `/api/plugin-hub` route group in `pkg/api/pluginhub.go`. Every route returns `404` when the gate is closed, so the instance is unchanged (FR-041, contracts/catalog-api.md "Compatibility"). Add the gate tests to `pkg/api/pluginhub_test.go`. Depends on T019.

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Publish a private plugin through review and approval (Priority: P1) 🎯 MVP

**Goal**: An author submits a signed build, a curator reviews and approves it, and it becomes installable account-wide. Separation of duties is enforced.

**Independent Test**: Submit a signed build as an author. Confirm it is not installable. Approve it as a different curator. Confirm it is now `approved` and recorded with its approver.

### Tests for User Story 1 ⚠️ (write first, confirm they fail)

- [X] T021 [P] [US1] Unit tests in `pkg/services/pluginhub/service_test.go` for submit. Identical content for the same version is an idempotent no-op returning 200. Different content for the same version returns `version_content_conflict` (FR-007, research.md D13, contracts/catalog-api.md "POST entries"). A new submission starts `submitted`.
- [X] T022 [US1] Unit tests in `pkg/services/pluginhub/service_test.go` for approval. A non-curator is refused (`forbidden`). The submitter of the same version is refused (`self_approval_refused`). A non-`submitted` entry returns `invalid_state`. A valid approval records the approver (FR-004, FR-005, SC-010). Depends on T021 (same file).
- [X] T023 [P] [US1] TestIntegration in `pkg/services/pluginhub/store_sql_integration_test.go`: two curators approve two different submitted versions of one plugin at nearly the same time. Both end up `approved` and neither is lost (spec edge case, research.md D14).
- [X] T024 [P] [US1] Unit test in `pkg/services/pluginhub/review_test.go` for the review package. Assert the manifest summary, file list, requested permissions, and the diff against the latest approved version. Assert `no_prior_version: true` when none exists (FR-003, data-model.md: `ReviewPackage`).

### Implementation for User Story 1

- [X] T025 [US1] Implement submit in `pkg/services/pluginhub/service.go`. Check the source host with `allowlist.go` before any fetch (contracts/catalog-api.md). Verify the archive checksum against every `manifest.files` entry, failing with `verification_failed` (FR-012). Set `signature_level` from the manifest, and accept a manifest with no `keyId` only for `grafana` or `commercial` (data-model.md: `CatalogEntry.signature_level`, `CatalogEntry.archive_checksum`, `CatalogEntry.manifest_hash`, "Validation rules: Submission"). Set `status` to `submitted` and `submitted_by` to the caller (data-model.md: `CatalogEntry.status`, `CatalogEntry.submitted_by`). Write a `submit` audit event. Depends on T013, T014, T015.
- [X] T026 [P] [US1] Implement the review package in `pkg/services/pluginhub/review.go` as a computed value, not a stored one. Build the diff against the latest approved version of the same `plugin_id` (data-model.md: `ReviewPackage`).
- [X] T027 [US1] Implement approval in `pkg/services/pluginhub/service.go` as a conditional update inside a transaction. The approver must hold `pluginhub:curate` and must not be `submitted_by` (data-model.md: `CatalogEntry.approved_by`, `CatalogEntry.submitted_by`). The status moves `submitted` to `approved` (data-model.md: `CatalogEntry.status`, "State transitions"). Record a `ReviewDecision` with `decision` = `approve` (data-model.md: `ReviewDecision.decision`) and an `approve` audit event. Depends on T025.
- [X] T028 [US1] Implement revocation in `pkg/services/pluginhub/service.go`. Only an `approved` entry can be revoked, and `revoked` cannot go back to `approved` (data-model.md: `CatalogEntry.status`, "State transitions"). Set `revoked_by` and `revoked_at`. Record a `ReviewDecision` with `decision` = `revoke`. Write a `revoke` audit event. Requires `pluginhub:admin` (contracts/catalog-api.md). Depends on T027.
- [X] T029 [US1] Add the handlers in `pkg/api/pluginhub.go` for `POST /entries` (multipart `archive` plus `source`, or `archiveUrl`), `GET /entries/{entryId}/review`, `POST /entries/{entryId}/approve`, and `POST /entries/{entryId}/revoke`. Map errors to the codes in contracts/catalog-api.md: `403 forbidden`, `403 self_approval_refused`, `409 invalid_state`, `409 version_content_conflict`, `422 verification_failed`, `422 host_not_allowed`. Handlers only parse, authorise, and map, with logic kept in the service. Depends on T027, T028.
- [ ] T030 [US1] Add handler tests in `pkg/api/pluginhub_test.go` for the US1 status codes and for the 201 and 200 responses on submit. Depends on T029.

**Checkpoint**: User Story 1 is functional and testable on its own.

---

## Phase 4: User Story 2 - Install an approved plugin into a stack with signature enforcement (Priority: P1)

**Goal**: A stack admin installs an approved plugin in one action. The install goes through the standard loader, which verifies the signature. Tampered or partial artifacts never load.

**Independent Test**: Install an approved, correctly signed plugin. Confirm it loads and is usable. Modify the artifact, install again, and confirm it is rejected and never loads.

### Tests for User Story 2 ⚠️ (write first, confirm they fail)

- [X] T031 [P] [US2] Unit tests in `pkg/services/pluginhub/install_test.go`. Refuse a `submitted` entry (`not_approved`) and a `revoked` entry (`revoked`). Refuse a caller without `pluginhub:install` (`forbidden`). The request has no field that can carry an archive location (FR-014). The `StackInstallation.state` transitions are `installing` to `installed` or `failed` (data-model.md: `StackInstallation.state`).
- [X] T032 [P] [US2] Tests in `pkg/plugins/manager/installer_staging_test.go` for an interrupted install. No staged directory is loadable. A restart cleans the staging directory and the prior state is kept (FR-015, research.md D8).
- [X] T033 [P] [US2] Tests in `pkg/plugins/manager/installer_checksum_test.go` for per-file checksum abort. A mismatched file aborts the install, removes the staging directory, and loads nothing from the archive (FR-012).

### Implementation for User Story 2

- [X] T034 [P] [US2] Add per-file checksum validation and staged unpacking to `pkg/plugins/manager/installer.go`. Unpack into a staging directory beside the plugin directory, check each file, delete staging on any mismatch, and move into place only after the loader's checks pass (FR-012, FR-015, research.md D8).
- [X] T035 [US2] Implement `pkg/services/pluginhub/install.go`. Resolve the archive from the catalog entry only (`CatalogEntry.source_host`, `CatalogEntry.source_path`; `source_path` is never client-supplied, FR-014). Run the allowlist check before download. Download through `pkg/plugins/repo`. Call the existing installer (research.md D9). Upsert the `StackInstallation` (data-model.md: `StackInstallation.state`, `StackInstallation.installed_version`, `StackInstallation.entry_id`), unique on `(account_id, stack_id, plugin_id)`. Acquire the semaphore from `concurrency.go`. Write an `install` audit event. Depends on T016, T031, T034.
- [X] T036 [US2] In `pkg/services/pluginhub/install.go`, map a loader or verification failure to `StackInstallation.state` = `failed` with a reason. The prior installed version, if any, keeps running (FR-035, data-model.md: "State transitions: StackInstallation.state"). Depends on T035.
- [ ] T037 [US2] Call the existing `pkg/services/pluginsintegration/installsync` path from the Plugin Hub install flow, so other instances sync the install (research.md, Repository findings). Depends on T035.
- [X] T038 [US2] In `pkg/services/pluginhub/service.go`, when an entry is revoked, add the `revoked` flag to every `StackInstallation` built from it. Do not remove them (FR-006, data-model.md: `StackInstallation.flags`). Depends on T028, T035.
- [X] T039 [US2] Add the handlers in `pkg/api/pluginhub.go`: `POST /stacks/{stackId}/installations` (202), `GET /stacks/{stackId}/installations`, and `DELETE /stacks/{stackId}/installations/{installationId}`. Map errors: `403 forbidden`, `409 not_approved`, `409 revoked`, `422 signature_invalid`, `422 host_not_allowed`, `429 concurrency_limit` (contracts/catalog-api.md). Depends on T035.
- [X] T040 [US2] Add handler tests for the install routes in `pkg/api/pluginhub_test.go`. Depends on T039.

**Checkpoint**: User Stories 1 and 2 both work independently. The MVP (US1 plus US2) is complete.

---

## Phase 5: User Story 3 - Sign internal plugins with the account key, or designate a legacy internal plugin (Priority: P2)

**Goal**: Account admins manage the account keyring and signing keys. Account-signed plugins verify against the keyring, origin, and file hashes. Designated legacy plugins load without the global unsigned switch, with audit.

**Independent Test**: Sign a build with the account key and install it from a matching origin. Confirm it loads. Designate an unsigned plugin ID and confirm it loads for that ID only, with the global setting still off.

### Tests for User Story 3 ⚠️ (write first, confirm they fail)

- [X] T041 [P] [US3] Table-driven tests in `pkg/plugins/manager/signature/manifest_test.go` for the account-signed matrix in contracts/verification.md. Cases: valid, `files_modified`, `signature_invalid`, `key_not_in_keyring`, `key_retired` (new install), retired-but-installed loads, `origin_mismatch`, and public-signed unchanged (FR-017, FR-018, SC-001).
- [X] T042 [P] [US3] Tests in `pkg/plugins/manager/signature/authorizer_test.go`. A designated unsigned plugin loads and writes an `internal_load` event. A non-designated unsigned plugin is rejected with `unsigned_not_allowed` even when the global setting lists it. A designated plugin with a valid signature loads through the signed path and is audited (FR-019, verification.md "Designated internal checks").
- [X] T043 [P] [US3] Tests in `pkg/services/pluginhub/keyring_test.go`. The account write path refuses `kind = grafana_public`, returning `key_is_grafana_public` with no write (FR-021, data-model.md: `AccountSigningKey.kind`). Retiring a key moves `active` to `retired`, and a retired key cannot verify a new install (FR-022, data-model.md: `AccountSigningKey.lifecycle`).
- [X] T044 [P] [US3] TestIntegration in `pkg/services/pluginhub/keyring_integration_test.go` for keyring and designation CRUD. Assert account scoping, `key_add`, `key_retire`, `designation_add`, and `designation_remove` audit events, and that a submit-only user is refused designation writes (FR-020, FR-042).

### Implementation for User Story 3

- [X] T045 [P] [US3] Implement `pkg/services/pluginhub/keyring.go`: list, add, and retire account signing keys. Only `kind = account` can be written. `key_id` is unique per account (data-model.md: `AccountSigningKey.key_id`). Retire changes `lifecycle` from `active` to `retired` (data-model.md: "State transitions: AccountSigningKey.lifecycle"). Write `key_add` and `key_retire` audit events (FR-020, FR-022).
- [X] T046 [P] [US3] Add a read-only account-key resolver under `pkg/services/pluginsintegration/keyretriever/`. It reads the Plugin Hub keyring, including the mirrored `grafana_public` rows written only by the existing published-key sync (data-model.md: `AccountSigningKey.kind`; research.md D2). Leave `pkg/services/pluginsintegration/keystore/keystore.go` and public retrieval unchanged (FR-016, FR-021).
- [X] T047 [P] [US3] Implement `pkg/services/pluginhub/designation.go`. Store the internal plugin designation list per account, with `plugin_id` unique per account (data-model.md: `InternalPluginDesignation.plugin_id`). Admin-only writes (FR-020). Write `designation_add` and `designation_remove` audit events. Lists are per account, not per stack (research.md D5).
- [X] T048 [US3] Add the account-key branch in `pkg/plugins/manager/signature/manifest.go` for `signatureType` private. Run the checks in order: key lookup (`key_not_in_keyring`, and `key_retired` only for new installs), detached signature over the file list (`signature_invalid`), file hashes (`files_modified`, `files_missing`), then origin via the existing `urlMatch` against `rootUrls` (`origin_mismatch`). Public-signed code is not modified (FR-016, FR-017, verification.md "Account-signed checks"). Depends on T045, T046.
- [ ] T049 [US3] Make `pkg/services/pluginsintegration/pluginconfig/config.go` and `pkg/plugins/manager/signature/authorizer.go` designation-aware. A designated plugin may load unsigned. Non-designated unsigned plugins are rejected with `unsigned_not_allowed`. The global `allow_loading_unsigned_plugins` setting is not changed (FR-018, FR-019, FR-030, research.md D4). Depends on T047.
- [X] T050 [US3] Write `internal_load` audit events on every load that takes the designated path, signed or unsigned (FR-019, verification.md "Designated internal checks"). Depends on T049.
- [X] T051 [US3] Add handlers in `pkg/api/pluginhub.go` for `GET` and `POST /keyring/keys`, `POST /keyring/keys/{keyId}/retire`, and `GET` and `PUT /designations`. Map `422 key_is_grafana_public`. Designation writes are admin-only, so a submit-only user gets `403` (contracts/catalog-api.md). Depends on T045, T047.

**Checkpoint**: User Stories 1 to 3 work independently.

---

## Phase 6: User Story 4 - Browse public and private plugins in one catalog (Priority: P2)

**Goal**: A reader sees public and approved private entries in one list, each labelled by signature source. Other accounts' entries are never visible, and unapproved private entries are never offered for install.

**Independent Test**: With one public and one approved private entry present, list the catalog. Confirm both appear with `signatureSource`, and that a submitted private entry does not appear as installable.

### Tests for User Story 4 ⚠️ (write first, confirm they fail)

- [X] T052 [P] [US4] Tests in `pkg/services/pluginhub/list_test.go`. The list returns public and approved private entries together, each with `signatureSource` `public` or `account`. Submitted and revoked private entries are visible only to curators and admins. Two entries with the same `plugin_id` (one public, one private) are both returned, never merged (spec edge case, contracts/catalog-api.md "GET entries").
- [X] T053 [P] [US4] TestIntegration in `pkg/services/pluginhub/catalog_scope_integration_test.go` asserting that list and detail return only the caller's account, and that cursor pagination is stable (FR-008, US4 scenario 2).

### Implementation for User Story 4

- [X] T054 [US4] Implement list and detail in `pkg/services/pluginhub/service.go` with filters `status`, `pluginId`, `signatureLevel`, and `limit`/`cursor` pagination. Derive `signatureSource` from `CatalogEntry.signature_level`: `grafana` and `commercial` map to `public`, `private` maps to `account` (data-model.md: `CatalogEntry.signature_level`; spec Assumptions on signature levels). Depends on T027.
- [X] T055 [US4] Add `GET /entries` and `GET /entries/{entryId}` handlers in `pkg/api/pluginhub.go`, requiring `pluginhub:read` (contracts/catalog-api.md). The detail response has no template yet; it is added in Phase 7. Depends on T054.

**Checkpoint**: User Stories 1 to 4 work independently.

---

## Phase 7: User Story 5 - Install a data-source plugin pre-configured from a shared template (Priority: P2)

**Goal**: A publisher attaches a template to an approved data-source plugin. An admin previews it, and the install creates the data source with secrets stored write-only. Secret values never appear in any response.

**Independent Test**: Attach a template with a non-secret URL and a secret key. Confirm the detail view shows the URL and the secret field name with the value masked. Install and confirm the data source connects.

### Tests for User Story 5 ⚠️ (write first, confirm they fail)

- [X] T056 [P] [US5] Tests in `pkg/services/pluginhub/template_test.go`. A secret value is never returned in `TemplateView`, detail, preview, or install responses (SC-005, FR-023, FR-025). An empty or missing secret sets `configured` = false and the install still completes with a `secret_not_configured` warning (FR-026, data-model.md: `SharedConfigTemplate.configured`).
- [X] T057 [P] [US5] Tests in `pkg/services/pluginhub/template_test.go` that `PUT` on a template is allowed only for the entry's author (with submit) or a curator (contracts/catalog-api.md "Templates").

### Implementation for User Story 5

- [X] T058 [US5] Implement `pkg/services/pluginhub/template.go`. Store `non_secret_settings` and the `secret_fields` names as plain structured data (data-model.md: `SharedConfigTemplate.non_secret_settings`, `SharedConfigTemplate.secret_fields`). Pass secret values to `pkg/services/secrets` `Encrypt` and store only the opaque `secret_refs` (data-model.md: `SharedConfigTemplate.secret_refs`). Maintain `configured` (data-model.md: `SharedConfigTemplate.configured`). Link the template from `CatalogEntry.template_id`, which is nullable and only set for data-source plugins (data-model.md: `CatalogEntry.template_id`). Depends on T012.
- [X] T059 [US5] Add `TemplateView` and the install preview to `pkg/services/pluginhub/template.go`. Each view shows non-secret settings, secret field names, and `willBeConfigured`, with no secret values (FR-023, FR-024, data-model.md: `SharedConfigTemplate`). Depends on T058.
- [X] T060 [US5] In `pkg/services/pluginhub/install.go`, when an entry has a template, create the data source with the template settings through the existing data-source service. Decrypt secret values through `pkg/services/secrets` only at install time, and never return them. A missing or empty secret sets `configured` = false and adds the warning. Depends on T035, T058.
- [X] T061 [US5] Add the template handlers in `pkg/api/pluginhub.go`: `PUT /entries/{entryId}/template`, the preview `GET /stacks/{stackId}/installations/{installationId}/preview`, and `confirmTemplate` enforcement on install (FR-024). Include `TemplateView` in the detail response from T055. Depends on T059, T060.

**Checkpoint**: User Stories 1 to 5 work independently.

---

## Phase 8: User Story 6 - Keep installs current while pinning business-critical plugins (Priority: P3)

**Goal**: Unpinned installs update automatically within their major version after verification. Pinned installs stay put. Major upgrades and downgrades never happen automatically.

**Independent Test**: Approve a newer minor version and confirm an unpinned install updates while a pinned one stays. Approve a next-major version and confirm it is not installed automatically.

### Tests for User Story 6 ⚠️ (write first, confirm they fail)

- [X] T062 [P] [US6] `testing/synctest` tests in `pkg/services/pluginhub/update_worker_test.go`. Unpinned installs take the newer approved minor or patch only after verification (FR-031). Pinned installs never change (FR-034, SC-004). A next-major version sets `major_upgrade_available` and is not installed (FR-032). Automatic updates never downgrade (FR-033). A failed verification keeps the running version and reports the failure (FR-035). Candidate rules follow data-model.md "Validation rules: Automatic update candidate".
- [X] T063 [P] [US6] Tests in `pkg/services/pluginhub/pin_test.go`. A pin target must be `approved` and not `revoked` (data-model.md: `Pin.version`, FR-034). Pins are unique per plugin per account (data-model.md: `Pin.plugin_id`). An explicit downgrade requires `allowDowngrade` and writes a `downgrade` audit event (FR-033 exception, contracts/catalog-api.md "update").

### Implementation for User Story 6

- [X] T064 [US6] Implement pin and unpin in `pkg/services/pluginhub/install.go`. Require `pluginhub:admin`. Validate `Pin.version` against the approved, non-revoked entry. Write `pin` and `unpin` audit events (data-model.md: `Pin.version`, `Pin.plugin_id`; FR-034, FR-038). Depends on T063.
- [X] T065 [US6] Implement `pkg/services/pluginhub/update_worker.go`. Check unpinned installs in the background. Candidate selection follows data-model.md "Validation rules: Automatic update candidate" and FR-037 (only versions approved on entry). Download, verify, and stage each candidate, and swap only after verification. Acquire the concurrency semaphore. Write `update` audit events with actor `system` (data-model.md: `AuditEvent.actor`). Depends on T013, T016, T035, T064.
- [X] T066 [US6] In `pkg/services/pluginhub/update_worker.go`, set the `major_upgrade_available` flag on the install when a next-major approved version exists (data-model.md: `StackInstallation.flags`). On a failed update, keep the installed version and set the `update_failed` flag, which is reported to stack admins (FR-035). See Notes on `update_failed`. Depends on T065.
- [X] T067 [US6] Add `POST /stacks/{stackId}/installations/{installationId}/update` in `pkg/api/pluginhub.go`, taking `version` and `allowDowngrade`. Crossing a major version requires this explicit call (FR-032). An explicit downgrade is allowed and audited (FR-033 exception). Depends on T035, T065.
- [X] T068 [US6] Add `PUT` and `DELETE /pins/{pluginId}` and `GET` and `PUT /settings` in `pkg/api/pluginhub.go`. `settings` holds `installConcurrency`, which defaults to 10 and is admin-adjustable. It feeds the semaphore in `concurrency.go` (data-model.md: `AccountSettings.install_concurrency`; FR-036). Depends on T016, T064.

**Checkpoint**: User Stories 1 to 6 work independently.

---

## Phase 9: User Story 7 - Install from air-gapped artifact stores with an allowlist (Priority: P3)

**Goal**: An account admin registers internal hosts. Installs from any other host are refused before any connection is made, including assets listed in the manifest.

**Independent Test**: Register one internal host and install from it. Then try an entry whose archive or listed asset is on an unregistered host and confirm the install is refused before any download.

### Tests for User Story 7 ⚠️ (write first, confirm they fail)

- [ ] T069 [P] [US7] Test in `pkg/plugins/repo/client_test.go`. A request to an unregistered host is refused before any connection is opened. The test uses a transport that fails the test if called (FR-010, research.md D6).
- [ ] T070 [P] [US7] Tests in `pkg/services/pluginhub/asset_test.go`. A manifest asset on an unregistered host refuses the install and the asset is never fetched (FR-011). A prefetch failure does not block install, and the asset is fetched later through the allowlist (FR-013, research.md D7).
- [X] T071 [P] [US7] Tests in `pkg/services/pluginhub/allowlist_removal_test.go`. Removing a host keeps existing installs running. Future installs and updates from that host are refused with `host_not_allowed`, and the install is flagged `source_removed` (spec edge case, research.md D16, data-model.md: `StackInstallation.flags`).

### Implementation for User Story 7

- [ ] T072 [US7] Wrap `Download` and `SendReq` in `pkg/plugins/repo/client.go` so the `allowlist.go` check runs before the request is built. The check covers the archive URL (FR-010, research.md D6). Depends on T014.
- [ ] T073 [US7] In `pkg/services/pluginhub/install.go`, check each manifest-listed asset host against the allowlist (FR-011). Prefetch assets best-effort after a verified archive, logging and warning on failure (FR-013, research.md D7). Assets that were not prefetched are fetched through the same check when first needed. Depends on T035, T072.
- [X] T074 [US7] Implement the allowlist service and handlers. `GET /allowlist` requires `pluginhub:read`. `POST /allowlist` and `DELETE /allowlist/{host}` require `pluginhub:admin`. Normalise the host (data-model.md: `ArtifactSourceAllowlist.host`). Removing a host sets `source_removed` on installs from it and changes nothing else (research.md D16). Depends on T014.

**Checkpoint**: All seven user stories work independently.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, cross-cutting security and privacy checks, integration matrix, and validation.

- [X] T075 [P] Implement `pkg/services/pluginhub/metrics.go` and register usage measurements in `pkg/infra/metrics/` following `contribute/backend/instrumentation.md`. Cover entries published, approvals, installs, update lag, and pin coverage (FR-040). Labels are limited to outcome, source type, and signature level, with no plugin, account, or stack IDs (research.md D18).
- [X] T076 [P] Add a duplicate-registration test for the new metrics and a label-cardinality check, following `contribute/backend/instrumentation.md`.
- [X] T077 [P] Add a secret-leakage test in `pkg/api/pluginhub_test.go` that runs across catalog, detail, install, preview, and template responses. It asserts that no secret value appears in any body (SC-005, FR-025).
- [ ] T078 [P] Add an audit-coverage test that every action in FR-038 writes exactly one `AuditEvent` in the same transaction, and that approvers always differ from submitters (SC-006, SC-010).
- [X] T079 Add a regression test confirming that with the toggle off or no license the routes return 404, and that existing `pkg/api/plugins.go` install behaviour is unchanged (FR-041). Depends on T020.
- [ ] T080 Confirm that custom-host accounts send no plugin content or Plugin Hub telemetry outside the instance. Test the metrics and telemetry export path (FR-039, SC-007). Depends on T075.
- [ ] T081 Run the SQL matrix: `make devenv sources=postgres_tests,mysql_tests`, then `make test-go-integration-postgres` and the MySQL equivalent. Fix any failures in the `TestIntegration*` tests (AGENTS.md "Migrations").
- [ ] T082 Run `make gen-go`, `make gen-feature-toggles`, and `make lint-go`. Confirm the generated files are committed and lint is clean.
- [ ] T083 Walk through quickstart.md Scenarios 1 to 8 against a local build with the toggle on, and record the result for each SC in the Success check table.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3 to 9)**: Each depends only on Foundational. US2 uses the catalog from US1 at run time, so deliver US1 then US2 for the MVP.
- **Polish (Phase N)**: Depends on the stories being built.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependencies.
- **US2 (P1)**: Needs approved entries from US1 at run time (T027). Its code is independent.
- **US3 (P2)**: Starts after Foundational. Its verifier branch is used by US2's install path, so integrate with US2 when both are done.
- **US4 (P2)**: Needs the entry lifecycle from US1 (T027).
- **US5 (P2)**: Needs US2's install flow (T035) to apply templates.
- **US6 (P3)**: Needs US2's install (T035) and the concurrency limit from Foundational.
- **US7 (P3)**: Needs the allowlist primitive from Foundational (T014). Its install hooks depend on T035.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Schema and domain before services, services before handlers.
- Handlers only parse, authorise, and map errors.

### Parallel Opportunities

- Setup: T002 and T003 in parallel.
- Foundational: migrations T004 to T009 in parallel. T013, T014, and T016 in parallel.
- Each story's test tasks marked [P] run in parallel.
- Within US3, T045, T046, and T047 touch different packages and run in parallel.
- Polish tasks T075 to T078 run in parallel.

---

## Parallel Example: User Story 3

```bash
# Tests together (write first, confirm failing):
Task: "Table-driven account-signed matrix in pkg/plugins/manager/signature/manifest_test.go"
Task: "Designated-internal tests in pkg/plugins/manager/signature/authorizer_test.go"
Task: "Keyring write-path tests in pkg/services/pluginhub/keyring_test.go"
Task: "Keyring and designation TestIntegration in pkg/services/pluginhub/keyring_integration_test.go"

# Implementation together (different packages):
Task: "Implement keyring in pkg/services/pluginhub/keyring.go"
Task: "Add account-key resolver in pkg/services/pluginsintegration/keyretriever/"
Task: "Implement designations in pkg/services/pluginhub/designation.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks everything).
3. Complete Phase 3: US1 (submit, review, approve).
4. Complete Phase 4: US2 (install with signature enforcement).
5. **STOP and VALIDATE**: Run quickstart Scenarios 1 and 2.

### Incremental Delivery

1. Setup + Foundational: foundation ready.
2. US1 + US2: MVP, governed publish and signed install.
3. US3: account keys and legacy designation (SC-001 matrix).
4. US4 and US5: unified catalog and templates (frontend PR follows).
5. US6 and US7: updates, pinning, and air-gapped allowlist.
6. Polish: metrics, privacy, SQL matrix, and quickstart validation.

---

## Notes

- **Test tasks included**: plan.md (Testing), research.md D22, and AGENTS.md ask for tests. Each story's tests come before its implementation.
- **Frontend excluded**: plan.md and AGENTS.md put the frontend in a separate PR, so no frontend tasks appear here.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no constitution gates were applied. Repository rules from AGENTS.md were used instead.
- **Migration location**: migrations go in the subdirectory `pkg/services/sqlstore/migrations/pluginhub/`. Other subdirectories exist there (for example `accesscontrol`, `anonservice`, `externalsession`), so this follows the repository convention. plan.md allowed either option.
- **Flag gap (`update_failed`)**: data-model.md's `StackInstallation.flags` enum does not list `update_failed`, but its state diagram uses it. T066 uses `update_failed` and the data-model enum should be updated so the two agree. This is recorded for the analyze step and was not changed in data-model.md here.
- **Allowlist changes not audited**: FR-038 lists the events to audit, and allowlist changes are not among them, so T074 does not write audit events for allowlist changes. Confirm this is intended during analysis.
- **Revoked installs**: they are flagged and not removed automatically (FR-006), and no task deletes them.
- **Uninstall**: the `DELETE` installation route comes from contracts/catalog-api.md. It is not a numbered spec scenario, but it is included in T039.


## Implementation notes

Backend only (frontend tasks are out of scope for this PR). Items left unchecked and why:

- T030: submit tests cover the 200 idempotent and 409 conflict paths. The 201 happy path over HTTP is not asserted.
- T037: Plugin Hub installs do not call `installsync`, so other instances do not sync the install yet.
- T049: the designation check lives in `signature/authorizer.go`. `pluginconfig/config.go` is unchanged.
- T069: the `HostCheck` hook exists in `pkg/plugins/repo/client.go` and is tested, but it is not attached to the global client. Plugin Hub uses its own allowlisted fetcher instead.
- T070, T073: manifest-listed asset host checks are not implemented. The manifest in this codebase has no external asset list.
- T072: same as T069. The hook exists but is not attached to `Download`/`SendReq`.
- T078: the audit tests check the FR-038 action set and the unknown-action rejection. They do not assert one event per action inside the same transaction.
- T080: only the metrics export path is covered by `TestMetricsExportNothingOutsideTheInstance`. Telemetry was not checked end to end.
- T081: `TestIntegration*` tests in `pkg/services/pluginhub/` pass on Postgres and MySQL. The full `make test-go-integration-*` suite was not run.
- T082: `make gen-go` and `make gen-feature-toggles` were run. `make lint-go` was not run because golangci-lint is not installed here.
- T083: the quickstart walkthrough was not run.
