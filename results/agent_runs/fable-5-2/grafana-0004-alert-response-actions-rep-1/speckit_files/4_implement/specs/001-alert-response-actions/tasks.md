---

description: "Task list for Alert Response Actions (Fix it from the alert)"
---

# Tasks: Alert Response Actions ("Fix it from the alert")

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The feature documents ask for them: plan.md (Constitution Check, "Tests for new functionality") and quickstart.md ("Tests that must exist and pass before the feature is called done") name the guarantees that must be covered. Go tests use `testing/synctest` for anything time-dependent (no sleeps); tests that need the SQL matrix are named `TestIntegration*`; frontend tests follow `public/app/features/alerting/unified/TESTING.md` and the `frontend-testing-strategy` skill.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Backend: `pkg/services/ngalert/actions/` (new package) and the existing `pkg/services/ngalert/` sub-packages, per plan.md "Source Code".
- Frontend: `public/app/features/alerting/unified/` (shortened below to `…/unified/`).
- Design documents are referred to by file name (`data-model.md`, `research.md` R-numbers, `contracts/*.md`); they live in `specs/001-alert-response-actions/`.
- Field constraints are **not** repeated in tasks. A citation such as data-model.md `Action.name` means: implement that field exactly as the table row of that entity in data-model.md defines it. Entity names used in citations are the data-model.md headings: `Action`, `HTTP settings`, `Grafana settings`, `Action input`, `Attachment`, `Episode latch`, `Run`, `Approval decision`, `Acknowledgement`, `Link use`, `Counter`, `Org response settings`.
- Tasks whose path starts with `github.com/grafana/alerting:` are done in that external repository (research.md R10), not in this checkout.

## Decisions made while generating tasks

Nobody was available to answer questions; these choices were made here.

1. **Test tasks are included** and sit in each story next to the code they cover (reason above). They are not a strict test-first gate, except the concurrency guarantees (T046, T105), which are written before the code they protect.
2. **Backend and frontend tasks are kept apart** inside each story (separate subsections) because `AGENTS.md` requires separate pull requests. Every backend task is inert while the toggle is off.
3. **Pieces shared by several stories go in the earliest phase that needs them**: metrics and the audit logger are created in Phase 2 and called from each story; the service identity is created in US3 (link silences need it) and reused by US6; the sweeper is created in US1 and extended in US2 and US5; the org response-buttons API is in US3 and its settings-page switch in US8.
4. **The upstream module change (research.md R10) is scheduled as the first tasks of US3 and US7.** Everything on this repository's side of those stories is written against a provider interface declared locally (T079), so it can be built and unit-tested before the upstream release; only the wiring tasks (T092, T132) wait for the dependency bump.
5. **Posting outcomes to the chat thread (FR-041)** is not tasked: research.md R18 defers it to an upstream follow-up, and FR-041 allows timeline-only where the contact point cannot post replies. Outcomes appear on the timeline (T096).
6. **data-model.md is authoritative where documents differ**: research.md R14 writes the approval index as `(run_id, user_id)`; data-model.md `Approval decision.user_uid` is used.
7. **Terraform provider resources** are out of scope (spec.md Assumptions) and have no tasks.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The switches and settings everything else is gated on

- [X] T001 Add the `alertingResponseActions` feature toggle (public preview, off by default, alerting squad owner, frontend-exposed) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` (research.md R19)
- [X] T002 [P] Add `UnifiedAlertingResponseActionsSettings` and its parsing from `[unified_alerting.response_actions]` in `pkg/setting/setting_unified_alerting.go`, with every key, default and startup-stopping validation listed in contracts/configuration-and-permissions.md "Operator settings"
- [X] T003 [P] Add the `[unified_alerting.response_actions]` section with commented defaults to `conf/defaults.ini` and `conf/sample.ini`, matching contracts/configuration-and-permissions.md
- [X] T004 Add table tests for defaults and for each invalid value (non-positive duration, cap below 1, unparsable CIDR) in `pkg/setting/setting_unified_alerting_test.go`
- [X] T005 [P] Create the package skeleton `pkg/services/ngalert/actions/` with sub-packages `store/`, `render/`, `httpguard/`, `grafanaops/`, `identity/`, `links/` (one `doc.go` each stating the package's responsibility from plan.md "Source Code")

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permissions, schema, models, stores, the inert service and API shell, and the frontend shell that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Backend

- [X] T006 [P] Add the action constants `alert.actions:read`, `alert.actions:write`, `alert.actions:approve` and `alert.actions:run` (folder-scoped) in `pkg/services/accesscontrol/models.go` (research.md R17)
- [X] T007 Add the fixed roles `fixed:alerting.actions:reader`, `fixed:alerting.actions:writer`, `fixed:alerting.actions:approver` with the permissions and basic-role grants of contracts/configuration-and-permissions.md "Fixed roles", and include each in the matching aggregate alerting role, in `pkg/services/ngalert/accesscontrol/roles.go`; extend `pkg/services/ngalert/accesscontrol/roles_test.go`
- [X] T008 [P] Define the domain types and typed errors in `pkg/services/ngalert/actions/models.go`: Action, HTTP settings, Grafana settings, Action input, Attachment, Run (with state, trigger, event, source and reason enums), Approval decision, Acknowledgement, Link use — field sets and enum values per data-model.md `Action.type`, `Grafana settings.operation`, `Action input.type`, `Attachment.mode`, `Episode latch.state`, `Run.event`, `Run.trigger`, `Run.source`, `Run.state`, `Run.reason`, `Approval decision.decision`, `Approval decision.surface`, `Acknowledgement.source`, `Link use.operation`; include the Run state-transition table from data-model.md "States" as a function `CanTransition(from, to)`
- [X] T009 Create the migration in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` for tables `alert_action`, `alert_action_episode`, `alert_action_run` and `alert_action_approval` with the column types, nullability and indexes of data-model.md `Action.uid`, `Action.name`, `Action.description`, `Action.settings`, `Action.secure_headers`, `Action.requires_approval`, `Action.quorum`, `Action.version`, `Episode latch.rule_uid`, `Episode latch.action_uid`, `Episode latch.instance_hash`, `Run.uid`, `Run.action_uid`, `Run.action_name`, `Run.rule_uid`, `Run.folder_uid`, `Run.instance_hash`, `Run.expires_at`, `Run.deadline_at`, `Approval decision.run_id`, `Approval decision.user_uid`, every index listed under each of those entities, and the remaining unconstrained columns of the same tables (ids, `org_id`, timestamps, result columns) as listed there
- [X] T010 Extend the same migration in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` with tables `alert_action_ack`, `alert_action_link_use`, `alert_action_counter` (data-model.md `Acknowledgement.rule_uid`, `Acknowledgement.instance_hash`, `Acknowledgement.actor_uid`, `Acknowledgement.actor_name`, `Link use.token_hash`, `Link use.rule_uid`, `Link use.instance_hash`, `Link use.silence_id`, `Link use.silence_ends_at`, `Link use.actor_name`, `Counter.scope`, `Counter.window_start`, `Counter.count`, and their indexes) and the `response_actions` column on `alert_rule` and `alert_rule_version` (data-model.md "Attachment")
- [X] T011 Register the new migration in `pkg/services/sqlstore/migrations/migrations.go` next to the other `ualert` migrations
- [X] T012 [P] Implement the action store in `pkg/services/ngalert/actions/store/action.go`: get, list (filters `type`, `query`), insert, update with optimistic concurrency on data-model.md `Action.version`, delete, count of rules referencing an action; every query filters on `org_id` (FR-053) and name/uid conflicts surface as typed errors (data-model.md `Action.uid`, `Action.name`)
- [X] T013 [P] Implement the run store in `pkg/services/ngalert/actions/store/run.go`: insert, get by uid, and `Transition(runID, from, to, fields)` as a conditional `UPDATE … WHERE state = ?` returning whether one row changed (data-model.md `Run.state`, "States"); JSON mapping for data-model.md `Run.snapshot`, `Run.attempts`, `Run.request`, `Run.response_headers`, `Run.instance_labels`
- [X] T014 [P] Implement the counter store in `pkg/services/ngalert/actions/store/counter.go`: `TakeSlot(scope, window, limit)` as insert-if-absent followed by the conditional increment of research.md R13, and `DeleteOlderThan` (data-model.md `Counter.scope`, `Counter.window_start`, `Counter.count`)
- [X] T015 [P] Implement the org response settings store on `kvstore` in `pkg/services/ngalert/actions/store/orgsettings.go` (namespace and keys per data-model.md `Org response settings.buttons_enabled`, `Org response settings.links_valid_after`, `Org response settings.service_account_id`)
- [X] T016 [P] Define the four metrics of contracts/configuration-and-permissions.md "Metrics" in `pkg/services/ngalert/actions/metrics.go` after reading `contribute/backend/instrumentation.md`, and register them from `pkg/services/ngalert/metrics/ngalert.go`
- [X] T017 [P] Add the audit and run loggers in `pkg/services/ngalert/actions/audit.go`: one helper per event of contracts/configuration-and-permissions.md "Logs" on `ngalert.actions.audit`, one per-run info entry on `ngalert.actions`, with field allow-lists so that secure values, bodies and tokens cannot be passed (FR-057, FR-058)
- [X] T018 Create `pkg/services/ngalert/actions/service.go` with the `Service` struct, its constructor (stores, settings, feature toggles, secrets, access control, metrics, loggers) and `Enabled()` returning true only when the toggle and `enabled` setting are both on (research.md R19)
- [X] T019 Wire the service in `pkg/services/ngalert/ngalert.go` (construct stores and service, pass to the API) and run `make gen-go` if provider sets change
- [X] T020 Declare the routes and request/response models of contracts/http-api.md (Library, Runs, Acknowledgements, Org settings) in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`, generate `pkg/services/ngalert/api/generated_base_api_response_actions.go` with the ngalert API tooling, and run `make swagger-gen`
- [X] T021 Add `pkg/services/ngalert/api/api_response_actions.go` with a handler struct implementing the generated interface (each method answering 404 while `Service.Enabled()` is false and 501 otherwise), register it in `pkg/services/ngalert/api/api.go`, and add an evaluator for every new route in `pkg/services/ngalert/api/authorization.go` per the Permission columns of contracts/http-api.md
- [X] T022 [P] Add `TestIntegrationResponseActionsStores` in `pkg/services/ngalert/actions/store/store_integration_test.go` (with a `main_test.go` like `pkg/services/ngalert/store/rules/main_test.go`): migration applies; action uid/name uniqueness per org; version conflict; run `Transition` succeeds once under N concurrent sessions; `TakeSlot` grants exactly the cap under concurrency (quickstart.md "Rate cap across replicas"); cross-org identifiers are not found

### Frontend

- [X] T023 [P] Add TypeScript types for Action, Action input, Attachment, Run, Approval, Acknowledgement and Org settings from contracts/http-api.md in `public/app/features/alerting/unified/types/response-actions.ts`, and add `response_actions` to the Grafana rule DTOs in `public/app/types/unified-alerting-dto.ts`
- [X] T024 Create `public/app/features/alerting/unified/api/responseActionsApi.ts` injecting RTK Query endpoints into `alertingApi` for every route of contracts/http-api.md (Library, Runs, Acknowledgements, Org settings) with cache tags per resource
- [X] T025 [P] Add MSW handlers and fixtures for those routes in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts` and register them with the alerting mock server
- [X] T026 [P] Add `public/app/features/alerting/unified/utils/response-actions.ts` with `isResponseActionsEnabled()` (reads `config.featureToggles.alertingResponseActions`) and permission helpers for the four `alert.actions:*` actions, extending `…/unified/utils/access-control.ts` with the new action names
- [X] T027 Add the `/alerting/response-actions`, `/alerting/response-actions/new`, `/alerting/response-actions/:uid/edit`, `/alerting/response-actions/runs`, `/alerting/response-actions/runs/:uid` and `/alerting/response-actions/run` routes (lazy, gated on toggle and `alert.actions:read`) in `public/app/features/alerting/routes.tsx`
- [X] T028 Add the "Response actions" navigation entry under Alerting, shown only when the feature is enabled and the user holds `alert.actions:read`, in `pkg/services/navtree/navtreeimpl/navtree.go` (test in `pkg/services/navtree/navtreeimpl/navtree_test.go`), and serve the SPA index for the new paths in `pkg/api/api.go`

**Checkpoint**: Foundation ready — toggle off shows nothing and every new route answers 404; toggle on shows an empty shell. User story implementation can begin.

---

## Phase 3: User Story 1 - Build, test and automatically run an HTTP action (Priority: P1) 🎯 MVP

**Goal**: An author creates an HTTP action with secure headers, tests it against an alert instance, attaches it to a rule in Automatic mode, and it runs exactly once per instance per firing episode with retries.

**Independent Test**: quickstart.md scenario 1 — create an HTTP action pointing at a test receiver, attach it in Automatic mode, keep the rule firing over many evaluations; the receiver gets exactly one request per instance with the instance's label values and `X-Grafana-Action-Run-Id`; resolve and re-fire gives one more.

### Backend: request rendering and outbound client

- [X] T029 [P] [US1] Implement the URL template parser and positional escaper in `pkg/services/ngalert/actions/render/url.go`: classify each template action by URL position, refuse or escape per contracts/action-templating.md "Where template expressions may appear", attach escapers by walking the parse tree, re-parse after render and fail with `url_changed` (research.md R6; data-model.md `HTTP settings.url`)
- [X] T030 [P] [US1] Implement template data and rendering in `pkg/services/ngalert/actions/render/render.go`: the data fields of contracts/action-templating.md "Template data", the notification-template function set plus `toJson`, header rendering that fails on CR/LF, missing label renders empty, missing required input fails with `missing_input:<name>` before sending; secure values are never in the data (FR-003, FR-004; data-model.md `HTTP settings.headers`, `HTTP settings.body`, `Run.reason`)
- [X] T031 [P] [US1] Implement the lint check in `pkg/services/ngalert/actions/render/lint.go`: warn when a body with a JSON content type inserts `.Labels`, `.Annotations`, `.Values` or `.Inputs` without `toJson` (contracts/action-templating.md "toJson")
- [X] T032 [P] [US1] Add table tests with hostile label, annotation and input values in every URL position, in headers and with `toJson`, plus template syntax inside values, in `pkg/services/ngalert/actions/render/render_test.go` (quickstart.md "Templating")
- [X] T033 [P] [US1] Implement the guarded client in `pkg/services/ngalert/actions/httpguard/client.go`: `net.Dialer.Control` check of the connected address against built-in blocks and the operator's `denied_destinations`, `allowed_destinations`, `only_allowed_destinations`; IPv4-mapped unwrapping; no automatic redirects; proxy and TLS configuration matching `pkg/services/notifications/webhook.go`; pre-resolution check when a proxy is in effect (research.md R7, FR-008)
- [X] T034 [US1] Implement manual redirect following in `pkg/services/ngalert/actions/httpguard/redirect.go`: up to `max_redirects`, full destination check per hop, secure headers dropped when scheme, host or port differ from the configured ones, and bounded response reading (4 KiB kept plus bounded drain under the action deadline) (FR-007, FR-008, FR-046; data-model.md `Run.response_body`)
- [X] T035 [P] [US1] Add `httpguard` tests against local servers in `pkg/services/ngalert/actions/httpguard/client_test.go`: blocked address, name resolving to a blocked address, redirect to a blocked address, redirect limit, secure headers dropped on host change, oversized and slow bodies (quickstart.md "Destination rules")

### Backend: library, secure headers, executor, Test

- [X] T036 [P] [US1] Implement secure-header encryption, decryption and the read-side `name → true` projection with `secrets.Service` in `pkg/services/ngalert/actions/secure.go`, including the keep-if-omitted / remove-if-null merge of contracts/http-api.md "Action object" (research.md R8; data-model.md `Action.secure_headers`)
- [X] T037 [P] [US1] Implement masking in `pkg/services/ngalert/actions/masking.go`: the header-name rules and secure-value substitution of contracts/action-templating.md "Masking in run records", applied to request, response headers, response body and URL (data-model.md `Run.request`, `Run.response_headers`, `Run.response_body`)
- [X] T038 [P] [US1] Implement the per-org execution limiter in `pkg/services/ngalert/actions/ratelimit.go` on the counter store with scope `org:<id>` and `max_executions_per_minute`; a refused run is recorded `failed` / `rate_limited`, never queued (research.md R13, FR-023; data-model.md `Counter.scope`)
- [X] T039 [US1] Implement action validation in `pkg/services/ngalert/actions/validate.go` for create and update: data-model.md `Action.uid`, `Action.name`, `Action.type`, `Action.inputs`, `Action.requires_approval`, `Action.quorum`, `Action.approval_contact_point`, `Action input.name`, `Action input.type`, `Action input.default`, `Action input.required`, `HTTP settings.method`, `HTTP settings.url`, `HTTP settings.headers`, `HTTP settings.body`, `HTTP settings.acceptedStatusCodes`, `HTTP settings.timeoutSeconds`; map failures to the `400` cases of contracts/http-api.md "Library errors"
- [X] T040 [US1] Implement library CRUD in `pkg/services/ngalert/actions/service.go`: create, get (with `attachedRuleCount`), list, update (current `Action.version` required; secure headers must be resent when the URL's scheme or host changes, FR-006), delete refused while attached with the rule count (FR-014); emit audit events (data-model.md "Rules on change", `Action.version`, `Action.created_by`)
- [X] T041 [US1] Implement the executor in `pkg/services/ngalert/actions/executor.go`: bounded worker pool and queue (`executor_saturated` when full), take the rate slot before `running`, render, send through `httpguard` with `User-Agent`, `X-Grafana-Action-Run-Id` and `X-Grafana-Action-Attempt`, evaluate accepted status codes, retry automatic runs on connection error or 5xx after about 2 s and 10 s with jitter, append each attempt, set the deadline, mask, record the final state, increment metrics and write the per-run log (research.md R5, R9; FR-019, FR-045; data-model.md `Run.attempts`, `Run.deadline_at`, `Run.reason`, `Run.requested_at`)
- [X] T042 [US1] Implement Test in `pkg/services/ngalert/actions/service.go`: saved and unsaved definitions, built-in sample instance or a real instance the caller can read (rule access check), run created with trigger `test` and executed through the executor so destination rules, masking, rate limit and recording apply (FR-013; contracts/http-api.md "Test"; data-model.md `Run.trigger`, `Run.rule_uid`)
- [X] T043 [US1] Implement the library handlers (`GET/POST /actions`, `GET/PUT/DELETE /actions/{uid}`, `POST /actions/{uid}/test`, `POST /actions/test`, `POST /actions/lint`) in `pkg/services/ngalert/api/api_response_actions.go` with the statuses of contracts/http-api.md "Library errors" and `messageId` prefix `alerting.responseActions.`
- [X] T044 [P] [US1] Add executor tests with `testing/synctest` in `pkg/services/ngalert/actions/executor_test.go`: retry schedule and count for automatic runs, no retry for manual and test runs or for 4xx, same run id on every attempt, rate-limited run recorded as failed, masking asserted on the stored run and on captured logs including a receiver that echoes headers (quickstart.md "Masking", "Timers")
- [X] T045 [P] [US1] Add service tests in `pkg/services/ngalert/actions/service_test.go`: secure header never returned, keep/remove merge, scheme/host change requires re-entry, templated host refused with secure headers, version conflict, delete while attached

### Backend: attachments on rules and automatic runs

- [X] T046 [P] [US1] Write `TestIntegrationResponseActionEpisodeLatch` first in `pkg/services/ngalert/actions/store/episode_integration_test.go`: N goroutines with separate sessions report the same firing transition and exactly one run row results; the same for resolve; fire → resolve → fire gives two runs (quickstart.md "Exactly one run per episode")
- [X] T047 [US1] Implement the episode latch store in `pkg/services/ngalert/actions/store/episode.go`: open (insert, or `UPDATE … WHERE state='closed'`) and close (`UPDATE … WHERE state='open'`), each inserting the run row in the same transaction and reporting whether one row was affected (research.md R3; data-model.md `Episode latch.state`, `Episode latch.instance_hash`, `Episode latch.fired_at`, and its unique index)
- [X] T048 [US1] Add `ResponseActions []ActionAttachment` to `AlertRule` in `pkg/services/ngalert/models/alert_rule.go`, include it in the rule diff, copy and version comparison, and cover it in `pkg/services/ngalert/models/alert_rule_test.go` (research.md R20; data-model.md `Attachment.actionUid`, `Attachment.mode`, `Attachment.runOnResolve`, `Attachment.inputs`, `Attachment.attachedBy`)
- [X] T049 [US1] Map the `response_actions` column for rules and rule versions in `pkg/services/ngalert/store/rules/models.go` and `pkg/services/ngalert/store/rules/compat.go` (JSON list, empty or null means none), with round-trip tests in `pkg/services/ngalert/store/rules/compat_test.go`
- [X] T050 [US1] Implement the single attachment validation function in `pkg/services/ngalert/actions/attachments.go` applying rules 1–7 of contracts/rule-attachments.md "Validation on every write path" and setting `attachedBy` server-side (data-model.md `Attachment.actionUid`, `Attachment.mode`, `Attachment.inputs`, `Attachment.attachedBy`, and the per-rule limits under "Attachment"); tests in `pkg/services/ngalert/actions/attachments_test.go`
- [X] T051 [US1] Add `response_actions` to `PostableGrafanaRule` and `GettableGrafanaRule` in `pkg/services/ngalert/api/tooling/definitions/cortex-ruler.go`, convert it in the ruler API conversion and validation code under `pkg/services/ngalert/api/`, keep stored attachments when the field is omitted on update, and call the validation of T050 on write (contracts/rule-attachments.md)
- [X] T052 [US1] Add `responseActions` to `ProvisionedAlertRule` in `pkg/services/ngalert/api/tooling/definitions/provisioning_alert_rules.go`, convert it in `pkg/services/ngalert/api/compat/compat.go`, and call the validation of T050 from `pkg/services/ngalert/provisioning/alert_rules.go`
- [X] T053 [P] [US1] Add `responseActions` to file-provisioned rules in `pkg/services/provisioning/alerting/rules_types.go` (trusted writer, empty `attachedBy`), with a test using the YAML example of contracts/rule-attachments.md
- [X] T054 [P] [US1] Export attachments (without `attachedBy`) in JSON, YAML and HCL in `pkg/services/ngalert/api/api_ruler_export.go`, `pkg/services/ngalert/api/compat/compat.go` and `pkg/services/ngalert/api/hcl/hcl.go`, with tests in `pkg/services/ngalert/api/hcl/hcl_test.go`
- [X] T055 [P] [US1] Add `responseActions` to the AlertRule spec (not RecordingRule) in `apps/alerting/rules/kinds/alertRule.cue`, run `make gen-cue` and `make gen-apps`, and map the field in the app-platform rule conversion
- [X] T056 [US1] Implement the dispatcher in `pkg/services/ngalert/actions/dispatcher.go`: `OnTransitions(ctx, rule, transitions)` returns immediately when the feature is off, the rule has no attachments, or no transition enters or leaves `Alerting`; otherwise per instance and automatic attachment it opens or closes the latch, creates the run (trigger `automatic`, source `scheduler`, requester from `attachedBy`, on-resolve run only when `runOnResolve`) and hands it to the executor; never sends on the evaluation goroutine (research.md R3 "Details decided", R4; data-model.md `Run.event`, `Run.requester`, `Run.source`, `Attachment.runOnResolve`)
- [X] T057 [US1] Pass the `StateTransitions` returned by `stateManager.ProcessEvalResults` to the dispatcher in `pkg/services/ngalert/schedule/alert_rule.go`, and close latches without a run when state is reset or deleted for a rule (pause, edit, delete paths in the same file); extend `pkg/services/ngalert/schedule/alert_rule_test.go` to assert no dispatcher work for rules without attachments
- [X] T058 [US1] Implement the sweeper in `pkg/services/ngalert/actions/sweeper.go` with three jobs: fail runs `running` past `deadline_at` with reason `interrupted` (never re-executed), close stale latches per research.md R3 without a run and remove latches of deleted rules, delete counter rows older than one hour; start it from `pkg/services/ngalert/ngalert.go` only when enabled; `testing/synctest` tests in `pkg/services/ngalert/actions/sweeper_test.go` (data-model.md `Run.deadline_at`, `Counter.window_start`)
- [X] T059 [P] [US1] Add dispatcher tests in `pkg/services/ngalert/actions/dispatcher_test.go`: `Pending`, `Recovering`, `NoData` and `Error` handling per research.md R3, run-on-resolve on and off, manual attachments ignored on firing, feature off does nothing
- [X] T060 [P] [US1] Add `TestIntegrationResponseActionsLibraryAPI` in `pkg/tests/api/alerting/api_response_actions_test.go`: library CRUD, secure header never in any response, test endpoint against a local receiver listed in `allowed_destinations`, attaching through the ruler and provisioning APIs, unknown `actionUid` rejected, attachment on a recording rule rejected

### Frontend

- [X] T061 [P] [US1] Build the library list page (name, type, approval badge, attached-rule count, delete with the "in use by N rules" refusal) in `…/unified/components/response-actions/library/ActionsListPage.tsx` with a test in `ActionsListPage.test.tsx`
- [X] T062 [US1] Build the action form with `react-hook-form` in `…/unified/components/response-actions/library/ActionForm.tsx` and `HttpActionFields.tsx`: name, description, inputs editor, method, URL, headers with a per-header "secure" switch (write-only, shows "secure value set"), body, accepted status codes, timeout; client-side limits follow data-model.md `Action.name`, `Action input.name`, `HTTP settings.timeoutSeconds`, `HTTP settings.method`; sends the current `version` on update; notes that secrets outside secure headers are not masked
- [X] T063 [P] [US1] Build the lint warning (calls `POST /actions/lint`, debounced) in `…/unified/components/response-actions/library/TemplateLintWarning.tsx` and mount it under the body field of T062
- [X] T064 [US1] Build the Test drawer in `…/unified/components/response-actions/library/ActionTestDrawer.tsx`: sample instance or a recent instance picker limited to rules the user can read, inputs, and the result (status, headers, body, masked request)
- [X] T065 [US1] Build the rule editor step in `…/unified/components/response-actions/rule-editor/ResponseActionsStep.tsx`: pick an action from the library, fill inputs typed per the action's definitions, choose Automatic or Manual, "also run on resolve" off by default, limits per data-model.md `Attachment.mode`, `Attachment.inputs` and the per-rule limits under "Attachment"
- [X] T066 [US1] Mount the step for Grafana-managed alert rules only in `…/unified/components/rule-editor/alert-rule-form/AlertRuleForm.tsx`, and carry attachments through the form model in `…/unified/utils/rule-form.ts` and `…/unified/components/rule-editor/alert-rule-form/formValuesToAppPlatform.ts` (with their existing test files extended)
- [X] T067 [P] [US1] Add tests for the form, test drawer and rule editor step (`ActionForm.test.tsx`, `ActionTestDrawer.test.tsx`, `ResponseActionsStep.test.tsx` next to each component): secure value never rendered back, lint warning shown, attachment saved in the ruler payload, step absent for recording and data-source-managed rules and when the toggle is off

**Checkpoint**: User Story 1 is functional — an HTTP action can be created, tested, attached and runs exactly once per episode.

---

## Phase 4: User Story 2 - See exactly what ran and debug it (Priority: P1)

**Goal**: Anyone who can read a rule sees every run of its actions with the masked request and response, from the instance timeline, the rule's Runs tab and the org-wide Runs page, and can copy the request as curl.

**Independent Test**: quickstart.md scenario 2 — trigger a failing run, open it from the three places, confirm three attempts, masked `Authorization` everywhere, a curl command with placeholders, and 404 plus absence from lists for a user who cannot read the rule.

### Backend

- [X] T068 [US2] Add listing to `pkg/services/ngalert/actions/store/run.go`: filters `ruleUid`, `actionUid`, `state`, `trigger`, `instanceHash`, `from`, `to`; cursor pagination (`limit` default 50, maximum 500); SQL filtering by the caller's readable folders using the rule's current folder and data-model.md `Run.folder_uid` when the rule is gone; rule-less runs only for callers with `alert.actions:write` (research.md R17 "Runs visibility")
- [X] T069 [US2] Implement run reads in `pkg/services/ngalert/actions/runs.go`: `GetRun` and `ListRuns` applying data-model.md "Visibility" through the existing rule access service in `pkg/services/ngalert/accesscontrol/rules.go`, returning not-found for runs the caller may not see, and resolving `ruleTitle` and requester names for the Run object of contracts/http-api.md
- [X] T070 [US2] Implement `GET /runs` and `GET /runs/{uid}` in `pkg/services/ngalert/api/api_response_actions.go` (404, not 403, for invisible runs)
- [X] T071 [US2] Add the retention job to `pkg/services/ngalert/actions/sweeper.go`: delete runs with `requested_at` older than `run_retention` in batches together with their approvals, and closed latches older than the same period (FR-050; data-model.md "Retention", `Run.requested_at`); `testing/synctest` test in `pkg/services/ngalert/actions/sweeper_test.go`
- [X] T072 [P] [US2] Add `TestIntegrationResponseActionsRunsVisibility` in `pkg/tests/api/alerting/api_response_actions_runs_test.go`: runs in several folders listed only for readable rules, direct read of an invisible run answers 404, runs of a deleted rule stay visible through the stored folder, runs follow a rule moved to another folder, rule-less test runs need write permission

### Frontend

- [X] T073 [P] [US2] Implement `buildCurlCommand(run)` from the masked record with `<REDACTED: header-name>` placeholders and shell-safe quoting in `…/unified/utils/curl.ts`, with tests in `…/unified/utils/curl.test.ts` (research.md R9, FR-049)
- [X] T074 [P] [US2] Build the runs table (action, rule, instance labels, trigger, state, requester, duration, time; filters by rule, action and state; cursor paging) in `…/unified/components/response-actions/runs/RunsTable.tsx`
- [X] T075 [US2] Build the org-wide Runs page in `…/unified/components/response-actions/runs/RunsPage.tsx` using T074
- [X] T076 [US2] Build the run detail page in `…/unified/components/response-actions/runs/RunDetail.tsx`: every field of FR-045 with request and response side by side, attempts list, truncated-body marker, error and reason, and the Copy as curl button from T073
- [X] T077 [US2] Add the Runs tab in `…/unified/components/rule-viewer/tabs/Runs.tsx` (last run status at the top) and register it for Grafana-managed rules behind the toggle in `…/unified/components/rule-viewer/RuleViewer.tsx`
- [X] T078 [US2] Merge runs into the instance timeline by fetching `GET /runs` filtered by rule and instance in `…/unified/components/rules/state-history/useRuleHistoryRecords.tsx` and rendering run entries that link to the run detail in `…/unified/components/rules/state-history/LogRecordViewer.tsx`; tests for T074–T078 in `RunsPage.test.tsx`, `RunDetail.test.tsx` and `…/unified/components/rule-viewer/tabs/Runs.test.tsx` (masked values shown as masked, 404 shown as not found)

**Checkpoint**: User Stories 1 and 2 work together — this is the first shippable increment (plan.md slices 1–5).

---

## Phase 5: User Story 3 - Acknowledge and silence from chat without a Grafana account (Priority: P2)

**Goal**: Notifications carry Acknowledge and Silence 1h/4h/24h buttons that work without login after an explicit confirmation, are tamper-evident, expire, and can be turned off per org.

**Independent Test**: quickstart.md scenario 3 — open Silence 4h in a private window, confirm; a 4 h silence matching only that instance exists, attributed to `response link: <name> (unverified)`; an altered link is refused; a plain `GET` changes nothing; confirming again adds no second silence.

### External module (must be merged and released before T092)

- [X] T079 [US3] Declare the provider interface locally in `pkg/services/ngalert/actions/links/provider.go` — default links for an alert (map of name to URL) and signing of a custom link request — in exactly the shape proposed upstream in research.md R10 items 1–3, so that T080–T091 do not wait for the upstream release
- [ ] T080 [P] [US3] Upstream: add the optional `ResponseLinks` provider to `GrafanaAlertmanagerOpts` and `ExtendedAlert.ResponseLinks` filled from it, in `github.com/grafana/alerting: notify/` and `github.com/grafana/alerting: templates/` (research.md R10 items 1–2)
- [ ] T081 [P] [US3] Upstream: render the default per-alert buttons with the labels and overflow rule ("More alerts in Grafana", never dropped silently) of contracts/response-links.md "Default links per alert" in `github.com/grafana/alerting: receivers/slack/v1` (bot-token and incoming-webhook modes) and `github.com/grafana/alerting: receivers/teams/v1` (`Action.OpenUrl`)
- [ ] T082 [P] [US3] Upstream: add the per-alert `responseLinks` object, and the top-level copy when the notification holds exactly one alert, to the payload in `github.com/grafana/alerting: receivers/webhook/v1` (contracts/response-links.md "Webhook payload")

### Backend

- [X] T083 [P] [US3] Implement token signing and verification in `pkg/services/ngalert/actions/links/token.go`: compact ES256 JWS through `signingkeys.Service` with key prefix `alerting-response-link`, header `typ` `grafana-response-link+jws`, the claims of contracts/response-links.md "Payload", and verification steps 1–7 in the stated order with a single neutral refusal error carrying an internal reason (research.md R11)
- [X] T084 [P] [US3] Add token tests in `pkg/services/ngalert/actions/links/token_test.go`: every claim altered in turn, wrong `typ`, wrong key prefix, an ID token offered as a link, expired, `iat` in the future, issued before `links_valid_after`, duration above the maximum, shortened `link_validity` applying to links already issued (quickstart.md "Links")
- [X] T085 [US3] Implement the default-links provider in `pkg/services/ngalert/actions/links/provider.go`: `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` (durations above `max_link_silence_duration` left out), private labels excluded from `lbl`, the 2,000-character fallback to a login-required Grafana link, nothing when the feature or the org's buttons are off or the alert is not from a Grafana-managed rule (contracts/response-links.md "Default links per alert"; data-model.md `Org response settings.buttons_enabled`)
- [X] T086 [P] [US3] Implement the per-org actions service identity in `pkg/services/ngalert/actions/identity/identity.go`: service account `alerting-response-actions` with basic role `None` created on first use, baseline role via `SaveExternalServiceRole` with exactly the permissions of contracts/configuration-and-permissions.md "Actions service identity", id cached in data-model.md `Org response settings.service_account_id`; tests in `identity_test.go` (research.md R16)
- [X] T087 [P] [US3] Implement acknowledgement and link-use stores in `pkg/services/ngalert/actions/store/ack.go` and `pkg/services/ngalert/actions/store/linkuse.go` (data-model.md `Acknowledgement.actor_uid`, `Acknowledgement.actor_name`, `Acknowledgement.verified`, `Acknowledgement.source`, `Acknowledgement.contact_point`, `Link use.token_hash`, `Link use.operation`, `Link use.silence_id`, `Link use.silence_ends_at`, `Link use.actor_name`), and add acknowledgement retention to `pkg/services/ngalert/actions/sweeper.go`
- [X] T088 [US3] Implement link operations in `pkg/services/ngalert/actions/links/operations.go`: acknowledge (adds a row, nothing else, FR-040); silence with the server-added `__alert_rule_uid__` matcher and scope matchers of contracts/response-links.md "Silence matchers by scope", created through `pkg/services/ngalert/notifier/silence_svc.go` under the service identity with `createdBy` `response link: <name> (unverified)`; idempotent repeat through data-model.md `Link use.silence_ends_at`; display-name sanitising per data-model.md `Acknowledgement.actor_name`; link-use rows, audit events and `response_link_uses_total`
- [X] T089 [US3] Implement link rate limits in `pkg/services/ngalert/actions/links/ratelimit.go`: in-memory limiter in front of the counter-store scopes `link:<token hash prefix>` and `src:<address hash>` with the limits of contracts/response-links.md "Guarantees" (research.md R13, FR-042; data-model.md `Counter.scope`)
- [X] T090 [US3] Implement the confirmation page in `pkg/services/ngalert/actions/links/page.go` with embedded `html/template` files in `pkg/services/ngalert/actions/links/templates/`: confirm view (rule title, labels, operation, exact matchers and duration, still-firing note, required name field), login-required view for `run`, outcome view, and one neutral refusal view with "Continue in Grafana" (contracts/response-links.md "Confirmation page"; research.md R12)
- [X] T091 [US3] Add the unauthenticated handlers `GET /alerting/respond` and `POST /alerting/respond` in `pkg/services/ngalert/api/api_response_links.go` and register them outside `/api` in `pkg/services/ngalert/api/api.go`: `GET` never changes state, `POST` re-verifies and applies rate limits (429), refusals answer 403, and both set the response headers listed in contracts/response-links.md "Guarantees"; handler tests in `pkg/services/ngalert/api/api_response_links_test.go` covering preview fetches, altered tokens, deleted rule, buttons off, feature off, repeat confirmation
- [ ] T092 [US3] Bump `github.com/grafana/alerting` in `go.mod` to the release containing T080–T082 (then `make update-workspace` if module files change) and pass the provider to `GrafanaAlertmanagerOpts` in `pkg/services/ngalert/notifier/alertmanager.go` only when the feature is enabled; do not pass it for orgs whose primary Alertmanager is remote (research.md R10 "Consequences")
- [ ] T093 [P] [US3] Add per-alert response buttons to `emails/templates/ng_alert_notification.mjml` and `emails/templates/ng_alert_notification.txt` from `ResponseLinks`, absent when the map is empty, and rebuild the generated email templates with the repository's email build step
- [X] T094 [US3] Implement org settings and acknowledgement handlers in `pkg/services/ngalert/api/api_response_actions.go`: `GET /settings` (with `buttonsSupported` false for a remote primary Alertmanager), `PUT /settings` (org Admin; turning buttons off sets data-model.md `Org response settings.links_valid_after` to now; audit event), `GET /acknowledgements`, `POST /acknowledgements` (verified, source `grafana`)
- [X] T095 [P] [US3] Add `TestIntegrationResponseLinks` in `pkg/tests/api/alerting/api_response_links_test.go`: silence scope and duration, acknowledgement has no effect on state or notifications, second identical silence not duplicated, link refused after buttons are turned off and still refused after they are turned on again, no-login silence never matches another rule

### Frontend

- [X] T096 [US3] Show acknowledgements and link-created silences on the instance timeline with the "unverified" marker, rendering the name as plain text, in `…/unified/components/rules/state-history/useRuleHistoryRecords.tsx` and `…/unified/components/rules/state-history/LogRecordViewer.tsx` (extend their test files)

**Checkpoint**: User Story 3 works on its own, with no action library needed.

---

## Phase 6: User Story 4 - Run a manual action on demand (Priority: P2)

**Goal**: A responder with the folder-scoped run permission runs a Manual-mode action from the alert list, the instance view or a notification's Run button (after login and confirmation).

**Independent Test**: quickstart.md scenario 4 — as Editor one run with trigger `manual` per request; as Viewer the menu is absent and the direct API call answers 403; a `ruleUid` the action is not attached to answers 404; no run is created in either refusal.

### Backend

- [X] T097 [US4] Implement `RequestManualRun` in `pkg/services/ngalert/actions/runs.go`: rule read plus `alert.actions:run` on the rule's folder; action attached to that rule in manual mode; instance currently belongs to the rule; `inputs` names only inputs the attachment leaves open and each is valid for its type; run created with trigger `manual`, the caller as requester, and a snapshot of definition and resolved inputs; executed through the executor without retries (FR-021, FR-022; data-model.md `Attachment.inputs`, `Run.trigger`, `Run.requester`, `Run.snapshot`, `Run.action_version`)
- [X] T098 [US4] Implement `POST /runs` in `pkg/services/ngalert/api/api_response_actions.go` with the responses of contracts/http-api.md "Request a manual run", including the `linkToken` form (verified as in T083, `op = run`, trigger `link`, source `notification`) and the folder-scoped evaluator in `pkg/services/ngalert/api/authorization.go`
- [X] T099 [US4] Add `run_<action uid>` default links, one per manual attachment of the alert's rule, to `pkg/services/ngalert/actions/links/provider.go`, and make the `run` view of `pkg/services/ngalert/actions/links/page.go` forward after login to `/alerting/response-actions/run?t=<token>` (contracts/response-links.md "What each operation does")
- [X] T100 [P] [US4] Add manual-run API tests to `pkg/tests/api/alerting/api_response_actions_runs_test.go`: Editor succeeds, Viewer 403, action not attached 404, instance of another rule 404, automatic-only attachment refused, closed input overridden by the requester refused, open input type-checked, cross-org identifiers 404, rate-limited run created as failed

### Frontend

- [X] T101 [US4] Build the Run action menu with a confirm modal (shows action, instance and open inputs) in `…/unified/components/response-actions/instance/RunActionMenu.tsx`; hidden without `alert.actions:run` in the rule's folder or when the rule has no manual attachments; after confirming, navigates to the run detail
- [X] T102 [US4] Mount the menu on firing instances in the alert list and the instance view in `…/unified/components/rules/AlertInstancesTable.tsx` and `…/unified/components/rules/AlertInstanceDetails.tsx`
- [X] T103 [US4] Build the logged-in confirm page for notification Run buttons in `…/unified/components/response-actions/runs/RunConfirmPage.tsx` (route `/alerting/response-actions/run`): shows what will run, sends `linkToken` to `POST /runs` only on an explicit confirm click, then continues on the run detail (FR-032)
- [X] T104 [P] [US4] Add tests `RunActionMenu.test.tsx` and `RunConfirmPage.test.tsx` next to the components: menu absent for a Viewer, one request per confirm, nothing sent on page load

**Checkpoint**: Manual runs work from Grafana and from notifications (the latter once US3's links are in place).

---

## Phase 7: User Story 5 - Require approval for risky actions (Priority: P2)

**Goal**: An action marked Requires approval with quorum 1–3 waits as Pending approval for every trigger until enough distinct, non-requesting approvers approve; it then executes exactly once; it can be rejected, cancelled, or expire after 2 hours.

**Independent Test**: quickstart.md scenario 5 — quorum 2: requester's own approval refused, a repeated approval shows "Already approved by you", the second distinct approval executes once (also when both arrive together), editing the action cancels the pending run with reason `action_changed`, Test of an approval-required action sends nothing.

### Backend

- [X] T105 [P] [US5] Write `TestIntegrationResponseActionApprovalQuorum` first in `pkg/services/ngalert/actions/store/approval_integration_test.go`: simultaneous approvals from different users on separate sessions, repeated approvals by one user, approve racing reject and racing expiry; the run is promoted at most once and never before quorum (quickstart.md "Quorum under concurrency")
- [X] T106 [US5] Implement the approval store in `pkg/services/ngalert/actions/store/approval.go`: insert a decision committed on its own (duplicate reported as already decided via the unique index), then the separate promotion statement of research.md R14 step 2 (state, `expires_at`, `action_version` and counted approvals against quorum), the conditional reject, and cancel-by-action / cancel-by-attachment updates (data-model.md `Approval decision.run_id`, `Approval decision.user_uid`, `Approval decision.decision`, `Approval decision.surface`, `Run.quorum`, `Run.expires_at`, `Run.action_version`)
- [X] T107 [US5] Make every run-creation path honour approval in `pkg/services/ngalert/actions/runs.go`, `pkg/services/ngalert/actions/dispatcher.go` and the Test path in `pkg/services/ngalert/actions/service.go`: when the action requires approval the run is created `pending_approval` with quorum, `expires_at` and snapshot, nothing is sent and no rate slot is taken until quorum; a pending test run returns the rendered, masked request (FR-013, FR-024, FR-029; data-model.md `Run.quorum`, `Run.expires_at`, `Run.snapshot`, `Run.request`)
- [X] T108 [US5] Implement decisions in `pkg/services/ngalert/actions/approvals.go`: checks before insert (holds `alert.actions:approve` now, human user, not the requester, run pending and not expired), approve with synchronous execution of the snapshot for the approver who completed quorum (waiting up to the action timeout), reject, cancel by the requester only, metrics and audit events (FR-025 – FR-028; data-model.md `Run.requester`, `Run.state`, `Attachment.attachedBy`)
- [X] T109 [US5] Enforce the edit rules in `pkg/services/ngalert/actions/service.go`: when the stored action requires approval, removing the requirement, lowering the quorum, or changing type, settings or inputs additionally needs `alert.actions:approve` (403 otherwise); every update cancels the action's pending runs with reason `action_changed` in the same transaction; emit the "approval settings changed" audit event (FR-030; data-model.md "Rules on change", `Action.requires_approval`, `Action.quorum`, `Action.version`)
- [X] T110 [US5] Cancel pending runs of attachments whose inputs changed or that were removed on rule save, in `pkg/services/ngalert/actions/attachments.go`, called from the rule write paths of T051–T053 (contracts/rule-attachments.md, last paragraph of "Validation on every write path")
- [X] T111 [US5] Add the expiry job to `pkg/services/ngalert/actions/sweeper.go` (pending runs past `expires_at` become `expired`; with the feature off pending runs are only left to expire) and refuse late approvals in T108; `testing/synctest` test in `pkg/services/ngalert/actions/sweeper_test.go` (data-model.md `Run.expires_at`)
- [X] T112 [US5] Implement approval notices in `pkg/services/ngalert/notifier/response_action_notice.go`: once per pending run, a synthetic alert with Approve and Reject URLs to `/alerting/response-actions/runs/<run uid>?decision=approve|reject`, sent through the receiver-testing path of `pkg/services/ngalert/notifier/testreceivers.go` to the action's contact point or, if none, the contact points the alert routes to (research.md R15, FR-031; data-model.md `Action.approval_contact_point`)
- [X] T113 [US5] Implement `POST /runs/{uid}/approve`, `/reject` and `/cancel` in `pkg/services/ngalert/api/api_response_actions.go` with the statuses of contracts/http-api.md "Approve, reject, cancel" (including `alreadyDecided`); let callers with approve permission read a run while it is pending or once they have decided on it in `pkg/services/ngalert/actions/runs.go`; add `eligibleApproverCount` to `GET /actions/{uid}`
- [X] T114 [P] [US5] Add `pkg/services/ngalert/actions/approvals_test.go`: requester refused on every surface, service account and API key refused, approver who lost permission keeps earlier approvals but cannot add one, reject is final, expired run cannot be approved, automatic run uses `attachedBy` as requester and file-provisioned attachments exclude nobody, edit cancels pending runs and the promotion statement refuses a changed version
- [X] T115 [P] [US5] Add approval API tests in `pkg/tests/api/alerting/api_response_actions_approvals_test.go` covering each acceptance scenario of spec.md User Story 5, including the FR-030 edit matrix (Editor refused, approver with write allowed)

### Frontend

- [X] T116 [US5] Add the approval section to `…/unified/components/response-actions/library/ActionForm.tsx`: Requires approval switch, quorum (data-model.md `Action.quorum`), approval contact point picker, a warning when quorum exceeds `eligibleApproverCount`, and disabled weakening controls with an explanation for users without approve permission
- [X] T117 [US5] Build the approval panel in `…/unified/components/response-actions/runs/ApprovalPanel.tsx` and mount it in `RunDetail.tsx`: captured request, approvals so far, Approve / Reject (approvers) and Cancel (requester) buttons, "Already approved by you", the result shown in place when the approval completes quorum; the `?decision=` query parameter only pre-selects a button and never submits (FR-032)
- [X] T118 [US5] Show the "rendered, not sent — awaiting approval" state in `…/unified/components/response-actions/library/ActionTestDrawer.tsx` and the Pending approval, Rejected, Cancelled and Expired states with reasons in `…/unified/components/response-actions/runs/RunsTable.tsx`
- [X] T119 [P] [US5] Add `ApprovalPanel.test.tsx` and extend `ActionForm.test.tsx`: no request on load with `?decision=approve`, already-approved message without error, requester sees Cancel only, weakening controls disabled without approve permission

**Checkpoint**: Approval-required actions cannot execute before quorum by any route.

---

## Phase 8: User Story 6 - Perform Grafana operations as an action (Priority: P3)

**Goal**: Grafana actions (Create silence, Add annotation, Pause rule, Grafana API request) run under the narrow per-org service identity and keep working when their author leaves.

**Independent Test**: quickstart.md scenario 6 — each built-in operation takes effect and is recorded as a run; an Editor creating an API-request action gets 403; an Admin's API-request action against `/api/admin/users` runs and fails as refused; the service account shows role None.

### Backend

- [X] T120 [US6] Add Grafana-action validation to `pkg/services/ngalert/actions/validate.go`: data-model.md `Grafana settings.operation` and `Grafana settings.params` per operation, the whole-path-segment rule for `api_request` paths using the parser of T029, and the org Admin requirement for creating or editing `api_request` actions (FR-011)
- [X] T121 [P] [US6] Implement the built-in operations in `pkg/services/ngalert/actions/grafanaops/builtin.go`: `create_silence`, `add_annotation` and `pause_rule` called in process with the service identity of T086, defaulting to the triggering rule, instance and folder, with rendered comment and text templates (research.md R16; FR-009, FR-010)
- [X] T122 [P] [US6] Implement the API-request operation in `pkg/services/ngalert/actions/grafanaops/apirequest.go`: service-account token minted for the run, valid until the run's deadline and revoked afterwards; request sent to Grafana's own listener; the fixed refusal list of contracts/configuration-and-permissions.md "Actions service identity" applied to the normalised rendered path before sending (research.md R16)
- [X] T123 [US6] Dispatch by action type in `pkg/services/ngalert/actions/executor.go` so Grafana actions go through `grafanaops` with the same rate limit, masking, recording, metrics and no HTTP-specific retries beyond FR-019 (data-model.md `Run.action_type`)
- [X] T124 [US6] Add rule 8 of contracts/rule-attachments.md "Validation on every write path" to `pkg/services/ngalert/actions/attachments.go`: when a built-in action's inputs point beyond the rule, its instances and folder, the writer must be permitted to perform that operation on that target, otherwise the rule save is refused (FR-012)
- [X] T125 [P] [US6] Add tests in `pkg/services/ngalert/actions/grafanaops/builtin_test.go` and `apirequest_test.go`: each operation's effect, token revoked after the run, every refusal-list family refused including path-normalisation tricks (`..`, encoded slashes, case, trailing segments), a hostile label cannot change the path
- [X] T126 [P] [US6] Add Grafana-action API tests in `pkg/tests/api/alerting/api_response_actions_grafana_test.go`: Editor cannot create or edit `api_request` (403), the action still runs after its author is removed, an ungranted operation fails the run as refused, the wider-target attachment is refused for a writer without that permission, the service account never holds an admin role

### Frontend

- [X] T127 [US6] Build the Grafana action fields in `…/unified/components/response-actions/library/GrafanaActionFields.tsx` and add the type switch to `ActionForm.tsx`: operation picker, per-operation parameters per data-model.md `Grafana settings.params`, `api_request` offered to org Admins only, and a note on what the service identity may do; test in `GrafanaActionFields.test.tsx`

**Checkpoint**: Grafana actions work without granting anyone borrowed admin rights.

---

## Phase 9: User Story 7 - Custom response buttons in notification templates (Priority: P3)

**Goal**: Template authors place their own response links with `responseLink`; webhook receivers get the same links; alert data in parameters stays literal.

**Independent Test**: quickstart.md scenario 7 — a "Silence region 8h" button previews as `t=preview` (refused), the delivered link creates a silence for the rule and that `region` only, and changing any parameter in the link invalidates it.

- [ ] T128 [P] [US7] Upstream: add the `responseLink` template function calling the provider's signer, with the parameters and template errors of contracts/response-links.md "Template function `responseLink`", in `github.com/grafana/alerting: templates/` (research.md R10 item 3)
- [ ] T129 [P] [US7] Upstream: substitute a preview provider returning `<root URL>/alerting/respond?t=preview` in the template test path in `github.com/grafana/alerting: notify/` (research.md R10 item 5)
- [X] T130 [US7] Implement custom-link signing in `pkg/services/ngalert/actions/links/provider.go`: operation and parameter validation (`duration` default and maximum, `scope`, structured `matchers` as map or matcher list and never a parsed string, `comment` length, `action` attached to the alert's rule in manual mode), empty string for non-Grafana alerts or when buttons are off (contracts/response-links.md; FR-043)
- [X] T131 [US7] Apply the `labels` scope in `pkg/services/ngalert/actions/links/operations.go`: silence matchers are the server-added rule matcher plus the signed `mch` list exactly as issued (FR-038)
- [ ] T132 [US7] Use the preview provider for template tests and previews in `pkg/services/ngalert/notifier/templates.go` after bumping `github.com/grafana/alerting` in `go.mod` to the release containing T128–T129
- [X] T133 [P] [US7] Add tests in `pkg/services/ngalert/actions/links/provider_test.go`: label values containing `,`, `=`, `"`, `~` and braces stay one literal matcher value; unknown operation or parameter is an error; duration above the maximum is an error; preview link never verifies; any altered parameter of a delivered custom link is refused
- [X] T134 [P] [US7] Show in the template preview that response links are samples and cannot be used, in `…/unified/components/receivers/TemplatePreview.tsx` (extend `TemplatePreview.test.tsx`)

**Checkpoint**: Custom buttons and webhook links carry the same protections as the default buttons.

---

## Phase 10: User Story 8 - Roll out, govern and observe the feature (Priority: P3)

**Goal**: Operators switch the feature on, bound it and observe it; org admins grant the approver role and can turn response buttons off.

**Independent Test**: quickstart.md scenario 8 — with the feature off nothing is visible or reachable; with a cap of 2 and five instances, two runs execute and three fail as `rate_limited`; a link delivered before buttons were turned off is refused even after they are turned on again; `/metrics` lists the four metrics.

- [X] T135 [P] [US8] Build the response-buttons switch (org Admin only; explains that turning it off refuses every link already sent, and shows the unsupported note when `buttonsSupported` is false) in `…/unified/components/response-actions/settings/ResponseButtonsSetting.tsx`, mount it on the Alerting settings page under `…/unified/components/settings/`, with a test in `ResponseButtonsSetting.test.tsx`
- [X] T136 [P] [US8] Register usage statistics (actions per type, attachments per mode, share of runs started from links) next to the existing ngalert usage stats in `pkg/services/ngalert/ngalert.go`, backed by count queries in `pkg/services/ngalert/actions/store/stats.go` (FR-057)
- [X] T137 [P] [US8] Add `TestIntegrationResponseActionsPermissionMatrix` in `pkg/tests/api/alerting/api_response_actions_permissions_test.go`: every row and column of contracts/configuration-and-permissions.md "Who can do what" (Viewer, Editor, Admin, approver role only, link holder without login), plus the approver role granted to a user and to a team (SC-008, SC-009)
- [X] T138 [P] [US8] Add `TestIntegrationResponseActionsDisabled` in `pkg/tests/api/alerting/api_response_actions_disabled_test.go`: with the toggle off, and separately with `enabled = false`, every route answers 404, the confirm page refuses, no navigation entry is returned, a rule with stored attachments keeps them and runs nothing, and a non-empty `response_actions` on write is rejected naming the toggle
- [X] T139 [P] [US8] Add a rate-cap test in `pkg/tests/api/alerting/api_response_actions_runs_test.go` (cap 2, five firing instances → two executed, three `failed` / `rate_limited`, tests counted against the same cap) and a metrics test in `pkg/services/ngalert/actions/metrics_test.go` asserting names, label sets and the absence of org, rule and action labels
- [X] T140 [P] [US8] Add an audit test in `pkg/services/ngalert/actions/audit_test.go` asserting one entry with the acting identity for every event of FR-058 and that no secure value, body, token or signature appears in captured log output across a full run and a link use
- [X] T141 [P] [US8] Document the operator settings, the toggle, the permissions, fixed roles and the service identity in `docs/sources/alerting/set-up/configure-rbac/` and a new `docs/sources/alerting/set-up/configure-response-actions/index.md`, following `docs/AGENTS.md`

**Checkpoint**: All user stories are independently functional and governable.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, generated files, end-to-end and scale verification

- [X] T142 [P] Write the user documentation in `docs/sources/alerting/configure-notifications/response-actions/` (`_index.md`, `security-model.md`, `recipes.md`): library, attachments, approvals, response links, run history, the security model (what a link allows without login, how approvals work, what the service identity can do, secrets outside secure headers are not masked, egress-proxy caveat of research.md R7, no buttons with a remote primary Alertmanager) and recipes for AWX, Rundeck, Jenkins, GitHub dispatch and Argo using `toJson` and the run-id idempotency header (FR-059)
- [X] T143 Run `make i18n-extract` and check that every new UI string in `…/unified/components/response-actions/` goes through i18n and appears in `public/locales/en-US/grafana.json`
- [ ] T144 Run `make gen-feature-toggles gen-go gen-cue gen-apps swagger-gen` and confirm `git diff --exit-code` is clean; fix any stale generated file (for example `pkg/services/ngalert/api/generated_base_api_response_actions.go`)
- [X] T145 [P] Add a Playwright test for the main path (create HTTP action → attach in Automatic mode → rule fires → run visible on the Runs tab) in `e2e-playwright/alerting-suite/response-actions.spec.ts`, adding e2e selectors with the `add-e2e-selectors` skill where needed
- [X] T146 [P] Add benchmarks in `pkg/services/ngalert/actions/dispatcher_bench_test.go` comparing evaluation-path cost for rules without attachments, with attachments and no transition, and at the per-org cap, to check SC-012 (no more than 5% degradation)
- [ ] T147 Run the high-availability check of quickstart.md scenario 9 (three instances on one PostgreSQL database, flapping rule) and record request counts per `X-Grafana-Action-Run-Id` against firing episodes (SC-002)
- [ ] T148 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, `pnpm prettier:write`, `go test ./pkg/services/ngalert/actions/...`, the `TestIntegration.*Response` tests on SQLite, PostgreSQL and MySQL (`make devenv sources=postgres_tests,mysql_tests`), and `pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions`
- [X] T149 Review all new code against the security items of spec.md "Deliberate departures from the PRD" 1–8 (one check per item, citing the test that covers it) and remove comments that do not explain a why or that contain links (`AGENTS.md`)
- [ ] T150 Run every scenario of `specs/001-alert-response-actions/quickstart.md` (1–8) against a local build and fix deviations
- [X] T151 Prepare the change summary split into backend and frontend pull requests following plan.md "Delivery slices", and stop for human approval before any `git push` (`AGENTS.md` "Human Review Gates")

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every story
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on Foundational; needs runs to exist to be demonstrated, so it is validated after US1 (it ships with US1)
- **US3 (Phase 5)**: depends on Foundational only; T092 additionally waits for the upstream release of T080–T082
- **US4 (Phase 6)**: depends on US1 (library, attachments, executor) and US2 (run detail); T099 and T103 also need US3's tokens and page
- **US5 (Phase 7)**: depends on US4
- **US6 (Phase 8)**: depends on US1 and on T086 (service identity, in US3)
- **US7 (Phase 9)**: depends on US3; T132 waits for the upstream release of T128–T129
- **US8 (Phase 10)**: T135 depends on T094 (US3); T137 needs US1–US6 for full matrix coverage and can grow story by story; the other tasks need US1
- **Polish (Phase 11)**: depends on the stories being delivered

### User Story Dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 ─┬─▶ US2 ─▶ US4 ─▶ US5
                       │        └─▶ US6 (also needs T086 from US3)
                       ├─▶ US3 ─▶ US7
                       └─▶ US8 (after US1; T135 after US3)
upstream grafana/alerting: T080–T082 ─▶ T092      T128–T129 ─▶ T132
```

### Within Each User Story

- T046 and T105 (concurrency guarantees) are written before T047 and T106 and must fail first
- Stores before services, services before handlers, handlers before frontend screens that call them
- Tasks naming the same file run in the order listed (notably `service.go`, `api_response_actions.go`, `sweeper.go`, `runs.go`, `attachments.go`, `links/provider.go`, `ActionForm.tsx`)
- Backend tasks of a story merge before its frontend tasks (separate pull requests)

### Parallel Opportunities

- Phase 1: T002, T003, T005 alongside T001
- Phase 2: T006, T008, T016, T017 together; after T009–T011, the stores T012–T015 together; frontend T023, T025, T026 alongside all backend tasks
- US1: `render` (T029–T032), `httpguard` (T033, T035), T036, T037, T038 in parallel; rule-interface tasks T053, T054, T055 in parallel after T048–T050; frontend T061, T063 in parallel
- US3: upstream T080–T082 in parallel with T083, T084, T086, T087, T093
- US6: T121 and T122 in parallel
- After Foundational, US1 and US3 can be staffed in parallel; after US1, US2 and US6 in parallel

---

## Parallel Example: User Story 1

```bash
# Independent building blocks, different files:
Task: "T029 URL template parser and positional escaper in pkg/services/ngalert/actions/render/url.go"
Task: "T030 Template data and rendering in pkg/services/ngalert/actions/render/render.go"
Task: "T033 Guarded client in pkg/services/ngalert/actions/httpguard/client.go"
Task: "T036 Secure-header encryption in pkg/services/ngalert/actions/secure.go"
Task: "T037 Masking in pkg/services/ngalert/actions/masking.go"
Task: "T038 Per-org execution limiter in pkg/services/ngalert/actions/ratelimit.go"

# Once the rule model carries attachments (T048–T050):
Task: "T053 responseActions in file provisioning in pkg/services/provisioning/alerting/rules_types.go"
Task: "T054 Export attachments in pkg/services/ngalert/api/api_ruler_export.go and hcl/hcl.go"
Task: "T055 responseActions on the rule kind in apps/alerting/rules/kinds/alertRule.cue"
```

## Parallel Example: User Story 3

```bash
# Upstream and local work side by side:
Task: "T080 ResponseLinks provider hook in github.com/grafana/alerting: notify/"
Task: "T081 Default buttons in github.com/grafana/alerting: receivers/slack/v1 and receivers/teams/v1"
Task: "T083 Token signing and verification in pkg/services/ngalert/actions/links/token.go"
Task: "T086 Service identity in pkg/services/ngalert/actions/identity/identity.go"
Task: "T087 Acknowledgement and link-use stores in pkg/services/ngalert/actions/store/"
```

## Parallel Example: User Story 5

```bash
Task: "T105 Quorum concurrency integration test in pkg/services/ngalert/actions/store/approval_integration_test.go"
Task: "T114 Approval rule tests in pkg/services/ngalert/actions/approvals_test.go"
Task: "T115 Approval API tests in pkg/tests/api/alerting/api_response_actions_approvals_test.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

Both are P1 and the spec ships them together; US1 alone is demonstrable through the API and the Test drawer.

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US1 — validate with quickstart.md scenario 1
4. Phase 4: US2 — validate with quickstart.md scenario 2
5. **STOP and VALIDATE**: HA check (T147) on the automatic path before adding more triggers

### Incremental Delivery

Follows plan.md "Delivery slices"; each step is inert while the toggle is off.

1. Setup + Foundational (slice 1)
2. US1 + US2 backend (slices 2–4), then frontend (slice 5) → MVP
3. Open the upstream pull request for T080–T082 and T128–T129 early (slice 8); it is the longest lead time
4. US4 + US5 backend (slice 6), then frontend (slice 7)
5. US3 + US7 backend once upstream is released (slice 9), then frontend (slice 10)
6. US6 backend (slice 11), then frontend (slice 12)
7. US8 and Polish (slice 13)

### Parallel Team Strategy

1. Everyone on Setup + Foundational
2. Then: Developer A — US1 backend, then US4/US5 backend; Developer B — upstream change and US3/US7; Developer C — frontend shell, US1/US2 frontend, then US4/US5 frontend; Developer D (after US1) — US6
3. US8 tests grow alongside each story; Polish at the end

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- The [Story] label ties a task to its user story for traceability
- Constraints live in data-model.md and the contracts; tasks cite them instead of repeating them — read the cited entity row before implementing
- Comments in code explain why only, and never contain links
- Run the generators named in a task as part of that task
- Commit after each task or logical group; nothing is pushed without human approval
- Open points listed at the end of research.md (upstream agreement, remote Alertmanager, threaded replies, cancel on edit, egress proxy) are unchanged by this task list and still await confirmation

## Implementation status

Tasks left unchecked, and why:

- **T080–T082, T128, T129**: changes to the external `github.com/grafana/alerting` module; they cannot be made in this repository.
- **T092, T132**: wait for the release of the tasks above. The link provider and the preview provider exist in `pkg/services/ngalert/actions/links/` but are not passed to the Alertmanager, so notifications do not carry response links yet.
- **T093**: the email templates need `ExtendedAlert.ResponseLinks` from the same upstream release; referencing the field before it exists breaks template execution.
- **T144**: `gen-feature-toggles`, `gen-go` (Wire) and the rules app generator were run. The OpenAPI files were updated by merging only the new routes and models, because a full `make swagger-gen` with the local tool rewrites thousands of unrelated lines. The generated `@grafana/api-clients` rules client was not regenerated. `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` was not regenerated: the repository reserves that step for a human.
- **T147**: needs three instances on one PostgreSQL database; not run.
- **T148**: Go lint, vet, unit tests, TypeScript check, ESLint, Prettier and Jest were run and pass; the SQL integration tests ran on SQLite only, not on PostgreSQL or MySQL.
- **T150**: scenarios 1, 2, 4, 5, 6 and 8 were run against a local build (the rate-cap step of 8 only through its integration test). Scenarios 3 and 7 need links in real notifications (T092).
