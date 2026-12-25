# Tasks: Alert Response Actions

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Testing section and `AGENTS.md` (Principles: "Write tests for new functionality"; `testing/synctest` for time-based Go tests) require them, even though the spec does not list tests as a separate request. Each story has its tests before its implementation tasks.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently.

**PR split**: Backend tasks (`pkg/`, `e2e-playwright/` for the confirmation page) and frontend tasks (`public/app/`) belong to separate PRs, per `AGENTS.md` and plan.md. Backend API lands before frontend tasks that call it.

**Data-model citations**: Tasks that implement a constrained field cite `data-model.md` and the `table.column` in parentheses.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US7, from spec.md. Setup, Foundational and Polish tasks have no story label
- Exact file paths are given in each description

## Path Conventions

- Domain: `pkg/services/ngalert/responseactions/` (new package, plan.md Source Code)
- HTTP: `pkg/services/ngalert/api/responseactions_*.go` (new files)
- Frontend: `public/app/features/alerting/unified/response-actions/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, operator settings, and empty skeletons so later tasks have a fixed place to land

- [X] T001 Add the `alertingResponseActions` row to `pkg/services/featuremgmt/toggles_gen.csv` (stage `preview`, owner `@grafana/alerting-squad`, `requiresDevMode=false`, `RequiresRestart=false`, `FrontendOnly=false`), then run `make gen-feature-toggles` (research.md Decision 12, FR-046)
- [X] T002 [P] Add the `[unified_alerting.response_actions]` section to `conf/defaults.ini` with keys `enabled`, `run_retention=720h`, `rate_limit_per_minute=60`, `approval_expiry=2h`, `dispatch_interval=5s`, `lease_duration=2m`, `buttons_enabled=true` (data-model.md Settings; FR-037, FR-047)
- [X] T003 Read the new section into a settings struct in `pkg/setting/setting.go` with the same keys and defaults as T002 (data-model.md Settings; FR-047)
- [X] T004 [P] Create the package skeleton `pkg/services/ngalert/responseactions/` with files `models.go`, `store.go`, `links.go`, `mask.go`, `settings.go`, `service.go`, `engine.go`, `executor_http.go`, `executor_grafana.go`, `approvals.go`, `ratelimit.go`, `retention.go`, `curl.go` (plan.md Source Code; metrics stay in `pkg/services/ngalert/metrics/` per research.md Decision 15)
- [X] T005 [P] Create the frontend feature folders `public/app/features/alerting/unified/response-actions/{library,attachments,runs,approvals}/` with an `index.ts` in each (plan.md Source Code)
- [X] T006 Confirm the open items in research.md "Summary of open items": locate the webhook HTTP client (the `contact_points.go` settings file for the webhook integration), the fixed-role registration point in `pkg/services/accesscontrol/fixedrolesloader.go`, the default notification template files under `pkg/services/ngalert/notifier/`, and the Playwright fixture for an unauthenticated visitor in `e2e-playwright/alerting-suite/`. Record each location in research.md under the open items table (research.md Summary of open items)

**Checkpoint**: Toggle, settings and skeletons exist. `make gen-feature-toggles` output is committed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared schema, store, signing, permissions, gating, metrics and the service/API wiring that every story uses. No user story starts before this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Create the ualert migration in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` with tables `alert_response_action`, `alert_response_action_secret`, `alert_response_attachment`, `alert_response_run`, `alert_response_approval` and `alert_response_ack`, with the columns and indexes in data-model.md (`alert_response_action.uid` VARCHAR(40), `alert_response_action.name` VARCHAR(190), `alert_response_run.instance_key` VARCHAR(64); unique keys in each table section)
- [X] T008 Register the new migration IDs in `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` (depends on T007)
- [X] T009 [P] Define the domain types and state machine guards in `pkg/services/ngalert/responseactions/models.go`: action types `http` and `grafana_operation`; `approval_quorum` in {1, 2, 3} when `requires_approval` is true (data-model.md `alert_response_action.approval_quorum`); attachment `mode` in {`automatic`, `manual`} (data-model.md `alert_response_attachment.mode`); run `trigger` in {`automatic`, `manual`, `link`, `test`} and `phase` in {`fire`, `resolve`} (data-model.md `alert_response_run.trigger`, `alert_response_run.phase`); run `state` transitions from data-model.md "State machine" (data-model.md `alert_response_run.state`); approval `decision` and `channel` (data-model.md `alert_response_approval.decision`, `alert_response_approval.channel`); ack `channel` (data-model.md `alert_response_ack.channel`)
- [X] T010 [P] Write unit tests for the state machine guards in `pkg/services/ngalert/responseactions/models_test.go`, covering every row of the transition table in data-model.md (depends on T009)
- [X] T011 Implement the action library store in `pkg/services/ngalert/responseactions/store.go`: create, get, list, update with optimistic `version` check, soft delete setting `deleted_at` on the action and its attachments; enforce unique (`org_id`, `uid`) and (`org_id`, `name`) (data-model.md `alert_response_action.version`, `alert_response_action.name`, Indexes; depends on T007, T009)
- [X] T012 Store secure header values encrypted with `Encrypt` from `pkg/services/ngalert/notifier/crypto.go` in `alert_response_action_secret` inside `pkg/services/ngalert/responseactions/store.go`; expose only "set" markers, never plaintext (data-model.md `alert_response_action_secret.encrypted_value`, unique (`action_id`, `header_name`); research.md Decision 8; FR-004; depends on T011)
- [X] T013 [P] Implement masking in `pkg/services/ngalert/responseactions/mask.go`: replace every secure header value with the marker `<secure>` for run records, response headers and curl output (FR-004, FR-038, SC-007)
- [X] T014 [P] Write `pkg/services/ngalert/responseactions/mask_test.go` asserting that a secure header value never appears in masked output, including in a body-less request snapshot (depends on T013)
- [X] T015 Implement response link signing and verification in `pkg/services/ngalert/responseactions/links.go`: canonical JSON `p` with stable key order and `v=1`; `s` as base64url HMAC-SHA256 over the exact bytes of `p`; key derived from `security.secret_key` with purpose label `alerting.response-links.v1`; verify with `hmac.Equal`; reject unknown fields before reading any field (contracts/response-links.md Link format and Parameters; research.md Decision 6; FR-018)
- [X] T016 [P] Write `pkg/services/ngalert/responseactions/links_test.go` covering: a valid round trip; a changed `p` or `s` refused; an unknown field refused; a missing required field refused (depends on T015)
- [X] T017 Implement the feature and org gates in `pkg/services/ngalert/responseactions/settings.go`: toggle `alertingResponseActions` on, operator `enabled`, and organisation `buttons_enabled` (research.md Decision 12; FR-025, FR-046; depends on T001, T003)
- [X] T018 Add the fixed roles action reader, action writer and action approver, and their permissions (approval permission grantable to users and teams), in `pkg/services/accesscontrol/fixedrolesloader.go` and the accesscontrol permission definitions beside it (FR-015, FR-039, FR-040, FR-043; the registration point is recorded by T006)
- [X] T019 Register the new metrics in `pkg/services/ngalert/metrics/` with labels limited to `type`, `trigger`, `state`, `decision` and `operation`, for run counts, run duration, approval decisions and response-link uses (FR-049; contracts/response-links.md Metrics; research.md Decision 15; check names against `contribute/backend/instrumentation.md`)
- [X] T020 Create the service constructor in `pkg/services/ngalert/responseactions/service.go` that takes the store, crypto service, settings, metrics and secret key, and register it in `pkg/server/wire.go`; run `make gen-go` (plan.md Constitution Check: Wire DI)
- [X] T021 Register the `/api/alerting/response-actions` route group in `pkg/services/ngalert/api/api.go`, returning 404 for every route while the toggle is off (contracts/response-actions-api.md Error model; quickstart.md section 1)
- [X] T022 [P] Write a `TestIntegration*` store test in `pkg/services/ngalert/responseactions/store_integration_test.go` for the action library (create, optimistic version conflict, unique name, soft delete) that runs on the SQLite, MySQL and PostgreSQL matrix (AGENTS.md Backend test classification; depends on T011, T012)

**Checkpoint**: Foundation ready. Schema, store, signing, masking, gates, roles, metrics and API skeleton exist. User story work can now proceed.

---

## Phase 3: User Story 1 - Acknowledge or silence an alert from chat (Priority: P1) 🎯 MVP

**Goal**: A responder with no Grafana login can press Acknowledge, Silence 1h, Silence 4h or Silence 24h in Slack, Teams or email. The link opens a confirmation page, and only Confirm changes state.

**Independent Test**: Configure a rule with Response Actions and a Slack, Teams or email contact point. Trigger the alert, press **Silence 4h** as a user with no Grafana session, confirm on the page, and verify the silence exists and the chat thread or alert timeline shows who did it. A GET on the link changes nothing.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T023 [P] [US1] Write `pkg/services/ngalert/api/responseactions_links_test.go` covering: GET renders the page and changes no state (FR-019, Story 1 scenario 5); POST with a tampered signature returns 400 and no state change (FR-018); disabled organisation returns 403 (FR-025); missing rule returns 404 (contracts/response-links.md Errors)
- [X] T024 [P] [US1] Write `pkg/services/ngalert/api/responseactions_links_test.go` cases for double press: a second Acknowledge POST for the same actor and episode returns success with no error (FR-014, SC-005; data-model.md `alert_response_ack` unique key)
- [X] T025 [P] [US1] Write a silence test in `pkg/services/ngalert/responseactions/links_silence_test.go` covering scopes `instance` (default), `rule` and `labels`, and the default duration of 1 hour (FR-021; Story 7 scenario 2; use `testing/synctest` for any duration check)
- [X] T026 [P] [US1] Write a notifier test in `pkg/services/ngalert/notifier/response_links_test.go` asserting that `ResponseLinks` for an instance carries `Acknowledge`, `Silence1h`, `Silence4h` and `Silence24h`, and that values are absolute URLs (notifications-and-webhook.md Buttons; FR-016)
- [X] T027 [P] [US1] Write the Playwright test `e2e-playwright/alerting-suite/response-actions-links.spec.ts` for an unauthenticated visitor: the confirmation page shows the operation, alert, duration and scope; nothing changes until Confirm; Confirm shows success (Story 1 scenarios 2 to 3; research.md open items for the unauthenticated fixture)

### Implementation for User Story 1

- [X] T028 [US1] Implement acknowledgement persistence in `pkg/services/ngalert/responseactions/store.go` and `pkg/services/ngalert/responseactions/service.go`: insert into `alert_response_ack` idempotently on (`org_id`, `rule_uid`, `instance_key`, `episode_started_at`, `actor_key`), with `actor_name` set to the Grafana display name or chat display name (data-model.md `alert_response_ack.actor_key`, `alert_response_ack.actor_name`; FR-022)
- [X] T029 [US1] Write the acknowledgement as a state-history annotation through `pkg/services/ngalert/state/historian/annotation_store.go` so it shows on the alert instance timeline (research.md Decision 11; FR-022; depends on T028)
- [X] T030 [US1] Create silences through the existing `SilenceService` in `pkg/services/ngalert/notifier/silence_svc.go` from `pkg/services/ngalert/responseactions/links.go` handling: scope `instance` matches the instance labels, `rule` matches the rule, `labels` matches the supplied matchers; duration from the link, default `1h` (FR-021; contracts/response-links.md silence rows; research.md Decision 11)
- [X] T031 [US1] Implement the confirmation page handler in `pkg/services/ngalert/api/responseactions_links.go`: GET renders operation, alert name, instance labels, duration, scope and expected effect with no state change; POST confirms with the same signature check (contracts/response-links.md Required behaviour 1 and 2; depends on T015, T017, T023)
- [X] T032 [US1] Make the confirmation handler render the error messages from contracts/response-links.md "Errors" as plain text, escaping any payload content (contracts/response-links.md Errors; AGENTS.md XSS rule; depends on T031)
- [X] T033 [US1] Handle a rule that no longer exists (404 with "no longer exists" text) and a rule edited but still present (keep working against the current rule and instance identity) in `pkg/services/ngalert/api/responseactions_links.go` (spec edge cases; contracts/response-links.md Required behaviour 3 and 4; depends on T031)
- [X] T034 [US1] Build `ResponseLinks` in `pkg/services/ngalert/notifier/` per alert instance and episode with `Acknowledge`, `Silence1h`, `Silence4h`, `Silence24h`, and an empty `Runs` list until US3 (notifications-and-webhook.md Template variable; FR-016)
- [ ] T035 [US1] Add Acknowledge and Silence 1h / 4h / 24h buttons to the built-in Slack, Teams and email notification templates in the default template files recorded by T006 under `pkg/services/ngalert/notifier/`, shown only when the rule has Response Actions enabled (notifications-and-webhook.md Buttons; FR-016; depends on T034)
- [X] T036 [US1] Record response-link uses on successful POST with `grafana_alerting_response_link_uses_total{operation}` in `pkg/services/ngalert/api/responseactions_links.go` (contracts/response-links.md Metrics; FR-049; depends on T019, T031)

**Checkpoint**: User Story 1 is fully functional and testable without any Grafana login. This is the MVP.

---

## Phase 4: User Story 2 - Automatic action when an alert fires (Priority: P1)

**Goal**: An action attached in Automatic mode runs exactly once per firing episode per instance, across evaluations and Grafana instances, with the rendered request recorded. Failures follow the retry rules.

**Independent Test**: Define an HTTP action calling a test endpoint with a label from the alert. Attach it in Automatic mode. Fire one instance across many evaluation cycles and across several Grafana instances. Verify the endpoint is called exactly once, the rendered label is in the request, and the run appears on the instance timeline.

### Tests for User Story 2 ⚠️

- [X] T037 [P] [US2] Write `pkg/services/ngalert/responseactions/engine_test.go` with `testing/synctest`: one run across many evaluations of a firing instance; a new run after fire, resolve, fire; a run on resolve only when `run_on_resolve` is set (Story 2 scenarios 1 to 5)
- [X] T038 [P] [US2] Write `TestIntegrationEngineDedupe` in `pkg/services/ngalert/responseactions/engine_integration_test.go` asserting that two engines against one database insert exactly one automatic run for the same (`org_id`, `attachment_id`, `instance_key`, `episode_started_at`, `phase`) key (data-model.md Indexes; FR-008, SC-002; FR-045)
- [X] T039 [P] [US2] Write `pkg/services/ngalert/responseactions/executor_http_test.go` with `httptest`: accepted codes default `2xx`; 5xx and network error retried up to 3 attempts total with increasing delay under `testing/synctest`; other statuses not retried (Story 2 scenarios 6 and 7; data-model.md `alert_response_run.attempts`, `alert_response_run.next_attempt_at`)
- [X] T040 [P] [US2] Write a test in `pkg/services/ngalert/responseactions/executor_http_test.go` that a missing template value (for example `{{ .Labels.nope }}`) fails the run with an error naming the value and sends no request (FR-031; Edge cases)
- [X] T041 [P] [US2] Write a test in `pkg/services/ngalert/responseactions/executor_http_test.go` that a redirect is followed and `final_url` records the last URL, and that a response body over 4 KiB is stored truncated with `response_truncated` set (FR-034; data-model.md `alert_response_run.response_truncated`, `alert_response_run.final_url`)
- [X] T042 [P] [US2] Write `pkg/services/ngalert/responseactions/ratelimit_test.go` with `testing/synctest` for the 60-per-minute window per organisation, with excess runs recorded as `failed` with error "rate limited" (FR-032; data-model.md `alert_response_run.started_at`)
- [X] T043 [P] [US2] Write an API test in `pkg/services/ngalert/api/responseactions_attachments_test.go` for the ruler read and write of `grafana_alert.response_actions`, covering the validation errors in contracts/rule-attachments.md (unknown action, missing required input, invalid mode)
- [X] T044 [P] [US2] Write a frontend test in `public/app/features/alerting/unified/response-actions/attachments/ResponseActionsStep.test.tsx` for the rule editor step: choose an action, fill inputs, pick Automatic or Manual, set Run on resolve off by default (FR-007; Assumptions)

### Implementation for User Story 2

- [X] T045 [US2] Implement attachment persistence in `pkg/services/ngalert/responseactions/store.go` for `alert_response_attachment`, keyed by a stable `uid`, with unique (`org_id`, `rule_uid`, `action_id`, `mode`) for active rows, soft delete via `deleted_at`, and `run_on_resolve` default false (data-model.md `alert_response_attachment.run_on_resolve`, `alert_response_attachment.inputs`, Indexes; FR-010)
- [X] T046 [US2] Validate attachment inputs against the action's input definitions (required inputs present) in `pkg/services/ngalert/responseactions/models.go` (data-model.md `alert_response_attachment.inputs`; contracts/rule-attachments.md Validation errors; depends on T009, T045)
- [X] T047 [US2] Read and write `grafana_alert.response_actions` in the ruler API `pkg/services/ngalert/api/api_ruler.go` and `pkg/services/ngalert/api/lotex_ruler.go`, returning the validation errors named in contracts/rule-attachments.md (FR-048; research.md Decision 14; depends on T045, T046)
- [X] T048 [US2] Make attachments follow the rule version in `pkg/services/ngalert/store/rules/`: keep attachments by `uid` across rule edits and soft-delete them when the rule is deleted (contracts/rule-attachments.md Behaviour on rule and action lifecycle; research.md Decision 14; depends on T045)
- [X] T049 [US2] Expose the run store in `pkg/services/ngalert/responseactions/store.go`: insert a run with the unique automatic key, update state transitions guarded by conditional updates, record `episode_started_at` from `alert_instance.fired_at` and `phase` (data-model.md `alert_response_run`; research.md Decision 2; depends on T009)
- [X] T050 [US2] Detect the Normal-to-Alerting transition and, for Run on resolve, Alerting-to-Normal in `pkg/services/ngalert/state/manager.go`, exposing the firing episode start (plan.md Source Code; research.md Decision 1; depends on T049)
- [X] T051 [US2] Call the engine from the `ProcessEvalResults` callback in `pkg/services/ngalert/schedule/alert_rule.go` once per state change, inserting a `queued` automatic run for each attached automatic action (research.md Decision 1; FR-008; depends on T050)
- [X] T052 [US2] Implement the dispatcher loop in `pkg/services/ngalert/responseactions/engine.go`: runs every `dispatch_interval`, claims due `queued` runs with `UPDATE ... WHERE state = 'queued' AND (claimed_until IS NULL OR claimed_until < now)` and sets `claimed_until = now + lease_duration`; only the instance that updates the row executes it (research.md Decision 3; FR-044, FR-045; data-model.md `alert_response_run.claimed_by`, `alert_response_run.claimed_until`; depends on T049)
- [X] T053 [US2] Implement the HTTP executor in `pkg/services/ngalert/responseactions/executor_http.go`: render URL, headers and body with `text/template` and `missingkey=error`, using labels, annotations, values, rule identifier, rule title, inputs and external URL; reject an empty or invalid URL before sending; no shell or process execution (FR-003, FR-031, FR-033; research.md Decision 9; depends on T013, T046)
- [ ] T054 [US2] Use the webhook client's proxy, TLS and default redirect settings, located in T006, for the outbound client in `pkg/services/ngalert/responseactions/executor_http.go`, with per-action timeout capped at 60 seconds (FR-002; research.md Decision 9; Assumptions; depends on T053)
- [X] T055 [US2] Write the request snapshot (method, final URL, masked headers, body) before sending in `pkg/services/ngalert/responseactions/executor_http.go` so the record matches the request sent (`alert_response_run.request_snapshot`; FR-027, SC-004; data-model.md Invariant; depends on T053, T013)
- [X] T056 [US2] Store the response status, masked headers and first 4 KiB of body with `response_truncated` in `pkg/services/ngalert/responseactions/executor_http.go` (`alert_response_run.response_status`, `alert_response_run.response_headers`, `alert_response_run.response_body`, `alert_response_run.response_truncated`; FR-034; depends on T055)
- [X] T057 [US2] Mark a run succeeded when the status is in the accepted codes, and failed otherwise without retry, in `pkg/services/ngalert/responseactions/executor_http.go` (FR-029; data-model.md state machine; depends on T056)
- [X] T058 [US2] Retry automatic runs on network error or 5xx with increasing `next_attempt_at` backoff, up to `attempts` 3 in total, and fail other cases immediately, in `pkg/services/ngalert/responseactions/engine.go` (data-model.md `alert_response_run.attempts`, `alert_response_run.next_attempt_at`; FR-028; depends on T052, T057)
- [X] T059 [US2] Enforce the per-organisation limit by counting runs with `started_at` in the last 60 seconds, using the (`org_id`, `started_at`) index, and record excess runs as `failed` with "rate limited" in `pkg/services/ngalert/responseactions/ratelimit.go` (research.md Decision 10; FR-032; depends on T052)
- [X] T060 [US2] Emit one structured log line per completed run (organisation, rule, action, run, trigger, state, duration) from `pkg/services/ngalert/responseactions/engine.go` (FR-050)
- [X] T061 [US2] Record run counts and durations by type, trigger and state with the metrics from T019 in `pkg/services/ngalert/responseactions/engine.go` (FR-049; depends on T019, T052)
- [X] T062 [US2] Show the run on the alert instance timeline by writing it through the existing historian path in `pkg/services/ngalert/state/historian/annotation_store.go` (FR-035; spec Story 2 acceptance; depends on T049)
- [X] T063 [US2] Add RTK Query endpoints for attachments in `public/app/features/alerting/unified/api/` (depends on T047)
- [X] T064 [US2] Build the rule editor "Response actions" step in `public/app/features/alerting/unified/response-actions/attachments/` with action picker, inputs, mode (Automatic or Manual) and Run on resolve (default off), and mount it in the rule editor under `public/app/features/alerting/unified/rule-editor/` (FR-007, FR-010; depends on T044, T063)

**Checkpoint**: User Story 2 works independently. Automatic runs are deduplicated across evaluations and instances, retries follow the rules, and the run appears on the timeline.

---

## Phase 5: User Story 3 - Run an action on demand from the alert (Priority: P2)

**Goal**: A responder can run an attached manual action from the alert instance's Run action menu or from a notification **Run: <action>** button, after a confirmation.

**Independent Test**: Attach a manual action to a rule. Open a firing instance, choose **Run action**, confirm, and verify the run record and the target response. Repeat from the notification button after signing in.

### Tests for User Story 3 ⚠️

- [X] T065 [P] [US3] Write `pkg/services/ngalert/api/responseactions_runs_manual_test.go` covering: manual run returns 202 in `queued`; an Editor without access to the instance's folder gets 403 (FR-041); a manual run that needs approval starts in `pending_approval`; rate limit returns 429 with "rate limited" (contracts/response-actions-api.md Runs)
- [X] T066 [P] [US3] Write a test in `pkg/services/ngalert/api/responseactions_links_test.go` that a `run` link GET redirects into Grafana and performs no state change, and that the POST after confirmation creates a run with trigger `link` (contracts/response-links.md operations table; FR-017, FR-019)
- [X] T067 [P] [US3] Write a frontend test in `public/app/features/alerting/unified/response-actions/runs/RunActionMenu.test.tsx` that the menu lists only manual attachments, requires inputs, and hides the menu from a user without instance access (FR-009, FR-041; Story 3 scenario 2)

### Implementation for User Story 3

- [X] T068 [US3] Implement `POST /api/alerting/response-actions/runs` in `pkg/services/ngalert/api/responseactions_runs.go`: check instance folder access (FR-041), capture inputs and context, insert a run with trigger `manual`, `phase` NULL and `episode_started_at` NULL, and return 202 (contracts/response-actions-api.md Runs; data-model.md `alert_response_run.trigger`, `alert_response_run.episode_started_at`; depends on T049, T052)
- [X] T069 [US3] Route manual runs through the approval check in `pkg/services/ngalert/responseactions/approvals.go` so a run of an approval-required action is created in `pkg/services/ngalert/responseactions/` as `pending_approval` with `expires_at = requested_at + approval_expiry` (data-model.md `alert_response_run.expires_at`; FR-011; depends on T068)
- [X] T070 [US3] Generate the Run link (`operation=run`) in `ResponseLinks.Runs` in `pkg/services/ngalert/notifier/` for each manual attachment on the rule (notifications-and-webhook.md Buttons; FR-016, FR-023; depends on T034)
- [X] T071 [US3] Implement the `run` link: GET redirects into Grafana's run confirmation page, and POST after sign-in creates a run with trigger `link` in `pkg/services/ngalert/api/responseactions_links.go` (contracts/response-links.md operations table; FR-017; depends on T031, T068)
- [X] T072 [US3] Build the **Run action** menu on the alert instance and in the alert list under `public/app/features/alerting/unified/` (the alert list and instance view components), backed by `public/app/features/alerting/unified/response-actions/runs/` (FR-009; depends on T068)
- [ ] T073 [US3] Build the manual run confirmation page with input fields and a Confirm step in `public/app/features/alerting/unified/response-actions/runs/RunConfirm.tsx`, used by the `run` link redirect and by the Run action menu (FR-017; Story 3 scenario 3; depends on T071, T072)

**Checkpoint**: User Story 3 works independently. Manual runs from the alert and from notifications create runs and show their results.

---

## Phase 6: User Story 4 - Approval before risky production changes (Priority: P2)

**Goal**: An action marked Requires approval holds every run in *Pending approval* until the quorum of distinct eligible approvers is reached. Runs can be rejected or expire after 2 hours.

**Independent Test**: Create an action with quorum 2. Trigger a run as user A. Approve as user B, then as user C; confirm the run executes only after the second distinct approval. Repeat with self-approval (refused), a double press (no error), and a run past 2 hours (expired, never executed).

### Tests for User Story 4 ⚠️

- [X] T074 [P] [US4] Write `pkg/services/ngalert/responseactions/approvals_test.go` covering: quorum of 2 needs two distinct approvers; the requester's approval is refused and not counted (FR-012, Story 4 scenario 4); repeat approval by the same approver is "Already approved by you" with no error (FR-014); reject is terminal (FR-012, scenario 7)
- [X] T075 [P] [US4] Write `pkg/services/ngalert/responseactions/approvals_expiry_test.go` with `testing/synctest`: a pending run older than 2 hours is `expired` and never executed, both on approve attempt and on the dispatcher sweep (FR-013; research.md Decision 4)
- [X] T076 [P] [US4] Write `TestIntegrationApprovalConcurrency` in `pkg/services/ngalert/responseactions/approvals_integration_test.go` asserting that two simultaneous approvals reaching quorum run the action exactly once (spec edge case; research.md Decision 5; data-model.md `alert_response_approval` unique key)
- [X] T077 [P] [US4] Write an API test in `pkg/services/ngalert/api/responseactions_approvals_test.go` for approve and reject: 403 for the requester with "You cannot approve your own run"; 409 for an expired run; 200 with `Already approved by you` on repeat (contracts/response-actions-api.md Approvals)
- [X] T078 [P] [US4] Write a frontend test in `public/app/features/alerting/unified/response-actions/approvals/PendingApproval.test.tsx` covering the approve, reject and "Already approved by you" states (Story 4 scenarios 5 and 7)

### Implementation for User Story 4

- [X] T079 [US4] Implement approval eligibility and quorum counting in `pkg/services/ngalert/responseactions/approvals.go`: check the approval permission at decision time, refuse the requester, insert `alert_response_approval` with unique (`run_id`, `approver_key`), count distinct approvals (FR-012; data-model.md `alert_response_approval.approver_key`, `alert_response_approval.decision`; research.md Decision 5)
- [X] T080 [US4] Move a quorum-reached run from `pending_approval` to `queued` with a conditional update `WHERE state = 'pending_approval'` in `pkg/services/ngalert/responseactions/approvals.go` (research.md Decision 5; FR-013; depends on T079)
- [X] T081 [US4] Refuse and mark `expired` any approval attempt after `expires_at`, and add a dispatcher sweep of pending runs past `expires_at` in `pkg/services/ngalert/responseactions/engine.go` (research.md Decision 4; FR-013; data-model.md `alert_response_run.expires_at`; depends on T080, T052)
- [X] T082 [US4] Implement `POST /api/alerting/response-actions/runs/{uid}/approve` and `POST .../reject` in `pkg/services/ngalert/api/responseactions_runs.go` with the responses in contracts/response-actions-api.md Approvals (depends on T079, T080, T081)
- [X] T083 [US4] Add the `approve` link (GET redirects into Grafana; POST records an approval with the chat channel and the chat or Grafana `approver_key`) in `pkg/services/ngalert/api/responseactions_links.go`, mapping a linked chat user to a Grafana UID when one exists (data-model.md `alert_response_approval.channel`, `alert_response_approval.approver_key`; FR-014; depends on T082)
- [X] T084 [US4] Mark a pending or queued run `failed` with an explanatory error when its action is deleted, and never execute it, in `pkg/services/ngalert/responseactions/approvals.go` (contracts/rule-attachments.md Behaviour on rule and action lifecycle; spec edge case; depends on T079)
- [X] T085 [US4] Build the pending approval UI with Approve, Reject and the "Already approved by you" message in `public/app/features/alerting/unified/response-actions/approvals/` (FR-014; Story 4 scenario 5; depends on T082)

**Checkpoint**: User Story 4 works independently. No approval-required run reaches its target before the quorum.

---

## Phase 7: User Story 5 - Follow what happened: run history and debugging (Priority: P2)

**Goal**: Anyone who can read a rule can see its runs, the request as sent and the response, and copy a masked `curl` command. Runs older than the retention period are hidden and deleted.

**Independent Test**: Run an action against a test endpoint that returns 400. As a Viewer on the rule, open the run. Verify the request, response and error are shown, secure header values are masked, and Copy as curl reproduces the request.

### Tests for User Story 5 ⚠️

- [X] T086 [P] [US5] Write `pkg/services/ngalert/api/responseactions_runs_test.go` covering: run list filters by rule, action and state; run detail includes request as sent, response, error; a Viewer sees runs for a readable rule and gets 403 without read access to the rule (FR-042; SC-006)
- [X] T087 [P] [US5] Write `pkg/services/ngalert/responseactions/curl_test.go` asserting that the curl output reproduces method, final URL, headers and body, with secure values shown as `<secure>` (FR-036, FR-038, SC-004)
- [X] T088 [P] [US5] Write `pkg/services/ngalert/responseactions/retention_test.go` with `testing/synctest` that runs older than `run_retention` are deleted in batches and are not returned by the list (FR-037; Story 5 scenario 5; research.md Decision 16)
- [X] T089 [P] [US5] Write a frontend test in `public/app/features/alerting/unified/response-actions/runs/RunDetail.test.tsx` for the run detail view and its Copy as curl button (Story 5 scenario 3)

### Implementation for User Story 5

- [X] T090 [US5] Implement the run list `GET /api/alerting/response-actions/runs` with query filters in `pkg/services/ngalert/api/responseactions_runs.go`, using the (`org_id`, `rule_uid`, `requested_at`) and (`org_id`, `action_uid`, `requested_at`) indexes (contracts/response-actions-api.md Runs; data-model.md Indexes)
- [X] T091 [US5] Implement `GET /api/alerting/response-actions/runs/{uid}` and `GET .../runs/{uid}/curl` in `pkg/services/ngalert/api/responseactions_runs.go`, with the curl text generated in `pkg/services/ngalert/responseactions/curl.go` from the masked request snapshot (FR-034, FR-036, FR-038; depends on T013, T055)
- [X] T092 [US5] Implement the retention pass in `pkg/services/ngalert/responseactions/retention.go` that deletes runs, approvals and acks older than `run_retention` in batches once per hour per instance, idempotently (research.md Decision 16; FR-037; data-model.md `alert_response_run.requested_at`; depends on T052)
- [X] T093 [US5] Build the rule **Runs** tab with the last run status, the library-wide run list with filters, and the run detail page with Copy as curl under `public/app/features/alerting/unified/response-actions/runs/` (FR-035; Assumptions on the rule detail page; depends on T090, T091)
- [X] T094 [US5] Show run records on the alert instance timeline in the frontend instance view under `public/app/features/alerting/unified/` (FR-035; Story 5 scenario 4; depends on T062, T093)

**Checkpoint**: User Story 5 works independently. Run history, curl export and retention are in place.

---

## Phase 8: User Story 6 - Maintain the action library and test actions (Priority: P3)

**Goal**: Editors create, edit, test and delete actions in an org-wide library. Viewers can read the library but cannot change it. Grafana operations run under the dedicated Alerting actions identity.

**Independent Test**: As an Editor, create an HTTP action with a secure header, test it against a real instance, and confirm the response is shown and the secure value is not. As a Viewer, confirm the library is visible and editing controls are not.

### Tests for User Story 6 ⚠️

- [X] T095 [P] [US6] Write `pkg/services/ngalert/api/responseactions_library_test.go` covering: timeout above 60 seconds returns 400 "timeout must be at most 60 seconds" (User Story 6 scenario 5); quorum outside {1, 2, 3} returns 400; stale version returns 409; delete with attachments needs `confirmAttachedRules=true` else 409 with `attachedRuleCount`; Viewer gets 403 on writes (FR-039, FR-040)
- [X] T096 [P] [US6] Write `pkg/services/ngalert/responseactions/executor_grafana_test.go` covering `create_silence`, `add_annotation`, `pause_rule` and `grafana_api_request` with the Alerting actions identity (FR-005, FR-030)
- [X] T097 [P] [US6] Write a test in `pkg/services/ngalert/api/responseactions_library_test.go` that the Test endpoint uses the same execution path as a real run and records trigger `test` (FR-006; contracts/response-actions-api.md Test)
- [X] T098 [P] [US6] Write a frontend test in `public/app/features/alerting/unified/response-actions/library/ActionEditor.test.tsx` for the secure header marker, the Test button and the Viewer read-only state (Story 6 scenarios 2 and 3)

### Implementation for User Story 6

- [X] T099 [US6] Implement library handlers `GET`, `POST`, `GET {uid}`, `PUT {uid}`, `DELETE {uid}` in `pkg/services/ngalert/api/responseactions_library.go` with the validation and error responses in contracts/response-actions-api.md (`alert_response_action.settings` timeout ≤ 60 s; `alert_response_action.approval_quorum`; FR-001, FR-002, FR-040; depends on T011, T012)
- [X] T100 [US6] Enforce the HTTP timeout range 1 to 60 seconds and the approval quorum rule when saving an action in `pkg/services/ngalert/responseactions/models.go` (data-model.md `alert_response_action.settings`, `alert_response_action.approval_quorum`; depends on T009)
- [X] T101 [US6] Implement the Test endpoint `POST /api/alerting/response-actions/{uid}/test` in `pkg/services/ngalert/api/responseactions_library.go`, sending through `pkg/services/ngalert/responseactions/executor_http.go` and recording trigger `test` (FR-006; depends on T053, T099)
- [ ] T102 [US6] Implement Grafana operation executors in `pkg/services/ngalert/responseactions/executor_grafana.go` for `create_silence`, `add_annotation`, `pause_rule` and `grafana_api_request`, with `grafana_api_request` run through the internal router as the organisation's dedicated Alerting actions identity with the Admin role, created on first use (FR-005, FR-030; research.md Decision 7; depends on T052)
- [X] T103 [US6] Implement `GET /api/alerting/response-actions/{uid}/attachments` for the library page in `pkg/services/ngalert/api/responseactions_library.go`, filtered by what the caller can read (contracts/response-actions-api.md Attachments; depends on T045)
- [X] T104 [US6] Implement organisation settings `GET` and `PUT /api/alerting/response-actions/settings` for `buttonsEnabled` in `pkg/services/ngalert/api/responseactions_library.go` (contracts/response-actions-api.md Organisation settings; FR-025; depends on T017)
- [X] T105 [US6] Build the library list, action editor with secure-header marker, Test button and Viewer read-only state under `public/app/features/alerting/unified/response-actions/library/` (FR-006, FR-039, FR-040; depends on T099, T101)
- [X] T106 [US6] Show the attached rules and warning on delete, then call delete with `confirmAttachedRules=true`, in `public/app/features/alerting/unified/response-actions/library/` (User Story 6 scenario 4; depends on T105)

**Checkpoint**: User Story 6 works independently. Authors can build, test and retire actions, and Viewers have read-only access.

---

## Phase 9: User Story 7 - Custom buttons and webhook payloads for team-specific responses (Priority: P3)

**Goal**: Notification template authors can place response buttons with the `responseLink` helper. Webhook contact points receive a `responseLinks` object.

**Independent Test**: Add a template with a silence button scoped to a label and an 8h duration. Trigger the alert, confirm the button creates a silence for that label only, and confirm the webhook payload contains `responseLinks`.

### Tests for User Story 7 ⚠️

- [X] T107 [P] [US7] Write `pkg/services/ngalert/notifier/templates_response_link_test.go` covering the `responseLink` helper: `duration` default `1h`; `scope=labels` requires `matchers`; an invalid argument fails rendering with an error naming the helper and argument; `missingkey=error` applies (notifications-and-webhook.md Template helper; Story 7 scenario 2)
- [ ] T108 [P] [US7] Write a test in `pkg/services/ngalert/notifier/` that the webhook payload includes `responseLinks` with `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` and `run_<action>` per manual action, and omits it when buttons are disabled (notifications-and-webhook.md Webhook payload; FR-023)
- [ ] T109 [P] [US7] Write a test that the notification template preview renders links with the `[sample]` marker in the signature position (notifications-and-webhook.md Template preview; FR-024)

### Implementation for User Story 7

- [ ] T110 [US7] Add the `responseLink` function to the template function map in `pkg/services/ngalert/notifier/templates.go`, taking an operation and named parameters (`duration`, `scope`, `matchers`, `comment`, `action`) and building the link with `links.go` (research.md Decision 13; FR-020; depends on T015)
- [ ] T111 [US7] Make the built-in Slack, Teams and email templates call the same `responseLink` helper in the default template files recorded by T006 (research.md Decision 13; depends on T035, T110)
- [ ] T112 [US7] Add `responseLinks` to the webhook contact point payload in the webhook integration located by T006 (notifications-and-webhook.md Webhook payload; FR-023; depends on T034, T110)
- [ ] T113 [US7] Render `responseLink` in the notification template preview handler in `pkg/services/ngalert/api/` with the `[sample]` marker in place of the signature (FR-024; notifications-and-webhook.md Template preview; depends on T110)

**Checkpoint**: All user stories are independently functional.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, and the GA gates that must not be skipped

- [ ] T114 [P] Run the database matrix: `make devenv sources=postgres_tests,mysql_tests`, then `make test-go-integration` and `make test-go-integration-postgres` (AGENTS.md Key Notes; plan.md Testing)
- [X] T115 [P] Review every new metric and label against `contribute/backend/instrumentation.md`, checking registration, duplicates and cardinality (AGENTS.md Code Review Rules; FR-049)
- [X] T116 [P] Confirm no comment in the new code includes a link and that comments only explain "why" (AGENTS.md Comments)
- [X] T117 Confirm no secure header value reaches any API response, run record, log line or curl output by a test sweep across the library, run and curl endpoints (FR-004, FR-038, SC-007; depends on T013, T091, T099)
- [X] T118 Confirm no shell or process is started by any executor (FR-033) by searching the package for `os/exec` and failing the review if found in `pkg/services/ngalert/responseactions/`
- [ ] T119 Run `make swagger-gen` if the new routes are documented in the generated API specs, and check `contracts/response-actions-api.md` matches the implemented routes
- [X] T120 [P] Write integration recipes (AWX, Rundeck, Jenkins, GitHub dispatch, Kubernetes, Argo Workflows) as documentation in the alerting docs section under `docs/sources/alerting/`, following `docs/AGENTS.md` (Assumptions: preset gallery decision)
- [ ] T121 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and the frontend test paths from quickstart.md section 11 (AGENTS.md Lint & Format)
- [ ] T122 Run the quickstart.md validation end to end against a local Grafana with `GF_FEATURE_TOGGLES_ENABLE=alertingResponseActions make run`, recording any deviation in the feature docs
- [ ] T123 GA gate, not a code task: record the Access Control decision on the Grafana API request identity (Decision 7, spec Assumptions) in research.md before the toggle defaults to on in 13.5. Do not close the feature without it

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T003 gate later work
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 9)**: All depend on Foundational. US1 is the MVP. US2 is the core of the automatic path. US3 and US4 build on US2's run store and dispatcher. US5 reads what US2 to US4 write. US6 and US7 are independent of each other after Foundational.
- **Polish (Phase N)**: Depends on the stories being done

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories
- **US2 (P1)**: After Foundational. Uses T049 to T052 run store and dispatcher
- **US3 (P2)**: After US2's dispatcher (T052). Reuses the link layer from US1 (T031)
- **US4 (P2)**: After US3's manual run path (T068). Approvals gate every run type
- **US5 (P2)**: After US2 and US4 write runs. Reads only
- **US6 (P3)**: After Foundational. Test endpoint uses US2's executor (T053)
- **US7 (P3)**: After US1's `ResponseLinks` (T034) and the link layer (T015)

### Within Each User Story

- Tests come first and must fail before implementation
- Models and store before services
- Services before endpoints
- Backend API before frontend pages that call it (separate PRs)
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002, T004, T005 and T006 can run in parallel
- Foundational: T009 and T010 run in parallel with T013 and T014; T015 and T016 can run alongside T011 and T012
- Each story's test tasks marked [P] run in parallel
- US1 and US6 backend work can proceed in parallel after Foundational, as can US5 and US7 once their dependencies land

---

## Parallel Example: User Story 2

```bash
# Launch all tests for User Story 2 together:
Task: "T037 engine_test.go with synctest in pkg/services/ngalert/responseactions/engine_test.go"
Task: "T038 TestIntegrationEngineDedupe in pkg/services/ngalert/responseactions/engine_integration_test.go"
Task: "T039 executor_http_test.go for retry and status rules"
Task: "T042 ratelimit_test.go in pkg/services/ngalert/responseactions/ratelimit_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: silence and acknowledge from a link with no Grafana session, and confirm a GET changes nothing
5. Deliver the backend PR for this slice if it is ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: chat silence and acknowledge (MVP)
3. US2: automatic runs (the "fix it from the alert" core)
4. US3 and US4: manual runs and approvals
5. US5: run history
6. US6 and US7: library maintenance, templates and webhooks
7. Polish and the GA gate (T123)

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map each task to a user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Backend and frontend tasks ship as separate PRs, backend first. Both are opened only after human review (plan.md Structure Decision; AGENTS.md Human Review Gates)
- Decisions made without a reviewer while generating these tasks:
  - Tests are included (plan Testing section and AGENTS.md), although the spec does not name them as a separate request
  - Metrics live in `pkg/services/ngalert/metrics/`, not in the responseactions package (research.md Decision 15)
  - The action library CRUD store and handlers are foundational (T011, T099). US2's test uses the library, so it does not wait for the US6 editor UI
  - Manual runs require an attachment with mode `manual`. Automatic attachments are not run manually
  - The attachment limit of 50 per rule in contracts/rule-attachments.md is not given a task. It is an unapproved proposal in the contract
  - `apps/alerting/rules` attachments are out of scope for this set, following plan.md Structure Decision
- Open risk: the Grafana API request identity with Admin rights (T102, T123) must be closed before GA
