---

description: "Task list for Alert Response Actions"
---

# Tasks: Alert Response Actions ("Fix it from the alert")

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Technical Context → Testing, Constitution Check) and research R17 require tests for new functionality, so every story has test tasks. They are written together with the code they cover, not before it.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `pkg/services/ngalert/responseactions/` (new package tree), handlers in `pkg/services/ngalert/api/`, other paths as listed in plan.md → Project Structure.
- **Frontend**: `public/app/features/alerting/unified/`. Read `public/app/features/alerting/unified/AGENTS.md` and use the `frontend-testing-strategy` skill before writing frontend code or tests.
- **Short names used below**: `RA/` = `pkg/services/ngalert/responseactions/`, `UA/` = `public/app/features/alerting/unified/`, `DOCS/` = `specs/001-alert-response-actions/`.
- **Field citations**: `data-model.md → Entity.field` points at the field's row in `DOCS/data-model.md`, where *Entity* is the section name there (Action, Attachment, Episode, Run, Approval decision, Acknowledgement, Response link use, Org response settings, Execution counter). That row is the only definition of the field's type, allowed values and limits; tasks do not repeat them.
- **Research citations**: `R<n>` is the section of `DOCS/research.md`.

## Rules that apply to every task

- All code stays behind the feature toggle `alertingResponseActions` and the operator setting `enabled` (`DOCS/contracts/permissions-and-config.md`).
- Backend and frontend changes go in separate pull requests (AGENTS.md). Tasks under `pkg/`, `conf/`, `emails/` and `apps/` are backend; tasks under `public/` are frontend. Do not run `git push` without human approval.
- Go tests use `testing/synctest` for anything time-based; tests that need the database matrix are named `TestIntegration*` with the short-mode guard.
- Every SQL query filters on `org_id` and uses bound parameters only.
- Secure header values, request and response bodies and link tokens are never logged, returned or put in metric labels.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The switch and the settings everything else reads

- [X] T001 Register the feature toggle `alertingResponseActions` (public preview, off by default, alerting squad) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` so the generated Go, TypeScript and docs files are updated
- [X] T002 [P] Add the `[unified_alerting.response_actions]` section with every key and default from `DOCS/contracts/permissions-and-config.md` → Operator settings to `conf/defaults.ini` and `conf/sample.ini`, parse it into a `ResponseActions` settings struct in `pkg/setting/setting_unified_alerting.go` (destination lists parsed into host patterns and CIDR ranges, invalid entries are a startup error), and cover defaults and overrides in `pkg/setting/setting_unified_alerting_test.go`
- [X] T003 [P] Add `isResponseActionsEnabled()` reading `config.featureToggles.alertingResponseActions` to `public/app/features/alerting/unified/featureToggles.ts`, with a case in `public/app/features/alerting/unified/featureToggles.test.ts` (depends on T001 for the generated toggle type)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, permissions, the action library and its API, which every story uses (plan.md → Delivery increments, 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create `pkg/services/ngalert/responseactions/models.go` with the domain types Action, Attachment, Episode, Run, Decision, Acknowledgement, LinkUse, OrgSettings, their typed constants and the package's errors (`errutil` bases with message IDs). Take the allowed values from data-model.md → `Action.type`, `Action.inputs`, `Action.settings`, `Attachment.mode`, `Episode.state`, `Episode.close_reason`, `Run.phase`, `Run.trigger`, `Run.requester_kind`, `Run.state`, `Run.error_reason`, `Approval decision.decision`, `Approval decision.source`, `Acknowledgement.actor_kind`, `Response link use.operation`; include the fixed limits listed under "Limits that are fixed in code" in `DOCS/contracts/permissions-and-config.md` as constants in one place
- [X] T005 Create `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` with an `AddResponseActionsMigration` function that creates table `alert_response_action` with columns and unique indexes exactly as data-model.md → `Action.id`, `Action.org_id`, `Action.uid`, `Action.name`, `Action.description`, `Action.type`, `Action.inputs`, `Action.settings`, `Action.allowed_hosts`, `Action.secure_headers`, `Action.requires_approval`, `Action.quorum`, `Action.approval_receiver`, `Action.version`, `Action.created_by`, `Action.updated_by`, `Action.created`, `Action.updated`; table `alert_response_settings` per data-model.md → `Org response settings.org_id`, `Org response settings.links_enabled`, `Org response settings.link_key_id`, `Org response settings.link_keys`, `Org response settings.updated_by`, `Org response settings.updated`; and table `alert_response_rate` per data-model.md → `Execution counter.org_id`, `Execution counter.window_start`, `Execution counter.count`
- [X] T006 In `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` add table `alert_response_episode` per data-model.md → `Episode.org_id`, `Episode.rule_uid`, `Episode.instance_fingerprint`, `Episode.seq`, `Episode.state`, `Episode.fired_at`, `Episode.closed_at`, `Episode.close_reason`; table `alert_response_action_run` with every index in the Run section's **Indexes** line and columns per data-model.md → `Run.id`, `Run.org_id`, `Run.uid`, `Run.action_uid`, `Run.action_version`, `Run.action_name`, `Run.action_type`, `Run.rule_uid`, `Run.rule_title`, `Run.folder_uid`, `Run.attachment_uid`, `Run.attachment_hash`, `Run.instance_fingerprint`, `Run.instance_labels`, `Run.episode_seq`, `Run.phase`, `Run.trigger`, `Run.dry_run`, `Run.requester_kind`, `Run.requester_uid`, `Run.state`, `Run.quorum`, `Run.request`, `Run.response_status`, `Run.response_headers`, `Run.response_body`, `Run.attempts`, `Run.error`, `Run.error_reason`, `Run.instance_resolved`, `Run.dedup_key`, `Run.created`, `Run.expires_at`, `Run.started_at`, `Run.finished_at`, `Run.duration_ms`, `Run.claimed_by`, `Run.lease_until`, `Run.next_attempt_at`; and table `alert_response_action_decision` per data-model.md → `Approval decision.org_id`, `Approval decision.run_uid`, `Approval decision.user_uid`, `Approval decision.user_login`, `Approval decision.decision`, `Approval decision.source`, `Approval decision.created`
- [X] T007 In `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` add table `alert_response_ack` per data-model.md → `Acknowledgement.org_id`, `Acknowledgement.uid`, `Acknowledgement.rule_uid`, `Acknowledgement.instance_fingerprint`, `Acknowledgement.instance_labels`, `Acknowledgement.actor_kind`, `Acknowledgement.actor_uid`, `Acknowledgement.declared_name`, `Acknowledgement.link_id`, `Acknowledgement.created`; table `alert_response_link_use` per data-model.md → `Response link use.org_id`, `Response link use.link_id`, `Response link use.operation`, `Response link use.silence_id`, `Response link use.ack_uid`, `Response link use.created`, `Response link use.expires_at`; add the nullable text column `response_actions` to `alert_rule` and `alert_rule_version` the way `rule_notification_settings_mig.go` adds its column; then call `ualert.AddResponseActionsMigration(mg)` at the end of the alerting block in `pkg/services/sqlstore/migrations/migrations.go`
- [X] T008 [P] Add the four action constants from R13 to `pkg/services/accesscontrol/models.go`, and declare the four fixed roles with the basic-role grants in `DOCS/contracts/permissions-and-config.md` → Permissions in `pkg/services/ngalert/accesscontrol/roles.go` (do not add them to the existing `fixed:alerting:writer` role); extend `pkg/services/ngalert/accesscontrol/roles_test.go`
- [X] T009 [P] Create `pkg/services/ngalert/metrics/response_actions.go` with the four collectors and exact names and labels from `DOCS/contracts/permissions-and-config.md` → Metrics, registered once through the `NGAlert` metrics struct in `pkg/services/ngalert/metrics/ngalert.go`; read `contribute/backend/instrumentation.md` first
- [X] T010 Create `pkg/services/ngalert/responseactions/store/actions.go`: list, get, insert, update and delete of actions with the optimistic check on data-model.md → `Action.version` (stale version is a conflict error), UID generation when absent, and uniqueness errors for data-model.md → `Action.uid` and `Action.name` mapped to a conflict error; add `TestIntegrationResponseActionStore` in `pkg/services/ngalert/responseactions/store/actions_test.go` (with `main_test.go` for the package) covering org isolation and the version check
- [X] T011 Create `pkg/services/ngalert/responseactions/service.go` with library create, read, update and delete on top of T010: validation of data-model.md → `Action.name`, `Action.type`, `Action.inputs`, `Action.settings` (the `http` settings only in this task), `Action.allowed_hosts`, `Action.requires_approval`, `Action.quorum`, `Action.approval_receiver`; encryption of data-model.md → `Action.secure_headers` with the secrets service as R9 describes (follow `pkg/services/ngalert/notifier/crypto.go`); the update semantics for omitted and empty secure headers in `DOCS/contracts/http-api.md` → Action; and the rule that changing `url` or `allowedHosts` needs every secure value again (FR-009). Template parsing is delegated to an interface that US1 implements (T022). Unit tests in `pkg/services/ngalert/responseactions/service_test.go` assert that no returned Action carries a secure value
- [X] T012 [P] Create `pkg/services/ngalert/api/tooling/definitions/response_actions.go` with the swagger route annotations and the models Action, ActionInput, TestRequest, Run, RunList, StartRunRequest, DecisionRequest, DecisionResult, Acknowledgement and OrgSettings exactly as in `DOCS/contracts/http-api.md` (`secureHeaders` write-only, `secureFields` read-only), then regenerate the API with `make -C pkg/services/ngalert/api/tooling` as its README describes so `pkg/services/ngalert/api/generated_base_api_response_actions.go` and the spec files are produced
- [X] T013 Create `pkg/services/ngalert/api/api_response_actions.go` with the handlers for `GET/POST /actions` and `GET/PUT/DELETE /actions/{uid}`, register them in `pkg/services/ngalert/api/api.go`, and add their permissions to `pkg/services/ngalert/api/authorization.go` per `DOCS/contracts/http-api.md` → Actions; every route answers `404` when the toggle or the `enabled` setting is off, and a UID from another org answers `404` (depends on T011, T012)
- [X] T014 Construct the response-actions store and service and pass them to the API in `pkg/services/ngalert/ngalert.go`; run `make gen-go` if any Wire provider set changed
- [X] T015 Create `pkg/tests/api/alerting/api_response_actions_test.go` with `TestIntegrationResponseActionsLibrary`: create, read, update with a stale version (`409`), secure header never returned by any read or list, `400` when `url` changes without the secure values, Viewer can read but not write, another org gets `404`, toggle off gives `404`
- [X] T016 [P] Create `public/app/features/alerting/unified/api/responseActionsApi.ts`: an RTK Query slice injected into `alertingApi` with the TypeScript types for Action, Attachment, Run, Decision, Acknowledgement and OrgSettings from `DOCS/contracts/http-api.md` and `DOCS/contracts/rule-attachments.md`, and the endpoints for the action library (list, get, create, update, delete) with cache tags
- [X] T017 [P] Create MSW handlers and an in-memory fixture for the action library in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts` and register them in `public/app/features/alerting/unified/mocks/server/all-handlers.ts`
- [X] T018 [P] Add the **Response actions** entry under Alerting, shown only when the toggle is on and the user holds `alert.response-actions:read`, in `pkg/services/navtree/navtreeimpl/navtree.go`

**Checkpoint**: Foundation ready - the library API works end to end and user story implementation can begin

---

## Phase 3: User Story 1 - Run a fix automatically when an alert fires (Priority: P1) 🎯 MVP

**Goal**: An HTTP action can be created, tested, attached to a rule in Automatic mode, and runs exactly once per alert instance per firing episode on any number of replicas, with the run recorded.

**Independent Test**: `DOCS/quickstart.md` Scenarios 1 and 2 — one request at the receiver however long the rule fires; alert data cannot redirect the request.

### Executor (backend)

- [X] T019 [P] [US1] Create `pkg/services/ngalert/responseactions/executor/template.go` as R7 specifies: `text/template` with the Alertmanager function set, the template data listed in `DOCS/contracts/http-api.md` → Template data, an escaping step appended to every output node chosen by field (address, header, body by `bodyFormat`), the dedicated type for `.ExternalURL`, the post-render address checks, and a `Validate` function that reports unknown functions and fields. It must satisfy the template-parsing interface from T011
- [X] T020 [P] [US1] Create `pkg/services/ngalert/responseactions/executor/template_test.go` with table tests for each field kind (path traversal and `.`/`..` outputs, added query, user-info, CR/LF/NUL in headers, JSON breaking values, values passed through functions such as `b64dec`, missing labels render empty) and a Go fuzz test `FuzzAddressEscaping` asserting that scheme, host, port, path segment count and query keys never change with the label value (FR-004, acceptance scenario 6)
- [X] T021 [P] [US1] Create `pkg/services/ngalert/responseactions/executor/httpclient.go` as R8 specifies: dialer `Control` hook checking the connected IP (always-refused ranges including IPv4-mapped forms, operator allow and deny lists and `allow_private_networks` from T002), no proxy, allowed-host match for templated hosts (data-model.md → `Action.allowed_hosts`), `CheckRedirect` with the redirect limit, per-hop checks, removal of secure headers when scheme, host or port differs and refusal of `https`→`http`, per-request timeout, and a body reader capped at the kept size with a truncated flag. The address guard is a constructor argument; there is no option that disables the loopback rule
- [X] T022 [P] [US1] Create `pkg/services/ngalert/responseactions/executor/httpclient_test.go` covering loopback, `169.254.169.254`, `fe80::/10`, IPv4-mapped loopback, a host name resolving to a refused address, deny and allow lists, private ranges on and off, redirect to another host without the secure header, the fourth redirect refused, timeout (with `testing/synctest`) and truncation at the kept size
- [X] T023 [P] [US1] Create `pkg/services/ngalert/responseactions/executor/redact.go` and `redact_test.go` as R9 specifies: replace secure header values with `[REDACTED]` in the request that is stored, hide the listed credential-carrying response headers, and scan the kept body, headers and error text for each secure value in plain, base64 and URL-encoded form
- [X] T024 [US1] Create `pkg/services/ngalert/responseactions/executor/http.go` and `http_test.go`: render an `http` action for one alert instance (T019), produce the redacted request for the record (T023), add the decrypted secure headers only at send time, send through T021, judge the answer against `acceptedStatusCodes`, and return status, headers, body, duration and a classified error using the values of data-model.md → `Run.error_reason`; a destination refusal or template error sends nothing

### Attachments on rules (backend)

- [X] T025 [US1] Add the `ResponseActions []ResponseActionAttachment` field to `AlertRule` (and its version, copy, diff-ignore and fingerprint helpers) in `pkg/services/ngalert/models/alert_rule.go` with fields per data-model.md → `Attachment.uid`, `Attachment.actionUID`, `Attachment.mode`, `Attachment.runOnResolve`, `Attachment.inputs`, `Attachment.updatedBy`, `Attachment.updated`; update the generators in `pkg/services/ngalert/models/testing.go` and tests in `pkg/services/ngalert/models/alert_rule_test.go`
- [X] T026 [US1] Persist the field as the JSON column `response_actions` on both tables following `notification_settings`: `pkg/services/ngalert/store/rules/models.go`, `pkg/services/ngalert/store/rules/compat.go` and the insert, update and version paths in `pkg/services/ngalert/store/rules/alert_rule.go`; extend `pkg/services/ngalert/store/rules/compat_test.go` for the round trip
- [X] T027 [US1] Create `pkg/services/ngalert/responseactions/attachments.go` and `attachments_test.go`: the validator of `DOCS/contracts/rule-attachments.md` → Validation (every row of the table, including the feature-off rule and the checks of data-model.md → `Attachment.actionUID`, `Attachment.mode`, `Attachment.inputs`), server-side generation of data-model.md → `Attachment.uid`, and setting data-model.md → `Attachment.updatedBy` and `Attachment.updated` only when an attachment's content changed, ignoring client values
- [X] T028 [US1] Inject the validator from T027 into the rule store so it runs on every insert and update (R14): add the hook interface and call sites in `pkg/services/ngalert/store/rules/alert_rule.go`, wire it in `pkg/services/ngalert/ngalert.go`, and add the "rules that attach action X" query (LIKE then post-filter, as done for `notification_settings`) in the same store file with a test in `pkg/services/ngalert/store/rules/alert_rule_test.go`
- [X] T029 [US1] Use the in-use query in `pkg/services/ngalert/responseactions/service.go`: refuse delete with a `409` naming the number of rules (FR-025) and fill `attachedRuleCount` and `lastRun` on returned actions; extend `service_test.go`
- [X] T030 [P] [US1] Expose attachments on the ruler API: add `response_actions` to the Grafana rule models in `pkg/services/ngalert/api/tooling/definitions/cortex-ruler.go`, convert both ways in `pkg/services/ngalert/api/compat/compat.go`, keep stored attachments when the field is omitted on update, and require `alert.response-actions:read` in `pkg/services/ngalert/api/api_ruler.go` only when attachments are added, changed or removed (`DOCS/contracts/rule-attachments.md` → Permissions); tests in `pkg/services/ngalert/api/api_ruler_test.go`
- [X] T031 [P] [US1] Expose attachments on the provisioning API and in exports: `responseActions` on the rule and export models in `pkg/services/ngalert/api/tooling/definitions/provisioning_alert_rules.go`, conversions in `pkg/services/ngalert/api/compat/compat.go` and `pkg/services/ngalert/api/api_provisioning.go`, the HCL block in `pkg/services/ngalert/api/hcl/hcl.go`, and the same permission rule as T030 in `pkg/services/ngalert/provisioning/alert_rules.go`; extend `pkg/services/ngalert/api/api_ruler_export_test.go` and its `test-data` fixtures (coordinate with T030 on `compat.go`; do them in sequence if one person holds both)
- [X] T032 [P] [US1] Add `responseActions` to file provisioning in `pkg/services/provisioning/alerting/rules_types.go` (parse and map to the model; validation errors surface as provisioning errors) with cases in `pkg/services/provisioning/alerting/rules_types_test.go`
- [X] T033 [P] [US1] Add `responseActions` to the alert rule kind in `apps/alerting/rules/kinds/alertRule.cue`, run `make gen-apps`, and map it in `pkg/registry/apps/alerting/rules/alertrule/compat.go` with a case in `compat_test.go`
- [X] T034 [US1] Regenerate the API definitions after T030 and T031 with `make -C pkg/services/ngalert/api/tooling` and `make swagger-gen`, committing the updated `pkg/services/ngalert/api/tooling/api.json`, `post.json` and `spec.json`

### Episodes and automatic runs (backend)

- [X] T035 [P] [US1] Add a helper in `pkg/services/ngalert/state/state.go` that classifies a `StateTransition` as episode start, episode end (with the reason: resolved, stale, paused, deleted) or neither, following R3 exactly, with table tests in `pkg/services/ngalert/state/state_test.go`
- [X] T036 [P] [US1] Create `pkg/services/ngalert/responseactions/store/episodes.go` with the open and close statements of R4 as single conditional updates that report whether this caller changed the row, honouring the **Transitions** rule of the Episode section and the fields data-model.md → `Episode.seq`, `Episode.state`, `Episode.fired_at`, `Episode.closed_at`, `Episode.close_reason`; both accept a callback that runs in the same transaction
- [X] T037 [P] [US1] Create `pkg/services/ngalert/responseactions/store/runs.go`: insert (unique data-model.md → `Run.dedup_key` conflict is a silent no-op), get, list with the filters and cursor of `DOCS/contracts/http-api.md` → Runs, the claim update of R5 using data-model.md → `Run.state`, `Run.claimed_by`, `Run.lease_until`, finish, schedule-retry using data-model.md → `Run.next_attempt_at` and `Run.attempts`, "ready runs" and "expired leases" queries. Every state change is a conditional update on the current state as the **States** diagram requires; there is no update or delete of a finished run
- [X] T038 [P] [US1] Create `pkg/services/ngalert/responseactions/store/rate.go` with the per-org per-minute counter of R5 as one conditional statement on data-model.md → `Execution counter.count` keyed by `Execution counter.org_id` and `Execution counter.window_start`
- [X] T039 [US1] Create `pkg/services/ngalert/responseactions/store/concurrency_test.go` with `TestIntegrationResponseActionEpisodeOnce` (many goroutines open and close the same episode; exactly one wins each; a late caller cannot reopen a closed newer episode), `TestIntegrationResponseActionRunClaimOnce` (many goroutines claim one run; one succeeds) and `TestIntegrationResponseActionRateCap` (count never exceeds the cap)
- [X] T040 [US1] Create `pkg/services/ngalert/responseactions/runs.go`: `RequestAutomatic` (build the Run with the rendered, redacted data-model.md → `Run.request`, the copies `Run.action_version`, `Run.action_name`, `Run.action_type`, `Run.rule_title`, `Run.folder_uid`, `Run.attachment_hash`, `Run.episode_seq`, `Run.phase`, and `Run.requester_kind`/`Run.requester_uid` from the attachment's author), the execution loop (claim, count against the cap once per run, execute through T024, record the attempt, finish), retries for automatic runs only as R5 lists, the five-second poller for unclaimed runs and due retries, and failing lease-expired runs as `interrupted` without sending again. On finish, emit the metrics from T009 and one info log line with the fields in `DOCS/contracts/permissions-and-config.md` → Logs
- [X] T041 [US1] Create `pkg/services/ngalert/responseactions/runs_test.go` using `testing/synctest`: retry timing and count, no retry on 4xx, destination refusal, template error or rate cap, no retry for manual or test triggers, lease expiry gives `interrupted` and no second request, a run over the cap fails with `rate_limit`, and the log line carries no header or body
- [X] T042 [US1] Create `pkg/services/ngalert/responseactions/trigger.go`: a per-rule ordered queue fed with transitions (enqueue never blocks evaluation), episode open with insertion of one run per Automatic attachment in the same transaction, episode close with insertion of resolve runs for attachments with `runOnResolve` only when the close reason is evaluation (R3), the `dedup_key` of R4, no run for the current episode when an attachment is added to an already firing rule, episodes left open across rule edits, and the once-a-minute reconciler of R3 and R4 (claims missed firing instances from the state cache; closes stale open episodes after the grace period without resolve runs)
- [X] T043 [US1] Create `pkg/services/ngalert/responseactions/trigger_test.go` with `testing/synctest`: flapping gives one run per episode, repeated evaluations while firing give none, `NoData`/`Error` handling per R3, pause and delete close without resolve runs, a rule edit followed by re-firing gives no second run, the reconciler recovers a transition that was never enqueued, and a recording rule or a disabled feature gives nothing
- [X] T044 [US1] Hand the transitions returned by `ProcessEvalResults` to the trigger in `pkg/services/ngalert/schedule/alert_rule.go` through a narrow interface added to the scheduler config in `pkg/services/ngalert/schedule/schedule.go`, also on the paths that remove state (pause, delete, stale), with a test in `pkg/services/ngalert/schedule/alert_rule_test.go` proving evaluation does not wait on the hook
- [X] T045 [US1] Start the trigger queue, the reconciler and the run poller as background jobs and connect executor, stores and trigger in `pkg/services/ngalert/ngalert.go`; none of them start when the toggle or the `enabled` setting is off

### Test and run records (backend)

- [X] T046 [US1] Add `Test` to `pkg/services/ngalert/responseactions/service.go` per `DOCS/contracts/http-api.md` → Test request: sample alert or a real instance the caller may read (else not found), input values checked like an attachment's, executed through the same path as real runs, recorded with trigger `test`, counted against the cap, not retried; add the handler for `POST /actions/{uid}/test` in `pkg/services/ngalert/api/api_response_actions.go`
- [X] T047 [US1] Add `GET /runs` and `GET /runs/{uid}` to `pkg/services/ngalert/api/api_response_actions.go` with the visibility rule of R13 applied per run (rule read on the rule's current folder; data-model.md → `Run.folder_uid` only when the rule is gone; rule-less test runs need the write permission), so lists contain only visible runs and a hidden run answers `404`; no update or delete route exists (FR-054)
- [X] T048 [US1] Extend `pkg/tests/api/alerting/api_response_actions_test.go` with `TestIntegrationResponseActionsAutomatic`: attach through the ruler API, the provisioning API and a provisioning file and get the same validation errors on each; fire a rule and observe exactly one request at a test receiver across many evaluations; resolve with and without `runOnResolve`; edit the rule while firing and observe no second request; delete of an attached action is `409`; Test returns status, headers and body and records a test run; runs of a folder the caller cannot read are not listed
- [X] T049 [US1] Add `TestIntegrationResponseActionsHighAvailability` in `pkg/tests/api/alerting/api_response_actions_ha_test.go`, modelled on `high_availability_test.go`: several replicas on one database evaluating the same rules produce exactly one request per firing episode (SC-001)

### Frontend

- [X] T050 [P] [US1] Add the test, runs list and run get endpoints to `public/app/features/alerting/unified/api/responseActionsApi.ts` and matching MSW handlers and fixtures to `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T051 [P] [US1] Add the attachment type to the ruler DTOs in `public/app/types/unified-alerting-dto.ts`, the form values in `public/app/features/alerting/unified/types/rule-form.ts`, and both conversions in `public/app/features/alerting/unified/utils/rule-form.ts` (omit the field when the toggle is off so existing attachments are left unchanged), with cases in `public/app/features/alerting/unified/utils/rule-form.test.ts`
- [X] T052 [US1] Create the library page `public/app/features/alerting/unified/components/response-actions/ActionsLibraryPage.tsx` (name, type, attached rule count, last run state, delete with the in-use refusal message; write controls hidden without `alert.response-actions:write`) and add its lazy route `/alerting/response-actions` to `public/app/features/alerting/routes.tsx`; test in `ActionsLibraryPage.test.tsx` with MSW
- [X] T053 [US1] Create the HTTP action editor `public/app/features/alerting/unified/components/response-actions/ActionEditorPage.tsx` and `ActionForm.tsx` (name, description, inputs, method, address, headers with a "secure" switch, body and body format, accepted status codes, timeout, allowed hosts; a stored secure value shows as set and is never loaded; changing the address or allowed hosts asks for the secure values again; server validation errors shown on their fields) with routes `/alerting/response-actions/new` and `/alerting/response-actions/:uid/edit` in `public/app/features/alerting/routes.tsx`; test in `ActionForm.test.tsx`
- [X] T054 [US1] Create `public/app/features/alerting/unified/components/response-actions/ActionTestPanel.tsx` (sample alert or a picked real instance, input values, shows response status, headers and body rendered as text only) and use it in the editor; test in `ActionTestPanel.test.tsx`
- [X] T055 [US1] Create `public/app/features/alerting/unified/components/rule-editor/ResponseActionsStep.tsx` (pick an action, fill its declared inputs with required and type checks, choose Automatic or Manual, "Also run on resolve" off by default, at most the allowed number of attachments) and render it for Grafana-managed alerting rules only, behind the toggle, in `public/app/features/alerting/unified/components/rule-editor/alert-rule-form/AlertRuleForm.tsx`; test in `ResponseActionsStep.test.tsx`
- [X] T056 [US1] Create `public/app/features/alerting/unified/components/response-actions/RunsList.tsx` (action, instance, trigger, state, requester, time) and the rule viewer tab `public/app/features/alerting/unified/components/rule-viewer/tabs/Runs.tsx`, registering the tab in `public/app/features/alerting/unified/components/rule-viewer/activeTab.ts` and `RuleViewer.tsx`; test in `tabs/Runs.test.tsx`
- [X] T057 [US1] Show runs on the alert instance timeline: merge the instance's runs (from the runs endpoint, filtered by fingerprint) with state history in the browser, refreshed so a finished run shows within the time of SC-008, in `public/app/features/alerting/unified/components/rule-viewer/tabs/Instances.tsx`, with the merging logic in `public/app/features/alerting/unified/components/response-actions/timeline.ts` and tests in `timeline.test.ts`

**Checkpoint**: User Story 1 is fully functional and testable on its own

---

## Phase 4: User Story 2 - Acknowledge and silence from the notification (Priority: P1)

**Goal**: Notifications carry Acknowledge and Silence buttons whose signed, expiring links do nothing when opened and take effect only after Confirm on a public page, without a Grafana login.

**Independent Test**: `DOCS/quickstart.md` Scenario 3.

**External dependency**: the buttons in Slack, Teams and webhook notifications need the companion change in `github.com/grafana/alerting` (R12, plan.md → Risks). T069 covers it. Every other task in this phase can be built and tested without it; email buttons and the public page work from this repository alone.

### Backend

- [X] T058 [P] [US2] Create `pkg/services/ngalert/responseactions/store/settings.go`: read and write of the org row, created on first use together with its first signing key, with the keys encrypted by the secrets service and never returned, per data-model.md → `Org response settings.links_enabled`, `Org response settings.link_key_id`, `Org response settings.link_keys`; concurrent first use must end with one key (`TestIntegrationResponseActionSettingsFirstUse` in `settings_test.go`)
- [X] T059 [P] [US2] Create `pkg/services/ngalert/responseactions/links/token.go` implementing the format and every rule in `DOCS/contracts/response-links.md` → Token (signature checked in constant time over the received bytes before parsing; unknown version, `kid`, missing or unknown field refused; nothing more specific than `invalid` is reported), and `token_test.go` with a fuzz test `FuzzTokenTamper` showing that any changed, added or removed byte is refused (SC-006)
- [X] T060 [P] [US2] Create `pkg/services/ngalert/responseactions/store/link_uses.go` and `store/acks.go`: insert-first idempotency on the unique pair data-model.md → `Response link use.org_id`, `Response link use.link_id`, recording `Response link use.operation`, `Response link use.silence_id`, `Response link use.ack_uid` and `Response link use.expires_at`; and insert and list of acknowledgements with data-model.md → `Acknowledgement.actor_kind`, `Acknowledgement.actor_uid`, `Acknowledgement.declared_name`, `Acknowledgement.link_id`; add `TestIntegrationResponseActionLinkUseOnce` (many goroutines confirm one link; one use row)
- [X] T061 [US2] Create `pkg/services/ngalert/responseactions/links/confirm.go` with `Describe` (no effect) and `Confirm` exactly as `DOCS/contracts/response-links.md` → Public endpoints, Refusals and What Confirm does: all checks repeated at confirm time, matchers by scope with the rule-UID matcher always added, duration default and cut to `max_link_silence_duration`, creator and comment attribution, the self-declared name stored under the limits of data-model.md → `Acknowledgement.declared_name` with control characters removed, the use row written before anything is created, and in-memory token buckets per client address and per org. Tests in `confirm_test.go` (with `testing/synctest` for expiry and the buckets) cover every refusal reason, a deleted rule, the org switch, a second confirmation, and a signed-in confirmation recorded under the Grafana user
- [X] T062 [US2] Create `pkg/services/ngalert/api/api_response_links.go` with `POST /api/public/alerting/response-links/describe` and `/confirm` (no session needed, no cookie set, `429` when limited, `410` with a reason when refused, link-use metric from T009 updated, tokens never logged) and register them, together with the chromeless page route `/alerting/respond`, as no-auth routes in `pkg/api/api.go` following the existing `reqNoAuth` routes
- [X] T063 [US2] Add to `pkg/services/ngalert/api/api_response_actions.go` and `authorization.go` the routes `GET/PUT /settings` (write needs the org Admin role) and `GET/POST /acknowledgements` per `DOCS/contracts/http-api.md`, with the service methods in `pkg/services/ngalert/responseactions/service.go`
- [X] T064 [US2] Create `pkg/services/ngalert/responseactions/links/linker.go` with the `ResponseLinker` of R12: for an alert, find its rule from the rule-UID label, and when the feature is on, the org switch is on and the rule has at least one attachment, return Acknowledge and Silence 1h/4h/24h links signed with the org key and expiring after `link_validity`; per-instance links for the first five alerts of a group and a link to the rule in Grafana for the rest; a "Respond in Grafana" link instead when a link would exceed the length limit; a 30-second cache of attachments and the org switch. Tests in `linker_test.go`
- [X] T065 [US2] Give the linker to each org's Alertmanager in `pkg/services/ngalert/notifier/multiorg_alertmanager.go` and `pkg/services/ngalert/notifier/alertmanager.go`, wired from `pkg/services/ngalert/ngalert.go`; with a remote Alertmanager no linker is passed (R12 limit)
- [X] T066 [US2] Add the Acknowledge and Silence links per alert to the email notification in `emails/templates/ng_alert_notification.mjml` and `emails/templates/ng_alert_notification.txt`, rendered only when links are present, and rebuild the generated `public/emails/ng_alert_notification.html` and `.txt` with the build described in `emails/README.md`
- [X] T067 [US2] Make link-created silences identifiable (FR-042): expose a "created via response link" marker on silences, derived from the fixed creator value, in `pkg/services/ngalert/api/compat_silences.go` and the silence model in `pkg/services/ngalert/api/tooling/definitions/`, with a test in `pkg/services/ngalert/api/api_alertmanager_silences_test.go`
- [X] T068 [US2] Extend `pkg/tests/api/alerting/api_response_actions_test.go` with `TestIntegrationResponseLinks`: describe changes nothing; confirm without a session creates one silence limited to the rule with the expected end time and attribution; second confirm reports already silenced; an altered token, an expired token, a deleted rule and the org switch off are each refused with nothing created; acknowledge is listed with its actor; the rate limit answers `429`
- [ ] T069 [US2] Companion change outside this repository (do not vendor or patch the module here): in `github.com/grafana/alerting`, add the linker injection point, the `ResponseLinks` field on the extended alert, link buttons in the Slack notifier (bot token and incoming webhook), open-in-browser buttons in the Teams notifier and the `responseLinks` object in the webhook payload per `DOCS/contracts/response-links.md` → Default buttons. When it is released, raise the version in `go.mod` (and `go.sum`), adapt T065 to the released interface, and extend `pkg/tests/api/alerting/api_notification_channel_test.go` to assert the buttons and the `responseLinks` object. If the release is not available, stop at this task and report it; do not fake the notifier output

### Frontend

- [X] T070 [P] [US2] Add the describe and confirm calls (plain `fetch`-based endpoints that send no session-dependent headers), the org settings endpoints and the acknowledgement endpoints to `public/app/features/alerting/unified/api/responseActionsApi.ts`, with MSW handlers in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T071 [US2] Create the public confirmation page `public/app/features/alerting/unified/response-links/RespondPage.tsx`: reads the token from the URL fragment, calls describe, states the operation, matchers, duration and expiry as plain text, takes an optional name, calls confirm only when **Confirm** is pressed, shows the result or the refusal message with how to respond in Grafana instead, and treats `#preview` as a non-functional sample. Add it as a chromeless route that needs no session in `public/app/features/alerting/routes.tsx`; test in `RespondPage.test.tsx` (nothing is posted to confirm before the button is pressed)
- [X] T072 [P] [US2] Add the org switch for response buttons and links (Admin only; read-only for others) to the alerting settings page in `public/app/features/alerting/unified/components/settings/ResponseLinksSetting.tsx`, rendered from `public/app/features/alerting/unified/Settings.tsx`; test in `ResponseLinksSetting.test.tsx`
- [X] T073 [P] [US2] Show a "via response link" badge with the unverified name and add a filter for such silences in `public/app/features/alerting/unified/components/silences/SilencesTable.tsx` and `SilencesFilter.tsx`; extend `public/app/features/alerting/unified/Silences.test.tsx`
- [X] T074 [US2] Add acknowledgements to the instance timeline in `public/app/features/alerting/unified/components/response-actions/timeline.ts` and `public/app/features/alerting/unified/components/rule-viewer/tabs/Instances.tsx` (who and when; link responders marked unverified), with cases in `timeline.test.ts`
- [X] T075 [US2] Add a Playwright test for the public page without a session in `e2e-playwright/unauthenticated/alerting-respond.spec.ts`: opening the link creates nothing, Confirm creates the silence, a changed token is refused (read `e2e-playwright/alerting-suite/AGENTS.md` first)

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Run an action on demand (Priority: P2)

**Goal**: A permitted user runs a Manual attachment for a firing instance from Grafana or from the Run button on a notification, after logging in and confirming.

**Independent Test**: `DOCS/quickstart.md` Scenario 4.

- [X] T076 [US3] Add `RequestManual` to `pkg/services/ngalert/responseactions/runs.go` with tests in `runs_test.go`: accepted only when the attachment is on that rule, its data-model.md → `Attachment.mode` is manual and the instance currently exists for the rule; the attachment's own data-model.md → `Attachment.inputs` are used; the requester is the caller (data-model.md → `Run.requester_kind`, `Run.requester_uid`); `source` only chooses between the `manual` and `link` values of data-model.md → `Run.trigger`; no retries
- [X] T077 [US3] Add `POST /runs` to `pkg/services/ngalert/api/api_response_actions.go` with the status codes of `DOCS/contracts/http-api.md` → Start a manual run (unknown fields rejected, so inputs cannot be sent), and its authorisation in `pkg/services/ngalert/api/authorization.go`: `alert.response-actions:run` scoped to the rule's folder plus rule and instance read; tests in `pkg/services/ngalert/api/authorization_test.go`
- [X] T078 [US3] Extend `pkg/services/ngalert/responseactions/links/linker.go` to return one **Run: \<action\>** deep link per Manual attachment in the form given in `DOCS/contracts/response-links.md` → Two kinds of link (unsigned, same instance only), add them to `emails/templates/ng_alert_notification.mjml` and `.txt` (rebuilding `public/emails/`), and to the `run` list of the webhook `responseLinks` object once T069 is in place; tests in `linker_test.go`
- [X] T079 [US3] Extend `pkg/tests/api/alerting/api_response_actions_test.go` with `TestIntegrationResponseActionsManual`: Editor runs and is recorded as requester; Viewer gets `403`; an action not attached, an Automatic attachment and a missing instance each get `422`; a body carrying inputs is rejected; a rule the caller cannot see gets `404`
- [X] T080 [P] [US3] Add the start-run mutation to `public/app/features/alerting/unified/api/responseActionsApi.ts` and its MSW handler to `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T081 [US3] Create `public/app/features/alerting/unified/components/response-actions/RunActionMenu.tsx` (lists the rule's Manual attachments, confirmation dialog naming the action, the instance and the inputs set by the rule author, offered only with the run permission on the rule's folder) and use it in the instance view `public/app/features/alerting/unified/components/rule-viewer/tabs/Instances.tsx` and the alert list `public/app/features/alerting/unified/components/rules/AlertInstancesTable.tsx`; test in `RunActionMenu.test.tsx` (Viewer sees runs but no menu)
- [X] T082 [US3] Handle the notification deep link in `public/app/features/alerting/unified/components/rule-viewer/tabs/Instances.tsx`: when `runAction`, `instance` and `src` query parameters are present after login, open the same confirmation dialog for that attachment and instance and pass `src` as `source`; nothing runs without the confirmation; extend `Instances.test.tsx`

**Checkpoint**: User Stories 1 to 3 work independently

---

## Phase 6: User Story 4 - Require approval for risky actions (Priority: P2)

**Goal**: Runs of an approval-required action wait until a quorum of different, non-requesting approvers approve, then execute exactly once; they can be rejected, withdrawn, expire, or be cancelled by a change.

**Independent Test**: `DOCS/quickstart.md` Scenario 5.

### Backend

- [X] T083 [P] [US4] Create `pkg/services/ngalert/responseactions/store/decisions.go` with insert under the unique triple data-model.md → `Approval decision.org_id`, `Approval decision.run_uid`, `Approval decision.user_uid` (a conflict is reported as "already decided", not as an error), count of approvals, and list; rows are never updated. Add to `pkg/services/ngalert/responseactions/store/runs.go` the pending-run touch statement of R6 step 1, the conditional moves from `pending_approval` to each other value of data-model.md → `Run.state`, bulk cancel by action and by attachment, and the "pending and past `Run.expires_at`" query
- [X] T084 [US4] In `pkg/services/ngalert/responseactions/runs.go`, send every request for an action whose data-model.md → `Action.requires_approval` is set (automatic, manual, link) to `pending_approval` instead of `queued`, fixing data-model.md → `Run.quorum`, `Run.request`, `Run.action_version`, `Run.attachment_hash` and `Run.expires_at` at request time; for automatic runs the requester is the attachment's data-model.md → `Attachment.updatedBy`, or the provisioning identity for file-provisioned rules (FR-028, R6); when an approved run executes after its instance resolved, set data-model.md → `Run.instance_resolved`
- [X] T085 [US4] Create `pkg/services/ngalert/responseactions/approvals.go` with the decision transaction of R6 in its four steps, returning the `result` values of `DOCS/contracts/http-api.md` → Approve and reject; an approver must be a signed-in user who holds the approve permission now and is not the requester (service accounts, API keys and anonymous sessions are refused); one rejection is final; `Withdraw` for the requester only; the sweeper that moves expired pending runs to `expired`; the approval-decision metric from T009
- [X] T086 [US4] Cancel pending runs when what was approved changes: in the same transaction as an action update or delete in `pkg/services/ngalert/responseactions/service.go` (reason `action_changed`), and in the same transaction as a rule update that changes or removes an attachment, or deletes the rule, through the rule-store hook from T028 in `pkg/services/ngalert/responseactions/attachments.go` (reason `attachment_changed`)
- [X] T087 [US4] Protect the approval step in `pkg/services/ngalert/responseactions/service.go`: update or delete of an action whose **stored** data-model.md → `Action.requires_approval` is true needs the approve permission (FR-034); `Test` on such an action renders the request, sends nothing and records data-model.md → `Run.dry_run` (FR-015); validation of data-model.md → `Action.quorum` and `Action.approval_receiver` checks that the receiver exists in the org
- [X] T088 [US4] Notify approvers in `pkg/services/ngalert/responseactions/approvals.go`: when a run becomes pending, send a message through the contact point named by data-model.md → `Action.approval_receiver` (using the org Alertmanager's existing send path for a named receiver) with the requester, the alert instance, the action name and unsigned **Approve** and **Reject** deep links in the form of `DOCS/contracts/response-links.md` → Two kinds of link; send the outcome to the same contact point when the run finishes
- [X] T089 [US4] Add `POST /runs/{uid}/approve`, `/reject` and `/withdraw` to `pkg/services/ngalert/api/api_response_actions.go` and `authorization.go` per `DOCS/contracts/http-api.md` → Runs (a repeated approval is `200` with `already_approved`; requester, non-user or missing permission is `403` with a message), and start the sweeper in `pkg/services/ngalert/ngalert.go`
- [X] T090 [P] [US4] Create `pkg/services/ngalert/responseactions/approvals_test.go` with `testing/synctest`: requester cannot approve, repeated approval is not an error and does not count, rejection is final, expiry at the limit, approval after expiry is refused, an approver without the permission at press time is refused, action version or attachment hash mismatch cancels (R6 step 2), withdraw only by the requester
- [X] T091 [US4] Add `TestIntegrationResponseActionQuorumOnce` to `pkg/services/ngalert/responseactions/store/concurrency_test.go`: many goroutines approve the same pending run at once with a mix of repeated users and the requester; the run reaches `approved` exactly once, never with fewer different approvers than its quorum, and is executed once (SC-004)
- [X] T092 [US4] Extend `pkg/tests/api/alerting/api_response_actions_test.go` with `TestIntegrationResponseActionsApproval` following `DOCS/quickstart.md` Scenario 5, plus: an Editor cannot switch approval off, lower the quorum or edit the action; an automatic run of an approval-required action waits and cannot be approved by the attachment's author; Test shows the request and sends nothing

### Frontend

- [X] T093 [P] [US4] Add the approve, reject and withdraw mutations to `public/app/features/alerting/unified/api/responseActionsApi.ts` and MSW handlers to `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T094 [US4] Add **Requires approval**, quorum and approval contact point to `public/app/features/alerting/unified/components/response-actions/ActionForm.tsx`, read-only with an explanation for users without the approve permission when the stored action requires approval, and show the dry-run result in `ActionTestPanel.tsx`; extend `ActionForm.test.tsx`
- [X] T095 [US4] Create the run page `public/app/features/alerting/unified/components/response-actions/RunDetailPage.tsx` with `ApprovalPanel.tsx` at route `/alerting/response-actions/runs/:uid` in `public/app/features/alerting/routes.tsx`: shows the requester, the alert instance, the request that will be sent (secure values as placeholders), the decisions so far and the time left; **Approve**, **Reject** and **Withdraw** each need an explicit confirmation; the `intent` query parameter only preselects a button and never records a decision by itself; "Already approved by you" is shown as information, not as an error; test in `ApprovalPanel.test.tsx`
- [X] T096 [US4] Show the *Pending approval* state with a link to the run page in `public/app/features/alerting/unified/components/response-actions/RunsList.tsx` and in the result of `RunActionMenu.tsx`; extend their tests

**Checkpoint**: User Stories 1 to 4 work independently

---

## Phase 7: User Story 5 - See exactly what ran (Priority: P2)

**Goal**: Everyone who can read a rule can follow the full record of its runs, with secure values hidden everywhere, and reproduce a request with Copy as curl; records are removed after the retention period.

**Independent Test**: `DOCS/quickstart.md` Scenario 6.

- [X] T097 [US5] Add the retention job to `pkg/services/ngalert/responseactions/runs.go`, started on every replica from `pkg/services/ngalert/ngalert.go`: delete in batches runs older than `run_retention` together with their decisions, acknowledgements of the same age, link-use rows past data-model.md → `Response link use.expires_at`, old `Execution counter.window_start` rows and episode rows of deleted rules; test with `testing/synctest` in `runs_test.go`
- [X] T098 [P] [US5] Add `pkg/services/ngalert/responseactions/executor/secrets_audit_test.go`: for an action with secure headers whose target echoes them in the response body, headers and a redirect, assert the secret (plain, base64, URL-encoded) appears in none of the stored Run, the API JSON for run, list, test and action, the error text, or the captured log output (SC-005)
- [X] T099 [US5] Extend `pkg/tests/api/alerting/api_response_actions_test.go` with `TestIntegrationResponseActionsRunVisibility`: a Viewer of the folder reads the full record of `DOCS/contracts/http-api.md` → Run including attempts and a truncated body flag; a user without folder access gets an empty list and `404` by UID; after the rule moves to another folder visibility follows the new folder; after the rule is deleted the stored folder is used; filters by rule, action and state and the cursor work; no route updates or deletes a run, decision or acknowledgement
- [X] T100 [P] [US5] Create `public/app/features/alerting/unified/components/response-actions/copyAsCurl.ts` and `copyAsCurl.test.ts` as R9 specifies: built from the redacted record, a shell placeholder such as `$AUTHORIZATION` for each redacted header, every argument single-quoted with embedded quotes escaped so pasted text cannot run extra commands
- [X] T101 [US5] Complete `public/app/features/alerting/unified/components/response-actions/RunDetailPage.tsx`: action, rule, instance (with the "resolved at execution" note), trigger, requester, approvals, request, response status, headers and body (text only, truncation noted), each attempt, duration, error and reason, and a **Copy as curl** button using T100; test in `RunDetailPage.test.tsx`, asserting no secure value is rendered
- [X] T102 [US5] Create the org-wide page `public/app/features/alerting/unified/components/response-actions/RunsPage.tsx` at route `/alerting/response-actions/runs` in `public/app/features/alerting/routes.tsx`, reusing `RunsList.tsx` with filters for rule, action and state and cursor paging; add its navigation entry in `pkg/services/navtree/navtreeimpl/navtree.go` (backend pull request); test in `RunsPage.test.tsx`
- [X] T103 [US5] Link every run row and timeline entry to the run page so a Viewer reaches the record within three clicks from the instance (SC-007), and show each attached action's last run state on the rule detail page, in `public/app/features/alerting/unified/components/rule-viewer/tabs/Runs.tsx`, `tabs/Instances.tsx` and `public/app/features/alerting/unified/components/rule-viewer/Details.tsx`; extend `Details.test.tsx`

**Checkpoint**: User Stories 1 to 5 work independently

---

## Phase 8: User Story 6 - Perform an operation in Grafana itself (Priority: P3)

**Goal**: Grafana actions (create silence, add annotation, pause rule, and an admin-only API request) run under a non-personal identity with a fixed, limited permission list and are confined to what triggered them.

**Independent Test**: `DOCS/quickstart.md` Scenario 7.

- [X] T104 [US6] Spike the unverified point of R10: prove in a test in `pkg/services/ngalert/responseactions/identity_test.go` that Grafana's HTTP handler can be invoked in-process with a context-carried identity recognised by an authentication client, without changing the middleware order. Record the outcome under R10 in `specs/001-alert-response-actions/research.md`. If it cannot be done, T108 implements the fallback named in R10 (an allow list of routes as direct service calls) instead
- [X] T105 [US6] Create `pkg/services/ngalert/responseactions/identity.go`: the actions identity built in code per call with the org of the action and the fixed permission list of R10; no user, service account, token or database row; and the authentication client that recognises it only from the in-process context in `pkg/services/authn/clients/response_actions.go`, registered where the other clients are, with tests showing it cannot be selected by any header, cookie or token of an outside request
- [X] T106 [US6] Extend validation in `pkg/services/ngalert/responseactions/service.go` for the `grafana` form of data-model.md → `Action.settings` (operation and its parameters, templates parsed through T019); creating or changing an action with operation `api_request` needs the org Admin role (FR-013); extend `service_test.go`
- [X] T107 [US6] Create `pkg/services/ngalert/responseactions/executor/grafana.go` with the built-in operations as direct service calls taking their target from the run (R10, FR-012): *Pause rule* pauses the run's rule; *Create silence* always includes the rule-UID matcher; *Add annotation* writes to the rule's alert history or its linked dashboard panel; each records a request and response summary in the Run. Tests in `grafana_test.go` show no input, label or template value can redirect an operation to another rule or org
- [X] T108 [US6] Add the *Grafana API request* operation to `pkg/services/ngalert/responseactions/executor/grafana.go` per R10 and the result of T104: path under `/api/` or `/apis/`, normalised, refused with reason `operation_denied` when it falls under the deny list of R10 (FR-013), dispatched in-process under the identity from T105 with the org fixed to the action's org. Tests cover each denied area, traversal and encoding tricks in the path, and an attempt to switch org
- [X] T109 [US6] Choose the executor by data-model.md → `Action.type` in `pkg/services/ngalert/responseactions/runs.go` and wire the Grafana executor's dependencies (rule store, silence service, annotation repository, HTTP handler) in `pkg/services/ngalert/ngalert.go`; run `make gen-go` if Wire inputs changed
- [X] T110 [US6] Extend `pkg/tests/api/alerting/api_response_actions_test.go` with `TestIntegrationResponseActionsGrafana` following `DOCS/quickstart.md` Scenario 7, including that the action still runs after its author's user is deleted
- [X] T111 [US6] Add the Grafana action type to `public/app/features/alerting/unified/components/response-actions/ActionForm.tsx` (operation picker and its parameters; *Grafana API request* offered to org Admins only) and show Grafana runs' request and result in `RunDetailPage.tsx`; extend `ActionForm.test.tsx`

**Checkpoint**: User Stories 1 to 6 work independently

---

## Phase 9: User Story 7 - Offer team-specific response buttons in custom templates (Priority: P3)

**Goal**: Template authors place their own Acknowledge and Silence buttons with `responseLink`, with errors reported on preview and save, and preview links that perform nothing.

**Independent Test**: `DOCS/quickstart.md` Scenario 8.

- [X] T112 [US7] Implement the `responseLink` function in `pkg/services/ngalert/responseactions/links/linker.go` exactly as `DOCS/contracts/response-links.md` → Template function `responseLink`: the link always refers to the alert passed as the first argument; parameters `scope`, `matchers` (both accepted forms), `duration`, `comment`; alert data is used only as values; every listed error is returned; an empty string when the feature or the org switch is off; a preview mode that returns the fixed unusable address. Tests in `linker_test.go` include a label value such as `", foo="bar` producing one matcher with that literal value
- [ ] T113 [US7] Report `responseLink` errors on save and preview: register the function (in preview mode) for template validation and the template test endpoint in `pkg/services/ngalert/notifier/templates.go` and `pkg/services/ngalert/provisioning/templates.go`, with tests in `pkg/services/ngalert/notifier/templates_test.go` for an unknown operation, an unknown parameter and a duration above the maximum
- [ ] T114 [US7] Make the function available at render time through the injection point delivered by T069, wired in `pkg/services/ngalert/notifier/alertmanager.go`, and extend `pkg/tests/api/alerting/api_response_actions_test.go` with `TestIntegrationResponseLinkTemplate`: a webhook contact point with a custom template emits a link whose confirmation creates exactly the templated silence plus the rule matcher. Blocked on T069 in the same way
- [X] T115 [P] [US7] Document `responseLink` in the template editor help and examples in `public/app/features/alerting/unified/components/receivers/TemplateData.ts`, `TemplateDataDocs.tsx` and `TemplateDataExamples.ts`, and make sure `TemplatePreview.tsx` shows the function's errors and the sample link as text; extend `TemplatePreview.test.tsx`

**Checkpoint**: All user stories work independently

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation and operations (plan.md → Delivery increments, 9) and final checks

- [X] T116 [P] Write the user documentation required by FR-061 under `docs/sources/alerting/configure-notifications/response-actions/` (`_index.md`, `access-model.md`, `response-links.md`, `recipes.md` with AWX, Rundeck, Jenkins, GitHub and Kubernetes), following `docs/AGENTS.md`; state the preview limits from R12 (remote Alertmanager, thread follow-up), the provisioning-identity note from R6 and that `text` bodies guarantee no structure (R7); document the settings from T002 in `docs/sources/setup-grafana/configure-grafana/_index.md`
- [X] T117 [P] Register the anonymous usage statistics named in `DOCS/contracts/permissions-and-config.md` → Usage statistics through the usage stats service in `pkg/services/ngalert/responseactions/usagestats.go`, wired in `pkg/services/ngalert/ngalert.go`, with a test
- [ ] T118 Thread follow-up for Slack bot-token contact points (FR-047, R12): after a link confirmation, post "Silenced for … by …" or "Acknowledged by …" with the unverified marking to the notification's thread from `pkg/services/ngalert/responseactions/links/confirm.go`. Needs the message reference reported by the notifier from T069; if that is not in the released module, leave this task open and list it as a known gap in the docs from T116
- [X] T119 [P] Run `make i18n-extract` and commit the updated `public/locales/en-US/grafana.json`; check that every user-visible string added under `public/app/features/alerting/unified/` goes through the translation helpers
- [X] T120 [P] Add versioned selectors for the public confirmation page, only where the Playwright test from T075 needs them, in `packages/grafana-e2e-selectors/src/selectors/pages.ts` (use the `add-e2e-selectors` skill)
- [X] T121 Feature-off behaviour end to end in `pkg/tests/api/alerting/api_response_actions_test.go` (`TestIntegrationResponseActionsDisabled`): with the toggle or `enabled` off, API routes answer `404`, links are refused with `feature_disabled`, no action runs, no buttons are rendered, a non-empty attachment list is rejected while stored attachments, actions and runs are kept and work again when it is turned back on
- [X] T122 Run `make lint-go`, `make swagger-gen`, `make gen-go`, `bash -lc 'pnpm typecheck && pnpm lint && pnpm prettier:write'` and the automated checks in `specs/001-alert-response-actions/quickstart.md` → Automated checks; fix what they report
- [X] T123 Walk through every scenario and the operator checks in `specs/001-alert-response-actions/quickstart.md` against a running instance and record any step that does not give the expected result as a follow-up task at the end of this file
- [ ] T124 Split the work into the backend and frontend pull requests per increment listed in `specs/001-alert-response-actions/plan.md` → Delivery increments, show the summary of changes, and wait for human approval before any `git push`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion; see the story graph below
- **Polish (Phase 10)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 (P1) ─┬─▶ US3 (P2) ─▶ US4 (P2)
                       │             ├─▶ US5 (P2)   (full value after US4: approvals in the record)
                       │             └─▶ US6 (P3)
                       └─▶ US2 (P1) ─┬─▶ US7 (P3)
                                     └─▶ Run buttons of US3 (T078)
```

- **US1 (P1)**: after Foundational. No dependency on other stories.
- **US2 (P1)**: after Foundational. Independent of US1 in code, with two touch points: buttons appear only on rules that have an attachment, so its end-to-end check needs the attachment field (T025 to T028), and T074 extends the timeline from T057. A team working on US2 in parallel with US1 can stub both until US1 lands.
- **US3 (P2)**: needs US1 (attachments, executor, run records). T078 also needs the linker from US2 (T064).
- **US4 (P2)**: needs US1; needs US3 for approval of manual runs. Automatic runs can be put under approval without US3.
- **US5 (P2)**: needs US1. T101 completes the page created in T095 (US4); if US5 is taken before US4, create the page in T101 and add the approval panel in T095.
- **US6 (P3)**: needs US1 (run pipeline). Starts with the spike T104.
- **US7 (P3)**: needs US2 (tokens, confirm, linker).
- **External**: T069 gates Slack, Teams and webhook buttons (US2), the webhook `run` list (T078), render-time `responseLink` (T114) and the thread follow-up (T118). Start it first, as plan.md → Risks advises.

### Within Each User Story

- Stores before services; services before handlers; handlers before API tests
- Backend endpoints before the frontend that calls them (frontend can start earlier against the MSW handlers)
- Tasks that name the same file run in the order given; this applies in particular to `pkg/services/ngalert/api/api_response_actions.go`, `pkg/services/ngalert/responseactions/runs.go`, `service.go`, `links/linker.go`, `pkg/services/ngalert/ngalert.go`, `pkg/tests/api/alerting/api_response_actions_test.go`, `UA/api/responseActionsApi.ts`, `UA/mocks/server/handlers/responseActions.ts` and `public/app/features/alerting/routes.tsx`
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002 and T003 beside T001 (T003 after T001's generated type exists)
- Foundational: T008, T009, T012 beside the migration chain T005 → T006 → T007; T016, T017, T018 (frontend and navigation) beside all backend tasks
- US1: the executor group (T019 to T023), the attachment channels (T030, T032, T033; T031 shares `compat.go` with T030), the stores (T036 to T038) and T035 are independent of each other; the frontend tasks T050 and T051 can start as soon as the contracts are read
- US2: T058, T059, T060 in parallel; on the frontend T070, T072, T073 in parallel
- US4: T083 and T093 in parallel; T090 beside T091
- US5: T098 and T100 beside T097
- After US1, different people can take US3, US5 and US6 at the same time; after US2, US7

---

## Parallel Example: User Story 1

```bash
# Executor building blocks, all in different files:
Task: "T019 Create pkg/services/ngalert/responseactions/executor/template.go"
Task: "T021 Create pkg/services/ngalert/responseactions/executor/httpclient.go"
Task: "T023 Create pkg/services/ngalert/responseactions/executor/redact.go and redact_test.go"

# Stores and the episode helper:
Task: "T035 Episode classification helper in pkg/services/ngalert/state/state.go"
Task: "T036 Create pkg/services/ngalert/responseactions/store/episodes.go"
Task: "T037 Create pkg/services/ngalert/responseactions/store/runs.go"
Task: "T038 Create pkg/services/ngalert/responseactions/store/rate.go"

# Attachment channels, once T025 to T028 are done:
Task: "T030 Ruler API field in pkg/services/ngalert/api/tooling/definitions/cortex-ruler.go"
Task: "T032 File provisioning in pkg/services/provisioning/alerting/rules_types.go"
Task: "T033 Alert rule kind in apps/alerting/rules/kinds/alertRule.cue"
```

## Parallel Example: User Story 2

```bash
Task: "T058 Create pkg/services/ngalert/responseactions/store/settings.go"
Task: "T059 Create pkg/services/ngalert/responseactions/links/token.go"
Task: "T060 Create pkg/services/ngalert/responseactions/store/link_uses.go and store/acks.go"

# Frontend, against MSW:
Task: "T072 Org switch in public/app/features/alerting/unified/components/settings/ResponseLinksSetting.tsx"
Task: "T073 Silence badge and filter in public/app/features/alerting/unified/components/silences/"
```

## Parallel Example: User Story 4

```bash
Task: "T083 Create pkg/services/ngalert/responseactions/store/decisions.go"
Task: "T093 Approve, reject and withdraw mutations in public/app/features/alerting/unified/api/responseActionsApi.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `DOCS/quickstart.md` Scenarios 1 and 2, plus T049 for the multi-replica guarantee
5. Ship behind the toggle (off by default)

### Incremental Delivery

1. Setup + Foundational → the library API exists
2. US1 → automatic runs (MVP)
3. US2 → Acknowledge and Silence from notifications; start T069 as early as possible because it depends on another repository's release
4. US3 → manual runs; US4 → approvals; US5 → full run history
5. US6 → Grafana actions; US7 → custom buttons
6. Polish → documentation, usage statistics, thread follow-up, final checks

Each increment is a backend pull request and a frontend pull request, both behind the toggle.

### Parallel Team Strategy

1. Everyone: Setup + Foundational
2. Then: Developer A (backend) US1 executor and trigger; Developer B (backend) US2 tokens, confirm and the companion change T069; Developer C (frontend) US1 UI against MSW, then US2 UI
3. After US1: US3 → US4 on one track, US5 and US6 on others; US7 after US2

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own

### Decisions taken while generating these tasks

Nobody was available to answer questions, so these were decided here:

1. **Tests are included.** The spec does not ask for them explicitly, but plan.md and research R17 do, and AGENTS.md requires tests for new functionality. They are not written test-first.
2. **Timeline entries moved earlier than plan.md's increment 6.** US1's and US2's acceptance scenarios say runs and acknowledgements appear on the alert instance timeline, so the timeline merge is in US1 (T057) and acknowledgements are added in US2 (T074). US5 keeps the run detail, the org-wide page, Copy as curl and retention.
3. **Run read endpoints with the full visibility rule are in US1 (T047)**, not US5, because the Runs tab of US1 needs them and visibility must be right from the first release.
4. **The run page is created in US4 (T095) and completed in US5 (T101)**, because the Approve and Reject links of US4 lead to it.
5. **The `grafana/alerting` companion change is one task (T069) that cannot be completed in this repository.** Tasks that depend on it say so and say what to do when it is not released. Nothing in this repository fakes notifier output.
6. **The R10 spike is the first task of US6 (T104)** and decides between in-process dispatch and the fallback.
7. **The Terraform resources are not tasks here**; spec.md → Assumptions puts them in the Terraform provider. This repository delivers the API and provisioning support (T013, T030 to T033).
8. **Open reviews are not tasks.** The spec's departures from the PRD and the six points in research.md → "Spec decisions still awaiting review" still need the Alerting squad and Access Control. Their defaults are settings (T002) or constants in one place (T004), so a different answer changes one value.
9. **SC-009 and SC-010** (support tickets and adoption after general availability) are measured after release and have no implementation task beyond the usage statistics in T117.

### Decisions and open items from implementation

Nobody was available to answer questions, so these were decided during `/speckit-implement`:

1. **Left open, blocked on the `grafana/alerting` release: T069, T114, T118; T113 is partial.** The module in `go.mod` has no injection point for template functions and no link fields on the extended alert, and T069 forbids vendoring, patching or faking it. Delivered instead: response links in the default email notification (T065, through the email sender in this repository), and for T113 the validation of `responseLink` arguments (unknown operation, unknown parameter, duration above the maximum) on save and preview. A correct `responseLink` call is still refused by the module's own template parser, so custom templates cannot use it yet. Slack and Teams buttons, the webhook `responseLinks` object (also the webhook part of T078) and the Slack thread follow-up are absent. The docs list these as known gaps.
2. **T124 left open.** Commits and pushes were out of scope for this step, and AGENTS.md requires human approval before any `git push`. All changes are uncommitted in the working tree.
3. **The migration golden file was not regenerated.** `contribute/backend/database.md` reserves that for a person. `TestOSSMigrationIDsGolden` fails until someone runs `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden` (28 new migration IDs from `ualert/response_actions_mig.go`).
4. **Time columns are BIGINT milliseconds** in the new tables, so comparisons behave the same on SQLite, PostgreSQL and MySQL.
5. **Episode rows are created before the transaction that opens them, and the rate-limit slot is taken in two single statements.** The first design deadlocked on MySQL (error 1213) under concurrent replicas; transactions that can still deadlock are retried.
6. **A rule edit that resets state closes the episode without a resolve run.** Only a real transition to Normal starts "also run on resolve" attachments.
7. **The reconciler for missed episodes runs only on the node that evaluates rules**; any node executes claimed runs.
8. **Approval requests are delivered through the contact point's integrations by the same path as a contact point test**, because there is no alert to route for them.
9. **Routes are registered only when the toggle and the operator setting are both on**; the public link endpoints answer 404 otherwise.
10. **`fingerprint` was added to each alert in the Prometheus-compatible rules API response**, because manual runs and the timeline need to address an instance.
11. **`ngalert.ProvideService` takes the usage stats service** (T117); `wire_gen.go` was regenerated and the two test callers updated.
12. **The hand-maintained alerting API specs (`tooling/api.json`, `post.json`, `spec.json`) had only this feature's additions merged in.** A full regeneration with the local toolchain renames unrelated types. `public/api-merged.json` and `public/openapi3.json` were regenerated normally.
13. **The "Grafana API request" action type runs as a virtual identity with the attaching user's permissions at attach time.** Endpoints that resolve the caller through the authorization service by user ID (seen with `/api/folders/:uid`) refuse it; it fails closed. Listed as a limitation in the docs.
14. **The generated frontend client for `rules.alerting` was not regenerated**; `formValuesToAppPlatform.ts` widens the spec type locally with a TODO. The OpenAPI snapshots under `pkg/tests/apis/openapi_snapshots/` were updated.

### Results of the walkthrough (T123)

Run against a local instance with SQLite, a request receiver and an SMTP sink; the store and HA tests also ran against PostgreSQL and MySQL.

- As expected: library create, edit, test and delete (409 while attached); secure values never returned and not in logs or emails; loopback destination denied; automatic run exactly once per episode (one replica and three replicas); manual run permissions and validation; approval with quorum, requester and unauthorized approver refused, reject; approval notifications with Approve and Reject links; built-in silence action; acknowledge; email response links; the public page (the Playwright spec passes: 4 tests); admin-only settings; all new UI pages render without errors.
- Not walked, because they need T069: Slack and Teams buttons, webhook `responseLinks`, `responseLink` in custom templates, the Slack thread follow-up.

Follow-up tasks:

- [ ] T125 A person regenerates `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` (see decision 3)
- [ ] T126 After T069 is released: finish T113, T114, T118 and the webhook part of T078, and remove the known gaps from the docs
- [ ] T127 Let the "Grafana API request" identity pass endpoints that resolve the caller through the authorization service (see decision 13), or narrow the documented scope
- [ ] T128 [P] Regenerate the frontend `rules.alerting` client and remove the local type widening in `public/app/features/alerting/unified/components/rule-editor/alert-rule-form/formValuesToAppPlatform.ts`
