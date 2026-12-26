---

description: "Task list for Private Plugin Catalog & In-App Provisioning (Plugin Hub)"
---

# Tasks: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Input**: Design documents from `/specs/001-plugin-hub/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` ("write tests for new functionality") and the plan's Testing section require them, and quickstart.md lists the automated checks. Test tasks are listed before the implementation they cover in each phase.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US6)
- Every task names the file(s) it touches

## Path Conventions

Paths are relative to the repository root and follow plan.md "Project Structure".

- `HUB/` is shorthand for `pkg/services/pluginsintegration/pluginhub/` (new backend domain service).
- `FE/` is shorthand for `public/app/features/plugins/hub/` (new frontend area).
- `pkg/plugins/` is a separate Go module and must not import `pkg/services/*`; anything it needs from Hub is an interface declared in `pkg/plugins`.
- Backend and frontend tasks ship in **separate PRs** (`AGENTS.md`). Within each phase, backend tasks are listed first and frontend tasks are marked "(frontend PR)".
- Document shorthand used in task text: **R*n*** = research.md decision *n*; **FR-/SC-** = spec.md; `data-model.md Entity.field` = the canonical definition of that column (type, length, nullability, allowed values, uniqueness). Tasks cite those definitions and do not restate them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and empty package/feature skeletons that everything else compiles against

- [X] T001 Add the `pluginHub` feature toggle (experimental, owner `grafanaCatalogSquad`, frontend-exposed) to `pkg/services/featuremgmt/registry.go` per R4, then run `make gen-feature-toggles` and commit the generated files
- [X] T002 [P] Create `pkg/setting/setting_plugin_hub.go` with a `PluginHub` settings struct on `setting.Cfg` reading every key of the `[plugin_hub]` section defined in contracts/rbac-and-settings.md (including size/duration parsing, exact `host[:port]` parsing of `allowed_hosts`/`internal_hosts`, https-only `catalog_url`, and redaction of `catalog_token` and `artifact_store_token`), wire its reader into `pkg/setting/setting.go`, and cover parsing in `pkg/setting/setting_plugin_hub_test.go`
- [X] T003 [P] Add the `[plugin_hub]` section with the defaults and comments from contracts/rbac-and-settings.md to `conf/defaults.ini` and (commented out) to `conf/sample.ini`
- [X] T004 [P] Create `HUB/pluginhub.go` with the `Service` interface, domain models for the entities in data-model.md, sentinel errors, and the reason-code constants listed in data-model.md "Reason codes" (one shared type used by API errors, events and metrics)
- [X] T005 [P] (frontend PR) Create `FE/types.ts` with TypeScript types mirroring every schema in contracts/plugin-hub-api.yaml (`Entry`, `EntryReview`, `TemplateInput`, `TemplatePreview`, `Installation`, `Stack`, `SigningKey`, `SignCommand`, `ArtifactHost`, `Event`, `ErrorResponse`, enums); no type may have a field for a template secret value or private key
- [X] T006 [P] (frontend PR) Create `FE/permissions.ts` with helpers for `plugins.catalog:submit`, `plugins.catalog:curate`, `plugins:install`, `plugins.catalog:sign`, `plugins.catalog.trust:read|write` (contracts/rbac-and-settings.md) and an `isPluginHubEnabled()` check on `config.featureToggles.pluginHub`, plus `FE/permissions.test.ts`
- [X] T007 (frontend PR) Create the empty RTK Query slice `FE/api/pluginHubApi.ts` (base URL `/api/plugin-hub`, tag types for entries, installations, stack, keys, hosts, internal plugins, events) and register its reducer and middleware in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts` the way the existing RTK Query slices are registered (depends on T005)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, account-scoped store, gate, RBAC, audit, trust domains, fetcher and verifier — every user story depends on these

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and store

- [X] T008 [P] Create `pkg/services/sqlstore/migrations/pluginhub/entry_mig.go` adding tables `plugin_hub_entry`, `plugin_hub_entry_template` and `plugin_hub_entry_template_secret` with the columns, types, nullability, uniqueness and indexes defined in data-model.md for `plugin_hub_entry.id`, `plugin_hub_entry.uid`, `plugin_hub_entry.account_id`, `plugin_hub_entry.plugin_id`, `plugin_hub_entry.version`, `plugin_hub_entry.plugin_type`, `plugin_hub_entry.has_backend`, `plugin_hub_entry.signature_level`, `plugin_hub_entry.signing_key_fingerprint`, `plugin_hub_entry.artifact_url`, `plugin_hub_entry.artifact_sha256`, `plugin_hub_entry.artifact_size`, `plugin_hub_entry.manifest`, `plugin_hub_entry.manifest_json`, `plugin_hub_entry.review_summary`, `plugin_hub_entry.template_digest`, `plugin_hub_entry.status`, `plugin_hub_entry.submitted_by`, `plugin_hub_entry.submitted_by_id`, `plugin_hub_entry.submitted_at`, `plugin_hub_entry.approved_by`, `plugin_hub_entry.approved_by_id`, `plugin_hub_entry.approved_at`, `plugin_hub_entry.approved_artifact_sha256`, `plugin_hub_entry.approved_template_digest`, `plugin_hub_entry.revoked_by`, `plugin_hub_entry.revoked_at`, `plugin_hub_entry.revoke_reason`; `plugin_hub_entry_template.entry_id`, `plugin_hub_entry_template.account_id`, `plugin_hub_entry_template.name`, `plugin_hub_entry_template.url`, `plugin_hub_entry_template.basic_auth`, `plugin_hub_entry_template.basic_auth_user`, `plugin_hub_entry_template.json_data`, `plugin_hub_entry_template.secure_field_names`, `plugin_hub_entry_template.digest_salt`; `plugin_hub_entry_template_secret.entry_id`, `plugin_hub_entry_template_secret.account_id`, `plugin_hub_entry_template_secret.name`, `plugin_hub_entry_template_secret.encrypted_value`
- [X] T009 [P] Create `pkg/services/sqlstore/migrations/pluginhub/trust_mig.go` adding tables `plugin_hub_signing_key`, `plugin_hub_artifact_host` and `plugin_hub_internal_plugin` as defined in data-model.md for `plugin_hub_signing_key.id`, `plugin_hub_signing_key.account_id`, `plugin_hub_signing_key.fingerprint`, `plugin_hub_signing_key.key_id`, `plugin_hub_signing_key.label`, `plugin_hub_signing_key.origin`, `plugin_hub_signing_key.public_key`, `plugin_hub_signing_key.encrypted_private_key`, `plugin_hub_signing_key.state`, `plugin_hub_signing_key.created_by`, `plugin_hub_signing_key.created_at`, `plugin_hub_signing_key.retired_at`, `plugin_hub_signing_key.revoked_at`, `plugin_hub_signing_key.revoked_by`; `plugin_hub_artifact_host.id`, `plugin_hub_artifact_host.account_id`, `plugin_hub_artifact_host.host`, `plugin_hub_artifact_host.port`, `plugin_hub_artifact_host.internal`, `plugin_hub_artifact_host.created_by`, `plugin_hub_artifact_host.created_at`; `plugin_hub_internal_plugin.account_id`, `plugin_hub_internal_plugin.plugin_id`, `plugin_hub_internal_plugin.created_by`, `plugin_hub_internal_plugin.created_at`
- [X] T010 [P] Create `pkg/services/sqlstore/migrations/pluginhub/stack_mig.go` adding tables `plugin_hub_stack`, `plugin_hub_installation` and `plugin_hub_lease` as defined in data-model.md for `plugin_hub_stack.id`, `plugin_hub_stack.account_id`, `plugin_hub_stack.stack_id`, `plugin_hub_stack.root_url`, `plugin_hub_stack.auto_provision`, `plugin_hub_stack.auto_provision_by`, `plugin_hub_stack.auto_provision_org_id`, `plugin_hub_stack.auto_provision_at`, `plugin_hub_stack.sealing_public_key`, `plugin_hub_stack.encrypted_sealing_private_key`, `plugin_hub_stack.token_hash`, `plugin_hub_stack.state`, `plugin_hub_stack.last_sync_at`; `plugin_hub_installation.id`, `plugin_hub_installation.account_id`, `plugin_hub_installation.stack_id`, `plugin_hub_installation.plugin_id`, `plugin_hub_installation.entry_uid`, `plugin_hub_installation.version`, `plugin_hub_installation.artifact_sha256`, `plugin_hub_installation.origin`, `plugin_hub_installation.installed_by`, `plugin_hub_installation.installed_at`, `plugin_hub_installation.updated_at`, `plugin_hub_installation.pinned_version`, `plugin_hub_installation.pinned_by`, `plugin_hub_installation.pinned_at`, `plugin_hub_installation.datasource_org_id`, `plugin_hub_installation.datasource_uid`, `plugin_hub_installation.last_attempt_at`, `plugin_hub_installation.last_error_code`; `plugin_hub_lease.id`, `plugin_hub_lease.account_id`, `plugin_hub_lease.stack_id`, `plugin_hub_lease.entry_uid`, `plugin_hub_lease.granted_at`, `plugin_hub_lease.expires_at`, `plugin_hub_lease.outcome`, `plugin_hub_lease.reason_code`
- [X] T011 [P] Create `pkg/services/sqlstore/migrations/pluginhub/event_mig.go` adding table `plugin_hub_event` and its three indexes as defined in data-model.md for `plugin_hub_event.id`, `plugin_hub_event.account_id`, `plugin_hub_event.created_at`, `plugin_hub_event.action`, `plugin_hub_event.actor`, `plugin_hub_event.actor_kind`, `plugin_hub_event.plugin_id`, `plugin_hub_event.version`, `plugin_hub_event.entry_uid`, `plugin_hub_event.stack_id`, `plugin_hub_event.outcome`, `plugin_hub_event.reason_code`, `plugin_hub_event.detail`
- [X] T012 Create `pkg/services/sqlstore/migrations/pluginhub/migrations.go` exposing `AddMigration(mg)` that runs T008–T011, register it in `pkg/services/sqlstore/migrations/migrations.go`, and update the golden list `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` so `migration_ids_golden_test.go` passes
- [X] T013 Create `HUB/store/store.go`: the store is obtainable only as `ForAccount(accountID)`, every query carries the account predicate, there is no unscoped query API, and every miss (including another account's row) returns the same not-found error (R5, FR-003)
- [X] T014 [P] Implement `HUB/store/entry.go`: insert-once entry (no update method for anything but lifecycle columns, FR-009), get by `plugin_hub_entry.uid` (data-model.md), list filtered by `plugin_hub_entry.status` / plugin ID / submitter, and duplicate detection on the unique `(account_id, plugin_id, version)` index mapped to `duplicate_version`
- [X] T015 [P] Implement `HUB/store/signing_key.go`: insert, list, lookup by `plugin_hub_signing_key.key_id` and by `plugin_hub_signing_key.fingerprint`, state change limited to the transitions drawn for `plugin_hub_signing_key.state` in data-model.md, and no method that returns `plugin_hub_signing_key.encrypted_private_key` except one used by the signer
- [X] T016 [P] Implement `HUB/store/artifact_host.go`: insert, list, delete of registered hosts with `plugin_hub_artifact_host.host`, `plugin_hub_artifact_host.port` and `plugin_hub_artifact_host.internal` stored as data-model.md defines (normalisation is done by the caller, T028)
- [X] T017 [P] Implement `HUB/store/event.go`: append and paged query only — no update or delete path (data-model.md `plugin_hub_event`), with filters matching the `/events` parameters in contracts/plugin-hub-api.yaml
- [X] T018 [P] Implement `HUB/store/stack.go`: upsert of the local stack row keyed by `plugin_hub_stack.stack_id` (`[environment] stack_id` or `local`, R1) with `plugin_hub_stack.root_url` and `plugin_hub_stack.state`, get, and list
- [X] T019 Add `TestIntegration*` store tests (database matrix, short-mode guard per `contribute/backend/style-guide.md`) in `HUB/store/entry_test.go`, `HUB/store/signing_key_test.go`, `HUB/store/artifact_host_test.go`, `HUB/store/event_test.go` and `HUB/store/stack_test.go`, including: a row written for account A is not-found through `ForAccount("B")` with an identical error, duplicate `(plugin_id, version)` is rejected, and events cannot be updated or deleted

### Gate, permissions, audit

- [X] T020 [P] Implement `HUB/gate.go`: `Enabled(ctx)` true only when the `pluginHub` toggle is on, `licensing.Licensing.FeatureEnabled("pluginHub")` is true and `[plugin_hub] account_id` is set (log an error and stay disabled if it is missing), plus an HTTP middleware answering 404 when closed and a second middleware answering 404 for authority-only routes when `catalog_url` is set (R3, R4); test with `licensingtest` in `HUB/gate_test.go`
- [X] T021 [P] Implement `HUB/accesscontrol.go`: the five new actions, the four new fixed roles with the default grants and the exact curator role description from contracts/rbac-and-settings.md (FR-016), global evaluators, and role declaration only when the gate is open; assert in `HUB/accesscontrol_test.go` that the curator role contains no trust or sign action (FR-046)
- [X] T022 Implement `HUB/audit/recorder.go` (R18): one `plugin_hub_event` row plus one `auditing.Event` per action, with `plugin_hub_event.action`, `plugin_hub_event.actor_kind` and `plugin_hub_event.outcome` restricted to the values data-model.md lists, `plugin_hub_event.reason_code` mandatory for security refusals, and `plugin_hub_event.detail` built only from an allow-listed struct (never from a request body); cover in `HUB/audit/recorder_test.go` (depends on T017)

### Trust domains in the `pkg/plugins` module

- [X] T023 Add `TrustDomain` (`grafana` / `account`), `TrustedKeyResolver` and `AccountKeySource` to `pkg/plugins/ifaces.go` and the `TrustDomain` field to `plugins.Signature` in `pkg/plugins/models.go` exactly as data-model.md "Existing models touched" describes (`plugins.Signature.TrustDomain` is set by the calculator, never read from a manifest)
- [X] T024 Change `pkg/plugins/manager/signature/manifest.go` to resolve the key through `TrustedKeyResolver` and apply the rules of contracts/signed-manifest.md ("Trust domains", "Verification outcome"): Grafana-domain behaviour unchanged for all existing signature types; account domain valid only for `signatureType == private`, `signedByOrg == account_id`, non-empty exact-match `rootUrls` and a non-revoked key; add the optional `signature.PluginManifest.Assets` field (data-model.md "Existing models touched") which the Grafana domain ignores; extend `pkg/plugins/manager/signature/manifest_test.go` with the collision, wrong-level, wrong-account, wrong-root-URL and revoked-key cases of quickstart.md §5 (depends on T023)
- [X] T025 Implement `TrustedKeyResolver` in `pkg/services/pluginsintegration/keyretriever/retriever.go` (R14 resolution order: Grafana keys first; account keys only if no Grafana key has that ID, matched by key ID and full fingerprint; an ID in both domains or in two account keys fails closed; account domain not consulted when the gate is closed) and add an **account-only** resolver constructor for Hub's own verification; cover in `pkg/services/pluginsintegration/keyretriever/retriever_test.go` (depends on T023)
- [X] T026 [P] Extend `pkg/plugins/storage/fs.go` with extraction limits (total unpacked bytes, file count, per-file size) enforced while copying rather than from zip headers (R12, FR-024), keeping the existing `os.Root` confinement and symlink checks; add limit, `../` and escaping-symlink cases to `pkg/plugins/storage/fs_test.go`

### Keyring read side (single pre-established key)

- [X] T027 Implement `HUB/keyring/keyring.go`: import of an armored OpenPGP public key as an `imported`, `active` key (`plugin_hub_signing_key.origin`, `plugin_hub_signing_key.state` per data-model.md), refusal when the key ID exists in the Grafana key domain or the fingerprint/key ID already exists in the account, list, and the `plugins.AccountKeySource` implementation that returns keys with their state and is a no-op when the gate is closed; cover in `HUB/keyring/keyring_test.go` (depends on T015, T023)

### Fetcher and verifier

- [X] T028 [P] Implement `HUB/fetch/allowlist.go`: the effective permitted set = artifact store host ∪ `[plugin_hub] allowed_hosts` ∪ registered `plugin_hub_artifact_host` rows, with provenance (`artifact_store` / `config` / `registered`) and per-host `internal` flag, exact lower-cased IDNA-normalised host and port comparison, no wildcard or suffix matching (R11)
- [X] T029 Implement `HUB/fetch/client.go`, the single client for every server-side Hub request, with every rule of R11: https only, no userinfo, allowlist check, full re-check on each of at most 3 redirects, `net.Dialer.Control` IP guard after DNS resolution (loopback, link-local, metadata, unspecified, multicast and own listener addresses always refused; private/unique-local/CGNAT only for `internal` hosts), no environment proxy, streaming SHA-256 into a 0600 file under `<data>/plugin-hub/quarantine/`, byte cap from `max_artifact_size`, idle and total timeouts, artifact-store token attached only to the store host, and a reason code as the only error detail returned (depends on T028)
- [X] T030 Add `HUB/fetch/client_test.go` and `HUB/fetch/allowlist_test.go` using `httptest` TLS servers covering every row of quickstart.md §4 that concerns fetching, asserting the unpermitted server receives no request (SC-009)
- [X] T031 Implement `HUB/verify/verify.go` (R12, contracts/signed-manifest.md "Hub-specific additions"): stage under `<data>/plugin-hub/staging/<random>/`, extract with the limits of T026, verify with the account-only resolver, check `plugin`/`version` against `plugin.json`, fetch each manifest asset through the fetch client and compare with its `files` digest before writing it into the staged tree, return the verified metadata (plugin ID, version, type, backend flag, key fingerprint, digest, size, parsed manifest, per-asset permitted flag), map failures to reason codes, and remove the staging directory on any failure (depends on T025, T026, T029)
- [X] T032 Add `HUB/verify/verify_test.go` with signed fixture archives covering: valid; missing manifest; altered file; unlisted file; unknown, retired and revoked key; Grafana-signed artifact refused by the account-only resolver; asset on a non-permitted host; asset digest mismatch; oversize archive — each asserting the reason code and that nothing remains in staging

### API shell and wiring

- [X] T033 Create `HUB/api/api.go` (route group `/api/plugin-hub` registered through `routing.RouteRegister`, gate and authority-only middlewares from T020, signed-in requirement, mapping of Hub errors to `ErrorResponse` with a fixed message per reason code and an identical 404 body for missing, invisible and other-account objects) and `HUB/api/dto.go` (response types mirroring contracts/plugin-hub-api.yaml; no type has a field able to carry a template secret value or a private key)
- [X] T034 Add `GET /keys` and `POST /keys` (import of a public key only in this phase) to `HUB/api/keys.go` with `plugins.catalog.trust:read` / `plugins.catalog.trust:write`, `key_add` audit events, swagger annotations, and tests in `HUB/api/keys_test.go` (403 for a curator, 409 on Grafana key-ID collision, 404 when the gate is closed) (depends on T022, T027, T033)
- [X] T035 [P] Create `HUB/pluginhubtest/fakes.go` with fakes for the Hub service, gate, fetch client, verifier and audit recorder for use by other packages' tests
- [X] T036 Create `HUB/service.go` with the Wire provider that builds the store, gate, RBAC registration, audit recorder, keyring, fetch client, verifier and API routes and upserts the local `plugin_hub_stack` row at start; add it and the `AccountKeySource`/`TrustedKeyResolver` bindings to `pkg/services/pluginsintegration/pluginsintegration.go` and `pkg/server/wire.go`; run `make gen-go` and `go mod tidy` (promotes `ProtonMail/go-crypto` and `golang.org/x/crypto` to direct requirements)
- [X] T037 [P] Add a "Plugin Hub" navigation item next to the existing `plugins` item in `pkg/services/navtree/navtreeimpl/admin.go`, shown only when the gate is open and the user holds at least one Hub permission, with a case in `pkg/services/navtree/navtreeimpl/navtree_test.go`
- [X] T038 [P] (frontend PR) Create `FE/routes.tsx` (lazy routes, returned only when `isPluginHubEnabled()`), register it in `public/app/routes/routes.tsx`, and create `FE/components/TrustBadge.tsx` ("Verified by Grafana" / "Verified by your account", strings through `@grafana/i18n`) with `FE/components/TrustBadge.test.tsx`

**Checkpoint**: Foundation ready — an account admin can import a signing key through the API, and Hub can fetch and verify an account-signed archive. User story work can begin.

---

## Phase 3: User Story 1 - Submit an internal plugin for review (Priority: P1) 🎯 MVP

**Goal**: A holder of `plugins.catalog:submit` submits a signed plugin version by URL; a `submitted` entry is created from verified content only and is visible to the author and curators.

**Independent Test**: quickstart.md §1 — a valid submission returns 201 `submitted`/`private`; duplicate, bad-signature, reserved-ID and no-permission submissions are refused with the listed reason and create no entry.

### Tests for User Story 1

- [X] T039 [P] [US1] Add `HUB/catalog/submit_test.go`: valid submission stores only verified metadata; nothing descriptive is accepted from the caller; each failing check of acceptance scenarios 1.2, 1.3 and 1.5 yields its reason code and no row; a submission signed with a `retired` key is refused; staged content is gone afterwards
- [X] T040 [P] [US1] Add `HUB/api/entries_test.go`: 403 without `plugins.catalog:submit` and no success event; visibility of `submitted` entries (submitter, curator, trust reader see them; another signed-in user and another account get the same 404); 404 for every route with the gate closed; 404 for `POST /entries` on a member stack; error bodies never contain upstream error text
- [X] T041 [P] [US1] (frontend PR) Add `FE/pages/SubmitEntry.test.tsx` and `FE/pages/EntryDetails.test.tsx` following the `frontend-testing-strategy` skill: submitting shows the new entry as "submitted"; a refusal shows the reason message; the page is not reachable without the submit permission

### Implementation for User Story 1

- [X] T042 [US1] Implement `HUB/catalog/identity.go`: the plugin-ID checks of R7 (core/bundled in the registry; installed locally with a Grafana-domain signature; exists on grafana.com via `repo.Service` unless `isolated`, failing closed on any answer other than found / clean not-found) returning `plugin_id_reserved`
- [X] T043 [P] [US1] Implement `HUB/catalog/summary.go`: build the `plugin_hub_entry.review_summary` JSON (data-model.md) from verified content as R8 lists — manifest fields, file list with digests, `plugin.json` excerpts, artifact URL and host, asset URLs with the non-permitted flag
- [X] T044 [US1] Implement `HUB/catalog/submit.go` (R6): fetch → verify (T031) → require an `active` key → identity checks (T042) → insert the entry with `plugin_hub_entry.status` = `submitted` and `plugin_hub_entry.signature_level` taken from verification (data-model.md "Validation at insert"), record `submit` audit events for success and refusals, delete staged content (depends on T042, T043)
- [X] T045 [US1] Implement `HUB/catalog/read.go`: list and get-by-UID applying the visibility rule of data-model.md `plugin_hub_entry` "Visibility" (FR-010) inside the query, returning not-found for anything the caller may not see
- [X] T046 [US1] Add `POST /entries`, `GET /entries` and `GET /entries/{uid}` to `HUB/api/entries.go` per contracts/plugin-hub-api.yaml (`SubmitEntryCommand` accepts `artifactUrl` only in this phase), with swagger annotations (depends on T044, T045)
- [X] T047 [US1] (frontend PR) Add `submitEntry`, `listEntries` and `getEntry` endpoints with cache tags to `FE/api/pluginHubApi.ts`
- [X] T048 [P] [US1] (frontend PR) Create `FE/components/SubmissionList.tsx`: table of the caller's entries with plugin ID, version, status and `TrustBadge`
- [X] T049 [US1] (frontend PR) Create `FE/pages/SubmitEntry.tsx`: artifact URL form, fixed-message error display by reason code, and the caller's submissions via `SubmissionList` (depends on T047, T048)
- [X] T050 [P] [US1] (frontend PR) Create `FE/pages/EntryDetails.tsx`: entry metadata, status, signature level/trust badge, artifact source and digest; plugin-supplied text rendered as text only (depends on T047)

**Checkpoint**: User Story 1 is functional and testable on its own (quickstart.md §1).

---

## Phase 4: User Story 2 - Review and approve a submission (Priority: P1)

**Goal**: A curator sees everything needed to decide, then approves or declines; approval is bound to the reviewed digest; the submitter can never approve their own entry; revoked is final.

**Independent Test**: quickstart.md §2 — review view shows summary and `previousApproved: null` for a first version; self-approval → 403 `self_approval`; concurrent decisions → exactly one succeeds; no operation can change an entry's artifact, URL or template.

### Tests for User Story 2

- [X] T051 [P] [US2] Add `HUB/catalog/lifecycle_test.go`: only the transitions drawn in data-model.md `plugin_hub_entry` "State machine" succeed; self-approval is refused for every caller including Grafana admins; two concurrent decisions produce exactly one success and one `conflict`; approve with an `artifactSha256` different from the entry's is refused; `approved_*` columns are filled on approval
- [X] T052 [P] [US2] Add `HUB/catalog/review_test.go`: review data matches the stored summary; diff against the highest approved version (files added/removed/changed, permission and route differences, backend flag change); `previousApproved` and `diff` are null for a first version
- [X] T053 [P] [US2] Add `HUB/api/review_test.go`: 403 for non-curators on review/approve/decline/revoke; 404 on member stacks; `/events` readable only with `plugins.catalog:curate` or `plugins.catalog.trust:read`; no route exists that updates an entry
- [X] T054 [P] [US2] (frontend PR) Add `FE/pages/ReviewQueue.test.tsx`, `FE/pages/ReviewEntry.test.tsx` and `FE/components/ManifestDiff.test.tsx`: queue lists submitted entries; review view shows files, permissions, backend flag, source and diff or "first version"; the approve dialog shows the FR-016 statement; a `self_approval` refusal is displayed

### Implementation for User Story 2

- [X] T055 [US2] Add conditional lifecycle updates to `HUB/store/entry.go` (R9): single `UPDATE … WHERE uid AND account_id AND status = ?` statements for approve, decline and revoke that set `plugin_hub_entry.approved_by`, `plugin_hub_entry.approved_by_id`, `plugin_hub_entry.approved_at`, `plugin_hub_entry.approved_artifact_sha256`, `plugin_hub_entry.approved_template_digest`, `plugin_hub_entry.revoked_by`, `plugin_hub_entry.revoked_at` and `plugin_hub_entry.revoke_reason` as data-model.md defines; zero rows affected is `conflict`; add matching `TestIntegration*` cases to `HUB/store/entry_test.go`
- [X] T056 [US2] Implement `HUB/catalog/lifecycle.go`: approve (identity check against `plugin_hub_entry.submitted_by_id` before the update, digest the curator reviewed must equal the entry's), decline, revoke, each recording an audit event (including refusals with reason) and publishing an in-process "entry changed" notification that later phases subscribe to (depends on T055)
- [X] T057 [P] [US2] Implement `HUB/catalog/review.go`: `EntryReview` built from the stored `review_summary` plus the on-read comparison of R8 against the highest approved version of the same plugin
- [X] T058 [US2] Add `GET /entries/{uid}/review` and `POST /entries/{uid}/approve|decline|revoke` to `HUB/api/review.go` per contracts/plugin-hub-api.yaml (`plugins.catalog:curate`, authority-only, `NoteCommand` with the contract's length limit), with swagger annotations (depends on T056, T057)
- [X] T059 [P] [US2] Add `GET /events` to `HUB/api/events.go` per contracts/plugin-hub-api.yaml (`Event` DTO; `plugins.catalog:curate` or `plugins.catalog.trust:read`)
- [X] T060 [US2] (frontend PR) Add `getEntryReview`, `approveEntry`, `declineEntry`, `revokeEntry` and `listEvents` endpoints to `FE/api/pluginHubApi.ts`, invalidating entry tags
- [X] T061 [P] [US2] (frontend PR) Create `FE/components/ManifestDiff.tsx`: files, permissions, routes and backend-flag differences, or a "first version" state
- [X] T062 [P] [US2] (frontend PR) Create `FE/pages/ReviewQueue.tsx`: submitted entries for holders of `plugins.catalog:curate` (depends on T060)
- [X] T063 [US2] (frontend PR) Create `FE/pages/ReviewEntry.tsx`: manifest summary, file list, requested permissions, backend flag, source and assets (flagging non-permitted ones), `ManifestDiff`, approve / decline / revoke actions with a note, and an approve confirmation stating that approval lets the plugin's code, including backend code, run on every stack that installs it (FR-016); add the route in `FE/routes.tsx` (depends on T060, T061)

**Checkpoint**: User Stories 1 and 2 work together: submit → review → approve/decline/revoke, fully audited.

---

## Phase 5: User Story 3 - Install an approved plugin into a stack (Priority: P1)

**Goal**: A holder of `plugins:install` installs an approved entry in one action; exactly the reviewed artifact is fetched, verified and loaded with rollback; the catalog shows private and public plugins side by side; opted-in stacks install on approval.

**Independent Test**: quickstart.md §3 — approved entry installs and loads with a valid `private` signature; submitted/revoked entries → 409 `entry_not_approved`; swapped artifact → 400 `artifact_digest_mismatch` with nothing left behind; public install API on a Hub-managed ID → 409; toggle off → 404 and existing plugins unaffected.

### Tests for User Story 3

- [X] T064 [P] [US3] Extend `pkg/plugins/manager/installer_test.go`: `AddVerified` moves a staged directory into the plugins path and loads it; when the new version fails to load or start, the previous version's files are restored and it is running again; `Add` behaviour is unchanged
- [X] T065 [P] [US3] Add `HUB/install/install_test.go`: install refused for non-approved and other-account entries; digest mismatch leaves the plugins path untouched and records a `refused` event with reason; unpermitted source makes no fetch; entry revoked between verification and swap is not left loaded (R9); plugin ID present from a non-account trust domain is refused; no lease available → `rate_limited`; uninstall removes plugin and row
- [X] T066 [P] [US3] Add `HUB/install/reconciler_test.go` using `testing/synctest` (no sleeps): an approval installs on an opted-in stack and not on an opted-out one; only entries approved after opt-in are auto-provisioned; an installation recorded in the database but missing on this replica's disk is installed; the reconciler does not start with the gate closed; expired leases are marked `expired`
- [X] T067 [P] [US3] Add `HUB/api/installations_test.go` and a case in `pkg/api/plugins_test.go`: 403 without `plugins:install`; Hub install/uninstall unavailable when `plugin_admin_enabled = false`; `POST /api/plugins/:pluginId/install` and `/uninstall` answer 409 for a Hub-managed ID and behave as before for any other ID and with the gate closed (FR-002)
- [X] T068 [P] [US3] (frontend PR) Add tests in `public/app/features/plugins/admin/pages/Browse.test.tsx`, `FE/pages/EntryDetails.test.tsx` and `FE/pages/StackSettings.test.tsx`: private entries appear in Browse with "Verified by your account" and link to the Hub details page, public plugins show "Verified by Grafana", Browse is unchanged with the toggle off; install action visible only with `plugins:install`; auto-provisioning switch reflects and updates the stack

### Implementation for User Story 3

- [X] T069 [US3] Add `AddVerified(ctx, pluginID, version, stagedDir)` to `plugins.Installer` in `pkg/plugins/ifaces.go` and implement it in `pkg/plugins/manager/installer.go` (R10): keep the previous version aside, move the verified staged directory into the plugins path, load, and on any failure restore and reload the previous version; update `pkg/plugins/manager/pluginfakes/fakes.go`
- [X] T070 [P] [US3] Implement `HUB/store/installation.go` with `TestIntegration*` cases in `HUB/store/installation_test.go`: upsert/get/list/delete keyed by the unique `(account_id, stack_id, plugin_id)`, with `plugin_hub_installation.origin`, `plugin_hub_installation.entry_uid`, `plugin_hub_installation.version`, `plugin_hub_installation.artifact_sha256`, `plugin_hub_installation.last_attempt_at` and `plugin_hub_installation.last_error_code` as data-model.md defines
- [X] T071 [P] [US3] Implement `HUB/store/lease.go` with `TestIntegration*` cases in `HUB/store/lease_test.go`: grant only under the rule stated for `plugin_hub_lease` in data-model.md (entry approved, stack enrolled, fewer than `max_concurrent_installs` live leases) as one atomic statement, close with `plugin_hub_lease.outcome` and `plugin_hub_lease.reason_code`, and expire past `plugin_hub_lease.expires_at`
- [X] T072 [US3] Implement `HUB/install/lease.go`: a `LeaseSource` interface with the local (authority) implementation that takes a lease from T071 the same way a member would (depends on T071)
- [X] T073 [US3] Implement `HUB/install/install.go` — the single install flow used by manual install, auto-provisioning and updates (R13): entry must be `approved` and of this account → R7 collision check against the registry → lease → fetch from a permitted source → archive SHA-256 must equal `plugin_hub_entry.approved_artifact_sha256` → verify (T031) → re-read entry status → `AddVerified` → re-read status and roll back if no longer approved (R9) → write the installation row; on any failure nothing from the artifact is left in the plugins path or staging, the lease is closed with the reason, `last_error_code` is set and a `refused`/`failed` event is recorded (depends on T069, T070, T072)
- [X] T074 [US3] Implement `HUB/install/uninstall.go`: remove a Hub-installed plugin through the installer, delete the installation row, record an `uninstall` event (depends on T070)
- [X] T075 [P] [US3] Implement `HUB/install/stack.go`: read the local stack and change `plugin_hub_stack.auto_provision`, recording `plugin_hub_stack.auto_provision_by`, `plugin_hub_stack.auto_provision_org_id` and `plugin_hub_stack.auto_provision_at` (data-model.md) and an `auto_provision_change` event
- [X] T076 [US3] Implement `HUB/install/reconciler.go` as a dskit background service started only when the gate is open (R13): run every `update_check_interval` and on "entry changed"/install notifications; in this phase compute (a) installations recorded but missing or different on this replica's disk and (b) for an opted-in stack, the highest approved version of each not-installed plugin approved after opt-in; apply each through T073; garbage-collect the quarantine cache and expire leases (depends on T073, T075)
- [X] T077 [US3] Register the reconciler in `pkg/registry/backgroundsvcs/background_services.go` and the installer dependency in `HUB/service.go`, then run `make gen-go` (depends on T076)
- [X] T078 [US3] Add `POST /entries/{uid}/install`, `GET /installations`, `DELETE /installations/{pluginId}`, `GET /stack` and `PUT /stack` to `HUB/api/installations.go` per contracts/plugin-hub-api.yaml (`plugins:install`; unavailable when `plugin_admin_enabled = false`), with swagger annotations (depends on T073, T074, T075)
- [X] T079 [US3] Make `InstallPlugin` and `UninstallPlugin` in `pkg/api/plugins.go` answer 409 when the plugin ID has a Hub installation on this stack, through a small interface implemented by Hub, with no behaviour change when the gate is closed (contracts/rbac-and-settings.md "Existing endpoints with changed behaviour")
- [X] T080 [US3] (frontend PR) Add `installEntry`, `listInstallations`, `uninstallPlugin`, `getStack` and `updateStack` endpoints to `FE/api/pluginHubApi.ts`
- [X] T081 [US3] (frontend PR) Merge approved private entries into the catalog list in `public/app/features/plugins/admin/pages/Browse.tsx` and `public/app/features/plugins/admin/components/PluginListItem.tsx` as a separate data source for the list when `isPluginHubEnabled()`: show `TrustBadge` on every item, link private entries to the Hub details route, and never merge a private entry into a public plugin's card (R20, acceptance 3.6) (depends on T080)
- [X] T082 [P] [US3] (frontend PR) Add install and uninstall actions and the installation state to `FE/pages/EntryDetails.tsx`, gated on `plugins:install`, showing the fixed refusal message for each reason code (depends on T080)
- [X] T083 [P] [US3] (frontend PR) Create `FE/pages/StackSettings.tsx`: the stack's Hub installations (version, origin, last error) and the auto-provisioning switch; add the route in `FE/routes.tsx` (depends on T080)

**Checkpoint**: MVP complete on a single instance — submit → approve → install, with auto-provisioning for the local stack (quickstart.md §1–§3).

---

## Phase 6: User Story 3 (continued) - Fleet provisioning to member stacks (Priority: P1, after MVP)

**Goal**: Other instances of the account enrol as member stacks, pull a snapshot from the catalog authority, install under per-account leases and report per-stack outcomes (FR-025, SC-002, acceptance 3.7 across instances).

**Independent Test**: quickstart.md §8 — an opted-in member installs an entry approved on the authority within a few sync intervals and the authority shows a per-stack outcome; a member that is not opted in installs nothing; with `max_concurrent_installs = 1` installs proceed one lease at a time; a member whose authority is unreachable keeps running, shows a stale warning and installs nothing new.

### Tests for Fleet provisioning

- [X] T084 [P] [US3] Add `HUB/stacksync/authority_test.go`: bearer token maps to exactly one `(account_id, stack_id)`; unknown, other-account and removed-stack tokens are indistinguishable 401s; the token is accepted on the three sync routes only; snapshots contain only `approved`/`revoked` entries and no secret values or private keys; lease → 409 for a non-approved entry and 429 with `Retry-After` at the limit; reports are idempotent and ignore any `stackId`/`accountId` in the body; unreported leases expire (with `testing/synctest`)
- [X] T085 [P] [US3] Add `HUB/stacksync/member_test.go` with `testing/synctest`: jittered poll; key state changes applied before entries in the same sync; replicated rows replaced transactionally; three missed polls set the stale flag and block new installs while installed plugins keep running; a 429 is retried after `Retry-After` and records no failure; redirects from the authority are not followed

### Implementation for Fleet provisioning

- [X] T086 [US3] Implement `HUB/stacksync/enrol.go` and `HUB/api/stacks.go`: `POST /stacks` (issue a sync token shown once, store only `plugin_hub_stack.token_hash`, register `plugin_hub_stack.sealing_public_key`), `DELETE /stacks/{stackId}` (set `plugin_hub_stack.state` to `removed`), `GET /stacks` with per-stack installations and outcomes, per contracts/plugin-hub-api.yaml, with `stack_enrol`/`stack_remove` events; extend `HUB/store/stack.go` accordingly
- [X] T087 [US3] Implement `HUB/stacksync/authority.go`: the `snapshot`, `leases` and `reports` routes under `/api/plugin-hub/stack-sync` exactly as contracts/stack-sync.md specifies (token authentication outside Grafana RBAC, cursor, lease grant through T071, idempotent reports stored with the reporting stack's ID, `plugin_hub_stack.last_sync_at` updated) (depends on T086)
- [X] T088 [US3] Implement `HUB/stacksync/member.go`: on a member (`catalog_url` set) generate the X25519 sealing key pair on first start (`plugin_hub_stack.sealing_public_key`, `plugin_hub_stack.encrypted_sealing_private_key` encrypted with `secrets.Service`), poll the snapshot every `sync_interval` ± 20% over https to the configured host with `catalog_token` and no redirects, replace replicated entry/key/host/internal rows transactionally with key states first, track staleness, and send reports (leases, stack state, installations, events) (depends on T087)
- [X] T089 [US3] Add the member `LeaseSource` to `HUB/install/lease.go` (lease from the authority before every Hub install; retry on 429; abort on `entry_not_approved`) and select it in `HUB/service.go` when `catalog_url` is set; make the reconciler in `HUB/install/reconciler.go` skip new installs while the snapshot is stale (depends on T088)
- [X] T090 [P] [US3] (frontend PR) Show `snapshotStale` and the member's sealing public key (for enrolment) in `FE/pages/StackSettings.tsx`, and create `FE/components/FleetStatus.tsx` listing per-stack outcome from `GET /stacks` on `FE/pages/ReviewEntry.tsx`; add `listStacks` to `FE/api/pluginHubApi.ts`

**Checkpoint**: Fleet provisioning works across two instances (quickstart.md §8).

---

## Phase 7: User Story 4 - Turnkey install with a shared configuration template (Priority: P2)

**Goal**: A data-source plugin version carries a template; everyone who can read the entry sees its non-secret settings and secret field names only; install creates a ready, Hub-managed, read-only data source.

**Independent Test**: quickstart.md §6 — the secret marker value never appears in any response, event or log for any role; a template on a panel plugin → 400 `template_not_datasource`; install creates a working read-only data source that cannot be edited or deleted through the data source API; Hub uninstall removes plugin and data source.

### Tests for User Story 4

- [X] T091 [P] [US4] Add `HUB/template/template_test.go`: validation (data-source plugins only, `access` fixed to `proxy`); secrets stored only as `secrets.Service` ciphertext; the digest changes when any non-secret setting, secret name or secret value changes and is not computable without the salt
- [X] T092 [P] [US4] Add `HUB/api/secrets_leak_test.go`: submit a template with a marker secret, then as author, curator, installer, trust admin and Viewer call every Hub GET route (list, detail, review, events, installations, stacks, sync snapshot) and capture logger, audit recorder and metrics output — the marker is never present (SC-008)
- [X] T093 [P] [US4] Add `HUB/template/datasource_test.go`: install creates a `ReadOnly` data source with a deterministic UID in the installer's organization (or the opt-in organization for auto-provisioning); `template_digest_mismatch` aborts the install; uninstall deletes the data source and its credentials; sealed secrets open only with the enrolled stack's key
- [X] T094 [P] [US4] (frontend PR) Add `FE/components/TemplatePreview.test.tsx` and template cases in `FE/pages/SubmitEntry.test.tsx`: secret inputs are never pre-filled; preview shows non-secret settings and secret field names only

### Implementation for User Story 4

- [X] T095 [P] [US4] Implement `HUB/store/template.go` with `TestIntegration*` cases in `HUB/store/template_test.go`: insert-once template and secrets in the same transaction as the entry (`plugin_hub_entry_template.name`, `plugin_hub_entry_template.url`, `plugin_hub_entry_template.basic_auth`, `plugin_hub_entry_template.basic_auth_user`, `plugin_hub_entry_template.json_data`, `plugin_hub_entry_template.secure_field_names`, `plugin_hub_entry_template.digest_salt`, `plugin_hub_entry_template_secret.name`, `plugin_hub_entry_template_secret.encrypted_value` per data-model.md); the secret read method is separate and is called only by T099 and T101
- [X] T096 [US4] Implement `HUB/template/template.go` (R16): validate `TemplateInput`, encrypt each secret with `secrets.Service.Encrypt`, and compute `plugin_hub_entry.template_digest` by the formula given under `plugin_hub_entry_template` in data-model.md (depends on T095)
- [X] T097 [US4] Accept `template` in `HUB/catalog/submit.go` and `HUB/api/entries.go`: reject with `template_not_datasource` unless the verified `plugin_type` is `datasource`, store template and digest with the entry, add non-secret settings and secret field names to the review summary in `HUB/catalog/summary.go`, and exclude the submit request body from request logging (depends on T096)
- [X] T098 [US4] Add `TemplatePreview` to the `Entry` DTO in `HUB/api/dto.go` (`secureFields` name → `true` only) and add template setting / secret-name differences to `HUB/catalog/review.go`, reporting changed secret values by name only via the keyed digest (R8)
- [X] T099 [US4] Implement `HUB/template/datasource.go` and call it from `HUB/install/install.go` and `HUB/install/uninstall.go`: before the swap confirm the template digest equals `plugin_hub_entry.approved_template_digest` (`template_digest_mismatch`); after load create the data source through `datasources.DataSourceService` with `ReadOnly = true` and a deterministic UID in the organization R16 names, recording `plugin_hub_installation.datasource_org_id` and `plugin_hub_installation.datasource_uid`; delete it on uninstall and offer removal for installations of a revoked entry (FR-039) (depends on T096)
- [X] T100 [US4] Verify that every data-source write path honours `ReadOnly` — `pkg/api/datasources.go`, `pkg/services/provisioning/datasources/` and `pkg/registry/apis/datasource/` — and add a guard plus a test wherever one does not, so a template-created data source cannot be edited, redirected or deleted outside Hub (R16 "To verify during implementation", FR-037)
- [X] T101 [US4] Deliver template secrets to members in `HUB/stacksync/authority.go` and `HUB/stacksync/member.go`: `sealedTemplateSecrets` in the lease response sealed with `nacl/box` to the stack's `plugin_hub_stack.sealing_public_key`, opened on the member with its encrypted private key, never written to the snapshot or to logs; failure to open reports `failed`/`template_digest_mismatch` (contracts/stack-sync.md) (depends on T099; requires Phase 6)
- [X] T102 [P] [US4] (frontend PR) Create `FE/components/TemplatePreview.tsx` (non-secret settings and secret field names with a "set" marker) and show it in `FE/pages/EntryDetails.tsx` and `FE/pages/ReviewEntry.tsx`; extend `FE/components/ManifestDiff.tsx` with template differences
- [X] T103 [US4] (frontend PR) Add the template editor to `FE/pages/SubmitEntry.tsx` for data-source plugins: name, URL, basic auth, JSON settings and secret fields using `SecretInput` from `@grafana/ui` (set / reset, never pre-filled)

**Checkpoint**: Template installs are turnkey and leak-free (quickstart.md §6).

---

## Phase 8: User Story 5 - Stay current, with pinning for change-controlled stacks (Priority: P2)

**Goal**: Unpinned Hub-installed plugins move to the newest approved version within their major; pinned plugins stay put; failures and revocations never leave a stack worse off.

**Independent Test**: quickstart.md §7 — with 1.0.0 installed, approving 1.1.0 moves the unpinned stack and leaves the pinned one with `updateAvailable`/`updateBlockedBy: pin`; 2.0.0 is not installed automatically; submitted, revoked or failing versions are never installed; a failing new backend leaves the previous version running.

### Tests for User Story 5

- [X] T104 [P] [US5] Add `HUB/install/desired_test.go` — table tests of version selection for every rule in R13 and data-model.md `plugin_hub_installation` "Rules": same-major highest approved; never lower than installed; never across a major; pinned unchanged; installed revoked with/without an eligible successor; pinned to a revoked version; non-semver versions are never auto-update targets
- [X] T105 [P] [US5] Extend `HUB/install/reconciler_test.go` (`testing/synctest`): periodic check applies an update with actor `system` and origin `update`; a failed fetch/verify/start keeps the installed version running and sets `last_error_code`; an approve or revoke notification triggers a pass without waiting for the interval; a pinned installation's version never changes across any sequence of approvals and revocations (SC-011)
- [X] T106 [P] [US5] Add `HUB/install/pin_test.go` and pin cases in `HUB/api/installations_test.go`: pin requires an approved version and `plugins:install`; pinning to a different version installs it; unpin clears the pin; install is refused while pinned; `pin`/`unpin` events recorded
- [X] T107 [P] [US5] (frontend PR) Add `FE/components/PinControl.test.tsx` and `FE/components/RevokedBanner.test.tsx`: pin/unpin interaction, "newer version available" and "blocked by pin / major" states, revoked warning

### Implementation for User Story 5

- [X] T108 [US5] Implement `HUB/install/desired.go`: desired-version computation per R13 using `github.com/Masterminds/semver/v3`, and the derived fields `revoked`, `updateAvailable` and `updateBlockedBy` (data-model.md `plugin_hub_installation` "Derived, not stored")
- [X] T109 [US5] Extend `HUB/install/reconciler.go` to apply T108 for every installation (updates through the same install flow with origin `update`, revoked-version handling of FR-044, no change while `plugin_hub_installation.pinned_version` is set) and record `update` events (depends on T108)
- [X] T110 [US5] Implement `HUB/install/pin.go`: pin and unpin on this stack only, setting `plugin_hub_installation.pinned_version`, `plugin_hub_installation.pinned_by` and `plugin_hub_installation.pinned_at` under the rule in data-model.md (an approved version at the time of pinning; pinning to another version triggers its install), with `pin`/`unpin` events
- [X] T111 [US5] Add `PUT` and `DELETE /installations/{pluginId}/pin` to `HUB/api/installations.go`, return the derived fields in the `Installation` DTO, and make `POST /entries/{uid}/install` refuse while the plugin is pinned and serve as the explicit cross-major path (contracts/plugin-hub-api.yaml) (depends on T108, T110)
- [X] T112 [US5] (frontend PR) Add `pinPlugin` and `unpinPlugin` endpoints to `FE/api/pluginHubApi.ts`
- [X] T113 [P] [US5] (frontend PR) Create `FE/components/PinControl.tsx` (choose an approved version, pin, unpin; gated on `plugins:install`) and use it in `FE/pages/StackSettings.tsx` and `FE/pages/EntryDetails.tsx` (depends on T112)
- [X] T114 [P] [US5] (frontend PR) Create `FE/components/RevokedBanner.tsx` and update-state indicators (`updateAvailable`, `updateBlockedBy`, `lastErrorCode`) in `FE/pages/StackSettings.tsx`; show the revoked warning to stack admins there and to account admins on `FE/pages/ReviewEntry.tsx` through `FleetStatus` (FR-015, FR-044)

**Checkpoint**: Auto-update and pinning behave per quickstart.md §7.

---

## Phase 9: User Story 6 - Manage account signing and trusted sources (Priority: P3)

**Goal**: Account admins — and only they — manage signing keys (generate, import, retire, revoke), sign plugins with a managed key, register artifact hosts and designate internal plugins; isolated deployments make no outside calls.

**Independent Test**: quickstart.md §5 — retire blocks new submissions but not load; revoke blocks install/update and unloads within one reconcile pass and after restart; a curator gets 403 on every trust write; no response carries private key material; an unsigned plugin listed in `internal_plugin_ids` does not load.

### Tests for User Story 6

- [X] T115 [P] [US6] Extend `HUB/keyring/keyring_test.go` and add `HUB/keyring/sign_test.go`: managed key generation stores the private half only as ciphertext; key state transitions follow data-model.md `plugin_hub_signing_key`; the server fills `signatureType`, `signedByOrg`, `keyId`, `time` and ignores caller-supplied values; signing is refused for public, built-in and reserved IDs and for retired/revoked keys; a signed manifest verifies through T024; each signing produces a `sign` event with the file-list digest
- [X] T116 [P] [US6] Add `HUB/api/trust_test.go`: every `/keys`, `/hosts`, `/internal-plugins` write and `/signing/sign` is 403 for a curator and for an installer; trust writes are 404 on a member stack; no response body from any route contains private key material; removing a registered host makes the next fetch from it `source_not_permitted`; configuration-sourced hosts cannot be deleted
- [X] T117 [P] [US6] Add revocation and isolation cases to `HUB/install/reconciler_test.go` and `pkg/services/pluginsintegration/keyretriever/dynamic/dynamic_retriever_test.go`: revoking a key unloads plugins that no longer verify without deleting their files; with `isolated = true` no Grafana key refresh and no grafana.com lookup is attempted; an unsigned plugin whose ID is designated internal stays unsigned and does not load
- [X] T118 [P] [US6] (frontend PR) Add `FE/pages/HubSettings.test.tsx`: keys, hosts, internal IDs and stacks sections render only with `plugins.catalog.trust:read`; write actions only with `plugins.catalog.trust:write`; configuration-sourced hosts are read-only; no private key is ever displayed

### Implementation for User Story 6

- [X] T119 [US6] Extend `HUB/keyring/keyring.go` and `HUB/api/keys.go` (R15): generate a managed Ed25519 OpenPGP key when `POST /keys` has no `publicKey` (private half encrypted with `secrets.Service` into `plugin_hub_signing_key.encrypted_private_key`, never returned or exportable), `POST /keys/{fingerprint}/retire` and `/revoke` following the `plugin_hub_signing_key.state` transitions in data-model.md, `key_retire`/`key_revoke` events, and a "key changed" notification to the reconciler
- [X] T120 [US6] Add `Unload` (no file removal) to `plugins.Installer` in `pkg/plugins/ifaces.go` and `pkg/plugins/manager/installer.go` (data-model.md "Existing models touched"), and make `HUB/install/reconciler.go` re-verify account-signed plugins on a key change and unload those that no longer verify (R15 "Key revocation and running plugins")
- [X] T121 [US6] Implement `HUB/keyring/sign.go` and `POST /signing/sign` in `HUB/api/signing.go` per contracts/plugin-hub-api.yaml `SignCommand` and contracts/signed-manifest.md: sign caller-supplied digests with an active managed key into a clear-signed `MANIFEST.txt`, server-filled fields, ID refusals of R15, `plugins.catalog:sign`, authority-only, audited (depends on T119)
- [X] T122 [P] [US6] Implement `HUB/fetch/hosts.go` and `HUB/api/hosts.go`: `GET /hosts` (registered ∪ configuration hosts with `source`), `POST /hosts` (exact host, no scheme/path/wildcard, normalised as T028 does, `internal` flag), `DELETE /hosts/{id}` (registered only), `host_add`/`host_remove` events, and immediate effect on the allowlist of T028
- [X] T123 [P] [US6] Implement `HUB/store/internal_plugin.go`, `HUB/catalog/internal.go` and `HUB/api/internal_plugins.go` (FR-033): designations seeded from `[plugin_hub] internal_plugin_ids` and edited through `GET /internal-plugins`, `PUT`/`DELETE /internal-plugins/{pluginId}` with `internal_add`/`internal_remove` events; set `internal` on the `Entry` DTO in `HUB/catalog/read.go`; the designation is never read by the signature validator or the unsigned-plugin authoriser
- [X] T124 [US6] Implement isolated mode (R15, FR-032): when `[plugin_hub] isolated = true` make `pkg/services/pluginsintegration/keyretriever/dynamic/dynamic_retriever.go` behave as with `public_key_retrieval_disabled`, and confirm `HUB/catalog/identity.go` skips the grafana.com lookup
- [X] T125 [US6] (frontend PR) Add key, signing-key state, host, internal-plugin and stack-enrolment endpoints to `FE/api/pluginHubApi.ts`
- [X] T126 [US6] (frontend PR) Create `FE/pages/HubSettings.tsx` with sections for signing keys (generate, import, retire, revoke with confirmation of the consequence), artifact hosts (with provenance), internal plugin IDs, and stacks (enrol with a sealing public key, show the sync token once, remove); add the route in `FE/routes.tsx` (depends on T125)

**Checkpoint**: All six user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Telemetry, documentation, generated artefacts and end-to-end validation

- [X] T127 [P] Implement `HUB/metrics/metrics.go` (R17) after reading `contribute/backend/instrumentation.md`: collectors registered once in the service constructor — counters for submissions, decisions, installs and fetch refusals with bounded labels (`outcome`, `trigger`, `reason`), gauges for entries by status, update lag and pin coverage, no `plugin_id`/`version`/URL labels — wired into the catalog, install and fetch packages, with `HUB/metrics/metrics_test.go`
- [X] T128 [P] Implement `HUB/metrics/usagestats.go`: `stats.plugin_hub.*` (entries published, approvals, installs, update lag, pin coverage) registered with `usagestats.Service` only when not `isolated` (FR-048), with a test that nothing is registered when isolated
- [X] T129 [P] Add a feature-off regression test in `HUB/gate_regression_test.go`: with the toggle off or the license lacking the feature, every `/api/plugin-hub/*` route answers 404, the reconciler is not running, account keys are not consulted at load, and the legacy plugin install/uninstall API behaves exactly as before (FR-001, FR-002)
- [X] T130 Run `make swagger-gen` and commit the regenerated OpenAPI/Swagger specs; confirm every operation of contracts/plugin-hub-api.yaml is present and no response schema has a secret-value or private-key field
- [X] T131 (frontend PR) Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`; confirm no Hub component has a hard-coded user-facing string
- [X] T132 [P] (frontend PR) Add one Playwright journey `e2e-playwright/plugin-catalog-suite/plugin-hub.spec.ts` for submit → approve → install against a build whose licensing reports `pluginHub`, using `@grafana/e2e-selectors` (add selectors with the `add-e2e-selectors` skill where missing)
- [X] T133 [P] Write the documentation under `docs/sources/administration/plugin-management/plugin-hub/` following `docs/AGENTS.md`: enablement and settings, roles — stating plainly that approving a plugin authorizes its code, including backend code, to run on every stack that installs it (FR-016) — signing with the account key including legacy first-party plugins (FR-030), artifact hosts and fetch rules, templates, updates and pinning, fleet enrolment, isolated deployments, and that account-signed plugins stop verifying when the gate closes (R4)
- [X] T134 [P] Document the `[plugin_hub]` settings in `docs/sources/setup-grafana/configure-grafana/_index.md`
- [X] T135 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, `pnpm prettier:write` and the automated checks listed in quickstart.md "Automated checks"; fix findings
- [ ] T136 Execute quickstart.md scenarios 1–9 against an Enterprise build and record any deviation as a follow-up; scenario 9 confirms one audit event per action in FR-047 with actor, plugin, version, stack and outcome (SC-010)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — blocks every user story
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on Foundational; needs a submitted entry to act on — created by US1 in practice, or inserted through the store in tests
- **US3 (Phase 5)**: depends on Foundational; needs an approved entry — created by US1 + US2 in practice, or inserted through the store in tests
- **Fleet (Phase 6)**: depends on Phase 5 (install flow, leases, reconciler)
- **US4 (Phase 7)**: depends on US1 (submit), US2 (review/approve) and US3 (install); T101 additionally needs Phase 6
- **US5 (Phase 8)**: depends on US3 (install flow, reconciler)
- **US6 (Phase 9)**: depends on Foundational; T120 needs the reconciler from US3; the stacks section of T126 needs Phase 6
- **Polish (Phase 10)**: after the stories being shipped; T127–T129 can start once US3 is done

### User Story Dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 ─▶ US2 ─▶ US3 (MVP) ─┬─▶ Fleet ─┐
                       │                             ├─▶ US4 ◀──┘ (T101 only)
                       │                             └─▶ US5
                       └─▶ US6 (T120 after US3; stacks UI after Fleet)
```

US1 → US2 → US3 is a lifecycle chain: each story's code is independent of the next and is tested on its own with store-seeded entries, but a manual end-to-end check of a later story uses the earlier ones.

### Within Each User Story

- Test tasks are written first and fail until the implementation lands
- Store → service → API handler → frontend API slice → components → pages
- Backend tasks of a story merge before the story's frontend PR

### Parallel Opportunities

- Phase 1: T002–T006 in parallel after T001
- Phase 2: T008–T011 together; T014–T018 together after T013; T020, T021, T026, T028, T035, T037, T038 alongside; the `pkg/plugins` chain T023 → T024/T025 runs beside the store work
- Within every story, all test tasks marked [P] run together, and frontend tasks run beside backend tasks once the API contract is fixed (it is — contracts/plugin-hub-api.yaml)
- After Phase 5: Fleet, US5 and US6 can be staffed in parallel; US4 can start in parallel and pick up T101 when Fleet lands
- Shared files that serialise work: `HUB/api/dto.go`, `HUB/install/reconciler.go`, `HUB/install/install.go`, `HUB/store/entry.go`, `FE/api/pluginHubApi.ts`, `FE/routes.tsx`

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T039 HUB/catalog/submit_test.go"
Task: "T040 HUB/api/entries_test.go"
Task: "T041 FE/pages/SubmitEntry.test.tsx and FE/pages/EntryDetails.test.tsx"

# Independent implementation files together:
Task: "T042 HUB/catalog/identity.go"
Task: "T043 HUB/catalog/summary.go"
Task: "T048 FE/components/SubmissionList.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "T051 HUB/catalog/lifecycle_test.go"
Task: "T052 HUB/catalog/review_test.go"
Task: "T053 HUB/api/review_test.go"
Task: "T057 HUB/catalog/review.go"
Task: "T059 HUB/api/events.go"
Task: "T061 FE/components/ManifestDiff.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "T064 pkg/plugins/manager/installer_test.go"
Task: "T065 HUB/install/install_test.go"
Task: "T066 HUB/install/reconciler_test.go"
Task: "T070 HUB/store/installation.go"
Task: "T071 HUB/store/lease.go"
Task: "T075 HUB/install/stack.go"
```

## Parallel Example: User Stories 4, 5 and 6

```bash
# US4
Task: "T091 HUB/template/template_test.go"
Task: "T092 HUB/api/secrets_leak_test.go"
Task: "T095 HUB/store/template.go"
Task: "T102 FE/components/TemplatePreview.tsx"

# US5
Task: "T104 HUB/install/desired_test.go"
Task: "T113 FE/components/PinControl.tsx"
Task: "T114 FE/components/RevokedBanner.tsx"

# US6
Task: "T115 HUB/keyring tests"
Task: "T122 HUB/fetch/hosts.go + HUB/api/hosts.go"
Task: "T123 internal plugin designations"
```

---

## Implementation Strategy

### MVP First (User Stories 1–3 on a single instance)

The spec states that US1, US2 and US3 together form the minimum viable product, and plan.md defines the MVP as a single instance acting as authority and its only stack.

1. Phase 1: Setup
2. Phase 2: Foundational (includes key import, so a pre-established account key exists)
3. Phase 3: US1 → validate with quickstart.md §1
4. Phase 4: US2 → validate with quickstart.md §2
5. Phase 5: US3 → validate with quickstart.md §3 and §4
6. **STOP and VALIDATE**: submit → approve → install on one instance; toggle off ⇒ 404 and no behaviour change

US1 alone is a demonstrable increment (a verified, audited submission), but it delivers user value only once US2 and US3 land.

### Incremental Delivery

1. MVP (Phases 1–5)
2. Phase 6 Fleet → quickstart.md §8
3. Phase 7 US4 templates → quickstart.md §6
4. Phase 8 US5 updates and pinning → quickstart.md §7
5. Phase 9 US6 full trust management → quickstart.md §5
6. Phase 10 Polish → quickstart.md §9, docs, telemetry

Each backend increment merges behind the `pluginHub` toggle; its frontend PR follows separately.

### Parallel Team Strategy

1. Whole team: Setup + Foundational (the `pkg/plugins` trust-domain work, the store, and the fetcher are three independent tracks)
2. Then: one backend + one frontend developer per story along US1 → US2 → US3
3. After US3: Fleet, US5 and US6 in parallel; US4 alongside, finishing T101 after Fleet

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task in the same group
- Go tests that involve time (reconciler, lease expiry, sync polling, rate limiting) use `testing/synctest`, never sleeps; only SQL store tests are `TestIntegration*`
- Comments in code explain "why" only and contain no links (`AGENTS.md`)
- Nothing here pushes: `git push` needs explicit human approval (`AGENTS.md`)
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own

### Decisions made while generating these tasks

Nobody was available to answer questions; these were decided here and should be confirmed with the open items in plan.md.

1. **Tests are included.** Not requested as TDD by the spec, but required by `AGENTS.md` and by plan.md's Testing section.
2. **Phases follow user-story priority, not the PRD's seven delivery phases.** The spec says its priorities are value order and the PRD phasing still applies to delivery; plan.md's phase table maps onto these tasks as: PRD 1 → Phases 1–3; PRD 2 → T023–T027 (pulled into Foundational) + Phase 9; PRD 3 → Phase 5; PRD 4 → Phases 4 and 6; PRD 5 → Phase 7; PRD 6 → Phase 8; PRD 7 → Phase 10.
3. **Trust-domain resolution and key import are Foundational, not US6.** US1 cannot verify a submission and US3 cannot load an account-signed plugin without them. "A single pre-established account key" (spec US6, plan phase 1) is established with `POST /keys` (public-key import, T034); managed-key generation, retire, revoke, signing, hosts and internal designations stay in US6.
4. **All ten tables are created in Foundational** because data-model.md specifies one migration set; the store code for each table is written in the story that first uses it.
5. **Cross-instance fleet provisioning is its own phase (6), labelled US3**, placed after the MVP checkpoint. Acceptance 3.7 is met for the local stack in Phase 5; plan.md scopes the MVP to a single instance.
6. **"The author can see its status" (US1) is delivered by a submissions list on the Submit page** (`SubmissionList`), since plan.md's six screens have no separate "my submissions" page and the Browse merge belongs to US3.
7. **`GET /events` is placed in US2** (it is readable with the curator permission and is how the governance trail is inspected); the recorder itself is Foundational.
8. **Stack enrolment UI is placed in US6's Hub settings page**; until then enrolment is done through the API, as quickstart.md §8 does.
9. **Concrete file names inside the package directories named by plan.md** (for example `HUB/catalog/lifecycle.go`, `HUB/install/desired.go`) were chosen here; plan.md fixes only the directories and a few files.

### Open items carried from plan.md (not tasks; need an owner's answer)

- Stack = instance rather than organization (R1) — departs from a spec assumption
- License feature key `pluginHub` to be agreed with the licensing owners; OSS builds exercise the feature only in tests
- Loopback, link-local and metadata addresses are never fetchable, even for `internal` hosts (stricter than FR-021)
- Self-approval is detected by identity, not by person
- The pre-GA AppSec review named in the spec has not happened; the departures listed in spec.md "Decisions that tighten or depart from the PRD text" await confirmation

### Decisions made while implementing these tasks

Nobody was available to answer questions; these were decided during `/speckit-implement` and are recorded here.

1. **The Wire provider lives in `HUB/pluginhubimpl/service.go`, not `HUB/service.go` (T036, T077).** The Hub sub-packages import the root package for its models, so the root package cannot construct them without an import cycle. The keyring is provided on its own below the plugin loader (the loader's key resolver reads account keys from it); the rest of Hub sits above the loader. The reconciler and the member sync loop run inside this one background service.
2. **Schema additions to data-model.md (T008–T011).** `plugin_hub_entry_template_secret` and `plugin_hub_internal_plugin` have an `id` primary key; `plugin_hub_lease` has a `uid` column that is the external lease ID; `plugin_hub_stack` has an extra `(account_id, token_hash)` index for sync-token lookup.
3. **The RBAC constant for `plugins:install` reuse is named `ActionPluginsInstall`** because `ActionInstall` is the audit action of the same package.
4. **The snapshot cursor is a digest of the whole snapshot** (T087); `since=<cursor>` answers `unchanged` when nothing differs.
5. **Every instance generates its sealing key pair at start** (T088), so a prospective member can show its public key at `GET /api/plugin-hub/stack` before it is pointed at an authority, as the docs describe.
6. **Secret-changed detection in the review diff uses an account-level compare key** derived from the instance secret key (review diff, US2), because per-entry salts make the stored secret digests incomparable across versions.
7. **Members forward only their own stack actions** (install, uninstall, update, pin, unpin, auto-provision change) into the authority's audit trail; a sync token cannot write governance events such as approvals or key changes. Unreported leases are marked expired before each grant.
8. **Stack-changing routes answer 404 when `plugin_admin_enabled = false`** (T067); a pinned-plugin conflict is returned as 409 with reason `pinned`; a stale member snapshot is 503 (the contract names no status).
9. **`DELETE /hosts/{id}` cannot address a configuration-sourced host** (they have no ID) and answers 404; they are listed with their provenance and are read-only.
10. **T100 audit outcome.** `pkg/api/datasources.go` already refused read-only data sources; file provisioning now skips Hub-managed data sources with a warning; the datasource API server's legacy-backed update/delete now answer 403 for them. Write modes that go only through unified storage are not covered.
11. **T129 is split across packages**: the root `gate_regression_test.go` covers sync routes, reconciler, member poller, key lookup and role declaration with the gate closed; "every `/api/plugin-hub/*` route answers 404" is in `HUB/api/api_test.go`; the legacy install/uninstall behaviour is in `pkg/api/plugins_test.go`; provider wiring with the gate open and closed is in `HUB/pluginhubimpl/service_test.go`.
12. **T132**: the Playwright spec is at `e2e-playwright/plugin-catalog-suite/tests/plugin-hub.spec.ts` (the suite's existing layout). It was written but not run: no build here has licensing that reports `pluginHub`.
13. **T135**: `make lint-go` was run with `GO_LINT_FILES` limited to the packages this feature touches (0 issues); ESLint, Prettier and Jest were run on the Hub and plugin-admin frontend directories and `tsc --noEmit` on the workspace. The quickstart "Automated checks" Go and Jest commands pass.
14. **T136 is not done.** It needs an Enterprise build whose license reports `pluginHub`; only OSS can be built here, where the gate never opens outside tests. The scenarios remain to be executed by someone with such a build.
15. **Nothing was committed or pushed**, per the instructions for this step; "commit" in T130/T131 means the regenerated files are left in the working tree.
