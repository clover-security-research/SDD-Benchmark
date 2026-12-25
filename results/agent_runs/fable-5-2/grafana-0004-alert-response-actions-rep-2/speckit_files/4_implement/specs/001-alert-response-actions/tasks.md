---

description: "Task list for Alert Response Actions (\"Fix it from the alert\")"
---

# Tasks: Alert Response Actions ("Fix it from the alert")

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for test-first development, but plan.md fixes a test approach (Technical Context, Constitution Check gate "Tests for new functionality") and the repository's `AGENTS.md` requires tests for new functionality. Tests are therefore written **in the same task as the code they cover** (each task names its test file), not as a separate fail-first step. Go tests use `testing/synctest` for anything time-dependent; store tests that need the database matrix are named `TestIntegration*`; frontend tests follow the `frontend-testing-strategy` skill and `public/app/features/alerting/unified/TESTING.md`.

**Organization**: Tasks are grouped by user story. Inside each story, backend tasks come first and frontend tasks second, because backend and frontend ship as separate changes (research.md R17).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US7)
- Exact file paths are given in every task

## Path Conventions

- Backend: `pkg/services/ngalert/actions/` (new package) plus the existing files listed in plan.md "Source Code". Below, `actions/` means `pkg/services/ngalert/actions/` and `ngalert/` means `pkg/services/ngalert/`.
- Frontend: `public/app/features/alerting/unified/`, abbreviated `unified/` below.
- Field constraints are **not** repeated here. A citation of the form `data-model.md` → `Entity.field` points at the canonical definition in [data-model.md](./data-model.md); the entity name is the heading of that document's section (for example `Run.dedup_key` is field `dedup_key` in section "Run"). Nested settings are cited as `Action.settings.<name>` (paragraphs "HTTP settings" and "Grafana settings" of section "Action").
- R-numbers refer to [research.md](./research.md); FR-/SC-numbers to [spec.md](./spec.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The switches and configuration every later task reads

- [X] T001 Add the `alertingResponseActions` feature toggle (public preview, off by default, alerting squad owner, frontend-exposed) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` (R2, FR-051)
- [X] T002 [P] Parse the `[unified_alerting.response_actions]` section (`enabled`, `run_retention`, `max_runs_per_minute`, `link_validity`, `max_link_silence_duration`, `denied_hosts`, `allowed_hosts`) into a `ResponseActions` settings struct in `pkg/setting/setting_unified_alerting.go`, with defaults and list format from `contracts/permissions-and-config.md` "Server configuration"; tests in `pkg/setting/setting_unified_alerting_test.go` (FR-052)
- [X] T003 [P] Add the same section with its comments and defaults to `conf/defaults.ini` and `conf/sample.ini`
- [X] T004 [P] Add `isResponseActionsEnabled()` to `public/app/features/alerting/unified/featureToggles.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permissions, schema, core types, the API shell and gating that every user story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add the action constants `alert.actions:read`, `alert.actions:write`, `alert.actions:run`, `alert.actions.runs:approve`, `alert.actions.grafana-api:write`, `alert.actions.settings:read`, `alert.actions.settings:write` to `pkg/services/accesscontrol/models.go` (R13, FR-048)
- [X] T006 Declare the fixed roles `fixed:alerting.actions:reader`, `:writer`, `:runner`, `:approver`, `:admin` with the basic-role grants of `contracts/permissions-and-config.md` "Permissions" in `pkg/services/ngalert/accesscontrol/roles.go`, include reader in `fixed:alerting:reader` and writer + runner in `fixed:alerting:writer` (approver and admin in neither); extend `pkg/services/ngalert/accesscontrol/roles_test.go` to assert Viewers receive read only (depends on T005)
- [X] T007 [P] Add `alert.actions:run` to the folder Edit and Admin permission levels in `pkg/services/accesscontrol/ossaccesscontrol/folder.go` (depends on T005)
- [X] T008 Create `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` with a migration that creates table `alert_action` and adds the JSON column `response_actions` to `alert_rule` and `alert_rule_version`. Column types, lengths, nullability, defaults and unique indexes per data-model.md: `Action.id`, `Action.org_id`, `Action.uid`, `Action.name`, `Action.description`, `Action.type`, `Action.inputs`, `Action.settings`, `Action.secure_headers`, `Action.destination_binding`, `Action.requires_approval`, `Action.quorum`, `Action.approval_receiver`, `Action.record_response_body`, `Action.version`, `Action.created_by`, `Action.updated_by`, `Action.created`, `Action.updated`. Register it in `pkg/services/sqlstore/migrations/migrations.go`
- [X] T009 Add to `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` the tables `alert_action_episode`, `alert_action_run`, `alert_action_run_decision` and `alert_action_rate`, with the unique keys and the five run indexes listed under data-model.md section "Run". Columns per data-model.md: `Episode ledger.org_id`, `Episode ledger.rule_uid`, `Episode ledger.labels_hash`, `Episode ledger.sequence`, `Episode ledger.open`, `Episode ledger.fired_at`, `Episode ledger.resolved_at`; `Run.id`, `Run.org_id`, `Run.uid`, `Run.action_uid`, `Run.action_name`, `Run.action_type`, `Run.rule_uid`, `Run.rule_title`, `Run.folder_uid`, `Run.labels_hash`, `Run.instance_labels`, `Run.trigger`, `Run.on_resolve`, `Run.dedup_key`, `Run.requested_by`, `Run.state`, `Run.state_reason`, `Run.quorum`, `Run.approvals`, `Run.expires_at`, `Run.snapshot`, `Run.snapshot_secrets`, `Run.request`, `Run.response_status`, `Run.response_headers`, `Run.response_body`, `Run.error`, `Run.attempt`, `Run.next_attempt_at`, `Run.claimed_by`, `Run.heartbeat_at`, `Run.created`, `Run.started_at`, `Run.finished_at`, `Run.duration_ms`; `Approval decision.org_id`, `Approval decision.run_uid`, `Approval decision.user_uid`, `Approval decision.decision`, `Approval decision.source`, `Approval decision.created`; `Rate window.org_id`, `Rate window.window_start`, `Rate window.count` (depends on T008)
- [X] T010 Add to `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` the tables `alert_instance_ack`, `alert_response_link_use` and `alert_response_settings`. Columns and unique keys per data-model.md: `Acknowledgement.org_id`, `Acknowledgement.rule_uid`, `Acknowledgement.labels_hash`, `Acknowledgement.actor_user_uid`, `Acknowledgement.actor_name`, `Acknowledgement.link_use_id`, `Acknowledgement.created`; `Response link use.org_id`, `Response link use.token_hash`, `Response link use.rule_uid`, `Response link use.labels_hash`, `Response link use.operation`, `Response link use.silence_id`, `Response link use.actor_user_uid`, `Response link use.actor_name`, `Response link use.client_ip`, `Response link use.user_agent`, `Response link use.created`; `Organisation response settings.org_id`, `Organisation response settings.links_mode`, `Organisation response settings.signing_key`, `Organisation response settings.signing_key_id`, `Organisation response settings.api_request_grants`, `Organisation response settings.updated_by`, `Organisation response settings.updated`. Add a migration test under `pkg/services/sqlstore/migrations/ualert/test/` that the migrations apply on an empty and on an existing database (depends on T009)
- [X] T011 [P] Create `pkg/services/ngalert/actions/models.go`: Go types for Action (with HTTP and Grafana settings, inputs, header and destination entries), Run (with the request/response sub-documents), enumerations for `Action.type`, `Action.settings.method`, `Action.settings.bodyFormat`, `Action.settings.operation`, `Run.trigger`, `Run.state` and the `Run.state_reason` values named in R6/R8 and data-model.md "State machine", a helper that tells final states apart, and `errutil` errors carrying the message ids used in `contracts/http-api.md` (`alerting.actions.in-use`, `alerting.actions.secure-values-required`, `alerting.actions.invalid-attachment`, `alerting.actions.not-attached`, `alerting.actions.unknown-instance`, `alerting.actions.self-approval`, `alerting.actions.run-not-pending`)
- [X] T012 Create `pkg/services/ngalert/actions/store/store.go` (store struct over `db.DB`, transaction helper, row ↔ model mapping helpers shared by later store files; every query filters by `org_id`) and `pkg/services/ngalert/actions/store/main_test.go` for the `TestIntegration*` suite (depends on T010, T011)
- [X] T013 [P] Implement the per-run actions identity in `pkg/services/ngalert/actions/identity.go`: a function that builds `accesscontrol.BackgroundUser("alerting-response-actions", orgID, org.RoleNone, perms)` from an explicit, folder-scoped permission list, as described in data-model.md "Actions identity (not stored)" and R10; tests in `pkg/services/ngalert/actions/identity_test.go` proving it has no basic role and nothing outside the list passed in (FR-014)
- [X] T014 Create the API shell: `pkg/services/ngalert/api/tooling/definitions/response_actions.go` (shared API types `Action`, `Run`, `RunSummary`, error conventions of `contracts/http-api.md` "Common rules"; routes are added per story), generate `pkg/services/ngalert/api/generated_base_api_response_actions.go` with the tooling in `pkg/services/ngalert/api/tooling/`, add an empty handler type in `pkg/services/ngalert/api/api_response_actions.go`, and register it in `pkg/services/ngalert/api/api.go` **only when** the toggle and `[unified_alerting.response_actions] enabled` are both on, so the routes are absent (404) otherwise (R1, R2) (depends on T001, T002, T011)
- [X] T015 Wire the feature in `pkg/services/ngalert/ngalert.go`: construct the actions store and service only when the feature is on, pass them to the API, and leave every existing code path untouched when it is off; test in `pkg/services/ngalert/ngalert_test.go` that with the toggle off no actions component is constructed and no route under `/api/v1/alerting/actions` exists (FR-051, SC-011) (depends on T012, T014)
- [X] T016 [P] Add the seven permissions to `AccessControlAction` in `public/app/types/accessControl.ts` and matching helpers (can read / write / run-in-folder / approve / administer actions) to `public/app/features/alerting/unified/utils/access-control.ts`
- [X] T017 [P] Create `public/app/features/alerting/unified/types/response-actions.ts` with TypeScript types mirroring the `Action`, `TestResult`, `Run`, `RunSummary`, `ApprovalResult`, attachment and response-settings shapes of `contracts/http-api.md`
- [X] T018 Create `public/app/features/alerting/unified/api/responseActionsApi.ts`: an RTK Query slice injected into `unified/api/alertingApi.ts` with tag types for actions, runs and settings; endpoints are added per story (R16) (depends on T017)
- [X] T019 [P] Create MSW scaffolding in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts` with entity factories for actions and runs, and register it in `public/app/features/alerting/unified/mocks/server/all-handlers.ts` (depends on T017)

**Checkpoint**: Foundation ready — with the toggle off nothing has changed; with it on, the schema, permissions and an empty API exist

---

## Phase 3: User Story 1 - Define an action and run it automatically when an alert fires (Priority: P1) 🎯 MVP

**Goal**: An Editor creates and tests an HTTP action, attaches it to a rule in Automatic mode, and it runs exactly once per instance per firing episode, with safe rendering and destination rules.

**Independent Test**: quickstart.md Scenario 1 — one request at the target per firing episode on a multi-replica installation, one run row, escaped label values, refused disallowed destinations.

### Backend — library and secure values

- [X] T020 [P] [US1] Implement action persistence in `pkg/services/ngalert/actions/store/action.go`: list, get by UID, insert, update with compare-on-version, delete; uniqueness and concurrency behaviour per data-model.md `Action.uid`, `Action.name`, `Action.version`; `TestIntegration*` tests in `pkg/services/ngalert/actions/store/action_test.go` including cross-organisation isolation (FR-001)
- [X] T021 [US1] Implement library CRUD and validation for HTTP actions in `pkg/services/ngalert/actions/service.go`, enforcing the canonical rules of data-model.md for `Action.name`, `Action.type`, `Action.inputs`, `Action.settings.method`, `Action.settings.url`, `Action.settings.headers`, `Action.settings.body`, `Action.settings.bodyFormat`, `Action.settings.acceptedStatusCodes`, `Action.settings.timeoutSeconds`, `Action.settings.allowedDestinations`, `Action.quorum`, `Action.record_response_body` and the "Validation" list of section "Action" (uses the template checks of T024/T025 for "templates must parse" and "variable origin needs allowed destinations"); tests in `pkg/services/ngalert/actions/service_test.go` (FR-001, FR-002, FR-009) (depends on T020, T025)
- [X] T022 [US1] Implement secure-header handling in `pkg/services/ngalert/actions/service.go` per R7 and data-model.md `Action.secure_headers` and `Action.destination_binding`: encrypt with `secrets.Service` like contact-point secure settings, return only `secureFields`, keep a stored value when the name is omitted on update, clear it when a header is un-marked secure, require every secure value again when the binding changes, and refuse to hand a definition to the executor when the stored binding does not match; tests in `pkg/services/ngalert/actions/service_test.go` asserting no read path returns a value (FR-005, FR-006) (depends on T021)

### Backend — rendering

- [X] T023 [P] [US1] Implement template data and the placeholder collector in `pkg/services/ngalert/actions/render/render.go`: build the data of `contracts/permissions-and-config.md` "Template data for actions", parse with `text/template` and the notification template function set, rewrite the parse tree so each value-producing pipeline yields an opaque placeholder and records the real value (R5); secure values are never part of the data; tests in `pkg/services/ngalert/actions/render/render_test.go` (FR-003)
- [X] T024 [US1] Implement URL rendering in `pkg/services/ngalert/actions/render/url.go`: parse the skeleton, escape each value for the component it landed in, re-parse and refuse (`invalid_rendered_url`) when scheme, user-info, host shape, port, path-segment count or query-pair count differ from the skeleton; expose "which components can a value reach" for the save-time check of data-model.md `Action.settings.allowedDestinations`; table tests in `pkg/services/ngalert/actions/render/url_test.go` covering quotes, CR/LF, `/`, `?`, `@`, `#`, `..` and an absent label (FR-004, spec edge cases "Value injection", "Empty template value") (depends on T023)
- [X] T025 [US1] Implement header and body rendering plus the single `RenderRequest` entry point in `pkg/services/ngalert/actions/render/request.go`: static header names, values with CR, LF or NUL fail the run, body filled according to data-model.md `Action.settings.bodyFormat` (R5); tests in `pkg/services/ngalert/actions/render/request_test.go` (FR-004) (depends on T024)

### Backend — destinations and execution

- [X] T026 [P] [US1] Implement destination rules in `pkg/services/ngalert/actions/httpclient/destinations.go`: matching of a rendered origin against data-model.md `Action.settings.allowedDestinations` (implicit static origin when the list is empty), parsing of `denied_hosts` / `allowed_hosts`, and the built-in denials of R6 including IPv4-mapped forms; tests in `pkg/services/ngalert/actions/httpclient/destinations_test.go` (FR-009, FR-010)
- [X] T027 [US1] Implement the HTTP client in `pkg/services/ngalert/actions/httpclient/client.go`: dialer `Control` callback applying T026 to the address actually connected to, no environment proxy, redirect policy of R6 (hop limit, each hop checked, secure headers dropped on a different scheme/host/port), errors mapped to the reasons `destination_not_allowed_by_action`, `destination_denied_by_operator`, `too_many_redirects`; tests in `pkg/services/ngalert/actions/httpclient/client_test.go` with a resolver that changes its answer between lookups and a redirecting test server (FR-010, FR-011, FR-012) (depends on T026)
- [X] T028 [P] [US1] Implement run persistence in `pkg/services/ngalert/actions/store/run.go`: insert, compare-and-set `queued → running` with data-model.md `Run.claimed_by` / `Run.heartbeat_at`, heartbeat update, finish (final states only once), reschedule with `Run.attempt` / `Run.next_attempt_at`, select claimable runs, mark stale `running` rows failed; `TestIntegration*ActionRun*` tests in `pkg/services/ngalert/actions/store/run_test.go` with concurrent claimers proving one winner (data-model.md "State machine")
- [X] T029 [US1] Implement the single execution path in `pkg/services/ngalert/actions/executor.go` (R8): load definition (missing action → failed run with a clear reason, R3), render, attach decrypted secure headers after rendering, send through T027 with the action timeout, evaluate accepted status codes, read at most the body size fixed in `contracts/permissions-and-config.md`, honour data-model.md `Action.record_response_body`, and write the run record with masking per R7 and data-model.md `Run.request`, `Run.response_headers`, `Run.response_body`, `Run.error` (placeholders for secure values in raw, base64 and URL-encoded form; credential-bearing response headers masked) and `Run.response_status`, `Run.duration_ms`, `Run.state`, `Run.state_reason`; tests in `pkg/services/ngalert/actions/executor_test.go` including a target that echoes the secret (FR-002, FR-012, FR-042, FR-043) (depends on T022, T025, T027, T028)

### Backend — library API

- [X] T030 [US1] Declare the six routes of `contracts/http-api.md` "Actions" in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`, regenerate `pkg/services/ngalert/api/generated_base_api_response_actions.go`, implement the handlers in `pkg/services/ngalert/api/api_response_actions.go` (including `secureHeaders` on write, 409 on version mismatch, and Test with `{"sample": true}` or a real instance the caller can read — otherwise 404 — stored with `Run.trigger` = `test`) and add their evaluators to `pkg/services/ngalert/api/authorization.go`; tests in `pkg/services/ngalert/api/api_response_actions_test.go` and `pkg/services/ngalert/api/authorization_test.go` (FR-007, FR-008, FR-050) (depends on T014, T022, T029)

### Backend — attachments

- [X] T031 [P] [US1] Add `ResponseActions []ResponseActionAttachment` to `models.AlertRule` in `pkg/services/ngalert/models/alert_rule.go` with fields per data-model.md `Attachment.actionUid`, `Attachment.mode`, `Attachment.runOnResolve`, `Attachment.inputs`, `Attachment.runtimeInputs`, and include it in rule copy, fingerprint and diff helpers; tests in `pkg/services/ngalert/models/alert_rule_test.go` (R3)
- [X] T032 [US1] Map the `response_actions` column for `alert_rule` and `alert_rule_version` in `pkg/services/ngalert/store/rules/models.go` and `pkg/services/ngalert/store/rules/compat.go`, include the field in `pkg/services/ngalert/store/rules/deltas.go`, and add a "rules that attach action X" lookup (content filter followed by an exact check after parsing, as for `notification_settings`) in `pkg/services/ngalert/store/rules/alert_rule.go`; tests in the adjacent `_test.go` files (depends on T031)
- [X] T033 [US1] Implement attachment validation in `pkg/services/ngalert/actions/attachments.go` per the "Validation" paragraph of data-model.md section "Attachment" and `Attachment.actionUid`, `Attachment.mode`, `Attachment.inputs`, `Attachment.runtimeInputs` (error `alerting.actions.invalid-attachment`), and call it from every rule write path: `pkg/services/ngalert/api/validation/api_ruler_validation.go` / `pkg/services/ngalert/api/api_ruler.go` and `pkg/services/ngalert/provisioning/alert_rules.go`; the field is ignored on read and refused on write while the feature is off; tests in `pkg/services/ngalert/actions/attachments_test.go` and `pkg/services/ngalert/api/api_ruler_validation_test.go` (FR-017) (depends on T021, T032)
- [X] T034 [P] [US1] Carry attachments through the ruler and provisioning API types and conversions in `pkg/services/ngalert/api/tooling/definitions/cortex-ruler.go`, `pkg/services/ngalert/api/tooling/definitions/provisioning_alert_rules.go` and `pkg/services/ngalert/api/compat/compat.go`, and through HCL export in `pkg/services/ngalert/api/hcl/hcl.go`, with the snake-case / camel-case names of `contracts/http-api.md` "Attachments"; round-trip tests in `pkg/services/ngalert/api/compat/compat_test.go`, `pkg/services/ngalert/api/api_ruler_export_test.go` and `pkg/services/ngalert/api/hcl/hcl_test.go` (FR-017) (depends on T031)
- [X] T035 [P] [US1] Carry attachments through file provisioning in `pkg/services/provisioning/alerting/rules_types.go` with a test in `pkg/services/provisioning/alerting/rules_types_test.go` (FR-017) (depends on T031)
- [X] T036 [P] [US1] Add `responseActions` to `apps/alerting/rules/kinds/v0alpha1/alertRule_spec.cue` and `apps/alerting/rules/kinds/v1beta1/alertRule_spec.cue`, run `make gen-cue` and `make gen-apps`, and convert the field both ways in `pkg/registry/apps/alerting/rules/conversion.go` with a round-trip test next to it (R3) (depends on T031)
- [X] T037 [US1] Refuse deletion of an attached action in `pkg/services/ngalert/actions/service.go` (transaction: look up referencing rules with T032, answer `alerting.actions.in-use` with the count) and return `attachedRuleCount` on `GET /api/v1/alerting/actions/{uid}`; tests in `pkg/services/ngalert/actions/service_test.go` (FR-020) (depends on T030, T032)

### Backend — exactly-once automatic runs

- [X] T038 [P] [US1] Implement the episode ledger in `pkg/services/ngalert/actions/store/episode.go`: *Open* and *Close* as single conditional writes exactly as defined under "Transitions" of data-model.md section "Episode ledger" (`Episode ledger.sequence`, `Episode ledger.open`, `Episode ledger.fired_at`, `Episode ledger.resolved_at`), plus delete-by-rule; `TestIntegration*ActionEpisode*` tests in `pkg/services/ngalert/actions/store/episode_test.go` with simultaneous and late claimers on every database (FR-018)
- [X] T039 [US1] Implement `actions.Trigger` in `pkg/services/ngalert/actions/trigger.go` (R4): classify transitions (firing start, resolution, the episode-boundary decisions of R4 for NoData/Error, rule update/pause/delete and stale instances), and in **one transaction** claim the episode and insert one `queued` run per matching attachment (automatic mode for firing; `Attachment.runOnResolve` for resolution) with data-model.md `Run.dedup_key`, `Run.trigger` = `automatic`, `Run.on_resolve`, `Run.folder_uid`, `Run.instance_labels` and the resolved inputs in `Run.snapshot`; tests in `pkg/services/ngalert/actions/trigger_test.go` (FR-018, spec acceptance 3–5) (depends on T028, T038)
- [X] T040 [US1] Call the trigger after `ProcessEvalResults` in `pkg/services/ngalert/schedule/alert_rule.go` only when the rule has attachments and the trigger is installed (no database access for rules without attachments), and install it from `pkg/services/ngalert/ngalert.go`; tests in `pkg/services/ngalert/schedule/alert_rule_test.go` that a rule without attachments makes no trigger call and that repeated evaluations while firing create one run (plan.md "Performance Goals", SC-011) (depends on T039)
- [X] T041 [US1] Implement the dispatcher in `pkg/services/ngalert/actions/dispatcher.go`: loop that claims queued runs (T028), heartbeats while executing (T029), applies the retry policy of data-model.md "State machine" and R8 (automatic trigger, network error or 5xx only, delays from `contracts/permissions-and-config.md`), and marks stale `running` rows `failed` with `executor_stopped` without re-sending; start it as a background service from `pkg/services/ngalert/ngalert.go`; `testing/synctest` tests in `pkg/services/ngalert/actions/dispatcher_test.go` (FR-019, spec edge case "Simultaneous transitions on several replicas") (depends on T029, T039)
- [X] T042 [US1] Add the gated **Actions** navigation entry under Alerting in `pkg/services/navtree/navtreeimpl/navtree.go` (visible with `alert.actions:read`) and the SPA routes `/alerting/actions*` in `pkg/api/api.go` (depends on T005)

### Frontend

- [X] T043 [US1] Add action list/get/create/update/delete/test endpoints to `public/app/features/alerting/unified/api/responseActionsApi.ts` and matching MSW handlers to `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T044 [P] [US1] Build the library page `public/app/features/alerting/unified/components/response-actions/ActionsListPage.tsx` (list, empty state, delete with the "used by N rules" refusal, controls hidden without `alert.actions:write`) and register `/alerting/actions` behind the toggle in `public/app/features/alerting/routes.tsx`; test in `ActionsListPage.test.tsx` beside it (depends on T043)
- [X] T045 [US1] Build the HTTP action form `public/app/features/alerting/unified/components/response-actions/ActionForm.tsx` with pages `/alerting/actions/new` and `/alerting/actions/:uid/edit` in `public/app/features/alerting/routes.tsx`: inputs editor, method/URL/headers/body/body format, accepted status codes, timeout, allowed destinations, secure headers shown as "set" and never pre-filled, prompt to re-enter secure values when URL or allowed destinations change; client-side limits mirror data-model.md `Action.name`, `Action.inputs`, `Action.settings.timeoutSeconds` (server remains authoritative); test in `ActionForm.test.tsx` (FR-005, FR-006) (depends on T043)
- [X] T046 [P] [US1] Build `public/app/features/alerting/unified/components/response-actions/ActionTestPanel.tsx`: choose sample or real instance, show the `TestResult` (status, headers, body, masked values, error); test in `ActionTestPanel.test.tsx` (FR-008) (depends on T043)
- [X] T047 [US1] Add attachments to the rule form model and form ↔ API conversion in `public/app/features/alerting/unified/types/rule-form.ts`, `public/app/features/alerting/unified/utils/rule-form.ts` and `public/app/features/alerting/unified/components/rule-editor/alert-rule-form/formValuesToAppPlatform.ts`, with conversion tests in the adjacent `rule-form.test.ts` and `formValuesToAppPlatform.test.ts`
- [X] T048 [US1] Build `public/app/features/alerting/unified/components/rule-editor/ResponseActionsStep.tsx` (pick actions, fill inputs, Automatic/Manual, run on resolve, run-time inputs; limits per data-model.md section "Attachment" "Validation") and mount it in the Grafana-managed alert rule form under `public/app/features/alerting/unified/components/rule-editor/alert-rule-form/` only — not for recording or data-source-managed rules — behind the toggle; test in `ResponseActionsStep.test.tsx` (FR-016) (depends on T043, T047)

**Checkpoint**: User Story 1 is functional — quickstart.md Scenario 1 passes

---

## Phase 4: User Story 2 - See exactly what ran and debug it (Priority: P1)

**Goal**: Anyone who can read the rule sees every run with request, response and error, secrets masked, from the timeline, the rule's Runs tab and the organisation-wide Runs page.

**Independent Test**: quickstart.md Scenario 2 — a failed run is readable in three places, the secret is a placeholder everywhere, Copy as curl reproduces the request, a user without folder access gets 404.

### Backend

- [X] T049 [P] [US2] Add run queries to `pkg/services/ngalert/actions/store/run.go`: get by UID, paged list with the filters of `contracts/http-api.md` "List filters" restricted to a set of readable folder UIDs, and list by rule + labels hash; `TestIntegration*` tests in `pkg/services/ngalert/actions/store/run_test.go` using the indexes of data-model.md section "Run"
- [X] T050 [US2] Implement run reading in `pkg/services/ngalert/actions/runs.go`: access rule of R13 (`alert.actions:read` and rule read in data-model.md `Run.folder_uid` via `ngalert/accesscontrol.RuleService`; unreadable → not found; `Run.trigger` = `test` only with `alert.actions:write`), live `instance.currentState`, and the curl form built from the stored, already masked `Run.request`; tests in `pkg/services/ngalert/actions/runs_test.go` (FR-045, FR-046) (depends on T049)
- [X] T051 [US2] Declare and implement `GET /api/v1/alerting/action-runs`, `GET /api/v1/alerting/action-runs/{uid}`, `GET /api/v1/alerting/action-runs/{uid}/curl` and `GET /api/v1/alerting/rules/{ruleUid}/instances/{labelsHash}/response-events` (runs only at this stage) in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`, `pkg/services/ngalert/api/api_response_actions.go` and `pkg/services/ngalert/api/authorization.go`, regenerating the base API; tests in `pkg/services/ngalert/api/api_response_actions_test.go` that list, direct access and curl all answer 404 for an unreadable rule (FR-042, FR-044, FR-045) (depends on T050)
- [X] T052 [P] [US2] Implement retention in `pkg/services/ngalert/actions/retention.go` per data-model.md section "Retention": hourly, batched, guarded with `pkg/infra/serverlock`, started from `pkg/services/ngalert/ngalert.go`; deletes runs, their decisions and closed ledger rows now, other tables as their stories land; `testing/synctest` test in `pkg/services/ngalert/actions/retention_test.go` (FR-047)

### Frontend

- [X] T053 [US2] Add run list/get/curl and response-events endpoints to `public/app/features/alerting/unified/api/responseActionsApi.ts` and MSW handlers to `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T054 [P] [US2] Build `public/app/features/alerting/unified/components/response-actions/RunsListPage.tsx` (filters rule, action, state; paging) at `/alerting/actions/runs` in `public/app/features/alerting/routes.tsx`; test in `RunsListPage.test.tsx` (FR-044) (depends on T053)
- [X] T055 [P] [US2] Build `public/app/features/alerting/unified/components/response-actions/RunDetail.tsx` at `/alerting/actions/runs/:uid`: action, rule, instance, trigger, requester, request, response, truncation marker, duration, error, **Copy as curl**; a 404 renders "not found" without hinting at existence; test in `RunDetail.test.tsx` (FR-042, FR-046) (depends on T053)
- [X] T056 [P] [US2] Add the rule viewer tab `public/app/features/alerting/unified/components/rule-viewer/tabs/Runs.tsx` (with last-run status, shown on the rule detail page only) and register it in `public/app/features/alerting/unified/RuleViewer.tsx` behind the toggle; test in `Runs.test.tsx` (depends on T053)
- [X] T057 [P] [US2] Merge response events into the instance timeline in `public/app/features/alerting/unified/triage/instance-details/timelineUtils.ts` and `InstanceTimeline.tsx`; tests in `timelineUtils.test.ts` and `InstanceTimeline.test.tsx` (R14) (depends on T053)
- [X] T058 [US2] Add Viewer-role tests in `public/app/features/alerting/unified/components/response-actions/ViewerAccess.test.tsx` asserting the library, runs list and run detail render fully and offer no run, approve, create, edit, test or delete control (FR-049) (depends on T044, T054, T055)

**Checkpoint**: User Stories 1 and 2 work — quickstart.md Scenarios 1 and 2 pass (backend MVP)

---

## Phase 5: User Story 3 - Run an action on demand (Priority: P2)

**Goal**: A user with run permission on the rule's folder starts a manual action from the instance's **Run action** menu or from the notification's **Run** deep link.

**Independent Test**: quickstart.md Scenario 3 — one run with trigger `manual` and the Editor as requester; Viewer gets 403; unattached action or unknown instance gets 400 and nothing is sent.

### Backend

- [X] T059 [US3] Implement manual run requests in `pkg/services/ngalert/actions/manual.go`: action must be attached to the rule with data-model.md `Attachment.mode` = `manual`, the instance must currently exist for the rule in the state manager, caller-supplied inputs limited to `Attachment.runtimeInputs` and type-checked against `Action.inputs`, stored inputs otherwise; creates a `queued` run with `Run.requested_by` and `Run.trigger` = `manual`, or `link` when the request carries `source: "notification_link"` (see Notes, decision D2), executes it through the dispatcher path with no retry; tests in `pkg/services/ngalert/actions/manual_test.go` (FR-023, spec edge case "Manual run on a non-firing instance") (depends on T033, T041)
- [X] T060 [US3] Declare and implement `POST /api/v1/alerting/rules/{ruleUid}/actions/{actionUid}/run` with the status codes of `contracts/http-api.md` "Start a manual run" in `pkg/services/ngalert/api/tooling/definitions/response_actions.go` and `pkg/services/ngalert/api/api_response_actions.go`, authorised in `pkg/services/ngalert/api/authorization.go` with `alert.actions:run` evaluated against the rule's folder plus rule read (404 before 403); tests in `pkg/services/ngalert/api/api_response_actions_test.go` for Viewer, Editor, Editor without folder access, unattached action, automatic-only attachment and unknown instance (FR-021, FR-022, FR-050) (depends on T059)

### Frontend

- [X] T061 [US3] Add the start-run mutation to `public/app/features/alerting/unified/api/responseActionsApi.ts` and an MSW handler in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T062 [US3] Build `public/app/features/alerting/unified/components/rules/AlertInstanceRunAction.tsx` (menu of the rule's manual attachments, confirmation dialog showing what will run and for which alert, fields for run-time inputs, result link) and mount it in `public/app/features/alerting/unified/components/rules/AlertInstancesTable.tsx` and `public/app/features/alerting/unified/triage/instance-details/InstanceDetailsDrawer.tsx`; hidden without run permission on the rule's folder and for data-source-managed rules; test in `AlertInstanceRunAction.test.tsx` (FR-021) (depends on T061)
- [X] T063 [US3] Handle the notification deep link in `public/app/features/alerting/unified/components/rule-viewer/tabs/Instances.tsx`: when the URL carries `instance` and `runAction` (format in `contracts/response-links.md` "Buttons in notifications"), open the confirmation dialog of T062 for that instance after login and send `source: "notification_link"`; never start a run without the user's confirmation; test in `Instances.test.tsx` (FR-032, spec acceptance 4) (depends on T062)

**Checkpoint**: quickstart.md Scenario 3 passes

---

## Phase 6: User Story 4 - Acknowledge or silence from chat or email (Priority: P2)

**Goal**: Signed, time-bounded links in notifications let a person without a Grafana session acknowledge or silence one alert instance after confirming on a page served by Grafana.

**Independent Test**: quickstart.md Scenario 4 — GET changes nothing, Confirm creates one four-hour instance silence, repeating adds nothing, any altered token is refused, link mode Off refuses old links.

### Backend — settings and tokens

- [X] T064 [P] [US4] Implement organisation response settings in `pkg/services/ngalert/actions/store/settings.go` and `pkg/services/ngalert/actions/settings.go`: read with defaults, update data-model.md `Organisation response settings.links_mode`, generate the random key on first use and store it encrypted in `Organisation response settings.signing_key`, rotate it changing `Organisation response settings.signing_key_id`; the key is never returned; tests in `pkg/services/ngalert/actions/store/settings_test.go` and `pkg/services/ngalert/actions/settings_test.go` (FR-041, R11)
- [X] T065 [US4] Declare and implement `GET` / `PUT /api/v1/alerting/response-settings` and `POST /api/v1/alerting/response-settings/rotate-link-key` in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`, `pkg/services/ngalert/api/api_response_actions.go` and `pkg/services/ngalert/api/authorization.go` (`apiRequestGrants` is stored as given here and validated in T093); tests in `pkg/services/ngalert/api/api_response_actions_test.go` (depends on T064)
- [X] T066 [P] [US4] Implement token signing and verification in `pkg/services/ngalert/actions/links/token.go` per `contracts/response-links.md` "Link format" and data-model.md section "Response link (not stored)": `Response link.op`, `Response link.duration`, `Response link.scope`, `Response link.matchers`, `Response link.comment`, `Response link.exp`; constant-time comparison over the received payload bytes before decoding; expiry rounded to the hour at signing; tests in `pkg/services/ngalert/actions/links/token_test.go` that flip, add and remove every payload field and truncate the signature (FR-033, SC-005)
- [X] T067 [P] [US4] Implement stores for acknowledgements and link uses in `pkg/services/ngalert/actions/store/ack.go` and `pkg/services/ngalert/actions/store/link_use.go` with the uniqueness of data-model.md `Acknowledgement.link_use_id` and `Response link use.token_hash`, and `Acknowledgement.actor_name`, `Response link use.silence_id`, `Response link use.client_ip`, `Response link use.user_agent`; `TestIntegration*` tests beside them proving a repeated confirmation inserts nothing (FR-040)

### Backend — confirmation flow

- [X] T068 [US4] Implement link operations in `pkg/services/ngalert/actions/links/operations.go`: the ordered validation steps 1–7 of `contracts/response-links.md` "Endpoints"; `ack` writes one acknowledgement; `silence` creates one silence through `notifier.SilenceService` under the T013 identity with matchers by `Response link.scope` exactly as in the contract's "Effects" (instance scope resolved from the state manager and refused when unknown, never widened), comment prefix marking it as link-created; a repeat returns the earlier outcome while its silence is active; actor is the session user or a self-reported name stored as unverified; tests in `pkg/services/ngalert/actions/links/operations_test.go` (FR-036, FR-038, FR-039, FR-040) (depends on T064, T066, T067, T013)
- [X] T069 [US4] Implement the handlers and page in `pkg/services/ngalert/actions/links/handlers.go` and `pkg/services/ngalert/actions/links/page.html` (Go `html/template`, no scripts, no boot data): GET shows only the rule title and the effect and never changes anything; POST requires the short-lived nonce derived from the token; response headers and status codes per the contract; refusal pages give a plain reason and a link to the equivalent step in Grafana; per-client-address and per-organisation limits with `golang.org/x/time/rate` answering 429 with `Retry-After`; `linksMode = login_required` redirects to login and returns to the same URL, where a session is then mandatory (Notes, decision D3); tests in `pkg/services/ngalert/actions/links/handlers_test.go` including "three GETs change nothing", blind POST refused, and query-string parameters ignored (FR-032, FR-034, FR-035, FR-040) (depends on T068)
- [X] T070 [US4] Register `GET` and `POST /alerting/respond/{token}` as public routes in `pkg/api/api.go` (absent when the feature is off) and redact the token path segment from request logging in the logger middleware under `pkg/middleware/loggermw/`; test that the logged path contains no token (R11) (depends on T069)

### Backend — links in notifications

- [X] T071 [US4] Add the reserved annotation `__responseLinks__` to `InternalAnnotationNameSet` in `pkg/services/ngalert/models/alert_rule.go` (so users cannot set it on a rule) and populate it in `pkg/services/ngalert/state/compat.go` with the JSON object of `contracts/response-links.md` "Buttons in notifications" — only for firing alerts of rules with at least one attachment, when the feature is on and `linksMode` is not `off`; tests in `pkg/services/ngalert/state/compat_test.go` including a stable value between evaluations within the same hour (FR-031) (depends on T064, T066)
- [X] T072 [P] [US4] Strip `__responseLinks__` from alerts forwarded to external Alertmanagers in `pkg/services/ngalert/sender/router.go` (or the conversion it uses in `pkg/services/ngalert/sender/sender.go`); test in `pkg/services/ngalert/sender/router_test.go` (depends on T071)
- [ ] T073 [US4] Supply the link-signing callback and the preview callback (returns `{app_url}/alerting/respond/preview`, refused by T069) when the Alertmanager is created in `pkg/services/ngalert/notifier/alertmanager.go`, enforcing the argument rules of `contracts/response-links.md` "Template function `responseLink`", and bump `github.com/grafana/alerting` in `go.mod`. **Gated on the companion release of `github.com/grafana/alerting`** (plan.md Open Item 1): implement and unit-test the callback functions in `pkg/services/ngalert/actions/links/sign_callback.go` now; do the wiring and version bump only once the released module exposes the hook, and leave this task unchecked until then (FR-031, FR-037) (depends on T066)
- [X] T074 [US4] Extend the response-events endpoint (T051) in `pkg/services/ngalert/actions/runs.go` with acknowledgements and link-created silences, marking self-reported actors as unverified, and extend `pkg/services/ngalert/actions/retention.go` to delete acknowledgements and link uses; tests beside them (FR-038, FR-039) (depends on T067, T051, T052)

### Frontend

- [X] T075 [US4] Add response-settings query/mutations to `public/app/features/alerting/unified/api/responseActionsApi.ts` with MSW handlers, and build `public/app/features/alerting/unified/components/settings/ResponseLinksSettings.tsx` (On / Login required / Off, rotate key with a warning that issued links stop working), mounted in `public/app/features/alerting/unified/Settings.tsx` for users with `alert.actions.settings:read`; test in `ResponseLinksSettings.test.tsx` (FR-041)
- [X] T076 [P] [US4] Show acknowledgement and link-silence events, with an "unverified" marker for self-reported names, in `public/app/features/alerting/unified/triage/instance-details/timelineUtils.ts` and `InstanceTimeline.tsx`; tests in the adjacent test files (FR-039) (depends on T057)

**Checkpoint**: quickstart.md Scenario 4 passes through a webhook-style payload; default Slack/Teams/email buttons appear once T073 is unblocked

---

## Phase 7: User Story 5 - Require approval before an action runs (Priority: P2)

**Goal**: Runs of an approval-required action wait until enough distinct, non-requester approvers approve; then exactly what they were shown executes once.

**Independent Test**: quickstart.md Scenario 5 — self-approval refused, double approval counted once, edit while pending has no effect, one execution after quorum, reject and expiry are final.

### Backend

- [X] T077 [P] [US5] Implement decision persistence and the approval state changes in `pkg/services/ngalert/actions/store/decision.go`: insert with the uniqueness of data-model.md `Approval decision.user_uid` (with `Approval decision.decision`, `Approval decision.source`), conditional increment of `Run.approvals` while pending and unexpired, compare-and-set `pending_approval → queued` when `Run.approvals` reaches `Run.quorum`, and `pending_approval → rejected | cancelled | expired`, each clearing `Run.snapshot_secrets`; `TestIntegration*ActionApproval*` tests in `pkg/services/ngalert/actions/store/decision_test.go` with concurrent approvers on every database (FR-025, FR-026, SC-003)
- [X] T078 [US5] Create pending runs with a snapshot in `pkg/services/ngalert/actions/approvals.go` and use it from `pkg/services/ngalert/actions/trigger.go` and `pkg/services/ngalert/actions/manual.go`: when data-model.md `Action.requires_approval` is set, the run starts as `pending_approval` with `Run.quorum`, `Run.expires_at`, `Run.snapshot` (definition, resolved inputs, rendered request) and `Run.snapshot_secrets`; nothing is sent; automatic runs have no requester; tests in `pkg/services/ngalert/actions/approvals_test.go` (FR-024, FR-029) (depends on T077)
- [X] T079 [US5] Implement approve, reject, cancel and expire in `pkg/services/ngalert/actions/approvals.go` per R9: checks before any write (logged in, `alert.actions.runs:approve`, can read the rule, not `Run.requested_by`), one transaction for decision + counter + state change, "already approved" outcome on a unique-constraint hit, expiry applied on access and by a periodic sweep, requester-only cancel; `testing/synctest` tests in `pkg/services/ngalert/actions/approvals_test.go` (FR-025, FR-027, FR-028) (depends on T078)
- [X] T080 [US5] Execute approved runs from the snapshot in `pkg/services/ngalert/actions/executor.go`: use `Run.snapshot` and `Run.snapshot_secrets` instead of the current action, re-validate first (rule exists, action still attached, instance still exists for instance-bound operations) and otherwise close as `cancelled` with the reason, never retry, and return the result to the request that completed the quorum; tests in `pkg/services/ngalert/actions/executor_test.go` that an edit after the request does not change what is sent (FR-026, FR-029, spec edge case "Rule deleted or instance gone while a run is pending approval") (depends on T079)
- [X] T081 [US5] Enforce approval-related rules on the library in `pkg/services/ngalert/actions/service.go` and `pkg/services/ngalert/api/api_response_actions.go`: clearing `Action.requires_approval` or lowering `Action.quorum` needs `alert.actions.runs:approve` (data-model.md section "Action" "Validation"), and Test on an approval-required action returns `sent: false` with the rendered request only; tests in `pkg/services/ngalert/actions/service_test.go` and `pkg/services/ngalert/api/api_response_actions_test.go` (FR-007, FR-008) (depends on T030)
- [X] T082 [US5] Declare and implement `POST /api/v1/alerting/action-runs/{uid}/approve`, `/reject` and `/cancel` with the `ApprovalResult` outcomes and error ids of `contracts/http-api.md` in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`, `pkg/services/ngalert/api/api_response_actions.go` and `pkg/services/ngalert/api/authorization.go`, and include `decisions`, `quorum` and `expiresAt` in the Run response; tests in `pkg/services/ngalert/api/api_response_actions_test.go` (FR-030, FR-050) (depends on T079, T080)
- [X] T083 [US5] Send approval notifications from `pkg/services/ngalert/actions/approvals.go` per R9: through the contact point in data-model.md `Action.approval_receiver`, otherwise through the rule's own notification route, as a synthetic notification whose Approve / Reject entries are plain deep links to `/alerting/actions/runs/{runUid}` carrying no capability; validate `Action.approval_receiver` names an existing contact point on save in `pkg/services/ngalert/actions/service.go`; tests in `pkg/services/ngalert/actions/approvals_test.go` (FR-030) (depends on T078)

### Frontend

- [X] T084 [US5] Add approve/reject/cancel mutations to `public/app/features/alerting/unified/api/responseActionsApi.ts` with MSW handlers in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T085 [US5] Build `public/app/features/alerting/unified/components/response-actions/ApprovalPanel.tsx` and mount it in `RunDetail.tsx`: captured request with masked values, the alert's current state, decisions so far, time to expiry, Approve / Reject (approvers who are not the requester), Cancel (requester), "Already approved by you" shown as information not error, the execution result after the completing approval; test in `ApprovalPanel.test.tsx` (FR-027, FR-029) (depends on T084, T055)
- [X] T086 [P] [US5] Add **Requires approval**, quorum and approval contact point to `public/app/features/alerting/unified/components/response-actions/ActionForm.tsx` (lowering/disabling disabled without approve permission; choices per data-model.md `Action.quorum`), preview-only presentation in `ActionTestPanel.tsx`, and pending/rejected/cancelled/expired states in `RunsListPage.tsx`; extend the adjacent tests (depends on T084)

**Checkpoint**: quickstart.md Scenario 5 passes

---

## Phase 8: User Story 6 - Perform Grafana operations as an action (Priority: P3)

**Goal**: Built-in Grafana operations (create silence, add annotation, pause rule) run under the narrow actions identity; the general API request is admin-authored and admin-granted.

**Independent Test**: quickstart.md Scenario 6 — a Pause rule action pauses the rule and still runs after its author is disabled; an Editor cannot create an API request action; an Admin cannot grant `users:write`.

### Backend — built-in operations

- [X] T087 [US6] Validate Grafana actions in `pkg/services/ngalert/actions/service.go` per data-model.md paragraph "Grafana settings": `Action.settings.operation`, `Action.settings.scope`, `Action.settings.duration`, `Action.settings.comment`, `Action.settings.text`, `Action.settings.tags`; tests in `pkg/services/ngalert/actions/service_test.go` (FR-013)
- [X] T088 [P] [US6] Implement *Create silence* in `pkg/services/ngalert/actions/grafanaops/silence.go` through `notifier.SilenceService` with targets fixed from the run (instance or rule), never from templates; test in `silence_test.go` beside it (FR-013)
- [X] T089 [P] [US6] Implement *Add annotation* in `pkg/services/ngalert/actions/grafanaops/annotation.go` through the annotations repository, bound to the triggering rule; test in `annotation_test.go` (FR-013)
- [X] T090 [P] [US6] Implement *Pause rule* in `pkg/services/ngalert/actions/grafanaops/pause.go` through the rule store's pause update for the triggering rule only; test in `pause_test.go` (FR-013)
- [X] T091 [US6] Dispatch `Action.type` = `grafana` in `pkg/services/ngalert/actions/executor.go`: build the T013 identity with only the permissions the operation needs on the triggering rule's folder, call T088–T090, and write the same run record; tests in `pkg/services/ngalert/actions/executor_test.go` that the run succeeds with no author account and cannot touch another rule or folder (FR-014, spec acceptance 1–2) (depends on T087, T088, T089, T090)

### Backend — Grafana API request

- [X] T092 [US6] Require `alert.actions.grafana-api:write` to create, update or test an action with `Action.settings.operation` = `api_request` (data-model.md section "Action" "Validation") in `pkg/services/ngalert/actions/service.go` and `pkg/services/ngalert/api/api_response_actions.go`, and validate `Action.settings.method`, `Action.settings.path` and `Action.settings.body` templates; tests for Editor refusal on all three routes (FR-015) (depends on T087)
- [X] T093 [US6] Validate data-model.md `Organisation response settings.api_request_grants` on `PUT /api/v1/alerting/response-settings` in `pkg/services/ngalert/actions/settings.go`: fixed deny-list of permission prefixes from R10 and "only what the caller holds"; tests in `pkg/services/ngalert/actions/settings_test.go` (FR-015) (depends on T065)
- [X] T094 [US6] Add a context-identity authentication client in `pkg/services/authn/clients/response_actions.go` that accepts only an identity placed in the request context by the executor (never from headers, cookies or tokens) and register it with the authn service; tests in `pkg/services/authn/clients/response_actions_test.go` that an external request cannot select it (R10, FR-014)
- [X] T095 [US6] Implement the API-request operation in `pkg/services/ngalert/actions/grafanaops/api_request.go`: render the path with the T024 rules, require `/api/` or `/apis/`, normalise, apply the path deny-list of R10, remove organisation-switching headers, dispatch in-process to Grafana's router with the identity (built-in permissions plus grants) in the context, follow no redirects; wire it into `pkg/services/ngalert/actions/executor.go`; tests in `api_request_test.go` covering traversal, encoded separators and each denied area (FR-015, spec acceptance 4) (depends on T091, T093, T094)

### Frontend

- [X] T096 [US6] Add the Grafana action type to `public/app/features/alerting/unified/components/response-actions/ActionForm.tsx` (operation picker with per-operation fields; *Grafana API request* offered only with `alert.actions.grafana-api:write`); extend `ActionForm.test.tsx` (depends on T045)
- [X] T097 [P] [US6] Add the API-request grant list editor to `public/app/features/alerting/unified/components/settings/ResponseLinksSettings.tsx` with the server's refusal shown inline; extend its test (depends on T075)

**Checkpoint**: quickstart.md Scenario 6 passes

---

## Phase 9: User Story 7 - Control and observe the feature (Priority: P3)

**Goal**: Operators cap executions, observe the feature and can switch it off completely.

**Independent Test**: quickstart.md Scenario 7 — runs beyond the cap fail with `rate_limited` without sending; with the feature off nothing runs, nothing renders, routes and links refuse, and rules behave as before.

- [X] T098 [P] [US7] Implement the per-organisation minute window in `pkg/services/ngalert/actions/store/rate.go` and `pkg/services/ngalert/actions/ratelimit.go` as a conditional increment per data-model.md `Rate window.window_start` and `Rate window.count`; `TestIntegration*` test with concurrent increments and a `testing/synctest` test for window roll-over; delete old windows in `pkg/services/ngalert/actions/retention.go` (FR-052)
- [X] T099 [US7] Apply the cap in `pkg/services/ngalert/actions/executor.go` before sending: over the cap (or cap 0) the run ends `failed` with reason `rate_limited` and nothing is sent; tests in `pkg/services/ngalert/actions/executor_test.go` (FR-052, spec acceptance 2) (depends on T098)
- [X] T100 [US7] Add the four metrics of `contracts/permissions-and-config.md` "Metrics" in `pkg/services/ngalert/metrics/response_actions.go`, registered through `pkg/services/ngalert/metrics/ngalert.go` following `contribute/backend/instrumentation.md`, and record them from `actions/executor.go`, `actions/approvals.go` and `actions/links/handlers.go`; test that only the fixed label values occur (FR-053) (depends on T099)
- [X] T101 [US7] Emit the single `info` log line per finished run from logger `ngalert.actions` in `pkg/services/ngalert/actions/executor.go` with exactly the fields of `contracts/permissions-and-config.md` "Log line"; test that no URL, header, body or error text is logged (FR-053) (depends on T100)
- [X] T102 [P] [US7] Register the usage statistics of `contracts/permissions-and-config.md` "Usage statistics" with the alerting usage-stats collector in `pkg/services/ngalert/ngalert.go`, backed by count queries in `pkg/services/ngalert/actions/store/stats.go`; test beside the store (FR-053)
- [X] T103 [US7] Add a switched-off regression test in `pkg/services/ngalert/actions/gating_test.go` (and cases in `pkg/services/ngalert/api/api_response_actions_test.go`) covering toggle off **and** operator switch off: no trigger installed, no dispatcher or retention loop, every `/api/v1/alerting/…` route of this feature and `/alerting/respond/{token}` refuse, no `__responseLinks__` annotation, attachments ignored on read and refused on write, navigation entry absent (FR-051, SC-011, spec acceptance 1 and 3)
- [X] T104 [P] [US7] Add a frontend test `public/app/features/alerting/unified/components/response-actions/FeatureOff.test.tsx` that with the toggle off no route, rule-editor step, Runs tab, Run action menu or settings card renders

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, generated artefacts and whole-feature verification

- [X] T105 [P] Write user documentation under `docs/sources/alerting/` following `docs/AGENTS.md`: a new `docs/sources/alerting/configure-notifications/response-actions/` section (library, attaching to rules, approvals, run history, response links and who can use them, choosing allowed destinations, operator settings, remote Alertmanager limitation of R12, recipes for common automation tools) and the `responseLink` function in the notification template reference under `docs/sources/alerting/configure-notifications/template-notifications/` (FR-054)
- [X] T106 Run `make swagger-gen` and the alerting API tooling so the OpenAPI specification contains every route of `contracts/http-api.md`, and `make gen-go` if service construction changed
- [X] T107 Run `make i18n-extract` after wrapping every new frontend string with the i18n helpers; `pnpm lint`, `pnpm typecheck`, `pnpm prettier:write`
- [X] T108 [P] Add a secret read-path test `pkg/services/ngalert/actions/secrets_readpath_test.go` that creates an action with a known secure value and asserts the value is absent from every API response, export (JSON, YAML, HCL), provisioning read-back, test result, run record, curl output, error and captured log output (SC-006)
- [X] T109 [P] Add a role × folder matrix test `pkg/services/ngalert/api/api_response_actions_authz_test.go` over Viewer / Editor / Admin / custom roles and readable / unreadable folders for every route of `contracts/http-api.md` (SC-007, FR-050)
- [X] T110 [P] Add a Playwright path `e2e-playwright/alerting-suite/response-actions.spec.ts` (create action → test → attach → run recorded), following `e2e-playwright/alerting-suite/AGENTS.md`
- [X] T111 Run the "Automated checks" block of `specs/001-alert-response-actions/quickstart.md` and `make lint-go`; fix what fails
- [X] T112 Walk through Scenarios 1–7 of `specs/001-alert-response-actions/quickstart.md` manually and record deviations in the pull request description
- [X] T113 Perform the high-availability check of `specs/001-alert-response-actions/quickstart.md` (three replicas, one PostgreSQL) for SC-002 and SC-003 and record the counts in the pull request description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **User stories (Phases 3–9)**: all depend on Foundational; see below for dependencies between stories
- **Polish (Phase 10)**: depends on the stories being delivered

### User Story Dependencies

```text
Foundational
 ├── US1 (P1)  library, attachments, automatic runs
 │    ├── US2 (P1)  run records are produced by US1; US2 exposes them
 │    ├── US3 (P2)  needs attachments and the executor
 │    │    └── US5 (P2)  needs automatic (US1) and manual (US3) run creation; UI mounts in US2's run detail
 │    ├── US6 (P3)  needs the executor; API-request grants need US4's settings API (T065)
 │    └── US7 (P3)  cap, metrics and log line hook into the executor; link metric needs US4
 └── US4 (P2)  independent of the library for acknowledge/silence; only the Run entries of the
               annotation (T071) and timeline merge (T074, T076) touch US1/US2 code
```

- **US1**: after Foundational. No dependency on other stories.
- **US2**: after US1 (T029 writes the records it reads).
- **US3**: after US1 (T033, T041). Frontend T063 builds on T062 only.
- **US4**: after Foundational. T074 and T076 additionally need US2's T051/T052/T057; the rest is testable without any action existing.
- **US5**: after US1 and US3; frontend after US2's T055.
- **US6**: after US1; T093 and T097 after US4's T065 and T075.
- **US7**: after US1; T100's link and approval counters after US4 and US5 (add those call sites when the stories exist).

### Within Each User Story

- Store → service → API → wiring, then frontend API slice → components
- Tasks that edit the same file (`service.go`, `executor.go`, `response_actions.go` definitions, `api_response_actions.go`, `responseActionsApi.ts`, `ActionForm.tsx`) are sequential even across stories
- Every task ships its tests; a story is complete when its quickstart scenario passes

### Parallel Opportunities

- Phase 1: T002, T003, T004 alongside T001
- Phase 2: T007, T011, T013, T016, T017, T019 in parallel; T008 → T009 → T010 are one file and sequential
- US1: three independent backend tracks after Foundational — library (T020 → T021 → T022), rendering (T023 → T024 → T025), destinations (T026 → T027) — plus T028, T031 and T038; after T031: T034, T035, T036 in parallel; frontend T044 and T046 in parallel after T043
- US2: T049 and T052 in parallel; T054, T055, T056, T057 in parallel after T053
- US4: T064, T066, T067 in parallel; T072 beside T073
- US5: T077 first; T086 beside T085
- US6: T088, T089, T090 in parallel
- US7: T098, T102, T104 in parallel; T099 → T100 → T101 share `executor.go` and are sequential
- US4 can be staffed in parallel with US1–US3 from the end of Phase 2

---

## Parallel Example: User Story 1

```bash
# Independent backend tracks right after Foundational:
Task: "T020 Implement action persistence in pkg/services/ngalert/actions/store/action.go"
Task: "T023 Implement template data and the placeholder collector in pkg/services/ngalert/actions/render/render.go"
Task: "T026 Implement destination rules in pkg/services/ngalert/actions/httpclient/destinations.go"
Task: "T028 Implement run persistence in pkg/services/ngalert/actions/store/run.go"
Task: "T031 Add ResponseActions to models.AlertRule in pkg/services/ngalert/models/alert_rule.go"
Task: "T038 Implement the episode ledger in pkg/services/ngalert/actions/store/episode.go"

# Once T031 is merged, the attachment surfaces:
Task: "T034 Carry attachments through ruler/provisioning API types, compat and HCL"
Task: "T035 Carry attachments through file provisioning in pkg/services/provisioning/alerting/rules_types.go"
Task: "T036 Add responseActions to the AlertRule CUE kinds and conversion.go"
```

## Parallel Example: User Story 4

```bash
Task: "T064 Implement organisation response settings (store/settings.go, settings.go)"
Task: "T066 Implement token signing and verification in pkg/services/ngalert/actions/links/token.go"
Task: "T067 Implement stores for acknowledgements and link uses"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2, backend then frontend)

1. Phase 1 and Phase 2 (toggle stays off by default)
2. Phase 3 backend (T020–T042) → validate quickstart.md Scenario 1 through the API
3. Phase 4 backend (T049–T052) → Scenario 2 through the API. This is delivery step (1) of research.md R17 and is the smallest useful backend change
4. Phase 3 and 4 frontend (T043–T048, T053–T058) as a separate change
5. **Stop and validate** Scenarios 1 and 2 end to end

US1 alone is the nominal MVP, but US2 is also P1 and is what makes US1's runs visible; they are best released together.

### Incremental Delivery

Following research.md R17, each step is a backend change followed by a frontend change:

1. US1 + US2 → automatic runs with a record (MVP)
2. US3 → manual runs
3. US4 → response links and settings (can be developed in parallel with 1–2)
4. US5 → approvals
5. US6 → built-in Grafana actions, then the API-request operation (T092–T095, T097) last
6. US7 → cap, telemetry, switched-off regression (T103 can be started as soon as US1 exists and extended per story)
7. Polish → documentation and whole-feature verification

Per `AGENTS.md`: no `git push` without explicit human approval, and frontend and backend changes go in separate pull requests.

### Parallel Team Strategy

After Phase 2: developer A takes the library/rendering/destinations tracks of US1, developer B takes attachments and exactly-once (T031–T041), developer C takes US4 backend, a frontend developer starts T043 against MSW handlers.

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- Decisions taken while generating tasks (nobody was available to ask):
  - **D1 — Tests are included, co-located with implementation** rather than as a fail-first phase; see the **Tests** line at the top.
  - **D2 — How a run from a notification's Run link is labelled**: plan.md (Design Overview 8) records such runs with trigger `link`, but `contracts/http-api.md` defines no way for the server to learn it. T059/T063 add an optional `source: "notification_link"` field to the start-run body. It affects only the recorded `Run.trigger`; permission checks are identical. The contract should be updated to match when T059 is implemented.
  - **D3 — `login_required` link mode** is implemented by redirecting to login and returning to the same `/alerting/respond/{token}` page, which then requires a session (T069), instead of adding a separate in-application confirmation page and endpoint that no contract defines.
  - **D4 — All seven tables are created in Phase 2** (T008–T010) rather than per story, because they share one migration file and several are used by more than one story.
  - **D5 — Secret masking is part of US1** (T029), not US2: records must never be stored unmasked. US2 covers reading them.
- Open items from plan.md that tasks carry forward: T073 is blocked on the `github.com/grafana/alerting` companion release; T093–T095 need the Access Control review of the deny-lists and of the context-identity client before merge; the no-proxy behaviour of T027 is to be confirmed with operators.
- Infrastructure-as-code provider resources are tracked outside this repository (spec.md "Other assumptions") and have no task here.
- Comments in code only where they explain why; no links in comments (`AGENTS.md`).
