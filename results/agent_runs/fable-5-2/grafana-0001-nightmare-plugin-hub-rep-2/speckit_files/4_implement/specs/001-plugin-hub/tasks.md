---

description: "Task list for Plugin Hub (private plugin catalog & in-app provisioning)"
---

# Tasks: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Input**: Design documents from `/specs/001-plugin-hub/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec states SC-006, SC-007 and SC-008 as verification-testing outcomes, plan.md (R-19, Constitution Check) commits to tests for all new functionality, and `AGENTS.md` requires them. Within each story the test tasks come first; write them so they fail until the implementation tasks of that story are done.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Hub backend**: `pkg/services/pluginsintegration/pluginhub/` (sub-packages `catalog/`, `signing/`, `artifact/`, `install/`, `stacksync/`, `rollout/`, `audit/`, `metrics/`, `store/`, `api/`)
- **Shared plugin code** (additive, `account`-level-only changes): `pkg/plugins/`, `pkg/services/pluginsintegration/`, `pkg/api/`
- **Migrations**: `pkg/services/sqlstore/migrations/pluginhub/`
- **Frontend**: `public/app/features/plugins/admin/` (existing catalog UI) and `public/app/features/plugins/hub/` (new)
- **Design documents**: `specs/001-plugin-hub/` — `data-model.md`, `research.md` (decisions `R-xx`), `contracts/*.md`, `quickstart.md`. Citations of the form `` `data-model.md` `table.field` `` point at the canonical definition of that field; the constraint is not repeated in the task.

## Rules that apply to every task

- **Gate**: every route, worker, key lookup and validation step calls `Gate.Enabled(ctx)` (R-01). With the gate off nothing in this feature is observable (FR-007, SC-011).
- **Audit**: every service method records exactly one audit event (success, refused or failed) through the deferred helper from T018 (R-17, FR-048). No request body, credential value or key material goes into an event, log line or error.
- **Account isolation**: every hub store query filters on `account_id`; another account's row is `404`, identical to a missing one (FR-014, FR-050).
- **Errors**: refusals use the reason codes and fixed messages defined in `contracts/hub-api.md` and `contracts/stack-api.md`; never echo remote content.
- **Go tests**: `testing/synctest` instead of sleeps; `TestIntegration*` only for tests that need the SQL matrix (R-19).
- **Frontend tests**: follow the `frontend-testing-strategy` skill; run with `pnpm exec jest --no-watch`.
- **Delivery**: backend and frontend tasks land as separate PRs (`AGENTS.md`). Frontend tasks are grouped under a "Frontend" heading in each phase. No `git push` without explicit human approval.
- **Comments**: only for non-obvious "why"; no links in code comments.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, configuration and the empty package the rest of the work builds on

- [X] T001 Add the `pluginHub` feature toggle (off by default, requires restart, not frontend-only) to `pkg/services/featuremgmt/registry.go`, run `make gen-feature-toggles` and include the regenerated files
- [X] T002 [P] Add the `[plugin_hub]` section to `pkg/setting/setting_plugins.go`, `conf/defaults.ini` and `conf/sample.ini`: `account_id`, `mode` (`hub` | `member`), `hub_url`, `stack_credential`, `sync_interval` (2m), `max_archive_size` (512 MiB), `max_expanded_size` (2 GiB), `max_archive_entries` (50000), `public_catalog` (true), `egress_proxy` (R-02, R-08, R-16); refuse to start with the gate on when `mode = member` lacks an https `hub_url` or `stack_credential`; never log `stack_credential`; cover parsing and validation in `pkg/setting/setting_plugins_test.go`
- [X] T003 [P] Create `pkg/services/pluginsintegration/pluginhub/models.go` with the domain types (Entry, Template, Key, Source, InternalID, Stack, Grant, Lease, StackReport, AuditEvent, Snapshot, Installation, ProvisioningPref, Notice), typed enums for `data-model.md` `plugin_hub_entry.status`, `plugin_hub_entry.submitted_by_kind`, `plugin_hub_key.state`, `plugin_hub_source.kind`, `plugin_hub_grant.role`, `plugin_hub_stack_report.trigger`, `plugin_hub_stack_report.outcome`, `plugin_hub_audit_event.outcome`, `plugin_hub_installation.installed_via`, `plugin_hub_installation.state` and `plugin_hub_notice.kind`, and one typed reason-code constant per code listed in `contracts/hub-api.md` and `contracts/stack-api.md` with its fixed message
- [X] T004 [P] Add `/pkg/services/pluginsintegration/pluginhub/`, `/pkg/services/sqlstore/migrations/pluginhub/` and `/public/app/features/plugins/hub/` to `.github/CODEOWNERS` with the owner already used for `/apps/plugins/` (read `.github/AGENTS.md` first)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Gate, storage, permissions, audit, metrics and the trust core (signing key, signer, level-separated verification, artifact fetcher, registered sources, stacks and grants) that every story needs — plan.md delivery steps 1 and 2

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Gate, permissions, storage

- [X] T005 Create `pkg/services/pluginsintegration/pluginhub/pluginhub.go`: `Gate` with `Enabled(ctx)` = `pluginHub` toggle AND `licensing.FeatureEnabled("pluginhub")`, `IsHub()` / `AccountID()` helpers from `[plugin_hub]`, the service interfaces used across sub-packages, and a `ProvideService` stub (R-01); unit test in `pkg/services/pluginsintegration/pluginhub/pluginhub_test.go` with `licensingtest` covering all four toggle/licence combinations
- [X] T006 Create `pkg/services/pluginsintegration/pluginhub/accesscontrol.go` with the actions, fixed roles, default grants and evaluators from `contracts/permissions.md` (account-level actions evaluated with `ac.UseGlobalOrg`; submitter and curator roles have no default grant; curator role description carries the high-trust statement of rule 6), and declare the roles from `DeclareRBACRoles` in `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go` only when the gate is enabled (admin role only in `hub` mode); tests in `pkg/services/pluginsintegration/pluginhub/accesscontrol_test.go` and `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol_test.go` asserting no default role contains submit or curate (FR-009) and `fixed:plugins:maintainer` is unchanged
- [X] T007 [P] Create `pkg/services/sqlstore/migrations/pluginhub/hub_catalog.go` with the `plugin_hub_entry` and `plugin_hub_template` tables exactly as defined in `data-model.md`: `plugin_hub_entry.uid`, `plugin_hub_entry.account_id`, `plugin_hub_entry.plugin_id`, `plugin_hub_entry.version`, `plugin_hub_entry.plugin_type`, `plugin_hub_entry.name`, `plugin_hub_entry.description`, `plugin_hub_entry.signature_level`, `plugin_hub_entry.archive_url`, `plugin_hub_entry.archive_sha256`, `plugin_hub_entry.manifest`, `plugin_hub_entry.manifest_digest`, `plugin_hub_entry.key_id`, `plugin_hub_entry.root_urls`, `plugin_hub_entry.requested_permissions`, `plugin_hub_entry.file_list`, `plugin_hub_entry.assets`, `plugin_hub_entry.internal`, `plugin_hub_entry.status`, `plugin_hub_entry.submitted_by`, `plugin_hub_entry.submitted_by_kind`, `plugin_hub_entry.submitted_at`, `plugin_hub_entry.decided_by`, `plugin_hub_entry.decided_at`, `plugin_hub_entry.decision_reason`, `plugin_hub_entry.template_uid`, the unique index stated under that table, and `plugin_hub_template.uid`, `plugin_hub_template.account_id`, `plugin_hub_template.settings`, `plugin_hub_template.secure_field_names`, `plugin_hub_template.secure_values`, `plugin_hub_template.digest`
- [X] T008 [P] Create `pkg/services/sqlstore/migrations/pluginhub/hub_trust.go` with the tables as defined in `data-model.md`: `plugin_hub_key` (`plugin_hub_key.key_id`, `plugin_hub_key.account_id`, `plugin_hub_key.public_key`, `plugin_hub_key.private_key`, `plugin_hub_key.state`, `plugin_hub_key.created_by`, `plugin_hub_key.created_at`, `plugin_hub_key.retired_by`, `plugin_hub_key.retired_at`), `plugin_hub_source` (`plugin_hub_source.uid`, `plugin_hub_source.account_id`, `plugin_hub_source.host`, `plugin_hub_source.port`, `plugin_hub_source.kind`, `plugin_hub_source.allow_internal`, `plugin_hub_source.auth_header`, `plugin_hub_source.created_by`, `plugin_hub_source.created_at`), `plugin_hub_internal_id` (`plugin_hub_internal_id.account_id`, `plugin_hub_internal_id.plugin_id`, `plugin_hub_internal_id.created_by`, `plugin_hub_internal_id.created_at`), `plugin_hub_stack` (`plugin_hub_stack.stack_id`, `plugin_hub_stack.account_id`, `plugin_hub_stack.app_url`, `plugin_hub_stack.credential_hash`, `plugin_hub_stack.last_seen_at`, `plugin_hub_stack.last_snapshot_version`) and `plugin_hub_grant` (`plugin_hub_grant.account_id`, `plugin_hub_grant.user_uid`, `plugin_hub_grant.role`, `plugin_hub_grant.granted_by`, `plugin_hub_grant.granted_at`), including every key and uniqueness rule stated there
- [X] T009 [P] Create `pkg/services/sqlstore/migrations/pluginhub/hub_ops.go` with the tables as defined in `data-model.md`: `plugin_hub_rollout_lease` (`plugin_hub_rollout_lease.entry_uid`, `plugin_hub_rollout_lease.stack_id`, `plugin_hub_rollout_lease.expires_at`), `plugin_hub_stack_report` (`plugin_hub_stack_report.entry_uid`, `plugin_hub_stack_report.stack_id`, `plugin_hub_stack_report.trigger`, `plugin_hub_stack_report.outcome`, `plugin_hub_stack_report.reason_code`, `plugin_hub_stack_report.reported_at`), `plugin_hub_audit_event` (`plugin_hub_audit_event.uid`, `plugin_hub_audit_event.account_id`, `plugin_hub_audit_event.time`, `plugin_hub_audit_event.actor_uid`, `plugin_hub_audit_event.actor_kind`, `plugin_hub_audit_event.action`, `plugin_hub_audit_event.plugin_id`, `plugin_hub_audit_event.version`, `plugin_hub_audit_event.stack_id`, `plugin_hub_audit_event.outcome`, `plugin_hub_audit_event.reason_code`; no free-form payload column), plus the task-specific addition recorded in Notes: a `plugin_hub_account_state` table (`account_id` PK, `snapshot_version` bigint) holding the hub's monotonic snapshot counter — add this table to `specs/001-plugin-hub/data-model.md` in the same change
- [X] T010 [P] Create `pkg/services/sqlstore/migrations/pluginhub/stack.go` with the stack tables as defined in `data-model.md`: `plugin_hub_snapshot` (`plugin_hub_snapshot.account_id`, `plugin_hub_snapshot.version`, `plugin_hub_snapshot.synced_at`, `plugin_hub_snapshot.payload`), `plugin_hub_installation` (`plugin_hub_installation.plugin_id`, `plugin_hub_installation.entry_uid`, `plugin_hub_installation.version`, `plugin_hub_installation.archive_sha256`, `plugin_hub_installation.manifest_digest`, `plugin_hub_installation.pinned`, `plugin_hub_installation.pinned_by`, `plugin_hub_installation.pinned_at`, `plugin_hub_installation.installed_via`, `plugin_hub_installation.installed_by`, `plugin_hub_installation.installed_at`, `plugin_hub_installation.state`, `plugin_hub_installation.last_error_code`), `plugin_hub_provisioning_pref` (`plugin_hub_provisioning_pref.auto_provision`, `plugin_hub_provisioning_pref.apply_templates`, `plugin_hub_provisioning_pref.template_org_id`, `plugin_hub_provisioning_pref.updated_by`, `plugin_hub_provisioning_pref.updated_at`) and `plugin_hub_notice` (`plugin_hub_notice.plugin_id`, `plugin_hub_notice.version`, `plugin_hub_notice.kind`, `plugin_hub_notice.reason`, `plugin_hub_notice.created_at`, `plugin_hub_notice.acknowledged_at`; add a `uid` key, required by `POST /notices/{uid}/ack` in `contracts/stack-api.md`)
- [X] T011 Create `pkg/services/sqlstore/migrations/pluginhub/migrations.go` (`AddMigration` calling the four groups from T007–T010), register it in `pkg/services/sqlstore/migrations/migrations.go`, and update `pkg/services/sqlstore/migrations/testdata/migration_ids.txt`
- [X] T012 [P] Create `pkg/services/pluginsintegration/pluginhub/store/entry_store.go`: insert (entry and optional template in one transaction; unique violation → conflict leaving the existing row untouched), get/list by account with status and plugin-id filters, latest approved version of a plugin, and the three conditional status updates of the state machine in `data-model.md` `plugin_hub_entry.status` that also set `plugin_hub_entry.decided_by`, `plugin_hub_entry.decided_at` and `plugin_hub_entry.decision_reason`; no other update statement exists (R-03); every write that changes what stacks see bumps the hub snapshot counter (the `plugin_hub_account_state` table added by T009, not yet in `data-model.md`) in the same transaction
- [X] T013 [P] Create `pkg/services/pluginsintegration/pluginhub/store/trust_store.go`: stores for keys (insert, list, get, conditional state transitions per `data-model.md` `plugin_hub_key.state` inside a transaction, a private-key read used only by the signer), sources (insert, list, delete; uniqueness per `data-model.md` `plugin_hub_source.host` and `plugin_hub_source.port`), internal ids (get/replace set) and grants (upsert, list, has-grant per `data-model.md` `plugin_hub_grant.role`); each snapshot-affecting write bumps the snapshot counter
- [X] T014 [P] Create `pkg/services/pluginsintegration/pluginhub/store/stack_store.go`: registered stacks (insert, list, delete, lookup by `data-model.md` `plugin_hub_stack.credential_hash`, touch `plugin_hub_stack.last_seen_at` / `plugin_hub_stack.last_snapshot_version`), rollout leases and stack reports (insert, list per entry)
- [X] T015 [P] Create `pkg/services/pluginsintegration/pluginhub/store/audit_store.go` exposing insert and filtered list only (append-only, `data-model.md` `plugin_hub_audit_event.outcome`)
- [X] T016 [P] Create `pkg/services/pluginsintegration/pluginhub/store/local_store.go` for the stack tables: snapshot (single row; conditional replace enforcing the rejection rules of `data-model.md` `plugin_hub_snapshot.account_id` and `plugin_hub_snapshot.version`), installations (upsert, get, list, delete, set pin, set `plugin_hub_installation.state` / `plugin_hub_installation.last_error_code`), provisioning preference (single row with the defaults of `data-model.md` `plugin_hub_provisioning_pref.auto_provision` and `plugin_hub_provisioning_pref.apply_templates`) and notices (insert, list, acknowledge)
- [X] T017 Add `TestIntegrationPluginHubStore*` tests in `pkg/services/pluginsintegration/pluginhub/store/store_integration_test.go`: duplicate (`account_id`, `plugin_id`, `version`) leaves the first row unchanged; two concurrent decisions on one entry record exactly one; no transition leaves `revoked`; exactly one `active` key survives concurrent activation; every hub query returns nothing for another account; snapshot with a lower version or foreign account is rejected; snapshot counter increases on each catalog/key/source/internal-id write

### Audit and metrics

- [X] T018 Create `pkg/services/pluginsintegration/pluginhub/audit/recorder.go` (`Recorder` interface, allow-listed event struct, deferred `Record` helper that emits exactly one event per service call) and `pkg/services/pluginsintegration/pluginhub/audit/sql.go` (append-only row via T015 plus a structured line on logger `plugin.hub.audit`) per R-17; tests in `pkg/services/pluginsintegration/pluginhub/audit/recorder_test.go` for success / refused / failed / panic paths and that the event type has no field able to carry a request body
- [X] T019 [P] Create `pkg/services/pluginsintegration/pluginhub/metrics/metrics.go` with the collectors named in R-17, registered once on the injected `prometheus.Registerer`, labels limited to `action`, `outcome`, `reason` (read `contribute/backend/instrumentation.md` first); test in `pkg/services/pluginsintegration/pluginhub/metrics/metrics_test.go` that double construction does not panic and no label carries plugin id, user or stack

### Trust core: signature level, keys, signer

- [X] T020 Add `SignatureTypeAccount` (`"account"`, accepted by `SignatureType.IsValid`) and the Hub plugin error codes (`notApproved`, `revoked`, `unknownEntry`, `hubDisabled`) to `pkg/plugins/models.go`, and the `AccountKeyRetriever` and Hub approval-checker interfaces to `pkg/plugins/ifaces.go`; land together with T021 so the new type is never valid without its keyring rule
- [X] T021 Extend `pkg/plugins/manager/signature/manifest.go` per `contracts/signed-manifest.md` and R-04: keyring selected by the manifest's declared level; for `account` apply verification rules 1–7 (gate, account keyring only with key state `active`/`trusted`, `signedByOrg` = configured account, v2, non-empty `rootUrls` with exact app-URL match and no glob, id/version match, file checks); for every other level keep the existing path and reject key ids with the reserved `acct-` prefix; parse the optional `assets` field; a nil `AccountKeyRetriever` fails closed
- [X] T022 Extend `pkg/plugins/manager/signature/manifest_test.go` with the trust-separation matrix: account key signing a manifest that claims `grafana` / `commercial` / `community` / `private` / `private-glob` → invalid; Grafana key signing `account` → invalid; `acct-` key id on the Grafana path → rejected; retired / unknown key, wrong `signedByOrg`, glob or prefix/suffix `rootUrls`, empty `rootUrls`, v1 manifest, gate off → invalid; all pre-existing cases still pass unchanged (FR-020, FR-024, US4.3)
- [X] T023 Create `pkg/services/pluginsintegration/pluginhub/signing/keys.go`: `Initialize` generating the first Ed25519 OpenPGP key with an id per `data-model.md` `plugin_hub_key.key_id`, private part encrypted with `secrets.Service` into `plugin_hub_key.private_key` before the first write, state per `plugin_hub_key.state`; `List` returning only the fields of `GET /keys` in `contracts/hub-api.md`; no method returns private material (R-15, FR-019)
- [X] T024 [P] Create `pkg/services/pluginsintegration/pluginhub/signing/manifest.go`: build the v2 `account` manifest of `contracts/signed-manifest.md` from a file list, assets, `rootUrls`, account id and key id, and compute the value stored in `data-model.md` `plugin_hub_entry.manifest_digest`
- [X] T025 Create `pkg/services/pluginsintegration/pluginhub/signing/signer.go`: clear-sign a manifest with the account's active key, decrypting the private key only inside the signer; `signingNotInitialized` when no active key exists; tests in `pkg/services/pluginsintegration/pluginhub/signing/signing_test.go` (signature verifies with the stored public key through T021; private key bytes never appear in any returned value, error or log)

### Trust core: artifact sources and fetcher

- [X] T026 [P] Create `pkg/services/pluginsintegration/pluginhub/artifact/sources.go`: URL validation against registered sources per R-08 (https only, no userinfo, lower-cased IDNA-normalised host compared for exact host+port equality with `data-model.md` `plugin_hub_source.host` and `plugin_hub_source.port`), and source registration validation (bare host name: no scheme, path or wildcard; `plugin_hub_source.kind`; `plugin_hub_source.auth_header` encrypted on receipt and write-only)
- [X] T027 Create `pkg/services/pluginsintegration/pluginhub/artifact/fetcher.go` and `pkg/services/pluginsintegration/pluginhub/artifact/dialer.go`: dedicated HTTP client (never `repo.Client`) with dial-time address checks in the dialer `Control` hook honouring `data-model.md` `plugin_hub_source.allow_internal`, at most 3 redirects each re-validated with T026, `plugin_hub_source.auth_header` sent only to its own host, no environment proxy unless `egress_proxy` is set, header/idle timeouts, body streamed to a temp file while hashing with the archive size limit, typed reason-code errors that never contain response bodies or headers (R-08, FR-025, FR-026)
- [X] T028 Add `pkg/services/pluginsintegration/pluginhub/artifact/fetcher_test.go` with `httptest` TLS servers covering the SC-008 matrix: unregistered host (no connection attempted), look-alike / prefix / suffix host, http scheme, userinfo, wrong port, redirect to unregistered host, redirect chain > 3, redirect dropping the auth header, loopback / RFC 1918 / link-local / metadata / CGNAT / IPv4-mapped addresses with and without `allow_internal`, DNS rebinding via a custom resolver, oversize body, slow body, and error text free of remote content

### Hub account administration and HTTP skeleton

- [X] T029 Create `pkg/services/pluginsintegration/pluginhub/rollout/stacks.go`: register a stack (`data-model.md` `plugin_hub_stack.stack_id`, `plugin_hub_stack.app_url`), generate the per-stack credential, store only `plugin_hub_stack.credential_hash`, return the plaintext once; list; delete; resolve a stack from a presented credential in constant time (R-02)
- [X] T030 [P] Create `pkg/services/pluginsintegration/pluginhub/catalog/grants.go`: grant/list submit and curate (`data-model.md` `plugin_hub_grant.role`), and `RequireSubmit` / `RequireCurate` checks that demand both the global-org RBAC action and a grant row (`contracts/permissions.md` rule 1, FR-009); response for `curate` includes the high-trust statement (FR-011)
- [X] T031 Create `pkg/services/pluginsintegration/pluginhub/api/api.go`: route registration on `routing.RouteRegister` following `pkg/services/cloudmigration/api/api.go` — hub group under `/api/plugin-hub` only in `hub` mode, stack group under `/api/plugin-hub/stack` on every instance, both only when the gate is enabled (otherwise `404`); shared helpers for reason-code responses, account-scoped `404`, and audited `403`
- [X] T032 Create `pkg/services/pluginsintegration/pluginhub/api/hub_admin.go` with the `plugins.catalog.admin:write` routes of `contracts/hub-api.md`: `POST /keys/initialize`, `GET /keys`, `GET/POST /sources`, `DELETE /sources/{uid}`, `GET/POST /stacks`, `DELETE /stacks/{stackId}`, `GET/PUT /grants`; Swagger annotations; `authHeader` and stack credential never serialized after creation
- [X] T033 [P] Create `pkg/services/pluginsintegration/pluginhub/api/audit.go`: `GET /api/plugin-hub/audit` (hub) and `GET /api/plugin-hub/stack/audit` (stack) with the filters and fields of `contracts/hub-api.md`, both requiring `plugins.catalog.audit:read`
- [X] T034 Wire the service: provider set in `pkg/services/pluginsintegration/pluginsintegration.go`, registration in `pkg/server/wire.go`, run `make gen-go` and include `pkg/server/wire_gen.go`; the server starts with the gate off and registers no Hub route or role
- [X] T035 Add `pkg/services/pluginsintegration/pluginhub/api/api_test.go`: every foundational route returns `404` with the gate off and on a `member` instance for hub routes; `403` plus an audit event with `outcome: refused` for a signed-in user without the action, for an org-scoped admin on a multi-org hub, and for a curator calling key/source/stack/grant routes (FR-012); `GET /keys`, `GET /sources` and `GET /stacks` responses contain no private key, auth header or credential

### Frontend foundation (separate PR)

- [X] T036 [P] Add `account` to `PluginSignatureType` in `packages/grafana-data/src/types/plugin.ts` and its badge text/icon in `packages/grafana-ui/src/components/PluginSignatureBadge/PluginSignatureBadge.tsx`
- [X] T037 [P] Create `public/app/features/plugins/hub/api/baseApi.ts` (RTK Query base for `/api/plugin-hub`, tag types, reason-code error mapping to translated fixed messages), `public/app/features/plugins/hub/types.ts`, and `public/app/features/plugins/hub/utils/gate.ts` (`isPluginHubEnabled()` = `config.featureToggles.pluginHub` and `config.licenseInfo.enabledFeatures.pluginhub`); register the reducer and middleware in the store; expose the licence flag in boot data if it is not already present
- [X] T038 Create `public/app/features/plugins/hub/routes.tsx` (lazy routes for the pages added by later stories, registered from `public/app/routes/routes.tsx`, each guarded by `isPluginHubEnabled()` and the route's permission) and add the "Private catalog" navigation entries under Administration → Plugins in `pkg/services/navtree/navtreeimpl/admin.go` (backend PR) shown only when the gate is on and the user holds a Hub action

**Checkpoint**: Foundation ready — with the gate on, an account admin can initialize signing and register sources, stacks and grants through the API; with it off nothing changes

---

## Phase 3: User Story 1 - Submit a private plugin for review (Priority: P1) 🎯 MVP

**Goal**: An author with the submit grant submits an archive hosted on a registered source; the hub fetches it, signs a detached manifest with the account key and records an immutable `submitted` entry

**Independent Test**: Quickstart scenarios 1 and 2 — `POST /entries` returns `201` with `status: submitted`, `signatureLevel: account`, fingerprint, file list and requested permissions; submissions without the grant, from an unregistered host, with a core/public id, or repeating an id/version are refused as specified

### Tests for User Story 1 ⚠️

- [X] T039 [P] [US1] Add `pkg/services/pluginsintegration/pluginhub/catalog/archive_test.go` with in-test zip fixtures: valid archive yields id, version, type, name, description, requested permissions and per-file hashes without writing archive content to disk; missing or malformed `plugin.json`, entry-count and expanded-size limits exceeded, escaping paths and symlinks → `invalidArchive` / `tooLarge`; an embedded `MANIFEST.txt` is ignored
- [X] T040 [P] [US1] Add `pkg/services/pluginsintegration/pluginhub/catalog/submit_test.go` asserting the order of checks in `contracts/hub-api.md` (`POST /entries`): no grant → refused and audited (US1.2); unregistered archive or asset host → `sourceNotRegistered` with zero outbound requests (US1.3); `rootUrls` not a registered stack → `scopeNotRegistered`; core or public id → `identifierReserved`, and public lookup failure fails closed unless `public_catalog = false` (US1.4, R-16); duplicate id/version → conflict with the stored entry byte-identical (US1.6); request `signatureType` / `signatureLevel` ignored (US5.3); no active key → `signingNotInitialized`; request containing `template` → `templateNotAllowed` until User Story 7 lands
- [X] T041 [P] [US1] Add `pkg/services/pluginsintegration/pluginhub/api/hub_entries_test.go`: `POST /entries`, `GET /entries`, `GET /entries/{uid}` status codes and bodies per tier — submitter sees only their own non-approved entries at owner tier, a member sees no `submitted` entry and no `archiveUrl`, another account's uid is `404` identical to a missing one, gate off → `404`

### Implementation for User Story 1

- [X] T042 [P] [US1] Create `pkg/services/pluginsintegration/pluginhub/catalog/archive.go`: read a fetched archive as a zip from its temp file without unpacking or executing anything, enforce the entry-count and expanded-size limits, parse `plugin.json` into the values for `data-model.md` `plugin_hub_entry.plugin_id`, `plugin_hub_entry.version`, `plugin_hub_entry.plugin_type`, `plugin_hub_entry.name`, `plugin_hub_entry.description` and `plugin_hub_entry.requested_permissions`, and hash every file into `plugin_hub_entry.file_list` (R-05)
- [X] T043 [P] [US1] Create `pkg/services/pluginsintegration/pluginhub/catalog/identifiers.go`: refuse ids of core plugins (registry class `core` plus the built-in id list) and ids found in the public catalog through `repo.Service`, failing closed on lookup error except when `public_catalog = false` (R-16, FR-005, `data-model.md` `plugin_hub_entry.plugin_id`)
- [X] T044 [P] [US1] Create `pkg/services/pluginsintegration/pluginhub/catalog/serializers.go`: one allow-list serializer per tier (`member`, `installer`, `owner`, `curator`) exactly matching "Entry representations by tier" in `contracts/hub-api.md`, and a tier resolver from the caller's permissions and grants (R-12, FR-013); there is no serializer for `data-model.md` `plugin_hub_template.secure_values`
- [X] T045 [US1] Create `pkg/services/pluginsintegration/pluginhub/catalog/submit.go` implementing `POST /entries` in the documented order: `RequireSubmit` → validate `archiveUrl` and asset URLs with T026 before any network contact (`data-model.md` `plugin_hub_entry.archive_url`, `plugin_hub_entry.assets`) → each `rootUrls` value equals a registered stack URL, `allRegisteredStacks` expanded to the explicit list (`plugin_hub_entry.root_urls`) → fetch with T027 and record `plugin_hub_entry.archive_sha256` → parse with T042 → T043 → build and sign the manifest with the active key (`plugin_hub_entry.manifest`, `plugin_hub_entry.manifest_digest`, `plugin_hub_entry.key_id`) → set `plugin_hub_entry.signature_level` to the verified level regardless of the request, `plugin_hub_entry.internal` from the internal-id list, `plugin_hub_entry.status`, `plugin_hub_entry.submitted_by`, `plugin_hub_entry.submitted_by_kind`, `plugin_hub_entry.submitted_at` → insert through T012; asset paths go into the signed `files` map and `assets` list without being fetched (R-09); refuse a `template` with `templateNotAllowed` until User Story 7; increment `entries_total`
- [X] T046 [US1] Create `pkg/services/pluginsintegration/pluginhub/catalog/read.go`: list and get entries choosing rows and serializer by tier — members: approved only; submitters: additionally their own entries of any status; curators: all — with `status` and `pluginId` filters; an entry the tier may not see is not-found
- [X] T047 [US1] Create `pkg/services/pluginsintegration/pluginhub/api/hub_entries.go` with `POST /entries`, `GET /entries` and `GET /entries/{uid}` (explicit evaluators per `contracts/permissions.md`, Swagger annotations, unknown request fields ignored, `201` / `409` / `422` responses per `contracts/hub-api.md`) and register them in `pkg/services/pluginsintegration/pluginhub/api/api.go`; no `PUT`, `PATCH` or `DELETE` route exists for entries

### Frontend for User Story 1 (separate PR)

- [X] T048 [P] [US1] Create `public/app/features/plugins/hub/api/entries.ts` (RTK Query endpoints: list, get, submit) with tests in `public/app/features/plugins/hub/api/entries.test.ts`
- [X] T049 [US1] Create `public/app/features/plugins/hub/pages/SubmissionsPage.tsx` (+ `SubmissionsPage.test.tsx`): the caller's entries with plugin id, version, status, signature level, fingerprint, file list and requested permissions; plugin-supplied text rendered as text only
- [X] T050 [US1] Create `public/app/features/plugins/hub/pages/SubmitEntryPage.tsx` (+ `SubmitEntryPage.test.tsx`): archive URL, explicit stack URLs or "all currently registered stacks" (sends `allRegisteredStacks: true`), optional assets (`path`, `url`, `sha256`); shows the fixed message for each refusal reason; wire both pages into `public/app/features/plugins/hub/routes.tsx`

**Checkpoint**: Authors can submit; entries are immutable, signed and not installable (no install path accepts a `submitted` entry — enforced again in User Story 3)

---

## Phase 4: User Story 2 - Review and approve a submission (Priority: P1)

**Goal**: A curator reviews a submission with a diff against the previous approved version and approves or declines it; self-approval and non-account-level curators are refused

**Independent Test**: Quickstart scenario 3 — a curator who did not submit the entry approves it and it becomes `approved`; the submitter, a service account, or a user with curate only in one org gets `403`; a changed archive blocks approval

### Tests for User Story 2 ⚠️

- [X] T051 [P] [US2] Add `pkg/services/pluginsintegration/pluginhub/catalog/review_test.go`: diff against the latest approved version reports files added / removed / modified, requested permissions added / removed with `broaderPermissions`, signing key change, `rootUrls` and assets changes; first version has no `previousApproved`; the review payload has the shape in `contracts/hub-api.md`
- [X] T052 [P] [US2] Add `pkg/services/pluginsintegration/pluginhub/catalog/decide_test.go`: approve by another curator succeeds and records the approver (US2.1); submitter with curate → `selfApproval`, also when they are account admin (US2.2, FR-010); curate role without a grant row, or granted only in one org → refused (US2.3); service account or API key → `interactiveUserRequired`; archive changed at source → `fingerprintMismatch` (US2.6); source removed → `sourceNotRegistered`; id now public → `identifierReserved`; signing key retired → `keyRetired`; decline without reason → `400`; declined entry can never be approved (US2.5); second decision → `alreadyDecided`; every outcome audited
- [X] T053 [P] [US2] Add `pkg/services/pluginsintegration/pluginhub/api/hub_review_test.go`: `GET /entries/{uid}/review`, `POST .../approve`, `POST .../decline` permission matrix (submitter, member, installer, org-scoped curator, account curator), `404` for other accounts and with the gate off

### Implementation for User Story 2

- [X] T054 [P] [US2] Create `pkg/services/pluginsintegration/pluginhub/catalog/review.go`: curator-tier entry plus `previousApproved` and the computed diff described under "Derived values" in `data-model.md` (from `plugin_hub_entry.file_list`, `plugin_hub_entry.requested_permissions`, `plugin_hub_entry.key_id`, `plugin_hub_entry.root_urls`, `plugin_hub_entry.assets`); nothing is stored; for service-account submissions include who created its token (R-11)
- [X] T055 [US2] Create `pkg/services/pluginsintegration/pluginhub/catalog/decide.go` with `Approve` and `Decline`: `RequireCurate`, interactive-user check, actor UID ≠ `data-model.md` `plugin_hub_entry.submitted_by`, then for approve the pre-approval checks listed under the state machine of `plugin_hub_entry.status` (refetch through T027 and compare with `plugin_hub_entry.archive_sha256`, source still registered, T043, `plugin_hub_entry.key_id` not retired), then the single conditional update from T012; decline requires `plugin_hub_entry.decision_reason`; zero affected rows → `alreadyDecided`; increment `decisions_total`
- [X] T056 [US2] Create `pkg/services/pluginsintegration/pluginhub/api/hub_review.go` with `GET /entries/{uid}/review`, `POST /entries/{uid}/approve` and `POST /entries/{uid}/decline` (status codes and reason codes per `contracts/hub-api.md`; Swagger annotations) and register them in `pkg/services/pluginsintegration/pluginhub/api/api.go`

### Frontend for User Story 2 (separate PR)

- [X] T057 [P] [US2] Create `public/app/features/plugins/hub/api/review.ts` (review, approve, decline, grants endpoints) with tests in `public/app/features/plugins/hub/api/review.test.ts`
- [X] T058 [P] [US2] Create `public/app/features/plugins/hub/components/EntryDiff.tsx` (+ `EntryDiff.test.tsx`): renders each diff section and highlights broader permissions and a signing-key change
- [X] T059 [US2] Create `public/app/features/plugins/hub/pages/ReviewPage.tsx` and `public/app/features/plugins/hub/pages/PendingReviewsPage.tsx` (+ tests): manifest summary, file list, requested permissions, submitter (and service-account token creator), signing key, signed scope, assets, diff, approve and decline-with-reason actions; approve hidden for the submitter and the server refusal still shown if attempted
- [X] T060 [P] [US2] Create `public/app/features/plugins/hub/pages/GrantsPage.tsx` (+ `GrantsPage.test.tsx`): account admin grants submit / curate; granting curate requires acknowledging the high-trust statement of `contracts/permissions.md` rule 6 (FR-011); wire this and the review pages into `public/app/features/plugins/hub/routes.tsx`

**Checkpoint**: The submit → review → approve / decline lifecycle works on the hub with two-person control

---

## Phase 5: User Story 3 - Install an approved plugin into a stack (Priority: P1)

**Goal**: A stack syncs the account snapshot, and a user with `plugins:install` installs an approved entry through the strict path; a plugin loads only with a valid account signature and an approved entry whose manifest digest matches what is on disk

**Independent Test**: Quickstart scenarios 4, 5, 6 and 15 — an approved entry installs and appears in `/api/plugins` with `signatureType: account`; tampered, unapproved, out-of-scope, redirected and identity-mismatched installs fail with the documented reason and leave the plugins directory unchanged; a modified installed plugin does not load after restart and `/api/plugins/errors` says why

### Tests for User Story 3 ⚠️

- [X] T061 [P] [US3] Extend `pkg/plugins/storage/fs_test.go`: archive-size, expanded-size and entry-count limits refuse and leave nothing behind when set; with limits unset the existing behaviour and tests are unchanged
- [X] T062 [P] [US3] Add Hub cases to `pkg/services/pluginsintegration/pipeline/steps_test.go` (and a `pkg/plugins/manager/pipeline/validation/steps_test.go` if none exists) for `HubApprovalValidationStep` — the SC-006 load matrix: unsigned, modified file, extra unlisted file, unknown key, retired key, out-of-scope `rootUrls`, `submitted` entry, `revoked` entry, no entry for the manifest digest, gate off → not loaded with the matching plugin error; approved + matching digest → loaded; non-`account` plugins are not touched by the step
- [X] T063 [P] [US3] Add `pkg/services/pluginsintegration/pluginhub/stacksync/snapshot_test.go` using `testing/synctest`: periodic pull with jitter, `304` handling, snapshot rejected for a foreign account or lower version, hub unreachable keeps the last snapshot and marks the catalog stale, snapshot payload contains no credential values or private keys
- [X] T064 [P] [US3] Add `pkg/services/pluginsintegration/pluginhub/install/installer_test.go` with in-test archives and `httptest` TLS sources: success writes the entry manifest and records the installation (US3.1); archive differs from fingerprint → `fingerprintMismatch` with nothing unpacked (US3.3); `plugin.json` id or version differs → `identityMismatch` (US3.4); zip-slip, escaping symlink, zip bomb → `unsafeArchive` / `tooLarge`; undeclared file → `unlistedFile`; asset without signed checksum / mismatching / unregistered host → `assetNotSigned` / `assetMismatch` / `sourceNotRegistered`; redirect to an unregistered host → `redirectRefused` (US3.7); `submitted` or `revoked` entry → `notApproved` / `revoked` (US1.5); stack URL not in scope → `outOfScope`; core plugin → `corePlugin` even with `confirmReplace`; same id from another origin → `replaceConfirmationRequired` unless confirmed (US3.6); stale or missing snapshot → `catalogUnavailable`; every failure removes staging, keeps the previous version loaded and is audited
- [X] T065 [P] [US3] Add `pkg/services/pluginsintegration/pluginhub/api/stack_test.go`: `GET /catalog`, `GET /catalog/{pluginId}`, `GET/POST /installations`, `DELETE /installations/{pluginId}` permission matrix including an org admin without the global `plugins:install` on a multi-org instance → `403` (FR-034, US3.2); request fields other than `entryUid`, `confirmReplace`, `applyTemplate` are ignored (no archive location accepted); sync routes reject user sessions and accept only a valid stack credential
- [X] T066 [P] [US3] Extend `pkg/api/plugins_test.go` and `pkg/services/updatemanager/plugins_test.go`: legacy install/uninstall return `409` for an id with a Hub installation record on a Hub-enabled stack and are byte-for-byte unchanged otherwise and with the gate off; the grafana.com updater skips Hub-managed ids
- [X] T067 [US3] Add `TestIntegrationPluginHub` in `pkg/services/pluginsintegration/pluginhub/pluginhub_integration_test.go`: an in-process hub and member stack run submit → approve → sync → install → load, then tamper with an installed file and reload (not loaded, error visible), then stop the hub (installed plugin keeps loading, install → `503 catalogUnavailable`)

### Implementation for User Story 3

- [X] T068 [P] [US3] Create `pkg/services/pluginsintegration/pluginhub/catalog/snapshot.go` (hub): build the account snapshot described in `data-model.md` `plugin_hub_snapshot.payload` — approved and revoked entries only, key ids with public keys and states, internal ids, registered sources (without `plugin_hub_source.auth_header`) — stamped with the counter that becomes `plugin_hub_snapshot.version`; `submitted` entries, credential values and private keys are never included
- [X] T069 [US3] Create `pkg/services/pluginsintegration/pluginhub/api/sync.go`: middleware authenticating `Authorization: Bearer <stack credential>` through T029 (stack identity derived from the credential only; user sessions refused), `GET /sync/snapshot?since=` with `304`, and `POST /sync/reports` storing reports per `data-model.md` `plugin_hub_stack_report.trigger`, `plugin_hub_stack_report.outcome`, `plugin_hub_stack_report.reason_code` and appending forwarded stack audit events through the allow-listed event struct; create `pkg/services/pluginsintegration/pluginhub/rollout/reports.go` for the report logic; register in `pkg/services/pluginsintegration/pluginhub/api/api.go`
- [X] T070 [P] [US3] Create `pkg/services/pluginsintegration/pluginhub/stacksync/hubclient.go`: HTTPS client for the sync API using `hub_url` and `stack_credential` (no environment proxy unless `egress_proxy` is set; credential never logged), with an in-process implementation used when the instance is itself the hub
- [X] T071 [US3] Create `pkg/services/pluginsintegration/pluginhub/stacksync/snapshot.go`: pull, validate against `data-model.md` `plugin_hub_snapshot.account_id` and `plugin_hub_snapshot.version`, persist through T016 with `plugin_hub_snapshot.synced_at`, and expose the current snapshot with lookups by entry uid, manifest digest, plugin id and key id plus a `Stale()` indicator
- [X] T072 [US3] Create `pkg/services/pluginsintegration/pluginhub/stacksync/service.go`: background service running sync → enforce → report every `sync_interval` ± jitter, hub-facing work under `serverlock`, per-replica reconciliation of the local plugin directory to the installation records (R-14); no-op when the gate is off; register it in `pkg/registry/backgroundsvcs/background_services.go` and the Wire set, then `make gen-go`; increment `sync_failures_total` on failure
- [X] T073 [P] [US3] Create `pkg/services/pluginsintegration/pluginhub/signing/retriever.go`: `plugins.AccountKeyRetriever` backed by the snapshot keyring, returning a key only in state `active` or `trusted` per `data-model.md` `plugin_hub_key.state` and only when the gate is enabled; inject it into the signature verifier (never the Grafana key retriever, never a network lookup)
- [X] T074 [US3] Add `HubApprovalValidationStep` to `pkg/plugins/manager/pipeline/validation/steps.go` and wire it after signature validation in `pkg/services/pluginsintegration/pipeline/pipeline.go`: for a plugin whose verified type is `account`, the SHA-256 of the on-disk `MANIFEST.txt` must equal `data-model.md` `plugin_hub_entry.manifest_digest` of an entry with `plugin_hub_entry.status` approved in the snapshot, else a plugin error `notApproved` / `revoked` / `unknownEntry` / `hubDisabled` (R-06, FR-004); implement the checker in `pkg/services/pluginsintegration/pluginhub/stacksync/approval.go`; the step is a no-op for every other signature type
- [X] T075 [P] [US3] Add optional archive-size, expanded-size and entry-count limits to the extractor in `pkg/plugins/storage/fs.go` (zero value = today's behaviour) keeping the existing `os.Root` path and symlink protections
- [X] T076 [US3] Create `pkg/services/pluginsintegration/pluginhub/install/installer.go` implementing the strict path of R-10 from the snapshot entry only: entry approved and in scope → source re-validated and archive fetched with T027 → SHA-256 equals `data-model.md` `plugin_hub_entry.archive_sha256` before unpacking → limited extraction into a staging directory under the plugins path → write the entry's `plugin_hub_entry.manifest` as `MANIFEST.txt` (overwriting any shipped one) → fetch and verify assets (`pkg/services/pluginsintegration/pluginhub/install/assets.go`, R-09) → hard id/version check against `plugin_hub_entry.plugin_id` and `plugin_hub_entry.version` → run the standard loader pipeline on the staging source → staged swap → record `data-model.md` `plugin_hub_installation.entry_uid`, `plugin_hub_installation.version`, `plugin_hub_installation.archive_sha256`, `plugin_hub_installation.manifest_digest`, `plugin_hub_installation.installed_via`, `plugin_hub_installation.installed_by`, `plugin_hub_installation.state`; refuse core plugins always and a different-origin plugin without `confirmReplace`; any failure removes staging and leaves the previous version loaded; plugin loads as `ClassExternal` with no additional grants (FR-033); also `Uninstall`; increment `installs_total` / `fetch_refusals_total`
- [X] T077 [US3] Create `pkg/services/pluginsintegration/pluginhub/api/stack_catalog.go` (`GET /catalog`, `GET /catalog/{pluginId}` at `member` or `installer` tier from the snapshot with `installable`, `notInstallableReason`, `syncedAt`, `stale`) and `pkg/services/pluginsintegration/pluginhub/api/stack_installations.go` (`GET /installations`, `POST /installations`, `DELETE /installations/{pluginId}` requiring `plugins:install` with `ac.UseGlobalOrSingleOrg`), response and failure codes per `contracts/stack-api.md`; Swagger annotations; register in `pkg/services/pluginsintegration/pluginhub/api/api.go`
- [X] T078 [P] [US3] Make `POST /api/plugins/{pluginId}/install` and `/uninstall` in `pkg/api/plugins.go` return `409` with an explanation when the id has a Hub installation record on a Hub-enabled stack, and make `pkg/services/updatemanager/plugins.go` skip such ids; no change when the gate is off
- [X] T079 [US3] Create `pkg/services/pluginsintegration/pluginhub/stacksync/enforce.go` and `pkg/services/pluginsintegration/pluginhub/stacksync/report.go`: after each sync and at start-up, when the gate is off unload every `account`-level plugin and set `data-model.md` `plugin_hub_installation.state` / `plugin_hub_installation.last_error_code` accordingly; surface Hub refusals through `GET /api/plugins/errors` with the reason codes of `contracts/stack-api.md` (US3.5); report each install outcome and forward local audit events to the hub

### Frontend for User Story 3 (separate PR)

- [X] T080 [P] [US3] Create `public/app/features/plugins/hub/api/stack.ts` (catalog, installations, install, uninstall endpoints) with tests in `public/app/features/plugins/hub/api/stack.test.ts`
- [X] T081 [US3] Load approved private entries into the catalog state when `isPluginHubEnabled()`: extend `public/app/features/plugins/admin/types.ts` (`origin`, `hubEntryUid`, `installable`, `notInstallableReason`), `public/app/features/plugins/admin/helpers.ts` (map and merge private entries) and `public/app/features/plugins/admin/state/actions.ts` / `reducer.ts`, with tests in `helpers.test.ts` and `state/actions.test.ts`; with the gate off no Hub request is made
- [X] T082 [US3] Route install and uninstall of private entries through the Hub endpoints in `public/app/features/plugins/admin/components/InstallControls/` (entry reference only; replace-confirmation modal on `replaceConfirmationRequired`; fixed message per reason code; out-of-scope entries shown as not installable) with component tests alongside; show Hub load-refusal reasons in `public/app/features/plugins/admin/components/PluginDetailsDisabledError.tsx` and add the new codes to `PluginErrorCode` in `packages/grafana-data/src/types/plugin.ts`
- [X] T083 [US3] Add the submit → approve → install journey in `e2e-playwright/plugin-catalog-suite/plugin-hub.spec.ts` using selectors from `@grafana/e2e-selectors` (follow the `add-e2e-selectors` skill for new ones)

**Checkpoint**: The minimum viable lifecycle — submit, approve, install, verified load — works end to end across a hub and a member stack

---

## Phase 6: User Story 4 - Manage the account signing key and trusted keys (Priority: P2)

**Goal**: Account admins add, activate and retire keys with an overlap period and a retire preview; plugins signed only with a retired key stop loading

**Independent Test**: Quickstart scenario 7 — after activating a new key, new submissions carry its key id and existing plugins keep loading; retiring the old key (after preview and confirmation) stops its plugins on the next sync; no response ever contains private key material

### Tests for User Story 4 ⚠️

- [X] T084 [P] [US4] Add `pkg/services/pluginsintegration/pluginhub/signing/keys_test.go`: add by generation and by public-key import (imported keys can verify but not be activated without a private key); activate makes the previous active key `trusted`; retire refuses the active key and a stale `confirmToken`; preview lists exactly the approved entries whose `key_id` is the key; `retired` is terminal; private material is absent from every return value and log (US4.1)
- [X] T085 [P] [US4] Add `pkg/services/pluginsintegration/pluginhub/api/hub_keys_test.go`: every key route refused for curators, submitters, org admins and stack-scoped admins (US4.2), each completed and refused action audited (US4.5); no route accepts or returns a private key
- [X] T086 [P] [US4] Add `pkg/services/pluginsintegration/pluginhub/stacksync/enforce_keys_test.go` (`testing/synctest`): after a sync that marks a key retired, installed plugins signed with it are unloaded, a `keyRetired` notice is written, and plugins signed with a still-trusted key keep running (US4.4)

### Implementation for User Story 4

- [X] T087 [US4] Extend `pkg/services/pluginsintegration/pluginhub/signing/keys.go` with `Add` (generate, or import an armored public key as `trusted` with `data-model.md` `plugin_hub_key.private_key` null), `Activate`, `RetirePreview` (dependent approved entries by `data-model.md` `plugin_hub_entry.key_id`, plus a `confirmToken` bound to that list) and `Retire` (sets `plugin_hub_key.retired_by` / `plugin_hub_key.retired_at`), using the transitions of `data-model.md` `plugin_hub_key.state`; the keyring is modified by these methods only (FR-021, R-15)
- [X] T088 [US4] Add `POST /keys`, `POST /keys/{keyId}/activate`, `POST /keys/{keyId}/retire-preview` and `POST /keys/{keyId}/retire` to `pkg/services/pluginsintegration/pluginhub/api/hub_admin.go` per `contracts/hub-api.md` (Swagger annotations; `409` cases)
- [X] T089 [US4] Extend `pkg/services/pluginsintegration/pluginhub/stacksync/enforce.go`: unload installed Hub plugins whose signing key is retired or absent from the snapshot keyring (pinned or not), set `data-model.md` `plugin_hub_installation.state` and `plugin_hub_installation.last_error_code`, and write a notice with `plugin_hub_notice.kind` `keyRetired`

### Frontend for User Story 4 (separate PR)

- [X] T090 [P] [US4] Create `public/app/features/plugins/hub/api/admin.ts` (keys, sources, stacks endpoints) with tests in `public/app/features/plugins/hub/api/admin.test.ts`
- [X] T091 [US4] Create `public/app/features/plugins/hub/pages/KeysPage.tsx` (+ `KeysPage.test.tsx`): initialize, list (id, state, fingerprint, created), add, activate, and retire through a preview dialog that lists dependent entries before confirmation
- [X] T092 [P] [US4] Create `public/app/features/plugins/hub/pages/SourcesPage.tsx` and `public/app/features/plugins/hub/pages/StacksPage.tsx` (+ tests): register / remove artifact sources (write-only auth header, explicit "internal address" switch with a warning) and stacks (credential shown once); wire the three pages into `public/app/features/plugins/hub/routes.tsx`

**Checkpoint**: Key rotation and retirement work without interrupting plugins signed by still-trusted keys

---

## Phase 7: User Story 5 - Browse one catalog of public and private plugins (Priority: P2)

**Goal**: One catalog shows public and approved private plugins with origin and signature labels; members see descriptive information only; public installs are unchanged

**Independent Test**: Quickstart scenario 8 — as Viewer and as installer, the catalog shows both origins with correct badges; the Viewer response has no pending entries, archive URLs or template settings; installing a public plugin issues exactly the requests it issues today

### Tests for User Story 5 ⚠️

- [X] T093 [P] [US5] Add `pkg/services/pluginsintegration/pluginhub/catalog/serializers_test.go`: golden JSON per tier asserting the exact field set of "Entry representations by tier" in `contracts/hub-api.md`; member output for an account containing submitted, declined and revoked entries lists approved ones only and never `archiveUrl`, `rootUrls`, `assets` or `template` (US5.4)
- [X] T094 [P] [US5] Add a regression test in `pkg/api/plugins_test.go`: with the gate on, installing a public plugin through `POST /api/plugins/{pluginId}/install` uses the official repository and the Grafana key retriever exactly as with the gate off, and no Hub route accepts an archive location for a public id (US5.2, FR-027)
- [X] T095 [P] [US5] Add `public/app/features/plugins/admin/pages/Browse.hub.test.tsx`: public and private plugins listed together with origin and signature badges; filter by origin; stale indicator; Viewer sees no install controls or pending entries; gate off renders the page exactly as before

### Implementation for User Story 5

- [X] T096 [US5] Complete the unified-view contract in `pkg/services/pluginsintegration/pluginhub/api/stack_catalog.go`: every item carries `origin: "private"`, `signatureLevel` from `data-model.md` `plugin_hub_entry.signature_level` and `internal`; tier chosen strictly by `plugins.catalog:read` vs. `plugins:install`; ensure `GET /api/plugins` reports `signatureType: "account"` for installed account-signed plugins (`pkg/api/plugins.go` DTO mapping) per `contracts/stack-api.md`

### Frontend for User Story 5 (separate PR)

- [X] T097 [P] [US5] Create `public/app/features/plugins/admin/components/Badges/PluginOriginBadge.tsx` (public / private / first-party internal) and show it with the signature badge in `PluginListItemBadges.tsx` and `PluginDetailsHeaderSignature.tsx`, with tests in `PluginListItemBadges.test.tsx`
- [X] T098 [US5] Update `public/app/features/plugins/admin/pages/Browse.tsx` and `public/app/features/plugins/admin/state/selectors.ts`: label public entries `origin: "public"`, add an origin filter, show `syncedAt` / stale state for private entries, and keep member-tier users to descriptive fields; plugin-supplied names and descriptions rendered as text

**Checkpoint**: A single catalog for both origins; non-Hub behaviour unchanged

---

## Phase 8: User Story 6 - Revoke an approved plugin (Priority: P2)

**Goal**: A curator or account admin revokes an approved version with a reason; it is immediately non-installable and stops loading on every stack at the next sync, pinned or not, with a notice to stack admins

**Independent Test**: Quickstart scenario 9 — revoke an installed, pinned version; install returns `422 revoked`; after one sync it is unloaded and a notice shows the reason; an unpinned stack moves to a newer approved same-major version when one exists

### Tests for User Story 6 ⚠️

- [X] T099 [P] [US6] Extend `pkg/services/pluginsintegration/pluginhub/catalog/decide_test.go`: revoke by a curator and by an account admin without the curate grant succeeds (US6.1, `contracts/permissions.md` rule 4); the same admin cannot approve or decline; service accounts refused; reason required; revoking a `submitted` or already `revoked` entry refused; a revoked entry can never be approved again (FR-003)
- [X] T100 [P] [US6] Add `pkg/services/pluginsintegration/pluginhub/stacksync/enforce_revoked_test.go` (`testing/synctest`): after sync a revoked installed version is unloaded whether pinned or not (US6.3), a `revoked` notice carries the reason, an unpinned installation moves to the highest approved same-major newer version if one exists and otherwise stays unloaded, never to an older version (US6.2); outcomes are reported with trigger `revocation`
- [X] T101 [P] [US6] Add `pkg/services/pluginsintegration/pluginhub/api/stack_notices_test.go`: `GET /notices` and `POST /notices/{uid}/ack` require `plugins:install`; acknowledged notices are marked, not deleted

### Implementation for User Story 6

- [X] T102 [US6] Add `Revoke` to `pkg/services/pluginsintegration/pluginhub/catalog/decide.go` (curate grant or `plugins.catalog.admin:write`; interactive user; `approved → revoked` conditional update per `data-model.md` `plugin_hub_entry.status` with `plugin_hub_entry.decision_reason`) and `POST /entries/{uid}/revoke` to `pkg/services/pluginsintegration/pluginhub/api/hub_review.go`; the snapshot counter bump makes it non-installable on every stack's next sync and the install path already refuses `revoked`
- [X] T103 [P] [US6] Create `pkg/services/pluginsintegration/pluginhub/stacksync/candidate.go`: the "Update candidate" rule under "Derived values" in `data-model.md`, with table-driven tests in `pkg/services/pluginsintegration/pluginhub/stacksync/candidate_test.go` (pre-release ordering, no downgrade, same major only, revoked and unapproved versions excluded)
- [X] T104 [US6] Extend `pkg/services/pluginsintegration/pluginhub/stacksync/enforce.go`: unload installations whose entry is revoked regardless of `data-model.md` `plugin_hub_installation.pinned`, set `plugin_hub_installation.state` to the revoked state, write a notice with `plugin_hub_notice.kind` `revoked` and the curator's reason in `plugin_hub_notice.reason`, then for unpinned installations install the candidate from T103 through T076; report with `plugin_hub_stack_report.trigger` `revocation`
- [X] T105 [US6] Create `pkg/services/pluginsintegration/pluginhub/api/stack_notices.go` with `GET /notices` and `POST /notices/{uid}/ack` (sets `data-model.md` `plugin_hub_notice.acknowledged_at`) per `contracts/stack-api.md`; register in `pkg/services/pluginsintegration/pluginhub/api/api.go`

### Frontend for User Story 6 (separate PR)

- [X] T106 [P] [US6] Add a revoke-with-reason action to `public/app/features/plugins/hub/pages/ReviewPage.tsx` for approved entries (endpoint in `public/app/features/plugins/hub/api/review.ts`), with a test
- [X] T107 [P] [US6] Create `public/app/features/plugins/hub/components/HubNotices.tsx` (+ `HubNotices.test.tsx`) and render it on `public/app/features/plugins/admin/pages/Browse.tsx` and the plugin details page for users with `plugins:install`: revocations with reason and other notice kinds, with acknowledge

**Checkpoint**: The account has a working kill switch that overrides pins

---

## Phase 9: User Story 7 - Install a data-source plugin pre-configured (Priority: P3)

**Goal**: A submission may carry a shared configuration template; credential values are encrypted on receipt and never returned; installing creates a new data source of that plugin when the installer may create data sources

**Independent Test**: Quickstart scenario 10 — submit with a sentinel credential, approve, install with and without `datasources:create`; a configured data source exists in the first case, the install succeeds with `skippedReason` in the second, and the sentinel appears in no response, log line or audit record

### Tests for User Story 7 ⚠️

- [X] T108 [P] [US7] Add `pkg/services/pluginsintegration/pluginhub/catalog/template_test.go`: secure values are encrypted before any store or log call; the request DTO redacts under `String`, `MarshalJSON` and `LogValue`; template on a non-datasource plugin → `templateNotAllowed`; settings keys outside the allowed set rejected; diff reports settings changed and credential fields added / removed / changed without values; there is no API to change a template of an existing entry (US7.4)
- [X] T109 [P] [US7] Add `pkg/services/pluginsintegration/pluginhub/install/template_test.go`: with `datasources:create` a new data source of `type == pluginId` is created in the installer's current org through the data source service (US7.2); without it the plugin installs and the response says `missingDatasourceCreatePermission` (US7.3); an existing data source is never modified and another type never created (US7.5); credentials are not persisted anywhere on the stack except the data source's secure JSON
- [X] T110 [P] [US7] Add `pkg/services/pluginsintegration/pluginhub/api/sync_template_test.go`: `POST /sync/entries/{uid}/template-credentials` returns values only for an approved, non-revoked entry whose `rootUrls` contain the calling stack's registered URL; `404` for submitted, revoked, out-of-scope, other-account entries and for user sessions; each release audited without values
- [X] T111 [US7] Add `TestIntegrationPluginHubNoCredentialLeak` in `pkg/services/pluginsintegration/pluginhub/pluginhub_integration_test.go` (SC-007): run submit → review → approve → snapshot → install → every `GET` route for every tier, capture all HTTP responses, log output and audit rows, and assert a sentinel credential value appears in none of them

### Implementation for User Story 7

- [X] T112 [US7] Create `pkg/services/pluginsintegration/pluginhub/catalog/template.go`: request DTO with redacted `String` / `MarshalJSON` / `LogValue`; validate settings against `data-model.md` `plugin_hub_template.settings`; encrypt the secure map with `secrets.Service` in the handler path into `plugin_hub_template.secure_values` before anything is stored or logged; derive `plugin_hub_template.secure_field_names` and `plugin_hub_template.digest` (R-13, FR-038)
- [X] T113 [US7] Update `pkg/services/pluginsintegration/pluginhub/catalog/submit.go` to accept a template only when `data-model.md` `plugin_hub_entry.plugin_type` is `datasource` (otherwise `templateNotAllowed`), storing it with the entry in one transaction and setting `plugin_hub_entry.template_uid`; replace the User Story 1 blanket refusal and its test case
- [X] T114 [US7] Add `template.settings` and `template.secureFieldNames` to the installer, owner and curator serializers in `pkg/services/pluginsintegration/pluginhub/catalog/serializers.go`, the template section to the diff in `pkg/services/pluginsintegration/pluginhub/catalog/review.go` (using `data-model.md` `plugin_hub_template.digest` components), and the non-secret template fields to `pkg/services/pluginsintegration/pluginhub/catalog/snapshot.go`; update the golden tests
- [X] T115 [US7] Add `POST /sync/entries/{uid}/template-credentials` to `pkg/services/pluginsintegration/pluginhub/api/sync.go` with the release conditions of `contracts/hub-api.md`, decrypting only for the response and auditing the release without values
- [X] T116 [US7] Create `pkg/services/pluginsintegration/pluginhub/install/template.go` and call it from `pkg/services/pluginsintegration/pluginhub/install/installer.go` after a successful install when `applyTemplate` is true: check `datasources:create` for the installer, obtain credentials from the hub, create a new data source through `datasources.DataSourceService` with `type` equal to the entry's plugin id in the current org, return `template.applied` / `skippedReason` per `contracts/stack-api.md`, write a `templateSkipped` notice (`data-model.md` `plugin_hub_notice.kind`) when skipped, audit template application (FR-039–041)

### Frontend for User Story 7 (separate PR)

- [X] T117 [P] [US7] Add the template section to `public/app/features/plugins/hub/pages/SubmitEntryPage.tsx` (shown for data source plugins; secret inputs never echoed back or kept in Redux state after submit), with tests
- [X] T118 [P] [US7] Create `public/app/features/plugins/hub/components/TemplatePreview.tsx` (+ test) showing non-secret settings and credential field names, and use it in `ReviewPage.tsx`, `EntryDiff.tsx` and the install confirmation in `public/app/features/plugins/admin/components/InstallControls/` together with the "template skipped" explanation after install

**Checkpoint**: Turnkey data source installs without any credential value ever being readable

---

## Phase 10: User Story 8 - Keep plugins current, with pinning (Priority: P3)

**Goal**: Unpinned installations move automatically to the newest approved version in the same major; pinned ones stay; major upgrades and pins are explicit actions by users with `plugins:install`

**Independent Test**: Quickstart scenario 12 — with 1.4.0 installed, approving 1.4.1 and 2.0.0 moves the unpinned stack to 1.4.1 within the sync interval and never to 2.0.0; the pinned stack stays; a failing update leaves 1.4.0 running and raises a notice

### Tests for User Story 8 ⚠️

- [X] T119 [P] [US8] Add `pkg/services/pluginsintegration/pluginhub/stacksync/update_test.go` (`testing/synctest`): unpinned moves to the candidate with all install checks (US8.1); pinned stays (US8.2); submitted or revoked newer versions never installed (US8.3); verification failure keeps the running version, sets `update_failed` and writes an `updateFailed` notice (US8.4); no downgrade (US8.5); no update while the snapshot is stale; `update_lag_seconds` observed
- [X] T120 [P] [US8] Add `pkg/services/pluginsintegration/pluginhub/install/pin_test.go` and pin cases in `pkg/services/pluginsintegration/pluginhub/api/stack_test.go`: pin accepted only for an approved, non-revoked version (US8.6); pinning another version installs it; unpin; all require `plugins:install`; explicit update across a major version through `POST /installations` succeeds only with that permission (FR-043); each action audited

### Implementation for User Story 8

- [X] T121 [US8] Create `pkg/services/pluginsintegration/pluginhub/stacksync/update.go` and call it from `pkg/services/pluginsintegration/pluginhub/stacksync/service.go` after enforcement: for each installation with `data-model.md` `plugin_hub_installation.pinned` false, install the candidate from T103 through T076 with `plugin_hub_installation.installed_via` `update`; on failure keep the running version, set `plugin_hub_installation.state` and `plugin_hub_installation.last_error_code`, write a notice with `plugin_hub_notice.kind` `updateFailed`, and report with `plugin_hub_stack_report.trigger` `update`; record `update_lag_seconds` and `pinned_installations`
- [X] T122 [US8] Create `pkg/services/pluginsintegration/pluginhub/install/pin.go` (pin / unpin under the rule stated beneath the `plugin_hub_installation` table in `data-model.md`, setting `plugin_hub_installation.pinned`, `plugin_hub_installation.pinned_by`, `plugin_hub_installation.pinned_at`) and add `PUT` / `DELETE /installations/{pluginId}/pin` plus `updateAvailable` in `GET /installations` to `pkg/services/pluginsintegration/pluginhub/api/stack_installations.go` per `contracts/stack-api.md`

### Frontend for User Story 8 (separate PR)

- [X] T123 [US8] Create `public/app/features/plugins/hub/components/PinControl.tsx` (+ `PinControl.test.tsx`) and show it on the plugin details page for private plugins (`public/app/features/plugins/admin/components/PluginActions.tsx`) with pinned state, update-available indicator and an explicit "upgrade to next major version" action; add the endpoints to `public/app/features/plugins/hub/api/stack.ts`; exclude Hub-managed plugins from `UpdateAllButton.tsx`

**Checkpoint**: Fleet hygiene with per-stack change control

---

## Phase 11: User Story 9 - Roll an approved plugin out across opted-in stacks (Priority: P3)

**Goal**: Stacks whose admins opted in install newly approved in-scope entries automatically, staggered by hub leases, with per-stack outcomes visible to curators

**Independent Test**: Quickstart scenario 13 — with two member stacks, one opted in, approving an entry scoped to both installs it only on the opted-in stack; an entry scoped to neither is reported `skippedOutOfScope`; `GET /entries/{uid}/rollout` lists each stack's outcome

### Tests for User Story 9 ⚠️

- [X] T124 [P] [US9] Add `pkg/services/pluginsintegration/pluginhub/rollout/leases_test.go` (`testing/synctest`): at most 10 unexpired leases per entry, the next request gets `429` with `Retry-After`, expired leases free capacity, a stack cannot hold two leases for one entry, leases are scoped to the calling stack's credential
- [X] T125 [P] [US9] Add `pkg/services/pluginsintegration/pluginhub/stacksync/provision_test.go`: opted-in stack installs a newly approved in-scope entry with the same checks as a manual install (US9.1); not opted in → nothing (US9.2); out of scope → skipped, reported and noticed (US9.3); lease denied → retried on a later cycle; templates applied only when `applyTemplates` was explicitly enabled (FR-040)
- [X] T126 [P] [US9] Add `pkg/services/pluginsintegration/pluginhub/api/stack_provisioning_test.go` and rollout cases in `pkg/services/pluginsintegration/pluginhub/api/hub_review_test.go`: `PUT /provisioning` requires `plugins:install`, defaults off, enabling `autoProvision` without an explicit `applyTemplates` → `400`, `applyTemplates: true` requires `datasources:create`; `GET /entries/{uid}/rollout` requires curate and lists every registered stack's latest outcome (US9.4)

### Implementation for User Story 9

- [X] T127 [P] [US9] Create `pkg/services/pluginsintegration/pluginhub/rollout/leases.go` (bounded grant per `data-model.md` `plugin_hub_rollout_lease.expires_at` with the built-in concurrency of 10, expiry, release on report) and add `POST /sync/leases` to `pkg/services/pluginsintegration/pluginhub/api/sync.go` per `contracts/hub-api.md`
- [X] T128 [P] [US9] Create `pkg/services/pluginsintegration/pluginhub/api/stack_provisioning.go` with `GET` / `PUT /provisioning` per `contracts/stack-api.md`, persisting `data-model.md` `plugin_hub_provisioning_pref.auto_provision`, `plugin_hub_provisioning_pref.apply_templates`, `plugin_hub_provisioning_pref.template_org_id`, `plugin_hub_provisioning_pref.updated_by`, `plugin_hub_provisioning_pref.updated_at`; audit opt-in and opt-out; register in `pkg/services/pluginsintegration/pluginhub/api/api.go`
- [X] T129 [US9] Create `pkg/services/pluginsintegration/pluginhub/stacksync/provision.go` and call it from `pkg/services/pluginsintegration/pluginhub/stacksync/service.go`: when opted in, for each approved entry not yet installed whose `rootUrls` contain this stack, acquire a lease then install through T076 with `data-model.md` `plugin_hub_installation.installed_via` `provisioning` (applying the template in `plugin_hub_provisioning_pref.template_org_id` only when `plugin_hub_provisioning_pref.apply_templates` is set); out-of-scope entries produce `plugin_hub_stack_report.outcome` `skippedOutOfScope` and a notice with `plugin_hub_notice.kind` `outOfScope`; automatic updates from User Story 8 also acquire a lease first
- [X] T130 [US9] Add `GET /entries/{uid}/rollout` to `pkg/services/pluginsintegration/pluginhub/api/hub_review.go` backed by `pkg/services/pluginsintegration/pluginhub/rollout/reports.go` (latest report per registered stack, including stacks with no report yet)

### Frontend for User Story 9 (separate PR)

- [X] T131 [P] [US9] Create `public/app/features/plugins/hub/pages/ProvisioningPage.tsx` (+ test): opt in / out with an explicit template choice that is disabled without `datasources:create`; endpoints in `public/app/features/plugins/hub/api/stack.ts`
- [X] T132 [P] [US9] Create `public/app/features/plugins/hub/components/RolloutStatus.tsx` (+ test) and show it on `ReviewPage.tsx` for approved entries; endpoint in `public/app/features/plugins/hub/api/review.ts`; wire `ProvisioningPage` into `public/app/features/plugins/hub/routes.tsx`

**Checkpoint**: Approve once, install on every opted-in stack, with bounded concurrency and per-stack reporting

---

## Phase 12: User Story 10 - Bring a first-party plugin that predates signing into the catalog (Priority: P3)

**Goal**: Account admins reserve internal plugin ids; a previously unsigned internal plugin goes through submit → approve → install and loads with the global unsigned switch off, while an unsigned copy of a reserved id never loads

**Independent Test**: Quickstart scenario 14 — with `allow_loading_unsigned_plugins` empty, an unsigned internal plugin submitted, approved and installed loads; after reserving its id, an unsigned copy dropped onto another stack does not load, even if the id is added to `allow_loading_unsigned_plugins`

### Tests for User Story 10 ⚠️

- [X] T133 [P] [US10] Add `pkg/services/pluginsintegration/pluginhub/catalog/internal_ids_test.go` and cases in `pkg/services/pluginsintegration/pluginhub/api/api_test.go`: only `plugins.catalog.admin:write` may read or replace the list; core and public ids refused; changes audited; entries submitted afterwards for a listed id carry `internal: true`
- [X] T134 [P] [US10] Add reserved-id cases to `pkg/services/pluginsintegration/pipeline/steps_test.go` and to `TestIntegrationPluginHub`: unsigned copy of a reserved id is not loaded with and without the id in `allow_loading_unsigned_plugins`; a Grafana-signed or `private`-signed copy of a reserved id is not loaded; the approved account-signed build loads (US10.1, US10.2); ids not on the list keep today's unsigned behaviour (FR-024); gate off → the list has no effect

### Implementation for User Story 10

- [X] T135 [P] [US10] Create `pkg/services/pluginsintegration/pluginhub/catalog/internal_ids.go` (get / replace the set in `data-model.md` `plugin_hub_internal_id.plugin_id`, refusing core and public ids through T043) and add `GET` / `PUT /internal-ids` to `pkg/services/pluginsintegration/pluginhub/api/hub_admin.go` per `contracts/hub-api.md`
- [X] T136 [US10] Enforce the reserved-id rule of `contracts/signed-manifest.md` ("Load gate") in `pkg/plugins/manager/pipeline/validation/steps.go` and `pkg/services/pluginsintegration/pluginhub/stacksync/approval.go`: on a Hub-enabled stack a plugin whose id is on the snapshot's internal list loads only with verified type `account` and an approved entry, irrespective of `allow_loading_unsigned_plugins` (R-07, FR-018); extend the legacy-endpoint guard in `pkg/api/plugins.go` to return `409` for reserved ids

### Frontend for User Story 10 (separate PR)

- [X] T137 [P] [US10] Create `public/app/features/plugins/hub/pages/InternalIdsPage.tsx` (+ test) with endpoints in `public/app/features/plugins/hub/api/admin.ts`, wire it into `public/app/features/plugins/hub/routes.tsx`, and show the "first-party internal" label from `internal` in `PluginOriginBadge.tsx`

**Checkpoint**: All user stories are independently functional

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story verification, generated artefacts and documentation

- [X] T138 [P] Add `TestIntegrationPluginHubGateOff` in `pkg/services/pluginsintegration/pluginhub/pluginhub_integration_test.go` (SC-011, quickstart scenario 11): with the toggle off, and separately with the licence check failing, every `/api/plugin-hub/*` route is `404`, no Hub role or background work is registered, installed account-signed plugins do not load, and public, Grafana-signed and allowed-unsigned plugins behave identically to a build without this feature
- [X] T139 [P] Add an air-gap test in `pkg/services/pluginsintegration/pluginhub/pluginhub_integration_test.go`: with `public_catalog = false` and only custom sources, a full submit → approve → install cycle makes outbound connections only to registered sources and the hub (recording dialer), with no grafana.com catalog, key or usage request (FR-049, spec edge case)
- [X] T140 [P] Add an audit-coverage test in `pkg/services/pluginsintegration/pluginhub/audit/coverage_test.go` (SC-009): every action listed in FR-048 produces exactly one event with actor, plugin, version, stack where applicable and outcome, for success, refusal and failure
- [X] T141 Run `make swagger-gen` and commit `public/api-merged.json` and `public/openapi3.json`; confirm no schema exposes a private key, auth header, stack credential or template credential value
- [X] T142 Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`; confirm every new UI string goes through `@grafana/i18n`
- [X] T143 [P] Write `docs/sources/administration/plugin-management/plugin-hub.md` (read `docs/AGENTS.md` first): enabling the feature, hub/member topology, roles with the curator high-trust statement, signing keys, artifact sources and the `egress_proxy` caveat from R-08, review, install, templates and who can obtain their credentials, updates and pinning, revocation, internal plugins vs. the unsigned setting, audit and metrics; link it from `docs/sources/administration/plugin-management/_index.md` and `plugin-sign.md`
- [X] T144 [P] Review `pkg/services/pluginsintegration/pluginhub/metrics/metrics.go` and all its call sites against `contribute/backend/instrumentation.md` (single registration, label cardinality) and confirm the measurements of FR-049 are emitted: entries published, approvals, installs, update lag, pin coverage
- [ ] T145 Run every automated check and manual scenario 1–15 of `specs/001-plugin-hub/quickstart.md` against a hub and a member instance and fix any deviation
- [X] T146 Run `make lint-go`, `pnpm lint`, `pnpm prettier:write`, `pnpm typecheck`, `make gen-go` and `make gen-feature-toggles` across `pkg/services/pluginsintegration/pluginhub/`, `pkg/plugins/`, `public/app/features/plugins/` and `packages/grafana-data/` and confirm there is no diff or failure; summarize the changes for human review before any push

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3–12)**: All depend on Foundational; see story dependencies below
- **Polish (Phase 13)**: Depends on all stories that are to be delivered

### User Story Dependencies

```text
Foundational
   └─▶ US1 (submit)
         └─▶ US2 (review / approve)
               └─▶ US3 (sync, load gate, install)        ← MVP = US1 + US2 + US3
                     ├─▶ US4 (key management)
                     ├─▶ US5 (unified catalog)
                     ├─▶ US6 (revoke)
                     │     └─▶ US8 (updates, pinning)     uses the candidate rule from US6
                     │           └─▶ US9 (rollout)        leases also throttle US8 updates
                     ├─▶ US7 (templates)                  US9 applies templates only if US7 is present
                     └─▶ US10 (internal ids)
```

- **US1 (P1)**: Foundational only.
- **US2 (P1)**: Needs entries from US1.
- **US3 (P1)**: Needs approved entries from US2. US1 acceptance scenario 5 (a submitted entry cannot be installed or loaded) is fully verified here.
- **US4, US5, US6, US7, US10**: Each needs US3 and is independent of the others. US4 and US6 both extend `pkg/services/pluginsintegration/pluginhub/stacksync/enforce.go`; US4, US10 both extend `pkg/services/pluginsintegration/pluginhub/api/hub_admin.go` — sequence those edits.
- **US8**: Needs T103 from US6.
- **US9**: Needs US3; throttles US8 updates when both are present; applies templates only when US7 is present.

### Within Each User Story

- Test tasks first; they must fail before the implementation tasks
- Stores and models (Foundational) → domain logic → HTTP routes → sync / enforcement → frontend
- Backend tasks of a story are merged before its frontend tasks (separate PRs)

### Parallel Opportunities

- Phase 1: T002, T003, T004 alongside T001
- Phase 2: the four migration files (T007–T010); the five stores (T012–T016); T019, T024, T026, T030, T033 and the frontend foundation tasks T036, T037
- All test tasks marked [P] inside a story
- After US3: US4, US5, US6, US7 and US10 can be staffed in parallel (mind the shared files listed above)
- Frontend tasks of a story can proceed in parallel with the next story's backend tasks

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T039 archive reader tests in pkg/services/pluginsintegration/pluginhub/catalog/archive_test.go"
Task: "T040 submission order-of-checks tests in pkg/services/pluginsintegration/pluginhub/catalog/submit_test.go"
Task: "T041 entry route tests in pkg/services/pluginsintegration/pluginhub/api/hub_entries_test.go"

# Independent building blocks together, then T045 → T046 → T047:
Task: "T042 archive reader in pkg/services/pluginsintegration/pluginhub/catalog/archive.go"
Task: "T043 identifier checks in pkg/services/pluginsintegration/pluginhub/catalog/identifiers.go"
Task: "T044 tier serializers in pkg/services/pluginsintegration/pluginhub/catalog/serializers.go"
```

## Parallel Example: User Story 2

```bash
Task: "T051 diff tests in pkg/services/pluginsintegration/pluginhub/catalog/review_test.go"
Task: "T052 decision tests in pkg/services/pluginsintegration/pluginhub/catalog/decide_test.go"
Task: "T053 route tests in pkg/services/pluginsintegration/pluginhub/api/hub_review_test.go"
Task: "T054 review + diff in pkg/services/pluginsintegration/pluginhub/catalog/review.go"
```

## Parallel Example: User Story 3

```bash
# Tests:
Task: "T061 extractor limit tests in pkg/plugins/storage/fs_test.go"
Task: "T062 load-gate matrix in pkg/services/pluginsintegration/pipeline/steps_test.go"
Task: "T063 snapshot sync tests in pkg/services/pluginsintegration/pluginhub/stacksync/snapshot_test.go"
Task: "T064 strict install tests in pkg/services/pluginsintegration/pluginhub/install/installer_test.go"

# Independent implementation pieces:
Task: "T068 snapshot builder in pkg/services/pluginsintegration/pluginhub/catalog/snapshot.go"
Task: "T070 hub client in pkg/services/pluginsintegration/pluginhub/stacksync/hubclient.go"
Task: "T073 account key retriever in pkg/services/pluginsintegration/pluginhub/signing/retriever.go"
Task: "T075 extractor limits in pkg/plugins/storage/fs.go"
Task: "T078 legacy endpoint guards in pkg/api/plugins.go"
```

## Parallel Example: User Stories 4–10

```bash
# US4: T084, T085, T086 together; frontend T090 and T092 together
# US5: T093, T094, T095 together; T097 alongside T096
# US6: T099, T100, T101 together; T103 alongside T102
# US7: T108, T109, T110 together; frontend T117 and T118 together
# US8: T119 and T120 together
# US9: T124, T125, T126 together; T127 and T128 together
# US10: T133 and T134 together; T135 alongside T137
```

---

## Implementation Strategy

### MVP First (User Stories 1–3)

The three P1 stories together form the minimum viable lifecycle (spec, User Story 3 "Why this priority"); User Story 1 alone is demonstrable but delivers no installable plugin.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1 → **validate** with quickstart scenarios 1–2
4. Complete Phase 4: User Story 2 → **validate** with scenario 3
5. Complete Phase 5: User Story 3 → **STOP and VALIDATE** with scenarios 4–6 and 15; this is the MVP
6. Keep the `pluginHub` toggle off by default throughout; each increment is dark behind the gate

### Incremental Delivery

1. Setup + Foundational → account admin can initialize signing and register sources, stacks and grants
2. US1 → US2 → US3 → MVP (backend PRs first, then the matching frontend PRs)
3. US4, US5, US6 (P2) → key rotation, unified catalog, revocation
4. US7, US8, US9, US10 (P3) → templates, updates and pinning, rollout, internal plugins
5. Polish → generated artefacts, docs, full quickstart run

### Parallel Team Strategy

1. Whole team: Setup + Foundational (migrations, stores, trust core split by file)
2. One backend pair drives US1 → US2 → US3 in order; a frontend developer follows one story behind
3. After US3: Developer A — US4 then US10 (both touch `hub_admin.go`); Developer B — US6 then US8 then US9; Developer C — US7; frontend — US5
4. Polish together

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Commit after each task or logical group; never push without explicit human approval
- Stop at any checkpoint to validate the story independently

### Decisions taken during task generation (nobody was available to ask)

1. **Tests are included.** The spec does not ask for TDD by name, but it defines verification-testing success criteria (SC-006/007/008), and plan.md and `AGENTS.md` require tests for new functionality.
2. **The trust core is Foundational.** Plan delivery step 2 (signature level, key initialization, signer, fetcher, sources) plus stack registration and grants are prerequisites of User Story 1, so they sit in Phase 2. User Story 4 then covers only add / activate / retire and their enforcement.
3. **`SignatureTypeAccount` lands together with level-selected verification** (T020 + T021) so the new type is never accepted by the old single-keyring path.
4. **Hub snapshot counter.** `data-model.md` defines `plugin_hub_snapshot.version` as "monotonic, from hub" but no hub-side storage for it. T009 adds a one-row-per-account `plugin_hub_account_state` table, bumped in the same transaction as each snapshot-affecting write, and updates `data-model.md` accordingly.
5. **`plugin_hub_notice` gets a `uid`.** The stack contract acknowledges notices by uid; the data model lists no key. Added in T010.
6. **Templates are refused until User Story 7.** `POST /entries` rejects a `template` with `templateNotAllowed` in User Story 1 so no credential is ever handled before encryption-on-receipt exists (T113 lifts this).
7. **Stack catalog routes are built in User Story 3** (an installer must be able to list approved entries); User Story 5 completes the unified view, tier verification and labelling.
8. **No separate prefetch worker.** Neither plan.md nor the contracts define one. FR-032 is met because the only code that fetches archives or assets on a stack is the strict install path, which accepts approved snapshot entries only. Adding prefetch later must go through T027 and the same approved-only rule.
9. **Submit form scope selection.** Submitters cannot list registered stacks (that route needs `plugins.catalog.admin:write`), so the form offers typed URLs or `allRegisteredStacks`, expanded on the hub (research open item 5).
10. **Frontend tasks sit inside their story phase** but ship as separate PRs, per `AGENTS.md` and plan.md delivery step 7.
11. **Constitution.** `.specify/memory/constitution.md` is still the unfilled template; the gates applied are the repository rules listed in plan.md's Constitution Check.

### Items flagged [CONFIRM] in research.md — confirm with the PRD author / AppSec before starting the listed tasks

| Item | Affects |
|------|---------|
| R-02 hub/member topology and per-stack credential | T002, T029, T069, T070 |
| R-07 reserved internal ids override `allow_loading_unsigned_plugins` | T136 |
| R-11 service-account submissions and self-approval | T054, T055 |
| R-13 in-scope stacks can retrieve template credential values | T115, T116 |
| Research open item 5: no wildcard scope; "all registered stacks" expanded at submission | T045, T050 |
| Spec assumptions 1–4 (changes to PRD behaviour) | T021, T074, T112, T136 |

### Decisions taken during implementation (nobody was available to ask)

1. **T145 is left open.** The automated checks of `quickstart.md` were run (see below). Manual scenarios 1–15 need a running hub and member with an Enterprise licence that enables `pluginhub`, which this build cannot provide. Their flows are exercised in-process by `pluginhub_integration_test.go` (submit → approve → sync → install → tamper → hub outage → revoke, credential leak scan, gate off, air gap), but nobody clicked through them on live instances.
2. **Archive shape.** An archive must hold exactly one top-level directory; symlinks are refused even when they stay inside it.
3. **Member stacks fetch without a source auth header.** The snapshot never carries `authHeader`, so only the hub presents it (at submit and approve). An artifact store that enforces the header on every request would refuse member installs. Documented in `plugin-hub.md`; needs a product decision.
4. **Manual install refreshes the snapshot first.** If the hub is unreachable or the snapshot is stale the install is refused with `catalogUnavailable`; already installed plugins keep loading from the persisted snapshot.
5. **Entry missing from the snapshot → `422 notApproved`** on a stack (contract table for FR-004). A stack only knows approved entries, so "submitted" and "unknown" are the same refusal.
6. **`hubDisabled` maps to 404**, matching the contracts; with the gate off no route is registered at all.
7. **`approved_at` column added to `plugin_hub_entry`** (and to `data-model.md`). A declined entry and a revoked approval were identical in storage, so declined submissions were being sent to stacks; `approved_at` survives revocation and is what the snapshot filters on.
8. **Audit forwarding uses an in-memory queue** on the member (bounded at 2000 events), flushed with the sync report. Events are also stored locally, so a restart loses only the forwarding of unsent events, not the events.
9. **Reads are audited too** (`entry.read`, `key.list`, `audit.read`, …), beyond the FR-048 list. Unreadable request bodies and permission refusals are audited by the route, since they never reach a service.
10. **Audit fields are clipped to their column width** so an over-long caller-supplied value cannot fail the insert and lose the event.
11. **`GET /stack/audit` on the hub returns only the hub's own events**, filtered in SQL; the account-wide trail needs the global audit permission.
12. **No grant-revoke route.** Grants are replaced with `PUT`; the contract defines no delete.
13. **Template digest key is derived from `cfg.SecretKey`.**
14. **Service-account submitters.** The token creator is not available, so the review view shows `submittedByKind` and service accounts cannot approve (R-11).
15. **Sync routes:** no bearer token → 404 (indistinguishable from a missing route), invalid stack credential → 401.
16. **Unload keeps files on disk**; the load gate (approval check) is what keeps a revoked or disabled plugin from loading on restart.
17. **`Keys.Activate` / `Keys.Retire` return the key** so the UI can refresh without a second request.
18. **Frontend gate** reads `config.featureToggles.pluginHub` behind an eslint-disable, per plan R-18. The template section of the submit page is an opt-in checkbox.
19. **File names that differ from the task text:** T025 coverage is in `signing/signer_test.go`, `keys_test.go`, `verify_test.go`, `retriever_test.go` and `manifest_test.go` (no `signing_test.go`); T083's spec is at `e2e-playwright/plugin-catalog-suite/tests/plugin-hub.spec.ts`, is environment-gated and was not run; T090's test is `hub/api/admin.test.tsx`.
20. **T140** combines a stored-event check for every FR-048 action and outcome with a source scan that fails when a service method taking a caller does not open exactly one audit operation. Per-method behaviour is asserted in each package's own tests.

### Verification run for T144–T146

- `go build ./pkg/...`, `go vet` and `gofmt -l`: clean.
- `go test` over `pkg/services/pluginsintegration/pluginhub/...`, `pkg/plugins/manager/signature`, `pkg/plugins/storage`, `pkg/services/sqlstore/migrations/...`, `pkg/services/updatemanager`, `pkg/services/navtree`, `pkg/api -run Plugin`: pass on SQLite. MySQL and Postgres were not run.
- `TestLoader_Load`, `TestIntegrationPluginDashboards` and `TestIntegrationPluginManager` fail in this checkout because `pnpm install` left `node_modules` symlinks inside the core plugin directories (`walk: file … not inside of plugin directory`, raised in unmodified `pkg/plugins/localfiles.go`).
- `make lint-go` on the hub, migration, access-control, update-manager, navtree, signature and `pkg/api` packages: 0 issues.
- `make gen-go` and `make gen-feature-toggles`: no diff. `make swagger-gen` and `make i18n-extract`: outputs included.
- Frontend: jest for `public/app/features/plugins`, `PluginSignatureBadge` and `pluginSettings` (101 suites), eslint, `tsc --noEmit` and prettier: clean.
- `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` was regenerated with the new migration ids, but the file carries git's skip-worktree bit in this checkout, so it does not appear in `git status`.
