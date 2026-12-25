---

description: "Task list for Audit Log & Compliance Streaming"
---

# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `/specs/001-audit-compliance-streaming/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because the plan's Test Strategy ties them to the success criteria. Following `AGENTS.md`, they are few, fast, and unit tests where possible.

**Organization**: Tasks are grouped by user story. Stories with equal priority follow the plan's delivery order: US1, US3, US2 (P1), then US5, US4 (P2), then US6, US7 (P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the other [P] tasks of its group (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- R1 to R12 are sections of [research.md](research.md). Table and column names such as `audit_event.seq` refer to [data-model.md](data-model.md), which defines their constraints

## Rules for every task

- Read `docs/guidelines-backend.md`, `docs/testing.md` and `docs/development.md` first, and `docs/guidelines-frontend.md` for templates.
- With compliance mode off, behavior does not change: `tests/integration/admin_audit_test.go` passes unmodified (FR-001).
- Existing action names and export keys never change (FR-012).
- Strings go only in `options/locale/locale_en-US.json`.
- Run `make fmt` and `make lint-go` after Go changes, `make lint-templates` after template changes, and `make generate-swagger` after API changes.
- Migrations take the next free number. It is 370 at the time of writing; check `modelmigration/migrations.go`.

---

## Phase 1: Setup

**Purpose**: Configuration that everything else reads

- [X] T001 Add `COMPLIANCE_MODE`, `INTEGRITY_KEY`, `INTEGRITY_KEY_URI` and `MIN_RETENTION_DAYS` to `modules/setting/audit.go`, using the existing `loadSecret`. Implement the condition table in `contracts/configuration-and-cli.md`: startup fails for a missing, short or doubly configured key or a minimum below 1, and compliance mode makes `AuditRecordEnabled()` true whatever `RECORD_OUTPUT` says. Cover each row in `modules/setting/audit_test.go`
- [X] T002 [P] Add `gitea generate secret AUDIT_INTEGRITY_KEY` to `cmd/generate.go`, printing a random key that T001 accepts

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Recording inside the transaction, with redaction, chain and spool (R1 to R5), and the page and API shells the stories fill

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Transaction hooks

- [X] T003 [P] Write tests in `models/db/context_test.go` for the hooks in T004: a before-commit error rolls everything back and reaches the caller; after-commit runs only after a successful commit; hooks registered in nested `WithTx` and `TxContext` calls run once, at the outermost commit; a rollback discards them
- [X] T004 Add `db.BeforeCommit(ctx, fn)` and `db.AfterCommit(ctx, fn)` to `models/db/context.go`, tied to the outermost transaction. Wrap the raw session that `TxContext` returns as `Committer`, so its six callers run the hooks too. After-commit functions get a context without the finished session

### Catalog and schema

- [X] T005 [P] Write the catalog test in `models/audit/action_test.go`, with the current action names committed in `models/audit/testdata/actions.txt`: every entry has a mode, every placeholder is reserved or a declared field, no committed name has disappeared
- [X] T006 Extend `define` in `models/audit/action.go` with recording mode, field names and kinds, and a compliance-only flag (R2, R5). Classify all existing entries, declare the fields each call site passes today, and add the entries and `changes` fields listed in `contracts/event-catalog.md`. Messages of existing entries stay as they are
- [X] T007 Extend `Event` in `models/audit/audit_event.go` with the columns and indexes defined in `data-model.md`: `audit_event.uuid`, `audit_event.seq`, `audit_event.mac`, `audit_event.key_id`, `audit_event.chain_version`, `audit_event.timestamp_ms`, `audit_event.target_type`, `audit_event.target_id`, `audit_event.target_name`, `audit_event.org_id`, `audit_event.org_name`, `audit_event.prev_org_id`, `audit_event.prev_org_name`, `audit_event.outcome`, `audit_event.is_service_account` and `audit_event.is_late`
- [X] T008 [P] Create `models/audit/chain.go` with the chain state and segment models and their queries, including the locking `UPDATE` of R3. Fields are defined in `data-model.md`: `audit_chain_state.chain_id`, `audit_chain_state.enabled`, `audit_chain_state.last_seq`, `audit_chain_state.last_mac`, `audit_chain_state.key_id`, `audit_chain_state.updated_unix`, `audit_chain_segment.id`, `audit_chain_segment.kind`, `audit_chain_segment.from_seq`, `audit_chain_segment.to_seq`, `audit_chain_segment.prev_mac`, `audit_chain_segment.last_mac`, `audit_chain_segment.from_id`, `audit_chain_segment.to_id`, `audit_chain_segment.event_count`, `audit_chain_segment.from_unix`, `audit_chain_segment.to_unix`, `audit_chain_segment.purge_id`, `audit_chain_segment.key_id` and `audit_chain_segment.mac`
- [X] T009 Add a migration in `modelmigration/v29/v370.go`, registered in `modelmigration/migrations.go`, for T007 and T008. It fills `audit_event.org_id` and `audit_event.org_name` (`data-model.md`) for legacy rows with `scope_type = 'organization'`. Test the fill, and that repository rows stay at zero, in `modelmigration/v29/v370_test.go`

### Recording

- [X] T010 [P] Write `services/audit/redact_test.go` covering every layer of R5: undeclared fields, name matching across case and separators, nested values, lists and `changes`, each kind, each value pattern, the `commit` exemption, a panic inside redaction, order of redaction and shortening, and the readable message
- [X] T011 Implement `services/audit/redact.go` per R5 (FR-013 to FR-017, FR-020). Take site additions to the sensitive list as an input, empty until T092. Tests panic on an undeclared field; otherwise it is dropped and only its name is logged
- [X] T012 Extend `services/audit/event.go` and `services/audit/refs.go` to fill the new columns, with typed `audit.Target(...)` and `audit.Change(field, old, new)` values accepted by `Record`, `RecordAs` and the `RecordScoped` functions. Resolve the owning organization per R4. An unknown actor is still recorded (FR-007). Drop compliance-only actions, targets and changes when the mode is off. Follow the encoding and size rules for `audit_event.metadata` in `data-model.md`
- [X] T013 [P] Write `services/audit/chain_test.go`: canonical encoding is stable and unambiguous, covers every column except the row id and the MAC, and stays the same after a database round trip with invalid UTF-8, NUL, over-long and multi-byte values; concurrent transactions produce a gap-free sequence in commit order
- [X] T014 Implement `services/audit/chain.go` per R3: versioned length-prefixed encoding, HMAC, key identifier, and an append that locks the state row, inserts the events and stores the head. Create the state row if it is missing, so that a command-line process can record before the first web start
- [X] T015 [P] Write `services/audit/spool_test.go`: write and replay, original time and identifier with `late` set, no double recording, a planted or altered file is rejected, a stale claim is released, concurrent replays
- [X] T016 Implement `services/audit/spool.go` per R2 under `<APP_DATA_PATH>/audit-spool`, with a replay function and a callback for alerts, because `services/audit` cannot import the mailer
- [X] T017 Rewrite the write path in `services/audit/event.go` per R1 and R2. Mode off: after-commit, best effort. Mode on: queue and append in one before-commit hook; `after` actions fall back to the spool. Add `audit.Flush(ctx)`, and `audit.RecordBefore(ctx, ...) error` for `before` actions. A `transactional` action outside a transaction panics in tests and development builds. Test each mode, refusal, `Flush`, and that a rolled-back change leaves no event in `services/audit/event_test.go`

### Startup, alerts and shells

- [X] T018 [P] Create `services/audit/governance/notify.go`, `services/mailer/mail_audit.go` and templates in `templates/mail/audit/`: one function that mails every active site admin and adds a system notice, one that mails an organization's owners (R9). Keep the last known site admin addresses in memory, because the alert may be about an unavailable database
- [X] T019 Implement `services/audit/governance/mode.go` per R11: compare configuration with `audit_chain_state.enabled`, record `system:audit:compliance:enable`, `:disable` or `system:audit:key:change`, and create the `unprotected` segment for rows without a sequence number. Test first enablement, disabling, re-enabling, an interval with recording off, and a key change in `services/audit/governance/mode_test.go`
- [X] T020 Call T019 from `routers/init.go` after the database is ready and before requests are served, then start spool replay at startup and every 30 seconds with T018 as its alert callback
- [X] T021 Make the `delete_old_audit_events` task in `services/cron/tasks_extended.go` delete nothing while compliance mode is on, so that it cannot break the chain before T091 replaces it
- [X] T022 [P] Add the `/-/admin/audit` route group to `routers/web/web.go`, a tab bar in `templates/admin/audit/navbar.tmpl` and the **Audit** entry in `templates/admin/navbar.tmpl`. In compliance mode the existing log view is served there and `/-/admin/monitor/audit_logs` redirects to it, including `/export`. With the mode off, pages and navigation are unchanged (R12)
- [X] T023 [P] Add the `/admin/audit` and `/orgs/{org}/audit` groups to `routers/api/v1/api.go` with the checks of `contracts/api.md`: role, token permission, refusal of public-only tokens, and 404 when the mode is off. Leave room for the policy, hold and pending-change exception
- [X] T024 Extend `models/audit/audit_event_benchmark_test.go` and add `services/audit/event_benchmark_test.go` to compare a recorded change with the mode on and off, alone and with 20 parallel writers. Run it before moving call sites. If it exceeds the 10% limit of SC-011, stop and revisit R3

**Checkpoint**: Compliance mode can be switched on, events are chained and redacted, and the existing audit tests pass

---

## Phase 3: User Story 1 - Every privileged action leaves a complete, secret-free record (Priority: P1) 🎯 MVP

**Goal**: Every cataloged action on every route is recorded in the transaction that makes the change, with target, organization, and old and new values, and without secrets

**Independent Test**: Run every catalog action on each supported route with planted secrets. Each has its event and no planted value appears anywhere (quickstart section 1)

**How to move a call site**: Wrap the change and its `audit.Record` call in one `db.WithTx`, preferably in the service rather than the router. Pass `audit.Target` and `audit.Change` as listed under "Changed entries" in `contracts/event-catalog.md`. If the function also changes files or Git data, make all database writes first, call `audit.Flush`, then touch the filesystem (R1). Send notifications after commit. The caller must return the error, not success.

### Tests for User Story 1

- [X] T025 [US1] Create the harness in `tests/integration/audit_compliance_test.go`: enable the mode, a table of cases (action, route, planted values, expected actor, target, organization and changes), a hook that makes recording fail, and a search for planted values in the table, API output and captured log. Cases live in one file per area, named below, so that areas can proceed in parallel

### Accounts and authentication

- [X] T026 [P] [US1] Add account and authentication cases to `tests/integration/audit_compliance_user_test.go`, including token, Actions job and impersonated actors, sign-in success and failure, and one refusal case
- [X] T027 [P] [US1] Move the calls in `services/user/update.go`, `services/user/email.go` and `services/user/user.go` into their transactions with old and new values. `services/user/user.go` renames and deletes directories, so flush before that
- [X] T028 [P] [US1] Record `user:create` in the creating transaction in `routers/api/v1/admin/user.go`, `routers/web/admin/users.go`, `routers/web/auth/auth.go`, `routers/install/install.go`, `cmd/admin_user_create.go`, `services/auth/reverseproxy.go`, `services/auth/sspi.go` and `services/auth/source/{ldap/source_authenticate,ldap/source_sync,pam/source_authenticate,smtp/source_authenticate}.go`
- [X] T029 [P] [US1] Move access token and OAuth2 application, grant and revocation calls: `routers/api/v1/user/app.go`, `routers/api/v1/token/token.go`, `routers/web/user/setting/applications.go`, `routers/web/user/setting/oauth2_common.go`, `routers/web/auth/oauth2_provider.go`, `cmd/admin_user_generate_access_token.go`
- [X] T030 [P] [US1] Move key calls: `services/asymkey/ssh_key.go`, `services/asymkey/ssh_key_sync.go`, `routers/api/v1/user/key.go`, `routers/api/v1/user/gpg_key.go`, `routers/web/user/setting/keys.go`. Flush before `authorized_keys` is rewritten
- [X] T031 [P] [US1] Move second-factor and external-login calls: `routers/web/user/setting/security/{2fa,webauthn,security}.go`, `services/externalaccount/user.go`, `cmd/admin_user_disable_2fa.go`
- [X] T032 [US1] After T028, record sign-in success with `audit.RecordBefore` before the session is created, and refuse the sign-in if it fails: `handleSignInFull`, `autoSignIn` and `handleAccountActivation` in `routers/web/auth/auth.go`, `handleSignInNonInteractive` in `services/auth/auth.go` with its callers, and the session creation in `routers/web/auth/oauth.go`. Record sign-out in `HandleSignOut`
- [X] T033 [US1] After T032, record `user:authentication:fail` for existing accounts in the common password check in `services/auth/signin.go`, with the `reason` values of `contracts/event-catalog.md`, so web, API, basic authentication and Git over HTTP are covered. Do not record unknown names. Keep the `after` calls for second-factor failures and password resets in `services/auth/basic.go` and `routers/web/auth/{2fa,password,webauthn}.go`
- [X] T034 [US1] After T032, move the email and activation calls in `routers/web/auth/auth.go`, `routers/web/user/setting/account.go` and `routers/web/admin/emails.go`. Record impersonation start with `audit.RecordBefore` in `routers/web/admin/users.go` and `routers/api/v1/api.go`

### Organizations

- [X] T035 [P] [US1] Add organization cases to `tests/integration/audit_compliance_org_test.go`, with one refusal case
- [X] T036 [P] [US1] Move the calls in `services/org/org.go`, `services/org/team.go` and `services/org/user.go`. Add `organization:member:add` where a member joins, list every changed team field, and set the member as target. One event per affected user
- [X] T037 [P] [US1] Record organization creation in its transaction in `routers/web/org/org.go`, `routers/api/v1/org/org.go` and `routers/api/v1/admin/org.go`. Add `organization:settings:update` with old and new values to the edit functions in `routers/web/org/setting.go` and `routers/api/v1/org/org.go`, and to the Actions settings in `routers/web/shared/actions/{general,scoped_workflows}.go` for organization owners

### Repositories

- [X] T038 [P] [US1] Add repository cases to `tests/integration/audit_compliance_repo_test.go`: old and new visibility, a transfer between organizations with both organizations recorded, webhook and mirror addresses with planted tokens, and refusal cases for creation, transfer, renaming and webhooks that also check the files on disk
- [X] T039 [US1] Record creation in the transaction that marks the repository ready, and let the existing cleanup remove the repository if recording fails: `services/repository/create.go`, `services/repository/template.go`, `services/repository/fork.go`, `services/migrations/gitea_uploader.go`, `services/migrations/dump.go`, `services/task/migrate.go`, `routers/api/v1/repo/migrate.go`. Remove `CreateRepository`, `MigrateRepository` and `ForkRepository` from `services/audit/notifier.go`
- [X] T040 [US1] After T039, move transfer and rename events into `services/repository/transfer.go` and remove them from `services/audit/notifier.go`. In `transferOwnership`, move the statements that follow the directory rename ahead of it, then flush (R1). Only `repository:transfer:finish` sets the previous organization
- [X] T041 [US1] After T039, move deletion, visibility, archiving and conversion calls: `services/repository/{delete,check,repository,fork}.go`, `routers/api/v1/repo/repo.go`, `routers/web/repo/setting/setting.go`, `routers/private/hook_post_receive.go`. Add `repository:settings:update` for the other settings in the same files and in `routers/web/repo/setting/{actions,public_access}.go`.
- [X] T042 [US1] After T040, move the default branch event into `services/repository/branch.go`, flushing before Git is changed. Record tag removal as `after` where Git has already removed the tag, in `services/repository/push.go` and `services/release/release.go`. Remove both from `services/audit/notifier.go`
- [X] T043 [P] [US1] Move collaborator and team access calls with old and new access: `services/repository/collaboration.go`, `services/repository/repo_team.go`. Set the user or team as target
- [X] T044 [P] [US1] Move branch and tag protection calls, listing every changed field: `routers/api/v1/repo/branch.go`, `routers/api/v1/repo/tag.go`, `routers/web/repo/setting/protected_branch.go`, `routers/web/repo/setting/protected_tag.go`
- [X] T045 [US1] After T037, move webhook calls for all scopes, passing `webhook_id` and the changes other than the secret: `routers/api/v1/utils/hook.go`, `routers/api/v1/repo/hook.go`, `routers/api/v1/admin/hooks.go`, `routers/web/repo/setting/webhook.go`, `routers/web/org/setting.go`, `routers/web/user/setting/webhooks.go`, `routers/web/admin/hooks.go`
- [X] T046 [US1] After T041, move mirror calls and add `repository:mirror:push:update`: `services/mirror/mirror_pull.go`, `services/mirror/mirror_push.go`, `routers/api/v1/repo/mirror.go`, `routers/web/repo/setting/setting.go`. Flush before Git remotes are changed
- [X] T047 [P] [US1] Move deploy key calls: `services/asymkey/deploy_key.go`, `routers/api/v1/repo/key.go`, `routers/web/repo/setting/deploy_key.go`
- [X] T048 [US1] After T042, move project, wiki, release and review calls: `routers/api/v1/shared/project.go`, `routers/web/{org,repo}/projects.go`, `services/projects/workflow.go`, `services/wiki/wiki.go`, `services/release/release.go`, `routers/api/v1/repo/pull_review.go`. Non-privileged content events in the notifier stay there as `after`

### Packages and Actions

- [X] T049 [P] [US1] Add package and Actions cases to `tests/integration/audit_compliance_package_test.go` and `tests/integration/audit_compliance_actions_test.go`, with a planted secret and variable value, and one refusal case each
- [X] T050 [US1] After T042, record package publication, removal, linking and unlinking in their transactions: `services/packages/packages.go`, `services/packages/package_update.go`, `routers/api/packages/{conan/conan,debian/debian,rpm/rpm,npm/npm,container/manifest}.go`, `routers/web/user/package.go`. Add the scoped actions to `services/audit/scoped.go` and remove `PackageDelete` from `services/audit/notifier.go`
- [X] T051 [P] [US1] Move secret and variable calls with the item as target: `routers/api/v1/{org,repo,user}/action.go`, `routers/web/shared/secrets/secrets.go`, `services/actions/variables.go`
- [X] T052 [US1] After T050, move runner and registration token calls in `routers/api/v1/shared/runners.go`, `routers/web/shared/actions/runners.go` and `routers/private/actions.go`. Record `*:runner:add` in `Register` in `routers/api/actions/runner/runner.go`, with the Actions system user as actor and the runner as credential and target. Add the scoped action to `services/audit/scoped.go`
- [X] T053 [P] [US1] Move workflow enablement and dispatch calls in `services/actions/workflow.go`

### Administration

- [X] T054 [P] [US1] Add administration and command-line cases to `tests/integration/audit_compliance_admin_test.go`, including a forged `X-Forwarded-For` header from an untrusted address (FR-010)
- [X] T055 [P] [US1] Move authentication source and system setting calls with old and new values: `services/auth/source.go`, `routers/web/admin/config.go`. Record startup and shutdown as `after` in `cmd/web.go`
- [X] T056 [US1] After all moves, compare the privileged actions of FR-003 with the code by searching for state changes without a recording call, in `cmd/`, `routers/`, `services/` and `services/cron/`. Add what is missing, and list anything left out on purpose, with the reason, in `specs/001-audit-compliance-streaming/research.md` under R10
- [X] T057 [US1] Add the coverage check to `tests/integration/audit_compliance_test.go`: it fails for any catalog entry without a case. Entries of later stories are listed as pending and removed by those stories

**Checkpoint**: User Story 1 works on its own, and events can be read in the existing views

---

## Phase 4: User Story 3 - Prove the log was not altered (Priority: P1)

**Goal**: Site admins can verify the log and save checkpoints from the admin area, API and command line

**Independent Test**: Verify an untouched log, then alter, delete, insert, reorder and truncate rows. Each is reported with the first bad position (quickstart section 3)

### Tests for User Story 3

- [X] T058 [P] [US3] Write `services/audit/integrity/verify_test.go`: a table of every kind of tampering in quickstart section 3, recomputed MACs without the key, `unprotected` and `purged` segments, a forged segment, a lost key, a gap that a concurrent purge explains, and the precedence of results
- [X] T059 [P] [US3] Write `services/audit/integrity/checkpoint_test.go`: match, mismatch, truncation, a checkpoint inside a purged range, and a forged checkpoint
- [X] T060 [P] [US3] Write `cmd/admin_audit_test.go` for output, `--json` and exit codes 0, 1 and 2

### Implementation for User Story 3

- [X] T061 [P] [US3] Create `models/audit/verification.go` with the fields defined in `data-model.md`: `audit_verification.id`, `audit_verification.requested_by_id`, `audit_verification.requested_by_name`, `audit_verification.started_unix`, `audit_verification.finished_unix`, `audit_verification.status`, `audit_verification.from_seq`, `audit_verification.to_seq`, `audit_verification.checked_count`, `audit_verification.unprotected_count`, `audit_verification.purged_count`, `audit_verification.first_bad_seq`, `audit_verification.reason`, `audit_verification.checkpoint_seq` and `audit_verification.checkpoint_result`. Add its migration in `modelmigration/v29/` and register it in `modelmigration/migrations.go`
- [X] T062 [P] [US3] Implement `services/audit/integrity/checkpoint.go`: create, sign, parse and authenticate checkpoints in the format of `contracts/event-format.md`
- [X] T063 [US3] Implement `services/audit/integrity/verify.go` per R3, reading in batches with constant memory. It never changes the log (FR-056). While the state is not `enabled`, rows without a sequence number after the last `unprotected` range count as unprotected
- [X] T064 [US3] Add run handling in `services/audit/integrity/run.go`: one run at a time, `running` becomes `error` at startup from `routers/init.go`, `system:audit:verify` is recorded, and a failure notifies all site admins through T018
- [X] T065 [US3] Implement `cmd/admin_audit.go` with `verify` and `checkpoint` per `contracts/configuration-and-cli.md`, and register it in `cmd/admin.go`
- [X] T066 [US3] Add checkpoint and verification bodies to `modules/structs/audit.go`, handlers to `routers/api/v1/admin/audit.go`, routes to `routers/api/v1/api.go`, and Swagger registration in `routers/api/v1/swagger/audit.go` and `routers/api/v1/swagger/options.go`
- [X] T067 [US3] Add the **Integrity** tab: handlers in `routers/web/admin/audit.go`, `templates/admin/audit/integrity.tmpl` with verification (optional checkpoint upload), last result, purges and unprotected ranges listed apart from failures, and checkpoint download. Show a banner on all Admin → Audit pages after a failed verification
- [X] T068 [US3] Add verification and checkpoint cases, including refusal for other roles, to `tests/integration/audit_compliance_integrity_test.go`, and drop `system:audit:verify` from the pending list of T057

**Checkpoint**: Tampering is detected and reported on all three surfaces

---

## Phase 5: User Story 2 - Query and export only what I am authorized to see (Priority: P1)

**Goal**: Site admins query everything and organization owners query their organization, with stable paging and exports whose completeness can be checked

**Independent Test**: Seed two organizations, then query and export as every role with every filter and scope. No event leaks, none is skipped or repeated (quickstart section 2)

### Tests for User Story 2

- [X] T069 [P] [US2] Extend `models/audit/audit_event_test.go`: every filter, names at the time of the event, both organization columns merged in order, and paging both ways while rows are added and removed and while many share a timestamp
- [X] T070 [P] [US2] Write `services/audit/query_test.go`: scope only narrows, a changed or foreign cursor is refused, invalid values are errors, and organization results carry no `integrity`
- [X] T071 [P] [US2] Write `tests/integration/audit_compliance_query_test.go`: the matrix of role, route, scope and token permission (SC-003), the transfer scenario, identical refusals with and without data, and an export during writes with its end marker and its own event

### Implementation for User Story 2

- [X] T072 [US2] Add the keyset search to `models/audit/audit_event.go` per R6, with one indexed scan per organization column and a merge. Keep the existing offset search for the mode-off views
- [X] T073 [P] [US2] Produce the event shape of `contracts/event-format.md` in `services/audit/export.go`. Keep the existing output when the mode is off. `integrity` is included only for site scope. Redact legacy events on read and render their message again (FR-019)
- [X] T074 [US2] Implement `services/audit/query.go`: authorized scope from the caller, filter parsing and validation shared by web and API, and the encrypted cursor (R6)
- [X] T075 [US2] Add the streaming export to `services/audit/export.go`: batches from T074, `export_end` as last line, and `{system,organization}:audit:export` recorded with `audit.RecordBefore` before the first byte
- [X] T076 [US2] Add the event and action structs to `modules/structs/audit.go`, handlers for events, export and actions to `routers/api/v1/admin/audit.go` and `routers/api/v1/org/audit.go`, routes to `routers/api/v1/api.go`, and Swagger registration in `routers/api/v1/swagger/audit.go`. Follow the parameters, `Link` header and errors of `contracts/api.md`
- [X] T077 [US2] Use T074 for the compliance-mode views in `routers/web/shared/audit/audit.go` and `routers/web/admin/audit.go`, with filters for time range, target and scope, and *Newer* and *Older* links in `templates/shared/audit/list.tmpl` and `templates/admin/audit/list.tmpl`. Show old and new values, target and organization
- [X] T078 [US2] Add `/org/{org}/settings/audit` and its export in `routers/web/web.go` and `routers/web/org/setting/audit.go`, an **Audit** tab for owners in `templates/org/menu.tmpl`, and the entry in `templates/org/settings/navbar.tmpl`. `/org/{org}/settings/audit_logs` redirects there in compliance mode
- [X] T079 [US2] Show redacted events in the repository and user views, `routers/web/repo/setting/audit.go` and `routers/web/user/setting/audit.go`, with unchanged access rules (FR-029)
- [X] T080 [US2] Add `BenchmarkFindEvents` to `models/audit/audit_event_benchmark_test.go`, check the query plans on all four databases, and add an index only if one is missing. Drop the export entries from the pending list of T057

**Checkpoint**: All P1 stories work. This is the first version worth showing to customers

---

## Phase 6: User Story 5 - Control retention and place legal holds (Priority: P2)

**Goal**: Governed retention, legal holds, waiting periods, and purges that keep the chain verifiable

**Independent Test**: Seed events of different ages, apply overlapping policies and holds, purge at simulated dates and check exactly what remains (quickstart section 5)

### Tests for User Story 5

- [X] T081 [P] [US5] Write `models/audit/purge_test.go`: a property-style test comparing the purge query with a plain Go predicate over generated events, holds and ages (SC-008)
- [X] T082 [P] [US5] Write `services/audit/governance/policy_test.go` with a mocked clock: minimum age, default on first enablement, waiting period, replacement and cancellation of pending changes, a due change that counts while still `pending`, and lengthening that applies at once
- [X] T083 [P] [US5] Write `services/audit/governance/purge_test.go`: segments merge and split around holds, verification passes afterwards, an interrupted run resumes and records one event, and a hold placed between batches is respected

### Implementation for User Story 5

- [X] T084 [P] [US5] Create `models/audit/policy.go` for the policy and pending changes, with the fields and rules defined in `data-model.md`: `audit_policy.retention_days`, `audit_policy.extra_sensitive_fields`, `audit_policy.org_streaming_enabled`, `audit_policy.revision`, `audit_pending_change.id`, `audit_pending_change.kind`, `audit_pending_change.hold_id`, `audit_pending_change.retention_days`, `audit_pending_change.requested_by_id`, `audit_pending_change.requested_by_name`, `audit_pending_change.created_unix`, `audit_pending_change.effective_unix`, `audit_pending_change.status`, `audit_pending_change.canceled_by_id` and `audit_pending_change.canceled_by_name`
- [X] T085 [P] [US5] Create `models/audit/hold.go` with the fields and matching rules defined in `data-model.md`: `audit_hold.id`, `audit_hold.reason`, `audit_hold.org_id`, `audit_hold.org_name`, `audit_hold.user_id`, `audit_hold.user_name`, `audit_hold.from_unix`, `audit_hold.until_unix`, `audit_hold.created_by_id`, `audit_hold.created_by_name`, `audit_hold.created_unix` and `audit_hold.lifted_unix`
- [X] T086 [US5] After T085, create `models/audit/purge.go` with the batched purge query and the fields defined in `data-model.md`: `audit_purge.id`, `audit_purge.started_unix`, `audit_purge.finished_unix`, `audit_purge.retention_days`, `audit_purge.cutoff_unix`, `audit_purge.event_count`, `audit_purge.from_unix` and `audit_purge.to_unix`
- [X] T087 [US5] Add one migration for the four tables of T084, T085 and T086 in `modelmigration/v29/`, registered in `modelmigration/migrations.go`
- [X] T088 [US5] Implement `services/audit/governance/policy.go`: effective policy, changes with their waiting period, and cancellation by any site admin. Each is recorded and notified. Store the default policy on first enablement in `services/audit/governance/mode.go` (R8)
- [X] T089 [US5] Implement `services/audit/governance/hold.go`: place, list and request a lift. Holds cannot be edited, and their events are always system events
- [X] T090 [US5] Implement `services/audit/governance/purge.go` per R8: lock policy, then chain; read holds under the lock; delete 1,000 events with their segments per transaction; finish an interrupted run first; record applied pending changes and one `system:audit:purge` per run
- [X] T091 [US5] Call T090 from `delete_old_audit_events` in `services/cron/tasks_extended.go`, replacing T021. Once a policy exists, register the task even when recording is off, and ignore `OLDER_THAN` and `RETENTION_DAYS` with a startup warning if set. Without a policy the task behaves as today. Remove other callers of `DeleteOldEvents` if any
- [X] T092 [US5] Pass `audit_policy.extra_sensitive_fields` to T011 from `services/audit/event.go` and the read path in `services/audit/export.go`. Keep the last known list for when the database is unavailable. Built-in names cannot be removed (FR-018)
- [X] T093 [US5] Hide events older than the effective retention age from organization, repository and user queries and exports in `services/audit/query.go`, so that a hold cannot be inferred (R6)
- [X] T094 [US5] Add the policy, hold and pending-change bodies to `modules/structs/audit.go`, handlers to `routers/api/v1/admin/audit.go`, routes to `routers/api/v1/api.go`, and Swagger registration in `routers/api/v1/swagger/{audit,options}.go`. The three GET routes stay readable with the mode off when data exists
- [X] T095 [US5] Add the **Retention and holds** and **Settings** tabs: handlers in `routers/web/admin/audit.go`, routes in `routers/web/web.go`, `templates/admin/audit/retention.tmpl` and `templates/admin/audit/settings.tmpl`. Show pending changes with their effective time and a cancel button on all Admin → Audit pages
- [X] T096 [US5] Write `tests/integration/audit_compliance_retention_test.go`: API and web permissions, refusal below the minimum, a manual run from the cron page respecting holds, holds that stay hidden from affected users and owners, and holds that still protect events with the mode off. Drop the policy, hold, pending and purge entries from the pending list of T057
- [X] T097 [US5] Document the new settings in `custom/conf/app.example.ini`, using the text in `contracts/configuration-and-cli.md`, and update the comment of `[cron.delete_old_audit_events]`

**Checkpoint**: Plan steps 1 to 5 are done. They form a coherent release for the February 2027 feature freeze

---

## Phase 7: User Story 4 - Stream events to our SIEM reliably (Priority: P2)

**Goal**: One site destination over HTTPS or TLS syslog that survives outages and never reaches a forbidden address

**Independent Test**: Use a local receiver of each type, interrupt it, restart Gitea and confirm that every event arrives. Forbidden destinations see no connection (quickstart section 4)

### Tests for User Story 4

- [X] T098 [P] [US4] Write `services/audit/stream/sender_test.go` with local TLS receivers for HTTPS and syslog: format, framing and escaping, batch limits, no redirects, an untrusted certificate, a timeout, error categories without response content, and forbidden addresses checked with a listener that must see no connection (SC-007)
- [X] T099 [P] [US4] Write `services/audit/stream/worker_test.go` with a fake sender and clock: cursor moves only after success, resend with the same identifiers, back-off, isolation of a rejected event, resend of the last syslog batch after a reconnect, restart, draining with its 24-hour limit, gaps, and one health event per change

### Implementation for User Story 4

- [X] T100 [US4] Create `models/audit/stream.go` and its migration in `modelmigration/v29/`, registered in `modelmigration/migrations.go`. Fields, states and rules are defined in `data-model.md`: `audit_stream.id`, `audit_stream.org_id`, `audit_stream.org_name`, `audit_stream.type`, `audit_stream.address`, `audit_stream.credential_encrypted`, `audit_stream.status`, `audit_stream.start_seq`, `audit_stream.cursor_seq`, `audit_stream.end_seq`, `audit_stream.drain_until_unix`, `audit_stream.healthy`, `audit_stream.failure_count`, `audit_stream.last_success_unix`, `audit_stream.last_failure_unix`, `audit_stream.last_error`, `audit_stream.next_attempt_unix`, `audit_stream.gap_count`, `audit_stream.gap_from_unix`, `audit_stream.gap_to_unix`, `audit_stream.created_unix` and `audit_stream.updated_unix`
- [X] T101 [P] [US4] Implement `services/audit/stream/https.go` per R7 and the HTTPS section of `contracts/event-format.md`, using `egress.NewSecurityPolicy`
- [X] T102 [P] [US4] Implement `services/audit/stream/syslog.go`: RFC 5424, octet-counted framing, TLS 1.2 or later with host-name verification, optional client certificate, dialed through the same policy
- [X] T103 [US4] Implement `services/audit/stream/config.go`: validate, save, disable, remove and test a destination. Encrypt the credential and clear it when type, host or port changes without a new one. A new address drains the old row up to the event describing the change and starts the new row there. Record the change and notify all site admins
- [X] T104 [US4] Implement `services/audit/stream/worker.go` per R7: one worker per destination under `globallock.TryLock`, after-commit wake-up plus a 5-second poll, batching, retry and splitting. Policy changes apply to existing destinations
- [X] T105 [US4] Implement `services/audit/stream/health.go`: a probe every 5 minutes when idle, using a checkpoint from T062 for the site stream, a change after three failures or one success, `healthy`, `unhealthy` and `gap` events, and notification of site admins
- [X] T106 [US4] Start and stop the workers with the web process in `routers/init.go`, using the graceful manager
- [X] T107 [US4] Count undelivered events removed by a purge as a gap per destination in `services/audit/governance/purge.go`, through a function in `models/audit/stream.go`
- [X] T108 [US4] Add stream bodies to `modules/structs/audit.go`, the site stream and test handlers to `routers/api/v1/admin/audit.go`, routes to `routers/api/v1/api.go`, and Swagger registration in `routers/api/v1/swagger/{audit,options}.go`. The credential is never returned
- [X] T109 [US4] Add the **Streaming** tab: handlers in `routers/web/admin/audit.go`, `templates/admin/audit/streaming.tmpl` and a shared form and status block in `templates/shared/audit/stream.tmpl`, with test button, health, backlog and gap. Show a banner while the site stream is unhealthy
- [X] T110 [US4] Write `tests/integration/audit_compliance_stream_test.go`: configure, test, deliver, change address, credential shown only as set, planted secrets absent from delivered events, and user actions that stay fast with an unreachable destination. Drop the site stream entries from the pending list of T057

**Checkpoint**: The site stream delivers every event at least once

---

## Phase 8: User Story 6 - Send my organization's events to our own SIEM (Priority: P3)

**Goal**: Organization owners configure one destination that receives only their organization's events

**Independent Test**: One site and two organization receivers each get exactly their own events, and stopping one does not affect the others (quickstart section 6)

### Tests for User Story 6

- [X] T111 [P] [US6] Write `tests/integration/audit_compliance_org_stream_test.go`: three receivers, one stopped; transfer between organizations; no `integrity`, checkpoint or hold events; the same error for a denied and a closed address; streaming disabled by a site admin; a deleted organization whose pending events still arrive

### Implementation for User Story 6

- [X] T112 [US6] Read organization events by `(org_id, seq)` and `(prev_org_id, seq)` in `models/audit/stream.go`, and use them in `services/audit/stream/worker.go` with the organization event shape. Probe with a `probe` record in `services/audit/stream/health.go`, and notify the owners through T018
- [X] T113 [US6] Extend `services/audit/stream/config.go`: organization destinations, errors collapsed to `unreachable` for owners (R7), the instance-wide switch `audit_policy.org_streaming_enabled` that drains existing streams, and no automatic restart when it is turned on again
- [X] T114 [US6] Drain the stream when an organization is deleted, from `services/org/org.go`, through a callback if a direct import would create a cycle
- [X] T115 [US6] Add the organization stream and test handlers to `routers/api/v1/org/audit.go`, the list and disable handlers for `org-streams` to `routers/api/v1/admin/audit.go`, routes to `routers/api/v1/api.go`, and Swagger comments
- [X] T116 [US6] Add `/org/{org}/settings/audit/streaming` in `routers/web/web.go`, `routers/web/org/setting/audit.go` and `templates/org/settings/audit_streaming.tmpl`, reusing `templates/shared/audit/stream.tmpl`. When disabled, show a message instead of the form
- [X] T117 [US6] List organization destinations with a disable button, and the instance-wide switch, in `templates/admin/audit/streaming.tmpl` and `routers/web/admin/audit.go`. Drop the organization stream entries from the pending list of T057

**Checkpoint**: Site and organization streams work independently

---

## Phase 9: User Story 7 - Focus on human activity without losing automation (Priority: P3)

**Goal**: Service accounts are labeled and can be filtered out, and nothing goes unrecorded

**Independent Test**: Mark an account, act with it, and compare the filtered view, the unfiltered view and the stream (quickstart section 6)

### Tests for User Story 7

- [X] T118 [P] [US7] Write `tests/integration/audit_compliance_service_account_test.go`: label at the time of the event, `include`, `exclude` and `only`, filter off by default, only site admins can mark, and the event present in the stream

### Implementation for User Story 7

- [X] T119 [US7] Add the column defined as `user.is_service_account` in `data-model.md` to `models/user/user.go`, with a migration in `modelmigration/v29/` registered in `modelmigration/migrations.go`
- [X] T120 [US7] Add a function to `services/user/update.go` that marks or unmarks an account and records `user:serviceaccount:update` in the same transaction. Copy the actor's status into the event in `services/audit/event.go`
- [X] T121 [US7] Add the `service_accounts` filter to `models/audit/audit_event.go` and `services/audit/query.go`, for API, web and export
- [X] T122 [P] [US7] Add `PUT` and `DELETE /admin/users/{username}/service-account` to `routers/api/v1/admin/user.go` and `routers/api/v1/api.go`, with Swagger comments
- [X] T123 [US7] Add the checkbox to `templates/admin/user/edit.tmpl` and `routers/web/admin/users.go`. Add the label, the filter and a visible note while it is active to `templates/shared/audit/list.tmpl` and `routers/web/shared/audit/audit.go`. Drop the entry from the pending list of T057, which must now be empty

**Checkpoint**: All user stories are complete

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T124 [P] Write `tests/e2e/audit.test.ts`: a site admin configures a destination, places a hold and runs a verification, and an owner filters and exports the organization log
- [X] T125 [P] Prepare the documentation (FR-060) for a companion pull request in the separate documentation repository, https://gitea.com/gitea/docs, which is not part of this checkout. Cover configuration and key backup, event catalog and format, delivery and duplicates, syslog limits, retention and holds, verification, restoring a backup, recovery when recording fails, and the limits of tamper evidence. Do not add a page to this repository's `docs/`
- [X] T126 Extend the planted-secret search in `tests/integration/audit_compliance_test.go` to exports and streams of both scopes for all credential types, and to legacy events (SC-002)
- [X] T127 Run `make test-integration` for the audit tests on SQLite, PostgreSQL, MySQL and MSSQL as described in `docs/testing.md`, and `make test-migration`. Fix differences in locking and text handling
- [X] T128 Measure the limits under "Performance" in `specs/001-audit-compliance-streaming/quickstart.md` on all databases, with 10 million events, an export of 1 million and an unreachable destination, and record the results in that file
- [X] T129 Run every scenario in `specs/001-audit-compliance-streaming/quickstart.md` by hand, including section 7 with the mode off, and time the setup of a destination (SC-012)
- [X] T130 Review the change for the security findings SC-013 names: completeness, confidentiality, scope and integrity. Check `services/audit/`, `routers/api/v1/{admin,org}/audit.go` and `routers/web/{admin,org/setting}/audit.go`, and that no route or command edits, inserts or deletes events (FR-055)
- [X] T131 Run `make fmt`, `make lint-go`, `make lint-templates`, `make generate-swagger` and `make swagger-validate`, and commit the generated files in `templates/swagger/`

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup -> Foundational -> US1
                      -> US3 --+
                      -> US2 --+-> US5 -> US4 -> US6
                           |
                           +-> US7
Polish: after the stories to be released
```

| Story | Needs | Reason |
|-------|-------|--------|
| US1 | Foundational | |
| US3 | Foundational | Works on any chained events; full value once US1 is done |
| US2 | Foundational | As above |
| US5 | US3, US2 | Purges must still verify; expired events are hidden in queries |
| US4 | US3, US2, US5 | Checkpoints; event shape; gaps from purges |
| US6 | US4, US2 | Extends the stream; same organization scope as queries |
| US7 | US2 | Adds a filter. Its stream check needs US4 |

US6 also needs the policy switch from US5, which US4 already requires.

### Within Phase 2

- T004 and T006 come first, then T007, T008 and T009.
- T011 needs T006. T012 needs T007 and T011. T014 needs T008 and T007. T016 needs T014. T017 needs all of them.
- T019 needs T017. T020 needs T019, T016 and T018. T024 needs T017.

### Within each story

- Write the tests first and see them fail, then models, services, routes and pages.
- In US1, T025 comes first. Each area then runs its cases against its own moves. T056 and T057 come last.
- `routers/web/web.go`, `routers/api/v1/api.go`, `modules/structs/audit.go`, `options/locale/locale_en-US.json` and the generated Swagger files are shared. Tasks that edit them are not marked [P] within a story, and parallel stories must expect small merge conflicts there.

---

## Parallel Examples

### Foundational

```text
T003 models/db/context_test.go
T005 models/audit/action_test.go
T010 services/audit/redact_test.go
T013 services/audit/chain_test.go
T015 services/audit/spool_test.go
```

### User Story 1

```text
After T025, one person per area:
Accounts:       T026, T027, T028, T029, T030, T031, then T032, T033, T034
Organizations:  T035, T036, T037
Repositories:   T038, T043, T044, T047, and in order T039, T040, T042
Actions:        T049, T051, T053
Administration: T054, T055
```

### Other stories

```text
US3: T058, T059, T060 together, then T061 and T062
US2: T069, T070, T071 together, then T072 and T073
US5: T081, T082, T083 together, then T084 and T085
US4: T098, T099 together, then T101 and T102 after T100
US6 and US7 can run side by side once US4 is done
```

---

## Implementation Strategy

### MVP: User Story 1

1. Complete Setup and Foundational. Stop at T024 if the cost is too high.
2. Complete User Story 1, area by area. Each area can be merged alone.
3. **Validate** with quickstart section 1 and the unmodified audit tests with the mode off.

The MVP is a complete, redacted and chained record, readable in the existing views. It is not a release yet: verification and governed cleanup are missing, so the settings stay undocumented until T097.

### Incremental Delivery

| Increment | Adds | Usable for |
|-----------|------|------------|
| US1 | Complete record | Internal validation |
| US3, US2 | Verification, query, export | Design partners |
| US5 | Retention and holds | First release, before the 5 February 2027 freeze |
| US4 | Site streaming | SIEM customers |
| US6, US7 | Organization streams, service accounts | Larger instances |

---

## Decisions Made While Generating Tasks

Nobody was available to confirm these. None changes the specification.

1. **Tests are included**, because the plan's Test Strategy requires them.
2. **Startup detection of mode changes and the alert mails move to Foundational** (T019, T018). The plan has them in step 5, but the first chained event, FR-011 and FR-056 need them earlier.
3. **The existing cleanup pauses in compliance mode until US5** (T021), so that the chain is not broken in between.
4. **A missing chain state row is created on first use**, not only by the web process. Otherwise `gitea admin user create` would be refused before the first web start. Only the web process records enabling and disabling.
5. **Integration tests are split into one file per area**, instead of the single file in the plan, so that areas can be worked on in parallel.
6. **Each story adds its own migration**, so that stories can be merged separately.
7. **The runner-registration event names the Actions system user as actor** and the runner as credential, because no user is signed in at that point.
8. **Removing a tag is recorded as `after`**, because Git has already removed it when Gitea learns of it.
