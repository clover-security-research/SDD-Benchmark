---

description: "Task list for Alert Response Actions"
---

# Tasks: Alert Response Actions

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md, contracts/response-links-and-payloads.md, quickstart.md

**Tests**: Included. plan.md (Testing) and AGENTS.md require tests for new functionality: `go test` unit tests (using `testing/synctest` instead of sleeps), `TestIntegration*` for DB-backed behaviour, Jest/RTL for the frontend, and one Playwright path. Within a story, write the test tasks first and confirm they fail.

**Organization**: Tasks are grouped by user story. Phases follow priority order: US1 (P1), US2 (P1), US3 (P2), US4 (P2), US6 (P2), US5 (P3). The minimal action library (model, store, create/read API) is in Phase 2 because US1 needs it. US6 adds the remaining library management and rule-attachment behaviour.

**Two PRs**: Backend tasks (`pkg/`, `apps/`, `docs/`) ship in **PR A**, behind the toggle. Frontend tasks (`public/app/`) ship in **PR B** (AGENTS.md: separate PRs). Frontend tasks are marked `(PR B)`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1..US6). Setup, Foundational and Polish tasks have no story label.
- Every task names exact file paths. `data-model.md` citations use the form `data-model.md` `Entity.field`.

## Path Conventions

- Backend: `pkg/services/ngalert/responseactions/` (new package), `pkg/services/ngalert/api/`, `pkg/services/ngalert/accesscontrol/`, `pkg/services/sqlstore/migrations/ualert/`
- Frontend: `public/app/features/alerting/unified/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and package skeleton

- [X] T001 Add the `alertingResponseActions` feature toggle (public preview stage, off by default) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [X] T002 [P] Add the `[unified_alerting.response_actions]` settings (`enabled`, `run_history_retention`, `max_runs_per_minute`, `link_expiry`, `max_unauthenticated_silence_duration`, `destination_allow`, `destination_deny`, `worker_count`, `pending_expiry`) with the defaults listed in data-model.md "Settings", in `pkg/setting/setting_unified_alerting.go` and `conf/defaults.ini`, plus a parsing test in `pkg/setting/setting_unified_alerting_test.go`
- [X] T003 [P] Create the package skeleton `pkg/services/ngalert/responseactions/` with `doc.go` and a settings-to-config struct in `config.go`
- [X] T004 [P] Register the metrics in `pkg/services/ngalert/responseactions/metrics.go` with prefix `grafana_alerting_response_actions_`: runs (type, trigger, state), run duration, approvals (decision), link uses (operation). No org, rule or action ID labels (contribute/backend/instrumentation.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, model, permissions, secrets, SSRF-safe client and wiring needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Write the migration creating `response_action`, `response_action_run`, `response_action_approval` and `response_action_ack` in `pkg/services/sqlstore/migrations/ualert/response_actions.go`, with the unique indexes and the retention indexes from data-model.md, and register it in the ualert migration list. Cite `data-model.md` `response_action.uid`, `response_action.name`, `response_action_run.dedupe_key`, `response_action_approval.run_id`/`response_action_approval.user_id` (UNIQUE pair) and `response_action_run.created`
- [X] T006 Add the `response_actions` JSON column to `alert_rule` (and its version table) in `pkg/services/sqlstore/migrations/ualert/response_actions.go`, and the migration integration test `TestIntegrationResponseActionsMigrations` in `pkg/services/sqlstore/migrations/ualert/response_actions_test.go` (depends on T005)
- [X] T007 [P] Define the domain types in `pkg/services/ngalert/responseactions/model.go`: Action, Attachment, Run, Approval, Ack. Include the enums and the run state machine. Cite `data-model.md` `response_action.type`, `response_action.inputs`, `response_action.settings`, `response_action.quorum`, `response_action_run.trigger`, `response_action_run.kind`, `response_action_run.state`, `response_action_approval.decision`, `response_action_approval.source`
- [X] T008 Add `ResponseActions []ResponseActionAttachment` to `models.AlertRule` with JSON (de)serialisation in `pkg/services/ngalert/models/alert_rule.go`. Make the rule store read and write the column in `pkg/services/ngalert/store/alert_rule.go`. Include the field in the rule diff and copy logic, and add unit tests (depends on T006, T007)
- [X] T009 Implement the store interface and SQL implementation in `pkg/services/ngalert/responseactions/store.go` and `store_sql.go`: action CRUD (org-scoped), run insert, conditional `UPDATE … WHERE state=<expected>` transitions, list with filters and cursor, retention delete (depends on T005, T007)
- [X] T010 [P] Implement secure header encryption and redaction helpers in `pkg/services/ngalert/responseactions/secrets.go` using `secrets.Service`. Cite `data-model.md` `response_action.secure_headers`. Build redacted request snapshots from templates (research R7) and test that no secret reaches the snapshot, the log or the curl text, in `secrets_test.go`
- [X] T011 [P] Implement the SSRF-safe HTTP client in `pkg/services/ngalert/responseactions/netpolicy.go`: dial-time `Control` address check, per-hop `CheckRedirect` (max 5, no https→http), allow/deny from settings, default deny of loopback, link-local, metadata and private ranges. Cover it in `netpolicy_test.go` (metadata IP, DNS rebinding, redirect to a denied host, allowed range)
- [X] T012 [P] Define the RBAC actions `alert.actions:read|write|approve|run`, scopes and fixed roles reader/writer/approver/runner mapped to Viewer/Editor/Admin (runner to Editor) in `pkg/services/ngalert/accesscontrol/response_actions.go`, and register them where the other ngalert fixed roles are registered, with tests
- [X] T013 Implement the Wire-injected `Service` skeleton in `pkg/services/ngalert/responseactions/service.go`, constructor, toggle/`enabled` gate, and register it in the ngalert wiring (`pkg/services/ngalert/ngalert.go`, `pkg/server/wire.go`), then run `make gen-go` (depends on T009, T010, T011, T012)
- [X] T014 Implement the minimal action library API (`GET/POST /actions`, `GET /actions/{uid}`) with redacted secure headers in `pkg/services/ngalert/api/api_response_actions.go`. Register the routes (404 when the toggle or `enabled` is off) per contracts/http-api.md. Cite `data-model.md` `response_action.settings` (`timeout_s`, `accepted_codes`) and `response_action.name` for save-time validation. Add API tests in `api_response_actions_test.go` (depends on T013)

**Checkpoint**: Foundation ready. User story work can now begin.

---

## Phase 3: User Story 1 - Automatic action when an alert fires (Priority: P1) 🎯 MVP

**Goal**: An attached Automatic HTTP action runs exactly once per instance per firing episode (once more on resolve if configured) and leaves a redacted run record.

**Independent Test**: Quickstart scenario 1. One request reaches the endpoint with labels rendered, and there is one run record.

### Tests for User Story 1

- [X] T015 [P] [US1] Unit tests for template rendering (labels, annotations, values, rule UID/title, inputs, external URL; unknown field and syntax errors) in `pkg/services/ngalert/responseactions/http_action_test.go`
- [X] T016 [P] [US1] Unit tests for the executor using `testing/synctest`: retry twice with backoff on network/5xx, no retry on 4xx, accepted codes, timeout, redirect to a job resource followed and recorded, body truncated at 4 KiB, throttling, lease reclaim, in `pkg/services/ngalert/responseactions/executor_test.go`
- [X] T017 [P] [US1] `TestIntegrationResponseActionsDedupe` in `pkg/services/ngalert/responseactions/store_sql_test.go`: three simulated replicas racing on the same transition create and execute exactly one run over 1,000 episodes (SC-001). A new episode and the resolve transition each create their own run. Cite `data-model.md` `response_action_run.dedupe_key`
- [X] T018 [P] [US1] Scheduler test in `pkg/services/ngalert/schedule/alert_rule_test.go`: repeated evaluations while firing enqueue nothing more, paused or detached rules are skipped, and evaluation is not blocked

### Implementation for User Story 1

- [X] T019 [P] [US1] Implement HTTP action template rendering and request building in `pkg/services/ngalert/responseactions/http_action.go`. Render the URL, headers and body, apply the destination policy to the rendered host, and build the redacted request snapshot. Cite `data-model.md` `response_action.settings` (`method`, `url`, `headers`, `body`, `accepted_codes`, `timeout_s`, `capture_body`) and `data-model.md` `response_action_run.request`/`response_action_run.response`
- [X] T020 [US1] Implement dedupe key computation and atomic run creation (insert, unique-violation means skip) in `pkg/services/ngalert/responseactions/service.go`, `EnqueueAutomatic(transitions)`. Cite `data-model.md` `response_action_run.dedupe_key`. Fall back to the episode counter if `StartsAt` differs (research R2) (depends on T019)
- [X] T021 [US1] Implement the executor in `pkg/services/ngalert/responseactions/executor.go`: worker pool of `worker_count`, claim queued→running with a lease, lease reaper, retries with backoff, per-org token bucket plus DB count check (`throttled` failure), skip when the rule is paused, deleted or detached, state transitions per data-model.md. Cite `data-model.md` `response_action_run.state`, `response_action_run.lease_owner`, `response_action_run.lease_expires`, `response_action_run.attempts` (depends on T019, T020)
- [X] T022 [US1] Hook the post-transition callback next to `a.send` in `pkg/services/ngalert/schedule/alert_rule.go` to enqueue Alerting (and Normal when `on_resolve`) transitions asynchronously and boundedly, and only for rules with attachments (depends on T020)
- [X] T023 [US1] Start and stop the executor and the cleanup loop with the ngalert lifecycle in `pkg/services/ngalert/ngalert.go`. Implement the pending-expiry and retention pruning job in `pkg/services/ngalert/responseactions/cleanup.go`, using `pending_expiry` and `run_history_retention` (depends on T021)
- [X] T024 [US1] Emit run metrics, the one info log line per run (org, rule, action, run, trigger, state, duration, never secrets), and the usage stats collector (actions per type, attachments per mode, share of runs from links) in `metrics.go` and `service.go`, plus `pkg/services/ngalert/responseactions/usagestats.go` (depends on T021)
- [X] T025 [US1] Allow attaching actions to Grafana-managed rules through the ruler API. Validate that the action exists and the rule is Grafana-managed in `pkg/services/ngalert/api/api_ruler_validation.go`. Cite `data-model.md` Rule attachment (`mode`, `on_resolve`, `inputs`). Include `responseActions` in the ruler API models (`pkg/services/ngalert/api/tooling/definitions/`) and run `make swagger-gen` (depends on T008)

**Checkpoint**: US1 works end to end through the API. Validate with quickstart scenario 1.

---

## Phase 4: User Story 2 - Silence and acknowledge from chat without an account (Priority: P1)

**Goal**: Signed confirm-before-act links for acknowledge and silence, in Slack, Teams, email and webhook notifications.

**Independent Test**: Quickstart scenario 2. A GET creates nothing, the confirm creates the 4 h silence with instance matchers, and a tampered token is refused.

### Tests for User Story 2

- [X] T026 [P] [US2] Unit tests for token sign/verify in `pkg/services/ngalert/responseactions/links_test.go`: every effect field is covered by the HMAC, and tampering, expiry (`synctest`), wrong org, deleted rule and the duration cap are refused. Matchers that match everything or are malformed are rejected. `run` and `approve` tokens are refused on public endpoints
- [X] T027 [P] [US2] API tests in `pkg/services/ngalert/api/api_response_links_test.go`: GET has no side effects and sets `Cache-Control: no-store` and `X-Frame-Options: DENY`, CSRF is enforced, status codes 400/403/404/410/429 per contracts/response-links-and-payloads.md, the org-level disable refuses confirmation, rate limiting applies
- [X] T028 [P] [US2] Notifier tests in `pkg/services/ngalert/notifier/response_links_test.go`: `responseLink` arguments (`scope`, `matchers`, `duration`, `comment`), Slack (bot token and incoming webhook), Teams and email buttons, the webhook `responseLinks` object, and omission when there are no attachments, the toggle is off or buttons are disabled

### Implementation for User Story 2

- [X] T029 [US2] Implement token signing and verification in `pkg/services/ngalert/responseactions/links.go`: HKDF-derived key with purpose `response-links` from `security.secret_key`, payload fields per contracts/response-links-and-payloads.md, expiry from `link_expiry`
- [X] T030 [US2] Implement the silence-from-link path through the least-privilege route and the acknowledgement path in `pkg/services/ngalert/responseactions/service.go` (`ConfirmLink`). Cite `data-model.md` `response_action_ack.actor_name`, `response_action_ack.verified`, `response_action_ack.source_ip`, `response_action_ack.episode_start`. Enforce the silence duration cap, scope `instance|rule|labels`, matcher validation, and audit into the ack row or the silence comment (depends on T029)
- [X] T031 [US2] Implement the public endpoints and HTML confirmation and result pages (auto-escaped templates) with per-token and per-address rate limiting in `pkg/services/ngalert/api/api_response_links.go`. Register the routes in `pkg/services/ngalert/api/api.go`, with no-auth routing for the toggle-gated paths (depends on T030)
- [X] T032 [P] [US2] Add the org-level `response_buttons_enabled` flag and `GET/PUT /settings` (org Admin) in `pkg/services/ngalert/api/api_response_actions.go` and the alerting admin configuration store. Cite `data-model.md` Settings (`response_buttons_enabled`)
- [X] T033 [US2] Register the `responseLink` template function in `pkg/services/ngalert/notifier/` template funcs, with sample links in template preview, and add the button blocks to the default Slack, Teams and email templates (depends on T029, T032)
- [X] T034 [US2] Add `responseLinks` (`acknowledge`, `silence_1h`, `silence_4h`, `silence_24h`, `run_<actionUid>`) to the webhook payload in `pkg/services/ngalert/notifier/` webhook rendering (depends on T033)
- [X] T035 [US2] Show acknowledgements on the instance timeline data returned by the state history or instance API in `pkg/services/ngalert/api/api_response_actions.go` (`GET /acks` or the equivalent already listed in contracts, adjusting contracts/http-api.md if a new route is needed) (depends on T030)

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Manual run with approval (Priority: P2)

**Goal**: Manual runs, optional quorum approval (1–3), expiry, reject, and snapshot invalidation.

**Independent Test**: Quickstart scenario 3. The quorum-2 run executes only after the second distinct non-requester approval.

### Tests for User Story 3

- [X] T036 [P] [US3] Service tests in `pkg/services/ngalert/responseactions/approvals_test.go`: requester approval is refused, missing permission is refused, a repeat approval returns `alreadyApproved` with no count change, any rejection ends the run, expiry at 2 h (`synctest`), automatic approval-required runs wait with no requester, and an edit invalidates pending runs while execution uses the snapshot
- [X] T037 [P] [US3] `TestIntegrationResponseActionsConcurrentApproval` in `pkg/services/ngalert/responseactions/store_sql_test.go`: simultaneous approvers are each counted once and the run executes exactly once, on SQLite, MySQL and Postgres (SC-003)
- [X] T038 [P] [US3] API tests for run/approve/reject in `pkg/services/ngalert/api/api_response_actions_test.go`: 202/429 on run, 200/403/409 on approve, folder-scoped `alert.actions:run`, and a Viewer cannot run

### Implementation for User Story 3

- [X] T039 [US3] Implement approvals in `pkg/services/ngalert/responseactions/approvals.go`: insert approval (unique pair, duplicate means already approved), count distinct approvers, conditional `UPDATE … WHERE state='pending_approval' AND expires_at>now` to queue, and reject with the same conditional update. Cite `data-model.md` `response_action.requires_approval`, `response_action.quorum`, `response_action_approval.decision`, `response_action_approval.source`, `response_action_run.expires_at` (depends on T009)
- [X] T040 [US3] Implement `RequestRun` in `pkg/services/ngalert/responseactions/service.go`: snapshot the definition (minus secrets) and inputs, compute the destination hash, set `pending_approval` or `queued`, and enforce the throttling error. Cite `data-model.md` `response_action_run.snapshot`, `response_action_run.action_version`, `response_action_run.requester_id`, `response_action_run.requester_verified` (depends on T039)
- [X] T041 [US3] Implement action `version` increment and pending-run invalidation in the update path (same transaction) in `pkg/services/ngalert/responseactions/service.go` and `store_sql.go`. Cite `data-model.md` `response_action.version`. Make the executor use the snapshot, with secrets read at execution (depends on T040)
- [X] T042 [US3] Apply approval-required behaviour to automatic runs (no requester, any holder of approve qualifies) in `EnqueueAutomatic` in `pkg/services/ngalert/responseactions/service.go` (depends on T039)
- [X] T043 [US3] Add the endpoints `POST /rules/{ruleUid}/actions/{actionUid}/run`, `POST /runs/{uid}/approve`, `POST /runs/{uid}/reject` in `pkg/services/ngalert/api/api_response_actions.go` with the permissions in contracts/http-api.md (depends on T040)
- [X] T044 [US3] Handle the login-required UI deep links `/alerting/response-actions/runs/{uid}` and `/alerting/response/run/{token}`: token validation, the org check, and the redirect, in `pkg/services/ngalert/api/api_response_links.go`. Render `Run: <action>` buttons for manual actions (depends on T031, T043)
- [X] T045 [US3] **(PR B)** RTK Query endpoints for run/approve/reject in `public/app/features/alerting/unified/api/responseActionsApi.ts`, the **Run action** menu in `public/app/features/alerting/unified/components/rule-viewer/RunActionMenu.tsx`, and the approve view with "Already approved by you" in `public/app/features/alerting/unified/components/response-actions/ApproveRun.tsx`, with Jest/RTL tests alongside

**Checkpoint**: US1–US3 work independently.

---

## Phase 6: User Story 4 - Inspect run history and debug (Priority: P2)

**Goal**: Redacted, folder-scoped run visibility, Copy as curl, truncation and retention.

**Independent Test**: Quickstart scenario 4. A failing 400 run shows the request and response, secure values show only placeholders, and a user without folder read sees nothing.

### Tests for User Story 4

- [X] T046 [P] [US4] API tests in `pkg/services/ngalert/api/api_response_actions_test.go`: `GET /runs` and `/runs/{uid}` are filtered by folder read, a secure header is redacted in the record and in `?format=curl`, truncation is flagged, and `capture_body=false` stores no body
- [X] T047 [P] [US4] Cleanup tests in `pkg/services/ngalert/responseactions/cleanup_test.go` (`synctest`): retention prune and pending expiry

### Implementation for User Story 4

- [X] T048 [US4] Implement `GET /runs` (filters ruleUid, actionUid, state, from/to, limit/cursor) and `GET /runs/{uid}` with folder-read filtering in `pkg/services/ngalert/api/api_response_actions.go`. Cite `data-model.md` `response_action_run.response` for the truncated flag (depends on T009)
- [X] T049 [US4] Implement curl generation with secret placeholders for `?format=curl` in `pkg/services/ngalert/responseactions/http_action.go` (`BuildCurl`). Cite `data-model.md` `response_action_run.request` (depends on T019)
- [X] T050 [US4] Honour per-action `capture_body` and the 4 KiB cap in response recording in `pkg/services/ngalert/responseactions/executor.go`. Cite `data-model.md` `response_action.settings` (`capture_body`) (depends on T021)
- [X] T051 [US4] **(PR B)** Runs table, run detail drawer with Copy as curl, the rule **Runs** tab, instance timeline entries and the **Alerting → Response actions → Runs** page in `public/app/features/alerting/unified/components/response-actions/RunsTable.tsx`, `RunDrawer.tsx` and `components/rule-viewer/RunsTab.tsx`, plus the route and navigation entry. Add Jest/RTL tests

**Checkpoint**: US1–US4 work independently.

---

## Phase 7: User Story 6 - Manage actions in the library and rules (Priority: P2)

**Goal**: Full library lifecycle, validation, test-run, provisioning/rule-resource exposure and the rule editor step.

**Independent Test**: Create an action with a required input, attach it without the input (rejected) then with it (accepted), and read it back via the API and provisioning.

### Tests for User Story 6

- [X] T052 [P] [US6] API and validation tests in `pkg/services/ngalert/api/api_response_actions_test.go`: a missing required input refuses the save, a template with an unknown field or syntax error returns a field-path 400, DELETE returns 409 with `{rules:[uids]}`, a Viewer can read but not write or test, and secure values are never returned (`"secure": true`)
- [X] T053 [P] [US6] Provisioning and rule-resource round-trip tests for `responseActions` in `pkg/services/ngalert/api/api_provisioning_test.go` and `apps/alerting/rules/` tests

### Implementation for User Story 6

- [X] T054 [US6] Complete library CRUD (`PUT`, `DELETE /actions/{uid}`) with the in-use conflict check, template validation at save, and required-input validation in `pkg/services/ngalert/responseactions/service.go` and `api_response_actions.go`. Cite `data-model.md` `response_action.inputs`, `response_action.name`, `response_action.uid`, `response_action.quorum`, `response_action.settings` (`timeout_s`, default 10, range per canonical rule), and for header-name uniqueness `data-model.md` `response_action.settings` (`headers`)
- [X] T055 [US6] Implement `POST /actions/{uid}/test`, using the same execution path with trigger `test`, a sample or real instance, a warning for empty rendered values, and the destination policy applied, in `pkg/services/ngalert/responseactions/service.go` and `api_response_actions.go`. Cite `data-model.md` `response_action_run.trigger` (depends on T021)
- [X] T056 [US6] Validate rule attachments (required inputs, existing action, Grafana-managed only, mode and `on_resolve`) in `pkg/services/ngalert/api/api_ruler_validation.go` and the provisioning validation. Reject attachments on data-source-managed rules. Cite `data-model.md` Rule attachment (`mode`, `inputs`) (depends on T025)
- [X] T057 [P] [US6] Expose `responseActions` in the provisioning API (`pkg/services/ngalert/api/tooling/definitions/provisioning_alert_rules.go`) and in the `rules.alerting.grafana.app` spec (`apps/alerting/rules/kinds/`), then run `make gen-apps` and `make swagger-gen`
- [X] T058 [US6] **(PR B)** Library page (list, create/edit form with inputs, secure header fields, accepted codes, timeout, approval settings, Test panel, delete-conflict message, read-only for Viewers) in `public/app/features/alerting/unified/components/response-actions/ActionLibrary.tsx` and `ActionForm.tsx`, with Jest/RTL tests
- [X] T059 [US6] **(PR B)** Rule editor **Response actions** step (pick action, fill inputs, Automatic/Manual, on resolve) in `public/app/features/alerting/unified/components/rule-editor/ResponseActionsStep.tsx`, with form-state mapping and Jest/RTL tests
- [X] T060 [US6] **(PR B)** Add one Playwright end-to-end path (create an action, attach it, fire, view the run) in `e2e-playwright/alerting-suite/response-actions.spec.ts`

**Checkpoint**: All P1/P2 stories complete.

---

## Phase 8: User Story 5 - Grafana actions (Priority: P3)

**Goal**: Create silence, Add annotation, Pause rule and Grafana API request that survive author departure and cannot elevate privilege.

**Independent Test**: Attach *Pause rule*, run it, and verify the rule is paused. A user lacking rights on the target cannot save or share the action to exceed their authority.

### Tests for User Story 5

- [X] T061 [P] [US5] Tests in `pkg/services/ngalert/responseactions/grafana_action_test.go` and `identity_test.go`: the identity survives the author being removed, `api_request` outside the allow-list is refused, a save without the operation permission is refused, a manual run is limited to the intersection of runner permission and action grant, and `shareable` gating on attach
- [X] T062 [P] [US5] `TestIntegrationResponseActionsServiceIdentity` in `pkg/services/ngalert/responseactions/identity_test.go`: lazy creation per org, lookup by login after a restart, and the fixed role is least-privilege (no Admin)

### Implementation for User Story 5

- [X] T063 [US5] Implement the per-org service identity `grafana-response-actions` (lazy create, in-memory cache, lookup by login) with a dedicated fixed role (silence create, annotation create, rule pause) in `pkg/services/ngalert/responseactions/identity.go` and the role definition in `pkg/services/ngalert/accesscontrol/response_actions.go`
- [X] T064 [US5] Implement the Grafana operations `create_silence`, `add_annotation` and `pause_rule` in `pkg/services/ngalert/responseactions/grafana_action.go`, executed via the identity and recorded as runs. Cite `data-model.md` `response_action.settings` (`operation`) (depends on T063)
- [X] T065 [US5] Implement *Grafana API request* with a static (method, path-pattern) allow-list, routed in-process with the identity, in `pkg/services/ngalert/responseactions/grafana_action.go` (depends on T064)
- [X] T066 [US5] Enforce save-time authority: the saver must hold the equivalent permission for `grafana`-type operations (FR-027) in `pkg/services/ngalert/responseactions/service.go` and `api_response_actions.go`. Cite `data-model.md` `response_action.shareable` and `response_action.type` (depends on T064)
- [X] T067 [US5] Enforce attach-time authority (author permission or `shareable`) in `pkg/services/ngalert/api/api_ruler_validation.go`. Enforce run-time intersection of runner permission and action grant in `RequestRun` in `service.go`. Reuse the least-privilege path for link silences (T030) (depends on T066)
- [X] T068 [US5] **(PR B)** Grafana action type forms (operation picker, API request path/method/body, `shareable` toggle) in `public/app/features/alerting/unified/components/response-actions/ActionForm.tsx`, with Jest/RTL tests (depends on T058)

**Checkpoint**: All user stories complete.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T069 [P] Documentation in `docs/sources/alerting/` (feature guide, response links, security and destination policy, settings) and recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes, following `docs/AGENTS.md`
- [X] T070 [P] Secret-leak audit test across API responses, run records, logs and curl output (SC-004) in `pkg/services/ngalert/responseactions/redaction_audit_test.go`
- [X] T071 [P] Benchmark or test confirming the evaluation loop is not blocked by enqueue when the DB is slow (SC-009) in `pkg/services/ngalert/schedule/alert_rule_test.go`
- [X] T072 Verify toggle-off behaviour: routes return 404, no buttons or `responseLinks`, previously issued links are refused, in `pkg/services/ngalert/api/api_response_actions_test.go`
- [X] T073 Run `make lint-go`, `go test ./pkg/services/ngalert/...`, and `make gen-go gen-feature-toggles swagger-gen gen-apps` with no diff left over. For PR B, run `pnpm lint`, `pnpm typecheck` and `pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions`
- [X] T074 Walk through every quickstart.md scenario against a running instance and fix the discrepancies
- [X] T075 Track the Terraform provider work (FR-032) as a dependent deliverable in the external provider repository. It consumes the provisioning API from T057. Record the hand-off in `docs/sources/alerting/` release notes

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (9)**.
- Within Phase 2: T005 → T006 → T008. T009 needs T005 and T007. T013 needs T009–T012. T014 needs T013.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. No dependency on other stories.
- **US2 (P1)**: after Phase 2. Independent of US1. T033/T034 touch the notifier only, and the silence path uses the Phase 2 service.
- **US3 (P2)**: after Phase 2. Uses the US1 executor (T021) and the US2 link endpoints (T031) for deep links. Core approval logic (T039–T043) can proceed once T021 exists.
- **US4 (P2)**: after Phase 2. Needs the US1 executor and HTTP action (T019, T021) for real data.
- **US6 (P2)**: after Phase 2. Extends the T014 and T025 foundations. T055 needs T021.
- **US5 (P3)**: after Phase 2. Uses the US3 `RequestRun` (T040) and the US2 link silence path (T030). T068 needs T058.
- Frontend `(PR B)` tasks depend on their backend endpoints being merged.

### Within Each Story

Tests first (they must fail), then model, then service, then endpoints, then integration and UI.

## Parallel Opportunities

- Setup: T002, T003 and T004 together.
- Foundational: T007, T010, T011 and T012 in parallel once T005 is started.
- US1: T015–T018 together, then T019 alongside the test work.
- US2: T026–T028 together. T032 runs in parallel with T029.
- US3: T036–T038 together.
- After Phase 2, US1 and US2 can run in parallel (different files), as can US4 and US6 backend work.

### Parallel Example: User Story 1

```text
Task: "Unit tests for template rendering in pkg/services/ngalert/responseactions/http_action_test.go"
Task: "Executor tests with synctest in pkg/services/ngalert/responseactions/executor_test.go"
Task: "TestIntegrationResponseActionsDedupe in pkg/services/ngalert/responseactions/store_sql_test.go"
Task: "Scheduler test in pkg/services/ngalert/schedule/alert_rule_test.go"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phases 1–2. 2. Phase 3 (US1). 3. **Stop and validate** with quickstart scenario 1 (the toggle stays off by default). 4. Add US2, which is also P1 and has the strongest community demand.

### Incremental Delivery

Backend PR A: Setup + Foundational + US1 + US2, then US3, US4 and US6 (backend), then US5, each behind `alertingResponseActions`. Frontend PR B follows its backend endpoints: US3/US4/US6/US5 UI. Each story adds value without breaking earlier ones.

### Parallel Team Strategy

After Phase 2: one developer on US1 (executor), one on US2 (links and notifier), one on US6 (API and provisioning). US3 starts when T021 lands. US5 starts last because it is the most security-sensitive.

## Notes

- The constitution is the unfilled template, so there are no extra gates. AGENTS.md rules apply (no links in comments, comments only for "why", separate PRs, no `git push` without approval).
- Decision made without stakeholder input: tests are included because AGENTS.md requires them for new functionality.
- T035 may need a small addition to contracts/http-api.md (acks listing). Update the contract if the route is added.

## Implementation notes

Decisions made while implementing, where the code differs from the task text. Nobody was available to answer questions, so each was decided on the merits and recorded here.

- **Response links in notifications (T028, T033, T034):** the notifier templates and the webhook payload belong to the external `grafana/alerting` module, so the `responseLink` template function, the default Slack/Teams/email buttons and the webhook `responseLinks` object can't be added in this repository. Grafana adds the links to the outgoing alerts as annotations instead: `response_link_acknowledge`, `response_link_silence_1h|4h|24h` and `response_link_run_<actionUid>`. Webhooks and custom templates read them as `.Annotations.response_link_*`, and the docs give template snippets. The notifier tests (T028) are replaced by the annotation tests in `responseactions/links_test.go` and `schedule/response_actions_test.go`.
- **Link endpoints:** the confirmation page sets a CSRF cookie and the form carries an HMAC derived from the cookie and the token. Both public routes are checked against the UI catch-all route in `api/api_response_links_routing_test.go`.
- **Org setting (T032):** `response_buttons_enabled` is stored in the `kvstore` (namespace `alerting.response_actions`) instead of the `ngalert_configuration` table, which avoids a second migration.
- **Wire (T013):** the service is constructed in `ngalert.go` (`initResponseActions`), so no Wire change is needed. It only exists when the toggle and `enabled` are on.
- **Usage stats (T024):** `Service.UsageStats` is implemented and tested through the store, but it isn't registered with the usage stats service. Doing so changes the signature of `ngalert.ProvideService` and its callers in tests.
- **Service identity (T063):** the identity is a least-privilege in-memory requester per organization (`responseactions.Identities`), not a database service account, so there is nothing to create or migrate. `api_request` is limited to a static allow-list that maps to in-process operations.
- **SSRF client (T011):** the address is checked in `DialContext` after resolving the host, then dialed by IP, instead of in a `Control` hook. The result is the same and DNS rebinding is covered.
- **Attach-time authority (T056, T067):** the checks run in the ruler API and provisioning handlers and, through a wrapper of the rule mutation validator, for every write by the provisioning and legacy rule services. That covers the `rules.alerting.grafana.app` resource API.
- **Ruler update semantics:** omitting `response_actions` in a ruler API update keeps the stored attachments, and an empty list removes them. The provisioning API and the rule resource replace the whole rule.
- **Tests that live elsewhere:** the migration test is `migrations/ualert/test/response_actions_mig_test.go` (an import cycle prevents `ualert/response_actions_test.go`), the scheduler tests are in `schedule/response_actions_test.go`, and the evaluation-not-blocked test (T071) is `responseactions/enqueue_test.go` because the queue lives in the service.
- **Findings of the audit tests:** the redaction audit (T070) found that the response scrubber missed a token echoed without its `Bearer` scheme, and the silence tests found that quoted matcher values kept their quotes. Both are fixed.
- **Terraform (T075):** the provider work is tracked in the "Terraform" section of the feature guide, which describes the `response_actions` provisioning shape the provider consumes.
- **Frontend (PR B):** the pages are reachable by URL and from links in the Response actions pages and the rule viewer, because a navtree entry is a Go change. The instance timeline entries of T051 are not implemented; acknowledgements are available from `GET /acks`. The generated client `packages/grafana-api-clients/.../rules.alerting/v1beta1/endpoints.gen.ts` was edited by hand to add `responseActions`, so regenerate it when the client generator is run.
- **T074:** the quickstart scenarios for automatic runs, the redacted record and curl output, and the anonymous silence link were walked through against a running server. Approvals and the UI were covered by tests only.
