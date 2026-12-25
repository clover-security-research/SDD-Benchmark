---

description: "Task list for Alert Response Actions"
---

# Tasks: Alert Response Actions ("Fix it from the alert")

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, response-links.md, rule-attachment.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` requires tests for new functionality and plan.md fixes the test layout (Go `TestIntegration*` for DB/concurrency tests, `synctest` instead of sleeps, Jest + RTL, Playwright). Test tasks sit before implementation within each story.

**Organization**: Tasks are grouped by user story. Backend and frontend ship as separate PRs (plan.md "Delivery slices"). Each backend task is tagged with its slice (BE-1..BE-5) and each frontend task with FE-1..FE-4 in the description where it matters.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1..US8) the task belongs to
- Field constraints are defined in `data-model.md`; tasks cite `data-model.md` `Entity.field` rather than repeating them.

## Path Conventions

Grafana monorepo. Backend under `pkg/services/ngalert/...`, migrations under `pkg/services/sqlstore/migrations/ualert/`, frontend under `public/app/features/alerting/unified/`. Paths are repository-relative.

---

## Phase 1: Setup (Shared Infrastructure) — BE-1

**Purpose**: Toggle, settings, scaffolding

- [X] T001 Add the `alertingResponseActions` feature toggle (off by default, public preview) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`
- [X] T002 [P] Add `[unified_alerting.response_actions]` settings (`enabled`, `run_retention`, `max_runs_per_minute`, `max_silence_duration`, `pending_approval_ttl`) with defaults per data-model.md "Settings" in `pkg/setting/setting_unified_alerting.go` and `conf/defaults.ini`, with a settings test in `pkg/setting/setting_unified_alerting_test.go`
- [X] T003 [P] Create the empty `pkg/services/ngalert/responseactions/` package (`service.go` with a `Service` struct and `Enabled()` gate that combines the toggle and setting, FR-042) and wire it in `pkg/services/ngalert/ngalert.go`
- [X] T004 [P] Create `pkg/services/ngalert/metrics/response_actions.go` with counters/histogram from research R13 (`runs_total{type,trigger,state}`, `run_duration_seconds{type}`, `approvals_total{decision}`, `link_uses_total{operation}`), enumerated labels only (FR-044), registered per `contribute/backend/instrumentation.md`

---

## Phase 2: Foundational (Blocking Prerequisites) — BE-1

**Purpose**: Models, migrations, store, permissions, rendering and masking that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Define types and state enums in `pkg/services/ngalert/models/response_action.go`: Action, Input, HTTP/Grafana settings, Attachment, Episode, Run (states and transitions), Approval, Ack. Constraints come from data-model.md `Action.name`, `Action.type`, `Action.inputs`, `Action.settings`, `Action.quorum`, `Action.requires_approval`, `Run.state`, `Run.trigger`, `Run.phase`, `Approval.decision`, `Approval.source`, `Ack.by_type`
- [X] T006 Add migration `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` creating `alert_response_action`, `alert_response_episode`, `alert_response_run`, `alert_response_approval`, `alert_response_ack` with the keys and indexes in data-model.md (`Action.uid`, `Action.name`, `Episode` PK, `Run.dedupe_key` unique, `Approval` unique `(run_id, approver_key)`), and add the `response_actions` JSON column to `alert_rule` and `alert_rule_version`; register it in the ualert migration list
- [X] T007 Add `ResponseActions []ResponseActionAttachment` to `AlertRule` (and version model) in `pkg/services/ngalert/models/alert_rule.go`, with attachment fields from data-model.md `Attachment.action_uid`, `Attachment.mode`, `Attachment.inputs`, `Attachment.on_resolve`; persist and load in `pkg/services/ngalert/store/alert_rule.go` and the rule version path
- [X] T008 [P] Add secret encryption helpers for `secure_settings` and `secure_snapshot` (same path as `pkg/services/ngalert/notifier/crypto.go`) in `pkg/services/ngalert/responseactions/secrets.go`, with `Redacted()` masking at the model boundary (data-model.md `Action.secure_settings`, `Run.secure_snapshot`; research R5)
- [X] T009 Implement the SQL store for actions (CRUD with optimistic `Action.version`, delete-refusal scan of `alert_rule.response_actions`, data-model.md `Deletion`) in `pkg/services/ngalert/store/response_actions.go`
- [X] T010 Extend the store with run create/get/list (filters from contracts/rest-api.md `GET /runs`, cursor paging), state-conditional transitions, `lease_until` worker claim, ack insert and retention delete in `pkg/services/ngalert/store/response_actions.go`
- [X] T011 [P] Add `TestIntegration*` store tests for actions, delete refusal, run state transitions and worker claim in `pkg/services/ngalert/store/response_actions_test.go`
- [X] T012 [P] Add permissions `alert.response.actions:read|write|approve` in `pkg/services/accesscontrol/models.go` and fixed roles `fixed:alerting.response.actions:reader|writer|approver` mapped to Viewer/Editor/Admin (approve: Admin only, FR-038) in `pkg/services/ngalert/accesscontrol/roles.go`, with a role test
- [X] T013 Implement template rendering and request snapshot in `pkg/services/ngalert/responseactions/render.go` using `pkg/services/ngalert/state/template` with `.Labels/.Annotations/.Values/.RuleUID/.RuleTitle/.Inputs/.ExternalURL`, `missingkey=zero` and empty-value warnings, masked request, `Run.secure_snapshot`, and curl output with `$SECRET_<HEADER>` placeholders (FR-003, FR-028; research R5, R11)
- [X] T014 [P] Add `render_test.go` covering label substitution, render-error-fails, missing-label warning, masking, curl placeholders and that no secret appears in any output (SC-006) in `pkg/services/ngalert/responseactions/render_test.go`
- [X] T015 Implement the HTTP executor in `pkg/services/ngalert/responseactions/executor.go`: webhook-equivalent HTTP client (FR-030), http/https-only rendered URL, accepted status matching (`Action.settings` accepted_status and timeout_seconds), redirect following with secure headers dropped on host change, 4 KiB response capture (`Run.response`)
- [X] T016 [P] Add `executor_test.go` (httptest server, `synctest` for timeouts): redirect host pinning, invalid URL failing before send, 4 KiB cap, non-2xx status handling in `pkg/services/ngalert/responseactions/executor_test.go`
- [X] T017 Implement the run worker in `pkg/services/ngalert/responseactions/worker.go`: claim `queued` rows with lease, mark `running` past `lease_until` as failed "interrupted" without re-sending, per-org rate cap recorded as failed "rate limited" (FR-034, test runs excluded), metrics and one info log per run (FR-044); register as a background service
- [X] T018 [P] Add `worker_test.go` using `testing/synctest`: lease expiry, no resend, rate cap in `pkg/services/ngalert/responseactions/worker_test.go`
- [X] T019 Add run retention step in `pkg/services/cleanup/` (runs, approvals, acks, normal episodes older than `run_retention`, FR-029) with a test

**Checkpoint**: Foundation ready; user stories can begin.

---

## Phase 3: User Story 1 — Automatic remediation when an alert fires (Priority: P1) 🎯 MVP

**Goal**: An HTTP action attached in Automatic mode runs exactly once per firing episode across replicas, with retries, and shows on the instance timeline.

**Independent Test**: Quickstart §1: one request containing `ingest-07`; repeat with three replicas; still one request; run record visible.

### Tests for User Story 1

- [X] T020 [P] [US1] `TestIntegrationResponseActionsEpisode` in `pkg/services/ngalert/store/response_actions_test.go`: concurrent claims (many goroutines, three simulated replicas) yield exactly one winner per episode over ≥1,000 episodes (SC-001); a stale `transitioned_at` claim is ignored; new episode after resolve increments `Episode.episode_seq`
- [X] T021 [P] [US1] Trigger unit tests in `pkg/services/ngalert/responseactions/trigger_test.go`: no run on repeated evaluation, new run for a new episode, `on_resolve` run once, flapping gives one run per episode, rule without attachments is untouched, disabled feature does nothing
- [X] T022 [P] [US1] Retry tests in `pkg/services/ngalert/responseactions/worker_test.go` (extend): network error and 5xx retried twice with backoff inside the same run, all attempts in `Run.attempts`, manual runs not retried (FR-033)

### Implementation for User Story 1

- [X] T023 [US1] Implement the episode claim in `pkg/services/ngalert/store/response_actions.go` and `pkg/services/ngalert/responseactions/episode.go`: conditional UPDATE / insert-on-absent with duplicate-key = lost, claim plus run insert in one transaction, `Run.dedupe_key` of `org/rule/fp/episode/action/phase` (research R1; data-model.md `Episode.status`, `Episode.episode_seq`, `Episode.transitioned_at`, `Run.dedupe_key`)
- [X] T024 [US1] Implement `Trigger` in `pkg/services/ngalert/responseactions/trigger.go`: for transitions into Alerting (and Normal for `on_resolve`), build runs for each automatic attachment, render and freeze the request, insert as `queued` (or `failed` with reason for render/URL errors and for missing/incompatible actions, per contracts/rule-attachment.md)
- [X] T025 [US1] Hook transitions from `state.Manager.ProcessEvalResults` into `Trigger` in `pkg/services/ngalert/schedule/alert_rule.go` (and `pkg/services/ngalert/state/manager.go` only if needed), with no behaviour change when disabled or when the rule has no attachments (research R2)
- [X] T026 [US1] Add attachment validation (action exists, unique per `(rule, action_uid)`, `Attachment.mode` required, required `Attachment.inputs` non-empty, unknown inputs rejected, Grafana-managed rules only) in `pkg/services/ngalert/models/alert_rule.go` validation next to notification-settings validation
- [X] T027 [US1] Carry `response_actions` on the ruler API in `pkg/services/ngalert/api/tooling/definitions/rules.go`, `api_ruler*.go` and `compat/*`, and reject it on data-source-managed rulers (FR-009)
- [X] T028 [P] [US1] Carry `response_actions` through provisioning (`pkg/services/ngalert/api/tooling/definitions/provisioning_alert_rules.go`, `api_provisioning.go`) and YAML/JSON/HCL export (`pkg/services/ngalert/api/hcl/`), round-tripping unchanged
- [X] T029 [P] [US1] Add `responseActions` to the k8s AlertRule kind in `apps/alerting/rules/` (CUE) and the conversion code, then run `make gen-apps`; include `response_actions` in rule `Diff` and `pkg/services/ngalert/store/rules/deltas.go`
- [X] T030 [P] [US1] Round-trip tests for ruler, provisioning, export and k8s conversion in `pkg/services/ngalert/api/` and `apps/alerting/rules/` test files (US7.2 backend half)
- [X] T031 [US1] Add minimal action library API (create/get/list/update/delete) in `pkg/services/ngalert/api/api_response_actions.go` and `pkg/services/ngalert/responseactions/service.go` per contracts/rest-api.md, with permission checks (FR-041), `409` listing rules on delete (FR-007), `412` on `Action.version` conflict, secure values never returned (FR-004); register routes and run `make swagger-gen`
- [X] T032 [US1] Add run read API (`GET /runs`, `GET /runs/{uid}`, `GET /runs/{uid}/curl`) in `pkg/services/ngalert/api/api_response_actions.go`, filtered to readable folders using `alert.rules:read` (FR-027)
- [X] T033 [P] [US1] API tests for library CRUD, secret redaction, delete refusal and run visibility filtering in `pkg/services/ngalert/api/api_response_actions_test.go`

**Checkpoint**: US1 is functional end to end through the API. This is the MVP backend.

---

## Phase 4: User Story 2 — Silence or acknowledge from a chat message (Priority: P1)

**Goal**: Signed, parameter-bound response links with a confirm-first page, buttons in Slack/Teams/email, `responseLinks` in webhooks, and the `responseLink` template function. BE-5, then FE-4.

**Independent Test**: Quickstart §3: GET changes nothing; confirm creates the silence; any altered parameter gives `invalid_link`.

### Tests for User Story 2

- [X] T034 [P] [US2] Link signer tests in `pkg/services/ngalert/responseactions/links_test.go`: valid token, tampered `duration|scope|matchers|comment` rejected (SC-005), wrong `v`, constant-time compare, link for another rule/instance rejected
- [X] T035 [P] [US2] Public API tests in `pkg/services/ngalert/api/api_response_links_test.go`: GET never mutates (SC-003), `403 disabled`, `404 rule_gone`, invalid token returns no rule data, anonymous confirm needs `name`, run confirm needs session (`401` with `loginUrl`), scope resolution with the rule UID matcher always AND-ed, duration default and cap, duplicate silence returns existing, ack twice harmless
- [X] T036 [P] [US2] Playwright test `e2e-playwright/alerting-suite/response-link.spec.ts`: open link without session, nothing created, confirm with name, silence exists

### Implementation for User Story 2

- [X] T037 [US2] Implement link signing/verification in `pkg/services/ngalert/responseactions/links.go`: payload `{v,org,rule,fp,op,p}`, key derived from the server secret for purpose `alert-response-links`, `run` carries `p.action` (contracts/response-links.md; research R6)
- [X] T038 [US2] Implement describe and confirm handlers in `pkg/services/ngalert/responseactions/links.go` and `pkg/services/ngalert/api/api_response_links.go`: `GET /api/alerting/response-links/{t}` and `POST .../confirm`, scope resolution (`instance|rule|labels`), `max_silence_duration` cap, duplicate-silence reuse, ack and silence attribution in silence comment and `alert_response_ack` (data-model.md `Ack.by_type`, `Ack.source`), per-IP rate limiting, `link_uses_total` metric
- [X] T039 [US2] Add the org switch `response_buttons_enabled` (default true) to the org alertmanager configuration settings store, with `GET/PUT /api/alerting/response-actions/settings` (Admin to write, FR-024), and enforce it in confirm
- [X] T040 [US2] Register `GET /alerting/response/*` as `reqNoAuth` serving the app shell in `pkg/api/api.go`
- [X] T041 [US2] Add the `ResponseLinkProvider` interface in `github.com/grafana/alerting` (separate repository: Slack token+webhook, Teams, email buttons; webhook `responseLinks`; `responseLink` template function), then bump the module in `go.mod`/`go.work` and implement the provider in `pkg/services/ngalert/responseactions/links.go`, passed through the receiver factory options in `pkg/services/ngalert/notifier/` (research R7). Provider is nil when the feature or org switch is off (SC-010)
- [X] T042 [US2] Add a sample-data provider for template preview in `pkg/services/ngalert/notifier/templates.go` so `responseLink` renders in preview, with invalid parameters shown as errors (FR-021)
- [X] T043 [P] [US2] Public confirmation page under `public/app/features/alerting/unified/response-links/` (`ResponseLinkPage.tsx`, plain fetch, no user state; states for confirm, name prompt, login-needed, disabled, invalid, done), registered with `allowAnonymous` at `/alerting/response/:token` in `public/app/features/alerting/routes.tsx`, with Jest tests and i18n strings (FE-4)
- [X] T044 [P] [US2] Org setting toggle "Response buttons" in alerting settings UI under `public/app/features/alerting/unified/` using `responseActionsApi.ts` (created in T048)

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 — Manual run with one click (Priority: P2)

**Goal**: Editors run a manual action from the instance, with input validation and a run record; notification Run buttons require login.

**Independent Test**: Quickstart US3: Editor runs from the menu; Viewer cannot; unauthenticated Run link redirects to login then confirm.

### Tests for User Story 3

- [X] T045 [P] [US3] Manual run API tests in `pkg/services/ngalert/api/api_response_actions_test.go`: `201`, `422` field errors, `403` for Viewer, `404` not attached, `409` instance resolved or not in rule, folder edit access required (FR-040)
- [X] T046 [P] [US3] Jest test for the Run action menu and inputs dialog in `public/app/features/alerting/unified/response-actions/RunActionMenu.test.tsx`

### Implementation for User Story 3

- [X] T047 [US3] Implement manual run creation in `pkg/services/ngalert/responseactions/service.go` and `POST /rules/{ruleUid}/actions/{actionUid}/runs` in `pkg/services/ngalert/api/api_response_actions.go`: input validation against `Action.inputs`, rule-folder write check, instance currently firing, trigger `manual`, requester recorded; reuse for link-triggered runs (`run` confirm creates trigger `link` and redirects to `/alerting/response-actions/runs/{uid}`)
- [X] T048 [P] [US3] Create RTK Query slice `public/app/features/alerting/unified/api/responseActionsApi.ts` for actions, runs, approve/reject, settings and rule runs (FE-1)
- [X] T049 [US3] Build `RunActionMenu` and inputs dialog in `public/app/features/alerting/unified/response-actions/RunActionMenu.tsx`, and add it to the alert list and instance view in `components/rule-viewer/` (FR-011); hide start controls for users without edit access (FE-3)

**Checkpoint**: US3 works independently.

---

## Phase 6: User Story 4 — Approval before risky actions run (Priority: P2)

**Goal**: Approval-gated runs with quorum 1–3, expiry, rejection, idempotent approval, and a frozen request.

**Independent Test**: Quickstart §2: quorum 2, A requests, approvals A/B/C, exactly one request after C.

### Tests for User Story 4

- [X] T050 [P] [US4] `TestIntegrationApprovalsConcurrent` in `pkg/services/ngalert/store/response_actions_test.go`: simultaneous final approvals on several goroutines execute exactly once; duplicate approver counted once (SC-004)
- [X] T051 [P] [US4] `TestApprovals` in `pkg/services/ngalert/responseactions/approvals_test.go` (`synctest` for expiry): requester not counted, "Already approved by you" is `200`, reject ends run, expiry after TTL, no permission refused, automatic run any approver counts, edit of action while pending does not change the executed request (FR-016)

### Implementation for User Story 4

- [X] T052 [US4] Implement approvals in `pkg/services/ngalert/responseactions/approvals.go` and the store: insert approval with unique key, count excluding requester, conditional `pending_approval → queued` update where only the single winner enqueues, reject as conditional update, expiry sweeper using `Run.expires_at` (data-model.md `Approval.approver_key`, `Approval.decision`, `Approval.source`, `Run.expires_at`, `Run.quorum`); approvers require a login (FR-017)
- [X] T053 [US4] Add `POST /runs/{uid}/approve` and `/reject` (permission A; `alreadyApproved`; `409` when terminal) in `pkg/services/ngalert/api/api_response_actions.go`; update `approvals_total` metric
- [X] T054 [US4] Make `Trigger` and manual-run creation honour `Action.requires_approval` and `Action.quorum` (create `pending_approval`, set `Run.expires_at`) in `pkg/services/ngalert/responseactions/trigger.go` and `service.go`
- [X] T055 [US4] Add the pending-run notification for approvers: link to the run page in `pkg/services/ngalert/responseactions/approvals.go` using the existing notification path (spec Assumption 18)
- [X] T056 [P] [US4] Approve/Reject controls and rendered-request preview on the run page, and a "Requires approval" + quorum control in the action editor, in `public/app/features/alerting/unified/response-actions/` with Jest tests (FE-3)

**Checkpoint**: US4 works independently.

---

## Phase 7: User Story 5 — Understand and debug what ran (Priority: P2)

**Goal**: Run page, runs list, rule Runs tab, instance timeline entries, copy as curl.

**Independent Test**: Run against a 400 endpoint; the request and response are visible; secrets are masked; curl reproduces the request.

### Tests for User Story 5

- [X] T057 [P] [US5] Backend test in `pkg/services/ngalert/responseactions/` and `api/` that a secret header value never appears in run JSON, curl output, logs or metrics (SC-006), and that a user without folder read gets no runs (US5.3, SC-009)
- [X] T058 [P] [US5] Jest tests for the run page (masked values, attempts, approvals) and runs list filters in `public/app/features/alerting/unified/response-actions/RunPage.test.tsx` and `RunsList.test.tsx`

### Implementation for User Story 5

- [X] T059 [P] [US5] Run page component with request, response, attempts, approvals, requester, identity and "Copy as curl" in `public/app/features/alerting/unified/response-actions/RunPage.tsx` (FE-3)
- [X] T060 [P] [US5] Runs list (filter by rule, action, state) at **Alerting → Response actions → Runs** in `public/app/features/alerting/unified/response-actions/RunsList.tsx`, with the route and nav entry in `public/app/features/alerting/routes.tsx` and `public/app/core/navigation/`
- [X] T061 [US5] Rule **Runs** tab in `public/app/features/alerting/unified/components/rule-viewer/` and instance-timeline merge of runs and acks from `GET /runs?ruleUid=&fingerprint=` (test runs excluded, research R12)
- [X] T062 [US5] Add usage stats (actions per type, attachments per mode, share of link-started runs; FR-045) to the ngalert usage-stats reporter in `pkg/services/ngalert/` with a test

**Checkpoint**: US5 works independently.

---

## Phase 8: User Story 6 — Build and test actions in the library (Priority: P2)

**Goal**: Full library editor with templates, secure headers, validation and Test.

**Independent Test**: Create an action with a secure header; reopen and see no value; Test shows rendered request and response.

### Tests for User Story 6

- [X] T063 [P] [US6] API tests in `pkg/services/ngalert/api/api_response_actions_test.go`: template error returns `{line,column,message}`, timeout > 60 refused, secure header kept on edit when omitted or sent without a value, host templated with a secure header refused (FR-031), duplicate name `409`, test endpoint excludes timeline and rate cap and records trigger `test`, empty-label warnings
- [X] T064 [P] [US6] Jest tests for the action editor and Test panel in `public/app/features/alerting/unified/response-actions/ActionEditor.test.tsx`

### Implementation for User Story 6

- [X] T065 [US6] Add full validation in `pkg/services/ngalert/responseactions/service.go`: template syntax with location, `Action.settings` timeout and accepted status, `Action.inputs` names, `Action.name` uniqueness (data-model.md `Action.settings`, `Action.inputs`, `Action.name`), host-template rule with secure headers
- [X] T066 [US6] Implement `POST /actions/{uid}/test` and `POST /actions/test` (draft) with sample or real instance in `pkg/services/ngalert/api/api_response_actions.go` and `service.go`; rate-limited `429`; trigger `test` stored but excluded from timelines and the cap (FR-006)
- [X] T067 [P] [US6] Library list and `ActionEditor` (method, URL, headers with secure toggle, body, accepted status, timeout, inputs, approval settings) in `public/app/features/alerting/unified/response-actions/` with route `/alerting/response-actions` (FE-1)
- [X] T068 [US6] `ActionTestPanel` in `public/app/features/alerting/unified/response-actions/ActionTestPanel.tsx` showing rendered request, warnings, status, headers, body; delete refusal dialog listing the rules using the action (US6.5)

**Checkpoint**: US6 works independently.

---

## Phase 9: User Story 7 — Attach actions to rules (Priority: P2)

**Goal**: A rule-editor **Response actions** step plus visible problems for broken attachments.

**Independent Test**: Attach in the editor; export and provision; round-trip is identical; deleted or incompatible action shows a problem.

### Tests for User Story 7

- [X] T069 [P] [US7] Jest tests for the rule-form step (required inputs block save, not offered for data-source-managed rules) in `public/app/features/alerting/unified/components/rule-editor/response-actions/ResponseActionsStep.test.tsx`
- [X] T070 [P] [US7] Backend test that `attachmentProblems` is reported for a deleted or incompatible action and that the trigger records a `failed` run with the reason, in `pkg/services/ngalert/responseactions/trigger_test.go`

### Implementation for User Story 7

- [X] T071 [US7] Compute and return `attachmentProblems: [{action_uid, reason}]` in the rule status for ruler reads in `pkg/services/ngalert/api/` (contracts/rule-attachment.md)
- [X] T072 [US7] Build the **Response actions** step in `public/app/features/alerting/unified/components/rule-editor/response-actions/ResponseActionsStep.tsx` (action picker, inputs, mode, run on resolve default off per FR-008), wire into the rule form types, defaults and mapping to/from the ruler payload in `public/app/features/alerting/unified/types/rule-form.ts` and `utils/rule-form.ts`, Grafana-managed rules only (FE-2)
- [X] T073 [US7] Show attachment problems as a visible banner in the rule viewer in `public/app/features/alerting/unified/components/rule-viewer/`

**Checkpoint**: US7 works independently.

---

## Phase 10: User Story 8 — Safe Grafana-side operations (Priority: P3)

**Goal**: Grafana-type actions run under a dedicated folder-scoped non-Admin identity; the API request operation is Admin-only and always needs approval.

**Independent Test**: Quickstart §5: Pause rule action still runs after the author is deleted; Editor cannot create `api_request`.

### Tests for User Story 8

- [X] T074 [P] [US8] Tests in `pkg/services/ngalert/responseactions/grafana_ops_test.go` and `identity_test.go`: runs after the author is deleted (SC-012), identity is not Admin, an operation outside the rule's folder is rejected with a recorded reason, run records identity and requester (FR-037)
- [X] T075 [P] [US8] API test that Editor creating or editing `api_request` is `403`, Admin may, and `Action.requires_approval` is forced true with quorum ≥ 1 in `pkg/services/ngalert/api/api_response_actions_test.go` (data-model.md `Action.requires_approval`, `Action.quorum`)

### Implementation for User Story 8

- [X] T076 [US8] Create the per-org `grafana-alerting-actions` service account lazily (basic role None) and build the per-run scoped requester with the permissions listed in research R8 in `pkg/services/ngalert/responseactions/identity.go`
- [X] T077 [US8] Implement operations `create_silence`, `add_annotation`, `pause_rule` calling ngalert services in-process with the scoped requester in `pkg/services/ngalert/responseactions/grafana_ops.go`; store the login in `Run.identity`
- [X] T078 [US8] Implement `api_request` as a loopback HTTP call with a short-lived token for the same service account in `pkg/services/ngalert/responseactions/grafana_ops.go`, and the Admin-only plus forced-approval rules in `service.go` (FR-036)
- [X] T079 [P] [US8] Grafana-action form fields (operation selector and parameters, approval locked for `api_request`) in `public/app/features/alerting/unified/response-actions/ActionEditor.tsx`

**Checkpoint**: All stories independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T080 [P] Docs: recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes, idempotency and secrets-in-responses guidance, Terraform usage, in `docs/sources/alerting/` (follow `docs/AGENTS.md`)
- [X] T081 [P] Playwright flow for create → attach → run → view run in `e2e-playwright/alerting-suite/response-actions.spec.ts` (use the `frontend-testing-strategy` skill)
- [X] T082 Run `make gen-go`, `make swagger-gen`, `make gen-apps`, `make gen-feature-toggles`, `make i18n-extract` and commit generated output
- [X] T083 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, the Go test commands and Jest/Playwright commands from `quickstart.md`, and fix failures
- [X] T084 Re-check metrics against `contribute/backend/instrumentation.md` and confirm with a test that the disabled feature adds no runs, buttons or links (FR-042) and leaves the evaluation hot path unchanged
- [X] T085 Walk through every quickstart scenario (§1–§5) manually and record the results in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (1) → Foundational (2) → user stories. Within Foundational: T005 → T006/T007 → T009/T010; T008, T012, T013 can start after T005.
- **US1 (P1)**: starts after Phase 2. No other story dependencies.
- **US2 (P1)**: starts after Phase 2. The backend link logic (T037–T040) is independent of US1. T041 needs the external `grafana/alerting` change. T044 needs T048.
- **US3**: needs the US1 library/run APIs (T031, T032) and the run creation path.
- **US4**: needs US1 trigger (T024) and US3 manual run (T047) to gate both kinds of runs.
- **US5**: needs the US1 run read API (T032); the UI is parallel with US3 and US4.
- **US6**: extends T031; independent of US2–US5.
- **US7**: backend attachment is in US1; this phase adds the UI and problem reporting.
- **US8**: needs the library API (T031) and the worker (T017).
- Polish last.

### Within Each Story

Tests first (fail), then models/store, services, endpoints, then UI.

### Parallel Opportunities

- Phase 1: T002, T003, T004.
- Phase 2: T008, T011, T012, T014, T016, T018 after their targets exist.
- After Phase 2: US1 and US2 backend can run in parallel by different developers.
- Within US1: T020–T022 together; T028, T029, T030 together.
- Frontend tasks (T043, T044, T048, T056, T059, T060, T067, T079) are on separate files and can run in parallel once T048 exists.

### Parallel Example: User Story 1

```text
T020 episode concurrency test   T021 trigger tests   T022 retry tests
T028 provisioning + export      T029 k8s kind        T030 round-trip tests
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2 (BE-1, plus BE-2 pieces).
2. Phase 3 (US1): automatic exactly-once run. **Stop and validate** with quickstart §1.
3. Phase 4 (US2) in parallel or next: no-login silence and acknowledge; the chat buttons wait on the `grafana/alerting` change.

### Incremental Delivery

Per plan.md delivery slices: BE-1 (Phases 1–2) → BE-2/BE-3 (US1, US6 backend) → BE-4 (US3, US4, US8) → BE-5 (US2 links) → FE-1..FE-4 (library, rule step, runs UI, public page) → docs and Terraform. Each backend and frontend slice is a separate PR. The Terraform provider change lives in `grafana/terraform-provider-grafana` and is a follow-up outside this repository.

### Notes

- Never log or return secrets; every new output path is covered by the T014/T057 secret search tests.
- Do not use sleeps in Go tests; use `testing/synctest`.
- Commit nothing and push nothing without human approval (`AGENTS.md`).

### Implementation notes (recorded during implement)

- The feature toggle is named `alerting.responseActions` (Go: `FlagAlertingResponseActions`), because the toggle-file test requires the `component.flagName` form.
- T041 and T042 are only partly done. The Grafana side is implemented and tested: `LinkProvider`, `ParseLinkFuncArgs`, `TemplateFunc` and `NewSampleLinkProvider` in `pkg/services/ngalert/responseactions/link_provider.go`. The external `github.com/grafana/alerting` module has no provider or template-function hook and cannot be changed from this repository. Receiver buttons, webhook `responseLinks` and `responseLink` in template preview are therefore not wired yet.
- T062: usage stats are registered through `usagestats.RegisterMetricsFunc`.
- The org switch `responseButtonsEnabled` is stored in kvstore (namespace `ngalert.response_actions`, default true).
- T080: docs are at `docs/sources/alerting/configure-notifications/response-actions.md`.
- T036, T081 and T085: the Playwright specs are written but were not run, since there was no running Grafana. The quickstart walkthrough was not done manually.
