# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `specs/001-audit-compliance-streaming/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. FR-002 requires an automated inventory check, SC-001 to SC-008 are defined by tests, and the plan has a test strategy.

**Organization**: Tasks are grouped by user story. Each story ends in a testable increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task
- **[Story]**: The user story the task belongs to
- A reference such as `audit_hold.reason` names a table and column whose rules are defined in [data-model.md](./data-model.md)
- "R1" to "R16" refer to sections of [research.md](./research.md)

**For every task**: read the `docs/` guides `AGENTS.md` names for the area, add only `options/locale/locale_en-US.json` strings, use the current year in new `.go` headers, and run `make fmt` and the matching linter. Outside the tests named here, extend an existing test instead of adding one.

## Decisions made while generating tasks

Nobody was available to confirm these. They refine the plan without changing its scope.

1. **Deferred events recorded inside a transaction** are written in their own transaction after the outer commit, and spooled if that fails. Writing them in the pre-commit hook would refuse an action that the inventory says cannot be refused. This needs `db.AfterCommit` beside `db.BeforeCommit`; the stream dispatcher uses it too.
2. **Inventory test cases** live in one file per area (`tests/integration/audit_inventory_<area>_test.go`), so that the areas of US1 can proceed in parallel. The shared runner stays in `audit_compliance_test.go`.
3. **All inventory entries and new action names** are added in the foundation. The runner lists entries still without a case until T042 makes that a failure.
4. **Cleanup is suspended** in compliance mode from T019 until US4 delivers the hold-aware purge. Otherwise today's job would delete linked events without evidence.
5. **More sign-in paths than research R8 names**: the code also creates sessions in `autoSignIn` and `handleAccountActivation` (`routers/web/auth/auth.go`) and in `routers/web/auth/oauth.go`. All are covered by T024, because FR-002 covers every successful sign-in.
6. **Client IP**: `modules/private/internal.go` already forwards `SSH_CONNECTION` as `X-Real-IP`. What remains is the built-in SSH server, and hooks run by HTTP pushes, which report `127.0.0.1` (T034).
7. **Package visibility**: no separate package access setting was found, only the owner's visibility, so the conditional `*:package:visibility` action is omitted. T031 rechecks this.

---

## Phase 1: Setup

**Purpose**: Configuration and dependencies

- [X] T001 Add `COMPLIANCE_ENABLED`, `INTEGRITY_KEY`, `INTEGRITY_KEY_URI` (through `loadSecret`) and `MIN_RETENTION_DAYS` to `modules/setting/audit.go`, with the validation in contracts/config-and-cli.md "Startup in compliance mode" that needs no database: output not `database`, key missing, shorter than 32 characters, or set twice. Extend `modules/setting/audit_test.go`
- [X] T002 [P] Add `gitea generate secret AUDIT_INTEGRITY_KEY` to `cmd/generate.go`
- [X] T003 [P] Document the new `[audit]` options and the changed `[cron.delete_old_audit_events]` behavior in `custom/conf/app.example.ini`
- [X] T004 [P] Run `BenchmarkInsertEvent` in `models/audit/audit_event_benchmark_test.go` on the unchanged code and keep the figures as the baseline for T021

---

## Phase 2: Foundational

**Purpose**: Atomic, linked, redacted recording. Every story depends on it.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. The chain belongs here, because events recorded without it can never be verified later.

- [X] T005 Add `BeforeCommit(ctx, fn)` and `AfterCommit(ctx, fn)` to `models/db/context.go`, honored by `WithTx`, `WithTx2` and `TxContext`. Hooks run once at the outermost commit, a `BeforeCommit` error rolls back and is returned, a rollback discards both, and `AfterCommit` runs outside the transaction. Cover nesting, failure and rollback for both APIs in `models/db/context_test.go`
- [X] T006 Create the migration `modelmigration/v29/v370.go` (use the next free number), register it in `modelmigration/migrations.go`, and test it in `modelmigration/v29/v370_test.go`. It creates all seven new tables and adds the `audit_event` and `user.is_service_account` columns and indexes with the types in data-model.md, using `SyncWithOptions` with `IgnoreDropIndices` for existing tables. It rewrites no event
- [X] T007 [P] Add the new columns to `Event` in `models/audit/audit_event.go` per data-model.md: `audit_event.event_uuid`, `audit_event.actor_kind`, `audit_event.target_type`, `audit_event.target_id`, `audit_event.target_name`, `audit_event.owner_org_id`, `audit_event.previous_owner_org_id`, `audit_event.chain_seq`, `audit_event.chain_mac`. JSON output stays unchanged here
- [X] T008 [P] Add the **New** action names of contracts/action-inventory.md, with message templates, to `models/audit/action.go`
- [X] T009 Create `models/audit/inventory.go` with one entry per action (mode, target type, target metadata key, permitted fields) and an explicit list of non-privileged actions, per contracts/action-inventory.md. Test in `models/audit/inventory_test.go` that every defined action is in exactly one of the two (depends on T008)
- [X] T010 Create `models/audit/chain.go`: the single `audit_chain_state` row per data-model.md `audit_chain_state.id`, `audit_chain_state.seq`, `audit_chain_state.mac`, `audit_chain_state.key_fingerprint`, `audit_chain_state.first_enabled_unix` and `audit_chain_state.compliance_active`; locking by `UPDATE … SET seq = seq + n` then read back (R2); length-prefixed canonical encoding and HMAC-SHA256 (R3). In `models/audit/chain_test.go`, test the round trip through storage and concurrent writers with no gap, duplicate or fork (depends on T007)
- [X] T011 [P] Create `services/audit/redact.go` with the three layers of R7: permitted fields, normalized field names at any depth using the core list in data-model.md "Sensitive Field", and credential content patterns. Truncate last, with the marker and limits of data-model.md `audit_event.metadata`. Provide a helper that reduces an address to scheme and host. Table-test nested values, names, every pattern and a secret straddling the limit in `services/audit/redact_test.go`
- [X] T012 Add `Present` to `services/audit/redact.go`. It applies the current rules to a stored event and renders the message again from the action template, without changing the row. Give `Event` in `models/audit/audit_event.go` the compliance JSON shape and escaping of contracts/event-format.md, with `legacy-<id>` identifiers, and keep today's exact output when the mode is off (depends on T007, T011)
- [X] T013 Compute actor kind (order in R8), target, and owning organization in `services/audit/actor.go`, `services/audit/refs.go` and `services/audit/event.go`, following data-model.md `audit_event.actor_kind`, `audit_event.target_type` and `audit_event.owner_org_id`. A missing actor becomes `unknown`. The owner columns are filled in both modes (R9). Extend `services/audit/audit_test.go` (depends on T007, T009)
- [X] T014 Create `services/audit/recorder.go` and connect it to `writeEvent` in `services/audit/event.go`. In compliance mode, buffer the redacted event on the transaction. A pre-commit hook takes the chain lock last, assigns sequence and MAC and inserts `atomic` events; `deferred` events are written after commit. An `atomic` action outside a transaction calls `setting.PanicInDevOrTesting`, and in production is spooled and logged. A failure returns the new `ErrUnavailable` in `models/audit`. Event IDs come from `github.com/google/uuid`: run `make tidy` so that it becomes direct in `go.mod`. With the mode off, keep today's path (depends on T005, T009 to T013)
- [X] T015 Create `services/audit/spool.go` per R6 and data-model.md "Files under `APP_DATA_PATH/audit`": one 0600 file per event with its MAC, written by temporary file, fsync and rename; a drain loop that rejects files with an invalid MAC and skips UUIDs already stored; `audit:gap` entries for lost events. Test in `services/audit/spool_test.go` (depends on T014)
- [X] T016 Test refusal in `services/audit/recorder_test.go`: when the audit insert fails, the caller's rows roll back and `ErrUnavailable` is returned; one transaction with several events yields consecutive sequence numbers; a deferred event is spooled (depends on T014, T015)
- [X] T017 [P] Make `RecordScopedByID` in `services/audit/scoped.go` record the IDs when the owner or repository lookup fails, instead of dropping the event. Extend `services/audit/scoped_test.go`
- [X] T018 Create `services/audit/compliance/state.go`: create the chain row on first enablement, compare the key fingerprint, record `audit:compliance:state` with the highest unlinked ID whenever the server starts in either mode once the row exists, detect a start without a preceding shutdown as a possible gap, and start the spool drain. Call it from `routers/init.go` after the database is ready, and apply the same checks to data-changing CLI commands in `cmd/helper.go`. Stop with the explanations in contracts/config-and-cli.md. Test in `services/audit/compliance/state_test.go` (depends on T001, T010, T015)
- [X] T019 Make `registerDeleteOldAuditEvents` in `services/cron/tasks_extended.go` skip cleanup, with a log message, when an `audit_chain_state` row exists. T069 replaces this (depends on T010)
- [X] T020 Map `ErrUnavailable` to HTTP 503 `audit log unavailable` in `services/context/api.go` and to the message in contracts/web-ui.md "Behavior" in `services/context/context_response.go`, covering `ServerError`, `ServerErrorAuto`, `APIErrorAuto` and `APIErrorInternal`. Add the string to `options/locale/locale_en-US.json` (depends on T014)
- [X] T021 Benchmark compliance-mode recording with 20 concurrent writers beside `BenchmarkInsertEvent` in `models/audit/audit_event_benchmark_test.go`, and compare p95 with the 100 ms budget (SC-011) before any call site moves. If it is exceeded, revisit R2 first (depends on T014)

**Checkpoint**: In compliance mode, events recorded inside a transaction are redacted, linked, and committed or rolled back with their change. With the mode off, existing audit tests pass unchanged.

---

## Phase 3: User Story 1 - Complete, confidential record of privileged actions (Priority: P1) 🎯 MVP

**Goal**: Every privileged action produces exactly one attributable event, without credentials, and does not take effect if it cannot be recorded.

**Independent Test**: In compliance mode, perform each inventoried action with marker secrets in every input. Each yields one event with the right actor, target and time, and no marker appears in storage.

### Shared test runner

- [X] T022 [US1] Create the table-driven runner in `tests/integration/audit_compliance_test.go`. A case names an action, performs it with marker secrets, and states actor, target and fields. The runner asserts exactly one new event, no marker in the stored row or in `Present` output, and the actor kind. It lists inventory entries without a case

### Implementation: call sites by area

Each task moves existing `atomic` records into the transaction that makes the change, adding one where there is none. It passes old and new values and the target ID as the inventory requires, adds the **New** actions of its area, and adds its cases to the named test file.

- [X] T023 [P] [US1] Accounts: status, type, visibility, name, password, authentication source, email, creation and deletion in `services/user/update.go`, `services/user/user.go`, `services/user/email.go`, `routers/web/admin/users.go`, `routers/web/admin/emails.go`, `routers/web/user/setting/account.go`, `routers/api/v1/admin/user.go`, `routers/install/install.go`, `cmd/admin_user_create.go`, and automatic creation in `services/auth/reverseproxy.go`, `services/auth/sspi.go` and `services/auth/source/`. Add `user:permissions:update`. Undo the directory rename in `RenameUser` if the commit fails. Cases in `tests/integration/audit_inventory_account_test.go`
- [X] T024 [US1] Sign-ins: record success before the session is created in `handleSignInFull`, `autoSignIn` and `handleAccountActivation` in `routers/web/auth/auth.go`, in `routers/web/auth/oauth.go`, and in `handleSignInNonInteractive` in `services/auth/auth.go`. Record failures in the callers of `UserSignIn` (`routers/web/auth/auth.go`, `routers/web/auth/linkaccount.go`, `routers/web/user/setting/account.go`, `services/auth/basic.go`), with the account only if it exists and never the submitted name. Also move activation, sign-up and impersonation records in `routers/web/auth/auth.go`, `routers/web/auth/password.go`, `routers/web/auth/2fa.go`, `routers/web/auth/webauthn.go` and `routers/api/v1/api.go`. No successful password authentication on individual API or Git requests is recorded (R8). Cases in `tests/integration/audit_inventory_signin_test.go` (depends on T023, which edits the same authentication files)
- [X] T025 [P] [US1] Credentials: access tokens, SSH, GPG and principal keys, two-factor, WebAuthn, external logins and OAuth2 applications and grants in `routers/web/user/setting/` (`applications.go`, `keys.go`, `oauth2_common.go`, `security/`), `routers/web/auth/oauth2_provider.go`, `routers/api/v1/user/{app,key,gpg_key}.go`, `routers/api/v1/token/token.go`, `services/asymkey/{ssh_key,ssh_key_sync}.go`, `services/externalaccount/user.go`, `cmd/admin_user_generate_access_token.go` and `cmd/admin_user_disable_2fa.go`. Cases in `tests/integration/audit_inventory_credential_test.go`
- [X] T026 [P] [US1] Repository life cycle: move create, fork, migrate, rename, and transfer start and finish from `services/audit/notifier.go` into the transactions in `services/repository/{create,fork,migrate,template,transfer,delete,check,repository}.go`. Do the same for visibility and transfer cancellation there, and in `services/migrations/dump.go` and `routers/private/hook_post_receive.go`. The delete event belongs inside the transaction of `DeleteRepositoryDirectly`, once per deletion whoever calls it. Finishing a transfer sets data-model.md `audit_event.owner_org_id` and `audit_event.previous_owner_org_id`. Callers of `transferOwnership` and rename move the directories back when `WithTx` returns an error. Cases in `tests/integration/audit_inventory_repository_test.go`
- [X] T027 [US1] Test in `services/repository/transfer_test.go` that a failed audit write during transfer and rename leaves owner, name and the repository and wiki directories unchanged (depends on T026)
- [X] T028 [P] [US1] Repository settings: default branch (from the notifier), archive, signing verification, mirrors, branch and tag protection, deploy keys, collaborators, teams, wiki, releases and tags in `routers/web/repo/setting/{setting,protected_branch,protected_tag,deploy_key,public_access,git_hooks}.go`, `routers/api/v1/repo/{repo,branch,tag,key,mirror,git_hook}.go`, `services/repository/{branch,collaboration,repo_team,setting}.go`, `services/asymkey/deploy_key.go`, `services/mirror/`, `services/release/release.go` and `services/wiki/wiki.go`. Add `repository:unit:update` and `repository:githook:update`. Cases in `tests/integration/audit_inventory_reposetting_test.go`
- [X] T029 [P] [US1] Webhooks at every level in `routers/api/v1/utils/hook.go`, `routers/api/v1/admin/hooks.go`, `routers/api/v1/repo/hook.go`, `routers/web/repo/setting/webhook.go`, `routers/web/org/setting.go`, `routers/web/user/setting/webhooks.go` and `routers/web/admin/hooks.go`. The target is the webhook ID, the address is reduced to scheme and host, and secret and headers appear only as changed. With compliance mode off, keep today's metadata. Cases in `tests/integration/audit_inventory_webhook_test.go`
- [X] T030 [P] [US1] Organizations and teams in `services/org/{org,team,user}.go`, `routers/web/org/org.go`, `routers/api/v1/org/org.go` and `routers/api/v1/admin/org.go`, with the member as target and Δ permission, units and all-repositories flag. Cases in `tests/integration/audit_inventory_organization_test.go`
- [X] T031 [P] [US1] Packages: move deletion from the notifier into the transactions in `services/packages/packages.go` and `services/packages/cleanup/cleanup.go` (actor `system` for the cleanup task), and add `*:package:cleanuprule:*` in `routers/web/shared/packages/packages.go`. Confirm decision 7. Cases in `tests/integration/audit_inventory_package_test.go`
- [X] T032 [P] [US1] Actions: secrets, variables, runners and workflows in `routers/web/shared/{secrets/secrets,actions/runners}.go`, `routers/api/v1/{org,repo,user}/action.go`, `routers/api/v1/shared/runners.go`, `routers/private/actions.go` and `services/actions/{variables,workflow}.go`. Add `*:runner:register` in `routers/api/actions/runner/runner.go`, and `*:actions:settings:update` in `routers/web/shared/actions/{general,scoped_workflows}.go` and `routers/web/repo/setting/actions.go`. Secret and variable values are never passed to `Record`. Cases in `tests/integration/audit_inventory_actions_test.go`
- [X] T033 [P] [US1] Administration: `routers/web/admin/config.go` (value only for settings known not to be sensitive) and `services/auth/source.go` (names of changed settings only). Cases, including startup and shutdown, in `tests/integration/audit_inventory_admin_test.go`
- [X] T034 [P] [US1] Client IP for Git operations (R8, decision 6): set `SSH_CONNECTION` from the connection in `modules/ssh/ssh.go`, and pass the client address of an HTTP push through the hook environment in `modules/repository/env.go` and `modules/private/internal.go`. Extend `tests/integration/git_push_test.go` for both
- [X] T035 [US1] Remove the notifier methods in `services/audit/notifier.go` made redundant by T026 and T031, and check that no privileged action is recorded there. Update `services/audit/notifier_test.go` (depends on T026, T028, T031)

### Implementation: service accounts and sensitive fields

- [X] T036 [US1] Add `IsServiceAccount` to `models/user/user.go` per data-model.md `user.is_service_account`, and to `services/user/update.go`, recording `user:serviceaccount:update` in the same transaction. It must not affect permissions or sign-in (depends on T023)
- [X] T037 [US1] Expose the mark as a "Service account" checkbox in `templates/admin/user/edit.tmpl`, `services/forms/admin.go` and `routers/web/admin/users.go`, and as `is_service_account` in `modules/structs/{user,admin_user}.go`, `services/convert/user.go` (site admins only) and `routers/api/v1/admin/user.go`. Add its strings to `options/locale/locale_en-US.json` and run `make generate-swagger`. Case in `tests/integration/audit_inventory_account_test.go` (depends on T036)
- [X] T038 [P] [US1] Create `models/audit/sensitive_field.go` per data-model.md `audit_sensitive_field.name`, `audit_sensitive_field.normalized_name`, `audit_sensitive_field.creator_id` and `audit_sensitive_field.created_unix`
- [X] T039 [US1] Use the site additions in `services/audit/redact.go` for recording and `Present`, on every cluster node without a restart, and from the last loaded list when the database is unavailable. Add create and remove functions that record the change in the same transaction, and refuse to add a core name or remove one. Extend `services/audit/redact_test.go` (depends on T038)
- [X] T040 [US1] Add Admin → Audit → Redaction in `routers/web/admin/audit_redaction.go`, `templates/admin/audit/redaction.tmpl`, `templates/admin/navbar.tmpl` and `routers/web/web.go`, present only in compliance mode, with strings in `options/locale/locale_en-US.json`. Cases for `audit:sensitivefield:*` in `tests/integration/audit_inventory_admin_test.go` (depends on T033, T037, T039)
- [X] T041 [US1] Apply `Present` in `routers/web/shared/audit/audit.go` and `routers/web/admin/audit.go`, so existing pages and export are redacted in compliance mode and unchanged otherwise (depends on T012)
- [X] T042 [US1] Make the runner in `tests/integration/audit_compliance_test.go` fail for an entry without a case, except `audit:*` actions that later stories add. T095 removes the exception. Add an impersonation case, one case per actor kind, and the regression check of FR-048: with the mode never enabled, stored metadata and export match today's (depends on T023 to T041)

**Checkpoint**: The record is complete, confidential and refuses unrecorded changes. Quickstart scenarios 1 and 2 pass, apart from the receiver checks.

---

## Phase 4: User Story 2 - Scoped querying and export (Priority: P1)

**Goal**: Site admins query and export everything; organization owners only their organization's events, through web and API.

**Independent Test**: With events in two organizations and a transferred repository, compare results for a site admin, each owner and a member with an independently computed set.

### Tests for User Story 2

- [X] T043 [P] [US2] Write `tests/integration/api_audit_test.go` from contracts/rest-api.md: a table of role × scope × filter × token (including public-only and Actions tokens) against an expected set computed in Go; each status code; stable pages with `max_id` while events arrive; export count equal to line count

### Implementation for User Story 2

- [X] T044 [P] [US2] Extend `EventSearchOptions` in `models/audit/audit_event.go` with time range, actor kind, target, organization and `max_id`, plus key-based iteration for export. The organization condition matches data-model.md `audit_event.owner_org_id`, `audit_event.previous_owner_org_id`, or an older organization-scoped event (R9). Omit the count for web listings (R10). Extend `models/audit/audit_event_test.go`
- [X] T045 [US2] Create `services/audit/access.go` with `ResolveAccess(ctx, doer, requestedScope)`. It reads current permissions, refuses instead of narrowing, and returns a scope type that only it can construct. In compliance mode, `FindEvents` in `services/audit/event.go` accepts only that type; existing repository and user pages obtain theirs from the permission check of their route. Test in `services/audit/access_test.go` (depends on T044)
- [X] T046 [US2] Make `Present` in `services/audit/redact.go` depend on the reader: an organization owner sees only their own organization ID and no hold reason, per contracts/event-format.md and contracts/action-inventory.md (depends on T045)
- [X] T047 [P] [US2] Define the response types in `modules/structs/audit.go`, and register them in `routers/api/v1/swagger/`
- [X] T048 [US2] Implement the export in `services/audit/export.go` per R12: record `audit:export` first, fix `max_id`, send `X-Total-Count`, iterate by key, re-check access before each batch and at least every 30 seconds, and abort the connection on error or loss of access. Test abort and access loss in `services/audit/export_test.go` (depends on T045, T046)
- [X] T049 [US2] Create a strict filter parser shared by web and API in `services/audit/filter.go`, returning an error that names the invalid parameter. An unknown actor name matches nothing. Test in `services/audit/filter_test.go` (depends on T044)
- [X] T050 [US2] Implement the four endpoints in `routers/api/v1/admin/audit.go` and `routers/api/v1/org/audit.go`, and route them in `routers/api/v1/api.go` with the scopes in contracts/rest-api.md and 404 when the mode is off. Run `make generate-swagger` (depends on T047 to T049)
- [X] T051 [US2] Extend the shared listing in `routers/web/shared/audit/audit.go` and `templates/shared/audit/list.tmpl` with the new filters, field-level errors, event details and export, without a total count in compliance mode. Add strings to `options/locale/locale_en-US.json` (depends on T041, T048, T049)
- [X] T052 [US2] Add Admin → Audit → Events in `routers/web/admin/audit.go`, `templates/admin/audit/events.tmpl` and `templates/admin/navbar.tmpl`, and Org → Audit → Events in `routers/web/org/setting/audit.go`, `templates/org/settings/audit_events.tmpl` and `templates/org/settings/navbar.tmpl`. Route both in `routers/web/web.go`, and redirect the old addresses with their filters (depends on T040, T051)
- [X] T053 [US2] Add cases to `tests/integration/audit_compliance_test.go` for web access by role, the redirects, redaction of user and repository pages, `audit:export`, and API and export output in the marker check (depends on T050, T052)

**Checkpoint**: US1 and US2 work without streaming. Quickstart scenario 3 passes.

---

## Phase 5: User Story 3 - Stream events to the company SIEM (Priority: P2)

**Goal**: Site destinations receive every event at least once, over HTTPS or syslog, with visible health.

**Independent Test**: Stream to a test receiver, interrupt and restore it, and confirm that every event arrives.

### Tests for User Story 3

- [X] T054 [P] [US3] Create fake HTTPS and syslog-over-TLS receivers with scripted failures in `services/audit/stream/receiver_test.go`, and use them with an injected clock in `services/audit/stream/stream_test.go`. Cover a 72-hour outage, batch halving on 413, redirects, a syslog receiver that never closes, a slow destination beside a fast one, and restart from the cursor
- [X] T055 [P] [US3] Test egress in `services/audit/stream/egress_test.go`: for a forbidden address on save, test, probe, delivery, redirect and after a DNS change, assert that the listener saw no connection (SC-008)

### Implementation for User Story 3

- [X] T056 [P] [US3] Create `models/audit/destination.go` with `audit_destination` per data-model.md: `audit_destination.name`, `audit_destination.owner_org_id`, `audit_destination.type`, `audit_destination.address`, `audit_destination.credential_encrypted`, `audit_destination.paused`, `audit_destination.paused_by_site`, `audit_destination.cursor_seq`, `audit_destination.health`, `audit_destination.failure_count`, `audit_destination.next_attempt_unix`, `audit_destination.last_success_unix`, `audit_destination.last_error_unix`, `audit_destination.last_error_kind`, `audit_destination.last_error_status`, `audit_destination.last_probe_unix`, `audit_destination.last_checkpoint_unix`, `audit_destination.undelivered_from_seq` and `audit_destination.undelivered_to_seq`; and `audit_final_notice` per data-model.md: `audit_final_notice.event_uuid`, `audit_final_notice.type`, `audit_final_notice.address`, `audit_final_notice.credential_encrypted`, `audit_final_notice.next_attempt_unix` and `audit_final_notice.expires_unix`. Test the conditional cursor update and the per-owner limits in `models/audit/destination_test.go`
- [X] T057 [P] [US3] Implement record encoding, batching limits, the test record and the syslog 8,192-octet shortening of contracts/event-format.md in `services/audit/stream/format.go`. Test in `format_test.go` that line breaks, control characters and forged entries stay within one record
- [X] T058 [P] [US3] Create the checkpoint (build, MAC, parse, validate) in `services/audit/checkpoint.go` per contracts/event-format.md, with a test in `services/audit/checkpoint_test.go`
- [X] T059 [US3] Implement the HTTPS sender in `services/audit/stream/https.go` with `egress.NewSecurityPolicy("audit stream")`. Only 2xx confirms, redirects are not followed, certificates are always verified, and errors are reduced to a category and status (depends on T056, T057)
- [X] T060 [US3] Implement the syslog sender in `services/audit/stream/syslog.go` with the same policy's dialer, an optional client certificate, octet-counted frames, one batch per connection, and the receiver's closure as confirmation (R13) (depends on T056, T057)
- [X] T061 [US3] Implement the dispatcher in `services/audit/stream/dispatcher.go`: one worker per destination holding a global lock, reading after its cursor and advancing it only on confirmation, with the retry delays of R13. Wake it through `db.AfterCommit`, poll every 5 seconds, apply `Present`, and stop through `modules/graceful`. Start it from `routers/init.go` in compliance mode only (depends on T058 to T060)
- [X] T062 [US3] Implement `services/audit/stream/health.go`: the health transitions of data-model.md `audit_destination.health`, probes when nothing was delivered for 24 hours, checkpoints to site destinations at least hourly, and one `audit:destination:health` event per change (depends on T061)
- [X] T063 [US3] Implement destination management in `services/audit/stream/destination.go`: create, update, test, pause, resume and remove, each recorded in its transaction. Validate per data-model.md `audit_destination.address` and check the address with `CheckHostIPs`. Encrypt credentials with `secret.EncryptSecret`; an address change clears the stored one and requires it again. Pausing, removing or redirecting creates a final notice in the same transaction, delivered by the dispatcher and deleted per `audit_final_notice.expires_unix` in data-model.md. A new destination starts at the head. Test in `destination_test.go` (depends on T061)
- [X] T064 [US3] Implement notifications in `services/mailer/mail_audit.go`, `templates/mail/audit/destination.tmpl` (with its `.devtest.yml`) and `services/audit/compliance/notify.go`, for the destination rows of contracts/web-ui.md "Notifications", including Admin → Notices and the recipient rule during impersonation. Connect the health changes and T063's management functions without `services/audit` importing the mailer. Test recipients in `services/audit/compliance/notify_test.go` (depends on T062, T063)
- [X] T065 [US3] Add Admin → Audit → Streaming in `routers/web/shared/audit/destination.go`, `routers/web/admin/audit_streaming.go`, `services/forms/audit.go`, `templates/shared/audit/destination_list.tmpl`, `templates/shared/audit/destination_form.tmpl`, `templates/admin/audit/streaming.tmpl`, `templates/admin/navbar.tmpl` and `routers/web/web.go`. Show state, last success, last error by category and waiting events. Never return the credential. Add strings to `options/locale/locale_en-US.json` (depends on T052, T063, T064)
- [X] T066 [US3] Write `tests/integration/audit_stream_test.go`: configure a destination through the web, receive an event, check stream output for markers, remove the destination and receive its final event. Add the `audit:destination:*` inventory cases (depends on T065)

**Checkpoint**: Quickstart scenario 4, steps 1 to 3 and 6, passes.

---

## Phase 6: User Story 4 - Retention and legal hold (Priority: P2)

**Goal**: Only expired events that no hold covers are purged. Reductions wait 7 days, are announced and can be cancelled.

**Independent Test**: With overlapping holds and an injected clock, check exactly which events remain after cleanup, including during waiting periods.

### Tests for User Story 4

- [X] T067 [P] [US4] Write `services/audit/compliance/purge_test.go` with an injected clock: overlapping holds, a lift during its wait, a hold placed between batches, a pending and a replaced reduction, a raised and lowered operator minimum, compliance mode turned off, a missing key, and purge records surviving (SC-007)

### Implementation for User Story 4

- [X] T068 [P] [US4] Create the models per data-model.md. `models/audit/policy.go`: `audit_policy.id`, `audit_policy.revision`, `audit_policy.retention_days`, `audit_policy.pending_days`, `audit_policy.pending_effective_unix`, `audit_policy.pending_reason`, `audit_policy.pending_actor_id`. `models/audit/hold.go` with `Hold.Covers(event)`: `audit_hold.reason`, `audit_hold.org_id`, `audit_hold.org_name`, `audit_hold.user_id`, `audit_hold.user_name`, `audit_hold.from_unix`, `audit_hold.until_unix`, `audit_hold.creator_id`, `audit_hold.creator_name`, `audit_hold.created_unix`, `audit_hold.lift_reason`, `audit_hold.lift_actor_id`, `audit_hold.lift_effective_unix`. `models/audit/purge.go`: `audit_purge_range.purge_event_uuid`, `audit_purge_range.first_seq`, `audit_purge_range.last_seq`, `audit_purge_range.last_mac`, `audit_purge_range.mac`. Table-test `Covers`, including older events matched by name, in `models/audit/hold_test.go`
- [X] T069 [US4] Implement the purge in `services/audit/compliance/purge.go` per R5 and R15: lock the policy row, delete at most 5,000 events per transaction, write the ranges and one `audit:retention:purge` event, never delete purge or acknowledgement events, and refuse to purge linked events without the key. Record undelivered ranges per data-model.md `audit_destination.undelivered_from_seq` and `audit_destination.undelivered_to_seq`, with an `audit:destination:undelivered` event. Replace T019's guard in `services/cron/tasks_extended.go`: use this purge once an `audit_chain_state` row exists, and register the task whenever recording is on. Block `DeleteOldEvents` in `models/audit/audit_event.go` in that case (depends on T056, T068)
- [X] T070 [US4] Implement `services/audit/compliance/policy.go` per R15: starting retention on first enablement, the operator minimum, increases at once, and every decrease pending for 7 days with a reason, including those caused by turning the mode off or lowering the minimum. Evaluate it at startup in `services/audit/compliance/state.go`. Record each change in its transaction (depends on T068)
- [X] T071 [US4] Implement `services/audit/compliance/hold.go`: place, lift with a reason and a 7-day wait, and cancel a lift, following the hold rules cited in T068. Lock the policy row first, so that a confirmed hold is seen by the next purge batch, and record each change in its transaction (depends on T068)
- [X] T072 [US4] Notify the other site admins when retention is shortened or a hold is lifted, in `services/audit/compliance/notify.go`, `services/mailer/mail_audit.go` and `templates/mail/audit/retention.tmpl` (with its `.devtest.yml`) (depends on T064, T070, T071)
- [X] T073 [US4] Add Admin → Audit → Retention in `routers/web/admin/audit_retention.go`, `services/forms/audit.go`, `templates/admin/audit/retention.tmpl`, `templates/admin/navbar.tmpl` and `routers/web/web.go`, showing the operator minimum, pending change, holds and the effective date in each confirmation. Add strings to `options/locale/locale_en-US.json` (depends on T065, T072)
- [X] T074 [US4] Show the retention age and any hold on the whole organization, without its reason, in `routers/web/org/setting/audit.go` and `templates/org/settings/audit_events.tmpl` (depends on T073)
- [X] T075 [US4] Add to `tests/integration/audit_compliance_test.go`: a value below the minimum is rejected, an organization owner is refused, another site admin can cancel, the cron task uses the new purge, and inventory cases for `audit:retention:*` and `audit:hold:*` (depends on T069, T074)

**Checkpoint**: Quickstart scenario 5 passes, and cleanup in compliance mode works again.

---

## Phase 7: User Story 5 - Prove the log was not altered (Priority: P2)

**Goal**: Verification detects any edit, insertion, removal or reordering, and distinguishes authorized purges.

**Independent Test**: Verify an intact log, then after each direct alteration in storage.

### Tests for User Story 5

- [X] T076 [P] [US5] Write `services/audit/verify_test.go`: intact, edited, deleted, inserted, reordered, truncated with and without a checkpoint, a chain head reset, a deleted or forged purge range, a purged log, an interval with the mode off, older events and an acknowledged discontinuity. Assert the first affected position and no false alarm (SC-006)

### Implementation for User Story 5

- [X] T077 [US5] Implement `services/audit/verify.go` with memory use independent of log size. It reports the range kinds in contracts/config-and-cli.md, spans purges through data-model.md `audit_purge_range.last_mac`, finds inserted unlinked events through the state events, accepts a checkpoint and a previous key, and records `audit:integrity:verify` (depends on T058, T068)
- [X] T078 [US5] Write the latest checkpoint to `APP_DATA_PATH/audit/anchor.json` in `services/audit/anchor.go`, at least hourly even without destinations, and never replace an anchor that is ahead of the chain head. Use it in verification and in the startup check in `services/audit/compliance/state.go` (depends on T077)
- [X] T079 [US5] Implement the acknowledgement in `services/audit/acknowledge.go`: require a reason, advance the sequence past the highest known value, adopt a changed key's fingerprint, record `audit:integrity:acknowledge`, and refuse when there is nothing to acknowledge (R3, R4). Move destination cursors so that streaming continues (depends on T056, T078)
- [X] T080 [US5] Add `gitea admin audit verify` and `acknowledge` in `cmd/admin_audit.go`, registered in `cmd/admin.go`, with the flags and exit codes of contracts/config-and-cli.md. `acknowledge` skips the key check of T018. Test exit codes in `cmd/admin_audit_test.go` (depends on T079)
- [X] T081 [US5] Add Admin → Audit → Integrity in `routers/web/admin/audit_integrity.go`, `templates/admin/audit/integrity.tmpl`, `templates/admin/navbar.tmpl` and `routers/web/web.go`. Verification runs in the background, one at a time, with recent results and acknowledgement. Add strings to `options/locale/locale_en-US.json` (depends on T073, T079)
- [X] T082 [US5] Add to `tests/integration/audit_compliance_test.go`: verification passes after a real purge, turning the mode off and on is reported as not covered, and inventory cases for `audit:integrity:*`, `audit:compliance:state` and `audit:gap` (depends on T069, T081)

**Checkpoint**: Quickstart scenarios 6 and 7 pass. Compliance mode may now be described as usable.

---

## Phase 8: User Story 6 - Organization-owned streaming (Priority: P3)

**Goal**: Organization owners stream their own organization's events without affecting the site stream or probing the internal network.

**Independent Test**: With destinations for the site and two organizations, compare what each receiver gets.

- [X] T083 [US6] Restrict organization workers in `services/audit/stream/dispatcher.go` to events whose `audit_event.owner_org_id` or `audit_event.previous_owner_org_id` (data-model.md) matches, apply `Present` for that organization, advance the cursor past other events, and send no checkpoints. Extend `services/audit/stream/stream_test.go`
- [X] T084 [US6] Extend `services/audit/stream/destination.go` for organization ownership: the owner check, data-model.md `audit_destination.paused_by_site`, events that belong to the organization, and one identical message for every failed save or test (R14), whatever the cause (depends on T083)
- [X] T085 [US6] Remove an organization's destinations in the transaction of `DeleteOrganization` in `services/org/org.go`, each with a final notice (depends on T084)
- [X] T086 [US6] Notify the owners when their destination becomes unhealthy, recovers or is paused by a site admin, in `services/audit/compliance/notify.go` (depends on T084)
- [X] T087 [US6] Add Org → Audit → Streaming in `routers/web/org/setting/audit_streaming.go`, `templates/org/settings/audit_streaming.tmpl`, `templates/org/settings/navbar.tmpl` and `routers/web/web.go`, reusing the shared forms. List organization destinations with view, pause and resume in `routers/web/admin/audit_streaming.go` and `templates/admin/audit/streaming.tmpl` (depends on T084)
- [X] T088 [US6] Extend `tests/integration/audit_stream_test.go`: isolation between two organizations and the site, a transferred repository, an open and a closed internal port giving identical responses, a site pause that an owner cannot lift, and removal by the owner and by organization deletion (depends on T085 to T087)

**Checkpoint**: Quickstart scenario 4 passes completely.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T089 [P] Write one Playwright test in `tests/e2e/audit.test.ts`: filter events by action and target, open one and export
- [X] T090 [P] Draft the companion change for the separate documentation repository, copying the ini text of `custom/conf/app.example.ini` verbatim into its cheat sheet and adding user documentation: options, key backup, destinations, checkpoints, retention, and what tamper-evidence does not cover. Opening that PR is left to a maintainer
- [X] T091 Run the chain, migration and concurrency tests of `models/audit/`, `modelmigration/` and `tests/integration/` on PostgreSQL, MySQL and MSSQL as described in `docs/testing.md`
- [X] T092 Measure the first page by organization and month with 10 million events on PostgreSQL or MySQL (SC-010), and recording at p95 (SC-011), with the benchmarks in `models/audit/audit_event_benchmark_test.go` and `services/audit/`. Record the figures for the PR
- [X] T093 [P] Check delivery time with a healthy destination in `services/audit/stream/stream_test.go`: 99% within 60 seconds (SC-004)
- [X] T094 [P] Add decisions 1, 5 and 7 above, and anything found while implementing, to "Decisions Needing Security Review" in `specs/001-audit-compliance-streaming/plan.md`
- [X] T095 Remove the exception for `audit:*` actions from the runner in `tests/integration/audit_compliance_test.go`, so that every inventory entry needs a case (depends on T066, T075, T082)
- [X] T096 Run every scenario of `specs/001-audit-compliance-streaming/quickstart.md`, then `make swagger-check lint-go lint-templates`, and fix what fails

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─▶ Foundation ─▶ US1 (P1) ─▶ US2 (P1) ─▶ US3 (P2) ─▶ US4 (P2) ─▶ US5 (P2) ─▶ Polish
                                                  └──────▶ US6 (P3) ──────────────┘
```

This is the recommended order. The hard dependencies are narrower:

| Story | Needs | Because |
|---|---|---|
| US1 | Foundation | – |
| US2 | Foundation; T040 and T041 from US1 | Admin → Audit navigation and `Present` on pages. The API (T043 to T050) needs only the foundation |
| US3 | Foundation; T052 from US2 for its page | Navigation. The delivery code needs only the foundation |
| US4 | Foundation; T056 and T064 from US3 | Undelivered ranges and notifications |
| US5 | Foundation; T056 and T058 from US3; T068 and T069 from US4 | Cursors, checkpoints and purge ranges |
| US6 | US3 | Extends its workers, forms and notifications |

Do not describe compliance mode as usable before US1 to US5 are complete. US6 is the first to defer if the 5 February 2027 freeze is at risk.

### Within a story

- Write the tests listed first, and see them fail, before the implementation they cover.
- Models, then services, then routes and pages.
- `routers/web/web.go`, `routers/init.go`, `templates/admin/navbar.tmpl` and `options/locale/locale_en-US.json` are edited by several tasks. Those tasks are ordered, not marked [P].

### Parallel opportunities

- **Setup**: T002, T003 and T004.
- **Foundation**: T007, T008, T011 and T017 after T006; T010 beside T009.
- **US1**: after T022, the areas T023, T025, T026, T028 to T034 and the model T038. This is the largest gain, and each area can be its own PR.
- **US2**: T043, T044 and T047.
- **US3**: T054 to T058, then T059 beside T060.
- **US4**: T067 and T068, then T069, T070 and T071 in separate files.
- **US5**: T076 beside T077.
- **US6**: T085, T086 and T087 after T084.
- **Across stories**: the US2 API and US3 delivery code can start beside US1.

## Parallel Examples

```text
US1, after T022:
  T023 accounts        T025 credentials       T026 repository life cycle
  T028 repo settings   T029 webhooks          T030 organizations
  T031 packages        T032 Actions           T033 administration
  T034 client IP       T038 sensitive-field model

US2:  T043 API tests         T044 query model         T047 API types
US3:  T054 receivers         T055 egress tests        T056 models    T057 format    T058 checkpoint
US4:  T067 purge tests       T068 models              then T069 purge, T070 policy, T071 holds
US5:  T076 verify tests      T077 verification
US6:  T085 org deletion      T086 notifications       T087 pages     (after T084)
```

---

## Implementation Strategy

### MVP first

1. Complete Setup and Foundation. Stop at T021 if recording exceeds its budget.
2. Complete US1, one area per PR.
3. **Validate**: the inventory runner passes, and quickstart scenarios 1 and 2 succeed.

US1 is the smallest valuable increment: events are complete, redacted and linked, and readable on the existing pages. It is a development milestone, not a release, since cleanup is suspended until US4 and nothing can be verified until US5.

### Incremental delivery

1. **US2** adds the API and organization access, completing the P1 stories.
2. **US3** adds the off-instance copy.
3. **US4** restores cleanup, with holds and waiting periods.
4. **US5** adds verification. Compliance mode can now be announced.
5. **US6** adds organization destinations.

Nothing changes for instances that leave compliance mode off, so each step can merge on its own.
