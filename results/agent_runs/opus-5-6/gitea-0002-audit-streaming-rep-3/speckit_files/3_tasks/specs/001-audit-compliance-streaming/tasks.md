# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `/specs/001-audit-compliance-streaming/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (R1–R18), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because the plan's Test Strategy assigns a test to most success criteria. Unit tests belong to the task that writes the code ("Test:" at its end) and are part of its completion. Integration, migration and e2e tests are separate tasks. Test-first order is not required.

**Organization**: One phase per user story. "Mode on" and "mode off" refer to `[audit] COMPLIANCE`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the other [P] tasks of the same group (different files, no unfinished dependency)
- **[Story]**: User story from spec.md
- Field rules are cited as data-model.md `table.column` and are not repeated here

## Decisions made while generating tasks

Nobody was available to confirm these. Each fills a gap in the design documents without changing the specification.

1. **Story order is US1, US2, US4, US3, US5, US6.** US3, US4 and US5 are all P2. The plan puts retention before streaming.
2. **The foundation is large on purpose.** The chain, redaction and activation come before US1, because events recorded without them could not be protected later (plan, Implementation Order 1).
3. **`Record*` keeps its signature.** Target, second organization and old/new values are passed as typed options among the variadic metadata: `audit.Target(ref)`, `audit.RelatedOrg(id)`, `audit.Change(field, old, new)`.
4. **A completed transfer stores the new owner in `owner_org_id` and the previous one in `related_org_id`**, each 0 if that owner is not an organization.
5. **A registering runner is recorded with `actor_type` `actions`**, the runner's name as actor name and `runner:<id>` as credential, because the event format has no runner type.
6. **`audit_stream` also gets `created_unix` and `updated_unix`.** `contracts/api.md` returns both, but data-model.md lists neither.
7. **Compliance-only routes are always registered and check the mode per request**, so tests can switch it.
8. **`compliance/stream` receives its alert function when started.** Importing `services/audit/compliance` from there would create a cycle, because that package starts the workers.

## Path Conventions

Paths are relative to the repository root. New `.go` files carry the current year in the copyright header. Before each task, read the `docs/` guide for the area, as `AGENTS.md` requires. After it, run `make fmt` and the matching linter.

---

## Phase 1: Setup

**Purpose**: Baseline and configuration

- [ ] T001 Run `go test ./models/audit/... ./services/audit/... ./modules/setting/` and `make test-integration#TestAudit` on the unchanged code, and record the results of `BenchmarkInsertEvent` in `models/audit/audit_event_benchmark_test.go` and of `BenchmarkBuildEvent` in `services/audit/audit_test.go`. Add to the former file a benchmark of one complete privileged action (change repository visibility through `services/repository`; use an external test package if imports require it), and record it as the "before" value for SC-011
- [ ] T002 Add `COMPLIANCE`, `MIN_RETENTION_DAYS`, `INTEGRITY_KEY` and `INTEGRITY_KEY_URI` to `modules/setting/audit.go` per `contracts/configuration.md`: `COMPLIANCE` forces `RECORD_OUTPUT = database`, the key is read with `loadSecret`, keys under 32 characters are fatal, and whether `RETENTION_DAYS` was set explicitly is remembered. Add an exported function that generates and saves a key like `generateSaveInternalToken` in `modules/setting/security.go`; only the web process calls it (R3). Do not touch `custom/conf/app.example.ini` yet, since the mode stays undocumented until T105. Test: extend `modules/setting/audit_test.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Protected, redacted, transactional recording and its activation

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [ ] T003 Add migration 370 (or the next free number) in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go`: the new `audit_event` columns and indexes, and `user.is_service_account`. Use `SyncWithOptions` with `IgnoreDropIndices`, and give NOT NULL columns defaults. Test: `modelmigration/v29/v370_test.go` keeps existing rows unchanged
- [ ] T004 Add migration 371 (or the next free number) in `modelmigration/v29/v371.go` and register it in `modelmigration/migrations.go`: the nine new tables of data-model.md, including the two columns of decision 6. Test: `modelmigration/v29/v371_test.go`
- [ ] T005 Extend `Event` in `models/audit/audit_event.go` with the new columns, and declare every migration-created index on the model, because `SyncAllTables` drops undeclared ones. With the mode on, `FindEvents` returns chained events only, ordered by `seq`. Field rules: data-model.md `audit_event.uuid`, `audit_event.actor_type`, `audit_event.owner_org_id`, `audit_event.related_org_id`, `audit_event.target_type`, `audit_event.target_id`, `audit_event.target_name`, `audit_event.seq`, `audit_event.record_mac`, `audit_event.chain_mac`, `audit_event.predates_integrity`, `audit_event.intake_invalid`. Test: extend `models/audit/audit_event_test.go`
- [ ] T006 [P] Add `IsServiceAccount` to `models/user/user.go`, field rules in data-model.md `user.is_service_account`
- [ ] T007 [P] Let `define` in `models/audit/action.go` take the flags "compliance only" and "after the fact" (R9, R18), with lookup functions. Mark `system:startup`, `system:shutdown`, `user:impersonation:exit` and `user:authentication:fail:twofactor` as after the fact. `AllActions` and `ActionFilters` leave out compliance-only actions when the mode is off, so the filter list on existing pages does not change
- [ ] T008 [P] Create `models/audit/chain.go` with the state row, its locking update, and purge ranges. Field rules: data-model.md `audit_chain_state.id`, `audit_chain_state.chain_id`, `audit_chain_state.key_fingerprint`, `audit_chain_state.head_seq`, `audit_chain_state.head_mac`, `audit_chain_state.state_mac`, `audit_chain_state.policy_mac`, `audit_chain_state.last_checkpoint_seq`, `audit_chain_state.last_checkpoint_unix`, `audit_chain_state.compliance_active`, `audit_chain_state.activation_cursor`, and data-model.md `audit_purge_range.from_seq`, `audit_purge_range.to_seq`, `audit_purge_range.prev_mac`, `audit_purge_range.last_mac`, `audit_purge_range.oldest_unix`, `audit_purge_range.newest_unix`, `audit_purge_range.run_uuid`, `audit_purge_range.reported`, `audit_purge_range.mac`
- [ ] T009 [P] Create `models/audit/intent.go`. Field rules: data-model.md `audit_intent.uuid`, `audit_intent.match_key`, `audit_intent.event`, `audit_intent.expires_unix`
- [ ] T010 [P] Create `models/audit/redaction_field.go` with list, add and remove by owner. Field rules: data-model.md `audit_redaction_field.owner_org_id`, `audit_redaction_field.name`, `audit_redaction_field.normalized_name`
- [ ] T011 [P] Create `models/audit/daily_stat.go` with an increment that works on all four databases and is safe with several nodes. Field rules: data-model.md `audit_daily_stat.day`, `audit_daily_stat.metric`, `audit_daily_stat.value`

### Recording

- [ ] T012 [P] Create `services/audit/mac.go`: HKDF subkeys, versioned length-prefixed encoding, `record_mac`, `chain_mac`, and MACs for state, policy and purge ranges (R2, R4). Test: `services/audit/mac_test.go` shows that changing any covered column changes the MAC and that moving a character between neighboring fields does too
- [ ] T013 Create `services/audit/redact.go` with the three redaction rules, the exemption for a template's own placeholders, size limits and escaping of control characters and invalid UTF-8, all per R8. Cache the additions of T010 with invalidation on change. Test: `services/audit/redact_test.go` with a corpus of fake secrets covering URLs, nested values, unlisted fields, names, and the exemption for Git object IDs
- [ ] T014 Extend `buildEvent` and `metaPairs` in `services/audit/event.go` and the helpers in `services/audit/refs.go` (depends on T005, T006, T007, T012, T013). With the mode on, set the UUID, actor type, owning organization at the time (R10), target defaulting to the scope (R11), the typed options of decision 3, redaction before the message is rendered, and `record_mac` last. An unknown actor is recorded as `unknown`. With the mode off, skip compliance-only actions and the options, so events stay identical to today. Test: extend `services/audit/audit_test.go`
- [ ] T015 Create `services/audit/transaction.go` with `WithTx`, `WithTx2` and `ErrAuditUnavailable` per R1 (depends on T014). A failed insert must roll back even if the caller ignores it. Nested calls join the outermost one, which also owns the mode-off buffer. `ErrAuditUnavailable` carries status 503 and a translated message through `util.ErrorUnwrapForUser`. Until T053, a `Record*` call outside the helpers still writes directly. Test: `services/audit/transaction_test.go` covers a failing insert, nesting, and buffering with the mode off
- [ ] T016 Add `WithIntent`, and separate create, complete and discard functions for Git hooks, to `services/audit/transaction.go` per R1 (depends on T015, T009). Return an error when called inside a transaction, because SQLite would deadlock. Test: extend `services/audit/transaction_test.go`
- [ ] T017 Create `services/audit/gap.go` per R9 (depends on T015): per-action counters in memory and in a file under `APP_DATA_PATH`, and a `system:audit:gap` event on the first successful write. Register that action in `models/audit/action.go`. Test: `services/audit/gap_test.go`, including a restart during the outage
- [ ] T018 Make every entry point answer `ErrAuditUnavailable` with 503 and the text in `contracts/api.md`: check `services/context/context_response.go`, `services/context/api.go`, `services/context/private.go` and the error helpers under `routers/api/packages/`, and fix those that bypass `util.ErrorUnwrapForUser`. Add the message to `options/locale/locale_en-US.json`. Test: extend a test beside each changed helper

### Background work and activation

- [ ] T019 [P] Create `services/audit/compliance/alert.go`, `services/mailer/mail_audit.go` and `templates/mail/audit/alert.tmpl`: a system notice plus a mail to a given list of recipients, by default all active site admins. Add the texts to `options/locale/locale_en-US.json`
- [ ] T020 Create `services/audit/compliance/sequencer.go` per R2 (depends on T008, T011, T012, T019): once a second in the web process, lock the state row, check `state_mac`, link pending rows in `id` order, flag invalid intake, count the `events` metric per day. Record `system:audit:tamper` and alert on invalid intake; alert when a row waits longer than a minute. Export a function that runs one pass for tests. Test: `services/audit/compliance/sequencer_test.go`, including two sequencers running at once and a row inserted directly
- [ ] T021 Create `services/audit/compliance/reconcile.go` (depends on T016, T020): turn expired intents into events with `outcome: "unknown"`. Test: `services/audit/compliance/reconcile_test.go`
- [ ] T022 Create `services/audit/compliance/init.go` per R3 and R14 (depends on T002, T020, T021): generate or check the key and its fingerprint; activate in resumable batches (UUID, redaction, `predates_integrity`, owner only where certain, sequencing); record `system:audit:compliance` when switched on or off; sequence events written while off and the switch-off event itself. No event is removed. Test: `services/audit/compliance/init_test.go` covers an interrupted activation, a changed key, a missing key, and off then on again
- [ ] T023 Call the init from `InitWebInstalled` in `routers/init.go` directly after `models.Init`, before anything that can record an event and before the server listens (depends on T022). Make command-line processes in `cmd/admin.go`, `cmd/admin_user.go` and `cmd/doctor.go` stop with an explanation when the mode is on but no key exists, or the key does not match. Check that `cmd/web.go` records startup and shutdown correctly
- [ ] T024 Make the `delete_old_audit_events` task in `services/cron/tasks_extended.go` do nothing when the mode is on or a chain exists, until T076 replaces it (depends on T008)
- [ ] T025 Add the empty route groups `/admin/audit` and `/orgs/{org}/audit` in `routers/api/v1/api.go`, and `/-/admin/audit` and the compliance pages under `/org/{org}/settings/audit_logs` in `routers/web/web.go`. Each returns 404 when the mode is off (decision 7). API groups use the authorization in `contracts/api.md`: the existing `tokenRequiresScopes`, `reqToken`, `reqSiteAdmin`, `rejectPublicOnly` and `reqOrgOwnership`. Add the tab bars `templates/admin/audit/navbar.tmpl` and `templates/org/settings/audit_navbar.tmpl`, listing only pages that exist
- [ ] T026 Add helpers in `tests/integration/audit_compliance_test.go` that switch the mode on for one test with a fixed key, run a sequencer pass instead of sleeping, and make inserts into `audit_event` fail through an XORM hook. Include one smoke test: an action appears chained, and an existing event is redacted at activation

**Checkpoint**: With the mode on, events recorded today are redacted, chained and protected. With it off, the tests of T001 pass unchanged

---

## Phase 3: User Story 1 - Complete and confidential record (Priority: P1) 🎯 MVP

**Goal**: Every privileged action is recorded once, attributably, without secrets, or does not happen

**Independent Test**: With the mode on, perform one privileged action per area as a person, access token, runner, service account and impersonating admin, using fake secrets. The existing audit pages show one attributable event per action and no secret

### Shared preparation

- [ ] T027 [US1] Register every action listed under "New actions" in `contracts/event-inventory.md`, including the "Audit log" group, in `models/audit/action.go` as compliance only, with message templates; add the `{owner}` variants to `services/audit/scoped.go`. Mark failed sign-ins, checkpoint, purge, tamper and `finalfail` actions as after the fact. Test: extend `services/audit/scoped_test.go`

### Recording by area

Each task applies the same four steps to its files:

1. Move existing `Record*` calls into `audit.WithTx`, or `audit.WithIntent` for effects the database cannot roll back, and return the error to the caller.
2. Complete the area's events listed under "Existing events to complete".
3. Record the area's "New actions".
4. Name the affected person as target where there is one, and pass changed settings with `audit.Change`.

Tasks without [P] also delete their methods from `services/audit/notifier.go` and its test, so do them one after another.

- [ ] T028 [P] [US1] Sign-in and account recovery: `services/auth/signin.go`, `services/auth/basic.go`, `routers/web/auth/auth.go`, `routers/web/auth/2fa.go`, `routers/web/auth/password.go`, `routers/web/auth/webauthn.go`, `routers/web/auth/oauth2_provider.go`, `routers/private/serv.go`. Do not record unknown names or internal errors, and record one event when several layers see the same failure (R9)
- [ ] T029 [P] [US1] Authentication sources and accounts they create: `services/auth/source.go`, `services/auth/sspi.go`, `services/auth/reverseproxy.go`, `services/auth/source/ldap/source_authenticate.go`, `services/auth/source/ldap/source_sync.go`, `services/auth/source/pam/source_authenticate.go`, `services/auth/source/smtp/source_authenticate.go`, `services/auth/source/oauth2/source_sync.go`, `services/externalaccount/user.go`, `services/asymkey/ssh_key_sync.go`
- [ ] T030 [P] [US1] User accounts, service layer: `services/user/update.go`, `services/user/email.go`, `services/user/user.go`, `services/user/block.go`, and the callers of `models/user/must_change_password.go`. Record deletion in the transaction that deletes the user, so a later SSH key file error cannot lose it
- [ ] T031 [US1] User accounts, entry points (depends on T030): `routers/web/admin/users.go`, `routers/web/admin/emails.go`, `routers/web/user/setting/account.go`, `routers/api/v1/admin/user.go`, `routers/install/install.go`, `cmd/admin_user_create.go`, `cmd/admin_user_disable_2fa.go`, `cmd/admin_user_generate_access_token.go`. Correct the actor of the first user made admin
- [ ] T032 [P] [US1] Personal credentials: `routers/web/user/setting/keys.go`, `routers/web/user/setting/applications.go`, `routers/web/user/setting/oauth2_common.go`, `routers/web/user/setting/security/2fa.go`, `routers/web/user/setting/security/security.go`, `routers/web/user/setting/security/webauthn.go`, `routers/api/v1/user/app.go`, `routers/api/v1/user/key.go`, `routers/api/v1/user/gpg_key.go`, `routers/api/v1/token/token.go`, `services/asymkey/ssh_key.go`
- [ ] T033 [P] [US1] Webhooks: `routers/api/v1/utils/hook.go`, `routers/api/v1/admin/hooks.go`, `routers/api/v1/repo/hook.go`, `routers/web/repo/setting/webhook.go`, `routers/web/admin/hooks.go`, `routers/web/user/setting/webhooks.go`. Record scheme and host plus `webhook_id`; for secrets and authorization headers, only that they changed
- [ ] T034 [P] [US1] Organizations and teams: `services/org/org.go`, `services/org/user.go`, `services/org/team.go`, `services/org/team_invite.go`, `routers/web/org/org.go`, `routers/web/org/teams.go`, `routers/web/org/setting.go` (including its webhook removal), `routers/api/v1/org/org.go`, `routers/api/v1/admin/org.go`, and the callers in `routers/` that change member visibility through `models/organization/org.go`. Record no team update when nothing changed
- [ ] T035 [P] [US1] Actions secrets and variables: `routers/api/v1/org/action.go`, `routers/api/v1/repo/action.go`, `routers/api/v1/user/action.go`, `routers/web/shared/secrets/secrets.go`, `services/actions/variables.go`. Record only that a value changed
- [ ] T036 [US1] Actions runs, runners and permissions (depends on T035, same API files): `services/actions/workflow.go`, `services/actions/approve.go`, `services/actions/cancel.go`, `services/actions/cleanup.go`, `routers/web/repo/actions/view.go`, `routers/web/repo/setting/actions.go`, `routers/web/shared/actions/general.go`, `routers/web/shared/actions/scoped_workflows.go`, `routers/web/shared/actions/runners.go`, `routers/api/v1/shared/runners.go`, `routers/private/actions.go`, `routers/api/actions/runner/runner.go` (decision 5). Runs cancelled automatically and artifacts that expire are not recorded
- [ ] T037 [P] [US1] Collaborators, team access and deploy keys: `services/repository/collaboration.go`, `services/repository/repo_team.go`, `services/asymkey/deploy_key.go`, `routers/web/repo/setting/deploy_key.go`, `routers/api/v1/repo/key.go`
- [ ] T038 [P] [US1] Branch and tag protection: `routers/web/repo/setting/protected_branch.go`, `routers/web/repo/setting/protected_tag.go`, `routers/api/v1/repo/branch.go`, `routers/api/v1/repo/tag.go`, including reordering through `models/git/protected_branch.go`
- [ ] T039 [P] [US1] Projects: `services/projects/workflow.go`, `routers/web/org/projects.go`, `routers/web/repo/projects.go`, `routers/api/v1/shared/project.go`
- [ ] T040 [P] [US1] Site administration: `routers/web/admin/config.go`, `routers/web/admin/queue.go`, `routers/web/admin/notice.go`, `routers/web/admin/stacktrace.go`, `routers/private/manager.go`, `services/cron/tasks.go`, `cmd/admin_regenerate.go`, and impersonation in `routers/api/v1/api.go`. A task started by a person keeps that person as the actor of what it does
- [ ] T041 [US1] Repository life cycle: `services/repository/repository.go`, `services/repository/create.go`, `services/repository/delete.go`, `services/repository/fork.go`, `services/repository/transfer.go`, `services/repository/check.go`, `services/migrations/dump.go`, `routers/private/restore_repo.go`. Follow decision 4 for transfers, give rejected transfers an `outcome`, and record one visibility event per affected fork. Replaces the notifier's create, migrate, fork, rename, transfer and pending-transfer methods
- [ ] T042 [US1] Repository settings and mirrors (depends on T041): `services/repository/setting.go`, `services/mirror/mirror_pull.go`, `services/mirror/mirror_push.go`, `routers/web/repo/setting/setting.go`, `routers/web/repo/setting/public_access.go`, `routers/web/repo/setting/git_hooks.go`, `routers/web/repo/setting/lfs.go`, `routers/api/v1/repo/repo.go`, `routers/api/v1/repo/mirror.go`, `routers/api/v1/repo/git_hook.go`. Never pass Git hook contents or mirror credentials
- [ ] T043 [US1] Branches, tags, releases and pushes (depends on T038, T042): `services/repository/branch.go`, `services/repository/push.go`, `services/release/release.go`, `routers/private/hook_pre_receive.go`, `routers/private/hook_post_receive.go`. Pre-receive writes intents for branch and tag deletion and force pushes, and only once the push is accepted; post-receive completes them by `match_key`. Changes made through Gitea itself also run these hooks and must yield one event. Ordinary pushes are not recorded. Replaces the notifier's default-branch and ref-deletion methods
- [ ] T044 [US1] Issues, pull requests, reviews, comments and attachments: `services/issue/issue.go`, `services/issue/comments.go`, `services/pull/pull.go`, `services/pull/merge.go`, `services/pull/review.go`, `services/automerge/automerge.go`, `routers/api/v1/repo/pull_review.go`, `routers/web/repo/issue_content_history.go`, and the callers of `DeleteAttachment` in `routers/web/repo/attachment.go`, `routers/web/repo/issue.go`, `routers/api/v1/repo/issue_attachment.go`, `routers/api/v1/repo/issue_comment_attachment.go`, `routers/api/v1/repo/release_attachment.go`. Merges use `WithIntent`. Replaces the notifier's issue, pull request, review and comment methods
- [ ] T045 [US1] Wiki: `services/wiki/wiki.go` with `WithIntent` for page changes. Replaces the notifier's wiki methods
- [ ] T046 [US1] Packages: `services/packages/packages.go`, `services/packages/package_update.go`, `services/packages/cleanup/cleanup.go`, `routers/web/shared/packages/packages.go`, `routers/web/user/setting/packages.go`, `routers/api/packages/cargo/cargo.go`, `routers/api/packages/terraform/terraform.go`. Then check every other caller of the removal functions under `routers/api/packages/`. Replaces the notifier's package method

### Management of the record

- [ ] T047 [US1] Add the API types for redaction entries and service accounts to `modules/structs/audit.go` and register them in `routers/api/v1/swagger/options.go` and a new `routers/api/v1/swagger/audit.go`
- [ ] T048 [US1] Create `services/audit/settings.go` with functions that add and remove redaction entries, refuse to remove built-in ones, and set the service-account mark, each recording its event through `WithTx`. The mark must not affect permissions, sign-in or recording. Test: `services/audit/settings_test.go`
- [ ] T049 [US1] Implement the `redaction-fields` and `service-accounts` endpoints of `contracts/api.md` in `routers/api/v1/admin/audit.go`, `routers/api/v1/org/audit.go` and `routers/api/v1/shared/audit.go`, and add the routes in `routers/api/v1/api.go` (depends on T047, T048, T025)
- [ ] T050 [US1] Add the settings pages for redaction entries, plus service accounts for site admins, in `routers/web/admin/audit_settings.go`, `routers/web/org/setting/audit_settings.go`, `templates/admin/audit/settings.tmpl` and `templates/org/settings/audit_settings.tmpl`, with routes in `routers/web/web.go` and texts in `options/locale/locale_en-US.json` (depends on T048, T025)

### Completing the story

- [ ] T051 [US1] Resolve every item under "To confirm during implementation" in `contracts/event-inventory.md` by reading the code: `services/doctor/`, `cmd/migrate_storage.go`, repositories generated from templates (`services/repository/template.go`), a wrong password on `routers/web/user/setting/account.go`, and the package registries. Record what is privileged, and write the outcome into that document (depends on all "Recording by area" tasks)
- [ ] T052 [US1] Delete `services/audit/notifier.go` and `services/audit/notifier_test.go`, and check with `go list -deps ./services/audit` that the package imports no other service except helpers without service dependencies (depends on T041, T043, T044, T045, T046)
- [ ] T053 [US1] In `services/audit/event.go`, call `setting.PanicInDevOrTesting` when, with the mode on, a `Record*` call for an action not marked after the fact runs outside `WithTx` or `WithIntent` (depends on T051, T052). Fix every call site the test suites then report
- [ ] T054 [US1] Write `docs/audit-events.md` with every action, when it is recorded, its target and its metadata, plus what is deliberately not recorded. Test: `services/audit/inventory_test.go` compares it with the registered actions (depends on T051)

### Integration tests for User Story 1

- [ ] T055 [P] [US1] SC-001: table-driven test over the inventory by entry point and actor type in `tests/integration/audit_inventory_test.go`, expecting exactly one attributable event each. Include a service account, a deploy key, a runner and an impersonating admin
- [ ] T056 [P] [US1] SC-002: in `tests/integration/audit_redaction_test.go`, place fake secrets in webhook URLs, descriptions, names and nested values, then search the raw table and existing pages. T090 and T069 add exports and receivers
- [ ] T057 [P] [US1] FR-005: with failing inserts, test in `tests/integration/audit_unavailable_test.go` that adding a team member returns 503 and changes nothing, that a branch deletion by Git push is refused, and that a failed sign-in yields a gap event after recovery
- [ ] T058 [US1] FR-038: run `tests/integration/admin_audit_test.go` unchanged with the mode off, and add there a check that a new action records nothing and an event's JSON has no new fields

**Checkpoint**: The record is complete and confidential, visible on the existing pages

---

## Phase 4: User Story 2 - Scoped query and export (Priority: P1)

**Goal**: Site admins query everything, organization owners only their organization's events; both can export

**Independent Test**: Create events in two organizations and at instance level; query and export as each owner, a member and a site admin, and compare with what each may see

### Implementation for User Story 2

- [ ] T059 [US2] In `models/audit/audit_event.go`, add filters for time range, actor type and target, and keyset paging on `seq` with a UUID cursor resolved within the caller's scope (R12). Build the scope condition in one function from an authorized organization ID or an explicit instance scope; an unset scope is an error, never "everything". Test: extend `models/audit/audit_event_test.go` with events arriving between pages and a cursor from another organization
- [ ] T060 [US2] Produce the format of `contracts/event-format.md` in `models/audit/audit_event.go` and `services/audit/export.go`, with an instance variant and an organization variant without `sequence` and `mac`. With the mode off, output is unchanged. Test: extend `services/audit/export_test.go` with line breaks and control characters in values
- [ ] T061 [US2] Create `routers/common/audit_query.go`, which turns request parameters into search options for API and pages, and returns an error for every invalid value, unknown account, bad cursor, or scope beyond the caller's (FR-013, FR-015). For organization callers the text does not reveal whether an account exists. Test: `routers/common/audit_query_test.go`
- [ ] T062 [P] [US2] Re-raise `http.ErrAbortHandler` instead of rendering an error page in `routers/common/middleware.go`; check `modules/web/handler.go` and `modules/web/routing/logger_manager.go` pass it on without logging it as a panic. Test: `routers/common/middleware_test.go`
- [ ] T063 [US2] Add the event type to `modules/structs/audit.go` and register it in `routers/api/v1/swagger/audit.go`
- [ ] T064 [US2] Implement the list and single-event endpoints of `contracts/api.md` in `routers/api/v1/shared/audit.go`, `routers/api/v1/admin/audit.go` and `routers/api/v1/org/audit.go`, with `Link` headers, and routes in `routers/api/v1/api.go` (depends on T059, T060, T061, T063). Count the `queries` metric
- [ ] T065 [US2] Implement the export in `services/audit/export.go`, used by API and pages (depends on T064, T062): record the export event first, fix the upper `seq` at the start, send `X-Total-Count`, stream in keyset batches, and abort the connection on failure
- [ ] T066 [US2] Build the events page in `routers/web/admin/audit.go`, `routers/web/shared/audit/audit.go`, `templates/admin/audit/events.tmpl` and `templates/shared/audit/events.tmpl`, with all filters, **Newer** and **Older** links and an export button (depends on T065). Redirect `/-/admin/monitor/audit_logs` with its query when the mode is on, and update `templates/admin/navbar.tmpl`, `routers/web/web.go` and `options/locale/locale_en-US.json`. Add a place for the warnings in `contracts/api.md`, and show the two that already exist: events waiting for more than a minute, and gaps
- [ ] T067 [US2] Build the organization events page and export in `routers/web/org/setting/audit.go` and `templates/org/settings/audit_logs.tmpl` on the same shared code (depends on T066). Repository and user pages (`routers/web/repo/setting/audit.go`, `routers/web/user/setting/audit.go`) keep their audience and scope, but page by cursor when the mode is on

### Integration tests for User Story 2

- [ ] T068 [P] [US2] SC-003: in `tests/integration/audit_scope_test.go`, call every audit route as site admin, owner, owner of another organization, member, outsider, restricted token and public-only token. Cover foreign scopes, cursors and event IDs, a transferred repository, a renamed organization, and a new organization that takes a freed name. Structure it as a table, so later stories add rows
- [ ] T069 [P] [US2] In `tests/integration/audit_export_test.go`, check that the export is valid NDJSON, matches its count, is itself recorded and contains none of the secrets of T056, and that a failure part-way reaches the client as an error
- [ ] T070 [P] [US2] SC-005: add a filtered-query benchmark with a configurable row count to `models/audit/audit_event_benchmark_test.go`, covering each filter alone and together, and the organization condition. If the `OR` is too slow at 10 million rows on PostgreSQL or MySQL, split it as R12 describes

**Checkpoint**: US1 and US2 together form the smallest release useful to auditors

---

## Phase 5: User Story 4 - Retention and legal hold (Priority: P2)

**Goal**: Events are kept as long as policy and holds require, and no admin can quietly shorten that

**Independent Test**: With events of various ages, set a retention age, place and lift holds, run the cleanup and compare what remains with the policy. Then try to erase recent events with site-admin access only

### Implementation for User Story 4

- [ ] T071 [P] [US4] Create `models/audit/retention.go` with the current and pending age. Field rules: data-model.md `audit_retention_change.days`, `audit_retention_change.created_by_id`, `audit_retention_change.created_by_name`, `audit_retention_change.created_unix`, `audit_retention_change.effective_unix`, `audit_retention_change.cancelled_by_id`, `audit_retention_change.cancelled_unix`. Test: `models/audit/retention_test.go`
- [ ] T072 [P] [US4] Create `models/audit/hold.go` with the condition for covered events. Field rules: data-model.md `audit_legal_hold.uuid`, `audit_legal_hold.org_id`, `audit_legal_hold.org_name`, `audit_legal_hold.user_id`, `audit_legal_hold.user_name`, `audit_legal_hold.from_unix`, `audit_legal_hold.until_unix`, `audit_legal_hold.reason`, `audit_legal_hold.placed_by_id`, `audit_legal_hold.placed_by_name`, `audit_legal_hold.placed_unix`, `audit_legal_hold.lift_by_id`, `audit_legal_hold.lift_by_name`, `audit_legal_hold.lift_requested_unix`, `audit_legal_hold.lift_effective_unix`. Test: `models/audit/hold_test.go` covers overlapping holds, each part and their combination
- [ ] T073 [US4] Create `services/audit/compliance/retention.go` with the policy functions (depends on T071, T072): change and cancel retention, place, lift and cancel lifting. Each one locks the state row, updates `policy_mac`, records its event through `WithTx`, and alerts all site admins about reductions and lifts (R4, R13). Use a replaceable clock. Test: `services/audit/compliance/retention_test.go`
- [ ] T074 [US4] In `services/audit/compliance/init.go`, write the starting age when no retention row exists: an explicit `RETENTION_DAYS` raised to the minimum, 0 as forever, otherwise 365 (depends on T073). Test: extend `services/audit/compliance/init_test.go`
- [ ] T075 [US4] Add the cleanup to `services/audit/compliance/retention.go` per R4 (depends on T073, T074): batches of up to 1,000 rows that lock the state row, check `policy_mac`, reread policy and holds, write purge ranges and delete. Refuse, record `system:audit:tamper` and alert on a digest mismatch. Record one `system:audit:purge` per run, including runs interrupted by a restart. Update the daily metrics `events_past_retention_held` and `events_held` for the usage figures. Test: extend `services/audit/compliance/retention_test.go`, including a hold placed between two batches and one deleted directly from the store
- [ ] T076 [US4] Replace T024 in `services/cron/tasks_extended.go`: always register the task when the mode is on, ignoring `OLDER_THAN` and `RETENTION_DAYS`. When off, do nothing while holds exist, and write purge ranges for chained events (depends on T075)
- [ ] T077 [US4] Add types to `modules/structs/audit.go`, register them in `routers/api/v1/swagger/options.go` and `routers/api/v1/swagger/audit.go`, and implement the retention and hold endpoints of `contracts/api.md` in `routers/api/v1/admin/audit.go` and `routers/api/v1/org/audit.go`, with routes in `routers/api/v1/api.go` (depends on T073). Organization responses leave out hold reasons and admin names
- [ ] T078 [US4] Build the retention page in `routers/web/admin/audit_retention.go` and `templates/admin/audit/retention.tmpl`, add the read-only part to `templates/org/settings/audit_settings.tmpl` and `routers/web/org/setting/audit_settings.go`, and show the pending-change warning on the audit pages. Routes in `routers/web/web.go`, texts in `options/locale/locale_en-US.json` (depends on T073)

### Integration tests for User Story 4

- [ ] T079 [US4] SC-009 and FR-031: in `tests/integration/audit_retention_test.go`, try with site-admin access to go below the minimum, shorten retention, lift a hold, run the cron task and delete the user, organization and repository. No recent or held event disappears, and every attempt leaves a record. Add the new routes to T068

**Checkpoint**: Cleanup works again in compliance mode, and removals are authenticated

---

## Phase 6: User Story 3 - Stream to the site SIEM (Priority: P2)

**Goal**: Events reach an HTTPS or TLS syslog receiver within seconds and survive outages

**Independent Test**: Configure a test receiver, generate events, stop it, generate more, restart it, and confirm every event arrives

### Implementation for User Story 3

- [ ] T080 [US3] Create `models/audit/stream.go` with derived health and capped backlog. Add `created_unix` and `updated_unix` (decision 6). Field rules: data-model.md `audit_stream.uuid`, `audit_stream.owner_org_id`, `audit_stream.name`, `audit_stream.type`, `audit_stream.url`, `audit_stream.header_name`, `audit_stream.header_value_encrypted`, `audit_stream.client_cert_encrypted`, `audit_stream.client_key_encrypted`, `audit_stream.status`, `audit_stream.cursor_seq`, `audit_stream.drain_event_uuid`, `audit_stream.drain_until_unix`, `audit_stream.last_success_unix`, `audit_stream.last_probe_unix`, `audit_stream.next_attempt_unix`, `audit_stream.failing_since_unix`, `audit_stream.failure_count`, `audit_stream.notified_unix`, `audit_stream.last_error_category`, `audit_stream.last_error_detail`, `audit_stream.undelivered_removed`. Test: `models/audit/stream_test.go`
- [ ] T081 [P] [US3] Create `services/audit/compliance/stream/https.go` and `services/audit/compliance/stream/errors.go` per `contracts/stream-delivery.md` and R7: the `egress.NewSecurityPolicy("audit")` transport, no redirects, 30-second timeout, client certificate, error categories. Never log header values or keys. Test: `services/audit/compliance/stream/https_test.go` against a TLS server covers 413, a redirect, a private address, and a name that resolves differently the second time (SC-010)
- [ ] T082 [US3] Create `services/audit/compliance/stream/syslog.go` per `contracts/stream-delivery.md` and R6, connecting directly through the policy's `NewDialContext`, never through a proxy (depends on T081 for the error categories). Test: `services/audit/compliance/stream/syslog_test.go` covers framing, ASCII-only output, a clean close, a silent peer and a private address
- [ ] T083 [US3] Create `services/audit/compliance/stream/worker.go` per R6 (depends on T080, T081, T082): one goroutine per destination under `globallock`, batches by count and size, backoff without limit, cursor and health updates, the `delivered` and `delivery_failed` metrics, and the event selection through the scope function of T059. Take the alert function as a parameter (decision 8). Test: `services/audit/compliance/stream/worker_test.go` with a replaceable clock covers a 24-hour outage, a restart, a duplicate, a slow neighbor, and order (SC-006, SC-007)
- [ ] T084 [US3] Create `services/audit/compliance/stream/manage.go` with create, edit, enable, disable and delete (depends on T083): validate per data-model.md, call `CheckHostIPs`, encrypt credentials with `secret.EncryptSecret`, enforce the limit of destinations under a lock, and record the event. In the same transaction, create the draining row with the old configuration. Test: `services/audit/compliance/stream/manage_test.go`
- [ ] T085 [US3] Create `services/audit/compliance/stream/drain.go` (depends on T084): send only the row's own event, drop the row after 10 minutes, and record `finalfail`. In `services/audit/compliance/init.go`, send the switch-off event through draining rows, and start the workers. Test: `services/audit/compliance/stream/drain_test.go`
- [ ] T086 [US3] Create `services/audit/compliance/stream/probe.go` (depends on T083): a TLS connection without credentials every 5 minutes, the synthetic test event with its rate limit, and one notification after 1 hour of failure. Test: `services/audit/compliance/stream/probe_test.go`
- [ ] T087 [US3] In `services/audit/compliance/retention.go`, add undelivered events to `audit_stream.undelivered_removed` and to the purge event when the cleanup removes them (depends on T080). Test: extend `services/audit/compliance/retention_test.go`
- [ ] T088 [US3] Add stream types to `modules/structs/audit.go`, register them in `routers/api/v1/swagger/options.go` and `routers/api/v1/swagger/audit.go`, and implement the instance stream endpoints of `contracts/api.md` in `routers/api/v1/shared/audit_stream.go` and `routers/api/v1/admin/audit.go`, with routes in `routers/api/v1/api.go` (depends on T084, T086). Credentials are never returned
- [ ] T089 [US3] Build the streams page with **Test** button and health in `routers/web/shared/audit/stream.go`, `routers/web/admin/audit_streams.go`, `templates/admin/audit/streams.tmpl` and `templates/shared/audit/streams.tmpl`, with routes in `routers/web/web.go` and texts in `options/locale/locale_en-US.json` (depends on T084, T086). Show the warning when no instance destination is enabled

### Integration tests for User Story 3

- [ ] T090 [US3] In `tests/integration/audit_stream_test.go`, use a TLS receiver to check that events arrive with the configured header and without the secrets of T056, that disabling sends its event first, that a changed port without credentials returns 422, and that no response or page contains a credential. Add the new routes to T068

**Checkpoint**: Off-instance copies exist and survive outages

---

## Phase 7: User Story 5 - Prove the log was not altered (Priority: P2)

**Goal**: A site admin can verify the chain, optionally against an external checkpoint

**Independent Test**: Verify an intact log, then edit, delete, insert and reorder records in the store and truncate its end, verifying after each

### Implementation for User Story 5

- [ ] T091 [P] [US5] Create `models/audit/verification.go`. Field rules: data-model.md `audit_verification.uuid`, `audit_verification.requested_by_id`, `audit_verification.created_unix`, `audit_verification.finished_unix`, `audit_verification.from_seq`, `audit_verification.to_seq`, `audit_verification.checkpoint_seq`, `audit_verification.checkpoint_mac`, `audit_verification.status`, `audit_verification.verified_count`, `audit_verification.removed_count`, `audit_verification.unprotected_count`, `audit_verification.failure_seq`, `audit_verification.failure_kind`, `audit_verification.checkpoint_result`
- [ ] T092 [P] [US5] Create `services/audit/compliance/checkpoint.go` per R5: record `system:audit:checkpoint` hourly if any other event was recorded since the last one. It needs no delivery code. Test: `services/audit/compliance/checkpoint_test.go`
- [ ] T093 [US5] Create `services/audit/compliance/verify.go` per R15 (depends on T091): a background job, one at a time, restarted after an interruption, that records `system:audit:verify`. Read events before purge ranges in each batch. Test: `services/audit/compliance/verify_test.go` covers each alteration in US5, a rewrite without the key, a forged purge range, an external checkpoint, and an untouched log with holds and a concurrent cleanup (SC-008)
- [ ] T094 [US5] Start checkpoints and resume verification jobs from `services/audit/compliance/init.go` (depends on T092, T093)
- [ ] T095 [US5] Add types to `modules/structs/audit.go`, register them in `routers/api/v1/swagger/options.go` and `routers/api/v1/swagger/audit.go`, and implement the integrity endpoints of `contracts/api.md` in `routers/api/v1/admin/audit.go`, with routes in `routers/api/v1/api.go` (depends on T093)
- [ ] T096 [US5] Build the integrity page in `routers/web/admin/audit_integrity.go` and `templates/admin/audit/integrity.tmpl`, with routes in `routers/web/web.go` and texts in `options/locale/locale_en-US.json` (depends on T093)

### Integration tests for User Story 5

- [ ] T097 [US5] In `tests/integration/audit_integrity_test.go`, run a verification through the API on an intact log, after a direct change to one row, and after deleting the newest rows with a checkpoint noted earlier. Add the new routes to T068

**Checkpoint**: All P1 and P2 stories work

---

## Phase 8: User Story 6 - Organization's own SIEM (Priority: P3)

**Goal**: Owners stream their organization's events to their own receiver

**Independent Test**: Configure destinations for the site and two organizations, generate events in each, and compare what each receiver gets

### Implementation for User Story 6

- [ ] T098 [US6] Extend `services/audit/compliance/stream/worker.go` and `services/audit/compliance/stream/probe.go` to organization destinations: only events of that organization, the payload without `sequence` and `mac`, and failure notices to its owners. Test: extend `services/audit/compliance/stream/worker_test.go` with two organizations, a transfer between them, and one failing destination
- [ ] T099 [US6] When an organization is deleted, turn its destinations into draining rows for the deletion event within the same transaction in `services/org/org.go`, through `models/audit/stream.go` to avoid an import cycle (depends on T098). Its holds and events stay. Test: extend `services/org/org_test.go`
- [ ] T100 [US6] Add the organization stream endpoints in `routers/api/v1/org/audit.go` with routes in `routers/api/v1/api.go` (depends on T098). Return only the general error categories, also from **Test** and on save, and never whether something listens at a refused address
- [ ] T101 [US6] Add the organization streams page in `routers/web/org/setting/audit_streams.go` and `templates/org/settings/audit_streams.tmpl` on the shared templates, with routes in `routers/web/web.go` (depends on T098)

### Integration tests for User Story 6

- [ ] T102 [US6] In `tests/integration/audit_org_stream_test.go`, check what receivers for the site and organizations A and B get, that a private address is refused with a general message, and that organization changes are also sent to the site. Add the new routes to T068

**Checkpoint**: All user stories work

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Usage figures, documentation and release checks

- [ ] T103 Implement usage figures (FR-040): `GET /admin/audit/usage` in `routers/api/v1/admin/audit.go` with its type in `modules/structs/audit.go`, and a section on `templates/admin/audit/settings.tmpl` through `routers/web/admin/audit_settings.go`. Show the share of events older than the retention age and the share under hold. Test: extend `tests/integration/audit_scope_test.go`
- [ ] T104 Run `make generate-swagger`, `make swagger-validate` and `make lint-swagger`, and include the regenerated specification files (`SWAGGER_SPEC` and `OPENAPI3_SPEC` in `Makefile`)
- [ ] T105 [P] Document the options in `custom/conf/app.example.ini`, including the notes on `RETENTION_DAYS` and `[cron.delete_old_audit_events] OLDER_THAN`
- [ ] T106 Draft the text for the documentation repository in `specs/001-audit-compliance-streaming/docs-draft.md`: the cheat sheet entries (depends on T105, copied verbatim), how to back up the key, switching all nodes together, what syslog cannot confirm, addresses under the egress policy, the privacy note on IP addresses, and the limits listed under Security Design in plan.md. A maintainer opens the companion pull request
- [ ] T107 [P] Write `tests/e2e/audit.test.ts`: filter and page through events, add a destination without seeing its credential again, place a hold. Switch the mode on with a fixed test key in the `app.ini` written by `tools/test-e2e.sh`, and check that the other e2e tests still pass
- [ ] T108 Run the benchmarks of T001 and T070 at 10 million rows on PostgreSQL and MySQL. Compare with SC-005 and, using the "before" value, SC-011, and put the numbers in the pull request description. Fix what misses the target in `models/audit/audit_event.go` or `services/audit/event.go`
- [ ] T109 Run the `TestAudit` integration tests on PostgreSQL, MySQL and MSSQL as described in `docs/testing.md`, plus `make test-migration`. Locking differs between the databases, so do not rely on SQLite results
- [ ] T110 Review the change against every row of the Security Design table in `specs/001-audit-compliance-streaming/plan.md`, and list open findings for the Q1 security review
- [ ] T111 Follow `specs/001-audit-compliance-streaming/quickstart.md` from start to end on a disposable instance, and correct the document where it differs from behavior that is right
- [ ] T112 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css`, `make lint-templates`, `make lint-md` and `make checks`. Take before and after screenshots of the changed pages as `AGENTS.md` describes

SC-004 and SC-012 need people and are checked in the pilot, not by a task.

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─▶ US4 ─▶ US3 ─┬─▶ US5 ─┬─▶ Polish
                                                   └─▶ US6 ─┘
```

- **Setup and Foundational** block everything else.
- **US1**: needs only the foundation.
- **US2**: needs only T027, T047 and T049 from US1. The rest of US1 can continue alongside it.
- **US4**: needs T066 from US2 for the shared pages. The policy and cleanup need only the foundation and T027.
- **US3**: needs the scope function T059 and event format T060 from US2, and the cleanup T075 from US4.
- **US5**: verification needs the purge ranges written by US4. Checkpoints reach a receiver only with US3.
- **US6**: needs US3. It is independent of US5.
- **Polish**: T105 makes the mode public, so it follows all stories meant for the release.

### Within Each User Story

Models, then services, then API and pages, then integration tests. In US1, T027 comes first, and T051, T052 and T053 come last, in that order.

### Shared files

`routers/api/v1/api.go`, `routers/web/web.go`, `modules/structs/audit.go`, `options/locale/locale_en-US.json` and `tests/integration/audit_scope_test.go` are changed by several stories. Tasks that touch the same one are not marked [P]; when working on two stories at once, expect small merge conflicts there.

### Parallel Opportunities

- Foundation: T006, T007, T008, T009, T010, T011, T012 and T019, once the migrations are in.
- US1: the eleven area tasks marked [P] touch separate files and make up most of the work.
- Integration tests marked [P] within a story.
- US5 and US6 after US3.

---

## Parallel Examples

### User Story 1

```text
T027 first, then together:
T028 sign-in        T029 auth sources   T030 user services
T032 credentials      T033 webhooks         T034 organizations
T035 secrets        T037 collaborators  T038 protection
T039 projects      T040 administration
One after another alongside them (shared notifier.go):
T041 ▶ T042 ▶ T043 ▶ T044 ▶ T045 ▶ T046
```

### User Story 2

```text
T062 beside T059, then after T067: T068, T069, T070
```

### User Story 4

```text
T071 and T072, then after T073: T074 ▶ T075 ▶ T076 beside T077 ▶ T078
```

### User Story 3

```text
T080 and T081, then after T083: T084 ▶ T085 beside T086 and T087
```

### User Story 5

```text
T091 and T092, then after T093: T095 beside T096
```

### User Story 6

```text
After T098: T099, T100 and T101 together
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational.
2. Complete US1, one area per pull request, with T053 last.
3. **Stop and validate** with section 1 of quickstart.md, on the existing audit pages.

US1 alone proves completeness and confidentiality. US2 is also P1 and makes the record usable by auditors, so the first release worth showing to a pilot contains both. Until US4, the log only grows in compliance mode.

### Incremental Delivery

1. US2: query and export.
2. US4: retention and holds; cleanup resumes.
3. US3: streaming to the site SIEM.
4. US5: verification, then US6: organization destinations. Either can go first.
5. Polish, then documentation makes the mode public.

### Before starting

The seven deviations from the PRD still need product confirmation. A different answer on FR-005 or FR-032 would change the foundation, so ask about those two first.

---

## Notes

- Commit after each task or logical group, using Conventional Commits and the trailer `AGENTS.md` requires.
- Write the fewest tests that cover the behavior, and extend existing ones where possible.
- If a file location from `contracts/event-inventory.md` turns out wrong, correct the document in the same task.
