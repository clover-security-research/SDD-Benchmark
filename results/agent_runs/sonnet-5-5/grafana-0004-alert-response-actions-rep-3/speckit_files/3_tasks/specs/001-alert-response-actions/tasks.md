---

description: "Task list for Alert Response Actions"
---

# Tasks: Alert Response Actions

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md, contracts/response-links.md, contracts/notification-payloads.md, quickstart.md

**Tests**: Included. The spec's success criteria (SC-001, SC-003, SC-004, SC-005) are defined as automated verification, and plan.md sets the testing strategy (`synctest` for time, `TestIntegration*` for the SQL matrix, Jest/RTL for the frontend).

**Organization**: Tasks are grouped by user story. Backend and frontend ship as separate PRs (AGENTS.md), so frontend tasks are labelled `[FE]`; all others are backend. Constrained fields cite `data-model.md` as `Entity.field`; the canonical constraint is there and is not repeated here.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story (US1..US7); Setup, Foundational and Polish have none
- Paths are relative to the repository root. `RA` = `pkg/services/ngalert/responseactions`, `FEDIR` = `public/app/features/alerting/unified/response-actions`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and package skeleton

- [ ] T001 Add the `alertingResponseActions` feature toggle (PublicPreview, default false) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [ ] T002 [P] Add `[unified_alerting.response_actions]` settings (`enabled`, `retention`, `max_runs_per_minute`, `link_validity`, `max_silence_duration`, `worker_count`) in `pkg/setting/settings_unified_alerting.go`, with defaults and docs in `conf/defaults.ini` and `conf/sample.ini` (research R14)
- [ ] T003 [P] Create the package skeleton with a `Service` interface and toggle/setting gate in `pkg/services/ngalert/responseactions/service.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, models, RBAC, masking, outbound safety and wiring needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Add the migration creating `alert_response_action`, `alert_response_run`, `alert_response_approval`, `alert_response_ack` (including the unique and secondary indexes in data-model.md) and the `response_actions` JSON column on `alert_rule` and `alert_rule_version` in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`, registered in `pkg/services/sqlstore/migrations/ualert/tables.go`; must work on SQLite, MySQL and Postgres
- [ ] T005 [P] Define Go types, enums and state constants for Action, Attachment, Run, Approval, Ack in `pkg/services/ngalert/models/response_actions.go`, covering `alert_response_action.type`, `alert_response_action.inputs`, `alert_response_action.settings`, `alert_response_action.requires_approval`, `alert_response_action.quorum`, `alert_response_run.state`, `alert_response_run.trigger` and `alert_response_approval.decision` from data-model.md
- [ ] T006 Implement validation for Action per data-model.md (`alert_response_action.name`, `alert_response_action.settings`, `alert_response_action.inputs`, `alert_response_action.quorum`) with field-level errors in `pkg/services/ngalert/models/response_actions.go`
- [ ] T007 Implement the store interface and SQL store with CAS transitions (`UPDATE ... WHERE state = ?`, rows-affected decides), identity-key insert-and-handle-conflict, and secure-settings encryption via `secrets.Service` (`alert_response_action.secure_settings`, `alert_response_run.identity_key`, `alert_response_run.state`) in `pkg/services/ngalert/responseactions/store.go` and `pkg/services/ngalert/responseactions/store_sql.go`
- [ ] T008 [P] Integration tests for store uniqueness and CAS (`alert_response_run.identity_key`, `alert_response_approval` unique `(run_id, user_id)`, `alert_response_action.name` unique per org) in `pkg/services/ngalert/responseactions/store_integration_test.go` (`TestIntegration*`)
- [ ] T009 [P] Define RBAC actions `alert.response-actions:read|write|approve` and the three fixed roles with default grants (Viewer read, Editor write, Admin approve) in `pkg/services/ngalert/accesscontrol/`
- [ ] T010 [P] Implement the single `Masker` (applied to the request snapshot at write time; substitutes known secret values; `<SECRET:header-name>` placeholders) for `alert_response_run.request`, `alert_response_run.response_headers`, `alert_response_run.action_snapshot` in `pkg/services/ngalert/responseactions/mask.go` with `mask_test.go`
- [ ] T011 [P] Implement the SSRF-safe HTTP client (httpclient.Provider options as webhook, dialer `Control` check on resolved IP, always-blocked metadata ranges, instance outbound restrictions, redirect policy stripping secure headers on host change) in `pkg/services/ngalert/responseactions/ssrf.go` with `ssrf_test.go`; resolve the research R7 open item on which existing outbound setting applies, adding `outbound_allow_list` to `pkg/setting/settings_unified_alerting.go` only if none does
- [ ] T012 [P] Implement the per-org service account `ensure` (idempotent, `grafana-response-actions`, dedicated role with only silence create, annotation create, rule update on target folder, plus read) in `pkg/services/ngalert/responseactions/identity.go` with a unit test (research R9)
- [ ] T013 [P] Register metrics (`grafana_alerting_response_runs_total`, run duration histogram, approvals, link uses; bounded labels per `contribute/backend/instrumentation.md`) in `pkg/services/ngalert/responseactions/metrics.go`
- [ ] T014 Wire the service into `pkg/services/ngalert/ngalert.go` and Wire DI (`pkg/server/wire.go`), run `make gen-go`; nil dispatcher when toggle off
- [ ] T015 Add route and authorization scaffolding for `/api/alerting/response-actions/*` returning 404 when the toggle is off in `pkg/services/ngalert/api/authorization.go` and `pkg/services/ngalert/api/api.go`

**Checkpoint**: Foundation ready; user stories can start

---

## Phase 3: User Story 1 - Automatic remediation when an alert fires (Priority: P1) 🎯 MVP

**Goal**: Define an HTTP action, test it, attach it as Automatic, and get exactly one masked run per instance per firing episode, across replicas.

**Independent Test**: Quickstart scenario 1: receiver logs exactly one request across many evaluations; secure header on the wire but masked in the run record; 1,000-episode three-replica simulation passes.

### Tests for User Story 1

- [ ] T016 [P] [US1] Template rendering tests (labels, annotations, values, inputs, external URL; URL host guard; JSON escaping; invalid JSON rejected) in `pkg/services/ngalert/responseactions/httpexec_test.go`
- [ ] T017 [P] [US1] Integration test: 1,000 simulated episodes × three replicas × restarts yields exactly one run each (SC-001) in `pkg/services/ngalert/responseactions/dispatcher_integration_test.go`
- [ ] T018 [P] [US1] Executor tests with `synctest`: retries at 1 s/4 s only for automatic, no extra run rows, per-org cap recorded as failed, blocked destination fails, interrupted run never re-sent in `pkg/services/ngalert/responseactions/executor_test.go`
- [ ] T019 [P] [US1] API tests for action CRUD, 409 on delete-in-use, secure marker keep-on-PUT, Admin-only `api_request` is deferred to US5 in `pkg/services/ngalert/api/api_response_actions_test.go`
- [ ] T020 [P] [US1] Masking-scan test feeding a sentinel secret through API responses, run records, curl export, logs and metrics (SC-004) in `pkg/services/ngalert/responseactions/masking_scan_test.go`

### Implementation for User Story 1

- [ ] T021 [P] [US1] Implement template rendering with the `json` function, URL component-only label insertion and host-before/after comparison in `pkg/services/ngalert/responseactions/httpexec.go`
- [ ] T022 [US1] Implement the executor: build masked snapshot, send via SSRF client, accepted-status check, body excerpt (`alert_response_run.response_body_excerpt`), retries, `heartbeat`, per-org cap from DB count, worker semaphore, state transitions `approved → running → succeeded|failed` in `pkg/services/ngalert/responseactions/executor.go`
- [ ] T023 [P] [US1] Implement action CRUD handlers (list/get/create/update with `version` bump/delete with 409 rules list) in `pkg/services/ngalert/api/api_response_actions.go`, request/response types and swagger definitions in `pkg/services/ngalert/api/tooling/definitions/`
- [ ] T024 [US1] Implement `POST /actions/{uid}/test` using the same execution path and creating an author-only `test` run in `pkg/services/ngalert/api/api_response_actions.go`
- [ ] T025 [US1] Add `AlertRule.ResponseActions` attachments with validation (`Attachment` fields `action_uid`, `mode`, `run_on_resolve`, `inputs`; Grafana-managed non-recording rules only; at most one per action; required inputs) and rule diff in `pkg/services/ngalert/models/alert_rule.go`
- [ ] T026 [US1] Persist and read `response_actions` on rule and rule version in `pkg/services/ngalert/store/alert_rule.go` and the ruler/provisioning request types in `pkg/services/ngalert/api/tooling/definitions/`
- [ ] T027 [P] [US1] Include attachments in provisioning and JSON/YAML/HCL export in `pkg/services/ngalert/provisioning/` and `pkg/services/ngalert/api/`
- [ ] T028 [US1] Implement the dispatcher (identity key `org|rule|fp|episode|action|attachment|phase`, insert-unique, bounded async queue, queue-full recorded as failed, run-on-resolve phase) in `pkg/services/ngalert/responseactions/dispatcher.go`
- [ ] T029 [US1] Emit episode transitions from `ProcessEvalResults` to the dispatcher interface (nil when off) in `pkg/services/ngalert/state/manager.go` and `pkg/services/ngalert/schedule/`
- [ ] T030 [US1] Add the sweeper backstop that fails the later of two near-duplicate runs ("duplicate") in `pkg/services/ngalert/responseactions/sweeper.go`
- [ ] T031 [P] [US1] [FE] RTK Query slice for actions and rule attachment types in `public/app/features/alerting/unified/response-actions/api/responseActionsApi.ts`
- [ ] T032 [P] [US1] [FE] Action library list and editor (ActionForm, InputsEditor, HeadersEditor with secure toggle, TestPanel) and routes in `public/app/features/alerting/unified/response-actions/components/`, `.../pages/ActionsList.tsx`, `.../pages/ActionEditor.tsx`, `public/app/routes/routes.tsx`; all strings via `t()`, selectors via `@grafana/e2e-selectors`
- [ ] T033 [US1] [FE] Rule editor "Response actions" step (Grafana-managed rules only, input fields, Automatic/Manual, run on resolve) in `public/app/features/alerting/unified/response-actions/rule-editor/ResponseActionsStep.tsx` and `public/app/features/alerting/unified/rule-editor/`
- [ ] T034 [P] [US1] [FE] Jest/RTL tests for ActionForm, secure header keep, TestPanel and ResponseActionsStep in `public/app/features/alerting/unified/response-actions/*.test.tsx` (use the `frontend-testing-strategy` skill)

**Checkpoint**: US1 works end to end and is independently testable

---

## Phase 4: User Story 2 - Acknowledge and silence from chat without a login (Priority: P1)

**Goal**: Signed Acknowledge/Silence links in notifications, usable with no login via an explicit Confirm.

**Independent Test**: Quickstart scenario 2: GET changes nothing, Confirm creates a 4h silence with the instance's labels, any edited parameter is refused (SC-005).

### Tests for User Story 2

- [ ] T035 [P] [US2] Link sign/verify tests: any altered field, expiry, deleted rule and buttons-off all rejected with identical uniform error (SC-005, FR-024) in `pkg/services/ngalert/responseactions/links_test.go`
- [ ] T036 [P] [US2] Respond flow tests: ack, silence scopes `instance|rule|labels`, empty/match-all matcher refusal, duration cap vs `long`, actor `user|unverified` in `pkg/services/ngalert/responseactions/respond_test.go`
- [ ] T037 [P] [US2] Rate-limit and no-side-effect-on-GET tests for public endpoints in `pkg/services/ngalert/api/api_response_respond_test.go`

### Implementation for User Story 2

- [ ] T038 [US2] Implement HMAC-SHA256 link signing over canonical `v, org, rule, fp, op, p, exp` with HKDF key (`response-links`), constant-time verify, `link_validity` expiry in `pkg/services/ngalert/responseactions/links.go`
- [ ] T039 [US2] Implement the respond service: verify, checks (rule exists, org buttons setting, toggle, matcher safety), ack and silence creation under the actions identity with responder attribution in `pkg/services/ngalert/responseactions/respond.go`
- [ ] T040 [US2] Store acknowledgements (`alert_response_ack.actor_type`, `alert_response_ack.actor_user_id`, `alert_response_ack.actor_name`) in `pkg/services/ngalert/responseactions/store_sql.go`
- [ ] T041 [US2] Add public endpoints `POST /api/alerting/respond/preview` and `/confirm` with per-IP and per-sig rate limits and anonymous access in `pkg/services/ngalert/api/api_response_respond.go` and `pkg/api/api.go`
- [ ] T042 [US2] Generate per-alert links at send time (ack, silence 1h/4h/24h, one run link per Manual action), written as the `__response_links__` annotation, only for rules with attachments, in `pkg/services/ngalert/sender/` and `pkg/services/ngalert/schedule/`
- [ ] T043 [US2] Add `ResponseLinks` to `ExtendedData` and `responseLinks` to the webhook payload in `pkg/services/ngalert/notifier/` (contracts/notification-payloads.md)
- [ ] T044 [US2] Bump/vendor the `github.com/grafana/alerting` version rendering Slack, Teams (open-URL only) and email buttons from `ResponseLinks`; gate Grafana-side button output until that version is present (plan Risks) in `go.mod`
- [ ] T045 [P] [US2] [FE] Chromeless anonymous `/alerting/respond` page (preview → Confirm → outcome, optional responder name) in `public/app/features/alerting/unified/response-actions/pages/Respond.tsx` and `public/app/routes/routes.tsx`
- [ ] T046 [P] [US2] [FE] Tests for the Respond page (no call to confirm until pressed; uniform invalid-link message) in `public/app/features/alerting/unified/response-actions/pages/Respond.test.tsx`

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Manual run and run history for debugging (Priority: P2)

**Goal**: Editors run actions manually; everyone who can read the rule sees masked run detail and curl export.

**Independent Test**: Quickstart scenario 3: Editor runs, Viewer reads run and curl (placeholders) but gets 403 on `POST /runs`.

### Tests for User Story 3

- [ ] T047 [P] [US3] API tests for manual run permissions (Editor-level on folder), 409 for missing instance, run list scoping by readable rules, deleted-rule runs Admin-only, test runs author-only in `pkg/services/ngalert/api/api_response_runs_test.go`
- [ ] T048 [P] [US3] Curl export test with `<SECRET:...>` placeholders in `pkg/services/ngalert/responseactions/curl_test.go`

### Implementation for User Story 3

- [ ] T049 [US3] Implement `POST /runs` manual run (trigger `manual` or `link`, random identity key for `alert_response_run.identity_key`) in `pkg/services/ngalert/api/api_response_actions.go`
- [ ] T050 [P] [US3] Implement `GET /runs`, `/runs/{uid}`, cursor paging and filters, folder-follows-rule visibility in `pkg/services/ngalert/api/api_response_actions.go`
- [ ] T051 [P] [US3] Implement `GET /runs/{uid}/curl` in `pkg/services/ngalert/responseactions/curl.go`
- [ ] T052 [US3] Implement `GET /instances/timeline` merging runs and acks in `pkg/services/ngalert/api/api_response_actions.go`
- [ ] T053 [P] [US3] [FE] Runs list page, RunPage (request, response, error, curl button) in `public/app/features/alerting/unified/response-actions/pages/` and `.../components/RunDetail.tsx`, `.../components/CurlButton.tsx`
- [ ] T054 [P] [US3] [FE] "Run action" menu in alert list/instance view and Runs tab and timeline entries in `public/app/features/alerting/unified/response-actions/components/RunActionMenu.tsx` and `public/app/features/alerting/unified/rule-viewer/`
- [ ] T055 [P] [US3] [FE] Tests for RunDetail masking display and RunActionMenu hidden for Viewers in `public/app/features/alerting/unified/response-actions/*.test.tsx`

**Checkpoint**: US1–US3 work independently

---

## Phase 6: User Story 4 - Approval before risky actions run (Priority: P2)

**Goal**: Quorum 1–3 approvals gate execution; exactly-once under races; 2 h expiry.

**Independent Test**: Quickstart scenario 4.

### Tests for User Story 4

- [ ] T056 [P] [US4] Integration tests for simultaneous final approvals, approve-vs-reject, approve-vs-expiry never contacting the target before quorum (SC-003) in `pkg/services/ngalert/responseactions/approvals_integration_test.go`
- [ ] T057 [P] [US4] Unit tests: requester cannot approve, permission re-checked, duplicate returns `alreadyApproved` in `pkg/services/ngalert/responseactions/approvals_test.go`

### Implementation for User Story 4

- [ ] T058 [US4] Implement approvals: insert per `alert_response_approval.decision`/`source`, quorum count in the same transaction, CAS `pending_approval → approved`, single-winner execute, reject, expiry via `alert_response_run.expires_at` in `pkg/services/ngalert/responseactions/approvals.go`
- [ ] T059 [US4] Create runs of `alert_response_action.requires_approval` actions as `pending_approval` for every trigger with `quorum` copied to the run in `pkg/services/ngalert/responseactions/dispatcher.go` and `.../executor.go`
- [ ] T060 [US4] Add `POST /runs/{uid}/approve`, `/reject` and `GET /runs/pending` in `pkg/services/ngalert/api/api_response_actions.go`
- [ ] T061 [US4] Send pending-approval notices through the rule's contact points with login-required Approve/Reject links in `pkg/services/ngalert/responseactions/approvals.go` and `pkg/services/ngalert/sender/`
- [ ] T062 [US4] Extend the sweeper to expire pending runs and fail stale `running` runs as "interrupted" in `pkg/services/ngalert/responseactions/sweeper.go`
- [ ] T063 [P] [US4] [FE] ApprovalBar and pending approvals list in `public/app/features/alerting/unified/response-actions/components/ApprovalBar.tsx` and `.../pages/Runs.tsx`
- [ ] T064 [P] [US4] [FE] Tests for ApprovalBar states (count, "Already approved by you", requester hidden) in `public/app/features/alerting/unified/response-actions/components/ApprovalBar.test.tsx`

**Checkpoint**: US1–US4 independent

---

## Phase 7: User Story 5 - Actions that operate Grafana itself (Priority: P3)

**Goal**: Create silence, Add annotation, Pause rule and Admin-only Grafana API request run under the narrow service identity.

**Independent Test**: Quickstart scenario 5.

### Tests for User Story 5

- [ ] T065 [P] [US5] Tests: each built-in operation succeeds under the identity; identity cannot exceed its role; Editor creating `api_request` gets 403, Admin succeeds in `pkg/services/ngalert/responseactions/grafanaops_test.go` and `pkg/services/ngalert/api/api_response_actions_test.go`

### Implementation for User Story 5

- [ ] T066 [US5] Implement the four operations calling internal services directly (`api_request` through the router under the identity) in `pkg/services/ngalert/responseactions/grafanaops.go`
- [ ] T067 [US5] Enforce Admin-only create/edit for `api_request` actions in `pkg/services/ngalert/api/api_response_actions.go`
- [ ] T068 [P] [US5] [FE] Grafana-type form (operation picker, params, Admin-only option hidden for non-Admins) in `public/app/features/alerting/unified/response-actions/components/ActionForm.tsx`

**Checkpoint**: US1–US5 independent

---

## Phase 8: User Story 6 - Team-specific response buttons in notification templates (Priority: P3)

**Goal**: `responseLink` template function with validated parameters and preview.

**Independent Test**: Render the spec's example template; malformed operation errors at save and render.

### Tests for User Story 6

- [ ] T069 [P] [US6] Template function tests: valid silence/labels link, unknown operation and malformed params error, preview uses sample rule reference in `pkg/services/ngalert/notifier/templates_response_link_test.go`

### Implementation for User Story 6

- [ ] T070 [US6] Implement `responseLink` template function (alert reference from the rendered alert, `long` only from template links) in `pkg/services/ngalert/notifier/templates.go` and `pkg/services/ngalert/responseactions/links.go`
- [ ] T071 [US6] Supply sample links in template preview data in `pkg/services/ngalert/notifier/templates_preview.go` (or the existing preview file)
- [ ] T072 [P] [US6] [FE] Show `responseLink` autocomplete/docs hint and sample links in the template editor preview in `public/app/features/alerting/unified/components/receivers/`

---

## Phase 9: User Story 7 - Admin and operator control (Priority: P3)

**Goal**: Org setting for response buttons, operator toggle/settings, visible caps, retention, metrics and stats.

**Independent Test**: Quickstart scenario 6.

### Tests for User Story 7

- [ ] T073 [P] [US7] Tests: buttons-off invalidates old links; toggle off yields 404 and no execution; cap exceeded recorded `failed: execution cap exceeded`; retention deletes old runs and acks in `pkg/services/ngalert/responseactions/admin_test.go`

### Implementation for User Story 7

- [ ] T074 [US7] Implement `GET/PUT /settings` for `response_buttons_enabled` (org Admin) stored in the org's alerting configuration in `pkg/services/ngalert/api/api_response_actions.go` and `pkg/services/ngalert/store/`
- [ ] T075 [US7] Extend the sweeper with retention (30 d default, runs and acks) in `pkg/services/ngalert/responseactions/sweeper.go`
- [ ] T076 [P] [US7] Register usage stats (actions per type, attachments per mode, share of runs from links) in `pkg/services/ngalert/responseactions/stats.go`
- [ ] T077 [P] [US7] One structured log line per run without headers or secrets in `pkg/services/ngalert/responseactions/executor.go`
- [ ] T078 [P] [US7] [FE] Admin settings toggle for response buttons in `public/app/features/alerting/unified/response-actions/pages/` and hide all entries when the toggle is off

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T079 [P] Docs: Response actions section with AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes in `docs/sources/alerting/` (follow `docs/AGENTS.md`)
- [ ] T080 [P] Document provisioning (file and API; Terraform `response_action` block tracked as follow-up) in `docs/sources/alerting/`
- [ ] T081 [P] Overhead check that evaluation/notification paths cost one nil/flag check when off (SC-009) with a benchmark in `pkg/services/ngalert/state/manager_response_actions_test.go`
- [ ] T082 [P] [FE] Playwright end-to-end path (create action → attach → respond link) in `e2e-playwright/alerting-suite/response-actions.spec.ts`
- [ ] T083 Run `make gen-feature-toggles`, `make gen-go`, `make swagger-gen`, `make lint-go`, `pnpm i18n-extract`, `pnpm typecheck`, `pnpm lint`
- [ ] T084 Execute every quickstart.md scenario and the backend/frontend automated checks, fixing gaps

---

## Dependencies & Execution Order

- **Setup (P1)** → **Foundational (P2)** → user stories → **Polish**.
- **US1 (P1)**: starts after Foundational; MVP. **US2 (P1)**: after Foundational; independent of US1 except T042 attaches links for rules with attachments (T025–T026).
- **US3**: after Foundational and US1 executor (T022); **US4**: after US1 dispatcher/executor and US3 run API (T049–T050); **US5**: after US1 executor and T012; **US6**: after US2 link code (T038); **US7**: after US2 (T039) and US4 sweeper (T062).
- Within a story: tests → models → services → endpoints → frontend. Frontend tasks require the story's backend API.
- Foundational order: T004 → T005 → T006/T007 → T014 → T015; T008–T013 parallel after T005.

## Parallel Examples

- **US1**: T016–T020 together; then T021, T023, T027 together; T031 and T032 together.
- **US2**: T035–T037 together; T045 and T046 together while backend T038–T043 proceeds.
- **US3**: T050, T051 together; T053–T055 together.

## Implementation Strategy

- **MVP**: Phases 1–3 (US1) delivers Automatic exactly-once runs with the library, Test, and masked records. Backend PR 1 = Phases 1–2 and T016–T030; frontend follows as PR 4.
- **Incremental**: add US2 (links, with the `grafana/alerting` bump as an external dependency), then US3/US4 (PR 2 in plan.md covers US4/US5), then US5–US7, then Polish and docs.
- Delivery follows plan.md phasing: Backend core, Approvals + Grafana actions, Links/template/notifier, Frontend, Docs.
